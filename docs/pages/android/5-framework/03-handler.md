# 消息机制

消息机制（Handler / Looper / MessageQueue）：Native 层 epoll 阻塞唤醒机制、同步屏障（SyncBarrier）与异步消息。

## ThreadLocal 底层原理

❌ 错误认知： ThreadLocal 内部维护了一个 `Map<Thread, Looper>`。  
✅ 真正原理： 在 JDK / Android 源码中，真正存储数据的是每个 Thread 对象自己内部维护的 ThreadLocalMap：

- Thread：内部持有成员变量 `ThreadLocal.ThreadLocalMap threadLocals`。
- ThreadLocalMap：内部是一个 `Entry[] table` 数组。
- Entry：继承自 `WeakReference<ThreadLocal<?>>`，Key 是 ThreadLocal 实例的弱引用，Value 才是线程隔离的数据（即 Looper 对象）。

**哈希冲突**：HashMap 解决哈希冲突用的是数组+链表（拉链法），但 ThreadLocalMap 采用的是线性探测法（开放地址法）——如果当前槽位被占用，就顺着数组下标往后找空位。原因是每个线程里创建的 ThreadLocal 变量通常很少，用数组直接存储更省内存，且缓存局部性更好。

**内存泄漏防护**：Entry 的 Key 设为弱引用，是为了当外部不再持有 ThreadLocal 强引用时，GC 能正常回收 ThreadLocal 对象，此时 Entry 的 key 变为 null（即脏 Entry）。ThreadLocalMap 在每次调用 get()、set()、remove() 时，都会顺带扫描并清理这些 key == null 的脏 Entry，将 Value 置为 null 以防止内存泄漏。

## Message 全局对象池

在 Android 运行期间，系统每秒会产生和销毁成百上千条 Message。如果每次都通过 new Message() 分配内存，会频繁触发 GC（垃圾回收）导致界面卡顿。因此，Message 采用了享元模式（对象池复用）。

Message 内部通过静态变量维护了一个无头节点的单向链表作为对象池，最大容量硬编码为 50。

复用（obtain）时，取头节点对象，并将头节点更新；回收（recycleUnchecked）时，将业务字段清空，头插法放回对象池（未满 50 个才回收）。

复用和回收都使用了 `sPoolSync` 锁，因为多线程场景下任意线程都可能调用 Message.obtain() 获取对象，而目标 Looper 线程在消息执行完毕后会自动调用 recycleUnchecked() 回收对象，存在多线程并发读写链表头指针的竞争。

## 消息优先级调度

默认情况下，所有发往 MessageQueue 的消息都是同步消息，严格按照执行时间戳 when 排队。但在 UI 渲染等场景下，屏幕刷新信号（VSync）必须拥有最高优先级，绝不能被前面的普通业务逻辑阻塞。为此，Android 引入了同步屏障（SyncBarrier）与异步消息（Asynchronous Message）。

### 同步消息 vs 异步消息 vs 同步屏障

1. **普通消息（同步消息）**：默认消息，msg.target 指向发送它的 Handler，msg.isAsynchronous() 为 false。
2. **异步消息**：通过 msg.setAsynchronous(true) 或使用 Handler.createAsync(Looper) 发送的消息，msg.target 同样指向 Handler，但异步标记位为 true。
3. **同步屏障（SyncBarrier）**：一种特殊的“占位节点”，通过 MessageQueue.postSyncBarrier() 插入队列。它的唯一识别特征是 msg.target == null（普通消息入队时会校验 target 不能为空，因此只有系统内部能插入同步屏障。

### MessageQueue.next() 处理消息逻辑

当 MessageQueue.next() 从链表头部取消息时，如果发现队头节点的 msg.target == null（遇到同步屏障）：

- 它会跳过后面所有的普通同步消息（即使这些普通消息的 when 已经到期）。
- 沿着 next 指针向后遍历，专门寻找第一条 msg.isAsynchronous() == true 的异步消息。
- 如果找到到期的异步消息，立即取出执行；如果异步消息还没到时间或不存在，就继续休眠等待，普通消息全部被“屏障”挡在后面，直到调用 removeSyncBarrier(token) 移除屏障。

### Framework 实战

**ViewRootImpl 如何保障 UI 渲染？**

在界面刷新（requestLayout() / invalidate()）时，ViewRootImpl 会执行以下经典联动：

1. 调用 mHandler.getLooper().getQueue().postSyncBarrier() 插入同步屏障，记录返回的 mTraversalBarrier 令牌。
2. 向 Choreographer 注册下一帧的 VSync 回调。
3. 当硬件底层发出 VSync 信号时，Choreographer 通过内部的异步 Handler（FrameHandler）发送一条异步消息（执行 doTraversal() 测量、布局、绘制）。
4. 由于同步屏障的存在，这条绘制消息无视队列中积压的普通消息，第一时间被主线程执行；执行开始时立即调用 removeSyncBarrier(mTraversalBarrier) 撤销屏障，恢复普通消息的正常调度

