"""Run one NBS workspace from the verified Python archives or install the bundled edition."""

import argparse
import os
import subprocess
import sys
import threading
import tkinter as tk
from http.client import HTTPException
from pathlib import Path
from queue import Queue
from tkinter import messagebox

import hosted
from delivery import catalog, fetch
from desktop import BASE, Window, button, colors, label, row
from install import WindowsInstall, start_folder
from library import Suite


class Setup(Window):
    def __init__(self):
        self.apps = catalog()
        super().__init__("Setup", "v" + self.apps[0].release, 664, 414)
        self.installation = WindowsInstall(BASE, start_folder())
        self.results = Queue()
        self.status = tk.StringVar(
            value="For this Windows account only. No administrator access needed."
        )
        label(self.body, "No Bullshit Suite", 20, bold=True).pack(anchor="w")
        label(
            self.body,
            f"{len(self.apps)} tools in one window. Search for NBS in Start.",
            11,
            color=colors.muted,
        ).pack(anchor="w", pady=(4, 22))
        panel = row(self.body, colors.surface)
        label(panel, "Install location", bold=True).pack(
            anchor="w", padx=16, pady=(14, 4)
        )
        label(
            panel,
            r"%LOCALAPPDATA%\NBS\suite",
            color=colors.muted,
            wraplength=550,
            justify="left",
        ).pack(anchor="w", padx=16, pady=(0, 14))
        label(
            self.body,
            "Upgrades replace older NBS shortcuts and keep your data.",
            color=colors.muted,
        ).pack(anchor="w", pady=(12, 0))
        foot = row(self.body, side="bottom")
        self.action = button(
            foot,
            "Update suite" if self.installation.exe.exists() else "Install suite",
            self.install,
            primary=True,
        )
        self.action.pack(side="right")
        self.cancel = button(foot, "Cancel", self.destroy)
        self.cancel.pack(side="right", padx=8)
        label(
            self.body,
            textvariable=self.status,
            wraplength=560,
            justify="left",
            color=colors.muted,
        ).pack(anchor="w", pady=16)

    def install(self):
        if not getattr(sys, "frozen", False):
            messagebox.showinfo(
                "Setup",
                "Use the release NBS-Setup.exe to install. Run python main.py to use the suite directly.",
            )
            return
        self.action.configure(state="disabled")
        self.cancel.configure(state="disabled")
        self.protocol("WM_DELETE_WINDOW", lambda: None)
        self.status.set("Installing the suite and consolidating old NBS shortcuts…")

        def worker():
            try:
                self.installation.install(Path(sys.executable), self.apps)
                subprocess.Popen(
                    [self.installation.exe],
                    env=dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1"),
                )
            except (OSError, subprocess.SubprocessError) as exc:
                self.results.put(str(exc))
            else:
                self.results.put(None)

        threading.Thread(target=worker, daemon=True).start()
        self.after(80, self.poll)

    def poll(self):
        if self.results.empty():
            self.after(80, self.poll)
        elif error := self.results.get():
            self.protocol("WM_DELETE_WINDOW", self.destroy)
            self.action.configure(state="normal")
            self.cancel.configure(state="normal")
            self.status.set("Close any running copy of NBS and retry.")
            messagebox.showerror("Setup", error, parent=self)
        else:
            self.destroy()


def sources(apps):
    ready, errors = [], []
    for app in apps:
        try:
            path = fetch(app, "pyz", app.source(BASE))
            print(f"Verified NBS {app.name}  {path}", flush=True)
            ready.append(app)
        except (OSError, ValueError, HTTPException) as exc:
            errors.append(f"{app.name} — {exc}")
    return ready, errors


