# Changelog

All notable changes to this project are recorded here.

## [Unreleased]

### Added
- MIT `LICENSE` and filled-in `CITATION.cff`.
- `requirements.txt`.
- GitHub Actions workflow: pytest on Python 3.10–3.12 plus an optional quick pipeline smoke run.
- `tests/test_repo_integrity.py`: checks config, README and figure-index paths exist.
- `scripts/record_clean_run.py`: writes the E6 clean-environment reproduction record.
- Method B figures (3D truth-vs-B at source scales 1e-09/1e-08/1e-07 and front-position plot) in `results/E4_inversion/figures/`.

### Changed
- `.gitignore` now ignores `.vscode/`, virtual environments and caches.
