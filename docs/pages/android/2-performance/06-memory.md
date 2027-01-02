# 内存优化

## 理论基础

[Android 内存管理机制](../../cs/os/21-memory-android.md)

- **核心统计指标**：VSS（虚拟内存，32位上限3G）、RSS（含共享库的物理内存）、PSS（按比例均摊共享库的物理内存，LMK 评估核心）、USS（进程独占物理内存，排查泄漏最准）。
- **虚拟内存映射**：`malloc`/`mmap` 仅分配虚拟地址（VSS 涨），首次读写触发缺页才分配物理页（PSS 涨），释放需触发 `madvise(MADV_DONTNEED)` 才归还内核。
- **缺页机制**：minorFault（分配匿名页或命中缓存，无 IO，高频抢 CPU）、majorFault（读磁盘未缓存文件或解压 ZRAM，同步阻塞易卡顿）。
- **写时复制（COW）**：Zygote `fork` 子进程共享预加载只读页，修改静态变量会打破 COW 导致 `Private Dirty` 物理内存膨胀。
- **应用进程内存构成**：Java Heap（ART 堆，超限 OOM）、Native Heap（C/C++ 堆，注意 `scudo` 外部碎片导致 Alloc 小但 PSS 高）、Graphics（`DMA-BUF`/`GL mtrack` 显存，不可换出且计入 PSS）、Code（`mmap` 映射 Dex/So/Resources）、Stack 与系统句柄（线程栈默认 1MB、FD 上限 1024、Binder 缓冲区 1016KB）。
- **垃圾回收算法**：CMS（5.0~7.1，堆碎片，写屏障）、CC（8.0~12，并发拷贝无碎片，Baker 软件读屏障）、CMC（13+，基于 `userfaultfd` 硬件缺页压缩，零读屏障）。
- **Bitmap 内存模型**：3.0~7.1 存放在 Java Heap（易 OOM）；8.0+ 迁回 Native Heap，通过虚引用 `NativeAllocationRegistry` 随 Java 对象回收释放。
- **ZRAM 与内存颠簸**：物理内存紧张时匿名页压缩换入 ZRAM（计入 `SwapPss`），频繁换入换出触发主线程 `D` 状态同步等待，超 5 秒引发 ANR。
- **LMK 机制**：`lmkd` 监测内核 PSI 内存阻塞压力，按 `oom_score_adj` 从高到低查杀进程（后台 → 前台），内存极度吃紧时直接向前台发 `SIGKILL`（无堆栈闪退，Android 11+ 靠 `ApplicationExitInfo` 归因）。

## 度量指标与采集

### 度量指标

VSS、RSS、PSS 和 USS

- VSS（虚拟内存），进程可访问的全部虚拟地址空间（32 位上限约 3GB），包含未分配物理页的部分。
- RSS（常驻内存），用于衡量进程使用的总页数，包括与其他进程共享的页。
- USS（独占内存），仅由当前进程独自使用、不与其他任何进程共享的物理页数，排查泄漏最准确。
- PSS（按比例分摊的内存），USS 加上进程 + 其他进程共享页面的比例份额，是系统评估内存水位与触发查杀的核心指标。

极值预警指标：

- 监控 /proc/self/status 中的线程数
- /proc/self/fd 数量
- 监控线上 Java OOM 率
- LMK 后台查杀率（Android 11+ 通过 `getHistoricalProcessExitReasons()` 归因 `REASON_LOW_MEMORY`）。

GC 频率与阻塞时长：

可通过 Debug.getRuntimeStat() 采集

- art.gc.gc-count / art.gc.gc-time（总 GC 次数与总耗时）
- art.gc.blocking-gc-count / art.gc.blocking-gc-time（阻塞式 GC 次数与耗时）

### 线下指标采集

- 进程内存分区快照：通过 `adb shell dumpsys meminfo <package_name>` 定期采集基准场景下的 `Java Heap`、`Native Heap`、`Graphics`（`GL mtrack`）、`Code`、`Stack`、`TOTAL PSS` 以及 `Private Dirty`（排查 COW 破坏与泄漏的核心指标）。
- 页表与内核压力剖面：通过 `adb shell showmap <pid>` 或 `cat /proc/<pid>/smaps_rollup` 查看 `SwapPss`（ZRAM 换出量）；通过 `cat /proc/pressure/memory` 观测整机 `some` 与 `full` 内存阻塞压力。
- 极值句柄水位监控：持续读取 `/proc/self/status` 中的 `Threads` 字段监控线程总数，统计 `/proc/self/fd` 目录下的软链接数量监控文件描述符占用。

