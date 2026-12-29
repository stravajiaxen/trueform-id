"""Run archived fits in a private parallel project tree. Never target study outputs."""
from pathlib import Path
import subprocess,sys,shutil,os
here=Path(__file__).resolve().parent
root=here.parents[1]
assert sys.argv[1] in ('control','hands')
work=here/('run-'+sys.argv[1])
bl=Path('C:/Program Files/Blender Foundation/Blender 5.3/blender.exe')
targets=Path(os.environ['APPDATA'])/'Blender Foundation/Blender/5.3/extensions/blender_org/mpfb/data/targets'
def study(i):return next((root/'Blender').glob(f'Body-First Study {i:02}*'))
d=[None]+[work/'Blender'/study(i).name for i in range(1,8)]
src=d[1]/'Stage 4 review/Shoulder trial.blend'
def copy(p):
    dst=work/p.relative_to(root)
    dst.parent.mkdir(exist_ok=True,parents=True)
    shutil.copy2(p,dst)
for p in (root/'Blender/Commanding Alignment').glob('*.png'):copy(p)
for name in ['Orbit Study','Detail Study','Jaw Wrap Fit']:
    for p in (root/'Blender'/name).glob('*'):
        if p.suffix in ['.json','.py']:copy(p)
if not src.exists():
    for name in ['tools','assets','inspector']:
        for p in (root/name).rglob('*'):
            if p.suffix in ['.py','.json']:copy(p)
    for i in range(1,8):
        for p in study(i).glob('*'):
            if p.suffix=='.py' or p.name in ['landmarks.json','release1-skull.json','settings.json','regional.json','profile.json','recipe.json','evidence.json','donor.npz'] or (i==5 and p.suffix in ['.npy','.npz']):copy(p)
    for path in (root/'Blender').glob('Head Review 0[37]*'):
        for p in path.glob('*'):
            if p.name in ['Zoth review head.blend','inspector.json'] or p.suffix in ['.png','.jpg']:copy(p)
    src.parent.mkdir()
    shutil.copy2(study(1)/'Stage 4 review'/src.name if sys.argv[1]=='control' else here/'Hands.blend',src)
def run(i,model,script,*args):
    script=d[i]/script
    log=work/(str(i)+'-'+script.stem+('-profile' if '--profile' in args else '')+'.log')
    print(log.name,flush=True)
    with log.open('w') as f:
        subprocess.run([bl,'--factory-startup','--disable-autoexec','-b',model,'--python-exit-code','1','-P',script,'--',*args],cwd=work,stdout=f,stderr=subprocess.STDOUT,check=True)
out=d[2]/'Release 1'
a=d[3]
face=d[4]/'Regional/Regional face.blend'
skull=d[5]/'Transition/Transition.blend'
eyes=d[6]/'Eyes and tusks.blend'
final=d[7]/'Unarmored Zoth.blend'
steps=[
(2,src,'fit_head.py','--release1',out,targets),
(3,out/'Zoth body and head proportions.blend','prepare.py'),
(3,a/'Transferred.blend',work/'tools/fit_orbit.py','--full-head','--body-fit','--config','tools/head_experiments/03-orthogonal-only.json',a),
(3,a/'Full head.blend','refine.py'),
(3,a/'Zoth full head fit.blend','guard.py'),
(3,a/'Zoth validated head.blend','compare.py','--fit-only'),
(3,a/'Zoth validated head.blend','profile.py'),
(3,a/'Zoth profile trial.blend','compare.py','--profile','--fit-only'),
(3,a/'Zoth profile trial.blend','verify.py'),
(4,a/'Zoth profile trial.blend','fit.py','--policy','regional.json','Regional'),
(4,face,'check_render.py','--verify'),
(5,face,'build.py'),
(5,skull,'verify.py'),
(6,skull,'attach.py'),
(6,eyes,'verify.py'),
(7,eyes,'build.py'),
(7,final,'verify.py')]
for step in steps[int(sys.argv[2]) if len(sys.argv)>2 else 0:]:run(*step)




