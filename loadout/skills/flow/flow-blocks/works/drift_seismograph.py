"""drift-seismograph's engine: is the work serving the goal, or has the method quietly eaten it? Read off the commits.

    anchor    gate: ANCHOR.json {"goal": one sentence about the outcome, "object": [globs of the files that ARE the outcome]},
              written before the record is looked at; every glob matches files that exist, and not every file
    record    each of the last `commits` commits is OBJECT (half its files or more are the outcome), MIXED or META. SEISMO.json
              and seismograph.svg: the share of object work in every window of 20, the longest run of META, each alarm
              (three META in a row, or under one object commit to four meta in a window), and the days. Shares go by date;
              a run goes along a branch (--topo-order): by date, branches that ran side by side are shuffled into runs nobody
              worked, and real ones are hidden
    reading   gate: READING.md: every number in it is in the record (days and times are read as dates), the ANCHOR is still
              the one recorded, it says of the longest run that it was `deliberate` or `drift`, one of the two, and it ends in one object-level act: `next: ... | first: <command or file>`

From Max's goal-drift detector: drift is never decided, it accretes; the only cure is to make it visible.
"""

from __future__ import annotations

import os
import json
import re
import subprocess
from fnmatch import fnmatch

from workkit import Bench, Job, broken, done, known_files, git, main

WINDOW = 20


def anchor(job: Job) -> None:
    said = job.load("ANCHOR.json")
    goal, globs, files = str(said.get("goal", "")), said.get("object") or [], known_files(job.repo)
    hit = {g: sum(fnmatch(f, g) for f in files) for g in globs}
    share = sum(any(fnmatch(f, g) for g in globs) for f in files) / (len(files) or 1)
    bad = [f"the goal has {len(goal.split())} words: one sentence, the outcome itself"] * (not 5 <= len(goal.split()) <= 40)
    bad += ["that is a method, not an outcome: " + goal] * bool(re.match(r"(?i)(build|improve|make|create|have) (a |the |our )?(better )?(process|method|protocol|harness|workflow|system for)", goal))
    bad += ["no object globs"] * (not globs) + [f"{g} matches no file" for g, n in hit.items() if not n]
    bad += [f"{share:.0%} of all files count as the outcome: then nothing can be drift"] * (share > 0.9)
    done("refused" if bad else "done", *bad, f"goal: {goal} ({share:.0%} of the files are the outcome)")


def kind(names: list[str], globs: list[str]) -> str:
    mine = sum(any(fnmatch(n, g) for g in globs) for n in names)
    return "META" if not mine else "OBJECT" if 2 * mine >= len(names) else "MIXED"


def along(job: Job, rows: list, place: dict) -> list[list]:
    """The runs of META, each commit the parent of the next: branches are never joined end to end."""
    ends, inner = {}, set()                        # commit -> the longest run of META that ends on it
    for line in git(job.repo, "log", "--topo-order", "--reverse", "--format=%h %p").splitlines():
        sha, *parents = line.split()
        before = ends.get(parents[0], ()) if len(parents) == 1 else ()       # a merge brings in other work: a run ends there
        mine = place.get(sha)
        if mine is None:
            ends[sha] = before if len(parents) == 1 else ()
        elif rows[mine][2] == "META":
            ends[sha] = (*before, mine)
            inner |= set(before)
        else:
            ends[sha] = ()
    return [[rows[at] for at in run] for run in {r for r in ends.values() if r and r[-1] not in inner}]


def record(job: Job) -> None:
    said, rows, most = job.load("ANCHOR.json"), [], f"-{job.var('commits', 400)}"
    text = git(job.repo, "log", "--no-merges", most, "--name-only", "--format=%x01%h%x02%cs%x02%s")
    for chunk in text.split("\x01")[1:]:
        head, *names = [x for x in chunk.splitlines() if x]
        sha, day, subject = head.split("\x02", 2)
        rows += [(sha, subject, kind(names, said["object"]), day)] * bool(names)
    rows.reverse()
    if len(rows) < WINDOW:
        broken(f"{len(rows)} commits: {WINDOW} at least")
    kinds, place = [k for _, _, k, _ in rows], {row[0]: at for at, row in enumerate(rows)}
    runs = along(job, rows, place)
    share = [round(sum(k != "META" for k in kinds[i:i + WINDOW]) / WINDOW, 2) for i in range(len(kinds) - WINDOW + 1)]
    longest = max(runs, key=len, default=[])
    length, days, ran = len(longest), sorted(day for *_, day in rows), sorted(day for *_, day in longest)
    tally = {k: kinds.count(k) for k in ("OBJECT", "MIXED", "META")}
    seen = {"anchor": said, "commits": len(rows), "days": [days[0], days[-1]], **tally, "ratio": round((tally["OBJECT"] + tally["MIXED"] / 2) / max(1, tally["META"] + tally["MIXED"] / 2), 2),
            "alarms": sum(len(run) >= 3 for run in runs), "low_windows": sum(s < 0.2 for s in share), "windows": len(share),
            "longest": {"commits": length, "from": longest[0][0] if longest else "", "to": longest[-1][0] if longest else "",
                        "days": ran[:1] + ran[-1:], "subjects": [row[1] for row in longest][:12]},
            "now": share[-1], "best": max(share), "worst": min(share)}
    job.save("SEISMO.json", seen)
    job.save("seismograph.svg", draw(kinds, share, {place[row[0]] for row in longest}))
    done("done", *[f"  {s}" for s in seen["longest"]["subjects"]],
         f"{seen['commits']} commits: {tally['OBJECT']} object, {tally['MIXED']} mixed, {tally['META']} meta; longest run of meta {length} "
         f"({seen['longest']['from']} to {seen['longest']['to']}, {' to '.join(dict.fromkeys(seen['longest']['days']))}); "
         f"all from {days[0]} to {days[-1]}; {seen['alarms']} alarms; object share now {share[-1]:.0%}, worst {min(share):.0%}")


