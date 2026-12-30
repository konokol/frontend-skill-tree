# ANR

## ANR 的底层原理

### 核心触发模型：“埋雷与拆弹”

Android 系统中绝大多数 ANR 的本质是一套基于跨进程异步通信（Binder / SocketPair）与延时消息的超时监控机制：

- Service / Broadcast / Provider：由 SystemServer 进程中的 AMS（ActivityManagerService） 负责。AMS 在通知 App 进程执行对应生命周期前，通过自身的 Handler 发送一个延迟消息（如 SERVICE_TIMEOUT_MSG），即“埋雷”；App 进程执行完毕后通过 Binder 回调通知 AMS 移除该延迟消息，即“拆雷”。若超时未移除，AMS 判定发生 ANR。
- Input 事件：由 SystemServer 中的 InputDispatcher 线程负责。事件通过 InputChannel（SocketPair）派发给 App 主线程，App 消费完后通知 InputDispatcher；若超过 5s 未收到消费回执（且此时有新的输入事件到来或处于等待状态），InputDispatcher 主动向 AMS 报告 ANR。

### 触发链路及源码细节

| 触发源 | 超时阈值 | 核心源码类与埋点机制 | 关键细节与高版本演进 |
| :--- | :--- | :--- | :--- |
| Input 事件 | 5s | `InputDispatcher` 维护 `outboundQueue` 与 `waitQueue`；通过 `AnrTracker`（基于 `std::multimap` 的优先队列）计算最近超时时间作为 `Looper::pollOnce()` 参数。 | 1. 消费超时：事件进入 `waitQueue` 后 5s 未收到 App 端 `finishInputEvent()`。</br>2. 无焦点窗口（No Focused Window）：事件派发时无焦点窗口，暂存 `mInboundQueue` 等待 5s 仍无焦点则触发（5s 内多次点击仅触发一次）。</br>3. 前序阻塞陷阱：即便某次点击 1ms 响应，若紧随其后主线程执行耗时任务，用户再次点击进入 `waitQueue` 无法消费，5s 后依然引爆 Input ANR。 |
| Service | 前台 20s</br>后台 200s | `ActiveServices.realStartServiceLocked()` 中通过 `scheduleServiceTimeoutLocked()` 发送 `SERVICE_TIMEOUT_MSG`；执行完调用 `serviceDoneExecuting()` 移除。 | Android 8.0+ 契约坑点：调用 `startForegroundService()` 会单独埋下 `SERVICE_FOREGROUND_TIMEOUT_MSG`（10s/部分厂商5s），未按时调用 `startForeground()` 直接报 ANR，与 `onCreate` 是否执行完无关。 |
| BroadcastReceiver | 前台 10s</br>后台 60s | `BroadcastQueue` 派发前埋点，接收器执行完调用 `finishReceiver()` 拆弹。 | Android 14+ 演进：引入 Modern BroadcastQueue，将广播队列从全局串行重构为按进程维度独立队列，彻底解决外部慢应用阻塞本应用接收广播的顽疾。 |
| Provider | 10s | `ContentProviderHelper` 在 `publishContentProviders` 阶段埋点，超时未发布完成即触发。 | 跨进程 `query/call` 时需调用端主动开启 `setDetectNotResponding` 才会检测超时。 |

Activity 生命周期的超时机制：Activity 生命周期有超时机制，但设计目标是“防止单页面卡死阻塞整机页面调度”，因此触发的是强行推进状态机，而非直接调用 `appNotResponding()`：

- `onPause` 超时（500ms）：`ActivityTaskSupervisor` 埋下 `PAUSE_TIMEOUT_MSG`，超时直接强行启动下一个页面。
- `onStop` / `onDestroy` 超时（10s）：埋下 `STOP_TIMEOUT_MSG` / `DESTROY_TIMEOUT_MSG`，超时直接强行标记状态并回收资源。

如何演变为 ANR：虽然生命周期超时本身不弹框，但耗时代码依然占着主线程。只要期间用户点击屏幕或窗口未及时就绪，就会在 5s 后直接引爆 Input ANR。

### 堆栈收集流程

当 AMS 判定发生 ANR 并进入 ProcessRecord.appNotResponding() 后，底层收集现场的完整链路分为以下四步：

1. 整机负载快照：调用 ProcessCpuTracker.update() 统计当前整机的 CPU 占用与 I/O 负载，并输出关键的 am_anr Event 日志。
2. 构建进程抓取队列：调用 ActivityManagerService.dumpStackTraces()，按优先级构建待抓取的进程队列：
      - firstPids（高优先级队列）：包含触发 ANR 的当前进程、system_server、Persistent 常驻进程以及前台 Top 进程。
      - lastPids（低优先级队列）：包含近期活跃的后台进程。
3. 串行发送 SIGQUIT 信号：系统按队列顺序，串行向目标进程发送 SIGQUIT（Signal 3）信号。
4. ART 虚拟机导出堆栈：
      - 目标进程在启动 ART 虚拟机时，会创建一个专门的守护线程 Signal Catcher（常规线程均屏蔽了 SIGQUIT 掩码，唯独该线程专门负责接收此信号）。
      - Signal Catcher 收到信号后，立即执行 SuspendAll 挂起虚拟机内所有线程，遍历打印每个线程的 Java 堆栈、Native 堆栈及锁持有状态（waiting to lock / held by），最终通过文件描述符写入 /data/anr/ 目录（Android 8.0+ 交由 tombstoned 守护进程统一写入以收敛权限）。
5. DropBox 归档（`AMS.addErrorToDropBox`）：
      - 堆栈写入完成后，AMS 在后台线程将基础摘要信息（进程名、PID、ANR 原因、`Load`、PSI 内存压力、`CPU usage`）与 `/data/anr/anr_xxx` 的完整堆栈文本拼接，提交给 `SystemServer` 中的 `DropBoxManagerService`。后者为其打上 `data_app_anr` 标签，以 GZIP 压缩格式（`flags=0x6`，即 `IS_TEXT | IS_GZIPPED`）持久化存储在受保护目录 `/data/system/dropbox/` 中。  
      - 线下可通过 `adb shell dumpsys dropbox data_app_anr --print` 导出完整堆栈。其底层通过 Binder 调用 `DropBoxManagerService.dump()`，利用 ADB Shell（`uid=2000`）自带的 `android.permission.DUMP` 特权，由 `SystemServer` 进程（`uid=1000`）在服务端自动解压 `.txt.gz` 文件并通过 FileDescriptor 管道回传纯文本。  
        *(注：线上普通 App 因无 `DUMP` / `READ_LOGS` 系统签名权限，调用 `DropBoxManager` 会被拦截，因此线上必须依赖 `SIGQUIT` 拦截与 Android 11+ `ApplicationExitInfo`)*。

