---
title: TLS
description: TLS 1.3 configuration for ngquic connections.
---

# TLS

Every QUIC connection runs TLS 1.3 ([RFC 9001](https://www.rfc-editor.org/rfc/rfc9001)). A `TLSContext` holds certificates, trust anchors and ALPN protocols for one role, in the shape of `ssl.SSLContext`; ngquic uses AWS-LC for the handshake.

Configure a context before its first connection: once a connection uses it, its setters and loading methods raise `TLSContextInUseError`. A context in use is safe to share between endpoints on several threads. Servers in one process that [share an address](connections.md#several-endpoints-on-one-address) share one context, because each context encrypts session tickets with keys of its own; tickets do not resume in another process.

::: ngquic.TLSContext

::: ngquic.ngtcp2_version

::: ngquic.tls_version
