"""One 38.1 × 25.4 mm thermal label per output, in the register's cut order."""
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from working_cutting_pdf import fonts, FONT, dims


def main(**kwargs):
    plan=kwargs["plan"]
    path=kwargs["path"]
    path.parent.mkdir(exist_ok=True,parents=True)
    fonts()
    c=Canvas(str(path),pagesize=(108,72),invariant=1)
    c.setTitle("OOBB shelf cutting labels | Print at actual size")
    c.setViewerPreference("PrintScaling","None")
    ddict_labels=[]
    def line(text,y,size,face="bold",x=5,width=98):
        font=FONT[face]
        size=min(size,width/pdfmetrics.stringWidth(text,font,1))
        c.setFont(font,size)
        c.drawString(x,y,text)
    def sticker(p,sheet,stock,step):
        kind=p["kind"]
        if kind=="P":
            status="FINISHED"
            note=p["unit"]+" / "+p["code"].replace("_"," ")
        elif kind=="K":
            status="RESERVE"
            note="Set aside"
        elif kind=="R":
            status="RETURN"
            note=f'Saw step {p["next_step"]}'
        else:
            status="CNC BLANK" if p["id"].startswith("B") else "CNC REGION"
            note=f'CNC step {p["next_step"]}'
        line(p["id"],49,21,"mono",5,45)
        line(status,58,8,"bold",52,51)
        line(f'{sheet}    {stock:g} mm',48,8,"mono",52,51)
        c.setLineWidth(.65)
        c.line(5,44,103,44)
        line(dims(p)+" mm",29,13)
        line(note[:27] if len(note)<=27 else note[:10]+"…"+note[-16:],16,9)
        line(f'Step {step["number"]}   /   {step["stage"]}   /   {step["source"]["id"]}' if step else "Full sheet",5,7,"mono")
        c.showPage()
        ddict_labels.append(dict(page=len(ddict_labels)+1,id=p["id"],sheet=sheet))
    for step in plan["steps"]:
        for side in ("first","second"):
            sticker(step[side],step["sheet"],step["stock"],step)
    for p in plan["finished"]:
        if p["id"]==p["sheet"]:
            sticker(p,p["sheet"],p["stock"],None)
    c.save()
    plan["labels"]=ddict_labels
