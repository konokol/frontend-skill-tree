# 类加载

## 类加载的流程

一个类从被加载到虚拟机内存中开始，到卸载出内存为止，它的整个生命周期包括：加载（Loading）、验证（Verification）、准备（Preparation）、解析（Resolution）、初始化（Initialization）、使用（Using）和卸载（Unloading）。其中，验证、准备、解析 3 个部分统称为连接（Linking）。

```java
  [加载 Loading] ──▶ [验证 Verification] ──▶ [准备 Preparation] ──▶ [解析 Resolution] ──▶ [初始化 Initialization] ──▶ [使用] ──▶ [卸载]
                     └─────────────────────── 连接 (Linking) ───────────────────────┘
```

### 加载

虚拟机在加载阶段需要完成 3 件核心事情：

1. 获取二进制字节流：通过一个类的全限定名（如 java.lang.String）来获取定义此类的二进制字节流（来源不限于 .class 文件，还可以是 JAR/WAR 包、网络流、动态代理运行时生成如 $Proxy0、数据库等）。
2. 转化为方法区运行时数据结构：将这个字节流所代表的静态存储结构转化为方法区（元空间 Metaspace）的运行时数据结构（HotSpot 中的 InstanceKlass）。
3. 生成 Class 对象入口：在 Java 堆（Heap）中生成一个代表这个类的 java.lang.Class 对象，作为程序访问方法区这些类型数据的外部入口。

### 验证

验证是确保 Class 文件的字节流中包含的信息符合《Java 虚拟机规范》的全部约束要求，保证这些信息被当作代码运行后不会危害虚拟机自身的安全（防止恶意篡改字节码）。

验证项有 4 个：

1. 文件格式验证：校验魔数（0xCAFEBABE）、主次版本号是否在当前 JVM 处理范围内、常量池常量类型是否合法等（此阶段基于二进制字节流进行，通过后字节流才会进入方法区存储）。
2. 元数据验证：对字节码描述的信息进行语义分析（如是否有父类、是否继承了不允许被继承的 final 类、非抽象类是否实现了父类/接口要求的所有方法）。
3. 字节码验证：最复杂的一步，通过数据流分析和控制流分析确定程序语义是否合法、符合逻辑（如保证跳转指令不会跳转到方法体以外的字节码上、类型转换有效等）。
4. 符号引用验证：发生在虚拟机将符号引用转化为直接引用时（即解析阶段），校验通过全限定名能否找到对应的类、访问性（private / protected / public）是否允许当前类访问。

### 准备

准备正式为类中定义的静态变量（static 变量，JDK 8+ 随 Class 对象实体存放在 Java 堆中）分配内存并设置变量初始零值。

仅分配静态变量，不包括实例变量，实例变量将会在对象实例化时随着对象一起分配在 Java 堆中。

赋“零值”而非代码里的“赋值”：假设代码中定义了 `public static int value = 123;`，在准备阶段过后 value 的值为 0（而不是 123），把 value 赋值为 123 的 putstatic 指令是程序被编译后存放在类构造器 `<clinit>()` 方法中的，要到初始化阶段才会执行。

有一种特例（常量 ConstantValue），如果字段同时被 final 和 static 修饰且为基本类型或字符串字面量（如 public static final int value = 123;），编译时 javac 会为 value 生成 ConstantValue 属性，在准备阶段虚拟机就会直接根据 ConstantValue 将 value 赋值为 123。

### 解析

虚拟机将常量池内的符号引用（Symbolic References）替换为直接引用（Direct References）的过程。

符号引用：以一组符号（全限定名、字段名/描述符、方法名/描述符）来描述所引用的目标，与虚拟机内存布局无关。
直接引用：直接指向目标的指针、相对偏移量或者是一个能间接定位到目标的句柄，与虚拟机内存布局直接相关。

解析动作主要针对 4 类目标：类或接口的解析、字段解析、方法解析、接口方法解析。

### 初始化

初始化是真正开始执行类中编写的 Java 程序代码，执行类构造器 `<clinit>()` 方法的过程。

`<clinit>()` 方法的生成与执行规则（面试高频）：

- `<clinit>()` 是由编译器自动收集类中的所有类变量（static）的赋值动作和静态语句块（static {}）中的语句合并产生的，收集顺序由语句在源文件中出现的顺序决定（静态语句块只能访问定义在它之前的变量；定义在它之后的变量，在前面的静态语句块中可以赋值，但不能访问）。
- `<clinit>()` 与类的构造函数（`<init>()`）不同，它不需要显式调用父类构造器，JVM 会保证在子类的 `<clinit>()` 执行前，父类的 `<clinit>()` 已经执行完毕（因此第一个被执行的 `<clinit>()` 一定是 `java.lang.Object`）。
- 接口中不能使用静态语句块，但仍有变量初始化赋值操作，因此接口也会生成 `<clinit>()`；但执行接口的 `<clinit>()` 不需要先执行父接口的 `<clinit>()`，只有当父接口中定义的变量被使用时，父接口才会被初始化。
- 线程安全保证：JVM 必须保证一个类的 `<clinit>()` 方法在多线程环境中被正确地加锁同步（如果多个线程同时去初始化一个类，只会有一个线程去执行这个类的 `<clinit>()`，其他线程都需要阻塞等待——这也是静态内部类实现线程安全单例模式的底层原理）。

