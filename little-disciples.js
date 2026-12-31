/* Playable Little Disciples on This Sunday. Matching, word search, and checkpoint
   questions work on a phone. Christmas Quest answer keys stay hidden until
   1:00 PM America/Denver on that Sunday (11:00 AM, after church, from January 3, 2027). */
(function () {
  var mount = document.getElementById("ld-play");
  if (!mount) return;

  function denverToday() {
    return new Intl.DateTimeFormat("en-CA", { timeZone: "America/Denver", year: "numeric", month: "2-digit", day: "2-digit" }).format(new Date());
  }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function pickWeek(weeks, pageDate) {
    var today = denverToday();
    var want = pageDate || today;
    var exact = weeks.filter(function (w) { return w.date === want; })[0];
    if (exact) return exact;
    var past = weeks.filter(function (w) { return w.date <= today; }).sort(function (a, b) { return a.date < b.date ? 1 : -1; });
    if (past[0]) return past[0];
    return weeks.slice().sort(function (a, b) { return a.date < b.date ? -1 : 1; })[0] || null;
  }
  function unlockLabel(week) {
    // Show the unlock time stored for that week; fall back to the schedule for its date.
    var t = week && week.unlock ? new Date(week.unlock) : null;
    if (t && !isNaN(t.getTime())) {
      return t.toLocaleTimeString("en-US", { timeZone: "America/Denver", hour: "numeric", minute: "2-digit" });
    }
    return week && week.date >= "2027-01-03" ? "11:00 AM" : "1:00 PM";
  }

  function unlocked(week) {
    if (!week || !week.unlock) return true;
    return Date.now() >= Date.parse(week.unlock);
  }

  function renderMatch(week) {
    var rights = week.pairs.map(function (p) { return p.right; });
    var html = '<p class="ld-prompt">' + esc(week.prompt) + "</p><div class=\"ld-match\">";
    html += '<div class="ld-col">' + week.pairs.map(function (p, i) {
      return '<button type="button" class="ld-chip" data-side="left" data-i="' + i + '">' + esc(p.left) + "</button>";
    }).join("") + "</div>";
    html += '<div class="ld-col">' + rights.map(function (r, i) {
      return '<button type="button" class="ld-chip" data-side="right" data-i="' + i + '">' + esc(r) + "</button>";
    }).join("") + '</div></div><p class="ld-status" id="ld-status">Tap a word on the left, then its match.</p>';
    mount.innerHTML = html;
    var picked = null, done = 0;
    mount.onclick = function (e) {
      var btn = e.target.closest(".ld-chip");
      if (!btn || btn.classList.contains("ok")) return;
      if (btn.dataset.side === "left") {
        mount.querySelectorAll('.ld-chip[data-side="left"]').forEach(function (b) { b.classList.remove("on"); });
        btn.classList.add("on");
        picked = +btn.dataset.i;
        return;
      }
      if (picked == null) return;
      var left = week.pairs[picked];
      var right = rights[+btn.dataset.i];
      var status = document.getElementById("ld-status");
      if (left.right === right) {
        btn.classList.add("ok");
        var leftBtn = mount.querySelector('.ld-chip[data-side="left"][data-i="' + picked + '"]');
        if (leftBtn) { leftBtn.classList.add("ok"); leftBtn.classList.remove("on"); }
        done += 1;
        picked = null;
        status.textContent = done === week.pairs.length ? "You matched them all. Jesus Christ is born." : "Yes. Try the next one.";
      } else {
        status.textContent = "Not that one. Try again.";
      }
    };
  }

  function renderSearch(week) {
    var found = {};
    var html = '<p class="ld-prompt">' + esc(week.prompt) + '</p><div class="ld-words">';
    html += week.words.map(function (w) {
      return '<button type="button" class="ld-chip" data-word="' + esc(w) + '">' + esc(w) + "</button>";
    }).join("") + '</div><div class="ld-grid" style="grid-template-columns:repeat(' + week.grid[0].length + ',1fr)">';
    week.grid.forEach(function (row, r) {
      row.split("").forEach(function (ch, c) {
        html += '<button type="button" class="ld-cell" data-r="' + r + '" data-c="' + c + '">' + esc(ch) + "</button>";
      });
    });
    html += '</div><p class="ld-status" id="ld-status">Pick a word, then tap its letters.</p>';
    mount.innerHTML = html;
    var current = week.words[0];
    var first = mount.querySelector(".ld-chip");
    if (first) first.classList.add("on");
    mount.onclick = function (e) {
      var chip = e.target.closest(".ld-chip");
      if (chip) {
        current = chip.getAttribute("data-word");
        mount.querySelectorAll(".ld-chip").forEach(function (b) { b.classList.toggle("on", b === chip); });
        return;
      }
      var cell = e.target.closest(".ld-cell");
      if (!cell || !current) return;
      cell.classList.toggle("mark");
      var marked = [].map.call(mount.querySelectorAll(".ld-cell.mark"), function (n) { return n.textContent; }).join("");
      if (marked.indexOf(current) !== -1) {
        found[current] = true;
        var chipBtn = mount.querySelector('.ld-chip[data-word="' + current + '"]');
        if (chipBtn) chipBtn.classList.add("ok");
        mount.querySelectorAll(".ld-cell.mark").forEach(function (n) { n.classList.remove("mark"); n.classList.add("ok"); });
      }
      var n = Object.keys(found).length;
      document.getElementById("ld-status").textContent = n === week.words.length
        ? "You found every word."
        : "Keep looking. " + n + " of " + week.words.length + " found.";
    };
  }

  function renderCheckpoints(week) {
    var html = '<p class="ld-prompt">' + esc(week.prompt) + "</p>";
    week.questions.forEach(function (q, i) {
      html += '<div class="ld-q"><b>' + (i + 1) + ". " + esc(q.q) + "</b>";
      q.choices.forEach(function (c, j) {
        html += '<button type="button" class="ld-chip" data-q="' + i + '" data-j="' + j + '">' + esc(c) + "</button>";
      });
      html += "</div>";
    });
    html += '<p class="ld-status" id="ld-status">Tap the answer you think is right.</p>';
    if (week.unlock) {
      html += '<div class="ld-key" id="ld-key"></div>';
    }
    mount.innerHTML = html;
    var score = {};
    mount.onclick = function (e) {
      var btn = e.target.closest(".ld-chip");
      if (!btn) return;
      var qi = +btn.dataset.q, j = +btn.dataset.j;
      var q = week.questions[qi];
      mount.querySelectorAll('.ld-chip[data-q="' + qi + '"]').forEach(function (b) { b.classList.remove("on", "ok", "no"); });
      if (j === q.answer) { btn.classList.add("ok"); score[qi] = true; }
      else { btn.classList.add("no"); score[qi] = false; }
      var right = Object.keys(score).filter(function (k) { return score[k]; }).length;
      document.getElementById("ld-status").textContent = right + " of " + week.questions.length + " checkpoints.";
    };
    paintKey(week);
  }

  function paintKey(week) {
    var box = document.getElementById("ld-key");
    if (!box || !week.unlock) return;
    if (!unlocked(week)) {
      box.innerHTML = '<div class="quest-key locked"><span class="xw-k">' + esc(week.title) +
        "</span><b>Answer key unlocks after sacrament meeting</b><small>Come back after " + unlockLabel(week) + " to check your path. The answer is not available until then.</small></div>";
      return;
    }
    box.innerHTML = '<div class="quest-key"><span class="xw-k">' + esc(week.title) +
      "</span><b>Answer key</b><small>" + week.questions.map(function (q, i) {
        return (i + 1) + ". " + esc(q.choices[q.answer]);
      }).join(" · ") + "</small></div>";
  }

  function render(week) {
    var title = document.getElementById("ld-play-title");
    if (title) title.textContent = week.title;
    var mem = document.getElementById("ld-play-scripture");
    if (mem) mem.textContent = week.scripture ? "Scripture to Remember: “" + week.scripture + "”" : "";
    if (week.kind === "match") renderMatch(week);
    else if (week.kind === "search") renderSearch(week);
    else renderCheckpoints(week);
  }

  var src = mount.getAttribute("data-src") || "../data/little-disciples.json";
  var pageDate = mount.getAttribute("data-week") || "";
  fetch(src, { cache: "no-cache" }).then(function (r) { return r.ok ? r.json() : { weeks: [] }; }).then(function (data) {
    var week = pickWeek(data.weeks || [], pageDate);
    if (!week) { mount.innerHTML = '<p class="note">This week’s Little Disciples activity is not posted yet.</p>'; return; }
    render(week);
    if (week.kind === "checkpoints") setInterval(function () { paintKey(week); }, 30000);
  }).catch(function () {
    mount.innerHTML = '<p class="note">The kids activity could not load. You can still open the printable page.</p>';
  });
})();
