# 界面绘制与布局

## Choreographer

在 Android 4.1（Project Butter，黄油计划）引入 `Choreographer` 之前，屏幕刷新由 CPU 随意触发，极易与屏幕刷新率错位导致掉帧。`Choreographer` 的核心使命是：将所有的输入处理、动画计算、视图绘制全部统一对齐到系统的 VSYNC（垂直同步）脉冲上。

### 核心数据结构

**线程单例隔离**：通过 `ThreadLocal<Choreographer>` 实现，每个需要绘制 UI 的线程（通常是主线程）拥有唯一的 `Choreographer` 实例。

**`FrameHandler`（异步 Handler）**：内部绑定主线程 `Looper`，且通过 `msg.setAsynchronous(true)` 标记所有发送的消息为**异步消息**（这是它能无视 `ViewRootImpl` 插入的同步屏障、第一时间抢占主线程执行的根本原因）。

**`CallbackQueue[] mCallbackQueues`**：一个长度为 5 的数组，按执行优先级存放不同阶段的回调任务链表（按执行时间 `dueTime` 升序排列）：

- `CALLBACK_INPUT (0)`：输入事件（触摸、按键）。
- `CALLBACK_ANIMATION (1)`：动画计算（`ValueAnimator`、`ObjectAnimator`）。
- `CALLBACK_INSETS_ANIMATION (2)`：窗口避让动画（如软键盘弹出）。
- `CALLBACK_TRAVERSAL (3)`：视图遍历绘制（`ViewRootImpl` 的 `mTraversalRunnable` 就在这里）。
- `CALLBACK_COMMIT (4)`：帧提交回调（用于监控本帧渲染耗时）。

**`FrameDisplayEventReceiver`**：继承自 `DisplayEventReceiver`，在构造时通过 JNI 在 Native 层创建一个 `BitTube`（本质是一对 SocketPair 文件描述符），用于跨进程接收 `SurfaceFlinger` 发来的 VSYNC 信号。

### 工作机制

ActivityThread 在执行完 onResume() 后，调用 WindowManagerImpl.addView() -> WindowManagerGlobal.addView() -> new ViewRootImpl() -> ViewRootImpl.setView(decorView) -> ViewRootImpl.requestLayout()。。

或者当开发者主动调用 `view.requestLayout()` 时，请求会顺着 `mParent` 一路向上冒泡，最终抵达顶级父容器 `ViewRootImpl`：

<details>
<summary>ViewRootImpl.java</summary>

```java
// 1. ViewRootImpl.java
@Override
public void requestLayout() {
    if (!mHandlingLayoutInLayoutRequest) {
        checkThread(); // 校验是否在创建 ViewRootImpl 的线程（非主线程直接抛 CalledFromWrongThreadException）
        mLayoutRequested = true; // 标记当前需要重新测量和布局
        scheduleTraversals();
    }
}

void scheduleTraversals() {
    if (!mTraversalScheduled) { // 幂等防抖：一帧内多次调用 requestLayout 只会预约一次 VSYNC
        mTraversalScheduled = true;
        // 【关键动作 1】向主线程 MessageQueue 插入同步屏障，拦截后续所有普通同步消息！
        mTraversalBarrier = mHandler.getLooper().getQueue().postSyncBarrier();
        // 【关键动作 2】向 Choreographer 注册 CALLBACK_TRAVERSAL 类型的回调
        mChoreographer.postCallback(Choreographer.CALLBACK_TRAVERSAL, mTraversalRunnable, null);
    }
}
```

</details>

接着进入 `Choreographer.postCallbackDelayedInternal()`：

1. 将 `mTraversalRunnable` 包装成 `CallbackRecord` 节点，插入 `mCallbackQueues[CALLBACK_TRAVERSAL]` 链表中。
2. 调用 `scheduleFrameLocked(now)` -> `scheduleVsyncLocked()` -> `mDisplayEventReceiver.scheduleVsync()`。
3. 通过 JNI 跨进程向 `SurfaceFlinger`（底层的 `DispSync` 虚拟 VSYNC 模型）请求下一次 **`VSYNC-app`** 脉冲。

**版本演进：**

Android 17（API 37）对 `ViewRootImpl.scheduleTraversals` 进行了重构，之前的版本中，scheduleTraversals 没有校验线程，如果子线程通过 invalidate() 调用过来，会插入两个同步屏障，导致 ANR。Android 17 引入了基于 `AtomicLong mTraversalState` 的无锁有限状态机，用 两阶段 CAS + 版本号防 ABA 彻底根治了屏障泄漏。

