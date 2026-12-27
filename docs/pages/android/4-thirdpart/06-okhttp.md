# OkHttp

OkHttp 的代码基本结构采用典型的“构建者（Builder）+ 门面（Facade）+ 责任链”分层架构，外部调用极简，内部按职责清晰解耦为配置、请求、调度、拦截、连接与协议五大核心层。

## 配置

OkHttp 的配置全部集中在外层的 OkHttpClient.Builder() 中，遵循建造者模式构建出不可变的 OkHttpClient 实例。常见的核心配置包括：

- 超时配置，tcp的建连、读写超时、请求超时
- 并发数与连接复用，dispatcher，配置并发数和连接池保活的链接数
- 拦截器，addInterceptor 和 addNetWorkInterceptor
- 缓存，cache 持久化，cookieJar
- 网络安全与路由，DNS、retryOnConnectionFailure 连接重试、sslSocketFactory https双向证书、eventListenerFactory全链路性能监控

## 请求流程

```kotlin
        val client = OkHttpClient.Builder()
            .addInterceptor(ProxyInterceptor(appMock, userId))
            .build()

        val request = Request.Builder()
            .url(originalServer.url("/search?q=hello&page=1"))
            .build()

        client.newCall(request).execute()
```

核心链路：OkHttpClient -> RealCall -> Dispatcher -> 拦截器链（getResponseWithInterceptorChain） -> Socket 读写。

1. 创建请求门面：OkHttpClient.newCall() 实际上是创建了 RealCall 实例（门面模式，封装了请求生命周期）。
2. 进入调度器：RealCall.enqueue() 将请求包装成 AsyncCall（本质是一个 Runnable），交给 Dispatcher.enqueue()。
3. 线程池分发：Dispatcher 判断当前正在执行的请求数是否超过阈值（默认总数 64，单域名 5）。如果未超限，直接扔进 ExecutorService 执行；如果超限，放入 readyAsyncCalls 队列等待。
4. 启动拦截器链：线程池执行 AsyncCall.run()，内部核心就是调用 getResponseWithInterceptorChain()。
5. 层层处理与回溯：请求顺着 7 大拦截器向下传递，到达最底层的 CallServerInterceptor 发起真正的 Socket 读写，拿到 Response 后再逆向回溯返回给业务层。

## 调度器

调度器（Dispatcher）：无界线程池 + 队列流控

核心数据结构：

- `readyAsyncCalls: ArrayDeque<AsyncCall>`（等待执行的异步队列）
- `runningAsyncCalls: ArrayDeque<AsyncCall>`（正在执行的异步队列）
- `runningSyncCalls: ArrayDeque<RealCall>`（正在执行的同步队列）

默认的 ExecutorService 核心线程数为 0，最大线程数为 Integer.MAX_VALUE，保活时间 60s，阻塞队列为 SynchronousQueue（不存储元素的队列）。

配合 maxRequests = 64 和 maxRequestsPerHost = 5，Dispatcher 自己在外层做了精细的并发流控。一旦请求通过流控进入线程池，SynchronousQueue 会确保立即分配空闲线程或创建新线程执行，零排队延迟，实现极高的网络吞吐量。

当一个请求执行完毕（无论成功或失败），都会在 finally 块中调用 dispatcher.finished(this)，触发 promoteAndExecute()，遍历 readyAsyncCalls 将符合单域名限制的等待请求晋升到 runningAsyncCalls 并投入线程池。

## 拦截器

应用拦截器（addNetworkIntercepter） 和 网络拦截器（addNetworkIntercepter），执行顺序：

```text
[业务请求] 
   │
   ▼
1. Application Interceptors (addInterceptor) ◄── 位于最外层，面向业务层
   │
   ▼
2. RetryAndFollowUpInterceptor (重试与重定向循环)
   │
   ▼
3. BridgeInterceptor (自动补全协议头、Gzip 透明解压)
   │
   ▼
4. CacheInterceptor (命中强缓存则直接短路返回)
   │
   ▼
5. ConnectInterceptor (从连接池获取或新建 Socket 连接)
   │
   ▼
6. Network Interceptors (addNetworkInterceptor) ◄── 位于连接建立后，面向网络层
   │
   ▼
7. CallServerInterceptor (向 Socket 写入请求并读取响应)
```

| 对比维度 | 应用拦截器 (`addInterceptor`) | 网络拦截器 (`addNetworkInterceptor`) |
| :--- | :--- | :--- |
| **责任链位置** | 责任链最外层（第一个执行） | 位于 `ConnectInterceptor` 之后、`CallServerInterceptor` 之前 |
| **执行次数** | **严格只执行一次**（无论内部发生多少次重试或重定向） | **可能执行多次**（发生网络重试、301/302 重定向时会重复触发） |
| **缓存命中时** | **依然会执行**（位于 `CacheInterceptor` 之前） | **完全不会执行**（命中本地强缓存直接返回，不走真实网络） |
| **可见的请求头** | 仅包含业务代码手动设置的原始 Header | 包含经过 `BridgeInterceptor` 自动补全的完整网络 Header（如 `Host`、`Connection`、`Accept-Encoding: gzip`、`Cookie`） |
| **可见的响应体** | 经过 `BridgeInterceptor` 自动解压后的明文数据流 | 原始网络传输的字节流（若服务端开启压缩，则是未解压的 Gzip 流） |
| **连接信息获取** | `chain.connection()` 始终返回 **`null`** | 可获取真实的 **`Connection`** 对象（包含目标服务器真实 IP、端口、TLS 协议版本等） |
| **响应短路能力** | **支持**（可不调用 `chain.proceed()`，直接构造本地 Mock 响应返回） | **不支持**（必须依赖真实网络通信，强制要求调用且仅调用一次 `chain.proceed()`） |
| **异常处理视角** | 捕获的是重试/重定向全部失败后的最终异常 | 可捕获每一次单点网络请求的原始异常（如单次超时、连接重置） |

