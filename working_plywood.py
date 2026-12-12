"""Butt-jointed rectangular stock, continuous uprights and a front plate at every node."""
from collections import Counter
from pathlib import Path
import csv
import json
import shutil

from shapely import Polygon
from shapely.affinity import rotate
import yaml

import working_brackets as brackets
import working_3mf
from working_layout import layout, laser_only, GUIDE_WALL, GUIDE_CLEARANCE, GUIDE_DEPTH
from working_dxf import arrange, publish
from working_preview import render


def board(**kwargs):
    role = kwargs["role"]
    length = kwargs["length"]
    depth = kwargs["depth"]
    thickness = kwargs["thickness"]
    origin = kwargs["origin"]
    code = kwargs["code"]
    return dict(code=code, role=role, length=length, depth=depth, thickness=thickness, origin=origin,
                outline=[[0,0],[length,0],[length,depth],[0,depth]], holes=[], circles=[],
                cap=True, plywood=True)


def design(**kwargs):
    plan = layout(unit=kwargs["unit"], plywood=True)
    unit, levels = plan["unit"], plan["levels"]
    t = unit["plywood_thickness_mm"]
    w, h, d = (unit[a+"_mm"] for a in ("width","height","depth"))
    full = unit["full_height_dividers_mm"]
    posts = [t/2, *full, w-t/2]
    ddict_panels = []
    ddict_nodes = []
    common = dict(depth=d, thickness=t)
    for i, y in enumerate(levels):
        if i in (0, len(levels)-1):
            ddict_panels.append(board(**common, code="bottom" if i==0 else "top", role="shelf",
                                      origin=[0,y-t/2], length=w))
        else:
            for col, (a,b) in enumerate(zip(posts,posts[1:]),1):
                ddict_panels.append(board(**common, code=f"shelf_{i:02}_{col:02}", role="shelf",
                                          origin=[a+t/2,y-t/2], length=b-a-t))
    for i, x in enumerate(posts):
        role = "side" if i in (0,len(posts)-1) else "divider"
        ddict_panels.append(board(**common, code=f"upright_{i+1:02}", role=role,
                                  origin=[x-t/2,t], length=h-2*t))
    rows = {}
    for i in range(1, len(levels)):
        rows[i] = set(posts)
    for i, v in enumerate(unit["dividers"],1):
        x, row = v["x_mm"], v["row"]
        a,b = levels[row-1:row+1]
        rows[row].add(x)
        ddict_panels.append(board(**common,code=f"divider_{i:02}",role="divider",
                                  origin=[x-t/2,a+t/2],length=b-a-t))
    # Every incident run gets one fixing. Two opposite partial uprights
    # meeting at the same point turn two T plates into one cross.
    long=unit["long_clamps"]
    radius=kwargs.get("edge_radius_mm",brackets.EDGE_RADIUS)
    shapes = {kind:brackets.bracket(kind=kind,plywood_thickness_mm=t,long_clamps=long,edge_radius_mm=radius)
              for kind in (brackets.LONG_TYPES if unit["long_clamps"] else brackets.TYPES)}
    previous = {}
    gap = t+2*GUIDE_WALL+GUIDE_CLEARANCE+1
    for i, y in enumerate(levels):
        above, below = rows.get(i+1,set()), rows.get(i,set())
        xs = sorted(above | below)
        for j, x in enumerate(xs):
            directions = (j<len(xs)-1, x in above, j>0, x in below)
            kind = {2:"corner_l",3:"tee_t",4:"cross"}[sum(directions)]
            turn = 0 if kind=="cross" else next(r for r in range(4) if directions[r] and not directions[r-1])
            variant="corner_l_mirror" if kind=="corner_l" and turn%2 and unit["long_clamps"] else kind
            # Measure the two arms meeting along each board after rotation.
            offsets=[0]*4
            for k,hole in enumerate(shapes[variant]["circles"]):
                offsets[(k+turn)%4]=abs(hole["x"])+abs(hole["y"])
            if j and x-xs[j-1]<right+gap+offsets[2]:
                raise ValueError(f"These plywood junctions need {right+gap+offsets[2]:g} mm horizontal spacing.")
            if offsets[3] and x in previous:
                lower,up=previous[x]
                if y-lower<up+gap+offsets[3]:
                    raise ValueError(f"These plywood junctions need {up+gap+offsets[3]:g} mm vertical spacing.")
            right=offsets[0]
            previous[x]=(y,offsets[1])
            edge=shapes[variant]["edge_hole"]
            entry=""
            if edge:
                entry=("left","bottom","right","top")[(turn+int(edge["axis"]=="y"))%4]
            ddict_nodes.append(dict(kind=kind,variant=variant,grip_mm=GUIDE_DEPTH,long_clamps=long,edge_entry=entry,x=x,y=y,rotation=90*turn))
    plan.update(panels=ddict_panels,brackets=ddict_nodes,shapes=shapes,
                bolt_length_mm=0,bolt_count=0,plywood=True)
    return plan


