# 协程进阶

## 协程的底层实现

**编译器层面（kotlin-stdlib）**  

- CPS 变换：自动追加隐藏参数 `Continuation<T>`，返回值改写为 `Any?` 兼容结果与 `COROUTINE_SUSPENDED` 挂起标记。
- 状态机生成：生成 `ContinuationImpl` 子类，通过 `label` 字段与 `switch` 切分挂起点，跨挂起点局部变量提升为堆对象成员变量。

**协程库层面（kotlinx.coroutines）**  

- JobSupport 无锁状态机：仅靠单个原子引用 `_state` + CAS 自旋，同时维护生命周期状态与父子双向链表（`NodeList`）。
- 调度器拦截链路：`ContinuationInterceptor` 将续体包装为 `DispatchedContinuation`，通过 `dispatch()` 投递至 `CoroutineScheduler`（工作窃取线程池）或主线程队列；IO 与 Default 共享底层线程池。
- 上下文与作用域切换：`CombinedContext` 左偏链表与拦截器置尾优化（O(1) 查找）；withContext 通过 DispatchedCoroutine 实现去程与回程双向线程切换。

## 线程安全

**传统锁的致命缺陷**  

在 suspend 函数中严禁使用 `synchronized` 或 `ReentrantLock`（阻塞物理线程且无法跨越挂起点，极易引发死锁或线程池饥饿）。

**协程专用同步原语**  

- Mutex（互斥锁）：通过 `mutex.withLock { ... }` 实现非阻塞挂起式加锁，适合防止并发缓存击穿或 Token 重复刷新。注意是不可重入的。
- Semaphore（信号量）：通过 `semaphore.withPermit { ... }` 控制异步任务的最大并发度。

**状态隔离与无锁并发**  

- 单线程限制（Thread Confinement）：利用 Dispatchers.IO.limitedParallelism(1) 将共享状态的所有读写收敛到单一逻辑线程中串行执行。
- Actor 模型（Channel 串行化）：将状态封装在协程内部，外部通过 Channel 发送指令消息串行修改状态，彻底消除共享可变状态。
- 原子操作：轻量计数器或引用更新使用 AtomicInteger / AtomicReference（或 kotlinx.atomicfu）。
- ThreadLocal 跨线程安全：使用 threadLocal.asContextElement()（底层 ThreadContextElement），保证协程挂起切线程时自动同步与还原线程本地变量。

## 和Java的互操作性

### Java 调用 Kotlin 挂起函数

Java 无法直接调用 Kotlin 的挂起函数，需要进行桥接。

- `future { ... }` 桥接（推荐异步方案）：引入 `kotlinx-coroutines-jdk8`，将挂起函数包装为 Java 标准的 `CompletableFuture<T>` 返回，支持 Java 侧链式回调与取消联动。
- `runBlocking { ... }` 桥接（同步阻塞方案）：仅限 Java 后台工作线程或单元测试入口使用，严禁在主线程调用。
- 暴露传统回调接口：在 Kotlin 侧启动协程后，通过 onSuccess / onError 接口回调通知 Java 层。

### Kotlin 协程调用 Java 异步代码

- Java CompletableFuture 转挂起：引入 kotlinx-coroutines-jdk8，直接调用 future.await() 挂起等待结果（且协程取消时会自动取消底层 CompletableFuture）。
- Java 回调转挂起/流：一次性回调使用 `suspendCancellableCoroutine`，多次事件监听使用 `callbackFlow`。
- 跨语言线程上下文兼容：
    - 对接依赖 `ThreadLocal` 的老牌 Java 框架（如 SLF4J MDC 日志追踪、Spring Security 上下文）时，通过 asContextElement() 或 MDCContext() 实现无缝双向传递。
