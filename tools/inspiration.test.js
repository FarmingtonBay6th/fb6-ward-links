// Daily inspiration: 2:00 AM America/Denver rotation and the content bank.
// Run: node --test tools/inspiration.test.js
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const ROOT = path.resolve(__dirname, "..");
const bank = JSON.parse(fs.readFileSync(path.join(ROOT, "data/inspiration.json"), "utf8"));

function load() {
  const context = {
    Date: Date,
    Intl: Intl,
    Math: Math,
    parseInt: parseInt,
    String: String,
    Object: Object,
  };
  context.globalThis = context;
  vm.runInNewContext(fs.readFileSync(path.join(ROOT, "inspiration/inspiration.js"), "utf8"), context, {
    filename: "inspiration/inspiration.js"
  });
  return context.Fb6Inspiration;
}

const api = load();

function pad(n) { return String(n).padStart(2, "0"); }

function denverWall(y, m, d, h, min, s) {
  const want = {
    year: String(y),
    month: pad(m),
    day: pad(d),
    hour: pad(h),
    minute: pad(min),
    second: pad(s)
  };
  const matches = [];
  for (const offset of [6, 7]) {
    const dt = new Date(Date.UTC(y, m - 1, d, h + offset, min, s));
    const got = {};
    new Intl.DateTimeFormat("en-US", {
      timeZone: "America/Denver",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
      hourCycle: "h23"
    }).formatToParts(dt).forEach(function (p) {
      if (want[p.type] != null) got[p.type] = p.value;
    });
    if (Object.keys(want).every(function (k) { return got[k] === want[k]; })) matches.push(dt);
  }
  assert.ok(matches.length, "no Denver instant for " + JSON.stringify(want));
  return matches;
}

test("the item changes at 2:00 AM Mountain Time, not at midnight", () => {
  const before = denverWall(2026, 11, 30, 1, 59, 59)[0];
  const atTwo = denverWall(2026, 11, 30, 2, 0, 0)[0];
  const hold = denverWall(2026, 12, 1, 1, 59, 59)[0];
  const next = denverWall(2026, 12, 1, 2, 0, 0)[0];
  assert.equal(api.inspirationDate(before), "2026-11-29");
  assert.equal(api.inspirationDate(atTwo), "2026-11-30");
  assert.equal(api.inspirationDate(hold), "2026-11-30");
  assert.equal(api.inspirationDate(next), "2026-12-01");
  assert.equal(api.pick(bank.items, before).date, "2026-11-29");
  assert.equal(api.pick(bank.items, atTwo).date, "2026-11-30");
  assert.notEqual(api.pick(bank.items, before).item.id, api.pick(bank.items, atTwo).item.id);
  assert.equal(api.pick(bank.items, atTwo).item.id, api.pick(bank.items, hold).item.id);
  assert.notEqual(api.pick(bank.items, hold).item.id, api.pick(bank.items, next).item.id);
});

test("summer Mountain Daylight Time uses the same 2:00 AM wall clock", () => {
  const before = denverWall(2026, 7, 15, 1, 59, 59)[0];
  const atTwo = denverWall(2026, 7, 15, 2, 0, 0)[0];
  assert.equal(api.inspirationDate(before), "2026-07-14");
  assert.equal(api.inspirationDate(atTwo), "2026-07-15");
  assert.equal(api.msUntilRollover(before), 1000);
  assert.equal(api.msUntilRollover(atTwo), 24 * 60 * 60 * 1000);
});

test("the spring-forward and fall-back mornings still follow the wall clock", () => {
  const beforeSpring = denverWall(2026, 3, 8, 1, 59, 59)[0];
  const afterSpring = new Date(Date.UTC(2026, 2, 8, 9, 0, 0));
  assert.equal(api.inspirationDate(beforeSpring), "2026-03-07");
  assert.equal(api.inspirationDate(afterSpring), "2026-03-08");

  const fallen = denverWall(2026, 11, 1, 1, 30, 0);
  assert.equal(fallen.length, 2);
  assert.equal(api.inspirationDate(fallen[0]), "2026-10-31");
  assert.equal(api.inspirationDate(fallen[1]), "2026-10-31");
  const atTwo = denverWall(2026, 11, 1, 2, 0, 0)[0];
  assert.equal(api.inspirationDate(atTwo), "2026-11-01");
});

