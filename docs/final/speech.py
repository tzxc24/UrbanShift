from pathlib import Path
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH as A, WD_TAB_ALIGNMENT as TAB
from docx.enum.table import WD_TABLE_ALIGNMENT as TA,WD_CELL_VERTICAL_ALIGNMENT as VA
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.text.run import Run
import sys,re
B=Path(sys.argv[1])
doc=Document()
sec=doc.sections[0]
sec.page_width=Inches(8.27); sec.page_height=Inches(11.69)
sec.left_margin=sec.right_margin=sec.top_margin=sec.bottom_margin=Inches(1)
sec.top_margin=sec.bottom_margin=Inches(.80)
sec.header_distance=Inches(.48);sec.footer_distance=Inches(.48)
dark='172635'; secondary='485F72';teal='155B6D'
def elem(tag,**kwargs):
 v=OxmlElement('w:'+tag)
 for k,s in kwargs.items():v.set(qn('w:'+k),str(s))
 return v
def font(style,sz,bold,color,east=None):
 style.font.name='Times New Roman';style.font.size=Pt(sz);style.font.bold=bold;style.font.color.rgb=RGBColor.from_string(color)
 pr=style.element.get_or_add_rPr();ff=pr.rFonts
 for key in list(ff.attrib):
  if 'theme' in key.lower():del ff.attrib[key]
 ff.set(qn('w:eastAsia'),east or ('Microsoft YaHei' if bold else 'SimSun'))
 ff.set(qn('w:cs'),'Times New Roman')
for sty,size,bold,color in [('Normal',12,False,dark),('Title',18,True,'000000'),('Heading 1',16,True,'000000'),('Heading 2',13,True,'000000'),('Footer',10,False,secondary),('Header',10,False,secondary)]:
 s=doc.styles[sty];font(s,size,bold,color)
 fmt=s.paragraph_format;fmt.space_before=Pt(0 if sty!='Heading 2' else 12);fmt.space_after=Pt(6 if not 'der' in sty else 0);fmt.line_spacing=1.1
 for old in s.element.xpath('./w:pPr/w:pBdr|./w:rPr/w:spacing'):
  old.getparent().remove(old)
def rg(p,t,sz=12,b=False,c=dark,face=None):
 r=p.add_run(t);font(r,sz,b,c,face);return r
def text(p,t,size=12):
 for it in re.split(r'(\[[^\]]+\]\{[^}]+\}|\*[^*]+\*)',t):
  if it.startswith('[') and it.endswith('}'):
   disp,file=it[1:-1].split(']{');path=B/file
   assert path.exists(),file
   link=elem('hyperlink');link.set(qn('r:id'),p.part.relate_to(path.as_uri(),RT.HYPERLINK,is_external=True))
   r=rg(p,disp,size,False,teal);r.underline=True
   link.append(r._r);p._p.append(link)
  elif it.startswith('*'):rg(p,it.strip('*'),size,True)
  elif it:rg(p,it,size)
 return p
def para(t,sz=12,aft=5):
 p=doc.add_paragraph();p.paragraph_format.space_after=Pt(aft)
 return text(p,t,sz)
def info(t):
 p=doc.add_paragraph();p.paragraph_format.space_before=Pt(6);p.paragraph_format.space_after=Pt(3)
 rg(p,t,10.5,False,secondary)
def title(t,tim='',first=False):
 p=doc.add_paragraph(style='Title' if first else 'Heading 1')
 p.paragraph_format.keep_with_next=True
 if not first:p.paragraph_format.page_break_before=True
 rg(p,t,18 if first else 16,True,'000000')
 if tim:
  p.paragraph_format.tab_stops.add_tab_stop(Inches(6.27),TAB.RIGHT)
  rg(p,'\t'+tim,12,False,secondary)
def field(p,n):
 f=elem('fldSimple',instr=n);p._p.append(f)
p=sec.header.paragraphs[0];p.style='Normal'
p.paragraph_format.tab_stops.add_tab_stop(Inches(6.27),TAB.RIGHT)
rg(p,'第 32 组    机器学习课程设计',10,False,secondary,'Microsoft YaHei')
rg(p,'\tUrbanShift    Mean Shift 算法答辩版',10,False,secondary,'Microsoft YaHei')
p=sec.footer.paragraphs[0];p.alignment=A.CENTER
field(p,'PAGE')
doc.core_properties.title='UrbanShift  8 分钟答辩演讲稿'
doc.core_properties.author='第32组'
doc.core_properties.subject='Mean Shift 聚类与城市交通事故热点识别'
secs=[15,35,30,50,45,50,40,40,55,40,40,40]
def tm(s):return f'{s//60:02d}:{s%60:02d}'
def page(i,ttl):
 p=doc.add_paragraph(style='Heading 2')
 p.paragraph_format.keep_with_next=True
 p.paragraph_format.tab_stops.add_tab_stop(Inches(6.27),TAB.RIGHT)
 rg(p,f'{i:02d}   ',13,True,teal);rg(p,ttl,13,True,'000000')
 rg(p,'\t'+tm(sum(secs[:i-1]))+'–'+tm(sum(secs[:i]))+'    '+str(secs[i-1])+' 秒',10.5,False,secondary)

