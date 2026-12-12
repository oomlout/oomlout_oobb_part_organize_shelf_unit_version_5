"""OOBB directory navigation and marked documentation for all active records."""
from collections import Counter
from html import escape
import json
import os
from pathlib import Path
import re
import shutil
from uuid import uuid4
from urllib.parse import quote
import yaml

import working_assembly
import working_cover

START="<!-- oobb-presentation:start -->"
END="<!-- oobb-presentation:end -->"
NOTICE="AI-generated CAD images and instructions. Errors possible."
ORIGIN=("This is an entirely AI-generated coding project. The generated outputs are included and usually work, "
        "but the main purpose of publishing it is to give others a starting point for modifying the project with their own AI tools.")
SITE="https://oomlout.github.io/oomlout_oobb_part_organize_shelf_unit_version_5/"


def block(path,body):
    previous=path.read_text(encoding="utf-8") if path.exists() else ""
    new=START+"\n"+body.rstrip()+"\n"+END
    if START not in previous and END not in previous:
        return new+"\n"+("\n"+previous if previous else "")
    if previous.count(START)!=1 or previous.count(END)!=1 or previous.index(END)<previous.index(START):
        raise ValueError(f"Invalid documentation markers in {path}")
    return previous.split(START)[0]+new+previous.split(END)[1]


def archive_changed_tree(root,ids):
    """Keep the previous navigation intact if a new shelf changes the taxonomy."""
    root=root.resolve()
    nav=root/"navigation_oobb"
    if not nav.exists():
        return
    if nav.resolve()!=nav:
        raise ValueError("Expected a local navigation directory.")
    current={p.read_text(encoding="utf-8").strip() for p in nav.rglob("oomp_id.txt")}
    if current==set(ids):
        return
    backup=root/"working-backups"/("navigation-"+uuid4().hex)
    if not backup.resolve().is_relative_to(root):
        raise ValueError("The navigation backup must remain within the project.")
    backup.parent.mkdir(exist_ok=True)
    nav.rename(backup)


def name(s):
    text=escape(s).replace("|","&#124;").replace("[","&#91;").replace("]","&#93;")
    text=text.replace("<!--","&lt;!--")
    return text


def url(here,target):
    rel=os.path.relpath(target,here).replace(os.sep,"/")
    return quote(rel,safe="/._-")+("/" if target.suffix=="" else "")


def sort_key(s):
    return tuple((0,float(x.replace("d","."))) if i%2 else (1,x)
                 for i,x in enumerate(re.split(r"(\d+(?:d\d+)?)",s)))


def readable(s):
    text=re.sub(r"(?<=\d)d(?=\d)",".",s).replace("_"," ")
    return {"unit":"Shelf units","bracket":"Printable clamps","m6":"M6","oobb":"OOBB",
            "corner l":"Corner L","corner l mirror":"Mirror L","tee t":"T clamp"}.get(text,text.capitalize())


