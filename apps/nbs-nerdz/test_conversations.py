import tempfile
import unittest
from pathlib import Path

from conversations import SELF, SERVICE, Conversation, Inbox
from pairing import Session


class ConversationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.db = Inbox(self.root / "notes.db")
        self.addCleanup(self.db.close)

    def test_self_and_peer_history(self):
        self.db.append(SELF, "Local only")
        self.db.contact("other", "Alex")
        self.db.append("other", "First message", "abc", True)
        self.db.append("other", "First message", "abc", True)
        self.db.draft("other", "Unfinished")
        row = self.db.history("other")[0]
        self.db.star(row["rowid"])
        self.assertEqual(len(self.db.history("other", "first", True)), 1)
        self.assertEqual(self.db.chats()[1]["unread"], 1)
        self.db.close()
        self.db = Inbox(self.root / "notes.db")
        self.addCleanup(self.db.close)
        self.assertEqual(self.db.chats()[1]["draft"], "Unfinished")
        self.db.forget("other")
        self.assertEqual(len(self.db.chats()), 1)
        self.assertEqual(self.db.history(SELF)[0]["body"], "Local only")

    def test_unicode_search_and_message_limit(self):
        self.db.append(SELF, "Équipe Straße")
        self.assertEqual(len(self.db.history(SELF, "équipe STRASSE")), 1)
        self.db.append(SELF, "x" * 6000)
        with self.assertRaises(ValueError):
            self.db.append(SELF, "x" * 6001)
        self.assertEqual(len(self.db.history(SELF)), 2)

    def get(self, session, expected):
        kind, value = session.events.get(timeout=6)
        self.assertEqual(kind, expected, value)
        return value

    def pair(self):
        sessions = [Session(self.root / n, SERVICE) for n in ("A", "B")]
        chats = [Conversation(n) for n in ("Name A", "Name B")]
        for s in sessions:
            self.addCleanup(self.finish, s)
        a, b = sessions
        a.start(chats[0].run, host="127.0.0.1")
        b.start(chats[1].run, address=self.get(a, "listening"))
        self.assertEqual(self.get(a, "confirm")[1], self.get(b, "confirm")[1])
        return a, b, *chats

    def finish(self, s):
        s.stop()
        s.worker.join(3)
        self.assertFalse(s.worker.is_alive())

    def test_local_pair_and_receipt(self):
        a, b, alice, bob = self.pair()
        a.decide(True)
        b.decide(True)
        self.assertEqual(self.get(a, "online"), "Name B")
        self.assertEqual(self.get(b, "online"), "Name A")
        token = self.db.append(a.peer, "Message with accents · été")
        alice.post(token, "Message with accents · été")
        self.assertEqual(self.get(b, "message"), (token, "Message with accents · été"))
        self.assertFalse(self.db.history(a.peer)[0]["delivered"])
        bob.acknowledge(token)
        self.db.delivered(a.peer, self.get(a, "saved"))
        self.assertTrue(self.db.history(a.peer)[0]["delivered"])
        a.stop()
        self.get(b, "error")
        self.get(b, "closed")

    def test_decline_before_chat(self):
        a, b, _, _ = self.pair()
        a.decide(False)
        b.decide(True)
        for peer in (a, b):
            self.get(peer, "error")
            self.get(peer, "closed")

    def test_invalid_message(self):
        with self.assertRaises(ValueError):
            self.db.append(SELF, " ")
        with self.assertRaises(ValueError):
            self.db.append(SELF, "a" * 6001)
