"""Independent full-snapshot check of stored V2 against sklearn with identical seeds."""
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["OMP_NUM_THREADS"] = os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["TEMP"] = os.environ["TMP"] = str(ROOT / "tmp")

import hashlib
import json
from time import perf_counter

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist
from sklearn.cluster import MeanShift
from sklearn.metrics import adjusted_rand_score

from algorithms import seed_grid


def main():
    models = ROOT / "output/models"
    tables = ROOT / "output/tables"
    metrics = ROOT / "output/metrics"
    samples = ROOT / "data/processed/training_samples.csv"
    meta = json.loads((models / "parameters.json").read_text(encoding="utf8"))
    if hashlib.sha256(samples.read_bytes()).hexdigest() != meta["training_sha256"]:
        raise ValueError("Training snapshot has changed. Re-run experiments first.")
    points = pd.read_csv(samples, usecols=["x_m", "y_m", "crash_record_id"])
    X = np.ascontiguousarray(points[["x_m", "y_m"]].to_numpy(dtype=float))
    with np.load(models / "meanshift.npz", allow_pickle=False) as saved:
        v2, C = saved["labels"], saved["centers"]
        h = float(saved["bandwidth"])
        if not saved["grid"] or not np.isclose(saved["tol"], h * 1e-3):
            raise ValueError("V3 requires a fixed 0.001h tolerance and matching seeds")
    start = perf_counter()
    seeds = seed_grid(X, h)
    ref = MeanShift(bandwidth=h, seeds=seeds, max_iter=meta["max_iter"] - 1,
                    cluster_all=True, n_jobs=1).fit(X)
    seconds = perf_counter() - start
    v3, D = ref.labels_, ref.cluster_centers_
    costs = cdist(D, C)
    src, dst = linear_sum_assignment(costs)
    center_error = costs[src, dst]
    mapping = np.full(len(D), -1, dtype=int)
    mapping[src] = dst
    mapped = mapping[v3]
    # A tie means distances to the two assigned centers differ by <= 1e-7 m.
    # Diagnose both center sets to avoid misreporting a center shift as a tie.
    tol = 1e-7
    inverse = np.full(len(C), -1, dtype=int)
    inverse[dst] = src
    dis = np.flatnonzero(v2 != mapped)
    rows = []
    for i in dis:
        a, b = int(v2[i]), int(v3[i])
        other_v2, other_v3 = mapping[b], inverse[a]
        margin_v2 = margin_v3 = None
        reason = "unmatched_center"
        if other_v2 >= 0 and other_v3 >= 0:
            margin_v2 = float(np.linalg.norm(X[i] - C[other_v2]) - np.linalg.norm(X[i] - C[a]))
            margin_v3 = float(np.linalg.norm(X[i] - D[other_v3]) - np.linalg.norm(X[i] - D[b]))
            if max(abs(margin_v2), abs(margin_v3)) <= tol:
                reason = "tie_in_both"
            elif min(margin_v2, margin_v3) >= -tol:
                reason = "changed_centers"
            else:
                reason = "non_nearest_assignment"
        rows.append([i, points.crash_record_id.iloc[i], a, b, int(other_v2),
                     margin_v2, margin_v3, reason])
    diff = pd.DataFrame(rows, columns=["row_index", "crash_record_id", "v2", "v3",
        "v3_mapped_to_v2", "v2_margin_m", "v3_margin_m", "reason"])
    diff.to_csv(tables / "full_disagreements.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(dict(v3=src, v2=dst, v3_x_m=D[src, 0], v3_y_m=D[src, 1],
                      v2_x_m=C[dst, 0], v2_y_m=C[dst, 1], distance_m=center_error)
                 ).to_csv(tables / "full_center_match.csv", index=False, encoding="utf-8-sig")
    np.savez_compressed(models / "sklearn_full.npz", labels=v3, centers=D, bandwidth=h,
                        v3_to_v2=mapping)
    nearest, _ = cKDTree(C).query(X, k=2)
    summary = dict(n=len(X), bandwidth=h, seeds=len(seeds), clusters_v2=len(C),
                   clusters_v3=len(D), matched_centers=len(src), seconds_v3=seconds,
                   max_steps_v3=int(ref.n_iter_) + 1, center_error_max_m=float(center_error.max()),
                   center_error_mean_m=float(center_error.mean()),
                   ari=float(adjusted_rand_score(v2, v3)),
                   raw_id_differences=int(np.sum(v2 != v3)), aligned_differences=len(dis),
                   tie_tolerance_m=tol, possible_v2_ties=int((np.diff(nearest) <= tol).sum()),
                   disagreement_reasons=diff.reason.value_counts().to_dict(),
                   alignment="minimum total Euclidean center distance, Hungarian assignment",
                   training_sha256=meta["training_sha256"])
    print(json.dumps(summary, indent=2))
    (metrics / "validation_full.json").write_text(
        json.dumps(summary, indent=2, allow_nan=False), encoding="utf8")


if __name__ == "__main__":
    main()
