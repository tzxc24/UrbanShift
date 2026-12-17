"""Flat-window Mean Shift in 2D. V1 is entirely NumPy; V2 uses SciPy only for search."""
from dataclasses import dataclass, field
from time import perf_counter

import numpy as np
from scipy.spatial import cKDTree


@dataclass
class Result:
    labels: np.ndarray
    centers: np.ndarray
    seconds: float
    n_iter: int = 0
    traces: list[np.ndarray] = field(default_factory=list)
    n_seeds: int = 0
    capped: int = 0
    empty_modes: int = 0


def _occupied(result):
    """Export only nonempty groups. This relabeling follows the timed fit.

    A retained peak can lie between several denser neighborhoods. If every
    point is closer to another peak, it is not an observed cluster. Preserve
    the order of surviving centers and produce contiguous integer IDs.
    """
    counts = np.bincount(result.labels, minlength=len(result.centers))
    keep = counts > 0
    if not keep.all():
        result.empty_modes = int((~keep).sum())
        result.labels = (keep.cumsum() - 1)[result.labels]
        result.centers = result.centers[keep]
    return result


def _points(X):
    X = np.ascontiguousarray(X, dtype=np.float64)
    if X.ndim != 2 or X.shape[1] != 2 or not len(X) or not np.isfinite(X).all():
        raise ValueError("X must be a finite, non-empty n × 2 array")
    return X


def seed_grid(X, h):
    """One seed per occupied h × h cell, anchored at the CRS origin.

    Every initial window contains at least one point: in two dimensions
    even the farthest corner is only h/sqrt(2) from the cell center.
    """
    return np.unique(np.rint(X / h), axis=0) * h


def _v1(X, seeds, h, tol, max_iter, trace):
    candidates = np.empty_like(seeds)
    support = np.empty(len(seeds), dtype=np.int64)
    traces = []
    iterations = capped = 0
    for i, y in enumerate(seeds):
        if trace:
            path = [y]
        for step in range(1, max_iter + 1):
            # Flat support, no down-weighting of more distant crashes.
            d = X - y
            neighbors = X[np.einsum("ij,ij->i", d, d) <= h * h]
            if not len(neighbors):
                raise ValueError("Empty window. Check seed coordinates.")
            next_y = neighbors.mean(axis=0)
            shift = np.linalg.norm(next_y - y)
            y = next_y
            if trace:
                path.append(y)
            if shift <= tol:
                break
        else:
            capped += 1
        candidates[i] = y
        support[i] = len(neighbors)
        iterations = max(iterations, step)
        if trace:
            traces.append(np.array(path))
    return candidates, support, iterations, traces, capped


def _v2(X, seeds, h, tol, max_iter, trace, workers):
    """Batch the still-moving windows and sum only their actual neighbors."""
    tree = cKDTree(X)
    Y = seeds.copy()
    active = np.arange(len(Y))
    support = np.zeros(len(Y), dtype=np.int64)
    paths = [[p.copy()] for p in seeds] if trace else []
    # Bound temporary memory even for broad windows in dense regions.
    batch = max(1, min(4096, 2_000_000 // len(X)))
    for step in range(1, max_iter + 1):
        # Adapt to the measured density after the first query.
        still_moving = []
        start = 0
        while start < len(active):
            idx = active[start:start+batch]
            old = Y[idx]
            rows = tree.query_ball_point(old, h, workers=workers, return_sorted=True)
            sizes = np.fromiter(map(len, rows), dtype=np.int64, count=len(rows))
            if np.any(sizes == 0):
                raise ValueError("Empty window. Check seed coordinates.")
            starts = sizes.cumsum() - sizes
            # reduceat performs an independent sum per row of the ragged array.
            members = np.concatenate(rows)
            new = np.add.reduceat(X[members], starts, axis=0) / sizes[:, None]
            shift = np.linalg.norm(new - old, axis=1)
            Y[idx] = new
            support[idx] = sizes
            if trace:
                for i, p in zip(idx, new):
                    paths[i].append(p.copy())
            still_moving.append(idx[shift > tol])
            start += len(idx)
            # Keep the number of neighbors per batch near/below 400k.
            batch = min(4096, max(1, int(400_000 / sizes.mean())))
        active = np.concatenate(still_moving)
        if not len(active):
            break
    return Y, support, step, [np.array(p) for p in paths], len(active)


def _modes(candidates, support, h, fast):
    """Suppress weaker candidates within h of an accepted one (non-transitive)."""
    order = np.lexsort((candidates[:, 1], candidates[:, 0], support))[::-1]
    tree = cKDTree(candidates) if fast else None
    skip = np.zeros(len(candidates), dtype=bool)
    take = []
    for i in order:
        if skip[i]:
            continue
        take.append(i)
        if fast:
            skip[tree.query_ball_point(candidates[i], h)] = True
        else:
            delta = candidates - candidates[i]
            skip |= np.einsum("ij,ij->i", delta, delta) <= h * h
    return candidates[take]


def _assign(X, centers, fast, workers):
    # Ties go to the earlier (stronger) center, independent of tree traversal.
    if fast:
        tree = cKDTree(centers)
        distance, index = tree.query(X, k=2, workers=workers)
        labels = index[:, 0].copy()
        ties = np.flatnonzero(distance[:, 0] == distance[:, 1])
        if not len(ties):
            return labels
    else:
        ties = np.arange(len(X))
        labels = np.empty(len(X), dtype=np.int64)
    chunk = max(1, 1_000_000 // len(centers))
    for start in range(0, len(ties), chunk):
        idx = ties[start:start+chunk]
        d = X[idx, None, :] - centers
        labels[idx] = np.einsum("ijk,ijk->ij", d, d).argmin(axis=1)
    return labels


def fit(X, bandwidth=500, *, grid=True, max_iter=300, tol=None, workers=1,
        version="V2", trace=False):
    """Fit and label every point, including points beyond h of their nearest mode.

    tol is an absolute displacement in input units; the default is 0.001 h.
    V3 delegates to scikit-learn with explicit seeds and its native tolerance.
    """
    start = perf_counter()
    X = _points(X)
    h = float(bandwidth)
    tol = 0.001 * h if tol is None else float(tol)
    if not np.isfinite(h) or h <= 0 or not np.isfinite(tol) or tol < 0:
        raise ValueError("Expected bandwidth > 0 and tol >= 0")
    if int(max_iter) != max_iter or max_iter < 1 or int(workers) != workers or workers < 1:
        raise ValueError("max_iter and workers must be positive integers")
    workers, max_iter = int(workers), int(max_iter)
    seeds = seed_grid(X, h) if grid else X
    if version == "V3":
        if tol != 0.001 * h or trace:
            raise ValueError("V3 has fixed tolerance and does not expose trajectories")
        from sklearn.cluster import MeanShift
        # sklearn checks the iteration counter after the update.
        model = MeanShift(bandwidth=h, seeds=seeds, cluster_all=True,
                          max_iter=max_iter - 1, n_jobs=workers).fit(X)
        return _occupied(Result(model.labels_, model.cluster_centers_, perf_counter() - start,
                                int(model.n_iter_) + 1, [], len(seeds)))
    if version not in ("V1", "V2"):
        raise ValueError("Unknown version")
    fast = version == "V2"
    common = X, seeds, h, tol, max_iter, trace
    modes, votes, steps, paths, capped = _v2(*common, workers) if fast else _v1(*common)
    centers = _modes(modes, votes, h, fast)
    labels = _assign(X, centers, fast, workers)
    return _occupied(Result(labels, centers, perf_counter() - start, steps, paths, len(seeds), capped))
