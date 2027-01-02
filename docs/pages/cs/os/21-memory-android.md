# Android 内存管理机制

Android 在 Linux 内核内存管理机制之上，构建了基于进程优先级的系统资源调度与 ART 虚拟机自动内存管理体系。受限于移动设备无传统磁盘 Swap 分区、依赖 ZRAM 内存压缩、重度采用进程间零拷贝共享以及前台交互优先等约束，Android 形成了一套从内核物理页框分配到虚拟机堆空间回收的内存管理架构。

## 进程内存模型

### 核心内存指标

在 Android 中通过 `dumpsys meminfo` 或 `/proc/<pid>/smaps` 分析内存时，由于系统广泛采用动态库共享（如 `libart.so`、`libc.so`）与写时复制（COW），必须区分不同统计口径：

| 指标 | 全称与含义 | 实战用途 |
| --- | --- | --- |
| **VSS** | Virtual Set Size（虚拟耗用内存） | 进程可访问的全部虚拟地址空间（含未分配物理页的部分），仅作地址空间参考，不代表真实物理消耗 |
| **RSS** | Resident Set Size（实际驻留物理内存） | 进程当前占用的物理页总和（包含与其他进程共享的库），直接累加多进程 RSS 会导致整机统计严重虚高 |
| **PSS** | Proportional Set Size（按比例分配的物理内存） | 独占物理页 + 按共享进程数均摊的共享页，是 **Android 系统评估进程内存水位与触发查杀的核心指标** |
| **USS** | Unique Set Size（进程独占物理内存） | 完全由当前进程独自占用的物理页（Private Clean + Private Dirty），**排查单进程内存泄漏、评估杀死进程能释放多少真实物理内存时最准确** |

从物理页后备存储属性划分，进程内存页又分为两类：

- 匿名页（Anonymous Pages）：没有设备存储文件支持的内存，包括通过 `malloc`、`mmap(MAP_ANONYMOUS)` 分配的 Native 堆、ART 虚拟机堆以及线程栈。匿名页在内存紧张时可被压缩换入 ZRAM。
- 文件页（File-backed Pages）：直接从磁盘文件映射的内存，包括 `.dex`、`.oat`、`.so` 代码段及 `resources.arsc` 资源表。干净的文件页（Clean）在内存吃紧时可直接丢弃，需要时再从磁盘重新读入。

### 物理页延迟映射

Linux 内核通过多级页表（Page Table）和硬件内存管理单元（MMU）维护进程虚拟地址空间（VMA）与物理内存页框（Page Frame，传统为 4KB，Android 15+ 支持 16KB）的映射关系：

- 虚拟内存分配（VSS 增长）：当用户态调用 `malloc()`（大块内存触发 `mmap`）或 `mmap(MAP_ANONYMOUS)` 时，内核仅在进程的 `mm_struct` 红黑树中插入一个新的 `vm_area_struct` 节点划定虚拟区间，并不分配实际物理页框，也不修改页表项（PTE）。此时仅进程 VSS 增加，RSS 与 PSS 不变。
- 次缺页中断（Minor Page Fault）与物理页兑现：当 CPU 指令首次读写该虚拟地址时，MMU 检索页表发现有效位（Present Bit）为 0，触发缺页异常并陷入内核态执行 `handle_mm_fault()`。内核从伙伴系统（Buddy System）分配空闲物理页框，清零后写入页表项，进程恢复执行。该过程无磁盘 I/O，但高频密集触发仍会消耗可观的内核态 CPU 周期。
- 主缺页中断（Major Page Fault）与冷启动 I/O：访问通过 `mmap` 映射的文件页（如 `.dex` 或 `.so`）且对应页尚未加载进页缓存（Page Cache）时，内核必须挂起线程等待磁盘随机读取，这是影响应用冷启动速度的核心瓶颈。
- 物理页释放与 `madvise` 机制：进程调用 `free()` 释放堆内存时，并不自动解除虚拟地址与物理页的映射，必须显式触发系统调用 `madvise(addr, length, MADV_DONTNEED)`。内核收到建议后清空页表项并将物理页框归还给伙伴系统，进程 RSS/PSS 随即下降；若未调用 `madvise`，物理页框仍归属该进程并表现为 `Private Dirty` 持续驻留。

