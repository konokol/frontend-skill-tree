# Java 知识点速记

## Java基础(P0) {#java-basics}

1. Java 中 == 和 equals 的区别，hashCode 什么作用？[💡][java-equals]
2. Object 类的 equal 和 hashCode 方法为什么需要一起重写？[💡][java-equals-hashcode]
3. int和Integer的区别？缓存池[💡][java-int-integer]
4. Java多态的理解？[💡][java-polymorphism]
5. Java中多态的底层实现机制是什么？[💡][java-polymorphism-impl]
6. String、StringBuffer、StringBuilder的区别？[💡][java-string-diff]
7. String为什么不可变？[💡][java-string-immutable]
8. 什么是内部类、内部类的作用[💡][java-inner-class]
9. 为什么Java中匿名内部类只能访问final修饰的外部变量？[💡][java-anonymous-final]
10. 抽象类和接口的区别、应用场景[💡][java-abstract-interface]
11. 泛型中extends和super的区别[💡][java-extends-super]
12. 静态属性、方法能否被重写[💡][java-static-override]
13. final/finally/finalize的区别[💡][java-final-diff]
14. 什么是序列化、为什么要序列化？[💡][java-serialize]
15. Serializable、Parcelable的区别？[💡][java-serializable-parcelable]
16. 静态内部类的设计意图？[💡][java-static-inner]
17. 成员内部类、静态内部类、方法内部类（局部内部类）和匿名内部类的区别和应用场景？[💡][java-four-inner]
18. 闭包和局部内部类的区别？[💡][java-closure-inner]
19. String转换成Integer的方式和原理？[💡][java-str-to-int]
20. 对象拷贝中深拷贝和浅拷贝的区别？[💡][java-copy]
21. Enumeration和Iterator的区别？[💡][java-enum-iter]
22. 常见的编码方式有哪些？[💡][java-charset]
23. UTF-8编码一个中文占几个字节，int型占几个字节？[💡][java-utf8-size]

[java-equals]: #java-basics "== 基本类型比较值，引用类型比较地址；equals默认比较地址，大部分类重写比较值；hashCode返回对象哈希值提高哈希表查询效率"
[java-equals-hashcode]: #java-basics "维护约定：equals相等则hashCode必相等；否则放入HashMap/HashSet等散列集合时会导致定位不同桶而丢失或重复"
[java-int-integer]: #java-basics "int是基本类型存栈/对象头，默认0，占4字节；Integer是包装类存堆，默认null；IntegerCache缓存-128~127对象"
[java-polymorphism]: #java-basics "同一操作作用于不同对象产生不同执行结果。三要素：继承/实现、重写、父类引用指向子类对象"
[java-polymorphism-impl]: #java-basics "编译期看静态类型，运行期通过动态绑定（invokevirtual指令）查找对象实际类型的方法表（vtable）分派执行"
[java-string-diff]: #java-basics "String不可变线程安全(只读)；StringBuilder可变非线程安全性能最高；StringBuffer可变，方法加synchronized线程安全"
[java-string-immutable]: #java-basics "final类+私有final数组(JDK8为char[]，JDK9+为byte[])且无修改方法。保证字符串常量池复用、哈希值缓存及线程安全"
[java-inner-class]: #java-basics "定义在类内部的类。作用：实现多重继承（各继承不同类）、隐藏实现细节、直接访问外部类私有成员"
[java-anonymous-final]: #java-basics "生命周期不一致，内部类对象可能比栈帧存活更久；不能跨栈帧修改变量，编译器通过值拷贝传入，强制final(JDK8起effectively final)保证内外数据一致"
[java-abstract-interface]: #java-basics "抽象类单继承、可有构造器/成员变量/普通方法，强调is-a；接口多实现、变量默认public static final，强调like-a行为契约"
[java-extends-super]: #java-basics "PECS原则：? extends T 上界通配符，只能安全读取(Producer)；? super T 下界通配符，只能安全写入(Consumer)"
[java-static-override]: #java-basics "不能重写。静态成员属于类而非实例，编译期静态绑定；子类同名静态方法仅构成隐藏(Hiding)，无多态性"
[java-final-diff]: #java-basics "final修饰类(不可继承)、方法(不可重写)、变量(常量)；finally异常处理必执行块；finalize对象GC前回调(JDK9已废弃)"
[java-serialize]: #java-basics "对象转字节序列(序列化)及逆过程(反序列化)。用于网络传输、磁盘持久化及跨进程(IPC)传递对象"
[java-serializable-parcelable]: #java-basics "Serializable是Java标准，基于反射+临时对象产生大量GC，适合持久化；Parcelable是Android专用，基于Binder机制（mmap共享内存），内存直接读写效率高，适合IPC，不适合持久化"
[java-static-inner]: #java-basics "不持有外部类引用（避免内存泄漏），仅在外部类需要时加载（实现懒加载单例），独立于外部类实例存在"
[java-four-inner]: #java-basics "成员内部类(依附外部实例)；静态内部类(独立于外部实例)；局部内部类(方法内作用域)；匿名内部类(无类名，常用于单次回调)"
[java-closure-inner]: #java-basics "闭包是捕获外部自由变量的函数(Java Lambda本质是invokedynamic)；局部内部类是完整类结构，捕获外部变量需final"
[java-str-to-int]: #java-basics "Integer.parseInt(返回int)和valueOf(返回Integer，走缓存池)。原理：校验进制与正负号，逐字符减'0'乘10累加并防溢出"
[java-copy]: #java-basics "浅拷贝仅复制基本类型和引用地址，共用内部对象；深拷贝递归复制所有引用对象，完全独立（常用Cloneable或序列化实现）"
[java-enum-iter]: #java-basics "Iterator支持fail-fast并发修改检查及安全remove()；Enumeration是早期只读遍历接口(如Vector)，不支持删除"
[java-charset]: #java-basics "ASCII(1字节)、ISO-8859-1(1字节)、GBK(中文2字节)、UTF-8(变长1~4字节)、UTF-16(2或4字节，Java内存默认)"
[java-utf8-size]: #java-basics "UTF-8常见中文占3字节(生僻字4字节)；Java中int固定占4字节(32位)"

