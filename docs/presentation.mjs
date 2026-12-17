// Build under tmp/deck with the bundled @oai/artifact-tool runtime. All numbers refer to the submitted snapshot.
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {Presentation,PresentationFile} from '@oai/artifact-tool';
const root=process.cwd(), dir=path.join(root,'tmp/deck'), skill=process.env.SKILL_DIR, tools=path.join(skill,'container_tools');
const {makeSpeakerNotesParagraphs,finalizePresentation,applyPresentationChartFont}=await import(pathToFileURL(path.join(tools,'artifact_tool_utils.mjs')));
const {defineLayoutSlot,fillLayoutSlot,addSlideNumber}=await import(pathToFileURL(path.join(tools,'native_layout_slots.mjs')));
const d=JSON.parse(fs.readFileSync(path.join(dir,'values.json'),'utf8'));
const font='Microsoft YaHei',navy='#0B2D4B',ink='#1F3B53',teal='#007C7C',mute='#466279',blue='#1D63BC',light='#EAF3F8',pad=55;
const fontPolicy={basis:'design',families:[font],scriptFonts:{symbol:'Cambria Math'}};
const P=Presentation.create({slideSize:{width:1280,height:720}});
const pos=(left,top,width,height)=>({left,top,width,height});
const style=(size,color,bold=false,other={})=>({typeface:font,fontSize:size+'pt',color,bold,alignment:'left',verticalAlignment:'middle',autoFit:'none',wrap:'square',insets:0,...other});
const format=(v,digits=0)=>Number(v).toLocaleString('en-US',{minimumFractionDigits:digits,maximumFractionDigits:digits});
const master=P.masters.add('UrbanShift research'),layout=P.layouts.add('研究与证据');
layout.setParentLayoutId(master.id);
const titleSlot=defineLayoutSlot(layout,{name:'Title',type:'title',index:0,position:pos(pad,30,1170,64),style:style(30,navy,true)});
const subSlot=defineLayoutSlot(layout,{name:'Subtitle',type:'subtitle',index:1,position:pos(pad,104,1170,48),style:style(17,mute)});
addSlideNumber(master,{position:pos(1160,665,64,30),style:style(11,mute,false,{alignment:'right'})});
const city=d.src.source, road='City of Chicago, Street Center Lines (August 2016), https://data.cityofchicago.org/d/6imu-meau , Community Areas https://data.cityofchicago.org/d/igwz-8jzy';
const fit='algorithms/meanshift.py, output/models/parameters.json', ref='Comaniciu & Meer (2002), https://doi.org/10.1109/34.1000236',sk='https://scikit-learn.org/stable/modules/generated/sklearn.cluster.MeanShift.html';
const src='芝加哥市政府开放数据平台，2025 年事故记录。',own='第32组以芝加哥市政府 2025 年事故记录计算。', geo='芝加哥市政府，2025 年事故记录、2016 年道路中心线及社区边界。';
const noLine={style:'solid',width:0,fill:'none'};
let s,n=0;
function txt(text,x,y,w,h,pt=17,color=ink,bold=false,name='说明',extra={}){
 if(['Panel heading','Title','Subtitle'].includes(name)&&/[。.]$/.test(text))throw Error(text);
 const a=s.shapes.add({geometry:'textbox',name,position:pos(x,y,w,h),fill:'none',line:noLine});
 a.text=text;a.text.style=style(pt,color,bold,extra);return a;
}
function image(file,x,y,w,h,alt){
 let b=fs.readFileSync(file);let a=b.readUInt32BE(16)/b.readUInt32BE(20);
 let W=Math.min(w,h*a),H=W/a;
 s.images.add({blob:b,contentType:'image/png',alt,fit:'contain',position:pos(x+(w-W)/2,y+(h-H)/2,W,H)});
}
function pic(id,x=36,y=157,w=833,h=477){
 const dir=path.join(root,'output/figures');
 const f=fs.readdirSync(dir).find(v=>v.startsWith(String(id).padStart(2,'0')+'_')&&v.endsWith('.png'));
 image(path.join(dir,f),x,y,w,h,d.talk[n-1].title);
}
function notes(sources){
 s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[d.talk[n-1].talk],sources});
}
function slide(title,sub,sources,foot=own){
 ++n; s=P.slides.add({layoutId:layout.id});s.background.fill='#FFFFFF';
 if(/[。.]$/.test(title+sub)||/[。.]$/.test(title))throw Error(title);
 fillLayoutSlot(s,titleSlot,title);fillLayoutSlot(s,subSlot,sub);
 txt(foot,pad,666,1090,26,10.5,mute,false,'Source',{italic:true});
 notes(sources);
}
function panel(x,y,w,head,body,bh=138){
 txt(head,x,y,w,46,20,navy,true,'Panel heading');
 txt(body,x,y+56,w,bh,17,ink,false,'研究说明',{verticalAlignment:'top'});
}
function side(head,body,head2,body2,x=892){
 panel(x,188,1225-x,head,body);
 panel(x,408,1225-x,head2,body2);
}
function table(vals,widths,top=180,height=340,left=55,leftcols=[0],pt=16){
 const width=widths.reduce((a,b)=>a+b,0);
 let rows=vals.length,columns=widths.length;
 let t=s.tables.add({rows,columns,left,top,width,height,columnWidths:widths,values:vals});
 t.styleOptions={headerRow:false,bandedRows:false,firstColumn:false};
 t.borders.assign({style:'solid',fill:'#FFFFFF',width:1});
 for(let i=0;i<rows;i++){
 t.rows[i].height=height/rows;
 for(let j=0;j<columns;j++){
 const c=t.getCell(i,j);c.fill=!i?navy:i%2?'#EAF2F7':'#F6F9FB';
 c.margins={left:13,right:13,top:5,bottom:5};c.anchor='center';
 c.text.style=style(pt,!i?'#FFFFFF':ink,!i,{alignment:leftcols.includes(j)?'left':'right'});
 }
 }
 return t;
}
function bar(cats,values,heading,name,accent){
 txt(heading,60,164,760,46,18,navy,true,'Panel heading');
 const chart=s.charts.add('bar',{position:pos(48,232,802,367),barOptions:{direction:'column',grouping:'clustered',gapWidth:55},
 categories:cats,series:[{name,values,fill:blue,valuesFormatCode:'#,##0'}],hasLegend:false,
 dataLabels:{showValue:true,position:'outEnd',showSeriesName:false,showCategoryName:false,numberFormatCode:'#,##0',numberFormatSourceLinked:false,textStyle:{fontSize:'12pt',bold:true,fill:navy}},
 xAxis:{textStyle:{fontSize:'12pt',fill:ink}},yAxis:{min:0,max:12000,majorUnit:3000,numberFormatCode:'#,##0',textStyle:{fontSize:'12pt',fill:mute},majorGridlines:{style:'solid',width:1,fill:'#D9E5EF'}}});
 chart.series.getItemAt(0).apply({name,points:[{idx:accent,fill:teal}]});applyPresentationChartFont(chart,{fontFamily:font});
}
n=1;s=P.slides.add();s.background.fill='#071A30';
image('output/figures/local_density.png',704,0,576,720,'城市局部道路与事故点密度');
txt('UrbanShift',59,71,578,65,28,'#60E6DE',true,'项目英文名');
txt('基于 Mean Shift 聚类算法的\n城市交通事故热点识别\n与可视化分析系统',57,166,641,285,35,'#FFFFFF',true,'Title');
txt('如果今天只能排查一处，先去哪儿？',60,473,618,52,19,'#B2D5E3',false,'Subtitle');
txt('第32组     机器学习课程设计',60,598,590,50,17,'#FFFFFF',true,'小组信息');notes(['第32组绘制，局部路网与实测事故点。来源见 data/map/sources.json 和 data/metadata/data_source.json。']);

