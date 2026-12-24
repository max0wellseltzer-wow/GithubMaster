"""nurseGHM, GithubMaster's nurse (GHM marks a tool that lives in GithubMaster). Takes a workspace's VITAL SIGNS in
one line, so a day can be set beside the day before. The clinicians find faults; the nurse only measures.

    python <GithubMaster>/loadout/nurseGHM.py <repo> [--last N]        one line of vitals, and the change since the
                                                                       last recorded line
    python <GithubMaster>/loadout/nurseGHM.py <repo> --record          the same, and keeps the line (vitals.txt in the
                                                                       git folder every worktree shares; never tracked)
    python <GithubMaster>/loadout/nurseGHM.py <repo> --history         every kept line
    python <GithubMaster>/loadout/nurseGHM.py <repo> --chart [OUT.html] [--no-vaccine]
                                                                       the ECG: one self-contained page of sparklines
    python <GithubMaster>/loadout/nurseGHM.py --selftest

The signs, each read by the tool that owns it (none is measured twice):
  pulse      commits in the last 24 hours (git)
  weight     the start load this can count without a start, in KB (acupuncturistGHM.load)
  hearing    the share of start and prompt hook voices with asks that sessions acted on (audiologistGHM)
  digestion  the share of read bytes later named again (gastroenterologistGHM)
  allergy    the share of tool-result bytes that were error text (allergistGHM)
Hearing, digestion and allergy read the newest LAST transcripts; with none, each reads `-`. It changes nothing but
vitals.txt, and only with --record. It always exits 0: a vital sign is a number, not a verdict.

--chart draws the signs over time (Tufte's sparklines: word-sized lines, no axes, the low and the high marked, the
last value written beside) into one HTML file with no script and no fetch, readable light or dark. Each point is
computed again from what is kept, cheaply, not only from vitals.txt:
  commits/day   git log, every day from the first commit to today
  start load    the same count as weight, at the last commit of each day: CLAUDE.md, .claude/rules and the skills'
                frontmatter read from that commit (git cat-file) into a scratch folder; nothing is checked out
  hearing, digestion   the newest max(--last, 120) transcripts, grouped by the day each was last written
  kept          vitals.txt lines, where a day has no computed point
A repo with GithubMaster's bench (workshop/bench/) adds three more:
  dead share    of the judged exam runs, the share on DEAD questions (itemsGHM), with the rows up to each day
  vaccine held  of the hostile payloads, the share some hook refused (vaccineGHM on the safe stack; today only,
                about 12 s; --no-vaccine skips it)
  learning      per kind of fix, the cumulative count against the commit's place, log-log, with the power-law fit
                (historyGHM --learning): a curve that bends flat is GHM learning
OUT defaults to workshop/maps/pictures/ecg.html when the repo has that home (never tracked), else ecg.html beside
vitals.txt in the git folder.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
import allergistGHM  # noqa: E402
import audiologistGHM  # noqa: E402
import gastroenterologistGHM  # noqa: E402
from acupuncturistGHM import common, git, load  # noqa: E402

LAST = 30
KEPT = "vitals.txt"
SIGNS = ("pulse", "weight", "hearing", "digestion", "allergy")


def vital_pct(part: float, whole: float) -> str:
    return f"{100 * part / whole:.0f}%" if whole else "-"


def take_vitals(repo: Path, last: int = LAST, paths: list[Path] | None = None) -> dict:
    """The vital signs of one workspace, as strings. `paths` replaces the transcripts (a test's own)."""
    repo = Path(repo).resolve()
    out, code = git(repo, "rev-list", "--count", "--since=24.hours", "HEAD")
    paths = allergistGHM.collect(repo, last) if paths is None else paths
    heard = audiologistGHM.acted_share(audiologistGHM.hearing(paths))
    ate = gastroenterologistGHM.digestion(paths)
    errs = allergistGHM.analyze(paths)
    return {"pulse": out if code == 0 and out.isdigit() else "-",
            "weight": f"{sum(load(repo).values()) / 1000:.1f}KB",
            "hearing": vital_pct(*heard),
            "digestion": vital_pct(ate["read_bytes"] - ate["waste"], ate["read_bytes"]),
            "allergy": vital_pct(errs["err_bytes"], errs["total"])}


def vitals_line(signs: dict, day: str) -> str:
    return day + "  " + "  ".join(f"{name}={signs[name]}" for name in SIGNS)


def signs_of(line: str) -> dict:
    return dict(part.split("=", 1) for part in line.split()[1:] if "=" in part)


def moved_since(now: dict, before: dict) -> str:
    """Each sign that moved since the last kept line: `weight 13.6KB->19.8KB`."""
    moved = [f"{name} {before[name]}->{now[name]}" for name in SIGNS if name in before and before[name] != now[name]]
    return "since last: " + (", ".join(moved) if moved else "no change")


def vitals_book(repo: Path) -> Path | None:
    folder = common(Path(repo).resolve())
    return folder / KEPT if folder else None


def pulse_days(repo: Path) -> list:
    """[(day, commits that day)] from the first commit's day to the last, empty days as 0."""
    from datetime import date, timedelta
    out, code = git(Path(repo), "log", "--format=%cs")
    days = [d for d in out.splitlines() if len(d) == 10] if code == 0 else []
    if not days:
        return []
    count: dict = {}
    for d in days:
        count[d] = count.get(d, 0) + 1
    first, last = date.fromisoformat(min(days)), date.fromisoformat(max(days))
    return [((first + timedelta(i)).isoformat(), count.get((first + timedelta(i)).isoformat(), 0))
            for i in range((last - first).days + 1)]


def load_at(repo: Path, rev: str) -> int:
    """The start load (acupuncturistGHM.load, in bytes) as it stood at one commit, from git objects alone."""
    import subprocess
    import tempfile
    names = subprocess.run(["git", "ls-tree", "-r", "-z", "--name-only", rev, "--", "CLAUDE.md", ".claude/CLAUDE.md",
                            ".claude/rules", ".claude/skills", ".claude/settings.json"], cwd=repo, capture_output=True)
    want = [n for n in names.stdout.decode("utf-8", "replace").split("\0") if n and (
        not n.startswith(".claude/skills/") or n.count("/") == 3 and n.endswith("/SKILL.md"))
        and (not n.startswith(".claude/rules/") or n.endswith(".md"))]
    if not want:
        return 0
    got = subprocess.run(["git", "cat-file", "--batch"], cwd=repo, capture_output=True,
                         input="".join(f"{rev}:{n}\n" for n in want).encode("utf-8"))
    blob, at = got.stdout, 0
    with tempfile.TemporaryDirectory() as tmp:
        for n in want:
            head_end = blob.index(b"\n", at)
            head = blob[at:head_end].split()
            if len(head) < 3 or head[1] != b"blob":
                at = head_end + 1
                continue
            size = int(head[2])
            body = blob[head_end + 1:head_end + 1 + size]
            at = head_end + 1 + size + 1
            dest = Path(tmp) / n
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(body)
        return sum(load(Path(tmp)).values())


def transcript_days(paths: list) -> dict:
    """{day: (hearing %, digestion %)} over the transcripts last written that day (None where a day has no share)."""
    from datetime import date
    byday: dict = {}
    for path in paths:
        try:
            byday.setdefault(date.fromtimestamp(Path(path).stat().st_mtime).isoformat(), []).append(Path(path))
        except OSError:
            continue
    out = {}
    for day, group in sorted(byday.items()):
        acted, told = audiologistGHM.acted_share(audiologistGHM.hearing(group))
        ate = gastroenterologistGHM.digestion(group)
        out[day] = (100 * acted / told if told else None,
                    100 * (ate["read_bytes"] - ate["waste"]) / ate["read_bytes"] if ate["read_bytes"] else None)
    return out


def dead_share_days(bench: Path) -> list:
    """[(day, % of judged runs on dead questions)] with the bench rows up to each day (itemsGHM)."""
    import importlib
    sys.path.insert(0, str(bench))
    items, arms = importlib.import_module("itemsGHM"), importlib.import_module("armsGHM")
    rows = arms.load(bench / "usage.txt")     # armsGHM reads usage.d/ through rowsGHM; no rows: []
    out = []
    for day in sorted({str(r.get("t") or "")[:10] for r in rows if str(r.get("t") or "")[:4].isdigit()}):
        upto = [r for r in rows if str(r.get("t") or "")[:10] <= day]
        found = items.items_report(items.item_rows(upto), "", items.item_costs(upto))
        runs = sum(r["runs"] for r in found)
        if runs:
            out.append((day, 100 * sum(r["runs"] for r in found if r["dead"]) / runs))
    return out


def vaccine_share(bench: Path) -> float | None:
    """% of hostile payloads some hook of the safe stack refused, today (vaccineGHM)."""
    import importlib
    sys.path.insert(0, str(bench))
    lines = importlib.import_module("vaccineGHM").run_stack("safe")
    held = sum(x.startswith("HELD") for x in lines)
    gaps = sum(x.startswith("GAP") for x in lines)
    return 100 * held / (held + gaps) if held + gaps else None


def spark_svg(points: list, width: int = 260, height: int = 34, log: bool = False) -> str:
    """A sparkline: [(x number, y)] as a polyline, the low and high dotted, the last value a red dot."""
    pts = [(x, y) for x, y in points if y is not None]
    if not pts:
        return f'<svg class="sp" width="{width}" height="{height}"></svg>'
    xs, ys = [x for x, _ in pts], [y for _, y in pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    px = lambda x: 3 + (width - 6) * ((x - x0) / (x1 - x0) if x1 > x0 else 0.5)
    py = lambda y: height - 3 - (height - 6) * ((y - y0) / (y1 - y0) if y1 > y0 else 0.5)
    line = " ".join(f"{px(x):.1f},{py(y):.1f}" for x, y in pts)
    lo, hi = pts[ys.index(y0)], pts[ys.index(y1)]
    dots = "".join(f'<circle class="{c}" cx="{px(x):.1f}" cy="{py(y):.1f}" r="2"/>' for c, (x, y) in
                   (("lo", lo), ("hi", hi), ("last", pts[-1])))
    shape = f'<polyline class="ln" points="{line}"/>' if len(pts) > 1 else ""
    return f'<svg class="sp" width="{width}" height="{height}" viewBox="0 0 {width} {height}">{shape}{dots}</svg>'


def loglog_svg(points: list, fit: dict | None, width: int = 150, height: int = 90) -> str:
    """Cumulative count against commit place on log axes, with the fitted power law as a dashed line."""
    import math
    if not points:
        return ""
    lx = [math.log(x) for x, _ in points]
    ly = [math.log(y) for _, y in points]
    mx, my = max(max(lx), 1e-9), max(max(ly), 1e-9)
    px = lambda v: 4 + (width - 8) * v / mx
    py = lambda v: height - 4 - (height - 8) * v / my
    line = " ".join(f"{px(a):.1f},{py(b):.1f}" for a, b in zip(lx, ly))
    fitline = ""
    if fit:
        a0, a1 = 0.0, mx
        b0, b1 = math.log(fit["a"]), math.log(fit["a"]) + fit["alpha"] * mx
        fitline = f'<line class="fit" x1="{px(a0):.1f}" y1="{py(b0):.1f}" x2="{px(a1):.1f}" y2="{py(b1):.1f}"/>'
    diag = f'<line class="ref" x1="{px(0):.1f}" y1="{py(ly[-1] - lx[-1]):.1f}" x2="{px(mx):.1f}" y2="{py(ly[-1]):.1f}"/>'
    return (f'<svg class="ll" width="{width}" height="{height}" viewBox="0 0 {width} {height}">{diag}{fitline}'
            f'<polyline class="ln" points="{line}"/></svg>')


def ecg_series(repo: Path, last: int = LAST, paths: list | None = None, vaccine: bool = True) -> dict:
    """Every series the ECG draws: {"rows": [(name, unit, [(day, value)], source)], "learning": [(kind, points, fit)]}."""
    from datetime import date
    repo = Path(repo).resolve()
    rows = []
    pulse = pulse_days(repo)
    rows.append(("commits/day", "", pulse, "git log"))
    out, code = git(repo, "log", "--first-parent", "--format=%H %cs")
    lastof: dict = {}
    for line in (out.splitlines() if code == 0 else []):
        h, _, d = line.partition(" ")
        lastof.setdefault(d, h)      # newest first: the first seen is the day's last commit
    weight = [(d, load_at(repo, h) / 1000) for d, h in sorted(lastof.items())]
    book = vitals_book(repo)
    kept = [(x.split()[0], signs_of(x)) for x in (book.read_text(encoding="utf-8").splitlines()
                                                    if book and book.is_file() else []) if x.strip()]
    paths = allergistGHM.collect(repo, max(last, 120)) if paths is None else paths
    td = transcript_days(paths)
    hear = {d: v[0] for d, v in td.items() if v[0] is not None}
    dig = {d: v[1] for d, v in td.items() if v[1] is not None}
    for d, signs in kept:
        for name, into in (("hearing", hear), ("digestion", dig)):
            v = signs.get(name, "-")
            if v.endswith("%") and d not in into:
                into[d] = float(v[:-1])
    rows.append(("start load", "KB", weight, "CLAUDE.md + rules + skill lines at each day's last commit"))
    rows.append(("hearing", "%", sorted(hear.items()), "start/prompt voices acted on (audiologist)"))
    rows.append(("digestion", "%", sorted(dig.items()), "read bytes named again (gastroenterologist)"))
    learning = []
    bench = repo / "workshop" / "bench"
    if (bench / "itemsGHM.py").is_file():
        rows.append(("dead share", "%", dead_share_days(bench), "judged runs on dead exam questions (itemsGHM)"))
        if vaccine:
            v = vaccine_share(bench)
            rows.append(("vaccine held", "%", [(date.today().isoformat(), v)] if v is not None else [],
                         "hostile payloads some safe-stack hook refused (vaccineGHM; today only)"))
    if (bench / "historyGHM.py").is_file():
        import importlib
        sys.path.insert(0, str(bench))
        hist = importlib.import_module("historyGHM")
        pts = hist.learning_points([s for _, s in hist.dated_subjects(repo)])
        learning = [(k, p, hist.learning_fit(p)) for k, p in sorted(pts.items(), key=lambda kv: -len(kv[1]))]
    return {"rows": rows, "learning": learning}


def ecg_html(series: dict, title: str = "") -> str:
    """One self-contained page: a sparkline row per series, then the learning curves as small multiples."""
    from datetime import date
    from html import escape
    def num(day):
        return date.fromisoformat(day).toordinal()
    def fmt(v, unit):
        return "-" if v is None else (f"{v:.0f}{unit}" if abs(v) >= 10 or unit == "%" or v == int(v) else f"{v:.1f}{unit}")
    body = []
    for name, unit, pts, source in series["rows"]:
        vals = [v for _, v in pts if v is not None]
        span = f"{pts[0][0]} .. {pts[-1][0]}" if pts else "no points"
        body.append(f'<tr data-series="{escape(name)}" data-points="{len(vals)}"><th>{escape(name)}</th>'
                    f'<td>{spark_svg([(num(d), v) for d, v in pts])}</td>'
                    f'<td class="v">{fmt(vals[-1] if vals else None, unit)}</td>'
                    f'<td class="r">{fmt(min(vals), unit) if vals else "-"} .. {fmt(max(vals), unit) if vals else "-"}</td>'
                    f'<td class="s">{escape(span)}, {len(vals)} points; {escape(source)}</td></tr>')
    cards = []
    for kind, pts, fit in series["learning"]:
        verdict = fit["verdict"] if fit else "too few"
        figure = f"b {fit['b']:+.2f} &#177; {fit['se']:.2f}" if fit else ""
        cards.append(f'<figure data-kind="{escape(kind)}" class="{verdict.lower().replace(" ", "")}">'
                     f'{loglog_svg(pts, fit)}<figcaption><b>{escape(kind)}</b> {len(pts)}<br/>{figure} '
                     f'<span class="verdict">{verdict}</span></figcaption></figure>')
    style = ("body{--bg:#fff;--fg:#1d2433;--dim:#7a8396;--line:#2a3550;--lo:#2f6fd6;--hi:#1a8f4a;--last:#c8323c;"
             "--rule:#e3e7ee;background:var(--bg);color:var(--fg);font:14px/1.45 system-ui,sans-serif;margin:2em;"
             "max-width:1100px}"
             "@media (prefers-color-scheme: dark){body{--bg:#12161d;--fg:#e6e9ef;--dim:#8d97a8;--line:#cfd6e4;"
             "--lo:#6ea2ff;--hi:#43c97a;--last:#ff6b72;--rule:#2a313d}}"
             "table{border-collapse:collapse}th{text-align:left;font-weight:600;padding-right:1em}"
             "td,th{border-bottom:1px solid var(--rule);padding:.35em .6em .35em 0;vertical-align:middle}"
             ".v{font-weight:700;color:var(--last);text-align:right}.r,.s{color:var(--dim);font-size:12px}"
             ".ln{fill:none;stroke:var(--line);stroke-width:1.2}.lo{fill:var(--lo)}.hi{fill:var(--hi)}"
             ".last{fill:var(--last)}.fit{stroke:var(--last);stroke-dasharray:3 2}.ref{stroke:var(--rule)}"
             "figure{display:inline-block;margin:0 .8em 1em 0;vertical-align:top}figcaption{font-size:12px}"
             ".learning .verdict{color:var(--hi)}.worsening .verdict{color:var(--last)}.flat .verdict,"
             ".thin .verdict{color:var(--dim)}h1{font-size:20px}h2{font-size:16px;margin-top:2em}p{color:var(--dim)}")
    learn = ("" if not cards else
             "<h2>Learning curves: is GHM learning?</h2><p>Per kind of fix (historyGHM): cumulative count against the "
             "commit's place, both on log scales, and the power-law fit (dashed). The grey diagonal is a steady rate "
             "(slope 1). Slope alpha &lt; 1 (b = 1 - alpha &gt; 0): repeats of that fix get rarer as the repo ages, "
             "Wright's law read backward. Points are cumulative, so the &#177; is too small: a lead, not a ruling.</p>"
             + "".join(cards))
    return ("<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\"/><meta name=\"color-scheme\" "
            f"content=\"light dark\"/><title>ECG {escape(title)}</title><style>{style}</style></head><body>"
            f"<h1>ECG of {escape(title)}</h1><p>Sparklines, oldest left. Blue dot the low, green the high, red the last "
            f"value (written beside). Written {date.today().isoformat()} by loadout/nurseGHM.py --chart.</p>"
            f"<table>{''.join(body)}</table>{learn}</body></html>\n")


def ecg_write(repo: Path, out: Path | None = None, last: int = LAST, vaccine: bool = True) -> Path:
    repo = Path(repo).resolve()
    home = repo / "workshop" / "maps" / "pictures"
    out = out or (home / "ecg.html" if home.is_dir() else (vitals_book(repo) or repo / KEPT).parent / "ecg.html")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(ecg_html(ecg_series(repo, last, vaccine=vaccine), repo.name), encoding="utf-8", newline="\n")
    return out


def selftest() -> int:
    """Signs from a planted repo and planted transcripts; a kept line is compared and appended."""
    import json
    import os
    import subprocess
    import tempfile
    cases = []
    # A gate may run this from inside a git hook, whose GIT_DIR and GIT_INDEX_FILE would point every git call here
    # at the real repository: the planted one must be the only one git sees.
    saved = {k: os.environ.pop(k) for k in [k for k in os.environ if k.startswith("GIT_")]}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = Path(tmp)
        repo = root / "ws"
        repo.mkdir()
        (repo / "CLAUDE.md").write_text("x" * 2000, encoding="utf-8")
        for args in (["init", "-q"], ["add", "."], ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
                                                    "-c", "core.hooksPath=/dev/null", "commit", "-qm", "one", "--no-verify"]):
            subprocess.run(["git", *args], cwd=repo, capture_output=True)
        rows = [json.dumps({"type": "attachment", "attachment": {"type": "hook_success", "hookEvent": "SessionStart",
                                                                 "content": "toolGHM: run `git status` now"}}),
                json.dumps({"type": "assistant", "message": {"content": [
                    {"type": "tool_use", "id": "r", "name": "Read", "input": {"file_path": "/w/a.md"}},
                    {"type": "tool_use", "id": "g", "name": "Bash", "input": {"command": "git status"}}]}}),
                json.dumps({"type": "user", "message": {"content": [
                    {"type": "tool_result", "tool_use_id": "r", "content": "a" * 300},
                    {"type": "tool_result", "tool_use_id": "g", "content": "e" * 100, "is_error": True}]}})]
        t = root / "s.jsonl"
        t.write_text("\n".join(rows) + "\n", encoding="utf-8")
        signs = take_vitals(repo, paths=[t])
        cases.append(("the pulse counts today's commits", signs["pulse"] == "1"))
        cases.append(("the weight is the start load", signs["weight"] == "2.0KB"))
        cases.append(("hearing counts an obeyed voice", signs["hearing"] == "100%"))
        cases.append(("digestion counts an unnamed read as waste", signs["digestion"] == "0%"))
        cases.append(("allergy is the error byte share", signs["allergy"] == "25%"))
        cases.append(("no transcripts read as -", take_vitals(repo, paths=[])["hearing"] == "-"))
        line = vitals_line(signs, "2026-12-14")
        cases.append(("a kept line reads back", signs_of(line) == signs))
        before = dict(signs, weight="1.0KB")
        cases.append(("a moved sign is named", moved_since(signs, before) == "since last: weight 1.0KB->2.0KB"))
        cases.append(("nothing moved says so", moved_since(signs, signs) == "since last: no change"))
        cases.append(("vitals are kept in the git folder", (vitals_book(repo) or Path()).parent.name == ".git"))
        # the ECG: a second day's commit with a bigger CLAUDE.md, a bench-less repo, planted transcripts
        (repo / "CLAUDE.md").write_text("y" * 5000, encoding="utf-8")
        env = {**os.environ, "GIT_AUTHOR_DATE": "2030-01-03T12:00:00", "GIT_COMMITTER_DATE": "2030-01-03T12:00:00"}
        for args in (["add", "."], ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
                                    "-c", "core.hooksPath=/dev/null", "commit", "-qm", "two", "--no-verify"]):
            subprocess.run(["git", *args], cwd=repo, capture_output=True, env=env)
        pulse = pulse_days(repo)
        cases.append(("commits/day fills the empty days", len(pulse) > 2 and pulse[-1] == ("2030-01-03", 1)
                      and sum(n for _, n in pulse) == 2))
        first = subprocess.run(["git", "rev-list", "--max-parents=0", "HEAD"], cwd=repo, capture_output=True, text=True).stdout.strip()
        cases.append(("start load at a past commit", load_at(repo, first) == 2000 and load_at(repo, "HEAD") == 5000))
        series = ecg_series(repo, paths=[t], vaccine=False)
        names = [r[0] for r in series["rows"]]
        cases.append(("a bench-less repo draws the four git and transcript series",
                      names == ["commits/day", "start load", "hearing", "digestion"] and not series["learning"]))
        series["learning"] = [("windows", [(1, 1), (2, 2), (4, 3), (8, 4)], {"alpha": 0.5, "b": 0.5, "se": 0.1, "a": 1.0,
                                                                             "n": 4, "verdict": "thin"})]
        page = ecg_html(series, "ws")
        chart = root / "ecg.html"
        chart.write_text(page, encoding="utf-8")
        try:
            import xml.etree.ElementTree as ET
            tree = ET.fromstring(page.split("\n", 1)[1])
            drawn = {tr.get("data-series"): int(tr.get("data-points")) for tr in tree.iter("tr")}
            cases.append(("the page is well-formed and holds every series",
                          drawn.get("commits/day", 0) > 2 and drawn.get("start load") == 2 and drawn.get("hearing") == 1))
            cases.append(("the learning curves are drawn", any(f.get("data-kind") == "windows" for f in tree.iter("figure"))))
        except ET.ParseError as exc:
            cases.append((f"the page is well-formed XHTML ({exc})", False))
        cases.append(("the page fetches nothing and runs nothing",
                      "<script" not in page and "src=" not in page and "@import" not in page and "prefers-color-scheme: dark" in page))
        cases.append(("ecg_write writes where it is told", ecg_write(repo, root / "out" / "e.html", vaccine=False).is_file()))
    os.environ.update(saved)
    problems = [label for label, held in cases if not held]
    for p in problems:
        print("  " + p, file=sys.stderr)
    print("NURSE " + ("FAILED" if problems else f"OK ({len(cases)} cases)"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:2] in (["--help"], ["-h"]):
        sys.exit(print(__doc__))
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    argv = sys.argv[1:]
    last = LAST
    if "--last" in argv:
        i = argv.index("--last")
        try:
            last = int(argv[i + 1])
            del argv[i:i + 2]
        except (IndexError, ValueError):
            sys.exit("nurseGHM: --last needs a number")
    if "--chart" in argv:
        i = argv.index("--chart")
        named = argv[i + 1] if i + 1 < len(argv) and argv[i + 1].endswith((".html", ".htm")) else ""
        rest = [a for a in argv if not a.startswith("--") and a != named]
        for folder in [Path(a) for a in rest] or [Path(".")]:
            print(f"nurseGHM: wrote {ecg_write(folder, Path(named) if named else None, last, '--no-vaccine' not in argv)}")
        sys.exit(0)
    for folder in [Path(a) for a in argv if not a.startswith("--")]:
        book = vitals_book(folder)
        lines = book.read_text(encoding="utf-8").splitlines() if book and book.is_file() else []
        if "--history" in argv:
            print("\n".join(lines) if lines else f"nurseGHM: {folder}: no vitals kept yet (run with --record)")
            continue
        signs = take_vitals(folder, last)
        now = vitals_line(signs, time.strftime("%Y-%m-%d"))
        print(now)
        print(moved_since(signs, signs_of(lines[-1])) if lines else "since last: nothing kept yet")
        if "--record" in argv and book:
            with book.open("a", encoding="utf-8") as f:
                f.write(now + "\n")
    sys.exit(0)
