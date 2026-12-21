# HTTP协议详解

## HTTP的发展历史

### HTTP/0.9 -- 单行协议

HTTP最初没有版本，为了区分后面的版本，第一个版本被命名为 v0.9. HTTP/0.9 中只支持 GET 请求，响应也只有文档本身，没有 Header，也没有状态码和错误码。

请求：

```text
GET /mypage.html
```

响应：

```text
<html>
  hello
</html>

```

- 通过TCP/IP（或者类似的面向连接的服务）与服务器和端口（可选，默认80）建立连接；
- 客户端发送一行ASCII文本，包括GET、文档地址（无空格）、回车符（可选）和换行符；
- 服务端使用HTML格式的消息响应，该消息被定义为“ASCII字符的字节流”；
- 通过服务器关闭连接来终止消息；
- 错误响应以可读的文本显示，使用HTML语法，除了文本内容，无法区分错误响应和正确响应；
- 请求是幂等的；
- 服务器不需要在断开连接之后存储任何请求的信息；

### HTTP/1.0 -- 构建可扩展性

HTTP/1.0的一个请求

```text
GET /mypage.html HTTP/1.0
User-Agent: NCSA_Mosaic/2.0 (Windows 3.1)

200 OK
Date: Tue, 15 Nov 1994 08:12:31 GMT
Server: CERN/3.0 libwww/2.17
Content-Type: text/html
<HTML>
一个包含图片的页面
  <IMG SRC="/myimage.gif">
</HTML>
```

- 更多请求方法。除了 HTTP 0.9 中的 GET 方法，新增了 HEAD 和 POST 方法；
- 为所有的消息增加了版本号字段。该字段是可选的，为了向后兼容，默认使用 HTTP/0.9；
- HTTP 首部，即请求头。可以与请求和响应一起发送，以提供正在执行的请求或发送响应相关的更多信息；
- 一个三位整数的响应状态码。

HTTP/1.0 中的响应码：

| 分类 | 值 | 描述 | 详情 |
| :-- | :- | :-- | :-- |
| 1xx（信息） | N/A | N/A | HTTP/1.0中没定义1xx相关的状态码，但是定义了此分类 |
| 2xx（成功） | 200<br/>201<br/>202<br/>204 | OK<br/>Created<br/>Acepted<br/>No content | 请求成功<br/>此状态码应当由POST请求返回<br/>请求正在处理中，还未处理完<br/>已接收请求，正在处理中，但响应无消息体 |
| 3xx（重定向） | 300<br/>301<br/>302<br/>304 | Multiple choices<br/>Moved permanently<br/>Moved temporarily<br/>Not Modified | 资源在多处可用，响应中提供了的更多信息<br/>响应Header中Location提供资源新地址<br/>响应Header中Location提供资源新地址<br/>条件响应，无需发送正文 |
| 4xx（客户端错误） | 400<br />401<br />403<br />404 | Bad request<br/>Unauthorized<br />Forbidden<br />Not Found | 服务端无法理解请求或请求参数有误<br/>请求未被授权访问<br />通过授权，但是没有访问资源的权限<br />资源找不到 |
| 5xx（服务端错误） | 500<br />501<br />502<br />503 | Internal server error<br />Not implemented<br />Bad gateway<br />Service unavailable | 服务端内部错误，请求无法完成<br />服务端不识别请求（如未实现的HTTP方法）<br />网关或代理服务收到上游服务错误<br />由于负载过高或者维护，服务端无法完成请求 |

### HTTP/1.1 -- 标准化的协议

- 强制增加Host首部
- 持久连接（Keep-Alive）
- 新的请求方法，如PUT、OPTIONS、CONNECT、TRACE、DELETE
- 更丰富的缓冲方法，比如Cache-Control和HTTP/1.0中的Expires选项更多
- HTTP cookies，允许HTTP维护状态
- 引入字符集，即Header中Charset字段
- 支持代理
- 支持权限验证
- 新的状态码
- 尾随首部

### HTTP/2 -- 性能飞跃（2015年发布）

