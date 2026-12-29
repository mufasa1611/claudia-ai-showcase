"""Elements found in the screenshot itself, for screens whose own accessibility shows little or nothing.

Games, drawings, video, maps and apps drawn on a canvas give a device's accessibility tree one big node (or
none), so neither Claude nor the local model has a number to pick. Here the server looks at the picture: text
lines (OCR) and separate shapes (connected areas that differ from the background: lines, icons, pieces, buttons)
each become an element with source "vision", numbered after the device's own elements and marked on the image
in the same style. A shape that is a thin line with a head is an arrow (vision_paths): its name says where it
points and whether the straight path in front of it is free, and that path is drawn on the image. When the
picture has nothing to find, a labelled grid of cells (source "grid") is the fallback. Every found element carries a tap point inside it that lies as far as possible from its neighbours, so
a tap meant for it is not taken for the one beside it.

Only parts of the screen that the device's own elements leave empty are searched, so it adds to, and never
replaces, what the device reports. Nothing here knows any app, game or site: it reads pixels only.

The image libraries are optional. Without them (or when [vision] enabled = false) nothing is added.
"""

from __future__ import annotations

import math

import logging
import threading
from dataclasses import dataclass, field
from typing import Any

from . import vision_paths

log = logging.getLogger(__name__)

try:  # pragma: no cover - depends on the installed extras
    import cv2
    import numpy as np
except ImportError:  # pragma: no cover
    cv2 = None
    np = None

DEFAULTS: dict[str, Any] = {
    "enabled": True,
    # Search when the device lists fewer elements than this on a display (a full-screen container not counted).
    "min_elements": 5,
    # A device element covering more than this share of the display is a container, not a target.
    "container_share": 0.5,
    "max_found": 150,
    "ocr": True,
    # How far a pixel's grey level must be from the background to belong to a shape (0-255).
    "contrast": 40,
    # Smallest and largest shape, as shares of the image area.
    "min_area_share": 0.00004,
    "max_area_share": 0.4,
    # Grid fallback: cells along the longer side of the image (0 = no grid).
    "grid_cells": 12,
    # Mark style when the device does not give one.
    "mark_color": "#EA580C",
    # Keep the pictures the search found something in, as the device sent them (before any drawing), with what was
    # found, in this folder ("" = keep nothing): real pictures to measure a change to the search on. At most
    # samples_keep pictures are kept; the oldest go first.
    "samples_dir": "",
    "samples_keep": 300,
    # A line at most frame_depth pixels deep that runs along at least frame_share of a side of the picture is a frame
    # drawn around the screen (an overlay's edge, a border), not content: it is left out, so what touches it stays
    # apart and a path that reaches it reaches the edge (0 = keep it).
    "frame_depth": 4,
    "frame_share": 0.9,
    **vision_paths.DEFAULTS,
}


@dataclass
class Found:
    """One element found in the picture, in image pixels."""
    x: int
    y: int
    w: int
    h: int
    tap_x: int
    tap_y: int
    role: str
    name: str = ""
    source: str = "vision"
    label: int = 0  # the shape's own number inside one picture, for naming what stands in an arrow's path
    arrow: vision_paths.Arrow | None = None


@dataclass
class DisplayImage:
    """One display's screenshot and how its pixels map to device units."""
    display_id: str
    bounds: dict[str, int]  # device units: x, y, w, h
    width: int  # image pixels
    height: int
    data: bytes
    fmt: str

    def to_device(self, x: float, y: float) -> tuple[int, int]:
        sx = self.bounds["w"] / self.width
        sy = self.bounds["h"] / self.height
        return round(self.bounds["x"] + x * sx), round(self.bounds["y"] + y * sy)

    def to_image(self, rect: dict[str, int]) -> tuple[int, int, int, int]:
        sx = self.width / self.bounds["w"]
        sy = self.height / self.bounds["h"]
        return (round((rect["x"] - self.bounds["x"]) * sx), round((rect["y"] - self.bounds["y"]) * sy),
                max(1, round(rect["w"] * sx)), max(1, round(rect["h"] * sy)))


def available() -> bool:
    return cv2 is not None


_ocr_engine: Any = None
_ocr_lock = threading.Lock()


