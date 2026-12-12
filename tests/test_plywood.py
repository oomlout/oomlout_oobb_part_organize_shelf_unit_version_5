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
        assert part["edge_radius_mm"]==1.5
        assert Polygon(part["outline"]).is_valid
        for wall in part["guides"]:
            assert wall["depth"]==15
        guides_xy=unary_union([Polygon(g["outline"]) for g in part["guides"]])
        for c in part["circles"]:
            dx,dy=c["x"]/15,c["y"]/15
            end=15+stock/2+1.6
            for station in [stock/2+1.61,15,end-1.5,end-.75]:
                x,y=station*dx,station*dy
                section=LineString([(x-30*dy,y+30*dx),(x+30*dy,y-30*dx)])
                pair=section.intersection(guides_xy)
                assert len(pair.geoms)==2
                # Only the last 1.5 mm of an arm tapers, on the outer side.
                expected=(1.5**2-max(0,station-(end-1.5))**2)**.5
                assert all(side.length==pytest.approx(expected,abs=.007) for side in pair.geoms)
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


@pytest.mark.parametrize("stock",[9,12,15,18])
def test_long_clamp_edge_bores(stock):
    unit=dict(id="case",name="Case",width_mm=480,height_mm=450,depth_mm=240,
              shelf_heights_mm=[195],full_height_dividers_mm=[225],
              plywood_only=True,long_clamps=True,plywood_thickness_mm=stock)
    plan=design(unit=unit)
    assert all(cell["d"]==225 for cell in plan["cells"])
    assert Counter(n["edge_entry"] for n in plan["brackets"])=={"bottom":3,"top":3,"left":1,"right":1,"":1}
    for variant,part in plan["shapes"].items():
        solid=mesh_for(part=part)
        assert solid.is_volume and solid.body_count==1 and solid.extents[2]==19
        holes=len(part["circles"])+int(variant!="cross")
        assert solid.euler_number==2-2*holes
        if variant=="cross":
            assert part["edge_hole"] is None
            continue
        edge=part["edge_hole"]
        assert edge["depth_mm"]==7.5 and edge["diameter_mm"]==6.6
        axis=int(edge["axis"]=="y")
        points=solid.vertices
        rim=points[(abs(points[:,axis]-edge["offset_mm"])<.751)&(abs(points[:,2]-11.5)<3.31)]
        assert len(rim)>=128
        assert min(rim[:,2])==pytest.approx(8.2)
        assert max(rim[:,2])==pytest.approx(14.8)


@pytest.mark.parametrize("long_clamps",[False,True])
def test_adapters_follow_the_boards(long_clamps):
    from working_fixings import sequence
    from working_oomp_populate import package
    ddict_dividers=[]
    ddict_dividers.append(dict(row=2,x_mm=195))
    unit=dict(id="test",name="Test",width_mm=300,height_mm=270,depth_mm=150,
              full_height_dividers_mm=[105],dividers=ddict_dividers,
              shelf_heights_mm=[105,182],plywood_thickness_mm=12,plywood_only=True,
              long_clamps=long_clamps)
    plan=design(unit=unit)
    for node in plan["brackets"]:
        node["id"]=node["variant"]
    model=package(plan=plan,mode="plywood")
    records={k:dict(bracket=v) for k,v in plan["shapes"].items()}
    steps=sequence(model=model,panels=model["panels"],records=records)
    assert steps[0]["clamp_indices"]==[0]
    assert steps[-1]["ids"]==["plywood_top"]
    fitted=[]
    for step in steps:
        assert step["ids"] and step["clamp_indices"]
        fitted.extend(step["clamp_indices"])
    assert sorted(fitted)==list(range(len(model["brackets"])))
    # The T under the short divider must wait for the divider itself.
    for step in steps:
        for i in step["clamp_indices"]:
            n=model["brackets"][i]
            if n["x"]==195 and n["y"]==105:
                assert step["ids"]==["plywood_divider_01"]
            if n["y"]==unit["height_mm"]-unit["plywood_thickness_mm"]/2:
                assert step is steps[-1]

