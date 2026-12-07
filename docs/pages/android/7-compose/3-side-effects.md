# 副作用

## 为什么需要副作用 API？（对比 React 的 useEffect 依赖数组）

## 五大核心副作用场景速查表

- LaunchedEffect：协程任务（网络请求、动画触发、Snackbar 弹出）。
- DisposableEffect：资源清理（BroadcastReceiver 注册/销毁、LifecycleObserver 绑定）。
- SideEffect：状态同步（每次重组成功后，将 Compose 状态同步给非 Compose 外部对象）。
- rememberCoroutineScope：事件驱动协程（如 onClick 点击事件中的异步操作）。
- rememberUpdatedState：捕获最新状态引用（解决长耗时任务中闭包捕获旧值的问题）。

## 状态转换器

- derivedStateOf：高频状态转低频状态（类比 useMemo，如列表滚动距离判断按钮显隐）。
- produceState：将非 Compose 异步数据源（Flow/LiveData/回调）转为 Compose State。
