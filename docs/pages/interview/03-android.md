# Android知识点速记

## 四大组件与核心机制(P0)

### Activity {#android-activity}

1. Activity 的生命周期？异常情况下的生命周期？[💡][act-lifecycle]
2. Activity A 跳转 B 的生命周期流程？[💡][act-a-to-b]
3. Activity 5种启动模式及应用场景？[💡][act-launch-mode]
4. IntentFlag 常见有哪些？[💡][act-intent-flag]
5. Activity 启动流程（从点击桌面图标到 onCreate）？[💡][act-start-process]
6. `onNewIntent` 调用时机？[💡][act-on-new-intent]
7. `onSaveInstanceState` 和 `onRestoreInstanceState` 调用时机？[💡][act-save-restore]
8. 横竖屏切换生命周期及如何避免重建？[💡][act-orientation]
9. `finish()` 和 `onDestroy()` 区别？[💡][act-finish-destroy]
10. Activity 之间传递大数据方案？[💡][act-large-data]

### Fragment {#android-fragment}

 1. Fragment 生命周期（与 Activity 对比）？[💡][frag-lifecycle]
 2. `add` 和 `replace` 区别？[💡][frag-add-replace]
 3. Fragment 之间通信方式？[💡][frag-comm]
 4. Fragment 懒加载实现（ViewPager2）？[💡][frag-lazy]
 5. `commit`、`commitAllowingStateLoss`、`commitNow` 区别？[💡][frag-commit]
 6. Fragment 重叠问题原因及解决？[💡][frag-overlap]

### Service {#android-service}

 1. Service 两种启动方式及生命周期对比？[💡][srv-start-bind]
 2. 前台服务（Foreground Service）如何实现？Android 14 限制？[💡][srv-foreground]
 3. IntentService 原理及替代方案？[💡][srv-intentservice]
 4. Service 保活常见方式及高版本限制？[💡][srv-keep-alive]

### BroadcastReceiver & ContentProvider {#android-broadcast-receiver-content-provider}

 1. 广播注册方式及区别？[💡][br-register]
 2. 有序广播和无序广播区别？[💡][br-ordered]
 3. 本地广播原理？[💡][br-local]
 4. ContentProvider 原理及跨进程数据共享？[💡][cp-principle]
 5. ContentProvider 为什么比 Activity 先初始化？[💡][cp-init-order]

