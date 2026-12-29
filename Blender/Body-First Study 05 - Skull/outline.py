from pathlib import Path
import sys,json
import numpy as np
from PIL import Image,ImageDraw
folder=Path(__file__).resolve().parent
sys.path.insert(0,str(folder.parents[1]/'tools'))
from contour_fit import envelope
mesh=dict(np.load(folder/'mesh.npz'))
cfg=json.loads((folder/'evidence.json').read_text())
im=Image.new('RGB',(1002,350),'#14202a')
draw=ImageDraw.Draw(im)
for c in cfg['curves']:
    offset=501 if c['view']=='front' else 0
    draw.line([(x+offset,y) for x,y in (c['samples'] if not c['axis'] else [r[::-1] for r in c['samples']])],'white',2)
for label,band,color in [('Regional','locked','#f97865'),('Transition','transition','#48e7cc')]:
    g=dict(np.load(folder/(band+'.npz')))
    p=g['p'].copy()
    if label!='Regional':p+=g['A']@np.load(folder/(label+'.npy'))
    for v,offset in [('side',0),('front',501)]:
        m=mesh[v]
        xy=p@m[:3]+m[3]
        for axis,u in [(0,np.arange(120,357)),(1,np.arange(80,304))]:
            if axis and offset:continue
            y=envelope(xy,g['edges'],u,axis)[0]
            if not axis:
                i=y.argmin()
                print(label,v,'apex',y[i], 'rise at 25px',(y[i-25]+y[i+25])/2-y[i])
            draw.line([(float(a)+offset,float(b)) for a,b in (zip(y,u) if axis else zip(u,y))],color,1)
im.save(folder/'outline.png')
