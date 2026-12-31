"""Calendar-based renewals and local storage. All amounts use exact decimals."""

import calendar
import json
import re
import sqlite3
from collections import defaultdict
from dataclasses import asdict, dataclass, replace
from datetime import date, timedelta
from decimal import Decimal

FREQUENCIES = {"Weekly": 52, "Monthly": 12, "Quarterly": 4, "Yearly": 1}


@dataclass(frozen=True)
class Plan:
    name: str
    price: str
    currency: str
    cycle: str
    due: str
    notice: int
    anchor: int = 0

    def __post_init__(self):
        if (
            not self.name.strip()
            or len(self.name) > 100
            or any(ord(c) < 32 for c in self.name)
        ):
            raise ValueError("Enter a service name of 1–100 characters.")
        if not re.fullmatch(r"[0-9]{1,10}(?:\.[0-9]{1,3})?", self.price):
            raise ValueError("Use a nonnegative amount, for example 9.99.")
        if not re.fullmatch("[A-Z]{3}", self.currency):
            raise ValueError("Use a three-letter currency such as EUR.")
        if (
            self.cycle not in FREQUENCIES
            or type(self.notice) != int
            or not 0 <= self.notice <= 365
        ):
            raise ValueError("Choose a cycle and a reminder between 0 and 365 days.")
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", self.due):
            raise ValueError("Use YYYY-MM-DD for the next renewal.")
        when = date.fromisoformat(self.due)
        if type(self.anchor) != int or not 0 <= self.anchor <= 31:
            raise ValueError("Invalid renewal day.")
        if not self.anchor:
            object.__setattr__(self, "anchor", when.day)

    def remaining(self, today):
        return (date.fromisoformat(self.due) - today).days

    @property
    def annual(self):
        return Decimal(self.price) * FREQUENCIES[self.cycle]

    def renewed(self):
        when = date.fromisoformat(self.due)
        if self.cycle == "Weekly":
            next_due = when + timedelta(days=7)
        else:
            months = 12 // FREQUENCIES[self.cycle]
            year, month = divmod(when.year * 12 + when.month - 1 + months, 12)
            # Clamp only this occurrence. A January 31 plan returns to March 31.
            day = min(self.anchor, calendar.monthrange(year, month + 1)[1])
            next_due = date(year, month + 1, day)
        return replace(self, due=next_due.isoformat())


def totals(plans):
    values = defaultdict(Decimal)
    for plan in plans:
        values[plan.currency] += plan.annual
    return dict(sorted(values.items()))


def money(value):
    return (
        format(value, ",.2f")
        if value == value.quantize(Decimal("0.01"))
        else format(value, ",.3f")
    )


class Ledger:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute("""CREATE TABLE IF NOT EXISTS plans (
            id INTEGER PRIMARY KEY, name TEXT UNIQUE COLLATE NOCASE,
            price TEXT, currency TEXT, cycle TEXT, due TEXT, notice INTEGER, anchor INTEGER
        )""")

    def read(self):
        return {
            key: Plan(*values)
            for key, *values in self.db.execute(
                "SELECT id,name,price,currency,cycle,due,notice,anchor FROM plans ORDER BY due,name"
            )
        }

    def save(self, plan, key=None):
        values = tuple(asdict(plan).values())
        with self.db:
            if key is None:
                return self.db.execute(
                    "INSERT INTO plans(name,price,currency,cycle,due,notice,anchor) VALUES(?,?,?,?,?,?,?)",
                    values,
                ).lastrowid
            self.db.execute(
                "UPDATE plans SET name=?,price=?,currency=?,cycle=?,due=?,notice=?,anchor=? WHERE id=?",
                (*values, key),
            )
            return key

    def remove(self, key):
        with self.db:
            self.db.execute("DELETE FROM plans WHERE id=?", (key,))

    def export(self):
        return json.dumps(
            [asdict(p) for p in self.read().values()], indent=2, ensure_ascii=False
        )

    def load(self, raw):
        items = json.loads(raw)
        if not isinstance(items, list):
            raise TypeError("Expected an NBS Subscriptions JSON list.")
        plans = [Plan(**item) for item in items]
        count = 0
        with self.db:
            for plan in plans:
                count += self.db.execute(
                    "INSERT OR IGNORE INTO plans(name,price,currency,cycle,due,notice,anchor) VALUES(?,?,?,?,?,?,?)",
                    tuple(asdict(plan).values()),
                ).rowcount
        return count
