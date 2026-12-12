"""Publish 1:1 millimetre profiles, then check the actual DXF entities on disk."""
from pathlib import Path
from math import sqrt
import json

import ezdxf
import yaml
from shapely import Polygon
from working_panels import profile


def arrange(**kwargs):
    panels = kwargs["panels"]
    gap = kwargs.get("gap_mm", 5)
    area = sum((p["length"]+gap)*(p["depth"]+gap) for p in panels)
    limit = kwargs.get("layout_width_mm", max(max(p["length"] for p in panels), sqrt(area)*1.35))
    # All panels in a unit share the same depth. First fit decreasing in strips.
    ends = []
    ddict_positions = []
    for part in sorted(panels, key=lambda p: -p["length"]):
        length, depth = part["length"], part["depth"]
        row = next((i for i, x in enumerate(ends) if x+length <= limit), len(ends))
        if row == len(ends):
            ends.append(0)
        ddict_positions.append(dict(panel=part, x=ends[row], y=row*(depth+gap)))
        ends[row] += length+gap
    return ddict_positions


def entities(positions):
    for item in positions:
        p, x, y = item["panel"], item["x"], item["y"]
        for hole in p["holes"]:
            yield "CUT_INNER", [(u+x, v+y) for u, v in hole]
        for circle in p["circles"]:
            yield "DRILL", (circle["x"]+x, circle["y"]+y, circle["r"])
    for item in positions:
        yield "CUT_OUTER", [(u+item["x"], v+item["y"]) for u, v in item["panel"]["outline"]]


def verify(path, positions):
    doc = ezdxf.readfile(path)
    if doc.units != ezdxf.units.MM or doc.audit().has_errors:
        raise ValueError(f"DXF audit or units failed for {path}")
    for e, (layer, points) in zip(doc.modelspace(), entities(positions), strict=True):
        if e.dxf.layer != layer:
            raise ValueError("Incorrect cut layer")
        if layer == "DRILL":
            if e.dxftype() != "CIRCLE" or (e.dxf.center.x, e.dxf.center.y, e.dxf.radius) != points:
                raise ValueError("Incorrect clearance hole")
        elif (e.dxftype() != "LWPOLYLINE" or not e.closed or
              e.get_points("xy") != points or not Polygon(points).is_valid):
            raise ValueError(f"Invalid or changed contour in {path}")
    return len(doc.modelspace())


def publish(**kwargs):
    folder = kwargs["folder"]
    positions = kwargs["positions"]
    name = kwargs.get("name", "laser_flat")
    path = folder / f"{name}.dxf"
    previous = ezdxf.options.write_fixed_meta_data_for_testing
    try:
        ezdxf.options.write_fixed_meta_data_for_testing = True
        doc = ezdxf.new("R2000", units=ezdxf.units.MM)
    finally:
        ezdxf.options.write_fixed_meta_data_for_testing = previous
    for layer in ("CUT_INNER", "DRILL", "CUT_OUTER"):
        doc.layers.add(layer)
    space = doc.modelspace()
    paths = []
    width = max(v["x"]+v["panel"]["length"] for v in positions)
    height = max(v["y"]+v["panel"]["depth"] for v in positions)
    for layer, points in entities(positions):
        if layer == "DRILL":
            x, y, r = points
            space.add_circle((x, y), r, dxfattribs={"layer": layer})
            paths.append(f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}"/>')
        else:
            space.add_lwpolyline(points, close=True, dxfattribs={"layer": layer})
            coords = " ".join(f"{x:.6f},{y:.6f}" for x, y in points)
            paths.append(f'<polygon points="{coords}"/>')
    # Suppress wall-clock header and random GUID churn on unchanged builds.
    try:
        ezdxf.options.write_fixed_meta_data_for_testing = True
        doc.saveas(path)
    finally:
        ezdxf.options.write_fixed_meta_data_for_testing = previous
    count = verify(path, positions)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}mm" height="{height}mm" '
           f'viewBox="0 0 {width} {height}"><g transform="translate(0 {height}) scale(1 -1)" '
           'fill="none" stroke="black" stroke-width="0.1">\n' + "\n".join(paths) + "\n</g></svg>\n")
    path.with_suffix(".svg").write_text(svg, encoding="utf-8")
    return dict(width_mm=width, height_mm=height, contours=count)


def scad(part):
    code = ["difference() {", f'  polygon({json.dumps(part["outline"])});']
    for hole in part["holes"]:
        code.append(f"  polygon({json.dumps(hole)});")
    for circle in part["circles"]:
        code.append(f'  translate([{circle["x"]},{circle["y"]}]) circle(r={circle["r"]}, $fn=96);')
    return "\n".join(code + ["}"])


def main(**kwargs):
    root = Path(kwargs.get("root", "."))
    parts = root / "parts"
    ids = yaml.safe_load((parts / "shelf_ids.yaml").read_text(encoding="utf-8"))
    records = {key: yaml.safe_load((parts / key / "working.yaml").read_text(encoding="utf-8")) for key in ids}
    ddict_builds = []
    for key, record in records.items():
        if "assembly" not in record:
            continue
        folder = parts / key
        ddict_panels = []
        solid = ["// Millimetres. X right, Y up, Z towards the back."]
        prefix="laser_" if record["assembly"]["unit"]["plywood_only"] else ""
        for part in record["assembly"]["panels"]:
            pid=part["id"]
            if not profile(part).is_valid:
                raise ValueError(f"Invalid panel {pid}")
            ddict_panels.append(part)
            single = []
            single.append(dict(panel=part, x=0, y=0))
            publish(folder=folder, positions=single, name=pid)
            (folder / (pid+".scad")).write_text(scad(part)+"\n", encoding="utf-8")
            x, y = part["origin"]
            colour = "#121212" if part["role"] == "divider" else "#00B1B7"
            transform = ("[[1,0,0,0],[0,0,1,0],[0,1,0,0],[0,0,0,1]]" if part["role"] == "shelf"
                         else "[[0,0,1,0],[1,0,0,0],[0,1,0,0],[0,0,0,1]]")
            solid.append(f'// {part["code"]}\ncolor("{colour}") translate([{x},{y},0]) '
                         f'multmatrix({transform}) linear_extrude({part["thickness"]})\n{scad(part)}')
        (folder / (prefix+"assembly.scad")).write_text("\n".join(solid)+"\n", encoding="utf-8")
        positions = arrange(panels=ddict_panels)
        result = publish(folder=folder, positions=positions)
        ddict_builds.append(dict(id=key, folder=folder, prefix=prefix, plan=record["assembly"],
                                  panels=ddict_panels, positions=positions, sheet=result))
    return ddict_builds


if __name__ == "__main__":
    main()

