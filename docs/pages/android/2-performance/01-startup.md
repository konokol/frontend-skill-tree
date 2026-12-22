# 启动优化

## 定指标

在开展优化前，必须建立精确的打点锚点与衡量标准：

### 关键时间节点与阶段划分

**进程创建阶段**：点击桌面图标 -> `Application.attachBaseContext()`（系统创建进程、初始化 Runtime、加载 Dex）。
**Application 初始化阶段**：`Application.attachBaseContext()` -> `Application.onCreate()` 结束（主要耗在三方 SDK 初始化、组件注册）。
**Activity 生命周期与渲染阶段**：`Application.onCreate()` 结束 -> 首页 `Activity.onCreate()` / `onResume()` -> **首帧上屏**（`onWindowFocusChanged(true)` 或 `ViewTreeObserver.OnPreDrawListener`）。
**首屏完全展示阶段（TTFD）**：首帧上屏 -> 异步业务数据请求返回、骨架屏消失、核心内容完整渲染（业务调用 `reportFullyDrawn()` 埋点）。

### 核心观测指标

一种划分方式：
**TTID (Time to Initial Display)**：首帧渲染时间。
**TTFD (Time to Full Display)**：完全展示时间。

另一种方式：
**FP（First Paint）**：首次绘制
**FFP（First Full Paint）**：首次全屏绘制

**警惕“伪优化”与懒加载集中化**：将任务全丢到异步或延迟到首帧后执行，若缺乏并发与时机控制，会导致首页虽然出来了但卡死十几秒无法操作，甚至白屏。启动优化必须着眼于 T1 -> T4 的完整用户可操作体验。
**分位数与大盘维度**：线上不看平均值，重点盯防 P50、P90、P95，按高中低端机型、系统版本、冷/温/热启动拆分观测。

## 优化策略全景

### 常规优化

**闪屏体验与页面合并**：

- **Android 12+**：统一适配官方 `SplashScreen` API。
- **预览窗口分级（今日头条实践）**：预览窗口实现闪屏效果在高端机上极度“跟手”，但在中低端机上会拉长整体闪屏停留感知；建议仅在 **Android 6.0 / 7.0 以上或中高配置机型**启用预览闪屏。
- **Activity 合并（Single Activity）**：去掉独立的 `SplashActivity`，将其作为 `MainActivity` 的子 View 覆盖，动画结束直接移除，可省去约 100ms 左右的 Activity 生命周期与窗口切换开销（注意处理好扫一扫、DeepLink 等外部拉起路由）。

**业务梳理与场景化降级**：

- **按启动场景加载**：区分桌面图标冷启动与外部路由（如扫一扫、Push 通知）拉起，按需加载最小模块集合。
- **低端机降级与数据驱动决策**：面对产品经理的预加载诉求，用数据说话——证明启动速度提升带来的全局留存与转化收益 > 1% 边缘功能取消预加载的损耗。
- **多进程延迟拉起（防 LMK 雪崩）**：启动期严禁过早拉起下载、音视频、Push 等子进程。新进程不仅会与主进程、System Server 争抢 CPU，在低内存设备上还极易触发 LMK（Low Memory Killer），引发系统频繁杀进程与保活拉起，导致主进程严重卡顿（实测延迟拉起子进程可使低端机启动提速 5%~8%）。

**启动期耗时操作治理**：

- **布局与渲染**：使用 `ConstraintLayout` 扁平化层级；非首屏模块（如弹窗、引导层）使用 `ViewStub` 懒加载；利用 `AsyncLayoutInflater` 子线程预解析 XML 布局。
- **IPC（跨进程通信）治理**：启动期间频繁调用 `PackageManagerService`、`TelephonyManager` 等系统 Binder 接口耗时极高，对设备信息、版本号等静态结果进行本地/内存缓存。
- **IO 层面**：全量替换 `SharedPreferences` 为基于 `mmap` 的 MMKV / DataStore，消除全量 XML 解析及 `fsync` 阻塞；减少启动期零碎小文件读写。
- **GC 抑制与对象复用**：通过 `Debug.getRuntimeStat("art.gc.blocking-gc-time")` 监控阻塞式 GC 耗时；启动期避免大量字符串拼接与序列化操作，复用 `Byte[]` / `Buffer`，减少对象逃逸（尽量让短生命周期对象在栈上分配/销毁）。
- **CPU 层面**：严禁业务方私自 `new Thread()`，收口至全局统一线程池，按 CPU 密集型与 IO 密集型隔离队列，控制启动期并发度。