## 集合框架(P0) {#java-collections}

1. ArrayList 和 LinkedList 区别？[💡][java-list-diff]
2. HashMap 底层结构？[💡][java-hashmap-struct]
3. HashMap 扩容机制？[💡][java-hashmap-resize]
4. HashMap 为什么线程不安全？[💡][java-hashmap-unsafe]
5. ConcurrentHashMap 如何保证线程安全？[💡][java-chm-safe]
6. HashMap 和 Hashtable 区别？[💡][java-hashmap-hashtable]
7. HashMap 和 TreeMap 区别？[💡][java-hashmap-treemap]
8. HashSet 实现原理？[💡][java-hashset]
9. 集合框架介绍[💡][java-collection-arch]
10. fail-fast 和 fail-safe 机制区别？[💡][java-fail-fast-safe]
11. ConcurrentHashMap 为什么不允许 null 键和 null 值？[💡][java-chm-no-null]
12. ArrayList 扩容机制与 subList 的坑？[💡][java-arraylist-resize-sublist]

[java-list-diff]: #java-collections "ArrayList基于动态数组，随机访问O(1)，增删需移动元素，省内存；LinkedList基于双向链表，头尾增删O(1)，随机访问O(n)，节点额外占指针内存"
[java-hashmap-struct]: #java-collections "JDK1.8为数组+链表+红黑树。hash扰动(高16位异或低16位)定桶位；链表长度>=8且数组长度>=64转红黑树，退化阈值为6"
[java-hashmap-resize]: #java-collections "默认容量16，负载因子0.75，阈值12；扩容为2倍，通过(e.hash & oldCap)==0判断节点留在原位或移至原索引+oldCap位置"
[java-hashmap-unsafe]: #java-collections "JDK1.7头插法扩容并发易成死循环(环形链表)及数据丢失；JDK1.8尾插法并发put易发生值覆盖及size计数不准"
[java-chm-safe]: #java-collections "JDK1.7采用Segment分段锁；JDK1.8抛弃Segment，改用Node数组+CAS自旋(空桶插入)+synchronized锁链表/红黑树头节点，并发度更高"
[java-hashmap-hashtable]: #java-collections "HashMap非线程安全、允许1个null键和多个null值、初始容量16(2倍扩)；HashTable全表synchronized锁、禁null、初始11(2n+1扩)、已淘汰"
[java-hashmap-treemap]: #java-collections "HashMap基于哈希表，无序，增删查O(1)；TreeMap基于红黑树，按键自然顺序或Comparator排序，操作O(logN)"
[java-hashset]: #java-collections "内部维护一个HashMap实例，元素作为HashMap的Key存储，Value统一填充静态虚拟对象PRESENT，利用Key不可重复保证唯一性"
[java-collection-arch]: #java-collections "两大根接口：Collection(List有序可重复、Set无序唯一、Queue队列)和Map(键值对映射)；外加Collections和Arrays工具类"
[java-fail-fast-safe]: #java-collections "fail-fast(如ArrayList/HashMap)遍历时校验modCount，结构修改抛ConcurrentModificationException；fail-safe(如CopyOnWriteArrayList)基于副本遍历不抛异常"
[java-chm-no-null]: #java-collections "消除并发二义性：get(key)返回null时无法区分是key不存在还是value本就是null；单线程HashMap可用containsKey判断，多线程下存在竞态无法原子判断"
[java-arraylist-resize-sublist]: #java-collections "无参构造延迟到首次add时初始化默认容量10，扩容为1.5倍(old + old>>1)并Arrays.copyOf。subList返回内部视图SubList，不能强转ArrayList，且原列表结构修改会抛ConcurrentModificationException"