<details>
<summary>ViewRootImpl.java</summary>

```java
void scheduleTraversals() {
    // 【阶段 1】线程校验与一阶段 CAS 抢占唯一调度权
    checkThreadCompat();
    final long transitionalState = pack(version + 1, false, true, 0);
    if (mTraversalState.compareAndSet(current, transitionalState)) {
        newBarrier = mQueue.postSyncBarrier();

        // 【阶段 2】二阶段 CAS 发布 Barrier Token（含飞行中取消自清理）
        final long targetState = pack(version + 1, true, false, newBarrier);
        if (!mTraversalState.compareAndSet(transitionalState, targetState)) {
            removeSyncBarrier(newBarrier);
        } else {
            // 【阶段 3】注册 Vsync 遍历回调与渲染预热
            mChoreographer.postVsyncCallback(Choreographer.CALLBACK_TRAVERSAL, mTraversalCallback);
            notifyRendererOfFramePending();
            pokeDrawLockIfNeeded();
            mTraversalScheduled = true;
        }
    }
}
```

</details>

阶段 1：线程校验与一阶段 CAS 抢占调度权（防重复插屏障）

- checkThreadCompat() 对 targetSdk >= 37 强制拦截非主线程调用，老版本兼容放行。
- 通过 AtomicLong 状态机将状态原子推进至过渡态（isTransitioning = true）。先抢占唯一调度权，赢家再调 mQueue.postSyncBarrier()，彻底杜绝多线程并发重复插屏障引发的主线程 ANR。

阶段 2：二阶段 CAS 发布 Token（防「飞行中取消」泄漏）

- 将返回的 newBarrier 原子写入正式状态 targetState。
- 若在插入屏障的微秒间隙内，其他线程并发调用 unscheduleTraversals() 递增了 version 导致 CAS 失败，当前线程立刻感知到「飞行中被取消」，马上调 removeSyncBarrier(newBarrier) 自我清理，实现零泄漏。

阶段 3：注册 Vsync 回调与渲染预热

- 状态机正式就绪后，向 Choreographer 注册支持多帧时间线的 mTraversalCallback，并调用 notifyRendererOfFramePending() 预热硬件渲染线程、刷新绘制唤醒锁（任意一步抛异常均在 finally 中递增版本号回滚并清理屏障）。

**当硬件 VSYNC 脉冲到达时：**

1. `SurfaceFlinger` 向 `BitTube` 写入 VSYNC 时间戳数据，唤醒主线程的 `epoll_wait`。
2. `FrameDisplayEventReceiver.onVsync()` 被回调，它通过 `FrameHandler` 发送一条**异步消息**（绕过刚刚插入的同步屏障），触发 **`Choreographer.doFrame(long frameTimeNanos, int frame)`**。
3. `doFrame()` 依次清空并执行 `mCallbackQueues[0]` 到 `[4]` 的所有到期任务：
   - 先处理 `INPUT`（可能触发点击回调修改 View 文本或尺寸）；
   - 再处理 `ANIMATION`（更新当前帧的动画属性）；
   - 最后执行 `TRAVERSAL`（调用 `ViewRootImpl.doTraversal()`，即最开始通过 postVsyncCallback注册的回调）。
4. `ViewRootImpl.doTraversal()` 执行的第一件事就是 **`mHandler.getLooper().getQueue().removeSyncBarrier(mTraversalBarrier)`** 撤销同步屏障，紧接着正式进入 **`performTraversals()`**。

**performTraversals() 触发绘制流程：**

1. 首次绘制，通过 DecorView 触发 Activity 和 View 的 onAttachToWindow() 回调
2. relayoutWindow()，跨进程向 WMS 拿到尺寸和 Surface 画布
3. performMeasure()，触发测量
4. performLayout()，触发布局
5. performDraw()，开始绘制
6. 通知 WMS 首帧写入 BufferQueue，WMS 收到后通知 SurfaceFlinger 开始合成

