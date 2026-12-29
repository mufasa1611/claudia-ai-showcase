# Claudia — Screen Perception for AI Agents

[![Offline checks](https://github.com/mufasa1611/claudia-ai-showcase/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/mufasa1611/claudia-ai-showcase/actions/workflows/ci.yml)

**The problem:** an AI agent that controls a computer or phone needs a list of the things it can press. Games, drawing programs and many other apps do not provide one; there is only the picture.

**What this code does:** it turns the picture into numbered targets, each with an exact point to press. The agent can then say "press 2" instead of guessing a position.

![An app screen: three buttons, three tools and a drawing, each with a frame, a number and a point to press](docs/examples/screen.png)

It can also work out what is in the way. This harder example is like an arrow puzzle game: an arrow can leave only when nothing is in front of it. Before every move the demo looks at the picture again, counts what is in each path and chooses. A path is red with two or more arrows in front, blue with one, and green when it is free:

![Animation: eight arrows leave the scene one after another; before each move the program looks again, counts the arrows in each path and chooses. Paths turn from red to blue to green](docs/examples/decision.gif)

Both scenes are drawn by the demo, and the moves are simulated. Shapes and arrows are found with classical computer vision (OpenCV), without YOLO or any other trained model; [How it works](#how-it-works) shows the steps. The next arrow is chosen by a short written rule.

**Author:** Mohamed Farid Abdelghany · Computer engineering · Industrial robotics experience

## Try it

**Without running anything:** the pictures above, the [marked arrow scene](docs/examples/overlay.png), its [measurements](docs/examples/observations.json) and the [automated checks](https://github.com/mufasa1611/claudia-ai-showcase/actions/workflows/ci.yml) can be viewed directly on GitHub.

**In the browser** (needs a GitHub account and uses its Codespaces allowance): open it, wait for the setup to finish, and run `python demo.py`.

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/mufasa1611/claudia-ai-showcase?quickstart=1)

**On Windows,** with Git and Python 3.12:

```powershell
git clone https://github.com/mufasa1611/claudia-ai-showcase.git
cd claudia-ai-showcase
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python demo.py
```

**On Linux and macOS:** create the environment with `python3 -m venv .venv` and use `.venv/bin/python` in place of `.venv\Scripts\python`.

The demo prints what it found, saves the pictures in `demo-output/`, and opens the animation when it runs on your own computer (`--no-open` prevents that). To run the 25 automated tests:

```powershell
.venv\Scripts\python -m unittest discover -s tests -t . -v
```

More about versions, options, Codespaces and cleaning up: [Running and cleaning up](docs/running.md).

## How it works

The shapes are found with classical computer vision (OpenCV). There is no YOLO, no other trained detector and nothing to train:

![Four steps: the screenshot; the pixels that differ from the background; pixels that touch form one shape, seven in all; a number and a press point for each](docs/examples/steps.png)

1. **Compare with the background.** The most typical grey level of the picture (its median) is taken as the background. Pixels that are clearly lighter or darker are kept. Parts that the device already lists, here the title bar and the status line, are skipped.
2. **Group the pixels.** Pixels that touch each other form one shape (connected components). Specks and very large areas are left out.
3. **Choose the press point.** It is the point deepest inside the shape, far from the edge (distance transform). It is not always the centre: in a wide button, many points are equally deep.
4. **Recognise arrows.** A thin line with one wider end is an arrow, and the wider end is its head. The straight path in front of the head is followed until it meets another shape or leaves the picture.

```mermaid
flowchart TD
 I["Screenshot"] --> D["Keep pixels that differ from the background"]
 L["Parts the device already lists"] -->|skipped| D
 D --> G["Group touching pixels: one group = one shape"]
 G --> P["Number each shape and find its press point"]
 G --> A["Thin line with a wider end? An arrow: follow its path"]
 P --> T["Convert the points to the coordinates of the device"]
 A --> T
```

**What this means in practice:** a detector such as YOLO recognises the kinds of objects it was trained on. This method knows no kinds of objects. It finds any separate shape, to the pixel, but it does not know what the shape is, and it needs a fairly even background. In the full system the AI agent gets the numbered picture together with the list, so it can see for itself that 2 is the Stop button.

| File | What it does |
| --- | --- |
| `claudia_server/vision_marks.py` | Finds shapes, numbers them, picks a safe point to press and converts it to the device's own coordinates |
| `claudia_server/vision_paths.py` | Recognises arrows, where they point, the first thing that blocks them and in which order they can leave |
| `demo.py`, `demo_screen.py`, `demo_decision.py` | Written for this showcase: the two scenes, the count of all arrows in a path, the choice and the simulated moves |
| `claudia_server/task_report.py` | A separate sample from the full system, not used by the demo: it sums up the log of a finished agent task in one line |
| `tests/`, `docs/` | Automated tests, recorded output and the [verification record](docs/verification.md) |

GitHub Actions runs the tests and the demo on Linux for every push to `main`. Accuracy on real screens has not been measured, and reading the words on a button needs an optional OCR package that the demo does not use.

## About this edition

**This repository is for illustration only.** Claudia is my complete platform for operating devices: it observes, plans, acts and checks the result, with local AI models and adapters for real devices. This repository shows one step of that, from picture to decision. The complete repository is private and currently open only to me, its developer. This part is not the full system and not a finished product.

My other showcase, [Sandra](https://github.com/mufasa1611/sandra-automation-showcase), covers the step after this one: checking that an action really had the intended result.

No open-source license is granted for the original project code. Separately installed components remain subject to their own terms; see [dependency notices](THIRD_PARTY_NOTICES.md).
