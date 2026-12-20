# 事件分发机制

触摸交互是 Android 系统另一半核心闭环。本节以源码为主线，完整拆解手指触碰屏幕的物理电信号，如何从 Linux 内核与 `InputManagerService` 跨越进程边界抵达 `ViewRootImpl`，并在 `Activity` → `ViewGroup` → `View` 视图树中完成分发、拦截与消费的全流程。

## 底层输入系统：从硬件中断到应用进程唤醒

触摸事件在进入 `Activity` 之前，必须经过 Linux 内核驱动 --> `SystemServer` 进程（`InputManagerService`） --> 应用进程（`ViewRootImpl`） 的跨进程接力。

### 双线程架构：`InputReader` 与 `InputDispatcher`

在 `SystemServer` 启动时创建的 `InputManagerService`（IMS）底层运行着两个高优先级 Native 线程，二者通过生产者-消费者队列（`QueuedInputListener`）解耦：

```text
[屏幕硬件中断] ──> Linux 内核 (/dev/input/eventX)
                        │  (epoll 监听硬件节点)
                        ▼
             【InputReader 线程】(生产者)
             1. EventHub::getEvents() 读取原始 RawEvent
             2. InputMapper 加工翻译（坐标映射、多点触控解析）为 NotifyMotionArgs
             3. 写入队列通知 InputDispatcher
                        │
                        ▼
           【InputDispatcher 线程】(消费者)
             1. 命中测试（Hit-Test）：结合 WMS 同步的 InputWindowInfo 锁定目标窗口
             2. 权限与策略校验（PhoneWindowManager::interceptMotionBeforeQueueing）
             3. 通过 InputChannel (Unix Domain Socket Pair) 写入目标应用进程
             4. 启动 5 秒 ANR 倒计时监控（等待应用回传 finishInputEvent）
```

* **`InputReader`（原始数据加工厂）**：内部持有 **`EventHub`**，通过 Linux 的 `inotify` 监控 `/dev/input` 设备节点的插拔，通过 **`epoll`** 阻塞监听触摸屏硬件中断。读取到原始的 `struct input_event`（坐标 X/Y、压力值、按下/抬起信号）后，交由 `TouchInputMapper` 转换为统一的 `NotifyMotionArgs` 事件。
* **`InputDispatcher`（全局路由与 ANR 守门员）**：
  1. **目标窗口命中测试（Hit-Test）**：`SurfaceFlinger` / `WMS` 会将屏幕上所有可见窗口的几何边界（`TouchRegion`）、层级（Z-Order）以及特殊标志位（如 `FLAG_NOT_TOUCHABLE`、`FLAG_NOT_FOCUSABLE`）实时同步给 `InputDispatcher`。`InputDispatcher` 根据触摸坐标自顶向下匹配，找到接收该事件的目标窗口。
  2. **`InputChannel` 跨进程通信**：创建窗口（`ViewRootImpl.setView()`）时，系统会创建一对全双工的 **Unix Domain Socket Pair（`InputChannel`）**，一端留给 `InputDispatcher`（Server 端），另一端通过 Binder 传给应用进程的 `ViewRootImpl`（Client 端）。
  3. **输入无响应（Input ANR）的底层触发点**：`InputDispatcher` 把事件塞入应用侧的 `InputChannel` 后，会将该事件加入等待队列（`waitQueue`）并记录时间戳。如果应用主线程因为耗时操作卡住，未能在 **5 秒**内处理完事件并通过 `InputChannel` 发回 `FINISHED` 确认信号，`InputDispatcher` 就会直接触发 **Input Dispatching Timed Out（5 秒 ANR）**。

---

## 二、 应用进程入口：从 `ViewRootImpl` 到 `DecorView`

应用进程主线程的 `Looper` 通过 **`epoll`** 同时监听着主线程 `MessageQueue` 的管道（`wakeEventFd`）和 `InputChannel` 的 Socket 文件描述符（`WindowInputEventReceiver`）。

