import {draw,tone} from "./scene.js"

const svg=document.querySelector("#drawing")
const stage=document.querySelector("#stage")
let targets=[]
export function dropTarget(event) {
  const r=stage.getBoundingClientRect()
  const x=event.clientX-r.left,y=event.clientY-r.top
  return targets.find(v=>x>=v.x && x<=v.x+v.w && y>=v.y && y<=v.y+v.h)?.id
}
function dim(a,b,amount,distance=22) {
  const len=Math.hypot(b[0]-a[0],b[1]-a[1])
  if(len<40)return ""
  const angle=Math.atan2(b[1]-a[1],b[0]-a[0])*180/Math.PI
  const s=distance>0?1:-1
  return `<g transform="translate(${a}) rotate(${angle})" fill="#405d62">
  <path d="M0 ${s*4}V${distance+4*s} M${len} ${s*4}V${distance+4*s} M0 ${distance}h${len}" stroke="#739295" fill="none"/>
  <g transform="translate(${len/2},${distance})">
  <rect x="-30" y="-10" width="60" height="19" fill="#f7f9f9"/>
  <text text-anchor="middle" y="4" font-weight="600">${amount} mm</text></g></g>`
}
function front(plan,width,height,zoom,show) {
  const {width_mm:w,height_mm:h}=plan.unit
  const k=Math.min((width-86)/w,(height-73)/h)*zoom
  const x0=(width-w*k)/2,y0=(height+h*k)/2
  const pos=(x,y)=>[x0+x*k,y0-y*k]
  let html=""
  for(const cell of plan.cells) {
    const [x,y]=pos(cell.x,cell.y+cell.h)
    const a=cell.w*k,b=cell.h*k
    targets.push({x,y,w:a,h:b,id:cell.id})
    html+=`<rect class="target" x="${x}" y="${y}" width="${a}" height="${b}" fill="#ffffffac"/>
    <text x="${x+4}" y="${y+15}" fill="#647579">${cell.id}</text>`
  }
  for(const p of plan.panels) {
    const flat=p.role==="shelf", t=p.thickness
    const [x,y]=pos(...p.origin)
    const length=p.length-(!p.cap&&!plan.unit.open_m6_holes?2*t:0)
    const offset=(p.length-length)/2*k
    const a=k*(flat?length:t), b=k*(flat?t:length)
    html+=`<rect x="${x+(flat?offset:0)}" y="${y-b-(flat?0:offset)}" width="${a}" height="${b}" fill="${plan.plywood?"#d4a875":p.role==="divider"?"#202529":"#00aab1"}"/>`
  }
  if(plan.plywood)for(const n of plan.brackets){
    const shape=plan.shapes[n.variant||n.kind]
    html+=`<g transform="translate(${pos(n.x,n.y)}) scale(${k},${-k}) rotate(${n.rotation})"><polygon points="${shape.outline.join(" ")}" fill="#00b1b7"/>`
    for(const c of shape.circles)html+=`<circle cx="${c.x}" cy="${c.y}" r="${c.r}" fill="#9f794e"/>`
    html+="</g>"
  }
  if(show)for(const p of plan.placed) {
    const item=plan.unit.items[p.index],a=item.width_mm*k,b=item.height_mm*k
    const [x,y]=pos(p.x,p.y+item.height_mm)
    html+=`<rect data-item="${p.index}" x="${x}" y="${y}" width="${a}" height="${b}" rx="2" fill="${tone(p.index)}"/>
    <text x="${x+a/2}" y="${y+b/2+4}" text-anchor="middle" font-weight="600" fill="#25363a">${p.cell}</text>`
  }
  return html+dim(pos(0,0),pos(w,0),w)+dim(pos(0,0),pos(0,h),h,-23)
}
function flat(plan,width,height,zoom) {
  const w=Math.max(...plan.panels.map(p=>p.flat[0]+p.length))
  const h=Math.max(...plan.panels.map(p=>p.flat[1]+p.depth))
  const k=Math.min((width-74)/w,(height-68)/h)*zoom
  const x=(width-w*k)/2,y=(height+h*k)/2
  let html=`<g transform="translate(${x} ${y}) scale(${k} ${-k})">`
  for(const p of plan.panels) {
    const loops=[p.outline,...p.holes].map(r=>"M"+r.join("L")+"Z").join("")
    html+=`<g transform="translate(${p.flat})" stroke="#00686d" stroke-width="${1/k}"><title>${p.code} · ${p.length} × ${p.depth} mm</title>
    <path d="${loops}" fill-rule="evenodd" fill="${p.role==="divider"?"#cbd6d7":"#caefed"}"/>`
    for(const c of p.circles)html+=`<circle cx="${c.x}" cy="${c.y}" r="${c.r}" fill="white"/>`
    html+="</g>"
  }
  return html+"</g>"+dim([x,y],[x+w*k,y],w)+dim([x,y],[x,y-h*k],h,-22)
}
export function paint(plan,state) {
  if(!plan)return
  targets=[]
  const {view,zoom,show,yaw,tilt}=state
  const {width,height}=stage.getBoundingClientRect()
  const {width_mm:w,height_mm:h,depth_mm:d}=plan.unit
  document.querySelector("#canvas").hidden=view!=="3d"
  let html=""
  if(view==="3d"){
    const p=draw({width,height,yaw,tilt,zoom,show})
    if(yaw>=0 && yaw<1.47 && tilt>=0) {
      html=dim(p(0,0,0),p(w,0,0),w)+dim(p(0,0,0),p(0,h,0),h,-23)+dim(p(w,0,0),p(w,0,-d),d)
    }
  }else if(view==="front")html=front(plan,width,height,zoom,show)
  else html=flat(plan,width,height,zoom)
  svg.innerHTML=html
  document.querySelector("#hint").textContent={
    "3d":"Drag to orbit · Scroll to zoom",front:"Drag boxes between cells",cut:"1:1 profiles · Hover to identify panels"
  }[view]
  document.querySelector("#fit").textContent=Math.round(zoom*100)+"%"
  document.querySelector("#boxes").disabled=view==="cut"
  document.querySelector("#boxes").setAttribute("aria-pressed",show)
  document.querySelectorAll("[data-view]").forEach(b=>b.classList.toggle("active",b.dataset.view===view))
}
