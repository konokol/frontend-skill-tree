# 通信（Channel）

Channel（通道）是 Kotlin 协程库（`kotlinx.coroutines.channels`）中用于协程之间进行异步数据流通信的并发原语。
从概念上讲，`Channel` 非常像 Java 并发包中的 `BlockingQueue`（阻塞队列），但有一个本质区别：它用“非阻塞的协程挂起（send / receive）”替代了“阻塞物理线程的 put / take”。

## 核心特征

1. **热数据流（Hot）**：无论有没有消费者在监听，只要生产者调用 `send()`，数据就会立刻发出或进入缓冲区。
2. **单播消费（点对点竞争，Fan-out）**：如果多个消费者协程同时从同一个 `Channel` 接收数据，每条数据只会被其中一个消费者取走（类似任务队列的抢单模式），不会像广播那样每人发一份。
3. **双向挂起背压（Backpressure）**：
    - 当缓冲区已满（或无缓冲且无消费者等待）时，生产者调用 `send()` 会自动挂起，直到有消费者取走数据；
    - 当缓冲区为空时，消费者调用 `receive()` 会自动挂起，直到有生产者发送新数据。
4. **生命周期可关闭（close()）**：通信结束后，生产者可调用 `channel.close()` 关闭通道，通知所有消费者数据已发送完毕，避免消费者永久挂起。

## 缓冲区容量与背压策略

在创建 `Channel<T>(capacity, onBufferOverflow)` 时，通过 `capacity` 参数可以定制 4 种经典行为：

| 容量常量 | 内部缓冲大小 | 发送方 `send()` 行为 | 典型应用场景 |
| --- | --- | --- | --- |
| `Channel.RENDEZVOUS`（默认） | 0（无缓冲） | 必须“握手碰头”：若无消费者正在挂起等待 `receive()`，生产者立刻挂起；反之亦然 | 强同步步调协调（生产者与消费者严格一发一收对齐） |
| `Channel.BUFFERED` | 64（默认，可通过 JVM 参数调整） | 缓冲区未满时直接放入并继续执行；满 64 个后生产者挂起等待 | 常规生产者—消费者异步解耦管道 |
| `Channel.UNLIMITED` | 无限大（受限于可用内存） | 永远不会挂起，直接追加进链表缓冲区；若消费太慢存在 OOM 风险 | 突发高吞吐任务队列，且确定数据量不会撑爆内存 |
| `Channel.CONFLATED` | 1（最新值覆盖） | 永远不会挂起；新数据覆盖尚未被消费的旧数据，消费者只会取得最新一条 | 只关心最新状态或位置的场景（如实时股价、进度条刷新） |

onBufferOverflow（类型为 BufferOverflow 枚举）共有 3 种溢出策略模式：

| 模式名称 | 缓冲区满时的处理行为 | `send()` 是否会挂起 | 典型适用场景 |
| --- | --- | --- | --- |
| `BufferOverflow.SUSPEND`（默认） | 保留所有数据：暂停发送方，直到消费者取走数据、腾出空间后再写入 | 会挂起 | 不能丢失任何数据的强可靠队列（如订单处理、日志落盘） |
| `BufferOverflow.DROP_OLDEST` | 丢弃最旧数据：移除缓冲区头部最老的一条未消费数据，并将新数据追加到尾部 | 永不挂起 | 只关心最新状态、允许跳过过期中间态（如高频传感器数据、实时价格推送） |
| `BufferOverflow.DROP_LATEST` | 丢弃最新数据：保持缓冲区现有数据不变，直接丢弃当前准备发送的新数据 | 永不挂起 | 限流保护或防连点（如按钮防抖期间忽略后续重复点击事件） |

## 核心 API 与标准使用模式

### 基础使用

```kotlin
val channel = Channel<Int>(capacity = Channel.BUFFERED)

fun main(): Unit = runBlocking {

    // producer
    launch {
        for (x in 0..5) {
            channel.send(x)
            println("send: $x")
        }
        channel.close()
    }

    // consumer
    launch {
        for (y in channel) {
            println("received: $y")
        }
        println("Done!")
    }
}
```

### 便捷构建器：`produce { ... }`

手写 `launch` + `channel.close()` 容易忘记关闭导致消费者死等。官方提供了 `produce` 协程构建器，它会自动创建一个 `ReceiveChannel`，并在代码块执行完毕或发生异常时自动关闭 `Channel`：

