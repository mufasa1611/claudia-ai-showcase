# Third-party dependency notices

This showcase contains selected original project source and synthetic examples. It does not redistribute the libraries, model weights, or binary runtimes listed below.

| Component | Role | Upstream license information |
| --- | --- | --- |
| Python | Runtime | [Python Software Foundation licensing](https://docs.python.org/3/license.html) |
| NumPy | Image arrays | [BSD 3-Clause and applicable third-party notices](https://github.com/numpy/numpy/blob/main/LICENSE.txt) |
| opencv-python-headless | Image processing | [Python package: MIT; OpenCV: Apache 2.0; additional bundled dependencies have their own terms](https://github.com/opencv/opencv-python#licensing) |
| RapidOCR ONNX Runtime | Optional OCR path (not installed by the showcase requirements or exercised by the demo) | [RapidOCR license and model notices](https://github.com/RapidAI/RapidOCR#license) |

The GitHub Actions workflow references upstream [checkout](https://github.com/actions/checkout), [setup-python](https://github.com/actions/setup-python) and [upload-artifact](https://github.com/actions/upload-artifact) actions rather than copying their code into this repository.

The optional Codespaces configuration references Microsoft's [Python development container image](https://github.com/devcontainers/images/tree/main/src/python); the image is not redistributed here.

The installed packages' exact license and bundled notices apply to their respective versions. This dependency inventory is not a license grant for the original showcase code.