[act-lifecycle]: #android-activity "正常：onCreate -> onStart -> onResume -> onPause -> onStop -> onDestroy(切换可见onRestart)。异常销毁(配置变更/内存不足)：onPause后触发onSaveInstanceState保存状态，重建时onStart后触发onRestoreInstanceState"
[act-a-to-b]: #android-activity "A.onPause -> B.onCreate -> B.onStart -> B.onResume -> A.onStop(若B为透明主题则A不触发onStop)"
[act-launch-mode]: #android-activity "standard(默认每次新建)、singleTop(栈顶复用，如通知详情)、singleTask(栈内复用清栈顶，如主页)、singleInstance(独享任务栈，如来电/闹钟)，singleInstancePerTask（每个任务栈内一个, Android 12+。适用于分屏或者多窗口并行）"
[act-intent-flag]: #android-activity "FLAG_ACTIVITY_NEW_TASK(非Activity上下文启动必加)、CLEAR_TOP(同singleTask清其上实例)、SINGLE_TOP(同singleTop)、NO_HISTORY(离开即销毁)"
[act-start-process]: #android-activity "Launcher点击图标 -> Binder通知ATMS -> Zygote fork新App进程 -> 执行ActivityThread.main开启Looper -> Binder回调handleLaunchActivity反射创建Activity并执行onCreate"
[act-on-new-intent]: #android-activity "Activity已存在且以singleTop(在栈顶)、singleTask或singleInstance模式被再次启动复用时，在onRestart/onResume之前回调，需setIntent(intent)更新数据"
[act-save-restore]: #android-activity "onSaveInstanceState在系统可能意外销毁Activity时(onPause后/onStop前，Android 9改成onStop之后)调用；onRestoreInstanceState仅在确实发生重建后(onStart后/onResume前)回调，且Bundle必非空"
[act-orientation]: #android-activity '默认先销毁重建(onPause->onStop->onDestroy->onCreate->onStart->onResume)。避免重建：Manifest配置android:configChanges="orientation|screenSize|screenLayout"，仅回调onConfigurationChanged'
[act-finish-destroy]: #android-activity "finish()是主动发起关闭Activity的请求，异步触发后续onPause->onStop->onDestroy；onDestroy()是销毁流程的最后一个生命周期回调，finish后可能延迟执行"
[act-large-data]: #android-activity "Binder缓冲区仅1MB(异步512KB)，超限抛TransactionTooLargeException。方案：ViewModel共享、持久化(Room/MMKV/文件)传URI、内存单例缓存传Key"
[frag-lifecycle]: #android-fragment "onAttach -> onCreate -> onCreateView -> onViewCreated -> onStart -> onResume -> onPause -> onStop -> onDestroyView -> onDestroy -> onDetach。比Activity多视图创建与销毁阶段"
[frag-add-replace]: #android-fragment "add将Fragment叠加添加到容器，原Fragment不销毁(多实例重影风险)；replace先移除容器中所有旧Fragment再添加新实例，触发旧实例onDestroyView"
[frag-comm]: #android-fragment "1.共享Activity级ViewModel(推荐)；2.FragmentResultListener(androidx fm.setFragmentResult传递Bundle)；3.接口回调；4.Navigation SafeArgs传参"
[frag-lazy]: #android-fragment "ViewPager2默认使用BEHAVIOR_RESUME_ONLY_CURRENT_FRAGMENT，仅当前可见Fragment会走到onResume，直接在onResume中配合isFirstLoad标志位加载数据即可"
[frag-commit]: #android-fragment "commit异步加入主线程队列，状态保存后调用抛IllegalStateException；commitAllowingStateLoss允许丢失状态不崩溃；commitNow同步立即执行且不支持addToBackStack"
[frag-overlap]: #android-fragment "内存重启(如旋转屏幕)时Activity自动恢复FragmentManager中的Fragment，若onCreate未判断savedInstanceState==null又重复add就会重叠。通过tag查找复用或判空避免"
[srv-start-bind]: #android-service "startService：onCreate->onStartCommand->stopSelf/stopService触发onDestroy(长期后台运行)；bindService：onCreate->onBind->unbindService触发onUnbind->onDestroy(与调用方同生共死)"
[srv-foreground]: #android-service "调用startForeground(id, notification)并声明FOREGROUND_SERVICE权限。Android 14强制要求声明具体前台服务类型(foregroundServiceType，如location/mediaPlayback)及对应运行时权限"
[srv-intentservice]: #android-service "内部封装HandlerThread+Handler，按队列顺序在子线程处理Intent任务并自动stopSelf。Android 8.0已废弃，官方推荐用WorkManager或Kotlin协程替代"
[srv-keep-alive]: #android-service "前台服务通知、WorkManager周期任务、FCM/厂商系统推送通道。Android 8.0+严格限制后台启动Service，Android 12+禁止后台启动前台服务(除豁免场景)"
[br-register]: #android-broadcast-receiver-content-provider "静态注册(Manifest声明，常驻进程，Android 8.0+禁用大部分隐式广播)；动态注册(registerReceiver，跟随组件生命周期，需手动unregisterReceiver防泄漏)"
[br-ordered]: #android-broadcast-receiver-content-provider "sendBroadcast无序广播，异步并发接收，不可截断；sendOrderedBroadcast有序广播，按priority优先级依次同步传递，高优先级可用abortBroadcast()截断或修改结果"
[br-local]: #android-broadcast-receiver-content-provider "LocalBroadcastManager内部基于主线程Handler实现进程内消息分发，不走Binder效率高且无跨进程安全隐患。现已废弃，推荐用LiveData/SharedFlow替代"
[cp-principle]: #android-broadcast-receiver-content-provider "底层基于Binder机制实现跨进程数据共享，通过Uri定位数据表，提供统一CRUD接口，支持ContentObserver监听数据变化通知"
[cp-init-order]: #android-broadcast-receiver-content-provider "在ActivityThread.handleBindApplication中，先创建Application实例，紧接着执行installContentProviders初始化所有ContentProvider，最后才调用Application.onCreate()(Jetpack App Startup即利用此特性)"

## Handler 消息机制(P0) {#android-handler-message-loop}

