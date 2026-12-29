# Claudia — Screen Perception for AI Agents

[![Offline checks](https://github.com/mufasa1611/claudia-ai-showcase/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/mufasa1611/claudia-ai-showcase/actions/workflows/ci.yml)

**The problem:** an AI agent that controls a computer or phone needs a list of the things it can press. Games, drawing programs and many other apps do not provide one; there is only the picture.

**What this code does:** it turns the picture into numbered targets, each with an exact point to press. The agent can then say "press 2" instead of guessing a position.

![An app screen: three buttons, three tools and a drawing, each with a frame, a number and a point to press](docs/examples/screen.png)

It can also work out what is in the way. Here eight arrows have to leave one by one, and some have two or three others in front of them. Before every move the program looks again, counts what is in the way and chooses. A path is red with two or more arrows in front, blue with one, and green when it is free:

![Animation: eight arrows leave the scene one after another; before each move the program looks again, counts the arrows in each path and chooses. Paths turn from red to blue to green](docs/examples/decision.gif)

Both scenes are drawn by the demo, and the moves are simulated. The code uses classical image processing (OpenCV); the choice of the next arrow is a short written rule, not an AI model.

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

The demo prints what it found, saves the pictures in `demo-output/`, and opens the animation when it runs on your own computer (`--no-open` prevents that). To run the 24 automated tests:

```powershell
.venv\Scripts\python -m unittest discover -s tests -t . -v
```

More about versions, options, Codespaces and cleaning up: [Running and cleaning up](docs/running.md).

## How it works

```mermaid
flowchart LR
 I["Picture"] --> P["Find shapes"]
 A["What the device already lists"] --> P
 P --> M["Number them, follow the arrows' paths"]
 M --> T["Point to press, in screen coordinates"]
```

| File | What it does |
| --- | --- |
| `claudia_server/vision_marks.py` | Finds shapes, numbers them, picks a safe point to press and converts it to the device's own coordinates |
| `claudia_server/vision_paths.py` | Recognises arrows, where they point, what blocks them and in which order they can leave |
| `claudia_server/task_report.py` | Sums up the log of a finished agent task in one line: result, duration, model answers and errors |
| `demo.py`, `demo_screen.py`, `demo_decision.py` | The two scenes and the simulated moves, written for this showcase |
| `tests/`, `docs/` | Automated tests, recorded output and the [verification record](docs/verification.md) |

GitHub Actions runs the tests and the demo on Linux for every push to `main`. Accuracy on real screens has not been measured, and reading the words on a button needs an optional OCR package that the demo does not use.

## About this edition

**This repository is for illustration only.** Claudia is my complete platform for operating devices: it observes, plans, acts and checks the result, with local AI models and adapters for real devices. This repository shows one step of that, from picture to decision. The complete repository is private and currently open only to me, its developer. This part is not the full system and not a finished product.

No open-source license is granted for the original project code. Separately installed components remain subject to their own terms; see [dependency notices](THIRD_PARTY_NOTICES.md).
