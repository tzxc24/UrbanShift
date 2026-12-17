// Shared UI primitives. Keep data values escaped before composing markup.
export const $ = (q, p = document) => p.querySelector(q)
export const $$ = (q,p=document) => [...p.querySelectorAll(q)]
export const nfmt = v => v == null ? '—' : Number(v).toLocaleString('en-US')
export const fixed = (v,n=3) => v == null ? '不适用' : Number(v).toFixed(n)
export const pct = (v,n=1) => v == null ? '—' : (v*100).toFixed(n)+'%'
export const esc = v => String(v??'').replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c])
export const ordinal = n=> String(n).padStart(2,'0')
export const color = ['#4ef1dd','#53a1ff','#ec8ff3','#ffc05b','#ff7588','#c3ec6c','#9393ff','#5dd6ff','#ff9761','#8cf5ac','#fbdc80','#c591ff']
const paths = {
  map:'M3 5l6-2 6 2 6-2v16l-6 2-6-2-6 2z M9 3v16m6-14v16',
  lab:'M9 3h6m-5 0v7L3 20q0 1 1 1h16q1 0 1-1L14 10V3M7 14q4-2 6 0t4 0',
  tune:'M4 6h5m4 0h7M4 12h10m4 0h2M4 18h2m4 0h10M9 4v4m9 2v4M6 16v4',
  comp:'M3 4v16h18M7 16V9m5 7V4m5 12v-6',
  time:'M21 12a9 9 0 1 1-9-9 9 9 0 0 1 9 9M12 7v5l4 2',
  perf:'M2 12h4L10 3l4 18 4-9h4',
  mark:'M20 10c0 6-8 12-8 12S4 16 4 10a8 8 0 1 1 16 0M15 10a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
  heat:'M15 11q2-7-5-9 0 5-4 9a7 7 0 1 0 13 1l-1-4zM10 20q-3-2 1-6 0 2 2 3t1 4',
  dot:'M8 7a2 2 0 1 1-4 0 2 2 0 1 1 4 0M14 13a2 2 0 1 1-4 0 2 2 0 1 1 4 0M21 5a2 2 0 1 1-4 0 2 2 0 1 1 4 0M8 19a2 2 0 1 1-4 0 2 2 0 1 1 4 0M21 18a2 2 0 1 1-4 0 2 2 0 1 1 4 0',
  cluster:'M10 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0M22 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0M16 18a4 4 0 1 1-8 0 4 4 0 1 1 8 0',
  target:'M21 12a9 9 0 1 1-9-9 9 9 0 0 1 9 9M12 1v5m0 12v5M1 12h5m12 0h5M14 12a2 2 0 1 1-4 0 2 2 0 0 1 4 0',
  cube:'M12 2l9 5v10l-9 5-9-5V7zM3 7l9 5 9-5m-9 5v10',
  next:'M5 4l11 8-11 8zM19 4v16',
  play:'M6 4l13 8-13 8z',
  pause:'M7 4v16M17 4v16',
  reset:'M4 10a8 8 0 1 1 1 7M4 4v6h6',
  out:'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
  plus:'M4 12h16M12 4v16',
  minus:'M4 12h16',
  expand:'M3 8V3h5M16 3h5v5M3 16v5h5m8 0h5v-5',
  close:'M6 6l12 12M6 18 18 6',
  right:'M9 6l6 6-6 6',
  ranking:'M3 20v-9h6v9m0 0V4h6v16m0 0v-6h6v6z',
  layers:'M3 7l9-5 9 5-9 5zM3 12l9 5 9-5M3 17l9 5 9-5',
  cal:'M3 5h18v16H3zM7 3v4m10-4v4M3 10h18',
  arrow:'M4 12h16m-6-6 6 6-6 6',
}
export const icon = name => '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" aria-hidden="true"><path d="'+paths[name]+'"/></svg>'
export const btn = (id,ic,label='',cls='',title=label) => `<button type="button" id="${id}" title="${esc(title)}" aria-label="${esc(title)}" class="${cls}">${ic?icon(ic):''}${label}</button>`
export const head = (ic,label,extra='')=>`<h2>${icon(ic)}${label}<small>${extra}</small></h2>`
export const panel = (body,cls='')=>`<section class="panel ${cls}">${body}</section>`
export const stat = (name,value,unit='')=>`<div class="stat"><small>${name}</small><b>${value}<em>${unit}</em></b></div>`
export const select = (id,title,opts,val='')=>`<label>${title}<select id="${id}">${opts.map(([value,text])=>`<option value="${esc(value)}" ${String(val)===String(value)?'selected':''}>${esc(text)}</option>`).join('')}</select></label>`
export const field = (id,title,val,lo,hi,step=1)=>`<label>${title}<input type="number" id="${id}" value="${val}" min="${lo}" max="${hi}" step="${step}" required></label>`
export const range = (id,title,val,lo,hi,step=1,unit=' m')=>`<label class="range">${title}<output>${val}${unit}</output><input type="range" id="${id}" value="${val}" min="${lo}" max="${hi}" step="${step}"></label>`
export async function get(url, params) {
  const res=await fetch('/api/'+url, params?{method:'POST', headers:{'Content-Type':'application/json'},body:JSON.stringify(params)}:{})
  if(!res.ok) {
    const payload=await res.json().catch(()=>({}))
    throw new Error(typeof payload.detail==='string'?payload.detail:('本地服务返回错误 '+res.status+'，请检查数据与实验文件。'))
  }
  return res.json()
}
let timer
export function notice(text) {
  const el=$('#message')
  el.textContent=text; el.className='show'
  clearTimeout(timer);timer=setTimeout(()=>el.className='',3600)
}
export function download(blob,name) {
  const a=document.createElement('a')
  a.download=name;a.href=URL.createObjectURL(blob);a.click()
  setTimeout(()=>URL.revokeObjectURL(a.href),5000)
}
export function csv(rows,name){
  const quote=x=>'"'+String(x??'').replaceAll('"','""')+'"'
  download(new Blob(['\uFEFF', rows.map(r=>r.map(quote).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}),name+'.csv')
}
export function bars(values, names, {sel=-1, ticks=4,title='起',accent=''}={}){
  const max=Math.max(...values)||1
  return `<div class="bars ${accent}">${values.map((v,i)=>`<button data-index="${i}" class="${sel==i?'selected':''}" title="${esc(names[i])} · ${nfmt(v)} ${title}" aria-label="${esc(names[i])} · ${nfmt(v)} ${title}"><span style="height:${100*v/max}%"></span><i>${i%ticks===0?esc(names[i]):''}</i></button>`).join('')}</div>`
}
export const idxs = n=>Array.from({length:n},(_,i)=>i)
export const count = (v,n,rows,offset=0)=>{const a=Array(n).fill(0);for(const i of rows)a[v[i]-offset]++;return a}
export const total = (v,rows)=>rows.reduce((acc,i)=>acc+Math.max(v[i],0),0)
export function pixels(canvas,ratio=window.devicePixelRatio) {
  const {clientWidth:w,clientHeight:h}=canvas
  canvas.width=Math.round(w*ratio);canvas.height=Math.round(h*ratio)
  const ctx=canvas.getContext('2d');ctx.scale(ratio,ratio)
  return {ctx,w,h}
}
