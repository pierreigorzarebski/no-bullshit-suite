"""An explicit, persistent one-at-a-time queue. Never auto-run a downloaded file."""

import os
import threading
import tkinter as tk
import uuid
from pathlib import Path
from queue import Empty, Queue
from tkinter import filedialog, messagebox, ttk

from desktop import label, row, table
from fetcher import reserved, staging, suggested, transfer
from kit import Panel, action, field, read, save, selection


def size(n):
    if n is None:
        return "Unknown"
    return f"{n / 1048576:.2f} MiB" if n >= 1048576 else f"{n / 1024:.1f} KiB"


class Download(Panel):
    def __init__(self, folder=None):
        super().__init__("Download", "File queue", folder)
        self.file = self.directory / "queue.json"
        self.items = read(self.file, [])
        for job in self.items:
            if job["state"] in ("Running", "Queued"):
                job["state"] = "Paused"
        self.events = Queue()
        self.current = None
        self.link = tk.StringVar()
        self.cap = tk.StringVar(value="0")
        self.speed = 0
        bar = row(self.body, pady=(0, 12))
        label(bar, "URL", bold=True).pack(side="left", padx=(0, 10))
        field(bar, self.link, grow=True).bind("<Return>", lambda _: self.add())
        action(bar, "Add to queue", self.add, True)
        controls = row(self.body, pady=(0, 16))
        action(controls, "Start queue", self.start)
        action(controls, "Resume", self.resume)
        action(controls, "Pause", self.pause)
        action(controls, "Remove", self.remove)
        action(controls, "Open folder", self.reveal)
        label(controls, "KiB/s", bold=True).pack(side="left", padx=(12, 6))
        field(controls, self.cap, 7)
        action(controls, "Set limit", self.limit)
        self.progress = ttk.Progressbar(self.body, maximum=1)
        self.progress.pack(side="bottom", fill="x", pady=(12, 0))
        self.tree = table(
            self.body,
            [
                ("File", 235),
                ("State", 112),
                ("Received", 100),
                ("Total", 93),
                ("Folder", 229),
            ],
        )
        self.tree.bind("<<TreeviewSelect>>", self.details)
        self.status.set(
            "Links and destinations are stored locally. Set the limit to 0 for unlimited speed."
        )
        self.draw()

    def details(self, _):
        item = self.selected()
        if item and not self.working:
            self.status.set(item.get("error") or item["path"])

    def selected(self):
        return next((j for j in self.items if j["id"] == selection(self.tree)), None)

    def draw(self):
        for job in self.items:
            key = job["id"]
            path = Path(job["path"])
            if not self.tree.exists(key):
                self.tree.insert("", "end", iid=key)
            self.tree.item(
                key,
                values=(
                    path.name,
                    job["state"],
                    size(job.get("done", 0)),
                    size(job.get("total")),
                    path.parent,
                ),
            )
        save(self.file, self.items)

    def add(self):
        value = self.link.get().strip()
        try:
            name = suggested(value)
        except ValueError as exc:
            self.status.set(str(exc))
            return
        target = filedialog.asksaveasfilename(
            parent=self, initialfile=name, confirmoverwrite=False
        )
        if not target:
            return
        path = Path(target)
        if (
            path.exists()
            or reserved(path)
            or ":" in path.name
            or any(Path(job["path"]) == path for job in self.items)
        ):
            self.status.set("Choose a new, unused file name.")
            return
        self.items.append(
            {"id": uuid.uuid4().hex, "url": value, "path": str(path), "state": "Queued"}
        )
        self.link.set("")
        self.draw()
        self.status.set("Queued. Press Start queue to begin.")

    def limit(self):
        try:
            value = int(self.cap.get())
            if not 0 <= value <= 10000000:
                raise ValueError
        except ValueError:
            self.status.set("Choose a non-negative integer limit in KiB/s.")
            return False
        self.speed = value * 1024
        self.status.set(f"Limit {value} KiB/s" if value else "No bandwidth limit")
        return True

    def start(self):
        if not self.limit():
            return
        for job in self.items:
            if job["state"] == "Paused":
                job["state"] = "Queued"
        self.next_job()

    def resume(self):
        job = self.selected()
        if job and job["state"] in ("Failed", "Paused", "Queued"):
            job["state"] = "Queued"
            self.next_job()

    def next_job(self):
        if self.working:
            return
        job = next((j for j in self.items if j["state"] == "Queued"), None)
        if job is None:
            self.status.set(
                "Queue idle. Select a failed row to see the error, then Resume to retry."
            )
            return
        self.current = job
        job["state"] = "Running"
        job.pop("error", None)
        self.progress.configure(value=0)
        self.draw()
        self.signal = threading.Event()

        def report(done, total, rate):
            self.events.put((job, done, total, rate))

        def failed(message):
            job["error"] = message
            self.finish("Failed")

        self.task(
            lambda: transfer(job, self.signal, lambda: self.speed, report),
            self.finish,
            "Connecting…",
            failed,
        )
        self.poll_id = self.after(110, self.tick)

    def tick(self):
        while True:
            try:
                job, done, total, rate = self.events.get_nowait()
            except Empty:
                break
            job.update(done=done, total=total)
            if job is self.current and self.working:
                self.status.set(f"{size(done)} of {size(total)}    ·    {size(rate)}/s")
                self.progress.configure(value=done / total if total else 0)
                path = Path(job["path"])
                self.tree.item(
                    job["id"],
                    values=(
                        path.name,
                        job["state"],
                        size(done),
                        size(total),
                        path.parent,
                    ),
                )
        if self.working:
            self.poll_id = self.after(110, self.tick)

    def finish(self, state):
        self.after_cancel(self.poll_id)
        self.tick()
        job = self.current
        job["state"] = state
        self.current = None
        self.draw()
        if state == "Paused":
            self.status.set("Paused. Validated partial downloads can resume.")
            return
        self.progress.configure(value=int(state == "Complete"))
        self.next_job()

    def pause(self):
        if self.working:
            self.signal.set()
            self.status.set("Pausing after the current read…")

    def remove(self):
        job = self.selected()
        if not job or job is self.current:
            return
        _, part, metadata = staging(job)
        if part.exists() and not messagebox.askyesno(
            "Remove partial file?",
            "Discard the unfinished download and its resume information?",
            parent=self,
        ):
            return
        try:
            part.unlink(missing_ok=True)
            metadata.unlink(missing_ok=True)
        except OSError as exc:
            self.status.set(str(exc))
            return
        self.items.remove(job)
        self.tree.delete(job["id"])
        self.draw()

    def reveal(self):
        if job := self.selected():
            folder = Path(job["path"]).parent
            if folder.is_dir():
                os.startfile(folder)

    def close(self):
        if self.working:
            self.pause()
            self.status.set("Pausing. Close again once the current read finishes.")
        else:
            self.destroy()


if __name__ == "__main__":
    Download().run()
