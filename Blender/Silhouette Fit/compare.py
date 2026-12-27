"""Compare the new fit against the previous fit."""
from pathlib import Path
import csv
import json
from PIL import Image, ImageDraw, ImageFont

import sys
study = Path(__file__).resolve().parent
native = "--native" in sys.argv
folder = study.parent/"Native Fit" if native else study
previous = study if native else study.parent/"Surface Fit"
base = previous
ref = folder.parent/"Commanding Alignment"
data = json.loads((folder/"results.json").read_text())
font = ImageFont.truetype("segoeui.ttf",23)
small = ImageFont.truetype("segoeui.ttf",18)
gold, mint, bg = "#ffd268","#5efada","#171d23"
names = (["Reference","MakeOrc only","MakeOrc + native MPFB"] if native else
         ["Reference","Landmarks only","Landmarks + profile"])
sheet = Image.new("RGB",(1530,1690),bg)
detail = Image.new("RGB",(1530,956),bg)
faces = Image.new("RGB",(1530,1420),bg)
for canvas in (sheet,detail,faces):
    d = ImageDraw.Draw(canvas)
    for i,text in enumerate(names):
        d.text((14+507*i,10),text,font=font,fill=mint if i==2 else "white")
for j,v in enumerate(["commanding","front","side"]):
    y = 49+j*545
    draw = ImageDraw.Draw(sheet)
    a,b = data["previous_errors"][v][1],data["errors"][v][1]
    draw.text((14,y),["Commanding","Front","Profile"][j]+f"    /    Mean landmark error    {a:.2f} → {b:.2f} px",font=small,fill="#bacad6")
    for i,path in enumerate([ref/("Commanding crop.png" if not j else "Reference - "+v+".png"),base/(v+".png"),folder/(v+".png")]):
        a = Image.open(path).convert("RGBA")
        panel = Image.new("RGB",a.size,"#343b43")
        panel.paste(a,mask=a.getchannel("A"))
        x = 7+507*i
        sheet.paste(panel.resize((501,585),Image.LANCZOS).crop((0,0,501,505)),(x,y+31))
        left,top = [(187,157),(125,134),(171,150)][j]
        z = panel.width/501
        box = tuple(round(n*z) for n in (left,top,left+250,top+223))
        faces.paste(panel.crop(box).resize((500,446),Image.LANCZOS),(x,56+455*j))
        if j!=2:
            continue
        for k,(name,left,top,width,height) in enumerate([("nose",301,183,133,103),("jaw",149,242,169,131)]):
            trace = data["contours"][name]
            scale = panel.width/501
            box = tuple(round(z*scale) for z in (left,top,left+width,top+height))
            crop = panel.crop(box).resize((501,388),Image.LANCZOS)
            d = ImageDraw.Draw(crop)
            for key,color in [("target",gold),(["target","previous","fitted"][i],mint)]:
                pts = [((u-left)*501/width,(v-top)*388/height) for u,v in trace[key]]
                d.line(pts,fill="#1c2427",width=5)
                d.line(pts,fill=color,width=3)
                if not i:
                    break
            detail.paste(crop,(x,84+430*k))
            if not i:
                u,w = trace["mae"]
                ImageDraw.Draw(detail).text((14,50+430*k),["Nose outline","Estimated jaw–neck boundary"][k]+f"    /    Mean absolute gap    {u:.2f} → {w:.2f} px",fill="white",font=small)
d = ImageDraw.Draw(detail)
d.text((14,918),"Gold = reference trace",fill=gold,font=small)
d.text((515,918),"Mint = model contour",fill=mint,font=small)
d.text((1025,918),"Errors use the 501 × 585 reference grid",fill="white",font=small)
sheet.save(folder/"Comparison.png")
detail.save(folder/"Contours.png")
faces.save(folder/"Face detail.png")

if native:
    prior = json.loads((base/"results.json").read_text())
    directions = json.loads((folder/"native.json").read_text())
    with (folder/"Slider changes.csv").open("w",newline="") as stream:
        table = csv.writer(stream)
        table.writerow(["Source","Control","Negative","Positive","Previous","Fitted","Change"])
        def row(group,name,ends,a,b):
            table.writerow([group,name,*ends,round(a,5),round(b,5),round(b-a,5)])
        for name,(_,value,_) in prior["sliders"].items():
            row("MakeOrc",name,["","increase"],value,data["sliders"][name][1])
        for name,(a,b) in data["native_signed"].items():
            row("MPFB",name,directions[name],a,b)
