import logging
import sys
import threading
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox

from desktop import Window, button, colors, data_directory, entry, label, row, table
from schedule import load_job, register, run_job, unregister
from vault import disjoint, indices, plain_directory, read, recover, snapshot


def settings():
    return data_directory("backup")


def moment(path):
    value = datetime.strptime(path.name.split("-")[0], "%Y%m%dT%H%M%S%fZ")
    return value.strftime("%Y-%m-%d   %H:%M:%S")


class Backup(Window):
    def __init__(self):
        super().__init__(
            "Backup", "Snapshot a folder. Restore to a new location.", 960, 680
        )
        self.source = tk.StringVar()
        self.destination = tk.StringVar()
        self.at = tk.StringVar(value="18:00")
        self.status = tk.StringVar(
            value="Select an existing folder on a separate disk or network share. Backups are unencrypted."
        )
        self.schedule = tk.StringVar(value="No schedule")
        self.busy = False
        self.paths = []
        self.controls = []
        for title, variable in [
            ("Source", self.source),
            ("Destination", self.destination),
        ]:
            line = row(self.body, pady=(0, 8))
            label(line, title, bold=True, anchor="w", width=14).pack(side="left")
            self.control(line, "Browse", lambda v=variable: self.browse(v), "right")
            field = entry(line, variable)
            field.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 8))
            self.controls.append(field)
        self.destination.trace_add("write", self.clear)
        bar = row(self.body, pady=(5, 12))
        self.control(bar, "Back up now", self.create, primary=True)
        self.control(bar, "Refresh", self.refresh)
        self.control(bar, "Verify", self.verify)
        self.control(bar, "Restore copy", self.restore)
        footer = row(self.body, side="bottom", pady=(12, 0))
        label(footer, "Daily", bold=True).pack(side="left", padx=(0, 10))
        field = entry(footer, self.at, width=7)
        field.pack(side="left", ipady=6, padx=(0, 6))
        self.controls.append(field)
        self.control(footer, "Schedule", self.enable)
        self.control(footer, "Remove schedule", self.disable)
        label(footer, textvariable=self.schedule, color=colors.muted, anchor="e").pack(
            side="right"
        )
        label(
            self.body,
            textvariable=self.status,
            justify="left",
            anchor="w",
            color=colors.muted,
            wraplength=int(765 * self.scale),
        ).pack(side="bottom", fill="x", pady=(10, 0))
        self.list = table(
            self.body,
            [
                ("Snapshot  /  UTC", 190),
                ("Source folder", 380),
                ("Files", 76),
                ("Logical size", 134),
            ],
        )
        self.protocol("WM_DELETE_WINDOW", self.close)
        try:
            if job := load_job(settings()):
                self.source.set(job["source"])
                self.destination.set(job["destination"])
                self.at.set(job["at"])
                self.schedule.set(f"Daily at {job['at']}  ·  Signed in")
                last = settings() / "last-run.txt"
                if last.is_file():
                    self.status.set(last.read_text(encoding="utf-8"))
        except (OSError, ValueError, KeyError) as exc:
            self.status.set(str(exc))

    def control(self, parent, text, fn, side="left", primary=False):
        widget = button(parent, text, fn, primary=primary)
        widget.pack(side=side, padx=(0, 6))
        self.controls.append(widget)

    def close(self):
        if self.busy:
            self.status.set("Wait for the current operation to finish before closing.")
        else:
            self.destroy()

    def browse(self, variable):
        if path := filedialog.askdirectory(mustexist=True):
            variable.set(path)
            if variable is self.destination:
                self.refresh()

    def clear(self, *_):
        self.paths = []
        self.list.delete(*self.list.get_children())

    def work(self, fn, after=None):
        self.busy = True
        for widget in self.controls:
            widget.configure(state="disabled")
        self.status.set("Working…")

        def run():
            try:
                result = fn()
            except Exception as exc:
                logging.getLogger(__name__).exception("Operation failed")
                self.after(0, self.finish, None, str(exc))
            else:
                self.after(0, self.finish, after, result)

        threading.Thread(target=run, daemon=True).start()

    def finish(self, after, result):
        self.busy = False
        for widget in self.controls:
            widget.configure(state="normal")
        if after:
            after(result)
        else:
            self.status.set(str(result)[:260])

    def folders(self):
        paths = []
        for text in (self.source.get(), self.destination.get()):
            path = Path(text)
            if not path.is_absolute():
                raise ValueError("Select absolute paths for both folders.")
            paths.append(path)
        return paths

    def refresh(self, message=""):
        self.clear()
        destination = Path(self.destination.get())
        if not destination.is_absolute():
            self.status.set("Select a destination first.")
            return

        def gather():
            rows = []
            for item in indices(destination):
                try:
                    doc = read(item)
                    sizes = [
                        entry["bytes"]
                        for entry in doc["entries"]
                        if entry["type"] == "file"
                    ]
                    values = (
                        moment(item),
                        doc["source"],
                        len(sizes),
                        f"{sum(sizes) / 1024**2:,.2f} MiB",
                    )
                except (ValueError, KeyError, OSError):
                    values = item.name[:16], "Unreadable index", "—", "—"
                rows.append((item, values))
            return rows

        def show(rows):
            for i, (path, values) in enumerate(rows):
                self.paths.append(path)
                self.list.insert("", "end", iid=str(i), values=values)
            if rows:
                self.list.selection_set("0")
            self.status.set(
                message
                or f"{len(rows)} snapshot(s). Select a row to verify or restore."
            )

        self.work(gather, show)

    def create(self):
        try:
            source, drive = self.folders()
        except ValueError as exc:
            self.status.set(str(exc))
            return
        self.work(
            lambda: snapshot(source, drive),
            lambda _: self.refresh(
                "Snapshot saved. Use Verify to re-read the stored files."
            ),
        )

    def selected(self):
        if self.list.selection():
            return self.paths[int(self.list.selection()[0])]
        self.status.set("Refresh and select a snapshot first.")
        return None

    def verify(self):
        if path := self.selected():
            self.work(
                lambda: (
                    f"Verified {recover(path)} file(s) against their stored SHA-256 values."
                )
            )

    def restore(self):
        if (path := self.selected()) and (
            folder := filedialog.askdirectory(
                title="Choose a parent for a new restored folder", mustexist=True
            )
        ):
            target = Path(folder) / ("Restored " + path.stem)
            if messagebox.askyesno(
                "Restore a copy", f"Create a verified copy in\n{target}?"
            ):
                self.work(
                    lambda: (
                        f"Restored and checked {recover(path, target)} file(s) in {target}"
                    )
                )

    def enable(self):
        try:
            source, drive = self.folders()
        except ValueError as exc:
            self.status.set(str(exc))
            return
        at = self.at.get()
        if not messagebox.askyesno(
            "Create a Windows task?",
            f"Back up {source}\nto {drive}\nevery day at {at} while signed in?\n\nRemove the schedule before moving or uninstalling this app.",
        ):
            return

        def create_task():
            disjoint(
                plain_directory(source).resolve(), plain_directory(drive).resolve()
            )
            register(settings(), source, drive, at)

        def done(_):
            self.schedule.set(f"Daily at {at}  ·  Signed in")
            self.status.set(
                "Task created. Changing folders here does not change the scheduled job."
            )

        self.work(create_task, done)

    def disable(self):
        if messagebox.askyesno(
            "Remove schedule",
            "Remove the NBS Backup daily task? Existing snapshots stay in place.",
        ):

            def done(_):
                self.schedule.set("No schedule")
                self.status.set("No daily task configured.")

            self.work(lambda: unregister(settings()), done)


if __name__ == "__main__":
    if "--scheduled" in sys.argv:
        sys.exit(run_job(settings()))
    Backup().run()