```text
ViewRootImpl.performTraversals()     // 首次执行遍历！（核心触发点）
    ├─> 【1】 if (mFirst) --> host.dispatchAttachedToWindow(mAttachInfo, 0)  // host 即 DecorView
    │         ├─> 1. DecorView.onAttachedToWindow()
    │         │         └─> mWindow.getCallback().onAttachedToWindow()
    │         │               └─> 【触发 Activity.onAttachedToWindow()】
    │         └─> 2. 递归遍历所有子 View：
    │                   └─> child.dispatchAttachedToWindow()
    │                         └─> 【触发每个 View.onAttachedToWindow()】
    │                         └─> 执行之前暂存在 View.post() 里的 Runnable 任务！
    ├─> 【2】 relayoutWindow()         // 跨进程向 WMS 拿到尺寸与 Surface 画布
    ├─> 【3】 performMeasure()         // 开始第一次测量（此时 getWidth() 依然为 0，测量完才有值）
    ├─> 【4】 performLayout()          // 开始第一次布局
    ├─> 【5】 performDraw()            // 开始第一次绘制
    └─> 【6】 if (mFirst) -> IWindowSession.finishDrawing() // 通知 WMS 首帧已写入 BufferQueue，WMS 指示 SurfaceFlinger 合成显示
```

## 测量阶段

`ViewRootImpl.performTraversals()` 是整个视图绘制的超级总控函数（源码超过 800 行）。在首次遍历或窗口状态变化时，它会先跨进程调用 `relayoutWindow()` 从 WMS 拿到最新的窗口矩形框 `mWinFrame` 和可用画布 `mSurface`，随后开启三大流程的第一步：**`performMeasure()`**。

### `MeasureSpec`

Android 为了减少频繁创建对象带来的内存开销，用一个简单的 **32 位 `int` 整型** 同时封装了测量模式（`Mode`）和测量尺寸（`Size`）：

- **高 2 位（31~30 位）**：代表 `Mode`（测量模式）：
    - `UNSPECIFIED (00 << 30)`：父容器不对子 View 做任何限制，想要多大给多大（常见于 `ScrollView`、`RecyclerView` 测量子项时）。
    - `EXACTLY (01 << 30)`：精确尺寸模式。对应子 View 的 `LayoutParams` 为具体数值（如 `100dp`）或 `MATCH_PARENT`。
    - `AT_MOST (10 << 30)`：最大限制模式。对应子 View 的 `LayoutParams` 为 `WRAP_CONTENT`，子 View 尺寸不能超过父容器给定的 `Size`。
- **低 30 位（29~0 位）**：代表 `Size`（具体像素值，最大支持 $2^{30}-1$ 像素，即 1,073,741,823 像素）。

### 核心算法

父容器在 `onMeasure()` 中测量子 View 时，不是简单把自己的尺寸传下去，而是通过 **`getChildMeasureSpec(int spec, int padding, int childDimension)`** 将“父容器的 `MeasureSpec`”与“子 View 自身的 `LayoutParams`（`width/height`）”进行二维矩阵交叉计算：

| 父容器 `MeasureSpec` 模式 | 子 View `LayoutParams` = 具体值（如 `100dp`） | 子 View `LayoutParams` = `MATCH_PARENT` | 子 View `LayoutParams` = `WRAP_CONTENT` |
| :--- | :--- | :--- | :--- |
| **`EXACTLY`**（父容器尺寸确定） | `EXACTLY` + 子具体值 | `EXACTLY` + 父剩余空间 | `AT_MOST` + 父剩余空间 |
| **`AT_MOST`**（父容器有上限） | `EXACTLY` + 子具体值 | `AT_MOST` + 父剩余空间 | `AT_MOST` + 父剩余空间 |
| **`UNSPECIFIED`**（父容器无限制） | `EXACTLY` + 子具体值 | `UNSPECIFIED` + `0` | `UNSPECIFIED` + `0` |

> **关键源码细节（`View.measure()` 缓存优化）**：
> `View.measure()` 是 `final` 方法，内部并不是每次都直接调 `onMeasure()`。它会检查是否带有 `PFLAG_FORCE_LAYOUT` 标记，以及传入的 `widthMeasureSpec` 和 `heightMeasureSpec` 是否与上一次完全一致（二级缓存 `mMeasureCache`）。如果都命中缓存，直接复用上次的 `mMeasuredWidth/Height`，跳过 `onMeasure()` 递归，极大提升复杂嵌套布局的性能。

### 常见布局两次测量

- **`RelativeLayout` 为什么必测两次？**  
  因为子 View 之间存在横向依赖（如 `toRightOf`）和纵向依赖（如 `below`）。`RelativeLayout` 在 `onMeasure()` 中会先按横向依赖关系排好序执行**第一轮横向测量**，确定所有子 View 的水平位置；然后再按纵向依赖关系排好序执行**第二轮纵向测量**，确定最终高度。如果 `RelativeLayout` 嵌套 `RelativeLayout`，测量次数会呈 $2^N$ 指数级增长。
