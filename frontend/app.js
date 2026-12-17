import {$,$$,icon,head,panel,btn,stat,range,select,idxs,count,total,bars,nfmt,fixed,pct,ordinal,esc,get,notice,pixels,csv} from './ui.js'
import {CityMap} from './geo.js'
import {parameterPage,comparisonPage,performancePage} from './experiments.js'

const pages=[
  ['overview','map','城市总览',overview],
  ['lab','lab','迭代实验室',laboratory],
  ['parameters','tune','参数实验',parameterPage],
  ['compare','comp','算法对比',comparisonPage],
  ['timeline','time','时空演化',timeline],
  ['bench','perf','性能与结果',performancePage]
]
const main=$('main')
const hh=idxs(24).map(ordinal)
const mm=idxs(12).map(m=>m+1+'月')
const weathers={CLEAR:'晴朗',RAIN:'降雨',SNOW:'降雪',CLOUDY:'多云',UNKNOWN:'未知',OTHER:'其他','FOG/SMOKE/HAZE':'雾 / 霾','BLOWING SNOW':'吹雪','FREEZING RAIN/DRIZZLE':'冻雨 / 毛毛雨','SLEET/HAIL':'雨夹雪 / 冰雹','CLOUDY/OVERCAST':'多云 / 阴天','SEVERE CROSS WIND GATE':'强侧风'}
const road=r=>esc((r.street_name||'UNKNOWN').toLowerCase().replace(/\b[a-z]/g,c=>c.toUpperCase()))
const peak=a=>a.indexOf(Math.max(...a))

