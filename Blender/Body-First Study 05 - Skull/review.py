from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
folder=Path(__file__).resolve().parent
def sheet(name,rows,w):
    h=round(w*585/501)
    width=len(rows[0])*(w+8)+8
    im=Image.new('RGB',(width,len(rows)*(h+48)+8),'#13202b')
    draw=ImageDraw.Draw(im)
    font=ImageFont.truetype('segoeuib.ttf',17)
    for j,row in enumerate(rows):
        for i,(label,v) in enumerate(row):
            x,y=8+i*(w+8),8+j*(h+48)
            art=label=='Art'
            path=folder.parent/'Commanding Alignment'/('Commanding crop.png' if v=='commanding' else f'Reference - {v}.png') if art else folder/label/f'{v}.png'
            title={'Art':'Reference','Regional':'Study 04','Contour':'Contour only','FairLocked':'Locked neck','Transition':'Transition'}[label]
            draw.text((x+4,y+4),title+'   /   '+v,font=font,fill='#73e7cb' if label=='Transition' else 'white')
            im.paste(Image.open(path).convert('RGB').resize((w,h),Image.Resampling.LANCZOS),(x,y+40))
    im.save(folder/(name+'.jpg'),quality=94)
sheet('Profile',[[(k,'side') for k in ['Regional','Contour','FairLocked','Transition']]],310)
sheet('Portraits',[[(k,v) for k in ['Art','Regional','Transition']] for v in ['side','front','commanding']],325)
sheet('Orbit',[[(k,v) for v in pair for k in ['Regional','Transition']] for pair in [('back','rear'),('high','oblique')]],260)
