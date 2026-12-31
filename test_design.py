"""Keep both palettes readable, including focus and selected states."""

import json
import unittest
from pathlib import Path

from artwork import TOKENS


def luminance(color):
    def linear(channel):
        v = channel / 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    red, green, blue = map(linear, bytes.fromhex(color[1:]))
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(a, b):
    low, high = sorted((luminance(a), luminance(b)))
    return (high + 0.05) / (low + 0.05)


class DesignTests(unittest.TestCase):
    def test_assets_match_palette(self):
        path = Path(__file__).parent / "design" / "tokens.json"
        self.assertEqual(TOKENS, json.loads(path.read_text(encoding="utf-8")))

    def test_text_contrast(self):
        for theme in ("light", "dark"):
            c = TOKENS[theme]
            for bg in ("surface", "canvas"):
                for fg in ("text", "muted", "positive", "error", "focus"):
                    with self.subTest(theme=theme, fg=fg, bg=bg):
                        self.assertGreaterEqual(contrast(c[fg], c[bg]), 4.5)
            for bg in ("selected", "control", "hover"):
                self.assertGreaterEqual(contrast(c["text"], c[bg]), 4.5)

    def test_brand_contrast(self):
        c = TOKENS["base"]
        for fg in (
            "signal",
            "signal_hover",
            "signal_pressed",
            "header_text",
            "header_muted",
        ):
            self.assertGreaterEqual(contrast(c["graphite"], c[fg]), 4.5)
