"""Test the supplier handover and CNC register as a stock-conserving tree."""
import csv
from itertools import combinations
from pathlib import Path

import pytest
from PIL import Image
from shapely import box

from working_cutting import eligible, sequence, stock_settings, validate, write_lists
from working_cutting_pdf import book
from working_plywood import design
from working_oomp_populate import parse_units


def test_limits():
    assert eligible(500,230,80) and eligible(230,500,12)
    assert eligible(3300,2160,12)
    assert not eligible(499,230,12)
    assert not eligible(500,229,12)
    assert not eligible(2440,150,12)
    assert not eligible(2440,1220,81)
    assert not eligible(3301,1220,12)


def test_full_sheet_example(tmp_path):
    root=Path(__file__).resolve().parents[1]
    settings=stock_settings(root=root)
    assert stock_settings(root=tmp_path)==settings==[2440,1220,3]
    ddict_boards=[]
    for name in ("full_sheet","desktop"):
        unit=parse_units((root/"config"/f"{name}.yaml").read_text(encoding="utf-8"))[0]
        for p in design(unit=unit)["panels"]:
            ddict_boards.append(dict(p,unit=name,id=name+p["code"]))
        plan=sequence(boards=ddict_boards,settings=settings)
        assert len(plan["sheets"])==1
        assert plan["sheets"][0]["panel_area_percent"]>87
        assert [s["pass"] for s in plan["steps"] if s["stage"]=="B&Q"]==[1,1,2,2]
        assert [s["at"] for s in plan["steps"][:4]]==[360,360,1218.5,1218.5]
        assert plan["blanks"][0]["h"]==1220-2*(360+3)
        for step in plan["steps"]:
            axis=step["axis"]
            dim="w" if axis=="x" else "h"
            first,second=step["first"],step["second"]
            assert step["kerf_mm"]==3
            assert first[dim]+3+second[dim]==pytest.approx(step["source"][dim])
            assert second[axis]==pytest.approx(first[axis]+first[dim]+3)
        short=next(p for p in plan["finished"] if sorted((p["w"],p["h"]))==[360,492])
        assert short["blank"] and not eligible(short["w"],short["h"],short["stock"])
        for p in plan["finished"]:
            if not eligible(p["w"],p["h"],p["stock"]):
                assert p["blank"]
    assert plan["sheets"][0]["panel_area_percent"]==94.66
    write_lists(plan,tmp_path)
    for filename in ("store.csv","cnc.csv"):
        with (tmp_path/filename).open(newline="",encoding="utf-8") as f:
            assert {float(row["kerf_mm"]) for row in csv.DictReader(f)}=={3}
    plan["steps"][0]["second"]["y"]-=3
    with pytest.raises(ValueError,match="configured kerf"):
        validate(plan,ddict_boards)


def test_sample_stock(tmp_path):
    ddict_boards=[]
    ddict_dividers=[]
    ddict_dividers.append(dict(row=2,x_mm=195))
    ddict_units=[]
    ddict_units.append(dict(id="workshop",name="Workshop",width_mm=300,height_mm=250,depth_mm=150,
                            full_height_dividers_mm=[105],shelf_heights_mm=[105,165],dividers=ddict_dividers))
    ddict_units.append(dict(id="desktop",name="Desktop",width_mm=360,height_mm=180,depth_mm=120,
                            full_height_dividers_mm=[120,240],shelf_heights_mm=[90]))
    for u in ddict_units:
        for p in design(unit=u)["panels"]:
            ddict_boards.append(dict(p,unit=u["id"],id=u["id"]+p["code"]))
    plan=sequence(boards=ddict_boards,settings=[2440,1220,3.2])
    assert len(plan["sheets"])==1 and len(plan["finished"])==19
    assert len(plan["steps"])==21
    assert len(plan["blanks"])==1
    assert (plan["blanks"][0]["w"],plan["blanks"][0]["h"])==(1882.8,273.2)
    assert [s["source"]["id"] for s in plan["steps"] if s["stage"]=="B&Q"]==["S01","R01"]
    assert [(s["pass"],s["span_mm"]) for s in plan["steps"][:2]]==[(1,2440),(2,273.2)]
    assert plan["steps"][0]["first"]["next_step"]==2
    assert plan["steps"][1]["first"]["next_step"]==3
    assert all(s["stage"]=="CNC" for s in plan["steps"][2:])
    pieces=[]
    area=0
    for p in plan["finished"]:
        pieces.append(box(p["x"],p["y"],p["x"]+p["w"],p["y"]+p["h"]))
        area+=p["w"]*p["h"]
    assert all(a.distance(b)>=3.2-1e-7 for a,b in combinations(pieces,2))
    for step in plan["steps"]:
        area+=step["source"]["w" if step["axis"]=="y" else "h"]*3.2
        for p in (step["first"],step["second"]):
            if p["kind"]=="K":
                area+=p["w"]*p["h"]
    assert area==pytest.approx(2440*1220)
    plan["steps"][2]["stage"]="B&Q"
    with pytest.raises(ValueError,match="panel limits"):
        validate(plan,ddict_boards)


def test_multiple_sheets_and_stock():
    ddict_boards=[]
    for i,t in enumerate([12,12,18]):
        ddict_boards.append(dict(length=1900,depth=800,id=str(i),code="board",unit="u",thickness=t))
    plan=sequence(boards=ddict_boards,settings=[2440,1220,3.2])
    assert len(plan["sheets"])==3
    assert [s["stock"] for s in plan["sheets"]]==[12,12,18]


def test_full_sheet_pass_before_returns(tmp_path):
    ddict_boards=[]
    for i,t in enumerate([12]*8+[18]*4):
        ddict_boards.append(dict(length=900,depth=350,id=str(i),code="board",unit="u",thickness=t))
    plan=sequence(boards=ddict_boards,settings=[2440,1220,3.2])
    steps=plan["steps"]
    assert [s["source"]["id"] for s in steps[:3]]==["S01","S02","S03"]
    assert [s["first"]["id"] for s in steps[:3]]==["R01","R02","R03"]
    assert all(s["pass"]==1 and s["span_mm"]==2440 for s in steps[:3])
    assert all(s["pass"]>1 and s["source"]["id"].startswith("R") for s in steps[3:])
    order=[(s["pass"],-s["span_mm"]) for s in steps]
    assert order==sorted(order)
    write_lists(plan,tmp_path)
    with (tmp_path/"store.csv").open(newline="",encoding="utf-8") as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==len(steps)
    for s,row in zip(steps,rows):
        assert row["sheet"]==s["sheet"] and int(row["pass"])==s["pass"]
        assert float(row["cut_span_mm"])==s["span_mm"]
        for side in ("a","b"):
            next_step=row[side+"_next_step"]
            if row[side].startswith("R"):
                assert int(next_step)>s["number"]
                target=rows[int(next_step)-1]
                assert (target["source"],target["sheet"])==(row[side],row["sheet"])
            else:
                assert not next_step
    image=tmp_path/"unit.png"
    Image.new("RGB",(16,16),"white").save(image)
    plan["excluded"]=[]
    book(plan=plan,images={"u":image},path=tmp_path/"cutting.pdf")
    pages=plan["pages"]
    assert [p["kind"] for p in pages[:5]]==["cover","stock","stock","stock","details"]
    assert [p["index"] for p in pages[1:4]]==[0,1,2]
    assert [p["kind"] for p in pages[-2:]]==["register","back"]
    assert len(pages)%4==0

