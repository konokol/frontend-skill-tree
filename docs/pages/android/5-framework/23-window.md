# 窗口机制

## 全局架构

在 Android 系统中，所有屏幕上看到的元素（Activity、Dialog、Toast、PopupWindow、状态栏等）本质上都是一个个 Window（窗口）。管理这些窗口跨越了 APP 和 system_server 两个进程：

| 核心角色 | 所在进程 | 核心职责 |
| :--- | :--- | :--- |
| Window (PhoneWindow) | App 进程 | 窗口的抽象基类，内部持有顶级视图 DecorView，负责管理界面布局与样式。 |
| WindowManagerImpl & WindowManagerGlobal | App 进程 | 客户端窗口管理入口。WindowManagerGlobal 是进程级单例，维护着当前进程所有的 DecorView、ViewRootImpl 和 LayoutParams。 |
| ViewRootImpl | App 进程 | 核心桥梁。负责连接 DecorView 与 WMS，驱动三大绘制流程，并接收系统派发的触摸事件。 |
| WindowManagerService (WMS) | system_server | 系统级窗口大管家。负责计算所有窗口的最终大小（Frame）、分配层级（Z-Order）以及协调 SurfaceFlinger 分配画布。 |

![Window 系统全局架构](../../../img/framework-wms.jpg)

## 窗口层级

WMS 之所以能把状态栏放在最上面、应用页面放在中间、壁纸放在最下面，靠的是 `WindowManager.LayoutParams.type` 决定的层级规则（数值越大，图层越靠上）：

在 `WindowManager.LayoutParams` 中定义了一系列的常量值来规定 Window 的层级，这些层级把 Window 分成三类：

- 应用窗口（Application windows ）
- 子窗口（Sub-window）
- 系统窗口（System windows）

### 应用窗口

应用窗口（Application windows ）是顶级的窗口，type 取值 1~99。

- 对应一个具体的 Activity（如 TYPE_BASE_APPLICATION = 1）。
- 必须依附于一个有效的 ActivityRecord（WindowToken）

常见的 Activity、Dialog、Android 12 的 SplashScreen 都是应用窗口。

### 子窗口

子窗口（Sub-window）的 type 取值 1000~1999。

- 不能独立存在，必须依附于某个父窗口（如 PopupWindow、ContextMenu、SurfaceView）。
- token 必须是父窗口的 IWindow Binder 对象。

PopupWindow、Dialog、SurfaceView、Spinner组件的下拉菜单都是子窗口。

### 系统窗口

系统窗口（System windows）是一种特殊的窗口，type 取值 2000~2999。一般是系统应用使用，普通应用在 AndroidManifest.xml 声明 SYSTEM_ALERT_WINDOW 权限，同时用户在设置中开启了允许 APP 弹悬浮窗之后，可以弹悬浮窗。

系统窗口不需要依附任何应用或 Activity，由系统或拥有特殊权限的应用创建（如状态栏 TYPE_STATUS_BAR、导航栏、系统级警告框 TYPE_APPLICATION_OVERLAY、输入法窗口）。

*注意*：普通 Dialog 的 type 默认是 TYPE_APPLICATION（属于应用窗口），因此必须传入 Activity 的 Context（拥有合法的 WindowToken）；如果传入 ApplicationContext，就会直接抛出经典的 `BadTokenException: Unable to add window -- token null is not valid`！

Toast、软键盘、无障碍的悬浮菜单都是系统窗口。

### 黑科技

早期 Android 版本存在许多绕过权限的“野路子”来弹各种弹窗，新版本中基本都被封锁了。

1. **废弃旧悬浮窗类型**  
   Android 8.0（API 26）之前，普通应用申请 SYSTEM_ALERT_WINDOW 后可以使用 TYPE_PHONE (2002)、TYPE_SYSTEM_ALERT (2003)、TYPE_SYSTEM_OVERLAY (2006) 等。从 Android 8.0 起，第三方应用使用这些类型会直接抛出 BadTokenException（permission denied for window type ...），必须统一迁移到 TYPE_APPLICATION_OVERLAY (2038)。
2. **封堵 TYPE_TOAST 伪造悬浮窗**  
   Android 7.1 之前，很多 App 利用 TYPE_TOAST 不需要权限的漏洞，用反射或直接通过 WindowManager.addView 添加 TYPE_TOAST 窗口来实现免权限全局悬浮窗。Android 7.1 起 WMS 增加了强制校验：必须携带由 NotificationManagerService 颁发的合法 WindowToken 且有超时自动移除机制，彻底堵死了该漏洞。
