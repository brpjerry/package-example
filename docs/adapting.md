# Adapting the reference

## Decide the package contract

Before implementing, establish:
- Upstream source (in-repo application vs. separate upstream tarball/git mirror) and license
- Desired package and command names, plus `arch` (`any` or `x86_64`, single or split package)
- Primary version manifest (`Cargo.toml`, `pyproject.toml`, `CMakeLists.txt`,
  `package.json`, `tauri.conf.json`, `PKGBUILD`, or plain `VERSION`) and any
  `extra-version-files` that must stay in sync
- Source staging mode in `arch-package.yml`:
  - `archive` (default, used here): clean `git archive` tarball `source.tar` with `.source-revision` and SHA-256 substitution
  - `prepare`: runs `prepare-cmd` inside the Arch container (e.g., generating `PKGBUILD` from `PKGBUILD.in` or materializing Git LFS assets)
  - `git-local`: mounts a credential-free local git clone at `/repo:ro` (e.g., repos whose `PKGBUILD` `prepare()` fetches git submodules)
- Runtime dependencies, optional services/desktop entries (prefer Wayland-native desktop integration), release notes policy (`require-notes`), and expected installed behavior

Ask about unresolved source/version, licensing, architecture, or service behavior
decisions before implementing.

The demo uses a minimal Python script so the packaging mechanics stay obvious.
Replace it with the real application; do not add a Python runtime dependency to
applications that do not need one.

## Change application-specific files

Copy these files from this repository when adding standard Arch packaging, CI,
and releases to a `brpjerry/*` GitHub repository:

| File | What to change |
| --- | --- |
| `VERSION` (or native manifest) | Use your repo's real version manifest (`Cargo.toml`, `pyproject.toml`, `CMakeLists.txt`, `package.json`, etc.) |
| `packaging/arch/PKGBUILD` | Name, version, description, URL, SPDX license, `depends`/`makedepends`/`checkdepends`, `options=('!debug')`, build/check/package commands installing `.source-revision` to `/usr/share/doc/$pkgname/source-revision` |
| `packaging/arch/check.sh` | Offline functional smoke tests run as unprivileged `tester` from `/tmp` **before** verification tools (`namcap`, etc.) are installed (or set `check-script: none`) |
| `.github/workflows/ci.yml` | Pin `brpjerry/workflows` to a full 40-character SHA; guard non-packaging test/lint jobs with `if: ${{ !inputs.skip-ci }}`; pass `nocheck: ${{ inputs.skip-ci == true }}` to `arch-package.yml` (or `actions/arch-build`) |
| `.github/workflows/release.yml` | Pin `release-preflight.yml` and `release-publish.yml` to the same 40-character SHA; keep `actions: read` / `pull-requests: read` scoped to `preflight` and `contents: write` scoped to `publish`; set `manifest-path`, `pkgbuild-path`, `title`, and optional `require-notes` / `reject-arch-only` / `draft-only` |
| `.github/dependabot.yml` | Nothing for GitHub Actions; add an entry for each package manager the application uses (`cargo`, `pip`, `npm`, ...) |
| `release-notes/vX.Y.Z.md` | Optional per-tag release notes (or omit and let `release-publish.yml` auto-generate notes) |
| `tests/` | Meaningful application tests; reuse against the installed executable where practical |
| `README.md`, `LICENSE` | Real application usage, install/activation/migration notes, and actual license |

Optional files and layouts:
- `packaging/arch/namcap-ignore.txt` for explicitly ignored `namcap` diagnostic regexes (auto-detected at that default path).
- `packaging/arch/aur-depends` for AUR-only runtime dependencies excluded from `makepkg --syncdeps` and passed to `pacman -U --assume-installed`.
- **Cross-platform or split-package repos:** call `brpjerry/workflows/actions/arch-build` and `actions/arch-check` directly when a single job must build and verify multiple package combinations, or combine Arch jobs with Windows/Android build jobs uploading `release-*` artifacts. If `release.yml` skips a top-level `ci` job that `package` depends on, guard both `package` and `publish` with explicit `!cancelled() && ...` `if:` conditions to avoid GitHub Actions' implicit transitive-skip behavior.

Search for leftover template names before committing:

```sh
rg -n 'package-example' . .github
```

Do not transplant the demo's tests or WTFPL license onto a real application.

## Keep the pins up to date

Dependabot opens a weekly PR when an action with version tags, such as
`actions/checkout`, has a newer release. It proposes nothing for
`brpjerry/workflows`: that repository has no version tags, and Dependabot only
moves a commit pin when the action's repository has at least one. Updates to it
reach your repository only when you move the pins yourself:

