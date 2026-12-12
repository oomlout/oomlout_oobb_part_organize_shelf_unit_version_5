"""Slide the fork over the stem of an L or T before fitting any screws.

Coordinates follow a T facing the builder. X crosses the cap, Y points
up the stem, and Z runs back from the plywood front edge.
"""
import trimesh
from working_layout import GUIDE_CLEARANCE, GUIDE_WALL, GUIDE_DEPTH, PITCH


def specification(**kwargs):
    stock=kwargs.get("stock_mm",12)
    pitch=kwargs.get("pitch_mm",PITCH)
    clearance=kwargs.get("fit_mm",.25)
    outer=stock/2+GUIDE_CLEARANCE/2+GUIDE_WALL
    return dict(stock_mm=stock,outer_mm=outer,fit_mm=clearance,plate_mm=4,
                slot_mm=2*(outer+clearance),grip_mm=GUIDE_DEPTH,
                marks_mm=[2*pitch,3*pitch],hole_mm=2.4,foot_mm=3.2)


def mesh_for(**kwargs):
    spec=kwargs["spec"]
    r=spec["outer_mm"]
    low=-r-spec["fit_mm"]-spec["foot_mm"]
    front=-spec["plate_mm"]
    end=spec["grip_mm"]+.5
    slot=spec["slot_mm"]/2
    width=slot+3
    solids=[]
    def block(x1,x2,y1,y2,z1,z2):
        box=trimesh.creation.box(extents=[x2-x1,y2-y1,z2-z1])
        box.apply_translation([(x1+x2)/2,(y1+y2)/2,(z1+z2)/2])
        solids.append(box)
    # The stepped foot clears the lower wall, then bears directly on wood.
    block(-width,width,low,-r-spec["fit_mm"],front-3.2,end+1)
    # A 45 degree transition avoids a flat overhang above the grip.
    surface=-spec["stock_mm"]/2
    rear=spec["marks_mm"][-1]+6
    lip=-r-spec["fit_mm"]
    contour=[(low,end),(lip,end),(surface,end+surface-lip),(surface,rear),(low,rear)]
    solids.append(trimesh.convex.convex_hull([[x,y,z] for x in (-width,width) for y,z in contour]))
    block(-width,width,low,r+13,front-3.2,front)
    for sign in (-1,1):
        x=sign*(slot+1.5)
        block(x-1.5,x+1.5,r+.5,r+13,front-1,3)
    result=trimesh.boolean.union(solids,engine="manifold")
    for z in spec["marks_mm"]:
        hole=trimesh.creation.cylinder(radius=spec["hole_mm"]/2,height=12,sections=48)
        hole.apply_transform(trimesh.geometry.align_vectors([0,0,1],[0,1,0]))
        hole.apply_translation([0,low+3,z])
        result=result.difference(hole,engine="manifold")
    if not result.is_volume or result.body_count!=1 or result.euler_number!=-2:
        raise ValueError("The guide needs one body and two clear pencil holes.")
    if kwargs.get("printable",False):
        # Print with the broad front fence on the bed and fork tips upward.
        result.apply_translation(-result.bounds[0])
    return result

