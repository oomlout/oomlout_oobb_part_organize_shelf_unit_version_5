import * as T from "./vendor/three.module.min.js"

export const colours = ["#d49b68","#91b7cf","#e1b964","#b69cbd","#84b8a2","#cb8875","#9ea9c2"]
export const tone = i => colours[i%colours.length]
const vec = (x,y,z) => new T.Vector3(x,y,z)
const scene = new T.Scene(), camera = new T.OrthographicCamera(-1,1,1,-1,.1,40000)
const model = new T.Group(), boxes = new T.Group()
const sky = new T.HemisphereLight(0xffffff,0xc7dfeb,1.82)
const sun = new T.DirectionalLight(0xfff8eb,2.05)
sun.position.set(1,2,3)
scene.add(model,boxes,sky,sun)
let renderer, size, centre, extents

function mesh(parent, geometry, colour, pos, opacity=1) {
  const mat = new T.MeshStandardMaterial({color:colour,roughness:.55,metalness:0,
    transparent:opacity!==1,opacity,side:T.DoubleSide})
  const m = new T.Mesh(geometry,mat)
  m.position.copy(pos)
  parent.add(m)
  return m
}
function solid(parent, dims, pos, colour) {
  return mesh(parent,new T.BoxGeometry(...dims),colour,vec(...pos))
}
function bolt(x,y,z,length,sign) {
  // The shaft, socket head and centred hex nut share the T-slot axis.
  function turned(radius,len,offset,segments,colour) {
    const part=mesh(model,new T.CylinderGeometry(radius,radius,len,segments),colour,vec(x+sign*offset,y,z))
    part.rotation.z=Math.PI/2
    part.material.metalness=.22
    part.material.roughness=.35
    return part
  }
  turned(3,length,length/2,24,"#a2acaf")
  turned(5,6,-3,36,"#c0c8cc")
  turned(2.9,.1,-6,6,"#30383c")
  turned(10/Math.sqrt(3),5,length-5.8,6,"#b5c1c6")
}
function panel(p) {
  const path = pts=>pts.map(([u,v])=>new T.Vector2(u,v))
  const s = new T.Shape(path(p.outline))
  for(const hole of p.holes) s.holes.push(new T.Path(path(hole)))
  for(const c of p.circles) {
    const hole = new T.Path()
    hole.absarc(c.x,c.y,c.r,0,Math.PI*2,true)
    s.holes.push(hole)
  }
  const g = new T.ExtrudeGeometry(s,{depth:p.thickness,bevelEnabled:false,curveSegments:20})
  const [x,y] = p.origin
  // Front is Z=0, back is negative Z.
  if(p.role==="shelf") g.rotateX(-Math.PI/2)
  else g.applyMatrix4(new T.Matrix4().set(0,0,1,0,1,0,0,0,0,-1,0,0,0,0,0,1))
  const m = mesh(model,g,p.plywood?"#dbb581":p.role==="divider" ? "#202325":"#00b1b7",vec(x,y,0))
  const line = new T.LineSegments(new T.EdgesGeometry(g,25),
    new T.LineBasicMaterial({color:0x113a40,transparent:true,opacity:.32}))
  m.add(line)
}
export function init(plan) {
  if(!renderer) {
    renderer = new T.WebGLRenderer({antialias:true,alpha:true})
    renderer.setPixelRatio(Math.min(2,window.devicePixelRatio||1))
    document.querySelector("#canvas").append(renderer.domElement)
  }
  for(const group of [model,boxes]){
    group.traverse(m=>{m.geometry?.dispose();m.material?.dispose()})
    group.clear()
  }
  const {width_mm:w,height_mm:h,depth_mm:d}=plan.unit
  centre = vec(w/2,h/2,-d/2)
  extents = new T.Box3(vec(0,0,-d),vec(w,h,0))
  size = Math.max(w,h,d)
  for(const p of plan.panels) panel(p)
  const clipGeometry=new Map()
  if(plan.plywood)for(const node of plan.brackets){
    const p=plan.shapes[node.variant||node.kind]
    if(p.geometry){
      if(!clipGeometry.has(p)){
        const decode=raw=>Uint8Array.from(atob(raw),v=>v.charCodeAt(0)).buffer
        const g=new T.BufferGeometry()
        g.setAttribute("position",new T.BufferAttribute(new Float32Array(decode(p.geometry.vertices)),3))
        g.setIndex(new T.BufferAttribute(new Uint16Array(decode(p.geometry.faces)),1))
        const flat=g.toNonIndexed()
        flat.computeVertexNormals()
        clipGeometry.set(p,flat)
      }
      mesh(model,clipGeometry.get(p),"#00b1b7",vec(node.x,node.y,0)).rotation.z=node.rotation*Math.PI/180
      continue
    }
    const s=new T.Shape(p.outline.map(([x,y])=>new T.Vector2(x,y)))
    for(const c of p.circles){
      const path=new T.Path()
      path.absarc(c.x,c.y,c.r,0,Math.PI*2,true)
      s.holes.push(path)
    }
    const g=new T.ExtrudeGeometry(s,{depth:4,bevelEnabled:false,curveSegments:16})
    const m=mesh(model,g,"#00b1b7",vec(node.x,node.y,0))
    m.rotation.z=node.rotation*Math.PI/180
    for(const a of p.guides){
      const h=p.edge_hole
      if(h){
        const side=h.axis==="x"?0:1
        const lo=h.offset_mm-h.wall_mm/2,hi=lo+h.wall_mm
        const end=Math.max(...a.outline.map(q=>q[1-side]))
        if(a.outline.some(q=>Math.abs(q[side]-lo)<.001)&&end>0){
          const start=Math.min(...a.outline.map(q=>q[1-side]))
          const wall=new T.Shape()
          wall.moveTo(start,0);wall.lineTo(end,0);wall.lineTo(end,a.depth);wall.lineTo(start,a.depth);wall.closePath()
          const hole=new T.Path()
          hole.absarc(0,h.depth_mm,h.diameter_mm/2,0,2*Math.PI,true)
          wall.holes.push(hole)
          const g=new T.ExtrudeGeometry(wall,{depth:h.wall_mm,bevelEnabled:false,curveSegments:24})
          g.rotateX(-Math.PI/2)
          if(side===0){g.rotateZ(Math.PI/2);g.translate(hi,0,0)}
          else g.translate(0,lo,0)
          mesh(m,g,"#00b1b7",vec(0,0,0))
          if(node.kind==="corner_l"){
            const extent=Math.max(...a.outline.map(q=>q[side]))
            const tail=new T.BoxGeometry(h.wall_mm,extent-hi,a.depth)
            if(side===0)tail.rotateZ(Math.PI/2)
            mesh(m,tail,"#00b1b7",side===0?vec((extent+hi)/2,h.offset_mm,-a.depth/2):vec(h.offset_mm,(extent+hi)/2,-a.depth/2))
          }
          continue
        }
      }
      const wall=new T.Shape(a.outline.map(([x,y])=>new T.Vector2(x,y)))
      const solidWall=new T.ExtrudeGeometry(wall,{depth:a.depth,bevelEnabled:false})
      mesh(m,solidWall,"#00b1b7",vec(0,0,-a.depth))
    }
  }
  if(plan.bolt_count)for(const y of plan.levels.slice(1,-1)){
    bolt(0,y,-d/2,plan.bolt_length_mm,1)
    bolt(w,y,-d/2,plan.bolt_length_mm,-1)
  }
  for(const p of plan.placed){
    const item = plan.unit.items[p.index]
    const bw=item.width_mm,bh=item.height_mm,bd=item.depth_mm
    const x=p.x+bw/2,y=p.y+bh/2,z=-p.z-bd/2
    solid(boxes,[bw,bh,bd],[x,y,z],tone(p.index))
    // Satin label and lid edge distinguish the planned volumes from sheet stock.
    solid(boxes,[bw*.95,bh*.018,.15],[x,p.y+bh*.88,-p.z+.1],"#584e45").material.opacity=.26
    const labelW=Math.min(bw*.56,bh*.86), labelH=labelW*.44
    solid(boxes,[labelW,labelH,.18],[x,y,-p.z+.15],"#fffcf3")
    for(let i=0;i<2;i++) solid(boxes,[labelW*(i?.4:.68),labelH*.09,.15],
       [x-(i?.12:0)*labelW,y+labelH*(i?-.13:.13),-p.z+.28],"#7a7f7c")
  }
}
function corners(bounds) {
  const a=[]
  for(const x of [bounds.min.x,bounds.max.x])
    for(const y of [bounds.min.y,bounds.max.y])
      for(const z of [bounds.min.z,bounds.max.z]) a.push(vec(x,y,z))
  return a
}
export function draw({width,height,yaw,tilt,zoom,show}) {
  const axis=vec(Math.sin(yaw)*Math.cos(tilt),Math.sin(tilt),Math.cos(yaw)*Math.cos(tilt))
  camera.position.copy(centre).addScaledVector(axis,size*4)
  camera.lookAt(centre)
  camera.updateMatrixWorld()
  const pts=corners(extents).map(v=>v.applyMatrix4(camera.matrixWorldInverse))
  const bounds=new T.Box3().setFromPoints(pts).getSize(vec())
  const scale=Math.min((width-92)/bounds.x,(height-82)/bounds.y)*zoom
  camera.right=width/(2*scale);camera.left=-camera.right
  camera.top=height/(2*scale);camera.bottom=-camera.top
  camera.updateProjectionMatrix()
  boxes.visible=show
  renderer.setSize(width,height,false)
  renderer.render(scene,camera)
  return (x,y,z)=>{
    const v=vec(x,y,z).project(camera)
    return [(v.x+1)*width/2,(1-v.y)*height/2]
  }
}
