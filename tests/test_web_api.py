"""End-to-end checks against a loopback-only service on a free port."""
from contextlib import closing
import json
import socket
import threading
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import numpy as np
import pytest
import uvicorn

from backend.app import app, samples


@pytest.fixture(scope="module")
def api():
    with closing(socket.socket()) as sock:
        sock.bind(("127.0.0.1", 0))
        origin = "http://127.0.0.1:%s" % sock.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        start = time.monotonic()
        try:
            while not server.started and time.monotonic() - start < 15:
                time.sleep(0.02)
            assert server.started

            def fetch(path, params=None, expected=200):
                data = None if params is None else json.dumps(params).encode()
                req = Request(origin + path, data=data, headers={"Content-Type": "application/json"})
                try:
                    response = urlopen(req, timeout=60)
                except HTTPError as exc:
                    response = exc
                with response:
                    assert response.status == expected
                    if "application/json" in response.headers.get("Content-Type", ""):
                        return json.loads(response.read())
                    return response.read()

            yield fetch
        finally:
            server.should_exit = True
            thread.join(10)


def test_read_only_assets(api):
    assert api("/api/health") == {"service": "UrbanShift", "ready": True}
    assert "UrbanShift" in api("/").decode()
    assert "City of Chicago" in api("/api/disclaimer")["notice"]
    geo = api("/api/map")
    assert geo["crs"] == "EPSG:26916" and geo["roads"] and geo["major"]
    assert len(geo["labels"]) == 77


def test_snapshot_matches_offline_results(api):
    obj = api("/api/data")
    assert obj["n"] == len(samples()) == sum(r["count"] for r in obj["centers"])
    labels = np.array(obj["cluster_id"])
    assert np.array_equal(np.bincount(labels),
                          [r["count"] for r in sorted(obj["centers"], key=lambda c: c["cluster_id"])])
    assert all(len(obj[k]) == obj["n"] for k in ("inj", "x", "y", "kmeans", "dbscan", "h", "m", "w"))
    assert np.isclose(np.mean(np.array(obj["dbscan"]) < 0), obj["metrics"][-1]["noise_ratio"])


def test_experiment_inputs_and_downloads(api):
    lab = api("/api/lab")
    bench = api("/api/benchmarks")
    assert len(lab["gaussian"]["x"]) == 3 * bench["parameters"]["gaussian"]["n_per_group"]
    assert lab["starts"]["real"] and lab["starts"]["gaussian"]
    assert set(r["version"] for r in bench["performance"]) == {"V1", "V2", "V3"}
    assert "hotspots.csv" in api("/api/files")
    assert b"cluster_id" in api("/api/file/hotspots.csv")
    api("/api/file/app.py", expected=404)


def test_inspection_page_and_candidate_download(api):
    from pathlib import Path

    output = Path(__file__).resolve().parents[1] / "output"
    assert api("/inspection?region=3") == (output / "排查演示.html").read_bytes()
    assert "inspection.csv" in api("/api/files")
    assert api("/api/file/inspection.csv") == (output / "排查候选清单.csv").read_bytes()


@pytest.mark.parametrize("bad", [{"bandwidth": 0}, {"n": 20001, "comparison": True},
                                  {"grid": False, "n": 10001}, {"k": 1100, "n": 1000},
                                  {"workers": 0}, {"unknown_option": 42}])
def test_guardrails(api, bad):
    assert api("/api/run", bad, expected=422)["detail"]


def test_live_fit_and_comparison(api):
    params = {"n": 1200, "bandwidth": 750, "grid": False, "max_iter": 8, "tol": .25, "workers": 2}
    ms = api("/api/run", params)
    comp = api("/api/run", {**params, "comparison": True, "k": 48, "eps": 175, "min_samples": 4})
    assert len(ms["results"]) == 1 and len(comp["results"]) == 3
    assert ms["indices"] == comp["indices"]
    assert len(set(ms["indices"])) == params["n"]
    assert ms["results"][0]["labels"] == comp["results"][0]["labels"]
    assert comp["results"][0]["metrics"]["max_steps"] <= params["max_iter"]
    assert comp["results"][1]["metrics"]["clusters"] == 48
    for run in comp["results"]:
        assert len(run["labels"]) == run["metrics"]["n"] == params["n"]
        assert run["metrics"]["clusters"] == len(run["centers"])
        assert run["metrics"]["seconds"] > 0


def test_undefined_scores_are_null(api):
    run = api("/api/run", dict(n=100, comparison=True, k=10, eps=10, min_samples=100))["results"][-1]
    assert run["metrics"]["clusters"] == 0
    assert all(run["metrics"][key] is None for key in ("silhouette", "calinski_harabasz", "davies_bouldin"))
