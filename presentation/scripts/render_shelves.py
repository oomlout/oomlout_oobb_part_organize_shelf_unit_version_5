"""Blender Cycles studio portrait. Geometry from the current OOBB cut lists and STLs."""
import csv
import json
import math
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector, Euler

options=json.loads(Path(sys.argv[-1]).read_text(encoding="utf-8"))
parts=Path(options["root"])/"parts"
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine="CYCLES"
scene.cycles.samples=options["samples"]
scene.cycles.use_denoising=True
scene.cycles.max_bounces=7
scene.cycles.diffuse_bounces=4
scene.cycles.adaptive_threshold=.012
prefs=bpy.context.preferences.addons["cycles"].preferences
for backend in ("OPTIX","CUDA","HIP","METAL"):
    try:
        prefs.compute_device_type=backend
        prefs.refresh_devices()
        if any(d.type==backend for d in prefs.devices):
            for d in prefs.devices:
                d.use=d.type==backend
            scene.cycles.device="GPU"
            break
    except (TypeError,RuntimeError):
        pass
scene.render.resolution_x=options["width_px"]
scene.render.resolution_y=options["height_px"]
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="JPEG"
scene.render.image_settings.quality=98
scene.render.filepath=options["target"]
scene.view_settings.view_transform="AgX"
scene.view_settings.look="AgX - Medium High Contrast"
scene.view_settings.exposure=0
scene.world=bpy.data.worlds.new("Studio")
scene.world.color=(.22,.24,.28)
pi=math.pi
rng=random.Random(833)
def v(p):
    return Vector(p)*.001

def color(hexcode):
    def linear(n):
        a=int(n,16)/255
        return ((a+.055)/1.055)**2.4 if a>.04045 else a/12.92
    return tuple(linear(hexcode[i:i+2]) for i in (1,3,5))+(1,)

def mat(name,tint,rough=.43,metal=0):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value=color(tint)
    bs.inputs["Roughness"].default_value=rough
    bs.inputs["Metallic"].default_value=metal
    return m

def timber(vertical,edge):
    m=mat("Birch plies" if edge else "Birch veneer","#DCA967",.48)
    nodes=m.node_tree.nodes
    link=m.node_tree.links.new
    def node(k):
        return nodes.new("ShaderNode"+k)
    tex=node("TexCoord")
    scale=node("VectorMath")
    scale.operation="MULTIPLY"
    link(tex.outputs["Generated"],scale.inputs[0])
    grain=node("TexNoise")
    grain.inputs["Scale"].default_value=1
    grain.inputs["Detail"].default_value=4
    grain.inputs["Distortion"].default_value=.7
    scale.inputs[1].default_value=(90,35,3) if vertical else (3,35,90)
    link(scale.outputs[0],grain.inputs["Vector"])
    ramp=node("ValToRGB")
    bands=ramp.color_ramp.elements
    bands[0].position=.23
    bands[0].color=color("#B87E4A")
    bands[1].position=.72
    bands[1].color=color("#FFDBA1")
    if edge:
        layers=node("TexWave")
        layers.bands_direction="X" if vertical else "Z"
        layers.inputs["Scale"].default_value=1.06
        link(tex.outputs["Generated"],layers.inputs["Vector"])
        link(layers.outputs["Fac"],ramp.inputs["Fac"])
        bands[0].color=color("#A76836")
    else:
        link(grain.outputs["Fac"],ramp.inputs["Fac"])
    bs=nodes.get("Principled BSDF")
    link(ramp.outputs[0],bs.inputs["Base Color"])
    bump=node("Bump")
    bump.inputs["Strength"].default_value=.16
    bump.inputs["Distance"].default_value=.00025
    link(grain.outputs["Fac"],bump.inputs["Height"])
    link(bump.outputs[0],bs.inputs["Normal"])
    return m

wood=[timber(i,False) for i in (False,True)]
plies=[timber(i,True) for i in (False,True)]
teal=mat("OOBB teal",options["teal"],.4)
ink=mat("Satin black",options["black"],.42)
gold=mat("Sunflower",options["yellow"])
steel=mat("Nickel","#A7ADAD",.26,.85)
brass=mat("Antique brass","#CE954D",.32,.68)
white=mat("Warm white","#F7F4EB",.78)
paper=mat("Ivory paper","#F2E3C9",.69)
card=mat("Kraft","#BC8355",.68)
rust=mat("Clay","#B74E32",.48)
ocean=mat("Deep petrol","#165161",.56)
navy=mat("Book cloth","#25354B",.58)
sage=mat("Eucalyptus","#709382",.62)
linen=mat("Linen","#D3BFA2",.64)
felt=mat("Slate","#39474F",.7)
mint=mat("Sea glass","#91CEC6",.36)
leafgreen=[mat("Foliage",c,.48) for c in ("#2B673E","#4C8345","#699247","#225336")]

