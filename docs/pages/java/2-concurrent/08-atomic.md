# 原子类

Java 原子类（位于 `java.util.concurrent.atomic` 包下）是一组基于硬件级 CAS（Compare-And-Swap） 指令和 `volatile` 内存语义实现的无锁（Lock-Free）线程安全工具类，能够在不使用 `synchronized` 或 `ReentrantLock` 的情况下，高效完成单个变量或数组元素的原子更新。

## 底层实现原理

Java 原子类的无锁并发能力依托于三大基石：

1. **硬件级原子指令（CAS）**
      - 底层调用 `Unsafe`（JDK 9+ 内部模块化移至 `jdk.internal.misc.Unsafe`，或通过 `VarHandle` 实现）的 `compareAndSwapInt` / `compareAndSwapLong` / `compareAndSwapObject` 方法。
      - 在 x86 架构下最终编译为带 `LOCK` 前缀的 **`LOCK CMPXCHG`** 汇编指令，通过 CPU 缓存行锁定（Cache Locking）和 MESI 缓存一致性协议保证“比较并交换”的绝对原子性，避免用户态到内核态的上下文切换开销。
2. **`volatile` 内存语义**
      - 原子类内部维护的共享值（如 `AtomicInteger` 中的 `private volatile int value`）均用 `volatile` 修饰，结合内存屏障确保多线程之间的**内存可见性**与**禁止指令重排**。
3. **自旋重试（Spinning）**
      - 当多个线程同时通过 CAS 修改同一个变量时，只有一个线程能修改成功；失败的线程不会挂起阻塞，而是在 `while` / `do-while` 循环中重新读取最新值并再次尝试 CAS（乐观锁思想）。

## 原子类分类

按操作目标的数据类型，J.U.C 原子类可分为以下四大类：

- 基本类型
- 数组类型
- 引用类型
- 字段更新器

### 基本类型

用于原子性地更新单个基本数据类型：

- **`AtomicBoolean`**：原子更新布尔值（底层将其转换为 `int` 类型的 `1` 和 `0` 进行 CAS 操作）。
- **`AtomicInteger`**：原子更新整型（最常用，如并发计数器、无锁状态机流转）。
- **`AtomicLong`**：原子更新长整型（如全局唯一自增 ID 生成器）。

**常用核心 API（以 `AtomicInteger` 为例）：**

- `getAndIncrement()` / `incrementAndGet()`：原子自增 1（替代线程不安全的 `i++` / `++i`）。
- `getAndAdd(int delta)` / `addAndGet(int delta)`：原子加上指定数值并返回旧值或新值。
- `compareAndSet(int expect, int update)`：如果当前值等于预期值 `expect`，则原子更新为 `update`。
- `getAndUpdate(IntUnaryOperator)` / `accumulateAndGet(int x, IntBinaryOperator)` *(JDK 8+)*：支持传入 Lambda 表达式执行复杂的无锁原子函数计算。

### 数组类型

用于原子性地更新数组中的**指定下标元素**（保证数组内某个索引位置读写的原子性，而非整个数组的批量原子操作）：

- **`AtomicIntegerArray`**：原子更新整型数组里的元素。
- **`AtomicLongArray`**：原子更新长整型数组里的元素。
- **`AtomicReferenceArray<E>`**：原子更新引用类型数组里的元素。

### 引用类型

当需要同时原子更新多个关联变量（将其封装为一个不可变对象）或解决 CAS 经典问题时使用：

- **`AtomicReference<V>`**：原子更新对象引用。
- **`AtomicStampedReference<V>`**：**带整型版本号（Stamp）的原子引用**。每次修改引用时同时递增版本号（将 `[reference, stamp]` 封装在内部不可变 `Pair` 对象中），彻底解决 CAS 中的 **ABA 问题**。
- **`AtomicMarkableReference<V>`**：**带布尔标记位（Mark）的原子引用**（`[reference, boolean]`），适合只关心“对象是否被修改过（如逻辑删除标记）”而不关心具体修改次数的场景。

### 字段更新器

在不修改现有类定义（或操作第三方库类）的前提下，对其指定成员变量进行原子更新：

- **`AtomicIntegerFieldUpdater<T>`**
- **`AtomicLongFieldUpdater<T>`**
- **`AtomicReferenceFieldUpdater<T, V>`**

> **强制使用约束：**
>
> 1. 目标字段**必须使用 `volatile` 修饰**（保证可见性）。
> 2. 目标字段不能是 `static` 静态变量，也不能是 `final` 常量。
> 3. 调用方必须对该字段拥有访问权限（如 `public` 或同包下的默认/`protected` 权限）。
>
> *典型应用场景：Netty 中大量使用字段更新器替代直接在每个对象中持有 `AtomicInteger` 实例，在百万级连接下可显著节省对象头与引用的内存开销。*

## 分段累加器

在极高并发写热点场景下（如成百上千个线程同时对同一个 `AtomicLong` 调用 `incrementAndGet()`），大量线程会因 CAS 竞争失败而在自旋循环中空转，导致 CPU 飙高。JDK 8 引入了基于**空间换时间（分治分段）**思想的高性能累加器：

- **`LongAdder` / `DoubleAdder`**：专用于高频并发统计求和（如接口 QPS 计数、Metrics 监控指标）。
- **`LongAccumulator` / `DoubleAccumulator`**：支持自定义二元运算规则（如并发求最大值、最小值、乘积）的通用高性能累加器。

**`LongAdder` 为什么比 `AtomicLong` 吞吐量更高？**

1. **底层结构（`base` + `Cell[]` 数组）**：在无竞争时，直接 CAS 更新 `base` 字段；一旦发生 CAS 冲突，自动初始化并动态扩容一个 **`Cell` 哈希槽数组**。
2. **分散热点与消除伪共享**：不同线程通过线程探针哈希映射到不同的 `Cell` 槽位上各自独立累加，互不干扰；且每个 `Cell` 类都标注了 `@Contended` 注解进行缓存行填充（Cache Line Padding），避免多核 CPU 缓存行伪共享导致的性能退化。
3. **最终汇总**：调用 `sum()` 时将 `base` 与所有 `Cell` 槽位的值累加返回（适合**写多读少、允许瞬时最终一致性**的统计场景；若需要精确全局序列号，仍必须使用 `AtomicLong`）。

## 原子类的三大局限性

| 局限性 | 原因分析 | 解决方案 |
| :--- | :--- | :--- |
| **1. ABA 问题** | 值从 `A -> B -> A` 变化后，普通 CAS 仅比对数值相等便误判未被修改过 | 使用 `AtomicStampedReference`（版本号）或 `AtomicMarkableReference`（布尔标记） |
| **2. 高并发自旋 CPU 开销** | 竞争极其激烈时，大量线程 CAS 失败反复空转消耗 CPU | 统计计数场景改用 `LongAdder` / `LongAccumulator` 分散热点 |
| **3. 仅限单一变量操作** | 无法跨多个独立变量执行复合原子事务 | 将多变量封装为不可变对象配合 `AtomicReference`，或改用 `synchronized` / `ReentrantLock` |