const cc='https://creativecommons.org/licenses/by/2.0/';
function photo(f,x,y,w,h,alt){
 s.images.add({blob:fs.readFileSync(path.join(root,'output/8min/assets',f)),contentType:'image/jpeg',alt,fit:'contain',position:pos(x,y,w,h)});
}
slide('道路排名告诉我们哪条路事故多，具体查哪一段？','排查人员需要一个能在地图上找到的地点，还要知道为什么先去那里',['Vincent Desjardins, 2010-06-09. https://www.flickr.com/photos/endymion120/4826711626/',cc,'照片原题与完整署名见 output/8min/assets/street_sources.md。'],'道路环境示意。摄影 Vincent Desjardins，2010 年，CC BY 2.0。');
photo('street_dearborn.jpg',55,167,720,480,'城市道路上的车流');
side('路名相同，地点可能很远','一条长街穿过多个街区。把全路的事故加起来，很难看出哪一段反复出事。','地点相近，路名可能不同','同一路口的事故可能分记在两条路上。按坐标分组，就能把附近的事故放在一起核查。',824);

slide('热点数量未知，如何决定聚类方式？','输入为二维坐标，输出为每条事故的簇标签和每个候选热点的中心位置',[ref,sk,'https://scikit-learn.org/stable/modules/clustering.html'],'方法依据为 Comaniciu 与 Meer（2002）及 scikit-learn 聚类文档。');
table([['算法','需要预先指定','如何分组','解释时要注意什么'],['K-means','簇数 K','压低簇内平方误差','先验簇数会影响分区'],['DBSCAN','邻域距离与最少点数','连接相邻的密集区域','部分记录会标为噪声'],['Mean Shift','搜索半径 h','迭代寻找局部密度峰','带宽决定观察尺度']],[220,305,320,325],182,326,55,[0,1,2,3],16);
txt('Mean Shift 用搜索半径确定观察尺度，再根据事故分布确定热点数量。',55,547,1170,76,19,teal,true,'研究设计');