1. Handler 机制核心组件及工作流程？[💡][handler-flow]
2. 一个线程有几个 Looper？几个 Handler？[💡][handler-count]
3. Looper 死循环为什么不会导致 ANR？[💡][handler-no-anr]
4. MessageQueue 数据结构及排序原理？[💡][handler-mq]
5. Handler 同步屏障（SyncBarrier）机制？[💡][handler-sync-barrier]
6. `IdleHandler` 作用及使用场景？[💡][handler-idle]
7. 子线程如何使用 Handler？[💡][handler-subthread]
8. Handler 内存泄漏原因及解决方案？[💡][handler-leak]
9. `postDelayed` 延迟消息原理及精度问题？[💡][handler-post-delayed]
10. ThreadLocal 在 Looper 中的作用？[💡][handler-threadlocal]

[handler-flow]: #android-handler-message-loop "Handler通过sendMessage/post将Message按执行时间插入MessageQueue；Looper.loop()死循环调用queue.next()阻塞获取到期消息，再回调msg.target.dispatchMessage()在Looper所在线程处理"
[handler-count]: #android-handler-message-loop "一个线程最多1个Looper(由ThreadLocal保证)和1个MessageQueue(Looper构造时创建)；可以有任意多个Handler共享同一个Looper和MessageQueue"
[handler-no-anr]: #android-handler-message-loop "ANR是事件超时未处理导致；Looper.loop()无消息时调用nativePollOnce()通过Linux epoll机制释放CPU进入休眠等待，新消息写入时nativeWake()唤醒，且所有UI事件本身就是通过Looper消息驱动的"
[handler-mq]: #android-handler-message-loop "基于单链表(Message.next指针)实现的按触发时间戳(when = SystemClock.uptimeMillis() + delay)升序排列的优先级队列，便于快速插入与移除头部消息"
[handler-sync-barrier]: #android-handler-message-loop "target==null的特殊Message，插入队列后会阻挡其后所有普通同步消息，优先放行异步消息(FLAG_ASYNCHRONOUS)，Choreographer利用它确保每16.6ms的VSync绘制消息优先执行"
[handler-idle]: #android-handler-message-loop "当MessageQueue空闲(无消息或队头消息未到执行时间)时回调queueIdle()，返回true保留下次继续触发，false执行一次移除。适合延迟初始化、View绘制后统计及内存回收"
[handler-subthread]: #android-handler-message-loop "子线程先调用Looper.prepare()初始化Looper，创建Handler并绑定该Looper，最后调用Looper.loop()开启循环(退出需手动调Looper.quitSafely())；或直接使用HandlerThread"
[handler-leak]: #android-handler-message-loop "延迟Message持有Handler引用(target)，非静态内部类Handler隐式持有外部Activity强引用，若Activity销毁时延迟消息未处理完即导致泄漏。解决：静态内部类+WeakReference，并在onDestroy调用removeCallbacksAndMessages(null)"
[handler-post-delayed]: #android-handler-message-loop "基于SystemClock.uptimeMillis()(不含深度休眠时间)计算when时间并插入链表，nativePollOnce设置超时等待。精度受限于主线程前一消息耗时阻塞，无法保证绝对准时"
[handler-threadlocal]: #android-handler-message-loop "sThreadLocal以当前Thread为键隔离存储各自的Looper对象，确保Looper.myLooper()在任意线程都能准确获取本线程唯一的Looper实例"

## View 绘制与事件分发(P0)

### View 绘制 {#android-view-rendering}

1. View 绘制三大流程（measure、layout、draw）？[💡][view-draw-flow]
2. `MeasureSpec` 组成及作用？[💡][view-measurespec]
3. 自定义 View 重写 `onMeasure` 注意什么（wrap_content）？[💡][view-onmeasure-wrap]
4. `invalidate()`、`postInvalidate()`、`requestLayout()` 区别？[💡][view-invalidate]
5. 如何在 `onCreate` 中获取 View 宽高？[💡][view-get-wh]
6. SurfaceView、TextureView、View 区别？[💡][view-surface-texture]
7. 硬件加速原理及优缺点？[💡][view-hw-accel]
8. RecyclerView 四级缓存机制？[💡][rv-cache]
9. RecyclerView 和 ListView 区别？[💡][rv-vs-listview]
10. RecyclerView 性能优化方案？[💡][rv-opt]

### 事件分发 {#android-touch-event-dispatch}

 1. 事件分发三大方法及关系（伪代码逻辑）？[💡][touch-methods]
 2. 点击事件从 Activity 到 View 的完整传递流程？[💡][touch-flow]
 3. `onTouch`、`onTouchEvent`、`onClick` 执行顺序？[💡][touch-order]
 4. `requestDisallowInterceptTouchEvent` 原理？[💡][touch-disallow]
 5. 滑动冲突解决方式（外部拦截法 vs 内部拦截法）？[💡][touch-conflict]