def placed_shape(node, part):
    angle = node["rotation"]
    body = rotate(Polygon(part["outline"]),angle,origin=(0,0))
    holes = []
    for c in part["circles"]:
        x,y = c["x"],c["y"]
        for _ in range(angle//90):
            x,y = -y,x
        holes.append(dict(x=x,y=y,r=c["r"]))
    return dict(part,origin=[node["x"],node["y"]],circles=holes,
                outline=[list(p) for p in list(body.exterior.coords)[:-1]])


def guides(node, part):
    for g in part["guides"]:
        rotated = rotate(Polygon(g["outline"]),node["rotation"],origin=(0,0))
        yield dict(role="bracket",origin=[node["x"],node["y"]],thickness=g["depth"],
                   rear_mm=g["depth"],outline=[list(xy) for xy in list(rotated.exterior.coords)[:-1]],
                   circles=[],holes=[])


def main(**kwargs):
    root = Path(kwargs.get("root", "."))
    builds = kwargs["builds"]
    parts = root/"parts"
    meshes = brackets.main(root=root)
    def read(key):
        return yaml.safe_load((parts/key/"working.yaml").read_text(encoding="utf-8"))
    for build in builds:
        if laser_only(build["plan"]["unit"]):
            continue
        assembly = read(build["id"])
        if "plywood_error" in assembly:
            build["plywood_error"] = assembly["plywood_error"]
            continue
        spec = assembly
        prefix="" if assembly["assembly"]["unit"]["plywood_only"] else "plywood_"
        folder = parts/spec["id"]
        plan = spec["plywood"]
        nodes = plan["brackets"]
        thickness = plan["unit"]["plywood_thickness_mm"]
        ddict_boards = []
        from working_fixings import installed_parts
        ddict_installed = []
        solids = ["// X right, Y up, Z towards back. Dimensions in millimetres."]
        for panel in plan["panels"]:
            pid=panel["id"]
            ddict_boards.append(panel)
            publish(folder=folder, positions=arrange(panels=[panel]),name=pid)
            flat = dict(panel,role="shelf",origin=[0,0])
            render(panels=[flat],size=500,camera=(12,64)).save(folder/(pid+".png"))
            x,y = panel["origin"]
            a,b = (panel["length"],thickness) if panel["role"]=="shelf" else (thickness,panel["length"])
            solids.append(f'color("#DBB581") translate([{x},{y},0]) cube([{a},{b},{panel["depth"]}]);')
        sheet = publish(folder=folder,positions=arrange(panels=ddict_boards),name="plywood")
        with (folder/(prefix+"cut_list.csv")).open("w",newline="",encoding="utf-8") as out:
            writer = csv.writer(out)
            writer.writerow(["panel","length_mm","depth_mm","thickness_mm","x_mm","y_mm","oomp_id"])
            for p in ddict_boards:
                writer.writerow([p["code"],p["length"],p["depth"],thickness,*p["origin"],spec["id"]])
        shapes = {key:read(key)["bracket"] for key in set(n["id"] for n in nodes)}
        for key in sorted(shapes):
            shape=shapes[key]
            solids.append(f'module clamp_{shape["kind"]}() {{\n'+brackets.solid_scad(shape,meshes[key])+"}")
        with (folder/"brackets.csv").open("w",newline="",encoding="utf-8") as out:
            writer = csv.writer(out)
            writer.writerow(["kind","x_mm","y_mm","rotation_ccw","front_fixings","oomp_id","grip_mm","edge_entry","edge_depth_mm"])
            for node in nodes:
                part = placed_shape(node,shapes[node["id"]])
                ddict_installed.extend(installed_parts(node,shapes[node["id"]],mesh=meshes[node["id"]]))
                x,y = part["origin"]
                z = part["thickness"]
                edge=part["edge_hole"]
                writer.writerow([node["variant"],x,y,node["rotation"],len(brackets.front_screws(shapes[node["id"]])),node["id"],
                                 node["grip_mm"],node["edge_entry"],edge["depth_mm"] if edge else ""])
                solids.append(f'color("#00B1B7") translate([{x},{y},-{z}]) rotate([0,0,{node["rotation"]}])\n'
                              +f'clamp_{node["variant"]}();')
        (folder/(prefix+"assembly.scad")).write_text("\n".join(solids)+"\n",encoding="utf-8")
        (folder/(prefix+"packing.json")).write_text(json.dumps(plan,indent=2)+"\n",encoding="utf-8")
        for key,shape in shapes.items():
            shutil.copyfile(parts/key/"3dpr.stl",folder/("clamp_"+shape["kind"]+".stl"))
        project=working_3mf.project(root=root,record=spec,meshes=meshes,
                                    slice_profiles=kwargs.get("slice_profiles",False))
        image = render(panels=ddict_boards+ddict_installed)
        image.save(folder/(prefix+"image.png"))
        image.resize((400,400)).save(folder/(prefix+"image_400.png"))
        counts = Counter(node["variant"] for node in nodes)
        screws = plan["print_counts"]["front_seat"]
        build["plywood"] = dict(folder=spec["id"], prefix=prefix, panels=[p["id"] for p in ddict_boards], brackets=dict(counts),
                                 stock_mm=thickness, sheet=sheet, fixings=screws, project=project,print_counts=plan["print_counts"],
                                 edge_fixings=sum(bool(n["edge_entry"]) for n in nodes),bracket_ids=sorted(shapes))