def _ocr() -> Any:
    """The OCR engine, loaded once on first use (about 0.3 s); None when it is not installed."""
    global _ocr_engine
    with _ocr_lock:
        if _ocr_engine is None:
            try:
                from rapidocr_onnxruntime import RapidOCR  # type: ignore
                _ocr_engine = RapidOCR()
            except Exception as exc:  # pragma: no cover - depends on the installed extras
                log.info("vision: no OCR (%s)", exc)
                _ocr_engine = False
        return _ocr_engine or None


def _decode(data: bytes) -> Any:
    image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("image cannot be decoded")
    return image


def _text_lines(image: Any) -> list[Found]:
    engine = _ocr()
    if engine is None:
        return []
    try:
        result, _ = engine(image)
    except Exception as exc:  # pragma: no cover
        log.info("vision: OCR failed (%s)", exc)
        return []
    found = []
    for box, text, _score in result or []:
        xs = [p[0] for p in box]
        ys = [p[1] for p in box]
        x, y = int(min(xs)), int(min(ys))
        w, h = int(max(xs)) - x, int(max(ys)) - y
        if w < 2 or h < 2 or not str(text).strip():
            continue
        found.append(Found(x, y, w, h, x + w // 2, y + h // 2, "text", str(text).strip()[:512]))
    return found


def _safe_point(labels: Any, index: int, box: tuple[int, int, int, int], pad: int) -> tuple[int, int]:
    """The pixel deepest inside shape `index`; where several are as deep, the one farthest from every other shape.
    Searched near the shape only."""
    x, y, w, h = box
    H, W = labels.shape
    x0, y0 = max(0, x - pad), max(0, y - pad)
    x1, y1 = min(W, x + w + pad), min(H, y + h + pad)
    roi = labels[y0:y1, x0:x1]
    own = roi == index
    # A border of zeros, so that the edge of the searched part also counts as outside the shape.
    distance = cv2.distanceTransform(np.pad(own.astype(np.uint8), 1), cv2.DIST_L2, 3)[1:-1, 1:-1]
    free = ((roi == 0) | own).astype(np.uint8)
    if not free.all():
        apart = cv2.distanceTransform(free, cv2.DIST_L2, 3)
        distance = distance + 0.5 * apart / float(apart.max())
    ys, xs = np.nonzero(own)
    if len(xs) == 0:
        return x + w // 2, y + h // 2
    best = int(np.argmax(distance[ys, xs]))
    return x0 + int(xs[best]), y0 + int(ys[best])


def _frame(mask: Any, depth: int, share: float) -> None:
    """Clears the rows and columns at the picture's edge that are drawn along nearly their whole length (a frame
    around the screen), from the outside in, at most `depth` deep on each side."""
    if depth <= 0:
        return
    H, W = mask.shape
    sides = (lambda d: (d, slice(None)), lambda d: (H - 1 - d, slice(None)),
             lambda d: (slice(None), d), lambda d: (slice(None), W - 1 - d))
    for at in sides:
        for d in range(min(depth, H // 4, W // 4)):
            if float(mask[at(d)].mean()) < share:
                break
            mask[at(d)] = 0


def _shapes(image: Any, blocked: Any, settings: dict[str, Any]) -> list[Found]:
    grey = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    background = int(np.median(grey[blocked == 0])) if np.any(blocked == 0) else int(np.median(grey))
    mask = (np.abs(grey.astype(np.int16) - background) > int(settings["contrast"])).astype(np.uint8)
    _frame(mask, int(settings.get("frame_depth", 0)), float(settings.get("frame_share", 0.9)))
    hidden = (mask > 0) & (blocked > 0)  # drawn, but left out of the search: read as text, or the device's own
    mask[blocked > 0] = 0
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    H, W = grey.shape
    area_min = max(12, int(settings["min_area_share"] * W * H))
    area_max = float(settings["max_area_share"]) * W * H
    pad = max(8, min(W, H) // 25)
    kept = []
    for i in range(1, count):
        x, y, w, h, area = (int(v) for v in stats[i])
        if area >= area_min and w * h <= area_max:
            kept.append(i)
    # What is left out still stands in a path: a piece of a drawing read as text is still in the way. It is one more
    # shape, never an element and never a member of a figure, so a path that runs into it is blocked by something
    # without a number, and never opens.
    # A shape that runs into what is left out is only the part of something that was seen: its head is not
    # trusted to tell a path (a button with its word read is a scrap that can look like an arrow).
    path_labels, path_stats, torn = labels, stats, set()
    if hidden.any():
        near = cv2.dilate(hidden.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        torn = {int(i) for i in np.unique(labels[near & (labels > 0)])}
        ys, xs = np.nonzero(hidden)
        path_labels = labels.copy()
        path_labels[hidden] = count
        path_stats = np.vstack([stats, [[int(xs.min()), int(ys.min()), int(xs.max() - xs.min()) + 1,
                                         int(ys.max() - ys.min()) + 1, int(len(xs))]]]).astype(stats.dtype)
    try:
        arrows = vision_paths.find(mask, path_labels, path_stats, set(kept), settings, grey, background, torn)
    except Exception as exc:  # the shapes stay plain shapes
        log.info("vision: paths not followed (%s)", exc)
        arrows = {}
    found = []
    for i in kept:
        x, y, w, h, _ = (int(v) for v in stats[i])
        for arrow in arrows.get(i, []):
            found.append(Found(x, y, w, h, arrow.head[0], arrow.head[1], "arrow", label=i, arrow=arrow))
        if i not in arrows:
            tx, ty = _safe_point(labels, i, (x, y, w, h), pad)
            found.append(Found(x, y, w, h, tx, ty, "shape", label=i))
    return found


def _grid(width: int, height: int, cells: int) -> list[Found]:
    if cells <= 0:
        return []
    size = max(width, height) / cells
    cols, rows = max(1, round(width / size)), max(1, round(height / size))
    cw, ch = width / cols, height / rows
    found = []
    for r in range(rows):
        for c in range(cols):
            x, y = int(c * cw), int(r * ch)
            w, h = int((c + 1) * cw) - x, int((r + 1) * ch) - y
            name = f"{_column(c)}{r + 1}"
            found.append(Found(x, y, w, h, x + w // 2, y + h // 2, "cell", name, "grid"))
    return found


def _column(i: int) -> str:
    name = ""
    i += 1
    while i:
        i, rest = divmod(i - 1, 26)
        name = chr(65 + rest) + name
    return name


def _reading_order(found: list[Found], line: int) -> list[Found]:
    """Top to bottom, left to right (an arrow by its head); arrows that can move now come first, then those of
    the next wave, and so on, so a cut list keeps them."""
    def key(f: Found) -> tuple[int, int, int]:
        x, y = (f.arrow.head if f.arrow else (f.x, f.y))
        wave = f.arrow.wave if f.arrow else 0
        return (wave if wave else 1 << 30, y // max(1, line), x)

    return sorted(found, key=key)


def name_paths(numbered: list[tuple[int, Found]]) -> None:
    """Gives every arrow its name: where it points, what its path meets (by the numbers of this list), and for
    a path that can only be taken once others have left, in which wave."""
    numbers = {}
    for n, f in numbered:
        numbers.setdefault(f.label, n)
    for n, f in numbered:
        arrow = f.arrow
        if arrow is None:
            continue
        name = f"arrow {arrow.heading}"
        if arrow.path == vision_paths.FREE and arrow.wave > 1:
            # Free, but not together with the one whose way out crosses it: that one goes first.
            by = numbers.get(arrow.crossed_by)
            name += ", path crossed" + (f" by {by}" if by else "") + f" on its way out, opens in wave {arrow.wave}"
        elif arrow.path == vision_paths.FREE:
            name += ", path free"
        elif arrow.path == vision_paths.UNSEEN:
            name += ", path leaves the picture"
        elif arrow.path == vision_paths.BLOCKED:
            by = numbers.get(arrow.blocked_by)
            name += ", path blocked" + (" by itself" if arrow.blocked_by == arrow.index else f" by {by}" if by else "")
            if arrow.wave > 1:
                name += f", opens in wave {arrow.wave}"
        f.name = name


def find(data: bytes, covered: list[tuple[int, int, int, int]], settings: dict[str, Any],
         known_texts: list[tuple[int, int, int, int]] | None = None) -> list[Found]:
    """Elements in the parts of the picture that `covered` (image-pixel boxes of the device's own targets)
    leaves empty: text lines first, then shapes, else the grid. With `known_texts` (image-pixel boxes of text read
    in a picture taken just before) nothing is read: those places are left out as text, and no text is listed."""
    if not available():
        return []
    image = _decode(data)
    H, W = image.shape[:2]
    blocked = np.zeros((H, W), np.uint8)
    for x, y, w, h in [*covered, *(known_texts or [])]:
        blocked[max(0, y):max(0, y + h), max(0, x):max(0, x + w)] = 1
    texts = [t for t in (_text_lines(image) if settings.get("ocr") and known_texts is None else [])
             if not blocked[min(H - 1, t.tap_y), min(W - 1, t.tap_x)]]
    for t in texts:
        blocked[t.y:t.y + t.h, t.x:t.x + t.w] = 1
    shapes = _shapes(image, blocked, settings)
    found = _reading_order(texts + shapes, max(8, H // 60))
    if not found:
        found = _grid(W, H, int(settings.get("grid_cells") or 0))
    return found[: int(settings["max_found"])]


def _bgr(color: str) -> tuple[int, int, int]:
    c = color.lstrip("#")
    if len(c) != 6:
        c = "EA580C"
    return int(c[4:6], 16), int(c[2:4], 16), int(c[0:2], 16)


def path_notes(paths: list[dict[str, Any]]) -> list[str]:
    """How to use the waves, in plain words, for whoever plans the next batch (a person, Claude or the local model).
    Nothing when no path opens in a later wave."""
    if not any(int(p.get("wave") or 0) > 1 for p in paths):
        return []
    return ['Paths: what is named "path free" can go now, all at once. "opens in wave 2" can go once everything named '
            '"path free" has moved out of the way, "opens in wave 3" once wave 2 has; nothing else can go. One batch '
            'can take the waves in that order (all of "path free", then all of wave 2, then wave 3): before each '
            'later wave the screen is left to come to rest and the paths are measured again, and the batch stops '
            'there when that wave has not opened.']


def cut_notes(cut: dict[str, list[str]]) -> list[str]:
    """What to do about a figure larger than the screen, in plain words. Nothing when every figure fits."""
    if not cut:
        return []
    sides = sorted({side for found in cut.values() for side in found})
    return [f"Picture: the drawing runs past the edge of the screen ({', '.join(sides)}), so part of it is not "
            'seen and no path that runs out of the seen part is called free ("path leaves the picture"). Zoom out '
            'first (a pinch with scale 0.5) and look again, until it fits.']


def _paths_of(step: Any, waves: dict[int, int], taps: dict[int, tuple[str, int, int]]) -> list[int]:
    """The measured paths a step acts on, by element number."""
    if not isinstance(step, dict):
        return []
    return [t["element"] for t in (step.get(k) for k in ("target", "from", "to"))
            if isinstance(t, dict) and isinstance(t.get("element"), int)
            and t["element"] in waves and t["element"] in taps]


def closed_start(steps: list[Any], waves: dict[int, int], taps: dict[int, tuple[str, int, int]]) -> str:
    """Why a batch must not start where it does: the first measured path it acts on is not free on the screen it
    was planned from. In plain words for whoever planned it, with what is free there now; empty when it starts on
    a free path or acts on none. Later steps are not looked at: those are measured again before they run."""
    for index, step in enumerate(steps):
        numbers = _paths_of(step, waves, taps)
        if not numbers:
            continue
        closed = [n for n in numbers if waves[n] != 1]
        if not closed:
            return ""
        wave = waves[closed[0]]
        free = sorted(n for n, w in waves.items() if w == 1 and n in taps)
        return (f"step {index + 1} starts on element {closed[0]}, whose path is not free on this screen: "
                + (f"it opens in wave {wave}, that is only after what is named \"path free\" in this same list has "
                   "left, in this same batch" if wave else "it is blocked")
                + ". What an earlier turn did does not count: only the names in the current list do. "
                + (f"Free now: {', '.join(f'element {n}' for n in free)}. Start the batch with all of those, then "
                   "wave 2, then wave 3" if free else
                   "No path is free on this screen now: look again after a wait, and act on no path until one is "
                   "named \"path free\""))
    return ""


def wave_parts(steps: list[Any], waves: dict[int, int], taps: dict[int, tuple[str, int, int]]
               ) -> tuple[list[int], dict[int, list[tuple[str, int, int]]], bool]:
    """Where a batch has to have its paths measured again before it goes on.

    The first measured path a batch acts on is the caller's choice. After that, a step on a path that was not
    free when the batch was planned runs only once a new measurement shows it free, so the batch is cut before
    it. Paths of one wave open together and share one cut; a path with no wave gets a cut of its own.

    Returns the indexes of the steps that begin after a cut, for each step that has to wait the tap points to be
    measured free, and whether any step acts on a measured path at all."""
    cuts: list[int] = []
    waiting: dict[int, list[tuple[str, int, int]]] = {}
    level, acted = 1, False
    for index, step in enumerate(steps):
        numbers = _paths_of(step, waves, taps)
        if not numbers:
            continue
        closed = [n for n in numbers if waves[n] != 1]
        if closed and acted:
            waiting[index] = [taps[n] for n in closed]
            wave = 0 if any(not waves[n] for n in closed) else max(waves[n] for n in closed)
            if not wave or wave > level:
                cuts.append(index)
                level = max(level, wave)
        acted = True
    return cuts, waiting, acted


def confirmed_batch(steps: list[Any], cuts: list[int], waves: dict[int, int], taps: dict[int, tuple[str, int, int]],
                    rest: dict[str, Any]) -> tuple[list[Any], list[int | None]] | None:
    """The batch as one request for a device that confirms its own clicks: every click on a measured path is
    clicked again on the device while the arrow has not moved, and where the batch would be cut to measure the
    next wave, the device lets the screen come to rest instead. So no picture is taken between two waves.

    Returns the steps and, for each, the caller's step number (None for an added rest); None when a path has to be
    measured again before it is acted on: one with no wave, or one of a later wave while a path of an earlier wave
    is left out of the batch (its wave was worked out with every earlier path gone, so it may not be open)."""
    plan: list[Any] = []
    mapping: list[int | None] = []
    acted: set[int] = set()
    for index, step in enumerate(steps):
        numbers = _paths_of(step, waves, taps)
        if any(not waves[n] for n in numbers):
            return None
        for n in numbers:
            if any(0 < wave < waves[n] and other not in acted for other, wave in waves.items()):
                return None
        acted.update(numbers)
        if index in cuts:
            plan.append(dict(rest))
            mapping.append(None)
        if numbers and isinstance(step, dict) and step.get("do") == "click":
            step = {**step, "confirm": {"moves": True}}
        plan.append(step)
        mapping.append(index)
    return plan, mapping


def caller_numbers(mapping: list[int | None], done: int, failed_step: Any, methods: list[Any]
                   ) -> tuple[int, int | None, list[Any]]:
    """Completed steps, failed step and methods of a confirmed batch, in the caller's own step numbers."""
    ran = mapping[:done]
    caller_done = sum(1 for m in ran if m is not None)
    caller_methods = [method for m, method in zip(ran, methods) if m is not None]
    caller_failed = None
    if isinstance(failed_step, int) and 0 <= failed_step < len(mapping):
        caller_failed = next((m for m in mapping[failed_step:] if m is not None), None)
    return caller_done, caller_failed, caller_methods


def opened(points: list[tuple[str, int, int]], free: list[tuple[str, int, int]], slack: int) -> bool:
    """True when each of these tap points is, in a later measurement, the tap point of a path that is free."""
    return all(any(d == fd and abs(x - fx) <= slack and abs(y - fy) <= slack for fd, fx, fy in free)
               for d, x, y in points)


def path_color(settings: dict[str, Any], wave: int) -> str:
    """The colour of a path: free now (wave 1), opening in a later wave, or blocked (no wave)."""
    if wave <= 0:
        return str(settings["path_blocked_color"])
    later = [str(c) for c in settings.get("path_wave_colors") or []]
    if wave == 1 or not later:
        return str(settings["path_free_color"])
    return later[min(wave - 2, len(later) - 1)]


def _path_line(arrow: vision_paths.Arrow, width: int, height: int, mark: float = 0.0
               ) -> tuple[tuple[int, int], tuple[int, int], int]:
    """The line that shows an arrow's path, in image pixels: from its tip to where it is drawn to, and how wide.
    A path that is free now is shown all the way and a little past the figure's edge, so a way out at the edge
    shows. One that opens in a later wave, or is blocked, is a mark in front of the head: at most `mark` line
    widths long (0: as far as it goes, a blocked one up to what blocks it), so it does not lie over a free path."""
    end = arrow.way_out if arrow.wave > 1 else arrow.end
    if arrow.wave:
        out = 8 * arrow.stroke
        end = (int(min(max(0, end[0] + arrow.direction[0] * out), width - 1)),
               int(min(max(0, end[1] + arrow.direction[1] * out), height - 1)))
    reach = mark * 2 * arrow.stroke
    if arrow.wave != 1 and 0 < reach < math.hypot(end[0] - arrow.tip[0], end[1] - arrow.tip[1]):
        end = (int(round(arrow.tip[0] + arrow.direction[0] * reach)), int(round(arrow.tip[1] + arrow.direction[1] * reach)))
    return arrow.tip, end, max(2, int(round(2 * arrow.stroke)))


def draw(data: bytes, fmt: str, marks: list[tuple[int, Found]], color: str,
         settings: dict[str, Any] | None = None) -> bytes:
    """The image with each found element's number in a box at its top left and a dot on its tap point,
    in the overlay colour, re-encoded in its own format. An arrow's path is drawn see-through from its tip:
    free in one colour up to the figure's edge; one that opens in a later wave (in that wave's colour) and a
    blocked one as a short mark in front of the head. In a figure of arrows only those with a wave get a number on the image,
    beside the head, so the figure stays readable; the others keep their number in the element list."""
    settings = {**DEFAULTS, **(settings or {})}
    image = _decode(data)
    bgr = _bgr(color)
    H, W = image.shape[:2]
    scale = max(0.35, min(W, H) / 1600)
    paths = [f.arrow for _, f in marks if f.arrow and f.arrow.path in (vision_paths.FREE, vision_paths.BLOCKED)]
    if paths:
        layer = image.copy()
        # Where paths lie on each other the one that can go sooner shows: blocked first, wave 1 last.
        for arrow in sorted(paths, key=lambda a: -a.wave if a.wave else -(1 << 30)):
            tip, end, width = _path_line(arrow, W, H, float(settings["path_mark_lengths"]))
            cv2.line(layer, tip, end, _bgr(path_color(settings, arrow.wave)), width, cv2.LINE_AA)
        opacity = min(1.0, max(0.0, float(settings["path_opacity"])))
        image = cv2.addWeighted(layer, opacity, image, 1.0 - opacity, 0)
    for n, f in marks:
        if f.arrow and f.arrow.path == vision_paths.BLOCKED and not f.arrow.wave:
            continue
        if f.source == "grid":
            cv2.rectangle(image, (f.x, f.y), (f.x + f.w - 1, f.y + f.h - 1), bgr, 1)
        label = str(n)
        (tw, th), base = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, scale, 1)
        left, top = f.x, f.y
        if f.arrow:  # beside the head, on the side the arrow does not move to
            dx, dy = f.arrow.direction
            reach = 2.5 * f.arrow.stroke + 4
            left = int(f.tap_x - dy * reach - (tw + 4) / 2 - dx * reach)
            top = int(f.tap_y + dx * reach - (th + base + 4) / 2 - dy * reach)
        x = min(max(0, left), max(0, W - tw - 4))
        y = min(max(0, top), max(0, H - th - base - 4))
        cv2.rectangle(image, (x, y), (x + tw + 4, y + th + base + 4), bgr, -1)
        cv2.putText(image, label, (x + 2, y + th + 2), cv2.FONT_HERSHEY_SIMPLEX, scale, (255, 255, 255), 1,
                    cv2.LINE_AA)
        if f.source != "grid":
            cv2.circle(image, (f.tap_x, f.tap_y), max(2, int(3 * scale)), bgr, -1)
    ext = {"jpeg": ".jpg", "png": ".png", "webp": ".webp"}.get(fmt, ".jpg")
    ok, out = cv2.imencode(ext, image, [cv2.IMWRITE_JPEG_QUALITY, 80] if ext == ".jpg" else [])
    if not ok:
        raise ValueError("image cannot be encoded")
    return out.tobytes()


@dataclass
class Added:
    """What augment() added to one observation: the server-side numbers and where each one is tapped, and the
    paths in front of its arrows as lines (device units), for a device that can show them on its own screen."""
    taps: dict[int, tuple[str, int, int]] = field(default_factory=dict)  # n -> display_id, x, y (device units)
    # n -> the wave in which its measured path is free: 1 now, 2 once wave 1 has left, ...; 0: blocked, no wave
    waves: dict[int, int] = field(default_factory=dict)
    # display_id, from {x, y}, to {x, y}, width, state ("free", "later" or "blocked"), wave (0 when blocked)
    paths: list[dict[str, Any]] = field(default_factory=list)
    # display_id -> the text lines read in the picture (device units: x, y, w, h). A quick look taken soon after
    # (between two waves of one batch) is measured without reading again: these places are left out as text.
    texts: dict[str, list[dict[str, int]]] = field(default_factory=dict)
    # display_id -> the sides of the picture a figure of arrows runs past (it is larger than the screen)
    cut: dict[str, list[str]] = field(default_factory=dict)


def _area(rect: dict[str, Any]) -> int:
    return int(rect.get("w", 0)) * int(rect.get("h", 0))


def augment(body: dict[str, Any], images: list[tuple[str, bytes]], settings: dict[str, Any],
            color: str | None = None, known_texts: dict[str, list[dict[str, int]]] | None = None
            ) -> tuple[list[tuple[str, bytes]], Added]:
    """Adds picture-found elements to an observe result (in place) for each display whose own elements are
    too few, and returns the images with their marks drawn plus the tap points of the new numbers.

    `known_texts` (Added.texts of a picture taken just before) makes it a quick look, for measuring paths only:
    no text is read (those places are left out as text) and no marks are drawn."""
    added = Added()
    if not settings.get("enabled") or not available():
        return images, added
    elements: list[dict[str, Any]] = body.setdefault("elements", [])
    displays = [d for d in body.get("displays", []) if d.get("image")]
    if len(displays) != len(images):
        return images, added
    next_n = max((int(e.get("n", 0)) for e in elements), default=0) + 1
    out = list(images)
    room = int(settings["max_found"])
    for index, display in enumerate(displays):
        if room <= 0:
            break
        fmt, data = images[index]
        bounds = display["bounds"]
        info = display["image"]
        view = DisplayImage(str(display["id"]), bounds, int(info["width"]), int(info["height"]), data, fmt)
        own = [e for e in elements if e.get("display_id") == view.display_id
               and _area(e.get("bounds") or {}) < float(settings["container_share"]) * _area(bounds)]
        if len(own) >= int(settings["min_elements"]):
            continue
        known = None if known_texts is None else [view.to_image(r) for r in known_texts.get(view.display_id, [])]
        try:
            found = find(data, [view.to_image(e["bounds"]) for e in own], {**settings, "max_found": room}, known)
        except Exception as exc:  # a picture we cannot read leaves the observation as the device sent it
            log.info("vision: %s", exc)
            continue
        if not found:
            continue
        window = next((w.get("id") for w in body.get("windows", []) or []
                       if w.get("foreground") and w.get("display_id") == view.display_id), None)
        marks = [(next_n + offset, f) for offset, f in enumerate(found)]
        name_paths(marks)
        sides = next((f.arrow.cut for _, f in marks if f.arrow and f.arrow.cut), ())
        if sides:
            added.cut[view.display_id] = list(sides)
        if known_texts is not None:
            added.texts[view.display_id] = list(known_texts.get(view.display_id, []))
        else:
            added.texts[view.display_id] = []
            for f in found:
                if f.role == "text":
                    x, y = view.to_device(f.x, f.y)
                    x2, y2 = view.to_device(f.x + f.w, f.y + f.h)
                    added.texts[view.display_id].append({"x": x, "y": y, "w": max(1, x2 - x), "h": max(1, y2 - y)})
        for _, f in marks:
            x, y = view.to_device(f.x, f.y)
            x2, y2 = view.to_device(f.x + f.w, f.y + f.h)
            tx, ty = view.to_device(f.tap_x, f.tap_y)
            element = {"n": next_n, "role": f.role, "bounds": {"x": x, "y": y, "w": max(1, x2 - x), "h": max(1, y2 - y)},
                       "display_id": view.display_id, "window_id": window, "enabled": True, "source": f.source}
            if f.name:
                element["name"] = f.name
            elements.append(element)
            added.taps[next_n] = (view.display_id, tx, ty)
            if f.arrow and f.arrow.path in (vision_paths.FREE, vision_paths.BLOCKED):
                added.waves[next_n] = f.arrow.wave
            next_n += 1
        room -= len(found)
        for _, f in marks:
            if f.arrow and f.arrow.path in (vision_paths.FREE, vision_paths.BLOCKED):
                tip, end, width = _path_line(f.arrow, view.width, view.height, float(settings["path_mark_lengths"]))
                (ax, ay), (bx, by) = view.to_device(*tip), view.to_device(*end)
                added.paths.append({"display_id": view.display_id, "from": {"x": ax, "y": ay}, "to": {"x": bx, "y": by},
                                    "width": max(1, round(width * view.bounds["w"] / view.width)),
                                    "state": "later" if f.arrow.wave > 1 else f.arrow.path,
                                    "wave": f.arrow.wave})
        if settings.get("marks", True) and known_texts is None:
            try:
                out[index] = (fmt, draw(data, fmt, marks, color or str(settings["mark_color"]), settings))
            except Exception as exc:  # pragma: no cover
                log.info("vision: marks not drawn (%s)", exc)
    if added.taps:
        body["truncated"] = bool(body.get("truncated")) or room <= 0
    return out, added


def rewrite_targets(args: dict[str, Any], taps: dict[int, tuple[str, int, int]]) -> dict[str, Any]:
    """An act whose targets name picture-found numbers, with those targets as points (the device never gave
    those numbers, so it would not know them). Other targets are left as they are."""
    if not taps:
        return args

    def one(target: Any) -> Any:
        if isinstance(target, dict) and isinstance(target.get("element"), int) and target["element"] in taps:
            display_id, x, y = taps[target["element"]]
            return {"point": {"display_id": display_id, "x": x, "y": y}}
        return target

    steps = []
    for step in args.get("steps", []):
        if isinstance(step, dict):
            step = dict(step)
            for key in ("target", "from", "to"):
                if key in step:
                    step[key] = one(step[key])
        steps.append(step)
    return {**args, "steps": steps}


def keep_sample(folder: str, keep: int, observation_id: str, images: list[tuple[str, bytes]],
                body: dict[str, Any]) -> None:
    """Writes one observation's pictures (as the device sent them) and its picture-found elements and notes to
    `folder`, and removes the oldest samples beyond `keep`. Never raises: samples are only for measuring."""
    import json
    import os
    import re
    try:
        os.makedirs(folder, mode=0o700, exist_ok=True)
        name = re.sub(r"[^A-Za-z0-9_-]", "", observation_id)[:64] or "sample"
        for index, (fmt, data) in enumerate(images):
            with open(os.path.join(folder, f"{name}-{index}.{re.sub(r'[^a-z0-9]', '', fmt.lower())[:5] or 'img'}"),
                      "wb") as out:
                out.write(data)
        found = [e for e in body.get("elements") or [] if e.get("source") == "vision"]
        facts = {"observation_id": observation_id, "captured_at": body.get("captured_at"),
                 "displays": [{"id": d.get("id"), "bounds": d.get("bounds"), "image": {
                     k: v for k, v in (d.get("image") or {}).items() if k != "blob"}} for d in body.get("displays") or []],
                 "found": found, "notes": body.get("notes") or []}
        with open(os.path.join(folder, f"{name}.json"), "w", encoding="utf-8") as out:
            json.dump(facts, out, ensure_ascii=False)
        samples = sorted((e for e in os.scandir(folder) if e.is_file() and e.name.endswith(".json")),
                         key=lambda e: e.stat().st_mtime)
        for old in samples[:max(0, len(samples) - max(1, int(keep)))]:
            stem = old.name[:-5]
            for e in os.scandir(folder):
                if e.name == old.name or e.name.startswith(stem + "-"):
                    os.remove(e.path)
    except Exception as exc:  # pragma: no cover - a full disk or a bad folder never breaks an observation
        log.info("vision: sample not kept (%s)", exc)

