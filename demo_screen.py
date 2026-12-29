"""An app screen for the offline demo: buttons that the device does not list are found in the picture itself.

The screen is drawn here. Its title bar and status line stand for what a device reports by itself; the rest is
drawn on a canvas, as in a game or a drawing program, so only the pixels show that there is something to press.
"""
from claudia_server import vision_marks
import demo_decision

WIDTH, HEIGHT = 900, 560
DEVICE = {"x": 0, "y": 0, "w": 1350, "h": 840}  # the real screen is larger than its picture
WINDOW, BAR, TEXT = (45, 31, 30), (92, 66, 58), (255, 255, 255)
REPORTED = {"title bar": (0, 0, WIDTH, 48), "status line": (0, HEIGHT - 36, WIDTH, 36)}
BUTTONS = (("Play", (150, 104, 170, 60), (96, 150, 60)), ("Stop", (344, 104, 170, 60), (90, 90, 205)),
           ("Save", (690, 420, 170, 60), (205, 130, 70)))


def screen():
    """The picture of the app."""
    import cv2
    import numpy as np
    image = np.full((HEIGHT, WIDTH, 3), WINDOW, np.uint8)

    def text(value, x, y, size, color):
        cv2.putText(image, value, (x, y), cv2.FONT_HERSHEY_SIMPLEX, size, color, 1, cv2.LINE_AA)

    for x, y, w, h in REPORTED.values():
        cv2.rectangle(image, (x, y), (x + w - 1, y + h - 1), BAR, -1)
    text("Sketch app", 20, 31, 0.65, TEXT)
    text("Ready", 20, HEIGHT - 13, 0.5, TEXT)
    for name, (x, y, w, h), color in BUTTONS:
        cv2.rectangle(image, (x, y), (x + w, y + h), color, -1)
        text(name, x + 62, y + 37, 0.65, TEXT)
    # A column of tools, and a drawing on the canvas.
    cv2.circle(image, (60, 134), 26, (200, 150, 130), -1)
    cv2.rectangle(image, (36, 190), (84, 238), (200, 150, 130), -1)
    cv2.fillPoly(image, [np.array([(60, 264), (88, 312), (32, 312)], np.int32)], (200, 150, 130))
    cv2.ellipse(image, (400, 330), (130, 76), 0, 0, 360, (60, 150, 225), -1, cv2.LINE_AA)
    return image


def find():
    """The picture and its numbered targets: number, element, and its press point on the device's own screen."""
    raw = demo_decision.png(screen())
    covered = list(REPORTED.values())  # already known from the device, so not searched again
    found = list(enumerate(vision_marks.find(raw, covered, demo_decision.SETTINGS), 1))
    display = vision_marks.DisplayImage("simulated", DEVICE, WIDTH, HEIGHT, raw, "png")
    return raw, [(n, f, display.to_device(f.tap_x, f.tap_y)) for n, f in found]


def draw(raw, targets):
    """The picture with a frame, a large number and the press point on every target, and a key."""
    import cv2
    import numpy as np
    image = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    mark = vision_marks._bgr(demo_decision.MARK)
    for n, f, _ in targets:
        cv2.rectangle(image, (f.x - 4, f.y - 4), (f.x + f.w + 3, f.y + f.h + 3), mark, 2)
        cv2.rectangle(image, (f.x - 4, f.y - 28), (f.x + 22, f.y - 4), mark, -1)
        cv2.putText(image, str(n), (f.x + 3, f.y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, TEXT, 1, cv2.LINE_AA)
        cv2.circle(image, (f.tap_x, f.tap_y), 8, TEXT, -1, cv2.LINE_AA)
        cv2.circle(image, (f.tap_x, f.tap_y), 5, mark, -1, cv2.LINE_AA)
    strip = np.full((44, WIDTH, 3), demo_decision.PANEL, np.uint8)
    cv2.circle(strip, (32, 22), 6, mark, -1, cv2.LINE_AA)
    cv2.putText(strip, "target found in the picture, with the point to press", (50, 28),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, demo_decision.WHITE, 1, cv2.LINE_AA)
    return np.vstack([image, strip])


def separate(raw):
    """The first steps of `vision_marks` on their own, for the picture that explains them: which pixels differ from
    the background, and which of them touch each other. Returns the mask, the labelled areas and their number."""
    import cv2
    import numpy as np
    grey = cv2.cvtColor(cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR), cv2.COLOR_BGR2GRAY)
    searched = np.ones(grey.shape, bool)
    for x, y, w, h in REPORTED.values():
        searched[y:y + h, x:x + w] = False
    background = int(np.median(grey[searched]))
    differs = np.abs(grey.astype(np.int16) - background) > vision_marks.DEFAULTS["contrast"]
    mask = (differs & searched).astype(np.uint8)
    count, labels = cv2.connectedComponents(mask, connectivity=8)
    return mask, labels, count - 1


def draw_steps(raw, targets):
    """Four pictures in one: how the targets are found, from the screenshot to the numbers."""
    import cv2
    import numpy as np
    picture = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    mask, labels, count = separate(raw)
    colors = np.array([WINDOW, (94, 197, 34), (90, 90, 235), (246, 170, 59), (60, 190, 250), (200, 110, 220),
                       (80, 160, 255), (220, 210, 90)], np.uint8)
    areas = colors[np.where(labels > 0, (labels - 1) % (len(colors) - 1) + 1, 0)]
    panels = (("1  The screenshot", picture),
              ("2  Pixels that differ from the background", cv2.cvtColor(mask * 255, cv2.COLOR_GRAY2BGR)),
              (f"3  Pixels that touch form one shape: {count}", areas),
              ("4  Number and press point for each", draw(raw, targets)[:HEIGHT]))
    cells = []
    for title, image in panels:
        head = np.full((64, WIDTH, 3), demo_decision.PANEL, np.uint8)
        cv2.putText(head, title, (18, 43), cv2.FONT_HERSHEY_SIMPLEX, 1.1, TEXT, 2, cv2.LINE_AA)
        cells.append(cv2.copyMakeBorder(np.vstack([head, image]), 8, 8, 8, 8, cv2.BORDER_CONSTANT, value=(15, 10, 10)))
    sheet = np.vstack([np.hstack(cells[:2]), np.hstack(cells[2:])])
    return cv2.resize(sheet, None, fx=0.6, fy=0.6, interpolation=cv2.INTER_AREA)
