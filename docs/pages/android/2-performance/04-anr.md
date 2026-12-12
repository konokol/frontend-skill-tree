# ANR

## ANR 的底层原理

### 核心触发模型：“埋雷与拆弹”

Android 系统中绝大多数 ANR 的本质是一套基于跨进程异步通信（Binder / SocketPair）与延时消息的超时监控机制：

* 埋雷：`system_server` 在派发任务前，通过 `Handler` 发送一个延迟消息（Delay Message）。
* 拆弹：App 端主线程执行完毕后，通过 IPC 反向通知 `system_server` 移除该消息。一旦到期未移除，即触发 `ProcessErrorStateRecord.appNotResponding()`（Android 12+ 从 `AppErrors` 拆分重构）。

### 触发链路及源码细节

| 触发源 | 超时阈值 | 核心源码类与埋点机制 | 关键细节与高版本演进 |
| :--- | :--- | :--- | :--- |
| Input 事件 | 5s | `InputDispatcher` 维护 `outboundQueue` 与 `waitQueue`；通过 `AnrTracker`（基于 `std::multimap` 的优先队列）计算最近超时时间作为 `Looper::pollOnce()` 参数。 | 1. 消费超时：事件进入 `waitQueue` 后 5s 未收到 App 端 `finishInputEvent()`。</br>2. 无焦点窗口（No Focused Window）：事件派发时无焦点窗口，暂存 `mInboundQueue` 等待 5s 仍无焦点则触发（5s 内多次点击仅触发一次）。</br>3. 前序阻塞陷阱：即便某次点击 1ms 响应，若紧随其后主线程执行耗时任务，用户再次点击进入 `waitQueue` 无法消费，5s 后依然引爆 Input ANR。 |
| Service | 前台 20s</br>后台 200s | `ActiveServices.realStartServiceLocked()` 中通过 `scheduleServiceTimeoutLocked()` 发送 `SERVICE_TIMEOUT_MSG`；执行完调用 `serviceDoneExecuting()` 移除。 | Android 8.0+ 契约坑点：调用 `startForegroundService()` 会单独埋下 `SERVICE_FOREGROUND_TIMEOUT_MSG`（10s/部分厂商5s），未按时调用 `startForeground()` 直接报 ANR，与 `onCreate` 是否执行完无关。 |
| Broadcast | 前台 10s</br>后台 60s | `BroadcastQueue` 派发前埋点，接收器执行完调用 `finishReceiver()` 拆弹。 | Android 14+ 演进：引入 Modern BroadcastQueue，将广播队列从全局串行重构为按进程维度独立队列，彻底解决外部慢应用阻塞本应用接收广播的顽疾。 |
| Provider | 10s | `ContentProviderHelper` 在 `publishContentProviders` 阶段埋点，超时未发布完成即触发。 | 跨进程 `query/call` 时需调用端主动开启 `setDetectNotResponding` 才会检测超时。 |

### 盲区补充：Activity 生命周期的超时机制

Activity 生命周期有超时机制，但设计目标是“防止单页面卡死阻塞整机页面调度”，因此触发的是强行推进状态机，而非直接调用 `appNotResponding()`：

* `onPause` 超时（500ms）：`ActivityTaskSupervisor` 埋下 `PAUSE_TIMEOUT_MSG`，超时直接强行启动下一个页面。
* `onStop` / `onDestroy` 超时（10s）：埋下 `STOP_TIMEOUT_MSG` / `DESTROY_TIMEOUT_MSG`，超时直接强行标记状态并回收资源。
* 如何演变为 ANR：虽然生命周期超时本身不弹框，但耗时代码依然死死占着主线程。只要期间用户点击屏幕或窗口未及时就绪，就会在 5s 后直接引爆 Input ANR。

### 系统现场收集与“堆栈漂移”真相

当走进 `appNotResponding()` 后：

1. 调用 `ProcessCpuTracker.update()` 统计整机 CPU 与 I/O 负载，输出 `am_anr` 日志。
2. 构建抓取队列（`firstPids` 包含当前进程、`system_server`、Persistent 进程、Top 进程；`lastPids` 包含近期活跃进程）。
3. 调用 `dumpStackTraces()` 串行向各进程发送 `SIGNAL_QUIT`（Signal 3）。目标进程 ART 虚拟机的 `Signal Catcher` 线程收到信号后执行 `SuspendAll`，导出堆栈写入 `/data/anr/`。

* 堆栈漂移根因：由于 `AMS` 抢锁、统计 CPU 以及排在前面的进程（如 `system_server`）先 Dump 堆栈，轮到目标 App 收到 `SIGQUIT` 时往往已滞后 1~2 秒。此时耗时任务可能已执行完毕，导致抓到的主线程停在 `nativePollOnce()`。

## OS 调度与跨进程资源瓶颈

当主线程代码本身无明显耗时，却依然发生 ANR 时，根因往往在内核、ART 与 IPC 层：

### Linux 内核线程调度与状态