### 写时复制（COW）

Android 中所有应用进程均由 Zygote 通过 `fork()` 孵化而来，深度依赖 Linux 的写时复制（Copy-On-Write）机制来节省整机内存：

- **启动期预加载共享**：Zygote 启动时会预先加载大量 Framework 核心类、公共资源及共享库，并将其放入特定的只读/共享内存空间。应用进程 `fork()` 出来后，直接通过页表共享这批物理页帧，无需重复加载。
- **警惕 Private Dirty 膨胀**：一旦应用在启动阶段修改了预加载类的静态变量，或触发 ART 对共享内存页的写入，就会打破 COW 机制，导致系统为该进程分配新的物理页并产生大量**私有脏页（Private Dirty）**，直接推高应用的 PSS 水位。

### 应用进程内存分区构成

- Java Heap（ART 虚拟机堆）：存放 Java/Kotlin 对象实例。受限于系统为单进程设定的堆上限（通过 `ActivityManager.getMemoryClass()` 或 `getLargeMemoryClass()` 获取，通常为 256MB ~ 512MB），一旦突破上限直接抛出 `OutOfMemoryError`。
- Native Heap（原生堆）：C/C++ 代码通过 `malloc`/`new` 分配的内存，以及第三方 `.so` 库、音视频编解码器、WebView 内核、Android 8.0+ 的 Bitmap 像素数据占用的内存。不受 Java 堆上限限制，但受制于整机物理内存与 `lmkd` 查杀水位。
- Graphics（图形显存 / `GL mtrack`）：OpenGL ES / Vulkan 纹理、Surface 缓冲区等 GPU 共享内存。
- Code（代码段与资源映射）：通过 `mmap` 映射的 Dex 字节码、OAT/ODEX 机器码、`.so` 库及 `resources.arsc` 资源表。
- Stack 与系统句柄（Thread / FD / Binder）：每个线程默认占用约 1MB 虚拟栈空间；单进程文件描述符（FD）默认上限通常为 1024 个；每个进程初始化 Binder 时通过 `mmap` 映射固定上限为 **`1MB - 8KB`（即 `1016KB`）** 的内核事务缓冲区（异步 `oneway` 事务仅可使用其中一半即 `508KB`），高频并发传输大数据会耗尽缓冲区触发 `TransactionTooLargeException`。

## 堆分配器与图形显存

### 原生堆分配器

为规避频繁进入内核态执行 `mmap`/`munmap` 的开销，Android 原生堆分配器（Android 10 及以前为 `jemalloc`，Android 11 起默认切换为安全硬化分配器 `scudo`）在用户态实现了多级缓存架构。

**分配器核心分层架构（以 scudo 为例，jemalloc 逻辑类似）**：

- 线程本地缓存（Thread Cache / Tcache）：每个线程持有独立的小对象空闲链表，分配与释放小块内存（通常 ≤ 32KB）完全无锁化。
- 中心内存池（Arena / Primary Allocator）：将向内核申请的大块连续虚拟内存切分为固定尺寸的 Size Class 槽位（Slot），按页或页组管理。
- 外部碎片导致的 `Heap Alloc` 与 `Native PSS` 背离：
    - 假设分配器向内核映射了一组 4KB 物理页用于存放 256B 对象（每页 16 个槽位）。运行期业务分配了 160 个对象（占用 10 个物理页），随后释放其中 150 个对象，仅剩余 10 个对象分布在不同的 10 个物理页中（每页 1 个存活对象，15 个空闲槽位）。
    - 此时统计指标 `Heap Alloc` 仅计算存活对象总和（10 × 256B = 2.5KB），但因为每个 4KB 物理页均存在存活对象（页内利用率仅 6.25%），分配器无法整页调用 `madvise(MADV_DONTNEED)` 归还内核，导致物理内存 `Native PSS` 依然维持在 10 × 4KB = 40KB。长期高频异构尺寸对象的分配与释放会加剧页内碎片，使 `Native PSS` 显著高于实际分配量。

