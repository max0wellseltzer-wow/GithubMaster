"""crowd.py: tools in a room together. Do they talk over each other, set each other off, and who never says a word?

Every piece is proved alone, or in a stack that is only checked for clashing files. Here the pieces of a stack stand in one
throwaway repo and hear the same day (gage.py's ordinary day, then crime.py's scenes), and each is heard alone as well:

    echo       two pieces say the same thing at the same moment: they share a run of eight words, or both refuse the call
    swayed     a piece says something together that it did not say alone, or falls silent
    pile       the moment most pieces spoke at once, and how many characters the session had to read for it

    python -B crowd.py STACK...          the three above for a stack's pieces (some minutes each)
    python -B crowd.py --wallflowers     every piece that has hooks and never said a word at all, alone, whatever happened
    python -B crowd.py --selftest

A wallflower is not broken: it may wait for a setting, a real folder or a long session. It is a list to look at. No command is ever run.
"""
from __future__ import annotations

import os
import re
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import tank
from crime import scenes, stage
from gage import day

ROOT = tank.ROOT


def about(piece: Path) -> str:
    """The first line of what the piece says it is."""
    return next(iter(re.findall(r'"""(.+)', (piece / "install.py").read_text(encoding="utf-8"))), "").strip()[:150]


def moments(repo: Path) -> dict[str, list]:
    """{scene: its events}: the ordinary day cut in single moments of one session, and the mistakes, each a session."""
    return {"an ordinary day": day(repo), **scenes(repo)}


def heard(homes: list[Path]) -> dict[tuple[str, int], list[tuple[str, str, str]]] | None:
    """{(scene, event number): [(script, what it did, words)]}, for the pieces standing together."""
    with tank.filled(homes) as t:
        if t is None:
            return None
        out = {}
        for name, events in moments(t.repo).items():
            t.git("checkout", "-q", "--", ".")
            t.git("clean", "-fdq", "-e", ".claude")
            stage(name, t.repo)
            t.fresh(f"c{abs(hash(name))}")
            for n, event in enumerate(events):
                event = {k: v for k, v in event.items() if k not in ("session_id", "transcript_path", "cwd")}
                out[name, n] = t.tell(event)
        return out


def runs(words: str, size: int = 8) -> set[str]:
    said = re.findall(r"[\w']+", words.lower())
    return {" ".join(said[i:i + size]) for i in range(len(said) - size + 1)}


def echoes(said: list[tuple[str, str, str]]) -> list[tuple[str, str, str]]:
    """[(one, other, why)] of the pieces that said the same at one moment."""
    out = []
    for i, (one, did, words) in enumerate(said):
        for other, did2, words2 in said[i + 1:]:
            if one == other:
                continue
            shared = runs(words) & runs(words2)
            if {did, did2} <= {"deny", "ask"}:
                out.append((*sorted((one, other)), "both stop it"))
            elif shared:
                out.append((*sorted((one, other)), "same words: " + min(shared)))
    return out


def stack(name: str) -> list[Path]:
    homes = {p.name: p for p in tank.pieces([])}
    lines = (ROOT / "loadout" / "stacks" / f"{name}.txt").read_text(encoding="utf-8").splitlines()
    return [homes[line.split("#")[0].split()[0].split("/")[-1]] for line in lines
            if line.split("#")[0].strip() and line.split("#")[0].split()[0].split("/")[-1] in homes]


def together(name: str, pool: ThreadPoolExecutor) -> list[str]:
    homes = stack(name)
    crowd_job, alone = pool.submit(heard, homes), list(pool.map(lambda p: heard([p]), homes))
    crowd = crowd_job.result() or {}
    solo = defaultdict(set)
    for piece, got in zip(homes, alone):
        for moment, said in (got or {}).items():
            solo[moment] |= {(script, did) for script, did, _ in said}
    known = {script for said in solo.values() for script, _ in said}
    echo, swayed = Counter(), defaultdict(list)
    for moment, said in crowd.items():
        echo.update(echoes(said))
        now = {(script, did) for script, did, _ in said}
        for script, did in now ^ solo[moment]:
            swayed[script, "only together" if (script, did) in now else "only alone"].append(f"{moment[0]} ({did})")
    top, said = max(crowd.items(), key=lambda kv: sum(len(w) for _, _, w in kv[1]), default=(("", 0), []))
    out = [f"{name}: {len(homes)} pieces, {len(known)} spoke, {len(crowd)} moments"]
    out += [f"    pile    {len(said)} spoke at once, {sum(len(w) for _, _, w in said):,} characters, at: {top[0]}, event {top[1]}"]
    out += [f"    echo    {n:3} times  {a} and {b}: {why[:110]}" for (a, b, why), n in echo.most_common(12)]
    out += [f"    swayed  {len(where):3} times  {script} spoke {how}: {where[0]}" for (script, how), where in sorted(swayed.items(), key=lambda kv: -len(kv[1]))[:12]]
    return out


def selftest() -> int:
    same = "please run the whole test suite again before you say done"
    got = echoes([("a", "says", "Now " + same), ("b", "says", same + " okay"), ("c", "says", "something else entirely"), ("d", "deny", "no"), ("e", "ask", "sure?")])
    assert [(a, b) for a, b, _ in got] == [("a", "b"), ("d", "e")], got
    assert len(stack("safe")) > 5
    print("CROWD OK")
    return 0


def main(argv: list[str]) -> int:
    if argv == ["--selftest"]:
        return selftest()
    with ThreadPoolExecutor(os.cpu_count() or 2) as pool:
        if argv == ["--wallflowers"]:
            homes = tank.pieces([])
            got = {p: r for p, r in zip(homes, pool.map(lambda p: heard([p]), homes)) if r is not None}
            quiet = [p for p, r in got.items() if not any(r.values())]
            print(f"{len(got)} pieces have hooks and can stand alone; {len(quiet)} never said a word")
            for p in sorted(quiet):
                print(f"    {p.relative_to(ROOT / 'loadout')}: {about(p)}")
            return 0
        for name in argv:
            print("\n".join(together(name, pool)), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
