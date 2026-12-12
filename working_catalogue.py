"""Individual download links, cut list, packing record and active assembly index."""
from pathlib import Path
from working_oomp_populate import revision
from html import escape
import csv
import json
import yaml

from working_dxf import main as build_dxf


def main(**kwargs):
    root = Path(kwargs.get("root", "."))
    builds = kwargs.get("builds")
    if builds is None:
        builds = build_dxf(root=root)
    ddict_index = []
    catalogue = ["# Shelf units", "", "[Open planner](https://oomlout.github.io/oomlout_oobb_part_organize_shelf_unit_version_5/) · [Standalone HTML](shelf_planner.html) · [Plywood brackets](brackets.md)", ""]
    cutting = kwargs.get("cutting")
    if cutting:
        catalogue.extend(["[Print 1.5 × 1 inch labels](pdf/labels.pdf) at actual size, in cut order.",""])
        catalogue.extend(["[Cutting book](pdf/cutting.pdf) · [B&Q list](cutting/store.csv) · [Panel labels](cutting/pieces.csv) · [CNC register](cutting/cnc.csv)",""])
        for blank in cutting["blanks"]:
            catalogue.append(f'[{blank["id"]} CNC outlines](cutting/{blank["id"]}.dxf)')
    for build in builds:
        folder, plan, sheet = build["folder"], build["plan"], build["sheet"]
        unit = plan["unit"]
        name = escape(unit["name"]).replace("[", "&#91;").replace("]", "&#93;")
        included = cutting and build.get("plywood") and not build["plywood"].get("stock_error")
        ddict_index.append(dict(id=unit["id"], name=unit["name"], folder=build["id"], sheet=sheet,
                                revision=revision(root=root),
                                panels=[p["id"] for p in build["panels"]],
                                plywood=build.get("plywood"),plywood_error=build.get("plywood_error"),
                                cutting=[v["id"] for v in cutting["blanks"]] if included else None))
        catalogue.extend([f'## [{name}](../parts/{build["id"]}/)', "",
                          f'[![Assembly](../parts/{build["id"]}/image_400.png)](../parts/{build["id"]}/)',
                          f'[Laser assembly PDF](../parts/{build["id"]}/assembly/assembly_instructions.pdf) · [DXF](../parts/{build["id"]}/laser_flat.dxf)',""])
        if build.get("plywood"):
            kit=build["plywood"]["folder"]
            catalogue.extend([f'[![Plywood](../parts/{kit}/image_400.png)](../parts/{kit}/)',""])
            catalogue.extend([f'[Plywood assembly PDF](../parts/{kit}/assembly/assembly_instructions.pdf) · [Print clamps](../parts/{kit}/3dpr.stl)',""])
        with (folder/"cut_list.csv").open("w", newline="", encoding="utf-8") as out:
            writer = csv.writer(out)
            writer.writerow(["panel", "length_mm", "depth_mm", "thickness_mm", "layout_x_mm", "layout_y_mm", "oomp_id"])
            for placement in build["positions"]:
                p = placement["panel"]
                pid = p["id"]
                writer.writerow([p["code"], p["length"], p["depth"], p["thickness"], placement["x"], placement["y"], pid])
        (folder/"packing.json").write_text(json.dumps(plan, indent=2)+"\n", encoding="utf-8")
        ddict_export = []
        ddict_export.append(unit)
        (folder/"shelf.yaml").write_text(yaml.safe_dump({"units": ddict_export}, sort_keys=False,
                                                        allow_unicode=True), encoding="utf-8")
    output = root/"output"
    output.mkdir(exist_ok=True)
    (output/"README.md").write_text("\n".join(catalogue), encoding="utf-8")
    (output/"units.json").write_text(json.dumps(ddict_index, indent=2)+"\n", encoding="utf-8")
    return ddict_index


if __name__ == "__main__":
    main()

