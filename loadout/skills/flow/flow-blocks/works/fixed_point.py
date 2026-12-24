"""fixed-point's engine: revise a page until a round changes nothing that matters, and measure whether it was getting there.

    first      --set file=<page>: version 0 is kept
    contract   after a round: REVISION.json [{"class": CORRECTION | ADDITION | CLARIFICATION | COSMETIC | CHECKED, "what", "why"}]. The
               distance d of this version from the last (share of words changed) and the ratio to the one before are measured:
               `fixed`    no correction, no addition, d under `still` (0.02), at least one CHECKED row (which claim was held
                          against what, with the command that shows it: the runner runs it), and nothing a machine can see is wrong (a TODO, a doubled word, a dead path)
               `cycling`  this version is an earlier one again: the rounds argue with each other, and one must win by hand
               `growing`  d rises two rounds running, or from round 3 the page is half again as long as round 1 left it
               `moving`   neither yet; a ratio under 1 means it converges. Words changed that no row owns up to, and rows
                          that changed no word, are named
From Max's Crucible, phase 5: "zero substantive findings" the moment it is true is a success, not a lack of effort.
"""

from __future__ import annotations

import re
from difflib import SequenceMatcher

from urllib.parse import unquote

from workkit import Bench, Job, broken, done, flow, main, proves

CLASSES = ("CORRECTION", "ADDITION", "CLARIFICATION", "COSMETIC", "CHECKED")


def apart(a: str, b: str) -> float:
    return 1 - SequenceMatcher(None, re.findall(r"\S+", a), re.findall(r"\S+", b), autojunk=False).ratio()


def now(job: Job) -> str:
    path = job.repo / job.var("file")
    return path.read_text(encoding="utf-8") if path.is_file() else broken(f"no {job.var('file')} here")


def plain_faults(job: Job, text: str) -> list[str]:
    """What needs no reader to be wrong."""
    prose = re.sub(r"```.*?```", "", text, flags=re.S)
    prose = re.sub(r"`[^`\n]*`", "` `", prose)      # a page may name TODO.md; it may not have a TODO
    bad = [f"unfinished: {m.group(0)[:60]}" for m in re.finditer(r"\b(TODO|TBD|FIXME|XXX)\b.{0,40}", prose)]
    bad += [f"a doubled word: {m.group(0)}" for m in re.finditer(r"\b(?!that that|had had)([A-Za-z]{2,}) \1\b", prose)]
    here = (job.repo / job.var("file")).parent
    for m in re.finditer(r"\]\((?!\w+:|#)([^)#\s]+)", prose):
        bad += [f"a link to nothing: {m.group(1)}"] * (not (here / unquote(m.group(1))).exists() and not (job.repo / unquote(m.group(1))).exists())
    return bad


def first(job: Job) -> None:
    text = now(job)
    job.save("versions/0.txt", text)
    job.save("ORBIT.json", [])
    done("done", f"{job.var('file')}: {len(text.split())} words kept as version 0")


def contract(job: Job) -> None:
    text, orbit, rows = now(job), job.load("ORBIT.json"), job.load("REVISION.json")
    odd = [r for r in rows if not isinstance(r, dict) or r.get("class") not in CLASSES or not r.get("what")]
    if odd:
        broken(f"REVISION.json: each row needs a class ({', '.join(CLASSES)}) and what: {str(odd[0])[:120]}")
    if rows and flow.sha(job.text("REVISION.json")) == (orbit[-1].get("rows") if orbit else ""):
        broken("REVISION.json is the last round's: write this round's rows (nothing changed: one CHECKED row that says what you held against what)")
    past = [job.text(f"versions/{i}.txt") for i in range(len(orbit) + 1)]
    d, matter = apart(past[-1], text), [r for r in rows if r["class"] in CLASSES[:2]]
    ratio = d / orbit[-1]["d"] if orbit and orbit[-1]["d"] else None
    orbit.append({"d": round(d, 4), "ratio": round(ratio, 3) if ratio is not None else None, "matter": len(matter), "words": len(text.split()), "rows": flow.sha(job.text("REVISION.json"))})
    job.save(f"versions/{len(orbit)}.txt", text)
    job.save("ORBIT.json", orbit)
    still = job.var("still", 0.02)
    changes, checked = [r for r in rows if r["class"] != "CHECKED"], [r for r in rows if r["class"] == "CHECKED"]
    told = [f"{d:.0%} of the words changed and REVISION.json owns up to nothing"] * (d > still and not changes)
    told += [f"{len(changes)} changes are listed and not one word changed"] * (d == 0 and bool(changes))
    for r in checked:                              # a claim is held against something when the runner can do it again
        if not r.get("run") or not r.get("shows"):
            told.append(f"CHECKED {str(r['what'])[:60]!r}: no `run` (a command) and `shows` (words it prints)")
        elif why := proves(r["run"], str(r["shows"]), job.repo):
            told.append(f"CHECKED {str(r['what'])[:60]!r}: {why}")
    old, new = re.findall(r"\S+", past[-1]), re.findall(r"\S+", text)
    swaps = [f"{' '.join(old[a:b])[:60]!r} is now {' '.join(new[c:e])[:60]!r}" for op, a, b, c, e in SequenceMatcher(None, old, new, autojunk=False).get_opcodes() if op != "equal"]
    told += ["changed, and no row says so: " + "; ".join(swaps[:4])] * (bool(swaps) and not changes and d <= still)
    told += plain_faults(job, text) + ["no CHECKED row: which claim of the page did you hold against what?"] * (not matter and not checked)
    path = " > ".join(f"{o['d']:.3f}" for o in orbit)
    line = f"round {len(orbit)}: distance {path}" + (f", ratio {ratio:.2f}" if ratio is not None else "") + f"; {len(matter)} corrections or additions"
    back = next((i for i, old in enumerate(past[:-1]) if d > still and apart(old, text) < 0.005), None)
    if back is not None:
        done("cycling", *told, f"{line}. This is version {back} again")
    if (len(orbit) > 2 and orbit[-1]["d"] > orbit[-2]["d"] > orbit[-3]["d"]) or (len(orbit) > 2 and len(text.split()) > 1.5 * len(past[1].split()) + 20):
        done("growing", *told, f"{line}. {len(past[0].split())} words at first, {len(text.split())} now")
    if not matter and d <= still and not told:
        done("fixed", *(f"small change: {s}" for s in swaps[:8]), line)
    done("moving", *told, line)


