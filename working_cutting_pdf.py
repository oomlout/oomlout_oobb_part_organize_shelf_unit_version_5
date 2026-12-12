"""Landscape OOBB cutting book. All diagrams use the checked split tree."""
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pathlib import Path

from assembly_book_pages import page_plan

W,H=landscape(A4)
INK="#111111"
TEAL="#00B1B7"
LINE="#9DADAE"
LIGHT="#F1F5F5"
YELLOW="#FEC601"
FILL={"P":"#AAE5D4","R":YELLOW,"B":TEAL,"C":"#ACDFE3","K":"#E4E6E7","S":"#FBFAF6"}
LABEL={"P":"Finished","R":"Return to saw","B":"CNC blank","C":"CNC region","K":"Set aside","S":"Sheet"}
FONT={"text":"Helvetica","bold":"Helvetica-Bold","mono":"Courier-Bold"}


def fonts():
    for role,name in (("text","segoeui"),("bold","seguisb"),("mono","consolab")):
        path=Path("C:/Windows/Fonts")/(name+".ttf")
        if path.exists():
            if name not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont(name,str(path)))
            FONT[role]=name


def label(c,x,y,text,size=11,font="text",align="left",limit=None):
    s=str(text)
    face=FONT[font]
    if limit and pdfmetrics.stringWidth(s,face,size)>limit:
        while s and pdfmetrics.stringWidth(s+"...",face,size)>limit:
            s=s[:-1]
        s+="..."
    c.setFillColor(HexColor(INK))
    c.setFont(face,size)
    {"left":c.drawString,"right":c.drawRightString,"centre":c.drawCentredString}[align](x,y,s)


def rect(c,x,y,w,h,fill=None,edge=INK,weight=.8,radius=0):
    c.setLineWidth(weight)
    c.setStrokeColor(HexColor(edge or INK))
    if fill:
        c.setFillColor(HexColor(fill))
    c.roundRect(x,y,w,h,radius,stroke=int(bool(edge)),fill=int(bool(fill)))


def rule(c,x,y,end,colour=LINE):
    rect(c,x,y,end-x,.55,colour,None)


def dims(p):
    return f'{p["w"]:g} × {p["h"]:g}'


def title(c,s,sub):
    label(c,32,H-55,s,28,"bold")
    label(c,33,H-78,sub,12)
    rule(c,32,H-93,W-32)


def foot(c):
    label(c,32,17,"AI-generated CAD images and instructions. Errors possible.",8)
    label(c,W-32,17,c.getPageNumber(),9,"mono","right")


def picture(c,path,x,y,size):
    # Hash the image content so the PDF is reproducible across build folders.
    c.drawImage(ImageReader(str(path)),x,y,width=size,height=size,preserveAspectRatio=True,mask="auto")


def cover(c,plan,images):
    a,b,k=plan["settings"]
    store=sum(s["stage"]=="B&Q" for s in plan["steps"])
    rect(c,32,H-59,24,24,TEAL,None)
    rect(c,60,H-59,8,24,YELLOW,None)
    label(c,78,H-54,"OOBB    /    SHELF UNIT     05",14,"mono")
    label(c,32,397,"Plywood",44,"bold")
    label(c,32,345,"cutting plan",44,"bold")
    label(c,34,296,f'{a:g} × {b:g} mm stock',17,"bold")
    stock=", ".join(f"{x:g} mm" for x in sorted({s["stock"] for s in plan["sheets"]}))
    label(c,34,270,stock+" plywood",13,limit=305)
    frames=list(images.values())
    if len(frames)<=2:
        picture(c,frames[0],368,87,430)
        if len(frames)==2:
            picture(c,frames[1],326,54,166)
    else:
        # Keep a large hero and show the other builds alongside it.
        picture(c,frames[0],322,155,303)
        side=min(153,435/len(frames[1:]))
        for index,frame in enumerate(frames[1:]):
            picture(c,frame,641,292+(len(frames)/2-1-index)*side-side/2,side-5)
    rule(c,34,207,295)
    for i,(n,s) in enumerate(((len(plan["sheets"]),"Stock sheets"),(len(plan["finished"]),"Finished panels"),
                              (store,"B&Q cuts"),(len(plan["steps"])-store,"CNC divisions"))):
        label(c,34,179-i*27,str(n).zfill(2),15,"mono")
        label(c,86,179-i*27,s,13)
    label(c,34,49,f"Check the {k:g} mm kerf before ordering.",11,"bold")
    foot(c)


