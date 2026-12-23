# Kotlin知识点速记

## Kotlin 基础语法(P0) {#kotlin-basics}

1. Kotlin 与 Java 的主要语法差异有哪些？[💡][kotlin-syntax]  
2. Kotlin 中有哪些基础类型，和 Java 有何不同？[💡][kotlin-data-type]  
3. `val` 和 `var` 有什么区别？[💡][kotlin-var-val]  
4. `const val` 和 `val` 区别？[💡][kotlin-const-val]  
5. Kotlin 如何处理可空类型？[💡][kotlin-null-safety]  
6. Kotlin 空安全实现原理？[💡][kotlin-null-safety-principle]  
7. `is` 和 `as` 用来做什么？[💡][kotlin-is-as]  
8. `!!` 和 `?.` 区别？[💡][kotlin-nullable-if]  
9. `?:`(Elvis操作符) 的作用？[💡][kotlin-elvis]  
10. 平台类型 `T!` 是什么？[💡][kotlin-platform-type]  
11. `lateinit` 和 `by lazy` 区别？[💡][kotlin-lazy-lateinit]  
12. `==` 和 `===` 区别？[💡][kotlin-equals]  
13. `Nothing`、`Unit`、`Any` 区别？[💡][kotlin-nothing-unit-any]  
14. `Nothing?` 有什么用？[💡][kotlin-nullable-nothing]  
15. Kotlin 如何写字符串模板？[💡][kotlin-string-template]  
16. Kotlin 数组和集合有什么区别？[💡][kotlin-array-list]  
17. Kotlin 如何对集合进行函数式操作？[💡][kotlin-collection]  
18. Kotlin 的类型系统支持关系类型吗？[💡][kotlin-type-relation]  
19. Kotlin 中的关键字 inline / crossinline / noinline 有什么用？[💡][kotlin-function-inline]  
20. Kotlin 中什么是高阶函数？[💡][kotlin-advanced-function]  
21. Kotlin 中如何定义 Lambda 表达式？[💡][kotlin-lambda]  
22. Kotlin 中的匿名函数与 Lambda 有什么区别？[💡][kotlin-anonymous-function]  
23. Kotlin 的闭包特性是什么？[💡][kotlin-closure]  
24. Kotlin 中的 `with`、`let`、`apply`、`run`、`also` 有何区别？[💡][kotlin-internal-function]  
25. `takeIf` 和 `takeUnless` 的作用是什么？[💡][kotlin-take]  
26. 什么是尾递归优化（tailrec）？[💡][kotlin-tailrec]  
27. Kotlin 如何支持函数类型声明？[💡][kotlin-function-type-declaration]  
28. Kotlin 函数默认参数和命名参数如何使用？[💡][kotlin-function-default-params]  
29. Kotlin 如何调用 Java 代码？[💡][kotlin-calls-java]  
30. Java 如何调用 Kotlin？有哪些限制？[💡][kotlin-called-from-java]  
31. Kotlin 如何处理 Java 的 `null` 值？[💡][kotlin-java-null]  
32. Kotlin 如何兼容 Java 的 `SAM` 接口？[💡][kotlin-java-sam]  
33. Kotlin 中的 `@JvmStatic`、`@JvmField`、`@JvmOverloads` 有什么作用？[💡][kotlin-java-annotation]  
34. 如何使用 Kotlin 写工具类供 Java 调用？[💡][kotlin-java-utils]  
35. Kotlin 写的 API 对 Java 开发者的友好建议？[💡][kotlin-java-api]  

[kotlin-syntax]: #kotlin-basics "1. 无分号、变量空安全、类型推断、没有static(伴生对象替代)、when 表达式&#10; 2. 方法默认public、类默认不可继承、内部类不持有外部类引用&#10; 3. 高阶函数、扩展函数、委托、类扩展函数、类型别名&#10; 4. 数据类、密封类、枚举类&#10; 5.*本质是语法糖，编译成class和 Java 完全互通"
[kotlin-data-type]: #kotlin-basics "1、Byte/Short/Int/Long/Float/Double/Boolean/Char&#10; 2、编译后映射基本类型，可空/泛型映射包装类型&#10; 3. *语法相同，自动拆装箱"
[kotlin-var-val]: #kotlin-basics "var可变，val不可变；初始化差异； *val非常量，对象仍然可变"
[kotlin-const-val]: #kotlin-basics "const val是编译期常量，只能在顶层或类属性，会内联，val可以有自定义的getter"
[kotlin-null-safety]: #kotlin-basics "编译期检查，T?和T，?. ?: !! requireNotNull()/checkNotNull() 类型转换as/as? 扩展函数 平台类型T!和Java互操作"
[kotlin-null-safety-principle]: #kotlin-basics "注解、函数入口处Intrinsics检查、?.等操作符变成条件判断、*平台类型不校验"
[kotlin-is-as]: #kotlin-basics "is类型检查，as类型转换。&#10;is可以做自动类型推断*"
[kotlin-nullable-if]: #kotlin-basics "!!是断言抛异常、?.安全调用"
[kotlin-elvis]: #kotlin-basics "左值null返回右值，否则返回左值"
[kotlin-platform-type]: #kotlin-basics "Java 中的类型在 Kotlin 中未知，Kotlin中可空非空都有可能。Kotlin中空指针主要来源"
[kotlin-lazy-lateinit]: #kotlin-basics "lateinit用于var，非空属性，延迟手动赋值&#10; by lazy是属性委托，在第一次被使用时执行代码块，可指定线程安全模式"
[kotlin-equals]: #kotlin-basics "==是值比较等同于 Java 的equals&#10;===是引用比较，等同于 Java 的=="
[kotlin-nothing-unit-any]: #kotlin-basics "Nothing：任意类型的子类型，无法实例化，常用于函数标记异常&#10;Unit 类似于 Java 中的void，表示函数无返回值，全局单例&#10; Any：所有非空类型的父类，类似于 Java 的 Object 类"
[kotlin-nullable-nothing]: #kotlin-basics "表示值只能是null的类型"
[kotlin-string-template]: #kotlin-basics "用$符号，${name}"
[kotlin-array-list]: #kotlin-basics "数组定长、对应Java原生数组，基本类型&#10;集合分可变和不可变、可变集合可扩容、通常装箱、只读集合编译后仍然是可变"
[kotlin-collection]: #kotlin-basics "map、flatMap、filter、forEach、fold、reduce、groupBy、sortedBy、associate"
[kotlin-type-relation]: #kotlin-basics "不支持类似于TS中的 String|Number，但是支持泛型的型变"
[kotlin-function-inline]: #kotlin-basics "inline，内联函数，只能修饰函数，支持reified保留泛型，*会暴漏私有成员，编译期有限制&#10;noinline，只能修饰lambda参数，禁用内联&#10;crossinline，禁止非局部返回"
[kotlin-advanced-function]: #kotlin-basics "函数参数或返回值是函数的函数"
[kotlin-lambda]: #kotlin-basics "{n: Int -> n + 1}"
[kotlin-anonymous-function]: #kotlin-basics "写法差异，lambda不能指定返回值类型，只能用带标签的return，匿名函数不能拖尾，单参数不能简写"
[kotlin-closure]: #kotlin-basics "lambda或匿名函数类访问修改外部变量，Java 不能修改。&#10;原理：Ref包装实现跨栈修改&#10; 核心特性：非捕获生成单例、捕获型生成 Function 对象，内联消除中间对象&#10;隐患：内存泄漏、线程安全"
[kotlin-internal-function]: #kotlin-basics "let: it，返回最后一行&#10;also: it，本身;&#10;with: 多一个参数，this，最后一行&#10;run:this，返回最后一行；&#10;apply: this，返回本身"
[kotlin-take]: #kotlin-basics "takeIf正取，takeUnless反取"
[kotlin-tailrec]: #kotlin-basics "递归语句在最后，编译器优化成循环，*仅限直接尾递归"
[kotlin-function-type-declaration]: #kotlin-basics "普通函数、匿名函数、可空函数类型、带接受者函数类型、挂起函数类型、高阶返回类型"
[kotlin-function-default-params]: #kotlin-basics "fun foo(x: Int = 0, y: Int = 100)，使用 foo(b = 10)"
[kotlin-calls-java]: #kotlin-basics "字节码层面100%兼容，注意：平台类型的空安全、集合的可变性、主动捕获异常、关键字冲突、符合SAM替换成lambda、属性前缀setter/getter、运算符重载"
[kotlin-called-from-java]: #kotlin-basics "默认参数、伴生对象、类属性补全、顶层成员、异常处理、数组类型、异常加注解。内联函数带reified参数无法调用"
[kotlin-java-null]: #kotlin-basics "平台类型 T!，用可空类型接收"
[kotlin-java-sam]: #kotlin-basics "Java接口，在Kotlin中用lambda；Kotlin接口用fun interface"
[kotlin-java-annotation]: #kotlin-basics "@JvmStatic: 伴生对象生成静态方法&#10;@JvmField: 不生成getter/setter&#10;@JvmOverloads:函数默认值重载"
[kotlin-java-utils]: #kotlin-basics "object 或者 companion object + @JvmStatic、顶层函数用@JvmName、避免暴露 value class和默认参数"
[kotlin-java-api]: #kotlin-basics "伴生对象@JvmStatic、函数默认参数@JvmOverloads、异常@Throw、函数别名@JvmName&#10;避免value class、默认参数、内联函数、顶层函数直接暴露"

