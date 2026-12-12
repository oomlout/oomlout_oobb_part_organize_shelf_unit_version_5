import {init,tone} from "./scene.js"
import {paint,dropTarget} from "./views.js"

const $=id=>document.getElementById(id)
const offline=!!window.offlinePlan
const fields=["width_mm","height_mm","depth_mm","thickness_mm","clearance_mm","plywood_thickness_mm"]
const switches=["m6_t_slots","open_m6_holes","long_clamps"]
const state={view:"3d",zoom:1,yaw:.52,tilt:.32,show:true}
let catalog,unit,plan,dirty=false,isNew=false,version=0,valid=false,busy=false,webgl=true
const escape=s=>String(s).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll('"',"&quot;")
const num=n=>+n.toFixed(3)
function notice(msg=""){
  $("notice").textContent=msg
  $("notice").hidden=!msg
}
async function api(path,body){
  if(offline){
    if(path==="preview")return window.offlinePlan(body.unit)
    if(path==="units")return {units:window.starterUnits,builds:[]}
    throw Error("Open the full server to build cut files.")
  }
  const response=await fetch("/api/"+path,body?{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)}:{})
  if(!response.headers.get("content-type")?.includes("json"))throw Error("Server error. Check the build log.")
  const data=await response.json()
  if(!response.ok)throw Error(data.error)
  return data
}
function changeStatus(msg){
  $("status").textContent=msg
  $("save").disabled=$("download").disabled=$("yaml").disabled=busy||!valid
  $("library").disabled=busy
}
function render(){paint(plan,state)}
function view(mode){
  Object.assign(state,{view:mode,zoom:1,yaw:.52,tilt:.32})
  render()
}
function dims(){
  const ply=!!unit.plywood_only
  $("plyMode").classList.toggle("active",ply)
  $("laserMode").classList.toggle("active",!ply)
  $("plyJoints").hidden=$("plywood_thickness_mm").parentElement.hidden=!ply
  $("laserJoints").hidden=$("thickness_mm").parentElement.hidden=$("clearance_mm").parentElement.hidden=ply
  if(ply&&plan?.brackets){
    $("gripInfo").textContent=unit.long_clamps?"15 mm grip. Each arm has a hole 30 mm from the joint centre. Long L and T clamps have an edge hole 7.5 mm back. Crosses stay front-fixed.":"15 mm grip. The 4 mm fronts have Ø6.6 mm holes."
    const count=k=>plan.brackets.filter(b=>b.kind===k).length
    $("bracketInfo").textContent=plan.brackets.length+" pieces · "+count("corner_l")+" L · "+count("tee_t")+" T · "+count("cross")+" cross"
  }
  for(const f of fields)$(f).value=unit[f]
  for(const f of switches)$(f).checked=unit[f]
  const n=unit.shelf_heights_mm.length+1
  $("shelves").innerHTML=unit.shelf_heights_mm.map((v,i)=>`<div class="control"><span>Shelf ${i+1}</span><input type="number" aria-label="Shelf ${i+1} height" data-level="${i}" value="${v}"><button aria-label="Remove shelf ${i+1}" data-level="${i}">×</button></div>`).join("")
  const defs=[...unit.full_height_dividers_mm.map(x=>({x_mm:x,row:0})),...unit.dividers]
  $("dividers").innerHTML=defs.map(({row,x_mm},i)=>`<div class="control">
    <select aria-label="Divider ${i+1} span" data-div="${i}">${Array.from({length:n+1},(_,r)=>`<option value="${r}" ${row===r?"selected":""}>${r?"Row "+r:"Full height"}</option>`).join("")}</select>
    <input type="number" aria-label="Divider ${i+1} centre" value="${x_mm}" data-div="${i}">
    <button aria-label="Remove divider ${i+1}" data-div="${i}">×</button></div>`).join("")
}
function contents(){
  $("count").textContent=plan.placed.length+" of "+unit.items.length+" placed"
  $("pins").textContent=unit.items.filter(v=>v.cell).length+" pinned"
  $("items").innerHTML=unit.items.map((v,i)=>{
    const place=plan.placed.find(p=>p.index===i),reason=plan.unplaced.find(p=>p.index===i)?.reason
    return `<div class="item"><button class="boxName ${reason?"error":""}" data-edit="${i}" title="${escape(reason||v.name)}">
      <svg viewBox="0 0 36 38"><path fill="${tone(i)}" d="M1 10 18 2 35 10 35 29 18 37 1 29Z"/>
      <path fill="#ffffff55" d="m1 10 17-8 17 8-17 8Z"/><path fill="#0002" d="m18 18 17-8v19l-17 8Z"/>
      <path fill="white" d="M6 18 14 22 14 27 6 23Z"/></svg>
      <div>${escape(v.name)}<small>${reason||[v.width_mm,v.height_mm,v.depth_mm].join(" × ")+" mm"}</small></div></button>
      <select aria-label="Move ${escape(v.name)}" class="${v.cell?"pinned":""}" data-move="${i}">
      <option value="">${v.cell?"Auto":place?.cell||"—"}</option>
      ${plan.cells.map(c=>`<option value="${c.id}" ${v.cell===c.id?"selected":""}>${c.id}</option>`).join("")}</select></div>`
  }).join("")
}
function downloads(){
  const build=catalog.builds.find(v=>v.id===unit.id)
  const inset=plan.hardware_inset_mm
  const ply=unit.plywood_only
  const stock=ply?unit.plywood_thickness_mm:unit.thickness_mm
  let html=`<h2>Cut list</h2><p><b>${plan.panels.length} panels</b> · ${stock} mm stock<br>${ply?plan.brackets.length+" printed front brackets":plan.bolt_count?plan.bolt_count+" × M6 × "+plan.bolt_length_mm+" mm bolts + nuts":"Glue joints"}</p>`
  if(!ply&&stock===3)html+="<p>3 mm stock is laser only. Select plywood and rebuild for saw cuts and brackets.</p>"
  if(inset)html+=`<p>Nuts project beyond the sheet. Packing reserves ${num(inset)} mm beside each side panel.</p>`
  if(offline){
    html+="<p>Offline preview uses plain panels. Send your YAML to the full planner for joinery and laser files.</p>"
  }else if(build&&!dirty){
    const url="/files/"+build.folder+"/"
    const guide=url+(ply&&build.plywood?build.plywood.prefix:build.prefix)
    html+=`<p><a href="${guide}assembly_instructions.pdf" target="_blank">Assembly PDF</a> · <a href="${guide}assembly_instructions.html" target="_blank">Step viewer</a> · <a href="/cutting/assembly.pdf" target="_blank">Complete book</a></p>`
    html+=`<p>Laser · <a href="${url}laser_flat.dxf">DXF</a> · <a href="${url}${build.prefix}cut_list.csv">CSV</a> · <a href="${url}laser_flat.svg">SVG</a> · <a href="${url}${build.prefix}assembly.scad">SCAD</a></p>`
    if(build.plywood){
      const base="/files/"+build.plywood.folder+"/"
      html+=`<p>Plywood · <a href="${base}plywood.dxf">DXF</a> · <a href="${base}${build.plywood.prefix}cut_list.csv">CSV</a> · <a href="${base}${build.plywood.prefix}assembly.scad">SCAD</a></p>
        <p>${build.plywood.project.files.map(file=>`<a href="${base}${file}">Bambu Studio · ${file}</a>`).join(" · ")} · <a href="${base}plates.yaml">Print list</a> · <a href="${base}brackets.csv">Positions</a></p>
        <details><summary>Single brackets</summary>${Object.keys(build.plywood.brackets).map(kind=>`<a href="${base}clamp_${kind}.stl">${kind.replaceAll("_"," ")}</a>`).join("")}</details>`
    }
    if(build.cutting)html+=`<p>This unit · <a href="${url}cutting.pdf" target="_blank">Cutting plan</a> · <a href="${url}labels.pdf" target="_blank">Piece labels</a></p>`+'<p><b>All plywood units</b><br><a href="/cutting/cutting.pdf" target="_blank">Cutting PDF</a> · <a href="/cutting/store.csv">B&amp;Q cuts</a> · <a href="/cutting/pieces.csv">Panel list</a></p>'+
      '<p><a href="/cutting/labels.pdf" target="_blank">Piece labels · 1.5 × 1 in</a> · <a href="/cutting/cnc.csv">CNC register</a> '+build.cutting.map(id=>` · <a href="/cutting/${id}.dxf">${id} DXF</a>`).join("")+'</p>'
    const panels=ply?build.plywood?.panels:build.panels
    if(panels)html+=`<details><summary>Individual DXFs</summary>${panels.map((pid,i)=>`<a href="${url}${pid}.dxf">${plan.panels[i]?.code.replaceAll("_"," ")||"Panel "+(i+1)}</a>`).join("")}</details>`
  }else html+="<p>Save &amp; build to refresh individual files.</p>"
  if(plan.plywood_error)html+="<p class='error'>"+escape(plan.plywood_error)+"</p>"
  $("details").innerHTML=html
  $("joinery").textContent=unit.open_m6_holes?"Ø6.6 mm holes replace enclosed slots. Glue flush corners.":"6 mm slots on a 15 mm grid. "+(plan.bolt_count?"Bolt inner shelves. Glue corners.":"Glue the joints.")
}
async function preview(changed=true){
  if(changed)dirty=true
  const seq=++version
  valid=false
  changeStatus("Checking…")
  $("details").replaceChildren()
  try{
    const next=await api("preview",{unit})
    if(seq!==version)return
    plan=next
    unit=structuredClone(next.unit)
    dims()
    contents()
    downloads()
    $("pitch").textContent=[plan.oobb.width,plan.oobb.height,plan.oobb.depth].map(num).join(" × ")+" OOBB"
    $("stats").textContent=plan.cells.length+" cells  ·  "+plan.panels.length+" panels"
    notice()
    if(webgl)try{init(plan)}catch(e){
      webgl=false
      state.view="front"
      document.querySelector('[data-view="3d"]').disabled=true
      notice("3D requires WebGL. Front and cut views are available.")
    }
    render()
    valid=true
    changeStatus(dirty?"Unsaved changes":offline?"Offline":"Saved")
  }catch(e){
    if(seq!==version)return
    notice(e.message+" Showing last valid layout.")
    changeStatus("Check inputs")
  }
}
function selectUnit(selected,fresh=false){
  unit=structuredClone(selected)
  isNew=fresh
  dirty=fresh
  const list=fresh?[...catalog.units,unit]:catalog.units
  $("units").innerHTML=list.map(u=>`<option value="${escape(u.id)}">${escape(u.name)}</option>`).join("")
  $("units").value=unit.id
  state.zoom=1
  return preview(false)
}
async function save(download){
  if(!valid||busy)return
  busy=true
  changeStatus("Building…")
  document.querySelector("main").inert=true
  $("new").disabled=$("units").disabled=true
  try{
    let build=catalog.builds.find(b=>b.id===unit.id)
    if(dirty||!build||!download){
      catalog=await api("save",{unit,revision:catalog.revision,new:isNew})
      isNew=dirty=false
      build=catalog.builds.find(b=>b.id===unit.id)
      downloads()
    }
    if(download)location.href=unit.plywood_only?"/files/"+build.plywood.folder+"/plywood.dxf":"/files/"+build.folder+"/laser_flat.dxf"
    notice()
  }catch(e){notice(e.message)}
  finally{
    busy=false
    document.querySelector("main").inert=false
    $("new").disabled=$("units").disabled=false
    changeStatus(dirty?"Unsaved changes":"Saved")
  }
}
function dialog(title,markup,submit,remove){
  $("modalTitle").textContent=title
  $("inputs").innerHTML=markup
  $("remove").hidden=!remove
  $("remove").onclick=()=>{remove();$("modal").close()}
  $("form").onsubmit=e=>{
    e.preventDefault()
    if(submit(new FormData(e.target))!==false)$("modal").close()
  }
  $("modal").showModal()
}
function input(label,name,value="",type="number"){
  return `<label>${label}<input required name="${name}" value="${escape(value)}" type="${type}" ${type==="number"?'min="1" step="any" max="5000"':'maxlength="60"'}></label>`
}
function editItem(i){
  const item=unit.items[i]
  dialog(item?"Edit box":"Add box",input("Name","name",item?.name||"","text")+
    '<label>Shape<select id="shape" name="shape"><option value="box">Box dimensions</option><option value="cube">Cube by volume</option></select></label>'+
    '<div id="sizes" class="fields triple">'+fields.slice(0,3).map((f,j)=>input(["Width","Height","Depth"][j]+" (mm)",f,item?.[f]??45)).join("")+'</div>'+
    '<label id="volume" style="display:none">Volume (mm³)<input disabled type="number" name="volume" min="1" max="125000000000" required step="any" value="125000"></label>',data=>{
      const value={name:data.get("name").trim()}
      if(!value.name)return false
      if(item?.cell)value.cell=item.cell
      if(data.get("shape")==="cube")value.volume_mm3=+data.get("volume")
      else for(const f of fields.slice(0,3))value[f]=+data.get(f)
      if(item)unit.items[i]=value
      else unit.items.push(value)
      preview()
    },item?()=>{unit.items.splice(i,1);preview()}:null)
  $("shape").onchange=()=>{
    const cube=$("shape").value==="cube"
    $("volume").style.display=cube?"block":"none"
    $("volume").querySelector("input").disabled=!cube
    $("sizes").style.display=cube?"none":"grid"
    $("sizes").querySelectorAll("input").forEach(input=>input.disabled=cube)
  }
}
$("cancel").onclick=()=>$("modal").close()
$("new").onclick=()=>{
  if(dirty&&!confirm("Discard unsaved changes?"))return
  dialog("New shelf unit",input("Design name","name","","text")+'<div class="fields triple">'+
    input("Width (mm)","w",300)+input("Height (mm)","h",250)+input("Depth (mm)","d",150)+'</div>'+input("Sheet thickness (mm)","t",3),data=>{
    const name=data.get("name").trim()
    const id="unit_"+(name.toLowerCase().replace(/[^a-z0-9]+/g,"_").slice(0,20)||"shelf")
    if(catalog.units.some(u=>u.id===id)){alert("Use a different design name.");return false}
    if(!name||+data.get("w")<100||+data.get("h")<90||+data.get("d")<90||+data.get("d")>2500||+data.get("t")<3||+data.get("t")>15){
      alert("Enter a name, at least 100 × 90 × 90 mm, depth up to 2500 mm and 3–15 mm stock.");return false
    }
    selectUnit({id,name,width_mm:+data.get("w"),height_mm:+data.get("h"),depth_mm:+data.get("d"),
      thickness_mm:+data.get("t"),shelf_heights_mm:[],dividers:[],full_height_dividers_mm:[],items:[]},true)
  })
}
$("units").onchange=e=>{
  if(dirty&&!confirm("Discard unsaved changes?")){e.target.value=unit.id;return}
  selectUnit(catalog.units.find(u=>u.id===e.target.value))
}
$("save").onclick=()=>save(false)
$("laserMode").onclick=()=>{if(unit.plywood_only){unit.plywood_only=false;dims();preview()}}
$("plyMode").onclick=()=>{if(!unit.plywood_only){unit.plywood_only=true;dims();preview()}}
$("download").onclick=()=>save(true)
$("addItem").onclick=()=>editItem(-1)
$("pack").onclick=()=>{unit.items.forEach(i=>delete i.cell);preview()}
$("items").onclick=e=>{
  const b=e.target.closest("button")
  if(b)editItem(+b.dataset.edit)
}
function move(i,cell){
  if(cell)unit.items[i].cell=cell
  else delete unit.items[i].cell
  preview()
}
$("items").onchange=e=>move(+e.target.dataset.move,e.target.value)
for(const f of fields)$(f).onchange=()=>{unit[f]=Number($(f).value);preview()}
for(const f of switches)$(f).onchange=()=>{unit[f]=$(f).checked;preview()}
function gap(edges){
  const gaps=edges.slice(1).map((b,i)=>[edges[i],b]).sort((a,b)=>b[1]-b[0]-a[1]+a[0])
  const [a,b]=gaps[0]
  const snapped=Math.round((a+b)/30)*15
  return Math.min(snapped-a,b-snapped)>=unit.thickness_mm+12?snapped:(a+b)/2
}
function insertShelf(y){
  const index=unit.shelf_heights_mm.filter(h=>h<y).length
  unit.shelf_heights_mm.splice(index,0,y)
  for(const v of unit.dividers)if(v.row>index+1)v.row++
  dims()
  preview()
}
$("addShelf").onclick=()=>insertShelf(gap([unit.thickness_mm/2,...unit.shelf_heights_mm,unit.height_mm-unit.thickness_mm/2]))
$("shelves").onchange=e=>{unit.shelf_heights_mm[+e.target.dataset.level]=+e.target.value;preview()}
$("shelves").onclick=e=>{
  if(e.target.tagName!=="BUTTON")return
  const i=+e.target.dataset.level
  unit.shelf_heights_mm.splice(i,1)
  for(const v of unit.dividers)if(v.row>i+1)v.row--
  dims()
  preview()
}
$("addDivider").onclick=()=>{
  const xs=[...unit.full_height_dividers_mm,...unit.dividers.map(v=>v.x_mm)].sort((a,b)=>a-b)
  unit.full_height_dividers_mm.push(gap([0,...xs,unit.width_mm]))
  dims()
  preview()
}
function dividers(e){
  const all=[...$("dividers").children].filter(row=>!row.contains(e.target)||e.type!=="click")
  unit.dividers=[]
  unit.full_height_dividers_mm=[]
  for(const el of all){
    const row=+el.querySelector("select").value,x_mm=+el.querySelector("input").value
    if(row)unit.dividers.push({row,x_mm})
    else unit.full_height_dividers_mm.push(x_mm)
  }
  if(e.type==="click")dims()
  preview()
}
$("dividers").onchange=dividers
$("dividers").onclick=e=>{if(e.target.tagName==="BUTTON")dividers(e)}
for(const b of document.querySelectorAll("[data-view]"))b.onclick=()=>view(b.dataset.view)
$("boxes").onclick=()=>{state.show=!state.show;render()}
const zoom=f=>{state.zoom=Math.min(3,Math.max(.5,state.zoom*f));render()}
$("in").onclick=()=>zoom(1.15)
$("out").onclick=()=>zoom(1/1.15)
$("fit").onclick=()=>view(state.view)
let drag
$("stage").onpointerdown=e=>{
  drag={x:e.clientX,y:e.clientY,yaw:state.yaw,tilt:state.tilt,item:e.target.dataset.item}
  $("stage").setPointerCapture(e.pointerId)
}
$("stage").onpointermove=e=>{
  if(!drag)return
  const dx=e.clientX-drag.x,dy=e.clientY-drag.y
  if(state.view==="3d"){
    state.yaw=drag.yaw+dx*.01
    state.tilt=Math.max(-1.4,Math.min(1.4,drag.tilt+dy*.009))
    render()
  }else if(drag.item!=null){
    const rect=document.querySelector('[data-item="'+drag.item+'"]')
    rect?.setAttribute("transform",`translate(${dx},${dy})`)
  }
}
$("stage").onpointerup=e=>{
  const target=dropTarget(e)
  if(drag?.item!=null&&target)move(+drag.item,target)
  drag=null
  render()
}
$("stage").onpointercancel=()=>{drag=null;render()}
$("stage").addEventListener("wheel",e=>{e.preventDefault();zoom(e.deltaY>0?.92:1.08)},{passive:false})
new ResizeObserver(render).observe($("stage"))
function downloadYaml(){
  if(!valid)return
  // Only the portable inputs belong in the transfer file.
  const text=window.jsyaml.dump({units:[unit]},{noRefs:true,lineWidth:-1,forceQuotes:true})
  const link=document.createElement("a")
  link.href=URL.createObjectURL(new Blob([text],{type:"application/yaml"}))
  link.download="shelf_"+unit.id+".yaml"
  link.click()
  setTimeout(()=>URL.revokeObjectURL(link.href),10000)
  if(offline){
    const i=catalog.units.findIndex(v=>v.id===unit.id)
    if(i<0)catalog.units.push(structuredClone(unit))
    else catalog.units[i]=structuredClone(unit)
    dirty=isNew=false
    changeStatus("YAML exported")
  }
}
$("yaml").onclick=downloadYaml
function libraryTab(importing){
  $("gallery").hidden=importing
  $("importer").hidden=!importing
  $("browse").classList.toggle("active",!importing)
  $("upload").classList.toggle("active",importing)
}
$("browse").onclick=()=>libraryTab(false)
$("upload").onclick=()=>libraryTab(true)
$("closeLibrary").onclick=()=>$("browser").close()
$("library").onclick=()=>{
  $("gallery").replaceChildren()
  $("file").value=""
  $("importStatus").textContent=""
  for(const u of catalog.units){
    const card=document.createElement("button")
    const build=catalog.builds.find(b=>b.id===u.id)
    const record=u.plywood_only?build?.plywood:build
    card.innerHTML=(record?'<img alt="" src="/files/'+record.folder+'/image.png">':"")+
      '<span>'+escape(u.name)+'<small>'+[u.width_mm,u.height_mm,u.depth_mm].join(" × ")+' mm · '+(u.plywood_only?(u.plywood_thickness_mm??12)+" mm plywood":(u.thickness_mm??3)+" mm laser")+'</small>'+
      '<small>'+((u.shelf_heights_mm||[]).length+1)+' rows · '+(u.items||[]).length+' boxes</small></span>'
    card.onclick=()=>{
      if(dirty&&!confirm("Discard unsaved changes?"))return
      $("browser").close()
      selectUnit(u)
    }
    $("gallery").append(card)
  }
  libraryTab(false)
  $("browser").showModal()
}
$("importFile").onclick=async()=>{
  const file=$("file").files[0]
  const status=$("importStatus")
  if(!file||file.size>250000){status.textContent="Choose a YAML file up to 250 KB.";return}
  if(dirty&&!confirm("Discard unsaved changes and open the imported design?"))return
  $("importFile").disabled=$("closeLibrary").disabled=true
  $("browser").oncancel=e=>e.preventDefault()
  status.textContent=offline?"Reading YAML…":"Checking and building the design…"
  try{
    const text=await file.text()
    if(offline){
      const data=window.jsyaml.load(text,{schema:window.jsyaml.JSON_SCHEMA})
      if(!Array.isArray(data?.units)||data.units.length!==1)throw Error("Choose a file with one unit.")
      const u=window.offlinePlan(data.units[0]).unit
      const id=u.id
      let n=2
      while(catalog.units.some(v=>v.id===u.id))u.id=id.slice(0,22)+"_"+n++
      catalog.units.push(u)
      await selectUnit(u)
    }else{
      catalog=await api("upload",{yaml:text,revision:catalog.revision})
      await selectUnit(catalog.units.find(u=>u.id===catalog.selected))
    }
    $("browser").close()
  }catch(e){status.textContent=e.message}
  finally{
    $("importFile").disabled=$("closeLibrary").disabled=false
    $("browser").oncancel=null
  }
}
if(offline){
  $("save").hidden=$("download").hidden=$("offlineLink").hidden=true
  document.querySelector('[data-view="cut"]').hidden=true
  $("yaml").classList.add("primary")
  $("importFile").textContent="Open design"
  $("browse").textContent="This session"
  const localFile=location.protocol==="file:"
  document.querySelector(".brand span").textContent=localFile?"Shelf planner · Offline":"Shelf planner"
  document.title=localFile?"OOBB · Offline shelf planner":"OOBB · Shelf planner"
}

window.onbeforeunload=e=>{if(dirty){e.preventDefault();e.returnValue=true}}
try{catalog=await api("units");await selectUnit(catalog.units[0])}catch(e){notice(e.message)}

