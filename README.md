# Sense & Stop

### A computational study of cortical-wave modelling, synthetic sensing, inverse estimation, and exploratory control

![Computational study](https://img.shields.io/badge/study-computational-2563EB?style=for-the-badge) ![Synthetic pipeline](https://img.shields.io/badge/data-synthetic%20pipeline-7C3AED?style=for-the-badge) ![No clinical use](https://img.shields.io/badge/clinical%20use-none-EA580C?style=for-the-badge) ![License: MIT](https://img.shields.io/badge/license-MIT-16A34A?style=for-the-badge) [![tests](https://github.com/Jana-Hazem/sense-and-stop-fixed/actions/workflows/ci.yml/badge.svg)](https://github.com/Jana-Hazem/sense-and-stop-fixed/actions/workflows/ci.yml)

[Quick start](#quick-start) · [Results](#what-the-results-show) · [Limitations](#limitations-and-interpretation) · [Repository](#repository-map)

> [!IMPORTANT]
> **Research prototype only.** This repository does not provide a migraine diagnostic, treatment, or clinical control system. Its sensing and intervention experiments use computationally generated waves. CHB-MIT EEG contributes background noise only; it is not CSD or migraine data.

## Contents

<details>
<summary><b>Browse sections</b></summary>

- [Study at a glance](#study-at-a-glance)
- [Workflow](#workflow)
- [What the results show](#what-the-results-show)
- [Figures: truth vs Method B](#figures-truth-vs-method-b)
- [E5 control figures](#e5-control-figures)
- [Quick start](#quick-start)
- [Rebuild data assets and figures](#rebuild-data-assets-and-figures)
- [Methods and configuration](#methods-and-configuration)
- [Limitations and interpretation](#limitations-and-interpretation)
- [Repository map](#repository-map)
- [Tests](#tests)
- [Data, citations, and project records](#data-citations-and-project-records)

</details>

## Study at a glance

Sense & Stop explores a staged computational question: how a reduced travelling-wave model can be mapped to synthetic scalp measurements, how much of the simulated wave can be estimated from those measurements, and how an explicitly hypothetical intervention changes the simulated field.

| Component | What is implemented |
| --- | --- |
| **E1 · PDE solver** | 1D and 2D excitable and Fisher–KPP models, calibration and numerical verification utilities |
| **E2 · Rat timing comparison** | Processed wave-feature tables and selection-sensitivity summaries from a small preliminary rat dataset |
| **E3 · Forward operator** | Spatial averaging, bipolar lead-field and background-noise assets |
| **E4 · Inverse experiment** | Synthetic sensing and reconstruction experiments with saved metrics and event estimates |
| **E5 · Numerical control** | A hypothetical control search scored using simulated-field metrics |
| **E6 · Reproducibility** | A clean-checkout reproduction record is still pending; `scripts/record_clean_run.py` produces it |

The model's timing scale uses preliminary measurements from **3 anesthetized rats** and **15 selected baseline waves**; the propagation speed target is literature-derived. These observations are not human migraine recordings.

## Workflow

The current runner executes model, forward, inverse, and control stages in sequence. The inverse fit is generated from the simulated field and noise arrays; it is not a reconstruction of a recorded CSD event.

```mermaid
flowchart LR
  R["Rat wave features<br/>timing scale only"] --> M["E1 · Reduced PDE model"]
  M -->|"synthetic field u(t,y,x)"| F["E3 · Forward sensing"]
  N["CHB-MIT EEG<br/>background noise only"] --> F
  H["Template head operator"] --> F
  F -->|"synthetic sensor data y(t)"| I["E4 · Inverse estimate"]
  I --> C["E5 · Hypothetical numerical control"]
  M --> C
  E2["E2 · Rat timing summaries"] -.-> M
```

The observation model is conceptually **y(t) = H · A · u(t) + ε(t)**: a spatial averaging operator and bipolar lead field map the simulated field to channels, then a selected background-noise segment is added.

## What the results show

| Experiment | Tracked result | Interpretation |
| --- | --- | --- |
| **E2 · Rat timing** | 39 detected wave rows; 15 selected pre-injection baseline waves across 3 animals | Preliminary, small-sample timing comparison; selection/exclusion provenance still needs review |
| **E4 · Inversion** | Across three source scales, B_model has median relative L2 **0.20–0.27**, median front-position error **0.12–0.16 mm**, and 9/9 detections per scale | Synthetic, model-informed fits. A_smooth and A_transport_fit have relative L2 0.92–1.00 and detect 1/9 windows; this is not independent validation |
| **E5 · Control** | Tracked quick-smoke run: a predeclared stripe plan (xc≈14.33 mm, g0≈0.0128 s⁻¹, duration ≈90 s) blocked 27/27 B_model event scenarios under the synthetic evaluation | The no-sensing plan also blocked its tested case; sensing benefit is not established. This is reduced smoke evidence, not a full 2D confirmation |
| **E6 · Reproducibility** | No clean-checkout pass/fail record is saved | Full reproduction in a clean environment remains unverified |

The E4 record is [here](https://github.com/Jana-Hazem/sense-and-stop-fixed/tree/main/results/E4_inversion/runs/run_20261119T222304Z/). The tracked E5 quick-smoke record is [here](https://github.com/Jana-Hazem/sense-and-stop-fixed/tree/main/results/E5_control/quick_smoke/run_20261119T221419Zt/); E5 figures are [here](https://github.com/Jana-Hazem/sense-and-stop-fixed/tree/main/results/E5_control/figures/). See the [figure index](https://github.com/Jana-Hazem/sense-and-stop-fixed/blob/main/results/figure_index.csv).

<details>
<summary><b>How to read the control percentage</b></summary>

The control script defines a successful block using both a reduced peak in the protected region (below 10% of the uncontrolled peak) and no surviving wave above the configured final-state threshold. The plotted timing robustness shifts one fixed plan in the synthetic model. Neither metric is a clinical endpoint.

</details>

## Figures: truth vs Method B

**Method B_model** is the E4 travelling-pulse reconstruction: it fits a parametric pulse template to synthetic sensor observations, using the PDE model’s pulse shape as a strong prior. The estimates are compared with simulated truth, not a recorded biological CSD event. See the linked E4 run directory for per-window metrics.

<p align="center">
  <img src="results/E4_inversion/figures/fig_3d_truth_vs_B_1e-09.png" width="48%" alt="Truth vs Method B, source scale 1e-09">
  <img src="results/E4_inversion/figures/fig_3d_truth_vs_B_1e-08.png" width="48%" alt="Truth vs Method B, source scale 1e-08">
</p>
<p align="center">
  <img src="results/E4_inversion/figures/fig_3d_truth_vs_B_1e-07.png" width="48%" alt="Truth vs Method B, source scale 1e-07">
  <img src="results/E4_inversion/figures/fig_front_position_truth_vs_B.png" width="48%" alt="Front position over time, truth vs Method B">
</p>

Across the three scales, B_model has median front-position error of **0.12–0.16 mm**, relative L2 error of **0.20–0.27**, and 9/9 detections per scale. These scores describe a synthetic, model-matched setup with a strong pulse-template prior; they do not establish general EEG-to-CSD reconstruction. Other tracked approaches perform substantially worse, so front-location accuracy should not be confused with accurate recovery of the entire field.

## E5 control figures

<p align="center">
  <img src="results/E5_control/figures/fig_control_spacetime.png" width="32%" alt="E5 control, space-time view">
  <img src="results/E5_control/figures/fig_control_blocked.png" width="32%" alt="E5 control, blocked view">
  <img src="results/E5_control/figures/fig_control_timing_robustness.png" width="32%" alt="E5 control, timing robustness">
</p>

These are synthetic numerical results only, and the active-sample metric is not a clinical endpoint (see the note on the control percentage above).

## Quick start

Use Python with the packages listed in `requirements.txt`. From the repository root:

```
python -m pip install -r requirements.txt
python run_pipeline.py --quick
```

The runner's `--quick` option reduces the inverse/control search for an integration smoke run; it still executes the configured stages. The tracked derived inputs are under `data/derived/`. The runner reports the exact missing path if a required input is absent.

To run only one stage, for example inverse:

```
python run_pipeline.py --stages inverse --quick
```

Run model and forward first when their generated inputs need refreshing. Configuration paths are relative to the repository root. Set `SENSE_STOP_DATA` to read derived assets from another folder. A quick run is not a substitute for reproducing the saved full experiments.

## Rebuild data assets and figures

The default pipeline uses the tracked, processed derived arrays. Original rat recordings and source EDF recordings are not committed. To rebuild the forward assets, provide local source paths (this also needs `mne`):

```
python src/forward/build_A.py --subjects-dir <MNE_SUBJECTS_DIR> --output-dir data/derived
python src/forward/build_Hbip.py --subjects-dir <MNE_SUBJECTS_DIR> --edf <CHB_MIT_DIR>/chb01_01.edf --scratch-dir data/derived
python src/forward/make_noise.py --chb-dir <CHB_MIT_DIR> --scratch-dir data/derived
```

These builders need the MNE template files and source recordings, plus their script-specific dependencies. Check the [data manifest](https://github.com/Jana-Hazem/sense-and-stop-fixed/blob/main/data/MANIFEST.md) for input status, provenance, and unresolved verification items.

Rebuild the per-animal and selection-sensitivity tables and FWHM dot plot from the canonical processed rat tables:

```
python scripts/build_e2_tables_and_dotplot.py
```

The full-recording E2 waveform figure also needs the original rat recordings and marker/exclusion metadata. Its script accepts `--raw-dir` and `--metadata-dir`. Those raw recordings are not needed for the synthetic E4/E5 pipeline.

To record a clean-environment reproduction run (E6), use a fresh clone and virtual environment, then:

```
python scripts/record_clean_run.py
```

It writes `results/E6_reproducibility/run_<timestamp>/record.md` and `record.json`.

## Methods and configuration

- `configs/config.yaml` is the current master configuration; `configs/model_default.yaml` and `configs/control.yaml` hold model and control settings.
- The model is a reduced FitzHugh–Nagumo-type excitable PDE, with Fisher–KPP available as a baseline. It is phenomenological and does not model full ionic, glial, vascular, or neurovascular physiology.
- The forward model uses a flat patch from an adult template head model. The simulated wave is uniform along its second spatial axis, so it does not test recovery of non-planar wave structure.
- The inverse experiment compares travelling-pulse fitting and regularized free-field recovery. It uses synthetic sensor data from the simulated field and tracked noise arrays.
- Control is a numerical intervention on the simulated PDE. It is not connected to a biological treatment mechanism.

<details>
<summary><b>Configuration and output locations</b></summary>

| Purpose | Location |
| --- | --- |
| Model, paths, forward and inverse settings | `configs/config.yaml` |
| PDE defaults | `configs/model_default.yaml` |
| Control settings | `configs/control.yaml` |
| Derived operators and noise arrays | `data/derived/` |
| Processed rat wave features | `data/s1_waves/` |
| Saved E4 runs | `results/E4_inversion/runs/` |
| Tracked E5 quick-smoke record | `results/E5_control/quick_smoke/run_20261119T221419Zt/` |
| Local generated pipeline files | `outputs/` (mostly ignored; `CSD_results.zip` is tracked) |

`docs/archive/config_legacy_2026-11-19.yaml` is historical; use the current files listed above. The legacy noise figure describes a different seven-file noise summary and is not the current three-file noise input.

</details>

## Limitations and interpretation

<details>
<summary><b>Scientific scope and known gaps</b></summary>

- **Synthetic sensing and inversion:** E4 estimates a computationally generated field. It does not show that scalp EEG can reconstruct CSD in a person.
- **Limited empirical timing data:** the rat timing sample is preliminary and small (3 animals, one recording site per animal, 15 selected baseline waves). Selection and exclusion provenance needs further review.
- **Noise is not disease data:** CHB-MIT pediatric epilepsy EEG is used only for background noise. It is not CSD or migraine EEG; its slow-drift representation may be limited.
- **Model scope:** reduced phenomenological dynamics, a flat adult-template forward model, and an effectively one-dimensional planar wave constrain biological and spatial interpretation.
- **Model-dependent inversion:** B_model scores well on this synthetic, model-matched field, while other approaches score poorly. Its strong template prior and full-record fit mean this is not independent or causal validation.
- **Control evidence:** the tracked E5 artifact is a quick-smoke run. Its same-plan no-sensing comparator also blocks its tested case; sensing benefit is not demonstrated. No saved --confirm-2d result is present.
- **Retrospective estimates:** E4 fits the reconstruction from the full simulated record; limiting later timing calculations to t_obs does not make that fit causal. E5 is retrospective, not an online sensing demonstration.
- **Reproducibility:** E6 is pending a documented clean-environment run with software versions, input hashes, and stage outputs. E5 metadata records a dirty/unavailable code revision, so the result cannot be reproduced from its saved commit identifier alone.
- **Release metadata:** the code is MIT-licensed and `CITATION.cff` is filled in, but the author list needs confirmation and no DOI has been issued yet.

</details>

## Repository map

| Path | Role |
| --- | --- |
| `src/model/` | PDE solver, calibration, model utilities |
| `src/forward/` | Spatial mapping, forward sensing, noise preparation and I/O |
| `src/inverse/` | Synthetic inverse reconstruction experiment |
| `src/control/` | Control checks and runner |
| `configs/` | Current model, pipeline, and control configuration |
| `data/` | Processed rat features, derived arrays, and manifest |
| `results/` | Experiment records, figures, tables, and figure index |
| `docs/` | Data dictionary, decisions, and interface/provenance notes |
| `reports/` | Experiment overview, literature review, and project write-ups |
| `scripts/` | E2 table/figure, forward-summary, and E6 clean-run utilities |
| `tests/` | Solver verification tests and repository-integrity checks |
| `.github/workflows/` | Continuous-integration workflow (pytest and a quick smoke run) |
| `outputs/` | Generated/local files; most are git-ignored |
| `LICENSE`, `CITATION.cff`, `CHANGELOG.md`, `requirements.txt` | Release metadata and dependencies |

## Tests

Run all tests with:

```
python -m pytest tests/ -v
```

The solver tests cover numerical behavior, convergence, boundary conditions, calibration, and model interfaces. The repository-integrity tests check that paths in the configs, the README and the figure index exist. They do not establish clinical validity or independently reproduce the E4/E5 experiment records. The same tests run automatically on GitHub for every push.

## Data, citations, and project records

- [Data manifest](https://github.com/Jana-Hazem/sense-and-stop-fixed/blob/main/data/MANIFEST.md) · [Data dictionary](https://github.com/Jana-Hazem/sense-and-stop-fixed/blob/main/docs/data_dictionary.md) · [Decision log](https://github.com/Jana-Hazem/sense-and-stop-fixed/blob/main/docs/decision_log.md)
- [Experiment overview and evidence status](https://github.com/Jana-Hazem/sense-and-stop-fixed/blob/main/reports/experiments_overview.md) · [Figure index](https://github.com/Jana-Hazem/sense-and-stop-fixed/blob/main/results/figure_index.csv)
- CHB-MIT source: [PhysioNet record](https://doi.org/10.13026/C2K01R)
- Rat CSD source: [RepOD record](https://doi.org/10.18150/HIOPYS)

The code is released under the MIT License (see `LICENSE`). The data sources keep their own terms: the manifest describes data licenses and provenance, so verify source-data terms before use. Do not commit original `.smr`, `.smrx`, or `.edf` recordings. To cite this project, use `CITATION.cff` (GitHub's "Cite this repository" button reads it).
