# Verification record

**Date:** 29 December 2026  
**Tested source snapshot:** `5dad1e9892cbc469542d31ffd62ce14563bb731a` (original 13-file showcase). The subsequent changes add CI and documentation, not perception code.

| Check | Result | Environment |
| --- | --- | --- |
| Visual regression tests | 7 passed | Windows, Python 3.12.10, OpenCV 4.12.0, NumPy 2.2.6 |
| Coordinate mapping | 2 passed | Same Windows environment |
| Task-report regression tests | 2 passed | Linux, Python 3.12.16 |
| Synthetic image demo | 4 detected arrows, 3 free, 1 blocked | Same Windows environment |

**Total: 11 distinct tests passed, with no failures or skips in these checks.**

## Reproducible example

This table describes the scene with four arrows used until the eight-arrow scene [described below](#scene-with-eight-arrows-29-december-2026). The linked files show the current scene.

- [Input scene](examples/scene.png), 900 × 700 pixels.
- [Actual annotated result](examples/overlay.png), 900 × 756 pixels with its key.
- [Exact observation data](examples/observations.json).

| ID | Direction | Path | Opening wave |
| --- | --- | --- | --- |
| 1 | Right | Free | 1 |
| 2 | Left | Free | 1 |
| 3 | Down | Free | 1 |
| 4 | Up | Blocked by 2 | 2 |

Run `python -m pip install -r requirements.txt`, `python demo.py` and `python -m unittest discover -s tests -t . -v` from the repository root in an isolated Python 3.12 environment.

## Scope and limitations

The Windows verification ran the extracted modules, tests, and demo source in memory. The demo's output writes were captured rather than modifying files on that machine; the captured PNG outputs were losslessly re-encoded. Native CLI disk output on Windows was not separately exercised. OCR is disabled and was not tested. No live camera, device control, model inference, robotics navigation, or performance benchmark is included in this verification. This is a deterministic synthetic perception example, not a real-world accuracy evaluation.

The [first hosted CI run](https://github.com/mufasa1611/claudia-ai-showcase/actions/runs/52565130045) ended without recorded job steps. The independent checks above preceded the successful hosted rerun recorded below.

## Hosted CI follow-up and release preparation

The [follow-up hosted run](https://github.com/mufasa1611/claudia-ai-showcase/actions/runs/52567098824) also reported failure without recorded job steps; the log endpoint returned no retrievable log. Its cause is not established, and the independent test evidence remains separate from hosted CI.

The main-branch history was checked for common credential patterns, private network addresses, and infrastructure identifiers. No matches were found in the reviewed text blobs; this limited check is not a comprehensive security audit. The repository includes no environment files, private camera material, or model weights. See [dependency notices](../THIRD_PARTY_NOTICES.md).

## Successful hosted verification (29 December 2026)

[GitHub Actions run 52577933761, attempt 2](https://github.com/mufasa1611/claudia-ai-showcase/actions/runs/52577933761/attempts/2) completed successfully on the public showcase. All 11 regression tests passed, with no failures or skips. The runner used OpenCV 5.1.0 and NumPy 2.6.0; it verified all four arrows (three free and one blocked) and uploaded the synthetic PNG and JSON outputs. The previous runs' lack of job steps does not establish their cause.

## Windows follow-up (29 December 2026)

The complete suite and `demo.py` were run from a normal checkout on Windows, which the first record above had not covered.

| Check | Result | Environment |
| --- | --- | --- |
| Complete test suite | 11 passed; no failures or skips | Windows, Python 3.12.10, OpenCV 4.12.0, NumPy 2.2.6 |
| `demo.py` writing to disk | Observations and image pixels identical to `docs/examples/` | Same Windows environment |

## Decision animation (29 December 2026)

`demo_decision.py` was added for this showcase, with four tests; the perception modules did not change. It draws the scene, measures it with `vision_marks.find`, picks an arrow by a written rule, removes that arrow from the drawing and measures again. No AI model and no device takes part.

| Check | Result | Environment |
| --- | --- | --- |
| Complete test suite | 15 passed; no failures or skips | Windows, Python 3.12.10, OpenCV 5.1.0 with NumPy 2.6.0, and OpenCV 4.12.0 |
| Simulated order | 2, 1, 3, 4 | Same environments |
| Observations | Identical to `docs/examples/observations.json` | Same environments |

`docs/examples/overlay.png` now has a colour key under the picture and was written with OpenCV 5.1.0. OpenCV 4.12.0 draws the letters and digits in a different font, so its pictures differ there.

## Opening the animation (29 December 2026)

`demo.py` now opens `decision.gif` when a person runs it in a terminal on a computer with a screen. It does not open it in CI, in Codespaces, over SSH or when the output is redirected. Three tests cover these cases with simulated platforms. The complete suite then has 18 tests, all passing on Windows with Python 3.12.10 and OpenCV 5.1.0. Opening on macOS and on a Linux desktop was not tried on a real computer.

## App screen example and press point (29 December 2026)

`demo_screen.py` adds a drawn app screen with seven targets. Building it exposed a fault in `vision_marks.py`: a shape with no neighbour nearby got its press point on its corner instead of inside it. The point is now the one deepest inside the shape; between equally deep points, the one farthest from the neighbours. A new test fails with the old code and passes with the new code. The recorded arrow observations did not change.

| Check | Result | Environment |
| --- | --- | --- |
| Complete test suite | 22 passed; no failures or skips | Windows, Python 3.12.10, OpenCV 5.1.0 and OpenCV 4.12.0 |

Known limits without OCR: on a light window, white words inside a button are close to the background colour, so the button can be split into several targets. A large plain shape, such as the ellipse in the example, can be classed as an arrow; its press point is still inside it.

## Scene with eight arrows (29 December 2026)

The arrow scene now has eight arrows: three free, two with one arrow in front, two with two, and one with three. The perception modules did not change. They report whether a path is free and the first arrow in it; `demo_decision.py` counts all arrows in a path from the measured positions, and a test compares both in every look. This count covers level and upright arrows only. The demo also draws the annotated picture itself, with its own colours.

| Arrow | Direction | In front, nearest first |
| --- | --- | --- |
| 1, 2, 3 | Right, left, up | None |
| 4 | Up | 2, 1 |
| 5 | Right | 3 |
| 6 | Down | 8 |
| 7 | Up | 5, 2, 1 |
| 8 | Left | 4, 7 |

| Check | Result | Environment |
| --- | --- | --- |
| Complete test suite | 24 passed; no failures or skips | Windows, Python 3.12.10, OpenCV 5.1.0 and OpenCV 4.12.0 |
| Simulated order | 1, 2, 3, 4, 5, 7, 8, 6 | Same environments |

The hosted check now compares the numbers, directions and paths of the arrows with `docs/examples/observations.json` in place of fixed counts.
