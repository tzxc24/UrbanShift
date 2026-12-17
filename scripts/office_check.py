"""Check the fixed classroom deliverables and all native PowerPoint notes."""
import json, re, hashlib, os
from zipfile import ZipFile
from pathlib import Path
from xml.etree import ElementTree as ET
from io import BytesIO
ROOT=Path(__file__).resolve().parents[1]
default_dir=ROOT/'output/第32组_答辩提交版'
OUT=ROOT/os.getenv('URBANSHIFT_OUTPUT',str(default_dir if default_dir.is_dir() else ROOT/'output'))
deck=OUT/'第32组_UrbanShift_课程汇报.pptx'
notes=json.loads((ROOT/'docs/talk.json').read_bytes())
digest=hashlib.sha256(deck.read_bytes()).hexdigest()
ns={'a':'http://schemas.openxmlformats.org/drawingml/2006/main','p':'http://schemas.openxmlformats.org/presentationml/2006/main'}
assert json.loads((OUT/'audit/pptx.json').read_bytes())['finalSha256']==digest
with ZipFile(deck) as z:
    assert z.testzip() is None
    slides=[k for k in z.namelist() if re.fullmatch(r'ppt/slides/slide[0-9]+\.xml', k)]
    assert len(slides)==len(notes)==22
    for i,cue in enumerate(notes,1):
        note=ET.fromstring(z.read(f'ppt/notesSlides/notesSlide{i}.xml'))
        text=[a.text for a in note.findall('.//a:t',ns)]
        assert cue['talk'] in text and 'Notes' in text and 'Sources' in text
        assert len(note.findall('.//a:buChar',ns))>=2
        assert len(note.findall('.//a:rPr[@b="1"]',ns))>=2
    charts=[k for k in z.namelist() if re.search('/charts/chart[0-9]+.xml$',k)]
    books=[k for k in z.namelist() if k.endswith('.xlsx')]
    for k in books:
        with ZipFile(BytesIO(z.read(k))) as book:
            sheet=ET.fromstring(book.read('xl/worksheets/sheet1.xml'))
            assert '来源' in ''.join(sheet.itertext())
    tables=sum(len(ET.fromstring(z.read(k)).findall('.//a:tbl',ns)) for k in slides)
    assert tables==8 and len(charts)==len(books)==2
    count=sum(len(ET.fromstring(z.read(k)).findall('.//a:t',ns)) for k in slides)
    report=dict(pptx_sha256=digest,slides=len(slides),native_tables=tables,editable_charts=len(charts),embedded_workbooks=len(books),notes=len(notes),text_runs=count)
for filename in ['第32组_实验报告.docx','第32组_课堂汇报讲稿.docx']:
    with ZipFile(OUT/filename) as z:
        assert z.testzip() is None
        root=ET.fromstring(z.read('word/document.xml'))
        text=''.join(root.itertext())
        if '讲稿' in filename: assert all(cue['talk'] in text for cue in notes)
        report[filename]=dict(tables=len(root.findall('.//{*}tbl')),graphics=len(root.findall('.//{*}drawing')),native_math=len(root.findall('.//{*}oMath')))
        if '实验' in filename:assert '107,967' in text and report[filename]['native_math']>=8
print(json.dumps(report,ensure_ascii=False,indent=2))
(OUT/'audit/office.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
