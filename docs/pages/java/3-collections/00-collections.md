# Java 集合框架

## 整体架构

Java 集合框架主要由两大根接口派生：**`Collection`**（单列集合，存储独立元素）和 **`Map`**（双列集合，存储 `Key-Value` 键值对）。

```text
Collection (接口)
├── List (有序、可重复、支持索引)
│   ├── ArrayList (底层动态数组，查询快，增删慢，线程不安全)
│   ├── LinkedList (底层双向链表，头尾增删快，随机访问慢，线程不安全)
│   └── Vector (底层动态数组，方法带 synchronized，线程安全但性能差，已过时)
│       └── Stack (继承 Vector，后进先出栈，推荐用 ArrayDeque 替代)
├── Set (无序/特定顺序、不可重复)
│   ├── HashSet (底层基于 HashMap，无序，允许一个 null)
│   │   └── LinkedHashSet (继承 HashSet，底层基于 LinkedHashMap，维护插入顺序)
│   └── TreeSet (底层基于 TreeMap/红黑树，自然排序或定制排序，不允许 null)
└── Queue (队列，通常先进先出 FIFO)
    ├── PriorityQueue (优先队列，底层二叉小顶堆，非线程安全)
    ├── ArrayDeque (底层循环数组，双端队列，可作栈或队列使用)
    └── BlockingQueue (阻塞队列接口，常用于线程池与生产者-消费者模型)
        ├── ArrayBlockingQueue (数组有界阻塞队列)
        ├── LinkedBlockingQueue (链表可选有界阻塞队列)
        └── SynchronousQueue (不存储元素的同步移交队列)

Map (接口，Key 唯一，Value 可重复)
├── HashMap (JDK 1.8+: 数组 + 链表 + 红黑树，允许 null 键和 null 值，线程不安全)
│   └── LinkedHashMap (继承 HashMap，额外维护双向链表，支持插入顺序或访问顺序/LRU)
├── TreeMap (底层红黑树，按 Key 排序，Key 不允许 null)
├── Hashtable (底层数组+链表，全表 synchronized 锁，不允许 null 键值，已过时)
└── ConcurrentHashMap (高并发线程安全 Map，JDK 1.8 采用 CAS + synchronized 锁桶头节点)
```

## List 集合

### `ArrayList`

* **底层数据结构**：`transient Object[] elementData;`（动态 Object 数组）。
* **初始化与懒加载（JDK 1.8+）**：
    * 调用无参构造 `new ArrayList<>()` 时，默认赋值为空数组 `DEFAULTCAPACITY_EMPTY_ELEMENTDATA`（长度为 0），**并未直接分配 10 的空间**。
    * 当第一次调用 `add()` 添加元素时，才会将容量初始化为默认容量 **`10`**（懒加载机制，节省内存）。
    * 如果使用有参构造 `new ArrayList<>(0)`，则赋值为 `EMPTY_ELEMENTDATA`，首次扩容从 `0 -> 1 -> 2 -> 3 -> 4 -> 6...`（因为 `0 + (0 >> 1) = 0`，源码会取最小需求容量 `1`）。
* **扩容机制（`grow()` 方法）**：
    1. 计算新容量：`int newCapacity = oldCapacity + (oldCapacity >> 1);`，即**扩容为原来的 1.5 倍**。
    2. 若 1.5 倍仍小于最小需求容量 `minCapacity`（例如 `addAll` 一次性加入大量元素），则直接取 `minCapacity`。
    3. 若超过 `MAX_ARRAY_SIZE`（`Integer.MAX_VALUE - 8`），进入 `hugeCapacity()` 分配 `Integer.MAX_VALUE`。
    4. 底层调用 `Arrays.copyOf()`（最终调用 `System.arraycopy()` native 方法）完成数组拷贝。
* **时间复杂度**：
    * 随机访问 `get(int index)`：$O(1)$（实现 `RandomAccess` 标记接口）。
    * 尾部追加 `add(E e)`：均摊 $O(1)$（触发扩容时为 $O(n)$）。
    * 指定位置插入/删除 `add(int index, E e)` / `remove(int index)`：$O(n)$（需移动后续元素）。

### `LinkedList`

