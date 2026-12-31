from unittest import TestCase

from timing import Clock, display, duration, focus_plan


class TimingTests(TestCase):
    def test_parse(self):
        self.assertEqual(duration("1:03:07"), 3787)
        self.assertEqual(duration("90:00"), 5400)
        for value in ("00:00", "-2:50", "0:70", "1:60:00", "3", "oops"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                duration(value)

    def test_pause_resume(self):
        c = Clock(20)
        c.toggle(0)
        c.toggle(9)
        self.assertEqual(c.elapsed(100), 9)
        c.toggle(100)
        self.assertEqual(c.elapsed(110), 19)

    def test_alarm_fires_once_even_after_late_tick(self):
        c = Clock(5)
        c.toggle(10)
        self.assertFalse(c.expire(14.999))
        self.assertTrue(c.expire(50))
        self.assertFalse(c.expire(51))
        self.assertEqual(c.elapsed(51), 5)

    def test_countdown_rounds_up(self):
        self.assertEqual(display(60.01), "00:01:01")
        self.assertEqual(display(3600.25, True), "01:00:00.25")

    def test_laps_exclude_pause(self):
        c = Clock()
        c.toggle(4)
        c.lap(6)
        c.toggle(8)
        c.lap(15)
        c.toggle(20)
        c.lap(21)
        self.assertEqual(c.laps, [2, 5])

    def test_no_trailing_break(self):
        self.assertEqual(
            [x[1] for x in focus_plan("25:00", "05:00", "3")],
            [1500, 300, 1500, 300, 1500],
        )
        with self.assertRaises(ValueError):
            focus_plan("25:00", "05:00", "0")

    def test_switch_while_running(self):
        from main import COUNT, FOCUS, WATCH, Timer

        window = Timer()
        self.addCleanup(window.destroy)
        window.toggle()
        window.show(WATCH)
        window.toggle()
        window.lap()
        window.show(FOCUS)
        window.toggle()
        self.assertTrue(window.clocks[COUNT].running)
        self.assertTrue(window.clocks[WATCH].laps)
        window.clocks[FOCUS].toggle(window.clocks[FOCUS].started + 1500)
        window.toggle()
        self.assertEqual(window.clocks[FOCUS].limit, 300)
