"""Shared millimetre layout for the browser, population and workshop drawings."""
from math import isfinite
import re

PITCH = 15
GUIDE_DEPTH = 15
GUIDE_WALL = 1.5
GUIDE_CLEARANCE = 0.2  # Total allowance across the plywood thickness.
AXES = ("width", "height", "depth")


def laser_only(unit):
    """The laser thickness is inactive when plywood is explicitly selected."""
    return not unit.get("plywood_only", False) and unit.get("thickness_mm", 3) == 3


def number(value, field, low, high):
    if type(value) not in (float, int) or not low <= value <= high or not isfinite(value):
        raise ValueError(f"{field} must be between {low:g} and {high:g} mm.")
    return round(value, 4)


def label(value, field):
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= 60 or not value.isprintable():
        raise ValueError(f"Enter a {field} of 1–60 characters.")
    return value.strip()


def records(unit, key, limit):
    values = unit.get(key, [])
    if not isinstance(values, list) or len(values) > limit or not all(isinstance(v, dict) for v in values):
        raise ValueError(f"Expected up to {limit} entries in {key}.")
    return values


def normalise(**kwargs):
    unit = kwargs.get("unit", {})
    thickness = kwargs.get("thickness_mm", 3)
    clearance = kwargs.get("clearance_mm", 0.15)
    if not isinstance(unit, dict) or not re.fullmatch(r"[a-z][a-z0-9_]{0,29}", str(unit.get("id", ""))):
        raise ValueError("Use a short lowercase unit ID starting with a letter.")
    if not isinstance(unit.get("id"), str):
        raise ValueError("Invalid unit ID.")
    w = number(unit.get("width_mm"), "Width", 100, 5000)
    h = number(unit.get("height_mm"), "Height", 90, 5000)
    d = number(unit.get("depth_mm"), "Depth", 90, 2500)
    t = number(unit.get("thickness_mm", thickness), "Stock thickness", 3, 15)
    plywood = unit.get("plywood_only", False)
    long_clamps = unit.get("long_clamps", False)
    if type(long_clamps) is not bool:
        raise ValueError("long_clamps must be true or false.")
    if type(plywood) is not bool:
        raise ValueError("plywood_only must be true or false.")
    ply = number(unit.get("plywood_thickness_mm", 12), "Plywood thickness", 9, 18)
    c = number(unit.get("clearance_mm", clearance), "Total slot clearance", 0, 1)
    m6 = unit.get("m6_t_slots", True)
    holes = unit.get("open_m6_holes", False)
    if type(holes) is not bool:
        raise ValueError("open_m6_holes must be true or false.")
    if type(m6) is not bool:
        raise ValueError("m6_t_slots must be true or false.")
    levels = unit.get("shelf_heights_mm", [])
    if not isinstance(levels, list) or len(levels) > 100:
        raise ValueError("Use an array of up to 100 shelf heights.")
    levels = sorted(number(y, "Shelf centre", t, h-t) for y in levels)
    edges = [t/2, *levels, h-t/2]
    if any(b-a < t+12 for a, b in zip(edges, edges[1:])):
        raise ValueError("Leave at least 12 mm clear between shelf faces, including the caps.")
    ddict_dividers = []
    margin = ((37 if t > 10 else 32) + 4 if m6 else t + 12) + t/2
    full = unit.get("full_height_dividers_mm", [])
    if not isinstance(full, list) or len(full) > 100:
        raise ValueError("Use an array of full-height divider centres.")
    full = sorted(number(x, "Full divider centre", margin, w-margin) for x in full)
    for div in records(unit, "dividers", 250):
        row = div.get("row")
        if type(row) is not int or not 1 <= row < len(edges):
            raise ValueError(f"Use a divider row between 1 and {len(edges)-1}.")
        x = number(div.get("x_mm"), f"Row {row} divider centre", margin, w-margin)
        ddict_dividers.append(dict(row=row, x_mm=x))
    ddict_dividers.sort(key=lambda v: (v["row"], v["x_mm"]))
    ddict_items = []
    for item in records(unit, "items", 250):
        cube = item.get("cube_mm")
        if "volume_mm3" in item:
            cube = number(item["volume_mm3"], "Cube volume (mm³)", 1, 5000**3) ** (1/3)
        data = dict(name=label(item.get("name"), "box name"))
        for axis in AXES:
            key = axis + "_mm"
            data[key] = number(item.get(key, cube), f"{data['name']} {axis}", 1, 5000)
        if item.get("cell"):
            if not re.fullmatch(r"[1-9]\d*\.[1-9]\d*", str(item["cell"])):
                raise ValueError("Use row.column for a pinned box.")
            data["cell"] = str(item["cell"])
        ddict_items.append(data)
    return dict(id=unit["id"], name=label(unit.get("name"), "unit name"),
                width_mm=w, height_mm=h, depth_mm=d, thickness_mm=t, clearance_mm=c,
                plywood_only=plywood, plywood_thickness_mm=ply, long_clamps=long_clamps,
                m6_t_slots=m6, open_m6_holes=holes, shelf_heights_mm=levels, full_height_dividers_mm=full,
                dividers=ddict_dividers, items=ddict_items)


