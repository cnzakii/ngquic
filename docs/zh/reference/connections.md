---
title: 端点与连接
description: ngquic 中的 Endpoint、传入的连接尝试和 QUIC 连接。
---

# 端点与连接

一个 `Endpoint` 对应一个本地地址，负责把数据报分发给它的连接。客户端调用 `Endpoint.connect()` 得到连接；服务器每遇到一个新客户端都会得到一个 `Incoming`，再决定如何处理。各部分如何协作，见[协议模型](../learn/protocol-model.md)。

## Endpoint {#endpoint}

::: ngquic.Endpoint

::: ngquic.Incoming

::: ngquic.Misrouted

::: ngquic.Transmit

## 多个端点共用一个地址 {#several-endpoints-on-one-address}

服务器如果每个核心运行一个事件循环，或者在新进程启动期间让旧进程继续服务，就会用 `SO_REUSEPORT` 把多个套接字绑定到同一个地址，每个套接字各有一个 `Endpoint`。内核根据数据报的地址选择套接字，所以客户端的地址一旦变化（NAT 重新绑定或连接迁移），数据报就会到达一个不认识这条连接的端点。

这些端点共用 `EndpointConfig.secret`，这样每个端点都接受其他端点签发的 Retry 令牌（token）和 NEW_TOKEN 令牌。共用密钥也意味着，任何一个端点发出的无状态重置（stateless reset）对所有端点的连接都有效：端点如果对一个找不到归属的数据包回复重置，就会终止相邻端点正在服务的连接，这是 [RFC 9000 第 21.11 节](https://www.rfc-editor.org/rfc/rfc9000#section-21.11)禁止的。因此，共用密钥的端点必须各自设置 `EndpointConfig.instance_id`，或者全部把 `EndpointConfig.stateless_reset` 设为 `None`。

```python
# loops：每个进程的套接字数；index：本套接字的绑定顺序，从 0 开始。
# generation 在每次平滑重启时于 0 和 1 之间交替。
config = EndpointConfig(secret=secret, instance_id=generation * loops + index)
```

只有同时存活的端点才需要互不相同的编号，所以只要每次重启都等上一次的旧进程退出，两代编号就够用。

设置 `instance_id` 之后，端点签发的每个连接 ID 都带有这个编号。对于不属于已知连接的数据包，端点按三种情况处理：

- 指向另一个实例的短包头数据包，或者 Handshake、Retry 包：`Endpoint.receive_datagram()` 和 `UDPSocket.receive_into()` 把它作为 `Misrouted` 返回。把它交给 `Misrouted.instance` 对应的端点（通过队列交给它所在的线程，或者通过套接字交给它所在的进程）。如果确定那个实例已经不在了，比如旧进程已经退出，就调用 `Misrouted.reset()`，让它的客户端立刻知道连接已经断开；如果联系不上它，就丢弃。
- 指向本实例的短包头数据包：连接已经不存在，端点在 `EndpointConfig.stateless_reset` 的限额内回复无状态重置。其他长包头数据包会被丢弃。
- Initial 或 0-RTT 包：它的连接 ID 是客户端自己选的，所以端点照常返回 `Incoming`。

编号以明文传输。一条连接的每个连接 ID 都带着同一个编号，所以旁观者能看出从两个地址出现的连接留在了同一个端点上，也能数出端点的数量；但无法知道数据包属于该端点的哪一条连接。任何人也都可以在数据包里写入任意编号：伪造的编号只会带来一次转交，以及属主端点在限额内最多一次无状态重置。

`EndpointConfig.stateless_reset` 是每个端点各自的令牌桶 `(burst, per_second)`：默认一次最多发 100 个重置，之后每秒恢复 1 个。超出限额时，未知连接的数据包得不到回复，它们的客户端要等到空闲超时。如果重启会一下子丢掉大量连接，可以调大 `per_second`，比如 `(100, 50)`。

在 Linux 上，[`UDPSocket.steer_by_instance()`](udp.md#ngquic.udp.UDPSocket.steer_by_instance) 让内核把每个数据报送到它所属实例的套接字，省去大部分转交。它要求 `instance_id % count` 等于套接字在组里的位置，上面的示例就是这样编号的。这个程序只认识 `0` 到 `count - 1` 这些位置：平滑重启时，新进程的套接字排在旧套接字之后，所以在旧进程的套接字关闭之前，新连接仍会到达旧进程。

同一进程里的端点要共用一个服务器 [`TLSContext`](tls.md)：每个 TLS 上下文用各自的票据密钥加密会话票据（session ticket），所以票据只能在共用签发它的那个上下文的端点上恢复。票据不能在另一个进程里恢复，因此重启之后，客户端会退回完整握手。

## 连接 {#connections}

`Connection` 和 [`H3Connection`](h3.md#ngquic.h3.H3Connection) 都继承 `BaseConnection` 的全部功能。`Connection` 在此基础上提供流和 DATAGRAM 帧，供直接使用 QUIC 的应用调用。

::: ngquic.BaseConnection

::: ngquic.Connection

::: ngquic.ConnectionState
    options:
      members: false

## 地址与统计 {#addresses-and-statistics}

::: ngquic.Address

::: ngquic.ConnectionStats
    options:
      members: false

::: ngquic.TransportParameters
    options:
      members: false

::: ngquic.PreferredAddress
    options:
      members: false