3. **系统级特权窗口绝对禁止**  
   像 TYPE_STATUS_BAR (2000)、TYPE_NAVIGATION_BAR (2019)、TYPE_NOTIFICATION_SHADE (2040)、TYPE_KEYGUARD_DIALOG (2009) 等，WMS 在 WindowManagerPolicy.checkAddPermission() 中直接校验调用方是否拥有 INTERNAL_SYSTEM_WINDOW 或 STATUS_BAR_SERVICE 签名级权限（仅系统 ROM 签名应用可用），普通第三方应用调用必崩。

## 核心安全与分组机制

在 WMS 内部，管理窗口依赖两个最核心的数据结构（在 Android 10+ 重构后已统一挂载在 WindowContainer 树形结构下）。

### WindowToken

WindowToken 有两个作用：

**安全校验**：如启动 Activity 时，system_server 中的 ActivityRecord（继承自 WindowToken）会先把令牌发给 App 进程；App 调用 addView 时再把令牌传回给 WMS，WMS 校验匹配后才允许添加窗口，防止恶意应用随便弹窗。

**分组管理**：同一个 Activity 及其弹出的所有 Dialog、PopupWindow 共享同一个 WindowToken。当 Activity 销毁或切后台时，WMS 只需操作这一个 WindowToken 节点，就能把整组窗口一起隐藏或移除。

### WIndowState

客户端每调用一次 WindowManager.addView()，WMS 就会在 system_server 中创建一个对应的 WindowState 对象，与客户端的 ViewRootImpl 形成一对一映射，记录该窗口的边界尺寸、可见性及 SurfaceControl。

## 窗口添加全流程

添加窗口整体分为 App 进程初始化 与 WMS 服务端挂载 两大阶段。以 Activity 启动为例，核心执行链路如下：

### App 进程端初始化

【1】`ActivityThread.performLaunchActivity()` —— 创建 PhoneWindow 与 WindowManagerImpl

在 `ActivityThread.performLaunchActivity` 中，App 进程通过 `Instrumentation` 反射创建 Activity 实例，并执行 `Activity.attach` 完成基础环境绑定。

**实例化 PhoneWindow**：`Activity.attach` 内部直接 `new PhoneWindow(this)`，作为窗口抽象的基类。

**实例化 WindowManagerImpl**：紧接着调用了 `Window.setWindowManager()`，内部通过 `WindowManagerImpl.createLocalWindowManager(this)` 在本地创建一个绑定了当前 PhoneWindow（作为 mParentWindow）的 WindowManagerImpl 实例。

```text
ActivityThread.handleLaunchActivity()
  └─> ActivityThread.performLaunchActivity()
        ├─> Instrumentation.newActivity()        // 通过 ClassLoader 反射实例化 Activity
        ├─> Activity.attach()                    // 绑定上下文与窗口管理器
        │     ├─> new PhoneWindow(this)          // 1. 实例化 PhoneWindow
        │     └─> Window.setWindowManager()
        │           └─> WindowManagerImpl.createLocalWindowManager() // 2. 本地创建绑定 mParentWindow 的 WindowManagerImpl
        └─> Instrumentation.callActivityOnCreate()
              └─> Activity.onCreate()
                    └─> PhoneWindow.setContentView()
                          └─> new DecorView()    // 3. 创建顶级视图 DecorView（此时仍不可见）
```

【2】`Activity.onCreate()` 中的 setContentView() —— 创建 DecorView

`Activity.setContentView()` 最终委托给 `PhoneWindow.setContentView()`。首次调用创建 DecorView 的实例。将业务 XML 布局解析，添加到 DecorView 内部的 android.R.id.content（FrameLayout）中。

此时 onCreate() 执行完了，`ViewRootImpl` 还没创建，视图树也未与 WMS 建立连接。这就是为什么在 onCreate() 中调用 view.getWidth() 拿到的永远是 0，且不能在 onCreate() 中直接 show() PopupWindow。

### 跨进程绑定与 WMS 服务端挂载

【3】`ActivityThread.handleResumeActivity()` —— 创建 WindowManagerGlobal 与 ViewRootImpl

`ActivityThread.handleResumeActivity()` 中先执行完 `Activity.onResume` 后，随后才真正触发窗口挂载。

**桥接全局单例**：通过 `WindowManagerImpl.addView` (实现 ViewManager 接口) 将 DecorateView 直接传给 `WindowManagerGlobal`，这是一个全局单例。

**实例化 ViewRootImpl**：`WindowManagerGlobal.addView()` 内部实例化 `ViewRootImpl`，并将 `DecorView`、`ViewRootImpl` 与 `LayoutParams` 分别存入内部的集合中进行统一管理，随后调用 `ViewRootImpl.setView()`。