def draw(kinds: list[str], share: list[float], ran: set[int]) -> str:
    wide, step = 960, 960 / len(kinds)
    ink = {"OBJECT": "#2a9d5c", "MIXED": "#d9a520", "META": "#b04a5a"}
    tall = {"OBJECT": 46, "MIXED": 28, "META": 14}
    bars = "".join(f'<rect x="{i * step:.1f}" y="{180 - tall[k]}" width="{max(step - 0.4, 0.6):.1f}" height="{tall[k]}" fill="{ink[k]}"/>' for i, k in enumerate(kinds))
    line = " ".join(f"{(i + WINDOW / 2) * step:.1f},{110 - 90 * s:.1f}" for i, s in enumerate(share))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {wide} 214" font-family="sans-serif" font-size="12">'
            f'<path d="{"".join(f"M{i * step:.1f} 14h{step:.1f}v168h-{step:.1f}z" for i in sorted(ran))}" fill="#b04a5a" opacity="0.15"/>'
            f'<line x1="0" y1="92" x2="{wide}" y2="92" stroke="#b04a5a" stroke-dasharray="4 4"/>{bars}'
            f'<polyline points="{line}" fill="none" stroke="#2f6fb0" stroke-width="2"/>'
            f'<text x="2" y="204" fill="#777">oldest</text><text x="{wide - 46}" y="204" fill="#777">newest</text>'
            f'<text x="{wide / 2 - 230:.0f}" y="204" fill="#777">bars: object (tall), mixed, meta (short); line: share of object work in {WINDOW} commits; shaded: longest run of meta</text></svg>\n')


def reading(job: Job) -> None:
    seen, text = job.load("SEISMO.json"), job.text("READING.md")
    flat = [v for v in [*seen.values(), *seen["longest"].values()] if isinstance(v, (int, float))]
    known = {f"{v:g}" for v in flat} | {f"{v * 100:.0f}" for v in flat if isinstance(v, float)} | {str(WINDOW), "3", "4"}
    known |= {f"{v * 100 / seen['commits']:.0f}" for v in (seen["OBJECT"], seen["MIXED"], seen["META"])}
    bare = re.sub(r"`[^`]*`|#\d+|\b[0-9a-f]{7,}\b|\d{4}-\d\d-\d\d|\b\d{1,2}:\d\d\b", " ", text)
    strange = [n for n in re.findall(r"(?<![\w.])\d+(?:\.\d+)?", bare) if n not in known]
    bad = [f"{n} is in no record" for n in dict.fromkeys(strange)]
    judged = set(re.findall(r"\b(deliberate|drift)\b", re.sub(r"\b(?:not|no|never|wasn't) (?:a )?(?:deliberate|drift)\b", " ", text.replace("`", ""))))
    bad += ["the ANCHOR was changed after the record was read: run it again"] * (seen.get("anchor", {}) != job.load("ANCHOR.json"))
    bad += ["it says of the longest run both `deliberate` and `drift`: pick one"] * (len(judged) == 2)
    bad += ["it never says whether the longest run was `deliberate` or `drift`"] * (not judged)
    bad += [f"it leaves out the longest run ({seen['longest']['commits']})"] * (not re.search(rf"(?<![\d.]){seen['longest']['commits']}(?![\d.])", bare))
    bad += [f"it leaves out {seen[k]}, the {k} commits" for k in ("OBJECT", "META") if not re.search(rf"(?<![\d.]){seen[k]}(?![\d.])", bare)]
    bad += ["it does not end in `next: ... | first: ...`"] * (not re.search(r"^next:.+\|\s*first:\s*\S+", text, re.M))
    kept = not bad and not (job.repo / ".claude" / "flow" / "anchor.json").exists()
    if kept:       # goal.drift reads it after each commit, where it is installed
        (job.repo / ".claude" / "flow").mkdir(parents=True, exist_ok=True)
        (job.repo / ".claude" / "flow" / "anchor.json").write_text(json.dumps(job.load("ANCHOR.json"), indent=1) + "\n", encoding="utf-8")
    done("refused" if bad else "done", *bad, "every number is in the record" + "; new file .claude/flow/anchor.json: goal.drift reads it after each commit, delete it if that is not wanted" * kept if not bad else "; ".join(bad)[:280])


