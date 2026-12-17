"""Rebuild the standalone, offline review page from the saved classifications."""
from pathlib import Path
import csv
import json
import os

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / os.environ.get("URBANSHIFT_OUTPUT", "output")

def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as fh:
        yield from csv.DictReader(fh)

def assemble():
    by_id = {}
    regions = {}
    for info in rows(OUT / "排查候选清单.csv"):
        idx = int(info["平台序号"])
        region = dict(number=idx, id=int(info["簇编号"]), n=int(info["事故数（起）"]),
                      inj=int(info["已报伤亡（人）"]), miss=int(info["缺报伤亡的事故数"]),
                      names=int(info["不同非空路名数"]), name=info["常见路名（定位参考）"],
                      common=int(info["该路名在本簇的事故数"]), points=[],
                      fr=int(info["事故数排名"]), ir=int(info["已报伤亡人数排名"] or 0),
                      lat=round(float(info["中心纬度"]), 6), lon=round(float(info["中心经度"]), 6))
        by_id[region["id"]] = region
        regions[idx] = region
    for info in rows(ROOT / "output/tables/hotspots.csv"):
        region = by_id[int(info["cluster_id"])]
        if region["number"] != int(info["rank"]):
            raise ValueError("Regenerate the inspection list before building this page.")
        region["xy"] = [round(float(info[key]), 2) for key in ("x_m","y_m")]
    labels = {r["crash_record_id"]:by_id[int(r["cluster_id"])]
              for r in rows(ROOT / "output/tables/clusters.csv")}
    for r in rows(ROOT / "data/processed/training_samples.csv"):
        v = labels.pop(r["crash_record_id"])
        # Use local offsets in metres to reduce the file size. No accident IDs in the page.
        x,y = v["xy"]
        v["points"].append([round(float(r["x_m"])-x,1),round(float(r["y_m"])-y,1),
                            int(bool(v["name"]) and r["street_name"].strip()==v["name"]),int(r["crash_hour"])])
    if labels:
        raise ValueError("Unmatched accident labels.")
    for v in regions.values():
        if len(v["points"]) != v["n"] or sum(p[2] for p in v["points"]) != v["common"]:
            raise ValueError("Incorrect counts for region "+str(v["number"]))
    geo=json.loads((ROOT / "data/map/chicago.json").read_bytes())
    streets={k:geo[k] for k in ("roads","major","rivers")}
    return [regions,streets]

if __name__=="__main__":
    values=assemble()
    src=Path(__file__).with_name("evidence.html").read_text(encoding="utf8")
    notice=(ROOT/"data/map/disclaimer.txt").read_text(encoding="utf-8-sig")
    data=json.dumps(values,ensure_ascii=False,separators=(",",":")).replace("</","<\\/")
    target=OUT/"排查演示.html"
    target.write_bytes(src.replace("/*DATA*/",data).replace("<!-- NOTICE -->",notice).encode("utf-8"))
    print(f"{len(values[0])} regions | {sum(v['n'] for v in values[0].values())} records | {target.name}")