"""Nerdz panel controls. Geometry is in logical pixels, text uses system fonts."""

import tkinter as tk
from datetime import datetime
from tkinter import font

from PIL import Image, ImageDraw, ImageTk

from conversations import SELF
from desktop import FONT, brand, colors


def dark():
    return colors.canvas.upper() == "#1D2023"


def tone(light, dim):
    return dim if dark() else light


def outline(canvas, x1, y1, x2, y2, radius, fill, **kw):
    r = min(radius, (x2 - x1) / 2, (y2 - y1) / 2)
    return canvas.create_polygon(
        x1 + r,
        y1,
        x2 - r,
        y1,
        x2,
        y1,
        x2,
        y1 + r,
        x2,
        y2 - r,
        x2,
        y2,
        x2 - r,
        y2,
        x1 + r,
        y2,
        x1,
        y2,
        x1,
        y2 - r,
        x1,
        y1 + r,
        x1,
        y1,
        smooth=True,
        splinesteps=12,
        fill=fill,
        outline="",
        **kw,
    )


def glyph(symbol, size, color, bg=None):
    """Render small control icons at 4x resolution for smooth edges on Windows."""
    im = Image.new("RGBA", (size * 4, size * 4))
    draw = ImageDraw.Draw(im)
    k = size / 6
    pen = max(3, round(1.95 * k))

    def line(*points):
        draw.line([round(v * k) for v in points], fill=color, width=pen, joint="curve")

    def circle(x, y, r, filled=False):
        draw.ellipse(
            [round(v * k) for v in (x - r, y - r, x + r, y + r)],
            outline=color,
            width=pen,
            fill=color if filled else None,
        )

    if bg:
        draw.ellipse([1, 1, size * 4 - 2, size * 4 - 2], fill=bg)
    if symbol == "bookmark":
        line(6, 20, 6, 4, 18, 4, 18, 20, 12, 16, 6, 20)
    elif symbol == "plus":
        line(5, 12, 19, 12)
        line(12, 5, 12, 19)
    elif symbol == "search":
        circle(10, 10, 7)
        line(15, 15, 21, 21)
    elif symbol == "send":
        line(4, 12, 12, 4, 20, 12)
        line(12, 4, 12, 21)
    elif symbol == "more":
        for x in (5, 12, 19):
            circle(x, 12, 1.55, True)
    elif symbol == "star":
        line(
            12,
            2,
            15,
            9,
            22,
            10,
            17,
            15,
            18,
            22,
            12,
            18,
            6,
            22,
            7,
            15,
            2,
            10,
            9,
            9,
            12,
            2,
        )
    elif symbol == "edit":
        line(4, 20, 5, 15, 17, 3, 21, 7, 9, 19, 4, 20)
        line(14, 6, 18, 10)
    elif symbol == "lock":
        line(5, 10, 19, 10, 19, 20, 5, 20, 5, 10)
        line(8, 10, 8, 7, 9, 5, 12, 4, 15, 5, 16, 7, 16, 10)
    elif symbol == "close":
        line(5, 5, 19, 19)
        line(5, 19, 19, 5)
    return ImageTk.PhotoImage(im.resize((size, size), Image.Resampling.LANCZOS))


class Action(tk.Canvas):
    def __init__(self, parent, symbol, action, scale, caption="", primary=False):
        self.symbol, self.action, self.caption, self.primary = (
            symbol,
            action,
            caption,
            primary,
        )
        self.scale = scale
        self.chosen = False
        self.face = font.Font(family=FONT, size=10, weight="bold")
        w = round((52 if caption else 38) * scale) + self.face.measure(caption)
        h = round(38 * scale)
        super().__init__(
            parent,
            width=w,
            height=h,
            highlightthickness=0,
            cursor="hand2",
            takefocus=True,
        )
        self.w, self.h = w, h
        self.bind("<Button-1>", lambda _: action())
        self.bind("<Return>", lambda _: action())
        self.bind("<space>", lambda _: action())
        for seq in ("<Enter>", "<FocusIn>"):
            self.bind(seq, lambda _: self.paint(True))
        for seq in ("<Leave>", "<FocusOut>"):
            self.bind(seq, lambda _: self.paint())
        self.paint()

    def paint(self, hover=False):
        self.delete("all")
        bg = self.master["bg"]
        self.configure(bg=bg)
        fill = colors.hover if hover else colors.selected if self.chosen else bg
        color = colors.text if hover or self.chosen else colors.muted
        if self.primary:
            fill = brand.signal_hover if hover else brand.signal
            color = brand.graphite
        outline(self, 0, 0, self.w, self.h, 11 * self.scale, fill)
        self.icon = glyph(self.symbol, int(19 * self.scale), color)
        self.create_image(
            18 * self.scale if self.caption else self.w / 2, self.h / 2, image=self.icon
        )
        if self.caption:
            self.create_text(
                32 * self.scale,
                self.h / 2,
                text=self.caption,
                fill=color,
                font=self.face,
                anchor="w",
            )


def initials(name):
    parts = name.split()
    return (
        (parts[0][:1] + (parts[-1][:1] if len(parts) > 1 else parts[0][1:2])).upper()
        if parts
        else "?"
    )


