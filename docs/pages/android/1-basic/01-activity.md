# Activity

## 基本概念

Activity 是 Android 四大组件之一，也是唯一可以直接与用户交互的组件。每个 Activity 都附着在一个全屏或非全屏窗口上，承载应用的交互界面。

一个应用中可以有多个 Activity，这些 Activity 都需要在 `AndroidManifest.xml` 中注册。多个 Activity 协同完成与用户的交互，但彼此之间关联较弱。不同的 Activity 通过 `Intent` 交互：显式启动时传入目标类名，隐式启动时甚至不需要指定类名。

## 生命周期

### 正常生命周期

![Activity 生命周期](../../../img/activity-lifecycle.png)

- **`onCreate()`**  
   `onCreate()` 是生命周期的第一个方法，每个 Activity 实例只会调用一次，一般用于执行初始化工作。  
   它接收一个 `Bundle` 参数。如果 Activity 是销毁后重建，`Bundle` 中会保存部分上次销毁时的数据，可用于恢复状态。  

- **`onStart()`**  
   `onStart()` 在 Activity 即将进入前台、向用户可见时调用，标志着“可见生命周期”的开始。  
   此时界面还无法响应用户交互，从源码来看，`ViewRootImpl` 挂载与首帧渲染要到 `onResume()` 阶段才会触发。  
   正常启动时，系统会紧接着执行 `onResume()`，因此 `onStart()` 必须快速完成，不能执行耗时操作，以免拖慢首帧显示。  

- **`onResume()`**  
   进入 `onResume()` 后，Activity 位于前台栈顶并可与用户交互。  
   只要没有发生页面跳转、弹窗遮挡或应用退到后台，它就会保持在该状态。多窗口模式下存在版本差异：
    - Android 7.0～9：遵循“单 Resume 原则”，分屏时只有获得焦点的窗口处于 `onResume()`，另一个完全可见但无焦点的窗口处于 `onPause()`。
    - Android 10 及以上：引入 Multi-Resume，多窗口下所有可见的栈顶 Activity 都可同时处于 `onResume()`，但同一时刻仍只有一个窗口拥有输入焦点。焦点切换时，系统会回调 `onTopResumedActivityChanged(boolean)`，常用于相机、麦克风等独占资源的互斥控制。

- **`onPause()`**  
   `onPause()` 表示 Activity 失去交互能力，例如失去焦点或即将被部分遮挡。该阶段适合执行轻量级资源释放工作，如注销传感器监听、暂停动画等。  
   启动新 Activity 时，必须等待原页面的 `onPause()` 执行完毕，新页面的创建与 `onResume()` 才会继续推进；ATMS 还设有 500 ms 的超时兜底。因此不能在 `onPause()` 中执行网络请求、大规模数据库读写等耗时操作。  
   页面是否继续进入 `onStop()`，取决于它是否完全不可见：  
    - 覆盖透明主题或对话框样式（`Theme.Dialog`）的新 Activity 时，原 Activity 虽然失去焦点并进入 `onPause()`，但画面仍然可见，因此不会触发 `onStop()`。
    - 普通 `Dialog` 或 `PopupWindow` 属于当前 Activity 的子窗口，不会触发 Activity 的 `onPause()`；生命周期仍停留在 `onResume()`，仅回调 `onWindowFocusChanged(false)`。

- **`onStop()`**  
   进入 `onStop()` 后，Activity 对用户已经不可见并完全进入后台。此时应释放后台不再需要的系统资源，例如停止动画、注销广播接收器，或将高耗电的精确定位切换为粗略定位。  
   与对耗时极其敏感的 `onPause()` 相比，`onStop()` 通常在新页面完成首帧渲染后，由主线程空闲消息 `IdleHandler` 触发，不会阻塞页面跳转。数据持久化可在该阶段异步触发；但 `onStop()` 仍运行在主线程，重度 I/O 或 CPU 密集型任务仍需切换到子线程或交由 `WorkManager` 执行。  
   从 Android 9 开始，系统用于保存瞬时状态的 `onSaveInstanceState()` 统一调整到 `onStop()` 之后执行。  

- **`onDestroy()`**  
   `onDestroy()` 是 Activity 实例销毁前执行的最后一个生命周期方法，主要用于释放与页面绑定的内存引用，例如取消协程或异步任务、移除 `Handler` 延迟消息、解绑监听器等。
   并非所有销毁都会触发 `onDestroy()`：
    - 会触发：主动调用 `finish()`、用户按返回键退出，以及屏幕旋转、折叠屏切换等配置变化引起的重建销毁。
    - 不会触发：系统通过 LMK 直接杀死后台进程、用户从最近任务列表移除应用或应用发生 Crash。此时进程会直接终止，因此重要数据不能依赖 `onDestroy()` 持久化。

