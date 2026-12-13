#!/usr/bin/env python3
"""Keep 6th Ward and stake-wide events; drop other wards' bookings. Run: python3 tools/test_build_calendar.py"""
import json, shutil, subprocess, sys, tempfile, unittest
from datetime import datetime, timedelta
from pathlib import Path

SRC = Path(__file__).resolve().parent / "build_calendar.py"
UNIT = " - Farmington Bay 6th Ward - Primary"
STAKE = " - Farmington Utah Farmington Bay Stake - Farmington Utah Farmington Bay Stake Activities"

def vevent(uid, title, start, loc="Eagle Shore Meetinghouse\\, 549 S 1525 W", desc=""):
    s = start.strftime("%Y%m%dT%H%M%S")
    e = (start + timedelta(hours=1)).strftime("%Y%m%dT%H%M%S")
    lines = ["BEGIN:VEVENT", f"UID:{uid}", f"SUMMARY:{title}", f"LOCATION:{loc}",
             f"DTSTART;TZID=America/Denver:{s}", f"DTEND;TZID=America/Denver:{e}"]
    if desc:
        lines.append("DESCRIPTION:" + desc.replace("\n", "\\n"))
    lines.append("END:VEVENT")
    return "\n".join(lines) + "\n"

class WardAndStakeFilter(unittest.TestCase):
    def build(self, events, *flags):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "tools").mkdir(); shutil.copy(SRC, Path(tmp) / "tools" / "build_calendar.py")
            feed = Path(tmp) / "feed.ics"
            feed.write_text("BEGIN:VCALENDAR\n" + "".join(events) + "END:VCALENDAR\n")
            subprocess.run([sys.executable, str(Path(tmp) / "tools" / "build_calendar.py"), str(feed), *flags],
                           check=True, capture_output=True)
            data = json.loads((Path(tmp) / "data" / "calendar.json").read_text())
            primary = (Path(tmp) / "calendar" / "feeds" / "primary.ics").read_text()
            return data["events"], primary

    def test_keeps_ours_and_stake_wide_drops_other_units(self):
        d = datetime.now() + timedelta(days=10)
        events, primary = self.build([
            vevent("ours", "Temple & Priesthood Preparation Meeting (6th Ward)" + UNIT, d,
                   desc="All Valiant 10 children and their parents are invited."),
            vevent("activity", "Valiant 9-10 Girls Activity" + UNIT, d + timedelta(days=1)),
            # Other ward named only in the notes, Greens Building — not ours, not stake-wide.
            vevent("dec6", "Temple and Priesthood Preparation Meeting" + STAKE, d + timedelta(days=2),
                   loc="79 South 1525 West", desc="Primary President, Greens Building, 3:30-5:30 p.m."),
            # Spring Creek Ward named in the description on the same day as ours.
            vevent("dec13copy", "Temple and Priesthood Prep meeting" + STAKE, d,
                   loc="79 South 1525 West", desc="Spring Creek Ward, Greens Building Primary Room"),
            vevent("fifth", "5th Ward Temple and Priesthood Preparation Fireside" + STAKE, d + timedelta(days=3),
                   loc="14 Bonanza Road"),
            # Stake-wide event whose contact happens to list another ward.
            vevent("hoops", "Stake Men's Basketball" + STAKE, d + timedelta(days=4),
                   desc="8th Ward, Stake Men's Athletic Director, Stake Center Gym"),
            # Unit booking that only names the ward in the notes.
            vevent("pickle", "Relief society pickleball" + STAKE, d + timedelta(days=5),
                   loc="14 Bonanza Road", desc="2nd Ward YW advisor, Ranches Building"),
            vevent("party", "Ward Christmas Party" + STAKE, d + timedelta(days=6),
                   loc="14 Bonanza Road", desc="1st Ward RS Pres. Ranches Entire Building"),
            vevent("mission", "Mission Prep" + STAKE, d + timedelta(days=7),
                   desc="Sophomores, Juniors and Seniors are all invited to attend"),
            vevent("ours-party", "6th Ward Christmas Party" + STAKE, d + timedelta(days=8)),
        ])
        got = sorted((e["calendar"], e["title"]) for e in events)
        self.assertEqual(got, [
            ("Primary", "Temple & Priesthood Preparation Meeting"),
            ("Primary", "Valiant 9-10 Girls Activity"),
            ("Stake Activities", "6th Ward Christmas Party"),
            ("Stake Activities", "Mission Prep"),
            ("Stake Activities", "Stake Men's Basketball"),
        ])
        self.assertIn("Temple & Priesthood Preparation Meeting", primary.replace("\\", ""))
        self.assertNotIn("Fireside", primary)
        self.assertIn("REFRESH-INTERVAL;VALUE=DURATION:PT12H", primary)
        self.assertIn("X-PUBLISHED-TTL:PT12H", primary)

    def test_stake_wide_prep_wording_is_kept(self):
        d = datetime.now() + timedelta(days=12)
        events, _ = self.build([
            vevent("sw", "Temple and Priesthood Preparation Meeting" + STAKE, d,
                   desc="Stake-wide meeting for all wards in the Farmington Bay Stake"),
        ])
        self.assertEqual([(e["calendar"], e["title"]) for e in events],
                         [("Stake Activities", "Temple and Priesthood Preparation Meeting")])

