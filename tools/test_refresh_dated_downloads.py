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

    def test_monday_dec_7_drops_the_expired_page(self):
        week = refresh.current_week(datetime.date(2026, 12, 7))
        # No later coloring files are in the repo yet.
        self.assertIsNone(week)
        html = refresh.build(today=datetime.date(2026, 12, 7))
        self.assertNotIn("coloring-2026-12-06.pdf", html)
        self.assertIn("will be posted soon", html)

if __name__ == "__main__":
    unittest.main()
