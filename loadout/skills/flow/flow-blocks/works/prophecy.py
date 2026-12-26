"""prophecy's engine: say which files the next commits will touch, sealed before anyone looks, and be scored.

    hide      the repo's last `back` commits are hidden: PAST.md holds only what was known before them, and `files`
              candidates (the busiest, and some quiet ones). The rival forecast is the plain habit of each file: how often it
              changed in earlier stretches of the same length. --set back=0 forecasts the real future
    seal      gate: FORECAST.json {file: chance from 0 to 1} for every candidate; its hash goes in the log, the file is locked
    settle    Brier scores, forecast against habit against a coin: `beat`, `lost`, or no verdict yet (the future is not here: the run waits)
"""

from __future__ import annotations

import random
from collections import Counter

from workkit import Bench, Job, broken, done, flow, git, main, sh

MARGIN = 0.02       # habit shaved by a hair beats habit in half of all windows; a forecast has to do better than that


def commits(repo, since: str = "", most: int = 1200) -> list[tuple[str, str, list[str]]]:
    """(sha, subject, files), newest first, merges left out."""
    text = git(repo, "log", "--no-merges", f"-{most}", "--name-only", "--format=%x01%h%x02%s", *([since] if since else []))
    out = []
    for chunk in text.split("\x01")[1:]:
        head, *names = chunk.splitlines()
        out.append((*head.split("\x02", 1), [n for n in names if n]))
    return out


