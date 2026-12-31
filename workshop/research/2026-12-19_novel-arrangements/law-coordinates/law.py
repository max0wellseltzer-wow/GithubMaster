"""law.py: law-coordinates. GHM placed on a grid made of its own laws.

Every piece (installer folders under loadout/guards, loadout/checks, loadout/kits) and every workshop/bench
script gets coordinates (article, session moment). Articles come from CONSTITUTION.md (0-17); a piece holds an
article by one of three kinds of evidence, strongest first:

    holder    CONSTITUTION.md names a file of the piece in a holder line (parsed by law.edge's own `articles`)
    cited     the piece's text says "Article 7", "art. 10", "articles 3 and 12"
    keyword   the piece's README/SKILL/install/docstring text matches the article's own word fingerprint

The moment comes from the hook events its install.py wires (SessionStart -> start, UserPromptSubmit -> prompt,
PreToolUse/PermissionRequest -> before tool, PostToolUse(+Failure) -> after tool, Stop/SubagentStop/PreCompact ->
stop, SessionEnd -> end); a piece that wires none, and every bench script, is offline.

    python law.py                  write LAW.md and law.html next to this script, print the summary
    python law.py where 10         the pieces holding Article 10
    python law.py who claims.tests the laws a piece serves (substring of the piece id or path)
    python law.py sample 20        20 random keyword placements, to judge the matcher's precision by hand

Read-only over the repo. Standard library only.
"""

from __future__ import annotations

import html
import importlib.util
import math
import random
import re
import signal
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "CONSTITUTION.md").is_file())
MOMENTS = ["start", "prompt", "before tool", "after tool", "stop", "end", "offline"]
EVENT_MOMENT = {
    "SessionStart": "start", "SubagentStart": "start", "UserPromptSubmit": "prompt",
    "PreToolUse": "before tool", "PermissionRequest": "before tool",
    "PostToolUse": "after tool", "PostToolUseFailure": "after tool",
    "Stop": "stop", "SubagentStop": "stop", "PreCompact": "stop", "SessionEnd": "end",
}
RANK = {"holder": 0, "cited": 1, "keyword": 2}
STOP = set("""a an the and or of to in on at by for with from as is are was were be been being it its this that these
those what which who whom whose when where why how not no nor but if then than so too very can could would should may
might must shall will do does did done has have had having each every any all some one two three own same other
such only also just more most less least into out over under again once here there their they them he she we you i
our your his her my me us up down off about above below before after while until because between through during
without within upon per via itself themselves let lets say says said made make makes yet still never always
read reads written write writes run runs piece pieces session sessions file files ghm githubmaster max code repo
like nothing something thing things way used use uses held hold holds holder article articles""".split())
CITE = re.compile(r"\b(?:articles?|art\.)\s*((?:\d{1,2}(?:\s*(?:,|and|&|/|-|to)\s*)?)+)", re.I)
HOLDER_LINE = re.compile(r"^- (refused|built|checked|told|promised)\b(?:\s+`[^`]+`){0,2}:?\s*(.*)$")
WORD = re.compile(r"[a-z]+")


