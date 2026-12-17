"""Check the presentation, word script, measured timing, source files and embedded demonstrations."""
import csv,io,re,json
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile
from PIL import Image
root=Path(__file__).resolve().parents[2]
import os
default_dir=root/'output/第32组_答辩提交版'
out=root/os.environ.get('URBANSHIFT_OUTPUT',str(default_dir if default_dir.is_dir() else root/'output'))/'8min'
cues=json.loads(Path(__file__).with_name('talk.json').read_bytes())
mm=lambda s:f'{s//60:02}:{s%60:02}'
with ZipFile(next(out.glob('第*讲稿.docx'))) as doc:
    assert doc.testzip() is None
    handout=''.join(ET.fromstring(doc.read('word/document.xml')).itertext())
tables,charts,timing,media=[],[],[],[]
with ZipFile(next(out.glob('第*.pptx'))) as z:
    assert z.testzip() is None
    assert len([n for n in z.namelist() if re.fullmatch('ppt/slides/slide[0-9]+.xml',n)])==len(cues)==13
    assert ET.fromstring(z.read('ppt/presProps.xml')).find('{*}showPr').get('useTimings')=='0'
    for r in cues:
        i=r['page']
        assert r['start']==sum(timing)
        notes=''.join(ET.fromstring(z.read(f'ppt/notesSlides/notesSlide{i}.xml')).itertext())
        for t in [r['talk'],r['action'],mm(r['start'])+'–'+mm(r['end'])]:
            assert t in notes and t in handout,(i,t)
        slide=ET.fromstring(z.read(f'ppt/slides/slide{i}.xml'))
        ms=int(slide.find('{*}transition').get('advTm'))
        assert ms==r['seconds']*1000
        timing.append(r['seconds'])
        if slide.find('.//{*}tbl') is not None:tables.append(i)
        if i==2:
            assert len(slide.findall('.//{*}tbl/{*}tr'))==6
            assert '现实痛点' in ''.join(slide.itertext())
        if i==3:assert '我们用 Mean Shift 开发了' in ''.join(slide.itertext())
        if slide.find('.//{*}chart') is not None:charts.append(i)
        assert r['end']==sum(timing)
        rel=ET.fromstring(z.read(f'ppt/slides/_rels/slide{i}.xml.rels'))
        assert not any(k.get('TargetMode')=='External' for k in rel)
        if i in [6,12]:
            src,=[k.get('Target').lstrip('/') for k in rel if k.get('Type').endswith('/image')]
            assert src.endswith('gif')
            with Image.open(io.BytesIO(z.read(src))) as gif:
                duration=0
                assert gif.n_frames=={6:53,12:8}[i]
                for j in range(gif.n_frames):
                    gif.seek(j)
                    gif.load()
                    duration+=gif.info['duration']
                assert duration==ms
                media.append(dict(page=i,frames=gif.n_frames,seconds=duration/1000))
        if i in [5,7,9]:
            src,=[k.get('Target').lstrip('/') for k in rel if k.get('Type').endswith('/image')]
            name={5:'jupyter_step.png',7:'jupyter_compare.png',9:'street_michigan.jpg'}[i]
            assert z.read(src)==(out/'assets'/name).read_bytes()
    assert tables==[2,3,9,11] and charts==[10] and sum(timing)==480
    assert len([n for n in z.namelist() if n.endswith('.xlsx')])==1
t=json.loads((out/'assets/timings.json').read_bytes())
assert all(e['planned']==v and e['gap']>=0 for e,v in zip(t['rows'],timing,strict=True))
stats=dict(slides=len(cues),seconds=sum(timing),manual=True,notes_and_word_match=True,photo_slides=[9],executed_notebook_cells_on=[5,7],embedded_gif=media,native_table_pages=tables,native_chart_pages=charts,synthetic_speech_seconds=round(t['measured_speech_seconds'],1))
print(stats)
(out/'assets/checks.json').write_text(json.dumps(stats,indent=2),encoding='utf-8')

