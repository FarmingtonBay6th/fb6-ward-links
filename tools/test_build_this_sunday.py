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

class MusicRowTests(unittest.TestCase):
    """Hymns come from the Weekly Music CSV when the program JSON doesn't list them (since Nov 22)."""
    CSV = ("Farmington Bay 6th Ward — Sacrament Music\n(note line)\n"
           "Date,Opening Hymn,Opening Last Sung,Sacrament Hymn,Sacrament Last Sung,Special Music (optional),Type (optional),Leader (optional),Closing Hymn,Closing Last Sung,Chorister,Organist\n"
           '"Sun Dec 6, 2026",#206 — Away in a Manger,,"#172 — In Humility, Our Savior",,,,,#204 — Silent Night,,Brandon O\'Brien,Genae O\'Brien\n'
           '"Sun Dec 13, 2026",#207 — It Came upon the Midnight Clear,,"#170 — God, Our Father, Hear Us Pray",,Light Up Our Life,Special Musical Number,"Anna Cox, Joy Gunn",#210 — With Wondering Awe,,Kara Huff,Karen Bitton\n')

    def setUp(self):
        import datetime, tempfile
        self.dir = tempfile.TemporaryDirectory()
        self.csv = Path(self.dir.name) / "weekly_music.csv"
        self.csv.write_text(self.CSV, encoding="utf-8")
        self.dec13 = datetime.date(2026, 12, 13)

    def tearDown(self):
        self.dir.cleanup()

    def test_reads_the_sundays_hymns_and_special(self):
        mu = mod.music_row(self.dec13, str(self.csv))
        self.assertEqual(mu["opening"], "#207 — It Came upon the Midnight Clear")
        self.assertEqual(mu["sacrament"], "#170 — God, Our Father, Hear Us Pray")
        self.assertEqual(mu["closing"], "#210 — With Wondering Awe")
        self.assertEqual(mu["special"], "Light Up Our Life (Special Musical Number, Anna Cox, Joy Gunn)")
        self.assertEqual((mu["chorister"], mu["organist"]), ("Kara Huff", "Karen Bitton"))

    def test_missing_file_or_week_gives_nothing(self):
        import datetime
        self.assertEqual(mod.music_row(self.dec13, str(Path(self.dir.name) / "nope.csv")), {})
        self.assertEqual(mod.music_row(datetime.date(2026, 12, 27), str(self.csv)), {})

    def test_built_page_lists_hymns_from_the_music_csv(self):
        import json, os, shutil, subprocess, sys, tempfile
        repo = Path(__file__).resolve().parent.parent
        work = Path(tempfile.mkdtemp())
        try:
            shutil.copytree(repo, work / "repo", ignore=shutil.ignore_patterns(".git", "__pycache__"))
            data = work / "data"
            data.mkdir()
            (data / "weekly_music.csv").write_text(self.CSV, encoding="utf-8")
            (data / "2026-12-13.json").write_text(json.dumps({
                "date": "2026-12-13",
                "agenda": {"presiding": "Bishop Drommond", "conducting": "Cal Squires",
                            "invocation": "Camille Butterfield", "benediction": "Shon Call"},
                "conducting": {},
                "program": [["divider", "Administration of the Sacrament"], ["row", "Speaker", "Jed Barber"],
                             ["special"], ["row", "Speaker", "Scott Adamson"]],
            }), encoding="utf-8")
            env = dict(os.environ, no_proxy="*", NO_PROXY="*")
            subprocess.run([sys.executable, "tools/build_this_sunday.py", str(data / "2026-12-13.json")],
                           cwd=work / "repo", check=True, capture_output=True, env=env)
            page = (work / "repo" / "this-sunday" / "index.html").read_text(encoding="utf-8")
            order = page.split('<ol class="order">')[1].split("</ol>")[0]
            labels = [x.split("</span>")[0] for x in order.split('<span class="lab">')[1:]]
            self.assertEqual(labels, ["Opening Hymn", "Invocation", "Ward and Stake Business", "Sacrament Hymn",
                                      "Speaker", "Musical Number", "Speaker", "Closing Hymn", "Benediction"])
            self.assertIn("It Came upon the Midnight Clear", order)
            self.assertIn("God, Our Father, Hear Us Pray", order)
            self.assertIn("With Wondering Awe", order)
            self.assertIn("Light Up Our Life", order)
        finally:
            shutil.rmtree(work)

