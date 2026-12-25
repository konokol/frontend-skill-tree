# Java异常详解

## 异常结构

![异常结构图](../../../img/java-exception.jpg)

Throwable 是所有异常的父类。异常分为两个大类，Error 和 Exception。

### Error

Error 表示运行时环境或虚拟机出现了严重错误，通常由 JVM 抛出。发生后应用程序一般无法（也不建议）自行恢复，常见的如 OutOfMemoryError（内存溢出）和 StackOverflowError（栈溢出，均继承自 VirtualMachineError）。

### Exception

Exception 表示程序层面可以捕获并处理的异常，按编译期检查规则分为两类：

**受检异常（Checked Exception）**：继承自 Exception 但不属于 RuntimeException 的子类（如 IOException、SQLException、ClassNotFoundException）。多由外部环境不可控因素引起，编译器强制要求显式捕获（try-catch）或声明抛出（throws）。

**运行时异常（Runtime Exception）**：包括 RuntimeException 及其子类，编译器不强制要求处理。常见的运行时异常（如 NullPointerException、IndexOutOfBoundsException）通常由程序逻辑缺陷引起，通过严谨编码在理论上是可以避免的。

### 异常相关的关键字

- try     -- 用于监听。将要被监听的代码（可能抛出异常的代码）放在try语句块之内，当try语句块内发生异常时，异常就被抛出。
- catch   -- 用于捕获异常。catch用来捕获try语句块中发生的异常。

- finally -- 只要程序进入了 try 块且虚拟机未中途强制退出（如 System.exit() 或进程被强杀），finally 块就会在方法返回前执行，常用于释放物理资源（数据库连接、网络连接、文件流等，现代代码推荐优先用 try-with-resources 替代）。try 或 catch 遇到 return / throw 时，会先暂存返回值或异常对象，等 finally 执行完毕后再回来完成返回或抛出；若 finally 内部直接使用 return 或 throw，则会直接覆盖原返回值并吞掉未捕获的异常（工程中严禁此写法）。
- throw   -- 用于抛出异常。
- throws  -- 用在方法签名中，用于声明该方法可能抛出的异常。

## JVM处理异常的流程

1. 触发与建对象：发生异常时，在堆中创建 Throwable 实例并抓取当前线程调用栈快照（fillInStackTrace）。
2. 查异常表匹配：JVM/ART 检索当前方法字节码的异常表（Exception Table），按声明顺序匹配当前指令位置及异常类型。
3. 捕获或栈回溯：
      - 命中 catch：清空操作数栈、传入异常引用并跳转执行 catch 逻辑，最后执行 finally。
      - 未命中：先执行当前帧关联的 finally，随后弹出当前栈帧，将异常沿调用栈向上抛给调用者重复匹配（栈回溯 / Stack Unwinding）。
4. 线程根部兜底：若回溯至线程栈顶仍未捕获，交由 UncaughtExceptionHandler 处理并终止线程（Android 下默认直接杀掉整个进程）。

## 异常处理的最佳实践

- finally 块中清理资源或者使用 try-with-resource 语句
- 优先捕获具体的异常，如捕获NumberFormatException而不是Exception
- 不要捕获Throwable，Throwable是异常的超类，捕获Throwable既会捕获到普通的异常，也会捕获到Error
- 尽量使用内置的异常，除非是内置的异常满足不了
- 异常处理很耗时，不要使用异常来做流程控制。创建和抛出异常会花费几毫秒的时间。

---
*参考*  

[Java提高篇-Java异常处理](http://www.cnblogs.com/Qian123/p/5715402.html)
