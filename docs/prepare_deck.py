from pathlib import Path
import json,csv
root=Path(__file__).resolve().parents[1]
out=root/'output'
def rows(file,n=None):
    with file.open(encoding='utf-8-sig') as f:
        reader=csv.DictReader(f)
        return list(reader) if n is None else [next(reader) for _ in range(n)]
data=dict(talk=json.loads((root/'docs/talk.json').read_bytes()),raw=rows(root/'data/raw/chicago_crashes_2025.csv',5),
          hot=rows(out/'tables/hotspots.csv',5),clean=json.loads((root/'data/metadata/preprocessing_report.json').read_bytes()),
          src=json.loads((root/'data/metadata/data_source.json').read_bytes()))
for name in ['bandwidth','validation','comparison','performance']:data[name]=rows(out/f'metrics/{name}.csv')
(root/'tmp/deck').mkdir(exist_ok=True,parents=True)
(root/'tmp/deck/values.json').write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