## 多线程与并发(P0) {#java-concurrency}

1. 开启线程的几种方式[💡][java-thread-create]
2. 线程和进程的区别？为什么要有线程，而不仅仅有进程？[💡][java-process-thread]
3. run和start方法的区别[💡][java-run-start]
4. 线程的生命周期[💡][java-thread-lifecycle]
5. 线程如何关闭或取消[💡][java-thread-stop]
6. 什么导致线程阻塞[💡][java-thread-block]
7. synchronized 和 Lock 区别[💡][java-sync-lock]
8. volatile 作用？实现原理？ synchronized 的区别[💡][java-volatile]
9. ThreadLocal 原理？[💡][java-threadlocal]
10. 线程池的核心参数？[💡][java-threadpool-params]
11. 线程池的工作原理？[💡][java-threadpool-work]
12. 线程池的拒绝策略有哪些？[💡][java-threadpool-reject]
13. JDK 中默认的几种线程池？[💡][java-executors]
14. ThreadPoolExecutor 如何设置核心线程数？[💡][java-threadpool-size]
15. wait和sleep的区别[💡][java-wait-sleep]
16. 谈谈wait和notify关键字的理解[💡][java-wait-notify]
17. 介绍一下Java中的锁机制？[💡][java-lock]
18. AtomicInteger 原理？[💡][java-atomic]
19. CAS 缺点？[💡][java-cas-cons]
20. AQS 是什么？[💡][java-aqs]
21. 常见的锁，应用场景[💡][java-locks]
22. ReentrantLock 公平锁和非公平锁区别？[💡][java-fair-lock]
23. CountDownLatch 和 CyclicBarrier 区别？[💡][java-latch-barrier]
24. 如何控制某个方法允许并发访问线程的个数？[💡][java-semaphore]
25. 如何让多个线程串行执行？[💡][java-serial-threads]
26. [补充] CompletableFuture 组合编排原理与常用方法？[💡][java-completable-future]
27. [补充] LongAdder 为什么比 AtomicLong 高并发性能更好？[💡][java-longadder]
28. [补充] Java 内存模型（JMM）与 happens-before 原则？[💡][java-jmm-happens-before]
29. [补充] 死锁的四个必要条件及预防与排查方法？[💡][java-deadlock]
30. [补充] StampedLock 乐观读锁原理与适用场景？[💡][java-stampedlock]

