# AQS（AbstractQueuedSynchronizer）

AQS（`AbstractQueuedSynchronizer`，抽象队列同步器）是 Java 并发包（`java.util.concurrent`）中构建锁和同步工具类的核心基础框架。

诸如 `ReentrantLock`、`ReentrantReadWriteLock`、`Semaphore`、`CountDownLatch` 以及线程池中的 `Worker` 内部类，底层全部依托于 AQS 实现线程排队、阻塞挂起与唤醒调度。

## 核心设计思想

AQS 采用模板方法设计模式，将“同步状态的维护”与“线程排队阻塞唤醒”的底层复杂逻辑封装在父类中，只把“如何判断能否获取或释放资源”的业务规则留给具体子类重写。子类必须实现的核心方法：

- 独占模式：tryAcquire(int) / tryRelease(int)
- 共享模式：tryAcquireShared(int) / tryReleaseShared(int)
- 条件队列：isHeldExclusively()（判断当前线程是否独占持有资源）

### 底层数据结构

**`volatile int state`（同步状态变量）**  

AQS 内部维护了一个 `private volatile int state;` 成员变量，用于表示共享资源的可用状态，通过 CAS（`compareAndSetState`）保证修改的原子性。不同同步器对 `state` 赋予了不同的语义：

| 同步工具类 | `state` 语义定义 |
| :--- | :--- |
| **`ReentrantLock`** | `state == 0` 表示无锁；`state > 0` 表示锁已被占用，数值大小代表**重入次数** |
| **`CountDownLatch`** | 初始化为倒计时总数 `N`，每次调用 `countDown()` CAS 减 `1`，归 `0` 时唤醒所有等待线程 |
| **`Semaphore`** | 表示当前剩余可用的许可证（Permits）数量 |
| **`ReentrantReadWriteLock`** | 将 32 位 `int` 按位拆分：**高 16 位**记录读锁持有总数，**低 16 位**记录写锁重入次数 |

**CLH 变体双向同步队列（抢锁失败排队区）**  

当线程通过 CAS 尝试修改 `state` 失败时，AQS 会将当前线程封装成一个 **`Node` 节点**，通过尾插法 CAS 加入一个带**虚拟头节点（Dummy Head）的双向链表队列**中（源自 CLH 自旋锁队列的变体，在 Java 中改造成“自旋 + `LockSupport.park()` 阻塞”的混合模式，避免长时间空转消耗 CPU）。

**`Node` 节点**

JDK 8 ~ JDK 13 中 Node 是一个单一的，通过 `nextWaiter` 字段标记 `EXCLUSIVE` 或 `SHARED`。

- **`prev` / `next`**：前驱与后继节点指针。
- **`thread`**：被封装的等待线程引用。
- **`waitStatus`**：节点等待状态：
    - `CANCELLED (1)`：线程因超时或中断已取消等待，需从队列剔除。
    - `SIGNAL (-1)`：后继节点处于挂起状态，当前节点释放锁或取消时**必须唤醒后继节点**。
    - `CONDITION (-2)`：节点当前处于 `Condition` 条件等待队列中。
    - `PROPAGATE (-3)`：共享模式下，释放状态需要向后继节点无条件传播唤醒。
    - `0`：新节点入队时的默认初始状态。

JDK 14+，拆分为抽象基类 `Node` + 三个具体子类：`ExclusiveNode`、`SharedNode`、`ConditionNode`。

- `status` 位掩码大幅简化（**改为修改当前节点自身的 `status`，减少多线程竞争前驱节点字段的缓存行冲突**）：
    - `WAITING (1)`：当前节点正在或即将进入挂起等待状态，需要前驱节点释放锁时唤醒。
    - `CANCELLED (0x80000000)`：负数最高位标记，表示节点已取消。
    - `COND (2)`：表示节点处于 `Condition` 条件队列中。

**`ConditionObject` 单向条件队列**

AQS 通过内部类 ConditionObject 提供了 Condition 的实现，这只有在独占模式的子类中才有意义，它的核心机制是维护一个独立于同步队列的条件队列，实现了类似 `Object.wait() / notify()` 的机制。

