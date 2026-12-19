// Draws charts on a canvas with plain 2D drawing calls: no chart library. Colours come from the page's CSS variables,
// so dark and light mode both work. It adds GHM.charts to the global GHM object.
(function () {
  "use strict";
  const GHM = (window.GHM = window.GHM || {});

  /** Shortens a count for an axis: 1.2M, 340k, 980. */
  function compactCount(n) {
    if (n >= 1e6) return (n / 1e6).toFixed(1) + "M";
    if (n >= 1e3) return Math.round(n / 1e3) + "k";
    return String(Math.round(n));
  }

  function cssVar(style, name, fallback) {
    const value = style.getPropertyValue(name).trim();
    return value || fallback;
  }

  /**
   * Draws vertical bars. data = {labels: [..], values: [..]}. The canvas is sized to its parent and redraws on resize.
   * It draws nothing when there is no data, and says so through the canvas's aria-label.
   */
  function barChart(canvas, data) {
    const parent = canvas.parentElement;
    const width = Math.max(260, Math.min(1000, (parent && parent.clientWidth) || 360));
    const height = 240;
    const dpr = window.devicePixelRatio || 1;
    canvas.width = Math.round(width * dpr);
    canvas.height = Math.round(height * dpr);
    canvas.style.width = width + "px";
    canvas.style.height = height + "px";
    const ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const style = getComputedStyle(canvas);
    const ink = cssVar(style, "--ink", "#111");
    const muted = cssVar(style, "--muted", "#555");
    const grid = cssVar(style, "--grid", "#ccc");
    const bar = cssVar(style, "--bar", "#2563eb");
    ctx.clearRect(0, 0, width, height);
    ctx.font = "12px system-ui, sans-serif";

    const labels = data.labels || [];
    const values = data.values || [];
    if (values.length === 0) {
      ctx.fillStyle = muted;
      ctx.fillText("No data yet.", 12, 24);
      return;
    }
    const left = 52;
    const right = 8;
    const top = 12;
    const bottom = 40;
    const plotW = width - left - right;
    const plotH = height - top - bottom;
    const max = Math.max(1, Math.max.apply(null, values));

    ctx.strokeStyle = grid;
    ctx.fillStyle = muted;
    ctx.lineWidth = 1;
    ctx.textAlign = "right";
    ctx.textBaseline = "middle";
    for (let i = 0; i <= 4; i += 1) {
      const value = (max * i) / 4;
      const y = top + plotH - (plotH * i) / 4;
      ctx.beginPath();
      ctx.moveTo(left, y + 0.5);
      ctx.lineTo(width - right, y + 0.5);
      ctx.stroke();
      ctx.fillText(compactCount(value), left - 6, y);
    }

    const slot = plotW / values.length;
    const barW = Math.max(4, Math.min(40, slot * 0.7));
    const every = Math.ceil(54 / slot);
    ctx.fillStyle = bar;
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    values.forEach(function (value, i) {
      const h = (plotH * value) / max;
      const x = left + slot * i + (slot - barW) / 2;
      ctx.fillStyle = bar;
      ctx.fillRect(x, top + plotH - h, barW, h);
      if (i % every === 0 && labels[i] !== undefined) {
        ctx.fillStyle = ink;
        ctx.fillText(String(labels[i]), left + slot * i + slot / 2, top + plotH + 8);
      }
    });
  }

  GHM.charts = { barChart: barChart, compactCount: compactCount };
})();