class Baptisms(unittest.TestCase):
    build = WardAndStakeFilter.build

    def test_baptism_rules_and_stake_day_note(self):
        d = datetime(2026, 12, 12, 6, 0)
        events, primary = self.build([
            vevent("day", "Farmington Bay Stake Baptism Day" + STAKE, d, desc="Day set aside for children 8 years of age."),
            vevent("day2", "Farmington Bay Stake Baptism Day" + STAKE, datetime(2027, 1, 9, 6, 0)),
            vevent("james", "James Burton Baptism" + STAKE, datetime(2026, 12, 19, 9, 0),
                   desc="Jasmine Burton 6th Ward, Primary 1st Counselor, Stake Center, Baptism font"),
            vevent("away", "Baptism of child from out of town" + STAKE, datetime(2026, 12, 19, 10, 30),
                   desc="Jerald Taylor, Bishop 7th Ward, Stake Center, Baptismal font room"),
            vevent("other", "Jane Doe Baptism" + STAKE, datetime(2026, 12, 20, 10, 0), desc="Stake Center"),
        ], "--preview")
        by = {(e["title"], e["start"][:10]): e for e in events}
        self.assertNotIn(("Baptism of child from out of town", "2026-12-19"), by)
        self.assertNotIn(("Jane Doe Baptism", "2026-12-20"), by)
        james = by[("James Burton Baptism", "2026-12-19")]
        self.assertEqual(james["kind"], "baptism")
        self.assertEqual(james["location"], "Eagle Shore Meetinghouse, 549 S 1525 W, Farmington")
        day = by[("Farmington Bay Stake Baptism Day", "2026-12-12")]
        self.assertEqual(day["kind"], "baptism")
        self.assertEqual(day["note"], "Maggie Loock and Kai Jenkins from our ward are being baptized.")
        self.assertNotIn("note", by[("Farmington Bay Stake Baptism Day", "2027-01-09")])
        self.assertNotIn("Williams", json.dumps(events))


class ReliefSocietyDescriptions(unittest.TestCase):
    build = WardAndStakeFilter.build
    RS = " - Farmington Bay 6th Ward - Relief Society"

    def test_only_relief_society_keeps_description_as_plain_text(self):
        d = datetime.now() + timedelta(days=10)
        close = "<" + "/script>"
        events, _ = self.build([
            vevent("rs1", "Relief Society Temple & Table" + self.RS, d,
                   desc="<p>Temple session</p><script>alert(1)" + close + "<br>Lunch after. Sign up: https://example.com/rs"),
            vevent("rs2", "Quarterly Cleaning" + self.RS, d + timedelta(days=1), desc=r"Bring gloves\nand bags"),
            vevent("pr", "Valiant 9-10 Girls Activity" + UNIT, d + timedelta(days=2), desc="Primary notes stay private"),
            vevent("ym", "Priests: Basketball - Farmington Bay 6th Ward - Young Men", d + timedelta(days=3), desc="YM notes stay private"),
        ])
        by = {e["title"]: e for e in events}
        rs = by["Relief Society Temple & Table"]
        self.assertEqual(rs["description"], "Temple session\n\nLunch after. Sign up: https://example.com/rs")
        self.assertNotIn("alert", rs["description"])
        self.assertEqual(by["Quarterly Cleaning"]["description"], "Bring gloves\nand bags")
        for title in ("Valiant 9-10 Girls Activity", "Priests: Basketball"):
            self.assertNotIn("description", by[title])
        self.assertNotIn("stay private", json.dumps(events))

    def test_relief_society_attachment_links(self):
        d = datetime.now() + timedelta(days=10)
        ev = vevent("rsa", "RS Activity" + self.RS, d, desc="See flyer")
        ev = ev.replace("END:VEVENT", "ATTACH:https://example.com/flyer.pdf\nATTACH;VALUE=BINARY;ENCODING=BASE64:AAAA\nEND:VEVENT")
        other = vevent("pra", "Primary Activity" + UNIT, d + timedelta(days=1))
        other = other.replace("END:VEVENT", "ATTACH:https://example.com/primary.pdf\nEND:VEVENT")
        events, _ = self.build([ev, other])
        by = {e["title"]: e for e in events}
        self.assertEqual(by["RS Activity"]["attachments"], ["https://example.com/flyer.pdf"])
        self.assertNotIn("attachments", by["Primary Activity"])


if __name__ == "__main__":
    unittest.main()
