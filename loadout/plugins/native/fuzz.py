"""The event generators behind `parity.py --fuzz`: random events, per hook, aimed at each hook's edges. Written by hand.

A generator takes a random.Random and returns steps: {"ev": event, "env": {...}} or {"do": f, "name": label}, f(top)
changing the repo between events. Paths and env values hold placeholders that parity.py fills in for each side:
<TOP> the repo, <TMP> its temp folder (TMPDIR), <HOME> its home folder (HOME, USERPROFILE). An env value of None
unsets the variable. Every generator starts from the hook's fixed cases (their events, mutated) and adds events
built for its own edges: sizes around a limit, field shapes, paths in and out of the repo, Unicode, odd types, env.
"""

from __future__ import annotations

import json
import os
import random
from pathlib import Path

LIMIT = 1_000_000
EDGE = ["", " ", "é", "😀", "\0", "\ud800", "\udfff", " ", "\r\n", "\n", "\t", '"', "\\", "/", "..", "~", "$HOME",
        "%PATH%", "﻿", "ß", "İ", "\x7f", "\x1b[0m", " ", "٣", "ﬀ", "𝟘", "é"]
ODD = [None, 0, -1, 1.5, True, False, [], {}, "", [1, "a", None], {"a": 1}, 10 ** 20]
PATHS = ["<TOP>/a.txt", "a.txt", "./a.txt", "<TOP>/scratch/x.txt", "scratch/x.bin", "scratch/../a.txt", "<TOP>/scratch",
         "data", "data/", "data/n.bin", "<TOP>/data/../b.txt", "/elsewhere/x.txt", "<TOP>/../x.txt", "<TOP>//a.txt",
         "<TOP>/sub/../scratch/x", "SCRATCH/x", "Data/x", "scratch\\x", "", "~/x", "<TOP>/a b/é.txt", "<TOP>/sub",
         "<TOP>/sub/", ".", "..", "<TMP>/x", "scratchy/x", "data.txt", "<TOP>/.git/x", "<TOP>/.claude/x", "a\0b",
         "<TOP>/😀.txt", "<TOP>/x\ud800.txt"]
TOOLS = ["Bash", "Write", "Edit", "MultiEdit", "NotebookEdit", "Read", "Grep", "Glob", "Task", "WebFetch", "", "bash"]
EVENTS = ["PreToolUse", "PostToolUse", "PostToolUseFailure", "UserPromptSubmit", "SessionStart", "Stop", "PreCompact",
          "SubagentStop", "Notification", "", "pretooluse"]


def placeholders(value, top: Path, tmp: Path):
    """The value with this scratch repo's paths written as placeholders (seeds come from a repo of their own)."""
    if isinstance(value, dict):
        return {k: placeholders(v, top, tmp) for k, v in value.items()}
    if isinstance(value, list):
        return [placeholders(v, top, tmp) for v in value]
    if isinstance(value, str):
        for real, mark in ((str(tmp), "<TMP>"), (str(top), "<TOP>"), (tmp.as_posix(), "<TMP>"), (top.as_posix(), "<TOP>")):
            value = value.replace(real, mark)
    return value


def strings(value, out: set) -> set:
    if isinstance(value, dict):
        for k, v in value.items():
            out.add(k)
            strings(v, out)
    elif isinstance(value, list):
        for v in value:
            strings(v, out)
    elif isinstance(value, str) and len(value) < 300:
        out.add(value)
    return out


def edge_text(rng: random.Random, pool: list) -> str:
    base = rng.choice(pool) if pool and rng.random() < 0.6 else rng.choice(EDGE)
    for _ in range(rng.choice([0, 1, 1, 2])):
        at = rng.randint(0, len(base))
        base = base[:at] + rng.choice(EDGE) + base[at:]
    return base


def mutate_str(s: str, rng: random.Random, pool: list) -> str:
    kind = rng.randrange(9)
    if kind == 0 and ("/" in s or "." in s):
        return rng.choice(PATHS)
    if kind == 1:
        at = rng.randint(0, len(s))
        return s[:at] + rng.choice(EDGE) + s[at:]
    if kind == 2:
        return s[:rng.randint(0, len(s))]
    if kind == 3:
        return s * rng.choice([2, 3])
    if kind == 4:
        return s.upper() if rng.random() < 0.5 else s.lower()
    if kind == 5:
        return rng.choice(pool) if pool else s
    if kind == 6:
        return " " + s + rng.choice([" ", "\n", "\t", ""])
    if kind == 7:
        return s + " " + (rng.choice(pool) if pool else "x")
    return edge_text(rng, pool)


def odd(rng: random.Random, pool: list):
    return rng.choice(ODD) if rng.random() < 0.6 else edge_text(rng, pool)