- **`LinearLayout` 什么时候会测两次？**  
  当设置了 `android:layout_weight`（权重）且对应方向尺寸为 `0dp` 或 `MATCH_PARENT` 时，`LinearLayout` 需要先测量一轮所有不带 `weight` 的子 View 算出剩余空间，再按权重比例对带 `weight` 的子 View 进行第二轮分配测量。

## 布局阶段

测量完成后，每个 View 都已经通过 `setMeasuredDimension()` 确定了自己的测量宽高（`mMeasuredWidth` / `mMeasuredHeight`）。紧接着 `performTraversals()` 调用 **`performLayout()`**。

### layout 执行流程

1. 先检查是否有未执行的测量（兜底机制），如有再调一次
2. 通过 setFrame() 将最新的四个顶点赋值给成员变量 mLeft, mTop, mRight, mBottom
3. 如果位置/尺寸确实发生了变化，或者带有强制布局标记，则回调 onLayout()
4. 通知所有注册了 OnLayoutChangeListener 的监听器
5. 清除 PFLAG_FORCE_LAYOUT 标记

<details>
<summary>ViewRootImpl.performLayout()</summary>

```java
// ViewRootImpl.java -> performLayout()
host.layout(0, 0, host.getMeasuredWidth(), host.getMeasuredHeight());

// View.java -> layout()
public void layout(int l, int t, int r, int b) {
    // 1. 先检查是否还有未执行的测量（兜底机制）
    if ((mPrivateFlags3 & PFLAG3_MEASURE_NEEDED_BEFORE_LAYOUT) != 0) {
        onMeasure(mOldWidthMeasureSpec, mOldHeightMeasureSpec);
        ...
    }
    int oldL = mLeft;
    int oldT = mTop;
    int oldB = mBottom;
    int oldR = mRight;

    // 2. 【核心】通过 setFrame() 将最新的四个顶点赋值给成员变量 mLeft, mTop, mRight, mBottom
    boolean changed = isLayoutModeOptical(mParent) ?
            setOpticalFrame(l, t, r, b) : setFrame(l, t, r, b);

    // 3. 如果位置/尺寸确实发生了变化，或者带有强制布局标记，则回调 onLayout()
    if (changed || (mPrivateFlags & PFLAG_LAYOUT_REQUIRED) == PFLAG_LAYOUT_REQUIRED) {
        onLayout(changed, l, t, r, b);
        ...
        // 4. 通知所有注册了 OnLayoutChangeListener 的监听器
        ListenerInfo li = mListenerInfo;
        if (li != null && li.mOnLayoutChangeListeners != null) { ... }
    }
    // 5. 清除 PFLAG_FORCE_LAYOUT 标记
    mPrivateFlags &= ~PFLAG_FORCE_LAYOUT;
}
```

</details>

### 测量宽高 vs 最终宽高

- **`getMeasuredWidth()`**：在 `onMeasure()` 结束后就有值，反映的是 View “自己希望有多大”。
- **`getWidth()`**：源码实现就是 `return mRight - mLeft;`，在 `layout()` 之后才有值，反映的是父容器最终分配给它的“实际真实宽度”。

**何时二者不相等？**

当自定义 `ViewGroup` 在重写 `onLayout()` 时，无视子 View 的测量结果，强行传入了自定义的 `(l, t, r, b)`（例如 `child.layout(0, 0, 500, 500)`），此时 `getWidth()` 就会变成 `500`，而 `getMeasuredWidth()` 依然是测量值。

## 绘制阶段

当尺寸和坐标全部落定后，`performTraversals()` 进入最后一步：**`performDraw()`** -> `draw(fullRedrawNeeded)`。

### draw 执行流程

无论是软件绘制还是硬件加速，单个 `View` 内部的绘制顺序都严格遵循以下 6 个步骤（源码注释清晰标注了 Step 1 ~ Step 6）：

1. **绘制背景**（`drawBackground(canvas)`）。
2. **保存图层（可选）**：如果需要实现边缘渐变褪色效果（Fading Edge），保存图层（`canvas.saveLayer`）。
3. **绘制自身内容**（回调开发者重写的 `onDraw(canvas)`）。
4. **绘制所有子 View**（回调 `ViewGroup` 重写的 `dispatchDraw(canvas)`，内部按绘制顺序遍历子 View 并调用 `drawChild()`）。
5. **还原边缘渐变（可选）**：还原边缘渐变图层并绘制褪色效果。
6. **绘制前景与滚动条**（`onDrawForeground(canvas)`，包括 ScrollBar 滚动条和 `foreground` 前景图

