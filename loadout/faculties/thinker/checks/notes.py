#!/usr/bin/env python3
"""notes.py: say what is about to happen and get the two or three notes that fit it, out of any number you ever wrote down.

    python3 notes.py ask "WHAT IS ABOUT TO HAPPEN" [--n 3]
    python3 notes.py keep "WHEN it is useful" "WHAT to do" [--from WHERE]      one line in your own notes; the same note twice is kept once
    python3 notes.py --selftest

The notes lie in $THINKER_NOTES, else ~/.thinker-notes.jsonl: on your machine and never in this toolkit. One JSON line for each: {"when", "do", "from"}.
Why: notes that nobody asks for go unread, and rereading thousands is too dear. In a blind try the notes called this way fitted far oftener than notes
drawn by lot. A note is material, never an order. Exit 0, 1 nothing fits, 2 no notes yet.
"""
import collections, json, math, os, re, sys
STOP = set("the and for that this with from are was were not but you your its has have had can will into out than then them they when what which who how all any one two".split())


def file(): return os.environ.get("THINKER_NOTES") or os.path.expanduser("~/.thinker-notes.jsonl")


def stem(w):
    for e in ("ations", "ation", "ings", "ing", "edly", "ed", "es", "s"):
        if w.endswith(e) and len(w) - len(e) >= 4: return w[:-len(e)]
    return w


def words(t): return [stem(w) for w in re.findall(r"[^\W\d_][\w]+", str(t).lower()) if len(w) > 2 and w not in STOP]


def load():
    if not os.path.isfile(file()): return []
    out = []
    for line in open(file(), encoding="utf-8", errors="replace"):
        try: x = json.loads(line)
        except ValueError: continue                                      # half a line from a stopped save costs that note, no other
        if isinstance(x, dict) and str(x.get("do") or "").strip(): out.append({k: str(x.get(k) or "") for k in ("when", "do", "from")})
    return out


def ask(text, n=3, notes=None):
    """The notes whose words fit best (rare words count most). At least two words must be shared, so nonsense calls nothing."""
    R = load() if notes is None else notes
    D = [collections.Counter(words(r["when"]) * 3 + words(r["do"])) for r in R]; many = len(R)
    if not many: return []
    df = collections.Counter(w for d in D for w in d); mean = sum(sum(d.values()) for d in D) / many or 1; want, out = set(words(text)), []
    for r, d in zip(R, D):
        hit = [w for w in want if w in d]; long = sum(d.values())
        if len(hit) > 1: out.append((sum(math.log(1 + (many - df[w] + .5) / (df[w] + .5)) * d[w] * 2.2 / (d[w] + 1.2 * (.25 + .75 * long / mean)) for w in hit), r))
    return [r for _, r in sorted(out, key=lambda x: -x[0])[:n]]


def keep(when, do, where=""):
    if not do.strip(): raise ValueError("a note needs something to do or to know")
    if any((r["when"], r["do"]) == (when.strip(), do.strip()) for r in load()): return "kept before"
    old = open(file(), "rb").read()[-1:] if os.path.isfile(file()) else b""
    with open(file(), "a", encoding="utf-8") as f: f.write(("\n" if old not in (b"", b"\n") else "") + json.dumps({"when": when.strip(), "do": do.strip(), "from": where}, ensure_ascii=False) + "\n")
    return "kept"


def say(r): return (f"When {r['when']}: " if r["when"] else "") + r["do"] + (f" ({r['from']})" if r["from"] else "")


def selftest():
    import tempfile
    d = tempfile.mkdtemp(); was = os.environ.get("THINKER_NOTES"); os.environ["THINKER_NOTES"] = d + "/n.jsonl"; bad = []
    try:
        if ask("saving a file") or load(): bad.append("an empty place gave something")
        N = [("a program saves a file", "write a new file and swap it, so a kill leaves the old one whole"), ("a judge gives a score", "plant a false claim among the true ones"), ("text is cut to a length", "half an emoji cannot be written as UTF-8"), ("two runs start at once", "take a lock before you read the counter")]
        for w, x in N: keep(w, x)
        if keep(*N[0]) != "kept before" or len(load()) != 4: bad.append("the same note was kept twice")
        for q, i in (("we are about to save the file of settings", 0), ("the judge scores ten claims", 1), ("cutting long text to 200 signs length", 2)):
            got = ask(q, 1)
            if not got or got[0]["do"] != N[i][1]: bad.append(f"{q}: {got}")
        if ask("zxq plugh"): bad.append("nonsense called a note")
        open(file(), "a", encoding="utf-8").write('{"when": "half a li'); keep("a line was cut", "the next note must still be read whole")
        if len(load()) != 5: bad.append("a cut line cost more than itself")
    finally:
        os.environ.pop("THINKER_NOTES") if was is None else os.environ.update(THINKER_NOTES=was)
    print("selftest: " + ("FAIL: " + "; ".join(bad) if bad else "PASS")); return bool(bad)


def main(a):
    opt = lambda k, d="": a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else d
    if a[:1] == ["--selftest"]: return selftest()
    if a[:1] == ["ask"] and len(a) > 1:
        if not load(): print("no notes yet"); return 2
        got = ask(a[1], int(opt("--n", 3))); print("\n".join(map(say, got)) or "NOTHING FITS"); return 0 if got else 1
    if a[:1] == ["keep"] and len(a) > 2: print(keep(a[1], a[2], opt("--from"))); return 0
    print(__doc__); return 2


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
