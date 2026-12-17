"""Offline read-only analysis service for the 2025 Chicago crash study."""
from __future__ import annotations

import os
import gzip
import json
from functools import lru_cache
from pathlib import Path
from threading import Lock
from typing import Any

os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"

import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from threadpoolctl import threadpool_limits

from algorithms import compare, evaluate, fit

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
METRICS = OUT / "metrics"
TABLES = OUT / "tables"
SAMPLES = ROOT / "data/processed/training_samples.csv"
MAP = ROOT / "data/map/chicago.json"
SEED = 32
app = FastAPI(title="UrbanShift", docs_url=None, redoc_url=None, openapi_url=None)
_compute = Lock()


def read_rows(path: Path):
    return pd.read_csv(path).replace({np.nan: None}).to_dict("records")


@lru_cache(maxsize=1)
def samples():
    columns = ["x_m", "y_m", "crash_record_id", "crash_month", "crash_hour", "is_weekend",
               "injuries_total", "injuries_fatal", "street_name", "weather_condition"]
    return pd.read_csv(SAMPLES, usecols=columns, dtype={"crash_record_id": str})


def cached_json(obj):
    data = json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
    return gzip.compress(data, compresslevel=2)


def zipped(request, compressed):
    if "gzip" in request.headers.get("accept-encoding", ""):
        return Response(compressed, media_type="application/json",
                        headers={"Content-Encoding": "gzip", "Vary": "Accept-Encoding"})
    return Response(gzip.decompress(compressed), media_type="application/json")


@lru_cache(maxsize=1)
def dataset():
    df = samples()
    labels = pd.read_csv(TABLES / "clusters.csv", dtype={"crash_record_id": str})
    if not labels["crash_record_id"].equals(df["crash_record_id"]):
        raise HTTPException(409, "训练样本与聚类标签顺序不一致，请先重新运行实验。")
    payload = {"n": len(df), "year": 2025, "centers": read_rows(TABLES / "hotspots.csv"),
               "metrics": read_rows(METRICS / "comparison.csv"),
               "bandwidths": read_rows(METRICS / "bandwidth.csv")}
    params = json.loads((OUT / "models/parameters.json").read_text(encoding="utf-8-sig"))
    payload["parameters"] = {k: params[k] for k in ("bandwidth", "dbscan", "kmeans", "tol", "workers", "max_iter")}
    for key, col in [("m", "crash_month"), ("h", "crash_hour"), ("w", "is_weekend"),
                     ("inj", "injuries_total"), ("fatal", "injuries_fatal")]:
        # Missing injury totals are kept distinct from observed zero.
        payload[key] = df[col].fillna(-1).astype(int).tolist()
    for key, col in [("street", "street_name"), ("weather", "weather_condition")]:
        codes, values = pd.factorize(df[col].fillna("UNKNOWN"))
        payload[key + "Names"] = values.tolist()
        payload[key] = codes.tolist()
    for key in ["x", "y"]:
        payload[key] = df[key + "_m"].tolist()
    for key in ["cluster_id", "kmeans", "dbscan"]:
        payload[key] = labels[key].astype(int).tolist()
    return cached_json(payload)


@app.get("/api/disclaimer")
def disclaimer():
    return {"notice": (ROOT / "data/map/disclaimer.txt").read_text(encoding="utf-8-sig")}


@app.get("/api/health")
def health():
    return {"service": "UrbanShift", "ready": all(p.is_file() for p in
            [SAMPLES, MAP, TABLES / "clusters.csv", TABLES / "hotspots.csv",
             METRICS / "comparison.csv", METRICS / "bandwidth.csv"])}


@app.get("/api/data")
def data(request: Request):
    return zipped(request, dataset())


@lru_cache(maxsize=1)
def map_data():
    return gzip.compress(MAP.read_bytes(), compresslevel=3)


@app.get("/api/map")
def map_json(request: Request):
    return zipped(request, map_data())


@app.get("/api/lab")
def lab():
    df = pd.read_csv(TABLES / "gaussian.csv")
    traces = json.loads((OUT / "models/trajectories.json").read_text(encoding="utf-8-sig"))
    return {"gaussian": {"x": df.x_m.tolist(), "y": df.y_m.tolist()},
            "starts": {k: [trace[0] for trace in traces[k] if trace] for k in ("real", "gaussian")}}


