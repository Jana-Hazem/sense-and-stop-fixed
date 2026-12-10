# Experiments overview and evidence status

**Scope.** This repository studies a synthetic excitable wave whose timing scale is informed by preliminary rat CSD measurements and literature-derived propagation speed. It contains no paired human migraine/CSD recordings and makes no clinical claims. The 2D model is initialized as a strip wave uniform along y, so it is effectively one-dimensional.

## Experiment status

| Experiment | Question and metrics | Evidence in repository | Status / remaining work |
|---|---|---|---|
| E1 — solver | Numerical accuracy, spatial/temporal convergence, boundary behavior, pulse timing | `src/model/solver.py`, `tests/test_model.py`, historical solver summary | Implementation and checks exist; save a current clean run record and convergence table in `results/E1_solver/`. |
| E2 — rat timing | Compare measured FWHM, rise and decay by animal and selection rule | Canonical wave CSVs in `data/s1_waves/`, selection/exclusion records, tables and figures in `results/E2_rat_comparison/` | Preliminary result: 3 rats and 15 selected pre-injection baseline waves. Selection and exclusion provenance still needs review. |
| E3 — forward operator | Inspect operator rank, conditioning, channel observability and noise scale | Tracked operator/noise assets in `data/derived/`, `scripts/summarize_forward_operator.py`, summary table in `results/E3_forward_operator/tables/` | Operator summary exists. The legacy root noise plot describes a different seven-file set and is not current evidence. |
| E4 — inversion | Recover the synthetic field from noisy sensor data; score relative L2, front error and sensor residual | `src/inverse/run_member5.py`; saved three-scale run in `results/E4_inversion/runs/run_20261119T222304Z/` | B_model median relative L2 is 0.20–0.27 and median front-position error 0.12–0.16 mm, with 9/9 detections per scale. A_smooth and A_transport_fit have relative L2 0.92–1.00 and detect 1/9 windows. These synthetic results use a model-informed pulse template and are not independent validation. |
| E5 — control | Compare uncontrolled and controlled synthetic PDE runs; assess protected-region peak, extinction, robustness and effort | `src/control/`, `configs/control.yaml`; tracked quick-smoke artifacts in `results/E5_control/quick_smoke/run_20261119T221419Zt/` and figures in `results/E5_control/figures/` | In the tracked quick run, B_model event scenarios block in 27/27 cases. The same no-sensing plan blocks its tested case too, so sensing benefit is not demonstrated. The record is quick-smoke evidence; no saved confirm-2D result is present. |
| E6 — reproducibility | Reproduce stages from a clean checkout/environment | No pass/fail record saved | Pending a clean-environment run with software versions, input hashes and stage outputs. |

## Interpretation and provenance

E4’s reconstruction is fitted using the full simulated record. Later restricting event-timing calculations to data through (t_{obs}) does not make the fit causal. The E5 run is therefore retrospective and does not demonstrate online sensing. Its metadata records a dirty working tree and a code revision unavailable in the public repository, so that exact result cannot be reproduced from the recorded commit identifier alone.

The E5 plan is a stripe uniform in y, matching the simulated wave’s uniformity in y. This quick-smoke result should not be described as a confirmed 2D intervention. A same-plan no-sensing comparator also blocks its tested case, so the records do not establish that sensing improves the outcome.

## Reporting rules

- Distinguish experimental measurements, synthetic data, literature-derived values and design choices.
- State the number of animals, waves, channels, noise windows and runs; repeated windows from one animal are not independent subjects.
- Keep paired methods on the same noise windows where comparisons are made.
- Report fitting/evaluation separation, failure counts, exclusions and exact score definitions.
- Record input paths, configuration, random seed, code revision and software versions for generated outputs.
- Keep figure captions and `results/figure_index.csv` consistent with each figure's actual inputs.
- Interpret findings as exploratory and nonclinical.

## Known scope limitations

The S1 timing sample consists of three anesthetized rats, one DC recording site per rat, and a manually selected preliminary baseline set. Propagation speed is not measured in this dataset. CHB-MIT pediatric epilepsy EEG is used only as background noise; it is not CSD or migraine EEG. The model is reduced phenomenological FitzHugh–Nagumo-type dynamics, with a flat adult-template forward model and an illustrative voltage scale. Its current planar wave cannot demonstrate recovery of non-planar spatial structure. E4 is a synthetic model-matched inversion experiment, and E5 is a retrospective numerical control experiment without demonstrated sensing benefit.

The source files and limitations are detailed in `docs/data_dictionary.md`, `docs/decision_log.md`, and `data/MANIFEST.md`.
