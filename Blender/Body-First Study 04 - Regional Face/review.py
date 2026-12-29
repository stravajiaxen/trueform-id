"""Publish selected measurements, renders and review sheet to Inspector."""
from pathlib import Path
import json,sys
from PIL import Image,ImageDraw,ImageFont
folder=Path(__file__).resolve().parent
sys.path.insert(0,str(folder.parents[1]))
from inspector.manifest import publish
def read(p):return json.loads(p.read_text(encoding='utf8'))
dest=folder/'Regional'
cfg=read(dest/'policy.json')
prefix='../'+cfg['source']+'/'
old=read(folder/prefix/'profile-comparison.json')
source=read(folder/prefix/'inspector.json')
before=read(dest/'initial.json')
after=read(dest/'final.json')
check=read(dest/'checks.json')
assert all(not any(c.values()) for k in ('profile','release') for c in check[k])
trace=read(dest/'trace.json')
views=['front','side','commanding']
states={}
for name,label in [('initial','Profile trial'),('study07','Study 07'),('fit','Regional fit')]:
    tag={'initial':'profile','study07':'study07'}.get(name)
    paths={v:prefix+tag+'-'+v+'.png' if tag else 'Regional/'+v+'.png' for v in views}
    states[name]=dict(label=label,renders=paths)
states['initial']['blend']=prefix+cfg['input']
states['fit']['blend']='Regional/Regional face.blend'
def sheet(name,columns,w):
    h=round(w*585/501)
    im=Image.new('RGB',((w+8)*len(columns)+8,(h+8)*3+54),'#15232b')
    draw=ImageDraw.Draw(im)
    font=ImageFont.truetype('segoeuib.ttf',21)
    for i,col in enumerate(columns):
        x=8+i*(w+8)
        label='Reference' if col=='art' else states[col]['label']
        draw.text((x+5,12),label,font=font,fill='#90e8c2' if col=='fit' else 'white')
        for j,v in enumerate(views):
            path=source['references'][v] if col=='art' else states[col]['renders'][v]
            with Image.open(folder/path) as src:
                im.paste(src.convert('RGB').resize((w,h),Image.Resampling.LANCZOS),(x,54+j*(h+8)))
    im.save(folder/name,quality=95)
sheet('Regional comparison.jpg',['art','initial','study07','fit'],356)
sheet('Review.jpg',['art','study07','fit'],275)
lm=[]
for i,r in enumerate(source['landmarks']):
    key=f'landmark:{i}'
    assert r['profile']==old['measurements']['profile'][key]
    lm.append(dict(label=r['label'],view=r['view'],target=r['target'],initial=before['measurements'][key],
                   study07=r['study07'],fit=after['measurements'][key]))
metrics=[dict(name=k,initial=before['metrics'][k],optimized=after['metrics'][k],unit='px',kind='Mean error')
         for k in ('all',*views,*cfg['radii'])]
publish(folder,dict(schema_version=1,name='Zoth | Regional facial refinement',status='Stage 5 review',
 description='Profile trial, Study 07 skin and fitted Release 1 skin. Attachments excluded.',
 algorithm='Symmetric regional fields with bounded reconciliation',
 states=states,default_state='fit',state_roles=dict(initial='initial',final_model='fit'),
 model_cameras=source['model_cameras'],references=source['references'],landmark_grid=[501,585],
 metrics=metrics,landmarks=lm,parameters=[dict(name='Regional · '+r['label'],initial=0.,optimized=r['value'],lower=0.,upper=1.) for r in trace],
 notes=['Front and profile weight 1, three-quarter weight 0.22. All 217 landmarks are included in the overall mean. Crown and contours are separate.',
        'Study 07 uses its archived framing. Regional fields are specific to the input mesh.'],
 raw_result='Regional/final.json',diagnostics={'Regional comparison':'Regional comparison.jpg'}))