function overview({geo,d,dispose}){
  const monthly=count(d.m,12,d.rows,1),hourly=count(d.h,24,d.rows)
  const top=d.centers.slice(0,6)
  const ms=d.bandwidths.find(r=>r.bandwidth==500)
  main.innerHTML=`<div class="overview">
    <div id="city"></div>
    <aside class="dock left">
      ${panel(`<div class="overline">${icon('mark')} CHICAGO <b> / </b> 芝加哥</div>
        <h1>交通事故热点分析</h1>
        <div class="date">${icon('cal')} 2025.01.01 — 2025.12.31</div>
        <div class="hero-number"><small>有效事故数 / 起</small>${nfmt(d.n)}</div>
        <div class="stats">${stat('Mean Shift 簇数',nfmt(d.centers.length))}${stat('报告伤亡人数',nfmt(total(d.inj,d.rows)),'人')}${stat('带宽',500,'m')}${stat('模型耗时',fixed(ms.seconds),'s')}</div>`,'intro')}
      ${panel(head('comp','月度事故分布','单位 · 起')+
        `<div id="monthly">${bars(monthly,mm,{ticks:2,sel:peak(monthly)})}</div>
        <div class="explain">最多的月份 <strong>${peak(monthly)+1} 月</strong><b>${nfmt(Math.max(...monthly))} 起</b></div>`,'chart-panel')}
      ${panel(head('time','小时事故分布','当地时间')+
        `<div id="hourly">${bars(hourly,hh,{ticks:4,sel:peak(hourly)})}</div>
        <div class="explain">最多的时段 <strong>${ordinal(peak(hourly))} 时</strong><b>${nfmt(Math.max(...hourly))} 起</b></div>`,'chart-panel')}
    </aside>
    <aside class="dock right">
      ${panel(head('ranking','热点排名','按簇内事故数')+`
        <div class="rank-list">${top.map((r,i)=>`<button data-id="${i}" title="定位至簇 ${r.cluster_id}"><b>${ordinal(r.rank)}</b><span>${road(r)}<i style="width:${r.count/top[0].count*100}%"></i></span><strong>${nfmt(r.count)}</strong></button>`).join('')}</div>
        <div class="rank-actions">
          <a class="soft-link" href="/api/file/hotspots.csv" download title="导出全部 ${nfmt(d.centers.length)} 个热点">${icon('out')} 导出热点</a>
          <a class="soft-link" id="inspect" target="_blank" rel="noopener">排查地图 ↗</a>
        </div>`,'ranking')}
      ${panel('','selected-hot')}
    </aside>
  </div>`
  const layout=$('.overview')
  const map=new CityMap($('#city'),geo,d,{select:showHot,pad:()=>layout.classList.contains('wide')||innerWidth<960?0:$('.left').offsetWidth+25,expand:()=>layout.classList.toggle('wide')})
  dispose(()=>map.dispose())
  function showHot(row){
    const inspect=$('#inspect')
    inspect.href='/inspection?region='+row.rank
    inspect.title='在新标签页查看 '+row.rank+' 号区域的事故点和排查排名'
    const rows=d.rows.filter(i=>d.cluster_id[i]===row.cluster_id)
    const hrs=count(d.h,24,rows)
    const streets=count(d.street,d.streetNames.length,rows)
    const names=idxs(streets.length).filter(i=>streets[i]).sort((a,b)=>streets[b]-streets[a]).slice(0,3)
    for(const b of $$('.rank-list button'))b.classList.toggle('on',+b.dataset.id===row.rank-1)
    $('.selected-hot').innerHTML=head('target','热点详情',`簇 ID · ${row.cluster_id}`)+`
      <button class="hot-name" title="定位至此热点"><b>#${ordinal(row.rank)}</b> ${road(row)} ${icon('right')}</button>
      <div class="coords">${fixed(row.latitude,5)}° N · ${fixed(Math.abs(row.longitude),5)}° W</div>
      <div class="stats">${stat('事故数',nfmt(row.count),'起')}${stat('报告伤亡人数',nfmt(row.injuries_total),'人')}</div>
      <div class="roads"><small>簇内常见道路</small>${names.map(i=>esc(d.streetNames[i])+' ('+streets[i]+')').join(' · ')}</div>
      ${bars(hrs,hh,{ticks:6,accent:'gold',sel:peak(hrs)})}`
    $('.hot-name').onclick=()=>map.focus(row,6)
    for(const b of $$('.selected-hot .bars button'))b.onclick=()=>notice(b.title+' · 簇 '+row.cluster_id)
  }
  for(const b of $$('.rank-list button'))b.onclick=()=>{
    const row=top[b.dataset.id]
    showHot(row);map.focus(row,5)
  }
  for(const [id,attr] of [['monthly','month'],['hourly','hour']]){
    for(const b of $$('#'+id+' button'))b.onclick=()=>location.hash='timeline?'+attr+'='+(+b.dataset.index+(attr==='month'?1:0))
  }
  showHot(top[0]);map.selected=top[0];map.draw()
}

