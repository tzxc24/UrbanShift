import {$,$$,head,panel,icon,field,range,select,btn,stat,nfmt,esc,fixed,pct,bars,get,notice,csv} from './ui.js'
import {CityMap} from './geo.js'

const historyKey='UrbanShift.runs.1'
function historyRows(){
  try{return JSON.parse(localStorage.getItem(historyKey)||'[]')}catch{return []}
}
function saveRun({parameters,results}){
  const date=new Date().toLocaleString('zh-CN',{hour12:false})
  const items=results.map(({algorithm,metrics})=>({date,...parameters,algorithm,...metrics}))
  try{localStorage.setItem(historyKey,JSON.stringify([...items,...historyRows()].slice(0,90)))}
  catch{notice('当前浏览器未允许保存实验记录。')}
}
function resultsCSV(d,r){
  const {indices,results}=r
  const head=['training_row_1based','x_m','y_m',...results.map(m=>m.algorithm)]
  csv([head,...indices.map((i,j)=>[i+1,d.x[i],d.y[i],...results.map(m=>m.labels[j])])],'UrbanShift-labels')
}
function table(headers,rows){
  return '<div class="scroll"><table><thead><tr>'+headers.map(c=>'<th>'+c+'</th>').join('')+'</tr></thead><tbody>'+
    rows.map(row=>'<tr>'+row.map(c=>'<td>'+c+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>'
}
const scoreNote='轮廓系数最多抽取 2,000 个查询点，与全部有效样本计算距离。内部指标排除 DBSCAN 噪声，灰色表示噪声点。'
const getNum=k=>Number($('#'+k).value)
function valid(form){return [...form.querySelectorAll('input')].every(el=>el.reportValidity())}

export function parameterPage({d,geo,dispose,active}){
  const initial=d.metrics[0]
  $('main').innerHTML=`<div class="workspace parameters">
    <div class="param-results">
      <div class="result-map"></div>
      ${panel('<div id="run-title"></div><div id="metrics"></div>','summary')}
    </div>
    ${panel(head('tune','参数实验','Mean Shift V2')+`
      <div id="params">
        ${field('n','样本数量',d.n,100,d.n)}
        ${range('bw','带宽 h',500,100,2000,25)}
        <div class="fields">${field('iterations','最大迭代次数',300,1,500)}${field('tol','收敛阈值 / m',.5,.01,100,.01)}
        ${select('grid','种子初始化',[[1,'网格'],[0,'逐点']],1)}${select('workers','并行线程',[1,2,4,8,16].map(v=>[v,v+' 线程']),4)}</div>
        <button class="primary" id="run">${icon('play')} 重新计算</button>
        ${btn('labels','out','标签 CSV')}${btn('export-centers','out','中心 CSV')}
      </div>
      <p>带宽滑动结束后自动重算，其他参数按“重新计算”生效。逐点初始化限 1 万条。抽样使用固定种子 32。</p>
      <h3>全年带宽敏感性 <small>簇数</small></h3>
      <div id="bandwidth-plot">${bars(d.bandwidths.map(v=>v.clusters),d.bandwidths.map(v=>v.bandwidth),{ticks:1,title:'簇',sel:3})}</div>
      <p>上图是八组已保存的全量实验。点击柱形可切换带宽并按当前参数重算。</p>`,'side')}
  </div>`
  const map=new CityMap($('.result-map'),geo,d,{layer:'clusters',levels:['clusters','scatter','heat','pillars']})
  let run={indices:d.rows,parameters:{bandwidth:500},results:[{algorithm:'Mean Shift',metrics:initial,labels:d.cluster_id,
    centers:[...d.centers].sort((a,b)=>a.cluster_id-b.cluster_id).map(v=>[v.x_m,v.y_m])}]}
  let busy=false,queued=false,timer
  dispose(()=>{map.dispose();clearTimeout(timer)})
  function show(tag){
    const {labels,metrics:r}=run.results[0],p=run.parameters
    $('#run-title').textContent=tag+' · '+nfmt(r.n)+' 条 · h = '+p.bandwidth+' m'+(r.capped?' · '+r.capped+' 个种子达到迭代上限':'')
    $('#metrics').innerHTML=stat('簇数',nfmt(r.clusters))+stat('拟合耗时',fixed(r.seconds),'s')+stat('轮廓系数',fixed(r.silhouette))+stat('CH 指数',fixed(r.calinski_harabasz,1))+stat('DB 指数',fixed(r.davies_bouldin))
    map.update({rows:run.indices,labels,layer:'clusters'})
  }
  show('已保存的全年模型')
  async function execute(){
    clearTimeout(timer)
    if(!valid($('#params')))return
    if(busy){queued=true;return}
    const params={n:getNum('n'),bandwidth:getNum('bw'),max_iter:getNum('iterations'),tol:getNum('tol'),grid:!!getNum('grid'),workers:getNum('workers')}
    busy=true;$('#run').disabled=true;$('#run').textContent='Python 正在拟合…'
    try{
      const res=await get('run',params);saveRun(res)
      if(active()){run=res;show('本机重算')}
    } catch(e){if(active())notice(e.message)}
    finally{
      busy=false
      if(active()){
        $('#run').disabled=false;$('#run').innerHTML=icon('play')+'重新计算'
        if(queued){queued=false;execute()}
      }
    }
  }
  $('#run').onclick=execute
  $('#bw').oninput=()=>{
    $('.range output').textContent=getNum('bw')+' m'
    clearTimeout(timer);timer=setTimeout(execute,450)
  }
  for(const b of $$('#bandwidth-plot button'))b.onclick=()=>{
    $('#bw').value=d.bandwidths[b.dataset.index].bandwidth
    $('#bw').oninput()
  }
  $('#labels').onclick=()=>resultsCSV(d,run)
  $('#export-centers').onclick=()=>csv([['cluster_id','x_m','y_m'],...run.results[0].centers.map((p,i)=>[i,...p])],'UrbanShift-centers')
}

export function comparisonPage({d,geo,dispose,active}){
  $('main').innerHTML=`<div class="comparison">
    ${panel(`<div class="compare-fields">
      ${field('n','抽样数量',10000,100,20000)}${field('bw','Mean Shift · h / m',500,100,2000)}
      ${field('k','K-means · K',d.centers.length,2,2000)}
      ${field('eps','DBSCAN · ε / m',150,10,300)}${field('minpts','最少样本数',8,2,100)}
      ${btn('compare','play','重算对比','primary')}${btn('restore','reset','全年结果')}
    </div>`,'compare-form')}
    <div id="maps"></div>
    ${panel('<div id="comparison-head"></div><div id="scores"></div><p>'+scoreNote+'</p>','score-panel')}
  </div>`
  let maps=[]
  dispose(()=>maps.forEach(m=>m.dispose()))
  function show(res,saved){
    const p=res.parameters
    maps.forEach(m=>m.dispose())
    $('#maps').innerHTML=res.results.map((r,i)=>panel(`
      <h2><b>0${i+1}</b>${r.algorithm}<small>${nfmt(r.metrics.clusters)} 簇</small></h2>
      <div class="mini-map"></div>`,'compare-map')).join('')
    maps=$$('.mini-map').map((el,i)=>{
      const map=new CityMap(el,geo,d,{mini:true,layer:'clusters',levels:['clusters']})
      map.update({rows:res.indices,labels:res.results[i].labels});return map
    })
    $('#comparison-head').innerHTML=head('comp',saved?'全年模型':'本机重算',nfmt(res.indices.length)+' 条 · h = '+p.bandwidth+' m · K = '+p.k+' · ε = '+p.eps+' m · MinPts = '+p.min_samples)+btn('labels','out','标签 CSV')
    $('#labels').onclick=()=>resultsCSV(d,res)
    $('#scores').innerHTML=table(['算法','聚类数','噪声占比','轮廓系数 ↑','CH 指数 ↑','DB 指数 ↓','拟合耗时 / s'],res.results.map(({algorithm,metrics:r})=>[algorithm,nfmt(r.clusters),pct(r.noise_ratio,2),fixed(r.silhouette,4),fixed(r.calinski_harabasz,1),fixed(r.davies_bouldin,4),fixed(r.seconds,4)]))
  }
  function restore(){
    show({indices:d.rows,parameters:{bandwidth:d.parameters.bandwidth,k:d.parameters.kmeans.k,eps:d.parameters.dbscan.eps,min_samples:d.parameters.dbscan.min_samples},
      results:d.metrics.map((r,i)=>({algorithm:r.algorithm,labels:[d.cluster_id,d.kmeans,d.dbscan][i],metrics:r}))},true)
  }
  $('#restore').onclick=restore;restore()
  $('#compare').onclick=async()=>{
    if(!valid($('.compare-fields')))return
    const p={n:getNum('n'),bandwidth:getNum('bw'),tol:getNum('bw')*.001,comparison:true,k:getNum('k'),eps:getNum('eps'),min_samples:getNum('minpts'),workers:4}
    $('#compare').disabled=$('#restore').disabled=true;$('#compare').textContent='计算中…'
    try{
      const res=await get('run',p);saveRun(res)
      if(active())show(res,false)
    }catch(e){if(active())notice(e.message)}
    finally{
      if(active()){
        $('#compare').disabled=$('#restore').disabled=false;$('#compare').innerHTML=icon('play')+'重算对比'
      }
    }
  }
}

const figureNames=['项目技术路线','Mean Shift 原理','迭代轨迹','空间分布','事故密度','聚类结果','三维密度','带宽对比地图','带宽与簇数','带宽与指标','算法对比','时段对比','热点排名','计算耗时','加速比','人工高斯验证','数据画像','资源使用']
const links={'inspection.csv':'排查候选清单（两种排名）','cover.png':'封面图','hotspots.csv':'热点与伤亡汇总','clusters.csv':'全量聚类标签','parameters.json':'模型参数','temporal.csv':'时空分组统计','temporal_centers.csv':'时空分组中心','comparison.csv':'算法对比指标','performance.csv':'性能测试','validation.csv':'正确性验证','bandwidth.csv':'带宽实验指标','bandwidth_centers.csv':'多带宽中心','bandwidth_labels.csv':'多带宽标签'}
export async function performancePage({d,active}){
  const [{performance:perf,validation,parameters:p},files]=await Promise.all([get('benchmarks'),get('files')])
  if(!active())return
  const hw=p.hardware
  const sizes=[...new Set(perf.map(v=>v.n))]
  const history=historyRows()
  $('main').innerHTML=`<div class="bench">
    <div class="bench-main">
      ${panel(head('perf','计算性能','固定带宽 500 m')+`
        <div class="machine">${esc(hw.cpu)} · ${hw.physical_cores} 核 / ${hw.logical_cores} 线程 · ${fixed(hw.memory_bytes/2**30,2)} GiB</div>
        <div id="bench-plots"><div><h3>V2 单线程拟合时间 <small>样本数 / 千条</small></h3>${bars(sizes.map(n=>perf.find(r=>r.n===n&&r.version==='V2'&&r.workers===1)?.seconds??0),sizes.map(n=>n/1000),{ticks:1,title:'s'})}</div><div id="speed"></div></div>
        <div class="bench-controls">${select('size','样本量',[['','全部'],...sizes.map(n=>[n,nfmt(n)])],sizes.at(-1))}${select('version','版本',[['','全部'],['V1','V1 · NumPy'],['V2','V2 · KD-Tree'],['V3','V3 · sklearn']])}</div>
        <div id="perf-table"></div><p>拟合时间为多次执行的中位数。CPU 为进程占所有逻辑核的比例，内存为进程峰值 RSS。加速比以同样本 V1 为基准。</p>`)}
      ${panel(head('lab','正确性验证','ARI · 调整兰德指数')+table(['数据','版本','样本数','簇数','与 V3 的 ARI','与真值的 ARI'],validation.map(r=>[r.dataset==='gaussian'?'人工高斯':'真实子集',r.version,nfmt(r.n),r.clusters,fixed(r.ari_vs_v3),fixed(r.ari_vs_truth)])))}
      ${panel(head('time','本机实验记录','最近 90 条')+(history.length?
        btn('history','out','导出参数及指标')+table(['运行时间','算法','样本数','带宽 / m','簇数','轮廓系数','耗时 / s'],history.map(r=>[esc(r.date),esc(r.algorithm),nfmt(r.n),esc(r.bandwidth),esc(r.clusters),fixed(r.silhouette),fixed(r.seconds)])):
        '<p>参数实验和算法对比中的本机重算结果会保存在当前浏览器。</p>'))}
    </div>
    ${panel(head('out','结果与图表')+`<div class="file-list">${files.map(f=>`<a href="/api/file/${encodeURIComponent(f)}" download>${icon('out')}<span>${esc(links[f]||figureNames[parseInt(f)-1]||f.slice(0,-4))}</span><small>${esc(f.split('.').pop().toUpperCase())}</small></a>`).join('')}</div>`,'downloads')}
  </div>`
  if(history.length)$('#history').onclick=()=>csv([Object.keys(history[0]),...history.map(r=>Object.keys(history[0]).map(k=>r[k]))],'UrbanShift-history')
  function render(){
    const n=getNum('size'),v=$('#version').value
    const filtered=perf.filter(r=>(!n||r.n===n)&&(!v||r.version===v))
    $('#perf-table').innerHTML=table(['版本','样本数','线程','拟合 / s','CPU','内存 / MiB','加速比'],filtered.map(r=>[r.version,nfmt(r.n),r.workers,fixed(r.seconds,4),fixed(r.cpu_percent,1)+'%',fixed(r.peak_mb,1),fixed(r.speedup,2)+'×']))
    const threads=perf.filter(r=>r.version==='V2'&&r.n===(n||sizes.at(-1)))
    $('#speed').innerHTML='<h3>V2 线程耗时 <small>'+nfmt(n||sizes.at(-1))+' 条</small></h3>'+bars(threads.map(r=>r.seconds),threads.map(r=>r.workers+' 线程'),{ticks:1,title:'s',accent:'gold'})
    for(const b of $$('#bench-plots button'))b.onclick=()=>notice(b.title)
  }
  $('#size').onchange=$('#version').onchange=render;render()
}
