import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

from agenda import dav, decode, due, encode, make


class Agenda(unittest.TestCase):
    def test_round_trip(self):
        item = make("Tea; coffee, chèvre " * 7, datetime(2027, 2, 1, 16), "Task", 10)
        item["done"] = True
        data = encode([item])
        self.assertLessEqual(max(map(len, data.splitlines())), 75)
        self.assertEqual(decode(data.decode()), ([item], 0))
        self.assertEqual(
            decode(data.decode().replace("DUE:", "DUE;TZID=Unknown:")), ([], 1)
        )

    def test_reminder(self):
        start = datetime(2027, 2, 1, 16)
        item = make("School", start, "Event")
        self.assertTrue(due(item, start - timedelta(minutes=10)))
        self.assertFalse(due(item, start - timedelta(minutes=11)))
        self.assertFalse(due(item, start + timedelta(days=1)))

    @patch("agenda.http.client.HTTPSConnection")
    def test_dav(self, connect):
        args = ("https://cal.example/my/cal", "u", "p")
        client = connect.return_value
        response = client.getresponse.return_value
        response.status = 201
        dav(*args, make("Publish", datetime.now(), "Event"))
        self.assertEqual(
            client.request.call_args.kwargs["headers"]["If-None-Match"], "*"
        )
        response.status = 207
        response.read.return_value = b'<c:calendar-data xmlns:c="urn:ietf:params:xml:ns:caldav">BEGIN:VEVENT\nUID:a\nSUMMARY:Monday\nDTSTART:20270501T110000\nEND:VEVENT</c:calendar-data>'
        self.assertEqual(dav(*args)[0][0]["title"], "Monday")
        self.assertEqual(client.request.call_args.args[0], "REPORT")
        with self.assertRaises(ValueError):
            dav("http://calendar.invalid", "u", "p")
