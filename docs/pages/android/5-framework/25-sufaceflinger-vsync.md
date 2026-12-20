# SurfaceFlinger 与 VSync

在 `RenderThread` 驱动 GPU 完成光栅化、调用 `queueBuffer()` 提交画布之后，画面需要跨越进程边界，与状态栏、导航栏、壁纸等其他系统窗口按层级叠加合成，最终点亮屏幕物理像素。

![渲染全景图](../../../img/framework-render.jpg)

## 图形数据同步机制

应用进程（生产者）与系统进程 `SurfaceFlinger`（消费者）运行在完全隔离的虚拟内存空间中。为了在不发生内存拷贝（Zero-Copy）的前提下高效传递数百万像素的画面，Android 建立了一套严密的跨进程句柄映射与共享内存流水线。

### 核心对象

```text
【App 进程】                          【SystemServer (WMS)】            【SurfaceFlinger 进程】
ViewRootImpl
  ├─> mSurfaceControl (Java/Native) ──(Binder)──> WindowStateAnimator ──(Binder)──> Layer (图层对象)
  └─> mSurface ──> BLASTBufferQueue (Producer) ─────────(共享 GraphicBuffer fd)──────> Layer::mBufferInfo (Consumer)
```

- **`SurfaceControl`（控制面句柄）**：持有 SurfaceFlinger 中对应 `Layer` 的 Binder 引用（`IBinder mHandle`??）。应用或 WMS 调整窗口的位置（Position）、大小（Crop）、层级（Z-Order）、透明度（Alpha）、圆角与阴影等几何属性，全部通过 `SurfaceControl.Transaction` 修改 `Layer` 状态。
- **`Surface`（数据面句柄）**：封装了指向缓冲队列生产者端（`IGraphicBufferProducer`）的引用。`RenderThread` 通过 `Surface` 不断申请和提交包含像素数据的 `GraphicBuffer`。
- **`Layer`（合成基本单元）**：`SurfaceFlinger` 中的核心对象（现代架构统一为 `BufferStateLayer` 演进体系）。每个可见窗口（如 App 主窗口、`SurfaceView`、状态栏、输入法、系统弹窗）在 `SurfaceFlinger` 中都对应一个独立的 `Layer`。

### 零拷贝共享内存

**`GraphicBuffer` 与 `Gralloc`**：`GraphicBuffer` 本质是一块由底层硬件抽象层 `Gralloc`（Graphics Memory Allocator） 分配的 DMA-BUF / ION 共享物理内存。同一块物理显存会同时映射到应用进程（CPU/GPU 可写）与 `SurfaceFlinger` / 显示控制器（GPU/DPU 可读）的虚拟地址空间中，跨进程传递的仅仅是一个轻量级的文件描述符（`fd`）句柄，彻底避免动辄几十 MB 的像素内存拷贝（Zero-Copy）。

### 16KB 内存页底层影响

**16KB 内存页大小（Page Size）对图形缓冲的底层增益**：在 Android 15/16+ 全面支持的 16KB 内存页环境下，单块高分辨率（如 2K/120Hz）`GraphicBuffer` 往往占用 10MB~15MB 连续/离散物理显存。内存页从 4KB 升级至 16KB 后，单块 Buffer 所需的页表项（PTE）数量直接减少为原来的 1/4，显著降低了 GPU 与显示控制器（DPU）在跨进程映射和扫描大块显存时的 TLB 缓存未命中（TLB Miss） 率与缺页中断（Page Fault）开销，直接提升了高刷大屏设备的帧率稳定性。

### 无锁异步硬件同步 `SyncFence`

**无锁异步硬件同步（`SyncFence`）**：在渲染管线中，CPU（`RenderThread`）、GPU（图形渲染管线）和 DPU（屏幕显示控制器）是三个完全异步工作的硬件单元。Android 引入内核级的 `SyncFence`（基于 Linux `dma_fence`） 实现零 CPU 阻塞的硬件接力：

