"""Render all figures from the saved run: python visualization/figures.py.

Optional integer figure numbers render selected figures, e.g. 4 5 6.
Output is a white 11.2 × 6.4 inch page, vector PDF/SVG and 300 dpi PNG.
"""
from __future__ import annotations

import argparse
import json
import os
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
(ROOT / 'tmp').mkdir(exist_ok=True)
os.environ.setdefault('MPLCONFIGDIR', str(ROOT / 'tmp'))
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
import matplotlib.ticker as mt
import numpy as np
import pandas as pd
from matplotlib import font_manager as fm
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, FancyArrowPatch, Polygon, Rectangle
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

OUT = ROOT / 'output'
FIG = OUT / 'figures'
FIG.mkdir(parents=True, exist_ok=True)
MODELS = OUT / 'models'
TRAIN = ROOT / 'data/processed/training_samples.csv'
LAYER = ROOT / 'data/map/chicago.json'
CJK = ['Microsoft YaHei', 'Noto Sans CJK SC', 'Source Han Sans SC', 'PingFang SC', 'SimHei']
FONT = next((f for f in CJK if f in {x.name for x in fm.fontManager.ttflist}), CJK[0])
NAVY, GRAY, MID = '#112E49', '#4B667A', '#8097A6'
BLUE, DEEP, TEAL = '#2465B4', '#143F7A', '#007F80'
ORANGE, RED, GOLD = '#DE6229', '#AD3243', '#EDAE41'
LIGHT, GRID, PALE = '#EBF3FA', '#DAE5ED', '#F4F8FB'
COLORS = [BLUE, TEAL, ORANGE, '#9361B6', '#1B879D', '#984358', '#CC9930',
          '#5276B8', '#499048', '#A65323', '#4F4794', '#983877']
HEAT = LinearSegmentedColormap.from_list('Heat', ['#F5FAFC','#DBEDF2','#9CD6DA','#58BCC2',
        '#1C929F','#19618D','#243D7B','#6E346B','#BD4143','#F5913E','#FFD061'])
mpl.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': [FONT, 'DejaVu Sans'],
                     'font.size': 11, 'font.weight': 'normal', 'text.color': NAVY,
                     'axes.labelcolor': GRAY, 'axes.titlecolor': NAVY,
                     'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.spines.left': False, 'axes.edgecolor': GRID, 'axes.linewidth': .95,
                     'axes.labelpad': 8, 'axes.titleweight': 'bold', 'axes.titlesize': 13,
                     'xtick.color': GRAY, 'ytick.color': GRAY, 'xtick.major.size': 0,
                     'ytick.major.size': 0, 'xtick.major.pad': 7, 'ytick.major.pad': 7,
                     'axes.unicode_minus': False, 'legend.frameon': False,
                     'figure.facecolor': 'white', 'savefig.facecolor': 'white',
                     'svg.fonttype': 'path', 'pdf.fonttype': 42, 'pdf.compression': 6,
                     'path.simplify_threshold': .03, 'mathtext.fontset':'dejavusans'})
MEMO = {}


@lru_cache(None)
def load(name):
    if name == 'train':
        return pd.read_csv(TRAIN, usecols=['crash_record_id','x_m','y_m','crash_hour',
                           'crash_month','street_name','weather_condition','injuries_total'])
    section = 'metrics' if name in {'comparison','validation','bandwidth','performance'} else 'tables'
    return pd.read_csv(OUT / section / f'{name}.csv')


@lru_cache(None)
def traces():
    return json.loads((MODELS / 'trajectories.json').read_text(encoding='utf-8-sig'))


@lru_cache(None)
def geo():
    return json.loads(LAYER.read_text(encoding='utf-8'))


def xy(df):
    return df[['x_m', 'y_m']].to_numpy()


@lru_cache(None)
def points():
    return xy(load('train'))


def page(title, note, *, city=False, ref='City of Chicago  /  2025'):
    f = plt.figure(figsize=(11.2, 6.4))
    f.text(.043, .929, title, weight='bold', size=20, va='center')
    f.text(.043, .868, note, color=GRAY, size=11.1, va='center')
    f.add_artist(Line2D([.043,.957],[.818,.818], color=GRID, lw=.85))
    f.text(.956, .932, 'URBANSHIFT     /     32', color=TEAL, size=10.2, ha='right', weight='bold')
    if city:
        ref='City of Chicago   /   事故 2025 · 路网 2016 · EPSG:26916'
    f.text(.957, .034, ref, color=GRAY, size=8.6, ha='right', va='center')
    return f


def foot(f, text):
    f.text(.043, .034, text, color=GRAY, size=9.2, va='center')


def finish(f, tag):
    for ext in ('png','svg','pdf'):
        f.savefig(FIG / f'{tag}.{ext}', dpi=300, format=ext)
    plt.close(f)
    print(f'Generated {tag}', flush=True)


def chart(f, loc, title='', grid='y'):
    a = f.add_axes(loc)
    if title:
        a.set_title(title, pad=14, loc='left')
    a.set_axisbelow(True)
    if grid:
        a.grid(axis=grid, color=GRID, lw=.8, alpha=.9)
    a.yaxis.set_major_locator(mt.MaxNLocator(nbins=5))
    a.tick_params(labelsize=10)
    return a


def scale(a, x, y, length, label):
    a.plot([x,x+length],[y,y],color=NAVY,lw=2.2,solid_capstyle='butt',zorder=9,
           path_effects=[pe.withStroke(linewidth=4,foreground='white')])
    a.text(x + length/2, y + length*.065,label,ha='center',va='bottom',size=9,color=NAVY,
           zorder=10,path_effects=[pe.withStroke(linewidth=3,foreground='white')])


@lru_cache(None)
def limits():
    x0,y0,x1,y1 = geo()['bounds']
    p = points()
    return (min(x0,p[:,0].min())-400, min(y0,p[:,1].min())-400,
            max(x1,p[:,0].max())+400, max(y1,p[:,1].max())+400)


