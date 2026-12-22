# 序列化

**序列化（Serialization）**是将内存中的对象状态转换为可存储或可传输的字节流（或特定数据结构）的过程。  
**反序列化（Deserialization）**则是将字节流还原为内存中对象的逆向过程。

在 Java 后端与 Android 移动端开发中，虽然底层目标一致，但由于运行环境（如移动端内存受限、跨进程通信 Binder 机制）的差异，两者演化出了截然不同的序列化方案。

## Java 中的序列化机制

### `Serializable` 接口（标准原生序列化）

`java.io.Serializable` 是 Java 提供的标记接口（无任何抽象方法），通过 `ObjectOutputStream` 和 `ObjectInputStream` 配合反射完成对象的读写。

- **`serialVersionUID` 版本控制.** 显式声明 `private static final long serialVersionUID = 1L;` 用于校验类版本一致性。若不显式声明，编译器会根据类结构（字段、方法签名等）自动生成哈希值；一旦类新增或修改字段，自动生成的 UID 就会改变，反序列化旧数据时将直接抛出 `InvalidClassException`。
- **`transient` 与 `static` 关键字.** 被 `transient`（瞬态）修饰的实例变量以及 `static` 修饰的类变量（属于类而非对象状态）均不会参与默认序列化。反序列化后，`transient` 字段将被赋予对应类型的默认值（如 `null`、`0`、`false`）。
- **父类与引用成员要求**
    - 对象图中的所有非瞬态引用成员都必须实现 `Serializable`，否则运行时抛出 `NotSerializableException`。
    - 若子类实现 `Serializable` 而父类未实现，父类必须提供无参构造方法，否则反序列化初始化父类状态时会抛出 `InvalidClassException`。

- **自定义序列化钩子方法** 开发者可在类中定义特定签名的 `private` 方法干预序列化流程：
    - `writeObject(ObjectOutputStream out)` / `readObject(ObjectInputStream in)`：自定义字段加密或选择性读写（如 `ArrayList` 仅序列化有效元素 `size` 而非整个预留数组）。
    - `writeReplace()` / `readResolve()`：在序列化前替换写入对象，或在反序列化后替换返回实例（常用于防止反序列化破坏**单例模式**）。
- **Java 16+ `Record` 类的序列化改进** 传统类反序列化通过反射直接绕过构造方法赋值，容易导致业务校验失效或反序列化安全漏洞；而实现了 `Serializable` 的 `Record` 类在反序列化时强制调用规范构造方法（Canonical Constructor），天然保证数据不变性与更高的安全性。

### `Externalizable` 接口

`Externalizable` 继承自 `Serializable`，提供了完全手动控制的序列化机制。

- **核心方法** 必须实现 `writeExternal(ObjectOutput out)` 和 `readExternal(ObjectInput in)`。
- **与 `Serializable` 的差异** `Externalizable` 不会自动序列化任何字段（哪怕未加 `transient`），完全由开发者手动指定读写顺序；且反序列化时会先调用类的 `public` 无参构造方法创建实例，再执行 `readExternal` 填充数据。

### Java 原生序列化的痛点与主流替代方案

Java 原生二进制序列化存在性能较低（大量反射与临时对象）、字节码体积庞大、无法跨语言、存在严重反序列化安全漏洞（如利用 gadget 链执行任意代码）等问题。现代开发通常按场景选用以下跨语言方案：

- **文本协议（可读性好）** JSON（Jackson、Gson、Fastjson2），广泛用于 HTTP RESTful API 通信。
- **二进制协议（高性能、小体积）** Protocol Buffers (Protobuf)、Hessian、Kryo、FlatBuffers，常用于微服务 RPC 框架（如 gRPC、Dubbo）与大数据传输。

## Android 中的序列化机制

Android 早期受限于移动设备的 CPU 算力与内存空间，认为 Java 原生 `Serializable` 频繁使用反射会产生大量临时对象并触发频繁 GC，因此专门设计了高性能的 `Parcelable` 接口。

### `Parcelable` 接口原理

