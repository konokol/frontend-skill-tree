# 线程池

## 使用线程池的原因

- 降低资源消耗。通过复用已存在的线程和降低线程关闭的次数来尽可能降低系统性能损耗；
- 提高响应速度。通过复用线程，省去创建线程的过程，因此整体上提升了系统的响应速度；
- 提高线程的可管理性。线程是稀缺资源，如果无限制的创建，不仅会消耗系统资源，还会降低系统的稳定性，因此，需要使用线程池来管理线程。

## 线程池的基本使用

1、使用JDK自带的线程池

```Java
ExecutorService service = Excutors.newFixedThreadPool(nThreads);
service.submit(() -> { ... });
```

2、自定义线程池

```Java
ExecutorService service = new ThreadPoolExecutor(
                                corePoolSize,
                                maximumPoolSize,
                                keepAliveTime,
                                TimeUnit.SECONDS,
                                workQueue,
                                threadFactory,
                                handler
                                );
service.submit(() -> { ... });
```

## 线程池的工作原理

### 创建线程池的核心参数

- `int corePoolSize`，核心线程数，需要大于0；
- `int maximumPoolSize`，最大线程数，需要大于0；
- `long keepAliveTime`，线程存活的时间；
- `TimeUnit unit`，时间单位，从纳秒到天，非空；
- `BlockingQueue<Runnable> workQueue`，等待队列，非空；
- `ThreadFactory threadFactory`，创建线程的工厂方法，非空；
- `RejectedExecutionHandler handler`，执行拒绝策略时的处理器，非空。

### 各参数意义

- corePoolSize（核心线程数）  
  向线程池提交一个任务（Runnable / Callable）时，如果当前池中运行的线程数小于 corePoolSize，即使存在空闲的核心线程，也会直接创建新的核心线程（通过 threadFactory.newThread() 创建）来执行该任务。当线程数达到 corePoolSize 后，后续新提交的任务会进入 workQueue 排队（核心线程默认会一直存活，除非设置了 allowCoreThreadTimeOut(true)）。

- workQueue（阻塞等待队列）  
  当池中线程数已经达到 corePoolSize 时，新提交的任务不会直接创建非核心线程，而是优先放入 workQueue 等待。池中空闲的工作线程会主动循环从该队列中拉取（take / poll）任务执行。

- maximumPoolSize（最大线程数）  
  只有当池中线程数已达到 corePoolSize，并且 workQueue 已经放满（入队失败）时，线程池才会检查当前总线程数是否小于 maximumPoolSize：若小于，则创建新的非核心线程来立即执行当前新提交的任务；若已达到 maximumPoolSize，则触发拒绝策略。（注：如果 workQueue 使用的是无界队列，队列永远不会满，此参数将彻底失效。）

- keepAliveTime 与 unit（非核心线程空闲存活时间及单位）  
  当池中总线程数超过 corePoolSize 时，多出来的非核心线程在空闲时间超过 keepAliveTime（时间单位由 unit 指定，如 TimeUnit.SECONDS）后会被自动销毁回收，直到线程数收缩回 corePoolSize。

- threadFactory（线程工厂）  
  用于创建新线程的工厂接口，可以统一自定义线程名称（极利于线上排查 CPU 飙高或死锁堆栈）、线程组、守护线程属性（daemon）以及线程优先级等。

- rejectedExecutionHandler（拒绝策略）  
  当工作队列已满且池中总线程数已达到 maximumPoolSize（或者线程池已处于 SHUTDOWN 等非运行状态）时，新提交的任务会交给 RejectedExecutionHandler 处理（回调参数为当前被拒的 Runnable r 和 ThreadPoolExecutor executor）。JDK 默认内置了 4 种策略：  
    1. ThreadPoolExecutor.AbortPolicy（默认策略）：直接拒绝执行任务，并抛出 RejectedExecutionException 运行时异常；
    2. ThreadPoolExecutor.DiscardPolicy：静默丢弃当前新提交的任务，不抛出任何异常；
    3. ThreadPoolExecutor.DiscardOldestPolicy：丢弃 workQueue 队头排队最久的未执行任务，然后重新尝试提交当前任务（若线程池已关闭，则直接丢弃）；
    4. ThreadPoolExecutor.CallerRunsPolicy：由提交任务的调用者所在线程（如 main 线程）同步执行该任务（起到负反馈限流降级作用；若线程池已关闭，则直接丢弃任务）。

## JDK常用的线程池

Excutors中有几个静态方法newXXXPool，用来创建线程池:

|   线程池方法                     | corePoolSize | maximumPoolSize   |   workQueue      | keepAliveTime | rejectedExecutionHandler  |
| :------------------------------| :            | :                 | :----------------| :             |:-------------------------- |
|newCachedThreadPool             |      0       | Integer.MAX_VALUE | SynchronousQueue |      60s      |   AbortPolicy              |
|newSingleThreadScheduledExecutor|      1       | Integer.MAX_VALUE | DelayedWorkQueue |     10min     |   AbortPolicy              |
|newScheduledThreadPool          |     参数传入  | Integer.MAX_VALUE | DelayedWorkQueue |     10min     |   AbortPolicy              |
|newSingleThreadExecutor         |      1       | 1                 | LinkedBlockingQueue |     0min   |   AbortPolicy             |
|newFixedThreadPool              |     参数传入   | 参数传入           | LinkedBlockingQueue |     0min   |   AbortPolicy             |

- **newCachedThreadPool** 该线程池无限大，只要不存在空闲线程，可以一直创建新线程。适用执行大量短生命周期异步小任务、突发并发但执行极快的场景。
- **newSingleThreadScheduledExecutor**，只有一个线程，周期性执行任务。适用于需要保证所有任务按提交顺序（FIFO）严格串行执行的场景。
- **newScheduledThreadPool**，周期性执行任务，核心线程数可以通过参数指定。
- **newSingleThreadExecutor**，单线程的线程池，所有任务都是串行执行。
- **newFixedThreadPool**，大小固定，即限定最大并发数，超过这个数量，会排队执行。适用于负载较重、任务耗时稳定、需要严格限制最大并发线程数的场景。
- **newWorkStealingPool**（JDK 8+），使用ForkJoinPool（非ThreadPoolExecutor），并发数为处理器的数量。每个线程维护独立双端队列，空闲线程会从其他繁忙线程队列尾部“窃取”任务。
- **newVirtualThreadPerTaskExecutor** (JDK 21+)，不池化复用线程，而是为每个提交的任务创建一个全新的轻量级虚拟线程（Virtual Thread），底层由少量平台线程（载体线程）通过 M:N 调度运行。适用于高并发 I/O 密集型任务（如大量网络请求、数据库查询），可彻底摆脱传统线程池调优线程数的烦恼。

## 线程池参数配置最佳实践

CPU密集型任务，限制线程的数量，一般核心线程数设置为CPU的核数加一，减少上下文切换；

IO密集型，由于IO的速度远低于CPU速度，可以多配置线程，一盘核心线程数设置为 2N 或者 N*(1 + 等待时间)，提升CPU的利用率。

---
*参考*  
[1][java线程池使用最全详解](https://blog.csdn.net/qq_40093255/article/details/116990431)