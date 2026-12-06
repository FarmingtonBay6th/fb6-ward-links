#!/usr/bin/env python3
"""Come, Follow Me week picker and date labels."""
import unittest
from datetime import date
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cfm

class ComeFollowMeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weeks = cfm.load_weeks()

    def test_schedule_covers_remainder_of_2026_and_early_2027(self):
        starts = [w["start"] for w in self.weeks]
        self.assertIn("2026-11-30", starts)
        self.assertIn("2026-12-07", starts)
        self.assertIn("2026-12-28", starts)
        self.assertGreaterEqual(self.weeks[-1]["end"], "2027-01-03")
        for w in self.weeks:
            self.assertTrue(w["url"].startswith("https://www.churchofjesuschrist.org/study/manual/come-follow-me-"))
            self.assertIn("?lang=eng", w["url"])
            self.assertTrue(w["title"])
            self.assertLessEqual(w["start"], w["end"])

    def test_sunday_dec_6_is_still_the_mercy_week(self):
        w = cfm.pick(self.weeks, date(2026, 12, 6))
        self.assertEqual(w["title"], "He Delighteth in Mercy")
        self.assertEqual(w["start"], "2026-11-30")
        self.assertIn("/49?", w["url"])
        self.assertEqual(cfm.meta_line(w), "November 30–December 6 · Micah; Nahum; Habakkuk; Zephaniah")

    def test_monday_dec_7_switches_to_holiness_unto_the_lord(self):
        w = cfm.pick(self.weeks, date(2026, 12, 7))
        self.assertEqual(w["title"], "Holiness unto the Lord")
        self.assertEqual(w["scriptures"], "Haggai 1–2; Zechariah 1–4; 7–14")
        self.assertIn("/50?", w["url"])
        self.assertEqual(cfm.format_dates(w), "December 7–13")

    def test_christmas_and_new_testament_handoff(self):
        christmas = cfm.pick(self.weeks, date(2026, 12, 25))
        self.assertEqual(christmas["title"], "We Have Waited for Him, and He Will Save Us")
        first_nt = cfm.pick(self.weeks, date(2026, 12, 28))
        self.assertEqual(first_nt["title"], "Be It unto Me According to Thy Word")
        self.assertIn("new-testament-2027/01", first_nt["url"])
        self.assertEqual(cfm.format_dates(first_nt), "December 28–January 3, 2027")

    def test_easter_week_is_chosen_by_date_not_lesson_number(self):
        easter = cfm.pick(self.weeks, date(2027, 3, 24))
        self.assertEqual(easter["title"], "O Grave, Where Is Thy Victory?")
        self.assertIn("/14?", easter["url"])
        after = cfm.pick(self.weeks, date(2027, 3, 29))
        self.assertEqual(after["title"], "Be Not Afraid")
        self.assertIn("/13?", after["url"])

    def test_unknown_day_returns_none(self):
        self.assertIsNone(cfm.pick(self.weeks, date(2026, 1, 1)))

    def test_quoted_title(self):
        self.assertEqual(cfm.quoted_title("He Delighteth in Mercy"), "“He Delighteth in Mercy”")
        self.assertEqual(cfm.quoted_title("“Already”"), "“Already”")

if __name__ == "__main__":
    unittest.main()
