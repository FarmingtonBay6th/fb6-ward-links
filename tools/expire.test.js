// expire.js: hide dated downloads after their Sunday or event end,
// and keep start-gated items hidden until their unlock time.
// Run: node --test tools/expire.test.js
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const ROOT = path.resolve(__dirname, "..");
const SRC = fs.readFileSync(path.join(ROOT, "expire.js"), "utf8");

function load() {
  const ctx = { module: { exports: {} }, Date, Intl, URL, document: undefined, globalThis: {} };
  vm.runInNewContext(SRC, { module: ctx.module, exports: ctx.module.exports, Date, Intl, URL, document: undefined, globalThis: { Date, Intl } });
  return ctx.module.exports;
}

function fakeRoot(nodes, fallbacks, byId, startFallbacks) {
  return {
    querySelectorAll: (sel) => {
      if (sel.includes("data-expire-fallback")) return fallbacks;
      if (sel.includes("data-start-fallback")) return startFallbacks || [];
      if (sel.includes("data-href")) {
        const out = [];
        for (const n of nodes) if (n.querySelectorAll) out.push(...n.querySelectorAll("[data-href]"));
        return out;
      }
      return nodes;
    },
    getElementById: (id) => byId[id] || null,
  };
}

function el(attrs) {
  return { hidden: false, getAttribute: (k) => attrs[k] || null, attrs };
}

test("a kids page stays visible through its Sunday and hides the next morning in Denver", () => {
  const api = load();
  const kids = el({ "data-expires": "2026-12-06" });
  const sunday = new Date("2026-12-07T04:00:00Z"); // Dec 6, 9:00 PM MST
  api.hideExpired(fakeRoot([kids], [], {}), sunday);
  assert.equal(kids.hidden, false);
  const monday = new Date("2026-12-07T10:00:00Z"); // Dec 7, 3:00 AM MST
  api.hideExpired(fakeRoot([kids], [], {}), monday);
  assert.equal(kids.hidden, true);
});

test("a flyer with data-end hides once the event time has passed", () => {
  const api = load();
  const flyer = el({ "data-end": "2026-12-05T11:30:00-07:00" });
  api.hideExpired(fakeRoot([flyer], [], {}), new Date("2026-12-05T11:00:00-07:00"));
  assert.equal(flyer.hidden, false);
  api.hideExpired(fakeRoot([flyer], [], {}), new Date("2026-12-05T11:31:00-07:00"));
  assert.equal(flyer.hidden, true);
});

test("a fallback message appears when the dated block is hidden", () => {
  const api = load();
  const week = el({ "data-expires": "2026-11-29" });
  week.hidden = false;
  const soon = el({ "data-expire-fallback": "color-week" });
  soon.hidden = true;
  const root = fakeRoot([week], [soon], { "color-week": week });
  api.hideExpired(root, new Date("2026-12-06T18:00:00-07:00"));
  assert.equal(week.hidden, true);
  assert.equal(soon.hidden, false);
});

test("a start-gated answer key stays hidden until 1:00 PM Mountain Time, then shows", () => {
  const api = load();
  const key = el({ "data-starts": "2026-12-13T13:00:00-07:00", "data-expires": "2026-12-13" });
  key.hidden = true;
  const locked = el({ "data-start-fallback": "quest-key-2026-12-13" });
  locked.hidden = false;
  const before = new Date("2026-12-13T12:59:00-07:00");
  api.hideExpired(fakeRoot([key], [], { "quest-key-2026-12-13": key }, [locked]), before);
  assert.equal(key.hidden, true);
  assert.equal(locked.hidden, false);
  assert.equal(api.isUnstarted(key, before), true);
  const after = new Date("2026-12-13T13:00:00-07:00");
  api.hideExpired(fakeRoot([key], [], { "quest-key-2026-12-13": key }, [locked]), after);
  assert.equal(key.hidden, false);
  assert.equal(locked.hidden, true);
  assert.equal(api.isUnstarted(key, after), false);
});

test("after Sunday the start-gated key expires and the unlock message stays hidden", () => {
  const api = load();
  const key = el({ "data-starts": "2026-12-13T13:00:00-07:00", "data-expires": "2026-12-13" });
  const locked = el({ "data-start-fallback": "quest-key-2026-12-13" });
  const monday = new Date("2026-12-14T08:00:00-07:00");
  api.hideExpired(fakeRoot([key], [], { "quest-key-2026-12-13": key }, [locked]), monday);
  assert.equal(key.hidden, true);
  assert.equal(locked.hidden, true);
  assert.equal(api.isExpired(key, monday), true);
  assert.equal(api.isUnstarted(key, monday), false);
});

test("data-href becomes href only after the start time", () => {
  const api = load();
  const link = { href: null, attrs: { "data-href": "quest-key-2026-12-13.pdf" }, getAttribute: (k) => (k === "data-href" ? "quest-key-2026-12-13.pdf" : null), setAttribute: (k, v) => { if (k === "href") link.href = v; }, removeAttribute: (k) => { if (k === "href") link.href = null; } };
  const key = el({ "data-starts": "2026-12-13T13:00:00-07:00", "data-expires": "2026-12-13" });
  key.hidden = true;
  key.querySelectorAll = (sel) => (sel.includes("data-href") ? [link] : []);
  const locked = el({ "data-start-fallback": "quest-key-2026-12-13" });
  api.hideExpired(fakeRoot([key], [], { "quest-key-2026-12-13": key }, [locked]), new Date("2026-12-13T12:00:00-07:00"));
  assert.equal(link.href, null);
  api.hideExpired(fakeRoot([key], [], { "quest-key-2026-12-13": key }, [locked]), new Date("2026-12-13T13:01:00-07:00"));
  assert.equal(link.href, "quest-key-2026-12-13.pdf");
});
