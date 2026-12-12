"""pollinate - pick which two skills to cross next, by complementarity (backs the pollinator-routing skill).

A good cross joins two skills that do DIFFERENT jobs but already live in the same neighbourhood - interesting
but connectable. For every pair (or pairs inside a candidate subset):

    score = (1 - cosine similarity of descriptions) x log2(1 + neighbourhood)
    neighbourhood = number of THIRD skills whose "Pairs with" names both + 1 if they share a family

Pairs already crossed (a provided list) and pairs where one is a composite of the other ("merged from X",
"composite/hybrid of X", "crossed from X") are excluded. Returns the top-k with a one-line reason.

    from pollinate import load_library, route
    for p in route(load_library(root), top=5): print(p["pair"], p["reason"])
    python pollinate.py --top 5 [--crossed a+b,c+d] [--only a,b,c] [--root DIR]
    python pollinate.py --selftest
"""
from __future__ import annotations

import math
import re
import sys
from itertools import combinations
from pathlib import Path

sys.dont_write_bytecode = True
SK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SK / "skill-finder"))
from find_skill import _tokens  # noqa: E402

PAIRS = re.compile(r"pairs with\b(.*?)(?:\.(?:\s|$)|$)", re.I | re.S)
FAMILY = re.compile(r"\b([a-z][a-z-]*?)-family\b|\bthe ([a-z][a-z-]*) family\b", re.I)
COMPOSITE = re.compile(r"(merged from|composite of|hybrid of|crossed from|cross of|fusion of)([^.)\n]*)", re.I)
NAME = re.compile(r"[a-z0-9][a-z0-9-]*[a-z0-9]")


def _frontmatter(text):
    name = desc = ""
    if text.startswith("---"):
        for line in text.splitlines()[1:60]:
            if line.strip() == "---":
                break
            if line.startswith("name:"):
                name = line.split(":", 1)[1].strip().strip("'\"")
            elif line.startswith("description:"):
                desc = line.split(":", 1)[1].strip().strip("'\"")
    return name, desc


def load_library(root=None) -> dict:
    """{name: {desc, body, pairs:set, families:set, absorbs:set, vec}} for every <root>/<skill>/SKILL.md."""
    root = Path(root or SK)
    raw = {}
    for d in sorted(p for p in root.iterdir() if p.is_dir() and (p / "SKILL.md").exists()):
        text = (d / "SKILL.md").read_text(encoding="utf-8", errors="replace")
        name, desc = _frontmatter(text)
        raw[name or d.name] = (desc, text)
    names = set(raw)
    lib = {}
    for n, (desc, text) in raw.items():
        pairs = set()
        for seg in PAIRS.findall(text):
            pairs |= set(NAME.findall(seg.lower())) & names
        fams = {(a or b).lower() for a, b in FAMILY.findall(desc)}
        absorbs = set()
        for _, seg in COMPOSITE.findall(text):
            absorbs |= set(NAME.findall(seg.lower().split("pairs with")[0])) & names
        job = PAIRS.sub("", desc)                       # similarity on the job, not on the neighbour list
        lib[n] = {"desc": desc, "pairs": pairs - {n}, "families": fams, "absorbs": absorbs - {n},
                  "toks": _tokens(n + " " + job)}
    df = {}
    for s in lib.values():
        for t in set(s["toks"]):
            df[t] = df.get(t, 0) + 1
    N = len(lib)
    for s in lib.values():
        tf = {}
        for t in s["toks"]:
            tf[t] = tf.get(t, 0) + 1
        vec = {t: c * math.log((N + 1) / (df[t] + 0.5)) for t, c in tf.items()}
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        s["vec"] = {t: v / norm for t, v in vec.items()}
    return lib


def cosine(a: dict, b: dict) -> float:
    if len(a) > len(b):
        a, b = b, a
    return sum(v * b.get(t, 0.0) for t, v in a.items())


def _key(a, b):
    return tuple(sorted((a, b)))


def _parse_crossed(crossed):
    out = set()
    for c in crossed or []:
        parts = re.split(r"\s*(?:\+|\bx\b|,)\s*", c) if isinstance(c, str) else list(c)
        if len(parts) == 2:
            out.add(_key(*parts))
    return out