- **`onRestart()`**  
   Activity 执行完 `onStop()` 后，如果再次返回且实例未被系统回收，就会执行 `onRestart() -> onStart() -> onResume()`，重新回到前台。  
   `onRestart()` 通常用于重新初始化在 `onStop()` 中释放的资源，例如重新注册广播接收器、恢复高精度定位或刷新页面数据。

### 异常生命周期

**1. `onPause()` 和 `onStop()` 不执行**

如果在 `onStart()` 中直接调用 `finish()`，Activity 尚未进入前台，因此不会执行 `onPause()` 和 `onStop()`。

**2. `onDestroy()` 不执行**

系统直接终止进程时，不会执行 `onDestroy()`，常见场景包括：

1. 系统因资源不足回收应用进程。
2. 在系统设置中强行停止应用，或执行 `adb shell am force-stop`。
3. Java 或 JNI 层发生未捕获异常，导致进程退出。
4. 发生 ANR 后，进程被系统或用户终止。
5. 调用 `Process.killProcess(pid)` 或 `System.exit(0)` 直接结束进程。

如果在 `onCreate()` 中直接调用 `finish()`，生命周期会从 `onCreate()` 直接进入 `onDestroy()`，跳过其他回调。

**3. 主动调用 `finish()` 后，10 秒才执行 `onDestroy()`**

调用 `finish()` 时，不会直接在本地主线程销毁 Activity，而是跨进程通知 ATMS 将当前页面标记为 `FINISHING`。在 Activity A 启动 Activity B 并结束自身的场景中，为了优先保障 B 的首帧渲染，ATMS 会延后执行 A 的 `onStop()` 和 `onDestroy()`：

1. 正常情况：B 完成首帧绘制后，通过主线程 `MessageQueue` 的 `IdleHandler` 通知 `system_server`。ATMS 随后下发 `DestroyActivityItem`，完成 A 的销毁。
2. 延迟原因：如果 B 通过 `Handler.post()` 持续向主线程发送高频消息，`MessageQueue` 始终忙碌，无法触发 `IdleHandler`，ATMS 就收不到正常销毁信号。
3. 超时兜底：`ActivityTaskSupervisor` 会设置 10 秒的 `DESTROY_TIMEOUT_MSG` 定时器。超时后，ATMS 强制下发销毁事务。

> 正确做法：页面转场期间，应避免使用 `Handler.post` 死循环驱动属性动画。优先使用基于 `Choreographer` 硬件 VSYNC 调度的 `ValueAnimator` 或 `ObjectAnimator`，或者在页面跳转前主动停止旧页面的循环任务。

## 状态保存与恢复

### 两种场景

**1. 内存不足导致进程被杀死**：

当系统内存不足时，Linux 内核的 LMK 会根据进程优先级（`oom_adj` 评分）从低到高查杀进程：

| 被系统杀死概率 | 进程层级 | 对应 Activity 状态与说明 |
| :--- | :--- | :--- |
| 最小 | 前台进程（Foreground） | 处于栈顶并与用户交互（`onCreate()`、`onStart()`、`onResume()`） |
| 较小 / 中 | 可见进程（Visible） | 失去焦点但画面仍部分或全部可见（处于 `onPause()`，如被透明 Activity 遮挡） |
| 大 | 后台进程（Background） | 已退入后台且画面完全不可见（已执行 `onStop()`，进入后台缓存池） |
| 最大 | 空进程（Empty） | 栈内所有 Activity 均已销毁，进程内无活跃组件，仅作为启动缓存 |

**2. 配置变化（Configuration Change）导致重建**：

横竖屏旋转、折叠屏展开或折叠、分屏尺寸调整、系统语言或深色模式切换时，系统默认会销毁并重建 Activity，以重新加载匹配的资源。可通过 `AndroidManifest.xml` 中的 `android:configChanges` 控制行为，两种行为互斥：