* **底层数据结构**：**双向链表**（内部静态类 `Node<E>` 包含 `item`、`next`、`prev` 三个字段），同时实现了 `List` 和 `Deque` 接口。
* **核心特点**：
    * 无容量限制，不存在扩容机制，内存按需分配，但每个节点需额外存储前后指针，**内存占用比 `ArrayList` 更大**，且对 CPU 缓存不友好（内存不连续）。
    * 随机访问 `get(int index)` 时间复杂度为 $O(n)$（内部优化：判断 `index < (size >> 1)` 决定从头节点还是尾节点开始遍历）。
    * 头尾插入/删除（`addFirst`、`addLast`、`removeFirst`、`removeLast`）时间复杂度为 $O(1)$。
    * 注意：中间位置 `add(int index, E e)` 虽然修改指针是 $O(1)$，但**寻址定位节点仍需 $O(n)$**，因此综合复杂度依然是 $O(n)$。

### 常见 List 对比

| 对比维度 | `ArrayList` | `LinkedList` | `Vector` |
| :--- | :--- | :--- | :--- |
| **底层结构** | 动态数组 | 双向链表 | 动态数组 |
| **线程安全** | 不安全 | 不安全 | 安全（方法级 `synchronized`） |
| **随机访问** | 极快 $O(1)$ | 慢 $O(n)$ | 极快 $O(1)$ |
| **头尾增删** | 尾部 $O(1)$，头部 $O(n)$ | 头尾均为 $O(1)$ | 尾部 $O(1)$，头部 $O(n)$ |
| **中间增删** | $O(n)$（`System.arraycopy` 连续内存拷贝，实际速度往往很快） | $O(n)$（遍历定位耗时） | $O(n)$ |
| **扩容倍数** | **1.5 倍** | 无需扩容 | 默认 **2 倍**（可指定增量 `capacityIncrement`） |
| **空间开销** | 数组尾部预留空间浪费 | 每个节点多两个引用指针（`prev`/`next`） | 数组尾部预留空间浪费 |

---

## Set 集合

Set 的核心契约是**元素不重复**。几乎所有 Set 底层都是直接复用对应 Map 的 `Key` 来存储元素，Value 则统一填充一个静态虚拟对象（如 `private static final Object PRESENT = new Object();`）。

### **`HashSet`**

底层是 `HashMap`。

判断元素重复的流程：先计算对象的 `hashCode()` 确定桶位置；若该位置为空直接插入；若不为空，则依次通过 `==` 和 `equals()` 比较。**只有当 `hashCode()` 相等且 `equals()` 为 `true` 时，才判定为重复元素并拒绝插入**。

**面试必考**：重写 `equals()` 为什么必须重写 `hashCode()`？

因为若两个对象 `equals` 为 `true` 但 `hashCode` 不同，它们会被散列到 `HashSet`/`HashMap` 的不同桶中，导致违反“相同对象只能存一份”的契约。

### **`LinkedHashSet`**

* 继承自 `HashSet`，底层通过调用父类包级私有构造器创建了一个 **`LinkedHashMap`**。
* 通过双向链表维护元素的**插入顺序**，遍历性能略高于 `HashSet`（只需沿链表遍历，无需扫描空桶）。

### **`TreeSet`**

* 底层是 `TreeMap`（红黑树），元素有序（默认自然升序，或传入 `Comparator`）。
* 去重依据不是 `hashCode()` 和 `equals()`，而是 **`compareTo()` 或 `compare()` 返回值是否为 `0`**（返回 `0` 即视为相同元素，覆盖或忽略）。
* 不允许存入 `null`（比较时会抛出 `NullPointerException`）。

## Map 集合

### `HashMap`（JDK 1.8）底层结构

