#!/usr/bin/env python3
"""Rebuild color/index.html so the current coloring week is linked.

This week's page stays visible through its Sunday (the date in the filename).
If this week's page is not posted yet, the most recent earlier page stays up.
Image and PDF files are never deleted.

    python3 tools/refresh_dated_downloads.py
    python3 tools/refresh_dated_downloads.py --check   # exit 1 if index.html would change
"""
import argparse
import datetime
import html
import re
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
COLOR = ROOT / "color"
TZ = ZoneInfo("America/Denver")
DATE_RE = re.compile(r"^coloring-(\d{4}-\d{2}-\d{2})\.(pdf|png)$")

def denver_today(now=None):
    now = now or datetime.datetime.now(TZ)
    if now.tzinfo is None:
        now = now.replace(tzinfo=TZ)
    return now.astimezone(TZ).date()

def weeks_on_disk():
    found = {}
    for p in COLOR.iterdir():
        m = DATE_RE.match(p.name)
        if not m:
            continue
        day = m.group(1)
        rec = found.setdefault(day, {"date": day, "pdf": False, "png": False, "preview": (COLOR / f"coloring-{day}-preview.png").exists()})
        rec[m.group(2)] = True
    return found

def current_week(today=None):
    """This week's coloring set, or the most recent earlier set if this week is not posted yet."""
    today = today or denver_today()
    key = today.isoformat()
    weeks = weeks_on_disk()
    for day in sorted(weeks):
        if day >= key:
            rec = weeks[day]
            if rec["pdf"] or rec["png"]:
                return rec
    past = [day for day in sorted(weeks) if day < key and (weeks[day]["pdf"] or weeks[day]["png"])]
    if not past:
        return None
    rec = dict(weeks[past[-1]])
    rec["fallback"] = True
    return rec

WEEKS = COLOR / "weeks.json"

def load_week_meta():
    if not WEEKS.exists():
        return {}
    try:
        import json
        data = json.loads(WEEKS.read_text())
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}

def save_week_meta(day, title, ref):
    import json
    data = load_week_meta()
    data[day] = {"title": title, "ref": ref}
    WEEKS.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")

def title_ref_for(day, current_html, title=None, ref=None):
    """Prefer a just-published title, then color/weeks.json, then the live page."""
    meta = load_week_meta().get(day) or {}
    if title:
        return title, ref or meta.get("ref") or ""
    if meta.get("title"):
        return meta["title"], meta.get("ref") or ""
    got_title, got_ref = "Color and Remember Jesus", ""
    if f"coloring-{day}" in current_html:
        hm = re.search(r"<h2[^>]*>([^<]+)</h2>", current_html)
        rm = re.search(r'<div class="soft">([^<]*)</div>', current_html)
        if hm:
            got_title = html.unescape(hm.group(1).strip())
        if rm:
            got_ref = html.unescape(rm.group(1).strip())
    return got_title, got_ref

