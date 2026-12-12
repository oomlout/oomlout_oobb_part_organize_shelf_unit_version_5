"""Joint-by-joint clamp scheduling and assembly illustrations, in millimetres."""
from functools import lru_cache
import numpy as np
import trimesh
from shapely.geometry import Point
from working_plywood import placed_shape
from working_preview import render
from working_brackets import front_screws, mesh_for
from working_3mf import cosmetic


def sequence(**kwargs):
    panels=kwargs["panels"]
    nodes=kwargs["model"]["brackets"]
    records=kwargs["records"]
    # Each front hole is centred on one incident board. Fit a clamp only
    # when all the boards that slide into its channels are in the frame.
    pending={}
    for index,node in enumerate(nodes):
        shape=placed_shape(node,records[node["id"]]["bracket"])
        required=set()
        for hole in shape["circles"]:
            x=node["x"]+hole["x"]
            y=node["y"]+hole["y"]
            matches=[]
            for board in panels:
                a,b=board["origin"]
                w,h=board["length"],board["thickness"]
                if board["role"]!="shelf":
                    w,h=h,w
                if a<x<a+w and b<y<b+h:
                    matches.append(board["id"])
            if len(matches)!=1:
                raise ValueError(f"Unmatched board at junction {index+1}")
            required.add(matches[0])
        pending[index]=required
    ddict_steps=[]
    installed=set()
    def place(text,group):
        if not group:
            return
        ids=[p["id"] for p in group]
        installed.update(ids)
        ready=[i for i,required in pending.items() if required<=installed]
        for i in ready:
            pending.pop(i)
        if ready:
            text+=(" Seat and screw clamp " if len(ready)==1 else " Seat and screw clamps ")+", ".join(str(i+1) for i in ready)+"."
        ddict_steps.append(dict(text=text,ids=ids,clamp_indices=ready,
                                clamp_ids=[nodes[i]["id"] for i in ready]))
    posts=[p for p in panels if p["code"].startswith("upright")]
    place("Align the left side on the bottom cap, flush at the front.",
          [next(p for p in panels if p["code"]=="bottom"),posts[0]])
    place("Stand the remaining uprights on the marked centres. Support them square.",posts[1:])
    row_parts=[p for p in panels if p["code"].startswith(("shelf","divider"))]
    for y in sorted(set(p["origin"][1] for p in row_parts)):
        group=[p for p in row_parts if p["origin"][1]==y]
        if group[0]["role"]=="shelf":
            centre=y+group[0]["thickness"]/2
            place(f"Align the shelf centres {centre:g} mm above the base.",group)
        else:
            place(f"Stand the short dividers on the surface {y:g} mm above the base.",group)
    place("Seat the full-width top and check both diagonals.",[p for p in panels if p["code"]=="top"])
    if pending or installed!={p["id"] for p in panels}:
        raise ValueError("Incomplete shelf assembly sequence.")
    return ddict_steps


def installed_parts(node,part,mesh=None):
    if mesh is None:
        mesh=mesh_for(part=part)
    angle=np.deg2rad(node["rotation"])
    c,s=np.cos(angle),np.sin(angle)
    turn=np.array([[c,-s,0],[s,c,0],[0,0,1]])
    yield dict(triangles=mesh.triangles@turn.T+[node["x"],node["y"],-part["thickness"]],closed=True)
    for h in placed_shape(node,dict(part,circles=front_screws(part)))["circles"]:
        xy=[node["x"]+h["x"],node["y"]+h["y"]]
        outline=list(Point(0,0).buffer(7,quad_segs=8).exterior.coords)[:-1]
        yield dict(role="bracket",origin=xy,thickness=5.2,rear_mm=-4,
                   outline=outline,holes=[],circles=[],colour="#FEC600")
    if node["edge_entry"]:
        direction={"left":(1,0,0),"right":(-1,0,0),"bottom":(0,1,0),"top":(0,-1,0)}[node["edge_entry"]]
        origin=np.array([node["x"],node["y"],part["edge_hole"]["depth_mm"]])
        origin-=np.array(direction)*(part["stock_mm"]/2+1.6)
        cyl=trimesh.creation.cylinder(radius=7,height=5.2,sections=20)
        rot=trimesh.geometry.align_vectors([0,0,1],direction)[:3,:3]
        yield dict(triangles=cyl.triangles@rot.T+origin-np.array(direction)*2.6,colour="#FEC600")


