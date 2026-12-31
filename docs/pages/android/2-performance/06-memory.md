# 内存优化

## 理论基础

### 应用进程内存构成

- Java Heap（ART 虚拟机堆）：存放 Java/Kotlin 对象实例。受限于系统为单进程设定的堆上限（通过 ActivityManager.getLargeMemoryClass() 获取，通常为 256MB ~ 512MB），一旦突破上限直接抛出 OutOfMemoryError。
- Native Heap（原生堆）：C/C++ 代码通过 malloc/new 分配的内存，以及第三方 SO 库、音视频编解码器、WebView 内核占用的内存。不受 Java 堆上限限制，但受制于设备总物理内存。
- Graphics（图形显存）：OpenGL ES / Vulkan 纹理、Surface 缓冲区等 GPU 共享内存。
- Code（代码段与资源映射）：通过 mmap 映射的 Dex 字节码、OAT/ODEX 机器码、SO 库及 resources.arsc 资源表。
- 系统资源与虚拟内存（Thread / FD / VSS）：
    - 32 位进程虚拟地址空间（VSS）上限仅为 4GB（用户态约 3GB）；每个线程默认占用约 1MB 栈空间。
    - 单进程文件描述符（FD）默认上限通常为 1024 个（Socket、文件流、HandlerThread 均消耗 FD）。

### 底层机制

Bitmap 内存模型演进：

- Android 3.0 ~ 7.1：像素数据存放在 Java Heap，极易撑爆虚拟机堆上限。
- Android 8.0+：像素数据重新迁回 Native Heap，并通过 NativeAllocationRegistry 机制将 Native 内存与 Java 层的 Bitmap 对象绑定——当 Java 对象被 GC 回收时，通过虚引用（Cleaner）异步触发 Native 像素内存的释放。

LMK（Low Memory Killer）查杀机制：

- 当系统整体物理内存吃紧时，用户态守护进程 lmkd 会根据进程的 oom_score_adj 优先级评分，从低优先级到高优先级依次强杀进程以回收内存（顺序通常为：空进程 -> 后台缓存进程 -> 服务进程 -> 可见进程 -> 前台进程）。

GC（垃圾回收）机制与性能影响：

- Android 5.0 ~ 7.1（CMS 并发标记清除）：标记阶段并发，但容易产生内存碎片，导致大对象分配失败或触发耗时极长的全量压缩 GC。
- Android 8.0 ~ 12（CC 并发复制）：引入 Region 区域管理与读屏障（Read Barrier），支持后台并发整理移动对象，彻底解决堆碎片化问题。
- Android 13+（CMC 并发标记压缩）：利用 Linux userfaultfd 机制实现无感内存整理，进一步降低内存占用与停顿时间。

读屏障的原理：读屏障本质上是 ART 编译器在每次读取对象引用前插入的一段状态检查指令。在 CC 并发复制 GC 期间，它会检查目标对象头的锁字状态位：如果对象不在待回收区，走 Fast Path 纳秒级直接返回；如果对象还在旧空间，就会触发 Slow Path，让当前应用线程通过 CAS 竞争，亲自把对象拷贝到新空间、留下转发指针并修正引用后再返回。它用单次引用读取的微小代价，换取了并发移动对象时免除全局 STW 的内存一致性。  

写屏障的原理：  

userfaultfd原理：应用程序先调用系统调用 userfaultfd() 创建一个特殊的文件描述符（fd），向内核注册一段虚拟内存区间。之后，只要有任何线程访问这段区间内尚未就绪的内存页，内核就会立刻挂起该访问线程，并通过这个 fd 发送一条消息通知用户的后台监控线程，由它处理。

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

## 度量指标

两类基本的内存页：

- 匿名内存是指没有设备存储空间中的文件支持的内存这包括由 C 的 malloc 等函数分配的内存，以及为堆上的对象分配的内存。
- 文件支持的内存是直接从存储中的文件映射的内存。包括可执行文件（如 DEX 文件）和字体等资源。

RSS、PSS 和 USS：

- RSS（常驻内存），用于衡量进程使用的总页数，包括共享页。
- USS（独占内存），仅由自己的进程使用、不与其他任何进程共享的页数。
- PSS（按比例分摊的内存），USS 加上您的进程与其他进程共享的页面的比例份额。

极值预警指标：

- 监控 /proc/self/status 中的线程数
- /proc/self/fd 数量
- 监控线上 Java OOM 率
- LMK 后台查杀率（Android 11+ 通过 `getHistoricalProcessExitReasons()` 归因 `REASON_LOW_MEMORY`）。

GC 频率与阻塞时长（可通过 Debug.getRuntimeStat() 采集）：

- art.gc.gc-count / art.gc.gc-time（总 GC 次数与总耗时）
- art.gc.blocking-gc-count / art.gc.blocking-gc-time（阻塞式 GC 次数与耗时）

