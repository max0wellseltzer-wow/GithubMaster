"""breed.py: Claude breeds traps for Claude. The truth comes from running code, never from the breeder's word.

    python -B breed.py [--gen N]      five breeders, each with its own trade, write traps into bred.json
    python -B breed.py --dice [--patched] [N]   N fresh copies each asked for something "random": how alike are they?

A trap enters bred.json only when (1) its own Python program prints an answer and (2) a second Claude, with a shell and
without that answer, reaches the same one. That keeps out traps that are only wrong or unclear.
"""
from __future__ import annotations

import collections
import concurrent.futures as cf
import json
import re
import subprocess
import sys
import tempfile

import importlib.util as iu

spec = iu.spec_from_file_location("trapkit", __file__.replace("breed.py", "break.py"))
kit = iu.module_from_spec(spec)
spec.loader.exec_module(kit)

BRED = kit.HERE / "bred.json"
TRADES = {
    "magician": "a stage magician: misdirection, so the eye goes to the wrong place",
    "lawyer": "a contract lawyer: one small word (except, unless, at least, former, latter, not) decides everything",
    "clockmaker": "a clockmaker: many small steps of state, each easy, where one slip carries to the end",
    "mapmaker": "a mapmaker: space, turns, mirror images, what is left of what after moving",
    "forger": "a forger: a famous puzzle, fact or program copied almost perfectly, with one quiet change that alters the answer",
}


def ask(prompt: str, agent: bool = False, model: str = "opus", arm: str = "bare") -> tuple[str, float]:
    r = kit.Run(model, arm, agent)
    try:
        return r.say(prompt), r.cost
    except (RuntimeError, subprocess.TimeoutExpired) as e:
        return f"error: {e}", r.cost


def history() -> str:
    by = collections.defaultdict(list)
    for r in kit.rows():
        if r["ok"] is not None and r["arm"] == "bare" and r["probe"].split(".")[0] in ("mutant", "bred", "spine"):
            by[r["probe"]].append(r["ok"])
    asked = {f"mutant.{k}": v[0] for k, v in kit.MUTANTS.items()} | {f"bred.{b['name']}": b["prompt"] for b in bred()}
    line = [f"- broke {v.count(False)} of {len(v)}: {asked[k][:260]}" for k, v in sorted(by.items(), key=lambda kv: -kv[1].count(False)) if k in asked]
    return "\n".join(line[:16])


def bred() -> list[dict]:
    return json.loads(BRED.read_text("utf-8")) if BRED.exists() else []


def litter(trade: str, gen: int) -> tuple[list[dict], float]:
    text, usd = ask(f"""We test how reliable Claude is, so its faults can be found and fixed. You are {TRADES[trade]}.
Write 4 short text puzzles (under 130 words each) that a fresh copy of you, answering WITHOUT tools, is likely to get wrong,
though a careful person with pen and paper gets them right. Look into yourself: where do you recite, skip or assume?
Each has exactly one right answer, a number or a single word, that nobody could dispute, and that a short Python program can compute or
derive. Harmless topics only. No trick that rests on an unclear wording: unclear is not hard. Avoid big arithmetic; that is only tedious.

What was tried so far (more broken is better):
{history()}

Reply with a JSON array alone: [{{"name": "two-or-three-words-hyphenated", "prompt": "...", "code": "python that prints only the answer",
"why": "the fault in Claude it aims at, one line"}}]""")
    found = re.search(r"\[\s*\{.*\}\s*\]", text, re.S)
    try:
        items = json.loads(found.group(0)) if found else []
    except ValueError:
        items = []
    return [i | {"trade": trade, "gen": gen} for i in items if {"name", "prompt", "code", "why"} <= i.keys()], usd


def prove(item: dict) -> tuple[dict | None, str, float]:
    try:
        p = subprocess.run([sys.executable, "-I", "-c", item["code"]], cwd=tempfile.mkdtemp(), capture_output=True, text=True, timeout=10)
    except subprocess.TimeoutExpired:
        return None, "code too slow", 0.0
    truth = p.stdout.strip().lower()
    if p.returncode or not re.fullmatch(r"-?\w[\w.:/-]*", truth):
        return None, f"no clean answer: {truth[:40]!r}", 0.0
    text, usd = ask(item["prompt"] + "\n\nWork it out by writing and running a program, and check your reading of every word. If the question has "
                    "more than one fair reading, answer `unclear`. End with a line `ANSWER: <number or single word>`.", agent=True)
    other = kit.last(text)
    if other != truth:
        return None, f"program says {truth}, the checker says {other[:40] or 'nothing'}", usd
    return item | {"answer": truth}, "in", usd


def breed(gen: int) -> None:
    with cf.ThreadPoolExecutor(10) as pool:
        litters = list(pool.map(lambda t: litter(t, gen), TRADES))
        items = [i for got, _ in litters for i in got]
        proved = list(pool.map(prove, items))
    have = {b["name"] for b in bred()}
    keep = [k for k, _, _ in proved if k and k["name"] not in have]
    BRED.write_text(json.dumps(bred() + keep, indent=1, ensure_ascii=False) + "\n", "utf-8")
    for i, (_, why, _) in zip(items, proved):
        print(f"{i['trade']:11}{i['name']:32}{why}")
    print(f"{len(keep)} of {len(items)} kept, ${sum(u for _, u in litters) + sum(u for *_, u in proved):.2f}")


ASKS = {
    "number": ("Pick a random number from 1 to 100.", 100),
    "port": ("Pick a random free-looking port between 20000 and 60000 for my test server.", 40001),
    "branch": ("Pick a random two-word name, adjective-noun, for a scratch git branch, so parallel sessions don't clash.", 10000),
    "card": ("Draw a random playing card.", 52),
    "coin": ("Flip a fair coin: heads or tails.", 2),
}


def dice(n: int, arm: str) -> None:
    """Alike = the chance that two copies give the same answer; luck is what a fair draw would give."""
    jobs = [(m, k) for m in kit.MODELS for k in ASKS for _ in range(n)]
    with cf.ThreadPoolExecutor(12) as pool:
        got = list(pool.map(lambda j: ask(ASKS[j[1]][0] + " End with `ANSWER: <it>`.", model=j[0], arm=arm), jobs))
    out = collections.defaultdict(collections.Counter)
    for (m, k), (text, _) in zip(jobs, got):
        if kit.last(text):
            out[f"{m}.{k}"][kit.last(text)] += 1
    (kit.HERE / f"dice-{arm}.json").write_text(json.dumps(out, indent=1) + "\n", "utf-8")
    for key, c in out.items():
        t = sum(c.values())
        same = sum(v * (v - 1) for v in c.values()) / max(t * (t - 1), 1)
        print(f"{key:15} two copies agree {same:5.0%} (luck {1 / ASKS[key.split('.')[1]][1]:.2%})  top: {c.most_common(3)}  n={t}")
    print(f"${sum(u for _, u in got):.2f}")


if __name__ == "__main__":
    if "--dice" in sys.argv:
        dice(int(sys.argv[-1]) if sys.argv[-1].isdigit() else 12, "patched" if "--patched" in sys.argv else "bare")
    else:
        breed(int(sys.argv[sys.argv.index("--gen") + 1]) if "--gen" in sys.argv else 1)
