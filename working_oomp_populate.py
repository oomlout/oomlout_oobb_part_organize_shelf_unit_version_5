from pathlib import Path
from hashlib import sha256
import yaml

from oomp_populate_helper import build_oomp_id, write_extras



def manual_part(option, index):
    from webserver.config_app import TAXONOMY_FIELD_COUNT, taxonomy_key
    from webserver.services.taxonomy_builder import slugify
    part = dict(option)
    keys = [taxonomy_key(level) for level in range(1, TAXONOMY_FIELD_COUNT + 1)]
    # Taxonomy segments become folder names in write_extras.
    for key in keys:
        if part.get(key):
            part[key] = slugify(part[key])

    if not any(part.get(key) for key in keys):
        if part.get("type_name") == "hole_cover":
            segments = ["oobb", "part", "hole_cover"]
            for field in ("diameter", "depth", "hole_top_diameter"):
                if part.get(field) is not None:
                    segments.append(f"{slugify(part[field])}_mm_{field}")
        else:
            segments = ["manual", f"entry_{index}"]
        part.update(zip(keys, segments))

    if part.get("type_name") == "hole_cover":
        part.setdefault("oobb_type", "hole_cover")
    return part


def config_files(**kwargs):
    root = Path(kwargs.get("root", "."))
    files = [p for p in (root/"config").glob("*") if p.is_file() and p.suffix.lower() in (".yaml", ".yml")]
    return sorted(files, key=lambda p: (p.name!="shelves.yaml", p.name))


def revision(**kwargs):
    digest = sha256()
    files = config_files(**kwargs)
    for category in ("brackets","cutting"):
        stock = Path(kwargs.get("root","."))/f"config/{category}/stock.yaml"
        if stock.is_file():
            files.append(stock)
    for path in files:
        digest.update(path.name.encode())
        digest.update(path.read_text(encoding="utf-8-sig").encode())
    return digest.hexdigest()


def parse_units(text):
    try:
        data = yaml.safe_load(text)
    except (yaml.YAMLError, RecursionError) as error:
        raise ValueError("Invalid YAML. Check the indentation and field names.") from error
    if (not isinstance(data, dict) or not isinstance(data.get("units"), list)
            or not data["units"] or not all(isinstance(u, dict) for u in data["units"])):
        raise ValueError("A design file needs a non-empty units list.")
    return data["units"]


def read_units(**kwargs):
    ddict_units = []
    for path in config_files(**kwargs):
        for unit in parse_units(path.read_text(encoding="utf-8-sig")):
            ddict_units.append(unit)
    if not ddict_units:
        raise ValueError("Add a shelf YAML file to config/.")
    return ddict_units


def unit_segments(unit):
    import re
    label=re.sub("[^a-z0-9]+","_",unit["name"].strip().lower()).strip("_") or unit["id"]
    segments=["oobb","part","organize","shelf","unit",label]
    for axis in ("width","height","depth"):
        value=f'{unit[axis+"_mm"]:.4f}'.rstrip("0").rstrip(".").replace(".","d")
        segments.append(f"{value}_mm_{axis}")
    return segments


def package(**kwargs):
    plan=kwargs["plan"]
    mode=kwargs.get("mode","laser")
    result={k:v for k,v in plan.items() if k not in ("panels","shapes")}
    ddict_panels=[]
    for panel in plan["panels"]:
        ddict_panels.append(dict(panel,id=mode+"_"+panel["code"]))
    result["panels"]=ddict_panels
    return result


def declare(**kwargs):
    plan=kwargs["plan"]
    unit=plan["unit"]
    segments=unit_segments(unit)
    if kwargs.get("duplicate_name",False):
        segments[5]=unit["id"]
    part={f"taxonomy_{i}":value for i,value in enumerate(segments,1)}
    part["id"]=build_oomp_id(part)
    part["oobb_type"]="shelf_unit"
    part["oobb_details"]=dict(oobb_type="shelf_unit",run_scad=False,run_solidcraft=False,
                              run_dxf=True,pitch_mm=plan["pitch_mm"],unit_oobb=plan["oobb"])
    part["presentation_title"]=unit["name"]
    part["assembly"]=package(plan=plan)
    return part


def declare_brackets(**kwargs):
    from working_brackets import TYPES, LONG_TYPES, bracket, EDGE_RADIUS
    from working_layout import number, GUIDE_DEPTH
    sizes = kwargs.get("sizes", [9,12,15,18])
    fillet=kwargs.get("edge_radius_mm",EDGE_RADIUS)
    ddict_brackets = []
    for t in sorted(set(number(v, "Bracket stock", 9, 18) for v in sizes)):
        for long,kind in [(False,k) for k in TYPES]+[(True,k) for k in LONG_TYPES]:
            shape=bracket(kind=kind,plywood_thickness_mm=t,long_clamps=long,edge_radius_mm=fillet)
            depth=GUIDE_DEPTH+shape["thickness"]
            segments = ["oobb", "part", "organize", "shelf", "bracket", kind,
                        f"{t:g}_mm_stock".replace(".", "d"), "m6", f"{depth}_mm_depth"]
            if long:
                segments.insert(-1, f'long_{shape["outer_offset_mm"]}_mm_offset')
            part = {f"taxonomy_{i}": value for i, value in enumerate(segments, 1)}
            part["id"] = build_oomp_id(part)
            part["oobb_type"] = "shelf_bracket"
            part["oobb_details"] = dict(oobb_type="shelf_bracket",run_scad=False,run_solidcraft=False,
                                        run_brackets=True,plywood_thickness_mm=t,kind=kind,guide_depth_mm=GUIDE_DEPTH,long_clamps=long,edge_radius_mm=fillet)
            part["bracket"] = shape
            ddict_brackets.append(part)
    return ddict_brackets


