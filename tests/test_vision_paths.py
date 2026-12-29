"""Selected offline direction and path regression tests from Claudia."""
import unittest
try:
    import cv2
    import numpy as np
except ImportError as exc:
    raise unittest.SkipTest("OpenCV/NumPy unavailable; install the vision requirements") from exc
from claudia_server import vision_marks, vision_paths

SETTINGS = {**vision_marks.DEFAULTS, "ocr": False}
NOW_ONLY = {**SETTINGS, "paths_waves": 1}  # only what is free now: no later waves
DARK = (45, 31, 30)
LINE = (235, 175, 170)
STEP = {"right": (1, 0), "left": (-1, 0), "down": (0, 1), "up": (0, -1)}


def png(image) -> bytes:
    ok, out = cv2.imencode(".png", image)
    assert ok
    return out.tobytes()


def canvas(width=900, height=700):
    return np.full((height, width, 3), DARK, np.uint8)


def arrow(image, points, heading, thickness=9):
    """A line through `points` whose last point carries a filled head pointing `heading`."""
    for a, b in zip(points, points[1:]):
        cv2.line(image, a, b, LINE, thickness)
    dx, dy = STEP[heading]
    x, y = points[-1]
    size = thickness * 3
    tip = (x + dx * size, y + dy * size)
    left = (x - dy * size * 2 // 3, y + dx * size * 2 // 3)
    right = (x + dy * size * 2 // 3, y - dx * size * 2 // 3)
    cv2.fillPoly(image, [np.array([tip, left, right], np.int32)], LINE)


def figure():
    """Four arrows: A may leave to the right; B (pointing up) runs into C's line; C and D may leave."""
    image = canvas()
    arrow(image, [(200, 150), (600, 150)], "right")  # A, the top line of the figure
    arrow(image, [(300, 550), (300, 400)], "up")  # B, under C's line
    arrow(image, [(500, 300), (200, 300)], "left")  # C, its line crosses above B
    arrow(image, [(600, 400), (600, 550)], "down")  # D
    return image


def found(image, settings=SETTINGS):
    marks = [(n, f) for n, f in enumerate(vision_marks.find(png(image), [], settings), start=1)]
    vision_marks.name_paths(marks)
    return marks


def by_heading(marks):
    return {f.arrow.heading: (n, f) for n, f in marks if f.arrow}


def test_arrows_get_their_head_direction_and_path():
    marks = found(figure())
    arrows = by_heading(marks)
    assert set(arrows) == {"right", "up", "left", "down"}
    assert all(f.role == "arrow" for _, f in marks)
    assert arrows["right"][1].name == "arrow right, path free"
    assert arrows["left"][1].name == "arrow left, path free"
    assert arrows["down"][1].name == "arrow down, path free"
    # B points at C's line: blocked, and the name says by which number; C can leave, so B's path opens next.
    assert arrows["up"][1].name == f"arrow up, path blocked by {arrows['left'][0]}, opens in wave 2"
    # The tap point is the head, the widest part of the arrow.
    n, up = arrows["up"]
    assert abs(up.tap_x - 300) <= 6 and 380 <= up.tap_y <= 405
    # Arrows that can move now come first in the list.
    assert [f.arrow.path for _, f in marks] == ["free", "free", "free", "blocked"]
    assert [f.arrow.wave for _, f in marks] == [1, 1, 1, 2]


def test_a_path_that_was_opened_is_free_in_the_next_picture():
    """Nothing is remembered: once the line in front is gone from the picture, the path is free."""
    image = canvas()
    arrow(image, [(200, 150), (600, 150)], "right")
    arrow(image, [(300, 550), (300, 400)], "up")
    arrow(image, [(600, 400), (600, 550)], "down")
    arrow(image, [(700, 250), (700, 500)], "down")
    names = {f.arrow.heading: f.name for _, f in found(image) if f.arrow.heading == "up"}
    # The top line (A) is still above B at x 300, so B stays blocked by it; without A it is free.
    assert names["up"].startswith("arrow up, path blocked by")
    image = canvas()
    arrow(image, [(300, 550), (300, 400)], "up")
    arrow(image, [(600, 400), (600, 550)], "down")
    arrow(image, [(700, 250), (700, 500)], "down")
    names = {f.arrow.heading: f.name for _, f in found(image) if f.arrow.heading == "up"}
    assert names["up"] == "arrow up, path free"


def test_things_outside_the_figure_do_not_stand_in_a_path():
    image = figure()
    cv2.circle(image, (820, 150), 30, (60, 60, 240), -1)  # a round sign to the right of A, far from the lines
    arrows = by_heading(found(image))
    assert arrows["right"][1].name == "arrow right, path free"




def load_tests(loader, tests, pattern):
    return unittest.TestSuite(unittest.FunctionTestCase(value) for name, value in globals().items() if name.startswith("test_") and callable(value))
