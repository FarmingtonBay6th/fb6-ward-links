#!/usr/bin/env python3
"""Turn the Relief Society presidency's sheet tabs into the public page data.

The presidency types into two tabs of their private Google Sheet
(DRAFT – FB6 Relief Society Page Content): Lessons and Birthdays.
Save each tab as CSV, then run:

    python3 tools/rs_sheet.py LESSONS.csv BIRTHDAYS.csv

It writes data/rs-lessons.json and data/rs-birthdays.json, which
orgs/relief-society/ reads. Privacy rules enforced here, whatever is typed:
Birthdays are four columns — first name, last name, month, and day. The
public name is "First Last", or just the first name when the last name is
empty. Last names keep letters, hyphens, apostrophes, and spaces (a double
last name is fine) and are capped. Birth years are stripped and never written
to the JSON. Lessons stay date, title, teacher, and link; a lesson link must
be http(s). Lessons columns are found by header name, so Teacher and
Talk Link can be in either order. Header and 👉 helper rows are skipped.
If the header row is missing, the column order is inferred from the data
(whichever of the 3rd and 4th columns holds the https:// links). A teacher
cell is never a URL: if the teacher and link cells come out swapped, they
are put back, and a URL left in the teacher cell is dropped. Before writing,
the result is checked and nothing is written if a teacher is a URL or if
every talk link would be wiped while the sheet still has links.
"""
import csv, io, json, re, sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MONTHS = ["january", "february", "march", "april", "may", "june", "july",
          "august", "september", "october", "november", "december"]
