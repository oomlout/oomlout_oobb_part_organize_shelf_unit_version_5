"""Check local OOBB documentation and printing contracts after make-all."""
from pathlib import Path
import json
import re
from urllib.parse import unquote

import fitz
import yaml

from working_navigation import START, END
from working_cutting_pdf import dims


def check_labels(path,plan):
    outputs=[]
    for s in plan["steps"]:
        outputs.extend((s["first"],s["second"]))
    for p in plan["finished"]:
        if p["id"]==p["sheet"]:
            outputs.append(p)
    with fitz.open(path) as labels:
        assert len(labels)==len(outputs)==len(plan["labels"]),path
        for page,p,spec in zip(labels,outputs,plan["labels"]):
            assert (page.rect.width,page.rect.height)==(108,72)
            text=page.get_text()
            assert p["id"]==spec["id"] and p["id"] in text
            assert dims(p)+" mm" in text,(p,text)
            assert all(0<=w[0] and w[2]<=108 and 0<=w[1] and w[3]<=72 for w in page.get_text("words")),p
    return len(outputs)


def main(**kwargs):
    root=Path(kwargs.get("root",Path(__file__).resolve().parent)).resolve()
    parts=root/"parts"
    ids=yaml.safe_load((parts/"shelf_ids.yaml").read_text(encoding="utf-8"))
    catalogue=json.loads((root/"presentation/catalogue.json").read_text(encoding="utf-8"))
    leaves={p["id"]:root/p["path"] for p in catalogue}
    assert len(catalogue)==len(ids) and set(leaves)==set(ids)
    assert set((root/"navigation_oobb").rglob("oomp_id.txt"))=={p/"oomp_id.txt" for p in leaves.values()}
    pages=[root/"README.md",root/"output/README.md",root/"output/brackets.md"]
    for extra in ("GUIDE.md","presentation/README.md"):
        if (root/extra).exists():
            pages.append(root/extra)
    pages.extend((root/"navigation_oobb").rglob("README.md"))
    builds=json.loads((root/"output/units.json").read_text(encoding="utf-8"))
    from working_oomp_populate import read_units, revision
    expected=[u["id"] for u in read_units(root=root)]
    assert [b["id"] for b in builds]==expected, "Shelf catalogue does not match the configuration"
    current=revision(root=root)
    assert all(b["revision"]==current for b in builds), "Planner index is stale"
    assert {b["folder"] for b in builds}=={k for k in ids if "_shelf_unit_" in k}
    for build in builds:
        folder=parts/build["folder"]
        assert (root/"parts_source"/build["folder"]/"working.yaml").is_file()
        for filename in json.loads((folder/"files.json").read_text(encoding="utf-8")):
            assert (folder/filename).stat().st_size>0,folder/filename
    kits=0
    for key,leaf in leaves.items():
        folder=parts/key
        page=folder/"README.md"
        pages.append(page)
        source=page.read_text(encoding="utf-8")
        assert source.count(START)==source.count(END)==1 and key in source
        assert re.findall("^## (.*)$",source.split(START)[1].split(END)[0],re.M)==["Summary","Details","Parts","Assembly"]
        assert (leaf/"oomp_id.txt").read_text().strip()==key
        record=yaml.safe_load((folder/"working.yaml").read_text(encoding="utf-8"))
        if "bracket" in record or "guide" in record:
            assert (leaf/"3dpr.stl").read_bytes()==(folder/"3dpr.stl").read_bytes()
        if "assembly" not in record:
            continue
        build=next(b for b in builds if b["folder"]==key)
        assert key.endswith("_mm_depth") and all(not record[f"taxonomy_{i}"] for i in range(10,16))
        for mode,kit in (("assembly",build),("plywood",build.get("plywood"))):
            if not kit:
                continue
            kits+=1
            model=record[mode]
            prefix=kit["prefix"]
            manifest=json.loads((folder/(prefix+"assembly_manifest.json")).read_text(encoding="utf-8"))
            assert sorted(kit["panels"])==sorted(k for s in manifest["steps"] for k in s["ids"])
            if mode=="plywood":
                from working_3mf import COSMETIC
                from p1s_print_kit import validate_kit_archive
                from hashlib import sha256
                from collections import Counter
                from zipfile import ZipFile
                index=yaml.safe_load((folder/"plates.yaml").read_bytes())
                total=Counter()
                assert not (folder/"3dpr.stl").exists()
                for volume in index["files"]:
                    path=folder/volume["file"]
                    assert (leaf/path.name).read_bytes()==path.read_bytes()
                    assert volume["sha256"]==sha256(path.read_bytes()).hexdigest()
                    slots=Counter(obj["filament"] for plate in volume["plates"] for obj in plate["objects"])
                    assert slots[1]==1
                    total.update(slots)
                    validate_kit_archive(path,count=sum(slots.values()))
                    with ZipFile(path) as z:
                        profile=json.loads(z.read("Metadata/project_settings.config"))
                        assert profile["filament_colour"][:3]==["#000000","#00B1B7","#FEC600"]
                assert total[2]==len(model["brackets"])
                assert total[3]==sum(model["print_counts"][k] for k in COSMETIC)
                assert sorted(i for s in manifest["steps"] for i in s["clamp_indices"])==list(range(len(model["brackets"])))
                for step in manifest["steps"]:
                    if step["clamp_indices"]:
                        assert (folder/step["screw_detail"]).is_file()
                if build["cutting"] is not None:
                    plan=json.loads((folder/"cutting_plan.json").read_text(encoding="utf-8"))
                    check_labels(folder/"labels.pdf",plan)
                    assert manifest["piece_labels"]=={p["part_id"].split("/")[-1]:p["id"] for p in plan["finished"]}
            with fitz.open(folder/(prefix+"assembly_instructions.pdf")) as pdf:
                assert len(pdf)==len(manifest["pages"]) and len(pdf)%4==0
                assert "Cut list" in pdf[2].get_text()
                assert (folder/(prefix+"assembly_instructions.html")).read_text(encoding="utf-8").count("data:image/jpeg")==1
    count=0
    for page in pages:
        text=page.read_text(encoding="utf-8")
        text=re.sub(r"<details>.*?</details>","",text,flags=re.S)
        for dest in re.findall(r"\]\(([^)]+)\)",text)+re.findall(r'<img src="([^"]+)"',text):
            if dest.startswith(("https://","http://","#")):
                continue
            count+=1
            assert (page.parent/unquote(dest)).exists(),(page,dest)
    out=root/"output"
    labels=0
    with fitz.open(out/"pdf/assembly.pdf") as book:
        assert [entry[1] for entry in book.get_toc()][-len(builds):]==[b["name"] for b in builds]
    plywood=[b for b in builds if b.get("cutting") is not None]
    if plywood:
        plan=json.loads((out/"cutting/plan.json").read_text(encoding="utf-8"))
        labels=check_labels(out/"pdf/labels.pdf",plan)
        expected=sorted(b["folder"]+"/"+pid for b in plywood for pid in b["plywood"]["panels"])
        assert sorted(p["part_id"] for p in plan["finished"])==expected, "Shared panel list is incomplete"
        with fitz.open(out/"pdf/cutting.pdf") as book:
            shown=0
            for page in book:
                if "Check the finished set" in page.get_text():
                    shown+=len(page.get_image_info())
            assert shown==len(plywood),f"Finished set shows {shown} of {len(plywood)} units"
    print(f"{len(ids)} records, {kits} builds, {count} local links and {labels} shared labels checked.")


if __name__=="__main__":
    main()