[java-thread-create]: #java-concurrency "1.继承Thread重写run；2.实现Runnable接口，直接给线程或提交到线程池；3.实现Callable接口提交到线程池+封装成FutureTask获取返回值;"
[java-process-thread]: #java-concurrency "进程是资源分配基本单位，线程是CPU调度基本单位(共享进程堆和方法区)。线程创建销毁开销小、切换快、通信便捷"
[java-run-start]: #java-concurrency "start()通知JVM向OS申请内核线程并异步执行run()，只能调用一次；直接调run()只是在当前线程同步执行普通方法"
[java-thread-lifecycle]: #java-concurrency "NEW(新建) -> RUNNABLE(就绪/运行) <-> BLOCKED(等锁) / WAITING(无限等) / TIMED_WAITING(超时等) -> TERMINATED(终止)"
[java-thread-stop]: #java-concurrency "废弃stop()；推荐协作式：使用volatile标志位控制循环退出，或调用interrupt()配合isInterrupted()及捕获InterruptedException退出"
[java-thread-block]: #java-concurrency "争抢synchronized锁失败(BLOCKED)、调用object.wait/thread.join/LockSupport.park(WAITING)、thread.sleep/超时wait(TIMED_WAITING)、同步IO读写"
[java-sync-lock]: #java-concurrency "synchronized是JVM关键字，自动释放锁，不可中断；Lock(如ReentrantLock)是API层面，需手动unlock，支持中断、超时、公平锁及多Condition"
[java-volatile]: #java-concurrency "volatile保证可见性和禁止指令重排(内存屏障)，不保证原子性；synchronized保证原子性、可见性和有序性，开销相对更大"
[java-threadlocal]: #java-concurrency "每个Thread维护ThreadLocalMap，Key为弱引用ThreadLocal，Value为强引用值。用完需调remove()防止Value内存泄漏"
[java-threadpool-params]: #java-concurrency "7大参数：corePoolSize核心线程数、maximumPoolSize最大线程数、keepAliveTime空闲存活时间、unit时间单位、workQueue阻塞队列、threadFactory线程工厂、handler拒绝策略"
[java-threadpool-work]: #java-concurrency "任务提交 -> 小于core创建核心线程 -> 满则入workQueue -> 队列满且小于max创建非核心线程 -> 仍满则触发拒绝策略"
[java-threadpool-reject]: #java-concurrency "AbortPolicy(默认抛异常)、CallerRunsPolicy(调用者线程执行)、DiscardPolicy(静默丢弃)、DiscardOldestPolicy(丢弃队首最老任务)"
[java-executors]: #java-concurrency "FixedThreadPool(固定线程无界队列)、SingleThreadExecutor(单线程无界队列)、CachedThreadPool(最大Integer.MAX线程)、ScheduledThreadPool(定时周期)。阿里规范禁用防OOM"
[java-threadpool-size]: #java-concurrency "CPU密集型：N+1(减少上下文切换)；IO密集型：2N 或 N*(1 + 等待时间/计算时间)，需结合压测调整"
[java-wait-sleep]: #java-concurrency "wait属于Object，释放对象锁，需在同步块中调用并由notify唤醒；sleep属于Thread，不释放锁，到期自动恢复"
[java-wait-notify]: #java-concurrency "实现线程间等待/通知协作。调用前必须持有同一对象监视器锁，notify随机唤醒一个WAIT线程进入EntryList重新争锁"
[java-lock]: #java-concurrency "锁的本质（一致性，性能换稳定性）&#10;锁的分类（并发策略：悲/乐观、资源共享:独占/共享、抢占顺序: 公平/非公平、可重入）&#10;底层实现（JVM synchronized+ API 层面的AQS）&#10;选型"
[java-atomic]: #java-concurrency "基于volatile保证可见性 + Unsafe类的CAS(Compare-And-Swap)硬件原子指令实现无锁自旋更新"
[java-cas-cons]: #java-concurrency "1.ABA问题(可用AtomicStampedReference加版本号解决)；2.自旋失败循环时间长CPU开销大；3.只能保证单个共享变量原子性"
[java-aqs]: #java-concurrency "AbstractQueuedSynchronizer，并发同步器基石。内部维护volatile int state状态 + CLH双向虚拟等待队列，子类重写tryAcquire/tryRelease实现独占或共享锁"
[java-locks]: #java-concurrency "悲观锁(synchronized/ReentrantLock，写多)、乐观锁(CAS/版本号，读多)、读写锁(ReentrantReadWriteLock/StampedLock，读多写少)、自旋锁(短耗时任务)"
[java-fair-lock]: #java-concurrency "公平锁按FIFO队列顺序获取锁，吞吐量低但无饥饿；非公平锁(默认)允许新线程直接CAS插队抢锁，减少唤醒切换，吞吐量高"
[java-latch-barrier]: #java-concurrency "CountDownLatch一次性计数器，主线程等N个子线程countDown归零后放行；CyclicBarrier可循环重置，N个线程互相等待到达屏障点再一起执行"
[java-semaphore]: #java-concurrency "使用Semaphore(permits)信号量限流，进入前acquire()获取许可，退出finally中release()归还许可"
[java-serial-threads]: #java-concurrency "1.按顺序调用t1.join()/t2.join()；2.使用单线程线程池Executors.newSingleThreadExecutor()；3.使用CompletableFuture.thenRun()链式编排"
[java-completable-future]: #java-concurrency "基于CompletionStage实现异步回调与任务编排，默认使用ForkJoinPool.commonPool()；常用supplyAsync、thenApply、thenCombine(并行合并)、allOf"
[java-longadder]: #java-concurrency "分段锁思想(空间换时间)：低并发用base变量CAS，高并发分散到Cell[]数组各自累加，sum()汇总结果，极大缓解热点CAS自旋冲突"
[java-jmm-happens-before]: #java-concurrency "JMM抽象线程本地内存与主内存交互；happens-before保证前操作结果对后操作可见(程序顺序、监视器锁、volatile变量、线程启动/终止、传递性规则)"
[java-deadlock]: #java-concurrency "四条件：互斥、请求与保持、不剥夺、循环等待。预防：固定加锁顺序、tryLock设置超时；排查：jstack/jconsole查看线程堆栈死锁报告"
[java-stampedlock]: #java-concurrency "比ReentrantReadWriteLock更快的读写锁：提供tryOptimisticRead()无锁乐观读(返回stamp戳)，读后validate(stamp)校验是否发生写操作，无写冲突免阻塞，不可重入"

