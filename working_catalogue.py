"""Individual download links, cut list, packing record and active assembly index."""
from pathlib import Path
from working_oomp_populate import revision
from html import escape
import csv
import json
import yaml

from working_dxf import main as build_dxf


def unit_files(**kwargs):
    """Only files declared by this build can be served as shelf downloads."""
    build=kwargs["build"]
    folder=kwargs["folder"]
    names={"laser_flat.dxf","laser_flat.svg","working.yaml","shelf.yaml"}
    for kit in (build,build.get("plywood")):
        if not kit:
            continue
        names.update(kit["prefix"]+name for name in (
            "assembly_instructions.pdf","assembly_instructions.html","assembly_manifest.json",
            "assembly.scad","image.png","image_400.png","cut_list.csv","packing.json"))
        extensions=(".dxf",".svg",".png",".scad") if kit is build else (".dxf",".svg",".png")
        names.update(pid+ext for pid in kit["panels"] for ext in extensions)
    ply=build.get("plywood")
    if ply:
        names.update(ply["project"]["files"])
        names.update(ply["project"]["previews"])
        names.update(k+".stl" for k,n in ply["print_counts"].items() if n)
        names.update(("plates.yaml","marking_guide.png","plywood.dxf","plywood.svg","brackets.csv",
                      "fixing_fit.png","fixing_front.png","fixing_done.png"))
        if ply["edge_fixings"]:
            names.add("fixing_edge.png")
        names.update("clamp_"+kind+".stl" for kind in ply["brackets"])
        manifest=json.loads((folder/(ply["prefix"]+"assembly_manifest.json")).read_text(encoding="utf-8"))
        names.update(step["screw_detail"] for step in manifest["steps"] if "screw_detail" in step)
        if build.get("cutting") is not None:
            names.update(("cutting.pdf","labels.pdf","cutting_pieces.csv","cutting_store.csv",
                          "cutting_cnc.csv","cutting_plan.json"))
            plan=json.loads((folder/"cutting_plan.json").read_text(encoding="utf-8"))
            names.update("cutting_"+blank["id"]+ext for blank in plan["blanks"] for ext in (".svg",".dxf"))
    return names


def sync_unit_files(**kwargs):
    """Retire obsolete generated pieces if the design changes within one ID."""
    from uuid import uuid4
    root=Path(kwargs["root"]).resolve()
    stage=Path(kwargs.get("stage",root)).resolve()
    for build in kwargs["builds"]:
        folder=root/"parts"/build["folder"]
        fresh=stage/"parts"/build["folder"]
        if folder.resolve()!=folder or folder.parent!=root/"parts":
            raise ValueError("Expected a local shelf folder.")
        names=unit_files(folder=fresh,build=build)
        for name in names:
            if Path(name).name!=name or not (fresh/name).is_file():
                raise ValueError(f"Missing shelf output {name}")
        previous=folder/"files.json"
        if previous.exists():
            old=json.loads(previous.read_text(encoding="utf-8"))
            backup=root/"working-backups"/("shelf-"+uuid4().hex)/folder.name
            if backup.resolve()!=backup:
                raise ValueError("Expected a local backup folder.")
            for name in set(old)-names:
                path=folder/name
                if name==Path(name).name and path.is_file() and path.resolve()==path:
                    backup.mkdir(parents=True,exist_ok=True)
                    path.rename(backup/name)
        (fresh/"files.json").write_text(json.dumps(sorted(names),indent=2),encoding="utf-8")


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
        ddict_index.append(dict(id=unit["id"], name=unit["name"], folder=build["id"], prefix=build["prefix"], sheet=sheet,
                                revision=revision(root=root),
                                panels=[p["id"] for p in build["panels"]],
                                plywood=build.get("plywood"),plywood_error=build.get("plywood_error"),
                                cutting=[v["id"] for v in cutting["blanks"]] if included else None))
        base=f'../parts/{build["id"]}/'
        catalogue.extend([f'## [{name}]({base})', "",
                          f'[![Assembly]({base}image_400.png)]({base})',
                          f'[Instructions]({base}assembly_instructions.pdf) · [Offline viewer]({base}assembly_instructions.html) · [YAML]({base}shelf.yaml)',"",
                          f'[Laser guide]({base}{build["prefix"]}assembly_instructions.pdf) · [Laser DXF]({base}laser_flat.dxf)',""])
        if build.get("plywood"):
            kit=build["plywood"]
            catalogue.extend([f'[Plywood guide]({base}{kit["prefix"]}assembly_instructions.pdf) · [Boards]({base}plywood.dxf) · [Bambu Studio project]({base}working.3mf)',""])
            if included:
                catalogue.extend([f'[Cut this shelf only]({base}cutting.pdf) · [Matching labels]({base}labels.pdf)',""])
        with (folder/(build["prefix"]+"cut_list.csv")).open("w", newline="", encoding="utf-8") as out:
            writer = csv.writer(out)
            writer.writerow(["panel", "length_mm", "depth_mm", "thickness_mm", "layout_x_mm", "layout_y_mm", "oomp_id"])
            for placement in build["positions"]:
                p = placement["panel"]
                writer.writerow([p["code"], p["length"], p["depth"], p["thickness"], placement["x"], placement["y"], build["id"]])
        (folder/(build["prefix"]+"packing.json")).write_text(json.dumps(plan, indent=2)+"\n", encoding="utf-8")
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