* **数据结构**：**数组（哈希桶 `Node<K,V>[] table`） + 单向链表 + 红黑树（`TreeNode<K,V>`）**。
* **核心常量参数**：
    * `DEFAULT_INITIAL_CAPACITY = 1 << 4`（默认初始容量 **16**，且容量永远保持为 **2 的幂次方**）。
    * `MAXIMUM_CAPACITY = 1 << 30`（最大容量 $2^{30}$）。
    * `DEFAULT_LOAD_FACTOR = 0.75f`（默认负载因子 **0.75**，时间和空间成本的折中经验值：太小浪费空间且频繁扩容，太大导致哈希冲突严重、链表过长）。
    * `TREEIFY_THRESHOLD = 8`（**树化阈值**：当单个桶的链表长度达到 8，且满足最小树化容量条件时，转为红黑树）。
    * `UNTREEIFY_THRESHOLD = 6`（**退化阈值**：扩容拆分后，若红黑树节点数小于等于 6，退化回单向链表；设为 6 而非 7 是为了防止节点在 7 和 8 之间反复增删导致频繁树化/反树化震荡）。
    * `MIN_TREEIFY_CAPACITY = 64`（**最小树化数组容量**：只有当数组总长度 `table.length >= 64` 且链表长度达到 8 时才真正树化；若数组长度不足 64，优先通过 **`resize()` 扩容** 来打散冲突，而非直接树化）。

### 扰动函数与下标定位

为什么容量必须是 2 的幂次方？

1. **扰动函数（`hash(Object key)`）**：

   ```java
   static final int hash(Object key) {
       int h;
       return (key == null) ? 0 : (h = key.hashCode()) ^ (h >>> 16);
   }
   ```

   * **原理**：将 32 位 `hashCode` 的高 16 位无符号右移 16 位，与低 16 位进行**异或（`^`）运算**。
   * **目的**：因为计算数组下标时只用到了低位，将高 16 位特征混合到低 16 位中，能显著降低哈希碰撞的概率；同时规定 `null` 键的哈希值恒为 `0`（存放在 `table[0]`）。

2. **下标计算公式**：`index = (n - 1) & hash`（其中 `n` 为数组长度）。
   * **为什么容量必须是 2 的幂次方？**
     1. **位运算替代取模**：当 `n` 为 2 的幂时，`(n - 1) & hash` 等价于 `hash % n`，但 CPU 执行位运算（`&`）的速度远快于取模运算（`%`）。
     2. **保证散列均匀**：2 的幂减 1 的二进制低位全为 `1`（如 `16 - 1 = 15`，二进制 `0000 1111`），与 `hash` 做与运算能完整保留低位的所有随机性；若为奇数或非 2 的幂，二进制某些位为 `0`，会导致对应下标永远无法被命中，加剧冲突。
     3. **扩容高效重排**：扩容为 2 倍时，元素的新位置**要么在原位置 `index`，要么在 `index + oldCap`**，只需判断 `hash & oldCap` 的新增高位 bit 是 `0` 还是 `1`，无需重新计算 `hashCode`。

### `HashMap.put(K key, V value)` 完整执行流程

1. **判断数组是否为空**：若 `table == null` 或 `table.length == 0`，先调用 `resize()` 初始化数组（懒加载，默认长度 16）。
2. **计算桶下标**：通过 `(n - 1) & hash(key)` 定位桶位置 `i`。
3. **桶为空**：若 `table[i] == null`，直接新建 `Node` 节点放入该位置。
4. **桶不为空（发生哈希冲突）**：
   * **情况 A（首节点匹配）**：判断首节点的 `hash` 是否相等且 `key` 相等（`==` 或 `equals`），若匹配则记录该节点用于后续覆盖 `value`。
   * **情况 B（树节点）**：若首节点是 `TreeNode`（红黑树），调用 `putTreeVal()` 按红黑树规则插入或查找。
   * **情况 C（链表节点）**：遍历链表（JDK 1.8 改为**尾插法**），边遍历边统计节点数 `binCount`：
     * 若在遍历中发现已存在相同 `key`，跳出循环覆盖 `value`。
     * 若遍历到尾部仍未找到，则在尾部插入新节点，并判断 `binCount >= TREEIFY_THRESHOLD - 1`（即插入后长度达到 8），若满足则调用 `treeifyBin()` 尝试树化。
5. **覆盖旧值**：若找到了已存在的相同 `key`，用新 `value` 替换旧 `value`，并返回旧 `value`。
6. **计数与扩容检查**：`++size`，修改操作计数 `++modCount`；若 `size > threshold`（容量 $ imes$ 负载因子），调用 `resize()` 进行 2 倍扩容。

### JDK 1.7 与 JDK 1.8 `HashMap` 的核心区别

