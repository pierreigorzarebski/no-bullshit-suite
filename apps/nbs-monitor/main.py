"""Inspect a two-minute moving window. Samples never leave memory."""

import os
import tkinter as tk
from collections import deque

from desktop import colors, label, row, table
from kit import Panel, action, choice, field, selection
from metrics import Trend, size
from resources_local import compare, measure


class Monitor(Panel):
    def __init__(self, folder=None):
        super().__init__("Monitor", "Local resource history", folder, 1030, 720)
        self.paused = False
        self.previous = None
        self.samples = deque(maxlen=60)
        self.query = tk.StringVar()
        self.order = tk.StringVar(value="Memory")
        charts = row(self.body, pady=(0, 12))
        self.charts = []
        for i, name in enumerate(("CPU", "Memory", "Disk I/O")):
            chart = Trend(charts, name)
            charts.columnconfigure(i, weight=1, uniform="charts")
            chart.grid(row=0, column=i, sticky="ew", padx=(10 if i else 0, 0))
            self.charts.append(chart)
        options = row(self.body, pady=(0, 12))
        label(options, "Processes", 14, bold=True).pack(side="left", padx=(0, 14))
        field(options, self.query, 16, True)
        picker = choice(options, self.order, ["Memory", "CPU", "Name", "PID"], 10)
        picker.bind("<<ComboboxSelected>>", lambda _: self.render())
        self.toggle = action(options, "Pause", self.pause)
        self.detail = tk.StringVar(
            value="Select a process for its recent CPU and memory peaks."
        )
        label(self.body, textvariable=self.detail, color=colors.muted).pack(
            side="bottom", anchor="w", pady=(12, 0)
        )
        self.listing = table(
            self.body,
            [("Process", 310), ("PID", 75), ("CPU", 100), ("Memory", 132)],
            height=5,
        )
        self.listing.bind("<<TreeviewSelect>>", lambda _: self.describe())
        self.query.trace_add("write", self.render)
        self.after(40, self.tick)

    def pause(self):
        self.paused = not self.paused
        self.previous = None
        self.toggle.configure(text="Resume" if self.paused else "Pause")
        self.status.set("Paused" if self.paused else "Resuming…")

    def tick(self):
        if not self.paused and not self.working:
            self.task(measure, self.ready, "")
        self.after(2000, self.tick)

    def ready(self, data):
        if self.paused:
            return
        self.samples.append(compare(data, self.previous, os.cpu_count() or 1))
        self.previous = data
        for n, chart in enumerate(self.charts):
            value = self.samples[-1][n]
            chart.update_value(
                [s[n] for s in self.samples],
                f"{value:.1f}%" if n < 2 else f"{size(value)}/s",
                100 if n < 2 else None,
            )
        self.render()

    def render(self, *_):
        if not self.samples:
            return
        records = self.samples[-1][3]
        column = ["Name", "PID", "CPU", "Memory"].index(self.order.get())
        keys = sorted(records, key=lambda k: records[k][column], reverse=column > 1)
        query = self.query.get().strip().casefold()
        old = set(self.listing.get_children())
        index = 0
        for key in keys:
            name, pid, cpu, rss = records[key]
            if query not in f"{name} {pid}".casefold():
                continue
            values = (name, pid, f"{cpu:.1f}%", size(rss))
            if key in old:
                old.remove(key)
                self.listing.item(key, values=values)
                self.listing.move(key, "", index)
            else:
                self.listing.insert("", index, iid=key, values=values)
            index += 1
        self.listing.delete(*old)
        self.describe()
        self.status.set(
            f"{index} processes   ·   {len(self.samples)} of 60 samples   ·   {'Paused' if self.paused else 'Every 2 seconds'}"
        )

    def describe(self):
        key = selection(self.listing)
        samples = [s[3][key] for s in self.samples if key in s[3]]
        if not samples:
            self.detail.set("Select a process for its recent CPU and memory peaks.")
            return
        self.detail.set(
            f"{samples[-1][0]}   ·   Peak CPU {max(s[2] for s in samples):.1f}%   ·   Peak memory {size(max(s[3] for s in samples))}   ·   {len(samples)} samples"
        )


if __name__ == "__main__":
    Monitor().run()
