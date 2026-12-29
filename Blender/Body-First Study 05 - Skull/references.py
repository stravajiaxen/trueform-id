"""Prepare visible contour samples and document the lower-confidence boundaries."""
from pathlib import Path
import json
import numpy as np
from PIL import Image
folder=Path(__file__).resolve().parent
art=folder.parent/'Commanding Alignment'
def outline(view,axis,lo,hi):
    rgb=np.asarray(Image.open(art/f'Reference - {view}.png').convert('RGB')).astype(float)
    r,g,b=rgb.transpose(2,0,1)
    skin=(r-b>15)&(r-g>6)
    return [[i,int(np.flatnonzero((skin.T if axis==0 else skin)[i])[0])] for i in range(lo,hi+1)]
curves=[
 dict(name='front vault',view='front',axis=0,weight=1.,samples=outline('front',0,166,333)),
 dict(name='profile vault',view='side',axis=0,weight=1.,samples=outline('side',0,120,356)),
 dict(name='rear scalp',view='side',axis=1,weight=.7,samples=outline('side',1,80,139)),
 dict(name='upper neck',view='side',axis=1,weight=1.,samples=outline('side',1,212,303))]
# Bridge the occlusion for fairness only, with low confidence.
visible=np.array(curves[2]['samples']+curves[3]['samples'])
curves.append(dict(name='bridge',view='side',axis=1,weight=.32,
    samples=[[i,float(np.interp(i,*visible.T))] for i in range(134,261)]))
# The pinna obscures the skull. Use endpoints only to constrain excessive outward projection.
curves.append(dict(name='ear overlap',view='side',axis=1,weight=.3,limit=True,samples=outline('side',1,144,211)))
config=dict(curves=curves,body_crown=12,body_weight=10,turn=18,bend=220,offset=.65,ridge=700,
            locked=[1.495,1.535],transition=[1.467,1.508],transition_limit=.018,
            tests=[['Contour','locked',False],['FairLocked','locked',True],['Transition','transition',True]])
(folder/'evidence.json').write_text(json.dumps(config,indent=1)+'\n')

