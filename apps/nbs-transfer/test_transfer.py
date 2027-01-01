import tempfile
import unittest
from pathlib import Path

from lan import endpoint
from pairing import Session, receive, send
from transfer import SERVICE, accept, offer, valid_name


class TransferTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.dest = self.root / "incoming"
        self.dest.mkdir()
        self.source = self.root / "report 2026.txt"
        self.source.write_bytes(bytes(range(256)) * 4500)

    def close(self, session):
        session.stop()
        session.worker.join(4)
        self.assertFalse(session.worker.is_alive())

    def next(self, session, expected):
        kind, value = session.events.get(timeout=8)
        while kind in ("progress", "status"):
            kind, value = session.events.get(timeout=8)
        self.assertEqual(kind, expected, value)
        return value

    def start(self, sender=None):
        a, b = [Session(self.root / n, SERVICE) for n in ("one", "two")]
        for s in (a, b):
            self.addCleanup(self.close, s)
        a.start(lambda s: accept(s, self.dest), host="127.0.0.1")
        b.start(
            sender or (lambda s: offer(s, self.source)),
            address=self.next(a, "listening"),
        )
        self.assertEqual(self.next(a, "confirm")[1], self.next(b, "confirm")[1])
        a.decide(True)
        b.decide(True)
        self.next(a, "offer")
        return a, b

    def test_receive_and_collision(self):
        original = self.dest / self.source.name
        original.write_bytes(b"keep")
        a, b = self.start()
        self.assertEqual(list(self.dest.iterdir()), [original])
        a.decide(True)
        path, digest = self.next(a, "complete")
        self.assertEqual(self.next(b, "complete")[1], digest)
        self.assertEqual(path.read_bytes(), self.source.read_bytes())
        self.assertEqual(original.read_bytes(), b"keep")

    def test_refusal(self):
        a, b = self.start()
        a.decide(False)
        self.next(a, "error")
        self.next(b, "error")
        self.assertFalse(list(self.dest.iterdir()))

    def test_empty_file(self):
        self.source.write_bytes(b"")
        a, _ = self.start()
        a.decide(True)
        self.assertEqual(self.next(a, "complete")[0].read_bytes(), b"")

    def test_disconnect_and_bad_digest(self):
        for size in (3, 30000):

            def interrupt(s, n=size):
                send(s.sock, name="sample", size=n)
                if receive(s.sock).get("accept"):
                    s.sock.sendall(b"abc")
                    if n == 3:
                        send(s.sock, sha256="0" * 64)

            a, _ = self.start(interrupt)
            a.decide(True)
            self.next(a, "error")
            self.assertFalse(list(self.dest.iterdir()))

    def test_only_private_destinations(self):
        for value in (
            "example.org:9000",
            "8.8.8.8:8080",
            "127.0.0.1:0",
            "10.0.0.1:99999",
            "0.0.0.0:8910",
        ):
            with self.assertRaises(ValueError):
                endpoint(value)

    def test_rejects_bad_names(self):
        for name in (
            "..",
            r"..\file",
            "test:stream",
            "CON",
            "com1.txt",
            "name.",
            "bad\u202e.exe",
            "a/b",
            None,
        ):
            with self.subTest(name=name), self.assertRaises(ValueError):
                valid_name(name)
