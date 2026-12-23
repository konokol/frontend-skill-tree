# 线程

## 实现多线程线程的方法

1. 直接new Thread()，重写run方法，调用start()执行；
2. 实现Runnable接口，传入到Thread的构造方法中，调用Thread.start，或者使用 ExecutorService.submit(runnbale) 提交到线程池；
3. 实现Callable接口，ExecutorService.submit(callable) 提交到线程池，线程池内部会包装成FutureTask。

这几种方式本质上都是通过 Thread 类的 start 方法实现的多线程。

## 线程的优先级

Java中线程优先级默认有3个，MIN_PRIORITY(1)、NORMAL_PRIORITY(5)、MAX_PRIORITY(10)，新创建线程时，优先级继承自父线程(即创建线程对象的当前线程Thread.currentThread())，默认的优先级是NORMAL_PRIORITY。设置线程的优先级的数值必须在1~10之间，优先级更高的线程会有更大的几率被调度(实际Thread.priority没有与操作系统的优先级关联)，但是高优先级的线程并不一定会被低优先级的线程先调度，这取决于操作系统对线程调度的实现。

Android中，设置线程优先级有2种方式：

- Thread.setPriority(int)，Java中的方法，没有与操作系统的优先级关联；
- Process.setThreadPiority(int)，Android原生的方法，直接修改操作系统线程的nice值；

Process.setThreadPiority(int)是一个native方法，通过修改Linux原生线程的nice值来确定线程的优先级，取值在-20~19(Linux原生的nice值为-20~19)，数值越小优先级越高，必须在目标线程内部调用才有效。Android中线程默认的优先级是0，和用户交互的线程优先级是-2。

## 线程的状态

- NEW 新创建的线程，还未开始执行
- RUNNABLE 运行态，在JVM中正处于运行状态，或者是已经就绪等待运行；
- BLOCKED 阻塞状态，在等待监视器锁(monitor lock)，调用wait之后，等代码进入synchronized或者锁代码块中；
- WAITING 等待状态，等待另一个线程执行操作，调用Object.wait、Thread.join、LockSupport.park都能进入这种状态
- TIMED_WAITING 等待超时，和WAITING类似，但是有超时时间，除了带超时参数调用上面的3个方法外，调用Thread.sleep、LockSupport.parkNano、LockSupport.parkUtil也会进入这种状态
- TERMINATED 终态，运行结束

## 线程阻塞

线程阻塞主要源于等待锁资源、主动休眠/挂起、等待异步结果/协作信号，以及同步 I/O 操作，在线程状态上通常对应 BLOCKED、WAITING 或 TIMED_WAITING（部分系统调用在 JVM 层面仍显示为 RUNNABLE）。

**1、锁与同步原语竞争**：

- synchronized 抢锁失败：线程在进入同步代码块/方法时发现锁已被占用，进入 BLOCKED 状态，直到持有锁的线程释放。
- JUC 显式锁与同步器：调用 ReentrantLock.lock()、Semaphore.acquire()、CountDownLatch.await()、CyclicBarrier.await() 等，底层通常依赖 AQS（LockSupport.park()）挂起线程，进入 WAITING 或 TIMED_WAITING。

**2、线程自身调度与等待唤醒**：

- Thread.sleep(long millis)：让当前线程休眠指定时间，不会释放已持有的锁，进入 TIMED_WAITING。
- Object.wait() / Condition.await()：释放当前持有的锁，进入等待队列，直到其他线程调用 notify() / notifyAll() 或 signal() / signalAll() 唤醒（WAITING 或 TIMED_WAITING）。
- Thread.join()：当前线程等待目标线程执行完毕后再继续（底层基于 wait() 实现）。
- LockSupport.park() / parkNanos()：JUC 并发工具最底层的挂起原语，直接阻塞当前线程直到收到 unpark() 许可或被中断。

**3、异步结果获取与阻塞队列**：

