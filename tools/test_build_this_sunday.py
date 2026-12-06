#!/usr/bin/env python3
"""Quest-key gate on This Sunday. Run: python3 tools/test_build_this_sunday.py"""
import importlib.util
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "build_this_sunday", Path(__file__).resolve().parent / "build_this_sunday.py"
)
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)

class QuestKeyTests(unittest.TestCase):
    def test_unlock_is_1pm_mountain_with_correct_offset(self):
        self.assertEqual(mod.quest_unlock_iso("2026-12-13"), "2026-12-13T13:00:00-07:00")
        self.assertEqual(mod.quest_unlock_iso("2026-07-12"), "2026-07-12T13:00:00-06:00")

    def test_block_has_start_gate_expires_with_the_week_and_no_live_href(self):
        html = mod.quest_key_block("2026-12-13", "The Christmas Quest", has_pdf=True)
        self.assertIn('data-starts="2026-12-13T13:00:00-07:00"', html)
        self.assertIn('data-expires="2026-12-13"', html)
        self.assertIn('data-usage-id="quest-key:2026-12-13"', html)
        self.assertIn('data-href="quest-key-2026-12-13.pdf"', html)
        self.assertNotIn(' href="quest-key-2026-12-13.pdf"', html)
        self.assertNotRegex(html, r'(?<!data-)href="quest-key-2026-12-13\.pdf"')
        self.assertIn("not available until then", html)
        self.assertIn('data-start-fallback="quest-key-2026-12-13"', html)
        self.assertIn("hidden", html)

    def test_no_pdf_keeps_a_friendly_message_and_no_file_link(self):
        html = mod.quest_key_block("2026-12-13", "The Christmas Quest", has_pdf=False)
        self.assertNotIn("data-href", html)
        self.assertIn("will be posted here after sacrament meeting", html)
        self.assertIn("unlocks after sacrament meeting", html)

if __name__ == "__main__":
    unittest.main()
