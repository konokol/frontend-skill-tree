# 泛型

## 泛型的本质

泛型是 JDK 1.5 引入的特性，其本质是“类型参数化”，在定义类、接口以及方法的时候，将“类型”作为参数传递。使用泛型解决了三个主要的问题：

- 编译期类型检查，将运行时的类型检查提前到了编译期
- 省略类型强转代码，在编译期类型可以推断出来，简化了代码
- 复用模板化的代码

## 泛型的使用

泛型可以应用在类、接口和方法上，通过`<T, R>`声明类型，声明了泛型类型之后，在编译期对对涉及到泛型的参数进行类型检查，在使用泛型的参数时也不必进行类型的转换。

### 泛型类型(类和接口)

**泛型类型的使用**：

泛型类和泛型接口声明的格式：

```Java
class name<T1, T2, ..., Tn> { /* ... */ }
```

这里的 `T` 可以是除基本类型的任意的类型，不过一般不用Object，因为Object和没加泛型的效果是一样的。

泛型参数一般的命名格式为大小的单个字母，不过这并不是强制要求，写成其他的也不会编译报错。一些约定俗称的简称如下：

- E - 元素，一般在集合相关的类中用
- K - Key
- N - Number
- T - Type
- V - Value
- S,U,V 等等. - 第2、3、4个泛型

一个类上可以声明多个泛型，用 `,` 分开，泛型中也可以包含泛型，比如：

```Java
Pair<Integer, List<Interger>> paier = new Pair<>(i, list);
```

**实例化泛型对象**：

```Java
//Java 7
Box<Integer> box1 = new Box<Integer>();
// Java 8
Box<Integer> box2 = new Box<>();
```

Java 7 之前，实例化泛型要在new关键字后面 `<>` 来声明泛型的类型，Java 8 之后可以省略。

**原始类型**  

类上带有泛型时，不带泛型的类称为原始类型，比如上面的Box就是原始类型。

实例化泛型对象时，泛型类的实例可以赋值给原始类，但是反过来就会有一个 unchecked 警告，因为编译器没有足够的信息推断出泛型的类型。

```Java
Box<Integer> intBox = new Box<>();
Box rawBox = new Box();

Box b1 = intBox; //OK
Box<Integer> b2 = rawBox; //warning: unchecked conversion
Box<String> b3 = intBox; //error: incompatable type found
```

对于unchecked类型的警告，可以通过在当前语句、方法、类上加注解 @SuppressWarnings("unchecked")消除，也可以在javac命令的参数中加上-Xlint:unchecked消除警告。

### 泛型方法

泛型方法的类型的声明一般放在返回值的前面，方法的返回值、参数都可以是泛型。

```Java
public static <T, R> R func(T param1, Integer param2) {
    // ...

    R r = ...
    return r;
}
```

## 泛型的边界

泛型边界分为上界和下界，分别用 extends 和 super 表示。为了兼顾灵活性与类型安全，一般使用 PECS 法则（Producer Extends, Consumer Super）

**上界**  

```<T extends Number>```（使用处为 <? extends Number>），表示使用泛型时的类型只能是Number或其子类。这里的extends不是代表继承的意思，泛型的上界可以是接口，如```<T extends Consumer>```表示泛型的类型必须要实现Consumer接口。泛型擦除时，上界 `<T extends Number>` 会擦除为 `Number`。

上界集合一般用作数据的生产者，可以安全的读，但是不能安全写。比如 `List<? extends Number>` 在运行时可能是 `ArrayList<Integer>`、`ArrayList<Double>`，从中取出来的元素一定是 Number 的子类，可以放心读出来赋值给 Number；写入时，如果尝试用 `list.add(1.0)` 写入一个 Double 类型，万一它的真实类型是 `List<Integer>`，就会破坏类型安全，因此编译器直接禁止写入。

**下界**  

```<? super Integer>```，表示使用泛型时的类型只能是 Integer 的超类（比如 Number、Object）。下界只能出现在通配符使用处，不能用于声明类型参数（`<T super Integer>` 会编译报错），原因是下界在类型擦除时只能擦除成 Object，在声明处限定没有意义。

