
# 包大小

包体积治理需要兼顾安装包的下载体积（Download Size）与设备实际占用的安装体积（Install Size）。基于角色分工与改造深度，将所有优化手段划分为构建工具链、业务存量治理、架构与选型重构、工程防劣化四个核心维度推进。

## 安装包结构

### 产物构成

- 代码字节码（`classes*.dex`）：业务代码、三方 SDK 及编译器生成的桥接代码。
- 资源与索引表（`res/`、`assets/`、`resources.arsc`）：图片、音视频、字体、布局文件及全局资源 ID 映射表。
- 原生动态库（`lib/<abi>/*.so`）：C/C++ 底层库、音视频编解码器及跨端渲染引擎。
- 签名与清单（`META-INF/`、`AndroidManifest.xml`）：签名校验摘要与四大组件声明。

### 度量口径

**口径定义**：

- 下载大小（Download Size）：下载大小决定用户在应用商店点击“下载”时的网络流量消耗和下载耗时，影响分发转化与下载耗时。
- 安装大小（Install Size）：包含解压后的文件、字节码 AOT 编译产物（.odex / .vdex / .art），是导致低存储机型卸载率上升的核心指标。

**口径测量**：

- 下载大小：由于商店分发机制不同，分为通用包和动态切片两种度量口径。
    - 通用单包（apk）场景，可以直接用 apk 产物的物理文件大小（Google Play 等商店在传输层对 APK 再次进行 Brotli 或 Gzip 流式压缩，实际用户下载的包会更小一些）。
    - AAB 场景，构建出 .aab 文件后，在 通过 Google 官方的 bundletool 工具生成设备集合（.apks），并结合特定机型配置（如主流的 xxhdpi + arm64-v8a + zh）测量实际下发切片的总大小。生成 apk：`bundletool build-apks --bundle=app.aab --output=app.apks --mode=default`，测算下载体积：`bundletool get-size total --apks=app.apks --device-spec=device-spec.json`。
- 安装大小：
    - 线下在未启动应用的纯净状态下，通过 adb 测量刚安装完毕后的物理磁盘占用，`adb shell dumpsys diskstats` 或 `adb shell cmd package dump <package_name>`，提取其中上报的 codeSize（代码与安装包占用）与 dataSize（初始数据占用），这两项之和即为系统设置页展示给用户的“应用大小”。
    - 线上安装后第一次启动上报，Android 8.0 以上用 `storageStatsManager.queryStatsForPackage(StorageManager.UUID_DEFAULT, context.packageName, Process.myUserHandle())` 获取 StorageStats 对象。8.0 以下需要对两个目录自行累加，`context.applicationInfo.sourceDir` 定位 base.apk 所在父目录（即 /data/app/<package_name>-xxx/）、context.dataDir（即 /data/data/<package_name>/）。

## 构建工具链

由基建与构建团队主导，业务无感，纯基建提效，不修改任何业务源码，仅通过编译器参数、字节码后处理、压缩算法与打包布局调整实现体积收益。

### 编译参数配置

- 开启 R8 完整模式：在 `gradle.properties` 中配置 `android.enableR8.fullMode=true`，放开 ProGuard 兼容限制，启用类合并、构造函数内联、虚方法去虚化及枚举拆箱（Enum Unboxing）。
- 剥离 Kotlin 运行时检查：在 Release 构建中配置 `-Xno-call-assertions`、`-Xno-param-assertions`、`-Xno-receiver-assertions`，移除编译器自动生成的 `Intrinsics.checkNotNullParameter` 等空安全断言字节码。
- 擦除调试日志代码：通过 `-assumenosideeffects` 规则在编译期直接剔除 `Log.d`、`Log.v` 等调试调用点，连同拼接日志产生的字符串常量一并从常量池清除。
- Native 编译器裁剪：CMake 中开启 `-Os` 或 `-Oz` 尺寸优先编译、`-flto=thin` 跨编译单元死代码消除、`-fvisibility=hidden` 隐藏非导出符号，配合 `-ffunction-sections`、`--gc-sections` 回收未引用段，并使用 `strip` 剥离调试符号表。

### 字节码与资源表自动化后处理

- R 文件常量内联：通过字节码插桩工具（如 ByteX）将代码中的 `R.id.xxx` 替换为字面量常量并直接删除 `R.class`，消除百万级常量池占用。
- 冗余元数据剥离：编译期扫描并移除仅用于编译期检查的自定义注解、无用泛型签名（`Signature`）以及非必要的局部变量表。
- 图片无感转换：在打包流水线中自动将合规的 PNG / JPG 批量转换为 WebP 或 AVIF。
- 重复资源合并：通过计算像素级 MD5 或感知哈希（pHash）自动合并跨模块内容重复的图片、字体、字符串、资源等并重定向引用。
- 资源索引混淆与稀疏编码：使用 AndResGuard 或 Booster 缩短 `resources.arsc` 资源路径索引；针对 Android 12 及以上设备开启 AAPT2 稀疏编码（`--enable-sparse-encoding`）压缩映射表空间。
- 剔除 DEX 文件中的 DebugInfo：通过字节码处理插件（如 ByteX 的 dex-knife 或 shrink-r-plugin 类似插件）在编译打包阶段自动抹除 classes*.dex 中的 debug_info_item（如局部变量名表、非必要行号表），在打包阶段产物归档，线上崩溃在服务端配合行号映射表还原线上堆栈。

