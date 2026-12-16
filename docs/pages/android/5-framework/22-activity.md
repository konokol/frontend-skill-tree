# Activity

## 启动流程总览

大致流程：APP发起 -> ATMS/AMS决策 -> Zygote 孵化 App 进程 -> 反射创建 ActivityThread -> 生命周期回调 -> 首帧上屏。

Activity 的启动涉及到 **发起方 APP**、**system_server**、**Zygote进程**、**目标APP** 共 4 个进程之间的异步协作，核心流程通过 Binder 的双向通信来驱动状态流转。

![启动流程](../../../img/activity-launch.jpg)

## 架构演进

- **Android 9**：引入 **`ClientTransaction` 事务模型**，收口 `IApplicationThread` 几十个零散接口为统一的 `scheduleTransaction`，减少 Binder 通信频次，并在客户端通过 `TransactionExecutor` 状态机自动补全缺失生命周期。
- **Android 10**：将 Activity 及容器调度从臃肿的 AMS 剥离至 **`ATMS`（ActivityTaskManagerService）**，归入 `com.android.server.wm` 包下，隔离全局锁竞争。
- **Android 11 / 12**：废弃双层平行树与桥接类，合并为单一的 **`WindowContainer` 树**（`ActivityStack` 与 `TaskRecord` 合并为 `Task`）。
- **Android 12L / 13+**：为支持折叠屏平行视界（Activity Embedding），在 `Task` 下引入 **`TaskFragment` 并发容器**（取代早期 `ActivityStack` 的调度职责），允许同 Task 左右两屏同时处于 `RESUMED`；同时将过渡动画下放至 `SystemUI` 进程（**Shell Transitions**），启动屏升级为标准化 **`SplashScreen`**。
- **Android 14 / 15+**：将后台启动限制（BAL）独立重构为 **`BackgroundActivityStartController`**，收紧 `PendingIntent` 后台拉起授权。

## 详细启动流程

### 客户端发起请求

**【1】APP 进程：Context 中发起请求。**

启动 Activity 都由 `Context.startActivity` 发起，最终调到 `Instrumentation.execStartActivity`。`Instrumentation` 中通过 `ActivityTaskManager.getService()` 获取到 ATMS 的 Binder 代理，调用 `startActivity` 把请求发给 system_server 进程。这里是第一次 Binder 通信。

```text
Context.startActivity()
  -> Context.startActivityForResult() 
    -> Instrumentation.execStartActivity()
```

### system_server 系统调度

在早期的 Android 版本中，系统调度归 AMS 管，但是除了四大组件的调度，进程的创建和回收、任务栈调度、权限校验等也都在里面，功能十分臃肿。

于是在 Android 10 之后，AMS 中 Activity 及其容器的调度职责被迁移到 ATMS(ActivityTaskManagerService) 中了。拆分后，AMS 回归纯粹的“进程与后台组件管理者”（负责进程生命周期、内存低杀、Service/Broadcast/Provider 调度）；而 ATMS 专注于“前台页面与任务栈调度”。

其实单独代码臃肿并不足以促使 Android 拆分这样一个核心的类，根本目的还是为了解决历史债务问题：

- **打通与 WMS 的隔阂**，这才是核心的原因，把 ATMS 直接放进 wm 包下，让 Activity 调度与窗口层级树合二为一，消除早期 AMS 和 WMS 维护平行层级树带来的状态同步开销与死锁风险。
- **隔离锁竞争，提升系统并发性能**，在旧架构中，AMS 拥有一把巨大的内部全局锁（`synchronized (this)`），前后台组件都抢这个锁。拆分之后前台 Activity 和窗口调度统一使用 `WindowManagerGlobalLock`（全局窗口锁），大幅减少了后台活动对前台 UI 响应速度的干扰。
- **为了更好地支撑折叠屏、多屏与分屏等复杂窗口形态的演进**，多屏状态下，Activity 的生命周期越来越强依赖于窗口的可见性（Visible）和焦点（Focus）状态。

