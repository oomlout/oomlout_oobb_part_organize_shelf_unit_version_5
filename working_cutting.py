"""Shared-stock guillotine layouts. Only a verified prefix goes to the store."""
from collections import defaultdict
from pathlib import Path
import csv
import json
from math import isfinite

import yaml

from working_dxf import publish

SERVICE = "https://www.diy.com/services/timber-cutting"
LIMITS = dict(min_length=500, min_height=230, max_length=3300, max_height=2160, max_thickness=80)


def eligible(w,h,t):
    # The long edge is always presented horizontally in the store list.
    a,b = sorted((w,h),reverse=True)
    return (LIMITS["min_length"] <= a <= LIMITS["max_length"]
            and LIMITS["min_height"] <= b <= LIMITS["max_height"] and 0 < t <= LIMITS["max_thickness"])


def stock_settings(**kwargs):
    root = Path(kwargs.get("root","."))
    path = root/"config/cutting/stock.yaml"
    options = yaml.safe_load(path.read_text(encoding="utf-8-sig")) if path.exists() else {}
    values = [options.get("length_mm",2440),options.get("width_mm",1220),options.get("kerf_mm",3)]
    if not all(type(v) in (float,int) and isfinite(v) and v>0 for v in values) or values[-1]>20:
        raise ValueError("Check the stock dimensions and kerf in config/cutting/stock.yaml.")
    return values


def bins(records,limit,kerf,method):
    # Compare decreasing best fit, first fit and balanced fill. Keep every
    # strip guillotine-cuttable with an explicit allowance for each division.
    groups = []
    for length,part in sorted(records,key=lambda pair:-pair[0]):
        candidates = []
        for i,(used,items) in enumerate(groups):
            left=round(limit-used-kerf-length,6)
            if left==0 or left>kerf:
                candidates.append(({"best":left,"first":i,"balanced":-left}[method],i))
        if candidates:
            _,i=min(candidates)
            used,items=groups[i]
            items.append(part)
            groups[i]=(round(used+kerf+length,6),items)
        elif length==limit or length+kerf<limit:
            items=[]
            items.append(part)
            groups.append((length,items))
        else:
            raise ValueError("A plywood board exceeds the available stock or leaves less than a kerf.")
    return groups


def scheme(parts,w,h,k,method,rotate):
    families=defaultdict(list)
    for p in parts:
        a,b=p["length"],p["depth"]
        if (rotate and b<=w and a<=h) or (a>w or b>h):
            a,b=b,a
        families[b].append((a,p))
    lanes=[]
    for depth,boards in families.items():
        for span,items in bins(boards,w,k,method):
            lanes.append((depth,(span,depth,items)))
    return bins(lanes,h,k,method)


def sheet_tree(w,h,used_depth,lanes,k,trim_width,order):
    def leaf(a,b,part=None):
        return dict(w=round(a,6),h=round(b,6),part=part)
    def split(axis,first,second):
        a,b=first,second
        if axis=="x":
            assert a["h"]==b["h"]
            parent=leaf(a["w"]+k+b["w"],a["h"])
        else:
            assert a["w"]==b["w"]
            parent=leaf(a["w"],a["h"]+k+b["h"])
        parent.update(axis=axis,first=a,second=b)
        return parent
    limit=max(lane[0] for lane in lanes) if trim_width else w
    deck=None
    # A narrow remainder can prevent a store cut. Try leaving it attached
    # to the final strip while the earlier full-length strips are separated.
    if order=="last":
        if used_depth<h:
            deck=leaf(limit,h-used_depth-k)
        order="x"
    for length,depth,items in reversed(lanes):
        run=None
        if limit>length+1e-6:
            if limit-length<=k:
                raise ValueError("Insufficient allowance for a common trim.")
            run=leaf(limit-length-k,depth)
        for part in reversed(items):
            a=part["length"] if depth==part["depth"] else part["depth"]
            piece=leaf(a,depth,part)
            run=split("x",piece,run) if run else piece
        deck=split("y",run,deck) if deck else run
    for axis in order:
        if axis=="x" and limit<w:
            deck=split("x",deck,leaf(w-limit-k,deck["h"]))
        if axis=="y" and used_depth<h:
            deck=split("y",deck,leaf(deck["w"],h-used_depth-k))
    if abs(deck["w"]-w)>1e-5 or abs(deck["h"]-h)>1e-5:
        raise ValueError("Cut tree does not conserve stock.")
    return deck


