# Binder

Linux 驱动、mmap 一次拷贝原理、ServiceManager 路由、Native 代理 BpBinder/BBinder

Binder 是 Android 系统中核心的跨进程通信（IPC）机制，采用 C/S 架构，让不同进程像调用本地方法一样完成远程调用。

## 使用 Binder 的原因

Linux 传统 IPC 机制（管道、消息队列、共享内存、Socket）在移动端存在明显短板，Binder 在性能与安全之间取得了最佳平衡：

| 对比维度 | 传统 Linux IPC（如 Socket/管道） | 共享内存（Shared Memory） | Binder |
| --- | --- | --- | --- |
| 数据拷贝次数 | 2 次（用户态→内核态→用户态） | 0 次（直接读写同一块内存） | 1 次（依赖 mmap 内存映射） |
| 安全性 | 依赖上层协议（UID/PID 易被伪造） | 极低（无访问控制隔离） | 极高（内核直接注入不可篡改的 UID/PID） |
| 开发易用性 | 需自行封装协议与序列化 | 需手动处理并发锁与同步 | 面向对象（支持 AIDL，像调用本地方法一样调远程） |

## 核心底层原理

Binder 能做到“一次拷贝”，核心在于 Linux 的系统调用 `mmap()`。

Linux 传统的 IPC，调用方先将数据从用户空间拷贝到内核空间，接收方再从内核空间拷贝到用户空间，经历了两次拷贝。

Binder 机制中，只需要进行一次拷贝。

![Binder原理](../../../img/framework-binder-ipc.jpg)

1. 服务端进程在初始化时，通过 `mmap()` 在自己的用户空间与内核空间之间建立一块虚拟内存映射（它们指向同一块物理内存）；
2. 客户端发送数据时，只需调用 `copy_from_user()` 将数据从客户端用户空间拷贝到内核空间；
3. 由于服务端用户空间与内核空间已建立物理内存映射，服务端无需再次拷贝即可直接读取数据。

## 核心角色

1. **Client（客户端）**，发起请求的一方，比如启动 Activity 过程中的 APP 进程。通过句柄 `0` 向 ServiceManager 查询目标服务，拿到目标服务的代理对象后发起远程调用；
2. **Server（服务端）**，提供具体业务能力的一方（比如 AMS、WMS）。它将自己的 Binder 实体注册到 ServiceManager 中，并开启线程池循环等待请求；
3. **ServiceManager**，系统守护进程，句柄固定是 `0`，负责服务的注册（addService）和发现（getService）；
4. **Binder 驱动**，位于 Linux 内核空间（/dev/binder），通信路由、内存映射、管理线程调度，以及把控跨进程对象引用的转换（如将实体的 binder_node 转为客户端的 binder_ref 句柄）。

## 通信流程

![Binder 通信流程](../../../img/framework-binder-ipc-call.jpg)

1. Java 框架层（应用视角）：
    - Client 持有 BpBinder 的 Java 封装对象 BinderProxy，调用其 transact() 方法，将参数打包进 Parcel。
    - Server 继承 Binder 类，重写 onTransact() 方法接收请求。
2. JNI 层（桥梁）：
    - `android_util_Binder.cpp` 负责将 Java 层的 transact() 桥接到 C++ 层的 `BpBinder::transact()`。
3. Native C++ 层（核心逻辑）：
    - BpBinder（Client 代理）：通过 `IPCThreadState::transact()` 将数据写入本地缓冲区，并调用 `ioctl()` 陷入内核。
    - BBinder（Server 实体）：由 IPCThreadState 从内核读出指令后，回调 `BBinder::transact()`，最终向上回调 Java 层的 `onTransact()`。
4. Linux Kernel 驱动层：
    - binder.c 中的 `binder_ioctl()` 接收 BINDER_WRITE_READ 命令，完成数据一次拷贝，并唤醒目标 Server 进程的空闲 Binder 线程处理事务。

## 常见开发与限制要点

**同步调用与异步调用**：默认是同步阻塞的，跨进程调用会阻塞调用方的线程。加上 `oneway` 关键字后，变成异步调用，返回值只能是 `void`。同一个客户端对同一个服务端多次调用，服务端是串行执行的。
**1MB 缓冲区共享上限**：1MB（1016KB = 1MB - 8 KB）mmap 缓冲区进程中所有 Binder 通信共享的，`oneway` 更是只有一半，传递较大的数据容易触发 `TransactionTooLargeException`。
**线程池上限与死锁风险**：App 进程默认最多创建 16 个 Binder 线程（1 个主线程启动的 + 15 个驱动按需动态创建的）。如果并发请求超过上限，新请求只能排队；如果 A 进程同步调用 B 进程，B 进程又同步回调 A 进程（且 A 的 Binder 线程已满），就会导致跨进程死锁。

---
*参考*  

[Binder 概览](https://source.android.google.cn/docs/core/architecture/ipc/binder-overview?hl=zh-cn)  
[Android 接口定义语言 (AIDL)](https://developer.android.google.cn/develop/background-work/services/aidl?hl=zh-cn)  