```text
时刻 T1: RenderThread 向 GPU 提交渲染指令，立刻返回（不等 GPU 画完！）
         └─> 调用 queueBuffer()，同时生成一个未触发的 AcquireFence，随 Buffer 交给 SurfaceFlinger

时刻 T2: SurfaceFlinger 收到 Buffer，并不在 CPU 上干等，而是直接把 AcquireFence 传给 HWC / DPU
         └─> GPU 在后台完成光栅化后，硬件自动触发 AcquireFence 信号 -> DPU 硬件随即开始读取显示

时刻 T3: 下一个 VSYNC 到来，屏幕切换到新帧；HWC 返回一个 ReleaseFence 给旧 Buffer
         └─> 等 DPU 彻底扫描完旧 Buffer 后触发 ReleaseFence -> App 的 RenderThread 才能复用该 Buffer
```

### 现代架构演进 `BLASTBufferQueue`

**早期架构（Android 11 及以前）**：`BufferQueue` 服务端（`BufferQueueCore`）驻留在 `SurfaceFlinger` 进程中。App 每次 `dequeueBuffer` / `queueBuffer` 都要跨进程 Binder 通信；且当窗口大小改变（如旋转屏幕、分屏拖拽）时，App 提交的新尺寸 Buffer 与 WMS 调整的窗口位置属性分属两条独立通道，极易出现画面短暂拉伸、撕裂或黑边不同步。

**现代架构（Android 12+ 引入 `BLAST` — Buffer as LayerState）**：`BufferQueue` 整个搬进了应用进程内部，由 `ViewRootImpl` 持有的 `BLASTBufferQueue` 直接管理：

```text
【应用进程 (App Process)】
RenderThread (Producer)
  ├─> 1. dequeueBuffer()   // 本地直接从 BLASTBufferQueue 获取空闲 GraphicBuffer（无需跨进程 Binder）
  ├─> 2. GPU 光栅化渲染    // GPU 将像素写入共享显存 GraphicBuffer
  └─> 3. queueBuffer()     // 归还 Buffer，触发 BLASTBufferQueue::onFrameAvailable()
        └─> 4. 构造 Transaction // 将 GraphicBuffer + 窗口位置/裁剪/矩阵属性打包进同一个 Transaction
              │
              ▼  (单次 Binder 跨进程原子提交)
【系统进程 (SurfaceFlinger)】
SurfaceFlinger (Consumer)
  └─> 5. applyTransaction() // 画面内容与几何属性在同一帧原子生效，彻底消除尺寸不同步
```

## 多图层合成管线

手机屏幕上同时显示的往往不止一个窗口（壁纸、当前 App 窗口、状态栏、导航栏、悬浮窗、输入法）。`SurfaceFlinger` 的核心职责就是：在每个 `VSYNC-sf` 周期，收集所有可见 `Layer` 的最新 `GraphicBuffer`，将它们按 Z-order（层级顺序）混合叠加成最终的一帧完整画面。

### `SurfaceFlinger` 核心合成主循环

当 `VSYNC-sf` 脉冲到达 `SurfaceFlinger` 主线程时，会触发核心调度方法 `SurfaceFlinger::onMessageInvalidate()` / `composite()`，整个合成管线严格分为 **五大阶段**：

```cpp
// frameworks/native/services/surfaceflinger/SurfaceFlinger.cpp
void SurfaceFlinger::composite(nsecs_t frameTime, int64_t vsyncId) {
    // 1. 提交事务与锁存新帧（Latch Buffer）
    // 取出应用队列头部 GraphicBuffer；若其 AcquireFence 尚未触发（GPU 还没画完），直接跳过本帧延后至下个 VSYNC，绝不阻塞主循环
    commit(frameTime, vsyncId, ...);
    
    // 2. 收集可见图层与遮挡剔除（Rebuild Layer Stacks & Occlusion Culling）
    // 计算每个图层的可见区域（Visible Region）；若不透明图层完全盖住底层壁纸/窗口，直接剔除被遮挡图层以节省算力

    // 3. 硬件合成器三步预校验（HWC Validate -> GetChangedTypes -> AcceptChanges）
    // 将所有可见图层属性发给 HWC HAL，由芯片驱动决定每个 Layer 走 Device（DPU）还是 Client（GPU）合成

    // 4. GPU 兜底合成（Client Composition，按需执行）
    // 若存在 HWC 标记为 Client 合成的图层，调用 RenderEngine（SkiaGL/SkiaVulkan）将它们渲染到 Client Target Buffer

    // 5. 提交送显（HWC Present）
    // 将最终合成指令提交给 HWC，触发显示控制器（DPU）通过 MIPI/DP 接口扫描点亮屏幕物理像素
}
```

