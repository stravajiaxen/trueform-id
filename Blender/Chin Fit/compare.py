"""Three camera renders, chin uncertainty annotations and close-ups."""
from pathlib import Path
import json, csv
from PIL import Image, ImageDraw, ImageFont
out=Path(__file__).resolve().parent
base=out.parent/"Native Fit"
refs=out.parent/"Commanding Alignment"
data=json.loads((out/"results.json").read_text())
cfg=json.loads((out/"targets.json").read_text())
points={n:(t,a,b) for n,t,a,b in data["measurements"]}
bg="#182029"
mint="#79ecd8"
gold="#ffd072"
font=ImageFont.truetype("segoeui.ttf",22)
small=ImageFont.truetype("segoeui.ttf",17)
sheet=Image.new("RGB",(1539,1795),bg)
detail=Image.new("RGB",(1539,1170),bg)
estimate=Image.new("RGB",(1539,575),bg)
for canvas in [sheet,detail]:
    d=ImageDraw.Draw(canvas)
    for i,label in enumerate(["Reference","Previous fit","Lip, chin and ear fit"]):
        d.text((14+509*i,12),label,font=font,fill=mint if i==2 else "white")
d=ImageDraw.Draw(estimate)
d.text((15,9),"Where does the chin end?",font=font,fill="white")
for x,label,color in [(435,"Estimated range and center",gold),(783,"Fitted chin",mint),(1030,"Beard tip","white"),(1230,"Previous chin","#f69799")]:
    d.text((x,14),label,font=small,fill=color)
for j,v in enumerate(["commanding","front","side"]):
    y=53+578*j
    label=["Commanding","Front","Profile"][j]
    ImageDraw.Draw(sheet).text((14,y),label,font=small,fill="white")
    ImageDraw.Draw(detail).text((14,53+370*j),label,font=small,fill="white")
    for i,p in enumerate([refs/("Commanding crop.png" if not j else "Reference - "+v+".png"),base/(v+".png"),out/(v+".png")]):
        a=Image.open(p).convert("RGBA")
        b=Image.new("RGB",a.size,"#343b43")
        b.paste(a,mask=a.getchannel("A"))
        x=10+i*509
        panel=b.resize((501,585),Image.LANCZOS)
        sheet.paste(panel.crop((0,0,501,542)),(x,y+28))
        l,t=[(207,219),(129,219),(233,212)][j]
        s=b.width/501
        crop=b.crop(tuple(int(z*s) for z in (l,t,l+250,t+168)))
        detail.paste(crop.resize((500,336),Image.LANCZOS),(x,80+370*j))
        if i==0:
            l,t=[(206,284),(128,233),(232,233)][j]
            inset=panel.crop((l,t,l+250,t+237)).resize((500,474),Image.LANCZOS)
            draw=ImageDraw.Draw(inset,"RGBA")
            target,prev,fit=points[v+" chin"]
            u=2*(target[0]-l)
            lo,hi=[2*(q-t) for q in cfg["chin"][v]["band"]]
            draw.rounded_rectangle((u-52,lo,u+52,hi),9,fill=(245,180,60,44),outline=gold,width=2)
            for pt,color in [(prev,"#f69799"),(cfg["chin"][v]["beard"],"white"),(target,gold),(fit,mint)]:
                xx,yy=2*(pt[0]-l),2*(pt[1]-t)
                draw.ellipse((xx-7,yy-7,xx+7,yy+7),fill=color,outline=bg,width=2)
            estimate.paste(inset,(10+j*509,87))
            d.text((14+j*509,55),label,font=small,fill="white")
for name,img in [("Comparison",sheet),("Mouth",detail),("Chin estimate",estimate)]:
    img.save(out/(name+".png"))
    img.thumbnail((960,1120),Image.LANCZOS)
    img.save(out/(name+" preview.png"))

with (out/"Measurements.csv").open("w",newline="") as stream:
    table = csv.writer(stream)
    table.writerow(["Measurement","Goal x or scalar","Goal y","Previous x or scalar","Previous y","Fitted x or scalar","Fitted y"])
    for i,(name,t,a,b) in enumerate(data["measurements"]):
        table.writerow([name]+[round(z,3) if j==0 or i<60 else "" for v in (t,a,b) for j,z in enumerate(v)])