堆栈漂移：

由于前期经历了 AMS 抢锁、整机 CPU 统计耗时，以及队列中排在前面的进程（如 system_server）串行 Dump 堆栈耗时，真正轮到目标 App 收到 SIGQUIT 并挂起线程时，往往已经滞后了 1~2 秒。此时导致卡死的耗时任务可能刚好执行完毕，主线程进入空闲等待下一条消息，从而导致抓到的主线程堆栈停留在 MessageQueue.next() -> nativePollOnce()。

## 线上监控与现场还原

### 监控指标

- ANR 率：按前台 ANR（直接影响用户体感与留存）与后台 ANR 拆分。
- Input 响应延迟分布：输入事件从分发到消费的 P90 / P95 / P99 耗时（提前预警濒临 ANR 的长耗时消息）。
- 系统级历史退出归因（Android 11+）：利用 `ActivityManager.getHistoricalProcessExitReasons()` 获取 `REASON_ANR` 记录，提取系统原生保存的完整 Trace 输入流与进程状态，兜底极端整机卡死场景。

### 主流监控方案

**淘汰/受限的方案**：

- `FileObserver` 监听 `/data/anr/`：Android 7.0+ 后因 SELinux 权限收紧失效。
- `Looper.setMessageLogging(Printer)`：频繁字符串拼接导致滑动平均帧率下降（可降低 5 帧以上）。
- `ANRWatchDog`：
    - 原理：向主线程抛一个消息，超过阈值认为发生卡顿。
    - 问题：无法区分系统级 ANR 与普通卡顿，无法检测高频短消息积压型 ANR，且调用 `Thread.getStackTrace()` 会触发虚拟机暂停目标线程，进一步加剧卡顿。
- fork 子进程执行 dump：
    - 原理：通过 `dlsym` 调用 `libart.so` 的 `ThreadList::ForEach` 与 `Thread::DumpState` 模拟系统打印 ANR 日志的流程。`fork` 后子进程读取 `/proc/self` 会拿到子进程自身信息（如 `state=?`、`utm=0`），需将其修正为读取 `/proc/[父进程pid]`。
    - 问题：1、ART 内部 C++ 结构体偏移频繁变动：Android 11 到 15 每个大版本都会修改 art::Runtime、art::ThreadList 和 art::Thread 的内存布局，硬编码内存偏移极易导致子进程直接 SIGSEGV 崩溃；2、SELinux 与 seccomp 限制：部分高版本厂商 ROM 收紧了普通 App 进程调用 fork() 后的系统调用白名单（seccomp 过滤器），直接拦截非标准子进程操作。

**主流方案**（腾讯 Matrix / 字节 Raphael）：

<details>
<summary>Native 拦截 `SIGQUIT` 信号与定向转发</summary>

```cpp
// 1. 初始化：分配备用栈 + 解除屏蔽 + 注册 sigaction
void initSigQuitMonitor() {
    // 分配 16KB 备用信号栈（防主线程栈溢出时触发 SIGSEGV）
    stack_t ss;
    ss.ss_sp = malloc(SIGSTKSZ);
    ss.ss_size = SIGSTKSZ;
    ss.ss_flags = 0;
    sigaltstack(&ss, nullptr);

    // 解除当前线程对 SIGQUIT 的屏蔽
    sigset_t sigSet;
    sigemptyset(&sigSet);
    sigaddset(&sigSet, SIGQUIT);
    pthread_sigmask(SIG_UNBLOCK, &sigSet, nullptr);

    // 注册异步信号处理函数
    struct sigaction sa;
    memset(&sa, 0, sizeof(sa));
    sa.sa_sigaction = mySignalHandler;
    sa.sa_flags = SA_ONSTACK | SA_SIGINFO | SA_RESTART;
    sigaction(SIGQUIT, &sa, nullptr);
}

// 2. 信号回调：严格遵守 Async-Signal-Safe（异步信号安全）
void mySignalHandler(int sig, siginfo_t* info, void* uc) {
    // 过滤自发信号：若发送者 PID 是本进程自己（如调试调用 Process.sendSignal），直接放行
    if (info != nullptr && info->si_pid == getpid()) {
        forwardToSignalCatcher();
        return;
    }

    // 严禁在此处调用 malloc、加锁或复杂 JNI（极易在低内存时触发死锁或二次 Crash）
    // 仅通过无锁 pipe 写入 1 字节唤醒早已创建好的后台独立监控线程
    char notify = 1;
    write(g_pipeWriteFd, &notify, 1);

    // 动态挂载 PLT Hook，准备截取紧接着的原生 Trace 写入
    installTraceWriteHook();

    // 精准定向转发给原 Signal Catcher 线程
    forwardToSignalCatcher();
}
```

</details>

1、ANR 的捕获：**Native 拦截 `SIGQUIT`（腾讯 Matrix 的方案）**  

ANR 发生后 `SystemServer` 最终都会在 `ProcessRecord.appNotResponding()` ➔ `AMS.dumpStackTraces()` ➔ `debuggerd_trigger_dump()` 中通过 `sigqueue()` 向目标进程发送 `SIGQUIT`（Signal 3）。  

Linux两种监听信号的方法：

- sigwait 同步监听，比如 SignalCatcher 线程使用的
- sigaction 注册 signal handler 异步监听

Linux 内核处理 signal 信号时，异步 sigaction 的优先级高于同步 sigwait，只有当 所有线程都屏蔽了 sigaction 信号时，才会由 sigwait 处理。 ART 虚拟机中，所有的线程都通过`sigprocmask(SIG_BLOCK, &signals, nullptr)` 把 SIGQUIT 加入信号屏蔽掩码，因此只能由 Signal Catcher 处理 sigwait。