def avatar(canvas, peer, name, x, y, r, online=False):
    colorset = ("#FFC699", "#ADDFC9", "#C7C4FF", "#F2BACA", "#ADD9FF")
    fill = (
        brand.signal if peer == SELF else colorset[sum(map(ord, peer)) % len(colorset)]
    )
    outline(canvas, x - r, y - r, x + r, y + r, r * 0.76, fill)
    if peer == SELF:
        k = r * 0.48
        canvas.create_line(
            x - k * 0.76,
            y + k,
            x - k * 0.76,
            y - k,
            x + k * 0.76,
            y - k,
            x + k * 0.76,
            y + k,
            x,
            y + k * 0.48,
            x - k * 0.76,
            y + k,
            fill=brand.graphite,
            width=max(2, r * 0.1),
            joinstyle="round",
        )
    else:
        canvas.create_text(
            x, y, text=initials(name), font=(FONT, 11, "bold"), fill="#1A2232"
        )
    if online:
        canvas.create_oval(
            x + r * 0.51,
            y + r * 0.51,
            x + r * 1.1,
            y + r * 1.1,
            fill="#20B781",
            outline=canvas["bg"],
            width=2,
        )


def ellipsis(face, text, width):
    text = " ".join(text.split())
    if face.measure(text) <= width:
        return text
    # Avoid thousands of calls into Tk when a long message becomes a preview.
    low, high = 0, len(text)
    while low < high:
        middle = (low + high + 1) // 2
        if face.measure(text[:middle] + "…") <= width:
            low = middle
        else:
            high = middle - 1
    return text[:low] + "…"


class Threads(tk.Canvas):
    def __init__(self, parent, owner):
        self.owner = owner
        super().__init__(
            parent, bg=colors.surface, width=1, highlightthickness=0, cursor="hand2"
        )
        self.title_font = font.Font(family=FONT, size=11, weight="bold")
        self.small = font.Font(family=FONT, size=9)
        self.bind("<Configure>", lambda _: self.paint())
        self.bind("<Button-1>", self.choose)
        self.bind("<MouseWheel>", self.wheel)

    def choose(self, _):
        for tag in self.gettags("current"):
            if tag.startswith("peer"):
                self.owner.select(tag[4:])
                break

    def wheel(self, event):
        if self.yview() != (0.0, 1.0):
            self.yview_scroll(-int(event.delta / 120), "units")
        return "break"

    def paint(self):
        self.delete("all")
        s = self.owner.scale
        w = self.winfo_width()
        if w < 60:
            return
        y = 0
        query = self.owner.filter.get().casefold()
        for item in self.owner.contacts:
            peer, name = item["peer"], item["name"]
            if query not in name.casefold():
                continue
            key = "peer" + peer
            active = peer == self.owner.peer
            base = tone("#F0F1EE", "#363B41") if active else colors.surface
            outline(
                self, 10 * s, y + 2 * s, w - 10 * s, y + 74 * s, 12 * s, base, tags=key
            )
            if active:
                outline(
                    self,
                    10 * s,
                    y + 22 * s,
                    14 * s,
                    y + 54 * s,
                    2 * s,
                    brand.signal,
                    tags=key,
                )
            # One hit target per row, including initials, status dot and text.
            last = self.find_all()[-1]
            avatar(
                self, peer, name, 46 * s, y + 38 * s, 21 * s, peer in self.owner.online
            )
            self.create_text(
                78 * s,
                y + 25 * s,
                text=ellipsis(self.title_font, name, w - 149 * s),
                font=self.title_font,
                fill=colors.text,
                anchor="w",
            )
            if item["sent"]:
                when = datetime.fromtimestamp(item["sent"])
                text = when.strftime(
                    "%H:%M" if when.date() == datetime.now().date() else "%d %b"
                )
                self.create_text(
                    w - 22 * s,
                    y + 25 * s,
                    text=text,
                    fill=colors.muted,
                    font=self.small,
                    anchor="e",
                )
            snippet = item["body"] or (
                "Private notes" if peer == SELF else "Start a conversation"
            )
            if item["draft"] and not active:
                snippet = "Draft · " + item["draft"]
            self.create_text(
                78 * s,
                y + 50 * s,
                text=ellipsis(
                    self.small, snippet, w - (132 if item["unread"] else 102) * s
                ),
                fill=colors.muted,
                font=self.small,
                anchor="w",
            )
            if item["unread"]:
                outline(
                    self,
                    w - 44 * s,
                    y + 40 * s,
                    w - 20 * s,
                    y + 61 * s,
                    10 * s,
                    brand.signal,
                )
                self.create_text(
                    w - 32 * s,
                    y + 50 * s,
                    text=str(min(99, item["unread"])),
                    fill=brand.graphite,
                    font=(FONT, 9, "bold"),
                )
            for obj in self.find_all()[::-1]:
                if obj == last:
                    break
                self.addtag_withtag(key, obj)
            y += 77 * s
        self.configure(scrollregion=(0, 0, w, max(y, self.winfo_height())))


