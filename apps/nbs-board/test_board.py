import unittest

from drawing import PALETTE, points, svg, validate


def obj(uid, x):
    return {
        "id": uid,
        "kind": "Box",
        "p": [x, 0, x + 60, 60],
        "text": "a < b & c",
        "color": PALETTE[0],
    }


class DrawingTests(unittest.TestCase):
    def test_connections_track_nodes(self):
        a, b = obj(1, 0), obj(2, 150)
        link = {**obj(3, 0), "kind": "Link", "a": 1, "b": 2}
        data = validate([a, b, link])
        self.assertEqual(points(link, {1: a, 2: b}), [60, 30, 150, 30])
        self.assertIn("a &lt; b &amp; c", svg(data))
        with self.assertRaises(ValueError):
            validate([a, link])

    def test_reject_bad_colour(self):
        with self.assertRaises(ValueError):
            validate([{**obj(1, 1), "color": "bad"}])
