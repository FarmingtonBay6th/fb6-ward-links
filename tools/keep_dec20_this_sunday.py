#!/usr/bin/env python3
"""Keep the approved Dec 20, 2026 This Sunday page on The Bay 6 Hub through Sunday, Dec 20.

Adam approved the Dec 20 Christmas Worship Service This Sunday page on Dec 18, 2026 (4:42 PM MT).
If a later push (for example the Saturday automatic publish, or a builder copy that predates the
Dec 20 safeguard) replaces this-sunday/index.html or the home-page This Sunday banner, this script
puts the approved copies back. It does nothing before the page is published or from Monday,
Dec 21, 2026 (America/Denver) on, so Dec 27 and later weeks are never touched.

Usage: python3 tools/keep_dec20_this_sunday.py [--now ISO_DATETIME] [--check]
--check exits 1 when a restore would be needed, without writing.
"""
import datetime, os, re, sys
from zoneinfo import ZoneInfo

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TZ = ZoneInfo('America/Denver')
START = datetime.datetime(2026, 12, 18, 0, 0, tzinfo=TZ)
END = datetime.datetime(2026, 12, 21, 0, 0, tzinfo=TZ)   # Monday after Dec 20
PAGE = os.path.join(R, 'this-sunday', 'index.html')
HOME = os.path.join(R, 'index.html')
APPROVED_PAGE = os.path.join(R, 'data', 'this-sunday', '2026-12-20.approved-page.html')
APPROVED_HOME = os.path.join(R, 'data', 'this-sunday', '2026-12-20.approved-home.html')
BANNER = re.compile(r'<!--TS-->.*?<!--/TS-->', re.S)


def main():
    args = sys.argv[1:]
    check = '--check' in args
    now = datetime.datetime.fromisoformat(args[args.index('--now') + 1]) if '--now' in args else datetime.datetime.now(TZ)
    if now.tzinfo is None:
        now = now.replace(tzinfo=TZ)
    now = now.astimezone(TZ)
    if not (START <= now < END):
        print(f'Outside the Dec 20 hold window ({now:%Y-%m-%d %H:%M %Z}); nothing to do.')
        return 0
    if not (os.path.exists(APPROVED_PAGE) and os.path.exists(APPROVED_HOME)):
        print('Approved Dec 20 copies are no longer in the repo; nothing to do.')
        return 0
    changed = []
    approved_page = open(APPROVED_PAGE, encoding='utf-8').read()
    if open(PAGE, encoding='utf-8').read() != approved_page:
        changed.append('this-sunday/index.html')
        if not check:
            open(PAGE, 'w', encoding='utf-8').write(approved_page)
    want = BANNER.search(open(APPROVED_HOME, encoding='utf-8').read()).group(0)
    home = open(HOME, encoding='utf-8').read()
    have = BANNER.search(home)
    if not have or have.group(0) != want:
        changed.append('index.html (This Sunday banner)')
        if not check:
            if have:
                home = home[:have.start()] + want + home[have.end():]
            else:
                home = home.replace('<main>\n', '<main>\n  ' + want + '\n', 1)
            open(HOME, 'w', encoding='utf-8').write(home)
    if not changed:
        print('Dec 20 This Sunday page and home banner match the approved version.')
        return 0
    print(('Would restore: ' if check else 'Restored approved Dec 20 version of: ') + ', '.join(changed))
    return 1 if check else 0


if __name__ == '__main__':
    sys.exit(main())
