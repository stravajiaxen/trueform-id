from pathlib import Path
import csv
from PIL import Image, ImageDraw, ImageFont

folder=Path(__file__).resolve().parent
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',20)
small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',14)
views=[
    ('Three-quarter','Commanding crop.png','Optimization targets.csv','Three-view fit render.png'),
    ('Front','Reference - front.png','Optimization targets - front.csv','Three-view fit front.png'),
    ('Profile','Reference - side.png','Optimization targets - side.csv','Three-view fit side.png'),
]
colors={'camera':'#fff0ad','skull':'#8af1ff','ears':'#9bff93','face':'#ffaae2'}
def landmarks():
    width,height=501,585
    canvas=Image.new('RGB',(width*3,height+38),'#26282e')
    draw=ImageDraw.Draw(canvas)
    for index,(name,reference,targets,_) in enumerate(views):
        x=index*width
        img=Image.open(folder/reference).convert('RGB')
        markers=ImageDraw.Draw(img)
        with (folder/targets).open(encoding='utf-8-sig',newline='') as stream:
            for number,row in enumerate(csv.DictReader(stream),1):
                cx,cy=(int(row[axis]) for axis in ('reference_x','reference_y'))
                color=colors[row['group']]
                markers.ellipse((cx-4,cy-4,cx+4,cy+4),fill=color,outline='black')
                markers.text((cx+5,cy-10),str(number),font=small,fill=color,stroke_width=2,stroke_fill='black')
        canvas.paste(img,(x,38))
        draw.text((x+10,5),name,font=font,fill='white')
    canvas.save(folder/'Three-view marked references.png')

def comparison():
    width,height=337,394
    row_height=height+28
    canvas=Image.new('RGB',(width*3,row_height*3),'#26282e')
    draw=ImageDraw.Draw(canvas)
    for row,(name,reference,_,result) in enumerate(views):
        for index,(label,file) in enumerate([
            ('Reference',reference),('Previous fit',f'Previous fit review {row}.png'),
            ('Three-view fit',result),
        ]):
            img=Image.open(folder/file).convert('RGBA')
            img.thumbnail((width,height),Image.Resampling.LANCZOS)
            x=index*width
            y=row*row_height
            canvas.paste(img,(x,y+28),img)
            draw.text((x+8,y+2),f'{name} · {label}',font=font,fill='white')
    canvas.save(folder/'Three-view comparison.png')

if __name__=='__main__':
    import sys
    (comparison if '--comparison' in sys.argv else landmarks)()
