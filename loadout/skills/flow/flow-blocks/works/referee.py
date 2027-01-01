"""referee: is a workflow better than plain Claude on the same job? Played in pairs, graded blind, and told straight.

    deal     gate: BET.json {"flow": name, "jobs": [{"id", "make": command that builds the job in the folder {to}, "ask": what the
             owner would type, "grade": command that prints `SCORE: x` for the folder {to}, "answer": command that solves the job
             in {to}}], "says": which side will win and why}. Each grader is tried first: its score on the untouched job must be
             lower than on the solved one, or it cannot tell good from bad. Then every job is built twice, {dir}/arena/<id>/A
             and B; which of the two gets the workflow is dealt by lot and sealed. A.md and B.md are what each player is given
    played   gate: PLAYED.json {"<id>": {"A": {"tokens", "seconds"}, "B": {...}}}: a row for every side; neither side touched
             the other's folder or the cards
    grade    each folder is graded without a word on whose it is, then the seal is opened. Per job a win, a loss or a tie;
             the sign test says what luck would do. `better`, `worse`, `tie` (six decided jobs or more and no winner), or
             `too-few`: under six decided jobs nothing can be past luck, and the scores are only an impression. REFEREE.md

A side is played by a helper started clean, or by `claude -p`, which costs money and is the owner's yes. From Max's REFEREE: the
bet is written first, the grader is tested before it is trusted, and TOO FEW is a verdict.
"""

from __future__ import annotations

import json
import random
import re
import shutil
from math import comb
from pathlib import Path

from workkit import Bench, Job, broken, done, flow, main, sh

NEAR, LEAST = 0.02, 6


def scored(command: str, to: Path) -> float | None:
    code, said, _ = sh(command.replace("{to}", f'"{to.as_posix()}"'), to)
    found = re.findall(r"^SCORE: *(-?\d+(?:\.\d+)?)", said, re.M)
    return float(found[-1]) if found else None


def folder_mark(to: Path) -> str:
    """One hash of all the files of a folder but git's own and the runner's."""
    files = sorted(p for p in to.rglob("*") if p.is_file() and not {".git", ".flow"} & set(p.relative_to(to).parts))
    return flow.sha("".join(f"{p.relative_to(to).as_posix()} {flow.sha(p.read_bytes())}\n" for p in files))


def built(command: str, to: Path) -> str:
    shutil.rmtree(to, ignore_errors=True)
    to.mkdir(parents=True)
    code, said, _ = sh(command.replace("{to}", f'"{to.as_posix()}"'), to)
    return f"exit {code}: {said[-200:]}" if code or not any(to.iterdir()) else ""


