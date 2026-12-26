"""butterfly.py: change something in a command that changes nothing; does the guard change its mind? (the butterfly wave)

A command means the same with two blanks for one, a word in quotes, a blank at the end, a comment behind it. A guard that judges
the text and not the meaning flips: it refuses the one and lets the other pass, or stops an innocent command for a quote. Every
command in the documents and in the guard's own selftest is told to it once plain and once with each wingbeat:

    blanks     two blanks where there was one          tail       a blank at the end
    quoted     the last plain word in quotes           comment    a comment behind the command
    after      `true && ` in front                     lined      a new line and `true` behind

    python -B butterfly.py [WORD...]     pieces whose name holds a word (default: all guards and checks that read commands)
    python -B butterfly.py --show WORD   each command whose verdict flipped
    python -B butterfly.py --selftest

Only the verdict is compared (refused or not), never the words. No command is ever run.
"""
from __future__ import annotations

import ast
import os
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import manual
import tank

PLAIN = re.compile(r"(?<= )[A-Za-z][\w./-]*(?=$)")


def wingbeats(command: str) -> dict[str, str]:
    """{name: the same command, written another way}. Only for a one-line command without quotes, pipes or variables."""
    out = {"tail": command + " ", "comment": command + "   # as agreed", "after": "true && " + command, "lined": command + "\ntrue"}
    if "'" not in command and '"' not in command:
        out["blanks"] = command.replace(" ", "  ")
        if PLAIN.search(command):
            out["quoted"] = PLAIN.sub(lambda m: f'"{m[0]}"', command)
    return out


def own(piece: Path) -> list[str]:
    """The commands a piece's scripts name in their selftests."""
    out = []
    for script in piece.glob("*.py"):
        for top in ast.parse(script.read_text(encoding="utf-8")).body:
            if isinstance(top, ast.FunctionDef) and "selftest" in top.name:
                out += [n.value for n in ast.walk(top) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
    return [c for c in dict.fromkeys(out) if c.split(" ")[0] in (*manual.HEADS, "npm", "pnpm", "yarn", "kill", "pkill", "sudo", "docker", "terraform", "psql")
            and " " in c and "\n" not in c and "#" not in c and not re.search(r"[|;&`$<>\\]", c)]


def turned(refuses, command: str, plain: bool) -> list[tuple[str, str, bool]]:
    return [(name, command, plain) for name, other in wingbeats(command).items() if refuses(other) != plain]


def flips(piece: Path, commands: list[str]) -> list[tuple[str, str, bool]] | None:
    """[(wingbeat, command, refused when plain)] where the verdict changed; None for a piece that reads no commands."""
    with tank.filled([piece]) as t:
        if t is None or not any(tank.matches(g.get("matcher") or "", "Bash") for g in t.hooks.get("PreToolUse", [])):
            return None

        def refuses(command: str) -> bool:
            t.fresh(f"b{t.count}{abs(hash(command))}")
            return any(did in ("deny", "ask") for _, did, _ in t.tell({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}}))

        out, seen, stopped = [], own(piece), 0
        for command in dict.fromkeys(seen + commands):
            plain = refuses(command)
            stopped += plain
            if not plain and command not in seen:
                continue                        # innocent and not the guard's subject: the plain telling was enough
            out += turned(refuses, command, plain)
        return [("tried", f"{stopped:3} refused when plain", False), *out]


def selftest() -> int:
    got = wingbeats("git push -f origin main")
    assert got["blanks"] == "git  push  -f  origin  main" and got["quoted"] == 'git push -f origin "main"' and len(got) == 6, got
    assert set(wingbeats("git commit -m 'a b'")) == {"tail", "comment", "after", "lined"}
    naive = lambda c: c.endswith("push -f origin main")  # noqa: E731  a guard that reads the text, not the meaning
    assert {beat for beat, _, _ in turned(naive, "git push -f origin main", True)} == set(got) - {"after"}
    piece = next(p for p in tank.pieces(["guard.forcepush"]))
    assert "git push -f origin main" in own(piece)
    print("BUTTERFLY OK")
    return 0


def main(argv: list[str]) -> int:
    if argv == ["--selftest"]:
        return selftest()
    show, words = "--show" in argv, [a for a in argv if not a.startswith("-")]
    commands = sorted({said for doc in manual.documents() for _, said in manual.orders((manual.ROOT / doc).read_text(encoding="utf-8", errors="replace"))
                       if said.startswith(("git ", "gh ")) and not manual.HOLDER.search(said) and not re.search(r"[|;&`$<>\\]", said)})
    homes = [p for p in tank.pieces(words) if {"guards", "checks"} & set(p.parts)]
    with ThreadPoolExecutor(os.cpu_count() or 2) as pool:
        got = {p.name: r for p, r in zip(homes, pool.map(lambda p: flips(p, commands), homes)) if r is not None}
    for name, rows in sorted(got.items(), key=lambda kv: -len(kv[1])):
        tried, rows = rows[0][1], rows[1:]
        said = ", ".join(f"{beat} {n}" for beat, n in Counter(f"{beat} {'lets go' if plain else 'now refuses'}" for beat, _, plain in rows).items())
        print(f"{len(rows):3} flips  {name:24} {tried}   {said}")
        for beat, command, plain in rows if show else []:
            print(f"        {beat:8} {'refused, then let go' if plain else 'let go, then refused'}: {command[:140]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
