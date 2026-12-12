"""OOBB front plates and printable sets for rectangular plywood panels."""
from pathlib import Path
import json
import math
from functools import lru_cache
import manifold3d as m3d

import numpy as np
from shapely import Polygon, box, constrained_delaunay_triangles, unary_union
import trimesh
import yaml

from working_layout import PITCH, GUIDE_WALL, GUIDE_DEPTH, GUIDE_CLEARANCE
from working_preview import render


DIRECTIONS = ((1, 0), (0, 1), (-1, 0), (0, -1))
EDGE_RADIUS = 1.5
SEGMENTS = 40
TYPES = {"corner_l": 2, "tee_t": 3, "cross": 4}
LONG_TYPES = {**TYPES, "corner_l_mirror": 2}


def bracket(**kwargs):
    kind = kwargs.get("kind", "corner_l")
    thickness = kwargs.get("plywood_thickness_mm", 12)
    plate = kwargs.get("plate_mm", 4)
    hole_diameter = kwargs.get("hole_diameter_mm", 6.6)
    clearance = kwargs.get("clearance_mm", GUIDE_CLEARANCE)
    reach = kwargs.get("guide_depth_mm", GUIDE_DEPTH)
    long = kwargs.get("long_clamps", False)
    outer = 2*PITCH if long else PITCH
    wall = kwargs.get("wall_mm", GUIDE_WALL)
    fillet = kwargs.get("edge_radius_mm", EDGE_RADIUS)
    if type(fillet) not in (float,int) or not 0 <= fillet <= min(wall,plate):
        raise ValueError("The outside radius must be between zero and the wall thickness.")
    edge = None
    inside = (thickness+clearance)/2
    radius = inside+wall
    # In the canonical orientation the first arm points right. Subsequent
    # arms turn counterclockwise by 90 degrees in the front elevation.
    arms = []
    channels = []
    ddict_holes = []
    ddict_guides = []
    for dx, dy in DIRECTIONS[:LONG_TYPES[kind]]:
        x, y = outer*dx, outer*dy
        arms.append(box(min(0,x)-radius,min(0,y)-radius,max(0,x)+radius,max(0,y)+radius))
        # Overshoot the square end to leave the channel open along the run.
        u,v = dx*(outer+radius+1),dy*(outer+radius+1)
        channels.append(box(min(0,u)-inside,min(0,v)-inside,max(0,u)+inside,max(0,v)+inside))
        ddict_holes.append(dict(x=x, y=y, r=hole_diameter/2))
    # Two overlapping bars give a continuous face and square re-entrant
    # corners. Only the exposed perimeter of each bar gets a roundover.
    x0,y0,x1,y1 = unary_union(arms).bounds
    bars = [[x0,-radius,x1,radius],[-radius,y0,radius,y1]]
    pockets = [list(c.bounds) for c in channels]
    outlines = []
    for bounds in bars:
        face=box(*bounds)
        if fillet:
            face=face.buffer(-fillet,join_style="mitre").buffer(fillet,quad_segs=SEGMENTS//4)
        outlines.append(face)
    shape=unary_union(outlines).simplify(1e-8)
    walls = shape.difference(unary_union(channels))
    for guide in walls.geoms:
        outline = [[round(x,6),round(y,6)] for x,y in list(guide.simplify(1e-6).exterior.coords)[:-1]]
        ddict_guides.append(dict(outline=outline,depth=reach))
    if long and kind!="cross":
        # Centre the bore in the grip of the continuous board.
        axis="x" if kind=="corner_l_mirror" else "y"
        edge=dict(axis=axis, offset_mm=-(inside+wall/2), depth_mm=reach/2,
                  diameter_mm=hole_diameter, wall_mm=wall)
    return dict(role="bracket", kind=kind, thickness=plate, stock_mm=thickness,
                bars=bars,pockets=pockets,edge_radius_mm=fillet,wall_mm=wall,
                edge_hole=edge, guide_depth_mm=reach, long_clamps=long, outer_offset_mm=outer,
                origin=[0, 0], outline=[[round(x,6),round(y,6)] for x,y in list(shape.exterior.coords)[:-1]],
                circles=ddict_holes, holes=[], guides=ddict_guides, clearance_mm=clearance)


def front_screws(part):
    """With an edge screw installed, leave the crossing front bore open."""
    edge=part["edge_hole"]
    if not edge:
        return part["circles"]
    return [h for h in part["circles"] if h[edge["axis"]]==0]


def solid_scad(part,mesh=None):
    """Embed the same watertight solid in the standalone and assembly SCAD."""
    if mesh is None:
        mesh=mesh_for(part=part)
    # OpenSCAD's polyhedron winding is the reverse of STL's.
    vertices=json.dumps(mesh.vertices.round(7).tolist(),separators=(",",":"))
    faces=json.dumps(mesh.faces[:,::-1].tolist(),separators=(",",":"))
    return (f'// {part["kind"]}, R{part["edge_radius_mm"]:g} exterior, square plywood seats. Dimensions in mm.\n'
            f'polyhedron(points={vertices},\nfaces={faces},convexity=12);\n')


def extrude(shape, depth):
    triangles = constrained_delaunay_triangles(shape)
    points, faces, lookup = [], [], {}
    for polygon in triangles.geoms:
        indices = []
        for xy in list(polygon.exterior.coords)[:3]:
            if xy not in lookup:
                lookup[xy] = len(points)
                points.append(xy)
            indices.append(lookup[xy])
        faces.append(indices)
    return trimesh.creation.extrude_triangulation(np.array(points), np.array(faces), depth)


@lru_cache(maxsize=64)
def rounded_bar(bounds,height,r):
    a,b,x,y=bounds
    if not r:
        return m3d.Manifold.cube((x-a,y-b,height)).translate((a,b,0))
    ball=m3d.Manifold.sphere(r,SEGMENTS)
    corners=[ball.translate((u,v,z)) for u in (a+r,x-r)
             for v in (b+r,y-r) for z in (r,height-r)]
    return m3d.Manifold.batch_hull(corners)


def mesh_for(**kwargs):
    part=kwargs["part"]
    plate=part["thickness"]
    height=plate+part["guide_depth_mm"]
    radius=part["edge_radius_mm"]
    # A round on the outside of a wall can span its entire thickness.
    # Subtract the square channels last so there is no inside fillet.
    bodies=[rounded_bar(tuple(bar),height,radius) for bar in part["bars"]]
    body=m3d.Manifold.batch_boolean(bodies,m3d.OpType.Add)
    for x0,y0,x1,y1 in part["pockets"]:
        body-=m3d.Manifold.cube((x1-x0,y1-y0,height)).translate((x0,y0,plate))
    for hole in part["circles"]:
        drill=m3d.Manifold.cylinder(height+2,hole["r"],circular_segments=96)
        body-=drill.translate((hole["x"],hole["y"],-1))
    edge=part["edge_hole"]
    if edge:
        axis=int(edge["axis"]=="y")
        center=[0,0,plate+edge["depth_mm"]]
        center[axis]=edge["offset_mm"]
        drill=m3d.Manifold.cylinder(edge["wall_mm"]+1,edge["diameter_mm"]/2,
                                    circular_segments=64,center=True)
        body-=drill.rotate((90,0,0) if axis else (0,90,0)).translate(center)
    # Remove redundant coplanar vertices before converting to STL precision.
    body=body.simplify(1e-5)
    data=body.to_mesh()
    mesh=trimesh.Trimesh(data.vert_properties[:,:3],data.tri_verts)
    expected=2-2*(len(part["circles"])+int(bool(edge)))
    if (not mesh.is_volume or mesh.body_count!=1 or mesh.euler_number!=expected or mesh.area_faces.min()<=0
            or not math.isclose(mesh.volume,body.volume(),rel_tol=1e-6)):
        raise ValueError(f'Invalid clip geometry for {part["kind"]}, {part["stock_mm"]} mm.')
    return mesh


@lru_cache(maxsize=64)
def preview_geometry(kind,stock,long,radius):
    """Send an indexed copy of the production mesh in planner coordinates."""
    from base64 import b64encode
    part=bracket(kind=kind,plywood_thickness_mm=stock,long_clamps=long,edge_radius_mm=radius)
    mesh=mesh_for(part=part)
    vertices=mesh.vertices.copy()
    vertices[:,2]=part["thickness"]-vertices[:,2]
    return dict(vertices=b64encode(vertices.astype("<f4").tobytes()).decode("ascii"),
                faces=b64encode(mesh.faces[:,::-1].astype("<u2").tobytes()).decode("ascii"),
                outline=part["outline"])


def export(**kwargs):
    mesh = kwargs["mesh"]
    path = kwargs["path"]
    count = kwargs.get("count", 1)
    mesh.export(str(path))
    checked = trimesh.load_mesh(path)
    if not checked.is_volume or checked.body_count != count or checked.area_faces.min()<=0:
        raise ValueError(f"Expected {count} separate closed bracket bodies in {path}")


def main(**kwargs):
    root = Path(kwargs.get("root", "."))
    parts = root/"parts"
    ids = yaml.safe_load((parts/"shelf_ids.yaml").read_text(encoding="utf-8"))
    meshes = {}
    tee_pairs = {}
    rows = ["# Plywood front brackets", "", "The 4 mm face has Ø6.6 mm holes. The 1.5 mm walls grip 15 mm of plywood.",
            "Every arm has a front hole 15 mm from the joint centre on short clamps and 30 mm on long clamps. Long L and T clamps add one Ø6.6 mm edge fixing at 7.5 mm from the front. Crosses use front fixings only.", "",
            "Stock | Face | Grip | Shape | Edge hole | Part | Printable mesh", "---|---|---|---|---|---|---"]
    for key in ids:
        if key.startswith("oobb_part_organize_shelf_marking_guide_"):
            import working_guide
            folder=parts/key
            guide=yaml.safe_load((folder/"working.yaml").read_bytes())["guide"]
            mesh=working_guide.mesh_for(spec=guide,printable=True)
            export(mesh=mesh,path=folder/"3dpr.stl")
            ddict_guide=[]
            ddict_guide.append(dict(triangles=mesh.triangles,colour="#373B3F"))
            render(panels=ddict_guide,size=540,camera=(40,-42)).save(folder/"image.png")
            continue
        if not key.startswith("oobb_part_organize_shelf_bracket_"):
            continue
        folder = parts/key
        record = yaml.safe_load((folder/"working.yaml").read_text(encoding="utf-8"))
        part = record["bracket"]
        mesh = mesh_for(part=part)
        export(mesh=mesh,path=folder/"3dpr.stl")
        meshes[key] = mesh
        if part["kind"]=="tee_t":
            tee_pairs.setdefault(part["stock_mm"],{})[part["long_clamps"]]=(part,mesh,folder)
        (folder/"3dpr.scad").write_text(solid_scad(part,mesh),encoding="utf-8")
        ddict_view = []
        ddict_view.append(dict(triangles=mesh.triangles))
        camera=(26,46)
        if part["edge_hole"]:
            camera=(-46,24) if part["edge_hole"]["axis"]=="x" else (24,-39)
        image = render(panels=ddict_view, size=480, camera=camera)
        image.save(folder/"image.png")
        face="Long" if part["long_clamps"] else "Short"
        rows.append(f'{part["stock_mm"]:g} mm | {face} | {part["guide_depth_mm"]} mm | {part["kind"]} | '
                    f'{"Yes" if part["edge_hole"] else "No"} | [View](../parts/{key}/) | [STL](../parts/{key}/3dpr.stl)')
    (root/"output").mkdir(exist_ok=True)
    if tee_pairs:
        fillet=next(iter(tee_pairs.values()))[False][0]["edge_radius_mm"]
        rows[2]+=f" Exposed edges have an R{fillet:g} mm roundover. The plywood seats stay at 90°."
        import working_adapter_diagram as diagram
        output=root/"output/brackets"
        output.mkdir(parents=True,exist_ok=True)
        links=[]
        for stock,pair in sorted(tee_pairs.items()):
            small,big=pair[False],pair[True]
            diagram.draw(short=small[0],long=big[0],folder=big[2],meshes=(small[1],big[1]),output=output)
            base="brackets/"+diagram.stem(stock)
            links.append(f"[{stock:g} mm plywood]({base}.png) ([PDF]({base}.pdf))")
        rows[5:5]=["**Short and long T adapters** · "+" · ".join(links),""]
    (root/"output/brackets.md").write_text("\n".join(rows)+"\n",encoding="utf-8")
    return meshes


if __name__ == "__main__":
    main()