slide('从事故坐标到可复查的热点清单','模型只用位置分组，再按编号查回每起事故的道路、时间和伤亡记录',[fit,'scripts/preprocess.py, visualization/intro_figures.py'],'第32组根据 Mean Shift 算法和项目实现整理。');
image('output/figures/method_pipeline.png',34,153,841,481,'通用的事故热点识别流程');
side('模型输入与输出','每起事故对应一对米制坐标。算法给出每个热点的中心和每起事故的分组。','换一座城市时','先检查本地坐标范围，选取适合当地的投影，再比较不同搜索半径下的分组。');

slide('芝加哥案例采用 109,120 条全年事故记录','按芝加哥当地时间选取 2025 年 1 月 1 日至 12 月 31 日的已发布记录',[city,'https://dev.socrata.com/consumers/getting-started.html','data/metadata/data_source.json'],src+' 数据集编号 85ca-t3if。');
bar(d.src.monthly.map((_,i)=>String(i+1)),d.src.monthly,'2025 年各月原始事故数（起）','事故数（起）',d.src.monthly.indexOf(Math.max(...d.src.monthly)));
side('11 页数据','每页最多 10,000 条，末页 9,120 条。按时间和唯一编号排序。','核验结果','下载前后的官方总数相同，事故编号无重复，12 个月均有记录。',883);

slide('原始记录中的空值与零值含义不同','表中是按时间和唯一编号排序的前五条事故，均发生在 2025 年 1 月 1 日',[city,'data/raw/chicago_crashes_2025.csv rows 2–6','data/metadata/schema.json'],src+' 事故编号仅展示前八位，经纬度保留五位小数。');
table([['编号前八位','时间','道路名称','纬度','经度','伤亡人数'],...d.raw.map(r=>[r.crash_record_id.slice(0,8),r.crash_date.slice(11,16),r.street_name,format(r.latitude,5),format(r.longitude,5),r.injuries_total===''?'缺失':String(Number(r.injuries_total))])],[187,120,318,172,185,188],171,345,55,[0,1,2],15.5);
txt('首条记录有位置，可参与聚类。伤亡人数缺失时单独计数，已报伤亡合计包含死亡人数。',55,548,1170,72,17,teal,true);

slide('清洗后保留 107,967 起有位置的事故','同一地点的不同事故都参与聚类，防止低估反复出现事故的位置',['data/metadata/preprocessing_report.json','scripts/preprocess.py','https://epsg.io/26916']);
table([['处理步骤','剔除量','保留量'],['编号与日期检查','0','109,120'],['缺少坐标','1,142','107,978'],['经纬度都为零','11','107,967']],[316,155,200],183,293);
txt('共有 71,149 个不同位置，保留同址的另外 36,818 起事故。',55,501,670,110,17,ink);
side('投影坐标','将 WGS84 经纬度转换为 EPSG:26916 平面坐标，按米计算欧氏距离。','属性处理','按当地时间提取月份、小时和周末标记。214 条事故缺伤亡信息。',778);

