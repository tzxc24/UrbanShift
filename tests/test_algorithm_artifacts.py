"""End-to-end integrity checks against saved outputs. No artificial data replacement."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy.spatial import cKDTree
from sklearn.metrics import adjusted_rand_score

from algorithms import gaussian_samples

ROOT = Path(__file__).resolve().parents[1]
TRAIN = ROOT / "data/processed/training_samples.csv"
TABLES = ROOT / "output/tables"
MODELS = ROOT / "output/models"
METRICS = ROOT / "output/metrics"

pytestmark = pytest.mark.skipif(
    not (MODELS / "parameters.json").exists(), reason="Run scripts/run_experiments.py first")


@pytest.fixture(scope="module")
def data():
    return pd.read_csv(TRAIN, usecols=["crash_record_id", "x_m", "y_m", "injuries_total",
                                       "injuries_fatal", "street_name"])


def test_saved_model_and_training_alignment(data):
    meta = json.loads((MODELS / "parameters.json").read_text(encoding="utf8"))
    assert hashlib.sha256(TRAIN.read_bytes()).hexdigest() == meta["training_sha256"]
    csv = pd.read_csv(TABLES / "clusters.csv")
    assert csv.crash_record_id.equals(data.crash_record_id)
    features = data[["x_m", "y_m"]].to_numpy()
    with np.load(MODELS / "meanshift.npz", allow_pickle=False) as model:
        np.testing.assert_array_equal(model["labels"], csv.cluster_id)
        assert model["bandwidth"] == meta["bandwidth"]
        assert len(model["centers"]) == meta["clusters"]
        tree = cKDTree(model["centers"])
        nearest, _ = tree.query(features)
        assigned = np.linalg.norm(features - model["centers"][model["labels"]], axis=1)
        np.testing.assert_allclose(nearest, assigned, rtol=0, atol=1e-8)
        assert not tree.query_pairs(meta["bandwidth"])


def test_all_trajectories_are_flat_window_updates(data):
    meta = json.loads((MODELS / "parameters.json").read_text(encoding="utf8"))
    tracks = json.loads((MODELS / "trajectories.json").read_text(encoding="utf8"))
    for key, X in (("gaussian", gaussian_samples()[0]),
                   ("real", data[["x_m", "y_m"]].to_numpy())):
        tree = cKDTree(X)
        assert tracks[key]
        for points in tracks[key]:
            path = np.asarray(points)
            assert len(path) >= 2
            for p, q in zip(path, path[1:]):
                ids = tree.query_ball_point(p, meta["bandwidth"])
                np.testing.assert_allclose(q, X[ids].mean(axis=0), atol=2e-7, rtol=0)
            if len(path) <= meta["max_iter"]:
                assert np.linalg.norm(path[-1] - path[-2]) <= meta["tol"]


def test_hotspot_aggregates_preserve_unknowns(data):
    labels = pd.read_csv(TABLES / "clusters.csv", usecols=["cluster_id"]).cluster_id
    hot = pd.read_csv(TABLES / "hotspots.csv").set_index("cluster_id")
    assert hot["count"].is_monotonic_decreasing
    groups = data.groupby(labels)
    hot = hot.sort_index()
    np.testing.assert_array_equal(hot["count"], groups.size())
    for col in ("injuries_total", "injuries_fatal"):
        np.testing.assert_allclose(hot[col], groups[col].sum(min_count=1), equal_nan=True)
        np.testing.assert_array_equal(hot[col + "_missing"], groups.size() - groups[col].count())
    check = groups["street_name"].apply(lambda s: s.mode().iloc[0] if s.notna().any() else "UNKNOWN")
    np.testing.assert_array_equal(hot["street_name"], check)


def test_all_bandwidths_and_comparison(data):
    labels = pd.read_csv(TABLES / "bandwidth_labels.csv")
    centers = pd.read_csv(TABLES / "bandwidth_centers.csv")
    for row in pd.read_csv(METRICS / "bandwidth.csv").itertuples():
        subset = centers[centers.bandwidth == row.bandwidth].sort_values("cluster_id")
        assert row.clusters == len(subset)
        assert row.n == len(data) == subset["count"].sum()
        np.testing.assert_array_equal(subset["count"], np.bincount(labels[f"h{row.bandwidth}"]))
    ids = pd.read_csv(TABLES / "clusters.csv")
    np.testing.assert_array_equal(labels.h500, ids.cluster_id)
    metrics = pd.read_csv(METRICS / "comparison.csv").set_index("algorithm")
    for algo, col in (("Mean Shift", "cluster_id"), ("K-means", "kmeans"), ("DBSCAN", "dbscan")):
        y = ids[col]
        assert metrics.loc[algo, "clusters"] == y[y >= 0].nunique()
        assert metrics.loc[algo, "noise_ratio"] == pytest.approx((y < 0).mean())


def test_temporal_fits_and_sample_totals(data):
    groups = pd.read_csv(TABLES / "temporal.csv").set_index(["group", "value"]).sort_index()
    centers = pd.read_csv(TABLES / "temporal_centers.csv").groupby(["group", "value"])["count"]
    np.testing.assert_array_equal(groups.n, centers.sum())
    np.testing.assert_array_equal(groups.top_count, centers.max())
    np.testing.assert_array_equal(groups.clusters, centers.size())
    for group in ["month", "daylight", "weekday", "weather"]:
        assert groups.loc[group].n.sum() == len(data)


def test_validation_ari_is_recoverable():
    summary = pd.read_csv(METRICS / "validation.csv")
    for row in summary.itertuples():
        labels = pd.read_csv(TABLES / f"{row.dataset}.csv")
        selected = labels[{"V1": "v1", "V2": "cluster_id", "V3": "v3"}[row.version]]
        assert row.ari_vs_v3 == pytest.approx(adjusted_rand_score(labels.v3, selected))
        if row.dataset == "gaussian":
            assert row.ari_vs_truth == pytest.approx(adjusted_rand_score(labels.truth, selected))
        else:
            assert np.isnan(row.ari_vs_truth)


def test_performance_medians_and_speedups():
    params = json.loads((MODELS / "parameters.json").read_text(encoding="utf8"))
    if "finished_utc" not in params:
        pytest.skip("Performance measurements are in progress")
    keys = ["version", "n", "workers"]
    raw = pd.read_csv(METRICS / "performance_runs.csv").groupby(keys)["seconds"]
    table = pd.read_csv(METRICS / "performance.csv").set_index(keys).sort_index()
    np.testing.assert_allclose(raw.median(), table.seconds)
    np.testing.assert_array_equal(raw.size(), table.repeats)
    for key, row in table.iterrows():
        expected = table.loc[("V1", key[1], 1), "seconds"] / row.seconds
        assert expected == pytest.approx(row.speedup)
        assert row.peak_mb > 0 and 0 <= row.cpu_percent <= 100



def test_independent_full_reference_alignment():
    summary_path = METRICS / "validation_full.json"
    if not summary_path.exists():
        pytest.skip("Run scripts/validate_full.py for the full reference audit")
    summary = json.loads(summary_path.read_text(encoding="utf8"))
    assert summary["training_sha256"] == hashlib.sha256(TRAIN.read_bytes()).hexdigest()
    with np.load(MODELS / "meanshift.npz", allow_pickle=False) as v2, \
            np.load(MODELS / "sklearn_full.npz", allow_pickle=False) as v3:
        mapping = v3["v3_to_v2"]
        comparable = mapping >= 0
        error = np.linalg.norm(
            v3["centers"][comparable] - v2["centers"][mapping[comparable]], axis=1)
        assert summary["matched_centers"] == int(comparable.sum())
        assert summary["center_error_max_m"] == pytest.approx(error.max(), abs=1e-12)
        assert summary["ari"] == pytest.approx(adjusted_rand_score(v2["labels"], v3["labels"]))
        rows = np.flatnonzero(v2["labels"] != mapping[v3["labels"]])
        assert len(rows) == summary["aligned_differences"]
        np.testing.assert_array_equal(rows, pd.read_csv(TABLES / "full_disagreements.csv").row_index)


def test_bandwidth_reproduction_and_nonempty_export(data):
    from algorithms import fit
    saved = pd.read_csv(TABLES / "bandwidth_labels.csv")
    scores = pd.read_csv(METRICS / "bandwidth.csv").set_index("bandwidth")
    for h in (100, 500):
        run = fit(data[["x_m", "y_m"]].to_numpy(), h, workers=1)
        assert np.bincount(run.labels).min() >= 1
        assert run.empty_modes == scores.loc[h, "empty_modes"]
        assert len(run.centers) == scores.loc[h, "clusters"]
        np.testing.assert_array_equal(saved[f"h{h}"], run.labels)
