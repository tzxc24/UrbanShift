"""Build the Chinese course report from this experimental snapshot. Python + python-docx."""
from pathlib import Path
from datetime import date
import csv, json
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH as A
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement as E
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from lxml.etree import Element, SubElement

root=Path(__file__).resolve().parents[1]
out=root/'output'
fig=out/'figures'
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))
def js(p): return json.loads(p.read_bytes())
def fmt(v,n=0): return f'{float(v):,.{n}f}'
def col(t,key): return [a[key] for a in t]
def metrics(name):return rows(out/'metrics'/f'{name}.csv')
def tablefile(name):return rows(out/'tables'/f'{name}.csv')
def find(t,**ks):return next(r for r in t if all(r[k]==str(v) for k,v in ks.items()))
bw,cmp,perf,val=map(metrics,['bandwidth','comparison','performance','validation'])
spots,time=map(tablefile,['hotspots','temporal'])
main=js(out/'models/parameters.json')
full=js(out/'metrics/validation_full.json')
profile=js(out/'metrics/interpretation.json')
source=js(root/'data/metadata/data_source.json')
clean=js(root/'data/metadata/preprocessing_report.json')
with (root/'data/raw/chicago_crashes_2025.csv').open(encoding='utf-8-sig') as file:
    reader=csv.DictReader(file)
    raw=[next(reader) for i in range(5)]
navy='112E49';teal='007C7E';ink='1D3448'; gray='4B657A'
def color(s):return RGBColor.from_string(s)
def setfont(r,size=11,b=False,clr=ink,font='Times New Roman',east='微软雅黑'):
    r.font.name=font
    r._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),east)
    r.font.size=Pt(size);r.bold=b;r.font.color.rgb=color(clr)
    return r
def element(tag,**a):
    el=E(tag)
    for key,v in a.items(): el.set(qn('w:'+key),str(v))
    return el
def baseline(title,code):
    global doc
    doc=Document()
    props=doc.core_properties
    props.title=title;props.author='第32组';props.subject='机器学习课程设计';props.keywords='UrbanShift, Mean Shift, 交通事故热点'
    sec=doc.sections[0]
    sec.page_width=Cm(21);sec.page_height=Cm(29.7)
    sec.top_margin=Cm(2.1);sec.bottom_margin=Cm(2.0)
    sec.left_margin=sec.right_margin=Cm(2.1)
    sec.header_distance=Cm(.9);sec.footer_distance=Cm(.9)
    for name,size,c in [('Normal',11.5,ink),('Heading 1',19,navy),('Heading 2',13,teal),('Title',23,navy)]:
        st=doc.styles[name]
        st.font.name='Times New Roman';st.font.size=Pt(size);st.font.color.rgb=color(c)
        st._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'微软雅黑')
        for el in st._element.xpath('./w:pPr/w:pBdr'):el.getparent().remove(el)
        st.paragraph_format.space_before=Pt(0 if name!='Heading 2' else 6)
        st.paragraph_format.space_after=Pt(7)
        st.paragraph_format.line_spacing=1.14
    h=sec.header.paragraphs[0]
    setfont(h.add_run('URBANSHIFT     /     第32组                                           机器学习课程设计     '+code),9,True,gray,'Arial')
    f=sec.footer.paragraphs[0]; f.alignment=A.RIGHT
    setfont(f.add_run('城市交通事故热点识别与空间分析                                        '),9,False,gray)
    f._p.append(element('w:fldSimple',instr='PAGE'))
def p(s,sz=11.5,b=False,c=ink,space=7):
    a=doc.add_paragraph()
    a.paragraph_format.space_after=Pt(space)
    setfont(a.add_run(s),sz,b,c)
    return a
def head(t,new=True):
    a=doc.add_heading(t,1)
    if new: a.paragraph_format.page_break_before=True
    return a
def sub(s):doc.add_heading(s,2)
def picture(n,cap,w=16.55):
    path=next(fig.glob(f'{n:02d}_*.png')) if isinstance(n,int) else n
    a=doc.add_paragraph()
    a.alignment=A.CENTER
    a.paragraph_format.keep_with_next=True
    a.paragraph_format.space_after=Pt(2)
    a.paragraph_format.line_spacing=1
    a.add_run().add_picture(str(path),width=Cm(w))
    q=p(cap,9.5,False,gray,6);q.alignment=A.CENTER
