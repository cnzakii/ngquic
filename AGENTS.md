# ngquic Agent Guide

This file is an entry point. [CONTRIBUTING.md](CONTRIBUTING.md) is the guide
for every change: read its Design, Native code, Specifications, Tests, and
Pull requests sections before editing, and its Benchmarks section before
optimizing. [RELEASING.md](RELEASING.md) covers releases.

`ngquic` is a Sans-I/O QUIC and HTTP/3 library for Python: Cython bindings
over ngtcp2 and AWS-LC in `src/ngquic`, and over nghttp3 in `src/ngquic/h3`,
with each native class in a `.pxd`/`.pxi` pair under `_quic` or `_h3`. The
libraries are pinned submodules in `vendor/`. Tests run on the in-memory
network in `tests/support`; `docs/en` is the documentation source and
`examples/` its tutorial code.

## Rules for agents

- Ask before adding public API or a dependency, changing protocol behavior,
  or making a substantial design change; bring the RFC section and what
  ngtcp2, its examples, or curl do.
- Never loosen an assertion, delete a test, or lower the coverage floor to
  make a check pass; an unmet RFC requirement is a strict `xfail`.
- Iterate with `uv run --locked pytest tests/<area>`, which rebuilds the
  extensions after a Cython change, then run
  `uv run --locked pre-commit run --all-files` and `uv run --locked pytest`.
