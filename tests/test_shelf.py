"""Laser geometry, pipeline and local planner contracts."""
from copy import deepcopy
from itertools import combinations, product
from pathlib import Path
import shutil
import subprocess

import ezdxf
import pytest
import yaml
from shapely import LineString, Point, Polygon
from shapely.affinity import translate

from action_make_all import main as make_all
from working_dxf import arrange
from working_layout import layout
from working_panels import design, profile
from working_web import create_app


def sample(**changes):
    ddict_dividers = []
    ddict_dividers.append(dict(row=2, x_mm=195))
    unit = dict(id="test", name="Test", width_mm=300, height_mm=250, depth_mm=150,
                shelf_heights_mm=[105, 165], full_height_dividers_mm=[105], dividers=ddict_dividers)
    unit.update(changes)
    return unit


def config(root, units):
    (root/"config").mkdir(exist_ok=True)
    (root/"config/shelves.yaml").write_text(yaml.safe_dump(dict(units=units)), encoding="utf-8")


@pytest.mark.parametrize("m6,holes,stock", product([False, True], [False, True], [3, 6, 12]))
def test_frame_and_laps(m6, holes, stock):
    plan = design(unit=sample(m6_t_slots=m6, open_m6_holes=holes, thickness_mm=stock))
    assert plan["oobb"] == dict(width=20, height=16.666667, depth=10)
    assert plan["bolt_count"] == (4 if m6 else 0)
    panels = {p["code"]:p for p in plan["panels"]}
    assert len(panels) == 8
    assert panels["shelf_01"]["origin"] == [0, 0]
    assert panels["shelf_04"]["origin"] == [0, 250-stock]
    assert panels["shelf_01"]["length"] == 300
    side = panels["left"]
    assert len(side["circles"]) == 2*m6 + 4*holes
    assert len(side["holes"]) == (0 if holes else 4)
    assert side["length"] == (250-2*stock if holes else 250)
    for p in panels.values():
        assert profile(p).is_valid
        for loop in p["holes"]:
            a,b,c,d = Polygon(loop).bounds
            assert d-b == pytest.approx(6)
            assert (b+d)/2 % 15 == 0
            assert c-a == pytest.approx(stock+.15)
        for c in p["circles"]:
            assert c["r"] == 3.3
    divider = panels["divider_full_01"]
    vertical = translate(profile(divider), xoff=divider["origin"][1])
    assert vertical.covers(LineString([(stock,0),(250-stock,0)]))
    for index,y in enumerate((105,165), 2):
        part = panels[f"shelf_{index:02}"]
        horizontal = translate(profile(part), xoff=part["origin"][0])
        assert not horizontal.contains(Point(105, 1))
        assert horizontal.contains(Point(105,149))
        assert vertical.contains(Point(y,1))
        assert not vertical.contains(Point(y,149))
        assert horizontal.contains(Point(24,75)) != m6
    packed = []
    for pos in arrange(panels=plan["panels"]):
        packed.append(translate(profile(pos["panel"]),pos["x"],pos["y"]))
    assert all(a.distance(b) >= 4.9999 for a,b in combinations(packed,2))


def test_aligned_neighbours_and_non_grid_depth():
    ddict_dividers = []
    ddict_dividers.append(dict(row=1,x_mm=195))
    ddict_dividers.append(dict(row=2,x_mm=195))
    plan = design(unit=sample(dividers=ddict_dividers, depth_mm=143))
    holes = plan["panels"][3]["holes"]
    assert len(holes)==4
    assert all(Polygon(h).centroid.y % 15 == pytest.approx(0, abs=1e-8) or
               Polygon(h).centroid.y % 15 == pytest.approx(15) for h in holes)


def test_volumes_pins_and_repacking():
    ddict_items = []
    ddict_items.append(dict(name="Pinned",volume_mm3=125000,cell="1.1"))
    ddict_items.append(dict(name="Small",cube_mm=15))
    ddict_items.append(dict(name="Too deep",width_mm=20,height_mm=30,depth_mm=151))
    plan = layout(unit=sample(items=ddict_items))
    assert plan["unit"]["items"][0]["width_mm"] == 50
    assert plan["placed"][0]["cell"]=="1.1"
    assert len(plan["placed"])==2 and plan["unplaced"][0]["index"]==2
    assert plan==layout(unit=plan["unit"])