第一步绘制背景，最后一步绘制前景，这就是为什么前景永远盖在子 View 上面，而背景永远在最底下。

### 硬件加速渲染管线

在硬件加速模式下，`performDraw()` 不会在主线程直接往屏幕像素缓冲区画图，而是通过 `ThreadedRenderer.draw()` 启动一条精密的**双线程异步流水线**：

```text
【UI 线程 (CPU)：录制 DisplayList】
ViewRootImpl.performDraw()
  └─> ThreadedRenderer.draw(mView, mAttachInfo, ...)
        ├─> 1. updateRootDisplayList(view, callbacks) // 递归更新脏 View 的绘制指令
        │     └─> view.updateDisplayListIfDirty()
        │           ├─> RecordingCanvas canvas = renderNode.beginRecording() // 开启指令录制画布
        │           ├─> view.draw(canvas) // 回调 onDraw()、dispatchDraw()，将操作记录为矢量指令
        │           └─> renderNode.endRecording() // 生成树形结构化的 DisplayList
        └─> 2. syncAndDrawFrame(frameInfo) // 【同步屏障点】将最新 RenderNode 树同步给 RenderThread

【RenderThread 线程 (Native 渲染线程 + GPU)：异步光栅化】
        ├─> 3. syncFrameState() // 极短阻塞同步，完成后 UI 线程立刻解放去处理下一帧事件！
        ├─> 4. dequeueBuffer()  // 通过 BLASTBufferQueue 向底层申请一块空闲 GraphicBuffer
        ├─> 5. GPU 光栅化渲染   // 将 DisplayList 转为 OpenGL ES / Vulkan 指令，由 GPU 硬件绘制像素
        └─> 6. queueBuffer()    // 将写满像素的 GraphicBuffer 归还队列，通知 SurfaceFlinger 合成
```

**第一阶段：UI 线程构建 DisplayList（`updateRootDisplayList`）**

每个 `View` 在实例化时都会持有一个独立的 **`RenderNode`（渲染节点）** 对象（底层对应 C++ 层的 `android::uirenderer::RenderNode`）。

`ThreadedRenderer` 从根视图 `DecorView` 开始调用 `updateDisplayListIfDirty()`：

1. 检查当前 View 是否带有脏标记（`PFLAG_DIRTY`）或 `RenderNode` 失效。
2. **未变节点直接复用**：如果某个子树完全没有变化（例如列表滚动时未变动的 Item），直接跳过 `onDraw()` 和 `dispatchDraw()`，复用上一帧已有的 `RenderNode`。
3. **脏节点录制指令**：对于发生变化的 View，调用 `RecordingCanvas canvas = renderNode.beginRecording(width, height)`。
   这里的 `RecordingCanvas` 是一个指令录制器，执行 `view.draw(canvas)` 时，所有的 `canvas.drawRect()`、`drawText()`、`drawBitmap()` 都会被序列化为底层的绘制操作指令（`DisplayListOp`），存入 `RenderNode` 的显示列表（`DisplayList`）中，最后调用 `renderNode.endRecording()` 封装完毕。

**第二阶段：线程同步点（`syncAndDrawFrame`）**

录制完整棵树的 `RenderNode` 后，UI 线程通过 JNI 调用 Native 层的 `nSyncAndDrawFrame()`，进入 `RenderThread` 的 `CanvasContext::prepareTree()`。

**关键同步时刻**：此时 UI 线程会被短暂阻塞，以安全地将 UI 线程刚刚修改的 `RenderNode` 树、属性动画（`RenderNodeAnimator`）以及需要上传到 GPU 显存的纹理（`Bitmap` Texture）同步拷贝给独立的原生渲染线程 `RenderThread`。

**同步完成即刻解放**：一旦同步结束，UI 线程立刻解除阻塞返回，马上可以去响应用户的下一次点击事件或执行其他业务代码，后续繁重的像素计算全权交给 `RenderThread` 和 GPU。

**无锁双套属性状态机制**：每个 RenderNode 内部维护了两套独立的属性存储结构：Staging Properties（暂存属性） 供 UI 线程在测量、布局或设置属性动画（如 setAlpha、setTranslationX）时随时写入；Active Properties（激活属性） 供 RenderThread 在后台驱动 GPU 光栅化上一帧时安全读取。

