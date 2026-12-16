# 消息机制

## 基本用法

1、通过自定义 Handler，重写 handleMessage 方法，根据 message 来处理消息。

```Java
private class MyHandler extends Handler {

    private WeakReference<Context> contextRef;

    @Override
    public void handleMessage(Message message) {
        // 处理消息
        if (message.what == 1) {
            Context context = contextRef.get();
            // ...
        }
    }
}

// 在 Android 11（API 30）及之后，无参构造方法被废弃，要求传入 Looper
Handler handler = new MyHandler();
Message message = Message.obtain(handler, 1);
handler.sendMessage(message);
```

2、直接通过 `Handler.post(runnable)` 来处理消息。

```Java
Handler handler = new Handler(Looper.mainLooper());
handler.post(() -> {
    // ...
});
```

**避坑指南**：

1. Handler 容易造成内存泄漏，自定义的 Handler 引用 Context 相关的对象时，要用弱引用；
2. Android 11（API 30）及之后，Handler 无参构造方法被废弃，要求显示传入 Looper

## 相关概念

Handler 相关的核心类有4个，Handler，Looper，Message，MessageQueue。

消息机制是一个生产者-消费者模型，任意线程（生产者）通过 Handler 发送消息，将 Message 放到 MessageQueue 中，目标线程（消费者）通过 Looper 循环，不断从 MessageQueue 中取 Message，然后通过 `Message.target.dispatchMessage()` 分发消息，回调到 `Handler.handleMessage()` 处理业务逻辑。

- **Message**  
Message 是消息队列的节点。实现了 Parcelable 接口，可以被序列化。Message 用 `int what`、`int arg1`、`int arg2`、`Bundle data` 和 `Object obj`、`Runnable callback` 来保存数据，`long when` 标记消息执行的时间。还有一个 `Handler target` 用来关联 Message 和 Handler。  
Message 使用了对象池，上限50个，获取 Message对象可以直接使用 `Message.obtain()` 以及它的各种重载方法。

- **Handler**  
Handler 是业务直接使用，发送消息和处理消息的入口。Handler 持有 Looper 和 MessageQueue 实例的引用。每个线程可以创建多个 Handler 对象。  
业务通过 `post/sendMessage` 发送消息，通过 `dispatchMessage` 处理消息，`handler.post(Runnable)` 中的 Runable 会放到 Message.callback，且优先级更高。  

- **Looper**  
Looper 负责实现消息循环。Looper 持有 MessageQueue 和当前线程 Thread 的实例，此外还有主线程 Looper 的静态实例引用 `sMainLooper`。Looper 构造方法中会初始化 MessageQueue，把当前 Thread 的引用指向当前线程。
每个线程只能有一个 Looper，通过 `static final ThreadLocal<Looper> sThreadLocal` 实现线程隔离，静态的 sThreadLocal 可以从每个线程中获取当前线程的 Looper。  
`Looper.loop()` 开启消息循环，子线程需手动 prepare() + loop()，主线程在 ActivityThread.main() 自动开启。

- **MessageQueue**  
消息队列，只负责插入消息和读取消息。底层数据结构是一个单向链表，Message 作为节点，Handler 发送的消息最终都会进入消息队列，按照 Message.when 升序排序。

## 工作机制

消息循环的工作机制可以总结为在 Looper 的消息循环中，等待从 MessageQueue 读取消息，Handler 发送消息后进入 MessageQueue，Looper 循环中取到消息后交给 Handler 处理。

![Handler工作机制](../../../img/android-basic-handler.jpeg)

**1.发送消息**：  

