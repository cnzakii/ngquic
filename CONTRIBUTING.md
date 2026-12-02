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
`-C cmake.define.EMBERLYN_SYSTEM_AWS_LC=ON` to link a system AWS-LC instead.

Run the checks that CI runs before you push:

```console
uv run --locked pre-commit run --all-files
uv run --locked pytest
uv build
```

CI also runs the tests on every supported Python and platform, in Alpine for
the musllinux wheels and under AddressSanitizer and UBSan, rebuilds a wheel
from the sdist, and runs [h3spec](https://github.com/kazu-yamamoto/h3spec) and,
on pull requests, the
[QUIC interop runner](https://github.com/quic-interop/quic-interop-runner).
The interop runner is not a required check. Changes to the build or the
vendored libraries also build every release wheel.

## Code and tests

- Behavior follows the QUIC and HTTP/3 RFCs and the ngtcp2 contract; cite the
  RFC section, ngtcp2 documentation or implementation a change relies on.
  The library is Sans-I/O: callers pass datagrams and time in. Datagrams go
  to ngtcp2, which validates them; the binding validates public arguments
  and configuration once.
- Public names follow Python conventions and describe QUIC, not the C
  binding. Protocol activity is reported as events from
  `Connection.events()`, not callbacks. The type stubs (`.pyi`) carry the
  public docstrings and stay in sync with the native code.
- Ruff, ty and cython-lint check the code; warnings are errors in tests.
- A test states one claim about a contract: a docstring, an RFC requirement
  or a lifecycle promise. Tests run on the in-memory network and virtual
  clock in `tests/support` and wait on events, never on sleeps. Put a test
  where its claim comes from: `tests/quic` or `tests/h3` for documented
  behavior, `tests/rfc` for an RFC requirement.
- Delete code that no test can reach rather than adding guards so a test
  passes. CI fails below the coverage floor, `fail_under` in
  `pyproject.toml`: the measured total rounded down, minus one point, and
  never below 90. A pull request that raises the total raises the floor; the
  floor is never lowered.
- Before 1.0, a wrong design is replaced, not kept beside its replacement.

## Documentation

The site is built with Zensical from `zensical.toml`. English pages in
`docs/en` are the source; other languages mirror them page for page under
`docs/<lang>`, as [docs/translating/README.md][translating] describes. The API reference is generated from the type stubs, and tutorial
code is included from `examples/`, which `tests/test_examples.py` runs. Build
every language into `site/` and preview it:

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

A pull request does one thing, fills in the pull request template, and
includes:

- tests for the change;
- updated type stubs, docstrings and documentation where the change shows;
- an entry under `## [Unreleased]` in CHANGELOG.md for anything a user would
  notice.

It is merged once CI passes and a maintainer approves it. By contributing, you
agree that your contribution is licensed under the project's
[MIT License][license].

[license]: https://github.com/cnzakii/ngquic/blob/main/LICENSE

## Releases

Maintainers release from `main`. A release pull request sets `__version__` in
`src/ngquic/_version.py`, refreshes the benchmark results, and moves the
changelog entries under a dated `## [X.Y.Z]` section that records the vendored
ngtcp2, nghttp3 and AWS-LC versions. That section opens the GitHub release
notes, so write it for users; preview them with:

```console
python3 .github/scripts/release_notes.py X.Y.Z
```

After the pull request merges, tag the merge commit:

```console
git tag -a vX.Y.Z -m "vX.Y.Z"
git push origin vX.Y.Z
```

The tag must match the version and be on `main`. The release builds wheels
for 64-bit CPython on Linux (manylinux and musllinux), macOS and Windows, each
on x86_64 and Arm64, publishes them to PyPI and creates the GitHub release.
Before 1.0, the minor version rises for new or incompatible behavior and the
patch version for fixes.