**单向原子同步点**：两套属性在绝大多数时间里完全隔离、互不加锁，仅在主线程录制完 DisplayList 并调用 syncAndDrawFrame() 进入 syncFrameState() 时，短暂阻塞 UI 线程，将 Staging 属性单向原子拷贝至 Active 属性，随后 UI 线程即刻释放，彻底杜绝多线程并发读写冲突。

**第三阶段：`RenderThread` 异步光栅化与提交（Native C++ 层）**

`RenderThread` 在后台独立运行，执行真正的图形渲染：

1. **状态合并与批处理优化（Batching / Merging）**：Skia 渲染引擎（HWUI 底层已全面接入 SkiaGL / SkiaVulkan）会对 `DisplayList` 进行深度遍历优化，把相同材质的绘制指令（如多个文字绘制、多个矩形绘制）合并为批次（Draw Call），减少 CPU 与 GPU 的通信次数。
2. **申请图形缓冲区（`dequeueBuffer`）**：`RenderThread` 通过 `Surface` 关联的 `BLASTBufferQueue`，向底层图形内存分配器（`Gralloc`）申请一块空闲的共享内存缓冲区 `GraphicBuffer`。
3. **GPU 光栅化（Rasterization）**：`RenderThread` 将优化后的绘制指令转换为 OpenGL ES 或 Vulkan 图形接口命令下发给 GPU 硬件。GPU 利用并行计算单元进行顶点变换、片元着色与光栅化，将矢量图形指令真正转化为屏幕像素点阵写入 `GraphicBuffer`。
4. **提交画布（`queueBuffer` / `eglSwapBuffers`）**：渲染完成后，`RenderThread` 调用 `eglSwapBuffers()` -> `queueBuffer()`，写入共享内存缓冲区 `GraphicBuffer` 放回队列，并通过 Binder 事务直接通知 `SurfaceFlinger` 准备合成上屏。

### 硬件加速开关与坑点

**三级开关**  

从 Android 4.0（API 14）开始，targetSdkVersion >= 14 的应用硬件加速是默认全局开启的。硬件加速的开关有 4 个：

- Application 级别（AndroidManifest.xml）：`<application android:hardwareAccelerated="true" />`
- Activity 级别（AndroidManifest.xml）：`<activity android:hardwareAccelerated="false" />`
- Window 级别（代码动态开启）：`window.setFlags(FLAG_HARDWARE_ACCELERATED, FLAG_HARDWARE_ACCELERATED)`
- View 级别（单独关闭某个 View 的硬件加速）：`view.setLayerType(View.LAYER_TYPE_SOFTWARE, null)`

Android 14（API 34）及更高版本中，前三个开关都已经被废弃了，只能通过 View 级别的开关来关闭。

**坑点**  

- **录制便宜、回放昂贵**：某些录制阶段看起来便宜的操作，会在 RenderThread 执行时触发昂贵的计算。例如 Canvas.drawPath()，主线程只是记录了一条路径命令，但 RenderThread 回放时可能需要在 CPU 上做路径分析再上传 GPU
- **显存占用问题**：开启硬件加速（LAYER_TYPE_HARDWARE）会消耗 GPU 显存（Texture 纹理内存），如果对超大尺寸且不执行动画的 View 滥用 LAYER_TYPE_HARDWARE，反而会增加内存压力。
- **极少数不支持的 2D API**：虽然 Android 10+ 全面切换至 Skia GPU 后端后已支持绝大多数 API，但在极少数特殊自定义 PathEffect 或复杂裁剪（clipPath 抗锯齿）场景下，局部关闭硬件加速（回退到 LAYER_TYPE_SOFTWARE）可以规避渲染异常。
- **自定义 SurfaceView 的 lockCanvas()**：普通的 View 树走 ThreadedRenderer 默认是硬件加速的；但使用 SurfaceView 进行独立线程自绘，调用传统的 surfaceHolder.lockCanvas() 默认拿到的是CPU 软件画布。只有调用 surfaceHolder.lockHardwareCanvas()，才能在 SurfaceView 上启用 GPU 硬件加速绘制。
- **代码中手动 new Canvas(bitmap) 离屏绘制**：直接通过 new Canvas(bitmap) 往一张内存 Bitmap 上画图时，这个离屏 Canvas 默认走的是 CPU 软件绘制（Skia CPU 后端），不会走 GPU 硬件渲染管线。

### 硬件加速与离屏缓冲实战