### 线上指标采集

- Java OOM 率与 GC 阻塞监控：通过 `Debug.getRuntimeStat()` 采集并上报 `art.gc.blocking-gc-count`（阻塞式 GC 次数）与 `art.gc.blocking-gc-time`（阻塞式 GC 总耗时），定位高频 GC 引发的卡顿。
- `lmkd` 查杀归因（Android 11+）：冷启动时调用 `ActivityManager.getHistoricalProcessExitReasons()` 读取上一次进程退出原因，统计 `ApplicationExitInfo.REASON_LOW_MEMORY` 占比并关联退出前的页面轨迹与最后上报的 `PSS` / `Graphics` 水位。

## 诊断工具

### 常用工具

**adb 命令行**：

- `adb shell dumpsys meminfo <pkg>`：查看各分区实时内存（`Java/Native Heap`、`Graphics`、`TOTAL PSS`）及存活 `Activities/Views` 数量。
- `adb shell am dumpheap <pid> /data/local/tmp/test.hprof`：命令行导出堆快照。

**Android Studio Memory Profiler**：实时观察内存分配波形（锯齿状剧烈波动即为内存抖动），录制 Allocation Tracking 定位高频对象分配堆栈，手动触发 GC 并导出 `.hprof` 堆转储快照。

**MAT**：导入转换后的 `hprof`，通过 Histogram（直方图）查看类实例数量，利用 Dominator Tree（支配树） 定位大对象（Retained Heap）及到 GC Roots 的最短强引用链。

**Perfetto（`heapprofd`）**：排查 Native 内存泄漏，无侵入追踪 C/C++ 层 `malloc/new` 的调用堆栈。

### 开源工具

**LeakCanary（线下自动化）**：`WeakReference` + `ReferenceQueue`。页面 `onDestroy` 时创建关联 `ReferenceQueue` 的 `KeyedWeakReference`；延时 5 秒后触发 GC，若引用未进入 `ReferenceQueue`（二次确认后仍未回收），判定为内存泄漏并自动导出解析 `hprof`。

**KOOM / Matrix（线上无感监控）**：利用 Linux `fork()` 的写时复制（COW）机制，在子进程中无感导出 `hprof`（避免主进程冻结导致 ANR），端侧裁剪 `Bitmap.mBuffer` 等冗余数据后压缩上报；Native 泄漏线上通过 PLT Hook 拦截 `malloc/free` 采样定位。

### Native 内存与显存排查

- 问题定界：观察 `dumpsys meminfo`，若 `Java Heap` 平稳但 `Native Heap` 单向增长不回落，定界为 Native 泄漏；若 `Graphics`（`GL mtrack`）持续上涨，定界为 GPU 纹理或 Surface 缓冲区泄漏。
- 线下采样追踪（Perfetto `heapprofd`）：Android 10+ 首选工具，无需修改应用代码即可对 `libc.so` 的 `malloc`/`new` 进行低开销采样，生成内存分配火焰图（FlameGraph）直接锁定未释放的 C++ 调用栈。
- 线上轻量监控（PLT Hook）：利用 `bhook` 或 `xHook` 修改目标 `.so` 的 GOT 表，拦截 `malloc`/`calloc`/`realloc`/`free`；分配时记录 `{ptr, size, stack_id}` 至无锁哈希表，`free` 时移除；水位超标时按 `stack_id` 聚合上报未释放内存的 Top 调用栈。
- 图形显存排查：通过 `adb shell dumpsys gfxinfo <package_name>` 检查视图渲染管线缓存；在具备调试权限的设备上查看 `/sys/kernel/debug/dma_buf/bufinfo` 追踪未释放的 `DMA-BUF` 句柄归属。

## 常见内存问题

### 内存泄漏

常见的 Java 层内存泄漏场景：

