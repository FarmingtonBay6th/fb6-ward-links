/* Crayons & Covenants on-page coloring.
   Kids pick a color, then tap to fill or drag to draw. The black line art stays
   on top. Work stays on this device in localStorage. Nothing is uploaded. */
(function () {
  "use strict";

  var stage = document.getElementById("color-stage");
  if (!stage) return;

  var week = stage.getAttribute("data-week") || "";
  var src = stage.getAttribute("data-src") || "";
  var canvas = document.getElementById("color-canvas");
  var palette = document.getElementById("color-palette");
  var undoBtn = document.getElementById("color-undo");
  var eraserBtn = document.getElementById("color-eraser");
  var resetBtn = document.getElementById("color-reset");
  var status = document.getElementById("color-status");
  if (!week || !src || !canvas || !palette) return;

  var COLORS = [
    { name: "Light pink", value: "#f7b6d2" },
    { name: "Pink", value: "#ef6aa8" },
    { name: "Red", value: "#e23b3b" },
    { name: "Dark red", value: "#9e1f2a" },
    { name: "Light orange", value: "#f6b26b" },
    { name: "Orange", value: "#f08a24" },
    { name: "Light yellow", value: "#f8e7a0" },
    { name: "Yellow", value: "#f2d04b" },
    { name: "Light green", value: "#9ad67a" },
    { name: "Green", value: "#3aa655" },
    { name: "Dark green", value: "#1f6b3a" },
    { name: "Sky blue", value: "#7ec8f0" },
    { name: "Blue", value: "#2f7de1" },
    { name: "Dark blue", value: "#1d4f91" },
    { name: "Light purple", value: "#c5a4ea" },
    { name: "Purple", value: "#8a4fd6" },
    { name: "Peach", value: "#f3c7a3" },
    { name: "Tan", value: "#d2a679" },
    { name: "Brown", value: "#8b5a2b" },
    { name: "Dark brown", value: "#5a3818" },
    { name: "Light gray", value: "#d9d3cc" },
    { name: "Gray", value: "#8d8680" },
    { name: "Dark gray", value: "#4f4a46" },
    { name: "Black", value: "#2b2420" }
  ];
  var STORE = "fb6-color:" + week;
  var MAX_UNDO = 16;
  var TAP_PX = 8;
  var WALL = 210;

  var display = canvas.getContext("2d", { willReadFrequently: true });
  var paint = document.createElement("canvas");
  var paintCtx = paint.getContext("2d", { willReadFrequently: true });
  var lines = document.createElement("canvas");
  var linesCtx = lines.getContext("2d", { willReadFrequently: true });
  var wall = null;
  var color = "#2f7de1";
  var erasing = false;
  var undoStack = [];
  var drawing = false;
  var dragged = false;
  var startX = 0;
  var startY = 0;
  var lastX = 0;
  var lastY = 0;
  var resetArmed = false;
  var saveTimer = 0;

  function say(text) {
    if (status) status.textContent = text || "";
  }

  function snapshot() {
    try {
      return paintCtx.getImageData(0, 0, paint.width, paint.height);
    } catch (err) {
      return null;
    }
  }

  function pushUndo() {
    var shot = snapshot();
    if (!shot) return;
    undoStack.push(shot);
    if (undoStack.length > MAX_UNDO) undoStack.shift();
    if (undoBtn) undoBtn.disabled = undoStack.length === 0;
  }

  function paintBlank() {
    paintCtx.fillStyle = "#ffffff";
    paintCtx.fillRect(0, 0, paint.width, paint.height);
  }

  function compose() {
    display.fillStyle = "#ffffff";
    display.fillRect(0, 0, canvas.width, canvas.height);
    display.drawImage(paint, 0, 0);
    display.globalCompositeOperation = "multiply";
    display.drawImage(lines, 0, 0);
    display.globalCompositeOperation = "source-over";
  }

  function saveSoon() {
    clearTimeout(saveTimer);
    saveTimer = setTimeout(saveNow, 250);
  }

  function saveNow() {
    try {
      localStorage.setItem(STORE, paint.toDataURL("image/png"));
      say("Saved on this device.");
    } catch (err) {
      say("This coloring is only on the screen right now.");
    }
  }

  function restoreSaved() {
    var raw = null;
    try { raw = localStorage.getItem(STORE); } catch (err) { raw = null; }
    if (!raw) return Promise.resolve(false);
    return new Promise(function (resolve) {
      var img = new Image();
      img.onload = function () {
        paintBlank();
        paintCtx.drawImage(img, 0, 0, paint.width, paint.height);
        resolve(true);
      };
      img.onerror = function () { resolve(false); };
      img.src = raw;
    });
  }

  function buildWall(imageData) {
    var data = imageData.data;
    var w = imageData.width;
    var h = imageData.height;
    var mask = new Uint8Array(w * h);
    for (var i = 0, p = 0; i < data.length; i += 4, p++) {
      var lum = data[i] * 0.299 + data[i + 1] * 0.587 + data[i + 2] * 0.114;
      mask[p] = lum < WALL ? 1 : 0;
    }
    // Close tiny gaps left when the line art is scaled down for a phone.
    var thick = new Uint8Array(mask);
    for (var y = 1; y < h - 1; y++) {
      for (var x = 1; x < w - 1; x++) {
        if (!mask[y * w + x]) continue;
        for (var oy = -1; oy <= 1; oy++) {
          for (var ox = -1; ox <= 1; ox++) {
            thick[(y + oy) * w + (x + ox)] = 1;
          }
        }
      }
    }
    return thick;
  }

  function idx(x, y) {
    return y * paint.width + x;
  }

  function inBounds(x, y) {
    return x >= 0 && y >= 0 && x < paint.width && y < paint.height;
  }

  function nearestOpen(x, y) {
    if (inBounds(x, y) && !wall[idx(x, y)]) return { x: x, y: y };
    for (var r = 1; r <= 10; r++) {
      for (var dy = -r; dy <= r; dy++) {
        for (var dx = -r; dx <= r; dx++) {
          var nx = x + dx;
          var ny = y + dy;
          if (inBounds(nx, ny) && !wall[idx(nx, ny)]) return { x: nx, y: ny };
        }
      }
    }
    return null;
  }

  function fillAt(x, y) {
    var start = nearestOpen(x, y);
    if (!start) return;
    var img = paintCtx.getImageData(0, 0, paint.width, paint.height);
    var data = img.data;
    var sx = start.x;
    var sy = start.y;
    var startOff = (sy * paint.width + sx) * 4;
    var tr = data[startOff];
    var tg = data[startOff + 1];
    var tb = data[startOff + 2];
    var fill = hexRgb(erasing ? "#ffffff" : color);
    if (tr === fill.r && tg === fill.g && tb === fill.b) return;

    var seen = new Uint8Array(paint.width * paint.height);
    var stack = [sx, sy];
    seen[idx(sx, sy)] = 1;
    while (stack.length) {
      var cy = stack.pop();
      var cx = stack.pop();
      var off = (cy * paint.width + cx) * 4;
      data[off] = fill.r;
      data[off + 1] = fill.g;
      data[off + 2] = fill.b;
      data[off + 3] = 255;
      var neighbors = [cx + 1, cy, cx - 1, cy, cx, cy + 1, cx, cy - 1];
      for (var n = 0; n < neighbors.length; n += 2) {
        var nx = neighbors[n];
        var ny = neighbors[n + 1];
        if (!inBounds(nx, ny) || seen[idx(nx, ny)] || wall[idx(nx, ny)]) continue;
        var noff = (ny * paint.width + nx) * 4;
        if (Math.abs(data[noff] - tr) > 18 || Math.abs(data[noff + 1] - tg) > 18 || Math.abs(data[noff + 2] - tb) > 18) continue;
        seen[idx(nx, ny)] = 1;
        stack.push(nx, ny);
      }
    }
    // Soften the fill into the light edge of each black line.
    for (var py = 1; py < paint.height - 1; py++) {
      for (var px = 1; px < paint.width - 1; px++) {
        if (!seen[idx(px, py)]) continue;
        for (var oy = -1; oy <= 1; oy++) {
          for (var ox = -1; ox <= 1; ox++) {
            var qx = px + ox;
            var qy = py + oy;
            if (!wall[idx(qx, qy)]) continue;
            var qoff = (qy * paint.width + qx) * 4;
            var lum = data[qoff];
            if (lum > 40) {
              data[qoff] = fill.r;
              data[qoff + 1] = fill.g;
              data[qoff + 2] = fill.b;
            }
          }
        }
      }
    }
    paintCtx.putImageData(img, 0, 0);
  }

  function hexRgb(hex) {
    var h = hex.replace("#", "");
    return {
      r: parseInt(h.slice(0, 2), 16),
      g: parseInt(h.slice(2, 4), 16),
      b: parseInt(h.slice(4, 6), 16)
    };
  }

  function strokeTo(x, y) {
    paintCtx.lineCap = "round";
    paintCtx.lineJoin = "round";
    paintCtx.lineWidth = Math.max(10, Math.round(paint.width / 42));
    if (erasing) {
      paintCtx.globalCompositeOperation = "destination-out";
      paintCtx.strokeStyle = "rgba(0,0,0,1)";
    } else {
      paintCtx.globalCompositeOperation = "source-over";
      paintCtx.strokeStyle = color;
    }
    paintCtx.beginPath();
    paintCtx.moveTo(lastX, lastY);
    paintCtx.lineTo(x, y);
    paintCtx.stroke();
    paintCtx.globalCompositeOperation = "source-over";
    if (erasing) {
      // Keep the paper white after destination-out.
      paintCtx.save();
      paintCtx.globalCompositeOperation = "destination-over";
      paintCtx.fillStyle = "#ffffff";
      paintCtx.fillRect(0, 0, paint.width, paint.height);
      paintCtx.restore();
    }
    lastX = x;
    lastY = y;
  }

  function pointFromEvent(ev) {
    var rect = canvas.getBoundingClientRect();
    var srcEv = ev.touches && ev.touches[0] ? ev.touches[0] : ev;
    return {
      x: (srcEv.clientX - rect.left) * (canvas.width / rect.width),
      y: (srcEv.clientY - rect.top) * (canvas.height / rect.height)
    };
  }

  function setColor(next) {
    color = next;
    erasing = false;
    if (eraserBtn) eraserBtn.setAttribute("aria-pressed", "false");
    Array.prototype.forEach.call(palette.querySelectorAll("button"), function (btn) {
      btn.setAttribute("aria-pressed", btn.getAttribute("data-color") === next ? "true" : "false");
    });
  }

  COLORS.forEach(function (swatch, i) {
    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "swatch";
    btn.style.background = swatch.value;
    btn.setAttribute("data-color", swatch.value);
    btn.setAttribute("aria-label", swatch.name);
    btn.setAttribute("aria-pressed", swatch.value === color ? "true" : "false");
    btn.addEventListener("click", function () { setColor(swatch.value); });
    palette.appendChild(btn);
  });

  if (eraserBtn) {
    eraserBtn.addEventListener("click", function () {
      erasing = !erasing;
      eraserBtn.setAttribute("aria-pressed", erasing ? "true" : "false");
    });
  }
  if (undoBtn) {
    undoBtn.disabled = true;
    undoBtn.addEventListener("click", function () {
      var prev = undoStack.pop();
      if (!prev) return;
      paintCtx.putImageData(prev, 0, 0);
      undoBtn.disabled = undoStack.length === 0;
      compose();
      saveSoon();
    });
  }
  if (resetBtn) {
    resetBtn.addEventListener("click", function () {
      if (!resetArmed) {
        resetArmed = true;
        resetBtn.textContent = "Tap again to start over";
        say("Tap Start over again to clear this picture.");
        setTimeout(function () {
          resetArmed = false;
          resetBtn.textContent = "Start over";
        }, 3500);
        return;
      }
      resetArmed = false;
      resetBtn.textContent = "Start over";
      pushUndo();
      paintBlank();
      compose();
      try { localStorage.removeItem(STORE); } catch (err) {}
      say("Started over.");
    });
  }

  function onDown(ev) {
    if (ev.pointerType === "mouse" && ev.button !== 0) return;
    ev.preventDefault();
    canvas.setPointerCapture(ev.pointerId);
    var p = pointFromEvent(ev);
    drawing = true;
    dragged = false;
    startX = lastX = p.x;
    startY = lastY = p.y;
  }

  function onMove(ev) {
    if (!drawing) return;
    ev.preventDefault();
    var p = pointFromEvent(ev);
    var dx = p.x - startX;
    var dy = p.y - startY;
    if (!dragged && (dx * dx + dy * dy) >= TAP_PX * TAP_PX) {
      dragged = true;
      pushUndo();
      strokeTo(p.x, p.y);
      compose();
      return;
    }
    if (dragged) {
      strokeTo(p.x, p.y);
      compose();
    }
  }

  function onUp(ev) {
    if (!drawing) return;
    ev.preventDefault();
    drawing = false;
    var p = pointFromEvent(ev);
    if (!dragged) {
      pushUndo();
      fillAt(Math.round(p.x), Math.round(p.y));
    }
    compose();
    saveSoon();
  }

  canvas.addEventListener("pointerdown", onDown);
  canvas.addEventListener("pointermove", onMove);
  canvas.addEventListener("pointerup", onUp);
  canvas.addEventListener("pointercancel", onUp);

  var art = new Image();
  art.onload = function () {
    var maxW = 720;
    var scale = Math.min(1, maxW / art.naturalWidth);
    var w = Math.max(1, Math.round(art.naturalWidth * scale));
    var h = Math.max(1, Math.round(art.naturalHeight * scale));
    canvas.width = paint.width = lines.width = w;
    canvas.height = paint.height = lines.height = h;
    linesCtx.imageSmoothingEnabled = true;
    linesCtx.drawImage(art, 0, 0, w, h);
    wall = buildWall(linesCtx.getImageData(0, 0, w, h));
    paintBlank();
    restoreSaved().then(function (had) {
      compose();
      say(had ? "Your coloring from last time is still here." : "Pick a color. Tap to fill, or drag to draw.");
    });
  };
  art.onerror = function () {
    say("The coloring picture could not be loaded.");
  };
  art.src = src;
})();