**内存碎片化模型与 `Heap Alloc`、`Native PSS` 背离原理**：

- 内部碎片（Internal Fragmentation）：由于主分配器按固定梯度的 Size Class（例如只有 128B 和 256B 两种规格）分配槽位，当业务申请 `130B` 内存时，分配器只能分配一个 `256B` 的槽位，多出的 `126B` 无法被其他对象使用，直接造成页内空间浪费。
- 外部碎片（External Fragmentation）与物理页无法归还：
      - 物理页归还条件：Linux 内核内存管理以**内存页（Page，4KB 或 16KB）**为最小回收单位。分配器只有当某一整个物理页内的**所有槽位全部处于空闲状态**时，才能调用 `madvise(addr, page_size, MADV_DONTNEED)` 通知内核回收该物理页。
      - 碎片驻留推演：假设主分配器向内核映射了 10 个 4KB 物理页（共 40KB）用于存放 `256B` 大小的对象（每页可容纳 16 个槽位，总计 160 个槽位）。运行高峰期业务分配了 160 个对象，占满全部 10 个物理页；随后业务释放了其中 150 个对象，仅剩 10 个长生命周期对象未释放，且这 10 个对象恰好分散在 10 个不同的物理页中（每页仅 1 个槽位存活，其余 15 个槽位空闲）。
      - 指标背离结果：此时统计业务实际存活对象总量的 `Native Heap Alloc` 仅为 `10 × 256B = 2.5KB`；但由于这 10 个物理页没有任何一页是“全空”的（单页内存利用率仅 6.25%），分配器无法对任何一页调用 `madvise(MADV_DONTNEED)`，导致进程实际占用的物理内存 `Native PSS` 依然高达 `10 × 4KB = 40KB`（虚高 16 倍）。

**`scudo` 相比 `jemalloc` 的碎片与内存代价**：

- 为了防御堆攻击，`scudo` 引入了随机化槽位分配（打乱相邻对象的物理连续性）、分配块头部校验和（Checksum）以及延迟复用释放槽位（Quarantine 隔离区）等安全机制。
- 这些安全特性导致存活对象更容易分散在大量不同的物理页中，使得 `scudo` 在高频分配释放异构大小对象的场景下，相比 `jemalloc` 更容易产生页级外部碎片（表现为 Android 11+ 机型上 `Native PSS` 普遍略高于老版本）。

### 图形显存机制

移动端 SoC 采用统一内存架构（Unified Memory Architecture），CPU 与 GPU 共享同一块物理 LPDDR 内存控制器，无独立物理显存。

**纹理分配与上传链路**：

1. 图像资源（PNG/WebP）经 CPU 解码为原始像素阵列（如 RGBA8888 格式），驻留于 Native Heap 或 Java 堆。
2. 调用 glTexImage2D() 上传纹理时，OpenGL ES / Vulkan 驱动通过内核态 DMA-BUF（早期为 ION 分配器）从系统物理内存中划出一段非换页（Pinned/Unpageable）物理连续或 IOMMU 映射缓冲区，将数据拷贝至 GPU 地址空间。

**`memtrack HAL` 统计口径与特性**：

- 由于 `DMA-BUF` 缓冲区由 GPU 驱动管理而非进程常规页表映射，常规 `/proc/<pid>/smaps` 无法直接统计这部分物理内存。Android 通过 `memtrack` 硬件抽象层向驱动查询各进程持有的 GPU 缓冲区大小，汇总显示为 `dumpsys meminfo` 中的 `GL mtrack`（归入 `Graphics` 分类）。
- 关键特性：`GL mtrack` 属于不可压缩、不可换出（Non-swappable）的独占物理内存（`Private Dirty`），100% 计入进程总 PSS 与 `lmkd` 查杀权重，且不受 Java GC 或原生堆分配器控制，必须通过 `glDeleteTextures()` 或 `Surface.release()` 显式销毁驱动句柄方可释放。

**图形与跨进程共享内存**：

