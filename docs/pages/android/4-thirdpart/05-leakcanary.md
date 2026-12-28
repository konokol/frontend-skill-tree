# Leakcanary

## 自动注册

LeakCanary 利用 ContentProvider（在较新版本中通过 AppWatcherInstaller）的 onCreate() 早于 Application.onCreate() 执行的特性，在应用启动时自动完成初始化，无需业务层手动编写初始化代码。

## 对象监控

- Activity：注册 Application.ActivityLifecycleCallbacks，监听 onActivityDestroyed()。
- Fragment & ViewModel：通过 FragmentManager.FragmentLifecycleCallbacks 监听 onFragmentDestroyed() 和 onFragmentViewDestroyed()；给 Fragment 注入 ViewModelClearedWatcher，监听 ViewModel.onCleared()。
- RootView：通过 addOnAttachStateChangeListener 兼容 rootView 的 attach 和 detach 事件。
- Service：通过反射 ActivityThread.mH 替换 mCallback，监听 Service 停止的消息，用强引用暂存 token -> Service 的映射；之前的版本通过动态代理替换 ActivityManager，在 service 销毁的时候完之后，包装成弱引用检测，高版本改成了直接 post 一个消息。
- 自定义对象监控，主动调用 `AppWatcher.objectWatcher.expectWeaklyReachable()` 监控。

## 实现原理

1. 封装 KeyedWeakReference：为目标对象生成一个唯一 UUID（key），将其包装为继承自 WeakReference 的 KeyedWeakReference，并关联一个全局 ReferenceQueue，同时把 key 存入内存表 watchedObjects 中。
2. 首次延迟检查（5 秒）：向后台线程投递一个默认 5000ms 的延迟任务。
3. 清理已回收对象：5 秒后，遍历 ReferenceQueue，凡是已经进入引用队列的弱引用，说明其指向的对象已经被系统 GC 回收，直接根据 key 从 watchedObjects 中移除。
4. 主动 GC 兜底：如果目标对象依然留在 watchedObjects 中，LeakCanary 会调用 GcTrigger.runGc()（内部执行 Runtime.getRuntime().gc() 并休眠 100ms），强制虚拟机进行一次垃圾回收。
5. 最终判定泄漏：主动 GC 后再次清空 ReferenceQueue。若该 KeyedWeakReference 依然没有入队，则正式标记为确认泄漏（Retained Object）。

## 堆转储

为了避免频繁 Dump 内存快照导致应用卡死，LeakCanary 设计了触发阈值与后台进程隔离：

- 触发条件：当确认泄漏的对象数量达到阈值（默认在应用前台时为 5 个，或应用退到后台时触发），LeakCanary 会向主线程投递转储任务。
- 系统 API 导出：调用 Android 原生接口 Debug.dumpHprofData(filePath)。注意：调用该 API 时，ART 虚拟机会暂停应用所有线程（Stop-The-World），将整个 Java 堆内存快照序列化写入磁盘的 .hprof 文件中（文件体积通常在几十 MB 到几百 MB）。

## Shark 引擎离线解析

在 LeakCanary 2.x 中，官方自研了纯 Kotlin 堆分析引擎 Shark（运行在独立的后台 WorkManager/IntentService 任务中），彻底解决了旧版分析大文件时容易 OOM 的问题：

1. 流式索引（HprofIndex）：Shark 不会把整个 .hprof 文件一次性加载进内存，而是通过顺序扫描构建轻量化索引，仅记录每个对象的 ObjectId 及其在磁盘文件中的字节偏移量，分析时按需随机读取（RandomAccessFile / Okio FileSource）。
2. 定位泄漏源：在快照中查找所有的 KeyedWeakReference 实例，读取它们的 key 和 retainedUptimeMillis 字段，筛选出所有已被标记为泄漏且 referent 不为空的目标对象。
3. 广度优先搜索（BFS）计算最短引用链：
       - 以所有 GC Roots（如静态变量 STATIC_FIELD、活跃线程局部变量 JAVA_LOCAL、JNI 全局引用等）为起点，在对象引用有向图中执行 BFS（广度优先搜索）。
       - 为什么用 BFS 而不是 DFS？ 因为 BFS 逐层向外扩展，第一次触达泄漏对象时找到的路径必然是最短强引用路径（Shortest Path to GC Roots），能直接指出最核心的持有者，避免冗余的中间引用干扰。
4. 系统白名单过滤与签名聚合：
       - 匹配内置的 AndroidReferenceMatchers 规则库，剔除 Android 系统源码或厂商 ROM 自身导致的已知无害泄漏（Library Leaks）。
       - 对剩余的泄漏链生成唯一的 SHA1 哈希签名（Leak Signature），将相同原因引起的多次泄漏自动合并归类，最终生成可读的引用链报告。

## 应用实战

不能在线上使用：

- dump 堆栈卡顿，Debug.dumpHprofData() 会冻结主线程数秒
- .hprof 过大，动辄几百 MB，占磁盘空间又消耗流量
- 耗电耗内存，在用户手机上跑 Shark 图搜索会导致手机发烫和后台被杀

线上改造架构：

- fork 子进程 Dump（零卡顿），利用 Linux 系统的 Copy-On-Write（写时复制）机制，先 fork() 出一个子进程，让主进程立刻恢复运行；在子进程中执行 Debug.dumpHprofData()，彻底消除主线程冻结（这也是微信 Matrix / 快手 KOOM 的核心黑科技）。
- Hprof 裁剪（Shrink）：在端侧剔除 .hprof 中无用的原始数据（如 Bitmap 像素字节数组、基本类型数组内容），只保留对象引用拓扑结构，将文件体积从几百 MB 压缩到 几 MB。
- 端云协同分析：端侧只负责检测（保留轻量的 ObjectWatcher 模块）和裁剪上传，将几 MB 的裁剪快照上传至服务端集群，由服务端分布式运行 Shark 引擎进行离线分析与聚合报警。

---
*参考*  

[1] [leakcanary](https://github.com/square/leakcanary)
