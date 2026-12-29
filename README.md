# Claudia — Multimodal AI & Perception

[![Offline checks](https://github.com/mufasa1611/claudia-ai-showcase/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/mufasa1611/claudia-ai-showcase/actions/workflows/ci.yml)

Claudia is my experimental AI agent platform for connecting local models to real devices. I built its larger private system around observation, planning, capability-based actions and verification. This offline showcase presents selected, reusable perception and telemetry modules from that work.

> **One part of a complete device-control platform.** The full Claudia platform observes a device, plans, acts and checks the result. This repository illustrates only one step of that: how a picture becomes a decision about what to move next.

**Author:** Mohamed Farid Abdelghany · Computer engineering · Industrial robotics experience

**What the demo is for:** an agent that controls a computer or phone needs to know what is on the screen, where to press, and in which order. This code turns a picture into numbered targets with exact points, and works out which of them are free to move.

![Animation: four arrows leave the scene one after another; before each move the program looks again, checks the paths and chooses](docs/examples/decision.gif)

Before every move the program looks at the picture again. Arrow 2 goes first because it is free and in the way of arrow 4. The next look shows that arrow 1 is in the way too, so arrow 1 follows. The moves are simulated, and the choice is a short written rule, not an AI model.

## Quick start

No API keys, AI models, cameras, personal servers or physical devices are required.

### Review without running code

[Watch the recorded decision animation](docs/examples/decision.gif) · [Inspect the annotated scene](docs/examples/overlay.png) · [Read the measurements](docs/examples/observations.json)

These examples are available directly on GitHub without a download or a GitHub account. The [automated checks](https://github.com/mufasa1611/claudia-ai-showcase/actions/workflows/ci.yml) show the latest test status. Use either option below only if you want to reproduce the results yourself.

### Run in the browser (optional)

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/mufasa1611/claudia-ai-showcase?quickstart=1)

This opens a ready-made Python 3.12 environment and installs the image libraries there; nothing is installed on your computer. It needs a GitHub account and uses that account's Codespaces allowance. When setup has finished, run `python demo.py` in the terminal and open `demo-output/decision.gif` in the file explorer. To run the regression suite there as well, use `python -B -m unittest discover -s tests -t . -v`.

Stop or [delete your Codespace](https://github.com/codespaces) when finished. A stopped Codespace can still use storage allowance.

### On your computer

Requires Git and Python 3.12. Check your interpreter with `python --version` (or `python3 --version`); select Python 3.12 before creating the virtual environment if necessary. The virtual environment keeps the image libraries separate from your other projects.

**Windows (PowerShell)**

```powershell
git clone https://github.com/mufasa1611/claudia-ai-showcase.git
cd claudia-ai-showcase
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python demo.py
.venv\Scripts\python -m unittest discover -s tests -t . -v
```

**Linux and macOS**

```bash
git clone https://github.com/mufasa1611/claudia-ai-showcase.git
cd claudia-ai-showcase
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python demo.py
.venv/bin/python -m unittest discover -s tests -t . -v
```

**Local files and cleanup:** the checkout contains the source, Git metadata, the `.venv` environment and the generated `demo-output/` folder. Python may also leave bytecode caches. To avoid a separate package-download cache, add `--no-cache-dir` to the pip install command. After saving any results you want to keep, you can remove your checkout; no service or device connection is installed. Use `--no-open` to save results without launching a viewer, or `--out path/to/output` to select another output folder. GIF generation requires an OpenCV build with animation support; the static image and JSON are still useful if GIF writing is unavailable.

### What you should see

`demo.py` draws a test scene, finds the four arrows in it, and prints a short summary:

```text
Found 4 arrows in the picture:
  1  right  free
  2  left   free
  3  down   free
  4  up     blocked by 2

Simulated moves, with a new look at the picture before each one:
  1. move arrow 2  (free, and in the way of 4)
  2. move arrow 1  (free, and in the way of 4)
  3. move arrow 3  (free, lowest number)
  4. move arrow 4  (free, lowest number)
```

It saves the animation above as `demo-output/decision.gif` and opens it when you run the demo on your own computer (`--no-open` prevents that). In Codespaces, open the file from the file list. It also saves this annotated picture as `demo-output/overlay.png`. Blue marks a path that is blocked now and opens once the arrows in front of it have left:

![Annotated output of the synthetic arrow scene](docs/examples/overlay.png)

The last command runs the automated tests for the published modules. It ends with `Ran 18 tests` and `OK`.

## What this edition demonstrates

- **Visual perception:** extract shapes and safe interaction points from images when accessibility information is incomplete.
- **Spatial reasoning support:** detect arrow direction, distinguish visible free and blocked paths, and estimate opening order in synthetic diagrams.
- **Coordinate mapping:** convert image pixels into device-space coordinates; translate vision-derived IDs into explicit targets.
- **Observability:** summarize model calls, execution phases, timing, rejected responses and failed tasks.

The vision pipeline is classical image processing with optional OCR support, not a trained perception model. The wider private platform uses local AI models and device adapters. This checkout contains no live device connections, model server configuration, home images, or production endpoints.

## Architecture

```mermaid
flowchart LR
 I["Input image"] --> P["Pixel perception"]
 A["Existing element bounds"] --> P
 P --> M["Numbered shapes & paths"]
 M --> T["Safe target coordinates"]
 M --> O["Annotated image"]
 T --> C["Action intent"]
 L["Task log"] --> R["Timing & result report"]
```

The showcase stops at action intent. It does not execute actions on a real device.

## What the demo shows

The demo generates its own synthetic scene and writes `demo-output/scene.png`, `overlay.png`, `decision.gif` and `observations.json`. It does not access a camera or a live endpoint. OCR is disabled in this demo to keep it deterministic.

It detected all four arrows in this synthetic scene. Three paths are free in wave 1. The upward arrow is blocked by arrow 2, and by arrow 1 behind it; its path opens in wave 2, after the free arrows have left. Each detection includes a bounding box, direction and target coordinates.

[Original input](docs/examples/scene.png) · [Machine-readable observations](docs/examples/observations.json) · [Verification details](docs/verification.md)

## Guide to the files

**Perception and reporting, taken from the complete project**

| File | What it does |
| --- | --- |
| `claudia_server/vision_marks.py` | Finds separate shapes in a picture, numbers them, picks a safe point to press on each one, and converts that point to the device's own screen coordinates |
| `claudia_server/vision_paths.py` | Recognises which shapes are arrows, where they point, what stands in their way, and in which order they can leave |
| `claudia_server/task_report.py` | Turns the log of a finished agent task into one readable line: result, duration, model answers and errors |

**Demo and tests**

| File | What it does |
| --- | --- |
| `demo.py` | Draws the test scene, runs the perception code on it, and saves the pictures and measurements |
| `demo_decision.py` | Written for this showcase: chooses the next arrow by a simple rule, simulates its move and makes the animation |
| `tests/` | The automated tests: perception, coordinates, task report, the demo's choices and when it opens the animation |
| `docs/` | The recorded demo output and the verification record |

## Verification

**All 18 tests pass on Windows with Python 3.12.10** (checked 29 December 2026), and running `demo.py` there reproduces the pictures shown above and the recorded observations. GitHub Actions runs the same tests and demo on Linux for every push to `main`; the badge above shows the latest result. See the [verification record](docs/verification.md) for versions and limitations.

No claim is made about benchmark accuracy, frame rate or real-world robot navigation.

No open-source license is granted for the original project code. Separately installed third-party components remain subject to their own terms; see [dependency notices](THIRD_PARTY_NOTICES.md).

## About this edition

**This repository is for illustration only.** Claudia is a complete platform for operating devices; this repository publishes a small part of it, to illustrate how movement decisions are made and how I design, document and test this kind of software. The complete repository is private and currently open only to me, its developer. This part runs on its own with a drawn scene; it is not the full system and not a finished product.
