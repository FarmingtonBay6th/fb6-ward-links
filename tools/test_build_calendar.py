#!/usr/bin/env python3
"""Primary events from the Church feed: keep ours, drop other wards' Temple and Priesthood Prep copies. Run: python3 tools/test_build_calendar.py"""
import json, shutil, subprocess, sys, tempfile, unittest
from datetime import datetime, timedelta
from pathlib import Path

SRC = Path(__file__).resolve().parent / "build_calendar.py"

def vevent(uid, title, start, loc="Eagle Shore Meetinghouse\\, 549 S 1525 W"):
    s = start.strftime("%Y%m%dT%H%M%S"); e = (start + timedelta(hours=1)).strftime("%Y%m%dT%H%M%S")
    return f"BEGIN:VEVENT\nUID:{uid}\nSUMMARY:{title}\nLOCATION:{loc}\nDTSTART;TZID=America/Denver:{s}\nDTEND;TZID=America/Denver:{e}\nEND:VEVENT\n"

class PrimaryFeed(unittest.TestCase):
    def build(self, events):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "tools").mkdir(); shutil.copy(SRC, Path(tmp) / "tools" / "build_calendar.py")
            feed = Path(tmp) / "feed.ics"; feed.write_text("BEGIN:VCALENDAR\n" + "".join(events) + "END:VCALENDAR\n")
            subprocess.run([sys.executable, str(Path(tmp) / "tools" / "build_calendar.py"), str(feed)], check=True, capture_output=True)
            data = json.loads((Path(tmp) / "data" / "calendar.json").read_text())
            primary = (Path(tmp) / "calendar" / "feeds" / "primary.ics").read_text()
            return data["events"], primary

    def test_ward_primary_kept_other_ward_prep_dropped(self):
        d = datetime.now() + timedelta(days=10)
        unit, stake = " - Farmington Bay 6th Ward - Primary", " - Farmington Utah Farmington Bay Stake - Farmington Utah Farmington Bay Stake Activities"
        events, primary = self.build([
            vevent("a1", "Temple & Priesthood Preparation Meeting (6th Ward)" + unit, d),
            vevent("a2", "Valiant 9-10 Girls Activity" + unit, d + timedelta(days=1)),
            vevent("s1", "Temple and Priesthood Prep meeting" + stake, d),
            vevent("s2", "Temple and Priesthood Preparation Meeting" + stake, d + timedelta(days=2)),
            vevent("s3", "5th Ward Temple and Priesthood Preparation Fireside" + stake, d + timedelta(days=3)),
            vevent("s4", "Mission Prep" + stake, d + timedelta(days=4)),
        ])
        got = sorted((e["calendar"], e["title"]) for e in events)
        # Same-day stake "Prep meeting" is another ward's copy; the later untagged
        # "Preparation Meeting" is stake-wide and is kept. The 5th Ward fireside is dropped.
        self.assertEqual(got, [("Primary", "Temple & Priesthood Preparation Meeting"), ("Primary", "Valiant 9-10 Girls Activity"),
                               ("Stake Activities", "Mission Prep"), ("Stake Activities", "Temple and Priesthood Preparation Meeting")])
        self.assertIn("Temple & Priesthood Preparation Meeting", primary.replace("\\", ""))
        self.assertNotIn("Fireside", primary)
        self.assertIn("REFRESH-INTERVAL;VALUE=DURATION:PT12H", primary)
        self.assertIn("X-PUBLISHED-TTL:PT12H", primary)

if __name__ == "__main__":
    unittest.main()