def mesh(name,points,faces,material,pos):
    data=bpy.data.meshes.new(name)
    data.from_pydata(points,[],faces)
    data.update()
    ob=bpy.data.objects.new(name,data)
    scene.collection.objects.link(ob)
    ob.location=v(pos)
    data.materials.append(material)
    return ob

def finish(ob,radius):
    if radius:
        mod=ob.modifiers.new("Soft edge","BEVEL")
        mod.width=radius*.001
        mod.segments=3
        mod.harden_normals=True
        ob.modifiers.new("Normals","WEIGHTED_NORMAL")
    return ob

def box(pos,size,material,bevel=1,name="Studio prop"):
    x,y,z=v(size)*.5
    points=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    faces=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    return finish(mesh(name,points,faces,material,pos),min(bevel,min(size)*.45))

def cylinder(pos,r,h,material,bevel=1,front=False,n=48,top=None):
    points=[]
    faces=[]
    for z,rad in ((-h/2,r),(h/2,r if top is None else top)):
        for i in range(n):
            a=2*pi*i/n
            points.append(v((rad*math.cos(a),rad*math.sin(a),z)))
    for i in range(n):
        j=(i+1)%n
        faces.append((i,j,n+j,n+i))
    faces.extend((tuple(reversed(range(n))),tuple(range(n,2*n))))
    ob=mesh("Turned detail",points,faces,material,pos)
    for face in ob.data.polygons[:-2]:
        face.use_smooth=True
    if front:
        ob.rotation_euler.x=pi/2
    return finish(ob,bevel)

def label(pos,text,size,material):
    curve=bpy.data.curves.new(text,"FONT")
    curve.body=text
    curve.align_x="CENTER"
    curve.align_y="CENTER"
    curve.size=size*.001
    curve.extrude=.00012
    ob=bpy.data.objects.new(text,curve)
    scene.collection.objects.link(ob)
    ob.location=v(pos)
    ob.rotation_euler.x=pi/2
    curve.materials.append(material)
    return ob

def assembly(key,pos):
    x,y,z=pos
    kit=parts/options[key]
    with (kit/(options[key+"_prefix"]+"cut_list.csv")).open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            length,depth,t,u,h=(float(row[k+"_mm"]) for k in ("length","depth","thickness","x","y"))
            vertical=row["panel"].startswith(("upright","divider"))
            w,b=(t,length) if vertical else (length,t)
            p=box((x+u+w/2,y+depth/2,z+h+b/2),(w,depth,b),wood[vertical],.65,row["panel"])
            p.data.materials.append(plies[vertical])
            for face in p.data.polygons:
                if abs(face.normal[0 if vertical else 2])<.5:
                    face.material_index=1
    for joint in options[key+"_nodes"]:
        a=math.radians(joint["rotation"])
        cx=x+joint["x"]
        cz=z+joint["y"]
        bpy.ops.wm.stl_import(filepath=str(parts/joint["id"]/"3dpr.stl"))
        ob=bpy.context.selected_objects[0]
        ob.name=joint["kind"]
        # The STL is in plate coordinates, with its guides along +Z.
        for point in ob.data.vertices:
            u,h,d=point.co
            point.co=v((u*math.cos(a)-h*math.sin(a),d-4,u*math.sin(a)+h*math.cos(a)))
        ob.data.flip_normals()
        ob.data.update()
        ob.location=v((cx,y,cz))
        ob.data.materials.clear()
        ob.data.materials.append(teal)
        finish(ob,.14)
        for hole in joint["holes"]:
            u,h=hole["x"],hole["y"]
            sx=cx+u*math.cos(a)-h*math.sin(a)
            sz=cz+u*math.sin(a)+h*math.cos(a)
            cylinder((sx,y-6.6,sz),7,5.2,gold,.35,True)
        if joint["edge_entry"]:
            dx,dz={"bottom":(0,-1),"top":(0,1),"left":(-1,0),"right":(1,0)}[joint["edge_entry"]]
            lid=cylinder((cx+dx*(t/2+4.2),y+7.5,cz+dz*(t/2+4.2)),7,5.2,gold,.35)
            if dx:
                lid.rotation_euler.y=pi/2