1. **唤醒主线程与事件入队**：当 Socket 收到数据，`WindowInputEventReceiver.onInputEvent()` 在主线程被回调，封装成 `QueuedInputEvent` 交由 `ViewRootImpl` 的责任链 **`InputStage`** 依次处理（如输入法前置拦截 `ImeInputStage`）。
2. **垂直传递至 `Activity`**：未经输入法消费的触摸事件最终到达 `ViewPostImeInputStage.processPointerEvent()`，直接调用 **`mView.dispatchPointerEvent(event)`**（`mView` 即 `DecorView`）。
3. **为什么事件先经过 `Activity` 再回到 `DecorView`？**
   * `DecorView.dispatchTouchEvent()` 内部会获取当前窗口的 `Window.Callback`（即 **`Activity` 本身**），调用 `cb.dispatchTouchEvent(event)`。
   * `Activity.dispatchTouchEvent()` 先调用 `onUserInteraction()`（用于屏保/无操作统计），紧接着调用 **`getWindow().superDispatchTouchEvent(ev)`** -> `PhoneWindow.superDispatchTouchEvent()` -> **`mDecor.superDispatchTouchEvent(event)`** -> `ViewGroup.dispatchTouchEvent(event)`。
   * 至此，事件正式进入整个 UI 视图树的“U 型”分发循环；如果整棵 View 树没有任何一个 View 消费该事件（返回 `false`），事件会原路返回给 `Activity.onTouchEvent(ev)` 做最终兜底处理。

---

## 三、 View 树核心分发与拦截源码剖析（`ViewGroup` & `View`）

整个 View 树的事件分发遵循经典的**责任链与组合模式**，核心围绕三个方法协同工作：

* **`dispatchTouchEvent(MotionEvent ev)`**：负责事件分发的总控调度。
* **`onInterceptTouchEvent(MotionEvent ev)`**：**仅 `ViewGroup` 拥有**，决定是否半路截断事件交给自己处理。
* **`onTouchEvent(MotionEvent ev)`**：具体执行点击、长按、滑动等交互逻辑，返回 `true` 表示“我消费了该事件”。

### 1. 事件序列（Event Sequence）与 `mFirstTouchTarget` 链表

一次完整的手势操作称为一个**事件序列**：**以 `ACTION_DOWN` 开始，中间包含零个或多个 `ACTION_MOVE`，以 `ACTION_UP` 或 `ACTION_CANCEL` 结束**。

`ViewGroup` 内部维护了一个至关重要的单向链表 **`TouchTarget mFirstTouchTarget`**，用于记录**在 `ACTION_DOWN` 阶段成功捕获并消费了事件的子 View**（支持多指触控，每个手指 ID 对应一个 `TouchTarget` 节点）。

### 2. `ViewGroup.dispatchTouchEvent()` 四阶段核心源码拆解

