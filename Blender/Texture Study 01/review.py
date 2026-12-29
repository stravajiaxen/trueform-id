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
sheet('Portraits.jpg',['Reference','Study 07 clay','Study 08 with color'],[[art/('Commanding crop.png' if v=='commanding' else 'Reference - '+v+'.png'),d.parent/'Body-First Study 07 - Beard'/(v+'.png'),d/(v+'.png')] for v in ['front','side','commanding']],334,390)
sheet('Light test.jpg',['Key from left','Key from right'],[[d/'front.png',d/'Reverse.png']],501,585)
views=['Front','Right','Back']
sheet('Full body.jpg',views,[[d/(v+' body.png') for v in views]],420,560)
sheet('Comparison.jpg',['Front reference','Study 08','Texture Study 01'],[[d.parents[1]/'References/Zoth Unarmored Body Study - Front 02.png',parent/'Front body.png',d/'Front body.png']],510,680)
manifest=json.loads((parent/'inspector.json').read_text())
manifest['states']['original']=dict(label='Study 08 hands',blend='../'+parent.name+'/Unarmored Zoth.blend',renders={v.lower():'../'+parent.name+'/'+v+' body.png' for v in views})
manifest['states']['fit'].update(label='Projected skin',blend='Zoth - Projected.blend')
manifest.update(name='Zoth | Texture Study 01',description='Compare Study 08 with five-view skin projection and painted shorts.',algorithm='UV projection with depth checks and local lighting correction',status='Appearance experiment',diagnostics={k:v for k,v in [('Portraits','Portraits.jpg'),('Relighting','Light test.jpg'),('Rest','Rest.png'),('Fingers','Hand.png'),('Projection weights','Confidence.png'),('Comparison','Comparison.jpg')]},summary={'Atlas':'3072 × 3072','Source cameras':5},notes=['The three-quarter portrait is held out. The profile is shared by both sides.','Shorts are painted. Skin behind occlusions is inferred.'])
publish(d,manifest)
