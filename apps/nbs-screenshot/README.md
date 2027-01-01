# NBS Screenshot

Capture a region or an entire scrolling view. Part of the [No Bullshit Suite](https://github.com/pierreigorzarebski/no-bullshit-suite).

[Windows download](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.7.0/nbs-screenshot.exe) · [Python source archive](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/download/v0.7.0/nbs-screenshot.pyz) · [Hashes and releases](https://github.com/pierreigorzarebski/no-bullshit-suite/releases/tag/v0.7.0)

![NBS Screenshot on Windows](preview.png)

## Run from source

From the suite checkout, open `apps/nbs-screenshot`. This folder can also be copied out and used on its own.

Use Python 3.11+ with Tk. Install the pinned dependencies in a virtual environment. The packaged Windows app includes them.

```powershell
python -m pip install -r requirements.txt
python main.py
```

Or run the downloadable archive with `python nbs-screenshot.pyz`. You can inspect its files with `python -m zipfile -l nbs-screenshot.pyz`.

## One long PNG

**[See a full-size scrolling capture](scrolling.png)** · [Try the offline test page](tools/scroll-demo.html)

Open `tools/scroll-demo.html` in a browser and start halfway down. The example PNG came from eight views in Edge. The fourteen entries appear in order with one fixed header and one footer. Windows can round off the outer corners.

1. Make the document fully visible. Choose **Scrolling window** and click inside the content. Drag a rectangle instead to isolate a nested scroll pane. Keep its center over the part that scrolls.
2. Leave the window still. By default the app scrolls up to the beginning, then sends wheel messages down until the view stops changing. Clear **From top** to start where you are. **Slow page** allows more paint time. Esc stops the run.
3. Scroll through the preview to check the joins. Drag boxes, arrows or blur, undo the last 12 edits, then use Ctrl+S or Ctrl+C at original resolution. Blur is cosmetic, unsuitable for secrets. **Region** takes a single still.

This uses visible pixels. Include only content you intend to capture. Some controls ignore wheel messages. Covered windows, animations, borders, protected surfaces, repeated identical rows and infinite feeds can cause gaps or an early stop. The window stays at its last scroll position. A failed join, movement, cancellation during the downward pass or the limits (250 steps, 100 megapixels) leaves a labeled partial image. Check the last line even on a normal stop.

`scroll.py` handles the Windows control. `stitch.py` compares changed pixels and places seams inside matching content so pinned headers and footers appear once. Run `python tools/check_window.py` on an unlocked Windows desktop to verify every pixel of a real scrolling test window.

## Hacking on a fork

`main.py` handles interaction. The local copy of `desktop.py` contains the suite's Tk widgets so you can change the interface without installing a shared package. Run `python -m unittest discover -v` for the tests. The [suite build guide](https://github.com/pierreigorzarebski/no-bullshit-suite/blob/main/BUILD.md) covers packaging.

This is a personal project. Forks are welcome. I don't actively review unsolicited pull requests.

[GPL-3.0-or-later](LICENSE) · No warranty.
