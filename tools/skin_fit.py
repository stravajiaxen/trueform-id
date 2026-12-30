"""Fit regional texture gains to matched reference patches with a renderer callback."""
import numpy as np
from PIL import Image

def lab(rgb):
    x=np.clip(np.asarray(rgb,dtype=float)/255,0,1)
    lin=np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
    xyz=lin@np.array([[.4124564,.2126729,.0193339],[.3575761,.7151522,.1191920],[.1804375,.072175,.9503041]])
    t=xyz/[.95047,1,1.08883]
    f=np.where(t>(6/29)**3,np.cbrt(t),t/(3*(6/29)**2)+4/29)
    x,y,z=f.T
    return np.stack([116*y-16,500*(x-y),200*(y-z)],axis=-1)

def patches(path,boxes):
    with Image.open(path) as image:
        im=image.convert('RGB')
        vals=[]
        for l,t,r,b in boxes:
            if not (0<=l<r<=im.width and 0<=t<b<=im.height):raise ValueError((path,l,t,r,b))
            vals.append(np.median(np.asarray(im.crop((l,t,r,b))),axis=(0,1)))
        return np.array(vals)

def loss(errors,scale=6):
    # Smooth robust loss on the length of each Lab residual.
    return float(np.mean(np.sqrt(scale**2+np.sum(errors**2,axis=1))-scale))

def fit(target,initial,render,max_steps=4,tolerance=.015):
    from scipy.optimize import least_squares
    """Optimize shared gain per region. Always select on measured render error."""
    groups=sorted(target)
    gains={k:np.ones(3) for k in groups}
    current=initial
    history=[]
    slope={k:np.ones(3) for k in groups}
    radius=.23
    for step in range(max_steps+1):
        losses={k:loss(lab(current[k])-lab(target[k])) for k in groups}
        score=float(np.mean(list(losses.values())))
        row=dict(step=step,score=score,losses=losses,gains={k:gains[k].tolist() for k in groups},
                 samples={k:current[k].tolist() for k in groups})
        history.append(row)
        print(step,score,row['gains'],flush=True)
        if step==0 or score<best['score']:
            improvement=(best['score']-score) if step else np.inf
            best=row
            if improvement<tolerance:break
        else:
            radius*=.4
        if step==max_steps:break
        next_gains={}
        for k in groups:
            anchor=np.array(best['gains'][k])
            rgb=np.array(best['samples'][k])
            goal=lab(target[k])
            def residual(log_gain):
                prediction=rgb*np.exp((log_gain-np.log(anchor))*slope[k])
                e=lab(prediction)-goal
                # One soft-L1 weight per patch, including outliers in any channel.
                return (e*np.sqrt(2/(1+np.sqrt(1+(e**2).sum(1,keepdims=True)/36)))).ravel()
            x=np.log(anchor)
            sol=least_squares(residual,x,bounds=(np.maximum(x-radius,np.log(.55)),np.minimum(x+radius,np.log(1.45))))
            next_gains[k]=np.exp(sol.x)
        if max(np.max(abs(next_gains[k]-np.array(best['gains'][k]))) for k in groups)<.004:break
        # A smaller trust region may still propose the same quantized texture.
        if any(all(np.max(abs(next_gains[k]-old['gains'][k]))<.0005
                   for k in groups) for old in history):break
        current=render(step+1,{k:v.tolist() for k,v in next_gains.items()})
        for k in groups:
            delta=np.log(next_gains[k]/np.array(best['gains'][k]))
            sens=np.median(np.log((current[k]+1)/(np.array(best['samples'][k])+1)),axis=0)
            slope[k]=np.clip(np.divide(sens,delta,out=slope[k].copy(),where=abs(delta)>.018),.35,1.6)
        gains=next_gains
    return best,history