## 异常、泛型(P0)、反射、注解 {#java-exceptions-generics-reflection-annotations}

1. Error 和 Exception 区别？[💡][java-error-exception]
2. Java 中的异常体系？[💡][java-exception-tree]
3. 受检异常和非受检异常？[💡][java-checked-unchecked]
4. try-with-resources 作用？[💡][java-try-with-resources]
5. 对泛型的理解？[💡][java-generics]
6. 泛型擦除是什么？[💡][java-generics-erasure]
7. 泛型通配符 ? extends 和 ? super？[💡][java-generics-wildcard]
8. 反射优缺点？[💡][java-reflection-pros-cons]
9. 反射的原理？[💡][java-reflection-principle]
10. 获取 Class 的方式？[💡][java-get-class]
11. 注解保留策略？[💡][java-annotation-retention]

[java-error-exception]: #java-exceptions-generics-reflection-annotations "都继承Throwable。Error是JVM严重系统错误(如OOM、StackOverflowError)，程序无法恢复；Exception是程序可捕获处理的异常"
[java-exception-tree]: #java-exceptions-generics-reflection-annotations "Throwable根类 -> Error 和 Exception；Exception分为RuntimeException(运行时异常)和其他受检异常(如IOException、SQLException)"
[java-checked-unchecked]: #java-exceptions-generics-reflection-annotations "受检异常(Checked)编译期强制try-catch或throws声明；非受检异常(Unchecked，即Error和RuntimeException如NPE)编译期不强制处理"
[java-try-with-resources]: #java-exceptions-generics-reflection-annotations "JDK7语法糖，自动关闭实现AutoCloseable接口的资源，编译期生成finally块调用close()并保留主异常(addSuppressed)"
[java-generics]: #java-exceptions-generics-reflection-annotations "是什么（类型参数化，编译期检查类型，省略类型强转，复用模板代码，）&#10; 怎么实现（伪泛型，类型擦除规则，无法直接new泛型对象，桥接方法，元数据存 Signature 属性表）&#10;型变和通配符（类型不可变，上界、下界）&#10;工程实践（gson、retrofit）"
[java-generics-erasure]: #java-exceptions-generics-reflection-annotations "Java泛型仅存在于编译期类型检查，编译后字节码会擦除类型参数替换为Object或上界类型，并自动插入强转指令(桥接方法保证多态)"
[java-generics-wildcard]: #java-exceptions-generics-reflection-annotations "? extends T限定上界(最高为T)，适合只读集合；? super T限定下界(最低为T)，适合只写集合；无界通配符<?>表示任意类型"
[java-reflection-pros-cons]: #java-exceptions-generics-reflection-annotations "优点：运行时动态获取类信息、解耦框架设计(Spring/Retrofit)；缺点：绕过编译检查、破坏封装、性能略低(无法JIT内联)"
[java-reflection-principle]: #java-exceptions-generics-reflection-annotations "JVM加载类时在方法区生成唯一Class元数据对象，反射通过Class对象获取Method/Field/Constructor元数据并动态调用(Native/字节码生成委托)"
[java-get-class]: #java-exceptions-generics-reflection-annotations "1.类名.class(不触发初始化)；2.对象.getClass()；3.Class.forName(全限定名)(默认触发类初始化)；4.ClassLoader.loadClass()(仅加载不初始化)"
[java-annotation-retention]: #java-exceptions-generics-reflection-annotations "RetentionPolicy三种策略：SOURCE(仅源码保留，如@Override)、CLASS(保留到字节码，默认，如APT)、RUNTIME(运行时保留，反射可读取)"

