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


def declare(**kwargs):
    plan = kwargs["plan"]
    panel = kwargs.get("panel")
    plywood = plan.get("plywood", False)
    unit = plan["unit"]
    role = panel["role"] if panel else "assembly"
    segments = ["oobb", "part", "organize", "shelf", "unit", unit["id"]]
    for axis in ("width", "height", "depth"):
        value = f'{unit[axis+"_mm"]:g}'.replace(".", "d")
        segments.append(f"{value}_mm_{axis}")
    stock = unit["plywood_thickness_mm"] if plywood else unit["thickness_mm"]
    segments.append(f'{stock:g}_mm_stock'.replace(".", "d"))
    segments.append("plywood" if plywood else "m6" if unit["m6_t_slots"] else "glue")
    if plywood and unit["long_clamps"] and not panel:
        segments.append("30_mm_grip")
    if unit["open_m6_holes"] and not plywood:
        segments.append("open_holes")
    segments.append(panel["code"] if panel else role)
    part = {f"taxonomy_{i}": value for i, value in enumerate(segments, 1)}
    part["id"] = build_oomp_id(part)
    part["oobb_type"] = f"shelf_unit_{role}"
    part["oobb_details"] = dict(oobb_type=part["oobb_type"], run_scad=False,
                                run_solidcraft=False, run_dxf=True, pitch_mm=plan["pitch_mm"],
                                unit_oobb=plan["oobb"])
    if panel:
        part["board" if plywood else "panel"] = panel
    else:
        part["plywood" if plywood else "assembly"] = {k: v for k, v in plan.items() if k not in ("panels","shapes")}
        mode = "plywood" if plywood else "laser cut"
        part["presentation_title"] = f'{unit["name"]} · {stock:g} mm {mode}'
        part["presentation_description"] = (
            f'{len(plan["panels"])} rectangular boards joined by {len(plan["brackets"])} printed front plates.'
            if plywood else f'{len(plan["panels"])} profiled panels with full-width top and bottom caps.')
    return part


def declare_brackets(**kwargs):
    from working_brackets import TYPES, LONG_TYPES, bracket
    from working_layout import number
    sizes = kwargs.get("sizes", [9,12,15,18])
    ddict_brackets = []
    for t in sorted(set(number(v, "Bracket stock", 9, 18) for v in sizes)):
        for reach,kind in [(15,k) for k in TYPES]+[(30,k) for k in LONG_TYPES]:
            segments = ["oobb", "part", "organize", "shelf", "bracket", kind,
                        f"{t:g}_mm_stock".replace(".", "d"), "m6", f"{reach+4}_mm_depth"]
            part = {f"taxonomy_{i}": value for i, value in enumerate(segments, 1)}
            part["id"] = build_oomp_id(part)
            part["oobb_type"] = "shelf_bracket"
            part["oobb_details"] = dict(oobb_type="shelf_bracket",run_scad=False,run_solidcraft=False,
                                        run_brackets=True,plywood_thickness_mm=t,kind=kind,guide_depth_mm=reach)
            part["bracket"] = bracket(kind=kind,plywood_thickness_mm=t,guide_depth_mm=reach)
            ddict_brackets.append(part)
    return ddict_brackets


def populate(**kwargs):
    from working_panels import design
    from working_layout import laser_only
    import working_plywood
    root = Path(kwargs.get("root", "."))
    units = read_units(root=root)
    seen = set()
    ddict_parts = []
    stock = root/"config/brackets/stock.yaml"
    sizes = yaml.safe_load(stock.read_text(encoding="utf-8-sig"))["thicknesses_mm"] if stock.exists() else []
    sizes.extend(u.get("plywood_thickness_mm",12) for u in units if not laser_only(u))
    bracket_ids = {}
    for record in declare_brackets(sizes=sizes):
        b = record["bracket"]
        bracket_ids[b["stock_mm"],b["kind"],b["guide_depth_mm"]] = record["id"]
        ddict_parts.append(record)
    for unit in units:
        plan = design(unit=unit)
        if unit["id"] in seen:
            raise ValueError("Give each unit a different ID.")
        seen.add(unit["id"])
        assembly = declare(plan=plan)
        assembly["panel_ids"] = []
        ddict_parts.append(assembly)
        for panel in plan["panels"]:
            part = declare(plan=plan, panel=panel)
            part["assembly_id"] = assembly["id"]
            assembly["panel_ids"].append(part["id"])
            ddict_parts.append(part)
        if laser_only(plan["unit"]):
            continue
        try:
            ply = working_plywood.design(unit=unit)
        except ValueError as error:
            if plan["unit"]["plywood_only"]:
                raise
            assembly["plywood_error"] = str(error)
            continue
        for node in ply["brackets"]:
            node["id"] = bracket_ids[ply["unit"]["plywood_thickness_mm"],node["variant"],node["grip_mm"]]
        kit = declare(plan=ply)
        kit["panel_ids"] = []
        assembly["plywood_id"] = kit["id"]
        ddict_parts.append(kit)
        for board in ply["panels"]:
            part = declare(plan=ply,panel=board)
            part["assembly_id"] = kit["id"]
            kit["panel_ids"].append(part["id"])
            ddict_parts.append(part)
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
