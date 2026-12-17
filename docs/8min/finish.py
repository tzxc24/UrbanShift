"""Embed the GIF, keep manual advance while saving 8 minutes of timings, and source the chart workbook."""
from zipfile import ZipFile, ZIP_DEFLATED
from io import BytesIO
from pathlib import Path
from lxml import etree as et
import sys,json,posixpath
from openpyxl import load_workbook
from openpyxl.styles import Font
p=Path(sys.argv[1])
draft=p.with_name('with-citations.pptx')
cues=json.loads(Path('docs/8min/talk.json').read_bytes())
assert len(cues)==13 and sum(c['seconds'] for c in cues)==480
with ZipFile(p) as src:
    data={k:src.read(k) for k in src.namelist()}
def edit(k):return et.fromstring(data[k])
def save(k,obj):data[k]=et.tostring(obj,xml_declaration=True,encoding='UTF-8')
P='{http://schemas.openxmlformats.org/presentationml/2006/main}'
k='ppt/presProps.xml'
pr=edit(k)
for tag in pr.findall(P+'showPr'):pr.remove(tag)
sh=et.Element(P+'showPr',useTimings='0')
et.SubElement(sh,P+'present')
et.SubElement(sh,P+'sldAll')
pr.insert(0,sh)
save(k,pr)
for r in cues:
    k=f"ppt/slides/slide{r['page']}.xml"
    s=edit(k)
    for tag in s.findall(P+'transition'):s.remove(tag)
    tag=et.Element(P+'transition',advClick='1',advTm=str(r['seconds']*1000))
    insert=next((j for j,node in enumerate(s) if node.tag in (P+'timing',P+'extLst')),len(s))
    s.insert(insert,tag)
    save(k,s)
for page,gif in [(6,'迭代实验室_真实轨迹.gif'),(12,'系统操作_离线实录.gif')]:
    k=f'ppt/slides/_rels/slide{page}.xml.rels'
    rels=edit(k)
    picture,=[rel for rel in rels if rel.get('Type').endswith('/image')]
    old=posixpath.normpath(posixpath.join('ppt/slides',picture.get('Target'))).lstrip('/')
    asset=f'ppt/media/urban-{page}.gif'
    picture.set('Target','/'+asset)
    save(k,rels)
    assert not any(posixpath.basename(old).encode() in v for name,v in data.items() if name.endswith('.rels'))
    data.pop(old)
    data[asset]=Path('output/8min/assets',gif).read_bytes()
    if page==6:
        # Hold the final measured state through the end of the speaker's 30 s slot.
        log=json.loads(Path('output/8min/assets/lab_log.json').read_bytes())
        extra=round((cues[5]['seconds']-log['seconds_per_loop'])*100)
        marker=bytes([33,249,4])
        b=bytearray(data[asset])
        assert b.count(marker)==log['frames'] and extra>=0
        last=b.rfind(marker)+4
        delay=int.from_bytes(b[last:last+2],'little')
        b[last:last+2]=(delay+extra).to_bytes(2,'little')
        data[asset]=bytes(b)
    k='[Content_Types].xml'
    types=edit(k)
    for item in list(types):
        if item.get('PartName')=='/'+old: types.remove(item)
    if not any(el.get('Extension')=='gif' for el in types):
        types.insert(0,et.Element('{http://schemas.openxmlformats.org/package/2006/content-types}Default',Extension='gif',ContentType='image/gif'))
    save(k,types)
key,=[k for k in data if k.endswith('.xlsx')]
book=load_workbook(BytesIO(data[key]))
sheet=book.active
sheet['A1']='带宽（米）'
row=sheet.max_row+2
sheet.cell(row,1,'来源')
sheet.cell(row,2,'第32组，output/metrics/bandwidth.csv 中的 bandwidth 和 clusters 列。')
sheet.column_dimensions['A'].width=22
sheet.column_dimensions['B'].width=85
for line in sheet:
    for cell in line: cell.font=Font(name='Microsoft YaHei',size=11,bold=cell.row==1)
stream=BytesIO()
book.save(stream)
data[key]=stream.getvalue()
with ZipFile(draft,'w',ZIP_DEFLATED) as out:
    for k,v in data.items():out.writestr(k,v)
draft.replace(p)
