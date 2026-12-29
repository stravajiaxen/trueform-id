"""Publish skin comparisons using same-sized, uncropped head renders."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import sys,json
here=Path(__file__).resolve().parent
root=here.parent
sys.path.insert(0,str(root.parent))
from inspector.manifest import publish
def read(file):return json.loads(file.read_text(encoding='utf8'))
study=read(root/'Head Review 07 - Anatomy Refinement/inspector.json')
test=read(here/'comparison.json')
other=read(here/'profile-comparison.json')
views=['front','side','commanding']
labels={'ref':'Reference','skull':'Release 1 start','study07':'Study 07','fit':'Full fit','profile':'Profile trial'}
def sheet(tags,vs,name,width):
    height=round(width*585/501)
    im=Image.new('RGB',((width+8)*len(tags)+8,(height+8)*len(vs)+54),'#162026')
    draw=ImageDraw.Draw(im)
    font=ImageFont.truetype('segoeuib.ttf',21)
    for i,tag in enumerate(tags):
        x=8+i*(width+8)
        draw.text((x+5,12),labels[tag],font=font,fill='#89e1cc' if tag=='profile' else 'white')
        for j,v in enumerate(vs):
            f=study['references'][v] if tag=='ref' else f'{tag}-{v}.png'
            with Image.open(here/f) as img:
                im.paste(img.convert('RGB').resize((width,height),Image.Resampling.LANCZOS),(x,54+j*(height+8)))
    im.save(here/name,quality=94)
sheet(['ref','skull','study07','fit','profile'],views,'Comparison.jpg',324)
sheet(['ref','study07','profile'],views,'Likeness.jpg',300)
sheet(['ref','study07','fit','profile'],['side'],'Profile.jpg',318)
states={}
for tag in ('skull','study07','fit','profile'):
    states[tag]=dict(label=labels[tag],renders={v:f'{tag}-{v}.png' for v in views})
states['skull']['blend']='../Body-First Study 02 - Head Proportions/Release 1/Zoth body and head proportions.blend'
states['fit']['blend']='Zoth validated head.blend'
states['profile']['blend']='Zoth profile trial.blend'
landmarks=[]
for row in study['observations']:
    if row['kind']!='image_landmark':continue
    pts={k:(other if k=='profile' else test)['measurements'][k][row['id']] for k in states}
    landmarks.append(dict(label=row['label'],view=row['view'],target=row['target'],**pts))
m=other['metrics']
metrics=[dict(name=k,kind='Mean error',unit='px',initial=m['skull'][k],optimized=m['profile'][k]) for k in ['all',*views,'crown','lid','nose','mouth','ear','jaw']]
params=[dict(name=k,optimized=v) for k,v in test['controls'].items()]
publish(here,dict(schema_version=1,name='Zoth | Body-first full head',status='Stage 5 review',
    description='Skin only. Reference, starting skull, Study 07, full fit and posterior adjustment.',
    algorithm='Full-head fit and anatomy refinement',landmark_grid=[501,585],
    states=states,state_roles=dict(initial='skull',final_model='profile'),default_state='profile',
    model_cameras={v:'Head close-up · '+v for v in views},parameters=params,
    references=study['references'],metrics=metrics,landmarks=landmarks,
    notes=['Metrics compare the Release 1 starting skull to the profile trial. The three-quarter view was excluded from fitting.',
           'Study 07 uses its archived framing. The body-first cameras include the earlier eye-centering pan.'],
    raw_result='profile-comparison.json',diagnostics={'All stages':'Comparison.jpg','Profile':'Profile.jpg'}))
if all((here/f'integrated-{v}.png').exists() for v in ('front','right','back')):
    im=Image.new('RGB',(1296,1024),'#162026')
    for i,v in enumerate(('front','right','back')):
        with Image.open(here/f'integrated-{v}.png') as img:
            im.paste(img.crop((172,0,596,1024)),(4+432*i,0))
    im.save(here/'Body.jpg',quality=94)