## 类、对象、委托(P0) {#kotlin-classes-objects-delegation}

1. Kotlin 中类的默认修饰符是什么？[💡][kotlin-class-access]  
2. Kotlin 支持多类继承吗？[💡][kotlin-inherit]  
3. Kotlin 如何实现方法重写？[💡][kotlin-override]  
4. Kotlin 是否支持方法重载（函数重载）？[💡][kotlin-overload]  
5. Kotlin 中如何定义抽象类和接口？[💡][kotlin-abstact-class-interface]  
6. 什么是 `data class`？[💡][kotlin-data-class]  
7. `data class`编译后能自动生成什么方法？[💡][kotlin-data-class-method]  
8. `data class` 有什么要求？[💡][kotlin-data-class-require]  
9. 什么是 `sealed class`？适合什么场景？[💡][kotlin-sealed-class]  
10. `data object` 和 `object` 区别？[💡][kotlin-data-object]  
11. `object` 对象声明和对象表达式区别？[💡][kotlin-object-expresssion]  
12. 伴生对象(`companion object`)有什么用？[💡][kotlin-companion-object]  
13. Kotlin 如何定义单例？[💡][kotlin-singleton]  
14. Kotlin 中是否支持内部类？[💡][kotlin-inner-class]  
15. 嵌套类和内部类有什么区别？[💡][kotlin-nested-class]  
16. `inner class` 如何访问外部类？[💡][kotlin-outer-class]  
17. `value class` 是什么？[💡][kotlin-value-class]  
18. `value class` 何时装箱？[💡][kotlin-value-class-boxed]  
19. `typealias` 和 `value class` 区别？[💡][kotlin-typealias]  
20. Kotlin 支持委托机制吗？[💡][kotlin-delegate]  
21. 属性委托需要实现什么？[💡][kotlin-props-delegate]  
22. `by lazy` 线程安全模式有哪几种？[💡][kotlin-by-lazy-thread-safe]  
23. `observable` 和 `vetoable` 区别？[💡][kotlin-observable-vetoable]  
24. `provideDelegate` 作用？[💡][kotlin-provide-delegate]  
25. 类委托底层实现原理？[💡][kotlin-class-delegate]  
26. 密封类和枚举区别？[💡][kotlin-sealed-enum-class]  
27. 密封接口和密封类选择？[💡][kotlin-sealed-interface-class]  
28. Java 的枚举与 Kotlin 的 `enum class`、`sealed class` 有何差异？[💡][kotlin-sealed-enum-class-diff]  

