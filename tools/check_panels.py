"""Exercise cross-tool workflows in a new profile without touching the actual desktop."""

import os
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from pypdf import PdfWriter

ROOT = Path(__file__).resolve().parents[1]


def wait(window, predicate):
    end = time.monotonic() + 15
    while not predicate():
        if time.monotonic() > end:
            raise TimeoutError("Panel did not become ready.")
        window.update()
        time.sleep(0.025)


def exercise(window, folder):
    def tool(name):
        window.open("nbs-" + name)
        window.update()
        panel = window.views["nbs-" + name]
        assert window.active is panel
        assert panel.winfo_toplevel() is window
        return panel

    launcher = tool("launcher")
    wait(window, lambda: not launcher.working)
    launcher.query.set("12 mi to km")
    assert launcher.entries[0][0] == "19.312128 km"
    launcher.query.set("sample.md")
    launcher.search()
    assert window.active.pattern.get() == "sample.md"
    assert window.active.job is None
    launcher.query.set("NBS notes")
    launcher.go()
    notes = window.active
    assert notes is window.views["nbs-notes"]
    (notes.root_dir / "Index.md").write_text("[[Practice]]", encoding="utf-8")
    notes.follow("Practice")
    notes.text.insert("end", "Capital of Peru? :: Lima")
    assert notes.save()
    assert notes.back.get_children() == ("Index",)
    notes.preview()
    window.switch_theme()
    window.update()
    assert notes.rendered.winfo_ismapped() and notes.back.winfo_height() > 50
    with patch("tkinter.simpledialog.askstring", return_value="World"):
        notes.learn_cards()
    learn = tool("learn")
    assert any(card["back"] == "Lima" for card in learn.library.cards("World"))
    print("Verified Launcher, Search and Notes to Learn", flush=True)

    board = tool("board")
    board.remember()
    board.add("Box", [0, 0, 120, 100], "First")
    board.add("Oval", [230, 0, 360, 100], "Next")
    board.add("Link", [0] * 4, a=1, b=2)
    board.persist()
    board.undo()
    assert not board.items
    board.redo()
    assert len(board.items) == 3
    window.close_active()
    assert tool("board").items[-1]["b"] == 2
    pdf = folder / "sample.pdf"
    with PdfWriter() as writer:
        for _ in range(2):
            writer.add_blank_page(width=400, height=600)
        writer.write(pdf)
    reader = tool("reader")
    reader.load(pdf)
    reader.goto(1)
    reader.bookmark()
    reader.highlight()
    reader.begin(SimpleNamespace(x=20, y=30))
    reader.finish(SimpleNamespace(x=90, y=55))
    window.close_active()
    reader = tool("reader")
    reader.load(pdf)
    assert reader.index == 1 and len(reader.data["marks"]) == 2
    print("Verified Board undo and PDF annotations after reopening", flush=True)

    agenda = tool("calendar")
    agenda.subject.set("Write release notes")
    agenda.kind.set("Task")
    agenda.lead.set("Off")
    agenda.add()
    key = next(iter(agenda.items))
    agenda.listing.selection_set(key)
    agenda.toggle()
    assert agenda.items[key]["done"]
    clips = tool("clipboard")
    assert not clips.enabled
    clips.text.insert("1.0", "Snippet")
    clips.write()
    window.close_active()
    assert tool("clipboard").snippets == ["Snippet"]
    focus = tool("focus")
    focus.start()
    wait(window, lambda: "nbs-focus" in window.recordings)
    window.home()
    window.recordings["nbs-focus"].invoke()
    assert window.active is focus
    focus.end()
    wait(window, lambda: "nbs-focus" not in window.recordings)
    print("Verified Calendar, saved snippets and the Focus override", flush=True)

    for name in ("install", "uninstall"):
        browser = tool(name)
        browser.show_rows([["Sample", "Example.Sample", "1.0"]])
        browser.listing.selection_set("0")
        window.update()
        assert browser.go.cget("state") == "disabled"
        with patch.dict(
            browser.details.__func__.__globals__, review=lambda *_: "Sample 1.0"
        ):
            browser.details()
            wait(window, lambda panel=browser: not panel.working)
            assert browser.go.cget("state") == "normal"
            browser.listing.selection_remove("0")
            window.update()
            assert browser.go.cget("state") == "disabled"
    bar = tool("taskbar")
    bar.toggle()
    window.update()
    assert bar.bar and bar.bar.winfo_ismapped()
    bar.hide()
    assert bar.bar is None
    print("Verified package review gate and Taskbar dismissal", flush=True)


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
            exercise(window, Path(temp))
            if errors:
                raise errors[0]
        finally:
            with patch("tkinter.messagebox.askyesnocancel", return_value=False):
                window.shutdown()


if __name__ == "__main__":
    main()
