# Crash

## 方法论

### 数据感知

- 监控手段
- 快速定位

### 治理的策略

- 上线前的预防（工具检查、线下运营、自动化测试、健壮性测试流水线卡控）
- 上线中的处理手段（上线机制）
- 上线后问题处理（分级、线上运营、告警、止损）
- 容灾机制（安全模式、自动降级）
- 流程建设（卡控、运营、复盘）
- 治理手段（技术和业务之间的平衡）

## Java层的Crash

### 数据收集

**如何收集异常**：

当线程抛出未捕获异常时，ART 会调用 ThreadGroup.uncaughtException，最终分发给 Thread.getDefaultUncaughtExceptionHandler()。

接入多个 SDK（如 Firebase Crashlytics、Bugly、自研 APM）时，注册自定义 Handler 前必须先保存系统或前序 SDK 的 mDefaultHandler。自定义落盘完成后，务必调用 mDefaultHandler.uncaughtException(t, e) 将控制权交回系统，否则系统弹窗与系统级退出记录（ApplicationExitInfo）会被破坏，甚至导致进程僵尸化卡死。

如果是 OutOfMemoryError 触发的崩溃，在 Handler 里拼装大字符串或序列化 JSON 会引发二次 OOM 导致日志丢失。高可用 APM 通常会在启动时预留一块 64KB~256KB 的内存缓冲区，进入 OOM 捕获路径时先置空释放该缓冲，再执行极简本地文件写入，留到下次冷启动再解析上报。

拦截时进程即将终止；子线程崩溃默认也会杀掉整进程，落盘须极快且避免再次触发 OOM。

发生崩溃时，需要收集 Java 堆栈、线程名、内存水位、用户操作路径。

### 常见Crash的处理方式

NPE、并发、资源类

### 疑难问题的解决

## Native Crash

### Native Crash的捕获方式

----
*参考*  

[1] 腾讯端服务-yeconglu.[Android 平台 Native 代码的崩溃捕获机制及实现](https://mp.weixin.qq.com/s/g-WzYF3wWAljok1XjPoo7w).微信公众号.2017-07-06  
[2] 阿里巴巴中间件.[深度解析 Android 崩溃捕获原理及从崩溃到归因的闭环实践](https://zhuanlan.zhihu.com/p/1971535864921321988).知乎.2025-11-11
