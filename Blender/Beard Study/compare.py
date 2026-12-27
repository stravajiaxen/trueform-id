"""Compare the two finished studies on the same calibrated camera grid."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
out=Path(__file__).resolve().parent
ref=out.parent/"Commanding Alignment"
prev=out.parent/"Tusk Study"
def sheet(name,width,height,rows):
    bg="#182029"
    canvas=Image.new("RGB",(3*(width+12)+12,62+len(rows)*(height+42)),bg)
    draw=ImageDraw.Draw(canvas)
    for i,label in enumerate(["Reference","Previous tusks","Rounded crown, tusks and beard"]):
        x=12+(width+12)*i
        draw.text((x+2,10),label,font=ImageFont.truetype("segoeui.ttf",22),fill="#81efdb" if i==2 else "white")
        for j,(title,v,box) in enumerate(rows):
            y=50+(height+42)*j
            if not i:
                draw.text((14,y),title,font=ImageFont.truetype("segoeui.ttf",18),fill="#c3cfdc")
            p=[ref/("Commanding crop.png" if v=="commanding" else "Reference - "+v+".png"),prev/("tusks-"+v+".png"),out/(v+".png")][i]
            src=Image.open(p).convert("RGBA")
            rgb=Image.new("RGB",src.size,"#343b43")
            rgb.paste(src,mask=src.getchannel("A"))
            crop=rgb.crop(tuple(round(t*src.width/501) for t in box))
            canvas.paste(crop.resize((width,height),Image.LANCZOS),(x,y+29))
    canvas.save(out/(name+".png"))
    canvas.thumbnail((970,1150),Image.LANCZOS)
    canvas.save(out/(name+" preview.png"))
sheet("Comparison",501,566,[(v.capitalize(),v,(0,0,501,566)) for v in ("commanding","front","side")])
sheet("Details",500,340,[("Crown","front",(91,24,416,245)),("Lip corners","commanding",(215,241,465,411)),("Tusk curvature","side",(214,218,464,388)),("Beard","front",(103,268,403,472))])