- 二进制分帧：不再使用纯文本传输，而是把消息拆分成更小的二进制“帧”（Frame），解析更高效。
- 多路复用（Multiplexing）：在一个 TCP 连接上可以同时并发传输多个请求和响应的帧，互不干扰，彻底解决了 HTTP 层面的队头阻塞。
- 头部压缩（HPACK）：客户端和服务器各自维护一张首部表，重复的 Header 只传索引号，大幅减少流量开销。
- 服务器推送（Server Push）：服务器可以在客户端请求 HTML 时，主动把相关的 CSS、JS 文件提前推送给客户端（注：现代浏览器已逐步废弃此特性，改用 103 Early Hints 替代）。

### HTTP/3 -- 基于 QUIC 的新一代协议（2022年正式标准化）

- 底层传输协议变更：放弃了传统的 TCP，改用基于 UDP 的 QUIC 协议。
- 解决传输层队头阻塞：HTTP/2 虽然解决了应用层阻塞，但底层仍共用一条 TCP 连接，一旦发生丢包，整个 TCP 连接都要等待重传。QUIC 在 UDP 之上实现了独立的流控制，某一条流丢包不会影响其他流。
- 0-RTT / 1-RTT 极速建连：将传输层握手（原 TCP 3次握手）与加密握手（TLS 握手）合并，首次连接只需 1-RTT，恢复连接甚至可以实现 0-RTT 发送数据。
- 连接迁移：通过连接 ID（Connection ID）而非“IP + 端口”识别连接。手机从 Wi-Fi 切换到 5G 时，IP 变了但连接不会断开。

## HTTPS

HTTPS对HTTP的消息添加了三个重要的概念：

- 加密 –––– 传输过程中第三方无法读取信息
- 完整性校验 –––– 消息传输过程中未被更改，因为整个消息已经过数字签名，并且该签名在解密之前已通过加密验证
- 身份验证 –––– 服务器不是伪装的

### SSL、TLS、HTTPS和HTTP

HTTPS使用SSL或者TLS来加密。SSLv1只在Netscape内部发布，1995年发布了SSLv2，1996年发布了更安全的SSLv3。由于SSL由Netscape拥有，因此它不是互联网标准，但由于SSLv3被普遍使用，很长一段时间里其都是事实上的标准。之后SSL被标准化为TLS。在2014年，SSLv3中发现了重大安全漏洞，因此被要求停止使用，浏览器也停止了对其支持。

TLS v1.0和SSL类似，但是它们不兼容。TLS 1.1和TLS 1.2分别在2006年和2008年推出。TLS v1.3 在2018年被批准为标准。

## HTTPS身份验证流程(以 TLS 1.2 为例)

![HTTPS](../../../img/cs-https.jpg)

1. 客户端向服务端发送一个消息，携带客户端支持的加密协议版本、加密套件等信息
2. 服务端返回一个数字证书（包含颁布证书的机构CA，证书有效期，公钥，证书所有者，签名等信息）
3. 客户端读取证书的所有者，有效期，签名等进行验证
4. 客户端获取操作系统中内置的受信任的证书机构（CA），与收到的证书对比，校验证书真实性
5. 找不到证书报错，给出不安全提示
6. 找到证书，用本地CA的公钥对收到的证书的签名解密
7. 客户端用相同的hash算法计算收到证书的hash，与收到的证书中的hash对比
8. 生成对称密钥：客户端验证证书通过后，在本地生成一个随机的对称密钥（也叫会话密钥，Pre-Master Secret）
9. 非对称加密传输密钥：客户端使用从证书中提取的服务端公钥，将这个对称密钥加密，然后发送给服务器
10. 服务端解密：服务器收到后，使用自己本地保存的服务端私钥进行解密，拿到这个对称密钥
11. 对称加密通信：至此，双方都拥有了同一个对称密钥。之后的 HTTP 请求和响应数据，全部使用这个对称密钥进行加密和解密传输（结合了非对称加密的安全性与对称加密的高性能）

## 参考

[1][mozilla. HTTP 基础](https://developer.mozilla.org/zh-CN/docs/Web/HTTP/Basics_of_HTTP)
