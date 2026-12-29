"""Selected offline perception regression tests from Claudia."""
import unittest
try:
    import cv2
    import numpy as np
except ImportError as exc:
    raise unittest.SkipTest("OpenCV/NumPy unavailable; install the vision requirements") from exc
from claudia_server import vision_marks

SETTINGS = {**vision_marks.DEFAULTS, "ocr": False}


def jpeg(image) -> bytes:
    ok, out = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 95])
    assert ok
    return out.tobytes()


def board(width=1600, height=900):
    """A light board with five dark pieces, one of them inside the address bar of the example observation."""
    image = np.full((height, width, 3), 235, np.uint8)
    for x, y in ((200, 300), (600, 300), (1000, 300), (400, 600), (1200, 600)):
        cv2.rectangle(image, (x, y), (x + 80, y + 50), (40, 40, 40), -1)
    # Inside the device's own element (address bar: device 300,50 1200x36 -> image 187,31 750x22).
    cv2.rectangle(image, (400, 36), (440, 48), (40, 40, 40), -1)
    return image


def test_shapes_are_found_with_tap_points_inside():
    found = vision_marks.find(jpeg(board()), [], SETTINGS)
    assert len(found) == 6
    for f in found:
        assert f.source == "vision" and f.role == "shape"
        assert f.x <= f.tap_x < f.x + f.w and f.y <= f.tap_y < f.y + f.h
    # Reading order: top row first, then left to right.
    assert [f.x for f in found] == [400, 200, 600, 1000, 400, 1200]


def test_covered_areas_are_not_searched():
    found = vision_marks.find(jpeg(board()), [(187, 31, 750, 22)], SETTINGS)
    assert len(found) == 5
    assert all(f.y > 100 for f in found)


def test_tap_point_keeps_away_from_a_close_neighbour():
    image = np.full((400, 800, 3), 235, np.uint8)
    cv2.rectangle(image, (100, 100), (500, 120), (30, 30, 30), -1)  # a long bar
    cv2.rectangle(image, (100, 130), (140, 170), (30, 30, 30), -1)  # a piece right under its left end
    found = vision_marks.find(jpeg(image), [], SETTINGS)
    bar = next(f for f in found if f.w > 300)
    assert bar.tap_x > 200  # not over the neighbour at its left end


def test_tap_point_lies_well_inside_the_shape():
    """Alone or beside another button: never on the edge, where a rounded coordinate could miss it."""
    for gap in (None, 12):
        image = np.full((560, 900, 3), 235, np.uint8)
        cv2.rectangle(image, (300, 200), (400, 260), (30, 30, 30), -1)
        if gap:
            cv2.rectangle(image, (400 + gap, 200), (500 + gap, 260), (30, 30, 30), -1)
        button = vision_marks.find(jpeg(image), [], SETTINGS)[0]
        assert 325 <= button.tap_x <= 375 and 225 <= button.tap_y <= 235, (gap, button.tap_x, button.tap_y)


def test_an_empty_picture_falls_back_to_a_named_grid():
    image = np.full((900, 1600, 3), 235, np.uint8)
    found = vision_marks.find(jpeg(image), [], SETTINGS)
    assert found and all(f.source == "grid" and f.role == "cell" for f in found)
    assert found[0].name == "A1"
    assert len(found) == 12 * 7  # 12 cells along the longer side, square-ish




def load_tests(loader, tests, pattern):
    return unittest.TestSuite(unittest.FunctionTestCase(value) for name, value in globals().items() if name.startswith("test_") and callable(value))