def part_page(**kwargs):
    rec=kwargs["record"]
    here=kwargs["here"]
    root=kwargs["root"]
    records=kwargs["records"]
    nav=kwargs["nav"]
    key=rec["id"]
    folder=root/"parts"/key
    def link(target):
        return url(here,target)
    def file(path):
        return link(folder/path)
    def part(pid):
        return link(root/"parts"/pid)
    details=[]
    inventory=[]
    actions=[]
    if "guide" in rec:
        g=rec["guide"]
        title=f'Marking guide · {g["stock_mm"]:g} mm plywood'
        desc="A reusable fork locates the adjoining board centreline on the outside sheet."
        details.extend([("Marks","30 and 45 mm from the plywood front"),("Pencil holes","Ø2.4 mm"),("Fork opening",f'{g["slot_mm"]:g} mm')])
        inventory.append(f'[Black marking guide]({file("3dpr.stl")})')
        actions.append("Before fitting screws, slide the fork over the upright arm of an L or T. Seat the stop against the front plate and the foot against the sheet. Mark through either hole, then remove the guide.")
    elif "bracket" in rec:
        p=rec["bracket"]
        reach=p["guide_depth_mm"]
        title=("Long " if p["long_clamps"] else "Short ")+f'{working_assembly.TYPES[p["kind"]]} · {p["stock_mm"]:g} mm plywood · {reach} mm grip'
        desc=f'{len(p["circles"])} front fixing positions. The outside edges have a {p["edge_radius_mm"]:g} mm radius. The plywood seats meet at 90°.'
        details.extend([("Grip",f"{reach} mm"),("Overall depth",f'{reach+p["thickness"]} mm'),
                        ("Channel",f'{p["stock_mm"]+p["clearance_mm"]:g} mm'),("Wall","1.5 mm"),
                        ("Hole offset",f'{p["outer_offset_mm"]:g} mm on every arm'),
                        ("Front holes",f'{len(p["circles"])} × Ø6.6 mm')])
        inventory.append(f'[Printable clamp]({file("3dpr.stl")}) · [OpenSCAD model]({file("3dpr.scad")})')
        if p["kind"]=="tee_t":
            from working_adapter_diagram import stem
            base=root/"output/brackets"/stem(p["stock_mm"])
            inventory.append(f'[Short and long T dimensions]({link(base.with_suffix(".png"))}) · [Printable diagram]({link(base.with_suffix(".pdf"))})')
        actions.append("Print the flat front face down, with the guide walls pointing up. Check a trial fit on the actual sheet.")
        if p["edge_hole"]:
            details.append(("Edge hole","Ø6.6 mm at 7.5 mm behind the front"))
            actions.append("Align the outside bore with the continuous board. The screw passes through it into the adjoining board edge. Test the pilot and avoid intersecting the front screws.")
            if p["kind"].startswith("corner"):
                actions.append("Use this orientation at the "+("bottom right and top left." if p["kind"].endswith("mirror") else "bottom left and top right."))
        else:
            actions.append("Use the front fixing positions only. Verify the fit and fixings on scrap before assembly.")
    else:
        model=rec["assembly"]
        u=model["unit"]
        info=kwargs["build_by_id"][u["id"]]
        dims=" × ".join(f'{u[k+"_mm"]:g}' for k in ("width","height","depth"))+" mm"
        title=name(rec["presentation_title"])+" · "+dims
        desc=f'[Assembly guide]({file("assembly_instructions.pdf")}) · [Offline viewer]({file("assembly_instructions.html")}) · [Design YAML]({file("shelf.yaml")})'
        details.extend([("Width × height × depth",dims),("15 mm OOBB units"," × ".join(f'{model["oobb"][k]:g}' for k in ("width","height","depth")))])
        modes=[(False,info)]
        if info.get("plywood"):
            modes.append((True,info["plywood"]))
        for ply,kit in sorted(modes,key=lambda pair:pair[1]["prefix"]):
            prefix=kit["prefix"]
            model=rec["plywood" if ply else "assembly"]
            manifest=json.loads((folder/(prefix+"assembly_manifest.json")).read_text(encoding="utf-8"))
            mode="Plywood" if ply else "Laser"
            stock=u["plywood_thickness_mm" if ply else "thickness_mm"]
            details.append((mode+" stock",f"{stock:g} mm"))
            base="plywood" if ply else "laser_flat"
            inventory.append(f'**{mode} · {stock:g} mm** · [Assembly image]({file(prefix+"image.png")}) · [DXF]({file(base+".dxf")}) · [SVG]({file(base+".svg")}) · [Cut list]({file(prefix+"cut_list.csv")}) · [SCAD]({file(prefix+"assembly.scad")}) · [Packing]({file(prefix+"packing.json")})')
            inventory.append(manifest["hardware"])
            if ply:
                details.append(("Clamp grip","15 mm"))
                details.append(("Arm hole offset","30 mm" if u["long_clamps"] else "15 mm"))
                details.append(("Bambu Studio",f'{kit["project"]["plates"]} plates · {kit["project"]["objects"]} objects'))
                for project in kit["project"]["files"]:
                    inventory.append(f'[Open {project}]({file(project)}) · [Plate inventory]({file("plates.yaml")}) · [Fixing positions]({file("brackets.csv")})')
                inventory.append(" ".join(f'<img src="{file(img)}" width="180" alt="Print plate {number}">' for number,img in enumerate(kit["project"]["previews"],1)))
                counts=kit["print_counts"]
                inventory.append(f'Teal brackets, {counts["front_seat"]} sleeved seats, {counts["edge_seat"]} flat seats, {counts["cap"]} yellow caps and one [black marking guide]({part(model["guide_id"])}) per project. Use 3.5 mm wood screws. [Cosmetic adapter source](https://github.com/oomlout/oomlout_oobb_part_cosmetic_nut_screw_adapter_version_5)')
                actions.append(f'[Guide on the joint]({file("marking_guide.png")})')
                for pid,n in Counter(node["id"] for node in model["brackets"]).items():
                    kind=records[pid]["bracket"]["kind"]
                    inventory.append(f'{n} × [{working_assembly.TYPES[kind]}]({file("clamp_"+kind+".stl")}) · [Library record]({part(pid)})')
                if info.get("cutting") is not None:
                    inventory.append(f'For this shelf alone use its [cutting plan]({file("cutting.pdf")}), [board list]({file("cutting_pieces.csv")}), [store cuts]({file("cutting_store.csv")}), [CNC divisions]({file("cutting_cnc.csv")}) and [labels]({file("labels.pdf")}). The [combined stock plan]({link(root/"output/pdf/cutting.pdf")}) has its own labels.')
            rows=["Panel | Length × depth (mm) | Files","---|---|---"]
            for board in model["panels"]:
                pid=board["id"]
                code=manifest["piece_labels"].get(pid,"")
                rows.append(f'{code} {board["code"].replace("_"," ")} | {board["length"]:g} × {board["depth"]:g} | [DXF]({file(pid+".dxf")}) · [SVG]({file(pid+".svg")}) · [View]({file(pid+".png")})')
            inventory.append("\n".join(rows))
            actions.extend([f'**{mode}** · [Printable guide]({file(prefix+"assembly_instructions.pdf")}) · [Offline viewer]({file(prefix+"assembly_instructions.html")})',manifest["preparation"]])
            actions.append("\n".join(f'{i}. {step["text"]}' for i,step in enumerate(manifest["steps"],1)))
            if ply:
                states=["fit","front"]+(["edge"] if u["long_clamps"] else [])+["done"]
                actions.append(" ".join(f'<img src="{file("fixing_"+state+".png")}" width="150" alt="{state}">' for state in states))
        actions.append("Load capacity, rear restraint and edge fixings have not been physically tested.")
    raw=(folder/"working.yaml").read_text(encoding="utf-8").strip()
    fence=chr(96)*max(3,1+max((len(s) for s in re.findall(chr(96)+"+",raw)),default=0))
    image="image_400.png" if (folder/"image_400.png").exists() else "image.png"
    body=[f"# {title}",NOTICE,"## Summary",desc,ORIGIN,f'[![{title}]({file(image)})]({file("image.png")})',
          "## Details","Full OOMP ID  \n"+chr(96)+key+chr(96),
          f'[Part folder]({part(key)}) · [OOBB navigation]({link(nav)}) · [Open planner]({SITE})',
          "Field | Value\n---|---\n"+"\n".join(f"{a} | {b}" for a,b in details),
          "<details>\n<summary>Full part metadata</summary>\n\n"+fence+"yaml\n"+raw+"\n"+fence+"\n\n</details>",
          "## Parts","\n\n".join(inventory),
          "## Assembly",*actions]
    return "\n\n".join(body)+"\n"


