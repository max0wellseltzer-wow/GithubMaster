"""switchboard.trial: is a slot worth its place? Ordinary sessions answer, by a coin the switchboard tosses for each.

    python -B switchboard_trial.py start SLOT.. [--n 55]   half of all sessions from now on run without these slots (as one
                                                           set); the smallest difference n a side can show is printed first
    python -B switchboard_trial.py read                    every trial: how far it is, and once n a side are in, its answer
    python -B switchboard_trial.py stop SLOT..             end it: the slots run in every session again
    python -B switchboard_trial.py --selftest

A paid A/B runs made-up jobs twice. This costs nothing: the work is the person's own, and what differs between the two
halves is only the coin (switchboard.coin). What is compared is the dollars a model call costs, session by session: a
session's whole cost varies so much with the job that a difference of a fifth would need about 1,200 sessions a side;
its cost per call needs about 55 (from the 9 priced sessions in this repo's workshop/bench/sessions.csv, 2026-12-24).
Sessions come from sessions.csv (budget.bill's receipts) and the transcripts on this machine, each once.

The rules a trial keeps, set before its first session:
  - no peeking: until n a side are in, `read` says how many there are and nothing else; then it judges the first n of
    each side, the same ones for good, so a trial cannot be watched until it happens to look right
  - every session counts on the side the coin gave it, except ones under 5 model calls (little ran in them)
  - a permutation test on the log of cost per call, two-sided; several trials share one 5% (Holm)
  - "not told apart" is an answer, printed with the smallest difference it could have shown
Guards are never tried. A slot that hardly ever speaks will come out "not told apart": judge that one by replay instead.
It says what a slot costs or saves, not whether the work got better. Hooks in startpack.txt are not slots, so not here.
Why: Deck ran its features as registered trials (workshop/research/2026-12-24_deck-ideas/trials.md has the simulated
error rates of this one). Needs switchboard.base. Standard library only. 0 tokens.
"""

from __future__ import annotations

import csv
import json
import math
import random
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
UP = next((p for p in HERE.parents if p.name == "limit"), HERE)      # in GithubMaster: kits/limit, its neighbours' folder
sys.path[:0] = [str(HERE), str(UP / "switchboard" / "switchboard.base"), str(UP / "budget" / "budget.bill")]
import switchboard  # noqa: E402

N, CALLS, TOSSES, ALPHA, SPREAD = 55, 5, 4000, 0.05, 0.34      # SPREAD: sd of log(cost per call) over the 9 sessions above
RECEIPTS = ("workshop/bench/sessions.csv", "sessions.csv")


def smallest(n: int, spread: float = SPREAD) -> float:
    """The smallest difference (as a share) n sessions a side show in 4 of 5 trials, at 5%."""
    return math.exp((1.96 + 0.84) * spread * math.sqrt(2 / n)) - 1