### 压缩算法与存储布局调优

- 极限 Deflate 二次重压：打包最后阶段使用 Google Zopfli 或 7-Zip（`mm=Deflate -mx=9 -mfb=258 -mpass=15`）对 ZIP 条目进行二次压缩，在不破坏标准解压兼容性的前提下再降 3% 至 8% 下载体积。
- 零碎文件归档合并：将构建产物中大量小型 JSON 或配置文件合并为单个连续二进制包并附带偏移量索引表，消除 ZIP 条目各自独立的本地文件头元数据开销。
- 原生库内存映射存储：在 Android 6.0 及以上设置 `extractNativeLibs="false"`，使系统直接通过 `mmap` 读取 APK 内未压缩的 `.so`，省去安装时解压到 `/data` 目录的双份存储空间，大幅降低设备实际安装体积。

## 业务存量治理

由各业务研发团队认领，深入具体业务模块内部做减法，清理历史包袱、收紧依赖边界并规范资源使用。

### Java 与 Kotlin 编码规范

- 限制滥用枚举类（Java / Kotlin 通用）：涉及网络序列化、持久化存储或跨模块暴露的枚举无法被 R8 自动拆箱，业务编码中统一改用 `@IntDef` / `@StringDef` 注解配合静态常量（`public static final int` / `const val`）。
- 避免大量使用 `data class`（Kotlin）：每个 `data class` 都会自动生成 `equals()`、`hashCode()`、`toString()`、`copy()` 及 `componentN()` 等海量模板方法；纯网络请求/响应 DTO 或只读配置模型统一改用普通 `class`。
- 收敛 `companion object` 膨胀（Kotlin）：工具方法与常量优先提取为文件级顶层声明（Top-level），必须写在伴生对象内的常量一律加 `const val`，方法加 `@JvmStatic`，避免生成多余的静态内部类。
- 控制 `inline` 函数与默认参数（Kotlin）：高频调用的泛型 `inline` 函数会在每个调用点展开完整字节码，超过 15 行字节码的工具方法禁止使用 `inline`；带默认参数的函数严禁随意添加 `@JvmOverloads`。
- 减少捕获外部变量的 Lambda（Java / Kotlin 通用）：捕获了外部局部变量或 `this` 指针的 Lambda 无法被工具链合并为单例，每次调用都会生成独立合成类；在列表滑动、高频回调等路径中改用静态内部类或复用接口实例。
- 减少属性委托与元数据生成（Kotlin）：每个 `by lazy` 或自定义属性委托都会在类中生成静态 `KProperty` 数组与反射元数据对象；简单延迟初始化场景改用普通可空后台字段配合手动判空。
- 压缩复杂 `when` / `switch`：超过 5 个分支的字符串或复杂对象映射关系，收敛为全局只读 `Map`、`SparseArray` 或数组查表；
- 规范内部类（Java / Kotlin 通用）：Java 内部类优先声明为 `static`，外部类供内部类访问的成员统一声明为包级私有。

### 代码膨胀与过期资产回收

- 过期实验与下线功能清理：建立 Feature Flag 生命周期管理，一旦 A/B 实验全量或旧活动下线，强制清理对应的死分支代码、废弃页面及关联布局资源。
- 僵尸依赖排查与局部替换：基于依赖图谱清理引入后从未调用的“幽灵三方库”；对仅使用了个别工具方法的重型 SDK，改用局部源码拷贝替代整库依赖。
- 无用类和无用资源治理：对于实际没有使用到的类或资源，直接删除

### 依赖对齐与业务资源规范化

- 公共基础库版本统一：对齐各业务组件依赖的 OpenSSL、Protobuf、JSON 解析库及 C++ 运行时版本；将多个小型业务 `.so` 静态合并为一个核心库，消除重复的 ELF 文件头与重定位表开销。
- 业务图像与动效重构：将序列帧动画重构为轻量化 Lottie JSON；单色或简单多色图标替换为 VectorDrawable 或 IconFont；纯色、渐变、圆角与带边框背景改用 XML `<shape>` 或 `.9.png` 实现。
- 语言与屏幕密度切片收敛：通过 `resConfigs` 仅保留业务实际支持的语种；屏幕密度目录仅保留 `xxhdpi` 或 `xxxhdpi` 单一主流切片，依赖系统自动缩放适配其余分辨率。
- 重复资源复用：通用资源建设公共的资源库，避免每个业务重复维护。

## 架构与选型重构

由技术委员会或核心架构师推动，根据硬件生态、使用频次与平台能力特征，对底层实现方案或资产交付链路进行结构性替换。

### 按平台特征替换重型三方库