@lru_cache(maxsize=16)
def screw_mesh(length):
    # Illustrative screw, including the tip, raised threads and driver recess.
    points=[(0,-3.5),(3.9,-3.5),(5,-2.6),(5,-.35),(4.7,0),(2,0)]
    if length:
        for z in range(1,int(length)-3,2):
            points.extend(((2,z),(2.95,z+.6),(2,z+1.35)))
        points.append((0,length))
    else:
        points.append((0,0))
    return trimesh.creation.revolve(points,sections=14)


def screw(seat,direction,length,travel):
    axis=np.array(direction)
    turn=trimesh.geometry.align_vectors([0,0,1],axis)[:3,:3]
    base=np.array(seat)-axis*travel
    # Scale the illustrative screw to a 3.5 mm wood screw and 7 mm head.
    def scaled(mesh):
        return (mesh.triangles*np.array([.7,.7,1]))@turn.T+base
    yield dict(triangles=scaled(screw_mesh(length)),colour="#ABB5C0")
    for dx,dy in ((5,1.2),(1.2,5)):
        drive=trimesh.creation.box(extents=(dx,dy,.15))
        drive.apply_translation([0,0,-3.53])
        yield dict(triangles=scaled(drive),colour="#161D26")


def closeup(**kwargs):
    folder=kwargs["folder"]
    part=kwargs["part"]
    path=kwargs.get("path")
    state=kwargs["state"]
    t=part["stock_mm"]
    radius=t/2
    ddict_parts=[]
    depth=66 if state=="guide" else 42
    def board(x0,x1,y0,y1):
        m=trimesh.creation.box(extents=(x1-x0,y1-y0,depth))
        m.apply_translation([(x0+x1)/2,(y0+y1)/2,depth/2])
        ddict_parts.append(dict(triangles=m.triangles,colour="#DEB47D"))
    kind=part["kind"]
    if kind=="corner_l_mirror":
        board(-radius,radius,-radius,53)
        board(radius,53,-radius,radius)
    else:
        board(-53 if kind in ("tee_t","cross") else -radius,53,-radius,radius)
        board(-radius,radius,radius,53)
        if kind=="cross":
            board(-radius,radius,-53,-radius)
    clamp=trimesh.load_mesh(folder/"3dpr.stl")
    clamp.apply_translation([0,0,-part["thickness"]])
    ddict_parts.append(dict(triangles=clamp.triangles))
    edge=part["edge_hole"]
    def hardware(seat,axis,kind,driving):
        direction=np.array(axis)
        rot=trimesh.geometry.align_vectors([0,0,1],direction)[:3,:3]
        def yellow(name,origin,orientation):
            ddict_parts.append(dict(triangles=cosmetic(name).triangles@orientation.T+origin,colour="#FEC600"))
        if state=="done":
            yellow("cap",seat-direction*5.2,rot)
        else:
            if kind=="edge_seat":
                yellow(kind,seat,trimesh.geometry.align_vectors([0,0,1],-direction)[:3,:3])
            else:
                yellow(kind,seat-direction*4.2,rot)
            ddict_parts.extend(screw(seat-direction*.7,axis,t+18 if kind=="edge_seat" else 18,
                                     (t+12 if kind=="edge_seat" else 13) if driving else 0))
    if state=="guide":
        import working_guide
        guide=working_guide.mesh_for(spec=working_guide.specification(stock_mm=t))
        ddict_parts.append(dict(triangles=guide.triangles,colour="#373B3F"))
    elif state!="fit":
        for hole in front_screws(part):
            hardware((hole["x"],hole["y"],-4),(0,0,1),"front_seat",state=="front")
    if edge and state in ("edge","done"):
        entry=edge["offset_mm"]-edge["wall_mm"]/2
        seat,axis=((entry,0,edge["depth_mm"]),(1,0,0)) if edge["axis"]=="x" else ((0,entry,edge["depth_mm"]),(0,1,0))
        hardware(seat,axis,"edge_seat",state=="edge")
    image=render(panels=ddict_parts,size=620,camera=(52,-51) if state=="guide" else (30,-34))
    if path is not None:
        image.save(path)
    return image
