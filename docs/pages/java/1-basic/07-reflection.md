# 反射

Java中在运行时动态获取类的信息和动态调用对象方法的机制叫反射。

## 基本原理

正常的类加载机制中，创建对象时，JVM 会先将 .class 文件加载到内存，并在堆中生成对应的 Class 对象（在同一个类加载器下，一个类只会有一个 Class 对象）。

而反射的原理，就是在运行时先拿到这个 Class 对象，通过它反向解析类的结构信息（属性、方法、构造器等），进而动态创建实例或操控指定实例。

[Java反射的原理](../../../img/java-reflection.jpg)

## 基本使用

### 获取class的方式

- 通过实例getClass()方法，object.getClass()
- 通过类型，SomeClass.class
- 通过Class.forName()传入完整类名
- 通过classloader.load()传入完整类名

## 优缺点

优点：

- 反射能够使Java在运行时获取到分析类的信息，让Java具备了动态语言的特性。

缺点:

- 性能，由于动态调用，虚拟机的各种优化都不会生效，对各种类型的包装会造成内存的额外开销，因此反射比普通的API性能更差。
- 安全性，在运行时调用需要有权限，会产生权限问题以及异常
- 开放性，反射可以调用任何API，破坏了封装性，使得任意私有的API都能对外暴露。

## 常见问题

**1、反射为什么慢？**

- **无法享受 JIT 的深度优化**：JVM 的 JIT 编译器在编译期就能确定具体要调用哪个方法，从而执行方法内联、逃逸分析等激进优化，几乎消除了方法调用的开销。反射调用时目标是动态解析的，JIT 很难在运行前确定调用路径，导致方法内联失效，每次调用都必须走完整的动态分发流程。
- **频繁的动态检查（安全与权限校验）**：每次通过反射调用方法（Method.invoke）或访问属性（Field.get/set）时，JVM 都必须在运行时临时检查访问权限、参数类型数量是否匹配、目标对象是否为 null 或者类型是否兼容等。
- **自动装箱与拆箱 + 临时数组创建（额外内存与 GC 开销）**：Method.invoke(Object obj, Object... args) 接收的是 Object 类型的可变参数（本质是 Object[] 数组），基本类型需要装箱，同时还会生成一个 Object[] 来放参数，如果调用非常频繁，容易增加 GC 压力
- **动态解析元数据（寻址开销）**：正常调用在类加载的“链接（解析）”阶段，就已经把符号引用转换成了直接内存地址偏移量，运行时直接跳转即可。而获取反射对象（如 Class.getMethod("foo")）时，JVM 需要在方法区的类元数据中遍历查找匹配的方法签名，并复制生成新的 Method 对象返回（防止外部修改内部缓存。
- **调用链路更长（Native / 委派机制）**：在 JDK 17 及以前，反射刚启动时通过 JNI 调用 C++ 的 Native 方法实现（跨越 Java 与 Native 边界有额外开销）；调用超过一定次数（默认阈值 15 次，即 Inflation 机制）后，JVM 才会动态生成一个字节码访问器（GeneratedMethodAccessor）来提速。在 JDK 18 及以后，虽然底层改用更现代的 MethodHandle（方法句柄） 实现，消除了跨 JNI 的开销，但相比直接静态调用，依然存在一定的封装和校验成本。

**2、Android 9 以后，禁止反射调用非公开 API，是如何实现的？如何解决*？**

**实现原理**：

**1、API 名单分类标记**：在编译 Android 系统框架（bootclasspath）时，构建工具会根据源码中的 @hide 注解及名单配置，把所有非公开的字段和方法写入 Dex 文件的隐藏访问标志（HiddenapiAccessFlags）中，分为以下几类：
 SDK（白名单）：

- 公开 API，无限制。
- Unsupported（浅灰名单 / greylist）：暂不限制，仅打印警告日志。
- Conditionally blocked（深灰名单 / max-target-x）：当应用的 targetSdkVersion 高于指定版本时禁止访问（例如 max-target-p 在 Android 10 及以上禁止）。
- Blocked（黑名单 / blacklist）：无论 targetSdkVersion 是多少，一律禁止访问并直接抛出 NoSuchMethodException / NoSuchFieldException。

**2、运行时调用链拦截（ShouldDenyAccessToMember）**：当应用通过 Java 反射（Class.getDeclaredMethod / getDeclaredField）或 JNI（GetMethodID / GetFieldID）查找成员时，ART 虚拟机都会走到 hidden_api::ShouldDenyAccessToMember 函数进行校验。虚拟机沿着调用栈回溯找到直接调用者（Caller），检查其 ClassLoader 所属的信任域（Domain）。

- 如果是系统核心类（如 BootClassLoader 加载的 Framework 类，域为 kCorePlatform），直接放行。
- 如果是普通应用（PathClassLoader 加载，域为 kApplication），则校验目标成员的访问标志与豁免名单（hidden_api_exemptions_）；若命中限制策略，直接返回 true 拒绝访问，上层就会表现为找不到该方法或字段。

**解决方案**：

- 寻找公开替代 API，大多数被封禁的 API 都有对应的 Jetpack 库或公开接口替代。
- 本地调试临时关闭限制（ADB 命令）：`adb shell settings put global hidden_api_policy 1`
- 黑科技：
    - 元反射（Double Reflection / FreeReflection，适用 Android 9~10），直接反射 VMRuntime 会被拦截，但如果用反射去反射 Class.forName 和 Class.getDeclaredMethod，此时调用栈上的直接调用者就变成了 java.lang.Class（属于系统 BootClassLoader），从而绕过调用者域检查，成功调用 setHiddenApiExemptions("L")。
    - JNI 回调 / Native 线程绕过（适用 Android 9~13+），在 System.loadLibrary() 触发的 JNI_OnLoad 中，或者在 Native 层通过 pthread_create 新建一个纯 C++ 线程并 AttachCurrentThread 到 JavaVM 后再去反射调用 VMRuntime.setHiddenApiExemptions("L")。此时调用栈上没有应用层的 Java 栈帧，ART 会将其判定为系统调用从而放行。
    - Unsafe 内存偏移修改（LSPosed / AndroidHiddenApiBypass，目前最主流的纯 Java 方案），利用 sun.misc.Unsafe 直接读取 Class 对象在内存中的 methods / fields 数组指针偏移量，跳过 ART 的反射查找与权限检查函数，直接取出底层 ArtMethod 并调用 setHiddenApiExemptions("L")。兼容 Android 9 至最新系统，且无需引入 C++ 代码。

---
*参考*  

[1] [Trail: The Reflection API](https://docs.oracle.com/javase/tutorial/reflect/TOC.html)
