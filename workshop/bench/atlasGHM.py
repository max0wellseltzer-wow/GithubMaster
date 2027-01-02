"""GithubMaster on one page: the atlas, written to workshop/maps/ATLAS.html from the repo's own files.

    python -B workshop/bench/atlasGHM.py                  # this repo -> workshop/maps/ATLAS.html
    python -B workshop/bench/atlasGHM.py <repo> [--out F]  # another checkout
    python -B workshop/bench/atlasGHM.py --snapshot OUT [--status FILE]   # `ghm api status` + standing counts, one static page
    python -B workshop/bench/atlasGHM.py --selftest        # a made-up repo: every piece once, a void sheet never a result

What it reads, and nothing else:
- workshop/maps/PIECES.md: every piece row. The kits (kits/<group>/...) are the five groups of the page; a start,
  a check, a guard or a stack piece is counted in the total but not drawn in a group.
- loadout/presets/use/*.json: each preset's name, `for` and the pieces it holds.
- workshop/maps/domains/<domain>/*.md and apps/modular/builds/*.json: the domains that are not pieces, and what is in them.
- workshop/bench/usage.txt: one JSON row per run. An arm is compared with `bare` on the same sheet and the same
  model, only where both have 3 runs or more (the rule of loadout's bench notes: 3 runs a side).
- workshop/vaults/wayfinder/first-whole-preset/TESTS.md: a `[void...]` line names the sheet labels that never give a
  result; lines that say "no receipt", "lead", "void" or "not run" are the page's "not proven" list.

Standing, per kit piece (its colour on the page):
- unearned ("run, no receipt"): its own arm has a comparison that is not above bare's, with a wrong run or no saving;
- costs: its own arm (x+<piece>) has a comparison (3 runs a side, same sheet and model as bare) whose median is above bare's;
- receipt: the same comparison is below bare's with every run of the arm right, or the piece is in a stack that STACKS.md's "Stacks proven and
  measured" table marks as holding (the bench ran the stack);
- never run: anything else. A piece whose arm has rows but no bare on the same sheet is a lead, and the page says so.
Results: a comparison with 100% right runs, 3 runs or more a side, sorted by the median saving. Void sheets are out.

Why: a person can read the whole of GithubMaster in two minutes, and every number on the page says the file it came from.
Cost every session: nothing. It runs only when asked, and writes one file. Standard library only.
Quality floor (written before the code): every kit piece of a made-up repo appears once, in its own group, with its own
standing; a void sheet is never in the results; the page has no external script, style, font or image.
Measured: not measured (it changes no session). Not measured either: whether a piece's standing is right, which is
only as good as the usage rows named after it.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import html
import json
import re
import statistics
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rowsGHM  # noqa: E402  the append-only logs, one file per row

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
GROUPS = ("find", "shrink", "remember", "limit", "test")
PIECE_ROW = re.compile(r"^\| `([^`]+)` \| (.*?) \| (.*?) \| (.*?) \|\s*$")
HEX_LABEL = re.compile(r"\b[0-9a-f]{12}\b")
TESTS = Path("workshop/vaults/wayfinder/first-whole-preset/TESTS.md")
NOT_PROVEN = ("no receipt", "lead", "void", "not run", "not benched", "not proven")
SOURCES = ("workshop/maps/PIECES.md", "workshop/bench/STACKS.md", "loadout/presets/use", "workshop/bench/usage.txt", str(TESTS))


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""


def pieces(repo: Path) -> list[dict]:
    """Every row of PIECES.md: path, name (its last part), group (kits/<group>/ or None), what, refuses."""
    out = []
    sys.path[:0] = [p for p in [str(Path(__file__).resolve().parent)] if p not in sys.path]
    import mapGHM          # PIECES.md is generated, not committed: written first when missing (not in a temp repo)
    for line in mapGHM.text(repo).splitlines():
        m = PIECE_ROW.match(line)
        if not m:
            continue
        path, what, refuses = m.group(1), m.group(2).strip(), m.group(3).strip()
        parts = path.split("/")
        group = parts[1] if parts[0] == "kits" and len(parts) > 2 else None
        out.append({"path": path, "name": parts[-1], "group": group, "what": what, "refuses": refuses})
    return out


def holding_stacks(repo: Path) -> set[str]:
    """Piece names (short and with +variant) in the stacks STACKS.md's "Stacks proven and measured" table marks as holding."""
    names, live = set(), False
    for line in read_text(repo / "workshop/bench/STACKS.md").splitlines():
        if line.startswith("## "):
            live = line.startswith("## Stacks proven and measured")
        if not (live and line.startswith("| **")):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 3 or "\u2713" not in cells[2]:
            continue
        for item in cells[1].split(" + "):
            names.add(item.split(" --")[0].strip().split("/")[-1])
    return names