### 硬件合成器（HWC 2/3）的三步交互状态机与合成路径对比

手机 SoC 内部有一块专门的硬件电路——显示处理单元（DPU，Display Processing Unit）。它拥有多个独立的硬件图层面（Overlay Planes），在向屏幕发送像素流的同时，直接按行实时读取多块 `GraphicBuffer` 并做硬件 Alpha 混合，不需要把混合结果写回内存。

在 `SurfaceFlinger` 与 HWC HAL 交互时，严格执行以下 三步协商状态机 + 最终送显：

1. **`validateDisplay()`（硬件能力预校验）**：`SurfaceFlinger` 将所有可见 `Layer` 的属性（格式、分辨率、旋转角度、缩放比例、Z-Order）提交给 HWC 驱动，询问芯片 DPU 哪些图层可以直接走硬件通道（`DEVICE`）。
2. **`getChangedCompositionTypes()`（获取降级变更列表）**：HWC 驱动返回一份被修改了合成类型的图层列表——对于超出 DPU 硬件通道数量（通常 4~8 层）或包含复杂特效（如高斯模糊、特殊色彩矩阵）的图层，HWC 会强行将其从 `DEVICE` 降级为 `CLIENT`。
3. **`acceptDisplayChanges()`（确认变更并准备混合）**：`SurfaceFlinger` 接收并确认 HWC 的降级决策；若存在 `CLIENT` 图层，先调用基于 GPU 的 **`RenderEngine`** 把这些图层混合渲染进一块单独的 `Client Target` 缓冲区中，最后再通过 `presentDisplay()` 将 `Client Target` 与其余 `DEVICE` 图层一并交给 DPU 硬件叠加输出。

| 对比维度 | Device 合成（HWC 硬件合成，首选路径） | Client 合成（GPU / RenderEngine 合成，兜底路径） |
| :--- | :--- | :--- |
| **执行硬件** | 专用显示控制器硬件（**DPU / MDP**，在扫描输出到屏幕的同时实时叠加图层） | **GPU**（通过 `RenderEngine` 将多个图层先渲染到一块独立的 `Client Target` Framebuffer 中） |
| **功耗与内存带宽** | **极低**（不占用 GPU 通用算力，也无需额外读写中间缓冲区的显存带宽） | **较高**（GPU 需要把多个图层读入再写出，增加显存带宽占用与机身发热） |
| **触发条件** | 图层数量未超出 DPU 硬件通道（Overlay Pipe）上限，且变换在硬件支持范围内 | 屏幕上悬浮窗/图层过多超出 DPU 通道数、存在复杂 3D 变换、或部分图层带有特殊模糊/着色特效 |

## 缓冲区与 VSYNC

屏幕刷新率（如 60Hz 对应 16.6ms，120Hz 对应 8.3ms）是恒定的物理节拍。为了防止“屏幕正在读取显示缓冲区扫描像素时，GPU 刚好往同一块缓冲区写入新帧”导致的画面撕裂（Screen Tearing），Android 采用了多缓冲与错峰调度机制。

### 双缓冲（Double Buffering）

双缓冲（Double Buffering）包含两块缓冲区：**Front Buffer（屏幕正在读取显示）** 和 **Back Buffer（GPU 正在后台渲染）**。

