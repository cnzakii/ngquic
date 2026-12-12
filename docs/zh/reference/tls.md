---
title: TLS
description: ngquic 连接的 TLS 1.3 配置。
---

# TLS

QUIC 连接都运行在 TLS 1.3 之上（[RFC 9001](https://www.rfc-editor.org/rfc/rfc9001)）。一个 `TLSContext` 服务于一种角色，保存证书、信任锚和 ALPN（应用层协议协商）协议，接口仿照 `ssl.SSLContext`；握手由 AWS-LC 完成。

TLS 上下文要在第一条连接使用之前配置好：连接一旦用过它，它的设置项和加载方法都会抛出 `TLSContextInUseError`。使用中的上下文可以由多个线程上的端点安全地共用。同一进程里[共用地址](connections.md#several-endpoints-on-one-address)的服务器要共用一个上下文，因为每个上下文用各自的票据密钥加密会话票据（session ticket）；票据不能在另一个进程里恢复。

::: ngquic.TLSContext

::: ngquic.ngtcp2_version

::: ngquic.tls_version
