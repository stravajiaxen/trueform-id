import unittest
import numpy as np
from silhouette import Silhouette, MaskView
from body_evidence import BodyEvidence, view_weights


class TestSilhouette(unittest.TestCase):
    def test_rear_texture_warp_moves_interior_and_preserves_order(self):
        from paint_reference import warp_rear
        rear=np.zeros((160,100),np.uint8)
        rear[10:150,30:70]=1
        desired=np.roll(rear,4,axis=1)
        rgb=np.repeat((rear*180)[:,:,None],3,axis=2)
        _,_,x,report=warp_rear(rgb,rear,desired[:,::-1])
        self.assertGreater(report["after"],report["before"])
        self.assertGreater(report["min_horizontal_scale"],0)
        self.assertLess(x[80,50],48)

    def test_direction_weights_share_frontal_evidence(self):
        self.assertEqual(view_weights(["front","right","back"]),{"front":.5,"back":0,"right":.5})
        self.assertEqual(view_weights(["back","right"]),{"back":.5,"right":.5})
        self.assertEqual(view_weights(["front","back"]),{"front":1,"back":0})
        self.assertEqual(view_weights([]),{})

    def test_limb_shift_and_width_are_distinct_in_original_pixels(self):
        target=np.zeros((100,80),bool)
        target[10:90,30:41]=True
        evidence=BodyEvidence(MaskView(target,[80,100]),dict(neck=[35,28,2],
                        **{"knee.R":[35,50,2],"ankle.R":[35,85,2]}),[.5,0,0])
        shifted=np.roll(target,2,axis=1)
        measured=evidence.measure(shifted,28,True)
        self.assertTrue(measured["rows"])
        for row in measured["rows"]:
            self.assertEqual(row["center_px"],4)
            self.assertEqual(row["width_px"],0)
        self.assertAlmostEqual(measured["head_error"]["axis"],0)

    def test_dense_upper_arm_separation_and_missing_edges(self):
        from body_evidence import regional_review
        mask=np.zeros((100,100),bool)
        mask[5:90,40:60]=True
        mask[20:70,20:32]=True
        mask[20:40,30:45]=True
        marks={"neck":[50,25,2],"shoulder.R":[26,20,1],"elbow.R":[26,68,1]}
        ev=BodyEvidence(MaskView(mask,[100,100]),marks,[.5,0,0])
        ref=ev.measure(mask,25,True)
        self.assertGreater(len(ref["rows"]),20)
        self.assertEqual(ref["contour_cost"],0)
        self.assertEqual(ref["gaps"]["R"]["reference_grid"],40)
        changed=mask.copy()
        changed[32:40,32:40]=False
        changed[40:70,20:24]=False
        d=ev.measure(changed,25,True)
        self.assertEqual(d["gaps"]["R"]["error_px"],-16)
        self.assertEqual(d["limbs"]["shoulder-elbow.R"]["width_bias"],-8)
        self.assertEqual(d["rows"][0]["left_px"],8)
        self.assertEqual(d["rows"][0]["right_px"],0)
        issues=regional_review({"front":{"directional":d}},{"front":1},{"front":ev})
        self.assertIn("front shoulder-elbow.R width",issues)
        self.assertIn("front underarm gap R",issues)
        merged=mask.copy()
        merged[20:70,30:50]=True
        for test in (merged,np.zeros_like(mask)):
            r=ev.measure(test,25,True)
            self.assertGreater(r["contour_cost"],d["contour_cost"])
            self.assertEqual(r["limbs"]["shoulder-elbow.R"]["visible"],0)
        profile=BodyEvidence(MaskView(mask,[100,100]),marks,[1,0,0],"right")
        self.assertFalse(profile.rows)

    def test_controls_use_local_arm_volume(self):
        from anatomy_controls import WIDTHS
        names={name for section,name,_ in WIDTHS}
        self.assertFalse({"upperarm-scale-horiz","lowerarm-scale-horiz"} & names)
        self.assertTrue({"upperarm-scale-vert","lowerarm-scale-vert","measure-upperarm-circ",
                         "measure-calf-circ","measure-thigh-circ","measure-knee-circ"}<=names)

    def test_absent_reference_edges_and_bad_local_fit_require_review(self):
        from body_evidence import regional_review
        mask=np.zeros((100,100),bool)
        mask[5:95,15:85]=True
        marks={"neck":[50,20,2],"shoulder.L":[70,23,2],"elbow.L":[74,50,2]}
        ev=BodyEvidence(MaskView(mask,[100,100]),marks,[1,0,0])
        d=ev.measure(mask,20)
        d["hands"]={"L":.50}
        data={"directional":d,"regions":{"Thigh band":.6},"iou":.99}
        problems=regional_review({"front":data},{"front":1},{"front":ev})
        self.assertIn("front shoulder-elbow.L unobservable",problems)
        self.assertIn("front Thigh band overlap",problems)
        self.assertIn("front hand L overlap",problems)
        self.assertFalse(regional_review({"back":data},{"back":0},{"back":ev}))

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