**正常情况**：在 16.6ms 内 GPU 画完 Back Buffer，VSYNC 到来时二者指针互换（Page Flip），丝滑流畅。

**掉帧卡顿（Jank）连锁反应**：假设第 1 帧因为主线程耗时导致 GPU 渲染花了 20ms（超过了 16.6ms）：
  
  1. 当第 1 个 VSYNC（16.6ms）到来时，第 1 帧还没画完，屏幕只能被迫继续显示第 0 帧（发生掉帧）；
  2. 更致命的是，直到 20ms 第 1 帧画完，它占用的 Back Buffer 必须等到第 2 个 VSYNC（33.2ms）才能交换给屏幕——这意味着 在 20ms ~ 33.2ms 这整整 13.2ms 期间，两块 Buffer 全被占满，CPU 和 GPU 彻底无 Buffer 可用（`dequeueBuffer` 阻塞），只能空转干等，进而连锁拖累第 2 帧也无法按时开始！

### 三重缓冲（Triple Buffering）

当系统检测到连续掉帧、双缓冲不够用时，缓冲队列会动态扩充第 3 块缓冲区（Buffer A / B / C 轮转）：

- **提升吞吐**：即使第 1 帧超时（20ms 才画完）仍在等待下一个 VSYNC 交换，第 2 帧在 16.6ms 的 VSYNC 到来时，依然能立刻从队列里拿到空闲的 Buffer C 开始渲染，让 CPU、GPU 和屏幕扫描完全并行流水线化，大幅减少连续掉帧。
- **代价与动态策略**：三重缓冲虽然提升了吞吐流畅度，但会增加 1 帧的触控到显示延迟（Input Latency，在 60Hz 下多出 16.6ms），且多占一份高分辨率显存。因此现代 Android（尤其是 120Hz 高刷屏）平时优先维持双缓冲以保证极致跟手性，仅在检测到渲染超时时动态启用三重缓冲。

### VSYNC 错峰调度

如果 App 进程和 `SurfaceFlinger` 进程在同一个时刻收到 VSYNC 信号同时启动，App 刚要开始画，`SurfaceFlinger` 就来拿图，必然拿不到最新帧，导致画面显示延迟整整多出 1 帧。

因此，底层的 `DispSync`（现代架构中为 `VSyncPredictor` + `VSyncDispatch`） 会根据硬件 VSYNC 脉冲，衍生出两个带有相位偏移（Phase Offset）的软件 VSYNC 信号：

![VSync错峰](../../../img/framework-vsync.jpg)

- **`VSYNC-app` 先触发**：App 率先收到信号，主线程执行 `performTraversals()`，随后 `RenderThread` 驱动 GPU 光栅化并 `queueBuffer()`。
- **`VSYNC-sf` 延迟数毫秒触发**：紧接着 `SurfaceFlinger` 收到错峰信号，此时 App 的新帧刚好渲染入队完毕，`SurfaceFlinger` 立刻取出该 Buffer 与其他窗口合成并送显——**在单个 16.6ms 周期内一气呵成完成“渲染 + 合成 + 上屏”**，将显示延迟压缩到最低。

### 现代高刷屏动态帧率调度

随着 90Hz / 120Hz / 144Hz 高刷屏和 LTPO（自适应刷新率）屏幕的普及，现代 `SurfaceFlinger` 的 `Scheduler` 增加了多刷新率动态切换（VRR / FrameRate Selection）能力：

1. **App 主动投票（Frame Rate Voting）**：视频播放器（24fps/60fps）、静态阅读页（1Hz~10Hz）、高频滑动列表（120Hz）可通过 `Surface.setFrameRate()` 或 View 树的 `preferredRefreshRate` 向 `SurfaceFlinger` 声明期望帧率。
2. **全局帧率决策（`LayerHistory` 统计）**：`SurfaceFlinger` 内部的 `LayerHistory` 会持续统计每个活跃图层的实际提交频率。当用户手指停止滑动（无触控且无动画），调度器会自动将硬件刷新率从 120Hz 瞬间降至 1Hz 或 10Hz，大幅降低功耗；一旦手指再次触摸屏幕，`InputDispatcher` 会立刻通知 `SurfaceFlinger` 瞬间拉升回 120Hz。
3. **动态重算错峰偏移**：当刷新率在 120Hz（8.33ms 周期）与 60Hz（16.67ms 周期）之间切换时，`VSyncDispatch` 会动态调整 `VSYNC-app` 和 `VSYNC-sf` 的相位偏移参数，确保在不同周期预算下依然维持最低显示延迟。