- **DMA-BUF**：SurfaceFlinger 画面合成、Camera 预览流、OpenGL/Vulkan 纹理缓冲区等均通过内核态的 `DMA-BUF` 分配，允许 CPU、GPU 和硬件编解码器共享同一块物理内存实现零拷贝。这部分内存不计入常规的 Java Heap 或 Native Heap（在 `dumpsys meminfo` 中归入 `Graphics` 项），若发生泄漏极易导致整机内存耗尽却在常规堆栈中找不到原因。
- **Ashmem / memfd**：Android 匿名共享内存机制，常用于 Binder 跨进程传递大数据（突破 Binder 缓冲区 1MB 限制），其物理内存通常计入进程各自的 PSS 均摊中。

## 整机内存调度与查杀机制

### ZRAM 压缩交换

移动设备的闪存（UFS/eMMC）擦写寿命有限且随机 I/O 远慢于内存，因此 Android 不开启传统磁盘 Swap 分区，而是将部分物理内存划为 **ZRAM**（基于内存的压缩块设备，常用 `lz4` 或 `zstd` 算法）：

**ZRAM 换出原理**：当系统空闲物理页低于内核水位线（`WMARK_LOW`）时，内核内存回收线程 `kswapd0` 被唤醒，扫描进程的匿名页，压缩后存入 ZRAM，并修改原页表项指向 ZRAM 槽位。

**`SwapPss` 的构成**：包含从 Zygote 继承并被系统压缩进 ZRAM 的框架冷匿名页（按存活进程数均摊），以及本进程长时间未访问的私有冷匿名页。

**内存颠簸与主线程 `D` 状态 ANR**：

- 当物理内存极度紧张时，进程访问被换入 ZRAM 的虚拟地址会触发主缺页中断。内核必须将当前执行线程挂起，置为 `TASK_UNINTERRUPTIBLE`（进程状态码 `D`），等待 ZRAM 同步解压并分配新物理页框。
- 处于 `D` 状态的线程不响应任何异步信号（包括 `SIGQUIT` 和 `SIGKILL`），直至内核页解压完成。若内存持续吃紧导致 `kswapd0` 满载且反复发生“压缩-解压-再压缩”颠簸（Thrashing），主线程在 `D` 状态累计停滞超过 5 秒，即直接触发 Input ANR。

**直接内存回收（Direct Reclaim）**：当业务线程瞬间申请大块内存，且系统空闲页跌破 `WMARK_MIN` 最低水位线时，申请线程会被内核阻塞并亲自同步执行直接内存回收或内存规整，造成数十毫秒的卡顿掉帧。

### 内存查杀机制

Linux 原生 OOM Killer 触发时机太晚（等到物理内存彻底耗尽才强杀，此时手机早已严重卡死）。

Android 10 起弃用内核态 lowmemorykiller 驱动，全面转向用户态守护进程 LMKD，在用户态运行 LMKD（Low Memory Killer Daemon） 接管进程查杀，核心裁决依据升级为内核 PSI（Pressure Stall Information） 内存压力指标：

**PSI 压力监测**：内核实时统计任务因等待内存资源（页回收、ZRAM 换入、Direct Reclaim）而被阻塞的时间比例，输出至 `/proc/pressure/memory`：

- `some`：至少有一个可运行线程因内存阻塞的时间占比。
- `full`：所有非空闲线程同时因内存阻塞（系统完全无有效计算推进）的时间占比。

**`lmkd` 分级裁决与无堆栈前台强杀**：

- `lmkd` 通过 `epoll` 监听 PSI 触发器（如 100ms 窗口内阻塞超 70ms 触发 `CRITICAL` 事件），随后扫描 `/proc/<pid>/oom_score_adj`（由 AMS 根据组件生命周期动态写入，范围 `-1000` 至 `1000`）。
- 查杀顺序：优先终止 `oom_score_adj` 最高的进程（后台缓存进程 `900~999` → 上一个应用 `700` → 后台服务 `500` → 可感知进程 `200` → 前台进程 `0`）；同一级别内优先查杀物理内存（RSS/PSS）最高的进程。
- 无堆栈前台强杀：当杀光所有后台与服务进程后，PSI 仍处于 `CRITICAL` 级别且内存分配器陷入 Direct Reclaim 停滞时，`lmkd` 会直接向 `oom_score_adj = 0` 的前台进程发送 `SIGKILL`（Signal 9）。`SIGKILL` 由内核直接销毁进程控制块，用户态信号处理器（如 Crash SDK 的 `SIGSEGV`/`SIGABRT` 捕获器）完全无法介入，线上表现为无任何崩溃堆栈的静默闪退（Android 11+ 可通过 `ApplicationExitInfo` 捕获 `REASON_LOW_MEMORY` 进行归因）。