[kotlin-class-access]: #kotlin-classes-objects-delegation "默认public，还有internal、protected、private，internal是模块可见，但是有个例外是test能访问main"
[kotlin-inherit]: #kotlin-classes-objects-delegation "和 Java 一样，类仅支持单继承，支持实现多个接口。接口可以继承多个接口。"
[kotlin-override]: #kotlin-classes-objects-delegation "open类，方法前加override（强制），加 final 禁止子类重写。属性也可以重写"
[kotlin-overload]: #kotlin-classes-objects-delegation "方法名相同，参数不同"
[kotlin-abstact-class-interface]: #kotlin-classes-objects-delegation "abstrace class 和 interface，抽象类不加open子类可以继承，接口可以有默认实现"
[kotlin-data-class]: #kotlin-classes-objects-delegation "数据类，主构造函数中声明的属性自动生成equals/hashCode/copy/toString/componentN方法"
[kotlin-data-class-method]: #kotlin-classes-objects-delegation "equals/hashCode/copy/toString/componentN，仅主构造函数中声明的属性生成"
[kotlin-data-class-require]: #kotlin-classes-objects-delegation "主构造函数至少有一个属性，全部是val/var，不能abstract/open/innner/sealed"
[kotlin-sealed-class]: #kotlin-classes-objects-delegation "密封类，所有的子类必须在编译期确定且在同一个包内。适用有限状态：网络请求结果状态、UI 状态、when枚举"
[kotlin-data-object]: #kotlin-classes-objects-delegation "data object 会生成equals/hashCode/toString"
[kotlin-object-expresssion]: #kotlin-classes-objects-delegation "对象声明是单例，对象表达式每调用一次就生成一个对象，*对象表达式有闭包，对象声明没有"
[kotlin-companion-object]: #kotlin-classes-objects-delegation "提单Java的static，成员可以通过类名访问，单例的，*每个类最多有一个"
[kotlin-singleton]: #kotlin-classes-objects-delegation "object Singleton，相当于静态内部类"
[kotlin-inner-class]: #kotlin-classes-objects-delegation "增加inner关键字，持有外部引用，使用this@Outer访问外部类"
[kotlin-nested-class]: #kotlin-classes-objects-delegation "嵌套类：静态，不持有外部引用&#10;内部类：inner 关键字，持有外部引用"
[kotlin-outer-class]: #kotlin-classes-objects-delegation "直接访问，冲突时使用this@Outer访问外部类"
[kotlin-value-class]: #kotlin-classes-objects-delegation "内联类，对基本类型进行封装，多数场景编译成基本类型，避免装箱保证类型安全，*可以init校验、可以实现接口"
[kotlin-value-class-boxed]: #kotlin-classes-objects-delegation "可空、泛型、接口引用、数组元素、反射"
[kotlin-typealias]: #kotlin-classes-objects-delegation "typealias只是编译期别名，无类型安全检查&#10;value class是真实的类名，会有类型检查; 有init和其他方法，可以封装业务规则与行为"
[kotlin-delegate]: #kotlin-classes-objects-delegation "属性委托和类委托"
[kotlin-props-delegate]: #kotlin-classes-objects-delegation "val实现 getValue，var实现 getValue 和 setValue；可实现 `ReadWriteProperty`"
[kotlin-by-lazy-thread-safe]: #kotlin-classes-objects-delegation "SYNCHRONIZED 线程安全&#10; PUBLICATION，使用 CAS 可多次初始化，仅第一次有效&#10; NONE，无锁"
[kotlin-observable-vetoable]: #kotlin-classes-objects-delegation "observable 可观察属性，vetoable 返回 false 可以阻止赋值"
[kotlin-provide-delegate]: #kotlin-classes-objects-delegation "属性声明时就校验的逻辑，早于getValue和setValue，*用来做属性名校验、注入等"
[kotlin-class-delegate]: #kotlin-classes-objects-delegation "字节码生成private final的字段保存委托对象，如果没有重写，转发接口方法"
[kotlin-sealed-enum-class]: #kotlin-classes-objects-delegation "枚举类每个值都是单例&#10;密封类子类可带不同数据，`when` 穷举，更加灵活"
[kotlin-sealed-interface-class]: #kotlin-classes-objects-delegation "需多继承用接口，需构造器状态用类"
[kotlin-sealed-enum-class-diff]: #kotlin-classes-objects-delegation "Java 枚举可带方法和字段，Kotlin `enum class` 类似；密封类 Java 没有类似的实现，Java 15 加了 sealed 关键字和密封类类似"

## 扩展、内联、泛型(P0) {#kotlin-extensions-inline-generics}

1. 扩展函数原理？[💡][kotlin-ext-principle]  
2. 扩展函数能访问私有成员吗？[💡][kotlin-ext-private]  
3. `inline` 作用？[💡][kotlin-inline-effect]  
4. `noinline` 和 `crossinline` 区别？[💡][kotlin-noinline-crossinline]  
5. `reified` 作用？[💡][kotlin-reified-effect]  
6. `reified` 限制？[💡][kotlin-reified-limit]  
7. 什么是 Kotlin 逆变 `in`、协变 `out`?[💡][kotlin-in-out]  
8. 为什么协变限制写入，逆变限制读取?[💡][kotlin-variance-rw]  
9. `List<out T>` 为什么协变？[💡][kotlin-list-out]  
10. `MutableList` 型变？[💡][kotlin-mutablelist-variance]  
11. 泛型擦除是什么？[💡][kotlin-type-erasure]  

[kotlin-ext-principle]: #kotlin-extensions-inline-generics "静态解析，编译成静态方法，第一个参数为接收者对象，无多态性（看声明类型）"
[kotlin-ext-private]: #kotlin-extensions-inline-generics "不能，本质是外部静态方法，只能访问 public/internal 成员"
[kotlin-inline-effect]: #kotlin-extensions-inline-generics "消除高阶函数 Lambda 对象分配与调用开销；配合 reified 实现泛型实化"
[kotlin-noinline-crossinline]: #kotlin-extensions-inline-generics "noinline 禁用指定 lambda 内联（可当对象传递）；crossinline 允许内联但禁止非局部 return"
[kotlin-reified-effect]: #kotlin-extensions-inline-generics "配合 inline 在运行期保留泛型具体类型，可直接 is/as 判断或获取 T::class.java"
[kotlin-reified-limit]: #kotlin-extensions-inline-generics "必须配合 inline 使用；Java 无法调用；不能用于类或属性声明"
[kotlin-in-out]: #kotlin-extensions-inline-generics "out 协变（生产者，类似 ? extends T），子类型可赋给父类型&#10;in 逆变（消费者，类似 ? super T），父类型可赋给子类型"
[kotlin-variance-rw]: #kotlin-extensions-inline-generics "保证类型安全：协变只读防止写入不匹配子类型；逆变只写防止读取到未知父类型"
[kotlin-list-out]: #kotlin-extensions-inline-generics "List 是只读接口，仅提供读取方法（生产者），无写入风险"
[kotlin-mutablelist-variance]: #kotlin-extensions-inline-generics "不变（Invariant），既读又写，不支持协变或逆变"
[kotlin-type-erasure]: #kotlin-extensions-inline-generics "编译期检查泛型类型，字节码中擦除为原始类型（如 Any/Object）"

## 协程 Coroutine(P0) {#kotlin-coroutines}

