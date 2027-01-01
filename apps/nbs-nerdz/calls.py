"""Consent and device controls for one call in the current conversation."""

import subprocess
import threading
import time
import tkinter as tk
import uuid
from queue import Empty, Queue
from tkinter import messagebox, ttk

from desktop import FONT, brand, button, colors, label, row
from display import MUTED, Display, Strip
from engine import with_engine
from media_link import Media, cameras
from panels import avatar
from screen import select, user
from source import Source


class Stage(Display):
    """Keep the conversation's avatar and show actual received audio peaks."""

    def __init__(self, parent, scale, peer):
        self.peer = peer
        self.levels = [0] * 23
        super().__init__(parent, scale)

    def draw(self):
        if self.original is not None:
            super().draw()
            return
        self.delete("all")
        title, name = self.note
        width, height = self.winfo_width(), self.winfo_height()
        if min(width, height) < 8 or not name:
            return
        scale = min(self.scale, width / 250, height / 265)
        x, y = width / 2, height / 2 - 26 * scale
        avatar(self, self.peer, name, x, y, 49 * scale)
        self.itemconfigure(
            self.find_all()[-1],
            font=(FONT, max(10, round(25 * scale / self.scale)), "bold"),
        )
        self.create_text(
            x,
            y + 81 * scale,
            text=title,
            font=(FONT, 13, "bold"),
            fill=brand.header_text,
        )
        self.create_text(
            x, 24 * scale, text="DIRECT    /    TLS", fill=MUTED, font=(FONT, 9, "bold")
        )
        self.meter()

    def meter(self, level=None):
        if self.original is not None:
            return
        if level is not None:
            self.levels = [*self.levels[1:], level]
        self.delete("meter")
        x, y = self.winfo_width() / 2, self.winfo_height() / 2 + 98 * self.scale
        for i, peak in enumerate(self.levels):
            a = x + (i - 11) * 7 * self.scale
            b = (1 + min(14, peak / 1350)) * self.scale
            self.create_line(
                a,
                y - b,
                a,
                y + b,
                fill=brand.signal if peak > 350 else "#56616D",
                width=max(2, 3 * self.scale),
                capstyle="round",
                tags="meter",
            )