当多个线程同时对同一信号调用 sigwait 时，内核唤醒哪一个是不确定的。因此，监控初始化时必须先调用 pthread_sigmask(SIG_UNBLOCK, &sigSet, nullptr) 解除当前线程的信号屏蔽，再通过 sigaction 注册自定义异步信号处理函数 mySignalHandler，从而抢在系统 Signal Catcher 之前收到信号。

注册 sigaction 时必须配置 SA_ONSTACK 标志，并通过 sigaltstack() 提前在堆上分配 16KB 独立内存作为备用信号栈——防止主线程因 StackOverflowError 栈溢出引发 ANR 时，信号处理函数连压栈空间都没有而直接触发 SIGSEGV 二次崩溃。

*注意：自定义的处理函数中，禁止 malloc、加锁或复杂 JNI（信号可能打断正在持有堆分配锁的线程导致死锁）* 回调内只做两件事：先校验 info->si_pid != getpid() 排除 App 内部调试自发的信号，随后通过无锁 write() 写管道唤醒早已创建好的后台独立监控线程。

截获信号后，原 Signal Catcher 就收不到信号了；若不转发，AMS 会一直死等直到 20 秒超时（remainingTime 耗尽）才被迫弹框，且系统无法生成原生日志。因此必须遍历 /proc/self/task/[tid]/comm 找到线程名为 "Signal Catcher" 的内核 tid，调用 tgkill(getpid(), tid, SIGQUIT) 定向投递给该线程（严禁使用进程级的 kill，否则信号会再次进入我们的处理器形成死循环）。

2、获取堆栈：**动态按需 PLT Hook 截取系统原生 Trace**

Signal Catcher线程通过 socket 的 write 方法来写 Trace，采用 PLT Hook 方案，获取到完整的 trace 信息。

为了减少开销，App 正常运行时完全不 Hook 任何系统函数（零性能损耗）。仅在拦截到 SIGQUIT 调用 tgkill 转发前，才通过 bhook / xhook 动态修改目标动态库的 GOT/PLT 表；只截取 Signal Catcher 线程紧随其后的第一次 write 缓冲区，过滤掉其他业务线程的 IO 干扰；一旦拷贝完堆栈，立即执行 unhook 卸载。

适配：

- Android 8.0+（API >= 27）：Signal Catcher 先调用 connect() 连接本地 Unix Domain Socket /dev/socket/tombstoned_java_trace，紧接着在同一线程调用 write() 写入文本。
- Android 8.0 以下（API < 27）：先调用 open("/data/anr/traces.txt")，紧接着调用 write()。
- .so 符号表适配：Android 11 ~ 15+（API 30+）与 API 24/25 在 libc.so，Android 10（API 29）在 libbase.so，Android 8/9 低版本在 libart.so。

3、解决误报和漏报

防误报：**20 秒窗口轮询 NOT_RESPONDING 状态**

后台监控线程被唤醒后，在 20 秒（系统 Dump 最大超时时间）内每隔 500ms 轮询一次 ActivityManager.getProcessesInErrorState()。只有确认返回列表中包含当前进程（proc.pid == myPid()）且 proc.condition == ProcessErrorStateInfo.NOT_RESPONDING，才判定为本进程真实发生的 ANR。

防漏报：**反射检测主线程消息队头阻塞时长**

国产有些厂商修改了 ANR 弹窗的机制，前台 ANR 也直接杀进程，不设置 NOT_RESPONDING 的状态。

在收到 SIGQUIT 唤醒监控线程后，立刻反射读取主线程 MessageQueue 的队头消息 mMessages 及其执行时间戳 when，计算阻塞时长 blockMs = SystemClock.uptimeMillis() - when，若超过阈值（如前台 > 2s、后台 > 10s），无需等待状态标记直接判定为真 ANR，立即同步落盘并紧急上报。

*注意反射版本：*（Android 9+ 需提前在初始化时通过 Native 层修改 art::ArtField 访问标志或 VMRuntime 豁免 Hidden API 限制）

4、收集主线程消息切片

由于堆栈漂移问题，原生 Trace 中主线程经常已经跑完耗时任务，停在 MessageQueue.next -> nativePollOnce() 空闲态。

- API 28+ 反射调用 Looper.Observer
- 编译期字节码插桩：在 Handler.dispatchMessage(Message) 和 IdleHandler.queueIdle() 出入口记录 long 类型时间戳，同步记录每条消息的 Wall Time（SystemClock.uptimeMillis() 差值，物理挂钟耗时）和 CPU Time（SystemClock.currentThreadTimeMillis() 差值，线程实际占用 CPU 耗时）。若 Wall Time 极长而 CPU Time 极短，可直接定界为等锁、Sync Binder IPC、磁盘 I/O 或 CPU 调度剥夺。
- 设计环形缓冲区记录主线程执行轨迹：在内存中开辟固定长度（如 100 个槽位）的环形数组，保留最近 10 秒 的主线程执行轨迹。单条 >= 300ms 的慢消息单独占一个槽位（记录 Handler、Callback、what 及耗时）；连续多条 < 300ms 短消息自动合并为一个统计槽位（记录条数、累计耗时及期间最慢 Top 1 消息），防止海量短消息冲刷现场，同时能揪出“数百条短消息连环积压”的集群 ANR。
- 收集内核与资源快照：触发上报时同步读取 `/proc/[pid]/stat`（utime/stime、硬缺页次数 majorFaults）、`/proc/[pid]/sched`（主/被动上下文切换与 iowait）、`/proc/loadavg`、可用内存/Swap 水位及线程/FD 数量；若主线程处于 Blocked，自动解析并置顶展示持锁子线程（held by tid=xx）的完整堆栈。

5、Android 11+ ApplicationExitInfo 兜底

