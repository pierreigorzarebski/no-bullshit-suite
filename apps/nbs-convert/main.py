import logging
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

from desktop import Window, button, colors, entry, label, row, table
from drops import enable_drops
from engine import with_engine
from transcode import FORMATS, MEDIA, Cancelled, convert


class Convert(Window):
    def __init__(self):
        super().__init__("Convert", "Local audio and video conversion.", 940, 640)
        self.files = []
        self.active = False
        self.cancel = threading.Event()
        self.status = tk.StringVar(
            value="Drop files from Explorer or choose Add files. Originals stay untouched."
        )
        self.format = tk.StringVar(value=next(iter(FORMATS)))
        self.to = tk.StringVar()
        self.controls = []
        bar = row(self.body, pady=(0, 12))
        for title, fn in [
            ("Add files", self.open),
            ("Remove", self.remove),
            ("Clear", self.clear),
        ]:
            control = button(bar, title, fn)
            control.pack(side="left", padx=(0, 6))
            self.controls.append(control)
        self.combo = ttk.Combobox(
            bar,
            state="readonly",
            textvariable=self.format,
            values=list(FORMATS),
            width=24,
        )
        self.combo.pack(side="right")
        label(bar, "Convert to", bold=True).pack(side="right", padx=12)
        destination = row(self.body, pady=(0, 15))
        label(destination, "Output folder", bold=True).pack(side="left")
        browse = button(destination, "Browse", self.browse)
        browse.pack(side="right")
        field = entry(destination, self.to)
        field.pack(side="left", fill="x", expand=True, ipady=6, padx=12)
        self.controls.extend([browse, field])
        bottom = row(self.body, side="bottom", pady=(12, 0))
        start = button(bottom, "Convert all", self.start, primary=True)
        start.pack(side="right")
        self.controls.append(start)
        self.stop = button(bottom, "Cancel", self.cancel.set)
        self.stop.pack(side="right", padx=6)
        self.stop.config(state="disabled")
        label(
            bottom, text="Blank folder saves beside each original.", color=colors.muted
        ).pack(side="left")
        label(
            self.body,
            textvariable=self.status,
            justify="left",
            anchor="w",
            wraplength=int(740 * self.scale),
            color=colors.muted,
        ).pack(side="bottom", fill="x", pady=(10, 0))
        self.progress = ttk.Progressbar(self.body, maximum=100)
        self.progress.pack(side="bottom", fill="x", pady=(14, 0))
        self.list = table(
            self.body, [("Source", 260), ("Size", 105), ("State", 130), ("Result", 295)]
        )
        self.list.bind("<<TreeviewSelect>>", self.details)
        self.bind("<Control-o>", lambda e: self.open())
        self.protocol("WM_DELETE_WINDOW", self.close)
        enable_drops(self, self.add)

    def open(self):
        if not self.active:
            self.add(
                filedialog.askopenfilenames(
                    filetypes=[
                        (
                            "Audio and video",
                            " ".join("*" + ext for ext in sorted(MEDIA)),
                        )
                    ]
                )
            )

    def browse(self):
        if directory := filedialog.askdirectory(mustexist=True):
            self.to.set(directory)

    def add(self, files):
        if self.active or not files:
            return
        skipped = 0
        for file in files:
            path = Path(file).resolve()
            if (
                not path.is_file()
                or path.suffix.lower() not in MEDIA
                or path in self.files
            ):
                skipped += 1
                continue
            try:
                size = path.stat().st_size
            except OSError:
                skipped += 1
                continue
            self.files.append(path)
            self.list.insert(
                "",
                "end",
                iid=str(len(self.files) - 1),
                values=(path.name, f"{size / 1048576:.1f} MiB", "Ready", ""),
            )
        self.status.set(
            f"{len(self.files)} file(s) in queue   ·   {skipped} duplicate or unsupported"
        )

    def details(self, event):
        if not self.active and self.list.selection():
            key = self.list.selection()[0]
            self.status.set(self.list.set(key, "Result") or str(self.files[int(key)]))

    def clear(self):
        self.list.delete(*self.list.get_children())
        self.files.clear()
        self.progress.configure(value=0)
        self.status.set("Drop files or choose Add files.")

    def remove(self):
        if self.list.selection():
            files = self.files.copy()
            files.pop(int(self.list.selection()[0]))
            self.clear()
            self.add(files)

    def busy(self, flag):
        self.active = flag
        for control in self.controls:
            control.config(state="disabled" if flag else "normal")
        self.combo.configure(state="disabled" if flag else "readonly")
        self.stop.configure(state="disabled")

    def start(self):
        if not self.files:
            self.status.set("Choose at least one file.")
            return
        if self.to.get() and not Path(self.to.get()).is_dir():
            self.status.set("Choose an existing output folder.")
            return
        with_engine(self, self.begin)

    def begin(self, engine):
        directory = Path(self.to.get()).resolve() if self.to.get() else None
        target = FORMATS[self.format.get()]
        self.cancel.clear()
        self.busy(True)
        self.stop.config(state="normal")
        self.progress.configure(value=0)
        for key in self.list.get_children():
            self.list.set(key, "State", "Queued")
            self.list.set(key, "Result", "")

        def work():
            success = 0
            try:
                for i, source in enumerate(self.files):
                    if self.cancel.is_set():
                        break
                    self.after(0, self.report, i, 0)
                    try:
                        result = convert(
                            engine,
                            source,
                            target,
                            directory or source.parent,
                            self.cancel,
                            lambda percent, index=i: self.after(
                                0, self.report, index, percent
                            ),
                        )
                    except Cancelled:
                        self.after(0, self.outcome, i, "Cancelled", "")
                        break
                    except (OSError, ValueError) as exc:
                        self.after(0, self.outcome, i, "Failed", str(exc))
                    else:
                        success += 1
                        self.after(0, self.outcome, i, "Saved", str(result))
            except Exception:
                logging.getLogger(__name__).exception("Conversion interrupted")
                self.cancel.set()
            finally:
                self.after(0, self.finish, success)

        threading.Thread(target=work, daemon=True).start()

    def report(self, index, percent):
        self.list.set(str(index), "State", f"{percent}%")
        self.status.set(
            f"Converting {index + 1} of {len(self.files)}   ·   {self.files[index].name}"
        )
        self.progress.configure(value=(100 * index + percent) / len(self.files))

    def outcome(self, index, state, output):
        self.list.set(str(index), "State", state)
        self.list.set(str(index), "Result", output)

    def finish(self, success):
        self.busy(False)
        if not self.cancel.is_set():
            self.progress.configure(value=100)
        for key in self.list.get_children():
            if self.list.set(key, "State") == "Queued":
                self.list.set(key, "State", "Skipped")
        state = "Cancelled" if self.cancel.is_set() else "Finished"
        self.status.set(
            f"{state}   ·   Saved {success} of {len(self.files)}   ·   Select a row for details."
        )

    def close(self):
        if self.active:
            self.cancel.set()
            self.status.set("Waiting for the current operation to stop…")
        else:
            self.destroy()


if __name__ == "__main__":
    app = Convert()
    if "--smoke-test" not in sys.argv:
        app.add(sys.argv[1:])
    app.run()
