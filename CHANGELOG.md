# Changelog

<!-- markdownlint-disable MD024 -->

All notable changes to this project will be documented in this file.

The format is based on **[Keep a Changelog](https://keepachangelog.com/en/1.1.0/)**
and this project adheres to **[Semantic Versioning](https://semver.org/spec/v2.0.0.html)**.

---

## [Unreleased]

### Planned

- A real persistence dataset (see `examples/persistence/LIMITATION.md`).
- Run ASPEN and ASPEN+ on the Chicago slice and compare explanations.
- An independently documented criterion for what Vendor ID denotes, with expectations recorded first.
- A differential test of command effects (`judge` and `apply`) against a compiled Lean executable.
- Report distinct class pairs next to the per-group sum in `collisions`.
- Decide whether probes need a check of their own.

### Added

- Computable pair status in Lean (`SE.IdentityOps.Finite`): `statusCheck`, proved equal
  to `status` for all finite lists of commitments, including inconsistent ones.
  `status` is unchanged.
- `status-check`, a compiled Lean program that answers status cases, and a test that
  compares it with the Python implementation and the exhaustive oracle.
- A CI workflow that builds the program and runs the comparison.

### Changed

- The Lean files use Persistence v0.11.0 in place of v0.6.1.
- `SE_MANIFEST.toml` declares the dependency on `se-theory-persistence`.
- The research environment uses Python 3.15 and clingo 5.8.3, the first clingo
  release with Python 3.15 wheels. Every recorded example run gives the same output.
- Dependencies are updated with the other repositories. `packageurl-python` stays at
  exactly 0.17.6, because that version wrote the recorded example tables.
- The LACE test writes its results to a temporary folder and leaves the committed
  results unchanged.
- `clingo` is installed only from prebuilt wheels.
- LACE references link to the DOI.
- Keywords match in `CITATION.cff` and `pyproject.toml`.
- Lean CI, documentation deployment, `rel.ps1`, and Markdown lint settings follow the
  current SE Lean standard. The Ruff hook is v0.17.8.
- `SE_MANIFEST.toml` uses schema version 0.9.0.
- Updated Lean to v4.37.1 in the library and `lint/`, with Batteries v4.37.0
  in `lint/`. Batteries has no v4.37.1 tag.
- The lint driver imports `Batteries.Linter` in place of the deprecated
  `Batteries.Tactic.Lint`, and no longer has a `module` header, which hid
  theorem proofs from the linters. The list of linters is unchanged. One of
  them, `unusedHavesSuffices`, finds nothing at present, because Batteries has
  turned its test off.
- Updated the shared project files with `pup-up`. The test coverage minimum
  stays at 80 percent.
- Docs deployment calls one shared workflow in the organization's `.github`
  repository. It uses no caches, so that old files are never published.
- The release procedure no longer waits for the docs deployment before tagging.

---

## [0.1.0] - 2026-11-03

### Added

- Language: six declarations (`source`, `carrier`, `regime`, `surface`, `probe`,
  `operator`) and five operations (`judge`, `propose`, `apply`, `check`, `explain`).
- Typed syntax, parser, static checker, deterministic reference interpreter with
  immutable snapshots, and a command-line tool.
- Lean 4 core: syntax, state semantics, and proved properties over the Persistence
  commitment calculus.
- Experiment A (Chicago vendors, 20,000 real records), Experiment B (two Freeze 01
  validation cases), and Experiment C (synthetic controls only), each with expected
  results committed before the run.
- Experiment A states Vendor ID as a source-provided identifier whose referential
  meaning has not yet been independently established;
  the regime is renamed `source_vendor_id`.
- LACE-style clingo encodings of Experiments A, B, and C and their comparison.
- `SPEC.md`, `SEMANTICS.md`, `DOUBTS.md`, `DECISIONS.md`, related-work comparison.
- Experiment D (`examples/purl_authorities`): the same program over three independent
  Package URL implementations, with predictions committed before the first run, a post
  hoc validity program, an independent recomputation, and `adapter.toml` records.
- `adapter.toml` provenance records for Experiments A and B, `tests/test_adapters.py`,
  and decision D-013 (domain semantics come from external authorities).

---

## Notes on Versioning and Releases

- We use **SemVer**:
  - **MAJOR** - breaking changes
  - **MINOR** - backward-compatible features
  - **PATCH** - fixes, documentation, tests, tooling
- Versions are driven by git tags. Tag `vX.Y.Z` to release.
- Docs are deployed per version tag and aliased to **latest**.

## Release Procedure (Required)

Follow these steps exactly when creating a new release.

### One-Time Zenodo Authorization

1. Sign in to Zenodo.
2. Open your profile menu in the upper-right.
3. Select GitHub.
4. Click Sync now.
5. Find this repository under structural-explainability/.
6. Turn on the repository toggle/slider.
7. Refresh the page and confirm it appears as enabled.
8. Zenodo will ingest future GitHub Releases from this repo.

### Task 1. Update release metadata (manual edits)

1.1. `CITATION.cff` - update `version` and `date-released`
1.2. `CHANGELOG.md` - add section, move unreleased entries, update links
1.3. `pyproject.toml` - update build system `fallback-version`

### Task 2. Set Up and Validate

Recommended on Windows. Keep tools updated and check Markdown (requires extra tooling).

```shell
git update-git-for-windows
uv self update
uvx pup-clean@latest
uvx pup-clean@latest --delete
npx markdownlint-cli2 --fix

# check complexity; no output is good C or below is good
uvx radon cc src -s -a -n C
uvx radon cc src -s -a
uvx radon mi src -s
```

Required. Update GitHub Actions and
pin all action references to specific vx.y.z SHAs.
Then audit the resulting GitHub configuration
for security findings.
Informational/ignored and some suppressed are fine.

```shell
uvx gha-tools@latest autoupdate --pin=all -s specific --write .github/workflows
uvx zizmor@latest .github/
```

As needed, run before running drivers:

```shell
cd examples/purl_authorities/drivers/js
npm ci
cd ../../../..
```

Return to root project folder and run:

```pwsh
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

./sit.ps1

uvx cffconvert --validate
uvx --with packaging validate-pyproject pyproject.toml
uvx se-manifest-schema validate-manifest --strict

uv lock --check

foreach ($v in '3.12','3.13','3.14','3.15') {
  Write-Host "=== Python $v"
  uv run --isolated --frozen --python $v --no-default-groups --group dev python -m pytest -q
}

uv run python -c "import shutil; from pathlib import Path; shutil.rmtree(Path('dist'), ignore_errors=True)"

uv build
uvx twine check --strict dist/*

uv run python -c "import pathlib, zipfile; wheels=list(pathlib.Path('dist').glob('*.whl')); assert wheels, 'No wheel found'; wheel=wheels[-1]; names=zipfile.ZipFile(wheel).namelist(); packaged=[n for n in names if n.startswith('se_identity_ops/')]; print(packaged); assert packaged, 'Package files missing from wheel'"
```

### Task 3. Git Add-Commit-Push, Then Tag

```shell
git add -A
git commit -m "Prepare X.Y.Z"
git push -u origin main
```

Verify that every workflow except Docs Deploy succeeds on GitHub.
Do not wait for Docs Deploy. It publishes pages and does not check the theory.
Look at it after tagging, and fix any problem in a later commit.

After success:

```shell
git tag vX.Y.Z -m "X.Y.Z"
git push origin vX.Y.Z
```

### Task 4. Verify the Release and Zenodo archive

The release-on-tag workflow publishes a GitHub Release
for MAJOR and MINOR tags only (vX.Y.0).
PATCH tags (vX.Y.Z, Z > 0) stay as tags.

To verify:

```shell
gh release view vX.Y.Z  # confirm Release exists with notes + artifacts
gh run list --workflow=release-pypi.yml   # confirm the workflow succeeded
```

If Zenodo archiving is enabled, confirm that the release has a
version-specific DOI and is linked to the repository's concept DOI.
Record the DOI in CITATION.cff only when it has been assigned and verified.

```shell
uvx --from se-manifest-schema se-manifest check-version --require-tag
```

Confirms CITATION.cff version matches the pushed git tag.
Run this after `git push origin vX.Y.Z`; it will fail before that point.

## Only As Needed (delete a tag)

```shell
git tag -d vX.Y.Z
git push origin :refs/tags/vX.Y.Z
```

## Links

[Unreleased]: https://github.com/structural-explainability/se-identity-ops/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/structural-explainability/se-identity-ops/releases/tag/v0.1.0

<!-- markdownlint-enable MD024 -->
