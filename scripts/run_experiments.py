"""Reproduce the six course experiments from the cleaned local CSV."""
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["OPENBLAS_NUM_THREADS"] = os.environ["MKL_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
TEMP = ROOT / "tmp"
TEMP.mkdir(exist_ok=True)
os.environ["TEMP"] = os.environ["TMP"] = str(TEMP)

import argparse
import gc
import hashlib
import json
import logging
import platform
import threading
import time
from datetime import datetime, timezone
from importlib.metadata import version as pkg_version

import numpy as np
import pandas as pd
import psutil
from pyproj import Transformer
from sklearn.metrics import adjusted_rand_score

from algorithms import SEED, baselines, evaluate, fit, gaussian_samples


SAMPLES = ROOT / "data/processed/training_samples.csv"
OUT = ROOT / "output"
MODELS, METRICS, TABLES = [OUT / sub for sub in ("models", "metrics", "tables")]
for folder in (MODELS, METRICS, TABLES):
    folder.mkdir(parents=True, exist_ok=True)
BANDWIDTH = 500
WIDTHS = [100, 200, 300, 500, 750, 1000, 1500, 2000]
WORKERS = min(4, psutil.cpu_count() or 1)
PROJECTION = Transformer.from_crs(26916, 4326, always_xy=True)
COLUMNS = ["crash_record_id", "crash_date", "crash_hour", "crash_month", "is_weekend",
           "x_m", "y_m", "injuries_total", "injuries_fatal", "street_name", "weather_condition"]


def save_json(path, obj):
    part = path.with_suffix(".json.part")
    part.write_text(json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8")
    part.replace(path)


def save_table(path, data):
    part = path.with_suffix(".csv.part")
    pd.DataFrame(data).to_csv(part, index=False, encoding="utf-8-sig")
    part.replace(path)


def hardware():
    cpu = platform.processor()
    if sys.platform == "win32":
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            cpu = winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
    return dict(cpu=cpu, physical_cores=psutil.cpu_count(logical=False),
                logical_cores=psutil.cpu_count(), memory_bytes=psutil.virtual_memory().total,
                platform=platform.platform(), python=platform.python_version(),
                versions={p: pkg_version(p) for p in
                          ["numpy", "scipy", "pandas", "scikit-learn", "pyproj", "psutil"]})


def longest_paths(r, n=24):
    """Prefer long paths, tie-breaking by net displacement."""
    paths = sorted(r.traces, key=lambda p: (len(p), np.linalg.norm(p[0] - p[-1])),
                   reverse=True)
    return [p.tolist() for p in paths[:n]]


def validate(X, dataset, truth=None):
    runs = {v: fit(X, BANDWIDTH, version=v, trace=(v == "V2"))
            for v in ("V1", "V2", "V3")}
    rows = []
    for v, r in runs.items():
        rows.append(dict(dataset=dataset, version=v, n=len(X), clusters=len(r.centers),
                         seconds=r.seconds, ari_vs_v3=adjusted_rand_score(
                             runs["V3"].labels, r.labels),
                         ari_vs_truth=None if truth is None else adjusted_rand_score(truth, r.labels),
                         n_seeds=r.n_seeds, max_steps=r.n_iter))
    logging.info("Validation %s %s", dataset, rows)
    data = dict(x_m=X[:, 0], y_m=X[:, 1], cluster_id=runs["V2"].labels,
                v1=runs["V1"].labels, v3=runs["V3"].labels)
    if truth is not None:
        data["truth"] = truth
    save_table(TABLES / f"{dataset}.csv", data)
    return rows, runs["V2"]


def sizes(r):
    return np.bincount(r.labels[r.labels >= 0], minlength=len(r.centers))


def summarize(X, r, algorithm, width):
    s = sizes(r)
    row = dict(algorithm=algorithm, bandwidth=width, **evaluate(X, r.labels),
               seconds=r.seconds, max_size=int(s.max()) if len(s) else None,
               median_size=float(np.median(s)) if len(s) else None,
               mean_size=float(s.mean()) if len(s) else None, n_seeds=r.n_seeds,
               max_steps=r.n_iter, capped=r.capped,
               singletons=int((s == 1).sum()), empty_modes=r.empty_modes)
    logging.info("Results %s", row)
    return row


def center_frame(r):
    x, y = r.centers.T
    lon, lat = PROJECTION.transform(x, y)
    return pd.DataFrame(dict(cluster_id=np.arange(len(x)), x_m=x, y_m=y,
                             latitude=lat, longitude=lon, count=sizes(r)))


def common_street(streets):
    values = streets.dropna().mode()
    return values.iloc[0] if len(values) else "UNKNOWN"


def hotspot_table(df, r):
    details = center_frame(r)
    grouped = df.groupby(r.labels, sort=True)
    for col in ("injuries_total", "injuries_fatal"):
        details[col] = grouped[col].sum(min_count=1).astype("Int64")
        details[col + "_missing"] = details["count"] - grouped[col].count()
    details["street_name"] = grouped["street_name"].agg(common_street)
    details = details.sort_values(["count", "cluster_id"], ascending=[False, True])
    details.insert(0, "rank", np.arange(1, len(details) + 1))
    assert details["count"].sum() == len(df)
    assert details["injuries_total"].sum() == df["injuries_total"].sum()
    save_table(TABLES / "hotspots.csv", details)
    logging.info("Highest-volume clusters\n%s", details.head(5).to_string(index=False))


def run_main(df, X):
    """Experiments 2–4. Each label column is aligned to training_samples.csv."""
    main = fit(X, BANDWIDTH, workers=WORKERS, trace=True)
    hotspot_table(df, main)
    np.savez_compressed(MODELS / "meanshift.npz", centers=main.centers, labels=main.labels,
                        bandwidth=BANDWIDTH, tol=BANDWIDTH / 1000,
                        max_iter=300, workers=WORKERS, grid=True)
    ms = summarize(X, main, "Mean Shift", BANDWIDTH)
    rows, ids, centers = [], {}, []
    for h in WIDTHS:
        current = main if h == BANDWIDTH else fit(X, h, workers=WORKERS)
        rows.append(ms if current is main else summarize(X, current, "Mean Shift", h))
        ids[f"h{h}"] = current.labels
        centers.append(center_frame(current).assign(bandwidth=h))
    save_table(METRICS / "bandwidth.csv", rows)
    save_table(TABLES / "bandwidth_labels.csv", ids)
    save_table(TABLES / "bandwidth_centers.csv", pd.concat(centers))
    alt = baselines(X, len(main.centers), workers=WORKERS)
    save_table(TABLES / "clusters.csv", dict(crash_record_id=df.crash_record_id,
        cluster_id=main.labels, kmeans=alt["K-means"].labels, dbscan=alt["DBSCAN"].labels))
    save_table(TABLES / "comparison_centers.csv", pd.concat(
        [center_frame(run).assign(algorithm=name)
         for name, run in {"Mean Shift": main, **alt}.items()]))
    save_table(METRICS / "comparison.csv",
               [ms] + [summarize(X, r, name, None) for name, r in alt.items()])
    return main


def strata(df):
    hour = df.crash_hour
    daytime = hour.between(6, 17)
    yield "daylight", "day", daytime
    yield "daylight", "night", ~daytime
    yield "peak", "am", hour.between(7, 9)
    yield "peak", "pm", hour.between(16, 18)
    yield "weekday", "weekday", df.is_weekend == 0
    yield "weekday", "weekend", df.is_weekend == 1
    for m in range(1, 13):
        yield "month", str(m), df.crash_month == m
    weather = df.weather_condition.fillna("MISSING")
    for w in weather.value_counts().index:
        yield "weather", w, weather == w


def temporal(df, X):
    """Refit windows on each subset; labels are local to a (group, value)."""
    tables, rows = [], []
    for group, value, mask in strata(df):
        n = int(mask.sum())
        if not n:
            continue
        r = fit(X[mask], BANDWIDTH, workers=WORKERS)
        centers = center_frame(r).assign(group=group, value=value)
        tables.append(centers)
        best = centers["count"].idxmax()
        top = int(centers.loc[best, "count"])
        streets = df.loc[mask, "street_name"].iloc[r.labels == best]
        rows.append(dict(group=group, value=value, n=n, clusters=len(centers),
                         top_count=top, top_share=top/n, street_name=common_street(streets),
                         x_m=float(centers.loc[best, "x_m"]), y_m=float(centers.loc[best, "y_m"]),
                         seconds=r.seconds, cluster_id=int(best), empty_modes=r.empty_modes))
    save_table(TABLES / "temporal.csv", rows)
    save_table(TABLES / "temporal_centers.csv", pd.concat(tables))
    logging.info("Temporal: %d separate fits", len(rows))



def benchmark_one(X, version, workers, repeats):
    """Median wall time, cumulative CPU fraction, sampled peak process RSS."""
    gc.collect()
    proc = psutil.Process()
    stop = threading.Event()
    rss = [proc.memory_info().rss]

    def poll():
        while not stop.wait(0.01):
            rss.append(proc.memory_info().rss)

    monitor = threading.Thread(target=poll, daemon=True)
    monitor.start()
    times = []
    cpu0 = proc.cpu_times()
    t0 = time.perf_counter()
    try:
        # Minimize the effect of Windows CPU clock quantization on short runs.
        while len(times) < repeats or sum(times) < 0.2:
            model = fit(X, BANDWIDTH, version=version, workers=workers)
            times.append(model.seconds)
        elapsed = time.perf_counter() - t0
        cpu1 = proc.cpu_times()
        rss.append(proc.memory_info().rss)
    finally:
        stop.set()
        monitor.join()
    cpu_seconds = cpu1.user + cpu1.system - cpu0.user - cpu0.system
    cpu_percent = 100 * cpu_seconds / elapsed / (psutil.cpu_count() or 1)
    return dict(version=version, n=len(X), workers=workers, seconds=float(np.median(times)),
                cpu_percent=cpu_percent, peak_mb=max(rss) / (1024**2),
                clusters=len(model.centers), n_seeds=model.n_seeds, empty_modes=model.empty_modes,
                repeats=len(times), min_seconds=min(times), max_seconds=max(times)), times


def benchmark(X, permutation, repeats):
    """Nested row subsets keep the exact sample fixed across all variants."""
    rows, timings = [], []
    jobs = [("V1", 1), ("V3", 1)] + [
        ("V2", w) for w in (1, 2, 4, 8) if w <= (psutil.cpu_count() or 1)]
    for n in (1000, 5000, 10000, 20000, 50000, 100000):
        if n > len(X):
            continue
        subset = X[permutation[:n]]
        baseline = None
        for v, workers in jobs:
            row, raw = benchmark_one(subset, v, workers, repeats)
            if v == "V1":
                baseline = row["seconds"]
            row["speedup"] = baseline / row["seconds"]
            rows.append(row)
            logging.info("Benchmark %s", row)
            for i, seconds in enumerate(raw):
                timings.append(dict(version=v, n=n, workers=workers, trial=i+1, seconds=seconds))
        save_table(METRICS / "performance.csv", rows)
        save_table(METRICS / "performance_runs.csv", timings)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=3, help="minimum performance trials")
    args = parser.parse_args()
    if not 1 <= args.repeats <= 100:
        parser.error("repeats must be in 1..100")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s",
                        handlers=[logging.FileHandler(METRICS / "experiments.log", encoding="utf8"),
                                  logging.StreamHandler()])
    if not SAMPLES.is_file():
        raise FileNotFoundError(f"Missing {SAMPLES}. Run scripts/preprocess.py first.")
    df = pd.read_csv(SAMPLES, usecols=COLUMNS, encoding="utf-8-sig")
    if df.crash_record_id.isna().any() or df.crash_record_id.duplicated().any():
        raise ValueError("Training rows must have unique, non-null crash IDs")
    X = np.ascontiguousarray(df[["x_m", "y_m"]].to_numpy(dtype=float))
    permutation = np.random.default_rng(SEED).permutation(len(X))
    meta = {
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "seed": SEED, "hardware": hardware(), "n": len(X),
        "training_sha256": hashlib.sha256(SAMPLES.read_bytes()).hexdigest(),
        "features": ["x_m", "y_m"], "crs": "EPSG:26916", "units": "m",
        "algorithm": "Mean Shift V2", "kernel": "flat", "bandwidth": BANDWIDTH,
        "bandwidths": WIDTHS, "tol": 0.001 * BANDWIDTH, "max_iter": 300,
        "workers": WORKERS, "grid": True, "cluster_all": True,
        "seeds": "one center per occupied h-by-h grid cell, origin (0,0), nearest even",
        "update": "neighbors at distance <= h; arithmetic mean; stop at shift <= 0.001*h",
        "merge": "descending (final window count,x,y); suppress candidates <=h apart",
        "assignment": "nearest retained mode; exact ties prefer the earlier mode in V1/V2",
        "export": "After timing, omit unoccupied modes and renumber surviving modes without gaps.",
        "kmeans": {"init": "k-means++", "n_init": 1, "max_iter": 300, "algorithm": "lloyd"},
        "dbscan": {"eps": 100, "min_samples": 15, "algorithm": "kd_tree"},
        "metrics": "Ignore -1 noise for all internal metrics. CH/DB use all eligible rows. "
                   "Silhouette uses up to 2000 seeded query points against all eligible rows. "
                   "Blank scores indicate undefined metrics.",
        "time_groups": "Local time day [06,18), night otherwise, am [07,10), pm [16,19); "
                       "weekday Monday-Friday; month and weather from each crash.",
        "gaussian": {"means": [[-900, -400], [900, -400], [0, 1000]], "sigma": 165,
                     "n_per_group": 160, "bandwidth": BANDWIDTH},
        "benchmark": {"minimum_repeats": args.repeats, "minimum_cumulative_seconds": 0.2,
                      "sample": "prefix of numpy default_rng(32).permutation(n)",
                      "seconds": "median fit time including seeds, merge and assignment",
                      "speedup": "V1 seconds / current seconds, same rows, bandwidth=500",
                      "cpu_percent": "process CPU time / elapsed / logical cores * 100",
                      "peak_mb": "peak process RSS (MiB), sampled every 10 ms and endpoints",
                      "OMP_NUM_THREADS": 1, "BLAS_threads": 1}
    }
    logging.info("Run parameters %s", meta)
    gx, truth = gaussian_samples()
    validation, synthetic = validate(gx, "gaussian", truth)
    real_rows, _ = validate(X[permutation[:5000]], "real_subset")
    save_table(METRICS / "validation.csv", validation + real_rows)
    main_fit = run_main(df, X)
    save_json(MODELS / "trajectories.json", dict(
        gaussian=longest_paths(synthetic), real=longest_paths(main_fit)))
    meta.update(clusters=len(main_fit.centers), seconds=main_fit.seconds, n_seeds=main_fit.n_seeds,
                max_steps=main_fit.n_iter, capped=main_fit.capped)
    meta["kmeans"]["k"] = len(main_fit.centers)
    save_json(MODELS / "parameters.json", meta)
    temporal(df, X)
    benchmark(X, permutation, args.repeats)
    meta["finished_utc"] = datetime.now(timezone.utc).isoformat()
    save_json(MODELS / "parameters.json", meta)
    logging.info("Completed all six experiments.")


if __name__ == "__main__":
    main()