## IdleHandler

当主线程处理完所有的到期消息，准备进入休眠之前，如果有些不紧急、但又需要在主线程执行的任务，就可以交给 IdleHandler。

### 触发时机

在 MessageQueue.next() 的循环中，当发现队列为空，或者队头消息的执行时间 when > now（还没到执行时间）时，线程并不会立刻陷入内核休眠，而是先检查 mIdleHandlers 列表：

<details>
<summary>MessageQueue.next()</summary>

```java
// MessageQueue.next() 片段
if (pendingIdleHandlerCount < 0
        && (mMessages == null || now < mMessages.when)) {
    pendingIdleHandlerCount = mIdleHandlers.size();
}
if (pendingIdleHandlerCount <= 0) {
    // 确实没有空闲任务，准备进入下一轮 nativePollOnce 阻塞休眠
    mBlocked = true;
    continue;
}
// 拷贝到临时数组 mPendingIdleHandlers 中逐个执行
for (int i = 0; i < pendingIdleHandlerCount; i++) {
    final IdleHandler idler = mPendingIdleHandlers[i];
    mPendingIdleHandlers[i] = null; // 释放引用
    boolean keep = false;
    try {
        keep = idler.queueIdle();   // 执行回调！
    } catch (Throwable t) { ... }

    if (!keep) {
        synchronized (this) {
            mIdleHandlers.remove(idler); // 返回 false 则执行一次后自动移除
        }
    }
}
```

</details>

queueIdle() 的返回值决定了它的生命周期——返回 false 表示一次性任务，执行完即自动注销；返回 true 表示常驻任务，每次消息队列空闲时都会再次触发。

### 经典应用

- ActivityThread.GcIdler：Android 系统在主线程空闲时，利用 IdleHandler 触发低优先级的垃圾回收，避免在界面动画或滑动过程中引发 GC 卡顿。
- Activity 生命周期延迟清理：Activity 跳转时，新页面的 onResume() 会先执行；而旧页面的 onStop() 和 onDestroy() 往往被封装在 Idler 中，等新页面渲染完成、主线程进入空闲后再执行，从而大幅提升页面切换速度。
- LeakCanary：利用 IdleHandler 在主线程空闲时触发对象弱引用检测与 Heap Dump 分析。

## 跨层唤醒机制 Linux epoll & eventfd

Java 层的 MessageQueue 在无消息时释放 CPU、有消息时瞬间唤醒，本质是依赖 C++ 层的 Looper.cpp 封装了 Linux 内核的 epoll 多路复用与 eventfd 事件通知机制。

`epoll` 是 Linux 内核提供的一种 I/O 多路复用机制，用于监听文件描述符的变化。核心机制跟3个系统调用有关：

- epoll_create 创建epoll实例，返回fd对象
- epoll_ctl 向epoll实例注册、修改、删除需要监控的fd
- epoll_wait 阻塞等待注册注册的fd发生事件

`eventfd` 是一种轻量级的进程间或线程间事件通知机制，它通过创建一个仅占用单个文件描述符（fd）的内核计数器，使线程或进程能够借助标准 I/O 操作（如 read/write）以及 epoll 多路复用机制高效传递事件信号。

<details>
<summary>MessageQueue.java</summary>

```java
public final class MessageQueue {

    private native static long nativeInit();
    private native static void nativeDestroy(long ptr);
    @UnsupportedAppUsage
    private native void nativePollOnce(long ptr, int timeoutMillis); /*non-static for callbacks*/
    private native static void nativeWake(long ptr);
    private native static boolean nativeIsPolling(long ptr);
    private native static void nativeSetFileDescriptorEvents(long ptr, int fd, int events);
}
```

</details>

### 初始化映射（nativeInit）

当 Java 层创建 MessageQueue 时，构造方法中会调用 `nativeInit()`， 在 Native 层实例化 `NativeMessageQueue` 与 C++ `Looper`：

1. 调用 `eventfd(0, EFD_NONBLOCK | EFD_CLOEXEC)` 创建一个用于进程内线程间通知的文件描述符 mWakeEventFd。
2. 调用 `epoll_create1()` 创建 epoll 实例（mEpollFd），并通过 `epoll_ctl(..., EPOLL_CTL_ADD, mWakeEventFd, ...)` 将 mWakeEventFd 的可读事件注册到 epoll 监听列表。

### 阻塞与唤醒（nativePollOnce & nativeWake）

**阻塞休眠（nativePollOnce）：**

- 队列为空或队头未到时间时，Java 层传入超时时间 timeoutMillis（-1 表示无限期等待，>0 表示精确等待到队头消息触发时间）。
- Native 层调用 `epoll_wait(mEpollFd, eventItems, EPOLL_MAX_EVENTS, timeoutMillis)`。此时内核挂起当前线程，彻底释放 CPU 资源，直到超时或监听的 fd 产生事件。

