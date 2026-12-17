// Build under tmp/pptx with the bundled @oai/artifact-tool runtime. All numbers refer to the submitted snapshot.
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {Presentation,PresentationFile} from '@oai/artifact-tool';
const root=process.cwd(), dir=path.join(root,'tmp/8min'), skill=process.env.SKILL_DIR, tools=path.join(skill,'container_tools');
const {makeSpeakerNotesParagraphs,finalizePresentation,applyPresentationChartFont}=await import(pathToFileURL(path.join(tools,'artifact_tool_utils.mjs')));
const {defineLayoutSlot,fillLayoutSlot,addSlideNumber}=await import(pathToFileURL(path.join(tools,'native_layout_slots.mjs')));
const d=JSON.parse(fs.readFileSync(path.join(root,'tmp/deck/values.json'),'utf8'));
d.talk=JSON.parse(fs.readFileSync('docs/8min/talk.json','utf8').replace(/^\uFEFF/,''));
const time=x=>[Math.floor(x/60),x%60].map(v=>String(v).padStart(2,'0')).join(':');
const asset=f=>path.join(root,'output','8min','assets',f);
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
 const c=d.talk[n-1];
 s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[time(c.start)+'–'+time(c.end)+'  （'+c.seconds+' 秒）  '+c.action,c.talk],sources});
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
 s.images.add({blob:fs.readFileSync(asset(f)),contentType:'image/jpeg',alt,fit:'contain',position:pos(x,y,w,h)});
}
slide('交通事故排查面临的五个难题','面对十多万条记录，排查队如何选定路段、排出先后、安排时间？',
 ['项目需求与系统功能。frontend/app.js 中的城市总览、时空演化模块。','scripts/inspection_list.py，output/排查候选清单.csv，output/tables/temporal.csv。'],
 '第32组 UrbanShift 系统功能。两项排名分别统计事故次数和已报伤亡人数。');
table([
 ['现实痛点','我们的解决方案'],
 ['一条路长达几公里，难以判断哪段事故多','按事故坐标聚类，在地图上找出事故密集路段'],
 ['同一路口的事故可能记在不同路名下','按位置汇总同一路口附近不同道路的事故'],
 ['十多万条记录，人工逐条比对耗时','自动汇总各区域的事故数，在地图上展示分布'],
 ['事故最多的地方，伤亡人数未必最多','分别按事故数和已报伤亡人数排名'],
 ['全年总数看不出事故集中在哪些时段','比较早晚高峰，按月份和天气筛选事故记录']
],[568,602],174,462,55,[0,1],17.5);

slide('我们用 Mean Shift 开发了交通事故热点分析系统','UrbanShift 按位置汇总事故，在地图上标出热点，按排查目标排序并显示高发时段',
[city,road,'output/playwright/overview.png，data/processed/training_samples.csv 中编号以 18bce3db 和 bd0fd95a 开头的两条样本。','两点在 EPSG:26916 平面上的距离为 10.09 米。output/tables/clusters.csv 的簇编号 0 对应平台 1 号区域。'],
'芝加哥市政府，2025 年事故记录。第32组使用 107,967 条有效样本，按投影坐标计算两点间距。');
image(asset('overview.png'),55,168,774,460,'UrbanShift 城市总览，实测事故分布和热点排名');
txt('两起事故，两个路名',857,176,368,52,19,navy,true,'Panel heading');
table([['日期','登记路名'],['1 月 6 日','ONTARIO ST'],['10 月 6 日','DEARBORN ST']],[131,237],244,177,857,[0,1],15);
txt('两处相距约 10 米',857,457,368,48,20,teal,true,'结果');
txt('我们按坐标聚类，把这两起事故都归入了 1 号区域。',857,520,368,107,17,ink,false,'样本解读',{verticalAlignment:'top'});

slide('我们移动圆心，逐步找到事故密集区的中心','起点可能在热点边缘。我们用圆内事故的平均位置，判断往哪个方向移动才能更接近热点中心',[ref,fit,'output/models/trajectories.json, real[0]',road],'采用 Epanechnikov 核。f 表示估计的事故密度，y 是当前圆心，x̄ 是圆内事故的平均位置。依据 Comaniciu 与 Meer（2002）。');
pic(2,31,176,754,431);
txt('这 293 起事故集中在哪一侧？',804,174,422,46,19,navy,true,'Panel heading');
txt('均值在起点东北方 178.2 米',804,230,422,54,18,teal,true,'核密度公式');
txt('我们对半径 500 米内的事故坐标取平均。图中橙色箭头指向新的圆心。',804,288,419,93,16.5);
txt('为什么沿箭头移动？',804,393,422,46,19,navy,true,'Panel heading');
txt('∇f(y) = A (x̄ − y)，A > 0',804,448,422,48,19,teal,true,'梯度公式');
txt('箭头指向事故密度上升最快的方向。每移动一次，我们就重新选点、求均值，直到圆心基本不动。',804,506,419,111,16.5);