def classify(node,t,store=True):
    if "axis" not in node:
        node["kind"]="P" if node["part"] else "K"
        return 0,0,0
    a,b=node["first"],node["second"]
    allowed=store and all(eligible(piece["w"],piece["h"],t) for piece in (node,a,b))
    node["kind"]="R" if allowed else "C"
    left=classify(a,t,allowed)
    right=classify(b,t,allowed)
    span=node["h"] if node["axis"]=="x" else node["w"]
    return 1+left[0]+right[0], int(allowed)+left[1]+right[1],span+left[2]+right[2]


def optimise(**kwargs):
    pieces=kwargs["pieces"]
    w,h,k=kwargs["settings"]
    t=kwargs["thickness"]
    winners=[]
    for a,b in ((w,h),(h,w)):
        for method in ("best","first","balanced"):
            for rotate in (False,True):
                try:
                    groups=scheme(pieces,a,b,k,method,rotate)
                except ValueError:
                    continue
                sheets=[]
                score=[len(groups),0,0,0,0]
                for used,lanes in groups:
                    variants=[]
                    for trim,order in ((True,"xy"),(True,"yx"),(False,"xy"),(True,"last"),(False,"last")):
                        try:
                            tree=sheet_tree(a,b,used,lanes,k,trim,order)
                        except ValueError:
                            continue
                        cuts,store,travel=classify(tree,t)
                        # Prefer a full-length first rip over a short first
                        # crosscut when sheet count and cut counts are equal.
                        first_span = tree["h" if tree.get("axis")=="x" else "w"] if cuts else 0
                        variants.append(((cuts,-store,-first_span,travel),tree))
                    if not variants:
                        break
                    best,tree=min(variants,key=lambda v:v[0])
                    sheets.append(tree)
                    for i,val in enumerate(best,1):
                        score[i]+=val
                if len(sheets)==len(groups):
                    winners.append((score,sheets))
    if not winners:
        raise ValueError(f"No kerf-aware cutting layout fits {w:g} × {h:g} mm stock.")
    return min(winners,key=lambda v:v[0])[1]


def batch_cuts(**kwargs):
    """Keep parallel full-span cuts together. A change of axis starts a return pass."""
    steps = kwargs["steps"]
    parents = {}
    for step in steps:
        source = step["source"]
        parent = parents.get(source["id"])
        step["span_mm"] = source["h" if step["axis"] == "x" else "w"]
        step["pass"] = 1
        if parent and parent["stage"] == step["stage"]:
            step["pass"] = parent["pass"] + int(parent["axis"] != step["axis"])
        for side in ("first", "second"):
            parents[step[side]["id"]] = step

    # A parallel child has exactly its parent's span, so stable sorting keeps
    # its parent first. Finish all primary cuts before recalling any strip.
    steps.sort(key=lambda s: (s["stage"] != "B&Q", s["pass"], -s["span_mm"],
                              s["sheet"], s["blank"] or ""))
    # The tree shares each output with the next step that uses it. Label
    # returns as they come off the saw, independently of tree traversal.
    returns = 0
    for number, step in enumerate(steps, 1):
        step["number"] = number
        if step["source"]["id"] != step["sheet"]:
            step["source"]["next_step"] = number
        for side in ("first", "second"):
            piece = step[side]
            if piece["kind"] == "R":
                returns += 1
                piece["id"] = f"R{returns:02}"


