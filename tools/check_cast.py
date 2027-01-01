"""Opt-in Windows desktop check. Render only our own fixture through PrintWindow."""

import os
import sys
import tempfile
import tkinter as tk
from pathlib import Path
from unittest.mock import patch

from check_lan import ADDRESS, HOST, control, wait
from PIL import Image, ImageChops, ImageStat

ROOT = Path(__file__).resolve().parents[1]


def verify(presenter, folder):
    from pairing import Session
    from screen import ancestor
    from source import Source
    from stream import SERVICE, Stream

    # A borderless window keeps client and bitmap coordinates identical.
    size = (480, 270)
    fixture = tk.Toplevel(presenter)
    fixture.overrideredirect(True)
    fixture.geometry("480x270+20+20")
    fixture.configure(bg="#295BAF")
    fixture.update()
    handle = ancestor(fixture.winfo_id(), 2)
    if not handle:
        raise RuntimeError("The test window has no native handle.")
    fixture.lower(presenter)
    viewer = Session(folder / "viewer", SERVICE)
    receiver = Stream()
    try:
        presenter.host.set(HOST)
        presenter.preview(Source.from_window(handle))
        wait(presenter, lambda: presenter.phase != "preview")
        assert presenter.phase == "ready", presenter.status.get()
        before = Image.new("RGB", size, "#295BAF")
        assert not ImageChops.difference(before, presenter.screen.original).getbbox()
        presenter.connect()
        address = wait(presenter, lambda: control(presenter.panel, ADDRESS))["text"]
        viewer.start(receiver.watch, address=address)
        wait(presenter, lambda: presenter.phase == "confirm")
        kind, details = viewer.events.get(timeout=5)
        assert kind == "confirm" and control(presenter.panel, details[1])
        viewer.decide(True)
        presenter.approve()
        wait(presenter, lambda: presenter.phase == "paired")
        assert not receiver.take()
        presenter.start()
        first = wait(presenter, receiver.take)
        assert max(ImageStat.Stat(ImageChops.difference(first.image, before)).mean) < 4
        presenter.iconify()
        presenter.update()
        assert presenter.strip.winfo_ismapped()
        presenter.pause()
        wait(presenter, lambda: viewer.events.qsize() >= 3)
        assert [viewer.events.get()[0] for _ in range(3)] == [
            "paired",
            "playing",
            "paused",
        ]
        assert receiver.take() is None
        fixture.configure(bg="#FFD730")
        fixture.update()
        presenter.deiconify()
        presenter.pause()
        second = wait(presenter, receiver.take)
        after = Image.new("RGB", size, "#FFD730")
        assert max(ImageStat.Stat(ImageChops.difference(second.image, after)).mean) < 4
        fixture.destroy()
        wait(presenter, lambda: presenter.session is None)
        assert presenter.strip is None
        print(
            "Verified native window preview, live updates, pause, visible stop bar and automatic disconnect."
        )
    finally:
        viewer.stop()


def main():
    sys.path.insert(0, str(ROOT / "apps" / "nbs-cast"))
    with (
        tempfile.TemporaryDirectory() as temp,
        patch.dict(os.environ, LOCALAPPDATA=temp, APPDATA=temp),
    ):
        from main import Cast

        presenter = Cast(Path(temp) / "sender")
        try:
            verify(presenter, Path(temp))
        finally:
            presenter.close()


if __name__ == "__main__":
    main()
