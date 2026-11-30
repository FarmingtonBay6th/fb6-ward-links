/* Daily inspiration date. America/Denver, rolling at 2:00 AM.
   From 2:00:00 AM until 1:59:59 AM the next morning, that calendar day's item is showing.
   A YYYY-MM-DD string selects that calendar day's item directly. */
(function (global) {
  var TZ = "America/Denver";
  var ROLLOVER_HOUR = 2;

  function wallParts(date) {
    var fmt = new Intl.DateTimeFormat("en-US", {
      timeZone: TZ,
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
      hourCycle: "h23"
    });
    var out = { year: 0, month: 1, day: 1, hour: 0, minute: 0, second: 0, dayPeriod: "" };
    fmt.formatToParts(date).forEach(function (p) {
      if (p.type === "dayPeriod") out.dayPeriod = p.value;
      else if (Object.prototype.hasOwnProperty.call(out, p.type)) out[p.type] = parseInt(p.value, 10) || 0;
    });
    // Some engines still add AM/PM beside a 24-hour clock. Only adjust a 1–12 hour.
    if (out.hour <= 12 && out.dayPeriod) {
      if (/p/i.test(out.dayPeriod) && out.hour < 12) out.hour += 12;
      if (/a/i.test(out.dayPeriod) && out.hour === 12) out.hour = 0;
    }
    return out;
  }

  function two(n) { return (n < 10 ? "0" : "") + n; }

  function shifted(date) {
    var p = wallParts(date || new Date());
    var wall = Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute, p.second);
    return new Date(wall - ROLLOVER_HOUR * 60 * 60 * 1000);
  }

  function inspirationDate(date) {
    var d = shifted(date || new Date());
    return d.getUTCFullYear() + "-" + two(d.getUTCMonth() + 1) + "-" + two(d.getUTCDate());
  }

  function dayIndex(iso) {
    var p = String(iso || "").split("-");
    return Math.round((Date.UTC(+p[0], +p[1] - 1, +p[2]) - Date.UTC(2020, 0, 1)) / 86400000);
  }

  function pick(items, date) {
    var list = items || [];
    if (!list.length) return null;
    var iso = typeof date === "string" ? date : inspirationDate(date || new Date());
    var n = dayIndex(iso);
    var i = n % list.length;
    if (i < 0) i += list.length;
    return { item: list[i], index: i, date: iso };
  }

  function msUntilRollover(date) {
    var p = wallParts(date || new Date());
    var nowSec = p.hour * 3600 + p.minute * 60 + p.second;
    var delta = ROLLOVER_HOUR * 3600 - nowSec;
    if (delta <= 0) delta += 24 * 3600;
    return delta * 1000;
  }

  global.Fb6Inspiration = {
    TZ: TZ,
    ROLLOVER_HOUR: ROLLOVER_HOUR,
    inspirationDate: inspirationDate,
    dayIndex: dayIndex,
    pick: pick,
    msUntilRollover: msUntilRollover
  };
})(typeof window !== "undefined" ? window : globalThis);
