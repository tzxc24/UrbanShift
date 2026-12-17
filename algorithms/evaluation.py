"""Shared metrics and baselines for the offline pipeline and the local application."""
from time import perf_counter

import numpy as np
from scipy.spatial.distance import cdist
from sklearn.cluster import DBSCAN, KMeans

from .meanshift import Result, _points, fit

SEED = 32


def gaussian_samples():
    """Validation fixture only. This is never mixed with the real crashes."""
    rng = np.random.default_rng(SEED)
    y = np.repeat(np.arange(3), 160)
    X = np.array([[-900, -400], [900, -400], [0, 1000]])[y]
    return X + rng.normal(0, 165, X.shape), y


def _moments(X, labels):
    counts = np.bincount(labels)
    sums = np.column_stack([np.bincount(labels, weights=v) for v in X.T])
    return sums / counts[:, None], counts


def evaluate(X, labels, sample_size=2000):
    """Euclidean internal indices, excluding noise for all three scores.

    Silhouette uses a deterministic uniform subsample of query points; each
    point's distances are to ALL non-noise members. CH and DB use every
    non-noise point. Batching avoids storing an n × n distance matrix.
    """
    X = _points(X)
    labels = np.asarray(labels)
    if labels.shape != (len(X),) or int(sample_size) < 1:
        raise ValueError("labels must match X and sample_size must be positive")
    keep = labels >= 0
    X = X[keep]
    classes, y = np.unique(labels[keep], return_inverse=True)
    n, k = len(X), len(classes)
    result = dict(n=len(labels), clusters=k, noise_ratio=float((~keep).mean()),
                  silhouette=None, calinski_harabasz=None, davies_bouldin=None,
                  silhouette_n=0)
    if not 1 < k < n:
        return result
    centroids, counts = _moments(X, y)
    diffs = X - centroids[y]
    within = np.einsum("ij,ij->", diffs, diffs)
    offsets = centroids - X.mean(axis=0)
    between = np.sum(counts[:, None] * offsets**2)
    if within > 0:
        result["calinski_harabasz"] = float(between * (n - k) / ((k - 1) * within))

    scatter = np.bincount(y, weights=np.linalg.norm(diffs, axis=1)) / counts
    maxima = []
    batch = max(1, 2_000_000 // k)
    for start in range(0, k, batch):
        rows = slice(start, start + batch)
        d = cdist(centroids[rows], centroids)
        r = np.arange(len(d))
        d[r, r + start] = np.inf
        if (d == 0).any():  # coincident centroids
            maxima = []
            break
        maxima.extend(((scatter[rows, None] + scatter) / d).max(axis=1))
    if maxima:
        result["davies_bouldin"] = float(np.mean(maxima))

    m = min(n, int(sample_size))
    query = np.random.default_rng(SEED).choice(n, m, replace=False)
    result["silhouette_n"] = m
    ordered = X[y.argsort(kind="stable")]
    starts = counts.cumsum() - counts
    batch = max(1, 2_000_000 // n)
    scores = []
    for start in range(0, m, batch):
        idx = query[start:start+batch]
        sums = np.add.reduceat(cdist(X[idx], ordered), starts, axis=1)
        local = y[idx]
        rows = np.arange(len(idx))
        a = sums[rows, local] / np.maximum(counts[local] - 1, 1)
        sums[rows, local] = np.inf
        b = (sums / counts).min(axis=1)
        denom = np.maximum(a, b)
        valid = (counts[local] > 1) & (denom > 0)
        scores.extend(np.divide(b - a, denom, where=valid, out=np.zeros(len(idx))))
    result["silhouette"] = float(np.mean(scores))
    return result


def baselines(X, k, eps=100, min_samples=15, workers=1):
    """K-means and DBSCAN with the same inputs as Mean Shift.

    DBSCAN has no native centers: we report the arithmetic mean of each
    non-noise group for display only, never for assigning its labels.
    """
    X = _points(X)
    if not 1 <= k <= len(X):
        raise ValueError("k must be between 1 and n")
    start = perf_counter()
    km = KMeans(n_clusters=int(k), random_state=SEED, n_init=1,
                init="k-means++", max_iter=300, algorithm="lloyd").fit(X)
    kmeans = Result(km.labels_, km.cluster_centers_, perf_counter() - start, int(km.n_iter_))
    start = perf_counter()
    labels = DBSCAN(eps=eps, min_samples=min_samples, algorithm="kd_tree",
                    n_jobs=workers).fit_predict(X)
    keep = labels >= 0
    groups = _moments(X[keep], labels[keep])[0] if keep.any() else np.empty((0, 2))
    dbscan = Result(labels, groups, perf_counter() - start)
    return {"K-means": kmeans, "DBSCAN": dbscan}


def compare(X, bandwidth=500, *, k=None, eps=100, min_samples=15, workers=1, **fit_params):
    ms = fit(X, bandwidth, workers=workers, **fit_params)
    others = baselines(X, len(ms.centers) if k is None else k, eps, min_samples, workers)
    return {"Mean Shift": ms, **others}
