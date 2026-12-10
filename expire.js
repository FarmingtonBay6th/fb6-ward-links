/* Hide dated Hub downloads and flyers after they expire (America/Denver).
   data-expires="YYYY-MM-DD" stays visible through that day, then hides.
   data-end="ISO datetime" hides once that instant has passed.
   data-starts="ISO datetime" stays hidden until that instant, then shows
   (until data-expires / data-end, if set). Event cards use data-start only as a
   sort key, so data-start never hides them.
   Optional: an element with data-expire-fallback="id" is shown when #id has expired.
   Optional: an element with data-start-fallback="id" is shown when #id has not started yet.
   After start, any [data-href] inside the revealed block is copied to href so the
   download link is not active in the page before unlock. GitHub Pages cannot keep a
   public file secret: anyone who already knows the file URL can still fetch it.
   Weekly program builds should only publish a quest-key PDF when that week is built. */
(function (root, factory) {
  var api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  if (root) {
    root.Fb6Expire = api;
    if (typeof document !== "undefined") {
      var go = function () { api.hideExpired(document); };
      if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", go);
      else go();
    }
  }
})(typeof globalThis !== "undefined" ? globalThis : this, function () {
  function denverToday(now) {
    return new Intl.DateTimeFormat("en-CA", { timeZone: "America/Denver", year: "numeric", month: "2-digit", day: "2-digit" }).format(now || new Date());
  }
  function startTime(el) {
    var start = el.getAttribute("data-starts");
    if (!start) return null;
    var t = Date.parse(start);
    return isNaN(t) ? null : t;
  }
  function isExpired(el, now) {
    now = now || new Date();
    var exp = el.getAttribute("data-expires");
    if (exp && /^\d{4}-\d{2}-\d{2}$/.test(exp) && exp < denverToday(now)) return true;
    var end = el.getAttribute("data-end");
    if (end) {
      var t = Date.parse(end);
      if (t && t < now.getTime()) return true;
    }
    return false;
  }
  function isUnstarted(el, now) {
    var t = startTime(el);
    return t != null && (now || new Date()).getTime() < t;
  }
  function applyHref(el, on) {
    if (!el || !el.querySelectorAll) return;
    var links = el.querySelectorAll("[data-href]");
    for (var i = 0; i < links.length; i++) {
      if (on) links[i].setAttribute("href", links[i].getAttribute("data-href"));
      else links[i].removeAttribute("href");
    }
  }
  function hideExpired(root, now) {
    root = root || document;
    now = now || new Date();
    var nodes = root.querySelectorAll("[data-expires], [data-end], [data-starts], [data-start]");
    for (var i = 0; i < nodes.length; i++) {
      var expired = isExpired(nodes[i], now);
      var unstarted = isUnstarted(nodes[i], now);
      if (expired || unstarted) {
        nodes[i].hidden = true;
        applyHref(nodes[i], false);
      } else if (startTime(nodes[i]) != null) {
        nodes[i].hidden = false;
        applyHref(nodes[i], true);
      }
    }
    var falls = root.querySelectorAll("[data-expire-fallback]");
    for (var j = 0; j < falls.length; j++) {
      var expTarget = root.getElementById ? root.getElementById(falls[j].getAttribute("data-expire-fallback")) : null;
      falls[j].hidden = !(expTarget && isExpired(expTarget, now));
    }
    var sfalls = root.querySelectorAll("[data-start-fallback]");
    for (var k = 0; k < sfalls.length; k++) {
      var startTarget = root.getElementById ? root.getElementById(sfalls[k].getAttribute("data-start-fallback")) : null;
      sfalls[k].hidden = !(startTarget && isUnstarted(startTarget, now));
    }
  }
  return { denverToday: denverToday, isExpired: isExpired, isUnstarted: isUnstarted, hideExpired: hideExpired };
});
