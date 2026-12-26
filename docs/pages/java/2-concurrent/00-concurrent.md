# 并发编程

Java并发编程中涉及的概念包括多线程、线程池、同步、锁、并发容器、内存模型等概念。

## 并发编程的基础

并发编程的三要素，也是并发问题的源头：

- **原子性**：一个或多个操作在CPU执行过程中不能被中断，要么都成功要么都失败。由于CPU分时复用的存在，可能存在一个线程中执行一部分指令，另一部分线程中继续执行另一部分指令，导致执行的结果不一致（如 `i++` 复合操作）。
- **有序性**：程序执行的顺序按照代码的先后顺序执行。为了优化代码执行的性能，编译器和处理器会对指令进行重排序，重排序分为3类：
    1. **编译器重排序**：编译器在不改变单线程程序语义的前提下，可以重新安排代码执行的顺序。
    2. **指令级并行的重排序**：现代处理器采用了指令级并行处理技术，将多条指令并行执行，在不存在数据依赖的前提下，处理器可以改变指令执行的顺序。
    3. **内存系统的重排序**：处理器使用缓存和读写缓冲区（Store Buffer / Invalidate Queue），使得加载和存储看上去像是在乱序执行。
- **可见性**：一个线程对共享变量的修改，另一个线程可以立刻看到修改后的值。可见性问题是由CPU的多级缓存机制导致的。

## JVM内存模型(JMM)

Java内存模型（Java Memory Model，简称 JMM）屏蔽了各种硬件和操作系统的内存访问差异，规定了线程与主内存之间的交互规范：

- 所有共享变量都存储在**主内存（Main Memory）**
- 每条线程拥有私有的**工作内存（Working Memory）**
- 线程对变量的所有操作都必须在工作内存中进行，不能直接读写主内存
- 线程只能访问自己工作内存中的数据，线程之间的变量值传递必须通过主内存完成

解决有序性和可见性的直接办法是按需禁用缓存和编译优化，JMM 提供了 **3个关键字（`volatile`、`synchronized`、`final`）** 和 **8个 Happens-Before 规则**。

为了解决原子性问题，Java中引入了锁和原子类的概念。Java 中的锁主要可以从以下维度分类：

- **乐观锁 / 悲观锁**（如 CAS 原子类 vs `synchronized` / `ReentrantLock`）
- **独享锁（排他锁）/ 共享锁**（如写锁 vs 读锁、`Semaphore`、`CountDownLatch`）
- **公平锁 / 非公平锁**（如 `new ReentrantLock(true)` vs 默认非公平模式）
- **互斥锁 / 读写锁**（如 `ReentrantLock` vs `ReentrantReadWriteLock`、`StampedLock`）
- **可重入锁 / 非可重入锁**（`synchronized` 与 `ReentrantLock` 均为可重入锁，避免同一线程递归/嵌套加锁死锁）
- **锁升级状态（`synchronized`）**：无锁 -> 偏向锁（JDK 15 起默认废弃） -> 轻量级锁（CAS 自旋） -> 重量级锁（操作系统互斥量 `ObjectMonitor`）

## CPU 缓存与内存屏障

### CPU 缓存一致性与 MESI 协议

现代 CPU 为弥补与主内存的速度鸿沟，引入了 L1、L2、L3 多级缓存。多核 CPU 各自缓存同一份主内存数据时，依赖 **MESI 缓存一致性协议**（Modified 修改、Exclusive 独占、Shared 共享、Invalid 失效）通过总线嗅探机制保证缓存行（Cache Line，通常 64 字节）的一致性。但由于引入了写缓冲区（Store Buffer）和失效队列（Invalidate Queue）做异步优化，仍会导致指令乱序与短暂的可见性延迟。

### 内存屏障（Memory Barrier）

内存屏障是一组处理器指令，用于限制指令重排序并强制刷新 CPU 缓存。JMM 规范定义了四类抽象内存屏障：

- **LoadLoad 屏障**：确保屏障前的读操作先于屏障后的读操作完成。
- **StoreStore 屏障**：确保屏障前的写操作数据对其他处理器可见，先于屏障后的写操作刷新到主存。
- **LoadStore 屏障**：确保屏障前的读操作先于屏障后的写操作完成。
- **StoreLoad 屏障**（全能屏障，开销最大）：确保屏障前的所有写操作刷新到主存后，才执行屏障后的读操作（如 `volatile` 写之后紧跟 `volatile` 读，底层常通过 x86 的 `LOCK` 前缀指令实现）。

## Happens-Before

**Happens-Before（先行发生原则）**是 JMM 判断数据是否存在竞争、线程是否安全的核心依据：如果操作 A Happens-Before 操作 B，那么 A 所做的任何内存修改对 B 都是可见的，且 A 的执行顺序排在 B 之前（只要最终结果一致，JMM 仍允许底层做合法重排序）。

JMM 内置的 8 条天然 Happens-Before 规则：

