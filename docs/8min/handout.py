"""Compose the 8-minute classroom script from the same cue sheet as the presentation."""
import sys,json
from pathlib import Path
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'docs'))
import report as r
from docx.shared import Pt
from docx.enum.text import WD_TAB_ALIGNMENT as Tab
import os
out=root/os.environ.get('URBANSHIFT_OUTPUT','output')/'8min'
cues=json.loads(Path(__file__).with_name('talk.json').read_bytes())
if len(cues) != 13 or sum(row['seconds'] for row in cues) != 480:
    raise ValueError('Expected the 13-slide, eight-minute cue sheet.')
out.mkdir(parents=True, exist_ok=True)
def mm(s):return f'{s//60:02}:{s%60:02}'
r.baseline('第32组 UrbanShift 八分钟课堂讲稿','8 分钟讲稿')
for k,(start,end,name,hint) in enumerate([
 (1,3,'从排查难题到 UrbanShift 系统','正文用于口述，灰色小字提示操作。第 6、12 页在放映模式下直接回放，无需切换窗口。'),
 (4,6,'均值漂移怎样找到热点','第 6 页先看约 19 秒的窗口移动过程，再利用画面停留的时间解释收敛结果。'),
 (7,9,'验证分组，比较两种排查目标','先讲分组核验，再用 1 号和 3 号区域回答开场的问题。地图编号按事故数排序。'),
 (10,13,'参数、对比与结论','到 06:56 进入系统演示。在 07:30 翻到最后一页，用 30 秒回答开场的排查问题。')]):
    hd=r.head(name,k!=0)
    hd.paragraph_format.tab_stops.add_tab_stop(Pt(475),Tab.RIGHT)
    r.setfont(hd.add_run('\t'+mm(cues[start-1]['start'])+' – '+mm(cues[end-1]['end'])),13,True,r.teal,'Arial')
    r.p(hint,10,False,r.gray,10)
    for row in cues[start-1:end]:
        h=r.doc.add_heading('',2)
        h.paragraph_format.tab_stops.add_tab_stop(Pt(475),Tab.RIGHT)
        h.paragraph_format.space_before=Pt(11 if end-start==3 else 18)
        r.setfont(h.add_run(f"{row['page']:02}   {row['title']}"),13.0,True,r.navy,'Arial')
        r.setfont(h.add_run('\t'+mm(row['start'])+'–'+mm(row['end'])+f"    {row['seconds']} 秒"),11,True,r.teal,'Arial')
        body=r.p(row['talk'],11.75 if end-start==3 else 12.25,False,r.ink,5)
        body.paragraph_format.line_spacing=1.2 if end-start==3 else 1.26
        r.p('提示    '+row['action'],9.75,False,r.gray,4)
    if k==0:
        r.p('全程计划 8 分钟，已计入两段回放和翻页停顿。',9.75,False,r.gray,0)
r.doc.save(out/'第32组_UrbanShift_8分钟讲稿.docx')
