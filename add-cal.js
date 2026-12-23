/* One-tap Add to Calendar for Hub event cards.
   Times are America/Denver. Members can download a .ics file or open Google Calendar. */
(function (root, factory) {
  var api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  if (root) root.Fb6Cal = api;
  if (typeof document !== "undefined") {
    var boot = function () { api.enhance(document); };
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
    else boot();
  }
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  var TZ = "America/Denver";
  var MONTHS = { jan: 1, feb: 2, mar: 3, apr: 4, may: 5, jun: 6, jul: 7, aug: 8, sep: 9, oct: 10, nov: 11, dec: 12 };

  function pad(n) { return (n < 10 ? "0" : "") + n; }

  function denverParts(ms) {
    var parts = new Intl.DateTimeFormat("en-US", {
      timeZone: TZ, year: "numeric", month: "2-digit", day: "2-digit",
      hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23"
    }).formatToParts(new Date(ms));
    var out = {};
    parts.forEach(function (p) { if (p.type !== "literal") out[p.type] = p.value; });
    return out;
  }

  function stampLocal(ms) {
    var p = denverParts(ms);
    return p.year + p.month + p.day + "T" + p.hour + p.minute + p.second;
  }

  function stampUtc(ms) {
    return new Date(ms).toISOString().replace(/[-:]/g, "").replace(/\.\d{3}Z$/, "Z");
  }

  function dateOnly(ms) {
    var p = denverParts(ms);
    return p.year + p.month + p.day;
  }

  function escapeIcs(text) {
    return String(text || "").replace(/\\/g, "\\\\").replace(/\n/g, "\\n").replace(/,/g, "\\,").replace(/;/g, "\\;");
  }

  function fold(line) {
    var out = "", rest = String(line);
    while (rest.length > 74) {
      out += rest.slice(0, 74) + "\r\n ";
      rest = rest.slice(74);
    }
    return out + rest;
  }

  function parseWhen(text, yearHint) {
    var raw = String(text || "");
    var m = raw.match(/\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+(\d{1,2})(?:,?\s*(\d{4}))?/i);
    if (!m) return null;
    var month = MONTHS[m[1].slice(0, 3).toLowerCase()];
    var day = parseInt(m[2], 10);
    var year = m[3] ? parseInt(m[3], 10) : (yearHint || new Date().getFullYear());
    var clock = raw.match(/(\d{1,2}):(\d{2})\s*(AM|PM|a\.m\.|p\.m\.)?/i) || raw.match(/(\d{1,2})\s*(AM|PM|a\.m\.|p\.m\.)/i);
    var period = (raw.match(/(AM|PM|a\.m\.|p\.m\.)/i) || [])[1];
    var hour = 12, minute = 0, allDay = !clock && /all day|all month/i.test(raw);
    if (clock && (clock[3] || clock[2] && period || period)) {
      hour = parseInt(clock[1], 10);
      minute = clock[2] && /^\d{2}$/.test(clock[2]) ? parseInt(clock[2], 10) : 0;
      var mark = (clock[3] && /m/i.test(clock[3]) ? clock[3] : period) || "";
      var pm = /^p/i.test(mark);
      if (pm && hour < 12) hour += 12;
      if (!pm && hour === 12) hour = 0;
    } else if (!allDay) {
      hour = 9;
    }
    return { year: year, month: month, day: day, hour: hour, minute: minute, allDay: allDay || /all day|all month/i.test(raw) };
  }

  function denverMs(parts) {
    var guess = Date.UTC(parts.year, parts.month - 1, parts.day, parts.hour + 7, parts.minute || 0, 0);
    for (var i = 0; i < 3; i++) {
      var got = denverParts(guess);
      var want = Date.UTC(parts.year, parts.month - 1, parts.day, parts.hour, parts.minute || 0, 0);
      var have = Date.UTC(+got.year, +got.month - 1, +got.day, +got.hour, +got.minute, +got.second);
      guess += want - have;
    }
    return guess;
  }

  function endFromWhen(text, startMs, yearHint) {
    var raw = String(text || "");
    var range = raw.match(/[–-]\s*(?:Sun|Mon|Tue|Wed|Thu|Fri|Sat)[a-z]*,?\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+(\d{1,2})/i)
      || raw.match(/[–-]\s*(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+(\d{1,2})/i);
    var clocks = raw.match(/(\d{1,2})(?::(\d{2}))?\s*(AM|PM|a\.m\.|p\.m\.)/gi) || [];
    var endParts = null;
    if (range) {
      endParts = parseWhen(range[0].replace(/^[–-]\s*/, ""), yearHint);
    }
    if (clocks.length >= 2) {
      var last = clocks[clocks.length - 1];
      var cm = last.match(/(\d{1,2})(?::(\d{2}))?\s*(AM|PM|a\.m\.|p\.m\.)/i);
      var hour = parseInt(cm[1], 10), minute = parseInt(cm[2] || "0", 10), pm = /^p/i.test(cm[3]);
      if (pm && hour < 12) hour += 12;
      if (!pm && hour === 12) hour = 0;
      var base = denverParts(startMs);
      endParts = endParts || { year: +base.year, month: +base.month, day: +base.day, hour: hour, minute: minute, allDay: false };
      endParts.hour = hour;
      endParts.minute = minute;
      endParts.allDay = false;
    }
    if (endParts) return denverMs(endParts);
    if (/all day|all month/i.test(raw)) return startMs + 24 * 60 * 60 * 1000;
    return startMs + 60 * 60 * 1000;
  }

  function normalize(ev) {
    var start = ev.startMs;
    var end = ev.endMs;
    if (!start && ev.start) start = Date.parse(ev.start);
    if (!end && ev.end) end = Date.parse(ev.end);
    if (!start && ev.when) {
      var parsed = parseWhen(ev.when, ev.year);
      if (parsed) start = denverMs(parsed);
    }
    if (start && !end) end = endFromWhen(ev.when || "", start, ev.year);
    if (start && end && end <= start) end = start + 60 * 60 * 1000;
    return {
      title: ev.title || "Ward event",
      details: ev.details || "",
      location: ev.location || "",
      startMs: start,
      endMs: end,
      allDay: !!ev.allDay,
      uid: ev.uid || ""
    };
  }

  function ics(ev) {
    ev = normalize(ev);
    if (!ev.startMs) return "";
    var uid = (ev.uid || (ev.title + "-" + stampLocal(ev.startMs))).replace(/[^\w.-]+/g, "-").slice(0, 80) + "@bay6hub";
    var lines = [
      "BEGIN:VCALENDAR",
      "VERSION:2.0",
      "PRODID:-//The Bay 6 Hub//Event//EN",
      "CALSCALE:GREGORIAN",
      "METHOD:PUBLISH",
      "BEGIN:VTIMEZONE",
      "TZID:America/Denver",
      "BEGIN:STANDARD",
      "DTSTART:19701101T020000",
      "TZOFFSETFROM:-0600",
      "TZOFFSETTO:-0700",
      "TZNAME:MST",
      "RRULE:FREQ=YEARLY;BYMONTH=11;BYDAY=1SU",
      "END:STANDARD",
      "BEGIN:DAYLIGHT",
      "DTSTART:19700308T020000",
      "TZOFFSETFROM:-0700",
      "TZOFFSETTO:-0600",
      "TZNAME:MDT",
      "RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=2SU",
      "END:DAYLIGHT",
      "END:VTIMEZONE",
      "BEGIN:VEVENT",
      "UID:" + uid,
      "DTSTAMP:" + stampUtc(Date.now()),
      ev.allDay ? "DTSTART;VALUE=DATE:" + dateOnly(ev.startMs) : "DTSTART;TZID=America/Denver:" + stampLocal(ev.startMs),
      ev.allDay ? "DTEND;VALUE=DATE:" + dateOnly(ev.endMs) : "DTEND;TZID=America/Denver:" + stampLocal(ev.endMs),
      "SUMMARY:" + escapeIcs(ev.title)
    ];
    if (ev.location) lines.push("LOCATION:" + escapeIcs(ev.location));
    if (ev.details) lines.push("DESCRIPTION:" + escapeIcs(ev.details));
    lines.push("END:VEVENT", "END:VCALENDAR");
    return lines.map(fold).join("\r\n") + "\r\n";
  }

  function googleUrl(ev) {
    ev = normalize(ev);
    if (!ev.startMs) return "";
    var dates = ev.allDay
      ? dateOnly(ev.startMs) + "/" + dateOnly(ev.endMs)
      : stampLocal(ev.startMs) + "/" + stampLocal(ev.endMs);
    var q = [
      "action=TEMPLATE",
      "text=" + encodeURIComponent(ev.title),
      "dates=" + encodeURIComponent(dates),
      "ctz=" + encodeURIComponent(TZ)
    ];
    if (ev.details) q.push("details=" + encodeURIComponent(ev.details));
    if (ev.location) q.push("location=" + encodeURIComponent(ev.location));
    return "https://calendar.google.com/calendar/render?" + q.join("&");
  }

  function fileName(title) {
    return String(title || "event").replace(/[^\w ]+/g, "").trim().replace(/\s+/g, "-").slice(0, 60) + ".ics";
  }

  function download(ev) {
    var text = ics(ev);
    if (!text) return;
    var blob = new Blob([text], { type: "text/calendar;charset=utf-8" });
    var url = URL.createObjectURL(blob);
    var a = document.createElement("a");
    a.href = url;
    a.download = fileName(ev.title);
    a.rel = "noopener";
    document.body.appendChild(a);
    a.click();
    setTimeout(function () { URL.revokeObjectURL(url); a.remove(); }, 1500);
  }

  function looksDated(when) {
    return /\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2}\b/i.test(String(when || ""));
  }

  function fromCard(card) {
    var title = ((card.querySelector("b") || {}).textContent || "").trim();
    var details = ((card.querySelector("small") || {}).textContent || "").trim();
    var when = ((card.querySelector(".when") || {}).textContent || "").trim();
    var location = ((card.querySelector(".where") || {}).textContent || "").trim();
    if (!title || !looksDated(when)) return null;
    var year = null;
    var startAttr = card.getAttribute("data-start") || "";
    if (/^\d{4}/.test(startAttr)) year = parseInt(startAttr.slice(0, 4), 10);
    var parsed = parseWhen(when, year);
    var startMs = parsed ? denverMs(parsed) : Date.parse(startAttr);
    var endMs = card.getAttribute("data-end") ? Date.parse(card.getAttribute("data-end")) : 0;
    if (parsed) endMs = endFromWhen(when, startMs, year);
    return normalize({
      title: title,
      details: details,
      location: location,
      when: when,
      startMs: startMs,
      endMs: endMs,
      allDay: !!(parsed && parsed.allDay),
      year: year
    });
  }

  function fromComing(item) {
    if (!item || !item.title) return null;
    var start = item.start || "";
    var day = item.startDay || String(start).slice(0, 10);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(day)) return null;
    var year = parseInt(day.slice(0, 4), 10);
    var month = parseInt(day.slice(5, 7), 10);
    var dateNum = parseInt(day.slice(8, 10), 10);
    var clock = parseWhen("Jan 1 · " + (item.time || ""), year);
    var hour = 9, minute = 0, allDay = !item.time || /all day|all month/i.test(item.time);
    if (clock && item.time && /\d/.test(item.time) && /(AM|PM|a\.m\.|p\.m\.)/i.test(item.time)) {
      hour = clock.hour;
      minute = clock.minute;
      allDay = false;
    } else if (/T\d{2}:\d{2}/.test(start) && !item.time) {
      var hm = start.match(/T(\d{2}):(\d{2})/);
      hour = +hm[1];
      minute = +hm[2];
      allDay = false;
    }
    var startMs = item.isoStart ? Date.parse(item.isoStart) : denverMs({ year: year, month: month, day: dateNum, hour: hour, minute: minute });
    var endDay = item.endDay || day;
    var endMs = item.isoEnd ? Date.parse(item.isoEnd) : endFromWhen(item.time || "", startMs, year);
    if (allDay && endDay && endDay !== day) {
      endMs = denverMs({
        year: parseInt(endDay.slice(0, 4), 10),
        month: parseInt(endDay.slice(5, 7), 10),
        day: parseInt(endDay.slice(8, 10), 10),
        hour: 23,
        minute: 59
      }) + 60000;
    }
    return normalize({
      title: item.title,
      details: item.note || item.details || "",
      location: item.place || item.location || "",
      startMs: startMs,
      endMs: endMs,
      allDay: !item.time || /all day|all month/i.test(item.time),
      uid: item.title + "-" + (item.startDay || day)
    });
  }

  function control(ev) {
    var wrap = document.createElement("div");
    wrap.className = "addcal";
    wrap.innerHTML = '<button type="button" class="btn alt addcal-btn" aria-expanded="false">Add to Calendar</button>' +
      '<div class="addcal-menu" hidden>' +
      '<button type="button" class="addcal-ics">Download .ics</button>' +
      '<a class="addcal-google" target="_blank" rel="noopener">Google Calendar</a>' +
      "</div>";
    var btn = wrap.querySelector(".addcal-btn");
    var menu = wrap.querySelector(".addcal-menu");
    var google = wrap.querySelector(".addcal-google");
    google.href = googleUrl(ev);
    btn.addEventListener("click", function (e) {
      e.preventDefault();
      e.stopPropagation();
      var open = menu.hidden;
      document.querySelectorAll(".addcal-menu").forEach(function (m) { m.hidden = true; });
      document.querySelectorAll(".addcal-btn").forEach(function (b) { b.setAttribute("aria-expanded", "false"); });
      menu.hidden = !open;
      btn.setAttribute("aria-expanded", open ? "true" : "false");
    });
    wrap.querySelector(".addcal-ics").addEventListener("click", function (e) {
      e.preventDefault();
      e.stopPropagation();
      download(ev);
      menu.hidden = true;
      btn.setAttribute("aria-expanded", "false");
    });
    google.addEventListener("click", function (e) { e.stopPropagation(); });
    return wrap;
  }

  function enhance(root) {
    root = root || document;
    var cards = root.querySelectorAll("article.ev");
    for (var i = 0; i < cards.length; i++) {
      var card = cards[i];
      if (card.querySelector(".addcal") || card.hidden) continue;
      var ev = fromCard(card);
      if (!ev || !ev.startMs) continue;
      var acts = card.querySelector(".acts");
      if (!acts) {
        acts = document.createElement("div");
        acts.className = "acts";
        (card.querySelector(".evtx") || card).appendChild(acts);
      }
      acts.appendChild(control(ev));
    }
  }

  if (typeof document !== "undefined") {
    document.addEventListener("click", function (e) {
      if (e.target.closest && e.target.closest(".addcal")) return;
      document.querySelectorAll(".addcal-menu").forEach(function (m) { m.hidden = true; });
    });
  }

  return {
    TZ: TZ,
    parseWhen: parseWhen,
    normalize: normalize,
    ics: ics,
    googleUrl: googleUrl,
    fromCard: fromCard,
    fromComing: fromComing,
    control: control,
    enhance: enhance,
    looksDated: looksDated
  };
});