## ART 虚拟机内存管理

ART 负责管理应用进程的 Java/Kotlin 对象生命周期，其底层通过 `mmap` 向 Linux 内核申请匿名映射区，并在内部划分为多个功能各异的内存空间（Space），以兼顾分配速度、内存碎片控制与跨进程共享。

### 堆空间划分

ART 并非把所有对象混放在一块连续内存里，而是按对象生命周期、大小和共享属性拆分为以下核心空间：

- **Image Space（映像空间）**：存放系统预编译的 boot image（`.art` 文件，包含核心 Framework 类与预初始化对象）以及应用自身的 App Image。由 Zygote 加载并在所有应用进程间通过 COW 共享，永不进行常规 GC 回收。
- **Zygote Space（Zygote 空间）**：Zygote 在 `fork` 出第一个应用进程前分配的对象会集中整理到该空间并设为只读共享；`fork` 之后新分配的对象则进入应用各自的分配空间，最大程度保护共享页不被破坏。
- **BumpPointer Space / Region Space（常规分配空间）**：线程本地分配缓冲区（TLAB）直接从空闲块中通过指针碰撞（Bump Pointer）快速分配小对象，几乎无锁竞争。其中 CMC 回收器采用连续的 BumpPointer 空间配合单向滑动压缩，CC 回收器则将堆切分为固定大小（通常为 256KB）的 Region。
- **Large Object Space（LOS，大对象空间）**：专门存放超过阈值（通常为 **12KB**）的原始类型数组（如 `byte[]`、`int[]`）和字符串。LOS 底层直接通过独立的 `mmap` 匿名映射分配，避免大对象在常规空间中频繁拷贝移动，释放时可直接 `munmap` 将物理页归还内核。
- **Non-Moving Space（非移动空间）**：存放生命周期极长且不能在内存中移动地址的对象（如 `Class` 对象、方法元数据等），避免 GC 压缩整理时修改大量内部指针。

### ART 垃圾回收算法演进

ART 历史上先后经历过 Mark-Sweep（CMS）和 Concurrent Copying（CC），随着 ART Mainline 模块的持续下发，现代 Android（Android 12+ 且内核支持 `userfaultfd` 的设备）默认已全面转向 Concurrent Mark-Compact（CMC，并发标记-压缩）：

- 并发标记清除（CMS，Android 5.0 ~ 7.1）：
    - 并发标记存活对象后直接清除垃圾，仅在应用切后台或分配失败时触发全局停顿（STW）进行内存整理，运行时存在写屏障（分代标记）开销。
    - 核心局限：长期运行易产生堆内存碎片，后续申请大对象或连续空间失败时容易触发长时间 STW 卡顿。
- 并发拷贝（CC，Android 8.0 ~ 12）：
    - 将内存划分为固定大小的 Region，在并发阶段将存活对象从旧 Region（From-Space）拷贝到新 Region（To-Space），彻底消除了堆碎片。
    - 核心代价：需要在每次读取对象引用时插入软件读屏障（Baker Read Barrier），检查对象状态并处理转发指针，带来一定的 CPU 指令膨胀和吞吐损耗，且拷贝期间需要预留双倍空间。
