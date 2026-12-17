"""Regression tests for the three implementations, metrics and UI entry points."""
import numpy as np
import pytest
from scipy.spatial.distance import cdist
from sklearn.metrics import (adjusted_rand_score, calinski_harabasz_score,
                             davies_bouldin_score, silhouette_score)

from algorithms import compare, evaluate, fit, gaussian_samples, seed_grid


def test_reference_modes_and_known_groups():
    X, y = gaussian_samples()
    runs = [fit(X, version=v) for v in ("V1", "V2", "V3")]
    for run in runs:
        assert run.centers.shape == (3, 2)
        assert adjusted_rand_score(run.labels, y) == 1
        assert np.allclose(run.centers, runs[-1].centers, atol=1e-8, rtol=0)
        assert np.all(cdist(run.centers, run.centers)[np.triu_indices(3, 1)] > 500)


@pytest.mark.parametrize("version", ["V1", "V2"])
def test_path_contains_every_update_and_ends_in_stationary_window(version):
    X, _ = gaussian_samples()
    model = fit(X, trace=True, version=version, workers=2)
    assert len(model.traces) == len(seed_grid(X, 500)) == model.n_seeds
    assert max(len(path)-1 for path in model.traces) == model.n_iter
    for path in model.traces:
        for p, q in zip(path, path[1:]):
            neighbors = X[np.linalg.norm(X - p, axis=1) <= 500]
            np.testing.assert_allclose(q, neighbors.mean(axis=0), atol=1e-8)
        assert np.linalg.norm(path[-1] - path[-2]) <= 0.5


@pytest.mark.parametrize("version", ["V1", "V2", "V3"])
def test_radius_boundary_and_duplicate_mass(version):
    points = [[0, 0], [0, 0], [3, 4], [30, 0]]
    r = fit(points, 5, grid=False, version=version)
    assert r.labels.tolist() == [0, 0, 0, 1]
    np.testing.assert_allclose(r.centers, [[1, 4 / 3], [30, 0]])


def test_no_grid_iteration_cap_and_parallel_consistency():
    X, _ = gaussian_samples()
    for v in ("V1", "V2"):
        run = fit(X[:100], max_iter=1, grid=False, trace=True, version=v)
        assert run.capped > 0
        assert run.n_iter == 1 and run.n_seeds == 100
    ref = fit(X)
    par = fit(X, workers=2)
    np.testing.assert_array_equal(ref.labels, par.labels)
    np.testing.assert_array_equal(ref.centers, par.centers)


def test_evaluation_matches_sklearn_after_noise_exclusion():
    X, y = gaussian_samples()
    y[::5] = -1
    y[3] = 4  # singleton
    p = evaluate(X, y)
    assert p['clusters'] == 4 and p['noise_ratio'] == 0.2
    X, y = X[y >= 0], y[y >= 0]
    for key, metric in (("silhouette", silhouette_score),
                        ("calinski_harabasz", calinski_harabasz_score),
                        ("davies_bouldin", davies_bouldin_score)):
        assert p[key] == pytest.approx(metric(X, y), abs=1e-8)


@pytest.mark.parametrize("labels", [[0, 0], [-1, -1], [0, 1], [0, -1]])
def test_undefined_indices_return_none(labels):
    p = evaluate([[1, 3], [3, 4]], labels)
    for key in ["silhouette", "calinski_harabasz", "davies_bouldin"]:
        assert p[key] is None


@pytest.mark.parametrize("kw", [dict(bandwidth=0), dict(bandwidth=np.nan), dict(tol=-1),
                                dict(max_iter=0), dict(version="unknown"), dict(workers=0)])
def test_invalid_parameters(kw):
    with pytest.raises(ValueError):
        fit([[1, 3]], **kw)


def test_all_baselines_use_the_same_sample_rows():
    X, _ = gaussian_samples()
    outputs = compare(X, 500, k=4, eps=0.01, min_samples=2)
    assert all(len(r.labels) == len(X) for r in outputs.values())
    assert len(outputs['K-means'].centers) == 4
    assert len(outputs['Mean Shift'].centers) == 3
    assert outputs['DBSCAN'].centers.shape == (0, 2)
    assert (outputs['DBSCAN'].labels == -1).all()