def say(i,h,cue,*words):
 page(i,h)
 p=doc.add_paragraph();p.paragraph_format.keep_with_next=True;p.paragraph_format.space_after=Pt(4)
 rg(p,cue,10.5,False,secondary,'Microsoft YaHei')
 for w in words:
  p=para(w,12,4);p.paragraph_format.line_spacing=1.06
title('UrbanShift  8 分钟答辩演讲稿','第 1–4 页',True)
say(1,'用事故记录安排现场排查','开场看向老师，说完稍停。灰字不用读。',
'各位老师、同学，大家好！我们是第三十二组。我们开发了 UrbanShift，用十多万条事故记录，帮助排查人员确定优先检查的路段和适合观察的时段。')
say(2,'相距不到 9 米的两起事故','先指蓝点，再指橙点，最后沿虚线比画两点的距离。',
'按路名排查有两个难点。一条路长达几公里，知道整条路事故多，还是不知道该查哪一段。反过来，看图上这两个点，一个记在密歇根大道，一个记在兰道夫街，相距不到九米，按路名统计却分开了。',
'十多万条记录，靠人工很难逐条核对。事故最频繁的地方，伤亡人数未必最多。全年总数也看不出事故集中在哪个时段。为此，我们先按位置分区，再分别统计事故次数、伤亡人数和高发时段。')
say(3,'算法只用位置分组','先指上方的数据清洗算式，再指左下方的投影坐标。',
'芝加哥市政府公开了二〇二五年的事故记录。剔除无效坐标后，留下十万七千九百六十七起。',
'拿六月七日这起事故来说，我们把经纬度换算成以米为单位的横、纵坐标，这样就能算出两点相距多远。我们希望相邻的事故即使发生在不同月份，也能分到一起。所以先只看位置，分好区再比较时段和伤亡。')
say(4,'均值漂移的第一次更新','指黑点 O，再沿橙色箭头指向 M。O 和 M 读英文字母。',
'我们用 Mean Shift，也叫均值漂移。它在地图上移动一个圆，找出附近事故密集的位置。',
'为了避免重复起步，我们把全市划成边长五百米的方格，每个有事故的格子选一个起点。看图上的黑点 O，以它为圆心，画一个半径五百米的圆，里面有二百九十三起事故。',
'把这些点的横坐标和纵坐标分别求平均，就得到橙色的 M。东北侧的点把平均位置拉向了那边，距离原来的圆心约一百七十八米。*从 O 指向 M 的这支箭头，就是漂移向量。*圆心移到 M 以后，圈内的事故也随之变化。')

title('圆心移动与事故分区','第 5–7 页')
say(5,'圆心移动后重新计算均值','进入本页即播放。前 17 秒跟着圆圈讲，画面停住后讲停止条件。',
'请大家看圆的边缘。圆心往东北一移，有些点离开了圆，也有新的点进来。刚才圈里有二百九十三起事故，第二轮已经变成四百零五起了。参与计算的点换了，平均位置也就跟着变了。',
'所以我们要重新求一次均值。这一次，圆心又移动了一百五十多米。整个过程中，地图上的事故点一直没动，动的是我们用来找中心的圆。',
'当一次移动不超过半米时，程序就停下来。这样做是为了让圆心靠近局部密集的位置。这条轨迹用了五十三轮，最后位移为零。这个终点，我们先叫它*候选中心*。')
say(6,'相邻候选中心的取舍','先指 A，再指 B。讲到两圆重叠时停一下，最后指右下角的 607。',
'刚才那个圆停在了橙色的 A。现在再看蓝色的 B，它是从另一个起点出发找到的。两个圆心只相距两百二十九米。大家看中间这块重叠的地方，同一起事故可能在两个圆里都出现过。要是直接把两个数加起来，就会重复计算。',
'我们先把所有候选中心按最后一轮圈内的事故数，从多到少排列。A 附近有一千零六十一起，B 附近有一千一百起，所以先保留 B。接下来，距 B 五百米以内的其他候选中心就不再保留，A 也在其中。',
'这样，同一片密集区就不会在排查清单上反复出现。全市从两千二百八十三个起点出发，最后留下六百零七个中心。有了这些中心，圈外的事故也能找到归属。')
say(7,'按最近中心分配事故','先指虚线圈，再依次指橙色点、青绿色点。最后看右侧算式。',
'这里最容易混淆的是五百米。*找中心时看搜索半径，分区时看离哪个中心最近。*我们拿刚才保留下来的 B 算一遍。',
'虚线圈内有一千一百起。橙色的七十四起离别的中心更近，要减掉。再看圈外，青绿色的六百四十八起，最近的中心恰好是 B，要加回来。',
'这样每起事故只算一次，圈外的记录也有了归属。这里共一千六百七十四起，按事故数排第三，系统叫它三号区域。开场的两起事故都在这里。')

