# 泛型

## 泛型类与泛型函数

在 Kotlin 中，使用尖括号 `<T>` 来声明类型参数。编译器通常能根据传入的参数自动推断类型，无需显式指定。

```kotlin
// 1. 泛型类
class Box<T>(val item: T)

// 2. 泛型接口
interface Repository<T> {
    fun getById(id: Int): T
}

// 3. 泛型函数（类型参数放在 fun 关键字之后）
fun <T> singletonList(item: T): List<T> {
    return listOf(item)
}

fun main() {
    val box = Box("Hello") // 编译器自动推断为 Box<String>
    val list = singletonList(42) // 自动推断为 List<Int>
}
```

## 型变

型变：当两个类型存在父子关系时，由它们组成的复杂类型（如泛型容器 `List<T>`）之间是否也存在父子关系。

### 声明处型变（in 逆变、out 协变）

在默认情况下，Kotlin 的泛型是不型变（Invariant）的，即 `List<String>` 并不是 `List<Any>` 的子类型。为了解决类型安全下的多态问题，Kotlin 引入了声明处型变（借鉴了 Joshua Bloch 的 PECS 原则：Producer-Extends, Consumer-Super）

| 关键字 | 概念 | 角色定位 | 限制与规则 | Java 对应概念 |
| --- | --- | --- | --- | --- |
| `out` | 协变（Covariance） | 生产者（Producer） | 只能作为返回值输出，不能作为函数参数写入。若 A 是 B 的子类，则 `Producer<A>` 是 `Producer<B>` 的子类 | `? extends T` |
| `in` | 逆变（Contravariance） | 消费者（Consumer） | 只能作为函数参数写入，不能作为返回值输出。若 A 是 B 的子类，则 `Consumer<B>` 是 `Consumer<A>` 的子类 | `? super T` |

### 使用处型变（类型投影）

使用一个本身不支持声明处型变的类（如同时支持读写的 `Array<T>`）时，可以在使用处通过投影限制其行为，在参数声明中添加 out 或 in。

```kotlin
// 限制 from 数组只能读取，不能写入，从而允许传入 Array<Int> 给 Array<Any>
fun copy(from: Array<out Any>, to: Array<Any>) { ... }
```

### 星号投影（*）

如果不关心具体类型实参时，使用 * 代替（类似 Java 的 ?）。

- 对于 `Foo<out T : TUpper>`，`Foo<*>` 等价于 `Foo<out TUpper>`（可安全读取 TUpper）。
- 对于 `Foo<in T>`，`Foo<*>` 等价于 `Foo<in Nothing>`（不可安全写入任何值）。

## 泛型约束

**单一上界** `:`

使用冒号 `:` 指定上界，默认上界为 `Any?`（代表允许可空类型）。

```kotlin
// T 必须是 Number 或其子类（非空）
fun <T : Number> doubleValue(value: T): Double = value.toDouble()
```

**多上界约束** `where`

当一个类型参数需要同时满足多个条件时，使用 `where` 子句（其中最多只能有一个类，其余必须是接口）。

```kotlin
fun <T> copyWhenGreater(list: List<T>, threshold: T): List<String>
    where T : CharSequence,
          T : Comparable<T> {
    return list.filter { it > threshold }.map { it.toString() }
}
```

**绝对非空类型**  

使用 `T & Any` 可以强制将可能可空的泛型参数约束为非空类型（常用于与 Java 泛型代码互操作）。

## 类型擦除与 `reified` 具体化

与 Java 相同，Kotlin 的泛型信息在编译期进行检查，而在运行时会被擦除（例如 `List<String>` 和 `List<Int>` 在运行时都是 List），因此常规情况下无法在运行时执行 `is T` 判断或获取 `T::class`。

但 Kotlin 提供了一个强大的解决方案：将 `inline`（内联函数）与 `reified`（具体化）关键字结合使用。因为内联函数在编译时会直接将字节码复制到调用处，编译器知道调用点的实际类型，从而保留了类型信息。

```kotlin
// 必须同时使用 inline 和 reified
inline fun <reified T> isInstanceOf(value: Any): Boolean {
    return value is T // 合法！运行时可直接判断类型
}

inline fun <reified T> printClassName() {
    println(T::class.java.simpleName) // 合法！可直接获取 Class 对象
}

fun main() {
    println(isInstanceOf<String>("Kotlin")) // 输出: true
    printClassName<Int>() // 输出: Integer
}
```

*⚠️注意*：由于依赖内联展开机制，带 reified 的函数无法直接从 Java 代码中调用。

## 底层原理

Kotlin 泛型在编译为 JVM 字节码时，依然严格遵循 Java 的“类型擦除（Type Erasure）”机制，但为了支持其特有的语法糖（如 out/in 型变、reified 具体化和泛型约束），Kotlin 编译器在生成字节码时做了额外的转换与元数据记录。

