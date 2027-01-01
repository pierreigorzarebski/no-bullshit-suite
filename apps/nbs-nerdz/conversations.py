"""SQLite is owned by the UI thread. The socket worker only handles packets."""

import json
import re
import select
import sqlite3
import time
import uuid
from queue import Empty, Queue

from media_link import CAPABILITY, MAX_VIDEO
from pairing import frame, receive, send, send_frame

SELF = "self"
SERVICE = "nbs-nerdz/1"


def clean(text, limit):
    if (
        not isinstance(text, str)
        or not text.strip()
        or len(text) > limit
        or any(ord(ch) < 32 and ch not in "\t\n" for ch in text)
    ):
        raise ValueError(f"Enter between 1 and {limit:,} characters.")
    text.encode("utf-8")
    return text


def nickname(text):
    return " ".join(clean(text, 32).split())


class Inbox:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        # SQLite's built-in lower() only handles ASCII.
        self.db.create_function("fold", 1, str.casefold, deterministic=True)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS chats (
            peer TEXT PRIMARY KEY, name TEXT NOT NULL, draft TEXT DEFAULT '',
            unread INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS messages (
            peer TEXT NOT NULL, token TEXT NOT NULL, mine INTEGER NOT NULL,
            body TEXT NOT NULL, sent REAL NOT NULL, delivered INTEGER DEFAULT 0,
            starred INTEGER DEFAULT 0, PRIMARY KEY(peer,token,mine));
        CREATE INDEX IF NOT EXISTS timeline ON messages(peer,sent);
        CREATE TABLE IF NOT EXISTS profile (id INTEGER PRIMARY KEY, name TEXT);
        INSERT OR IGNORE INTO profile VALUES(1,'');
        INSERT OR IGNORE INTO chats(peer,name) VALUES('self','Send to Myself');
        """)

    @property
    def name(self):
        return self.db.execute("SELECT name FROM profile WHERE id=1").fetchone()[0]

    def rename(self, name):
        with self.db:
            self.db.execute("UPDATE profile SET name=? WHERE id=1", (nickname(name),))

    def contact(self, peer, name):
        with self.db:
            self.db.execute(
                """INSERT INTO chats(peer,name) VALUES(?,?)
                ON CONFLICT(peer) DO UPDATE SET name=excluded.name""",
                (peer, nickname(name)),
            )

    def chats(self):
        return self.db.execute("""SELECT c.*,m.body,m.sent FROM chats c
             LEFT JOIN messages m ON m.rowid=(SELECT rowid FROM messages
             WHERE peer=c.peer ORDER BY sent DESC,rowid DESC LIMIT 1)
             ORDER BY c.peer='self' DESC,m.sent DESC,c.name""").fetchall()

    def draft(self, peer, text):
        with self.db:
            self.db.execute("UPDATE chats SET draft=? WHERE peer=?", (text, peer))

    def append(self, peer, body, token=None, unread=False):
        mine = token is None
        token = token or uuid.uuid4().hex
        with self.db:
            added = self.db.execute(
                """INSERT OR IGNORE INTO messages(peer,token,mine,body,sent)
                  VALUES(?,?,?,?,?)""",
                (peer, token, mine, clean(body, 6000), time.time()),
            ).rowcount
            if mine:
                self.db.execute("UPDATE chats SET draft='' WHERE peer=?", (peer,))
            elif unread and added:
                self.db.execute(
                    "UPDATE chats SET unread=unread+1 WHERE peer=?", (peer,)
                )
        return token

    def delivered(self, peer, token):
        with self.db:
            self.db.execute(
                "UPDATE messages SET delivered=1 WHERE peer=? AND token=? AND mine=1",
                (peer, token),
            )

    def read(self, peer):
        with self.db:
            self.db.execute(
                "UPDATE chats SET unread=0 WHERE peer=? AND unread>0", (peer,)
            )

    def history(self, peer, query="", starred=False, limit=100):
        records = self.db.execute(
            """SELECT rowid,* FROM messages WHERE peer=? AND
           (NOT ? OR starred) AND (?='' OR instr(fold(body),?)>0)
           ORDER BY sent DESC,rowid DESC LIMIT ?""",
            (peer, starred, query, query.casefold(), limit),
        ).fetchall()
        return records[::-1]

    def star(self, rowid):
        with self.db:
            self.db.execute(
                "UPDATE messages SET starred=NOT starred WHERE rowid=?", (rowid,)
            )

    def delete(self, rowid):
        with self.db:
            self.db.execute("DELETE FROM messages WHERE rowid=?", (rowid,))

    def forget(self, peer):
        with self.db:
            self.db.execute("DELETE FROM messages WHERE peer=?", (peer,))
            self.db.execute("DELETE FROM chats WHERE peer=? AND peer!='self'", (peer,))

    def close(self):
        self.db.close()


class Conversation:
    """One reader/writer per TLS socket. A receipt follows the receiver's local commit."""

    def __init__(self, name):
        self.name = nickname(name)
        self.outbox = Queue()
        self.media = None
        self.can_call = False

    def signal(self, token, action):
        self.outbox.put({"type": "call", "id": token, "action": action})

    def post(self, token, text):
        self.outbox.put({"type": "message", "id": token, "text": clean(text, 6000)})

    def acknowledge(self, token):
        self.outbox.put({"type": "saved", "id": token})

    def run(self, session):
        sock = session.sock
        sock.settimeout(12)
        send(sock, name=self.name, feature=CAPABILITY)
        hello = receive(sock)
        self.can_call = hello.get("feature") == CAPABILITY
        session.emit("online", nickname(hello.get("name")))
        last_in = last_out = time.monotonic()
        while True:
            session.check()
            try:
                packet = self.outbox.get_nowait()
            except Empty:
                if time.monotonic() - last_out > 20:
                    send(sock, type="ping")
                    last_out = time.monotonic()
            else:
                send(sock, **packet)
                last_out = time.monotonic()
            if time.monotonic() - last_in > 65:
                raise TimeoutError("Connection timed out.")
            live = self.media
            if live:
                live.send(sock, send_frame)
            if (
                not sock.pending()
                and not select.select([sock], [], [], 0.008 if live else 0.06)[0]
            ):
                continue
            raw = frame(sock, MAX_VIDEO + 34)
            last_in = time.monotonic()
            if raw[:1] == b"!":
                if active := self.media:
                    active.receive(raw)
                continue
            if len(raw) > 65536:
                raise ValueError("Chat packet too large.")
            try:
                data = json.loads(raw.decode("utf-8"))
            except RecursionError as exc:
                raise ValueError("Invalid chat packet.") from exc
            if not isinstance(data, dict):
                raise ValueError("Invalid chat packet.")  # noqa: TRY004 - invalid wire data
            kind = data.get("type")
            if kind == "ping":
                continue
            token = data.get("id")
            if not isinstance(token, str) or not re.fullmatch("[a-f0-9]{32}", token):
                raise ValueError("Invalid message reference.")
            if kind == "message":
                session.emit("message", (token, clean(data.get("text"), 6000)))
            elif (
                kind == "call"
                and self.can_call
                and data.get("action") in ("invite", "answer", "end", "decline")
            ):
                session.emit("call", (token, data["action"]))
            elif kind == "saved":
                session.emit("saved", token)
            else:
                raise ValueError("Invalid message type.")
