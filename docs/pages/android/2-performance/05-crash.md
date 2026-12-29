# Crash

## 分类

- Java / Kotlin Crash：未捕获异常（UncaughtException）、OOM 异常。
- Native Crash（C/C++ 崩溃）：段错误（SIGSEGV）、中止信号（SIGABRT）、总线错误（SIGBUS）、浮点异常（SIGFPE）等。
- 系统级进程异常退出（Non-Crash Exit）：LMK 后台查杀、系统杀进程、Watchdog 触发重启（Android 11+ 通过 ApplicationExitInfo 归因）。

## 捕获原理

### Java 层

实现 Thread.UncaughtExceptionHandler 接口，通过 Thread.setDefaultUncaughtExceptionHandler() 接管全局异常。

注意：

- 保存并调用原有的默认 Handler（责任链模式），避免吞掉系统崩溃弹窗或覆盖三方监控 SDK。
- OOM 触发的崩溃，监控时大字符串或序列化操作会引发二次 OOM 导致日志丢失。解决方法是在启动时预留一块 64KB~256KB 的内存缓冲区，进入 OOM 捕获路径时先置空释放该缓冲，再执行极简本地文件写入，留到下次冷启动再解析上报。

发生崩溃时，需要收集 Java 堆栈、线程名、内存水位、用户操作路径。

### Native 层

Linux 信号处理机制：通过 sigaction() 注册信号处理器拦截 SIGSEGV、SIGABRT、SIGBUS 等致命信号。

备用信号栈（sigaltstack）：预先分配独立内存栈，解决主线程栈溢出（Stack Overflow）导致信号处理器本身无法执行的死锁崩溃。

异步信号安全（Async-Signal-Safe）：信号处理器中断点极其脆弱，严禁在内部调用 malloc、printf 或加锁函数，必须采用预分配内存 + fork() 子进程导出堆栈与寄存器上下文（Tombstone / Minidump）。

符号化还原（Symbolication）：端侧上报寄存器现场、线程堆栈相对偏移地址（PC Offset）及 SO 的 Build-ID；服务端结合构建产物 unstripped SO（符号表）与 mapping.txt（混淆映射表）进行离线还原。

### 系统退出

利用 ActivityManager.getHistoricalProcessExitReasons()（Android 11+）弥补传统捕获器无法感知 SIGKILL / LMK 查杀的盲区。

## 高频崩溃场景

## Java 层常见异常

- NPE：空字符操作 `Integer.parse()`、`Gson.fromJson()`
- ClassCastException：类型转换异常
- ConcurrentModificationException，多线程操作集合，或者在遍历的同时删除
- BadTokenException / WindowManager$BadTokenException（Activity 销毁后弹窗，结合 Lifecycle 状态校验）
- IllegalStateException: Fragment 相关的 Can not perform this action after onSaveInstanceState。（使用 commitAllowingStateLoss 或状态机拦截）
- IndexOutOfBoundsException，数组相关，RecyclerView 数据源更新与 notifyDataSetChanged 异步不同步问题
- 系统级已知 Bug 兜底（System Bug Workaround）：如 Android 8.0 透明主题固定方向崩溃、Android 7.x TimeoutException（FinalizerWatchdogDaemon 超时）等，通过反射/Hook 局部修复或兜底。

## Native 层常见异常

- 野指针与空指针解引用（SIGSEGV）：指针初始化置空、free/delete 后立即置 nullptr、C++ 智能指针（std::shared_ptr / std::unique_ptr）替代裸指针。
- 内存越界与释放后重用（Buffer Overflow / Use-After-Free）：规范数组边界检查；多线程共享 Native 对象使用原子引用计数或互斥锁保护生命周期。
- JNI 层常见崩溃（SIGABRT / JNI DETECTED ERROR）：
    - 跨线程直接传递局部引用（LocalRef 必须转为 GlobalRef）。
    - JNI 调用 Java 方法发生异常未及时调用 ExceptionCheck() / ExceptionClear() 清理，继续调用后续 JNI 函数引发直接 Abort。
- 三方 SO 库的兼容性与架构对齐：解决 32/64 位混合加载冲突、Android 15+ 16KB Page Size（内存页大小）对齐适配问题。

### 数据收集

**如何收集异常**：

当线程抛出未捕获异常时，ART 会调用 ThreadGroup.uncaughtException，最终分发给 Thread.getDefaultUncaughtExceptionHandler()。

接入多个 SDK（如 Firebase Crashlytics、Bugly、自研 APM）时，注册自定义 Handler 前必须先保存系统或前序 SDK 的 mDefaultHandler。自定义落盘完成后，务必调用 mDefaultHandler.uncaughtException(t, e) 将控制权交回系统，否则系统弹窗与系统级退出记录（ApplicationExitInfo）会被破坏，甚至导致进程僵尸化卡死。

如果是 OutOfMemoryError 触发的崩溃，在 Handler 里拼装大字符串或序列化 JSON 会引发二次 OOM 导致日志丢失。高可用 APM 通常会在启动时预留一块 64KB~256KB 的内存缓冲区，进入 OOM 捕获路径时先置空释放该缓冲，再执行极简本地文件写入，留到下次冷启动再解析上报。

拦截时进程即将终止；子线程崩溃默认也会杀掉整进程，落盘须极快且避免再次触发 OOM。

----
*参考*  

[1] 腾讯端服务-yeconglu.[Android 平台 Native 代码的崩溃捕获机制及实现](https://mp.weixin.qq.com/s/g-WzYF3wWAljok1XjPoo7w).微信公众号.2017-07-06  
[2] 阿里巴巴中间件.[深度解析 Android 崩溃捕获原理及从崩溃到归因的闭环实践](https://zhuanlan.zhihu.com/p/1971535864921321988).知乎.2025-11-11