Android 11 引入了 `ActivityManager.getHistoricalProcessExitReasons()`，可以在下次冷启动后的后台子线程扫描，按本地持久化时间戳去重，过滤 reason == ApplicationExitInfo.REASON_ANR，通过 info.importance == IMPORTANCE_FOREGROUND 区分前后台，按 processName 隔离多进程，并直接提取系统持久化保存的 info.traceInputStream 压缩补报，实现 100% 零漏报闭环。

### 排查工具

- Perfetto / Systrace：系统级 Trace 分析利器。结合编译期自动插桩（`Trace.beginSection`），分析主线程调度状态色块（`Running` / `Runnable` / `Uninterruptible Sleep`）、线程唤醒链路（`sched_waking`）、Binder 调用拓扑及渲染管线（`Choreographer`）耗时。
- Simpleperf：利用 PMU 硬件事件采集 C++/Java 混合 CPU 火焰图（Flame Chart），精准定位密集计算型卡顿。
- Nanoscope / 定制 ROM：在 `ArtMethod` 出入口埋点先写内存，实现零误差、低损耗的 `Instrument` 级启动耗时自动化 Diff。

## ANR 排查思路

面对一份 ANR 现场，不能只孤立地看主线程调用栈，必须将 `traces.txt`、`EventLog`（`am_anr`）与 `SystemLog` 按时间戳对齐，遵循“先定性整机环境 -> 再看主线程状态 -> 最后破局假现场”的三步排查法：

### 看整机负载环境

首先查看 `EventLog` 中的 `am_anr` 记录及 `traces.txt` 头部的 CPU 统计，判断是**代码问题**还是**整机资源枯竭**：

- `user` 占比极高：自身或同进程代码存在死循环、密集计算或高频遍历。
- `iowait` 占比极高：磁盘 I/O 严重阻塞，或低内存引发频繁 Page Fault（缺页中断）抖动。
- `kernel` / `kswapd` 活跃：系统级内存回收高压（Direct Reclaim）或底层驱动异常。

### 看主线程状态与调用栈

- `Runnable` 状态：关注其实际 CPU 执行时间（`utm + stm`）是否远小于真实流逝时间（Wall Time）。若远小于，说明主线程并未死循环，而是发生了严重的CPU 调度剥夺。
- `Blocked` 状态：主线程在等 Java 监视器锁。提取锁地址（`waiting to lock <0x...>`），在全局线程中搜索 `locked <0x...>` 定位持锁罪魁祸首。
- `Waiting` / `TimedWaiting` 状态：主线程主动调用了 `wait()`、`join()`、`CountDownLatch.await()` 或 `Future.get()` 等跨线程同步等待。
- `Native` 状态：重点排查是否在执行耗时 JNI 调用、同步 Binder 跨进程通信（`IPCThreadState::talkWithDriver`）或内核态不可中断休眠（`state=D`）。

### “假现场”（主线程停在 `nativePollOnce`）

由于 `AMS` 抓堆栈存在 1~2 秒的“堆栈漂移”，主线程经常停在空闲等待状态，此时需从以下三个维度破局：

1. Dump 滞后（消息积压型）：结合自研监控记录的 History Messages，查看 ANR 触发前 5 秒内刚执行完毕的超级长消息，或密集执行的短消息集群。
2. Input 无焦点窗口：检查 `SystemLog` 中是否存在 `No focused window` 关键字，排查透明悬浮窗拦截事件、Activity 切换动画卡死或窗口泄漏。
3. 整机资源枯竭：对比 `am_anr` 时刻的剩余内存水位与系统平均负载（Load Average），确认是否因 LMKD 频繁杀进程或后台高负载抢占导致主线程长期饥饿。

### 分析实战

<details>
<summary>trace.txt</summary>

