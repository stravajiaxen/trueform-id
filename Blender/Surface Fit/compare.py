"""Prepare clean renders and a landmark audit at the reference resolution."""
from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageFont

folder = Path(__file__).resolve().parent
ref = folder.parent/"Commanding Alignment"
manual = folder.parent/"Muzzle Study"
data = json.loads((folder/"results.json").read_text())
views = ["commanding","front","side"]
font = ImageFont.truetype("segoeui.ttf",22)
small = ImageFont.truetype("segoeui.ttf",17)
bg = "#171d23"
teal = "#75eed4"
gold = "#ffcd68"

def panel(path):
    a = Image.open(path).convert("RGBA")
    b = Image.new("RGB",a.size,"#343b43")
    b.paste(a,mask=a.getchannel("A"))
    return b.resize((501,585),Image.LANCZOS)

for audit in [False,True]:
    w,h = (454,350) if audit else (501,520)
    sheet = Image.new("RGB",(3*w+48,3*(h+42)+68),bg)
    draw = ImageDraw.Draw(sheet)
    for i,title in enumerate(["Reference","Manual preset","18-slider fit"]):
        draw.text((15+i*(w+12),13),title,font=font,fill=teal if i==2 else "white")
    for j,view in enumerate(views):
        files = [ref/("Commanding crop.png" if not j else "Reference - "+view+".png"),
                 manual/(view+".png"), folder/(view+".png")]
        y = 53+j*(h+42)
        a,b = data["errors"][view]
        draw.text((16,y),["Commanding","Front","Profile"][j]+f"     /     Mean landmark error    {a:.2f}  →  {b:.2f} px",font=small,fill="#bbcad6")
        for i,file in enumerate(files):
            img = panel(file)
            if audit:
                x0,y0 = [(87,132),(68,81),(109,82)][j]
                img = img.crop((x0,y0,x0+363,y0+280)).resize((w,h),Image.LANCZOS)
                d = ImageDraw.Draw(img)
                for r in data["points"]:
                    if r["view"]!=view:
                        continue
                    def scale(x,y):
                        return ((float(x)-x0)*w/363,(float(y)-y0)*h/280)
                    x,y1 = scale(r["target_x"],r["target_y"])
                    if i:
                        u,v = scale(*r[["","manual","fit"][i]])
                        d.line((x,y1,u,v),fill="#ffffff",width=1)
                        d.ellipse((u-3,v-3,u+3,v+3),fill=teal,outline="black")
                    d.ellipse((x-4,y1-4,x+4,y1+4),outline=gold,width=2)
            else:
                img = img.crop((0,0,w,h))
            sheet.paste(img,(12+i*(w+12),y+30))
    if audit:
        draw.text((300,18),"Gold rings = targets",font=small,fill=gold)
        draw.text((720,18),"Mint dots = surface anchors",font=small,fill=teal)
    sheet.save(folder/("Landmarks.png" if audit else "Comparison.png"))