【4】`ViewRootImpl.setView` 注册 VSYNC 回调与建立跨进程双向通道

`ViewRootImpl.setView` 是连接客户端渲染与服务端管理的枢纽，是一个很大的方法，其中有两个比较重要的事情：

**预约首帧绘制**：调用 `ViewRootImpl.requestLayout()` -> `scheduleTraversals()`，向 Choreographer 注册 VSYNC 回调，准备在收到下一次 VSYNC 信号后执行 performTraversals()（measure / layout / draw）完成首帧上屏。

**向 WMS 跨进程注册**：通过 `IWindowSession.addToDisplayAsUser()` 跨进程调用 system_server 中的 WMS.addWindow()，校验权限与 WindowToken 后创建服务端对应的 WindowState，并建立 WMS 反向回调 App（IWindow）的双向 Binder 通道。

```text
ActivityThread.handleResumeActivity()
  ├─> ActivityThread.performResumeActivity()
  │     └─> Activity.performResume() -> Instrumentation.callActivityOnResume() -> Activity.onResume()
  └─> WindowManagerImpl.addView(decorView, layoutParams)
        └─> WindowManagerGlobal.addView()
              ├─> new ViewRootImpl()             // 4. 实例化 ViewRootImpl
              └─> ViewRootImpl.setView()         // 5. 触发首帧绘制与跨进程注册
                    ├─> ViewRootImpl.requestLayout()
                    │     └─> scheduleTraversals() // 向 Choreographer 注册 VSYNC 回调，等待触发 performTraversals()
                    └─> IWindowSession.addToDisplayAsUser(mWindow, ...) // 跨进程调用 system_server
                          └─> WMS.addWindow(session, client(IWindow), attrs, ...)
                                ├─> checkAddPermission()   // 校验系统窗口权限（如 SYSTEM_ALERT_WINDOW）
                                ├─> findWindowToken()      // 校验 WindowToken 合法性（不合法直接抛出 BadTokenException）
                                ├─> new WindowState()      // 创建服务端对应的 WindowState 实体
                                ├─> token.addWindow(win)   // 将 WindowState 挂载到 WindowToken（WindowContainer 树）下
                                ├─> win.openInputChannel() //（向 InputManagerService 注册触摸接收管道）
                                └─> win.attach()           // 绑定 Session，建立 WMS 反向回调 App (IWindow) 的通道
```

WMS 中，完成 权限校验、Token 归属查找、服务端状态建模、挂载窗口树与注册输入通道 五件大事。

## 常见问题解答

**1、为什么在 onCreate() 和 onResume() 中直接调用 view.getWidth() 拿到的都是 0？**

和 ViewRootImpl 的创建时机与 VSYNC 异步触发机制有关。

视图宽高测量是由 ViewRootImpl 驱动的，ViewRootImpl 的实例化是在 `ActivityThread.handleResumeActivity` 触发完 onResume，通过`WindowManagerImpl.addView` 创建的，比 onCreate 和 onResume 的时机都晚。

onCreate 中，`setContentView` 只是实例化了 DecorderView，ViewRootImpl 对象还没有初始化。真正开始测量是在 ViewRootImpl 创建之后，`ViewRootImpl.setView` 触发的，内部的 `requestLayout()` 也只是向 Choreographer 注册了下一次 VSYNC 信号，真正的 measure/layout/draw 是异步的流程。

**2、为什么不能在 Activity.onCreate() 中直接显示 PopupWindow？**

子窗口（SubWindow）的 WindowToken 校验机制决定的。

PopupWindow 属于子窗口，它向 WMS 注册时，必须拿父窗口（即 Activity 的 DecorView）的 `IWindow` Binder 对象作为 token。

onCreate 执行时，只创建了 DecorView 对象，WMS 中还没有父窗口的 WindowState，会导致查找不到父 Window，WMS 会抛出 `BadTokenException`。

必须在父窗口完成 attachToWindow 之后（例如在 onWindowFocusChanged(true) 或 decorView.post {} 中）才能安全调用 showAtLocation()。

**3、Activity、PhoneWindow、DecorView、ViewRootImpl、WindowManager 之间是什么关系？**

- Activity 负责生命周期调度与业务控制；
- PhoneWindow（Window 的唯一实现类）负责窗口外观样式、标题栏、事件回调分发，持有顶级视图 DecorView；
- DecorView（继承自 FrameLayout）是整个界面的根 View，包含系统装饰区（状态栏/导航栏占位）和内容区（android.R.id.content）；
- WindowManager（具体为 WindowManagerImpl -> 单例 WindowManagerGlobal）是暴露给外部的窗口管理入口；
- ViewRootImpl 是真正的核心中枢，它不是 View，而是实现 ViewParent 接口，负责驱动三大绘制流程并与 WMS 进行跨进程通信。

