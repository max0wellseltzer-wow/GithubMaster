// Builds the HTML for the usage page: a table of tokens per week, a bar chart drawn as inline SVG, the
// sessions, and the scoreboard. The page has no scripts; its Content Security Policy allows only inline styles.
// Pure: no vscode import, so the unit tests can check the HTML directly.
const { vscFormatCount, vscPlural } = require('./vscText');

const MAX_SESSION_ROWS = 50;

function vscEscapeHtml(value) {
  return String(value)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

// One bar per week, scaled to the biggest week, with the week under it and the token count above it.
function vscUsageBarsSvg(weeks) {
  if (!weeks.length) return '<p class="quiet">No weekly numbers yet.</p>';
  const W = 640;
  const H = 240;
  const top = 24;
  const bottom = 40;
  const side = 16;
  const usable = H - top - bottom;
  const max = Math.max(1, ...weeks.map((w) => w.tokens));
  const slot = (W - side * 2) / weeks.length;
  const barW = Math.max(6, Math.min(56, slot * 0.66));
  let parts = `<line class="axis" x1="${side}" y1="${H - bottom}" x2="${W - side}" y2="${H - bottom}"/>`;
  weeks.forEach((w, i) => {
    const h = Math.round((usable * w.tokens) / max);
    const x = side + i * slot + (slot - barW) / 2;
    const y = H - bottom - h;
    const cx = (x + barW / 2).toFixed(1);
    const label = vscEscapeHtml(w.week);
    parts +=
      `<rect class="bar" x="${x.toFixed(1)}" y="${y}" width="${barW.toFixed(1)}" height="${h}">` +
      `<title>${label}: ${vscFormatCount(w.tokens)} tokens</title></rect>`;
    parts += `<text class="value" x="${cx}" y="${Math.max(12, y - 6)}" text-anchor="middle">${vscFormatCount(w.tokens)}</text>`;
    parts += `<text class="label" x="${cx}" y="${H - bottom + 16}" text-anchor="middle">${label}</text>`;
  });
  return `<svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="Tokens per week">${parts}</svg>`;
}

function vscWeekTable(weeks) {
  if (!weeks.length) return '';
  const rows = weeks
    .map(
      (w) =>
        `<tr><td>${vscEscapeHtml(w.week)}</td><td class="num">${vscFormatCount(w.tokens)}</td>` +
        `<td class="num">${vscFormatCount(w.sessions)}</td></tr>`,
    )
    .join('');
  return `<h2>Per week</h2><table><tr><th>Week</th><th class="num">Tokens</th><th class="num">Sessions</th></tr>${rows}</table>`;
}

function vscSessionTable(sessions) {
  if (!sessions.length) return '<p class="quiet">No sessions recorded yet.</p>';
  const shown = sessions.slice(0, MAX_SESSION_ROWS);
  const rows = shown
    .map(
      (s) =>
        `<tr><td>${vscEscapeHtml(s.id)}</td><td>${vscEscapeHtml(s.start)}</td>` +
        `<td class="num">${vscFormatCount(s.tokens)}</td></tr>`,
    )
    .join('');
  const more = sessions.length > shown.length ? `<p class="quiet">and ${sessions.length - shown.length} more</p>` : '';
  return `<h2>Sessions</h2><table><tr><th>Session</th><th>Start</th><th class="num">Tokens</th></tr>${rows}</table>${more}`;
}

// model is the output of vscNormalizeUsage. title is shown at the top of the page.
function vscUsageHtml(model, title) {
  const csp = "default-src 'none'; style-src 'unsafe-inline'; img-src data:;";
  const scoreboard = model.scoreboard.length
    ? `<h2>Scoreboard</h2><ul>${model.scoreboard.map((l) => `<li>${vscEscapeHtml(l)}</li>`).join('')}</ul>`
    : '';
  const total = `${vscFormatCount(model.totalTokens)} tokens in ${vscPlural(model.sessions.length, 'session')}`;
  return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="${csp}">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${vscEscapeHtml(title)}</title>
<style>
  body { font-family: var(--vscode-font-family); color: var(--vscode-foreground); padding: 0 18px; }
  h1 { font-size: 1.4em; }
  h2 { font-size: 1.1em; margin-top: 1.4em; }
  table { border-collapse: collapse; margin-top: 6px; }
  th, td { padding: 4px 12px 4px 0; border-bottom: 1px solid var(--vscode-panel-border); text-align: left; }
  .num { text-align: right; }
  .quiet { opacity: 0.7; }
  .bar { fill: var(--vscode-charts-blue, #3794ff); }
  .axis { stroke: var(--vscode-panel-border, #888); }
  .label, .value { fill: var(--vscode-foreground); font-size: 11px; }
</style>
</head>
<body>
<h1>${vscEscapeHtml(title)}</h1>
<p>${total}.</p>
${vscUsageBarsSvg(model.weeks)}
${vscWeekTable(model.weeks)}
${vscSessionTable(model.sessions)}
${scoreboard}
</body>
</html>`;
}

module.exports = { vscUsageHtml, vscUsageBarsSvg, vscEscapeHtml };
