# Android 内存管理机制

## Android 内存管理与 ART 虚拟机机制

Android 在 Linux 内核内存管理之上构建了系统级资源调度与 ART（Android Runtime）虚拟机自动内存管理体系。受限于移动设备无传统磁盘 Swap 分区、强依赖 ZRAM、重度使用进程间零拷贝共享以及前台交互体验优先，Android 形成了一套从系统守护进程到虚拟机堆空间的完整内存控制闭环。

### 系统级内存指标与进程模型

#### 核心内存指标（VSS / RSS / PSS / USS）

在 Android 中通过 `dumpsys meminfo` 或 `/proc/<pid>/smaps` 分析内存时，由于系统广泛采用动态库共享（如 `libart.so`、`libc.so`）与写时复制（COW），必须区分不同统计口径：

| 指标 | 全称与含义 | 实战用途 |
| --- | --- | --- |
| **VSS** | Virtual Set Size（虚拟耗用内存） | 进程可访问的全部虚拟地址空间（含未分配物理页的部分），仅作地址空间参考，不代表真实物理消耗 |
| **RSS** | Resident Set Size（实际驻留物理内存） | 进程当前占用的物理页总和（包含与其他进程共享的库），直接累加多进程 RSS 会导致整机统计严重虚高 |
| **PSS** | Proportional Set Size（按比例分配的物理内存） | 独占物理页 + 按共享进程数均摊的共享页，是 **Android 系统评估进程内存水位与触发查杀的核心指标** |
| **USS** | Unique Set Size（进程独占物理内存） | 完全由当前进程独自占用的物理页（Private Clean + Private Dirty），**排查单进程内存泄漏、评估杀死进程能释放多少真实物理内存时最准确** |

#### Zygote 孵化与 COW 机制的极致利用

Android 中所有应用进程均由 Zygote 通过 `fork()` 孵化而来，深度依赖 Linux 的写时复制（COW）机制来节省整机内存：

- **启动期预加载共享**：Zygote 启动时会预先加载大量 Framework 核心类、公共资源及共享库，并将其放入特定的只读/共享内存空间。应用进程 `fork()` 出来后，直接通过页表共享这批物理页帧，无需重复加载。
- **警惕 Private Dirty 膨胀**：一旦应用在启动阶段修改了预加载类的静态变量，或触发 ART 对共享内存页的写入，就会打破 COW 机制，导致系统为该进程分配新的物理页并产生大量**私有脏页（Private Dirty）**，直接推高应用的 PSS 水位。

### Android 专属内存与查杀机制

#### ZRAM 压缩交换区

移动设备的闪存（UFS/eMMC）擦写寿命有限且随机 I/O 远慢于内存，因此 Android 不开启传统磁盘 Swap 分区，而是将部分物理内存划为 **ZRAM**（基于内存的压缩块设备，常用 `lz4` 或 `zstd` 算法）：

- 当物理内存紧张时，内核将不活跃的**匿名页**压缩后存入 ZRAM（在 `dumpsys meminfo` 中计入 `SwapPss`），相当于用 CPU 算力换取额外的可用内存空间。
- 如果系统长期处于极度缺页状态，ZRAM 频繁进行压缩换出与解压换入，会引发严重的**内存颠簸（Thrashing）**，表现为 CPU 占用飙升、主线程频繁触发缺页中断并伴随严重掉帧。

#### LMKD 与 PSI 内存压力联动

Linux 原生 OOM Killer 触发时机太晚（等到物理内存彻底耗尽才强杀，此时手机早已严重卡死）。Android 在用户态运行 **LMKD（Low Memory Killer Daemon）** 接管进程查杀：

- **PSI（Pressure Stall Information）监控**：LMKD 监听内核暴露的 `/proc/pressure/memory` 指标，实时感知任务因等待内存回收或换页而阻塞的时间比例（分为 `some` 部分任务阻塞和 `full` 全部任务阻塞两个维度）。
- **`oom_score_adj` 分级查杀**：一旦 PSI 压力超过预设阈值，LMKD 会结合进程的优先级权重 `oom_score_adj`（前台可见应用通常为 `0`，感知服务为 `100~200`，后台缓存进程为 `900+`）及 PSS 占用，提前精准杀掉低优先级进程以释放内存。

#### 图形与跨进程共享内存（DMA-BUF / Ashmem）

- **DMA-BUF**：SurfaceFlinger 画面合成、Camera 预览流、OpenGL/Vulkan 纹理缓冲区等均通过内核态的 `DMA-BUF` 分配，允许 CPU、GPU 和硬件编解码器共享同一块物理内存实现零拷贝。这部分内存**不计入常规的 Java Heap 或 Native Heap**（在 `dumpsys meminfo` 中归入 `Graphics` 项），若发生泄漏极易导致整机内存耗尽却在常规堆栈中找不到原因。
- **Ashmem / memfd**：Android 匿名共享内存机制，常用于 Binder 跨进程传递大数据（突破 Binder 缓冲区 1MB 限制），其物理内存通常计入进程各自的 PSS 均摊中。

### ART 虚拟机内存管理