Handler 中无论是 `post(runnable)` 还是 `sendMessage(msg)`，最终都进入到 `sendMessageAtTime(msg, when)`，进而调用到 `MessageQueue.enqueueMessage(msg, when)`，将消息插入到队列中。如果队列原本为空、或者新消息插入队头且线程正处于阻塞状态时，会触发 nativeWake() 唤醒 `MessageQueue.next()`。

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

    boolean enqueueMessage(Message msg, long when) {
        ...

        synchronized (this) {
            ...
            
            if (needWake) {
                // Native唤醒
                nativeWake(mPtr);
            }
        }
        return true;
    }
}
```

</details>

**2.消息循环**：

消息循环的核心流程在 `Looper.loop()` 中，这是一个死循环，一般情况下不会退出。loop 方法中先通过 `myLooper()` 的静态方法获取当前线程的 Looper 实例，如果为空则抛一个异常。

`Looper.prepare()`（主线程是Looper.prepareMainLooper()）用来实例化 Looper对象，且每个线程只能调用一次，否则抛异常。prepare 将创建的 Looper实例存到 sThreadLocal 中，保证了每个线程只能有唯一一个 Looper 实例。也就是说，需要在哪个线程上开启消息循环，就在对应的线程上调用 Looper.prepare()。

主线程 Looper 的实例化和开启循环是在 `ActivityThread.main()` 中调用的，子线程如果需要开启循环，需要手动调用 `Looper.prepare()` 和 `Looper.loop()`，顺序不能颠倒。

之后调用 `loopOnce()` 不断通过 `mQueue.next()` 从消息队列中取出消息来进行处理。

<details>
<summary>Looper.java</summary>

```java
public final class Looper {
    ...
    public static void loop() {
        final Looper me = myLooper();

        if (me == null) {
            throw new RuntimeException("No Looper; Looper.prepare() wasn't called on this thread.");
        }
        ...
        for (;;) {
            if (!loopOnce(me, ident, thresholdOverride)) {
                return;
            }
        }
    }
}
```

</details>

**消息队列**：

取消息：`MessageQueue.next()` 中也是一个循环，进入循环后会通过 `nativePollOnce(ptr, nextPollTimeoutMillis)` 非阻塞等待并释放 CPU 资源，等有消息入队之后，这里被唤醒取出消息返回给 Looper 处理，回调到 Handler。

插消息：`MessageQueue.enqueueMessage(msg, when)` 消息入队，这里根据 when 升序对消息排序，插入到指定位置，之后通过 `nativeWake(mPtr)` 唤醒 `next()` 循环中的等待。

插消息和读消息通过一个 `synchronized (this) { ... }` 对象锁来保证读写的同步。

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

    @UnsupportedAppUsage
    Message next() {
        ...
        // 1. 死循环
        for (;;) {
            
            // 2.非阻塞等待
            nativePollOnce(ptr, nextPollTimeoutMillis);

            synchronized (this) {
                // 3. 同步获取消息
                ...
            }
            ...
        }
    }
}
```

</details>

**3.分发消息**：

`MessageQueue.next()` 中取到消息后，在 `Looper.loopOnce()` 中通过 `msg.target` 拿到 Handler 对象，调用 `Handler.dispatchMessage()` 来分发消息给业务。

```java
public class Handler {
    ...
    /**
     * Handle system messages here.
     */
    public void dispatchMessage(@NonNull Message msg) {
        if (msg.callback != null) {
            handleCallback(msg);
        } else {
            if (mCallback != null) {
                if (mCallback.handleMessage(msg)) {
                    return;
                }
            }
            handleMessage(msg);
        }
    }
}
```

## 常见问题解答

**1、Handler为什么会造成内存泄漏？如何解决？**

引用链 `static Looper.sThreadLocal`（主线程 GC Root） → Looper → MessageQueue → Message → target（Handler） → Context，静态的 Looper 生命周期与线程一致，Context 生命周期结束后，引用链存在导致 Context 无法被回收。使用弱引用可以解决。

**2、每个线程可以持有几个 Handler、几个 Looper？**

一个线程可以有多个 Handler，只能有一个 Looper。

**3、Handler 怎么实现线程切换的？**

共享内存通信（多线程共享同一个进程的堆内存空间），子线程持有主线程的 Handler 引用，调用 sendMessage() 将 Message 写入主线程 Looper 绑定的 MessageQueue 中；随后主线程在自己的 Looper.loop() 循环中从该 MessageQueue 取出消息并回调 dispatchMessage()，从而完成了代码执行环境从子线程到主线程的切换。

**4、MessageQueue 中是如何保证线程安全的？**

`synchronized (this)` 内置对象锁。enqueueMessage()（入队）、next()（出队）、removeMessages()（移除）及 quit()（退出）内部均使用 `synchronized (this)` 加锁。

Android 17（API 37）对此组件进行了重大更新：引入了名为 DeliQueue 的无锁实现。插入消息时，使用基于 CAS 的无锁栈快速入栈，取消息时，将栈中的节点转移到维护在单线程本地的最小堆中。

**5、为什么 Looper.loop() 的死循环不会导致主线程卡死（ANR）？**