def within(p, box):
    x0,y0,x1,y1 = box
    return (p[:,0]>=x0)&(p[:,0]<=x1)&(p[:,1]>=y0)&(p[:,1]<=y1)


@lru_cache(None)
def lines(key):
    curves = [np.array(s) for s in geo()[key]]
    return curves, np.array([[*c.min(0),*c.max(0)] for c in curves])


def backdrop(f, loc, box=None, *, roads=False, water=True, light=False, steps=None):
    full = box is None
    if full:
        box = limits()
    x0,y0,x1,y1 = box
    a = f.add_axes(loc,facecolor='white')
    a.set_axis_off()
    a.set_aspect('equal')
    a.set(xlim=(x0,x1),ylim=(y0,y1))
    for i,ring in enumerate(geo()['city']):
        a.add_patch(Polygon(ring, facecolor=('white' if light or i else '#F2F6F9'),
                            edgecolor='#9CB5C3', lw=.65, zorder=-5))
    layers=[('areas','#D5E2E8',.5), ('major','#D1DBE4' if full else '#C1CFDA',.5 if full else 1.1)]
    if roads:
        layers.insert(0,('roads','#DEE7EC',.48))
    if water:
        layers.append(('rivers','#88C6DE',.9 if full else 2.5))
    for key,c,width in layers:
        data, bounds = lines(key)
        idx = np.where((bounds[:,0]<=x1)&(bounds[:,2]>=x0)&
                       (bounds[:,1]<=y1)&(bounds[:,3]>=y0))[0]
        a.add_collection(LineCollection([data[j] for j in idx], colors=c,lw=width,zorder=-3))
    if full:
        a.text(.873,.816,'密歇根湖',transform=a.transAxes,ha='center',color='#719BAE',size=9)
        a.annotate('',(.088,.194),(.088,.091),xycoords='axes fraction',
                   arrowprops={'color':NAVY,'arrowstyle':'-|>','lw':1.15,'mutation_scale':14})
        a.text(.088,.196,'N',ha='center',va='bottom',size=10,transform=a.transAxes,weight='bold')
    if steps:
        scale(a,x0+(x1-x0)*.04, y0+(y1-y0)*.045, steps,
              f'{steps/1000:g} km' if steps>=1000 else f'{steps:g} m')
    return a


def outline(a, box, color=ORANGE):
    x0,y0,x1,y1 = box
    a.add_patch(Rectangle((x0,y0),x1-x0,y1-y0,fill=False,color=color,lw=1.75,
                          zorder=5,path_effects=[pe.withStroke(linewidth=3.25,foreground='white')]))


def street_labels(a, box, cap=5, *, local=False):
    x0,y0,x1,y1 = box
    w,h=x1-x0,y1-y0
    used=[]
    for x,y,name,angle in geo()['streetLabels']:
        if not (.145 < (x-x0)/w < .855 and .14 < (y-y0)/h < .87):
            continue
        if any(n==name or abs((a0-x)/w)<.29 and abs((b0-y)/h)<.24 for a0,b0,n in used):
            continue
        a.text(x,y,name,ha='center',va='center',size=8.5 if local else 9.5,color=NAVY,
               rotation=angle,zorder=8,path_effects=[pe.withStroke(linewidth=3,foreground='white')])
        used.append((x,y,name))
        if len(used)>=cap:
            break


def colored(coords, labels, al=1):
    """Assign contrasting colors to nearby clusters. Hues repeat across the city."""
    codes = np.unique(labels[labels>=0])
    colors = np.full(len(labels),'#A5B2BF',dtype='<U7')
    if not len(codes):
        return colors
    keep=labels>=0
    y=np.searchsorted(codes,labels[keep])
    n=np.bincount(y)
    cent=np.column_stack([np.bincount(y,weights=v)/n for v in coords[keep].T])
    neighbors=cKDTree(cent).query(cent,k=min(10,len(cent)))[1]
    ink=np.full(len(cent),-1)
    for j in np.argsort(-n):
        palette=set(ink[np.atleast_1d(neighbors[j])])
        ink[j]=next((k for k in np.roll(np.arange(len(COLORS)), -int(j%len(COLORS))) if k not in palette),0)
    colors[keep]=np.array(COLORS)[ink[y]]
    return colors


def pipeline():
    df=load('train')
    meta=json.loads((ROOT/'data/metadata/preprocessing_report.json').read_text(encoding='utf-8-sig'))
    h=load('hotspots')
    f=page('从事故记录到城市热点', '坐标决定聚类，时间、天气与伤亡字段用于分组解释。')
    stages=[
        ('01','获取',f"{meta['raw_rows']:,} 条记录",'Socrata 分页下载','核对总数与唯一编号'),
        ('02','预处理',f'{len(df):,} 条样本','去重并检查坐标','投影至 EPSG:26916'),
        ('03','搜索','500 m 带宽','网格种子与 KD 树','迭代更新邻域均值'),
        ('04','分配',f'{len(h):,} 个聚类','抑制相邻候选中心','按最近中心分配标签'),
        ('05','检验',f"{len(load('bandwidth'))} 组带宽",'比较三种聚类算法','分析时空分布和耗时')]
    for j,(ix,name,number,t1,t2) in enumerate(stages):
        x=.13+j*.185
        color=TEAL if j in [2,3] else BLUE
        if j<4:
            f.add_artist(FancyArrowPatch((x+.033,.635),(x+.152,.635),arrowstyle='-|>',
                         transform=f.transFigure,mutation_scale=14,color='#A4BCCB',lw=1.4))
        f.add_artist(Circle((x,.635),.04,transform=mpl.transforms.Affine2D().scale(1/1.75,1).
                     translate(x*(1-1/1.75),0)+f.transFigure,facecolor=color,edgecolor='none'))
        f.text(x,.635,ix,weight='bold',size=12,color='white',va='center',ha='center')
        f.text(x,.50,name,weight='bold',size=15,ha='center')
        f.text(x,.414,number,weight='bold',size=12.2,color=color,ha='center')
        f.text(x,.307,t1,ha='center',size=10.7,color=GRAY)
        f.text(x,.247,t2,ha='center',size=10.7,color=GRAY)
    foot(f,'交付内容包括逐条标签、热点排名、实验图表和本地交互地图。')
    finish(f,'01_pipeline')