[view-draw-flow]: #android-view-rendering "ViewRootImpl.performTraversals触发：1.measure递归测量自身及子View宽高；2.layout确定View在父容器中的四个顶点位置；3.draw依次绘制背景、自身内容、子View(dispatchDraw)及装饰(滚动条)"
[view-measurespec]: #android-view-rendering "32位int值，高2位为SpecMode(EXACTLY精确值、AT_MOST最大不超过、UNSPECIFIED无限制)，低30位为SpecSize。由父容器MeasureSpec与子View的LayoutParams共同决定"
[view-onmeasure-wrap]: #android-view-rendering "View默认getDefaultSize对AT_MOST和EXACTLY均直接返回SpecSize，导致自定义View使用wrap_content效果等同match_parent。必须在onMeasure中判断AT_MOST并设置默认宽高"
[view-invalidate]: #android-view-rendering "invalidate主线程触发重绘(仅走draw流程)；postInvalidate子线程通过Handler切主线程触发重绘；requestLayout标记重新测量与布局(走measure和layout，不一定触发draw)"
[view-get-wh]: #android-view-rendering "onCreate时View尚未测量，宽高为0。方案：1.view.post { view.width }(插入队列尾在performTraversals后执行)；2.ViewTreeObserver.addOnGlobalLayoutListener；3.手动调view.measure"
[view-surface-texture]: #android-view-rendering "View在主线程共享Surface绘制；SurfaceView拥有独立Surface支持子线程绘制，双缓冲不阻塞UI但无法做平移缩放动画(挖洞)；TextureView将内容渲染为OpenGL纹理，支持动画与变形但内存开销较高"
[view-hw-accel]: #android-view-rendering "将绘制指令转化为GPU硬件指令(DisplayList)，直接由GPU光栅化合成图层，绘制极快且局部属性动画无需重绘；缺点是部分Canvas API不兼容且占用更多显存"
[rv-cache]: #android-view-rendering "1.mAttachedScrap/mChangedScrap(屏幕内可见/变更复用，免绑定)；2.mCachedViews(默认容量2，刚滑出屏幕按position精确复用，免绑定)；3.ViewCacheExtension(自定义缓存)；4.RecycledViewPool(默认每种type存5个，需重新onBindViewHolder)"
[rv-vs-listview]: #android-view-rendering "RecyclerView内置四级缓存(多级复用更高效)、强制ViewHolder规范、LayoutManager解耦布局方向、支持局部刷新(DiffUtil/notifyItemChanged)与默认ItemAnimator动画"
[rv-opt]: #android-view-rendering "1.使用DiffUtil代替notifyDataSetChanged；2.固定宽高设setHasFixedSize(true)避免重复测量；3.多页面共享RecycledViewPool；4.onBindViewHolder避免耗时与频繁创建对象；5.合理设置ItemViewCacheSize与预取"
[touch-methods]: #android-touch-event-dispatch "dispatchTouchEvent分发，onInterceptTouchEvent拦截(仅ViewGroup有)，onTouchEvent消费。逻辑：dispatch中若不拦截则传给子View的dispatch；若拦截或子View未消费，则调用自身onTouchEvent"
[touch-flow]: #android-touch-event-dispatch "Activity.dispatchTouchEvent -> PhoneWindow -> DecorView -> ViewGroup.dispatchTouchEvent -> onInterceptTouchEvent -> 子View.dispatchTouchEvent -> onTouchEvent(无人消费则逐级向上回传至Activity.onTouchEvent)"
[touch-order]: #android-touch-event-dispatch "优先触发OnTouchListener.onTouch() -> 若返回false未消费，再执行View.onTouchEvent() -> 在ACTION_UP且可点击时触发OnClickListener.onClick()"
[touch-disallow]: #android-touch-event-dispatch "子View调用parent.requestDisallowInterceptTouchEvent(true)设置父容器FLAG_DISALLOW_INTERCEPT标记，使父容器跳过onInterceptTouchEvent(但ACTION_DOWN时会重置该标记)"
[touch-conflict]: #android-touch-event-dispatch "外部拦截法(推荐)：重写父容器onInterceptTouchEvent，DOWN不拦截，MOVE按业务条件决定是否拦截，UP不拦截。内部拦截法：子View控制requestDisallowInterceptTouchEvent，父容器DOWN放行其余拦截"