**1. 应用拦截器 (`addInterceptor`) 适用场景**

侧重于与业务强相关的全局切面逻辑，不关心底层重试与传输细节：

- **统一注入公共参数**：如添加 `Authorization` Token、设备信息（`Device-Id`）、版本号等。
- **全局加解密与签名**：对请求体进行业务层加密，对响应体进行统一解密或外层状态码剥壳。
- **离线 Mock 与兜底**：在测试环境或弱网降级时，直接拦截请求并返回本地预置的 `Response`。

**2. 网络拦截器 (`addNetworkInterceptor`) 适用场景**

侧重于底层网络状态监控、协议调试与精细化流控：

- **真实网络全链路追踪**：监控每次重试、重定向的具体跳转 URL 及单跳真实网络耗时。
- **节点 IP 排查**：通过 `chain.connection()?.socket()?.remoteSocketAddress` 记录实际命中的 CDN 或服务端 IP，排查 DNS 调度异常。
- **原始报文抓包与进度监听**：配合官方 `HttpLoggingInterceptor` 查看完整的 HTTP 协议报文，或在传输层挂载进度监听器。

## 连接池与多路复用

连接查找（ExchangeFinder.findConnection）：

1. 优先复用当前 RealCall 已经持有的连接。
2. 去 RealConnectionPool 中遍历匹配（要求域名、端口、代理、TLS 证书等完全一致）。
3. 如果没找到，结合路由选择器（RouteSelector，处理多 IP 轮询/DNS 切备）再次去连接池查找（应对 HTTP/2 连接合并 Coalescing 场景，即不同域名解析到同一 IP 且共用通配符证书时可复用连接）。
4. 依然没有，则创建新的 RealConnection，执行 TCP 三次握手 + TLS 握手，放入连接池。

## 协议抽象

OkHttp 屏蔽了 HTTP/1.1 和 HTTP/2 的底层差异：

- Http1ExchangeCodec：基于状态机（STATE_IDLE -> STATE_OPEN_REQUEST_BODY -> STATE_READ_RESPONSE_HEADERS 等）按文本行解析 HTTP 报文，严格遵守请求-响应串行模型。
- Http2ExchangeCodec：底层持有 Http2Connection，通过二进制帧（HEADERS 帧、DATA 帧）和唯一的 StreamId 实现单条 TCP 连接上的并发多路复用，内置了独立的 Http2Reader 后台线程不断分发服务端推送过来的数据帧。

## OkIO

OkHttp 放弃了 Java 原生的 InputStream/OutputStream，全面采用自研的 Okio：

- Segment 链表结构：Buffer 底层不是连续的字节数组，而是由一个个固定大小为 8KB 的 Segment 组成的双向循环链表。在数据移动（如从读取缓冲区转移到解析缓冲区）时，只需改变指针指向，实现零拷贝（Zero-Copy）。
- SegmentPool 对象池：全局维护一个最大 64KB 的 Segment 回收池（无锁 CAS 操作），避免频繁创建和销毁 8KB 字节数组引发的内存抖动（Memory Churn）和频繁 GC。

## 常见问题

**1、为什么单应用内必须全局单例复用 OkHttpClient？如果有多套业务隔离需求怎么办？**

- 单例原因：每个 OkHttpClient 都拥有独立的 ConnectionPool（连接池）和 Dispatcher（线程池）。多实例会导致连接无法复用、握手耗时倍增，甚至引发线程数爆炸（OOM）。
- 业务隔离最佳实践：使用 client.newBuilder() 派生新实例。派生出来的实例共享底层的连接池和线程池，但可以独立配置超时时间、拦截器或 EventListener（例如：普通接口超时 10s，文件上传接口派生一个超时 60s 的 Client）。

**2、HTTP/2 多路复用在 OkHttp 中是如何实现的？它还存在什么局限性？**

- 实现原理：Http2Connection 维护单条 TCP 连接，通过为每个请求分配唯一的奇数 StreamId，将 HTTP 报文拆分为二进制帧（HEADERS 帧、DATA 帧）交错发送；后台独立的 Http2Reader 线程读取帧并根据 StreamId 分发给对应的 Http2Stream。
- 局限性（TCP 队头阻塞）：HTTP/2 解决了应用层的队头阻塞，但底层依然依赖单条 TCP 连接。在弱网丢包时，TCP 协议栈为了保证有序性，会阻塞后续所有流的数据交付（哪怕丢的包只属于其中一个请求）。
- 专家解法：在弱网高要求场景（如短视频、直播、IM），可通过自定义底层传输或接入 Cronet / 自研 QUIC（HTTP/3），利用基于 UDP 的多路复用彻底消除 TCP 队头阻塞。

**3、线上遇到大量 SocketTimeoutException 或网络请求卡死，如何排查与治理？**

自定义 EventListener，精准统计 dnsStart/End、connectStart/End、secureConnectStart/End、requestBodyEnd、responseHeadersStart 等节点耗时，定位究竟是 DNS 慢、建连慢还是服务端处理慢。

---

*参考*  

[OkHttp](https://okhttp.org/)  
[okhttp](https://github.com/lysine-dev/okhttp)  
[OkHttp](https://lysine.dev/okhttp/)  