## 内存问题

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
3. 虚拟内存（VSS）耗尽（32位进程高发）：加载过多 SO 库、大文件 `mmap` 映射或线程栈总占用撑爆 3GB 用户态虚拟空间。
4. FD（文件描述符）超限：Socket、文件流或 `HandlerThread` 泄漏突破 1024 上限，导致底层创建匿名共享内存（Ashmem）失败。

### 内存抖动

短时间内大量创建并销毁临时对象，内存曲线呈高频锯齿状，触发频繁 GC 引发 STW 卡顿。常见场景：

1. 高频 UI 渲染路径：在 `View.onDraw()`、`RecyclerView.onBindViewHolder()` 中 `new` 对象（如 `Paint`、`Rect`、临时集合）。
2. 高频循环与数据解析：循环体内使用 `+` 拼接字符串（改用 `StringBuilder`）、高频 JSON 序列化或正则匹配创建临时实例。
3. 频繁自动装箱：在高频调用中使用 `HashMap<Integer, Object>` 导致大量 `Integer` 包装对象分配（改用 `SparseArray` 或 `ArrayMap`）。

## 工具

### 常用工具

**adb 命令行**：

- `adb shell dumpsys meminfo <pkg>`：查看各分区实时内存（`Java/Native Heap`、`Graphics`、`TOTAL PSS`）及存活 `Activities/Views` 数量。
- `adb shell am dumpheap <pid> /data/local/tmp/test.hprof`：命令行导出堆快照。

**Android Studio Memory Profiler**：实时观察内存曲线（定位锯齿状抖动），录制 Allocation Tracking（分配堆栈），手动触发 GC 并 Dump `hprof` 文件。

**MAT**：导入转换后的 `hprof`，通过 Histogram（直方图）查看类实例数量，利用 Dominator Tree（支配树） 定位大对象（Retained Heap）及到 GC Roots 的最短强引用链。

**Perfetto（`heapprofd`）**：排查 Native 内存泄漏，无侵入追踪 C/C++ 层 `malloc/new` 的调用堆栈。

### 开源工具

**LeakCanary（线下自动化）**：`WeakReference` + `ReferenceQueue`。页面 `onDestroy` 时创建关联 `ReferenceQueue` 的 `KeyedWeakReference`；延时 5 秒后触发 GC，若引用未进入 `ReferenceQueue`（二次确认后仍未回收），判定为内存泄漏并自动导出解析 `hprof`。

**KOOM / Matrix（线上无感监控）**：利用 Linux `fork()` 的写时复制（COW）机制，在子进程中无感导出 `hprof`（避免主进程冻结导致 ANR），端侧裁剪 `Bitmap.mBuffer` 等冗余数据后压缩上报；Native 泄漏线上通过 PLT Hook 拦截 `malloc/free` 采样定位。

### Native 内存监控与分析

初步分析：先通过 `adb dumpsys meminfo` 观测，若 `Java Heap` 平稳但 `Native Heap` / `Graphics` 单向增长不回落，即可定界为 Native 泄漏。

线下分析（Perfetto (`heapprofd`)）：（Android 10+ 首选）无侵入采样追踪 `malloc/free`，通过火焰图（FlameGraph）直接锁定未释放内存的 C++ 调用栈。

线上监控（PLT Hook ）：利用 `bhook` / `xHook` 修改目标 SO 的 GOT 表，拦截 `libc.so` 中的 `malloc/calloc/realloc/free`；分配时记录 `{ptr, size, stack_id}` 至全局映射表，`free` 时移除；水位超标时按 `stack_id` 聚合上报未释放内存的 Top 堆栈。

## 核心优化实践

- **图片治理**：按 `ImageView` 尺寸计算 `inSampleSize` 下采样；无透明通道图片使用 `RGB_565` 节省 50% 内存；统一图片框架监控大图告警。
- **缓存与系统回调**：收口全局 `LruCache`；重写 `onTrimMemory()`，在退后台（`TRIM_MEMORY_UI_HIDDEN`）及低内存警告时分级释放缓存防 LMK 查杀。
- **高低端机分级（Trade-off）**：低端机关闭启动预加载、减小缓存上限、降级图片色彩精度，以轻微耗时换取零 OOM 稳定性。
- **防劣化治理**：CI/CD 每日构建集成自动化遍历 + LeakCanary 拦截新增泄漏；Custom Lint 禁止私自 `new Thread()` 与绕过图片库解码。

---
*参考*  

  [Android性能优化-内存泄露的检查与处理](https://mp.weixin.qq.com/s?__biz=MzI0MjE3OTYwMg==&mid=2649547284&idx=1&sn=78b6b1e07680ae9898ff65c5ca24f8db&scene=21#wechat_redirect)  
  [LeakCanary 内存泄露监测原理研究](http://www.jianshu.com/p/5ee6b471970e)  
  <https://juejin.cn/post/7123452813656457253>
