"""Shared panel conventions. Each tool carries a copy for standalone forks."""

import json
import logging
import os
import subprocess
import tempfile
import threading
import tkinter as tk
from pathlib import Path
from queue import Empty, Queue
from tkinter import ttk

from desktop import FONT, Window, button, colors, data_directory, entry, label, row


def write_text(path, text):
    """Stage in the same folder so a failed write preserves the previous file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as temp:
        stage = Path(temp) / "new"
        stage.write_text(text, encoding="utf-8", newline="\n")
        stage.replace(path)


def save(path, data):
    write_text(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def read(path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else default


def action(parent, text, command, primary=False, side="left"):
    item = button(parent, text, command, primary=primary)
    item.configure(padx=12)
    item.pack(side=side, padx=(0, 7))
    return item


def field(parent, variable, width=18, grow=False):
    item = entry(parent, variable, width=width)
    item.pack(side="left", padx=(0, 10), ipady=6, fill="x", expand=grow)
    return item


def choice(parent, variable, values, width=16):
    item = ttk.Combobox(
        parent, values=values, textvariable=variable, width=width, state="readonly"
    )
    item.pack(side="left", padx=(0, 10), ipady=5)
    return item


def card(parent, **options):
    item = tk.Frame(parent, bg=colors.surface, padx=16, pady=14)
    item.pack(**options)
    return item


def editor(parent, mono=False, height=8):
    frame = tk.Frame(parent, bg=colors.border, padx=1, pady=1)
    frame.pack(fill="both", expand=True)
    view = tk.Text(
        frame,
        bg=colors.surface,
        fg=colors.text,
        insertbackground=colors.text,
        wrap="word",
        undo=True,
        maxundo=100,
        font=("Consolas" if mono else FONT, 11),
        bd=0,
        padx=14,
        pady=12,
        spacing3=4,
        width=1,
        height=height,
    )
    scroll = ttk.Scrollbar(frame, command=view.yview)
    view.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y")
    view.pack(fill="both", expand=True)
    return view


def replace(view, text, readonly=True):
    view.configure(state="normal")
    view.delete("1.0", "end")
    view.insert("1.0", text)
    view.edit_reset()
    view.edit_modified(False)
    if readonly:
        view.configure(state="disabled")


def selection(tree):
    current = tree.selection()
    return current[0] if current else None


def shell(script, params=None, timeout=25):
    """Only application-owned scripts. Pass untrusted values as environment data."""
    binary = (
        Path(os.environ["SystemRoot"])
        / "System32/WindowsPowerShell/v1.0/powershell.exe"
    )
    preamble = "$ErrorActionPreference='Stop';[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false);"
    result = subprocess.run(
        [
            binary,
            "-NoLogo",
            "-NoProfile",
            "-NonInteractive",
            "-Command",
            preamble + script,
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        creationflags=subprocess.CREATE_NO_WINDOW,
        env={**os.environ, **(params or {})},
        check=False,
    )
    if result.returncode:
        raise OSError(
            result.stderr.strip()[:360] or "Windows could not complete this action."
        )
    return result.stdout.strip()


class Panel(Window):
    def __init__(self, name, section, folder=None, width=1030, height=700):
        super().__init__(name, section, width, height)
        self.directory = Path(folder) if folder else data_directory(name)
        self.directory.mkdir(exist_ok=True, parents=True)
        self.status = tk.StringVar()
        self.working = False
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.foot = row(self.body, side="bottom", pady=(12, 0))
        label(
            self.foot,
            textvariable=self.status,
            justify="left",
            anchor="w",
            color=colors.muted,
            wraplength=int((width - 155) * self.scale),
        ).pack(fill="x")

    def copy(self, value):
        self.clipboard_clear()
        self.clipboard_append(value)
        self.status.set("Copied")

    def task(self, worker, ready, headline="Working…", failed=None):
        """One blocking operation at a time. Only the Tk thread touches widgets."""
        if self.working:
            self.status.set("Wait for the current operation to finish.")
            return False
        self.working = True
        self.status.set(headline)
        results = Queue()

        def run():
            try:
                results.put((True, worker()))
            except Exception as exc:
                logging.getLogger(__name__).debug(
                    "Background operation failed", exc_info=True
                )
                results.put((False, str(exc) or type(exc).__name__))

        def poll():
            try:
                ok, value = results.get_nowait()
            except Empty:
                self.after(70, poll)
                return
            self.working = False
            self.status.set("")
            if ok:
                ready(value)
            elif failed:
                failed(value)
            else:
                self.status.set(value)

        threading.Thread(target=run, daemon=True).start()
        self.after(70, poll)
        return True

    def close(self):
        if self.working:
            self.status.set("Wait for the current operation to finish before closing.")
        else:
            self.destroy()
