# APP 常见的架构

## UI 表现层架构

### MVC

Model - View - Controller

![MVC](../../../img/arch-mvc.jpg)

- **Model**：数据模型与业务逻辑（网络请求、数据库操作）。
- **View**：XML 布局文件（负责界面展示）。
- **Controller**：Activity / Fragment（负责接收用户交互并调度 Model）。

**优缺点**：

结构简单，但 Android 中 XML 控制力弱，导致 Activity 既要当 View 又要当 Controller，代码极度臃肿（上帝类），难以进行单元测试。

**常见问题**：

1. Activity / Fragment 极度臃肿（上帝类问题）  
   **原因**：Android 中 XML 布局控制能力有限，动态修改 UI、生命周期管理、事件监听全部堆砌在 Activity 中，导致它既当 View 又当 Controller。  
   **解决**：升级为 MVP 或 MVVM，将业务逻辑与数据调度抽离到独立类中；或按功能模块拆分自定义 View / Fragment。
2. 难以进行单元测试  
   **原因**：业务逻辑与 Android 框架（`Context`、`View`）深度耦合，无法在本地 JVM 上直接跑 JUnit 测试。  
   **解决**：将纯数据计算、网络解析逻辑剥离为不依赖 Android SDK 的独立工具类或 Model 层。  

### MVP

Model - View - Presenter

![MVP](../../../img/arch-mvp.jpg)

- **Model**：数据与业务逻辑。
- **View**：Activity / Fragment 实现的 View 接口（仅负责纯粹的 UI 绘制）。
- **Presenter**：中间桥梁，持有 View 和 Model 的引用，处理所有业务逻辑。

**优缺点**：

彻底解耦了 View 和 Model，便于单元测试；但随着业务复杂会导致接口数量爆炸，且 Presenter 持有 View 引用，若生命周期处理不当极易引发内存泄漏。

常见问题：

1. 内存泄漏（Memory Leak）  
   **原因**：Presenter 持有 Activity/Fragment（View）的强引用，当页面销毁但异步网络请求尚未结束时，Activity 无法被 GC 回收。  
   **解决**：
      1. 使用 弱引用（`WeakReference`） 持有 View，并在调用前判空。
      2. 在 `Activity.onDestroy()` 中主动调用 `presenter.detachView()` 释放引用并取消异步任务。
      3. 结合 Jetpack `LifecycleObserver`，让 Presenter 自动感知页面生命周期并在 `ON_DESTROY` 时自我清理。
2. 接口爆炸与模板代码过多  
    **原因**：每个页面都要写一套 `Contract` 契约接口（`IView`、`IPresenter`），大量 `showLoading()`、`hideLoading()` 方法重复定义。  
    **解决**：抽取 `BaseView` / `BasePresenter` 封装通用状态；对于简单页面合并接口，或直接向 MVVM 演进以彻底消除 View 接口。  

### MVVM

Model - View - ViewModel

![MVVM](../../../img/arch-mvvm.jpeg)

- **Model**：数据仓库（Repository）与实体类。
- **View**：Activity / Fragment / XML（通过观察者订阅数据变化）。
- **ViewModel**：管理 UI 相关数据与状态，通过 `LiveData` / `StateFlow` 或 `DataBinding` 驱动 UI 自动刷新。

**优缺点**：

目前 Android 原生开发主流。`ViewModel` 具备生命周期感知能力（屏幕旋转不丢失数据），且不持有 View 引用，天然规避了内存泄漏。

**常见问题**：

1. 状态分散与状态冲突（“状态爆炸”）  
   **原因**：页面复杂时，ViewModel 中会定义十几个独立的 `LiveData` / `StateFlow`（如 `isLoading`、`userInfo`、  `errorMsg`、`isEmpty`），容易出现“既显示 Loading 又显示 Error”的非法中间状态。  
   **解决**：引入 MVI 的单一状态思想，将分散的状态合并为一个不可变的 `UiState` 数据类（`data class ProfileUiState(...)`），每次只更新并发送一个完整状态。  
