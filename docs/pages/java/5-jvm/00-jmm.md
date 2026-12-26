# 内存模型

## Java运行时数据区

根据《Java 虚拟机规范》，JVM 运行时数据区（Runtime Data Areas）共划分为 5 个核心内存区域：线程私有的程序计数器、虚拟机栈、本地方法栈，以及线程共享的 Java 堆和方法区（此外还涉及直接内存等堆外本地内存）。

![JVM](../../../img/jvm-memory-data.jpg)

**线程私有（随线程创建与销毁）**：

- **pc 寄存器（The pc Register）**：若当前线程执行非 Native 方法，存储正在执行的虚拟机指令地址；若执行 Native 方法，值为 undefined。规范未定义任何 OutOfMemoryError。
- **Java 虚拟机栈（Java Virtual Machine Stacks）**：存储栈帧（Frames 包含局部变量表、操作数栈、动态链接、方法返回地址）。规范规定了两种异常：请求栈深度超限抛出 StackOverflowError；若支持动态扩展但无法申请到足够内存（或创建新线程无法分配栈内存），抛出 OutOfMemoryError。
- **本地方法栈（Native Method Stacks）**：为 Native 方法服务。规范同样规定了 StackOverflowError 和 OutOfMemoryError 两种异常。

**线程共享（随虚拟机启动创建）**：

- **堆（Heap）**：所有类实例（class instances）和数组（arrays）分配内存的运行时数据区。内存不足且无法扩展时抛出 OutOfMemoryError。
- **方法区（Method Area）**：存储每个类的结构信息，例如运行时常量池、字段和方法数据、以及方法和构造函数的代码（包括类/实例初始化及接口初始化的特殊方法）。规范明确规定：无法满足分配请求时抛出 OutOfMemoryError。
- **运行时常量池（Run-Time Constant Pool）**：它是 class 文件中 constant_pool 表的运行时表示形式，从方法区中分配（allocated from the Java Virtual Machine's method area）。因此，创建类或接口时若运行时常量池所需内存超出方法区可用内存，同样会抛出 OutOfMemoryError。

## Java内存模型

需要注意的是，Java内存模型（JMM，Java Memory Model）与JVM的数据区是两个不同的概念。 定义Java内存模型的目的是为了屏蔽掉硬件和操作系统访问内存的差异，使得Java程序能在不同的平台上都表现出相同的并发效果，避免像C/C++一样，直接操作内存区域。 所以Java内存模型定义了程序中变量的访问规则，即虚拟机是如何将变量存到内存中以及如何从内存中取出数据。

Java内存模型中将内存分为主内存和工作内存：

- 主内存：存储所有的共享变量（包括实例字段、静态字段和构成数组对象的元素，不含局部变量与方法参数，因为它们是线程私有的）。
- 工作内存：每个线程都有自己独立的工作内存，保存该线程使用到的变量的副本。

规则：

- 线程对变量的所有操作（读取、赋值等）都必须在工作内存中进行，不能直接读写主内存中的数据。
- 不同线程之间无法直接访问对方工作内存中的变量，线程间变量值的传递必须通过主内存完成，当一个线程需要更新变量，先更新自己工作线程中的数据，然后刷新到到主存中。

正是因为工作内存（CPU 缓存）的存在以及编译器/处理器的指令重排序优化，多线程并发时会出现数据不一致。JMM 围绕以下三个特性提供保障：

- **原子性（Atomicity）**：一个或多个操作要么全部执行且不被打断，要么都不执行。通过 synchronized、Lock、java.util.concurrent.atomic 原子类来保证。
- **可见性（Visibility）**：当一个线程修改了共享变量的值，其他线程能够立即得知这个修改。通过 volatile、synchronized、final来保障。
- **有序性（Ordering）**：程序执行的顺序按照代码的先后顺序执行（禁止破坏并发语义的指令重排）。通过 volatile、synchronized、以及 JMM 内置的 Happens-Before（先行发生）原则来保证。

---
*参考*  

[Chapter 2. The Structure of the Java Virtual Machine](https://docs.oracle.com/javase/specs/jvms/se8/html/jvms-2.html#jvms-2.5)
