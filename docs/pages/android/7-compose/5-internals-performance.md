# 编译期与底层架构

## Compose 编译器插件（Compiler Plugin）

- 为什么不用 APT/KSP？（修改函数签名与字节码 IR 的能力）。
- 插桩揭秘：自动注入的 $composer 参数、$changed（状态位掩码）与 $default。

## 运行时数据结构：Slot Table（间隙表）

- 为什么不用像 React 一样的 Virtual DOM 树？
- 线性数组 + Gap Buffer（间隙缓冲区）是如何实现 O(1) 局部插入与高效内存占用的。

## 稳定性（Stability）与重组成优化

- 编译器如何判定 @Stable 与 @Immutable。
- 经典坑点：`List<T>` 导致无法跳过重组的原因与解法（不可变集合 vs Strong Skipping Mode）。
- 调优工具链：Layout Inspector 排查重组的实战步骤