slide('每次把搜索窗口移到邻域均值','真实样本的第一步使用 500 米半径，圆内的每起事故权重相同',[fit,'output/models/trajectories.json, real[0]',road],geo);
pic(2);side('293 起事故','以格心为起点，分别求出圈内各点的横、纵坐标均值。','178.2 米','首步向东北移动。窗口半径不变，下一步重新选取邻居。');

slide('均值漂移向量与密度梯度同向','以二维核密度估计为起点，令 uᵢ = ‖y − xᵢ‖² / h²，C 为归一化常数',[ref,fit],'公式推导基于 Comaniciu 与 Meer（2002）。边界上按距离小于或等于 h 计入。');
function eq(label,formula,why,y){
 txt(label,55,y,247,52,18,teal,true,'Panel heading');
 txt(formula,300,y-3,920,54,22,navy,true,'可编辑公式',{typeface:font});
 txt(why,300,y+54,915,58,16.5,mute);
}
eq('核密度估计','f(y) = C / (nh²)  ∑ k(uᵢ)','以 f 表示密度估计，取 k(u) = max(1 − u, 0)。距离越近，该点对密度估计的贡献越大。',175);
eq('对位置求梯度','∇f(y) = 2C / (nh⁴)  ∑ wᵢ (xᵢ − y)','令 wᵢ = −k′(uᵢ)，窗口内的权重为 1，窗口外为 0。',326);
eq('提取正标量因子','mₕ(y) = (∑ wᵢ xᵢ) / (∑ wᵢ) − y','权重和大于零时，沿 mₕ 移动一步，新的 y 就是窗口内的均值。',477);

slide('从 2,283 个起始窗口得到 607 个非空簇','主模型使用 500 米带宽，最多更新 300 次，位移不超过 0.5 米时停止',[fit,'output/metrics/bandwidth.csv']);
table([['步骤','运算','本次运行结果'],['01   初始化','每个有样本的 500 米网格设置一个种子','2,283 个起点'],['02   迭代','查询圆内样本，移动到均值，再判断位移','最多更新 53 次'],['03   合并','按邻域支持数排序，抑制半径内较弱候选','保留 607 个中心'],['04   分配','将每条事故归到最近中心，剔除空峰','107,967 条标签']],[236,637,297],175,371,55,[0,1,2],16);
txt('所有起始窗口均在迭代上限前停止。簇编号从 0 开始，与事故严重程度无关。',55,563,1168,65,17,teal,true);

slide('NumPy 直接计算均值，KD 树加快邻域查询','两个自编版本共用带宽、网格起点、停止条件与中心合并规则',[fit,'algorithms/meanshift.py, _v1 and _v2'],'代码摘自第32组的 NumPy 基础实现，省略轨迹记录及异常检查。');
txt('基础版的单次更新',55,184,675,46,20,navy,true,'Panel heading');
const lines=['d = X - y','neighbors = X[np.einsum("ij,ij->i", d, d) <= h * h]','next_y = neighbors.mean(axis=0)','shift = np.linalg.norm(next_y - y)','y = next_y','if shift <= tol:','    break'];
lines.forEach((str,i)=>txt(str,55,258+46*i,707,43,16,i===2||i===5?teal:navy,i===2||i===5,'代码 '+(i+1),{typeface:font}));
side('V1 全量扫描','计算每个点与中心的距离平方，用布尔条件取出圆内样本。','V2 批量查询','KD 树只返回邻域成员。用四个线程查找邻居，已停止的窗口退出后续计算。',788);

slide('全量样本上，自编版与标准库的分区一致','V1 为 NumPy 基础版，V2 为 KD 树优化版，V3 为 scikit-learn MeanShift',[sk,'output/metrics/validation.csv, output/metrics/validation_full.json','output/tables/full_center_match.csv'],'人工高斯样本仅用于正确性检查。ARI 是调整兰德指数，用来比较两次划分。');
pic(16,34,178,703,402);
table([['样本','对照','簇数','ARI'],['高斯 480','三版','3','1.00'],['真实 5,000','三版','588','1.00'],['全年有效','V2 和 V3','607','1.00']],[159,133,91,88],187,241,754,[0,1],14);
txt('全量中心匹配后，最大偏差约为 1.69 × 10⁻⁸ 米。107,967 条标签的分歧数为 0。',759,468,460,140,17,ink);

