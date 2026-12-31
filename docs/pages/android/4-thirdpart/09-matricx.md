# Matricx

## Matrix 底层技术栈全景图

| 监控模块 | 核心监控目标 | 底层依赖的核心黑科技 |
| :--- | :--- | :--- |
| **TraceCanary** | 卡顿、ANR、掉帧 | ASM 字节码插桩 + 无锁 `RingBuffer` + `SIGQUIT` 信号抢占 |
| **ResourceCanary** | Activity 内存泄漏 | `WeakReference` + 端侧 `.hprof` 二进制像素数据无损裁剪 |
| **IOCanary** | 主线程 IO、小 Buffer 读写 | Native PLT Hook 拦截 `libjavacore.so` 的 `open`/`read`/`write` |
| **SQLiteLint** | 数据库慢查询与索引缺陷 | `sqlite3_trace_v2` 钩子 + `EXPLAIN QUERY PLAN` 语法分析 |
| **ApkChecker** | 安装包体积膨胀与冗余 | `resources.arsc` 解析 + Dex 字节码引用扫描 + MD5 去重 |
| **MemGuard** | Native C++ 内存泄漏 | PLT Hook 拦截 `malloc`/`free` + FP 指针极速栈回溯 |

## TraceCanary

### LooperMonitor（消息分发监控与演进）

负责监听主线程 `Looper` 每次从 `MessageQueue` 取出消息并分发执行的完整耗时。

**1.0 早期方案：`Looper.getMainLooper().setMessageLogging(Printer)`**:

- 原理： `Looper.loop()` 分发消息前后分别打印 `>>>>> Dispatching to` 和 `<<<<< Finished to`，通过拦截两次回调的时间差计算单条消息耗时。
- 致命缺陷：每次消息分发系统底层都会执行 `StringBuilder` 字符串拼接（产生大量临时 `String` 对象）。在列表滑动等消息密集场景下，会引发高频 **Young GC 内存抖动**，实测导致掉帧 5 帧以上。

**2.0 演进方案：无对象分配的 ASM 插桩 / 内部观察者**:

- 原理：彻底废弃 `Printer` 机制，通过编译期 ASM 插桩或高版本 `Looper.setObserver` 机制，直接在消息分发入口和出口埋入基本类型 `long` 时间戳探针。
- 收益：运行期 **零对象分配（Zero Allocation）**，彻底消除监控自身带来的 GC 掉帧损耗。

### EvilMethodTracer（慢函数方法级追踪）

当 `LooperMonitor` 检测到单条消息耗时超过卡顿阈值（默认 700ms）或 ANR 阈值（默认 5000ms）时，回溯定位具体耗时方法。

- **编译期 ASM 字节码插桩**：在编译期通过 Gradle Transform + ASM 扫描所有业务代码（自动过滤简单的 `get`/`set`、空方法及构造函数以控制包体积与运行时损耗），在每个方法入口插入 `AppMethodBeat.i(methodId)`，出口插入 `AppMethodBeat.o(methodId)`，每个方法分配全局唯一的整型 `methodId`。
- **无锁环形缓冲区（`RingBuffer`）**：预先在内存中分配固定大小的 `long[]` 数组（默认约 100 万个元素，占用约 8MB 内存，循环覆盖写入）。将“进出标志位（1 bit）+ 方法 ID（19 bits）+ 相对时间差（44 bits）”压缩进单个 `long` 中，实现无锁、零 GC 的极速记录。
- **堆栈还原与贪心裁剪算法**：超时后向前回溯 `RingBuffer` 还原出完整的方法调用树，再通过贪心裁剪算法剔除耗时占比极小（如 `< 5%`）的枝叶节点，仅保留核心耗时主干上报聚合。

### SignalAnrTracer（基于 `SIGQUIT` 的真 ANR 捕获）

- **Native 层信号抢占**：ART 虚拟机启动时默认将所有线程的 `SIGQUIT`（信号 3）设为 `BLOCKED`，使系统信号统一由阻塞在 `sigwait()` 上的 `Signal Catcher` 线程处理。Matrix 在 Native 层通过 `pthread_sigmask(SIG_UNBLOCK)` 解除单个线程屏蔽并用 `sigaction` 注册处理器，利用 Linux 内核异步中断优先级高于同步等待的特性抢先捕获信号。
- **异步信号安全与信号归还**：信号回调内严禁加锁或调用 `malloc`，配置 `SA_ONSTACK` 备用信号栈，回调内仅通过无锁 `pipe` 唤醒监控线程；同时遍历 `/proc/self/task` 找到 `Signal Catcher` 的内核 `tid`，调用线程级 `tgkill` 将信号精准还给系统以正常导出原生 `traces.txt`（绝不用进程级 `kill` 防死循环）。
- **状态校验与现场对齐**：监控线程在 20 秒内轮询 `ActivityManager.getProcessesInErrorState()` 确认 `NOT_RESPONDING` 状态排除误报，并将系统原生 `traces.txt` 与 `EvilMethodTracer` 历史慢方法栈关联上报，彻底解决 `AMS` 抓栈滞后 1~2 秒导致的 `nativePollOnce` 假现场问题。

