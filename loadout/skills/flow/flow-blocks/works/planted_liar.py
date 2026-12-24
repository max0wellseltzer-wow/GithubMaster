"""planted-liar's engine: how good is this reviewer, on this file, today? Some of the bugs in front of it are lies.

    plant     --set target=<file.py>: `plants` quiet bugs (a flipped comparison, a dropped `not`, an off-by-one, and/or
              swapped) go into one review copy, {dir}/review/; the key is sealed in {dir}/sealed/ and its hash is logged
    reveal    FOUND.json [{"line", "why"}], written by a reader who saw only the review copy, is marked against the key:
              `sharp` (at least `floor` of the plants found) or `blind`. What it found that nobody planted: SUSPECTS.json
    tally     gate: PROVED.json gives each suspect {"line", "repro": command, "shows": what it prints, "should": what a right
              file would print} or {"line", "not": why}; the repros are run on the real file, where the right answer must be
              missing, and again with it taken away, where they must not show the wrong one; from the hit rate,
              how many real bugs a reader like this one is likely to have left (the plants are easy: it is a floor)
"""

from __future__ import annotations

import ast
import base64
import json
import re
import zlib
from pathlib import Path

from true_tests import plants as sites
from workkit import Bench, Job, broken, copy_of, done, flow, main, proves, reason, sh

QUIET = {"cmp", "not", "num", "andor"}


def off_limits(text: str) -> list[tuple[int, int]]:
    """Line ranges no plant goes into: the file's own tests, where a bug would be a lie about nothing."""
    return [(n.lineno, n.end_lineno) for n in ast.walk(ast.parse(text)) if isinstance(n, (ast.FunctionDef, ast.If))
            and ("test" in getattr(n, "name", "") or (isinstance(n, ast.If) and "__main__" in ast.dump(n.test)))]


def plant(job: Job) -> None:
    target, want = job.var("target"), job.var("plants", 6)
    text = (job.repo / target).read_text(encoding="utf-8")
    shut, chosen, lines = off_limits(text), [], set()
    for bug in sites(text, 100_000, job.var("seed", 1)):
        near = {bug["line"] + d for d in (-2, -1, 0, 1, 2)}
        if bug["kind"] in QUIET and not near & lines and not any(a <= bug["line"] <= z for a, z in shut):
            chosen.append(bug)
            lines.add(bug["line"])
        if len(chosen) == want:
            break
    if len(chosen) < 3:
        broken(f"only {len(chosen)} places in {target} can hold a quiet bug: pick a file with more logic")
    lie = text
    for bug in sorted(chosen, key=lambda b: -b["start"]):
        lie = lie[:bug["start"]] + bug["new"] + lie[bug["end"]:]
    ast.parse(lie)
    job.save(f"review/{Path(target).name}", lie)
    key = base64.b85encode(zlib.compress(json.dumps(chosen).encode())).decode()
    job.save("sealed/key.txt", key)
    done("done", f"{len(chosen)} lies planted in review/{Path(target).name}; the key is sealed as {flow.sha(key)}")


def the_lies(job: Job) -> list[dict]:
    return json.loads(zlib.decompress(base64.b85decode(job.text("sealed/key.txt"))))


def reveal(job: Job) -> None:
    found, lies = job.rows("FOUND.json", "line", "why"), the_lies(job)
    if len({int(f["line"]) for f in found}) > 3 * len(lies):
        done("blind", f"{len(found)} findings for {len(lies)} plants: naming every line finds everything and says nothing")
    hits, named = [], set()                        # one finding a plant, the nearest: a real bug on the next line stays a suspect
    for bug in lies:
        near = [(abs(int(f["line"]) - bug["line"]), n) for n, f in enumerate(found) if abs(int(f["line"]) - bug["line"]) <= 1]
        if near:
            hits.append(bug)
            named.add(min(near)[1])
    missed = [bug for bug in lies if bug not in hits]
    suspects = [f for n, f in enumerate(found) if n not in named]
    job.save("SUSPECTS.json", suspects)
    rate = len(hits) / len(lies)
    job.save("RECALL.json", {"planted": len(lies), "found": len(hits), "rate": rate, "suspects": len(suspects)})
    lines = [f"found   line {b['line']}: `{b['was']}` had become `{b['now']}`" for b in hits]
    lines += [f"missed  line {b['line']}: `{b['was']}` had become `{b['now']}`" for b in missed]
    done("sharp" if rate >= job.var("floor", 0.5) else "blind", *lines, *[f"suspect line {s['line']}: {s['why']}" for s in suspects],
         f"{len(hits)} of {len(lies)} lies found; {len(suspects)} suspects in the real code")


def own_test(job: Job) -> str:
    """The file's own selftest, when it has one."""
    text = (job.repo / job.var("target")).read_text(encoding="utf-8")
    return f"python3 -B {job.var('target')} --selftest" if "--selftest" in text and "def selftest" in text else ""