### 启动任务调度优化（核心架构）

#### 核心思路

1. **解决依赖关系**：明确任务前置依赖，避免时序错乱导致的空指针或异常。
2. **提高并行度**：利用多核 CPU 让无依赖的任务并发执行。
3. **优化主线程耗时**：非必须主线程的任务下沉至子线程。
4. **动态调整任务执行顺序**：解决同步任务阻塞异步任务的问题。

#### 落地机制：分阶段启动 + 有向无环图（DAG）

**分阶段调度**：

- **阶段一（隐私合规前）**：仅保留崩溃监控等合规允许的极简初始化。
- **阶段二（首屏前核心）**：网络、路由、图片库等影响首屏渲染的任务，通过 DAG 并发初始化。
- **阶段三（首帧后闲时）**：利用 `IdleHandler` 或在 `onWindowFocusChanged(true)` 后延时初始化推送、分享、支付等非首屏 SDK。

**DAG 与 Android StartUp 核心实现原理**：

1. **拓扑排序（Kahn 算法）**：统计每个任务（`Startup`）的依赖数作为入度（inDegree），构建子任务映射表（`startupChildrenMap`）。将入度为 0 的任务放入队列，依次出队并使其子任务入度减 1，直至所有任务排序完成（同时检测是否存在循环依赖）。
2. **任务间同步等待（`CountDownLatch`）**：为每个任务分配一个闭锁 `CountDownLatch(dependenciesCount)`。任务执行 `run()` 前先调用 `toWait()` 阻塞等待；前置父任务执行完毕后，通过 `notifyChildren()` 调用所有子任务的 `toNotify()`（即 `countDown()`）唤醒子任务。
3. **主线程等待机制（`waitOnMainThread`）**：对于在子线程执行、但首屏渲染前必须完成的任务（`!callCreateOnMainThread() && waitOnMainThread()`），在 `StartupManager` 中维护一个全局 `CountDownLatch`。主线程在分发完所有任务后调用 `await()` 阻塞，待这些关键子线程任务全部 `countDown()` 后再放行主线程继续走 `Activity` 渲染。
4. **拓扑排序进阶优化（避免主线程任务阻塞异步分发）**：
    - *痛点*：如果拓扑排序结果中，一个耗时的主线程任务排在前面，会导致后续的异步子线程任务迟迟无法被遍历分发到线程池中。
    - *解法*：在拓扑排序输出最终列表时，将任务拆分为 `threads`（子线程集合）和 `main`（主线程集合），优先将 `threads` 集合加入执行队列并分发至线程池，再执行 `main` 集合，实现真正的极限并发。
5. **自动化注册与 ContentProvider 合并**：三方库各自注册 `ContentProvider` 会导致应用启动时反射实例化耗时剧增。通过单一的 `StartupProvider` 扫描 `AndroidManifest` 中的 `<meta-data>` 配置，利用反射与递归向上查找所有前置依赖任务，实现零侵入自动注册与统一调度。

### 底层黑科技

**1、低版本 Dex 加载优化（参考抖音 BoostMultiDex 实践）**：

背景痛点：Android 5.0 以下（Dalvik 虚拟机）首次安装启动时，系统会同步执行 `dexopt`（将 dex 转为 odex），主线程阻塞严重导致 ANR。

核心思路：首次启动时，拉起一个独立后台进程专门执行 `odex` 操作；同时主进程先通过 JNI 找到系统已加载的 Dex 列表，把从 APK 中直接解压出来的 secondary dex 文件直接注入到 `PathClassLoader` 中执行（跳过阻塞的 `dexopt`）；若代码执行时依赖的类尚未就绪，通过过渡 Loading 界面等待后台进程 `odex` 完成后再无缝切换。

**2、二进制重排 / Dex Layout 重排（减少缺页中断 Major Page Fault）**：

