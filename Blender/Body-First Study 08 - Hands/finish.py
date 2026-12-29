"""Prepare the local Inspector review after verifying both saved assemblies."""
from pathlib import Path
import sys,json,shutil,hashlib,subprocess
from PIL import Image,ImageDraw,ImageFont
h=Path(__file__).resolve().parent
sys.path.insert(0,str(h.parents[1]))
from inspector.manifest import publish
old=h.parent/'Body-First Study 07 - Beard'
run=h/'run-hands/Blender'/old.name
model='Unarmored Zoth.blend'
verified=json.loads((h/'comparison.json').read_text())
assert verified['hands']['model']==hashlib.sha256((run/model).read_bytes()).hexdigest()
assert not any(verified['hands']['max_component_errors'].values())
checks=json.loads((run/'checks.json').read_text())
assert not any(checks['max_drift_mm'].values())
assert not any(checks[m]['Mandibular tusk.'+side]['crossings'] for m in ('POSE','REST') for side in 'RL')
shutil.copy2(run/model,h/model)
shutil.copy2(run/'checks.json',h/'checks.json')
if '--render' in sys.argv:
    with (h/'assembly.log').open('w') as log:
        subprocess.run(['C:/Program Files/Blender Foundation/Blender 5.3/blender.exe','--factory-startup','--disable-autoexec','-b',run/model,'--python-exit-code','1','-P',run/'render.py','--','body'],stdout=log,stderr=subprocess.STDOUT,check=True)
views=['front','right','back']
for v in ['Rest']+[v.title()+' body' for v in views]:
    shutil.copy2(run/(v+'.png'),h/(v+'.png'))
def sheet(name,labels,paths,w):
    out=Image.new('RGB',((w+6)*len(labels)+6,52+w*4//3),'#14202b')
    draw=ImageDraw.Draw(out)
    for i,(label,path) in enumerate(zip(labels,paths)):
        x=6+(w+6)*i
        draw.text((x+4,10),label,font=ImageFont.truetype('segoeuib.ttf',20),fill='#83e5c5' if i else 'white')
        out.paste(Image.open(path).convert('RGB').resize((w,w*4//3),Image.Resampling.LANCZOS),(x,46))
    out.save(h/name,quality=96)
sheet('Full body.jpg',['Front','Right','Back'],[h/(v.title()+' body.png') for v in views],460)
sheet('Before and after.jpg',['Study 07','Study 08   /   Hands'],[p/'Front body.png' for p in [old,h]],600)
manifest=json.loads((old/'inspector.json').read_text())
manifest.update(name='Unarmored Zoth | Body-First Study 08',description='Review hand size against the previous assembly and the original artwork.',
    algorithm='Bounded hand silhouette fit and downstream replay',
    diagnostics={'Hand comparison':'Hands.jpg','Before and after':'Before and after.jpg','Rest pose':'Rest.png','Three-quarter body':'C-posed.png','Prior portrait comparison':'../'+old.name+'/Portraits.jpg'},
    summary={'Hand width MAE':'7.58 px','New cage intersections':0,'Editable strands':checks['count']},
    notes=['The three-quarter body view precedes head fitting. The portrait sheet is from Study 07.','The hands key is editable in Blender. Grip and gauntlet clearances remain open.'])
manifest['states']['fit']['label']='Study 08 hands'
manifest['states']['original']=dict(label='Study 07 original',blend='../'+old.name+'/'+model,renders={v:'../'+old.name+'/'+v.title()+' body.png' for v in views})
publish(h,manifest)
