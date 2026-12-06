// expire.js: hide dated downloads after their Sunday or event end. Run: node --test tools/expire.test.js
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const ROOT = path.resolve(__dirname, "..");
const SRC = fs.readFileSync(path.join(ROOT, "expire.js"), "utf8");

function load() {
  const ctx = { module: { exports: {} }, Date, Intl, URL, document: undefined, globalThis: {} };
  // expire.js checks typeof module and document
  vm.runInNewContext(SRC, { module: ctx.module, exports: ctx.module.exports, Date, Intl, URL, document: undefined, globalThis: { Date, Intl } });
  return ctx.module.exports;
}

function fakeRoot(nodes, fallbacks, byId) {
  return {
    querySelectorAll: (sel) => {
      if (sel.includes("data-expire-fallback")) return fallbacks;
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
