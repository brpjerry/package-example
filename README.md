# Arch packaging reference

A runnable reference showing how to package and release an Arch Linux
application on GitHub using the shared
[`brpjerry/workflows`](https://github.com/brpjerry/workflows)
reusable GitHub Actions workflows and tooling.

The demo installs `package-example`, a Python command that prints a greeting;
the packaging and release machinery itself is language-agnostic.

```sh
package-example --name 'Arch user'
# Hello, Arch user!
```

## Layout

| Path | Purpose |
| --- | --- |
| `VERSION` | Primary version file checked for sync against `packaging/arch/PKGBUILD` and release tags (replace with `Cargo.toml`, `pyproject.toml`, `CMakeLists.txt`, `package.json`, etc.) |
| `packaging/arch/PKGBUILD` | Standard Arch PKGBUILD (`source=('source.tar')` + `sha256sums=('SKIP')` filled in by `arch-package.yml`) |
| `packaging/arch/check.sh` | Unprivileged functional tests run as `tester` from `/tmp` in the clean validation container |
| `.github/workflows/ci.yml` | Thin CI caller running unit tests and `brpjerry/workflows` `arch-package.yml` pinned by commit SHA |
| `.github/workflows/release.yml` | Thin tag/dispatch release workflow chaining `release-preflight.yml`, `ci.yml`, and `release-publish.yml` |
| `release-notes/v0.1.0.md` | Optional per-tag release notes automatically picked up by `release-preflight.yml` |
| `tests/test_app.py` | Application unit tests reused in CI, build `check()`, and against the installed binary in `check.sh` |

## Local build and checks

Run the unit tests, lint `check.sh`, and verify version sync, packaging, and
clean-container installation using a local checkout of
[`brpjerry/workflows`](https://github.com/brpjerry/workflows) (set
`CONTAINER_ENGINE=podman` to use Podman instead of Docker; `arch_build.sh`
requires a clean git working tree):

```sh
python3 -m unittest discover -s tests -v
shellcheck packaging/arch/check.sh
python3 ../workflows/scripts/preflight.py --check-sync \
  --manifest-path VERSION --pkgbuild-path packaging/arch/PKGBUILD
../workflows/scripts/arch_build.sh --snapshot-only
rm -rf dist && ../workflows/scripts/arch_build.sh
CHECK_SOURCE_REVISION=true ../workflows/scripts/arch_check.sh
```

All shared policy checks (version-sync and tag validation, deterministic
`source.tar` staging, clean `archlinux:base` `pacman -U` + `pacman -Qkk`, SPDX
license validation, `source-revision`, `namcap`, desktop/systemd validation,
and digest-verified GitHub Release publication) live once in
`brpjerry/workflows`.

## GitHub Actions CI and releases

### `.github/workflows/ci.yml`
Runs on `pull_request`, `push` to `main`, `workflow_dispatch`, and via
`workflow_call` from `release.yml`:
- **`test`:** runs `tests/test_app.py` (skipped when `release.yml` passes `skip-ci: true`).
- **`arch-package`:** verifies `VERSION` matches `packaging/arch/PKGBUILD`, lints
  `packaging/arch/check.sh` with `shellcheck`, builds the package in a clean
  `archlinux:base` container, installs and verifies it in a fresh container
  (`pacman -Qkk`, license, `source-revision`, `check.sh` as `tester` from
  `/tmp`, `namcap`), and uploads the `.pkg.tar.zst` artifact.

### `.github/workflows/release.yml`
Runs on pushing a tag (`vX.Y.Z`, Arch rebuild `vX.Y.Z-N` with `N >= 2`, or
prerelease `vX.Y.Z-rc.1`) or via manual `workflow_dispatch`:
- **`preflight`:** checks out the tagged commit, validates the tag against
  `VERSION` and `packaging/arch/PKGBUILD`, locates `release-notes/<tag>.md` if
  present, and computes `skip-ci`.
  - Major releases (`vX.0.0`), prereleases, and manual dispatches with
    `run-ci: true` run full CI (`test` + `makepkg check()` + `arch-check`).
  - Minor/patch releases (`v0.Y.Z`, `vX.Y.Z` with `Y`/`Z` > 0) and Arch
    rebuilds (`vX.Y.Z-N`) set `skip-ci=true`, skipping `test` and passing
    `--nocheck` to `makepkg` while still running `arch-check` (`pacman -Qkk`,
    `check.sh`, `namcap`). Preflight gates every `skip-ci=true` release on a
    completed green `.github/workflows/ci.yml` run for the tagged commit or the
    merged PR that produced it.
- **`ci`:** calls `./.github/workflows/ci.yml` in `release-mode: true` with the
  validated `commit`, `pkgver`, `pkgrel`, and `skip-ci`.
- **`publish`:** stages the release artifacts and unified `SHA256SUMS` onto a
  draft GitHub Release, verifies every uploaded asset's SHA-256 digest and the
  remote tag ref, and publishes (setting `mark-latest: false` on Arch-only
  rebuild tags).

To run or re-run a release manually (optionally forcing full CI):

```sh
gh workflow run release.yml --ref v0.1.0 -f tag=v0.1.0
gh workflow run release.yml --ref v0.1.0 -f tag=v0.1.0 -f run-ci=true
```

## Install a release

Download the `.pkg.tar.zst` package and `SHA256SUMS` from GitHub Releases,
verify the checksum, and install:

```sh
sha256sum --ignore-missing -c SHA256SUMS
sudo pacman -U package-example-*.pkg.tar.zst
package-example --name 'Arch user'
```

See [docs/adapting.md](docs/adapting.md) and
[`brpjerry/workflows/README.md`](https://github.com/brpjerry/workflows/blob/main/README.md)
for adapting this template to a new repository.

Licensed under WTFPL v2; see [LICENSE](LICENSE).
