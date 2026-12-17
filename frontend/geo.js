// Orthographic map in EPSG:26916. The same coordinate transform drives all layers.
import {$,$$,icon,btn,color,download,esc,nfmt,ordinal} from './ui.js'
const levels=[
  ['heat','heat','热力'], ['scatter','dot','散点'], ['clusters','cluster','聚类'],
  ['centers','target','中心'], ['pillars','cube','三维']
]
let layers
function geometry(geo,cx,cy){
  if(layers)return layers
  layers={}
  for(const k of ['city','roads','major','areas','rivers']){
    const p=new Path2D()
    for(const line of geo[k]||[]){
      line.forEach(([x,y],i)=>i?p.lineTo(x-cx,cy-y):p.moveTo(x-cx,cy-y))
      if(k==='city')p.closePath()
    }
    layers[k]=p
  }
  return layers
}

// Count points in regular cells, then convolve with a separable Gaussian.
function density(data,rows,bounds) {
  const [x1,y1,x2,y2]=bounds, size=100,pad=2400,sigma=3,x0=x1-pad,y0=y2+pad
  const w=Math.ceil((x2-x1+2*pad)/size),h=Math.ceil((y2-y1+2*pad)/size)
  const buf=new Float32Array(w*h),temp=new Float32Array(w*h),smoothed=new Float32Array(w*h)
  for (const i of rows) {
    const a=Math.floor((data.x[i]-x0)/size), b=Math.floor((y0-data.y[i])/size)
    if(a>=0&&a<w&&b>=0&&b<h)buf[a+b*w]++
  }
  for(let k=-9;k<=9;k++){
    const factor=Math.exp(-0.5*(k/sigma)**2)
    for(let r=0;r<h;r++)for(let x=9+r*w;x<(r+1)*w-9;x++)temp[x]+=buf[x+k]*factor
  }
  for(let k=-9;k<=9;k++){
    const factor=Math.exp(-0.5*(k/sigma)**2)
    for(let x=9*w;x<buf.length-9*w;x++)smoothed[x]+=temp[x+k*w]*factor
  }
  const canvas=document.createElement('canvas')
  canvas.width=w;canvas.height=h
  const ctx=canvas.getContext('2d'),bmp=ctx.createImageData(w,h)
  let max=0
  for(const v of smoothed)max=Math.max(v,max)
  const palette=[[18,73,204,0],[19,105,248,102],[0,185,255,160],[12,236,214,200],[158,255,164,218],[255,215,86,232],[255,110,48,250],[255,46,80,251]]
  for(let i=0;i<buf.length;i++){
    if(!smoothed[i])continue
    const u=Math.min(6.999,(smoothed[i]/max)**0.60*9.5)
    const j=Math.floor(u),a=u-j
    for(let c=0;c<4;c++)bmp.data[4*i+c]=palette[j][c]*(1-a)+palette[j+1][c]*a
  }
  ctx.putImageData(bmp,0,0)
  return {canvas,x0,y0,size}
}
function bin(data,rows,size){
  const cells=new Map()
  for(const i of rows) {
    const x=Math.floor(data.x[i]/size), y=Math.floor(data.y[i]/size),key=x*100000+y
    const cell=cells.get(key)
    if(cell)cell.n++
    else cells.set(key,{x:(x+.5)*size,y:(y+.5)*size,n:1})
  }
  return [...cells.values()]
}
function drawBars(ctx,cells,project,scale,size,h,angle){
  let max=1
  const columns=cells.map(it=>{
    max=Math.max(max,it.n)
    const [x,y]=project(it.x,it.y)
    return {x,y,n:it.n}
  }).sort((a,b)=>a.y-b.y)
  const a=size*scale*.43
  const C=Math.cos(angle),S=Math.sin(angle)
  const offsets=[[-a,-a],[a,-a],[a,a],[-a,a]].map(([u,v])=>[C*u-S*v,.62*(S*u+C*v)])
  function face(points,tint){
    ctx.beginPath()
    for(let i=0;i<points.length;i+=2)i?ctx.lineTo(points[i],points[i+1]):ctx.moveTo(points[i],points[i+1])
    ctx.fillStyle=tint;ctx.fill()
  }
  for(const {x,y,n} of columns){
    const t=n/max,z=y-Math.max(1,h*.27*t)
    const hue=t<.38?212-40*t/.38:172-162*((t-.38)/.62)**.86
    const top=offsets.map(([u,v])=>[x+u,z+v])
    for(let i=0;i<4;i++){
      const [x1,z1]=top[i],[x2,z2]=top[(i+1)%4]
      if(x1>x2)face([x1,z1,x2,z2,x2,z2+y-z,x1,z1+y-z],`hsl(${hue},84%,${z2>z1?34:47}%)`)
    }
    face(top.flat(),`hsl(${hue},95%,68%)`)
  }
  return max
}
const legends={
  heat:'平滑密度 <b>低</b> <i></i> <b>高</b>',
  scatter:'<em></em> 事故位置 · 每点一条记录',
  centers:'<em></em> 聚类中心 · 圆面积表示事故数',
  clusters:'<em></em> 颜色区分簇，跨簇可重复使用',
}
function text(ctx,txt,x,y,fg,size=12){
  ctx.font='500 '+size+'px "Segoe UI", "Microsoft YaHei", sans-serif'
  ctx.textAlign='center';ctx.textBaseline='middle'
  ctx.lineJoin='round';ctx.strokeStyle='#091a31db';ctx.lineWidth=3.2;ctx.strokeText(txt,x,y)
  ctx.fillStyle=fg;ctx.fillText(txt,x,y)
}
function circle(ctx,x,y,r,fill,stroke='',width=1) {
  ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2)
  if(fill){ctx.fillStyle=fill;ctx.fill()}
  if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=width;ctx.stroke()}
}