## 跨进程通信 Binder(P0) {#android-binder-ipc}

1. Android 为什么选择 Binder 作为核心 IPC？[💡][binder-why]
2. Binder 一次拷贝原理（mmap）？[💡][binder-mmap]
3. Binder 架构四大角色（Client、Server、ServiceManager、Binder驱动）？[💡][binder-arch]
4. AIDL 原理及 `oneway` 关键字作用？[💡][binder-aidl]
5. Binder 线程池机制及最大线程数？[💡][binder-threadpool]
6. `linkToDeath` 死亡代理作用？[💡][binder-death]
7. 常见 IPC 方式对比（Bundle、AIDL、Messenger、ContentProvider、Socket）？[💡][binder-ipc-compare]

[binder-why]: #android-binder-ipc "1.性能：基于mmap仅需1次数据拷贝(Socket/管道需2次)；2.安全：内核驱动层为每个进程分配唯一UID/PID进行身份鉴权，防止伪造；3.易用：面向对象C/S调用架构"
[binder-mmap]: #android-binder-ipc "Binder驱动通过mmap将内核缓冲区与接收方(Server)用户空间虚拟内存映射到同一块物理内存页；发送方仅需copy_from_user拷贝1次数据到内核缓冲区，接收方即可直接读取"
[binder-arch]: #android-binder-ipc "Binder驱动(内核态核心路由与内存管理)、ServiceManager(DNS角色管理服务注册与查询)、Server(注册服务并响应请求)、Client(向SM查询代理Proxy发起远程调用)"
[binder-aidl]: #android-binder-ipc "编译期自动生成Stub(服务端本地Binder骨架，解析onTransact)和Proxy(客户端代理，打包Parcel调用transact)。oneway修饰接口或方法表示异步非阻塞调用(立即返回不等待结果，且不允许有返回值/out参数)"
[binder-threadpool]: #android-binder-ipc "App进程启动时由ProcessState::startThreadPool创建默认主Binder线程，后续按需动态派生线程处理并发IPC请求，单个进程默认最大Binder线程数为16个(15个派生+1个主线程)"
[binder-death]: #android-binder-ipc "Client通过binder.linkToDeath(DeathRecipient, 0)注册死亡监听，当远端Server进程异常崩溃时回调binderDied()，用于清理无效代理引用并触发自动重连"
[binder-ipc-compare]: #android-binder-ipc "Bundle(四大组件简单数据)、Messenger(串行低并发IPC，底层AIDL)、AIDL(高并发多线程远程方法调用)、ContentProvider(跨进程数据库/文件共享)、Socket(网络/跨设备通信)"

## 性能优化(P0)

### 内存优化 {#android-memory-optimization}

1. 常见内存泄漏场景及排查工具（LeakCanary / Profiler）？[💡][opt-mem-leak]
2. 内存抖动原因及影响？[💡][opt-mem-churn]
3. Bitmap 内存计算及压缩优化方案？[💡][opt-bitmap]
4. `inSampleSize`、`inJustDecodeBounds`、`inBitmap` 作用？[💡][opt-bitmap-params]
5. LruCache 底层原理？[💡][opt-lrucache]

### 卡顿与启动优化 {#android-jank-startup-optimization}

1. 屏幕刷新机制（VSync、Choreographer、三重缓冲）？[💡][opt-vsync]
2. 卡顿监控原理（Looper Printer / FrameMetrics）？[💡][opt-jank-monitor]
3. ANR 产生原因、超时时间及排查方法（traces.txt）？[💡][opt-anr]
4. 冷启动、温启动、热启动区别？[💡][opt-startup-types]
5. App 冷启动全流程及优化方案（Baseline Profiles / 异步初始化）？[💡][opt-cold-start]

### 布局、网络、包体积与电量 {#android-layout-network-size-battery-optimization}

 1. 布局优化方法（ConstraintLayout、Merge、ViewStub、AsyncLayoutInflater）？[💡][opt-layout]
 2. 网络优化方案（HTTP/2、连接复用、数据压缩、弱网重试）？[💡][opt-network]
 3. APK 瘦身方案（R8、资源混淆、WebP、动态下发）？[💡][opt-apk-size]
 4. 电量优化（JobScheduler / WorkManager、定位与唤醒锁）？[💡][opt-battery]

