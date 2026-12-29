"""Offline visual perception demo. Generates a synthetic scene; never connects to real devices."""
import argparse
import json
from pathlib import Path

import demo_decision
from claudia_server import vision_marks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("demo-output"))
    args = parser.parse_args()
    if not vision_marks.available():
        parser.error("Install the packages listed in requirements.txt to run image perception.")
    import cv2
    import numpy as np
    raw = demo_decision.png(demo_decision.scene(demo_decision.ARROWS))
    marks = demo_decision.look(raw)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out/"scene.png").write_bytes(raw)
    drawn = vision_marks.draw(raw, "png", marks, demo_decision.MARK, demo_decision.SETTINGS)
    picture = cv2.imdecode(np.frombuffer(drawn, np.uint8), cv2.IMREAD_COLOR)
    (args.out/"overlay.png").write_bytes(demo_decision.png(demo_decision.add_key(picture)))
    results = [{"id": n, "name": m.name, "bounds": [m.x,m.y,m.w,m.h],
                "tap": [m.tap_x,m.tap_y], "path": m.arrow.path if m.arrow else None,
                "wave": m.arrow.wave if m.arrow else None} for n,m in marks]
    (args.out/"observations.json").write_text(json.dumps(results, indent=2)+"\n", encoding="utf-8")

    print(f"Found {len(marks)} arrows in the picture:")
    for n, heading, state in demo_decision.describe(marks):
        print(f"  {n}  {heading:<6} {state}")
    print("\nSimulated moves, with a new look at the picture before each one:")
    for step, turn in enumerate(demo_decision.play(), 1):
        print(f"  {step}. move arrow {turn['number']}  ({turn['reason']})")
    animated = demo_decision.save_gif(args.out/"decision.gif")
    print(f"\nSaved in {args.out}:")
    print("  overlay.png        the arrows, their numbers and paths")
    if animated:
        print("  decision.gif       the simulated moves, one by one")
    print("  observations.json  the full measurements")
    if not animated:
        print("decision.gif was not written: this OpenCV version cannot save GIF files.")


if __name__ == "__main__":
    main()
