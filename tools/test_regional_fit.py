import unittest
import numpy as np
from regional_fit import propose, constrain_area


class RegionalTest(unittest.TestCase):
    def test_mirror_lock_and_ignored_view(self):
        surface=np.array([[-1.,0,0],[1.,0,0],[0.,1,0]])
        inputs=[dict(point=surface[1],region='a',jacobian=np.array([1,0,0]),error=e,weight=w)
                for e,w in [(5.,1.),(-100.,0.)]]
        policy=dict(radii={'a':1.},limit=.1,huber_px=2.,ridge=.1,protect=1)
        delta,_=propose(surface,np.array([1.,1.,0.]),inputs,['a'],policy)
        np.testing.assert_allclose(delta[:,0],[-.1,.1,0.])
        np.testing.assert_allclose(delta[:,1:],0.)
        np.testing.assert_allclose(delta,propose(surface,np.array([1.,1.,0.]),inputs[:1],['a'],policy)[0])

    def test_orientation_guard(self):
        p=np.array([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]])
        d=np.zeros_like(p)
        d[2,1]=-2
        q=p+constrain_area(p,p,d,np.array([[0,1,2]]),np.array([0.,0.,1.]))
        self.assertGreater(q[2,1],0)
        np.testing.assert_array_equal(q[:2],p[:2])


if __name__=='__main__':
    unittest.main()

