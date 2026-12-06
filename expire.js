/* Hide dated Hub downloads and flyers after they expire (America/Denver).
   data-expires="YYYY-MM-DD" stays visible through that day, then hides.
   data-end="ISO datetime" hides once that instant has passed.
   Optional: an element with data-expire-fallback="id" is shown when #id is hidden. */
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
  function hideExpired(root, now) {
    root = root || document;
    now = now || new Date();
    var nodes = root.querySelectorAll("[data-expires], [data-end]");
    for (var i = 0; i < nodes.length; i++) {
      if (isExpired(nodes[i], now)) nodes[i].hidden = true;
    }
    var falls = root.querySelectorAll("[data-expire-fallback]");
    for (var j = 0; j < falls.length; j++) {
      var target = root.getElementById ? root.getElementById(falls[j].getAttribute("data-expire-fallback")) : null;
      if (target && target.hidden) falls[j].hidden = false;
    }
  }
  return { denverToday: denverToday, isExpired: isExpired, hideExpired: hideExpired };
});