**跨线程唤醒（nativeWake）：**

- 当其他线程插入新消息且满足唤醒条件（needWake == true）时，调用 nativeWake()。
- Native 层向 mWakeEventFd 写入一个 8 字节整型数字（uint64_t inc = 1）。
- epoll_wait() 瞬间检测到 mWakeEventFd 可读，立即返回并清空计数器，主线程恢复执行。

## FileDescriptor 回调

除了 mWakeEventFd，Native Looper 还支持通过 addFd() 监听任意文件描述符（Java 层对应 MessageQueue.addOnFileDescriptorEventListener）。

典型应用：Android 输入系统（InputDispatcher）正是通过向主线程 Looper 注册 InputChannel（本质是 Socket Pair 文件描述符），从而在屏幕被触摸时直接唤醒主线程分发事件。

## 消息循环的退出

调用 Looper.quit() 或 Looper.quitSafely() 最终都会走到 MessageQueue.quit(boolean safe)，其核心逻辑是清理链表并唤醒线程退出循环。

### 主线程保护

MessageQueue 构造时主线程传入 mQuitAllowed = false，若强行调用 quit 会直接抛出 `IllegalStateException("Main thread not allowed to quit.")`。

## 两种退出的链表处理差异

- quit()（safe = false）：调用 removeAllMessagesLocked()，无差别清空队列中的所有消息（无论是否到期），直接回收。
- quitSafely()（safe = true）：调用 removeAllFutureMessagesLocked()，以当前时间 now 为界，保留已经到期的消息（when <= now）继续执行完，仅清空尚未到期的延迟消息（when > now）。

### 退出循环闭环

将标记位 mQuitting = true 并调用 nativeWake(mPtr) 唤醒处于 epoll_wait 的线程；MessageQueue.next() 检测到 mQuitting == true 且无到期消息后返回 null，外层 Looper.loop() 收到 false 随即跳出 for (;;) 死循环，线程自然结束。

## 重大变更

在最新的 Android 17（API 37）中，Android 对沿用了近二十年的 android.os.MessageQueue 进行了史诗级重构，正式引入了名为 DeliQueue 的全新无锁（Lock-Free）实现，彻底摒弃了旧版中导致主线程与后台线程产生锁争用的全局 synchronized 监视器锁。

**旧版痛点**：MessageQueue 一直依赖单个全局对象锁（synchronized (this)）来同步多线程的入队（enqueueMessage）与主线程的出队（next）操作。当多个后台工作线程并发向主线程 Handler 投递任务时，极易引发严重的锁争用，导致主线程在读取消息渲染 UI 时被后台线程阻塞，进而造成界面卡顿（Jank）和掉帧。

**无锁 MessageQueue（DeliQueue）核心原理**：

针对目标平台为 Android 17（targetSdk >= 37） 的应用，系统默认启用新的无锁并发数据结构：

1. 入队无锁化（Treiber Stack）：多线程并发调用 sendMessage / post 插入消息时，不再加互斥锁，而是使用基于原子操作（CAS）的无锁栈（Treiber Stack）快速完成多线程并发入队。
2. 消费者单线程最小堆（Min-Heap）：主线程（消费者）在提取消息时，将无锁栈中的节点转移并维护在单线程本地的最小堆（Min-Heap）中（替代了原有的单向有序链表），按执行时间 when 高效调度。
3. 逻辑删除（Tombstoning）：在执行 removeMessages 等移除操作时，采用“墓碑标记（Tombstoning）”机制进行安全无锁标记，避免多线程并发修改指针的开销。

**适配指南**：

由于内部数据结构从单链表彻底变为了无锁栈 + 最小堆，任何通过反射或 JNI 获取 MessageQueue 私有字段的代码都会失效。

- MessageQueue.mMessages 恒为 null：为了保持二进制兼容性，Android 17 保留了 mMessages 字段，但在无锁模式下无论队列中是否有待处理消息，该字段始终返回 null。依赖反射遍历 mMessages.next 的卡顿监控库、APM 工具或自定义调度器将无法再获取队列内容。
- 使用官方标准 API 替代反射：在测试或监控场景中，应迁移至 Android 16 引入并在 Android 17 完善的公开 API TestLooperManager 来安全检查队列状态。
- 调试开关：在开发调试阶段，可通过开发者选项或 ADB 命令 `adb am compat disable USE_NEW_MESSAGEQUEUE <package-name>` 临时关闭该特性以排查兼容性问题。

---
*参考*  

frameworks/base/core/java/android/os/MessageQueue.java  
frameworks/base/core/java/android/os/Looper.java  
frameworks/base/core/java/android/os/Message.java  
frameworks/base/core/java/android/os/Handler.java  
frameworks/base/core/jni/android_os_MessageQueue.cpp  
system/core/libutils/Looper.cpp  
[MessageQueue](https://developer.android.google.cn/reference/android/os/MessageQueue)
