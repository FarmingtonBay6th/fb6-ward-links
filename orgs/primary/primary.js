/* Farmington Bay 6th Ward · Primary Hub Newsletter Replacement
   Auto-updates by America/Denver date:
   - Hero month pill
   - This Month's Goal (data/primary-monthly-goals.json)
   - Valiant & Primary Activities (data/calendar.json, future events only)
   - Come, Follow Me for Kids (data/come-follow-me.json, current Mon–Sun week)
   - Songs We're Learning (data/primary-songs.json, current month)
   - Temple & Family History for Kids (data/primary-tfh.json + data/fh-challenges.json)
   - Happy Birthday This Month (data/primary-birthdays.json)
   - Web Share API + copy-link fallback for parent emails */
(function () {
  var TZ = "America/Denver";
  var MONTHS = ["January","February","March","April","May","June","July","August","September","October","November","December"];
  var SHORT_MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
  var SHARE_URL = "https://farmingtonbay6th.github.io/fb6-ward-links/primary/";

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function denverParts() {
    var parts = new Intl.DateTimeFormat("en-US", {
      timeZone: TZ, year: "numeric", month: "2-digit", day: "2-digit"
    }).formatToParts(new Date());
    var out = { year: "", month: "", day: "" };
    parts.forEach(function (p) {
      if (p.type === "year") out.year = p.value;
      if (p.type === "month") out.month = p.value;
      if (p.type === "day") out.day = p.value;
    });
    out.ymd = out.year + "-" + out.month + "-" + out.day;
    out.monthNum = Number(out.month);
    out.monthName = MONTHS[out.monthNum - 1] || "";
    return out;
  }

  function fetchJson(path) {
    return fetch(path, { cache: "no-cache" }).then(function (r) {
      if (!r.ok) throw new Error("HTTP " + r.status);
      return r.json();
    });
  }

  /* 0. Hero Month Pill */
  function renderHero() {
    var p = denverParts();
    var el = document.getElementById("hero-month-pill");
    if (el && p.monthName && p.year) {
      el.textContent = p.monthName + " " + p.year + " · Parent & Family Guide";
    }
  }

  /* 1. This Month's Goal */
  var goalsData = null;
  function renderGoals() {
    var card = document.getElementById("this-months-goal");
    if (!card || !goalsData) return;
    var p = denverParts();
    var y = goalsData.years && goalsData.years[p.year];
    var entry = y && y.months && y.months[p.month];
    if (!entry) { card.hidden = true; return; }

    var pillarEl = document.getElementById("goal-pillar");
    if (pillarEl) {
      pillarEl.textContent = entry.pillar
        ? "2027 Pillar: " + entry.pillar
        : "2027 Fast-Sunday Theme";
    }
    document.getElementById("goal-month").textContent =
      p.monthName + " " + p.year + (entry.section ? " · " + entry.section : "");
    document.getElementById("goal-theme").textContent = entry.theme;
    document.getElementById("goal-question").textContent = entry.talkAbout;
    document.getElementById("goal-parent").textContent =
      y.parentInvitation || goalsData.parentInvitation || "Parents, help children ages 8–11 set a goal to follow Jesus this month.";

    var ideaEl = document.getElementById("goal-family-idea");
    if (ideaEl) {
      if (entry.familyIdea) {
        ideaEl.innerHTML = "<strong>Try this at home:</strong> " + esc(entry.familyIdea);
        ideaEl.hidden = false;
      } else {
        ideaEl.hidden = true;
      }
    }

    var friendLink = document.getElementById("goal-friend-link");
    var friendLabel = document.getElementById("goal-friend-label");
    if (friendLink && entry.friendUrl && /^https:\/\//.test(entry.friendUrl)) {
      friendLink.href = entry.friendUrl;
      if (friendLabel) friendLabel.textContent = entry.friendLabel || "Open Friend magazine resources";
      friendLink.hidden = false;
    } else if (friendLink) {
      friendLink.hidden = true;
    }

    var kidsGuide = document.getElementById("goal-kids-guide");
    if (kidsGuide && y.kidsGuide && /^https:\/\//.test(y.kidsGuide.url || "")) {
      kidsGuide.href = y.kidsGuide.url;
      kidsGuide.hidden = false;
    } else if (kidsGuide) {
      kidsGuide.hidden = true;
    }

    var resLink = document.getElementById("goal-resource");
    var resLabel = document.getElementById("goal-resource-label");
    if (resLink && y.resource && /^https:\/\//.test(y.resource.url || "")) {
      resLink.href = y.resource.url;
      if (resLabel) resLabel.textContent = y.resource.label || "See the Church’s guide for parents and teachers";
      resLink.hidden = false;
    } else if (resLink) {
      resLink.hidden = true;
    }

    var yearPeek = document.getElementById("goal-year-peek");
    var yearList = document.getElementById("goal-year-list");
    if (yearPeek && yearList && y.months) {
      var items = [];
      for (var i = 1; i <= 12; i++) {
        var mm = String(i).padStart(2, "0");
        var mEntry = y.months[mm];
        if (!mEntry) continue;
        items.push(
          '<li class="' + (mm === p.month ? "is-now" : "") + '">' +
            "<strong>" + esc(MONTHS[i - 1]) + ":</strong> " + esc(mEntry.theme) +
            (mm === p.month ? " <span>(This month)</span>" : "") +
          "</li>"
        );
      }
      yearList.innerHTML = items.join("");
      yearPeek.hidden = !items.length;
    }
    card.hidden = false;
  }

  /* 2. Valiant & Primary Activities (from data/calendar.json) */
  var calData = null;
  function renderActivities() {
    var box = document.getElementById("valiant-activities-list");
    var emptyEl = document.getElementById("empty");
    var moreEl = document.getElementById("more");
    if (!box || !calData) return;

    var now = Date.now();
    var p = denverParts();
    // Rolling 75-day window so parents see ~2.5 months ahead without getting overwhelmed
    var baseDate = new Date(Date.UTC(Number(p.year), Number(p.month) - 1, Number(p.day), 12));
    var endWin = new Date(baseDate.getTime() + 75 * 86400000).toISOString().slice(0, 10);

    var events = (calData.events || []).filter(function (e) {
      if (!e || !e.start || !e.title) return false;
      var isPrimary = e.calendar === "Primary" || /\b(primary|valiant)\b/i.test(e.title);
      if (!isPrimary) return false;
      var endMs = Date.parse(e.end || e.start);
      if (isNaN(endMs) || endMs < now) return false;
      var startYmd = new Intl.DateTimeFormat("en-CA", {
        timeZone: TZ, year: "numeric", month: "2-digit", day: "2-digit"
      }).format(new Date(e.start));
      return startYmd <= endWin;
    }).sort(function (a, b) { return a.start < b.start ? -1 : 1; });

    // Also hide any static .ev items whose end is in the past
    var staticCount = 0;
    document.querySelectorAll("#valiant-activities > .ev").forEach(function (el) {
      var d = Date.parse(el.dataset.end);
      if (d && d < now) el.hidden = true;
      else staticCount++;
    });

    if (!events.length && !staticCount) {
      box.innerHTML = "";
      if (emptyEl) emptyEl.hidden = false;
      if (moreEl) moreEl.hidden = true;
      return;
    }

    if (emptyEl) emptyEl.hidden = true;
    if (moreEl) moreEl.hidden = false;

    function fmtClock(iso) {
      return new Intl.DateTimeFormat("en-US", { timeZone: TZ, hour: "numeric", minute: "2-digit" }).format(new Date(iso));
    }

    box.innerHTML = events.slice(0, 8).map(function (e) {
      var dt = new Date(e.start);
      var mo = new Intl.DateTimeFormat("en-US", { timeZone: TZ, month: "short" }).format(dt);
      var dy = new Intl.DateTimeFormat("en-US", { timeZone: TZ, day: "numeric" }).format(dt);
      var wk = new Intl.DateTimeFormat("en-US", { timeZone: TZ, weekday: "short" }).format(dt);
      var timeStr = e.allDay ? "All day" : (fmtClock(e.start) + (e.end && e.end > e.start ? " – " + fmtClock(e.end) : ""));
      var isValiant = /valiant/i.test(e.title);
      var cleanTitle = e.title.replace(/^6th Ward\s+/i, "");
      var place = (e.location || "").replace(/,\s*549 S 1525 W,\s*Farmington/i, "");
      return (
        '<article class="ev">' +
          '<div class="ev-date" aria-hidden="true"><span class="mo">' + esc(mo) + '</span><span class="dy">' + esc(dy) + '</span><span class="wk">' + esc(wk) + '</span></div>' +
          '<div class="evtx">' +
            '<b>' + esc(cleanTitle) + '</b>' +
            '<span class="ev-tag ' + (isValiant ? "" : "all") + '">' + (isValiant ? "Valiant · Ages 8–11" : "Primary") + '</span>' +
            '<p class="when">' + esc(wk + ", " + mo + " " + dy + " · " + timeStr) + '</p>' +
            (place ? '<p class="where">' + esc(place) + '</p>' : "") +
          '</div>' +
        '</article>'
      );
    }).join("");
  }

  /* 3. Come, Follow Me for Kids */
  var cfmData = null;
  function formatCfmDates(week) {
    var s = week.start.split("-").map(Number), e = week.end.split("-").map(Number);
    var start = new Date(Date.UTC(s[0], s[1] - 1, s[2]));
    var end = new Date(Date.UTC(e[0], e[1] - 1, e[2]));
    var opts = { timeZone: "UTC", month: "long", day: "numeric" };
    if (s[0] === e[0] && s[1] === e[1]) {
      return start.toLocaleDateString("en-US", { timeZone: "UTC", month: "long" }) + " " + s[2] + "–" + e[2];
    }
    var left = start.toLocaleDateString("en-US", opts);
    var right = end.toLocaleDateString("en-US", opts);
    if (s[0] !== e[0]) right += ", " + e[0];
    return left + "–" + right;
  }
  function renderCfm() {
    var card = document.getElementById("cfm-week-card");
    if (!card || !cfmData) return;
    var p = denverParts();
    var found = (cfmData.weeks || []).filter(function (w) {
      return w && w.start && w.end && w.start <= p.ymd && p.ymd <= w.end;
    }).sort(function (a, b) { return a.start < b.start ? -1 : 1; });
    var week = found.length ? found[found.length - 1] : null;
    if (!week) { card.hidden = true; return; }

    document.getElementById("cfm-dates").textContent = "This Week · " + formatCfmDates(week);
    var t = String(week.title || "").trim();
    document.getElementById("cfm-title").textContent = /^["“']/.test(t) ? t : "“" + t + "”";
    document.getElementById("cfm-scriptures").textContent = week.scriptures || "";
    var sumEl = document.getElementById("cfm-summary");
    if (sumEl) {
      if (week.summary) { sumEl.textContent = week.summary; sumEl.hidden = false; }
      else { sumEl.hidden = true; }
    }
    var linkEl = document.getElementById("cfm-week-link");
    if (linkEl && week.url && /^https:\/\//.test(week.url)) {
      linkEl.href = week.url;
    }
    card.hidden = false;
  }

  /* 4. Songs We're Learning */
  var songsData = null;
  function renderSongs() {
    var listEl = document.getElementById("songs-list");
    var badgeEl = document.getElementById("songs-badge");
    var noteEl = document.getElementById("songs-source-note");
    if (!listEl || !songsData) return;

    var p = denverParts();
    var y = songsData.years && songsData.years[p.year];
    var monthSongs = y && y.months && y.months[p.month];

    if (badgeEl) {
      badgeEl.textContent = p.monthName + " " + p.year + " Singing Time";
    }

    if (!monthSongs || !monthSongs.length) {
      listEl.innerHTML = '<p class="empty">Songs for ' + esc(p.monthName) + ' are coming soon from the Primary presidency.</p>';
    } else {
      listEl.innerHTML = monthSongs.map(function (s) {
        var href = (s.url && /^https:\/\//.test(s.url)) ? s.url : "https://www.churchofjesuschrist.org/study/manual/childrens-songbook?lang=eng";
        return (
          '<a class="song-item" href="' + esc(href) + '" rel="noopener" data-usage-id="primary:song-listen">' +
            '<div class="song-note-icon" aria-hidden="true">♪</div>' +
            '<div class="song-meta"><b>' + esc(s.title) + '</b><span>' + esc(s.source || "") + '</span></div>' +
            '<span class="song-go">Listen ›</span>' +
          '</a>'
        );
      }).join("");
    }

    if (noteEl) {
      if (songsData.wardCustomized) {
        noteEl.textContent = "Updated by the Farmington Bay 6th Ward Primary presidency & music leaders.";
      } else {
        noteEl.textContent = "Showing the official 2027 Come, Follow Me suggested Primary songs (Appendix C). Our Primary presidency can customize any month’s songs anytime.";
      }
    }

    var peek = document.getElementById("songs-year-peek");
    var yearList = document.getElementById("songs-year-list");
    if (peek && yearList && y && y.months) {
      var rows = [];
      for (var i = 1; i <= 12; i++) {
        var mm = String(i).padStart(2, "0");
        var arr = y.months[mm];
        if (!arr || !arr.length) continue;
        rows.push(
          '<li class="' + (mm === p.month ? "is-now" : "") + '">' +
            "<strong>" + esc(MONTHS[i - 1]) + ":</strong> " +
            arr.map(function (s) { return esc(s.title); }).join(" · ") +
          "</li>"
        );
      }
      yearList.innerHTML = rows.join("");
      peek.hidden = !rows.length;
    }
  }

  /* 5. Temple & Family History for Kids */
  var tfhData = null;
  var fhQuestData = null;
  function renderTfh() {
    var goalEl = document.getElementById("tfh-ward-goal");
    var questEl = document.getElementById("tfh-quest-kids");
    var resEl = document.getElementById("tfh-resources");
    if (!tfhData) return;

    if (goalEl) {
      var wg = tfhData.wardGoal;
      if (wg && wg.active && wg.title) {
        goalEl.innerHTML =
          '<div class="q-kicker">Farmington Bay 6th Ward Primary Goal</div>' +
          '<h3>' + esc(wg.title) + '</h3>' +
          (wg.description ? '<p class="note" style="margin:0 0 6px">' + esc(wg.description) + '</p>' : "") +
          (wg.progressNote ? '<p class="small-note" style="margin:0">' + esc(wg.progressNote) + '</p>' : "");
        goalEl.hidden = false;
      } else {
        goalEl.hidden = true;
      }
    }

    if (questEl && tfhData.useWardQuestKids && fhQuestData) {
      var p = denverParts();
      var key = p.year + "-" + p.month;
      var ch = (fhQuestData.challenges || []).find(function (c) { return c && c.id === key; });
      if (ch && ch.kids) {
        var stepsHtml = (ch.kids.steps || []).map(function (st) { return "<li>" + esc(st) + "</li>"; }).join("");
        var printHref = ch.print ? "../temple-and-family-history/quest/" + ch.print.replace(/^\/+/, "") : "";
        questEl.innerHTML =
          '<div class="q-kicker">' + esc(p.monthName + " " + p.year) + ' · Kids’ Family History Quest</div>' +
          '<h3>' + esc(ch.kids.title) + '</h3>' +
          (stepsHtml ? '<ul class="tfh-steps">' + stepsHtml + '</ul>' : "") +
          '<div class="btn-row">' +
            '<a class="btn" href="../temple-and-family-history/quest/" data-usage-id="primary:tfh-open-quest">Open Ward Quest ›</a>' +
            (printHref ? '<a class="btn alt" href="' + esc(printHref) + '" data-usage-id="primary:tfh-print-sheet">Printable Sheet ›</a>' : "") +
          '</div>';
        questEl.hidden = false;
      } else {
        questEl.hidden = true;
      }
    }

    if (resEl && tfhData.resources) {
      resEl.innerHTML = tfhData.resources.map(function (r) {
        var rel = r.internal ? "" : ' rel="noopener"';
        return (
          '<a class="res" href="' + esc(r.url) + '"' + rel + ' data-usage-id="' + esc(r.usageId || "primary:tfh-resource") + '">' +
            '<span><strong>' + esc(r.label) + '</strong>' +
            (r.description ? '<small>' + esc(r.description) + '</small>' : "") + '</span>' +
            '<span class="chev">›</span>' +
          '</a>'
        );
      }).join("");
    }
  }

  /* 6. Birthdays This Month */
  var bdData = null;
  function renderBirthdays() {
    var list = document.getElementById("bdlist");
    var note = document.getElementById("bdnote");
    var sec = document.getElementById("birthdays");
    if (!list || !bdData) return;
    var p = denverParts();
    var m = p.monthNum;
    var matches = bdData.filter(function (b) { return b.month === m; }).sort(function (x, y) { return x.day - y.day; });
    list.innerHTML = "";
    if (!matches.length) {
      if (note) note.textContent = "No Primary birthdays in " + p.monthName + ".";
      return;
    }
    if (note) note.textContent = "Celebrating our " + p.monthName + " Primary birthdays 🎉";
    matches.forEach(function (b) {
      var li = document.createElement("li");
      li.innerHTML = "<b>" + esc(b.name) + "</b><span>" + esc(SHORT_MONTHS[m - 1] + " " + b.day) + "</span>";
      list.appendChild(li);
    });
    if (sec) sec.hidden = false;
  }

  /* 7. Share Button (Web Share API + clipboard fallback) */
  function setupShare() {
    document.querySelectorAll("[data-share-page]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var toastId = btn.closest("header") ? "share-toast-hero" : "share-toast-presidency";
        var toast = document.getElementById(toastId);
        function showToast(msg) {
          if (!toast) return;
          toast.textContent = msg;
          setTimeout(function () { if (toast.textContent === msg) toast.textContent = ""; }, 4000);
        }
        var payload = {
          title: "Farmington Bay 6th Ward · Primary",
          text: "Here’s our ward Primary page with this month’s goal, Valiant activities, Come, Follow Me, songs, and Articles of Faith games:",
          url: SHARE_URL
        };
        if (navigator.share) {
          navigator.share(payload).then(function () {
            showToast("Shared!");
          }).catch(function () {});
        } else if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(SHARE_URL).then(function () {
            showToast("Link copied! Ready to paste in parent emails or texts.");
          }).catch(function () {
            showToast("Copy link: " + SHARE_URL);
          });
        } else {
          showToast("Copy link: " + SHARE_URL);
        }
      });
    });
  }

  /* 8. Jump Bar Active Pill Highlighting */
  function setupJumpBar() {
    var links = [].slice.call(document.querySelectorAll("#jump-bar a[data-jump]"));
    if (!links.length) return;
    links.forEach(function (a) {
      a.addEventListener("click", function () {
        links.forEach(function (l) { l.classList.toggle("active", l === a); });
      });
    });
    if ("IntersectionObserver" in window) {
      var obs = new IntersectionObserver(function (entries) {
        entries.forEach(function (en) {
          if (en.isIntersecting) {
            var id = en.target.id;
            links.forEach(function (l) { l.classList.toggle("active", l.getAttribute("data-jump") === id); });
          }
        });
      }, { rootMargin: "-25% 0px -65% 0px" });
      links.forEach(function (a) {
        var sec = document.getElementById(a.getAttribute("data-jump"));
        if (sec) obs.observe(sec);
      });
    }
  }

  function renderAll() {
    renderHero();
    renderGoals();
    renderActivities();
    renderCfm();
    renderSongs();
    renderTfh();
    renderBirthdays();
  }

  renderHero();
  setupShare();
  setupJumpBar();

  fetchJson("../../data/primary-monthly-goals.json").then(function (d) { goalsData = d; renderGoals(); }).catch(function () {
    var c = document.getElementById("this-months-goal"); if (c) c.hidden = true;
  });
  fetchJson("../../data/calendar.json").then(function (d) { calData = d; renderActivities(); }).catch(function () {});
  fetchJson("../../data/come-follow-me.json").then(function (d) { cfmData = d; renderCfm(); }).catch(function () {});
  fetchJson("../../data/primary-songs.json").then(function (d) { songsData = d; renderSongs(); }).catch(function () {});
  Promise.all([
    fetchJson("../../data/primary-tfh.json").catch(function () { return null; }),
    fetchJson("../../data/fh-challenges.json").catch(function () { return null; })
  ]).then(function (res) {
    tfhData = res[0];
    fhQuestData = res[1];
    renderTfh();
  });
  fetchJson("../../data/primary-birthdays.json").then(function (d) { bdData = d; renderBirthdays(); }).catch(function () {
    var s = document.getElementById("birthdays"); if (s) s.hidden = true;
  });

  window.addEventListener("pageshow", renderAll);
  window.addEventListener("focus", renderAll);
  document.addEventListener("visibilitychange", function () { if (!document.hidden) renderAll(); });
  setInterval(renderAll, 60000);
})();