@pytest.mark.parametrize("stock",[9,12,15,18])
def test_long_faces_and_guide(stock):
    import trimesh
    import working_guide
    from working_brackets import bracket,front_screws
    spec=working_guide.specification(stock_mm=stock)
    guide=working_guide.mesh_for(spec=spec)
    assert guide.is_volume and guide.body_count==1
    assert spec["marks_mm"]==[30,45]
    for z in (30,45):
        probe=trimesh.creation.cylinder(radius=1.15,height=20)
        probe.apply_transform(trimesh.geometry.align_vectors([0,0,1],[0,1,0]))
        probe.apply_translation([0,-stock/2,z])
        assert guide.intersection(probe,engine="manifold").is_empty
    for kind in ("tee_t","corner_l","corner_l_mirror","cross"):
        p=bracket(kind=kind,long_clamps=True,plywood_thickness_mm=stock)
        mesh=mesh_for(part=p)
        width=stock+(63.2 if kind in ("tee_t","cross") else 33.2)
        height=stock+(63.2 if kind=="cross" else 33.2)
        assert mesh.extents==pytest.approx([width,height,19])
        assert p["guide_depth_mm"]==15
        count={"corner_l":2,"corner_l_mirror":2,"tee_t":3,"cross":4}[kind]
        assert [(c["x"],c["y"]) for c in p["circles"]]==[(30,0),(0,30),(-30,0),(0,-30)][:count]
        if kind=="cross":
            assert len(front_screws(p))==4
            continue
        assert len(front_screws(p))==len(p["circles"])-1
        if kind=="corner_l_mirror":
            mesh.apply_transform([[0,1,0,0],[1,0,0,0],[0,0,1,0],[0,0,0,1]])
        mesh.apply_translation([0,0,-4])
        mesh.apply_translation([0,0,.001])  # Avoid coplanar contact at the stop.
        assert guide.intersection(mesh,engine="manifold").is_empty


@pytest.mark.parametrize("levels",[[100,160],[70]])
def test_rotated_long_t_spacing(levels):
    unit=dict(id="tight",name="Tight",width_mm=300,height_mm=300,depth_mm=150,
              shelf_heights_mm=levels,plywood_only=True)
    assert design(unit=unit)
    with pytest.raises(ValueError,match="vertical spacing"):
        design(unit=dict(unit,long_clamps=True))

@pytest.mark.parametrize("stock",[9,12,15,18])
@pytest.mark.parametrize("long_clamps",[False,True])
def test_exposed_fillet_and_square_seats(stock,long_clamps):
    import trimesh
    from working_brackets import bracket,LONG_TYPES
    from shapely.geometry import MultiLineString
    # Section each arm before its bore, inside the extension on long clamps.
    station=24 if long_clamps else 11.3
    # A plywood edge against the back of the plate must meet both walls at 90°.
    half=(stock+.2)/2
    for kind in LONG_TYPES if long_clamps else TYPES:
        part=bracket(kind=kind,plywood_thickness_mm=stock,long_clamps=long_clamps)
        mesh=mesh_for(part=part)
        assert mesh.is_volume and mesh.area_faces.min()>0
        for hole in part["circles"]:
            along=int(hole["x"]==0)
            axis=[0.,0.,0.]
            axis[along]=1 if hole["xy"[along]]>0 else -1
            section=trimesh.intersections.mesh_plane(mesh,axis,[x*station for x in axis])
            lines=MultiLineString(section[:,:,[1-along,2]].tolist())
            assert lines.distance(Point(0,4))<1e-5
            for sign in (-1,1):
                y=half*sign
                for z in (4,4.01,5,10,17.5,18.9,19):
                    assert lines.distance(Point(y,z))<1e-5
                assert lines.distance(Point(.99*y,4))<1e-5
                assert lines.distance(Point(y+sign*1.5,10))<1e-5
                # Check R1.5 roundovers at the front lip and the free grip tip.
                for depth in (1.5,17.5):
                    for dx,dz in ((0,1.5),(.9,1.2),(1.2,.9),(1.5,0)):
                        point=Point(y+sign*dx,depth+(-dz if depth==1.5 else dz))
                        assert lines.distance(point)<.007


def test_radius_limits():
    from working_brackets import bracket
    assert mesh_for(part=bracket(edge_radius_mm=0)).is_volume
    for value in (-1,1.6):
        with pytest.raises(ValueError,match="radius"):
            bracket(edge_radius_mm=value)
