"""Run from Python for the tray, or open the packaged EXE for Windows setup."""

import argparse
import os
import sys
import threading
import tkinter as tk
from queue import Empty, Queue
from tkinter import messagebox, ttk

from delivery import catalog, fetch, launch_python
from desktop import BASE, Window, button, colors, label, row


class Setup(Window):
    """Keep downloads off the UI thread, with one result per selected app."""

    def __init__(self):
        from install import WindowsInstall, start_folder

        self.apps = catalog()
        super().__init__(
            "Setup",
            "Windows · Current user",
            760,
            max(380, 282 + 76 * min(4, len(self.apps))),
        )
        self.installation = WindowsInstall(BASE, start_folder())
        self.working = False
        self.results = Queue()
        self.status = tk.StringVar(value="Downloads come from GitHub Releases.")
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.draw()

    def draw(self):
        for widget in self.body.winfo_children():
            widget.destroy()
        label(self.body, "Choose your apps", 18, bold=True).pack(anchor="w")
        label(
            self.body,
            "Search for NBS in Start after installation. No administrator access needed.",
            color=colors.muted,
        ).pack(anchor="w", pady=(4, 20))
        foot = row(self.body, side="bottom", pady=(16, 0))
        self.apply = button(
            foot, "Install selected", self.install_selected, primary=True
        )
        self.apply.pack(side="right")
        button(foot, "Close", self.close).pack(side="right", padx=8)
        label(
            self.body,
            textvariable=self.status,
            wraplength=620,
            justify="left",
            color=colors.muted,
        ).pack(side="bottom", anchor="w", pady=(14, 0))
        self.progress = ttk.Progressbar(self.body, mode="determinate")

        # Grow into a scrollable list as new tools enter the release catalog.
        frame = tk.Frame(self.body, bg=colors.canvas)
        frame.pack(fill="both", expand=True)
        canvas = tk.Canvas(frame, bg=colors.canvas, highlightthickness=0, height=80)
        scroll = ttk.Scrollbar(frame, command=canvas.yview)
        canvas.configure(yscrollcommand=scroll.set)
        if len(self.apps) > 3:
            scroll.pack(side="right", fill="y")
        canvas.pack(fill="both", expand=True, side="left")
        content = tk.Frame(canvas, bg=colors.canvas)
        pane = canvas.create_window((0, 0), window=content, anchor="nw")
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(pane, width=e.width))
        content.bind(
            "<Configure>", lambda _: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        def scroll_list(event):
            if content.winfo_height() > canvas.winfo_height():
                canvas.yview_scroll(-int(event.delta / 120), "units")

        self.bind("<MouseWheel>", scroll_list)
        self.list_frame = frame
        self.checks = []
        self.choices = {}
        for app in self.apps:
            present = self.installation.present(app)
            selected = tk.BooleanVar(value=not present)
            self.choices[app] = selected
            line = row(content, colors.surface, pady=(0, 8))
            check = tk.Checkbutton(
                line,
                variable=selected,
                bg=colors.surface,
                fg=colors.text,
                selectcolor=colors.surface,
                activebackground=colors.surface,
                highlightthickness=0,
            )
            check.pack(side="left", padx=(14, 6))
            self.checks.append(check)
            details = tk.Frame(line, bg=colors.surface)
            details.pack(side="left", pady=12, fill="x", expand=True)
            label(details, "NBS " + app.name, 12, bold=True).pack(anchor="w")
            label(
                details, app.summary, color=colors.muted, wraplength=340, justify="left"
            ).pack(anchor="w")
            for widget in [details, *details.winfo_children()]:
                widget.bind("<Button-1>", lambda _, item=check: item.invoke())
            if present:
                button(line, "Remove", lambda a=app: self.remove(a)).pack(
                    side="right", padx=12
                )
            label(line, f"v{app.version}", color=colors.muted).pack(
                side="right", padx=18
            )
        if any(self.installation.present(a) for a in self.apps):
            self.apply.configure(text="Install or repair")

    def close(self):
        if not self.working:
            self.destroy()

    def remove(self, app):
        if self.working:
            return
        if messagebox.askyesno(
            "Remove app",
            f"Remove NBS {app.name} and its shortcut? Your data will be kept.",
        ):
            try:
                self.installation.remove(app)
                self.status.set(
                    f"Removed NBS {app.name}. Your data is still available."
                )
                self.draw()
            except OSError as exc:
                messagebox.showerror("Removal failed", str(exc))

    def install_selected(self):
        selected = [a for a, checked in self.choices.items() if checked.get()]
        if not selected or self.working:
            self.status.set("Choose at least one app.")
            return
        self.working = True
        self.apply.configure(state="disabled")
        for check in self.checks:
            check.configure(state="disabled")
        self.progress.pack(side="bottom", fill="x", pady=(8, 0), before=self.list_frame)
        self.progress.configure(maximum=len(selected), value=0)
        self.errors = []

        def worker():
            for app in selected:
                self.results.put(("start", app.name))
                try:
                    self.installation.install(app)
                except Exception as exc:
                    self.results.put(("error", f"{app.name} — {exc}"))
                self.results.put(("done", app.name))
            self.results.put(("finish", None))

        threading.Thread(target=worker, daemon=True).start()
        self.after(50, self.poll)

    def poll(self):
        try:
            while True:
                event, value = self.results.get_nowait()
                if event == "start":
                    self.status.set(f"Installing NBS {value}…")
                elif event == "error":
                    self.errors.append(value)
                elif event == "done":
                    self.progress["value"] += 1
                elif event == "finish":
                    self.working = False
                    if self.errors:
                        self.status.set("Some apps could not be installed.")
                        messagebox.showerror(
                            "Installation failed", "\n".join(self.errors)
                        )
                    else:
                        self.status.set(
                            "Installed. Search for NBS in Start to open your apps."
                        )
                    self.draw()
                    return
        except Empty:
            self.after(50, self.poll)


def sources(apps):
    ready, errors = [], []
    for app in apps:
        try:
            path = fetch(app, "pyz", app.source(BASE))
            print(f"Verified NBS {app.name}  {path}", flush=True)
            ready.append(app)
        except Exception as exc:
            errors.append(f"{app.name} — {exc}")
    return ready, errors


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
        "--run", metavar="SLUG", help="Launch one Python app without the tray"
    )
    modes.add_argument("--remove", metavar="SLUG", help=argparse.SUPPRESS)
    modes.add_argument(
        "--setup", action="store_true", help="Open the Windows installer"
    )
    modes.add_argument("--smoke-test", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    apps = catalog()
    frozen = getattr(sys, "frozen", False)
    if args.list:
        for app in apps:
            for kind in ("pyz", "exe"):
                print(app.url(kind), getattr(app, kind))
        return 0
    if args.remove or args.run:
        apps = [a for a in apps if a.slug == (args.run or args.remove)]
        if not apps:
            parser.error("Choose an app slug from catalog.json")
    if args.remove:
        from install import WindowsInstall, start_folder

        if messagebox.askyesno(
            "Uninstall", f"Remove NBS {apps[0].name}? Your data will be kept."
        ):
            WindowsInstall(BASE, start_folder()).remove(apps[0])
        return 0
    if frozen or args.setup or args.smoke_test:
        Setup().run()
        return 0
    ready, errors = sources(apps)
    if errors:
        if args.fetch:
            print("\n".join(errors), file=sys.stderr)
        else:
            messagebox.showwarning("Some apps are unavailable", "\n".join(errors))
    if args.fetch or not ready:
        return int(bool(errors))
    if args.run:
        launch_python(ready[0], BASE)
        return 0

    from tray import Tray

    actions = [(f"NBS {a.name}", lambda app=a: launch_python(app, BASE)) for a in ready]
    actions += [
        ("", None),
        ("Open source folder", lambda: os.startfile(BASE / "source")),
    ]
    print("Right-click the yellow N icon in the notification area.", flush=True)
    Tray(actions).run()
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        if getattr(sys, "frozen", False):
            messagebox.showerror("No Bullshit Suite", str(error))
            sys.exit(1)
        raise
