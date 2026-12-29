import unittest
import numpy as np
from contour_fit import envelope, continuity, solve, curve_terms


class ContourTest(unittest.TestCase):
    def test_crossing_edges_and_axes(self):
        xy = np.array([[0, 0], [4, 4], [0, 4], [4, 0]])
        edges = np.array([[0, 1], [3, 2]])
        for axis in (0, 1):
            y, i, j, t = envelope(xy[:, ::1 if not axis else -1], edges, np.arange(4), axis)
            np.testing.assert_allclose(y, [0, 1, 2, 1])
            np.testing.assert_allclose(y, xy[i, 1]*(1-t)+xy[j, 1]*t)
        with self.assertRaises(ValueError):
            envelope(xy, edges, np.array([10]))

    def test_boundary_strain(self):
        rest = np.array([[0., 0, 0], [1., 0, 0], [0., 1, 0]])
        diff, strain = continuity(rest, np.array([[0, 1, 2]]), [1],
                                  np.array([[[1.], [0.], [0.]]]), .001)
        np.testing.assert_allclose(strain.ravel(), [1., .5])
        self.assertEqual(len(diff), 2)

    def test_hidden_edge_and_backtracking(self):
        xy = np.array([[0, 3], [4, 3]])
        curve = dict(axis=0, weight=1, limit=True, samples=[[i, 2] for i in range(4)])
        terms, _ = curve_terms((xy, np.array([[0, 1]])), np.ones((2, 3, 1)),
                                np.eye(3, 2), curve, 1, 0, 0)
        np.testing.assert_allclose(terms, 0)
        fit = solve(lambda c: None if c[0] > 1 else np.array([[c[0]-2, 1]]), 1)
        np.testing.assert_allclose(fit, 1)