def hide(job: Job) -> None:
    back, span = job.var("back", 40), job.var("span", 40)
    every = commits(job.repo)
    past = every[back:]
    if len(past) < 3 * span:
        broken(f"{len(past)} commits before the hidden {back}: at least {3 * span} are needed to know a file's habit. This repo has {len(every)} in all: start again with, say, --set back={max(1, len(every) // 8)} --set span={max(1, len(every) // 8)}")
    cut = past[0][0]
    alive = set(git(job.repo, "ls-tree", "-r", "--name-only", cut).splitlines())
    stretches = [set(n for _, _, names in past[i:i + span] for n in names) for i in range(0, len(past) - span + 1, max(1, span // 4))]
    busy = [n for n, _ in Counter(n for _, _, names in past for n in names).most_common() if n in alive]
    want = job.var("files", 24)
    quiet = busy[want:]
    chosen = busy[:want * 3 // 4] + random.Random(job.var("seed", 1)).sample(quiet, min(len(quiet), want - want * 3 // 4))
    habit = {n: round((sum(n in s for s in stretches) + 0.5) / (len(stretches) + 1), 3) for n in chosen}
    job.save("sealed/habit.json", {"cut": git(job.repo, "rev-parse", cut).strip(), "back": back, "span": span, "habit": habit})
    job.save("PAST.md", "\n".join([f"# What was known at {cut}", "", f"Question: which of these files does at least one of the next {span} commits change?", "",
                                   *[f"- `{n}`" for n in sorted(chosen)], "", "## The commits before, newest first", "",
                                   *[f"{sha} {subject}  [{', '.join(names[:6])}{' ...' if len(names) > 6 else ''}]" for sha, subject, names in past[:120]]]) + "\n")
    done("done", f"{len(chosen)} files to call, {span} commits ahead of {cut}; {back} commits are hidden")


def seal(job: Job) -> None:
    calls, habit = job.load("FORECAST.json"), job.load("sealed/habit.json")["habit"]
    bad = [f"no call for {n}" for n in habit if n not in calls] + [f"{n} was not asked" for n in calls if n not in habit]
    bad += [f"{n}: {p!r} is not a chance from 0 to 1" for n, p in calls.items() if not isinstance(p, (int, float)) or not 0 <= p <= 1]
    if not bad and len({round(p, 2) for p in calls.values()}) < 3:
        bad.append("fewer than three different chances: that is not a forecast")
    if bad:
        done("refused", *bad)
    path = job.dir / "FORECAST.json"
    job.freeze([path.relative_to(job.repo).as_posix()] if path.is_relative_to(job.repo) else [])
    job.save("sealed/seal.txt", flow.sha(path.read_bytes()))
    job.hold("sealed/habit.json")
    done("done", f"{len(calls)} calls sealed as {flow.sha(path.read_bytes())}")


def settle(job: Job) -> None:
    calls, sealed = job.load("FORECAST.json"), job.load("sealed/habit.json")
    if flow.sha((job.dir / "FORECAST.json").read_bytes()) != job.text("sealed/seal.txt"):
        done("lost", "the forecast is not the one that was sealed")
    every = commits(job.repo)                                # the same walk hide() cut: `cut..HEAD` would also hold old work merged late
    at = next((i for i, (sha, _, _) in enumerate(every) if sealed["cut"].startswith(sha)), None)
    if at is None:
        broken(f"{sealed['cut'][:8]}, where the past ends, is not in the last {len(every)} commits")
    ahead = every[:at][::-1][:sealed["span"]]
    if len(ahead) < sealed["span"]:
        broken(f"waiting: {len(ahead)} of {sealed['span']} commits have come; `flow.py next --run {job.dir.name} --again` settles it when they have. It is sealed in .flow/, which git ignores: keep this checkout")
    touched = {n for _, _, names in ahead for n in names}
    score = {who: sum((p - (n in touched)) ** 2 for n, p in said.items()) / len(said)
             for who, said in (("forecast", calls), ("habit", sealed["habit"]), ("coin", dict.fromkeys(calls, 0.5)))}
    job.save("SCORE.json", {**score, "touched": sorted(touched & set(calls))})
    worst = sorted(calls, key=lambda n: -abs(calls[n] - (n in touched)))[:4]
    gain = min(score["habit"], score["coin"]) - score["forecast"]
    done("beat" if gain >= MARGIN else "lost", *[f"ahead by {gain:.3f}, under {MARGIN}: that is the habit said again"] * (0 < gain < MARGIN),
         *[f"furthest off: {n}: called {calls[n]:.2f}, {'changed' if n in touched else 'did not change'}" for n in worst],
         f"Brier (0 is perfect): forecast {score['forecast']:.3f}, habit {score['habit']:.3f}, coin {score['coin']:.3f}; "
         f"{len(touched & set(calls))} of {len(calls)} files changed")


def selftest() -> int:
    b = Bench("prophecy", {f"f{i}.py": "0\n" for i in range(10)}, {"back": "8", "span": "8", "files": "8"})
    for n in range(48):                                      # f0 always, f1 every other; from commit 40 f1 stops and f7 wakes
        b.write({"f0.py": f"{n}\n", **({"f1.py": f"{n}\n"} if n % 2 and n < 40 else {}), **({"f7.py": f"{n}\n"} if n >= 40 else {}), f"f{2 + n % 5}.py": f"{n}\n"})
        b.commit(f"step {n}")
    b.expect("a history with a turn in it", hide, "done", "8 commits are hidden")
    b.check("the hidden commits are in PAST.md", "step 40" not in b.job.text("PAST.md") and "step 39" in b.job.text("PAST.md"))
    files = list(b.job.load("sealed/habit.json")["habit"])
    b.job.save("FORECAST.json", dict.fromkeys(files[1:], 0.5))
    b.expect("a call left out", seal, "refused", "no call for")
    b.job.save("FORECAST.json", dict.fromkeys(files, 0.5))
    b.expect("a forecast that says nothing", seal, "refused", "not a forecast")
    b.check('no old branch was merged late', sh('git branch home && git checkout -q --orphan old && git rm -rqf . && echo x > f1.py && git add -A && git -c user.name=w -c user.email=w@example.com commit -qm old --no-gpg-sign && '
       'git checkout -q home && git -c user.name=w -c user.email=w@example.com merge -q -s ours --allow-unrelated-histories --no-gpg-sign -m late old', b.repo,
       env={"GIT_COMMITTER_DATE": "2001-01-01T00:00:00Z", "GIT_AUTHOR_DATE": "2001-01-01T00:00:00Z"})[0] == 0)
    know = {n: 0.02 if n == "f1.py" else 0.97 if n in ("f0.py", "f7.py") else 0.9 if n in ("f2.py", "f3.py", "f4.py", "f5.py", "f6.py") else 0.05 for n in files}
    b.job.save("FORECAST.json", know)
    b.expect("a forecast", seal, "done", "sealed as")
    b.expect("a forecast that saw the turn", settle, "beat", "Brier")
    b.check("an old branch merged late is scored as the future", "f1.py" not in b.job.load("SCORE.json")["touched"])
    b.job.save("FORECAST.json", {**know, files[0]: 0.5})
    b.expect("a call changed after the seal", settle, "lost", "not the one that was sealed")
    b.job.save("FORECAST.json", {n: round(1 - p, 2) for n, p in know.items()})
    b.expect("a bad forecast sealed", seal, "done")
    b.expect("a bad forecast", settle, "lost")
    b.job.vars["back"] = "0"
    b.expect("the real future", hide, "done", "0 commits are hidden")
    b.job.save("FORECAST.json", {n: 0.1 + i / 20 for i, n in enumerate(b.job.load("sealed/habit.json")["habit"])})
    b.expect("sealed for later", seal, "done")
    b.expect("settled too early", settle, "", "0 of 8")
    return b.end()


if __name__ == "__main__":
    main({"hide": hide, "seal": seal, "settle": settle}, selftest)