一个 App 进程只有一个 WindowManagerGlobal 单例；每个正在显示的窗口（Activity、Dialog、PopupWindow）都有自己独立的 ViewRootImpl 和服务端 WindowState。

**4、为什么每个 Activity 单独创建一个 WindowManagerImpl，而不是直接共用一个全局实例？**

mParentWindow 与 WindowToken 的自动透传机制。

WindowManagerImpl 内部维护了一个 mParentWindow 字段。通过 createLocalWindowManager(this) 创建局部实例时，会把当前 Activity 的 PhoneWindow 绑定进去。

当开发者在这个 Activity 内部弹出 Dialog 或 PopupWindow 时，WindowManagerImpl.addView() 会自动从 mParentWindow 中取出该 Activity 对应的 mAppToken（ActivityRecord） 赋值给新窗口的 LayoutParams.token，从而免去了开发者手动传递 WindowToken 的繁琐操作。

**5、Dialog 为什么必须传入 Activity 的 Context，传 ApplicationContext 为什么会崩溃？而 Toast 为什么可以？**

WindowToken 的来源差异。

Dialog 属于应用窗口，WMS 规定应用窗口必须依附于一个有效的任务栈页面，因此需要携带 AMS 分配给 Activity 的 ActivityRecord 作为 WindowToken。ApplicationContext 里的 mToken 是 null。

Toast 属于系统窗口，调用 Toast.show() 时会通过 Binder 请求系统的 NotificationManagerService（NMS），NMS 会专门为该 Toast 生成一个临时的 WindowToken 传给 WMS，并在超时后回收。因此它不依赖 Activity 的 Token，任意 Context 均可使用。

**6、Toast、Dialog、PopupWindow 和 Snackbar 在底层窗口实现上有什么区别？**

Toast 是系统窗口，Dialog 是应用窗口，PopupWindow 是子窗口，Snackbar 是普通的View。

**7、App 进程和 WMS（system_server 进程）之间是如何实现双向跨进程通信的？**

通过 IWindowSession 与 IWindow 双 Binder 通道设计。

App -> WMS（正向主动请求）：WindowManagerGlobal.getWindowSession() 获取一个全局唯一的 IWindowSession 代理对象（服务端为 WMS 中的 Session），用于向 WMS 发起添加窗口（addToDisplay）、重新布局（relayout）、通知绘制完成（finishDrawing）等请求。

WMS -> App（反向被动通知）：每个 ViewRootImpl 内部都有一个静态内部类 W（继承自 IWindow.Stub），在 addToDisplay 时作为参数传给 WMS 并保存在对应的 WindowState 中。当屏幕旋转、窗口尺寸变化、焦点切换或输入法弹出时，WMS 就通过这个 IWindow 接口反向回调通知具体的 ViewRootImpl。

**8、为什么 SurfaceView 可以在子线程中直接更新画面，且它的层级为什么在普通 View 之下？**

子窗口（TYPE_APPLICATION_MEDIA）的独立 Surface 与图层挖空机制。

1. 独立画布支持子线程绘制：普通 View 共享宿主窗口的 Surface，受限于 ViewRootImpl 的主线程检查（checkThread()）；而 SurfaceView 在底层向 WMS 注册了一个独立的子窗口（TYPE_APPLICATION_MEDIA = 1001），拥有独立的 Surface 和独立的缓冲区队列，因此可以直接在子线程锁定画布（lockCanvas）进行高频渲染（如视频播放、游戏画面）。

2. 挖空机制：虽然 SurfaceView 是子窗口，但 WMS 在计算 Z-Order 时会刻意将其置于父窗口（Activity）之下，同时在父窗口对应的位置打一个透明的“洞”（SurfaceView 自身的 draw() 方法在宿主画布上执行清屏打洞），从而既能透出底下的视频画面，又能让父窗口的播放按钮、弹幕等普通 UI 控件盖在视频上方。

---
*参考*  

frameworks/base/core/java/android/view/WindowManagerGlobal.java  
frameworks/base/core/java/android/view/ViewRootImpl.java  
frameworks/base/services/core/java/com/android/server/wm/WindowManagerService.java  
frameworks/base/services/core/java/com/android/server/wm/WindowState.java
frameworks/base/services/core/java/com/android/server/wm/WindowToken.java
