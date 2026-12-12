---
title: Endpoints and connections
description: Endpoints, incoming connection attempts and QUIC connections in ngquic.
---

# Endpoints and connections

An `Endpoint` owns one local address and routes datagrams to its connections. Clients get a connection from `Endpoint.connect()`; servers get an `Incoming` for each new client and decide what to do with it. See [the protocol model](../learn/protocol-model.md) for how the pieces fit.

## Endpoint

::: ngquic.Endpoint

::: ngquic.Incoming

::: ngquic.Misrouted

::: ngquic.Transmit

## Several endpoints on one address

A server that runs an event loop per core, or keeps an old process serving while its replacement starts, binds several sockets to one address with `SO_REUSEPORT` and gives each its own `Endpoint`. The kernel picks the socket for a datagram from its addresses, so a client whose address changes, through a NAT rebinding or a migration, reaches an endpoint that does not know its connection.

These endpoints share `EndpointConfig.secret`, so that each accepts the Retry and NEW_TOKEN tokens of the others. The shared secret also makes a stateless reset from any of them valid for the connections of all: an endpoint that answered a packet it cannot place would end a connection its neighbor is serving, which [RFC 9000 §21.11](https://www.rfc-editor.org/rfc/rfc9000#section-21.11) forbids. Endpoints that share a secret must therefore each set `EndpointConfig.instance_id`, or all set `EndpointConfig.stateless_reset` to `None`.

```python
# loops: sockets per process; index: this socket's place in bind order, from 0.
# generation alternates between 0 and 1 at each graceful restart.
config = EndpointConfig(secret=secret, instance_id=generation * loops + index)
```

Only endpoints alive at the same time need different numbers, so two generations are enough as long as each restart waits for the previous old process to exit.

With `instance_id` set, every connection ID the endpoint issues carries the number, and a packet for a connection the endpoint does not know goes one of three ways:

- A short header packet, or a Handshake or Retry packet, that names another instance: `Endpoint.receive_datagram()` and `UDPSocket.receive_into()` return it as a `Misrouted`. Pass it to the endpoint of `Misrouted.instance`, through a queue to its thread or a socket to its process. If that instance is known to be gone, as an old process that has exited, call `Misrouted.reset()` so its clients learn at once that the connection is lost; if it cannot be reached, drop it.
- A short header packet that names this instance: the connection is gone, and the endpoint answers with a stateless reset, within the limit of `EndpointConfig.stateless_reset`. Other long header packets are dropped.
- An Initial or 0-RTT packet: its connection ID is one the client chose, so the endpoint returns an `Incoming`, as always.

The number travels unencrypted. Every connection ID of a connection carries the same one, so an observer can tell that a connection seen from two addresses stayed at one endpoint, and can count the endpoints; it cannot tell which of that endpoint's connections a packet belongs to. Anyone can also write any number into a packet: a forged one costs a hand-over and, at the owner, at most one stateless reset within its limit.

`EndpointConfig.stateless_reset` is a token bucket, `(burst, per_second)`, for each endpoint: by default up to 100 resets at once, then one more each second. Past it, packets of unknown connections go unanswered and their clients wait for their idle timeout. A server whose restart drops many connections at once can raise `per_second`, such as `(100, 50)`.

On Linux, [`UDPSocket.steer_by_instance()`](udp.md#ngquic.udp.UDPSocket.steer_by_instance) has the kernel deliver each datagram to the socket of its instance, which saves most hand-overs. It needs `instance_id % count` to be the socket's place in the group, as in the example above. The program only knows places `0` to `count - 1`: during a graceful restart the new process's sockets join after the old ones, so new connections keep reaching the old process until its sockets close.

Endpoints in one process share one server [`TLSContext`](tls.md): each context encrypts session tickets with keys of its own, so a ticket resumes only at endpoints that share the context that issued it. Tickets do not resume in another process, so after a restart clients fall back to a full handshake.

## Connections

`Connection` and [`H3Connection`](h3.md#ngquic.h3.H3Connection) share everything in `BaseConnection`. `Connection` adds streams and DATAGRAMs for applications that use QUIC directly.

::: ngquic.BaseConnection

::: ngquic.Connection

::: ngquic.ConnectionState
    options:
      members: false

## Addresses and statistics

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
