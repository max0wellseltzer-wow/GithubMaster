"""twin-tide's engine (any two repos): the same file lives in both and the tide has moved one of them. Which way does it run?

    tide     --set other=<folder>: every file here (--set under=<folder> to narrow) that has a twin there (same name, at least
             `alike` of its lines) is SAME, AHEAD (there is an older version of ours: its bytes are in our history), BEHIND
             (ours is an older version of theirs) or FORKED (both moved). TWINS.json, with what each side alone has
    rule     gate: RULING.json, a row for every pair that is not SAME: {"here", "take": "ours" | "theirs" | "merged" | "leave",
             "why"}. A merge fitted to one side alone has "only": "here" or "there". Taking an older side over a newer one needs "over_newer": why. `leave` needs "line": text only one side has
    cross    each ruling is tried in copies of both repos: the file is put where the ruling says (`merged` reads
             {dir}/merged/<here>), and it still parses and passes its own --selftest there. `crosses`: patches in {dir}/out/;
             nothing is written to either repo
"""

from __future__ import annotations

import ast
import difflib
import json
import re
import shutil
from pathlib import Path

from workkit import Bench, Job, broken, copy_of, done, known_files, git, main, sh, tail

TEXT = (".py", ".js", ".ts", ".md", ".txt", ".json", ".toml", ".sh", ".ps1", ".tsv", ".yml")

PATHS = re.compile(r"(?<![\w./])(?<!\w-)(?:[\w.][\w.-]*/)+[\w-]+\.\w{1,5}\b")          # a file named by its path in the repo


ROOTS = re.compile(r"\.parent\b|\.parents\[|os\.pardir|dirname\(")


def trimmed_lines(path: Path) -> list[str]:
    return [x.rstrip() for x in path.read_text(encoding="utf-8", errors="replace").splitlines()]


def past(repo: Path, name: str) -> set[str]:
    """Every blob a file of this name has ever been, in any folder (a moved file keeps its past), in this clone's history."""
    text = git(repo, "log", "--all", "--format=", "--raw", "--no-abbrev", "--no-renames", "--", f":(glob)**/{Path(name).name}")
    return {b for row in text.splitlines() if row.startswith(":") for b in row.split()[2:4]}


def blob(repo: Path, name: str) -> str:
    return git(repo, "hash-object", name).strip()


def other_of(job: Job) -> Path:
    there = Path(job.var("other"))
    if not (there / ".git").exists():
        broken(f"{there} is not a git clone")
    return there


def lacks(repo: Path, here: str, there: Path, name: str) -> list[list[str]]:
    """[side, file]: a file beside one copy that its text names, the other copy's does not, and the other side has not got."""
    a, b = (repo / here).parent, (there / name).parent
    ours, theirs = ((p.read_text(encoding="utf-8", errors="replace")) for p in (repo / here, there / name))
    out = []
    for side, home, away, text, other in (("here", b, a, theirs, ours), ("there", a, b, ours, theirs)):
        out += [[side, p.name] for p in sorted(home.iterdir()) if p.is_file() and p.suffix in TEXT and not (away / p.name).exists()
                and p.name in text and p.name not in other]
    return out


