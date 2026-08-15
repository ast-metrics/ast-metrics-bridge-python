# Contributing

Thanks for taking the time. This package is small on purpose, so contributing
to it is mostly a matter of running `make check` before you push.

## Getting started

```bash
git clone https://github.com/ast-metrics/ast-metrics-bridge-python
cd ast-metrics-bridge-python
make check
```

There is nothing to install: the package has no dependency, and the suite
runs on `unittest`, from the standard library
(`python3 -m unittest discover -s tests`).

## Making a change

- Branch off `main`, one topic per pull request.
- Add a test in `tests/test_*.py`. Files matching that pattern are picked up
  automatically by `unittest discover`.
- Run `make check`. CI runs the same target on Linux, macOS and Windows, on
  Python 3.8 and 3.13.
- Write commit messages in the imperative: "handle a missing binary", not
  "handled" or "fixes".

## Three constraints worth knowing

**No dependency, ever.** This package is installed by other people's
projects, often in CI, sometimes behind a proxy. Every dependency is one more
thing that can break an install that has nothing to do with metrics. The
download (proxies included, `urllib` reads `HTTP_PROXY` on its own) and the
tests are all written against the standard library, and `pyproject.toml` declares Python 3.8 as the floor.

**The command line is passed through untouched.** The analyzer owns its
arguments, its help and its exit codes. If you feel like rewriting an
argument here, the change probably belongs in the analyzer instead.

**A broken binary must never reach the cache.** Downloads land on a
temporary file, are checked against a minimum size, then renamed. A
truncated download, an HTML error page from a proxy or a 404 body would
otherwise be cached forever and fail on every later run.

## Where things live

| Path | What |
| --- | --- |
| `src/ast_metrics/cli.py` | The entry point installed as `ast-metrics` |
| `src/ast_metrics/binary.py` | Resolving, downloading and caching the analyzer |
| `src/ast_metrics/download.py` | HTTP, redirects and proxy support, on the standard library |
| `src/ast_metrics/platforms.py` | Mapping `sys.platform` / `platform.machine()` to the release asset names |
| `src/ast_metrics/runner.py` | Running the binary, forwarding signals and the exit code |
| `src/ast_metrics/version.py` | The pinned analyzer version, rewritten by the release pipeline |
| `tests/` | The suite, on `unittest` |
| `.pre-commit-hooks.yaml` | The `ast-metrics` hook definition for the [pre-commit](https://pre-commit.com) framework |

Analyzer bugs (the metrics themselves, the reports, the rulesets) belong in
[ast-metrics/ast-metrics](https://github.com/ast-metrics/ast-metrics). This
repository is only the Python bridge: installing the binary and running it.

## Releasing

Nothing to do by hand. The `distribute` workflow of the analyzer, on every
release, rewrites `PINNED_VERSION` in `src/ast_metrics/version.py` and the
`version` field of `pyproject.toml`, commits, and tags this repository. The
tag triggers `.github/workflows/publish.yml`, which publishes to PyPI. Both
repositories therefore stay on the same version number, which is what makes
`ast-metrics==0.41.1` a promise about the analyzer and not just about the
wrapper.

There is no PyPI token to look for: the project declares this repository,
this workflow file and the `pypi` environment as its trusted publisher, so the run authenticates over
OIDC. Renaming `publish.yml`, or moving the repository, therefore breaks
publishing until the trusted publisher is updated on pypi.org.

## Reporting a bug

Include the output of `ast-metrics version`, your Python version, your
platform, and the exact command line you ran. If the download is what fails,
the full stderr output is the useful part.

By contributing, you agree that your work is released under the
[MIT license](LICENSE).