def domains(repo: Path) -> list[dict]:
    """workshop/maps/domains/<domain>/<card>.md: each domain's title, line and cards [(name, what, where)]. What people
    build in GHM modular (apps/modular/builds/*.json, "name" and "about") joins the modular domain with no card."""
    out = []
    for folder in sorted((repo / "workshop/maps/domains").glob("*/"), reverse=True):       # modular first, then fun
        readme = re.sub(r"<!-- home:.*?<!-- /home -->", "", read_text(folder / "README.md"), flags=re.S)
        head = [ln.strip() for ln in readme.splitlines() if ln.strip()] + ["", ""]
        cards = []
        for f in sorted(folder.glob("*.md")):
            if f.name == "README.md":
                continue
            lines = read_text(f).splitlines() or [""]
            name, _, what = lines[0].lstrip("# ").partition(": ")
            where = next((ln[len("- where:"):].strip() for ln in lines if ln.startswith("- where:")), "")
            cards.append((name, what, where.replace("`", "")))
        for f in sorted((repo / "apps/modular/builds").glob("*.json")) if folder.name == "modular" else []:
            try:
                data = json.loads(read_text(f))
            except ValueError:
                data = {}
            data = data if isinstance(data, dict) else {}
            cards.append((str(data.get("name") or f.stem), str(data.get("about") or "built in GHM modular"),
                          f.relative_to(repo).as_posix()))
        out.append({"id": folder.name, "title": head[0].lstrip("# "), "line": head[1].replace("`", ""), "cards": cards})
    return out


def together(repo: Path) -> dict:
    """{(a, b): n}: how many stacks in loadout/stacks/*.txt hold both pieces (short names; `stack X` lines expanded,
    once each). The "stacks together" edges of the page (idea #59)."""
    import itertools
    raw = {}
    for f in sorted((repo / "loadout/stacks").glob("*.txt")):
        raw[f.stem] = [ln.split("#")[0].strip() for ln in read_text(f).splitlines() if ln.split("#")[0].strip()]

    def members(name: str, seen: frozenset = frozenset()) -> set:
        out = set()
        for ln in raw.get(name, []):
            if ln.startswith("stack "):
                sub = ln.split()[1]
                out |= members(sub, seen | {name}) if sub not in seen else set()
            else:
                out.add(ln.split()[0].split("/")[-1])
        return out
    pairs: dict = {}
    for name in raw:
        for a, b in itertools.combinations(sorted(members(name)), 2):
            pairs[(a, b)] = pairs.get((a, b), 0) + 1
    return pairs


def together_svg(pairs: dict, colour: dict, top: int = 40) -> str:
    """A ring of the pieces in the `top` strongest edges; a line per edge, as thick as the stacks it shares;
    each node coloured by its standing (`colour`: name -> receipt|costs|unearned|never; a piece not on the page: never)."""
    import math
    edges = sorted(pairs.items(), key=lambda kv: (-kv[1], kv[0]))[:top]
    nodes = sorted({x for (a, b), _ in edges for x in (a, b)})
    if not nodes:
        return '<p class="muted">No two pieces share a stack.</p>'
    size, r = 560, 200
    pos = {n: (size / 2 + r * math.cos(2 * math.pi * i / len(nodes)), size / 2 + r * math.sin(2 * math.pi * i / len(nodes)))
           for i, n in enumerate(nodes)}
    e = html.escape
    out = [f'<svg viewBox="0 0 {size} {size}" role="img" aria-label="pieces that stacks hold together">']
    for (a, b), n in edges:
        (x1, y1), (x2, y2) = pos[a], pos[b]
        out.append(f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" class="edge" stroke-width="{min(6, n):d}" '
                   f'data-edge="{e(a)}|{e(b)}"><title>{e(a)} + {e(b)}: {n} stacks</title></line>')
    for n_ in nodes:
        x, y = pos[n_]
        out.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="6" class="node {colour.get(n_, "never")}" data-node="{e(n_)}">'
                   f'<title>{e(n_)}</title></circle><text x="{x + 8:.0f}" y="{y + 4:.0f}" class="axis">{e(n_[:22])}</text>')
    return "".join(out) + "</svg>"


