// Build under tmp/pptx with the bundled @oai/artifact-tool runtime. All numbers refer to the submitted snapshot.
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {Presentation,PresentationFile} from '@oai/artifact-tool';
const root=process.env.PR, dir=path.join(root,'tmp/8min'), skill=process.env.SKILL_DIR, tools=path.join(skill,'container_tools');
const {makeSpeakerNotesParagraphs,finalizePresentation,applyPresentationChartFont}=await import(pathToFileURL(path.join(tools,'artifact_tool_utils.mjs')));
const {defineLayoutSlot,fillLayoutSlot,addSlideNumber}=await import(pathToFileURL(path.join(tools,'native_layout_slots.mjs')));
const d={src:{source:'City of Chicago'}};
d.talk=JSON.parse(fs.readFileSync('talk.json','utf8'));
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
 const c=t.getCell(i,j);c.fill=!i?navy:(n===9&&i===1)?'#BDECE5':i%2?'#EAF2F7':'#F6F9FB';
 c.margins={left:13,right:13,top:4,bottom:4};c.anchor='center';
 c.text.style=style(pt,!i?'#FFFFFF':ink,!i,{alignment:leftcols.includes(j)?'left':'right'});
 }
 }
 return t;
}
n=1;s=P.slides.add();s.background.fill='#071A30';
image('image.png',704,0,576,720,'城市局部道路与事故点密度');
txt('UrbanShift',59,71,578,65,28,'#60E6DE',true,'项目英文名');
txt('基于 Mean Shift 聚类算法的\n城市交通事故热点识别\n与可视化分析系统',57,166,641,285,35,'#FFFFFF',true,'Title');
txt('用事故记录确定优先排查的路段和时段',60,473,618,52,19,'#B2D5E3',false,'Subtitle');
txt('第32组     机器学习课程设计',60,598,590,50,17,'#FFFFFF',true,'小组信息');notes(['第32组绘制，局部路网与实测事故点。来源见 data/map/sources.json 和 data/metadata/data_source.json。']);function redraw(title,sub,sources){
n++;s=P.slides.add();s.background.fill='#FFFFFF';const f={2:'按位置聚类定位事故密集路段-2',3:'事故空间聚类与坐标投影-1',9:'城市交通事故聚类方法对比-2',10:'52倍拟合加速与聚类验证-1'}[n];image('./'+f+'.png',0,0,1280,720,title);notes([...sources,'用户提供的重绘页。插图仅作示意。'])}

