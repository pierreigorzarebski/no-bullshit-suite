# NBS Board

Sketch, diagram and label ideas on a zoomable canvas.

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.1/nbs-board.exe) · [Python archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.9.1/nbs-board.pyz) · [Checksums and release notes](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.9.1)

![NBS Board on Windows](preview.png)

Click or drag to create shapes. Choose **Link** and select two shapes. Moving either endpoint updates the arrow. Use **Pen** for freehand strokes, double-click a label to edit it, and scroll to zoom. Middle-drag to pan.

Work is saved locally. Use **Save as** for an editable board file or **Export SVG** for a vector image. Export a copy before opening another board. Undo and redo apply to the current session.

## Run from source

From the [suite](https://github.com/pierreigorzarebski/no-bullshit-suite) checkout, open `apps/nbs-board` in PowerShell. Use 64-bit Windows Python 3.11+ with Tk.

```powershell
python main.py
```

The app folder is self-contained. Run `python -m unittest discover -v` here for its tests. See the [build guide](../../BUILD.md) for packaging and integration checks.

Forks welcome. [GPL-3.0-or-later](LICENSE) · No warranty.