def tide(job: Job) -> None:
    there, under, alike = other_of(job), job.vars.get("under", ""), job.var("alike", 0.6)
    names = {}
    for name in known_files(there):
        names.setdefault(Path(name).name, []).append(name)
    common = {"README.md", "CLAUDE.md", "__init__.py", "LICENSE", ".gitignore", "SOURCE.txt", "settings.json", "SKILL.md"}
    rows, same, taken, far = [], 0, set(), []
    shallow = [r for r in (job.repo, there) if git(r, "rev-parse", "--is-shallow-repository").strip() == "true"]
    for here in known_files(job.repo):
        if not here.startswith(under) or not here.endswith(TEXT) or (job.repo / here).stat().st_size < 400:
            continue
        mine, best, all_ = None, (0.0, False, ""), []
        for name in names.get(Path(here).name, []):
            if Path(here).name in common and Path(here).parent.name != Path(name).parent.name:
                continue
            mine = mine if mine is not None else trimmed_lines(job.repo / here)
            match = difflib.SequenceMatcher(None, mine, trimmed_lines(there / name), autojunk=False)
            ratio = match.quick_ratio()
            if ratio >= alike and ratio >= best[0]:
                best = max(best, (match.ratio() if len(mine) < 1500 else ratio, name not in taken, name), key=lambda x: x[:2])   # of two equal copies, the one nobody has yet
            all_ += [name] * (ratio >= alike)
        if best[0] < alike:
            far += [here] * (names.get(Path(here).name) == [here] or here in names.get(Path(here).name, []))
            continue
        best = (best[0], best[2])
        taken.add(best[1])
        theirs = trimmed_lines(there / best[1])
        if mine == theirs:
            same += 1
            continue
        a, b = blob(job.repo, here), blob(there, best[1])
        state = "AHEAD" if b in past(job.repo, here) else "BEHIND" if a in past(there, best[1]) else "FORKED"
        change = [x for x in difflib.ndiff(theirs, mine) if x[:1] in "+-"]
        when = [git(r, "log", "-1", "--format=%cs", "--", n).strip() for r, n in ((job.repo, here), (there, best[1]))]
        rows.append({"here": here, "there": best[1], "state": state, "alike": round(best[0], 3), "only_ours": sum(x[0] == "+" for x in change),
                     "only_theirs": sum(x[0] == "-" for x in change), "ours_moved": when[0], "theirs_moved": when[1],
                     "others": [n for n in all_ if n != best[1]], "lacks": lacks(job.repo, here, there, best[1])})
    rows.sort(key=lambda r: (r["state"] != "FORKED", r["here"]))
    job.save("TWINS.json", rows)
    lone = sorted({n for r in rows for n in r["others"]} - taken)
    job.hold("TWINS.json")
    if not rows and (far or not same):
        broken(f"no pair to judge, and that is not level: {len(far)} files have the same path there and under alike={alike} of the same lines"
               + f" ({', '.join(far[:6])}): --set alike=0.2" * bool(far))
    done("done" if rows else "level", *[f"{r['state']:<7} {r['here']} = {r['there']}: {r['only_ours']} lines only ours, {r['only_theirs']} only theirs "
         f"(moved {r['ours_moved']} / {r['theirs_moved']})" + "".join(f"; {side} lacks {n}, which the other side's copy names" for side, n in r["lacks"]) for r in rows[:40]],
         *[f"{r.name} is a shallow clone: its past is cut off, so FORKED may only mean older (git fetch --unshallow)" for r in shallow],
         *[f"same path there, too different to pair (alike={alike}): {', '.join(far[:6])}"] * bool(far),
         *[f"more copies there, in no pair: {', '.join(lone[:6])}"] * bool(lone), f"{same + len(rows)} twins: {same} the same, "
         + ", ".join(f"{sum(r['state'] == s for r in rows)} {s.lower()}" for s in ("AHEAD", "BEHIND", "FORKED")))


