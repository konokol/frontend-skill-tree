# 工具体系

线下性能分析的核心目标是在受控环境下复现问题，遵循“宏观系统定界 ➔ 微观代码剖析 ➔ 专项资源深挖 ➔ 自动化基准回归”的标准化路径，逐层缩小排查半径，定位性能瓶颈的真实根因。

## 全局系统调度与管线定界

当出现冷启动慢、页面切换卡顿或掉帧时，首先通过系统级跟踪工具观察全局时间轴，明确瓶颈归属（UI 线程算力过载、锁竞争、渲染管线阻塞、CPU 调度延迟或内核 I/O 阻塞）。

### [Perfetto](https://perfetto.dev)

- 定位：Android 10 及以上版本的官方主力全链路性能分析工具，全面替代传统的 SysTrace。
- 核心机制：基于内核 `ftrace`、`atrace` 及用户态数据源，低开销录制全系统范围内的进程、线程及硬件状态。
- 核心分析维度：
    - 线程状态迁移：通过时间轴色块区分线程处于实际运行（`Running`）、就绪队列等待 CPU 调度（`Runnable` 过长说明大核被抢占或系统高负载）、锁等待（`Sleeping` / `Waiting`，可点击查看具体的锁持有者线程）以及不可中断磁盘睡眠（`Uninterruptible Sleep / state=D`，通常对应同步 I/O 或页错误缺页阻塞）。
    - 渲染流水线：对齐 `VSync` 信号节拍，追踪应用进程 `Choreographer#doFrame`（measure/layout/draw）、`RenderThread` 渲染指令提交（`DrawFrame`）与系统 `SurfaceFlinger` 缓冲合成全过程，精准定位掉帧发生在 CPU 阶段还是 GPU 阶段。
    - 自动化 SQL 分析（Trace Processor）：支持通过内置的 SQL 查询引擎对庞大的二进制 Trace 文件进行编程式检索，批量统计调度延迟、锁持有时长及掉帧分布，替代纯人工肉眼排查。

### [SysTrace](https://source.android.google.cn/docs/core/tests/debug/systrace?hl=zh-cn)

- 定位：Android 9 及以下低版本机型的兼容性系统跟踪工具。
- 适用边界：底层同样依赖 `ftrace`，在老旧设备上具备良好的轻量化特性；但缺乏原生 SQL 查询能力，且最大缓冲容量与长时录制能力受限，新版本已逐步收敛至 Perfetto。

## CPU 算力与代码热点剖析

当系统级 Trace 确认目标线程长期处于 `Running` 状态（排除等锁与 I/O 阻塞）时，需下钻至函数调用栈层面定位高耗时代码。

### [Simpleperf](https://developer.android.google.cn/ndk/guides/simpleperf?hl=zh-cn)

- 定位：Android NDK 提供的底层命令行 CPU 性能分析工具（基于 Linux `perf` 子系统）。
- 核心机制：利用 CPU 硬件性能监控单元（PMU）进行周期性中断采样，直接捕获寄存器的原生调用栈。
- 核心分析维度：
    - 穿透跨语言边界：无需额外插桩即可同时还原 Java/Kotlin 字节码栈帧与 C/C++（JNI、系统库、渲染引擎）原生调用栈，是排查 Native 层算力瓶颈、硬件缓存未命中（Cache Miss）及分支预测失败的终极武器。
    - 火焰图（Flame Graph）判读：通过宽度识别耗时占比，重点区分平顶特征（单个函数内部逻辑复杂度高，需优化算法或拆异步）与多峰锯齿特征（同一函数被高频重复调用，需通过缓存或合并调用降频次）。

### [Android Studio CPU Profiler](https://developer.android.google.cn/studio/profile?hl=zh-cn)

- 定位：IDE 集成的交互式 CPU 剖析工具，提供采样与插桩两种截然不同的模式：
    - Callstack Sample（基于 Simpleperf 采样）：运行时开销极低，对应用真实执行节奏干扰小，适合录制冷启动与长链路交互，结合 `Wall Time`（墙钟总耗时）与 `CPU Time`（实际占用算力耗时）差值辅助判断线程是否存在隐性挂起。
    - Java/Kotlin Method Trace（基于字节码/ART 插桩）：记录全量方法的精确进入与退出时间戳，不会遗漏任何极短耗时的函数调用；但插桩本身会引入巨大的运行时开销，严重拖慢执行速度并放大短函数耗时比例，仅适合定位逻辑调用次数与执行路径，严禁将其绝对耗时作为优化基准。

### [btrace（RheaTrace）](https://github.com/bytedance/btrace)

- 定位：针对大型复杂客户端设计的高性能方法级 Trace 工具（字节跳动开源方案）。
- 核心机制：通过编译期轻量插桩结合底层无锁环形缓冲区（RingBuffer）异步落盘，规避了原生 Method Trace 高额的锁与序列化损耗。
- 适用场景：在复杂冷启动、重度首屏渲染场景下，在保持较低运行损耗的同时，提供比低频采样更完整、精确到方法粒度的全局调用树视图。

## 内存、图形渲染与专项资源分析

针对特定资源维度的深水区瓶颈，需配合专用分析工具进行精确诊断：