1. **单例模式的不当使用**：静态的单例模式会在应用的生命周期内一直存在，如果穿入Activity的Context对象，会导致Activity对象一直得不到释放，造成内存泄漏。  
   ***解决办法：*** 单例模式必要的时候才使用，使用单例的时候，如果需要传入Context，尽量使用Application的Context。

2. **非静态内部类**：非静态内部类会隐式持有外部类的引用，如果内部类的存活周期比较长，也会造成外部类的对象得不到释放。  
   ***解决办法：*** 必要时使用静态内部类或者外部类代替。

3. **Handler，Thread，Timer等**：原理和非静态内部类类似，在Activity中定义Handler，Thread，Timer等，它们会隐式持有Activity的引用，如果有延时操作，会造成Activity结束以后，内存得不到释放。  
   ***解决办法：*** 使用弱引用获取Activity实例，在Activity的onDestory()方法中取消Handler的消息，关闭线程池，取消Timer.

4. **WebView造成的泄漏**：WebView加载网页会开启异步线程，页面结束之后，线程没有结束，造成内存泄漏。
   ***解决办法：*** 1. 手动调用WebView的onStop()和onDestroy()方法，在页面结束的时候，移除WebView所有的子View; 2. 使用多进程，将加载网页的Activity放在单独的进程中。

5. **资源对象未关闭**：Cursor，IO流等对象使用完之后必须关闭，未关闭会造成内存泄漏。
   ***解决办法：*** 及时关闭资源对象。  

6. **BroadCastReceiver，EventBus等没有及时解注册**  
    ***解决办法：*** 适当的时候解注册。

### OOM

常见 OOM 的原因：

1. Java 堆内存耗尽：内存泄漏累积，或一次性加载超大对象（如未压缩的原图 Bitmap、全量列表数据）突破堆上限。
2. 线程数超限（`pthread_create failed`）：裸线程泛滥导致进程线程数触达内核上限或耗尽虚拟内存，即使 Java 堆空闲仍报 OOM。
3. 虚拟内存（VSS）耗尽（32位进程高发）：加载过多 so 库、大文件 `mmap` 映射或线程栈总占用撑爆 3GB 用户态虚拟空间。
4. FD（文件描述符）超限：Socket、文件流或 `HandlerThread` 泄漏突破 1024 上限，导致底层创建匿名共享内存（Ashmem）失败。

### 内存抖动

短时间内大量创建并销毁临时对象，内存曲线呈高频锯齿状，触发频繁 GC 引发 STW 卡顿。常见场景：

1. 高频 UI 渲染路径：在 `View.onDraw()`、`RecyclerView.onBindViewHolder()` 中 `new` 对象（如 `Paint`、`Rect`、临时集合）。
2. 高频循环与数据解析：循环体内使用 `+` 拼接字符串（改用 `StringBuilder`）、高频 JSON 序列化或正则匹配创建临时实例。
3. 频繁自动装箱：在高频调用中使用 `HashMap<Integer, Object>` 导致大量 `Integer` 包装对象分配（改用 `SparseArray` 或 `ArrayMap`）。

## 分层专项优化实践

### Java 层内存泄漏与抖动治理

- 生命周期绑定与解注册：严禁在静态单例或长生命周期对象中持有 `Activity` 引用（统一使用 `ApplicationContext`）；页面销毁时（`onDestroy`）强制移除 `Handler` 未执行消息（`removeCallbacksAndMessages(null)`）、取消异步任务并解注册 `BroadcastReceiver`、EventBus 及系统监听器。
- 非静态内部类收敛：将异步回调、Runnable、TimerTask 统一声明为 `static` 静态内部类，需要操作外部页面时通过 `WeakReference` 持有并在执行前判空。
- 消除高频路径内存抖动：严禁在 `View.onDraw()`、`RecyclerView.onBindViewHolder()` 及高频循环中创建 `Paint`、`Rect`、临时集合或使用 `+` 拼接字符串（提前初始化复用或改用 `StringBuilder`）；基本类型键值映射统一使用 `SparseArray`、`LongSparseArray` 或 `ArrayMap` 替代 `HashMap`，消除自动装箱开销。
- 收敛大对象分配（LOS）：避免一次性将超大文件或全量数据库表读入单个 `byte[]` 或 `String`（流式分块处理），防止触发大对象空间频繁 `mmap`/`munmap` 与 GC。
- 缓存与系统回调：收口全局 `LruCache`；重写 `onTrimMemory()`，在退后台（`TRIM_MEMORY_UI_HIDDEN`）及低内存警告时分级释放缓存防 LMK 查杀。