def details(c,plan):
    k=plan["settings"][2]
    title(c,"At the cutting desk","Finish the first pass across all sheets. Bring yellow pieces back at the step printed on each label. All sizes are in mm.")
    label(c,33,468,"Store limits",17,"bold")
    lines=["B&Q lists 500 × 230 mm as the minimum panel size",
           "and 3300 × 2160 mm as the maximum, up to 80 mm",
           "thick. This plan checks the input and both outputs",
           "of each store cut against those limits.",
           "",
           "Buy the sheet from B&Q or TradePoint. Confirm",
           "the branch has a vertical panel saw and accepts",
           f"the sizes and assumed {k:g} mm kerf. If the kerf",
           "differs, regenerate before any cuts are made."]
    for i,line in enumerate(lines):
        label(c,33,441-i*17,line,11.5)
    label(c,33,269,"B&Q timber cutting service",11,"bold")
    label(c,33,252,plan["source"],10)
    c.linkURL(plan["source"],(32,246,324,281),relative=0)
    label(c,436,468,"Labels on the drawings",17,"bold")
    for i,(code,text) in enumerate((("S","Start with the numbered sheet."),("R","Label and return to the saw."),
                                  ("B","Transfer the whole blank to CNC."),("C","A region of the secured CNC blank."),
                                  ("P","Label the finished piece and remove it."),("K","Set aside for another job."))):
        y=428-i*33
        rect(c,436,y-4,43,23,FILL[code])
        label(c,457,y+2,code+"01",11,"mono","centre")
        label(c,491,y+2,text,11)
    rule(c,32,223,W-32)
    label(c,33,195,"Complete the full-sheet pass first",15,"bold")
    notes=["Finish the long cuts on all sheets. Bring yellow pieces back in step order, checking each label and sheet ID.",
           "The CNC diagrams show divisions within a supported blank. They are not instructions to re-feed small parts through",
           "a saw. The machinist must confirm workholding, cutter clearance and toolpaths. The DXF gives finished outlines.",
           "Measure from the labelled edge. The dashed line marks the kept dimension. Kerf comes out of the adjoining region.",
           "The cutting plan excludes laser profiles, joiners and hardware. Each listed unit is included once."]
    for i,line in enumerate(notes):
        label(c,33,169-i*21,line,11)
    if plan["excluded"]:
        label(c,33,48,"Excluded units   "+", ".join(plan["excluded"]),10,"bold",limit=765)
    foot(c)


def inventory(c,plan,start):
    title(c,"Finished panels","Tick each code once. Match the part name to the plywood cut list for its unit. Dimensions follow the sheet drawing.")
    for col in range(2):
        x=32+col*397
        items=plan["finished"][start+col*10:start+col*10+10]
        if not items:
            continue
        for off,s in ((25,"ID"),(71,"Unit / panel"),(244,"Size"),(336,"Stock")):
            label(c,x+off,478,s,10,"bold")
        for i,p in enumerate(items):
            y=437-i*42
            rule(c,x,y+29,x+376)
            rect(c,x+1,y+6,12,12)
            label(c,x+25,y+8,p["id"],11,"mono")
            label(c,x+71,y+15,p["unit"].replace("_"," "),10,"bold",limit=165)
            label(c,x+71,y+1,p["code"].replace("_"," "),10,limit=165)
            label(c,x+244,y+8,dims(p),10,"mono",limit=90)
            label(c,x+336,y+8,f'{p["stock"]:g}',10,"mono")
    foot(c)


