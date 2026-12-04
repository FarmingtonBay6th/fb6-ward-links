/* Primary class tabs. Data: ../../data/primary-classes.json. Wraps the page's existing sections in an
   "All Primary" tab, adds one tab per class, remembers the last tab, supports #class-id deep links. */
(function () {
  var KEY = 'fb6-primary-tab', main = document.querySelector('main'); if (!main) return;
  var css = document.createElement('style');
  css.textContent = '.ywtabs{position:sticky;top:calc(66px + env(safe-area-inset-top));z-index:50;display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px;max-width:560px;margin:14px auto 0;padding:10px 14px;background:var(--bg)}' +
    '.ywtabs button{min-height:54px;padding:6px 6px;border-radius:14px;border:2px solid #c9a24a;background:#fff;color:#005175;font:700 15px/1.15 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;cursor:pointer;-webkit-tap-highlight-color:transparent}' +
    '.ywtabs button[aria-selected="true"]{background:#005175;color:#fff;box-shadow:inset 0 -4px 0 #c9a24a}' +
    '.ywtabs button.all{grid-column:1/-1;min-height:48px}' +
    '.ywpanel[hidden]{display:none}.cs{color:#8a6d22;font-style:italic}.ywinfo dt{font-weight:700;font-size:13px;letter-spacing:.06em;text-transform:uppercase;color:var(--soft);margin-top:10px}.ywinfo dd{margin:2px 0 0;font-size:15px}' +
    '.ywleaders h3{font-size:13px;letter-spacing:.06em;text-transform:uppercase;color:var(--soft);margin:12px 0 2px}.ywgh dd{line-height:1.45}' +
    '.ywhero{text-align:center;padding:18px 16px}.ywhero h2{justify-content:center;font-size:24px}.kids{margin:2px 0 0;font-size:16px;line-height:1.7}' +
    '@media (prefers-color-scheme: dark){.ywtabs button{background:#27211d;color:#e2c47a}.ywtabs button[aria-selected="true"]{background:#005175;color:#fff}}';
  document.head.appendChild(css);
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function today() { return new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Denver', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date()); }
  function nice(d) { var p = d.split('-'); return new Date(Date.UTC(+p[0], p[1] - 1, +p[2], 12)).toLocaleDateString('en-US', { timeZone: 'UTC', weekday: 'short', month: 'short', day: 'numeric' }); }
  var SOON = '<span class="cs">Coming soon</span>';

  var all = document.createElement('div'); all.className = 'ywpanel'; all.id = 'panel-all';
  while (main.firstChild) all.appendChild(main.firstChild);
  main.appendChild(all);
  var bar = document.createElement('div'); bar.className = 'ywtabs'; bar.setAttribute('role', 'tablist'); bar.setAttribute('aria-label', 'Primary classes');
  main.parentNode.insertBefore(bar, main);
  var tabs = [{ id: 'all', name: 'All Primary' }];

  function act(a) {
    var f = a.flyer ? '../../' + a.flyer.replace(/^\/+/, '') : '';
    var acts = []; if (f) acts.push('<a class="btn" href="' + esc(f) + '">View flyer</a>');
    if (a.link && /^https:\/\//.test(a.link)) acts.push('<a class="btn alt" href="' + esc(a.link) + '">' + esc(a.linkLabel || 'More info') + '</a>');
    return '<article class="ev">' + (f ? '<a class="thumb" href="' + esc(f) + '"><img src="' + esc(f) + '" alt="Flyer: ' + esc(a.title) + '" loading="lazy"></a>' : '') +
      '<div class="evtx"><b>' + esc(a.title) + '</b>' + (a.details ? '<small>' + esc(a.details) + '</small>' : '') +
      '<p class="when">' + esc(nice(a.date)) + (a.endDate ? ' – ' + esc(nice(a.endDate)) : '') + (a.time ? ' · ' + esc(a.time) : '') + '</p>' +
      (a.place ? '<p class="where">' + esc(a.place) + '</p>' : '') + (acts.length ? '<div class="acts">' + acts.join(' ') + '</div>' : '') + '</div></article>';
  }
  function names(l) { return (l || []).length ? '<ul>' + l.map(function (n) { return '<li><b>' + esc(n) + '</b></li>'; }).join('') + '</ul>' : SOON; }
  function panel(c, acts) {
    var p = document.createElement('div'); p.className = 'ywpanel'; p.id = 'panel-' + c.id; p.hidden = true;
    var kids = (c.children || []).length ? '<p class="kids">' + c.children.slice().sort(function(a,b){return b.localeCompare(a);}).map(esc).join(' · ') + '</p>' : SOON;
    var tl = c.id === 'nursery' ? 'Nursery Leaders' : ((c.teachers || []).length > 1 ? 'Teachers' : 'Teacher');
    p.innerHTML = '<section class="ywhero"><h2>' + esc(c.name) + '</h2><p class="note">' + (c.info ? esc(c.info) : 'Class news, activities and info for ' + esc(c.name) + '.') + '</p></section>' +
      '<section class="ywinfo ywleaders"><h2>' + tl + '</h2>' + names(c.teachers) + '</section>' +
      '<section class="ywinfo"><h2>Our Class</h2><dl><dt>Ages</dt><dd>' + (c.ages ? esc(c.ages) : SOON) + '</dd><dt>Children</dt><dd>' + kids + '</dd></dl></section>' +
      '<section><h2>Class Activities</h2>' + (acts.length ? acts.map(act).join('') : '<p class="empty">No class activities posted yet. ' + SOON + '. See the <a href="#all" data-tab="all">All Primary</a> tab for Primary-wide activities.</p>') + '</section>';
    main.appendChild(p);
  }
  function allExtras(a) {
    var onPage = [].map.call(all.querySelectorAll('.pc .who b'), function (b) { return b.textContent.trim(); });
    var extraPres = (a.presidency || []).filter(function (m) { return onPage.indexOf(m.name) < 0; });
    var li = function (n, r) { return '<li><b>' + esc(n) + '</b>' + (r ? ' <span>' + esc(r) + '</span>' : '') + '</li>'; };
    var s = document.createElement('section'); s.className = 'ywinfo ywleaders';
    s.innerHTML = '<h2>Primary Leaders</h2>' + (extraPres.length ? '<h3>Presidency</h3><ul>' + extraPres.map(function (m) { return li(m.name, m.role); }).join('') + '</ul>' : '') +
      '<h3>Music &amp; Floaters</h3>' + ((a.leaders || []).length ? '<ul>' + a.leaders.map(function (m) { return li(m.name, m.role); }).join('') + '</ul>' : SOON) +
      '<h3>Valiant Activity Leaders</h3>' + ((a.activityLeaders || []).length ? '<ul>' + a.activityLeaders.map(function (n) { return li(n); }).join('') + '</ul>' : SOON) +
      '<p class="note" style="margin-top:10px">Class teachers are listed on each class tab.</p>';
    var pc = all.querySelector('.pc'); if (pc && pc.nextSibling) all.insertBefore(s, pc.nextSibling); else all.appendChild(s);
    var h = a.handbook; if (!h) return;
    var g = document.createElement('section'); g.className = 'ywinfo ywgh';
    g.innerHTML = '<h2>From the General Handbook</h2><dl>' + (h.points || []).map(function (p) { return '<dt>' + esc(p.h) + '</dt><dd>' + esc(p.t) + '</dd>'; }).join('') + '</dl>' +
      (/^https:\/\//.test(h.url) ? '<p><a class="btn alt" href="' + esc(h.url) + '" target="_blank" rel="noopener">' + esc(h.label || 'General Handbook') + ' ↗</a></p>' : '');
    all.appendChild(g);
  }
  function show(id, save) {
    if (!document.getElementById('panel-' + id)) id = 'all';
    [].forEach.call(main.querySelectorAll('.ywpanel'), function (p) { p.hidden = p.id !== 'panel-' + id; });
    [].forEach.call(bar.querySelectorAll('button'), function (b) { b.setAttribute('aria-selected', b.dataset.tab === id ? 'true' : 'false'); });
    if (save) { try { localStorage.setItem(KEY, id); } catch (e) {} history.replaceState(history.state, '', id === 'all' ? location.pathname + location.search : '#' + id); }
  }
  function drawTabs() {
    bar.innerHTML = tabs.map(function (t) { return '<button type="button" role="tab" data-tab="' + t.id + '" class="' + (t.id === 'all' ? 'all' : '') + '">' + esc(t.name) + '</button>'; }).join('');
  }
  bar.addEventListener('click', function (e) { var b = e.target.closest('button'); if (b) { show(b.dataset.tab, true); scrollTo({ top: bar.offsetTop - 70, behavior: 'smooth' }); } });
  main.addEventListener('click', function (e) { var a = e.target.closest('a[data-tab]'); if (a) { e.preventDefault(); show(a.dataset.tab, true); } });
  addEventListener('hashchange', function () { var h = location.hash.slice(1); if (h) show(h, true); });
  drawTabs(); show('all');
  // Primary events from the Bay 6 Calendar (data/calendar.json, the ward's own "Primary" calendar) so leaders
  // only post once. "Valiant 9-10 ..." / "Valiant 7-8 ..." events also land on those class tabs.
  function denver(iso, o) { return new Intl.DateTimeFormat('en-US', Object.assign({ timeZone: 'America/Denver' }, o)).format(new Date(iso)); }
  function ymd(iso) { return new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Denver', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date(iso)); }
  function clock(iso) { return denver(iso, { hour: 'numeric', minute: '2-digit' }); }
  function classIds(title) {
    var m = /valiant\s*(\d+)\s*[-\u2013]\s*(\d+)/i.exec(title), ids = [];
    if (m) for (var n = +m[1]; n <= +m[2] && n <= 10; n++) ids.push('valiant-' + n);
    else if ((m = /valiant\s*(\d+)/i.exec(title))) ids.push('valiant-' + m[1]);
    return ids;
  }
  // Rolling window: only the next two months from today (the Activity Days series runs through 2027).
  function windowEnd() {
    var p = today().split('-'), y = +p[0], m = +p[1] - 1 + 2, d = +p[2];
    var last = new Date(Date.UTC(y, m + 1, 0)).getUTCDate();
    return new Date(Date.UTC(y, m, Math.min(d, last))).toISOString().slice(0, 10);
  }
  function calActs(cal) {
    var now = Date.now(), until = windowEnd();
    return ((cal && cal.events) || []).filter(function (e) { return e.calendar === 'Primary' && new Date(e.end) >= now && ymd(e.start) <= until; })
      .sort(function (a, b) { return a.start < b.start ? -1 : 1; })
      .map(function (e) {
        var span = e.allDay ? '' : clock(e.start) + (e.end > e.start ? ' \u2013 ' + clock(e.end) : '');
        return { title: e.title, date: ymd(e.start), time: span, place: e.location, classes: classIds(e.title), fromCalendar: true };
      });
  }
  function showCalendarActs(list) {
    var empty = document.getElementById('empty'); if (!empty || !list.length) return;
    var box = document.createElement('div'); box.id = 'cal-primary'; box.innerHTML = list.map(act).join('');
    empty.parentNode.insertBefore(box, empty); empty.hidden = true;
    var more = document.getElementById('more'); if (more) more.hidden = false;
    var cap = document.createElement('p'); cap.className = 'note'; cap.id = 'cal-primary-note';
    cap.innerHTML = 'Showing the next two months. See the <a href="../../calendar/">Bay 6 Calendar</a> for everything after that.';
    box.appendChild(cap);
  }
  var load = function (u) { return fetch(u, { cache: 'no-cache' }).then(function (r) { return r.json(); }); };
  Promise.all([load('../../data/primary-classes.json'), load('../../data/calendar.json').catch(function () { return null; })]).then(function (res) {
    var j = res[0], cal = calActs(res[1]);
    var t = today();
    if (j.all) allExtras(j.all);
    showCalendarActs(cal);
    (j.classes || []).forEach(function (c) {
      tabs.push({ id: c.id, name: c.name });
      panel(c, (j.activities || []).filter(function (a) { return a && a.title && (a.class === c.id || a.class === 'all') && (a.endDate || a.date) >= t; })
        .concat(cal.filter(function (a) { return a.classes.indexOf(c.id) >= 0; }))
        .sort(function (x, y) { return x.date < y.date ? -1 : 1; }));
    });
    drawTabs();
    var want = location.hash.slice(1); var saved = null; try { saved = localStorage.getItem(KEY); } catch (e) {}
    show(want || saved || 'all', !!want);
  }).catch(function () {});
})();
