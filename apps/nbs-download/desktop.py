"""Reusable NBS controls. Copy with artwork.py to keep a fork self-contained."""

import ctypes
import os
import sys
import tkinter as tk
from pathlib import Path
from tkinter import ttk
from types import SimpleNamespace

from artwork import ICON, TOKENS, WORDMARKS

FONT = "Segoe UI"
BASE = Path(os.environ.get("LOCALAPPDATA", Path.home() / ".local" / "share")) / "NBS"
PREFERENCE = BASE / "appearance.txt"
brand = SimpleNamespace(**TOKENS["base"])


def appearance():
    override = os.environ.get("NBS_THEME")
    if override in ("dark", "light"):
        return override
    try:
        mode = PREFERENCE.read_text(encoding="ascii").strip()
        if mode in ("light", "dark"):
            return mode
    except (OSError, UnicodeError):
        pass
    if sys.platform == "win32":
        import winreg

        try:
            path = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
                if not winreg.QueryValueEx(key, "AppsUseLightTheme")[0]:
                    return "dark"
        except OSError:
            pass
    return "light"


# Keep a single object so importing modules can read the colors after a live switch.
colors = SimpleNamespace(**TOKENS[appearance()])


def data_directory(app: str) -> Path:
    path = BASE / "data" / app
    path.mkdir(parents=True, exist_ok=True)
    return path


def row(parent, bg=None, **layout):
    frame = tk.Frame(parent, bg=bg or parent["bg"])
    frame.pack(fill="x", **layout)
    return frame


def label(parent, text="", size=10, *, color=None, bold=False, **options):
    return tk.Label(
        parent,
        text=text,
        fg=color or colors.text,
        bg=parent["bg"],
        font=(FONT, size, "bold" if bold else "normal"),
        bd=0,
        padx=0,
        pady=0,
        **options,
    )


def button(parent, title, action, *, primary=False):
    bg = brand.signal if primary else colors.control
    widget = tk.Button(
        parent,
        text=title,
        command=action,
        bg=bg,
        fg=brand.graphite if primary else colors.text,
        activebackground=brand.signal_pressed if primary else colors.hover,
        activeforeground=brand.graphite if primary else colors.text,
        cursor="hand2",
        relief="flat",
        bd=0,
        padx=16,
        pady=7,
        font=(FONT, 10, "bold"),
        highlightthickness=2,
        highlightbackground=parent["bg"],
        highlightcolor=colors.focus,
    )

    def paint(hover):
        if primary:
            color = brand.signal_hover if hover else brand.signal
        else:
            color = colors.hover if hover else colors.control
        widget.configure(bg=color)

    widget.bind("<Enter>", lambda _: paint(True))
    widget.bind("<Leave>", lambda _: paint(False))
    widget.bind("<Return>", lambda _: widget.invoke())
    return widget


def entry(parent, variable, width=20):
    return tk.Entry(
        parent,
        textvariable=variable,
        width=width,
        relief="flat",
        highlightthickness=2,
        highlightbackground=colors.border,
        highlightcolor=colors.focus,
        font=(FONT, 11),
        fg=colors.text,
        bg=colors.surface,
        insertbackground=colors.text,
    )


def table(parent, columns, *, height=8):
    frame = tk.Frame(parent, bg=colors.border, padx=1, pady=1)
    frame.pack(fill="both", expand=True)
    tree = ttk.Treeview(
        frame,
        columns=[key for key, _ in columns],
        show="headings",
        selectmode="browse",
        height=height,
    )
    for name, width in columns:
        tree.heading(name, text=name, anchor="w")
        tree.column(name, width=width, minwidth=40)
    scroll = ttk.Scrollbar(frame, command=tree.yview)
    tree.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y")
    tree.pack(fill="both", expand=True)
    return tree