1. Kotlin 中的协程是什么？基本使用方式有哪些？[💡][coro-what]  
2. Kotlin 中的协程和线程的区别？[💡][coro-vs-thread]  
3. Kotlin 协程的核心概念有哪些？[💡][coro-core-concepts]  
4. 什么是结构化并发（Structured Concurrency）？有什么优点？[💡][coro-structured]  
5. Kotlin 的协程是基于什么实现的？是语言层面的语法糖还是库层实现？[💡][coro-impl]  
6. 协程和线程使用场景？[💡][coro-scenario]  
7. 如何取消协程？ `Job.cancel()` 的原理是什么？[💡][coro-cancel]  
8. `NonCancellable` 作用？[💡][coro-noncancellable]  
9. 协程取消是协作式的吗？[💡][coro-cooperative-cancel]  
10. 如何将协程切换到主线程？协程是怎么在多线程间切换上下文的？[💡][coro-switch-thread]  
11. `CoroutineDispatcher` 有哪些常用实现？它们适合什么场景？[💡][coro-dispatcher]  
12. 什么是 `CoroutineContext`？你是否自定义过上下文元素？[💡][coro-context]  
13. 协程作用域 `CoroutineScope`是什么？为什么建议在适当作用域中启动协程？[💡][coro-scope]  
14. `supervisorScope` 和 `coroutineScope` 的区别？[💡][coro-scope-diff]  
15. 什么是 `ViewModelScope`？为何要使用它？[💡][coro-viewmodelscope]  
16. 什么是挂起函数（suspend function）？它和普通函数的本质区别是什么？[💡][coro-suspend-fn]  
17. `suspend` 修饰函数能否独立调用？[💡][coro-suspend-call]  
18. 挂起函数执行过程中如果不检查取消，会发生什么？如何改进？[💡][coro-no-cancel-check]  
19. `suspend` 原理是什么？[💡][coro-suspend-principle]  
20. 协程是如何实现挂起和恢复的？底层原理知道多少？[💡][coro-suspend-resume]  
21. 协程和线程、线程池之间的关系？是如何调度执行的？[💡][coro-threadpool]  
22. 如何优雅地做协程任务的并发控制？[💡][coro-concurrency-control]  
23. `launch`、`async`、`runBlocking` 有什么区别？使用场景？[💡][coro-builders]  
24. 如何用 `async` 并发执行两个耗时任务，并收集它们的结果？[💡][coro-async-collect]  
25. `runBlocking` 在 Android 中能否用？什么时候用它是合理的？[💡][coro-runblocking]  
26. `async`、`await`、`join`的区别是什么？[💡][coro-async-await-join]  
27. 什么是 `SupervisorJob`？与普通 `Job` 有何区别？何时用它？[💡][coro-supervisorjob]  
28. `Job`、`Deferred` 区别是什么？[💡][coro-job-deferred]  
29. `Job` 底层是怎么实现轻量和线程安全？[💡][coro-job-threadsafe]  
30. `withContext` 和 `launch` 的区别？用法场景如何区分？[💡][coro-withcontext-launch]  
31. 怎么写一个能自动超时的协程操作？你用过 `withTimeout()` 吗？[💡][coro-withtimeout]  
32. `withTimeout` 和 `withTimeoutOrNull` 区别？[💡][coro-withtimeout-diff]  
33. `Mutex` 和 `synchronized` 区别？[💡][coro-mutex-sync]  
34. `Channel` 和 `Flow` 区别？[💡][coro-channel-flow]  
35. 如何处理协程中的异常？协程中的异常是如何传播的？如何捕获？[💡][coro-exception]  
36. 如何在 Android 中优雅处理协程异常？[💡][coro-android-exception]  
37. `CoroutineExceptionHandler` 是如何工作的？在哪些场景有效？[💡][coro-ceh]  
38. `isActive()`、`ensureActive()`、`yield()` 这些函数你用过吗？各自作用？[💡][coro-active-yield]  
39. 你在项目中是如何使用协程的？是否与 `ViewModel`、`LiveData`、`Flow` 结合使用？[💡][coro-project-usage]  
40. `viewModelScope` 和 `lifecycleScope` 分别是什么？为何推荐使用它们？[💡][coro-vm-lc-scope]  
41. 你用过 `LiveData` + `Coroutine` 的组合吗？如何处理生命周期？[💡][coro-livedata]  
42. 协程在 `Activity` 被销毁后仍在运行，会发生什么问题？如何避免？[💡][coro-activity-destroy]  
43. 你有一个网络请求 + 本地缓存的场景，怎么用协程实现？需要考虑并发和取消。[💡][coro-net-cache]  
44. 启动多个协程，如果其中某个失败，其他协程怎么办？如何控制它们的取消策略？[💡][coro-multi-cancel]  
45. 协程为什么可能导致内存泄漏？你遇到过吗？[💡][coro-memory-leak]  
46. 为什么说协程虽然轻量，但不是免费线程？过度使用有什么风险？[💡][coro-not-free]  
47. 协程在 Android 中的常见坑有哪些？[💡][coro-android-pitfalls]  
48. Kotlin 的协程如何从 Java 调用？[💡][coro-from-java]  
49. 如何在 Activity / Fragment 中感知协程生命周期？[💡][coro-lifecycle-aware]  
50. Kotlin 协程 + Retrofit 请求方式是怎样的？[💡][coro-retrofit]  
51. [补充] `Dispatcher.Main` 与 `Dispatcher.Main.immediate` 区别？[💡][coro-main-immediate]  
52. [补充] `SupervisorScope` 与 `SupervisorJob` 异常处理差异？[💡][coro-supervisor-diff]  