- await()：线程在持有锁的状态下调用。它会释放锁，并将当前线程封装成节点加入条件队列的尾部，然后挂起等待。
- signal()：另一个线程在持有同一把锁时调用，将条件队列的头节点转移到 AQS 的同步队列中，使其有资格重新竞争锁。

ReentrantLock 可以创建多个 Condition，每个 Condition 有独立的等待队列，从而实现精确的分组唤醒（如生产者只唤醒消费者）。

## 两种资源共享模式

AQS 支持独占与共享两种资源访问模式，子类只需重写对应的受保护钩子方法即可：

| 资源模式 | 适用场景 | 子类需重写的核心钩子方法 |
| :--- | :--- | :--- |
| **独占模式（Exclusive）** | 同一时刻只允许**一个线程**获取资源（如 `ReentrantLock`、写锁） | `tryAcquire(int arg)`、`tryRelease(int arg)`、`isHeldExclusively()` |
| **共享模式（Shared）** | 同一时刻允许**多个线程**同时获取资源（如 `Semaphore`、`CountDownLatch`、读锁） | `tryAcquireShared(int arg)`、`tryReleaseShared(int arg)` |

## 核心执行流程拆解

以独占锁为例

### 获取资源：`acquire(int arg)`

JDK 8 ~ 13 的实现

```java
// JDK 8 到 JDK 13
public final void acquire(int arg) {
    if (!tryAcquire(arg) &&
        acquireQueued(addWaiter(Node.EXCLUSIVE), arg))
        selfInterrupt();
}
```

1. **尝试快速抢锁 (`tryAcquire`)**：调用子类实现的 `tryAcquire`（例如非公平锁直接尝试一次 CAS 抢占 `state`）。若成功，方法直接返回，**无需进入队列**。
2. **封装入队 (`addWaiter`)**：若抢锁失败，将当前线程包装成 `Node.EXCLUSIVE` 节点，通过 CAS 原子地追加到双向同步队列的尾部（若队列尚未初始化，会先创建一个空的 Dummy Head 节点作为哨兵）。
3. **自旋检查与内核挂起 (`acquireQueued`)**：
      - 进入死循环，检查当前节点的前驱节点（`prev`）是否为 `head`（即排在第一顺位）。
      - 若前驱是 `head`：再次调用 `tryAcquire` 尝试抢锁；一旦成功，将自己设为新的 `head`（清空原 `head` 引用帮助 GC），退出循环执行业务代码。
      - 若前驱不是 `head` 或抢锁失败：调用 `shouldParkAfterFailedAcquire` 将前驱节点的 `waitStatus` 安全设为 `SIGNAL (-1)`，随后调用 **`LockSupport.park(this)`** 陷入操作系统内核挂起，让出 CPU。

JDK 14+ 的实现

```java
public final void acquire(int arg) {
    if (!tryAcquire(arg))
        acquire(null, arg, false, false, false, 0L);
}
```

新版将独占、共享、可中断、超时的全部入队挂起逻辑收口到一个私有 `for (;;)` 循环方法 **`acquire(Node node, int arg, boolean shared, boolean interruptible, boolean timed, long time)`** 中：

6 个核心参数含义：

- `node = null`：初始不创建节点（**延迟入队优化**）。
- `arg = arg`：申请的资源许可数。
- `shared = false`：`false` 为独占模式，`true` 为共享模式（同一套代码兼容两种模式）。
- `interruptible = false`：`false` 表示不可中断模式（记录中断标志而不抛异常）。
- `timed = false` / `time = 0L`：不启用超时机制。

统一循环的 4 阶段状态推进：

1. **阶段一（延迟入队前再次自旋）**：`node == null` 时先再尝试一次 `tryAcquire(arg)`。若锁在极短时间内刚被释放，直接抢锁成功返回，**实现零对象分配、零入队开销**。
2. **阶段二（按需创建具体节点）**：仍未抢到锁且 `node == null` 时，才根据 `shared` 参数实例化 `new ExclusiveNode()` 或 `new SharedNode()`。
3. **阶段三（懒初始化头节点并 CAS 尾插）**：通过 `tryInitializeHead()` 初始化虚拟头节点后，将当前节点 CAS 挂载到 `tail` 尾部。
4. **阶段四（设置自身 `WAITING` 标记并挂起）**：
       - 若前驱是 `head`，继续尝试 `tryAcquire`；
       - 否则首次循环先通过 `getAndSetStatus(this, WAITING)` **将自身节点 `status` 设为 `WAITING (1)`**，下一次循环确认标记生效后调用 **`LockSupport.park(this)`** 陷入内核挂起。