```sh
old=$(grep -rhoE 'brpjerry/workflows/[^@]+@[0-9a-f]{40}' .github/workflows | sed 's/.*@//' | sort -u)
new=$(gh api repos/brpjerry/workflows/commits/main --jq .sha)
echo "https://github.com/brpjerry/workflows/compare/$old...$new"
sed -i -E "s#(brpjerry/workflows/[^@]+@)[0-9a-f]{40}#\\1$new#" .github/workflows/*.yml
```

Read the comparison for changed inputs or permissions, then open a PR and wait
for CI. CI does not run `release-preflight.yml` or `release-publish.yml`, so
check changes to those two with extra care before the next release.

## Build system examples

Use standard `PKGBUILD` `prepare()`, `build()`, `check()`, and `package()`
functions. Only `package()` writes under `$pkgdir`; never install into the
container host filesystem from `build()`.

- **Rust:** Declare `cargo` and required native libraries in `makedepends`. In
  `prepare()`, run `cargo fetch --locked --target "$CARCH-unknown-linux-gnu"`.
  Use a committed `Cargo.lock`, `CARGO_TARGET_DIR=target`, `--remap-path-prefix`
  in `RUSTFLAGS`, and `cargo build --frozen --release` /
  `cargo test --frozen --release`. Collect notices for statically linked crate
  dependencies into `/usr/share/licenses/$pkgname/dependencies`.
- **C/C++:** Declare the build system and native dependencies in `makedepends`,
  build out of tree where supported, run unit tests in `check()`, and install
  with `DESTDIR="$pkgdir"` and `/usr` prefix. If unit-test compilation is gated
  by a CMake flag (as in `apollo-hyprland`), wire `makepkg-env` to omit the
  test-build flag when `inputs.skip-ci` is `true` so minor/patch releases skip
  compiling tests as well as `check()`.
- **Python:** Use Arch's PEP 517 build tools (`python-build`, `python-installer`,
  `python-wheel`) or a private `/usr/lib/<pkgname>/` directory for multi-module
  applications; a single standard-library script like this demo needs none.

Keep test tooling in `makedepends` or `checkdepends` — never install build tools
inside `check.sh` to paper over missing runtime `depends`.

## Separate upstream sources

Keep `source=('source.tar')` and `sha256sums=('SKIP')` as the first entry (in
`archive` mode) so `arch_build.sh` can fill and verify its checksum, then append
pinned upstream release URLs and verified SHA-256 checksums afterward:

```bash
source=('source.tar')
sha256sums=('SKIP')
source+=("https://upstream.example/app/releases/app-${pkgver}.tar.gz")
sha256sums+=('REPLACE_WITH_VERIFIED_SHA256')
```

Never fetch an unpinned branch during build. When packaging a git fork with
submodules, use `source-mode: git-local` and initialize submodules in
`PKGBUILD`'s `prepare()`.

## Validate installed behavior and ship

1. In `packaging/arch/check.sh`, exercise help/version, a real offline
   operation, expected installed files, and runtime behavior as unprivileged
   user `tester` from `/tmp`. Package installation must not implicitly enable
   services, modify user state, restart a desktop session, or touch hardware;
   document explicit activation and migration steps in `README.md`.
2. Run local checks, commit on a feature branch, and optionally run the full
   local container build and clean-install check:
   ```sh
   python3 -m unittest discover -s tests -v
   shellcheck packaging/arch/check.sh
   python3 ../workflows/scripts/preflight.py --check-sync \
     --manifest-path VERSION --pkgbuild-path packaging/arch/PKGBUILD
   ../workflows/scripts/arch_build.sh --snapshot-only
   rm -rf dist && ../workflows/scripts/arch_build.sh
   CHECK_SOURCE_REVISION=true ../workflows/scripts/arch_check.sh
   ```
3. Push the feature branch, open a PR against `main`, verify `.github/workflows/ci.yml`
   passes (and address any autoreview findings), then squash-merge.
4. Release by tagging the merged commit:
   - Regular release: `git tag -a vX.Y.Z -m "vX.Y.Z" && git push origin vX.Y.Z`
   - Arch packaging rebuild: `git tag -a vX.Y.Z-2 -m "vX.Y.Z-2" && git push origin vX.Y.Z-2`
   - Prerelease: `git tag -a vX.Y.Z-rc.1 -m "vX.Y.Z-rc.1" && git push origin vX.Y.Z-rc.1`
5. Minor, patch, and Arch rebuild tags verify that `.github/workflows/ci.yml`
   already passed on the tagged commit or its merged PR, then build and verify
   the package with `--nocheck` before publishing. Dispatch `release.yml` with
   `-f run-ci=true` whenever you want to force full CI and `makepkg check()`.
   Verify the published release assets and `SHA256SUMS` before announcing.

See the full input/output reference in
[`brpjerry/workflows/README.md`](https://github.com/brpjerry/workflows/blob/main/README.md).