- 系统原生能力下沉：使用 Android 原生 `MediaCodec` 替代全量编译的 FFmpeg 软解库；使用系统自带的 `android.util.Base64`、`org.json`、`java.time` 替代冗余的 Guava、Apache Commons 或 Joda-Time 依赖。
- 复用系统 WebView 内核：在 Android 8.0 及以上设备直接复用系统自带的 Android System WebView，剥离动辄 30MB 以上的内置定制浏览器内核，仅对少数低版本异常机型提供云端动态下发兜底。

### 按硬件特性裁剪架构

- 单一 64 位指令集演进：通过 `abiFilters` 彻底淘汰 `armeabi`、`x86` 等边缘指令集，主力分发包收敛至仅保留 `arm64-v8a`，砍掉双架构 `.so` 带来的翻倍体积占用。
- C++ 异常与 RTTI 裁剪：对纯计算、音视频算法等不依赖异常机制的底层库，重构为错误码返回模式并开启 `-fno-exceptions` 与 `-fno-rtti`，削减异常展开表（`.eh_frame`）开销。
- 跨端技术栈收敛与引擎裁剪：避免宿主内同时并存多套跨端渲染引擎；React Native 统一切换 Hermes 引擎并开启 Bytecode 预编译（`.hbc`），剥离原始 JS 文本与未使用的 Intl 模块；Flutter 开启 `--obfuscate --split-debug-info` 并裁剪 `icudtl.dat` 国际化数据文件。

### 按使用频次特征重构交付链路

- 非首屏大资源云端化：将引导页视频、节日换肤包、离线 AI 模型（`.tflite` / `.mnn`）移至 CDN，在用户进入对应场景前静默下载，配合 `bsdiff` 或 `hdiffpatch` 实现差分更新。
- 低频业务动态化：针对访问频次低、长尾或强运营属性的业务页面（如活动落地页、客服中心、设置与协议页），依托统一动态化容器、路由降级与离线包机制，将原本随包编译的原生代码与布局资源迁移至 H5、小程序或动态模板引擎，剥离主包 DEX 与资源占用并转为云端按需下发。
- 字体文件动态子集化：使用 `fonttools`（`pyftsubset`）扫描静态文案与高频常用字，将十余 MB 的内置中文字体裁剪为仅包含基础字符的最小子集，生僻字或特殊字体走云端按需下发。
- 高压缩率算法运行时按需释放：针对超大体积 `.so` 或非首屏 DEX，打包期采用 XZ 或 Zstd 算法二次压缩存入 `assets/`，在首次启动或进入对应模块前于后台流式解压至私有目录再动态加载，额外节省 20% 至 35% 体积。
- .so 动态下发：将非首屏必需的重型 .so（如人脸特效、音视频编辑、OCR 识别引擎）剥离出基础包，改由云端按需下载，并在加载前通过自定义 ClassLoader 注入或 ReLinker 劫持 System.loadLibrary 路径。
- 商店级动态切片与模块化交付：接入 Google Play App Bundle（AAB）实现按设备特征自动切片；将低频重型模块（如 AR 滤镜、音视频编辑器）改造为 Dynamic Feature Modules 或 Play Asset Delivery（`on-demand` 模式）按需下载；适配系统自动归档（Auto-Archive）机制。
- 插件化：将独立的低频重型业务线彻底拆分为独立插件包（APK），主包只保留核心骨架，其余业务在运行时按需从云端拉取并动态加载四大组件与资源。

## 工程防劣化

由效能与 CI 平台团队负责，把体积检测和拦截规则直接做到代码合并流程里，同时通过线上数据定期排查死代码，防止治完之后体积再次反弹。

### 持续监控

- 包体积监控：持续记录安装包下载大小（`Raw Size` / `bundletool get-size`）和设备实际占用空间（CI 静态推算 / 模拟器实测 / 线上 `StorageStatsManager` 首次启动上报 `appBytes`），按代码、资源和 `.so` 拆解归属。
- 线上无用类染色排查：在灰度包中通过字节码插桩记录类的加载情况（`<clinit>` 和构造函数），结合线上真实运行数据，定期导出“长期未被加载过的类”清单，发给对应业务线清理删掉。
- 定期清理无主大文件：构建平台定期跑出未被代码引用的孤立资源和 Top 大文件榜单，督促各业务清理遗留垃圾。

### 专项准入拦截规则

- 大图与未压缩资源拦截：单张图片超过阈值（如 10KB）直接拦截；拦住未裁剪的字体文件和超大的 `assets/` 离线包。
- 新增页面与 `.so` 拦截：新增原生页面（Activity / Fragment）或新增 `.so` 动态库必须走审批，低频页面引导改用动态化方案。
- 新增组件拦截：拦截新增的 Service、BroadcastReceiver、ContentProvider 等四大组件声明，防止后台保活或三方 SDK 静默注入常驻组件。
- 新增依赖检测：Gradle 算出最终解析完毕的依赖全集，新增三方依赖需审批后合入。
- 重复文件拦截：通过 MD5 校验拦住与包内已有文件完全重复的资源。

### 业务线包体积配额制

- 业务线包体积配额制：把总包体积拆成额度分给各个业务组，哪组超标了，必须先将体积降下来，才允许合入。

---
*参考*  

[如何科学的进行Android包体积优化](https://juejin.cn/post/7302982924987039796#heading-8)
