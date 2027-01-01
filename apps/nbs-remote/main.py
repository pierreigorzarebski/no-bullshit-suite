"""NBS Remote. One visible presenter, one helper and no remote input."""

import threading
import time
import tkinter as tk
from queue import Empty, Queue
from tkinter import ttk

from desktop import Window, brand, button, colors, data_directory, entry, label, row
from display import MUTED, PANEL, Display, Strip
from guidance import Tip, hint, position
from lan import endpoint, interfaces
from pairing import Session
from screen import select, user
from source import Source
from stream import PRESETS, SERVICE, Stream, resize


class Remote(Window):
    def __init__(self, folder=None):
        super().__init__("Remote", "Attended help", 1080, 728)
        self.folder = folder or data_directory("Remote")
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.session = self.stream = self.source = None
        self.strip = self.full = self.preview_queue = None
        self.tip = None
        self.minimized = False
        self.sending = True
        self.hosts = interfaces()
        self.host = tk.StringVar(value=self.hosts[0])
        self.address = tk.StringVar()
        self.quality = tk.StringVar(value="Balanced")
        self.status = tk.StringVar()
        self.metrics = tk.StringVar()
        self.phase = "idle"

        mode = row(self.body, pady=(0, 14))
        self.share_tab = button(mode, "Get help", lambda: self.reset(True))
        self.view_tab = button(mode, "Give help", lambda: self.reset(False))
        self.share_tab.pack(side="left", padx=(0, 6))
        self.view_tab.pack(side="left")
        for tab in (self.share_tab, self.view_tab):
            tab.unbind("<Enter>")
            tab.unbind("<Leave>")
        self.state_label = label(mode, bold=True, color=colors.muted)
        self.state_label.pack(side="right", padx=4)
        foot = row(self.body, side="bottom", pady=(12, 0))
        label(
            foot,
            textvariable=self.status,
            anchor="w",
            justify="left",
            wraplength=int(850 * self.scale),
            color=colors.muted,
        ).pack(fill="x")

        self.guide = tk.Frame(self.body, bg=colors.canvas)
        self.message = tk.StringVar()
        guide_entry = entry(self.guide, self.message)
        guide_entry.pack(side="left", expand=True, fill="x", ipady=6, padx=(0, 8))
        guide_entry.bind("<Return>", lambda _: self.suggest())
        button(self.guide, "Send hint", self.suggest).pack(side="right")
        self.sidebar = tk.Frame(
            self.body, bg=colors.surface, width=int(322 * self.scale)
        )
        self.sidebar.pack_propagate(False)
        self.helper_bar = tk.Frame(mode, bg=colors.canvas)
        button(self.helper_bar, "Full screen", self.fullscreen).pack(
            side="left", padx=(0, 8)
        )
        button(self.helper_bar, "Disconnect", self.stop, primary=True).pack(side="left")
        self.stage = tk.Frame(self.body, bg=PANEL)
        head = row(self.stage, padx=16, pady=11)
        self.heading = label(head, bold=True, color=brand.header_text)
        self.heading.pack(side="left")
        label(head, textvariable=self.metrics, size=9, color=MUTED).pack(side="right")
        self.screen = Display(self.stage, self.scale)
        self.screen.pack(fill="both", expand=True)
        self.screen.bind("<Button-1>", self.point)
        self.screen.bind("<Unmap>", lambda _: self.exit_full())
        self.bind("<F11>", lambda _: self.fullscreen())
        self.bind("<Escape>", lambda _: self.exit_full())
        self.bind("<<AppearanceChanged>>", lambda _: self.paint_tabs())
        self.reset(True)
        self.stage.pack(fill="both", expand=True)

    def paint_tabs(self):
        for tab, active in [
            (self.share_tab, self.sending),
            (self.view_tab, not self.sending),
        ]:
            tab.configure(
                state="disabled" if active or self.phase != "idle" else "normal",
                disabledforeground=brand.graphite if active else colors.muted,
                bg=brand.signal if active else colors.control,
            )

    def controls(self, phase, title, caption):
        self.phase = phase
        self.paint_tabs()
        self.state_label.configure(
            text=caption, fg=colors.positive if phase == "live" else colors.muted
        )
        for child in self.sidebar.winfo_children():
            child.destroy()
        self.panel = tk.Frame(self.sidebar, bg=colors.surface, padx=18, pady=16)
        self.panel.pack(fill="both", expand=True)
        label(self.panel, title, 15, bold=True).pack(anchor="w", pady=(0, 10))

    def note(self, text):
        label(
            self.panel,
            text,
            color=colors.muted,
            anchor="w",
            justify="left",
            wraplength=int(275 * self.scale),
        ).pack(fill="x", pady=(0, 12))

    def action(self, text, command, primary=False):
        item = button(self.panel, text, command, primary=primary)
        item.pack(fill="x", pady=(0, 7))
        return item

    def choice(self, title, variable, values):
        label(self.panel, title, bold=True).pack(anchor="w", pady=(5, 4))
        ttk.Combobox(
            self.panel, state="readonly", textvariable=variable, values=values
        ).pack(fill="x", ipady=4, pady=(0, 10))

    def reset(self, sending):
        self.exit_full()
        self.helper_bar.pack_forget()
        self.guide.pack_forget()
        self.message.set("")
        self.clear_tip()
        self.sending = sending
        self.source = None
        self.metrics.set("")
        self.sidebar.pack(
            side="left",
            fill="y",
            padx=(0, 14),
            before=self.stage if self.stage.winfo_manager() else None,
        )
        if sending:
            self.controls("idle", "Choose a source", "Local only")
            self.note(
                "Click a window or drag a rectangle. Review the picture before inviting a helper."
            )
            self.action("Select window or area", self.pick, True)
            self.action("Use primary display", self.display)
            self.choice("Quality", self.quality, list(PRESETS))
            self.choice("Local interface", self.host, self.hosts)
            self.heading.configure(text="Local preview")
            self.screen.clear("Choose what to share", "The preview stays on this PC.")
            self.status.set(
                "The helper can point and send suggestions. Only you can operate your PC."
            )
        else:
            self.controls("idle", "Offer guidance", "Guide only")
            self.note(
                "Ask the presenter for the address shown in Remote. Both PCs must be on the same local network."
            )
            label(self.panel, "Presenter address", bold=True).pack(anchor="w")
            box = entry(self.panel, self.address)
            box.pack(fill="x", ipady=6, pady=(5, 12))
            box.bind("<Return>", lambda _: self.connect())
            box.focus_set()
            self.action("Connect", self.connect, True)
            self.heading.configure(text="Helper")
            self.screen.clear(
                "Ready to connect", "Enter the address and port from the presenter."
            )
            self.status.set(
                "Your screen stays private. Click to point or send a short suggestion."
            )

    def pick(self):
        self.controls("select", "Select a source", "Local only")
        select(self, self.picked, window=True, on_cancel=lambda: self.reset(True))

    def display(self):
        self.controls("select", "Preparing preview", "Local only")
        self.withdraw()
        self.after(350, lambda: self.picked(None, None))

    def picked(self, box, point):
        try:
            self.preview(Source.select(box, point) if point else Source.display())
        except (ValueError, OSError) as exc:
            self.deiconify()
            self.reset(True)
            self.status.set(str(exc))

    def preview(self, source):
        # PrintWindow may have to wait for another process. Keep Tk responsive.
        results = self.preview_queue = Queue()
        self.source = source
        self.phase = "preview"

        def sample():
            try:
                with source.open() as capture:
                    results.put(resize(capture(), 1080, 720))
            except (OSError, ValueError, RuntimeError) as exc:
                results.put(str(exc))

        threading.Thread(target=sample, daemon=True).start()
        self.until = time.monotonic() + 5
        self.after(25, self.finish_preview)

    def finish_preview(self):
        try:
            result = self.preview_queue.get_nowait()
        except Empty:
            if time.monotonic() < self.until:
                self.after(35, self.finish_preview)
                return
            result = "Preview timed out. Try another source."
        self.preview_queue = None
        self.deiconify()
        if isinstance(result, str):
            self.reset(True)
            self.status.set(result)
            return
        self.controls("ready", "Review source", "Local only")
        self.heading.configure(text="Local preview")
        self.metrics.set(self.source_label())
        self.screen.show(result)
        self.note(
            "Window capture stops if the window closes, minimizes or changes size."
            if self.source.window
            else "Everything visible in this area will be shared, including notifications and overlapping windows."
        )
        self.action("Change source", lambda: self.reset(True))
        self.choice("Quality", self.quality, list(PRESETS))
        self.choice("Local interface", self.host, self.hosts)
        self.action("Create invitation", self.connect, True)
        self.status.set(
            "This is a still preview. Nothing is sent until you approve the helper and start sharing."
        )

    def source_label(self):
        x, y, width, height = self.source.rect
        name = self.source.name
        if name == "Region":
            name += f" at {x}, {y}"
        return f"{name}   ·   {width} × {height}"

    def connect(self):
        if self.session or (self.sending and self.source is None):
            return
        try:
            if self.sending:
                self.source.check()
            else:
                endpoint(self.address.get())
        except (OSError, ValueError) as exc:
            self.status.set(str(exc))
            return
        self.controls("connecting", "Pair devices", "Connecting")
        self.action("Cancel", self.stop)
        self.status.set("Preparing connection…")
        self.session = Session(self.folder, SERVICE)
        self.stream = Stream()
        if self.sending:
            source, quality, stream = self.source, self.quality.get(), self.stream
            self.session.start(
                lambda session: stream.share(session, source, quality),
                host=self.host.get(),
            )
        else:
            self.session.start(self.stream.watch, address=self.address.get())
        self.timer = self.after(35, self.poll)

    def copy(self, value):
        self.clipboard_clear()
        self.clipboard_append(value)
        self.status.set(
            "Address copied. Only give it to the person you want to invite."
        )

    def approve(self):
        self.session.decide(True)
        self.controls("confirming", "Pair devices", "Awaiting approval")
        self.note("Waiting for the other person to confirm the same code.")
        self.action("Cancel", self.stop)

    def handle(self, kind, value):
        if kind == "listening":
            self.controls("invite", "Helper invitation", "Waiting for helper")
            self.note(
                "On the other PC, open Remote → Give help and enter this address."
            )
            label(self.panel, value, 13, bold=True).pack(anchor="w", pady=(4, 16))
            self.action("Copy address", lambda: self.copy(value), True)
            self.action("Cancel", self.stop)
            self.status.set(
                "This address works only on this PC."
                if value.startswith("127.")
                else "This invitation accepts one helper and expires after two minutes."
            )
        elif kind == "confirm":
            ip, code = value
            self.controls("confirm", "Compare codes", "Check both PCs")
            self.note(
                f"Device at {ip}. Compare all four groups in person or over a trusted channel."
            )
            label(self.panel, code, 14, bold=True).pack(anchor="w", pady=(4, 16))
            self.action("Codes match", self.approve, True)
            self.action("Cancel", self.stop)
            self.status.set("Cancel if the codes differ. No screen data is being sent.")
        elif kind == "paired":
            self.controls(
                "paired", "Ready to share" if self.sending else "Connected", "Paired"
            )
            if self.sending:
                self.note(self.source_label())
                self.note(
                    "Share this window with the paired helper?"
                    if self.source.window
                    else "Notifications and other windows in this area will be visible. The suite will minimize."
                )
                self.action("Start sharing", self.start, True)
                self.status.set("Your preview is private until you start sharing.")
            else:
                self.note("Waiting for the presenter to start sharing.")
                self.screen.clear("Connected", "Waiting for the presenter.")
                self.status.set(
                    "Guide only. The presenter decides when sharing begins."
                )
            self.action("Disconnect", self.stop)
        elif kind in ("playing", "paused"):
            self.watch_controls(kind == "paused")
        elif kind == "hint" and self.sending and self.phase == "live":
            self.clear_tip()
            self.tip = Tip(self, self.source, value)
            self.status.set(
                "Helper   ·   " + value
                if isinstance(value, str)
                else "The helper marked a point in the shared area."
            )
        elif kind == "error":
            self.status.set(str(value))
        elif kind == "closed":
            self.finish(self.status.get())

    def poll(self):
        while self.session:
            try:
                event = self.session.events.get_nowait()
            except Empty:
                break
            self.handle(*event)
        if not self.session:
            return
        # Check only the dedicated emergency stop chord while presenting.
        if self.strip and all(
            user.GetAsyncKeyState(key) & 0x8000 for key in (0x11, 0x10, 0x7B)
        ):
            self.stop()
            return
        item = self.stream.take()
        if item and self.phase == "live":
            w, h = item.image.size
            detail = f"{w} × {h}"
            if item.fps:
                detail += (
                    f"    ·    {item.fps:.0f} fps    ·    {item.rate / 1024:.0f} KiB/s"
                )
            self.metrics.set(detail)
            if not self.sending or self.source.window:
                if self.full:
                    self.full.show(item.image)
                elif self.screen.winfo_ismapped():
                    self.screen.show(item.image)
        self.timer = self.after(35, self.poll)

    def start(self):
        if self.phase != "paired" or not self.sending:
            return
        try:
            self.source.check()
        except (OSError, ValueError) as exc:
            self.finish(str(exc))
            return
        self.strip = Strip(self)
        self.live_controls(False)
        if self.source.window:
            self.stream.enable(True)
        else:
            # Wait for the main window to leave the region before capturing it.
            self.minimized = True
            self.iconify()
            stream = self.stream

            def ready():
                if self.stream is stream and self.phase == "live":
                    stream.enable(True)

            self.after(350, ready)

    def live_controls(self, paused):
        self.controls(
            "paused" if paused else "live",
            "Screen sharing",
            "Paused" if paused else "Sharing now",
        )
        self.title("CAST · NBS Remote")
        self.note(self.source_label())
        self.note(f"{self.quality.get()}   ·   One helper")
        self.action("Resume" if paused else "Pause", self.pause)
        self.action("Stop sharing", self.stop, True)
        self.metrics.set("")
        self.heading.configure(text="Presenter")
        if paused:
            self.screen.clear("Sharing paused", "Resume when you’re ready.")
        elif self.source.window:
            self.screen.clear("Starting…")
        else:
            self.screen.clear(
                "Sharing your screen", "Preview hidden to avoid mirroring this window."
            )
        self.status.set(
            "Drag the sharing bar to move it. Stop at any time with Ctrl + Shift + F12."
        )

    def pause(self):
        if self.strip and self.session:
            paused = self.phase == "live"
            self.clear_tip()
            self.stream.enable(not paused)
            self.strip.set_paused(paused)
            self.live_controls(paused)

    def clear_tip(self):
        if self.tip and self.tip.winfo_exists():
            self.tip.destroy()
        self.tip = None

    def suggest(self):
        if self.phase != "live" or self.sending:
            return
        try:
            self.stream.hints.append(hint(self.message.get().strip()))
        except ValueError as exc:
            self.status.set(str(exc))
            return
        self.message.set("")
        self.status.set("Hint sent. Click the picture to point.")

    def point(self, event):
        view = event.widget
        if not self.sending and self.phase == "live" and view.original:
            coords = position(
                event.x,
                event.y,
                (view.winfo_width(), view.winfo_height()),
                view.original.size,
            )
            if coords:
                self.stream.hints.append(coords)
                self.status.set("Point sent")

    def watch_controls(self, paused):
        self.phase = "paused" if paused else "live"
        self.state_label.configure(text="Paused" if paused else "Live   ·   Guide only")
        self.sidebar.pack_forget()
        self.guide.pack(side="bottom", fill="x", before=self.stage, pady=(10, 0))
        self.helper_bar.pack(side="right", before=self.state_label, padx=(12, 0))
        self.heading.configure(text="Shared screen")
        self.status.set(
            "Click the picture to point. Press F11 for full screen and Esc to return."
        )
        if paused:
            self.metrics.set("")
            self.screen.clear("Sharing paused", "Waiting for the presenter to resume.")
            if self.full:
                self.full.clear("Sharing paused", "Esc to return to Remote")

    def fullscreen(self):
        if self.full:
            self.exit_full()
        elif not self.sending and self.phase in ("live", "paused"):
            root = self.winfo_toplevel()
            self.attributes("-fullscreen", True)
            self.full = Display(root, self.scale)
            self.full.place(x=0, y=0, relwidth=1, relheight=1)
            tk.Misc.tkraise(self.full)
            self.full.bind("<Button-1>", self.point)
            self.full.focus_set()
            if self.screen.original is not None:
                self.full.show(self.screen.original)
            else:
                self.full.clear("Sharing paused", "Esc to return to Remote")
            exit_button = button(self.full, "Exit full screen", self.exit_full)
            self.hide_button = None

            def reveal(_=None):
                if self.hide_button:
                    self.after_cancel(self.hide_button)
                exit_button.place(relx=1, x=-12, y=12, anchor="ne")
                self.hide_button = self.after(2500, exit_button.place_forget)

            self.full.bind("<Motion>", reveal)
            reveal()

    def exit_full(self):
        if self.full:
            if self.hide_button:
                self.after_cancel(self.hide_button)
            self.full.destroy()
            self.full = None
            self.attributes("-fullscreen", False)

    def stop(self):
        self.finish(
            "Screen sharing ended."
            if self.phase in ("live", "paused")
            else "Connection cancelled."
        )

    def finish(self, message):
        if self.session:
            self.after_cancel(self.timer)
            self.session.stop()
            self.session = None
        if self.stream:
            self.stream.enable(False)
            self.stream = None
        if self.strip:
            self.strip.destroy()
            self.strip = None
        self.title("NBS Remote")
        if self.minimized:
            self.deiconify()
            self.minimized = False
        self.reset(self.sending)
        self.status.set(message)

    def close(self):
        if self.phase in ("select", "preview"):
            self.deiconify()
        if self.session:
            self.finish("")
        self.destroy()


if __name__ == "__main__":
    Remote().run()