### 类型擦除与上界替换

在 JVM 运行时，不存在真正的泛型类（如 `Box<String>` 和 `Box<Int>` 在 JVM 中都是同一个 `Box.class`）。编译器会将所有泛型参数替换为它们的上界（Upper Bound）。

- **未指定上界**（默认 `<T>`，上界为 `Any?`，或指定 `<T : Any>`）：字节码中直接替换为 java/lang/Object。
- **指定具体上界**（如 `<T : Number>`）：字节码中直接替换为 java/lang/Number。

代码里从 `Box<String>` 中取出元素时，字节码底层实际上是从 Object 强转而来的：

```kotlin
// Kotlin 源码
val box = Box("Hello")
val str: String = box.item
```

编译后：

```java
// 反编译后的等效 Java 字节码逻辑
Box box = new Box("Hello");
String str = (String) box.getItem(); // 编译器自动插入 checkcast 指令
```

### 反射获取泛型的原理

虽然运行时类型被擦除了，但是通过反射（如 Gson、Retrofit 或 kotlin-reflect）依然能获取泛型参数信息，是因为编译器在 .class 文件中保留了两份静态元数据：

- **JVM Signature 属性**：符合 Java 规范，记录了类、方法或字段的原始泛型签名（例如 `LBox<Ljava/lang/String;>;`），供 `java.lang.reflect` 读取。
- **@Metadata 注解**：Kotlin 编译器会在每个生成的类上添加 `@Metadata` 注解，用 Protobuf 格式压缩存储了 Kotlin 特有的类型信息（如可空性、in/out 声明处型变等），供 `kotlin-reflect` 使用。

### 桥接方法（Bridge Methods）与多态保证

当子类继承泛型父类并指定具体类型时，由于类型擦除，父子类的方法签名在字节码层面会不一致。为了维持多态，编译器会自动生成一个合成的桥接方法（ACC_BRIDGE + ACC_SYNTHETIC）：

```kotlin
open class Node<T>(var data: T)

class IntNode(data: Int) : Node<Int>(data) {
    // 重写父类方法，参数变为具体的 Int
    override fun setData(data: Int) { ... }
}
```

在 IntNode 的字节码中，实际上存在两个 setData 方法：

```java
// 1. 我们在 Kotlin 中编写的具体方法
public void setData(int data) { ... }

// 2. 编译器自动生成的桥接方法（重写父类的 setData(Object)）
public synthetic bridge void setData(Object data) {
    this.setData((Integer) data); // 强转后委托给真实方法
}
```

### reified 的字节码内联替换

常规泛型函数在字节码中只有一份，类型参数已被擦除；而带有 `inline` + `reified` 的函数，编译器在编译期会执行代码展开（Inlining），并将泛型指令直接替换为调用处的具体类字面量：

```kotlin
// Kotlin 源码
inline fun <reified T> isType(value: Any): Boolean = value is T

fun test() {
    val res = isType<String>(123)
}
```

编译后，test() 方法的字节码中根本没有调用 isType 函数，而是直接展开为：

```java
// 反编译后的等效 Java 代码
public final void test() {
    Object value$iv = 123;
    // T 被直接替换成了具体的 String.class（字节码为 instanceof java/lang/String）
    boolean res = value$iv instanceof String; 
}
```

这也是 `reified` 函数在 Java 中无法直接调用，且生成的字节码在签名中会被标记为 ACC_SYNTHETIC 防止误用的原因。

### in / out 型变在字节码中的体现

**声明处型变**  

如 `class Producer<out T>` 在类定义的 `Signature` 属性中直接擦除为 `<T:Ljava/lang/Object;>`（Java 语法不支持声明处型变），但当它作为方法参数或返回值暴露给 Java 时，Kotlin 编译器会自动将其转换，生成带通配符的签名（例如将 `Producer<String>` 的参数自动编译为 `Producer<? extends String>`，除非使用 `@JvmSuppressWildcards` 禁用）。

**使用处型变（类型投影）**  

如 `Array<out Number>` 在字节码的方法签名中会直接映射为 Java 的通配符 `? extends java.lang.Number`。

---

*参考*  

[1] Kotlin 官方文档文档中文版 [泛型：in、out、where](https://book.kotlincn.net/text/generics.html). Accessed, 2026-12-01.  
[2] 菜鸟教程. [Kotlin 泛型](https://www.runoob.com/kotlin/kotlin-generics.html). Accessed, 2026-12-01.  
[3] osc_5a2e1c28. [深入理解Kotlin泛型编程](https://my.oschina.net/emacs_9081785/blog/17946814). OSCHINA, 2025-03-19.  
