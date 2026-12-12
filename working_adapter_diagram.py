"""OOBB T adapter dimensions from the bracket records and printable meshes."""
from pathlib import Path

import fitz
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

from working_cutting_pdf import W, H, TEAL, YELLOW, FONT, fonts
from working_preview import render
from working_fixings import closeup

WIDTH=1280
HEIGHT=WIDTH*H/W
PAPER="#FAF9F6"
INK="#121212"
DARK="#00595D"
LINE="#ABC3C1"
WOOD="#EAC58F"
DIM="#254548"


def stem(stock):
    return "tee_t_"+f"{stock:g}".replace(".","d")+"_mm"


def draw(**kwargs):
    short=kwargs["short"]
    long=kwargs["long"]
    folder=kwargs["folder"]
    output=kwargs["output"]
    meshes=kwargs["meshes"]
    stock=short["stock_mm"]
    plate=short["thickness"]
    edge=long["edge_hole"]
    opening=stock+short["clearance_mm"]
    wall=edge["wall_mm"]
    pitch=max(h["x"] for h in short["circles"])
    bore=2*short["circles"][0]["r"]
    xmin,ymin,_=meshes[1].bounds[0]
    width,height,_=meshes[1].extents
    outer=long["outer_offset_mm"]
    if (plate!=long["thickness"] or short["guide_depth_mm"]!=long["guide_depth_mm"]
            or short["edge_hole"] or edge["axis"]!="y" or edge["diameter_mm"]!=bore):
        raise ValueError("The paired T adapters need a common grip and one long underside bore.")
    fonts()
    path=output/(stem(stock)+".pdf")
    c=Canvas(str(path),pagesize=(W,H),invariant=1)
    c.setTitle(f"OOBB T adapters | {stock:g} mm plywood")
    c.scale(W/WIDTH,W/WIDTH)
    def text(x,y,value,size=16,style="text",align="left",colour=INK):
        c.setFont(FONT[style],size)
        c.setFillColor(HexColor(colour))
        {"left":c.drawString,"centre":c.drawCentredString,"right":c.drawRightString}[align](x,HEIGHT-y,value)
    def line(x,y,xx,yy,colour=LINE,weight=1):
        c.setStrokeColor(HexColor(colour))
        c.setLineWidth(weight)
        c.line(x,HEIGHT-y,xx,HEIGHT-yy)
    def rect(x,y,w,h,fill,border=None):
        c.setFillColor(HexColor(fill))
        c.setStrokeColor(HexColor(border or fill))
        c.setLineWidth(1.2)
        c.rect(x,HEIGHT-y-h,w,h,fill=1,stroke=int(bool(border)))
    def circle(x,y,r):
        c.setFillColor(HexColor(PAPER))
        c.setStrokeColor(HexColor(DARK))
        c.setLineWidth(1.4)
        c.circle(x,HEIGHT-y,r,stroke=1,fill=1)
        line(x-4,y,x+4,y,DIM)
        line(x,y-4,x,y+4,DIM)
    def dim(x1,x2,y,ref,caption,below=False):
        for x in (x1,x2):
            line(x,ref,x,y+(6 if below else -6))
            line(x-4,y+4,x+4,y-4,DIM,1.5)
        line(x1,y,x2,y,DIM,1.35)
        text((x1+x2)/2,y+(23 if below else -10),caption,16,"bold","centre",DIM)
    def image(pic,x,y,size):
        c.drawImage(ImageReader(pic),x,HEIGHT-y-size,size,size)
    def key(x,y,letter,name,value):
        rect(x,y-17,23,23,DARK)
        text(x+11.5,y,letter,15,"mono","centre",PAPER)
        text(x+34,y,name,16,"bold")
        text(x+355,y,value,17,"mono","right",DARK)

    rect(0,0,WIDTH,HEIGHT,PAPER)
    rect(40,34,11,43,TEAL)
    rect(55,34,5,43,YELLOW)
    text(78,72,"T adapters",43,"bold")
    text(329,69,f"{stock:g} mm plywood",23,"text","left",DARK)
    text(1240,46,"OOBB    /    SHELF UNIT     05",16,"mono","right",DARK)
    text(1240,72,"All dimensions in mm   /   Short and long shown at the same scale",16,"text","right")
    line(40,98,1240,98)
    line(640,116,640,492)
    for i,part in enumerate((short,long)):
        x=40+i*620
        reach=part["guide_depth_mm"]
        text(x,137,"Short" if not i else "Long",26,"bold")
        text(x+578,135,"Front screws only" if not i else "Front screws + edge screw",17,"bold","right",DARK)
        ddict_view=[]
        ddict_view.append(dict(triangles=meshes[i].triangles))
        image(render(panels=ddict_view,size=680,camera=(34,-32),view_span=87),x-3,153,305)
        # Looking up at the continuous outside wall. Depth increases to the right.
        scale=218/width
        half=meshes[i].extents[0]*scale/2
        centre=x+440
        left=centre-(plate+reach)*scale/2
        front=left+plate*scale
        rear=front+reach*scale
        c.saveState()
        profile=c.beginPath()
        profile.roundRect(left,HEIGHT-309-half,rear-left,2*half,part["edge_radius_mm"]*scale)
        c.clipPath(profile,stroke=0)
        rect(left,309-half,plate*scale,2*half,DARK)
        rect(front,309-half,reach*scale,2*half,TEAL,DARK)
        c.restoreState()
        dim(front,rear,182,309-half,f"A   Grip depth   {reach:g}")
        dim(left,rear,437,309+half,f"B   Overall depth   {plate+reach:g}",True)
        if i:
            hole=front+scale*edge["depth_mm"]
            circle(hole,309,scale*edge["diameter_mm"]/2)
            line(hole,309-scale*bore/2,hole,262,DARK)
            text(hole,255,"H",16,"mono","centre",INK)
            line(front,309,hole-scale*bore/2,309,DARK)
            line(hole,331,hole,367,DARK)
            line(front,360,hole,360,INK,1.3)
            for pos in (front,hole):
                line(pos-4,364,pos+4,356,INK,1.4)
            line(hole,360,rear+17,360,DARK)
            text(rear+22,365,f'D   {edge["depth_mm"]:g}',16,"mono","left")
        text(x+149,483,f'E   Face width   {meshes[i].extents[0]:g}',15,"text","centre",DIM)
        text(centre,483,"Underside",15,"text","centre",DIM)

    line(40,508,1240,508)
    line(428,528,428,854)
    line(842,528,842,854)
    text(40,548,"Long face",22,"bold")
    text(458,548,"Channel fit",22,"bold")
    text(813,548,f'R{short["edge_radius_mm"]:g} outside   /   90° seat',16,"bold","right",DARK)
    text(872,548,"Edge screw on the long T",22,"bold")
    # Orthographic front elevation from the actual face outline.
    scale=min(252/width,139/height)
    ox=229
    oy=701+ymin*scale
    shape=c.beginPath()
    for i,(a,b) in enumerate(long["outline"]):
        (shape.moveTo if i==0 else shape.lineTo)(ox+a*scale,HEIGHT-oy+b*scale)
    shape.close()
    c.setFillColor(HexColor(TEAL))
    c.setStrokeColor(HexColor(DARK))
    c.setLineWidth(1.4)
    c.drawPath(shape,fill=1,stroke=1)
    for h in long["circles"]:
        circle(ox+h["x"]*scale,oy-h["y"]*scale,h["r"]*scale)
    x0=ox+xmin*scale
    top=701-height*scale
    dim(x0,2*ox-x0,719,701,"E",True)
    hole_x=ox-outer*scale
    hole_y=oy-scale*bore/2
    line(hole_x,hole_y,hole_x,top+26,DARK)
    text(hole_x,top+21,"H",16,"mono","centre",INK)
    for yy in (top,701):
        line(x0-27,yy,ox-(opening/2+wall)*scale if yy==top else x0,yy)
        line(x0-24,yy+4,x0-16,yy-4,DIM,1.5)
    line(x0-20,top,x0-20,701,DIM)
    text(x0-37,(top+701)/2+6,"F",17,"bold","centre",DIM)
    line(ox,oy,ox+outer*scale-scale*bore/2,oy,DARK)
    line(ox,oy,ox,oy-outer*scale+scale*bore/2,DARK)
    text(ox+outer*scale/2,oy-7,f"G {outer:g}",15,"mono","centre")
    text(ox-(opening/2+wall)*scale-8,oy-outer*scale/2+4,f"G {outer:g}",15,"mono","right")
    key(40,784,"E","Face width, short / long",f"{meshes[0].extents[0]:g} / {width:g}")
    key(40,815,"F","Face height, short / long",f"{meshes[0].extents[1]:g} / {height:g}")
    key(40,846,"G","Arm offset, short / long",f"{pitch:g} / {outer:g}")

    # A section through one arm, away from the fixing hole.
    s=min(8.5,126/(opening+2*wall))
    face=511
    inside=face+plate*s
    high=657-opening*s/2
    low=657+opening*s/2
    end=inside+short["guide_depth_mm"]*s
    c.saveState()
    outside=c.beginPath()
    outside.roundRect(face,HEIGHT-low-wall*s,end-face,(opening+2*wall)*s,short["edge_radius_mm"]*s)
    c.clipPath(outside,stroke=0)
    rect(face,high-wall*s,plate*s,(opening+2*wall)*s,DARK)
    rect(inside,high-wall*s,end-inside,wall*s,TEAL,DARK)
    rect(inside,low,end-inside,wall*s,TEAL,DARK)
    c.restoreState()
    rect(inside,657-stock*s/2,777-inside,stock*s,WOOD)
    for y in (657-stock*s/3,657,657+stock*s/3):
        line(inside,y,777,y,"#C99D63",1.1)
    rect(603,643,145,28,WOOD)
    text(676,663,f"{stock:g} mm plywood",16,"bold","centre")
    dim(face,inside,high-wall*s-13,high-wall*s,"C")
    line(end-15,high-wall*s/2,end+17,high-wall*s/2,DARK)
    line(end+17,high-wall*s/2,end+32,high-wall*s/2-19,DARK)
    text(end+38,high-wall*s/2-17,"J",16,"bold","left",DIM)
    for yy in (high,low):
        line(777,yy,797,yy)
        line(788,yy+4,796,yy-4,DIM,1.4)
    line(792,high,792,low,DIM)
    text(803,663,"I",17,"bold","left",DIM)
    text(636,752,f'K   Total clearance   {short["clearance_mm"]:g}   /   {short["clearance_mm"]/2:g} per side',15,"bold","centre",DIM)
    key(458,784,"C","Front plate thickness",f"{plate:g}")
    key(458,815,"I","Inside channel width",f"{opening:g}")
    key(458,846,"J","Wall thickness",f"{wall:g}")

    image(closeup(folder=folder,part=long,state="edge"),941,556,222)
    key(872,799,"D","Edge-hole setback",f'{edge["depth_mm"]:g}')
    key(872,834,"H","All screw holes",f"Ø{bore:g}")
    line(40,866,1240,866)
    text(40,891,"Measure A and D from the front edge of the plywood, where it meets the back of the plate.",16,"bold","left",DARK)
    text(1240,891,"B = A + C",18,"mono","right",DARK)
    c.showPage()
    c.save()
    with fitz.open(path) as doc:
        doc[0].get_pixmap(matrix=fitz.Matrix(2.4,2.4)).save(path.with_suffix(".png"))

