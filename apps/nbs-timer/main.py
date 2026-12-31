"""Independent countdown, stopwatch and focus clocks in a single window."""

import time
import tkinter as tk
from tkinter import messagebox, ttk

from desktop import Window, brand, button, colors, entry, label, row, table
from timing import Clock, display, duration, focus_plan

COUNT, WATCH, FOCUS = "Countdown", "Stopwatch", "Focus"


class Timer(Window):
    def __init__(self):
        super().__init__("Timer", "Time and focus", 760, 525)
        self.mode = COUNT
        self.clocks = {COUNT: Clock(300), WATCH: Clock(), FOCUS: Clock(1500)}
        self.inputs = {
            COUNT: [tk.StringVar(value="05:00")],
            FOCUS: [tk.StringVar(value=v) for v in ("25:00", "05:00", "4")],
        }
        self.plan = []
        self.phase = 0
        self.sound = tk.BooleanVar(value=True)
        self.banner = tk.StringVar(value="Space to start or pause")
        self.bind("<space>", self.space)
        self.bind("<<AppearanceChanged>>", lambda _: self.draw_scale())
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.show(COUNT)
        self.tick()

    def close(self):
        if any(c.running for c in self.clocks.values()) and not messagebox.askyesno(
            "Stop active timers",
            "Closing Timer will stop all active clocks. Close anyway?",
        ):
            return
        self.destroy()

    def show(self, mode):
        self.mode = mode
        self.scale_key = None
        for child in self.body.winfo_children():
            child.destroy()
        nav = row(self.body, pady=(0, 16))
        for name in self.clocks:
            if name == mode:
                label(nav, name, 12, bold=True).pack(side="left", padx=(8, 18))
            else:
                button(nav, name, lambda n=name: self.show(n)).pack(
                    side="left", padx=(0, 8)
                )
        ttk.Checkbutton(nav, text="Sound", variable=self.sound).pack(side="right")
        face = row(self.body, colors.surface, pady=(0, 16))
        self.caption = label(face, bold=True, color=colors.muted)
        self.caption.pack(pady=(18, 2))
        self.readout = label(face)
        self.readout.configure(font=("Consolas", 49, "bold"))
        self.readout.pack()
        self.scale_bar = tk.Canvas(
            face, bg=colors.surface, height=24, highlightthickness=0
        )
        self.scale_bar.pack(fill="x", padx=28, pady=(4, 18))
        self.scale_bar.bind("<Configure>", lambda _: self.draw_scale())
        actions = row(self.body, side="bottom", pady=(14, 0))
        self.primary = button(actions, "Start", self.toggle, primary=True)
        self.primary.pack(side="right")
        button(actions, "Reset", self.reset).pack(side="right", padx=8)
        label(
            actions,
            textvariable=self.banner,
            color=colors.muted,
            anchor="w",
            wraplength=310,
        ).pack(side="left")
        if mode == WATCH:
            self.lap_btn = button(actions, "Lap", self.lap)
            self.lap_btn.pack(side="right")
            self.listing = table(
                self.body, [("Lap", 90), ("Split", 240), ("Elapsed", 240)], height=3
            )
            for i in range(len(self.clocks[WATCH].laps)):
                self.draw_lap(i)
        else:
            fields = row(self.body)
            self.edits = []
            for title, var in zip(
                ["Duration"] if mode == COUNT else ["Focus", "Break", "Rounds"],
                self.inputs[mode],
            ):
                label(fields, title, bold=True).pack(side="left", padx=(0, 8))
                box = entry(fields, var, 10 if title != "Rounds" else 4)
                box.pack(side="left", ipady=6, padx=(0, 18))
                box.bind("<Return>", lambda _: self.toggle())
                self.edits.append(box)
            if mode == COUNT:
                self.presets = []
                for minutes in (1, 5, 10, 15, 30):
                    preset = button(
                        fields, f"{minutes}m", lambda n=minutes: self.preset(n)
                    )
                    preset.pack(side="left", padx=2)
                    self.presets.append(preset)
            label(
                self.body,
                "Use MM:SS or HH:MM:SS. "
                + (
                    "Start each phase when you’re ready."
                    if mode == FOCUS
                    else "Reset to adjust the duration."
                ),
                color=colors.muted,
            ).pack(anchor="w", pady=12)
        self.sync()

    def preset(self, minutes):
        self.inputs[COUNT][0].set(f"{minutes:02}:00")
        self.reset()

    def reset(self):
        mode = self.mode
        if mode == FOCUS:
            self.plan = []
            self.phase = 0
        if mode == WATCH:
            self.listing.delete(*self.listing.get_children())
        try:
            limit = None if mode == WATCH else duration(self.inputs[mode][0].get())
        except ValueError:
            limit = 0
        self.clocks[mode] = Clock(limit)
        self.title("NBS Timer")
        self.banner.set("Space to start or pause")
        self.sync()

    def space(self, event):
        if event.widget.winfo_class() in ("Tk", "Treeview", "Canvas"):
            self.toggle()
            return "break"

    def toggle(self):
        mode = self.mode
        clock = self.clocks[mode]
        try:
            if mode == FOCUS and clock.finished and self.phase + 1 < len(self.plan):
                self.phase += 1
                clock = self.clocks[mode] = Clock(self.plan[self.phase][1])
            elif (
                not clock.running
                and (clock.bank == 0 or clock.finished)
                and mode != WATCH
            ):
                args = [var.get() for var in self.inputs[mode]]
                if mode == FOCUS:
                    self.plan = focus_plan(*args)
                    self.phase = 0
                clock = self.clocks[mode] = Clock(duration(args[0]))
        except ValueError as exc:
            self.banner.set(str(exc))
            return
        self.banner.set("Space to start or pause")
        self.title("NBS Timer")
        self.focus_set()
        now = time.monotonic()
        if not clock.expire(now):
            clock.toggle(now)
        self.sync()

    def draw_lap(self, index):
        laps = self.clocks[WATCH].laps
        split = laps[index] - (laps[index - 1] if index else 0)
        self.listing.insert(
            "", 0, values=(index + 1, display(split, True), display(laps[index], True))
        )

    def lap(self):
        if self.clocks[WATCH].running:
            self.clocks[WATCH].lap(time.monotonic())
            self.draw_lap(len(self.clocks[WATCH].laps) - 1)

    def sync(self):
        c = self.clocks[self.mode]
        caption = (
            self.plan[self.phase][0] if self.mode == FOCUS and self.plan else self.mode
        )
        state = (
            "Finished"
            if c.finished
            else "Running"
            if c.running
            else "Paused"
            if c.bank
            else "Ready"
        )
        self.caption.configure(text=f"{caption}   /   {state}")
        action = "Pause" if c.running else "Continue" if c.bank else "Start"
        if c.finished:
            action = "Start again"
            if self.mode == FOCUS and self.phase + 1 < len(self.plan):
                action = "Start break" if self.phase % 2 == 0 else "Start focus"
        self.primary.configure(text=action)
        if self.mode == WATCH:
            self.lap_btn.configure(state="normal" if c.running else "disabled")
        else:
            for control in self.edits + (self.presets if self.mode == COUNT else []):
                control.configure(state="disabled" if c.running or c.bank else "normal")
        self.draw_scale()

    def draw_scale(self):
        now = time.monotonic()
        c = self.clocks[self.mode]
        elapsed = c.elapsed(now)
        remaining = elapsed if c.limit is None else c.limit - elapsed
        if not c.running and c.bank == 0 and self.mode != WATCH:
            try:
                remaining = duration(self.inputs[self.mode][0].get())
            except ValueError:
                remaining = 0
        self.readout.configure(text=display(remaining, self.mode == WATCH))
        progress = elapsed / c.limit if c.limit else (elapsed % 60) / 60
        bar = self.scale_bar
        width = bar.winfo_width()
        # Redraw the ruler only after a resize or palette change.
        key = (width, colors.canvas)
        if self.scale_key == key:
            bar.coords(self.fill, 0, 0, progress * width, 6)
            return
        self.scale_key = key
        bar.delete("all")
        bar.create_rectangle(0, 0, width, 6, fill=colors.control, outline="")
        self.fill = bar.create_rectangle(
            0, 0, progress * width, 6, fill=brand.signal, outline=""
        )
        for i in range(61):
            x = round((width - 1) * i / 60)
            bar.create_line(
                x,
                10,
                x,
                23 if i % 5 == 0 else 16,
                fill=colors.muted if i % 5 == 0 else colors.border,
            )

    def tick(self):
        now = time.monotonic()
        for mode, clock in self.clocks.items():
            if clock.expire(now):
                if self.sound.get():
                    self.bell()
                title = self.plan[self.phase][0] if mode == FOCUS else mode
                self.banner.set(f"{title} finished.")
                self.title(f"{title} finished · NBS Timer")
                if mode == self.mode:
                    self.sync()
        self.draw_scale()
        self.after(
            40 if self.mode == WATCH and self.clocks[WATCH].running else 200, self.tick
        )


if __name__ == "__main__":
    Timer().run()