原理：操作系统通过 `mmap` 以内存页（Page，通常 4KB）为单位按需加载代码。未优化时，启动期调用的类/方法散落在 Dex 或 SO 文件各处，访问未加载的页会触发硬缺页中断，引发频繁磁盘 IO。

手段：通过字节码插桩或编译器插桩（如 Clang SanitizerCoverage）记录启动期实际执行的方法序列，在打包时将启动热点类/函数集中排列在文件头部，极大提升 Page Cache 命中率。

**3、Baseline Profiles（基线配置文件）**：

在 Android 7.0+ ART 虚拟机中，打包内置启动与核心路径的 `baseline.prof` 文件。App 在应用商店安装或设备空闲时，系统会根据该配置提前将热点方法进行 AOT（Ahead-Of-Time）预编译为机器码，避免冷启动时走低效的解释执行或触发 JIT 编译抢占 CPU。

**4、启动期 GC 抑制**：

原理：启动瞬间大量创建对象极易触发虚拟机 GC，引发 Stop-The-World（STW）卡顿。
手段：通过 Native Hook（如PLT Hook）拦截 ART 虚拟机触发 GC 的阈值判断函数，在启动黄金 3 秒内临时调大堆内存扩容阈值，延迟非必要的并发标记与回收，待首帧渲染完成后恢复默认策略（需严格监控内存水位防止 OOM）。

**5、CPU 提频与大核绑定（Boost & Thread Affinity）**：

启动瞬间调用系统或厂商（如高通、MTK、华为/小米）提供的 Performance SDK 申请 CPU 升频（Boost），同时通过 `sched_setaffinity` 将主线程及关键渲染线程绑定到 CPU 大核（Big Core）上运行。

**6、类预加载（Class Preload）**：

利用多线程提前触发核心业务类的 `Class.forName()`，提前完成 `ClassLinker::DefineClass` 的磁盘解析与字节码校验阶段，分摊主线程首次触达类时的耗时。

## 工具链矩阵

| 维度 | 核心工具 | 典型应用场景 |
| :--- | :--- | :--- |
| **系统全局视角** | **Perfetto / Systrace** | 查看主线程状态分布（`Running` / `Runnable` / `Sleep` / `Block IO`）、锁竞争（Monitor Contention）、渲染管线（Choreographer）及系统调度瓶颈。 |
| **函数级精确定位** | **CPU Profiler / FlameGraph (火焰图)** | 定位具体 Java/Kotlin/Native 函数的自身耗时（Self Time）与总耗时（Wall Time）。 |
| **编译期自动化插桩** | **ASM / ByteX / Transform** | 编译期自动在 `Application`、`Activity` 及各 `Startup` 任务前后织入时间戳打点，生成完整启动函数调用树与耗时排行。 |
| **内存与 IO 诊断** | **StrictMode / IO Monitor** | 线下开发阶段开启 `StrictMode`，强行拦截主线程磁盘读写与网络请求；Hook `libc` 的 `open/read/write` 统计启动期高频 IO 文件。 |

## 长效防劣化治理体系

优化上线只是开始，建立**自动化防劣化机制**才是资深工程师的核心价值：

1. **CI/CD 准入卡口（防患于未然）**：
    在每日构建（Daily Build）或合入主干的流水线中，接入自动化云真机测试平台，对固定基线机型执行多次冷启动测试（排除首装干扰，取中位数）。
    若核心指标（如 TTID）较基线劣化超过阈值（如 > 50ms），自动阻断合入并关联 Git Commit 责任人。
2. **代码静态扫描与架构守护（Lint / ArchUnit）**：
    在 MR（Merge Request）阶段定制自定义 Lint 规则：禁止业务模块在 `Application` 中直接添加代码、禁止直接调用 `new Thread()`、禁止新增独立的 `ContentProvider`、禁止直接调用原生的 `getSharedPreferences()`。
3. **线上分维度监控与自动化归因**：
    搭建多维监控大盘（按机型档位、OS 版本、渠道、冷/温启动拆分），设置 P90 耗时告警阈值。  
    结合线上低开销采样（如基于 Linux 信号的无侵入式堆栈抓取），当线上启动耗时超标时自动上报慢函数堆栈，精准定位劣化模块并推动业务方认领修复。

---

## 五、 高频面试题与高分回答模板