| 对比维度 | JDK 1.7 | JDK 1.8 |
| :--- | :--- | :--- |
| **底层结构** | 数组 + 单向链表 | 数组 + 单向链表 + 红黑树 |
| **链表插入方式** | **头插法**（多线程扩容时易形成环形链表，导致 `get()` 死循环 CPU 100%） | **尾插法**（保持链表原有相对顺序，彻底解决扩容死循环问题） |
| **哈希扰动次数** | 4 次位运算 + 5 次异或运算 | 1 次右移 + 1 次异或运算（性能更高） |
| **扩容时机** | 先判断是否需要扩容，再插入元素 | 先插入元素，再判断是否需要扩容 |
| **扩容元素迁移** | 重新计算每个元素的哈希索引（`indexFor`） | 规律性迁移：原位置或 `原位置 + oldCap` |

> **注意**：虽然 JDK 1.8 解决了多线程扩容死循环问题，但 `HashMap` 依然**不是线程安全的**（多线程并发 `put` 仍可能发生数据覆盖、尺寸统计不准等问题），并发场景请使用 `ConcurrentHashMap`。

### **`LinkedHashMap`**

继承 `HashMap`，节点 `Entry` 增加了 `before` 和 `after` 指针，形成双向链表。

构造参数 `accessOrder`：

* `false`（默认）：按**插入顺序**排列。
* `true`：按**访问顺序**排列（每次 `get` 或 `put` 已存在键时，将该节点移到链表尾部）。

**手写 LRU 缓存**：只需继承 `LinkedHashMap`，设置 `accessOrder = true`，并重写 `removeEldestEntry(Map.Entry<K,V> eldest)` 方法，当 `size() > capacity` 时返回 `true` 即可淘汰最久未使用的头部节点。

### **`TreeMap`**

* 基于**红黑树**实现，`get`、`put`、`remove` 的时间复杂度稳定为 $O(\log n)$。
* 支持区间查询方法（如 `firstKey()`、`lastKey()`、`subMap()`、`ceilingKey()`、`floorKey()`），适合需要按 Key 有序遍历或范围检索的场景（如一致性哈希环）。

### `HashMap` vs `Hashtable` vs `ConcurrentHashMap`

| 对比维度 | `HashMap` | `Hashtable` | `ConcurrentHashMap`（JDK 1.8） |
| :--- | :--- | :--- | :--- |
| **线程安全** | 否 | 是 | 是 |
| **锁机制** | 无锁 | 全表 `synchronized` 锁（锁住整个对象，并发极差） | **CAS + 桶首节点 `synchronized` 锁**（锁粒度细化到单个哈希桶） |
| **Null 键值** | 允许 1 个 `null` 键，多个 `null` 值 | **Key 和 Value 均不允许 `null`**（直接抛 NPE） | **Key 和 Value 均不允许 `null`**（避免二义性问题） |
| **底层结构** | 数组 + 链表 + 红黑树 | 数组 + 链表 | 数组 + 链表 + 红黑树 |
| **初始容量/扩容** | 默认 16，2 倍扩容 | 默认 11，`2 * old + 1` 扩容 | 默认 16，2 倍扩容 |

> **为什么 `ConcurrentHashMap` 不允许 `null` 键或 `null` 值？**
> 在多线程并发环境下，如果 `map.get(key)` 返回 `null`，调用者无法区分到底是“这个 `key` 根本不存在”，还是“这个 `key` 映射的值就是 `null`”。在单线程 `HashMap` 中可以通过 `containsKey(key)` 二次确认，但在并发环境下两次调用之间状态可能已被其他线程修改，因此作者 Doug Lea 明确禁止存入 `null` 以消除这种二义性。

## Queue 队列

**`PriorityQueue`（优先队列）**

* 底层基于**数组实现的二叉小顶堆**（默认自然升序，队头永远是最小元素；传入自定义 `Comparator` 可实现大顶堆）。
* 非线程安全，不允许插入 `null`；入队 `offer()` 和出队 `poll()` 时间复杂度均为 $O(\log n)$，查看队头 `peek()` 为 $O(1)$。
* 常用于解决 Top-K 问题、多路归并、任务调度。

**`ArrayDeque` vs `LinkedList`**：

* `ArrayDeque` 底层是**循环数组**（通过 `head` 和 `tail` 双指针 + 位运算实现环形折返），容量保持 2 的幂次方。
* 官方明确建议：**当需要栈（LIFO）或双端队列时，优先使用 `ArrayDeque`，而非过时的 `Stack` 或内存开销更大的 `LinkedList`**（`ArrayDeque` 无节点对象分配，缓存局部性更好，整体吞吐量显著高于 `LinkedList`）。