def sessions(top: Path) -> dict:
    """{first 8 characters of the id: (start day or time, dollars per model call)} from the receipts and the transcripts here."""
    rows = []
    for rel in RECEIPTS:
        if (top / rel).is_file():
            rows += list(csv.DictReader((top / rel).read_text(encoding="utf-8").splitlines()))
    try:
        import bill
        from os import environ
        import re
        trees = [ln[9:] for ln in subprocess.run(["git", "-C", str(top), "worktree", "list", "--porcelain"], capture_output=True,
                                                 text=True).stdout.splitlines() if ln.startswith("worktree ")] or [str(top)]
        base = Path(environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
        for folder in {base / re.sub(r"[^A-Za-z0-9]", "-", str(Path(t).resolve())) for t in trees}:
            for path in folder.glob("*.jsonl"):
                made = bill.receipt_row(path, top, path.stem)
                day = time.strftime("%Y-%m-%d", time.localtime(path.stat().st_mtime))
                rows += csv.DictReader(["date,session,preset,prompts,requests,usd,peak,breaks,cache_hit", day + made[10:]])
    except (ImportError, OSError, ValueError):
        pass
    out = {}
    for row in rows:
        try:
            calls, usd = int(row["requests"]), float(row["usd"])
        except (KeyError, TypeError, ValueError):
            continue
        if calls >= CALLS and usd > 0:
            out[str(row["session"])[:8]] = (str(row["date"]), usd / calls)
    return out


def chance(a: list, b: list, seed: str = "") -> float:
    """How often dealing the same sessions out at random parts the two means as far as they are (two-sided)."""
    all_, toss, far = a + b, random.Random(seed), abs(sum(a) / len(a) - sum(b) / len(b)) - 1e-12
    hits = 0
    for _ in range(TOSSES):
        toss.shuffle(all_)
        hits += abs(sum(all_[:len(a)]) / len(a) - sum(all_[len(a):]) / len(b)) >= far
    return (hits + 1) / (TOSSES + 1)


def trials(board: dict) -> dict:
    """{seed: (trial, [slot ids])}"""
    out: dict = {}
    for slot in board.get("slots", []):
        if slot.get("trial"):
            out.setdefault(slot["trial"]["seed"], (slot["trial"], []))[1].append(slot["id"])
    return out


def answers(board: dict, seen: dict) -> list:
    lines, done = [], []
    for seed, (trial, slots) in trials(board).items():
        sides: tuple = ([], [])                                # with, without
        for sid, (day, cost) in sorted(seen.items(), key=lambda x: (x[1][0], x[0])):
            if day > trial["from"]:                            # the day it began holds sessions from before it
                sides[switchboard.coin(seed, sid)].append(math.log(cost))
        n, name = trial["n"], " + ".join(slots)
        if min(map(len, sides)) < n:
            lines.append(f"{name}: {len(sides[0])} sessions with, {len(sides[1])} without, of {n} a side. No answer before that.")
            continue
        with_, without = sides[0][:n], sides[1][:n]
        ratio = math.exp(sum(with_) / n - sum(without) / n) - 1
        mean = [sum(s) / n for s in (with_, without)]
        spread = math.sqrt(sum((x - m) ** 2 for s, m in zip((with_, without), mean) for x in s) / (2 * n - 2))
        done.append((chance(with_, without, seed), name, ratio, n, spread))
    still = True
    for i, (p, name, ratio, n, spread) in enumerate(sorted(done)):
        still = still and p <= ALPHA / (len(done) - i)
        what = f"a model call costs {abs(ratio):.0%} {'less' if ratio < 0 else 'more'} with it"
        lines.append(f"{name}: {'SAVES' if ratio < 0 else 'COSTS'}, {what} (p {p:.3f}, {n} sessions a side)" if still else
                     f"{name}: NOT TOLD APART ({ratio:+.0%}, p {p:.2f}, {n} sessions a side; {smallest(n, spread):.0%} or more would have shown)")
    return lines or ["no trial running: `start SLOT` begins one"]


def start(top: Path, words: list, n: int) -> str:
    board = switchboard.json_in(top, switchboard.MANIFEST)
    if not board:
        raise SystemExit("REFUSED: no switchboard here: `ghm context adopt` first")
    slots = [s for s in switchboard.pick(board, words) if s.get("mode", "on") != "off"]
    bad = [s["id"] for s in slots if switchboard.is_guard(s)]
    if bad:
        raise SystemExit(f"REFUSED: {', '.join(bad)} guards something; half the sessions would run without it")
    if not slots:
        raise SystemExit("REFUSED: every slot named is off, so there is nothing to try")
    busy = [s["id"] for s in slots if s.get("trial")]
    if busy:
        raise SystemExit(f"REFUSED: {', '.join(busy)} already on trial; stop it first (its answer is lost)")
    day = time.strftime("%Y-%m-%d")
    for slot in slots:
        slot["trial"] = {"seed": f"{slots[0]['id']}@{day}", "from": day, "n": n}
    switchboard.write_whole(top / switchboard.MANIFEST, board)
    return (f"on trial: {' + '.join(s['id'] for s in slots)}. Half the sessions run without from now on; {n} a side of 5 or more model "
            f"calls, from tomorrow. It shows a difference of about {smallest(n):.0%} or more in what a model call costs, not a smaller one.")


def stop(top: Path, words: list) -> str:
    board = switchboard.json_in(top, switchboard.MANIFEST)
    slots = [s for s in switchboard.pick(board, words) if s.pop("trial", None)]
    switchboard.write_whole(top / switchboard.MANIFEST, board)
    return f"{len(slots)} slot(s) off trial, on in every session: {', '.join(s['id'] for s in slots) or 'none was on trial'}"


def simulate(effect: float, n: int, runs: int, spread: float = SPREAD, seed: int = 1) -> float:
    """The share of made-up trials that name a difference, when a slot really changes a call's cost by `effect`."""
    toss, hits = random.Random(seed), 0
    for i in range(runs):
        a, b = [toss.gauss(math.log(1 + effect), spread) for _ in range(n)], [toss.gauss(0, spread) for _ in range(n)]
        hits += chance(a, b, str(i)) <= ALPHA
    return hits / runs


def selftest() -> int:
    global TOSSES
    bad, whole = [], TOSSES
    with tempfile.TemporaryDirectory() as tmp:
        top = Path(tmp)
        (top / ".claude").mkdir()
        slots = [{"id": "PreToolUse:guard", "event": "PreToolUse", "command": "python guard.py", "mode": "on"},
                 {"id": "PostToolUse:trim_a", "event": "PostToolUse", "command": "echo {}", "mode": "on"},
                 {"id": "PostToolUse:trim_b", "event": "PostToolUse", "command": "echo {}", "mode": "on"},
                 {"id": "Stop:old", "event": "Stop", "command": "echo {}", "mode": "off"}]
        (top / ".claude/switchboard.json").write_text(json.dumps({"version": 1, "slots": slots}), encoding="utf-8")
        for words, why in ((["guard"], "guards"), (["Stop:old"], "off")):
            try:
                start(top, words, 4)
                bad.append(f"{words} was put on trial")
            except SystemExit as err:
                bad += [f"{words}: {err}"] * (why not in str(err))
        said = start(top, ["trim"], 4)
        board = switchboard.json_in(top, switchboard.MANIFEST)
        bad += ["not one trial of two slots: " + said] * ([len(x[1]) for x in trials(board).values()] != [2])
        for slot in board["slots"]:
            if slot.get("trial"):
                slot["trial"]["from"] = "2026-01-01"
        seed = next(iter(trials(board)))
        ids = [f"{i:08x}" for i in range(400)]
        out = [i for i in ids if switchboard.coin(seed, i)]
        bad += [f"the coin gave {len(out)} of 400"] * (not 160 < len(out) < 240)
        side = next(i for i in ids if i in out) + "-1111", next(i for i in ids if i not in out) + "-1111"
        for sid, ran in zip(side, (0, 2)):
            got = switchboard.dispatch("PostToolUse", {"tool_name": "Bash", "session_id": sid}, board)[3]
            bad += [f"{len(got)} slots ran, not {ran}"] * (len(got) != ran)
        bad += ["a slot sat out with no session id"] * (len(switchboard.dispatch("PostToolUse", {"tool_name": "Bash"}, board)[3]) != 2)
        rows = lambda gain, ids: "date,session,preset,prompts,requests,usd,peak,breaks,cache_hit\n" + "".join(  # noqa: E731
            f"2026-02-{1 + k % 28:02d},{i},x,1,10,{(1 if i in out else 1 - gain) * (1 + (k * 7 % 10) / 100):.4f},1,0,1\n" for k, i in enumerate(ids))
        for name, gain, some, want in (("too few", 0.5, ids[:6], "No answer before that"), ("a saving", 0.5, ids, "SAVES, a model call costs"),
                                       ("a cost", -0.5, ids, "COSTS"), ("no difference", 0.0, ids, "NOT TOLD APART")):
            for slot in board["slots"]:
                if slot.get("trial"):
                    slot["trial"]["n"] = 100 if len(some) > 6 else 4
            (top / "sessions.csv").write_text(rows(gain, some), encoding="utf-8")
            got = answers(board, sessions(top))
            bad += [f"{name}: {got}"] * (want not in got[0])
            bad += ["it said the odds early"] * (name == "too few" and " p " in got[0])
        first = answers(board, {k: v for k, v in list(sessions(top).items())})
        more = dict(sessions(top), **{f"{i:08x}": ("2026-03-01", 99.0 if i % 2 else 0.01) for i in range(900, 1200)})
        bad += ["later sessions changed a finished trial"] * (answers(board, more) != first)
        (top / "sessions.csv").write_text("date,session,requests,usd\n2026-02-01,aaaaaaaa,4,1\n2026-02-01,bbbbbbbb,9,\n", encoding="utf-8")
        bad += ["a tiny or unpriced session counted"] * bool(sessions(top))
        bad += ["stop left a trial"] * ("2 slot" not in stop(top, ["trim"]) or bool(trials(switchboard.json_in(top, switchboard.MANIFEST))))
    TOSSES = 200                                               # rough on purpose: the page has the long run
    false, found = simulate(0, 20, 150), simulate(0.5, 20, 60)
    TOSSES = whole
    bad += [f"no difference was named in {false:.0%} of trials"] * (false > 0.12)
    bad += [f"a real one was named in only {found:.0%}"] * (found < 0.8)
    for line in bad:
        print(line)
    print("SWITCHBOARD.TRIAL " + ("FAILED" if bad else "OK"))
    return int(bool(bad))


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    n = int(argv[argv.index("--n") + 1]) if "--n" in argv[:-1] else N
    words = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] != "--n")]
    top = switchboard.project()
    if words[:1] == ["start"] and words[1:] and n >= 4:
        print(start(top, words[1:], n))
    elif words == ["read"]:
        print("\n".join(answers(switchboard.json_in(top, switchboard.MANIFEST), sessions(top))))
    elif words[:1] == ["stop"] and words[1:]:
        print(stop(top, words[1:]))
    else:
        print(__doc__)
        return int(bool(argv) and argv[0] not in ("-h", "--help", "help"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