def cover():
    """Unlabelled cover illustration from the same projected linework."""
    sea='#071A30'
    f = plt.figure(figsize=(8,10), facecolor=sea)
    a = f.add_axes([0,0,1,1])
    a.set_aspect('equal')
    a.set_axis_off()
    xmin,ymin,xmax,ymax = limits()
    cx,cy=(xmin+xmax)/2,(ymin+ymax)/2
    dx=(xmax-xmin)*.535
    a.set(xlim=(cx-dx,cx+dx),ylim=(cy-dx*1.25,cy+dx*1.25))
    for i,ring in enumerate(geo()['city']):
        a.add_patch(Polygon(ring,facecolor=sea if i else '#0B3151',edgecolor='#24879B',lw=.65,
                            path_effects=[pe.withStroke(linewidth=9,foreground='#0C2942',joinstyle='round'),
                                          pe.withStroke(linewidth=3,foreground='#12445D',joinstyle='round')]))
    for key,color,width,alpha in [('areas','#4C7696',.28,.55),('roads','#37769A',.38,.85),
                                  ('major','#2989A7',1.8,.48), ('major','#69DBEA',.46,.98),
                                  ('rivers','#1395B4',1.9,.9), ('rivers','#70F0DA',.6,.98)]:
        a.add_collection(LineCollection(lines(key)[0],colors=color,lw=width,alpha=alpha))
    # The eastern lakefront is highlighted along the actual community boundary.
    coast=max(geo()['city'],key=len)
    east=[(p,q) for p,q in zip(coast,coast[1:]) if p[0]>444000 and p[1]>4623000]
    a.add_collection(LineCollection(east,colors='#64EFE4',lw=1.05,capstyle='round'))
    f.savefig(FIG/'cover.png', facecolor=sea,dpi=300)
    plt.close(f)
    print('Generated cover',flush=True)




def square(center, half=800):
    x,y=center
    return x-half,y-half,x+half,y+half


def principle():
    p=points()
    old,new=np.array(traces()['real'][0][:2])
    r=500
    shift=np.linalg.norm(new-old)
    near=np.linalg.norm(p-old,axis=1)<=r
    assert np.allclose(p[near].mean(0),new)
    box=square(old,640)
    local=within(p,box)
    f=page('平坦核窗口中的一次均值更新',
           f'真实轨迹的第 1 步。半径 {r} m，窗内 {near.sum():,} 条事故记录参与计算，每条记录的权重相同。',city=True)
    a=backdrop(f,[.031,.09,.427,.695],box,roads=True)
    a.scatter(*p[local&~near].T,color='#AABFCB',s=6,lw=0)
    a.scatter(*p[near].T,color=BLUE,s=8,alpha=.65,lw=0)
    a.add_patch(Circle(old,r,fc='none',ec=BLUE,lw=1.75))
    a.plot([old[0],old[0]+r],[old[1],old[1]],ls='--',lw=1.6,c=NAVY)
    a.annotate('',new,old,arrowprops=dict(arrowstyle='-|>',lw=3,color=ORANGE,
               mutation_scale=18,shrinkA=4,shrinkB=7),zorder=6)
    for v,col,txt,dx,dy in [(old,NAVY,'起点',0,-77),(new,ORANGE,'新均值',15,82),
                            (old,GRAY,'500 m',300,-65)]:
        if txt!='500 m':
            a.scatter(*v,s=115,facecolor=col,edgecolor='white',lw=1.7,zorder=5)
        a.text(v[0]+dx,v[1]+dy,txt,size=11,ha='center',va='center',color=col,weight='bold',
               path_effects=[pe.withStroke(linewidth=4,foreground='white')])
    for i,(t,formula,label) in enumerate([
        ('确定邻域',r'$N_h(y)=\{x_i:\Vert x_i-y\Vert\leq h\}$',f'{near.sum():,} 条'),
        ('计算均值',r'$\overline{x}=\frac{1}{|N_h(y)|}\sum_{x_i\in N_h(y)} x_i$',
         f'权重 1/{near.sum()}'),
        ('移动中心',r'$m_h(y)=\overline{x}-y,\quad y\leftarrow \overline{x}$',f'{shift:.1f} m')]):
        v=.718-.222*i
        f.text(.49,v,t,size=13,weight='bold')
        f.text(.946,v,label,size=12.4,ha='right',color=TEAL if i<2 else ORANGE,weight='bold')
        f.text(.49,v-.093,formula,size=16.5,color=DEEP)
        if i<2:
            f.add_artist(Line2D([.49,.946],[v-.142]*2,color=GRID,lw=.8))
    foot(f,'蓝点参与本轮均值计算。下一轮重新确定邻域。')
    finish(f,'02_principle')


def trajectory():
    p=points()
    path=np.array(traces()['real'][0])
    d=np.linalg.norm(np.diff(path,axis=0),axis=1)
    total=np.linalg.norm(path[-1]-path[0])
    mid=(path.max(0)+path.min(0))/2
    box=square(mid, np.ptp(path,axis=0).max()*.5+600)
    local=within(p,box)
    f=page('搜索窗口如何移向局部密度峰',
           f'选取迭代次数最多的网格种子，记录 {len(d)} 次更新。起点与终点相距 {total:,.0f} m，末步位移 {d[-1]:.2f} m。',city=True)
    a=backdrop(f,[.029,.089,.431,.697],box,roads=True,steps=500)
    a.scatter(*p[local].T,s=4,lw=0,c='#6D9CBC',alpha=.42)
    for j,col,txt in [(0,BLUE,'起点'),(-1,TEAL,'终点')]:
        v=path[j]
        a.add_patch(Circle(v,500,edgecolor=col,lw=1.5,ls='--',facecolor='none'))
        a.scatter(*v,s=110,lw=1.5,c=col,ec='white',zorder=6)
        a.text(v[0],v[1]+(-155 if j==0 else 175),txt,ha='center',color=col,
               weight='bold',path_effects=[pe.withStroke(linewidth=4,foreground='white')])
    a.plot(*path.T,lw=2.25,marker='o',ms=3,markeredgewidth=0,color=ORANGE,zorder=4,
           path_effects=[pe.withStroke(linewidth=4,foreground='white')])
    b=chart(f,[.535,.237,.41,.437],'每一步的位移（m）')
    b.plot(np.arange(1,len(d)+1),d,color=ORANGE,lw=1.8,marker='o',ms=3.5)
    b.set_xlim(.5,len(d)+.5)
    b.set_ylim(0,d.max()*1.05)
    b.set_xlabel('迭代次数')
    b.xaxis.set_major_locator(mt.MaxNLocator(6,integer=True))
    b.text(.99,.93,'停止阈值 0.5 m',ha='right',va='top',transform=b.transAxes,color=TEAL,weight='bold')
    b.axhline(.5,ls='--',lw=1.2,c=TEAL)
    foot(f,'虚线圆为首末窗口，半径均为 500 m。橙线连接实际更新位置。')
    finish(f,'03_trajectory')