def grid(data,widths,left=(0,),size=10):
    t=doc.add_table(rows=len(data),cols=len(data[0]))
    t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
    for j,w in enumerate(widths): t.columns[j].width=Cm(w)
    for i,row in enumerate(data):
        tr=t.rows[i]._tr.get_or_add_trPr()
        tr.append(element('w:cantSplit'))
        if i==0: tr.append(element('w:tblHeader'))
        for j,v in enumerate(row):
            cell=t.cell(i,j);cell.width=Cm(widths[j]);cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            cell._tc.get_or_add_tcPr().append(element('w:shd',fill=navy if not i else ('EEF4F7' if i%2 else 'F8FAFC')))
            a=cell.paragraphs[0];a.alignment=A.LEFT if j in left else A.RIGHT
            a.paragraph_format.space_before=a.paragraph_format.space_after=Pt(3)
            a.paragraph_format.line_spacing=1.0
            setfont(a.add_run(str(v)),size,i==0,'FFFFFF' if not i else ink)
    doc.add_paragraph().paragraph_format.line_spacing=Pt(2)
def link(line,name,url):
    l=E('w:hyperlink')
    l.set(qn('r:id'),line.part.relate_to(url,RT.HYPERLINK,is_external=True))
    r=setfont(line.add_run(name),10,False,teal)
    r.underline=True;l.append(r._r);line._p.append(l)
def cite(text,name,url):
    a=p(text,10,False,gray,4);link(a,name,url)
def mathline(*tokens):
    a=doc.add_paragraph();a.alignment=A.CENTER
    o=E('m:oMath');a._p.append(o)
    def expr(parent,seq):
        for x in seq:
            if isinstance(x,str):
                r=E('m:r')
                prop=E('w:rPr');prop.append(element('w:sz',val='27'));r.append(prop)
                e=E('m:t');e.text=x;r.append(e);parent.append(r)
            else:
                kind,first,second=x
                s=E('m:'+kind);parent.append(s)
                for tag,part in zip(('num','den') if kind=='f' else ('e','sub' if kind=='sSub' else 'sup'),(first,second)):
                    b=E('m:'+tag);s.append(b);expr(b,[part] if not isinstance(part,list) else part)
    expr(o,tokens)
def low(a,b):return ('sSub',a,b)
def power(a,b):return ('sSup',a,b)
def frac(a,b):return ('f',a,b)
def code(src):
    a=doc.add_paragraph()
    a.paragraph_format.line_spacing=Pt(14.5)
    a.paragraph_format.space_after=Pt(9)
    a._p.get_or_add_pPr().append(element('w:shd',fill='EDF4F7'))
    for line in src.splitlines():setfont(a.add_run('  '+line+'\n'),10,False,navy,'Consolas')
