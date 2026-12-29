from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
d=Path(__file__).resolve().parent
art=d.parent/'Commanding Alignment'
def sheet(file,columns,rows,w,h):
    canvas=Image.new('RGB',(8+(w+8)*len(columns),48+(h+8)*len(rows)),'#13202b')
    draw=ImageDraw.Draw(canvas)
    for i,(title,folder) in enumerate(columns):
        x=8+(w+8)*i
        draw.text((x+5,12),title,font=ImageFont.truetype('segoeuib.ttf',18),
                  fill='#73e7cb' if folder==d else 'white')
        for j,(v,box) in enumerate(rows):
            name=('Commanding crop.png' if v=='commanding' else f'Reference - {v}.png') if folder==art else v+'.png'
            a=Image.open(folder/name).convert('RGB')
            if box:a=a.crop(tuple(round(n*a.width/501) for n in box))
            canvas.paste(a.resize((w,h),Image.Resampling.LANCZOS),(x,48+j*(h+8)))
    canvas.save(d/file,quality=95)
sheet('Portraits.jpg',[('Reference',art),('Study 05',d.parent/'Body-First Study 05 - Skull'/'Transition'),('Eyes and tusks',d)],[(v,None) for v in ('front','side','commanding')],310,362)
sheet('Details.jpg',[('Reference',art),('First transfer',d/'Initial'),('Seated',d)],[('front',(140,170,360,361)),('side',(206,170,426,361)),('commanding',(235,175,455,366))],345,300)
