#!/usr/bin/env python3
"""Render events/events.json into events/index.html and each orgs/<slug>/index.html.
Edit events.json (add an entry with an "orgs" list), then run: python3 tools/build_events.py"""
import json,re,os,html
from datetime import datetime,timezone
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E=json.load(open(f'{R}/events/events.json'))['events']
E=[e for e in E if datetime.fromisoformat(e['end'])>datetime.now(timezone.utc)]  # drop ended events at build time
E.sort(key=lambda e: e.get('start') or e['end'])
def art(e,pre):
    def button(x):
        href=x['href'] if re.match(r'[a-z]+:', x['href']) else pre+x['href']
        extra='' if x['primary'] else ' rel="noopener"'
        dl=x.get('download')
        if dl:
            extra += ' download' if dl is True else f' download="{dl}"'
        cls='btn' if x['primary'] else 'btn alt'
        return f'<a class="{cls}" href="{href}"{extra}>{html.escape(x["label"])}</a>'
    b=' '.join(button(x) for x in (e.get('buttons') or []))
    start=e.get('start') or e['end']
    flyer=e.get('flyer')
    if flyer:
        f=pre+flyer
        thumb=f'    <a class="thumb" href="{f}"><img src="{f}" alt="Flyer: {html.escape(e.get("alt") or e["title"], quote=True)}" loading="lazy"></a>\n'
        pad=''
    else:
        thumb=''
        pad=' style="padding-left:0"'
    return (f'  <article class="ev" data-start="{start}" data-end="{e["end"]}">\n{thumb}'
      f'    <div class="evtx"{pad}><b>{html.escape(e["title"])}</b><small>{html.escape(e.get("subtitle") or "")}</small>\n      <p class="when">{html.escape(e["when"])}</p><p class="where">{html.escape(e["where"])}</p>\n'
      f'      <div class="acts">{b}</div></div>\n  </article>\n')
# Add to Calendar is attached in the browser by add-cal.js from each card's date, time, place, and details.
p=f'{R}/events/index.html'; s=open(p).read()
s=re.sub(r'(<p class="note">.*?</p>\n).*?(  <p class="empty")',lambda m:m.group(1)+''.join(art(e,'') for e in E)+m.group(2),s,count=1,flags=re.S)
open(p,'w').write(s)
for slug in sorted(d for d in os.listdir(f'{R}/orgs') if os.path.isdir(f'{R}/orgs/{d}')):
    p=f'{R}/orgs/{slug}/index.html'; s=open(p).read()
    mine=''.join(art(e,'../../events/') for e in E if slug in e['orgs'])
    s=re.sub(r'<!--EV-->.*?<!--/EV-->',lambda m:'<!--EV-->\n'+mine+'<!--/EV-->',s,flags=re.S)
    open(p,'w').write(s)
