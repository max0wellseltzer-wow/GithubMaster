"""The brain's half-life: how long a fact lives before it is changed, measured from git, not guessed.

A fact with no half-life written down is treated as eternal, which is how stale numbers get trusted. This replays the history of
every live note (renames followed), takes each fact-like line that ever existed (8+ words, not a heading), and records when it was
born and when it died: edited or removed. A line still present now is censored, not dead. A Kaplan-Meier estimate then gives each
file its half-life, the age at which half of its lines have been changed, and the brain its own over every live note. Then, among
the lines alive now, it names the ones older than their file's half-life: facts that have outlived most of their siblings and that
nobody has re-checked (if doubt.py marked one WRONG, that is said too). Writes _doubt/halflife.tsv and prints the table.
With --gists it also writes _cold/GISTS.md: one gist and a pointer for every cold note (a seed in ideas/ that is ripe and that no
session opened in the last count), so a session can read the gists first and the notes only when a gist earns it. Nothing is
moved or edited. Standard library only.
Run: python -I -B brain/halflife.py [--top N] [--gists] [--selftest]
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import doubt as D

MIN_WORDS = 8          # a line shorter than this is too small to call a fact (as in sleep.py)
RIPE_DAYS = 14         # a seed this old is ripe, as in pulse.ps1
GIST_CHARS = 220
WORDS = re.compile(r"[A-Za-z0-9]+")
BULLET = re.compile(r"^([-*+]|\d+[.)])\s+(\[[ x]\]\s*)?")
TABLE_RULE = re.compile(r"^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?$")
DIFF = re.compile(r"^diff --git ")
MINUS = re.compile(r"^--- (?:a/)?(.*)$")
PLUS = re.compile(r"^\+\+\+ (?:b/)?(.*)$")
RENAME_FROM = re.compile(r"^rename from (.*)$")
RENAME_TO = re.compile(r"^rename to (.*)$")


def fact(text):
    """The normalized fact on a line, or None when the line states none (heading, rule, fence, too short)."""
    s = " ".join(text.split())
    if not s or s.startswith(("#", "```", "~~~", "<!--")) or TABLE_RULE.match(s):
        return None
    s = BULLET.sub("", s)
    if len(WORDS.findall(s)) < MIN_WORDS:
        return None
    return s


def _unquote(p):
    p = p.strip()
    if p.startswith('"') and p.endswith('"'):
        p = p[1:-1].encode("latin-1", "backslashreplace").decode("unicode_escape")
    return p


def lifetimes(ctx, pathspecs, now):
    """Replay git history oldest-first. Returns ({path: {fact: birth}} alive now, [(path, fact, birth, death)] ended)."""
    # The main line only, with each merge shown as one diff against it: a line removed inside a merge dies at the merge,
    # instead of living forever because plain `log -p` shows no diff for merge commits.
    out = ctx.git("log", "--reverse", "--first-parent", "-m", "--format=COMMIT %H %ct", "-p", "-M", "--no-color", "--", *pathspecs)
    alive, ended, renames = {}, [], {}
    t = None
    path = old = None
    for line in out.splitlines():
        if line.startswith("COMMIT "):
            t = int(line.split()[2])
            path = old = None
            continue
        if t is None:
            continue
        if DIFF.match(line):
            path = old = None
            continue
        m = RENAME_FROM.match(line)
        if m:
            path = _unquote(m.group(1))
            continue
        m = RENAME_TO.match(line)
        if m:
            new = _unquote(m.group(1))
            if path is not None:
                renames[path] = new
                if path in alive:
                    alive[new] = alive.pop(path)
            path = new
            continue
        m = MINUS.match(line)
        if m:
            p = _unquote(m.group(1))
            old = None if p == "/dev/null" else p
            continue
        m = PLUS.match(line)
        if m:
            p = _unquote(m.group(1))
            path = old if p == "/dev/null" else p     # a deleted file: its lines die under their old name
            continue
        if line.startswith("@@") or path is None:
            continue
        if line.startswith("+") and not line.startswith("+++"):
            f = fact(line[1:])
            if f is not None:
                alive.setdefault(path, {}).setdefault(f, t)
        elif line.startswith("-") and not line.startswith("---"):
            f = fact(line[1:])
            if f is not None and path in alive and f in alive[path]:
                ended.append((path, f, alive[path].pop(f), t))

    def final(p):
        """The name a file has now, through every rename it went through (the brain reorganizes itself)."""
        seen = set()
        while p in renames and p not in seen:
            seen.add(p)
            p = renames[p]
        return p

    return alive, [(final(p), f, b, d) for p, f, b, d in ended]


def km(durations):
    """Kaplan-Meier over [(days, event)]: event 1 = the line changed, 0 = still alive (censored).
    Returns (median_days or None, q25_days or None, n, events, longest_days)."""
    pts = sorted(durations)
    n = len(pts)
    at_risk, s, median, q25 = n, 1.0, None, None
    i = 0
    events = sum(e for _, e in pts)
    while i < n:
        t = pts[i][0]
        d = c = 0
        while i < n and pts[i][0] == t:
            d += pts[i][1]
            c += 1 - pts[i][1]
            i += 1
        if d and at_risk:
            s *= 1 - d / at_risk
            if q25 is None and s <= 0.75:
                q25 = t
            if median is None and s <= 0.5:
                median = t
        at_risk -= d + c
    return median, q25, n, events, (pts[-1][0] if pts else 0.0)


def survival(ctx, notes, now=None, cache=True):
    """Per-file and whole-brain survival of the live notes' facts. Reads git once per HEAD (cached in the temp folder)."""
    now = now or time.time()
    rel = [ctx.show(p) for p, _ in notes]
    specs = [":(glob)brain/**/*.md"] + [r for r in rel if not r.startswith(("brain/", "~/"))]
    head = ctx.git("rev-parse", "HEAD").strip()
    key = hashlib.sha1(("\n".join(specs) + head).encode()).hexdigest()[:12]
    cpath = Path(tempfile.gettempdir()) / f"brain_halflife_{key}.json"
    data = None
    if cache and head:
        try:
            data = json.loads(cpath.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = None
    if data is None:
        alive, ended = lifetimes(ctx, specs, now)
        data = {"alive": {p: list(d.items()) for p, d in alive.items()}, "ended": ended}
        if cache and head:
            try:
                tmp = cpath.with_suffix(f".{os.getpid()}")
                tmp.write_text(json.dumps(data), encoding="utf-8")
                tmp.replace(cpath)
            except OSError:
                pass
    live = set(rel)
    per = {}
    for p, fact_births in data["alive"].items():
        if p in live:
            per.setdefault(p, []).extend(((now - b) / 86400, 0, f, b) for f, b in fact_births)
    for p, f, b, d in data["ended"]:
        if p in live:
            per.setdefault(p, []).append(((d - b) / 86400, 1, f, b))
    rows = {}
    for p, items in per.items():
        median, q25, n, events, longest = km([(t, e) for t, e, _, _ in items])
        rows[p] = dict(file=p, lines_ever=n, changed=events, alive=n - events, half_life=median, q25=q25, longest=longest, items=items)
    whole = km([(t, e) for items in per.values() for t, e, _, _ in items])
    return rows, whole


def past_half_life(ctx, rows, whole_median, top):
    """Live lines older than their file's half-life (the brain's when the file's is not reached), oldest first, with line numbers."""
    out = []
    wrong = set()
    latest = ctx.brain / "_doubt" / "latest.tsv"
    if latest.is_file():
        for r in D.read_tsv(latest):
            if len(r) >= 4 and r[1] == "WRONG":
                wrong.add(r[3])
    for p, row in rows.items():
        hl = row["half_life"] if row["half_life"] is not None else whole_median
        if hl is None:
            continue
        try:
            lines = (ctx.root / p).read_text(encoding="utf-8-sig", errors="replace").splitlines()
        except OSError:
            continue
        where = {}
        for i, ln in enumerate(lines, 1):
            f = fact(ln)
            if f is not None:
                where.setdefault(f, i)
        own = row["half_life"] is not None
        for age, event, f, _ in row["items"]:
            if event == 0 and age > hl:
                n = where.get(f, 0)
                if n == 0:
                    continue        # recorded alive but not in the file now: a gap in the replay, not a fact to list
                out.append((age, hl, f"{p}:{n}", f, f"{p}:{n}" in wrong, own))
    out.sort(key=lambda x: -x[0])
    return out[:top], len(out)


def gists(ctx, now=None, ripe=RIPE_DAYS):
    """Cold notes in ideas/: ripe (`ripe` days since their last commit) and never opened in the last read count."""
    now = now or time.time()
    ideas = ctx.brain / "ideas"
    reads_file = ctx.brain / "note_reads.json"
    reads = {}
    if reads_file.is_file():
        try:
            reads = json.loads(reads_file.read_text(encoding="utf-8"))
        except ValueError:
            reads = {}
    last = {}
    stamp = None
    for line in ctx.git("log", "--format=T %ct", "--name-only", "--", "brain/ideas").splitlines():
        if line.startswith("T "):
            stamp = int(line[2:])
        elif line.strip() and stamp:
            last.setdefault(line.strip(), stamp)
    entries, cold = [], []
    for p in sorted(ideas.iterdir()) if ideas.is_dir() else []:
        if p.name in ("INDEX.md", ".gitkeep") or (p.is_file() and p.suffix != ".md"):
            continue
        rel = f"ideas/{p.name}"
        opened = sum(v for k, v in reads.items() if k == rel or k.startswith(rel + "/"))
        key = "brain/" + rel
        touched = max((t for k, t in last.items() if k == key or k.startswith(key + "/")), default=None)
        main = p
        if p.is_dir():
            main = next((p / n for n in ("README.md", "GUIDE.md") if (p / n).exists()), None) or next(iter(sorted(p.glob("*.md"))), None)
        entries.append(rel)
        if main is None or touched is None:
            continue
        age = (now - touched) / 86400
        if opened == 0 and age >= ripe:
            lines = main.read_text(encoding="utf-8-sig", errors="replace").splitlines()
            title = next((ln.strip().lstrip("#").strip() for ln in lines if ln.strip()), p.name)
            first = next((fact(ln) for ln in lines[1:] if fact(ln)), "")
            if len(first) > GIST_CHARS:
                first = first[:GIST_CHARS - 3] + "..."
            cold.append(dict(rel=rel, title=title[:110], first=first, age=int(age), lines=len(lines),
                             changed=datetime.datetime.fromtimestamp(touched).strftime("%Y-%m-%d")))
    return cold, len(entries)


def write_gists(ctx, cold, total, now=None, ripe=RIPE_DAYS):
    now = now or datetime.datetime.now()
    L = ["# Gists of cold notes (generated by `brain/halflife.py --gists`; don't edit by hand)", "",
         (f"A cold note is a seed in `ideas/` that is ripe ({ripe}+ days since its last commit) and that no session opened in the "
          "last read count (`note_reads.json`). Each gist is a title, the note's first fact and a pointer: read the gist first, the "
          "note only when the gist earns it. Nothing was moved. Pulse calls these RIPE; this is what each one says."), "",
         f"{len(cold)} cold of {total} notes, {now.strftime('%Y-%m-%d')}.", ""]
    for c in cold:
        L.append(f"## `{c['rel']}` (last changed {c['changed']}, {c['age']} d ago, 0 opens, {c['lines']} lines)")
        L.append(c["title"])
        if c["first"]:
            L.append(c["first"])
        L.append("")
    out = ctx.brain / "_cold" / "GISTS.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    return out


def fmt_days(x):
    if x is None:
        return "-"
    return "<0.1" if 0 < x < 0.05 else f"{x:.1f}"


def report(ctx, rows, whole, past, n_past, top):
    L = []
    med, q25, n, ev, longest = whole
    L.append(f"The brain: {n} facts ever in {len(rows)} live notes, {ev} changed, {n - ev} alive. "
             f"Half-life {fmt_days(med)} d" + ("" if med is not None else f" (not reached in {longest:.0f} d of history)")
             + f", a quarter changed by {fmt_days(q25)} d.")
    L.append("")
    reached = [(p, r) for p, r in rows.items() if r["half_life"] is not None]
    untouched = [(p, r) for p, r in rows.items() if r["half_life"] is None]
    L.append(f"Files whose half-life is reached ({len(reached)}), shortest first; the other {len(untouched)} have not changed enough to measure"
             " (the whole table is in _doubt/halflife.tsv):")
    L.append(f"{'file':52} {'ever':>5} {'chg':>5} {'alive':>5} {'half':>6} {'q25':>6}  oldest alive")
    for p, r in sorted(reached, key=lambda kv: (kv[1]["half_life"], kv[0])):
        oldest = max((age for age, e, _, _ in r["items"] if e == 0), default=0)
        name = p if len(p) <= 52 else "..." + p[-49:]
        L.append(f"{name:52} {r['lines_ever']:>5} {r['changed']:>5} {r['alive']:>5} {fmt_days(r['half_life']):>6} {fmt_days(r['q25']):>6}  {oldest:.0f} d")
    never = sorted(untouched, key=lambda kv: -kv[1]["lines_ever"])[:5]
    if never:
        L.append("Largest never-measured: " + ", ".join(f"{p.rsplit('/', 1)[-1]} ({r['lines_ever']} lines, {r['changed']} changed)" for p, r in never))
    L.append("")
    L.append(f"Alive and older than their file's half-life (the brain's where the file has none): {n_past} line(s); the {len(past)} oldest:")
    for age, hl, where, text, is_wrong, own in past:
        flag = "  DOUBT: WRONG" if is_wrong else ""
        L.append(f"  {age:5.1f} d (half-life {hl:.1f} {'file' if own else 'brain'})  {where}  \"{D._preview(text, 90)}\"{flag}")
    return "\n".join(L)


def write_tsv(ctx, rows, whole, n_past, now=None):
    now = now or datetime.datetime.now()
    out = ctx.brain / "_doubt" / "halflife.tsv"
    out.parent.mkdir(parents=True, exist_ok=True)
    L = [(f"# measured {now.strftime('%Y-%m-%d %H:%M')}; brain half-life {fmt_days(whole[0])} d over {whole[2]} facts, {whole[3]} changed; "
          f"{n_past} live lines past their file's half-life"), "# file\tlines_ever\tchanged\talive\thalf_life_days\tq25_days\tlongest_days"]
    for p, r in sorted(rows.items()):
        L.append("\t".join(str(x) for x in (p, r["lines_ever"], r["changed"], r["alive"], fmt_days(r["half_life"]), fmt_days(r["q25"]),
                                            f"{r['longest']:.1f}")))
    out.write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    return out


# ---- selftest ---------------------------------------------------------------------------------------------------------

H_ENDED = []


def selftest():
    fails = []

    def check(name, ok):
        print(("PASS " if ok else "FAIL ") + name)
        if not ok:
            fails.append(name)

    day = 86400
    t0 = 1_700_000_000
    A = "The first fact says that eight or more words are needed to count as a fact here."
    B = "The second fact also has enough words to be counted as a fact in this file."
    C = "The third fact survives every change made to this file and is still alive at the end."
    E = "An early fact that is removed on day four to make the second death reach the median."
    N = "A new fact born after the rename carries enough words to be counted as well."
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        root = t / "root"
        brain = root / "brain"
        (brain / "ideas").mkdir(parents=True)
        (brain / "_sleep").mkdir()
        (brain / "_sleep" / "sources.txt").write_text("skip brain/_sleep/**\nskip brain/_doubt/**\nskip brain/_cold/**\nL2 brain/**/*.md\n", encoding="utf-8")
        D._git(t, "init", "-q", str(root))

        def commit(when, msg):
            env = {"GIT_AUTHOR_DATE": f"{when} +0000", "GIT_COMMITTER_DATE": f"{when} +0000"}
            D._git(root, "add", "-A")
            D._git(root, "commit", "-q", "-m", msg, env=env)

        note = brain / "ideas" / "2026-10-01_seed.md"
        note.write_text(f"# A seed\n\n- {A}\n- {B}\n- {C}\n- {E}\n", encoding="utf-8")
        (brain / "ideas" / "2026-10-02_fresh.md").write_text("# Fresh\n\nShort.\n", encoding="utf-8")
        commit(t0, "born")
        note.write_text(f"# A seed\n\n- {A} Changed now.\n- {B}\n- {C}\n- {E}\n", encoding="utf-8")
        commit(t0 + 2 * day, "A changes at day 2")
        note.write_text(f"# A seed\n\n- {A} Changed now.\n- {B}\n- {C}\n", encoding="utf-8")
        commit(t0 + 4 * day, "E removed at day 4")
        note.write_text(f"# A seed\n\n- {A} Changed now.\n- {C}\n", encoding="utf-8")
        commit(t0 + 6 * day, "B removed at day 6")
        D._git(root, "mv", str(note), str(brain / "ideas" / "2026-10-01_seed-renamed.md"))
        note = brain / "ideas" / "2026-10-01_seed-renamed.md"
        note.write_text(f"# A seed\n\n- {A} Changed now.\n- {C}\n- {N}\n", encoding="utf-8")
        commit(t0 + 7 * day, "renamed, N born at day 7")
        doomed = brain / "ideas" / "2026-10-03_doomed.md"
        doomed.write_text("# Doomed\n\n- A fact in a note that will be deleted outright two days from now.\n", encoding="utf-8")
        commit(t0 + 8 * day, "doomed born at day 8")
        doomed.unlink()
        (brain / "ideas" / "2026-10-02_fresh.md").write_text("# Fresh\n\nShort still.\n", encoding="utf-8")
        commit(t0 + 9 * day, "fresh touched, doomed deleted at day 9")
        global H_ENDED
        H_ENDED = lifetimes(D.Ctx(root, home=t / "home", pc=False), [":(glob)brain/**/*.md"], t0 + 10 * day)[1]
        (brain / "note_reads.json").write_text(json.dumps({"ideas/2026-10-02_fresh.md": 3}), encoding="utf-8")
        now = t0 + 10 * day
        ctx = D.Ctx(root, home=t / "home", pc=False)
        notes = D.live_notes(ctx)
        rows, whole = survival(ctx, notes, now=now, cache=False)
        r = rows.get("brain/ideas/2026-10-01_seed-renamed.md")
        check("history is followed through the rename and attributed to the current name", r is not None and r["lines_ever"] == 6)
        check("changed and alive lines are counted (A died at 2 d, E at 4 d, B at 6 d; A', C, N alive)", r and r["changed"] == 3 and r["alive"] == 3)
        ages = sorted(round(age) for age, e, _, _ in r["items"]) if r else []
        check("durations: A 2, N 3, E 4, B 6, A' 8, C 10 days", ages == [2, 3, 4, 6, 8, 10])
        check("Kaplan-Meier: survival 0.83, 0.63, 0.42 at the three deaths, so q25 is 4 d and the half-life 6 d",
              r and r["half_life"] == 6.0 and r["q25"] == 4.0)
        past, n_past = past_half_life(ctx, rows, whole[0], 10)
        check("lines older than the half-life: A' (8 d) and C (10 d), oldest first; N (3 d) is not",
              n_past == 2 and [p[2] for p in past] == ["brain/ideas/2026-10-01_seed-renamed.md:4", "brain/ideas/2026-10-01_seed-renamed.md:3"])
        check("a deleted file's lines die under their old name", not any(p.endswith("2026-10-03_doomed.md") for p in rows)
              and sum(1 for p, f, b, d in H_ENDED if p.endswith("2026-10-03_doomed.md")) == 1)
        m, q, n, ev, longest = km([(1.0, 0), (2.0, 0)])
        check("a median is not reached when nothing died", m is None and q is None and n == 2 and ev == 0 and longest == 2.0)
        cold, total = gists(ctx, now=t0 + 25 * day)   # the rename at day 7 counts as a change; at day 25 the seed is ripe
        check("the ripe never-opened seed is cold; the opened one is not", total == 2 and [c["rel"] for c in cold] == ["ideas/2026-10-01_seed-renamed.md"])
        check("a gist carries the title and the first fact", cold and cold[0]["title"] == "A seed" and cold[0]["first"].startswith("The first fact"))
        out = write_gists(ctx, cold, total)
        tsv = write_tsv(ctx, rows, whole, n_past)
        check("the gists and the tsv are written inside the brain and nothing else changed",
              out == brain / "_cold" / "GISTS.md" and tsv == brain / "_doubt" / "halflife.tsv"
              and "1 cold of 2 notes" in out.read_text(encoding="utf-8") and D._git(root, "status", "--porcelain", "--", "brain/ideas") == "")
    print(f"{'FAIL' if fails else 'PASS'} halflife selftest: {len(fails)} failure(s)")
    return 1 if fails else 0


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--top", type=int, default=15, help="how many of the oldest live lines past their half-life to show")
    ap.add_argument("--gists", action="store_true", help="also write _cold/GISTS.md for the cold notes in ideas/")
    ap.add_argument("--ripe", type=int, default=RIPE_DAYS, help=f"days since the last commit that make a seed cold (default {RIPE_DAYS}, as pulse)")
    ap.add_argument("--root", default=None)
    ap.add_argument("--no-cache", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    root = Path(a.root) if a.root else Path(__file__).resolve().parent.parent
    ctx = D.Ctx(root)
    notes = D.live_notes(ctx)
    rows, whole = survival(ctx, notes, cache=not a.no_cache)
    past, n_past = past_half_life(ctx, rows, whole[0], a.top)
    print(report(ctx, rows, whole, past, n_past, a.top))
    tsv = write_tsv(ctx, rows, whole, n_past)
    print(f"\nwrote {ctx.show(tsv)}")
    if a.gists:
        cold, total = gists(ctx, ripe=a.ripe)
        out = write_gists(ctx, cold, total, ripe=a.ripe)
        print(f"wrote {ctx.show(out)}: {len(cold)} cold of {total} notes")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
