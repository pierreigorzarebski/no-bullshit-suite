"""Search, navigation and active-tool lifetime for the NBS desktop."""

import logging
import tempfile
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

import hosted
from artwork import ICON
from catalog_icons import ICONS
from delivery import catalog
from desktop import BASE, Window, button, colors, entry, label, row
from drops import enable_drops

GROUPS = {
    "Files": {"backup", "disk", "explorer", "rename", "search"},
    "Documents": {"dictate", "ocr", "pdf", "qr", "scan", "text"},
    "Media": {
        "audio",
        "compress",
        "convert",
        "cut",
        "gif",
        "transcribe",
        "mpx-capture",
        "player",
        "screenshot",
    },
    "Connections": {"remote", "download", "cast", "nerdz", "transfer", "share"},
    "Workspace": {"board", "notes", "reader", "translate"},
    "Windows": {
        "defaults",
        "install",
        "launcher",
        "monitor",
        "network",
        "taskbar",
        "uninstall",
        "windows",
    },
    "Personal": {"calendar", "clipboard", "focus", "learn", "subscriptions", "timer"},
}

# Search the language people use for a job, even when it isn't in a card's title.
KEYWORDS = {
    "board": "whiteboard diagram flowchart draw",
    "calendar": "tasks reminders ics caldav",
    "clipboard": "copy paste snippets",
    "defaults": "context menu startup file associations",
    "download": "bandwidth limit http",
    "focus": "distractions schedule",
    "install": "winget install update upgrade",
    "launcher": "calculator math units",
    "learn": "spaced repetition memorization flashcards",
    "monitor": "cpu ram task manager memory",
    "mpx-capture": "screen recorder browser system sound",
    "nerdz": "call audio video conversation local messages",
    "network": "traffic bandwidth wifi usage",
    "notes": "markdown backlinks",
    "player": "mp3 mp4 music video",
    "reader": "books epub cbz pdf comics",
    "remote": "desktop assistance support help pointer",
    "screenshot": "long full page scrolling capture",
    "taskbar": "pins dock",
    "translate": "language translation ocr",
    "uninstall": "winget remove leftovers",
    "windows": "snap monitor layouts display tiling",
}