def gaussian():
    g=load('gaussian')
    p=xy(g)
    ps=[np.array(path) for path in traces()['gaussian']]
    m=load('validation').query("dataset=='gaussian' and version=='V2'").iloc[0]
    f=page('已知结构下的聚类验证',
           f'人工验证集由 3 个二维高斯分布生成，共 {len(p)} 个样本。网格产生 {len(ps)} 个种子，最终保留 {int(m.clusters)} 个中心。',
           ref='人工验证数据   /   NumPy · 随机种子 32')
    labels=g.cluster_id.to_numpy()
    colors=np.array([BLUE,TEAL,ORANGE])
    grid=np.linspace(-1650,1650,145)
    density=gaussian_filter(np.histogram2d(*p.T,bins=(grid,grid))[0].T,5)
    centers=(grid[:-1]+grid[1:])/2
    for i,(head,sub) in enumerate([('原始样本','未输入类别标签'),('密度与轨迹','线段连接窗口中心'),('V2 聚类',f'相对真值的 ARI = {m.ari_vs_truth:.3f}')]):
        x=.04+i*.314
        a=f.add_axes([x,.194,.293,.515])
        a.set_axis_off()
        a.set(xlim=(-1650,1650),ylim=(-1525,1775),aspect='equal')
        a.add_patch(Rectangle((-1650,-1525),3300,3300,fc=PALE,ec=GRID,lw=1,zorder=-3))
        a.set_title(head,pad=9,size=13)
        if i==1:
            a.contourf(centers,centers,density,levels=np.linspace(.01,density.max(),14),
                       cmap='Blues',alpha=.93)
            for path in ps:
                a.plot(*path.T,color=ORANGE,lw=1.3,marker='.',ms=3)
                a.scatter(*path[0],color=ORANGE,s=17,ec='white',lw=.5,zorder=4)
        else:
            a.scatter(*p.T,s=11,c=BLUE if i==0 else colors[labels],alpha=.7,lw=0)
            if i==2:
                for path in ps:
                    a.scatter(*path[-1],s=85,c=NAVY,edgecolors='white',lw=1,marker='P',zorder=3)
        f.text(x+.1465,.134,sub,size=11,ha='center',color=GRAY)
    foot(f,'人工点仅用于实现验证，不计入芝加哥事故样本。')
    finish(f,'16_gaussian')



def twin_map(f,box,heading,*,streets=False):
    f.text(.195,.754,'全市分布',weight='bold',ha='center',size=12)
    f.text(.668,.754,heading,weight='bold',ha='center',size=12)
    a=backdrop(f,[.034,.086,.321,.638],steps=5000)
    b=backdrop(f,[.379,.086,.579,.638],box,roads=streets,steps=1000)
    outline(a,box)
    outline(b,box,GRID)
    return a,b


def downtown():
    # Fixed metro window across the three spatial figures.
    return 441900,4633650,452700,4640450


def spatial():
    p=points()
    box=downtown()
    local=within(p,box)
    f=page('事故点沿城市道路分布',
           f'全年共 {len(p):,} 条有效事故记录，其中 {local.sum():,} 条位于右图范围，占全市样本的 {local.mean():.1%}。',city=True)
    a,b=twin_map(f,box,'市中心及周边街区',streets=True)
    a.scatter(*p.T,color=BLUE,s=.52,alpha=.42,lw=0)
    b.scatter(*p[local].T,color=BLUE,s=2.75,alpha=.57,lw=0)
    street_labels(b,box,6)
    foot(f,'橙框对应右图。重合的事故坐标保留，点的深浅受叠加影响。')
    finish(f,'04_spatial')


@lru_cache(None)
def field():
    p=points()
    x0,y0,x1,y1=limits()
    step=100
    gx=np.arange(np.floor(x0/step)*step-800,x1+1000,step)
    gy=np.arange(np.floor(y0/step)*step-800,y1+1000,step)
    mesh,_,_=np.histogram2d(*p.T,bins=(gx,gy))
    assert mesh.sum()==len(p)
    z=gaussian_filter(mesh.T,250/step)*(1000/step)**2
    return gx[:-1]+step/2,gy[:-1]+step/2,z


def colorbar(f,loc,norm,values,label):
    ax=f.add_axes(loc)
    cb=f.colorbar(mpl.cm.ScalarMappable(norm=norm,cmap=HEAT),cax=ax,
                  orientation='horizontal',ticks=values)
    cb.solids.set_rasterized(False)
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=9,pad=5)
    ax.set_title(label,size=10,weight='normal',loc='left',pad=6)


