"""Compare the original references and the three stages at the same camera scale."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

out=Path(__file__).resolve().parent
ref=out.parent/"Commanding Alignment"
bg="#182029"
font=ImageFont.truetype("segoeui.ttf",23)
small=ImageFont.truetype("segoeui.ttf",18)
def board(width,height,labels):
    image=Image.new("RGB",(12+(width+12)*len(labels),64+3*(height+42)),bg)
    draw=ImageDraw.Draw(image)
    for i,label in enumerate(labels):
        draw.text((15+(width+12)*i,10),label,font=font,fill="#81efdb" if i==len(labels)-1 else "white")
    return image

all_views=board(501,540,["Reference","Manual refinement","Fitted head","Fitted head with tusks"])
detail=board(480,340,["Reference","Fitted head","With tusks"])
for j,v in enumerate(["commanding","front","side"]):
    for img,h in [(all_views,540),(detail,340)]:
        ImageDraw.Draw(img).text((15,52+j*(h+42)),["Commanding","Front","Profile"][j],fill="#c3cfdc",font=small)
    paths=[ref/("Commanding crop.png" if j==0 else "Reference - "+v+".png"),
           out.parent/"Contour Study"/(v+".png"),out/(v+".png"),out/("tusks-"+v+".png")]
    for i,path in enumerate(paths):
        img=Image.open(path).convert("RGBA")
        rgb=Image.new("RGB",img.size,"#343b43")
        rgb.paste(img,mask=img.getchannel('A'))
        all_views.paste(rgb.resize((501,585),Image.LANCZOS).crop((0,0,501,540)),(12+i*513,81+j*582))
        if i!=1:
            x,y=[(221,219),(134,224),(192,220)][j]
            a=rgb.width/501
            crop=rgb.crop(tuple(round(t*a) for t in [x,y,x+240,y+170]))
            detail.paste(crop.resize((480,340),Image.LANCZOS),(12+[0,2,3].index(i)*492,81+j*382))
for img,title in [(all_views,"Comparison"),(detail,"Tusk detail")]:
    img.save(out/(title+".png"))
    img.thumbnail((1120,1080),Image.LANCZOS)
    img.save(out/(title+" preview.png"))