* CPU 调度剥夺与饱和度：
    * 在 CFS（完全公平调度器）下，主线程即便处于 `Runnable` 状态，也可能因进程处于后台分组（`bg_non_interactive` cgroup）、低优先级（`nice` 值）或线程数失控导致被动上下文切换（`nr_involuntary_switches`）激增，长期抢不到时间片。
    * 系统平均负载（Load Average）建议控制在 `0.7 × CPU核数` 以内。
* 不可中断休眠（`D` 状态 / Uninterruptible Sleep）：
    * 线程在内核态等待硬件或关键资源时进入 `D` 状态。
    * 常见诱因：磁盘 I/O 队列拥堵（`se.statistics.iowait_sum` 飙升）；低内存触发 Direct Reclaim（直接内存回收）引发的频繁 Page Fault（缺页中断，区分需磁盘拷贝的 `majorFaults` 与无需磁盘拷贝的 `minorFaults`）与 File Cache 抖动（Thrashing），导致主线程在内核态挂起数秒。

### ART 虚拟机与底层锁机制

* Native 线程状态映射：理解 Java 6 种线程状态与 ART 27 种 Native 线程状态（如 `Suspended`、`Sleeping`、`WaitingForLockGc`）的对应关系（参考 `thread_state.h`）。
* 锁膨胀与优先级反转：
    * Java `synchronized` 竞争膨胀后依赖 Linux `futex` 系统调用（`futex_wait` / `futex_wake`）引发内核态切换开销。
    * 优先级反转：高优先级主线程空等低优先级后台线程持有的热锁（如 `AssetManager`、`QueuedWork`）。
* 同步 GC 停顿：子线程高频分配大对象引发同步 `ForAlloc` GC 导致主线程挂起。

### Binder IPC 三大隐蔽瓶颈

* Binder 线程池耗尽：每个进程默认仅 15 个常规 Binder 线程。若子线程并发发起大量跨进程请求将其占满，`system_server` 回调 App 生命周期时将在内核态排队直至超时。
* Binder 缓冲区耗尽：Binder `mmap` 内存上限为 `1MB - 8KB`，其中 `oneway` 异步调用仅能使用一半（约 500KB）。高频大数据异步调用写满缓冲区后会引发阻塞。
* 系统全局锁连带阻塞：主线程同步调用系统 API（如 `getPackageInfo`、`WindowManager.addView`）时，若 `system_server` 侧 `AMS` / `WMS` 内部大锁正被竞争，主线程将在 `IPCThreadState::transact` 处被迫陪跑挂起。

## 线上监控与现场还原

### 主流监控方案演进与工程避坑

* 淘汰/受限方案的局限：
    * `FileObserver` 监听 `/data/anr/`：Android 7.0+ 后因 SELinux 权限收紧失效。
    * `Looper.setMessageLogging`（`Printer`）：频繁字符串拼接导致滑动平均帧率下降（可降低 5 帧以上）。
    * 纯 Java 层 `ANRWatchDog`：无法区分系统级 ANR 与普通卡顿，且调用 `Thread.getStackTrace()` 会触发虚拟机暂停目标线程，进一步加剧卡顿。
* Native 拦截 `SIGQUIT`（主流方案）：
    * 注册信号处理函数拦截 Signal 3，抢在系统 `Signal Catcher` 之前瞬间采集本进程现场。
    * 工程避坑：处理函数必须满足异步信号安全（Async-Signal-Safe），严禁在信号处理线程中直接调用 `malloc`、加锁或复杂 JNI（极易在低内存时引发二次 Crash），应通过唤醒独立的监控线程来执行 Dump；采集完毕后需恢复默认信号处理并重新向自身发送 `SIGQUIT`，保证系统原生日志正常生成。
* 无损 Dump 黑科技（`fork` 子进程方案）：
    * 通过 `dlsym` 调用 `libart.so` 的 `ThreadList::ForEach` 与 `Thread::DumpState` 模拟系统打印 ANR 日志的流程。
    * 利用 `fork()` 子进程执行 Dump，实现完全不阻塞主进程且隔离崩溃风险。
    * 细节修正：`fork` 后子进程读取 `/proc/self` 会拿到子进程自身信息（如 `state=?`、`utm=0`），需将其修正为读取 `/proc/[父进程pid]`。
* 无侵入栈回溯（Profilo 思路）：
    * 利用 `SIGPROF` 信号在 Native 层直接遍历当前线程的 `ManagedStack` 单链表（`ShadowFrame` / `QuickFrame` 栈指针）还原可读调用栈（unwind），实现线程一边运行一边极低开销采样。
* 系统级退出归因兜底（Android 11+）：
    * 利用 `ActivityManager.getHistoricalProcessExitReasons()` 获取 `REASON_ANR` 记录，提取系统原生保存的完整 Trace 输入流与进程状态，兜底极端整机卡死场景。

### “案发现场”多维增强采集

