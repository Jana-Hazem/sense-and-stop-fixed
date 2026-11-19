# Data Dictionary

This table records each data field, its units, dimensions, and provenance. `TBD` means not yet verified and names the owner responsible for checking it. Replace TBD only using the file header, paper, or repository page, and record the source.

## 1. Conventions (project-wide)

| Item | Convention | Status |
|---|---|---|
| Time unit | Seconds (`s`) in derived arrays | Implemented in model and forward interfaces |
| Space unit | Millimetres (`mm`) for the PDE domain | Implemented in model and forward interfaces |
| State `u(x,t)` | Dimensionless normalized excitation state | Per plan |
| Array layout | `u[t,y,x]` in 2D; `(time, channel)` for sensor data | Implemented; see `docs/interface_note_forward.md` |
| Missing values | `NaN`; never silently dropped; exclusions logged with reason | Per plan |
| Provenance | Store source/version/configuration with derived arrays and run metadata | Partially implemented; several tracked `.npz` assets lack full build hashes/configuration |

## 2. Source S1: RepOD rat CSD recordings (Owner: Member 2)

| Field | Meaning | Unit | Dimensions | Sampling rate | Provenance | Status |
|---|---|---|---|---|---|---|
| DC potential channels | Cortical DC potential during CSD | ADC volts ($\pm 5\text{ V}$, $0.0001526\text{ V/bit}$ before gain; normalize per animal) | 1 site (M1, right side) | $10{,}000\text{ Hz}$ (`CSD-DC`) | S1 file header and Pomierny et al. (2025) | Historical verification recorded; original `.smr` is not in this checkout |
| Laser Doppler channel | Capillary blood-flow measurement | ADC volts (flux in arbitrary units per paper) | 1 probe ($250\text{--}300\ \mu\text{m}$ rostral to DC) | $1{,}000\text{ Hz}$ (`doppler`) | S1 file header and Pomierny et al. (2025) | Historical verification recorded; original `.smr` is not in this checkout |
| Electrode layout | Recording positions on cortex | AP coordinates in mm (visual to M1 $\sim 6.5\text{ mm}$) | 1D spatial points | n/a | Paper methods | Partially verified (AP distance clear, DV/ML garbled in paper) |
| Group label | Saline or zolpidem | Categorical | Per file ($n=6$ per group, 12 files total) | n/a | File name / RepOD description | Known from page (2 unreviewed files mapped to saline R2 & R6) |
| KCl application schedule / event times | CSD induction schedule and recorded event times | Schedule reported as every 15 min; actual times typed at $1174, 2089, 3010, 3913, 4780, 5698, 6561, 7362\text{ s}$ | Event timestamps | n/a | Repository description / paper; confirm actual file timing (S1 Keyboard channel) | Verified for `26032024_Z_R4.smr` (typed ASCII key codes; markers don't align precisely with wave arrivals) |
| Missing data / artifacts | Gaps, drift, clipping | n/a | Time windows | n/a | Member 2 exclusion log | Verified (Excluded: $0\text{--}2\text{ min}$ insertion saturation, $0\text{--}18\text{ min}$ drift/amp offset shift, $79.7\text{ min}$ KCl spike, $>145.6\text{ min}$ post-mortem saturation) |

Known from the repository description: Spike2 format (`.smr` / `.smrx`), rat recordings, CSD induced with 1 M KCl (5 µL). Do not treat the stated application schedule as verified event timestamps in a particular recording.

## 3. Source S2: CHB-MIT EEG (Owner: Member 4)

| Field | Meaning | Unit | Dimensions | Sampling rate | Provenance | Status |
|---|---|---|---|---|---|---|
| EEG channels | Scalp potential, 10-20 montage, converted to bipolar pairs | Volts in the EDF reader; stored as volts | Noise array `[3 files, 21 bipolar channels, 1740 samples]` | 256 Hz raw; 0.5 Hz stored | PhysioNet record and processed `data/derived/noise_2s.npz` | Processed array present; original EDFs and run-level checksums are external |
| Resolution | ADC bit depth | bits | n/a | n/a | PhysioNet record | 16-bit |
| Dummy channels | Placeholder channels named `-` | n/a | Up to 5 per file | n/a | EDF header / PhysioNet description | Drop and record each drop |
| Channel names / montage | Electrode names and pairs | n/a | Per case | n/a | `chbNN-summary.txt` | TBD per selected case |
| Segment length | Recording duration | Seconds (`s`) | Per file | n/a | EDF header / PhysioNet record | Most files 1 h; some 2 h or 4 h |
| Seizure annotations | Start/end of seizures | Seconds from file start (`s`) | Per file | n/a | `RECORDS-WITH-SEIZURES` and summary files | Use only to exclude seizure files/intervals |
| Subject age / sex | Case metadata | Years / categorical | Per case | n/a | `SUBJECT-INFO` | Listed in source; record only for selected cases |

## 4. Source S3: MNE `fsaverage` template (Owner: Member 4)

| Field | Meaning | Unit | Dimensions | Coordinate frame | Provenance | Status |
|---|---|---|---|---|---|---|
| Source space | Cortical source locations | Metres (`m`); confirm on installed files | 20,484 vertices (ico-5, both hemispheres) in the cited tutorial output | MRI surface RAS, transformed to head frame for forward computation | MNE tutorial output | Count seen in tutorial; confirm on installation |
| BEM | Three-layer head conductor model | n/a | 5,120 triangles per layer in cited tutorial files | MRI / head; record transform | MNE `fsaverage` files | Confirm file and model used |
| Sensor positions | 10-20 / `standard_1005` montage | Metres (`m`); confirm on installed montage | Per channel | TBD; record MNE montage frame and transform to the forward model frame | MNE montage and project configuration | Confirm channel names and frame match CHB-MIT after any documented renaming |
| Lead field `H` | Maps source components to sensor space | TBD | TBD (typically sensor channels by source components) | Head | Computed by Member 4 | TBD |

The MNE tutorial warns against over-interpreting source locations when an individual MRI is unavailable. Do not assume a coordinate frame from the montage name; record the frame and transform used by the actual installed objects.

## 5. Derived fields (interfaces between members)

| Field | Meaning | Unit | Dimensions | Producer | Consumer | Status |
|---|---|---|---|---|---|---|
| `u(x,t)` | Hidden wave state | Dimensionless | `(n_t, n_x)` | Member 3 | Members 4 and 5 | TBD at grid freeze |
| Grid `x`, `t` | Named spatial and time grids | `mm`, `s` (proposed) | `n_x`, `n_t` | Member 3 | All | TBD |
| `H` | Forward operator in `y = H u + epsilon` | Per-entry units TBD | TBD; agree source-component convention | Member 4 | Member 5 | TBD |
| `y(t)` | Constructed sensor observations | TBD; read EEG units from EDF header and check consistency with `H u` | `(n_t, n_channels)` | Member 4 | Member 5 | TBD |
| `epsilon(t)` | Background/noise from CHB-MIT segments | Same as `y` | `(n_t, n_channels)` | Member 4 | Member 5 | TBD |
| Reconstruction | Estimated hidden state `u` | Dimensionless | `(n_t, n_x)` | Member 5 | Downstream analysis | TBD |

## Current PDE-to-source interface and open provenance

The configured production field is 2D and stored as `u[t,y,x]`. The tracked sparse area map `A_matrix.npz` maps the flattened PDE grid (x varies fastest) to 73 patch sources; `H_bip.npz` maps those sources to 21 bipolar channels. The composed observation is `scale * H_bip @ (A @ u_flat) + noise`. The default wave is uniform along y, so it does not test recovery of non-planar structure. See `docs/interface_note_forward.md` for units and shapes. The source-space rebuild still needs a recorded MNE/template version, input checksums, and template-data license confirmation.