```kotlin
// 生产者扩展函数
fun CoroutineScope.produceNumbers(): ReceiveChannel<Int> = produce(capacity = 5) {
    for (x in 1..5) {
        send(x * x) // produce 闭包内部直接自带 send() 方法
    }
    // 闭包结束时框架自动调用 close()，无需手动关闭！
}
```

### `send` 与 `receive` 的挂起行为

`send` 和 `receive` 都是标准挂起函数，通过双向挂起天然实现了流量控制（背压）：

**`suspend fun send(element: E)`**  

- 缓冲区有空位（或 RENDEZVOUS 模式下恰好有消费者在等）：直接交付数据并继续往下执行。
- 缓冲区已满（或无消费者等待）：当前生产者协程立即挂起并释放底层线程，直到有消费者取走数据腾出空位后才恢复。

**`suspend fun receive(): E`**

- 缓冲区有数据（或有生产者在挂起等待发送）：直接取出数据并返回。
- 缓冲区为空：当前消费者协程立即挂起并释放底层线程，直到有生产者发送新数据或通道关闭。

### `trySend` 与 `tryReceive`

在普通非挂起函数（如 Android 的 `View.OnClickListener`、系统广播回调或 `callbackFlow` 内部）中无法调用挂起函数 send/receive，此时必须使用对应的非挂起同步方法：

**`fun trySend(element: E): ChannelResult<Unit>`**

不会挂起线程，立即尝试写入数据。若缓冲有空位或允许覆盖，返回 ChannelResult.success(Unit)；若缓冲已满或通道已关闭，立刻返回失败结果（可通过 result.isSuccess 判断，或 result.getOrNull()）。

**`fun tryReceive(): ChannelResult<E>`**

不会挂起线程，立即尝试读取。若缓冲有数据，取出并返回成功；若缓冲为空或通道已关闭，立刻返回失败。

```kotlin
// 场景：在普通点击事件中向 Channel 发送数据（不能用 send，必须用 trySend）
button.setOnClickListener {
    val result = eventChannel.trySend(UiEvent.ButtonClicked)
    if (result.isFailure) {
        println("发送失败，缓冲区已满或已关闭")
    }
}
```

### Channel 的关闭与迭代

如果不关闭不再使用的 Channel，消费者协程可能会一直挂起在 receive() 上造成协程泄漏。

**手动关闭与自动关闭（produce）**  

- 手动调用 channel.close(cause: Throwable? = null)：向通道发送一个特殊的“关闭令牌”。注意：关闭后，缓冲区里尚未被消费的存量数据依然会被消费者正常读完，读完之后才会触发关闭状态。
- 最佳实践（produce 构建器）：使用 CoroutineScope.produce { ... } 启动生产者协程，当代码块正常执行完毕或抛出异常时，框架会自动调用 close()，彻底避免忘记关闭。

**已关闭通道的异常规则**  

- 对已关闭的通道调用 send() -> 立即抛出 ClosedSendChannelException。
- 缓冲区已排空且通道已关闭，继续调用 receive() → 立即抛出 ClosedReceiveChannelException。

**安全迭代方式**  

使用 `for (item in channel)` 或 `channel.consumeEach { ... }`，它们会自动循环接收所有存量数据，并在遇到关闭令牌时安全退出循环，不会抛出异常。

```kotlin
fun main() = runBlocking {
    // 使用 produce 构建器自动管理 Channel 关闭
    val squares: ReceiveChannel<Int> = produce(capacity = 3) {
        for (x in 1..4) {
            send(x * x) // 发送完 4 个数后，produce 闭包结束自动 close()
        }
    }

    // 使用 for 循环安全迭代，接收完 1, 4, 9, 16 后自动退出
    for (num in squares) {
        println("收到: $num")
    }
    println("通道已安全消费完毕")
}
```

### 多消费者竞争（Fan-out 扇出模式）

当多个消费者协程同时从同一个 `Channel` 读取数据时，数据按抢占竞争分配，每条数据只会被其中某一个消费者处理（绝不重复消费），非常适合构建并行任务工作池（Worker Pool）：

```kotlin
fun main() = runBlocking {
    val taskChannel = produce {
        for (i in 1..6) send("Task-$i")
    }

    // 启动 3 个工作协程同时竞争消费同一个 Channel
    repeat(3) { workerId ->
        launch {
            for (task in taskChannel) {
                println("Worker-$workerId 抢到了 $task")
                delay(100)
            }
        }
    }
}
// 输出示例：6 个任务会被 Worker-0, 1, 2 瓜分处理，无任何重复
```

