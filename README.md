# Sense & Stop

Sense & Stop is an exploratory computational study of sensing and reconstructing a spreading-depolarization-like wave, followed by a hypothetical numerical intervention. It is motivated by migraine research, but it is **not** a migraine diagnostic or treatment system. The repo does not contain paired human migraine/CSD recordings, and no clinical efficacy is established.

## Project map

| Path | Purpose |
|---|---|
| `src/model/` | 1D/2D excitable and Fisher–KPP PDE solver and calibration utilities |
| `src/forward/` | Sensor simulation, spatial averaging and lead-field loading |
| `src/inverse/` | Synthetic inverse reconstruction experiment (E4) |
| `src/control/` | Hypothetical intervention term and numerical E5 runner |
| `configs/` | Master, model and control settings |
| `data/s1_waves/` | Canonical processed rat wave tables used by E2 |
| `data/derived/` | Versioned synthetic operators and noise arrays |
| `results/E1_solver` … `results/E6_reproducibility/` | Per-experiment data, figures and tables |
| `docs/` | Data definitions, selection decisions, model/forward interfaces and provenance |
| `reports/` | Literature review and project write-ups |
| `outputs/` | Local generated runs; excluded from Git except the tracked source-data archive |

`docs/archive/config_legacy_2026-11-19.yaml` is historical configuration only. Use `configs/config.yaml` for current runs. The root `noise_figure.png` was moved to `results/E3_forward_operator/figures/noise_figure_legacy.png`; it describes a different seven-file noise summary and is not the current three-file noise input.

## Run the computational pipeline

From the repository root, install the project dependencies used by the scripts (Python, NumPy, SciPy, PyYAML, pandas and Matplotlib), then run:

```powershell
python run_pipeline.py --quick
```

The default pipeline runs the 2D model, forward sensor generation, E4 inversion and E5 control in that order. `--quick` uses the highest-SNR inverse scale and a smaller control search; it does not skip the model simulation. To run one or more stages, use `--stages`, for example:

```powershell
python run_pipeline.py --stages inverse --quick
```

The inverse stage requires the configured derived files in `data/derived/` and the generated PDE field in `outputs/generated/`. Run model and forward first if those inputs have changed. E4 records are written under `results/E4_inversion/runs/`; `outputs/inverse/latest/` holds the files consumed by control. Full E5 results are written under `results/E5_control/runs/`, while the reduced 1D quick integration smoke record is kept separately under `results/E5_control/quick_smoke/`.

Configuration paths are relative to the repo root. Set `SENSE_STOP_DATA` to use another derived-data folder. Avoid committing original `.smr`, `.smrx`, or EEG `.edf` recordings.

To regenerate the derived forward assets, provide local source-data paths rather than editing scripts:

```powershell
python src/forward/build_A.py --subjects-dir <MNE_SUBJECTS_DIR> --output-dir data/derived
python src/forward/build_Hbip.py --subjects-dir <MNE_SUBJECTS_DIR> --edf <CHB_MIT_DIR>/chb01_01.edf --scratch-dir data/derived
python src/forward/make_noise.py --chb-dir <CHB_MIT_DIR> --scratch-dir data/derived
```

The MNE template files and source EDFs are not included in the repository. The builders require the appropriate MNE/Neo dependencies and verified source inputs.

## Rebuild E2 tables and figures

The per-animal and selection-sensitivity tables and FWHM dot plot use the canonical processed tables in `data/s1_waves/`:

```powershell
python scripts/build_e2_tables_and_dotplot.py
```

The full-recording E2 waveform figure additionally requires the original rat recordings under `data/raw/S1-repod-csd/` and the processed marker/exclusion files from the source archive. The script accepts `--raw-dir` and `--metadata-dir` when those files are elsewhere. Raw recordings are not required for the E4/E5 synthetic pipeline.

## Experiment status

| Experiment | Current evidence in this checkout | Remaining work |
|---|---|---|
| E1 — solver | Solver implementation and model verification tests are present; historical work summary is in `reports/Member3_Work_Summary.pdf`. | Save a clean, current run record and convergence outputs under `results/E1_solver/`. |
| E2 — rat comparison | 39 detected wave rows, selection records, per-animal tables and figures are saved. Three animals and 15 selected baseline waves. | Confirm reconstructed exclusion reasons and retain the small-sample/preliminary qualification. |
| E3 — forward operator | Operator/noise assets are saved in `data/derived/`; summary script and operator table are present. | Keep geometry/noise provenance aligned with the assets; legacy noise figure is not current evidence. |
| E4 — inversion | Latest three-scale synthetic run and per-run metrics/reconstruction/event estimate are saved in `results/E4_inversion/runs/run_20261119T222304Z/`. The travelling-pulse speed estimates are near 2.6 mm/min, but relative L2 is 0.97–1.26; free-field estimates are poor. | Investigate the width/amplitude mismatch and improve inversion before making reconstruction claims. |
| E5 — control | A four-candidate 2D synthetic search is saved in `results/E5_control/runs/run_20261119T223830Z/`. The minimum-energy candidate meeting the 70% target was g0=3 for 10 s, with 73.3% post-trigger active-sample suppression and energy proxy 499.6. Peak reduction was only 0.008%, showing the active-sample metric does not imply a large peak change. | This single synthetic configuration only narrowly met the chosen numerical target; refine the search and test robustness. It is not evidence of biological or clinical efficacy. The separate 1D smoke run is for integration only. |
| E6 — reproducibility | Not yet demonstrated by a clean checkout. | Reproduce the documented stages from a clean environment and save a pass/fail record. |

The empirical timing targets come from three anesthetized rats, one recording site per animal, and preliminary manual wave selection. The 2.6 mm/min speed is literature-derived. The CHB-MIT EEG arrays are background-noise inputs from pediatric epilepsy monitoring, not CSD or migraine EEG. The forward model uses a flat adult template patch, and the simulated wave is uniform along its second spatial axis.

## Key project records

- [Data manifest](data/MANIFEST.md)
- [Data dictionary](docs/data_dictionary.md)
- [Decision log](docs/decision_log.md)
- [Experiment overview and status](reports/experiments_overview.md)
- [Figure index](results/figure_index.csv)

No project software license or complete citation record has been established yet; `CITATION.cff` is currently empty. Confirm authorship, license and citation metadata before public distribution.
