"""The simulated look, choose, move loop of the demo."""
import tempfile
import unittest
from pathlib import Path
try:
    import cv2
except ImportError as exc:
    raise unittest.SkipTest("OpenCV/NumPy unavailable; install the vision requirements") from exc
import demo_decision as demo


class DecisionTests(unittest.TestCase):
    def test_the_arrow_in_the_way_goes_first_and_every_move_follows_a_new_look(self):
        turns = list(demo.play())
        self.assertEqual([t["number"] for t in turns], [2, 1, 3, 4])
        # Arrow 4 has two lines above it: the second one shows only in the look after the first has left.
        self.assertEqual([demo.blockers(t["marks"]) for t in turns], [{4: 2}, {4: 1}, {}, {}])

    def test_only_a_free_arrow_is_chosen(self):
        for turn in demo.play():
            self.assertNotIn(turn["number"], demo.blockers(turn["marks"]))

    def test_nothing_is_chosen_when_no_path_is_free(self):
        # Four arrows in a ring: each one points at the next one's line.
        ring = [((200, 150), (560, 150), (1, 0)), ((650, 100), (650, 460), (0, 1)),
                ((700, 550), (340, 550), (-1, 0)), ((250, 600), (250, 240), (0, -1))]
        marks = demo.look(demo.png(demo.scene(ring)))
        self.assertEqual(len(demo.blockers(marks)), 4)
        self.assertIsNone(demo.choose(marks))

    @unittest.skipUnless(hasattr(cv2, "imwriteanimation"), "this OpenCV version cannot save GIF files")
    def test_the_animation_is_written_and_can_be_read(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "decision.gif"
            self.assertTrue(demo.save_gif(path))
            ok, animation = cv2.imreadanimation(str(path))
        self.assertTrue(ok)
        self.assertEqual(len(animation.frames), len(demo.frames()))


if __name__ == "__main__":
    unittest.main()
