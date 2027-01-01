"""Exercise the hosted tools with two disposable profiles on IPv4 loopback."""

import os
import re
import sys
import tempfile
import time
import tkinter as tk
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
HOST = "127.0.0.1"
ADDRESS = r"127\.0\.0\.1:\d+"
CODE = r"[\dA-F]{4}(?:  [\dA-F]{4}){3}"


def wait(window, predicate):
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        window.update()
        if result := predicate():
            return result
        time.sleep(0.02)
    raise TimeoutError(f"Timed out on line {predicate.__code__.co_firstlineno}")


def control(panel, pattern):
    for item in panel.winfo_children():
        if isinstance(item, (tk.Button, tk.Label)) and re.fullmatch(
            pattern, item["text"]
        ):
            return item
        if match := control(item, pattern):
            return match
    return None


def confirm(window, first, second):
    left = wait(window, lambda: control(first, CODE))
    right = wait(window, lambda: control(second, CODE))
    assert left["text"] == right["text"]
    for panel in (first, second):
        control(panel, "Codes match").invoke()


def messages(window, folder):
    slug = "nbs-nerdz"
    window.open(slug, (folder / "first",))
    a = window.views[slug]
    b = type(a)(folder / "second")
    try:
        a.pad.insert("1.0", "private draft")
        a.pair()
        a.alias.set("First")
        a.host.set(HOST)
        a.begin(True)
        invite = wait(window, lambda: control(a.dialog, ADDRESS))
        b.pair()
        b.alias.set("Second")
        b.address.set(invite["text"])
        b.begin(False)
        confirm(window, a.dialog, b.dialog)
        wait(window, lambda: a.online and b.online)
        a.pad.insert("1.0", "Hello\nfrom the first device")
        a.send_text()
        wait(window, lambda: a.history[-1]["delivered"])
        assert b.history[-1]["body"] == "Hello\nfrom the first device"
        assert b.db.chats()[1]["unread"] == 1
        a.find()
        a.query.set("absent")
        assert not a.history
        a.find()
        window.switch_theme()
        assert a.history[-1]["delivered"]
        b.pad.insert("1.0", "Message received.")
        b.send_text()
        wait(window, lambda: len(a.history) == 2)
        assert a.history[-1]["body"] == "Message received."
        from PIL import Image

        a.phone.invoke()
        wait(window, lambda: b.active_call)
        b.active_call.end()
        wait(window, lambda: a.active_call is None)
        a.dial()
        wait(window, lambda: b.active_call)
        # Replace playback before joining, so the real socket transports PCM
        # without touching a microphone or speaker on the machine running CI.
        media = b.active_call.answer.__func__.__globals__["Media"]
        with patch.object(media, "audio_loop", lambda _: None):
            b.active_call.answer()
            wait(window, lambda: a.active_call.media)
            pcm = b"\x00\x01" * 960
            a.active_call.media.voice.append(pcm)
            wait(window, lambda: b.active_call.media.sound)
            assert b.active_call.media.sound.popleft() == pcm
        assert not a.active_call.media.mic_stop and not b.active_call.media.mic_stop
        a.active_call.media.publish(
            a.active_call.media.closed, Image.new("RGB", (320, 200), "#FFDC20")
        )
        wait(window, lambda: b.active_call.display.original)
        assert b.active_call.display.original.size == (320, 200)
        a.active_call.end()
        wait(window, lambda: b.active_call is None)
        assert a.online and b.online
    finally:
        b.close()
    wait(window, lambda: not a.online)
    assert window.close_view(slug)
    window.open(slug, (folder / "first",))
    assert window.views[slug].pad.get("1.0", "end-1c") == "private draft"


def transfer(window, folder):
    window.open("nbs-transfer", (folder / "receiver",))
    a = window.views["nbs-transfer"]
    b = type(a)(folder / "sender")
    dest = folder / "saved"
    dest.mkdir()
    example = folder / "example.txt"
    example.write_bytes(b"sample" * 100000)
    try:
        a.host.set(HOST)
        a.destination.set(str(dest))
        a.begin(False)
        invite = wait(window, lambda: control(a.card, ADDRESS))
        b.address.set(invite["text"])
        b.drop([example])
        b.begin(True)
        confirm(window, a.card, b.card)
        wait(window, lambda: control(a.card, r"example\.txt"))
        assert not (dest / example.name).exists()
        a.answer()
        wait(window, lambda: a.session is None and b.session is None)
        assert (dest / example.name).read_bytes() == example.read_bytes()
        assert b.status.get() == "Recipient confirmed receipt."
    finally:
        b.close()


def share(window, folder):
    window.open("nbs-share")
    panel = window.views["nbs-share"]
    panel.host.set(HOST)
    panel.review(folder / "saved")
    panel.toggle()
    link = panel.link
    client = HTTPConnection(*link.server_address, timeout=4)
    try:
        client.request("GET", link.prefix + "d0")
        assert client.getresponse().read() == (folder / "example.txt").read_bytes()
    finally:
        client.close()
        panel.toggle()
    assert not link.live()


def remote(window, folder):
    cast(window, folder / "help", "nbs-remote")


def cast(window, folder, slug="nbs-cast"):
    """Use a synthetic source so CI never needs to capture the host desktop."""
    from contextlib import contextmanager

    from PIL import Image

    class Demo:
        name = "Window"
        rect = (0, 0, 640, 360)
        window = 1

        def check(self):
            pass

        @contextmanager
        def open(self):
            yield lambda: Image.new("RGB", self.rect[2:], "#387ABD")

    window.open(slug, (folder / "presenter",))
    a = window.views[slug]
    b = type(a)(folder / "viewer")
    try:
        a.preview(Demo())
        wait(window, lambda: a.phase == "ready")
        a.host.set(HOST)
        a.connect()
        address = wait(window, lambda: control(a.panel, ADDRESS))
        b.reset(False)
        b.address.set(address["text"])
        b.connect()
        wait(window, lambda: a.phase == b.phase == "confirm")
        confirm(window, a.panel, b.panel)
        wait(window, lambda: a.phase == b.phase == "paired")
        assert b.screen.original is None
        a.start()
        window.home()
        assert slug in window.recordings
        window.recordings[slug].invoke()
        assert window.active is a
        window.show(b)
        image = wait(window, lambda: b.screen.original)
        assert image.size == (640, 360)
        if slug == "nbs-remote":
            b.message.set("Click the blue button")
            b.suggest()
            wait(window, lambda: a.tip)
        b.fullscreen()
        window.update()
        assert b.full and b.full.original
        a.strip.pause.invoke()
        wait(window, lambda: b.phase == "paused")
        assert b.full.original is None and b.screen.original is None
        b.exit_full()
        a.strip.pause.invoke()
        wait(window, lambda: b.screen.original)
        control(a.strip, "Stop").invoke()
        wait(window, lambda: b.session is None)
        assert a.strip is None and slug not in window.recordings
        assert b.screen.original is None
    finally:
        window.show(a)
        b.close()
        window.close_active()


def main():
    sys.path.insert(0, str(ROOT))
    with (
        tempfile.TemporaryDirectory() as temp,
        patch.dict(os.environ, LOCALAPPDATA=temp, APPDATA=temp),
    ):
        from library import Suite

        errors = []
        window = Suite(local=True)
        window.report_callback_exception = lambda _, error, tb: errors.append(error)
        try:
            for check in (messages, transfer, share, cast, remote):
                check(window, Path(temp))
                window.update()
                if errors:
                    raise errors[0]
                print("Verified", check.__name__, flush=True)
        finally:
            window.shutdown()


if __name__ == "__main__":
    main()