- 默认行为（未配置或未命中）：执行完整销毁重建链 `onPause() -> onStop() -> onSaveInstanceState() -> onDestroy() -> onCreate() -> onStart() -> onRestoreInstanceState() -> onResume()`，不回调 `onConfigurationChanged()`。
- 拦截重建（显式声明配置项）：例如配置 `android:configChanges="orientation|screenSize|smallestScreenSize|screenLayout|keyboardHidden"` 后，Activity 不再销毁重建，系统仅回调 `onConfigurationChanged(Configuration newConfig)` 供开发者刷新 UI，也不会触发 `onSaveInstanceState()`。

### 状态保存

当 Activity 面临非主动销毁时，系统会回调 `onSaveInstanceState()`，允许开发者将瞬时状态写入 `Bundle`，并在重建时通过 `onCreate(Bundle)` 或 `onRestoreInstanceState(Bundle)` 恢复。

**调用时机**：

- Android 9（API 28）之前：在 `onStop()` 之前执行。
- Android 9 及以上：在 `onStop()` 之后执行，即 `onPause() -> onStop() -> onSaveInstanceState()`。

*用户按返回键或调用 `finish()` 主动销毁页面时，不会触发该方法。*

**跨设备重启持久化（API 21+）**：

API 21 起，Activity 增加了 `onSaveInstanceState()` 的重载方法：

```java
public void onSaveInstanceState(@NonNull Bundle outState,
            @NonNull PersistableBundle outPersistentState) {
  onSaveInstanceState(outState);
}
```

在 `AndroidManifest.xml` 中为 Activity 配置 `android:persistableMode="persistAcrossReboots"`，并重写双参数版本的 `onSaveInstanceState()` 后，数据会被序列化写入磁盘。设备重启后首次打开该 Activity 时，持久化数据会传给双参数版本的 `onCreate()` 和 `onRestoreInstanceState()`。

**视图树自动保存机制**：

`Activity.onSaveInstanceState()` 默认委托 `Window`（`PhoneWindow`）的 `saveHierarchyState()`，再通过 `mContentParent` 递归调用子 View 的 `dispatchSaveInstanceState()`。子 View 自动保存状态需要满足两个条件：

1. 配置唯一的 `android:id`，作为 `SparseArray` 存储状态的 Key。
2. 开启 `android:saveEnabled="true"`；`EditText` 等系统控件默认开启。

**使用约束**：避免触发 `TransactionTooLargeException`。

`onSaveInstanceState()` 保存的 `Bundle` 需要通过 Binder 传给 `system_server` 中的 `ActivityRecord`。每个应用进程映射的 Binder 内核缓冲区约为 1 MB，且由该进程的并发 Binder 事务共享。

Android 7.0 起，单次或并发 Binder 传输耗尽缓冲区时，底层 `android_util_Binder.cpp` 会抛出 `TransactionTooLargeException`，导致应用崩溃。

**最佳实践**：

1. 配置变化：首选 `ViewModel`，在进程内保留数据。
2. 进程被杀后的轻量状态恢复：使用 `SavedStateHandle`，避免向 `Bundle` 写入大对象、长 JSON 或 `Bitmap`。
3. 进程被杀后的大数据恢复：使用 Room、MMKV 或磁盘缓存持久化；`Bundle` 只保存唯一 ID，恢复时再从本地查询数据。
4. 监测状态体积：注册 `Application.ActivityLifecycleCallbacks`，在 `onActivitySaveInstanceState()` 后通过 `Parcel.obtain()` 计算序列化体积，并在超过阈值时报警。

### 状态恢复

Activity 可以通过 `onCreate()` 或 `onRestoreInstanceState()` 恢复状态。

**`onCreate(@Nullable Bundle savedInstanceState)`**  

无论首次启动还是销毁重建，系统都会调用 `onCreate()`。使用 `Bundle` 恢复状态前，必须进行判空处理：`if (savedInstanceState != null)`。

**`onRestoreInstanceState(@NonNull Bundle savedInstanceState)`**  

这个方法在`onStart()` 之后、`onResume()` 之前调用。完整重建时序为 `onCreate() -> onStart() -> onRestoreInstanceState() -> onResume()`。

参数无需判空，只有系统确实保存过 Activity 状态时，才会回调此方法，因此传入的 `Bundle` 一定非空。

`super.onRestoreInstanceState()` 会委托 `PhoneWindow.restoreHierarchyState()`，自动恢复配置了 `android:id` 且开启 `saveEnabled` 的子 View 状态，例如 `EditText` 文本和 `ScrollView` 滚动位置。依赖 View 状态的业务恢复逻辑适合放在 `onRestoreInstanceState()` 中。

## 任务栈与启动模式

### 启动模式（LaunchMode）

