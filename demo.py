"""Offline visual perception demo. Generates a synthetic scene; never connects to real devices."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import demo_decision
import demo_screen
from claudia_server import vision_marks


def has_viewer():
    """True when a person runs this in a terminal on a computer that can show a picture."""
    if any(os.environ.get(name) for name in ("CI", "CODESPACES", "SSH_CONNECTION")) or not sys.stdout.isatty():
        return False
    return (sys.platform in ("win32", "darwin")
            or bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")))


def open_picture(path):
    """Opens the file in the computer's own viewer. False when there is none."""
    try:
        if sys.platform == "win32":
            os.startfile(path)
        else:
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(path)],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        return False
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("demo-output"))
    parser.add_argument("--no-open", action="store_true", help="only save the animation, do not open it")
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

    app, targets = demo_screen.find()
    (args.out/"screen.png").write_bytes(demo_decision.png(demo_screen.draw(app, targets)))

    width, height = demo_screen.DEVICE["w"], demo_screen.DEVICE["h"]
    print(f"App screen: {len(targets)} targets found in the picture, with the point to press on the "
          f"{width} x {height} display:")
    for n, _, (x, y) in targets:
        print(f"  {n}  press at {x}, {y}")
    print(f"\nArrow scene: {len(marks)} arrows found:")
    for n, heading, state in demo_decision.describe(marks):
        print(f"  {n}  {heading:<6} {state}")
    print("\nSimulated moves, with a new look at the picture before each one:")
    for step, turn in enumerate(demo_decision.play(), 1):
        print(f"  {step}. move arrow {turn['number']}  ({turn['reason']})")
    animated = demo_decision.save_gif(args.out/"decision.gif")
    print(f"\nSaved in {args.out}:")
    print("  screen.png         the app screen with its targets")
    print("  overlay.png        the arrows, their numbers and paths")
    if animated:
        print("  decision.gif       the simulated moves, one by one")
    print("  observations.json  the full measurements")
    if not animated:
        print("decision.gif was not written: this OpenCV version cannot save GIF files.")
    elif not args.no_open and has_viewer() and open_picture((args.out/"decision.gif").resolve()):
        print("\nOpening decision.gif ...")


if __name__ == "__main__":
    main()
