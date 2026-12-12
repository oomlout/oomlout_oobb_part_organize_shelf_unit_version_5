from pathlib import Path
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


def read_units(**kwargs):
    root = Path(kwargs.get("root", "."))
    config = root / "config/shelves.yaml"
    data = yaml.safe_load(config.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or not isinstance(data.get("units"), list) or not data["units"]:
        raise ValueError("config/shelves.yaml needs a non-empty units list.")
    return data["units"]


def declare(**kwargs):
    plan = kwargs["plan"]
    panel = kwargs.get("panel")
    unit = plan["unit"]
    role = panel["role"] if panel else "assembly"
    segments = ["oobb", "part", "organize", "shelf", "unit", unit["id"]]
    for axis in ("width", "height", "depth"):
        value = f'{unit[axis+"_mm"]:g}'.replace(".", "d")
        segments.append(f"{value}_mm_{axis}")
    segments.append(f'{unit["thickness_mm"]:g}_mm_stock'.replace(".", "d"))
    segments.append("m6" if unit["m6_t_slots"] else "glue")
    if unit["open_m6_holes"]:
        segments.append("open_holes")
    segments.append(panel["code"] if panel else role)
    part = {f"taxonomy_{i}": value for i, value in enumerate(segments, 1)}
    part["id"] = build_oomp_id(part)
    part["oobb_type"] = f"shelf_unit_{role}"
    part["oobb_details"] = dict(oobb_type=part["oobb_type"], run_scad=False,
                                run_solidcraft=False, run_dxf=True, pitch_mm=plan["pitch_mm"],
                                unit_oobb=plan["oobb"])
    if panel:
        part["panel"] = panel
    else:
        part["assembly"] = {k: v for k, v in plan.items() if k != "panels"}
    return part


def populate(**kwargs):
    from working_panels import design
    root = Path(kwargs.get("root", "."))
    units = read_units(root=root)
    seen = set()
    ddict_parts = []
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
    write_extras(ddict_parts, root=root)
    ids = [part["id"] for part in ddict_parts]
    (root / "parts_source/shelf_ids.yaml").write_text(yaml.safe_dump(ids), encoding="utf-8")
    return ids


def main(**kwargs):
    root = Path(kwargs.get("root", "."))
    if kwargs.get("run_shelf", (root / "config/shelves.yaml").exists()):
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
