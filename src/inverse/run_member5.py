"""Reproducible synthetic inversion experiment (E4).

The input data are synthetic sensors generated from the saved PDE field and
the recorded noise windows. This is an algorithm experiment, not a clinical
or biological CSD reconstruction.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.forward.io import load_A


def _read_config(path):
    import yaml
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _profile_metrics(rec, truth, x, t, cut_s):
    cut = t >= cut_s
    fronts_rec = x[np.argmax(rec, axis=1)]
    fronts_true = x[np.argmax(truth, axis=1)]
    valid = cut & (fronts_true < 0.95 * x[-1])
    speed = float(np.polyfit(t[valid], fronts_rec[valid], 1)[0] * 60) if valid.sum() >= 2 else float("nan")
    front_mae = float(np.mean(np.abs(fronts_rec[valid] - fronts_true[valid]))) if valid.any() else float("nan")
    rel_l2 = float(np.linalg.norm((rec - truth)[cut]) / max(np.linalg.norm(truth[cut]), 1e-12))
    return rel_l2, front_mae, speed


def run(data_dir, out_dir, config_path, quick=False, target_x_override=None):
    cfg = _read_config(config_path)
    files = cfg["forward"]["files"]
    D = Path(data_dir).resolve()
    generated_dir = Path(cfg["paths"].get("generated_dir", "outputs/generated"))
    if not generated_dir.is_absolute():
        generated_dir = ROOT / generated_dir
    forward_output_dir = Path(cfg["forward"].get("output_dir", "outputs/forward"))
    if not forward_output_dir.is_absolute():
        forward_output_dir = ROOT / forward_output_dir
    base = Path(out_dir).resolve()
    base.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = base / f"run_{stamp}"
    run_dir.mkdir(parents=True)

    patch = np.load(D / files["patch"], allow_pickle=True)
    field_path = generated_dir / files["u_default"]
    field = np.load(field_path).astype(float)
    if field.ndim != 3:
        raise ValueError(f"Expected u[t,y,x] in {D / files['u_default']}; got {field.shape}")
    nt, ny, nx = field.shape
    dx = float(patch["dx_mm"])
    dy = float(patch["dx_mm"])
    x = np.arange(nx) * dx
    model_cfg_path = Path(cfg["paths"]["model_config"])
    if not model_cfg_path.is_absolute():
        model_cfg_path = Path(config_path).resolve().parent.parent / model_cfg_path
    model_cfg = _read_config(model_cfg_path)
    t = np.arange(nt) * float(model_cfg.get("time", {}).get("output_dt", 2.0))
    noise_file = np.load(D / files["noise"], allow_pickle=True)
    dt = float(noise_file["dt_s"])
    if not np.allclose(np.diff(t), dt):
        raise ValueError("PDE output interval does not match noise_2s.npz dt_s")

    A = load_A(D / files["A"])
    h_path = D / files["H_bip"]
    hz = np.load(h_path, allow_pickle=True)
    if "H_bip" not in hz.files:
        raise ValueError(f"The configured bipolar operator {h_path} has no H_bip array")
    H = np.asarray(hz["H_bip"], dtype=float)
    h_channels = [str(c) for c in hz["channels"]]
    G = (H @ A).reshape(H.shape[0], ny, nx).sum(axis=1)

    noise_channels = [str(c) for c in noise_file["channels"]]
    h_lookup = {c: i for i, c in enumerate(h_channels)}
    keep = [i for i, c in enumerate(noise_channels) if c in h_lookup]
    if not keep:
        raise ValueError("No noise channel has a matching forward-operator row")
    channel_names = [noise_channels[i] for i in keep]
    G = G[[h_lookup[c] for c in channel_names]]
    noise = np.asarray(noise_file["noise_V"], dtype=float)[:, keep]
    noise_sd = np.maximum(noise.std(axis=(0, 2)), 1e-12)

    inv = cfg.get("inverse", {})
    cut_s = float(inv.get("fit_start_s", 60.0))
    dx_inv = float(inv.get("dx_inv_mm", 0.3))
    ridge = float(inv.get("ridge", 1e-3))
    x_inv = np.arange(0.0, x[-1] + 1e-9, dx_inv)
    # Linear interpolation matrix from coarse unknowns to the forward grid.
    P = np.zeros((nx, len(x_inv)))
    for i, xi in enumerate(x):
        # side='right' keeps grid points that exactly equal a coarse node at that node.
        j = int(np.clip(np.searchsorted(x_inv, xi, side="right"), 1, len(x_inv) - 1))
        f = (xi - x_inv[j - 1]) / (x_inv[j] - x_inv[j - 1])
        P[i, j - 1], P[i, j] = 1.0 - f, f
    Gc = G @ P
    Gw = Gc / noise_sd[:, None]
    L = np.diff(np.eye(len(x_inv)), n=2, axis=0)
    normal = Gw.T @ Gw + ridge * (L.T @ L) + 1e-8 * np.eye(len(x_inv))

    scales = [float(s) for s in cfg["forward"]["scales_am"]]
    if quick:
        scales = scales[-1:]
    rows, reconstructions, event_estimates = [], {}, {}
    cut_mask = t >= cut_s
    target_x = float(target_x_override if target_x_override is not None else (inv.get("target_x_mm") or (0.6 * x[-1])))
    target_idx = int(np.argmin(np.abs(x - target_x)))
    truth_front = x[np.argmax(field[:, ny // 2, :], axis=1)]
    truth_arrival = float(t[np.argmax(truth_front >= target_x)]) if np.any(truth_front >= target_x) else float("nan")

    for scale in scales:
        sensor_path = forward_output_dir / f"sensors_{scale:.0e}.npz"
        if sensor_path.exists():
            sensor_z = np.load(sensor_path, allow_pickle=True)
            y_obs = np.asarray(sensor_z["sensors"], dtype=float)
            obs_channels = [str(c) for c in sensor_z["channels"]]
            select = [obs_channels.index(c) for c in channel_names if c in obs_channels]
            selected_names = [c for c in channel_names if c in obs_channels]
            if not select:
                raise ValueError(f"No channel overlap in {sensor_path}")
            y_obs = y_obs[:, select]
            G_this = Gc[[channel_names.index(c) for c in selected_names]]
            sd_this = noise_sd[[channel_names.index(c) for c in selected_names]]
        else:
            # Same noise file and contiguous segment at every scale, enabling paired comparisons.
            nf, nch, nnoise = noise.shape
            if nnoise < nt:
                raise ValueError("Noise records are shorter than the synthetic PDE recording")
            obs_channels = channel_names
            eps = noise[0, :, :nt].T
            clean = scale * (G @ field[:, ny // 2, :].T).T
            y_obs = clean + eps
            G_this, sd_this = Gc, noise_sd

        # Convert the lead field (V per A*m) to the configured sensor scale.
        G_this = G_this * scale

        # Free-field inversion with a second-difference spatial penalty.
        Gw_this = G_this / sd_this[:, None]
        normal_this = Gw_this.T @ Gw_this + ridge * (L.T @ L) + 1e-8 * np.eye(len(x_inv))
        inv_this = np.linalg.solve(normal_this, Gw_this.T)
        y_w = y_obs / sd_this[None, :]
        rec_a = (inv_this @ y_w.T).T

        # Fit a travelling Gaussian pulse to the same observations.
        fit_times = np.flatnonzero(cut_mask)
        x0_guess = float(inv.get("initial_x_mm", 3.0))
        sigma_guess = float(inv.get("initial_sigma_mm", 0.8))
        c_guess = float(inv.get("initial_speed_mm_per_min", 2.6)) / 60.0

        y_w_fit = y_obs[fit_times] / sd_this[None, :]

        def design(theta):
            x0, speed, sigma = theta
            # Amplitude is solved analytically at each nonlinear parameter set.
            unit_profile = np.exp(-0.5 * ((x_inv[None, :] - x0 - speed * t[:, None]) / sigma) ** 2)
            pred = (unit_profile[fit_times] @ G_this.T) / sd_this[None, :]
            amp_fit = max(0.0, float(np.sum(pred * y_w_fit) / max(np.sum(pred * pred), 1e-30)))
            return unit_profile, pred, amp_fit

        def residual(theta):
            _, pred, amp_fit = design(theta)
            return (amp_fit * pred - y_w_fit).ravel()

        lower = np.array([0.0, 0.005, 0.15])
        upper = np.array([x[-1] / 2, 0.3, 6.0])
        starts = [(x0_guess, c_guess, sigma_guess),
                  (0.0, c_guess, max(sigma_guess, 0.8)),
                  (x0_guess, 0.03, 1.5),
                  (x0_guess, 0.08, 0.8)]
        fits = [least_squares(residual, np.clip(start, lower + 1e-8, upper - 1e-8),
                              bounds=(lower, upper), max_nfev=160, loss="soft_l1")
                for start in starts]
        fit = min(fits, key=lambda item: item.cost)
        x0, speed, sigma = [float(v) for v in fit.x]
        unit_profile, _, amp = design(fit.x)
        rec_b = amp * unit_profile
        truth_1d = field[:, ny // 2, :]
        truth_coarse = np.array([np.interp(x_inv, x, row) for row in truth_1d])
        for label, rec, details in (
            ("A_smooth", rec_a, {}),
            ("B_model", rec_b, {"x0_mm": x0, "speed_mm_per_min": speed * 60, "sigma_mm": sigma, "amplitude": amp}),
        ):
            rel, front_mae, speed_est = _profile_metrics(rec, truth_coarse, x_inv, t, cut_s)
            pred = (rec @ G_this.T)[cut_mask]
            obs = y_obs[cut_mask]
            sensor_rmse = float(np.sqrt(np.mean((pred - obs) ** 2)))
            at_bound = bool(np.any(np.isclose(fit.x, lower, atol=1e-5)) or np.any(np.isclose(fit.x, upper, atol=1e-5))) if label == "B_model" else False
            row = {"case": "main", "method": label, "scale": scale, "rel_l2": rel,
                   "front_mae_mm": front_mae, "estimated_speed_mm_per_min": speed_est,
                   "sensor_rmse_V": sensor_rmse, "at_bound": at_bound,
                   "neg_amp": bool(label == "B_model" and amp < 0), **details}
            rows.append(row)
            print(f"E4 scale={scale:.0e} {label}: relL2={rel:.3f}; front MAE={front_mae:.3f} mm; sensor RMSE={sensor_rmse:.3e} V")
        reconstructions[f"{scale:.0e}_A"] = rec_a.astype(np.float32)
        reconstructions[f"{scale:.0e}_B"] = rec_b.astype(np.float32)
        if scale == scales[-1]:
            reconstructions["reconstruction"] = rec_b.astype(np.float32)
            reconstructions["scale_A_m"] = np.asarray(scale)
            reconstructions["method"] = np.asarray("B_model")
        arrival = (target_x - x0) / speed if speed > 0 and target_x >= x0 else float("nan")
        event_estimates[f"{scale:.0e}"] = {"arrival_s_per_seed": [float(arrival)], "n_valid": int(np.isfinite(arrival)), "n_failed": int(not np.isfinite(arrival))}

    result_fields = list(dict.fromkeys(k for row in rows for k in row))
    with open(run_dir / "results.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=result_fields)
        writer.writeheader()
        writer.writerows(rows)
    with open(run_dir / "summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["method", "n_scales", "mean_rel_l2", "mean_front_mae_mm", "mean_sensor_rmse_V"])
        writer.writeheader()
        for method in sorted({r["method"] for r in rows}):
            rs = [r for r in rows if r["method"] == method]
            writer.writerow({"method": method, "n_scales": len(rs),
                "mean_rel_l2": float(np.mean([r["rel_l2"] for r in rs])),
                "mean_front_mae_mm": float(np.mean([r["front_mae_mm"] for r in rs])),
                "mean_sensor_rmse_V": float(np.mean([r["sensor_rmse_V"] for r in rs]))})
    np.savez_compressed(run_dir / "reconstruction.npz", time_s=t, x_mm=x_inv,
                        truth=truth_coarse.astype(np.float32), **reconstructions)
    with open(run_dir / "event_estimate.json", "w", encoding="utf-8") as f:
        json.dump({"target_x_mm": target_x, "truth_arrival_s": truth_arrival,
                   "per_scale": event_estimates,
                   "note": "Synthetic known-truth estimate; retrospective fit, not a causal detector."}, f, indent=2)
    def portable(path):
        p = Path(path).resolve()
        try:
            return p.relative_to(ROOT).as_posix()
        except ValueError:
            return str(p)
    metadata = {"experiment": "E4 synthetic inversion", "created_utc": stamp,
                "data_dir": portable(D), "field_file": portable(field_path),
                "forward_output_dir": portable(forward_output_dir), "config": portable(config_path),
                "field_shape_t_y_x": list(field.shape), "channels_used": channel_names,
                "scales_A_m": scales, "fit_start_s": cut_s, "inverse_dx_mm": dx_inv,
                "methods": ["A_smooth", "B_model"], "claim_scope": "synthetic, effectively one-dimensional, nonclinical"}
    with open(run_dir / "metadata.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)
    print("E4 outputs:", run_dir)
    return run_dir


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", required=True, help="directory containing configured derived inputs")
    ap.add_argument("--out", required=True, help="base output directory; a timestamped run folder is created")
    ap.add_argument("--config", default="configs/config.yaml", help="master project configuration")
    ap.add_argument("--quick", action="store_true", help="run only the highest-SNR configured sensor scale")
    ap.add_argument("--target-x", type=float, help="override the event-estimate target location in mm")
    args = ap.parse_args(argv)
    run(args.data, args.out, args.config, args.quick, args.target_x)


if __name__ == "__main__":
    main()