def density():
    x,y,z=field()
    box=downtown()
    f=page('事故密度在市中心形成连续高值区',
           '在 100 m 网格上汇总事故次数，再以标准差 250 m 的高斯核平滑，两个视图使用同一色标。',city=True)
    a,b=twin_map(f,box,'市中心及周边街区')
    norm=mpl.colors.PowerNorm(.43,vmin=0,vmax=z.max())
    levels=norm.inverse(np.linspace(.04,1,28))
    for panel,view in ((a,limits()),(b,box)):
        u,v,s,t=view
        ix=(x>=u-200)&(x<=s+200)
        iy=(y>=v-200)&(y<=t+200)
        panel.contourf(x[ix],y[iy],z[iy][:,ix],levels=levels,cmap=HEAT,norm=norm,
                       alpha=.97,antialiased=False,zorder=-1)
    street_labels(b,box,4)
    colorbar(f,[.849,.608,.095,.023],norm,[0,500,1700],'起 / km²')
    foot(f,'密度图用于描述空间分布，未按交通流量调整。')
    finish(f,'05_density')


def clusters():
    h=load('hotspots')
    lp=load('clusters')
    assert lp.crash_record_id.equals(load('train').crash_record_id)
    p=points()
    box=downtown()
    ix=within(p,box)
    j=within(xy(h),box)
    f=page('Mean Shift 识别的事故热点',
           f'带宽 500 m，全市保留 {len(h):,} 个中心。最大簇有 {h["count"].max():,} 起事故，最常见的道路为 {h.street_name.iloc[0].title()}。',city=True)
    a,b=twin_map(f,box,'局部标签与聚类中心',streets=True)
    a.scatter(*xy(h).T,s=h['count']*.086,c=np.where(h['rank']<=10,ORANGE,TEAL),
              edgecolor='white',lw=.35,alpha=.84)
    c=colored(p[ix],lp.cluster_id.to_numpy()[ix])
    b.scatter(*p[ix].T,s=5.2,c=c,lw=0,alpha=.76)
    b.scatter(*xy(h)[j].T,marker='P',s=54,c=NAVY,ec='white',lw=.95,zorder=4)
    for r in h.head(5).itertuples():
        if within(np.array([[r.x_m,r.y_m]]),box)[0]:
            b.annotate(str(r.rank),(r.x_m,r.y_m),xytext=(13,7),textcoords='offset points',
                       bbox=dict(boxstyle='circle,pad=.17',fc=NAVY,ec='white',lw=.8),
                       ha='center',va='center',size=9,color='white',weight='bold',zorder=5)
    foot(f,'左图圆面积表示簇规模，橙色为前十。右图按簇着色，十字为中心，数字为前五名。')
    finish(f,'06_clusters')


def density3d():
    x,y,z=field()
    f=page('从三维视角观察事故密度',
           '竖向高度对应平滑后的事故密度。横向为投影坐标，色彩从浅蓝到暖黄表示密度从低到高。',ref='City of Chicago   /   2025 · EPSG:26916')
    a=f.add_axes([-.055,-.055,.81,.98],projection='3d',computed_zorder=False)
    a.set_box_aspect([1,1.2,.58],zoom=.9)
    a.view_init(elev=26,azim=-48)
    X,Y=np.meshgrid(x/1000,y/1000)
    # Crop only empty margins added for convolution. Density is computed at 100 m.
    norm=mpl.colors.PowerNorm(.43,vmin=0,vmax=z.max())
    a.plot_surface(X[::2,::2],Y[::2,::2],z[::2,::2],rstride=1,cstride=1,linewidth=.08,
                   cmap=HEAT,norm=norm,antialiased=False,shade=True)
    for axis in (a.xaxis,a.yaxis,a.zaxis):
        axis.set_pane_color((1,1,1,0))
        axis.line.set_color('#A6BACA')
        axis._axinfo['grid'].update(color='#DDE6ED',linewidth=.6)
        axis.set_major_locator(mt.MaxNLocator(5))
    a.tick_params(labelsize=8,pad=1)
    a.set_xlabel('东向（km）',size=9,labelpad=0)
    a.set_ylabel('北向（km）',size=9,labelpad=0)
    a.set_zlabel('起 / km²',size=9,labelpad=3)
    y0,x0=np.unravel_index(z.argmax(),z.shape)
    f.text(.704,.654,'平滑密度峰值',size=13,weight='bold')
    f.text(.704,.553,f'{z.max():,.0f}',size=27,color=TEAL,weight='bold')
    f.text(.704,.469,f'东向  {x[x0]/1000:,.2f} km',color=GRAY)
    f.text(.704,.409,f'北向  {y[y0]/1000:,.2f} km',color=GRAY)
    colorbar(f,[.704,.237,.228,.027],norm,[0,100,500,1000,1700],'平滑密度（起 / km²）')
    foot(f,'100 m 网格，核标准差 250 m。曲面每隔一个格点绘制。')
    finish(f,'07_density3d')






