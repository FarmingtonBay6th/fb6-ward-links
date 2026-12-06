/* This Sunday · Come, Follow Me This Week card. Picks the Monday–Sunday
   lesson containing today (America/Denver) from data/come-follow-me.json. */
(function () {
  var card = document.getElementById("cfm-card");
  if (!card) return;
  var titleEl = document.getElementById("cfm-title");
  var metaEl = document.getElementById("cfm-meta");
  var linkEl = document.getElementById("cfm-link");
  var src = card.getAttribute("data-src") || "../data/come-follow-me.json";

  function today() {
    return new Intl.DateTimeFormat("en-CA", { timeZone: "America/Denver", year: "numeric", month: "2-digit", day: "2-digit" }).format(new Date());
  }
  function pick(weeks, day) {
    var found = (weeks || []).filter(function (w) { return w && w.start && w.end && w.start <= day && day <= w.end; });
    found.sort(function (a, b) { return a.start < b.start ? -1 : 1; });
    return found.length ? found[found.length - 1] : null;
  }
  function quoted(title) {
    var t = String(title || "").trim();
    if (!t) return "";
    if (/^["“']/.test(t)) return t;
    return "“" + t + "”";
  }
  function formatDates(week) {
    var s = week.start.split("-").map(Number), e = week.end.split("-").map(Number);
    var start = new Date(Date.UTC(s[0], s[1] - 1, s[2]));
    var end = new Date(Date.UTC(e[0], e[1] - 1, e[2]));
    var opts = { timeZone: "UTC", month: "long", day: "numeric" };
    if (s[0] === e[0] && s[1] === e[1]) {
      return start.toLocaleDateString("en-US", { timeZone: "UTC", month: "long" }) + " " + s[2] + "–" + e[2];
    }
    var left = start.toLocaleDateString("en-US", opts);
    var right = end.toLocaleDateString("en-US", opts);
    if (s[0] !== e[0]) right += ", " + e[0];
    return left + "–" + right;
  }
  function meta(week) {
    var dates = formatDates(week);
    var scriptures = String(week.scriptures || "").trim();
    return scriptures ? dates + " · " + scriptures : dates;
  }
  function render(week) {
    if (!week || !week.url) { card.hidden = true; return; }
    if (titleEl) titleEl.textContent = quoted(week.title);
    if (metaEl) metaEl.textContent = meta(week);
    if (linkEl) {
      linkEl.href = week.url;
      linkEl.hidden = false;
    }
    card.hidden = false;
  }

  fetch(src, { cache: "no-cache" }).then(function (r) { return r.ok ? r.json() : { weeks: [] }; }).then(function (data) {
    var week = pick(data.weeks, today());
    if (week) render(week);
  }).catch(function () {});
})();