class Timeline(tk.Canvas):
    """The canvas scrolls as a single transcript. Message actions use stable row IDs."""

    def __init__(self, parent, owner):
        self.owner = owner
        self.rows = {}
        self.pending = None
        super().__init__(
            parent, bg=colors.canvas, highlightthickness=0, width=1, height=10
        )
        self.bind("<Configure>", self.resize)
        self.bind("<Button-3>", self.handle)
        self.bind("<Double-Button-1>", self.handle)
        self.tag_bind("older", "<Button-1>", lambda _: owner.older())
        self.bind("<MouseWheel>", self.wheel)
        self.body_face = font.Font(family=FONT, size=11)
        self.meta = font.Font(family=FONT, size=9)

    def handle(self, event):
        for tag in self.gettags("current"):
            if item := self.rows.get(tag):
                if event.num == 3:
                    self.owner.menu(event, item)
                else:
                    self.owner.copy(item["body"])
                break

    def resize(self, _):
        if not self.pending:
            self.pending = self.after_idle(self.repaint)

    def repaint(self):
        self.pending = None
        self.paint(False)

    def wheel(self, event):
        self.yview_scroll(-int(event.delta / 120) * 2, "units")
        return "break"

    def paint(self, bottom=True):
        w, h = self.winfo_width(), self.winfo_height()
        if w < 120:
            return
        at_end = self.yview()[1] >= 0.998
        old = self.yview()[0]
        self.delete("all")
        ui = self.owner
        s = ui.scale
        self.rows.clear()
        items = ui.history
        if not items:
            if ui.starred or ui.query.get():
                title, tip = (
                    "No matching messages",
                    "Try another search or clear the filter.",
                )
            elif ui.peer == SELF:
                title, tip = (
                    "Your private inbox",
                    "Write a note, paste a link or keep a snippet here.",
                )
            else:
                title, tip = "No messages yet", "Send the first message below."
            self.create_text(
                w / 2,
                h / 2 - 14 * s,
                text=title,
                fill=colors.text,
                font=(FONT, 15, "bold"),
            )
            self.create_text(
                w / 2, h / 2 + 17 * s, text=tip, fill=colors.muted, font=(FONT, 10)
            )
            self.configure(scrollregion=(0, 0, w, h))
            return
        y = 10 * s
        if len(items) >= ui.limit:
            self.create_text(
                w / 2,
                y + 12 * s,
                text="Load older messages",
                tags="older",
                fill=colors.focus,
                font=(FONT, 10, "bold"),
            )
            y += 36 * s
        previous = None
        for item in items:
            date = datetime.fromtimestamp(item["sent"])
            mine = item["mine"]
            if (
                not previous
                or date.date() != datetime.fromtimestamp(previous["sent"]).date()
            ):
                title = (
                    "Today"
                    if date.date() == datetime.now().date()
                    else date.strftime("%d %b %Y")
                )
                self.create_line(
                    28 * s, y + 15 * s, w - 28 * s, y + 15 * s, fill=colors.border
                )
                outline(
                    self,
                    w / 2 - 62 * s,
                    y,
                    w / 2 + 62 * s,
                    y + 28 * s,
                    12 * s,
                    colors.canvas,
                )
                self.create_text(
                    w / 2,
                    y + 14 * s,
                    text=title,
                    font=(FONT, 9, "bold"),
                    fill=colors.muted,
                )
                y += 41 * s
            elif previous["mine"] != mine or item["sent"] - previous["sent"] > 180:
                y += 12 * s
            tag = f"line{item['rowid']}"
            side = mine and ui.peer != SELF
            fill = tone("#FFF0A3", "#FFDC55") if side else tone("#FFFFFF", "#30353B")
            pad = 15 * s
            body = self.create_text(
                0,
                0,
                text=item["body"],
                font=self.body_face,
                fill=brand.graphite if side else colors.text,
                anchor="nw",
                width=w * 0.65,
                tags=tag,
            )
            bounds = self.bbox(body)
            text_w, text_h = bounds[2] - bounds[0], bounds[3] - bounds[1]
            info = date.strftime("%H:%M")
            if side:
                info += "   ✓✓" if item["delivered"] else "   Unconfirmed"
            if item["starred"]:
                info = "★   " + info
            info_w = self.meta.measure(info)
            inline = text_w + info_w + 52 * s < w * 0.74 and text_h < 30 * s
            bw = (text_w + info_w + 20 * s if inline else max(text_w, info_w)) + pad * 2
            bh = text_h + (21 if inline else 42) * s
            x = w - 28 * s - bw if side else 28 * s
            block = outline(self, x, y, x + bw, y + bh, 14 * s, fill, tags=tag)
            self.tag_lower(block, body)
            self.move(body, x + pad, y + 10 * s)
            self.create_text(
                x + bw - pad,
                y + bh - 11 * s,
                text=info,
                font=self.meta,
                fill="#564917" if side else colors.muted,
                anchor="se",
                tags=tag,
            )
            self.rows[tag] = item
            previous = item
            y += bh + 6 * s
        self.configure(scrollregion=(0, 0, w, max(h, y + 18 * s)))
        self.yview_moveto(1 if bottom or at_end else old)
