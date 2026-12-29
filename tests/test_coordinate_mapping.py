import unittest

from claudia_server.vision_marks import DisplayImage, rewrite_targets


class MappingTests(unittest.TestCase):
    def test_pixel_coordinates_map_to_device(self):
        display = DisplayImage("simulated", {"x": 20, "y": 40, "w": 1600, "h": 900}, 800, 450, b"", "png")
        self.assertEqual(display.to_device(400, 225), (820, 490))

    def test_vision_target_is_rewritten_to_a_point(self):
        original = {"steps": [{"target": {"element": 7}}, {"target": {"element": 11}}]}
        mapped = rewrite_targets(original, {7: ("simulated", 320, 220)})
        self.assertEqual(mapped["steps"][0]["target"], {"point": {"display_id": "simulated", "x": 320, "y": 220}})
        self.assertEqual(mapped["steps"][1], original["steps"][1])
        self.assertEqual(original["steps"][0]["target"], {"element": 7})
