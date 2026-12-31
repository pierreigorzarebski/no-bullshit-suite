"""NBS Learn — a local flashcard library with a daily review queue."""

import csv
import sqlite3
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, ttk

from cards import Library, intervals
from desktop import Window, button, colors, data_directory, entry, label, row, table


class Learn(Window):
    def __init__(self):
        super().__init__("Learn", "Spaced repetition", 820, 600)
        self.library = Library(data_directory("Learn") / "cards.db")
        self.deck = None
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.home()

    def close(self):
        # The suite can keep running after Learn closes.
        self.library.db.close()
        self.destroy()

    def clear(self):
        for widget in self.body.winfo_children():
            widget.destroy()
        self.unbind("<space>")
        self.unbind("<<AppearanceChanged>>")

    def home(self):
        self.clear()
        decks = sorted({card["deck"] for card in self.library.cards()})
        if self.deck not in decks:
            self.deck = None
        bar = row(self.body, pady=(0, 16))
        selection = ttk.Combobox(
            bar, values=["All decks", *decks], state="readonly", width=22
        )
        selection.current(0 if not self.deck else decks.index(self.deck) + 1)
        selection.pack(side="left")

        def select(_):
            self.deck = [None, *decks][selection.current()]
            self.home()

        selection.bind("<<ComboboxSelected>>", select)

        cards = self.library.cards(self.deck)
        now = datetime.now().isoformat()
        due = [card for card in cards if card["due"] <= now]
        button(bar, "+  New card", self.edit, primary=not cards).pack(side="right")
        panel = row(self.body, colors.surface, pady=(0, 20))
        if due:
            message = "1 card due" if len(due) == 1 else f"{len(due)} cards due"
        else:
            message = "All caught up" if cards else "Start your first deck"
        label(panel, message, 18, bold=True).pack(side="left", padx=18, pady=20)
        if cards:
            button(
                panel,
                "Start review   →" if due else "Refresh",
                lambda: self.study(due[0]) if due else self.home(),
                primary=bool(due),
            ).pack(side="right", padx=18)
        else:
            label(panel, "Add a question or import a CSV.", color=colors.muted).pack(
                side="right", padx=18
            )
        footer = row(self.body, side="bottom", pady=(16, 0))
        button(footer, "Import CSV", lambda: self.transfer(True)).pack(side="left")
        button(footer, "Export all", lambda: self.transfer(False)).pack(
            side="left", padx=8
        )
        label(
            footer,
            "1 card" if len(cards) == 1 else f"{len(cards)} cards",
            color=colors.muted,
        ).pack(side="right")
        tree = table(self.body, [("Question", 380), ("Deck", 140), ("Due", 150)])
        for i, card in enumerate(cards):
            due_text = (
                "Now" if card["due"] <= now else card["due"][:16].replace("T", "  ")
            )
            tree.insert(
                "",
                "end",
                iid=str(i),
                values=(" ".join(card["front"].split()), card["deck"], due_text),
            )

        def edit_selected(_):
            if tree.selection():
                self.edit(cards[int(tree.selection()[0])])

        tree.bind("<Double-1>", edit_selected)
        tree.bind("<Return>", edit_selected)

    def transfer(self, importing):
        dialog = (
            filedialog.askopenfilename if importing else filedialog.asksaveasfilename
        )
        path = dialog(filetypes=[("CSV", "*.csv")], defaultextension=".csv")
        if not path:
            return
        try:
            if importing:
                with open(path, encoding="utf-8-sig", newline="") as stream:
                    count = self.library.load(stream)
                self.deck = None
                self.home()
                messagebox.showinfo(
                    "Import", f"Added {count} cards. Existing questions were kept."
                )
            else:
                with open(path, "w", encoding="utf-8", newline="") as stream:
                    self.library.export(stream)
        except (OSError, ValueError, csv.Error, sqlite3.Error) as exc:
            messagebox.showerror("CSV", str(exc))

    def edit(self, card=None):
        self.clear()
        deck = tk.StringVar(value=card["deck"] if card else (self.deck or "General"))
        label(self.body, "Deck", bold=True).pack(anchor="w", pady=(0, 6))
        entry(self.body, deck).pack(fill="x", ipady=5)
        footer = row(self.body, side="bottom", pady=(18, 0))
        fields = []
        for key, title in [("front", "Question"), ("back", "Answer")]:
            label(self.body, title, bold=True).pack(anchor="w", pady=(12, 5))
            box = tk.Text(
                self.body,
                height=3,
                insertbackground=colors.text,
                relief="flat",
                wrap="word",
                padx=12,
                pady=8,
                fg=colors.text,
                bg=colors.surface,
                font=("Segoe UI", 12),
                undo=True,
                highlightbackground=colors.border,
                highlightcolor=colors.focus,
                highlightthickness=1,
            )
            box.pack(fill="both", expand=True)
            if card:
                box.insert("1.0", card[key])
            fields.append(box)
        fields[0].focus_set()

        def save():
            try:
                self.library.save(
                    deck.get(),
                    *(box.get("1.0", "end-1c") for box in fields),
                    card_id=card["id"] if card else None,
                )
            except sqlite3.IntegrityError:
                return messagebox.showwarning(
                    "Duplicate", "That question already exists in this deck."
                )
            except ValueError as exc:
                return messagebox.showwarning("Check the card", str(exc))
            self.deck = deck.get().strip()
            self.home()

        def remove():
            if messagebox.askyesno(
                "Delete card", "Delete this card and its review history?"
            ):
                self.library.remove(card["id"])
                self.home()

        button(footer, "Save card", save, primary=True).pack(side="right")
        button(footer, "Cancel", self.home).pack(side="right", padx=8)
        if card:
            button(footer, "Delete", remove).pack(side="left")

    def study(self, card):
        self.clear()
        top = row(self.body, pady=(0, 16))
        label(top, card["deck"], 12, bold=True, color=colors.focus).pack(side="left")
        button(top, "End review", self.home).pack(side="right")
        actions = row(self.body, side="bottom", pady=(18, 0))
        page = tk.Text(
            self.body,
            wrap="word",
            bg=colors.surface,
            fg=colors.text,
            relief="flat",
            padx=22,
            pady=20,
            font=("Segoe UI", 16),
        )
        page.pack(fill="both", expand=True)
        page.insert("end", card["front"])
        page.configure(state="disabled")

        def rate(rating):
            now = datetime.now()
            self.library.review(card, rating, now)
            cards = self.library.cards(self.deck)
            if cards and cards[0]["due"] <= now.isoformat():
                self.study(cards[0])
            else:
                self.home()

        def reveal(event=None):
            self.unbind("<space>")
            show.destroy()
            page.configure(state="normal")

            def recolor(_=None):
                page.tag_configure("answer", foreground=colors.positive)

            recolor()
            self.bind("<<AppearanceChanged>>", recolor)
            page.insert("end", "\n\n" + card["back"], "answer")
            page.see("end")
            page.configure(state="disabled")
            for name, minutes in intervals(card["interval"]).items():
                span = "10 min" if minutes < 1440 else f"{min(3650, minutes // 1440)} d"
                button(
                    actions,
                    f"{name}  ·  {span}",
                    lambda r=name: rate(r),
                    primary=name == "Good",
                ).pack(side="left", expand=True, fill="x", padx=3)

        show = button(actions, "Show answer     ·     Space", reveal, primary=True)
        show.pack(fill="x")
        self.bind("<space>", reveal)


if __name__ == "__main__":
    Learn().run()