title('带宽选择、算法比较与性能验证','第 8–10 页')
say(8,'500 米带宽适合本次街区排查','先看左、右两张图，再回到中间。三张图的范围相同。',
'刚才反复提到的搜索半径，在算法里叫带宽。我们用同一批事故试了八档带宽，图里选了三档。三张图展示了同一片街区在不同尺度下的分组结果。',
'左边是一百米，全市有一千二百四十一个区域只发生过一起事故，很难看出哪里反复出事。右边扩大到两千米，整个城市只分成三十一个区域，排查范围又太大了。',
'中间是五百米，只有一起事故的区域降到了七个，相邻街区也还能分开看。我们要找反复出事的路段，所以选了这一档。')
say(9,'均值漂移适合区域数未知的排查任务','对照左、中两栏的 607，再指右下角的噪声比例。',
'我们用同一批事故比较了三种算法。先看轮廓系数。它衡量组内是否紧密、组间是否分得开。K 均值是零点四二六，确实高于我们的零点四零四。',
'但请看这两个六百零七。*对均值漂移，六百零七是算出来的结果。对 K 均值，六百零七是我们事先给定的参数。*如果从头分析一座城市，排查人员很难先报出这个数。',
'再看 DBSCAN。它也不用预设区域数，但在这组参数下，有约百分之二十九的事故被标为噪声，按区域汇总时就没有归属。',
'我们的系统让排查人员选搜索半径，不用先猜区域数。再按最近中心分配，*有效事故的分区覆盖率达到百分之百。*这样汇总各区，能对得上全市总数。')
say(10,'KD 树加快邻域搜索，分组结果保持一致','先指右侧两幅示意图，再看左表，最后指下方的 ARI。',
'均值漂移每走一步，都要找出五百米内的事故。左图的基础版每次都查全市。右图的 KD 树按横纵坐标给事故点建索引，整块都在圈外的区域就能直接跳过。',
'看左边的表。十万条记录，基础版要二十五秒。优化版单线程只用零点六二秒，再用四个线程同时查多个圆，降到零点四八秒。整体提速约五十二倍。',
'找点更快了，求均值的规则没变。用全年有效记录和标准库逐条核对，分组完全一致，所以 ARI 等于一。')

title('现场排查的地点和时段','第 11–12 页')
say(11,'用系统复查 3 号区域','实录自动播放。约第 15 秒切到 3 号，第 19 秒进入参数页，第 26 秒回到总览。',
'现在看系统实录。右边是系统自动排好的清单。点一下排名，地图就定位到相应街区，省去了在十多万条记录里逐条找地址的工作。图里也能找到开场提到的两条路。',
'它们都在三号区域，这里涉及五十三个路名。想把相邻街区一起看，就把带宽调到七百五十米，全市变成两百四十二个区域。',
'回到五百米的结果。三号区域下午五点到六点事故最多，全年有一百五十四起。这样，排查队连几点去观察也有了依据。')
say(12,'两种排查目标对应不同地点','先指左图，再指右图。说完最后一句再结束放映。',
'最后，排查队可以根据任务选择第一站。',
'排查事故最频繁的路段，先去一号，全年一千八百八十九起。排查已报伤亡最集中的地方，先去三号。三号的事故比一号少了两百一十五起，已报伤亡却多了四十人。',
'两地事故最多的时段都是下午五点到六点。现在，排查队可以按任务选地点，点开地图看路段，再按小时分布安排现场观察。还要说明一点，我们缺少车流量数据，所以这份清单只能提示优先排查哪里，不能判断每车次的事故风险。',
'以上就是第三十二组的汇报，谢谢大家！')
p=doc.add_heading('现场问答备查',level=2)
info('以下内容不计入 8 分钟，仅在老师追问时使用。')
para('*带宽的适用范围*  我们选它是为了按街区排查。一百米的轮廓系数更高，但会留下很多只有一起事故的区域。换城市或换排查任务，还需要重新比较。',11.5)
para('*分组一致性的含义*  这里只比较了自编程序和标准库。我们没有真实热点标签，无法用这项结果证明热点识别的准确率。',11.5)
para('*噪声点的含义*  这些事故的坐标有效，只是在本次参数下没有归入任何簇。如果任务是把稀疏点单独列出来，这个标签反而有用。',11.5)
para('*演示制作方法*  我们用 Playwright 操作本地系统并截图，再用 FFmpeg 合成 GIF。第 5 页逐轮展示 53 次更新，第 11 页按讲解顺序播放 8 个操作画面。回放节奏由我们设定，实际拟合耗时以第 10 页的测试为准。',11.5)
doc.save('speech.docx')