[opt-mem-leak]: #android-memory-optimization "静态变量持Context、非静态内部类/Handler、单例持Activity、未注销监听/广播、未关流/Cursor、协程/RxJava未取消。用LeakCanary自动检测引用链(GC Roots路径)及Android Studio Profiler分析hprof"
[opt-mem-churn]: #android-memory-optimization "短时间内频繁创建并销毁大量临时对象(如onDraw/循环内new对象)，触发频繁Young GC导致STW主线程停顿掉帧，甚至引发内存碎片化OOM"
[opt-bitmap]: #android-memory-optimization "占用内存 = 宽 * 高 * 单像素字节(ARGB_8888为4字节，RGB_565为2字节)，从res加载还需乘(目标屏幕dpi/资源目录dpi)^2。优化：采样率缩放、改用RGB_565、对象池复用、及时回收"
[opt-bitmap-params]: #android-memory-optimization "inJustDecodeBounds=true仅解析图片宽高不分配像素内存；inSampleSize设置2的幂次采样率缩小尺寸；inBitmap复用已分配的旧Bitmap内存空间避免重复GC"
[opt-lrucache]: #android-memory-optimization "内部封装LinkedHashMap(accessOrder=true按访问顺序排序)，get时将元素移至队尾，put超出maxSize时通过trimToSize循环移除队头最久未使用元素(entrySet().iterator().next())"
[opt-vsync]: #android-jank-startup-optimization "硬件每16.6ms(60Hz)发出VSync信号驱动Choreographer执行Input->Animation->Traversal绘制；双重缓冲(Back/Frame Buffer)防画面撕裂；三重缓冲在GPU渲染超时时提供备用缓冲区避免CPU空等丢帧"
[opt-jank-monitor]: #android-jank-startup-optimization "1.设置Looper.getMainLooper().setMessageLogging(Printer)，计算dispatchMessage前后耗时差值抓主线程堆栈(BlockCanary原理)；2.Android 7.0+使用Window.addOnFrameMetricsAvailableListener精确统计每帧各阶段耗时"
[opt-anr]: #android-jank-startup-optimization "主线程耗时阻塞导致。超时阈值：输入事件5s、前台广播10s(后台60s)、前台Service 20s(后台200s)、ContentProvider 10s。通过adb pull /data/anr/traces.txt分析main线程堆栈与锁等待状态"
[opt-startup-types]: #android-jank-startup-optimization "冷启动(进程不存在，需创建进程并初始化Application，最慢)；温启动(进程在但Activity已销毁，需重建Activity)；热启动(进程和Activity均在后台，直接拉回前台，最快)"
[opt-cold-start]: #android-jank-startup-optimization "流程：Click -> Zygote fork -> Application.onCreate -> Activity.onCreate/onResume -> 首帧渲染。优化：懒加载/异步任务编排(App Startup)、主题设windowBackground防白屏、减少首屏布局层级、配置Baseline Profiles提前AOT编译热点代码"
[opt-layout]: #android-layout-network-size-battery-optimization "用ConstraintLayout减少嵌套层级；<include>复用布局；<merge>消除冗余父容器；<ViewStub>惰性按需加载；AsyncLayoutInflater子线程异步解析XML"
[opt-network]: #android-layout-network-size-battery-optimization "启用HTTP/2多路复用与连接池复用、DNS预解析/HTTPDNS防劫持、Protobuf/Gzip压缩包体、弱网指数退避重试、图片渐进式加载与请求合并"
[opt-apk-size]: #android-layout-network-size-battery-optimization "开启R8代码混淆与资源缩减(shrinkResources)、图片转WebP/矢量图SVG、按ABI拆分so库(abiFilters)、移除无用语言资源(resConfigs)、非核心模块动态化下发"
[opt-battery]: #android-layout-network-size-battery-optimization "使用WorkManager批量合并后台任务在充电/WiFi时执行、减少高频GPS定位改用网络基站定位、WakeLock务必设置超时并及时release、深色模式降低OLED屏幕功耗"

## Jetpack 架构组件(P0) {#android-jetpack-architecture}

1. ViewModel 原理及如何在配置变更（屏幕旋转）时保持数据？[💡][jp-viewmodel]
2. LiveData 原理及粘性事件问题解决？[💡][jp-livedata]
3. Lifecycle 原理（LifecycleRegistry 与状态机）？[💡][jp-lifecycle]
4. Navigation 原理及优势？[💡][jp-navigation]
5. Room 原理（编译期 SQL 校验与数据库升级迁移）？[💡][jp-room]
6. WorkManager 原理及与 JobScheduler 区别？[💡][jp-workmanager]
7. DataStore 原理及与 SharedPreferences 区别？[💡][jp-datastore]
8. Paging 3 分页加载原理？[💡][jp-paging3]
9. Hilt / Dagger2 依赖注入原理？[💡][jp-hilt]
10. MVVM 与 MVI 架构区别及选型？[💡][jp-mvvm-mvi]