class WelcomeBaptizedTests(unittest.TestCase):
    """2026-12-12 (Adam): members baptized in the 7 days before the Sunday are welcomed by name on This Sunday."""
    import datetime as _dt
    SUN = _dt.date(2026, 12, 13)

    def test_data_entries_in_the_past_7_days_are_welcomed(self):
        items = [{"date": "2026-12-12", "names": ["Kai Jenkins", "Magnolia Loock"]},
                 {"date": "2026-12-19", "names": ["James Burton"]},      # upcoming, not welcomed
                 {"date": "2026-12-05", "names": ["Too Old"]},           # 8 days back
                 {"date": "2026-12-13", "names": ["Same Day"]}]
        got = mod.recent_baptisms(items, self.SUN)
        self.assertEqual([g["names"] for g in got], [["Kai Jenkins", "Magnolia Loock"]])
        self.assertEqual(mod.recent_baptisms([{"date": "2026-12-06", "names": ["A One"]}], self.SUN)[0]["names"], ["A One"])

    def test_hub_calendar_note_supplies_names_and_dedupes_with_data(self):
        ev = [{"title": "Farmington Bay Stake Baptism Day", "kind": "baptism", "start": "2026-12-12T06:00:00-07:00",
               "note": "Maggie Loock and Kai Jenkins from our ward are being baptized."}]
        self.assertEqual(mod.recent_baptisms([], self.SUN, ev)[0]["names"], ["Maggie Loock", "Kai Jenkins"])
        both = mod.recent_baptisms([{"date": "2026-12-12", "names": ["Kai Jenkins", "Magnolia Loock"]}], self.SUN, ev)
        self.assertEqual(sorted(both[0]["names"]), ["Kai Jenkins", "Magnolia Loock"])
        nameless = [{"title": "Farmington Bay Stake Baptism Day", "kind": "baptism", "start": "2026-12-12T06:00:00-07:00"}]
        self.assertEqual(mod.recent_baptisms([], self.SUN, nameless), [])

    def test_blocked_names_and_titles_never_appear(self):
        got = mod.recent_baptisms([{"date": "2026-12-12", "names": ["Sister Ann Lee", "Justin Huff"]}], self.SUN)
        self.assertEqual(got[0]["names"], ["Ann Lee"])

    def test_card_wording_and_empty_week(self):
        card = mod.welcome_card(mod.recent_baptisms([{"date": "2026-12-12", "names": ["Kai Jenkins", "Magnolia Loock"]}], self.SUN))
        self.assertIn("Welcome, Newly Baptized", card)
        self.assertIn("Kai Jenkins and Magnolia Loock", card)
        self.assertIn("Baptized Saturday, December 12.", card)
        self.assertIn("We rejoice with you as you follow Jesus Christ.", card)
        self.assertNotIn("fold of God", card)
        self.assertEqual(mod.welcome_card([]), "")

    def test_built_page_has_the_welcome_above_the_lead_and_keeps_the_quest_lock(self):
        import json, os, shutil, subprocess, sys, tempfile
        repo = Path(__file__).resolve().parent.parent
        work = Path(tempfile.mkdtemp())
        try:
            shutil.copytree(repo, work / "repo", ignore=shutil.ignore_patterns(".git", "__pycache__"))
            (work / "data").mkdir()
            (work / "data" / "2026-12-13.json").write_text(json.dumps({
                "date": "2026-12-13", "agenda": {"presiding": "Bishop Drommond", "conducting": "Cal Squires"}, "conducting": {},
                "program": [], "kids_quest_maze": {"title": "The Christmas Quest"},
                "baptisms": [{"date": "2026-12-12", "names": ["Kai Jenkins", "Magnolia Loock"]}, {"date": "2026-12-19", "names": ["James Burton"]}],
            }), encoding="utf-8")
            env = dict(os.environ, no_proxy="*", NO_PROXY="*", PYTHONDONTWRITEBYTECODE="1")
            subprocess.run([sys.executable, "tools/build_this_sunday.py", str(work / "data" / "2026-12-13.json")],
                           cwd=work / "repo", check=True, capture_output=True, env=env)
            page = (work / "repo" / "this-sunday" / "index.html").read_text(encoding="utf-8")
            self.assertIn('id="welcome-baptized"', page)
            self.assertLess(page.index('id="welcome-baptized"'), page.index('class="lead"'))
            self.assertNotIn("James Burton", page.split('id="welcome-baptized"')[1].split("</section>")[0])
            self.assertIn('data-starts="2026-12-13T13:00:00-07:00"', page)
        finally:
            shutil.rmtree(work)

    def test_dec_27_welcomes_james_burton_with_the_plain_wording(self):
        import json, os, shutil, subprocess, sys, tempfile
        repo = Path(__file__).resolve().parent.parent
        work = Path(tempfile.mkdtemp())
        try:
            shutil.copytree(repo, work / "repo", ignore=shutil.ignore_patterns(".git", "__pycache__"))
            (work / "data").mkdir()
            (work / "data" / "2026-12-27.json").write_text(json.dumps({
                "date": "2026-12-27",
                "agenda": {
                    "presiding": "Bishop Drommond", "conducting": "Cal Squires",
                    "invocation": "Anders Barker", "benediction": "Molly Todd",
                },
                "conducting": {},
                "program": [],
                "kids_quest_maze": {"title": "The Christmas Quest", "mode": "Hard mode"},
                "baptisms": [],
            }), encoding="utf-8")
            env = dict(os.environ, no_proxy="*", NO_PROXY="*", PYTHONDONTWRITEBYTECODE="1")
            subprocess.run([sys.executable, "tools/build_this_sunday.py", str(work / "data" / "2026-12-27.json")],
                           cwd=work / "repo", check=True, capture_output=True, env=env)
            page = (work / "repo" / "this-sunday" / "index.html").read_text(encoding="utf-8")
            welcome = page.split('id="welcome-baptized"')[1].split("</section>")[0]
            self.assertIn("James Burton", welcome)
            self.assertIn("We rejoice with you as you follow Jesus Christ.", welcome)
            self.assertNotIn("fold of God", page)
            self.assertNotIn("Hard mode", page)
            self.assertNotIn("quest-key-2026-12-27", page)
            live = (repo / "this-sunday" / "index.html").read_text(encoding="utf-8")
            self.assertIn("Opening Hymn", live)
            self.assertIn("Hymns", live)
            self.assertIn('<details open id="hymns"><summary><span>Hymns', live)
            self.assertIn('href="#program"', live)
            self.assertIn('href="#hymns"', live)
            self.assertIn('id="little-disciples"', page)
            self.assertIn('id="ld-play"', page)
            self.assertIn('data-week="2026-12-27"', page)
            self.assertIn("https://farmingtonbay6th.github.io/bay-6-disciples/", page)
            self.assertNotIn("bay-6-disciples.apps.grok.bot", page)
            self.assertIn("Open Bay 6 Disciples", page)
        finally:
            shutil.rmtree(work)


