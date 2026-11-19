"""Run the hypothetical E5 numerical control search and save its full record."""
from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import yaml

from src.control.control_strategy import GaussianControl, control_energy_proxy
from src.model import load_config, simulate


def _arrival_from_file(path):
    if path is None:
        return None
    with open(path, encoding="utf-8") as f:
        item = json.load(f)
    valid = []
    for value in item.get("per_scale", {}).values():
        for arrival in value.get("arrival_s_per_seed", []):
            if np.isfinite(arrival):
                valid.append(float(arrival))
    return float(np.median(valid)) if valid else None


def _metrics(base, ctrl, t0, t_end, threshold):
    t = np.asarray(base["t"])
    start = t >= t0
    after = t >= t_end
    ub, uc = np.asarray(base["u"]), np.asarray(ctrl["u"])
    active_b, active_c = int(np.sum(ub[start] > threshold)), int(np.sum(uc[start] > threshold))
    post_b, post_c = int(np.sum(ub[after] > threshold)), int(np.sum(uc[after] > threshold))
    peak_b = float(np.max(ub[start])) if start.any() else float(np.max(ub))
    peak_c = float(np.max(uc[start])) if start.any() else float(np.max(uc))
    return {
        "active_samples_baseline_after_trigger": active_b,
        "active_samples_controlled_after_trigger": active_c,
        "suppression_pct_after_trigger": 100.0 * (1.0 - active_c / max(active_b, 1)),
        "peak_reduction_pct_after_trigger": 100.0 * (1.0 - peak_c / max(peak_b, 1e-12)),
        "active_samples_baseline_after_control": post_b,
        "active_samples_controlled_after_control": post_c,
        "rebound_ratio_after_control": float(post_c / max(post_b, 1)) if post_b else float("nan"),
    }