def tally(job: Job) -> None:
    suspects, recall = job.load("SUSPECTS.json"), job.load("RECALL.json")
    rows = {int(r["line"]): r for r in job.rows("PROVED.json", "line")} if suspects else {}
    bad, real = [], []
    for s in suspects:
        row = rows.get(int(s["line"]), {})
        if row.get("not"):
            bad += [f"line {s['line']}: `not` says {row['not']!r}: four words or more, what makes it safe"] * (not reason(row["not"]))
            continue
        if not row.get("repro") or not row.get("shows"):
            bad.append(f"line {s['line']} has no verdict: a `repro` that `shows` it and what it `should` print, or `not` and why")
            continue
        shows, should = str(row["shows"]).strip(), str(row.get("should", "")).strip()
        if not should or should == shows:
            bad.append(f"line {s['line']}: `should` must say what a right file prints there, and it is not {shows!r}: printing something is not yet a bug")
            continue
        with copy_of(job.repo) as top:
            why = proves(row["repro"], shows, top, top / job.var("target"))
            if not why and should not in shows and should in sh(row["repro"], top)[1]:
                why = f"`{row['repro']}` prints {should!r}, which is what you say is right"
        bad += [f"line {s['line']}: {why}"] * bool(why)
        real += [{**s, "shows": shows, "should": should}] * (not why)
    if bad:
        done("refused", *bad)
    k, n = recall["found"], recall["planted"]
    left = (n + 1) * (len(real) + n + 1 - (n - k)) / (k + 1) - 1 - n - len(real) if k else None      # Chapman: the plants are the marked fish
    line = (f"{len(real)} real bugs proved by a run; the reader finds {k} of {n}, so expect {f'about {left:.1f}' if left >= 1 else 'fewer than one'} more as easy to see as a plant, "
            f"and nothing is said of subtler ones" if left is not None else f"{len(real)} real bugs proved; the reader found no plant, so nothing can be said of the rest")
    for r in real:
        job.hand("red-lock", f"{job.vars.get('target', 'the file')}, line {r['line']}: {r['why']} (it prints {r['shows'][:60]}, it should print {r['should'][:60]})", "a real bug, proved by a run",
                 suite=job.vars.get("test") or own_test(job))
    job.save("TALLY.json", {**recall, "real": real, "likely_left": left})
    done("done", *[f"REAL line {r['line']}: {r['why']}\n    prints {r['shows'][:120]}\n    should {r['should'][:120]}" for r in real], line)


def selftest() -> int:
    code = "".join(f"def f{i}(a, b):\n    if a > {i + 2} and b != {i}:\n        return a - {i + 1}\n    return b\n\n\n" for i in range(8))
    b = Bench("planted_liar", {"mod.py": code + "def selftest():\n    return 1 > 2\n"}, {"target": "mod.py", "plants": "4"})
    b.expect("a file with logic", plant, "done", "4 lies")
    lies, copy = the_lies(b.job), (b.job.dir / "review" / "mod.py").read_text()
    b.check("a plant is not in the review copy", all(copy.splitlines()[x["line"] - 1].strip() == x["now"] for x in lies))
    b.check("a plant went into the file's own test", all(x["line"] < 49 for x in lies))
    b.check("the key can be read by eye", "start" not in b.job.text("sealed/key.txt"))
    b.job.save("FOUND.json", [{"line": n, "why": "?"} for n in range(1, 48)])
    b.expect("a reader who names every line", reveal, "blind", "says nothing")
    b.job.save("FOUND.json", [{"line": lies[0]["line"], "why": "x"}])
    b.expect("one of four", reveal, "blind", "1 of 4")
    b.job.save("FOUND.json", [{"line": x["line"], "why": "flipped"} for x in lies[:2]] + [{"line": 48, "why": "says f7 is wrong"}])
    b.expect("two of four and a suspect", reveal, "sharp", "1 suspects")
    b.job.save("PROVED.json", [{"line": 48, "repro": "python -c \"print(1)\"", "shows": "wrong", "should": "x"}])
    b.expect("a repro that shows nothing", tally, "refused", "does not show")
    b.job.save("PROVED.json", [{"line": 48, "repro": "echo wrong", "shows": "wrong", "should": "5"}])
    b.expect("a repro that says the words itself", tally, "refused", "empty folder")
    b.job.save("PROVED.json", [{"line": 48, "repro": "python -c \"import mod; print(mod.f7(0, 5))\"", "shows": "5"}])
    b.expect("a right answer called a bug", tally, "refused", "not yet a bug")
    b.job.save("PROVED.json", [{"line": 48, "repro": "python -c \"import mod; print('f7', mod.f7(0, 5), 'of', 3 * 3)\"", "shows": "f7 5", "should": "of 9"}])
    b.expect("a bug whose right answer is printed too", tally, "refused", "what you say is right")
    b.job.save("PROVED.json", [{"line": 48, "not": "."}])
    b.expect("cleared with a full stop", tally, "refused", "four words")
    b.job.save("PROVED.json", [{"line": 48, "repro": "python -c \"import mod; print('f7 gives', mod.f7(0, 5))\"", "shows": "f7 gives 5", "should": "f7 gives -8"}])
    b.expect("a suspect proved real", tally, "done", "as easy to see as a plant")
    b.job.vars["target"] = "tiny.py"
    b.write({"tiny.py": "x = 1\n"})
    b.expect("a file with no logic", plant, "", "only")
    return b.end()


if __name__ == "__main__":
    main({"plant": plant, "reveal": reveal, "tally": tally}, selftest)