转换为冷流时的多消费者差异：

- `channel.receiveAsFlow()`：允许多个收集者同时竞争消费，且取消某个收集者不会关闭底层 `Channel`（适合 ViewModel 暴露一次性 UI 事件）。
- `channel.consumeAsFlow()`：严格只允许被收集一次（第二次 `collect` 会抛 `IllegalStateException`），且收集者取消时会自动关闭底层 `Channel`。

## 最佳实践

**Android MVI / MVVM 一次性 UI 事件（最核心客户端场景）**  

痛点：弹 Toast、导航跳转、打开弹窗等事件不能用 StateFlow（屏幕旋转会重放），也不能用 SharedFlow(replay = 0)（App 退后台暂停收集期间发送的事件会直接丢失）。

方案：在 ViewModel 中使用 Channel(Channel.BUFFERED) + receiveAsFlow()——既保证每条事件只消费一次，又能在界面处于后台时安全暂存事件，回前台立刻触达。

```kotlin
private val _effect = Channel<HomeEffect>(Channel.BUFFERED)
val effect = _effect.receiveAsFlow()
```

**多协程并行任务池（Producer-Consumer / Fan-out）**  

1 个生产者协程扫描本地目录或拆分下载分片发入 Channel，开启 N 个后台消费者协程并发抢单处理，利用 Channel 的挂起背压自动平衡生产与消费速率。

**`callbackFlow` 底层数据管道**  

`callbackFlow` 内部正是封装了一个 `ProducerScope`（本质就是 Channel），通过 `trySend()` 把高频回调事件安全桥接为冷流 `Flow`。

## `Channel` vs `Flow`

`Channel` 和普通 `Flow` 的核心区别在于冷热属性和消费模式。

`Channel` 是热流且是单播的，它像一个挂起版的并发队列，只要调用 `send` 就会立刻生产数据，多个消费者读取同一个 `Channel` 时会互斥竞争数据，且使用完必须手动 `close()`；

而普通 `Flow` 是冷流且是独立执行的，在调用 `collect` 之前完全不干活，每个收集者都会从头独立运行一遍上游逻辑，天然支持 `flowOn` 切线程和丰富的声明式操作符，无需手动关闭。”

| 对比维度 | `Channel`（通道） | `Flow`（普通冷流） |
| --- | --- | --- |
| 冷热属性 | 热流（Hot）：不依赖消费者；生产者调用 `send()` 后，数据立即发出或进入缓冲区 | 冷流（Cold）：调用终端操作符（如 `collect`）前，上游代码块不会执行 |
| 多消费者行为 | 单播（互斥竞争，Fan-out）：多个消费者读取同一个 `Channel` 时，每条数据只会被其中一个消费者取走 | 独立执行：每次 `collect` 都会从头触发完整的上游生产逻辑，各自取得全量数据 |
| 状态与资源管理 | 有状态并发原语：内置缓冲区队列，必须显式调用 `close()` 关闭，否则消费者可能永久挂起 | 无状态函数封装：收集结束或协程取消时自动清理，无需手动关闭 |
| 背压（Backpressure） | 显式队列缓冲：通过 `RENDEZVOUS`、`BUFFERED`、`CONFLATED` 等容量策略控制 `send()` 挂起或数据丢弃 | 原生隐式挂起：上下游默认在同一个协程中顺序执行，`emit()` 必须等待下游消费完毕才会发射下一条；也可使用 `buffer()` 或 `conflate()` |
| 线程切换方式 | 生产者和消费者分别在启动它们的协程调度器上运行 | 通过 `flowOn(Dispatchers.IO)` 指定上游操作符的运行线程 |
| 典型应用场景 | 跨协程任务队列分发（Worker Pool）、Android MVI 一次性 UI 事件（Toast、页面跳转） | 数据库变更监听（Room）、网络请求分页加载、复杂数据转换流水线 |

---

*参考*  

[1] Kotlin. [通道](https://openaidoc.org/kotlin/channels). Accessed 2026-11-30.  
[2] 长点点. [Kotlin协程-Channel的使用与原理](https://juejin.cn/post/7277898624007782400). 掘金, 2023-09-13.  
[3] fundroid. [Kotlin 协程：Channel 与 Flow 深度对比及 Channel 使用指南](https://blog.csdn.net/vitaviva/article/details/149141984). CSDN, 2025-07-05.  