def check_host(apps, *, local=False):
    """Test every actual tool in one window. Never invoke Setup or a file operation."""
    window = Suite(apps, local=local)
    BASE.mkdir(parents=True, exist_ok=True)
    errors = []
    window.report_callback_exception = lambda kind, value, tb: errors.append(value)
    try:
        for app in apps:
            view = hosted.create(
                app, window, (BASE,) if app.slug == "nbs-explorer" else ()
            )
            window.views[app.slug] = view
            window.show(view)
            window.update()
            if window.tool_heading.cget("text") != app.name:
                raise RuntimeError(f"Incorrect suite heading for {app.name}")
        window.home()
        window.update()
        if len(window.views) != len(apps) or any(
            view.winfo_toplevel() is not window for view in window.views.values()
        ):
            raise RuntimeError("Not every tool opened inside the library")
        if errors:
            raise errors[0]
    finally:
        window.shutdown()


def workspace(apps, initial, local):
    from tray import Tray

    window = Suite(apps, local=local)

    def show(slug=None):
        window.deiconify()
        window.lift()
        if slug:
            window.open(slug)
        else:
            window.home()

    actions = [("Library", lambda: window.after_idle(show)), ("", None)]
    actions += [
        (a.name, lambda slug=a.slug: window.after_idle(show, slug)) for a in apps
    ]
    try:
        tray = Tray(actions)
        tray.attach(lambda: window.after_idle(window.shutdown))
    except OSError:
        tray = None  # The suite remains usable if Explorer's tray is unavailable.
    try:
        if initial:
            window.after_idle(show, initial)
        window.run()
    finally:
        if tray:
            tray.detach()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--list",
        action="store_true",
        help="Show pinned release URLs and hashes offline",
    )
    modes.add_argument(
        "--fetch",
        action="store_true",
        help="Download and verify Python archives, then exit",
    )
    modes.add_argument(
        "--run", metavar="SLUG", help="Start in a tool inside the library"
    )
    modes.add_argument(
        "--local", action="store_true", help="Develop using the apps/ source tree"
    )
    for mode in ("setup", "uninstall", "scheduled", "smoke-test", "check-host"):
        modes.add_argument("--" + mode, action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    apps = catalog()
    frozen = getattr(sys, "frozen", False)
    if args.list:
        for app in apps:
            for kind in ("pyz", "exe"):
                print(app.url(kind), getattr(app, kind))
        return 0
    if args.check_host or args.smoke_test:
        check_host(apps, local=args.smoke_test)
        return 0
    if args.scheduled:
        app = next(a for a in apps if a.slug == "nbs-backup")
        local = not frozen and not app.source(BASE).exists()
        job = hosted.load(app, None, local)
        return job["run_job"](job["settings"]())
    if args.uninstall and frozen:
        if messagebox.askyesno(
            "Uninstall",
            "Remove No Bullshit Suite? Personal data and saved files will stay. Remove any Backup schedule first.",
        ):
            WindowsInstall(BASE, start_folder()).remove()
        return 0
    if args.setup or (
        frozen and Path(sys.executable).name.lower() != "nbs.exe" and not args.run
    ):
        Setup().run()
        return 0
    if args.run and not any(a.slug == args.run for a in apps):
        parser.error("Choose a tool slug from catalog.json")
    if not frozen and not args.local:
        apps, errors = sources(apps)
        if errors:
            if args.fetch:
                print("\n".join(errors), file=sys.stderr)
            else:
                messagebox.showwarning("Some tools are unavailable", "\n".join(errors))
        if (
            args.fetch
            or not apps
            or (args.run and not any(a.slug == args.run for a in apps))
        ):
            return int(bool(errors))
    workspace(apps, args.run, args.local)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        if getattr(sys, "frozen", False):
            if "--smoke-test" in sys.argv or "--check-host" in sys.argv:
                # A modal error would hang a headless packaging check.
                if report := os.environ.get("NBS_CHECK_REPORT"):
                    Path(report).write_text(str(error), encoding="utf-8")
                sys.exit(1)
            messagebox.showerror("No Bullshit Suite", str(error))
            sys.exit(1)
        raise
