/* Add to Calendar helpers. Run: node --test tools/add-cal.test.js */
const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const cal = require("../add-cal.js");

describe("Add to Calendar", () => {
  const ev = {
    title: "Pre-Trek Fireside",
    details: "Stake youth fireside",
    location: "Eagle Shore Meetinghouse, 549 S 1525 W, Farmington",
    start: "2027-01-24T17:00:00-07:00",
    end: "2027-01-24T22:00:00-07:00"
  };

  it("writes a Denver-time .ics file with title, place, and details", () => {
    const text = cal.ics(ev);
    assert.match(text, /BEGIN:VCALENDAR/);
    assert.match(text, /TZID:America\/Denver/);
    assert.match(text, /DTSTART;TZID=America\/Denver:20270124T170000/);
    assert.match(text, /DTEND;TZID=America\/Denver:20270124T220000/);
    assert.match(text, /SUMMARY:Pre-Trek Fireside/);
    assert.match(text, /LOCATION:Eagle Shore Meetinghouse\\, 549 S 1525 W\\, Farmington/);
    assert.match(text, /DESCRIPTION:Stake youth fireside/);
  });

  it("builds a Google Calendar link in America/Denver", () => {
    const url = cal.googleUrl(ev);
    assert.match(url, /^https:\/\/calendar\.google\.com\/calendar\/render\?/);
    assert.match(url, /action=TEMPLATE/);
    assert.match(url, /ctz=America%2FDenver/);
    assert.match(url, /dates=20270124T170000%2F20270124T220000/);
    assert.match(url, /text=Pre-Trek/);
  });

  it("reads a dated when-line from an event card", () => {
    const parsed = cal.parseWhen("Sun, Jan 24 · 5:00 – 10:00 PM", 2027);
    assert.equal(parsed.month, 1);
    assert.equal(parsed.day, 24);
    assert.equal(parsed.hour, 17);
  });

  it("keeps Coming Up clock times from the event row", () => {
    const ev = cal.fromComing({
      title: "Quarterly Cleaning at Beth Jung’s",
      start: "2027-01-07T09:30",
      endDay: "2027-01-07",
      time: "9:30 – 10:30 AM"
    });
    const text = cal.ics(ev);
    assert.match(text, /DTSTART;TZID=America\/Denver:20270107T093000/);
    assert.match(text, /DTEND;TZID=America\/Denver:20270107T103000/);
  });
});
