"""Build editable multi-plate P1S projects using the OOBB print profile pipeline."""
from pathlib import Path
from functools import lru_cache
import shutil
import sys
from zipfile import ZipFile

import trimesh
import yaml

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/"components/print_profiles"))
from project_summary import SummaryPlate, PLATES_PER_FILE
from print_projects import publish_print_projects, slice_print_projects

SOURCE="https://github.com/oomlout/oomlout_oobb_part_cosmetic_nut_screw_adapter_version_5"
COSMETIC={
    "front_seat":"oobb_part_cosmetic_adapter_m3_5_screw_wood_12_mm_diameter_7_2_mm_depth_to_m6",
    "edge_seat":"oobb_part_cosmetic_adapter_m3_5_screw_wood_12_mm_diameter_4_2_mm_depth_to_flat",
    "cap":"oobb_part_cosmetic_cap_m3_5_screw_wood_14_mm_diameter_5_2_mm_depth_to_m6",
}


@lru_cache(maxsize=3)
def cosmetic(kind):
    return trimesh.load_mesh(HERE/"source_file/cosmetic"/(COSMETIC[kind]+".stl"))


def pack(**kwargs):
    # Keep the centred plate out of the P1S front-left exclusion rectangle.
    pieces=kwargs["pieces"]
    width=kwargs.get("width",240)
    height=kwargs.get("height",194)
    gap=kwargs.get("gap",4)
    groups=[]
    group=[]
    x=y=row=0
    for name,source,mesh in sorted(pieces,key=lambda p:-p[2].extents[1]):
        w,h,_=mesh.extents
        if w>width or h>height:
            raise ValueError(f"{name} exceeds the configured print area.")
        if x+w>width:
            x=0
            y+=row+gap
            row=0
        if y+h>height:
            groups.append(group)
            group=[]
            x=y=row=0
        obj=mesh.copy()
        obj.apply_translation([x,y,0]-obj.bounds[0])
        group.append((name,source,obj))
        x+=w+gap
        row=max(row,h)
    if group:
        groups.append(group)
    return groups


def project(**kwargs):
    root=Path(kwargs["root"]).resolve()
    record=kwargs["record"]
    plan=record["plywood"]
    identity=record["id"]
    folder=root/"parts"/identity
    template=root/"source_file/print_profiles/default.3mf"
    if not template.is_file():
        template.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(HERE/"source_file/print_profiles/default.3mf",template)
    clamps=[]
    screws=[]
    for i,n in enumerate(plan["brackets"],1):
        file="clamp_"+n["variant"]+".stl"
        clamps.append((f'{i:02} '+n["variant"].replace("_"," "),file,kwargs["meshes"][n["id"]]))
    for kind,source in COSMETIC.items():
        count=plan["print_counts"][kind]
        if count:
            file=kind+".stl"
            shutil.copyfile(HERE/"source_file/cosmetic"/(source+".stl"),folder/file)
            for i in range(count):
                screws.append((f'{kind.replace("_"," ")} {i+1:02}',file,cosmetic(kind)))
    guide="marking_guide.stl"
    shutil.copyfile(root/"parts"/plan["guide_id"]/"3dpr.stl",folder/guide)
    batches=[]
    for label,slot,items in (("Teal brackets",2,clamps),("Yellow seats and caps",3,screws)):
        for i,group in enumerate(pack(pieces=items),1):
            batches.append((f"{label} {i}",slot,group))
    plates=[]
    for i in range(0,len(batches),PLATES_PER_FILE-1):
        # Each file gets one reusable guide, even for very large custom builds.
        batch=batches[i:i+PLATES_PER_FILE-1]
        batch.append((f"Black marking guide {i//(PLATES_PER_FILE-1)+1}",1,
                      [("30 and 45 mm guide",guide,trimesh.load_mesh(folder/guide))]))
        for label,slot,group in batch:
            files=sorted({(folder/file).relative_to(root).as_posix() for _,file,_ in group})
            plates.append(SummaryPlate(part_id=identity,name=label,
                pieces=[(name,mesh) for name,_,mesh in group],source_stls=files,
                notes=label,filaments=[slot]*len(group),keep_layout=True))
    index,=publish_print_projects(plates=plates,template=template,repo_root=root,
        title=record["presentation_title"],full_catalogue=False)
    if kwargs.get("slice_profiles",False):
        slice_print_projects([index])
    data=yaml.safe_load(index.read_bytes())
    previews=[]
    for volume in data["files"]:
        with ZipFile(folder/volume["file"]) as archive:
            for plate in volume["plates"]:
                image=f'print_plate_{len(previews)+1:02}.png'
                (folder/image).write_bytes(archive.read(f'Metadata/plate_{plate["plate"]}.png'))
                previews.append(image)
    return dict(files=[v["file"] for v in data["files"]],plates=len(plates),
                previews=previews,objects=sum(len(p.pieces) for p in plates))


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description="Validate the make-all projects with Bambu Studio")
    parser.add_argument("--slice",action="store_true",required=True)
    parser.parse_args()
    ids=yaml.safe_load((HERE/"parts/shelf_ids.yaml").read_bytes())
    slice_print_projects([HERE/"parts"/key/"plates.yaml" for key in ids
                          if (HERE/"parts"/key/"plates.yaml").exists()])