- Future.get() / CompletableFuture.get()：任务尚未完成时，调用线程会一直阻塞直到拿到结果、抛异常或超时。
- BlockingQueue 存取元素：队列满时调用 put()，或队列空时调用 take()，线程会挂起等待条件满足。

**4. 阻塞式 I/O 与网络操作**：

- 传统 BIO 读写：如 InputStream.read()、Socket.accept()、ServerSocket 等待连接或对端数据，在内核数据就绪前线程一直挂起（注意：在 JVM 的 Thread.State 中，传统 Socket/文件 I/O 阻塞通常仍显示为 RUNNABLE，因为 JVM 认为它正在等待操作系统资源）。
- NIO 阻塞模式：Selector.select() 在未设置超时且没有就绪事件时，也会阻塞当前线程。

## 线程停止

推荐使用标志来标记线程结束，让线程自行执行完run方法。

调用stop()方法也可以结束线程，这种方式是通过抛出一个ThreadDeath的错误来结束线程，会使线程持有的锁全部释放，有可能造成状态不一致，出现一些异常的行为，因此不建议使用，从Java 1.2开始，这个方式被弃用了。同样和stop配合使用的suspend()和resume()方法也被弃用了。

interrupted()方法，只是给线程增加一个中断的状态，并不会真正停止线程的运行。如果线程调用了wait、join、sleep等方法，会抛出一个InterruptedException同时清空中断的标识。

## 守护线程

JVM中的线程分为守护线程和用户线程。当进程中不存在任何用户进程后，守护线程会被自动销毁。常见的守护线程时垃圾回收线程。

通过设置thread.setDaemon(true)设置一个线程为守护线程。

## 实战

**1、T1、T2、T3三个线程，如何让线程串行执行?**

⭐⭐⭐⭐⭐ 性能优秀（低 CPU、低唤醒开销，推荐）

- CountDownLatch，设置 2 个锁表示 t2 和 t3 等待的线程数，按顺序执行完之调用 countDown；
- Semaphore，创建两个许可为 0 的信号量，t2和t3 执行前先 acquire()，t1和t2执行完之后，调用下一个线程等待条件的 release()；
- ReentrantLock + Condition，一个 lock，多 condition 分别代表每个线程执行完，依次记录等待关系，精确唤醒；
- 单线程池，Executors.newSingleThreadExecutor()；

⭐⭐⭐⭐ 性能良好（可用，少量额外开销或需要理解语义）

- synchronized + wait()/notifyAll()，用一个 state 字段表示当前已经执行的阶段，把方法整体放在锁种，批次唤醒；
- synchronized + 两个lock，用 state 标记状态，线程执行前获取锁并通过 wait() 自旋等待，结束后获取下一个线程的锁更新状态；
- BlockingQueue，创建容量为 1 的阻塞队列，t2和t3执行调用take()等待，t1和t2执行完之后，调用下一个线程队列的 offer() 放一个元素；
- CompletableFuture，两个变量标记每个线程是否结束，complete()标记结束，join()表示等待；
- CompletableFuture.runAsync(t1).thenRun(t2).thenRun(t3).join()；
- CyclicBarrier，两个变量，构造函数传 2，t1和t2共享一个，t2和t3共享一个，方法调用前后都await()；
- Thread.join()，join 之后等待对应线程执行完之后才继续；
- Android 特有，HandlerThread.getThreadExecutor().execute(runnable)；

⭐⭐ 性能较差（自旋空转，CPU 占用高，不推荐生产使用）

- volatile + 自旋，用 state 记录执行的状态，如果状态不对，在循环等待状态，并调用 Thread.yield() 释放当前 CPU 的控制权；
- AtomicBoolean，两个变量标记线程是否结束，不满足条件调用 Thread.yield() 释放当前 CPU 的控制权，执行结束调用 set()更改状态；
- AtomicInteger，一个变量记录线程执行状态，不满足条件调用 Thread.yield() 释放当前 CPU 的控制权，执行结束调用 compareAndSet()/incrementAndGet()更改状态；
