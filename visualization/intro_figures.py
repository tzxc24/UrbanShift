"""Generate the reusable method diagram and a local, unlabelled point-density map for the introduction."""
from figures import (page, foot, finish, plt, mpl, Circle, FancyArrowPatch, BLUE, TEAL, GRAY,
    points, lines, np, LinearSegmentedColormap, LineCollection, gaussian_filter, FIG)


def method():
    f=page('从事故位置到热点清单','对事故坐标进行聚类，保留编号，便于回查原始记录。',ref='Mean Shift')
    stages=[
        ('01','整理记录','事故编号','检查位置和时间','按唯一编号去重'),
        ('02','转换坐标','米制距离','选用当地适用的投影','保留同址不同事故'),
        ('03','搜索密度峰','邻域均值','选择搜索半径','更新圆心直至收敛'),
        ('04','分配标签','最近中心','合并相邻候选峰','为每起事故分组'),
        ('05','核查结果','热点清单','比较不同带宽','分析事故数与伤亡')]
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
    foot(f,'迁移到其他城市时，需重新检查坐标范围、投影和搜索半径。')
    finish(f,'method_pipeline')


def local_map():
    # Map a small inner section of the observed road network without the administrative outline.
    extent=[440300,446300,4631400,4638900]
    left,right,bottom,top=extent
    pts=points()
    x,y=pts.T
    histogram=np.histogram2d(y,x,bins=(600,480),range=[[bottom,top],[left,right]])[0]
    density=gaussian_filter(histogram,5)
    colors=['#071A30','#0A2542','#0B3458','#0A4C68','#066983','#048B99','#14A7B2','#5DD8D1','#FFBF62','#FF8052']
    cmap=LinearSegmentedColormap.from_list('point-density',colors)
    f=plt.figure(figsize=(8,10),facecolor='#071A30')
    a=f.add_axes((0,0,1,1))
    a.imshow(np.sqrt(density),extent=extent,origin='lower',cmap=cmap,vmin=0,
             vmax=np.quantile(np.sqrt(density),.998),interpolation='bilinear')
    for key,color,width,alpha in [('roads','#76CDF1',.49,.34),('major','#B0EDFF',1.04,.51),('rivers','#0A2239',3.4,.88)]:
        roads,b=lines(key)
        keep=(b[:,0]<=right)&(b[:,1]<=top)&(b[:,2]>=left)&(b[:,3]>=bottom)
        a.add_collection(LineCollection([roads[i] for i in np.nonzero(keep)[0]],colors=color,lw=width,alpha=alpha))
    a.scatter(x,y,s=1.18,c='#DBFFFF',alpha=.59,edgecolor='none')
    a.set(xlim=(left,right),ylim=(bottom,top),aspect='equal')
    a.set_axis_off()
    f.savefig(FIG/'local_density.png',dpi=240,facecolor='#071A30')
    plt.close(f)


if __name__=='__main__':
    method()
    local_map()