def mutate(value, rng: random.Random, pool: list, keys: list, depth: int = 0):
    """One change somewhere in the value: a key dropped, added or given an odd type; a string bent; a list cut."""
    if isinstance(value, dict) and value and (depth > 3 or rng.random() < 0.3):
        v = dict(value)
        k = rng.choice(sorted(v))
        op = rng.randrange(5)
        if op == 0:
            del v[k]
        elif op == 1:
            v[rng.choice(keys)] = odd(rng, pool) if rng.random() < 0.5 else rng.choice(pool or [""])
        elif op == 2 and k == "tool_name":
            v[k] = rng.choice(TOOLS)
        elif op == 2 and k == "hook_event_name":
            v[k] = rng.choice(EVENTS)
        else:
            v[k] = odd(rng, pool)
        return v
    if isinstance(value, dict) and value:
        v = dict(value)
        k = rng.choice(sorted(v))
        v[k] = mutate(v[k], rng, pool, keys, depth + 1)
        return v
    if isinstance(value, list) and value:
        v = list(value)
        i = rng.randrange(len(v))
        op = rng.randrange(4)
        if op == 0:
            del v[i]
        elif op == 1:
            v.insert(i, v[i])
        elif op == 2:
            v.append(odd(rng, pool))
        else:
            v[i] = mutate(v[i], rng, pool, keys, depth + 1)
        return v
    if isinstance(value, str):
        return mutate_str(value, rng, pool)
    return odd(rng, pool)


def from_seeds(seeds: list, rng: random.Random, n: int, envs: list = ()) -> list:
    """n events: a fixed case's event, changed 0 to 3 times; now and then under one of the hook's odd environments."""
    pool = sorted(strings(seeds, set()))
    keys = sorted({k for s in seeds for k in s} | {"tool_input", "session_id", "cwd", "hook_event_name", "tool_name",
                                                  "transcript_path", "agent_id", "prompt", "source"})
    out = []
    for _ in range(n):
        ev = rng.choice(seeds)
        for _ in range(rng.choice([0, 1, 1, 2, 3])):
            ev = mutate(ev, rng, pool, keys)
        if not isinstance(ev, dict):
            ev = {"hook_event_name": "PreToolUse", "tool_input": ev}
        out.append({"ev": ev, "env": dict(rng.choice(envs)) if envs and rng.random() < 0.3 else {}})
    return out


# ---- the hooks' own edges ----------------------------------------------------------------------------------
def sized(rng: random.Random, size: int) -> str:
    """A string of about size UTF-8 bytes, ending in multi-byte characters, a NUL or a lone surrogate."""
    tail = "".join(rng.choice(["é", "😀", "€", "a", "\ud800", "\0", " ", "\udfff"]) for _ in range(rng.randint(0, 6)))
    used = len(tail.encode("utf-8", "surrogatepass"))
    return "x" * max(size - used, 0) + tail


