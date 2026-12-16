import unittest
from math import dist

from app.utils.palette import card_colors, contrast, foreground, lab, tone
from app.utils.theme import ACCENTS, SUBJECTS, mix


class PaletteTests(unittest.TestCase):
    def test_blue_selection_and_sky_blue_task(self):
        accent = "#387df4"
        for dark, bg, weight in [(True, "#19191d", .17), (False, "#ffffff", .085)]:
            selected = mix(bg, accent, weight)
            for raw in ("#55add9", accent):
                with self.subTest(dark=dark, raw=raw):
                    fill, edge = card_colors(tone(raw, dark), accent, dark)
                    self.assertGreater(dist(lab(fill), lab(selected)), .04)
                    self.assertGreater(dist(lab(edge), lab(selected)), .09)

    def test_default_subjects_keep_distinct_cards_and_readable_text(self):
        for dark in (True, False):
            for accent in ACCENTS:
                with self.subTest(dark=dark, accent=accent):
                    palette = [tone(raw, dark) for raw in SUBJECTS]
                    fills = {card_colors(color, accent, dark)[0] for color in palette}
                    self.assertEqual(len(fills), len(SUBJECTS))
                    for color in palette:
                        self.assertGreaterEqual(contrast(color, "#19191d" if dark else "#ffffff"), 4.5)
                        for active, done in [(False, False), (True, False), (False, True)]:
                            fill, _ = card_colors(color, accent, dark, active, done)
                            self.assertGreaterEqual(contrast(foreground(fill), fill), 4.5)