def selftest() -> int:
    page = " ".join(f"word{i}" for i in range(200)) + "\n"
    b = Bench("fixed_point", {"page.md": page}, {"file": "page.md"})

    def step(what: str, text: str, rows: list, exit: str, says: str = "") -> None:
        b.write({"page.md": text})
        b.job.save("REVISION.json", rows)
        b.expect(what, contract, exit, says)

    big, small = [{"class": "CORRECTION", "what": "x", "why": "y"}], [{"class": "COSMETIC", "what": "x"}]
    b.expect("start", first, "done", "200 words")
    step("a big round", page.replace("word1", "term1"), big, "moving", "1 corrections")
    step("words changed in silence", page.replace("word1", "name1"), [], "moving", "owns up to nothing")
    step("back where it was", page.replace("word1", "term1"), big, "cycling", "version 1 again")
    step("a cosmetic row that is not a class", page, [{"class": "NICE", "what": "x"}], "", "class")
    b.expect("start again", first, "done")
    step("one half", page.replace("word1", "term1"), big, "moving")
    step("nothing held against anything", page.replace("word1", "term1").replace("word7 ", "word seven "), small, "moving", "no CHECKED row")
    step("last round's rows again", page.replace("word1", "term1"), small, "", "last round's")
    b.expect("start again", first, "done")
    step("one half", page.replace("word1", "term1"), big, "moving")
    small += [{"class": "CHECKED", "what": "word9 against the list", "run": "grep -o word9 page.md", "shows": "word9"}]
    step("nearly nothing", page.replace("word1", "term1").replace("word7 ", "word seven "), small, "fixed", "0 corrections")
    b.expect("start again", first, "done")
    step("a check that only says its words", page, [{"class": "CHECKED", "what": "ok", "run": "echo fine", "shows": "fine"}], "moving", "empty folder")
    b.expect("start again", first, "done")
    step("a check in words only", page, [{"class": "CHECKED", "what": "ok"}], "moving", "no `run`")
    step("a small change in silence", page.replace("word7 ", "word seven "), [*small[1:]], "moving", "is now 'word seven'")
    small += [{"class": "COSMETIC", "what": "again"}]
    b.expect("start again", first, "done")
    step("a page nobody finished", page.replace("word1", "term1").replace("word7 ", "word seven ") + "TODO the the end [x](no/where.md)\n", small, "moving", "a link to nothing")
    small += [{"class": "COSMETIC", "what": "once more"}]
    b.expect("start again", first, "done")
    b.write({"page.md": page})
    b.expect("start from the page", first, "done")
    step("changes listed, none made", page, small, "moving", "not one word changed")
    b.expect("start a third time", first, "done")
    step("twice as long at once: a short page filled in", page + page.replace("word", "more"), big, "moving")
    for n, more in enumerate(("less", "again"), 2):
        page_ = (b.repo / "page.md").read_text() + page.replace("word", more)
        step(f"round {n}, longer again", page_, [{**big[0], "what": more}], "moving" if n == 2 else "growing")
    return b.end()


if __name__ == "__main__":
    main({"first": first, "contract": contract}, selftest)