```text
Subject: Input dispatching timed out (Waiting because no window has focus but there is a focused application that may eventually add a window when it finishes starting up.)
ANR in com.example.shop (com.example.shop/.ui.MainActivity)
PID: 29174
Reason: Input dispatching timed out (d5a8b12 com.example.shop/com.example.shop.ui.MainActivity (server) is not responding. Waited 5003ms for MotionEvent)
Parent: com.example.shop/.ui.SplashActivity
Load: 14.82 / 11.35 / 9.40
----- Output from /proc/pressure/memory -----
some avg10=12.40 avg60=8.15 avg300=4.20 total=18943210
full avg10=3.10 avg60=1.80 avg300=0.95 total=4512300
----- End output from /proc/pressure/memory -----
CPU usage from 8420ms to 1205ms ago (2026-12-30 08:10:12.110 to 2026-12-30 08:10:19.325):
  88% 29174/com.example.shop: 52% user + 36% kernel / faults: 1420 minor 38 major
  24% 1640/system_server: 14% user + 10% kernel / faults: 310 minor 2 major
  19% 112/kswapd0: 0% user + 19% kernel
  12% 890/surfaceflinger: 7% user + 5% kernel
96% TOTAL: 48% user + 31% kernel + 15% iowait + 2% irq

----- pid 29174 at 2026-12-30 08:10:20.540 -----
Cmd line: com.example.shop
Build fingerprint: 'Xiaomi/venus/venus:14/UKQ1.230804.001/V816.0.5.0:user/release-keys'
ABI: 'arm64'
Build type: optimized
Zygote loaded classes=18420 post zygote classes=6310
Intern table: 45120 strong; 812 weak
JNI: CheckJNI is off; globals=642 (plus 38 weak)
Libraries: /data/app/~~abc==/com.example.shop-xyz==/lib/arm64/libmmkv.so ... (42)
Heap: 89% free, 28MB/256MB; 412500 objects
Dumping cumulative GCs since process start
Total GC count: 142
Total GC time: 3.84s
Total blocking GC count: 14
Total blocking GC time: 1.12s
suspend all histogram: Sum: 420.5ms 99% C.I. 0.45ms-48.2ms Avg: 2.96ms Max: 65.4ms

DALVIK THREADS (48):
"main" prio=5 tid=1 Blocked
  | group="main" sCount=1 ucsCount=0 flags=1 obj=0x71a2b3c0 self=0xb400007a12345678
  | sysTid=29174 nice=-10 cgrp=default sched=0/0 handle=0x7b12345678
  | state=S schedstat=( 18450890123 9560123456 14210 ) utm=1240 stm=605 core=7 HZ=100
  | stack=0x7fc1234000-0x7fc1236000 stackSize=8192KB
  | held mutexes=
  at com.example.shop.manager.UserConfigManager.getUserToken(UserConfigManager.java:68)
  - waiting to lock <0x0528a1b4> (a java.lang.Object) held by thread=19
  at com.example.shop.ui.MainActivity.dispatchTouchEvent(MainActivity.java:112)
  at android.app.Activity.dispatchTouchEvent(Activity.java:4382)
  ...
  at android.os.Looper.loop(Looper.java:288)
  at android.app.ActivityThread.main(ActivityThread.java:7892)

"ConfigSyncWorker" daemon prio=5 tid=19 Native
  | group="main" sCount=0 ucsCount=0 flags=0 obj=0x14c089a0 self=0xb400007a87654321
  | sysTid=29235 nice=0 cgrp=default sched=0/0 handle=0x7987654321
  | state=D schedstat=( 420100000 1890000000 640 ) utm=25 stm=17 core=2 HZ=100
  | stack=0x7987550000-0x7987652000 stackSize=1024KB
  | held mutexes=
  native: #00 pc 000000000009a41c  /apex/com.android.runtime/lib64/bionic/libc.so (fsync+12)
  native: #01 pc 0000000000018b20  /system/lib64/libopenjdk.so (FileDescriptor_sync+32)
  at java.io.FileDescriptor.sync(Native method)
  at java.io.FileOutputStream.flush(FileOutputStream.java:285)
  at com.example.shop.manager.UserConfigManager.saveConfigToDisk(UserConfigManager.java:104)
  - locked <0x0528a1b4> (a java.lang.Object)
  at com.example.shop.manager.UserConfigManager\$1.run(UserConfigManager.java:45)
  at java.util.concurrent.ThreadPoolExecutor.runWorker(ThreadPoolExecutor.java:1167)

"HeapTaskDaemon" daemon prio=5 tid=7 Runnable
  | group="system" sCount=0 ucsCount=0 flags=0 obj=0x14c01120 self=0xb400007a11112222
  | sysTid=29182 nice=4 cgrp=default sched=0/0 handle=0x7911112222
  | state=R schedstat=( 6120400000 1240000000 4120 ) utm=480 stm=132 core=5 HZ=100
  | stack=0x7911010000-0x7911112000 stackSize=1024KB
  | held mutexes= "mutator lock"(shared held)
  native: #00 pc 000000000028c110  /apex/com.android.art/lib64/libart.so (art::gc::collector::ConcurrentCopying::Run+412)
  at dalvik.system.VMRuntime.runHeapTasks(Native method)
  at java.lang.Daemons\$HeapTaskDaemon.runInternal(Daemons.java:531)
----- end 29174 -----
```

</details>

1、系统负载和内存信息：

```text
----- Output from /proc/pressure/memory -----
some avg10=12.40 avg60=8.15 avg300=4.20 total=18943210
full avg10=3.10 avg60=1.80 avg300=0.95 total=4512300
----- End output from /proc/pressure/memory -----
CPU usage from 8420ms to 1205ms ago (2026-12-30 08:10:12.110 to 2026-12-30 08:10:19.325):
  88% 29174/com.example.shop: 52% user + 36% kernel / faults: 1420 minor 38 major
  24% 1640/system_server: 14% user + 10% kernel / faults: 310 minor 2 major
  19% 112/kswapd0: 0% user + 19% kernel
  12% 890/surfaceflinger: 7% user + 5% kernel
96% TOTAL: 48% user + 31% kernel + 15% iowait + 2% irq
```

- `Subject` / `Reason`：ANR 触发的直接原因、组件名称及精确超时时间。
    - 常见类型：Input dispatching timed out（输入事件分发超时 5s）、executing service（服务启动/绑定超时 前台 20s / 后台 200s）、Broadcast of Intent（广播接收超时 前台 10s / 后台 60s）、ContentProvider not responding（内容提供者超时）。
- `ANR in` / `PID`：发生 ANR 的目标包名、组件名及 Linux 进程 ID（需注意区分主进程与子进程）。
- `Load`：整机过去 1 分钟、5 分钟、15 分钟的平均活跃任务数（包含正在 CPU 运行的队列 + 不可中断磁盘 I/O 等待队列的长度）。
    - 异常原因：数值需结合设备 CPU 核心数判断（如 8 核手机正常值通常小于 8.0）。若 1 分钟负载远超核心数且呈上升趋势，说明整机并发任务过载或存在大量磁盘阻塞，App 极易因抢不到 CPU 时间片而被动超时。
- `/proc/pressure/memory` (`some` / `full`)：Linux PSI（Pressure Stall Information）内存压力指标（Android 10 及以上新增）。`some` 表示至少有一个任务因缺内存被阻塞的时间百分比；`full` 表示所有非空闲任务同时被内存回收阻塞的时间百分比，`avg10/60/300` 分别对应过去 10 秒、60 秒、300 秒的均值。
    - 异常原因：当 `some avg10` 超过 10% 或 `full avg10` 超过 1% 时，说明整机物理内存极度紧张，系统正在频繁执行页面回收与内存压缩，导致 App 申请内存或执行代码时发生严重停顿。
- `CPU usage from ... to ... ago`：ANR 发生前一段时间窗口内的整机 CPU 采样明细（采样结束时间距离实际抓栈通常有 1~2 秒滞后）。
    - 异常原因：如果采样结束时间距离下方堆栈导出时间相差数秒，说明抓栈存在明显滞后，主线程堆栈可能已经漂移到空闲状态。
- 单个进程 CPU 行（如 `88% 29174/com.example.shop: 52% user + 36% kernel / faults: 1420 minor 38 major`）：
    - `user` / `kernel`：该进程在用户态与内核态消耗的 CPU 占比。若目标 App 自身占比极高（如 > 70%），说明内部存在死循环、高频轮询或密集计算；若其他进程（如 `system_server`、`surfaceflinger` 或第三方应用）占比极高，说明存在严重的外部资源抢占。
    - `faults: minor / major`：缺页异常次数。`minor`（软缺页）表示内存页已在物理内存中但未建立映射（正常现象）；`major`（硬缺页）表示所需数据不在物理内存中，必须触发磁盘 I/O 从存储设备读入。若 `major` 数值偏高（如 > 20），说明物理内存吃紧导致代码段或 mmap 文件被换出，频繁读盘引发阻塞。
