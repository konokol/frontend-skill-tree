# wait/notify 唤醒机制

`wait()`、`notify()` 和 `notifyAll()` 是定义在顶级父类 `java.lang.Object` 中的 `final native` 方法，依托于 `synchronized` 监视器锁（Monitor）实现多线程之间的等待与唤醒协作。

## 基本使用

`wait/notify` 最经典的应用是**生产者-消费者模型（有界缓冲区）**。标准写法模板如下：

```java
import java.util.LinkedList;
import java.util.Queue;

public class BoundedBuffer<T> {
    private final Queue<T> queue = new LinkedList<>();
    private final int capacity;
    private final Object lock = new Object();

    public BoundedBuffer(int capacity) {
        this.capacity = capacity;
    }

    // 生产者写入数据
    public void put(T item) throws InterruptedException {
        synchronized (lock) {
            // 队列满时释放锁并进入等待
            while (queue.size() == capacity) {
                lock.wait();
            }
            queue.offer(item);
            // 唤醒所有正在 lock 上等待的线程
            lock.notifyAll();
        } // 退出 synchronized 代码块后才真正释放锁
    }

    // 消费者取出数据
    public T take() throws InterruptedException {
        synchronized (lock) {
            // 队列空时释放锁并进入等待
            while (queue.isEmpty()) {
                lock.wait();
            }
            T item = queue.poll();
            lock.notifyAll();
            return item;
        }
    }
}
```

- **`obj.wait()` / `obj.wait(long timeout)`**：使当前线程释放 `obj` 的监视器锁，并进入休眠状态，直到其他线程调用同一对象的 `notify()`/`notifyAll()`、超时到期或被中断。
- **`obj.notify()`**：从正在等待该对象锁的线程中随机（依 JVM 调度策略）唤醒**一个**线程。
- **`obj.notifyAll()`**：唤醒正在等待该对象锁的**所有**线程。

## 使用约束

1. **必须在 `synchronized` 同步块或同步方法内调用**
    - **违规后果**：若当前线程未持有目标对象的锁，直接调用会抛出 `IllegalMonitorStateException`。
    - **根本原因**：防范**丢失唤醒（Lost Wake-Up）**。检查条件与调用 `wait()` 必须组成原子操作；若不加锁，线程 A 刚判断完条件尚未调用 `wait()` 时，线程 B 修改了条件并提前触发 `notify()`，会导致信号永久丢失、线程 A 无限期阻塞。
2. **等待条件必须使用 `while` 循环判断，严禁使用 `if`**
    - **防范虚假唤醒（Spurious Wakeup）**：底层操作系统（如 POSIX `pthread_cond_wait`）允许线程在未收到显式通知时被意外唤醒，醒来后必须重新校验业务条件。
    - **防范多线程二次竞争失效**：在多消费者场景下，`notifyAll()` 唤醒多个线程后，先抢到锁的线程会消耗掉资源；后续线程抢到锁时资源可能再次为空，必须通过 `while` 重新检查。
3. **`notify()` 调用后不会立即释放锁**
    - 调用 `notify()` 仅将目标线程移入锁竞争队列，当前线程必须完整执行完 `synchronized` 代码块（执行 `monitorexit` 指令）后才会真正释放锁，被唤醒的线程此时才能参与抢锁。
4. **只释放当前调用对象的锁**
    - 若线程同时持有 `lockA` 和 `lockB`，调用 `lockA.wait()` 仅释放 `lockA`，`lockB` 依然被持有，嵌套使用时需警惕死锁。
5. **优先使用 `notifyAll()` 而非 `notify()`**
    - 当多个不同等待条件（如“队列非满”与“队列非空”）共用同一把锁时，`notify()` 只唤醒单个线程，极易出现“生产者唤醒另一个生产者”导致全部线程沉睡的信号丢失假死现象。

## 实现原理

在 HotSpot 虚拟机底层，每个升级为重量级锁的对象都会关联一个 C++ **`ObjectMonitor`** 对象，内部维护了核心状态与队列：

- **`_owner`**：当前持有监视器锁的线程。
- **`_WaitSet`**：调用 `wait()` 后释放锁并进入休眠的线程集合（Java 线程状态为 `WAITING` 或 `TIMED_WAITING`）。
- **`_EntryList` / `_cxq`**：等待获取监视器锁的同步阻塞队列（Java 线程状态为 `BLOCKED`）。

### 1. `wait()` 执行链路

1. **权限校验**：检查当前线程是否为 `_owner`，否则抛出 `IllegalMonitorStateException`。
2. **入队等待**：将当前线程封装为 `ObjectWaiter` 节点加入 `_WaitSet` 队列。
3. **释放锁资源**：保存当前的重入次数 `_recursions`，将 `_owner` 置为 `NULL`，并唤醒 `_EntryList` 中的阻塞线程接管锁。
4. **内核挂起**：调用底层 `os::PlatformEvent::park()`，在 Linux 平台下最终触发 **`pthread_cond_wait` -> `futex(FUTEX_WAIT)`** 系统调用，线程从用户态陷入内核态休眠并让出 CPU。

### 2. `notify()` / `notifyAll()` 执行链路

1. **权限校验**：检查当前线程是否为 `_owner`，否则抛出 `IllegalMonitorStateException`。
2. **队列转移**：从 `_WaitSet` 中取出一个（`notify`）或全部（`notifyAll`）`ObjectWaiter` 节点，将其转移到 **`_EntryList`（或 `_cxq`）** 同步竞争队列中（此时线程状态从 `WAITING` 转变为 `BLOCKED`，尚未在内核态唤醒）。
3. **退出同步块唤醒**：当通知线程执行完 `synchronized` 代码块释放锁时，JVM 从 `_EntryList` 中取出队头线程，通过底层 **`futex(FUTEX_WAKE)`** 系统调用将其从内核态唤醒。
4. **恢复现场**：被唤醒线程重新抢到 `_owner` 后，恢复之前记录的重入次数 `_recursions`，从 `wait()` 下一行代码继续执行。

## 常见等待唤醒机制对比

| 对比维度 | `Object.wait() / notify()` | `Condition.await() / signal()` | `LockSupport.park() / unpark()` | `Thread.sleep(long)` |
| :--- | :--- | :--- | :--- | :--- |
| **所属类/包** | `java.lang.Object` | `java.util.concurrent.locks.Condition` | `java.util.concurrent.locks.LockSupport` | `java.lang.Thread` |
| **前置锁要求** | **必须**在 `synchronized` 块内 | **必须**在 `Lock.lock()` 同步区内 | **无需加锁**（直接针对线程操作） | **无需加锁** |
| **是否释放锁** | **立即释放**当前监视器锁 | **立即释放**关联的 `Lock` 锁 | **不释放**任何锁 | **不释放**任何锁（仅让出 CPU） |
| **等待队列数量** | 单一隐式 `_WaitSet` 队列（易产生无效唤醒） | 支持绑定**多个独立条件队列**（可精准分组唤醒） | 无队列概念，直接以线程为粒度的二元许可（Permit） | 无队列概念，由系统定时器管理 |
| **先唤醒后等待** | **信号丢失**，后续 `wait()` 会永久阻塞 | **信号丢失**，后续 `await()` 会永久阻塞 | **不会丢失**，`unpark()` 提前发放许可使后续 `park()` 立即返回 | 不适用 |
| **中断响应方式** | 抛出 `InterruptedException` 并清除中断标记 | 抛出 `InterruptedException` 并清除中断标记 | **不抛异常**，直接返回并保留线程中断标记 | 抛出 `InterruptedException` 并清除中断标记 |