def report():
    baseline('基于 Mean Shift 聚类算法的城市交通事故热点识别与可视化分析系统','实验报告')
    p('第32组     机器学习课程设计实验报告',12,True,teal)
    doc.add_heading('基于 Mean Shift 聚类算法的城市交通事故热点识别与可视化分析系统',0)
    p('如果今天只能排查一处，先去哪里？',14,True,navy)
    picture(fig/'method_pipeline.png','图 1　从事故坐标到候选热点的分析流程。')
    sub('摘要')
    p('现场排查的时间和人手有限。路名排行榜难以指出长街上哪一段反复出事，同一路口的事故又可能分散在不同路名下。本组用 Mean Shift 按位置聚类，将逐条记录整理成可定位、可比较的排查清单。')
    p('我们用 NumPy 实现均值漂移，以 KD 树加速搜索，并用 scikit-learn 复核分组。清单给出区域中心坐标、事故数和已报伤亡人数，让排查人员按目标选择先去的地点。')
    p('方法可以用于不同城市的事故点数据。实际应用时需按当地条件选择投影和搜索半径。本文只用一座城市的数据开展实验。')
    p('关键词　均值漂移、空间聚类、交通事故、带宽、KD 树',10,True,teal)
    head('1　研究问题与技术路线')
    sub('哪里值得优先复查？')
    p('假设排查组今天只能实地查看一处。若一条数公里长的街道位列事故榜首，队员仍得找出事故集中在哪一段。反过来，同一路口的事故可能分别记在两条相交道路名下，只查其中一条就会遗漏另一条路上的记录。')
    p('我们先把位置相近的事故归入同一区域，再根据任务给各区域排序。要找反复出事的地方，就比较事故数。要找伤亡集中的地方，就比较已报伤亡人数。两种任务可能指向不同的街区。')
    sub('为什么选择 Mean Shift？')
    p('K-means 要求预先指定簇数，但需要复查的区域有多少正是待回答的问题。DBSCAN 可以识别不规则的连通区域，其密度门槛会影响哪些事故被标为噪声。')
    p('Mean Shift 按排查范围选择搜索半径，反复将窗口移到邻域均值处。合并相邻的候选峰后，程序把每起事故分到最近的中心。样本分布和搜索半径共同决定峰的数量。')
    sub('模型需要哪些数据？')
    p('输入矩阵 X 的每一行代表一起有效事故，两列分别为向东和向北的米制坐标。每起事故权重相同。事故编号用于回查记录，时间、天气和伤亡字段用于分组或解释结果。')
    p('排查清单按平台序号列出各区域的中心坐标、常见路名、事故数和已报伤亡人数。平台序号按事故数从多到少排列，从 1 开始。另列的簇编号从 0 开始，用于关联记录，与严重程度无关。')
    sub('换一座城市时，哪些设置需要调整？')
    p('先核实事故上报范围、坐标基准和位置精度，再选用适合当地的米制投影。根据街区大小与排查目标比较多档带宽，检查是否出现大量单点簇，或将多个相邻路口合为一簇。')
    p('同一时期，车流量大的路段可能有更多事故。缺少车流量或行驶里程等数据时，不能从事故总数推断每辆车经过该处的风险。')
    head('2　案例数据与原始样本')
    p('本次选取芝加哥 2025 年交通事故数据作为案例。数据来自市政府开放数据平台的 Traffic Crashes - Crashes，标识 85ca-t3if。市警察局报告会随补报和修订变化。其他机构处理的事故可能未收录，尤其是部分高速公路和市界附近的事故。天气、路面等字段受填报条件影响。[1]')
    sub('下载与一致性检查')
    p('按芝加哥当地记录时间选取 2025 年 1 月 1 日零时起、2026 年 1 月 1 日零时前的事故。先探测接口及字段，再用 Requests 按时间、唯一编号升序请求，每页 10,000 条。11 页均取自官方 JSON 接口，末页 9,120 条。下载前后 count(*) 均为 109,120，12 个月齐全，无重复编号，更新版本一致。')
    p('下载器对超时和服务端错误退避重试，遵守 Retry-After，JSON 请求失败后尝试 CSV。分页缓存按数据版本和行数隔离，恢复时验证页哈希。原始 CSV 保存 49 个公开字段，嵌套位置写为 JSON 字符串。采集完成于 '+source['completed_utc'][:19].replace('T',' ')+' UTC。[2]')
    sub('表 1　按接口顺序列出的前五条原始记录')
    grid([['编号前八位','时刻','道路','纬度','经度','伤亡']]+[[r['crash_record_id'][:8],r['crash_date'][11:16],r['street_name'],fmt(r['latitude'],5),fmt(r['longitude'],5),str(int(float(r['injuries_total']))) if r['injuries_total'] else '缺失'] for r in raw],[2.7,1.6,5.2,2.4,2.9,1.9],(0,1,2),9.5)
    p('五条记录均发生在 1 月 1 日。经纬度只在表中取五位小数，完整编号和精度见原始文件。第一条有坐标且伤亡字段缺失，第二条明确为零，统计时保留差别。',10,False,gray)
    sub('空间与属性的适用范围')
    p('官方字典将 injuries_total 定义为含死亡、致残、其他及可能受伤者在内的总人数。本文用“已报伤亡”表示这一字段的非缺失合计。死亡数是其中一部分。对缺失的伤亡人数不作零值填补。研究单位为事故，因此同一事故涉及多辆车仍只占一行。')
    p('来源、筛选条件、逐页时间、SHA-256 校验值和字段字典分别见 data/metadata 下的 data_source.json 与 schema.json。',10,False,gray)
    head('3　数据清洗与米制投影')
    grid([['操作','剔除记录','保留记录','判定依据']]+[[n,fmt(d['removed']),fmt(d['remaining']),r] for d,n,r in zip(clean['steps'],['检查编号','按编号去重','解析时间','检查经纬度','剔除越界点'],['编号不能为空','保留首次出现的编号','可解析且年份为 2025','两个坐标都须有效','本次越界点均为 (0, 0)'])],[3.3,2.6,2.8,8],(0,3))
    p('采用包含奥黑尔机场的宽限界框，经度 −87.96° 至 −87.50°，纬度 41.63° 至 42.04°。该规则筛除明显异常点，不据此声称每个点都严格落在行政边界内。71,149 个不同位置对应 107,967 起事故，同址重复出现的 36,818 条记录均保留。')
    sub('坐标变换')
    p('用 PyProj 将 WGS84 经纬度转换到 NAD83 / UTM 16N（EPSG:26916）。指定 always_xy=True，先传经度，再传纬度。首条样本投影为 (448176.1902, 4624124.9556) 米。这样计算平面欧氏距离时，两个方向使用同一单位。[3]')
    picture(4,'图 2　有效事故的位置分布。道路中心线为 2016 年 8 月历史底图。[4]',15.5)
    p('用当地时间重算小时、月份、星期及周末标记。训练表中 214 条记录缺伤亡信息，已报伤亡合计 24,782 人，其中死亡 92 人。以上数字只涵盖有有效位置的事故。')

    head('4　从核密度梯度推导均值漂移')
    p('设 n 个二维位置为 xᵢ，窗口中心为 y，带宽 h > 0。令 uᵢ = ‖y − xᵢ‖² / h²，用径向轮廓 k 和归一化常数 C 写出二维核密度估计。[5]')
    mathline('f̂(y) = ',frac('C',['n',power('h','2')]),' ∑ k(',low('u','i'),')')
    p('对 y 使用链式法则。令 g(u) = −k′(u)，记非负权重 wᵢ = g(uᵢ)。当权重之和为正，可把梯度分成标量因子与向量两部分。')
    mathline('∇f̂(y) = ',frac('2C',['n',power('h','4')]),' ∑ ',low('w','i'),' (',low('x','i'),' − y)')
    mathline(' = ',frac(['2C ∑ ',low('w','i')],['n',power('h','4')]),' ( ',frac(['∑ ',low('w','i'),low('x','i')],['∑ ',low('w','i')]),' − y )')
    p('括号中的向量就是均值漂移量 mₕ(y)。取 Epanechnikov 轮廓 k(u) = max(1 − u, 0)，窗口内部的 g 恒为 1，外部为 0。边界处导数不唯一，代码约定距离等于 h 时计入邻域。平坦权重来自这个导数，直接对常数窗求导不会得到相同推导。')
    sub('平坦核更新')
    mathline(low('N','h'),'(y) = { i : ‖',low('x','i'),' − y‖ ≤ h }')
    mathline(low('m','h'),'(y) = ',frac(['∑ ',low('x','i')],['|',low('N','h'),'(y)|']),' − y')
    mathline(low('y','t+1'),' = ',low('y','t'),' + ',low('m','h'),'(',low('y','t'),')')
    p('最后一个求和只遍历当前邻域。每步将窗口移到邻域算术平均位置，再重新找邻居。由于正标量不改变方向，非零漂移沿着局部密度增加方向。邻域集合随窗口变化，步长可能先降后升。收敛位置依赖起始点，无法保证找到全局最高峰。')
    sub('终止与适用条件')
    p('本实验取位移范数不超过 0.001h 为停止条件，同时设置最多 300 次更新。只在有样本的网格初始化。二维正方形网格内最远点距格心至多 h / √2，小于 h，所以各起始窗口都非空。程序遇到非有限坐标、无效带宽或空邻域时明确报错。')
    head('5　三种实现与标签生成')
    grid([['版本','搜索与更新','验证用途'],['V1','NumPy 扫描全部样本，用距离平方筛选','直接检查公式'],['V2','cKDTree 半径查询，批量对邻居坐标求和','全量主实验'],['V3','scikit-learn MeanShift，传入相同网格种子','独立库对照']],[2,9.7,5],(0,1,2))
    sub('基础版每个种子的一次更新')
    code('d = X - y\nneighbors = X[np.einsum("ij,ij->i", d, d) <= h * h]\nnext_y = neighbors.mean(axis=0)\nshift = np.linalg.norm(next_y - y)\ny = next_y\nif shift <= tol:\n    break')
    p('上述代码摘自 algorithms/meanshift.py 的 _v1，省略记录轨迹和异常检查的语句。矩阵 X 每行是一个事故点。einsum 逐行计算两个坐标差的平方和，axis=0 分别对两个方向求均值。')
    sub('候选峰如何变成最终标签')
    p('把每个方向的坐标除以 h 并四舍到最近整数，半整数按偶数取整。每个有点的网格只保留一个格心。按最后一次窗口内点数降序处理候选位置，票数相同时按横坐标再纵坐标降序。选择一个位置后抑制 h 以内其他候选，避免一个峰被多个种子重复报告。')
    p('所有事故按最近保留中心分配，等距时自编版优先较早中心。去除没有分到任何事故的候选并连续编号。100 米时有 11 个这样的候选，报告采用 10,150 个非空簇。grid=False 可从全部样本开始，计算量随种子数上升。')
    sub('效率和一致性')
    p('若有 S 个种子，平均更新 T 次，V1 邻域扫描约需 S × T × n 次距离判断。V2 先建 KD 树，按批次只更新仍在移动的窗口，使用并行半径查询并按邻域大小调整批次。树搜索仍受邻域内点数影响，大带宽可能使查询和求和都变慢。')
    p('V3 使用 cluster_all=True。为与自编版更新次数对齐，依据本机库的更新后计数规则设置 max_iter=299。主实验的 2,283 个初始窗口都在迭代上限前停止。代码固定随机种子 32，保存硬件、软件版本和模型参数。[6]')
    head('6　正确性检验与真实迭代')
    picture(16,'图 3　合成数据只用于正确性检验。三组各 160 点，标准差均为 165。',10.3)
    p('合成样本均值为 (−900, −400)、(900, −400)、(0, 1000)。三版与生成标签的调整兰德指数（ARI）均为 1。真实事故无类别真值，ARI 只比较分区。')
    grid([['数据','样本数','比较版本','非空簇数','对 V3 的 ARI'],['合成高斯','480','V1、V2、V3','3','1.000'],['事故子样本','5,000','V1、V2、V3','588','1.000'],['全年有效记录','107,967','V2、V3','607',fmt(full['ari'],3)]],[3.6,2.5,4.2,2.7,3.7],(0,2))
    p('给定相同种子和参数，用匈牙利算法按最小总距离匹配 607 对中心，最大差异约 1.69 × 10⁻⁸ 米。浮点求和顺序可影响末位数字。对齐后的标签分歧为 0 条。')
    p('图 4 的 500 米窗口从 (447000, 4636000) 米移至 293 个点的均值 (447047.34, 4636171.78) 米，首步移动 178.18 米。')
    picture(3,'图 4　最长轨迹更新 53 次，首尾相距约 1,400 米，末步位移为零。',11.2)
    head('7　从事故热点到排查顺序')
    picture(6,'图 5　按米制坐标识别的空间簇。道路和社区边界仅供定位。',15.8)
    sub('表 2　500 米带宽下按簇内事故数排序的前五个区域')
    grid([['序号','簇内最常见路名','事故数','已报伤亡','其中死亡','缺报数']]+[[a['rank'],a['street_name'],fmt(a['count']),a['injuries_total'],a['injuries_fatal'],a['injuries_total_missing']] for a in spots[:5]],[1.7,5.9,2.2,2.6,2.4,1.9],(0,1),9.5)
    p('607 个区域中，589 个涉及多个路名。1 号区域的 1,889 起事故涉及 35 个不同路名。最常见的 ONTARIO ST 仅占 188 起（约 10.0%），其余 1,701 起分散在另外 34 个路名下。')
    p('按事故数排查，先看 1 号。按已报伤亡人数排查，先看 3 号。3 号有 1,674 起事故，比 1 号少 215 起，已报伤亡却有 337 人，比 1 号的 297 人多 40 人。两地各有 1 起事故缺报伤亡人数。')
    p('500 米是搜索半径。程序把事故分给最近的中心，19,019 个点距所属中心超过 500 米。距离中位数为 293.2 米，95% 分位数为 718.5 米。另有 7 个簇仅含 1 起事故，无法说明事故反复发生。')
    head('8　带宽如何改变空间尺度')
    grid([['带宽 / 米','簇数','单点簇','中位规模','最大规模','轮廓系数','耗时 / 秒']]+[[fmt(r['bandwidth']),fmt(r['clusters']),fmt(r['singletons']),fmt(r['median_size'],1),fmt(r['max_size']),fmt(r['silhouette'],3),fmt(r['seconds'],3)] for r in bw],[2.5,2,2,2.5,2.5,2.5,2.7],(),9.5)
    picture(8,'图 6　同一批事故点在不同带宽下的空间分组，完整八档标签已保存。',15.4)
    p('100 米时轮廓系数最高，但 1,241 个簇只含一个点，规模中位数仅 6 起。2,000 米时最大簇纳入 13,137 起，难以分辨相邻街区。500 米保留局部差异，同时大幅减少单点簇，因此选作课堂主尺度。这一选择没有经过风险标签或道路管理半径校准。')
    p('1,500 米到 2,000 米时，轮廓系数从 0.326 回升至 0.334。簇数持续减少不保证各指标单调。500 米拟合还记录了轨迹，表中是单次耗时，多次测量见第 11 节。')
    head('9　三种算法的对照实验')
    p('三种算法读取相同的 107,967 行坐标。K-means 采用 k-means++，一次初始化，最多 300 轮，将 K 设为 607 以控制簇数。DBSCAN 在 100 米范围至少 15 点形成核心点，检验紧邻事故能否构成连通区域。该门槛是对照条件，未做最优参数搜索。')
    picture(11,'图 7　相同空间输入下的不同划分。DBSCAN 的噪声标签为 −1。',15.6)
    grid([['算法','簇数','噪声占比','轮廓系数','CH','DB','秒']]+[[r['algorithm'],fmt(r['clusters']),f"{float(r['noise_ratio']):.2%}",fmt(r['silhouette'],3),fmt(r['calinski_harabasz']),fmt(r['davies_bouldin'],3),fmt(r['seconds'],3)] for r in cmp],[3.4,1.7,2.4,2.5,2.7,1.9,2.1],(0,),9.5)
    p('K-means 的轮廓系数和 CH 均较高，最大簇只有 690 起，符合其倾向于控制簇内平方误差的目标。Mean Shift 无需先给 K，最大簇 1,889 起，DB 略低于 K-means。两者各有优势。')
    p('DBSCAN 排除 31,487 个噪声点后，最大连通簇仍有 8,859 起。其 DB 较低，但评价点集发生变化，不能仅据此宣布算法优胜。此处的运行时间包含拟合和赋标，不含计算评价指标及绘图。')
    head('10　指标定义与可比性')
    p('对同一有效点集，设 K 为簇数，N 为参与评分的点数。以欧氏距离计算。噪声比例的分母仍是全部输入记录，以下三个指标只计算非噪声点。若有效簇不足两个或每个点单独成簇，返回空值表示不适用。[7]')
    sub('轮廓系数')
    mathline('s(i) = ',frac('b(i) − a(i)','max{a(i), b(i)}'))
    p('a(i) 是点 i 到同簇其他点的平均距离，b(i) 是它与其他各簇平均距离的最小值。单点簇该项记 0。固定种子 32，在每种算法的非噪声点中抽取 2,000 个查询点，各点对全部有效成员计算距离并取平均。分数越高通常表示簇内更紧密、簇间更分离。')
    sub('Calinski–Harabasz 指数与 Davies–Bouldin 指数')
    mathline('CH = ',frac('B / (K − 1)','W / (N − K)'),'        DB = ',frac('1','K'),' ∑ ',low('max','j ≠ i'),' ',frac([low('S','i'),' + ',low('S','j')],['‖',low('c','i'),' − ',low('c','j'),'‖']))
    p('B 为按簇大小加权的簇质心对全局均值的平方离差和，W 为簇内平方离差和。Sᵢ 表示该簇成员到算术质心 cᵢ 的平均距离，DB 外层对簇 i 求和。CH 越大、DB 越小通常越好。二者均用全部非噪声点计算，指标中的质心可与密度峰不同。')
    picture(10,'图 8　内部评分随带宽变化，评价的是划分结构。',13.5)

    head('11　计算性能与硬件利用')
    p('程序识别到 Intel Core Ultra 7 265K，20 个物理核心、20 个逻辑处理器，系统可见内存 23.50 GiB。使用 Windows 11 与 Python 3.13.13，NumPy 2.5.5、SciPy 1.18.1、scikit-learn 1.10.0。未使用 GPU。')
    def bench(n,v,w=1):return find(perf,n=n,version=v,workers=w)
    grid([['样本量','V1 / 秒','V2 单线程','V2 四线程','V3 / 秒','加速比']]+[[fmt(n),*[fmt(bench(n,v,w)['seconds'],3) for v,w in [('V1',1),('V2',1),('V2',4),('V3',1)]],fmt(bench(n,'V2',4)['speedup'],2)+' 倍'] for n in [1000,5000,10000,20000,50000,100000]],[2.6,2.4,3.1,3.1,2.5,3],(),9.5)
    p('按同一随机排列截取前 n 行，所有版本使用相同的 500 米网格种子。每个配置至少 3 次，累计至少 0.2 秒，报告含网格、迭代、合并和赋标的拟合时间中位数。加速比为同规模 V1 时间除以四线程 V2 时间。表内各耗时单位均为秒。',10.5,False,gray)
    picture(18,'图 9　测量进程在不同线程数下的计算与内存占用。',14.8)
    r=bench(100000,'V2',4)
    p(f"10 万条时，V2 四线程耗时 {float(r['seconds']):.3f} 秒，为基础版的 {float(r['speedup']):.2f} 倍速度。八线程用时 {float(bench(100000,'V2',8)['seconds']):.3f} 秒。额外线程需要调度，且查询外的操作仍占时间。多线程收益随规模而变。CPU 以进程时间除以墙钟时间和逻辑核心数，RSS 取每 10 毫秒及起止时点的进程驻留内存峰值，可能漏掉瞬时峰值。")
    head('12　分时段和天气条件下的热点')
    p('按芝加哥当地时间划分组别。昼间为 06 时至 18 时前，夜间取其余时段。早晚高峰各取三小时。工作日仅按周一到周五划分，不扣除节假日。分别对每组以 500 米重新拟合，组间编号没有对应关系。')
    picture(12,'图 10　同一范围内分别拟合的时段热点。',14.8)
    grid([['划分','事故数','簇数','最大簇','组内占比','常见路名']]+[[name,fmt(r['n']),r['clusters'],r['top_count'],f"{float(r['top_share']):.2%}",r['street_name']] for name,r in zip(['昼间','夜间','早峰 07–10','晚峰 16–19','工作日','周末'],time[:6])],[2.9,2.1,1.8,2.1,2.5,5.3],(0,5),9.5)
    p('晚峰比早峰多 6,126 起，最大簇中心相距约 1.05 千米。工作日每天平均 303.7 起，周末 276.1 起。按天气分组，晴天、雨天、雪天分别有 84,781、6,496、3,526 起，其最大簇分别占组内 3.18%、1.80%、1.30%。另有 8,807 起天气为 UNKNOWN。天气持续时间与交通流量未知，不能推断个体风险。')
    head('13　时段分布与现场复查')
    picture(17,'图 11　按记录的月份、小时和天气统计有效事故。',15.6)
    p('8 月事故总数最多，为 10,095 起。换算日均后，6 月 333.6 起，高于 8 月的 325.6 起。15 时至 16 时前共有 8,606 起，为小时总量峰值。统计窗口长度会改变比较，应同时查看总量和分母。')
    sub('如何从清单找到要查的路口？')
    p('打开 output/排查候选清单.csv，按任务比较事故数和已报伤亡人数两项排名，记下平台序号。双击 start.bat，在城市总览的热点排名中分别点击 1 号和 3 号，放大地图查看事故集中在哪些路口、哪些路段。')
    p('在时空演化页按月份和时段筛选，查看事故是否反复集中在同一位置。聚类中心可能偏离道路，出发前要用最新路网核对路口和来车方向。到现场核查视距、标线和过街设施，并与事故记录对照。聚类结果本身不能解释成因。')
    sub('使用边界')
    p('系统只收录 2025 年的数据，底图采用历史道路中心线。时空页沿用全年聚类标签。要比较分时段重新拟合的结果，请查看 temporal.csv。热力图颜色表示平滑后的事故密度，不能据此推断每车次风险。')
    head('14　结论、局限与复现实验')
    p('芝加哥案例中，单看路名排名很难判断相邻道路上的事故是否集中在同一个街区。按位置聚类后，排查人员可以根据任务选择首查区域。事故数最多的是 1 号，已报伤亡人数最多的是 3 号。')
    p('单一带宽难以兼顾中心城区与外围。欧氏距离还可能把河道两岸、铁路两侧或立交上下层的事故分到一起。下一步可按道路网络距离复核分组，并留出部分月份检验热点能否持续出现。')
    p('本次尚未进行跨城市验证。其他城市可以沿用聚类方法，使用当地样本重新选择坐标投影、校准带宽并检验结果。')
    sub('复现步骤与结果定位')
    p('解压工程并双击 run_experiments.bat，依次校验数据、清洗投影、运行实验、核对分组和生成图表。scripts/inspection_list.py 按事故编号合并标签和原始属性，生成排查清单。重跑会更新结果，请先保存原副本。')
    grid([['目录或文件','用于复查的内容'],['data/raw 与 data/processed','原始记录、有效训练样本及完整事故编号'],['output/models','参数、分区、中心、真实和人工验证轨迹'],['output/tables','聚类标签、中心匹配、排名与分组明细'],['output/metrics','评价指标、分次计时、性能与验证日志'],['output/figures','300 DPI PNG、SVG 与 PDF 科研图']],[6.5,10.2],(0,1),10)
    sub('数据来源与参考文献')
    cite('[1] City of Chicago. ','Traffic Crashes - Crashes，数据说明与字段字典。',source['source'])
    cite('[2] Socrata. ','SODA Consumer API，查询、分页与限流说明。','https://dev.socrata.com/consumers/getting-started.html')
    cite('[3] EPSG 26916. ','NAD83 / UTM zone 16N，投影定义。','https://epsg.io/26916')
    a=p('[4] City of Chicago. ',10,False,gray,4);link(a,'Street Center Lines，','https://data.cityofchicago.org/d/6imu-meau');link(a,'Community Areas。','https://data.cityofchicago.org/d/igwz-8jzy')
    cite('[5] Comaniciu D, Meer P. 2002. ','Mean Shift: A Robust Approach Toward Feature Space Analysis. IEEE TPAMI, 24(5), 603–619.','https://doi.org/10.1109/34.1000236')
    cite('[6] Scikit-learn. ','MeanShift，参数与平坦核实现。','https://scikit-learn.org/stable/modules/generated/sklearn.cluster.MeanShift.html')
    cite('[7] Scikit-learn. ','Clustering performance evaluation，内部指标与 ARI。','https://scikit-learn.org/stable/modules/clustering.html#clustering-performance-evaluation')
    doc.save(out/'第32组_实验报告.docx')
def talk():
    baseline('第32组 UrbanShift 课堂汇报讲稿','课堂讲稿')
    items=js(root/'docs/talk.json')
    groups=[0,5,9,13,17]
    for i,r in enumerate(items):
        if i in groups:
            heading=['开场与数据来源','样本与数学原理','实现与验证','热点与算法比较','评价、演示与结论'][groups.index(i)]
            head(heading,i!=0)
            if i==0:p('第32组课堂汇报讲稿　　建议讲解约 10 分钟，另留 2 分钟演示。',10,False,gray)
        sub(f"{i+1:02d}　{r['title']}")
        p(r['talk'],12)
    doc.save(out/'第32组_课堂汇报讲稿.docx')
if __name__=='__main__':
    import sys
    if 'talk' in sys.argv:talk()
    else:report()

