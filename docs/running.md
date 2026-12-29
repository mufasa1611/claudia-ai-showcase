# Running and cleaning up

Back to the [README](../README.md).

## Codespaces

This opens a ready-made Python 3.12 environment and installs the image libraries there; nothing is installed on your computer. It needs a GitHub account and uses that account's Codespaces allowance. When setup has finished, run `python demo.py` in the terminal and open the pictures in `demo-output/` in the file explorer.

To run the tests there as well:

```bash
python -B -m unittest discover -s tests -t . -v
```

Stop or [delete your Codespace](https://github.com/codespaces) when finished. A stopped Codespace can still use storage allowance.

## On your computer

Check your interpreter with `python --version` (or `python3 --version`), and select Python 3.12 before creating the virtual environment. The environment keeps the image libraries separate from your other projects.

Options of `demo.py`:

- `--no-open` saves the results without opening the animation.
- `--out path/to/output` selects another output folder.

The animation needs an OpenCV build with GIF support. The still pictures and the JSON file are saved without it.

## Local files and cleanup

The checkout contains the source, Git metadata, the `.venv` environment and the generated `demo-output/` folder. Python may also leave bytecode caches. To avoid a separate package-download cache, add `--no-cache-dir` to the pip install command. After saving any results you want to keep, you can remove your checkout; no service or device connection is installed.
