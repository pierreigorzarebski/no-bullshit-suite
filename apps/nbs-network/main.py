"""Live throughput and per-app history with Windows-owned connection controls."""

import os
import time
import tkinter as tk
from collections import deque

import psutil

from desktop import colors, label, row, table
from kit import Panel, action, choice, field
from metrics import Trend, rate, size
from usage import usage


class Network(Panel):
    def __init__(self, folder=None):
        super().__init__("Network", "Data usage", folder, 1030, 720)
        self.records = []
        self.history = deque(maxlen=60)
        self.previous = None
        self.days = tk.StringVar(value="1 day")
        self.query = tk.StringVar()
        charts = row(self.body, pady=(0, 16))
        self.charts = []
        for i, name in enumerate(
            ("Receiving   ·   All adapters", "Sending   ·   All adapters")
        ):
            chart = Trend(charts, name)
            charts.columnconfigure(i, weight=1, uniform="charts")
            chart.grid(row=0, column=i, sticky="ew", padx=(10 if i else 0, 0))
            self.charts.append(chart)
        bar = row(self.body, pady=(0, 12))
        label(bar, "Active profile", 13, bold=True).pack(side="left", padx=(0, 12))
        field(bar, self.query, 16, True)
        picker = choice(bar, self.days, ["1 day", "7 days", "30 days"], 10)
        picker.bind("<<ComboboxSelected>>", lambda _: self.reload())
        action(bar, "Read usage", self.reload, True)
        controls = row(self.body, side="bottom", pady=(12, 0))
        label(controls, "Windows controls", color=colors.muted).pack(
            side="left", padx=(0, 10)
        )
        for caption, uri in (
            ("Wi-Fi", "wifi"),
            ("Ethernet", "ethernet"),
            ("VPN", "vpn"),
            ("Airplane mode", "airplanemode"),
            ("Adapters", "advancedsettings"),
        ):
            action(controls, caption, lambda key=uri: self.settings(key))
        self.listing = table(
            self.body,
            [("App or service", 330), ("Received", 130), ("Sent", 130), ("Total", 130)],
            height=5,
        )
        self.query.trace_add("write", self.render)
        self.status.set(
            "Read usage to request per-app totals from Windows. Live rates include every adapter."
        )
        self.tick()

    def tick(self):
        try:
            counters = psutil.net_io_counters()
            if counters:
                now = time.monotonic()
                sample = (now, counters.bytes_recv, counters.bytes_sent)
                prev = self.previous or sample
                speeds = tuple(rate(sample[i], prev[i], now - prev[0]) for i in (1, 2))
                self.history.append(speeds)
                self.previous = sample
                for i, chart in enumerate(self.charts):
                    chart.update_value(
                        [s[i] for s in self.history], size(speeds[i]) + "/s"
                    )
        except OSError:
            self.previous = None
        self.after(1000, self.tick)

    def settings(self, key):
        try:
            os.startfile("ms-settings:network-" + key)
        except OSError as exc:
            self.status.set(str(exc))

    def reload(self):
        if self.working:
            return
        days = self.days.get()
        self.records = []
        self.render()

        def ready(records):
            if days != self.days.get():
                self.reload()
                return
            self.records = records
            self.render()

        self.task(
            lambda: usage(int(days.split()[0])),
            ready,
            "Asking Windows for local usage…",
            lambda _: self.status.set(
                "Windows didn’t return app usage. Check your connection or open Adapters → Data usage."
            ),
        )

    def render(self, *_):
        self.listing.delete(*self.listing.get_children())
        total = 0
        count = 0
        for name, down, up, amount in self.records:
            if self.query.get().strip().casefold() in name.casefold():
                self.listing.insert(
                    "", "end", values=(name, size(down), size(up), size(amount))
                )
                count += 1
                total += amount
        self.status.set(
            f"{count} entries   ·   {size(total)} attributed by Windows   ·   Some traffic may be unassigned."
            if self.records
            else "No per-app data for this interval. Use Read usage to refresh."
        )


if __name__ == "__main__":
    Network().run()
