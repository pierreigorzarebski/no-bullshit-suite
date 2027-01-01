import unittest
from array import array

from PIL import Image

from media_link import SAMPLES, Media, resample


class CallTests(unittest.TestCase):
    def test_audio_and_id_isolation(self):
        sender = Media("a" * 32)
        receiver = Media("a" * 32)
        other = Media("b" * 32)
        samples = array("h", range(1920)).tobytes()
        pcm = resample(samples, SAMPLES)
        sender.voice.append(pcm)
        frames = []
        sender.send(None, lambda _, payload: frames.append(payload))
        receiver.receive(frames[0])
        other.receive(frames[0])
        self.assertFalse(other.sound)
        self.assertEqual(receiver.sound.popleft(), pcm)
        receiver.close()
        receiver.receive(frames[0])
        self.assertFalse(receiver.sound)

    def test_picture_lifetime(self):
        call = Media("c" * 32)
        call.publish(call.closed, Image.new("RGB", (1600, 900)))
        call.send(None, lambda _, data: call.receive(data))
        self.assertEqual(call.remote.pop().size, (1280, 720))
        call.stop_picture()
        call.send(None, lambda _, data: call.receive(data))
        self.assertIsNone(call.remote.pop())
        with self.assertRaises(ValueError):
            call.receive(call.prefix + b"Vbad")

    def test_short_audio_queues(self):
        call = Media("d" * 32)
        for _ in range(50):
            call.receive(call.prefix + b"A" + bytes(SAMPLES * 2))
        self.assertEqual(len(call.sound), 6)
        with self.assertRaises(ValueError):
            call.receive(call.prefix + b"Ashort")
