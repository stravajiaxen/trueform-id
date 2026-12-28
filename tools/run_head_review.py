"""Run the six configured head-review studies in isolated sibling directories.

Usage: python tools/run_head_review.py [--workers 2] [--start 1] [--end 6]
Existing completed stages are reused, but partial optimizer runs are never
overwritten. Review renders are at the native 501 x 585 reference grid.
"""
import argparse, concurrent.futures, json, os, shutil, subprocess, sys
from pathlib import Path

root=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(root))
from inspector.manifest import publish
from experiment import fingerprint

blender=Path(os.environ.get('ZOTH_BLENDER') or shutil.which('blender') or r'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe')
artifact=root/'Blender'; source=artifact/'Extended Wrap Fit'/'Zoth extended wrap.blend'
names=['Control','Orthogonal Emphasis','Orthogonal Only','Regional Balance','Component Balance','Reduced Regularization']
configs=[p for p in sorted((root/'tools/head_experiments').glob('*.json')) if p.name[:2] in {f'{i:02d}' for i in range(1,7)}]
assert len(configs)==len(names)

def step(folder,name,args,threads):
    log=folder.parent/(folder.name+' - '+name+'.log')
    with log.open('wb') as f:
        result=subprocess.run([str(blender),'--factory-startup','--disable-autoexec','-t',str(threads),*map(str,args)],cwd=root,stdout=f,stderr=subprocess.STDOUT)
    if result.returncode: raise RuntimeError(f'{name} failed ({result.returncode}): {log}')

def experiment(i,threads):
    folder=artifact/f'Head Review {i+1:02d} - {names[i]}'
    manifest=folder/'inspector.json'
    if not manifest.exists():
        if folder.exists(): raise ValueError('Partial experiment directory exists: '+str(folder))
        print('Starting',folder.name,flush=True)
        step(folder,'fit',['-b',source,'--python-exit-code','1','-P',root/'tools/fit_orbit.py','--','--full-head','--experiment','--config',configs[i],folder],threads)
    m=json.loads(manifest.read_text())
    if m['provenance']['input_model']['sha256']!=fingerprint(source)['sha256']: raise ValueError('Starting model mismatch')
    # Source images are the historical calibrated renders of this very input blend.
    initial=m['states'][m['state_roles']['initial']]
    if not initial.get('renders'):
        initial['renders']={v:f'../Extended Wrap Fit/{v}.png' for v in m['references']}
        initial['render_resolution']=[1002,1170]
        m['notes'].append('Baseline image artifacts reused from Extended Wrap Fit: common calibrated renders of the exact historical input model.')
        publish(folder,m,artifact)
    if 'final_model' not in m['state_roles']:
        fit=m['states'][m['state_roles']['accepted_fit']]['blend']
        print('Finalizing',folder.name,flush=True)
        step(folder,'final',['-b',folder/fit,'--python-exit-code','1','-P',root/'tools/finalize_head_experiment.py','--',folder],threads)
    m=json.loads(manifest.read_text()); final=m['states'][m['state_roles']['final_model']]
    if set(final.get('renders',{}))!=set(m['references']):
        print('Rendering',folder.name,flush=True)
        step(folder,'render',['-b','--python-exit-code','1','-P',root/'tools/render_experiment.py','--',folder,'--preview','final_model'],threads)
    print('Complete',folder.name,flush=True)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--workers',type=int,default=2);parser.add_argument('--start',type=int,default=1);parser.add_argument('--end',type=int,default=6);args=parser.parse_args()
    threads=max(1,(os.cpu_count() or 4)//args.workers)
    failed=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        jobs={pool.submit(experiment,i,threads):i for i in range(args.start-1,args.end)}
        for future in concurrent.futures.as_completed(jobs):
            try: future.result()
            except Exception as e: failed.append((jobs[future]+1,str(e)));print('FAILED',failed[-1],flush=True)
    if failed: raise SystemExit(1)

if __name__=='__main__':main()