def lead_pieces(rows: list[dict]) -> set[str]:
    """Piece names that have usage rows under their own x+ arm (a receipt needs a bare on the same sheet too)."""
    return {str(r.get("arm"))[2:] for r in rows if str(r.get("arm", "")).startswith("x+")}


def presets(repo: Path) -> list[dict]:
    out = []
    for path in sorted((repo / "loadout/presets/use").glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            continue
        out.append({"name": data.get("name", path.stem), "for": str(data.get("for", "")), "pieces": data.get("pieces", []),
                    "file": path.relative_to(repo).as_posix()})
    return out


def usage(repo: Path) -> list[dict]:
    rows = []
    for line in rowsGHM.lines(repo / "workshop/bench/usage.txt", "replace"):
        try:
            rows.append(json.loads(line))
            if rows[-1].get("stop") == "api_error": rows.pop()   # a run the API killed is no verdict (armsGHM.load)
        except ValueError:
            continue
    return rows


def void_labels(repo: Path) -> set[str]:
    """The sheet labels that a `[void...]` line of TESTS.md names: their rows are never a result."""
    labels = set()
    for line in read_text(repo / TESTS).splitlines():
        if line.startswith("[void"):
            labels.update(HEX_LABEL.findall(line))
    return labels


def not_proven(repo: Path) -> list[str]:
    return [line[:220] for line in read_text(repo / TESTS).splitlines()
            if line.startswith("[") and any(word in line for word in NOT_PROVEN)]


def compare(rows: list[dict], void: set[str]) -> list[dict]:
    """Each arm against bare on the same sheet and model: runs, median cost and the change in percent. Void sheets out."""
    groups: dict = {}
    for row in rows:
        sheet = str(row.get("sheet") or "")
        if any(label in sheet for label in void) or row.get("cost_list_usd") is None:
            continue
        groups.setdefault((sheet, row.get("model"), row.get("arm")), []).append(row)
    out = []
    for (sheet, model, arm), mine in groups.items():
        base = groups.get((sheet, model, "bare"), [])
        if arm == "bare" or len(mine) < 3 or len(base) < 3:
            continue
        med, med_bare = statistics.median(r["cost_list_usd"] for r in mine), statistics.median(r["cost_list_usd"] for r in base)
        if med_bare <= 0:
            continue
        out.append({"arm": arm, "model": model, "sheet": sheet, "runs": len(mine), "bare_runs": len(base),
                    "median": med, "bare": med_bare, "pct": 100.0 * (med / med_bare - 1.0),
                    "right": sum(r.get("verdict") == "RIGHT" for r in mine)})
    return out


def standing(piece: dict, comps: list[dict], proven: set[str], lead: set[str]) -> tuple[str, str]:
    """(colour, what the page says): costs, receipt, unearned or never. The comparison with the most runs decides (of
    those, the one with the fewest right): a saving counts only when every run of the arm was right."""
    own = [c for c in comps if c["arm"] == "x+" + piece["name"]]
    if own:
        best = max(own, key=lambda c: (c["runs"], -c["right"]))
        if best["pct"] > 0:
            return "costs", ""
        if best["right"] < best["runs"]:
            return "unearned", f"{best['runs'] - best['right']} of {best['runs']} runs wrong"
        return ("receipt", "") if best["pct"] < 0 else ("unearned", "no saving against bare")
    if piece["name"] in proven or piece["name"].split("+")[0] in proven:
        return "receipt", "in a stack STACKS.md marks as holding"
    if piece["name"] in lead:
        return "never", "rows exist, but no bare on the same sheet: a lead"
    return "never", ""


LABEL = {"receipt": "has a bench receipt", "costs": "costs", "unearned": "run, no receipt", "never": "never run"}


def page(repo: Path, stamp: str) -> str:
    rows_all = pieces(repo)
    kits = [p for p in rows_all if p["group"]]
    presets_ = presets(repo)
    void = void_labels(repo)
    rows = usage(repo)
    comps = compare(rows, void)
    proven, lead = holding_stacks(repo), lead_pieces(rows)
    stand = {p["path"]: standing(p, comps, proven, lead) for p in kits}
    e = html.escape
    parts = []
    parts.append(f"""<section id="intro"><h1>GithubMaster on one page</h1>
<p class="muted">{len(rows_all)} piece rows in PIECES.md, {len(kits)} of them kits in five groups. {len(presets_)} presets to use.
Generated {e(stamp)} by <code>workshop/bench/atlasGHM.py</code>. Every number below is read from the files named under each
section; nothing is typed in.</p>
<p class="legend"><span class="chip receipt"></span> has a bench receipt <span class="chip costs"></span> costs
<span class="chip unearned"></span> run, no receipt <span class="chip never"></span> never run</p></section>""")
    for d in domains(repo):
        parts.append(f'<section id="domain-{e(d["id"])}"><h2>{e(d["title"])}</h2><p class="muted">{e(d["line"])} '
                     f'Source: workshop/maps/domains/{e(d["id"])}/.</p><ul>')
        parts += [f'<li><b>{e(name)}</b>: {e(what)} <span class="small muted">{e(where)}</span></li>' for name, what, where in d["cards"]]
        parts.append("</ul></section>")
    parts.append('<section id="groups"><h2>The five kit groups</h2>')
    parts.append('<p class="muted">Source: workshop/maps/PIECES.md (kits/&lt;group&gt;/); standing from workshop/bench/usage.txt '
                 '(arm x+piece against bare, 3 runs a side) and the "refuses" column (not benched yet).</p>')
    for group in GROUPS:
        members = [p for p in kits if p["group"] == group]
        parts.append(f'<div class="group" id="group-{group}"><h3>{e(group)} <span class="muted">{len(members)} pieces</span></h3>')
        for p in members:
            s, note = stand[p["path"]]
            why = f" ({note})" if note else ""
            parts.append(f'<div class="piece {s}" data-piece="{e(p["name"])}"><span class="chip {s}"></span>'
                         f'<code>{e(p["name"])}</code> <span class="muted">{e(LABEL[s])}{e(why)}.</span> {e(p["what"])}</div>')
        parts.append("</div>")
    parts.append("</section>")
    parts.append('<section id="presets"><h2>The presets to use</h2>'
                 '<p class="muted">Source: loadout/presets/use/*.json (name, for, pieces). Measured arm of the same name in '
                 'usage.txt, the sheet with most runs: its median against bare.</p>')
    for pr in sorted(presets_, key=lambda x: x["name"]):
        mine = [c for c in comps if c["arm"] == pr["name"]]
        if mine:
            best = max(mine, key=lambda c: c["runs"])
            meas = (f'measured: {best["runs"]} runs on {e(best["model"] or "?")}, median {best["pct"]:+.0f}% against bare '
                    f'({best["right"]}/{best["runs"]} right)')
        else:
            meas = "no measured row here"
        names = ", ".join(str(x).split(" --")[0] for x in pr["pieces"])
        parts.append(f'<div class="preset"><h3><code>{e(pr["name"])}</code></h3><p>{e(pr["for"].split(". ")[0])}.</p>'
                     f'<p class="small">{len(pr["pieces"])} pieces: {e(names)}</p><p class="small">{meas}. '
                     f'<span class="muted">From {e(pr["file"])}.</span></p></div>')
    parts.append("</section>")
    best = sorted((c for c in comps if c["right"] == c["runs"] and c["runs"] >= 3 and c["pct"] < 0), key=lambda c: c["pct"])[:12]
    parts.append('<section id="results"><h2>The best measured results</h2>'
                 '<p class="muted">Source: workshop/bench/usage.txt, arm against bare on the same sheet and model, 3 runs a side or more, '
                 'every run right. Void sheets (TESTS.md) are out. Bars: median change against bare.</p>')
    width, bar_h = 420, 22
    svg = [f'<svg viewBox="0 0 {width} {max(1, len(best)) * bar_h + 4}" role="img" aria-label="median change against bare">']
    for i, c in enumerate(best):
        length = min(width - 170, abs(c["pct"]) * 2.2)
        svg.append(f'<rect x="150" y="{i * bar_h + 2}" width="{length:.1f}" height="{bar_h - 6}" class="bar"></rect>'
                   f'<text x="144" y="{i * bar_h + 14}" text-anchor="end" class="axis">{e(c["arm"][:20])}</text>'
                   f'<text x="{150 + length + 4:.1f}" y="{i * bar_h + 14}" class="axis">{c["pct"]:+.0f}%</text>')
    svg.append("</svg>")
    parts.append("".join(svg) if best else '<p class="muted">No arm qualifies yet.</p>')
    for c in best:
        parts.append(f'<div class="result"><code>{e(c["arm"])}</code> on {e(c["model"] or "?")}, sheet <code>{e(c["sheet"][:40])}</code>: '
                     f'{c["pct"]:+.1f}% median ({c["runs"]} runs, bare {c["bare_runs"]}; {c["right"]}/{c["runs"]} right).</div>')
    parts.append("</section>")
    pairs = together(repo)
    colour = {p["name"]: stand[p["path"]][0] for p in kits}
    parts.append('<section id="together"><h2>What stacks hold together</h2>'
                 f'<p class="muted">Source: loadout/stacks/*.txt. {len(pairs)} pairs of pieces share a stack; the 40 strongest '
                 'drawn, line width = stacks shared, node colour = bench standing as above.</p>')
    parts.append(together_svg(pairs, colour))
    parts.append("</section>")
    counts = {k: sum(1 for v, _ in stand.values() if v == k) for k in LABEL}
    parts.append('<section id="not-proven"><h2>What is not proven</h2>'
                 f'<p>{counts["never"]} kit pieces never run. {counts["costs"]} measured as costing. '
                 f'{counts["unearned"]} run without earning a receipt (a wrong run, or no saving). '
                 f'{len(void)} sheet labels are void (a copy that held the answer or a broken copy): their rows are never a result.</p>'
                 '<p class="muted">Source: workshop/vaults/wayfinder/first-whole-preset/TESTS.md, the lines that say so.</p><ul>')
    for line in not_proven(repo):
        parts.append(f"<li>{e(line)}</li>")
    parts.append("</ul></section>")
    return "\n".join(parts)


CSS = """
:root{--bg:#fbfaf7;--fg:#1c1b19;--muted:#67645c;--card:#ffffff;--line:#e2ded4;--receipt:#2f7d4f;--costs:#b4482f;--unearned:#a5771c;--never:#8a8780;--bar:#2f6f9f}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#171614;--fg:#ece9e2;--muted:#a09c93;--card:#211f1c;--line:#37342e;--receipt:#6cc08f;--costs:#e88b6e;--unearned:#d9b35a;--never:#8f8b82;--bar:#7fb3da}}
:root[data-theme="dark"]{--bg:#171614;--fg:#ece9e2;--muted:#a09c93;--card:#211f1c;--line:#37342e;--receipt:#6cc08f;--costs:#e88b6e;--unearned:#d9b35a;--never:#8f8b82;--bar:#7fb3da}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:860px;margin:0 auto;padding:16px}
h1{font-size:1.6rem;margin:.2em 0}h2{font-size:1.25rem;border-bottom:1px solid var(--line);padding-bottom:4px;margin-top:1.6em}
h3{font-size:1rem;margin:.9em 0 .3em}
section{margin-bottom:12px}
code{font:13px ui-monospace,Menlo,Consolas,monospace;overflow-wrap:anywhere}
.muted{color:var(--muted);font-size:14px}.small{font-size:14px}
.group{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:8px 12px;margin:8px 0}
.piece{padding:3px 0;border-bottom:1px dotted var(--line);font-size:15px}
.piece:last-child{border-bottom:0}
.chip{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px;vertical-align:middle}
.chip.receipt{background:var(--receipt)}.chip.costs{background:var(--costs)}.chip.unearned{background:var(--unearned)}.chip.never{background:var(--never)}
.piece.costs{color:var(--costs)}
.legend{font-size:14px}
.preset,.result{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:8px 12px;margin:8px 0}
.preset p{margin:.3em 0}
.result{font-size:15px}
svg{width:100%;height:auto;max-width:560px;display:block;margin:8px 0}
.bar{fill:var(--bar)}.axis{fill:var(--fg);font-size:12px}
.edge{stroke:var(--fg);opacity:.25}.node.receipt{fill:var(--receipt)}.node.costs{fill:var(--costs)}.node.unearned{fill:var(--unearned)}.node.never{fill:var(--never)}
ul{padding-left:20px}li{margin:4px 0;font-size:15px}
"""


def snapshot(repo: Path, out: Path, status: dict) -> Path:
    """Idea #50: `ghm api status` and the atlas standing counts as one static page (no script, nothing fetched), for a
    scheduled job to publish; a private artifact cannot reach a local `ghm api`, so the page carries its data."""
    e = html.escape
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    kits = [p for p in pieces(repo) if p["group"]]
    rows = usage(repo)
    comps, proven, lead = compare(rows, void_labels(repo)), holding_stacks(repo), lead_pieces(rows)
    counts = dict.fromkeys(LABEL, 0)
    for p in kits:
        counts[standing(p, comps, proven, lead)[0]] += 1
    used = round(100 * counts["receipt"] / len(kits)) if kits else 0
    spaces = status.get("workspaces", []) or []
    trs = "".join(f'<tr><td><code>{e(str(w.get("path", "?")))}</code></td><td>{"alive" if w.get("alive", True) else "GONE"}</td>'
                  f'<td>{e(", ".join(map(str, w.get("faults", []) or [])) or "none")}</td><td>{e(str(w.get("stack", w.get("preset", ""))))}</td></tr>'
                  for w in spaces) or '<tr><td colspan="4" class="muted">no workspace tracked</td></tr>'
    doc = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GithubMaster status</title><style>{CSS}</style></head>
<body><main><section id="status"><h1>GithubMaster status</h1>
<p class="muted">Snapshot {e(stamp)} by workshop/bench/atlasGHM.py --snapshot. GithubMaster {e(str(status.get("version", "?")))} at
<code>{e(str(status.get("home", "?")))}</code> on {e(str(status.get("platform", "?")))}.</p>
<p>Kit pieces with a bench receipt: <b>{counts["receipt"]}</b> of {len(kits)} ({used}%); costing {counts["costs"]}; run without a receipt {counts["unearned"]}; never run {counts["never"]}.</p>
<table><tr><th>workspace</th><th>alive</th><th>faults</th><th>stack</th></tr>{trs}</table></section></main></body></html>
"""
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")
    return out


def build(repo: Path, out: Path) -> Path:
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    files = []
    for rel in SOURCES:
        target = repo / rel
        paths = sorted(target.glob("*.json")) if target.is_dir() else [target]
        for path in paths:
            if path.is_file():
                data = path.read_bytes()
                files.append(f"{path.relative_to(repo).as_posix()} ({len(data.splitlines())} lines, sha256 {hashlib.sha256(data).hexdigest()[:12]})")
    body = page(repo, stamp)
    source = "<ul class=\"small\">" + "".join(f"<li><code>{html.escape(f)}</code></li>" for f in files) + "</ul>"
    doc = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GithubMaster atlas</title><style>{CSS}</style></head>
<body><main>{body}
<section id="sources"><h2>Where the numbers come from</h2><p class="muted">Generated {html.escape(stamp)} by workshop/bench/atlasGHM.py
from these files at the commit it was run on:</p>{source}</section></main></body></html>
"""
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")
    return out


def selftest() -> int:
    bad = []
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "made"
        (repo / "workshop/maps").mkdir(parents=True)
        (repo / "loadout/presets/use").mkdir(parents=True)
        (repo / "workshop/bench").mkdir(parents=True)
        (repo / TESTS).parent.mkdir(parents=True)
        (repo / "workshop/maps/PIECES.md").write_text("\n".join([
            "# Every piece", "| piece | what it is | refuses to go without | in stacks |", "|---|---|---|---|",
            "| `kits/find/alpha/alpha.base` | Alpha finds a thing. | not benched yet: run the full bench |  |",
            "| `kits/shrink/beta/beta.base` | Beta shrinks output. |  | full |",
            "| `kits/shrink/gamma/gamma.base` | Gamma shrinks more. |  | full |",
            "| `kits/remember/delta/delta.base` | Delta remembers. |  |  |",
            "| `kits/test/epsilon/epsilon.base` | Epsilon tests. | not benched yet: run the full bench |  |",
            "| `kits/test/zeta/zeta.base` | Zeta, in no stack and no run. |  |  |",
            "| `starts/x/startx/startx.base` | A start, not a kit. | an empty folder |  |"]) + "\n", encoding="utf-8")
        (repo / "workshop/bench/STACKS.md").write_text("\n".join([
            "# What stacks on what", "## Stacks proven and measured", "| stack | pieces | holds | files |", "|---|---|---|---|",
            "| **stack one** | delta.base + graphify.base+map | \u2713 | 3 |", "## Every pair", "| **pair** | nothing | \u2713 |"]) + "\n",
            encoding="utf-8")
        (repo / "loadout/stacks").mkdir(parents=True)
        (repo / "loadout/stacks/s1.txt").write_text("# a stack\nkits/shrink/beta/beta.base\nkits/shrink/gamma/gamma.base\n", encoding="utf-8")
        (repo / "loadout/stacks/s2.txt").write_text("stack s1\nkits/remember/delta/delta.base\n", encoding="utf-8")
        (repo / "loadout/presets/use/lean-long.json").write_text(json.dumps({
            "name": "lean-long", "for": "Long work where time is cheap. Second sentence.",
            "pieces": ["beta.base", "gamma.base --off x"]}), encoding="utf-8")
        (repo / TESTS).write_text("\n".join([
            "# Test memory", "[void] every wide row with sheet label c0ffee123456 = lead only, never a result",
            "[reads] reads.search no receipt yet; 3 runs a side"]) + "\n", encoding="utf-8")
        rows = []
        for sheet, model in (("S1 aaaaaaaaaaaa", "haiku"), ("c0ffee123456 x", "haiku")):
            for i in range(3):
                rows.append({"arm": "bare", "model": model, "sheet": sheet, "cost_list_usd": 0.010, "verdict": "RIGHT"})
                rows.append({"arm": "x+beta.base", "model": model, "sheet": sheet, "cost_list_usd": 0.020, "verdict": "RIGHT"})
                rows.append({"arm": "x+gamma.base", "model": model, "sheet": sheet, "cost_list_usd": 0.005, "verdict": "RIGHT"})
                rows.append({"arm": "lean-long", "model": model, "sheet": sheet,
                             "cost_list_usd": 0.001 if sheet.startswith("c0") else 0.004, "verdict": "RIGHT"})
        (repo / "workshop/bench/usage.txt").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
        with (repo / "workshop/bench/usage.txt").open("a", encoding="utf-8") as f:      # an api_error row must not be counted
            f.write(json.dumps({"arm": "bare", "model": "haiku", "sheet": "S1 aaaaaaaaaaaa", "cost_list_usd": 0.0,
                                "verdict": "WRONG", "stop": "api_error"}) + "\n")
        bad += ["api_error counted"] * (len(usage(repo)) != len(rows))
        cards, builds = repo / "workshop/maps/domains", repo / "apps/modular/builds"
        for rel, text in (("modular/README.md", "# Synth\n\n<!-- home: x -->\n- desk.md\n<!-- /home -->\n\nThe synth line.\n"), ("modular/desk.md", "# Desk: a place to build\n\n- where: `a/desk`\n"),
                          ("fun/README.md", "# Fun\n\nThe fun line.\n"), ("fun/dice.md", "# Dice: roll <two>\n\n- where: b/dice\n")):
            (cards / rel).parent.mkdir(parents=True, exist_ok=True)
            (cards / rel).write_text(text, encoding="utf-8")
        builds.mkdir(parents=True)
        (builds / "echo.json").write_text(json.dumps({"name": "Echo", "about": "says it back"}), encoding="utf-8")
        (builds / "torn.json").write_text("{", encoding="utf-8")
        got = [(d["id"], [c[0] for c in d["cards"]]) for d in domains(repo)]
        bad += [f"domains read wrong: {got}"] * (got != [("modular", ["Desk", "Echo", "torn"]), ("fun", ["Dice"])])
        out = build(repo, Path(t) / "ATLAS.html")
        doc = out.read_text(encoding="utf-8")
        bad += ["a domain, its card or a build is not on the page"] * any(x not in doc for x in (
            'id="domain-modular"', 'id="domain-fun"', "The synth line.", "says it back", "roll &lt;two&gt;", "a/desk"))
        groups = doc.split('<section id="results">')[1].split("</section>")[0] if '<section id="results">' in doc else ""
        for name, want in (("alpha.base", "never"), ("beta.base", "costs"), ("gamma.base", "receipt"), ("delta.base", "receipt"),
                           ("epsilon.base", "never"), ("zeta.base", "never")):
            count = doc.count(f'data-piece="{name}"')
            bad += [f"{name} is on the page {count} times, not once"] * (count != 1)
            bad += [f"{name} is not coloured {want}"] * (f'class="piece {want}" data-piece="{name}"' not in doc)
        bad += ["the start is drawn in a kit group"] * ('data-piece="startx.base"' in doc)
        bad += ["a row of the Every pair table was read as a stack"] * ("pair" in holding_stacks(repo))
        bad += ["a holding stack's piece was not read"] * ("delta.base" not in holding_stacks(repo))
        for group in ("find", "shrink", "remember", "test"):
            bad += [f"the group {group} is missing"] * (f'id="group-{group}"' not in doc)
        bad += ["the void sheet gave a result"] * ("c0ffee123456" in groups)
        bad += ["the preset lean-long is not on the page with its measured row"] * (
            "lean-long" not in doc or "measured: 3 runs" not in doc)
        bad += ["an external script, style, font or image is loaded"] * any(
            s in doc for s in ("<script", "<link", "http://", "https://", "<img"))
        pairs = together(repo)
        bad += [f"stacks-together pairs wrong: {pairs}"] * (pairs != {("beta.base", "gamma.base"): 2, ("beta.base", "delta.base"): 1,
                                                                      ("delta.base", "gamma.base"): 1})
        bad += ["the together edge is not drawn"] * ('data-edge="beta.base|gamma.base"' not in doc)
        bad += ["a together node is not coloured by its standing"] * ('class="node costs" data-node="beta.base"' not in doc)
        snap = snapshot(repo, Path(t) / "S.html", {"version": "9", "workspaces": [{"path": "/w/one", "alive": True, "faults": ["f1"]}]})
        stext = snap.read_text(encoding="utf-8")
        bad += ["the snapshot misses a workspace, its fault or the receipt count"] * (
            "/w/one" not in stext or "f1" not in stext or "<b>2</b> of 6" not in stext)
        bad += ["the snapshot loads a script"] * ("<script" in stext)
        # a cheaper arm that answered wrong, or an arm that saved nothing, has no receipt
        mk = lambda pct, right: [{"arm": "x+p", "runs": 3, "right": right, "pct": pct}]
        for pct, right, want in ((-50.0, 0, "unearned"), (-50.0, 2, "unearned"), (0.0, 3, "unearned"), (-1.0, 3, "receipt"),
                                 (1.0, 3, "costs"), (1.0, 0, "costs")):
            got = standing({"name": "p"}, mk(pct, right), {"p"}, set())[0]
            bad += [f"{right}/3 right at {pct:+.0f}% stands as {got}, not {want}"] * (got != want)
        tie = [dict(mk(-50.0, 3)[0]), dict(mk(-50.0, 1)[0])]
        bad += ["of two comparisons with as many runs, the wrong one was passed over"] * (
            standing({"name": "p"}, tie, set(), set())[0] != "unearned")
        bad += ["the dark-mode rule is missing"] * ("prefers-color-scheme: dark" not in doc)
        bad += ["the phone viewport is missing"] * ('name="viewport"' not in doc)
    for item in bad:
        print("  " + item)
    print("ATLAS FAILED" if bad else "ATLAS OK (a made-up repo: 6 kit pieces in their groups once each, a start kept out, "
          "a stack-held receipt, a void sheet never a result, a measured preset, both domains with their cards and builds, no external asset)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="the whole of GithubMaster on one page")
    ap.add_argument("repo", nargs="?", type=Path, default=REPO)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--snapshot", type=Path, default=None, help="write the status snapshot page here")
    ap.add_argument("--status", type=Path, default=None, help="a saved `ghm api status` JSON (default: run it)")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.snapshot:
        import subprocess
        text = a.status.read_text(encoding="utf-8") if a.status else subprocess.run(
            [sys.executable, "-B", str(REPO / "loadout/ghmGHM.py"), "api", "status"], capture_output=True, text=True, timeout=300).stdout
        print(f"wrote {snapshot(a.repo, a.snapshot, json.loads(text or '{}'))}")
        sys.exit(0)
    target = a.out or (a.repo / "workshop/maps/ATLAS.html")
    print(f"wrote {build(a.repo, target)}")