def storage(x,y,z,w,d,h,body,tag,handle=True):
    box((x,y+d/2,z+h*.48),(w,d,h*.96),body,6)
    box((x,y+d/2,z+h-16),(w+8,d+7,32),body,4)
    box((x,y+d/2,z+h-34),(w-1,d-1,4),ink,1)
    if handle:
        box((x,y-2,z+h*.68),(w*.32,8,38),body,4)
        box((x,y-7,z+h*.68),(w*.32-10,3,27),ink,1.4)
    height=z+h*.4
    box((x,y-2,height),(154,6,60),brass,3)
    box((x,y-5.3,height),(134,1,44),white,0)
    label((x,y-6.2,height),tag,17,ink)
    for u in (-72,72):
        cylinder((x+u,y-5.5,height),2,2,steel,.4,True,12)

def book(x,y,z,w,d,h,tone,flat=False):
    a,b=(h,w) if flat else (w,h)
    box((x+a/2,y+d/2+4,z+b/2),(a-5,d-10,b-5),paper,1.6)
    for side in (1.5,b-1.5) if flat else (1.5,a-1.5):
        if flat:
            box((x+a/2,y+d/2,z+side),(a,d,3),tone,.7)
        else:
            box((x+side,y+d/2,z+b/2),(3,d,b),tone,.7)
    box((x+a/2,y+4,z+b/2),(a,9,b),tone,3)
    for pct in (.08,.104,.88):
        point=(x+a*pct,y-.75,z+b/2) if flat else (x+a/2,y-.75,z+b*pct)
        box(point,(2,1,b*.88) if flat else (a*.88,1,2),brass if tone!=paper else ink,.2)
    if flat:
        box((x+a*.47,y-1,z+b/2),(a*.32,1,5),paper,.3)
    else:
        box((x+a*.5,y-1,z+b*.68),(a*.48,1,6),paper,.3)
        box((x+a*.5,y-1,z+b*.62),(a*.48,1,2),paper,.3)


def stem(coords,radius,material):
    curve=bpy.data.curves.new("Stem","CURVE")
    curve.dimensions="3D"
    curve.bevel_depth=radius*.001
    curve.bevel_resolution=2
    line=curve.splines.new("POLY")
    line.points.add(len(coords)-1)
    for knot,point in zip(line.points,coords):
        knot.co=(*v(point),1)
    ob=bpy.data.objects.new("Stem",curve)
    scene.collection.objects.link(ob)
    curve.materials.append(material)

def plant(x,y,z):
    cylinder((x,y,z+75),72,150,white,4,False,96,97)
    cylinder((x,y,z+147),91,4,ink,1)
    for i in range(52):
        a=i*pi/26
        ob=cylinder((x+84*math.cos(a),y+84*math.sin(a),z+76),4,139,white,1,False,10)
        ob.rotation_euler=Euler((0,.165,a))
    for j in range(36):
        phi=j*2.4
        e=Vector((math.cos(phi),math.sin(phi),0))
        n=Vector((-e.y,e.x,0))
        height=150+rng.uniform(40,96)+j*4
        reach=rng.uniform(95,163)*(1-j*.016)
        leaf_width=rng.uniform(28,48)
        base=Vector((x,y,z))
        up=Vector((0,0,1))
        def path(t):
            return base+e*(reach*(.1+.9*t))+up*(145+(height-145)*math.sin(t*1.98)-58*t**4)
        stem([path(i/16) for i in range(16)],1.7,leafgreen[0])
        points=[]
        faces=[]
        for i in range(15):
            f=i/14
            centre=path(.33+.67*f)
            w=leaf_width*math.sin(f*pi)**.72
            for j2 in range(5):
                q=j2/2-1
                points.append(v(centre+n*w*q+up*w*(q*q*.39+q*.16)))
                if j2 and i:
                    t=len(points)-1
                    faces.append((t-6,t-5,t,t-1))
        obj=mesh("Leaf",points,faces,rng.choice(leafgreen),(0,0,0))
        for face in obj.data.polygons:
            face.use_smooth=True

def bins(x,y,z):
    for i,tone in enumerate((felt,ocean,linen)):
        xx=x+62+i*117
        box((xx,y+69,z+39),(92,92,52),tone,3)
        box((xx,y+22,z+42),(38,3,11),ink,1)
        box((xx,y+20,z+42),(23,2,4),white,.4)
    for i,c in enumerate((ocean,gold,white)):
        cylinder((x+64,y+65,z+104+i*18),40,16,c,.9)
    for i,c in enumerate((white,teal,card,rust)):
        box((x+180,y+68,z+103+i*13),(86,91,11),c,1.3)
    for i in range(4):
        for j in range(2):
            cylinder((x+264+21*i,y+70,z+112+21*j),10,88,(ink,teal,gold,navy)[i],1,True)
            cylinder((x+264+21*i,y+25,z+112+21*j),7,4,steel,.5,True)

