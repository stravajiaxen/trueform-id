"""Build contact sheets and score outer extents at hand-marked rows."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np,json
D=Path(__file__).resolve().parent
# y, viewer left, viewer right in a 333 x 500 reference thumbnail
marks={'Front':[(80,85,241),(105,70,254),(134,62,255),(172,61,265),(192,60,268),(223,55,261),(255,52,267),(300,46,235),(335,40,234),(383,53,223),(423,70,224),(464,92,241)],
'Right':[(80,125,204),(105,109,215),(137,100,212),(172,94,208),(192,91,211),(223,84,216),(255,78,214),(300,68,210),(335,61,212),(383,54,202),(423,54,197),(464,146,238)]}
def font(sz,bold=False):
    return ImageFont.truetype('C:/Windows/Fonts/segoeui'+('b' if bold else '')+'.ttf',sz)
refs={k:D.parents[1]/'References'/('Zoth Upright Reference - '+v+'.png') for k,v in [('Front','Draft 02'),('Right','Right Side 01')]}
def sheet(name,subtitle,cards,w):
    h=w*3//2
    out=Image.new('RGB',(len(cards)*(w+12)+52,h+171),'#151b24')
    draw=ImageDraw.Draw(out)
    draw.text((32,18),'ZOTH TRUEBLOOD    /    ARMOR STUDY 02',font=font(20,True),fill='#d5ae80')
    draw.text((30,44),subtitle,font=font(34,True),fill='white')
    for i,(label,path) in enumerate(cards):
        x=32+i*(w+12)
        im=Image.open(path).convert('RGBA').resize((w,h),Image.Resampling.LANCZOS)
        tile=Image.new('RGB',(w,h),'#535c66')
        tile.paste(im,mask=im.getchannel('A'))
        out.paste(tile,(x,108))
        draw.text((x,h+118),label,font=font(19,True),fill='#e2e7ed')
    out.save(D/(name+'.jpg'),quality=95)
    out.thumbnail((940,700))
    out.save(D/(name+' small.png'))
sheet('Turnaround','House Trueblood   /   Fitting stance',[(k,D/(k+'.png')) for k in ['Front','Quarter','Right','Back']],510)
sheet('Comparison','Equipped views   /   Silhouette review',[(k+'   /   '+v,p) for k in refs for v,p in [('Artwork',refs[k]),('Release 1',D/('Default '+k+'.png')),('Bespoke',D/(k+'.png'))]],380)
result={}
for key,rows in marks.items():
    result[key]={}
    for label,prefix in [('Release 1','Default '),('Bespoke','')]:
        alpha=np.asarray(Image.open(D/(prefix+key+'.png')).getchannel('A'))
        data=[]
        for y,left,right in rows:
            xx=np.flatnonzero(alpha[round(y*len(alpha)/500)]>127)*333/alpha.shape[1]
            data.append([y,left,right,round(xx.min(),1),round(xx.max(),1)])
        a=np.array(data)
        err=abs(a[:,1:3]-a[:,3:])
        print(key,label,err.mean(),err.mean(1).round(1))
        result[key][label]=dict(mean_absolute_edge_error=round(err.mean(),2),samples=data)
(D/'edges.json').write_text(json.dumps(result,indent=2))

