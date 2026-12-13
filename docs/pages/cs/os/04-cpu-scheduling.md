# CPU 调度策略


## CFS 调度器与优先级权重

Linux 默认使用 CFS（Completely Fair Scheduler，完全公平调度器） 调度普通线程（SCHED_NORMAL）。它不给每个线程分死固定时间片，而是用红黑树维护可运行队列，按虚拟运行时间（vruntime）从小到大挑选下一个上 CPU 的线程：

- vruntime 推进规则：线程实际运行时间越长，vruntime 涨得越快；权重越高，vruntime 涨得越慢，因此更容易再次排到红黑树最左侧抢到 CPU。
- nice 值与 cgroup 分组：nice 决定单个线程的权重（nice 越低，抢占 CPU 时间片的能力越强）；cgroup 分组则按前后台角色划定可用 CPU 带宽与核心范围（如 top-app、default、background）。
- 空闲 vs 繁忙：CPU 空闲时线程优先级差异不明显；CPU 繁忙时调度权重会直接决定主线程和渲染线程能否按时执行。排查时尤其要警惕高优先级线程空等低优先级线程持有的锁。

## 大小核异构架构

考虑到功耗与散热，移动端芯片普遍采用大小核分级设计（例如 2 个超大核 + 2 个大核 + 4 个小核的三级能效架构，或性能核 + 能效核组合）：

- 调度倾向：日常低负载任务优先放在低频小核上省电，交互关键路径与重计算任务才需要迁移到大核或超大核。
- 应用侧适配：线程池并发度应按设备核心数动态配置，高算力特性（如端侧 AI）按主频或 NPU 能力分级开启。

可以通过 sysfs 读取当前设备规格：

```bash
cat /sys/devices/system/cpu/possible
cat /sys/devices/system/cpu/cpu0/cpufreq/cpuinfo_max_freq
```

## CPU 使用率（utime / stime）

卡顿最终都会反映到 CPU 时间消耗上。整机情况看 /proc/stat，单进程和单线程分别看 /proc/[pid]/stat 与 /proc/[pid]/task/[tid]/stat：

- utime：用户态执行应用代码的耗时，偏高时优先排查业务计算、序列化、布局测量或 GC 消耗
- stime：内核态执行系统调用的耗时，偏高时优先排查 I/O、锁竞争、缺页中断或其他系统调用

经验阈值：整机 CPU 使用率长期高于 60% 说明系统处于繁忙状态；普通应用的 stime 占比一般不应长期超过 30%。
单位换算：stat 中的时间单位是时钟滴答（jiffies），换算为毫秒的公式为 time * 1000 / HZ（常见 HZ=100）

## CPU 饱和度（上下文切换与 Load Average）

使用率只反映 CPU 忙不忙，CPU 饱和度反映线程排队等待 CPU 的拥塞程度：

主动与被动上下文切换：每次线程切换都要刷新寄存器与计数器，至少耗费几十纳秒。结合 /proc/[pid]/sched 区分两类切换：

- nr_voluntary_switches（主动切换）：线程因拿不到所需资源主动让出 CPU，最常见原因是等待 I/O（可配合 se.statistics.iowait_count 与 se.statistics.iowait_sum 确认）。
- nr_involuntary_switches（被动切换）：线程被系统强制切走（如时间片耗尽或大量线程同时抢占 CPU），偏高说明线程数失控、竞争激烈。
- 平均负载（Load Average）：通过 uptime 或 /proc/loadavg 查看 1、5、15 分钟平均负载，建议控制在 0.7 × 核数 以内。例如 4 核设备负载达到 8 时，意味着每颗核心上除了正在运行的线程外还有线程在排队等待