export class CityMap {
  constructor(el,geo,data,opts={}){
    this.el=el;this.geo=geo;this.data=data
    this.rows=data.rows;this.labels=data.cluster_id;this.centers=data.centers
    this.opts=opts;this.layer=opts.layer||'heat'
    const [x1,y1,x2,y2]=geo.bounds
    this.cx=(x1+x2)/2;this.cy=(y1+y2)/2
    this.paths=geometry(geo,this.cx,this.cy)
    this.zoom=1;this.dx=0;this.dy=0
    el.classList.add('city-map')
    const show=opts.levels||levels.map(a=>a[0])
    el.innerHTML=`<canvas role="img" aria-label="芝加哥事故地图，滚轮缩放，拖动平移"></canvas>
      ${show.length>1?`<div class="map-switch">${levels.filter(a=>show.includes(a[0])).map(([v,i,l])=>`<button data-layer="${v}">${icon(i)}<span>${l}</span></button>`).join('')}</div>`:''}
      <div class="angle" style="display:none">旋转视角 <input aria-label="旋转视角" type="range" min="-180" max="180" value="24"><output>24°</output></div><div class="map-tools">${btn('plus','plus','','','放大')}${btn('minus','minus','','','缩小')}${btn('fit','target','','','全市范围')}
        ${opts.expand?btn('expand','expand','','','专注地图'):''}${btn('png','out','','','导出高清地图 PNG')}</div>
      <button class="map-credit" title="查看数据说明与免责声明">${esc(geo.credit)} · 路网 2016 · 声明</button>
      ${opts.mini?'':'<div class="legend"></div>'}<div class="map-tip"></div>`
    this.canvas=$('canvas',el)
    $('.map-credit',el).onclick=()=>$('#about').showModal()
    for(const b of $$('[data-layer]',el)) {
      b.onclick=()=>{if((this.layer==='pillars')!==(b.dataset.layer==='pillars')){this.zoom=1;this.dx=this.dy=0}this.layer=b.dataset.layer;this.draw()}
    }
    $('#plus',el).onclick=()=>this.scale(1.45)
    $('#minus',el).onclick=()=>this.scale(1/1.45)
    $('#fit',el).onclick=()=>{this.zoom=1;this.dx=this.dy=0;this.angle=24;$('.angle input',el).value=24;$('.angle output',el).textContent='24°';this.draw()}
    $('#png',el).onclick=()=>this.export()
    if(opts.expand)$('#expand',el).onclick=()=>{opts.expand();this.draw()}
    this.angle=24
    $('.angle input',el).oninput=e=>{
      this.angle=+e.target.value
      $('.angle output',el).textContent=this.angle+'°'
      this.schedule()
    }
    this.bind()
    this.observer=new ResizeObserver(()=>this.schedule())
    this.observer.observe(this.canvas)
    this.draw()
  }
  dispose(){
    this.observer.disconnect()
    cancelAnimationFrame(this.frame)
  }
  update(o){
    Object.assign(this,o);this.heat=null;this.cells=null;this.draw()
  }
  focus(center,zoom=3.5){
    this.selected=center
    this.zoom=zoom
    this.dx=this.dy=0
    const {project,w,h}=this.projection()
    const [x,y]=project(center.x_m,center.y_m)
    this.dx=w/2-x;this.dy=h/2-y
    this.draw()
  }
  projection(){
    const w=this.canvas.clientWidth,h=this.canvas.clientHeight
    const [x1,y1,x2,y2]=this.geo.bounds
    const is3=this.layer==='pillars',pad=this.opts.mini?25:(this.opts.pad?.()||0)
    const width=Math.max(200,w-pad*2-(w<680?72:0))
    const scale=Math.min((h-(this.opts.mini?40:132))/(y2-y1),width/(x2-x1))*this.zoom*(is3?1.03:1)
    const ox=w/2+this.dx,oy=h/2+this.dy+(is3?h*.055:0)+(this.opts.mini?-4:13)
    const a=is3?this.angle*Math.PI/180:0,c=Math.cos(a),s=Math.sin(a),pitch=is3?0.62:1
    const project=(x,y)=>[ox+scale*(c*(x-this.cx)+s*(y-this.cy)),oy+scale*pitch*(s*(x-this.cx)+c*(this.cy-y))]
    return {w,h,scale,ox,oy,pitch,a,project,pad}
  }
  scale(r,x,y){
    const {ox,oy,w,h}=this.projection(),z=Math.max(.7,Math.min(40,this.zoom*r))
    this.dx+=((x??w/2)-ox)*(1-z/this.zoom)
    this.dy+=((y??h/2)-oy)*(1-z/this.zoom)
    this.zoom=z;this.schedule()
  }
  schedule(){
    cancelAnimationFrame(this.frame)
    this.frame=requestAnimationFrame(()=>this.draw())
  }
  nearest(x,y,limit=20){
    if(!this.opts.select)return
    const marker=this.markers?.find(([m,n])=>Math.hypot(m-x,n-y)<=12)
    if(marker)return marker[2]
    let found=null
    for(const [px,py,row] of this.hits||[]){
      const d=Math.hypot(px-x,py-y)
      if(d<limit){limit=d;found=row}
    }
    return found
  }
  bind(){
    const canvas=this.canvas,tip=$('.map-tip',this.el)
    let drag=null
    canvas.onwheel=e=>{e.preventDefault();tip.style.display='none';this.scale(e.deltaY<0?1.22:1/1.22,e.offsetX,e.offsetY)}
    canvas.onpointerdown=e=>{
      drag={x:e.clientX,y:e.clientY,dx:this.dx,dy:this.dy}
      canvas.setPointerCapture(e.pointerId)
      tip.style.display='none'
    }
    canvas.onpointermove=e=>{
      if(drag){
        this.dx=drag.dx+e.clientX-drag.x;this.dy=drag.dy+e.clientY-drag.y
        canvas.style.cursor='grabbing';this.schedule();return
      }
      const found=this.nearest(e.offsetX,e.offsetY,12)
      if(found){
        tip.style.display='block'
        tip.style.left=Math.min(canvas.clientWidth-190,e.offsetX+16)+'px';tip.style.top=Math.max(0,e.offsetY-48)+'px'
        tip.textContent='#'+found.rank+' · '+found.street_name+' · '+nfmt(found.count)+' 起'
      } else tip.style.display='none'
      canvas.style.cursor=found?'pointer':'grab'
    }
    canvas.onpointerup=e=>{
      if(drag&&Math.hypot(e.clientX-drag.x,e.clientY-drag.y)<5){
        const hot=this.nearest(e.offsetX,e.offsetY)
        if(hot){this.selected=hot;this.opts.select(hot);this.schedule()}
      }
      canvas.style.cursor='grab';drag=null
    }
    canvas.onpointerleave=()=>{tip.style.display='none'}
    canvas.onpointercancel=()=>{drag=null}
    canvas.ondblclick=e=>this.scale(1.7,e.offsetX,e.offsetY)
  }
  export(){
    const cv=document.createElement('canvas')
    this.draw(cv,Math.max(2,2400/this.canvas.clientWidth))
    cv.toBlob(blob=>download(blob,'UrbanShift-'+this.layer+'.png'))
  }
  draw(canvas=this.canvas,dpr=Math.min(devicePixelRatio,2)){
    const {project,w,h,ox,oy,scale,pitch,a,pad}=this.projection()
    if(w<10||h<120)return
    canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr)
    const ctx=canvas.getContext('2d')
    ctx.scale(dpr,dpr)
    const {geo,layer,paths,opts}=this
    const exporting=canvas!==this.canvas
    for(const b of $$('[data-layer]',this.el))b.classList.toggle('on',b.dataset.layer===layer)
    const bg=ctx.createRadialGradient(w*.5,h*.47,0,w*.5,h*.47,Math.max(w,h)*.67)
    bg.addColorStop(0,'#102e4d');bg.addColorStop(.63,'#081c36');bg.addColorStop(1,'#041225')
    ctx.fillStyle=bg;ctx.fillRect(0,0,w,h)
    ctx.save()
    ctx.translate(ox,oy);ctx.scale(scale,pitch*scale);ctx.rotate(a)
    const step=scale<.05?2500:scale<.19?500:100
    ctx.beginPath()
    const reach=Math.hypot(w+Math.abs(this.dx),h+Math.abs(this.dy))/scale
    if(reach/step<600){
      for(let v=-step*Math.ceil(reach/step);v<=reach;v+=step){
        ctx.moveTo(v,-reach);ctx.lineTo(v,reach)
        ctx.moveTo(-reach,v);ctx.lineTo(reach,v)
      }
      ctx.strokeStyle='#3d63872d';ctx.lineWidth=.7/scale;ctx.stroke()
    }
    const stroke=(key,paint,width)=>{ctx.strokeStyle=paint;ctx.lineWidth=width/scale;ctx.stroke(paths[key])}
    ctx.fillStyle='#152d47';ctx.fill(paths.city,'evenodd')
    stroke('areas','#355570',.75)
    stroke('roads',scale<.035?'#4063829c':'#45678b',Math.max(.48,Math.min(scale*17,3)))
    stroke('major','#6594b6',Math.max(.9,Math.min(scale*27,5)))
    stroke('rivers','#104d7c',Math.max(1,scale*50))
    stroke('city','#4b90ae',1.1)
    if(layer==='heat'){
      this.heat??=density(this.data,this.rows,geo.bounds)
      const {canvas:c,x0,y0,size}=this.heat
      ctx.drawImage(c,x0-this.cx,this.cy-y0,c.width*size,c.height*size)
    }
    ctx.restore()
    if(layer==='scatter'||layer==='clusters'){
      const clustered=layer==='clusters'
      const {x,y}=this.data
      const radius=Math.max(1,Math.min(6,Math.sqrt(scale*110)))*(this.rows.length<25000?1.55:1)
      ctx.globalAlpha=clustered?.83:.72
      ctx.fillStyle='#38eadd'
      for(let j=0;j<this.rows.length;j++){
        const i=this.rows[j],px=ox+(x[i]-this.cx)*scale,py=oy+(this.cy-y[i])*scale
        if(px<0||px>w||py<0||py>h)continue
        if(clustered)ctx.fillStyle=this.labels[j]<0?'#8091a7':color[this.labels[j]%color.length]
        if(radius<3)ctx.fillRect(px-radius/2,py-radius/2,radius,radius)
        else {ctx.beginPath();ctx.arc(px,py,radius*.52,0,Math.PI*2);ctx.fill()}
      }
      ctx.globalAlpha=1
    }
    let legend=legends[layer]
    if(layer==='pillars'){
      this.cells??=bin(this.data,this.rows,500)
      const max=drawBars(ctx,this.cells,project,scale,500,h,a)
      legend='500 m 网格 · 最高柱 '+nfmt(this.rows.length?max:0)+' 起'
    } else if(!opts.mini){
      const tagPos=[]
      const label=(x,y,name,angle=0,street=false)=>{
        const [px,py]=project(x,y)
        if(px<0||px>w||py<0||py>h-18||tagPos.some(([a,b])=>Math.abs(a-px)<104&&Math.abs(b-py)<40))return
        tagPos.push([px,py]);ctx.save();ctx.translate(px,py);ctx.rotate(-angle*Math.PI/180)
        text(ctx,name,0,0,street?'#9bc4de':'#ddeeff',street?12:12.5)
        ctx.restore()
      }
      const selected=['Rogers Park','Lincoln Park','O\'Hare','Austin','Hyde Park','South Shore','Garfield Ridge','Pullman','Beverly','Norwood Park','Brighton Park','Hegewisch']
      for(const args of geo.labels)if(this.zoom>1.6||selected.includes(args[2])){
        const [px,py]=project(args[0],args[1])
        if(opts.select&&this.centers.slice(0,6).some(row=>{
          const [x,y]=project(row.x_m,row.y_m)
          return Math.abs(px-x)<78&&Math.abs(py-y)<50
        }))continue
        label(...args)
      }
      if(this.zoom>3)for(const args of geo.streetLabels)label(...args,true)
      const [lx,ly]=project(454900,4642170)
      if(w>720&&lx<w-pad-116)text(ctx,'L A K E   M I C H I G A N',lx,ly,'#618baa',11)
    }
    $('.angle',this.el).style.display=layer==='pillars'?'flex':'none'
    this.hits=[]
    if(opts.select){
      const markers=this.markers=[]
      for(const row of this.centers){
        const [x,y]=project(row.x_m,row.y_m)
        if(x<0||y<0||x>w||y>h)continue
        const selected=this.selected?.cluster_id===row.cluster_id
        if(layer!=='pillars')this.hits.push([x,y,row])
        if(layer==='centers')circle(ctx,x,y,Math.sqrt(row.count/this.centers[0].count)*16,'#23edcf64','#4bfce6ba')
        if(layer==='pillars'||(!selected&&row.rank>6))continue
        let px=x,py=y
        outer:for(let r=0;r<100;r+=17)for(let i=0;i<10;i++){
          px=x+Math.sin(i*.6283)*r;py=y-Math.cos(i*.6283)*r
          if(!markers.some(([a,b])=>Math.hypot(px-a,py-b)<32))break outer
        }
        if(px!==x||py!==y){
          ctx.strokeStyle='#e8fbff';ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(px,py);ctx.stroke()
          circle(ctx,x,y,2.5,'#fff')
        }
        markers.push([px,py,row,selected]);this.hits.push([px,py,row])
      }
      for(const [x,y,row,selected] of markers){
        const r=selected?13:11
        if(selected)circle(ctx,x,y,20,'#ffb3494d','#ffeab5',1.5)
        circle(ctx,x,y,r,selected?'#ffb548':'#08203be8',selected?'#fff2d4':'#eafcff',1.6)
        ctx.fillStyle=selected?'#311e06':'white';ctx.font='bold 12px Segoe UI';ctx.textAlign='center';ctx.textBaseline='middle'
        ctx.fillText(row.rank,x,y+.5)
      }
    }
    if(!opts.mini){
      $('.legend',this.el).innerHTML=legend
      const x=exporting?32:pad+25,y=h-29
      if(layer!=='pillars'){
        const size=[10000,5000,2000,1000,500,250,100,50].find(v=>v*scale<85)||50
        ctx.strokeStyle='#a2c8e2';ctx.lineWidth=1.5
        ctx.beginPath();ctx.moveTo(x,y-5);ctx.lineTo(x,y);ctx.lineTo(x+size*scale,y);ctx.lineTo(x+size*scale,y-5);ctx.stroke()
        text(ctx,size>=1000?size/1000+' km':size+' m',x+size*scale/2,y-13,'#b1cfe9',11)
        text(ctx,'N',x+8,72,'#d1eafc',13)
        ctx.fillStyle='#d2edff';ctx.beginPath();ctx.moveTo(x+8,83);ctx.lineTo(x+15,105);ctx.lineTo(x+8,100);ctx.lineTo(x+1,105);ctx.fill()
      }
    }
    if(exporting){
      text(ctx,'Chicago  ·  2025   /   '+nfmt(this.rows.length)+' 起   /   '+levels.find(v=>v[0]===layer)[2],w/2,22,'#c5e4ee',14)
      text(ctx,geo.credit+' · 道路 2016',w/2,h-14,'#aecee3',12)
    }
  }
}