- 并发标记压缩（CMC，Android 13+ 主力）：
    - 消除软件读屏障：CMC 结合 Linux 内核的 `mremap(MREMAP_DONTUNMAP)` 与 `userfaultfd`（用户态缺页处理）机制。并发整理阶段，ART 将旧空间的虚拟地址注册进 `userfaultfd` 并解除物理映射；业务线程正常执行时零软件屏障开销，只有恰好访问到尚未完成搬运的页面时，才会由 MMU 硬件触发缺页异常，交由缺页处理线程按需完成该页的存活对象滑动压缩并通过 `UFFDIO_COPY` 补齐映射。
    - 极致的物理内存归还：CMC 采用单向滑动压缩，整理完页面后立即调用 `madvise(..., MADV_DONTNEED)` 释放旧物理页，相比 CC 显著降低了峰值内存占用。
- 分代 CMC 与时间维度触发（Android 17+ 新演进）：
    - 分代 CMC（Generational CMC）：为 CMC 引入分代回收机制，针对朝生夕死的新生代对象执行高频轻量回收，大幅减少全堆扫描与压缩成本。
    - 基于时间的 GC 触发（Time-based Triggering）：传统 ART 主要依赖当前堆利用率阈值触发 GC，容易在高分配速率下引发过于频繁的回收；新版本 ART 引入时间维度触发策略，综合距离上次 GC 的时间间隔与内存增长率动态决策，减少 ZRAM 压缩 CPU 消耗并降低低内存设备的被杀率。

| 回收器 | 并发整理实现方式 | 运行时屏障开销 | 碎片与内存表现 |
| --- | --- | --- | --- |
| **CMS（Android 5.0 ~ 7.1）** | 仅在切后台或分配失败时 STW 压缩 | 写屏障（分代标记） | 易产生堆碎片，大对象分配失败易触发长时间 STW |
| **CC（Android 8.0 ~ 12）** | Region 间并发拷贝 + 软件读屏障 | 每次读引用均需执行 Baker 读屏障 | 零碎片，但需预留拷贝空间且吞吐略低 |
| **CMC（Android 13+ 主力）** | `userfaultfd` 硬件缺页拦截 + 单向滑动压缩 | 零软件读屏障（仅未整理页触发缺页） | 零碎片，峰值内存更低且及时 `MADV_DONTNEED` 归还内核 |

### 关键底层机制原理

**写屏障（Write Barrier / Card Table）**：

用于分代 GC 中追踪“老年代对象引用新生代对象”的跨代引用关系。当应用线程修改对象引用字段（`obj.field = newObj`）时，编译器插入的写屏障指令会将该对象所在内存页对应的卡表（Card Table，每 512 字节对应 1 字节标记）置为脏（Dirty）。Young GC 时只需扫描脏卡对应的老年代区域，无需扫描整个老年代。

**读屏障（Baker Read Barrier，CC 回收器核心）**：

ART 编译器在每次读取对象引用前插入的状态检查指令。在 CC 并发复制期间，检查目标对象头锁字状态位：若对象不在待回收区，走 Fast Path 纳秒级直接返回；若对象仍在旧空间（From-Space），触发 Slow Path 让当前线程通过 CAS 竞争亲自把对象拷贝到新空间（To-Space）、留下转发指针并修正引用后再返回，从而免除全局 STW。

**`userfaultfd` 用户态缺页处理（CMC 回收器核心）**：

- 在并发压缩阶段，ART 调用系统调用 `userfaultfd()` 创建特殊文件描述符并结合 `mremap(MREMAP_DONTUNMAP)` 解除旧空间的物理页映射。
- 业务线程正常执行时完全无软件读屏障指令开销；只有恰好访问到尚未完成搬运的页面时，CPU 硬件 MMU 才会触发缺页异常并挂起该线程，通过 `userfaultfd` 通知后台 GC 线程接管。
- 后台 GC 线程按需将该页的存活对象紧凑拷贝到新物理页、修正页内指针，并调用 `ioctl(UFFDIO_COPY)` 补齐虚拟地址映射后唤醒业务线程；旧物理页随即通过 `madvise(..., MADV_DONTNEED)` 立即归还内核。

