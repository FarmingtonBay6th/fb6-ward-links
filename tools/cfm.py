#!/usr/bin/env python3
"""Pick the Come, Follow Me week that contains a date (America/Denver, Monday–Sunday)."""
import json
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "come-follow-me.json"
TZ = ZoneInfo("America/Denver")

def denver_today(now=None):
    if isinstance(now, date) and not isinstance(now, datetime):
        return now
    if now is None:
        now = datetime.now(TZ)
    elif now.tzinfo is None:
        now = now.replace(tzinfo=TZ)
    return now.astimezone(TZ).date()

def load_weeks(path=DATA):
    data = json.loads(Path(path).read_text())
    return data.get("weeks") or []

def pick(weeks, day):
    """Return the week whose Monday–Sunday range contains day, or None."""
    if isinstance(day, datetime):
        day = denver_today(day)
    key = day.isoformat() if isinstance(day, date) else str(day)
    found = [w for w in weeks if w.get("start") and w.get("end") and w["start"] <= key <= w["end"]]
    if not found:
        return None
    # If two entries ever overlap, prefer the one that starts later (e.g. a special week).
    found.sort(key=lambda w: w["start"])
    return found[-1]

def quoted_title(title):
    t = (title or "").strip()
    if not t:
        return ""
    if t[0] in "\"“'":
        return t
    return f"“{t}”"

def format_dates(week):
    start = date.fromisoformat(week["start"])
    end = date.fromisoformat(week["end"])
    if start.year == end.year and start.month == end.month:
        label = f"{start:%B} {start.day}–{end.day}"
    elif start.year == end.year:
        label = f"{start:%B} {start.day}–{end:%B} {end.day}"
    else:
        label = f"{start:%B} {start.day}–{end:%B} {end.day}, {end.year}"
    return label

def meta_line(week):
    dates = format_dates(week)
    scriptures = (week.get("scriptures") or "").strip()
    return f"{dates} · {scriptures}" if scriptures else dates

def current_week(day=None, path=DATA):
    return pick(load_weeks(path), denver_today(day))