def rule(job: Job) -> None:
    twins, rows = {t["here"]: t for t in job.load("TWINS.json")}, job.rows("RULING.json", "here", "take", "why")
    said = {r["here"]: r for r in rows}
    bad = [f"no ruling for {h}" for h in twins if h not in said] + [f"{h} is no twin" for h in said if h not in twins]
    for name, r in said.items():
        t = twins.get(name)
        if not t:
            continue
        bad += [f"{name}: take is ours, theirs, merged or leave"] * (r["take"] not in ("ours", "theirs", "merged", "leave"))
        older = (t["state"] == "AHEAD" and r["take"] == "theirs") or (t["state"] == "BEHIND" and r["take"] == "ours")
        bad += [f"{name} is {t['state']} and the older side is taken: `over_newer` must say why"] * (older and not r.get("over_newer"))
        bad += [f"{name} forked: taking `{r['take']}` drops {t['only_theirs' if r['take'] == 'ours' else 'only_ours']} lines; `drops` must say what they were"] * (
            t["state"] == "FORKED" and r["take"] in ("ours", "theirs") and not r.get("drops"))
        if r["take"] == "merged" and (job.dir / "merged" / name).is_file() and not r.get("drops"):
            now, gone = set(trimmed_lines(job.dir / "merged" / name)), []
            for side, theirs in ((trimmed_lines(job.repo / name), trimmed_lines(other_of(job) / t["there"])), (trimmed_lines(other_of(job) / t["there"]), trimmed_lines(job.repo / name))):
                gone.append([x for x in side if x.strip() and x not in theirs and x not in now])
            for who, side, lost in zip(("ours", "theirs"), ("here", "there"), gone):
                if lost and r.get("only") in (None, side):
                    bad.append(f"{name}: the merge leaves out {len(lost)} lines only {who} had, as `{lost[0].strip()[:60]}`; `drops` must say why")
        if r["take"] == "leave":
            sides = [(top / n).read_text(encoding="utf-8", errors="replace") for top, n in ((job.repo, name), (other_of(job), t["there"]))]
            line = str(r.get("line", "")).strip()
            bad += [f"{name} is left as it is: `line` must be the text, in one side and not the other, that shows it is on purpose"] * (
                not line or sum(line in side for side in sides) != 1)
    done("refused" if bad else "done", f"{len(rows)} rulings for {len(twins)} pairs", *bad)


def sound(top: Path, name: str) -> str:
    text = (top / name).read_text(encoding="utf-8", errors="replace")
    if name.endswith(".py"):
        try:
            ast.parse(text)
        except SyntaxError as why:
            return f"does not parse: {why}"
        if "--selftest" in text:
            code, said, _ = sh(f'python -B "{name}" --selftest', top, 180)
            return f"its own selftest fails there: {tail(said, 2)[:220]}" if code else ""
    elif name.endswith(".json"):
        try:
            json.loads(text)
        except ValueError as why:
            return f"is not JSON: {why}"
    return ""


def as_patch(name: str, was: bytes, now: bytes) -> str:
    """A patch `git apply` takes: a new file, and a last line with no newline, said as git says them."""
    a, b = (x.decode("utf-8", "replace").splitlines(True) for x in (was, now))
    rows = difflib.unified_diff(a, b, f"a/{name}" if was else "/dev/null", f"b/{name}")
    return "".join(x if x.endswith("\n") else x + "\n\\ No newline at end of file\n" for x in rows)