def render(week, title, ref):
    esc = lambda s: html.escape(s, quote=False)
    head = '''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex, nofollow"><title>Crayons &amp; Covenants · Farmington Bay 6th Ward</title><meta name="theme-color" content="#005175">
<style>:root{--ink:#2b2420;--soft:#6d625a;--bg:#faf6f0;--card:#fff;--line:#e8dfd3;--accent:#005175;--gold:#c9a24a}*{box-sizing:border-box}
html,body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Arial,sans-serif}
header{position:relative;background:linear-gradient(160deg,#005175,#003a55);color:#fff;padding:20px 20px 24px;text-align:center;border-bottom-left-radius:22px;border-bottom-right-radius:22px;border-bottom:4px solid var(--gold)}
header a.back{position:absolute;left:14px;top:12px;color:#fff;opacity:.85;text-decoration:none;font-size:15px} header h1{font:italic 400 28px/1.15 Georgia,serif;margin:18px 0 6px} header p{margin:0 auto;max-width:28em;font:italic 15px/1.45 Georgia,serif;opacity:.92}
main{max-width:560px;margin:0 auto;padding:16px 14px 30px;text-align:center} .sheet{display:block;width:100%;max-width:420px;margin:6px auto 14px;border:1px solid var(--line);border-radius:12px;box-shadow:0 4px 14px rgba(0,0,0,.08);background:#fff}
.big{display:block;background:var(--accent);color:#fff;text-decoration:none;font-weight:700;font-size:19px;padding:16px 18px;border-radius:16px;margin:10px 0;border:2px solid var(--gold)}
.alt{display:block;background:#e3eef4;color:var(--accent);text-decoration:none;font-weight:600;padding:12px;border-radius:14px} .soft{color:var(--soft);font-size:14px}
.hint{margin:8px 0 10px;color:var(--soft);font-size:15px} #color-palette{display:grid;grid-template-columns:repeat(6,44px);justify-content:center;gap:8px;margin:0 auto 10px;max-width:320px}
.swatch{width:44px;height:44px;border-radius:50%;border:3px solid #fff;box-shadow:0 0 0 1.5px var(--line);padding:0}
.swatch[aria-pressed=true]{box-shadow:0 0 0 3px var(--accent)}
.tools{display:flex;flex-wrap:wrap;justify-content:center;gap:8px;margin:0 0 10px}
.tools button{min-height:44px;padding:10px 14px;border-radius:12px;border:1.5px solid var(--line);background:var(--card);color:var(--accent);font:700 15px/1 inherit}
.tools button[aria-pressed=true]{background:#fff8e8;border-color:var(--gold)}
#color-canvas{display:block;width:100%;max-width:420px;margin:0 auto 8px;border:1px solid var(--line);border-radius:12px;box-shadow:0 4px 14px rgba(0,0,0,.08);background:#fff;touch-action:none}
#color-status{min-height:1.3em;margin:0 0 12px}
footer{text-align:center;color:var(--soft);font-size:12px;padding:8px 20px 30px}  header .tag{font-style:italic;font-weight:600;color:#f3d98b;margin:4px auto 6px;text-align:center}
</style><script src="../expire.js" defer></script><script src="../nav.js" defer></script><script src="../usage.js" defer></script><script src="color.js" defer></script></head><body>
<header><a class="back" href="../">‹ The Bay 6 Hub</a><h1>Crayons &amp; Covenants</h1><p class="tag">Make it bright, share His light!</p><p>Color this week’s picture right here, or download it to print.</p></header>
<main>'''
    soon = '<p class="soft" id="color-soon" hidden data-expire-fallback="color-week">This week’s coloring page will be posted soon.</p>'
    if not week:
        body = '<p class="soft">This week’s coloring page will be posted soon.</p>'
    else:
        day = week["date"]
        preview = f"coloring-{day}-preview.png" if week.get("preview") else (f"coloring-{day}.png" if week.get("png") else f"coloring-{day}.pdf")
        can_color = preview.endswith(".png")
        expire = "" if week.get("fallback") else f' data-expires="{day}"'
        links = []
        if week.get("pdf"):
            links.append(f'<a class="big" href="coloring-{day}.pdf" download{expire}>⬇ Download &amp; Print (PDF)</a>')
        if week.get("png"):
            links.append(f'<a class="alt" href="coloring-{day}.png" download{expire}>Download picture (PNG)</a>')
        wrap_open = f'<div id="color-week"{expire}>' if expire else '<div id="color-week">'
        note = (
            '<p class="soft">This week’s coloring page will be posted soon. Here is the most recent page.</p>'
            if week.get("fallback") else ""
        )
        picture = (
            f'<div id="color-stage" data-week="{day}" data-src="{preview}">'
            f'<p class="hint">Pick a color. Tap a space to fill it, or drag to draw. The black lines stay on top.</p>'
            f'<div id="color-palette" role="group" aria-label="Colors"></div>'
            f'<div class="tools">'
            f'<button type="button" id="color-eraser" aria-pressed="false">Eraser</button>'
            f'<button type="button" id="color-undo">Undo</button>'
            f'<button type="button" id="color-reset">Start over</button>'
            f'</div>'
            f'<canvas id="color-canvas" aria-label="Coloring page: {esc(title)}"></canvas>'
            f'<p class="soft" id="color-status">Pick a color. Tap to fill, or drag to draw.</p>'
            f'</div>'
            if can_color else
            f'<img class="sheet" src="{preview}" alt="Coloring page: {esc(title)}"{expire}>'
        )
        body = (
            wrap_open + note +
            f'<h2 style="font:italic 400 22px Georgia,serif;margin:6px 0 2px;color:var(--accent)">{esc(title)}</h2>'
            f'<div class="soft">{esc(ref)}</div>'
            + picture
            + "".join(links) +
            '<p class="soft">Letter size (8.5 × 11 in). Optional, just for fun at home. Coloring on this page stays on this device.</p></div>'
            + ("" if week.get("fallback") else soon)
        )
    return head + body + '\n<footer>This is not an official website of The Church of Jesus Christ of Latter-day Saints.</footer></body></html>\n'

def build(today=None, title=None, ref=None):
    today = today or denver_today()
    current_html = (COLOR / "index.html").read_text() if (COLOR / "index.html").exists() else ""
    week = current_week(today)
    title, ref = title_ref_for(week["date"], current_html, title, ref) if week else ("", "")
    return render(week, title, ref)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    text = build()
    dest = COLOR / "index.html"
    if args.check:
        if not dest.exists() or dest.read_text() != text:
            print("color/index.html is out of date. Run python3 tools/refresh_dated_downloads.py")
            sys.exit(1)
        print("color/index.html is current")
        return
    dest.write_text(text)
    print("wrote color/index.html")

if __name__ == "__main__":
    main()