def sequence(**kwargs):
    boards=kwargs["boards"]
    settings=kwargs["settings"]
    k=settings[2]
    families=defaultdict(list)
    for p in boards:
        families[p["thickness"]].append(p)
    serial=defaultdict(int)
    def next_id(prefix):
        serial[prefix]+=1
        return f"{prefix}{serial[prefix]:02}"
    ddict_steps=[]
    ddict_stock=[]
    ddict_blanks=[]
    ddict_finished=[]
    def visit(node,sheet,t,x=0,y=0,key=None,blank=None):
        kind=node["kind"]
        if kind=="C" and not blank:
            blank=key or next_id("B")
            key=blank
            ddict_blanks.append(dict(id=blank,x=x,y=y,w=node["w"],h=node["h"],sheet=sheet,stock=t))
        name=key or next_id(kind)
        result=dict(id=name,kind=kind,w=node["w"],h=node["h"],x=round(x,6),y=round(y,6))
        if kind=="P":
            result.update(code=node["part"]["code"],unit=node["part"]["unit"],
                          part_id=node["part"]["id"],stock=t,sheet=sheet,blank=blank)
            ddict_finished.append(result)
        if "axis" in node:
            axis=node["axis"]
            first=node["first"]
            step=dict(source=result,axis=axis,sheet=sheet,stock=t,blank=blank,kerf_mm=k,
                      stage="B&Q" if kind=="R" else "CNC",at=first["w" if axis=="x" else "h"])
            ddict_steps.append(step)
            step["first"]=visit(first,sheet,t,x,y,blank=blank)
            step["second"]=visit(node["second"],sheet,t,x+(first["w"]+k if axis=="x" else 0),
                                 y+(first["h"]+k if axis=="y" else 0),blank=blank)
        return result
    for t,parts in sorted(families.items()):
        for tree in optimise(pieces=parts,settings=settings,thickness=t):
            key=next_id("S")
            start=len(ddict_finished)
            root=visit(tree,key,t,key=key)
            area=sum(p["w"]*p["h"] for p in ddict_finished[start:])
            utilisation=round(100*area/(root["w"]*root["h"]),2)
            ddict_stock.append(dict(root,stock=t,panel_area_percent=utilisation))
    batch_cuts(steps=ddict_steps)
    plan=dict(settings=settings,source=SERVICE,limits=LIMITS,sheets=ddict_stock,blanks=ddict_blanks,
              steps=ddict_steps,finished=ddict_finished)
    validate(plan,boards)
    return plan


def validate(plan,boards):
    live={p["id"]:p for p in plan["sheets"]}
    k=plan["settings"][2]
    done=set()
    seen=set(live)
    last = None
    for number,step in enumerate(plan["steps"],1):
        src,a,b=step["source"],step["first"],step["second"]
        if src["id"] not in live:
            raise ValueError("Missing return piece.")
        scheduled = live.pop(src["id"])
        if step["stage"]=="B&Q" and not all(eligible(p["w"],p["h"],step["stock"]) for p in (src,a,b)):
            raise ValueError("Outside B&Q panel limits.")
        order = (step["stage"] != "B&Q", step["pass"], -step["span_mm"])
        if (last is not None and order < last) or scheduled.get("next_step", number) != number or step["number"] != number:
            raise ValueError("Cut pass or return step is out of order.")
        last = order
        dim,other=("w","h") if step["axis"]=="x" else ("h","w")
        if abs(src[dim]-a[dim]-b[dim]-k)>1e-5 or not src[other]==a[other]==b[other]:
            raise ValueError("Kerf balance failed.")
        # The first output keeps its nominal dimension. The blade removes
        # exactly one kerf before the second output starts on the sheet.
        axis=step["axis"]
        across="y" if axis=="x" else "x"
        if (step["kerf_mm"]!=k or step["at"]!=a[dim]
                or a[axis]!=src[axis] or not src[across]==a[across]==b[across]
                or abs(b[axis]-a[axis]-step["at"]-k)>1e-5):
            raise ValueError("Cut position does not match the configured kerf.")
        for child in (a,b):
            if child["id"] in seen or min(child["w"],child["h"])<=0:
                raise ValueError("Invalid cutting output.")
            seen.add(child["id"])
            if child["kind"] in ("R","C"):
                live[child["id"]]=child
            if child["kind"]=="P":
                done.add(child["id"])
    for root in live.values():
        if root["kind"]=="P":
            done.add(root["id"])
    actual=sorted((p["part_id"],sorted([p["w"],p["h"]])) for p in plan["finished"])
    expected=sorted((p["id"],sorted([round(p["length"],6),round(p["depth"],6)])) for p in boards)
    if actual!=expected or done!={p["id"] for p in plan["finished"]} or any(v["kind"]!="P" for v in live.values()):
        raise ValueError("The cut list does not match the plywood inventory.")