[jp-viewmodel]: #android-jetpack-architecture "Activity/Fragment实现ViewModelStoreOwner，屏幕旋转销毁时在onRetainNonConfigurationInstance中保存ViewModelStore实例，重建后从NonConfigurationInstances重新取回，仅真正finish时调onCleared"
[jp-livedata]: #android-jetpack-architecture "观察者模式+Lifecycle绑定，内部维护数据版本号mVersion和观察者mLastVersion，仅在STARTED/RESUMED活跃状态推送最新值。粘性解决：使用SingleLiveEvent、事件包装类Event<T>(标记hasBeenHandled)或改用Kotlin SharedFlow"
[jp-lifecycle]: #android-jetpack-architecture "被观察者(Activity/Fragment)通过ReportFragment(低版本)或原生回调分发事件给LifecycleRegistry，内部通过状态机驱动State迁移并同步通知所有LifecycleObserver"
[jp-navigation]: #android-jetpack-architecture "基于可视化导航图(NavGraph)和NavController统一管理Fragment/Destination栈切换、转场动画及DeepLink深层链接，配合SafeArgs插件实现类型安全传参"
[jp-room]: #android-jetpack-architecture "SQLite对象映射库，通过KSP/APT在编译期校验@Query SQL语句语法与表结构并生成DAO实现类；数据库升级通过定义Migration(startVersion, endVersion)执行ALTER脚本或AutoMigration自动迁移"
[jp-workmanager]: #android-jetpack-architecture "保证执行的延迟后台任务调度库，内部持久化任务到Room数据库，根据API版本自动委托JobScheduler(23+)或AlarmManager+BroadcastReceiver执行，支持约束条件(网络/电量)与链式任务"
[jp-datastore]: #android-jetpack-architecture "基于Kotlin协程与Flow的异步数据存储，支持Preferences和Proto(强类型)两种方式，原子事务写入避免SP主线程卡顿(ANR)、数据损坏及类型不安全问题"
[jp-paging3]: #android-jetpack-architecture "全协程+Flow驱动的分页架构：PagingSource定义数据源加载，Pager暴露Flow<PagingData>，PagingDataAdapter结合DiffUtil在滚动触发预取阈值时自动加载下一页并支持RemoteMediator网络+本地缓存"
[jp-hilt]: #android-jetpack-architecture "基于Dagger2的Android标准DI框架，编译期通过注解处理器生成工厂代码与组件绑定树(无反射开销)，提供@AndroidEntryPoint与预定义生命周期容器(@Singleton/@ViewModelScoped)"
[jp-mvvm-mvi]: #android-jetpack-architecture "MVVM通过多个LiveData/StateFlow双向绑定UI；MVI基于单向数据流(UDF)，将用户操作封装为Intent，经Reducer归约为单一不可变UiState驱动渲染，状态可预测易回溯，完美契合Compose"

## 开源框架原理(P0) {#android-library-internals}

1. OkHttp 核心架构与拦截器责任链原理？[💡][lib-okhttp]
2. Retrofit 动态代理与 CallAdapter / Converter 原理？[💡][lib-retrofit]
3. Glide 三级缓存机制与生命周期绑定原理？[💡][lib-glide]
4. MMKV 为什么比 SharedPreferences 快（mmap + Protobuf）？[💡][lib-mmkv]
5. LeakCanary 内存泄漏检测全流程原理？[💡][lib-leakcanary]
6. ARouter / 路由框架组件化通信原理？[💡][lib-arouter]