slide('最长的真实轨迹经过 53 次更新','同一窗口的起点与终点相距约 1,400 米，末步位移为零',[fit,road,'output/models/trajectories.json, real[0]'],geo);
pic(3);side('为什么会回升？','随着搜索圆移动，邻居会加入或退出。位移可能在下降途中短暂增大。','何时结束？','这条轨迹的平均位置最终保持不变，满足 0.5 米的停止条件。');

slide('607 个候选区域中，589 个涉及多个路名','按位置分组后，同一片街区内登记在不同道路上的事故可以一起核查',[road,'output/tables/clusters.csv, output/tables/hotspots.csv','scripts/inspection_list.py, output/排查候选清单.csv'],own+' 以 500 米为带宽，在每个簇内对非空道路名称去重。');
pic(6);
side('1 号区域有 35 个路名','这里一共发生了 1,889 起事故。最常见的安大略街占 188 起，约为该区域的十分之一。','复查范围怎么定？','先在地图上定位中心，再核对周边事故点。500 米是搜索半径，最终按最近中心分组。');

slide('如果只能去一处，先去 1 号还是 3 号区域？','按簇内事故数排名，前五个区域合计 8,284 起，占有效事故的 7.67%',['output/tables/hotspots.csv, output/metrics/interpretation.json','data/metadata/schema.json'],own+' 区域按事故数排序。已报伤亡包括死亡人数，缺报量按事故条数统计。');
table([['区域','簇内最常见道路','事故数','已报伤亡','其中死亡','缺报条数'],...d.hot.map(r=>[r.rank+' 号',r.street_name,format(r.count),r.injuries_total,r.injuries_fatal,r.injuries_total_missing])],[115,390,145,175,175,170],169,342,55,[0,1],16);
txt('查事故频发地点，先看 1 号区域，全年共 1,889 起事故。\n查伤亡集中地点，先看 3 号区域，少了 215 起事故，已报伤亡却多了 40 人。',55,537,1165,94,17.5,teal,true);

slide('带宽增大，局部热点逐渐合并','八次拟合使用相同的 107,967 个事故点，横轴为带宽，单位为米',['output/metrics/bandwidth.csv, output/tables/bandwidth_centers.csv']);
bar(d.bandwidth.map(r=>format(r.bandwidth)),d.bandwidth.map(r=>Number(r.clusters)),'不同带宽下的非空簇数（个）','非空簇数（个）',3);
side('100 米','轮廓系数为 0.531，但有 1,241 个簇只有一个点，难以说明事故反复发生。','500 米','仅有 7 个单点簇。\n带宽扩大到 2,000 米时，全市只剩 31 个簇。',883);

slide('三种算法如何划分同一区域？','所有方法都使用全年有效事故点，下图展示相同范围的街区',[road,'output/tables/clusters.csv, output/models/parameters.json'],geo);
pic(11);side('控制簇数','K-means 使用 607 个中心，与主模型保持相同的簇数。','允许噪声','DBSCAN 取半径 100 米。\n核心点的邻域至少有 15 个点。');

slide('比较内部指标时，需要同时看噪声占比','轮廓系数和 CH 指数越高通常越好，DB 指数越低通常越好',['output/metrics/comparison.csv','algorithms/evaluation.py','https://scikit-learn.org/stable/modules/clustering.html#clustering-performance-evaluation'],own+' CH 和 DB 分别指 Calinski-Harabasz 指数和 Davies-Bouldin 指数。');
table([['算法','簇数','噪声占比','轮廓系数','CH 指数','DB 指数','耗时（秒）'],...d.comparison.map(r=>[r.algorithm,r.clusters,format(100*r.noise_ratio,2)+'%',format(r.silhouette,3),format(r.calinski_harabasz),format(r.davies_bouldin,3),format(r.seconds,3)])],[211,108,160,154,178,154,205],175,247,55,[0],15.5);
panel(55,460,544,'K-means 的轮廓系数较高','每种方法抽取 2,000 个查询点，与该方法的全部非噪声点计算距离。',105);
panel(652,460,571,'DBSCAN 排除了 31,487 个点','CH 和 DB 使用全部非噪声点。参与评价的点集不同，单个指标很难说明整体优劣。',111);