def landing(**kwargs):
    root=kwargs["root"]
    builds=kwargs["builds"]
    cover=kwargs["cover"]
    records=kwargs["records"]
    lines=["# OOBB shelf planner",NOTICE,"## Summary",
           "Design a shelf around the things you want to store. Set the outside size, place dividers and try boxes in each compartment. Export YAML for a laser-cut build or a plywood frame with printed clamps.",
           f'[**Open the shelf planner**]({SITE}) · [Offline HTML](output/shelf_planner.html) · [Cutting and assembly guide](output/pdf/assembly.pdf)']
    if cover:
        lines.append(cover)
        examples=[]
        for b in builds:
            if b["id"] in ("desktop","full_sheet","workshop"):
                kit=b.get("plywood") or b
                examples.append(f'[{name(b["name"])}](parts/{kit["folder"]}/)')
        lines.append("Blender studio render with "+", ".join(examples)+". Contents and plinth illustrate scale.")
    else:
        folder=builds[0]["folder"]
        lines.append(f'[![Representative CAD assembly](parts/{folder}/image_400.png)](parts/{folder}/)')
    lines.extend([ORIGIN,"## Details",
        f'[Browse {len(records)} parts and assemblies]({url(root,kwargs["nav"])}) by shelf design or clamp shape. Dimensions are in millimetres. One OOBB unit is 15 mm.',
        "Use **Download YAML** in the browser. Add the file to the config folder or import it in the local planner. Run "+chr(96)+"python action_make_all.py"+chr(96)+" to regenerate the files."])
    if (root/"GUIDE.md").exists():
        lines.append("[Setup and configuration](GUIDE.md) · [Start the local planner](action_run_server.bat) · [Regeneration notes](presentation/)")
    lines.extend(["## Parts","The 3 mm laser organiser uses slots, tabs and optional M6 nut traps. Plywood versions use rectangular boards with 15 mm grip clamps with short or long faces. The long L and T clamps accept an edge screw. Crosses use front fixings only."])
    if any(b["cutting"] is not None for b in builds):
        lines.append("[Stock plan](output/pdf/cutting.pdf) · [1.5 × 1 inch labels](output/pdf/labels.pdf) · [Clamp library](output/brackets.md)")
    lines.extend(["## Assembly","Choose a build for illustrated steps, a panel list and a printable booklet. Check joint fit and restraint before use. Load capacity is untested.",
                  "Shelf | Part folder | Offline viewer | Print guide\n---|---|---|---"])
    rows=[]
    for b in builds:
        path="parts/"+b["folder"]+"/"
        u=records[b["folder"]]["assembly"]["unit"]
        dims=" × ".join(f'{u[k+"_mm"]:g}' for k in ("width","height","depth"))
        rows.append(f'[<img src="{path}image_400.png" width="118" alt="{name(b["name"])}">]({path}) | [{name(b["name"])} · {dims} mm]({path}) | [HTML]({path}assembly_instructions.html) | [PDF]({path}assembly_instructions.pdf)')
    lines[-1]+="\n"+"\n".join(rows)
    return "\n\n".join(lines)


