"""Simulated look, choose, move loop for the offline demo, and the animation that shows it.

Every round draws the current scene, measures it again with the published perception code and picks one arrow.
The pick is a short written rule, not an AI model, and an arrow only moves inside the drawn scene.
"""
from claudia_server import vision_marks, vision_paths

WIDTH, HEIGHT = 900, 700
BACKGROUND = (45, 31, 30)  # colours are BGR, as OpenCV stores them
LINE = (235, 175, 170)
MARK = "#EA580C"
WHITE, GREY, DIM = (245, 240, 238), (190, 175, 172), (170, 109, 109)
PANEL, ACTIVE = (66, 48, 46), (12, 88, 234)
SETTINGS = {**vision_marks.DEFAULTS, "ocr": False}
# Start of the line, middle of the head's base, direction.
ARROWS = [((200, 150), (600, 150), (1, 0)), ((300, 550), (300, 400), (0, -1)),
          ((500, 300), (200, 300), (-1, 0)), ((600, 400), (600, 550), (0, 1))]


def scene(arrows, thickness=9):
    """The picture of these arrows."""
    import cv2
    import numpy as np
    image = np.full((HEIGHT, WIDTH, 3), BACKGROUND, np.uint8)
    size = thickness * 3
    for start, head, (dx, dy) in arrows:
        cv2.line(image, start, head, LINE, thickness)
        x, y = head
        points = [(x + dx*size, y + dy*size),
                  (x - dy*size*2//3, y + dx*size*2//3),
                  (x + dy*size*2//3, y - dx*size*2//3)]
        cv2.fillPoly(image, [np.array(points, np.int32)], LINE)
    return image


def png(image):
    import cv2
    ok, encoded = cv2.imencode(".png", image)
    if not ok:
        raise RuntimeError("Could not encode the synthetic scene")
    return encoded.tobytes()


def look(raw, known=None):
    """The arrows measured in this picture, as (number, element). An arrow that was numbered in an earlier
    look (`known`: number -> tap point) keeps its number, so a viewer can follow it."""
    found = [f for f in vision_marks.find(raw, [], SETTINGS) if f.arrow]
    if known is None:
        marks = list(enumerate(found, 1))
    else:
        marks = sorted(((min(known, key=lambda n: abs(known[n][0] - f.tap_x) + abs(known[n][1] - f.tap_y)), f)
                        for f in found), key=lambda mark: mark[0])
    vision_marks.name_paths(marks)
    return marks


def blockers(marks):
    """Blocked arrow -> the arrow that stands first in its path."""
    numbers = {f.label: n for n, f in marks}
    return {n: numbers.get(f.arrow.blocked_by) for n, f in marks if f.arrow.path == vision_paths.BLOCKED}


def choose(marks):
    """The arrow to move now and why, or None when no path is free. Only a free arrow may move; one that
    stands in another arrow's path goes first, then the lowest number."""
    free = [n for n, f in marks if f.arrow.path == vision_paths.FREE and f.arrow.wave == 1]
    if not free:
        return None
    in_front = blockers(marks)
    held = {n: [other for other, by in in_front.items() if by == n] for n in free}
    number = min(free, key=lambda n: (-len(held[n]), n))
    if held[number]:
        return number, f"free, and in the way of {', '.join(map(str, held[number]))}"
    return number, "free, lowest number"


def play(arrows=ARROWS):
    """Yields one round at a time, each from a new look at the picture: the arrows on it, the measured marks, the choice."""
    arrows, known = list(arrows), None
    while arrows:
        raw = png(scene(arrows))
        marks = look(raw, known)
        picked = choose(marks)
        if picked is None:
            raise RuntimeError("No arrow has a free path")
        number, reason = picked
        known = {n: (f.tap_x, f.tap_y) for n, f in marks}
        x, y = known[number]
        # The tap point lies on the head: the arrow whose head is nearest is the one that was pressed.
        moving = min(arrows, key=lambda a: abs(a[1][0] - x) + abs(a[1][1] - y))
        yield {"arrows": list(arrows), "raw": raw, "marks": marks, "number": number, "reason": reason,
               "tap": (x, y), "moving": moving}
        arrows.remove(moving)


def describe(marks):
    """One short line for each arrow: number, direction, state."""
    in_front = blockers(marks)
    return [(n, f.arrow.heading, f"blocked by {in_front[n]}" if n in in_front else "free") for n, f in marks]


def add_key(image):
    """The annotated picture with a line under it that says what its colours mean."""
    import cv2
    import numpy as np
    strip = np.full((52, image.shape[1], 3), PANEL, np.uint8)
    free, later = (vision_marks._bgr(vision_marks.path_color(SETTINGS, wave)) for wave in (1, 2))
    for x, color, meaning in ((24, free, "path free now"), (240, later, "blocked now, opens later"),
                              (570, vision_marks._bgr(MARK), "arrow number and tap point")):
        cv2.rectangle(strip, (x, 17), (x + 18, 35), color, -1)
        cv2.putText(strip, meaning, (x + 28, 32), cv2.FONT_HERSHEY_SIMPLEX, 0.55, WHITE, 1, cv2.LINE_AA)
    return np.vstack([image, strip])


# --- the animation -------------------------------------------------------------------------------------------

STAGES = ("LOOK", "CHECK PATHS", "CHOOSE", "MOVE")


def _frame(picture, stage, lines=(), decision=(), order=()):
    """One 960 x 500 frame, drawn at twice the size and reduced so that lines and text are smooth."""
    import cv2
    import numpy as np
    canvas = np.full((1000, 1920, 3), (30, 20, 19), np.uint8)
    # The part of the scene that holds the arrows, so that their numbers stay readable.
    canvas[32:968, 32:1236] = cv2.resize(picture[100:660, 40:760], (1204, 936), interpolation=cv2.INTER_LINEAR)
    cv2.rectangle(canvas, (1268, 32), (1888, 968), PANEL, -1)

    def text(value, x, y, color=WHITE, size=1.0, weight=2):
        cv2.putText(canvas, value, (x, y), cv2.FONT_HERSHEY_SIMPLEX, size, color, weight, cv2.LINE_AA)

    for i, name in enumerate(STAGES):
        y = 60 + i * 64
        if i == stage:
            cv2.rectangle(canvas, (1292, y), (1864, y + 54), ACTIVE, -1)
        text(f"{i + 1}  {name}", 1312, y + 39, WHITE if i == stage else DIM)
    free, later = (vision_marks._bgr(vision_marks.path_color(SETTINGS, wave)) for wave in (1, 2))
    for i, (n, heading, state) in enumerate(lines):
        y = 390 + i * 54
        cv2.rectangle(canvas, (1300, y - 26), (1328, y + 2), free if state == "free" else later, -1)
        text(f"{n}  {heading}: {state}", 1350, y, WHITE, 0.95)
    for i, value in enumerate(decision):
        text(value, 1300, 672 + i * 52, WHITE if i == 0 else GREY, 1.15 if i == 0 else 0.95)
    if order:
        text("Order: " + " > ".join(map(str, order)), 1300, 850, WHITE)
    text("Simulation. A written rule", 1300, 906, GREY, 0.8)
    text("chooses, not an AI model.", 1300, 940, GREY, 0.8)
    return cv2.resize(canvas, (960, 500), interpolation=cv2.INTER_AREA)


def frames(arrows=ARROWS):
    """The whole loop as (frame, milliseconds) pairs."""
    import cv2
    import numpy as np
    shown, order = [], []
    for turn in play(arrows):
        first = not order
        clean = scene(turn["arrows"])
        data = vision_marks.draw(turn["raw"], "png", turn["marks"], MARK, SETTINGS)
        marked = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        lines = describe(turn["marks"])
        why = turn["reason"].split(", ", 1)
        decision = [f"Move {turn['number']}", f"Why: {why[0]},", why[1]]
        shown.append((_frame(clean, 0, order=order), 1400 if first else 900))
        shown.append((_frame(marked, 1, lines, order=order), 3000 if first else 2200))
        chosen = marked.copy()
        cv2.circle(chosen, turn["tap"], 44, (255, 255, 255), 4, cv2.LINE_AA)
        shown.append((_frame(chosen, 2, lines, decision, order), 3200 if first else 2400))
        order.append(turn["number"])
        others = [a for a in turn["arrows"] if a is not turn["moving"]]
        start, head, (dx, dy) = turn["moving"]
        for step in range(1, 13):
            by = int(1000 * (step / 12) ** 2)
            moved = ((start[0] + dx*by, start[1] + dy*by), (head[0] + dx*by, head[1] + dy*by), (dx, dy))
            shown.append((_frame(scene([*others, moved]), 3, decision=decision, order=order), 60))
    shown.append((_frame(scene([]), -1, decision=["All arrows are out"], order=order), 3000))
    return shown


def save_gif(path, arrows=ARROWS):
    """Writes the animation. False when this OpenCV build cannot write GIF files."""
    import cv2
    if not hasattr(cv2, "imwriteanimation"):
        return False
    shown = frames(arrows)
    animation = cv2.Animation()
    animation.frames = [frame for frame, _ in shown]
    animation.durations = [ms for _, ms in shown]
    animation.loop_count = 0
    # The lowest quality step uses plain colours without a dot pattern: right for this drawing, and far smaller.
    return bool(cv2.imwriteanimation(str(path), animation, [cv2.IMWRITE_GIF_QUALITY, 1]))
