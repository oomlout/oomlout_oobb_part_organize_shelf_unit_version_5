"""Profiles in local (length, depth) coordinates. Extrude by stock thickness."""
from shapely.geometry import box, Point, Polygon
from shapely.ops import unary_union

from working_layout import layout, PITCH


def tab_positions(**kwargs):
    depth = kwargs.get("depth_mm", 150)
    row = kwargs.get("row", 0)
    # Always measure from the front datum, including on non-grid depths.
    stations = int(depth // PITCH)
    first = max(1, stations // 5)
    last = stations - first
    if not row:
        return first*PITCH, last*PITCH
    # Dividers above and below the same shelf use different through slots.
    if row % 2:
        return first*PITCH, (last-1)*PITCH
    return (first+1)*PITCH, last*PITCH


def panel(**kwargs):
    role = kwargs.get("role", "shelf")
    code = kwargs.get("code", "s01")
    origin = kwargs.get("origin", [0, 0])
    length = kwargs.get("length_mm", 300)
    depth = kwargs.get("depth_mm", 150)
    thickness = kwargs.get("thickness_mm", 3)
    row = kwargs.get("row", 0)
    clearance = kwargs.get("clearance_mm", 0.15)
    slots = kwargs.get("slots", [])
    bolt_length = kwargs.get("bolt_length_mm", 0)
    hole_diameter = kwargs.get("hole_diameter_mm", 6.6)
    tab_width = kwargs.get("tab_width_mm", 6)
    crossings = kwargs.get("crossings", [])
    open_holes = kwargs.get("open_m6_holes", False)
    cap = kwargs.get("cap", False)
    nut_width = kwargs.get("nut_width_mm", 10.5)
    nut_depth = kwargs.get("nut_depth_mm", 5.6)

    t, d, r = thickness, depth, hole_diameter/2
    ddict_circles = []
    cuts = []
    if cap:
        body = box(0, 0, length, d)
        # The side tongues reach the outer face. Open the matching slots
        # to the ends of the caps, keeping every outer face flush.
        if not open_holes:
            for v in tab_positions(depth_mm=d):
                for edge, sign in ((0, 1), (length, -1)):
                    cuts.append(box(edge, v-tab_width/2,
                                    edge+sign*(t+clearance/2), v+tab_width/2))
    else:
        body = box(t, 0, length-t, d)
        if not open_holes:
            half_tab = (tab_width-clearance)/2
            for v in tab_positions(depth_mm=d, row=row):
                body = body.union(box(0, v-half_tab, length, v+half_tab))
        if bolt_length and role == "shelf":
            # Bolt enters from the outside face. Leave 2 mm beyond its tip.
            mid = d/2
            pocket = bolt_length - nut_depth - 3
            for edge, sign in ((0, 1), (length, -1)):
                cuts.append(box(edge, mid-r, edge+sign*(bolt_length+2), mid+r))
                cuts.append(box(edge+sign*pocket, mid-nut_width/2,
                                edge+sign*(pocket+nut_depth), mid+nut_width/2))
    for u, neighbour in slots:
        for v in tab_positions(depth_mm=d, row=neighbour):
            if open_holes:
                ddict_circles.append(dict(x=u, y=v, r=r))
            else:
                a, b = (t+clearance)/2, tab_width/2
                cuts.append(box(u-a, v-b, u+a, v+b))
        if bolt_length and role == "side":
            ddict_circles.append(dict(x=u, y=d/2, r=r))
    # Insert the vertical from the front. Its rear notch meets the front
    # notch of each intermediate shelf at the depth centreline.
    for u in crossings:
        a = (t+clearance)/2
        near, far = (0, d/2+clearance/2) if role == "shelf" else (d/2-clearance/2, d)
        cuts.append(box(u-a, near, u+a, far))
    shape = body.difference(unary_union(cuts))
    expected = 0 if open_holes else 2*len(slots)
    if not isinstance(shape, Polygon) or not shape.is_valid or len(shape.interiors) != expected:
        raise ValueError(f"Conflicting cuts on {code}. Adjust shelf or divider spacing.")
    if open_holes and not cap:
        from shapely.affinity import translate
        shape = translate(shape, xoff=-t)
        length -= 2*t
        origin[0 if role == "shelf" else 1] += t
        for circle in ddict_circles:
            circle["x"] -= t
    def loop(ring):
        return [[round(u, 6), round(v, 6)] for u, v in ring.coords[:-1]]
    return dict(code=code, role=role, cap=cap, origin=origin, length=length, depth=d, thickness=t,
                outline=loop(shape.exterior), holes=[loop(v) for v in shape.interiors],
                circles=ddict_circles)


def profile(part):
    shape = Polygon(part["outline"], part["holes"])
    for circle in part["circles"]:
        shape = shape.difference(Point(circle["x"], circle["y"]).buffer(circle["r"], quad_segs=24))
    return shape


def design(**kwargs):
    plan = layout(**kwargs)
    unit = plan["unit"]
    w, h, d, t = (unit[k+"_mm"] for k in ("width", "height", "depth", "thickness"))
    levels = plan["levels"]
    bolt = (30 if t <= 10 else 35) if unit["m6_t_slots"] and len(levels)>2 else 0
    common = dict(depth_mm=d, thickness_mm=t, clearance_mm=unit["clearance_mm"],
                  bolt_length_mm=bolt, open_m6_holes=unit["open_m6_holes"])
    ddict_panels = []
    for code, x in (("left", 0), ("right", w-t)):
        ddict_panels.append(panel(**common, code=code, role="side", origin=[x, 0],
                                  length_mm=h, slots=[(y, 0) for y in levels[1:-1]]))
    full = unit["full_height_dividers_mm"]
    for index, y in enumerate(levels):
        slots = [(v["x_mm"], v["row"]) for v in unit["dividers"] if v["row"] in (index, index+1)]
        cap = index in (0, len(levels)-1)
        if cap:
            slots.extend((x, 0) for x in full)
        ddict_panels.append(panel(**common, code=f"shelf_{index+1:02}", role="shelf",
                                  origin=[0, y-t/2], length_mm=w, slots=slots, cap=cap,
                                  crossings=[] if cap else full))
    start, end = levels[0]-t/2, levels[-1]+t/2
    for index, x in enumerate(full, 1):
        ddict_panels.append(panel(**common, code=f"divider_full_{index:02}", role="divider",
                                  origin=[x-t/2, start], length_mm=end-start,
                                  crossings=[y-start for y in levels[1:-1]]))
    for index, v in enumerate(unit["dividers"], 1):
        row, x = v["row"], v["x_mm"]
        start, end = levels[row-1:row+1]
        ddict_panels.append(panel(**common, code=f"divider_{index:02}", role="divider",
                                  origin=[x-t/2, start-t/2], length_mm=end-start+t, row=row))
    plan.update(panels=ddict_panels, bolt_length_mm=bolt, bolt_count=2*(len(levels)-2) if bolt else 0)
    return plan