slide('晚高峰比早高峰多记录 6,126 起事故','各取三小时，以相同的 500 米带宽分别拟合，两个最大簇的中心相距约 1.05 千米',[road,'output/tables/temporal.csv, output/metrics/interpretation.json'],geo);
pic(12);side('按日期换算','周一至周五日均 303.7 起，周末日均 276.1 起。','比较的限制','缺少分时车流量，无法直接从事故总数推算出行风险。');

slide('10 万条样本上，四线程优化版提速约 52 倍','本机为 Intel Core Ultra 7 265K，20 个核心，系统可见内存约 23.5 GiB',['output/metrics/performance.csv, output/metrics/performance_runs.csv','output/models/parameters.json'],own+' 统一 500 米带宽，相同规模使用相同数据，每种配置至少重复 3 次。');
pic(14,35,180,716,409);
const perf=(v,w)=>format(d.performance.find(r=>r.n==='100000'&&r.version===v&&+r.workers===w).seconds,3);
table([['版本','中位耗时（秒）'],...[[1,1],[2,1],[2,4],[2,8],[3,1]].map(([v,w])=>['V'+v+'   '+w+' 线程',perf('V'+v,w)])],[206,246],178,316,771,[0],15);
txt('单线程优化版已明显缩短耗时。线程数增至 8 时，中位耗时略有上升。',776,510,446,119,16.5,ink);

slide('在 UrbanShift 里复查每一个热点','本机服务读取离线道路、真实事故与实验结果，参数修改可触发 Python 重新拟合',[road,'output/playwright/overview.png, backend/app.py, frontend/'],geo);
image('output/playwright/overview.png',52,157,817,485,'UrbanShift 实际运行截图');
side('核对空间结果','点选第 1 和第 3 名，核对区域位置、常见路名和小时分布。','复查算法行为','单步移动窗口，调整带宽后重新计算，按月播放并导出 CSV。',900);

slide('清单回答先去哪儿，事故原因仍要现场核实','按目标选出候选区域，再核对路段和时段，缩小现场排查范围',['output/metrics/interpretation.json','output/tables/hotspots.csv',city,road],geo);
pic(7,37,165,791,452);
side('出发前查什么？','清单列出中心坐标、常见路名和两种排名。事故最多的是 1 号，已报伤亡最多的是 3 号。','如何用于其他城市？','本次仅验证芝加哥案例。更换城市需重新选择投影和带宽，评估风险还需结合当地车流量。',849);
if(n!==d.talk.length)throw Error('Mismatch in slide and cue counts');
const candidatePath=path.join(dir,'candidate.pptx');
await (await PresentationFile.exportPptx(P)).save(candidatePath);
console.log('Exported',n,'slides');


const {execFileSync}=await import('node:child_process');
execFileSync(process.env.RUNTIME_PYTHON,['docs/chart_sources.py',candidatePath]);
const tableOwners=[3,6,7,10,12,15,18,20];
const dst=path.resolve(root,process.env.URBANSHIFT_OUTPUT || 'output',process.env.PPTX_NAME || '第32组_UrbanShift_课程汇报.pptx');
const result=await finalizePresentation({
   workspaceDir:root,candidatePath,finalPath:dst,pythonExecutable:process.env.RUNTIME_PYTHON,
   integrityValidatorPath:path.join(tools,'inspect_presentation_package_integrity.py'),
   layoutValidatorPath:path.join(tools,'inspect_presentation_layout_geometry.py'),
   layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry',...tableOwners.flatMap(n=>['--require-native-table-slide',String(n)])],
   requestedContentSlideCount:21,explicitTotalSlideCount:22,
   requiredNativeTableOwnerSlides:tableOwners,requiredNativeChartOwnerSlides:[5,16],
   materializeLiteralChartWorkbooks:false,
   fontPolicy,verifyArtifactToolImport:true,receiptPath:path.join(dir,path.basename(dst)+'.receipt.json')
});
console.log('Finalized',dst);