def pack(**kwargs):
    items = kwargs.get("items", [])
    cells = kwargs.get("cells", [])
    gap = kwargs.get("gap_mm", 2)
    # Pins, then the most constrained boxes. Break ties by decreasing volume.
    def priority(i):
        box = items[i]
        volume = box["width_mm"] * box["height_mm"] * box["depth_mm"]
        choices = sum(v["w"] >= box["width_mm"] and v["h"] >= box["height_mm"]
                      and v["d"] >= box["depth_mm"] for v in cells)
        return "cell" not in box, choices, -volume, i

    ddict_placed = []
    ddict_unplaced = []
    used = {cell["id"]: 0 for cell in cells}
    for i in sorted(range(len(items)), key=priority):
        box = items[i]
        candidates = []
        for cell in cells:
            key = cell["id"]
            if box.get("cell", key) != key:
                continue
            remain = cell["w"] - used[key] - box["width_mm"]
            spare = cell["h"] - box["height_mm"]
            if min(remain, spare, cell["d"] - box["depth_mm"]) >= -1e-8:
                waste = (remain + box["width_mm"])*cell["h"] - box["width_mm"]*box["height_mm"]
                candidates.append((waste, spare, key, cell))
        if not candidates:
            reason = "Pinned cell missing or full" if "cell" in box else "No space in this layout"
            ddict_unplaced.append(dict(index=i, reason=reason))
            continue
        _, _, key, cell = min(candidates)
        ddict_placed.append(dict(index=i, cell=key, x=cell["x"] + used[key], y=cell["y"],
                                 z=min(4, cell["d"]-box["depth_mm"])))
        used[key] += box["width_mm"] + gap
    # Centre each row of boxes within the available width.
    centres = {v["id"]: (v["w"] - used[v["id"]] + gap)/2 for v in cells}
    for p in ddict_placed:
        p["x"] += centres[p["cell"]]
    return ddict_placed, ddict_unplaced


def layout(**kwargs):
    unit = normalise(**kwargs)
    plywood = kwargs.get("plywood", False)
    reach = 2*GUIDE_DEPTH if unit["long_clamps"] else GUIDE_DEPTH
    w, h, d = (unit[a+"_mm"] for a in AXES)
    t = unit["plywood_thickness_mm"] if plywood else unit["thickness_mm"]
    # Allow a 12 mm envelope across a centred M6 hex nut. Keep boxes on
    # the stock surface and exclude the fastener strips at the two ends.
    bolts = not plywood and unit["m6_t_slots"] and unit["shelf_heights_mm"]
    inset = (37 if t > 10 else 32) if bolts and t < 12 else t
    levels = [t/2, *unit["shelf_heights_mm"], h-t/2]
    ddict_cells = []
    for row, (base, top) in enumerate(zip(levels, levels[1:]), 1):
        centres = sorted(unit["full_height_dividers_mm"] +
                         [v["x_mm"] for v in unit["dividers"] if v["row"] == row])
        boundaries = [t/2, *centres, w-t/2]
        for column, (left, right) in enumerate(zip(boundaries, boundaries[1:]), 1):
            if right-left < t+12:
                raise ValueError(f"Leave 12 mm clear between dividers in row {row}.")
            start = inset if column == 1 else left+t/2
            end = w-inset if column == len(boundaries)-1 else right-t/2
            ddict_cells.append(dict(id=f"{row}.{column}", x=start, y=base+t/2,
                                    w=end-start, h=top-base-t, d=d-reach if plywood else d))
    placed, unplaced = pack(items=unit["items"], cells=ddict_cells)
    if plywood:
        for item in placed:
            item["z"] += reach
    units = {a: round(unit[a+"_mm"]/PITCH, 6) for a in AXES}
    return dict(unit=unit, oobb=units, pitch_mm=PITCH, levels=levels, hardware_inset_mm=inset-t,
                cells=ddict_cells, placed=placed, unplaced=unplaced)