[coro-what]: #kotlin-coroutines "用户态轻量级线程框架，用同步代码写异步逻辑。通过 CoroutineScope.launch / async 启动，withContext 切换线程"
[coro-vs-thread]: #kotlin-coroutines "线程由OS内核调度、栈内存大(MB级)、切换开销高；协程由JVM/库调度、挂起不阻塞线程、内存占用极小(KB级)"
[coro-core-concepts]: #kotlin-coroutines "CoroutineScope(作用域)、CoroutineContext(上下文)、Job(生命周期句柄)、Dispatcher(调度器)、suspend(挂起函数)"
[coro-structured]: #kotlin-coroutines "父协程管理所有子协程生命周期：父取消则子全取消，子异常默认向上传播取消父协程，父等待所有子完成，防泄漏"
[coro-impl]: #kotlin-coroutines "语言层提供 suspend 关键字与 CPS 状态机编译转换；标准库提供 Continuation 基础接口；kotlinx.coroutines 库实现调度器、Scope 等高层 API"
[coro-scenario]: #kotlin-coroutines "协程适合高并发异步 IO(网络/数据库)、多任务编排、UI 线程安全切换；重度 CPU 密集型计算底层仍依赖线程池并行"
[coro-cancel]: #kotlin-coroutines "调用 job.cancel() 将状态置为 Cancelling，向所有子 Job 传播取消，并在下一个挂起点抛出 CancellationException 终止执行"
[coro-noncancellable]: #kotlin-coroutines "不可取消的 Job 上下文，配合 withContext(NonCancellable) 用于 finally 块中执行必须完成的挂起清理操作(如关闭资源/写日志)"
[coro-cooperative-cancel]: #kotlin-coroutines "是。取消不会强行中断线程，需挂起函数(如 delay/withContext)或代码主动检测 isActive/ensureActive 响应取消"
[coro-switch-thread]: #kotlin-coroutines "使用 withContext(Dispatchers.Main) 切回主线程。原理：Dispatcher 拦截 Continuation(interceptContinuation)，将恢复任务 post 到目标线程队列/Handler"
[coro-dispatcher]: #kotlin-coroutines "Main(Android主线程UI)、IO(64+弹性线程池，网络/磁盘)、Default(CPU核心数线程池，计算/排序)、Unconfined(不限制线程，慎用)"
[coro-context]: #kotlin-coroutines "以 Element 为节点的不可变索引集合(类似 Map+Set)，包含 Job、Dispatcher、CoroutineName、CoroutineExceptionHandler。可继承 AbstractCoroutineContextElement 自定义"
[coro-scope]: #kotlin-coroutines "绑定协程生命周期的边界容器。绑定组件生命周期(如 viewModelScope)可在页面销毁时自动取消协程，避免内存泄漏与无效回调"
[coro-scope-diff]: #kotlin-coroutines "两者都会挂起等待子协程完成；coroutineScope 子异常会取消兄弟和父协程；supervisorScope 子异常独立，不影响兄弟和父协程"
[coro-viewmodelscope]: #kotlin-coroutines "Jetpack 提供的绑定 ViewModel 的扩展属性(SupervisorJob + Dispatchers.Main.immediate)，在 ViewModel.onCleared() 时自动取消"
[coro-suspend-fn]: #kotlin-coroutines "可被暂停并在稍后恢复而不阻塞底层线程的函数。本质多了一个隐式 Continuation 参数，只能在协程或其他挂起函数中调用"
[coro-suspend-call]: #kotlin-coroutines "不能直接在普通函数调用，必须处于协程体内或其他 suspend 函数中(需编译器传入 Continuation)"
[coro-no-cancel-check]: #kotlin-coroutines "密集循环若无挂起点且不检查状态，cancel() 后仍会继续运行直到结束。改进：循环中调用 ensureActive()、yield() 或判断 isActive"
[coro-suspend-principle]: #kotlin-coroutines "CPS(续体传递风格)变换：编译器为 suspend 函数增加 Continuation 参数，函数体编译为基于 label 的有限状态机(switch-case)"
[coro-suspend-resume]: #kotlin-coroutines "遇到挂起点返回 COROUTINE_SUSPENDED 标志释放线程；异步完成后调用 continuation.resumeWith(result)，状态机根据保存的 label 恢复局部变量并继续执行"
[coro-threadpool]: #kotlin-coroutines "协程运行在 Dispatcher 封装的线程池上(IO 和 Default 共享底层 CoroutineScheduler 线程池)，挂起时线程归还池中执行其他协程"
[coro-concurrency-control]: #kotlin-coroutines "1.async + awaitAll 并发聚合；2.Semaphore(permits) 限制最大并发数；3.Mutex 互斥锁保护共享状态；4.Channel 生产者消费者队列"
[coro-builders]: #kotlin-coroutines "launch：启动无返回值协程返回 Job；async：启动有返回值协程返回 Deferred(via await)；runBlocking：阻塞当前线程直至内部协程完成"
[coro-async-collect]: #kotlin-coroutines "val d1 = async { task1() }; val d2 = async { task2() }; val res = d1.await() + d2.await() (或 awaitAll(d1, d2))"
[coro-runblocking]: #kotlin-coroutines "Android 主线程严禁使用(会阻塞 UI 导致 ANR)。仅适合单元测试、命令行 main 函数或极少数底层同步桥接场景"
[coro-async-await-join]: #kotlin-coroutines "async 创建并发任务返回 Deferred；await() 挂起等待结果并抛出异常；join() 仅挂起等待 Job 执行完毕不关心返回值"
[coro-supervisorjob]: #kotlin-coroutines "监督作业，子协程异常不会向上传播取消父 Job 和其他子 Job。适合独立并行任务(如多个互不影响的页面模块请求)"
[coro-job-deferred]: #kotlin-coroutines "Deferred 继承自 Job，是带泛型返回值的 Job，额外提供 await() 方法获取异步计算结果"
[coro-job-threadsafe]: #kotlin-coroutines "JobSupport 内部通过单个 atomicfu 原子引用(_state)维护状态机与完成回调链表，利用 CAS 无锁自旋实现高并发线程安全"
[coro-withcontext-launch]: #kotlin-coroutines "launch 异步启动新并行协程(不阻塞当前协程)；withContext 串行切换上下文并挂起等待结果返回(类似简化版 async+await)"
[coro-withtimeout]: #kotlin-coroutines "使用 withTimeout(timeMillis) { ... }，超时自动取消内部协程并抛出 TimeoutCancellationException"
[coro-withtimeout-diff]: #kotlin-coroutines "超时后 withTimeout 抛出 TimeoutCancellationException；withTimeoutOrNull 不抛异常，直接返回 null"
[coro-mutex-sync]: #kotlin-coroutines "synchronized 阻塞当前 OS 线程且不支持挂起函数；Mutex.withLock 挂起协程不阻塞线程，轻量无死锁风险(不可重入)"
[coro-channel-flow]: #kotlin-coroutines "Channel 是热数据管道，点对点通信(单播)，无订阅者也会发送(可能挂起)；Flow 是冷数据流，支持多订阅者及丰富声明式操作符"
[coro-exception]: #kotlin-coroutines "try-catch 包裹挂起代码；launch 异常默认向上传播至根协程触发 CoroutineExceptionHandler；async 异常延迟到调用 await() 时抛出"
[coro-android-exception]: #kotlin-coroutines "1.Repository 层封装 Result<T> 密封类统一返回成功/失败；2.顶层 Scope 配置 CoroutineExceptionHandler 兜底；3.使用 supervisorScope 隔离局部异常"
[coro-ceh]: #kotlin-coroutines "上下文异常处理器，仅在作为根协程的 launch(或 SupervisorJob 直接子协程)未捕获异常退出时触发，无法阻止协程取消，对 async 无效"
[coro-active-yield]: #kotlin-coroutines "isActive：布尔属性检查协程是否活跃；ensureActive()：若已取消立即抛 CancellationException；yield()：出让当前线程执行权给同调度器其他协程并检查取消"
[coro-project-usage]: #kotlin-coroutines "Repository 用 suspend/Flow 暴露数据 -> ViewModel 在 viewModelScope 中 collect/更新 StateFlow -> UI 层 repeatOnLifecycle 安全收集渲染"
[coro-vm-lc-scope]: #kotlin-coroutines "viewModelScope 绑定 ViewModel(onCleared 取消，适合数据加载)；lifecycleScope 绑定 Activity/Fragment(onDestroy 取消，适合 UI 收集)"
[coro-livedata]: #kotlin-coroutines "使用 liveData { emit(...) } 构建器或 flow.asLiveData()，自动感知生命周期，在活跃状态启动、超时取消以节省资源"
[coro-activity-destroy]: #kotlin-coroutines "若用 GlobalScope 会导致持有 Activity 引用引发内存泄漏及更新已销毁 UI 崩溃。应使用 lifecycleScope 或 viewModelScope 自动取消"
[coro-net-cache]: #kotlin-coroutines "方案1(先缓存后网络)：Flow 先 emit 缓存再 emit 网络结果；方案2(竞速)：select 表达式监听两个 async，谁先返回取谁并 cancel 另一个"
[coro-multi-cancel]: #kotlin-coroutines "默认 coroutineScope 下任一失败全部取消；若需互不影响，外层改用 supervisorScope 或 SupervisorJob，并为每个子协程单独 try-catch"
[coro-memory-leak]: #kotlin-coroutines "1.使用 GlobalScope 持有 View/Activity 强引用；2.协程内死循环未响应 cancel()；3.在 Flow/Channel 回调中长期持有外部 Context"
[coro-not-free]: #kotlin-coroutines "协程仍需分配 Continuation 状态机对象、上下文及占用线程池资源；海量无节制启动会导致内存飙升、调度排队及 GC 压力"
[coro-android-pitfalls]: #kotlin-coroutines "1.滥用 GlobalScope；2.在 launch 中 try-catch 包裹整个 launch 块(捕获不到内部异步异常)；3.supervisorScope 内直接抛异常未处理导致崩溃；4.用 launchWhenStarted 仅挂起不取消上游 Flow"
[coro-from-java]: #kotlin-coroutines "1.Kotlin 侧封装 CompletableFuture(future { ... }) 供 Java 调用；2.将 suspend 函数包装为普通回调接口；3.严禁直接传 Continuation"
[coro-lifecycle-aware]: #kotlin-coroutines "使用 lifecycleScope.launch 配合 repeatOnLifecycle(Lifecycle.State.STARTED) { flow.collect { ... } }，在 ON_START 启动、ON_STOP 自动取消"
[coro-retrofit]: #kotlin-coroutines "Retrofit 2.6+ 原生支持 suspend 接口方法，内部自动切换异步线程执行网络请求并在主线程恢复返回结果，无需 Call 包装"
[coro-main-immediate]: #kotlin-coroutines "Dispatcher.Main 总是通过 Handler.post 将任务排入主线程消息队列；Main.immediate 若当前已在主线程则立即同步执行，避免额外调度延迟"
[coro-supervisor-diff]: #kotlin-coroutines "supervisorScope 直接子协程未捕获异常会触发当前上下文的 CoroutineExceptionHandler；而带 SupervisorJob 的子协程需自身设置 Handler 才会生效"