**1. Canvas API 硬件加速兼容性**  

在早期 Android 版本中，部分复杂的 2D 路径操作（如 `Canvas.drawPath` 配合某些特殊 `PathEffect`、`Shader` 组合）在 GPU 硬件管线中实现成本极高，因此早年需要针对单个 View 关闭硬件加速（`view.setLayerType(View.LAYER_TYPE_SOFTWARE, null)`）。

如今 Android 10+ 全面切换至 Skia GPU 后端（SkiaGL / SkiaVulkan） 后，几乎所有 2D API 均已完美支持硬件加速。

**2. 离屏缓冲（`LAYER_TYPE_HARDWARE`）的动画性能魔法**

当一个复杂的 `ViewGroup` 需要执行整体透明度渐变（`alpha`）或旋转缩放动画时，如果开启 `LAYER_TYPE_HARDWARE`，GPU 会先将该 `ViewGroup` 渲染到一块独立的离屏纹理（FBO, Frame Buffer Object）中。

在后续每一帧动画中，GPU 无需重新光栅化内部几十个子 View，只需直接对这块现成的纹理贴图做矩阵旋转或透明度混合即可，性能提升数倍（注意：动画结束后需及时切回 `LAYER_TYPE_NONE` 释放显存）。

## 性能优化抓手--卡顿归因

在硬件加速下，录制与执行的异步耗时分离，UI 线程执行 onDraw(RecordingCanvas) 仅仅是把方法参数序列化存入内存列表，耗时极短。但是主线程 doFrame() 耗时短，绝不代表不会掉帧。三类典型后台阻塞陷阱：

1. **回放光栅化昂贵**：复杂的贝塞尔曲线 canvas.drawPath()、抗锯齿 canvas.clipPath() 以及大半径阴影绘制，在 UI 线程录制时几乎零耗时，但在 RenderThread 回放并交由 GPU 光栅化时会消耗大量算力。
2. **SYNC 阶段大纹理上传阻塞**：首次绘制超高分辨率 Bitmap 时，必须在 syncFrameState() 阶段将位图数据从系统内存上传至 GPU 显存（uploadTexture），导致 UI 线程与 RenderThread 双双被长时间阻塞。
3. **onDraw 内存抖动引发 GC 抢占**：在 onDraw() 中频繁 new Paint() 或创建临时对象，虽不直接拖慢单次录制，但会频繁触发后台并发 GC，导致 RenderThread 在 SYNC 阶段因等待内存分配锁而发生卡顿。

## 常见问题解答

**1、invalidate()、postInvalidate() 和 requestLayout() 的区别是什么？**

- invalidate()：在主线程调用，用于 View 外观变化但尺寸位置不变（如改文字颜色）。标记 PFLAG_DIRTY，跳过 Measure 和 Layout，仅触发 Draw 阶段重新录制 RenderNode。
- postInvalidate()：可在子线程调用，内部通过 Handler 切换到主线程，最终还是调用 invalidate()。
- requestLayout()：用于 View 尺寸或位置发生变化（如动态改宽高、显隐子 View）。标记 PFLAG_FORCE_LAYOUT 并逐级向上冒泡到 ViewRootImpl，必定触发 Measure 和 Layout；注意：不一定触发 Draw（只有布局后尺寸或位置确实发生改变时，才会顺带触发 invalidate() 执行绘制）。

**2、调用 requestLayout() 或 invalidate() 后，界面会立刻刷新吗？底层发生了什么？**

不会立刻刷新，而是预约下一次硬件 VSYNC 信号。

关键链路：

 1. 请求顺着 mParent 一路向上冒泡到顶级容器 ViewRootImpl。
 2. ViewRootImpl.scheduleTraversals() 先向主线程 MessageQueue 插入一个同步屏障（SyncBarrier），拦截后续所有普通同步消息，确保 UI 绘制拥有最高优先级。
 3. 向 Choreographer 注册 CALLBACK_TRAVERSAL 回调，并底层申请下一次 VSYNC-app 信号。
 4. VSYNC 到达时，Choreographer.doFrame() 严格按 INPUT（输入） → ANIMATION（动画） → INSETS_ANIMATION → TRAVERSAL（绘制） 的顺序执行任务；在 doTraversal() 开头移除同步屏障后，才真正进入 performTraversals()。

**3、为什么修改 TextView 文本后立刻调用 handler.post()，在 Runnable 里能拿到最新的 getWidth()？**

