// Standalone planning model. Manufacturing contours always come from Python.
function offlinePlan(raw) {
  const unit=structuredClone(raw)
  const check=(ok,msg)=>{if(!ok)throw Error(msg)}
  const range=(n,lo,hi)=>Number.isFinite(n)&&n>=lo&&n<=hi
  const ascending=(a,b)=>a-b
  check(unit&&typeof unit.id==="string"&&/^[a-z][a-z0-9_]{0,29}$/.test(unit.id),"Invalid design ID.")
  const label=v=>typeof v==="string" && v.trim().length && v.length<=60 && !/[\x00-\x1f]/.test(v)
  check(label(unit.name),"Enter a design name.")
  unit.thickness_mm??=3
  unit.clearance_mm??=.15
  unit.m6_t_slots??=true
  unit.open_m6_holes??=false
  unit.plywood_only??=false
  unit.long_clamps??=false
  check(typeof unit.long_clamps==="boolean","Choose standard or long clamps.")
  const reach=15
  unit.plywood_thickness_mm??=12
  const {width_mm:w,height_mm:h,depth_mm:d,plywood_only:ply}=unit
  const t=ply?unit.plywood_thickness_mm:unit.thickness_mm
  check(range(w,100,5000)&&range(h,90,5000)&&range(d,90,2500),"Check the outside dimensions.")
  check(range(unit.plywood_thickness_mm,9,18),"Use 9–18 mm plywood.")
  check(range(unit.thickness_mm,3,15)&&range(unit.clearance_mm,0,1),"Use 3–15 mm sheet and 0–1 mm clearance.")
  check([unit.m6_t_slots,unit.open_m6_holes].every(v=>typeof v==="boolean"),"Use true or false for joints.")
  for(const [key,max] of Object.entries({shelf_heights_mm:100,full_height_dividers_mm:100,dividers:250,items:250})){
    unit[key]??=[]
    check(Array.isArray(unit[key])&&unit[key].length<=max,"Invalid "+key)
  }
  const levels=[t/2,...unit.shelf_heights_mm.sort(ascending),h-t/2]
  check(levels.every((y,i)=>range(y,0,h)&&(!i||y-levels[i-1]>=t+12)),"Leave 12 mm clear between shelves.")
  const laser=unit.thickness_mm
  const margin=laser/2+(unit.m6_t_slots?(laser>10?41:36):laser+12)
  const full=unit.full_height_dividers_mm.sort(ascending)
  const positions=[...full,...unit.dividers.map(v=>v.x_mm)]
  check(positions.every(x=>range(x,margin,w-margin)),"Move dividers away from the ends.")
  check(unit.dividers.every(v=>Number.isInteger(v.row)&&range(v.row,1,levels.length-1)),"Select a valid divider row.")
  const bolt_length_mm=!ply&&unit.m6_t_slots&&levels.length>2?(t<=10?30:35):0
  const inset=bolt_length_mm&&t<12?bolt_length_mm+2:t
  const cells=[],panels=[],placed=[],unplaced=[]
  const brackets=[],shapes={}
  function panel(role,x,y,length,cap=false){
    const flat=role==="shelf"
    const a=cap?0:t,b=length-a
    const u=unit.open_m6_holes||ply?a:0
    const origin=[x+(flat?u:0),y+(flat?0:u)]
    panels.push({origin,role,cap:cap||ply,plywood:ply,length:length-2*u,thickness:t,depth:d,
      outline:[[a-u,0],[b-u,0],[b-u,d],[a-u,d]],holes:[],circles:[]})
  }
  panel("side",0,0,h)
  panel("side",w-t,0,h)
  const posts=[t/2,...full,w-t/2]
  levels.forEach((y,i)=>{
    const cap=i===0||i===levels.length-1
    if(cap||!ply)panel("shelf",0,y-t/2,w,cap)
    else for(let j=1;j<posts.length;j++)panel("shelf",posts[j-1]+t/2,y-t/2,posts[j]-posts[j-1]-t,true)
  })
  if(ply){
    const previous=new Map()
    for(let i=0;i<levels.length;i++){
      const row=n=>n>0&&n<levels.length?[...posts,...unit.dividers.filter(v=>v.row===n).map(v=>v.x_mm)]:[]
      const above=row(i+1),below=row(i),xs=[...new Set([...above,...below])].sort(ascending)
      let right=0
      xs.forEach((x,j)=>{
        const y=levels[i]
        const runs=[j<xs.length-1,above.includes(x),j>0,below.includes(x)]
        const n=runs.filter(Boolean).length
        const kind=["corner_l","tee_t","cross"][n-2],r=t/2+1.6
        const rotation=n===4?0:90*runs.findIndex((v,k)=>v&&!runs[(k+3)%4])
        const variant=unit.long_clamps&&n===2&&rotation%180?"corner_l_mirror":kind
        const outer=unit.long_clamps?30:15
        const offsets=[0,0,0,0]
        const circles=[[outer,0],[0,outer],[-outer,0],[0,-outer]].slice(0,n).map(([x,y],k)=>{
          offsets[(k+rotation/90)%4]=Math.abs(x)+Math.abs(y)
          return {x,y,r:3.3}
        })
        const lower=previous.get(x),gap=t+4.2
        check(!j||x-xs[j-1]>=right+gap+offsets[2],"Move the junctions farther apart horizontally.")
        check(!offsets[3]||!lower||y-lower.y>=lower.up+gap+offsets[3],"Move the junctions farther apart vertically.")
        previous.set(x,{y,up:offsets[1]})
        right=offsets[0]
        brackets.push({x,y,kind,rotation,variant,grip_mm:reach})
        const a=r+outer,v=r+outer
        const outline=[[r,-r],[a,-r],[a,r],[r,r],[r,v],[-r,v],[-r,r]]
        if(n>=3)outline.push([-a,r],[-a,-r])
        outline.push([-r,-r])
        if(n===4)outline.push([-r,-v],[r,-v])
        const guides=[],b=r-1.5
        const add=outline=>guides.push({outline,depth:reach})
        add([[a,b],[a,r],[r,r],[r,v],[b,v],[b,b]])
        if(n>2)add([[-a,b],[-a,r],[-r,r],[-r,v],[-b,v],[-b,b]])
        if(n===2)add([[-r,v],[-r,-r],[a,-r],[a,-b],[-b,-b],[-b,v]])
        if(n===3)add([[-a,-r],[a,-r],[a,-b],[-a,-b]])
        if(n===4)for(const k of [-1,1])add([[a*k,-b],[a*k,-r],[r*k,-r],[r*k,-v],[b*k,-v],[b*k,-b]])
        const edge_hole=unit.long_clamps&&n!==4?{axis:variant==="corner_l_mirror"?"x":"y",depth_mm:7.5,diameter_mm:6.6,wall_mm:1.5,offset_mm:-r+.75}:null
        const geometry=window.clipMeshes?.[[t,+unit.long_clamps,variant].join("/")]
        shapes[variant]={outline:geometry?.outline||outline,circles,guides,edge_hole,geometry}
      })
    }
  }
  for(const x of full)panel("divider",x-t/2,0,h)
  for(let row=1;row<levels.length;row++){
    const top=levels[row],bottom=levels[row-1]
    const partial=unit.dividers.filter(v=>v.row===row)
    for(const v of partial)panel("divider",v.x_mm-t/2,bottom-t/2,top-bottom+t)
    const xs=[t/2,...[...full,...partial.map(v=>v.x_mm)].sort(ascending),w-t/2]
    for(let i=1;i<xs.length;i++){
      check(xs[i]-xs[i-1]>=t+12,"Leave 12 mm clear between dividers.")
      const x=i===1?inset:xs[i-1]+t/2,right=i===xs.length-1?w-inset:xs[i]-t/2
      cells.push({id:row+"."+i,x,y:bottom+t/2,w:right-x,h:top-bottom-t,d:ply?d-reach:d,used:0})
    }
  }
  const fits=(c,v)=>c.w-c.used>=v.width_mm&&c.h>=v.height_mm&&c.d>=v.depth_mm
  const order=unit.items.map((v,index)=>{
    check(label(v.name),"Enter a box name.")
    const edge=v.volume_mm3!=null?Math.cbrt(v.volume_mm3):v.cube_mm
    for(const key of ["width_mm","height_mm","depth_mm"]){
      v[key]??=edge
      check(range(v[key],1,5000),"Check box dimensions.")
      v[key]=+v[key].toFixed(4)
    }
    if(v.cell)check(typeof v.cell==="string"&&/^[1-9]\d*\.[1-9]\d*$/.test(v.cell),"Invalid cell.")
    delete v.cube_mm
    delete v.volume_mm3
    return {index,pin:+!!v.cell,options:cells.filter(c=>fits(c,v)).length,volume:v.width_mm*v.height_mm*v.depth_mm}
  })
  order.sort((a,b)=>b.pin-a.pin||a.options-b.options||b.volume-a.volume||a.index-b.index)
  for(const {index} of order){
    const v=unit.items[index]
    const space=c=>(c.w-c.used)*c.h
    const candidates=cells.filter(c=>(!v.cell||v.cell===c.id)&&fits(c,v))
    candidates.sort((a,b)=>space(a)-space(b)||a.h-b.h||(a.id<b.id?-1:1))
    const cell=candidates[0]
    if(!cell){unplaced.push({index,reason:v.cell?"Pinned cell missing or full":"No space in this layout"});continue}
    placed.push({index,cell:cell.id,x:cell.x+cell.used,y:cell.y,z:Math.min(ply?reach+4:4,d-v.depth_mm)})
    cell.used+=v.width_mm+2
  }
  for(const p of placed){
    const cell=cells.find(c=>c.id===p.cell)
    p.x+=(cell.w-cell.used+2)/2
  }
  return {unit,levels,cells,panels,placed,unplaced,plywood:ply,brackets,shapes,hardware_inset_mm:inset-t,bolt_length_mm,
    bolt_count:bolt_length_mm?2*(levels.length-2):0,oobb:{width:w/15,height:h/15,depth:d/15}}
}
window.offlinePlan=offlinePlan