**`BlockingQueue`（阻塞队列）核心四组方法对比**：

| 操作类型 | 抛出异常 | 返回特殊值 | 一直阻塞 | 超时退出 |
| :--- | :--- | :--- | :--- | :--- |
| **插入** | `add(e)` | `offer(e)` | `put(e)` | `offer(e, time, unit)` |
| **移除** | `remove()` | `poll()` | `take()` | `poll(time, unit)` |
| **检查** | `element()` | `peek()` | 不可用 | 不可用 |

## 并发修改机制（fail-fast vs fail-safe）

### `fail-fast`（快速失败机制）

**代表集合**：`ArrayList`、`HashMap`、`HashSet` 等 `java.util` 包下的非并发集合。

**实现原理**：

* 集合内部维护一个整型计数器 **`modCount`**（记录集合结构被修改的次数，如 `add`、`remove`、`clear`；单纯修改元素值 `set` 不算结构修改）。
* 创建迭代器（或使用增强 `for` 循环）时，迭代器会记录当时的状态：`int expectedModCount = modCount;`。
* 每次调用 `next()` 或 `remove()` 时，都会执行 `checkForComodification()` 检查 `modCount == expectedModCount`。一旦不等，立即抛出 **`ConcurrentModificationException`**。

**正确的遍历删除方式**：

1. 使用 `Iterator` 自带的 `iterator.remove()`（该方法在删除元素后会同步执行 `expectedModCount = modCount`）。
2. 使用 JDK 8+ 的 `collection.removeIf(filter)`。
3. 倒序 `for` 循环遍历索引删除（仅限 `List`）。

### `fail-safe`（安全失败机制）

**代表集合**：`CopyOnWriteArrayList`、`ConcurrentHashMap` 等 `java.util.concurrent`（JUC）包下的并发集合。

**实现原理**：

* 迭代时不在原集合内存上直接操作，而是基于底层数据的**快照（副本）**或弱一致性视图进行遍历。
* 遍历期间原集合发生增删改操作，**不会抛出 `ConcurrentModificationException`**，但迭代器可能无法实时感知遍历开始后的最新修改（弱一致性）。

## Comparable 与 Comparator 对比

| 对比维度 | `Comparable`（自然排序） | `Comparator`（定制排序） |
| :--- | :--- | :--- |
| **所在包** | `java.lang.Comparable` | `java.util.Comparator` |
| **抽象方法** | `int compareTo(T o)` | `int compare(T o1, T o2)` |
| **入侵性** | **强入侵**：需要实体类自己实现该接口并修改源码 | **无入侵**：独立于实体类之外定义比较器（策略模式） |
| **灵活性** | 只能定义一种默认排序规则 | 可针对同一实体类编写多种不同排序规则，支持 Lambda 表达式 |
| **常见使用** | `String`、`Integer`、`LocalDate` 等内置类默认实现 | `Collections.sort(list, comparator)`、`new TreeSet<>(comparator)` |

## 并发集合

### `ConcurrentHashMap`

**JDK 1.7 实现**：

* 底层结构：**`Segment` 分段锁数组 + `HashEntry` 数组 + 链表**。
* 继承自 `ReentrantLock`，默认 16 个 `Segment`，理论上最大支持 16 个线程同时写入；跨段统计 `size()` 时先尝试无锁统计 2 次，若期间 `modCount` 变化则对所有 `Segment` 加锁再统计。

**JDK 1.8 实现（核心考点）**：

* 底层结构：彻底抛弃 `Segment`，直接采用与 `HashMap` 一致的 **`Node` 数组 + 链表 + 红黑树**。
* 并发控制：
    1. **初始化数组（`initTable`）**：通过 `sizeCtl` 状态变量 + **CAS** 保证只有一个线程执行初始化，其他线程 `Thread.yield()` 让出 CPU。
    2. **桶为空时写入**：使用 **CAS** 无锁插入首节点，失败则自旋重试。
    3. **桶不为空时写入**：使用 **`synchronized` 锁定当前桶的首节点**（锁粒度细化到单个哈希桶，并发度随数组扩容动态提升）。
    4. **并发协同扩容（`transfer`）**：当发现桶首节点哈希值为 `MOVED (-1)`（即 `ForwardingNode`）时，当前线程不会干等，而是主动调用 `helpTransfer()` **协助一起搬运数据**（多线程分段领取迁移任务）。
    5. **并发计数（`size()`）**：借鉴 `LongAdder` 的分段累加思想，使用 `baseCount` + `CounterCell[]` 数组分散热点竞争，避免高并发下单点 CAS 自旋开销。

