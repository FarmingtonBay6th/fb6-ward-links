/* Interactive map of where ward missionaries are serving.
   Names and places come from the public Say Hello list already on this page.
   Homecoming countdowns appear only when a public homecoming date is listed. */
(function () {
  var mapEl = document.getElementById("mission-map");
  var countEl = document.getElementById("homecoming-list");
  if (!mapEl && !countEl) return;

  var PLACES = {
    "honduras, comayagüela": { lat: 14.10, lon: -87.21, label: "Comayagüela, Honduras" },
    "colorado, colorado springs": { lat: 38.83, lon: -104.82, label: "Colorado Springs, Colorado" },
    "north carolina, charlotte": { lat: 35.23, lon: -80.84, label: "Charlotte, North Carolina" },
    "france, paris north": { lat: 48.86, lon: 2.35, label: "Paris, France" },
    "brazil, londrina": { lat: -23.31, lon: -51.16, label: "Londrina, Brazil" },
    "washington, vancouver": { lat: 45.63, lon: -122.67, label: "Vancouver, Washington" },
    "perú, lima limatambo": { lat: -12.08, lon: -77.03, label: "Lima, Perú" },
    "peru, lima limatambo": { lat: -12.08, lon: -77.03, label: "Lima, Perú" },
    "england, birmingham": { lat: 52.49, lon: -1.89, label: "Birmingham, England" },
    "utah, layton": { lat: 41.06, lon: -111.97, label: "Layton, Utah" },
    "marshall islands": { lat: 7.13, lon: 171.18, label: "Marshall Islands" },
    "arizona, phoenix": { lat: 33.45, lon: -112.07, label: "Phoenix, Arizona" },
    "north carolina, raleigh": { lat: 35.78, lon: -78.64, label: "Raleigh, North Carolina" },
    "texas, san antonio": { lat: 29.42, lon: -98.49, label: "San Antonio, Texas" },
    "colorado, fort collins": { lat: 40.59, lon: -105.08, label: "Fort Collins, Colorado" },
    "texas, lubbock": { lat: 33.58, lon: -101.86, label: "Lubbock, Texas" },
    "baltic mission": { lat: 56.95, lon: 24.11, label: "Baltic Mission" }
  };

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function key(place) { return String(place || "").trim().toLowerCase(); }
  function xy(lat, lon) {
    return { x: ((lon + 180) / 360) * 360, y: ((90 - lat) / 180) * 180 };
  }
  function people() {
    return [].map.call(document.querySelectorAll(".mcard"), function (card) {
      return {
        name: ((card.querySelector(".who b") || {}).textContent || "").trim(),
        place: ((card.querySelector(".who span") || {}).textContent || "").trim(),
        homecoming: card.getAttribute("data-homecoming") || ""
      };
    }).filter(function (p) { return p.name; });
  }
  function denverToday() {
    return new Intl.DateTimeFormat("en-CA", { timeZone: "America/Denver", year: "numeric", month: "2-digit", day: "2-digit" }).format(new Date());
  }
  function daysUntil(day) {
    var t = denverToday().split("-").map(Number);
    var d = day.split("-").map(Number);
    var a = Date.UTC(t[0], t[1] - 1, t[2]);
    var b = Date.UTC(d[0], d[1] - 1, d[2]);
    return Math.round((b - a) / 86400000);
  }

  function drawMap(list) {
    if (!mapEl) return;
    var groups = {};
    var unpinned = [];
    list.forEach(function (p) {
      var spot = PLACES[key(p.place)];
      if (!spot) { unpinned.push(p); return; }
      var id = spot.label;
      groups[id] = groups[id] || { spot: spot, people: [] };
      groups[id].people.push(p);
    });
    var placed = [];
    Object.keys(groups).forEach(function (id) {
      var g = groups[id], pt = xy(g.spot.lat, g.spot.lon);
      var x = pt.x, y = pt.y, n = 0;
      while (placed.some(function (p) { return Math.hypot(p.x - x, p.y - y) < 14; }) && n < 12) {
        n += 1;
        x = pt.x + Math.cos(n) * (8 + n * 3);
        y = pt.y + Math.sin(n) * (8 + n * 3);
      }
      placed.push({ id: id, x: Math.max(12, Math.min(348, x)), y: Math.max(12, Math.min(168, y)), g: g });
    });
    var pins = placed.map(function (p) {
      return '<span class="pin" style="left:' + (p.x / 360 * 100) + "%;top:" + (p.y / 180 * 100) +
        '%" data-place="' + esc(p.id) + '" aria-hidden="true"><span>' +
        p.g.people.length + "</span></span>";
    }).join("");
    var chips = placed.map(function (p) {
      return '<button type="button" class="place-chip" data-place="' + esc(p.id) + '">' + esc(p.g.spot.label) + "</button>";
    }).join("");
    mapEl.innerHTML = '<div class="map-stage" role="img" aria-label="Map of where our missionaries are serving">' +
      '<svg viewBox="0 0 360 180" aria-hidden="true"><rect width="360" height="180" fill="#cfe3ee"/>' +
      '<path fill="#f7f1e6" stroke="#c9a24a" stroke-width=".7" d="M18 52c10-16 28-22 46-18 8 2 14 10 12 18-2 10-12 14-16 22-3 8 2 16-2 24-6 12-8 28-2 40 4 8 2 16-6 18-10 2-16-8-18-18-4-16-8-30-10-46-2-12-8-26-4-40z"/>' +
      '<path fill="#f7f1e6" stroke="#c9a24a" stroke-width=".7" d="M78 118c8-4 16 2 18 12 2 12-2 24-10 30-8-8-12-22-8-42z"/>' +
      '<path fill="#f7f1e6" stroke="#c9a24a" stroke-width=".7" d="M168 38c12-8 28-8 38 0 6 6 4 14-2 18-8 6-20 6-30 2-8-4-12-14-6-20z"/>' +
      '<path fill="#f7f1e6" stroke="#c9a24a" stroke-width=".7" d="M186 62c14-2 28 8 30 22 2 16-8 30-22 34-12 4-24-6-26-20-2-16 6-32 18-36z"/>' +
      '<path fill="#f7f1e6" stroke="#c9a24a" stroke-width=".7" d="M214 36c18-10 42-8 56 6 8 8 6 20-4 26-14 8-34 6-48-4-10-8-12-20-4-28z"/>' +
      '<path fill="#f7f1e6" stroke="#c9a24a" stroke-width=".7" d="M292 112c12-6 26-2 30 8 2 8-6 16-16 16-12 0-20-10-14-24z"/>' +
      '<path fill="#f7f1e6" stroke="#c9a24a" stroke-width=".7" d="M318 58c8 2 14 10 12 18-6 4-14 0-16-8 0-6 2-10 4-10z"/></svg>' +
      pins + '</div><div class="place-list">' + chips + '</div><p class="map-detail" id="map-detail">Tap a place to see who is serving there.</p>' +
      (unpinned.length ? '<p class="note">Also serving: ' + unpinned.map(function (p) { return esc(p.name) + " (" + esc(p.place) + ")"; }).join("; ") + ".</p>" : "");
    function showPlace(id) {
      mapEl.querySelectorAll(".pin, .place-chip").forEach(function (p) { p.classList.toggle("on", p.getAttribute("data-place") === id); });
      var g = groups[id];
      document.getElementById("map-detail").innerHTML = "<b>" + esc(g.spot.label) + "</b> · " +
        g.people.map(function (p) { return esc(p.name); }).join(", ");
    }
    mapEl.onclick = function (e) {
      var pin = e.target.closest("[data-place]");
      if (!pin) return;
      showPlace(pin.getAttribute("data-place"));
    };
  }

  function drawCountdowns(list) {
    if (!countEl) return;
    var dated = list.filter(function (p) { return /^\d{4}-\d{2}-\d{2}$/.test(p.homecoming); })
      .sort(function (a, b) { return a.homecoming < b.homecoming ? -1 : 1; });
    if (!dated.length) {
      countEl.innerHTML = '<p class="note">Homecoming dates are not listed on the Hub yet. When a public return date is added, the countdown will show here.</p>';
      return;
    }
    countEl.innerHTML = dated.map(function (p) {
      var n = daysUntil(p.homecoming);
      var label = n > 1 ? n + " days" : n === 1 ? "Tomorrow" : n === 0 ? "Today" : "Home";
      return '<div class="count-card"><b>' + esc(p.name) + "</b><span>" + esc(p.place) + "</span><em>" + esc(label) + "</em></div>";
    }).join("");
  }

  var list = people();
  drawMap(list);
  drawCountdowns(list);
})();