def route(lib: dict, top: int = 5, crossed=None, only=None) -> list:
    pool = set(only) & set(lib) if only else set(lib)
    done = _parse_crossed(crossed)
    comention = {}
    for c, s in lib.items():
        for a, b in combinations(sorted(s["pairs"] & pool), 2):
            comention.setdefault((a, b), []).append(c)
    fam_pairs = {}
    for a, b in combinations(sorted(pool), 2):
        shared = lib[a]["families"] & lib[b]["families"]
        if shared:
            fam_pairs[(a, b)] = shared
    out = []
    for k in set(comention) | set(fam_pairs):
        a, b = k
        if k in done or b in lib[a]["absorbs"] or a in lib[b]["absorbs"]:
            continue
        via, fam = comention.get(k, []), fam_pairs.get(k, set())
        nb = len(via) + (1 if fam else 0)
        sim = cosine(lib[a]["vec"], lib[b]["vec"])
        score = (1 - sim) * math.log2(1 + nb)
        bits = [f"different jobs (cos {sim:.2f})"]
        if via:
            bits.append(f"co-listed in Pairs-with of {', '.join(via[:3])}{' +%d' % (len(via) - 3) if len(via) > 3 else ''}")
        if fam:
            bits.append(f"both {'/'.join(sorted(fam))}-family")
        out.append({"pair": k, "score": round(score, 3), "sim": round(sim, 3), "neighbourhood": nb,
                    "reason": "; ".join(bits)})
    out.sort(key=lambda r: (-r["score"], r["pair"]))
    return out[:top]


def _selftest() -> bool:
    import shutil
    import tempfile
    ok = {}
    root = Path(tempfile.mkdtemp(prefix="pollinate_"))
    try:
        def mk(n, d, body=""):
            (root / n).mkdir()
            (root / n / "SKILL.md").write_text(f"---\nname: {n}\ndescription: {d}\n---\n{body}", encoding="utf-8")
        mk("hurst", "Classify a price series as trending or mean reverting with the Hurst exponent.")
        mk("half-life", "Estimate the mean reversion half life of a price series. Pairs with hurst.")
        mk("token-bucket", "Rate limit outbound calls with a token bucket.")
        mk("backoff-retry", "Retry failed calls with exponential backoff and jitter.")
        mk("planner", "Plan the week. Pairs with hurst, token-bucket and half-life.")
        mk("router", "Route requests. Pairs with hurst, token-bucket and backoff-retry.")
        mk("bud", "Split a sub-tool from a parent; a reproduction-family skill.")
        mk("graft", "Attach a branch onto a host; a reproduction-family skill.")
        mk("mega", "Everything at once. Pairs with token-bucket, backoff-retry.",
           "## Retry (merged from backoff-retry)\n")
        lib = load_library(root)
        ok["Pairs-with, family and merged-from are parsed"] = (
            lib["planner"]["pairs"] == {"hurst", "token-bucket", "half-life"}
            and lib["bud"]["families"] == {"reproduction"} and lib["mega"]["absorbs"] == {"backoff-retry"})
        ok["similar jobs score higher cosine than different jobs"] = (
            cosine(lib["hurst"]["vec"], lib["half-life"]["vec"]) > cosine(lib["hurst"]["vec"], lib["token-bucket"]["vec"]))
        r = route(lib, top=10)
        ok["the top pair is the dissimilar one with two shared neighbours (hurst+token-bucket)"] = (
            r[0]["pair"] == ("hurst", "token-bucket") and r[0]["neighbourhood"] == 2 and "planner" in r[0]["reason"])
        ok["a co-listed but near-duplicate pair ranks below the complementary one"] = (
            [x["pair"] for x in r].index(("half-life", "hurst")) > 0)
        ok["shared family alone makes a pair connectable"] = ("bud", "graft") in [x["pair"] for x in r]
        ok["a composite and its absorbed part are never proposed"] = all(
            set(x["pair"]) != {"mega", "backoff-retry"} for x in route(lib, top=100))
        r2 = route(lib, top=10, crossed=["token-bucket+hurst"])
        ok["already-crossed pairs (any order, a+b strings) are excluded"] = ("hurst", "token-bucket") not in [x["pair"] for x in r2]
        ok["--only restricts to the candidate subset"] = all(
            set(x["pair"]) <= {"bud", "graft", "hurst"} for x in route(lib, top=10, only=["bud", "graft", "hurst"]))
        ok["an isolated pair with no neighbourhood never appears (bad input: no links)"] = route(
            lib, top=10, only=["half-life", "backoff-retry"]) == []
    finally:
        shutil.rmtree(root, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
    crossed = [c for c in (opt("--crossed", "") or "").split(",") if c]
    only = [o for o in (opt("--only", "") or "").split(",") if o] or None
    lib = load_library(opt("--root"))
    for r in route(lib, top=int(opt("--top", 5)), crossed=crossed, only=only):
        print(f"{r['score']:5.2f}  {r['pair'][0]} x {r['pair'][1]}  - {r['reason']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
