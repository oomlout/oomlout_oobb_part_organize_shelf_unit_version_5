"""Print books and matching self-contained viewers from materialised shelf records."""
from base64 import b64encode
from collections import Counter
from io import BytesIO
import json
from pathlib import Path
import working_fixings
import yaml

import fitz
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.lib.units import mm
from assembly_book_pages import page_plan
from working_cutting_pdf import W,H,TEAL,YELLOW,FONT,label,title,foot,rule,rect,fonts
from working_preview import render

TYPES={"corner_l":"Corner L","corner_l_mirror":"Mirror L","tee_t":"T clamp","cross":"Cross"}


def instructions(**kwargs):
    model=kwargs["model"]
    panels=kwargs["panels"]
    u=model["unit"]
    ply=model.get("plywood",False)
    ddict_steps=[]
    def add(text,select):
        keys=[p["id"] for p in panels if select(p)]
        if keys:
            ddict_steps.append(dict(text=text,ids=keys))
    if ply:
        return working_fixings.sequence(model=model,panels=panels,records=kwargs["records"])
    else:
        add("Arrange the inner shelves from bottom to top with the half-slots facing forward. Fit short row dividers between their marked shelves.",
            lambda p:(p["role"]=="shelf" and not p["cap"]) or
                     (p["role"]=="divider" and not p["code"].startswith("divider_full")))
        add("Slide the full-height dividers in from the front. Their rear slots meet the horizontal slots halfway, leaving the front edges continuous.",lambda p:p["code"].startswith("divider_full"))
        add("Fit both sides to the shelf ends. Check the outer faces and the position of each joint.",lambda p:p["role"]=="side")
        add("Seat the top and bottom across the side ends. Check squareness, then bond the corners and permanent joints.",lambda p:p["role"]=="shelf" and p["cap"])
    return ddict_steps


def picture(c,path,x,y,w,h):
    c.drawImage(ImageReader(str(path)) if isinstance(path,Path) else path,x,y,width=w,height=h,
                preserveAspectRatio=True,anchor="c",mask="auto")


def para(c,text,x,y,width,size=11):
    for line in simpleSplit(text,FONT["text"],size,width):
        label(c,x,y,line,size)
        y-=size*1.37
    return y-8


def viewer(path):
    data=[]
    with fitz.open(path) as book:
        for page in book:
            pix=page.get_pixmap(matrix=fitz.Matrix(1.9,1.9),alpha=False)
            data.append(b64encode(pix.tobytes("jpg",jpg_quality=90)).decode())
    html="""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>OOBB shelf assembly</title>
<style>body{margin:0;background:#dfebea;font:16px system-ui;color:#163335}nav{position:sticky;top:0;background:white;padding:10px;display:flex;justify-content:center;gap:10px;align-items:center;flex-wrap:wrap}button,select{font:inherit;background:#ecf8f8;border:1px solid #78b5b6;border-radius:5px;padding:6px 12px}img{display:block;width:min(100%,135vh);margin:12px auto;box-shadow:0 3px 16px #2244}img.zoom{width:1600px}</style>
<nav><b>OOBB / Assembly</b><button id="prev">Previous</button><select id="num" aria-label="Page"></select><button id="next">Next</button><button id="zoom">Zoom</button></nav>
<img id="page" alt="Assembly page">
<script>const pages=DATA,sel=document.getElementById("num"),img=document.getElementById("page")
pages.forEach((p,i)=>sel.add(new Option((i+1)+" of "+pages.length,i)))
function show(n){n=Math.max(0,Math.min(n,pages.length-1));sel.selectedIndex=n;img.src="data:image/jpeg;base64,"+pages[n];img.alt="Shelf assembly page "+(n+1);prev.disabled=n===0;next.disabled=n===pages.length-1;window.scrollTo(0,0)}
prev.onclick=()=>show(sel.selectedIndex-1);next.onclick=()=>show(sel.selectedIndex+1);sel.onchange=()=>show(sel.selectedIndex);zoom.onclick=()=>img.classList.toggle("zoom")
document.onkeydown=e=>{if(e.key==="ArrowRight")next.click();if(e.key==="ArrowLeft")prev.click()};show(0)</script></html>"""
    path.with_suffix(".html").write_text(html.replace("DATA",json.dumps(data)),encoding="utf-8")


