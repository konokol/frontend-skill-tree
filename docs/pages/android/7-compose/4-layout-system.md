# 布局、修饰符与列表

## 单次测量（Single Pass Measurement）

### 父子组件通信机制

父传子 Constraints（约束），子传父 Placeable（尺寸）。

### 固有特性测量（IntrinsicSize.Min / Max）

如何在单次测量限制下实现双栏等高布局。

## Modifier 魔法与原理

- 顺序敏感性：链式调用的包装逻辑（padding 在 background 前后的视觉差异图解）。
- Modifier.Node 架构演进（了解即可：如何减少内存分配提升性能）。

## 4.3 列表与复杂 UI 实战（对比 RecyclerView）

- 为什么 Compose 不需要 ViewHolder 和 DiffUtil？（基于组合树节点的复用）。
- LazyColumn 性能铁律：稳定 key 的作用、contentType 复用池隔离、避免嵌套同向滑动。
