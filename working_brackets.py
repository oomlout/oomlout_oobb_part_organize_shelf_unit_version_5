"""OOBB front plates and printable sets for rectangular plywood panels."""
from pathlib import Path
import math

import numpy as np
from shapely import Polygon, box, constrained_delaunay_triangles, unary_union
import trimesh
import yaml

from working_layout import PITCH, GUIDE_WALL, GUIDE_DEPTH, GUIDE_CLEARANCE
from working_panels import profile
from working_dxf import scad
from working_preview import render


DIRECTIONS = ((1, 0), (0, 1), (-1, 0), (0, -1))
TYPES = {"corner_l": 2, "tee_t": 3, "cross": 4}
LONG_TYPES = {**TYPES, "corner_l_mirror": 2}


def bracket(**kwargs):
    kind = kwargs.get("kind", "corner_l")
    thickness = kwargs.get("plywood_thickness_mm", 12)
    plate = kwargs.get("plate_mm", 4)
    hole_diameter = kwargs.get("hole_diameter_mm", 6.6)
    clearance = kwargs.get("clearance_mm", GUIDE_CLEARANCE)
    reach = kwargs.get("guide_depth_mm", GUIDE_DEPTH)
    wall = kwargs.get("wall_mm", GUIDE_WALL)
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
        x, y = PITCH*dx, PITCH*dy
        arms.append(box(min(0,x)-radius,min(0,y)-radius,max(0,x)+radius,max(0,y)+radius))
        # Overshoot the square end to leave the channel open along the run.
        u,v = dx*(PITCH+radius+1),dy*(PITCH+radius+1)
        channels.append(box(min(0,u)-inside,min(0,v)-inside,max(0,u)+inside,max(0,v)+inside))
        ddict_holes.append(dict(x=x, y=y, r=hole_diameter/2))
    shape = unary_union(arms).simplify(1e-6)
    walls = shape.difference(unary_union(channels))
    for guide in walls.geoms:
        outline = [[round(x,6),round(y,6)] for x,y in list(guide.simplify(1e-6).exterior.coords)[:-1]]
        ddict_guides.append(dict(outline=outline,depth=reach))
    if reach==2*GUIDE_DEPTH and kind!="cross":
        # Choose the outer wall on the through-board. Offset the second
        # fixing from the front screws by a pitch and a half.
        axis="x" if kind=="corner_l_mirror" else "y"
        edge=dict(axis=axis, offset_mm=-(inside+wall/2), depth_mm=1.5*PITCH,
                  diameter_mm=hole_diameter, wall_mm=wall)
    return dict(role="bracket", kind=kind, thickness=plate, stock_mm=thickness,
                edge_hole=edge, guide_depth_mm=reach,
                origin=[0, 0], outline=[[round(x,6),round(y,6)] for x,y in list(shape.exterior.coords)[:-1]],
                circles=ddict_holes, holes=[], guides=ddict_guides, clearance_mm=clearance)


def solid_scad(part):
    plate = part["thickness"]
    lines = ["union() {",f'linear_extrude({plate})',scad(part)]
    for wall in part["guides"]:
        lines.append(f'  translate([0,0,{plate}]) linear_extrude({wall["depth"]}) polygon({wall["outline"]});')
    lines.append("}")
    hole=part.get("edge_hole")
    if hole:
        x,y=(hole["offset_mm"],0) if hole["axis"]=="x" else (0,hole["offset_mm"])
        spin=[0,90,0] if hole["axis"]=="x" else [90,0,0]
        lines.insert(0,"difference() {")
        lines.append(f'translate([{x},{y},{plate+hole["depth_mm"]}]) rotate({spin}) '
                     f'cylinder(d={hole["diameter_mm"]},h={hole["wall_mm"]+1},center=true,$fn=64);')
        lines.append("}")
    return "\n".join(lines)+"\n"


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