class NewChurchTimeTests(unittest.TestCase):
    """From Sunday, January 3, 2027 church is 9:00-11:00 AM MT; earlier Sundays keep 12:00 PM and the 1:00 PM unlock."""
    def test_unlock_moves_to_11am_from_jan_3_2027(self):
        self.assertEqual(mod.quest_unlock_iso("2026-12-27"), "2026-12-27T13:00:00-07:00")
        self.assertEqual(mod.quest_unlock_iso("2027-01-03"), "2027-01-03T11:00:00-07:00")
        self.assertEqual(mod.quest_unlock_iso("2027-07-11"), "2027-07-11T11:00:00-06:00")

    def test_locked_wording_follows_the_unlock_time(self):
        self.assertIn("Come back after 1:00 PM", mod.quest_key_block("2026-12-13", has_pdf=True))
        jan = mod.quest_key_block("2027-01-03", has_pdf=True)
        self.assertIn("Come back after 11:00 AM", jan)
        self.assertIn('data-starts="2027-01-03T11:00:00-07:00"', jan)

    def test_meeting_time_label(self):
        self.assertEqual(mod.meeting_time_label("2026-12-27"), "12:00 PM")
        self.assertEqual(mod.meeting_time_label("2027-01-03"), "9:00 AM")
        self.assertEqual(mod.meeting_time_label("2027-01-10"), "9:00 AM")


if __name__ == "__main__":
    unittest.main()
