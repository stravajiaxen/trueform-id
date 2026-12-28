"""Comparison sheets using the saved cameras and identical image bounds."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
here=Path(__file__).resolve().parent
out=here/'Stage 4 review'
def sheet(name,rows,labels,box,w):
    x,y,r,b=box
    h=round(w*(b-y)/(r-x))
    page=Image.new('RGB',(3*w+32,len(rows)*(h+8)+60),'#19242c')
    d=ImageDraw.Draw(page)
    font=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',22)
    for i,label in enumerate(labels):
        d.text((17+i*(w+8),13),label,font=font,fill='#95e0c8' if i==2 else 'white')
    for j,row in enumerate(rows):
        for i,file in enumerate(row):
            im=Image.open(file)
            crop=tuple(round(c*im.size[k%2]/(768,1024)[k%2]) for k,c in enumerate(box))
            page.paste(im.crop(crop).resize((w,h),Image.LANCZOS),(8+i*(w+8),58+j*(h+8)))
    page.save(out/(name+'.jpg'),quality=95)
views=['front','back','right']
rows=[(here.parents[1]/'References'/f'Zoth Unarmored Body Study - {v.title()} 02.png',here/f'foot-final-{v}.png',out/f'trial-POSE-{v}.png') for v in views]
labels=['Unarmored 02','Foot fit','Shoulder trial']
sheet('Shoulders',rows[:2],labels,(174,85,594,335),380)
sheet('Full body',rows,labels,(112,0,656,1024),335)
def row(name,mode):
    return [out/f'{name}-{mode}-{v}.png' for v in ('front','review','back')]
sheet('Pose and rest',[[here/'foot-final-front.png',out/'body-POSE-review.png',here/'foot-final-back.png'],
    row('trial','POSE'),row('body','REST'),row('trial','REST')],['Front','Three-quarter','Back'],(0,0,768,1024),370)