def book(**kwargs):
    root=kwargs["root"]
    records=kwargs["records"]
    rec=kwargs["record"]
    ply=kwargs["ply"]
    prefix=kwargs.get("prefix","")
    shared=kwargs.get("shared",False)
    model=rec["plywood" if ply else "assembly"]
    u=model["unit"]
    kit=root/"parts"/rec["id"]
    path=kit/(prefix+"assembly_instructions.pdf")
    if shared:
        path=root/"temporary/presentation"/(rec["id"]+".pdf")
        path.parent.mkdir(exist_ok=True,parents=True)
    ddict_panels=model["panels"]
    lookup={p["id"]:p for p in ddict_panels}
    steps=instructions(model=model,panels=ddict_panels,records=records)
    nodes=model.get("brackets",[])
    codes=kwargs.get("codes",{})
    types=Counter(n["variant"] for n in nodes)
    long=ply and u["long_clamps"]
    t=u["plywood_thickness_mm" if ply else "thickness_mm"]
    name=rec["presentation_title"]+(" / Plywood" if ply else " / Laser")
    dims=" × ".join(f'{u[k+"_mm"]:g}' for k in ("width","height","depth"))+" mm"
    pages=page_plan(step_count=len(steps))
    # Keep the illustrated panels in their standard positions. Continue
    # the written directions on extra pages for shelves with many rows.
    ranges=[]
    available=342
    start=0
    for index,step in enumerate(steps):
        height=15.07*len(simpleSplit(step["text"],FONT["text"],11,365))+13
        if height>available and index>start:
            ranges.append((start,index))
            start=index
            available=342
        available-=height
    ranges.append((start,len(steps)))
    for first,last in ranges[1:]:
        pages.insert(-1,dict(kind="order",first=first,last=last))
    for i,start in enumerate(range(16,len(ddict_panels),16)):
        pages.insert(3+i,dict(kind="parts",start=start))
    if nodes:
        example=next(n["id"] for n in nodes if n["variant"]=="corner_l")
        if not shared:
            sample=next((n["id"] for n in nodes if n["variant"]=="tee_t"),example)
            working_fixings.closeup(folder=root/"parts"/sample,part=records[sample]["bracket"],
                                    state="guide",path=kit/"marking_guide.png")
        states=["fit","front"]+(["edge"] if long else [])+["done"]
        if not shared:
            for state in states:
                working_fixings.closeup(folder=root/"parts"/example,part=records[example]["bracket"],
                                        state=state,path=kit/("fixing_"+state+".png"))
        for number,step in enumerate(steps,1):
            if not step["clamp_indices"]:
                continue
            joint=nodes[step["clamp_indices"][0]]
            state="edge" if number%2==0 and joint["edge_entry"] else "front"
            kind=joint["variant"]
            illustration="fixing_"+state+("" if kind=="corner_l" else "_"+kind)+".png"
            step["screw_detail"]=illustration
            if not shared and kind!="corner_l":
                working_fixings.closeup(folder=root/"parts"/joint["id"],part=records[joint["id"]]["bracket"],
                                        state=state,path=kit/illustration)
        index=yaml.safe_load((kit/"plates.yaml").read_bytes())
        ddict_print=[]
        for volume in index["files"]:
            for item in volume["plates"]:
                ddict_print.append(dict(name=item["name"],file=volume["file"],number=item["plate"],
                                        count=item["printed_pieces"],slot=item["objects"][0]["filament"]))
        # Keep a four-plate kit together when the long clips need two plates.
        print_pages=max(1,(len(ddict_print)+3)//4)
        columns=max(1,(len(ddict_print)+print_pages-1)//print_pages)
        for start in range(0,len(ddict_print),columns):
            pages.insert(-1,dict(kind="print",start=start,columns=columns))
        pages.insert(-1,dict(kind="guide"))
        pages.insert(-1,dict(kind="fixing"))
        for i,start in enumerate(range(0,len(nodes),18)):
            pages.insert(-1,dict(kind="map",start=start))
    while len(pages)%4:
        spacer=next((p for p in pages if p["kind"]=="spacer"),None)
        if spacer:
            pages.remove(spacer)
        else:
            for i in range(-len(pages)%4):
                pages.insert(-1,dict(kind="spacer",title="Build notes"))
    c=Canvas(str(path),pagesize=(W,H),invariant=1)
    c.setTitle(name+" | Assembly")
    c.setAuthor("OOBB shelf planner")
    total=len(ddict_panels)
    image=kit/(prefix+"image.png")
    if ply:
        hardware=f'{len(nodes)} clamps   /   '+ "   /   ".join(f"{n} × {TYPES[k]}" for k,n in sorted(types.items()))
        counts=model["print_counts"]
        preparation="Open working.3mf in Bambu Studio. Test a teal bracket on scrap. Before fastening, use the black guide to mark the board centreline."
        fixing="Test pilot holes and screw lengths on scrap. Keep screws clear of the sheet faces and each other. Support the frame until restrained."
        if long:
            fixing+=" At long L and T joints leave the front hole in line with the edge screw open. Crosses use front screws only."
    else:
        hardware=f'{model["bolt_count"]} × M6 × {model["bolt_length_mm"]} mm bolts and matching hex nuts' if model["bolt_count"] else "Adhesive suitable for the sheet material"
        preparation="Cut a joint coupon first. Check fit and kerf compensation in CAM. Cut the inside features before the perimeter. Dry-fit before bonding."
        fixing="Leave the round M6 accessory holes open. Bond the flush ends." if u["open_m6_holes"] else "Seat the short tabs in the 6 mm slots. Glue permanent joints."
        if model["bolt_count"]:
            fixing+=" Seat one nut in each T pocket. Insert the M6 bolts through the sides and tighten evenly after squaring."
    prepared=preparation+" "+fixing
    drawn=[]
    for page in pages:
        role=page["kind"]
        if role=="cover":
            rect(c,32,H-60,25,25,TEAL,None)
            rect(c,61,H-60,8,25,YELLOW,None)
            label(c,80,H-54,"OOBB    /    SHELF UNIT     05",14,"mono")
            label(c,32,403,"Assembly",44,"bold")
            y=para(c,u["name"],34,360,300,21)
            label(c,34,y-4,dims,15,"bold")
            label(c,34,y-31,f'{t:g} mm '+("plywood" if ply else "laser stock"),14)
            picture(c,image,351,62,460,465)
            rule(c,34,180,310)
            label(c,34,150,f"{total} panels",14,"bold")
            para(c,hardware,34,125,295)
            foot(c)
        elif role=="details":
            title(c,"Before assembly",name[:70]+"   /   "+dims)
            label(c,33,466,"Preparation",17,"bold")
            y=para(c,prepared,33,437,334,11)
            label(c,33,y-10,"Set out the centres",15,"bold")
            y=para(c,"Measure from the bottom and left outer edges. All dimensions are in mm.",33,y-34,333)
            for what,values in (("Shelf heights",u["shelf_heights_mm"]),("Full dividers",u["full_height_dividers_mm"])):
                if values:
                    y=para(c,what+"   "+", ".join(f"{v:g}" for v in values),33,y,333)
            for d in u["dividers"][:5]:
                y=para(c,f'Short divider in row {d["row"]} at {d["x_mm"]:g} mm',33,y,333)
            label(c,403,466,"Assembly order",17,"bold")
            y=437
            for i,s in enumerate(steps[:ranges[0][1]],1):
                label(c,403,y,str(i),14,"mono")
                y=para(c,s["text"],430,y,365,11)-5
            if len(ranges)>1:
                label(c,403,86,"Remaining steps follow the illustrated assembly.",10,"bold")
            para(c,"Check stability and rear restraint before use. Edge fixings and load capacity have not been physically tested.",33,68,755,10)
            foot(c)
        elif role=="order":
            title(c,"Assembly order continued",name[:70]+"   /   "+dims)
            picture(c,image,32,85,332,355)
            y=450
            for i in range(page["first"],page["last"]):
                label(c,403,y,str(i+1),14,"mono")
                y=para(c,steps[i]["text"],430,y,365,11)-5
            foot(c)
        elif role=="parts":
            title(c,"Cut list and hardware",f"{total} panels   /   {t:g} mm stock   /   Dimensions in mm   /   One of each code")
            start=page.get("start",0)
            for i,p in enumerate(ddict_panels[start:start+16]):
                x=33+(i//8)*395
                y=441-(i%8)*42
                if i%8==0:
                    label(c,x,475,"Panel",10,"bold")
                    label(c,x+181,475,"Length × depth",10,"bold")
                    label(c,x+290,475,"Origin X, Y",10,"bold")
                picture(c,kit/(p["id"]+".png"),x,y-12,34,34)
                code=codes.get(p["id"],"")
                label(c,x+42,y,(code+"  "+p["code"].replace("_"," ")).strip(),10,"bold",limit=136)
                label(c,x+181,y,f'{p["length"]:g} × {p["depth"]:g}',10,"mono")
                label(c,x+290,y,", ".join(f"{v:g}" for v in p["origin"]),10,"mono")
                rule(c,x,y-14,x+371)
            if len(ddict_panels)-start<=8:
                picture(c,image,457,140,320,320)
            label(c,33,105,hardware,12,"bold",limit=760)
            note="Use the DXF for all tabs and slots. The lengths above describe the full profile envelope."
            if ply:
                note=f'{counts["cap"]} × 3.5 mm wood screws with yellow caps, {counts["front_seat"]} sleeved seats, {counts["edge_seat"]} flat seats and one black marking guide.'
            para(c,note,33,79,755,11)
            foot(c)
        elif role=="instructions":
            for slot,s in enumerate(steps[page["group"]*4:page["group"]*4+4]):
                n=page["group"]*4+slot+1
                x=(6+144.5*(slot%2))*mm
                y=(6+101*(1-slot//2))*mm
                rect(c,x,y,140.5*mm,97*mm,edge="#000000",weight=3,radius=3*mm)
                label(c,x+12,y+241,str(n),27,"mono")
                drawn.extend(lookup[k] for k in s["ids"])
                for index in s.get("clamp_indices",[]):
                    node=nodes[index]
                    drawn.extend(working_fixings.installed_parts(node,records[node["id"]]["bracket"]))
                view=ImageReader(render(panels=drawn,size=650))
                picture(c,view,x+30,y+9,251,254)
                groups={}
                for pid in s["ids"]+s.get("clamp_ids",[]):
                    if pid in lookup:
                        p=lookup[pid]
                        text=p["code"].split("_")[0].title()
                        if text in ("Left","Right"): text="Side"
                    else:
                        text=TYPES[records[pid]["bracket"]["kind"]]
                    groups.setdefault(text,[]).append(pid)
                stride=min(52,160/len(groups))
                rect(c,x+290,y+263-stride*len(groups),34*mm,stride*len(groups),weight=1.1,radius=3)
                for j,(text,keys) in enumerate(groups.items()):
                    yy=y+263-stride*(j+.5)-7
                    thumb=kit/(keys[0]+".png") if keys[0] in lookup else root/"parts"/keys[0]/"image.png"
                    picture(c,thumb,x+313,yy,45,min(8.5*mm,stride-16))
                    if len(keys)>1:
                        label(c,x+359,yy,"x"+str(len(keys)),6)
                    label(c,x+337,yy-10,text,7,"bold","centre")
                if s.get("clamp_indices"):
                    picture(c,kit/s["screw_detail"],x+290,y+10,96,min(96,245-stride*len(groups)))
        elif role=="print":
            title(c,"Print the shelf kit","Open the 3MF in Bambu Studio. Confirm the printer and filament slots before slicing each plate.")
            start=page["start"]
            columns=page["columns"]
            stride=(W-64)/columns
            size=min(240,stride-14)
            for j,item in enumerate(ddict_print[start:start+columns]):
                x=32+stride*j+(stride-size)/2
                picture(c,kit/f"print_plate_{start+j+1:02}.png",x,224+(240-size)/2,size,size)
                label(c,x,198,item["name"],13 if columns==4 else 15,"bold")
                label(c,x,177,f'{item["file"]}   /   Plate {item["number"]}',10 if columns==4 else 11,"mono")
                label(c,x,155,f'{item["count"]} pieces   /   Slot {item["slot"]}' if item["count"]>1 else f'1 piece   /   Slot {item["slot"]}',11)
            rule(c,32,132,W-32)
            para(c,"Use one yellow seat and one cap for each 3.5 mm wood screw. The sleeved seats locate in the front plate. Flat seats fit the thinner outside wall of a long L or T. The black guide is reusable. Allow clearance under bottom caps.",33,108,W-68,12)
            foot(c)
        elif role=="guide":
            title(c,"Mark the board centreline","Use the black guide on an outside L or T before fitting any screws or caps.")
            picture(c,kit/"marking_guide.png",57,155,322,322)
            spec=model["guide"]
            scale=5.8
            origin=87
            rect(c,origin-4*scale,94,19*scale,32,TEAL,None)
            rect(c,origin,94,51*scale,32,"#34383B",None)
            for pos in spec["marks_mm"]:
                centre=origin+pos*scale
                rect(c,centre-5,105,10,10,YELLOW,None,radius=5)
                label(c,centre,136,f"{pos:g} mm",11,"bold","centre")
            label(c,origin,136,"Front",11,"bold","centre")
            rule(c,origin,110,origin+45*scale,YELLOW)
            label(c,440,442,"1   Locate the fork",16,"bold")
            para(c,"Slide the fork over the projecting arm of the bracket. Push the stop against the front plate. The stepped foot should sit flat on the outer sheet.",440,414,345,12)
            label(c,440,330,"2   Mark through the guide",16,"bold")
            para(c,"The two pencil holes are on the same centreline as the edge screw. The nearer mark is 30 mm from the plywood front edge and the farther one is 45 mm back.",440,302,345,12)
            label(c,440,202,"3   Remove the guide",16,"bold")
            para(c,"Check the marks against the mating board and the other fasteners. These are optional pilot positions. Remove the guide before drilling. Keep it for the next joint.",440,174,345,12)
            label(c,40,58,"The marks are separate from the 7.5 mm edge fixing on long brackets. Measure from the plywood, excluding the 4 mm plate.",10,"bold")
            foot(c)
        elif role=="fixing":
            title(c,"Fitting the adapters","Repeat at each numbered joint as soon as its boards meet. Match the numbers to the clamp map.")
            labels={"fit":"Slide on","front":"Front screws","edge":"Edge screw","done":"Press on caps"}
            notes={"fit":"Align the front edges. Slide the clamp 15 mm over both faces of each board.",
                   "front":"Fit yellow sleeved seats in the indicated front holes. Use 3.5 mm wood screws.",
                   "edge":"Fit a flat yellow seat on the outer wall. Leave the front hole in line with this screw open.",
                   "done":"Press a yellow cap over each screw seat. Check the walls sit flat and the frame stays square."}
            width=(W-64)/len(states)
            for j,state in enumerate(states):
                x=32+j*width
                picture(c,kit/("fixing_"+state+".png"),x+3,263,width-10,206)
                label(c,x+4,235,f"{j+1}   {labels[state]}",15,"bold")
                para(c,notes[state],x+4,210,width-17,11)
            rule(c,33,128,W-33)
            tip="Use the yellow OOBB cosmetic wood-screw adapters. The drawings show direction only. Test the pilot size and screw length on scrap."
            if long:
                tip+=" The edge hole is 7.5 mm behind the front. Check for intersecting paths first and omit any conflicting front screw. Crosses use front screws only."
            para(c,tip,35,104,W-70,11)
            foot(c)
        elif role=="summary":
            title(c,f'{page["number"]}    Finished assembly',name[:70]+"   /   "+dims)
            picture(c,image,108,47,624,435)
            label(c,W/2,39,"Check the caps sit flush and the diagonals match. Verify stability before loading.",11,"bold","centre")
            foot(c)
        elif role=="map":
            title(c,"Clamp map","Front view   /   X from left, Y from bottom   /   Rotate counterclockwise from the printed face drawing")
            scale=min(338/u["width_mm"],338/u["height_mm"])
            x0,y0=44,108
            for p in ddict_panels:
                a,b=p["origin"]
                w,h=(p["length"],t) if p["role"]=="shelf" else (t,p["length"])
                rect(c,x0+scale*a,y0+scale*b,scale*w,scale*h,"#EBD3A7",weight=.45)
            for i,node in enumerate(nodes):
                xx=x0+scale*node["x"]
                yy=y0+scale*node["y"]
                rect(c,xx-9,yy-9,18,18,TEAL,weight=.5,radius=2)
                label(c,xx,yy-3,str(i+1),9,"mono","centre")
            for x,txt in zip((414,449,548,668,740),("No.","Clamp","X, Y (mm)","Turn","Entry")):
                label(c,x,469,txt,10,"bold")
            for i,node in enumerate(nodes[page["start"]:page["start"]+18]):
                values=(i+page["start"]+1,TYPES[node["variant"]],f'{node["x"]:g}, {node["y"]:g}',str(node["rotation"])+"°",node["edge_entry"] or "Front")
                for x,value in zip((414,449,548,668,740),values):
                    label(c,x,447-i*19,value,10,"mono")
            note="Edge entry runs through the continuous sheet into the mating board. Check clearance from front screws." if long else "Short faces use only front fixings."
            para(c,note,33,60,775)
            foot(c)
        elif role=="spacer":
            title(c,page["title"],name[:58]+"     /     Date _____________________")
            for j in range(17):
                rule(c,32,469-j*9*mm,W-32)
            foot(c)
        else:
            title(c,"Final checks",name[:65])
            for i,text in enumerate(("All panels match the cut list and the outer dimensions.","Shelf and divider centres match the drawing.","The frame is square and every joint is seated.","Fixings are clear of each other. No points project through a face.","Support and restraint have been assessed for the installation.")):
                rect(c,43,432-i*58,16,16)
                label(c,77,433-i*58,text,14)
            label(c,40,92,"OOBB   /   SHELF UNIT     05",17,"mono")
            foot(c)
        c.showPage()
    c.save()
    if shared:
        return path
    manifest=dict(id=rec["id"],mode="plywood" if ply else "laser",pages=pages,steps=steps,
                  hardware=hardware,preparation=prepared,piece_labels=codes)
    (kit/(prefix+"assembly_manifest.json")).write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    viewer(path)
    return path

def main(**kwargs):
    root=kwargs["root"]
    records=kwargs["records"]
    builds=kwargs["builds"]
    cover=kwargs.get("cover")
    fonts()
    codes={}
    if any(b["cutting"] is not None for b in builds):
        cut=json.loads((root/"output/cutting/plan.json").read_text(encoding="utf-8"))
        codes={p["part_id"]:p["id"] for p in cut["finished"]}
    ddict_chapters=[]
    for b in builds:
        rec=records[b["folder"]]
        for ply,kit in ((False,b),(True,b.get("plywood"))):
            if not kit:
                continue
            local={}
            combined_codes={}
            if ply and b["cutting"] is not None:
                plan=json.loads((root/"parts"/b["folder"]/"cutting_plan.json").read_text(encoding="utf-8"))
                for p in plan["finished"]:
                    pid=p["part_id"].split("/")[-1]
                    local[pid]=p["id"]
                    combined_codes[pid]=codes[p["part_id"]]
            args=dict(root=root,records=records,record=rec,ply=ply,prefix=kit["prefix"])
            path=book(**args,codes=local)
            if not kit["prefix"]:
                if local!=combined_codes:
                    path=book(**args,codes=combined_codes,shared=True)
                ddict_chapters.append(dict(name=rec["presentation_title"],path=path))
    if not ddict_chapters:
        return
    out=root/"output/pdf"
    out.mkdir(exist_ok=True,parents=True)
    if any(b["cutting"] is not None for b in builds):
        ddict_chapters.insert(0,dict(name="Plywood cutting plan",path=out/"cutting.pdf"))
    combined=fitz.open()
    toc=[]
    for chapter in ddict_chapters:
        toc.append([1,chapter["name"],len(combined)+5])
        with fitz.open(chapter["path"]) as doc:
            combined.insert_pdf(doc)
    front=BytesIO()
    c=Canvas(front,pagesize=(W,H),invariant=1)
    label(c,32,H-49,"Shelf units",29,"bold")
    label(c,W-34,H-44,"OOBB     /     ASSEMBLY GUIDE",14,"mono","right")
    image=root/"source_file/image_main/working.jpg" if cover else root/"parts"/builds[0]["folder"]/"image.png"
    picture(c,image,32,46,W-64,H-108)
    foot(c)
    c.showPage()
    title(c,"Contents","Use the shared cut list once. Each following chapter describes one complete shelf.")
    for i,(_,name,num) in enumerate(toc[:11]):
        y=460-32*i
        label(c,35,y,name,14,"bold",limit=680)
        label(c,W-45,y,str(num),14,"mono","right")
        rule(c,35,y-9,W-42)
    label(c,35,70,"Print the separate 1.5 × 1 inch piece labels at actual size. Bookmarks open the individual chapters.",11)
    foot(c)
    c.showPage()
    title(c,"Reading the drawings","All dimensions are in millimetres. Stock thickness is listed separately.")
    for i,(name,desc) in enumerate((
        ("Sheet panels","Match the code and both dimensions before assembly. In the shared stock plan, the P number links a piece label to the cut list in its assembly chapter."),
        ("Laser profiles","The laser drawings include the joint geometry. Check a tab and slot on scrap first. Apply kerf compensation once in the laser software."),
        ("Plywood","The rectangular board list gives finished sizes. The cutting register already allows for the blade between pieces. Confirm the usable sheet dimensions before ordering."),
        ("Contents","The books, boxes, plinth and stationery in the cover scene show scale. They are separate from the shelf parts."))):
        y=455-i*102
        label(c,36,y,name,16,"bold")
        para(c,desc,36,y-24,723,12)
    foot(c)
    c.showPage()
    title(c,"Joint selection","The teal components are printed face down. The 1.5 mm walls slide over both faces of the board.")
    examples={}
    for key,r in records.items():
        if "bracket" in r:
            part=r["bracket"]
            if part["long_clamps"]:
                if part["kind"] not in examples or part["stock_mm"]==12:
                    examples[part["kind"]]=key
    for i,(kind,pid) in enumerate(examples.items()):
        x=32+196*i
        picture(c,root/"parts"/pid/"image.png",x,285,184,184)
        label(c,x+92,264,TYPES[kind],13,"bold","centre")
    if examples:
        para(c,"All brackets have 15 mm grip and a 4 mm face. Every long arm has a front hole 30 mm from the joint centre. Match the printed channel to the measured plywood thickness.",34,225,760,12)
        para(c,"Use the mirror L at the bottom right and top left. On long L and T clamps the extra Ø6.6 mm bore is 7.5 mm behind the front edge. Align it with the continuous board and the centre of the adjoining board edge. The cross has front holes only.",34,164,760,12)
        para(c,"Check the edge screw path against the front screw path before drilling. Use compatible fixings and verify the joint on scrap. No load rating has been established.",34,90,760,11)
    else:
        para(c,"Use the joint and hardware notes in each shelf chapter. No printed brackets are needed for the laser-only layout.",34,440,750)
    foot(c)
    c.showPage()
    c.save()
    with fitz.open(stream=front.getvalue(),filetype="pdf") as first:
        combined.insert_pdf(first,start_at=0)
    combined.set_toc(toc)
    combined.set_metadata({"title":"OOBB shelf units | Cutting and assembly","author":"OOBB shelf planner"})
    combined.save(out/"assembly.pdf",garbage=4,deflate=True,no_new_id=True)
    combined.close()