def bigwrite(rng: random.Random, seeds: list, n: int) -> list:
    out = from_seeds(seeds, rng, n // 3)
    while len(out) < n:
        size = rng.choice([LIMIT - 3, LIMIT - 1, LIMIT, LIMIT, LIMIT + 1, LIMIT + 1, LIMIT + 3, 10, 0, LIMIT // 2 + 1])
        body = sized(rng, size)
        tool = rng.choice(["Write", "Edit", "MultiEdit", "Bash", "NotebookEdit"])
        path = rng.choice(PATHS + ["<TOP>/a.txt"] * 6)
        split = rng.randint(0, len(body))
        shape = rng.randrange(7)
        if shape == 0:
            ask = {"file_path": path, "content": body}
        elif shape == 1:
            ask = {"file_path": path, "old_string": "x", "new_string": body}
        elif shape == 2:
            ask = {"file_path": path, "content": body[:split], "new_string": body[split:]}
        elif shape == 3:
            ask = {"file_path": path, "edits": [{"old_string": "a", "new_string": body[:split]},
                                                rng.choice([{"new_string": body[split:]}, body[split:], None, 5])]}
        elif shape == 4:
            ask = {"file_path": path, "content": body[:split], "edits": [{"new_string": body[split:]}]}
        elif shape == 5:
            ask = {"file_path": rng.choice([5, None, [], path]), "content": rng.choice([body, 5, None, [body]]),
                   "new_string": rng.choice([body, 5, None]), "edits": rng.choice([None, "x", {}, [body], [{"new_string": 5}]])}
        else:
            ask = rng.choice([body, [body], None, 5, {}])
        out.append({"ev": {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": ask}, "env": {}})
    rng.shuffle(out)
    return out


def again(rng: random.Random, seeds: list, n: int) -> list:
    """again.py keeps its cache in ~/.claude/ghm-again when ~/.claude is a folder, else in the temp folder."""
    from cases_find import transcripts
    homes = [{"HOME": "<HOME>", "USERPROFILE": "<HOME>"}, {"HOME": None, "USERPROFILE": "<HOME>"},
             {"HOME": "<HOME>/missing"}, {"HOME": "<TOP>"}, {"HOME": "<TMP>"}]
    if os.name == "nt":
        homes = [h for h in homes if h.get("HOME", "") is not None]
    out = [{"do": lambda top: transcripts(), "name": "write the transcripts"}]
    for step in from_seeds(seeds, rng, n):
        if rng.random() < 0.15:
            made = rng.choice(["<HOME>/.claude", "<TOP>/.claude", "<TMP>/.claude"])
            out.append({"do": lambda top, m=made: Path(fill(m, top)).mkdir(parents=True, exist_ok=True),
                        "name": f"make {made}"})
        if rng.random() < 0.5:
            step["env"] = dict(rng.choice(homes))
            if rng.random() < 0.5:                       # a fresh session id, so the answer is not held back as seen
                step["ev"] = {**step["ev"], "session_id": "f%d" % rng.randrange(10 ** 6)} \
                    if isinstance(step["ev"], dict) else step["ev"]
        out.append(step)
    return out


def scope(rng: random.Random, seeds: list, n: int) -> list:
    """scope.path refuses an edit outside the folder a prompt named: a scope is set, then edits in and out of it."""
    dirs = ["src/app", "docs", "src", "src/app/", "./src", "src/../docs", "SRC", "src/\u00e9", "<TOP>/src", "", "/", "..",
            "src/app2", "tests"]
    out = from_seeds(seeds, rng, n // 3)
    while len(out) < n:
        sid = rng.choice(["s1", "s2", "s3"])
        if rng.random() < 0.35:
            head = rng.choice(["scope: ", "SCOPE: ", "scope:", "  scope: ", "scope : ", "[SYSTEM NOTIFICATION - NOT USER INPUT]\nscope: ",
                               "<system-reminder>x</system-reminder>\nscope: ", "go on\nscope: "])
            tail = rng.choice(dirs + ["off", "OFF"]) + rng.choice(["", " please", "\n", " \u00a0"])
            out.append({"ev": {"hook_event_name": "UserPromptSubmit", "prompt": head + tail, "session_id": sid}, "env": {}})
        else:
            path = rng.choice(dirs) .rstrip("/") + "/" + rng.choice(["x.py", "a/b.md", "", "\u00e9.txt"])
            tool = rng.choice(["Edit", "Write", "MultiEdit", "NotebookEdit", "Bash"])
            out.append({"ev": {"hook_event_name": "PreToolUse", "tool_name": tool, "session_id": sid,
                               "tool_input": {"file_path": rng.choice([path, path, rng.choice(PATHS)])}}, "env": {}})
    return out


def number_env(name: str) -> list:
    """Odd numbers as a person or an installer might write them into the environment."""
    return [{name: v} for v in ["", "0", "1", "2", "3", " 2 ", "-1", "abc", "3.5", "1_0", "٣", "+2", "0x3", "1e2",
                                "99999999999999999999", "2\n", "\u00a02", "\u00b2", "\u0662", "1__0", "_1"]]


ENV = {
    "wip_cap": number_env("GHM_WIP"),
    "breaker_trip": number_env("GHM_BREAKER_AFTER") + [{"GHM_OWNER": v} for v in ["", "Max", "é😀", " "]],
    "loop_cycle": [{"GHM_OWNER": v} for v in ["", "Max", "é😀 \"q\"", "a\\b"]],
    "error_atlas": [{"CLAUDE_PROJECT_DIR": v} for v in ["", "<TOP>", "<TOP>/sub", "<TOP>/missing", "."]],
}
SPECIAL = {"bigwrite_cap": bigwrite, "again": again, "scope_path": scope}


def fill(value, top: Path):
    """A placeholder string with this side's paths in it."""
    tmp, home = top.parent / (top.name + "-tmp"), top.parent / (top.name + "-home")
    return value.replace("<TMP>", str(tmp)).replace("<HOME>", str(home)).replace("<TOP>", str(top))


def steps(stem: str, seeds: list, rng: random.Random, n: int) -> list:
    if stem in SPECIAL:
        return SPECIAL[stem](rng, seeds, n)
    return from_seeds(seeds, rng, n, ENV.get(stem, ()))


def shown(step: dict) -> str:
    if "do" in step:
        return f"(step: {step['name']})"
    env = f"  env {json.dumps(step['env'])}" if step.get("env") else ""
    return json.dumps(short(step["ev"])) + env


def short(value):
    """A long string written as its length and its ends, so a megabyte event prints on one line."""
    if isinstance(value, dict):
        return {k: short(v) for k, v in value.items()}
    if isinstance(value, list):
        return [short(v) for v in value]
    if isinstance(value, str) and len(value) > 120:
        return f"<{len(value)} chars, {len(value.encode('utf-8', 'surrogatepass'))} bytes: {value[:12]!r} ... {value[-24:]!r}>"
    return value


def cleanup(stem: str) -> None:
    """What a generator made outside both repos: again's transcript folder in the system temp folder."""
    if stem == "again":
        import shutil
        import tempfile
        shutil.rmtree(Path(tempfile.gettempdir()) / "ghm-parity-again", ignore_errors=True)