def selftest() -> int:
    b = Bench("drift_seismograph", {"src/app.py": "0\n", "docs/a.md": "0\n", "tools/x.py": "0\n"}, {"commits": "100"})
    for n in range(40):
        b.write({"src/app.py": f"{n}\n"} if n < 15 or n > 33 else {"docs/a.md": f"{n}\n"})
        b.commit(f"step {n}")
    b.job.save("ANCHOR.json", {"goal": "Build a better process", "object": ["*"]})
    said = b.expect("a method for a goal, everything for an outcome", anchor, "refused", "not an outcome")
    b.check("a glob that takes every file got by", "nothing can be drift" in said)
    b.job.save("ANCHOR.json", {"goal": "The app answers a person's question in one second", "object": ["src/*", "lib/*"]})
    b.expect("a glob that matches nothing", anchor, "refused", "lib/* matches no file")
    b.job.save("ANCHOR.json", {"goal": "The app answers a person's question in one second", "object": ["src/*"]})
    b.expect("an outcome", anchor, "done")
    b.expect("a history with 19 meta in a row", record, "done", "longest run of meta 19")
    b.check("the picture is not drawn", b.job.text("seismograph.svg").count("<rect") == b.job.load("SEISMO.json")["commits"])
    b.job.save("READING.md", "The longest run was 19 commits, about 73% docs.\n")
    said = b.expect("a number nobody measured", reading, "refused", "73 is in no record")
    b.check("no verdict and no next act got by", "never says" in said and "does not end in" in said)
    b.job.save("READING.md", "The longest run was 19 commits of pure work on the goal, deliberate.\nnext: x | first: y\n")
    b.expect("a reading that leaves the bad news out", reading, "refused", "leaves out 20, the OBJECT")
    b.job.save("READING.md", "The longest run was 19 commits, deliberate or drift.\nnext: x | first: y\n")
    b.expect("a verdict that is both", reading, "refused", "pick one")
    b.job.save("READING.md", "On 2026-12-19 at 06:57 the longest run was 19 commits, and it was drift: 20 object, 19 meta.\nnext: answer in a second | first: src/app.py\n")
    b.expect("an honest reading", reading, "done")
    b.job.save("ANCHOR.json", {"goal": "The docs answer a person's question in one second", "object": ["docs/*"]})
    b.expect("an anchor moved after the record", reading, "refused", "ANCHOR was changed")
    b.job.save("ANCHOR.json", {"goal": "The app answers a person's question in one second", "object": ["src/*"]})
    home = git(b.repo, "branch", "--show-current").strip()
    for n in range(24):                           # two branches at work side by side: 24 meta on one, 24 object on the other
        for side, name in (("notes", "docs/a.md"), ("app", "src/app.py")):
            git(b.repo, "checkout", "-q", *(["-b", side, home] if not n else [side]))
            b.write({name: f"{side} {n}\n"})
            git(b.repo, "add", "-A")
            subprocess.run(["git", "-c", "user.name=w", "-c", "user.email=w@example.com", "commit", "-qm", f"{side} {n}", "--no-gpg-sign"], cwd=b.repo, check=True,
                           env={**{k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, "GIT_COMMITTER_DATE": f"2099-01-01T{n:02d}:{'00' if side == 'app' else '30'}:00Z"})
    git(b.repo, "-c", "user.name=w", "-c", "user.email=w@example.com", "merge", "-q", "-s", "ours", "-m", "both", "--no-gpg-sign", "notes")
    said = b.expect("two branches side by side", record, "done")
    b.check("branches are joined end to end into a run nobody worked: " + said[-300:], b.job.load("SEISMO.json")["alarms"] == 2)
    b.check("a branch's run is cut up by the branch beside it: " + said[-300:], b.job.load("SEISMO.json")["longest"]["commits"] == 24)
    return b.end()


if __name__ == "__main__":
    main({"anchor": anchor, "record": record, "reading": reading}, selftest)
