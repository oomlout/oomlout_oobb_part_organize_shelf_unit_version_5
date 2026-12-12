from collections import Counter
from itertools import combinations
import pytest
from shapely import box, Point, Polygon, LineString, unary_union
from shapely.affinity import translate

from working_brackets import mesh_for, TYPES
from working_plywood import design, guides, placed_shape


@pytest.mark.parametrize("stock",[9,12,13.5,15,18])
def test_clips(stock):
    ddict_dividers=[]
    ddict_dividers.append(dict(row=2,x_mm=195))
    unit=dict(id="test",name="Test",width_mm=300,height_mm=250,depth_mm=150,
              full_height_dividers_mm=[105],dividers=ddict_dividers,
              shelf_heights_mm=[105,165],plywood_thickness_mm=stock,plywood_only=True)
    plan=design(unit=unit)
    assert len(plan["panels"])==10
    assert Counter(p["kind"] for p in plan["brackets"])=={"cross":2,"tee_t":8,"corner_l":4}
    faces=[]
    for p in plan["panels"]:
        x,y=p["origin"]
        w,h=(p["length"],stock) if p["role"]=="shelf" else (stock,p["length"])
        faces.append(box(x,y,x+w,y+h))
    assert all(a.intersection(b).area==0 for a,b in combinations(faces,2))
    for kind,part in plan["shapes"].items():
        mesh=mesh_for(part=part)
        assert mesh.is_volume and mesh.body_count==1 and mesh.extents[2]==19
        assert len(part["guides"])==TYPES[kind]
        for path in [part,*part["guides"]]:
            pts=path["outline"]
            assert all(x==a or y==b for (x,y),(a,b) in zip(pts,pts[1:]+pts[:1]))
        for wall in part["guides"]:
            assert wall["depth"]==15
        guides_xy=unary_union([Polygon(g["outline"]) for g in part["guides"]])
        for c in part["circles"]:
            dx,dy=c["x"]/15,c["y"]/15
            end=15+stock/2+1.6
            for station in [stock/2+1.61,15,end]:
                x,y=station*dx,station*dy
                section=LineString([(x-30*dy,y+30*dx),(x+30*dy,y-30*dx)])
                pair=section.intersection(guides_xy)
                assert len(pair.geoms)==2
                assert all(side.length==pytest.approx(1.5) for side in pair.geoms)
                assert pair.geoms[0].distance(pair.geoms[1])==pytest.approx(stock+.2)
    plates=[]
    for n in plan["brackets"]:
        p=placed_shape(n,plan["shapes"][n["kind"]])
        plates.append(translate(Polygon(p["outline"]),n["x"],n["y"]))
        for hole in p["circles"]:
            pt=Point(n["x"]+hole["x"],n["y"]+hole["y"])
            support=[face for face in faces if face.contains(pt.buffer(hole["r"]))]
            assert len(support)==1
            assert pt.x==support[0].centroid.x or pt.y==support[0].centroid.y
        walls=[]
        for guide in guides(n,p):
            wall=translate(Polygon(guide["outline"]),n["x"],n["y"])
            assert min(wall.distance(face) for face in faces)==pytest.approx(.1)
            walls.append(wall)
        assert all(a.disjoint(b) for a,b in combinations(walls,2))
    assert all(a.disjoint(b) for a,b in combinations(plates,2))


def test_reject_bracket_collisions():
    with pytest.raises(ValueError, match="junction"):
        design(unit=dict(id="tight",name="Tight",width_mm=300,height_mm=250,depth_mm=150,
                         shelf_heights_mm=[94,130],plywood_only=True))