### Q1：为什么把所有初始化任务都丢到子线程，启动反而变慢了？

- **核心考察**：操作系统调度、锁竞争与 IO 瓶颈。
- **回答模板**：
  1. **CPU 线程调度开销**：低端机通常只有 4~8 个物理核心，启动瞬间开启几十个线程会导致剧烈的**上下文切换（Context Switch）**，大量线程处于 `Runnable` 状态抢占主线程的 CPU 时间片。
  2. **锁竞争加剧**：多线程并发初始化极易在 `ClassLoader` 锁、单例对象锁、数据库锁上发生碰撞，导致主线程陷入 `Blocked / Sleep` 状态等待。
  3. **磁盘 IOPS 打满**：多线程同时读写配置或数据库文件，引发严重 IO 拥塞。
  4. **解决方案**：通过全局线程池收口并发度（通常核心线程数控制在 CPU 核数左右），区分 CPU 密集型与 IO 密集型队列，并利用 DAG 按优先级分批调度。

### Q2：在使用 Android StartUp 或自研 DAG 框架时，如果存在循环依赖怎么办？主线程任务阻塞了后续异步任务怎么解决？

- **核心考察**：对框架底层细节的实战掌握程度。
- **回答模板**：
  1. **循环依赖检测**：在拓扑排序（Kahn 算法）执行完毕后，对比**已排序输出的任务总数**与**初始传入的任务总数**。如果输出数量小于总数，说明图中存在入度始终无法降为 0 的环，此时在 Debug 环境直接抛出异常并打印剩余未排序任务列表，快速暴露循环依赖。
  2. **解决主线程阻塞异步分发**：在拓扑排序生成执行序列时，不要直接按出队顺序混合存储，而是将任务拆分为 `threads`（子线程任务列表）和 `main`（主线程任务列表），**先遍历 `threads` 列表将所有异步任务丢进线程池并发跑起来，最后再按序执行 `main` 列表中的主线程任务**。

### Q3：讲讲 Baseline Profiles（基线配置文件）的原理，它和早期的 Dex 重排有什么区别？

- **核心考察**：ART 虚拟机编译机制（JIT/AOT）与 OS 内存映射。
- **回答模板**：
  1. **Dex 重排解决的是 IO 缺页问题**：OS 通过 `mmap` 按 4KB 页加载代码，重排把启动期用到的类集中放在 Dex 头部，让一次磁盘 IO 读入的页 100% 有效，大幅减少硬缺页中断（Major Page Fault）。
  2. **Baseline Profiles 解决的是代码执行效率问题**：Android 7.0 引入混合编译后，新安装的应用默认走解释执行，运行多次后才由后台 `dex2oat` 进行 AOT 编译。`Baseline Profiles` 允许开发者将启动热点路径随 APK 一起分发，**在应用安装阶段就强制 ART 提前将这部分热点代码 AOT 编译为原生机器码**，既省去了冷启动时的解释执行开销，又避免了运行时触发 JIT 编译抢占 CPU。两者结合使用效果最佳。

---
*参考*  

- <https://blog.csdn.net/IT_Android/article/details/142357904?spm=1001.2014.3001.5502>  
- <https://juejin.cn/post/6844903710020091917>  
- <https://juejin.cn/post/6844903705028853767>
[抖音BoostMultiDex优化实践：Android低版本上APP首次启动时间减少80%（一）](https://mp.weixin.qq.com/s?__biz=MzI1MzYzMjE0MQ==&mid=2247485522&idx=1&sn=cddfb1c64642b53ee51ca00ce3c696ca&chksm=e9d0c3b0dea74aa60f7c4266b3ff6264702b1042170f7697f1de67f26654e78abb515478a838&token=1566092111&lang=zh_CN#rd)  
[抖音BoostMultiDex优化实践：Android低版本上APP首次启动时间减少80%（二）](https://mp.weixin.qq.com/s?__biz=MzI1MzYzMjE0MQ==&mid=2247485530&idx=1&sn=c6f92a614829215d13aec273cbd1022a&chksm=e9d0c3b8dea74aaed9a458e9711d989c780a87d635e377583cc377cd3553d0a8ccbe4aeaa857&token=1566092111&lang=zh_CN#rd)  