## 性能归因边界

在排查真实线上或线下掉帧（Jank）问题时，必须建立清晰的归因边界认知：**系统侧合成掉帧（System Jank）并不等于应用侧渲染问题（App Jank）**。

在 Android 12+ 引入的 Perfetto `FrameTimeline` 诊断模型中，每一帧都有严格的责任边界划分：

- **`AppDeadlineMissed` 的判定终点**：系统计算应用侧实际完成时间时，取的是 `max(GPU 光栅化完成时间, Buffer 提交至 SurfaceFlinger 时间)`。只要 App 在分配给它的截止时间（Deadline）前完成渲染并入队，应用侧就不背这口锅。
- **`SurfaceFlingerDeadlineMissed`（纯系统侧合成超时）**：当屏幕上同时叠加了多个悬浮窗、画中画（PiP）、系统录屏图层、异形屏圆角遮罩时，极易耗尽芯片 DPU 的 Overlay 硬件通道，迫使大量图层回退到 `CLIENT`（GPU `RenderEngine`）进行重负载混合，导致 `SurfaceFlinger` 错过 `VSYNC-sf` 合成截止时间。

**排查与优化启示**：如果 Perfetto 中显示 App 帧块为绿色（按时交付），但系统合成轨道标红（`SurfaceFlingerDeadlineMissed`），此时盲目优化 App 内部的布局嵌套或 `onDraw()` 毫无意义，真正的根因是可见窗口/图层过多导致 GPU 合成超载，优化方向必须是精简全局窗口数量、减少不必要的透明浮层或临时关闭多余的 `SurfaceView` 实例。

## 常见问题拓展

### `SurfaceView` vs `TextureView`

理解了 `SurfaceFlinger` 的图层机制后，就能彻底看懂 `SurfaceView` 与 `TextureView` 的本质区别：

| 对比维度 | `SurfaceView` | `TextureView` |
| :--- | :--- | :--- |
| **独立 `Layer` 与 `Surface`** | **拥有独立的 `Surface` 和 `Layer`**，在 `SurfaceFlinger` 中独立参与合成，支持独立线程渲染（可走 HWC 硬件合成，效率极高）。 | **没有独立 `Surface`**，它作为普通 View 树的一部分，先渲染到离屏纹理（`SurfaceTexture`），再由 App 的 `RenderThread` 绘制进主窗口画布中。 |
| **挖洞机制与层级限制** | 默认置于应用主窗口之下，通过在主窗口对应区域“挖透明洞”透出画面；**不支持常规 View 的缩放、旋转、透明度动画及圆角裁剪**。 | 完全融入普通 View 树，**完美支持平移、旋转、缩放、透明度动画及 `RecyclerView` 列表滑动**。 |
| **性能与功耗** | **性能更高、功耗更低**（直接提交给 `SurfaceFlinger` / HWC，无需 App 主窗口二次合成），适合全屏视频播放、相机预览、大型 3D 游戏。 | **多一次 GPU 纹理采样合成开销**（且必须在开启硬件加速的窗口下使用），适合小窗口视频播放器、带复杂动画的相机/地图控件。 |

## 常见问题解答

**1、应用进程画完界面后，像素数据是如何跨进程传给 `SurfaceFlinger` 的？需要内存拷贝吗？**