function timeline({d,geo,dispose,query}){
  const opts=(arr,base=0)=>[['','全部'],...arr.map((s,i)=>[i+base,s])]
  const weather=d.weatherNames.map(v=>weathers[v]||v)
  main.innerHTML=`<div class="workspace temporal">
    <div class="time-map">
      <div id="evolution"></div>
      ${panel(`<div class="play-line">${btn('auto','play','播放','primary')}${btn('rewind','reset','','','回到全年')}${select('interval','', [['month','逐月'],['hour','逐小时']])}<b id="period"></b></div><div id="steps"></div>`,'player')}
    </div>
    ${panel(head('time','时空演化','芝加哥时间')+`
      <div class="fields">${select('year','年份',[['','全部'],[2025,'2025']],2025)}${select('month','月份',opts(mm,1),query.get('month')||'')}${select('hour','小时',opts(hh),query.get('hour')||'')}${select('weekend','日期类型',[['','全周'],[0,'周一至周五'],[1,'周末']])}</div>
      ${select('weather','天气',opts(weather))}
      <div id="numbers" class="stats"></div><div id="timeplots"></div>
      ${btn('clear','reset','清空筛选')}${btn('filtered','out','导出筛选结果','primary')}
      <p>热力图按当前切片归一化，三维柱为 500 m 网格计数。聚类颜色沿用全年 500 m 模型，筛选不会重新拟合。</p>`,'side time-side')}
  </div>`
  const map=new CityMap($('#evolution'),geo,d,{levels:['heat','scatter','clusters','pillars']})
  let timer,rows
  const filters=['year','month','hour','weekend','weather']
  function resetTimer(){clearInterval(timer);timer=null;$('#auto').innerHTML=icon('play')+'播放'}
  dispose(()=>{clearInterval(timer);map.dispose()})
  
  function set(key,value){
    resetTimer()
    $('#'+key).value=value;render()
  }
  function render(){
    const [yr,m,h,w,t]=filters.map(k=>$('#'+k).value)
    rows=d.rows.filter(i=>(!yr||d.year==yr)&&(!m||m==d.m[i])&&(!h||h==d.h[i])&&(!w||w==d.w[i])&&(!t||t==d.weather[i]))
    const counts=count(d.cluster_id,d.centers.length,rows)
    const hot=rows.length?d.centers.find(r=>r.cluster_id===peak(counts)):null
    $('#numbers').innerHTML=stat('事故数',nfmt(rows.length),'起')+stat('报告伤亡人数',nfmt(total(d.inj,rows)),'人')+
      `<div class="peak">${hot?'事故最多的全年簇 · '+road(hot)+' ('+nfmt(counts[hot.cluster_id])+' 起)':'无匹配事故，请调整筛选条件。'}</div>`
    const wx=count(d.weather,weather.length,rows),inj=Array(5).fill(0)
    for(const i of rows)inj[d.inj[i]<0?4:Math.min(3,d.inj[i])]++
    $('#timeplots').innerHTML=`<h3>小时分布</h3>${bars(count(d.h,24,rows),hh,{ticks:4,sel:h===''?-1:+h})}
      <h3>天气分布 <small>前四类 · 起</small></h3>
      ${idxs(wx.length).sort((a,b)=>wx[b]-wx[a]).slice(0,4).map(i=>`<button data-weather="${i}" class="weather-line"><span>${esc(weather[i])}</span><i><b style="width:${wx[i]/Math.max(1,...wx)*100}%"></b></i>${nfmt(wx[i])}</button>`).join('')}
      <h3>单起事故伤亡人数 <small>单位 · 起</small></h3>
      <div id="inj-chart">${bars(inj,['0 人','1 人','2 人','≥3 人','缺报'],{ticks:1,accent:'gold'})}</div>`
    for(const b of $$('#timeplots .bars button'))b.onclick=()=>b.closest('#inj-chart')?notice(b.title):set('hour',h==b.dataset.index?'':b.dataset.index)
    for(const b of $$('[data-weather]'))b.onclick=()=>set('weather',b.dataset.weather==t?'':b.dataset.weather)
    const field=$('#interval').value,months=field==='month',sel=$('#'+field).value
    $('#period').textContent=(m?m+' 月':'全年')+(h?' · '+ordinal(h)+' 时':'')
    $('#steps').innerHTML=(months?mm:hh).map((s,i)=>`<button data-step="${i+(months?1:0)}" class="${String(i+(months?1:0))===sel?'on':''}">${s}</button>`).join('')
    for(const b of $$('[data-step]'))b.onclick=()=>set(field,sel==b.dataset.step?'':b.dataset.step)
    map.update({rows,labels:rows.map(i=>d.cluster_id[i])})
  }
  $('#auto').onclick=()=>{
    if(timer){resetTimer();return}
    const field=$('#interval').value,el=$('#'+field),end=field==='month'?12:23
    function next(){el.value=el.value===''||+el.value===end?(field==='month'?1:0):+el.value+1;render()}
    next();timer=setInterval(next,1250)
    $('#auto').innerHTML=icon('pause')+'暂停'
  }
  for(const el of $$('.temporal select'))el.onchange=()=>{resetTimer();render()}
  $('#clear').onclick=()=>{for(const k of filters)$('#'+k).value='';resetTimer();render()}
  $('#rewind').onclick=()=>{$('#month').value='';set('hour','')}
  $('#filtered').onclick=()=>csv([['training_row_1based','x_m','y_m','month','hour','is_weekend','weather','injuries_total','cluster_id'],
    ...rows.map(i=>[i+1,d.x[i],d.y[i],d.m[i],d.h[i],d.w[i],d.weatherNames[d.weather[i]],d.inj[i]<0?'':d.inj[i],d.cluster_id[i]])],'UrbanShift-filter')
  render()
}

