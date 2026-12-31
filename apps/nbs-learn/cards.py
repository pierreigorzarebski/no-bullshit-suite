"""Deck storage and a deliberately small, inspectable review scheduler."""

import csv
import sqlite3
from datetime import datetime, timedelta

FIELDS = ("deck", "front", "back", "interval", "due")


def intervals(previous: int) -> dict[str, int]:
    """Return minutes. An unsuccessful review always restarts with a short wait."""
    days = previous / 1440
    return {
        "Again": 10,
        "Hard": max(1, round(days * 1.25)) * 1440,
        "Good": max(2, round(days * 2.5)) * 1440,
        "Easy": max(4, round(days * 4)) * 1440,
    }


def content(deck, front, back):
    values = tuple(s.strip() for s in (deck, front, back))
    if not all(values):
        raise ValueError("Fill in the deck, question and answer.")
    return values


class Library:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("""CREATE TABLE IF NOT EXISTS cards (
            id INTEGER PRIMARY KEY, deck TEXT, front TEXT, back TEXT,
            interval INTEGER DEFAULT 0, due TEXT, UNIQUE(deck, front))""")

    def save(self, deck, front, back, card_id=None):
        values = content(deck, front, back)
        with self.db:
            if card_id is None:
                self.db.execute(
                    "INSERT INTO cards(deck,front,back,due) VALUES(?,?,?,?)",
                    (*values, datetime.now().isoformat()),
                )
            else:
                self.db.execute(
                    "UPDATE cards SET deck=?,front=?,back=? WHERE id=?",
                    (*values, card_id),
                )

    def remove(self, card_id):
        with self.db:
            self.db.execute("DELETE FROM cards WHERE id=?", (card_id,))

    def cards(self, deck=None):
        return list(
            self.db.execute(
                "SELECT * FROM cards WHERE ? IS NULL OR deck=? ORDER BY due,id",
                (deck, deck),
            )
        )

    def review(self, card, rating, now):
        minutes = min(intervals(card["interval"])[rating], 3650 * 1440)
        due = (now + timedelta(minutes=minutes)).isoformat()
        with self.db:
            self.db.execute(
                "UPDATE cards SET interval=?,due=? WHERE id=?",
                (minutes, due, card["id"]),
            )

    def export(self, stream):
        writer = csv.writer(stream)
        writer.writerow(FIELDS)
        for card in self.cards():
            writer.writerow([card[field] for field in FIELDS])

    def load(self, stream):
        """One transaction per import. Never replace an existing review history."""
        reader = csv.DictReader(stream)
        if not {"deck", "front", "back"}.issubset(reader.fieldnames or []):
            raise ValueError("Expected CSV columns deck,front,back.")
        added = 0
        with self.db:
            for n, card in enumerate(reader, 2):
                try:
                    values = content(*(card[key] or "" for key in FIELDS[:3]))
                    minutes = int(card.get("interval") or 0)
                    due = datetime.fromisoformat(
                        card.get("due") or datetime.now().isoformat()
                    )
                    if not 0 <= minutes <= 3650 * 1440 or due.tzinfo is not None:
                        raise ValueError
                except ValueError as exc:
                    raise ValueError(
                        f"Check the card or schedule on CSV row {n}."
                    ) from exc
                added += self.db.execute(
                    """INSERT OR IGNORE INTO cards
                    (deck,front,back,interval,due) VALUES(?,?,?,?,?)""",
                    (*values, minutes, due.isoformat()),
                ).rowcount
        return added