设置 Activity 的启动模式有两种方式：

1. 在 `AndroidManifest.xml` 中配置 `android:launchMode`
2. 在 `Intent` 中添加 `FLAG` 标记

动态 `Intent Flag` 的优先级高于静态清单配置。

#### 使用清单文件（`android:launchMode`

- **`standard`（标准模式）**  
   默认模式。每次启动均创建新的 Activity 实例，并压入发起启动的 Activity 所在任务栈的栈顶。使用 `ApplicationContext` 等非 Activity 的 `Context` 启动时，因为没有任务栈，必须添加 `FLAG_ACTIVITY_NEW_TASK`，否则会报错。  
   默认的大部分场景都是这种模式。

- **`singleTop`（栈顶复用模式）**  
   目标 Activity 已位于任务栈栈顶时，直接复用该实例并回调 `onNewIntent()`，生命周期依次执行 `onPause() -> onNewIntent() -> onResume()`。若目标不在栈顶，则与 `standard` 一样创建新实例。  
   常见的功能性页面一般用这种模式，比如登录页、通知页，防止快速点击时打开两个。

- **`singleTask`（栈内复用模式）**  
   系统先根据目标 Activity 的 `taskAffinity`（默认等于应用包名）查找对应任务栈：
      - 不存在匹配的任务栈：创建新任务栈，并将目标 Activity 实例压入栈底。
      - 已存在匹配的任务栈：检查栈内是否已有目标 Activity。
        1. 若没有，则在该栈栈顶创建新实例。
        2. 若已有，则销毁它上方的所有 Activity（自带 `CLEAR_TOP` 效果），复用该实例并回调 `onNewIntent()`。
   一般用作首页。

- **`singleInstance`（单实例模式）**  
   系统专门为该 Activity 创建新的任务栈，且栈中只能容纳这一个 Activity 实例，不允许其他 Activity 进入。后续启动均直接复用该实例并回调 `onNewIntent()`。  
   一般用在系统级或跨应用共享页面，比如电话、闹钟等。

- **`singleInstancePerTask`（Android 12 / API 31 新增）**  
   该 Activity 只能作为任务栈根节点。实例不存在时，系统创建新任务栈并将其置于栈底。与 `singleInstance` 不同，它允许普通 Activity 继续压入同一个任务栈。配合 `FLAG_ACTIVITY_MULTIPLE_TASK` 时，可在多个任务栈中分别创建实例，但每个栈最多一个且必须位于栈底。  
   主要适用于大屏设备（如平板、折叠屏）的多窗口并行任务场景，比如独立的小程序页面，一个小程序一个任务栈。

#### 使用 Intent 标记（`Intent.addFlags`）

- **`FLAG_ACTIVITY_NEW_TASK`**  
   系统根据目标 Activity 的 `taskAffinity` 寻找或创建任务栈。  
   > 注意：它不完全等价于 `singleTask`。单独使用 `FLAG_ACTIVITY_NEW_TASK` 时，即使目标任务栈中已有该 Activity 实例，也不会复用或清空上方页面，而是直接在栈顶新建实例。`singleTask` 相当于组合使用 `FLAG_ACTIVITY_NEW_TASK`、`FLAG_ACTIVITY_CLEAR_TOP` 和 `FLAG_ACTIVITY_SINGLE_TOP`。

- **`FLAG_ACTIVITY_SINGLE_TOP`**  
   效果与清单文件中的 `singleTop` 一致：栈顶复用并回调 `onNewIntent()`。  

- **`FLAG_ACTIVITY_CLEAR_TOP`**  
   清单文件的 `launchMode` 没有与之完全对应的单一模式。目标 Activity 已在栈内时，系统会销毁它上方的所有 Activity；目标 Activity 自身是否复用取决于启动模式：
    - 目标为 `standard`：目标 Activity 也会被销毁并重新创建，执行 `onDestroy() -> onCreate()`，不会调用 `onNewIntent()`。
    - 目标为 `singleTop`，或同时添加 `FLAG_ACTIVITY_SINGLE_TOP`：复用目标实例并回调 `onNewIntent()`。

### 任务栈的调度属性与调试

**`android:taskAffinity`**

用于指定 Activity 期望归属的任务栈名称，默认值为应用包名。单独配置 `taskAffinity` 不会生效，必须配合 `singleTask`、`FLAG_ACTIVITY_NEW_TASK` 或 `allowTaskReparenting` 使用。

**`android:allowTaskReparenting`**

