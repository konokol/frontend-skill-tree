# View

## 绘制起点

View 的绘制是从 ViewRootImpl.requestLayout() 开始的，常见触发路径有两条：

- ActivityThread 在执行完 onResume() 后，调用 WindowManagerImpl.addView() -> WindowManagerGlobal.addView() -> new ViewRootImpl() -> ViewRootImpl.setView(decorView) -> ViewRootImpl.requestLayout()。
- 开发者主动调用 requestLayout()，会顺着 mParent 向上冒泡，找到顶级 ViewRootImpl，最终执行 requestLayout。

在 requestLayout() 中先进行线程检查并置位 mLayoutRequested = true，随后调用 scheduleTraversals()：先向主线程 MessageQueue 插入一个同步屏障（优先放行异步 UI 消息），再通过 mChoreographer.postCallback(CALLBACK_TRAVERSAL, mTraversalRunnable, null) 向底层注册监听下一次 VSYNC 信号。

当下一次 VSYNC 信号到来时，Choreographer.doFrame() 回调 mTraversalRunnable 执行 doTraversal()（移除同步屏障），最终调用 ViewRootImpl.performTraversals()，正式开启 measure、layout、draw 三大绘制流程。

## 绘制三大流程

### 测量（Measure）

measure(int widthSpec, int heightSpec)，测量自身以及子View的宽高。ViewGroup 会调用 getChildMeasureSpec 把宽高传给子 View。

MeasureSpec，int值32位，高两位表示Mode，低30位表示size，测量时，measureSpec由父View向子View传递。

MeasureSpec的Mode有3种值：
> UNSPECIFIED 父容器对子容器没有任何限制，子容器想要多大都可以。  
> EXACTLY 父容器已经为子容器设置了尺寸,子容器应当服从这些边界,不论子容器想要多大的空间。  
> AT_MOST 子容器大小可以是指定大小内的任意值。  

| 父容器 `MeasureSpec` 模式 | 子 View `LayoutParams` = 具体值（如 `100dp`） | 子 View `LayoutParams` = `MATCH_PARENT` | 子 View `LayoutParams` = `WRAP_CONTENT` |
| :--- | :--- | :--- | :--- |
| **`EXACTLY`**（父容器尺寸确定） | `EXACTLY` + 子具体值 | `EXACTLY` + 父剩余空间 | `AT_MOST` + 父剩余空间 |
| **`AT_MOST`**（父容器有上限） | `EXACTLY` + 子具体值 | `AT_MOST` + 父剩余空间 | `AT_MOST` + 父剩余空间 |
| **`UNSPECIFIED`**（父容器无限制） | `EXACTLY` + 子具体值 | `UNSPECIFIED` + `0` | `UNSPECIFIED` + `0` |

setMeasuredDimension(w, h)，设置完之后，测量结束。

getDefault(getSuggestedMinimum(), measureSpec)，建议最小一般是背景图的大小，或者是minXXX的大小，只要measureSpec不是UNSPECIFIED的，都是用的测量值。

### 布局（Layout）

经过测量之后，mMeasuredWidth和mMeasuredHeight获取到测量的大小。

1. 检查是否未执行的测量，如果有重新执行一次 onMeasure；
2. 通过 setFrame 确定 View 的位置；
3. 检查尺寸或者宽高如果有变化，或者强制布局的标识，触发onLayout；
4. OnLayoutChangeListener 回调；
5. 清除标记位

### 绘制（Draw）

1. 绘制背景；
2. 如果有必要，保存画布的 layer 准备 fading;
3. 绘制View内容;
4. 绘制子View;
5. 如果需要，绘制fading edges，恢复layer;
6. 绘制滚动条

requestLayout()会重新布局，invalidate()和postInvalidate()重新绘制，invalidate是在主线程中，postInvalidate是异步刷新

## 自定义View

### 四大分类

1. 直接继承 View，定制化最高；
2. 继承现有的 View/ViewGroup 组件（如TextView、ImageView）扩展；
3. 多个 View 在一起组合，构成复合组件；

### 标准流程

1. `res/values/attrs.xml` 中自定义属性，context.obtainStyledAttributes() 中获取属性，之后调用recycle回收归还到资源池
2. onFinishInflate，LayoutInflater 解析完 xml 之后会回调，注意 直接 new View 对象是没有这个回调的；
3. onMeasure()，父 View 会计算好测量模式传给当前View，测量完成之后 setMeasuredDimension保存测量结果。特别需要处理 wrap_content，SPEC对应的是 AT_MOST，需要自行计算数值；
4. onSizeChanged，当测量结束、View 的真实宽高最终确定（或发生改变）时回调。所有依赖 View 宽高的坐标计算、渐变器（LinearGradient）、裁剪路径（Path）都应该放在这里初始化；
5. onLayout，仅自定义 ViewGroup 需要，确定子 View 的位置；
6. onDraw，绘制顺序（由下到上，后画的覆盖先画的），对于不支持硬件加速的 API，调用 setLayerType(LAYER_TYPE_SOFTWARE, null)

**参考**  

[View的绘制流程](http://www.jianshu.com/p/5a71014e7b1b)
