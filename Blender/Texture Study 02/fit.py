import sys,json,subprocess
from pathlib import Path
d=Path(__file__).resolve().parent
prev=d.parent/'Texture Study 01'
sys.path.extend([str(d.parents[1]/'tools'),str(d.parent/'Commanding Alignment'/'.fit_deps')])
from skin_fit import fit,patches,lab,loss
import numpy as np
regions=json.loads((d/'regions.json').read_text())
def samples(folder=None):
    grouped={}
    for name,spec in regions.items():
        if spec['role']!='fit':continue
        path=folder/(name+'.png') if folder else d/spec['ref']
        grouped.setdefault(spec['group'],[]).append(patches(path,spec['boxes']))
    return {k:np.vstack(v) for k,v in grouped.items()}
def report():
    rows={}
    for name,spec in regions.items():
        ref=lab(patches(d/spec['ref'],spec['boxes']))
        row=dict(role=spec['role'])
        for folder in (prev,d/'Fitted'):
            e=lab(patches(folder/(name+'.png'),spec['boxes']))-ref
            row[folder.name]=dict(robust=loss(e),median_deltaE76=float(np.median(np.linalg.norm(e,axis=1))),bias=e.mean(0).tolist(),patch_deltaE76=np.linalg.norm(e,axis=1).tolist())
        rows[name]=row
        print(name,[(k,round(v['median_deltaE76'],2)) for k,v in row.items() if k!='role'])
    regressions=[name for name,row in rows.items() if row['Fitted']['robust']>row[prev.name]['robust']]
    print('Review regressions',regressions)
    (d/'validation.json').write_text(json.dumps(dict(views=rows,regressions=regressions),indent=2))
if __name__=='__main__':
    exe=sys.argv[1]
    subprocess.run([sys.executable,str(d/'masks.py')],check=True)
    trials={}
    def render(step,params):
        name='trial'+str(step) if step else 'Fitted'
        trials[name]=params
        (d/'trials.json').write_text(json.dumps(trials,indent=2))
        with (d/(name+'.log')).open('w') as log:
            subprocess.run([exe,'--factory-startup','-b',str(prev/'Zoth - Projected.blend'),'--python-exit-code','1','-P',str(d/'build.py'),'--']+(['--trial'] if step else [])+[name],stdout=log,stderr=subprocess.STDOUT,check=True)
        return samples(d/name)
    best,history=fit(samples(),samples(prev),render)
    (d/'history.json').write_text(json.dumps(dict(best=best,history=history),indent=2))
    render(0,best['gains'])
    report()
    subprocess.run([exe,'--factory-startup','-b',str(prev/'Zoth - Projected.blend'),'--python-exit-code','1','-P',str(d/'verify.py'),'--','Fitted'],check=True)
    for script in ('test.py','review.py'):
        subprocess.run([sys.executable,str(d/script)],check=True)
