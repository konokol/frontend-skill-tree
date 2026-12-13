# 进程与线程模型

## 进程与线程区别

Android 的进程是 Linux 进程，是系统进行资源分配和隔离的基本单位，拥有独立的虚拟地址空间。进程间默认隔离，无法直接访问对方内存，因此需要 IPC 机制（如 Binder）通信。

线程是 CPU 调度的基本单位，共享所在进程的资源。Android 应用启动时，系统会创建一个主线程（Main Thread），也叫 UI 线程。它负责将输入、绘制等事件分派给界面组件，所有系统回调（如生命周期、点击事件）默认都在此执行。

Android 中应用进程由 Zygote 通过 fork() 孵化，拥有独立的虚拟地址空间、文件描述符表与 Binder mmap 映射区（默认 1MB - 8KB）。同一进程内的所有线程共享堆内存、全局符号与文件描述符，但各自持有独立的内核栈、寄存器上下文与 tid。

## 进程

### Android 中进程的创建方式

Android 中启动多进程只需要通过 android:process 指定进程名即可。

**创建进程的流程：**

- APP 进程通过 Binder 请求 ATMS/AMS 启动组件
- AMS发现目标进程不存在，AMS → Zygote → fork 子进程
- 子进程反射进入 ActivityThread.main()，启动主线程 Looper
- APP 进程请求 AMS attachApplication，AMS 回调 bindApplication 创建 Application 实例

进程创建耗时：

常规应用启动里，bindApplication（类加载、ContentProvider.onCreate、Application.onCreate）和首屏 Activity 创建渲染通常耗时占比最高。

纯进程孵化阶段主要是 fork()、设置进程上下文和 Binder 通道建立。

**Zygote 的作用：**

- 预加载类和资源，fork 加速应用启动
- COW（Copy-On-Write）共享内存
- 通过 Socket 接收创建进程请求

COW（写时复制）让子进程先共享 Zygote 只读页，只有发生写入（如初始化静态字段、修改类状态）时才触发缺页中断拷贝物理页，从而大幅压低 fork() 本身的开销。

量化进程启动时间：

量化时用 Perfetto 截取 am_proc_start → bindApplication → activityResume → 首帧 doFrame / reportFullyDrawn，配合 /proc/[pid]/stat 的 minorFaults 与 majorFaults 看缺页成本。

### 优先级与回收

为了在资源有限的移动设备上平衡体验与内存，Android对进程实行基于重要性的分级管理与回收。

**进程状态与优先级：**

系统通过 oom_score_adj 值（范围-1000到1000）标记进程重要性，值越低越重要，越不容易被杀。AMS 中的 OomAdjuster 会根据组件状态动态计算并写入该值，并同步更新进程的调度组（Android 12+ 通过 task_profiles.json 与 AggregateProfiles 映射到 cgroup v1/v2）。

**关键进程等级（由高到低）：**

- 前台进程（TOP）：用户正在交互的进程，adj = 0。
- 可见进程（VIS）：可见但非前台的 Activity（如被对话框部分遮挡），adj ≈ 100。
- 服务进程（FGS/PERC）：运行前台服务或用户可感知的后台服务，adj = 0~200。
- 缓存进程（CACHED）：用户不可见的后台进程，adj 900~999，是内存回收的首选目标。

**回收机制（Low Memory Killer）：**

前台组通常能拿到约 95% 的总执行时间，后台组约 5%。低内存终止守护程序（LMK）监听内存压力，当内存不足时，会按 oom_score_adj 从高到低（即最不重要优先）终止进程以释放内存。

这与应用内 Java 堆内存溢出的 OOM 是不同层面的概念。OOM 是单个进程申请堆内存超过 ART 堆上限（或虚拟地址空间/线程资源耗尽）时抛出的 OutOfMemoryError。

## 线程

### Android 中的线程模型

Android线程模型的核心规则是“单线程模型”：UI操作必须在主线程执行，但耗时的非UI任务不应阻塞主线程。

**主线程（UI线程）：**

由 Looper 和 MessageQueue 驱动，通过消息循环持续处理事件。任何耗时操作（网络、大文件读写、复杂计算）在此执行都会阻塞消息处理，导致卡顿甚至ANR。

主线程是在 `ActivityThread.main()` 中通过 Looper.prepareMainLooper() 和 Looper.loop() 开启死循环。

**工作线程（Worker Threads）：**

用于执行后台任务，执行完毕后需通过 Handler、runOnUiThread 或协程等机制将结果切回主线程更新UI。

**Binder线程池：**

这是一个特殊的线程组。当应用作为服务端处理来自其他进程的 Binder 调用时，请求会由 Binder 线程池中的线程处理。该线程池默认最大线程数通常为16（ProcessState 中 DEFAULT_MAX_BINDER_THREADS = 15，驱动按需最多拉起 15 个工作线程，加上主动调用 joinThreadPool() 的主线程合计 16 个），若所有线程都被耗时同步调用占满，后续请求会排队，可能导致客户端阻塞甚至ANR。