区分概念：死循环 ≠ 卡死，Looper.loop() 的死循环是为了让主线程保持存活，随时等待并响应用户的点击、绘制等事件；如果循环退出，App 进程也就随之结束了。ANR 的直接原因是某一条消息本身的处理逻辑耗时过长，而不是循环体本身。

休眠机制：当 MessageQueue 中没有消息（或未到执行时间）时，next() 会调用 Native 层的 nativePollOnce()，最终通过 Linux 的 epoll_wait 使主线程进入阻塞休眠状态并释放 CPU 资源，不会空转消耗性能；直到有新消息入队触发 nativeWake() 才被唤醒。

**6、基于 Handler 机制，可以做哪些事情？**

- 实现主线程永不崩溃的的 App：`MainHandler.post` 一个死循环的 Runnable，主动调用 `Lopper.loop()`，并捕获异常；或者 Thread.setDefaultUncaughtExceptionHandler 捕获主线程异常后，重新调用一次 Looper.loop() 接管后续主线程消息循环。
- 监控主线程消息与卡顿（ANR 预警）：Looper.getMainLooper().setMessageLogging(Printer)，监听 Looper.loopOnce() 分发消息前后打印的 >>>>> Dispatching 和 <<<<< Finished 日志，计算单条消息执行耗时，超过阈值（如 100ms）即抓取主线程堆栈上报卡顿（BlockCanary 核心原理）
- 结合 IdleHandler 做启动优化：在首帧渲染完成、主线程空闲时延迟初始化非核心第三方 SDK 或预加载数据。

**7、子线程中可以直接 new Handler() 吗？需要注意什么？**

不行，Handler 的构造方法中会调用 `Looper.myLooper()`，会检查当前线程的 Looper，为空抛异常。必须先调用 `Looper.prepare()`，如果要处理消息，还需要调用 `Looper.loop()`，同时 `Looper.loop()` 是个死循环，最好放在 run() 方法的最后，建议直接使用 HandlerThread。

**8、Handler.post(Runnable) 会开启新线程吗？**

不会。Runnable 在这里仅仅是一个普通的接口对象（回调任务），它会被赋值给 Message.callback 字段塞进消息队列，最终依然运行在 Handler 所绑定的 Looper 所在线程中。

**9、sendMessageDelayed() 延迟发送消息，时间一定是精准的吗？**

不完全精准。MessageQueue 底层基于 SystemClock.uptimeMillis()（系统开机时间，不含深度休眠时间）按时间排序，它只能保证消息不会提前执行；但如果队列前面有耗时消息阻塞了主线程，后续延迟消息的实际执行时间就会被推迟。

**10. 为什么 Android 11（API 30）开始废弃了无参构造 new Handler()？**

无参构造会隐式绑定当前线程的 Looper。如果代码意外在没有准备 Looper 的子线程执行，会直接崩溃；或者开发者误以为它绑定的是主线程，导致逻辑错乱。官方要求显式传入 Looper（如 new Handler(Looper.getMainLooper())）以消除歧义。

## 同步消息与异步消息

## 同步屏障

消息处理时先判断此消息是否为屏障消息，如果是屏障消息，则去循环遍历，直到寻找到异步消息为止。通过这种方式跳过了普通消息，直接执行异步消息。也就是说同步屏障为handler消息机制提供了一种优先级策略，异步消息的优先级要高于同步消息。

## IdelHandler

## native方法

Message的构造方法。

Looper的loop方法中调用MessageQueue.next取下一条消息，调用nativePollOnce

## epoll机制

epoll是Linux内核提供的一种I/O多路复用机制，用于监听文件描述符的变化。

核心机制跟3个系统调用有关：

- epoll_create 创建epoll实例，返回fd对象
- epoll_ctl 向epoll实例注册、修改、删除需要监控的fd
- epoll_wait 阻塞等待注册注册的fd发生事件

## (黑科技)保证APP永远不会Crash

`MainHandler.post` 一个死循环的 Runnable，主动调用 Lopper.loop()，并把它的异常捕获了。

---

*参考*  

[Handler原理解析，玩转同步屏障](https://juejin.cn/post/7342420969879175219?searchId=20240530235309A0B8DB497A314390ADB0)  
[深入了解：Android 17 的无锁 MessageQueue](https://developer.android.google.cn/blog/posts/under-the-hood-android-17-lock-free-message-queue?hl=zh-cn)  
