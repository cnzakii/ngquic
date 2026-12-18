# Releasing

This applies only to maintainers preparing and publishing a release.

## Versions

The version is `__version__` in `src/ngquic/_version.py`. Before 1.0, the
minor version rises for new or incompatible behavior and the patch version
for fixes.

## Prepare

Release from `main`, in a release pull request that:

1. sets `__version__`;
2. refreshes the README benchmark results with `benchmarks/compare.py
   --readme`, as [CONTRIBUTING.md](CONTRIBUTING.md#benchmarks) describes;
3. moves the `## [Unreleased]` changelog entries under a
   `## [X.Y.Z] - YYYY-MM-DD` section, with the UTC date, that records the
   vendored ngtcp2, nghttp3 and AWS-LC versions, and keeps an empty
   `## [Unreleased]` section for later changes.

That changelog section opens the GitHub release notes, so write it for users;
preview them with:

```console
python3 .github/scripts/release_notes.py X.Y.Z
```

## Publish

After the pull request merges, tag the merge commit:

```console
git tag -a vX.Y.Z -m "vX.Y.Z"
git push origin vX.Y.Z
```

The **Release** workflow (`.github/workflows/release.yml`) checks that the
tag matches the version, is on `main`, and has a changelog section. It builds
and tests wheels for 64-bit CPython on Linux (manylinux and musllinux), macOS
and Windows, each on x86_64 and Arm64, and the sdist, publishes them to PyPI,
and creates the GitHub release.

Publishing uses PyPI Trusted Publishing from the `release` environment, so no
token is stored; renaming the workflow file or the environment breaks
publishing until PyPI is updated.