class Call(tk.Frame):
    def __init__(self, owner, session, token=None):
        super().__init__(owner.right, bg=colors.surface, padx=16, pady=14)
        self.owner = owner
        self.session = session
        self.link = owner.links[session]
        self.token = token or uuid.uuid4().hex
        self.incoming = bool(token)
        self.media = self.strip = self.screen_source = None
        self.started = time.monotonic()
        self.status = tk.StringVar()
        self.options = Queue()
        self.working = False
        self.selecting = False
        self.paused = False
        owner.thread.pack_forget()
        owner.dialog.pack_forget()
        self.pack(fill="both", expand=True)
        bar = row(self)
        self.person = next(
            c["name"] for c in owner.db.chats() if c["peer"] == session.peer
        )
        self.clock = label(bar, color=colors.muted)
        self.clock.pack(side="right")
        label(bar, self.person, 15, bold=True, anchor="w").pack(
            side="left", fill="x", expand=True
        )
        self.actions = row(self, side="bottom", pady=(10, 0))
        label(
            self,
            textvariable=self.status,
            wraplength=int(530 * owner.scale),
            justify="left",
            color=colors.muted,
        ).pack(side="bottom", anchor="w")
        self.devices = row(self, side="bottom")
        self.display = Stage(self, owner.scale, session.peer)
        self.display.pack(fill="both", expand=True, pady=12)
        self.preview = Display(self.display, owner.scale)
        self.display.clear("Incoming call" if token else "Calling…", self.person)
        self.status.set(
            "Audio from the other person plays after you join. Your mic and camera start off."
        )
        if token:
            button(self.actions, "Answer", self.answer, primary=True).pack(side="left")
        else:
            self.link.signal(self.token, "invite")
        button(self.actions, "Decline" if token else "Cancel", self.end).pack(
            side="right"
        )
        owner.title("CALL · Nerdz Messenger")
        self.timer = self.after(50, self.poll)

    def answer(self):
        if self.media or self.owner.active_call is not self:
            return
        self.started = time.monotonic()
        self.media = self.link.media = Media(self.token)
        if self.incoming:
            self.link.signal(self.token, "answer")
        self.media.run(self.media.audio_loop)
        self.display.clear("Audio call", self.person)
        for widget in self.actions.winfo_children():
            widget.destroy()
        self.mic = button(self.actions, "Enable mic", self.toggle_mic)
        self.audio = button(self.actions, "Mute sound", self.speaker)
        self.video = button(self.actions, "Camera", self.choose_camera)
        self.share = button(self.actions, "Share", self.choose_screen)
        for control in (self.mic, self.audio, self.video, self.share):
            control.configure(padx=10)
            control.pack(side="left", padx=(0, 5))
        button(self.actions, "End call", self.end, primary=True).pack(side="right")
        self.status.set("Mic and camera off. Use headphones to prevent echo.")

    def toggle_mic(self):
        enabled = not self.media.mic_stop
        self.media.microphone(enabled)
        self.mic.configure(text="Mute mic" if enabled else "Enable mic")
        self.status.set("Microphone enabled" if enabled else "Microphone muted")

    def speaker(self):
        self.media.play = not self.media.play
        self.media.sound.clear()
        self.audio.configure(text="Mute sound" if self.media.play else "Sound on")

    def busy(self, flag):
        self.working = flag
        self.video.configure(state="disabled" if flag else "normal")

    def choose_camera(self):
        if self.media.video_stop:
            self.stop()
            return
        with_engine(self, self.list_devices)

    def list_devices(self, exe):
        if not self.winfo_exists():
            return
        self.busy(True)
        self.status.set("Checking available cameras…")

        def collect():
            try:
                self.options.put((exe, cameras(exe), ""))
            except (OSError, subprocess.SubprocessError) as exc:
                self.options.put((exe, [], str(exc)))

        threading.Thread(target=collect, daemon=True).start()

    def camera_picker(self, exe, names, error):
        self.busy(False)
        if self.media.video_stop:
            return
        self.status.set(
            error or ("Choose a camera." if names else "No DirectShow camera found.")
        )
        if names:
            self.clear_choices()
            box = ttk.Combobox(self.devices, state="readonly", values=names)
            box.current(0)
            box.pack(side="left", fill="x", expand=True, ipady=4)

            def start():
                self.media.start_picture(self.media.camera, exe, box.get())
                self.status.set("Camera on   ·   Sharing live video")
                self.video.configure(text="Video off")
                self.share.configure(state="disabled")
                self.clear_choices()

            button(self.devices, "Start camera", start).pack(side="left")
            button(self.devices, "Cancel", self.clear_choices).pack(side="left")

    def clear_choices(self):
        for widget in self.devices.winfo_children():
            widget.destroy()

    def choose_screen(self):
        if self.strip:
            self.stop()
            return
        self.clear_choices()
        if not messagebox.askokcancel(
            "Share screen",
            "Click a window or drag a region to start sharing it with this caller. A region includes notifications and any overlapping windows. Esc cancels.",
            parent=self,
        ):
            return
        if not self.winfo_exists():
            return
        self.selecting = True
        select(self.owner, self.picked, window=True, on_cancel=self.cancel_select)

    def cancel_select(self):
        self.selecting = False

    def picked(self, box, point):
        self.owner.deiconify()
        if not self.winfo_exists():
            return
        self.selecting = False
        try:
            self.screen_source = Source.select(box, point)
        except (ValueError, OSError) as exc:
            self.status.set(str(exc))
            return
        self.strip = Strip(self)
        self.video.configure(state="disabled")
        self.share.configure(text="Stop share")
        self.status.set("Sharing screen. Stop with Ctrl + Shift + F12.")
        if not self.screen_source.window:
            self.owner.iconify()
        self.media.start_picture(self.media.screen, self.screen_source)

    def stop(self):
        self.media.stop_picture()
        self.preview.place_forget()
        self.preview.clear("")
        if self.strip:
            self.strip.destroy()
            self.strip = None
            self.owner.deiconify()
        self.paused = False
        self.video.configure(state="normal", text="Camera")
        self.share.configure(state="normal", text="Share")
        self.status.set("Video off")

    def pause(self):
        self.paused = not self.paused
        self.strip.set_paused(self.paused)
        if self.paused:
            self.media.stop_picture()
            self.preview.place_forget()
            self.status.set("Screen paused")
        else:
            self.media.start_picture(self.media.screen, self.screen_source)
            self.status.set("Sharing screen")

    def poll(self):
        seconds = int(time.monotonic() - self.started)
        self.clock.configure(text=f"{seconds // 60:02}:{seconds % 60:02}")
        if not self.media:
            if seconds >= 45:
                self.end()
                return
        else:
            if self.strip and all(
                user.GetAsyncKeyState(k) & 0x8000 for k in (0x11, 0x10, 0x7B)
            ):
                self.stop()
            try:
                self.camera_picker(*self.options.get_nowait())
            except Empty:
                pass
            if self.media.video_stop and self.media.video_stop.is_set():
                self.stop()
            if self.media.mic_stop and self.media.mic_stop.is_set():
                self.toggle_mic()
            try:
                self.status.set(self.media.notices.get_nowait())
            except Empty:
                pass
            if not self.display.original:
                self.display.meter(self.media.peak if self.media.play else 0)
                self.media.peak = 0
            if self.media.remote:
                image = self.media.remote.popleft()
                if image is None:
                    self.display.clear("Audio call", self.person)
                else:
                    self.display.show(image)
            if self.media.local:
                self.preview.place(
                    relx=0.98, rely=0.97, relwidth=0.26, relheight=0.24, anchor="se"
                )
                self.preview.show(self.media.local.popleft())
        self.timer = self.after(50, self.poll)

    def end(self, notify=True):
        if self.owner.active_call is not self:
            return
        self.after_cancel(self.timer)
        if notify:
            self.link.signal(
                self.token, "end" if self.media or not self.incoming else "decline"
            )
        self.link.media = None
        if self.media:
            self.stop()
            self.media.close()
        if self.selecting:
            self.owner.deiconify()
        self.owner.active_call = None
        self.owner.title("NBS Nerdz Messenger")
        self.owner.thread.pack(fill="both", expand=True)
        self.owner.status.set("Call ended")
        self.destroy()
