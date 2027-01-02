#!/usr/bin/env python3
"""Build this-sunday/index.html + the home-page 'This Sunday' banner from one week's program JSON.
Usage: python3 tools/build_this_sunday.py PROGRAM_JSON [--kids PAGE3_PNG] [--quest-key ANSWER_KEY_PDF] [--music-csv WEEKLY_MUSIC_CSV] [--sample]
Hymns, the musical number, chorister and organist come from the program JSON when it lists them;
otherwise from the Weekly Music CSV the printed program reads (default: weekly_music.csv next to PROGRAM_JSON).
Only items printed on the paper program are used. Phone numbers are stripped."""
import json,os,re,sys,html,shutil,datetime,urllib.request
from zoneinfo import ZoneInfo
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cfm import current_week, quoted_title, meta_line

# Starting Sunday, January 3, 2027, church is 9:00-11:00 AM MT (sacrament 9:00-10:00).
NEW_CHURCH_TIME_FROM = datetime.date(2027, 1, 3)

def _as_date(day):
    return datetime.date.fromisoformat(day) if isinstance(day, str) else day

def meeting_time_label(day):
    """Sacrament meeting start shown on This Sunday and the home banner."""
    return "9:00 AM" if _as_date(day) >= NEW_CHURCH_TIME_FROM else "12:00 PM"

def quest_unlock_label(day):
    """When the kids answer key unlocks: after church (11:00 AM from Jan 3, 2027; 1:00 PM before)."""
    return "11:00 AM" if _as_date(day) >= NEW_CHURCH_TIME_FROM else "1:00 PM"

def quest_unlock_iso(day):
    """After church, America/Denver on that Sunday (MST or MDT as observed):
    11:00 AM from January 3, 2027; 1:00 PM for earlier Sundays."""
    day = _as_date(day)
    hour = 11 if day >= NEW_CHURCH_TIME_FROM else 13
    start = datetime.datetime.combine(day, datetime.time(hour, 0), tzinfo=ZoneInfo("America/Denver"))
    return start.isoformat()

def quest_key_block(day, title="The Christmas Quest", has_pdf=False):
    """Locked placeholder + start-gated answer key. The PDF href is stored as data-href
    and is only copied to href after the unlock time (data-starts) by expire.js. GitHub Pages cannot keep a
    public file secret; weekly builds should only copy the final week's PDF."""
    date = day if isinstance(day, str) else day.isoformat()
    starts = quest_unlock_iso(date)
    pdf = f"quest-key-{date}.pdf"
    usage = f"quest-key:{date}"
    kid = f"quest-key-{date}"
    t = html.escape(title)
    locked = (
        f'<div class="quest-key locked" id="quest-key-locked-{date}" data-start-fallback="{kid}">'
        f'<span class="xw-k">{t}</span>'
        f'<b>Answer key unlocks after sacrament meeting</b>'
        f'<small>Come back after {quest_unlock_label(date)} to check your path. The answer is not available until then.</small>'
        f'</div>'
    )
    if has_pdf:
        btn = f'<a class="btn" data-href="{pdf}" data-usage-id="{usage}">Download the answer key</a>'
    else:
        btn = '<p class="note">The answer key will be posted here after sacrament meeting.</p>'
    key = (
        f'<div class="quest-key" id="{kid}" hidden data-starts="{starts}" data-expires="{date}">'
        f'<span class="xw-k">{t}</span>'
        f'<b>Answer key</b>'
        f'<small>Check the path you took and the secret message.</small>'
        f'{btn}'
        f'</div>'
    )
    return f'<section class="quest-key-wrap" data-expires="{date}">{locked}{key}</section>'


RECENT_BAPTISM_DAYS = 7   # 2026-12-12 (Adam: "this is important. Don't forget next time")
WELCOME_BLOCKED = ('justin huff', 'cody sorenson', 'williams')
WELCOME_CLOSE = "We rejoice with you as you follow Jesus Christ."

def _bap_names(val):
    parts = [str(x).strip() for x in val] if isinstance(val, (list, tuple)) else [p.strip() for p in re.split(r'\s*(?:,| and )\s*', str(val or '')) if p.strip()]
    out = []
    for p in parts:
        p = re.sub(r'^(brother|sister|bro\.?|sis\.?)\s+', '', re.sub(r'\s+', ' ', p).strip(), flags=re.I)
        if p and not any(b in p.lower() for b in WELCOME_BLOCKED): out.append(p)
    return out

def _name_key(n):
    p = n.lower().split()
    return (p[-1], p[0][:1]) if p else ('', '')

def calendar_baptism_names(ev):
    """Names on a Hub calendar baptism event: 'names', the Hub note ('A and B from our ward are being baptized.'), or a personal title."""
    if isinstance(ev.get('names'), list): return _bap_names(ev['names'])
    m = re.search(r'^(.*?)\s+(?:from our ward\s+)?(?:are|is|were|was)\s+(?:being\s+)?baptized', ev.get('note') or '', re.I)
    if m: return _bap_names(m.group(1))
    t = ev.get('title') or ''
    m = re.match(r'^baptisms?\s*[:\-–]\s*(.+?)(?:\s+[-–]\s+.*)?$', t, re.I)
    if m: return _bap_names(m.group(1))
    m = re.match(r'^(.+?)\s+baptisms?$', t, re.I)
    if m and not re.search(r'stake|day|temple|ward|upcoming', m.group(1), re.I): return _bap_names(m.group(1))
    return []

