"""Create the Blender cover from the two populated plywood kits and the OOBB crops."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import yaml

from presentation.scripts import working_image_main

HERE = Path(__file__).resolve().parent


def laser_meshes(**kwargs):
    from working_brackets import extrude
    from working_panels import profile
    parts = kwargs["parts"]
    build = kwargs["build"]
    ddict_panels = []
    record=yaml.safe_load((parts/build["folder"]/"working.yaml").read_text(encoding="utf-8"))
    for panel in record["assembly"]["panels"]:
        solid = extrude(profile(panel), panel["thickness"])
        x,z = panel["origin"]
        if panel["role"]!="shelf":
            solid.apply_transform([[0,0,1,0],[0,1,0,0],[1,0,0,0],[0,0,0,1]])
        solid.apply_translation([x,0,z])
        ddict_panels.append(dict(name=panel["code"],role=panel["role"],
                                 vertices=solid.vertices.tolist(),faces=solid.faces.tolist()))
    return ddict_panels


def main(**kwargs):
    root = Path(kwargs.get("root", HERE)).resolve()
    force = kwargs.get("force", False)
    preview = kwargs.get("preview", False)
    config = root/"config/presentation/cover.yaml"
    if not config.is_file():
        return None
    options = yaml.safe_load(config.read_text(encoding="utf-8"))
    catalogue = json.loads((root/"output/units.json").read_text(encoding="utf-8"))
    kits = {b["id"]: b["plywood"] for b in catalogue if b.get("plywood")}
    script = HERE/"presentation/scripts/render_shelves.py"
    laser = next((b for b in catalogue if b["id"]==options["laser"]),None)
    if not laser:
        return None
    starter = json.loads((root/"parts"/laser["folder"]/(laser["prefix"]+"packing.json")).read_text(encoding="utf-8"))
    unit = starter["unit"]
    if [unit[k+"_mm"] for k in ("width","height","depth","thickness")]!=[300,250,150,3]:
        return None
    sources = [config, script, Path(__file__), HERE/"working_panels.py"]
    sources.append(root/"parts"/laser["folder"]/"working.yaml")
    for key in ("large", "small"):
        kit = kits.get(options[key])
        if not kit:
            return None
        folder = root/"parts"/kit["folder"]
        options[key+"_prefix"]=kit["prefix"]
        model = json.loads((folder/(kit["prefix"]+"packing.json")).read_text(encoding="utf-8"))
        unit = model["unit"]
        fields = ("width_mm","height_mm","depth_mm","plywood_thickness_mm",
                  "shelf_heights_mm","full_height_dividers_mm")
        if unit["dividers"] or [unit[k] for k in fields]!=options[key+"_interior"]:
            return None
        options[key] = kit["folder"]
        sources.extend([folder/(kit["prefix"]+"cut_list.csv"),folder/"brackets.csv"])
        for name in kit["bracket_ids"]:
            sources.extend([root/"parts"/name/"3dpr.stl",root/"parts"/name/"working.yaml"])
    digest = sha256()
    for file in sources:
        digest.update(file.read_bytes().replace(b"\r\n",b"\n") if file.suffix!=".stl" else file.read_bytes())
    fingerprint = digest.hexdigest()
    image = root/working_image_main.SOURCE
    stamp = image.with_suffix(".sha256")
    if image.exists() and not stamp.exists():
        return working_image_main.main_image_markdown(root=root,alt="Shelf units in use")
    cached = image.exists() and stamp.exists() and stamp.read_text().strip()==fingerprint
    if preview or force or not cached:
        blender = shutil.which("blender")
        if not blender:
            print("Cover needs Blender. Install Blender on PATH and run python working_cover.py.")
            return None
        work = root/"temporary/presentation"
        work.mkdir(exist_ok=True,parents=True)
        target = work/("preview.jpg" if preview else "cover.jpg")
        if preview:
            options.update(width_px=1280,height_px=800,samples=10)
        options.update(root=str(root),target=str(target))
        options.update(laser_panels=laser_meshes(parts=root/"parts",build=laser),
                       bolt_levels=starter["unit"]["shelf_heights_mm"] if starter["bolt_count"] else [],
                       cells=starter["cells"])
        for key in ("large","small"):
            nodes=json.loads((root/"parts"/options[key]/(options[key+"_prefix"]+"packing.json")).read_text(encoding="utf-8"))["brackets"]
            for n in nodes:
                meta=yaml.safe_load((root/"parts"/n["id"]/"working.yaml").read_text(encoding="utf-8"))
                from working_brackets import front_screws
                n["holes"]=front_screws(meta["bracket"])
            options[key+"_nodes"]=nodes
        recipe = work/"cover.json"
        recipe.write_text(json.dumps(options,indent=2),encoding="utf-8")
        subprocess.run([blender,"-b","--factory-startup","--python-exit-code","1",
                        "--python",str(script),"--",str(recipe)],cwd=root,check=True)
        if preview:
            return target
        image.parent.mkdir(exist_ok=True,parents=True)
        target.replace(image)
        stamp.write_text(fingerprint+"\n",encoding="ascii")
    return working_image_main.main_image_markdown(root=root,
        alt="Blender render of the desktop and full sheet plywood cubbies, with a teal 3 mm laser-cut organiser on top")


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview",action="store_true")
    parser.add_argument("--force",action="store_true")
    main(**vars(parser.parse_args()))