def panel(c,s,i,queue,remaining):
    x=(6+144.5*(i%2))*mm
    y=(6+101*(1-i//2))*mm
    w,h=140.5*mm,97*mm
    c.saveState()
    c.translate(x,y)
    rect(c,0,0,w,h,edge="#000000",weight=3,radius=3*mm)
    src=s["source"]
    label(c,12,h-33,str(s["number"]),27,"mono")
    phase = "FULL SPAN" if s["pass"]==1 else "RETURNS"
    heading = f'B&Q   /   PASS {s["pass"]}   /   {phase}' if s["stage"]=="B&Q" else f'CNC   /   {s["blank"]}   /   PASS {s["pass"]}'
    label(c,63,h-22,heading,11,"bold")
    label(c,63,h-39,src["id"]+"    "+dims(src),12,"mono")
    label(c,w-13,h-24,f'{s["stock"]:g} mm plywood',10,"bold","right")
    label(c,w-13,h-40,"Sheet "+s["sheet"],9,"text","right")
    rule(c,12,h-51,w-12)
    # Draw just the current piece, preserving the original orientation.
    scale=min((w-46)/src["w"],104/src["h"])
    a,b=src["w"]*scale,src["h"]*scale
    u,v=(w-a)/2,158-b/2
    first,second=s["first"],s["second"]
    split=s["at"]*scale
    axis=s["axis"]
    for piece in (first,second):
        dx=(piece["x"]-src["x"])*scale
        dy=(piece["y"]-src["y"])*scale
        rect(c,u+dx,v+dy,piece["w"]*scale,piece["h"]*scale,FILL[piece["id"][0]],weight=.45)
    c.setStrokeColor(HexColor(INK))
    c.setLineWidth(1.25)
    c.setDash(3,2)
    if axis=="x":
        c.line(u+split,v-5,u+split,v+b+5)
    else:
        c.line(u-5,v+split,u+a+5,v+split)
    c.setDash()
    for j,p in enumerate((first,second)):
        dx,dy=(p["x"]-src["x"])*scale,(p["y"]-src["y"])*scale
        pw,ph=p["w"]*scale,p["h"]*scale
        if pw>29 and ph>15:
            label(c,u+dx+pw/2,v+dy+ph/2-3.5,p["id"],10,"mono","centre")
        left=12+j*(w/2-7)
        rect(c,left,38,w/2-17,40,weight=1.1,radius=3)
        rect(c,left+6,45,37,26,FILL[p["id"][0]])
        label(c,left+24.5,54,p["id"],10,"mono","centre")
        action = LABEL[p["id"][0]]
        if p["kind"]=="R":
            action = f'Return at step {p["next_step"]}'
        elif p["kind"]=="C":
            action += f' · step {p["next_step"]}'
        label(c,left+51,62,action,10,"bold",limit=w/2-75)
        label(c,left+51,47,dims(p),10,"mono")
    datum="left" if axis=="x" else "bottom"
    allowance="kerf" if s["stage"]=="B&Q" else "gap"
    label(c,w/2,86,f'{s["at"]:g} mm from {datum}   /   {s["kerf_mm"]:g} mm {allowance}',11,"bold","centre")
    label(c,13,14,"Pending   "+(", ".join(queue) if queue else "none"),9,"text",limit=w-135)
    label(c,w-13,14,f"{remaining} panels left",9,"bold","right")
    c.restoreState()


def summary(c,plan,images,number,start):
    title(c,f"{number}    Check the finished set","Match the P codes to the inventory. Keep each shelf unit together.")
    entries=list(images.items())[start:start+3]
    span=(W-64)/len(entries)
    size=min(340,span-16)
    for i,(name,path) in enumerate(entries):
        x=32+(i+.5)*span
        bottom=292-size/2
        picture(c,path,x-size/2,bottom,size)
        caption=name.replace("_"," ").title()
        label(c,x,bottom-29,caption,15,"bold","centre",limit=span-10)
        count=sum(p["unit"]==name for p in plan["finished"])
        label(c,x,bottom-54,f"{count} finished panels",12,"text","centre")
    foot(c)


def stock_page(c,plan,index):
    sheet=plan["sheets"][index]
    ddict_cells=[]
    for panel in plan["finished"]:
        if panel["sheet"]==sheet["id"]:
            ddict_cells.append(panel)
    count=len(ddict_cells)
    for cut in plan["steps"]:
        if cut["sheet"]==sheet["id"]:
            for piece in (cut["first"],cut["second"]):
                if piece["kind"]=="K":
                    ddict_cells.append(piece)
    title(c,f'{sheet["id"]}    Finished sheet layout',
          f'{dims(sheet)} mm   /   {sheet["stock"]:g} mm plywood   /   {count} finished panels   /   {sheet["panel_area_percent"]:g}% panel area   /   {plan["settings"][2]:g} mm assumed kerf')
    label(c,W-33,H-55,f'Sheet {index+1} of {len(plan["sheets"])}',12,"bold","right")
    scale=min((W-76)/sheet["w"],383/sheet["h"])
    x,y=(W-sheet["w"]*scale)/2,281-sheet["h"]*scale/2
    # Draw the final leaves only. White gaps preserve the kerf between
    # adjacent panels and make the individual reserves visible as well.
    for piece in ddict_cells:
        a,b=piece["w"]*scale,piece["h"]*scale
        u,v=x+piece["x"]*scale,y+piece["y"]*scale
        rect(c,u,v,a,b,FILL[piece["kind"]],weight=.45)
        c.saveState()
        c.translate(u+a/2,v+b/2)
        if a<25 and b>a:
            c.rotate(90)
            a,b=b,a
        size=min(11,b*.68,(a-3)/pdfmetrics.stringWidth(piece["id"],FONT["mono"],1))
        show_size=b>=29 and pdfmetrics.stringWidth(dims(piece),FONT["mono"],8.5)<=a-5
        if size>=7:
            label(c,0,3 if show_size else -size*.32,piece["id"],size,"mono","centre")
            if show_size:
                label(c,0,-10,dims(piece),8.5,"mono","centre")
        c.restoreState()
    rect(c,x,y,sheet["w"]*scale,sheet["h"]*scale,weight=1)
    for left,code,caption in ((38,"P","Finished panel"),(181,"K","Reserve")):
        rect(c,left,47,20,16,FILL[code])
        label(c,left+10,52,code,10,"mono","centre")
        label(c,left+28,51,caption,11,"bold")
    label(c,W-38,51,"Match the P labels to the inventory. All dimensions are in mm.",11,"text","right")
    foot(c)


def book(**kwargs):
    plan=kwargs["plan"]
    images=kwargs["images"]
    path=kwargs["path"]
    fonts()
    path.parent.mkdir(exist_ok=True,parents=True)
    c=canvas.Canvas(str(path),pagesize=(W,H),invariant=1)
    c.setTitle("OOBB shelf units | Plywood cutting plan")
    c.setAuthor("OOBB shelf planner")
    steps=plan["steps"]
    pages=page_plan(step_count=len(steps))
    ddict_pages=[]
    for record in pages:
        if record["kind"] not in ("spacer","back"):
            ddict_pages.append(record)
    pages=ddict_pages
    last=pages[-1]
    for start in range(3,len(images),3):
        pages.append(dict(kind="summary",number=last["number"],start=start))
    extra=0
    for start in range(20,len(plan["finished"]),20):
        pages.insert(3+extra,dict(kind="parts",start=start))
        extra+=1
    for i in range(len(plan["sheets"])):
        pages.insert(1+i,dict(kind="stock",index=i))
    ddict_store=[]
    for step in steps:
        if step["stage"]=="B&Q":
            ddict_store.append(step)
    register_pages=max(1,(len(ddict_store)+7)//8)
    while (len(pages)+register_pages)%4:
        pages.append(dict(kind="spacer"))
    for i in range(register_pages):
        pages.append(dict(kind="back" if i==register_pages-1 else "register",index=i))
    queue={}
    remaining=len(plan["finished"])
    for page in pages:
        role=page["kind"]
        if role=="cover":
            cover(c,plan,images)
        elif role=="details":
            details(c,plan)
        elif role=="parts":
            inventory(c,plan,page.get("start",0))
        elif role=="instructions":
            j=4*page["group"]
            for i,s in enumerate(steps[j:j+4]):
                queue.pop(s["source"]["id"],None)
                for p in (s["first"],s["second"]):
                    if p["kind"] in ("C","R"):
                        queue[p["id"]]=p["next_step"]
                    elif p["kind"]=="P":
                        remaining-=1
                panel(c,s,i,sorted(queue,key=queue.get),remaining)
        elif role=="summary":
            summary(c,plan,images,page["number"],page.get("start",0))
        elif role=="stock":
            stock_page(c,plan,page["index"])
        elif role=="spacer":
            title(c,"Build notes","Date                                      Stock supplier                                      Measured kerf")
            for i in range(17):
                rule(c,32,470-9*mm*i,W-32)
            foot(c)
        elif role in ("register","back"):
            title(c,"Cutting register","Check the source label and dimensions before accepting each store cut.")
            start=page["index"]*8
            store=ddict_store[start:start+8]
            label(c,33,460,"B&Q handover",18,"bold")
            label(c,33,431,f'{len(ddict_store)} store cuts   /   {plan["settings"][2]:g} mm assumed kerf',12)
            label(c,W-33,431,f'Register {page["index"]+1} of {register_pages}',12,"bold","right")
            for i,s in enumerate(store):
                y=389-i*32
                rect(c,34,y,12,12)
                label(c,60,y+2,f'{s["number"]}.  Pass {s["pass"]}   {s["source"]["id"]}   {dims(s["source"])}',10,"mono")
                label(c,256,y+2,f'{s["stock"]:g} mm',10,"mono")
                label(c,323,y+2,f'{s["at"]:g} from '+("left" if s["axis"]=="x" else "bottom"),11)
                label(c,465,y+2,"    /    ".join(p["id"]+" "+dims(p) for p in (s["first"],s["second"])),10,"mono",limit=338)
            if role=="register":
                label(c,33,125,f"Continue on the next page at step {start+9}.",11,"bold")
            if len(ddict_store)<=3:
                for i,s in enumerate(store):
                    a,b=s["first"],s["second"]
                    x=33+i*259
                    k=min(239/s["source"]["w"],124/s["source"]["h"])
                    label(c,x,277,f'{s["number"]}    {s["source"]["id"]}    {s["stock"]:g} mm stock',12,"bold")
                    for p in (a,b):
                        u=x+(p["x"]-s["source"]["x"])*k
                        v=131+(p["y"]-s["source"]["y"])*k
                        w,h=p["w"]*k,p["h"]*k
                        rect(c,u,v,w,h,FILL[p["id"][0]])
                        if w>24 and h>12:
                            label(c,u+w/2,v+h/2-3,p["id"],10,"mono","centre")
            label(c,33,86,"Finish each pass across all sheets. Only the yellow R labels return to the store saw.",13,"bold")
            label(c,33,56,"CNC reference outlines and part positions accompany this book. Confirm all dimensions before machining.",11)
            foot(c)
        c.showPage()
    c.save()
    plan["pages"]=pages