- `kswapd0`：Linux 内核内存回收守护进程的 CPU 占用率。
    - 异常原因：该进程 CPU 占用偏高（如 > 10%）说明手机可用物理内存已触及低水位警戒线，内核正在疯狂回收和压缩内存页面。
- `TOTAL` 行（`user` / `kernel` / `iowait` / `irq`）：整机总 CPU 算力分布。
    - `user`：用户态代码执行总占比。
    - `kernel`：内核态系统调用总占比，偏高（> 30%）通常源于频繁 Binder 通信、线程频繁创建销毁或大量上下文切换。
    - `iowait`：CPU 空闲并等待磁盘 I/O 完成的时间占比，偏高（> 10%）说明存储设备 I/O 处于高度拥堵状态（如大文件读写、数据库高频刷盘或 Flash 老化）。
    - `irq`：处理硬件中断（如触摸屏、网卡、时钟中断）的 CPU 占比，异常偏高通常与底层硬件驱动异常有关。

2、进程虚拟机与内存全局快照：

```text
----- pid 29174 at 2026-12-30 08:10:20.540 -----
Cmd line: com.example.shop
Build fingerprint: 'Xiaomi/venus/venus:14/UKQ1.230804.001/V816.0.5.0:user/release-keys'
ABI: 'arm64'
Build type: optimized
Zygote loaded classes=18420 post zygote classes=6310
Intern table: 45120 strong; 812 weak
JNI: CheckJNI is off; globals=642 (plus 38 weak)
Libraries: /data/app/~~abc==/com.example.shop-xyz==/lib/arm64/libmmkv.so ... (42)
Heap: 89% free, 28MB/256MB; 412500 objects
Dumping cumulative GCs since process start
Total GC count: 142
Total GC time: 3.84s
Total blocking GC count: 14
Total blocking GC time: 1.12s
suspend all histogram: Sum: 420.5ms 99% C.I. 0.45ms-48.2ms Avg: 2.96ms Max: 65.4ms
```

- `----- pid ... at ... -----`：`Signal Catcher` 线程真正开始导出本进程堆栈的精确时间戳，对比上方 `CPU usage` 结束时间可计算出系统抓栈的延迟时长。
- `Cmd line`：当前进程的命令行名称（用于确认是主进程还是 `:push`、`:webview` 等子进程）。
- `Build fingerprint` / `Build type`：系统 ROM 指纹信息（包含厂商、机型、Android 版本）以及 ART 编译模式（`optimized` 为正常优化模式，`debuggable` 为可调试模式，调试模式运行效率会大幅下降）。
- `ABI`：进程运行的 CPU 指令集架构（如 `arm64` 或 `arm`）。
    - 异常原因：在 64 位系统上运行 32 位（`arm`）安装包会触发底层指令转译损耗，且受限于 4GB 虚拟地址空间上限，更易发生卡顿与 OOM。
- `Zygote loaded classes` / `post zygote classes`：Zygote 进程预加载的类数量，以及 App 启动后自己加载的类数量。
    - 异常原因：若 `post zygote classes` 异常庞大（如数万），说明存在类加载爆炸或插件化/热修复加载了过多冗余类，会拖慢启动与运行期类解析速度。
- `Intern table: strong; weak`：虚拟机字符串常量池中的强引用与弱引用数量。
    - 异常原因：若 `strong` 数量异常飙升（如超过 10 万），说明代码中大量滥用 `String.intern()`，导致常量池膨胀并显著增加 GC 扫描耗时。
- `JNI: CheckJNI is off; globals=... (plus ... weak)`：全局 JNI 引用数量（`globals`）与弱全局引用数量（`weak`）。
    - 异常原因：Android 对全局 JNI 引用设有上限（通常为 51200 个），若此处达到数万则存在严重的 JNI 内存泄漏（C/C++ 层持有 Java 对象未及时调用 `DeleteGlobalRef`），不仅拖慢 GC 还会直接触发 JNI 崩溃。
- `Libraries`：当前进程已加载的 Native `.so` 动态库列表及总数。
- `Heap: ...% free, 已用内存/最大堆上限; ... objects`：Java 堆内存空闲比例、当前已用堆大小与进程最大堆限制（`largeHeap` 或标准限制），以及堆内存存活对象总数。
    - 异常原因：若空闲比例极低（如 `< 5%`）且已用内存逼近最大上限，说明存在严重内存泄漏或一次性分配超大对象，App 处于濒死 OOM 状态，会疯狂触发阻塞式 GC 进而引发 ANR。
- `Total GC count` / `Total GC time`：进程启动以来的后台并发 GC 总次数与累计耗时。
- `Total blocking GC count` / `Total blocking GC time`：进程启动以来触发的阻塞式 GC（AllocSpace GC，因内存分配速度超过回收速度而被迫挂起业务线程）的总次数与累计耗时。
    - 异常原因：若阻塞式 GC 频繁触发或累计耗时高达数秒，说明代码存在严重的内存抖动（如在循环或高频回调中创建大量临时对象），主线程在申请内存时被强制挂起等待回收，直接导致响应超时。
- `suspend all histogram`：ART 虚拟机执行全局线程暂停（Stop-The-World）的耗时分布统计（包含总耗时、99% 置信区间、平均耗时与最大单次耗时）。
    - 异常原因：若 `Max` 单次全局暂停时间高达数百毫秒甚至上秒，说明存在某个线程无法及时到达安全点（SafePoint，例如正在执行长耗时无检查点的 JNI 循环），导致所有线程（包括主线程）一起陪等挂起。

3、线程信息：

