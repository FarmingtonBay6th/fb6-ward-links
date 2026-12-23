/* Hub upgrade checks. Run: node --test tools/hub-upgrades.test.js */
const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const root = path.join(__dirname, "..");
const read = (rel) => fs.readFileSync(path.join(root, rel), "utf8");

describe("Hub upgrades", () => {
  it("keeps the required home labels and skips the blocked phrase", () => {
    const home = read("index.html");
    assert.match(home, /Meeting w\/ the Bishop/);
    assert.match(home, /Request a date\/time, appointment type, etc\./);
    assert.match(home, /Our Organizations/);
    assert.equal(home.toLowerCase().includes("fold of god"), false);
    assert.match(home, /rel="manifest"/);
    assert.match(home, /Add to Home Screen|Add This App to Your Home Screen/);
    const orgs = [...home.matchAll(/<a class="org[^"]*"[^>]*>[\s\S]*?<b>([^<]+)<\/b>/g)].map((m) => m[1]);
    assert.deepEqual(orgs.slice(0, 4), ["Relief Society", "Young Men", "Young Women", "Primary"]);
    assert.equal(orgs[6], "Bay 6 Disciples");
    assert.match(home, /https:\/\/farmingtonbay6th\.github\.io\/bay-6-disciples\//);
    assert.equal(home.includes("bay-6-disciples.apps.grok.bot"), false);
    assert.match(home, /#0B6E3D/);
    assert.match(home, /#D4AF37/);
  });

  it("puts Add to Calendar on Upcoming Events and Coming Up", () => {
    assert.match(read("events/index.html"), /add-cal\.js/);
    assert.match(read("index.html"), /add-cal\.js/);
    assert.match(read("index.html"), /Fb6Cal\.fromComing/);
  });

  it("makes This Sunday Little Disciples playable and keeps Hymns open", () => {
    const page = read("this-sunday/index.html");
    assert.match(page, /id="little-disciples"/);
    assert.match(page, /id="ld-play"/);
    assert.match(page, /little-disciples\.js/);
    assert.match(page, /https:\/\/farmingtonbay6th\.github\.io\/bay-6-disciples\//);
    assert.equal(page.includes("bay-6-disciples.apps.grok.bot"), false);
    assert.match(page, /Open Bay 6 Disciples/);
    assert.match(page, /<details open id="hymns">/);
    assert.equal(page.toLowerCase().includes("fold of god"), false);
  });

  it("puts the Hub back link on the calendar page", () => {
    const page = read("calendar/index.html");
    assert.match(page, /<a class="back" href="\.\.\/">‹ The Bay 6 Hub<\/a>/);
  });

  it("caches This Sunday in the service worker and ships install icons", () => {
    const sw = read("sw.js");
    const manifest = JSON.parse(read("manifest.webmanifest"));
    assert.match(sw, /this-sunday/);
    assert.match(sw, /networkFirst/);
    assert.equal(manifest.display, "standalone");
    assert.ok(manifest.icons.some((i) => i.sizes === "192x192"));
    assert.ok(manifest.icons.some((i) => i.sizes === "512x512"));
    assert.ok(fs.existsSync(path.join(root, "icons/cover-192.png")));
    assert.ok(fs.existsSync(path.join(root, "icons/cover-512.png")));
  });

  it("adds a missionary map without inventing emails or homecoming dates", () => {
    const page = read("missionaries/index.html");
    const map = read("missionaries/map.js");
    assert.match(page, /id="mission-map"/);
    assert.match(page, /Homecoming countdowns/);
    assert.match(page, /map\.js/);
    assert.match(map, /place-chip/);
    assert.match(map, /Homecoming dates are not listed on the Hub yet/);
    assert.equal(/[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}/i.test(map), false);
    assert.match(page, /Bo Barber/);
    assert.match(page, /Honduras, Comayagüela/);
  });
});
