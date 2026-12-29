"""Run with python tools/test_skin_fit.py in the Trueform checkout."""
from pathlib import Path
import sys,unittest
sys.path.append(str(Path(__file__).resolve().parents[1]/'Blender/Commanding Alignment/.fit_deps'))
from skin_fit import fit,lab,loss
import numpy as np

class TestFit(unittest.TestCase):
    def test_lab(self):
        np.testing.assert_allclose(lab([[0,0,0],[255,255,255],[255,0,0]]),
            [[0,0,0],[100,0,0],[53.24,80.09,67.20]],atol=.02)
    def test_nonlinear_recovery_with_bad_sample(self):
        rng=np.random.default_rng(35)
        baseline={k:rng.uniform(75,180,(30,3)) for k in ['head','body']}
        gains={'head':[.78,.98,.86],'body':[1.15,.95,.99]}
        def render(_,p):
            return {k:v*np.array(p[k])**.7 for k,v in baseline.items()}
        target=render(0,gains)
        target['body'][0]=[20,30,240]
        best,history=fit(target,baseline,render)
        for k in gains:np.testing.assert_allclose(best['gains'][k],gains[k],atol=.025)
        self.assertTrue(best['score']<history[0]['score'])
    def test_reject_worse_render(self):
        start={'face':np.array([[100.,110.,100.]])}
        target={'face':start['face']*.8}
        best,_=fit(target,start,lambda step,g:{'face':start['face']*1.5})
        self.assertEqual(best['step'],0)
    def test_identity(self):
        start={'skin':np.array([[120.,95.,63.]])}
        best,h=fit(start,start,lambda *_:self.fail('Unexpected render'))
        self.assertEqual(len(h),1)
        self.assertEqual(best['score'],0)
if __name__=='__main__':unittest.main()
