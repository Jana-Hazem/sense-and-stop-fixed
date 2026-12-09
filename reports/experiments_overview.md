# Experiments overview and evidence status

**Scope.** This repository studies a synthetic excitable wave whose timing scale is informed by preliminary rat CSD measurements and literature-derived propagation speed. It does not contain paired human migraine/CSD recordings and makes no clinical claims. The current 2D model is initialized as a strip wave that is uniform along y, so it is effectively one-dimensional.

## Experiment status

| Experiment | Question and metrics | Evidence in repository | Status / remaining work |
|---|---|---|---|
| E1 — solver | Numerical accuracy, spatial/temporal convergence, boundary behavior, pulse timing | `src/model/solver.py`, `tests/test_model.py`, historical `reports/Member3_Work_Summary.pdf` | Implementation and checks exist; save a current clean run record and convergence table in `results/E1_solver/`. |
| E2 — rat timing | Compare measured FWHM, rise and decay by animal and selection rule | Canonical wave CSVs in `data/s1_waves/`, selection/exclusion records, tables and figures in `results/E2_rat_comparison/` | Preliminary result: 3 rats and 15 selected pre-injection baseline waves. Selection and exclusion provenance still needs review. |
| E3 — forward operator | Inspect operator rank, conditioning, channel observability and noise scale | Tracked operator/noise assets in `data/derived/`, `scripts/summarize_forward_operator.py`, summary table in `results/E3_forward_operator/tables/` | Operator summary exists. The legacy root noise plot describes a different seven-file set and is not current evidence. |
| E4 — inversion | Recover the synthetic field from noisy sensor data; score relative L2, front error and sensor residual | `src/inverse/run_member5.py`; latest full 3-scale run in `results/E4_inversion/runs/run_20261119T222304Z/` | Runner and records exist. Traveling-pulse speed fits are near 2.6 mm/min, but relative L2 remains 0.97–1.26 and fitted width/amplitude are unstable. Free-field inversion is poor. This is diagnostic evidence, not validated reconstruction. |
| E5 — control | Compare uncontrolled and controlled synthetic PDE runs; score active-area suppression, peak change, rebound and integrated `g^2` proxy | `src/control/` and `configs/control.yaml`; full 2D run at `results/E5_control/runs/run_20261119T221419Zt/`, separate reduced 1D smoke output under `results/E5_control/quick_smoke/` | The 2D search evaluated four candidates. Two met the 70% target; the minimum-energy feasible choice (g0=3, 10 s) reached 73.3% active-sample suppression with energy proxy 499.6. Peak reduction was only 0.008%, and the reported post-control rebound ratio was 0.249. The active-sample threshold is therefore a narrow numerical criterion, not evidence of a large amplitude change, biological effect or clinical efficacy. The 1D smoke output is only an integration check. |
| E6 — reproducibility | Reproduce stages from a clean checkout/environment | No pass/fail record saved | Pending a clean-environment run with software versions, input hashes and stage outputs. |

## Reporting rules

- Distinguish experimental measurements, synthetic data, literature-derived values and design choices.
- State the number of animals, waves, channels, noise windows and runs; repeated windows from one person are not independent subjects.
- Keep paired methods on the same noise windows where comparisons are made.
- Report fitting/evaluation separation, failure counts, exclusions and the exact score definitions.
- Record input paths, configuration, random seed, code revision and software versions for generated outputs.
- Keep figure captions and `results/figure_index.csv` consistent with each figure's actual inputs.
- Interpret the current findings as exploratory and nonclinical.

## Known scope limitations

The S1 timing sample consists of three anesthetized rats, one DC recording site per rat, and a manually selected preliminary baseline set. Propagation speed is not measured in this dataset. CHB-MIT pediatric epilepsy EEG is used only as background noise; it is not CSD or migraine EEG. The model is reduced phenomenological FitzHugh–Nagumo-type dynamics, with a flat adult-template forward model and an illustrative voltage scale. Its current planar wave cannot demonstrate recovery of non-planar spatial structure.

The source files and limitations are detailed in `docs/data_dictionary.md`, `docs/decision_log.md`, and `data/MANIFEST.md`.