def compare_map(mode):
    df=load('train')
    bandwidth=mode=='bandwidth'
    if bandwidth:
        metrics=load('bandwidth').set_index('bandwidth')
        labels=load('bandwidth_labels')
        centers=load('bandwidth_centers')
        items=[('100 m',100,'h100'),('500 m',500,'h500'),('2,000 m',2000,'h2000')]
        title='带宽改变局部热点的分辨率'
        note='同一片街区中，小窗口保留更多局部峰值。扩大窗口后，邻近事故会归入范围更大的簇。'
    else:
        metrics=load('comparison').set_index('algorithm')
        labels=load('clusters')
        assert df.crash_record_id.equals(labels.crash_record_id)
        centers=load('comparison_centers')
        items=[(tag,tag,col) for tag,col in zip(['Mean Shift','K-means','DBSCAN'],
                                               ['cluster_id','kmeans','dbscan'])]
        title='三种算法在相同街区上的聚类结果'
        params=json.loads((MODELS/'parameters.json').read_text(encoding='utf-8'))
        note=(f'全市样本 {len(df):,} 条。Mean Shift 带宽 500 m，K-means 的 K 为 {params["kmeans"]["k"]}，'
              f'DBSCAN 的邻域半径 {params["dbscan"]["eps"]} m，最少 {params["dbscan"]["min_samples"]} 点。')
    f=page(title,note,city=True)
    box=(439900,4631800,449900,4641950)
    p=points()
    ix=within(p,box)
    q=p[ix]
    for i,(name,key,col) in enumerate(items):
        x=.042+i*.313
        a=backdrop(f,[x,.19,.29,.514],box,roads=False,steps=2000)
        outline(a,box,GRID)
        r=metrics.loc[key]
        f.text(x+.145,.742,name,size=13,weight='bold',ha='center')
        y=labels[col].to_numpy()[ix]
        keep=y>=0
        c=colored(q,y)
        if not keep.all():
            a.scatter(*q[~keep].T,c='#8493A2',s=1.7,lw=0,alpha=.65)
        a.scatter(*q[keep].T,c=c[keep],s=2.55 if key!=100 else 1.65,lw=0,alpha=.87)
        if bandwidth:
            group=centers[centers.bandwidth==key]
            cp=xy(group)
            a.scatter(*cp[within(cp,box)].T,c=NAVY,marker='P',s=8 if key==100 else 28,
                      edgecolor='white',lw=.4,zorder=5)
            sub=f'全市 {int(r.clusters):,} 簇    中位数 {r.median_size:g} 起'
        else:
            sub=f'全市 {int(r.clusters):,} 簇    噪声 {r.noise_ratio:.1%}'
        f.text(x+.145,.123,sub,size=10.7,ha='center',color=DEEP)
    if bandwidth:
        foot(f,'十字表示聚类中心。色彩循环使用，仅区分相邻簇。')
    else:
        foot(f,'DBSCAN 的灰点为噪声。色彩用于区分相邻簇，三图标签相互独立。')
    finish(f,'08_bandwidth_maps' if bandwidth else '11_algorithms')


def temporal():
    t=load('temporal')
    c=load('temporal_centers')
    f=page('不同时间段的热点位置与集中程度',
           '每个时间段分别以 500 m 带宽聚类。圆面积按该簇占本组事故的比例缩放，橙色为各时段最大簇。',city=True)
    entries=[('day','白天','06–18 时'),('night','夜间','18–次日 06 时'),
             ('am','早高峰','07–10 时'),('pm','晚高峰','16–19 时')]
    box=(437900,4627100,451200,4646950)
    for i,(v,label,time) in enumerate(entries):
        x=.04+.234*i
        r=t[t.value==v].iloc[0]
        group=c[c.value==v]
        a=backdrop(f,[x,.186,.212,.55],box,steps=3000)
        outline(a,box,GRID)
        cp=xy(group)
        mask=within(cp,box)
        share=(group['count'].to_numpy()/r.n)
        a.scatter(*cp[mask].T,s=share[mask]*9500,c=TEAL,alpha=.83,lw=.5,ec='white')
        a.scatter(r.x_m,r.y_m,s=r.top_share*9500,c=ORANGE,ec='white',lw=.9,zorder=5)
        f.text(x+.106,.75,f'{label}  {time}',size=11.2,weight='bold',ha='center')
        f.text(x+.106,.147,f'组内共 {r.n:,} 起',size=10.3,color=GRAY,ha='center')
        f.text(x+.106,.095,f'最大簇占 {r.top_share:.2%}',size=11,weight='bold',color=DEEP,ha='center')
    foot(f,'四图范围相同。时段按当地时间左闭右开划分，组内占比不代表出行风险。')
    finish(f,'12_temporal')



def band_axes(a,v,values,ink,*,ticks=False):
    a.set_xscale('log')
    a.set_xticks(v,labels=[str(n) for n in v] if ticks else [])
    a.xaxis.set_minor_locator(mt.NullLocator())
    a.set_xlim(90,2300)
    a.axvline(500,color=ORANGE,ls='--',lw=1,zorder=0)
    a.plot(v,values,color=ink,lw=2.3,marker='o',ms=6,mec='white',mew=.9)
    a.scatter(500,values[v==500],s=72,c=ORANGE,lw=1,ec='white',zorder=5)
    a.tick_params(axis='x',labelsize=9)
    if ticks:
        a.set_xlabel('带宽（m）',size=10)


def band_counts():
    d=load('bandwidth').sort_values('bandwidth')
    v=d.bandwidth.to_numpy()
    f=page('带宽增大时，簇数量下降、单簇规模上升',
           f'带宽从 {v.min()} m 增至 {v.max():,} m，聚类数量由 {d.clusters.iloc[0]:,} 降至 {d.clusters.iloc[-1]:,}，'
           f'每簇事故数的中位数由 {d.median_size.iloc[0]:g} 升至 {d.median_size.iloc[-1]:,.0f}。')
    for j,(name,col,color,tick) in enumerate([
        ('聚类数量（个）','clusters',BLUE,[30,100,300,1000,3000,10000]),
        ('簇规模中位数（起）','median_size',TEAL,[5,15,50,150,500,1500,5000])]):
        a=chart(f,[.101+.468*j,.215,.383,.48],name)
        a.set_yscale('log')
        y=d[col].to_numpy()
        band_axes(a,v,y,color,ticks=True)
        a.set_yticks(tick,labels=[f'{n:,}' for n in tick])
        a.set_ylim(tick[0]*.60,tick[-1]*2.15)
        a.yaxis.set_minor_locator(mt.NullLocator())
        for i,(x,z) in enumerate(zip(v,y)):
            if i in (1,4,6):
                continue
            a.annotate(f'{z:,.1f}'.removesuffix('.0'),(x,z),xytext=(0,10),
                       textcoords='offset points',ha='center',color=color if x!=500 else ORANGE,weight='bold',size=10)
    foot(f,'横纵轴均为对数刻度。橙点对应主模型带宽 500 m。')
    finish(f,'09_bandwidth_counts')