### FrameTracer（界面渲染帧率监控）

- 原理：通过反射向 `Choreographer` 的 `mCallbackQueues` 插入回调，或监听 `doFrame(long frameTimeNanos)`。
- 指标：计算相邻两帧 `vsync` 信号时间差，扣除正常刷新周期（如 16.6ms）后统计掉帧率（Jank）与冻帧（单帧超 700ms）。

## ResourceCanary（Activity 内存泄漏与 Hprof 智能裁剪）

传统的 LeakCanary 每次检测出内存泄漏后，会在端上直接调用 `Debug.dumpHprofData()` 导出完整的 `.hprof` 内存快照（动辄 100MB ~ 500MB）。在用户手机上直接上传如此巨大的文件不仅消耗天量流量、极易触发上传失败，而且分析过程会导致手机严重卡顿甚至 OOM，完全无法直接用于线上全量监控。

### 原理：端侧 Hprof 裁剪 + 服务端异步分析

- **泄漏探测（监测层）**：
    - 与 LeakCanary 类似，监听 `ActivityLifecycleCallbacks.onActivityDestroyed()`，为已销毁的 `Activity` 创建带自定义 `ReferenceQueue` 的 `WeakReference`，并在后台延迟触发 `Runtime.getRuntime().gc()` 后检查引用队列，若对象仍未被回收则判定发生泄漏。
- **核心黑科技：端侧 Hprof 裁剪（Hprof Analyzer / Shrink）**：
    - Matrix 并没有把完整 `.hprof` 上传，而是在端侧（或借助 `fork()` 子进程防主进程冻结）对 `.hprof` 二进制文件进行**无损信息裁剪**。
    - **裁剪原理**：`.hprof` 文件中最占体积的是海量 `byte[]`（如 `Bitmap` 像素数据）和 `char[]`（字符串内容），但排查引用链（GC Roots 路径）根本不需要知道一张图片具体长什么样，只需要知道**对象之间的引用指针关系（Class ID、Object ID、Field 名称）**即可。
    - Matrix 在端侧解析 `.hprof` 的二进制 Tag（如 `HEAP_DUMP_SEGMENT`），**直接抹除所有基本类型数组（`PRIMITIVE_ARRAY_DUMP`）的实体内容，仅保留数组头部的元数据**。
    - **收益**：一个原本 **200MB** 的 `.hprof` 文件，裁剪后通常只有 **2MB ~ 5MB**（压缩率高达 95% 以上），随后再经过 Zip 压缩，轻松实现线上全量无感上报，最终在服务端运行修改版 Shark/HAHA 引擎计算出最短 GC Roots 泄漏链。

高版本适配怎么搞？

## IOCanary（主线程 I/O 与文件读写缺陷监控）

### 监控维度

1. **主线程执行磁盘 I/O（MainThreadIO）**：在 UI 线程直接读写文件或操作数据库，极易引发掉帧和 ANR。
2. **读写 Buffer 过小（SmallBuffer）**：例如使用 `FileInputStream` 逐字节读取大文件，未使用 `BufferedInputStream` 或自定义字节数组缓冲，导致频繁触发系统调用（`read`/`write`）引发用户态与内核态高频切换。
3. **重复读取同一文件（RepeatRead）**：短时间内多次打开并读取同一个未变更的配置文件或资源。
4. **资源未关闭泄漏（CloseableLeak）**：`Cursor`、`FileInputStream` 等实现了 `Closeable` 的对象被 GC 回收前未调用 `close()`。

### 底层实现原理（Java Hook + Native PLT Hook）