function addDays(iso, n) {
  const p = iso.split("-");
  const d = new Date(Date.UTC(+p[0], +p[1] - 1, +p[2] + n));
  return d.getUTCFullYear() + "-" + pad(d.getUTCMonth() + 1) + "-" + pad(d.getUTCDate());
}

test("a calendar date string is that day's item, and the bank does not repeat inside its length", () => {
  const first = api.pick(bank.items, "2026-11-30");
  const next = api.pick(bank.items, "2026-12-01");
  const wrapped = api.pick(bank.items, addDays("2026-11-30", bank.items.length));
  assert.equal(first.date, "2026-11-30");
  assert.notEqual(first.item.id, next.item.id);
  assert.equal(wrapped.item.id, first.item.id);
  assert.equal(api.dayIndex("2026-12-01") - api.dayIndex("2026-11-30"), 1);
  assert.equal(api.dayIndex(addDays("2026-11-30", bank.items.length)) - api.dayIndex("2026-11-30"), bank.items.length);
  assert.ok(bank.items.length >= 120);
});

test("the bank is large, accurate enough to check, and linked to the Church site", () => {
  assert.ok(bank.items.length >= 120);
  const ids = new Set();
  const texts = new Set();
  let messages = 0;
  for (const item of bank.items) {
    assert.equal(ids.has(item.id), false, item.id);
    assert.equal(texts.has(item.text), false, item.attribution);
    ids.add(item.id);
    texts.add(item.text);
    assert.ok(item.text.length >= 20 && item.text.length <= 700, item.id);
    assert.match(item.url, /^https:\/\/www\.churchofjesuschrist\.org\/study\//);
    assert.equal(item.url.includes(" "), false, item.id);
    if (item.kind === "scripture") {
      assert.match(item.url, /\/scriptures\//);
      assert.match(item.attribution, /\d+:\d+/);
      assert.equal(item.source, "");
    } else {
      messages += 1;
      assert.equal(item.kind, "message");
      assert.match(item.url, /\/study\/(general-conference|ensign)\//);
      assert.match(item.attribution, /^[A-Z][a-z]+(?: [A-Z]\.)? [A-Z][a-z]+$/);
      assert.match(item.source, /\d{4}/);
    }
  }
  assert.ok(messages >= 8 && messages < bank.items.length / 8);
  assert.equal(bank.items.find((item) => item.id === "john-3-16").text,
    "For God so loved the world, that he gave his only begotten Son, that whosoever believeth in him should not perish, but have everlasting life.");
  assert.equal(bank.items.find((item) => item.id === "eyring-fear-not-2017").text,
    "He knows you; He loves you; He watches over you.");
  assert.match(bank.items.find((item) => item.id === "uchtdorf-love-2009").text,
    /God’s love encompasses us completely\.$/);
});

test("the home page button, inspiration page, and service worker are wired", () => {
  const home = fs.readFileSync(path.join(ROOT, "index.html"), "utf8");
  const btn = '<a class="inspire" href="inspiration/">I need some inspiration</a>';
  const at = home.indexOf(btn);
  assert.ok(at > home.indexOf("<!--/TS-->"));
  assert.equal(home.indexOf(btn, at + 1), -1);
  const page = fs.readFileSync(path.join(ROOT, "inspiration/index.html"), "utf8");
  assert.match(page, /This is not an official website of The Church of Jesus Christ of Latter-day Saints\./);
  assert.match(page, /src="\.\.\/nav\.js"/);
  assert.match(page, /src="\.\.\/usage\.js"/);
  assert.match(page, /2:00 AM Mountain Time/);
  const sw = fs.readFileSync(path.join(ROOT, "sw.js"), "utf8");
  const version = /const CACHE = "fb6-cover-v(\d+)"/.exec(sw);
  assert.ok(version && Number(version[1]) >= 12);
  assert.match(sw, /inspiration\/inspiration\.js/);
  assert.match(sw, /data\/inspiration\.json/);
});