```text
应用主线程访问未压缩的内存页 (Page A)
         │
         ▼
  [ CPU 硬件 MMU 检查页表权限 ] ──(已压缩完成)──▶ 直接零开销正常读写！
         │ (未映射 / 受保护)
         ▼
  [ 触发硬件 Page Fault 陷入内核 ]
         │
         ▼
  [ 内核挂起主线程，通过 userfaultfd 通知 GC 线程 ]
         │
         ▼
  [ 后台 GC 线程接管处理 ]
    ├─ 1. 从旧物理页读取存活对象，紧凑拷贝到新物理页 (To-Space)
    ├─ 2. 修正该页内所有对象的引用指针
    └─ 3. 调用 ioctl(UFFDIO_COPY) 把新物理页映射到主线程访问的虚拟地址，并解除挂起
         │
         ▼
  [ 主线程恢复执行，透明读到最新数据 ]
```

**分代 CMC 与时间维度触发（Android 17+ 演进）**：

引入分代 CMC 针对朝生夕死的新生代执行高频轻量回收；同时结合距离上次 GC 的时间间隔与内存分配速率动态决策 GC 时机，避免高分配速率下的无效频繁回收与 ZRAM 压缩开销。

### Bitmap 内存模型演进

- Android 3.0 ~ 7.1：Bitmap 像素数据存放在 Java Heap 中，极易撑爆有限的 Dalvik/ART 堆上限。
- Android 8.0 及以上：像素数据重新迁回 **Native 堆**（受整机物理内存与 LMKD 限制，不再受单个 App 的 Java `largeHeap` 上限约束），同时通过 `NativeAllocationRegistry`（底层基于虚引用与 `Cleaner` 机制）在 Java 层 `Bitmap` 对象被 GC 回收时，自动通知 Native 层释放对应的像素内存。

## Android 性能优化中的落地

### 16KB Page Size 适配

为降低大内存设备上多级页表的遍历开销并提升 TLB 命中率，Android 15 起在 64 位设备上全面推行 16KB 页面大小：

- **ELF 段对齐**：所有 Native 动态库（`.so`）在编译链接时，可加载段（`LOAD` Segment）必须按 `16KB`（`0x4000`）对齐，否则系统加载器会直接拒绝加载并抛出崩溃。
- **消除页大小硬编码**：C/C++ 代码中涉及 `mmap` 映射长度对齐或内存页计算时，严禁写死 `4096`，必须通过 `getpagesize()` 或 `sysconf(_SC_PAGESIZE)` 动态获取。

### 利用缺页机制优化冷启动（布局重排）

应用冷启动时，系统通过 `mmap` 将 `.dex`、`.oat` 和 `.so` 映射到虚拟地址空间，执行到对应函数时才会触发**主缺页（Major Fault）**从磁盘读入文件页：

- 如果启动期调用的函数零散分布在文件各处，会触发大量零碎磁盘 I/O。
- 通过采集启动期函数调用序列（如利用 PGO / 布局重排工具），将启动高频函数集中排列在文件头部连续的几个物理页中，可大幅减少主缺页次数，显著缩短冷启动耗时。

### 避开 Direct Reclaim 与 GC 引发的渲染卡顿

- 当业务代码在主线程或 RenderThread 瞬间申请大块内存，且此时系统空闲页跌破 `WMARK_MIN` 水位线时，申请线程会被内核阻塞并亲自执行**直接内存回收（Direct Reclaim）**或内存规整，导致几十毫秒的卡顿掉帧。
- 工程上需响应 `ComponentCallbacks2.onTrimMemory()` 回调，在系统发出内存紧张信号时主动释放图片缓存、对象池等非核心内存；同时避免在 `onDraw()`、列表滑动等高频路径中频繁创建临时对象触发频繁 GC。

---
*参考*  

- [Android 官方 ART 垃圾回收调试文档](https://source.android.com/docs/core/runtime/gc-debug "Android ART GC debug")
- [Android Developers: Time-based garbage collection triggering](https://developer.android.com/blog/posts/time-based-garbage-collection-triggering "Android ART time-based garbage collection triggering")
- [AOSP `mark_compact.cc` 源码实现](https://android.googlesource.com/platform//art/+/1cdb151ce10e05140f59e184d3dc8896d3ec8434/runtime/gc/collector/mark_compact.cc "AOSP art mark_compact.cc")
- [Perfetto 内存追踪文档](https://perfetto.dev "Perfetto memory profiling")
