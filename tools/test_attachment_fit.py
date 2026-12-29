import unittest
from types import SimpleNamespace
import numpy as np
from attachment_fit import sphere_seat, seat_clearance, transfer_anchor


class AttachmentTest(unittest.TestCase):
    def test_sphere(self):
        helper = np.array([[-1., -1, -1], [1., 1, 1]])
        rim = np.array([[2., -.8, .6], [2., -.8, -.6]])
        center, radius = sphere_seat(helper, rim, 1, .2)
        np.testing.assert_allclose(center, [2, .2, 0])
        self.assertEqual(radius, 1)

    def test_depth_sign(self):
        tree = SimpleNamespace(ray_cast=lambda *args: (SimpleNamespace(y=-.9),))
        self.assertLess(seat_clearance(tree, np.zeros(3), 1), 0)
        self.assertGreater(seat_clearance(tree, np.array([0,.2,0]), 1), 0)

    def test_anchor_translation_and_scale(self):
        a = np.array([[1., 0, 0], [3., 0, 0]])
        b = a + [0, 0, 80]
        np.testing.assert_allclose(transfer_anchor([2,1,0], a, b, .5), [2,.5,80])