2. 数据倒灌（粘性事件问题）  
   **原因**：使用 `LiveData` 传递一次性事件（如弹出 Toast、页面跳转）时，屏幕旋转重建后观察者重新订阅，会导致旧的 Toast 再次弹出。  
   **解决**：
      1. 使用 Kotlin `Channel` 配合 `receiveAsFlow()` 处理一次性 UI 事件（Event）。  
      2. 或将一次性事件作为状态的一部分放入 `UiState` 中（如 `val userMessage: String?`），UI 消费完该消息后立即通知 ViewModel 将其重置为 `null`（Google 官方推荐做法）。  
3. ViewModel 越来越庞大  
   **原因**：把所有业务计算、数据格式转换、多数据源合并逻辑全塞进 ViewModel。  
   **解决**：引入 Domain 层（UseCase） 分担复杂业务逻辑，将数据源转换逻辑下沉到 Repository 层。  

### MVI

Model - View - Intent

![MVI](../../../img/arch-mvi.jpg)

- **Model (UiState)**：不可变的单一状态对象（代表页面的完整状态）。
- **View**：订阅 `UiState` 并渲染界面，同时将用户操作封装为 Intent 发送出去。
- **Intent**：用户的操作意图或事件（Action / Event）。

**核心特点**：

严格的单向数据流（UDF）。将页面所有状态收敛到一个 `UiState` 中，彻底解决了 MVVM 中多个 `LiveData` 导致的“状态分散”和“状态冲突”问题。

存在问题：

1. 局部刷新性能开销大（过度重组/重绘）
   **原因**：所有状态都在一个庞大的 `UiState` 对象中，每次调用 `copy()` 修改其中某一个字段，都会触发整个 `UiState` 发射新值，导致无关的 UI 组件跟着刷新。  
   **解决**：  
    1. Jetpack Compose 中：确保 `UiState` 所有属性均为不可变类型（`val`、`ImmutableList`），利用 Compose 的智能重组（Smart Recomposition）跳过未变化的参数。
    2. 传统 View 体系中：使用 Flow 的 `.distinctUntilChanged()` 或 `.map { it.subState }.distinctUntilChanged()` 精确监听局部字段变化。
2. 样本代码繁琐（样板代码多）  
   **原因**：每个微小的点击都要定义密封类 `Intent`，并在 `when` 分支中处理，再写 `reduce` 逻辑更新状态。  
   **解决**：不必教条式全盘照搬前端 Redux 的繁琐写法；在 Android 中允许 View 直接调用 ViewModel 的明确方法（替代密封类 Intent），仅保留 **“单一不可变 `UiState` + 单向数据流”** 的核心精髓（即 **MVVM + UDF** 混合模式）。  

## 全局分层与高阶架构模式

### Clean

整洁架构 / 洋葱架构

![MVC](../../../img/arch-clean.jpg)

**核心思想**：由 Uncle Bob 提出，核心原则是依赖规则（外层依赖内层，内层对外一无所知），常与 MVVM 或 MVI 结合使用。

**三层结构**：

- **表现层 (Presentation Layer)**：包含 UI（Activity/Compose）和 ViewModel。
- **领域层 (Domain Layer)**：包含纯粹的业务实体（Entity）和用例（UseCase / Interactor），不依赖任何 Android 框架 API，可高度复用。
- **数据层 (Data Layer)**：包含 Repository 实现类、网络数据源（Retrofit）和本地数据源（Room）。

**常见问题**：