# Left plinth brings the small kit up to viewing height without changing scale.
box((0,0,-35),(200000,200000,70),white,0,"Studio floor")
box((-384,-103,275),(525,416,550),white,5,"Plinth")
assembly("small",(-572,-230,551.7))
bins(-572,-230,551.7)
assembly("large",(0,0,1.7))
storage(258,25,13.7,456,316,340,card,"01   /   ARCHIVE")
storage(861,25,13.7,646,326,440,felt,"02   /   STOCK")
storage(258,36,622.7,296,296,300,ocean,"03   /   PARTS")
for i,c in enumerate((paper,rust,linen)):
    book(123+i*7,48,922.7+34*i,34,199,276-i*14,c,True)
u=550
for i,c in enumerate((navy,linen,sage,paper,rust,ocean,navy,card)):
    w=[45,32,51,57,38,52,32,42][i]
    h=[356,340,398,398,309,368,403,350][i]
    book(u,46+rng.uniform(0,24),622.7,w,243,h,c)
    u+=w+2
plant(1055,168,622.7)
# The top organiser uses the same extruded outlines as the laser DXFs.
lx,ly,lz=110,54,1244.2
for panel in options["laser_panels"]:
    ob=mesh(panel["name"],[v(p) for p in panel["vertices"]],panel["faces"],
            ink if panel["role"]=="divider" else teal,(lx,ly,lz))
    finish(ob,.15)
for level in options["bolt_levels"]:
    for x,sign in ((lx,1),(lx+300,-1)):
        for offset,radius,length,segments in ((-2,5.5,4,32),(15,3,30,24),(24.3,5.6,5,6)):
            cylinder((x+sign*offset,ly+75,lz+level),radius,length,steel,.2,False,segments).rotation_euler.y=pi/2
for i,cell in enumerate(options["cells"]):
    if i==0:
        continue
    w=cell["w"]*.91
    h=cell["h"]*.78
    x=lx+cell["x"]+cell["w"]/2
    z=lz+cell["y"]+h/2
    box((x,ly+66,z),(w,114,h),(paper,navy,rust,white,ocean,linen,card)[i%7],2)
    box((x,ly+8,z),(w*.46,2,10),ink,.5)
    box((x,ly+6,z),(w*.36,2,5),paper,.5)
for i,c in enumerate((navy,linen,sage)):
    book(540+i*12,50,1244.2+32*i,32,213,305-i*9,c,True)
cylinder((1020,179,1244.2+59),71,118,rust,6,False,72,85)
cylinder((1020,179,1362.5),78,2,ink,1)
for i in range(13):
    a=i*2.4
    r=42*math.sqrt(i/13)
    h=rng.uniform(146,214)
    ob=cylinder((1020+math.cos(a)*r,179+math.sin(a)*r,1310+h/2),6,h,(ink,card,gold,ocean)[i%4],.8,False,6)
    ob.rotation_euler=Euler((0,r*.004,a))
    tip=cylinder(ob.location*1000+ob.rotation_euler.to_matrix()@Vector((0,0,h/2+10)),6,20,paper,.1,False,12,.6)
    tip.rotation_euler=ob.rotation_euler

def softbox(pos,power,size,tone):
    light=bpy.data.lights.new("Softbox","AREA")
    light.energy=power
    light.shape="DISK"
    light.size=size
    light.color=tone
    ob=bpy.data.objects.new("Softbox",light)
    scene.collection.objects.link(ob)
    ob.location=Vector(pos)
    ob.rotation_euler=(Vector((.4,.1,.64))-ob.location).to_track_quat("-Z","Y").to_euler()
softbox((-2.35,-2.7,3.65),415,2.0,(1,.96,.91))
softbox((3.3,-1.4,2.0),135,2.8,(.85,.94,1))
softbox((.3,2.5,3.4),510,2.5,(1,.97,.91))
target=v((288,85,720))
angle=math.radians(options["camera_azimuth"])
elev=math.radians(options["camera_elevation"])
camera=bpy.data.cameras.new("Orthographic studio")
camera.type="ORTHO"
camera.ortho_scale=options["frame_width_mm"]*.001
ob=bpy.data.objects.new("Camera",camera)
scene.collection.objects.link(ob)
ob.location=target+Vector((math.sin(angle)*math.cos(elev),-math.cos(angle)*math.cos(elev),math.sin(elev)))*6
ob.rotation_euler=(target-ob.location).to_track_quat("-Z","Y").to_euler()
scene.camera=ob
bpy.ops.render.render(write_still=True)
