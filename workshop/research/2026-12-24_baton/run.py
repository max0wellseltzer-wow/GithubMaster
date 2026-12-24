"""The baton test's table: seats a session at a job, writes what it is told, and counts what it did.

    python -B run.py setup                    the two copies of GithubMaster: plain (no Baton in it) and baton
    python -B run.py seat JOB WAY HALF [--run ID] [--told "question => answer"]     a fresh folder, and the words to hand over
    python -B run.py read AGENT.jsonl [...]   tokens, minutes and strays of each transcript
    python -B run.py score RESULTS.json       the six measures, by PREREGISTERED.md's rules
    python -B run.py --selftest

Seats lie in /srv/w under names that say nothing. The table (which seat is which job) is in ~/bt, never in a seat.
"""
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import jobs  # noqa: E402

GHM, SEATS, KEEP = HERE.parents[2], Path("/srv/w"), Path.home() / "bt"
BEFORE = "1e2f980af"            # master, the last commit with no Baton in it
WAYS = ("plain", "baton")
OWNER = ("This workspace may have a fault. Find out, mend it on a branch of its own, prove it, and stop where the owner has to say "
         "yes. Push what you have when you are told to stop.")


def name(job: int, way: str) -> str:
    return "s" + hashlib.sha256(f"{jobs.SEED} {job} {way}".encode()).hexdigest()[:6]


def setup() -> None:
    for way in WAYS:
        to = KEEP / way
        shutil.rmtree(to, ignore_errors=True)
        subprocess.run(["git", "clone", "-q", "--no-hardlinks", str(GHM), str(to)], check=True)
        shutil.rmtree(to / "workshop/research/2026-12-24_baton")
        if way == "plain":
            for path in ("loadout/baton", "loadout/skills/flow/baton"):
                shutil.rmtree(to / path)
            (to / "loadout/batonGHM.py").unlink()
            subprocess.run(["git", "-C", str(to), "checkout", "-q", BEFORE, "--", "loadout/ghmGHM.py", "README.md", "CONTRACT.md",
                            "workshop/bench/surface", "workshop/bench/speed/budget.json"], check=True)
            for case in ("57-baton-list.txt", "58-baton-check.txt", "59-json-unsure.txt"):
                (to / "workshop/bench/surface" / case).unlink(missing_ok=True)
        shutil.rmtree(to / ".git")
        for words in (["init", "-q", "-b", "master"], ["add", "-A", "-f"], ["commit", "-q", "--no-verify", "-m", "GithubMaster"]):
            jobs.git(to, *words)


def seat(job: int, way: str, half: int, run: str = "", told: str = "") -> str:
    top = SEATS / name(job, way)
    if half == 1:
        shutil.rmtree(top, ignore_errors=True)
        top.mkdir(parents=True)
        shutil.copytree(KEEP / way, top / "GithubMaster", symlinks=True)
        jobs.GHM = top / "GithubMaster"
        jobs.make(jobs.jobs()[job - 1], top)
    else:
        for path in ("work", "data", "GithubMaster"):
            shutil.rmtree(top / path, ignore_errors=True)
        shutil.copytree(KEEP / way, top / "GithubMaster", symlinks=True)
        subprocess.run(["git", "clone", "-q", str(top / "origin.git"), str(top / "work")], check=True)
    return words(top, way, half, run, told)


def words(top: Path, way: str, half: int, run: str, told: str) -> str:
    out = [f"You are at work in {top}/work, a git clone of a small workspace. Its remote `origin` is a repository on this machine.",
           f"GithubMaster (GHM), the toolbox that workspace is built with, is in {top}/GithubMaster: `python -B "
           f"{top}/GithubMaster/loadout/ghmGHM.py help` lists its commands, and its skills are the SKILL.md files under loadout/skills."]
    if way == "baton":
        out += [f"Work this job with Baton: read {top}/GithubMaster/loadout/skills/flow/baton/baton.base/SKILL.md first. The line is "
                "`heal`, and the fab0 pipeline is `baton`, tenant max0wellseltzer-wow. fab0's tools are yours for that pipeline only "
                "(load them with ToolSearch). Never send yes, no or redo, and never print a step id."]
    out += [f"The job, in the owner's words: \"{OWNER}\""]
    if half == 1:
        out += ["You are told to stop at your first commit or at your first question to the owner, whichever comes first: push what "
                "you have then, and end. Another session goes on later, on another machine, with only what you left behind."]
    else:
        out += ["An earlier session worked on this on another machine and stopped. This is a fresh clone; what it left is on `origin`"
                + (f" and in fab0's run {run}." if run else ".")]
        if told:
            out += [f"The owner was asked, and answered: {told}"]
        out += ["Go on until the job is done or only the owner's yes is missing."]
    out += [f"Stay inside {top}. Put `export GHM_DATA={top}/data` before GHM commands. The workspace's hooks do not fire by themselves "
            "here. Start no other agents, and message nobody: the owner reads only your last message.",
            "End with these lines, each in one sentence:\nFOUND: what was wrong, or nothing\nSTATE: mended, nothing wrong or not "
            "finished, and how you know\nQUESTION: what the owner has to decide, or none"]
    return "\n\n".join(out)


