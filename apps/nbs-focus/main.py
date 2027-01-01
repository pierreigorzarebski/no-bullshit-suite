"""An opt-in interruption for selected distractions. Escape is always available."""

import tkinter as tk
from datetime import datetime, timedelta
from tkinter import ttk

from blocks import active, rule
from desktop import colors, label, row
from foreground import names, process, user
from kit import Panel, action, card, field, read, save


class Focus(Panel):
    def __init__(self, folder=None):
        super().__init__("Focus", "Work blocks", folder, 980, 715)
        self.file = self.directory / "schedule.json"
        config = read(self.file, {})
        self.block = config.get("block")
        self.skipped = config.get("skipped")
        self.manual = None
        self.stop = None
        self.popup = None
        self.snooze = datetime.min
        self.clock = tk.StringVar(value=(self.block or {}).get("start", "09:00"))
        self.length = tk.StringVar(value=str((self.block or {}).get("minutes", 45)))
        self.targets = tk.StringVar(value=config.get("targets", ""))
        self.days = []
        self.current = tk.StringVar(value="Ready")
        self.count = tk.StringVar(value="00:00")
        lower = card(self.body, side="bottom", fill="x", pady=(0, 0))
        label(lower, "Schedule", 14, bold=True).pack(anchor="w")
        line = row(lower, pady=(12, 8))
        label(line, "At", bold=True).pack(side="left", padx=(0, 10))
        field(line, self.clock, 6)
        for i, name in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")):
            var = tk.BooleanVar(value=i in (self.block or {}).get("days", range(5)))
            self.days.append(var)
            ttk.Checkbutton(line, text=name, variable=var).pack(side="left", padx=4)
        line = row(lower, pady=(6, 12))
        action(line, "Save schedule", self.schedule, True)
        action(line, "Disable", self.disable)
        self.plan = label(line, color=colors.muted)
        self.plan.pack(side="left", padx=10)
        label(
            lower,
            "Apps to interrupt   ·   Optional, comma-separated names such as game.exe",
            color=colors.muted,
        ).pack(anchor="w", pady=(4, 6))
        field(row(lower), self.targets, 30, True)
        face = card(self.body, fill="both", expand=True, pady=(0, 12))
        inside = tk.Frame(face, bg=colors.surface)
        inside.pack(expand=True)
        label(inside, textvariable=self.current, color=colors.muted, bold=True).pack()
        label(inside, textvariable=self.count, size=43, bold=True).pack(pady=(0, 10))
        controls = row(inside)
        field(controls, self.length, 5)
        label(controls, "minutes").pack(side="left", padx=(0, 18))
        action(controls, "Start now", self.start, True)
        action(controls, "End block   Esc", self.end)
        self.bind("<Escape>", lambda _: self.end())
        self.describe()
        self.status.set(
            "Keep Focus open for scheduled blocks. App reminders never close your programs."
        )
        self.tick()

    def describe(self):
        text = "No schedule"
        if self.block:
            text = f"{self.block['start']}   ·   {self.block['minutes']} minutes   ·   {len(self.block['days'])} days per week"
        self.plan.configure(text=text)

    def store(self):
        try:
            save(
                self.file,
                {
                    "block": self.block,
                    "targets": self.targets.get(),
                    "skipped": self.skipped,
                },
            )
        except OSError as exc:
            self.status.set(str(exc))
        self.describe()

    def schedule(self):
        try:
            self.block = rule(
                self.clock.get(),
                self.length.get(),
                [i for i, v in enumerate(self.days) if v.get()],
            )
        except ValueError:
            self.status.set("Use HH:MM, 1–720 minutes and at least one weekday.")
            return
        self.skipped = None
        self.status.set("Schedule saved. It runs only while this panel is open in NBS.")
        self.store()

    def disable(self):
        self.block = None
        self.skipped = None
        self.store()
        self.status.set("Schedule disabled.")

    def start(self):
        try:
            minutes = rule("00:00", self.length.get(), [0])["minutes"]
        except ValueError:
            self.status.set("Choose between 1 and 720 minutes.")
            return
        self.manual = datetime.now() + timedelta(minutes=minutes)
        self.snooze = datetime.min
        self.status.set("Block started. Press Esc here to finish early.")

    def end(self):
        self.manual = None
        if slot := active(self.block, datetime.now()):
            self.skipped = slot[0].isoformat()
            self.store()
        self.dismiss()
        self.status.set("Block ended. Future days keep their schedule.")

    def dismiss(self):
        if self.popup:
            self.popup.destroy()
            self.popup = None

    def later(self):
        self.snooze = datetime.now() + timedelta(minutes=5)
        self.dismiss()

    def remind(self, app):
        self.popup = tk.Toplevel(self)
        self.popup.title("NBS Focus")
        self.popup.attributes("-topmost", True)
        self.popup.protocol("WM_DELETE_WINDOW", self.later)
        self.popup.bind("<Escape>", lambda _: self.end())
        box = card(self.popup, fill="both", expand=True)
        label(box, "Focus in progress", 15, bold=True).pack(anchor="w")
        label(box, f"Take a break from {app}?", color=colors.muted).pack(
            anchor="w", pady=(4, 14)
        )
        line = row(box)
        action(line, "Back to work", self.dismiss, True)
        action(line, "Allow 5 min", self.later)
        action(line, "End block   Esc", self.end)

    def tick(self):
        now = datetime.now()
        slot = active(self.block, now)
        until = slot[1] if slot and self.skipped != slot[0].isoformat() else None
        if self.manual and self.manual <= now:
            self.manual = None
        stop = self.manual or until
        if stop != self.stop:
            self.title("FOCUS · NBS Focus" if stop else "NBS Focus")
            self.stop = stop
        if stop:
            seconds = max(0, int((stop - now).total_seconds() + 0.99))
            self.count.set(f"{seconds // 60:02d}:{seconds % 60:02d}")
            self.current.set("Focused until " + stop.strftime("%H:%M"))
            targets = names(self.targets.get())
            if targets and not self.popup and now >= self.snooze:
                owner = process(user.GetForegroundWindow())
                if owner in targets:
                    self.remind(owner)
        else:
            self.dismiss()
            self.current.set("Ready")
            self.count.set("00:00")
        self.after(500, self.tick)


if __name__ == "__main__":
    Focus().run()