### 使用

当类完成初始化（`<clinit>` 执行完毕）后，就进入了正式的使用阶段。本质是虚拟机开始执行类中的业务程序代码，访问类的静态字段、调用静态方法，或者通过 new 关键字在堆上创建该类的实例化对象，并调用实例方法。

### 卸载

当一个类不再被需要时，虚拟机通过垃圾回收（GC）将其元数据从方法区中清除，这个过程就是类的卸载。

虚拟机对类的卸载极其严格，必须同时满足以下 3 个条件，缺一不可：

1. 该类的所有实例都已经被回收：Java 堆中不存在该类及其任何子类的实例对象。
2. 加载该类的 ClassLoader 已经被回收：这是最核心也最容易导致泄漏的条件（因为 ClassLoader 内部会持有它加载过的所有 Class 对象的引用，Class 对象也会持有 ClassLoader 的引用，形成双向绑定）。
3. 该类对应的 java.lang.Class 对象没有任何地方被引用：无法在任何地方通过反射访问该类的方法或属性（例如没有被某个全局静态 Map 缓存）。

## 类加载器

任意一个类，都必须由加载它的类加载器和这个类本身一同确立其在 Java 虚拟机中的唯一性（即同一个 .class 文件，被两个不同的类加载器加载，它们在内存中就是两个互不相等的 Class 对象，equals()、isInstance() 均返回 false）。

### JVM 内置类加载器

JDK 中有三层内置类加载器（JDK 8 架构）：

1. **启动类加载器（Bootstrap ClassLoader）**：由 C++ 实现（是虚拟机自身的一部分），负责加载 `<JAVA_HOME>\lib` 目录下的核心类库（如 rt.jar、java.lang.*）。在 Java 代码中通过 `String.class.getClassLoader()` 获取时返回 null。
2. **扩展类加载器（Extension ClassLoader）**：负责加载 `<JAVA_HOME>\lib\ext` 目录下的扩展类库（JDK 9+ 已被平台类加载器 PlatformClassLoader 替代）。
3. **应用程序类加载器（Application ClassLoader / System ClassLoader）**：负责加载用户类路径（ClassPath）上所有的类库，也是程序默认的类加载器。

### Android 中的类加载器

在 Android ART/Dalvik 虚拟机中，加载的是 .dex 文件而非 .class 文件，内置类加载器同样遵循双亲委派模型，主要分为：

1. **BootClassLoader**：顶层加载器，由 C++ 层创建，加载 Android Framework 核心类（替代 JVM 的 Bootstrap ClassLoader，由 Java 实现，加载 /system/framework/ 下的类）。
2. **PathClassLoader**：用于加载已经安装到系统中的 APK（/data/app/ 目录）的 classes.dex 文件（应用默认类加载器，对应 JVM 的 AppClassLoader）。
3. **DexClassLoader**：可以从任意路径（如 SD 卡、网络下载目录）动态加载未安装的 .jar、.apk 或 .dex 文件，是 Android 插件化与热修复（如 Tinker 多 Dex 合并插桩） 的核心基石（注：Android 8.0+ 以后，其构造方法中的 optimizedDirectory 参数已废弃，底层逻辑与 PathClassLoader 基本完全一致）。

## 双亲委派模式

### 工作机制

如果一个类加载器收到了类加载的请求，它首先不会自己去尝试加载这个类，而是把这个请求委派给父类加载器去完成，每一个层次的类加载器都是如此，因此所有的加载请求最终都应该传送到最顶层的启动类加载器中；只有当父加载器反馈自己无法完成这个加载请求（它的搜索范围中没有找到所需的类）时，子加载器才会尝试自己去完成加载。

**优势**：

1. 避免类的重复加载：父加载器已经加载过的类，子加载器不会再重复加载。
2. 沙箱安全机制（防止核心 API 被篡改）：例如用户自己写了一个 java.lang.String，双亲委派会一层层交由启动类加载器去加载系统自带的 rt.jar 中的 String，用户自定义的伪造类永远不会被加载。

### 打破双亲委派的场景

1. SPI 服务发现机制（如 JDBC、JNDI）：基础接口（java.sql.Driver）在 rt.jar 中由 Bootstrap ClassLoader 加载，但具体厂商实现类（如 com.mysql.cj.jdbc.Driver）在业务 ClassPath 下，Bootstrap 无法加载，于是通过 Thread.currentThread().getContextClassLoader()（线程上下文类加载器） 让父类加载器请求子类加载器完成加载。

2. 热部署 / 插件化 / 模块化隔离（如 OSGi、Tomcat、Android 热修复框架 Tinker/Robust）：为了实现不同 Web 应用或补丁包的类隔离与动态替换，自定义类加载器会重写 loadClass() 优先自行加载指定路径下的类，找不到再委派给父加载器。

---
*参考*  

[1] [Chapter 5. Loading, Linking, and Initializing](https://docs.oracle.com/javase/specs/jvms/se8/html/jvms-5.html)