"""The app screen of the demo: every button is found once, and its press point is on it."""
import unittest
try:
    import cv2  # noqa: F401
except ImportError as exc:
    raise unittest.SkipTest("OpenCV/NumPy unavailable; install the vision requirements") from exc
import demo_screen


class ScreenTests(unittest.TestCase):
    def setUp(self):
        _, self.targets = demo_screen.find()

    def test_every_button_is_one_target_with_its_press_point_on_it(self):
        self.assertEqual(len(self.targets), 7)  # three buttons, three tools, one drawing
        for name, (x, y, w, h), _ in demo_screen.BUTTONS:
            on_it = [f for _, f, _ in self.targets if x < f.tap_x < x + w and y < f.tap_y < y + h]
            self.assertEqual(len(on_it), 1, name)

    def test_what_the_device_reported_is_not_listed_again(self):
        for x, y, w, h in demo_screen.REPORTED.values():
            self.assertFalse([n for n, f, _ in self.targets if x <= f.tap_x < x + w and y <= f.tap_y < y + h])

    def test_press_points_are_in_the_units_of_the_device(self):
        for _, f, point in self.targets:
            self.assertEqual(point, (round(f.tap_x * 1.5), round(f.tap_y * 1.5)))


if __name__ == "__main__":
    unittest.main()