### 释放资源：`release(int arg)`

```java
public final boolean release(int arg) {
    if (tryRelease(arg)) {
        Node h = head;
        if (h != null && h.waitStatus != 0)
            unparkSuccessor(h);
        return true;
    }
    return false;
}
```

1. **释放同步状态 (`tryRelease`)**：调用子类实现的 `tryRelease` 扣减 `state`（如重入次数减 `1`）。当 `state` 彻底归 `0` 时，清空独占线程引用并返回 `true`。
2. **唤醒后继节点 (`unparkSuccessor`)**：检查头节点 `head` 的 `waitStatus != 0`，找到 `head` 后面第一个未被取消（`waitStatus <= 0`）的有效后继节点，调用 **`LockSupport.unpark(s.thread)`** 将其从内核态唤醒。
3. **接力获取锁**：被唤醒的线程从当初 `park()` 处恢复运行，发现自己的前驱正是 `head`，立刻通过 `tryAcquire` 成功拿到锁并晋升为新 `head`。

*(注：在共享模式下，当一个线程获取共享资源成功后，若 `tryAcquireShared` 返回值大于 `0` 表示仍有剩余资源，它会主动调用 `doReleaseShared()` 向后传播唤醒紧挨着的共享节点，形成“多米诺骨牌式”批量唤醒。)*

JDK 14+的实现

```java
public final boolean release(int arg) {
    if (tryRelease(arg)) {
        signalNext(head);
        return true;
    }
    return false;
}
```

当 `tryRelease(arg)` 返回 `true` 时，调用 `signalNext(head)`：检查 `head` 的有效后继节点 `s`，若 `(s.status & WAITING) != 0`，通过 `s.getAndUnsetStatus(WAITING)` 清除等待位并执行 **`LockSupport.unpark(s.thread)`** 唤醒后继线程。

新老版本核心演进对比速查

| 对比维度 | JDK 8 ~ JDK 13（经典版） | JDK 14+ / JDK 17 / JDK 21（现代版） |
| :--- | :--- | :--- |
| **核心调度入口** | 独占（`acquireQueued`）与共享（`doAcquireShared`）代码高度重复 | 合并为统一方法 `acquire(Node, int, shared, interruptible, timed, time)` |
| **节点入队时机** | `tryAcquire` 失败后立即 `addWaiter` 创建节点入队 | 先自旋再试一次，实在抢不到才延迟实例化节点入队（懒入队） |
| **唤醒状态存储位置** | 修改**前驱节点**的 `waitStatus = SIGNAL(-1)` | 修改**当前节点自身**的 `status = WAITING(1)`，降低缓存行写竞争 |
| **节点类型设计** | 单一 `Node` 类靠 `nextWaiter` 指针复用区分模式 | 抽象 `Node` + `ExclusiveNode` / `SharedNode` / `ConditionNode` 子类 |

## 常见问题

1. **为什么唤醒后继节点时，若 `head.next` 无效（为 null 或已取消），要从队尾 `tail` 向前遍历寻找？**  
    **原因**：在 `addWaiter` 节点入队时，CAS 设置新 `tail` 后，前驱指针 `node.prev = pred` 已经建立，但后继指针 `pred.next = node` 尚未执行（非原子的两步操作）。此时若从 `head` 往后遍历可能会断链，而**从 `tail` 顺着 `prev` 指针往前遍历是绝对安全且完整的**。
1. **公平锁与非公平锁在 AQS 源码中的唯一差异是什么？**  
    公平锁在 `tryAcquire` 尝试 CAS 修改 `state` 之前，会多调用一步 **`hasQueuedPredecessors()`**，检查同步队列中是否已有排在前面的等待线程；若有则直接返回 `false` 乖乖入队，绝不插队。
1. **为什么需要一个空的虚拟头节点（Dummy Head）？**  
    统一边界条件：避免队列为空时入队、出队的空指针特殊判断；同时让当前持有锁的线程占据 `head` 位置（逻辑上代表正在运行的节点），其 `waitStatus` 用于记录是否需要唤醒后续排队节点。