### `CopyOnWriteArrayList`

**核心原理**：

* **读操作完全无锁**：`get()` 直接读取内部 `volatile Object[] array`，性能极高。
* **写操作加锁复制**：执行 `add()`、`set()`、`remove()` 时，先获取 `ReentrantLock` 独占锁，将原数组 `Arrays.copyOf` 拷贝出一份新数组，在新数组上完成修改后，再将内部引用指向新数组，最后释放锁。

**适用场景与缺陷**：

* **适用**：**读多写极少**、数据量不大的并发场景（如系统白名单、监听器列表、配置缓存）。
* **缺陷**：
    1. **内存占用翻倍**：每次写入都复制整个数组，大集合频繁写入会引发频繁 Young GC 甚至 Full GC。
    2. **数据弱一致性**：写操作完成前，读线程读取的仍是旧数组快照，无法保证强实时一致性。

## Q&A

1. **Q：为什么 `ArrayList` 的 `elementData` 数组被 `transient` 修饰，却还能正常序列化？**
   * **A**：`elementData` 数组通常包含未使用的预留空位（如容量 16 只存了 10 个元素）。用 `transient` 阻止默认序列化，并通过自定义的 `writeObject()` 和 `readObject()` 方法，**只序列化实际存在的 `size` 个有效元素**，大幅减少序列化后的字节体积与网络传输开销。

2. **Q：`HashMap` 在什么情况下会发生死循环？JDK 1.8 彻底解决了吗？**
   * **A**：在 JDK 1.7 中，多线程并发触发 `resize()` 时，由于采用**头插法**迁移链表，并发修改指针会导致链表节点互相指向形成**闭环**；随后调用 `get()` 命中该桶时就会陷入无限循环，CPU 飙升至 100%。JDK 1.8 改用**尾插法**保持了原有节点顺序，彻底解决了扩容死循环问题，但多线程并发 `put` 仍会导致数据覆盖，依然线程不安全。

3. **Q：如果 `HashMap` 的 Key 是一个自定义对象，需要注意什么？**
   * **A**：
     1. 必须同时正确重写 `hashCode()` 和 `equals()` 方法。
     2. 强烈建议使用**不可变对象**（如 `String`、`Integer` 或字段设为 `final` 的自定义类）作为 Key。如果可变对象放入 `HashMap` 后修改了参与计算 `hashCode` 的属性，会导致后续 `get()` 计算出新的桶下标，从而**再也无法找到该键值对，造成内存泄漏**。

4. **Q：`Collections.synchronizedMap()` 和 `ConcurrentHashMap` 有什么区别？**
   * **A**：`Collections.synchronizedMap()` 内部通过一个互斥锁对象 `mutex` 对所有方法（包括读操作）加 `synchronized` 全局锁，高并发下读写互相阻塞；而 `ConcurrentHashMap`（JDK 1.8）读操作基本无锁（依托 `volatile` 语义），写操作只锁定单个哈希桶头节点并结合 CAS，并发吞吐量高出几个数量级。

5. **Q：如何把一个数组快速转为 `List`，有哪些坑？**
   * **A**：常用 `Arrays.asList(arr)`，但有两个经典大坑：
     1. **基本类型数组陷阱**：传入 `int[]` 时，整个数组会被当成一个泛型元素，生成 `List<int[]>`（长度仅为 1）；必须传入包装类型 `Integer[]` 或使用 `Arrays.stream(arr).boxed().collect(Collectors.toList())`。
     2. **不可变结构陷阱**：`Arrays.asList()` 返回的是 `Arrays` 的内部静态类 `ArrayList`（并非 `java.util.ArrayList`），不支持 `add()` 和 `remove()`，调用会直接抛出 `UnsupportedOperationException`；如需增删，需外层包裹 `new ArrayList<>(Arrays.asList(arr))`。