这是 MessageQueue 同步屏障（SyncBarrier） 保证的隐式时序契约（Android 17 源码注释中也明确将其定义为 Load-Bearing Behavior）。

setText() 触发 requestLayout() 并插入了同步屏障；紧接着 handler.post() 发送的是普通同步消息，它会被同步屏障挡在队列后面，直到 VSYNC 到来执行完 performTraversals()（测量和布局完成）并移除同步屏障后，该 Runnable 才会被取出执行。

**4、Android 17（API 37）对 scheduleTraversals() 做了什么重要重构？**

引入了基于 64 位 AtomicLong mTraversalState 的无锁有限状态机，彻底修复了潜伏多年的「同步屏障泄漏导致主线程假死 ANR」的并发漏洞。

早期版本多线程并发触发刷新时容易重复调用 postSyncBarrier() 并覆盖 token，导致孤儿屏障永久卡死主线程。Android 17 采用 两阶段 CAS + 版本号防 ABA（先 CAS 抢占过渡态，唯一赢家再插屏障；二阶段 CAS 发布 token，若期间被 unscheduleTraversals() 并发取消导致版本号变化，立刻自我清理刚插入的屏障）。

**5、MeasureSpec 的构成及父子尺寸协商规则？**

MeasureSpec 是一个 32 位 int 整型（减少对象创建开销），高 2 位存 Mode，低 30 位存 Size。ViewGroup.getChildMeasureSpec() 来确定子 View 的宽高，由父 View 的 Mode 和 子 View 的 Layoutparams 共同确定。

**6、自定义 View 中 wrap_content如何实现？**

自定义 View 直接继承 View 时，必须在 onMeasure 中手动处理 AT_MOST（WRAP_CONTENT），否则默认实现会让 WRAP_CONTENT 等同于 MATCH_PARENT。核心做法是重写 onMeasure(int widthMeasureSpec, int heightMeasureSpec)，当测量模式为 MeasureSpec.AT_MOST 时，指定一个合理的默认尺寸（内容实际所需宽高），并通过 setMeasuredDimension() 保存结果。

**7. 为什么 RelativeLayout 性能通常比 LinearLayout 差？LinearLayout 什么时候也会测两次？**

见上文

**8、getMeasuredWidth() 和 getWidth() 有什么区别？在 Activity.onCreate() 里能直接获取宽高吗？**

见上文

**9、View.draw() 的完整执行顺序是什么？自定义 ViewGroup 时为什么有时不会回调 onDraw()？**

drawBackground()（背景） → 保存渐变图层（可选） → onDraw()（自身内容） → dispatchDraw()（子 View） → 还原渐变图层（可选） → onDrawForeground()（前景与滚动条）。

ViewGroup 不调 onDraw() 的原因：在 ViewGroup 构造函数中默认设置了 WILL_NOT_DRAW 标志位，跳过自身的 onDraw() 直接执行 dispatchDraw() 以优化性能。若需在自定义 ViewGroup 的 onDraw() 中画图，必须主动调用 setWillNotDraw(false) 或为其设置一个背景（setBackground 会清除该标志位）。

**10、硬件加速相比软件绘制为什么更快？**

硬件加速是将原本在 CPU 主线程串行执行的像素光栅化（Rasterization），转移到专门负责并行图形计算的 GPU 上异步完成。

三大性能红利：

- 双线程异步解耦：UI 线程只通过 RecordingCanvas 把绘制操作录制为轻量的矢量指令（DisplayList）存入各自的 RenderNode；短暂同步（syncAndDrawFrame）给 Native 渲染线程 RenderThread 后，UI 线程立刻解放去响应触摸事件，后续 GPU 光栅化完全在后台异步执行。
- 局部刷新零冗余：每个 View 拥有独立的 RenderNode，页面局部刷新时，未变动的兄弟 View 直接复用上一帧录制好的 DisplayList，根本不会重新执行 onDraw()。
- 独立属性动画：部分变换动画（如平移、缩放、透明度）同步后可由 RenderThread 直接在 Native 层修改 RenderNode 矩阵并交由 GPU 渲染，即使主线程轻微卡顿，动画依然满帧。

---
*参考*  

frameworks/base/core/java/android/view/Choreographer.java  
frameworks/base/core/java/android/view/ViewRootImpl.java  
frameworks/base/core/java/android/view/View.java  
frameworks/base/graphics/java/android/graphics/RecordingCanvas.java  
frameworks/base/libs/hwui/renderthread/RenderThread.cpp  