## IO (P1) {#java-io}

1. BIO、NIO、AIO 区别？[💡][java-io-models]
2. NIO 三大核心？[💡][java-nio-core]
3. select、poll、epoll 区别？[💡][java-epoll]
4. 如何将一个Java对象序列化到文件中？[💡][java-object-to-file]
5. [补充] 零拷贝（Zero-Copy）原理及 Java 实现？[💡][java-zero-copy]

[java-io-models]: #java-io "BIO同步阻塞(一连接一线程)；NIO同步非阻塞(多路复用器轮询就绪事件，一线程处理多连接)；AIO异步非阻塞(OS完成IO后回调通知)"
[java-nio-core]: #java-io "Channel(双向读写通道)、Buffer(缓冲区，ByteBuffer等)、Selector(多路复用器，单线程监听多个Channel的IO事件)"
[java-epoll]: #java-io "select/poll每次需将全量fd拷贝到内核并O(n)线性轮询(select限1024)；epoll通过红黑树管理fd+事件回调就绪链表，O(1)高效触发"
[java-object-to-file]: #java-io "目标类实现Serializable接口 -> 创建FileOutputStream包装为ObjectOutputStream -> 调用writeObject(obj)写入并关闭流"
[java-zero-copy]: #java-io "减少用户态与内核态上下文切换及CPU内存拷贝。通过mmap(内存映射MappedByteBuffer)或sendfile(FileChannel.transferTo直接从内核页缓存发往网卡)"

## JVM (P0) {#java-jvm}

1. JVM 的内存分区?[💡][jvm-memory]
2. 堆和栈区别?[💡][jvm-heap-stack]
3. 对象创建过程？[💡][jvm-object-create]
4. 引用类型？[💡][jvm-references]
5. 垃圾回收算法？[💡][jvm-gc-algo]
6. 如何判断对象可回收？[💡][jvm-gc-root]
7. 垃圾收集器有哪些？[💡][jvm-collectors]
8. CMS 和 G1 区别？[💡][jvm-cms-g1]
9. 类加载机制？[💡][jvm-classloading]
10. 双亲委派模型？[💡][jvm-parent-delegation]
11. 打破双亲委派场景？[💡][jvm-break-delegation]
12. 内存泄漏和内存溢出区别？[💡][jvm-leak-oom]
13. 常见 OOM 场景？[💡][jvm-oom-cases]
14. JVM 调优参数？[💡][jvm-tuning-params]
15. 静态代理和动态代理的区别，什么场景使用？[💡][java-proxy]
16. [补充] synchronized 锁升级过程（对象头 Mark Word）？[💡][jvm-lock-upgrade]
17. [补充] ZGC 低延迟收集器的核心特点？[💡][jvm-zgc]