def test_bad_geometry():
    with pytest.raises(ValueError):
        design(unit=sample(shelf_heights_mm=[10,11]))
    with pytest.raises(ValueError):
        design(unit=sample(full_height_dividers_mm=[195]))
    with pytest.raises(ValueError):
        design(unit=sample(id="../outside"))
    with pytest.raises(ValueError):
        design(unit=sample(m6_t_slots="yes"))


def test_make_all_variants(tmp_path):
    ddict_units = []
    for bolts,holes in product([False,True],repeat=2):
        ddict_units.append(sample(id=f"test_{int(bolts)}_{int(holes)}",
                                  m6_t_slots=bolts,open_m6_holes=holes))
    config(tmp_path, ddict_units)
    index = make_all(root=tmp_path)
    assert len(index) == 4
    assert not (tmp_path/"output/cutting").exists()
    assert not (tmp_path/"output/pdf/cutting.pdf").exists()
    assert create_app(root=tmp_path).test_client().get("/cutting/store.csv").status_code==404
    for info in index:
        assert info["plywood"] is None and info["cutting"] is None
        unit = tmp_path/"parts"/info["folder"]
        assert not (unit/"3dpr.stl").exists()
        doc = ezdxf.readfile(unit/"laser_flat.dxf")
        assert doc.units==4 and not doc.audit().errors
        assert len(doc.modelspace().query('LWPOLYLINE[layer=="CUT_OUTER"]'))==8
        assert all(e.closed for e in doc.modelspace().query("LWPOLYLINE"))
        assert (unit/"image.png").stat().st_size>5000
        for pid in info["panels"]:
            assert (tmp_path/"parts_source"/pid/"working.yaml").is_file()
            assert (tmp_path/"parts"/pid/"laser_flat.dxf").is_file()
            assert (tmp_path/"parts"/pid/"laser_flat.scad").is_file()


def test_planner_save_and_conflict(tmp_path):
    ddict_units = []
    ddict_units.append(sample())
    config(tmp_path,ddict_units)
    client = create_app(root=tmp_path).test_client()
    initial = client.get("/api/units").json
    payload = dict(unit=sample(thickness_mm=4),revision=initial["revision"])
    assert client.post("/api/preview",json=payload).json["levels"]==[2,105,165,248]
    assert client.post("/api/save",json=payload,headers={"Origin":"https://example.org"}).status_code==403
    assert client.get("/api/units").json==initial
    saved = client.post("/api/save",json=payload)
    assert saved.status_code==200
    assert saved.json["units"][0]["thickness_mm"]==4
    assert client.post("/api/save",json=payload).status_code==409
    folder=saved.json["builds"][0]["folder"]
    assert client.get(f"/files/{folder}/laser_flat.dxf").status_code==200
    assert client.get("/files/elsewhere/working.yaml").status_code==404
    config(tmp_path,ddict_units)
    assert client.get("/api/units").json["builds"]==[]


def test_legacy_dxf(tmp_path):
    """Optional independent cross-check via the sibling OOBB/OpenSCAD path."""
    if not shutil.which("openscad"):
        pytest.skip("OpenSCAD not on PATH")
    opsc=pytest.importorskip("opsc")
    from working_dxf import scad
    shelf=design(unit=sample())["panels"][3]
    path=tmp_path/"laser_flat.scad"
    path.write_text(scad(shelf),encoding="utf-8")
    opsc.save_to_dxf(str(path),copy_to_laser=False)
    doc=ezdxf.readfile(path.with_suffix(".dxf"))
    loops=sorted((Polygon(e.get_points("xy")) for e in doc.modelspace()),key=lambda p:-p.area)
    assert len(loops)==1+len(shelf["holes"])
    assert loops[0].area-sum(p.area for p in loops[1:])==pytest.approx(profile(shelf).area,abs=.02)

