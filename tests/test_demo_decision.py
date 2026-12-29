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
    def test_the_arrow_in_most_ways_goes_first(self):
        turns = list(demo.play())
        self.assertEqual([t["number"] for t in turns], [1, 2, 3, 4, 5, 7, 8, 6])
        self.assertEqual(demo.in_front(turns[0]["marks"]),
                         {1: [], 2: [], 3: [], 4: [2, 1], 5: [3], 6: [8], 7: [5, 2, 1], 8: [4, 7]})

    def test_the_count_agrees_with_the_perception_code_in_every_look(self):
        """That code finds a free path, or the first arrow in the way, from the pixels."""
        for turn in demo.play():
            numbers = {f.label: n for n, f in turn["marks"]}
            for n, f in turn["marks"]:
                met = demo.in_front(turn["marks"])[n]
                self.assertEqual(f.arrow.path, "blocked" if met else "free")
                if met:
                    self.assertEqual(numbers[f.arrow.blocked_by], met[0])
            self.assertEqual(demo.in_front(turn["marks"])[turn["number"]], [])  # only a free arrow is chosen

    def test_a_way_turns_from_red_to_blue_to_green_as_arrows_leave(self):
        counts, colors = [], []
        for turn in demo.play():
            f = dict(turn["marks"]).get(7)
            if f is None:
                break
            counts.append(len(demo.in_front(turn["marks"])[7]))
            # A point of the way just in front of the head, in the picture itself.
            x, y = f.arrow.tip[0] * demo.ZOOM, (f.arrow.tip[1] - 20) * demo.ZOOM
            blue, green, red = (int(v) for v in demo.annotate(turn["raw"], turn["marks"])[y, x])
            colors.append(max((red, "red"), (blue, "blue"), (green, "green"))[1])
        self.assertEqual(counts, [3, 2, 1, 1, 1, 0])
        self.assertEqual(colors, ["red", "red", "blue", "blue", "blue", "green"])

    def test_the_choice_follows_the_written_rule(self):
        for turn in demo.play():
            waiting = demo.in_front(turn["marks"])
            holds = {n: sum(n in met for met in waiting.values()) for n in waiting if not waiting[n]}
            self.assertEqual(turn["number"], min(n for n in holds if holds[n] == max(holds.values())))

    def test_nothing_is_chosen_when_no_path_is_free(self):
        # Four arrows in a ring: each one points at the next one's line.
        ring = [((200, 150), (560, 150), (1, 0)), ((650, 100), (650, 460), (0, 1)),
                ((700, 550), (340, 550), (-1, 0)), ((250, 600), (250, 240), (0, -1))]
        marks = demo.look(demo.png(demo.scene(ring)))
        self.assertTrue(all(demo.in_front(marks).values()))
        self.assertEqual(len(marks), 4)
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
