"""Ask the brain a question: best file:line results, or NOT IN THE BRAIN when no passage matches enough of the rare words.

Usage: ask.py [-n N] [--rebuild] WORDS...   (ask.py --selftest)
Searches notes under brain/ (not library texts, archive copies or backups, except Max's rulings in _me/DECISIONS.md) in 6-line
passages (a ruling in 40-word windows), from an index in the temp folder.
Lateral inhibition: a passage that overlaps a better passage from the same file is silenced, so one hit is not shown twice.
"""
import json, math, os, re, sys, tempfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CACHE = Path(tempfile.gettempdir()) / "brain_ask_index_v1.json"
SKIP = {"_archive", "_me", "library/texts", "_sleep", "_doubt", "_reflex", "_cold", "Planvibes"}
# Read although under SKIP. Max's rulings are the one backup the brain must answer from: skipping all of _me/ left 0 of
# 12,707 passages his, and a stale transcript line answered a question about the $50 limit (brain-uses, 2026-11-06).
KEEP = {"_me/DECISIONS.md"}
COVER = 0.5  # share of the question's rare-word weight that one passage must hold
# Ranking only, never the refusal: a passage LONGER than the mean has its coverage divided by 1 - B + B * (its stems /
# the mean), BM25's length term, so a long passage no longer wins by holding more words (review, 2026-11-07). A shorter
# one is not boosted: the first version boosted them too, and a one-line mention of D173 then outranked the ruling.
B = 0.25
WIDTH = 6
RULE_WORDS = 40  # a ruling (one DECISIONS.md row) is read in windows of this many words, half overlapping
STOP = set("what when where which who whom whose why how did does was were are the and for that this with from have has had not "
           "our you your his her their its can could should would will about into any all than then them they there here".split())


def stems(t):
    return [w[:6] for w in re.findall(r"[a-z0-9]+", t.lower()) if len(w) > 2 and w not in STOP]


def notes(root=ROOT):
    for p in root.rglob("*"):
        if p.suffix in (".md", ".txt") and p.is_file():
            rel = p.relative_to(root).as_posix()
            if rel in KEEP or not any(rel == s or rel.startswith(s + "/") for s in SKIP):
                yield p, rel


