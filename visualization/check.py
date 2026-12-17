"""Verify the local Chicago layers and exported figures without network access."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def check_layers():
    p = ROOT / 'data/map'
    raw = (p / 'chicago.json').read_bytes()
    d = json.loads(raw)
    sources = json.loads((p / 'sources.json').read_text(encoding='utf-8'))
    assert hashlib.sha256(raw).hexdigest() == sources['sha256']
    assert len(d['labels']) == sources['communities'] == 77
    assert sources['input_features'] == sum(
        page['rows'] for page in sources['pages'] if 'pr57-gg9e' in page['url'])
    assert d['crs'] == 'EPSG:26916'
    x0, y0, x1, y1 = d['bounds']
    assert 420000 < x0 < x1 < 460000 and 4600000 < y0 < y1 < 4660000
    for key in ['city', 'areas', 'roads', 'major', 'rivers']:
        parts = d[key]
        points = np.vstack(parts)
        assert np.isfinite(points).all() and points.shape[1] == 2
        if key in ('city', 'areas'):
            assert all(len(path) >= 4 and path[0] == path[-1] for path in parts)
        else:
            assert len(parts) == sources['output_lines'][key]
            assert all(len(path) >= 2 for path in parts)
    print('Map verified:', sources['retained_road_features'], 'street source features,',
          sources['communities'], 'communities')


def check_figures():
    path = ROOT / 'output/figures'
    for i in range(1, 19):
        (png,) = path.glob(f'{i:02d}_*.png')
        with Image.open(png) as im:
            assert im.size == (3360, 1920) and all(abs(n - 300) < .1 for n in im.info['dpi'])
            im.verify()
        svg = ET.parse(png.with_suffix('.svg')).getroot()
        assert svg.find('.//{http://www.w3.org/2000/svg}path') is not None
        assert svg.find('.//{http://www.w3.org/2000/svg}image') is None
        pdf = png.with_suffix('.pdf').read_bytes()
        assert pdf.startswith(b'%PDF-') and pdf.rstrip().endswith(b'%%EOF')
        assert b'/Subtype /Image' not in pdf
        print('PNG, SVG and PDF verified:', png.stem)
    with Image.open(path / 'cover.png') as im:
        assert im.size == (2400, 3000)
        im.verify()


if __name__ == '__main__':
    check_layers()
    check_figures()

