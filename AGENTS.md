# Packaging reference maintenance

Read README.md and docs/adapting.md before changing this reference.
Keep this repository a thin, runnable, application-neutral Arch/GitHub example
consuming `brpjerry/workflows`. Shared build, check, preflight, and publish
safeguards live in `brpjerry/workflows`; pin every `brpjerry/workflows` reference
across `.github/workflows/ci.yml` and `.github/workflows/release.yml` to the
same 40-character commit SHA.

Open pull requests against `main` instead of pushing directly to `main`.
Run `python3 -m unittest discover -s tests -v`, `shellcheck packaging/arch/*.sh`,
and `preflight.py --check-sync` (plus `arch_build.sh --snapshot-only` when
editing packaging) after changes. Never claim CI or release publication passed
without observing it.
