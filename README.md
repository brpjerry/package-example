# Arch packaging reference

A runnable reference showing how to package and release an Arch Linux
application on GitHub using the shared
[`brpjerry/workflows`](https://github.com/brpjerry/workflows)
reusable GitHub Actions workflows and tooling.

Copy this flow when adding Arch packaging and standardized releases to a GitHub
repository. The demo installs `package-example`, a Python command that prints a
greeting; the packaging and release machinery itself is language-agnostic.

```sh
package-example --name 'Arch user'
# Hello, Arch user!
```

## Ask for an application to be packaged

Use this request, filling in the application and source:

> Package APP from SOURCE using https://github.com/brpjerry/package-example.git
> as the reference. Consume the shared brpjerry/workflows reusable workflows
> (pinned by full commit SHA), follow the adaptation guide, preserve its build,
> check, and release safeguards, add meaningful application and
> installed-package tests, and set up `.github/workflows/ci.yml` and
> `.github/workflows/release.yml`. Ask about unresolved source/version,
> licensing, architecture, or service behavior decisions before implementing.

Start with [the adaptation guide](docs/adapting.md). This demo packages one
`any`-arch release package using `source-mode: archive` and a plain `VERSION`
file; `brpjerry/workflows` also supports `x86_64` compiled packages,
`Cargo.toml` / `pyproject.toml` / `CMakeLists.txt` / `package.json` /
`tauri.conf.json` manifests, `prepare` and `git-local` source modes, split
packages via composite actions, and cross-platform releases.

## Layout

| Path | Purpose |
| --- | --- |
| `VERSION` | Primary version file checked for sync against `packaging/arch/PKGBUILD` and release tags (replace with `Cargo.toml`, `pyproject.toml`, `CMakeLists.txt`, `package.json`, etc.) |
| `packaging/arch/PKGBUILD` | Standard Arch PKGBUILD (`source=('source.tar')` + `sha256sums=('SKIP')` filled in by `arch-package.yml`) |
| `packaging/arch/check.sh` | Unprivileged functional tests run as `tester` from `/tmp` in the clean validation container |
| `.github/workflows/ci.yml` | Thin CI caller running unit tests and `brpjerry/workflows` `arch-package.yml` pinned by commit SHA |
| `.github/workflows/release.yml` | Thin tag/dispatch release workflow chaining `release-preflight.yml`, `ci.yml`, and `release-publish.yml` |
| `.github/dependabot.yml` | Weekly pull requests for newer versions of the actions the workflows use; `brpjerry/workflows` pins are [updated by hand](docs/adapting.md#keep-the-pins-up-to-date) |
| `release-notes/v0.1.0.md` | Optional per-tag release notes automatically picked up by `release-preflight.yml` |
| `tests/test_app.py` | Application unit tests reused in CI, build `check()`, and against the installed binary in `check.sh` |

## Flow

All shared packaging, validation, preflight, and release safeguards live once in
`brpjerry/workflows`:

1. **Version sync & preflight:** On every PR and push, `preflight.py --check-sync`
   verifies that the project's version manifest(s) and static `PKGBUILD` agree.
   On release tags (`vX.Y.Z`, Arch rebuild `vX.Y.Z-N` with `N >= 2`, or
   prerelease `vX.Y.Z-rc.1`), `release-preflight.yml` checks out the exact
   tagged commit, validates tag/version alignment, locates optional
   `release-notes/<tag>.md`, and computes `skip-ci`.
   - Major releases (`vX.0.0`), prereleases, and manual dispatches with
     `run-ci: true` run full CI (`test` + `makepkg check()` + `arch-check`).
   - Minor/patch releases (`v0.Y.Z`, `vX.Y.Z` with `Y`/`Z` > 0) and Arch
     rebuilds (`vX.Y.Z-N`) set `skip-ci=true`, skipping non-packaging tests and
     passing `--nocheck` to `makepkg` while still running clean-container
     `arch-check`. Preflight gates every `skip-ci=true` release on a completed
     green `.github/workflows/ci.yml` run for the tagged commit or the merged PR
     that produced it (excluding `workflow_call` runs and failing immediately on
     a failed direct run).
2. **Build container:** Exports committed `HEAD` cleanly (`source-mode: archive`,
   `prepare`, or `git-local`) without `.git` credentials or dirty files, injects
   deterministic `.source-revision`, substitutes `source.tar`'s SHA-256 into
   `PKGBUILD`, stamps release `pkgver`/`pkgrel` when supplied, and builds as an
   unprivileged user inside `docker.io/library/archlinux:base`.
3. **Clean install check:** Installs only the built `.pkg.tar.zst` and its
   declared runtime `depends` into a **fresh** `docker.io/library/archlinux:base`
   container with zero workspace leakage. Verifies `.PKGINFO` license metadata,
   `pacman -Qkk`, `/usr/share/doc/<pkgname>/source-revision`, and runs
   `packaging/arch/check.sh` as unprivileged `tester` from `/tmp` **before**
   installing verification tools (`namcap`, `desktop-file-utils`, `systemd`).
   Then runs `namcap`, `desktop-file-validate`, and `systemd-analyze verify`
   (asserting no unit was auto-enabled).
4. **Verified GitHub Release publication:** Downloads `release-*` artifacts,
   rejects stray `*-debug-*.pkg.tar.zst` packages, generates one unified sorted
   `SHA256SUMS` ending with `# commit: <commit>`, verifies the remote tag ref
   resolves to `commit`, uploads to a draft release, verifies every uploaded
   asset's SHA-256 digest before flipping `draft=false`, and sets
   `mark-latest: false` on Arch-only rebuild tags.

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

## GitHub setup and manual releases

Repository setup checklist for a new package repository:

- Enable GitHub Actions and keep default `GITHUB_TOKEN` permissions read-only
  (the workflows scope `actions: read` / `pull-requests: read` strictly to
  `preflight` and `contents: write` strictly to `publish`).
- Prefer **squash merges** on PRs against `main` so commits stay atomic and
  easy to tag.
- Pin every `brpjerry/workflows` reference across `.github/workflows/ci.yml` and
  `.github/workflows/release.yml` to the same 40-character commit SHA.
- Copy `.github/dependabot.yml`, and check that **Dependabot Updates** runs appear
  in the **Actions** tab after it is merged. It does not update the
  `brpjerry/workflows` pins; see
  [Keep the pins up to date](docs/adapting.md#keep-the-pins-up-to-date).
- Do not push directly to `main`; open a PR and wait for `.github/workflows/ci.yml`
  to pass before merging and tagging. Enforce this with a branch ruleset under
  **Settings > Rules > Rulesets > New ruleset > New branch ruleset**: set
  enforcement to **Active**, target the default branch, and turn on **Restrict
  deletions**, **Block force pushes**, **Require a pull request before merging**
  (0 approvals if you work alone) and **Require status checks to pass** with
  every check that CI shows on a PR (here `Unit tests` and
  `arch-package / Arch package`).
- Protect release tags with a tag ruleset (**New ruleset > New tag ruleset**):
  set enforcement to **Active**, target the pattern `v*`, and turn on **Restrict
  updates**, **Restrict deletions** and **Block force pushes**. A tag that was
  pushed can then not be moved to another commit, and new tags can still be
  pushed. Leave **Restrict creations** off, or you cannot release.

To run or re-run a release manually (optionally forcing full CI and `check()`):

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

The demo installs no service and writes no user configuration.

See [docs/adapting.md](docs/adapting.md) and
[`brpjerry/workflows/README.md`](https://github.com/brpjerry/workflows/blob/main/README.md)
for adapting this template to a new repository.

The reference scripts and demo are licensed under WTFPL v2; see
[LICENSE](LICENSE). Real applications and bundled dependencies must retain
their own correct license metadata and notices when adapting this template.