ART（Android Runtime）负责管理应用进程的 Java/Kotlin 对象生命周期，其底层通过 `mmap` 向 Linux 内核申请匿名映射区，并在内部划分为多个功能各异的内存空间（Space），以兼顾分配速度、内存碎片控制与跨进程共享。

#### ART 堆空间划分

ART 并非把所有对象混放在一块连续内存里，而是按对象生命周期、大小和共享属性拆分为以下核心空间：

- **Image Space（映像空间）**：存放系统预编译的 boot image（`.art` 文件，包含核心 Framework 类与预初始化对象）以及应用自身的 App Image。由 Zygote 加载并在所有应用进程间通过 COW 共享，永不进行常规 GC 回收。
- **Zygote Space（Zygote 空间）**：Zygote 在 `fork` 出第一个应用进程前分配的对象会集中整理到该空间并设为只读共享；`fork` 之后新分配的对象则进入应用各自的分配空间，最大程度保护共享页不被破坏。
- **BumpPointer Space / Region Space（常规分配空间）**：线程本地分配缓冲区（TLAB）直接从空闲块中通过指针碰撞（Bump Pointer）快速分配小对象，几乎无锁竞争。其中 CMC 回收器采用连续的 BumpPointer 空间配合单向滑动压缩，CC 回收器则将堆切分为固定大小（通常为 256KB）的 Region。
- **Large Object Space（LOS，大对象空间）**：专门存放超过阈值（通常为 **12KB**）的原始类型数组（如 `byte[]`、`int[]`）和字符串。LOS 底层直接通过独立的 `mmap` 匿名映射分配，避免大对象在常规空间中频繁拷贝移动，释放时可直接 `munmap` 将物理页归还内核。
- **Non-Moving Space（非移动空间）**：存放生命周期极长且不能在内存中移动地址的对象（如 `Class` 对象、方法元数据等），避免 GC 压缩整理时修改大量内部指针。

#### ART 垃圾回收器演进：从 CC 到 CMC 与分代触发

ART 历史上先后经历过 Mark-Sweep（CMS）和 Concurrent Copying（CC），随着 ART Mainline 模块的持续下发，现代 Android（Android 12+ 且内核支持 `userfaultfd` 的设备）默认已全面转向 **Concurrent Mark-Compact（CMC，并发标记-压缩）**：

1. **Concurrent Copying（CC，并发拷贝，旧代主力）**：
   - 将存活对象从旧 Region（From-Space）并发拷贝到新 Region（To-Space）以消除碎片。
   - **核心代价**：必须在每次对象引用读取时插入软件**读屏障（Baker Read Barrier）**，防止业务线程读到旧地址，这带来了一定的 CPU 指令膨胀和吞吐损耗。
2. **Concurrent Mark-Compact（CMC，并发标记-压缩，现代主力）**：
   - **消除软件读屏障**：CMC 结合 Linux 内核的 `mremap(MREMAP_DONTUNMAP)` 与 **`userfaultfd`（用户态缺页处理）** 机制。在并发压缩整理阶段，ART 将旧空间的虚拟地址注册进 `userfaultfd` 并解除物理映射。业务线程正常执行时**零软件屏障开销**；只有恰好访问到尚未完成搬运的页面时，才会由 MMU 硬件触发缺页异常，交由缺页处理线程按需完成该页的存活对象滑动压缩并通过 `UFFDIO_COPY` 补齐映射。
   - **极致的物理内存归还**：CMC 采用单向滑动压缩，整理完页面后立即调用 `madvise(..., MADV_DONTNEED)` 释放旧物理页，相比 CC 显著降低了峰值内存占用。
3. **Generational CMC 与时间维度触发（Android 17+ 新演进）**：
   - **分代 CMC（Generational CMC）**：ART 为 CMC 引入了分代回收机制，针对朝生夕死的新生代对象执行高频轻量回收，减少全堆扫描与压缩成本。
   - **基于时间的 GC 触发（Time-based Triggering）**：传统 ART 主要依赖“当前堆利用率阈值”触发 GC，容易在高分配速率下引发过于频繁的回收。新版本 ART 引入了时间维度触发策略，综合距离上次 GC 的时间间隔与内存增长率动态决策，减少 ZRAM 压缩 CPU 消耗并降低低内存设备的被杀率。

| 回收器 / 机制 | 并发整理实现方式 | 运行时读取开销 | 碎片与内存表现 |
| --- | --- | --- | --- |
| **CMS（并发标记-清除）** | 仅在切后台或分配失败时 STW 压缩 | 无读屏障 | 易产生堆碎片，内部碎片较高 |
| **CC（并发拷贝）** | Region 间并发拷贝 + 软件读屏障 | 每次读引用均需执行 Baker 读屏障 | 零碎片，但需预留拷贝空间且吞吐略低 |
| **CMC（并发标记-压缩）** | `userfaultfd` 硬件缺页拦截 + 单向滑动压缩 | **零软件读屏障**（仅未整理页触发缺页） | 零碎片，峰值内存更低且及时 `MADV_DONTNEED` 归还内核 |

#### 对象引用类型与 Native 内存关联（Bitmap 演进）