ATMS 源码位于 [frameworks/base](https://android.googlesource.com/platform/frameworks/base) 仓库下的 services/core/java/com/android/server/wm/ActivityTaskManagerService.java

**【2】system_server进程：ActivityStarter 路由分发。**

ATMS 收到客户端的 `ActivityTaskManagerService.startActivity` 请求后，会交给 `ActivityStarter` 来进行路由分发。

```text
ActivityTaskManagerService.startActivity
  -> ActivityTaskManagerService.startActivityAsUser
  -> ActivityStartController.obtainStarter
  -> ActivityStarter.setCaller / setIntent / setResultTo / ... (链式调用，参数装配)
  -> ActivityStarter.execute
```

**【3】system_server进程：ATMS 进行决策。**

`ActivityStarter` 在这里的核心工作有三个：

第一，解析 `Activity` 信息，创建目标 Task 并入栈。

通过 `PackageManager` 解析 Intent 与 Manifest 配置、校验权限、并创建服务端映射对象 `ActivityRecord`；接着结合 LaunchMode 和 Intent Flags 确定目标 Task 并压入 `TaskFragment` 栈顶。

*在早期架构中这些调度职责主要集中在 ActivityStack 里，Android 12L/13 为了支持大屏平行视界才在 Task 下引入了 TaskFragment 并发容器，允许同一个 Task 左右两屏同时存在两个处于 RESUMED 状态的 Activity。*

*BackgroundActivityStartController.checkBackgroundActivityStart 是 Android 14/15 BAL 重点收紧的地方，连 PendingIntent 后台拉起都需要显式声明授权模式，校验通过后才会创建 ActivityRecord。*

```text
ActivityStarter.execute
  -> ActivityStarter.executeRequest
       -> ActivityTaskSupervisor.resolveIntent (通过 PackageManagerService 匹配解析 Intent)
       -> ActivityTaskSupervisor.resolveActivity (读取 Manifest 配置，生成具体的 ActivityInfo)
       -> ActivityTaskSupervisor.checkStartAnyActivityPermission (校验组件导出状态及声明权限)
       -> BackgroundActivityStartController.checkBackgroundActivityStart (BAL 后台启动限制校验)
       -> ActivityRecord.Builder.build (构建目标 ActivityRecord 实例)
       -> ActivityStarter.startActivityUnchecked
            -> ActivityStarter.startActivityInner (处理 LaunchMode/Flags，确定目标 Task 并入栈)
                 -> TaskFragment.addChild (将新 ActivityRecord 压入目标 TaskFragment 栈顶)
                 -> RootWindowContainer.resumeFocusedTasksTopActivities
                 -> Task.resumeTopActivityUncheckedLocked
```

第二，挂起新页面的启动流程，通知发起方栈顶页面执行 `onPause` 。

通过 `RootWindowContainer.resumeFocusedTasksTopActivities` 驱动栈顶恢复，当检测到当前仍有处于 RESUMED 状态的旧 Activity 时，会先将它的 `ActivityRecord` 标记为 PAUSING 状态。在 `TaskFragment.startPausing` 中，先埋下 500 毫秒的 Pause 超时兜底消息，然后通以 `oneway` 异步 `Binder` 通知发起方 App 执行 `onPause`，同时挂起当前新页面的启动流程。

```text
Task.resumeTopActivityUncheckedLocked
  -> Task.resumeTopActivityInnerLocked (检测到前台仍有处于 RESUMED 状态的旧 ActivityRecord)
       ├─ [跨 Task 跳转] -> TaskDisplayArea.pauseBackTasks (挂起后台 Task 中的旧页面)
       │    -> TaskFragment.startPausing
       │
       └─ [同 Task 跳转] -> TaskFragment.resumeTopActivity (挂起当前 TaskFragment 中的旧页面)
            -> TaskFragment.startPausing
                 -> ActivityRecord.schedulePauseTimeout (在 system_server 埋下 500ms 超时兜底消息)
                 -> ClientLifecycleManager.scheduleTransactionItem (构建包含 PauseActivityItem 的事务)
                 -> IApplicationThread.scheduleTransaction (oneway 异步 Binder 通知发起方 App，同时中止本次方法返回，新页面保持挂起)
```

APP 进程中，当收到 `scheduleTransaction` 的调用后，会通过 `ActivityThread` 调度生命周期，最终执行到 `onPause`，执行完之后通过 `ActivityClient.activityPaused` 同步 `Binder` 调用，通知 ATMS 当前 `Activity` 已经 pause 完成。

如果原页面的 onPause 耗时超过 500ms 未回调 activityPaused，ATMS 会触发超时机制，不再继续等待，而是强制调用 completePause 将旧页面置为 PAUSED，强行恢复后续新页面的启动流程（防止页面跳转彻底卡死）；与此同时，该进程也会被系统记录超时并触发后续的 ANR 监控判定。”

```text
ApplicationThread.scheduleTransaction
  -> ActivityThread.H.handleMessage (处理 EXECUTE_TRANSACTION 消息切换到主线程)
  -> TransactionExecutor.execute
  -> PauseActivityItem.execute
  -> ActivityThread.handlePauseActivity
  -> ActivityThread.performPauseActivity
  -> Instrumentation.callActivityOnPause
  -> Activity.onPause (执行开发者重写的 onPause 生命周期逻辑)
  -> PauseActivityItem.postExecute
  -> ActivityClient.activityPaused (同步 Binder 回调 system_server，汇报旧页面已暂停完成)
    -> IActivityClientController.activityPaused
```

第三，system_server 进程收到回调，解除挂起并继续启动新页面。

`ActivityClientController` 在收到 activityPaused 的调用后，通过 `TaskFragment.completePause` 移除超时消息、将旧页面置为 PAUSED，并重新驱动栈顶恢复，最终路由到 `TaskFragment.startSpecificActivity`（早期版本在 `RootWindowContainer` 中）。

```text
ActivityClientController.activityPaused
  -> ActivityRecord.activityPaused
  -> TaskFragment.completePause
       -> ActivityRecord.completePause (移除 500ms 超时兜底，旧页面状态置为 PAUSED)
       -> RootWindowContainer.resumeFocusedTasksTopActivities (重新驱动全局焦点栈)
       -> Task.resumeTopActivityUncheckedLocked
       -> Task.resumeTopActivityInnerLocked
       -> TaskFragment.resumeTopActivity (锁定新创建的 ActivityRecord)
       -> TaskFragment.startSpecificActivity (分流检查：进程不存在则走 Zygote 冷启动；已存在则往下走)
       -> TaskFragment.realStartActivityLocked
            -> ClientLifecycleManager.scheduleTransactionItem (下发 LaunchActivityItem + ResumeActivityItem)
            -> IApplicationThread.scheduleTransaction (通知目标 App 创建并启动新页面)
```

### 目标进程创建和应用初始化

**【4】system_server进程：校验进程记录并异步发起创建。**

在 `TaskFragment.startSpecificActivity` 中，ATMS会获取目标进程的 `WindowProcessController`，并同时校验两个条件：进程记录不为空，且它的 `IApplicationThread` 已经完成绑定（即 `wpc != null && wpc.hasThread()`），以此区分冷启动与温/热启动。

在冷启动场景下，目标进程还不存在，ATMS 会先挂起当前的 `ActivityRecord`，同时调用 `startProcessAsync` 异步通知 AMS 发起异步创建进程的请求。AMS 通过 `LocalSocket` 向 Zygote 进程发送请求（避免阻塞窗口管理器的全局锁）。

*之所以这里用 Socket 而不是 Binder，是因为 Zygote 需要 fork 子进程，而多线程的 Binder 线程池在 fork 时极易引发锁无法释放的死锁问题。*

非冷启动场景，则直接进入 `TaskFragment.realStartActivityLocked` 开始生命周期的调度。

```text
TaskFragment.startSpecificActivity
  -> ATMS.getProcessController (根据进程名和 UID 查找对应的 WindowProcessController)
  ├─ [分支 A：wpc != null && wpc.hasThread() (温/热启动)] -> 直接进入 TaskFragment.realStartActivityLocked
  └─ [分支 B：进程未创建或未完成绑定 (冷启动)]
       -> ATMS.startProcessAsync (将 ActivityRecord 留在栈顶挂起，通过 Handler 异步抛给 AMS 避免阻塞 WM 全局锁)
       -> AMS.startProcessLocked
       -> ProcessList.startProcessLocked
       -> ProcessList.startProcess (构建进程启动参数、创建目标进程的 ProcessRecord 占位)
       -> ZygoteProcess.start
       -> ZygoteProcess.openZygoteSocketIfNeeded (连接 Zygote 的 LocalSocket)
       -> ZygoteProcess.zygoteSendArgsAndGetResult (向 Zygote 写入孵化指令，阻塞等待返回新进程的 PID)
```

**【5】Zygote 进程 -> 目标 App 进程：fork 目标 APP 进程并进行主线程初始化。**

Zygote 进程收到 Socket 请求后，fork 出全新的目标 App 进程；新进程随即通过反射执行入口方法 `ActivityThread.main()`，初始化主线程 `Looper` 与 `ApplicationThread`，并通过 `Binder` 主动调用 system_server 进程的 `AMS.attachApplication` 交出控制权。

```text
ZygoteInit.main
  -> ZygoteServer.runSelectLoop (Zygote 监听到 Socket 请求)
  -> ZygoteConnection.processCommand
  -> Zygote.forkAndSpecialize (底层调用 Linux fork 孵化出全新的目标 App 子进程)
  -> ZygoteConnection.handleChildProc (进入目标 App 子进程空间)
  -> ZygoteInit.zygoteInit
  -> RuntimeInit.applicationInit
  -> RuntimeInit.findStaticMain (反射查找 android.app.ActivityThread 类)
  -> ActivityThread.main (目标 App 进程真正的 Java 层入口)
       -> Looper.prepareMainLooper (初始化主线程消息队列 Looper)
       -> ActivityThread.attach (创建 ApplicationThread 实例)
       -> IActivityManager.attachApplication (同步 Binder 回调 system_server，交出 IApplicationThread 代理)
```

**【6】system_server 进程 -> 目标 App 进程：绑定 Application 并唤醒挂起的 ActivityRecord。**

system_server 进程中的 AMS 收到 `attachApplication` 请求后，先通过 `IApplicationThread.bindApplication` 异步向目标 App 进程发送绑定指令（触发客户端依次完成 LoadedApk 初始化、反射 创建 Application 实例并执行 attachBaseContext、初始化 ContentProvider 以及 Application.onCreate）。

紧接着，AMS 在 system_server 进程内部同步调用 `ATMS.attachApplication`，唤醒之前挂起的 `ActivityRecord`，进入 `TaskFragment.realStartActivityLocked` 异步下发启动事务。

```text
AMS.attachApplication
  -> AMS.attachApplicationLocked
       -> IApplicationThread.bindApplication (oneway 异步 Binder 通知目标 App 创建 Application 并执行 onCreate)
       -> ATMS.attachApplication (system_server 内部回调，通知 ATMS 目标进程已就绪)
       -> RootWindowContainer.attachApplication
       -> RootWindowContainer.startActivityForAttachedApplicationIfNeeded (从任务栈顶捞出之前挂起的 ActivityRecord)
       -> TaskFragment.realStartActivityLocked (正式回归主干，构建 Launch + Resume 事务下发给目标 App)
```

### Activity 实例创建与生命周期执行

**【7】system_server 进程：构建和下发启动事务。**

在 system_server 进程 `TaskFragment.realStartActivityLocked` 方法中，ATMS 通过 `ClientLifecycleManager.scheduleTransactionItem` 构建包含 `LaunchActivityItem` 和最终状态 `ResumeActivityItem` 的事务（高版本在内部做了事务聚合以减少 Binder 通信开销），通过一次 `oneway Binder` 通信异步发回给 App 进程。

至此 system_server 进程的工作已经基本结束了，后续的生命周期调度都是在APP进程内。

*ClientTransaction 事务模型是 Android 9 才引入的，在此之前生命周期都是在 IApplicationThread.aidl 直接调用的。这种方式有很多局限性：*

- *跨进程 Binder 通信开销过大，无法进行指令合并*
- *状态跳转依赖 AMS 手动编排，极易出现生命周期错乱*
- *IApplicationThread 接口极度膨胀，扩展性差*
- *插件化 Hook 成本极低（变相促使安全加固*

```text
TaskFragment.realStartActivityLocked
  -> ClientLifecycleManager.scheduleTransactionItem (高版本内部自动聚合 LaunchActivityItem + ResumeActivityItem)
  -> IApplicationThread.scheduleTransaction (oneway 异步 Binder 调用，切向目标 App 进程)
```

**【8】App 进程：事务驱动主线程状态机分发，调度生命周期。**

App 进程 的 `ApplicationThread` 收到后，通过主线程 `Handler H` 切换到主线程，交由 `TransactionExecutor` 状态机执行。它会自动补全中间缺失的状态（onStart），按顺序驱动 `onCreate`、`onStart` 和 `onResume`。

```text
ApplicationThread.scheduleTransaction
  -> ActivityThread.H.handleMessage (处理 EXECUTE_TRANSACTION 消息，切换到目标 App 主线程)
  -> TransactionExecutor.execute
  -> TransactionExecutor.executeCallbacks (遍历执行事务中的普通动作 Item)
```

1、Activity 实例化与布局加载（onCreate）：

在 `ActivityThread.performLaunchActivity` 中，目标 App 进程 通过 `Instrumentation` 反射创建 `Activity` 实例，创建 `ContextImpl` 并执行 `Activity.attach`，同时实例化 `PhoneWindow`。我们在 `onCreate` 里调用 `setContentView`，其实只完成了 `DecorView` 的创建和 XML 解析，此时界面并不可见。

```text
-> LaunchActivityItem.execute
       -> ActivityThread.handleLaunchActivity
       -> ActivityThread.performLaunchActivity
            -> Instrumentation.newActivity (通过 ClassLoader 反射实例化目标 Activity)
            -> Activity.attach (创建 ContextImpl、实例化 PhoneWindow 并关联 WindowManagerImpl)
            -> Instrumentation.callActivityOnCreate
            -> Activity.onCreate
                 -> PhoneWindow.setContentView (创建 DecorView 并将业务 XML 布局加载到 contentParent 中，此时不可见)
```

2、状态补全（onStart）

`TransactionExecutor.cycleToPath` 计算状态路径，自动补全并执行 `StartActivityItem` 触发 `onStart`。

```text
-> TransactionExecutor.executeLifecycleState (驱动达到事务指定的最终状态 Resume)
       -> TransactionExecutor.cycleToPath (对比当前状态与目标状态，自动补全中间缺失的 onStart)
            -> StartActivityItem.execute -> ActivityThread.handleStartActivity -> Activity.onStart
```

3、窗口挂载与首帧绘制（onResume）

执行 `ResumeActivityItem` 触发 `Activity.onResume` 后，紧接着在 `ActivityThread.handleResumeActivity` 中调用 `WindowManagerImpl.addView()` 创建核心对象 `ViewRootImpl`。`ViewRootImpl.setView()` 会触发第一次 `requestLayout()` 并向 `Choreographer` 注册 VSYNC 信号，等下一个 VSYNC 信号到来并完成测量（Measure）、布局（Layout）、绘制（Draw）三大流程后，界面才真正渲染上屏。

```text
-> ResumeActivityItem.execute
  -> ActivityThread.handleResumeActivity
    -> ActivityThread.performResumeActivity
      ->Activity.performResume 
      -> Instrumentation.callActivityOnResume
        -> Activity.onResume
    -> WindowManagerImpl.addView (将 DecorView 交给 WindowManagerGlobal)
      -> WindowManagerGlobal.getInstance().addView (初始化进程级单例 WindowManagerGlobal)
        -> ViewRootImpl.setView (创建 ViewRootImpl，建立与 WMS 的跨进程双向通道)
          -> ViewRootImpl.requestLayout
            -> ViewRootImpl.scheduleTraversals (向 Choreographer 注册 VSYNC 垂直同步回调)
            -> ViewRootImpl.doTraversal -> ViewRootImpl.performTraversals (收到 VSYNC 后执行 measure/layout/draw，首帧上屏)
```

## 总结

![启动时序图](../../../img/activity-launch-flow.jpg)

---

*参考*  

[1] aosp. [https://android.googlesource.com/platform/frameworks/base](https://android.googlesource.com/platform/frameworks/base). googlesource, android17-release  
[2] zhpanvip. [Activity 的启动流程](https://github.com/zhpanvip/AndroidNote/wiki/Activity-%E7%9A%84%E5%90%AF%E5%8A%A8%E6%B5%81%E7%A8%8B). Github, 2025  
[3] 送者为王. [【系统之音】Activity启动流程源码分析](https://www.cnblogs.com/andy-songwei/p/13508185.html). 博客园, 2020-08-15
[4] 帅次. [Android 高级工程师面试：Activity 启动流程](https://mp.weixin.qq.com/s/z9tNxSE2o6iB1kSVOeehnw). 微信公众号, 2026-06-16