```java
// frameworks/base/core/java/android/view/ViewGroup.java (核心主干提炼)
@Override
public boolean dispatchTouchEvent(MotionEvent ev) {
    boolean handled = false;
    final int action = ev.getAction();
    final int actionMasked = action & MotionEvent.ACTION_MASK;

    // 【阶段 1】ACTION_DOWN 初始化：重置历史状态，开启全新事件序列
    if (actionMasked == MotionEvent.ACTION_DOWN) {
        cancelAndClearTouchTargets(ev); // 清空上一轮残留的 mFirstTouchTarget
        resetTouchState();              // 重置 FLAG_DISALLOW_INTERCEPT 等标志位
    }

    // 【阶段 2】拦截判断（决定 ViewGroup 是否亲自拦截）
    final boolean intercepted;
    if (actionMasked == MotionEvent.ACTION_DOWN || mFirstTouchTarget != null) {
        // 检查子 View 是否调用了 requestDisallowInterceptTouchEvent(true)
        final boolean disallowIntercept = (mGroupFlags & FLAG_DISALLOW_INTERCEPT) != 0;
        if (!disallowIntercept) {
            intercepted = onInterceptTouchEvent(ev);
            ev.setAction(action); // 防止子类篡改 action
        } else {
            intercepted = false;
        }
    } else {
        // 既不是 DOWN，且 mFirstTouchTarget 为空（说明 DOWN 时没有子 View 接盘），默认直接拦截！
        intercepted = true;
    }

    // 【阶段 3】未拦截且为 DOWN 事件：遍历子 View 寻找接盘侠（构建 mFirstTouchTarget）
    final boolean canceled = resetCancelNextUpFlag(this) || actionMasked == MotionEvent.ACTION_CANCEL;
    TouchTarget newTouchTarget = null;
    boolean alreadyDispatchedToNewTouchTarget = false;

    if (!canceled && !intercepted) {
        if (actionMasked == MotionEvent.ACTION_DOWN || ...) {
            final int childrenCount = mChildrenCount;
            if (childrenCount != 0) {
                // 按 Z-order（Elevation / 绘制顺序）逆序遍历子 View，最上层的优先接收事件
                final ArrayList<View> preorderedList = buildTouchDispatchChildList();
                for (int i = childrenCount - 1; i >= 0; i--) {
                    final View child = getAndVerifyPreorderedView(preorderedList, children, i);
                    // 校验可见性（VISIBLE 或正在播动画）以及触摸坐标是否落入 child 边界内
                    if (!child.canReceivePointerEvents() || !isTransformedTouchPointInView(x, y, child, null)) {
                        continue;
                    }
                    // 递归调用子 View 的 dispatchTouchEvent
                    if (dispatchTransformedTouchEvent(ev, false, child, idBitsToAssign)) {
                        // 子 View 返回 true 消费成功！将其加入 mFirstTouchTarget 链表并跳出循环
                        newTouchTarget = addTouchTarget(child, idBitsToAssign);
                        alreadyDispatchedToNewTouchTarget = true;
                        break;
                    }
                }
            }
        }
    }

    // 【阶段 4】后续事件派发（MOVE / UP）或自身兜底处理
    if (mFirstTouchTarget == null) {
        // 情况 A：没有任何子 View 消费事件（DOWN 时全返回 false，或 ViewGroup 自己拦截了 DOWN）
        // 传入 child = null，直接调用 super.dispatchTouchEvent(ev)（即 View.dispatchTouchEvent）自己处理！
        handled = dispatchTransformedTouchEvent(ev, canceled, null, TouchTarget.ALL_POINTER_IDS);
    } else {
        // 情况 B：存在已捕获事件的子 View（mFirstTouchTarget != null）
        TouchTarget target = mFirstTouchTarget;
        while (target != null) {
            final TouchTarget next = target.next;
            if (alreadyDispatchedToNewTouchTarget && target == newTouchTarget) {
                handled = true; // DOWN 阶段刚刚已经分发过了，直接标记 handled
            } else {
                // 关键点：如果后续 MOVE 阶段父容器突然决定拦截（intercepted == true），
                // cancelChild 会为 true，向子 View 发送 ACTION_CANCEL 并将其移出 mFirstTouchTarget！
                final boolean cancelChild = resetCancelNextUpFlag(target.child) || intercepted;
                if (dispatchTransformedTouchEvent(ev, cancelChild, target.child, target.pointerIdBits)) {
                    handled = true;
                }
                if (cancelChild) {
                    // 移出链表，mFirstTouchTarget 变为 null，再下一个 MOVE 到来时父容器将直接自己处理
                    mFirstTouchTarget = next;
                }
            }
            target = next;
        }
    }
    return handled;
}
```

#### 从上述源码中提炼出的 4 条铁律（面试必考）：
1. **`onInterceptTouchEvent` 的触发剪枝优化**：一旦父容器在 `ACTION_DOWN` 时拦截了事件（`mFirstTouchTarget == null`），后续所有的 `ACTION_MOVE`、`ACTION_UP` **再也不会调用 `onInterceptTouchEvent()`**，而是直接交给父容器自己的 `onTouchEvent()` 处理。
2. **`requestDisallowInterceptTouchEvent(true)` 对 `ACTION_DOWN` 无效**：因为每次 `ACTION_DOWN` 到来时，阶段 1 的 `resetTouchState()` 都会无条件清除 `FLAG_DISALLOW_INTERCEPT` 标志位；该请求只能阻止父容器拦截后续的 `MOVE` 和 `UP` 事件。
3. **同一事件序列的“从一而终”原则**：如果某个子 View 在 `ACTION_DOWN` 时返回 `false`（不消费），那么后续所有的 `MOVE` 和 `UP` 都不会再传给它。
4. **倒序遍历与 Z-Order 优先级**：分发子 View 时按 `Z` 轴（`elevation` + `translationZ`）从高到低遍历，视觉上盖在最上面的控件永远最先获得触摸响应。

### 3. `View.dispatchTouchEvent()` 内部优先级与点击事件触发

当事件最终到达叶子节点 `View`（或 `ViewGroup` 自己处理）时，进入 `View.dispatchTouchEvent()`，其内部严格遵循 **4 级消费优先级**：