[jvm-memory]: #java-jvm "线程共享：堆(对象实例)、方法区/元空间(类信息/常量/静态变量)；线程私有：虚拟机栈(栈帧/局部变量)、本地方法栈、程序计数器"
[jvm-heap-stack]: #java-jvm "堆存对象实例，线程共享，动态分配，GC主战场，易OOM；栈存局部变量/方法调用帧，线程私有，自动随方法出栈释放，速度快，易StackOverflow"
[jvm-object-create]: #java-jvm "1.类加载检查；2.堆分配内存(指针碰撞/空闲列表+TLAB线程本地缓冲)；3.内存空间初始化零值；4.设置对象头(Mark Word/类型指针)；5.执行<init>构造方法"
[jvm-references]: #java-jvm "强引用(永不回收)、软引用(SoftReference，内存不足时回收，适合缓存)、弱引用(WeakReference，下次GC必回收，如ThreadLocal/WeakHashMap)、虚引用(PhantomReference，跟踪GC)"
[jvm-gc-algo]: #java-jvm "标记-清除(产生内存碎片)、复制算法(新生代Survivor，无碎片但浪费一半空间)、标记-整理(老年代，移动对象消除碎片)、分代收集"
[jvm-gc-root]: #java-jvm "可达性分析算法：从GC Roots(栈局部变量、静态变量、常量、JNI引用、同步锁持有对象)向下搜索，不可达对象经两次标记后回收(引用计数法无法解决循环引用)"
[jvm-collectors]: #java-jvm "新生代：Serial、ParNew、Parallel Scavenge；老年代：Serial Old、Parallel Old、CMS；整堆收集器：G1、ZGC、Shenandoah"
[jvm-cms-g1]: #java-jvm "CMS基于标记-清除，并发低停顿，但有浮动垃圾和内存碎片；G1将堆划分为独立Region，基于标记-整理，可预测停顿时间模型(MaxGCPauseMillis)"
[jvm-classloading]: #java-jvm "加载(读取字节流生成Class) -> 链接(验证文件格式、准备为静态变量赋零值、解析符号引用转直接引用) -> 初始化(执行<clinit>静态代码块)"
[jvm-parent-delegation]: #java-jvm "类加载请求先逐级委派给父加载器(Bootstrap -> Extension/Platform -> Application)加载，父类无法完成时子类才尝试加载。保证核心类安全与唯一性"
[jvm-break-delegation]: #java-jvm "1.SPI机制(JDBC/JNDI通过线程上下文类加载器逆向委托)；2.Tomcat隔离不同Web应用类；3.热部署/OSGi模块化加载"
[jvm-leak-oom]: #java-jvm "内存泄漏(Memory Leak)是无用对象仍被引用无法GC回收；内存溢出(OOM)是剩余内存不足以分配新对象。大量内存泄漏最终会引发OOM"
[jvm-oom-cases]: #java-jvm "Java heap space(堆对象过多/泄漏)、Metaspace(动态生成大量代理类)、unable to create new native thread(线程创建过多)、Direct buffer memory(堆外内存溢出)"
[jvm-tuning-params]: #java-jvm "-Xms初始堆大小、-Xmx最大堆大小(通常设一致防抖动)、-Xmn新生代大小、-Xss线程栈大小、-XX:+UseG1GC指定收集器、-XX:+HeapDumpOnOutOfMemoryError导出快照"
[java-proxy]: #java-jvm "静态代理编译期手写代理类(一对一)；动态代理运行时生成字节码(JDK基于接口InvocationHandler，CGLIB基于继承子类)，用于AOP日志、事务、Retrofit"
[jvm-lock-upgrade]: #java-jvm "无锁 -> 偏向锁(单线程CAS记录线程ID，JDK15已默认禁用) -> 轻量级锁(多线程交替执行，栈帧Lock Record自旋CAS) -> 重量级锁(竞争激烈升级OS互斥量Mutex)"
[jvm-zgc]: #java-jvm "基于染色指针(Colored Pointers)和读屏障(Load Barrier)，支持并发标记与并发转移，停顿时间控制在亚毫秒级(<1ms)且不随堆大小增长"

## Java 8 ~ 21 新特性 (P1) {#java-modern-features}

1. Lambda 表达式本质？[💡][java8-lambda]
2. 函数式接口？[💡][java8-func-interface]
3. Stream 中间操作和终端操作？[💡][java8-stream]
4. Optional 作用？[💡][java8-optional]
5. 接口默认方法作用？[💡][java8-default-method]
6. [补充] Java 14~21 新特性：Record、Sealed 类与虚拟线程？[💡][java21-features]

