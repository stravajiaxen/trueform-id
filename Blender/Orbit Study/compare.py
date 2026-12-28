"""Compare the two finished studies on the same calibrated camera grid."""
from pathlib import Path
import json,sys
extended="--extended-wrap" in sys.argv
jaw="--jaw" in sys.argv or extended
detail="--detail" in sys.argv or jaw
out=Path(__file__).resolve().parent
if detail:
    out=out.parent/("Extended Wrap Fit" if extended else "Jaw Wrap Fit" if jaw else "Detail Study")
data=json.loads((out/"results.json").read_text())
from PIL import Image,ImageDraw,ImageFont
ref=out.parent/"Commanding Alignment"
prev=out.parent/("Jaw Wrap Fit" if extended else "Detail Study" if jaw else "Orbit Study" if detail else "Beard Study")
def sheet(name,width,height,rows):
    bg="#182029"
    canvas=Image.new("RGB",(3*(width+12)+12,62+len(rows)*(height+42)),bg)
    draw=ImageDraw.Draw(canvas)
    labels=["Reference","Previous fit","Orbital and ear fit"]
    if detail:
        labels[1:]=["Orbital fit","Detail fit"]
    if jaw:
        labels[1:]=["Detail fit","Jaw and mouth fit"]
    if extended:
        labels[1:]=["Previous jaw fit","Extended wrap"]
    for i,label in enumerate(labels):
        x=12+(width+12)*i
        draw.text((x+2,10),label,font=ImageFont.truetype("segoeui.ttf",22),fill="#81efdb" if i==2 else "white")
        for j,(title,v,box) in enumerate(rows):
            y=50+(height+42)*j
            if not i:
                draw.text((14,y),title,font=ImageFont.truetype("segoeui.ttf",18),fill="#c3cfdc")
            p=[ref/("Commanding crop.png" if v=="commanding" else "Reference - "+v+".png"),prev/(v+".png"),out/(v+".png")][i]
            src=Image.open(p).convert("RGBA")
            rgb=Image.new("RGB",src.size,"#343b43")
            rgb.paste(src,mask=src.getchannel("A"))
            if name=="Ears":
                scale=src.width/501
                ink=ImageDraw.Draw(rgb)
                for key in (["front","right"] if v=="front" else [v]):
                    for column,color in [(1,"#ffbd42")]+([(i+1,"#52ffe9")] if i else []):
                        # Omit extrapolated samples above the rendered tip.
                        tip="Tip R" if key=="right" else "Tip"
                        top=next(o[column+3][1] for o in data["observations"] if o[1]==v and o[2]==tip)
                        points=[(round(r[column]*scale),round(r[0]*scale)) for r in data["rims"][key] if r[0]>=top]
                        ink.line(points,fill=color,width=round(scale*1.5))
                for group,view,point,_,target,old,new in data["observations"]:
                    if group=="ear" and view==v and point in ["Tip","Upper attachment","Lower attachment","Lobe"]:
                        for pt,color in [(target,"#ffbd42")]+([([old,new][i-1],"#52ffe9")] if i else []):
                            x0,y0=[n*scale for n in pt]
                            r=scale*2.5
                            ink.ellipse((x0-r,y0-r,x0+r,y0+r),color)
            crop=rgb.crop(tuple(round(t*src.width/501) for t in box))
            canvas.paste(crop.resize((width,height),Image.LANCZOS),(x,y+29))
    canvas.save(out/(name+".png"))
    canvas.thumbnail((970,1150),Image.LANCZOS)
    canvas.save(out/(name+" preview.png"))
sheet("Comparison",501,585,[(v.capitalize(),v,(0,0,501,585)) for v in ("commanding","front","side")])
sheet("Details",540,315,[
    ("Commanding","commanding",(181,124,433,271)),
    ("Front","front",(129,133,381,280)),
    ("Profile","side",(202,129,454,276))])
sheet("Ears",420,420,[
    ("Commanding   /   gold reference, mint model","commanding",(0,76,220,296)),
    ("Front","front",(40,102,232,294)),
    ("Profile","side",(54,92,262,300))])
if detail:
    sheet("Muzzle",540,315,[
        ("Commanding","commanding",(223,236,475,383)),
        ("Front","front",(129,218,381,365)),
        ("Profile","side",(193,215,445,362))])
if jaw:
    sheet("Jaw",630,342,[
        ("Commanding","commanding",(110,255,460,445)),
        ("Front","front",(75,230,425,420)),
        ("Profile","side",(103,230,453,420))])
