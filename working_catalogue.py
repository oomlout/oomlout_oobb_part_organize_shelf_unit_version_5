"""Individual download links, cut list, packing record and active assembly index."""
from pathlib import Path
from html import escape
import csv
import json

from working_dxf import main as build_dxf


def main(**kwargs):
    root = Path(kwargs.get("root", "."))
    builds = kwargs.get("builds")
    if builds is None:
        builds = build_dxf(root=root)
    ddict_index = []
    catalogue = ["# Shelf units", "", "Open a design for its panel files and cut list.", ""]
    for build in builds:
        folder, plan, sheet = build["folder"], build["plan"], build["sheet"]
        unit = plan["unit"]
        name = escape(unit["name"]).replace("[", "&#91;").replace("]", "&#93;")
        ddict_index.append(dict(id=unit["id"], name=unit["name"], folder=build["id"], sheet=sheet,
                                panels=[p["id"] for p in build["panels"]]))
        catalogue.extend([f'## [{name}](../parts/{build["id"]}/)', "",
                          f'[![Assembly](../parts/{build["id"]}/image_400.png)](../parts/{build["id"]}/laser_flat.dxf)', ""])
        lines = [f"# {name}", "", "![Assembled shelf](image_400.png)", "",
                 f'{unit["width_mm"]} × {unit["height_mm"]} × {unit["depth_mm"]} mm, {unit["thickness_mm"]} mm stock.',
                 f'Layout size {sheet["width_mm"]:g} × {sheet["height_mm"]:g} mm before margins. '
                 f'{sheet["contours"]} contours checked. Cut inside features first. Apply kerf in CAM.', "",
                 "[Combined DXF](laser_flat.dxf) · [SVG](laser_flat.svg) · [Assembly SCAD](assembly.scad) · "
                 "[Cut list](cut_list.csv) · [Packing](packing.json)", ""]
        if plan["bolt_count"]:
            lines.append(f'{plan["bolt_count"]} × M6 × {plan["bolt_length_mm"]} mm bolts with matching hex nuts. '
                         'Check fit, nut projection and access on scrap first.')
        else:
            lines.append("Glue the tabs into the matching slots.")
        lines.extend(["", "Panel | Length × depth (mm) | Profile | Drawing", "---|---|---|---"])
        with (folder/"cut_list.csv").open("w", newline="", encoding="utf-8") as out:
            writer = csv.writer(out)
            writer.writerow(["panel", "length_mm", "depth_mm", "thickness_mm", "layout_x_mm", "layout_y_mm", "oomp_id"])
            for placement in build["positions"]:
                p = placement["panel"]
                pid = p["id"]
                writer.writerow([p["code"], p["length"], p["depth"], p["thickness"], placement["x"], placement["y"], pid])
                lines.append(f'[{p["code"]}](../{pid}/) | {p["length"]:g} × {p["depth"]:g} | '
                             f'[DXF](../{pid}/laser_flat.dxf) | [SVG](../{pid}/laser_flat.svg)')
                (root/"parts"/pid/"README.md").write_text(
                    f'# {p["code"].replace("_"," ").title()}\n\n![Panel](image.png)\n\n'
                    f'{p["length"]:g} × {p["depth"]:g} × {p["thickness"]:g} mm. Cut one.\n\n'
                    f'[DXF](laser_flat.dxf) · [SVG](laser_flat.svg) · [SCAD](laser_flat.scad) · '
                    f'[Assembly](../{build["id"]}/)\n', encoding="utf-8")
        (folder/"README.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
        (folder/"packing.json").write_text(json.dumps(plan, indent=2)+"\n", encoding="utf-8")
    output = root/"output"
    output.mkdir(exist_ok=True)
    (output/"README.md").write_text("\n".join(catalogue), encoding="utf-8")
    (output/"units.json").write_text(json.dumps(ddict_index, indent=2)+"\n", encoding="utf-8")
    return ddict_index


if __name__ == "__main__":
    main()

