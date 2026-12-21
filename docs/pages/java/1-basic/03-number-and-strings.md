# 数字和字符串

## 数字

数字类的继承关系

![数字的继承关系](../../../img/numbers.png)

大体上分为3类

**包装类型**  

Byte、Short、Integer、Long、FLoat、Double这6个类对应相应的基本类型，和基本类型可以互相拆箱和装箱

**大数**  

BigInteger和BigDecimal是java.math包中的类，其作用是为了精确表示浮点数，以及整数的大数计算

**原子操作类**  

AutomaticInteger、AutomaticLong、Scripted64这几个类是java.util.concurrent.atomic包中的类，用来处理原子性操作的。

基本类型的自增和自减操作，实际上是可以拆解成n=n+1(或n=n-1)，不具备原子性，因此增加了原子类来做原子性的计算。

除了图中列出的几个，还有AutomaticBoolean等原子类，只是不继承Number。

## 字符串

### String*

Java 中 String 是一个 final 类型的类，官网文档上说它算是基本类型，但是它是一个类。

早期的 jdk 版本中，String 底层是通过char[]来保存字符的，从java 9开始，底层已经替换成 byte[] 了。

创建字符串的方式有2种：

```Java
String s1 = "abc";
String s2 = new String("abs");
```

**常量池**  

Java中的字符串常量池(String Pool)是存储在堆中的中的字符串池。

![字符串常量池](../../../img/string-pool.png)

如果直接通过""创建的字符串时，会先从常量池中找，如果存在，则返回返回其引用，否则会先在常量池中创建对象。通过new String()的方式创建的字符串则会在堆中创建新的字符串对象。调用intern()方法可以将字符串放入到常量池中。

使用常量池的好处是复用了对象，减少了对象的内存占用。

**字符串的操作**  

- 拼接  
    1、通过concat方法；  
    2、通过+，如果拼接的字符串都是已知的常量，编译器会优化成常量，否则会优化成 StringBuilder 拼接；  

    两种方法都会创建新的字符串对象。

- 分割 -- slipt
- 截取 -- subString
- 替换 -- replace、replaceAll、replaceFirst
- 查找 -- constains、indexOf、lastIndexOf、starstWith、endWith

**hashCode**  

String.hashCode() 采用的是基于 31 的多项式滚动哈希算法（Polynomial Rolling Hash），并将计算结果缓存在 String 对象内部的 hash 字段中。

对于长度为 \(n\) 的字符串 \(s\)，其哈希值的计算公式为：
\(hash=s[0]\cdot 31^{n-1}+s[1]\cdot 31^{n-2}+\dots +s[n-1]\cdot 31^{0}\)

```java
    public int hashCode() {
        int h = hash;
        // BEGIN Android-changed: Implement in terms of charAt().
        /*
        if (h == 0 && value.length > 0) {
            hash = h = isLatin1() ? StringLatin1.hashCode(value)
                                  : StringUTF16.hashCode(value);
         */
        final int len = length();
        if (h == 0 && len > 0) {
            for (int i = 0; i < len; i++) {
                h = 31 * h + charAt(i);
            }
            hash = h;
        // END Android-changed: Implement in terms of charAt().
        }
        return h;
    }
```

hashCode 选 31 主要有三个原因：

- 它是奇质数，能避免偶数位移造成的低位信息丢失并降低哈希冲突；
- 31 * i 可以被 JVM 优化为位运算 (i << 5) - i，执行效率极高；
- 它的大小适中，既能把哈希值充分散开，又不会在计算中等长度字符串时过快导致 int 溢出。

### StringBuilder

![字符串的继承关系](../../../img/strings.png)

String、StringBuilder、StringBuffer 都实现了 CharSequence，其中 StringBuilder 和 StringBuffer 都是AbstractStringBuilder 的子类。

AbstractStringBulder 中提供了很多拼接的 append 和 insert 方法，也有 delete、replace、substring 等方法，AbstractStringBuilder 只有 toString() 方法是抽象的。

StringBuilder 继承了 AbstractStringBulder，基本都是调用的 super() 方法来完成字符串的拼接。

toString() 的实现：

```Java
    @Override
    public String toString() {
        // Create a copy, don't share the array
        return isLatin1() ? StringLatin1.newString(value, 0, count)
                          : StringUTF16.newString(value, 0, count);
    }
```

### StringBuffer

StirngBuffer 的实现方式和 StringBuilder 几乎一模一样，只不过其所有对字符串操作的方法都有 synchronized 关键字，如 append、replace、substring、insert、toString 等。

因为使用了 synchronized 关键字，StringBuffer 拼接字符串是线程安全的，但同时也会相对慢一些。

另一个不同是 StringBuffer 中 toString() 方法会用到一个 stringCache，toString() 时，先根据字符的编码方式生成一个StringCache，再根据stringCache创建一个新的字符串。

```Java
    @Override
    public synchronized String toString() {
        if (toStringCache == null) {
            return toStringCache =
                    isLatin1() ? StringLatin1.newString(value, 0, count)
                               : StringUTF16.newString(value, 0, count);
        }
        return new String(toStringCache);
    }
```

StringBuffer和StringBuilder的toString方法都会生成新的字符串。

### 使用场景

- String是常量类，每次new对象和使用+拼接字符串都会生产新对象。适用于字符串的值不经常变化的场景。
- StringBuilder和StringBuffer是普通对象，值是通过char[]存储的，append追加对象通过对底层char[]追加元素，不会额外产生新对象，内存和效率比String高。适用于对字符串经常需要操作变化的场景。
- StringBuilder是非线程安全的，适用于单线程下有大量字符串操作的场景。
- StringBuffer有synchronized关键字修饰，是线程安全的，适合并发场景下大量字符串操作的场景。

*参考*
1、[Oracle-数字与字符串](https://docs.oracle.com/javase/tutorial/java/data/index.html)  
2、[The Java® Language Specification 3.10.5. String Literals](https://docs.oracle.com/javase/specs/jls/se8/html/jls-3.html#jls-3.10.5)