### Bitmap 与图形显存（Graphics）治理

- 按需下采样与色彩降级：加载图片前通过 `inJustDecodeBounds = true` 读取原始宽高，结合目标 `ImageView` 尺寸计算 `inSampleSize` 进行下采样；无需透明通道的列表大图或背景图强制使用 `RGB_565`（每像素 2 字节，相比 `ARGB_8888` 直接节省 50% 内存）。
- 硬件位图（`Bitmap.Config.HARDWARE`）合理取舍：Android 8.0+ 对无需 CPU 像素修改的纯展示图片开启硬件位图，像素直接存入 `DMA-BUF` 显存，省去 Native 堆拷贝开销（但禁止在软件 Canvas 中绘制硬件位图）。
- 显式释放图形缓冲区：使用 `SurfaceTexture`、`Surface`、OpenGL 纹理（`glDeleteTextures`）或播放器硬解实例时，必须在页面退后台或销毁时主动调用 `release()` 释放底层 `DMA-BUF`，防止 `GL mtrack` 不可换出内存持续累积。
- 全局缓存分级响应：收口全 App 图片缓存与对象池上限，重写 `Application` 与页面的 `onTrimMemory(level)` 回调——当收到 `TRIM_MEMORY_UI_HIDDEN`（退后台）时清理非核心 UI 缓存；收到 `TRIM_MEMORY_RUNNING_CRITICAL` 或 `TRIM_MEMORY_BACKGROUND` 时大幅缩减 `LruCache` 容量，防止被 `lmkd` 查杀。

### Native 内存监控与分析

分析方法：

初步分析：先通过 `adb dumpsys meminfo` 观测，若 `Java Heap` 平稳但 `Native Heap` / `Graphics` 单向增长不回落，即可定界为 Native 泄漏。

线下分析（Perfetto (`heapprofd`)）：（Android 10+ 首选）无侵入采样追踪 `malloc/free`，通过火焰图（FlameGraph）直接锁定未释放内存的 C++ 调用栈。

线上监控（PLT Hook ）：利用 `bhook` / `xHook` 修改目标 SO 的 GOT 表，拦截 `libc.so` 中的 `malloc/calloc/realloc/free`；分配时记录 `{ptr, size, stack_id}` 至全局映射表，`free` 时移除；水位超标时按 `stack_id` 聚合上报未释放内存的 Top 堆栈。

常见问题解决方案：

- WebView 独立进程隔离：WebView 内核极易产生百兆级 Native 内存与显存驻留且难以完全释放，将 H5 容器 Activity 放入独立子进程（`android:process=":web"`），在所有网页关闭且子进程退后台后主动销毁进程，彻底回收所有 Native 与显存占用；单进程内销毁 WebView 前先从父容器 `removeView`，再依次执行 `stopLoading()`、`clearHistory()`、`removeAllViews()` 和 `destroy()`。
- Native 内存池与碎片控制：音视频与算法模块避免高频分配释放零散大小不一的堆块，统一使用定长内存池（Object Pool）复用缓冲区，降低 `scudo` 分配器的页内碎片率；大块临时缓冲区释放后按需触发 `mallopt(M_PURGE, 0)` 主动归还空闲物理页。

### 系统句柄（线程栈与 FD）与冷启动优化