## Flow（P0） {#kotlin-flow}

1. 什么是 Flow？与传统协程有何区别？[💡][flow-what]  
2. Flow 的基本使用方式有哪些？[💡][flow-basic]  
3. Flow 的异常处理方式？[💡][flow-exception]  
4. Flow 默认在哪个线程执行？如何切换上下文？[💡][flow-thread]  
5. 冷流（cold flow）与热流（hot flow）的区别？[💡][flow-cold-hot]  
6. 什么是 `SharedFlow` 和 `StateFlow`？它们的区别？[💡][flow-shared-state]  
7. `StateFlow` 和 `LiveData` 区别？[💡][flow-stateflow-livedata]  
8. 如何取消 `Flow` 的收集？[💡][flow-cancel]  
9. Flow 的背压策略如何控制？[💡][flow-backpressure]  
10. 什么是 `Channel`? 与 `Flow` 的区别？[💡][flow-channel-diff]  
11. 如何用 `Channel` 实现并发消息处理？[💡][flow-channel-concurrent]  
12. `SharedFlow` 和 `Channel` 区别？[💡][flow-sharedflow-channel]  
13. `flatMapLatest` 和 `flatMapMerge` 区别？[💡][flow-flatmap]  
14. `buffer`、`conflate`、`collectLatest` 区别？[💡][flow-buffer-conflate]  
15. `flowOn` 和 `buffer` 区别？[💡][flow-flowon-buffer]  
16. `shareIn` 和 `stateIn` 区别？[💡][flow-sharein-statein]  
17. `SharingStarted` 策略？[💡][flow-sharing-started]  
18. `callbackFlow` 作用？[💡][flow-callbackflow]  
19. `retry` 和 `retryWhen` 区别？[💡][flow-retry]  
20. `catch` 能捕获下游异常吗？[💡][flow-catch-downstream]  
21. 如何使用 Kotlin Flow 结合 LiveData？[💡][flow-with-livedata]  
22. 在 Jetpack Compose 中如何使用协程与 Flow？[💡][flow-in-compose]  
23. Android 中为何 prefer Flow over LiveData？[💡][flow-prefer-over-livedata]  
24. Jetpack Compose 中如何实现 UI 与 State 解耦？[💡][flow-compose-decouple]  
25. [补充] `StateFlow` 为什么需要初始值且自带防抖？[💡][flow-stateflow-init]  

[flow-what]: #kotlin-flow "基于协程的响应式异步数据流，支持按顺序发射多个值(传统 suspend 函数只能返回单个值)"
[flow-basic]: #kotlin-flow "构建器(flow/flowOf/asFlow) -> 中间操作符(map/filter/flowOn) -> 末端操作符(collect/first/toList)触发执行"
[flow-exception]: #kotlin-flow "使用 .catch { e -> ... } 声明式捕获上游异常(可 emit 降级值)，或用 try-catch 包裹 collect 捕获上下游所有异常"
[flow-thread]: #kotlin-flow "默认继承收集器(collect)所在的协程上下文(Context Preservation)；使用 flowOn(Dispatchers.IO) 仅改变其上游操作符的执行线程"
[flow-cold-hot]: #kotlin-flow "冷流(Flow)：无收集者不执行，每次 collect 独立触发生产；热流(StateFlow/SharedFlow)：无论有无订阅者都存在，多订阅者共享同一数据源"
[flow-shared-state]: #kotlin-flow "SharedFlow 是通用热流(无初始值、可配置 replay/缓冲区、适合一次性事件)；StateFlow 继承自 SharedFlow，必须有初始值、replay=1 且自带防抖(适合 UI 状态)"
[flow-stateflow-livedata]: #kotlin-flow "StateFlow 必须设初始值、自带防抖、纯 Kotlin 跨平台、需配合 repeatOnLifecycle 感知生命周期；LiveData 可无初始值、不防抖、绑定 Android 主线程"
[flow-cancel]: #kotlin-flow "Flow 遵循协程协作式取消，取消收集所在的协程 Job 即可自动取消整个 Flow 的生产与收集"
[flow-backpressure]: #kotlin-flow "天然支持挂起背压(消费者慢时自动挂起 emit)；也可通过 buffer(缓冲)、conflate(丢弃旧值只留最新)、collectLatest(取消未完成消费)调节"
[flow-channel-diff]: #kotlin-flow "Channel 是热通信原语(生产消费一对一单播)；Flow 是冷数据流(声明式操作符链，多收集者各自独立执行)"
[flow-channel-concurrent]: #kotlin-flow "创建 Channel(capacity)，启动多个生产者协程 send()，启动多个消费者协程 for(msg in channel) 并发争抢消费消息(扇出 Fan-out)"
[flow-sharedflow-channel]: #kotlin-flow "SharedFlow 是广播模式(所有订阅者同时收到同一份数据)；Channel 是队列模式(每条数据仅被其中一个消费者取走)"
[flow-flatmap]: #kotlin-flow "flatMapLatest：新值到来时立即取消上一个未完成的内部流(适合搜索联想)；flatMapMerge：并发收集所有内部流并合并结果(不保证顺序)"
[flow-buffer-conflate]: #kotlin-flow "buffer：启动独立协程缓冲所有数据不丢弃；conflate：跳过中间未处理数据，消费者只取最新值；collectLatest：新值到达直接取消正在执行的旧 collect 块"
[flow-flowon-buffer]: #kotlin-flow "两者都会启动协程并发执行上下游；flowOn 改变上游 Dispatcher 线程，buffer 保持原线程仅增加通道缓冲区实现解耦提速"
[flow-sharein-statein]: #kotlin-flow "将冷流转为热流：shareIn 返回 SharedFlow(可配 replay)，stateIn 返回 StateFlow(必须传入 initialValue 初始状态)"
[flow-sharing-started]: #kotlin-flow "Eagerly(立即启动永不停止)、Lazily(首个订阅者出现启动永不停止)、WhileSubscribed(5000)(无订阅者延迟5秒停止，完美适配屏幕旋转)"
[flow-callbackflow]: #kotlin-flow "将传统多回调 Listener API 转为冷流，内部通过 trySend 发射数据，并强制要求调用 awaitClose { unregister() } 释放回调防泄漏"
[flow-retry]: #kotlin-flow "retry(retries) { predicate } 简化重试；retryWhen { cause, attempt -> ... } 提供异常原因与当前重试次数，可灵活实现指数退避延迟"
[flow-catch-downstream]: #kotlin-flow "不能。catch 遵循上游异常透明性原则，只能捕获其调用位置上游的异常，无法捕获下游或 collect 内部异常(可用 onEach + catch 替代)"
[flow-with-livedata]: #kotlin-flow "使用 flow.asLiveData() 转为 LiveData(内部自动管理协程生命周期与超时取消)，或 LiveData.asFlow() 转为 Flow"
[flow-in-compose]: #kotlin-flow "StateFlow 使用 collectAsStateWithLifecycle() 转为 Compose State 驱动重组；一次性事件(SharedFlow)在 LaunchedEffect 中 collect 处理"
[flow-prefer-over-livedata]: #kotlin-flow "1.跨平台纯 Kotlin 无 Android 依赖；2.丰富背压与线程切换操作符；3.无主线程限制，复杂数据转换可在后台线程完成；4.结构化并发更安全"
[flow-compose-decouple]: #kotlin-flow "单向数据流(UDF) + 状态提升(State Hoisting)：ViewModel 暴露不可变 StateFlow<UiState>，无状态 Composable 接收 state 与 onEvent 回调"
[flow-stateflow-init]: #kotlin-flow "UI 渲染任何时刻都需要确定状态因此强制初始值；内部通过 equals 对比新旧值，相同则跳过发射，避免无效 UI 刷新与重组"