def write_lists(plan,folder,labels_path=None,prefix=""):
    import working_labels
    folder.mkdir(parents=True,exist_ok=True)
    working_labels.main(plan=plan,path=labels_path or folder/"labels.pdf")
    with (folder/(prefix+"pieces.csv")).open("w",newline="",encoding="utf-8") as handle:
        out=csv.writer(handle)
        out.writerow(["label","unit","panel","stock_mm","sheet","blank","sheet_x_mm","sheet_y_mm",
                      "width_mm","height_mm","oomp_id"])
        for p in plan["finished"]:
            out.writerow([p["id"],p["unit"],p["code"],p["stock"],p["sheet"],p["blank"],
                          p["x"],p["y"],p["w"],p["h"],p["part_id"].split("/")[0]])
    for stage,filename in (("B&Q","store.csv"),("CNC","cnc.csv")):
        with (folder/(prefix+filename)).open("w",newline="",encoding="utf-8") as handle:
            out=csv.writer(handle)
            out.writerow(["step","stage","stock_mm","source","source_w_mm","source_h_mm","datum",
                          "keep_mm","kerf_mm","a","a_w_mm","a_h_mm","b","b_w_mm","b_h_mm",
                          "pass","sheet","cut_span_mm","a_next_step","b_next_step"])
            for s in plan["steps"]:
                if s["stage"]!=stage:
                    continue
                row=[s["number"],stage,s["stock"]]
                for key in ("source","first","second"):
                    p=s[key]
                    row.extend([p["id"],p["w"],p["h"]])
                    if key=="source":
                        row.extend(["left" if s["axis"]=="x" else "bottom",s["at"],s["kerf_mm"]])
                row.extend([s["pass"],s["sheet"],s["span_mm"],s["first"].get("next_step",""),
                            s["second"].get("next_step","")])
                out.writerow(row)
    for blank in plan["blanks"]:
        ddict_positions=[]
        for p in plan["finished"]:
            if p["blank"]!=blank["id"]:
                continue
            a,b=p["w"],p["h"]
            part=dict(length=a,depth=b,outline=[[0,0],[a,0],[a,b],[0,b]],holes=[],circles=[])
            ddict_positions.append(dict(x=round(p["x"]-blank["x"],6),y=round(p["y"]-blank["y"],6),panel=part))
        publish(folder=folder,positions=ddict_positions,name=prefix+blank["id"])
    (folder/(prefix+"plan.json")).write_text(json.dumps(plan,indent=2)+"\n",encoding="utf-8")


def main(**kwargs):
    root=Path(kwargs.get("root","."))
    builds=kwargs["builds"]
    if not any(build.get("plywood") for build in builds):
        return None
    settings=stock_settings(root=root)
    ddict_boards=[]
    images={}
    excluded=[]
    for build in builds:
        if not build.get("plywood"):
            if build.get("plywood_error"):
                excluded.append(build["plan"]["unit"]["id"])
            continue
        unit=build["plan"]["unit"]["id"]
        folder=root/"parts"/build["plywood"]["folder"]
        group=[]
        record=yaml.safe_load((folder/"working.yaml").read_text(encoding="utf-8"))
        for panel in record["plywood"]["panels"]:
            part=dict(panel,unit=unit,id=build["id"]+"/"+panel["id"])
            group.append(part)
        try:
            individual=sequence(boards=group,settings=settings)
        except ValueError as error:
            build["plywood"]["stock_error"]=str(error)
            excluded.append(unit)
            continue
        from working_cutting_pdf import book
        images[unit]=folder/(build["plywood"]["prefix"]+"image.png")
        individual["excluded"]=[]
        book(plan=individual,images={unit:images[unit]},path=folder/"cutting.pdf")
        write_lists(individual,folder,prefix="cutting_")
        for part in group:
            ddict_boards.append(part)
    if not ddict_boards:
        return None
    plan=sequence(boards=ddict_boards,settings=settings)
    plan["excluded"]=excluded
    from working_cutting_pdf import book
    book(plan=plan,images=images,path=root/"output/pdf/cutting.pdf")
    write_lists(plan,root/"output/cutting",root/"output/pdf/labels.pdf")
    return plan

