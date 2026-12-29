import unittest
import numpy as np
from beard_fit import weights, surface, grow


class BeardTest(unittest.TestCase):
    def test_surface_transfer(self):
        tri = np.array([[[0.,0,0],[1.,0,0],[0,1.,0]]])
        point = np.array([[.3,.2,0.]])
        w = weights(tri,point)
        target,n = surface(2*tri+1,w)
        np.testing.assert_allclose(target,2*point+1)
        np.testing.assert_allclose(n,[[0,0,1]])

    def test_style_keeps_roots_and_emerges(self):
        s = dict(seed=1,width=.04,depth=.06,height=.08,side_length=.01,
                 chin_length=.03,growth=[0,0,-1],convergence=12,lift=.1,
                 outward=.2,wave=0,volume=.5,embed=.0003,radius=[.0001,.0002])
        p = np.array([[.07,0.,0.],[0,0,0]])
        n = np.array([[1.,0,0],[0,-1.,0]])
        a,r = grow(p,n,np.zeros(3),s)
        b,_ = grow(p,n,np.zeros(3),dict(s,chin_length=.05))
        np.testing.assert_allclose(a[:,0],b[:,0])
        self.assertGreater(a[0,-1,0],p[0,0])
        self.assertTrue((r[:,-1]<r[:,0]).all())
        self.assertLess(b[1,-1,2],a[1,-1,2])