## DSL (P2) {#kotlin-dsl}

1. DSL 核心？[💡][dsl-core]  
2. `@DslMarker` 作用？[💡][dsl-marker]  
3. `apply` 和 `also` 区别？[💡][dsl-apply-also]  
4. `let`、`run`、`with` 区别？[💡][dsl-let-run-with]  
5. Kotlin DSL 在 Android 中有哪些应用？[💡][dsl-android-usage]  

[dsl-core]: #kotlin-dsl "带接收者的 Lambda 表达式(T.() -> Unit)、扩展函数、中缀调用(infix)、运算符重载(invoke)及尾随 Lambda 语法"
[dsl-marker]: #kotlin-dsl "限制 DSL 嵌套作用域的隐式接收者访问，防止内层 Lambda 误调用外层接收者方法，必须显式使用 this@Outer"
[dsl-apply-also]: #kotlin-dsl "均返回接收者对象本身(适合链式构建)；apply 内部用 this(适合对象属性初始化)，also 内部用 it(适合附加日志/副作用校验)"
[dsl-let-run-with]: #kotlin-dsl "均返回 Lambda 最后一行结果；let 用 it(常配合 ?. 判空)，run 用 this(扩展函数)，with(obj) 用 this(非扩展函数，批量调用 obj 方法)"
[dsl-android-usage]: #kotlin-dsl "Gradle 构建脚本(build.gradle.kts)、Jetpack Compose 声明式 UI、Navigation 路由配置、Anko/SQLDelight 等类型安全构建器"

## 集合与标准函数（P1） {#kotlin-collections-standard-functions}

1. Sequence 和 Iterable 区别？[💡][kotlin-sequence-iterable]  
2. fold 和 reduce 区别？[💡][kotlin-fold-reduce]  
3. associate 和 associateBy 区别？[💡][kotlin-associate]  
4. groupBy 返回什么？[💡][kotlin-group-by]  

[kotlin-sequence-iterable]: #kotlin-collections-standard-functions "Iterable 是及早求值(Eager)，每步操作生成中间集合(横向执行)；Sequence 是惰性求值(Lazy)，末端操作才逐元素垂直流水线执行，大数据量链式操作零中间集合开销"
[kotlin-fold-reduce]: #kotlin-collections-standard-functions "fold 接受初始值(initial)，空集合安全且返回类型可与元素不同；reduce 以首个元素为初始值，空集合会抛 UnsupportedOperationException"
[kotlin-associate]: #kotlin-collections-standard-functions "associate 传入转换函数返回 Pair<K, V> 自定义键值；associateBy 仅指定 Key 选择器，Value 默认为原元素本身(重复 Key 后者覆盖前者)"
[kotlin-group-by]: #kotlin-collections-standard-functions "返回 Map<K, List<T>>，按 keySelector 分组并将同组所有元素收集到对应的 List 中"

## Java 互操作（P1） {#kotlin-java-interop}

1. Kotlin 调 Java 平台类型风险？[💡][kotlin-platform-type-risk]  
2. Java 调 Kotlin 非空参数传 null？[💡][kotlin-java-call-null]  
3. Kotlin 可空性如何传给 Java？[💡][kotlin-parse-nullable-to-java]  
4. `@JvmOverloads` 作用？[💡][kotlin-jvm-overloads-annotation]  
5. `@Throws` 作用？[💡][kotlin-jvm-throws-annotation]  
6. `@JvmName` 作用？[💡][kotlin-javmname-annotation]  
7. `@JvmSuppressWildcards` 作用？[💡][kotlin-jvm-supress-wildcards-annotation]  
8. `fun interface` 作用？[💡][kotlin-fun-interface]  

[kotlin-platform-type-risk]: #kotlin-java-interop "平台类型(T!)编译器不做空安全检查，若当非空类型使用且 Java 实际返回 null，会在运行时直接触发 NullPointerException"
[kotlin-java-call-null]: #kotlin-java-interop "Kotlin 编译器会在非空参数方法入口自动插入 Intrinsics.checkNotNullParameter 断言，Java 传入 null 会立即抛出 NullPointerException"
[kotlin-parse-nullable-to-java]: #kotlin-java-interop "Kotlin 编译器在生成的字节码中自动为非空参数/返回值添加 @NotNull 注解，为可空类型添加 @Nullable 注解供 Java IDE 与静态检查识别"
[kotlin-jvm-overloads-annotation]: #kotlin-java-interop "为带有默认参数值的 Kotlin 函数或构造函数生成多个重载方法字节码，方便 Java 端按需省略参数调用"
[kotlin-jvm-throws-annotation]: #kotlin-java-interop "Kotlin 无受检异常，加 @Throws(IOException::class) 会在字节码方法签名中声明 throws，使 Java 调用方能捕获受检异常"
[kotlin-javmname-annotation]: #kotlin-java-interop "指定生成的 JVM 类名或方法名，常用于修改顶层函数所在的 FileKt 类名，或解决泛型擦除后相同字节码签名冲突"
[kotlin-jvm-supress-wildcards-annotation]: #kotlin-java-interop "抑制 Kotlin 泛型型变自动生成的通配符(? extends / ? super)，防止 Java 调用或 Dagger/Retrofit 注入时类型不匹配"
[kotlin-fun-interface]: #kotlin-java-interop "声明 Kotlin 函数式接口(SAM 接口，仅含一个抽象方法)，允许 Kotlin 调用方直接使用 Lambda 表达式实例化"

