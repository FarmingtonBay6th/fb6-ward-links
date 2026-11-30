#!/usr/bin/env python3
"""Turn the Relief Society presidency's sheet tabs into the public page data.

The presidency types into two tabs of their private Google Sheet
(DRAFT – FB6 Relief Society Page Content): Lessons and Birthdays.
Save each tab as CSV, then run:

    python3 tools/rs_sheet.py LESSONS.csv BIRTHDAYS.csv

It writes data/rs-lessons.json and data/rs-birthdays.json, which
orgs/relief-society/ reads. Privacy rules enforced here, whatever is typed:
birthdays keep the FIRST NAME ONLY plus month and day (no last name, no year);
lesson links must be http(s). Header and 👉 helper rows are skipped.
"""
import csv, io, json, re, sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MONTHS = ["january", "february", "march", "april", "may", "june", "july",
          "august", "september", "october", "november", "december"]
DAYS_IN = [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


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


def first_name(s):
    words = re.findall(r"[^\W\d_][^\s,]*", s)
    return words[0][:30] if words else ""


def lessons(text):
    out = []
    for d, title, teacher, link, *_ in rows(text):
        when = parse_date(d)
        if not when or not title:
            continue
        link = link if re.match(r"https?://", link) else ""
        out.append({"date": when.isoformat(), "title": title[:140], "teacher": teacher[:80], "url": link})
    return sorted(out, key=lambda x: x["date"])


def birthdays(text):
    out = []
    for name, mon, day, *_ in rows(text):
        n, m = first_name(name), month_num(mon)
        try:
            d = int(float(day))
        except ValueError:
            continue
        if n and m and 1 <= d <= DAYS_IN[m - 1]:
            out.append({"name": n, "month": m, "day": d})
    return sorted(out, key=lambda x: (x["month"], x["day"], x["name"]))


def main(argv):
    if len(argv) != 3:
        sys.exit(__doc__)
    les = lessons(Path(argv[1]).read_text(encoding="utf-8"))
    bds = birthdays(Path(argv[2]).read_text(encoding="utf-8"))
    (ROOT / "data" / "rs-lessons.json").write_text(json.dumps(les, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (ROOT / "data" / "rs-birthdays.json").write_text(json.dumps(bds, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"wrote {len(les)} lessons, {len(bds)} birthdays")


if __name__ == "__main__":
    main(sys.argv)
