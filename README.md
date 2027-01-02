# Bay 6 Hub · Farmington Bay 6th Ward

Private ward link hub (GitHub Pages). This is not an official website of The Church of Jesus Christ of Latter-day Saints.

## Hub Usage Counter

`usage.js` is on every Hub page (except the unlisted private page). It sends one anonymous event per page view and per link tap to a private Google Sheet: the event type (view or click), a link id, the page path, and a timestamp. It never sends names, phone numbers, cookies, IP addresses, or device details. Query strings and `#` fragments are dropped, `tel:`/`sms:`/`mailto:` links are counted by type and page only, and long document ids in outside links become `~`. It only runs on farmingtonbay6th.github.io, so local previews are not counted.

- **Backend:** `tools/apps-script/hub-usage/` (Apps Script web app, Execute as Me, Anyone). The counts-only summary needs a private key that is not in this repo.
- **Known links:** `data/usage-links.json` lists every link written into the pages, keyed by the same id usage.js sends. The Section Updates workflow rebuilds it on every push (`python3 tools/build_usage_links.py`).
- **Tests:** `node --test tools/usage.test.js`
- New HTML pages: add `<script src="…/usage.js" defer></script>` right after the `nav.js` tag. The tag is ignored by the unread-dot hash.

## Young Women Chat

Kid-safe chat that replaces the YW GroupMe. Channels: **Main**, **Gatherers**, **Messengers**, and **Builders**.

- **Path:** [`orgs/young-women/chat/`](orgs/young-women/chat/)
- **After merge (Pages):** https://farmingtonbay6th.github.io/fb6-ward-links/orgs/young-women/chat/
- **Demo Mode:** ships with local mock data (`localStorage`); no backend required. Look for the Demo Mode banner.
- **Sign-Ups:** Door Greeting and Lessons inside the chat, stored by the private Google script. The public class list does not grant access. See the chat README.
- **Safety:** invite-only ward list → parent/guardian approval → youth opt-in → two-deep adult presence; report on every message; YW presidency moderators; no ads, no public discovery, no youth-to-youth DMs.

Full setup, go-live (Firebase / Supabase placeholders), and presidency moderation steps: [`orgs/young-women/chat/README.md`](orgs/young-women/chat/README.md).

## Bay 6 Calendar

The no-login [Bay 6 Calendar](calendar/) is a public mirror of the official Church ward calendar. A GitHub Action (`calendar.yml`) copies public events twice a day (about 6:23 AM and 6:23 PM Mountain Standard Time) from Elders Quorum, Farmington 6th Ward Activities, Farmington 6th Ward Meetings, Farmington 6th Ward, Primary, Relief Society, Young Men, Young Women, plus Stake Activities and Churchwide Events. Stake Meetings stay off. Private items like interviews are never copied. Each group has its own subscribable feed.

## Young Men Activity Calendar

The Young Men page reads [`data/ym-activities.json`](data/ym-activities.json). It lists upcoming activities from today forward, grouped by week, with an All / Deacons / Teachers / Priests filter. Combined nights are stored once. The same file is part of the Young Men unread-dot hash, and `tools/build_calendar.py` copies upcoming rows onto the Bay 6 Calendar (Young Men) so This Week stays in step.

Mutual with no time is Wednesday at 7:00 PM. A home is stored as “Member Home (details from leaders)”. Do not add youth names, the Coordinators column, phone numbers, or street addresses.

To refresh from the leaders' sheet (tab **YM Activities Calendar 2026**):

1. Export that tab as CSV or text.
2. Run `python3 tools/ym_activities.py path/to/export.txt`
3. Read the printed corrections. Priests dates stay on the day written in their column. A Teachers date typed 2026 beside the same month and day in 2027 is corrected to 2027.
4. Commit `data/ym-activities.json` and `orgs/young-men/activities.ics`.

Hand edits: change the JSON, then run `python3 tools/ym_activities.py --ics` so the downloadable calendar matches. The next Church calendar sync keeps the sheet events because `build_calendar.py` merges this file.

## This Sunday and dated downloads

`expire.js` hides dated items after they expire in America/Denver (`data-expires="YYYY-MM-DD"` stays visible through that day; `data-end` hides at a timestamp). It can also keep an item hidden until an unlock time with `data-starts` (ISO datetime). A `data-start-fallback` message is shown until then; a `data-expire-fallback` message is shown after expiry.

When a week’s program data has `kids_quest_maze`, `tools/build_this_sunday.py` puts The Christmas Quest answer key at the bottom of the This Sunday page. The key stays locked until 1:00 PM Mountain Time that Sunday (after sacrament meeting); starting Sunday, January 3, 2027, when church moves to 9:00–11:00 AM, it unlocks at 11:00 AM Mountain Time (after church), then expires with the rest of that week’s items on Monday morning. Taps are counted as `quest-key:YYYY-MM-DD`. Pass the final answer-key PDF with `--quest-key`; the weekly program build should do this automatically. Until that PDF is published, the page shows a friendly “unlocks after sacrament meeting” note and no file link.

GitHub Pages cannot keep a public file secret. The on-page link is stored as `data-href` and is only copied to `href` after the unlock time, but anyone who already knows the file URL can still fetch it. Do not publish a quest-key PDF until the final program for that week is built.

Tests: `node --test tools/expire.test.js` and `python3 tools/test_build_this_sunday.py`.

## Add to Calendar, install, and kids play

Upcoming Events and Home Coming Up can add a dated event to Apple, Outlook, or Google Calendar. Times are America/Denver. The Hub can be added to a phone home screen; `sw.js` keeps Home and This Sunday available when chapel Wi-Fi drops. Little Disciples on This Sunday is playable on a phone. Christmas Quest answer keys still unlock after church on Sunday (1:00 PM Mountain Time; 11:00 AM Mountain Time from January 3, 2027).

Our Missionaries Serving Worldwide shows a map from the public mission places already on that page. Homecoming countdowns appear only when a public return date is listed.

## Temple and Family History: This Month

Edit [`data/temple-monthly.json`](data/temple-monthly.json) each month: set `month` to `YYYY-MM` (for example, `2027-02`) and replace the four `items`, each with a `title` and `text`. An item can also have a `link` with a `label` and an `https` `url`. Commit and push the file to main; no build is needed. The block hides automatically after the last day of that month in Mountain Time, and new monthly items appear as soon as they are published.

## Primary monthly goals

[data/primary-monthly-goals.json](data/primary-monthly-goals.json) is shared by the Primary page and the printed sacrament program builder (/workspace/sacrament/program-4page/build_program_4page.py). The Hub switches automatically at the start of each month in America/Denver. The printed program uses the Sunday of that program. To add another year, add a years entry such as "2028" with months "01" through "12", then commit and push. The program builder reads /workspace/primary-2027/hub/data/primary-monthly-goals.json, falling back to the published Hub file if that local file is unavailable.