```text
1. OnTouchListener.onTouch()（优先级最高！前提：View 处于 ENABLED 状态）
       │  返回 true ──> 事件直接消费结束，不再往下走！
       ▼  返回 false
2. View.onTouchEvent()
       │  ├─> 只要 View 是 CLICKABLE 或 LONG_CLICKABLE（哪怕处于 DISABLED 状态！），最终必返回 true 消费事件
       │  ├─> ACTION_DOWN 时：设置 PRESSED 按压状态，发送 400ms 延迟消息检测长按（CheckForLongPress）
       │  ├─> ACTION_MOVE 时：检测手指是否移出 View 边界，移出则取消长按与按压态
       │  └─> ACTION_UP 时：移除长按检测，若未触发长按且处于按压态，通过 post(mPerformClick) 触发点击回调
       ▼
3. OnClickListener.onClick()（优先级最低，在 ACTION_UP 阶段才触发）
```

> **经典高频细节**：如果一个 `Button` 设置了 `setEnabled(false)`，同时给它注册了 `OnTouchListener` 和 `OnClickListener`，此时点击按钮，**`OnTouchListener.onTouch()` 不会执行**（因为源码前置判断 `(mViewFlags & ENABLED_MASK) == ENABLED`），但 **`View.onTouchEvent()` 依然会执行并消费掉该事件**（返回 `true`，拦截事件继续向后冒泡），只是不会触发 `onClick()`。

---

## 四、 典型实战机制：`ACTION_CANCEL` 与滑动冲突解决

### 1. `ACTION_CANCEL` 的三种典型触发场景

`ACTION_CANCEL` 代表当前手势序列被外部因素强制中断，子 View 收到后应立即恢复按压态（如按钮取消高亮）并停止后续滑动计算：

1. **父容器半路拦截（最常见）**：子 View 消费了 `ACTION_DOWN`，但在随后的 `ACTION_MOVE` 中满足了父容器的滑动阈值（如 `RecyclerView` 触发纵向滚动），父容器 `onInterceptTouchEvent` 返回 `true`，此时父容器源码阶段 4 会向子 View 派发一个 `ACTION_CANCEL`（且 `ViewGroup` 自身的 `onTouchEvent` 在这一帧不会收到该 `MOVE`，从下一个 `MOVE` 才开始正式接管）。
2. **系统级中断**：手势滑动过程中突然弹出系统来电对话框、权限弹窗、锁屏或通知栏下拉。
3. **子 View 生命周期或状态突变**：正在接收事件序列的子 View 被动态 `removeView()` 或设置为 `GONE`（触发 `resetCancelNextUpFlag`）。

### 2. 滑动冲突的两种标准解决方案

当内外两层均可滑动的容器嵌套时（如 `ViewPager2` 嵌套 `RecyclerView`、上下滑动容器嵌套左右轮播图），滑动冲突本质上只有两种解决模型：

| 解决模型 | 核心思想 | 代码落地位置与模板 | 适用场景 |
| :--- | :--- | :--- | :--- |
| **外部拦截法（推荐）** | **父容器说了算**。事件先经过父容器的 `onInterceptTouchEvent()`，父容器根据业务需求（如横向位移 `|dx| > |dy|`）决定自己拦截还是放行。 | 仅需重写父容器的 **`onInterceptTouchEvent()`**：<br>• `ACTION_DOWN`：**必须返回 `false`**（否则后续所有事件直接被父容器吞掉，子 View 永远收不到）；<br>• `ACTION_MOVE`：满足父容器滑动条件返回 `true`（拦截），否则返回 `false`；<br>• `ACTION_UP`：**必须返回 `false`**（否则子 View 的点击事件 `onClick` 无法触发）。 | 绝大多数常规内外层方向冲突（如上下滑动嵌左右轮播），逻辑内聚在父容器，代码最简洁。 |
| **内部拦截法** | **子 View 说了算**。父容器默认不拦截任何事件，由子 View 在 `dispatchTouchEvent()` 中判断：需要自己滑动时禁止父容器拦截，不需要时主动把事件交还给父容器。 | 1. 子 View 重写 **`dispatchTouchEvent()`**：<br>• `ACTION_DOWN` 调用 `parent.requestDisallowInterceptTouchEvent(true)`；<br>• `ACTION_MOVE` 判断若需父容器接管，调用 `parent.requestDisallowInterceptTouchEvent(false)`。<br>2. 父容器重写 **`onInterceptTouchEvent()`**：除 `ACTION_DOWN` 返回 `false` 外，其余事件默认返回 `true`。 | 复杂手势仲裁（如地图控件嵌套、需要精细区分多指或边缘手势的场景）。 |