const raw='data/processed/training_samples.csv',stats='output/metrics/',hot='output/tables/hotspots.csv',model='output/models/trajectories.json，real[0]',labels='output/tables/clusters.csv';
function big(t,y=551){txt(t,55,y,1168,78,22,teal,true,'重点')}
function map(f,alt){image(f+'.png',55,167,687,470,alt)}
function movie(i){s.images.add({blob:fs.readFileSync('urban-'+i+'.gif'),contentType:'image/gif',alt:'UrbanShift 实测回放',position:pos(50,165,809,i==6?476:480),fit:'contain'})}
redraw('按位置汇总事故，让排查范围缩小到具体路段','同一路口附近的两起事故相距 8.96 米，按路名统计却会分到两行',[raw+'，记录 08ebef88、e54730e0',road],geo);
redraw('107,967 起事故参与聚类，算法只用位置','芝加哥市政府公布了 2025 年的 109,120 条事故记录。我们剔除了 1,153 条坐标无效的记录',[raw,'data/metadata/preprocessing_report.json',fit],src);
slide('均值漂移（Mean Shift）让圆心移向事故密集处','每个有事故的网格只选一个起点，减少重复搜索。每轮将圆心移到 500 米内事故的平均位置',[fit,ref,raw,model,road],geo);
map('step','蓝点为圆内事故，O 为起点，M 为均值');
panel(787,168,436,'圈内事故的平均位置 M','圈内有 293 起事故。分别对横坐标和纵坐标求平均，每起事故的权重相同。');
txt('漂移向量 = M − O',787,369,435,60,23,teal,true);
txt('相对旧圆心 O，均值 M 在东侧 47.3 米、北侧 171.8 米。\n\n第一步向东北移动 178.2 米。',787,448,432,179,17,ink,false,'位移',{verticalAlignment:'top'});
slide('圆心一动，下一轮参与计算的事故就变了','只求一次均值会漏掉新进入圈内的事故。反复更新，圆心才能靠近局部密集的位置',[model,fit,'原版第 6 页，UrbanShift 迭代实验室实录。'],'第32组在芝加哥事故样本上记录的最长轨迹。主模型最多允许更新 300 次。');
movie(6);
side('从 293 起到 405 起','第二轮有 405 起事故落在圈内。重新求均值后，圆心又移动了 151.4 米。','停止条件','单次移动不超过 0.5 米时停止。这条轨迹在第 53 轮位移为零，得到一个候选中心。',895);
slide('相距 229 米的两个候选中心只保留一个','为避免同一片密集区在清单中重复出现，程序优先保留末轮圈内事故更多的候选中心',[fit,model,hot,raw,road],geo);
map('merge','A 和 B 末轮窗口中的事故数，两圆半径均为 500 米');
panel(781,175,442,'保留 B，去掉 A','刚才的终点 A 附近有 1,061 起事故。B 附近有 1,100 起，且两点相距不到 500 米，因此保留 B。');
txt('2,283 个起点',781,397,440,65,26,navy,true);
txt('每个非空网格提供一个起点。全市的候选中心去重后，最终留下',781,467,436,89,17);
txt('607 个中心',781,559,434,64,28,teal,true);
slide('按最近中心分配后，3 号区域共计 1,674 起事故','500 米只限定搜索范围。按最近中心分区，圈外事故也有归属，每起事故只统计一次',[raw,labels,hot,'以平台 3 号区域（cluster_id = 1）复算。圈内且归本区 1,026 起。',road],geo);
map('assign','B 中心的 500 米搜索圈和最终分配，橙色为圈内归他区，青绿色为圈外归本区');
txt('3 号区域的事故数',776,185,442,53,21,navy,true,'Panel heading');
txt('1,100 − 74 + 648 = 1,674',776,248,451,65,24,navy,true);
txt('减去圈内的 74 起',776,342,435,47,19,'#BC4313',true);
txt('这些橙色点离其他中心更近。',776,398,445,52,17);
txt('加上圈外的 648 起',776,479,440,47,19,teal,true);
txt('这些青绿色点离 B 最近。按事故数排名，B 所在区域排全市第三。',776,534,450,92,17);
slide('500 米带宽兼顾街区划分和重复事故识别','同一批事故分别用八档带宽聚类。下面对比同一片街区，颜色区分各图中的不同区域',[stats+'bandwidth.csv','output/tables/bandwidth_labels.csv',road],geo);
for(const [i,h,k,z] of [[0,100,'10,150','1,241'],[1,500,'607','7'],[2,2000,'31','1']]){
let x=55+i*397;txt(h.toLocaleString('en-US')+' 米',x,166,375,50,22,i===1?teal:navy,true);
image('bw'+h+'.png',x,231,373,214,'不同带宽下的中心城区分区');
txt('全市 '+k+' 个区域',x,460,375,49,18,navy,true);txt('其中 '+z+' 个区域仅有一起事故',x,512,375,43,15.5);
}
big('我们选 500 米做街区排查，既减少单点区域，也保留相邻街区的差异',569);
redraw('Mean Shift 无需预设区域数，全部有效事故均可归区','以 500 米为搜索半径，系统找到 607 个中心。按最近中心分配后，有效事故分区覆盖率为 100%',[stats+'comparison.csv',fit,'原表备查，依次为轮廓系数、CH、DB、单次耗时（秒）。Mean Shift 0.404、153,658、0.723、0.506。K-means 0.426、209,335、0.726、2.144。DBSCAN 0.313、30,476、0.534、0.141。三项内部指标均排除噪声点。algorithms/evaluation.py。轮廓系数在非噪声点中抽取 2,000 个查询点估算。'],'第32组用同一批 107,967 起事故比较。DBSCAN 邻域半径为 100 米，最小样本数为 15。');
redraw('自编程序与标准库分组一致，优化后提速约 52 倍','排查人员调整搜索半径后，系统需要重新分组。10 万条记录的拟合时间从 25.141 秒降至 0.483 秒',[stats+'validation_full.json',stats+'performance.csv',fit,sk],'第32组本机测试。各配置独立运行三次，表中为拟合耗时中位数。');
slide('回到地图，两起事故都在 3 号区域','这个区域涉及 53 个路名，其中包括开场的 MICHIGAN AVE 和 RANDOLPH ST',[raw,labels,'原版第 12 页，UrbanShift 系统实录。',road],geo);
movie(12);
side('从清单直达街区','点击排名即可定位。半径调到 750 米后，区域由 607 个减至 242 个，便于连片查看。','事故集中在傍晚','全年按小时汇总，17 时至 18 时发生了 154 起事故，是该区事故最多的一小时。',896);
slide('1 号区域事故最多，3 号区域已报伤亡人数最多','3 号比 1 号少 215 起事故，已报伤亡却多 40 人。两区事故最多的时段都是 17 时至 18 时',[hot,'output/排查候选清单.csv',road],'芝加哥市政府 2025 年事故记录。两区各有 1 起缺报伤亡人数。缺少车流量，无法据此判断每车次事故风险。');
for(const [i,f,t,v] of [[0,'image9.png','查事故频次，先看 1 号','1,889 起事故，已报伤亡 297 人'],[1,'image10.png','查已报伤亡，先看 3 号','1,674 起事故，已报伤亡 337 人']]){
let x=56+i*600;txt(t,x,165,559,51,21,navy,true,'Panel heading');image(f,x,226,552,358,t);txt(v,x,590,561,52,18,teal,true)}
await (await PresentationFile.exportPptx(P)).save('draft.pptx');