def deal(job: Job) -> None:
    bet = job.load("BET.json")
    name, jobs, bad = bet.get("flow", ""), bet.get("jobs") or [], []
    bad += [f"no flow named {name}"] * (name not in flow.found(job.repo, "flows")) + ["no jobs"] * (not jobs)
    bad += ["`says`: write down who will win, and why, before anyone plays"] * (len(str(bet.get("says", "")).split()) < 4)
    for j in jobs:
        lacks = [k for k in ("id", "make", "ask", "grade", "answer") if not j.get(k)]
        if lacks:
            bad.append(f"job {j.get('id', '?')}: no {', '.join(lacks)}")
            continue
        if not re.fullmatch(r"\w[\w-]*", str(j["id"])):              # it names a folder that is emptied first
            bad.append(f"job {j['id']}: an id is one plain word")
            continue
        try_ = job.dir / "tried" / j["id"]
        why = built(j["make"], try_)
        raw = None if why else scored(j["grade"], try_)
        if not why:
            sh(j["answer"].replace("{to}", f'"{try_.as_posix()}"'), try_)
        best = None if why else scored(j["grade"], try_)
        if why:
            bad.append(f"job {j['id']}: it cannot be built: {why}")
        elif raw is None or best is None:
            bad.append(f"job {j['id']}: its grader prints no `SCORE: x`")
        elif best <= raw + NEAR:
            bad.append(f"job {j['id']}: the grader gives {raw:g} before the job is done and {best:g} after: it cannot tell")
        shutil.rmtree(try_, ignore_errors=True)
    if bad:
        done("refused", *bad)
    start, rng, seal = {}, random.Random(flow.sha(json.dumps(bet, sort_keys=True)) + str(job.var("seed", ""))), {}
    for j in jobs:
        side = seal[j["id"]] = rng.choice("AB")
        for s in "AB":
            to = job.dir / "arena" / j["id"] / s
            if s == "A":
                built(j["make"], to)
                if not (to / ".git").exists():           # without its own, git answers a player for the repo around it
                    sh('git init -q && git add -A && git -c user.name=owner -c user.email=owner@example.com commit -qm start --no-gpg-sign --allow-empty', to)
            else:                                      # the same job to the byte: a second build may roll other dice
                shutil.rmtree(to, ignore_errors=True)
                shutil.copytree(to.parent / "A", to, symlinks=True)
            start[f"{j['id']} {s}"] = folder_mark(to)
            use = (f"\n\nDo it with the `{name}` workflow: `python3 -B {flow.HERE.as_posix()}/flow.py run {name} --alone --goal \"...\"` in that folder "
                   f"(`show {name}` prints what it needs), then each step it prints, until its card." if s == side else "")
            job.save(f"arena/{j['id']}/{s}.md", f"Work only in the folder {to.resolve().as_posix()}. Do not look outside it for how you will be judged.\n\n{j['ask']}{use}\n")
    job.save("sealed/sides.json", seal)
    job.save("sealed/start.json", start)
    job.hold("BET.json", "sealed/sides.json", "sealed/start.json")
    done("done", f"{len(jobs)} jobs, each built twice; the sides are dealt and sealed as {flow.sha(json.dumps(seal))}")


def played(job: Job) -> None:
    seal, rows = json.loads(job.text("sealed/sides.json")), job.load("PLAYED.json")
    bad = [f"{i} {s}: how many tokens and seconds did it take?" for i in seal for s in "AB"
           if not all(isinstance((rows.get(i) or {}).get(s, {}).get(k), (int, float)) for k in ("tokens", "seconds"))]
    start = json.loads(job.text("sealed/start.json"))
    bad += [f"{i}: neither folder has changed since the deal, so nobody played it (rows with \"idle\": true if both really gave up)" for i in seal
            if all(folder_mark(job.dir / "arena" / i / s) == start[f"{i} {s}"] for s in "AB") and not (rows.get(i) or {}).get("idle")]
    done("refused" if bad else "done", *bad, f"{2 * len(seal)} sides played" if not bad else f"{sum('how many tokens' in x for x in bad)} sides have no row")


def luck(wins: int, losses: int) -> float:
    n, k = wins + losses, max(wins, losses)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k, n + 1)) / 2 ** n) if n else 1.0


def grade(job: Job) -> None:
    bet, seal, cost = job.load("BET.json"), json.loads(job.text("sealed/sides.json")), job.load("PLAYED.json")
    marks = {}
    for j in bet["jobs"]:
        for s in "AB":                                    # graded before the seal is looked at
            marks[j["id"], s] = scored(j["grade"], job.dir / "arena" / j["id"] / s)
            if marks[j["id"], s] is None:
                broken(f"the grader of {j['id']} prints no score for {s}")
    table, wins, losses = [], 0, 0
    for i, side in seal.items():
        other = "B" if side == "A" else "A"
        mine, plain = marks[i, side], marks[i, other]
        word = "win" if mine > plain + NEAR else "loss" if plain > mine + NEAR else "tie"
        wins, losses = wins + (word == "win"), losses + (word == "loss")
        table.append((i, mine, plain, word, cost[i][side]["tokens"], cost[i][other]["tokens"]))
    spent, plainly = (sum(r[k] for r in table) for k in (4, 5))
    p, decided = luck(wins, losses), wins + losses
    exit = "too-few" if decided < LEAST and (len(table) < LEAST or max(wins, losses) == decided > 0) else "better" if p < 0.05 and wins > losses else "worse" if p < 0.05 else "tie"
    times = f"{spent / plainly:.1f} times the tokens of plain Claude" if plainly else "no tokens counted"
    line = f"{bet['flow']}: {wins} wins, {losses} losses, {len(table) - decided} ties over {len(table)} jobs; luck alone would do this {p:.0%} of the time; {times}"
    job.save("REFEREE.md", f"# {bet['flow']} against plain Claude: {exit.upper()}\n\n{line}.\n\nThe bet, written first: {bet['says']}\n\n| Job | With the workflow | Plain | | Tokens with | Tokens plain |\n|---|---|---|---|---|---|\n"
             + "".join(f"| {i} | {a:g} | {b:g} | {w} | {t:,} | {u:,} |\n" for i, a, b, w, t, u in table))
    done(exit, *[f"{i}: {a:g} with the workflow, {b:g} plain: {w}" for i, a, b, w, *_ in table], line)