DAYS_IN = [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
FIRST_CAP = 30
LAST_CAP = 40
_YEAR = re.compile(r"\b\d{4}\b")
_NAME = re.compile(r"[^\W\d_]+(?:[-'][^\W\d_]+)*")
_PUNCT = str.maketrans({"’": "'", "‘": "'", "ʼ": "'", "‐": "-", "‑": "-", "–": "-", "—": "-"})


def rows(text):
    for r in csv.reader(io.StringIO(text)):
        r = [c.strip() for c in r]
        if not any(r) or r[0].startswith("👉") or r[0].lower() in ("sunday date", "first name"):
            continue
        yield r + [""] * (4 - len(r))


def parse_date(s):
    s = re.sub(r"^[A-Za-z]{3},\s*", "", s.strip())  # "Sun, Dec 6, 2026" -> "Dec 6, 2026"
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", s)
    if m:
        return date(int(m[3]), int(m[1]), int(m[2]))
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", s)
    if m:
        return date(int(m[1]), int(m[2]), int(m[3]))
    m = re.fullmatch(r"([A-Za-z]+)\.?\s+(\d{1,2}),?\s+(\d{4})", s)
    if m:
        mo = month_num(m[1])
        if mo:
            return date(int(m[3]), mo, int(m[2]))
    return None


def month_num(s):
    s = str(s).strip().lower().rstrip(".")
    if s.isdigit() and 1 <= int(s) <= 12:
        return int(s)
    for i, name in enumerate(MONTHS):
        if len(s) >= 3 and name.startswith(s):
            return i + 1
    return None


def _words(s):
    return _NAME.findall(_YEAR.sub(" ", str(s).translate(_PUNCT)))


def first_name(s):
    words = _words(s)
    return words[0][:FIRST_CAP].rstrip(" -'") if words else ""


def last_name(s):
    return " ".join(_words(s))[:LAST_CAP].rstrip(" -'")


def day_num(s):
    m = re.search(r"\d{1,2}", _YEAR.sub(" ", str(s)))
    return int(m.group()) if m else None


def _header_key(cell):
    """Which Lessons column a header names, or None. Case-insensitive."""
    h = re.sub(r"\s+", " ", str(cell).strip().lower())
    if not h or h.startswith("👉"):
        return None
    # Link first: "Talk Link (paste URL)" contains "talk" but is the link column.
    if "link" in h or "url" in h:
        return "link"
    if "teacher" in h:
        return "teacher"
    if "title" in h or h == "talk":
        return "title"
    if "date" in h:
        return "date"
    return None


def lesson_columns(header):
    """Map Lessons fields to column indexes from the header row.

    Works for the old order (Sunday date, Talk title, Teacher, Link) and the
    new order (Sunday date, Talk title, Talk Link, Teacher). Any field the
    header does not name falls back to the old positions: date 0, title 1,
    teacher 2, link 3. A fallback never reuses a column the header already
    assigned to another field.
    """
    found = {}
    for i, cell in enumerate(header):
        key = _header_key(cell)
        if key and key not in found:
            found[key] = i
    used = set(found.values())
    cols = dict(found)
    for key, old in (("date", 0), ("title", 1), ("teacher", 2), ("link", 3)):
        if key in cols:
            continue
        if old not in used:
            cols[key] = old
            used.add(old)
        else:
            # Old slot is taken by a named column; use the next free column.
            j = 0
            while j in used:
                j += 1
            cols[key] = j
            used.add(j)
    return cols


def _cell(row, i):
    return row[i] if 0 <= i < len(row) else ""


def _is_url(s):
    return bool(re.match(r"https?://", str(s).strip(), re.I))


def infer_columns(table):
    """Column order when the Lessons header row is missing.

    Old order (date, title, teacher, link) unless the data rows show the
    links in the 3rd column and not the 4th, which is the new order
    (date, title, Talk Link, teacher).
    """
    links_third = links_fourth = 0
    for r in table:
        if not any(r) or r[0].startswith("👉") or not parse_date(r[0]):
            continue
        links_third += _is_url(_cell(r, 2))
        links_fourth += _is_url(_cell(r, 3))
    if links_third > links_fourth:
        return {"date": 0, "title": 1, "link": 2, "teacher": 3}
    return {"date": 0, "title": 1, "teacher": 2, "link": 3}


def lessons(text):
    table = []
    for r in csv.reader(io.StringIO(text)):
        table.append([c.strip() for c in r])
    cols = None
    no_header = None
    out = []
    for r in table:
        if not any(r):
            continue
        if cols is None:
            keys = {_header_key(c) for c in r}
            if "date" in keys and "title" in keys:
                cols = lesson_columns(r)
                continue
        if r[0].startswith("👉") or r[0].lower() in ("sunday date", "first name"):
            continue
        if cols is None:
            if no_header is None:
                no_header = infer_columns(table)
            cols = no_header
        d = _cell(r, cols["date"])
        title = _cell(r, cols["title"])
        teacher = _cell(r, cols["teacher"])
        link = _cell(r, cols["link"])
        when = parse_date(d)
        if not when or not title:
            continue
        # A teacher is never a web address. If the two came out swapped, swap back.
        if _is_url(teacher) and not _is_url(link):
            teacher, link = link, teacher
        if _is_url(teacher):
            teacher = ""
        link = link if _is_url(link) else ""
        out.append({"date": when.isoformat(), "title": title[:140], "teacher": teacher[:80], "url": link})
    return sorted(out, key=lambda x: x["date"])


def sheet_has_links(text):
    """True if any Lessons data cell is an http(s) link."""
    for r in csv.reader(io.StringIO(text)):
        if r and r[0].strip().startswith("👉"):
            continue
        if any(_is_url(c) for c in r):
            return True
    return False


def check_lessons(les, lessons_csv):
    """Problems that mean the Lessons columns were misread. Empty list = OK."""
    problems = []
    for x in les:
        if _is_url(x.get("teacher", "")):
            problems.append(f"{x['date']}: teacher is a URL ({x['teacher'][:60]})")
    if les and sheet_has_links(lessons_csv) and not any(x.get("url") for x in les):
        problems.append("the sheet has talk links but none reached the output")
    if not les:
        problems.append("no lessons were read from the sheet")
    return problems


def birthdays(text):
    out = []
    for first, last, mon, day, *_ in rows(text):
        n, ln = first_name(first), last_name(last)
        if n and ln:
            n = f"{n} {ln}"
        m = month_num(_YEAR.sub(" ", str(mon)))
        d = day_num(day)
        if n and m and d and 1 <= d <= DAYS_IN[m - 1]:
            out.append({"name": n, "month": m, "day": d})
    # Same calendar day keeps the sheet's row order.
    return sorted(out, key=lambda x: (x["month"], x["day"]))


def main(argv):
    if len(argv) != 3:
        sys.exit(__doc__)
    lessons_csv = Path(argv[1]).read_text(encoding="utf-8")
    les = lessons(lessons_csv)
    problems = check_lessons(les, lessons_csv)
    if problems:
        sys.exit("refusing to write Relief Society data; columns look misread:\n  " + "\n  ".join(problems))
    bds = birthdays(Path(argv[2]).read_text(encoding="utf-8"))
    (ROOT / "data" / "rs-lessons.json").write_text(json.dumps(les, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (ROOT / "data" / "rs-birthdays.json").write_text(json.dumps(bds, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"wrote {len(les)} lessons, {len(bds)} birthdays")


if __name__ == "__main__":
    main(sys.argv)