def run(master_config, control_config, model_config, reconstruction, event_estimate=None, quick=False):
    with open(master_config, encoding="utf-8") as f:
        master = yaml.safe_load(f)
    with open(control_config, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    mcfg = load_config(model_config)
    mcfg["model"]["dimension"] = int(master.get("model", {}).get("dimension", 2))
    quick_reduced_model = False
    if quick:
        # The quick mode is an integration smoke run, not a 2D efficacy result.
        # The calibrated wave is uniform along y, so use its 1D equivalent here.
        mcfg["model"]["dimension"] = 1
        mcfg["domain"]["dx"] = max(float(mcfg["domain"]["dx"]), 0.3)
        mcfg["time"]["dt"] = max(float(mcfg["time"]["dt"]), 0.1)
        quick_reduced_model = True

    rec_path = Path(reconstruction).resolve()
    rec = np.load(rec_path, allow_pickle=True)
    rec_x = np.asarray(rec["x_mm"], dtype=float)
    rec_t = np.asarray(rec["time_s"], dtype=float)
    if "reconstruction" not in rec.files:
        raise ValueError(f"No selected reconstruction array in {rec_path}")

    target = cfg["target"]
    x0 = float(target["x_mm"])
    y0 = float(target.get("y_mm", mcfg["domain"].get("Ly", 0) / 2))
    arrival = _arrival_from_file(event_estimate) if event_estimate else None
    arrival_source = "inverse event estimate" if arrival is not None else "configured fallback"
    if arrival is None:
        arrival = float(target["fallback_arrival_s"])
    trigger = max(0.0, arrival - float(target.get("lead_time_s", 0.0)))
    if trigger >= float(mcfg["time"]["T"]):
        raise ValueError(f"Control trigger {trigger:.1f}s falls beyond the model duration")

    control_cfg = cfg["control"]
    g_values = list(map(float, control_cfg["g0_values"]))
    d_values = list(map(float, control_cfg["duration_s_values"]))
    if quick:
        n = max(2, int(control_cfg.get("quick_grid_size", 2)))
        g_values = np.linspace(min(g_values), max(g_values), n).tolist()
        d_values = np.linspace(min(d_values), max(d_values), n).tolist()

    print("E5: computing matched uncontrolled baseline")
    baseline = simulate(mcfg)
    candidates = []
    best_feasible = None
    best_infeasible = None
    for g0 in g_values:
        for duration in d_values:
            intervention = GaussianControl(x0, y0, trigger, duration, g0,
                                           sigma_r=float(control_cfg["sigma_r_mm"]))
            controlled = simulate(mcfg, control=intervention)
            metrics = _metrics(baseline, controlled, trigger, trigger + duration,
                               float(control_cfg["active_threshold"]))
            energy = control_energy_proxy(intervention, controlled)
            metrics.update({"g0": g0, "duration_s": duration, "energy_proxy_g2_mm2_s": energy,
                            "target_met": metrics["suppression_pct_after_trigger"] >= float(control_cfg["target_suppression_pct"])})
            candidates.append(metrics)
            record = (metrics, controlled, intervention)
            if metrics["target_met"]:
                if best_feasible is None or energy < best_feasible[0]["energy_proxy_g2_mm2_s"]:
                    best_feasible = record
            elif best_infeasible is None or metrics["suppression_pct_after_trigger"] > best_infeasible[0]["suppression_pct_after_trigger"]:
                best_infeasible = record
            print(f"E5 g0={g0:g}, duration={duration:g}s: suppression={metrics['suppression_pct_after_trigger']:.1f}%, energy={energy:.4g}")

    if best_feasible is not None:
        chosen = best_feasible
        selection_rule = "minimum energy among candidates meeting target suppression"
    else:
        chosen = best_infeasible
        selection_rule = "best suppression; target not met by search grid"
    best, controlled, intervention = chosen

    out_base = Path(cfg["output"].get("quick_dir", "results/E5_control/quick_smoke") if quick else cfg["output"]["dir"])
    if not out_base.is_absolute():
        out_base = Path(master_config).resolve().parent.parent / out_base
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = out_base / f"run_{stamp}"
    run_dir.mkdir(parents=True, exist_ok=True)
    with open(run_dir / "candidates.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(candidates[0]))
        writer.writeheader()
        writer.writerows(candidates)
    np.savez_compressed(run_dir / "control_comparison.npz", time_s=baseline["t"], x_mm=baseline["x"],
                        y_mm=np.asarray(baseline["y"] if baseline["y"] is not None else []),
                        baseline_u=baseline["u"].astype(np.float32), controlled_u=controlled["u"].astype(np.float32),
                        reconstruction=rec["reconstruction"], reconstruction_x_mm=rec_x, reconstruction_time_s=rec_t)
    def portable(path):
        p = Path(path).resolve()
        try:
            return p.relative_to(Path(__file__).resolve().parents[2]).as_posix()
        except ValueError:
            return str(p)
    summary = {"experiment": "E5 hypothetical numerical control", "claim_scope": "synthetic PDE only; not clinical or biological efficacy",
               "quick_smoke_run": bool(quick), "quick_uses_1d_equivalent": quick_reduced_model,
               "reconstruction_file": portable(rec_path), "event_estimate_file": portable(event_estimate) if event_estimate else None,
               "master_config": portable(master_config), "control_config": portable(control_config), "model_config": portable(model_config),
               "arrival_source": arrival_source, "estimated_arrival_s": arrival, "trigger_s": trigger,
               "target_x_mm": x0, "target_y_mm": y0, "target_suppression_pct": control_cfg["target_suppression_pct"],
               "selection_rule": selection_rule, "selected_candidate": best,
               "selected_control": {"g0": intervention.g0, "duration_s": intervention.t_end - intervention.t0,
                                    "sigma_r_mm": intervention.sigma_r, "t0_s": intervention.t0},
               "n_candidates": len(candidates), "created_utc": stamp}
    with open(run_dir / "summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, allow_nan=True)
    # A compact figure lets the result be reviewed without loading the array archive.
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    mid = baseline["u"].shape[1] // 2 if baseline["u"].ndim == 3 else None
    bline = baseline["u"][:, mid, :] if mid is not None else baseline["u"]
    cline = controlled["u"][:, mid, :] if mid is not None else controlled["u"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), sharex=True, sharey=True)
    for ax, data, label in zip(axes, (bline, cline), ("Uncontrolled", "Selected control")):
        ax.imshow(data, aspect="auto", origin="lower", extent=[baseline["x"][0], baseline["x"][-1], baseline["t"][0], baseline["t"][-1]])
        ax.axvline(x0, color="white", linestyle=":", label="target")
        ax.axhline(trigger, color="red", linestyle="--", label="trigger")
        ax.axhline(intervention.t_end, color="orange", linestyle="--", label="control end")
        ax.set_title(label); ax.set_xlabel("x (mm)")
    axes[0].set_ylabel("Time (s)"); axes[1].legend(loc="best", fontsize=8)
    fig.suptitle("E5 numerical illustration; synthetic PDE, not clinical efficacy")
    fig.tight_layout(); fig.savefig(run_dir / "control_comparison.png", dpi=160); plt.close(fig)
    print("E5 outputs:", run_dir)
    return run_dir


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default="configs/control.yaml")
    ap.add_argument("--model-config", default="configs/model_default.yaml")
    ap.add_argument("--master-config", default="configs/config.yaml")
    ap.add_argument("--reconstruction", required=True)
    ap.add_argument("--event-estimate")
    ap.add_argument("--no-event", action="store_true")
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args(argv)
    def rooted(path):
        p = Path(path)
        return p if p.is_absolute() else (Path(__file__).resolve().parents[2] / p)
    run(rooted(args.master_config), rooted(args.config), rooted(args.model_config), args.reconstruction,
        None if args.no_event else args.event_estimate, args.quick)


if __name__ == "__main__":
    main()