def recent_baptisms(items, sunday, events=()):
    """Ward members baptized in the RECENT_BAPTISM_DAYS days before this Sunday: [{date, label, names}]. Program JSON 'baptisms' entries
    ({date: ISO, names: [...]}) win; Hub calendar baptism events add anyone the program data does not list."""
    lo = sunday - datetime.timedelta(days=RECENT_BAPTISM_DAYS)
    by = {}
    def add(d, names):
        g = by.setdefault(d, {'date': d, 'label': f"{d:%A, %B} {d.day}", 'names': []})
        have = {_name_key(x) for x in g['names']}
        for n in names:
            if _name_key(n) not in have: g['names'].append(n); have.add(_name_key(n))
    for it in (items or []):
        if not isinstance(it, dict): continue
        try: d = datetime.date.fromisoformat(str(it.get('date'))[:10])
        except ValueError: continue
        if lo <= d < sunday: add(d, _bap_names(it.get('names') or it.get('name') or []))
    for ev in (events or []):
        if not (ev.get('kind') == 'baptism' or re.search(r'baptism', ev.get('title') or '', re.I)) or re.search(r'temple', ev.get('title') or '', re.I): continue
        try: d = datetime.date.fromisoformat(str(ev.get('start'))[:10])
        except ValueError: continue
        if lo <= d < sunday: add(d, calendar_baptism_names(ev))
    return [g for _, g in sorted(by.items()) if g['names']]

def _join_names(ns):
    return ns[0] if len(ns) == 1 else (' and '.join(ns) if len(ns) == 2 else ', '.join(ns[:-1]) + ', and ' + ns[-1])

def welcome_card(groups, esc=html.escape):  # esc: html.escape-compatible
    """'Welcome, Newly Baptized' card at the top of This Sunday. '' when nobody was baptized in the past 7 days."""
    if not groups: return ''
    one = len(groups) == 1
    body = ''.join(f'<p class="wn">{esc(_join_names(g["names"]), quote=False)}</p>' + ('' if one else f'<p class="wd">Baptized {esc(g["label"], quote=False)}</p>') for g in groups)
    msg = (f'Baptized {esc(groups[0]["label"], quote=False)}. ' if one else '') + WELCOME_CLOSE
    return f'<section class="welcome" id="welcome-baptized"><span class="xw-k">Welcome, Newly Baptized</span>{body}<p class="wm">{msg}</p></section>'


def music_row(day, csv_path):
    """Sunday's row from the Weekly Music CSV export (the same sheet the printed program reads),
    keyed by header name. Returns {} when the file or the Sunday's row is missing."""
    import csv
    if not csv_path or not os.path.exists(csv_path): return {}
    with open(csv_path, newline='', encoding='utf-8-sig') as fh: rows = list(csv.reader(fh))
    hi = next((i for i, r in enumerate(rows) if r and r[0].strip().lower() == 'date'), None)
    if hi is None: return {}
    hdr = [h.strip().lower() for h in rows[hi]]
    def col(name):
        for i, h in enumerate(hdr):
            if h == name or h.startswith(name + ' '): return i
        return None
    months = {m: i for i, m in enumerate(['jan','feb','mar','apr','may','jun','jul','aug','sep','oct','nov','dec'], 1)}
    for r in rows[hi + 1:]:
        if not r or not r[0].strip(): continue
        m = re.search(r'([A-Za-z]{3})[a-z]*\.?\s+(\d{1,2}),?\s+(\d{4})', r[0])
        try:
            if m: rd = datetime.date(int(m.group(3)), months[m.group(1).lower()], int(m.group(2)))
            else: rd = datetime.date.fromisoformat(r[0].strip())
        except (KeyError, ValueError): continue
        if rd != day: continue
        def get(*names):
            for n in names:
                i = col(n)
                if i is not None and i < len(r) and r[i].strip(): return r[i].strip()
            return ''
        special = get('special musical number', 'special music')
        if special.lower() in ('', 'none'): special = ''
        else:
            extra = ', '.join(x for x in (get('type'), get('leader')) if x)
            if extra: special = f'{special} ({extra})'
        return dict(opening=get('opening hymn'), sacrament=get('sacrament hymn'), closing=get('closing hymn'),
                    special=special, chorister=get('chorister'), organist=get('organist'))
    return {}


