import numpy as np,pandas as pd,json,matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import Circle
from pathlib import Path
import os
b=Path(os.environ['PR'])
D=json.loads((b/'data/map/chicago.json').read_bytes())
X=pd.read_csv(b/'data/processed/training_samples.csv',usecols=['x_m','y_m']).values
T=b/'output/tables'
L=pd.read_csv(T/'clusters.csv').cluster_id.values
W=pd.read_csv(T/'bandwidth_labels.csv')
A=np.array([447927.5955,4637048.8197]);B=np.array([448035.2647,4637251.4856]);P=np.array([448178.419,4637144.5444]);Q=np.array([448184.5219,4637151.1093])
blue='#0861af';green='#007f78';orange='#d34b15';navy='#102f49'
def axes(c,w,h):
 global ax
 fig=plt.figure(figsize=(7.5,7.5*h/w),dpi=220,facecolor='#f0f5f8')
 ax=fig.add_axes([0,0,1,1]);ax.axis('off');ax.set_xlim(c[0]-w/2,c[0]+w/2);ax.set_ylim(c[1]-h/2,c[1]+h/2)
 for k,col,lw in [('rivers','#bcdef1',9),('roads','#c4d2db',1),('major','#b5c7d5',1.8)]:
  lines=[r for r in D[k] if min(abs(x-c[0]) for x,y in r)<w+200 and min(abs(y-c[1]) for x,y in r)<h+200]
  ax.add_collection(LineCollection(lines,colors=col,linewidths=lw,zorder=0))
 return (abs(X[:,0]-c[0])<=w/2)&(abs(X[:,1]-c[1])<=h/2)
def save(n):plt.savefig(str(n)+'.png');plt.close()
def pts(m,col,size=5):ax.scatter(*X[m].T,c=col,s=size,linewidths=0,alpha=.74)
def label(p,t,c,off):
 ax.annotate(t,p,xytext=off,textcoords='offset points',ha='center',va='center',fontsize=17,weight='bold',color=c,bbox=dict(fc='white',ec='none',pad=3),arrowprops=dict(arrowstyle='-',color=c,lw=1.6))
def dot(p,c):ax.scatter(*p,c=c,s=133,edgecolors='white',linewidths=1.7,zorder=3)
m=axes((P+Q)/2,45,30)
for p,c,t,o in [(P,blue,'MICHIGAN AVE',(-91,-65)),(Q,orange,'RANDOLPH ST',(87,65))]:dot(p,c);label(p,t,c,o)
ax.plot(*np.array([P,Q]).T,c=navy,lw=2,ls='--')
save('pair')
c=np.array([447000,4636000]);m=axes(c,1610,1120);z=np.linalg.norm(X-c,axis=1)<=500
pts(m&~z,'#aabcc9',8);pts(z,blue,12);ax.add_patch(Circle(c,500,fc='none',ec=blue,lw=1.6))
y=X[z].mean(0);dot(c,navy);dot(y,orange);ax.annotate('',y,c,arrowprops=dict(arrowstyle='-|>',lw=2.7,color=orange,mutation_scale=18,shrinkB=6));label(c,'O',navy,(-42,-33));label(y,'M',orange,(42,31));save('step')
m=axes((A+B)/2,1920,1320);pts(m,'#94aabe',5)
for p,t,col,o in [(A,'A   1,061',orange,(-100,-60)),(B,'B   1,100',blue,(105,55))]:
 ax.add_patch(Circle(p,500,ec=col,fc=col+'16',lw=2));dot(p,col);label(p,t,col,o)
save('merge')
m=axes(B,2240,1540);z=np.linalg.norm(X-B,axis=1)<=500;g=L==1
pts(m&~g,'#abbac4');pts(g&z,blue,9);pts(g&~z,green,10);pts(z&~g,orange,14);ax.add_patch(Circle(B,500,ec=navy,fc='none',lw=2,ls='--'));dot(B,navy);save('assign')
for h in [100,500,2000]:
 m=axes(B,4200,2410);ids=W['h'+str(h)].values[m];ax.scatter(*X[m].T,c=plt.cm.tab20((ids*7)%20),s=14,linewidths=0);save('bw'+str(h))