def cross(job: Job) -> None:
    there, twins = other_of(job), {t["here"]: t for t in job.load("TWINS.json")}
    bad, old, moves = [], [], {}
    shutil.rmtree(job.dir / "out" / "here", ignore_errors=True)        # a patch of an earlier round is no ruling of this one
    shutil.rmtree(job.dir / "out" / "there", ignore_errors=True)
    with copy_of(job.repo) as ours, copy_of(there) as theirs:
        def move(side: Path, name: str, data: bytes, why: str) -> None:
            held = moves.setdefault((side, name), (data, why))
            bad.extend([f"{'here' if side is ours else 'there'}, {name}: {held[1]} and {why} each write it, and not the same"] * (held[0] != data))
        for r in job.rows("RULING.json", "here", "take"):
            t = twins.get(r["here"]) or broken(f"{r['here']} is no twin")
            if r["take"] == "leave":
                continue
            merged = job.dir / "merged" / r["here"]
            if r["take"] == "merged" and not merged.is_file():
                broken(f"merged/{r['here']} is not written")
            data = merged.read_bytes() if r["take"] == "merged" else (job.repo / r["here"]).read_bytes() if r["take"] == "ours" else (there / t["there"]).read_bytes()
            for side, name, on in ((ours, t["here"], r["take"] != "ours" and r.get("only") != "there"), (theirs, t["there"], r["take"] != "theirs" and r.get("only") != "here")):
                if on:
                    move(side, name, data, r["here"])
            for label, lone in t.get("lacks", []):              # the file the newer copy names comes along
                home, side, at = ((there / t["there"]).parent, ours, t["here"]) if label == "here" else ((job.repo / t["here"]).parent, theirs, t["there"])
                if r["take"] == "merged" or (r["take"] == "theirs") == (label == "here"):
                    move(side, (Path(at).parent / lone).as_posix(), (home / lone).read_bytes(), f"{r['here']}'s {lone}")
        was = {k: (k[0] / k[1]).read_bytes() if (k[0] / k[1]).is_file() else b"" for k in moves}
        red = {k: sound(*k) for k in moves if was[k]}
        for (side, name), (data, _) in moves.items():     # all of them first: twins that import each other cross together
            (side / name).write_bytes(data)
            if was[side, name] == data:                   # an empty patch makes `git apply out/there/*` refuse them all
                continue
            job.save(f"out/{'here' if side is ours else 'there'}/{name.replace('/', '__').lstrip('.')}.patch", as_patch(name, was[side, name], data))
        for side, name in moves:
            why, label = sound(side, name), f"{'here' if side is ours else 'there'}, {name}"
            (old if red.get((side, name)) else bad).extend([f"{label} {why}"] * bool(why))
            home, now = there if side is ours else job.repo, (side / name).read_text(encoding="utf-8", errors="replace")
            before = was[side, name].decode("utf-8", "replace")
            lost = sorted({p for p in PATHS.findall(now) if p not in PATHS.findall(before) and (home / p).is_file() and not (side / p).exists()})
            mate = next((t["here"] if side is theirs else t["there"] for t in twins.values() if t["there" if side is theirs else "here"] == name), name)
            roots = [x.strip()[:80] for x in now.splitlines() if ROOTS.search(x) and x not in before.splitlines()] if name.endswith(".py") and mate.count("/") != name.count("/") else []
            why = next((r.get("paths") for r in job.load("RULING.json") if name in (r["here"], twins[r["here"]]["there"])), "")
            bad += [f"{label} would find its root by counting folders up, and it lies at another depth there: `{(roots or [''])[0]}`: write it for that repo in merged/ with `only`, or say in `paths` why that is right"] * bool(roots and not why)
            bad += [f"{label} would name {', '.join(lost[:3])}, which is not there: write it for that repo in merged/ with `only`: here or there, or say in `paths` why that is right"] * bool(lost and not why)
    done("sinks" if bad else "crosses", *bad, *[f"{x}: it did before the crossing too, so this run says nothing about it" for x in old], f"{len(moves)} files moved in copies, {len(bad)} do not hold; patches in {(job.dir / 'out').as_posix()}. Neither repo was written to"
         if moves else "every pair is left as it is: nothing crossed, and no patch")