def ruling_passages(rel, lines):
    """Passages of Max's rulings. One DECISIONS.md row runs to thousands of characters, so six rows in one passage held
    nearly every question's words and outranked the note that answered it (the exam's dev split fell from 8 to 7 of 10).
    Each row is read in windows of RULE_WORDS words, each tagged with the row's D-number: a ruling answers only where
    the question's words stand together, and a question that names the ruling finds it."""
    out = []
    for i, line in enumerate(lines):
        words = line.split()
        tag = (re.match(r"\|\s*(D\d+)\s*\|", line) or [None, ""])[1]
        for k in range(0, max(1, len(words) - RULE_WORDS // 2), RULE_WORDS // 2):
            st = stems(tag + " " + " ".join(words[k:k + RULE_WORDS]) + " " + rel.replace("/", " ").replace("_", " "))
            if st and words:
                out.append(dict(f=rel, l=i + 1, s=st, t=line.strip()[:170]))
    return out


def load(rebuild=False):
    files = list(notes(ROOT))                 # ROOT read now, not bound at import, so a test can point it elsewhere
    # The key names this brain and every note's size and time. Until 2026-11-06 it was only (file count, newest time),
    # so a brain copy with kept times (a drill, a worktree, a restore) shared the temp index, and the real brain
    # answered with a line it does not contain.
    import hashlib
    h = hashlib.sha256(str(ROOT.resolve()).encode())
    # ...and this file's own code (2026-11-07): an index built by other code (a planted bug in a mutation run, an edit
    # to how passages are cut) was read back under the same key, and the D173 check failed only some of the time.
    h.update(Path(__file__).read_bytes())
    for p, rel in sorted(files, key=lambda x: x[1]):
        st = p.stat()
        h.update(f"\0{rel}\0{st.st_size}\0{st.st_mtime_ns}".encode())
    stamp = h.hexdigest()
    if not rebuild:
        try:
            c = json.loads(CACHE.read_text(encoding="utf8"))
            if c["stamp"] == stamp:
                return c["passages"]
        except (OSError, ValueError, KeyError):
            pass
    passages = []
    for p, rel in files:
        lines = p.read_text(encoding="utf8", errors="replace").splitlines()
        if rel in KEEP:
            passages += ruling_passages(rel, lines)
            continue
        for i in range(0, len(lines), WIDTH // 2):
            chunk = lines[i:i + WIDTH]
            st = stems(" ".join(chunk) + " " + rel.replace("/", " ").replace("_", " ").replace("-", " "))
            if st:
                best = max(chunk, key=lambda x: len(x.strip()) > 0 and len(x))
                passages.append(dict(f=rel, l=i + 1, s=st, t=best.strip()[:170]))
    try:
        tmp = CACHE.with_suffix(f".{os.getpid()}")
        tmp.write_text(json.dumps(dict(stamp=stamp, passages=passages)), encoding="utf8")
        tmp.replace(CACHE)
    except OSError:
        pass
    return passages


def search(q, ps, top=5):
    want = set(stems(q))
    if not want:
        return []
    df = Counter(s for p in ps for s in set(p["s"]) if s in want)
    idf = {w: math.log(1 + len(ps) / (1 + df[w])) for w in want}
    whole = sum(idf.values())
    mean = sum(len(p["s"]) for p in ps) / len(ps)
    scored = []
    for p in ps:
        have = want & set(p["s"])
        cover = sum(idf[w] for w in have) / whole
        if cover >= COVER:                                    # the refusal reads coverage alone, as before
            scored.append((cover / max(1.0, 1 - B + B * len(p["s"]) / mean), cover, p))
    scored.sort(key=lambda x: (-x[0], x[2]["f"], x[2]["l"]))
    out, seen = [], defaultdict(int)
    for _, c, p in scored:
        if seen[p["f"]] < 2 and not any(q["f"] == p["f"] and abs(q["l"] - p["l"]) < WIDTH for _, q in out):
            seen[p["f"]] += 1
            out.append((round(c, 2), p))
        if len(out) == top:
            break
    return out


def selftest():
    ps = [dict(f="a.md", l=1, s=stems("zorblax quantum ledger"), t="one"),
          dict(f="a.md", l=4, s=stems("zorblax quantum ledger again"), t="overlaps one"),
          dict(f="a.md", l=40, s=stems("zorblax quantum ledger far"), t="far"),   # as long as line 80: a tie
          dict(f="a.md", l=80, s=stems("zorblax quantum ledger farther"), t="farther"),
          dict(f="b.md", l=1, s=stems("nothing here"), t="miss")]
    hits = search("zorblax quantum ledger", ps, top=5)
    got = [(p["f"], p["l"]) for _, p in hits]
    assert got == [("a.md", 1), ("a.md", 40)], got      # line 4 is inhibited by line 1; two per file at most; b.md never matches
    assert search("", ps) == []
    # length: the same words in a shorter passage rank first, and a long passage that holds them is still found
    long = dict(f="c.md", l=1, s=stems("zorblax quantum ledger " + " ".join(f"pad{n}" for n in range(40))), t="long")
    short = dict(f="d.md", l=1, s=stems("zorblax quantum ledger"), t="short")
    assert [p["f"] for _, p in search("zorblax quantum ledger", [long, short])] == ["d.md", "c.md"]
    assert [p["f"] for _, p in search("zorblax quantum ledger", [long])] == ["c.md"]
    # the refusal never reads the length term: a very long passage among many short ones is still found
    huge = dict(f="e.md", l=1, s=stems("zorblax quantum " + " ".join(f"pad{n}" for n in range(1000))), t="huge")
    others = [dict(f=f"o{n}.md", l=1, s=stems("unrelated words here"), t="o") for n in range(10)]
    assert [p["f"] for _, p in search("zorblax quantum", [huge, *others])] == ["e.md"]
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        for rel in ("_me/DECISIONS.md", "_me/root-CLAUDE.md", "_archive/old.md", "Planvibes/TRANSCRIPT.md", "note.md", "a.py"):
            (t / rel).parent.mkdir(parents=True, exist_ok=True)
            (t / rel).write_text("x\n", encoding="utf8")
        got = sorted(rel for _, rel in notes(t))
        assert got == ["_me/DECISIONS.md", "note.md"], got     # Max's rulings are read; other backups and archives are not
    row = "| D123 | alpha " + " ".join(f"filler{n}" for n in range(60)) + " omega |"
    rp = ruling_passages("_me/DECISIONS.md", ["# Decisions", row])
    assert search("alpha omega zeta", rp) == []          # words 60 apart in one long row are not one passage
    assert [(p["f"], p["l"]) for _, p in search("D123 omega", rp)] == [("_me/DECISIONS.md", 2)]   # the D-number tags each window
    print("selftest ok")


def main(a):
    top, rebuild = 5, False
    if a == ["--selftest"]:
        return selftest()
    if "--rebuild" in a:
        rebuild = True
        a.remove("--rebuild")
    if a[:1] == ["-n"]:
        top, a = int(a[1]), a[2:]
    if not a:
        print(__doc__)
        return 2
    hits = search(" ".join(a), load(rebuild), top)
    for c, p in hits:
        print(f"{c:4}  brain/{p['f']}:{p['l']}  {p['t']}".encode("ascii", "replace").decode())
    if not hits:
        print("NOT IN THE BRAIN. Try other words once, then say so.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