```text
DALVIK THREADS (48):
"main" prio=5 tid=1 Blocked
  | group="main" sCount=1 ucsCount=0 flags=1 obj=0x71a2b3c0 self=0xb400007a12345678
  | sysTid=29174 nice=-10 cgrp=default sched=0/0 handle=0x7b12345678
  | state=S schedstat=( 18450890123 9560123456 14210 ) utm=1240 stm=605 core=7 HZ=100
  | stack=0x7fc1234000-0x7fc1236000 stackSize=8192KB
  | held mutexes=
  at com.example.shop.manager.UserConfigManager.getUserToken(UserConfigManager.java:68)
  - waiting to lock <0x0528a1b4> (a java.lang.Object) held by thread=19
  at com.example.shop.ui.MainActivity.dispatchTouchEvent(MainActivity.java:112)
  at android.app.Activity.dispatchTouchEvent(Activity.java:4382)
  ...
  at android.os.Looper.loop(Looper.java:288)
  at android.app.ActivityThread.main(ActivityThread.java:7892)
```

- `DALVIK THREADS (48)`：当前进程内的活跃线程总数。
    - 异常原因：若线程总数高达 400~800 以上，说明存在严重的线程池失控（如无上限创建线程或泄漏），会导致内核调度器剧烈竞争、上下文切换暴增及虚拟内存耗尽（OOM）。
- `"main" prio=5 tid=1 Blocked`：线程基础标识行。
    - `main`：线程名称（主线程固定为 `"main"`，其余为子线程或系统守护线程名）。
    - `prio`：Java 层线程优先级（范围 1~10，默认 5）。
    - `tid`：ART 虚拟机内部线程编号（主线程恒为 1，堆栈中 `held by thread=xx` 锁持有者对应的就是此 `tid`）。
    - 线程状态（Java 层视角）：
        - `Runnable`：正在 CPU 上执行或处于就绪队列等待 CPU；若堆栈停在业务代码上，说明存在死循环或重度计算（注意：执行同步 Socket/File IO 时 Java 状态有时也显示为 `Runnable`）。
        - `Blocked`：正在等待进入 `synchronized` 同步代码块或方法，锁被其他线程霸占（需重点排查下方的 `waiting to lock` 与 `held by thread=xx`）。
        - `Waiting` / `TimedWaiting`：主动调用了 `Object.wait()`、`Thread.sleep()`、`Thread.join()` 或 JUC 并发工具（`LockSupport.park` / `ReentrantLock` / `CountDownLatch` / 协程 `runBlocking`）。若主线程卡在 `Unsafe.park`，说明正在等异步任务结果或 JUC 锁释放。
        - `Native`：正在执行 JNI 本地 C/C++ 代码或系统调用；若停在 `BinderProxy.transactNative` 说明同步跨进程 IPC 阻塞，若停在 `MessageQueue.nativePollOnce` 则是抓栈滞后导致的空闲态假现场。
- `group` / `sCount` / `ucsCount` / `flags` / `obj` / `self`：
    - `group`：所属 Java 线程组名称（如 `"main"` 或 `"system"`）。
    - `sCount`：当前线程被虚拟机挂起（Suspend）的次数（`Signal Catcher` 导出堆栈时会执行 `SuspendAll`，正常为 1；若大于 1 说明同时被 GC 或调试器挂起）。
    - `ucsCount`：线程被请求的未检查挂起计数（Unchecked Suspend Count）。
    - `flags` / `obj` / `self`：内部状态标志位、Java 层 `Thread` 对象地址以及底层 C++ `art::Thread*` 结构体指针地址。
- `sysTid` / `nice` / `cgrp` / `sched` / `handle`：
    - `sysTid`：Linux 内核真实线程 ID（主线程的 `sysTid` 等于进程 `PID`）。
    - `nice`：Linux 内核调度优先级（范围 -20 到 19，数值越小优先级越高；前台主线程正常应为 -10，若变成 0 或 10 说明进程前后台状态被系统误判，CPU 优先级被降级）。
    - `cgrp`：控制组（Cgroup）CPU 调度分组；正常前台应为 `default` 或 `top-app`，若变成 `bg_non_interactive` 或 `background` 说明被限制在后台低算力组中。
    - `sched` / `handle`：内核调度策略与原生 pthread 线程句柄。
- `state` / `schedstat` / `utm` / `stm` / `core` / `HZ`：
    - `state`（Linux 内核真实状态）：`R`（Running）表示正在 CPU 运行；`S`（Sleeping）表示可中断睡眠（等锁、等事件、等 Binder 返回）；`D`（Disk Sleep，不可中断睡眠）为高危异常，说明线程正深陷内核态等待底层磁盘 I/O 或硬件驱动返回，连 `kill -9` 都无法立即杀死。
    - `schedstat=( 运行时间 等待时间 调度次数 )`（单位：纳秒 ns）：第 1 项为线程真正在 CPU 上执行的时间；第 2 项为线程明明已就绪却在队列中干等系统分配 CPU 时间片的时间（若第 2 项远大于第 1 项，说明整机 CPU 极度拥挤，线程被调度器饿死）；第 3 项为累计获得的 CPU 调度次数。
    - `utm` / `stm` / `HZ`：用户态累计运行时间（`utm * 10ms`）与内核态累计运行时间（`stm * 10ms`），`HZ=100` 表示内核时钟滴答频率（1 单位 = 10ms）。若 `utm` 极高说明用户态死循环或重计算；若 `stm` 极高说明频繁系统调用（I/O 或 Binder）。
    - `core`：最后一次运行所在的 CPU 核心编号（如 0~7）。
- `stack` / `stackSize`：线程栈内存的起止虚拟地址与栈大小限制（主线程默认通常为 8192KB，子线程默认通常为 1024KB）。
- `held mutexes`：当前线程持有的 ART 虚拟机内部底层互斥锁（如 `"mutator lock"`，若非 GC 线程长期持有该锁会阻塞全局 GC）。
- 堆栈中的锁关联标记（`waiting to lock` / `locked`）：
    - `- locked <内存地址>`：当前线程已成功持有该对象的监视器锁。
    - `- waiting to lock <内存地址> held by thread=xx`：当前线程试图获取该对象锁但被阻塞，锁正被 `tid=xx` 的线程持有。若两个线程互相持有对方等待的锁，即为死锁；若持锁子线程正在执行网络、磁盘 I/O 或慢查询，即为持锁耗时阻塞。

