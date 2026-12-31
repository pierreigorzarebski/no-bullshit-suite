"""Local playback with native Windows audio and video output."""

import sys
import time
import tkinter as tk
from contextlib import suppress
from tkinter import filedialog, ttk

from desktop import Window, brand, button, colors, label, row, table
from drops import enable_drops
from playback import Playback, State
from playlist import AUDIO, VIDEO, Playlist, clock


class Player(Window):
    def __init__(self):
        super().__init__("Player", "Local audio and video.", 1020, 680)
        self.queue = Playlist()
        self.engine = None
        self.started = False
        self.dragging = False
        self.full = False
        self.repeat = tk.BooleanVar()
        self.loudness = tk.DoubleVar(value=75)
        self.elapsed = tk.StringVar(value="00:00  /  00:00")
        self.info = tk.StringVar(value="Drop files here or open a track.")
        self.transport = row(self.body, side="bottom", pady=(12, 0))
        for title, fn in [
            ("Previous", lambda: self.skip(-1)),
            ("Play", self.toggle),
            ("Next", lambda: self.skip(1)),
        ]:
            widget = button(self.transport, title, fn, primary=title == "Play")
            widget.pack(side="left", padx=(0, 6))
            if title == "Play":
                self.play_button = widget
                widget.configure(width=7)
        label(self.transport, textvariable=self.elapsed).pack(side="left", padx=8)
        button(self.transport, "Full screen", self.fullscreen).pack(side="right")
        ttk.Scale(
            self.transport,
            from_=0,
            to=100,
            variable=self.loudness,
            command=self.volume,
            length=round(120 * self.scale),
        ).pack(side="right", padx=10)
        label(self.transport, "Volume", color=colors.muted).pack(side="right")
        self.seekbar = ttk.Scale(self.body, from_=0, to=1)
        self.seekbar.pack(side="bottom", fill="x", pady=(12, 0))
        self.seekbar.bind("<ButtonPress-1>", self.scrub)
        self.seekbar.bind("<B1-Motion>", self.scrub)
        self.seekbar.bind("<ButtonRelease-1>", self.release)
        self.side = tk.Frame(self.body, bg=colors.canvas, width=round(298 * self.scale))
        self.side.pack(side="right", fill="y", padx=(16, 0))
        self.side.pack_propagate(False)
        header = row(self.side, pady=(0, 10))
        self.count = label(header, "Queue", 13, bold=True)
        self.count.pack(side="left")
        button(header, "Add files", self.open).pack(side="right")
        edit = row(self.side, side="bottom", pady=(9, 0))
        for title, fn in [
            ("Up", lambda: self.change(-1)),
            ("Down", lambda: self.change(1)),
            ("Remove", lambda: self.change(0)),
        ]:
            button(edit, title, fn).pack(side="left", padx=(0, 4))
        ttk.Checkbutton(self.side, variable=self.repeat, text="Repeat queue").pack(
            side="bottom", anchor="w", pady=(8, 0)
        )
        self.list = table(self.side, [("#", 46), ("Track", 226)])
        self.list.bind("<Double-1>", self.chosen)
        self.list.bind("<Return>", self.chosen)
        self.track = label(
            self.body,
            textvariable=self.info,
            anchor="w",
            bold=True,
            justify="left",
            wraplength=round(520 * self.scale),
        )
        self.track.pack(side="bottom", fill="x", pady=(10, 0))
        self.stage = tk.Frame(self.body, bg=brand.graphite)
        self.stage.pack(fill="both", expand=True)
        self.video = tk.Frame(self.stage, bg="black", bd=0)
        self.video.bind("<Configure>", self.repaint)
        self.video.bind("<Expose>", self.repaint)
        self.cover = tk.Canvas(
            self.stage, bg=brand.graphite, bd=0, highlightthickness=0
        )
        self.cover.pack(fill="both", expand=True)
        self.cover.bind("<Configure>", self.draw)
        self.cover.bind(
            "<Button-1>", lambda e: self.toggle() if self.queue.paths else self.open()
        )
        self.video.bind("<Double-1>", lambda e: self.fullscreen())
        for key, fn in [
            ("<space>", self.toggle),
            ("<Control-o>", self.open),
            ("<Left>", lambda: self.jump(-5)),
            ("<Right>", lambda: self.jump(5)),
            ("<Control-Left>", lambda: self.skip(-1)),
            ("<Control-Right>", lambda: self.skip(1)),
            ("<F11>", self.fullscreen),
            ("<Escape>", lambda: self.fullscreen() if self.full else None),
        ]:
            self.bind(key, lambda e, f=fn: self.shortcut(e, f))
        self.protocol("WM_DELETE_WINDOW", self.quit_player)
        enable_drops(self, self.add)
        self.after(125, self.poll)

    def shortcut(self, event, action):
        if event.keysym == "space" and isinstance(
            event.widget, (tk.Button, ttk.Checkbutton)
        ):
            return None
        action()
        return "break"

    def draw(self, event=None):
        pane = self.cover
        pane.delete("all")
        x, y = pane.winfo_width() / 2, pane.winfo_height() / 2 - 18
        radius = min(x, y) * 0.66
        if radius < 15:
            return
        for k in range(24):
            r = radius * (1 - k / 38)
            pane.create_oval(
                x - r,
                y - r,
                x + r,
                y + r,
                outline="#44484C" if k % 4 else "#606368",
                fill="#202225",
            )
        r = radius * 0.33
        pane.create_oval(x - r, y - r, x + r, y + r, fill=brand.signal, width=0)
        pane.create_oval(x - 5, y - 5, x + 5, y + 5, fill=brand.graphite, width=0)
        index = self.queue.current
        legend = (
            "OPEN OR DROP MEDIA"
            if index is None
            else self.queue.paths[index].suffix[1:].upper() + "   /   AUDIO"
        )
        pane.create_text(
            x,
            y + radius + 26,
            text=legend,
            font=("Segoe UI", 10, "bold"),
            fill="#E4E5E5",
        )

    def refresh(self, index=None):
        self.list.delete(*self.list.get_children())
        self.count.config(text=f"Queue  ·  {len(self.queue.paths)}")
        for i, path in enumerate(self.queue.paths):
            self.list.insert(
                "",
                "end",
                iid=str(i),
                values=("▶" if i == self.queue.current else i + 1, path.name),
            )
        if index is not None and self.queue.paths:
            key = str(min(index, len(self.queue.paths) - 1))
            self.list.selection_set(key)
            self.list.see(key)

    def selected(self):
        return int(self.list.selection()[0]) if self.list.selection() else None

    def chosen(self, event):
        if (index := self.selected()) is not None:
            self.start(index)

    def change(self, delta):
        index = self.selected()
        if index is None:
            return
        if delta:
            index = self.queue.move(index, delta)
        else:
            if self.queue.current == index:
                self.stop("Track removed.")
            self.queue.remove(index)
        self.refresh(index)

    def open(self):
        paths = filedialog.askopenfilenames(
            filetypes=[
                (
                    "Audio and video",
                    " ".join("*" + ext for ext in sorted(AUDIO | VIDEO)),
                )
            ]
        )
        if paths:
            self.add(paths)

    def add(self, paths):
        previous = len(self.queue.paths)
        skipped = self.queue.add(paths)
        self.refresh(self.queue.current)
        if len(self.queue.paths) > previous and self.queue.current is None:
            self.start(previous)
        elif skipped:
            self.info.set(f"Skipped {skipped} unsupported or missing file(s).")

    def start(self, index):
        path = self.queue.paths[index]
        self.started = False
        self.queue.current = index
        self.refresh(index)
        if self.engine:
            self.engine.close()
        self.video.pack_forget()
        self.cover.pack_forget()
        (self.cover if path.suffix.lower() in AUDIO else self.video).pack(
            fill="both", expand=True
        )
        self.draw()
        self.update_idletasks()
        try:
            if not self.engine:
                self.engine = Playback()
            self.engine.open(path, self.video.winfo_id(), self.loudness.get() / 100)
        except (OSError, ValueError) as exc:
            self.stop(str(exc))
            return
        self.deadline = time.monotonic() + 12
        self.info.set(path.name)
        self.play_button.config(text="Pause")

    def stop(self, message):
        if self.engine:
            self.engine.close()
        self.queue.current = None
        self.video.pack_forget()
        self.cover.pack(fill="both", expand=True)
        self.draw()
        self.info.set(message)
        self.elapsed.set("00:00  /  00:00")
        self.seekbar.set(0)
        self.play_button.config(text="Play")
        self.refresh()

    def skip(self, step):
        next_index = self.queue.following(step, self.repeat.get())
        if next_index is not None:
            self.start(next_index)
        elif step > 0:
            self.stop("End of queue.")
        else:
            self.jump(-1_000_000)

    def toggle(self):
        if not self.queue.paths:
            self.open()
        elif self.queue.current is None:
            self.start(self.selected() or 0)
        elif self.started:
            try:
                if self.engine.state() == State.PLAYING:
                    self.engine.pause()
                else:
                    self.engine.play()
            except OSError as exc:
                self.info.set(str(exc))

    def scrub(self, e):
        self.dragging = True
        self.seekbar.set(
            float(self.seekbar["to"])
            * max(0, min(1, e.x / max(1, self.seekbar.winfo_width())))
        )
        return "break"

    def release(self, e):
        self.scrub(e)
        self.dragging = False
        self.seek(self.seekbar.get())
        return "break"

    def seek(self, seconds):
        if self.queue.current is not None and self.started:
            with suppress(OSError):
                self.engine.seek(min(seconds, max(0, self.engine.duration - 0.05)))

    def jump(self, delta):
        self.seek(self.seekbar.get() + delta)

    def volume(self, value):
        if self.engine and self.engine.ref:
            with suppress(OSError):
                self.engine.volume(float(value) / 100)

    def repaint(self, event):
        if self.engine and self.engine.ref:
            with suppress(OSError):
                self.engine.repaint()

    def fullscreen(self):
        self.full = not self.full
        self.attributes("-fullscreen", self.full)
        if self.full:
            self.side.pack_forget()
        else:
            self.side.pack(side="right", fill="y", padx=(16, 0), before=self.stage)

    def poll(self):
        if self.queue.current is not None:
            try:
                state = self.engine.state()
                if state in (State.PLAYING, State.PAUSED):
                    self.started = True
                    self.play_button.configure(
                        text="Pause" if state == State.PLAYING else "Play"
                    )
                    duration = self.engine.duration
                    position = self.engine.position
                    self.seekbar.configure(to=max(0.001, duration))
                    if not self.dragging:
                        self.seekbar.set(position)
                    self.elapsed.set(f"{clock(position)}  /  {clock(duration)}")
                elif state == State.STOPPED and self.started:
                    self.skip(1)
                elif not self.started and time.monotonic() > self.deadline:
                    self.stop(
                        "Windows could not play this file. Check its format and codecs."
                    )
            except OSError as exc:
                if time.monotonic() > self.deadline:
                    self.stop(str(exc))
        self.after(140, self.poll)

    def quit_player(self):
        if self.engine:
            self.engine.dispose()
        self.destroy()


if __name__ == "__main__":
    player = Player()
    if sys.argv[1:] and "--smoke-test" not in sys.argv:
        player.after(150, player.add, sys.argv[1:])
    player.run()
