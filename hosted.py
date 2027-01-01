"""Adapt self-contained NBS zipapps to one Tk event loop and one taskbar window."""

import runpy
import sys
import tkinter as tk
import types
import zipfile
from contextlib import contextmanager
from pathlib import Path

import desktop
from delivery import ROOT, matches


class ToolView(tk.Frame):
    """The subset of desktop.Window used by tools. Only the active view receives keys."""

    def __init__(self, title, subtitle, width=800, height=550):
        root = self.suite
        super().__init__(root.workspace, bg=desktop.colors.canvas)
        self.body = self
        self.scale, self.style = root.scale, root.style
        # Tools can use names like "heading" for their own controls.
        self.suite_heading = title
        self.window_caption = "NBS " + title
        self.request_close = self.destroy
        self.drop_handler = None
        self.shortcuts = {}
        self._timers = set()
        self._full = False

    def protocol(self, name, command):
        if name != "WM_DELETE_WINDOW":
            raise ValueError(name)
        self.request_close = command

    def bind(self, sequence, func, add=None):
        self.shortcuts[sequence] = func
        self.suite.listen(sequence)

    def unbind(self, sequence, funcid=None):
        self.shortcuts.pop(sequence, None)

    def after(self, ms, func=None, *args):
        if func is None:
            return super().after(ms)

        def invoke():
            self._timers.discard(token)
            return func(*args)

        token = super().after(ms, invoke)
        self._timers.add(token)
        return token

    def after_cancel(self, token):
        self._timers.discard(token)
        super().after_cancel(token)

    def destroy(self):
        for token in tuple(self._timers):
            self.after_cancel(token)
        super().destroy()

    def title(self, text):
        self.window_caption = text
        if self.suite.active is self:
            self.suite.title(text)
        self.suite.update_recordings()

    def attributes(self, *args):
        if args[:1] == ("-fullscreen",) and len(args) == 2:
            self._full = args[1]
        return self.suite.attributes(*args)

    def withdraw(self):
        self.suite.withdraw()

    def iconify(self):
        self.suite.iconify()

    def deiconify(self):
        self.suite.deiconify()

    def lift(self, aboveThis=None):
        self.suite.lift(aboveThis)


def location(app, local=False):
    if getattr(sys, "frozen", False):
        path = ROOT / "features" / (app.slug + ".pyz")
    elif local:
        return ROOT / "apps" / app.slug
    else:
        path = app.source(desktop.BASE)
    if not matches(path, app.pyz):
        raise ValueError(f"{app.name} failed verification. Restore the suite files.")
    return path


@contextmanager
def imports(path, root):
    """Scope standalone imports to this tool during loading.

    Each fork owns its top-level modules (e.g. screen.py). Load them eagerly,
    then restore the process import table before any UI callbacks can run.
    """
    if path.is_dir():
        names = {p.stem for p in path.glob("*.py") if not p.name.startswith("test_")}
    else:
        with zipfile.ZipFile(path) as archive:
            names = {Path(p).stem for p in archive.namelist() if p.endswith(".py")}
    names -= {"__main__", "main", "artwork"}
    names.add("desktop")
    saved = {name: sys.modules.pop(name) for name in names if name in sys.modules}
    previous = sys.path[:]
    try:
        # Keep one palette, one file-drop hook and one navigation stack.
        ui = types.ModuleType("desktop")
        vars(ui).update(vars(desktop))
        ui.Window = type("HostedWindow", (ToolView,), {"suite": root})
        sys.modules["desktop"] = ui
        if "drops" in names:
            drops = types.ModuleType("drops")
            drops.enable_drops = register_drop
            sys.modules["drops"] = drops
        if "companions" in names:
            companions = types.ModuleType("companions")
            companions.launch = root.companion
            sys.modules["companions"] = companions
        if path.is_dir():
            sys.path.insert(0, str(path))
        yield
    finally:
        sys.path[:] = previous
        for name in names:
            sys.modules.pop(name, None)
        sys.modules.update(saved)


def register_drop(view, callback):
    view.drop_handler = callback
    return True


def load(app, root, local=False):
    path = location(app, local)
    with imports(path, root):
        entry = path / "main.py" if path.is_dir() else path
        return runpy.run_path(str(entry), run_name="_" + app.slug.replace("-", "_"))


def create(app, root, args=()):
    if not root.local and not getattr(sys, "frozen", False):
        from runtime import choose

        interpreter = choose(app, desktop.BASE)
        if interpreter is None:
            return None
        if interpreter != Path(sys.executable):
            packages = str(interpreter.parent.parent / "Lib" / "site-packages")
            if packages not in sys.path:
                sys.path.insert(0, packages)
    module = load(app, root, root.local)
    name = "Capture" if app.slug == "nbs-mpx-capture" else app.name.replace(" ", "")
    return module[name](*args)
