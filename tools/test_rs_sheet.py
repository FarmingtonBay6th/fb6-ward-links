#!/usr/bin/env python3
"""Relief Society sheet -> page data: privacy and parsing."""
import json, re, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rs_sheet

ROOT = Path(__file__).resolve().parent.parent
NAME = re.compile(r"^[^\W\d_]+(?:[-'][^\W\d_]+)*(?: [^\W\d_]+(?:[-'][^\W\d_]+)*)*$")


class T(unittest.TestCase):
    def test_birthdays_keep_last_name_and_drop_year(self):
        csv = ("First name,Last name,Month,Day\n"
               "👉 First name,👉 Last name,👉 Pick a month,👉 No birth year\n"
               "Shelley,Miller,December,2\n"
               "Ann-Marie,,Jan,31\n"
               "Kenzi,Lindsey,December,5\n"
               "Ashley,,December,5\n"
               "Mary,O'Brien,March,4\n"
               "Sue,Van Der Berg,March,8\n"
               "Pat,Miller 1984,April,9\n"
               "Sam,1990,May,1\n"
               "Riley,Smith-Jones,June,2 1991\n"
               "Chris 1972,Nguyen,July,7\n"
               "Sean,O’Neil,August,10\n"
               "Meg,Barker123,December,31\n"
               "Bad,,February,30\n"
               ",March,3,\n"
               "Jo,,13,4\n")
        self.assertEqual(rs_sheet.birthdays(csv), [
            {"name": "Ann-Marie", "month": 1, "day": 31},
            {"name": "Mary O'Brien", "month": 3, "day": 4},
            {"name": "Sue Van Der Berg", "month": 3, "day": 8},
            {"name": "Pat Miller", "month": 4, "day": 9},
            {"name": "Sam", "month": 5, "day": 1},
            {"name": "Riley Smith-Jones", "month": 6, "day": 2},
            {"name": "Chris Nguyen", "month": 7, "day": 7},
            {"name": "Sean O'Neil", "month": 8, "day": 10},
            {"name": "Shelley Miller", "month": 12, "day": 2},
            {"name": "Kenzi Lindsey", "month": 12, "day": 5},
            {"name": "Ashley", "month": 12, "day": 5},
            {"name": "Meg Barker", "month": 12, "day": 31}])

    def test_lessons_dates_and_links(self):
        csv = ("Sunday date,Talk title,Teacher,Link (optional)\n👉 Like 1/3/2027,x,y,z\n"
               "\"Sun, Dec 13, 2026\",B,Emily,javascript:alert(1)\n12/6/2026,A,Tricia,https://example.org/a\n"
               "not a date,C,D,\n")
        self.assertEqual(rs_sheet.lessons(csv), [
            {"date": "2026-12-06", "title": "A", "teacher": "Tricia", "url": "https://example.org/a"},
            {"date": "2026-12-13", "title": "B", "teacher": "Emily", "url": ""}])

    def test_published_birthdays_are_safe(self):
        text = (ROOT / "data" / "rs-birthdays.json").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"\b\d{4}\b", text))
        names = []
        for b in json.loads(text):
            self.assertEqual(set(b), {"name", "month", "day"})
            self.assertRegex(b["name"], NAME)
            self.assertLessEqual(len(b["name"]), rs_sheet.FIRST_CAP + 1 + rs_sheet.LAST_CAP)
            self.assertTrue(1 <= b["month"] <= 12 and 1 <= b["day"] <= 31)
            names.append(b["name"])
        self.assertTrue(names)
        # Last names are shown when the presidency entered one; a sister entered with only a
        # first name (e.g. "Marissa", synced Dec 13) is published as the first name alone.
        self.assertTrue(all(n.strip() for n in names))

    def test_presidency_note_names_last_names_not_years(self):
        page = (ROOT / "orgs/relief-society/index.html").read_text(encoding="utf-8")
        self.assertIn(
            "Presidency only. Birthdays: first name, last name, month, and day. No years.",
            page)
        self.assertNotIn("No last names", page)


    def test_lessons_new_column_order_link_next_to_title(self):
        csv = ("Sunday date,Talk title,Talk Link (paste URL),Teacher\n"
               "👉 Like 1/3/2027,👉 Talk title only,👉 Paste the talk's web address here,👉 Who is teaching\n"
               "\"Sun, Dec 13, 2026\",B,javascript:alert(1),Emily\n"
               "12/6/2026,A,https://example.org/a,Tricia\n"
               "\"Sun, Dec 20, 2026\",Sacrament Meeting Only,,No Relief Society lesson\n"
               "not a date,C,,D\n")
        self.assertEqual(rs_sheet.lessons(csv), [
            {"date": "2026-12-06", "title": "A", "teacher": "Tricia", "url": "https://example.org/a"},
            {"date": "2026-12-13", "title": "B", "teacher": "Emily", "url": ""},
            {"date": "2026-12-20", "title": "Sacrament Meeting Only", "teacher": "No Relief Society lesson", "url": ""}])

    def test_lessons_headers_are_case_insensitive(self):
        csv = ("DATE,TALK TITLE,talk link,TEACHER\n"
               "1/3/2027,God is at Your Side,https://example.org/munoz,Tricia Thurgood\n")
        self.assertEqual(rs_sheet.lessons(csv), [
            {"date": "2027-01-03", "title": "God is at Your Side", "teacher": "Tricia Thurgood", "url": "https://example.org/munoz"}])

    def test_lessons_without_header_keep_old_column_order(self):
        csv = ("12/6/2026,A,Tricia,https://example.org/a\n"
               "\"Sun, Dec 13, 2026\",B,Emily,\n")
        self.assertEqual(rs_sheet.lessons(csv), [
            {"date": "2026-12-06", "title": "A", "teacher": "Tricia", "url": "https://example.org/a"},
            {"date": "2026-12-13", "title": "B", "teacher": "Emily", "url": ""}])


    def test_lessons_without_header_new_column_order(self):
        csv = ('"Sun, Dec 6, 2026",A,https://example.org/a,Tricia\n'
               '"Sun, Dec 13, 2026",B,https://example.org/b,Emily\n'
               '"Sun, Dec 20, 2026",Sacrament Meeting Only,,No Relief Society lesson\n')
        self.assertEqual(rs_sheet.lessons(csv), [
            {"date": "2026-12-06", "title": "A", "teacher": "Tricia", "url": "https://example.org/a"},
            {"date": "2026-12-13", "title": "B", "teacher": "Emily", "url": "https://example.org/b"},
            {"date": "2026-12-20", "title": "Sacrament Meeting Only", "teacher": "No Relief Society lesson", "url": ""}])

    def test_teacher_is_never_a_url(self):
        # Header names the columns backwards relative to the data: still recovered.
        csv = ("Sunday date,Talk title,Teacher,Talk Link\n"
               "12/6/2026,A,https://example.org/a,Tricia\n")
        self.assertEqual(rs_sheet.lessons(csv), [
            {"date": "2026-12-06", "title": "A", "teacher": "Tricia", "url": "https://example.org/a"}])
        self.assertEqual(rs_sheet.check_lessons(rs_sheet.lessons(csv), csv), [])

    def test_check_catches_swapped_or_wiped_output(self):
        csv = "Sunday date,Talk title,Talk Link,Teacher\n12/6/2026,A,https://example.org/a,Tricia\n"
        bad = [{"date": "2026-12-06", "title": "A", "teacher": "https://example.org/a", "url": ""}]
        self.assertTrue(rs_sheet.check_lessons(bad, csv))
        wiped = [{"date": "2026-12-06", "title": "A", "teacher": "Tricia", "url": ""}]
        self.assertTrue(rs_sheet.check_lessons(wiped, csv))
        self.assertTrue(rs_sheet.check_lessons([], csv))

    def test_published_lessons_have_teachers_not_urls(self):
        for x in json.loads((ROOT / "data" / "rs-lessons.json").read_text(encoding="utf-8")):
            self.assertEqual(set(x), {"date", "title", "teacher", "url"})
            self.assertFalse(re.match(r"https?://", x["teacher"], re.I), x)
            self.assertTrue(x["url"] == "" or re.match(r"https?://", x["url"]), x)


if __name__ == "__main__":
    unittest.main()