- 线程收敛与栈空间裁剪：严禁业务代码中私自 `new Thread()`，所有异步任务收口至全局统一管理的分类线程池（按 CPU 密集型、I/O 密集型隔离，配置合理核心线程数与超时回收）；对于虚拟内存吃紧或线程数较多的场景，通过 `pthread_attr_setstacksize` 或 PLT Hook 拦截 `pthread_create` 将默认 1MB 线程栈裁剪至 256KB ~ 512KB。
- 文件描述符（FD）防泄漏：所有 `Cursor`、数据库句柄、网络流与文件流强制使用 Kotlin `use {}` 或 Java `try-with-resources` 自动关闭；排查 `HandlerThread` 用完未调用 `quitSafely()` 导致的 `Looper` 管道 FD 泄漏（可通过遍历 `/proc/self/fd` 读取软链接路径定位具体泄漏的 `anon_inode:[eventpoll]` 或文件路径）。
- 冷启动物理页重排与 COW 保护：利用启动期方法调用序列采集（PGO / 布局重排工具）将冷启动高频函数集中排列在 `.dex` 与 `.so` 头部连续物理页中，减少主缺页次数；推迟非首屏静态变量初始化，避免启动期大面积打破 Zygote 写时复制产生 `Private Dirty`。
- 高低端机分级策略（Trade-off）：根据设备总物理内存（`ActivityManager.getMemoryInfo()`）划分机型等级，低端机自动关闭启动预加载、下调图片与视频预缓存上限、降级动画帧率与纹理精度，以轻微耗时换取极致的防 OOM 与防查杀稳定性。

## 工程防劣化

### 线下准入规则

- 自定义 Lint 静态卡点：PR 阶段配置自定义 Lint 规则，拦截高危写法：
    - 禁止业务代码调用 `new Thread()` 或 `Executors.newCachedThreadPool()`（强制走统一线程池）。
    - 禁止绕过统一图片加载框架直接调用 `BitmapFactory.decodeResource()` / `decodeStream()`。
    - 禁止 `Cursor` 与 `Closeable` 流未包裹关闭逻辑。
- 构建期 16KB 对齐校验：CI 流水线自动检查所有新增与升级的 `.so` 动态库 ELF 段对齐属性，拦截未满足 `16KB` 对齐的原生库合入。
- 核心场景 PSS 红线卡点：在发版前执行核心路径（冷启动、信息流滑动、直播/视频播放、退后台静默）自动化内存压测，对比上一版本基准线；一旦峰值 `PSS`、`Graphics` 或退出后台后残留内存增长超过阈值（如 +5%），直接阻断发版流程。

### 自动化巡检

- 每日巡检：CI 每日定时打包并在云测真机上运行自动化 Monkey / UI 遍历脚本（集成 LeakCanary），自动抓取页面反复进出后的内存泄漏报告并分发给对应业务线修复。

### 线上监控告警

线上核心监控指标：

- 稳定性结果指标：Java OOM 崩溃率、基于 `ApplicationExitInfo` 统计的 `REASON_LOW_MEMORY`（LMK 查杀率，区分前后台进程状态）。
- 运行期水位指标：分场景上报的 `PSS` 峰值（重点关注 P95 分位）、`Java Heap` 占用比例、`Native Heap` 与 `Graphics` 显存大小。
- 资源句柄与性能指标：阻塞式 GC 次数与累计耗时（`blocking-gc-count` / `blocking-gc-time`）、单进程线程数峰值（`/proc/self/status`）、文件描述符 FD 数量（`/proc/self/fd`）及 32 位设备虚拟内存 `VmSize`。

异常告警与端侧熔断机制：

- 灰度版本大盘阻断：新版本灰度期间实时对比上一正式版基线，一旦 OOM 率、LMK 前台被杀率或 P95 `PSS` 峰值异常上涨超过阈值（如 +10%），立即触发告警并自动暂停灰度放量。
- 端侧高水位自救熔断：端侧后台监控线程周期性轮询内存与句柄水位；当 Java 堆占用突破 85% 或整机进入低内存状态时，立即触发熔断降级——强制清空全局图片与数据缓存池、暂停非核心后台预加载任务、降级动画与纹理精度，避免进程直接触发 OOM 或被系统强杀。
- 现场快照抓包与派单：触发高水位阈值的同时，异步执行 `fork` 子进程导出裁剪版 `hprof`（或触发 Native 内存与 FD 句柄堆栈采样），端侧按特征指纹做频次去重后静默上报，监控平台聚合同类问题自动建单分派给对应业务负责人。

---
*参考*  

  [Android性能优化-内存泄露的检查与处理](https://mp.weixin.qq.com/s?__biz=MzI0MjE3OTYwMg==&mid=2649547284&idx=1&sn=78b6b1e07680ae9898ff65c5ca24f8db&scene=21#wechat_redirect)  
  [LeakCanary 内存泄露监测原理研究](http://www.jianshu.com/p/5ee6b471970e)  
  <https://juejin.cn/post/7123452813656457253>
