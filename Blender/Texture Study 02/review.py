from pathlib import Path
import sys,json
from PIL import Image,ImageDraw,ImageFont
d=Path(__file__).resolve().parent
sys.path.insert(0,str(d.parents[1]))
from inspector.manifest import publish
parent=d.parent/'Body-First Study 08 - Hands'
art=d.parent/'Commanding Alignment'
def sheet(file,labels,rows,w,h):
    canvas=Image.new('RGB',(12+(w+12)*len(labels),50+(h+12)*len(rows)),'#14202b')
    draw=ImageDraw.Draw(canvas)
    for i,label in enumerate(labels):
        x=12+i*(w+12)
        draw.text((x+2,12),label,font=ImageFont.truetype('segoeuib.ttf',20),fill='#84e6c6' if i==len(labels)-1 else 'white')
        for j,row in enumerate(rows):
            im=Image.open(row[i]).convert('RGB').resize((w,h),Image.Resampling.LANCZOS)
            canvas.paste(im,(x,50+j*(h+12)))
    canvas.save(d/file,quality=95)

from measure import prev,refs
best=d/'Fitted'
labels=['Reference','Study 01','Inverse fit']
sheet('Portraits.jpg',labels,[[art/('Commanding crop.png' if v=='commanding' else 'Reference - '+v+'.png'),prev/(v+'.png'),best/(v+'.png')] for v in ['front','commanding','side']],334,390)
sheet('Comparison.jpg',labels,[[refs/'Zoth Unarmored Body Study - Front 02.png',prev/'Front body.png',best/'Front body.png']],450,600)
sheet('Light test.jpg',['Key from left','Key from right'],[[best/'front.png',best/'Reverse.png']],501,585)
views=['Front','Right','Back']
sheet('Full body.jpg',views,[[best/(v+' body.png') for v in views]],390,520)
manifest=json.loads((prev/'inspector.json').read_text())
def state(label,folder,blend='Zoth - Olive.blend'):
    return dict(label=label,blend=folder+'/'+blend,renders={v.lower():folder+'/'+v+' body.png' for v in views})
states=dict(fit=state('Inverse fit','Fitted'),original=state('Study 01','../Texture Study 01','Zoth - Projected.blend'))
diagnostics={'Portraits':'Portraits.jpg','Body':'Comparison.jpg','Relighting':'Light test.jpg','Hand':'Fitted/Hand.png','Rest':'Fitted/Rest.png'}
for key,folder,label in [('balanced','Balanced','Manual olive'),('warm','Warm','Deeper olive'),('strong','Strong','Strong green')]:
    if (d/folder/'Zoth - Olive.blend').exists():states[key]=state(label,folder)
if 'balanced' in states:
    sheet('Options.jpg',['Study 01','Inverse fit','Manual olive'],[[p/'front.png' for p in [prev,best,d/'Balanced']]],375,438)
    diagnostics['Variants']='Options.jpg'
manifest.update(name='Zoth | Texture Study 02',description='Compare automatically fitted skin to Study 01 under fixed lighting.',algorithm='Robust patch optimization in CIELAB',states=states,diagnostics=diagnostics,notes=['Only front face and front body patches informed the gain fit. Profile, right and back check transfer.','The original projection already used all five images.'])
publish(d,manifest)
