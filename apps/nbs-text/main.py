"""A two-pane scratchpad. Changes stay in memory until the user copies them."""

import tkinter as tk
from tkinter import messagebox, ttk

from desktop import Window, button, colors, label, row
from transform import OPERATIONS, differences


class Text(Window):
    def __init__(self):
        super().__init__("Text", "Plain text tools", 900, 585)
        self.operation = tk.StringVar(value=next(iter(OPERATIONS)))
        bar = row(self.body, pady=(0, 16))
        ttk.Combobox(
            bar,
            values=list(OPERATIONS),
            textvariable=self.operation,
            width=27,
            state="readonly",
        ).pack(side="left")
        button(bar, "Apply   →", self.apply, primary=True).pack(side="left", padx=10)
        button(bar, "Compare", self.compare).pack(side="right")
        button(bar, "Swap", self.swap).pack(side="right", padx=8)
        footer = row(self.body, side="bottom", pady=(16, 0))
        button(footer, "Paste input", self.paste).pack(side="left")
        button(footer, "Copy result", self.copy).pack(side="right")
        self.status = label(footer, "Both panes are editable.", color=colors.muted)
        self.status.pack(expand=True, pady=8)
        panes = tk.Frame(self.body, bg=colors.canvas)
        panes.pack(fill="both", expand=True)
        panes.columnconfigure((0, 1), weight=1, uniform="pane")
        panes.rowconfigure(0, weight=1)
        self.left = self.pane(panes, 0, "Input")
        self.right = self.pane(panes, 1, "Result")
        self.left.focus_set()
        self.bind("<Control-Return>", lambda _: self.apply())

    def pane(self, parent, index, title):
        frame = tk.Frame(parent, bg=colors.canvas)
        frame.grid(row=0, column=index, sticky="nsew", padx=(8, 0) if index else (0, 8))
        top = row(frame, pady=(0, 8))
        label(top, title, 12, bold=True).pack(side="left")
        count = label(top, "0 characters", color=colors.muted)
        count.pack(side="right")
        box = tk.Text(
            frame,
            wrap="word",
            undo=True,
            relief="flat",
            width=1,
            height=4,
            font=("Consolas", 11),
            padx=12,
            pady=12,
            spacing3=4,
            bg=colors.surface,
            fg=colors.text,
            insertbackground=colors.text,
            highlightthickness=2,
            highlightbackground=colors.border,
            highlightcolor=colors.focus,
        )
        bar = ttk.Scrollbar(frame, command=box.yview)
        bar.pack(side="right", fill="y")
        box.config(yscrollcommand=bar.set)
        box.pack(expand=True, fill="both")

        def update(_):
            if box.edit_modified():
                size = len(self.value(box))
                count.config(
                    text="1 character" if size == 1 else f"{size:,} characters"
                )
                box.edit_modified(False)

        box.bind("<<Modified>>", update)
        return box

    @staticmethod
    def value(widget):
        return widget.get("1.0", "end-1c")

    @staticmethod
    def replace(widget, text):
        widget.edit_separator()
        widget.replace("1.0", "end-1c", text)
        widget.edit_separator()

    def apply(self):
        try:
            result = OPERATIONS[self.operation.get()](self.value(self.left))
            result.encode("utf-8")
        except (ValueError, RecursionError) as exc:
            messagebox.showwarning("Check input", str(exc))
            return
        self.replace(self.right, result)
        self.status.config(text="Result updated. Ctrl+Z in the result pane to undo.")

    def compare(self):
        diff = differences(self.value(self.left), self.value(self.right))
        if not diff:
            self.status.config(text="Both panes are identical.")
            return
        view = tk.Toplevel(self, bg=colors.canvas)
        view.title("NBS Text · Differences")
        view.geometry("720x450")
        view.transient(self)
        view.bind("<Escape>", lambda _: view.destroy())
        bar = row(view, padx=16, pady=14)
        label(bar, "Changes from input to result", 13, bold=True).pack(side="left")
        button(bar, "Copy diff", lambda: self.copy(diff)).pack(side="right")
        pad = tk.Text(
            view,
            wrap="word",
            relief="flat",
            fg=colors.text,
            bg=colors.surface,
            font=("Consolas", 11),
            padx=14,
            pady=14,
        )
        pad.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        for marker, color in [
            ("-", colors.error),
            ("+", colors.positive),
            ("@", colors.muted),
        ]:
            pad.tag_configure(marker, foreground=color)
        for line in diff.splitlines(keepends=True):
            pad.insert("end", line, line[0])
        pad.config(state="disabled")
        view.grab_set()
        pad.focus_set()

    def swap(self):
        source, result = self.value(self.left), self.value(self.right)
        self.replace(self.left, result)
        self.replace(self.right, source)
        self.status.config(text="Panes swapped.")

    def paste(self):
        try:
            self.replace(self.left, self.clipboard_get())
        except tk.TclError:
            self.status.config(text="No text on the clipboard.")

    def copy(self, text=None):
        value = self.value(self.right) if text is None else text
        if not value:
            self.status.config(text="Nothing to copy.")
            return
        self.clipboard_clear()
        self.clipboard_append(value)
        self.status.config(text=f"Copied {len(value):,} characters.")


if __name__ == "__main__":
    Text().run()