### Linux pthread 与 ART 托管线程映射

**两类 Native 线程：**

Android 中每个 Java Thread 底层都委托给一个 Linux pthread 运行，所以说 Java Thread 对象本质上只是托管 pthread 的上层封装。ART 里的线程分为两类：

- 已 Attach 到虚拟机的托管线程（受 GC 安全点与 ThreadList 管理）；
- 未 Attach 的纯 Native 线程（如部分音视频、渲染或第三方 C++ 线程）。

**Java 状态与 Native 状态的映射：**

Java 的 Thread.State 只有 6 种（NEW、RUNNABLE、BLOCKED、WAITING、TIMED_WAITING、TERMINATED），本质上是对 ART 内部更细粒度 Native 状态的映射（例如 Android 9.0 的 art/runtime/thread_state.h 定义了 27 种状态）。

排查 ANR 时， traces.txt 中常见的 Suspended、Sleeping、WaitingForLockGc 都属于 Native 状态，它把 Java 的 TIMED_WAITING 拆成了 TimedWaiting 和 Sleeping，把 WAITING 细化成了十几种具体等待原因。

**线程创建：**

Java 调用 Thread.start() 后经 JNI 进入 java_lang_Thread.cc，最终在 art/runtime/thread.cc 中调用 pthread_create() 申请线程栈并启动内核调度实体。

### 线程优先级

**双重决定机制：**

Linux 调度器分配 CPU 时间片时，同时看线程的 nice 值与所属 cgroup 分组。nice 范围通常是 -20 到 19，数值越低抢占 CPU 的能力越强；cgroup 则从进程/线程组维度限制整组可用的 CPU 配额与绑核范围。

**Android 里的典型映射：**

Java 层的 Thread.setPriority(1..10) 映射范围较窄，工程上更常用 android.os.Process.setThreadPriority() 直接调整 Linux nice 值（如 THREAD_PRIORITY_BACKGROUND = 10）。在 traces.txt 中可以直接核对 prio、nice 与 cgrp 三个字段，判断线程是前台交互组还是后台受限组。

**空闲与繁忙的差异：**

CPU 空闲时，高低优先级线程的执行速度差异不明显；一旦低端机或高并发场景下 CPU 跑满，高 nice / 后台 cgroup 线程会被大幅压制，而主线程一旦被拉入后台分组，响应延迟会成倍放大。

### 实战

**1. 优先级反转与热锁争用**  

具体表现：主线程调用 AssetManager.openNonAsset() 或 open() 读取几十 KB 的小资源却卡住数秒。

形成原因：高优先级线程（如主线程，nice=-4 或 -10）请求一把正被低优先级后台线程（如 nice=10）持有的互斥锁时，主线程进入 BLOCKED；如果此时还有一批中等优先级线程持续抢占 CPU，低优先级持锁线程迟迟拿不到时间片释放锁，主线程就会被无限期拖住。

比如这个场景下，往往是低优先级的线程正在执行 AssetManager.list() 遍历目录，两者争用同一个 synchronized (this) 对象锁。

分析：

- BLOCKED：线程卡在 synchronized (object) 入口等待获取对象锁，不会释放自己已经持有的其他锁。
- WAITING：线程已经拿到锁并进入同步块，随后调用了 object.wait() 等待唤醒，此时会同时释放 CPU 和当前 object 锁。

**2. 线上线程状态的监控**  

每个线程都要占用独立的虚拟栈空间与内核调度结构，线程数过多会抬高 CPU 饱和度，让系统把时间耗在寄存器与缓存刷新上（每次上下文切换至少几十纳秒）。

线上可以通过 GOT Hook / PLT Hook 拦截 nativeCreate() 或 pthread_create，记录非统一线程池创建的野线程来源与调用栈，推动业务收口到按 CPU 核数与任务类型（CPU 密集型 vs I/O 密集型）隔离的线程池。

周期性采集 /proc/[pid]/task/[tid]/stat 的 utime、stime 增量（换算毫秒公式为 time * 1000 / HZ）。线程销毁后对应 /proc 目录随之删除，对于生命周期极短、两次采样间已经销毁的瞬时线程，单独看 /proc 会漏掉，需要把采样窗口缩短并与线程创建 Hook 关联起来。

---

*参考*  

https://developer.android.google.cn/topic/performance/threads?hl=zh-cn
https://developer.android.google.cn/reference/java/lang/Thread.State
https://android.googlesource.com/platform/art/+/master/runtime/thread.cc
https://blog.csdn.net/g984160547/article/details/163178920
https://developer.aliyun.com/article/1769502
https://cloud.tencent.com/developer/article/1064396