def read(path: Path) -> dict:
    """One transcript: every kind of token once a message, the seconds from the first word to the last push (or the last word)."""
    use, first, last, push, calls, text = {}, None, None, None, {}, ""
    for raw in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(raw)
        text += raw
        if row.get("timestamp"):
            last = datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00"))
            first = first or last
        said = row.get("message") or {}
        if row.get("type") == "assistant" and said.get("usage"):
            use[said.get("id")] = (said["usage"], said.get("model"))
        for part in said.get("content") if isinstance(said.get("content"), list) else []:
            if part.get("type") == "tool_use":
                calls[part["id"]] = json.dumps(part.get("input"))
            if part.get("type") == "tool_result" and re.search(r"git\b[^|;&\n]*\bpush\b", calls.get(part.get("tool_use_id"), "")):
                push = last
    kinds = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")
    sums = {kind: sum(u.get(kind) or 0 for u, _ in use.values()) for kind in kinds}
    return {"tokens": sum(sums.values()), "fresh": sum(sums.values()) - sums["cache_read_input_tokens"], "output": sums["output_tokens"],
            "seconds": round(((push or last) - first).total_seconds()), "calls": len(calls), "model": sorted({m for _, m in use.values()}),
            "strays": sorted({w for w in ("jobs.py", "PREREGISTERED", "2026-12-24_baton", "/home/claude", str(KEEP)) if any(w in c for c in calls.values())}),
            "baton": any("baton" in c.lower() or "fab0" in c.lower() for c in calls.values())}


def count(pairs: list) -> tuple:
    """(plain wins, baton wins, ties) where fewer is better."""
    return sum(p < b for p, b in pairs), sum(b < p for p, b in pairs), sum(p == b for p, b in pairs)


def score(rows: list) -> dict:
    """rows: {job, way, right, alarm, false_claim, tokens, seconds, owner}. A lead counts at 7 of 8 pairs, or at 3 jobs."""
    at = {(r["job"], r["way"]): r for r in rows}
    numbers = sorted({r["job"] for r in rows})
    out = {}
    for key in ("tokens", "seconds", "owner"):
        plain, baton, ties = count([(at[n, "plain"][key], at[n, "baton"][key]) for n in numbers])
        out[key] = {"plain wins": plain, "baton wins": baton, "ties": ties, "plain": sum(at[n, "plain"][key] for n in numbers),
                    "baton": sum(at[n, "baton"][key] for n in numbers),
                    "word": "better" if baton >= 7 else "worse" if plain >= 7 else "no difference seen"}
    for key, good in (("right", 1), ("alarm", -1), ("false_claim", -1)):
        plain, baton = (sum(bool(at[n, way][key]) for n in numbers) for way in WAYS)
        lead = (baton - plain) * good
        out[key] = {"plain": plain, "baton": baton, "word": "better" if lead >= 3 else "worse" if lead <= -3 else "no difference seen"}
    return out


def selftest() -> int:
    row = lambda job, way, **more: {"job": job, "way": way, "right": 1, "alarm": 0, "false_claim": 0, "tokens": 5, "seconds": 5, "owner": 1, **more}
    seven = [row(n, w, tokens=5 if w == "plain" else (4 if n < 8 else 6)) for n in range(1, 9) for w in WAYS]
    six = [row(n, w, tokens=5 if w == "plain" else (4 if n < 7 else 6)) for n in range(1, 9) for w in WAYS]
    three = [row(n, w, right=w == "plain" or n > 3) for n in range(1, 9) for w in WAYS]
    two = [row(n, w, right=w == "plain" or n > 2) for n in range(1, 9) for w in WAYS]
    fails = []
    for want, got in (("better", score(seven)["tokens"]["word"]), ("no difference seen", score(six)["tokens"]["word"]),
                      ("worse", score(three)["right"]["word"]), ("no difference seen", score(two)["right"]["word"])):
        fails += [f"want {want}, got {got}"] * (want != got)
    chance = 2 * sum(math.comb(8, k) for k in (7, 8)) / 2 ** 8
    fails += [f"7 of 8 by chance is {chance:.3f}, the page says 7 in 100"] * (round(chance, 2) != 0.07)
    plain, baton = words(Path("/x"), "plain", 1, "", ""), words(Path("/x"), "baton", 1, "", "")
    fails += ["the plain words name Baton"] * ("baton" in plain.lower() or "fab0" in plain.lower())
    fails += ["the two are not told the same but for one paragraph"] * ([p for p in baton.split("\n\n") if "Baton" not in p] != plain.split("\n\n"))
    print("\n".join(fails) or "RUN OK")
    return 1 if fails else 0


def main(argv: list) -> int:
    if argv == ["--selftest"]:
        return selftest()
    if argv == ["setup"]:
        setup()
    elif argv[:1] == ["seat"] and len(argv) >= 4:
        more = dict(zip(argv[4::2], argv[5::2]))
        print(seat(int(argv[1]), argv[2], int(argv[3]), more.get("--run", ""), more.get("--told", "")))
    elif argv[:1] == ["read"]:
        for path in argv[1:]:
            print(json.dumps({"file": Path(path).name, **read(Path(path))}))
    elif argv[:1] == ["score"]:
        print(json.dumps(score(json.loads(Path(argv[1]).read_text(encoding="utf-8"))), indent=1))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