async function laboratory({d,dispose,active}){
  const lab=await get('lab')
  if(!active())return
  main.innerHTML=`<div class="workspace laboratory">
    <div class="lab-stage">
      <div class="lab-caption"><b>Mean Shift</b><span id="origin"></span></div>
      <canvas id="iteration" aria-label="点击任意位置设置初始搜索中心"></canvas>
      <div class="lab-legend"><span>样本</span><span>邻域样本</span><span>搜索中心</span><span>邻域均值</span></div>
      <div class="lab-controls">${btn('play','play','播放','primary')}${btn('step','next','单步')}${btn('reset','reset','重置')}${select('speed','',[[1800,'0.5×'],[900,'1×'],[450,'2×'],[225,'4×']],900)}</div>
    </div>
    ${panel(head('lab','迭代实验室')+`
      ${select('source','样本来源',[['real','芝加哥 · 真实事故'],['gaussian','人工验证 · 三簇高斯样本']])}
      <div id="seeds"></div>
      ${range('h','带宽 h',500,100,1500,25)}
      <div class="equation">x<sub>t+1</sub> = <span>∑</span> x<sub>i</sub> / | N<sub>h</sub> |</div>
      <div id="steps-info"></div><div id="trace"></div>
      <p>点击画布可指定起点。圆内样本等权，箭头从当前中心指向邻域均值。位移不大于 0.001 h 时收敛。</p>`,'side')}
  </div>`
  const canvas=$('#iteration')
  let src,pts,h,trace,states=[],index=0,timer,origin,transform,tween=0,frame
  function pause(){
    clearTimeout(timer);timer=null;cancelAnimationFrame(frame);tween=0
    $('#play').innerHTML=icon('play')+'播放'
  }
  function record(){
    const [x,y]=trace.at(-1)
    let n=0,sumX=0,sumY=0
    for(let i=0;i<pts.x.length;i++){
      if((pts.x[i]-x)**2+(pts.y[i]-y)**2<=h*h){n++;sumX+=pts.x[i];sumY+=pts.y[i]}
    }
    const next=n?[sumX/n,sumY/n]:[x,y]
    const diff=Math.hypot(next[0]-x,next[1]-y)
    states.push({n,next,diff,stop:!n?'空邻域':index>=300?'达到迭代上限':diff<=h*.001?'已收敛':''})
  }
  function render(){
    const {n,diff,stop}=states[index]
    $('#steps-info').innerHTML=`<div class="explain">搜索状态 <b>${stop||(!index?'待启动':'迭代中')}</b></div>
      <div class="stats">${stat('已移动',index,'步')}${stat('邻域样本',nfmt(n),'个')}${stat('当前位移',n?fixed(diff,2):'—','m')}${stat('收敛阈值',fixed(h*.001),'m')}</div>`
    $('#trace').innerHTML='<small>漂移距离 / m</small>'+bars(states.slice(-14).map(s=>s.diff),states.slice(-14).map((s,i)=>'t'+(Math.max(0,index-13)+i)),{ticks:3,title:'m'})
    for(const b of $$('#trace button'))b.onclick=()=>notice(b.title)
    $('#play').disabled=$('#step').disabled=!!stop
    if(stop)pause()
    paint()
  }
  function next(){
    if(states[index].stop)return
    trace.push(states[index].next);index++;record();render()
  }
  function animate(){
    const t=performance.now(),duration=+$('#speed').value
    const tick=now=>{
      tween=Math.min(1,(now-t)/duration)
      if(tween<1){paint();frame=requestAnimationFrame(tick)}
      else{
        tween=0;next()
        if(!states[index].stop)timer=setTimeout(animate,70)
      }
    }
    frame=requestAnimationFrame(tick)
  }
  function paint(){
    const {ctx,w,h:ht}=pixels(canvas)
    if(!w||!ht)return
    const [x,y]=trace[index],{next:[a,b],n}=states[index]
    const u=x+(a-x)*tween,v=y+(b-y)*tween
    const [cx,cy]=src==='real'?origin:[0,200]
    const extent=Math.max(h*2.9,src==='real'?1800:3400,2*(Math.max(Math.abs(u-cx),Math.abs(v-cy))+h)*1.12)
    const s=Math.min(w*.96,ht-144)/extent
    const project=([p,q])=>[w/2+(p-cx)*s,ht/2-14+(cy-q)*s]
    transform=(mx,my)=>[cx+(mx-w/2)/s,cy-(my-ht/2+14)/s]
    const cell=s*(s<.12?500:200)
    if(cell<1)return
    ctx.strokeStyle='#26435e70';ctx.lineWidth=1;ctx.beginPath()
    for(let z=w/2%cell;z<w;z+=cell){ctx.moveTo(z,0);ctx.lineTo(z,ht)}
    for(let z=ht/2%cell;z<ht;z+=cell){ctx.moveTo(0,z);ctx.lineTo(w,z)}
    ctx.stroke()
    const [ox,oy]=project([u,v]),[nx,ny]=project([a,b])
    const point=(x,y,r,fill,edge)=>{ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fillStyle=fill;ctx.fill();if(edge){ctx.strokeStyle=edge;ctx.stroke()}}
    ctx.lineWidth=2;ctx.setLineDash([7,5]);point(ox,oy,h*s,'#18cfc114','#56f4e5');ctx.setLineDash([])
    for(let i=0;i<pts.x.length;i++){
      const p=pts.x[i],q=pts.y[i]
      const px=w/2+(p-cx)*s,py=ht/2-14+(cy-q)*s
      if(px<0||px>w||py<0||py>ht)continue
      const inside=(p-u)**2+(q-v)**2<=h*h
      point(px,py,inside?3.1:2.4,inside?'#57ffe7ba':'#699acd85')
    }
    ctx.lineWidth=2.7;ctx.strokeStyle='#ffb854';ctx.beginPath()
    for(const [i,pos] of trace.entries()){
      const [p,q]=project(pos);i?ctx.lineTo(p,q):ctx.moveTo(p,q)
    }
    ctx.lineTo(ox,oy);ctx.stroke()
    for(const pos of trace)point(...project(pos),3.6,'#ffbc5e')
    if(n&&Math.hypot(nx-ox,ny-oy)>1){
      ctx.save();ctx.translate(ox,oy);ctx.rotate(Math.atan2(ny-oy,nx-ox))
      const L=Math.hypot(nx-ox,ny-oy)
      ctx.strokeStyle='#ffffed';ctx.beginPath();ctx.moveTo(0,0);ctx.lineTo(L,0);ctx.lineTo(L-9,-5);ctx.moveTo(L,0);ctx.lineTo(L-9,5);ctx.stroke();ctx.restore()
      point(nx,ny,5,'#fd7492','#fff')
    }
    point(ox,oy,7,'#ffb749','#fff')
    ctx.fillStyle='#b7fffa';ctx.font='bold 14px Segoe UI'
    ctx.fillText('h = '+h+' m',ox+10,oy-h*s-10)
    ctx.fillText('t = '+index,ox+15,oy+23)
  }
  function start(seed){
    if(seed)origin=seed
    pause();h=+$('#h').value;trace=[origin];states=[];index=0
    $('.range output').textContent=h+' m';record();render()
  }
  function change(){
    src=$('#source').value
    pts=src==='real'?d:lab.gaussian
    $('#origin').textContent=src==='real'?'真实事故 · 局部窗口':'人工验证 · 三簇高斯样本'
    $('#seeds').innerHTML=select('seed','搜索起点',lab.starts[src].slice(0,20).map(([x,y],i)=>[i,'起点 '+(i+1)+'  ·  '+Math.round(x)+', '+Math.round(y)]))
    $('#seed').onchange=()=>start(lab.starts[src][+$('#seed').value])
    $('#seed').onchange()
  }
  $('#source').onchange=change
  canvas.onclick=e=>{
    const custom=transform(e.offsetX,e.offsetY)
    const el=$('#seed')
    el.querySelector('option[value="custom"]')?.remove()
    el.append(new Option('画布起点 · '+custom.map(Math.round).join(', '),'custom'))
    el.value='custom'
    el.onchange=()=>start(el.value==='custom'?custom:lab.starts[src][+el.value])
    start(custom)
  }
  $('#play').onclick=()=>{
    if(timer){pause();paint();return}
    timer=setTimeout(animate,1)
    $('#play').innerHTML=icon('pause')+'暂停'
  }
  $('#step').onclick=()=>{pause();next()}
  $('#reset').onclick=$('#h').oninput=()=>start()
  change()
  const observer=new ResizeObserver(paint);observer.observe(canvas)
  dispose(()=>{observer.disconnect();clearTimeout(timer);cancelAnimationFrame(frame)})
}