class Suite(Window):
    def __init__(self, apps=None, *, local=False):
        items = apps or catalog()
        super().__init__("No Bullshit Suite", "v" + items[0].release, 1140, 934)
        self.local = local
        self.apps = {a.slug: a for a in items}
        self.pin_file = BASE / "pinned-tools.txt"
        try:
            self.pinned = set(self.pin_file.read_text(encoding="utf-8").splitlines())
        except (OSError, UnicodeError):
            self.pinned = set()
        self.views = {}
        self.active = None
        self.listening = set()
        self.icons = {
            a.slug: tk.PhotoImage(data=ICONS.get(a.slug, ICON)) for a in items
        }
        self.recordings = {}
        self.nav = row(self.body, pady=(0, 16))
        self.workspace = tk.Frame(self.body, bg=colors.canvas)
        self.workspace.pack(fill="both", expand=True)
        self.library = tk.Frame(self.workspace, bg=colors.canvas)
        self.query = tk.StringVar()
        self.group = tk.StringVar(value="All tools")
        self.build_library()
        self.bind("<Alt-Home>", lambda _: self.home())
        # Tk's text widgets normally delete to end of line before the root sees
        # Ctrl+K. Reserve it for the library in this interpreter.
        for kind in ("Text", "Entry", "Spinbox", "TEntry", "TCombobox", "TSpinbox"):
            self.unbind_class(kind, "<Control-k>")
        self.bind("<Control-k>", lambda _: self.home())
        self.bind("<MouseWheel>", self.scroll)
        self.protocol("WM_DELETE_WINDOW", self.shutdown)
        enable_drops(self, self.drop)
        self.home()

    def build_library(self):
        filters = row(self.library, pady=(0, 18))
        label(filters, "Find a tool", 11, bold=True).pack(side="left", padx=(0, 12))
        self.search = entry(filters, self.query)
        self.search.pack(side="left", fill="x", expand=True, ipady=6)
        self.search.bind(
            "<Return>", lambda _: self.open(self.results[0]) if self.results else None
        )
        self.search.bind("<Escape>", lambda _: self.clear())
        button(filters, "Clear", self.clear).pack(side="left", padx=(8, 20))
        group = ttk.Combobox(
            filters,
            state="readonly",
            textvariable=self.group,
            values=["All tools", "Pinned", *GROUPS],
            width=15,
        )
        group.pack(side="right", ipady=5)
        self.query.trace_add("write", self.filter)
        self.group.trace_add("write", self.filter)
        canvas = self.canvas = tk.Canvas(
            self.library, bg=colors.canvas, highlightthickness=0
        )
        self.scrollbar = ttk.Scrollbar(self.library, command=canvas.yview)
        canvas.configure(yscrollcommand=self.scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        self.grid_area = tk.Frame(canvas, bg=colors.canvas)
        self.grid_area.rowconfigure(
            tuple(range((len(self.apps) + 2) // 3)), uniform="card"
        )
        self.grid_area.columnconfigure((0, 1, 2), weight=1, uniform="tool")
        pane = canvas.create_window((0, 0), window=self.grid_area, anchor="nw")

        def size(event):
            canvas.itemconfigure(pane, width=event.width)
            for description in self.descriptions:
                description.configure(wraplength=max(100, event.width // 3 - 94))
            self.measure()

        self.cards = {}
        self.card_titles = {}
        self.descriptions = []
        self.empty = label(
            self.grid_area,
            "No tools match. Try a different name or category.",
            color=colors.muted,
        )
        for slug, app in self.apps.items():
            card = tk.Frame(
                self.grid_area,
                bg=colors.surface,
                highlightthickness=2,
                highlightbackground=colors.surface,
                highlightcolor=colors.focus,
                takefocus=1,
            )
            self.cards[slug] = card
            icon = label(card, image=self.icons[slug])
            icon.pack(side="left", padx=(14, 12))
            content = tk.Frame(card, bg=colors.surface)
            content.pack(side="left", fill="x", expand=True, pady=5, padx=(0, 10))
            title = label(content, app.name, 12, bold=True)
            self.card_titles[slug] = title
            title.pack(anchor="w")
            detail = label(
                content,
                app.summary,
                color=colors.muted,
                anchor="nw",
                justify="left",
                wraplength=260,
            )
            detail.pack(fill="x", pady=(2, 0))
            self.descriptions.append(detail)
            for widget in (card, icon, content, title, detail):
                widget.configure(cursor="hand2")
                widget.bind("<Button-3>", lambda e, s=slug: self.menu(e, s))
                widget.bind("<Button-1>", lambda _, s=slug: self.open(s))
            card.bind("<Shift-F10>", lambda e, s=slug: self.menu(e, s))
            card.bind("<Return>", lambda _, s=slug: self.open(s))
            card.bind("<space>", lambda _, s=slug: self.open(s))
            card.bind(
                "<Enter>",
                lambda _, c=card: c.configure(highlightbackground=colors.focus),
            )
            card.bind(
                "<Leave>",
                lambda _, c=card: c.configure(highlightbackground=colors.surface),
            )
            card.bind("<FocusIn>", lambda _, c=card: self.reveal(c))
        canvas.bind("<Configure>", size)
        self.grid_area.bind("<Configure>", lambda _: self.measure())

    def measure(self):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        if self.grid_area.winfo_height() > self.canvas.winfo_height():
            self.scrollbar.pack(side="right", fill="y", before=self.canvas)
        else:
            self.scrollbar.pack_forget()

    def scroll(self, event):
        if self.active is None and self.scrollbar.winfo_ismapped():
            self.canvas.yview_scroll(-int(event.delta / 120), "units")

    def reveal(self, card):
        top = card.winfo_y()
        last = top + card.winfo_height() - self.canvas.winfo_height()
        offset = self.canvas.canvasy(0)
        if top < offset or last > offset:
            self.canvas.yview_moveto(
                (top if top < offset else last) / self.grid_area.winfo_height()
            )

    def clear(self):
        self.query.set("")
        self.group.set("All tools")
        self.search.focus_set()

    def menu(self, event, slug):
        menu = tk.Menu(self, tearoff=False)
        menu.add_command(label="Open", command=lambda: self.open(slug))
        menu.add_command(
            label="Unpin" if slug in self.pinned else "Pin to library",
            command=lambda: self.pin(slug),
        )
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()
            menu.destroy()

    def pin(self, slug):
        chosen = self.pinned ^ {slug}
        try:
            self.pin_file.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=self.pin_file.parent) as temp:
                path = Path(temp) / "pins"
                path.write_text("\n".join(sorted(chosen)), encoding="utf-8")
                path.replace(self.pin_file)
        except OSError as exc:
            messagebox.showerror("Could not save pins", str(exc), parent=self)
            return
        self.pinned = chosen
        if self.active is None:
            self.filter()
        else:
            self.pin_button.configure(text="Unpin" if slug in chosen else "Pin")

    def filter(self, *_):
        words = self.query.get().casefold().split()
        group = GROUPS.get(self.group.get())
        self.results = []
        pinned_only = self.group.get() == "Pinned"

        def priority(item):
            key, tool = item
            name = tool.name.casefold()
            return (
                name != " ".join(words),
                not name.startswith(" ".join(words)),
                key not in self.pinned,
            )

        for slug, app in sorted(self.apps.items(), key=priority):
            self.card_titles[slug].configure(
                text=("★  " if slug in self.pinned else "") + app.name
            )
            haystack = f"{app.name} {app.summary} {slug} {KEYWORDS.get(slug[4:], '')}".casefold()
            card = self.cards[slug]
            if (
                (not pinned_only or slug in self.pinned)
                and (group is None or slug[4:] in group)
                and all(word in haystack for word in words)
            ):
                index = len(self.results)
                card.grid(
                    row=index // 3,
                    column=index % 3,
                    sticky="nsew",
                    padx=(0 if index % 3 == 0 else 10, 0),
                    pady=(0, 8),
                )
                self.results.append(slug)
            else:
                card.grid_forget()
        if self.results:
            self.empty.grid_forget()
        else:
            self.empty.configure(
                text="Use Pin inside a tool to keep it at the top of your library."
                if pinned_only and not self.pinned
                else "No tools match. Try a different name or category."
            )
            self.empty.grid(row=0, column=0, columnspan=3, pady=26)
        self.count.configure(
            text=f"{len(self.results)} of {len(self.apps)} tools"
            if words or group or pinned_only
            else f"{len(self.apps)} tools"
        )
        self.canvas.yview_moveto(0)

    def home(self):
        self.show(None)
        self.filter()
        self.search.focus_set()
        self.search.selection_range(0, "end")

    def show(self, view):
        if self.active is not None:
            self.active.pack_forget()
        self.library.pack_forget()
        self.active = view
        self.attributes("-fullscreen", bool(view and view._full))
        for child in self.nav.winfo_children():
            child.destroy()
        if view:
            button(self.nav, "←  Library", self.home).pack(side="left", padx=(0, 16))
            self.tool_heading = label(self.nav, view.suite_heading, 16, bold=True)
            self.tool_heading.pack(side="left")
            slug = next((k for k, v in self.views.items() if v is view), None)
            if slug:
                self.pin_button = button(
                    self.nav,
                    "Unpin" if slug in self.pinned else "Pin",
                    lambda: self.pin(slug),
                )
                self.pin_button.configure(padx=10)
                self.pin_button.pack(side="left", padx=12)
            button(self.nav, "Close tool", self.close_active).pack(side="right")
            self.title(view.window_caption)
        else:
            label(self.nav, "Library", 18, bold=True).pack(side="left")
            self.count = label(self.nav, color=colors.muted)
            self.count.pack(side="left", padx=14)
            self.title("NBS · No Bullshit Suite")
        if self.views:
            switch = ttk.Combobox(
                self.nav,
                state="readonly",
                width=20,
                values=[self.apps[s].name for s in self.views],
            )
            switch.set(f"Open tools  ({len(self.views)})")
            switch.pack(side="right", ipady=5, padx=(0, 10))
            switch.bind(
                "<<ComboboxSelected>>",
                lambda _: self.open(list(self.views)[switch.current()]),
            )
        label(self.nav, "Ctrl + K", color=colors.muted).pack(side="right", padx=14)
        area = view or self.library
        area.pack(fill="both", expand=True)
        area.focus_set()

    def listen(self, sequence):
        if sequence in self.listening:
            return
        self.listening.add(sequence)

        def dispatch(event):
            if sequence == "<<AppearanceChanged>>":
                for view in list(self.views.values()):
                    if sequence in view.shortcuts:
                        view.shortcuts[sequence](event)
            elif self.active and sequence in self.active.shortcuts:
                return self.active.shortcuts[sequence](event)
            return None

        self.bind(sequence, dispatch, add="+")

    def update_recordings(self):
        """Keep recording and screen sharing controls reachable across tool views."""
        indicators = {
            "CAST ": "Sharing screen",
            "CALL ": "Nerdz call",
            "CLIP ": "Clipboard on",
            "FOCUS ": "Focus",
            "REC ": "Recording",
        }
        markers = tuple(indicators)
        for slug, control in list(self.recordings.items()):
            if slug not in self.views or not self.views[slug].window_caption.startswith(
                markers
            ):
                control.destroy()
                del self.recordings[slug]
        for slug, view in self.views.items():
            if view.window_caption.startswith(markers) and slug not in self.recordings:
                control = button(
                    self.theme_button.master,
                    "● "
                    + next(
                        text
                        for marker, text in indicators.items()
                        if view.window_caption.startswith(marker)
                    ),
                    lambda item=slug: self.open(item),
                    primary=True,
                )
                control.pack(side="right", padx=8)
                self.recordings[slug] = control

    def drop(self, paths):
        if self.active and self.active.drop_handler:
            self.active.drop_handler(paths)

    def companion(self, base, slug, args):
        if slug not in self.apps:
            raise ValueError(
                "This tool is unavailable. Restart NBS to retry the download."
            )
        arg = list(map(Path, args[1:])) if args[0] == "--files" else Path(args[1])
        if slug in self.views and not messagebox.askyesno(
            "Replace open tool?",
            f"Close your current {self.apps[slug].name} session to open this selection?",
        ):
            return
        self.open(slug, (arg,))

    def open(self, slug, args=()):
        if slug in self.views and args and not self.close_view(slug):
            return
        if slug not in self.views:
            try:
                view = hosted.create(self.apps[slug], self, args)
            except Exception as exc:
                logging.getLogger(__name__).exception("Opening %s", slug)
                messagebox.showerror(self.apps[slug].name, str(exc), parent=self)
                return
            if view is None:
                return
            self.views[slug] = view
        self.show(self.views[slug])

    def close_view(self, slug):
        view = self.views[slug]
        view.request_close()
        if view.winfo_exists():
            self.show(view)
            return False
        del self.views[slug]
        if view is self.active:
            self.active = None
        self.update_recordings()
        return True

    def close_active(self):
        slug = next(s for s, v in self.views.items() if v is self.active)
        if self.close_view(slug):
            self.home()

    def shutdown(self):
        # Let active jobs stop or veto exit before discarding other tool sessions.
        def busy(slug):
            view = self.views[slug]
            return bool(
                getattr(view, "working", False) or getattr(view, "recorder", None)
            )

        for slug in sorted(self.views, key=busy, reverse=True):
            if not self.close_view(slug):
                return
        self.destroy()
