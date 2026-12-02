# 协程在 Android 中的最佳实践

## 作用域与生命周期

**严禁使用 `GlobalScope`**

`GlobalScope` 脱离结构化并发管控，页面销毁后任务依然在后台运行，极易引发内存泄漏和空指针崩溃。

```kotlin
// ❌ 反例：脱离生命周期管控，页面销毁后依然在后台执行，极易引发内存泄漏和空指针崩溃
class UserActivity : AppCompatActivity() {
    fun loadUser() {
        GlobalScope.launch(Dispatchers.Main) {
            val user = repository.fetchUser()
            binding.tvName.text = user.name // 若此时 Activity 已销毁，直接 Crash！
        }
    }
}

// ✅ 正例：在 ViewModel 中使用 viewModelScope（或 UI 层使用 lifecycleScope）
class UserViewModel : ViewModel() {
    fun loadUser() {
        viewModelScope.launch { // 页面销毁、ViewModel 清理时自动取消所有子协程
            val user = repository.fetchUser()
            _uiState.update { it.copy(userName = user.name) }
        }
    }
}

```

**UI 与业务层绑定官方生命周期作用域**  

- `ViewModel` 层：使用 `viewModelScope`（默认调度器为 Dispatchers.Main.immediate，绑定 SupervisorJob），在 onCleared() 时自动取消所有子协程。
- Activity / Fragment 层：使用 `lifecycleScope`（注意：在 Fragment 中收集界面流时，必须使用 `viewLifecycleOwner.lifecycleScop`e 而非 Fragment 自身的 lifecycleScope，防止视图重建导致重复订阅）。

**UI 收集数据流必须配合 `repeatOnLifecycle`**
  
直接在 `lifecycleScope.launch { flow.collect ... }` 中收集流，在 App 退到后台（onStop）时上游依然在空转耗电。应当使用 `repeatOnLifecycle(Lifecycle.State.STARTED)`，实现“退后台自动停止收集、回前台自动恢复”。

```kotlin
// ❌ 反例：使用 Fragment 自身的 lifecycleScope 且直接 launch，
// 既会在视图重建时产生重复订阅，又会在 App 退后台（onStop）时继续空转耗电！
class ProfileFragment : Fragment() {
    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        lifecycleScope.launch {
            viewModel.locationFlow.collect { updateMap(it) }
        }
    }
}

// ✅ 正例：使用 viewLifecycleOwner 对齐视图生命周期，配合 repeatOnLifecycle 退后台自动停流
class ProfileFragment : Fragment() {
    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        viewLifecycleOwner.lifecycleScope.launch {
            viewLifecycleOwner.repeatOnLifecycle(Lifecycle.State.STARTED) {
                viewModel.locationFlow.collect { updateMap(it) }
            }
        }
    }
}
```

**跨页面长任务使用受控的 `ApplicationScope`**

- 对于离开当前页面后仍需完成的提交（如日志上报、大文件后台上传），在 Application 中单例注入 `CoroutineScope(SupervisorJob() + Dispatchers.Default)` 统一管理，替代 GlobalScope。

```kotlin
// ❌ 反例：为了防止退出当前页面导致日志/大文件上传中断，直接上 GlobalScope
fun uploadLogs() {
    GlobalScope.launch(Dispatchers.IO) { logApi.upload() }
}

// ✅ 正例：在 Application 中注入统一受控的全局作用域（SupervisorJob + 异常处理）
class MyApplication : Application() {
    val applicationScope = CoroutineScope(SupervisorJob() + Dispatchers.Default + globalExceptionHandler)
}

class LogRepository(private val appScope: CoroutineScope) {
    fun uploadLogs() {
        appScope.launch(Dispatchers.IO) { logApi.upload() } // 脱离单页面限制，但仍受全局统一治理
    }
}
```

## 协程与 Retrofit、Room、LiveData

Jetpack 与主流网络库已原生支持协程，正确搭配可彻底消除回调嵌套并保证主线程安全。

**Retrofit**  

接口方法直接声明为 `suspend fun getUser(): User`

原生主线程安全：Retrofit 2.6.0+ 内部自动将网络请求切到 OkHttp 后台线程池执行，拿到响应后自动切回调用线程，无需外层再套 withContext(Dispatchers.IO)。

```kotlin
// ❌ 反例：既声明了 suspend，调用时又多余套一层 withContext(Dispatchers.IO)（双重切线程浪费）
interface UserApi {
    @GET("user/profile")
    suspend fun getProfile(): User
}
suspend fun fetchProfile() = withContext(Dispatchers.IO) { // 多余！Retrofit 内部已切线程
    userApi.getProfile()
}

// ✅ 正例：Retrofit 2.6.0+ 原生主线程安全，直接声明 suspend 即可在主线程安全调用
interface UserApi {
    @GET("user/profile")
    suspend fun getProfile(): User
}
suspend fun fetchProfile(): User = userApi.getProfile()
```

**Room**  

- 一次性增删改查：声明 `suspend fun insert(user: User)`
- 持续监听表变化：返回 `Flow<List<User>>`

原生主线程安全：Room 自动在内部磁盘 I/O 线程池执行查询与事务；返回 `Flow` 时，数据库表一旦发生变更会自动发射最新数据。

```kotlin
// ❌ 反例：一次性查询返回 Flow 却只取一次，或用普通同步方法导致主线程查库崩溃
@Dao
interface UserDao {
    @Query("SELECT * FROM users")
    fun getAllUsersSync(): List<User> // 在主线程调用直接抛出 IllegalStateException！
}

// ✅ 正例：增删改用 suspend（自动切磁盘 IO 线程），列表观察返回 Flow（表变更自动推新数据）
@Dao
interface UserDao {
    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertUser(user: User)

    @Query("SELECT * FROM users")
    fun observeAllUsers(): Flow<List<User>>
}
```