下界集合一般作为数据消费者，可以安全的写，不能以具体类型安全读。以 `List<? super Integer>` 为例，在运行时可能指向 `List<Integer>`、`List<Number>` 或 `List<Object>`，不管什么类型，通过 `list.add(1)` 写入一个元素一定是安全的；相反读取的时候，如果它的真实类型是 `List<Object>`，其中甚至可能同时装着字符串 "hello"，浮点数 1.0，取出来的类型是不确定的，只能用 Object 来承接。

**多个上界**  

```<T extends A & B & C>```，表示类型必须是A的子类并实现B、C接口，由于Java不支持多继承，A、B、C实际上至多有一个是类其他的必须是接口，如下代码会编译失败:

```Java
class G<T extends Number & String> {} //compile error: Interface expected here
```

特殊要求，当泛型有多个上界时，如果有类，通过&连接时，必须将类放在最前面，否则会编译失败，比如上面的例子，如果有类，则只能A是类，其他的只能是接口。

```Java
class G<T extends Comparable & Number>{} //compile error: Interface expected here
```

## 类型推断

Java编译器可以根据类型声明以调用的上下文来推断具体的类型，比如官网上的例子：

```Java
static <T> T pick(T a1, T a2) { return a2; }
Serializable s = pick("d", new ArrayList<String>());
```

pick方法中的调用中，传入参数分别是 `String` 和 `ArrayList<String>`，而方法声明中两个参数的泛型类型是一样的，因此这里的泛型 T 就应该是`String` 和 `ArrayList<String>`的公共父类（或实现的同一个接口），即 Serializable，如果两个参数没有公共的父类，则编译会失败。

## 通配符

泛型中的通配符用 `?` 表示，在使用通配符时，一般与上下界 extends 和 super 一起使用，也可以单独当做无限定通配符使用。

**上界通配符**  

```<? extends Foo>```，表示可以泛型参数是Foo的任意子类(如果Foo是接口，表示任意实现了Foo接口的类)。

上界通配符时读安全的，例如，对于集合```List<? extends Foo> list```，从中读出来的元素赋值给Foo是安全的，可以放心的做类型转换。

```<? extends Foo>```与```<T extends Foo>```的区别：

- `<T extends Foo>` 用于声明类型参数，一旦确定，T 在整个作用域内代表唯一确定的某种具体类型；
- `<? extends Foo>` 用于使用泛型，允许接收任意符合上界条件的具体泛型集合（如同时兼容 `List<SubFoo1>` 和 `List<SubFoo2>`）。

**下界通配符**  

```<? super Foo>```，和上界通配符类似，表示泛型参数是 Foo 或者其任意超类。

类似的。下界通配符是写安全的，对于 `List<? super Foo> list`，往集合中写入 Foo 及其子类对象是完全安全的（读取时只能退化为 Object 接收）

**无限定通配符**  

`?` 单独使用的时候就是无限定通配符，表示泛型的类型不确定（常用于只关心集合大小、清空集合等与具体元素类型无关的操作）。

无限定通配符虽然表示类型不确定，但它并不表示是没有泛型，对类型仍然有约束。无泛型的集合 `List` 完全放弃了任何的类型检查，可以对集合整体赋值或者插入元素都是合法的；`List<?>` 仍然受泛型约束，任何 `List<A>` 都可以安全赋值给 `List<?>`，但不能向 `List<?>` 写入除 `null` 以外的任何元素，且读取只能拿到 Object。

例如：

```Java
    List list1 = new ArrayList<Integer>();
    List<?> list2 = new ArrayList<String>();
    List<String> list3 = new ArrayList<String>();

    list1 = list2;        // ✅ 编译成功
    list1 = list3;        // ✅ 编译成功
    list1.add(1);         // ✅ 编译成功
    list1.add("hello");   // ✅ 编译成功

    list2 = list3;        // ✅ 编译成功
    list2.add(1);         // ❌ 编译失败，无法安全写入

    list3 = list2;        // ❌ 编译失败，只接受类型完全一致的 List
```

**`?` 与 `T` 的区别**