## 反射、KSP、编译期（P2） {#kotlin-reflection-ksp-compilation}

1. Kotlin 反射和 Java 反射区别？[💡][kotlin-reflect-diff]  
2. KSP 和 KAPT 区别？[💡][kotlin-ksp-kapt]  
3. K2 编译器是什么？[💡][kotlin-k2]  
4. value class 编译后字节码？[💡][kotlin-value-bytecode]  
5. inline 函数字节码？[💡][kotlin-inline-bytecode]  

[kotlin-reflect-diff]: #kotlin-reflection-ksp-compilation "Java 反射仅识别 JVM 字节码概念；Kotlin 反射(kotlin-reflect 独立库)额外支持可空性、默认参数、属性委托、扩展函数、伴生对象及 data class 特性，体积较大"
[kotlin-ksp-kapt]: #kotlin-reflection-ksp-compilation "KAPT 需生成 Java 存根(Stub)再运行 javac 注解处理器，编译极慢；KSP 直接解析 Kotlin 符号表(AST)，无需生成存根，编译速度提升 2 倍以上"
[kotlin-k2]: #kotlin-reflection-ksp-compilation "Kotlin 2.0 全新前端编译器，基于 FIR(Frontend IR)统一数据结构，前端编译速度提升 2 倍，支持更智能的跨模块类型推断与空安全分析"
[kotlin-value-bytecode]: #kotlin-reflection-ksp-compilation "非装箱场景直接拆包为底层基本类型(如 Int)，构造函数转为静态方法，成员函数编译为带底层类型首参的静态方法"
[kotlin-inline-bytecode]: #kotlin-reflection-ksp-compilation "编译器将 inline 函数体及传入的非 noinline Lambda 代码直接复制内联展开到调用处字节码中，消除方法栈帧与匿名类分配"

## Compose (P1) {#kotlin-compose}

1. 声明式 UI 和命令式区别？[💡][compose-declarative]  
2. 重组是什么？[💡][compose-recomposition]  
3. remember 和 rememberSaveable 区别？[💡][compose-remember]  
4. derivedStateOf 作用？[💡][compose-derivedstateof]  
5. LaunchedEffect、DisposableEffect、SideEffect 区别？[💡][compose-effects]  
6. [补充] 状态提升（State Hoisting）是什么？[💡][compose-state-hoisting]  
7. [补充] Compose 重组作用域与智能跳过（Skippable）条件？[💡][compose-skippable]  
8. [补充] `CompositionLocal` 作用与原理？[💡][compose-compositionlocal]  

[compose-declarative]: #kotlin-compose "命令式通过 View 引用手动操作属性变更(易状态不一致)；声明式描述 UI = f(State)，状态改变时框架自动对比并刷新对应 UI"
[compose-recomposition]: #kotlin-compose "当 Composable 读取的 State 发生变化时，Compose 自动重新执行受影响的最小范围 Composable 函数以更新 UI 树(SlotTable)的过程"
[compose-remember]: #kotlin-compose "remember 将对象缓存在组合(SlotTable)中跨重组保留，配置变更(屏幕旋转)会丢失；rememberSaveable 额外存入 SavedInstanceState，配置变更与进程重建后仍保留"
[compose-derivedstateof]: #kotlin-compose "将高频变化的一个或多个 State 派生计算为低频变化的 State(仅当计算结果真正改变时才触发读取方重组)，常用于列表滚动状态判断"
[compose-effects]: #kotlin-compose "LaunchedEffect：进入组合或 key 变化时启动协程，退出自动取消；DisposableEffect：需要 onDispose 清理资源的副作用(如注册监听)；SideEffect：每次重组成功后同步非 Compose 状态"
[compose-state-hoisting]: #kotlin-compose "将 Composable 内部状态移至调用方，通过传入 value: T 和 onValueChange: (T) -> Unit 实现无状态组件，遵循单向数据流，便于复用与测试"
[compose-skippable]: #kotlin-compose "返回 Unit 的非内联 Composable 构成独立重组作用域；当所有参数均为稳定类型(Stable/Immutable/基本类型)且 equals 相等时，重组会智能跳过该函数"
[compose-compositionlocal]: #kotlin-compose "沿组合树隐式向下传递数据(如 LocalContext、MaterialTheme)，避免层层参数透传；支持 staticCompositionLocalOf(变化全树重组)和 compositionLocalOf(仅读取处重组)"

## 手写代码 {#kotlin-coding}

1. 手写 `safeCast` 类型转换[💡][code-safecast]  
2. 手写 `by lazy` 线程安全[💡][code-bylazy]  
3. 手写 `observable` 委托[💡][code-observable]  
4. 手写 `startActivity<T>`[💡][code-startactivity]  
5. 手写 `debounce` 简化版[💡][code-debounce]  
6. 手写 `repeatOnLifecycle` 简化版[💡][code-repeatonlifecycle]  

[code-safecast]: #kotlin-coding "inline fun <reified T> Any?.safeCast(): T? = this as? T"
[code-bylazy]: #kotlin-coding "class SafeLazy<out T>(initializer: () -> T) : Lazy<T> { private var init: (() -> T)? = initializer; @Volatile private var _v: Any? = Any(); override val value: T get() { val v1 = _v; if (v1 !== Any()) return v1 as T; return synchronized(this) { val v2 = _v; if (v2 !== Any()) v2 as T else init!!().also { _v = it; init = null } } }; override fun isInitialized() = _v !== Any() }"
[code-observable]: #kotlin-coding "fun <T> observable(init: T, onChange: (T, T) -> Unit) = object : ReadWriteProperty<Any?, T> { private var v = init; override fun getValue(thisRef: Any?, prop: KProperty<*>) = v; override fun setValue(thisRef: Any?, prop: KProperty<*>, value: T) { val old = v; v = value; onChange(old, value) } }"
[code-startactivity]: #kotlin-coding "inline fun <reified T : Activity> Context.startActivity(block: Intent.() -> Unit = {}) { startActivity(Intent(this, T::class.java).apply(block)) }"
[code-debounce]: #kotlin-coding "fun <T> Flow<T>.myDebounce(waitMs: Long): Flow<T> = channelFlow { var job: Job? = null; collect { v -> job?.cancel(); job = launch { delay(waitMs); send(v) } } }"
[code-repeatonlifecycle]: #kotlin-coding "suspend fun Lifecycle.myRepeatOnLifecycle(state: Lifecycle.State, block: suspend CoroutineScope.() -> Unit) = coroutineScope { var job: Job? = null; val obs = LifecycleEventObserver { _, e -> if (e == Lifecycle.Event.upTo(state)) job = launch(block = block) else if (e == Lifecycle.Event.downFrom(state)) { job?.cancel(); job = null } }; addObserver(obs); try { awaitCancellation() } finally { removeObserver(obs); job?.cancel() } }"