## ANR 归因

### 业务层诱因

在代码层面上，绝大多数 ANR 归结为以下四类典型问题：

1. 主线程 I/O 操作：主线程直接读写大文件、操作未建索引的 SQLite 数据库，或触发 `SharedPreferences` 同步落盘（如 `Activity.onStop` 阶段触发 `QueuedWork.waitToFinish()`）。
2. 主线程耗时操作：复杂页面的 Measure / Layout 指数级耗时（如 RelativeLayout 嵌套、动态添加海量 View）、WebView 首次初始化内核耗时、或属性动画/Lottie 动画在异常状态下死循环刷新触发频繁重绘。
3. 锁竞争与跨线程死锁：主线程等待后台线程持有的锁，而后台线程正在执行繁重任务或与另一线程形成循环等待（死锁）。
4. 主线程高频同步 IPC 调用：在主线程循环或高频生命周期中同步调用系统服务（如 `PackageManager`、`ConnectivityManager`、`WindowManager`），受制于对端服务负载。
5. 消息队列严重拥堵：短时间内向主线程 `Handler` 抛送海量 `Runnable`（如信息流列表快速滑动时大量异步回调集中切回主线程刷新 UI），导致输入事件无法在 5 秒内被消费。
6. ContentProvider 集中冷启动阻塞：三方库滥用 ContentProvider 做无侵入初始化，冷启动时一次性集中执行几十个 onCreate()，直接突破 ContentProvider 10s 发布超时阈值。

### 系统层面诱因

当主线程代码本身无明显耗时，却依然发生 ANR 时，根因往往在内核、ART 与 IPC 层：

#### Linux 内核线程调度与状态

- CPU 调度剥夺与饱和度：
    - 在 CFS（完全公平调度器）下，主线程即便处于 `Runnable` 状态，也可能因进程处于后台分组（`bg_non_interactive` cgroup）、低优先级（`nice` 值）或线程数失控导致被动上下文切换（`nr_involuntary_switches`）激增，长期抢不到时间片。
    - 系统平均负载（Load Average）建议控制在 `0.7 × CPU核数` 以内。
- 不可中断休眠（`D` 状态 / Uninterruptible Sleep）：
    - 线程在内核态等待硬件或关键资源时进入 `D` 状态。
    - 常见诱因：磁盘 I/O 队列拥堵（`se.statistics.iowait_sum` 飙升）；低内存触发 Direct Reclaim（直接内存回收）引发的频繁 Page Fault（缺页中断，区分需磁盘拷贝的 `majorFaults` 与无需磁盘拷贝的 `minorFaults`）与 File Cache 抖动（Thrashing），导致主线程在内核态挂起数秒。

#### ART 虚拟机与底层锁机制

- Native 线程状态映射：理解 Java 6 种线程状态与 ART 27 种 Native 线程状态（如 `Suspended`、`Sleeping`、`WaitingForLockGc`）的对应关系（参考 `thread_state.h`）。
- 锁膨胀与优先级反转：
    - Java `synchronized` 竞争膨胀后依赖 Linux `futex` 系统调用（`futex_wait` / `futex_wake`）引发内核态切换开销。
    - 优先级反转：高优先级主线程空等低优先级后台线程持有的热锁（如 `AssetManager`、`QueuedWork`）。
- 同步 GC 停顿：子线程高频分配大对象引发同步 `ForAlloc` GC 导致主线程挂起。

#### Binder IPC 三大隐蔽瓶颈

- Binder 线程池耗尽：每个进程默认仅 15 个常规 Binder 线程。若子线程并发发起大量跨进程请求将其占满，`system_server` 回调 App 生命周期时将在内核态排队直至超时。
- Binder 缓冲区耗尽：Binder `mmap` 内存上限为 `1MB - 8KB`，其中 `oneway` 异步调用仅能使用一半（约 500KB）。高频大数据异步调用写满缓冲区后会引发阻塞。
- 系统全局锁连带阻塞：主线程同步调用系统 API（如 `getPackageInfo`、`WindowManager.addView`）时，若 `system_server` 侧 `AMS` / `WMS` 内部大锁正被竞争，主线程将在 `IPCThreadState::transact` 处被迫挂起。

## 架构治理与防劣化

**技术手段**：

- 主线程 I/O 彻底隔离：线上线下开启 `StrictMode` 监控；全面淘汰原生 `SharedPreferences`（根除 `Activity.onStop` / `Service` 生命周期触发 `QueuedWork.waitToFinish()` 引发的经典 ANR），统一迁移至 MMKV 或 Jetpack DataStore。
- 线程收敛与任务编排：通过字节码插桩或 `GOT Hook`（`nativeCreate`）监控并收敛野线程，按 CPU 核数与大小核架构合理配置线程池；基于有向无环图（DAG）编排启动与复杂页面初始化任务，杜绝低优先级线程反向阻塞主线程。
- 跨进程调用治理：严禁主线程执行非必要的同步 Binder 调用；对高频查询的系统状态做内存缓存与变更监听机制。
- 极端状态自适应降级：当监控探针感知到设备处于低内存、高负载或主线程严重卡顿时，自动触发业务降级熔断（暂停非核心动画、延迟后台同步与日志上报）。
- 历史三方库 SP 兜底方案：如果无法迁移 MMKV，必须调用 SP时，在 Activity.onStop() 前反射清空 QueuedWork.sFinishers 集合，彻底消除阻塞。

**流程卡控**：

- 线上聚类：针对 nativePollOnce 空闲态 ANR，摒弃按当前堆栈聚合的无效做法，改为以“超时窗口内累计耗时 Top 1 的历史消息堆栈”作为聚合指纹，结合 Git Blame 自动派单。
- CI/CD 卡点：自动化流水线中增加准入，单条主线程消息超过 500ms（准 ANR）直接作为严重 Bug 阻断代码合入或严重告警。

---
*参考*  

https://mp.weixin.qq.com/s/3dubi2GVW_rVFZZztCpsKg
https://mp.weixin.qq.com/s/fWoXprt2TFL1tTapt7esYg
https://juejin.cn/post/7171684761327370277#heading-28