def populate(**kwargs):
    from working_panels import design
    from working_layout import laser_only
    import working_plywood
    root = Path(kwargs.get("root", "."))
    from collections import Counter
    units = read_units(root=root)
    seen = set()
    ddict_parts = []
    stock = root/"config/brackets/stock.yaml"
    from working_brackets import EDGE_RADIUS
    config=yaml.safe_load(stock.read_text(encoding="utf-8-sig")) if stock.exists() else {}
    sizes=config.get("thicknesses_mm",[])
    fillet=config.get("edge_radius_mm",EDGE_RADIUS)
    sizes.extend(u.get("plywood_thickness_mm",12) for u in units if not laser_only(u))
    import working_guide
    guide_ids={}
    bracket_ids = {}
    for record in declare_brackets(sizes=sizes,edge_radius_mm=fillet):
        b = record["bracket"]
        bracket_ids[b["stock_mm"],b["kind"],b["long_clamps"]] = record["id"]
        ddict_parts.append(record)
        t=b["stock_mm"]
        if t not in guide_ids:
            segments=["oobb","part","organize","shelf","marking_guide",f"{t:g}_mm_stock".replace(".","d"),"30_mm_45_mm_marks"]
            guide={f"taxonomy_{i}":v for i,v in enumerate(segments,1)}
            guide["id"]=build_oomp_id(guide)
            guide["oobb_type"]="shelf_marking_guide"
            guide["oobb_details"]=dict(oobb_type="shelf_marking_guide",run_scad=False,run_solidcraft=False)
            guide["guide"]=working_guide.specification(stock_mm=t)
            guide_ids[t]=guide["id"]
            ddict_parts.append(guide)
    ddict_plans=[]
    for unit in units:
        ddict_plans.append(design(unit=unit))
    counts=Counter(tuple(unit_segments(plan["unit"])) for plan in ddict_plans)
    for plan in ddict_plans:
        unit=plan["unit"]
        if unit["id"] in seen:
            raise ValueError("Give each unit a different ID.")
        seen.add(unit["id"])
        assembly=declare(plan=plan,duplicate_name=counts[tuple(unit_segments(unit))]>1)
        ddict_parts.append(assembly)
        if laser_only(plan["unit"]):
            continue
        try:
            ply = working_plywood.design(unit=unit,edge_radius_mm=fillet)
        except ValueError as error:
            if plan["unit"]["plywood_only"]:
                raise
            assembly["plywood_error"] = str(error)
            continue
        for node in ply["brackets"]:
            node["id"] = bracket_ids[ply["unit"]["plywood_thickness_mm"],node["variant"],node["long_clamps"]]
        from working_brackets import front_screws
        front=sum(len(front_screws(ply["shapes"][n["variant"]])) for n in ply["brackets"])
        edge=sum(bool(n["edge_entry"]) for n in ply["brackets"])
        ply["guide_id"]=guide_ids[ply["unit"]["plywood_thickness_mm"]]
        ply["guide"]=working_guide.specification(stock_mm=ply["unit"]["plywood_thickness_mm"])
        ply["print_counts"]=dict(front_seat=front,edge_seat=edge,cap=front+edge,marking_guide=1)
        assembly["plywood"]=package(plan=ply,mode="plywood")
    if len({p["id"] for p in ddict_parts})!=len(ddict_parts):
        raise ValueError("Choose distinct shelf names for units with identical dimensions.")
    write_extras(ddict_parts, root=root)
    ids = [part["id"] for part in ddict_parts]
    (root / "parts_source/shelf_ids.yaml").write_text(yaml.safe_dump(ids), encoding="utf-8")
    return ids


def main(**kwargs):
    root = Path(kwargs.get("root", "."))
    if kwargs.get("run_shelf", bool(config_files(root=root))):
        return populate(**kwargs)

    # Preserve the manual queue for project_base's standalone CAD actions.
    from webserver.services.source_writer import load_manual_options
    parts = []
    parts.append({
        "width": 3,
        "height": 5,
        "depth": 27,
        "oobb_type": "shortener_inline",
        "taxonomy_1": "oobb",
        "taxonomy_2": "part",
        "taxonomy_3": "holder",
        "taxonomy_4": "electronic",
        "taxonomy_5": "wire",
        "taxonomy_6": "shortener_inline_oobb_type",
    })
    options = load_manual_options(Path("working_manual.yaml"))
    parts.extend(manual_part(option, index) for index, option in enumerate(options, start=1))

    for part in parts:
        if part.get("oobb_type"):
            details = {"run_scad": True, "run_solidcraft": False}
            details.update({key: value for key, value in part.items() if key != "oobb_details"})
            details.update(part.get("oobb_details", {}))
            part["oobb_details"] = details

    import working_oomp_populate_extra_detail
    working_oomp_populate_extra_detail.main(extras=parts)
    write_extras(parts)


if __name__ == "__main__":
    main()
