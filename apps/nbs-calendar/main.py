"""Local agenda, minute reminders and deliberate calendar transfers."""

import calendar
import tkinter as tk
from datetime import date, datetime, timedelta
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog

from agenda import LIMIT, dav, decode, due, encode, make
from desktop import button, colors, label, row, table
from kit import Panel, action, card, choice, field, read, save, selection


class Calendar(Panel):
    def __init__(self, folder=None):
        super().__init__("Calendar", "Events and tasks", folder, 1090, 710)
        self.file = self.directory / "agenda.json"
        self.items = read(self.file, {})
        self.day = date.today()
        self.editing = None
        top = row(self.body, pady=(0, 12))
        action(top, "‹", lambda: self.month(-1))
        action(top, "Today", lambda: self.pick(date.today()))
        action(top, "›", lambda: self.month(1))
        self.caption = label(top, "", 16, bold=True)
        self.caption.pack(side="left", padx=9)
        action(top, "CalDAV", self.transfer, side="right")
        action(top, "Export", self.export, side="right")
        action(top, "Import", self.load, side="right")
        form = card(self.body, side="bottom", fill="x", pady=(14, 0))
        self.subject = tk.StringVar()
        self.time = tk.StringVar(value="09:00")
        self.kind = tk.StringVar(value="Event")
        self.lead = tk.StringVar(value="10 min")
        self.day_name = label(form, "", 12, bold=True)
        self.day_name.pack(anchor="w", pady=(0, 8))
        bar = row(form)
        choice(bar, self.kind, ("Event", "Task"), 8)
        field(bar, self.subject, 15, True).bind("<Return>", lambda _: self.add())
        field(bar, self.time, 6)
        label(bar, "Remind", color=colors.muted).pack(side="left", padx=(0, 6))
        choice(
            bar, self.lead, ("Off", "0 min", "5 min", "10 min", "30 min", "60 min"), 9
        )
        self.submit = action(bar, "Add", self.add, True)
        action(bar, "Clear", self.reset)
        self.gridbox = card(
            self.body, side="left", fill="both", expand=True, padx=(0, 14)
        )
        pane = card(self.body, side="right", fill="both", expand=True)
        label(pane, "Agenda", 15, bold=True).pack(anchor="w", pady=(0, 10))
        actions = row(pane, side="bottom", pady=(12, 0))
        action(actions, "Edit", self.edit)
        action(actions, "Done / reopen", self.toggle)
        action(actions, "Remove", self.remove)
        self.listing = table(
            pane, [("Time", 68), ("Item", 218), ("Type", 72)], height=4
        )
        self.listing.bind("<Double-1>", lambda _: self.edit())
        self.refresh()
        self.status.set(
            "Reminders run while Calendar is open. Times use this PC’s clock."
        )
        self.after(1100, self.check)

    def month(self, offset):
        point = self.day.replace(day=1) + timedelta(days=32 if offset > 0 else -1)
        self.pick(point.replace(day=1))

    def pick(self, day):
        self.day = day
        self.refresh()

    def refresh(self):
        day = self.day
        self.caption.configure(text=day.strftime("%B %Y"))
        self.day_name.configure(text=day.strftime("%A, %d %B"))
        self.listing.delete(*self.listing.get_children())
        dates = set()
        for uid, item in sorted(self.items.items(), key=lambda x: x[1]["when"]):
            stamp = datetime.fromisoformat(item["when"])
            dates.add(stamp.date())
            if stamp.date() == day:
                self.listing.insert(
                    "",
                    "end",
                    iid=uid,
                    values=(
                        stamp.strftime("%H:%M"),
                        item["title"],
                        "Done" if item["done"] else item["kind"],
                    ),
                )
        panel = self.gridbox
        for widget in panel.winfo_children():
            widget.destroy()
        for i, name in enumerate(calendar.day_abbr):
            label(panel, name, bold=True, color=colors.muted).grid(
                row=0, column=i, pady=(0, 6)
            )
            panel.columnconfigure(i, weight=1, uniform="week")
        for i, week in enumerate(
            calendar.Calendar().monthdatescalendar(day.year, day.month), 1
        ):
            panel.rowconfigure(i, weight=1)
            for j, d in enumerate(week):
                caption = str(d.day) + (" •" if d in dates else "")
                cell = button(
                    panel, caption, lambda value=d: self.pick(value), primary=d == day
                )
                cell.configure(padx=4, pady=4, width=4)
                if d != day and d.month != day.month:
                    cell.configure(fg=colors.muted)
                cell.grid(row=i, column=j, sticky="nsew", padx=2, pady=2)

    def persist(self, data):
        try:
            save(self.file, data)
        except OSError as exc:
            self.status.set(str(exc))
            return False
        self.items = data
        self.refresh()
        return True

    def reset(self):
        self.subject.set("")
        self.editing = None
        self.submit.configure(text="Add")

    def add(self):
        try:
            stamp = datetime.strptime(f"{self.day} {self.time.get()}", "%Y-%m-%d %H:%M")
            lead = self.lead.get()
            item = make(
                self.subject.get(),
                stamp,
                self.kind.get(),
                None if lead == "Off" else int(lead.split()[0]),
                self.editing,
            )
            if self.persist({**self.items, item["uid"]: item}):
                self.reset()
                self.status.set("Saved locally.")
        except ValueError as exc:
            self.status.set(str(exc))

    def edit(self):
        if uid := selection(self.listing):
            item = self.items[uid]
            self.editing = uid
            self.time.set(item["when"][-5:])
            self.kind.set(item["kind"])
            self.lead.set("Off" if item["lead"] is None else f"{item['lead']} min")
            self.subject.set(item["title"])
            self.submit.configure(text="Save")

    def toggle(self):
        if uid := selection(self.listing):
            item = self.items[uid]
            self.persist({**self.items, uid: {**item, "done": not item["done"]}})

    def remove(self):
        if (
            (uid := selection(self.listing))
            and messagebox.askyesno("Remove local item", self.items[uid]["title"])
            and (
                self.persist({k: v for k, v in self.items.items() if k != uid})
                and uid == self.editing
            )
        ):
            self.reset()

    def check(self):
        now = datetime.now()
        pending = [v for v in self.items.values() if due(v, now)]
        if pending:
            data = dict(self.items)
            for item in pending:
                data[item["uid"]] = {**item, "alerted": True}
            if self.persist(data):
                messagebox.showinfo(
                    "Calendar reminder",
                    "\n".join(
                        i["when"].replace("T", " ") + "   " + i["title"]
                        for i in pending[:10]
                    ),
                )
        self.after(15000, self.check)

    def merge(self, result):
        items, skipped = result
        fresh = {i["uid"]: i for i in items if i["uid"] not in self.items}
        if self.persist({**self.items, **fresh}):
            self.status.set(
                f"Added {len(fresh)}   ·   Already present {len(items) - len(fresh)}   ·   Unsupported {skipped}"
            )

    def load(self):
        if name := filedialog.askopenfilename(filetypes=[("Calendar", "*.ics")]):
            try:
                if Path(name).stat().st_size > LIMIT:
                    raise ValueError("Choose a calendar smaller than 6 MiB.")
                self.merge(decode(Path(name).read_text(encoding="utf-8-sig")))
            except (OSError, ValueError) as exc:
                self.status.set(str(exc))

    def export(self):
        if name := filedialog.asksaveasfilename(
            defaultextension=".ics", filetypes=[("Calendar", "*.ics")]
        ):
            try:
                Path(name).write_bytes(encode(self.items.values()))
                self.status.set("Exported all events and tasks.")
            except OSError as exc:
                self.status.set(str(exc))

    def transfer(self):
        if self.working:
            return
        selected = self.items.get(selection(self.listing))
        send = False
        if selected:
            send = messagebox.askyesnocancel(
                "CalDAV",
                f"Publish “{selected['title']}” as a new item?\nChoose No to import from a calendar instead.",
            )
            if send is None:
                return
        address = simpledialog.askstring(
            "CalDAV",
            "HTTPS calendar collection URL"
            if send
            else "Import from HTTPS calendar collection URL",
        )
        if not address:
            return
        user = simpledialog.askstring("CalDAV", "Username")
        if not user:
            return
        password = simpledialog.askstring(
            "CalDAV", "App password for this request only", show="•"
        )
        if password:
            self.task(
                lambda: dav(address, user, password, selected if send else None),
                (lambda _: self.status.set("Published one item."))
                if send
                else self.merge,
                "Contacting calendar…",
            )


if __name__ == "__main__":
    Calendar().run()
