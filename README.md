# Claudia — Multimodal AI & Perception

[![Offline checks](https://github.com/mufasa1611/claudia-ai-showcase/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/mufasa1611/claudia-ai-showcase/actions/workflows/ci.yml)

Claudia is my experimental AI agent platform for connecting local models to real devices. I built its larger private system around observation, planning, capability-based actions and verification. This offline showcase presents selected, reusable perception and telemetry modules from that work.

**Author:** Mohamed Farid Abdelghany · Computer engineering · Industrial robotics experience

## Quick start

No API keys, AI models, cameras, personal servers or physical devices are required.

### In the browser

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/mufasa1611/claudia-ai-showcase?quickstart=1)

This opens a ready-made Python 3.12 environment and installs the image libraries there; nothing is installed on your computer. It needs a GitHub account and uses that account's Codespaces allowance. When setup has finished, run `python demo.py` in the terminal and open `demo-output/overlay.png`.

### On your computer

Requires Git and Python 3.12. The virtual environment keeps the image libraries separate from your other projects.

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

### What you should see

`demo.py` draws a test scene, finds the four arrows in it, and saves this annotated picture as `demo-output/overlay.png`. Green marks a path that is free now. Blue marks a path that is blocked now but opens in the next step, once the arrow in front of it has left:

![Annotated output of the synthetic arrow scene](docs/examples/overlay.png)

The last command runs the automated tests for the published modules. It ends with `Ran 11 tests` and `OK`.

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

The demo generates its own synthetic scene and writes `demo-output/scene.png`, `overlay.png` and `observations.json`. It does not access a camera or a live endpoint. OCR is disabled in this demo to keep it deterministic.

It detected all four arrows in this synthetic scene. Three paths were free in wave 1; the upward arrow was blocked by arrow 2 and became clear in wave 2. Each detection includes a bounding box, direction and target coordinates.

[Original input](docs/examples/scene.png) · [Machine-readable observations](docs/examples/observations.json) · [Verification details](docs/verification.md)

## Source and verification

| Module | Purpose |
| --- | --- |
| `claudia_server/vision_marks.py` | Element detection, marking, coordinate conversion |
| `claudia_server/vision_paths.py` | Direction and path measurement |
| `claudia_server/task_report.py` | Task timing and diagnostic reports |
| `tests/` | Selected project regression fixtures and portable coordinate tests |

**All 11 tests pass on Windows with Python 3.12.10** (checked 29 December 2026), and running `demo.py` there reproduces the picture shown above and the recorded observations. GitHub Actions runs the same tests and demo on Linux for every push to `main`; the badge above shows the latest result. See the [verification record](docs/verification.md) for versions and limitations.

No claim is made about benchmark accuracy, frame rate or real-world robot navigation.

This is a selected offline engineering edition of the larger private project, adapted for technical review. No open-source license is granted for the original project code. Separately installed third-party components remain subject to their own terms; see [dependency notices](THIRD_PARTY_NOTICES.md).