- **四种引用强弱梯度**：强引用（Strong，宁可 OOM 也不回收）→ 软引用（SoftReference，内存不足触发 GC 前回收，Android 中不建议用来做大缓存，易引发频繁 GC 抖动）→ 弱引用（WeakReference，下一次 GC 扫描到即回收，常用于避免监听器/Context 泄漏）→ 虚引用（PhantomReference，配合 `ReferenceQueue` 追踪对象被回收的时机，用于替代 `finalize()` 执行堆外资源释放）。
- **Bitmap 像素内存的变迁**：
  - Android 3.0 ~ 7.1：Bitmap 像素数据存放在 Java Heap 中，极易撑爆有限的 Dalvik/ART 堆上限。
  - Android 8.0 及以上：像素数据重新迁回 **Native 堆**（受整机物理内存与 LMKD 限制，不再受单个 App 的 Java `largeHeap` 上限约束），同时通过 `NativeAllocationRegistry`（底层基于虚引用与 `Cleaner` 机制）在 Java 层 `Bitmap` 对象被 GC 回收时，自动通知 Native 层释放对应的像素内存。

### 底层机制在 Android 性能优化中的落地

#### 1. 16KB Page Size 适配要点

为降低大内存设备上多级页表的遍历开销并提升 TLB 命中率，Android 15 起在 64 位设备上全面推行 16KB 页面大小：

- **ELF 段对齐**：所有 Native 动态库（`.so`）在编译链接时，可加载段（`LOAD` Segment）必须按 `16KB`（`0x4000`）对齐，否则系统加载器会直接拒绝加载并抛出崩溃。
- **消除页大小硬编码**：C/C++ 代码中涉及 `mmap` 映射长度对齐或内存页计算时，严禁写死 `4096`，必须通过 `getpagesize()` 或 `sysconf(_SC_PAGESIZE)` 动态获取。

#### 2. 利用缺页机制优化冷启动（布局重排）

应用冷启动时，系统通过 `mmap` 将 `.dex`、`.oat` 和 `.so` 映射到虚拟地址空间，执行到对应函数时才会触发**主缺页（Major Fault）**从磁盘读入文件页：

- 如果启动期调用的函数零散分布在文件各处，会触发大量零碎磁盘 I/O。
- 通过采集启动期函数调用序列（如利用 PGO / 布局重排工具），将启动高频函数集中排列在文件头部连续的几个物理页中，可大幅减少主缺页次数，显著缩短冷启动耗时。

#### 3. 避开 Direct Reclaim 与 GC 引发的渲染卡顿

- 当业务代码在主线程或 RenderThread 瞬间申请大块内存，且此时系统空闲页跌破 `WMARK_MIN` 水位线时，申请线程会被内核阻塞并亲自执行**直接内存回收（Direct Reclaim）**或内存规整，导致几十毫秒的卡顿掉帧。
- 工程上需响应 `ComponentCallbacks2.onTrimMemory()` 回调，在系统发出内存紧张信号时主动释放图片缓存、对象池等非核心内存；同时避免在 `onDraw()`、列表滑动等高频路径中频繁创建临时对象触发频繁 GC。

### 常用内存排查工具链

- **宏观水位与进程分布**：`adb shell dumpsys meminfo`（查看整机各分类占用与进程 PSS 排行）、`adb shell dumpsys meminfo <package_name>`（查看单应用 Java Heap / Native Heap / Graphics / Code / Stack 细分）。
- **内核水位与 PSI 压力**：`cat /proc/meminfo`（重点看 `MemAvailable`、`SwapTotal`、`SwapFree`、`AnonPages`、`FilePages`）、`cat /proc/pressure/memory`。
- **页表级精细剖析**：`adb shell showmap <pid>` 或 `cat /proc/<pid>/smaps_rollup`（快速查看 `Rss`、`Pss`、`Private_Clean`、`Private_Dirty`、`SwapPss`）。
- **卡顿与系统级追踪**：**Perfetto**（开启 `mem` / `vmscan` 数据源，追踪 `rss_stat` 内存曲线变化、`mm_vmscan_direct_reclaim` 阻塞耗时及 ART GC / `userfaultfd` 缺页事件）。
- **Java 与 Native 内存泄漏定位**：**Android Studio Profiler / LeakCanary**（分析 `.hprof` 堆转储与 GC Roots 引用链）、**Heapprofd**（Perfetto 内置的低开销 Native 堆栈采样工具）、`malloc_debug` 以及 Android Scudo 分配器调试选项。

---
*参考*  

- [Android 官方 ART 垃圾回收调试文档](https://source.android.com/docs/core/runtime/gc-debug "Android ART GC debug")
- [Android Developers: Time-based garbage collection triggering](https://developer.android.com/blog/posts/time-based-garbage-collection-triggering "Android ART time-based garbage collection triggering")
- [AOSP `mark_compact.cc` 源码实现](https://android.googlesource.com/platform//art/+/1cdb151ce10e05140f59e184d3dc8896d3ec8434/runtime/gc/collector/mark_compact.cc "AOSP art mark_compact.cc")
- [Perfetto 内存追踪文档](https://perfetto.dev "Perfetto memory profiling")
