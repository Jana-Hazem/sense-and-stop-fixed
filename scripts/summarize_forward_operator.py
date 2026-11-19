"""Summarize relative-tolerance observability of the saved forward operators."""

from pathlib import Path

import numpy as np
from scipy.sparse import load_npz


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "derived"
OUT = ROOT / "results" / "E3_forward_operator" / "tables" / "E3_operator_summary.csv"
TOLERANCES = (1e-2, 1e-3, 1e-4, 1e-6, 1e-8)


def summary(name: str, singular_values: np.ndarray, n_unknowns: int) -> dict:
    s = np.asarray(singular_values, dtype=float)
    s = np.sort(s)[::-1]
    smax = float(s[0])
    row = {
        "operator": name,
        "n_measurements": int(s.size),
        "n_unknowns": int(n_unknowns),
        "sigma_max": smax,
    }
    for tol in TOLERANCES:
        rank = int(np.count_nonzero(s / smax > tol))
        row[f"rank_rel_tol_{tol:g}"] = rank
    rank = row["rank_rel_tol_1e-08"]
    row["sigma_min_retained_at_1e-8"] = float(s[rank - 1])
    row["condition_retained_at_1e-8"] = smax / row["sigma_min_retained_at_1e-8"]
    return row


def main() -> None:
    saved = np.load(DATA / "H_bip.npz", allow_pickle=True)
    H = np.asarray(saved["H_bip"], dtype=float)
    A = load_npz(DATA / "A_matrix.npz").tocsr()
    if H.shape[1] != A.shape[0]:
        raise ValueError(f"Operator mismatch: H {H.shape}, A {A.shape}")

    # H A has only 21 rows. Its singular values follow from H A A^T H^T,
    # avoiding construction of the much larger dense 21 x 60,501 product.
    gram = H @ (A @ A.T).toarray() @ H.T
    gram = (gram + gram.T) / 2.0
    singular_HA = np.sqrt(np.clip(np.linalg.eigvalsh(gram), 0.0, None))[::-1]
    rows = [
        summary("H_bip", np.linalg.svd(H, compute_uv=False), H.shape[1]),
        summary("H_bip @ A_matrix", singular_HA, A.shape[1]),
    ]

    import csv

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"A_matrix shape={A.shape}; nnz={A.nnz}; row_sum range="
          f"[{A.sum(axis=1).A.min():.12g}, {A.sum(axis=1).A.max():.12g}]")
    for row in rows:
        print(row)
    print(OUT)


if __name__ == "__main__":
    main()