class Window(tk.Tk):
    """Common header and theme. Preserve form contents and focus during switches."""

    def __init__(self, title, subtitle, width=800, height=550):
        if sys.platform == "win32":
            ctypes.windll.user32.SetProcessDPIAware()
        super().__init__()
        self.title("NBS " + title)
        self.configure(bg=colors.canvas)
        self.scale = self.winfo_fpixels("1i") / 96
        w = min(int(width * self.scale), self.winfo_screenwidth() - 48)
        h = min(int(height * self.scale), self.winfo_screenheight() - 92)
        self.geometry(f"{w}x{h}")
        self.minsize(
            min(w, int(width * self.scale * 0.88)),
            min(h, int(height * self.scale * 0.94)),
        )
        self.iconphoto(True, tk.PhotoImage(data=ICON))
        self.option_add("*Font", (FONT, 10))
        self.style = ttk.Style(self)
        self.style.theme_use("clam")
        header = row(self, brand.graphite)
        width = min(WORDMARKS, key=lambda n: abs(n - 62 * self.scale))
        self.logo = tk.PhotoImage(data=WORDMARKS[width])
        label(header, image=self.logo).pack(side="left", padx=(24, 14), pady=20)
        tk.Frame(header, bg="#484B4E", width=1, height=24).pack(side="left")
        label(header, title, 14, bold=True, color=brand.header_text).pack(
            side="left", padx=14
        )
        self.theme_button = tk.Button(
            header,
            command=self.switch_theme,
            relief="flat",
            bd=0,
            font=(FONT, 10),
            cursor="hand2",
            bg=brand.graphite,
            fg=brand.header_text,
            activebackground="#393D41",
            activeforeground=brand.header_text,
            padx=10,
            pady=4,
        )
        self.theme_button.pack(side="right", padx=(8, 14))
        label(header, subtitle, color=brand.header_muted).pack(side="right", padx=10)
        self.body = tk.Frame(self, bg=colors.canvas)
        self.body.pack(fill="both", expand=True, padx=24, pady=22)
        self.restyle()

    def restyle(self):
        c = colors
        self.theme_button.config(
            text="Light mode" if c.canvas == TOKENS["dark"]["canvas"] else "Dark mode"
        )
        self.style.configure(
            ".",
            background=c.canvas,
            foreground=c.text,
            bordercolor=c.border,
            lightcolor=c.border,
            darkcolor=c.border,
            arrowcolor=c.muted,
            troughcolor=c.canvas,
            focuscolor=c.focus,
        )
        self.style.configure(
            "Treeview",
            background=c.surface,
            fieldbackground=c.surface,
            rowheight=int(self.scale * 40),
            foreground=c.text,
            borderwidth=0,
            font=(FONT, 10),
        )
        self.style.configure("Treeview.Item", padding=(10, 0))
        self.style.map(
            "Treeview",
            background=[("selected", c.selected)],
            foreground=[("selected", c.text)],
        )
        self.style.configure(
            "Treeview.Heading",
            padding=(10, 9),
            relief="flat",
            background=c.control,
            foreground=c.muted,
            font=(FONT, 10, "bold"),
        )
        self.style.map("Treeview.Heading", background=[("active", c.hover)])
        self.style.map(
            "Vertical.TScrollbar",
            background=[("active", c.hover), ("!active", c.control)],
        )
        self.style.configure("TCombobox", padding=(9, 6))
        self.style.map(
            "TCombobox",
            fieldbackground=[("readonly", c.surface)],
            background=[("readonly", c.surface)],
            foreground=[("readonly", c.text)],
            selectbackground=[("readonly", c.surface)],
            selectforeground=[("readonly", c.text)],
        )
        self.style.map("TCheckbutton", background=[("active", c.canvas)])
        self.option_add("*TCombobox*Listbox.background", c.surface)
        self.option_add("*TCombobox*Listbox.foreground", c.text)

    def switch_theme(self):
        mode = "light" if colors.canvas == TOKENS["dark"]["canvas"] else "dark"
        try:
            BASE.mkdir(parents=True, exist_ok=True)
            PREFERENCE.write_text(mode, encoding="ascii")
        except OSError:
            pass  # The current session can still switch themes on a read-only profile.
        replacement = {value: TOKENS[mode][key] for key, value in vars(colors).items()}
        vars(colors).update(TOKENS[mode])

        def repaint(widget):
            if not isinstance(widget, ttk.Widget):
                # Query Tcl once per widget. Tk widgets do not implement dict membership.
                options = widget.keys()
                for key in (
                    "background",
                    "foreground",
                    "activebackground",
                    "activeforeground",
                    "highlightbackground",
                    "highlightcolor",
                    "insertbackground",
                    "selectcolor",
                ):
                    if key not in options:
                        continue
                    if (
                        isinstance(widget, tk.Button)
                        and widget["background"] in (brand.signal, brand.signal_hover)
                        and "foreground" in key
                    ):
                        continue
                    value = str(widget[key]).upper()
                    if value in replacement:
                        widget[key] = replacement[value]
            for child in widget.winfo_children():
                repaint(child)

        self.configure(bg=colors.canvas)
        repaint(self.body)
        self.restyle()
        self.event_generate("<<AppearanceChanged>>")

    def run(self):
        if "--smoke-test" in sys.argv:
            self.after(500, self.destroy)
        self.mainloop()
