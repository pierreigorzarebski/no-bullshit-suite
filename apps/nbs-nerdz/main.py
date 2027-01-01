"""Nerdz Messenger. Only a deliberate pairing action opens a network socket."""

import sqlite3
import tkinter as tk
from queue import Empty
from tkinter import messagebox, simpledialog, ttk

from calls import Call
from conversations import SELF, SERVICE, Conversation, Inbox, nickname
from desktop import FONT, Window, button, colors, data_directory, entry, label, row
from lan import endpoint, interfaces
from pairing import Session
from panels import Action, Threads, Timeline, avatar


class NerdzMessenger(Window):
    def __init__(self, folder=None):
        super().__init__("Nerdz Messenger", "Direct messages", 1110, 794)
        self.folder = folder or data_directory("Nerdz")
        self.folder.mkdir(parents=True, exist_ok=True)
        self.db = Inbox(self.folder / "inbox.db")
        self.peer = None
        self.contacts = self.db.chats()
        self.history = []
        self.online = {}
        self.active_call = None
        self.links = {}
        self.last_error = ""
        self.pending = None
        self.starred = False
        self.limit = 100
        self.filter, self.query, self.address, self.alias, self.host = (
            tk.StringVar() for _ in range(5)
        )
        self.alias.set(self.db.name)
        self.status = tk.StringVar()
        self.actions = []
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Control-f>", lambda _: self.find())
        self.bind("<Control-n>", lambda _: self.pair())
        self.bind("<<AppearanceChanged>>", lambda _: self.recolor())
        self.shell = tk.Frame(self.body, bg=colors.border, padx=1, pady=1)
        self.shell.pack(fill="both", expand=True)
        self.side = tk.Frame(self.shell, bg=colors.surface, width=int(self.scale * 300))
        self.side.pack(side="left", fill="y", padx=(0, 1))
        self.side.pack_propagate(False)
        self.right = tk.Frame(self.shell, bg=colors.canvas)
        self.right.pack(side="left", expand=True, fill="both")
        self.thread = tk.Frame(self.right, bg=colors.canvas)
        self.thread.pack(fill="both", expand=True)
        self.dialog = tk.Frame(self.right, bg=colors.surface)
        self.sidebar()
        self.build_thread()
        self.select(SELF)
        self.after(90, self.poll)

    def action(self, parent, symbol, callback, caption="", primary=False, side="right"):
        item = Action(parent, symbol, callback, self.scale, caption, primary)
        item.pack(side=side, padx=2)
        self.actions.append(item)
        return item

    def sidebar(self):
        top = row(self.side, padx=16, pady=(20, 18))
        self.action(top, "plus", self.pair, "Pair", True)
        label(top, "Messages", 17, bold=True).pack(side="left")
        filterbar = row(self.side, padx=16, pady=(0, 18))
        search = entry(filterbar, self.filter)
        search.pack(fill="x", expand=True, ipady=6)
        self.placeholder(search, self.filter, "Find a conversation")
        self.filter.trace_add("write", lambda *_: self.threads.paint())
        self.divider(self.side, "bottom")
        profile = row(self.side, side="bottom", pady=14, padx=14)
        self.me = self.badge(profile)
        self.action(profile, "edit", self.profile)
        details = tk.Frame(profile, bg=colors.surface)
        details.pack(side="left", fill="x", expand=True)
        self.alias_view = label(details, bold=True, anchor="w")
        self.alias_view.pack(fill="x")
        label(details, "My profile", 9, color=colors.muted).pack(anchor="w")
        self.divider(self.side, "bottom")
        self.threads = Threads(self.side, self)
        self.threads.pack(fill="both", expand=True)
        self.show_profile()

    @staticmethod
    def divider(parent, side="top"):
        tk.Frame(parent, bg=colors.border, height=1).pack(fill="x", side=side)

    def badge(self, parent):
        size = round(46 * self.scale)
        view = tk.Canvas(
            parent, width=size, height=size, highlightthickness=0, bg=parent["bg"]
        )
        view.pack(side="left", padx=(0, 11))
        return view

    def placeholder(self, box, var, text):
        prompt = label(box.master, text, color=colors.muted)
        prompt.configure(bg=colors.surface)

        def sync(*_):
            if var.get() or self.focus_get() is box:
                prompt.place_forget()
            else:
                prompt.place(in_=box, x=10, rely=0.5, anchor="w")

        prompt.bind("<Button-1>", lambda _: box.focus_set())
        var.trace_add("write", sync)
        box.bind("<FocusIn>", sync)
        box.bind("<FocusOut>", sync)
        sync()

    def build_thread(self):
        header = row(self.thread, colors.surface)
        top = row(header, padx=20, pady=14)
        self.face = self.badge(top)
        self.more = self.action(top, "more", self.options)
        self.favorite = self.action(top, "star", self.favorites)
        self.action(top, "search", self.find)
        self.phone = button(top, "Call", self.dial)
        names = tk.Frame(top, bg=colors.surface)
        self.names = names
        names.pack(side="left", fill="x", expand=True)
        self.heading_label = label(names, size=13, bold=True, anchor="w")
        self.heading_label.pack(fill="x")
        self.subtitle = label(names, size=9, color=colors.muted, anchor="w")
        self.subtitle.pack(fill="x", pady=(2, 0))
        self.divider(self.thread)
        self.lookup = tk.Frame(self.thread, bg=colors.surface)
        self.findbox = entry(self.lookup, self.query)
        self.findbox.pack(side="left", expand=True, fill="x", ipady=6, padx=16, pady=10)
        self.findbox.bind("<Escape>", lambda _: self.find())
        self.query.trace_add("write", lambda *_: self.refresh())
        self.action(self.lookup, "close", self.find)
        foot = row(self.thread, colors.surface, side="bottom")
        self.divider(foot)
        line = row(foot, padx=18, pady=(14, 4))
        self.submit = self.action(line, "send", self.send_text, "Save", True)
        self.pad = tk.Text(
            line,
            font=(FONT, 11),
            height=2,
            wrap="word",
            undo=True,
            relief="flat",
            bd=0,
            padx=10,
            pady=8,
            fg=colors.text,
            bg=colors.surface,
            insertbackground=colors.text,
            highlightbackground=colors.border,
            highlightcolor=colors.focus,
            highlightthickness=1,
        )
        self.pad.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.pad.bind("<Return>", self.enter)
        bottom = row(foot, padx=20, pady=(3, 11))
        label(bottom, "Shift + Enter for a new line", 9, color=colors.muted).pack(
            side="right"
        )
        label(
            bottom, textvariable=self.status, size=9, anchor="w", color=colors.muted
        ).pack(side="left", fill="x", expand=True)
        self.content = tk.Frame(self.thread, bg=colors.canvas)
        self.content.pack(fill="both", expand=True)
        self.timeline = Timeline(self.content, self)
        self.scroll = ttk.Scrollbar(self.content, command=self.timeline.yview)
        self.timeline.configure(yscrollcommand=self.scrolled)
        self.timeline.bind("<Map>", self.visible)
        self.timeline.pack(side="left", expand=True, fill="both")

    def visible(self, _):
        self.db.read(self.peer)
        self.refresh()

    def scrolled(self, first, last):
        if float(first) <= 0 and float(last) >= 1:
            self.scroll.pack_forget()
        else:
            self.scroll.pack(side="right", fill="y", before=self.timeline)
        self.scroll.set(first, last)

    def show_profile(self):
        name = self.db.name or "You"
        self.alias_view.configure(text=name)
        self.me.delete("all")
        avatar(
            self.me, "local", name, 23 * self.scale, 23 * self.scale, 21 * self.scale
        )

    def profile(self):
        name = simpledialog.askstring(
            "My profile",
            "Display name for new pairings",
            parent=self,
            initialvalue=self.db.name,
        )
        if name is not None:
            try:
                self.db.rename(name)
                self.alias.set(self.db.name)
                self.show_profile()
            except ValueError as exc:
                messagebox.showerror("Profile", str(exc), parent=self)

    def recolor(self):
        for action in self.actions:
            action.paint()
        self.show_profile()
        self.refresh()

    def refresh(self, bottom=False):
        self.contacts = self.db.chats()
        item = next(c for c in self.contacts if c["peer"] == self.peer)
        self.threads.paint()
        self.face.delete("all")
        live = self.peer in self.online
        if live and getattr(self.links.get(self.online[self.peer]), "can_call", False):
            self.phone.pack(side="right", before=self.names, padx=6)
        else:
            self.phone.pack_forget()
        avatar(
            self.face,
            self.peer,
            item["name"],
            23 * self.scale,
            23 * self.scale,
            21 * self.scale,
            live,
        )
        self.heading_label.configure(text=item["name"])
        text = (
            "Local notes   ·   Only on this PC"
            if self.peer == SELF
            else ("Connected" if live else "Offline")
            + "   ·   "
            + self.peer[:12].upper()
        )
        self.subtitle.configure(text=text, fg=colors.positive if live else colors.muted)
        self.history = self.db.history(
            self.peer, self.query.get(), self.starred, self.limit
        )
        self.timeline.paint(bottom)

    def save_draft(self):
        if self.peer is not None:
            self.db.draft(self.peer, self.pad.get("1.0", "end-1c"))

    def select(self, peer):
        if self.active_call:
            return
        if self.pending:
            self.notice("Finish or cancel pairing before switching chats.")
            return
        self.dialog.pack_forget()
        self.thread.pack(fill="both", expand=True)
        self.save_draft()
        self.peer = peer
        self.limit = 100
        self.db.read(peer)
        self.starred = self.favorite.chosen = False
        self.favorite.paint()
        self.lookup.pack_forget()
        self.query.set("")
        self.refresh(True)
        draft = next(c["draft"] for c in self.contacts if c["peer"] == peer)
        self.pad.delete("1.0", "end")
        self.pad.insert("1.0", draft)
        self.pad.edit_reset()
        self.submit.caption = "Save" if peer == SELF else "Send"
        self.submit.paint()
        self.status.set(
            "Right-click a message for actions"
            if peer == SELF or peer in self.online
            else "Pair again to send to this device"
        )
        if self.winfo_ismapped():
            self.pad.focus_set()

    def find(self):
        if self.active_call or self.dialog.winfo_manager():
            return
        if self.lookup.winfo_manager():
            self.lookup.pack_forget()
            self.query.set("")
            self.pad.focus_set()
        else:
            self.lookup.pack(before=self.content, fill="x")
            self.findbox.focus_set()

    def favorites(self):
        self.starred = not self.starred
        self.favorite.chosen = self.starred
        self.favorite.paint()
        self.status.set("Starred messages only" if self.starred else "All messages")
        self.refresh(True)

    def older(self):
        self.limit += 100
        self.refresh()
        self.timeline.yview_moveto(0)

    def copy(self, text):
        self.clipboard_clear()
        self.clipboard_append(text)
        self.status.set("Copied")

    def menu(self, event, item):
        menu = tk.Menu(self, tearoff=False)

        def star():
            self.db.star(item["rowid"])
            self.refresh()

        def remove():
            if messagebox.askyesno(
                "Delete locally?",
                "Remove this message from this computer?",
                parent=self,
            ):
                self.db.delete(item["rowid"])
                self.refresh()

        menu.add_command(label="Copy", command=lambda: self.copy(item["body"]))
        menu.add_command(
            label="Remove star" if item["starred"] else "Star message", command=star
        )
        menu.add_separator()
        menu.add_command(label="Delete for me", command=remove)
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.destroy()

    def options(self):
        menu = tk.Menu(self, tearoff=False)
        menu.add_command(label="Search messages    Ctrl+F", command=self.find)
        menu.add_command(
            label="Show all" if self.starred else "Starred only", command=self.favorites
        )
        if self.peer != SELF:
            menu.add_separator()
            if self.peer in self.online:
                menu.add_command(
                    label="Disconnect", command=self.online[self.peer].stop
                )
            else:
                menu.add_command(label="Pair a device", command=self.pair)
            menu.add_command(label="Forget conversation…", command=self.forget)
        try:
            menu.tk_popup(
                self.more.winfo_rootx() - 110,
                self.more.winfo_rooty() + self.more.winfo_height(),
            )
        finally:
            menu.destroy()

    def forget(self):
        if not messagebox.askyesno(
            "Forget conversation?",
            "Disconnect and remove local messages and drafts for this device?",
            parent=self,
        ):
            return
        peer = self.peer
        if session := self.online.pop(peer, None):
            self.links.pop(session, None)
            session.stop()
        self.select(SELF)
        self.db.forget(peer)
        self.refresh()

    def enter(self, event):
        if event.state & 1:
            return None
        self.send_text()
        return "break"

    def send_text(self):
        text = self.pad.get("1.0", "end-1c").strip()
        if not text:
            return
        session = self.online.get(self.peer)
        if self.peer != SELF and not session:
            self.status.set("Offline. Pair with this device to send.")
            return
        try:
            token = self.db.append(self.peer, text)
            if session:
                self.links[session].post(token, text)
        except (ValueError, sqlite3.Error) as exc:
            self.status.set(str(exc))
            return
        self.pad.delete("1.0", "end")
        self.pad.edit_reset()
        self.query.set("")
        self.starred = self.favorite.chosen = False
        self.favorite.paint()
        self.status.set(
            "Saved locally"
            if not session
            else "Double tick means saved on the other device"
        )
        self.refresh(True)
        self.pad.focus_set()

    def stage(self, title, tip):
        self.thread.pack_forget()
        for child in self.dialog.winfo_children():
            child.destroy()
        self.dialog.pack(fill="both", expand=True)
        top = row(self.dialog, padx=28, pady=(30, 6))
        label(top, title, 17, bold=True).pack(side="left")
        button(top, "Cancel", self.leave).pack(side="right")
        label(
            self.dialog,
            tip,
            justify="left",
            wraplength=int(520 * self.scale),
            color=colors.muted,
        ).pack(anchor="w", padx=28, pady=(4, 16))
        self.hint = label(
            self.dialog,
            color=colors.muted,
            wraplength=int(510 * self.scale),
            justify="left",
        )
        self.hint.pack(side="bottom", anchor="w", padx=28, pady=22)

    def notice(self, text):
        if self.dialog.winfo_manager():
            self.hint.configure(text=text)
        else:
            self.status.set(text)

    def dial(self):
        session = self.online.get(self.peer)
        if session and not self.active_call and self.links[session].can_call:
            self.active_call = Call(self, session)

    def call_event(self, session, token, action):
        current = self.active_call
        if action == "invite":
            if current or self.pending:
                self.links[session].signal(token, "decline")
                return
            self.active_call = Call(self, session, token)
        elif current and current.session is session and current.token == token:
            if action == "answer" and not current.incoming:
                current.answer()
            elif action in ("decline", "end"):
                current.end(False)

    def pair(self):
        if self.pending or self.active_call:
            return
        self.stage(
            "Pair a device",
            "Use the same local network. One person starts an invitation. The other enters its address here.",
        )
        name = row(self.dialog, padx=28, pady=12)
        label(name, "Your name", bold=True).pack(side="left", padx=(0, 18))
        entry(name, self.alias).pack(side="left", ipady=6, fill="x", expand=True)
        self.divider(self.dialog)
        for hosting in (True, False):
            group = row(self.dialog, padx=28, pady=14)
            label(
                group,
                "Invite from this PC" if hosting else "Join with an address",
                bold=True,
            ).pack(anchor="w", pady=(0, 8))
            fields = row(group)
            if hosting:
                values = interfaces()
                self.host.set(values[0])
                control = ttk.Combobox(
                    fields, textvariable=self.host, state="readonly", values=values
                )
            else:
                control = entry(fields, self.address)
            control.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 10))
            button(
                fields,
                "Create invite" if hosting else "Connect",
                lambda host=hosting: self.begin(host),
                primary=hosting,
            ).pack(side="right")
        self.notice(
            "Both people must compare and approve a matching code. Invitations expire in two minutes."
        )

    def leave(self):
        if self.pending:
            self.links.pop(self.pending, None)
            self.pending.stop()
            self.pending = None
        self.dialog.pack_forget()
        self.thread.pack(fill="both", expand=True)
        self.pad.focus_set()

    def begin(self, hosting):
        if self.pending:
            return
        try:
            name = nickname(self.alias.get())
            if not hosting:
                endpoint(self.address.get())
        except ValueError as exc:
            self.notice(str(exc))
            return
        self.db.rename(name)
        self.show_profile()
        session = Session(self.folder, SERVICE)
        chat = Conversation(name)
        self.links[session] = chat
        self.last_error = ""
        self.pending = session
        self.stage("Connecting", "Waiting for the other device…")
        session.start(
            chat.run,
            host=self.host.get() if hosting else None,
            address=None if hosting else self.address.get(),
        )

    def event(self, session, kind, value):
        peer = session.peer
        if kind == "listening":
            self.stage(
                "Waiting for a device",
                "Enter this address in Nerdz on the other PC within two minutes.",
            )
            label(self.dialog, value, 19, bold=True).pack(anchor="w", padx=28, pady=14)
            button(self.dialog, "Copy address", lambda: self.copy(value)).pack(
                anchor="w", padx=28
            )
            self.notice("Cancel closes this invitation immediately.")
        elif kind == "confirm":
            ip, code = value
            self.stage(
                "Compare pairing codes",
                f"Device at {ip}. Compare all four groups on both screens. Cancel if they differ.",
            )
            label(self.dialog, code, 21, bold=True).pack(anchor="w", padx=28, pady=24)

            def approve():
                session.decide(True)
                self.stage(
                    "Waiting for confirmation", "The other person must also approve."
                )

            button(self.dialog, "Codes match", approve, primary=True).pack(
                anchor="w", padx=28
            )
        elif kind == "online":
            if old := self.online.get(peer):
                self.links.pop(old, None)
                old.stop()
            self.online[peer] = session
            self.pending = None
            self.db.contact(peer, value)
            self.select(peer)
        elif kind == "call":
            self.call_event(session, *value)
        elif kind == "message":
            token, text = value
            self.db.append(
                peer,
                text,
                token,
                unread=peer != self.peer
                or not self.winfo_ismapped()
                or bool(self.active_call)
                or bool(self.dialog.winfo_manager()),
            )
            self.links[session].acknowledge(token)
            self.refresh()
        elif kind == "saved":
            self.db.delivered(peer, value)
            self.refresh()
        elif kind == "error":
            if session is self.pending:
                self.last_error = value
            if session is self.pending or peer == self.peer:
                self.notice(value)
        elif kind == "closed":
            if self.active_call and self.active_call.session is session:
                self.active_call.end(False)
            self.links.pop(session, None)
            if session is self.pending:
                self.pending = None
                self.stage(
                    "Pairing ended",
                    "The connection was cancelled, declined or timed out.",
                )
                self.notice(self.last_error)
                button(self.dialog, "Try again", self.pair, primary=True).pack(
                    anchor="w", padx=28
                )
            if self.online.get(peer) is session:
                del self.online[peer]
                if peer == self.peer:
                    self.status.set("Disconnected. Pair again to send.")
            self.refresh()

    def poll(self):
        for session in list(self.links):
            for _ in range(32):
                try:
                    kind, value = session.events.get_nowait()
                except Empty:
                    break
                try:
                    self.event(session, kind, value)
                except (sqlite3.Error, ValueError) as exc:
                    session.stop()
                    self.notice(str(exc))
                    break
        self.after(90, self.poll)

    def close(self):
        if self.active_call:
            self.active_call.end()
        for session in self.links:
            session.stop()
        self.save_draft()
        self.db.close()
        self.destroy()


if __name__ == "__main__":
    NerdzMessenger().run()