- 定位不同，T 是类型参数（Type Parameter），用于定义泛型类、接口或方法，代表某种唯一确定的类型；? 是类型实参（Type Argument / 通配符），用于使用已有的泛型类型，代表不确定的类型范围。
- 使用语法不同：T 可以像普通类一样独立声明局部变量、方法参数或返回值（如 T data）；? 不能独立作为类型使用（不能写 ? data），必须写在尖括号 <> 内部（如 List<?>）。
- 边界限制不同：T 支持通过 & 指定多个上界（`<T extends A & B>`），且不支持 super 下界；? 不支持 & 多边界，但支持 super 下界（<? super Foo>）。

**通配符捕获**  

当直接对通配符容器进行“读出再写回”操作时，编译器会报错，因为编译器无法确定两次出现的 ? 指向同一种具体类型：

```Java
void foo(List<?> list) {
    list.set(0, list.get(0));
}
```

这段代码会产生泛型捕获的编译错误，原因是编译器将方法参数list处理成Object类型，但在调用list.set(int, E)时，又无法推断出E的类型。为了解决这个问题，一般可以重新定义一个Helper方法，触发编译器的通配符捕获机制，编译器会将未知的 ? 捕获为一个具体的内部类型变量传给 T，从而在 fooHelper 内部恢复读写一致性

```Java
void foo(List<?> list) {
    fooHelper(list);
}

void <T> fooHelper(List<T> list) {
    list.set(0, list.get(0));
}
```

## 泛型擦除

Java中的泛型实际是伪泛型，在编译过程中，泛型的类型都会被擦除，生成的字节码中，只会有原始类型的信息（类定义、字段及方法签名上的泛型元数据仍保留在字节码的 Signature 属性表中，供反射读取）。

擦除规则：对于无界的泛型（如 `<T>` 或 `<?>`），都会被替换成 Object 类型，对于有界的参数（如 `<T extends Number>`），则会被替换成边界类型(Number)。

自动强转：为了保留类型安全，必要的时候会进行类型转换。

### 类型擦除与桥方法

有如下的代码：

```Java
public class Node<T> {
    protected T data;

    public Node(T data) {
        this.data = data;
    }

    public void setData(T data) {
        this.data = data;
    }
}

public class IntNode extends Node<Integer> {

    public IntNode(Integer data) {
        super(data);
    }

    @Override
    public void setData(Integer data) {
        this.data = data;
    }

}
```

在这个例子中，源码中 IntNode 重写（Override）了 Node 的 setData 方法；但经过类型擦除后，父类方法签名变成了 setData(Object)，而子类方法签名是 setData(Integer)，两者参数类型不同，在字节码层面变成了重载而非重写，这会导致多态失效。

为了解决这种问题编译器会生成一个桥方法，编译后的字节码示意如下：

```Java
public class Node {
    protected T data;

    public Node(Object data) {
        this.data = data;
    }

    public void setData(Object data) {
        this.data = data;
    }
}

public class IntNode extends Node {

    public IntNode(Integer data) {
        super(data);
    }

    // 编译器生成的桥方法，真正重载了父类的方法，同时做类型转换，调用子类的方法
    public void setData(Object data) {
        setData((Integer)data);
    }

    public void setData(Integer data) {
        this.data = data;
    }

}
```

在子类继承父类方法的实现中，真正继承父类并和setData方法签名一致的桥方法，我们在写代码时是看不到的，编译器在编译期会为我们自动处理。

基于此，在调用泛型时，如果参数和泛型规定的不一致，会产生ClassCastException，如：

```Java
IntNode intNode = new IntNode(5);
Node node = intNode;
node.set("123"); //ClassCasetException
```

### 运行时获取泛型

局部变量在运行时无法获取泛型，但类继承父类、实现接口、成员变量字段及方法签名上的具体泛型实参保存在字节码的 Signature 属性中，满足以下条件即可通过反射获取：

- 能获取到具体的 Class 对象（或 Field / Method 元数据）；
- 泛型的类型是明确的，如 `List<String>` 类型是明确的，`List<T>` 是不明确的。

拿到 Class 之后，可以通过 `getGenericInterfaces()` 和 `getgetGenericSuperclass()` 两个方法获取泛型。

`getGenericInterfaces()` 获取接口泛型，返回结果是一个数组，即实现的接口的类型：