def band_metrics():
    d=load('bandwidth').sort_values('bandwidth')
    v=d.bandwidth.to_numpy()
    q=d.loc[d.silhouette.idxmax()]
    f=page('不同带宽下的内部评价与计算耗时',
           f'{q.bandwidth:,.0f} m 的轮廓系数最高，但有 {q.singletons:,} 个簇只含一起事故。选带宽还要考虑热点的空间尺度。')
    for j,(name,col,color) in enumerate([
        ('轮廓系数  ↑','silhouette',BLUE),('Calinski–Harabasz 指数  ↑','calinski_harabasz',TEAL),
        ('Davies–Bouldin 指数  ↓','davies_bouldin',DEEP),('拟合耗时（s）','seconds',TEAL)]):
        a=chart(f,[.106+.47*(j%2),.532-.36*(j//2),.38,.199])
        a.set_title(name,size=11.6,loc='left',pad=7)
        y=d[col].to_numpy()
        band_axes(a,v,y,color,ticks=j>1)
        if col=='calinski_harabasz':
            a.yaxis.set_major_formatter(mt.StrMethodFormatter('{x:,.0f}'))
        a.yaxis.set_major_locator(mt.MaxNLocator(4))
        a.tick_params(labelsize=9)
        a.margins(y=.15)
        a.text(.989,1.066,f'{y[v==500][0]:,.3f}' if y.max()<100 else f'{y[v==500][0]:,.0f}',
               transform=a.transAxes,ha='right',size=11.2,weight='bold',color=ORANGE)
    foot(f,'橙色数值对应 500 m。轮廓系数按固定种子抽样 2,000 个查询点，横轴为对数刻度。')
    finish(f,'10_bandwidth_metrics')


def ranking():
    d=load('hotspots').head(10)
    peak=d.iloc[0]
    f=page('事故次数最多的十个聚类',
           f'排名第一的簇有 {peak["count"]:,} 起事故，已报伤亡 {peak.injuries_total:,} 人。表中路名取簇内出现次数最多的道路。')
    pos=np.arange(len(d))
    a=chart(f,[.337,.13,.444,.57],grid=None)
    a.set(xlim=(0,d['count'].max()*1.18),ylim=(len(d)-.5,-.5))
    a.set_axis_off()
    a.barh(pos,d['count'],height=.56,color=[TEAL]+[BLUE]*9)
    for x,label in [(.044,'排名'),(.117,'簇号'),(.19,'常见道路'),(.337,'事故次数（起）'),
                    (.792,'已报伤亡（人）'),(.904,'缺报（起）')]:
        f.text(x,.733,label,size=10,weight='bold',color=GRAY)
    for j,r in enumerate(d.itertuples()):
        y=.70-(j+.5)*.57/len(d)
        ink=TEAL if not j else NAVY
        for x,txt in [(.045,f'{j+1:02d}'),(.12,str(r.cluster_id)),(.19,r.street_name.title()),
                      (.818,f'{r.injuries_total:,}'),(.925,str(r.injuries_total_missing))]:
            f.text(x,y,txt,va='center',color=ink if x!=.925 else GRAY,
                   size=10.4 if x!=.19 else 10,weight='bold' if j==0 else 'normal')
        a.text(r.count+35,j,f'{r.count:,}',va='center',weight='bold',color=ink,size=10.3)
    foot(f,'带宽 500 m。已报伤亡人数含死亡。缺报为伤亡人数缺失的事故记录数。')
    finish(f,'13_ranking')


def profile():
    d=load('train')
    hours=d.crash_hour.value_counts().sort_index()
    months=d.crash_month.value_counts().sort_index()
    weather=d.weather_condition.fillna('UNKNOWN').value_counts()
    f=page('全年事故的时间与天气特征',
           f'按芝加哥当地时间统计，{hours.idxmax():02d} 时这一小时的事故数最多。'
           f'{months.idxmax()} 月共 {months.max():,} 起，为全年最高。')
    a=chart(f,[.093,.49,.842,.233])
    a.set_title('每小时段的全年累计事故（起）',loc='left',size=12,pad=8)
    a.bar(hours.index,hours,color=[ORANGE if v==hours.max() else BLUE for v in hours],width=.72)
    a.set_xlim(-.65,23.65)
    a.set_xticks(np.arange(24))
    a.yaxis.set_major_formatter(mt.StrMethodFormatter('{x:,.0f}'))
    a.yaxis.set_major_locator(mt.MaxNLocator(3))
    a.text(hours.idxmax(),hours.max()*1.04,f'{hours.max():,}',size=10,ha='center',
           color=ORANGE,weight='bold')
    a.set_ylim(0,hours.max()*1.15)
    b=chart(f,[.093,.12,.381,.206])
    b.set_title('每月事故（起）',loc='left',size=12,pad=9)
    b.plot(months.index,months.values,color=TEAL,marker='o',mec='white',lw=2,ms=7)
    b.scatter(months.idxmax(),months.max(),color=ORANGE,s=42,zorder=5)
    b.set_xticks(range(1,13))
    b.yaxis.set_major_locator(mt.MaxNLocator(3))
    b.yaxis.set_major_formatter(mt.StrMethodFormatter('{x:,.0f}'))
    b.margins(y=.2)
    c=chart(f,[.616,.12,.317,.206],grid=None)
    c.set_title('天气条件（占比）',loc='left',size=12,pad=9)
    wc=['CLEAR','UNKNOWN','RAIN','SNOW','CLOUDY/OVERCAST']
    values=weather.reindex(wc,fill_value=0).tolist()
    shares=np.array([*values,len(d)-sum(values)])/len(d)
    c.barh(np.arange(6),shares,color=[TEAL]+[BLUE]*5,height=.61)
    c.set_yticks(np.arange(6),labels=['晴','未知','雨','雪','多云或阴','其他'])
    c.invert_yaxis()
    c.spines['bottom'].set_visible(False)
    c.set_xticks([])
    c.set_xlim(0,1)
    for j,v in enumerate(shares):
        c.text(v+.017,j,f'{v:.1%}',va='center',size=9.5,color=NAVY)
    foot(f,'仅统计坐标有效的事故。未按当月天数、天气持续时间或车流量校正。')
    finish(f,'17_profile')



def benchmark_axes(f, frame, title, *, log_y=False):
    a=chart(f,[.103,.213,.56,.496],title)
    a.set_xscale('log')
    if log_y:
        a.set_yscale('log')
        a.set_yticks([.005,.02,.1,.5,2,10,50],labels=['0.005','0.02','0.1','0.5','2','10','50'])
        a.yaxis.set_minor_locator(mt.NullLocator())
    n=np.sort(frame.n.unique())
    a.set_xticks(n,labels=[f'{k:,}' for k in n])
    a.xaxis.set_minor_locator(mt.NullLocator())
    a.set_xlim(.88*n.min(),1.12*n.max())
    a.set_xlabel('样本量（条）',size=10.5)
    a.tick_params(labelsize=10)
    return a


def runtime():
    d=load('performance')
    n=d.n.max()
    w=min(4,d.workers.max())
    last=d[d.n==n].set_index(['version','workers'])
    s1=last.loc['V1',1].seconds
    s2=last.loc['V2',w].seconds
    f=page('不同样本规模下的拟合时间',
           f'{n:,} 条样本时，NumPy 基础版耗时 {s1:.3f} s，KD 树版使用 {w} 个工作线程耗时 {s2:.3f} s。',
           ref='City of Chicago   /   2025 · 500 m')
    a=benchmark_axes(f,d,'耗时中位数（s）',log_y=True)
    f.text(.736,.741,f'{n:,} 条样本',size=12,weight='bold')
    for j,(v,z,name,col,marker) in enumerate([
            ('V1',1,'V1   NumPy',ORANGE,'o'),('V3',1,'V3   scikit-learn',BLUE,'s'),
            ('V2',w,f'V2   KD 树 · {w} 线程',TEAL,'D')]):
        group=d[(d.version==v)&(d.workers==z)]
        a.plot(group.n,group.seconds,marker=marker,lw=2.25,color=col,ms=7,
               mec='white',mew=1)
        y=.628-.182*j
        f.text(.735,y,name,color=col,size=11,weight='bold')
        f.text(.735,y-.079,f'{last.loc[v,z].seconds:.3f} s',color=col,size=18.5,weight='bold')
    foot(f,'双对数刻度。每组至少运行 3 次，耗时包括初始化、搜索、合并和分配。')
    finish(f,'14_runtime')


def speedup():
    v=load('performance')
    v=v[v.version=='V2']
    n=v.n.max()
    best=v.loc[v.groupby('n').seconds.idxmin()].sort_values('n')
    low,high=best.iloc[0],best.iloc[-1]
    f=page('KD 树优化与并行查询的加速效果',
           f'在 {int(low.n):,} 条样本下，{int(low.workers)} 线程最快。'
           f'到 {int(high.n):,} 条时，{int(high.workers)} 线程最快，相对基础版提速 {high.speedup:.2f} 倍。')
    a=benchmark_axes(f,v,'加速比（倍）')
    a.set_ylim(0,v.speedup.max()*1.10)
    f.text(.732,.742,f'{n:,} 条样本的加速比',size=12,weight='bold')
    for j,(w,d) in enumerate(v.groupby('workers')):
        col=[GRAY,BLUE,TEAL,ORANGE][j]
        a.plot(d.n,d.speedup,marker=['o','s','D','^'][j],color=col,lw=2.1,ms=7,mec='white',mew=.8)
        y=.621-.12*j
        f.text(.736,y,f'{w} 线程',color=col,size=11.5,weight='bold')
        f.text(.95,y,f'{d.loc[d.n==n,"speedup"].iloc[0]:.2f}×',ha='right',size=15,weight='bold',color=col)
    foot(f,'加速比等于同规模 V1 单线程耗时除以 V2 耗时。样本量使用对数刻度。')
    finish(f,'15_speedup')


def resources():
    v=load('performance')
    v=v[v.version=='V2']
    meta=json.loads((MODELS/'parameters.json').read_text(encoding='utf-8'))
    n=v.n.max()
    cores=meta['hardware']['logical_cores']
    f=page('不同线程配置下的进程资源占用',
           f'V2 优化版，测试机有 {cores} 个逻辑核心。CPU 占比以全部核心为分母，内存为整个 Python 进程的常驻集峰值。')
    legend=[]
    for k,(title,col) in enumerate([('进程 CPU 占比（%）','cpu_percent'),('峰值内存（MiB）','peak_mb')]):
        a=chart(f,[.076+.469*k,.248,.396,.449],title)
        for j,(w,d) in enumerate(v.groupby('workers')):
            c=[GRAY,BLUE,TEAL,ORANGE][j]
            curve,=a.plot(d.n,d[col],marker=['o','s','D','^'][j],color=c,lw=1.95,ms=6.5,
                          mec='white',mew=.8,label=f'{w} 线程')
            if k==0:
                legend.append(curve)
        ns=np.sort(v.n.unique())
        a.set_xscale('log')
        a.set_xticks(ns,labels=[f'{i/1000:g}' for i in ns])
        a.xaxis.set_minor_locator(mt.NullLocator())
        a.set_xlabel('样本量（千条）',size=10)
        a.set_xlim(.87*ns[0],1.14*n)
        a.tick_params(labelsize=10)
        a.margins(y=.12)
    f.legend(handles=legend,loc='center',bbox_to_anchor=(.5,.089),ncol=len(legend),fontsize=10)
    foot(f,'RSS 以 10 ms 间隔采样，并检查起止值。短于采样间隔的瞬时峰值可能漏记。')
    finish(f,'18_resources')


ALL = {
    1:pipeline, 2:principle, 3:trajectory, 4:spatial, 5:density, 6:clusters, 7:density3d,
    8:lambda: compare_map('bandwidth'), 9:band_counts, 10:band_metrics,
    11:lambda: compare_map('algorithm'), 12:temporal, 13:ranking, 14:runtime, 15:speedup,
    16:gaussian, 17:profile, 18:resources, 0:cover,
}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('numbers',nargs='*',type=int,help='1–18 or 0 for the cover. Default: all.')
    args=parser.parse_args()
    for n in args.numbers or ALL:
        if n not in ALL:
            parser.error('Select figure numbers from 0 to 18.')
        ALL[n]()


if __name__ == '__main__':
    main()


