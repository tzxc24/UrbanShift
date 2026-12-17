"""Download and project public Chicago vector reference layers for offline use.

python scripts/download_map.py [--refresh]   # cached, checksum-validated output
The 6imu-meau map returns empty features; pr57-gg9e is its underlying official
layer (modifyingViewUid). Roads are a historical reference, not a routing graph.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode

import numpy as np
import requests
import shapely as sh
from pyproj import Transformer
from shapely.geometry import shape


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'data/map'
CACHE = ROOT / 'tmp/map'
CITY = 'https://data.cityofchicago.org'
ROADS, AREAS = 'pr57-gg9e', 'igwz-8jzy'
ROAD_FIELDS = 'objectid,the_geom,class,status,street_nam,street_typ'
PAGE = 5000
XFORM = Transformer.from_crs(4326, 26916, always_xy=True).transform
ATTR = 'City of Chicago · Chicago Data Portal'
HEADERS = {'User-Agent': 'UrbanShift/1 (academic; Chicago street map)'}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def fetch(ds, params, cache=None):
    url = f'{CITY}/resource/{ds}.json?' + urlencode(params)
    if cache and cache.is_file():
        raw = cache.read_bytes()
        data = json.loads(raw)
    else:
        for attempt in range(5):
            pause = 2**attempt
            try:
                r = requests.get(url, headers=HEADERS, timeout=(20, 120))
                if r.status_code == 429:
                    delay = r.headers.get('Retry-After', '')
                    pause = max(pause, int(delay) if delay.isdecimal() else 30)
                r.raise_for_status()
                data = r.json()
                raw = r.content
                break
            except (requests.RequestException, ValueError) as e:
                if attempt == 4:
                    raise
                print(f'Retrying {ds}: {e}', flush=True)
                time.sleep(pause)
        if cache:
            part = cache.with_suffix('.part')
            part.write_bytes(raw)
            part.replace(cache)
    date = datetime.fromtimestamp(cache.stat().st_mtime, tz=timezone.utc) if cache else datetime.now(timezone.utc)
    return data, dict(url=url, rows=len(data), sha256=sha(raw), fetched_utc=date.isoformat())


def inputs(refresh):
    CACHE.mkdir(parents=True, exist_ok=True)
    pages = []
    rows = []
    for ds in (AREAS, ROADS):
        stats, _ = fetch(ds, {'$select': 'count(*)'})
        n = int(stats[0]['count'])
        for offset in ([-1] if ds == AREAS else range(0, n, PAGE)):
            params = {'$limit': 100} if ds == AREAS else {
                '$select': ROAD_FIELDS, '$limit': PAGE, '$order': 'objectid', '$offset': offset}
            cache = CACHE / f'{ds}_{offset}.json'
            if refresh:
                cache.unlink(missing_ok=True)
            data, meta = fetch(ds, params, cache)
            pages.append(meta)
            if ds == AREAS:
                areas = data
                assert len({a['community'] for a in areas}) == n == len(areas)
            else:
                rows.extend(data)
        if ds == ROADS:
            assert len(rows) == n == len({r['objectid'] for r in rows}), 'Retry with --refresh'
        print(f'{ds} verified {n} records', flush=True)
    return areas, rows, pages


def line(coords):
    return np.rint(np.array(coords)).astype(int).tolist()


def rings(geom, tolerance):
    return [line(ring.coords)
            for poly in sh.get_parts(geom.simplify(tolerance)) if poly.geom_type == 'Polygon'
            for ring in (poly.exterior, *poly.interiors) if sh.Polygon(ring).area > 100]


def build(areas, rows):
    polygons, names, labels, area_lines = [], [], [], []
    for a in sorted(areas, key=lambda v: int(v['area_numbe'])):
        g = sh.transform(shape(a['the_geom']), XFORM, interleaved=False)
        if not g.is_valid:
            g = sh.make_valid(g)
        polygons.append(g)
        names.append(a['community'].title().replace('Ohare', "O'Hare"))
        p = g.representative_point()
        labels.append([round(p.x), round(p.y), names[-1]])
        area_lines.extend(rings(g, 6))
    city = sh.union_all(polygons, grid_size=.1)
    # Maintain a clean outline despite tiny slivers at polygon joins.
    city = city.buffer(1).buffer(-1)
    result = dict(crs='EPSG:26916', credit=ATTR, bounds=[round(v) for v in city.bounds],
                  city=rings(city, 5), areas=area_lines, labels=labels, roads=[],
                  major=[], rivers=[], streetLabels=[])
    grouped = defaultdict(list)
    seen = 0
    for row in rows:
        cls = row.get('class')
        if cls not in {'1', '2', '3', '4', '5', '7', '9', 'RIV'} or not row.get('the_geom'):
            continue
        if cls != 'RIV' and row.get('status') != 'N':
            continue
        if cls != 'RIV':
            seen += 1
        name = (row.get('street_nam', '') + ' ' + row.get('street_typ', '')).strip()
        for part in row['the_geom']['coordinates']:
            if len(part) >= 2:
                grouped[cls, name].append(part)
    candidates = []
    for (cls, name), parts in sorted(grouped.items()):
        lines = sh.MultiLineString(parts)
        proj = sh.transform(lines, XFORM, interleaved=False)
        kind = 'rivers' if cls == 'RIV' else 'major' if cls in ('1', '2') else 'roads'
        merged = sh.line_merge(sh.set_precision(proj, 0.5))
        for part in sh.get_parts(merged):
            coords = line(part.simplify(1.8).coords)
            if len(coords) < 2:
                continue
            result[kind].append(coords)
            if cls not in ('1', '2', '3') or len(name) < 3 or part.length < 800:
                continue
            for d in np.linspace(0, part.length, int(part.length // 3200) + 3)[1:-1]:
                p, a, b = (part.interpolate(x) for x in [d, d-180, d+180])
                angle = math.degrees(math.atan2(b.y-a.y, b.x-a.x))
                theta = round((angle + 90) % 180 - 90, 1)
                candidates.append((cls, -part.length, [round(p.x), round(p.y), name.title(), theta]))
    for _, _, tag in sorted(candidates):
        if all(math.hypot(tag[0]-x, tag[1]-y) > (2500 if tag[2] == s else 580)
               for x, y, s, _ in result['streetLabels']):
            result['streetLabels'].append(tag)
    assert len(result['major']) and len(result['roads']) and len(result['labels']) == len(areas)
    return result, seen


def main(refresh):
    OUT.mkdir(parents=True, exist_ok=True)
    chart, info = OUT / 'chicago.json', OUT / 'sources.json'
    if not refresh and chart.exists() and info.exists() and sha(chart.read_bytes()) == json.loads(
            info.read_text(encoding='utf-8'))['sha256']:
        print('Verified cached Chicago basemap')
        return
    areas, rows, pages = inputs(refresh)
    result, count = build(areas, rows)
    raw = json.dumps(result, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode()
    sources = {
        'attribution': ATTR, 'portal_terms': 'https://www.chicago.gov/city/en/narr/foia/data_disclaimer.html',
        'road_map': f'{CITY}/d/6imu-meau', 'road_source': f'{CITY}/d/{ROADS}',
        'road_map_metadata': f'{CITY}/api/views/6imu-meau.json', 'source_field': 'modifyingViewUid',
        'community_areas': f'{CITY}/d/{AREAS}', 'road_time_period': 'August 2016',
        'road_date_note': 'Chicago metadata time period. Historical reference only, not a 2025 street inventory.',
        'processing': 'WGS84 to EPSG:26916; integer metres; dissolve community areas; simplify '
                      'boundaries 5–6 m, roads 1.8 m. Major display classes 1/2; local 3/4/5/7/9. '
                      'Only status N for roads; class RIV channel lines separate. Cartographic use only.',
        'input_features': len(rows), 'retained_road_features': count, 'communities': len(areas),
        'output_lines': {k: len(result[k]) for k in ('major','roads','rivers')},
        'sha256': sha(raw), 'pages': pages,
    }
    for path, content in [(chart, raw), (info, json.dumps(sources, indent=2, ensure_ascii=False).encode())]:
        part = path.with_suffix('.part')
        part.write_bytes(content)
        part.replace(path)
    print(sources['output_lines'], len(raw), 'bytes', result['bounds'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--refresh', action='store_true', help='re-download all map layers')
    main(parser.parse_args().refresh)