* 消息队列历史栈（History Messages）：设计环形缓冲区记录主线程最近 50~100 条消息的执行分布（区分 Wall Time 与 CPU Time，合并短消息，突出长耗时消息与 `IdleHandler` 耗时），彻底解决 `nativePollOnce` 假现场问题。
* 锁持有者追踪（Lock Owner Tracking）：主线程处于 `Blocked` 状态时，解析 `waiting to lock <0x...>` 与 `held by tid=xx`，直接提取持锁子线程完整堆栈。
* 内核与硬件水位快照：采集 `/proc/[pid]/stat`（`utime`/`stime`、缺页次数）、`/proc/[pid]/sched`（主/被动上下文切换与 `iowait`）、系统负载（`/proc/loadavg`）、可用内存/Swap 水位、FD 数量及线程总数。

## 方法论

### 多源日志交叉印证

将 `traces.txt`、`EventLog`（`am_anr`）、`SystemLog` 按时间戳对齐：

* 解读 `am_anr` 的 CPU 指标定性：
    * `user` 占比极高 -> 自身或同进程代码死循环、密集计算。
    * `iowait` 占比极高 -> 磁盘 I/O 阻塞或内存紧缺引发的频繁 Page Fault 抖动。
    * `kernel` / `kswapd` 活跃 -> 系统级内存回收高压或驱动异常。
* 看主线程状态辨析：
    * `Runnable`：关注其 CPU Time（`utm + stm`）是否远小于 Wall Time（若是，则为调度剥夺）。
    * `Blocked`：顺着锁地址（`waiting to lock <0x...>`）全局搜索 `locked <0x...>` 找到持锁罪魁祸首。
    * `Native`：重点检查是否在执行 JNI 耗时操作、同步 Binder 调用（`IPCThreadState::talkWithDriver`）或内核态休眠（`state=D`）。

### 典型“假现场”破局思路（主线程停在 `nativePollOnce`）

1. Dump 滞后：结合自研监控的 History Messages，查看 ANR 触发前 5 秒内刚执行完毕的超级长消息。
2. Input 无焦点窗口：检查 `SystemLog` 中是否有 `No focused window` 关键字，排查透明悬浮窗拦截、Activity 切换动画卡死或窗口泄漏。
3. 整机资源枯竭：检查 `am_anr` 时的内存水位与整机 CPU 负载，确认是否因 LMKD 触发或后台进程抢占导致主线程长期饥饿。

### 线下深度分析工具选型与组合

* Perfetto / Systrace：系统级 Trace 分析利器。结合编译期自动插桩（`Trace.beginSection`），分析主线程调度状态色块（`Running` / `Runnable` / `Uninterruptible Sleep`）、线程唤醒链路（`sched_waking`）、Binder 调用拓扑及渲染管线（`Choreographer`）耗时。
* Simpleperf：利用 PMU 硬件事件采集 C++/Java 混合 CPU 火焰图（Flame Chart），精准定位密集计算型卡顿。
* Nanoscope / 定制 ROM：在 `ArtMethod` 出入口埋点先写内存，实现零误差、低损耗的 `Instrument` 级启动耗时自动化 Diff。

## 架构治理与长效防劣化体系

### 架构级防劣化规范

* 主线程 I/O 彻底隔离：线上线下开启 `StrictMode` 监控；全面淘汰原生 `SharedPreferences`（根除 `Activity.onStop` / `Service` 生命周期触发 `QueuedWork.waitToFinish()` 引发的经典 ANR），统一迁移至 MMKV 或 Jetpack DataStore。
* 线程收敛与任务编排：通过字节码插桩或 `GOT Hook`（`nativeCreate`）监控并收敛野线程，按 CPU 核数与大小核架构合理配置线程池；基于有向无环图（DAG）编排启动与复杂页面初始化任务，杜绝低优先级线程反向阻塞主线程。
* 跨进程调用治理：严禁主线程执行非必要的同步 Binder 调用；对高频查询的系统状态做内存缓存与变更监听机制。
* 极端状态自适应降级：当监控探针感知到设备处于低内存、高负载或主线程严重卡顿时，自动触发业务降级熔断（暂停非核心动画、延迟后台同步与日志上报）。

### 度量体系与研发效能闭环

* 科学指标定义：核心聚焦前台 UV ANR 率（评估影响面：`发生 ANR UV / 开启采集 UV`）与 PV ANR 率（评估严重程度），剥离后台静默异常避免稀释重点。
* 卡顿树与智能聚类：借鉴“卡顿树（火焰图聚合思想）”抛弃具体耗时差异，按相同堆栈出现比例聚合海量日志；剔除内存地址与系统框架栈帧、提取业务特征帧 + 消息历史特征进行相似度聚类，自动关联 Git 提交记录指派责任人。
* CI/CD 研发卡口：代码合入前通过自定义 Lint 与字节码插桩（ASM）拦截主线程危险 API（`File` 读写、`Thread.sleep`、同步网络/Binder）；发版前结合自动化遍历压测（Monkey / 专项遍历工具）实现 0 容忍拦截。

---

*参考*  

https://mp.weixin.qq.com/s/3dubi2GVW_rVFZZztCpsKg
https://juejin.cn/post/7171684761327370277#heading-28
https://blog.csdn.net/it_android/article/details/143127812
