# RecyclerView

## 核心类

- Adapter（适配器）：数据与视图的桥梁，负责创建 ViewHolder（onCreateViewHolder）并将数据绑定到视图上（onBindViewHolder）。
- ViewHolder（视图持有者）：强制使用的内部类，缓存 Item 布局中的子控件引用（避免每次滑动都执行耗时的 findViewById）。
- LayoutManager（布局管理器）：控制 Item 的排列方向、测量与布局位置，以及触发视图回收。
- ItemDecoration（条目装饰器 - 可选）：负责在 Item 周围绘制分割线、间距或吸顶悬浮标题（Sticky Header）。
- ItemAnimator（条目动画器 - 可选）：控制 Item 添加、删除、移动或更新时的过渡动画（默认使用 DefaultItemAnimator）。

## 缓存机制

- **mAttachedScrap & mChangedScrap（屏幕内缓存）**：当前仍处于屏幕可见区域内的 ViewHolder，下拉刷新或局部数据更新（notifyItemChanged）时直接从这里复用，无需重新创建，也无需重新执行 onBindViewHolder
- **mCacheViews（屏幕外缓存）**：刚刚滑出屏幕可见区域的 ViewHolder（默认容量为 2 个，可通过 setItemViewCacheSize() 调整），按 position 精确匹配。如果用户稍微往回滑动一点点，直接从这里取出，同样不需要重新执行 onBindViewHolder，性能极高。
- **mViewCacheExtension（自定义缓存）**：扩展接口，极少使用（通常用于固定位置、极高复杂度的特殊 Item 缓存）。
- **mRecyclerPool（循环缓存池）**，超出 mCachedViews 容量的旧 ViewHolder 会被丢入这里，并按 viewType 分类存储（每种 viewType 默认最多缓存 5 个），这里的 ViewHolder 已经被清除了原有的位置和数据标记（脏数据），取出复用时必须重新执行 onBindViewHolder() 绑定新数据，但省去了 onCreateViewHolder() 解析 XML 布局的开销。

## 性能优化最佳实践

- 使用 DiffUtil 或 ListAdapter 替代 notifyDataSetChanged()，DiffUtil 用的是 Myers 算法，用编辑距离算出需要更新的 item。
- 局部刷新，调用 notifyItemChanged(position, payload) 并重写带 payloads 参数的 onBindViewHolder，只刷新局部 TextView，避免整行图片闪烁。
- 固定高度优化，如果列表的宽高不会因为内容变化而改变，务必设置 recyclerView.setHasFixedSize(true)，这样在增删 Item 时可以跳过整棵树的重新测量（requestLayout）
- 避免在 onBindViewHolder 中做耗时操作、创建新对象等
- 多列表共享缓存池（RecycledViewPool），在“ViewPager2 + 多个相同列表 Fragment”或“纵向列表嵌套横向列表”的场景下，让多个 RecyclerView 调用 setRecycledViewPool(sharedPool) 共享同一个缓存池，大幅减少跨页面切换时的布局加载耗时。
