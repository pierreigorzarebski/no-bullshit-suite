import sqlite3
import unittest
from dataclasses import replace
from datetime import date
from decimal import Decimal

from ledger import Ledger, Plan, money, totals


class RenewalTests(unittest.TestCase):
    def setUp(self):
        self.example = Plan("Editing", "9.99", "EUR", "Monthly", "2028-01-31", 7)
        self.ledger = Ledger(":memory:")
        self.addCleanup(self.ledger.db.close)

    def test_end_of_month_recovers(self):
        feb = self.example.renewed()
        self.assertEqual(feb.due, "2028-02-29")
        self.assertEqual(feb.renewed().due, "2028-03-31")

    def test_leap_year(self):
        p = replace(self.example.renewed(), cycle="Yearly", anchor=29)
        self.assertEqual(p.renewed().due, "2029-02-28")
        for _ in range(4):
            p = p.renewed()
        self.assertEqual(p.due, "2032-02-29")

    def test_year_boundaries(self):
        for cycle, expected in [("Weekly", "2029-01-07"), ("Quarterly", "2029-03-31")]:
            p = replace(self.example, cycle=cycle, due="2028-12-31")
            self.assertEqual(p.renewed().due, expected)

    def test_forecast_does_not_mix_currency(self):
        p = replace(self.example, currency="KWD", price="0.001", cycle="Weekly")
        self.assertEqual(
            totals([p, self.example]),
            {"KWD": Decimal(".052"), "EUR": Decimal("119.88")},
        )
        self.assertEqual(money(p.annual), "0.052")

    def test_notice(self):
        self.assertEqual(self.example.remaining(date(2028, 1, 24)), 7)
        self.assertEqual(self.example.remaining(date(2028, 2, 1)), -1)

    def test_invalid_facts(self):
        for bad in (
            {"price": "NaN"},
            {"price": "-1"},
            {"due": "2028-02-30"},
            {"notice": -1},
            {"currency": "EU"},
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                replace(self.example, **bad)

    def test_edit_preserves_anchor(self):
        key = self.ledger.save(self.example)
        self.ledger.save(self.example.renewed(), key)
        self.assertEqual(self.ledger.read()[key].renewed().due, "2028-03-31")
        with self.assertRaises(sqlite3.IntegrityError):
            self.ledger.save(self.example)
        self.ledger.remove(key)
        self.assertFalse(self.ledger.read())

    def test_portable_data(self):
        key = self.ledger.save(self.example)
        text = self.ledger.export()
        self.assertEqual(self.ledger.load(text), 0)
        self.ledger.remove(key)
        self.assertEqual(self.ledger.load(text), 1)
        self.assertIn(self.example, self.ledger.read().values())

    def test_invalid_import_is_atomic(self):
        with self.assertRaises(TypeError):
            self.ledger.load("{}")
        self.ledger.save(self.example)
        text = self.ledger.export()
        self.ledger.remove(1)
        with self.assertRaises(TypeError):
            self.ledger.load(text.replace("]", ",{}]"))
        self.assertFalse(self.ledger.read())