---

## 五、 本节高频面试题速查

1. **触摸事件是如何从内核传递到 `Activity` 的？`Input ANR` 是怎么触发的？**
   * **答**：内核驱动触发硬件中断写入 `/dev/input/eventX` → `InputReader` 通过 `epoll` 监听 `EventHub` 读取原始数据并翻译为 `NotifyMotionArgs` → `InputDispatcher` 结合 WMS 同步的窗口信息进行命中测试（Hit-Test），通过全双工 Unix Domain Socket（`InputChannel`）唤醒应用主线程的 `Looper` → 经 `ViewRootImpl` 的 `InputStage` 责任链传递给 `DecorView` 并回调 `Activity.dispatchTouchEvent()`。`InputDispatcher` 发送事件后会启动 **5 秒倒计时**，若应用未在 5 秒内完成处理并返回 `FINISHED` 信号，即触发输入分发超时 ANR。
2. **为什么事件先传递给 `Activity`，而不是直接交给 `DecorView`？**
   * **答**：底层 `ViewRootImpl` 确实是先调用 `DecorView.dispatchPointerEvent()`，但 `DecorView` 重写了 `dispatchTouchEvent()`，优先通过 `Window.Callback`（即 `Activity`）将事件交给 `Activity.dispatchTouchEvent()`，以便 `Activity` 响应 `onUserInteraction()` 并在整棵 View 树未消费事件时执行 `Activity.onTouchEvent()` 兜底。
3. **子 View 调用 `requestDisallowInterceptTouchEvent(true)` 一定能阻止父容器拦截事件吗？**
   * **答**：**不能阻止 `ACTION_DOWN`，但能阻止后续的 `MOVE` 和 `UP`**。因为每次 `ACTION_DOWN` 到来时，`ViewGroup.dispatchTouchEvent()` 开头都会执行 `resetTouchState()` 无条件清除 `FLAG_DISALLOW_INTERCEPT` 标志位。
4. **父容器在 `ACTION_MOVE` 阶段半路拦截事件时，子 View 和父容器分别会收到什么事件？**
   * **答**：子 View 会收到一个 **`ACTION_CANCEL`** 并被移出 `mFirstTouchTarget` 链表；父容器在**当前这一帧 `MOVE` 中不会执行自己的 `onTouchEvent()`**，而是从**下一个 `ACTION_MOVE`** 开始正式接管并执行自己的 `onTouchEvent()`。
5. **外部拦截法中，父容器的 `onInterceptTouchEvent()` 在 `ACTION_DOWN` 和 `ACTION_UP` 时为什么必须返回 `false`？**
   * **答**：若 `ACTION_DOWN` 返回 `true`，`mFirstTouchTarget` 为空，后续所有事件都直接交给父容器，子 View 彻底失去响应机会；若 `ACTION_UP` 返回 `true`，父容器会向子 View 发送 `ACTION_CANCEL` 替代 `ACTION_UP`，导致子 View 内部的 `mPerformClick` 无法触发，`OnClickListener.onClick()` 失效。

---
*参考*  

Native 输入读取与分发（SystemServer）：

- `frameworks/native/services/inputflinger/reader/EventHub.cpp`（`epoll` 监听 `/dev/input` 硬件事件）
- `frameworks/native/services/inputflinger/reader/InputReader.cpp`（原始事件加工）
- `frameworks/native/services/inputflinger/dispatcher/InputDispatcher.cpp`（窗口命中测试、Socket 派发与 5s ANR 监控）

Java 层窗口与视图树分发：

- `frameworks/base/core/java/android/view/ViewRootImpl.java`（查看 `WindowInputEventReceiver` 与 `ViewPostImeInputStage`）
- `frameworks/base/core/java/android/app/Activity.java`（`dispatchTouchEvent` 与 `onUserInteraction`）
- `frameworks/base/core/java/android/view/ViewGroup.java`（`dispatchTouchEvent`、`onInterceptTouchEvent` 与 `mFirstTouchTarget` 链表）
- `frameworks/base/core/java/android/view/View.java`（`dispatchTouchEvent` 与 `onTouchEvent`）