const notebook='output/8min/UrbanShift_实测演示.ipynb';
slide('我们用 NumPy 复算了图中箭头的方向和距离','先选出半径 500 米内的事故点，再用它们的平均位置确定下一步的圆心',[notebook,'output/8min/assets/jupyter_step.png',fit,'output/metrics/interpretation.json'],'第32组在 Jupyter 中运行真实事故样本，复算最长轨迹的第一次更新。');
image(asset('jupyter_step.png'),35,174,858,432,'Jupyter 运行结果，邻域样本 293 起，首步位移 178.2 米');
side('哪些事故参与计算？','只取 500 米内的 293 起事故，避免远处的事故拉偏圆心。','第一步能停吗？','新圆心向东北移动了 178.2 米，远大于 0.5 米的停止阈值。程序继续搜索。',917);

slide('第一步只走了 178.2 米，热点中心离起点约 1.40 千米','移动后，新的事故点进入圆内。我们反复更新圆心，经过 53 次计算找到候选热点中心',['output/8min/assets/lab_log.json','output/models/trajectories.json, real[0]','docs/8min/record_lab.py',road],'第32组在 UrbanShift 迭代实验室逐步运行并录制，采用 500 米带宽。轨迹约 19 秒，随后停留在收敛位置。');
image('tmp/8min/lab/000.png',55,162,817,481,'UrbanShift 中真实的均值漂移轨迹，53 帧');
side('为什么反复求均值？','亮点是本轮选中的事故。每当这批点发生变化，平均位置也可能改变。','什么时候停？','橙线记录圆心的路径。第 53 次计算时，圆心位移为零，低于 0.5 米的停止阈值。',899);

slide('我们把计算提速约 52 倍，分组与标准库一致','排查人员调整搜索半径时，系统要重新分组。我们分别验证了计算速度和分组结果',[notebook,sk,'output/metrics/validation.csv, output/metrics/validation_full.json','output/metrics/performance.csv'],'左图为 Jupyter 全量复算结果。右侧性能实验使用 10 万条样本，同一配置重复 3 次，取中位数。');
image(asset('jupyter_compare.png'),34,175,837,432,'Jupyter 运行结果，两版均有 607 个簇，ARI 为 1，标签分歧为 0');
side('提速后分组变了吗？','我们用全年 107,967 条记录对照标准库。两版都得到 607 个簇，每起事故的归属都一致。','10 万条样本实测','基础版耗时 25.141 秒。采用 KD 树和四线程后，用时降至 0.483 秒，提速约 52 倍。',886);

slide('只查安大略街，会漏看同一区域的 1,701 起事故','我们识别出 607 个候选区域，其中 589 个涉及多个路名。按位置分组能把相邻道路一起纳入排查',[road,'output/tables/clusters.csv, output/tables/hotspots.csv','scripts/inspection_list.py, output/排查候选清单.csv'],own+' 以 500 米为带宽，在每个簇内对非空道路名称去重。');
pic(6);
side('1 号区域有 35 个路名','这里一共发生了 1,889 起事故。最常见的安大略街占 188 起，约为该区域的十分之一。','复查范围怎么定？','先在地图上定位中心，再核对周边事故点。500 米是搜索半径，最终按最近中心分组。');

slide('按事故数排，1 号居首。按已报伤亡人数排，3 号居首','3 号区域比 1 号少 215 起事故，已报伤亡却多 40 人。区域编号按事故数排名',['output/tables/hotspots.csv, output/排查候选清单.csv','Ryan (ruffin_ready), Chicago - traffic on Michigan Ave, 2010-05-03. https://www.flickr.com/photos/ryanready/4592422485/',cc],'芝加哥密歇根大道，2010 年。摄影 Ryan（ruffin_ready），CC BY 2.0。历史街景仅作道路环境示意。');
table([['区域','簇内最常见道路','事故数','已报伤亡'],...d.hot.slice(0,3).map(r=>[r.rank+' 号',r.street_name,format(r.count),r.injuries_total+' 人'])],[92,261,126,153],174,267,55,[0,1],14.5);
photo('street_michigan.jpg',711,196,514,208,'2010 年芝加哥密歇根大道的路口与车流');
panel(55,459,560,'查事故频发地点，先看 1 号','全年记录 1,889 起，居全市首位。可以从地图上的事故密集路段开始逐段核查。',111);
panel(670,459,550,'查伤亡集中地点，先看 3 号','已报伤亡 337 人，居全市首位。表中三个区域各有 1 起事故缺少伤亡信息。',111);


slide('我们比较了 8 档带宽，选用 500 米识别街区热点','搜索半径太小，反复发生的事故容易分散到多个簇。半径太大，相邻街区又容易合并',['output/metrics/bandwidth.csv, output/tables/bandwidth_centers.csv'],own+' 八次拟合都使用 107,967 个有效坐标。');
bar(d.bandwidth.map(r=>String(Number(r.bandwidth))),d.bandwidth.map(r=>Number(r.clusters)),'各带宽下的非空簇数（横轴单位为米）','非空簇数（个）',3);
side('100 米的局限','轮廓系数为 0.531，八档中最高。但有 1,241 个簇仅含一起事故，难以说明事故反复发生。','500 米的取舍','单点簇减少到 7 个，仍能区分邻近街区。扩大到 2,000 米时，许多街区合为一簇。',884);