1. **单一线程原则（Program Order Rule）**：在一个线程内，按照控制流顺序，书写在前面的操作先行发生于书写在后面的操作。
2. **管程锁定规则（Monitor Lock Rule）**：一个 `unlock` 解锁操作先行发生于后面对**同一个锁**的 `lock` 加锁操作。
3. **volatile 变量规则（Volatile Variable Rule）**：对一个 `volatile` 变量的写操作先行发生于后面对这个变量的读操作。
4. **线程启动规则（Thread Start Rule）**：`Thread` 对象的 `start()` 方法先行发生于此线程的每一个动作。
5. **线程加入规则（Thread Join Rule）**：线程中的所有操作都先行发生于对此线程的终止检测（如其他线程通过 `t.join()` 成功返回）。
6. **线程中断规则（Thread Interruption Rule）**：对线程 `interrupt()` 方法的调用先行发生于被中断线程的代码检测到中断事件的发生（通过 `Thread.interrupted()` 或捕获 `InterruptedException`）。
7. **对象终结规则（Finalizer Rule）**：一个对象的初始化完成（构造函数执行结束）先行发生于它的 `finalize()` 方法的开始。
8. **传递性（Transitivity）**：如果操作 A 先行发生于操作 B，且操作 B 先行发生于操作 C，那么操作 A 必然先行发生于操作 C。

## 线程安全

当多个线程访问一个对象时，如果不用考虑这些线程在运行时环境下的调度和交替执行，也不需要进行额外的同步，或者在调用方进行任何其他的协调操作，调用这个对象的行为都可以获得正确的结果，那这个对象就是线程安全的。

实现线程安全的三类核心方法：

- **互斥同步（阻塞同步）**：通过悲观锁机制保证同一时刻只有一个线程访问共享资源，如 `synchronized` 和 `ReentrantLock`。
- **非阻塞同步**：基于硬件原子指令的乐观并发策略，先操作再检测冲突，代表技术为 CAS、`AtomicInteger` 等原子类（需注意解决 ABA 问题）。
- **无同步方案**：不涉及共享数据自然无需同步，代表技术包括：
    - **栈封闭**：局部变量存放在线程私有的虚拟机栈帧中，不会被其他线程访问。
    - **线程本地存储（`ThreadLocal`）**：为每个线程维护独立的 `ThreadLocalMap` 变量副本，实现线程隔离（使用完毕需主动调用 `remove()` 防止内存泄漏）。
    - **可重入代码（Reentrant Code / 纯代码）**：不依赖堆上共享状态与公用系统资源，仅依赖传入参数运算，任何时刻中断后恢复执行结果均一致。

## CAS 与 Unsafe

### CAS

CAS（Compare-And-Swap，比较并交换） 是一条 CPU 并发原语（x86 架构下对应 `LOCK CMPXCHG` 汇编指令），包含三个操作数——内存位置（V）、预期原值（A）和新值（B）。执行时仅当内存位置 V 的当前值等于预期原值 A 时，处理器才会原子性地将 V 更新为新值 B；否则不做任何操作，通常配合自旋循环重试。

**三大经典缺陷及解决方案**：

1. **ABA 问题**：变量从 A 变成 B 又变回 A，CAS 会误判其未被修改过。**解决方案**：引入版本号或时间戳，使用 `AtomicStampedReference`（带整型版本号）或 `AtomicMarkableReference`（带布尔标记）。
2. **循环时间长开销大**：高并发下自旋 CAS 长时间不成功，会持续占用 CPU 资源。**解决方案**：JVM 支持处理器 `pause` 指令降低功耗与流水线冲突；或采用分段分散竞争（如 `LongAdder` 替代 `AtomicLong`）。
3. **只能保证一个共享变量的原子操作**：无法直接对多个独立变量执行原子更新。**解决方案**：将多个变量封装到一个对象中，使用 `AtomicReference` 进行原子引用替换，或改用加锁。

### `Unsafe` 类与原子类体系

- **`Unsafe` 类**：位于 `sun.misc.Unsafe`（JDK 9+ 内部模块化移至 `jdk.internal.misc.Unsafe`），提供直接操作内存地址偏移量（`objectFieldOffset`）、执行硬件级 CAS（`compareAndSwapInt/Long/Object`）、内存屏障（`loadFence` / `storeFence` / `fullFence`）以及线程挂起唤醒（`park` / `unpark`）的底层能力，是整个 J.U.C（`java.util.concurrent`）框架的基石。
- **J.U.C 原子类四大分类**（底层均基于 `Unsafe` 的 CAS + `volatile` 实现）：
    - **基本类型原子类**：`AtomicBoolean`、`AtomicInteger`、`AtomicLong`（以及高并发累加器 `LongAdder`、`DoubleAdder`）。
    - **数组类型原子类**：`AtomicIntegerArray`、`AtomicLongArray`、`AtomicReferenceArray`。
    - **引用类型原子类**：`AtomicReference`、`AtomicStampedReference`、`AtomicMarkableReference`。
    - **字段更新器原子类**：`AtomicIntegerFieldUpdater`、`AtomicLongFieldUpdater`、`AtomicReferenceFieldUpdater`（要求目标字段必须用 `public volatile` 修饰）。

---
*参考*  

[1][Java并发知识体系详解](https://www.pdai.tech/md/java/thread/java-thread-x-overview.html)
