"""Use the unchanged reference grid for both the overview and details."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

out=Path(__file__).resolve().parent
root=out.parent
bg="#182029"
font=ImageFont.truetype("segoeui.ttf",23)
small=ImageFont.truetype("segoeui.ttf",18)
views=["commanding","front","side"]


def panel(i,v):
    path=[root/"Commanding Alignment"/("Commanding crop.png" if v=="commanding" else "Reference - "+v+".png"),
          root/"Chin Fit"/(v+".png"),out/(v+".png")][i]
    image=Image.open(path).convert("RGBA")
    rgb=Image.new("RGB",image.size,"#353c44")
    rgb.paste(image,mask=image.getchannel("A"))
    return rgb


def sheet(name,rows,height):
    board=Image.new("RGB",(1545,67+len(rows)*(height+42)),bg)
    draw=ImageDraw.Draw(board)
    for i,title in enumerate(["Reference","Previous fit","Manual refinement"]):
        x=10+512*i
        draw.text((x+4,10),title,font=font,fill="#81efdb" if i==2 else "white")
        for j,(label,view,box) in enumerate(rows):
            y=51+j*(height+42)
            if not i:
                draw.text((14,y),label,font=small,fill="#c3cfdc")
            a=panel(i,view)
            factor=a.width/501
            crop=a.crop(tuple(round(c*factor) for c in box))
            tile=crop.resize((501,height),Image.LANCZOS)
            board.paste(tile,(x,y+30))
    board.save(out/(name+".png"))
    board.thumbnail((1000,1180),Image.LANCZOS)
    board.save(out/(name+" preview.png"))


sheet("Comparison",[(label,v,(0,0,501,540)) for label,v in zip(["Commanding","Front","Profile"],views)],540)
sheet("Details",[
    ("Lip line and upper lip border","commanding",(230,264,452,413)),
    ("Chin breadth and jaw angles","front",(117,263,387,444)),
    ("Lower jaw in profile","side",(172,283,422,451)),
    ("Ear tip and outer rim","side",(55,112,305,280))],336)
