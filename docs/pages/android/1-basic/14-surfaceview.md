# SurfaceView

SurfaceView 是 Android 中专门用于处理高频刷新、复杂图形渲染或视频播放的特殊视图组件，其核心特性是拥有独立的绘图表面（Surface）并支持在子线程中直接绘制。

## 标准使用流程

使用 `SurfaceView` 时不能直接重写 `onDraw()`，而是必须通过 `SurfaceHolder` 来控制生命周期和画布：

```java
// 1. 直接从布局中找到原生的 SurfaceView，无需继承
SurfaceView surfaceView = findViewById(R.id.surface_view);

// 2. 监听生命周期并把 holder 交给 MediaPlayer 或 Camera
surfaceView.getHolder().addCallback(new SurfaceHolder.Callback() {
    @Override
    public void surfaceCreated(@NonNull SurfaceHolder holder) {
        mediaPlayer.setDisplay(holder); // 直接绑定输出画面
        mediaPlayer.start();
    }

    @Override
    public void surfaceChanged(@NonNull SurfaceHolder holder, int format, int width, int height) {}

    @Override
    public void surfaceDestroyed(@NonNull SurfaceHolder holder) {
        mediaPlayer.setDisplay(null);
    }
});
```

1. 获取控制器：调用 `surfaceView.getHolder()` 获取 `SurfaceHolder` 实例。
2. 注册生命周期回调：实现 `SurfaceHolder.Callback` 接口：
   - `surfaceCreated(holder)`：Surface 创建完成时回调，在此处启动渲染子线程。
   - `surfaceChanged(holder, format, width, height)`：Surface 尺寸或格式变化时回调（如横竖屏切换）。
   - `surfaceDestroyed(holder)`：Surface 即将销毁时回调，必须在此处安全停止渲染线程并释放资源（否则子线程继续调用 `lockCanvas` 会导致崩溃）。
3. 子线程绘制循环：

```java
// 渲染线程核心循环伪代码
while (isRunning) {
    Canvas canvas = holder.lockCanvas() ?: continue // 1. 锁定并获取后台画布
    try {
        // 2. 在子线程中执行绘制操作 (drawColor, drawBitmap 等)
    } finally {
        holder.unlockCanvasAndPost(canvas) // 3. 解锁画布并将画面提交到屏幕显示
    }
}
```

## 使用场景

**1、音视频解码输出（播放器渲染）**  

- 机制：视频解码器（如 `MediaCodec`、`MediaPlayer`、`ExoPlayer`）在底层解出一帧帧 YUV/RGB 图像数据后，不需要先拷贝回 Java 层，而是直接把图像数据塞进指定的 `Surface` 中，由底层 `SurfaceFlinger` 直接合成显示（零拷贝，性能极高）。
- 典型调用：
    - `mediaPlayer.setSurface(surface)`
    - `mediaCodec.configure(format, surface, null, 0)`

**2、相机实时预览与图像流分发**  

- 机制：打开相机（`Camera2` 或 `CameraX`）时，需要告诉相机传感器把拍摄到的画面流送到哪里。我们可以把 `SurfaceView` 或 `TextureView` 提供的 `Surface` 传给相机会话（`CameraCaptureSession`），实现实时取景。
- 多路输出：`Camera2` 支持同时传入多个 `Surface`（例如一路传给屏幕做预览，另一路传给 `MediaRecorder` 或 `ImageReader` 做录像和人脸识别算法分析）。

**3、录屏与视频编码输入（`MediaRecorder` / `MediaCodec`）**

- 机制：编码器生成一个专门用于接收画面的输入 `Surface`（`createInputSurface()`）。开发者只需要往这个 `Surface` 上画图（或者让 `VirtualDisplay` 虚拟屏幕把系统画面投射到这个 `Surface` 上），硬件编码器就会自动把这些画面压缩编码成 MP4 或 H.264 视频流。
- 典型场景：手机屏幕录制（`MediaProjection`）、游戏直播推流、将 Canvas 动画合成为本地视频文件。

**4. OpenGL ES / Vulkan 游戏与 3D 渲染**  

- 机制：在使用 OpenGL ES 或 Vulkan 进行高性能 2D/3D 图形开发时，GPU 渲染管线（EGL）需要绑定一个本地窗口表面（`EGLSurface`）作为最终像素输出的目标，这个绑定目标就是 Android 的 `Surface`。
- 典型场景：Unity / Unreal 游戏引擎画面渲染、地图 SDK（3D 建筑渲染）、美颜相机滤镜渲染。

**5、跨进程共享画面（Remote Rendering）**  

