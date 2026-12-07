# Compose

## 声明式 vs 命令式

放弃 findViewById 和 view.setText()，理解 UI = f(State)。

## 概念快速对齐

| React 概念 | Jetpack Compose 对应概念 | 核心作用 |
| --- | --- | --- |
| `useState` | `remember { mutableStateOf() }` | 跨重组的内存状态保持 |
| `useEffect` | `LaunchedEffect` / `DisposableEffect` | 处理副作用、绑定生命周期 |
| `useMemo` / `useCallback` | `derivedStateOf` / `remember(key)` | 缓存计算结果，减少无效刷新 |
| Virtual DOM Diff | Slot Table（间隙表）与重组（Recomposition） | 增量更新 UI 节点 |
| Context | `CompositionLocal` | 跨层级隐式传递数据（如 Theme） |
