#!/usr/bin/env python3
"""Relief Society sheet -> page data: privacy and parsing."""
import json, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rs_sheet

ROOT = Path(__file__).resolve().parent.parent


class T(unittest.TestCase):
    def test_birthdays_first_name_only_no_year(self):
        csv = ("First name,Month,Day\n👉 First name only,👉 Pick a month,👉 Like 5\n"
               "Shelley Miller,December,2\nAnn-Marie,Jan,31\nBad,February,30\n,March,3\nJo,13,4\n")
        self.assertEqual(rs_sheet.birthdays(csv), [
            {"name": "Ann-Marie", "month": 1, "day": 31},
            {"name": "Shelley", "month": 12, "day": 2}])

    def test_lessons_dates_and_links(self):
        csv = ("Sunday date,Talk title,Teacher,Link (optional)\n👉 Like 1/3/2027,x,y,z\n"
               "\"Sun, Dec 13, 2026\",B,Emily,javascript:alert(1)\n12/6/2026,A,Tricia,https://example.org/a\n"
               "not a date,C,D,\n")
        self.assertEqual(rs_sheet.lessons(csv), [
            {"date": "2026-12-06", "title": "A", "teacher": "Tricia", "url": "https://example.org/a"},
            {"date": "2026-12-13", "title": "B", "teacher": "Emily", "url": ""}])

    def test_published_birthdays_are_safe(self):
        for b in json.loads((ROOT / "data" / "rs-birthdays.json").read_text(encoding="utf-8")):
            self.assertEqual(set(b), {"name", "month", "day"})
            self.assertNotIn(" ", b["name"])
            self.assertTrue(1 <= b["month"] <= 12 and 1 <= b["day"] <= 31)


if __name__ == "__main__":
    unittest.main()
