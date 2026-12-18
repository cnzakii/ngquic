# Contributing to ngquic

Bug reports, fixes, tests, documentation, API feedback and performance
improvements are welcome. Participation is governed by the
[Code of Conduct][conduct]; report vulnerabilities as [SECURITY.md][security]
describes, not in a public issue.

[conduct]: https://github.com/cnzakii/ngquic/blob/main/CODE_OF_CONDUCT.md
[security]: https://github.com/cnzakii/ngquic/blob/main/SECURITY.md

## Reporting a bug

Open an issue with:

- the versions of ngquic, its bundled libraries, Python and the platform, and
  the wheel you installed or that you built from source. This prints the
  library versions:

  ```console
  python -c "import ngquic, ngquic.h3; print(ngquic.__version__, ngquic.ngtcp2_version(), ngquic.h3.nghttp3_version(), ngquic.tls_version())"
  ```

- the smallest code that shows the problem, and what you expected instead.
  For protocol behavior, include the datagrams or the sequence of events that
  lead to it, or a qlog from `TransportConfig(qlog=...)`, and name the peer
  implementation if there is one;
- the complete traceback.

## Proposing a change

Open an issue before a pull request, for a fix as for a feature, so that the
problem and the approach are agreed before the code. A pull request without an
agreed issue may be closed.

## Development setup

Install Git, uv, CMake and a C compiler supported by CPython: Visual Studio
Build Tools on Windows, Xcode Command Line Tools on macOS, or the platform
toolchain on Linux. AWS-LC also needs NASM on `PATH` on Windows x86_64, and
the clang-cl toolset (Visual Studio's "C++ Clang tools", selected with
`CMAKE_ARGS="-T ClangCL"`) on Windows Arm64. Clone with the submodules:

```console
git clone --recurse-submodules https://github.com/cnzakii/ngquic.git
cd ngquic
uv sync --locked
uv run --locked pre-commit install
```

The build compiles AWS-LC and ngtcp2 statically into `ngquic._core` and
nghttp3 into `ngquic.h3._core`; pass
`-C cmake.define.NGQUIC_SYSTEM_AWS_LC=ON` to link a system AWS-LC instead.
Run the checks that CI runs before you push:

```console
uv run --locked pre-commit run --all-files
uv run --locked pytest
uv build
```

Ruff and ty do not read Cython: cython-lint checks it, and `uv run` rebuilds
the extensions when a Cython or C source changes, so the tests run it.