- **Java 层**：通过 **ASM 字节码插桩** 替换或监听 `StrictMode`（`CloseGuard` 机制检测未关闭的 `Closeable` 对象）。
- **Native 层（核心重点）**：Java 层所有文件读写最终都会走到 `libjavacore.so` / `libopenjdkjvm.so` 的 POSIX 文件系统调用。Matrix 利用 **PLT Hook（GOT 表替换）** 拦截了 `libjavacore.so`（及指定业务 `.so`）中的四大核心函数：
    - `open` / `open64`：记录文件路径、打开时间与文件描述符 `fd`。
    - `read` / `write`：统计单次读写字节数（检测 `SmallBuffer`）、累计读写耗时（检测主线程长耗时 I/O）以及同一路径的连续读取次数（检测 `RepeatRead`）。
    - `close`：汇总本次 `fd` 生命周期内的完整 I/O 指标并触发告警上报。

## SQLiteLint（数据库性能与索引缺陷静态/动态检测）

传统数据库监控只能统计某条 SQL 执行了多少毫秒（慢查询），却无法在数据量还很小（研发期只有几百条测试数据）时提前发现“缺少索引、全表扫描”等潜在性能炸弹。

### 核心原理：SQLite 官方钩子 + `EXPLAIN QUERY PLAN` 语法树分析

- **无侵入拦截 SQL**：利用 SQLite 原生提供的底层 C 级钩子 **`sqlite3_profile` / `sqlite3_trace_v2`**，零侵入捕获 App 运行期间执行的所有真实 SQL 语句及实际耗时。
- **执行计划静态分析（未雨绸缪）**：
    - 将捕获到的 `SELECT` / `UPDATE` / `DELETE` 语句自动拼接前缀 **`EXPLAIN QUERY PLAN`** 交给 SQLite 引擎解析（不实际执行数据查询，极快）。
    - 解析返回的执行计划文本：如果发现包含 **`SCAN TABLE`（全表扫描）** 而非 `SEARCH TABLE USING INDEX`（索引查找），或者出现 **`USE TEMP B-TREE FOR ORDER BY`（临时 B 树排序）**，即便当前只耗时 1ms，也会立刻判定为高危索引缺陷并告警。
- **其他检测维度**：主线程执行 SQL 事务、单次事务包含过多写操作、最左前缀匹配失效等。

## ApkChecker（包体积精细化分析与冗余治理工具）

运行在 CI/CD 流水线（PC 端命令行/Gradle 插件）中的静态分析工具，用于防止安装包体积随迭代失控膨胀。

### 核心分析能力

- **无用资源检测（UnusedResource）**：解析 `resources.arsc` 建立资源 ID 映射表，结合扫描 `classes.dex` 字节码与 `AndroidManifest.xml` / 布局 XML 中的引用关系，精准揪出未被任何代码或布局引用的僵尸图片和 XML 文件（比 Android Studio 自带 Lint 更快且支持直接输出删除清单）。
- **重复文件检测（DuplicatedFile）**：计算 APK 内所有文件（包括不同 `drawable` 目录和三方 AAR 内部）的 **MD5 哈希值**，找出内容完全一致却在不同路径重复打包的冗余资源。
- **动态库（`.so`）与 `classes.dex` 剖析**：统计各个三方 SDK 贡献的方法数、字段数与 `.so` 体积占比，检测未开启 `strip` 剥离调试符号表的膨胀 `.so` 文件，以及检测未被压缩存储的 `resources.arsc`（提示 `minifyEnabled` / `shrinkResources` 配置问题）。

## MemoryCanary / MemGuard（Native 内存与堆内存监控）

在 Matrix 后续演进中补充的底层内存治理模块，专门攻克 Java 堆之外的 **Native 内存泄漏（C++ `malloc`/`new` 未释放）** 难题。

### 核心原理：PLT Hook 内存分配器

- 通过 PLT Hook 拦截目标业务 `.so`（如音视频引擎、图像处理库）的底层 C/C++ 内存分配与释放函数：**`malloc`、`calloc`、`realloc`、`memalign`、`free`**。
- **采样回溯与哈希统计**：
    - 在 `malloc` 拦截中记录分配地址、大小，并通过高性能栈回溯库（如 `libunwind` 或基于 FP 帧指针的极速回溯）抓取当前 C++ 调用栈，存入高效的无锁哈希表中。
    - 在 `free` 拦截中根据指针地址从哈希表中移除对应记录。
    - 当检测到进程 PSS / RSS 物理内存超过警戒水位时，直接导出哈希表中**长期未被释放且累计占用内存 Top N 的 C++ 调用栈**，精准定位 Native 内存泄漏源头。


---
*参考*  

[Matrix](https://github.com/Tencent/matrix)