slide('我们选择 Mean Shift，让事故分布决定热点数量','排查人员只需选定搜索半径，系统就能找出热点中心，并为每起有效事故分配区域',['output/metrics/comparison.csv','algorithms/evaluation.py','https://scikit-learn.org/stable/modules/clustering.html#clustering-performance-evaluation'],own+' 指标仅评价非噪声点。轮廓系数抽取 2,000 个点估算，CH 和 DB 指数使用全部非噪声点。');
table([['算法','簇数','噪声占比','轮廓系数','CH 指数','DB 指数','耗时（秒）'],...d.comparison.map(r=>[r.algorithm,r.clusters,format(100*r.noise_ratio,2)+'%',format(r.silhouette,3),format(r.calinski_harabasz),format(r.davies_bouldin,3),format(r.seconds,3)])],[211,108,160,154,178,154,205],175,247,55,[0],15.5);
panel(55,457,553,'K-means 的轮廓系数略高','本次对比中，我们预先给 K-means 指定了 607 个簇。换一座城市时，热点数量通常未知。',122);
panel(652,457,571,'DBSCAN 将 31,487 个点标为噪声','这些事故未归入任何簇，按簇统计时就会漏掉。我们选择让全部有效记录都参与区域排名。',122);

slide('排查人员可以从排名直接定位到街区','先从排名选出优先排查的街区，再用地图查看事故集中在哪些路段、哪个时段',[road,'docs/8min/record_tour.py, output/8min/assets/tour_log.json, backend/app.py, frontend/'],'第32组在本机实测，按讲解顺序播放 8 个操作画面。芝加哥市政府提供事故数据和道路底图。');
image('tmp/8min/tour/000.png',55,159,818,486,'UrbanShift 在本机运行的地图和热点统计');
side('确定去哪儿、几点去','点选 1 号和 3 号，核对路名、伤亡人数和事故时段。','比较不同排查范围','从 500 米调到 750 米，分组从 607 个减至 242 个，方便查看更大范围的事故分布。',904);

slide('我们把 107,967 条事故记录变成了排查清单','两项排名给出不同的首查地点。两地全年事故最集中的时段都是 17:00 至 18:00',
[city,road,'output/排查候选清单.csv，平台序号 1 和 3。按 crash_record_id 关联训练表与 clusters.csv，统计各区域 crash_hour 为 17 的起数。','排查演示页面中 1 号、3 号区域的全区地图截图。'],
'芝加哥市政府，2025 年事故记录及 2016 年道路底图。两地各有 1 起事故缺报伤亡人数，排名按已报人数计算。');
for(const [x,id,title,line] of [[55,1,'查事故频发地点，先看 1 号','全年 1,889 起，其中 161 起发生在这一小时。'],[659,3,'查伤亡集中地点，先看 3 号','全年已报伤亡 337 人，这一小时有 154 起事故。']]){
 txt(title,x,150,565,48,19,navy,true,'Panel heading');
 image(asset('map'+id+'.png'),x,209,565,366,'平台 '+id+' 号区域的事故分布');
 txt(line,x,588,565,59,16.5,ink,false,'高峰时段统计',{alignment:'center'});
}

if(n!==d.talk.length)throw Error('Mismatch in slide and cue counts');
const candidatePath=path.join(dir,'candidate.pptx');
await (await PresentationFile.exportPptx(P)).save(candidatePath);
console.log('Exported',n,'slides');


const {execFileSync}=await import('node:child_process');
execFileSync(process.env.RUNTIME_PYTHON,['docs/8min/finish.py',candidatePath]);
const tableOwners=[2,3,9,11];
const dst=path.resolve(root,process.env.URBANSHIFT_OUTPUT || 'output','8min','第32组_UrbanShift_8分钟汇报.pptx');
const result=await finalizePresentation({
   workspaceDir:root,candidatePath,finalPath:dst,pythonExecutable:process.env.RUNTIME_PYTHON,
   integrityValidatorPath:path.join(tools,'inspect_presentation_package_integrity.py'),
   layoutValidatorPath:path.join(tools,'inspect_presentation_layout_geometry.py'),
   ...(process.env.URBANSHIFT_SOURCE ? {sourcePresentationPath:process.env.URBANSHIFT_SOURCE} : {}),
   layoutArgs:[...(process.env.URBANSHIFT_SOURCE ? ['--cover-role','preserve'] : []),'--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry',...tableOwners.flatMap(n=>['--require-native-table-slide',String(n)])],
   requestedContentSlideCount:12,explicitTotalSlideCount:13,
   requiredNativeTableOwnerSlides:tableOwners,requiredNativeChartOwnerSlides:[10],requiredEmbeddedWorkbookChartOwnerSlides:[10],
   materializeLiteralChartWorkbooks:false,
   fontPolicy,verifyArtifactToolImport:true,receiptPath:path.join(dir,path.basename(dst)+'.receipt.json')
});
console.log('Finalized',dst);




