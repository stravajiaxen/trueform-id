from pathlib import Path
import sys,json
from PIL import Image,ImageDraw,ImageFont
d=Path(__file__).resolve().parent
sys.path.insert(0,str(d.parents[1]))
from inspector.manifest import publish
checks=json.loads((d/'checks.json').read_text())
assert not any(checks['max_drift_mm'].values())
assert all(checks[mode]['Mandibular tusk.'+s]['crossings']==0 for s in 'RL' for mode in ['REST','POSE'])
art=d.parent/'Commanding Alignment'
prior=d.parent/'Body-First Study 06 - Eyes and Tusks'
def sheet(name,columns,rows,w,h):
    im=Image.new('RGB',((w+8)*len(columns)+8,48+(h+8)*len(rows)),'#14202b')
    draw=ImageDraw.Draw(im)
    font=ImageFont.truetype('segoeuib.ttf',18)
    for i,(title,paths) in enumerate(columns):
        x=8+i*(w+8)
        draw.text((x+5,12),title,font=font,fill='#83e5c5' if i==len(columns)-1 else 'white')
        for j,v in enumerate(rows):
            a=Image.open(paths(v)).convert('RGB').resize((w,h),Image.Resampling.LANCZOS)
            im.paste(a,(x,48+j*(h+8)))
    im.save(d/name,quality=95)
sheet('Portraits.jpg',[('Reference',lambda v:art/('Commanding crop.png' if v=='commanding' else 'Reference - '+v+'.png')),
      ('Study 06',lambda v:prior/(v+'.png')),('First transfer',lambda v:d/'Transfer'/(v+'.png')),
      ('Study 07',lambda v:d/(v+'.png'))],['front','side','commanding'],276,322)
vs=['front','right','back']
sheet('Full body.jpg',[(v.title(),lambda _,v=v:d/(v.title()+' body.png')) for v in vs],[0],390,520)
refs={v:'../Body-First Study 01 - Camera and Pose/inspector-references/'+v+'.png' for v in vs}
publish(d,dict(schema_version=1,scope='body',name='Unarmored Zoth | Body-First Study 07',
    description='First assembled unarmored character. Review pose and proportions against the body views. Open the portrait sheet to inspect facial hair and tusks.',
    algorithm='Surface anchors and procedural hair curves',status='Release 1 review candidate',
    landmark_grid=[768,1024],references=refs,model_cameras={v:v.title()+' · camera 2' for v in vs},
    states=dict(fit=dict(label='Unarmored Zoth',blend='Unarmored Zoth.blend',
                          renders={v:v.title()+' body.png' for v in vs})),
    default_state='fit',diagnostics={'Portrait comparisons':'Portraits.jpg','Rest pose':'Rest.png','Front portrait':'front.png',
                                    'Profile portrait':'side.png','Three-quarter portrait':'commanding.png'},
    summary={'Editable strands':checks['count'],'Tusk crossings':0,'Skin drift':'0 mm'},
    notes=['Use Material colors for the 3D beard preview. The viewer samples strands as ribbons. Portraits show the complete groom.',
           'Display pose and rest checked. Expression motion and fabrication remain separate work.']))