[java8-lambda]: #java-modern-features "函数式接口的实例语法糖，编译期通过invokedynamic指令在运行时动态生成实现类，避免产生大量匿名内部类.class文件"
[java8-func-interface]: #java-modern-features "仅包含一个抽象方法的接口(可含default/static方法)，可用@FunctionalInterface校验。四大内置核心：Function、Consumer、Supplier、Predicate"
[java8-stream]: #java-modern-features "中间操作(惰性求值，返回新Stream，如filter/map/sorted)；终端操作(触发实际计算并关闭流，如collect/forEach/reduce/count)"
[java8-optional]: #java-modern-features "容器类用于显式封装可能为null的值，通过orElse/orElseGet/map/ifPresent链式调用替代繁琐判空，减少NullPointerException"
[java8-default-method]: #java-modern-features "接口中用default修饰带实现体的方法，允许在不破坏现有实现类兼容性的前提下为接口扩展新功能(如Collection.stream())"
[java21-features]: #java-modern-features "Record(不可变数据载体自动生成构造/equals/getter)；Sealed类(permits限制可继承子类)；虚拟线程(Project Loom，JVM调度轻量级纤程，大幅提升IO并发吞吐)"

## 设计模式(P1) {#java-design-patterns}

1. 单例模式的写法? 双重检查锁为什么加 volatile ?[💡][dp-singleton]
2. 工厂模式和抽象工厂区别？[💡][dp-factory]
3. 代理模式应用？[💡][dp-proxy]
4. 观察者模式应用？[💡][dp-observer]

[dp-singleton]: #java-design-patterns "常见写法：饿汉式、静态内部类(推荐懒加载)、枚举(防反射/反序列化)、双重检查锁(DCL)。DCL加volatile是为禁止new对象时的指令重排(防止拿到半初始化对象)"
[dp-factory]: #java-design-patterns "工厂方法模式针对单一产品等级结构(一个工厂造一类产品)；抽象工厂模式针对多个产品族(一个工厂创建一套配套相关产品)"
[dp-proxy]: #java-design-patterns "在不修改目标对象前提下增强功能或控制访问。典型应用：Spring AOP切面、Retrofit接口动态代理、RPC远程调用存根、延迟加载"
[dp-observer]: #java-design-patterns "定义一对多依赖，主题状态变更时自动通知所有观察者。典型应用：EventBus、LiveData、RxJava、Android广播与监听回调"

## 手写代码 {#java-coding}

1. 手写单例（双重检查锁）[💡][code-dcl]
2. 手写 LRU[💡][code-lru]
3. 手写生产者消费者[💡][code-prod-cons]
4. 手写线程池核心逻辑[💡][code-threadpool]
5. 手写快速排序[💡][code-quicksort]

[code-dcl]: #java-coding "class Singleton { private static volatile Singleton instance; private Singleton(){} public static Singleton getInstance(){ if(instance==null){ synchronized(Singleton.class){ if(instance==null) instance=new Singleton(); } } return instance; } }"
[code-lru]: #java-coding "class LRUCache<K,V> extends LinkedHashMap<K,V> { private final int cap; public LRUCache(int cap){ super(cap, 0.75f, true); this.cap = cap; } protected boolean removeEldestEntry(Map.Entry<K,V> eldest){ return size() > cap; } }"
[code-prod-cons]: #java-coding "BlockingQueue<Integer> q = new ArrayBlockingQueue<>(10); // 生产者: q.put(item); 消费者: int v = q.take(); (或用 ReentrantLock + notFull/notEmpty 两个 Condition 配合 while 循环 await/signalAll)"
[code-threadpool]: #java-coding "提交任务 execute(Runnable r): 若 workerCount < corePoolSize 则 addWorker(r, true); 否则 workQueue.offer(r); 队列满则 addWorker(r, false) 创建非核心线程; 若达 maximumPoolSize 则执行 reject(r)。Worker 循环从 queue.take() 取任务执行"
[code-quicksort]: #java-coding "void quickSort(int[] a, int l, int r){ if(l>=r) return; int i=l, j=r, p=a[l]; while(i<j){ while(i<j && a[j]>=p) j--; a[i]=a[j]; while(i<j && a[i]<=p) i++; a[j]=a[i]; } a[i]=p; quickSort(a,l,i-1); quickSort(a,i+1,r); }"