```Java
interface Service<T> {
}

class ServiceImpl implements Service<String> {

    public Type getType() {
        Type[] genericInterfaces = ServiceImpl.class.getGenericInterfaces();
        ParameterizedType parameterizedType = (ParameterizedType) genericInterfaces[0];
        return parameterizedType.getActualTypeArguments()[0]; // 返回 String.class
    }

}
```

`getgetGenericSuperclass()` 获取到的是父类泛型：

```Java
abstract Service<T> {
}

class ServiceImpl extends Service<String> {

    public Type getType() {
        Type genericSuperclass = ServiceImpl.class.getgetGenericSuperclass();
        return ((ParameterizedType) genericSuperclass).getActualTypeArguments()[0]; // 返回 String.class
    }

}
```

Gson 中可以利用 TypeToken 来获取泛型，但是泛型要是明确的，如：

```Java
Type type1 = new TypeToken<String>(){}.getType();   //✅ 创建匿名子类，父类泛型已具化为 List<String>
Type type2 = new TypeToken<T>(){}.getType();        //❌ 泛型不明确， 获取到的是 TypeVariable 而非具体类型
Type type3 = new TypeToken<String>().getType();     //❌ 编译报错：TypeToken() 构造器为 protected，强制要求继承创建子类
```

TypeToken是使用了和 getgetGenericSuperclass() 实现的获取类型，其默认构造方法中，获取父类的类型并保存下来，因此利用Token获取泛型实际是实现了一个TypeToken的匿名子类，然后在子类中获取父类的泛型，如果不带 `{}`，就是直接使用 TypeToken，其并无父类，因此无法获取泛型。

```Java
public class TypeToken<T> {
  final Class<? super T> rawType;
  final Type type;

    protected TypeToken() {
        this.type = getSuperclassTypeParameter(getClass());
        this.rawType = (Class<? super T>) $Gson$Types.getRawType(type);
        this.hashCode = type.hashCode();
    }
}
```

## 使用泛型的限制

- 带泛型的类实例化时，泛型不能是基础类型，要用包装类型

:

```Java
Pair<int, String> pair = new Pair(1, "123456"); //compile-time error
```

- 类型参数不能直接用new关键字实例化

```Java
public <T> void foo(T val) {
    T t = new T(); //❌ compile-time error
}
```

- 静态变量不能是泛型带泛型。静态变量是类级别的，是所有非静态成员变量共享的，不能

```Java
public class MobileDevice<T> {
    private static T os; //❌ compile-time error

    // ...
}

```

- 由于泛型擦除，带类型参数时，不能类型强转也不能用 instanceof 来判断参数的具体类型

```Java
public static <E> void rtti(List<E> list) {
    if (list instanceof ArrayList<Integer>) {  //❌ compile-time error
        // ...
    }
}
```

- 数组不能带泛型参数

```Java
List<Integer>[] arrayOfLists = new List<Integer>[2];  //❌ compile-time error
```

- 异常处理时不能带泛型，继承 Exception 或 Throwable 的类，带泛型会编译出错

```Java
// Extends Throwable indirectly
class MathException<T> extends Exception { /* ... */ }    //❌ compile-time error

// Extends Throwable directly
class QueueFullException<T> extends Throwable { /* ... */} //❌ compile-time error

```

- 泛型方法中如果泛型是异常，不能直接 catch 住

```Java
public static <T extends Exception, J> void execute(List<J> jobs) {
    try {
        for (J job : jobs)
            // ...
    } catch (T e) {   //❌ compile-time error
        // ...
    }
}
```

但是可以throw出来：

```Java
class Parser<T extends Exception> {
    public void parse(File file) throws T {     //✅ OK
        // ...
    }
}
```

- 原始类型一样的方法，不能重载，类型擦除后，两个方法的签名一模一样，因此不可以重载

```Java
public class Example {
    public void print(Set<String> strSet) { }
    public void print(Set<Integer> intSet) { }  // ❌，存在同名方法
}

```

---
*参考*  

[1] [The Java™ Tutorials -- Generics](https://docs.oracle.com/javase/tutorial/java/generics/wildcards.html)
