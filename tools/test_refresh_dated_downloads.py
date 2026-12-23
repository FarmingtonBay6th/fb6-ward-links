#!/usr/bin/env python3
"""Current coloring week is the earliest unexpired Sunday on disk."""
import datetime
import importlib.util
import tempfile
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "refresh_dated_downloads", Path(__file__).resolve().parent / "refresh_dated_downloads.py"
)
refresh = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(refresh)

class RefreshColorTests(unittest.TestCase):
    def test_dec_6_still_shows_this_weeks_page(self):
        week = refresh.current_week(datetime.date(2026, 12, 6))
        self.assertIsNotNone(week)
        self.assertEqual(week["date"], "2026-12-06")
        html = refresh.build(today=datetime.date(2026, 12, 6))
        self.assertIn("coloring-2026-12-06.pdf", html)
        self.assertIn('data-expires="2026-12-06"', html)
        self.assertNotIn("coloring-2026-11-29", html)
        self.assertIn("The Wise Men Follow the Star", html)
        self.assertIn('id="color-canvas"', html)
        self.assertIn('data-week="2026-12-06"', html)

    def test_monday_dec_7_drops_the_expired_page(self):
        today = datetime.date(2026, 12, 7)
        week = refresh.current_week(today)
        html = refresh.build(today=today)
        # The expired Dec 6 page is gone.
        self.assertNotIn("coloring-2026-12-06.pdf", html)
        # Whatever later week is on disk becomes current; with none, the page says so.
        # (This used to assume no later coloring files existed, which stopped being true
        # once the Dec 13 page was added.)
        later = sorted(d for d in refresh.weeks_on_disk() if d >= today.isoformat())
        if later:
            self.assertIsNotNone(week)
            self.assertEqual(week["date"], later[0])
            self.assertIn("coloring-" + later[0], html)
        else:
            self.assertIsNone(week)
            self.assertIn("will be posted soon", html)

    def test_weekday_shows_the_most_recent_page_until_this_week_is_posted(self):
        today = datetime.date(2026, 12, 23)
        week = refresh.current_week(today)
        html = refresh.build(today=today)
        self.assertIsNotNone(week)
        self.assertEqual(week["date"], "2026-12-20")
        self.assertTrue(week.get("fallback"))
        self.assertIn("coloring-2026-12-20", html)
        self.assertIn("Healing in His Wings", html)
        self.assertIn("most recent page", html)
        self.assertNotIn('data-expires="2026-12-20"', html)
        self.assertIn('src="color.js"', html)
        self.assertIn('id="color-canvas"', html)
        self.assertIn("Start over", html)
        self.assertIn("Undo", html)
        self.assertIn("Eraser", html)
        self.assertIn("Download &amp; Print (PDF)", html)
        self.assertIn("stays on this device", html)
        colors = (refresh.COLOR / "color.js").read_text()
        self.assertGreaterEqual(colors.count("{ name:"), 16)
        self.assertLessEqual(colors.count("{ name:"), 24)
        self.assertIn("Light yellow", colors)
        self.assertIn("Dark brown", colors)
        self.assertIn("Black", colors)

if __name__ == "__main__":
    unittest.main()