- 机制：`Surface` 实现了 `Parcelable` 接口，这意味着它可以通过 Binder（AIDL 或 Messenger）直接传递给另一个独立进程。
- 典型场景：
    - Android 实时壁纸（`WallpaperService`）：系统桌面进程把一个 `Surface` 跨进程交给壁纸应用进程，壁纸应用在后台进程里绘制动画，画面直接显示在桌面上。
    - 车载系统 / 多屏互动：导航进程将地图画面渲染到主控台进程传入的 `Surface` 上。

**6、离屏渲染与图像帧抓取（配合 `SurfaceTexture` / `ImageReader`）**  

- 机制：并不是所有的 `Surface` 都必须直接显示在屏幕上。可以通过 `SurfaceTexture` 创建一个离屏 `Surface`，让视频或相机先画到这个离屏纹理上，经过 OpenGL 加上美颜、贴纸、滤镜特效后，再二次渲染到真正显示在屏幕上的 `Surface` 中。

## 底层原理

1. 独立的 Surface（双缓冲机制）
      - 普通 `View` 与整个窗口共享同一个 `Surface`（Canvas），所有 UI 控件都在同一个图层上绘制。
      - `SurfaceView` 在底层向 `WindowManagerService` 申请分配一个完全独立的 `Surface`（独立图层，拥有自己的显存缓冲区）。
      - 内部采用双缓冲（Double Buffering）甚至三缓冲机制：一个缓冲区用于前台屏幕显示，另一个缓冲区供后台线程绘制，绘制完成后通过 `unlockCanvasAndPost()` 交换缓冲区，有效避免画面撕裂。

2. 窗口“挖洞”显示机制
      - `SurfaceView` 的独立图层在 Z 轴顺序（Z-Order）上默认位于宿主 Activity 窗口的下方。
      - 为了让用户看到下方的图像，`SurfaceView` 会在宿主窗口的对应位置“挖”出一个透明区域（Punch a hole），让底层的独立 Surface 透出来显示；同时，位于 `SurfaceView` 上层的普通 UI 控件（如视频播放器的控制按钮、弹幕）依然可以正常叠加覆盖在它上面。

3. 支持子线程独立渲染
      - 开发者通过 `SurfaceHolder.lockCanvas()` 获取画布，在独立的工作线程中持续进行高耗时绘制，不会阻塞主线程的点击响应或动画流畅度。

## SurfaceView / View / TextureView

| 对比维度 | 普通 `View` | `SurfaceView` | `TextureView` (Android 4.0+) |
| :--- | :--- | :--- | :--- |
| 渲染线程 | 仅限 UI 主线程 | 支持子线程独立绘制 | 支持子线程（底层基于 `SurfaceTexture`） |
| Surface 归属 | 与宿主窗口共享同一个 Surface | 拥有独立 Surface（双缓冲） | 无独立窗口，作为普通视图层的内容渲染 |
| 硬件加速支持 | 默认开启硬件加速 | `lockCanvas()` 默认使用软件绘制（除非结合 OpenGL/Vulkan） | 强制要求开启硬件加速 |
| 动画与变换支持 | 完整支持（平移、旋转、缩放、透明度） | 不支持（因为底层是独立窗口图层，无法像普通 View 一样做矩阵变换和流畅动画） | 完整支持（可随意缩放、旋转、加圆角或放入 `RecyclerView` 滚动） |
| 性能与内存开销 | 最低 | 内存开销略高，但渲染延迟最低、帧率最稳定 | 内存开销与功耗比 `SurfaceView` 高（多一次纹理拷贝合成） |
| 典型应用场景 | 常规文本、按钮、静态列表 | 2D/3D 游戏引擎、相机预览、全屏高清视频播放 | 需要做缩放/旋转动画的视频播放器、列表内嵌小窗视频 |

## 开发常见避坑指南

1、为什么 `SurfaceView` 放到 `RecyclerView` 或 `ScrollView` 中滑动时画面会闪烁或越界？

- 因为 `SurfaceView` 的图层位于宿主窗口下方且由底层 `SurfaceFlinger` 独立合成，在快速滑动时其透明“挖洞”位置与底层 Surface 的位移同步可能存在 1 帧延迟。在需要列表滚动或复杂动画的场景下，应优先改用 `TextureView`。

2、 如何将 `SurfaceView` 置顶显示？

- 默认情况下 `SurfaceView` 在宿主窗口之下。如果需要在两个 `SurfaceView` 之间调整层级，可调用 `surfaceView.setZOrderMediaOverlay(true)`（置于普通 SurfaceView 之上，但仍在宿主窗口之下）或 `setZOrderOnTop(true)`（置于最顶层，会遮挡普通 UI 按钮）。

3、 退出后台崩溃问题

- 当用户按 Home 键退到后台时，系统会销毁 Surface 并触发 `surfaceDestroyed()`；切回前台时会重新触发 `surfaceCreated()`。因此渲染线程的启动与停止必须严格绑定在 `surfaceCreated` 和 `surfaceDestroyed` 中，切勿直接写在 Activity 的 `onCreate` 里。
