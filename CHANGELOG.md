# Changelog

User-visible changes to ngquic are recorded here.

## [Unreleased]

## [0.3.1] - 2026-12-20

Built on ngtcp2 1.27.0, nghttp3 1.20.0 and AWS-LC 5.18.0. No API changes;
code that parses qlog output needs the new event names.

### Changed

- qlog follows the newer qlog draft: events are named `quic:packet_sent` and
  so on, where they were `transport:packet_sent`.
- A header section larger than `H3Config.max_field_section_size` resets its
  stream with `H3_EXCESSIVE_LOAD` instead of closing the connection.

### Fixed

- An HTTP/3 response still blocked on QPACK is no longer lost when its
  stream closes under packet loss (nghttp3 1.20.0).
- Certificate verification paths that could accept a certificate now reject
  it (AWS-LC 5.18.0).
- A GOAWAY or MAX_PUSH_ID frame with bytes after its ID, a decreasing
  MAX_PUSH_ID, and an invalid Priority parameter beside a valid one are now
  handled as RFC 9114 and RFC 9218 require.

## [0.3.0] - 2026-12-12

Built on ngtcp2 1.26.0, nghttp3 1.19.0 and AWS-LC 5.15.0, as 0.2.1. To
upgrade, replace `stateless_reset=False` with `None`, and configure a
`TLSContext` before its first connection.

### Added

- `EndpointConfig.instance_id` and `Misrouted`: endpoints sharing an address
  and `secret` pass on each other's packets instead of resetting them.
- `UDPSocket.steer_by_instance()` (Linux) steers each datagram to its
  instance's socket.

### Changed

- `EndpointConfig.stateless_reset` is a `(burst, per_second)` limit, default
  `(100, 1)`, or `None`; replace `False` with `None`.
- A `TLSContext` a connection uses rejects changes with the new
  `TLSContextInUseError`, so threads can share it.
- Docstrings moved to the type stubs: editors show them, and `help()` on
  compiled objects shows signatures only.
- CMake options renamed to `NGQUIC_SYSTEM_AWS_LC` and `NGQUIC_COVERAGE`
  (were `EMBERLYN_*`).

## [0.2.1] - 2026-11-28

Built on ngtcp2 1.26.0, nghttp3 1.19.0 and AWS-LC 5.15.0, as 0.2.0.

### Fixed

- With `gso=True`, packets are no longer padded to the path MTU, which sent
  a 100-byte response as 1444 bytes; a train ends at a short packet instead.
- The Windows wheels' stubs no longer declare `ngquic.udp`, which is built
  only on Linux and macOS.

## [0.2.0] - 2026-11-27

Built on ngtcp2 1.26.0, nghttp3 1.19.0 and AWS-LC 5.15.0, as 0.1.0.

### Added

- `PathDegrading` and `PathRecovered`: a client learns when data in flight
  goes unacknowledged for `TransportConfig.path_degrading_ptos` probe
  timeouts (default 4, as in Google quiche), and when that ends.
- `ngquic.udp.UDPSocket` (Linux and macOS): batched UDP I/O with GSO, GRO
  and `recvmmsg` on a socket the caller owns; `receive_into()` feeds an
  `Endpoint` directly.

### Changed

- A protocol callback failing in `receive_datagram()` drops only its
  connection, whose next `events()` raises the `InternalError`; a qlog
  writer failing on the final notice goes to `sys.unraisablehook`.
- `Endpoint`, `connect()`, `migrate()` and `receive_datagram()` reject a
  local address with port 0: pass `sock.getsockname()`.
- `connect()` and `migrate()` reject a wildcard local address such as
  `0.0.0.0` or `::`, which ngtcp2 dropped as an unknown path: connect the
  socket and pass `sock.getsockname()`.

### Fixed

- A client whose restart after Version Negotiation failed is closed, rather
  than left half released, where its next call could crash.
- An allocation failure while native code built a list could crash the
  process (cython/cython#8162).

## [0.1.0] - 2026-11-23

### Added

- QUIC version 1 and 2 over ngtcp2 and AWS-LC: streams, unreliable
  datagrams, 0-RTT resumption, Retry and address validation tokens,
  stateless reset, connection migration and output batched for GSO.
- HTTP/3 over nghttp3 in `ngquic.h3`: QPACK, priorities, extended CONNECT
  and HTTP datagrams.
