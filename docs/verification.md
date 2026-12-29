# Verification record

Back to the [README](../README.md). Last updated 30 December 2026.

| Check | Result | Environment |
| --- | --- | --- |
| Automated tests | 25 passed; no failures or skips | Windows, Python 3.12.10, with OpenCV 5.1.0 and with OpenCV 4.12.0 |
| `demo.py` | Same measurements as [observations.json](examples/observations.json) | Same environments |
| Tests and demo on Linux | See the [latest hosted run](https://github.com/mufasa1611/claudia-ai-showcase/actions/workflows/ci.yml) | GitHub Actions, Python 3.12, OpenCV 5.1.0 |

To repeat the checks, follow the [README](../README.md#try-it).

## Recorded example

- [Arrow scene](examples/scene.png), the [marked result](examples/overlay.png) and the [measurements](examples/observations.json)
- [App screen with its targets](examples/screen.png) and [how they are found](examples/steps.png)

| Arrow | Direction | In front, nearest first |
| --- | --- | --- |
| 1, 2, 3 | Right, left, up | None |
| 4 | Up | 2, 1 |
| 5 | Right | 3 |
| 6 | Down | 8 |
| 7 | Up | 5, 2, 1 |
| 8 | Left | 4, 7 |

The demo moves them in the order 1, 2, 3, 4, 5, 7, 8, 6. The pictures were written with OpenCV 5.1.0; version 4.12.0 draws letters and digits in a different font.

## Problems found and fixed

- **Press point on the edge of a shape.** A shape with no neighbour nearby got its press point on its corner. The point is now the one deepest inside the shape. A test fails with the old code and passes with the new code.

## Limits

- Both scenes are drawn for the demo. **Accuracy on real screens has not been measured.**
- No live camera, device control, model inference or robot navigation is included, and there is no performance benchmark.
- Reading words (OCR) is switched off in the demo and was not tested. Without it, white words in a button on a light window can split the button into several targets.
- A large plain shape, such as the ellipse in the example, can be classed as an arrow. Its press point is still inside it.
- The perception code reports the first arrow in a path. Counting all of them is part of the demo and covers level and upright arrows only.
- Opening the animation automatically was tried on Windows, not on macOS or a Linux desktop.

## Check before publishing

On 29 December 2026 the history was searched for common credential patterns, private network addresses and infrastructure identifiers, with no matches. This limited check is not a security audit. The repository contains no environment files, private camera material or model weights. See [dependency notices](../THIRD_PARTY_NOTICES.md).
