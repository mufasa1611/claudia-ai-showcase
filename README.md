# Claudia — Multimodal AI & Perception

[![Offline checks](https://github.com/mufasa1611/claudia-ai-showcase/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/mufasa1611/claudia-ai-showcase/actions/workflows/ci.yml)

Claudia is my experimental AI agent platform for connecting local models to real devices. I built its larger private system around observation, planning, capability-based actions and verification. This offline showcase presents selected, reusable perception and telemetry modules from that work.

**Author:** Mohamed Farid Abdelghany · Computer engineering · Industrial robotics experience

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

## Try it locally

Requires Python 3.12 (verified with Python 3.12.10 and 3.12.16). Install the image-processing dependencies, then run the offline example:

```bash
python -m pip install -r requirements.txt
python demo.py
python -m unittest discover -s tests -t . -v
```

The demo generates its own synthetic scene and writes `demo-output/scene.png`, `overlay.png` and `observations.json`. It does not access a camera or a live endpoint. OCR is disabled in this demo to keep it deterministic.

## Actual perception result

![Annotated output of the synthetic arrow scene](docs/examples/overlay.png)

The demo detected all four arrows in this synthetic scene. Three paths were free in wave 1; the upward arrow was blocked by arrow 2 and became clear in wave 2. Each detection includes a bounding box, direction and target coordinates.

[Original input](docs/examples/scene.png) · [Machine-readable observations](docs/examples/observations.json) · [Verification details](docs/verification.md)

## Source and verification

| Module | Purpose |
| --- | --- |
| `claudia_server/vision_marks.py` | Element detection, marking, coordinate conversion |
| `claudia_server/vision_paths.py` | Direction and path measurement |
| `claudia_server/task_report.py` | Task timing and diagnostic reports |
| `tests/` | Selected project regression fixtures and portable coordinate tests |

**11 distinct tests passed on 29 December 2026:** nine vision and coordinate tests on Windows with OpenCV and NumPy, plus two independent task-report tests on Linux. No tests were skipped in these completed checks. The demo images and observations above were generated using that same tested perception code. The [hosted GitHub Actions run](https://github.com/mufasa1611/claudia-ai-showcase/actions/runs/52577933761) also passed all 11 tests and validated the synthetic perception example. No claim is made about benchmark accuracy, frame rate or real-world robot navigation.

This is a selected offline engineering edition of the larger private project, adapted for technical review. This portfolio edition is presented for technical review. No open-source license is granted for the original project code. Separately installed third-party components remain subject to their own terms; see [dependency notices](THIRD_PARTY_NOTICES.md).