def law_edge():
    """GHM's own parser of CONSTITUTION.md holder lines (loadout/checks/law/law.edge/law_edge.py): reused, not rebuilt."""
    path = ROOT / "loadout/checks/law/law.edge/law_edge.py"
    spec = importlib.util.spec_from_file_location("law_edge_ro", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def stem(w: str) -> str:
    for suf in ("ings", "ing", "edly", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 4:
            return w[: -len(suf)]
    return w


def words(text: str) -> list:
    return [stem(w) for w in WORD.findall(text.lower()) if w not in STOP and len(w) > 2]


def read(p: Path, limit: int = 40000) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")[:limit]
    except OSError:
        return ""


def docstring(src: str) -> str:
    m = re.match(r'\s*(?:#[^\n]*\n\s*)*[rRuU]?("""|\'\'\')(.*?)\1', src, re.S)
    return m.group(2) if m else ""


# ---------------------------------------------------------------- the axis: articles

def articles() -> list:
    """[{n, title, prose, holders:[(strength, file, name)]}]: holders from law_edge.articles, prose read here."""
    text = read(ROOT / "CONSTITUTION.md", 10**6)
    held = {h.split(".", 1)[0]: hs for h, hs in law_edge().articles(text)}
    body = text.split("## The articles", 1)[1].split("## Amending", 1)[0]
    out = []
    for chunk in re.split(r"^### ", body, flags=re.M)[1:]:
        head, _, rest = chunk.partition("\n")
        n, _, title = head.partition(". ")
        prose = [title]
        for line in rest.splitlines():
            m = HOLDER_LINE.match(line.strip())
            prose.append(m.group(2) if m else line)     # a holder line gives its enforcement words, not its path
        out.append({"n": int(n), "title": title.strip(), "prose": " ".join(prose), "holders": held.get(n, [])})
    return out


DAMP = {"full": lambda x: x, "sqrt": math.sqrt, "none": lambda x: 1.0}


def fingerprints(arts: list, pcs: list, k: int = 14, damp: str = "sqrt") -> dict:
    """article -> {stem: weight}: its k most distinctive words. Weight = count in the article (title words +2)
    x idf across the articles x DAMP(idf across all pieces): a word every README says ("folder") weighs less, but
    with sqrt a word many pieces say on purpose ("token") still counts."""
    tfs = {a["n"]: Counter(words(a["prose"])) for a in arts}
    pdf = Counter(w for pc in pcs for w in pc["bag"])
    P = len(pcs)
    title = {a["n"]: set(words(a["title"])) for a in arts}
    df = Counter(w for tf in tfs.values() for w in tf)
    N = len(arts)
    fp = {}
    for n, tf in tfs.items():
        score = {w: (c + 2 * (w in title[n])) * math.log((N + 1) / df[w]) * DAMP[damp](math.log((P + 1) / (pdf[w] + 1)))
                 for w, c in tf.items()}
        fp[n] = dict(sorted(score.items(), key=lambda kv: (-kv[1], kv[0]))[:k])
        fp[n]["_title"] = sorted(title[n] & set(fp[n]))
    return fp


# ---------------------------------------------------------------- the points: pieces

def pieces() -> list:
    """[{id, kind, path, text, files, names, events}] for every installer folder and bench script."""
    out = []
    lo = ROOT / "loadout"
    for kind in ("guards", "checks", "kits"):
        for inst in sorted((lo / kind).rglob("install.py")):
            d = inst.parent
            if any(part.startswith((".", "__")) for part in d.relative_to(lo).parts):
                continue
            files = [p for p in d.rglob("*") if p.is_file() and "__pycache__" not in p.parts]
            texts = []
            for p in files:
                if p.suffix == ".md" or p.name == "install.py":
                    texts.append(read(p))
                elif p.suffix == ".py":
                    texts.append(docstring(read(p)))
            inst_src = read(inst)
            events = set(re.findall(r'"(' + "|".join(EVENT_MOMENT) + r')"', inst_src))
            up = d.parent                                     # group-level files this variant installs by name
            while up != lo and up != ROOT:
                files += [f for f in up.glob("*.py") if f.name != "install.py" and f.name in inst_src]
                up = up.parent
            out.append({"id": d.name, "kind": kind[:-1], "path": d.relative_to(ROOT).as_posix(),
                        "text": "\n".join(texts),
                        "full": "\n".join(read(p) for p in files if p.suffix in (".py", ".md", ".txt", ".sh")), "files": {p.relative_to(ROOT).as_posix() for p in files},
                        "names": {p.name for p in files}, "events": events})
    for p in sorted((ROOT / "workshop" / "bench").glob("*.py")):
        src = read(p, 10**6)
        out.append({"id": p.stem, "kind": "bench", "path": p.relative_to(ROOT).as_posix(),
                    "text": docstring(src) + "\n" + "\n".join(re.findall(r"#\s*(.*)", src)[:400]),
                    "full": src, "files": {p.relative_to(ROOT).as_posix()}, "names": {p.name}, "events": set()})
    for pc in out:
        pc["bag"] = Counter(words(pc["text"]))
    return out


def cited(text: str) -> set:
    out = set()
    for m in CITE.finditer(text):
        nums = [int(x) for x in re.findall(r"\d{1,2}", m.group(1))]
        if len(nums) == 2 and re.search(r"\d\s*(?:-|to)\s*\d", m.group(1)):
            nums = list(range(nums[0], nums[1] + 1))
        out |= {x for x in nums if 0 <= x <= 17}
    return out


def place(arts: list, fp: dict, pcs: list, cut: float = 0.30, min_words: int = 3) -> None:
    """Fill pc['laws'] = {article: (evidence, score, why)} and pc['moments'] for every piece."""
    for pc in pcs:
        laws = {}
        for a in arts:
            for strength, file, name in a["holders"]:
                if file and (file in pc["files"] or (file.startswith(".claude/") and Path(file).name in pc["names"])):
                    laws.setdefault(a["n"], ("holder", 1.0, f"{strength} {name}"))
        for n in cited(pc["full"]):
            laws.setdefault(n, ("cited", 1.0, ""))
        have = pc["bag"]
        for n, fpn in fp.items():
            f = {w: v for w, v in fpn.items() if w != "_title"}
            hit = [w for w in f if have[w]]
            s = sum(f[w] for w in hit) / sum(f.values())
            if s >= cut and len(hit) >= min_words and any(have[w] for w in fpn["_title"]):
                laws.setdefault(n, ("keyword", round(s, 2), ",".join(hit[:6])))
        pc["laws"] = laws
        pc["moments"] = sorted({EVENT_MOMENT[e] for e in pc["events"]}, key=MOMENTS.index) or ["offline"]


# ---------------------------------------------------------------- the report

def build(damp: str = "sqrt"):
    arts = articles()
    pcs = pieces()
    fp = fingerprints(arts, pcs, damp=damp)
    place(arts, fp, pcs)
    return arts, fp, pcs


def sensitivity(arts: list, pcs: list) -> list:
    """How the answer moves with the one free choice (corpus damping): [(damp, lawless, per-article counts)]."""
    out = []
    for d in DAMP:
        place(arts, fingerprints(arts, pcs, damp=d), pcs)
        per = Counter(n for pc in pcs for n in pc["laws"])
        out.append((d, sum(1 for pc in pcs if not pc["laws"]), [per[a["n"]] for a in arts]))
    return out


def grid(pcs: list, strong: bool = False) -> dict:
    g = defaultdict(list)
    for pc in pcs:
        for n, (e, _, _) in pc["laws"].items():
            if strong and e == "keyword":
                continue
            for m in pc["moments"]:
                g[(n, m)].append(pc["id"])
    return g


def ranked(pcs: list, n: int) -> list:
    return sorted((pc for pc in pcs if n in pc["laws"]), key=lambda pc: (RANK[pc["laws"][n][0]], -pc["laws"][n][1], pc["id"]))


def report(arts, fp, pcs):
    g = grid(pcs)
    per = {a["n"]: ranked(pcs, a["n"]) for a in arts}
    ev = lambda n, kind: sum(1 for pc in per[n] if pc["laws"][n][0] == kind)
    lawless = [pc for pc in pcs if not pc["laws"]]
    counts = [len(per[a["n"]]) for a in arts]
    mean = sum(counts) / len(counts)
    sd = (sum((c - mean) ** 2 for c in counts) / len(counts)) ** 0.5
    over = sorted((a for a in arts if len(per[a["n"]]) > mean + sd), key=lambda a: -len(per[a["n"]]))
    strong0 = [a for a in arts if ev(a["n"], "holder") + ev(a["n"], "cited") == 0]
    any0 = [a for a in arts if not per[a["n"]]]
    live0 = [a for a in arts if not any(g[(a["n"], m)] for m in MOMENTS[:-1])]
    kinds = Counter(pc["kind"] for pc in pcs)
    L = ["# law-coordinates: GHM on a grid of its own laws", "",
         f"Pieces placed: {len(pcs)} ({', '.join(f'{v} {k}' for k, v in sorted(kinds.items()))}). "
         f"Articles: {len(arts)}. Holder lines in CONSTITUTION.md: {sum(len(a['holders']) for a in arts)}.", "",
         "Evidence: holder = a file of the piece is named in CONSTITUTION.md; cited = its text says 'Article N'; "
         "keyword = its text matches the article's own word fingerprint (score >= 0.30, >= 3 words, one of them a title word).", "",
         "## Article x moment grid (pieces per cell; a piece counts once per article and per moment it wires)", "",
         "| article | " + " | ".join(MOMENTS) + " | pieces | holder | cited | keyword |",
         "|---|" + "---|" * (len(MOMENTS) + 4)]
    for a in arts:
        n = a["n"]
        L.append(f"| {n}. {a['title']} | " + " | ".join(str(len(g[(n, m)]) or ".") for m in MOMENTS)
                 + f" | {len(per[n])} | {ev(n, 'holder')} | {ev(n, 'cited')} | {ev(n, 'keyword')} |")
    L.append("| (all pieces at this moment) | "
             + " | ".join(str(sum(1 for pc in pcs if m in pc["moments"])) for m in MOMENTS) + " | | | | |")
    gs = grid(pcs, strong=True)
    L += ["", "## The same grid, strong evidence only (holder or citation; no word likeness)", "",
          "| article | " + " | ".join(MOMENTS) + " |", "|---|" + "---|" * len(MOMENTS)]
    L += [f"| {a['n']}. {a['title']} | " + " | ".join(", ".join(sorted(gs[(a['n'], m)])) or "." for m in MOMENTS) + " |"
          for a in arts]
    L += ["", "## Unenforced articles", "",
          f"- No piece at all: {', '.join(str(a['n']) for a in any0) or 'none'}.",
          "- No piece by holder or citation (word likeness only, or nothing): "
          + (", ".join(f"{a['n']} ({len(per[a['n']])} by keyword)" for a in strong0) or "none") + ".",
          "- No piece at any live session moment (offline only, or nothing): "
          + (", ".join(f"{a['n']}" for a in live0) or "none") + "."]
    L += ["", f"## Over-policed articles (more than mean {mean:.1f} + 1 sd {sd:.1f} pieces)", ""]
    L += [f"- {a['n']}. {a['title']}: {len(per[a['n']])} pieces "
          f"({ev(a['n'], 'holder')} holder, {ev(a['n'], 'cited')} cited, {ev(a['n'], 'keyword')} keyword)"
          for a in over] or ["- none"]
    L += ["", f"## Lawless pieces ({len(lawless)} of {len(pcs)} match no article)", ""]
    byk = defaultdict(list)
    for pc in lawless:
        byk[pc["kind"]].append(pc["id"])
    L += [f"- {k} ({len(v)}): " + ", ".join(sorted(v)) for k, v in sorted(byk.items())] or ["- none"]
    L += ["", "## Fingerprints (each article's own most distinctive words, stemmed)", ""]
    L += [f"- {a['n']}: " + ", ".join(w for w in list(fp[a["n"]])[:10] if w != "_title")
          + f"  (title words: {', '.join(fp[a['n']]['_title']) or 'none'})" for a in arts]
    L += ["", "## Strongest placements per article (holder, then cited, then keyword score)", ""]
    L += [f"- {a['n']}: " + (", ".join(f"{pc['id']} ({pc['laws'][a['n']][0]})" for pc in per[a["n"]][:8]) or "-")
          for a in arts]
    stats = dict(g=g, gs=gs, per=per, lawless=lawless, over=over, strong0=strong0, any0=any0, live0=live0)
    return "\n".join(L) + "\n", stats


def picture(arts, pcs, g, gs) -> str:
    return (page_head(pcs) + table(arts, g, "All evidence (holder, citation, word likeness)")
            + table(arts, gs, "Strong evidence only (CONSTITUTION.md holder line or an explicit 'Article N')"))


def page_head(pcs) -> str:
    return f"""<!doctype html><meta charset="utf-8"><title>law-coordinates</title>
<style>body{{font:14px system-ui;margin:2em}}table{{border-collapse:collapse;margin-bottom:2em}}
td,th{{border:1px solid #ccc;padding:6px 10px}}td{{text-align:center;min-width:64px}}th{{text-align:left}}</style>
<h2>GHM on a grid of its own laws</h2><p>{len(pcs)} pieces. Row: an article of CONSTITUTION.md. Column: the session
moment the piece acts at. Darker means more pieces. Hover a cell to list them.</p>
"""


def table(arts, g, caption) -> str:
    top = max((len(v) for v in g.values()), default=1)
    rows = []
    for a in arts:
        cells = []
        for m in MOMENTS:
            ids = g[(a["n"], m)]
            bg = f"rgba(200,40,40,{0.08 + 0.85 * len(ids) / top:.2f})" if ids else "#f4f4f4"
            cells.append(f'<td style="background:{bg}" title="{html.escape(", ".join(sorted(ids)))}">{len(ids) or ""}</td>')
        rows.append(f"<tr><th>{a['n']}. {html.escape(a['title'])}</th>{''.join(cells)}</tr>")
    head = "".join(f"<th>{m}</th>" for m in MOMENTS)
    return f"<h3>{html.escape(caption)}</h3>\n<table><tr><th>article</th>{head}</tr>{''.join(rows)}</table>\n"


def main(argv: list) -> int:
    arts, fp, pcs = build()
    titles = {a["n"]: a["title"] for a in arts}
    if argv[:1] == ["where"] and len(argv) > 1:
        n = int(argv[1])
        if n not in titles:
            print(f"no article {n}: articles are {min(titles)}-{max(titles)}")
            return 1
        rows = ranked(pcs, n)
        print(f"Article {n}. {titles[n]}  ({len(rows)} pieces)")
        for pc in rows:
            e, s, why = pc["laws"][n]
            print(f"  {e:8} {s:<4}  {pc['id']:28} {'/'.join(pc['moments']):24} {pc['path']}  {why}")
        return 0
    if argv[:1] == ["sample"]:                                # keyword placements to judge by hand: precision
        rows = sorted(((pc, n, v) for pc in pcs for n, v in pc["laws"].items() if v[0] == "keyword"),
                      key=lambda r: (r[0]["id"], r[1]))
        random.seed(19)
        for pc, n, v in random.sample(rows, min(int(argv[1]) if len(argv) > 1 else 20, len(rows))):
            print(f"{n:2} {titles[n][:40]:40} | {pc['id']:22} {v[1]:<4} {v[2]}\n     {' '.join(pc['text'].split())[:150]}")
        return 0
    if argv[:1] == ["who"] and len(argv) > 1:
        hits = [pc for pc in pcs if argv[1] in pc["id"] or argv[1] in pc["path"]]
        if not hits:
            print(f"no piece matches {argv[1]!r}")
            return 1
        for pc in hits[:20]:
            print(f"{pc['id']} [{pc['kind']}] at {'/'.join(pc['moments'])}  {pc['path']}")
            for n, (e, s, why) in sorted(pc["laws"].items()):
                print(f"  {n:2}. {titles[n]:60} {e:8} {s:<4}  {why}")
            if not pc["laws"]:
                print("  lawless: matches no article")
        if len(hits) > 20:
            print(f"... {len(hits) - 20} more; narrow the name")
        return 0
    sens = sensitivity(arts, pcs)
    place(arts, fp, pcs)                                      # back to the default placement
    text, st = report(arts, fp, pcs)
    text += ("\n## Sensitivity: the one free choice (how much a word common to many pieces is discounted)\n\n"
             "| damping | lawless | pieces per article 0..17 |\n|---|---|---|\n"
             + "".join(f"| {d}{' (default)' if d == 'sqrt' else ''} | {lw} | {' '.join(map(str, c))} |\n"
                       for d, lw, c in sens))
    (HERE / "LAW.md").write_text(text, encoding="utf-8")
    (HERE / "law.html").write_text(picture(arts, pcs, st["g"], st["gs"]), encoding="utf-8")
    ev = Counter(e for pc in pcs for e, _, _ in pc["laws"].values())
    print(f"pieces {len(pcs)}  placements {sum(len(pc['laws']) for pc in pcs)}  "
          f"holder {ev['holder']}  cited {ev['cited']}  keyword {ev['keyword']}")
    print(f"lawless {len(st['lawless'])}  over-policed {[a['n'] for a in st['over']]}  "
          f"no-piece {[a['n'] for a in st['any0']]}  no-holder-or-citation {[a['n'] for a in st['strong0']]}  "
          f"offline-only {[a['n'] for a in st['live0']]}")
    strong = Counter(pc["kind"] for pc in pcs if any(e != "keyword" for e, _, _ in pc["laws"].values()))
    kinds = Counter(pc["kind"] for pc in pcs)
    print("strong (holder or cited) pieces by kind: "
          + "  ".join(f"{k} {strong[k]}/{kinds[k]}" for k in sorted(kinds)))
    live = sorted({a["n"] for a in arts for m in MOMENTS[:-1] if st["gs"][(a["n"], m)]})
    print(f"articles held strongly at a live moment: {live} ({len(live)} of {len(arts)})")
    print("per article: " + " ".join(f"{a['n']}:{len(st['per'][a['n']])}" for a in arts))
    print("per moment: " + " ".join(f"{m}:{sum(1 for pc in pcs if m in pc['moments'])}" for m in MOMENTS))
    for d, lw, c in sens:
        print(f"sensitivity {d:5} lawless {lw:3}  per article {' '.join(map(str, c))}")
    print(f"wrote {HERE / 'LAW.md'} and {HERE / 'law.html'}")
    return 0


if __name__ == "__main__":
    if hasattr(signal, "SIGPIPE"):
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)        # `law.py where 10 | head` ends quietly
    sys.exit(main(sys.argv[1:]))
