"""Run from Python for the tray, or open the packaged EXE for Windows setup."""

import argparse
import logging
import os
import sys
import threading
import tkinter as tk
from http.client import HTTPException
from queue import Empty, Queue
from tkinter import messagebox, ttk

from artwork import ICON
from catalog_icons import ICONS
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
            980,
            max(662, 280 + 74 * ((len(self.apps) + 1) // 2)),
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
        bar = row(self.body)
        label(bar, "Choose your apps", 18, bold=True).pack(side="left")
        button(bar, "Clear", lambda: self.select(False)).pack(side="right")
        button(bar, "Select all", lambda: self.select(True)).pack(side="right", padx=8)
        self.count = label(bar, color=colors.muted)
        self.count.pack(side="right", padx=12)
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
        scroll.pack(side="right", fill="y")
        canvas.pack(fill="both", expand=True, side="left")
        content = tk.Frame(canvas, bg=colors.canvas)
        pane = canvas.create_window((0, 0), window=content, anchor="nw")
        descriptions = []

        def resize(event):
            canvas.itemconfigure(pane, width=event.width)
            for description in descriptions:
                description.configure(wraplength=max(100, event.width // 2 - 120))

        canvas.bind("<Configure>", resize)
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
        self.images = {}
        content.columnconfigure((0, 1), weight=1, uniform="app")
        for index, app in enumerate(self.apps):
            present = self.installation.present(app)
            selected = tk.BooleanVar(value=not present)
            self.choices[app] = selected
            selected.trace_add("write", self.count_selection)
            line = tk.Frame(content, bg=colors.surface)
            line.grid(
                row=index // 2,
                column=index % 2,
                sticky="nsew",
                padx=(0, 10),
                pady=(0, 10),
            )
            check = tk.Checkbutton(
                line,
                variable=selected,
                bg=colors.surface,
                fg=colors.text,
                selectcolor=colors.surface,
                activebackground=colors.surface,
                highlightthickness=0,
            )
            check.pack(side="left", padx=(10, 6))
            check.bind("<FocusIn>", lambda _, item=line: self.scroll_to(canvas, item))
            self.checks.append(check)
            self.images[app.slug] = tk.PhotoImage(data=ICONS.get(app.slug, ICON))
            icon = label(line, image=self.images[app.slug])
            icon.pack(side="left", padx=(0, 12))
            details = tk.Frame(line, bg=colors.surface)
            details.pack(side="left", fill="both", expand=True, pady=11, padx=(0, 12))
            title = row(details)
            label(title, "NBS " + app.name, 12, bold=True).pack(side="left")
            version = "v" + app.version
            current = self.installation.installed_version(app) if present else None
            if current and current != app.version:
                version = f"v{current} → {version}"
            label(title, version, 9, color=colors.muted).pack(side="right")
            description = label(
                details,
                app.summary,
                color=colors.muted,
                anchor="w",
                justify="left",
                wraplength=300,
            )
            description.pack(fill="x", pady=(4, 0))
            descriptions.append(description)
            for widget in (
                line,
                icon,
                details,
                title,
                *title.winfo_children(),
                description,
            ):
                widget.bind("<Button-1>", lambda _, item=check: item.invoke())
            if present:
                tools = row(details, pady=(8, 0))
                state = (
                    "Installed"
                    if current == app.version
                    else "Select to update or repair"
                )
                label(tools, state, color=colors.positive).pack(side="left")
                button(tools, "Remove", lambda a=app: self.remove(a)).pack(side="right")
        self.count_selection()
        if any(self.installation.present(a) for a in self.apps):
            self.apply.configure(text="Install, update or repair")

    def count_selection(self, *_):
        count = sum(var.get() for var in self.choices.values())
        self.count.configure(text=f"{count} of {len(self.apps)} selected")

    def select(self, value):
        if not self.working:
            for variable in self.choices.values():
                variable.set(value)

    @staticmethod
    def scroll_to(canvas, item):
        """Keep keyboard focus on screen when the catalog extends past the window."""
        height = item.master.winfo_height()
        top = item.winfo_y()
        bottom = top + item.winfo_height()
        if top < canvas.canvasy(0):
            canvas.yview_moveto(top / height)
        elif bottom > canvas.canvasy(canvas.winfo_height()):
            canvas.yview_moveto((bottom - canvas.winfo_height()) / height)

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
                    # Preserve diagnostics while allowing independent installs to finish.
                    logging.getLogger(__name__).exception(
                        "Installation failed for %s", app.slug
                    )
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
        except (OSError, ValueError, HTTPException) as exc:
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
        return int(launch_python(ready[0], BASE) is None)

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