def main():
    a=sys.argv[1:]; src=a[0]; sample='--sample' in a
    kids=a[a.index('--kids')+1] if '--kids' in a else None
    quest_pdf=a[a.index('--quest-key')+1] if '--quest-key' in a else None
    music_csv=a[a.index('--music-csv')+1] if '--music-csv' in a else os.path.join(os.path.dirname(os.path.abspath(src)),'weekly_music.csv')
    d=json.load(open(src)); E=lambda s:html.escape(str(s),quote=False)
    # Dec 20, 2026 (Adam approved Dec 18, 4:42 PM MT): the Dec 20 This Sunday page is the approved Christmas Worship
    # Service preview. Any build whose program JSON is dated Dec 20, 2026 uses the approved input kept in the repo,
    # so the Saturday automatic publish keeps the Mammon family, closing hymn #201, no announcements/kids page, and
    # no James Burton welcome. Other weeks are not affected. Remove this block after Dec 20, 2026.
    _approved=os.path.join(R,'data','this-sunday','2026-12-20.approved.json')
    if str(d.get('date',''))[:10]=='2026-12-20' and os.path.exists(_approved) and os.path.abspath(src)!=os.path.abspath(_approved):
        d=json.load(open(_approved)); print('Dec 20, 2026: using the approved This Sunday input', _approved)
    BLOCK=('justin huff','cody sorenson','williams')
    PHONE=re.compile(r'[;,]?\s*(?:[A-Z][a-z]+ [A-Z][a-z]+,\s*)?\(?\d{3}\)?[-. ]\d{3}[-. ]\d{4}')
    def clean(s): return PHONE.sub('',str(s)).strip(' ;,')
    dt=datetime.date.fromisoformat(d['date'])
    XMAS=bool(d.get('christmas_worship'))
    CAL=[]
    try: CAL=json.load(open(f'{R}/data/calendar.json')).get('events',[])
    except Exception: CAL=[]
    _groups=recent_baptisms(d.get('baptisms'), dt, CAL)
    # Dec 20, 2026 safeguard (Adam, Dec 14): James Burton (baptized Sat Dec 19) is welcomed on Dec 27, not on the
    # Dec 20 Christmas page. Drop him even if the program data or the Hub calendar baptism event would add him.
    _excl={_name_key(n) for n in (d.get('welcome_exclude') or [])}
    if dt == datetime.date(2026, 12, 20): _excl.add(_name_key('James Burton'))
    if _excl:
        _groups=[dict(g, names=[n for n in g['names'] if _name_key(n) not in _excl]) for g in _groups]
        _groups=[g for g in _groups if g['names']]
    # Dec 27, 2026: James Burton was baptized Saturday, Dec 19. That is 8 days
    # before this Sunday, so the usual 7-day window would miss him. Welcome him
    # by name with the same wording used every other week.
    if dt == datetime.date(2026, 12, 27):
        _have = {_name_key(n) for g in _groups for n in g['names']}
        if _name_key('James Burton') not in _have and _name_key('James Burton') not in _excl:
            _day = datetime.date(2026, 12, 19)
            _groups = list(_groups) + [{'date': _day, 'label': f"{_day:%A, %B} {_day.day}", 'names': ['James Burton']}]
    WELCOME=welcome_card(_groups)
    fast=d['fast_sunday'] if 'fast_sunday' in d else dt.day<=7
    label=f"{dt:%a}, {dt:%b} {dt.day}"
    mtitle='Fast and Testimony Meeting' if fast else (d.get('meeting_title') or 'Sacrament Meeting')
    def hymn(s):
        m=re.match(r'#?(\d+)\s*[—-]\s*(.+)',s or '')
        if not m: return E(s or ''),None
        n,t=m.groups(); slug=re.sub(r'[^a-z0-9]+','-',t.lower().replace('’','').replace("'",'')).strip('-')
        url=f'https://www.churchofjesuschrist.org/media/music/songs/{slug}?lang=eng'
        try:
            req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
            body=urllib.request.urlopen(req,timeout=20).read(200000).decode('utf8','ignore')
            ok=t.split('?')[0].lower() in html.unescape(body).lower()
        except Exception: ok=False
        return f'<span class="num">{n}</span> {E(t)}',(url if ok else None)
    A=d['agenda']; C=d.get('conducting') or {}
    # 2026-12-12: since Nov 22 the weekly program JSON no longer repeats the hymns (the printed program
    # reads them from the Weekly Music sheet), so the Saturday This Sunday builds lost every hymn row.
    # Fill anything the JSON leaves out from that same sheet, the way build_program_4page.py does.
    MU=music_row(dt, music_csv)
    PRIMARY=isinstance(d.get('primary_presentation'), dict)
    for name in ('opening','sacrament','closing'):
        if C.get(f'{name}_hymn') or A.get(f'{name}_hymn') or C.get(name) or A.get(name): continue
        ov=d.get(f'{name}_hymn_override')
        if ov: C[f'{name}_hymn']=ov
        elif MU.get(name) and not (name=='closing' and PRIMARY): C[f'{name}_hymn']=MU[name]
    for name in ('chorister','organist'):
        if not (C.get(name) or A.get(name)) and MU.get(name): C[name]=MU[name]
    SD=d.get('special_display') if isinstance(d.get('special_display'), dict) else None
    if not C.get('special') and not fast:
        if SD and SD.get('title'):
            C['special']=SD['title'] + (f" — {SD['performers']}" if SD.get('performers') else '')
        elif MU.get('special'): C['special']=MU['special']
    def pick(*keys):
        for k in keys:
            for src in (C, A):
                v=src.get(k)
                if v not in (None, ''): return v
        return ''
    def hymn_src(name):
        v=pick(f'{name}_hymn', name)
        if isinstance(v,(list,tuple)) and len(v)>=2 and v[0] not in (None,''):
            title=v[1] or ''
            return f'#{v[0]} — {title}'.strip(' —')
        return v or ''
    rows=[]
    XMAS_CLOSING_DONE=False
    def row(label,val,url=None,kind=''):
        v=f'<a href="{url}" rel="noopener">{val} <span class="ext">♪</span></a>' if url else val
        rows.append(f'<li class="{kind}"><span class="lab">{E(label)}</span><span class="val">{v}</span></li>')
    def special_row_hub():
        # a special that is itself a hymn ("#140 — Did You Think to Pray? (Ward Choir, ...)") links like the hymns
        sp=str(C['special'])
        if re.match(r'#\d', sp):
            m=re.match(r'(#\d+\s*[—–-]\s*[^()]+?)\s*(\(.*\))?$', sp)
            h,u=hymn(m.group(1) if m else sp)
            row('Musical Number', h + (f' {E(m.group(2))}' if m and m.group(2) else ''), u, 'hy')
        else: row('Musical Number',E(sp))
    h,u=hymn(hymn_src('opening')); row('Opening Hymn',h,u,'hy')
    row('Invocation',E(A.get('invocation','')))
    if not XMAS: row('Ward and Stake Business','')
    h,u=hymn(hymn_src('sacrament'))
    if XMAS and d.get('sacrament_hymn_note'): h = h + '<br><small class="pn">' + E(d['sacrament_hymn_note']) + '</small>'
    row('Sacrament Hymn',h,u,'hy')
    for it in d.get('program',[]):
        if it[0]=='divider': rows.append(f'<li class="div"><span>{E(it[1])}</span></li>')
        elif it[0]=='special' and C.get('special') and not fast:
            special_row_hub()
        elif it[0]=='hymn':
            h,u=hymn(it[2] if len(it)>2 else ''); row(it[1],h,u,'hy')
        elif it[0]=='piece':
            _subs=''.join('<small class="pn">' + E(x) + '</small>' for x in (it[2] if len(it)>2 else []))
            rows.append('<li class="piece"><span class="pt">' + E(it[1]) + '</span>' + _subs + '</li>')
        elif it[0]=='closing_hymn_christmas':
            h,u=hymn(it[1]); v=f'<a href="{u}" rel="noopener">{h} <span class="ext">♪</span></a>' if u else h
            _subs=''.join('<small class="pn">' + E(x) + '</small>' for x in (it[2] if len(it)>2 else []))
            rows.append('<li class="hy"><span class="lab">Closing Hymn</span><span class="val">' + v + '</span>' + _subs + '</li>')
            XMAS_CLOSING_DONE=True
        elif it[0]=='row':
            lab=it[1]; val=it[2] if len(it)>2 else ''
            if 'hymn' in lab.lower(): h,u=hymn(val); row(lab,h,u,'hy')
            else: row(lab,E(val))
    if fast and not any(it[0]=='divider' and 'testimony' in str(it[1]).lower() for it in d.get('program',[])):
        rows.append('<li class="div"><span>Fast and Testimony Meeting</span></li>')
    if C.get('special') and not fast and not any(it[0]=='special' for it in d.get('program',[])):
        special_row_hub()
    if not XMAS_CLOSING_DONE:
        h,u=hymn(hymn_src('closing')); row('Closing Hymn',h,u,'hy')
    row('Benediction',E(A.get('benediction','')))
    if XMAS and d.get('postlude'):
        _pl=d['postlude']
        rows.append('<li class="piece"><span class="pt">' + E(_pl[0]) + '</span>' + ''.join('<small class="pn">' + E(x) + '</small>' for x in _pl[1:]) + '</li>')
    note=d.get('p1_special_note') or {}
    note_title=(note.get('title') or '').strip() if isinstance(note,dict) else ''
    note_text=(note.get('text') if isinstance(note,dict) else note) or ''
    note_text=str(note_text).strip()
    invite=''
    if note_text:
        invite=(f'<div class="invite"><b>{E(note_title) if note_title else "Please Remember"}</b>'
                f'<p>{E(note_text)}</p></div>')
    rows=[r for r in rows if '<span class="val"></span>' not in r or 'Business' in r]
    rows=[r.replace('<span class="val"></span>','') for r in rows]
    ann=[a for a in C.get('announcements',[]) if 'page 4' not in a]
    up=[]
    for x in d.get('upcoming',[]):
        when=x.get('weekly') or (lambda q:f"{q:%a}, {q:%b} {q.day}")(datetime.date.fromisoformat(x['date']))
        if x.get('date') and x['date']<d['date']: continue
        sub=(x["title"],clean(x.get("short","")))
        if up and up[-1][0]==when: up[-1][1].append(sub); continue  # same date: show date once, one line per event
        up.append((when,[sub]))
    def li(w,s):
        if len(s)==1: t,r=s[0]; return f'<li><b>{E(t)}</b><span class="when">{E(w)}</span>'+(f'<span>{E(r)}</span>' if r else '')+'</li>'
        return f'<li><span class="when">{E(w)}</span>'+''.join(f'<div><b>{E(t)}</b>'+(f'<span>{E(r)}</span>' if r else '')+'</div>' for t,r in s)+'</li>'
    up=[li(w,s) for w,s in up]
    cfm=d.get('come_follow_me') or {}
    kc=d.get('kids_challenge') or {}; mem=d.get('kids_memory_scripture')
    kimg=''
    if kids and not XMAS:   # Dec 20 Christmas meeting has no kids page
        fn=f'little-disciples-{d["date"]}.png'; dest=f'{R}/this-sunday/{fn}'
        if os.path.abspath(kids)!=os.path.abspath(dest): shutil.copy(kids,dest)
        kimg=f'<a class="kids" href="{fn}" data-expires="{d["date"]}"><img src="{fn}" alt="Little Disciples kids page" loading="lazy"></a><a class="btn" href="{fn}" download data-expires="{d["date"]}">Download the kids page</a>'
    hs=d.get('hymn_spotlight')
    # Adam, Dec 12, 2026: the week's hymns belong in both the order of meeting and the Hymns section.
    WEEK_HYMNS=''.join(r for r in rows if r.startswith('<li class="hy">') and any(
        f'<span class="lab">{lab}</span>' in r for lab in ('Opening Hymn','Sacrament Hymn','Closing Hymn')))
    WEEK_HYMNS=(f'<ol class="order">{WEEK_HYMNS}</ol><p class="note">Tap a hymn to open it in the Church’s music library.</p>') if WEEK_HYMNS else ''
    QUEST=''
    if d.get('kids_quest_maze') and dt != datetime.date(2026, 12, 27):
        qtitle=(d.get('kids_quest_maze') or {}).get('title') or 'The Christmas Quest'
        has_pdf=False
        if quest_pdf and os.path.exists(quest_pdf):
            dest=f'{R}/this-sunday/quest-key-{d["date"]}.pdf'
            if os.path.abspath(quest_pdf)!=os.path.abspath(dest):
                shutil.copy(quest_pdf, dest)
            has_pdf=True
        QUEST=quest_key_block(d['date'], qtitle, has_pdf)
    XMAS_HYMNS=''
    if XMAS:
        _hl=[]
        for _lab,_nm in (('Opening Hymn','opening'),('Sacrament Hymn','sacrament'),('Closing Hymn','closing')):
            _h,_u=hymn(hymn_src(_nm))
            _v=f'<a href="{_u}" rel="noopener">{_h} <span class="ext">♪</span></a>' if _u else _h
            _hl.append(f'<li class="hy"><span class="lab">{_lab}</span><span class="val">{_v}</span></li>')
        XMAS_HYMNS=('<details open id="hymns"><summary><span>Hymns<sup class="ast" aria-hidden="true">*</sup></span></summary><div class="in"><p class="upd sec"><span aria-hidden="true">* </span>Updates Saturday evening for Sunday’s sacrament meeting.</p><ol class="order">' + ''.join(_hl) + '</ol><p class="note">Tap a hymn to open it in the Church’s music library.</p></div></details>')
    S='<div class="sample">SAMPLE · built from the Oct 25 program for preview</div>' if sample else ''
    CROSSWORD='<a class="xw" id="crossword" href="../crossword/"><span class="xw-k">Sunday Crossword</span><b>A Gospel Puzzle for Adults</b><small>This week’s Come, Follow Me, Church history and hymns. For after the meeting or at home.</small><span class="xw-go">›</span></a>'
    MEET='<a class="xw" id="bishop-meet" href="../meet/"><span class="xw-k">Bishopric</span><b>Meeting w/ the Bishop</b><small>Request a time. The Ward Executive Secretary, Adam Bingham, will coordinate with you.</small><span class="xw-go">›</span></a>'
    _cfm=current_week(dt)
    if _cfm:
        CFM_CARD=(f'<section class="cfm" id="cfm-card" data-src="../data/come-follow-me.json">'
                  f'<span class="xw-k">Come, Follow Me This Week</span>'
                  f'<b id="cfm-title">{E(quoted_title(_cfm.get("title","")))}</b>'
                  f'<small class="note" id="cfm-meta">{E(meta_line(_cfm))}</small>'
                  f'<a class="btn" id="cfm-link" data-usage-id="cfm:this-week" href="{html.escape(_cfm.get("url",""), quote=True)}" rel="noopener">Open this week’s lesson</a>'
                  f'</section>')
    else:
        CFM_CARD='<section class="cfm" id="cfm-card" data-src="../data/come-follow-me.json" hidden></section>'
    page=f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><meta name="robots" content="noindex, nofollow">
    <title>This Sunday · Farmington Bay 6th Ward</title><meta name="theme-color" content="#005175">
    <meta name="apple-mobile-web-app-capable" content="yes">
    <meta name="mobile-web-app-capable" content="yes">
    <meta name="apple-mobile-web-app-title" content="Bay 6 Hub">
    <link rel="manifest" href="../manifest.webmanifest">
    <link rel="apple-touch-icon" href="../icons/cover-180.png?v=cover1">
    <link rel="icon" type="image/png" sizes="32x32" href="../icons/cover-favicon-32.png?v=cover1">
    <style>
    :root{{--ink:#2b2420;--soft:#6d625a;--bg:#faf6f0;--card:#fff;--line:#e8dfd3;--blue:#005175;--gold:#c9a24a;--goldt:#8a6d22}}
    *{{box-sizing:border-box}} html,body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Arial,sans-serif}}
    header{{background:linear-gradient(160deg,#005175,#003a55);color:#fff;text-align:center;padding:16px 20px 26px;border-bottom:4px solid var(--gold);border-radius:0 0 22px 22px}}
    header .back{{display:block;text-align:left;color:#e2c47a;text-decoration:none;font-size:14px;margin-bottom:8px}}
    .kicker{{font:600 12.5px/1 Georgia,serif;letter-spacing:.16em;text-transform:uppercase;color:#e2c47a}}
    h1{{font:italic 400 32px/1.1 Georgia,serif;margin:10px 0 4px}} .mt{{font:400 19px Georgia,serif}} .ast{{font-size:.55em;vertical-align:super;margin-left:2px;opacity:.8}} .upd{{margin:6px 0 0;font:italic 12.5px/1.35 Georgia,serif;opacity:.75}} .upd.sec{{margin:0 0 10px;color:#6b6250;opacity:1}} .meta{{margin-top:10px;font-size:14.5px;opacity:.92}}
    .sample{{display:inline-block;margin-top:12px;background:#f6ecd2;color:var(--goldt);border:1px dashed var(--gold);border-radius:999px;padding:5px 12px;font:700 11px/1.2 -apple-system,sans-serif;letter-spacing:.06em}}
    main{{max-width:600px;margin:0 auto;padding:16px 14px 30px}}
    .jump{{display:flex;gap:8px;margin:0 0 12px;flex-wrap:wrap}} .jump a{{flex:1 1 40%;min-height:44px;display:flex;align-items:center;justify-content:center;border-radius:12px;background:#fff;border:1px solid var(--line);color:var(--blue);text-decoration:none;font-weight:700}}
    .lead{{display:grid;grid-template-columns:1fr 1fr;gap:8px;background:var(--card);border:1px solid var(--line);border-radius:16px;padding:12px 14px}}
    .lead div span{{display:block;font-size:11.5px;letter-spacing:.08em;text-transform:uppercase;color:var(--soft)}} .lead div b{{font-size:15.5px}}
    details{{background:var(--card);border:1px solid var(--line);border-radius:16px;margin:12px 0;box-shadow:0 1px 2px rgba(59,47,42,.06)}}
    summary{{list-style:none;cursor:pointer;padding:14px 16px;font:italic 400 21px/1.2 Georgia,serif;display:flex;align-items:center;gap:10px}}
    summary::-webkit-details-marker{{display:none}} summary::after{{content:"›";margin-left:auto;color:var(--gold);font:400 26px/1 sans-serif;transform:rotate(90deg);transition:.2s}}
    details:not([open]) summary::after{{transform:none}} .in{{padding:0 16px 14px}}
    ol.order{{list-style:none;margin:0;padding:0}} .order li{{display:flex;justify-content:space-between;gap:12px;padding:10px 0;border-top:1px solid var(--line)}}
    .order .lab{{color:var(--soft);font-size:14px;flex:0 0 auto}} .order .val{{text-align:right;font-weight:600}} .order a{{color:var(--blue);text-decoration:none}}
    li.hy{{flex-direction:column;gap:3px}} li.hy .val{{text-align:left}}
    .num{{display:inline-block;min-width:34px;padding:1px 6px;margin-right:4px;border-radius:7px;background:#e3eef4;color:var(--blue);font-size:13px;text-align:center}} .ext{{color:var(--gold)}}
    .order li.div{{justify-content:center;font:italic 16px Georgia,serif;color:var(--goldt);background:#fbf6ea;border-radius:10px;margin:6px 0;border-top:0}}
    ul.list{{list-style:none;margin:0;padding:0}} .list li{{padding:10px 0;border-top:1px solid var(--line);font-size:14.5px}} .list b{{display:block}} .list .when{{display:block;color:var(--blue);font-weight:600;font-size:13.5px}}
    .btn{{display:inline-block;margin-top:10px;padding:10px 14px;border-radius:12px;background:var(--blue);color:#fff;text-decoration:none;font-weight:600;font-size:15px}}
    .kids img{{display:block;width:100%;max-width:340px;margin:4px auto 0;border:1px solid var(--line);border-radius:10px}}
    .steps{{margin:8px 0 0;padding-left:20px}} .steps li{{margin:5px 0}} .q{{font:italic 15px/1.45 Georgia,serif}} .note{{color:var(--soft);font-size:13.5px}}
    .invite{{margin:12px 0 4px;padding:12px 14px;border:1px solid var(--line);border-radius:12px;background:#fbf6ea;text-align:center}}
    .invite b{{display:block;font:italic 400 18px/1.25 Georgia,serif;color:var(--goldt);margin:0 0 6px}}
    .invite p{{margin:0;font:italic 15px/1.45 Georgia,serif}}
    .xw{{position:relative;display:block;text-decoration:none;color:var(--ink);background:var(--card);border:1px solid var(--line);border-left:6px solid var(--gold);border-radius:16px;padding:12px 40px 12px 16px;margin:12px 0;box-shadow:0 1px 2px rgba(59,47,42,.06)}} .xw-k{{display:block;font:600 11.5px/1 Georgia,serif;letter-spacing:.16em;text-transform:uppercase;color:var(--goldt)}} .xw b{{display:block;font:italic 400 19px/1.25 Georgia,serif;margin:5px 0 2px;color:var(--blue)}} .xw small{{display:block;font-size:13.5px;color:var(--soft)}} .xw-go{{position:absolute;right:14px;top:50%;transform:translateY(-50%);color:var(--gold);font-size:28px}} .cfm{{background:var(--card);border:1px solid var(--line);border-left:6px solid var(--gold);border-radius:16px;padding:14px 16px 16px;margin:12px 0;box-shadow:0 1px 2px rgba(59,47,42,.06)}} .cfm b{{display:block;font:italic 400 21px/1.25 Georgia,serif;color:var(--blue);margin:4px 0 6px}} .cfm .btn{{margin-top:12px}}
    .welcome{{margin:12px 0;padding:14px 16px;border:1px solid var(--gold);border-radius:16px;background:#fbf6ea;text-align:center;box-shadow:0 1px 2px rgba(59,47,42,.06)}} .welcome .wn{{margin:6px 0 0;font:600 20px/1.25 Georgia,serif;color:var(--blue)}} .welcome .wd{{margin:2px 0 0;font:italic 14px/1.35 Georgia,serif;color:var(--soft)}} .welcome .wm{{margin:8px 0 0;font:italic 15.5px/1.45 Georgia,serif}}
    .order li.piece{{flex-direction:column;align-items:center;gap:2px;text-align:center}} .order li.piece .pt{{font:400 19px/1.3 Georgia,serif;color:#16213e}} .pn{{display:block;font-weight:400;font-size:13.5px;color:var(--soft);text-align:inherit}} li.hy .pn{{text-align:left}}
    .quest-key-wrap{{margin:12px 0 4px}} .quest-key{{background:var(--card);border:1px solid var(--line);border-left:6px solid var(--gold);border-radius:16px;padding:14px 16px 16px}} .quest-key b{{display:block;font:italic 400 19px/1.25 Georgia,serif;color:var(--blue);margin:5px 0 2px}} .quest-key small{{display:block;font-size:13.5px;color:var(--soft)}} .quest-key .btn{{margin-top:12px}}     .quest-key.locked b{{color:var(--goldt)}}
    .b6d{{display:block;text-decoration:none;color:#0B6E3D;background:#f4fbf6;border:1px solid #D4AF37;border-left:6px solid #0B6E3D;border-radius:14px;padding:12px 14px;margin:0 0 12px}} .b6d b{{display:block;font:italic 400 18px/1.25 Georgia,serif;color:#0B6E3D}} .b6d small{{display:block;margin-top:4px;color:#3d5a48;font-size:13.5px;line-height:1.35}} .b6d em{{display:inline-block;margin-top:8px;font-style:normal;font-weight:700;font-size:14px;background:#0B6E3D;color:#fff;padding:8px 12px;border-radius:10px}}
    .ld-prompt,.ld-status{{color:var(--soft);font-size:13.5px;margin:8px 0}} .ld-match{{display:grid;grid-template-columns:1fr 1fr;gap:8px}} .ld-col{{display:flex;flex-direction:column;gap:8px}} .ld-chip{{display:block;width:100%;text-align:left;border:1px solid var(--line);background:#fff;border-radius:12px;padding:10px 12px;font:600 14.5px/1.3 -apple-system,sans-serif;color:var(--ink);min-height:44px}} .ld-chip.on{{border-color:var(--blue);background:#e3eef4}} .ld-chip.ok{{border-color:#2f7d4a;background:#e7f6ec}} .ld-chip.no{{border-color:#b4533a;background:#fdecea}} .ld-words{{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}} .ld-words .ld-chip{{width:auto}} .ld-grid{{display:grid;gap:2px;margin:8px 0}} .ld-cell{{border:0;background:#fff;border-radius:4px;min-height:22px;font:700 11px/1 -apple-system,sans-serif;padding:0}} .ld-cell.mark{{background:#f6ecd2}} .ld-cell.ok{{background:#d9f0e1}} .ld-q{{margin:10px 0}} .ld-q b{{display:block;margin-bottom:6px;font-size:14.5px}} .ld-q .ld-chip{{margin:6px 0}}
footer{{text-align:center;color:var(--soft);font-size:11.5px;padding:8px 20px 36px}}
    @media(min-width:760px){{main{{max-width:720px}} h1{{font-size:40px}}}}
    </style><script src="../expire.js" defer></script><script src="../cfm.js" defer></script><script src="../nav.js" defer></script><script src="../usage.js" defer></script></head><body>
    <header><a class="back" href="../">‹ The Bay 6 Hub</a><div class="kicker">Farmington Bay 6th Ward · This Sunday</div>
    <h1>{E(f"{dt:%A}, {dt:%B} {dt.day}")}<sup class="ast" aria-hidden="true">*</sup></h1><div class="mt">{mtitle}</div><p class="upd"><span aria-hidden="true">* </span>Updates Saturday evening for Sunday’s sacrament meeting.</p>
    <div class="meta">{meeting_time_label(dt)} · Stake Center chapel (Eagle Shore building)</div>{S}</header>
    <main>
    <nav class="jump" aria-label="This Sunday"><a href="#program">Program</a><a href="#hymns">Hymns</a><a href="#crossword">Crossword</a>{'' if XMAS else '<a href="#announcements">Announcements</a><a href="#little-disciples">Little Disciples</a>'}</nav>
    {WELCOME}
    <div class="lead"><div><span>Presiding</span><b>{E(A.get("presiding",""))}</b></div><div><span>Conducting</span><b>{E(A.get("conducting",""))}</b></div>
    <div><span>Chorister</span><b>{E(pick("chorister"))}</b></div><div><span>Organist</span><b>{E(pick("organist"))}</b></div>{'<div><span>Pianist</span><b>' + E(C.get('pianist')) + '</b></div>' if XMAS and C.get('pianist') else ''}</div>
    {MEET}
    <details open id="program"><summary><span>Program<sup class="ast" aria-hidden="true">*</sup></span></summary><div class="in"><p class="upd sec"><span aria-hidden="true">* </span>Updates Saturday evening for Sunday’s sacrament meeting.</p><ol class="order">{"".join(rows)}</ol>{invite}<p class="note">Tap a hymn to open it in the Church’s music library.</p></div></details>
    {CFM_CARD}
    <details open id="announcements"><summary><span>Announcements<sup class="ast" aria-hidden="true">*</sup></span></summary><div class="in"><p class="upd sec"><span aria-hidden="true">* </span>Updates Saturday evening for Sunday’s sacrament meeting.</p><ul class="list">{"".join(up)}</ul><a class="btn" href="../events/">See all Upcoming Events</a></div></details>
    <details open id="little-disciples"><summary><span>Little Disciples<sup class="ast" aria-hidden="true">*</sup></span></summary><div class="in"><p class="upd sec"><span aria-hidden="true">* </span>Updates Saturday evening for Sunday’s sacrament meeting.</p><a class="b6d" href="https://farmingtonbay6th.github.io/bay-6-disciples/" rel="noopener"><b>Bay 6 Disciples</b><small>Quiet gospel games, coloring, flash cards, crosswords, and Little Disciples for ages 4–17. Add it to a home screen as its own app.</small><em>Open Bay 6 Disciples</em></a><p class="note">Play this week’s kids activity right here. Mazes stay simple.</p>
    {"<ol class='steps'>"+"".join(f"<li>{E(s)}</li>" for s in kc.get("steps",[]))+"</ol>" if kc.get("steps") else ""}
    {f'<p class="q">Scripture to Remember: “{E(mem[0])}” {E(mem[1])}</p>' if mem else ""}
    <b id="ld-play-title">Little Disciples</b><p class="q" id="ld-play-scripture"></p><div id="ld-play" data-src="../data/little-disciples.json" data-week="{d["date"]}"></div>
    {kimg}</div></details>
    '''+(CROSSWORD if os.path.exists(f'{R}/data/crossword/index.json') else '')+f'''
    {XMAS_HYMNS if XMAS else f'<details open id="hymns"><summary><span>Hymns<sup class="ast" aria-hidden="true">*</sup></span></summary><div class="in"><p class="upd sec"><span aria-hidden="true">* </span>Updates Saturday evening for Sunday’s sacrament meeting.</p>{WEEK_HYMNS}<p><b><span class="num">{E(hs["hymn"])}</span> {E(hs["title"])}</b></p><p>{E(hs.get("text",""))}</p><p class="q">{E(hs.get("points_to_christ",""))}</p></div></details>' if hs else (f'<details open id="hymns"><summary><span>Hymns<sup class="ast" aria-hidden="true">*</sup></span></summary><div class="in"><p class="upd sec"><span aria-hidden="true">* </span>Updates Saturday evening for Sunday’s sacrament meeting.</p>{WEEK_HYMNS}</div></details>' if WEEK_HYMNS and dt >= NEW_CHURCH_TIME_FROM else '')}
    {QUEST}
</main><footer>This is not an official website of The Church of Jesus Christ of Latter-day Saints.</footer>
<script src="../little-disciples.js" defer></script>
<script>if("serviceWorker" in navigator){{window.addEventListener("load",function(){{navigator.serviceWorker.register("../sw.js").catch(function(){{}});}})}}</script>
</body></html>'''
    _kids_note=str(d.get('p4_bottom_note') or '').strip()
    if dt >= NEW_CHURCH_TIME_FROM and not kids and _kids_note.lower().startswith('no little disciples activity'):
        page=page.replace('<p class="note">Play this week’s kids activity right here. Mazes stay simple.</p>',
                          f'<p class="note">{E(_kids_note)}</p>',1)
        page=re.sub(r'<b id="ld-play-title">Little Disciples</b><p class="q" id="ld-play-scripture"></p><div id="ld-play"[^>]*></div>',
                    '',page,count=1)
    if XMAS:   # Dec 20 Christmas meeting: no announcements and no kids page
        for _nm in ('Announcements','Little Disciples'):
            page=re.sub(r'\n?\s*<details open><summary><span>' + _nm + r'<sup.*?</details>', '', page, flags=re.S)
        page=page.replace('<br><small class="pn">All five verses</small> <span class="ext">♪</span>',' <span class="ext">♪</span><br><small class="pn">All five verses</small>')
    low=page.lower(); assert not any(b in low for b in BLOCK), 'blocked name present'
    assert not re.search(r'\d{3}[-. ]\d{3}[-. ]\d{4}',re.sub(r'<[^>]+>','',page)), 'phone number present'
    open(f'{R}/this-sunday/index.html','w').write(page)
    # home banner
    BANNER_SECTIONS='Program and Hymns' if XMAS else 'Program, Hymns, Announcements and Little Disciples'
    p=f'{R}/index.html'; s=open(p).read()
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from build_icons import ICONS
    ban=(f'<!--TS--><a class="ts" href="this-sunday/">{ICONS["this-sunday"]}<span class="ts-k"><span class="ts-label">This Sunday</span>{" · SAMPLE" if sample else ""}<span class="ast" aria-hidden="true">*</span></span>'
         f'<b>{E(label)} · {mtitle}</b><small>{meeting_time_label(dt)} · {BANNER_SECTIONS}</small><em class="ts-upd"><span aria-hidden="true">* </span><span class="ts-note">Updates Saturday evening for Sunday’s sacrament meeting.</span></em><span class="ts-go">›</span></a><!--/TS-->')
    s=re.sub(r'<!--TS-->.*?<!--/TS-->\n?','',s,flags=re.S)
    s=s.replace('<main>\n','<main>\n  '+ban+'\n',1)
    if '.ts .badge' not in s: s=s.replace('  .ts-k {','  .ts .badge { position:absolute; left:14px; top:50%; transform:translateY(-50%); width:54px; height:54px; } .ts { padding-left:80px !important; }\n  .ts-k {',1)
    if '.ts {' not in s: s=s.replace('</style>\n</head>','''  .ts { position:relative; display:block; text-decoration:none; color:#fff; background:linear-gradient(150deg,#005175,#003a55); border:1px solid #c9a24a;
        border-left:6px solid #c9a24a; border-radius:16px; padding:14px 40px 14px 16px; margin:0 0 12px; box-shadow:0 4px 14px rgba(0,58,85,.25); }
      .ts-k { display:block; font:600 11.5px/1 Georgia, serif; letter-spacing:.16em; text-transform:uppercase; color:#e2c47a; }
      .ts b { display:block; font:italic 400 21px/1.25 Georgia, serif; margin:6px 0 3px; } .ts small { display:block; font-size:13.5px; opacity:.9; } .ts-k .ast { margin-left:1px; } .ts-upd { display:block; margin-top:5px; font:italic 11.5px/1.3 Georgia, serif; color:#e2c47a; opacity:.9; }
      .ts-go { position:absolute; right:14px; top:50%; transform:translateY(-50%); color:#e2c47a; font-size:30px; }
    </style>
    </head>''',1)
    open(p,'w').write(s)
    print('built',d['date'],mtitle)
    page_now=open(f'{R}/this-sunday/index.html').read()
    missing=[lab for lab in ('Opening Hymn','Sacrament Hymn','Closing Hymn') if f'<span class="lab">{lab}</span>' not in page_now]
    if missing and not PRIMARY: print('WARNING: This Sunday page has no', ', '.join(missing), '- check', music_csv, file=sys.stderr)

if __name__ == "__main__":
    main()
