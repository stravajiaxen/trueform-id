"""Weight-policy regression and holdout tests, independent of Blender."""
import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from head_objective import config,effective,balance,RIM_WEIGHTS

class HeadObjective(unittest.TestCase):
    def setUp(self):
        self.marks=[('ear','front','a',0,[1,2],2.),('ear','front','b',1,[1,2],1.),('jaw','front','c',2,[1,2],5.),
                    ('ear','side','d',3,[1,2],2.),('jaw','side','e',4,[1,2],1.),('ear','commanding','f',5,[1,2],3.)]
        self.pairs=[(0,1,.62),(3,3,1.2),(5,5,.45)]
        self.rims={'front':4,'right':6,'side':5,'commanding':8}
    def test_historical(self):
        w,p,r=effective(config(),self.marks,self.pairs,self.rims)
        self.assertEqual(w,[m[5] for m in self.marks]); self.assertEqual(p,self.pairs)
        for name in r: self.assertAlmostEqual(r[name],RIM_WEIGHTS[name])
    def test_orthogonal_holdout(self):
        c=config({'camera_weights':{'front':1,'side':1,'commanding':0}})
        w,p,r=effective(c,self.marks,self.pairs,self.rims)
        self.assertEqual(w[-1],0); self.assertEqual(p[-1][2],0); self.assertEqual(r['commanding'],0)
        self.assertAlmostEqual(sum(w[:3]),sum(w[3:5])); self.assertAlmostEqual(p[0][2],p[1][2]); self.assertAlmostEqual(r['front']*4+r['right']*6,r['side']*5)
        self.assertAlmostEqual(sum(w),sum(m[5] for m in self.marks))
    def test_region_and_component(self):
        c=config({'camera_weights':{'front':1,'side':1,'commanding':.5},'region_balance':True,'component_weights':{'rims':2}})
        w,p,r=effective(c,self.marks,self.pairs,self.rims)
        self.assertAlmostEqual(w[0]+w[1],w[2]);self.assertAlmostEqual(w[3],w[4]);self.assertAlmostEqual(sum(w[:3]),sum(w[3:5]));self.assertAlmostEqual(w[-1],sum(w[:3])*.5)
        self.assertAlmostEqual(sum(r[k]*v for k,v in self.rims.items()),2*sum(RIM_WEIGHTS[k]*v for k,v in self.rims.items()))
    def test_invalid_config(self):
        with self.assertRaises(ValueError):config({'camera_weights':{'front':1,'side':1}})
        with self.assertRaises(ValueError):config({'component_weights':{'rims':-1}})