def main(**kwargs):
    root=Path(kwargs.get("root",".")).resolve()
    parts=root/"parts"
    ids=yaml.safe_load((parts/"shelf_ids.yaml").read_text(encoding="utf-8"))
    records={key:yaml.safe_load((parts/key/"working.yaml").read_text(encoding="utf-8")) for key in ids}
    builds=json.loads((root/"output/units.json").read_text(encoding="utf-8"))
    build_by_id={b["id"]:b for b in builds}
    tree={}
    for key,rec in records.items():
        levels=[rec.get("taxonomy_"+str(i)) for i in range(1,16)]
        levels=[s for s in levels if s]
        if rec["id"]!=key or "_".join(levels)!=key or not all(re.fullmatch("[a-z0-9_]+",s) for s in levels):
            raise ValueError(f"Invalid taxonomy {key}")
        branch=tree
        for level in levels[:-1]:
            branch=branch.setdefault(level,{})
        if levels[-1] in branch:
            raise ValueError("Duplicate navigation path")
        branch[levels[-1]]=key
    start=root/"navigation_oobb"
    def destination(folder,node):
        while isinstance(node,dict) and len(node)==1:
            k,node=next(iter(node.items()))
            folder=folder/k
        return parts/node if isinstance(node,str) else folder
    nav=destination(start,tree)
    for page in [root/"README.md"]+[parts/key/"README.md" for key in ids]:
        block(page,"")
    cover=working_cover.main(root=root)
    working_assembly.main(root=root,records=records,builds=builds,cover=cover)
    from working_catalogue import sync_unit_files
    sync_unit_files(root=root,builds=builds)
    def body(key,here):
        return part_page(root=root,here=here,record=records[key],records=records,nav=nav,build_by_id=build_by_id)
    ddict_catalogue=[]
    def visit(node,folder):
        folder.mkdir(exist_ok=True,parents=True)
        if isinstance(node,str):
            content=body(node,folder)
            (folder/"oomp_id.txt").write_text(node+"\n",encoding="utf-8")
            record=records[node]
            if "bracket" in record or "guide" in record:
                shutil.copyfile(parts/node/"3dpr.stl",folder/"3dpr.stl")
            elif "plywood" in record:
                for project in build_by_id[record["assembly"]["unit"]["id"]]["plywood"]["project"]["files"]:
                    shutil.copyfile(parts/node/project,folder/project)
            ddict_catalogue.append(dict(id=node,path=folder.relative_to(root).as_posix()))
        else:
            lines=["# "+("OOBB shelf navigation" if folder==start else readable(folder.name)),"",
                   "[Parent](../) · [Project]("+url(folder,root)+")",""]
            for key in sorted(node,key=sort_key):
                child=node[key]
                target=destination(folder/key,child)
                text=readable(key)
                if target.parent==parts and "assembly" in records[target.name]:
                    unit=records[target.name]["assembly"]["unit"]
                    text=name(unit["name"])+" · "+" × ".join(f'{unit[k+"_mm"]:g}' for k in ("width","height","depth"))+" mm"
                elif target.parent==parts and isinstance(child,dict):
                    text+=" · "+readable(records[target.name]["taxonomy_5"])
                lines.append(f"- [{text}]({url(folder,target)})")
                visit(child,folder/key)
            content="\n".join(lines)+"\n"
        (folder/"README.md").write_text(content,encoding="utf-8")
    archive_changed_tree(root,ids)
    visit(tree,start)
    for key in ids:
        page=parts/key/"README.md"
        page.write_text(block(page,body(key,page.parent)),encoding="utf-8")
    page=root/"README.md"
    page.write_text(block(page,landing(root=root,nav=nav,cover=cover,builds=builds,records=records)),encoding="utf-8")
    (root/"presentation").mkdir(exist_ok=True)
    (root/"presentation/catalogue.json").write_text(json.dumps(ddict_catalogue,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
