# Packaging reference maintenance

Read README.md and docs/adapting.md before changing this reference.
Keep this repository a thin, runnable, application-neutral Arch/GitHub example
consuming `brpjerry/workflows`. Shared build, check, preflight, and publish
safeguards live in `brpjerry/workflows`; pin every `brpjerry/workflows` reference
across `.github/workflows/ci.yml` and `.github/workflows/release.yml` to the
same 40-character commit SHA.

Ask about unresolved application/source/version/licensing/service decisions when
adapting. Use system packages for missing tooling. Open pull requests against
`main` instead of pushing directly to `main`, and prefer squash merges.

Run `python3 -m unittest discover -s tests -v`, `shellcheck packaging/arch/*.sh`,
and `preflight.py --check-sync` (plus `arch_build.sh --snapshot-only` and local
container build/check when Docker or Podman is available) after packaging edits.
Never claim CI or release publication passed without observing it.