def mesh_for(**kwargs):
    part = kwargs["part"]
    shape = profile(part)
    mesh = extrude(shape,part["thickness"])
    expected = shape.area*part["thickness"]
    bodies = [mesh]
    for g in part["guides"]:
        footprint = Polygon(g["outline"])
        wall = extrude(footprint,g["depth"])
        wall.apply_translation([0,0,part["thickness"]])
        bodies.append(wall)
        expected += footprint.area*g["depth"]
    mesh = trimesh.boolean.union(bodies,engine="manifold")
    hole=part.get("edge_hole")
    if hole:
        axis=0 if hole["axis"]=="x" else 1
        center=[0,0,part["thickness"]+hole["depth_mm"]]
        center[axis]=hole["offset_mm"]
        cutter=trimesh.creation.cylinder(radius=hole["diameter_mm"]/2,height=hole["wall_mm"]+1,sections=64)
        cutter.apply_transform(trimesh.geometry.align_vectors([0,0,1],np.eye(3)[axis]))
        cutter.apply_translation(center)
        expected-=cutter.volume*hole["wall_mm"]/(hole["wall_mm"]+1)
        mesh=mesh.difference(cutter,engine="manifold")
    if not mesh.is_volume or not math.isclose(mesh.volume, expected, rel_tol=1e-6):
        raise ValueError("Non-solid bracket or incorrect extrusion volume.")
    return mesh


def export(**kwargs):
    mesh = kwargs["mesh"]
    path = kwargs["path"]
    count = kwargs.get("count", 1)
    mesh.export(str(path))
    checked = trimesh.load_mesh(path)
    if not checked.is_volume or checked.body_count != count:
        raise ValueError(f"Expected {count} separate closed bracket bodies in {path}")


def plate(**kwargs):
    placements = kwargs["placements"]
    meshes = kwargs["meshes"]
    gap = kwargs.get("gap_mm", 3)
    path = kwargs["path"]
    side = math.ceil(math.sqrt(len(placements)))
    pitch = max(max(m.extents[:2]) for m in meshes.values())+gap
    pieces = []
    for i, place in enumerate(placements):
        mesh = meshes[place["id"]].copy()
        target = np.array([(i%side)*pitch, (i//side)*pitch, 0])
        mesh.apply_translation(target - mesh.bounds[0])
        pieces.append(mesh)
    combined = trimesh.util.concatenate(pieces)
    export(mesh=combined, path=path, count=len(pieces))
    return [round(v, 3) for v in combined.extents.tolist()]


def main(**kwargs):
    root = Path(kwargs.get("root", "."))
    parts = root/"parts"
    ids = yaml.safe_load((parts/"shelf_ids.yaml").read_text(encoding="utf-8"))
    meshes = {}
    rows = ["# Plywood front brackets", "", "The 4 mm face has Ø6.6 mm holes. The 1.5 mm walls grip 15 or 30 mm of plywood.",
            "Long L and T clamps add one Ø6.6 mm edge fixing at 22.5 mm from the front. Crosses use front fixings only.", "",
            "Stock | Grip | Shape | Edge hole | Part | Printable mesh", "---|---|---|---|---|---"]
    for key in ids:
        if not key.startswith("oobb_part_organize_shelf_bracket_"):
            continue
        folder = parts/key
        record = yaml.safe_load((folder/"working.yaml").read_text(encoding="utf-8"))
        part = record["bracket"]
        mesh = mesh_for(part=part)
        export(mesh=mesh,path=folder/"3dpr.stl")
        meshes[key] = mesh
        (folder/"3dpr.scad").write_text(solid_scad(part),encoding="utf-8")
        ddict_view = []
        ddict_view.append(dict(part, role="shelf"))
        for g in part["guides"]:
            ddict_view.append(dict(role="shelf",origin=[0,part["thickness"]], thickness=g["depth"],
                                   outline=g["outline"],holes=[],circles=[]))
        if part["edge_hole"]:
            ddict_view.clear()
            ddict_view.append(dict(triangles=mesh.triangles))
        camera=(26,46)
        if part["edge_hole"]:
            camera=(-46,24) if part["edge_hole"]["axis"]=="x" else (24,-39)
        image = render(panels=ddict_view, size=480, camera=camera)
        image.save(folder/"image.png")
        rows.append(f'{part["stock_mm"]:g} mm | {part["guide_depth_mm"]} mm | {part["kind"]} | '
                    f'{"Yes" if part["edge_hole"] else "No"} | [View](../parts/{key}/) | [STL](../parts/{key}/3dpr.stl)')
    (root/"output").mkdir(exist_ok=True)
    (root/"output/brackets.md").write_text("\n".join(rows)+"\n",encoding="utf-8")
    return meshes


if __name__ == "__main__":
    main()
