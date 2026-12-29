"""Offline visual perception demo. Generates a synthetic scene; never connects to real devices."""
import argparse
import json
from pathlib import Path

from claudia_server import vision_marks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("demo-output"))
    args = parser.parse_args()
    if not vision_marks.available():
        parser.error("Install the packages listed in requirements.txt to run image perception.")
    import cv2
    import numpy as np
    image = np.full((700, 900, 3), (45, 31, 30), np.uint8)

    def arrow(start, head, direction, thickness=9):
        color = (235, 175, 170)
        cv2.line(image, start, head, color, thickness)
        dx, dy = direction
        x, y = head
        size = thickness * 3
        points = [(x + dx*size, y + dy*size),
                  (x-dy*size*2//3, y+dx*size*2//3),
                  (x+dy*size*2//3, y-dx*size*2//3)]
        cv2.fillPoly(image, [np.array(points, np.int32)], color)

    arrow((200,150),(600,150),(1,0))
    arrow((300,550),(300,400),(0,-1))
    arrow((500,300),(200,300),(-1,0))
    arrow((600,400),(600,550),(0,1))
    ok, encoded = cv2.imencode(".png", image)
    if not ok:
        raise RuntimeError("Could not encode the synthetic scene")
    raw = encoded.tobytes()
    settings = {**vision_marks.DEFAULTS, "ocr": False}
    marks = list(enumerate(vision_marks.find(raw, [], settings), 1))
    vision_marks.name_paths(marks)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out/"scene.png").write_bytes(raw)
    (args.out/"overlay.png").write_bytes(vision_marks.draw(raw, "png", marks, "#EA580C", settings))
    results = [{"id": n, "name": m.name, "bounds": [m.x,m.y,m.w,m.h],
                "tap": [m.tap_x,m.tap_y], "path": m.arrow.path if m.arrow else None,
                "wave": m.arrow.wave if m.arrow else None} for n,m in marks]
    (args.out/"observations.json").write_text(json.dumps(results, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
