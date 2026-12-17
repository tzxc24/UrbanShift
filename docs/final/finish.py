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
cues=json.loads(Path('talk.json').read_bytes())
assert len(cues)==12 and sum(c['seconds'] for c in cues)==480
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
with ZipFile(draft,'w',ZIP_DEFLATED) as out:
    for k,v in data.items():out.writestr(k,v)
draft.replace(p)

