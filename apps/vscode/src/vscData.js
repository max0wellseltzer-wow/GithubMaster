// Turns the JSON that `ghm api` prints into the plain objects the extension shows. Every key is optional in
// the CLI's output, so each reader gives a safe default for a missing or odd value. Pure: no vscode import.
const path = require('path');

function vscToArray(x) {
  return Array.isArray(x) ? x : [];
}

function vscText(x, fallback) {
  if (typeof x === 'string') return x;
  if (x === null || x === undefined) return fallback || '';
  return String(x);
}

function vscNumber(x) {
  const n = Number(x);
  return Number.isFinite(n) ? n : 0;
}

// A key for comparing two folder paths: resolved, without a trailing slash, and case-blind on Windows.
function vscPathKey(p, platform) {
  const resolved = path.resolve(String(p || '')).replace(/[\\/]+$/, '');
  return platform === 'win32' ? resolved.toLowerCase() : resolved;
}

function vscFaultText(f) {
  if (typeof f === 'string') return f;
  if (f && typeof f === 'object') return vscText(f.name || f.text || f.message, JSON.stringify(f));
  return vscText(f, '?');
}

// `ghm api status <folder>` gives a list of workspaces. Pick the one for this folder; if the CLI gave exactly
// one entry, use it; otherwise the folder has no entry and every field takes its default.
function vscNormalizeStatus(raw, folderPath, platform) {
  const data = raw && typeof raw === 'object' ? raw : {};
  const list = vscToArray(data.workspaces).filter((w) => w && typeof w === 'object');
  const want = vscPathKey(folderPath, platform);
  const entry = list.find((w) => vscPathKey(w.path, platform) === want) || (list.length === 1 ? list[0] : {});
  const faults = vscToArray(entry.faults).map(vscFaultText);
  const missing = {};
  const rawMissing = entry.missing && typeof entry.missing === 'object' ? entry.missing : {};
  for (const name of Object.keys(rawMissing)) {
    missing[name] = vscToArray(rawMissing[name]).map((p) => vscText(p));
  }
  const alive = typeof entry.alive === 'boolean' ? entry.alive : faults.length === 0;
  return {
    path: folderPath,
    name: vscText(entry.name, path.basename(folderPath)),
    exists: entry.exists !== false,
    stacks: vscToArray(entry.stacks).map((s) => vscText(s)),
    preset: entry.preset ? vscText(entry.preset) : null,
    faults,
    missing,
    alive,
    platform: vscText(data.platform),
  };
}

function vscNormalizeStacks(raw) {
  return vscToArray(raw)
    .filter((s) => s && typeof s === 'object' && s.name)
    .map((s) => ({
      name: vscText(s.name),
      for: vscText(s.for, ''),
      pieces: vscToArray(s.pieces).map((p) => vscText(p)),
    }));
}

function vscNormalizePrograms(raw) {
  return vscToArray(raw)
    .filter((p) => p && typeof p === 'object' && p.name)
    .map((p) => ({
      name: vscText(p.name),
      what: vscText(p.what, ''),
      there: p.there === true,
      command: vscText(p.command, ''),
      neededBy: vscToArray(p.needed_by).map((n) => vscText(n)),
    }));
}

function vscNormalizePlan(raw) {
  const lines = raw && typeof raw === 'object' ? raw.lines : null;
  return vscToArray(lines).map((l) => vscText(l));
}

// ISO week label such as 2026-W48, in UTC. Unknown for a date that does not parse.
function vscIsoWeekLabel(text) {
  const d = new Date(text);
  if (Number.isNaN(d.getTime())) return 'unknown';
  const t = new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate()));
  const day = t.getUTCDay() || 7;
  t.setUTCDate(t.getUTCDate() + 4 - day);
  const yearStart = new Date(Date.UTC(t.getUTCFullYear(), 0, 1));
  const week = Math.ceil(((t - yearStart) / 86400000 + 1) / 7);
  return `${t.getUTCFullYear()}-W${String(week).padStart(2, '0')}`;
}

// Usage for the usage view. When the CLI gives no weeks, they are counted from the sessions' start dates.
function vscNormalizeUsage(raw) {
  const data = raw && typeof raw === 'object' ? raw : {};
  const sessions = vscToArray(data.sessions)
    .filter((s) => s && typeof s === 'object')
    .map((s) => ({
      id: vscText(s.session, '?'),
      start: vscText(s.start, ''),
      tokens: vscNumber(s.tokens),
    }));
  let weeks = vscToArray(data.weeks)
    .filter((w) => w && typeof w === 'object')
    .map((w) => ({ week: vscText(w.week, '?'), tokens: vscNumber(w.tokens), sessions: vscNumber(w.sessions) }));
  if (!weeks.length) {
    const byWeek = new Map();
    for (const s of sessions) {
      const label = vscIsoWeekLabel(s.start);
      const cur = byWeek.get(label) || { week: label, tokens: 0, sessions: 0 };
      cur.tokens += s.tokens;
      cur.sessions += 1;
      byWeek.set(label, cur);
    }
    weeks = [...byWeek.values()];
  }
  weeks.sort((a, b) => (a.week < b.week ? -1 : a.week > b.week ? 1 : 0));
  return {
    sessions,
    weeks,
    scoreboard: vscToArray(data.scoreboard).map((x) => (typeof x === 'string' ? x : JSON.stringify(x))),
    totalTokens: sessions.reduce((sum, s) => sum + s.tokens, 0) || weeks.reduce((sum, w) => sum + w.tokens, 0),
  };
}

module.exports = {
  vscNormalizeStatus,
  vscNormalizeStacks,
  vscNormalizePrograms,
  vscNormalizePlan,
  vscNormalizeUsage,
  vscIsoWeekLabel,
  vscPathKey,
};