def selftest() -> int:
    body = "".join(f"def f{i}(a):\n    return a + {i}\n\n\n" for i in range(20))
    tail_ = "if __name__ == '__main__':\n    assert f1(1) == 2, 'f1'  # --selftest\n"
    b = Bench("twin_tide", {"tool.py": body + tail_, "lib/old.py": body, "lib/fork.py": body, "level.py": body.replace("f", "g")})
    there = b.top / "there"
    sh(f'git clone -q "{b.repo.as_posix()}" "{there.as_posix()}"', b.top)
    b.job.vars["other"] = there.as_posix()
    b.expect("two clones just made", tide, "level", "4 the same")
    b.write({"tool.py": (body + tail_).replace("a + 5", "a + 50"), "lib/fork.py": body.replace("a + 2\n", "a + 20\n")})
    b.commit("ours")
    for name, text in {"lib/old.py": body.replace("a + 7", "a + 70"), "lib/fork.py": body.replace("a + 9", "a + 90")}.items():
        (there / name).write_text(text, encoding="utf-8", newline="\n")
    git(there, "-c", "user.name=x", "-c", "user.email=x@example.com", "commit", "-qam", "theirs", "--no-gpg-sign")
    said = b.expect("one ahead, one behind, one forked", tide, "done", "1 ahead, 1 behind, 1 forked")
    b.check("a pair is given the wrong tide", "AHEAD   tool.py" in said and "BEHIND  lib/old.py" in said and "FORKED  lib/fork.py" in said)
    rows = [{"here": "tool.py", "take": "theirs", "why": "x"}, {"here": "lib/old.py", "take": "theirs", "why": "newer"}, {"here": "lib/fork.py", "take": "ours", "why": "x"}]
    b.job.save("RULING.json", rows)
    said = b.expect("an older side taken, and a fork's lines dropped in silence", rule, "refused", "over_newer")
    b.check("a fork's other half got lost unsaid", "`drops` must say" in said)
    rows = [{**rows[0], "take": "ours"}, rows[1], {**rows[2], "take": "merged"}]
    b.job.save("RULING.json", rows)
    b.expect("a ruling for each", rule, "done")
    b.expect("the merge is not written", cross, "", "not written")
    b.job.save("merged/lib/fork.py", "def broken(:\n")
    b.expect("a merge that does not parse", cross, "sinks", "does not parse")
    b.job.save("merged/lib/fork.py", body.replace("a + 2\n", "a + 20\n").replace("a + 9", "a + 90"))
    b.expect("both halves kept", cross, "crosses", "4 files moved")
    b.job.save("merged/lib/fork.py", (b.repo / "lib/fork.py").read_text(encoding="utf-8"))
    b.expect("a merge that is only our half", rule, "refused", "lines only theirs had")
    b.job.save("merged/lib/fork.py", body.replace("a + 2\n", "a + 20\n").replace("a + 9", "a + 90"))
    b.job.vars["alike"] = "1.1"
    b.expect("files too different to pair", tide, "", "that is not level")
    b.job.vars["alike"] = "0.6"
    b.expect("the pairs again", tide, "done")
    b.check("the patches are not there to be seen", len([p for p in (b.job.dir / "out").rglob("*.patch") if p.stat().st_size and not p.name.startswith(".")]) == 4)
    b.job.save("RULING.json", [{"here": r["here"], "take": "leave", "why": "x"} for r in rows])
    b.expect("every pair left, with no line to show for it", rule, "refused", "`line` must be")
    b.expect("nothing moved is called a crossing", cross, "crosses", "nothing crossed")
    b.check("an older round's patches are still offered", not list((b.job.dir / "out").rglob("*.patch")))
    b.check("a repo was written to", "a + 50" not in (there / "tool.py").read_text() and "a + 90" not in (b.repo / "lib/fork.py").read_text())
    # the copy here was moved to another folder since; two copies here of one file there; and it names a file the other side lacks
    b.write({"new/tool2.py": (body + tail_).replace("a + 5", "a + 51"), "pack/tool2.py": (body + tail_).replace("a + 5", "a + 51")})
    (there / "far").mkdir()
    (there / "far" / "tool2.py").write_text(body + tail_, encoding="utf-8", newline="\n")
    (there / "far" / "helper.py").write_text("x = 1", encoding="utf-8", newline="\n")
    (there / "far" / "asks.py").write_text(body + "# needs helper.py\n", encoding="utf-8", newline="\n")
    b.write({"old/tool2.py": body + tail_, "new/asks.py": body})
    b.commit("before the move")
    (b.repo / "old/tool2.py").unlink()
    b.commit("moved")
    said = b.expect("a moved file, two copies, a file only they have", tide, "done", "here lacks helper.py")
    b.check("a moved file's past is lost", "AHEAD   new/tool2.py" in said and "AHEAD   pack/tool2.py" in said)
    b.job.save("RULING.json", [{"here": r["here"], "why": "x", **({"take": "ours"} if "tool2" in r["here"] else {"take": "theirs", "over_newer": "x", "drops": "x"})} for r in b.job.load("TWINS.json")])
    b.expect("both copies cross, the lacking file too", cross, "crosses")
    out = b.job.dir / "out"
    b.check("the second copy emptied the first one's patch", (out / "there/far__tool2.py.patch").stat().st_size > 0)
    b.check("the lacking file did not come along", any("+x = 1\n\\ No newline" in p.read_text(encoding="utf-8") for p in out.rglob("*helper.py.patch")))
    for path in (out / "here").iterdir():
        b.check(f"git does not take {path.name}", sh(f'git apply --check "{path.as_posix()}"', b.repo)[0] == 0)
    return b.end()


if __name__ == "__main__":
    main({"tide": tide, "rule": rule, "cross": cross}, selftest)
