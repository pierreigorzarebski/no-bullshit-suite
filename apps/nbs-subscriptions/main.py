"""A manual local renewal ledger. No financial accounts or background service."""

import sqlite3
import tkinter as tk
from datetime import date
from decimal import Decimal
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from desktop import Window, button, colors, data_directory, entry, label, row, table
from ledger import FREQUENCIES, Ledger, Plan, money, totals


class Subscriptions(Window):
    def __init__(self):
        super().__init__("Subscriptions", "Renewal tracker", 940, 615)
        self.book = Ledger(data_directory("Subscriptions") / "plans.db")
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.current = date.today()
        self.currency = tk.StringVar()
        self.only_due = tk.BooleanVar()
        self.home()
        self.after(30_000, self.midnight)

    def close(self):
        self.book.db.close()
        self.destroy()

    def midnight(self):
        # Don't disrupt an open edit form when the local calendar rolls over.
        if self.current != date.today() and self.listing.winfo_exists():
            self.home()
        self.after(30_000, self.midnight)

    def clear(self):
        for widget in self.body.winfo_children():
            widget.destroy()

    def home(self):
        self.clear()
        self.current = date.today()
        self.plans = self.book.read()
        costs = totals(self.plans.values())
        if self.currency.get() not in costs:
            self.currency.set(next(iter(costs), ""))
        reminders = sum(
            p.remaining(self.current) <= p.notice for p in self.plans.values()
        )
        overview = row(self.body, colors.surface, pady=(0, 18))
        left = tk.Frame(overview, bg=colors.surface)
        left.pack(side="left", padx=18, pady=14)
        label(left, "Estimated yearly cost", color=colors.muted).pack(anchor="w")
        amount = label(left, size=19, bold=True)
        amount.pack(anchor="w")

        def update_total(_=None):
            code = self.currency.get()
            amount.config(
                text=f"{code}  {money(costs[code])}" if code else "No plans yet"
            )

        update_total()
        if len(costs) > 1:
            picker = ttk.Combobox(
                overview,
                values=list(costs),
                textvariable=self.currency,
                width=6,
                state="readonly",
            )
            picker.pack(side="left")
            picker.bind("<<ComboboxSelected>>", update_total)
        button(overview, "+  Add plan", self.edit, primary=True).pack(
            side="right", padx=18
        )
        bar = row(self.body, pady=(0, 12))
        summary = "1 reminder" if reminders == 1 else f"{reminders} reminders"
        label(bar, summary, 12, bold=True).pack(side="left")
        label(bar, f"   /   {len(self.plans)} plans", color=colors.muted).pack(
            side="left"
        )
        ttk.Checkbutton(
            bar, variable=self.only_due, text="Reminders only", command=self.refresh
        ).pack(side="right")
        footer = row(self.body, side="bottom", pady=(14, 0))
        button(footer, "Import", lambda: self.transfer(True)).pack(side="left")
        button(footer, "Export", lambda: self.transfer(False)).pack(side="left", padx=8)
        self.renew_button = button(footer, "Mark renewed", self.renew)
        self.renew_button.pack(side="right")
        self.edit_button = button(footer, "Edit", self.edit_selected)
        self.edit_button.pack(side="right", padx=8)
        self.listing = table(
            self.body,
            [
                ("Service", 215),
                ("Price", 140),
                ("Cycle", 115),
                ("Next renewal", 145),
                ("Reminder", 165),
            ],
        )
        self.listing.bind("<Double-1>", self.edit_selected)
        self.listing.bind("<Return>", self.edit_selected)
        self.listing.bind("<<TreeviewSelect>>", self.selection)
        self.bind("<<AppearanceChanged>>", self.tags)
        self.refresh()

    def tags(self, _=None):
        if self.listing.winfo_exists():
            self.listing.tag_configure("late", foreground=colors.error)

    def selection(self, _=None):
        state = "normal" if self.listing.selection() else "disabled"
        self.edit_button.configure(state=state)
        self.renew_button.configure(state=state)

    def refresh(self):
        self.tags()
        self.listing.delete(*self.listing.get_children())
        for key, p in self.plans.items():
            days = p.remaining(self.current)
            if self.only_due.get() and days > p.notice:
                continue
            if days < 0:
                note = f"{-days} days overdue" if days != -1 else "1 day overdue"
            elif days == 0:
                note = "Due today"
            elif days <= p.notice:
                note = "Due tomorrow" if days == 1 else f"Due in {days} days"
            else:
                note = "—"
            self.listing.insert(
                "",
                "end",
                iid=str(key),
                values=(
                    p.name,
                    f"{p.currency}  {money(Decimal(p.price))}",
                    p.cycle,
                    p.due,
                    note,
                ),
                tags=("late",) if days < 0 else (),
            )
        self.selection()

    def edit_selected(self, _=None):
        if self.listing.selection():
            self.edit(int(self.listing.selection()[0]))

    def renew(self):
        if not self.listing.selection():
            return
        key = int(self.listing.selection()[0])
        try:
            plan = self.plans[key].renewed()
            if messagebox.askyesno(
                "Mark renewed", f"Move the next renewal of {plan.name} to {plan.due}?"
            ):
                self.book.save(plan, key)
                self.home()
        except (ValueError, OverflowError, sqlite3.Error) as exc:
            messagebox.showerror("Could not renew", str(exc))

    def edit(self, key=None):
        self.clear()
        old = self.plans.get(key)
        label(self.body, "Edit plan" if old else "Add a plan", 18, bold=True).pack(
            anchor="w"
        )
        form = tk.Frame(self.body, bg=colors.canvas)
        form.pack(fill="x", pady=12)
        form.columnconfigure((0, 1), weight=1, uniform="field")
        values = {}
        defaults = {
            "name": "",
            "price": "",
            "currency": self.currency.get() or "EUR",
            "cycle": "Monthly",
            "due": date.today().isoformat(),
            "notice": "7",
        }
        fields = [
            "Service",
            "Price per renewal",
            "Currency code",
            "Billing cycle",
            "Next renewal  ·  YYYY-MM-DD",
            "Remind me this many days before",
        ]
        for i, (name, default) in enumerate(defaults.items()):
            v = values[name] = tk.StringVar(value=getattr(old, name, default))
            y, x = divmod(i, 2)
            cell = tk.Frame(form, bg=colors.canvas)
            cell.grid(
                row=y, column=x, sticky="ew", pady=9, padx=(0, 16) if x == 0 else 0
            )
            label(cell, fields[i], bold=True).pack(anchor="w", pady=(0, 5))
            if name == "cycle":
                box = ttk.Combobox(
                    cell, textvariable=v, state="readonly", values=list(FREQUENCIES)
                )
            else:
                box = entry(cell, v)
            box.pack(fill="x", ipady=5 if name != "cycle" else 0)
            if not i:
                box.focus_set()
        label(
            self.body,
            "Reminders appear here while the app is open. Mark renewals manually after you pay.",
            color=colors.muted,
        ).pack(anchor="w", pady=8)

        def save():
            data = {k: v.get().strip() for k, v in values.items()}
            try:
                data["currency"] = data["currency"].upper()
                data["notice"] = int(data["notice"])
                if old and old.due == data["due"] and old.cycle == data["cycle"]:
                    data["anchor"] = old.anchor
                self.book.save(Plan(**data), key)
            except sqlite3.IntegrityError:
                return messagebox.showwarning(
                    "Service already exists", "Use a distinct service name."
                )
            except (ValueError, sqlite3.Error) as exc:
                return messagebox.showwarning("Check this plan", str(exc))
            self.only_due.set(False)
            self.home()

        def delete():
            if messagebox.askyesno(
                "Remove from tracker",
                f"Remove {old.name} from this tracker? This cannot cancel the actual service.",
            ):
                self.book.remove(key)
                self.home()

        bar = row(self.body, side="bottom")
        button(bar, "Save plan", save, primary=True).pack(side="right")
        button(bar, "Cancel", self.home).pack(side="right", padx=8)
        if old:
            button(bar, "Remove plan", delete).pack(side="left")

    def transfer(self, importing):
        dialog = (
            filedialog.askopenfilename if importing else filedialog.asksaveasfilename
        )
        path = dialog(filetypes=[("NBS plans", "*.json")], defaultextension=".json")
        if not path:
            return
        try:
            if importing:
                count = self.book.load(Path(path).read_text(encoding="utf-8-sig"))
                self.only_due.set(False)
                self.home()
                messagebox.showinfo(
                    "Import complete",
                    f"Added {count} plans. Existing services were kept.",
                )
            else:
                Path(path).write_text(self.book.export(), encoding="utf-8")
        except (OSError, ValueError, TypeError, AttributeError, sqlite3.Error) as exc:
            messagebox.showerror("Could not transfer plans", str(exc))


if __name__ == "__main__":
    Subscriptions().run()