允许 Activity 在运行时从一个任务栈转移到另一个与其 `taskAffinity` 匹配的宿主任务栈中。

典型场景：应用 A 启动应用 B 中配置了 `allowTaskReparenting="true"` 的 Activity C，此时 C 位于 A 的任务栈中；用户返回桌面并启动应用 B 时，C 会自动转移到 B 的任务栈栈顶。

ADB 命令查看当前任务栈结构：

```bash
adb shell dumpsys activity activities
```

**代码中获取任务栈**：

代码中可调用 `ActivityManager.getRunningTasks(int maxNum)` 获取任务栈信息。

> 注意：该方法从 Android 5.0（API 21）起已废弃。出于隐私保护，普通第三方应用只能取得当前应用自身的任务栈，无法获取其他应用的任务栈信息。

## 页面导航

启动 Activity 的方式有两种：

1. 显式启动（Explicit Intent）：在 `Intent` 中直接指定目标 Activity 的 `ComponentName`，即目标应用的包名与 Activity 完整类名。它精确指向单一组件，通常用于应用内部的页面跳转。
2. 隐式启动（Implicit Intent）：不指定具体类名，而是在 `Intent` 中声明目标动作（`action`）、类别（`category`）和数据（`data`）。`PackageManagerService`（PMS）遍历已安装应用的清单配置，找到匹配组件后启动，通常用于跨应用交互或模块化路由。

### 隐式启动匹配规则（`IntentFilter`）

被隐式启动的 Activity 必须在 `AndroidManifest.xml` 中配置 `<intent-filter>`。一个 Activity 可以配置多个 `<intent-filter>`，完整匹配其中任意一组即可启动。

**`action`（操作行为）**

规则：`<intent-filter>` 中必须至少配置一个 `action`，例如系统内置的 `android.intent.action.VIEW`，对应代码常量 `Intent.ACTION_VIEW`。

匹配条件：如果发送方的 `Intent` 指定了 `action`，只要与过滤规则中的任意一个 `action` 字符串完全一致即可。若未指定 `action`，只要过滤规则中存在 `action`，也可通过这一项校验。

**`category`（类别）**

规则：发送方的 `Intent` 可以不添加 `category`；一旦添加多个 `category`，过滤规则必须包含全部类别才能匹配成功。

> `DEFAULT` 类别：调用 `startActivity(intent)` 进行隐式匹配时，目标 `<intent-filter>` 必须包含 `android.intent.category.DEFAULT`，否则系统不会将其视为匹配项。应用入口页使用的 `MAIN` 和 `LAUNCHER` 组合除外。

**`data`（数据与媒体类型）**

规则：与 `action` 类似，过滤规则中可以配置多个 `<data>`，发送方只需命中其中任意一组。`<data>` 由 `mimeType`（如 `image/jpeg`、`text/plain`）和 URI（格式为 `<scheme>://<host>:<port>/<path>`）两部分组成。

> 默认 URI 协议：如果 `<intent-filter>` 只声明 `android:mimeType` 而未指定 `scheme`，系统默认支持 `content` 和 `file`。此时，发送方携带 `http://` URI 会导致匹配失败。

### 隐式启动实战避坑

1. 防崩溃前置判空：
   隐式启动跨应用页面前，先通过 `intent.resolveActivity(getPackageManager()) != null` 或 `queryIntentActivities()` 校验目标是否存在，避免抛出 `ActivityNotFoundException`。
2. Android 11+（API 30）的软件包可见性限制：
    - Android 11 起，应用默认无法查询设备上的所有第三方应用，`resolveActivity()` 可能返回 `null`。
    - 在 `AndroidManifest.xml` 根节点下通过 `<queries>` 声明需要交互的 `<intent>` 规则或目标包名。
3. Android 12+（API 31）的组件导出要求：
    - Activity 配置 `<intent-filter>` 后，必须显式声明 `android:exported="true"` 或 `android:exported="false"`，否则应用无法安装。
    - 需要由外部应用启动的页面设为 `true`；不对外提供的页面设为 `false`。

## Activity 的启动流程

参考 [Activity 启动流程源码](../5-framework/22-activity.md)。

----
*参考*  

[1] Android Developers. [Introduction to activities](https://developer.android.google.cn/guide/components/activities/intro-activities). Accessed 2026-12-11.  
[2] singwhatiwanna. [Activity 与启动方式详解](https://blog.csdn.net/singwhatiwanna/article/details/9294285). CSDN.