| 专项维度 | 核心工具与官方入口 | 底层机制与核心分析方法 |
| :--- | :--- | :--- |
| Java / Native 内存治理 | [Android Studio Memory Profiler](https://developer.android.google.cn/studio/profile?hl=zh-cn)<br>[Eclipse Memory Analyzer (MAT)](https://eclipse.dev/mat)<br>[Perfetto heapprofd](https://perfetto.dev/docs/data-sources/native-heap-profiler) | 堆内存分析：导出 `.hprof` 堆快照，利用支配树（Dominator Tree）排序对象的深堆大小（Retained Size）锁定内存大户，沿最短 GC Roots 引用链排查泄漏路径。<br>内存抖动排查：通过 Allocation Tracker 追踪短周期高频对象分配，消除频繁触发 Young GC 导致的掉帧。<br>Native 内存：借助 Perfetto 集成的 `heapprofd` 追踪 C/C++ 层 `malloc/free` 调用栈，排查 Native 内存泄漏与碎片化。 |
| UI 层级与 GPU 渲染 | [Android Studio Layout Inspector](https://developer.android.google.cn/studio/debug/layout-inspector)<br>[Android GPU Inspector (AGI)](https://developer.android.google.cn/agi?hl=zh-cn) | 视图层级审查：使用 Layout Inspector 实时检查 View 树深度、冗余嵌套及 3D 视图图层重叠情况。<br>图形硬件管线：对于重度动画、自定义 Shader 或游戏引擎渲染瓶颈，使用 AGI 捕获帧级 OpenGL ES / Vulkan 指令流，直接观测 GPU 硬件计数器、纹理带宽与离屏渲染（`saveLayer`）开销。 |
| 功耗与热管理 | [Battery Historian](https://github.com/google/battery-historian)<br>[Perfetto Power Counters](https://perfetto.dev) | 能耗归因：解析系统 `bugreport` 日志或支持硬件电源轨（ODPM）设备的底层电流采样数据，精确拆分 CPU 集群频点、无线电射频（Radio）高功耗唤醒频次、GPS/传感器占用及异常 `WakeLock` 持锁导致的电量流失。 |
| 包体积与静态特征 | [Android Studio APK Analyzer](https://developer.android.google.cn/studio/debug/apk-analyzer?hl=zh-cn)<br>[ClassyShark](https://github.com/google/android-classyshark) | 静态拆解：分析 DEX 方法数分布、冗余资源文件（重复图片、未开启压缩的大图）、多架构 Native `.so` 库体积占比及无用代码残留。 |

## 自动化基准测试与防劣化回归

线下人工分析解决单点问题后，需借助标准化基准测试框架将性能指标固化为可重复、抗环境干扰的自动化测试套件。

### [Jetpack Macrobenchmark](https://developer.android.google.cn/topic/performance/benchmarking/macrobenchmark-overview?hl=zh-cn)

- 定位：面向端到端用户感知场景的自动化性能测试框架。
- 核心机制：在独立测试进程中以黑盒方式驱动目标应用（需开启 `profileable` 属性以接近 Release 真实性能），自动控制冷/热/温启动状态与界面滑动交互。
- 核心价值：自动采集启动耗时（`StartupTimingMetric`）与帧耗时分布（`FrameTimingMetric`，输出 P50/P90/P95/P99 分位值）；同时支持在测试过程中生成 [Baseline Profiles（基线配置文件）](https://developer.android.google.cn/topic/performance/baselineprofiles/overview?hl=zh-cn)，驱动 ART 在安装期提前执行 AOT 编译，消除冷启动阶段的 JIT 解释执行与类加载卡顿。

### [Jetpack Microbenchmark](https://developer.android.google.cn/topic/performance/benchmarking/microbenchmark-overview?hl=zh-cn)

- 定位：面向底层纯函数、核心算法、序列化反序列化等微观代码片段的微基准测试框架。
- 核心机制：在测试执行前自动完成多轮 JIT 预热（Warmup）、锁定 CPU 时钟频率并主动触发 GC 隔离垃圾回收干扰，精确测量代码片段的微秒/纳秒级执行耗时与内存分配次数，确保算法级重构的收益具备严格的定量依据。

## 工具选型决策矩阵

```text
发现性能问题（慢 / 卡 / 耗电 / 占内存）
  ├── 现象：整体启动慢、偶发掉帧、原因未知
  │     └── 首选【Perfetto】：观察线程状态（Running vs Runnable vs Blocked vs state=D）定界根因
  ├── 现象：Perfetto 确认线程长期处于 Running（纯算力消耗）
  │     ├── 涉及 C/C++、系统底层库或需低开销长时录制 ➔【Simpleperf / AS Callstack Sample】
  │     └── 需精确还原复杂 Java 业务方法调用树 ➔【btrace (RheaTrace)】
  ├── 现象：频繁 GC 掉帧、内存持续攀升或 OOM
  │     ├── Java 层泄漏与大对象 ➔【AS Memory Profiler + MAT】
  │     └── Native 层（Bitmap/C++）内存增长 ➔【Perfetto heapprofd】
  ├── 现象：复杂动效卡顿、RenderThread 耗时过长
  │     └── 视图层级检查【Layout Inspector】➔ 深度 GPU 管线分析【AGI】
  └── 需求：优化完成，沉淀常态化防劣化回归用例
        ├── 启动、列表滑动等端到端场景 ➔【Jetpack Macrobenchmark】
        └── 纯算法、数据结构与解析函数 ➔【Jetpack Microbenchmark】
```