1. 问题 1：过度设计与类爆炸（简单业务复杂化）
   **原因**：即使只是一个简单的“获取用户信息”接口，也要强制写 `Entity`、`DTO`、`Mapper`、`Repository接口`、`Repository实现`、`UseCase`、`UiState` 等七八个文件，开发效率低。  
   **解决**：**按需分层（pragmatic approach）**：
       - **Domain 层（UseCase）设为可选**：只有当某个业务逻辑**在多个 ViewModel 之间复用**，或**逻辑极其复杂需要独立单测**时才创建 UseCase；简单透传直接让 ViewModel 调用 Repository。  
       - **省略不必要的接口**：只有当 Repository 存在多种实现（如 Mock 测试、多渠道切换）时才抽离接口，否则直接注入具体实现类。  
2. 多层数据模型转换成本高（Mapper 地狱）  
   **原因**：网络层（`NetworkDto`）、数据库层（`DbEntity`）、领域层（`DomainModel`）、UI 层（`UiModel`）之间需要编写大量字段拷贝代码。
   **解决**：在轻量级项目中，允许直接复用同一套 Kotlin `data class`（通过注解同时兼容 Retrofit 解析与 Room 存储），仅在数据结构差异较大或涉及敏感字段隔离时才编写扩展函数（如 `fun UserDto.toDomainModel()`）进行转换。  

### Google 官方现代应用架构

**核心思想**：Google 结合 **MVVM/MVI + Clean Architecture** 思想精简而成的官方标准指南，强调**单向数据流**与**关注点分离**。

**架构分层**：

- **UI 层 (UI Layer)**：UI 元素（渲染数据） + 状态容器（ViewModel，生产状态）。
- **网域层 (Domain Layer - 可选)**：封装复杂或跨页面复用的业务逻辑（UseCase）。
- **数据层 (Data Layer)**：Repository（单一可信数据源）+ DataSource（网络、本地缓存）。

### VIPER

View - Interactor - Presenter - Entity - Router

![MVC](../../../img/arch-viper.jpeg)

**核心组成**：由 MVP 进一步细化拆分而来（早期在 iOS 较流行，部分严谨的跨端团队也在 Android 中使用）。

- **View**：只负责展示和传递事件。
- **Interactor**：专门处理业务逻辑和数据获取（相当于 UseCase）。
- **Presenter**：协调 View、Interactor 和 Router，将数据格式化后交给 View。
- **Entity**：纯数据模型。
- **Router**：专门负责页面跳转与路由导航逻辑。

**优缺点**：职责划分极其细致，符合单一职责原则；但类文件数量极多，模板代码繁重，不适合中小型快速迭代项目。

常见问题：

1. 学习成本高、文件数量极其庞大、开发速度慢
  **原因**：一个页面至少拆分为 5~6 个类，模块间通信链路过长（View -> Presenter -> Interactor -> Entity -> Interactor -> Presenter -> View）。  
  **解决**：  
    1. 使用 **代码生成插件 / 模板脚本** 一键生成 VIPER 基础骨架文件。  
    2. 在 Android 生态中，由于 Jetpack 提供了原生生命周期支持（`ViewModel`、`Navigation`），强烈建议直接迁移至 Google 官方推荐架构（MVVM/MVI + Clean），用 `ViewModel` 替代 `Presenter`，用 Jetpack `Navigation` 替代 `Router`。  

## 核心架构对比总结

| 架构模式 | 数据流向 | 核心优势 | 适用场景 |
| :--- | :--- | :--- | :--- |
| **MVC** | 双向/网状 | 上手最快，结构简单 | 极小型 Demo、简单工具类页面 |
| **MVP** | 双向（接口回调） | 彻底隔离视图与逻辑，易单测 | 传统 View 体系下的中大型老项目 |
| **MVVM** | 观察者驱动 | 生命周期安全，减少模板代码 | **目前企业级原生开发最通用架构** |
| **MVI** | **严格单向数据流** | 状态集中管理，可预测性强 | **Jetpack Compose 项目**、复杂交互页 |
| **Clean + MVVM** | 分层单向依赖 | 业务逻辑高度复用，数据源统一 | 中大型商业 App 的标准工程分层 |

---
*参考*  

[1] [应用架构指南](https://developer.android.google.cn/topic/architecture?hl=zh-cn)  