**零拷贝（Zero-Copy）**。通过底层 `Gralloc` 分配的共享物理内存 `GraphicBuffer`（基于 DMA-BUF/ION），同时映射到 App 进程和 `SurfaceFlinger`/DPU 地址空间，跨进程只传递 `fd` 句柄。Android 12+ 通过应用侧的 `BLASTBufferQueue` 将 `GraphicBuffer` 与窗口位置/裁剪属性打包进同一个 `Transaction` 原子提交，彻底解决尺寸变化时的画面不同步。

**2、什么是 `SyncFence`（同步栅栏）？它起什么作用？**

`SyncFence` 是基于 Linux `dma_fence` 的无锁硬件同步信号。`AcquireFence` 确保 GPU 真正光栅化完成后 DPU 才开始读取显示；`ReleaseFence` 确保 DPU 扫描完旧帧后 App 才复用该 Buffer 写入新帧，全程无需 CPU 阻塞等待。

**3、双缓冲为什么会导致掉帧？为什么不默认一直开启三重缓冲？**

双缓冲下单帧渲染超时（如 >16.6ms）会错过当前 VSYNC 交换窗口，导致接下来十几毫秒两块 Buffer 全部被占满，CPU/GPU 无 Buffer 可用只能干等，引发连续掉帧。但三重缓冲会增加 1 帧触控到显示延迟（降低跟手性）且多占一块显存，因此现代 Android 平时维持双缓冲，仅在检测到渲染超时时动态扩充第 3 块 Buffer。

**4、什么是 `VSYNC-app` 和 `VSYNC-sf`？为什么要做错峰调度？**

系统由硬件 VSYNC 衍生出两个带相位偏移（Phase Offset）的软件信号：`VSYNC-app` 先触发唤醒 App 渲染，`VSYNC-sf` 延迟数毫秒触发唤醒 `SurfaceFlinger` 合成。错峰调度确保 App 刚完成渲染入队，`SurfaceFlinger` 紧接着取出合成，在单个 16.6ms 周期内完成“渲染 + 合成 + 上屏”，避免多延迟整整一帧。

**5、`SurfaceFlinger` 的 Device 合成与 Client 合成有什么区别？HWC 是如何协商决策的？**

Device 合成由专用显示控制器硬件（DPU）在扫描输出时实时叠加图层，功耗与带宽极低；Client 合成由 GPU（`RenderEngine`）先混合成中间帧再输出，会增加 GPU 负载和发热。HWC 通过 `validateDisplay()`（预校验） --> `getChangedCompositionTypes()`（获取降级为 `CLIENT` 的图层列表） --> `acceptDisplayChanges()`（确认变更并执行 GPU 兜底混合） 三步协议完成动态分工。

**6、`SurfaceView` 和 `TextureView` 的底层原理与适用场景区别？**

`SurfaceView` 拥有独立 `Surface` 和 `Layer`，走独立合成与 HWC 硬件通道，性能最高但不支持常规 View 变换动画（适合全屏视频、相机、游戏）；`TextureView` 无独立 `Surface`，需先画到离屏纹理再由主窗口 GPU 二次合成，性能开销略高但完美支持动画与列表滑动（适合小窗播放器、带动画的地图控件）。

---
*参考*  

应用侧缓冲与事务提交：

- `frameworks/base/libs/hwui/renderthread/CanvasContext.cpp`（查看 `draw()`、`swapBuffers()`）
- `frameworks/native/libs/gui/BLASTBufferQueue.cpp`（查看 `onFrameAvailable` 构造 `Transaction` 原子提交帧）

SurfaceFlinger 合成与 VSYNC 调度：

- `frameworks/native/services/surfaceflinger/SurfaceFlinger.cpp`（查看 `commit`、`composite` 核心合成主循环）
- `frameworks/native/services/surfaceflinger/DisplayHardware/HWComposer.cpp`（HWC 三步协议 `validateDisplay` / `presentDisplay` 实现）
- `frameworks/native/services/surfaceflinger/Scheduler/VSyncDispatchTimerQueue.cpp`（现代 `VSYNC-app` / `VSYNC-sf` 错峰调度器）
