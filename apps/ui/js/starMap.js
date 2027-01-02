// The repo as a night sky, on a canvas: a star is a file (bigger = changed more often), a line joins two files that change
// together, so files that belong together drift together. Yours are orange, the ones you probably forgot wear a ring.
// It can replay history: each commit lights its stars. The layout has no chance in it, so a repo always has the same sky.
// It adds GHM.starMap to the global GHM object.
(function () {
  "use strict";
  const GHM = window.GHM;
  const el = GHM.dom.el;
  const INK = { night: "#191919", rest: "#338ced", yours: "#e76624", ghost: "#00a888", text: "#efefef", bond: "150, 175, 210" };
  const FADE = 14;                            // how many commits a lit star takes to go dark again

  /** Places the stars in a square of side 1: all push apart, bonded ones pull together. */
  function layout(stars, bonds) {
    const at = stars.map(function (_, i) {    // a sunflower: even, and the same every time
      const r = Math.sqrt((i + 0.5) / stars.length) * 0.5;
      return { x: r * Math.cos(i * 2.39996), y: r * Math.sin(i * 2.39996) };
    });
    const room = 0.55 / Math.sqrt(stars.length || 1);
    for (let turn = 0; turn < 220; turn += 1) {
      const heat = 0.03 * (1 - turn / 220) + 0.0005;
      const push = at.map(function (p) { return { x: -p.x * 0.6, y: -p.y * 0.6 }; });
      for (let a = 0; a < at.length; a += 1) {
        for (let b = a + 1; b < at.length; b += 1) {
          const dx = at[a].x - at[b].x, dy = at[a].y - at[b].y;
          const f = (room * room) / (dx * dx + dy * dy + 1e-5);
          push[a].x += dx * f * 8; push[a].y += dy * f * 8;
          push[b].x -= dx * f * 8; push[b].y -= dy * f * 8;
        }
      }
      bonds.forEach(function (bond) {
        const a = bond[0], b = bond[1], dx = at[b].x - at[a].x, dy = at[b].y - at[a].y;
        const f = bond[2] * (Math.hypot(dx, dy) - room) * 6;
        push[a].x += dx * f; push[a].y += dy * f;
        push[b].x -= dx * f; push[b].y -= dy * f;
      });
      at.forEach(function (p, i) {
        const long = Math.hypot(push[i].x, push[i].y) || 1, step = Math.min(heat, long * 0.05);
        p.x += (push[i].x / long) * step; p.y += (push[i].y / long) * step;
      });
    }
    const xs = at.map(function (p) { return p.x; }), ys = at.map(function (p) { return p.y; });
    const left = Math.min.apply(null, xs), top = Math.min.apply(null, ys);
    const wide = Math.max.apply(null, xs) - left || 1, high = Math.max.apply(null, ys) - top || 1;
    return at.map(function (p) { return { x: (p.x - left) / wide, y: (p.y - top) / high }; });
  }

  /** Builds the sky. doc is `ghm api cockpit`; choose(file) is called when a star is clicked. */
  function drawSky(doc, choose) {
    const sky = doc.sky, calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const yours = new Set(doc.mine), ghosts = new Set(doc.ghosts.map(function (g) { return g.file; }));
    const at = layout(sky.stars, sky.bonds);
    const big = Math.max.apply(null, sky.stars.map(function (s) { return s.n; }).concat(1));
    const canvas = el("canvas", { className: "sky", attrs: { role: "img", "aria-label": "Map of " + sky.stars.length + " files and which of them change together. The same facts are in the table under it." } });
    const tip = el("div", { className: "sky-tip", attrs: { hidden: true } });
    const caption = el("p", { className: "sky-caption", attrs: { "aria-live": "off" } });
    const slider = el("input", { attrs: { type: "range", min: "0", max: String(sky.lit.length), value: String(sky.lit.length), "aria-label": "Point in history" } });
    const play = el("button", { className: "btn", text: "Replay history", attrs: { type: "button" } });
    let hover = -1, wide = 0, high = 0, timer = null, picked = -1;

    // three maps, one sky: what history joins, what the code joins, and what only history knows
    const which = el("select", { className: "input sky-which", attrs: { "aria-label": "Which lines to draw" } }, [["bonds", "Lines: change together"], ["wires", "Lines: the code uses it"], ["silent", "Lines: change together, no link in the code"]]
      .filter(function (o) { return o[0] === "bonds" || sky.wires.length; }).map(function (o) { return el("option", { text: o[1], attrs: { value: o[0] } }); }));
    which.addEventListener("change", function () { paint(); });
    function lines() { return sky[which.value]; }

    function place(i) { return { x: 26 + at[i].x * (wide - 52), y: 26 + at[i].y * (high - 52) }; }
    function size(i) { return 3 + 7 * Math.sqrt(sky.stars[i].n / big); }

    function paint() {
      const pen = canvas.getContext("2d"), now = Number(slider.value), past = now < sky.lit.length || timer;
      const glow = new Map();
      if (past) {
        for (let c = Math.max(0, now - FADE); c < now; c += 1) {
          sky.lit[c][1].forEach(function (i) { glow.set(i, 1 - (now - 1 - c) / FADE); });
        }
      }
      pen.setTransform(window.devicePixelRatio || 1, 0, 0, window.devicePixelRatio || 1, 0, 0);
      pen.fillStyle = INK.night;
      pen.fillRect(0, 0, wide, high);
      const focus = hover >= 0 ? hover : picked, near = new Set([focus]);
      lines().forEach(function (bond) {
        const a = place(bond[0]), b = place(bond[1]);
        const mine = focus === bond[0] || focus === bond[1];
        const lit = past && glow.has(bond[0]) && glow.has(bond[1]) ? Math.min(glow.get(bond[0]), glow.get(bond[1])) : 0;
        if (mine) { near.add(bond[0]); near.add(bond[1]); }
        pen.strokeStyle = "rgba(" + INK.bond + ", " + (mine ? 0.95 : Math.max(lit * 0.8, past ? 0.07 : 0.05 + 0.25 * bond[2])) + ")";
        pen.lineWidth = mine ? 2 : 1;
        pen.beginPath(); pen.moveTo(a.x, a.y); pen.lineTo(b.x, b.y); pen.stroke();
      });
      sky.stars.forEach(function (star, i) {
        const p = place(i), r = size(i), ghost = ghosts.has(star.file), own = yours.has(star.file);
        pen.globalAlpha = focus >= 0 && !near.has(i) ? 0.25 : past ? 0.18 + 0.82 * (glow.get(i) || 0) : 1;
        pen.fillStyle = own ? INK.yours : ghost ? INK.ghost : INK.rest;
        pen.beginPath(); pen.arc(p.x, p.y, r, 0, 7); pen.fill();
        pen.strokeStyle = INK.night; pen.lineWidth = 2; pen.stroke();
        if (ghost || i === focus) {
          pen.strokeStyle = ghost ? INK.ghost : INK.text; pen.lineWidth = 2;
          pen.beginPath(); pen.arc(p.x, p.y, r + 5, 0, 7); pen.stroke();
        }
      });
      pen.globalAlpha = 1;
      pen.fillStyle = INK.text;
      pen.font = "12px system-ui, sans-serif";
      const taken = [];
      doc.ghosts.slice(0, 3).forEach(function (g) {          // only the forgotten files are named on the map itself
        const i = sky.stars.findIndex(function (s) { return s.file === g.file; });
        if (i < 0) return;
        const p = place(i), name = g.file.split("/").pop(), room = pen.measureText(name).width;
        const x = Math.min(Math.max(4, p.x - room / 2), wide - room - 4);
        let y = p.y < 40 ? p.y + size(i) + 20 : p.y - size(i) - 9;
        while (taken.some(function (t) { return Math.abs(t.y - y) < 14 && x < t.x + t.room && t.x < x + room; })) y += y < high / 2 ? 14 : -14;
        taken.push({ x: x, y: y, room: room });
        pen.fillText(name, x, y);
      });
      const shown = sky.lit[now - 1];
      caption.textContent = !shown ? "Before the first commit read." : (past ? "" : "Latest: ") + new Date(shown[0] * 1000).toLocaleDateString() + "  " + shown[2];
    }

    function stop() { clearInterval(timer); timer = null; play.textContent = "Replay history"; }
    play.addEventListener("click", function () {
      if (timer) { stop(); paint(); return; }
      if (Number(slider.value) >= sky.lit.length) slider.value = "0";
      play.textContent = "Pause";
      const step = Math.max(1, Math.round(sky.lit.length / 400));
      timer = setInterval(function () {
        if (!canvas.isConnected) { stop(); return; }
        slider.value = String(Math.min(sky.lit.length, Number(slider.value) + step));
        if (Number(slider.value) >= sky.lit.length) stop();
        paint();
      }, calm ? 400 : 60);
    });
    slider.addEventListener("input", function () { stop(); paint(); });

    function under(event) {
      const box = canvas.getBoundingClientRect(), x = event.clientX - box.left, y = event.clientY - box.top;
      let best = -1, least = 18;
      sky.stars.forEach(function (_, i) {
        const p = place(i), far = Math.hypot(p.x - x, p.y - y);
        if (far < least) { best = i; least = far; }
      });
      return best;
    }
    canvas.addEventListener("pointermove", function (event) {
      const found = under(event);
      if (found === hover) return;
      hover = found;
      tip.hidden = hover < 0;
      canvas.style.cursor = hover < 0 ? "default" : "pointer";
      if (hover >= 0) {
        const star = sky.stars[hover], p = place(hover), what = yours.has(star.file) ? "yours. " : ghosts.has(star.file) ? "probably forgotten. " : "";
        tip.replaceChildren(el("strong", { text: star.file }), el("br"), what + star.n + " commits, mended " + star.mends + " times");
        tip.style.left = Math.min(Math.max(0, p.x - 130), Math.max(0, wide - 270)) + "px";
        tip.style.top = (p.y > 90 ? p.y - 72 : p.y + 20) + "px";
      }
      paint();
    });
    canvas.addEventListener("pointerleave", function () { hover = -1; tip.hidden = true; paint(); });
    canvas.addEventListener("click", function (event) {
      const found = under(event);
      if (found >= 0) { picked = found; paint(); choose(sky.stars[found].file); }
    });
    new ResizeObserver(function () {
      wide = canvas.clientWidth; high = canvas.clientHeight;
      if (!wide) return;
      canvas.width = wide * (window.devicePixelRatio || 1); canvas.height = high * (window.devicePixelRatio || 1);
      paint();
    }).observe(canvas);

    const key = function (kind, text) { return el("span", { className: "sky-key" }, [el("i", { className: kind }), text]); };
    return el("div", {}, [
      el("div", { className: "sky-keys" }, [key("yours", "changed by you"), key("ghost", "probably forgotten"), key("rest", "other files"), which]),
      el("div", { className: "sky-box" }, [canvas, tip]),
      el("div", { className: "sky-time" }, [play, slider]),
      caption,
    ]);
  }

  GHM.starMap = { drawSky: drawSky, layout: layout };
})();