[lib-okhttp]: #android-library-internals "Dispatcher调度并发队列，请求经过五大内置拦截器责任链(RetryAndFollowUp重试重定向 -> Bridge补全请求头 -> Cache缓存处理 -> Connect建立TCP/TLS连接池复用 -> CallServer读写网络IO)"
[lib-retrofit]: #android-library-internals "通过Proxy.newProxyInstance动态代理生成接口实例，解析方法注解封装为ServiceMethod；ConverterFactory负责请求/响应体序列化(如Gson)，CallAdapterFactory负责将OkHttp Call转换为协程suspend/RxJava/LiveData"
[lib-glide]: #android-library-internals "读取缓存顺序：活动资源ActiveResources(弱引用正在显示) -> 内存缓存LruResourceCache -> 磁盘缓存DiskLruCache(Data原始图/Resource转换图) -> 网络加载。生命周期绑定：向Activity/Fragment添加无UI的SupportRequestManagerFragment感知onStart/onStop/onDestroy"
[lib-mmkv]: #android-library-internals "1.基于mmap内存映射文件，数据直接写入内核页缓存由OS异步刷盘，免去多次用户态/内核态拷贝且进程崩溃数据不丢失；2.使用Protobuf增量编码追加写入，避免SP全量XML序列化解析与apply主线程等待卡顿"
[lib-leakcanary]: #android-library-internals "1.ObjectWatcher利用WeakReference+ReferenceQueue监听Activity/Fragment销毁后5秒是否被回收；2.若未回收则手动触发GC后二次确认；3.仍未回收则导出hprof堆快照，用Shark解析引擎查找从GC Roots到泄漏对象的最短强引用路径"
[lib-arouter]: #android-library-internals "编译期通过APT扫描@Route注解按模块分组生成路由映射表类(IRouteGroup)；运行时初始化加载Root索引表，按需懒加载对应Group映射，通过物流中心LogisticsCenter完成页面跳转或IProvider跨模块服务发现"

## 系统架构与新特性(P1) {#android-system-architecture-features}

1. Android 系统架构五层模型？[💡][sys-arch]
2. Zygote 进程作用及 fork 机制（Copy-On-Write）？[💡][sys-zygote]
3. AMS、WMS、PMS 核心职责？[💡][sys-services]
4. Android 签名机制（v1、v2、v3、v4 区别）？[💡][sys-signature]
5. Android 10 ~ 15 常见适配重点（分区存储、权限、后台限制、Predictive Back）？[💡][sys-android-versions]
6. [补充] Android 13~15 新增特性：照片选择器、部分媒体权限与 Edge-to-Edge 强制全屏？[💡][sys-android15-new]
7. [补充] 进程优先级（前台/可见/服务/后台/空进程）与 LowMemoryKiller 机制？[💡][sys-process-priority]

[sys-arch]: #android-system-architecture-features "自下而上：1.Linux内核层(驱动/Binder/内存/电源)；2.HAL硬件抽象层；3.系统运行库层(Native C/C++库与ART虚拟机)；4.Java API框架层(AMS/WMS/View系统)；5.系统与应用层"
[sys-zygote]: #android-system-architecture-features "Android所有Java进程的孵化器，启动时预加载SystemServer及常用Framework类与资源。通过Linux fork创建新App进程，利用写时复制(COW)机制共享只读内存页，极大加速启动并节省内存"
[sys-services]: #android-system-architecture-features "AMS(ActivityManagerService，管理四大组件调度与进程生命周期)；WMS(WindowManagerService，管理窗口层级Z-order、Surface分配与输入事件分发)；PMS(PackageManagerService，负责APK安装解析与权限管理)"
[sys-signature]: #android-system-architecture-features "v1(JAR签名，逐文件校验慢且未保护ZIP元数据)；v2(全文件字节块哈希签名，校验极快防篡改)；v3(在v2基础上支持密钥轮换Key Rotation)；v4(流式增量签名，配合ADB增量安装大包)"
[sys-android-versions]: #android-system-architecture-features "Android 10(Scoped Storage分区存储、后台定位权限)；Android 11(包可见性<queries>、单次授权)；Android 12(精确闹钟权限、SplashScreen API、PendingIntent可变性)；Android 13(运行时通知权限POST_NOTIFICATIONS)；Android 14(前台服务类型强制声明、预测性返回手势Predictive Back)"
[sys-android15-new]: #android-system-architecture-features "Android 13引入系统级Photo Picker免存储权限选图；Android 14新增用户仅授予部分照片/视频访问权限；Android 15强制TargetSDK 35应用启用Edge-to-Edge全面屏边到边显示，需正确处理WindowInsets内边距"
[sys-process-priority]: #android-system-architecture-features "优先级从高到低：前台进程(正在交互Activity/前台Service) > 可见进程(可见但非焦点Activity) > 服务进程(后台Service) > 后台进程(onStop的Activity) > 空进程(缓存加速)。系统内存不足时LowMemoryKiller按oom_adj从低优先级开始杀进程"