**LiveData**  

过渡方案：使用 `liveData { emit(api.fetch()) }` 构建器，或通过 `flow.asLiveData()` 转换
现代推荐：在 `ViewModel` 中用 `StateFlow` 替代 `LiveData`

`liveData {}` 块拥有生命周期感知能力（无观察者时自动取消）；但在纯 Kotlin / Compose 架构中，`StateFlow` 具备更强的操作符生态和跨平台能力。

## Android 协程最佳实践

**坚持数据层“主线程安全（Main-Safety）”**  

任何对外暴露的 `suspend` 函数（Repository / UseCase 层）都必须保证可以直接在 `Dispatchers.Main` 中安全调用。遇到耗时磁盘读写或复杂 JSON 计算时，由函数内部自行通过 `withContext(Dispatchers.IO)` 或 `Dispatchers.Default` 切换线程，不要把切线程的负担甩给 `ViewModel`。

```kotlin
// ❌ 反例：Repository 暴露阻塞主线程的“伪挂起函数”，把切线程的责任甩给调用方 ViewModel
class FileRepository {
    suspend fun parseLargeJson(raw: String): Config {
        return Gson().fromJson(raw, Config::class.java) // 纯 CPU 密集同步解析，卡死主线程！
    }
}

// ✅ 正例：Repository 自己通过 withContext 切走线程，确保任何调用方在 Main 线程调用都绝对安全
class FileRepository(private val defaultDispatcher: CoroutineDispatcher = Dispatchers.Default) {
    suspend fun parseLargeJson(raw: String): Config = withContext(defaultDispatcher) {
        Gson().fromJson(raw, Config::class.java)
    }
}
```

**ViewModel 负责启动协程，不向 UI 暴露挂起函数**  

`ViewModel` 应该在内部通过 `viewModelScope.launch` 启动协程，并将结果更新到 `StateFlow`（页面状态）或 `Channel`（一次性 Toast / 导航事件）中供 UI 观察，而不是让 Activity/Fragment 直接调用 `ViewModel` 的 `suspend` 方法。

```kotlin
// ❌ 反例：ViewModel 暴露 suspend 方法让 Activity 自己 launch（屏幕旋转时请求容易被意外中断）
class LoginViewModel : ViewModel() {
    suspend fun login(user: String, pwd: String): Boolean = repo.login(user, pwd)
}

// ✅ 正例：ViewModel 内部用 viewModelScope 启动协程，通过 StateFlow 驱动 UI 状态
class LoginViewModel(private val repo: AuthRepository) : ViewModel() {
    private val _uiState = MutableStateFlow(LoginUiState())
    val uiState: StateFlow<LoginUiState> = _uiState.asStateFlow()

    fun onLoginClick(user: String, pwd: String) {
        viewModelScope.launch {
            _uiState.update { it.copy(isLoading = true) }
            val success = repo.login(user, pwd)
            _uiState.update { it.copy(isLoading = false, isSuccess = success) }
        }
    }
}
```

**依赖注入 Dispatcher，绝不硬编码**  

不要在代码里写死 `withContext(Dispatchers.IO)`，而是通过构造函数注入（如 Hilt 的 @IoDispatcher）。这样在编写 JVM 单元测试时，可以轻松替换为 TestDispatcher 实现毫秒级虚拟时间测试。

```kotlin
// ❌ 反例：硬编码 Dispatchers.IO，单元测试时无法替换为虚拟时间调度器，导致测试变慢或竞态失败
class NewsRepository(private val api: NewsApi) {
    suspend fun fetchNews() = withContext(Dispatchers.IO) { api.getNews() }
}

// ✅ 正例：通过构造函数注入 CoroutineDispatcher，测试时可轻松传入 TestDispatcher
class NewsRepository(
    private val api: NewsApi,
    private val ioDispatcher: CoroutineDispatcher = Dispatchers.IO
) {
    suspend fun fetchNews() = withContext(ioDispatcher) { api.getNews() }
}
```

**异常捕获严禁吞掉 CancellationException**  

在挂起函数中使用 try-catch 或封装工具类时，遇到 CancellationException 必须重新 throw（建议使用自定义的 suspendRunCatching 替代标准库 runCatching），防止破坏页面销毁时的协程取消链路。

```kotlin
// ❌ 反例：用标准库 runCatching 吞掉 CancellationException，且 finally 里直接调挂起函数导致清理中断
suspend fun syncData() {
    try {
        runCatching { api.upload() } // 吞掉了取消异常！
    } finally {
        localDao.updateSyncStatus("ABORTED") // 协程已取消，此挂起调用会直接抛异常失败！
    }
}

// ✅ 正例：放行 CancellationException，并使用 NonCancellable 保证收尾挂起操作完整执行
suspend fun syncData() {
    try {
        api.upload()
    } catch (e: Throwable) {
        if (e is CancellationException) throw e // 必须放行取消信号！
        handleNetworkError(e)
    } finally {
        withContext(NonCancellable) {
            localDao.updateSyncStatus("FINISHED") // 保证数据库收尾动作不被取消打断
        }
    }
}
```

**关键收尾操作包裹在 NonCancellable 中**  

如果协程被取消后，必须在 finally 块中调用挂起函数完成收尾（如更新 Room 数据库状态），务必用 withContext(NonCancellable) 包裹，避免收尾代码被取消状态二次中断。

---

*参考*  

[1] Android Developers. [在 Android 中使用协程的最佳实践](https://developer.android.google.cn/kotlin/coroutines/coroutines-best-practices?hl=zh-cn). Accessed 2026-12-02.  
