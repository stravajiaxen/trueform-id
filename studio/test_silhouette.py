import unittest
import numpy as np
from silhouette import Silhouette, MaskView


class TestSilhouette(unittest.TestCase):
    def test_pixel_union_keeps_gaps_and_counts_overlapping_triangles_once(self):
        # Four rectangles around an opening, plus a duplicate covering the left edge.
        points,faces=[],[]
        for left,top,right,bottom in [(1,1,3,9),(7,1,9,9),(3,1,7,3),(3,7,7,9),(1,1,3,9)]:
            i=len(points)
            points.extend([(left,top),(right,top),(right,bottom),(left,bottom)])
            faces.extend([(i,i+1,i+2),(i,i+2,i+3)])
        expected=np.zeros((10,10),bool)
        expected[1:9,1:9]=True
        expected[3:7,3:7]=False
        renderer=Silhouette(np.array(faces))
        view=MaskView(expected,[10,10])
        xy=np.array(points)
        score,projected=view.compare(renderer,xy)
        np.testing.assert_array_equal(projected,expected)
        self.assertEqual(score,1)
        self.assertLess(view.compare(renderer,xy+[1,0])[0],1)
