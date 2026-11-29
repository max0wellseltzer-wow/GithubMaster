"""novelty - measure when a generator (me, brainstorming skills/ideas) has run dry (backs the novelty-meter skill).

For an ORDERED sequence of candidates (name + description) it computes, for each one:
  * prior   - max similarity to everything generated before it (word-shingle Jaccard, collision-registry's measure)
  * library - optionally, max similarity to an existing skill library (read with skill-finder's loader)
  * dup     - max(prior, library) >= --dup (default 0.4)
  * rolling - novelty rate (share of non-dups) over the last --window candidates (default 10)
and flags EXHAUSTED at the first point where the rolling DUP share exceeds --exhaust (default 0.5) for --k
consecutive windows (default 3). That is the "be upfront when you run out" signal: stop and say so.

    python novelty.py candidates.jsonl            # {"name":..., "description":...} per line (or a .json list)
    python novelty.py ideas.txt --library         # "name: description" or "name - description" lines
    python novelty.py --skills                    # the live library itself, in SKILL.md creation-time order
    python novelty.py FILE [--window 10] [--exhaust 0.5] [--k 3] [--dup 0.4] [--library [DIR]] [--quiet]
    python novelty.py --selftest
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
SK = Path(__file__).resolve().parents[1]
for _d in ("collision-registry", "skill-finder"):
    sys.path.insert(0, str(SK / _d))
from collisions import shingles  # noqa: E402  (sibling skill: one similarity measure for both tools)
from find_skill import load  # noqa: E402


def _jac(a, b) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def read_candidates(path) -> list:
    """JSON list / JSONL of {name, description} or text lines 'name: desc' / 'name - desc'. Bad rows skipped."""
    p = Path(path)
    raw = p.read_text(encoding="utf-8", errors="replace")
    rows = []
    if p.suffix.lower() in (".json", ".jsonl"):
        items = []
        try:
            data = json.loads(raw)
            items = data if isinstance(data, list) else [data]
        except ValueError:
            for line in raw.splitlines():
                try:
                    items.append(json.loads(line))
                except ValueError:
                    continue
        for it in items:
            if isinstance(it, dict) and str(it.get("name") or "").strip():
                rows.append({"name": str(it["name"]).strip(), "description": str(it.get("description") or "")})
    else:
        for line in raw.splitlines():
            line = line.strip().lstrip("-*0123456789.) ").strip()
            for sep in (": ", " - ", " -- "):
                if sep in line:
                    n, d = line.split(sep, 1)
                    rows.append({"name": n.strip(), "description": d.strip()})
                    break
    return rows


def library_texts(root) -> list:
    return [(s["name"], f"{s['name']} {s['desc']}") for s in load(Path(root))]


def measure(cands, library=(), window: int = 10, exhaust: float = 0.5, k: int = 3, dup: float = 0.4) -> dict:
    if window < 1 or k < 1:
        raise ValueError("window and k must be >= 1")
    lib = [(n, shingles(t)) for n, t in library]
    prior, rows, run, flagged = [], [], 0, None
    for i, c in enumerate(cands):
        me = shingles(f"{c['name']} {c.get('description', '')}")
        best_p = max(((_jac(me, s), n) for n, s in prior), default=(0.0, "-"))
        best_l = max(((_jac(me, s), n) for n, s in lib if n != c["name"]), default=(0.0, "-"))
        is_dup = max(best_p[0], best_l[0]) >= dup
        row = {"i": i + 1, "name": c["name"], "prior": round(best_p[0], 3), "prior_of": best_p[1],
               "library": round(best_l[0], 3), "library_of": best_l[1], "dup": is_dup}
        rows.append(row)
        prior.append((c["name"], me))
        last = rows[-window:]
        row["rolling_novelty"] = round(1 - sum(r["dup"] for r in last) / len(last), 3) if len(rows) >= window else None
        hot = row["rolling_novelty"] is not None and (1 - row["rolling_novelty"]) > exhaust
        run = run + 1 if hot else 0
        if run >= k and flagged is None:
            flagged = i + 1
    return {"rows": rows, "exhausted_at": flagged, "n": len(rows), "dups": sum(r["dup"] for r in rows),
            "params": {"window": window, "exhaust": exhaust, "k": k, "dup": dup}}


def render(res: dict, quiet: bool = False) -> str:
    out = []
    if not quiet:
        for r in res["rows"]:
            near = max((r["prior"], r["prior_of"]), (r["library"], "lib:" + r["library_of"]))
            roll = "  -  " if r["rolling_novelty"] is None else f"{r['rolling_novelty']:.2f}"
            out.append(f"{r['i']:4d} {'DUP' if r['dup'] else '   '} sim={near[0]:.2f} nov={roll} "
                       f"{r['name'][:34]:34s} ~ {near[1][:40]}")
    p = res["params"]
    out.append(f"{res['n']} candidate(s), {res['dups']} near-dup(s) (sim >= {p['dup']}), window {p['window']}")
    out.append(f"EXHAUSTED at #{res['exhausted_at']}: rolling dup share > {p['exhaust']} for {p['k']} consecutive "
               f"windows - say so upfront, stop generating" if res["exhausted_at"] else
               "NOT exhausted: still producing new material")
    return "\n".join(out)


_STOPW = set("the and for with that this from into each when what your you are was were will have has not but "
             "use uses using any all can its their them they then than also more most".split())


def _content(text):
    return {w[:-1] if len(w) > 4 and w.endswith("s") else w
            for w in re.findall(r"[a-z]{3,}", text.lower()) if w not in _STOPW}


def scope_drift(prompt: str, cands, floor: float = 0.15, window: int = 5, k: int = 2) -> dict:
    """Scope leash (merged from scope-leash): how much of each candidate's vocabulary comes from the PROMPT that asked
    for it. Novelty compares items with each other; this compares them with the ask. A run whose rolling scope stays
    under `floor` for k windows has DRIFTED - e.g. 'reproduction' skills sliding into general physics after
    'skills that simply fascinate you'."""
    pw = _content(prompt)
    if not pw:
        raise ValueError("the prompt has no content words to measure scope against")
    rows = []
    for c in cands:
        w = _content(c["name"].replace("-", " ") + " " + c.get("description", ""))
        rows.append({"name": c["name"], "scope": round(len(w & pw) / len(w), 3) if w else 0.0})
    rolling = [sum(r["scope"] for r in rows[max(0, i - window + 1):i + 1]) / min(window, i + 1) for i in range(len(rows))]
    run, drift_at = 0, None
    for i, v in enumerate(rolling):
        run = run + 1 if (i + 1 >= window and v < floor) else 0
        if run >= k and drift_at is None:
            drift_at = i - k + 1
    return {"rows": rows, "rolling": rolling, "drifted": drift_at is not None,
            "drift_starts_at": None if drift_at is None else rows[drift_at]["name"]}


def _selftest() -> bool:
    import random
    import shutil
    import tempfile
    rng = random.Random(7)
    vocab = [f"w{i}" for i in range(4000)]
    fresh = [{"name": f"idea{i}", "description": " ".join(rng.sample(vocab, 14))} for i in range(20)]
    base = fresh[3]["description"].split()
    redo = [{"name": f"redo{i}", "description": " ".join(base[:-2] + rng.sample(vocab, 2))} for i in range(12)]
    checks = {}
    tmp = Path(tempfile.mkdtemp(prefix="novelty_selftest_"))
    try:
        r_fresh = measure(fresh, window=5, k=3)
        checks["all-distinct sequence: no dups, never EXHAUSTED"] = (
            r_fresh["dups"] == 0 and r_fresh["exhausted_at"] is None)
        r = measure(fresh + redo, window=5, exhaust=0.5, k=3)
        checks["rewordings after 20 fresh ideas trip EXHAUSTED shortly after they start (#23..#26)"] = (
            r["exhausted_at"] is not None and 23 <= r["exhausted_at"] <= 26)
        checks["each redo's nearest prior is the idea it copies (or an earlier redo)"] = all(
            x["prior_of"] in ("idea3",) or x["prior_of"].startswith("redo") for x in r["rows"][20:])
        blip = fresh[:10] + redo[:2] + fresh[10:]
        checks["a short burst of dups (< k windows) is NOT exhaustion"] = measure(blip, window=5, k=3)[
            "exhausted_at"] is None
        lib = [("old-skill", fresh[0]["description"])]
        r_lib = measure([{"name": "new", "description": fresh[0]["description"]}], library=lib, window=1, k=1)
        checks["library match counts as a dup even with no prior candidates"] = (
            r_lib["rows"][0]["dup"] and r_lib["rows"][0]["library_of"] == "old-skill" and r_lib["exhausted_at"] == 1)
        f = tmp / "c.jsonl"
        f.write_text('{"name":"a","description":"x y z"}\n{broken\n["list"]\n{"description":"no name"}\n'
                     '{"name":"b","description":"p q r"}\n', encoding="utf-8")
        t = tmp / "c.txt"
        t.write_text("1. alpha: first thing\n- beta - second thing\njunk line without separator\n", encoding="utf-8")
        checks["planted bad rows (broken JSON, non-dict, nameless) are skipped; txt lines parsed"] = (
            [c["name"] for c in read_candidates(f)] == ["a", "b"]
            and [c["name"] for c in read_candidates(t)] == ["alpha", "beta"])
        bad = False
        try:
            measure(fresh, window=0)
        except ValueError:
            bad = True
        checks["window < 1 is refused; empty input renders NOT exhausted"] = (
            bad and "NOT exhausted" in render(measure([])))
        sk = tmp / "skills" / "zz"
        sk.mkdir(parents=True)
        (sk / "SKILL.md").write_text("---\nname: zz\ndescription: x y z\n---\n", encoding="utf-8")
        checks["library loads through skill-finder"] = library_texts(tmp / "skills") == [("zz", "zz x y z")]
        ask = "skills modeled on reproduction: sex, mutation, egg laying, cloning, viral propagation, breeding"
        on = [{"name": f"r{i}", "description": d} for i, d in enumerate(
            ["breed two parents by sex", "clone a skill exactly", "mutation of a genome", "egg laying batches",
             "viral propagation of a snippet", "breeding a population", "cloning check for copies"])]
        off = [{"name": f"p{i}", "description": d} for i, d in enumerate(
            ["sandpile avalanche sizes", "light caustics through glass", "benford leading digits",
             "erosion of riverbanks", "sandpile of starlings", "lindy expected lifetime"])]
        sd = scope_drift(ask, on + off, window=3, k=2)
        checks["scope leash: an on-topic run that slides off-topic is flagged where it drifts"] = (
            sd["drifted"] and sd["drift_starts_at"].startswith("p"))
        checks["scope leash: an on-topic run stays leashed"] = not scope_drift(ask, on, window=3, k=2)["drifted"]
    except Exception as e:
        checks[f"selftest crashed: {type(e).__name__}: {e}"] = False
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for k_, v in checks.items():
        print(("PASS " if v else "FAIL ") + k_)
    return all(checks.values())


def main(argv) -> int:
    argv = list(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")       # Windows cp1252 console vs non-ASCII names
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    opts = {"--window": 10, "--exhaust": 0.5, "--k": 3, "--dup": 0.4}
    for name, default in list(opts.items()):
        if name in argv:
            i = argv.index(name)
            opts[name] = type(default)(argv[i + 1])
            del argv[i:i + 2]
    quiet = "--quiet" in argv
    root = Path.home() / ".claude" / "skills"
    library = []
    if "--library" in argv:
        i = argv.index("--library")
        if i + 1 < len(argv) and Path(argv[i + 1]).is_dir():
            root = Path(argv.pop(i + 1))
        argv.pop(i)
        library = library_texts(root)
    argv = [a for a in argv if a != "--quiet"]
    if argv and argv[0] == "--skills":
        dirs = sorted((d for d in root.iterdir() if (d / "SKILL.md").exists()), key=lambda d: (d / "SKILL.md").stat().st_mtime)
        texts = dict(library_texts(root))
        cands = [{"name": d.name, "description": texts.get(d.name, d.name)} for d in dirs]
        library = []                                    # the sequence IS the library: compare to prior only
    elif argv:
        cands = read_candidates(argv[0])
    else:
        print(__doc__)
        return 2
    res = measure(cands, library, opts["--window"], opts["--exhaust"], opts["--k"], opts["--dup"])
    print(render(res, quiet))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
