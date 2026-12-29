# Blockcanary

## 基本原理

通过 `Looper.getMainLooper().setMessageLogging(mBlockCanaryCore.monitor)` 替换主线程 Looper 的 mLogging 字段。消息开始处理时计时，同时开始通过 StackSampler 和 CpuSampler 进行周期性轮询，dump 出堆栈和 CPU 信息。结束后停止计时，如果超过阈值，发送卡顿通知。

## 局限性

1、Looper 中的 logging 会执行字符串拼接：">>>>> Dispatching to " + msg.target + " " + msg.callback + ": " + msg.what，频繁创建 String 临时对象，容易造成卡顿。  
2、Looper.setMessageLogging(Printer) 是直接赋值覆盖内部字段 mLogging，没有维护观察者列表。  
3、调用 thread.getStackTrace() 在 ART 虚拟机底层会触发线程安全点（SafePoint）暂停主线程；且固定周期（如 300ms）采样属于离散抽样。  

## 现代方案

方案一：编译期字节码插桩（腾讯 Matrix Trace Canary）

- 利用 Gradle Transform + ASM 在编译期向所有方法入口和出口插入统计代码，直接记录每个方法的精确执行耗时，彻底摆脱了运行期 getStackTrace() 的 SafePoint 停顿开销，且毫秒级精准定位耗时方法树（无采样盲区）。

方案二：Android 10+ 官方无侵入钩子（Looper.setObserver）

- 从 Android 10（API 29）开始，系统在 Looper 内部新增了 Observer 接口（messageDispatchStarting / messageDispatched），直接传递原始 Message 对象而不再进行字符串拼接，彻底消除了 Printer 方案的 GC 抖动问题（虽为 @hide 接口，但现代 APM 框架多通过反射挂载此接口替代 Printer）。

方案三：Native 层信号量堆栈抓取（SIGPROF / SIGQUIT）

- 放弃 Java 层的 Thread.getStackTrace()，改为在后台线程向主线程发送 Linux 信号（如 pthread_kill），在主线程的信号处理函数中通过 libunwind 直接回溯 Native + Java 混合堆栈，性能损耗远低于 Java 层安全点停顿。

---
*参考*  

[AndroidPerformanceMonitor](https://github.com/markzhai/AndroidPerformanceMonitor)  