`android.os.Parcelable` 是 Android 特有的序列化接口，其核心并非将数据转换为传统的磁盘字节流，而是将对象“打平（Flatten）”写入内存中的 `Parcel`（数据包裹容器）。

- **底层机制（Binder 共享内存）** `Parcel` 底层由 C++ 实现（`Parcel.cpp`），在进程间通信（IPC）时直接依托 Android 的 Binder 驱动（通过 `mmap` 内存映射减少数据拷贝次数），在共享内存缓冲区中直接按顺序读写基本数据类型与引用。
- **核心组成结构**
    - `writeToParcel(Parcel dest, int flags)`：将对象成员变量按顺序写入 `Parcel`。
    - `describeContents()`：内容描述接口，几乎所有情况返回 `0`（仅当对象包含文件描述符 `FileDescriptor` 时返回 `CONTENTS_FILE_DESCRIPTOR`）。
    - `CREATOR`（`Parcelable.Creator<T>` 静态常量）：提供 `createFromParcel(Parcel in)`（按写入时的**严格相同顺序**读取字段重构对象）和 `newArray(int size)`。
- **现代 Kotlin 简化方案（`@Parcelize`）** 手写 `Parcelable` 模板代码繁琐且字段顺序写错极易崩溃。现代 Android 开发统一使用 `kotlin-parcelize` 插件，只需在类上添加 **`@Parcelize`** 注解并实现 `Parcelable`，编译器即自动生成所有底层读写代码，零反射且零样板代码。

### Android 实战使用规范与选型

- **内存中组件传递（首选 `Parcelable`）** 在 `Activity`、`Fragment`、`Service` 之间通过 `Intent` 或 `Bundle` 传递数据，以及 AIDL 跨进程通信时，必须优先使用 `Parcelable`。

- **持久化存储或网络传输（禁止 `Parcelable`）** `Parcelable` 的内存布局高度依赖当前 Android 系统版本的底层 C++ 实现，**不具备向后兼容性**；一旦系统升级，写入磁盘的 `Parcel` 数据可能无法解析。持久化到本地文件或网络传输应使用 **JSON、Protobuf** 或 `Serializable`。
- **Android 13（API 33）安全升级** 旧版 `intent.getParcelableExtra(name)` 和 `getSerializableExtra(name)` 因存在类型混淆漏洞已被废弃，API 33+ 强制要求传入目标 `Class` 类型参数（如 `getParcelableExtra(name, User::class.java)`）进行类型安全校验。

## 三、 核心机制对比总结

| 对比维度 | Java `Serializable` | Java `Externalizable` | Android `Parcelable` | 现代跨语言方案（JSON / Protobuf） |
| :--- | :--- | :--- | :--- | :--- |
| **底层实现原理** | Java 反射机制自动递归解析对象图 | 开发者手动控制字节流读写 | 内存打平（Flatten），依托 C++ `Parcel` 与 Binder 机制 | 基于 Schema 或文本格式解析序列化 |
| **运行性能与内存** | 较差（反射开销大、产生大量临时对象与 GC） | 较高（无反射自动扫描开销） | **极高**（直接内存读写，零反射，极少临时对象） | JSON 中等；Protobuf **极高**且体积最小 |
| **编码复杂度** | 极低（仅需实现空标记接口） | 较高（需手动实现读写与无参构造） | Java 手写繁琐；Kotlin 配合 **`@Parcelize`** 极简 | 需引入第三方库或编写 `.proto` 文件 |
| **版本兼容性** | 支持（通过 `serialVersionUID` 校验控制） | 支持（通过 `serialVersionUID` 控制） | **不支持**（随 Android OS 底层变动，不可用于持久化） | 支持（Protobuf 字段编号天然兼容演进） |
| **核心适用场景** | 简单的本地对象持久化、非性能敏感传输 | 需要精细裁剪字节流的 Java 持久化场景 | **Android 内存组件传值（Intent/Bundle）与 AIDL IPC** | **网络接口通信、微服务 RPC、跨平台持久化** |