@app.get("/api/benchmarks")
def benchmarks():
    return {"performance": read_rows(METRICS / "performance.csv"),
            "validation": read_rows(METRICS / "validation.csv"),
            "parameters": json.loads((OUT / "models/parameters.json").read_text(encoding="utf-8-sig"))}


class Params(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    n: int = Field(default=5000, ge=100, le=200000)
    bandwidth: int = Field(default=500, ge=100, le=2000)
    max_iter: int = Field(default=300, ge=1, le=500)
    tol: float = Field(default=0.5, ge=0.01, le=100)
    workers: int = Field(default=1, ge=1, le=16)
    grid: bool = True
    comparison: bool = False
    eps: int = Field(default=150, ge=10, le=300)
    min_samples: int = Field(default=10, ge=2, le=100)
    k: int | None = Field(default=None, ge=2, le=2000)


def calculate(p: Params) -> dict[str, Any]:
    df = samples()
    if p.n > len(df):
        raise HTTPException(422, "样本量超过有效事故数。")
    if p.comparison and p.n > 20000:
        raise HTTPException(422, "交互式多算法对比最多抽取 20,000 条，请降低样本量。")
    if not p.grid and p.n > 10000:
        raise HTTPException(422, "逐点初始化最多抽取 10,000 条，请开启网格种子或降低样本量。")
    if p.k and p.k > p.n:
        raise HTTPException(422, "K 不能超过样本数。")
    idx = np.arange(len(df)) if p.n == len(df) else np.random.default_rng(SEED).permutation(len(df))[:p.n]
    X = df[["x_m", "y_m"]].to_numpy(dtype=float)[idx]
    kw = dict(bandwidth=p.bandwidth, grid=p.grid, max_iter=p.max_iter, tol=p.tol, workers=p.workers)
    if p.comparison:
        runs = compare(X, k=p.k, eps=p.eps, min_samples=p.min_samples, **kw)
    else:
        runs = {"Mean Shift": fit(X, **kw)}
    results = []
    for algorithm, r in runs.items():
        metrics = evaluate(X, r.labels, sample_size=2000)
        results.append({"algorithm": algorithm, "metrics": {**metrics, "seconds": float(r.seconds),
                        "capped": int(r.capped), "max_steps": int(r.n_iter)},
                        "labels": r.labels.tolist(), "centers": r.centers.tolist()})
    params = p.model_dump()
    if not p.comparison:
        for key in ("eps", "k", "min_samples"):
            params[key] = None
    return {"indices": idx.tolist(), "parameters": params, "results": results}


@app.post("/api/run")
def run(p: Params):
    # Serialize BLAS changes and prevent simultaneous high-memory jobs.
    if not _compute.acquire(blocking=False):
        raise HTTPException(409, "上一组实验仍在计算中，请稍后再试。")
    try:
        with threadpool_limits(limits=1):
            return calculate(p)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    finally:
        _compute.release()


FILES = {f"{key}.csv": directory / f"{key}.csv" for directory, keys in (
    (TABLES, ("clusters", "hotspots", "temporal", "temporal_centers", "bandwidth_labels", "bandwidth_centers")),
    (METRICS, ("performance", "bandwidth", "comparison", "validation"))) for key in keys}
FILES["parameters.json"] = OUT / "models/parameters.json"
FILES["inspection.csv"] = OUT / "排查候选清单.csv"


@app.get("/inspection")
def inspection():
    page = OUT / "排查演示.html"
    if not page.is_file():
        raise HTTPException(404, "排查演示页缺失，请重建排查清单和演示页。")
    return FileResponse(page, media_type="text/html", headers={"Cache-Control": "no-cache"})


@app.get("/api/files")
def file_list():
    return [f for f, p in FILES.items() if p.is_file()] + sorted(p.name for p in (OUT / "figures").glob("*.png"))


@app.get("/api/file/{name}")
def file_download(name: str):
    p = FILES.get(name)
    if p is None and name.endswith(".png") and name in {p.name for p in (OUT / "figures").glob("*.png")}:
        p = OUT / "figures" / name
    if not p or not p.is_file():
        raise HTTPException(404)
    return FileResponse(p, filename=name)


app.mount("/", StaticFiles(directory=ROOT / "frontend", html=True), name="client")