async function boot(){
  $('#navigation').innerHTML=pages.map(([id,i,t])=>`<a href="#${id}">${icon(i)}${t}</a>`).join('')
  const [geo,d,disclaimer]=await Promise.all([get('map'),get('data'),get('disclaimer')])
  const about=document.createElement('dialog')
  about.id='about'
  about.innerHTML=head('map','数据来源与说明')+`
    <p>事故来自芝加哥市开放数据平台 Traffic Crashes – Crashes。路网为 2016 年 8 月道路中心线，仅供空间参考。地图使用 EPSG:26916 米制坐标。</p>
    <p>热力图为 100 m 栅格的高斯平滑，σ = 300 m。三维图柱高代表 500 m 网格事故数。热点按聚类事故总数排名，道路名称为簇内常见道路，不能据此推断单位交通量的事故风险。</p>
    <p>伤亡人数包含死亡。全市共 ${nfmt(d.inj.filter(x=>x<0).length)} 条记录缺少伤亡总数，统计为已报值。</p>
    <p lang="en">${esc(disclaimer.notice)}</p>
    <button class="primary">关闭</button>`
  document.body.append(about)
  $('button',about).onclick=()=>about.close()
  d.rows=idxs(d.n)
  let clean=[],generation=0
  async function route(){
    clean.splice(0).forEach(fn=>fn())
    const id=++generation
    const [page,args]=location.hash.slice(1).split('?')
    const [key,,,fn]=pages.find(a=>a[0]===page)||pages[0]
    for(const a of $$('nav a'))a.classList.toggle('active',a.hash==='#'+key)
    main.innerHTML='<div class="loading">载入分析结果…</div>'
    main.scrollTop=0
    try{await fn({d,geo,query:new URLSearchParams(args),dispose:f=>clean.push(f),active:()=>id===generation})}
    catch(err){if(id===generation)report(err)}
  }
  window.onhashchange=route;await route()
}
function report(err){
  console.error(err)
  main.innerHTML='<div class="loading">加载失败 · '+esc(err.message)+' <button onclick="location.reload()">重试</button></div>'
}
boot().catch(report)
