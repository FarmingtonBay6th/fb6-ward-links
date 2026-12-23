// Farmington Bay 6th Ward: installable Hub with a chapel-proof offline copy.
// Network-first for Home and This Sunday; cached copies open when chapel Wi-Fi drops.
const CACHE = "fb6-cover-v13";
const SHELL = [
  "./",
  "./index.html",
  "./nav.js",
  "./usage.js",
  "./expire.js",
  "./cfm.js",
  "./updates.js",
  "./section-seen.js",
  "./add-cal.js",
  "./little-disciples.js",
  "./manifest.webmanifest",
  "./icons/cover-180.png",
  "./icons/cover-192.png",
  "./icons/cover-512.png",
  "./icons/cover-favicon-32.png",
  "./this-sunday/",
  "./this-sunday/index.html",
  "./data/little-disciples.json",
  "./data/come-follow-me.json"
];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k.startsWith("fb6-") && !k.startsWith("fb6-rs-") && k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

function networkFirst(req, key) {
  return fetch(req)
    .then((res) => {
      const copy = res.clone();
      caches.open(CACHE).then((c) => c.put(key || req, copy));
      return res;
    })
    .catch(() => caches.match(key || req).then((hit) => hit || caches.match("./this-sunday/")));
}

self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  const scope = new URL(self.registration.scope).pathname;
  let key = null;
  if (req.mode === "navigate" && (url.pathname === scope || url.pathname === scope + "index.html")) key = "./";
  else if (req.mode === "navigate" && (url.pathname === scope + "this-sunday/" || url.pathname === scope + "this-sunday/index.html")) key = "./this-sunday/";
  else if (req.mode === "navigate" && (url.pathname === scope + "calendar/" || url.pathname === scope + "calendar/index.html")) key = "./calendar/";
  else if (url.pathname === scope + "data/calendar.json") key = "./data/calendar.json";
  else if (req.mode === "navigate" && (url.pathname === scope + "inspiration/" || url.pathname === scope + "inspiration/index.html")) key = "./inspiration/";
  else if (url.pathname === scope + "inspiration/inspiration.js") key = "./inspiration/inspiration.js";
  else if (url.pathname === scope + "data/inspiration.json") key = "./data/inspiration.json";
  else if (url.pathname.indexOf(scope + "this-sunday/") === 0 || url.pathname === scope + "little-disciples.js" || url.pathname === scope + "data/little-disciples.json" || url.pathname === scope + "expire.js" || url.pathname === scope + "cfm.js" || url.pathname === scope + "nav.js") {
    e.respondWith(networkFirst(req));
    return;
  }
  if (!key) {
    if (SHELL.some((item) => url.pathname === new URL(item, self.registration.scope).pathname)) {
      e.respondWith(networkFirst(req, "." + url.pathname.slice(scope.length - 1)));
    }
    return;
  }
  e.respondWith(networkFirst(req, key));
});
