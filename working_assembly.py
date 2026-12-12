"""Print books and matching self-contained viewers from materialised shelf records."""
from base64 import b64encode
from collections import Counter
from io import BytesIO
import json
from pathlib import Path
import shutil

import fitz
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.lib.units import mm
from assembly_book_pages import page_plan
from working_cutting_pdf import W,H,TEAL,YELLOW,FONT,label,title,foot,rule,rect,fonts
from working_preview import render
from working_plywood import placed_shape, guides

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
        add("Lay the bottom cap flat. Mark the upright positions from the left edge.",lambda p:p["code"]=="bottom")
        add("Stand the continuous uprights on the cap. Support them square with their front edges flush.",lambda p:p["code"].startswith("upright"))
        add("Fit each shelf between the upright faces at its marked height. Fit short dividers as you work upwards.",lambda p:p["code"].startswith(("shelf","divider")))
        add("Seat the top across the upright ends. Check both diagonals before fitting any clamps.",lambda p:p["code"]=="top")
        depth=30 if u["long_clamps"] else 15
        text=f"Slide each clamp {depth} mm onto the front edges. Match every arm to a board. See the fixing map and test the fit on scrap."
        ddict_steps.append(dict(text=text,ids=[n["id"] for n in model["brackets"]],clamps=True))
    else:
        add("Arrange the inner shelves from bottom to top with the half-slots facing forward. Fit short row dividers between their marked shelves.",lambda p:(p["role"]=="shelf" and not p["cap"]) or p["code"].startswith("divider_0"))
        add("Slide the full-height dividers in from the front. Their rear slots meet the horizontal slots halfway, leaving the front edges continuous.",lambda p:p["code"].startswith("divider_full"))
        add("Fit both sides to the shelf ends. Check the outer faces and the position of each joint.",lambda p:p["role"]=="side")
        add("Seat the top and bottom across the side ends. Check squareness, then bond the corners and permanent joints.",lambda p:p["role"]=="shelf" and p["cap"])
    return ddict_steps


def picture(c,path,x,y,w,h):
    c.drawImage(str(path) if isinstance(path,Path) else path,x,y,width=w,height=h,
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
    ply="plywood" in rec
    model=rec["plywood" if ply else "assembly"]
    u=model["unit"]
    kit=root/"parts"/rec["id"]
    folder=kit/"assembly"
    folder.mkdir(exist_ok=True)
    path=folder/"assembly_instructions.pdf"
    ddict_panels=[]
    for key in rec["panel_ids"]:
        ddict_panels.append(dict(records[key]["board" if ply else "panel"],id=key))
    lookup={p["id"]:p for p in ddict_panels}
    steps=instructions(model=model,panels=ddict_panels)
    nodes=model.get("brackets",[])
    codes=kwargs.get("codes",{})
    types=Counter(n["variant"] for n in nodes)
    long=ply and u["long_clamps"]
    t=u["plywood_thickness_mm" if ply else "thickness_mm"]
    name=rec["presentation_title"]
    dims=" × ".join(f'{u[k+"_mm"]:g}' for k in ("width","height","depth"))+" mm"
    pages=page_plan(step_count=len(steps))
    for i,start in enumerate(range(16,len(ddict_panels),16)):
        pages.insert(3+i,dict(kind="parts",start=start))
    if nodes:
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
    image=kit/"image.png"
    if ply:
        hardware=f'{len(nodes)} clamps   /   '+ "   /   ".join(f"{n} × {TYPES[k]}" for k,n in sorted(types.items()))
        preparation="Measure the stock and print one trial clamp face down. Keep the walls upright. Check the channel fit before printing the set."
        fixing="Test pilot holes and screw lengths on scrap. Keep screws clear of the sheet faces and each other. Support the frame until restrained."
        if long:
            fixing+=" At L and T joints, use the outside hole 22.5 mm behind the front edge. Omit any conflicting front screw. The cross is front-fixed only."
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
            for i,s in enumerate(steps,1):
                label(c,403,y,str(i),14,"mono")
                y=para(c,s["text"],430,y,365,11)-5
            para(c,"Check stability and rear restraint before use. Edge fixings and load capacity have not been physically tested.",33,68,755,10)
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
                picture(c,root/"parts"/p["id"]/"image.png",x,y-12,34,34)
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
                front=sum(len(records[n["id"]]["bracket"]["circles"]) for n in nodes)
                note=f'{front} front positions and {sum(bool(n["edge_entry"]) for n in nodes)} edge positions. Select compatible fixings after a fit test. See the clamp map.'
            para(c,note,33,79,755,11)
            foot(c)
        elif role=="instructions":
            for slot,s in enumerate(steps[page["group"]*4:page["group"]*4+4]):
                n=page["group"]*4+slot+1
                x=(6+144.5*(slot%2))*mm
                y=(6+101*(1-slot//2))*mm
                rect(c,x,y,140.5*mm,97*mm,edge="#000000",weight=3,radius=3*mm)
                label(c,x+12,y+241,str(n),27,"mono")
                if s.get("clamps"):
                    view=image
                else:
                    drawn.extend(lookup[k] for k in s["ids"])
                    view=ImageReader(render(panels=drawn,size=650))
                picture(c,view,x+30,y+9,251,254)
                groups={}
                for pid in s["ids"]:
                    if pid in lookup:
                        p=lookup[pid]
                        text=p["code"].split("_")[0].title()
                        if text in ("Left","Right"): text="Side"
                    else:
                        text=TYPES[records[pid]["bracket"]["kind"]]
                    groups.setdefault(text,[]).append(pid)
                rect(c,x+290,y+263-52*len(groups),34*mm,52*len(groups),weight=1.1,radius=3)
                for j,(text,keys) in enumerate(groups.items()):
                    yy=y+229-52*j
                    picture(c,root/"parts"/keys[0]/"image.png",x+313,yy,45,8.5*mm)
                    if len(keys)>1:
                        label(c,x+359,yy,"x"+str(len(keys)),6)
                    label(c,x+337,yy-10,text,7,"bold","centre")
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
            note="Edge entry runs through the continuous sheet into the mating board. Check clearance from front screws." if long else "The 15 mm clamps use only front fixings."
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
    shutil.copyfile(kit/"cut_list.csv",folder/"parts.csv")
    manifest=dict(id=rec["id"],pages=pages,steps=steps,hardware=hardware,preparation=prepared)
    (folder/"assembly_manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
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
        for kit in (b,b.get("plywood")):
            if not kit:
                continue
            rec=records[kit["folder"]]
            path=book(root=root,records=records,record=rec,codes=codes)
            preferred=records[b["folder"]]["assembly"]["unit"]["plywood_only"]
            if ("plywood" in rec)==preferred:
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
            if part["guide_depth_mm"]==30:
                if part["kind"] not in examples or part["stock_mm"]==12:
                    examples[part["kind"]]=key
    for i,(kind,pid) in enumerate(examples.items()):
        x=32+196*i
        picture(c,root/"parts"/pid/"image.png",x,285,184,184)
        label(c,x+92,264,TYPES[kind],13,"bold","centre")
    if examples:
        para(c,"The standard grip is 15 mm. The 30 mm versions above have a 4 mm face and 34 mm total depth. Match the printed channel to the measured plywood thickness.",34,225,760,12)
        para(c,"Use the mirror L at the bottom right and top left. On long L and T clamps the extra Ø6.6 mm bore is 22.5 mm behind the front edge. Align it with the continuous board and the centre of the adjoining board edge. The cross has front holes only.",34,164,760,12)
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
