# Adapting the reference

Copy these files from this repository when adding standard Arch Linux packaging,
CI, and releases to a `brpjerry/*` GitHub repository:

1. **Version manifest (`VERSION` or your project's native manifest)** —
   `brpjerry/workflows` auto-detects `Cargo.toml`, `pyproject.toml`,
   `CMakeLists.txt`, `package.json`, `tauri.conf.json`, `PKGBUILD`, and plain
   text version files. Use `extra-version-files` when a repo keeps versions in
   more than one file.
2. **`packaging/arch/PKGBUILD`** — standard `prepare()`, `build()`, `check()`,
   and `package()` functions with `options=('!debug')`, `source=('source.tar')`,
   and `sha256sums=('SKIP')` as the first entry (for `source-mode: archive`),
   installing `.source-revision` to `/usr/share/doc/$pkgname/source-revision`.
3. **`packaging/arch/check.sh`** — offline functional smoke checks run as
   unprivileged `tester` from `/tmp` **before** verification tools (`namcap`,
   etc.) are installed. Pass `check-script: none` if a package has no custom
   smoke script.
4. **`.github/workflows/ci.yml`** — pin `brpjerry/workflows` to a full
   40-character commit SHA, guard non-packaging test/lint jobs with
   `if: ${{ !inputs.skip-ci }}`, and pass `nocheck: ${{ inputs.skip-ci == true }}`
   to `arch-package.yml` (or `actions/arch-build`).
5. **`.github/workflows/release.yml`** — pin `release-preflight.yml` and
   `release-publish.yml` to the same 40-character commit SHA. Scope
   `actions: read` and `pull-requests: read` to the `preflight` job so the
   prior-CI gate can inspect `.github/workflows/ci.yml` and merged PR runs, and
   scope `contents: write` to `publish`.

## Source modes

- **`source-mode: archive` (default, used here):** exports committed `HEAD` via
  `git archive`, injects deterministic `.source-revision`, replaces the first
  `'SKIP'` in `sha256sums`, and stamps `pkgver`/`pkgrel` when supplied.
- **`source-mode: prepare`:** mounts the exported repo at `/repo:ro` and runs
  `prepare-cmd` inside the Arch container (useful when generating `PKGBUILD`
  from `PKGBUILD.in` or staging Git LFS assets).
- **`source-mode: git-local`:** mounts a credential-free local git clone at
  `/repo:ro` and sets `_source=git+file:///repo` and `_ref=commit=<HEAD>`
  (useful when `PKGBUILD` builds from a git checkout with submodules).

## Optional files and inputs

- **`release-notes/<tag>.md`:** automatically attached by `release-preflight.yml`
  when present; set `require-notes: true` to fail preflight if release notes are
  missing or empty.
- **`packaging/arch/namcap-ignore.txt`:** extended regexes matching explicitly
  ignored `namcap` diagnostic lines (auto-detected at that default path).
- **`packaging/arch/aur-depends`:** AUR-only runtime dependencies excluded from
  `makepkg --syncdeps` and passed to `pacman -U --assume-installed`.
- **Cross-platform or split-package repositories:** call
  `brpjerry/workflows/actions/arch-build` and `actions/arch-check` directly when
  a job must verify multiple package combinations, set `reject-arch-only: true`
  for non-Arch repos, or set `draft-only: true` on `release-publish.yml` to
  leave a verified draft release for manual publication.

## Releasing

1. Bump the version in your manifest and `packaging/arch/PKGBUILD` (and add
   `release-notes/vX.Y.Z.md` if used), open a PR, and wait for CI to pass.
2. Merge the PR and tag the merged commit:
   - Regular release: `git tag -a vX.Y.Z -m "vX.Y.Z" && git push origin vX.Y.Z`
   - Arch packaging rebuild: `git tag -a vX.Y.Z-2 -m "vX.Y.Z-2" && git push origin vX.Y.Z-2`
   - Prerelease: `git tag -a vX.Y.Z-rc.1 -m "vX.Y.Z-rc.1" && git push origin vX.Y.Z-rc.1`
3. Minor, patch, and Arch rebuild tags verify that `.github/workflows/ci.yml`
   already passed on the tagged commit or its merged PR, then build and verify
   the package with `--nocheck` before publishing. Dispatch `release.yml` with
   `-f run-ci=true` whenever you want to force full CI and `makepkg check()`.

See the full input/output reference in
[`brpjerry/workflows/README.md`](https://github.com/brpjerry/workflows/blob/main/README.md).