CI also runs the tests on every supported Python and platform, in Alpine for
the musllinux wheels and under AddressSanitizer and UBSan, rebuilds a wheel
from the sdist, and runs [h3spec](https://github.com/kazu-yamamoto/h3spec) and,
on pull requests, the
[QUIC interop runner](https://github.com/quic-interop/quic-interop-runner).
The interop runner is not a required check. Changes to the build or the
vendored libraries also build every release wheel.

## Design

- ngquic is a Sans-I/O QUIC library (RFC 8999, 9000, 9001, 9002, 9221, 9287,
  9368, 9369) over ngtcp2 and AWS-LC. HTTP/3 (RFC 9114, 9204, 9218, 9220,
  9297, 9412) lives in `ngquic.h3` over nghttp3, and the QUIC API stays
  usable without it. Other application protocols build on ngquic and do not
  live here.
- ngtcp2 owns connection and stream state, packet protection, loss recovery,
  congestion control, flow control windows, PMTUD, key update and path
  validation; AWS-LC owns the TLS 1.3 handshake. Do not reimplement native
  behavior in the binding without a demonstrated need.
- The binding owns what ngtcp2 leaves to its application: the endpoint
  (connection ID demultiplexing, Retry, address validation tokens, version
  negotiation, stateless reset), unacknowledged stream data, flow control
  credit, the closing and draining periods, and timers on the caller's clock.
  It also owns the Python objects, event and error translation, buffer
  lifetimes, configuration mapping, type stubs and packaging.
- Sockets, event loops, DNS, certificate storage policy and application
  timeouts stay outside: callers pass datagrams, addresses and `now` in, and
  send what comes out. The optional `ngquic.udp` makes batched UDP system
  calls on a socket the caller owns; the protocol core never depends on it.
- Dependencies point one way: `h3` builds on QUIC, optional modules build on
  the core, and neither adds modes or flags to what it builds on.
- Public API grows only for a caller who needs it. Public names follow Python
  conventions and describe QUIC, not the C binding. Configuration is frozen
  dataclasses; protocol activity is reported as events from
  `Connection.events()`, Cython `cdef class` types built in C, not callbacks.
  Times are monotonic `float` seconds on the caller's clock.
- Datagrams go to ngtcp2, which validates them; the binding validates public
  arguments and configuration once.
- An error surfaces on the object the caller holds, so the caller knows what
  failed; one connection's failure never escapes a call that serves several.
- Share a conversion or helper rather than copying it; two copies of one rule
  drift apart.
- Platform-specific code builds and runs only where it is implemented, is
  verified on that platform, and its tests skip elsewhere with a stated
  reason.
- Before 1.0, a wrong design is replaced, not kept beside its replacement.

## Native code

- Each native class keeps its declaration (`.pxd`) beside its implementation
  (`.pxi`), and its members follow the order of the `.pyi` stub. The stubs
  carry the public docstrings and stay in sync with the native code.
- Callbacks from ngtcp2, nghttp3 and AWS-LC never raise: they store the
  exception and return an error code, and the binding raises it once control
  is back with the caller.
- The libraries allocate through Python's raw allocator, so any allocation
  can fail: store a Python object where the binding owns it before handing
  its pointer to native code.
- A pointer from native code is valid only as long as its API documents; copy
  what must outlive that. Data handed to ngtcp2 stays alive until ngtcp2 is
  done with it.
- Build lists in Cython with loops, not comprehensions: Cython 3.3 releases a
  comprehension's item twice when appending it fails.
- Vendored libraries are pinned upstream releases, never edited in place.

## Specifications

Behavior follows the QUIC and HTTP/3 RFCs and the ngtcp2 contract; cite the
RFC section, ngtcp2 documentation or implementation a change relies on. RFCs,
ngtcp2 and nghttp3 documentation and their pinned source are authority.
ngtcp2's examples and mature users such as curl show how its API is meant to
be used; quinn, quiche and aioquic are observed practice, evidence about
tradeoffs rather than specification.

## Tests

- A test states one claim about a contract: a docstring, an RFC requirement
  or a lifecycle promise. Name it as its claim, assert the whole result, and
  use `pytest.raises` with a `match`. For a fix, break the code once by hand
  and confirm a test fails.
- Put a test where its claim comes from: `tests/quic` or `tests/h3` for
  documented behavior, `tests/rfc` for an RFC requirement, `tests/robustness`
  for allocation failures, error paths and cleanup. Mark an unmet RFC
  requirement as a strict `xfail` with `reason="RFC NNNN S.S: ..."`.
- Tests run on the in-memory network and virtual clock in `tests/support` and
  wait on events, never on sleeps. They import shared helpers only from
  `tests/support`, never from each other; fixtures live in `conftest.py`.
  Warnings are errors.
- A test that needs aioquic starts with `pytest.importorskip("aioquic")`.
  Allocation-failure tests need `_testcapi`, which uv-managed interpreters
  lack, so they skip there.
- Delete code that no test can reach rather than adding guards so a test
  passes. CI fails below the coverage floor, `fail_under` in
  `pyproject.toml`: the measured total rounded down, minus one point, and
  never below 90. A pull request that raises the total raises the floor; the
  floor is never lowered.

## Documentation

The site is built with Zensical from `zensical.toml`. English pages in
`docs/en` are the source; other languages mirror them page for page under
`docs/<lang>`, as [docs/translating/README.md][translating] describes. The
API reference is generated from the type stubs, and tutorial code is included
from `examples/`, which `tests/test_examples.py` runs. Build every language
into `site/` and preview it:

```console
uv run --locked --group docs python docs/build.py --strict
python -m http.server --directory site
```

[translating]: https://github.com/cnzakii/ngquic/blob/main/docs/translating/README.md

## Benchmarks

CodSpeed measures `tests/benchmarks` on every pull request against `main`.
Run them locally with:

```console
uv run --locked pytest tests/benchmarks --codspeed
```

`benchmarks/compare.py` runs ngquic against aioquic in memory on a virtual
clock, so the numbers are protocol work on one core; its module docstring
lists the terms both libraries are held to. With `--readme` it rewrites the
README's tables between `<!-- benchmark:start -->` and
`<!-- benchmark:end -->`, which are never edited by hand. Run it on a
committed checkout on an otherwise idle machine:

```console
uv run --locked --group compare python benchmarks/compare.py --readme
```

A pull request that claims a performance change includes before and after
measurements.

## Pull requests

A pull request does one thing and fills in the pull request template. A
contract changes in one pull request: its runtime code, exports, type stub
and docstrings, tests, documentation, and an entry under `## [Unreleased]` in
CHANGELOG.md for anything a user would notice, a line or two each. It is
merged once CI passes and a maintainer approves it. Releases are described in
[RELEASING.md][releasing]. By contributing, you agree that your contribution
is licensed under the project's [MIT License][license].

[releasing]: https://github.com/cnzakii/ngquic/blob/main/RELEASING.md
[license]: https://github.com/cnzakii/ngquic/blob/main/LICENSE