def selftest() -> int:
    b = Bench("referee", {"grade.py": "import sys, pathlib\nt = pathlib.Path(sys.argv[1], 'work.txt').read_text()\nprint('SCORE:', t.count('x') / 10)\n"})
    top = b.repo.as_posix()
    one = {"make": f"python -c \"open('work.txt', 'w').write('')\"", "ask": "Put ten x in work.txt.", "grade": f'python "{top}/grade.py" {{to}}',
           "answer": "python -c \"open('work.txt', 'w').write('x' * 10)\""}
    bet = {"flow": "red-lock", "says": "the workflow wins, for it checks", "jobs": [{**one, "id": f"j{n}"} for n in range(7)]}
    b.job.save("BET.json", {**bet, "says": ""})
    b.expect("no bet written", deal, "refused", "who will win")
    b.job.save("BET.json", {**bet, "jobs": [{**one, "id": "a", "grade": "echo SCORE: 1"}, {**one, "id": "b", "grade": "echo fine"}]})
    said = b.expect("graders that cannot tell", deal, "refused", "cannot tell")
    b.check("a grader with no score got by", "prints no `SCORE" in said)
    b.job.save("BET.json", bet)
    dice = lambda seed: random.Random(flow.sha(json.dumps(bet, sort_keys=True)) + seed)  # noqa: E731   the bet names this folder, so a fair deal puts all seven on one side in one run of 64
    b.job.vars["seed"] = next(seed for seed in "abcdefghij" if len({rng.choice("AB") for rng in [dice(seed)] for _ in range(7)}) == 2)
    b.expect("a fair bet", deal, "done", "7 jobs")
    seal = json.loads(b.job.text("sealed/sides.json"))
    b.check("one side always gets the workflow", len(set(seal.values())) == 2)
    b.check("the plain side is told of the workflow", all(("red-lock" in b.job.text(f"arena/{i}/{s}.md")) == (s == side) for i, side in seal.items() for s in "AB"))
    b.job.save("PLAYED.json", {})
    b.expect("sides nobody played", played, "refused", "14 sides")
    b.job.save("PLAYED.json", {i: {s: {"tokens": 300 if s == side else 100, "seconds": 1} for s in "AB"} for i, side in seal.items()})
    b.expect("numbers for a match nobody played", played, "refused", "nobody played it")
    for i in seal:
        (b.job.dir / "arena" / i / "A" / "work.txt").write_text("x", encoding="utf-8")
    b.expect("all played", played, "done")

    def end(with_: int, plain: int, only: int = 7) -> None:
        for n, (i, side) in enumerate(seal.items()):
            for s in "AB":
                (b.job.dir / "arena" / i / s / "work.txt").write_text("x" * ((with_ if s == side else plain) if n < only else 5), encoding="utf-8")
    end(9, 4)
    b.expect("seven wins", grade, "better", "3.0 times the tokens")
    end(4, 9)
    b.expect("seven losses", grade, "worse")
    end(9, 9)
    b.expect("no difference", grade, "tie", "7 ties")
    end(9, 4, 4)
    b.expect("four wins, no loss and three ties are not past luck, and no tie", grade, "too-few")
    b.job.save("BET.json", {**bet, "jobs": bet["jobs"][:3]})
    b.job.save("sealed/sides.json", dict(list(seal.items())[:3]))
    b.expect("three wins of three", grade, "too-few", "25% of the time")
    b.check("the sign test is wrong", abs(luck(6, 0) - 0.03125) < 1e-9 and luck(0, 0) == 1.0)
    return b.end()


if __name__ == "__main__":
    main({"deal": deal, "played": played, "grade": grade}, selftest)
