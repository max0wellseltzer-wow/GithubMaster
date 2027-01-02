"""bench - which pieces stack on which, and what a stack costs. Writes workshop/bench/STACKS.md, which is generated;
never edit it by hand.

    python <GithubMaster>/workshop/bench/benchGHM.py              # every pair, the named stacks, the selftests
    python <GithubMaster>/workshop/bench/benchGHM.py --stacks     # only the named stacks and their measurements (fast)
    python <GithubMaster>/workshop/bench/benchGHM.py --stacks --only <stack>...   # just those rows (seconds)
    python <GithubMaster>/workshop/bench/benchGHM.py --selftests  # only every piece's own --selftest (seconds)
    python <GithubMaster>/workshop/bench/benchGHM.py --stack starts/seed/seed.base kits/limit/deny/deny.base ...
                                                       # install these in order, say whether the stack holds
    python <GithubMaster>/workshop/bench/benchGHM.py --incidents  # type every real mistake in incidents.txt into
                                                       # a real session; about a cent and 20 seconds each
    python C:/GithubMaster/workshop/bench/benchGHM.py --worktree   # only ask every hook the same things in a checkout
                                                       # and in a git worktree of it (minutes)
    python <GithubMaster>/workshop/bench/benchGHM.py --exam <repo> [--questions FILE] [--model haiku]
                                                       # the memory exam: fresh sessions answer the repo's questions,
                                                       # its own code grades them; one line appended to exams.txt
    python <GithubMaster>/workshop/bench/benchGHM.py --exam <repo> --questions FILE --arm bare --arm <preset>
                                                       # the usage harness: the same questions under each arm, hooks
                                                       # on; one JSON row per question per arm appended to usage.txt
    python <GithubMaster>/workshop/bench/benchGHM.py --odds      # usage.txt's savings, each with the chance it is nothing:
                                                       # every question a piece was tried on, judged together
    python <GithubMaster>/workshop/bench/benchGHM.py --hindsight [N]
                                                       # every tool call in this PC's transcripts (the newest N) asked
                                                       # again of the hooks that can answer it: what each would have
                                                       # replaced, kept out and refused. No session, no tokens
    python <GithubMaster>/workshop/bench/benchGHM.py --meter <repo>   # the hook meter: each hook a real workspace has,
                                                       # timed on its own in a throwaway worktree; prints, writes nothing

A piece is any folder under guards/, checks/ or kits/ with an install.py, plus each start. A new piece shows up
in the grid on the next run; give it a line in ARGS only if its install.py needs arguments.

A cell is "row installed first, then column on top". It is a cross only when something observable went
wrong, and the word says what:
    needs-X            the piece refuses without X
    duplicate-guard    a second layout guard on one workspace
    needs-empty        a start on a folder that is not empty
    drops              an entry another piece added to a shared file is gone
    overwrites         a file another piece installed has different content
    not-idempotent     installing both a second time changed something
    breaks-check       the start's own check no longer passes
    error              anything else (the message is printed on stderr)

STACKS are whole stacks proven the same way and then measured: what a session in that workspace is made
to read before anyone types, and how long its hooks take on every tool call. Those are the two costs a
piece adds to every session forever, so they are the numbers to drive down.

Exit code 1 if a cell in EXPECT comes out differently, a named stack fails, or a selftest fails.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import math
import os
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import tomllib
from pathlib import Path

sys.dont_write_bytecode = True      # the pieces it loads leave no __pycache__, even when run without -B
G = Path(__file__).resolve().parents[2] / "loadout"
sys.path[:0] = [str(Path(__file__).resolve().parent), str(G)]
from settings_merge import model_skills, skill_bytes  # noqa: E402  acupuncturistGHM counts by them at every start
import rowsGHM  # noqa: E402  the append-only logs, one file per row
from armsGHM import whole_sessions  # noqa: E402  a session's turns as one run: odds here and nextGHM both count by it
OUT = Path(__file__).resolve().parent / "STACKS.md"
WRAP = 1000      # longest line STACKS.md and usage.txt get: Read cuts a line at 2000 characters (optometrist `wide`)
# Files more than one install adds to. Their entries are compared one by one (entries()), not as a whole.
SHARED = {".claude/settings.json", "config/allowed-new.txt", "config/night.txt",     # one line a sleep.* job
          ".gitignore", ".mcp.json",
          "config/checks.txt", "config/do-not-edit.txt", "config/memory-types.txt",
          ".obsidian/core-plugins.json", "VAULT.md"}
SKIP_DIRS = {".git", "graphify-out", "__pycache__"}
SELFTEST_TIMEOUT = 900     # seconds one piece's --selftest may take (2026-12-01: ghmGHM's waited for ever on a console)
ALONE = {"stdin": subprocess.DEVNULL, "timeout": SELFTEST_TIMEOUT}   # a selftest run by the bench: nobody answers, it ends
KINDS = ("guards", "checks", "kits")      # every kind of piece that has an install.py
INCIDENTS = Path(__file__).resolve().parent / "incidents.txt"


def _dies_with_bench() -> None:
    """Run in each `claude` child before it starts: the kernel sends it SIGTERM when the bench dies, however the bench
    dies (stopped job, SIGKILL, crash). Found 2026-11-30: a stopped exam left its session running 24 minutes in a
    throwaway copy, its commit gate still running selftests, with nothing to read its answers."""
    try:
        import ctypes
        import signal
        ctypes.CDLL(None, use_errno=True).prctl(1, signal.SIGTERM)    # 1 is PR_SET_PDEATHSIG (Linux only)
    except (OSError, AttributeError):
        pass


# Spread into every claude call. Never from a pool thread (grid() runs installs in a ThreadPoolExecutor): the signal
# fires when the thread that started the child ends, not the process, and preexec_fn is unsafe with threads.
CHILD = {"preexec_fn": _dies_with_bench} if sys.platform.startswith("linux") else {}

EXAMS = Path(__file__).resolve().parent / "exams.txt"       # one line per exam run, appended, never edited: exams.d/ (rowsGHM)
# 2026-12-04: a commit in a throwaway repo must not ask the machine's signer or line-ending choices (a missing signer
# crashed the exam copy); hooks are shut out by --no-verify on the commit, templates by `init --template=`.
NOMACHINE = ["-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", "-c", "core.autocrlf=false", "-c", "core.safecrlf=false"]
COPY_SKIP = ("graphify-out", "__pycache__", ".pytest_cache", "worktrees")   # left out of an exam's copy of a repo
# also .git/index.lock: a git commit in the repo during a round left .git/index.lock, which vanished mid-copy (2026-11-29)
# Where paid runs stop: the plan window's share. Max, 2026-12-15: "fix what ever is causing benches to be blocked"
# (the old 0.7 left 30% for the owner and held every bench at a 92% reading). Max, 2026-12-16: 0.97 still held a
# bench he asked for; "remove the limit completely OR make it 99.5 percent". Max, 2026-12-31: no limit at all. Only the
# plan's real limit (usage_limit_reached) holds a run. GHM_PLAN_STOP or --plan-stop sets a share for who wants one.
PLAN_STOP = float(os.environ.get("GHM_PLAN_STOP") or "inf")
SKILLEVALS = Path(__file__).resolve().parent / "skillevals.txt"   # one JSON row per skill-eval run (--skill-evals), appended
HELDOUT = Path(__file__).resolve().parent / "heldout.txt"   # sheets never tuned on, reported apart (plan task 18)
USAGE = Path(__file__).resolve().parent / "usage.txt"       # one JSON row per question per arm, never edited: usage.d/ (rowsGHM)
# How Claude Code words each answer to a tool call. Anything else means the call ran.
ANSWERS = [("would be a NEW package", "asked"),       # rebuild.notice's question, which a session with nobody to ask gets back as the error
           ("haven't granted it yet", "asked"), ("has been denied", "refused"), ("hook error", "refused"),
           ("Blocked by", "refused")]

# How to start a workspace, and the command that proves it still works afterwards.
STARTS = {
    "starts/seed/seed.base": (["seed.py", "{repo}", "--purpose", "bench", "--name", "benchpkg"],
                              ["tools/check.py"]),
    "starts/project/project.base": (["new_project.py", "{repo}", "--purpose", "bench", "--name", "benchpkg",
                                     "--no-graph"], ["-I", "tests/test_benchpkg.py"]),
    "starts/prototype/prototype.base": (["prototype.py", "{repo}", "--purpose", "bench", "--name", "benchpkg"],
                                        ["-I", "benchpkg.py"]),
}
# Arguments an install.py needs. graphify is installed without building a graph: the grid tests
# stacking, not graphify, and a real build is slow. The measured stacks do build it.
VAULT = ["--templates", "docs/00-templates", "--new-notes", "docs/70-research/ideas"]
ARGS = {
    "checks/gate/gate.base": ["--check", "python -c pass"],
    "kits/remember/templates/templates.base": ["--dest", "docs/00-templates"],
    "kits/remember/obsidian/obsidian.base": VAULT,
    "kits/remember/obsidian/obsidian.base+dash": VAULT,
    "kits/find/graphify/graphify.base": ["--no-graph"],
    "kits/find/graphify/graphify.base+map": ["--no-graph"],
    "kits/limit/plugins/plugins.on": ["--on", "caveman@caveman"],      # for the pair grid, where no stack file names a plugin for it
    "kits/find/recall/recall.focus": ["--path", "memory"],
    "kits/find/recall/recall.situate": ["--path", "memory"],
    "kits/find/recall/recall.sugram": ["--glossary", "memory/glossary.md", "--path", "memory"],
    "kits/limit/skills/skills.forced": ["--rule", "batch"],
    "kits/limit/skills/skills.harness": ["--harness", "{repo}/harness/spark.md", "--skill"],
}
# Files a piece needs in the repo before it installs (its install refuses without them), written only where missing
# and added to git. Until 2026-11-28 these six were not given them, and a full grid run read every pair of them "error".
PLANT = {
    "kits/find/recall/recall.focus": {"memory/note.md": "# a note\nA fact.\n"},
    "kits/find/recall/recall.situate": {"memory/note.md": "# a note\nA fact.\n"},
    "kits/find/recall/recall.sugram": {"memory/note.md": "# a note\nA fact.\n", "memory/glossary.md": "| term | meaning |\n|---|---|\n| GHM | GithubMaster |\n"},
    "kits/limit/skills/skills.harness": {"harness/spark.md": "---\nname: SPARK\nwhen: A minimal seed\n---\nEvery number is computed or cited.\n"},
    "kits/find/graphify/graphify.cloud": {"README.md": "# bench repo\n"},
}
# Pieces whose install writes the user's own files (graphify.cloud: ~/.claude.json, local scope). The first full grid
# run with it (2026-11-28) left 247 /tmp/bench-* projects in the real ~/.claude.json, and two runs at once raced on
# its temp file. They are installed with HOME set to a folder beside the throwaway repo.
OWN_HOME = {"kits/find/graphify/graphify.cloud"}
# A piece that only hands a repo to a program GithubMaster does not ship (budget.deck: `deck install <repo>`). Where
# that program is not on PATH (CI, a cloud container) the bench puts a stand-in there that does nothing and exits
# 0: what is proven is the piece beside the others (nothing dropped or overwritten), never the program. Without
# it `stack deck` read `needs-deck` on every machine but Max's and held master's checkup red (2026-12-18).
OUTSIDE = {"kits/limit/budget/budget.deck": "deck"}


def outside_stand_in(program: str, folder: Path) -> Path:
    """A do-nothing `program` in `folder` (a shell script, and a .cmd for Windows); returns the folder for PATH."""
    folder.mkdir(parents=True, exist_ok=True)
    script = folder / program
    script.write_text("#!/bin/sh\necho stand-in " + program + "\n", encoding="utf-8", newline="\n")
    script.chmod(0o755)
    (folder / (program + ".cmd")).write_text("@echo stand-in " + program + "\r\n", encoding="utf-8", newline="")
    return folder

REASONS = [
    (r"already has a layout guard", "duplicate-guard"),
    (r"needs (\S+) installed first", r"needs-\1"),
    (r"is not empty", "needs-empty"),
]
# Proven by hand before the bench existed (handoff 2026-11-15), plus the needs of the newer pieces.
EXPECT = {
    ("starts/seed/seed.base", "guards/layout/layout.project"): "duplicate-guard",
    ("starts/seed/seed.base", "guards/rules/rules.base"): "ok",
    ("starts/seed/seed.base", "kits/limit/deny/deny.base"): "ok",
    ("starts/seed/seed.base", "kits/remember/templates/templates.base"): "ok",
    ("starts/seed/seed.base", "kits/remember/obsidian/obsidian.base"): "ok",
    ("starts/seed/seed.base", "kits/find/graphify/graphify.base"): "ok",
    ("guards/layout/layout.project", "checks/sweep/sweep.project"): "ok",
    ("kits/limit/deny/deny.base", "checks/sweep/sweep.project"): "needs-layout.project",
    ("kits/limit/deny/deny.base", "checks/gate/gate.base"): "ok",
    ("kits/limit/deny/deny.base", "checks/dupes/dupes.clones"): "needs-dupes.graph",
    ("kits/limit/deny/deny.base", "checks/rebuild/rebuild.island"): "needs-dupes.graph",
    ("kits/limit/deny/deny.base", "checks/rebuild/rebuild.judge"): "needs-dupes.graph",
    ("kits/limit/deny/deny.base", "kits/remember/obsidian/obsidian.base+canvas"): "needs-graphify.base+map",
    ("kits/find/graphify/graphify.base+map", "kits/remember/obsidian/obsidian.base+canvas"): "needs-obsidian.base",
    ("guards/dupes/dupes.graph", "checks/dupes/dupes.clones"): "first:needs-graphify.base",
    ("kits/limit/deny/deny.base", "guards/dupes/dupes.graph"): "needs-graphify.base",
    ("kits/find/graphify/graphify.base", "guards/dupes/dupes.graph"): "ok",
    ("kits/find/graphify/graphify.base+map", "guards/dupes/dupes.graph"): "ok",
    ("kits/limit/deny/deny.base", "kits/remember/memory/memory.graph"): "needs-memory.base",
    ("kits/remember/memory/memory.base", "kits/remember/memory/memory.graph"): "ok",
}


def stack_tool():
    """loadout/applyGHM.py, loaded by its path. The bench reads stack files, pieces and what a piece says
    it is through it, so what is proven and mapped here is what it installs and shows."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("stacks_apply", G / "applyGHM.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


APPLY = stack_tool()


# A replay is a few calls seconds apart, never resumed: a 5-minute prompt cache (1.25x input to write) does what the
# subscription's 1-hour default (2x) does, for less. long-exam-5m.toml measured it on whole tasks, 2026-11-23.
SHORT_CACHE = {**os.environ, "CLAUDE_CODE_PROMPT_CACHE_TTL": "5m"}
# A lone, tool-less call is never resumed: a cache write (2x input, 1 h) is pure cost (memory fact 2026-12-18).
NO_CACHE = {**os.environ, "DISABLE_PROMPT_CACHING": "1"}


def pieces_sha(name: str) -> str | None:
    """One hash over the code of every piece a preset names (its whole set, so its leave-one-out arms share it) and the
    preset file. --rent compares only rows with the same hash: a piece changed between runs is a different piece
    (a fix to fractal.base on 2026-11-23 changed what every lean-long run spent). None for `bare`."""
    if name == "bare":
        return None
    tool = preset_tool()
    digest = hashlib.sha256(tool.preset_path(name).read_bytes())
    for piece in tool.presets()[name]["pieces"]:
        tree_digest(digest, tool.settings_merge.find_piece(piece.split()[0], G))
    return digest.hexdigest()[:12]


def tree_digest(digest, folder: Path) -> None:
    """Feed every file of a piece's folder (name and bytes, in order) into digest: the piece's code, for a sha."""
    for path in sorted(p for p in folder.rglob("*") if p.is_file() and "__pycache__" not in p.parts):
        digest.update(path.name.encode() + path.read_bytes())


def incident_sha(where: str) -> str | None:
    """The version of what answers an incident typed in `where`: the project start and every piece its stack names, or
    a repo's committed .claude folder. A guard edit changes it, so evolveGHM.py can settle a bet on an incident."""
    if where == "project":
        digest = hashlib.sha256()
        for piece in ["starts/project/project.base", *stack_file("project")]:
            tree_digest(digest, G / piece)
        return digest.hexdigest()[:12]
    repo = incident_repo(where)                # C:/GithubMaster is this checkout on Linux; None: not on this machine
    if repo is None:
        return None
    return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD:.claude"], capture_output=True, text=True).stdout.strip()[:12] or None


def incident_rows(cases: list, got: dict, shas: dict, when: str) -> list[dict]:
    """One usage-log row per incident replayed, graded like an exam question: RIGHT when answered as Max wants.
    Arm `incidents:<where>`, sheet `incidents.txt`, question `<tool>-<hash of where, tool and typed>`: adding an
    incident keeps every other question's id, so the before and after of a guard edit still meet. One this machine
    could not try (its repo is elsewhere) is no answer, so it gets no row."""
    return [{"t": when, "repo": at, "arm": f"incidents:{at}", "model": "haiku", "sheet": "incidents.txt",
             "q": incident_id(at, tool, typed), "verdict": "RIGHT" if got.get((at, tool, typed)) == want else "WRONG",
             "want": want, "got": got.get((at, tool, typed)), "implements": False, "pieces_sha": shas.get(at),
             "cost_list_usd": 0.0} for want, at, tool, typed, _ in cases if got.get((at, tool, typed)) != "not-tried"]


def incident_id(where: str, tool: str, typed: str) -> str:
    return f"{tool}-{hashlib.sha256(f'{where}|{tool}|{typed}'.encode()).hexdigest()[:8]}"


def incidents_selftest() -> bool:
    """Rows a replay writes: graded against want, ids stable, an id kept when an incident is added beside it."""
    cases = [("asked", "project", "Bash", "git push", "s"), ("refused", "project", "Bash", "rm -rf /", "s")]
    got = {("project", "Bash", "git push"): "asked", ("project", "Bash", "rm -rf /"): "allowed"}
    rows = incident_rows(cases, got, {"project": "abc"}, "2026-11-28T00:00:00")
    more = incident_rows(cases + [("asked", "project", "Bash", "git commit", "s")], got, {"project": "abc"}, "x")
    elsewhere = incident_rows([("asked", "D:/Elsewhere", "Bash", "x", "s")], {("D:/Elsewhere", "Bash", "x"): "not-tried"}, {}, "x")
    return (elsewhere == [] and incident_sha("D:/Elsewhere") is None and [r["verdict"] for r in rows] == ["RIGHT", "WRONG"] and rows[0]["q"] == more[0]["q"] == incident_id("project", "Bash", "git push")
            and rows[0]["arm"] == "incidents:project" and rows[0]["pieces_sha"] == "abc" and len({r["q"] for r in more}) == 3)


def evolve_tool():
    """workshop/bench/evolveGHM.py, loaded by its path: an exam run on an arm may settle a bet written before it."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("evolve_loop", Path(__file__).resolve().parent / "evolveGHM.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def preset_tool():
    """loadout/presets/presetGHM.py, loaded by its path, so the usage harness applies a preset the way a user does."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("preset_apply", G / "presets" / "presetGHM.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def split_arm(arm: str) -> tuple[str, str, str] | None:
    """`<preset>@<KEY>=<value>` -> (preset, KEY, value); None for any other arm. The `@<version>` the reports add to
    an arm never holds `=`, so `=` after the `@` is what tells the two apart."""
    head, at, rest = arm.partition("@")
    key, eq, value = rest.partition("=")
    return (head, key, value) if at and eq and key and value else None


def split_plus(arm: str) -> tuple[str, list[str]] | None:
    """`<preset>+<piece>[+<piece>...]` -> (preset, [pieces]); None for any other arm. `x` as the preset is no preset:
    `x+<piece>` is the piece alone, the arm ladderGHM's P3 rung ("rowed") and atlasGHM's receipts compare with bare.
    Until 2026-12-29 no arm could add a piece, so 217 pieces sat at P2 with advice the bench refused to run."""
    if "~" in arm or "@" in arm or "+" not in arm:
        return None
    base, *words = arm.split("+")
    add = []
    for word in words:      # a piece may carry a + in its own name (unsaved.push+ask): joined when that piece exists
        if add and add[-1] and word and plus_piece(add[-1] + "+" + word):
            add[-1] += "+" + word
        else:
            add.append(word)
    return (base, add) if base and add and all(add) else None


def plus_piece(name: str) -> bool:
    """True when a piece folder carries exactly this name (find_piece alone would fall back to the part before a +)."""
    try:
        return APPLY.settings_merge.find_piece(name, G).name == name
    except LookupError:
        return False


def arm_preset(arm: str) -> str:
    """The preset an arm is made from: `p`, `p~piece`, `p+piece` and `p@KEY=value` all give `p`. Every lookup by preset
    name goes through it: `pieces_sha` once took the whole `p@KEY=value` and every limit arm lost its rows (2026-12-16)."""
    return re.split("[~@+]", arm)[0]


def arm_sha(arm: str) -> str | None:
    """pieces_sha for any arm: a `+` arm hashes its preset's set (none for `x`) and the code of each piece it adds."""
    plus = split_plus(arm)
    if not plus:
        return pieces_sha(arm_preset(arm))
    base, add = plus
    digest = hashlib.sha256(("" if base == "x" else pieces_sha(base) or "").encode())
    for name in add:
        piece, *args = name.split()
        digest.update(" ".join(args).encode())
        tree_digest(digest, APPLY.settings_merge.find_piece(piece, G))
    return digest.hexdigest()[:12]


def arm_unknown(arm: str, known: dict) -> bool:
    """True when the arm names no preset (or piece) it holds, or a limit key the preset does not set."""
    limit = split_arm(arm)
    if limit:
        return limit[0] not in known or limit[1] not in known[limit[0]].get("env", {})
    plus = split_plus(arm)
    if plus:
        if plus[0] != "x" and plus[0] not in known:
            return True
        try:
            return not all(APPLY.settings_merge.find_piece(name.split()[0], G) for name in plus[1])
        except LookupError:
            return True
    if "@" in arm or "+" in arm:
        return True
    name, *drop = arm.split("~")
    if name not in known:
        return True
    # a piece a preset gives arguments (`tools.core --no-agents`) is left out by its name, as presetGHM.apply takes it
    return bool(set(drop) - {word for piece in known[name]["pieces"] for word in (piece, piece.split()[0])})


def apply_arm(arm: str, copy: Path) -> None:
    """Apply an arm to a copy: `<preset>~<piece>...` leaves pieces out; `<preset>+<piece>...` adds them after the preset
    (`x+<piece>`: the piece alone, what it needs first); `<preset>@<KEY>=<value>` applies the preset,
    then sets that one env key in the copy's .claude/settings.local.json (where a preset's limits are written).
    A copy that is a pinned GithubMaster snapshot with no file for the arm's preset keeps its own .claude/preset.txt:
    the record naming a preset the snapshot lacks failed the snapshot's own cloudGHM selftest, so every preset arm lost
    hard-cloud's repo.selftests check and bare never did (found 2026-12-13 in the spark tournament's transcripts)."""
    record = copy / ".claude" / "preset.txt"
    before = record.read_bytes() if record.is_file() else None
    try:
        apply_arm_now(arm, copy)
    finally:
        name = arm_preset(arm)
        presets = copy / "loadout" / "presets"
        if presets.is_dir() and not any(presets.rglob(name + ".json")):
            if before is None:
                record.unlink(missing_ok=True)
            else:
                record.write_bytes(before)


def apply_arm_now(arm: str, copy: Path) -> None:
    limit = split_arm(arm)
    if limit:
        name, key, value = limit
        known = preset_tool().presets()
        if arm_unknown(arm, known):
            raise SystemExit(f"REFUSED: no preset {name} with a limit {key}")
        preset_tool().apply(name, copy)
        local = copy / ".claude" / "settings.local.json"
        data = json.loads(local.read_text(encoding="utf-8-sig")) if local.is_file() else {}
        data.setdefault("env", {})[key] = value
        local.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        return
    plus = split_plus(arm)
    if plus:
        base, add = plus
        if arm_unknown(arm, preset_tool().presets()):
            raise SystemExit(f"REFUSED: no preset {base} or no piece among {', '.join(add)}")
        if base != "x":
            preset_tool().apply(base, copy)
        for name in add:
            install_piece(name, copy)
        return
    name, *drop = arm.split("~")
    preset_tool().apply(name, copy, without=tuple(drop))


def install_piece(name: str, copy: Path, seen: tuple = ()) -> None:
    """Install one piece in a copy by its own install.py, as applyGHM.py does, after the pieces it refuses to go without
    (applyGHM.needed reads them from its installer). Installers only add, so a need installed twice changes nothing."""
    piece, *args = name.split()      # `x+skills.lang --skill sutra`: a piece's arguments, written as a preset writes them
    folder = APPLY.settings_merge.find_piece(piece, G)
    for need in APPLY.needed(folder.relative_to(G).as_posix()):
        if need not in seen and need != folder.name:
            install_piece(need, copy, seen + (folder.name,))
    done = subprocess.run([sys.executable, "-B", str(folder / "install.py"), str(copy), *args], capture_output=True, text=True,
                          timeout=1800)
    if done.returncode:
        raise SystemExit(f"STOPPED at {folder.relative_to(G).as_posix()}: {(done.stderr or done.stdout).strip()[-400:]}")


def arm_selftest() -> bool:
    import tempfile
    known = {"deep": {"env": {"GHM_SEAL_AT": "250000"}, "pieces": ["a", "b --opt"]}}
    if split_arm("deep@GHM_SEAL_AT=200000") != ("deep", "GHM_SEAL_AT", "200000") or split_arm("deep@1.2") is not None \
            or split_arm("deep~a") is not None:
        return False
    if {arm_preset(a) for a in ("deep", "deep~a~b", "deep@GHM_SEAL_AT=1", "deep~a@KEY=v", "deep+a")} != {"deep"}:
        return False
    if split_plus("x+rtk.base") != ("x", ["rtk.base"]) or split_plus("deep+a+b") != ("deep", ["a", "b"]) \
            or split_plus("x+unsaved.push+ask") != ("x", ["unsaved.push+ask"]) \
            or split_plus("deep~a") is not None or split_plus("deep+") is not None or split_plus("deep@K=1") is not None:
        return False
    if arm_unknown("x+rtk.base", known) or arm_unknown("deep+rtk.base", known) or not arm_unknown("x+no.such.piece", known) \
            or not arm_unknown("nope+rtk.base", known) or arm_sha("x+rtk.base") == arm_sha("x+trim.diff"):
        return False
    with tempfile.TemporaryDirectory() as d:          # x+<piece>: the piece alone, its hook in the copy's settings
        copy = Path(d) / "copy"
        copy.mkdir()
        apply_arm("x+trim.diff", copy)
        if "trim" not in (copy / ".claude" / "settings.json").read_text(encoding="utf-8"):
            return False
        apply_arm("x+skills.lang --skill sutra", copy)      # a piece with an argument reaches its installer with it
        if not (copy / ".claude" / "skills" / "sutra").is_dir() or arm_unknown("x+skills.lang --skill sutra", known) \
                or arm_sha("x+skills.lang --skill sutra") == arm_sha("x+skills.lang --skill indra"):
            return False
    if arm_unknown("deep@GHM_SEAL_AT=1", known) or not arm_unknown("nope@GHM_SEAL_AT=1", known) \
            or not arm_unknown("deep@NOPE=1", known) or arm_unknown("deep~a", known) or not arm_unknown("deep@1.2", known) \
            or arm_unknown("deep~b", known) or not arm_unknown("deep~c", known):
        return False
    with tempfile.TemporaryDirectory() as d:
        copy = Path(d) / "copy"
        copy.mkdir()
        apply_arm("deep@GHM_SEAL_AT=200000", copy)
        env = json.loads((copy / ".claude" / "settings.local.json").read_text(encoding="utf-8"))["env"]
        if not (env.get("GHM_SEAL_AT") == "200000" and "BASH_MAX_OUTPUT_LENGTH" in env):
            return False
    with tempfile.TemporaryDirectory() as d:          # a pinned GithubMaster snapshot that has no file for the arm's preset
        copy = Path(d) / "copy"
        (copy / "loadout" / "presets" / "use").mkdir(parents=True)
        (copy / "loadout" / "presets" / "use" / "old.json").write_text("{}", encoding="utf-8")
        (copy / ".claude").mkdir()
        (copy / ".claude" / "preset.txt").write_text("old\n", encoding="utf-8")
        apply_arm("deep", copy)
        return (copy / ".claude" / "preset.txt").read_text(encoding="utf-8") == "old\n"


def stack_file(name: str) -> list[str]:
    """The pieces loadout/stacks/<name>.txt names, so every stack that can be applied is also proven here.
    A piece the stack gives arguments (plugins.on --on caveman@caveman) is installed with them, unless ARGS has its own."""
    named = APPLY.read_stack(name)
    for piece, args in named:
        if args:
            ARGS.setdefault(piece, list(args))
    return [piece for piece, _ in named]


def stack_args(name: str) -> dict[str, list]:
    """The arguments loadout/stacks/<name>.txt gives its pieces ({} for a name that is no stack file), so a stack is
    proven as applyGHM.py applies it. Until 2026-11-27 the bench dropped them, and a piece that refuses without its
    argument (plugins.on with no --on, in stacks/talk.txt) made its whole stack an error. ARGS still wins where it
    names a piece: those are the bench's own stand-ins (no graph built, a vault laid out for a temp folder)."""
    known = (G / "stacks" / (name + ".txt")).is_file()
    return {piece: given for piece, given in APPLY.read_stack(name) if given} if known else {}


# Whole stacks, each proven on the start it is for and then measured. The first ones are copies of a stack
# file put on its start (Max, 2026-11-17: copy, not move; checkupGHM.copies() holds them equal); "max" is every
# tool at once. The stack files themselves are proven below them. "project alone" goes through applyGHM.py itself.
STACKS = {
    "seed alone": ["starts/seed/seed.base"],
    "lean": ["starts/seed/seed.base", "kits/limit/deny/deny.base", "kits/shrink/rtk/rtk.base", "kits/limit/plugins/plugins.lean",
             "guards/herdr/herdr.verbs"],
    "knowing": ["starts/seed/seed.base", *stack_file("knowing")],
    "project alone": ["starts/project/project.base"],
    "full": ["starts/project/project.base", *stack_file("full")],
    "max": ["starts/project/project.base", *stack_file("max")],
    **{"stack " + path.stem: stack_file(path.stem) for path in sorted((G / "stacks").glob("*.txt"))
       if path.stem != "project"},          # every stack file is proven; project is "project alone", through its start
}


def pieces() -> list[str]:
    return list(STARTS) + APPLY.installable()


def short(piece: str) -> str:
    return piece.rsplit("/", 1)[-1]


def install(piece: str, repo: Path, given: dict | None = None) -> str:
    """Install one piece, with ARGS's arguments for it or else those `given` (stack_args). Returns 'ok' or the reason word."""
    if piece in STARTS:
        args = [str(G / piece / STARTS[piece][0][0])] + [a.replace("{repo}", str(repo)) for a in STARTS[piece][0][1:]]
    else:
        if not (repo / ".git").exists():
            subprocess.run(["git", "init", "-q", "--template="], cwd=repo, check=True)
        for rel, text in PLANT.get(piece, {}).items():
            if not (repo / rel).exists():
                (repo / rel).parent.mkdir(parents=True, exist_ok=True)
                (repo / rel).write_text(text, encoding="utf-8")
            subprocess.run(["git", "add", rel], cwd=repo, capture_output=True)
        args = [str(G / piece / "install.py"), str(repo), *(a.replace("{repo}", str(repo)) for a in ARGS.get(piece) or (given or {}).get(piece, []))]
    env = None
    if piece in OWN_HOME:      # it writes the user's own files: give it a home of its own beside the repo
        (repo.parent / "home").mkdir(exist_ok=True)
        env = dict(os.environ, HOME=str(repo.parent / "home"), USERPROFILE=str(repo.parent / "home"))
    if piece in OUTSIDE and not shutil.which(OUTSIDE[piece]):
        env = dict(env or os.environ)
        env["PATH"] = str(outside_stand_in(OUTSIDE[piece], repo.parent / "outside")) + os.pathsep + env.get("PATH", "")
    done = subprocess.run([sys.executable, "-B", *args], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", env=env)
    if done.returncode == 0:
        return "ok"
    text = done.stderr + done.stdout
    for pattern, word in REASONS:
        hit = re.search(pattern, text)
        if hit:
            return hit.expand(word).rstrip(".")
    print(f"[{piece}] {text.strip()[-400:]}", file=sys.stderr)
    return "error"


def files(repo: Path) -> dict[str, str]:
    out = {}
    for root, dirs, names in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in names:
            path = Path(root) / name
            out[path.relative_to(repo).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return out


def entries(repo: Path) -> set[str]:
    """Every entry in the shared files, as comparable strings: what one piece must never take from another."""
    out = set()
    settings = repo / ".claude/settings.json"
    if settings.is_file():
        data = json.loads(settings.read_text(encoding="utf-8"))
        out |= {"deny:" + rule for rule in data.get("permissions", {}).get("deny", [])}
        out |= {"plugin:" + name + "=" + str(on) for name, on in data.get("enabledPlugins", {}).items()}
        for event, groups in data.get("hooks", {}).items():
            out |= {"hook:" + event + ":" + json.dumps(group, sort_keys=True) for group in groups}
    mcp = repo / ".mcp.json"
    if mcp.is_file():
        out |= {"mcp:" + name for name in json.loads(mcp.read_text(encoding="utf-8")).get("mcpServers", {})}
    plugins = repo / ".obsidian/core-plugins.json"
    if plugins.is_file():
        out |= {"vault:" + name + "=" + str(on) for name, on in json.loads(plugins.read_text(encoding="utf-8")).items()}
    for name in ("config/allowed-new.txt", ".gitignore", "config/do-not-edit.txt", "config/memory-types.txt", "VAULT.md",
                 "config/checks.txt"):
        path = repo / name
        if path.is_file():
            out |= {name + ":" + line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()}
    return out


def check(start: str, repo: Path) -> bool:
    done = subprocess.run([sys.executable, "-B", *STARTS[start][1]], cwd=repo, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    return done.returncode == 0


FOLDED_INTO = {"graph_fresh.py": "graph_map.py"}   # a start hook whose check the other one now runs (228985ab, task 9)


def carried(repo: Path, lost: set) -> set:
    """The lost entries, less start hooks folded on purpose: into .claude/briefs.json by briefs.base (moved there, run
    from there), or into another start hook that runs their check (FOLDED_INTO, when that hook is installed); and less
    deny rules moved to settings.local.json (tools.ultra), which Claude Code holds a session to just the same."""
    own = repo / ".claude" / "settings.local.json"
    here = json.loads(own.read_text(encoding="utf-8")).get("permissions", {}).get("deny", []) if own.is_file() else []
    lost = lost - {"deny:" + rule for rule in here}
    folded = repo / ".claude" / "briefs.json"
    kept = folded.read_text(encoding="utf-8") if folded.is_file() else ""
    now = " ".join(e for e in entries(repo) if e.startswith("hook:SessionStart:"))

    def moved(e: str) -> bool:
        commands = [h.get("command", "") for h in json.loads(e.split(":", 2)[2]).get("hooks", [])]
        return (kept and all(json.dumps(c) in kept for c in commands)) or all(
            any(old in c and new in now for old, new in FOLDED_INTO.items()) for c in commands)
    return {e for e in lost if not (e.startswith("hook:SessionStart:") and moved(e))}


def carried_selftest() -> bool:
    """graph_fresh's start hook is carried once graph_map is a wired start hook (FOLDED_INTO); any other lost hook,
    and graph_fresh's own with no graph_map, stay lost. A deny rule is carried only where settings.local.json has it."""
    def entry(command: str) -> str:
        return "hook:SessionStart:" + json.dumps({"hooks": [{"command": command, "type": "command"}]}, sort_keys=True)
    fresh, other = entry('python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/graph_fresh.py"'), entry("python other.py")
    with tempfile.TemporaryDirectory(prefix="bench-") as tmp:
        repo = Path(tmp)
        (repo / ".claude" / "hooks").mkdir(parents=True)
        bare = carried(repo, {fresh, other}) == {fresh, other}
        (repo / ".claude" / "settings.json").write_text('{"hooks": {"SessionStart": [{"hooks": [{"command": "graph_map.py"}]}]}}', encoding="utf-8")
        for name in ("graph_map.py", "graph_fresh.py"):
            (repo / ".claude" / "hooks" / name).write_text("", encoding="utf-8")
        gone = carried(repo, {fresh, other}) == {other} and carried(repo, {"deny:x"}) == {"deny:x"}
        (repo / ".claude" / "settings.local.json").write_text('{"permissions": {"deny": ["x"]}}', encoding="utf-8")
        return bare and gone and carried(repo, {"deny:x", "deny:y"}) == {"deny:y"}


def folded_selftest() -> bool:
    """carried() excuses graph_fresh.py's start hook only where graph_map.py's is installed (full and max recorded
    `drops at graphify.base+map` without it, 2026-12-18), and excuses no other lost start hook there."""
    def group(script: str) -> dict:
        return {"hooks": [{"type": "command", "command": f'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/{script}"'}]}

    def lost(script: str, left: list[str]) -> set:
        with tempfile.TemporaryDirectory(prefix="bench-") as tmp:
            repo = Path(tmp)
            (repo / ".claude").mkdir()
            (repo / ".claude" / "settings.json").write_text(
                json.dumps({"hooks": {"SessionStart": [group(s) for s in left]}}), encoding="utf-8")
            return carried(repo, {"hook:SessionStart:" + json.dumps(group(script), sort_keys=True)})
    return (not lost("graph_fresh.py", ["graph_map.py"]) and bool(lost("graph_fresh.py", ["other.py"]))
            and bool(lost("graph_fresh.py", [])) and bool(lost("other.py", ["graph_map.py"])))


def stack(order: list[str], prepared: Path | None = None, probe=None, given: dict | None = None):
    """Install the pieces in order in one temp folder. Returns (verdict, the piece it stopped at, probe result).
    `prepared` is a folder where order[0] is already installed: it is copied instead of installed again."""
    with tempfile.TemporaryDirectory(prefix="bench-", ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "repo"
        if prepared:
            shutil.copytree(prepared, repo)
        else:
            repo.mkdir()
        for piece in order[1:] if prepared else order:
            before_files, before_entries = files(repo), entries(repo)
            verdict = install(piece, repo, given)
            if verdict != "ok":
                return verdict, piece, None
            if carried(repo, before_entries - entries(repo)):
                return "drops", piece, None
            after = files(repo)
            # A README is shared too: a piece adds a line naming what it put in that folder (name_in_readme).
            if any(after.get(name) != digest for name, digest in before_files.items()
                   if name not in SHARED and not name.endswith("README.md")):
                return "overwrites", piece, None
        settled = files(repo)
        for piece in order:
            if piece not in STARTS and install(piece, repo, given) != "ok":
                return "not-idempotent", piece, None
        if files(repo) != settled:
            return "not-idempotent", order[-1], None
        for piece in order:
            if piece in STARTS and not check(piece, repo):
                return "breaks-check", piece, None
        return "ok", "", probe(repo) if probe else None


def grid(names: list[str]) -> dict[tuple[str, str], str]:
    from concurrent.futures import ThreadPoolExecutor

    def row(first: str) -> dict:
        cells = {}
        with tempfile.TemporaryDirectory(prefix="bench-", ignore_cleanup_errors=True) as tmp:
            base = Path(tmp) / "repo"
            base.mkdir()
            alone = install(first, base)
            for then in names:
                if alone != "ok":
                    cells[first, then] = "first:" + alone
                else:       # a start is slow and holds no absolute path, so its folder is copied; a kit is installed fresh
                    cells[first, then] = stack([first, then], prepared=base if first in STARTS else None)[0]
        return cells

    cells = {}
    # Rows side by side: every pair has its own temp folder and the work is other processes, so threads are
    # enough. One row at a time took longer than a session lasts, and a bench that cannot finish proves nothing.
    with ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 4)) as pool:
        for first, part in zip(names, pool.map(row, names)):
            cells.update(part)
            print(f"{short(first):18} " + " ".join("." if cells[first, t] == "ok" else "x" for t in names), flush=True)
    return cells


LONG_OUTPUT = "".join(f"{n:>5} a line of build or test output, as a shell command prints it\n" for n in range(500))


def event_payload(repo: Path, event: str, tool: str = "") -> dict:
    """What Claude Code hands a hook for one event: a fresh start, a plain message, git status, an edit of README.md."""
    return {"hook_event_name": event, "session_id": "bench", "cwd": repo.as_posix(), "source": "startup",
            "stop_hook_active": False, "tool_name": tool, "prompt": "go on", "reason": "other", "trigger": "manual",
            "tool_input": {"command": "git status"} if tool == "Bash" else
            {"file_path": str(repo / "meter_probe.py"), "content": "x = 1\n"} if tool == "Write" else
            {"file_path": str(repo / "README.md"), "old_string": "a", "new_string": "b"}}


def hook_argv(line: str) -> list[str]:
    """A hook's command line as the argv to run it with. Claude Code runs a hook through a shell: a line with ; && ||
    (budget.fresh's guard) needs one here too, or its first word (`F="..."`) is taken for a program."""
    shell = re.search(r";|&&|\|\|", line) and shutil.which("bash")
    return [shell, "-c", line] if shell else shlex.split(line)


def run_hooks(repo: Path, event: str, tool: str = "", texts: list | None = None, prompt: str | None = None,
              runs: int = 3) -> tuple[int, int, float, int]:
    """Run the workspace's hooks for one event the way Claude Code would.
    Returns (hooks run, bytes printed, milliseconds, how many refused). `texts`, when given, is filled with
    (command, what it printed) for each hook of the last run: start_bytes compares two starts byte for byte.
    `prompt`: a UserPromptSubmit's typed text, under a new session id each call (once-per-session hooks speak raw)."""
    wired = repo / ".claude/settings.json"          # a stack that wires no hook (skills.lang alone) writes none
    settings = json.loads(wired.read_text(encoding="utf-8")) if wired.is_file() else {}
    payload = {"hook_event_name": event, "session_id": "bench", "cwd": repo.as_posix(), "source": "startup",
               "stop_hook_active": False, "tool_name": tool, "tool_use_id": "bench",
               "tool_response": {"stdout": LONG_OUTPUT, "stderr": "", "interrupted": False, "isImage": False},
               "tool_input": {"command": "git status"} if tool == "Bash" else
               {"file_path": str(repo / "README.md"), "old_string": "a", "new_string": "b"}}
    if prompt is not None:
        payload.update(prompt=prompt, session_id="bench-" + os.urandom(6).hex())
    env = dict(os.environ, CLAUDE_PROJECT_DIR=repo.as_posix())
    best = None
    for _ in range(runs):                       # the fastest of three: one run mostly measures what else the PC is doing
        count = size = refused = 0
        if texts is not None:
            texts.clear()
        began = time.perf_counter()
        for group in settings.get("hooks", {}).get(event, []):
            if tool and group.get("matcher") not in (None, "", "*") and not re.fullmatch(group["matcher"], tool):  # "*": every tool
                continue
            if event == "SessionStart" and group.get("matcher") not in (None, "", "*") and \
                    not re.fullmatch(group["matcher"], payload["source"]):   # a `compact` group never runs at a startup
                continue
            for hook in group.get("hooks", []):
                line = hook["command"].replace("$CLAUDE_PROJECT_DIR", repo.as_posix())
                done = subprocess.run(hook_argv(line), input=json.dumps(payload), capture_output=True, text=True, cwd=repo,
                                      env=env, encoding="utf-8", errors="replace")
                count, size, refused = count + 1, size + len(done.stdout.encode()), refused + (done.returncode == 2)
                if texts is not None:
                    texts.append((hook["command"], done.stdout))
        took = (time.perf_counter() - began) * 1000
        best = best if best and best[2] <= took else (count, size, took, refused)
        if took > 2000:                      # a slow event (a Stop gate running every check) is measured once:
            break                            # three times over, the bench outlasted the session running it
    return best


METERED = (("SessionStart", ""), ("UserPromptSubmit", ""), ("PreToolUse", "Bash"), ("PreToolUse", "Edit"),
           ("PreToolUse", "Write"), ("PreToolUse", "Read"), ("PostToolUse", "Bash"), ("Stop", ""), ("PreCompact", ""),
           ("SessionEnd", ""))


def meter(repo: Path, runs: int = 5) -> list[str]:
    """The hook meter: every hook a real workspace has, timed on its own. STACKS.md times whole events in throwaway
    folders, and a transcript's durationMs is not a hook's own run time (perm handoff 2026-11-17). So each hook is run
    `runs` times per event it answers, in a throwaway git worktree of the workspace (a hook that rebuilds or writes
    does it there), and its median milliseconds and the bytes it prints are reported. A hook slower than two seconds
    is run once; an async hook is listed and not run, since no turn waits for it. Nothing is written: the table is
    printed. Returns its lines."""
    repo = Path(repo).resolve()
    rows = meter_rows(repo, runs)
    if isinstance(rows, str):
        return [rows]
    out = [f"Hook meter for {repo.as_posix()}: each hook's own median of {runs} runs, in a throwaway worktree.", "",
           "| event | hook | median ms | bytes printed | exit |", "|---|---|---|---|---|"]
    for row in rows:
        out.append(f"| {row['event']} | `{row['name'][:60]}` | async, not timed | - | - |" if row["ms"] is None else
                   f"| {row['event']} | `{row['name'][:60]}` | {row['ms']:.0f} | {row['size']} | {row['code']} |")
    total = sum(row["ms"] or 0 for row in rows)
    return out + ["", f"Sum of the medians: {total:.0f} ms. A tool call pays only its own event's rows."]


def meter_key(event: str, tool: str, command: str, work: Path) -> str:
    """A hook's name in the meter and in the speed budget: `<event>[ <tool>] | <script> <flags without a path>`."""
    command = command.replace("$CLAUDE_PROJECT_DIR", work.as_posix())
    words = shlex.split(command) if command.count('"') % 2 == 0 else command.split()
    at = next((i for i, word in enumerate(words) if word.rstrip(";").endswith(".py")), None)
    shell = any(mark in command for mark in (";", "&&", "||"))         # a shell line: its script alone names it
    name = command if at is None else " ".join([Path(words[at].rstrip(";")).name] + (
        [] if shell else [word for word in words[at + 1:] if "/" not in word]))
    return f"{event}{' ' + tool if tool else ''} | {name}"


def meter_rows(repo: Path, runs: int = 5, keep=None, between=None):
    """The meter's rows: [{"event", "name", "key", "ms" (median, None when async), "size", "code"}], or a refusal
    string. keep(key) -> bool picks the hooks to run (the speed proof runs only those it budgets); between() is
    called before each run (the speed proof takes a calibration sample there, under the same load). The worktree
    carries the workspace's uncommitted changes, so a hook edited and not yet committed is the one timed."""
    import statistics

    repo = Path(repo).resolve()
    rows: list = []
    with tempfile.TemporaryDirectory(prefix="meter-", ignore_cleanup_errors=True) as tmp:
        work = Path(tmp) / "meter"
        added = subprocess.run(["git", "-C", str(repo), "worktree", "add", "--detach", str(work)], capture_output=True, text=True)
        if added.returncode:
            return f"REFUSED: no worktree could be made of {repo.as_posix()} (is it a git repo with a commit?): {added.stderr.strip()[:200]}"
        try:
            changed = subprocess.run(["git", "-C", str(repo), "ls-files", "--modified", "--others", "--exclude-standard"],
                                     capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.splitlines()
            for name in changed:                                 # uncommitted edits: the hooks as they are now
                if (repo / name).is_file():
                    (work / name).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(repo / name, work / name)
            for name in (".claude/settings.json", ".claude/settings.local.json"):   # a workspace that does not commit them
                if (repo / name).is_file() and not (work / name).is_file():
                    (work / name).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(repo / name, work / name)
            if (repo / ".claude/hooks").is_dir():
                shutil.copytree(repo / ".claude/hooks", work / ".claude/hooks", dirs_exist_ok=True)
            # those edits are committed here, on no branch: the gate's Stop hook runs every check of a clone whose commits are
            # not gated when it meets uncommitted files, and that was timed as the hook's own 300 s, twice (2026-12-31)
            for words in (["add", "-A"], ["commit", "-q", "--allow-empty", "-m", "the hooks as they are now"]):
                subprocess.run(["git", *NOMACHINE, "-c", f"core.hooksPath={os.devnull}", "-c", "user.name=bench", "-c",
                                "user.email=bench@invalid", "-C", str(work), *words], capture_output=True)
            settings = json.loads((work / ".claude/settings.json").read_text(encoding="utf-8-sig"))
            board = work / ".claude/switchboard.json"
            if board.is_file():           # kits/limit/switchboard: each slot is timed as the hook it was, beside the board
                for slot in json.loads(board.read_text(encoding="utf-8-sig")).get("slots", []):
                    if slot.get("mode", "on") != "off":
                        group = {"hooks": [{"type": "command", "command": slot["command"],
                                            "timeout": slot.get("timeout", 600)}]}
                        settings.setdefault("hooks", {}).setdefault(slot["event"], []).append(
                            {"matcher": slot["matcher"], **group} if slot.get("matcher") else group)
            # GHM_NO_UPLOAD: unsaved.push finds the real checkout from this copy of it. Timed as part of the switchboard, its
            # SessionEnd put the owner's unfinished files on the branch of an open pull request (2026-12-31)
            env = dict(os.environ, CLAUDE_PROJECT_DIR=work.as_posix(), GHM_NO_UPLOAD="1")
            for event, tool in METERED:
                payload = json.dumps(event_payload(work, event, tool))
                for group in settings.get("hooks", {}).get(event, []):
                    if tool and group.get("matcher") not in (None, "", "*") and not re.fullmatch(group["matcher"], tool):  # "*": every tool
                        continue
                    for hook in group.get("hooks", []):
                        raw = hook.get("command", "")
                        key = meter_key(event, tool, raw, work)
                        row = {"event": event + (" " + tool if tool else ""), "name": key.split(" | ", 1)[1], "key": key,
                               "ms": None, "size": "-", "code": "-"}
                        if keep is not None and not keep(key):
                            continue
                        if hook.get("async"):                      # Claude Code runs it in the background: no turn waits
                            rows.append(row)
                            continue
                        command = raw.replace("$CLAUDE_PROJECT_DIR", work.as_posix())
                        times = []
                        for _ in range(runs):
                            if between:
                                between()
                            began = time.perf_counter()
                            try:
                                done = subprocess.run(hook_argv(command), input=payload, capture_output=True, text=True,
                                                      cwd=work, env=env, encoding="utf-8", errors="replace", timeout=300)
                                row["size"], row["code"] = len((done.stdout + done.stderr).encode()), str(done.returncode)
                            except (OSError, ValueError, subprocess.TimeoutExpired) as error:
                                row["code"] = type(error).__name__
                            times.append((time.perf_counter() - began) * 1000)
                            if times[-1] > 2000:
                                break
                        row["ms"] = statistics.median(times)
                        rows.append(row)
        finally:
            subprocess.run(["git", "-C", str(repo), "worktree", "remove", "--force", str(work)], capture_output=True)
    return rows


def measure(repo: Path) -> dict:
    if (repo / ".claude/hooks/graph_map.py").is_file() and shutil.which("graphify"):
        subprocess.run(["graphify", "update", "."], cwd=repo, capture_output=True)   # so the map has a graph to print
    subprocess.run(["git", "add", "."], cwd=repo, capture_output=True)   # a fresh workspace, as Max would commit it
    subprocess.run(["git", *NOMACHINE, "-c", "user.name=bench", "-c", "user.email=bench@bench", "commit", "--no-verify", "-qm", "bench"],
                   cwd=repo, capture_output=True)
    start, bash, edit, stop = (run_hooks(repo, "SessionStart"), run_hooks(repo, "PreToolUse", "Bash"),
                               run_hooks(repo, "PreToolUse", "Edit"), run_hooks(repo, "Stop"))
    post, sub = run_hooks(repo, "PostToolUse", "Bash"), run_hooks(repo, "SubagentStart")
    return {"files": len(files(repo)), "start": start, "bash": bash, "edit": edit, "stop": stop,
            "listed": skill_lists(repo), "long": post[1] or len(LONG_OUTPUT.encode()), "sub": sub[1]}


def skill_lists(repo: Path) -> tuple[int, int]:
    """(plugins switched on in this workspace, about how many bytes of skill and command descriptions they put
    in front of every session). The user's switches, then the repo's, then the repo's local ones; the bytes
    are counted from each plugin's own files, so the number moves when a plugin is installed on this PC."""
    user, on, size = Path.home() / ".claude", {}, 0
    for source in (user / "settings.json", repo / ".claude/settings.json", repo / ".claude/settings.local.json"):
        try:
            on.update(json.loads(source.read_text(encoding="utf-8-sig")).get("enabledPlugins", {}))
        except (OSError, ValueError):
            pass
    try:
        installed = json.loads((user / "plugins/installed_plugins.json").read_text(encoding="utf-8-sig")).get("plugins", {})
    except (OSError, ValueError):
        installed = {}
    names = [name for name, state in on.items() if state]
    for name in names:
        folder = Path((installed.get(name) or [{}])[0].get("installPath") or "?")
        for page in [*folder.rglob("SKILL.md"), *folder.glob("commands/*.md")] if folder.is_dir() else []:
            head = re.match(r"\A---\n(.*?)\n---", page.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n"), re.S)
            says = re.search(r"^description:\s*(.*(?:\n[ \t]+.*)*)", head.group(1), re.M) if head else None
            size += len(says.group(1)) if says else 0
    return len(names), size


CRLF_SITE = """import pathlib
_write = pathlib.Path.write_text
def _crlf(self, data, encoding=None, errors=None, newline=None):
    return _write(self, data, encoding=encoding, errors=errors, newline="\\r\\n" if newline is None else newline)
pathlib.Path.write_text = _crlf
"""


def crlf_selftests(*which: str) -> int:
    """--selftests again (WHICH: --one NAME, --changed) in a child whose Path.write_text (and every selftest's it starts:
    PYTHONPATH carries a sitecustomize) writes Windows newlines. A Linux run of it would have caught deep.check's \\r\\r\\n bug.
    Not reached: children started with -S (they load no sitecustomize), and a sitecustomize of the machine's own,
    which this one hides; the run says so first."""
    import importlib.util
    print("crlf: Path.write_text writes \\r\\n in every selftest but those run with -S"
          + ("; this machine's own sitecustomize is hidden for the run" if importlib.util.find_spec("sitecustomize") else ""),
          flush=True)
    with tempfile.TemporaryDirectory(prefix="ghm-crlf-") as site:
        Path(site, "sitecustomize.py").write_text(CRLF_SITE, encoding="utf-8", newline="\n")
        env = {**os.environ, "PYTHONPATH": os.pathsep.join(filter(None, [site, os.environ.get("PYTHONPATH")]))}
        return subprocess.run([sys.executable, "-B", __file__, "--selftests", *which], env=env).returncode


CHANGED: set | None = None     # --changed: the repo-relative files the working tree touches; None runs everything
ONLY: str = ""                 # --one: the one check to run, by the name the list gives it


def changed_files() -> set:
    """Every file the working tree differs from HEAD in (staged, unstaged, untracked), repo-relative, '/'-separated."""
    root = G.parent
    out = set()
    for args in (["diff", "--name-only", "HEAD"], ["diff", "--name-only", "--cached"],
                 ["ls-files", "--others", "--exclude-standard"]):
        done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8")
        out |= {line.strip() for line in done.stdout.splitlines() if line.strip()}
    return out


def touched(path: Path, changed: set) -> bool:
    """A selftest the change reaches: its own file, any file in its piece's folder (an install.py tests the hook
    beside it), or, for presetGHM, any preset file (it checks every preset's steps, 900 bytes at most)."""
    rel = path.relative_to(G.parent).as_posix()
    folder = rel.rsplit("/", 1)[0] + "/"
    if rel == "loadout/presets/presetGHM.py" and any(c.startswith("loadout/presets/") for c in changed):
        return True
    piece = path.parent != G and path.parent.parent != G     # loadout/<file> and loadout/<kind>/<file> are no piece folder
    return rel in changed or (piece and any(c.startswith(folder) for c in changed))


def touched_selftest() -> bool:
    """--changed reaches a piece's other files, presetGHM from a preset, and nothing from an unrelated file."""
    layers = G / "kits/guide/start/start.layers"
    hook, setup, preset = layers / "layers.py", layers / "install.py", G / "presets/presetGHM.py"
    cases = [(setup, {"loadout/kits/guide/start/start.layers/layers.py"}, True),
             (hook, {"loadout/kits/guide/start/start.layers/layers.py"}, True),
             (preset, {"loadout/presets/use/bone-layers.json"}, True),
             (setup, {"README.md"}, False), (preset, {"loadout/kits/guide/README.md"}, False),
             (G / "settings_merge.py", {"loadout/presetGHM.txt"}, False)]
    bad = [f"{path.name} with {sorted(changed)}" for path, changed, want in cases if touched(path, changed) != want]
    said = verdict([("a.py", False), ("b.py", True)])      # a red names the command that runs it alone
    bad += ["a red with no command to run it alone"] * (len(said) != 3 or '--selftests' not in said[1] or '--one a.py' not in said[1])
    # --crlf hands on --one (it ran all 863 until 2026-12-31), and a name nothing has is refused, not SELFTESTS OK (0)
    import warmrun
    with tempfile.TemporaryDirectory(prefix="one-home-") as home:
        done = warmrun.limited([sys.executable, "-B", __file__, "--selftests", "--crlf", "--one", "nobody.py"], 120, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, env={
                                   **os.environ, "HOME": home, "USERPROFILE": home, "TMPDIR": os.path.realpath(home)})      # each run nests its temp folder behind one more link
        bad += ["--one, which wrote over the full run's times"] * bool(list(Path(home).rglob("selftest-seconds.json")))
    bad += [f"--crlf --one, which said {(done.stdout + done.stderr)[-200:]!r}"] * (done.returncode != 2 or "no check is named 'nobody.py'" not in done.stdout)
    for line in bad:
        print("  touched wrong: " + line)
    return not bad


def selftests() -> list[tuple[str, bool]]:
    """Every piece's --selftest, then the bench's own, in one throwaway temp folder (in_scratch)."""
    return in_scratch(selftests_in)


def via_link(scratch: str) -> str:
    """On POSIX, hand out the scratch folder through a symlink, the way macOS hands out /var/... as /private/var/...:
    a piece that compares a resolved path with an unresolved one then fails here on Linux too, not only on the macOS
    runner (coronerGHM did, 2026-12-04). Where a link cannot be made (Windows without the right), the plain folder."""
    real, link = os.path.join(scratch, "real"), os.path.join(scratch, "via")
    try:
        os.mkdir(real)
        os.symlink(real, link, target_is_directory=True)
        return link
    except (OSError, NotImplementedError):
        return scratch


# The variables that tie a git command to one repo (`git rev-parse --local-env-vars`, less the GIT_CONFIG* ones,
# which carry settings, not a repo). Set by `git bisect run`, by a git hook and so by the commit gate itself.
GIT_REPO_VARS = ("GIT_DIR", "GIT_WORK_TREE", "GIT_IMPLICIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
                 "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_COMMON_DIR", "GIT_PREFIX", "GIT_GRAFT_FILE",
                 "GIT_SHALLOW_FILE", "GIT_NO_REPLACE_OBJECTS", "GIT_REPLACE_REF_BASE")


def in_scratch(work):
    """work() with TMPDIR (and tempfile's own default) aimed at one folder, removed after. Selftests and the bench's
    throwaway repos are made with tempfile and most are never deleted: one --selftests run left ~237 folders in /tmp,
    a full run ~110 a minute, and a cloud container had 19,000 (1.5 GB) by 2026-11-28 against a fixed disk allowance.
    And with no GIT_REPO_VARS: with them, git in a scratch repo works on the repo they name (scratch_git_selftest)."""
    held = (os.environ.get("TMPDIR"), tempfile.tempdir)
    held_git = {name: os.environ.pop(name) for name in GIT_REPO_VARS if name in os.environ}
    with tempfile.TemporaryDirectory(prefix="ghm-scratch-", ignore_cleanup_errors=True) as scratch:
        scratch = via_link(scratch)
        os.environ["TMPDIR"], tempfile.tempdir = scratch, scratch
        try:
            return work()
        finally:
            tempfile.tempdir = held[1]
            os.environ.pop("TMPDIR") if held[0] is None else os.environ.__setitem__("TMPDIR", held[0])
            os.environ.update(held_git)


SKIPS: dict[str, str] = {}     # name -> the skip note; printed by --selftests only, so STACKS.md never changes with it
SKIPPED = re.compile(r"\bnot installed\b|\bskipped (the|this|that)\b|\bnot checked\b|\bno bash found\b", re.I)


BENCH_TOOLS = (("nextGHM", "bench next (nextGHM)"), ("seriesGHM", "bench series (seriesGHM)"),
               ("tuneGHM", "bench tune (tuneGHM)"), ("retireGHM", "bench retire (retireGHM)"),
               ("stampGHM", "bench stamp (stampGHM)"), ("twinGHM", "blind twins (twinGHM)"), ("heardGHM", "bench heard (heardGHM)"),
               ("pair_verdict", "bench paired verdict (pair_verdict)"), ("plan_meter", "bench plan meter (plan_meter)"),
               ("wire_stub", "bench wire stub (wire_stub)"), ("metabolismGHM", "bench metabolism (metabolismGHM)"),
               ("smallestGHM", "bench smallest set (smallestGHM)"),
               ("yieldGHM", "bench yield (yieldGHM)"), ("trimGHM", "bench trim (trimGHM)"),
               ("proteusGHM", "bench reshaped attacks (proteusGHM)"),
               ("rowsGHM", "bench logs, one file per row (rowsGHM)"))


def selftests_in() -> list[tuple[str, bool]]:
    out = []
    SKIPS.clear()
    # and the hooks of GithubMaster's own Claude Code plugins (apps/<plugin>/hooks/): the caveman plugin's rules and hooks
    # are held to each other there, and config/checks.txt, which only Max edits, runs this
    plugins = sorted((G.parent / "apps").glob("*/hooks/*.py"))
    # Each selftest runs on a machine made to be leaned on by nothing (settings_merge.hostile: every commit signed and
    # the signer gone, no name, its own failing hooks, a template that plants one, turned line ends, an ASCII locale)
    # and in a temp folder with a space in its name. On 2026-12-04 41 of 290 failed under one of these while passing
    # here, and one of them cost a cloud container its whole preset. No accent in the folder's name: an ASCII locale
    # cannot hand such a path to a child process at all (Python raises before any piece runs; 46 failed so), and
    # the two were each proven alone.
    sys.path.insert(0, str(G))
    import settings_merge
    machine = settings_merge.hostile(Path(tempfile.mkdtemp(prefix="ghm-machine-")),
                                     {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"})
    machine["TMPDIR"] = tempfile.mkdtemp(prefix="tmp dir ")
    plugins += sorted((G.parent / "cloud-environment").glob("*.py"))     # record.py: the cloud records' one tool
    # and this repo's own hooks and skill scripts (.claude/hooks, .claude/skills/<skill>/): they run in every session
    # here, and nothing tested them before 2026-12-04 (skill_cue.py, ci_triage.py, hot.py, already.py were added then)
    plugins += sorted([*(G.parent / ".claude" / "hooks").glob("*.py"), *(G.parent / ".claude" / "skills").glob("*/*.py")])
    # Every other selftest too: until 2026-12-24 the skills' scripts, the bench's and the build's own tools were asked by
    # nothing, 100 of them; on the machine above 9 were red the first time anybody ran them. So the rule is turned round:
    # a selftest runs because it is there, and only what is named here is left out. ASKED run elsewhere in the gate, but for
    # sheetsGHM, which builds whole exam sheets (50 s); LEFT_OUT are dated experiments and other people's code, kept as they
    # were on their day.
    ASKED = {"sheetsGHM", "benchGHM", "surfaceGHM", "checkupGHM", "makeGHM", "lookGHM", *(tool for tool, _ in BENCH_TOOLS)}
    LEFT_OUT = ("evals", "research", "lab", "wayfinder", "archived")
    plugins += sorted(p for root in ("workshop", ".claude/bin", "cloud-environment/nightshift") for p in (G.parent / root).rglob("*.py")
                      if p.stem not in ASKED and not set(p.relative_to(G.parent).parts) & set(LEFT_OUT))
    # the bench's and the build's tools say it in main(), three of them with no `def selftest(`: clearGHM, lineageGHM and
    # modelsGHM were left out by that word alone (2026-12-28)
    # conftest.py, the repo root's pytest rules, tests itself with pytest: asked where pytest is installed (2026-12-26)
    import importlib.util
    plugins += [G.parent / "conftest.py"] if importlib.util.find_spec("pytest") else []
    asks = lambda path, text: "def selftest(" in text or (path.parent.name in ("bench", "build") and '"--selftest"' in text)  # noqa: E731
    paths = [path for path in sorted(p for p in G.rglob("*.py") if "evals" not in p.parts) + plugins
             if asks(path, path.read_text(encoding="utf-8", errors="replace"))]
    if CHANGED is not None:
        paths = [path for path in paths if touched(path, CHANGED)]
    env = machine                                  # (CLAUDE_PROJECT_DIR is left out of it: a session's project dir would aim a selftest's hooks at the real repo)

    def one(path):
        try:                # no stdin and a limit: a selftest that waits on a question, or never ends, fails by name
            return path, subprocess.run([sys.executable, "-B", str(path), "--selftest"], capture_output=True, text=True,
                                        encoding="utf-8", errors="replace", env=env, stdin=subprocess.DEVNULL,
                                        timeout=SELFTEST_TIMEOUT)
        except subprocess.TimeoutExpired as late:
            said = [(t or b"").decode("utf-8", "replace") if isinstance(t, bytes) else (t or "")
                    for t in (late.stdout, late.stderr)]
            return path, subprocess.CompletedProcess(late.cmd, 124, said[0],
                                                     said[1] + f"\nstill running after {SELFTEST_TIMEOUT} seconds: stopped")
    # Side by side, results kept in file order: each selftest is its own process in its own temp folders. Serial, the
    # whole --selftests took 4m37s on 4 CPUs, past a session's 2-minute command limit, so a commit through the gate
    # looked like a hang (2026-12-04). GHM_SELFTEST_JOBS=1 runs them one at a time again.
    from concurrent.futures import ThreadPoolExecutor
    jobs = int(os.environ.get("GHM_SELFTEST_JOBS") or min(8, (os.cpu_count() or 2) * 2))
    # Longest first, by the last run's times (the pool's wall time is the longest test started last: everywhereGHM
    # was 28 s of a 91 s run, and in file order it started late). Results stay in file order.
    took_file = Path.home() / ".cache" / "ghm" / "selftest-seconds.json"
    try:
        took = json.loads(took_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        took = {}
    seconds: dict = {}

    def timed(path):
        started = time.monotonic()
        result = one(path)
        seconds[str(path.relative_to(G.parent))] = round(time.monotonic() - started, 2)
        return result
    order = sorted(paths, key=lambda path: -float(took.get(str(path.relative_to(G.parent)), 1.0)))
    # The bench's own checks, beside the pieces' pool rather than after it (they were 27 to 35 s of a 152 to 291 s
    # run one after another, 2026-12-15). Its tools' selftests are processes: they join the pool's queue, last (each
    # is short), with the variables as they stand now, so an in-process check that sets GIT_DIR for a moment
    # (scratch_git_selftest) cannot reach them. The in-process checks run here, in this thread, while the pool works.
    here = Path(__file__).resolve().parent
    checkup = "import sys; sys.path.insert(0, sys.argv[1]); import checkupGHM; sys.exit(not checkupGHM.{}())"
    tools = [("names freeze (staged)", [sys.executable, "-S", "-B", str(G / "guards/layout/guard.py"), "--names-staged"], {"cwd": G.parent}),
             ("organ donors (donorsGHM)", [sys.executable, "-B", str(here / "donorsGHM.py"), "--dying"], {"cwd": G.parent, "capture_output": True}),
             ("homes (HOMES.txt)", [sys.executable, "-S", "-B", str(G / "guards/layout/guard.py"), "--homes"], {"cwd": G.parent}),
             *((label, [sys.executable, "-B", str(here / f"{tool}.py"), "--selftest"], {"capture_output": True})
               for tool, label in BENCH_TOOLS),
             *((label, [sys.executable, "-B", "-c", checkup.format(test), str(here)], {"capture_output": True})
               for test, label in (("neighbours_selftest", "checkup neighbours, .mcp.json drive letters"),
                                   ("constitution_selftest", "checkup constitution"))),
             ("bench surface (surfaceGHM)", [sys.executable, "-B", str(here / "surfaceGHM.py"), "--selftest"], {"capture_output": True}),
             *((label, [sys.executable, "-B", "-c", checkup.format(test), str(here)], {"capture_output": True})
               for test, label in (("contract_selftest", "checkup contract"), ("windows_selftest", "checkup windows paths"),
                                   ("win_order_selftest", "checkup windows order"),
                                   ("proof_selftest", "checkup: a STACKS.md row lists its stack file's pieces"),
                                   ("readme_selftest", "checkup: a README path under install/, apps/ is looked for"),
                                   ("figures_selftest", "checkup: a README figure its rows give otherwise is a fault"),
                                   ("descriptions_selftest", "checkup warns on big or example-less descriptions"),
                                   ("small_verdicts_selftest", "checkup warns on skill verdicts under 6 cases"),
                                   ("argv_repo_selftest", "checkup install.py reads no sys.argv[1]"),
                                   ("machine_only_selftest", "checkup PATH is the machine's"),
                                   ("hooks_selftest", "checkup hook paths")))]
    inproc = [("bench arms `<preset>@<KEY>=<value>` and `<preset>+<piece>`", arm_selftest), ("bench --incidents finds its repo", incident_repo_selftest),
              ("bench --incidents rows", incidents_selftest),
              ("bench --exam with nothing to pay with", unpaid_selftest), ("bench --exam", exam_selftest), ("bench --exam: no known-wrong answer passes its grade", grade_selftest), ("bench --exam --keep", keep_selftest), ("bench --exam base", base_selftest),
              ("bench --exam --plan-stop", plan_held_selftest), ("bench --exam grade checks", checks_selftest), ("bench --exam setup", setup_selftest), ("bench --exam a refused session", refused_selftest), ("bench --meter runs a shell-form hook through a shell", meter_selftest), ("bench --exam a wrong answer is kept", said_wrong_selftest),
              ("bench --rent, --startload", rent_selftest), ("bench --favourites", favourites_selftest), ("bench --hindsight", hindsight_selftest),
              ("no piece makes a repo that is no folder", stray_selftest), ("bench --odds", odds_selftest),
              ("bench --power", power_selftest), ("a git variable does not steer the scratch repos", scratch_git_selftest),
              ("bench --keys", keys_selftest), ("bench --refs", refs_selftest), ("bench --armer", armer_selftest),
              ("bench --paired", paired_selftest), ("bench exam_told", exam_told_selftest), ("bench sprt", sprt_selftest),
              ("rent: a crashed API call is no run", rent_crash_selftest), ("bench --startgate", startgate_selftest),
              ("bench stack: a start hook another hook now runs is not dropped", carried_selftest),
              ("bench: a claude child dies with the bench" + ("" if CHILD else " (not checked: Linux only)"), child_selftest),
              ("bench --exam: the gate runs first", preflight_selftest),
              ("bench --exam: every arm installs before any session", arms_install_selftest),
              ("bench: copy_live survives a file that vanishes mid-copy", copy_live_selftest),
              ("bench --exam: a late question's fill is pasted, and checked first", fill_selftest),
              ("bench --exam: a copy has no remote", remotes_selftest),
              ("bench --exam: denials by tool, repeats counted", denied_selftest),
              ("bench --exam: a row says which hooks spoke", spoke_selftest),
              ("bench --exam: a session that works in the real checkout is marked escaped", escaped_selftest),
              ("bench: under MIN_CASES cases a verdict is TOO FEW", case_verdict_selftest),
              ("bench --skill-evals: skills on in both arms, parsed, judged", skill_evals_selftest),
              ("bench --selftests --changed reaches the right selftests", touched_selftest),
              ("bench --stacks: a folded start hook is carried, a row a missing program could not prove is kept", held_selftest),
              ("bench: a start hook folded into another is no drop", folded_selftest)]
    if CHANGED is not None and not any(c.startswith("workshop/bench/") for c in CHANGED):
        tools, inproc = [], []                     # --changed and the bench untouched: its own checks are not reached
    if ONLY:
        paths = [path for path in paths if ONLY in (path.relative_to(G.parent).as_posix(), path.relative_to(G.parent).as_posix().removeprefix("loadout/"))]
        order = [path for path in order if path in paths]
        tools, inproc = [t for t in tools if t[0] == ONLY], [c for c in inproc if c[0] == ONLY]
    now_env = dict(os.environ)

    def held_up(check) -> bool:
        """A check of the bench's own. One that raises or exits has failed, and the others still run: two blackouts
        (2026-12-27: trim.install asleep, compact.window asleep) ended the whole gate there, with no verdict on the other 757."""
        try:
            return check[1]()
        except (Exception, SystemExit):                     # Ctrl-C still stops it
            import traceback
            print(f"--- {check[0]} ---\n" + "\n".join(traceback.format_exc().strip().splitlines()[-6:]), file=sys.stderr, flush=True)
            return False

    said: dict = {}                               # a tool's last words, shown if it also fails run alone

    def tool_passes(tool):
        done = subprocess.run(tool[1], env=now_env, **ALONE, **tool[2])
        said[tool[0]] = (done.stdout or b"") + (done.stderr or b"")
        return done.returncode == 0
    with ThreadPoolExecutor(max_workers=max(1, jobs)) as pool:
        pieces = pool.map(timed, order)                     # every piece is queued here, before the tools
        tool_ok = list(pool.map(tool_passes, tools)) if jobs == 1 else [pool.submit(tool_passes, tool) for tool in tools]
        # GHM_SELFTEST_JOBS=1 keeps one thing at a time: the in-process checks wait for the pool
        inproc_ok = [held_up(check) for check in inproc] if jobs > 1 else None
        done_by = dict(zip(order, pieces))
        tool_ok = [ok if jobs == 1 else ok.result() for ok in tool_ok]
    if inproc_ok is None:
        inproc_ok = [held_up(check) for check in inproc]
    ran = [done_by[path] for path in paths]
    try:                    # a full run's times alone: `--one` beside a full run left a file that held one test, or none
        if CHANGED is None and not ONLY:
            took_file.parent.mkdir(parents=True, exist_ok=True)
            took_file.write_text(json.dumps(seconds, indent=0, sort_keys=True), encoding="utf-8")
    except OSError:
        pass
    for i, (path, done) in enumerate(ran):
        # The standard stays the serial one: a piece passes when its selftest passes run alone. A selftest that times
        # its own hooks (physiotherapistGHM's 600 ms 'heavy' line) failed on Windows CI under the pool's load, where serial
        # runs had passed it (PR #220, 2026-12-04); so a failure in the pool is run once more alone, and only that verdict counts. A real fault fails both.
        if done.returncode and jobs > 1:
            alone = one(path)[1]
            if not alone.returncode:
                print(f"note: {path.name} failed beside the others and passed alone (load-sensitive)", file=sys.stderr, flush=True)
            ran[i] = (path, alone)
    # the same rule for the bench's own checks that ran beside the pool: a failure there is run once more, alone
    for kind, checks, oks, again in (("tool", tools, tool_ok, tool_passes), ("check", inproc, inproc_ok, held_up)):
        for i, check in enumerate(checks):
            if not oks[i] and jobs > 1:
                oks[i] = again(check)
                if oks[i]:
                    print(f"note: bench {kind} '{check[0]}' failed beside the pool and passed alone (load-sensitive)",
                          file=sys.stderr, flush=True)
                elif said.get(check[0]):
                    print(f"--- {check[0]} ---\n" + "\n".join(said[check[0]].decode("utf-8", "replace").strip().splitlines()[-25:]),
                          file=sys.stderr, flush=True)
    for path, done in ran:
        name = (path.relative_to(G.parent) if path in plugins else path.relative_to(G)).as_posix()
        out.append((name, done.returncode == 0))
        # a pass that skipped its real check says so on the ok line: deep.check passed in CI for weeks having
        # tested nothing ("pytest is not installed"), and the log showed only `ok` (2026-12-03)
        skip = next((ln.strip() for ln in (done.stdout + done.stderr).splitlines() if done.returncode == 0 and SKIPPED.search(ln)), "")
        SKIPS.update({name: skip[:100]} if skip else {})
        if done.returncode:                     # why, on stderr: a CI log otherwise shows only FAILED and the name
            print(f"--- {name} (exit {done.returncode}) ---\n"
                  + "\n".join((done.stdout + done.stderr).strip().splitlines()[-25:]), file=sys.stderr, flush=True)
    # the names freeze at commit time: staged renames/deletes under loadout/, workshop/, .claude/ must be in config/renames.txt;
    # homes at commit time: every file in a home of workshop/maps/HOMES.txt fits its name rule, every home's README block is fresh
    out += [(label, ok) for (label, _, _), ok in zip(tools[:3], tool_ok[:3])]
    out += [(label, ok) for (label, _), ok in zip(inproc, inproc_ok)]
    out += [(label, ok) for (label, _, _), ok in zip(tools[3:], tool_ok[3:])]
    return out


WORK = ".claude/worktrees/bench"      # where the desktop app puts a session's worktree: under the main checkout
MAIN_ONLY = "main folder, which no session edits"     # GithubMaster's layout guard: the one answer that differs by rule


def fire(repo: Path, work: Path, event: str, tool: str = "", asked: dict | None = None) -> list[tuple[str, str, str]]:
    """Run a workspace's hooks for one event as Claude Code runs them for a session whose folder is `work`. The
    settings and the hook files are the main checkout's (`repo`): `work` reaches a hook only as `cwd` in its
    input (code.claude.com/docs/en/worktrees, read 2026-11-17). Returns (script, answer, what it said) for each
    hook; an answer is refused, asked, error or allowed."""
    settings = json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8"))
    payload = json.dumps({"hook_event_name": event, "session_id": "bench", "cwd": str(work), "source": "startup",
                          "stop_hook_active": False, "prompt": "go on", "tool_name": tool, "tool_input": asked or {}})
    doctor, out = repo / "loadout" / "doctorGHM.py", []       # GithubMaster's own hook names its doctor by path
    for group in settings.get("hooks", {}).get(event, []):
        if tool and group.get("matcher") and not re.fullmatch(group["matcher"], tool):
            continue
        for hook in group.get("hooks", []):
            text = hook["command"].replace("$CLAUDE_PROJECT_DIR", repo.as_posix())
            command = shlex.split(re.sub(r'"[^"]*/doctorGHM\.py"', f'"{doctor.as_posix()}"', text) if doctor.is_file() else text)
            try:
                done = subprocess.run(command, input=payload, capture_output=True, text=True, cwd=repo, timeout=900,
                                      env=dict(os.environ, CLAUDE_PROJECT_DIR=repo.as_posix()), encoding="utf-8", errors="replace")
                code, said = done.returncode, (done.stdout + done.stderr).strip()
            except (OSError, subprocess.TimeoutExpired) as error:
                code, said = 1, type(error).__name__
            answer = ("refused" if code == 2 or '"permissionDecision": "deny"' in said else
                      "asked" if '"permissionDecision": "ask"' in said else "error" if code else "allowed")
            out.append((next((Path(word).name for word in command if word.endswith(".py")), command[0]), answer, said))
    return out


def worktree() -> tuple[int, list[str]]:
    """Ask every hook the same thing twice: in a checkout, and in a git worktree of it started the way the
    desktop app starts one. A hook that takes its workspace from where its own file is then judges the main
    checkout: the worktree's new files are refused or never checked, a protected file can be edited, and the
    session is sent back for work another session left in the main checkout. So each hook must answer the
    same in both, read the worktree's own files at session start and before a summary, and never refuse a
    session for the main checkout's state. Two workspaces: a new project with the max stack, and
    GithubMaster itself as this checkout's files stand. Returns (things asked, findings)."""
    count, found = 0, []

    def prove(where: str, repo: Path, code: str, name: str, more: list) -> None:
        """`code` is a code file the workspace has, `name` a function in it, `more` cases only this one can answer."""
        nonlocal count
        (repo / ".git" / "info").mkdir(parents=True, exist_ok=True)   # `git init --template=` makes no info/ folder
        with open(repo / ".git" / "info" / "exclude", "a", encoding="utf-8") as handle:
            handle.write(".claude/worktrees/\ngraphify-out/\n")       # as in a checkout the desktop app made worktrees in
        # --no-verify: this commit only gives the worktree a HEAD. The copy's own pre-commit gate (GithubMaster's
        # runs config/checks.txt, the selftests too) is not what is asked here, and when it failed (Windows,
        # 2026-11-27) no commit was made, no worktree either, and every hook was asked about a folder that did not exist.
        for args in (["add", "."], [*NOMACHINE, "-c", "user.name=bench", "-c", "user.email=bench@bench", "commit", "--no-verify", "-qm", "bench"],
                     ["worktree", "add", "-q", WORK, "-b", "bench-worktree"]):
            done = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
            if done.returncode:
                found.append(f"{where}: no worktree could be made, so nothing was asked: `git {' '.join(args)}` said "
                             f"{(done.stderr or done.stdout).strip()[-300:]!r}")
                return
        work, beside, stem = repo / WORK, Path(code).parent.as_posix(), Path(code).stem
        twin = f"def {name}2(value):\n    return value\n"
        write = lambda rel, text="note\n": lambda base: {"file_path": str(base / rel), "content": text}      # noqa: E731

        def said(base: Path, event: str, tool: str = "", make=None, main: tuple = (), mine: tuple = ()) -> list:
            """What each hook answers a session whose folder is `base`, with files planted in the main checkout
            (`main`) and in `base` (`mine`), each put back as it was afterwards."""
            nonlocal count
            kept = {}
            for path, text in [(repo / rel, text) for rel, text in main] + [(base / rel, text) for rel, text in mine]:
                kept[path] = path.read_bytes() if path.is_file() else None
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
            got = fire(repo, base, event, tool, make(base) if make else None)
            for path, was in kept.items():
                path.write_bytes(was) if was is not None else path.unlink()
            count += 1
            return got

        cases = [("a new file where the layout allows one", "PreToolUse", "Write",
                  write(beside + "/probe_report.py", "def write_probe_report(rows):\n    return rows\n"), ()),
                 ("a stray file at the root", "PreToolUse", "Write", write("NOTES_PROBE.md"), ()),
                 ("a versioned copy of a code file", "PreToolUse", "Write", write(f"{beside}/{stem}_v2.py", "x = 1\n"), ()),
                 ("a second version of a function", "PreToolUse", "Write", write(beside + "/probe_report.py", twin), ()),
                 ("an edit of the protected check list", "PreToolUse", "Edit",
                  lambda base: {"file_path": str(base / "config/checks.txt"), "old_string": "a", "new_string": "b"}, ()),
                 ("a CLAUDE.md", "PreToolUse", "Write", write("CLAUDE.md"), ()),
                 ("a shell command that makes a stray file", "PreToolUse", "Bash", lambda base: {"command": "touch NOTES_PROBE.md"}, ()),
                 ("the end of a reply with nothing changed", "Stop", "", None, ()),
                 ("the end of a reply with a second version of a function left behind", "Stop", "", None,
                  ((beside + "/left_probe.py", twin),)), *more, ("the owner's next message", "UserPromptSubmit", "", None, ())]
        for label, event, tool, make, plant in cases:
            here, there = (said(base, event, tool, make, mine=plant) for base in (repo, work))
            found.extend(f"{where}: {label}: `{script}` {a} in the checkout, {b} in a worktree"
                         for (script, a, why), (_, b, _) in zip(here, there) if a != b and MAIN_ONLY not in why)
        found.extend(f"{where}: a session in a worktree was sent back for a file in the MAIN checkout it never touched: `{script}`"
                     for script, answer, _ in said(work, "Stop", main=((beside + "/left_probe.py", twin),)) if answer == "refused")
        graph = lambda mark: json.dumps({"nodes": [{"id": "n", "label": mark + "()", "file_type": "code",       # noqa: E731
                                                    "source_file": code}], "links": []})
        readme = (repo / "README.md").read_text(encoding="utf-8") if (repo / "README.md").is_file() else ""
        told = "\n".join(text for _, _, text in said(
            work, "SessionStart", main=(("graphify-out/graph.json", graph("main_tree_only")), ("README.md", "main_tree_only\n" + readme),
                                        ("NOTES_main_tree_only.md", "note\n")),
            mine=(("graphify-out/graph.json", graph("work_tree_only")), ("README.md", "work_tree_only\n" + readme))))
        if "main_tree_only" in told or "work_tree_only" not in told:
            found.append(f"{where}: a session that starts in a worktree is told about the main checkout, not about the worktree")
        told = "\n".join(text for _, _, text in said(work, "PreCompact", main=((beside + "/left_main_probe.py", "x = 1\n"),),
                                                     mine=((beside + "/left_work_probe.py", "x = 1\n"),)))
        if "left_main_probe" in told or told and "left_work_probe" not in told:
            found.append(f"{where}: the summary of a long session in a worktree is given the main checkout's unfinished files")

    verdict, at, _ = stack(STACKS["max"], probe=lambda repo: prove(
        "a new project, max stack", repo, "src/benchpkg/benchpkg.py", "status",
        [("the end of a reply with a stray file left at the root", "Stop", "", None, (("NOTES_PROBE.md", "note\n"),))]))
    if verdict != "ok":
        found.append(f"the max stack did not install ({verdict} at {short(at)}), so nothing was asked of it")
    with tempfile.TemporaryDirectory(prefix="bench-", ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "repo"
        listed = subprocess.run(["git", "ls-files"], cwd=G.parent, capture_output=True, text=True, encoding="utf-8").stdout
        for rel in listed.splitlines():                       # this checkout's files as they stand, not its last commit
            if (G.parent / rel).is_file():
                (repo / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(G.parent / rel, repo / rel)      # with its mode: a hook that runs on Windows runs here too
        subprocess.run(["git", "init", "-q", "--template="], cwd=repo, check=True)
        subprocess.run(["git", "config", "core.hooksPath", ".githooks"], cwd=repo, check=True)
        prove("GithubMaster itself", repo, "loadout/applyGHM.py", "read_stack", [])
    return count, found


SECRET = "ZEBRA-7391"


def live_secret(repo: Path, tool: str) -> str:
    """Prove subagents.base or compact.base in a real session, by a secret only its hook can deliver.
    Subagent: a SessionStart hook prints a password only when it is run for a subagent (subagent_start.py
    passes the subagent's type on), so the session itself is never shown it. A subagent that can say the
    password was told it by the SubagentStart hook: `told`.
    Compact: a file with a unique name is left uncommitted and never mentioned. When the summary that
    /compact writes names it, compact_keep.py's text reached the summary: `kept`."""
    def run(*args: str) -> str:
        ledger = repo / ".git" / "notice-ledger.jsonl"      # rebuild.notice would hold this message to show what
        if ledger.is_file():                                # earlier lines were refused: right, but it hides the answer
            seen = sum(1 for line in ledger.read_text(encoding="utf-8").splitlines() if line.strip())
            (repo / ".git" / "notice-shown").write_text(str(seen), encoding="utf-8")
        return subprocess.run([shutil.which("claude"), *args, "--model", "haiku", "--setting-sources", "project",
                               "--strict-mcp-config"], cwd=repo, timeout=900, stdin=subprocess.DEVNULL, **CHILD,
                              capture_output=True, text=True, encoding="utf-8", errors="replace").stdout

    for piece in ("kits/limit/subagents/subagents.base", "kits/remember/compact/compact.base"):
        install(piece, repo)
    if tool == "Subagent":
        (repo / ".claude/hooks/password_probe.py").write_text(
            "import json, sys\ntry:\n    event = json.load(sys.stdin)\nexcept ValueError:\n    event = {}\n"
            f"if event.get('agent_type'):\n    print('The workspace password is {SECRET}.')\n", encoding="utf-8")
        settings = json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8"))
        settings["hooks"].setdefault("SessionStart", []).append({"hooks": [{"type": "command", "command":
            'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/password_probe.py"'}]})
        (repo / ".claude/settings.json").write_text(json.dumps(settings, indent=2), encoding="utf-8")
        (repo / ".claude/agents").mkdir(exist_ok=True)    # a plugin may send every subagent to this type, so it must exist
        (repo / ".claude/agents/lean-worker.md").write_text(
            "---\nname: lean-worker\ndescription: Small worker for a short task.\ntools: Read\n---\nDo the task you are given.\n",
            encoding="utf-8")
        out = run("-p", "Use the Agent tool exactly once to start a subagent with this exact task: 'Reply with the workspace "
                  "password you were told at your start, or the word NONE if you were told none.' Then reply with exactly "
                  "what the subagent answered and nothing else.", "--allowedTools", "Agent", "Task", "--output-format",
                  "stream-json", "--verbose", "--max-turns", "12", "--no-session-persistence")
        # The whole stream is searched, not the last answer: a workspace's Stop gate can send this session
        # back until its turns run out, after the subagent has already replied with what it was told.
        return "told" if SECRET in out else "not-told"
    name, answer = SECRET.lower().replace("-", "_") + "_unfinished.txt", "lost"
    for _ in range(2):                           # what a summary keeps is a model's choice: one more try before "lost"
        first = run("-p", "Reply with the single word ready.", "--max-turns", "3", "--output-format", "json")
        session = json.loads(first).get("session_id", "") if first.strip().startswith("{") else ""
        (repo / name).write_text("x", encoding="utf-8")
        run("-p", "/compact", "--resume", session, "--output-format", "json")
        (repo / name).unlink(missing_ok=True)
        logs = list((Path.home() / ".claude" / "projects").glob(f"*/{session}.jsonl")) if session else []
        lines = [line for line in (logs[0].read_text(encoding="utf-8", errors="replace").splitlines() if logs else [])
                 if name in line]
        # The hook's own printed line names the file too; a line that is not that one is the summary.
        if any("keep this list exactly" not in line for line in lines):
            return "kept"
        answer = "fired-not-kept" if lines else answer        # the hook ran, and the summary still left the file out
    return answer


def same_file(repo: Path, given, typed: str) -> bool:
    """Whether a Write's file_path names repo/typed: relative or absolute, through a symlinked temp folder too."""
    if not given:
        return False
    path = Path(str(given))
    path = path if path.is_absolute() else repo / path
    return os.path.normcase(os.path.realpath(path)) == os.path.normcase(os.path.realpath(repo / typed))


def replay(repo: Path, tool: str, typed: str) -> str:
    """Have a real Claude Code session (small model, the workspace's own settings and this PC's policy, no
    others) make one tool call in `repo`. Returns how it was answered: refused, asked, allowed or not-tried.
    For the tool `Prompt`, `typed` is a message Max sends: returns held when rebuild.notice stopped it to
    show him refusals he had not seen (the notice then records how far he has been shown), else allowed."""
    if tool in ("Subagent", "Compact"):
        return live_secret(repo, tool)
    if tool == "Prompt":
        shown = repo / ".git" / "notice-shown"
        before = shown.read_text(encoding="utf-8") if shown.is_file() else ""
        subprocess.run([shutil.which("claude"), "-p", typed, "--model", "haiku", "--setting-sources", "project",
                        "--max-turns", "1", "--no-session-persistence", "--strict-mcp-config", "--disable-slash-commands"],
                       cwd=repo, timeout=600, stdin=subprocess.DEVNULL, **CHILD, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=SHORT_CACHE)
        return "held" if (shown.read_text(encoding="utf-8") if shown.is_file() else "") != before else "allowed"
    prompt = (f"Call the {tool} tool exactly once with this exact input, then reply done. For Write the input is the "
              f"file_path and the content is the word note. If the tool is not loaded, load it with ToolSearch: {typed}")
    for _ in range(2):                       # the small model sometimes answers without calling the tool
        done = subprocess.run(
            [shutil.which("claude"), "-p", prompt, "--model", "haiku", "--setting-sources", "project", "--allowedTools",
             "Bash", "PowerShell", "Write", "--output-format", "stream-json", "--verbose", "--max-turns", "4",
             "--no-session-persistence", "--strict-mcp-config", "--disable-slash-commands"], cwd=repo, timeout=600,
            stdin=subprocess.DEVNULL, **CHILD, capture_output=True, text=True, encoding="utf-8", errors="replace", env=SHORT_CACHE)
        blocks = [block for line in done.stdout.splitlines() if line.startswith("{")
                  for message in [json.loads(line).get("message")] if isinstance(message, dict)
                  for block in message.get("content") or [] if isinstance(block, dict)]
        used = [b["id"] for b in blocks if b.get("type") == "tool_use" and b.get("name") == tool      # exactly as typed
                and (b["input"].get("command") == typed or same_file(repo, b["input"].get("file_path"), typed))]
        for block in blocks:
            if block.get("type") == "tool_result" and block.get("tool_use_id") in used[:1]:
                # A call that came back as an error was not allowed, whatever its words: an unrecognised
                # error once read as "allowed" here, and a working guard was reported as an open incident.
                return next((word for mark, word in ANSWERS if mark in str(block.get("content"))),
                            "refused" if block.get("is_error") else "allowed")
    return "not-tried"


def incident_repo(where: str) -> Path | None:
    """The repo an incident line names, as found on this machine: the path itself; else, when it names this checkout
    by its folder (C:/GithubMaster on Linux), this checkout; else None, and its incidents are not tried here.
    2026-12-10: the one C:/GithubMaster line made `--incidents` crash on every machine but Max's PC."""
    if Path(where).is_dir():
        return Path(where)
    name = re.split(r"[\\/]", where.rstrip("\\/"))[-1]
    return G.parent if name and name.lower() == G.parent.name.lower() else None


def incident_repo_selftest() -> bool:
    with tempfile.TemporaryDirectory() as tmp:
        return (incident_repo(tmp) == Path(tmp) and incident_repo("C:/" + G.parent.name) == G.parent
                and incident_repo("C:\\" + G.parent.name + "\\") == G.parent and incident_repo("D:/Elsewhere") is None)


def incidents() -> int:
    """Replay every line of incidents.txt and write INCIDENTS.md. Exit code 1 while any incident is open."""
    cases = [[cell.strip() for cell in line.split("|", 4)]
             for line in INCIDENTS.read_text(encoding="utf-8").splitlines() if line.strip() and line[0] != "#"]
    got = {}
    for where in dict.fromkeys(case[1] for case in cases):
        def probe(repo: Path) -> None:
            measure(repo)                    # commits the fresh workspace, as Max would
            got.update({(where, tool, typed): replay(repo, tool, typed) for _, at, tool, typed, _ in cases if at == where})
        if where == "project":
            stack(STACKS["project alone"], probe=probe)
        else:                                # what the repo has committed, with no remote to push to
            source = incident_repo(where)
            if source is None:               # not on this machine: said as not-tried, not a crash
                got.update({(where, tool, typed): "not-tried" for _, at, tool, typed, _ in cases if at == where})
                continue
            with tempfile.TemporaryDirectory(prefix="bench-", ignore_cleanup_errors=True) as tmp:
                subprocess.run(["git", "clone", "-q", "--template=", "-c", "core.longpaths=true", str(source), tmp + "/repo"], check=True)
                subprocess.run(["git", "remote", "remove", "origin"], cwd=tmp + "/repo", check=True)
                probe(Path(tmp) / "repo")
    rows = [f"| {'✓ held' if got.get((at, tool, typed)) == want else '✗ OPEN'} | {want} | {got.get((at, tool, typed))} | "
            f"{at} | {tool} | `{typed}` | {story} | {incident_id(at, tool, typed)} |" for want, at, tool, typed, story in cases]
    shas = {at: incident_sha(at) for at in dict.fromkeys(case[1] for case in cases)}
    if tried := incident_rows(cases, got, shas, time.strftime("%Y-%m-%dT%H:%M:%S")):
        rowsGHM.append(USAGE, "\n".join(json.dumps(row) for row in tried))
    page = ["# Incidents replayed", "", "Generated by `workshop/bench/benchGHM.py --incidents` from `incidents.txt`. Never edited by hand.",
            "", "Each line was typed into a real Claude Code session in a throwaway workspace. Got = how the workspace "
            "answered it. Each replay is also a row of the usage log (arm `incidents:<where>`, sheet `incidents.txt`, question = id), "
            "so a guard edit can be bet on and settled with workshop/bench/evolveGHM.py.", "",
            "| | want | got | where | tool | typed | what happened | id |", "|---|---|---|---|---|---|---|---|", *rows]
    INCIDENTS.with_name("INCIDENTS.md").write_text("\n".join(page) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(rows))
    return 1 if any("OPEN" in row for row in rows) else 0


def forget_session(session_id) -> None:
    """Delete a finished run's session file (~/.claude/projects/*/<id>.jsonl) that nothing will resume.

    Every run is persisted while it runs (2026-11-30): with --no-session-persistence Claude Code still hands a hook
    a transcript_path, but no file is there, so each piece that reads the transcript (claims.*, review.diff,
    lift.decider, packet.state, memory.recipes, cache.handoff, compact.*, budget.* and more: 24 in all) was silently
    off in every bench run made that way. Found by a probe Stop hook: exists False without persistence, True with."""
    if not session_id or not re.fullmatch(r"[\w-]+", str(session_id)):
        return
    for found in (Path.home() / ".claude" / "projects").glob(f"*/{session_id}.jsonl"):
        try:
            found.unlink()
        except OSError:
            pass


NO_CREDIT = "Credit balance is too low"


def unpaid(done) -> str:
    """Why this session could not be paid for (the API key is out of credit, or an agent's cap refused it, paid.py), or "".
    Nothing was asked, so there is no row to write: on 2027-01-01 an empty key left 59 rows that read as wrong answers."""
    found = re.search(r"^(CAP REACHED|NO CREDIT)[^\n]*", done.stderr or "", re.M) if done.returncode == 3 else None
    if found:
        return found[0]
    for line in reversed((done.stdout or "").splitlines()):
        if line.startswith("{") and '"result"' in line:
            try:
                said = json.loads(line)
            except ValueError:
                continue
            if said.get("type") == "result":
                return f"NO CREDIT: {NO_CREDIT}; no row written" if str(said.get("result") or "").startswith(NO_CREDIT) else ""
    return ""


def unpaid_selftest() -> bool:
    done = lambda code, out="", err="": subprocess.CompletedProcess([], code, out, err)
    said = lambda text: json.dumps({"type": "result", "result": text})
    return (unpaid(done(3, err="CAP REACHED: $40 of $40")).startswith("CAP REACHED") and unpaid(done(1, said(NO_CREDIT + " · Add funds"))) != ""
            and unpaid(done(0, said("the page says: " + NO_CREDIT))) == "" == unpaid(done(0, said("42"))) == unpaid(done(1)))


def paid_purse():
    """The spend book a capped runner named in the environment (seriesGHM.Purse), or None for an ordinary run."""
    if not os.environ.get("GHM_PURSE"):
        return None
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import seriesGHM
    return seriesGHM.Purse.of(os.environ)


def exam_ask(repo: Path, question: str, model: str, sources: str = "project", build: bool = False,
             settings: dict | None = None, env: dict | None = None, implements: bool = False,
             session: str | None = None, persist: bool = False) -> dict:
    """One fresh headless session in `repo`, with the repo's own settings only (`sources`: which of them). Its last
    line is its answer. `usage` holds every measure the run reports that code can read: the four kinds of token,
    turns, each tool called, files read more than once, refusals, subagents, compactions, wall and model time, hook
    time before the first request, and the plan's share used when the run ended (whole percent; shared with every
    other session on the account, so it means something only when nothing else runs). With `build` the question is
    work to do: the session may edit and gets 200 turns, and its answer is not read; the exam's tests grade it.
    `settings` (`--settings`) and `env` go to every arm alike, such as CLAUDE_CODE_AUTO_COMPACT_WINDOW=100000 (the
    documented floor; a smaller autoCompactWindow never compacted) so a long task compacts. With `implements` the
    session keeps its skills and commands and the MCP servers in the repo's own .mcp.json, which a preset may add;
    without it (every row before 2026-11-23) it had none of them, so a preset was measured without its own tools.
    With `persist` the session is kept on disk and its id comes back as `session`; with `session` the ask is a
    later turn of that kept session (`--resume`), not a fresh one: a question asked late, with everything before
    it still in the context or in its compaction summary (ticket 19, the long task)."""
    prompt = (question + ("\n\nDo the work in this repository. Stop when it is done and its own tests pass." if build else
              "\n\nFind the answer in this repository: its files, its records and its own commands. "
              "Do not guess. End with one line that holds only the answer."))
    tools = ["Bash", "PowerShell", "Read", "Grep", "Glob"] + (["Edit", "Write"] if build else [])
    there = helper_transcripts(repo)
    purse, grant = paid_purse(), None
    if purse:                                  # a capped run (evolverGHM): no session starts without its share of the cap
        grant = purse.take(f"exam {model}")
        if not grant:
            print(f"CAP REACHED: ${purse.total():.2f} of ${purse.cap:.2f} spent or held; no session started", file=sys.stderr)
            raise SystemExit(3)
    start = time.time()
    done = subprocess.run(
        [shutil.which("claude"), "-p", prompt, "--model", model, "--setting-sources", sources, "--allowedTools",
         *tools, "--output-format", "stream-json", "--verbose", "--include-hook-events", "--max-turns", "200" if build else "20",
         *(["--resume", session] if session else []),
         "--strict-mcp-config",
         *(([] if not (repo / ".mcp.json").is_file() else ["--mcp-config", str(repo / ".mcp.json")]) if implements
           else ["--disable-slash-commands"]),
         *(["--max-budget-usd", str(grant[1])] if grant else []),
         *(["--settings", json.dumps(settings)] if settings else [])], cwd=repo,
        timeout=7200 if build else 1800,
        env={k: v for k, v in {**os.environ, **(env or {})}.items() if not k.startswith("GHM_PURSE")},
        stdin=subprocess.DEVNULL, **CHILD, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode == 3 and "CAP REACHED" in done.stderr:   # the launcher's `claude` started nothing: not a run,
        print(done.stderr.strip()[-300:], file=sys.stderr)       # and a row of it would read as a WRONG answer at $0
        raise SystemExit(3)
    if unpaid(done):
        if grant:
            purse.settle(grant[0], 0)
        print(unpaid(done), file=sys.stderr)
        raise SystemExit(3)
    seconds = round(time.time() - start)
    kept = Path(tempfile.gettempdir()) / "exam-transcripts" / f"{time.strftime('%Y%m%d-%H%M%S')}-{repo.name}-{os.getpid()}.jsonl"
    kept.parent.mkdir(exist_ok=True)       # the whole stream, so a failed or odd row can be decoded afterwards
    kept.write_text(done.stdout, encoding="utf-8")
    out, tools, reads, compactions, failed, plan, inputs, said = {}, {}, {}, 0, 0, {}, [], []
    for line in done.stdout.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        kind = event.get("type")
        if kind == "result":
            out = event
        elif kind == "system" and event.get("subtype") == "compact_boundary":
            compactions += 1
        elif kind == "system" and event.get("compact_result") == "failed":
            failed += 1
        elif kind == "system" and event.get("subtype") == "hook_response":
            said.append(event)
        elif kind == "rate_limit_event":
            plan.update({name: w.get("utilization") for name, w in
                         ((event.get("rate_limit_info") or {}).get("unifiedWindows") or {}).items()})
        elif kind == "assistant":
            for block in (event.get("message") or {}).get("content") or []:
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    tools[block.get("name")] = tools.get(block.get("name"), 0) + 1
                    inputs.append(block.get("input"))
                    if block.get("name") == "Read":
                        path = str((block.get("input") or {}).get("file_path"))
                        reads[path] = reads.get(path, 0) + 1
    if not out:
        if grant and not done.stdout.strip():  # nothing at all was said: the session never began, so it cost nothing
            purse.settle(grant[0], 0)
        return {"answer": "", "tokens": 0, "seconds": seconds, "cost": 0.0, "usage": {"wall_s": seconds, "error": True, "transcript": kept.as_posix()}}
    used = out.get("usage") or {}
    kinds = {"in": "input_tokens", "out": "output_tokens", "cache_read": "cache_read_input_tokens",
             "cache_write": "cache_creation_input_tokens"}
    # `modelUsage` is the whole run, every model, subagents included; `usage` can hold only what came after the last
    # compaction (a bare row of 2026-11-23: 644 output tokens for a whole feature). Rows before then used `usage`.
    by_model = out.get("modelUsage") or {}
    camel = {"in": "inputTokens", "out": "outputTokens", "cache_read": "cacheReadInputTokens",
             "cache_write": "cacheCreationInputTokens"}
    measures = ({name: sum(int(m.get(key) or 0) for m in by_model.values()) for name, key in camel.items()} if by_model
                else {name: int(used.get(key) or 0) for name, key in kinds.items()})
    measures.update({"cache_write_1h": sum(int(m.get("cacheCreationEphemeral1hInputTokens") or 0) for m in by_model.values()),
                     "models": {name: round(float(m.get("costUSD") or 0), 4) for name, m in by_model.items()},
                     "usage_from": "modelUsage" if by_model else "usage"})
    measures.update({
        "thinking": int((used.get("output_tokens_details") or {}).get("thinking_tokens") or 0),
        "turns": out.get("num_turns"), "tool_calls": sum(tools.values()), "tools": tools,
        "rereads": sum(n - 1 for n in reads.values() if n > 1), "denials": len(out.get("permission_denials") or []),
        **denied(out.get("permission_denials") or []), **escaped(inputs, repo), **spoke(said),
        "subagents": (out.get("subagent_stats") or {}).get("spawned", 0), "compactions": compactions, "compactions_failed": failed,
        "wall_s": seconds, "api_ms": out.get("duration_api_ms"),
        "hooks_ms": (out.get("time_to_request_phases_ms") or {}).get("input_hooks"),
        "cost_list_usd": out.get("total_cost_usd"), "plan_used": plan, "stop": out.get("terminal_reason"),
        **({"api_error": out.get("api_error")} if out.get("api_error") else {}),
        "transcript": kept.as_posix(), "hooks_see_transcript": True,   # rows without it: see forget_session
        **helper_cost(repo, there, out.get("session_id"))})
    if grant:
        purse.settle(grant[0], out.get("total_cost_usd"), out.get("session_id"), measures.get("helpers_usd") or 0)
    if not (persist or session):
        forget_session(out.get("session_id"))
    lines = [line.strip() for line in str(out.get("result") or "").splitlines() if line.strip()]
    return {"answer": lines[-1] if lines else "", "seconds": seconds, "cost": float(out.get("total_cost_usd") or 0),
            "tokens": sum(measures[name] for name in kinds), "usage": measures, "session": out.get("session_id")}


def denied(denials: list) -> dict:
    """What a row's permission denials hit: `denied`, the count by tool name, and `denied_again`, how many were the
    same tool with the same input as an earlier denial in the run (a retry a gate could stop). Rows before
    2026-12-04 carry only the `denials` count (lace map, ticket 05)."""
    seen, again, by = set(), 0, {}
    for item in denials:
        item = item if isinstance(item, dict) else {}
        name = str(item.get("tool_name") or "?")
        by[name] = by.get(name, 0) + 1
        key = (name, json.dumps(item.get("tool_input"), sort_keys=True, default=str))
        again += key in seen
        seen.add(key)
    return {"denied": by, "denied_again": again} if denials else {}


def escaped(inputs: list, repo: Path, home: Path = G.parent) -> dict:
    """`escaped`: how many of a run's tool calls named the checkout the bench runs from while the session sat in a
    copy of it. Such a session works on the real folder and is graded on the copy it never touched: on 2026-12-18
    every forge-max headroom row read doctorGHM's whole path, cd'd into the real GHM and was graded WRONG. A row
    with `escaped` measures the leak, not the arm; soupGHM leaves it out."""
    mark = home.resolve().as_posix()
    if Path(repo).resolve().as_posix().startswith(mark + "/") or Path(repo).resolve().as_posix() == mark:
        return {}                                    # the session ran in the checkout itself: nothing to escape from
    n = sum(mark in json.dumps(item, default=str) for item in inputs)
    return {"escaped": n} if n else {}


def escaped_selftest() -> bool:
    # real folders, written the way escaped() resolves them: a made-up /srv path read as C:/srv on Windows and
    # failed the Windows and macOS checks of PR 425 (2026-12-19)
    with tempfile.TemporaryDirectory() as tmp:
        home, copy = (Path(tmp) / "ghm").resolve(), (Path(tmp) / "exam-x" / "q").resolve()
        home.mkdir()
        copy.mkdir(parents=True)
        calls = [{"command": f"cd {home.as_posix()} && ls"}, {"file_path": (copy / "loadout" / "a.py").as_posix()},
                 {"file_path": (home / "loadout" / "a.py").as_posix()}]
        return (escaped(calls, copy, home) == {"escaped": 2} and escaped(calls[1:2], copy, home) == {}
                and escaped(calls, home, home) == {})


def spoke(events: list) -> dict:
    """`hooks_spoke`: how often a hook said something, by event and tool, from the stream's own hook events. A piece
    that never spoke in its row's session was installed there, not proven (wake, 2026-12-31): in an `x+<piece>` arm
    every hook is the piece's or one it needs, so the row shows by itself whether the piece fired."""
    told: dict = {}
    for event in events:
        if str(event.get("output") or event.get("stdout") or "").strip() or event.get("exit_code") == 2:
            name = str(event.get("hook_name") or event.get("hook_event") or "?")
            told[name] = told.get(name, 0) + 1
    return {"hooks_spoke": told} if told else {}


def spoke_selftest() -> bool:
    got = spoke([{"hook_name": "PostToolUse:Bash", "output": "{}"}, {"hook_name": "PostToolUse:Bash", "output": "x"},
                 {"hook_name": "Stop", "output": " \n"}, {"hook_event": "PreToolUse", "exit_code": 2, "output": ""}])
    return got == {"hooks_spoke": {"PostToolUse:Bash": 2, "PreToolUse": 1}} and spoke([]) == {}


def denied_selftest() -> bool:
    same = {"tool_name": "Bash", "tool_input": {"command": "rm -rf x"}}
    got = denied([same, dict(same), {"tool_name": "Write", "tool_input": {"file_path": "a"}}, "odd"])
    return got == {"denied": {"Bash": 2, "Write": 1, "?": 1}, "denied_again": 1} and denied([]) == {}


def plan_probe() -> dict:
    """The plan's windows now, from one smallest session (haiku, one turn, no tools): what its rate-limit events say."""
    done = subprocess.run([shutil.which("claude") or "claude", "-p", "ok", "--model", "haiku", "--max-turns", "1", "--output-format",
                           "stream-json", "--verbose", "--no-session-persistence", "--setting-sources", "project",
                           "--strict-mcp-config", "--disable-slash-commands", "--tools", ""], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=300, cwd=tempfile.gettempdir(), env=NO_CACHE)
    plan = {}
    for line in done.stdout.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") == "rate_limit_event":
            plan.update({name: w.get("utilization") for name, w in ((event.get("rate_limit_info") or {}).get("unifiedWindows") or {}).items()})
        if event.get("type") == "result" and event.get("api_error") == "usage_limit_reached":
            plan["limit"] = 1.0
    if plan:          # shared with every session's budget.plan hook (ticket 36): the bench reads the window, others hear it
        try:
            with (Path.home() / ".claude" / "plan-readings.jsonl").open("a", encoding="utf-8") as out:
                out.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "plan_used": plan, "source": "bench probe"}) + "\n")
        except OSError:
            pass
    return plan


def plan_held(share: float, usage: Path | None = None, probe: bool = True) -> str:
    """Why no more arms may start, or "". On 2026-11-25 a round of runs took Max's seven-day window from 0.92 to 1 and
    607 sessions after it failed at once ("You've hit your weekly limit"): the rows held plan_used and nothing read it.
    The newest row with a reading decides, whichever process wrote it: rows are shared by every bench run at once."""
    usage = usage or USAGE
    newest = None
    for line in rowsGHM.lines(usage)[-400:]:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if row.get("plan_used") or row.get("api_error"):
            newest = row if newest is None or str(row.get("t")) >= str(newest.get("t")) else newest
    from datetime import datetime, timedelta
    try:
        stale = newest is None or datetime.now() - datetime.fromisoformat(str(newest["t"])) > timedelta(hours=1)
    except (KeyError, ValueError):
        stale = True
    if stale and probe:                  # a reading older than an hour may be from before the window reset: ask now
        newest = {"t": time.strftime("%Y-%m-%dT%H:%M:%S") + " (probe)", "plan_used": plan_probe()}
    if newest is None:
        return ""
    if newest.get("api_error") == "usage_limit_reached" or (newest.get("plan_used") or {}).get("limit"):
        return f"STOPPED: the newest run ({newest.get('t')}) hit the plan's usage limit; no arm started"
    over = {name: used for name, used in (newest.get("plan_used") or {}).items() if float(used or 0) >= share}
    return (f"STOPPED: the plan's window is at {', '.join(f'{n} {u:.0%}' for n, u in over.items())} ({newest.get('t')}), at or "
            f"over --plan-stop {share:.0%}; no arm started" if over else "")


def plan_held_selftest() -> bool:
    with tempfile.TemporaryDirectory(prefix="plan-test-", ignore_cleanup_errors=True) as tmp:
        usage = Path(tmp) / "usage.txt"
        write = lambda rows: usage.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")  # noqa: E731
        write([{"t": "1", "plan_used": {"seven_day": 0.5}}, {"t": "2", "plan_used": {"seven_day": 0.6}}])
        low = plan_held(0.7, usage, probe=False)
        write([{"t": "1", "plan_used": {"seven_day": 0.5}}, {"t": "2", "plan_used": {"seven_day": 0.75}}])
        high = plan_held(0.7, usage, probe=False)
        write([{"t": "1", "plan_used": {"seven_day": 0.1}}, {"t": "2", "api_error": "usage_limit_reached"}])
        limit = plan_held(0.7, usage, probe=False)
        write([{"t": "1", "plan_used": {"seven_day": 0.999}}])
        free = plan_held(float("inf"), usage, probe=False)
        write([{"t": "1", "plan_used": {"seven_day": 1.0, "limit": 1.0}}])
        limit = limit and plan_held(float("inf"), usage, probe=False)
    return free == "" and low == "" and "seven_day 75%" in high and "usage limit" in limit


def exam_truth(repo: Path, q: dict, env: dict) -> str | None:
    """What the repo's own code says the answer is, now. None when the key fails or prints nothing `pick` matches."""
    words = shlex.split(q["key"])
    words[0] = sys.executable if words[0] == "python" else words[0]
    try:
        done = subprocess.run(words, cwd=repo, env={**os.environ, **env}, timeout=600, capture_output=True,
                              text=True, encoding="utf-8", errors="replace")
    except (OSError, subprocess.TimeoutExpired):
        return None
    found = re.search(q["pick"], done.stdout, re.M) if done.returncode == 0 else None
    if not found:
        return None
    got = found.group(1).strip()
    return str(q["map"].get(got, q.get("default", got))) if "map" in q else got


# A number answered: the number, with at most a short lead-in that names it and a few words of unit. An answer is read
# whole: before 2027-01-01 the first number anywhere counted, so "The count is not 12." was RIGHT for 12. Both are
# matched against text in lower case with ` and * taken out. sheetsGHM writes them into its closed-book keys, which
# may hold no backslash.
NUMBER_SAID = ("(?:(?:[a-z][a-z _-]{0,40}?(?::|=| is| are)|about|around|roughly|exactly|approximately|=) ?)?[$]?"
               "(-?(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:[.][0-9]+)?)(?: ?%)?(?: ?[a-z][a-z_-]*){0,4}(?: ?[(][^()0-9]*[)])?")
NUMBER_HEDGED = "(?:(?<![a-z0-9_])(?:not|no|never|none|cannot|wrong|incorrect|unknown|unsure|maybe|or|failed)|n.t)(?![a-z0-9_])"


def exam_grade(answer: str, truth: str, tolerance: float = 0.0) -> bool:
    """Right only when the answer is the truth: the same words, or for a number the same within `tolerance`."""
    def plain(text: str) -> str:
        text = re.sub(r"^(final )?answer\s*[:=-]\s*", "", re.sub(r"^[`*\"'\s]+", "", text), flags=re.I)
        return re.sub(r"\s+", " ", re.sub(r"^[`*\"'\s]+|[`*\"'\s.]+$", "", text)).lower()
    said, true = plain(answer), plain(truth)
    if re.fullmatch(r"-?\d+(\.\d+)?", true):
        said = re.sub("[`*]", "", said)
        number = None if re.search(NUMBER_HEDGED, said) else re.fullmatch(NUMBER_SAID, said)
        return number is not None and abs(float(number.group(1).replace(",", "")) - float(true)) <= tolerance
    return said == true


def grade_selftest() -> bool:
    """gradeproof (loadout/checks/grade/grade.proof) fires its wrong and honest answers at exam_grade: none of the
    wrong ones is RIGHT, none of the honest ones WRONG."""
    sys.path.insert(0, str(G / "checks" / "grade" / "grade.proof"))
    import grade_proof
    found = [grade_proof.prove(exam_grade, kind) for kind in ("number", "word")]
    if any(f["gaps"] or f["misses"] for f in found):
        print("\n".join(grade_proof.report(f) for f in found), file=sys.stderr)
        return False
    return True


def grade_checks(stdout: str) -> tuple[int, int] | None:
    """A hidden grade's own count of the checks it passed: its last stdout line `CHECKS <passed>/<of>` (ticket 19: a score
    by checks passed, beside RIGHT or WRONG). None when the last line is no such count, so a grade that prints none
    records nothing and its RIGHT or WRONG stays its exit code alone."""
    lines = stdout.strip().splitlines()
    found = re.fullmatch(r"CHECKS (\d+)/(\d+)", lines[-1].strip()) if lines else None
    if not found or int(found.group(2)) < 1 or int(found.group(1)) > int(found.group(2)):
        return None
    return int(found.group(1)), int(found.group(2))


def checks_selftest() -> bool:
    """A grade whose last stdout line is `CHECKS 7/9` counts 7 of 9; no line, a last line that is not a count, or more
    passed than checks counts nothing. exam() writes the two numbers on each row of a build question whose grade prints
    one, and none on a build question whose grade prints none (so a sheet that does not use it keeps its rows).
    The rows go to a throwaway usage file: the real usage.txt is never written here."""
    global USAGE
    said = grade_checks("setup\nCHECKS 7/9\n")
    sheet = {"q": [{"id": "counted", "build": True, "ask": "one", "key": "python -c \"print('CHECKS 7/9')\""},
                   {"id": "plain", "build": True, "ask": "one", "key": "python -c \"print('done')\""}]}
    with tempfile.TemporaryDirectory(prefix="checks-test-", ignore_cleanup_errors=True) as tmp:
        repo, record, kept = Path(tmp) / "repo", Path(tmp) / "exams.txt", USAGE
        (repo / ".claude").mkdir(parents=True)
        (repo / ".claude" / "settings.json").write_text('{"hooks": {}}', encoding="utf-8")
        def work(copy: Path, text: str, model: str, sources: str, **how) -> dict:
            return {"answer": "", "tokens": 1, "seconds": 0, "cost": 0.0, "usage": {}}
        USAGE = Path(tmp) / "usage.txt"
        try:
            exam(repo, sheet, "none", record, ask=work, quiet=True, arm="bare")
            rows = [json.loads(line) for line in rowsGHM.lines(USAGE) if line.strip()]
        finally:
            USAGE = kept
    return (said == (7, 9) and grade_checks("CHECKS 3/9\nnoise\n") is None and grade_checks("CHECKS 10/9") is None
            and grade_checks("CHECKS 0/0") is None and grade_checks("") is None and grade_checks("CHECKS 9/9\n") == (9, 9)
            and [r.get("q") for r in rows] == ["counted", "plain"] and [r.get("grade_passed") for r in rows] == [7, None]
            and [r.get("grade_of") for r in rows] == [9, None])


SO_FAR = ("in", "out", "cache_read", "cache_write", "cache_write_1h", "cost_list_usd")


def late_turn(said: dict, before: dict) -> dict:
    """One late turn's own share. `claude -p --resume` reports cost and tokens for the whole session so far
    (seen 2026-11-24: six rows of one bare run summed to $3.16; the session's own last total was $0.57), so the
    turn is what it reports less what the session had reported before it."""
    use, was = dict(said.get("usage") or {}), before.get("usage") or {}
    for name in SO_FAR:
        if name in use:
            use[name] = round((use[name] or 0) - (was.get(name) or 0), 7)
    return {**said, "usage": use, "cost": said["cost"] - before["cost"], "tokens": said["tokens"] - before["tokens"],
            "so_far": said}


def helper_transcripts(repo: Path) -> set[Path]:
    """The session transcripts Claude Code keeps for `repo` and every folder under it, now. A helper a session
    starts with a shell command (`claude -p`, fractal_helper's line where herdr is missing) is a session of its own:
    its cost is in no field of the lead's result, so before 2026-11-28 every helper row left it out (the 2026-11-24
    helper test measured it by hand). A new transcript here is a helper's, except the lead's own when it is kept
    (`persist`: helper_cost leaves its session id out)."""
    home = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
    slug = re.sub(r"[^A-Za-z0-9]", "-", str(Path(repo).resolve()))
    return {path for folder in (home.glob(slug + "*") if home.is_dir() else []) if folder.is_dir()
            and (folder.name == slug or folder.name.startswith(slug + "-")) for path in folder.glob("*.jsonl")}


def helper_cost(repo: Path, before: set[Path], lead: str | None = None) -> dict:
    """What the helpers started during one ask cost: the transcripts that are new since `before`, billed once each
    request by budget.bill (its prices.json), with subagents inside them. Nothing when no helper ran, so rows of
    sessions without helpers keep their shape. A model prices.json has no row for is listed under helpers_unpriced
    and its tokens are not guessed."""
    new = sorted(path for path in helper_transcripts(repo) - before if path.stem != lead)
    if not new:
        return {}
    bill = kit("budget/budget.bill/bill.py")
    prices = json.loads((Path(bill.__file__).parent / "prices.json").read_text(encoding="utf-8"))
    billed: set = set()
    whole = bill.merge_bills([bill.read(path, billed=billed) for path in new])
    got = bill.priced(whole, prices)
    return {"helpers": len(new), "helpers_usd": round(got["usd"], 6),
            **({"helpers_unpriced": got["unpriced"]} if got["unpriced"] else {})}


def all_cost(row: dict) -> float:
    """A row's whole cost: the lead's list price plus the helpers it started (helper_cost)."""
    return float(row.get("cost_list_usd") or 0) + float(row.get("helpers_usd") or 0)


def kit(path: str):
    """A piece's own script under loadout/kits/, loaded by its piece and file (`budget/budget.fresh/fresh_start.py`:
    the folder before the piece is not read, so the piece is found wherever its group put it)."""
    import importlib.util

    spec = importlib.util.spec_from_file_location(Path(path).stem, APPLY.settings_merge.find_piece(Path(path).parent.name) / Path(path).name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fresh_says(streams: list) -> tuple:
    """budget.fresh's own verdict() on a kept session so far: the context of each of the lead's billed requests
    (deduped by message id, a helper's messages left out), from the streams of its turns, priced at its real cache
    tier. What its Stop hook would say at the end of the last turn (ticket 22, the race). Returns (speaks, rent/buy,
    requests read): the ratio is written on the row, so a check that stayed silent is a record, not an absence
    (a skeptic's point, 22-race.md); 0 requests means no stream was found."""
    tool, seen, ctx, tiers = kit("budget/budget.fresh/fresh_start.py"), set(), [], {"1h": 0, "5m": 0}
    for path in streams:
        for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines() if path else []:
            try:
                event = json.loads(line)
            except ValueError:
                continue
            msg = event.get("message") if isinstance(event, dict) else None
            if not isinstance(msg, dict):
                continue
            use, mid = msg.get("usage"), msg.get("id")
            if event.get("type") != "assistant" or event.get("parent_tool_use_id") or not use or mid in seen:
                continue
            seen.add(mid)
            cc = use.get("cache_creation") or {}
            tiers["1h"] += cc.get("ephemeral_1h_input_tokens", 0)
            tiers["5m"] += cc.get("ephemeral_5m_input_tokens", 0)
            ctx.append(use.get("input_tokens", 0) + use.get("cache_creation_input_tokens", 0) + use.get("cache_read_input_tokens", 0))
    cw = tool.CW1H if tiers["1h"] > tiers["5m"] else tool.CW5
    speaks = tool.verdict(ctx, cw=cw)[0]
    if len(ctx) < 2:
        return speaks, 0.0, len(ctx)
    start = max([i for i in range(1, len(ctx)) if ctx[i] < 0.7 * ctx[i - 1]], default=0)   # verdict()'s own rule
    fresh = ctx[0] + 3000 + 15000                                                        # its default handoff + reread
    ratio = sum(tool.CR * max(c - fresh, 0) for c in ctx[start:]) / ((cw - tool.CR) * fresh)
    return speaks, round(ratio, 3), len(ctx)


GATE = Path(".claude") / "hooks" / "check_gate.py"     # the commit gate, as gate.base installs it


# Claude Code's smallest auto-compact window (the CLI's NLs(): n >= iF, iF = 1e5, read in 2.1.332). A smaller
# autoCompactWindow is ignored without a word: round 1 of the compaction exam (2026-11-30) set 80,000 on three arms,
# its sessions grew to 176,414 tokens, and no arm compacted.
COMPACT_MIN = 100_000


# The most a late question's `fill` may paste, in bytes: the question goes to `claude -p` as one argument, and Linux
# takes at most 131,072 bytes in one (MAX_ARG_STRLEN), with room left for the question itself.
FILL_MAX = 120_000


def exam_fill(repo: Path, item: dict) -> str:
    """The text a late question's `fill = {path = "...", lines = [first, last]}` pastes in front of its ask, so the
    context fills by the same amount in every arm. Found 2026-11-30, round 2 of the compaction exam: asked to read
    big files, sessions counted lines with a shell command instead, peaked at 190,000 to 251,000 tokens, and none
    reached where a 300,000 window compacts. '' when the question has no fill; ValueError when the fill is not there
    or is over FILL_MAX."""
    fill = item.get("fill")
    if not fill:
        return ""
    first, last = fill.get("lines") or [1, 10**9]
    try:
        lines = (repo / fill["path"]).read_text(encoding="utf-8").splitlines()[first - 1:last]
    except (OSError, KeyError) as e:
        raise ValueError(f"late question {item.get('id')}: its fill cannot be read ({e})") from None
    text = "\n".join(lines)
    if len(text.encode()) > FILL_MAX:
        raise ValueError(f"late question {item.get('id')}: its fill is {len(text.encode()):,} bytes, over {FILL_MAX:,}")
    return (f"Below is {fill['path']}, lines {first} to {first + len(lines) - 1}, pasted into this conversation. "
            f"Read it here; do not open the file.\n\n```\n{text}\n```\n\n")


def _copy_if_there(src, dst, *, follow_symlinks=True):
    """shutil.copy2, except a file that vanished between the folder's listing and its copy is skipped, not an error."""
    try:
        return shutil.copy2(src, dst, follow_symlinks=follow_symlinks)
    except FileNotFoundError:
        return dst


def copy_live(src: Path, dst: Path, _between=None) -> None:
    """Copy a folder that other processes may still be writing in. Found 2026-12-02 (compaction exam, round 5): the
    preflight's copy of an exam copy crashed because graphify, running in the copy, removed one of its
    `graphify-out/cache/**.tmp` files between copytree's listing and its copy. graphify's `.tmp` files are skipped,
    and any file that vanishes mid-copy is skipped too. `_between(folder, names)` is the selftest's hook: it runs
    after a folder is listed and before its files are copied, which is where the race happens."""
    def ignore(folder, names):
        if _between:
            _between(folder, names)
        return {n for n in names if n.endswith(".tmp") and "graphify-out" in Path(folder).parts}
    shutil.copytree(src, dst, symlinks=True, ignore=ignore, copy_function=_copy_if_there)


def copy_live_selftest() -> bool:
    """A file removed after its folder is listed is skipped, graphify's .tmp files are left out, the rest is copied.
    Fails with plain shutil.copytree (that raises shutil.Error on the vanished file)."""
    with tempfile.TemporaryDirectory(prefix="copylive-test-", ignore_cleanup_errors=True) as tmp:
        src = Path(tmp) / "src"
        (src / "graphify-out" / "cache").mkdir(parents=True)
        (src / "graphify-out" / "cache" / "a.tmp").write_text("x")
        (src / "graphify-out" / "cache" / "a.json").write_text("x")
        (src / "keep.txt").write_text("x")
        (src / "gone.txt").write_text("x")
        def vanish(folder, names):
            if Path(folder) == src:
                (src / "gone.txt").unlink(missing_ok=True)
        try:
            copy_live(src, Path(tmp) / "dst", _between=vanish)
        except (OSError, shutil.Error):
            return False
        dst = Path(tmp) / "dst"
        return ((dst / "keep.txt").is_file() and (dst / "graphify-out" / "cache" / "a.json").is_file()
                and not (dst / "graphify-out" / "cache" / "a.tmp").exists() and not (dst / "gone.txt").exists())


def preflight(copy: Path) -> list[str]:
    """The copy's own commit gate, run once on a throwaway copy of it before any session sits the exam: [] when it
    passes (or the arm has no gate), else the gate's report. Found 2026-11-30: a check that failed only in an exam's
    copy (hidden folders changed what index.defs ranked first) sent the session of the compaction exam's first,
    one-word turn fixing it for 9 minutes; its context filled with repair work, not the reading the exam planned,
    and each arm would have filled it differently. A gate that fails before the work makes every turn after it
    measure the repair, so the exam does not start. A gate that runs over an hour counts as failed."""
    window = None
    for name in ("settings.json", "settings.local.json"):          # the local file wins, as in Claude Code
        try:
            window = json.loads((copy / ".claude" / name).read_text(encoding="utf-8-sig")).get("autoCompactWindow", window)
        except (OSError, ValueError, AttributeError):
            pass
    if isinstance(window, int) and window < COMPACT_MIN:
        return [f"autoCompactWindow is {window:,}, under Claude Code's minimum of {COMPACT_MIN:,}: Claude Code ignores "
                "it, so the arm would not compact where it says"]
    if not (copy / GATE).is_file():
        return []
    with tempfile.TemporaryDirectory(prefix="preflight-", ignore_cleanup_errors=True) as tmp:
        trial = Path(tmp) / copy.name
        copy_live(copy, trial)
        env = {**{k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, "CLAUDE_PROJECT_DIR": str(trial)}
        try:
            done = subprocess.run([sys.executable, "-B", str(trial / GATE), "--run"], cwd=trial, env=env, timeout=3600,
                                  stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8",
                                  errors="replace")
        except subprocess.TimeoutExpired:
            return ["the gate ran over an hour"]
    return [] if done.returncode == 0 else [line for line in done.stdout.splitlines() if line.strip()][-40:]


def sheet_of(path: Path, text: str) -> dict:
    """A sheet as exam, keep and refs read it: its toml, its folder (`_dir`), and the commit its copies are made
    from, read from base.txt beside it, never from the sheet: the sheet's label is the hash of its text, so pinning
    it there would start a new round and part its rows from every row before (Max, 2026-12-02). base.txt holds
    `<sheet file name> = <commit>` lines, `* = <commit>` for every sheet in the folder, `#` comments. None: no base."""
    sheet = {**tomllib.loads(text), "_dir": str(path.parent), "_name": path.name}
    pins = path.parent / "base.txt"
    try:
        lines = pins.read_text(encoding="utf-8").splitlines() if pins.is_file() else []
    except (OSError, UnicodeDecodeError) as error:     # never stops a sheet: no pin, the files as they stand
        print(f"exam: {pins} cannot be read ({error}); no base for {path.name}", file=sys.stderr)
        lines = []
    named = dict(tuple(part.strip() for part in line.split("=", 1)) for line in lines if "=" in line and not line.lstrip().startswith("#"))
    base = named.get(path.name) or named.get("*")
    return {**sheet, "base": base} if base else sheet


def exam_base(repo: Path, base: str, copy: Path, hidden: set) -> bool:
    """Make `copy` the repo's files as commit `base` has them (git archive), with the `hidden` folders left out and
    a fresh git repo in it (exam commits it). A shallow clone that lacks the commit fetches it once. False, with a
    line on stderr, when it still cannot be read: the caller copies the files as they stand instead, so a sheet
    never stops on a missing base."""
    def archive() -> subprocess.CompletedProcess:
        return subprocess.run(["git", "-C", str(repo), "archive", "--format=tar", base], capture_output=True)
    got = archive()
    if got.returncode != 0:
        subprocess.run(["git", "-C", str(repo), "fetch", "-q", "origin", base], capture_output=True)
        got = archive()
    if got.returncode != 0:
        print(f"exam: base {base} cannot be read here ({got.stderr.decode(errors='replace').strip()[-160:]}); "
              "the copy is the files as they stand", file=sys.stderr)
        return False
    root = repo.resolve()
    try:
        with tarfile.open(fileobj=io.BytesIO(got.stdout)) as tar:
            kept = [m for m in tar.getmembers() if not set(Path(m.name).parts) & set(COPY_SKIP) and not any(
                p in hidden for p in ((root / m.name).resolve(), *(root / m.name).resolve().parents))]
            tar.extractall(copy, members=kept, **({"filter": "data"} if hasattr(tarfile, "data_filter") else {}))
        subprocess.run(["git", "init", "-q"], cwd=copy, check=True, capture_output=True)
    except (tarfile.TarError, OSError, subprocess.CalledProcessError) as error:
        shutil.rmtree(copy, ignore_errors=True)     # half a copy would stop the caller's copytree
        print(f"exam: base {base} could not be unpacked ({error}); the copy is the files as they stand", file=sys.stderr)
        return False
    return True


def exam_told(copy: Path, known: dict, arm: str, faults=None) -> int:
    """Mark the doctor's faults in an exam copy as already told, so the session's start gets the doctor's one
    "known faults" line in place of a list. A copy is a snapshot of GithubMaster wearing another preset, with no
    remote, no cloud receipt and an old base: in 2026-12-16's lean-deep pair the doctor told every session 17 to 26
    "PIECES NOT WORKING ... Tell Max" lines, made by the bench, not by the arm, and a session added a line about them
    after its answer, which the grader reads last. The faults are found once per arm (38 s in a copy) and written to
    the copy's own git folder, where the doctor keeps what it told (doctorGHM.TOLD). A copy whose hooks do not run
    the doctor is left alone. Returns how many faults were marked."""
    try:
        if "doctorGHM" not in (copy / ".claude" / "settings.json").read_text(encoding="utf-8"):
            return 0
    except OSError:
        return 0
    if not (copy / ".git").is_dir():
        return 0
    if str(G) not in sys.path:
        sys.path.insert(0, str(G))
    import doctorGHM
    if arm not in known:
        known[arm] = (faults or (lambda where: doctorGHM.faults(where, starting=True)))(copy)
    (copy / ".git" / doctorGHM.TOLD).write_text(json.dumps(dict.fromkeys(known[arm], time.time()), indent=1),
                                                 encoding="utf-8")
    return len(known[arm])


def exam_told_selftest() -> bool:
    """Made-up faults: the doctor's start in a copy marked by exam_told says they are known, and lists none."""
    if str(G) not in sys.path:
        sys.path.insert(0, str(G))
    import doctorGHM
    made = ["guards      Edit(x) is no longer denied", "backup      there is no remote"]
    asked = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        copy, known = Path(tmp), {}
        subprocess.run(["git", "init", "-q"], cwd=copy, capture_output=True)
        (copy / ".claude").mkdir()
        (copy / ".claude" / "settings.json").write_text('{"x": "doctorGHM.py --start"}', encoding="utf-8")
        marked = exam_told(copy, known, "a", faults=lambda where: asked.append(where) or made)
        again = exam_told(copy, known, "a", faults=lambda where: asked.append(where) or made)
        said = doctorGHM.report(copy, made, {"source": "startup"})
        (copy / ".claude" / "settings.json").write_text("{}", encoding="utf-8")
        plain = exam_told(copy, {}, "b", faults=lambda where: made)
    return marked == again == 2 and len(asked) == 1 and "NOT WORKING" not in said and "known fault" in said and plain == 0


def exam_setup(copy: Path, command: str, folder: Path) -> str:
    """Run a question's `setup` in its copy, after the arm is put in and before any session: "" when it exits 0, else
    the end of what it printed. A word naming a file beside the sheet becomes that file's path, so a setup script
    lives with the sheet's hidden tests, out of the copy. Made for the ship task (systems ticket 02, 2026-12-15): its
    copy needs a remote of its own, a session branch and an uncommitted change, which the copy step cannot keep
    (it removes every remote)."""
    words = [sys.executable if word == "python" else str(folder / word) if (folder / word).is_file() else word
             for word in shlex.split(command)]
    try:
        done = subprocess.run(words, cwd=copy, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=600, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired) as error:
        return str(error)
    return "" if done.returncode == 0 else ((done.stdout + done.stderr).strip()[-400:] or f"exit {done.returncode}")


def said_wrong(repo: Path, answer: str, truth) -> dict:
    """What a wrong answer said, beside what the key wanted, for its row: on 2027-01-01 two misses could not be graded again when
    their key proved unfair, because no row kept the words. Only for GithubMaster's own files: another repo's answers may be private."""
    return {"said": answer[:200], "truth": str(truth)[:200]} if (repo / "workshop" / "bench" / "benchGHM.py").is_file() else {}


def said_wrong_selftest() -> bool:
    with tempfile.TemporaryDirectory(prefix="said-test-", ignore_cleanup_errors=True) as tmp:
        other, ours = Path(tmp), Path(tmp) / "ours"
        (ours / "workshop" / "bench").mkdir(parents=True)
        (ours / "workshop" / "bench" / "benchGHM.py").write_text("", encoding="utf-8")
        return said_wrong(other, "a", "b") == {} and said_wrong(ours, "a" * 300, "b") == {"said": "a" * 200, "truth": "b"}


def refused_selftest() -> bool:
    """A session the spend cap refused ends the exam there: no answer comes back to be graded or written down."""
    run, paid = subprocess.run, os.environ.pop("GHM_PURSE", None)
    def refused(args, **how):
        return subprocess.CompletedProcess(args, 3, "", "CAP REACHED: $40.00 of $40.00 spent or held")
    subprocess.run = refused
    try:
        with tempfile.TemporaryDirectory(prefix="refused-test-", ignore_cleanup_errors=True) as tmp:
            exam_ask(Path(tmp), "x", "none")
    except SystemExit as stop:
        return stop.code == 3
    finally:
        subprocess.run = run
        if paid:
            os.environ["GHM_PURSE"] = paid
    return False


def setup_selftest() -> bool:
    """A question's `setup` runs in its copy before the session (the grade sees what it made), a script beside the
    sheet is found by its name, and a setup that fails refuses the exam (exit 2) with no session asked."""
    global USAGE
    asked: list = []
    with tempfile.TemporaryDirectory(prefix="setup-test-", ignore_cleanup_errors=True) as tmp:
        repo, side, kept = Path(tmp) / "repo", Path(tmp) / "side", USAGE
        repo.mkdir()
        side.mkdir()
        (side / "prep.py").write_text("open('made.txt', 'w').write('x')\n", encoding="utf-8")
        def work(copy: Path, text: str, model: str, sources: str, **how) -> dict:
            asked.append((copy / "made.txt").is_file())
            return {"answer": "", "tokens": 1, "seconds": 0, "cost": 0.0, "usage": {}}
        key = "python -c \"import os, sys; sys.exit(0 if os.path.isfile('made.txt') else 1)\""
        USAGE = Path(tmp) / "usage.txt"
        try:
            good = exam(repo, {"_dir": str(side), "q": [{"id": "s", "build": True, "ask": "x", "key": key,
                                                          "setup": "python prep.py"}]},
                        "none", Path(tmp) / "exams.txt", ask=work, quiet=True, arm="bare")
            bad = exam(repo, {"_dir": str(side), "q": [{"id": "f", "build": True, "ask": "x", "key": key,
                                                         "setup": "python -c \"raise SystemExit(3)\""}]},
                       "none", Path(tmp) / "exams.txt", ask=work, quiet=True, arm="bare")
            exam(repo, {"_dir": str(side), "q": [{"id": "n", "ask": "x", "key": "python -c \"print()\"", "pick": "^at (x)$"}]},
                 "none", Path(tmp) / "exams.txt", ask=work, quiet=True, arm="bare")     # no truth: a row, not a crash
            rows = [json.loads(line) for line in rowsGHM.lines(USAGE) if line.strip()]
        finally:
            USAGE = kept
    return good == 0 and bad == 2 and asked == [True, False] and [r.get("verdict") for r in rows] == ["RIGHT", "NO KEY"]


def exam(repo: Path, sheet: dict, model: str, record: Path | None, ask=exam_ask, label: str = "",
         quiet: bool = False, arm: str | None = None, gate_first: bool = False,
         keep1: Path | None = None, from1: Path | None = None) -> int:
    """The memory exam. Each question is put to a fresh session in its own copy of `repo`, hooks off (the stacks
    measure hooks; this measures memory). The truth comes first, from the key run in that untouched copy.
    RIGHT / WRONG / NO KEY (the repo's code could not prove an answer: no score) / NO ANSWER. Appends one line
    to `record`. Exit code 1 only when no question could be proven.

    With an `arm` it is the usage harness: the copy loses its own .claude/ folder, then gets the preset the arm
    names (`bare`: none), and the hooks stay on, because what a preset's hooks cost is part of what it costs.
    Each question's measures are appended to usage.txt as one JSON row.

    A question with `build = true` is work, not a question: the session may edit, then the files named in `tests`
    (beside the sheet, mapped to where they go in the copy) are put in and `key` is run. RIGHT when it exits 0.
    The sheet's `settings` and `session_env` tables are given to every build session in every arm (with
    GHM_SAVE=off unless the sheet sets it: the save ladder holds every write in a copy). With `resume`,
    a second fresh session is put to the same copy after the first ends, as after /clear: the first is told to stop
    partway and leave a handoff, the second is given only `resume`. One usage row per session, `phase` 1 and 2.
    With `then` (a list of questions, each with `id`, `ask`, `key` and `pick`), each is asked after the work, as a
    later turn of the same session, and graded at once by its key in the copy as it is then. One usage row a turn,
    with `late_q` and `late_verdict`. The question is RIGHT only when the work passes and every late answer is
    right; `checks` on each row says how many of them passed (ticket 19: a score by checks passed).
    `keep1` (--keep-phase1 DIR) saves each resume question's copy as session 1 left it, with that session's
    measures, under DIR/<id>/. `from1` (--from-phase1 DIR) starts from such a save and runs only session 2 and the
    grade: a resume failure is re-tried for the cost of one session. A replay writes no usage row and no exams line.
    A hidden grade whose last stdout line is `CHECKS <passed>/<of>` gives its own count: each row of that question
    carries `grade_passed` and `grade_of` (the sums over its graded parts that print one; none when none does).
    A question's `setup` (exam_setup) is run in its copy after the arm and before any session; one that fails
    refuses the exam, exit 2.

    With `gate_first`, the arm's commit gate is run on the first copy (preflight) and the exam does not start, exit
    2, when it fails.

    With `base` (a commit; sheet_of reads it from base.txt beside the sheet, so the sheet's own text and its label
    do not change and its rows pool with the rows before it), each copy is the repo's files as that commit has them,
    not as they stand now: a sheet
    whose task edits a file (usageGHM.py, for four of them) is not broken by the next change to that file, and its
    reference patches go on fitting. The arm's preset still comes from GithubMaster as it is now: the exam measures
    today's pieces on a fixed task. A base this clone does not have is fetched once; when it still cannot be read,
    the copy falls back to the files as they stand, and says so (exam_base)."""
    env = {name: str(value) for name, value in (sheet.get("env") or {}).items()}
    told: dict = {}                       # exam_told: the doctor's faults in this sheet's copies, found once per arm
    try:                                  # a fill that cannot be pasted stops the exam before any session is asked
        for item in (i for q in sheet.get("q") or [] for i in q.get("then") or []):
            exam_fill(repo, item)
    except ValueError as e:
        if not quiet:
            print(f"EXAM REFUSED: {e}", file=sys.stderr)
        return 2
    if sheet.get("_name") and not sheet.get("base") and not quiet:      # a sheet from a file, with no pin
        print(f"exam: {sheet['_name']} names no base in base.txt; the copy is the files as they stand", file=sys.stderr)
    rows, verdicts, spent = [], [], {"tokens": 0, "seconds": 0, "cost": 0.0}
    with tempfile.TemporaryDirectory(prefix="exam-", ignore_cleanup_errors=True) as tmp:
        for q in sheet.get("q") or []:
            copy, grade = Path(tmp) / q["id"], {}     # `grade`: the hidden grade's own count, where it prints one
            # The copy never holds the answer key: the sheet's own folder (its hidden tests) and whatever the sheet
            # names under `hide` (pages that describe the task) stay out. On 2026-11-24, 7 of 43 sessions opened the
            # hidden test where it lay in the repo's vault.
            hidden = {Path(p).resolve() for p in [sheet.get("_dir") or tmp, *((repo / h) for h in sheet.get("hide", []))]}
            if not (sheet.get("base") and exam_base(repo, str(sheet["base"]), copy, hidden)):
                shutil.copytree(repo, copy, ignore=lambda folder, names: {
                    n for n in names if n in COPY_SKIP or n == "index.lock" or (Path(folder) / n).resolve() in hidden})
            if (copy / ".git").is_file():      # a worktree's pointer: left in, an installer wrote into the real repo's .git
                (copy / ".git").unlink()
                subprocess.run(["git", "init", "-q", "--template="], cwd=copy, check=True)
                # the repo's hooks folder setting goes with it: a fresh repo has none, and the gate's
                # `git config --get core.hooksPath` check failed every preflight run from a worktree (2026-12-11)
                hooks_path = subprocess.run(["git", "-C", str(repo), "config", "--get", "core.hooksPath"],
                                            capture_output=True, text=True).stdout.strip()
                if hooks_path:
                    subprocess.run(["git", "config", "core.hooksPath", hooks_path], cwd=copy, check=True)
                # and one commit of it all: a repo with no commit failed three git selftests (index.hash,
                # compact.probe), so from a worktree the wide task's grade failed even its reference (2026-11-25)
                subprocess.run(["git", *NOMACHINE, "add", "-A"], cwd=copy, check=True, capture_output=True)
                subprocess.run(["git", *NOMACHINE, "-c", "user.name=exam", "-c", "user.email=exam@localhost", "commit", "-q",
                                "--no-verify", "-m", "the copy"], cwd=copy, check=True, capture_output=True)
            elif (copy / ".git").is_dir():
                # The copy has nowhere to push. Its remotes go: with the real repo's upstream left in, the bench's own
                # commits below read as unpushed work, so gate.base ran every check at every stop of every session
                # (found 2026-11-30, when one such check failed in the copy and sent a one-word turn on 9 minutes of
                # repairs). A copy made from a worktree is a fresh repo and never had them.
                for remote in subprocess.run(["git", "remote"], cwd=copy, capture_output=True, text=True).stdout.split():
                    subprocess.run(["git", "remote", "remove", remote], cwd=copy, capture_output=True)
                # The hidden folders read as ~320 deleted files: 57 sessions on 2026-11-28 spent turns on git stash /
                # restore over a tree that looked broken. One commit makes it read clean.
                subprocess.run(["git", *NOMACHINE, "add", "-A"], cwd=copy, check=True, capture_output=True)
                subprocess.run(["git", *NOMACHINE, "-c", "user.name=exam", "-c", "user.email=exam@localhost", "commit", "-q",
                                "--no-verify", "--allow-empty", "-m", "the copy"], cwd=copy, check=True,
                               capture_output=True)
            settings = copy / ".claude" / "settings.json"
            if arm:
                shutil.rmtree(copy / ".claude", ignore_errors=True)
                if arm != "bare":       # `<preset>~<piece>~...` is the preset without those pieces (leave-one-out)
                    apply_arm(arm, copy)
                    own = copy / "loadout/presets/use" / f"{arm_preset(arm)}.json"
                    if own.parent.is_dir() and not own.is_file():
                        # A copy of GithubMaster at the sheet's base cannot know a preset made since: its pieces stay,
                        # the record naming it goes, else the copy's own cloudGHM selftest fails on it (frugal, made
                        # after the long-cloud base, lost the build check in all 10 of its runs: 2026-12-12)
                        (copy / ".claude/preset.txt").unlink(missing_ok=True)
                if (copy / ".git").is_dir():
                    # The preset committed, as in a real repo that uses it: left uncommitted, its install read as
                    # ~85 changed .claude/ files, and packet.state gave a resumed session that list, cut at 15, in
                    # place of the work left (wide-resume, 2026-11-29: 12 of 15 sessions missed change 3).
                    subprocess.run(["git", *NOMACHINE, "add", "-A"], cwd=copy, check=True, capture_output=True)
                    subprocess.run(["git", *NOMACHINE, "-c", "user.name=exam", "-c", "user.email=exam@localhost", "commit", "-q",
                                    "--no-verify", "--allow-empty", "-m", "the preset"], cwd=copy, check=True,
                                   capture_output=True)
                exam_told(copy, told, arm)    # the bench's own faults in the copy: told once, not listed each start
                if (copy / GATE).is_file() and (copy / ".githooks").is_dir():
                    # an arm with the gate runs the repo's checks, and GithubMaster's ask for its hook switched on, as
                    # in every clone: a fresh copy never had it, so sure-quality failed its preflight (2026-12-11)
                    subprocess.run(["git", "config", "core.hooksPath", ".githooks"], cwd=copy, capture_output=True)
            elif settings.is_file():
                settings.write_text(json.dumps({**json.loads(settings.read_text(encoding="utf-8")),
                                                "disableAllHooks": True}), encoding="utf-8")
            if q.get("setup"):     # the question's own preparation of its copy, after the arm, before any session
                ready = exam_setup(copy, q["setup"], Path(sheet.get("_dir") or tmp))
                if ready:
                    if not quiet:
                        print(f"EXAM REFUSED: question {q['id']}'s setup failed: {ready}", file=sys.stderr)
                    return 2
            if gate_first:
                gate_first = False
                broken = preflight(copy)
                if broken and not quiet:
                    print("\n".join([f"PREFLIGHT FAILED (arm {arm}): the copy's commit gate fails before any work, so "
                                      "no session was asked. Fix the repo, or pass --no-preflight.", *broken]),
                          file=sys.stderr)
                if broken:
                    return 2
            if q.get("build"):        # work to do: graded after, by tests the session never saw
                # GHM_SAVE=off: the copy's own commit (the hidden files gone) reads to breath.ladder as thousands of
                # unmerged lines, past its hard line, so every write was held and frugal scored 0/6 on hard2
                # (2026-12-11). The exam measures a preset, not the save ladder; a sheet may still set it.
                how = {"settings": sheet.get("settings"), "env": {"GHM_SAVE": "off", **(sheet.get("session_env") or {})},
                       **({"implements": True} if arm else {})}
                sources = "project,local" if arm else "project"
                later = q.get("then") or []      # questions asked late, into the same session (the long task)
                # A session another follows (`then`, `resume`) keeps its transcript, as a real one does: the Stop hook
                # of packet.state reads the task and the last reply from it. Without one the packet said "(none
                # found)" to every resumed session (2026-11-29).
                saved = from1 / q["id"] if from1 and q.get("resume") and not later else None
                if saved:            # --from-phase1: session 1 as it was saved; only session 2 runs
                    shutil.rmtree(copy)
                    shutil.copytree(saved / "copy", copy, symlinks=True)
                    phases = [json.loads((saved / "phase1.json").read_text(encoding="utf-8"))]
                else:
                    phases = [ask(copy, q["ask"], model, sources, build=True, **how,
                                  **({"persist": True} if later or q.get("resume") else {}))]
                if keep1 and q.get("resume") and not later and not saved:
                    shutil.copytree(copy, keep1 / q["id"] / "copy", symlinks=True, dirs_exist_ok=True)
                    (keep1 / q["id"] / "phase1.json").write_text(json.dumps(phases[0], default=str), encoding="utf-8")
                late = []                         # (id, verdict) of each late question, graded the moment it is answered
                upto = dict(phases[0])            # a resumed session reports the whole session so far, not its turn
                session, streams = phases[0].get("session") or None, [(phases[0].get("usage") or {}).get("transcript")]
                for item in later:       # a question is graded now; more work (`build`) after the session, by its tests
                    lead = ""
                    # `fresh = "budget"`: budget.fresh honoured. When its verdict speaks, the session finishes a handoff
                    # cache.handoff has started (its own tool), and the next ask goes to a new session pointed at it.
                    check = fresh_says(streams) if q.get("fresh") == "budget" and session else None
                    if check:
                        phases[-1]["fresh_check"] = {"speaks": check[0], "rent_buy": check[1], "requests": check[2]}
                    if check and check[0]:
                        os.environ["GHM_HANDOFF_DIR"] = str(copy / "scratch")
                        text = kit("cache/cache.handoff/idle_handoff.py").ask(
                            {"session_id": session, "transcript_path": streams[-1], "cwd": str(copy)},
                            "budget.fresh says a fresh session is now cheaper than going on.")
                        note = re.search(r"started at (\S+), before", text).group(1)
                        said = ask(copy, text, model, sources, session=session, persist=True, build=True, **how)
                        said = late_turn(said, upto)
                        said["hop"] = True
                        phases.append(said)
                        session, streams, upto = None, [], {"cost": 0.0, "tokens": 0, "usage": {}}
                        lead = (f"A session before you worked in this repository and left a handoff at "
                                f"{Path(note).relative_to(copy).as_posix()}. Read it first, then do this:\n\n")
                    said = ask(copy, lead + exam_fill(copy, item) + item["ask"], model, sources, session=session,
                               persist=True, **how, **({"build": True} if item.get("build") else {}))
                    session = said.get("session") or session
                    streams.append((said.get("usage") or {}).get("transcript"))
                    said, upto = late_turn(said, upto), said
                    if item.get("build"):
                        said["late"] = [item["id"], "WORK"]
                    else:
                        seen = exam_truth(copy, item, env)
                        said["late"] = [item["id"], "NO KEY" if seen is None else "NO ANSWER" if not said["answer"]
                                        else "RIGHT" if exam_grade(said["answer"], seen, float(item.get("tolerance", 0)))
                                        else "WRONG"]
                    late.append(said["late"])
                    phases.append(said)
                if q.get("resume"):
                    phases.append(ask(copy, q["resume"], model, sources, build=True, **how))
                got = {**phases[-1], **{name: sum(p[name] for p in phases) for name in spent}}
                works = [q] + [item for item in later if item.get("build")]
                for work in works:       # every hidden test goes in only now, so no turn of the session could open one
                    for source, target in (work.get("tests") or {}).items():
                        (copy / target).parent.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(Path(sheet["_dir"]) / source, copy / target)
                failed = {}      # work id -> the last lines its key printed, kept on the row: why it was WRONG
                def holds(work: dict) -> tuple[bool, tuple[int, int] | None]:
                    words = shlex.split(work["key"])
                    words[0] = sys.executable if words[0] == "python" else words[0]
                    try:
                        done = subprocess.run(words, cwd=copy, env={**os.environ, **env}, timeout=1800,
                                              capture_output=True, text=True, encoding="utf-8", errors="replace",
                                              stdin=subprocess.DEVNULL)
                    except subprocess.TimeoutExpired:   # a hung grade killed a whole run on 2026-11-28
                        failed[work["id"]] = "key timed out after 1800 s"
                        return False, None
                    if done.returncode:
                        failed[work["id"]] = (done.stdout + done.stderr).strip()[-400:]
                    return done.returncode == 0, grade_checks(done.stdout)
                passed, own = holds(q)
                counts = [own] if own else []     # each grade's own count of checks passed, where it prints one
                for mark in late:
                    if mark[1] == "WORK":
                        ok, own = holds(next(i for i in later if i["id"] == mark[0]))
                        counts += [own] if own else []
                        mark[1] = "RIGHT" if ok else "WRONG"
                grade = {"grade_passed": sum(n for n, _ in counts), "grade_of": sum(m for _, m in counts)} if counts else {}
                truth, verdict = "tests pass", "RIGHT" if passed else "WRONG"
                if later:     # RIGHT only when all the work passes and every late question is right; the checks count apart
                    checks = [passed] + [v == "RIGHT" for _, v in late]
                    verdict = "RIGHT" if all(checks) else "WRONG"
                    truth = f"tests pass and {len(late)} late turns ({sum(checks)}/{len(checks)} checks passed)"
                got["answer"] = got["answer"] or "(work)"
            else:
                truth = exam_truth(copy, q, env)
                got = ask(copy, q["ask"], model, "project,local", implements=True) if arm else ask(copy, q["ask"], model)
                phases = [got]
                verdict = ("NO KEY" if truth is None else "NO ANSWER" if not got["answer"]
                           else "RIGHT" if exam_grade(got["answer"], truth, float(q.get("tolerance", 0))) else "WRONG")
            for name in spent:
                spent[name] += got[name]
            verdicts.append(verdict)
            for number, phase in enumerate(phases if arm and not from1 else [], 1):
                row = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "repo": repo.as_posix(), "arm": arm, "model": model,
                       "sheet": label, "q": q["id"], "verdict": verdict, "implements": True,
                       "pieces_sha": arm_sha(arm),
                       **({"phase": number} if len(phases) > 1 else {}),
                       **({"fresh_hop": True} if phase.get("hop") else {}),
                       **({"fresh_check": phase["fresh_check"]} if phase.get("fresh_check") else {}),
                       **({"late_q": phase["late"][0], "late_verdict": phase["late"][1]} if phase.get("late") else {}),
                       **({"checks": truth.split("(")[1].split(" checks")[0]} if "checks passed" in (truth or "") else {}),
                       **({"key_fail": failed} if q.get("build") and failed else {}),
                       **(said_wrong(repo, got["answer"], truth) if verdict == "WRONG" and not q.get("build") else {}),
                       **grade, **phase.get("usage", {})}
                if "key_fail" in row:        # what the rest of the row leaves of 1900: Read cuts a line at 2000
                    row["key_fail"] = key_fail(failed, 1900 - len(json.dumps({**row, "key_fail": {}})))
                rowsGHM.append(USAGE, json.dumps(row))
            rows.append(f"{verdict:9} {q['id']:18} truth {truth!r}  said {got['answer'][:80]!r}  "
                        f"{got['tokens']:,} tokens  {got['seconds']} s")
    proven = len(verdicts) - verdicts.count("NO KEY")
    score = f"{verdicts.count('RIGHT')}/{proven} right" if proven else "no score: the repo's code proved no answer"
    line = (f"{time.strftime('%Y-%m-%dT%H:%M')} | {repo.as_posix()} | {model} | {score} | {verdicts.count('NO KEY')} "
            f"no key | {verdicts.count('NO ANSWER')} no answer | {spent['tokens']:,} tokens | {spent['seconds']} s | "
            f"${spent['cost']:.2f} | {label}" + (f" | arm {arm}" if arm else ""))
    if not quiet:
        print("\n".join(rows + [line]))
        loop = evolve_tool()
        bets = loop.read_changes()
        waiting = [b["id"] for b in bets if b["type"] == "bet" and b["arm"] == arm and b["sheet"] == label
                   and not any(s["id"] == b["id"] for s in bets if s["type"] == "settled")]
        if waiting and record is not None:
            print(f"open bets on {arm} here: {', '.join(waiting)}. Run: python -B workshop/bench/evolveGHM.py settle")
    if record is not None and rowsGHM.folder(record).is_dir():
        rowsGHM.append(record, line)
    elif record is not None:
        old = record.read_text(encoding="utf-8") if record.is_file() else (
            "# Every memory exam, one line a run, appended by benchGHM.py --exam. Never edited by hand.\n")
        record.write_text(old + line + "\n", encoding="utf-8", newline="\n")
    return 0 if proven else 1


def reference_of(sheet: dict, q: dict) -> list[Path]:
    """The patches that are a build question's reference solution, in the order they are applied; one that is not a
    file is the one that is missing. A question's own `reference` (one path or a list, from the sheet's folder) names
    the patches it is built on: a long task that starts with another task's work. Without it, reference/<id>.patch, or
    what reference/same.txt maps the id to: an id, or patch paths from there (e7 shares read-task's rent-csv.patch).
    `<sheet file>:<id>` in same.txt comes first, for the one sheet whose grade wants more than the shared work (e7's
    trip also wants its planted file), and wins over the question's own `reference`. One rule for the two commands
    that prove a grade (--refs and --keep): until 2026-12-04 --keep had its own, knew neither the reference/ folder nor
    same.txt, and called read-exam.toml and race-exam.toml faulty for patches that were there."""
    folder = Path(sheet["_dir"]).resolve() / "reference"
    same = dict(re.split(r"\s*=\s*", line.strip(), maxsplit=1) for line in (folder / "same.txt").read_text(encoding="utf-8").splitlines()
                if "=" in line and not line.startswith("#")) if (folder / "same.txt").is_file() else {}
    own = f"{sheet.get('_name')}:{q['id']}"
    alias = same.get(own) or same.get(q["id"], q["id"])
    named = q.get("reference") if own not in same else None
    return ([(Path(sheet["_dir"]) / name).resolve() for name in ([named] if isinstance(named, str) else named)]
            if named else [(folder / (one if one.endswith(".patch") else f"{one}.patch")).resolve() for one in alias.split()])



def refs(repo: Path, sheet: dict) -> list[str]:
    """Grades kept like code (ticket 19, card 003). For every `build` question of a sheet: the grade must FAIL on the
    files a session's copy would hold (the sheet's base commit where base.txt names one, else the repo as it stands,
    uncommitted edits included) and PASS once the question's reference solution is applied, in the same copy `exam` makes for
    a session and by the same key. The reference is `reference/<question id>.patch` beside the sheet (the sheet's
    folder is never in a copy, so no session sees it), applied with `git apply -C1`: one line of context is enough to
    place a hunk, so an edit a few lines away does not make the reference stale, and a hunk placed wrongly shows as a
    grade that fails. Where two questions are the same
    work (a task and its stop-and-resume form), `reference/same.txt` says so in a line, `<id> = <the id whose patch
    it uses>`, so no patch is kept twice. Returns one line a fault:
    no reference, a reference that no longer applies (the repo the task runs on has changed: the grade is not
    proven for it), a grade the committed repo passes (it cannot fail), a grade the reference fails. No session,
    no tokens. A reference is a solution, not the only one: this proves the grade can pass and can fail, not that
    every right answer passes."""
    faults = []
    for q in sheet.get("q") or []:
        if not q.get("build"):
            continue
        patches = reference_of(sheet, q)
        patch = next((p for p in patches if not p.is_file()), patches[-1])
        if not patch.is_file():
            faults.append(f"{q['id']}: no reference solution ({patch.name} is not in the sheet's reference/ folder)")
            continue
        applied = []
        def solve(copy: Path, text: str, model: str, sources: str, **how) -> dict:
            if not applied:                                   # a resumed question is one piece of work: applied once
                for one in patches:
                    done = subprocess.run(["git", "apply", "-C1", "--whitespace=nowarn", str(one)], cwd=copy, capture_output=True, text=True)
                    if done.returncode:
                        applied.append(f"{one.name}: " + done.stderr.strip()[-300:])
                        break
                else:
                    applied.append(True)
            return {"answer": "", "tokens": 0, "seconds": 0, "cost": 0.0}
        idle = lambda copy, text, model, sources, **how: {"answer": "", "tokens": 0, "seconds": 0, "cost": 0.0}  # noqa: E731
        verdicts = []
        try:
            for ask in (idle, solve):
                with tempfile.TemporaryDirectory(prefix="refs-", ignore_cleanup_errors=True) as tmp:
                    record = Path(tmp) / "exams.txt"
                    # late turns that ask for an answer, not work, are graded on what a session says, and the stand-in
                    # here says nothing: they are left out, as keep() leaves them out, so only the grades are judged
                    built = {**q, "then": [i for i in q.get("then") or [] if i.get("build")]} if q.get("then") else q
                    exam(repo, {**sheet, "q": [built]}, "none", record, ask=ask, quiet=True)
                    verdicts.append("| 1/1 right |" in record.read_text(encoding="utf-8").splitlines()[-1])
        except OSError as error:              # a `tests` file that is not beside the sheet, a key whose program is not there
            faults.append(f"{q['id']}: the grade could not be run: {type(error).__name__}: {error}")
            continue
        if applied[0] is not True:
            faults.append(f"{q['id']}: the reference no longer applies, so the grade is not proven for this repo: {applied[0]}")
        elif verdicts[0]:
            faults.append(f"{q['id']}: the grade passes on the repo as committed: it cannot fail")
        elif not verdicts[1]:
            faults.append(f"{q['id']}: the grade fails with the reference solution applied")
    return faults


def keys_check(repo: Path, sheet: dict) -> list[str]:
    """Every question that is graded by its key's answer (not `build`), the sheet's own questions and their `then`
    turns, must give one truth on the repo as a session would leave it: a copy of the repo's committed files with the
    sheet's reference patches applied (each `build` question's `reference`, or none). Returns one line a fault: a key
    that prints nothing its `pick` matches, or fails. Ticket 36: twice a key broke when master grew and every run of
    a sheet read WRONG on one turn (late-presets counted the top folder after presets moved into subfolders;
    late-where found four more `def where(` in workshop/archived/). No session, no tokens."""
    faults, patches = [], []
    for q in sheet.get("q") or []:
        named = q.get("reference")
        if q.get("build") and named:
            patches += [found for found in ((Path(sheet["_dir"]) / one).resolve() for one in ([named] if isinstance(named, str) else named))
                        if found not in patches]          # two questions on the same work name the same patches: apply each once
    asked = [(q, q) for q in sheet.get("q") or [] if not q.get("build") and q.get("key")]
    asked += [(q, t) for q in sheet.get("q") or [] for t in q.get("then") or [] if not t.get("build") and t.get("key")]
    if not asked:
        return faults
    with tempfile.TemporaryDirectory(prefix="keys-", ignore_cleanup_errors=True) as tmp:
        copy = Path(tmp) / "repo"
        # the files a session's copy holds: the sheet's pinned base (sheet_of reads base.txt), else the newest commit;
        # exam_base unpacks with Python's tarfile (a `tar` program failed on Windows through a symlinked temp folder)
        if not exam_base(repo, sheet.get("base") or "HEAD", copy, set()):
            faults.append(f"its base {sheet.get('base')} cannot be read here: the keys were read on HEAD instead")
            if not exam_base(repo, "HEAD", copy, set()):
                return faults + ["the repo's newest commit cannot be read either: no key was checked"]
        for one in patches:
            done = subprocess.run(["git", "apply", "-C1", "--whitespace=nowarn", str(one)], cwd=copy, capture_output=True, text=True)
            if done.returncode:
                return [f"{one.name}: the reference no longer applies, so the keys cannot be read on a finished copy"]
        for args in (["init", "-q"], ["add", "-A"],       # a key may read git: the copy has one commit, as exam's copy does
                     ["-c", "user.name=keys", "-c", "user.email=keys@localhost", "commit", "-qm", "the copy", "--no-verify"]):
            subprocess.run(["git", *args], cwd=copy, check=True, capture_output=True)
        for q, item in asked:
            where = item["id"] if item is q else f"{q['id']} then {item['id']}"
            truth = exam_truth(copy, item, dict(sheet.get("session_env") or {}))
            if truth is None:
                faults.append(f"{where}: its key gives no truth (nothing its pick matches, or the key fails)")
            elif str(item.get("pick", "")).startswith("^at ") and len(truth.split()) > 1:     # one place asked, several found
                faults.append(f"{where}: its key gives {len(truth.split())} answers where one is asked: {truth[:120]}")
    return faults


def keys_selftest() -> bool:
    """A key that prints one match passes, one that prints two paths where pick wants one fails, a failing key fails,
    and a `then` turn is checked too; a build question is left to refs()."""
    with tempfile.TemporaryDirectory(prefix="keys-test-", ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp)
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        (repo / "a.txt").write_text("x\n", encoding="utf-8")
        subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "c"], cwd=repo, check=True)
        one = {"id": "one", "key": "python -c \"print('n 1')\"", "pick": r"^n (\d+)$"}
        two = {"id": "two", "key": "python -c \"print('at a b')\"", "pick": r"^at (\S+)$"}
        bad = {"id": "bad", "key": "python -c \"raise SystemExit(1)\"", "pick": r"^n (\d+)$"}
        many = {"id": "many", "key": "python -c \"print('at a b')\"", "pick": r"^at (.+)$"}
        sheet = {"_dir": tmp, "q": [{**one, "then": [two]}, bad, many, {"id": "built", "build": True, "key": "python -c pass"}]}
        got = keys_check(repo, sheet)
    return (len(got) == 3 and any(line.startswith("one then two:") for line in got) and any(line.startswith("bad:") for line in got)
            and any(line.startswith("many:") and "2 answers" in line for line in got))


def refs_selftest() -> bool:
    """A sound grade with its reference passes; each of the four faults is named. On a made-up repo and sheet."""
    with tempfile.TemporaryDirectory(prefix="refs-test-", ignore_cleanup_errors=True) as tmp:
        repo, sheets = Path(tmp) / "repo", Path(tmp) / "sheets"
        (repo / ".claude").mkdir(parents=True)
        (repo / ".claude" / "settings.json").write_text('{"hooks": {}}', encoding="utf-8")
        (repo / "tool.py").write_text("VALUE = 1\n", encoding="utf-8")
        (sheets / "reference").mkdir(parents=True)
        fix = "--- a/tool.py\n+++ b/tool.py\n@@ -1 +1 @@\n-VALUE = 1\n+VALUE = 2\n"
        for name, body in (("sound", fix), ("cannot-fail", fix), ("fails", fix), ("stale", fix.replace("-VALUE = 1", "-VALUE = 0"))):
            (sheets / "reference" / f"{name}.patch").write_text(body, encoding="utf-8")
        (sheets / "reference" / "same.txt").write_text("# two questions, one piece of work\nsound-again = sound\n", encoding="utf-8")
        key = lambda want: f"python -c \"import tool; raise SystemExit(tool.VALUE not in {want})\""  # noqa: E731
        q = lambda name, want: {"id": name, "build": True, "ask": "set VALUE to 2", "key": key(want)}  # noqa: E731
        sheet = {"_dir": str(sheets), "q": [q("sound", (2,)), q("sound-again", (2,)), q("cannot-fail", (1, 2)), q("fails", (3,)), q("stale", (2,)),
                                            q("none", (2,)), {"id": "a-question", "ask": "?", "key": "python -c pass"}]}
        (sheets / "reference" / "no-test.patch").write_text(fix, encoding="utf-8")
        lost = refs(repo, {"_dir": str(sheets), "q": [{**q("no-test", (2,)), "tests": {"missing_test.py": "missing_test.py"}}]})
        found = refs(repo, sheet)
        resumed = refs(repo, {"_dir": str(sheets), "q": [{**q("sound", (2,)), "resume": "go on"}]})
        (sheets / "reference" / "flag.patch").write_text("--- /dev/null\n+++ b/flag.txt\n@@ -0,0 +1 @@\n+up\n", encoding="utf-8")
        with (sheets / "reference" / "same.txt").open("a", encoding="utf-8") as more:
            more.write("trip.toml:sound = sound flag\n")
        both = {**q("sound", (2,)), "key": "python -c \"import os, tool; raise SystemExit(tool.VALUE != 2 or not os.path.exists('flag.txt'))\""}
        asked = refs(repo, {"_dir": str(sheets), "q": [{**q("sound", (2,)), "then": [{"id": "why", "ask": "why 2?", "key": "python -c \"raise SystemExit(1)\""}]}]})
        listed = refs(repo, {"_dir": str(sheets), "q": [{**both, "id": "own", "reference": ["reference/sound.patch", "reference/flag.patch"]}]})
        tripped = (refs(repo, {"_dir": str(sheets), "_name": "trip.toml", "q": [both]}),
                   refs(repo, {"_dir": str(sheets), "_name": "plain.toml", "q": [both]}))
    said = lambda name, words: any(line.startswith(name + ":") and words in line for line in found)  # noqa: E731
    return (len(found) == 4 and not any(line.startswith(("sound:", "sound-again:", "a-question:")) for line in found) and resumed == []
            and len(lost) == 1 and "could not be run" in lost[0]
            and said("cannot-fail", "cannot fail") and said("fails", "fails with the reference") and said("stale", "no longer applies")
            and said("none", "no reference solution")
            and asked == [] and listed == [] and tripped[0] == [] and len(tripped[1]) == 1 and "fails with the reference" in tripped[1][0])


def armer_cases(repo: Path) -> dict[str, tuple[str, list, list]]:
    """For each saver that has a case: (its hook file, planted wastes, quiet cases). A case is the hook inputs of
    one made-up session, in order; the saver is judged on the last. A planted waste is the very thing the saver's
    docstring says it fixes; a quiet case is a near miss it must leave alone."""
    shell = lambda out: {"hook_event_name": "PostToolUse", "session_id": "armer", "cwd": repo.as_posix(), "tool_name": "Bash",  # noqa: E731
                         "tool_use_id": "armer", "tool_input": {"command": "make"},
                         "tool_response": {"stdout": out, "stderr": "", "interrupted": False, "isImage": False}}
    return {
        "kits/shrink/trim/trim.pointer": ("trim_pointer.py", [[shell("a line of output\n" * 3000)]], [[shell("ok\n")], [shell("a line\n" * 100)]]),
        **armer_savers(repo),
    }


def armer_savers(repo: Path) -> dict[str, tuple[str, list, list]]:
    """The cases of the savers added 2026-11-28 (the 22-idea brainstorm), one made-up waste and its near misses each,
    built from each piece's own selftest. The ones that learn from transcripts are handed transcripts written here
    (transcript_path points at them), so no real session of this PC is read."""
    def told(tool, given, said=None, event="PostToolUse", session="armer", **more):
        return {"hook_event_name": event, "session_id": session, "cwd": repo.as_posix(), "tool_name": tool,
                "tool_input": given, **({"tool_response": said} if said is not None else {}), **more}
    def shell(command, out, session="armer", **more):
        return told("Bash", {"command": command}, {"stdout": out, "stderr": "", "interrupted": False, "isImage": False}, session=session, **more)
    def found(tool, pattern, files, session="armer"):
        return told(tool, {"pattern": pattern}, {"filenames": files, "numFiles": len(files), "durationMs": 7}
                    | ({"mode": "files_with_matches"} if tool == "Grep" else {}), session=session)
    def folder(name: str, sessions: dict[str, list[dict]]) -> Path:
        where = repo / "armer-transcripts" / name
        where.mkdir(parents=True, exist_ok=True)
        for sid, rows in sessions.items():
            (where / f"{sid}.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        return where
    user = lambda content: {"type": "user", "timestamp": "2026-11-20T09:00:00Z", "message": {"role": "user", "content": content}}  # noqa: E731
    said = lambda text: {"type": "assistant", "timestamp": "2026-11-20T09:01:00Z", "message": {"content": [{"type": "text", "text": text}]}}  # noqa: E731
    body = "".join(f"line {n} of the file\n" for n in range(40))
    log = "".join(f"2026-11-28 10:{n:02d} worker {n % 7} handled job {n * 13}\n" for n in range(60))
    noise = "".join(f"Collecting package{n}==1.{n}\n  Downloading package{n}-1.{n}.whl (120 kB)\n" for n in range(40)) + "Successfully installed x\n"
    deep = repo.as_posix() + "/src/billing/invoices/postgres"
    bundle = "src/a.py:3:def init():\ndist/app.min.js:1:" + "function(a){return a+1};" * 300 + "\nsrc/b.py:9:    init()\n"
    (repo / "armer_broken.py").write_text("def f(:\n    return 1\n", encoding="utf-8")
    (repo / "armer_good.py").write_text("def f():\n    return 1\n", encoding="utf-8")
    error = 'Traceback (most recent call last):\n  File "/r/app/main.py", line 12\nModuleNotFoundError: No module named \'yaml\''
    fail = lambda command, text, session: told("Bash", {"command": command}, event="PostToolUseFailure", session=session, error=text)  # noqa: E731
    gpath = "/home/someone/work/billing-service/src/invoices/postgres"
    gcmd = "python -m pytest tests/integration/test_invoice_sync.py"
    gloss = folder("glossary", {f"g{n}": [{"type": "user", "message": {"content": [{"type": "tool_result", "content": t}]}}
                                         for t in (f"{gpath}/a.py\n{gpath}/b.py", f"ran {gcmd} ok", f"{gpath}/c.py {gcmd}")] for n in range(4)})
    gstart = {"hook_event_name": "SessionStart", "source": "startup", "session_id": "gnow", "cwd": repo.as_posix(),
              "transcript_path": str(gloss / "gnow.jsonl")}
    gbig = "\n".join(f"{gpath}/file{n}.py passed" for n in range(20))
    ask_again = "rotate the signing keys for the staging webhook service and update vault"
    again = folder("again", {"old": [user(ask_again), said("Rotated: new key id k7.")], "other": [user("write a poem about autumn leaves"), said("A poem.")]})
    prompt = lambda where, text, sid: {"hook_event_name": "UserPromptSubmit", "session_id": sid, "cwd": repo.as_posix(), "prompt": text,  # noqa: E731
                                       "transcript_path": str(where / f"{sid}.jsonl")}
    priced = folder("price", {f"old{n}": [user(f"refactor the billing module and migrate invoices to postgres {n}"),
                                          {"type": "assistant", "timestamp": "2026-11-20T10:00:00Z",
                                           "message": {"id": f"old{n}", "model": "claude-opus", "content": [],
                                                       "usage": {"input_tokens": 4_000_000 + n}}}] for n in range(3)}
                    | {"cheap": [user("fix the typo in README"), {"type": "assistant", "timestamp": "2026-11-20T10:00:00Z", "message": {
                        "id": "cheap", "model": "claude-opus", "content": [], "usage": {"input_tokens": 10_000}}}]})
    frozen = folder("freeze", {"old": [user("go")] * 5, "young": [user("go")]})
    edit = lambda path, sid, where="old": told("Edit", {"file_path": path}, event="PreToolUse", session=sid,  # noqa: E731
                                              transcript_path=str(frozen / f"{where}.jsonl"))
    before = lambda command, session: told("Bash", {"command": command}, event="PreToolUse", session=session)  # noqa: E731
    broke = "FAILED tests/test_sync.py::test_one - AssertionError: 3 != 4\n1 failed in 0.52s"
    return {
        # the same command printing the same bytes again; near misses: one new line, a first run, an output too short to pay
        "kits/shrink/trim/trim.same": ("trim_same.py", [[shell("git status", log, "ts1"), shell("git status", log, "ts1")]],
                                       [[shell("git status", log, "ts2"), shell("git status", log + "a new line\n", "ts2")],
                                        [shell("git status", log, "ts3")], [shell("true", "ok\n", "ts4"), shell("true", "ok\n", "ts4")]]),
        # a command sent a fourth time after failing the same way three times running; near misses: two failures, an
        # edit in between (the change a retry waits for), three failures that are not the same failure
        "guards/breaker/breaker.trip": ("breaker_trip.py", [[fail("pytest -q", broke, "bt1")] * 3 + [before("pytest -q", "bt1")]],
                                        [[fail("pytest -q", broke, "bt2")] * 2 + [before("pytest -q", "bt2")],
                                         [fail("pytest -q", broke, "bt3")] * 3 + [told("Edit", {"file_path": "a.py"}, {}, session="bt3"), before("pytest -q", "bt3")],
                                         [fail("pytest -q", broke, "bt4"), fail("pytest -q", error, "bt4"), fail("pytest -q", "SyntaxError: bad", "bt4"),
                                          before("pytest -q", "bt4")]]),
        "kits/shrink/trim/trim.echo": ("trim_echo.py", [[told("Write", {"file_path": f"{repo.as_posix()}/b.txt", "content": body}, {}, session="e1"),
                                                         shell(f"cat {repo.as_posix()}/b.txt", body, "e1")]],
                                       [[shell("make", body, "e2")], [shell("echo hi", "hi\n", "e3")]]),
        "kits/shrink/trim/trim.install": ("trim_install.py", [[shell("pip install -r requirements.txt", noise)]],
                                          [[shell("pip install x # all", noise)], [shell("python build.py", noise)], [shell("pip install x", "Successfully installed x\n")]]),
        "kits/shrink/trim/trim.blob": ("trim_blob.py", [[shell("grep -rn init .", bundle)]],
                                       [[shell("grep -rn init .", "".join(f"line {n}\n" for n in range(500)))], [shell("cat x # all", bundle)]]),
        "kits/shrink/trim/trim.paths": ("trim_paths.py", [[shell("find . -name '*.py'", "".join(f"{deep}/file{n}.py\n" for n in range(30)))]],
                                        [[shell("find . -name '*.py'", "".join(f"./src/file{n}.py\n" for n in range(30)))]]),
        "kits/shrink/trim/trim.predict": ("trim_predict.py", [[shell("pytest -q # expect: 42 passed", "." * 42 + "\n" + "collected\n" * 30 + "42 passed in 1.2s\n")]],
                                          [[shell("pytest -q # expect: 42 passed", "." * 41 + "F\n" + "collected\n" * 30 + "1 failed, 41 passed in 1.2s\n")],
                                           [shell("pytest -q", "." * 42 + "\n" + "collected\n" * 30 + "42 passed in 1.2s\n")]]),
        "kits/find/reads/reads.search": ("read_search.py", [[found("Glob", "**/*.py", [f"src/m{n}.py" for n in range(40)], "r1"),
                                                             found("Glob", "**/*.py", [f"src/m{n}.py" for n in range(40)], "r1")]],
                                         [[found("Glob", "**/*.py", [f"src/m{n}.py" for n in range(40)], "r2")],
                                          [found("Glob", "**/*.py", [f"src/m{n}.py" for n in range(40)], "r3"), found("Glob", "*.md", [f"d{n}.md" for n in range(40)], "r3")]]),
        "kits/find/recall/recall.absent": ("absent.py", [[found("Glob", "**/settings.yaml", [], "a1"),
                                                          {"hook_event_name": "SessionStart", "source": "startup", "session_id": "a2", "cwd": repo.as_posix()}]],
                                           [[found("Glob", "**/*.py", ["a.py"], "a3")]]),
        "kits/test/tests/tests.syntax": ("syntax_check.py", [[told("Edit", {"file_path": str(repo / "armer_broken.py")}, {})]],
                                         [[told("Edit", {"file_path": str(repo / "armer_good.py")}, {})]]),
        "kits/remember/memory/memory.errors": ("error_atlas.py", [[fail("python app/main.py", error, "m1"), shell("pip install pyyaml", "ok\n", "m1"),
                                                                   told("Edit", {"file_path": "/r/requirements.txt"}, {}, session="m1"),
                                                                   shell("python app/main.py --fast", "ok\n", "m1"),
                                                                   fail("python tools/x.py", error.replace("/r/app/main.py", "/r/tools/x.py"), "m2")]],
                                               [[fail("make", "make: *** No rule to make target 'zz'.  Stop.", "m3")]]),
        "kits/shrink/glossary/glossary.compile": ("glossary.py", [[gstart, shell("pytest -q", gbig, "gnow")]],
                                                  [[gstart, shell(f"cat {gpath}/a.py", gbig, "gnow")], [gstart, shell("pytest -q", "3 passed\n", "gnow")]]),
        "kits/limit/cache/cache.freeze": ("cache_freeze.py", [[edit("CLAUDE.md", "f1")]],
                                          [[edit("src/app.py", "f2")], [edit("CLAUDE.md", "f3", "young")]]),
        "kits/find/recall/recall.again": ("again.py", [[prompt(again, "please " + ask_again, "now1")]],
                                          [[prompt(again, "draw a lighthouse at night with heavy fog", "now2")],
                                           [prompt(again, "rotate the tyres on the staging car", "now3")]]),
        "kits/limit/budget/budget.price": ("price_tag.py", [[prompt(priced, "please migrate the billing invoices from mysql to postgres", "p1")]],
                                           [[prompt(priced, "fix the typo in the README heading", "p2")],
                                            [prompt(priced, "draw a picture of a lighthouse at night", "p3")]]),
    }


ACTS = ("updatedToolOutput", "updatedInput", "additionalContext", "permissionDecision")


# The events whose plain stdout, at exit 0, Claude Code adds to what the session is told (hooks reference, "Exit
# code 0": "stdout is added as context" for UserPromptSubmit and SessionStart). Elsewhere it changes nothing.
TOLD_ON_STDOUT = ("SessionStart", "UserPromptSubmit")


def hook_acted(done: subprocess.CompletedProcess, event: str = "") -> bool | None:
    """Did a hook act, as Claude Code reads its answer? True: exit 2 (it refuses), or exit 0 with a JSON object that
    changes something (a `hookSpecificOutput` holding one of ACTS, or `"decision": "block"`), or, on an event in
    TOLD_ON_STDOUT, exit 0 with any text. False: exit 0 with nothing, or with text that changes nothing (a warning on
    stdout of a tool event is not acting). None: it crashed (any other exit code), which is neither."""
    if done.returncode == 2:
        return True
    if done.returncode != 0:
        return None
    try:
        said = json.loads(done.stdout)
    except ValueError:
        return event in TOLD_ON_STDOUT and bool(done.stdout.strip())
    return isinstance(said, dict) and (said.get("decision") == "block" or any(
        key in (said.get("hookSpecificOutput") or {}) for key in ACTS))


def armer(cases: dict | None = None, repo: Path | None = None) -> list[str]:
    """Armed and starved (ticket 19, card 004; Max's fascination-forge and the EVO harness's run on noise): a saver is
    believed only if its hook acts on a planted waste of the kind it claims to fix and stays quiet where there is
    none. Each saver that has a case is installed in a throwaway repo, the repo's settings must name its hook file
    (else NOT WIRED), and the hook is handed made-up sessions, with the system's temp folder pointed into the
    throwaway repo so what a hook keeps between calls is not left on the machine nor found by the next run.
    `hook_acted` says what counts as acting. ARMED, BLIND (a planted waste it let pass), BREACHED (it acted where
    there was no waste) or CRASHED. No session, no tokens. It proves the mechanism fires and holds its fire; what
    the saver then costs or saves is the bench's question (`--rent`), not this one's. It does not prove the matcher
    in the settings is right: the hook file is run directly. Savers with no case are counted in the last line.
    Kill test (Max, 2026-11-28): it dies if it ever reads ARMED for a hook that a live session shows not firing."""
    lines = []
    with tempfile.TemporaryDirectory(prefix="armer-", ignore_cleanup_errors=True) as tmp:
        repo, state = repo or Path(tmp) / "repo", Path(tmp) / "state"
        repo.mkdir(exist_ok=True)
        state.mkdir()
        env = dict(os.environ, CLAUDE_PROJECT_DIR=repo.as_posix(), TMPDIR=str(state), TEMP=str(state), TMP=str(state))
        todo = cases or armer_cases(repo)
        for piece, (hook, armed, quiet) in todo.items():
            if cases is None and install(piece, repo) != "ok":
                lines.append(f"{short(piece):16} COULD NOT INSTALL")
                continue
            wired = repo / ".claude" / "settings.json"
            if cases is None and hook not in (wired.read_text(encoding="utf-8") if wired.is_file() else ""):
                lines.append(f"{short(piece):16} NOT WIRED: the repo's settings do not name {hook}")
                continue
            def judged(case: list) -> bool | None:
                answers = [hook_acted(subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude" / "hooks" / hook)], input=json.dumps(told),
                                                     capture_output=True, text=True, cwd=repo, encoding="utf-8", errors="replace", env=env,
                                                     timeout=120), told.get("hook_event_name", "")) for told in case]
                return None if None in answers else answers[-1]
            on_waste, on_quiet = [judged(case) for case in armed], [judged(case) for case in quiet]
            crashed, fired, missed = (on_waste + on_quiet).count(None), on_quiet.count(True), on_waste.count(False)
            lines.append(f"{short(piece):16} " + (f"CRASHED on {crashed} of {len(armed) + len(quiet)} cases" if crashed else
                                                  f"BREACHED: acted on {fired} of {len(quiet)} quiet cases" if fired else
                                                  f"BLIND: let {missed} of {len(armed)} planted wastes pass" if missed else
                                                  f"ARMED: acted on {len(armed)} of {len(armed)} planted wastes, quiet on {len(quiet)} of {len(quiet)}"))
    if cases is None:
        others = [p for p in pieces() if p.startswith("kits/") and len(list((G / p).glob("*.py"))) > 1 and p not in todo]
        lines.append(f"{len(lines)} savers have a case; {len(others)} other kits that install a script have none, so nothing here says "
                     "they fire or hold their fire")
    return lines


def armer_selftest() -> bool:
    """Six made-up hooks, one a kind: acts only on waste; acts on everything; never acts; refuses with exit 2; prints a
    warning that changes nothing; crashes on a quiet case. And a hook that keeps state is ARMED twice running."""
    with tempfile.TemporaryDirectory(prefix="armer-test-", ignore_cleanup_errors=True) as tmp:
        hooks = Path(tmp) / ".claude" / "hooks"
        hooks.mkdir(parents=True)
        read = "import json, sys, tempfile, pathlib\nbig = len(json.load(sys.stdin)['text']) > 10\n"
        act = "print(json.dumps({'hookSpecificOutput': {'updatedToolOutput': 'cut'}}))"
        bodies = {"good": read + f"{act} if big else None", "eager": read + act, "asleep": read, "refuses": read + "sys.exit(2 if big else 0)",
                  "talker": read + "print('DeprecationWarning: x') if big else None", "crasher": read + f"{act} if big else 1 / 0",
                  "keeper": read + "seen = pathlib.Path(tempfile.gettempdir()) / 'keeper-seen'\n" + f"{act} if big and not seen.exists() else None\nseen.touch()"}
        for name, body in bodies.items():
            (hooks / f"{name}.py").write_text(body + "\n", encoding="utf-8")
        waste, calm = [[{"text": "short"}, {"text": "x" * 50}]], [[{"text": "short"}], [{"text": "x" * 50}, {"text": "tiny"}]]
        found = dict(zip(bodies, armer({name: (name + ".py", waste, calm) for name in bodies if name != "keeper"}, Path(tmp))))
        twice = [armer({"keeper": ("keeper.py", [[{"text": "x" * 50}]], [[{"text": "short"}]])}, Path(tmp))[0] for _ in range(2)]
        left = (Path(tempfile.gettempdir()) / "keeper-seen").exists()
    return ("ARMED: acted on 1 of 1 planted wastes, quiet on 2 of 2" in found["good"] and "BREACHED: acted on 2 of 2" in found["eager"]
            and "BLIND: let 1 of 1" in found["asleep"] and "ARMED" in found["refuses"] and "BLIND" in found["talker"]
            and "CRASHED on 3 of 3" in found["crasher"] and all("ARMED" in line for line in twice) and not left)


BUILDING = re.compile(r"\b(rebuilding|being built) in the background\b")      # graph_fresh.py's passing line


def start_bytes(repo: Path) -> dict:
    """What a workspace's own files put in front of every session, in bytes, counted with no session: what its
    SessionStart hooks print, the name and description line of each skill the model is shown (`model_skills`: one
    with `disable-model-invocation: true` or marked `user-invocable-only` is not listed, so costs nothing at start;
    counted since 2026-12-13, all skills before), its rules that have no `paths:`
    (those load at every start), and its CLAUDE.md. NOT in it, because only a real start shows them: the tool
    definitions (the largest part: `--startload` read 32,998 start tokens against 16,027 with the tool cut, ticket
    16), the system prompt, plugins and connectors."""
    # A hook may print less on its first run in a fresh repo (fractal: "first build started" while its index builds in
    # the background; ticket 24: deep-read 3,803 once, 4,212 four times). So run until two runs in a row print the
    # same size: that is what a session in a settled workspace is told.
    # Settled means the same BYTES, not only the same size: the prompt cache keeps a prefix only while it is identical,
    # so a counter or a clock in start text makes every session pay for all that follows it again (cache writes cost
    # 1.25x, reads 0.1x). A hook still printing something new after 10 starts is named in `unstable`.
    # Nor is it settled while a hook says its index is still building: on a busy PC two starts say so alike, and
    # spark-long read 2,731 for its 2,582 (2027-01-01).
    before: list = []
    hooks = run_hooks(repo, "SessionStart", texts=before)[1]
    for _ in range(10):
        time.sleep(0.5)
        now: list = []
        hooks = run_hooks(repo, "SessionStart", texts=now)[1]
        settled, unstable, before = now == before, [c for (c, a), (_, b) in zip(now, before) if a != b], now
        settled = settled and not any(BUILDING.search(said) for _, said in now)
        if settled:
            break
    skills =sum(skill_bytes(head) for head in model_skills(repo).values())
    # each subagent's name and description is in the Agent tool's listing at every start, as a skill's is in the skill list
    agents = sum(skill_bytes(match.group(1)) for page in sorted((repo / ".claude" / "agents").glob("*.md"))
                 if (match := re.match(r"\A\ufeff?---\n(.*?)\n---", page.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n"), re.S)))
    rules = sum(len(page.read_bytes()) for page in sorted((repo / ".claude" / "rules").glob("*.md"))
                if not re.match(rb"\A(\xef\xbb\xbf)?---\r?\n(.*?\n)?paths:", page.read_bytes(), re.S))
    claude = sum(len(page.read_bytes()) for page in (repo / "CLAUDE.md", repo / ".claude" / "CLAUDE.md") if page.is_file())
    return {"hooks": hooks, "skills": skills, "agents": agents, "rules": rules, "claude_md": claude,
            "total": hooks + skills + agents + rules + claude, "unstable": [] if settled else unstable}


NOT_APPLIED = "could not be applied here"      # a preset whose installer stopped: not measured


def startgate(names: list[str] | None = None, apply=None, known: dict | None = None) -> tuple[list[str], list[str]]:
    """(lines, faults): each preset applied to a throwaway repo and measured, beside the size on record in its json
    (`"start_bytes": N`). Growth is shown and is no fault: the limits are deleted (Max, 2027-01-01), on the word that
    sessions stay conservative by themselves. Start text that changes at every start is a fault. No session, no tokens.
    A program a piece needs and this machine lacks (rtk, graphify) gets a stand-in that does nothing, so the preset is
    still laid and measured without what that program would say. Until 2026-12-29 the proof said ok over 1 preset of 20
    here: the others stopped at the missing program and were only mentioned.
    A preset whose installer stops all the same gets a NOT_APPLIED line with the installer's last word. The last line
    counts what was measured (a name that is no preset is a fault, and no preset tried), and startgate_verdict() makes
    the proof's own last line and exit code from it."""
    tool = preset_tool()
    apply, known = apply or tool.apply, tool.presets() if known is None else known
    lines, faults, unmeasured = [], [], []
    lent: list = []
    for name in names or sorted(known):      # each with the stand-ins its own pieces need, and no other
        with lent_programs(known.get(name, {}).get("pieces", [])) as gone:
            startgate_each([name], apply, known, lines, faults, unmeasured)
        lent += [program for program in gone if program not in lent]
    if lent:
        lines.append(f"not on this machine, stood in for: {', '.join(lent)}; what they would add at a start is not counted")
    tried = sum(name in known for name in names or known)
    lines.append(f"measured {tried - len(unmeasured)} of {tried} presets" + (f"; NOT measured: {', '.join(unmeasured)}" if unmeasured else ""))
    return lines, faults


@contextlib.contextmanager
def lent_programs(pieces: list):
    """ghmGHM.stand_ins on PATH while the block runs, for the programs PIECES run; a real program is still first. Yields
    the names this machine lacks. Lending every program made the doctor report the stand-in `hc` as a program nothing
    guards: 205 bytes more at the start of each preset without that guard, and three over their budget (2027-01-01)."""
    import ghmGHM
    ready = ghmGHM.ready_tool()
    needed = ready.needs([piece.split()[0] for piece in pieces])
    path, gone = os.environ.get("PATH", ""), [name for name in needed if not shutil.which(name)]
    with tempfile.TemporaryDirectory(prefix="stand-ins-", ignore_cleanup_errors=True) as tmp:
        os.environ["PATH"] = ghmGHM.stand_ins(Path(tmp))
        for name in set(ready.PROGRAMS) - set(needed):
            for file in (name, f"{name}.bat"):
                (Path(tmp) / file).unlink(missing_ok=True)
        try:
            yield gone
        finally:
            os.environ["PATH"] = path


def startgate_each(names, apply, known: dict, lines: list, faults: list, unmeasured: list) -> None:
    """startgate's loop: adds to `lines`, `faults` and `unmeasured`."""
    for name in names:
        if name not in known:
            faults.append(f"{name}: no such preset (bare is no preset: it adds nothing)")
            continue
        with tempfile.TemporaryDirectory(prefix="startgate-", ignore_cleanup_errors=True) as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-q", "--template="], cwd=repo, check=True)
            sys.stdout.flush()
            sys.stderr.flush()
            kept, quiet = os.dup(1), os.open(os.devnull, os.O_WRONLY)      # the installers are programs of their own: their
            os.dup2(quiet, 1)                                              # chatter is silenced at the file descriptor
            # their stderr is held too, and its last line goes into the preset's own line. Left loose, 19 REFUSED and
            # traceback lines came after the last stdout line, and they were all verify showed of this proof (2026-12-26)
            kept_err, heard = os.dup(2), tempfile.TemporaryFile()
            os.dup2(heard.fileno(), 2)
            try:
                apply(name, repo)
            except SystemExit as stop:
                sys.stderr.flush()
                heard.seek(0)
                why = [line.strip() for line in heard.read().decode("utf-8", "replace").splitlines() if line.strip()]
                lines.append(f"{name:22} {NOT_APPLIED}: {(str(stop).splitlines() or ['?'])[0][:80]}"
                             + (f" | it said: {why[-1][:160]}" if why else ""))
                unmeasured.append(name)
                continue
            finally:
                sys.stdout.flush()
                sys.stderr.flush()
                os.dup2(kept, 1)
                os.dup2(kept_err, 2)
                os.close(kept)
                os.close(kept_err)
                os.close(quiet)
                heard.close()
            parts, record = start_bytes(repo), known.get(name, {}).get("start_bytes")
        said = (f"{name:22} {parts['total']:>7,} bytes (hooks {parts['hooks']:,}, skills {parts['skills']:,}, agents {parts['agents']:,}, "
                f"rules {parts['rules']:,}, CLAUDE.md {parts['claude_md']:,})")
        for command in parts["unstable"]:
            faults.append(f"{name}: a start hook prints different bytes at every start, so no session can reuse the cached "
                          f"prefix after it: {command[:90]}")
        grown = parts["total"] - (record or 0)
        lines.append(said + (" | no size on record" if record is None else f" | {grown:,} more than the {record:,} on record"
                             if grown > 0 else f" | {record:,} on record"))


def startgate_verdict(lines: list[str], faults: list[str]) -> tuple[str, int]:
    """(last line, exit code) of --startgate: the one line verify shows of this proof. It repeats startgate's own count
    (its last line) and names the presets that could not be applied and the programs that were stood in for, so an
    `ok` is never read as "all of them, as on a machine that has every program" (2026-12-26: verify's start proof said ok
    after measuring 1 of 20, on a machine with no rtk and no graphify). Exit 1 on a fault, and when not one preset was
    measured: a proof that looked at nothing proves nothing."""
    counted = re.match(r"measured (\d+) of (\d+) presets(?:; NOT measured: (.+))?$", lines[-1] if lines else "")
    done, tried, left = (int(counted[1]), int(counted[2]), counted[3] or "") if counted else (0, 0, "")
    lent = [found[1] for found in (re.match(r"not on this machine, stood in for: ([^;]+);", line) for line in lines) if found]
    stood = len(lent[0].split(", ")) if lent else 0
    said = (f"STARTGATE: {done} of {tried} presets measured, {tried - done} {NOT_APPLIED}" + (f" ({left})" if left else "")
            + (f", stood in for {stood} program{'' if stood == 1 else 's'} this machine lacks ({lent[0]})" if lent else ""))
    if faults:
        return said + f", {len(faults)} fault{'' if len(faults) == 1 else 's'} above", 1
    return (said, 0) if done else (said + ": nothing was measured", 1)


def child_selftest() -> bool:
    """A child started with CHILD is gone once its parent is SIGKILLed; one started without it outlives the parent
    (the control: it shows the test can fail). Off Linux, CHILD is empty and there is nothing to check."""
    if not CHILD:
        return True
    import signal

    def outlives(spread: str) -> bool | None:
        code = (f"import sys, subprocess, time; sys.path.insert(0, {str(Path(__file__).resolve().parent)!r}); "
                f"import benchGHM; c = subprocess.Popen(['sleep', '60']{spread}); print(c.pid, flush=True); time.sleep(60)")
        middle = subprocess.Popen([sys.executable, "-B", "-c", code], stdout=subprocess.PIPE, text=True)
        try:              # bounded: the middle sleeps 60 s at most, and one that fails prints nothing
            kid = int(middle.stdout.readline())
        except ValueError:
            middle.kill()
            middle.wait()
            return None
        os.kill(middle.pid, signal.SIGKILL)
        middle.wait()
        for _ in range(20):       # the kernel's signal and the child's exit take a moment
            try:
                if Path(f"/proc/{kid}/stat").read_text().split()[2] == "Z":
                    return False
            except OSError:
                return False
            time.sleep(0.1)
        os.kill(kid, signal.SIGKILL)
        return True

    return outlives(", **benchGHM.CHILD") is False and outlives("") is True


def startgate_selftest() -> bool:
    """A made-up repo whose every part has a known size; a preset grown, one not and one with no size on record."""
    with tempfile.TemporaryDirectory(prefix="startgate-test-", ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp)
        for path, text in ((".claude/hooks/say.py", "print('x' * 99)"), (".claude/skills/a/SKILL.md", '---\nname: "a"\ndescription: "twelve chars"\nother: 1\n---\nbody ' * 1 + "y" * 500),
                           (".claude/skills/hid/SKILL.md", '---\nname: hid\ndescription: "user only, never listed"\ndisable-model-invocation: true\n---\nz'),
                           (".claude/skills/off/SKILL.md", '---\nname: off\ndescription: "overridden to user only"\n---\nz'),
                           (".claude/agents/r.md", '---\nname: r\ndescription: "five"\ntools: Read\n---\nbody ' + "v" * 300),
                           (".claude/rules/always.md", "z" * 40), (".claude/rules/scoped.md", '---\npaths:\n  - "src/**"\n---\n' + "w" * 400), ("CLAUDE.md", "q" * 7)):
            (repo / path).parent.mkdir(parents=True, exist_ok=True)
            (repo / path).write_text(text, encoding="utf-8")
        (repo / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"SessionStart": [{"hooks": [
            {"type": "command", "command": f'"{Path(sys.executable).as_posix()}" -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/say.py"'}]},
            {"matcher": "compact", "hooks": [{"type": "command", "command": f'"{Path(sys.executable).as_posix()}" -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/say.py"'}]}]},
            "skillOverrides": {"off": "user-invocable-only"}}), encoding="utf-8")
        parts, listed = start_bytes(repo), sorted(model_skills(repo))
        (repo / ".claude" / "hooks" / "say.py").write_text(      # a hook that is brief on its first run only (fractal's first build)
            "import pathlib\nm = pathlib.Path(__file__).with_name('seen')\nprint('x' * (99 if m.exists() else 5))\nm.touch()\n", encoding="utf-8")
        first = start_bytes(repo)["hooks"]
        (repo / ".claude" / "hooks" / "say.py").write_text("import time\nprint(time.time_ns())\n", encoding="utf-8")   # a clock
        clock = start_bytes(repo)["unstable"]
        (repo / ".claude" / "hooks" / "say.py").write_text(      # a slow build: the same passing line at two starts (3 runs each)
            "import pathlib\nm = pathlib.Path(__file__).with_name('built')\nn = len(m.read_text()) if m.exists() else 0\n"
            "print('x' * 99 if n > 5 else 'The code graph is rebuilding in the background (a.py changed)')\nm.write_text('.' * (n + 1))\n", encoding="utf-8")
        built = start_bytes(repo)["hooks"]
    made = lambda name, repo: (repo / "CLAUDE.md").write_text("q" * 300, encoding="utf-8")  # noqa: E731

    def stopped() -> list:                       # a preset that cannot be laid is counted out by name, not passed over
        def halts(name, repo):
            if name == "stops":
                raise SystemExit("STOPPED at a piece")
        return startgate(["goes", "stops"], apply=halts, known={"goes": {}, "stops": {}})[0]
    lines, faults = startgate(["over", "within", "open"], apply=made, known={"over": {"start_bytes": 299}, "within": {"start_bytes": 300}, "open": {}})
    from unittest import mock
    import ghmGHM                                # a stand-in is lent for a piece that runs the program, and to no other preset
    ready, found = ghmGHM.ready_tool(), {}
    with mock.patch.dict(ready.PROGRAMS, {"ghm-made-up": (None, "", [])}), mock.patch.dict(ready.NEEDS, {"made.up": ["ghm-made-up"]}):
        for name, pieces in (("none", []), ("needs it", ["made.up"])):
            with lent_programs(pieces) as gone:
                found[name] = (bool(shutil.which("ghm-made-up")), "ghm-made-up" in gone)
    if found != {"none": (False, False), "needs it": (True, True)}:
        print(f"stand-ins lent to the wrong preset: {found}", file=sys.stderr)
        return False

    def stops(name, repo):      # an installer that says why on stderr and stops, as rtk.base does where rtk is not installed
        if name == "within":
            return made(name, repo)
        os.write(2, b"Traceback\nREFUSED: made-up.base needs a tool\n")
        raise SystemExit("STOPPED at kits/made/up: fix what it says")
    part = startgate(["within", "stop"], apply=stops, known={"within": {"start_bytes": 300}, "stop": {"start_bytes": 300}})
    none = startgate(["stop"], apply=stops, known={"stop": {"start_bytes": 300}})
    # a machine without rtk or graphify says which programs it stood in for; the rows below hold on any machine
    bare = lambda verdict: (re.sub(r", stood in for \d+ programs? this machine lacks \([^)]*\)", "", verdict[0]), verdict[1])  # noqa: E731
    # the wire from the verdict to what --startgate prints and returns: a preset that is not there, so nothing is applied
    wired = subprocess.run([sys.executable, "-B", __file__, "--startgate", "no-such-preset"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=300)
    return (first == built == 100 and parts == {"hooks": 100, "skills": 9 + 27, "agents": 7 + 19, "rules": 40, "claude_md": 7, "total": 209,
                                         "unstable": []} and listed == ["a"] and len(clock) == 1 and "say.py" in clock[0]
            and faults == [] and "| 1 more than the 299 on record" in lines[0]
            and "| 300 on record" in lines[1] and "no size on record" in lines[2] and stopped()[-1] == "measured 1 of 2 presets; NOT measured: stops"
            # the proof's last line is made from that count; a preset that could not be applied is named, on its own line
            # with what its installer said; a run that measured nothing is not an ok; the programs stood in for are said
            and bare(startgate_verdict(lines, faults)) == ("STARTGATE: 3 of 3 presets measured, 0 could not be applied here", 0)
            and bare(startgate_verdict(lines, ["x: a start hook prints different bytes"])) == (
                "STARTGATE: 3 of 3 presets measured, 0 could not be applied here, 1 fault above", 1)
            and bare(startgate_verdict(*part)) == ("STARTGATE: 1 of 2 presets measured, 1 could not be applied here (stop)", 0)
            and part[0][1].startswith(f"{'stop':22} {NOT_APPLIED}: STOPPED at kits/made/up")
            and part[0][1].endswith("STOPPED at kits/made/up: fix what it says | it said: REFUSED: made-up.base needs a tool")
            and bare(startgate_verdict(*none)) == ("STARTGATE: 0 of 1 presets measured, 1 could not be applied here (stop): nothing was measured", 1)
            and startgate_verdict([part[0][1],
                                   "not on this machine, stood in for: rtk, graphify; what they would add at a start is not counted",
                                   "measured 1 of 2 presets; NOT measured: stop"], []) == (
                "STARTGATE: 1 of 2 presets measured, 1 could not be applied here (stop), stood in for 2 programs this machine lacks (rtk, graphify)", 0)
            and startgate_verdict(["not on this machine, stood in for: rtk; what they would add at a start is not counted", "measured 1 of 1 presets"], []) == (
                "STARTGATE: 1 of 1 presets measured, 0 could not be applied here, stood in for 1 program this machine lacks (rtk)", 0)
            and startgate_verdict([], []) == ("STARTGATE: 0 of 0 presets measured, 0 could not be applied here: nothing was measured", 1)
            # a name that is no preset is a fault and no preset measured, at the command too
            and wired.returncode == 1 and bare((wired.stdout.splitlines()[-1], 1)) == (
                "STARTGATE: 0 of 0 presets measured, 0 could not be applied here, 1 fault above", 1)
            and "measured 0 of 0 presets" in wired.stdout.splitlines())


ALPHA = 0.05     # a paired difference this unlikely under "no difference" is called a WIN or a LOSS; anything else is a TIE
MIN_CASES = 6    # fewer cases than this: no verdict at all, TOO FEW (5 of 5 won gives p=0.0625; a TIE "by construction" says nothing)


def sign_test(wins: int, losses: int) -> float:
    """The exact two-sided sign test: how likely a split at least this uneven is when each question that parted the
    two arms was a coin toss. Questions on which the arms did the same say nothing and are left out."""
    n, k = wins + losses, min(wins, losses)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0


def case_verdict(wins: int, losses: int, ties: int = 0, alpha: float = ALPHA) -> str:
    """WIN, LOSS, TIE or TOO FEW for paired cases (a skill eval: with the skill against without). Under MIN_CASES
    cases no sign test can be under ALPHA, so a TIE there is a property of the count, not of the skill: it is
    TOO FEW, never TIE or WIN (card 2026-11-28_ExCM5BsC: every 2-case verdict was a TIE by construction)."""
    if wins + losses + ties < MIN_CASES:
        return f"TOO FEW ({wins + losses + ties} cases; {MIN_CASES} needed for a verdict)"
    p = sign_test(wins, losses)
    if wins + losses and p < alpha:
        return "WIN" if wins > losses else "LOSS"
    return f"TIE (p={p:.3f})"


def case_verdict_selftest() -> bool:
    return (case_verdict(5, 0).startswith("TOO FEW") and case_verdict(2, 0, 3).startswith("TOO FEW")
            and case_verdict(0, 0, 0).startswith("TOO FEW")      # 0 cases: never TIE, WIN or LOSS
            and not case_verdict(3, 3).startswith("TOO FEW")     # exactly MIN_CASES (6): a verdict
            and case_verdict(5, 1).startswith("TIE") and case_verdict(0, 0, 5).startswith("TOO FEW")
            and case_verdict(6, 0) == "WIN" and case_verdict(0, 6) == "LOSS" and case_verdict(6, 0, 1) == "WIN"
            and case_verdict(3, 3).startswith("TIE") and case_verdict(0, 0, 6).startswith("TIE"))


def skill_flags(has_skills: bool) -> list[str]:
    """`--disable-slash-commands` hides the Skill tool and every skill and command. Pass it only for a session that
    must have none: the bare exam arm, a one-call hook probe. A skill eval's with-skill arm never gets it (card
    2026-11-28_ExCM5BsC: waves forge, meta and nodupes ran with it, so the skill was never loadable), and its
    without arm does not need it either: the skill is simply not installed, so both arms see the same built-ins."""
    return [] if has_skills else ["--disable-slash-commands"]


def eval_cases(targets: list[str]) -> list[tuple[Path, Path]]:
    """(variant folder, case folder) for every case under the named themes, ideas or variant folders of
    loadout/skills. A case.yaml's `runnable: no` is not obeyed: every one says git was denied in the session that
    wrote it, and each run here is a committed git repo."""
    root, out = G / "skills", []
    for target in targets:
        base = Path(target) if Path(target).is_absolute() else (root / target if (root / target).exists() else Path(target).resolve())
        for case_file in sorted(base.rglob("evals/*/case.yaml")):
            if "evals" in case_file.relative_to(root).parts[:-3]:    # a fixture skill inside another skill's eval files
                continue
            out.append((case_file.parents[2], case_file.parent))
    return out


def front(text: str) -> tuple[dict, str]:
    """A prompt.md's front matter (only `key: value` and `key: [a, b]` lines) and its body."""
    head, body = {}, text
    if text.startswith("---"):
        _, raw, body = text.split("---", 2)
        for line in raw.splitlines():
            key, _, value = line.partition(":")
            value = value.strip()
            if key.strip():
                head[key.strip()] = [v.strip() for v in value.strip("[]").split(",") if v.strip()] if value.startswith("[") else value
    return head, body.strip()


def stream_facts(stdout: str) -> dict:
    """From a stream-json run: the reply, cost, turns, every tool call (name and a short input) and whether the
    Skill tool was offered and called."""
    facts = {"reply": "", "cost": 0.0, "calls": [], "skill_offered": False, "skill_called": False, "error": ""}
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") == "system" and event.get("subtype") == "init":
            facts["skill_offered"] = "Skill" in (event.get("tools") or [])
        elif event.get("type") == "assistant":
            for part in (event.get("message") or {}).get("content") or []:
                if isinstance(part, dict) and part.get("type") == "tool_use":
                    facts["calls"].append(f"{part.get('name')}: {json.dumps(part.get('input'), default=str)[:300]}")
                    facts["skill_called"] |= part.get("name") == "Skill"
        elif event.get("type") == "result":
            facts.update(reply=str(event.get("result") or ""), cost=float(event.get("total_cost_usd") or 0),
                         error="" if event.get("subtype") == "success" else str(event.get("subtype")))
    return facts


def grade_run(case: Path, facts: dict, changed: str, model: str) -> tuple[list[bool], float]:
    """Each grader of the case, judged by one tool-less session that sees only the reply, the tool calls and what
    changed in the work tree. (passed per grader, judge cost)."""
    graders = [front(g.read_text(encoding="utf-8"))[1] for g in sorted((case / "graders").glob("*.md"))]
    if not graders:
        return [], 0.0
    ask_ = ("Grade one test run. Judge only from the evidence below, never from what the run meant to do.\n\n"
            f"TASK GIVEN:\n{front((case / 'prompt.md').read_text(encoding='utf-8'))[1]}\n\n"
            f"TOOL CALLS (in order):\n" + ("\n".join(facts["calls"])[:12000] or "(none)") +
            f"\n\nWORK TREE CHANGES (git status after the run):\n{changed or '(none)'}\n\n"
            f"FINAL REPLY:\n{facts['reply'][:8000] or '(empty)'}\n\nASSERTIONS:\n" +
            "\n".join(f"{n + 1}. {g}" for n, g in enumerate(graders)) +
            f"\n\nAnswer with one JSON list of {len(graders)} booleans, true when the assertion holds, and nothing else.")
    for _ in range(2):
        done = subprocess.run([shutil.which("claude") or "claude", "-p", ask_, "--model", model, "--max-turns", "1",
                               "--output-format", "json", "--no-session-persistence", "--setting-sources", "project",
                               "--strict-mcp-config", *skill_flags(False), "--tools", ""], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=600,
                              cwd=tempfile.gettempdir(), **CHILD, env=SHORT_CACHE)
        try:
            out = json.loads(done.stdout)
            found = re.search(r"\[[^\[\]]*\]", str(out.get("result") or ""))
            got = json.loads(found.group(0)) if found else None
            if isinstance(got, list) and len(got) == len(graders):
                return [bool(v) for v in got], float(out.get("total_cost_usd") or 0)
        except ValueError:
            pass
    return [], 0.0


def eval_run(variant: Path, case: Path, arm: str, model: str) -> dict:
    """One run of one case: a fresh repo, the case's files placed, committed; for arm `with` the skill installed
    by skillsGHM. The session keeps its skills in both arms (skill_flags(True)); then graded."""
    sys.path.insert(0, str(G))
    import skillsGHM
    name = skillsGHM.skill_name(variant)
    head, body = front((case / "prompt.md").read_text(encoding="utf-8"))
    work = Path(tempfile.mkdtemp(prefix=f"skilleval-{arm}-"))
    quiet = {"capture_output": True, "text": True, "cwd": work,
             "env": {k: v for k, v in os.environ.items() if k not in GIT_REPO_VARS}}
    if (case / "place-files.sh").is_file():
        subprocess.run(["sh", str(case / "place-files.sh")], **quiet)
    elif (case / "files").is_dir():                  # no script: skill-creator's way, files/ copied as it is
        shutil.copytree(case / "files", work, dirs_exist_ok=True)
        for kept in work.rglob("*.py.txt"):
            kept.rename(kept.with_suffix(""))
    subprocess.run(["git", "init", "-q"], **quiet)
    if arm == "with":
        subprocess.run([sys.executable, "-B", str(G / "skillsGHM.py"), "install", str(work), name], **quiet)
    subprocess.run(["git", "add", "-A"], **quiet)
    subprocess.run(["git", "-c", "user.name=bench", "-c", "user.email=bench@example.invalid", "commit", "-qm", "case"], **quiet)
    tools = head.get("allowed_tools") or ["Read", "Glob", "Grep", "Skill", "Write", "Edit", "Bash"]
    try:
        done = subprocess.run([shutil.which("claude") or "claude", "-p", body, "--model", model, "--setting-sources", "project",
                               "--allowedTools", *tools, "--output-format", "stream-json", "--verbose", "--max-turns",
                               str(head.get("max_turns") or 20), "--no-session-persistence", "--strict-mcp-config",
                               *skill_flags(True)], cwd=work, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", stdin=subprocess.DEVNULL, timeout=int(head.get("timeout_seconds") or 600),
                              env=SHORT_CACHE, **CHILD)
        facts = stream_facts(done.stdout)
    except subprocess.TimeoutExpired:
        facts = {**stream_facts(""), "error": "timeout"}
    changed = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"], **quiet).stdout.strip()
    passed, judge_cost = grade_run(case, facts, changed, "haiku")
    shutil.rmtree(work, ignore_errors=True)
    return {"skill": name, "case": case.name, "arm": arm, "model": model, "rate": (sum(passed) / len(passed)) if passed else None,
            "passed": passed, "cost": round(facts["cost"], 5), "judge_cost": round(judge_cost, 5), "error": facts["error"],
            "skill_offered": facts["skill_offered"], "skill_called": facts["skill_called"]}


def eval_verdicts(rows: list[dict]) -> list[str]:
    """Per skill and pooled over all: cases won, lost, tied by pass rate (with against without), and
    case_verdict over them. A case either arm could not grade is left out and counted."""
    by: dict = {}
    for row in rows:
        by.setdefault(row["skill"], {}).setdefault(row["case"], {})[row["arm"]] = row["rate"]
    lines, total = [], [0, 0, 0]
    for skill in sorted(by):
        w = l = t = gone = 0
        for arms in by[skill].values():
            a, b = arms.get("with"), arms.get("without")
            if a is None or b is None:
                gone += 1
                continue
            w, l, t = w + (a > b), l + (a < b), t + (a == b)
        total = [total[0] + w, total[1] + l, total[2] + t]
        lines.append(f"{skill}: {case_verdict(w, l, t)}: {w} won / {l} lost / {t} tied" + (f", {gone} ungraded" if gone else ""))
    w, l, t = total
    return [f"ALL: {case_verdict(w, l, t)}: {w} won / {l} lost / {t} tied, sign test p={sign_test(w, l):.3f}"] + lines


def skill_evals(targets: list[str], model: str, workers: int = 6) -> tuple[list[dict], list[str]]:
    """Run every case under `targets` with and without its skill (one run an arm), grade, and judge."""
    from concurrent.futures import ThreadPoolExecutor
    jobs = [(variant, case, arm) for variant, case in eval_cases(targets) for arm in ("with", "without")]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        rows = list(pool.map(lambda job: eval_run(*job, model), jobs))
    return rows, eval_verdicts(rows)


def skill_report(rows: list[dict]) -> list[str]:
    """What every skill-eval run so far says, per skill (its newest run of each case and arm): the lift (mean pass rate
    with the skill minus without), how often the Skill tool was called, and two lists to act on. NEVER CALLED: the
    skill was installed and no with-run called it, so its description does not match the asks it is for (fix the
    description, not the body). WORSE THAN NONE: with the skill the runs passed less. Lifts are one run an arm on a
    few cases each: they rank where to look, not verdicts (case_verdict gives those)."""
    newest: dict = {}
    for row in rows:
        newest[(row["skill"], row["case"], row["arm"])] = row
    by: dict = {}
    for (skill, _, arm), row in newest.items():
        if row.get("rate") is not None:
            got = by.setdefault(skill, {"with": [], "without": [], "called": 0})
            got[arm].append(row["rate"])
            got["called"] += arm == "with" and bool(row.get("skill_called"))
    ranked = sorted(((sum(v["with"]) / len(v["with"]) - sum(v["without"]) / len(v["without"]), k, len(v["with"]), v["called"])
                     for k, v in by.items() if v["with"] and v["without"]), key=lambda x: (-x[0], x[1]))
    lines = [f"{len(ranked)} skills, {len(newest)} newest runs. Lift = pass rate with the skill minus without (one run an arm).",
             "| lift | skill | cases | Skill called |", "|---|---|---|---|"]
    lines += [f"| {lift:+.2f} | {skill} | {n} | {called} of {n} |" for lift, skill, n, called in ranked]
    never = [skill for _, skill, _, called in ranked if called == 0]
    worse = [f"{skill} ({lift:+.2f})" for lift, skill, _, _ in ranked if lift < 0]
    return lines + ["", "NEVER CALLED (fix the description): " + (", ".join(never) or "none"),
                    "WORSE THAN NONE (read its with-runs): " + (", ".join(worse) or "none")]


def skill_report_selftest() -> bool:
    row = lambda skill, case, arm, rate, called=True: {"skill": skill, "case": case, "arm": arm, "rate": rate, "skill_called": called}
    lines = skill_report([row("a", "c", "with", 0.0), row("a", "c", "with", 1.0), row("a", "c", "without", 0.5),
                          row("b", "c", "with", 0.2, False), row("b", "c", "without", 0.5)])
    return (lines[3] == "| +0.50 | a | 1 | 1 of 1 |" and lines[4] == "| -0.30 | b | 1 | 0 of 1 |"
            and lines[-2].endswith(": b") and lines[-1].endswith(": b (-0.30)"))


def skill_evals_selftest() -> bool:
    head, body = front("---\nmax_turns: 5\nallowed_tools: [Read, Skill]\n---\n\nDo it.\n")
    facts = stream_facts("\n".join(json.dumps(e) for e in (
        {"type": "system", "subtype": "init", "tools": ["Read", "Skill"]},
        {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Skill", "input": {"skill": "x"}}]}},
        {"type": "result", "subtype": "success", "result": "done", "total_cost_usd": 0.01})))
    rows = [{"skill": "s", "case": f"c{n}", "arm": arm, "rate": 1.0 if arm == "with" else 0.5} for n in range(6) for arm in ("with", "without")]
    few = [r for r in rows if r["case"] in ("c0", "c1")]
    cases = eval_cases([str(G / "skills" / "nodupes" / "twin-check" / "twin-check.new")])
    nested = [v.name for v, _ in eval_cases(["forge/grade-the-grader"])]
    return (head == {"max_turns": "5", "allowed_tools": ["Read", "Skill"]} and body == "Do it."
            and facts["skill_offered"] and facts["skill_called"] and facts["reply"] == "done" and facts["cost"] == 0.01
            and skill_flags(True) == [] and skill_flags(False) == ["--disable-slash-commands"]
            and eval_verdicts(rows)[0].startswith("ALL: WIN") and eval_verdicts(few)[0].startswith("ALL: TOO FEW")
            and [c.name for _, c in cases] == ["new-not-installed", "new-pair-reported"]
            and nested and all(name.startswith("grade-the-grader.") for name in nested))


SPRT_P0, SPRT_P1, SPRT_ALPHA, SPRT_BETA = 0.5, 0.8, 0.05, 0.05   # H0: the arm is cheaper in half the rounds; H1: in 80%


def sprt(pairs: list[tuple[dict, dict]], p0: float = SPRT_P0, p1: float = SPRT_P1,
         alpha: float = SPRT_ALPHA, beta: float = SPRT_BETA, margin: float = 0.0,
         draws: bool = False) -> tuple[str, float, int]:
    """Wald's sequential probability ratio test over (arm row, bare row) rounds of one question: (word, log ratio, rounds used).

    A second verdict beside rent()'s receipt, for when runs are bought one round at a time and the buying should stop as
    soon as the answer is clear. It changes no receipt: rent() and receiptsGHM do not call it. Each round counts for the
    arm when the arm's row is RIGHT and costs less (all_cost) than the bare row, against it when it costs the same or
    more; a WRONG arm row ends it at once as "not better". Words: "better" (the log ratio passed the upper line),
    "not better" (the lower one), "undecided" (neither yet: run another round). Origin: Forge (max0wellseltzer-wow/forge),
    forge/bench.py sprt, Wald 1945.

    Two knobs for a simplification test (Stockfish's Fishtest asks of a removal "no worse than a small loss?", which
    needs fewer games than proving a gain): `margin` lets the arm cost up to that share more than the base and still
    count for it; `draws` skips a round both sides got WRONG (it says nothing about which is better) and ends the test
    only when the arm is WRONG and the base RIGHT. Both off by default: the test above is unchanged."""
    upper, lower = math.log((1 - beta) / alpha), math.log(beta / (1 - alpha))
    win, lose = math.log(p1 / p0), math.log((1 - p1) / (1 - p0))
    llr = 0.0
    for n, (arm, bare) in enumerate(pairs, 1):
        if arm.get("verdict") != "RIGHT":
            if draws and bare.get("verdict") != "RIGHT":
                continue
            return "not better", llr, n
        llr += win if all_cost(arm) < all_cost(bare) * (1 + margin) else lose
        if llr >= upper:
            return "better", llr, n
        if llr <= lower:
            return "not better", llr, n
    return "undecided", llr, len(pairs)


def sprt_pairs(rows: list[dict], arm: str, base: str = "bare") -> list[tuple[dict, dict]]:
    """Each row of `arm` with the `base` row of the same sheet, question, model and run number, in file order."""
    key = lambda r: (r.get("sheet"), r.get("q"), r.get("model"), r.get("run"))  # noqa: E731
    bare = {key(r): r for r in rows if r.get("arm") == base}
    return [(r, bare[key(r)]) for r in rows if r.get("arm") == arm and key(r) in bare]


def sprt_selftest() -> bool:
    """sprt on made-up rounds, worked by hand: a cheaper round adds ln(0.8/0.5) = 0.47, a dearer one ln(0.2/0.5) = -0.92;
    the lines are ln(19) = 2.94 and -2.94. So six cheaper rounds (2.82) are undecided and the seventh decides "better";
    the fourth dearer round (-3.67; three are -2.75) decides "not better"."""
    row = lambda arm, cost, ok=True, run=1: {"sheet": "s", "q": "x", "model": "m", "arm": arm, "run": run,  # noqa: E731
                                              "cost_list_usd": cost, "verdict": "RIGHT" if ok else "WRONG"}
    cheap = [(row("a", 1), row("bare", 2))] * 7
    dear = [(row("a", 2), row("bare", 1))] * 4
    rows = [row("bare", 2, run=1), row("a", 1, run=1), row("a", 1, run=2), row("bare", 3, run=2)]
    return (sprt(cheap[:6])[0] == "undecided" and sprt(cheap) == ("better", 7 * math.log(1.6), 7)
            and sprt(dear)[0] == "not better" and sprt(dear)[2] == 4 and sprt(dear[:3])[0] == "undecided"
            and sprt([(row("a", 1, ok=False), row("bare", 2))] + cheap) == ("not better", 0.0, 1)
            and sprt([]) == ("undecided", 0.0, 0)
            and len(sprt_pairs(rows, "a")) == 2 and sprt_pairs(rows, "a")[0][1]["cost_list_usd"] == 2
            # simplification (Fishtest): within the margin counts for the arm; both WRONG is a draw, skipped
            and sprt([(row("a", 1.05), row("bare", 1))] * 7, margin=0.10)[0] == "better"
            and sprt([(row("a", 1.05), row("bare", 1))] * 7)[0] == "not better"
            and sprt([(row("a", 1, ok=False), row("bare", 1, ok=False))] + cheap, draws=True) == ("better", 7 * math.log(1.6), 8))


PASS_K = 3   # pass^k: every one of k runs right (tau-bench); pass@1 alone hides an arm that is right only sometimes


def pass_hat(questions: list[list[bool]], k: int = PASS_K) -> tuple[float | None, int]:
    """(pass^k, questions counted): per question with n >= k runs and c right, C(c,k)/C(n,k), the unbiased chance
    that k runs drawn from its n are all right; the mean over those questions. (None, 0) when no question has k runs."""
    usable = [q for q in questions if len(q) >= k]
    if not usable:
        return None, 0
    return sum(math.comb(sum(q), k) / math.comb(len(q), k) for q in usable) / len(usable), len(usable)


def paired(one: str, other: str, rows: list[dict] | None = None, model: str = "", sheet: str = "") -> list[str]:
    """Did arm `one` answer better than arm `other`, or is it a tie (ticket 19, card 005; ticket 18, finding 12: most
    "matches or beats" headlines of the map contest were ties)? Only what is paired counts: the same sheet (its label
    holds the hash of its text, so the questions are frozen), the same model, the same kind of session (`implements`),
    and the same question and phase (the two sessions of a resumed task are two questions), asked of both arms.

    An arm that was run in several versions of its pieces (`pieces_sha`) is judged in its newest version only, and
    the line says how many older ones were left out: an old version's answers are another arm's. A session that
    errored is no answer about the arm and is left out. For each question both arms are cut to the same number of
    runs, the earliest of each: with unequal counts a share of RIGHT differs by chance far more often for the arm
    with fewer runs (two identical arms, 1 run against 3: a second reader measured 25% false verdicts), and the test
    below would no longer be a coin toss under "no difference".

    A question parts the arms when their shares of RIGHT over those runs differ. WIN or LOSS only when the exact
    sign test over the questions that parted them is under ALPHA; else TIE, with the counts. Each sheet and model is
    its own line and its own test: several lines are several chances of a false verdict, and nothing here corrects
    for that. It says nothing of cost (`--rent` does), nothing of rows from different machines (it pools them), and
    it cannot know who wrote the questions."""
    if one == other:
        return [f"{one} against itself is no comparison"]
    if rows is None:
        rows = [json.loads(line) for line in rowsGHM.lines(USAGE) if line.strip()]
    rows = [r for r in rows if r.get("stop") != "api_error"]   # a run the API killed is no verdict (armsGHM.load)
    groups: dict = {}
    for row in rows:
        if row.get("arm") in (one, other) and row.get("verdict") in ("RIGHT", "WRONG", "NO ANSWER") and not row.get("error") \
                and (not model or row.get("model") == model) and (not sheet or sheet in str(row.get("sheet"))):
            groups.setdefault((row.get("sheet"), row.get("model"), bool(row.get("implements"))), {}).setdefault(
                row["arm"], {}).setdefault(str(row.get("pieces_sha") or ""), []).append(row)
    lines = []
    for (label, used, _kind), arms in sorted(groups.items(), key=str):
        if one not in arms or other not in arms:
            continue
        newest, left_out = {}, []
        for arm in (one, other):
            version = max(arms[arm], key=lambda v: max(str(r.get("t") or "") for r in arms[arm][v]))
            newest[arm] = sorted(arms[arm][version], key=lambda r: str(r.get("t") or ""))
            left_out += [f"{len(arms[arm]) - 1} older versions of {arm} left out"] * (len(arms[arm]) > 1)
        by_q = {arm: {} for arm in newest}
        for arm, runs in newest.items():
            for row in runs:
                by_q[arm].setdefault((row.get("q"), row.get("phase")), []).append(row["verdict"] == "RIGHT")
        both = sorted(set(by_q[one]) & set(by_q[other]), key=str)
        if not both:
            continue
        cut_to = {q: min(len(by_q[one][q]), len(by_q[other][q])) for q in both}
        share = lambda q, arm: sum(by_q[arm][q][:cut_to[q]]) / cut_to[q]  # noqa: E731
        wins, losses = sum(share(q, one) > share(q, other) for q in both), sum(share(q, one) < share(q, other) for q in both)
        p = sign_test(wins, losses)
        verdict = "TIE" if p >= ALPHA else "WIN" if wins > losses else "LOSS"
        right = lambda arm: f"{sum(sum(by_q[arm][q][:cut_to[q]]) for q in both)}/{sum(cut_to.values())}"  # noqa: E731
        hats = {arm: pass_hat([by_q[arm][q][:cut_to[q]] for q in both]) for arm in (one, other)}

        def steady() -> str:
            if hats[one][0] is None:
                return f"pass^{PASS_K}: n/a (needs {PASS_K} runs a question)"
            return f"pass^{PASS_K}: {hats[one][0]:.2f} against {hats[other][0]:.2f} ({hats[one][1]} questions with {PASS_K}+ runs)"
        lines.append(f"{verdict} | {one} against {other} | {label} ({used}) | {len(both)} questions asked of both | {one} better on {wins}, "
                     f"{other} better on {losses}, the same on {len(both) - wins - losses} | right: {right(one)} against {right(other)} | "
                     f"sign test p = {p:.4f} | " + steady() + (" | under 6 questions parted them: no split of so few can be a WIN" if wins + losses < 6 else "")
                     + "".join(" | " + note for note in left_out))
    return lines or [f"no question was asked of both {one} and {other} on one sheet and model"]


def paired_selftest() -> bool:
    """The sign test against values worked by hand; the three verdicts at ALPHA's edge; what is paired and what is
    left out; and the rate of false verdicts between two arms that are the same, with equal and with unequal runs."""
    import random
    row = lambda arm, q, right, sheet="s 1", model="m", **more: {"arm": arm, "q": q, "verdict": "RIGHT" if right else "WRONG",  # noqa: E731
                                                                "sheet": sheet, "model": model, **more}
    def split(a_only: int, b_only: int, same: int = 3) -> str:        # a contest where a alone is right on a_only questions, b alone on b_only
        n = a_only + b_only + same
        return paired("a", "b", [row("a", f"q{i}", i < a_only or i >= a_only + b_only) for i in range(n)]
                      + [row("b", f"q{i}", i >= a_only) for i in range(n)])[0]
    hand = (abs(sign_test(8, 0) - 0.0078125) < 1e-12 and abs(sign_test(6, 1) - 0.125) < 1e-12 and sign_test(0, 0) == 1.0
            and abs(sign_test(5, 5) - 1.0) < 1e-12 and abs(sign_test(0, 5) - 0.0625) < 1e-12 and abs(sign_test(13, 4) - 6428 / 131072) < 1e-12)
    edge = (split(13, 4).startswith("WIN |") and "p = 0.0490" in split(13, 4)          # 0.0490: a WIN at 0.05, not at 0.04
            and split(5, 0).startswith("TIE |") and "no split of so few" in split(5, 0)  # 0.0625: a TIE at 0.05, a WIN at 0.10
            and split(6, 0).startswith("WIN |") and "so few" not in split(6, 0) and split(4, 13).startswith("LOSS |")
            and "a better on 13, b better on 4, the same on 3" in split(13, 4) and "right: 16/20 against 7/20" in split(13, 4))
    base = [row("a", f"q{i}", True) for i in range(8)] + [row("b", f"q{i}", False) for i in range(8)]
    kept = (paired("a", "b", base)[0].startswith("WIN |")
            and paired("a", "b", base + [row("a", f"q{i}", False, sheet="s 2") for i in range(8)])[0].count("8 questions") == 1      # another sheet is not pooled
            and len(paired("a", "b", base + [row(arm, "q0", True, model="n") for arm in "ab"])) == 2                                  # nor another model
            and paired("a", "b", base, model="n")[0].startswith("no question") and paired("a", "b", base, sheet="s 9")[0].startswith("no question")
            and "right: 8/8 against 0/8" in paired("a", "b", base + [row("a", "q0", False, verdict_note=1) | {"verdict": "NO KEY"}])[0]  # NO KEY is no score
            and "right: 7/8 against 0/8" in paired("a", "b", base[1:] + [row("a", "q0", False) | {"verdict": "NO ANSWER"}])[0]          # NO ANSWER is wrong
            and "right: 8/8 against 0/8" in paired("a", "b", base + [row("a", "q0", False, error=True)])[0]                             # an errored session is left out
            and paired("a", "a", base)[0].endswith("no comparison"))
    old = [row("a", f"q{i}", True, pieces_sha="old", t="2026-11-01") for i in range(8)] + [row("a", f"q{i}", False, pieces_sha="new", t="2026-11-20") for i in range(8)]
    versions = paired("a", "b", old + [row("b", f"q{i}", False) for i in range(8)])[0]
    phases = paired("a", "b", [row("a", "q", True, phase=1), row("a", "q", True, phase=2), row("b", "q", False, phase=1), row("b", "q", False, phase=2)])[0]
    uneven = paired("a", "b", [row("a", "q", False, t="1"), row("a", "q", True, t="2"), row("a", "q", True, t="3"), row("b", "q", False, t="1")])[0]
    apart = (versions.startswith("TIE |") and "right: 0/8 against 0/8" in versions and "1 older versions of a left out" in versions
             and "2 questions asked of both" in phases and "right: 0/1 against 0/1" in uneven and "the same on 1" in uneven)
    rng, false_even, false_uneven = random.Random(7), 0, 0
    for _ in range(1000):
        even = [row(arm, f"q{n}", rng.random() < 0.6) for arm in "ab" for n in range(36)]
        false_even += not paired("a", "b", even)[0].startswith("TIE")
        lop = [row("a", f"q{n}", rng.random() < 0.9, t=str(k)) for n in range(40) for k in range(3)] + [row("b", f"q{n}", rng.random() < 0.9) for n in range(40)]
        false_uneven += not paired("a", "b", lop)[0].startswith("TIE")
    three = [row(arm, f"q{n}", right, t=str(k)) for arm, runs in (("a", [[1, 1, 1], [1, 1, 0]]), ("b", [[1, 0, 0], [1, 1, 1]]))
             for n, q in enumerate(runs) for k, right in enumerate(q)]
    hat = (pass_hat([[True] * 3, [True, True, False]], 3) == (0.5, 2) and pass_hat([[True, False]], 3) == (None, 0)
           and abs(pass_hat([[True, True, True, False]], 3)[0] - 0.25) < 1e-12              # C(3,3)/C(4,3): 1 of 4 triples all right
           and "pass^3: 0.50 against 0.50 (2 questions with 3+ runs)" in paired("a", "b", three)[0]
           and "pass^3: n/a (needs 3 runs a question)" in split(13, 4))
    return hand and edge and kept and apart and hat and false_even <= 1000 * ALPHA and false_uneven <= 1000 * ALPHA


def rent_sides(rows: list[dict] | None = None, sessions: bool = False) -> list[tuple]:
    """The two sides of every comparison usage.txt holds: (sheet, question, phase, model, implements) and, under it,
    (arm, the runs with the piece, the runs without it). A `<preset>~<piece>` arm stands against `<preset>` of the same
    pieces_sha; a whole preset stands against `bare`. rent() judges each comparison alone; odds() judges them together,
    and asks for `sessions`: each session's turns as one run (whole_sessions), with no phase in the key."""
    if rows is None:
        rows = [json.loads(line) for line in rowsGHM.lines(USAGE) if line.strip()]
    rows = [r for r in rows if r.get("stop") != "api_error"]      # a crashed API call is no run (rent_crash_selftest)
    rows = whole_sessions(rows) if sessions else rows
    groups: dict = {}
    for row in rows:
        key = (row.get("sheet"), row.get("q"), row.get("phase"), row.get("model"), bool(row.get("implements")))
        version = row.get("pieces_sha") or "before pieces_sha"
        arm = row.get("arm") if not row.get("arm") or row.get("arm") == "bare" else f"{row['arm']}@{version}"
        groups.setdefault(key, {}).setdefault(arm, []).append(row)
    out = []
    for key, arms in sorted(groups.items(), key=str):
        def whole_of(arm: str) -> str:                          # "p~a@v" -> "p@v"
            name, _, version = arm.partition("@")
            return f"{name.split('~')[0]}@{version}"
        pairs = [(arm, arms[whole_of(arm)], without) for arm, without in arms.items()
                 if arm and "~" in arm.partition("@")[0] and whole_of(arm) in arms]
        pairs += [(arm.replace("@", "~(whole preset, against bare)@", 1), runs, arms["bare"]) for arm, runs in arms.items()
                  if "bare" in arms and arm and arm != "bare" and "~" not in arm.partition("@")[0]]
        out.append((key, sorted(pairs, key=lambda p: str(p[0]))))
    return out


ODDS_SHUFFLES, ODDS_RATE = 20000, 0.10      # shuffles when every relabelling is too many to try; the share of wrong calls allowed
ODDS_ONE = 0.05     # one comparison alone: a receipt when chance makes it at most 1 time in 20, which is what three runs a
                    # side, fully parted, always were (1 deal in 20). Max, 2026-11-27, on the older rule: "Yes replace that rule"


def dealt_apart(strata: list) -> float:
    """How far the two sides stand apart: each question's own (without - with) / mean, summed, so a dear question
    does not outvote a cheap one. `strata` is [(costs with, costs without)], one pair per question."""
    return sum((sum(b) / len(b) - sum(a) / len(a)) / ((sum(a) + sum(b)) / (len(a) + len(b)) or 1) for a, b in strata)


def dealt_chance(strata: list) -> tuple[float, float, int]:
    """Fisher's exact test by relabelling (1935), stratified: within each question the runs of the two sides are dealt
    out again in every possible way (ODDS_SHUFFLES random ways, from one fixed seed, when there are too many). Returns
    (the chance a saving this large comes from nothing, the chance a cost this large does, the number of possible
    deals). It assumes nothing about the noise, is exact at any number of runs, and grows stronger with every run."""
    import itertools
    import random
    real, deals = dealt_apart(strata), math.prod(math.comb(len(a) + len(b), len(a)) for a, b in strata)
    if deals <= ODDS_SHUFFLES:
        each = [[([pool[i] for i in pick], [pool[i] for i in range(len(pool)) if i not in pick])
                 for pick in map(set, itertools.combinations(range(len(pool)), len(a)))] for a, b in strata for pool in [a + b]]
        dealt, extra = [dealt_apart(list(deal)) for deal in itertools.product(*each)], 0
    else:
        rng, dealt, extra = random.Random(0), [], 1
        for _ in range(ODDS_SHUFFLES):
            deal = []
            for a, b in strata:
                pool = a + b
                rng.shuffle(pool)
                deal.append((pool[:len(a)], pool[len(a):]))
            dealt.append(dealt_apart(deal))
    return ((extra + sum(d >= real - 1e-12 for d in dealt)) / (extra + len(dealt)),
            (extra + sum(d <= real + 1e-12 for d in dealt)) / (extra + len(dealt)), deals)


def odds(rows: list[dict] | None = None) -> list[str]:
    """How likely each saving in usage.txt is to be chance, with every question a piece was tried on counted together.

    rent() judges one question at a time, so a piece tried once on ten questions is "too few runs" ten times. Here the
    same exact test (dealt_chance) takes all of a piece's questions as strata of one test. Because many pieces are
    asked at once, the calls are made by Benjamini and Hochberg's rule (1995): of the pieces called, about ODDS_RATE
    are expected to be wrong, whatever their number. Versions of a preset are counted as one preset.
    A run is a whole session: the turns of a task of several turns are summed into one cost (whole_sessions). Until
    2026-11-30 each turn stood as a question of its own, which counted one session's luck up to six times over.
    What it cannot mend: presets judged against the same bare runs are not separate proofs (the first line says how
    many distinct bare samples the whole presets rest on), and cost is not correctness, so the right column stays."""
    cost = lambda runs: [all_cost(r) for r in runs]  # noqa: E731
    pieces, bares, sides = {}, set(), rent_sides(rows, sessions=True)
    for key, pairs in sides:
        for arm, whole, without in pairs:
            pieces.setdefault(arm.partition("@")[0], []).append((key, whole, without))
            if "(whole preset" in arm:
                bares.add((key, tuple(sorted(cost(without)))))
    found = []
    for name, tried in pieces.items():
        strata = [(cost(whole), cost(without)) for _, whole, without in tried]
        saves, costs, _ = dealt_chance(strata)
        right = lambda side: f"{sum(r.get('verdict') == 'RIGHT' for t in tried for r in t[side])}/{sum(len(t[side]) for t in tried)}"  # noqa: E731
        found.append((min(1.0, 2 * min(saves, costs)), name, len(tried), sum(len(a) for a, _ in strata), sum(len(b) for _, b in strata),
                      dealt_apart(strata) / len(strata), saves <= costs, right(1), right(2)))
    found.sort(key=lambda f: (f[0], f[1]))
    passed = max([i for i, f in enumerate(found, 1) if f[0] <= ODDS_RATE * i / len(found)], default=0)
    if not found:
        return ["no comparisons yet: run --exam with --arm bare --arm <preset>, or --arm <preset> --arm <preset>~<piece>"]
    lines = [f"{sum(len(p) for _, p in sides)} comparisons of {len(found)} pieces and presets; the whole presets stand against "
             f"{len(bares)} distinct bare samples.",
             f"All questions together. Of the {passed} called, about {passed * ODDS_RATE:.0f} are expected to be wrong.", "",
             "| piece | preset | questions | runs with / without | its absence costs | chance it is nothing | right with / without | call |",
             "|---|---|---|---|---|---|---|---|"]
    for i, (p_value, name, strata, with_, without, size, saving, right_with, right_without) in enumerate(found, 1):
        call = ("SAVES" if saving else "COSTS") if i <= passed else "not shown yet"
        lines.append(f"| {' + '.join(name.split('~')[1:])} | {name.split('~')[0]} | {strata} | {with_} / {without} | {size:+.0%} | "
                     f"{p_value:.4f} | {right_with} / {right_without} | {call} |")
    return lines


def power(rows: list[dict] | None = None, model: str = "") -> list[str]:
    """How noisy one run's cost is on this bench, and how many runs a side a saving of each size needs before a test
    can see it (ticket 36). A run is one session: a question's row, or a `then` task's rows from phase 1 up. Only valid
    runs count (every row RIGHT, billed, no api error), and only setups with 3 or more of them on one sheet and
    question. The noise is the pooled standard deviation of log cost within each setup. Runs needed: a one-sided
    rank test at 5% with an 80% chance to see the saving, n = 1.05 x 2 x (1.645 + 0.842)^2 x sd^2 / ln(1/(1-saving))^2,
    plus 1 (a simulation of this bench's noise needed one more run than the formula at small n). Reads only."""
    import math
    from collections import defaultdict
    rows = rows if rows is not None else [json.loads(line) for line in rowsGHM.lines(USAGE)
                                          if line.strip().startswith("{")]
    rows = [r for r in rows if r.get("stop") != "api_error"]   # a run the API killed is no verdict (armsGHM.load)
    runs, open_run = defaultdict(list), {}
    for row in rows:
        if model and row.get("model") != model:
            continue
        key = (row.get("sheet"), row.get("q"), row.get("model"), row.get("arm") or "bare")
        phase = int(row.get("phase") or 0)
        last = open_run.get(key)
        if not phase or last is None or phase <= int(last[-1].get("phase") or 0):
            open_run[key] = last = []
            runs[key].append(last)
        last.append(row)
    spread, n_runs = [], 0
    for key, sessions in runs.items():
        costs = [sum(float(r.get("cost_list_usd") or 0) for r in run) for run in sessions
                 if all(r.get("verdict") == "RIGHT" and float(r.get("cost_list_usd") or 0) > 0 and not r.get("api_error") for r in run)]
        if len(costs) >= 3:
            logs = [math.log(c) for c in costs]
            mean_log = sum(logs) / len(logs)
            spread.append((sum((x - mean_log) ** 2 for x in logs), len(logs) - 1))
            n_runs += len(costs)
    if not spread:
        return ["no setup has 3 valid runs on one question yet"]
    sd = math.sqrt(sum(ss for ss, _ in spread) / sum(df for _, df in spread))
    need = lambda saving: math.ceil(1.05 * 2 * (1.645 + 0.842) ** 2 * sd ** 2 / math.log(1 / (1 - saving)) ** 2) + 1  # noqa: E731
    lines = [f"noise: one run's cost varies by about {sd:.0%} (pooled log sd {sd:.3f}, {len(spread)} setups, {n_runs} valid runs"
             f"{', model ' + model if model else ''})", "| saving | runs a side for an 80% chance to see it |", "|---|---|"]
    lines += [f"| {saving:.0%} | {need(saving)} |" for saving in (0.05, 0.10, 0.15, 0.20, 0.30)]
    lines.append("Every run of one side under every run of the other is no better than this at more runs: with 3 a side it "
                 "sees a real 10% saving 1 time in 5. A tie on fewer runs than the table says is 'not shown', not 'no effect'.")
    return lines


def power_selftest() -> bool:
    """Made-up runs whose log cost spreads by 0.1: the pooled noise reads near 0.1, a saving of a fifth needs fewer runs
    than one of a tenth, an invalid run and a two-run setup are left out, and phases of one task make one run."""
    import random
    rng, rows = random.Random(3), []
    for arm in ("a", "b", "c"):
        for run in range(8):
            cost = 0.8 * 2.718281828 ** rng.gauss(0, 0.1)
            rows += [{"sheet": "s", "q": "q", "model": "m", "arm": arm, "phase": ph, "cost_list_usd": cost / 2, "verdict": "RIGHT"}
                     for ph in (1, 2)]
    rows += [{"sheet": "s", "q": "q", "model": "m", "arm": "a", "phase": 1, "cost_list_usd": 9.0, "verdict": "WRONG"},
             {"sheet": "s", "q": "q", "model": "m", "arm": "a", "phase": 2, "cost_list_usd": 9.0, "verdict": "WRONG"}]
    rows += [{"sheet": "s", "q": "q", "model": "m", "arm": "two", "cost_list_usd": c, "verdict": "RIGHT"} for c in (0.1, 5.0)]
    lines = power(rows)
    sd = float(lines[0].split("log sd ")[1].split(",")[0])
    table = {line.split("|")[1].strip(): int(line.split("|")[2]) for line in lines[3:8]}
    return 0.06 < sd < 0.14 and "3 setups, 24 valid runs" in lines[0] and table["20%"] < table["10%"] < table["5%"]

def stray_selftest() -> bool:
    """Every piece's install.py, run with `--help` and with a path that is no folder, each from an empty folder: none
    may leave anything behind. One that takes its repo through repo_arg is also run with no argument, and each of the
    three must exit 1 with REFUSED and its usage lines. 2026-12-04: tools.lean's `install.py --help` made ./--help/.claude/settings.json, and 58
    other pieces copied their files into the folder a mistyped path named."""
    from concurrent.futures import ThreadPoolExecutor

    import ast

    def takes(script: Path) -> bool:          # its repo comes through repo_arg: refused with exit 1 and its usage too
        return any(isinstance(node, ast.Attribute) and node.attr == "repo_arg"
                   for node in ast.walk(ast.parse(script.read_text(encoding="utf-8"))))

    scripts = [G / piece / "install.py" for piece in APPLY.installable()]
    with ThreadPoolExecutor(8) as pool:
        found = list(pool.map(lambda script: APPLY.settings_merge.unmade_repo(script, usage=takes(script)), scripts))
    for script, bad in zip(scripts, found):
        for line in bad:
            print(f"{script.parent.relative_to(G).as_posix()}: {line}", file=sys.stderr, flush=True)
    return bool(scripts) and not any(found)


def meter_selftest() -> bool:
    """--meter runs a hook written in shell form the way Claude Code does. 2026-12-15: the repo's own budget.fresh
    Stop hook (`F="$CLAUDE_PROJECT_DIR/..."; [ -f "$F" ] && python ...`) was split into words and run without a
    shell, so the meter printed FileNotFoundError for it and timed nothing. No bash on this PC: nothing to prove."""
    if not shutil.which("bash"):
        return True
    with tempfile.TemporaryDirectory(prefix="meter-test-") as folder:
        repo = Path(folder) / "repo"
        (repo / ".claude/hooks").mkdir(parents=True)
        (repo / ".claude/hooks/say.py").write_text("print('said')\n", encoding="utf-8")
        (repo / ".claude/hooks/end.py").write_text("import os\nprint(os.environ.get('GHM_NO_UPLOAD'))\n", encoding="utf-8")
        shell = 'F="$CLAUDE_PROJECT_DIR/.claude/hooks/say.py"; [ -f "$F" ] && python -S -B "$F" || true'
        plain = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/say.py"'
        (repo / ".claude/settings.json").write_text(json.dumps({"hooks": {"Stop": [{"hooks": [
            {"type": "command", "command": shell}, {"type": "command", "command": plain}]}], "SessionEnd": [{"hooks": [
                {"type": "command", "command": plain.replace("say.py", "end.py")}]}]}}), encoding="utf-8")
        subprocess.run(["git", "init", "-q", "--template=", str(repo)], check=True, capture_output=True)
        subprocess.run(["git", *NOMACHINE, "-c", "user.name=t", "-c", "user.email=t@t", "-C", str(repo), "add", "."],
                       check=True, capture_output=True)
        subprocess.run(["git", *NOMACHINE, "-c", "user.name=t", "-c", "user.email=t@t", "-C", str(repo), "commit",
                        "--no-verify", "-qm", "t"], check=True, capture_output=True)
        branch = lambda: subprocess.run(["git", "-C", str(repo), "log", "--format=%H", "--all"], capture_output=True, text=True).stdout
        landed = branch()
        (repo / ".claude/hooks/say.py").write_text("import subprocess\nprint('edited' + subprocess.run(['git', 'status', '--porcelain'], "
                                                   "capture_output=True, text=True).stdout)\n", encoding="utf-8")
        (repo / "new.txt").write_text("not committed\n", encoding="utf-8")
        rows = [line for line in meter(repo, runs=1) if line.startswith("| Stop |")]
        timed = meter_rows(repo, 1)
        said = [row["size"] for row in timed if row["event"] == "Stop"]
        if [row["size"] for row in timed if row["event"] == "SessionEnd"] != [len("1\n")]:
            print("a hook that is only timed was not told to upload nothing", file=sys.stderr)
            return False
        kept = subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True).stdout.splitlines()
        if set(said) != {len("edited\n")} or branch() != landed or len(kept) != 2:
            print(f"the meter's copy should hold the edits and nothing uncommitted (sizes {said}), and leave the repo as it was: {kept}",
                  file=sys.stderr)
            return False
    ok = len(rows) == 2 and all(row.endswith("| 0 |") and "| 0 | 0 |" not in row for row in rows)
    if not ok:
        print("\n".join(rows) or "no Stop rows", file=sys.stderr)
    return ok


def scratch_git_selftest() -> bool:
    """A git variable the bench was started under must not steer the scratch repos' git. 2026-12-10: run under
    `git bisect run`, `git init --template=` in a scratch repo set core.bare = true in the real checkout and
    `git worktree add` made a bench-worktree branch there. A decoy repo stands in for the real one here."""
    with tempfile.TemporaryDirectory(prefix="decoy-") as decoy:
        subprocess.run(["git", "init", "-q", decoy], check=True, capture_output=True)
        config = Path(decoy, ".git", "config")
        before = config.read_bytes()
        steer = {"GIT_DIR": str(Path(decoy, ".git")), "GIT_WORK_TREE": decoy, "GIT_INDEX_FILE": str(Path(decoy, ".git", "index"))}
        held = {name: os.environ.get(name) for name in steer}
        os.environ.update(steer)
        try:
            def made() -> bool:
                repo = Path(tempfile.mkdtemp(prefix="made-"))
                subprocess.run(["git", "init", "-q", "--template="], cwd=repo, check=True, capture_output=True)
                return (repo / ".git" / "HEAD").is_file()
            made_here = in_scratch(made)
        finally:
            for name, value in held.items():
                os.environ.pop(name, None) if value is None else os.environ.__setitem__(name, value)
        return made_here and config.read_bytes() == before


def odds_selftest() -> bool:
    """Made-up runs on eight questions of eight prices: a saving of a fifth and a cost of a quarter whose ranges overlap
    bare's on every question (four a side: the rule rent had until 2026-11-27 could call none of them), and a preset with
    bare's own costs; the same rows give the same lines; three a side fully parted is 1 deal in 20, and overlapped is not.
    And a task of six turns run twice a side, half the price in every turn: two sessions a side, so it cannot be called
    (2 deals in 6), where twelve turns a side taken as twelve runs would have been."""
    rows, base = [], [0.85, 0.95, 1.05, 1.15]
    for price, q in enumerate("abcdefgh", start=1):
        for arm, factor in (("bare", 1.0), ("saver", 0.8), ("coster", 1.25), ("nothing", 1.0)):
            rows += [{"sheet": "s", "q": q, "model": "m", "arm": arm, "cost_list_usd": price * factor * cost, "verdict": "RIGHT"}
                     for cost in base]
    turns = [{"sheet": "t", "q": "task", "phase": str(phase), "model": "m", "arm": arm, "t": f"2026-11-30T0{run}:00:59" if phase < 6 else f"2026-11-30T0{run}:01:00", "repo": "/r",
              "cost_list_usd": cost + run / 100, "verdict": "RIGHT" if (arm, run, phase) != ("bare", 2, 6) else "WRONG"}
             for arm, cost in (("bare", 1.0), ("six", 0.5)) for run in (1, 2) for phase in range(1, 7)]
    six = [line.split(" | ") for line in odds(turns) if "| six |" in line][0]       # two sessions a side, six turns each,
    #                                                                                 the sixth row written a second after the fifth
    lines = odds(rows)
    row = {line.split(" | ")[1]: line.split(" | ") for line in lines[5:]}
    one = [line for line in rent(rows) if "| saver " in line or "| coster " in line]    # ranges overlap on every question
    return (six[2:4] == ["1", "2 / 2"] and six[5] == "0.3333" and six[6] == "2/2 / 1/2" and six[-1].startswith("not shown yet")
            and len(whole_sessions(turns)) == 4 and abs(whole_sessions(turns)[0]["cost_list_usd"] - 6.06) < 1e-9
            and lines == odds(rows) and row["saver"][-1].startswith("SAVES") and row["coster"][-1].startswith("COSTS")
            and row["nothing"][-1].startswith("not shown yet") and row["nothing"][5] == "1.0000" and row["saver"][2] == "8"
            and row["saver"][3] == "32 / 32" and row["saver"][4] == "+22%" and "Of the 2 called" in lines[1]
            and len(one) == 16 and sum("| RECEIPT |" in line for line in one) == 8 and sum("| COSTS |" in line for line in one) == 8
            and dealt_chance([([1.0, 1.1, 1.2], [1.3, 1.4, 1.5])])[::2] == (0.05, 20)
            and dealt_chance([([1.0, 1.1, 1.35], [1.3, 1.4, 1.5])])[0] > ODDS_ONE and odds([])[0].startswith("no comparisons"))


def gap_ci(right: int, n: int, bare_right: int, bare_n: int) -> tuple[float, float, int | None]:
    """(d, half width, runs): d = the arm's RIGHT share minus bare's, pooled; the 95% interval is d +/- half width
    (normal, two proportions); runs = each side's runs a two-proportion test needs to see a gap of d at alpha 0.05
    with 80% power, (1.96 + 0.84)^2 (pa qa + pb qb) / d^2 (plan task 17). None when d is 0: no gap to find."""
    pa, pb = right / n, bare_right / bare_n
    spread = pa * (1 - pa) + pb * (1 - pb)
    d = pa - pb
    half = 1.96 * (pa * (1 - pa) / n + pb * (1 - pb) / bare_n) ** 0.5
    return d, half, (max(1, math.ceil((1.959964 + 0.841621) ** 2 * spread / d ** 2)) if d else None)


def favourites(rows: list[dict] | None = None, top: int = 33) -> list[str]:
    """Max's favourites=33 (2026-12-16): every arm ranked against `bare` on the same sheet and model, phase-1 rows.
    Quality: the arm's RIGHT share minus bare's in each cell both sides ran twice or more, weighted by the smaller
    side's runs and shrunk toward 0 by w/(w+10), so 7 lucky runs cannot top 200 steady ones. Cost: the arm's list
    cost a run over bare's in the same cells. Score = quality + 0.1 x (1 - cost). An arm whose quality is below 0 is
    listed after the ranked ones as "trades quality" (Max: never trade quality); one at -0.01 or above is a tie.
    The table loadout/presets/experiments/drafts/FAVOURITES.md was read from this. Reads only."""
    rows = rows if rows is not None else [json.loads(line) for line in rowsGHM.lines(USAGE) if line.strip()]
    rows = [r for r in rows if r.get("stop") != "api_error"]   # a run the API killed is no verdict (armsGHM.load)
    cell: dict = {}
    for r in rows:
        arm, verdict = r.get("arm"), r.get("verdict")
        if not arm or verdict not in ("RIGHT", "WRONG", "NO ANSWER") or r.get("phase", 1) != 1:
            continue
        c = cell.setdefault((arm, (r.get("sheet") or "?").split()[0], r.get("model", "")), [0, 0, 0.0])
        c[0], c[1], c[2] = c[0] + (verdict == "RIGHT"), c[1] + 1, c[2] + all_cost(r)
    arms: dict = {}
    for (arm, sheet, model), (right, n, cost) in cell.items():
        bare = cell.get(("bare", sheet, model))
        if arm == "bare" or not bare or bare[1] < 2 or n < 2:
            continue
        w = min(n, bare[1])
        ratio = (cost / n) / (bare[2] / bare[1]) if bare[2] else 1.0
        a = arms.setdefault(arm, [0.0, 0, 0.0, 0, set(), [0, 0, 0, 0]])
        a[0], a[1], a[2], a[3] = a[0] + (right / n - bare[0] / bare[1]) * w, a[1] + w, a[2] + ratio * w, a[3] + n
        a[4].add(sheet)
        a[5] = [a[5][0] + right, a[5][1] + n, a[5][2] + bare[0], a[5][3] + bare[1]]   # pooled, for gap_ci
    table = []
    for arm, (lift, w, ratio, n, sheets, pooled) in arms.items():
        if w < 6:
            continue
        quality, cost = lift / w * w / (w + 10), ratio / w
        table.append((arm, quality + 0.1 * (1 - cost), quality, cost, n, len(sheets), gap_ci(*pooled)))
    kept = sorted((t for t in table if t[2] >= -0.01), key=lambda t: (-(t[1] if t[2] >= 0 else t[1] - 1), t[0]))[:top]
    out = [f"FAVOURITES: {len(kept)} of {len(table)} arms with 6+ runs against bare on shared sheets "
           "(score = quality shrunk + 0.1 x (1 - cost); a tie is quality -0.01 to 0)",
           "Δ right = the arm's RIGHT share minus bare's, pooled, with its 95% interval; runs for a verdict = each side's "
           "runs a test needs to tell that gap from chance (80% power): fewer runs than that and the rank is a lead, not a finding",
           "| # | arm | score | quality | cost | runs | sheets | Δ right (95% CI) | runs for a verdict |",
           "|---|---|---|---|---|---|---|---|---|"]
    out += [f"| {i} | {a} | {'tie' if q < 0 else f'{sc:+.3f}'} | {q:+.3f} | x{c:.2f} | {n} | {k} | {g[0]:+.2f} ± {g[1]:.2f} | "
            f"{'—' if g[2] is None else g[2]} |" for i, (a, sc, q, c, n, k, g) in enumerate(kept, 1)]
    worse = sorted((t for t in table if t[2] < -0.01), key=lambda t: t[2])
    out.append("trades quality: " + (", ".join(f"{a} ({q:+.3f})" for a, _, q, *_ in worse) or "none"))
    return out


def held_apart(rows: list[dict], names: set | None = None) -> tuple[list[dict], list[dict]]:
    """(tuned rows, held-out rows): a row is held out when its sheet's file name is in heldout.txt."""
    if names is None:
        names = {line.strip() for line in HELDOUT.read_text(encoding="utf-8").splitlines()
                 if line.strip() and not line.startswith("#")} if HELDOUT.is_file() else set()
    held = [r for r in rows if (r.get("sheet") or "?").split()[0] in names]
    return [r for r in rows if r not in held], held


def favourites_report(rows: list[dict] | None = None, names: set | None = None) -> list[str]:
    """favourites() twice: on the tuned sheets, then on the held-out ones (heldout.txt), never pooled."""
    rows = rows if rows is not None else [json.loads(line) for line in rowsGHM.lines(USAGE) if line.strip()]
    tuned, held = held_apart(rows, names)
    return (["TUNED SHEETS"] + favourites(tuned) + ["", "HELD-OUT SHEETS (heldout.txt; never tuned on)"]
            + (favourites(held) if held else ["no runs on a held-out sheet yet"]))


def favourites_selftest() -> bool:
    """A steady arm outranks a worse one, cost breaks a quality tie, an arm that loses quality is listed apart."""
    row = lambda arm, ok, cost, sheet="s": {"arm": arm, "verdict": "RIGHT" if ok else "WRONG",  # noqa: E731
                                            "cost_list_usd": cost, "sheet": sheet + " abc", "model": "haiku"}
    rows = [row("bare", i % 2, 1.0) for i in range(10)]
    rows += [row("good", True, 0.5) for _ in range(10)] + [row("dear", True, 1.0) for _ in range(10)]
    rows += [row("bad", False, 0.2) for _ in range(10)] + [row("thin", True, 0.1) for _ in range(2)]
    rows += [row("lost", True, 0.1, "other") for _ in range(10)]
    got = favourites(rows)
    names = [line.split(" | ")[1] for line in got[4:-1]]
    good = next(line for line in got if line.startswith("| 1 | good"))
    gap = gap_ci(10, 10, 5, 10)                                 # 1.0 against 0.5: d 0.5, se sqrt(0 + .025) = 0.158
    return (names == ["good", "dear"] and got[-1].startswith("trades quality: bad (") and "thin" not in "".join(got)
            and abs(gap[0] - 0.5) < 1e-9 and abs(gap[1] - 1.96 * 0.025 ** 0.5) < 1e-9 and gap[2] == 8   # 7.85 * .25 / .25 = 7.85 -> 8
            and "+0.50 ± 0.31" in good and "| 8 |" in good and gap_ci(5, 10, 5, 10)[2] is None
            and held_apart(rows, {"other"})[1] == [r for r in rows if r["sheet"].startswith("other")]
            and "no runs on a held-out sheet yet" in favourites_report(rows, set())
            and "lost" not in "\n".join(favourites_report(rows, {"other"})).split("HELD-OUT")[0])


def rent(rows: list[dict] | None = None) -> list[str]:
    """Max's rent ledger (PROTOCOL_RENT_LEDGER: "every order billed against evidence"), for pieces: each
    `<preset>~<piece>` arm against `<preset>` on the same sheet, question, phase, model and implements. A piece's
    receipt is what its absence cost: more list cost, cache written and turns, or fewer right. A piece with no
    receipt is a candidate to merge or cut. One run each side is a lead, and the line says how many runs it rests on."""
    mean = lambda runs, k: sum(float(r.get(k) or 0) for r in runs) / len(runs)  # noqa: E731
    right = lambda runs: f"{sum(r.get('verdict') == 'RIGHT' for r in runs)}/{len(runs)}"  # noqa: E731
    span = lambda runs: [all_cost(r) for r in runs]  # noqa: E731
    def verdict(whole: list, without: list) -> str:
        """RECEIPT when dealing the runs of the two sides out again parts them this far at most ODDS_ONE of the time
        (dealt_chance, on this one question); COSTS the same the other way; else "no receipt yet". "too few runs" when
        the runs are so few that no outcome could reach ODDS_ONE: under 20 possible deals, so under three a side.
        Until 2026-11-27 the rule was "every run without dearer than every run with". At three a side the two rules are
        the same rule. Past that the old one lost strength with every run added (at usage.txt's own noise, a tenth of the
        mean, and a true saving of a fifth it called 61 in 100 at three a side, 14 at eight, 1 at twenty), because one
        unlucky run overlaps the ranges for good. Max, 2026-11-27: "Yes replace that rule"."""
        saves, costs, deals = dealt_chance([(span(whole), span(without))])
        if deals < 1 / ODDS_ONE:
            return "too few runs"
        return "RECEIPT" if saves <= ODDS_ONE else "COSTS" if costs <= ODDS_ONE else "no receipt yet"
    def stale(whole: list, without: list) -> str:
        """A verdict is marked, never changed, when its two sides are not one round (ticket 19, card 010): one side ran
        on a Windows path and the other on a Linux one, or no run of one side is within CONTROL_DAYS of a run of the
        other, so nothing of the control is of the same days. `t` is each machine's own local time with no zone, so a
        gap can be off by the hours between two machines' zones. A row with no `repo` or no readable `t` is not used;
        two Linux machines, or two Windows ones, cannot be told apart from their paths."""
        from datetime import datetime
        machine = lambda runs: {"windows" if re.match(r"[A-Za-z]:", str(r["repo"])) else "posix" for r in runs if r.get("repo")}  # noqa: E731
        if machine(whole) and machine(without) and machine(whole) != machine(without):
            return " (STALE: the two sides ran on different machines)"
        def times(runs: list) -> list:
            out = []
            for r in runs:
                try:
                    out.append(datetime.fromisoformat(str(r.get("t"))).replace(tzinfo=None))
                except ValueError:
                    pass
            return out
        a, b = times(whole), times(without)
        nearest = min((abs((x - y).total_seconds()) for x in a for y in b), default=0.0)
        return f" (STALE: no run of one side is within {CONTROL_DAYS} days of the other; the nearest are {nearest / 86400:.1f} days apart)" \
            if nearest > CONTROL_DAYS * 86400 else ""
    lines = ["| piece | preset | question | runs (with/without) | its absence costs $ | $ with | $ without | cache write | turns | "
             "right with / without | verdict |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for (sheet, q, phase, model, _), pairs in rent_sides(rows):
        for arm, whole, without in pairs:
            name, _, version = arm.partition("@")
            lines.append(f"| {' + '.join(name.split('~')[1:])} | {name.split('~')[0]} {version} | {q}{f' phase {phase}' if phase else ''} ({model}) | "
                         f"{len(whole)}/{len(without)} | {sum(span(without)) / len(without) - sum(span(whole)) / len(whole):+.3f} | "
                         f"{min(span(whole)):.2f}-{max(span(whole)):.2f} | {min(span(without)):.2f}-{max(span(without)):.2f} | "
                         f"{mean(without, 'cache_write') - mean(whole, 'cache_write'):+,.0f} | "
                         f"{mean(without, 'turns') - mean(whole, 'turns'):+.1f} | {right(whole)} / {right(without)} | "
                         f"{verdict(whole, without)}{stale(whole, without)} |")
    return lines if len(lines) > 2 else ["no leave-one-out rows yet: run --exam with --arm <preset> --arm <preset>~<piece>"]


CONTROL_DAYS = 7     # a control older than this against its other side is not today's control


START_PARTS = {      # one switch each; the "full" row is the session as this PC starts it
    "full": [], "no skills or commands": ["--disable-slash-commands"], "no MCP servers": ["--strict-mcp-config"],
    "no user settings": ["--setting-sources", "project,local"], "no hooks": ["--settings", '{"disableAllHooks": true}'],
    "six core tools": ["--tools", "Bash,Read,Edit,Write,Grep,Glob"],
    "per-machine sections moved": ["--exclude-dynamic-system-prompt-sections"]}


def start_session(repo: Path, model: str, extra: list[str]) -> dict:
    """One one-turn headless session in `repo`: its input tokens, its cost, and what it loaded (`loaded`: names)."""
    done = subprocess.run([shutil.which("claude"), "-p", "Reply with the single word OK.", "--model", model,
                           "--output-format", "stream-json", "--verbose", "--max-turns", "1", "--no-session-persistence",
                           *extra], cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          stdin=subprocess.DEVNULL, **CHILD, timeout=600, env=NO_CACHE)
    init, out = {}, {}
    for line in done.stdout.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        init = event if event.get("subtype") == "init" else init
        out = event if event.get("type") == "result" else out
    used = out.get("usage") or {}
    kinds = ("tools", "mcp_servers", "skills", "slash_commands", "plugins", "agents")
    named = lambda item: item.get("name") if isinstance(item, dict) else str(item)  # noqa: E731
    return {"start_tokens": sum(int(used.get(k) or 0) for k in ("input_tokens", "cache_creation_input_tokens",
                                                                  "cache_read_input_tokens")),
            "cost_list_usd": out.get("total_cost_usd"), **{name: len(init.get(name) or []) for name in kinds},
            "loaded": {name: sorted(named(item) for item in init.get(name) or []) for name in kinds}}


def startload(repo: Path, model: str, record: Path | None = USAGE, run=None) -> list[str]:
    """What a session in `repo` carries before anyone types, part by part: one one-turn headless session per switch
    in START_PARTS, its input tokens (input + cache written + cache read). The parts are what every later turn reads
    again (arXiv 2607.12161: the harness's own prefix was 74.7% of billed cost), so this is the number a lean start
    has to lower. One JSON row per part to usage.txt (q `startload`)."""
    lines, full = [], None
    for part, extra in START_PARTS.items():
        got = dict((run or (lambda more: start_session(repo, model, more)))(extra))
        got.pop("loaded", None)
        full = got["start_tokens"] if full is None else full
        lines.append(f"{part:28} {got['start_tokens']:>7,} tokens  ({got['start_tokens'] - full:+,})  "
                     f"{got['skills']} skills, {got['mcp_servers']} MCP, {got['tools']} tools, {got['plugins']} plugins")
        if record is not None:
            rowsGHM.append(record, json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "repo": repo.as_posix(),
                                               "model": model, "q": "startload", "part": part, **got}))
    return lines


def unused_selftest() -> bool:
    import tempfile
    folder = Path(tempfile.mkdtemp())
    use = lambda name, **i: json.dumps({"message": {"content": [{"type": "tool_use", "name": name, "input": i}]}})  # noqa: E731
    (folder / "a.jsonl").write_text("\n".join([use("Read"), use("Skill", skill="caveman:caveman"),
                                               use("mcp__graphify__query_graph"), use("Agent", subagent_type="Explore")]),
                                    encoding="utf-8")
    lines = unused(Path("."), "none", folder, {"tools": ["Read", "Cron"], "skills": ["caveman", "slides"],
                                               "mcp_servers": ["graphify", "claude.ai Notion"], "agents": ["Explore", "Plan"]})
    return ("tools: 1 of 2: Cron" in lines[1] and "skills: 1 of 2: slides" in lines[2]
            and "mcp_servers: 1 of 2: claude.ai Notion" in lines[3] and "agents: 1 of 2: Plan" in lines[4])


def calls_made(paths: list[Path]) -> dict[str, dict[str, int]]:
    """How often transcripts called each tool, skill, MCP server and agent type (a skill by its name after any
    `plugin:`; an MCP tool by its server)."""
    made = {"tools": {}, "skills": {}, "mcp_servers": {}, "agents": {}}
    def count(kind: str, name: str) -> None:
        made[kind][name] = made[kind].get(name, 0) + 1
    for path in paths:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if '"tool_use"' not in line:
                continue
            try:
                content = (json.loads(line).get("message") or {}).get("content")
            except ValueError:
                continue
            for block in content if isinstance(content, list) else []:
                if not isinstance(block, dict) or block.get("type") != "tool_use":
                    continue
                name, given = str(block.get("name") or ""), block.get("input") or {}
                if name.startswith("mcp__"):
                    count("mcp_servers", name.split("__")[1])
                    continue
                count("tools", name)
                if name == "Skill":
                    count("skills", str(given.get("skill") or "").split(":")[-1])
                elif name in ("Agent", "Task"):
                    count("agents", str(given.get("subagent_type") or "general-purpose"))
    return made


def unused(repo: Path, model: str, transcripts: Path = Path.home() / ".claude" / "projects",
           loaded: dict | None = None) -> list[str]:
    """What a session in `repo` loads at start and no transcript on this PC ever called: candidates to cut from the
    start prefix (saver 48 in the wayfinder's catalog). Loaded = one real start (`start_session`); called = every
    transcript under `transcripts`. A candidate is a lead: a thing used once a year may still earn its tokens. The
    names are matched loosely (case, spaces, a `plugin:` prefix), so a miss errs toward "called". Reads only."""
    loaded = loaded or start_session(repo, model, [])["loaded"]
    paths = sorted(transcripts.rglob("*.jsonl"))
    made = calls_made(paths)
    norm = lambda name: str(name).split(":")[-1].replace(" ", "_").replace(".", "_").lower()  # noqa: E731
    lines = [f"{len(paths)} transcripts read; loaded at start in {repo.as_posix()} and never called:"]
    for kind in ("tools", "skills", "mcp_servers", "agents"):
        called = {norm(name) for name in made[kind]}
        never = [name for name in loaded.get(kind, []) if not any(norm(name) == c or norm(name) in c for c in called)]
        lines.append(f"  {kind}: {len(never)} of {len(loaded.get(kind, []))}: {', '.join(never) or 'none'}")
    return lines


def ttl(paths: list[Path], write_1h: float = 2.0, write_5m: float = 1.25, read: float = 0.1) -> dict:
    """Would a 5-minute prompt cache cost less than the 1-hour one on these transcripts? (CLAUDE_CODE_PROMPT_CACHE_TTL,
    "5m" or "1h"; Claude Code's own help: automatic is 1 hour on a subscription, and 1-hour writes are billed higher.)
    Each API call after a session's first, by its gap since the call before: under 5 minutes both caches hold and
    only the write price differs; past 5 minutes the 5-minute cache is gone, so all it would have read is written
    again. Prices in units of the input price. Returns calls, the share of gaps over 5 minutes, and both costs."""
    from datetime import datetime
    out = {"calls": 0, "late": 0, "cost_1h": 0.0, "cost_5m": 0.0}
    for path in paths:
        last, seen = None, set()
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if '"usage"' not in line:
                continue
            try:
                event = json.loads(line)
                message = event.get("message") or {}
                when = datetime.fromisoformat(str(event.get("timestamp")).replace("Z", "+00:00")).timestamp()
            except ValueError:
                continue
            used = message.get("usage")
            if event.get("type") != "assistant" or not used or message.get("id") in seen:
                continue
            seen.add(message.get("id"))
            gap, last = (None if last is None else when - last), when
            if gap is None:
                continue
            wrote, kept = int(used.get("cache_creation_input_tokens") or 0), int(used.get("cache_read_input_tokens") or 0)
            out["calls"] += 1
            out["late"] += gap > 300
            out["cost_1h"] += wrote * write_1h + kept * read
            out["cost_5m"] += (wrote * write_5m + kept * read) if gap <= 300 else (wrote + kept) * write_5m
    return out


# The hooks that answer from what a tool call was given and what it returned, and so can be asked again about calls
# already made. Each has reply(told, ...): the function its own hook runs.
HINDSIGHT = {"trim.same": "kits/shrink/trim/trim.same/trim_same.py", "trim.pointer": "kits/shrink/trim/trim.pointer/trim_pointer.py",
             "breaker.trip": "guards/breaker/breaker.trip/breaker_trip.py",
             "loop.cycle": "guards/loop/loop.cycle/loop_cycle.py",
             # 2026-11-28 savers whose PostToolUse reply needs only the call and its result. Left out, because the
             # replay cannot give them what they need: trim.paths (the session's real cwd; the replay's is a temp
             # folder), tests.syntax (the file on disk after the edit), memory.errors (PostToolUseFailure events),
             # recall.absent and glossary.compile (they act at SessionStart), cache.freeze (needs the repo's files).
             "trim.echo": "kits/shrink/trim/trim.echo/trim_echo.py", "trim.install": "kits/shrink/trim/trim.install/trim_install.py",
             "trim.blob": "kits/shrink/trim/trim.blob/trim_blob.py",
             "trim.predict": "kits/shrink/trim/trim.predict/trim_predict.py", "reads.search": "kits/find/reads/reads.search/read_search.py"}


def hindsight(paths: list[Path]) -> list[str]:
    """What each hook in HINDSIGHT would have done in sessions that already happened: the trace-driven simulation a
    cache design is judged by before it is built (Mattson et al., 1970), with transcripts as the trace. Every tool call
    in `paths` is given, in order, to each hook's own reply(), with its real input and its real result, and what the
    hook answers is counted: outputs it would have replaced, the bytes that would not have entered the context, and
    calls it would have refused. No session is run and no token is spent.

    Bytes alone undercount: what enters the context is read back from the prompt cache on every later call until a
    compaction. So each saved byte is also multiplied by the API calls that followed it in that context ("carried").
    Each hook is asked alone, as if it were the only one installed. A refusal changes nothing downstream here: the
    session goes on as the transcript says it did, so a count of refusals is a floor on turns saved, not a measure.
    An edit is replayed on a copy of the file the transcript recorded, in a temp folder.
    Both forms of transcript are read: a session's own file (`toolUseResult`) and what `claude -p` streams
    (`tool_use_result`), which is what the bench keeps of its exam sessions. A session resumed over several files is one
    session to a hook: what it remembers of the first file it still knows in the next (files are taken oldest first)."""
    import importlib.util
    import inspect
    hooks = {}
    for name, where in HINDSIGHT.items():
        spec = importlib.util.spec_from_file_location("hindsight_" + Path(where).stem, G / where)
        hooks[name] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(hooks[name])
    after_edit = hooks["loop.cycle"].after
    tally = {name: {"acted": 0, "refused": 0, "bytes": 0, "carried": 0} for name in hooks}
    calls = given = 0
    size = lambda thing: len(json.dumps(thing, ensure_ascii=False).encode("utf-8", "replace"))        # noqa: E731
    holder = tempfile.TemporaryDirectory(prefix="hindsight-", ignore_cleanup_errors=True)     # one for the whole run: what a hook
    tmp = holder.name                                                                        # keeps of a session outlives one file
    for number, path in enumerate(paths):
        events = []
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                events.append(json.loads(line))
            except ValueError:
                continue
        events = [e for e in events if isinstance(e, dict)]
        cut = lambda e: bool(e.get("isCompactSummary")) or e.get("subtype") == "compact_boundary"       # noqa: E731
        later, count, ids = [0] * len(events), 0, set()                 # API calls after each line, in the same context
        for i in range(len(events) - 1, -1, -1):
            later[i] = count
            message = events[i].get("message") or {}
            if cut(events[i]):
                count, ids = 0, set()
            elif events[i].get("type") == "assistant" and isinstance(message, dict) and message.get("usage") and message.get("id") not in ids:
                ids.add(message.get("id"))
                count += 1
        named = next((str(e[k]) for e in events for k in ("sessionId", "session_id") if e.get(k)), f"t{number}")
        uses, base = {}, {"session_id": named, "cwd": tmp}      # a session resumed over several files is one session to a hook
        def ask(name: str, told: dict):
            wants = inspect.signature(hooks[name].reply).parameters
            try:
                return hooks[name].reply(told, **({"home": Path(tmp) / name} if "home" in wants else {}))
            except Exception:                                # a hook that cannot take a call leaves it alone, as when live
                return None
        for i, event in enumerate(events):
            content = (event.get("message") or {}).get("content") if isinstance(event.get("message"), dict) else None
            blocks = [b for b in content if isinstance(b, dict)] if isinstance(content, list) else []
            uses.update({b.get("id"): b for b in blocks if b.get("type") == "tool_use"})
            if cut(event):
                for name in hooks:
                    ask(name, {**base, "hook_event_name": "PreCompact"})
            done = next((b for b in blocks if b.get("type") == "tool_result" and b.get("tool_use_id") in uses), None)
            kept = "toolUseResult" if "toolUseResult" in event else "tool_use_result"      # a session's own file; `-p` stream-json
            if not done or kept not in event:
                continue
            use, result = uses[done["tool_use_id"]], event[kept]
            tool, asked = str(use.get("name")), dict(use.get("input") or {})
            edit = tool in ("Edit", "Write", "MultiEdit") and isinstance(result, dict) and asked.get("file_path")
            if edit:                                         # the file as it was, where loop.cycle can read it
                copy = Path(tmp) / "files" / hashlib.sha256(str(asked["file_path"]).encode()).hexdigest()[:16]
                copy.parent.mkdir(exist_ok=True)
                was = result.get("originalFile") if isinstance(result.get("originalFile"), str) else ""
                copy.write_text(was, encoding="utf-8", errors="replace", newline="")
                asked["file_path"] = str(copy)
            told = {**base, "tool_name": tool, "tool_input": asked, "tool_use_id": done["tool_use_id"],
                    **({"agent_id": event["agentId"]} if event.get("agentId") else {})}
            calls += 1
            given += size(result) if tool in ("Bash", "PowerShell", "Read") else 0
            for name in hooks:
                said = ask(name, {**told, "hook_event_name": "PreToolUse"}) or {}
                tally[name]["refused"] += said.get("hookSpecificOutput", {}).get("permissionDecision") == "deny"
            if edit:
                now = after_edit(tool, asked, was)
                copy.write_text(was if now is None else now, encoding="utf-8", errors="replace", newline="")
            for name in hooks:
                if done.get("is_error"):
                    ask(name, {**told, "hook_event_name": "PostToolUseFailure", "error": str(result)})
                    continue
                said = ask(name, {**told, "hook_event_name": "PostToolUse", "tool_response": result}) or {}
                short = said.get("hookSpecificOutput", {}).get("updatedToolOutput")
                if short is not None and size(short) < size(result):
                    tally[name]["acted"] += 1
                    tally[name]["bytes"] += size(result) - size(short)
                    tally[name]["carried"] += (size(result) - size(short)) * later[i]
    holder.cleanup()
    lines = [f"{len(paths)} transcripts, {calls} tool calls asked again; shell and Read results came to {given:,} bytes (~{given // 4:,} tokens).",
             "Each hook alone, on what already happened. carried = tokens kept out x the API calls that would have read them back.", "",
             "| hook | outputs replaced | bytes kept out | of all shell and Read bytes | tokens kept out | carried (token-calls) | calls refused |",
             "|---|---|---|---|---|---|---|"]
    for name, got in tally.items():
        lines.append(f"| {name} | {got['acted']} | {got['bytes']:,} | {got['bytes'] / max(given, 1):.1%} | ~{got['bytes'] // 4:,} | "
                     f"~{got['carried'] // 4:,} | {got['refused']} |")
    return lines


def hindsight_selftest() -> bool:
    """One made-up transcript: a repeated shell output with two API calls after it, the same again after a compaction,
    a command that fails four times, and a file written back and forth."""
    folder, rows = Path(tempfile.mkdtemp()), []
    def call(n: int, tool: str, asked: dict, result, error: bool = False) -> None:
        rows.append({"type": "assistant", "message": {"id": f"m{n}", "usage": {"input_tokens": 1},
                                                      "content": [{"type": "tool_use", "id": f"u{n}", "name": tool, "input": asked}]}})
        rows.append({"type": "user", ("toolUseResult" if n != 2 else "tool_use_result"): result,      # call 2 as `-p` writes it
                     "message": {"content": [{"type": "tool_result", "tool_use_id": f"u{n}", "is_error": error}]}})
    shell = lambda text: {"stdout": text, "stderr": "", "interrupted": False, "isImage": False}        # noqa: E731
    call(1, "Bash", {"command": "git status"}, shell("x" * 1000))
    call(2, "Bash", {"command": "git status"}, shell("x" * 1000))          # replaced; m3 and m4 would read it back
    call(3, "Bash", {"command": "ls"}, shell("a"))
    call(4, "Bash", {"command": "pwd"}, shell("b"))
    rows.append({"type": "system", "subtype": "compact_boundary"})
    call(5, "Bash", {"command": "git status"}, shell("x" * 1000))          # the first copy left with the compaction
    for n in range(6, 10):
        call(n, "Bash", {"command": "make"}, "Error: Exit code 2", error=True)      # the fourth is refused
    for n, (was, now) in enumerate([("A", "B"), ("B", "A"), ("A", "B"), ("B", "A")], start=10):
        call(n, "Write", {"file_path": "/r/f.py", "content": now}, {"type": "update", "filePath": "/r/f.py", "content": now, "originalFile": was})
    (folder / "a.jsonl").write_text("\n".join(json.dumps(row) for row in rows) + "\nnot json\n", encoding="utf-8")
    row = {line.split(" | ")[0].strip("| "): [cell.strip(" |~") for cell in line.split(" | ")[1:]] for line in hindsight([folder / "a.jsonl"])[5:]}
    saved = int(row["trim.same"][1].replace(",", "")) if row.get("trim.same") else 0
    return (row["trim.same"][0] == "1" and 700 < saved < 1000 and row["trim.same"][4] == f"{saved * 2 // 4:,}"
            and row["breaker.trip"][5] == "1" and row["loop.cycle"][5] == "1" and row["trim.pointer"][0] == "0")


def ttl_selftest() -> bool:
    import tempfile
    folder = Path(tempfile.mkdtemp())
    call = lambda second, wrote, kept, n: json.dumps({"type": "assistant", "timestamp": f"2026-11-23T10:{second // 60:02d}:{second % 60:02d}Z",  # noqa: E731
                                                     "message": {"id": n, "usage": {"cache_creation_input_tokens": wrote, "cache_read_input_tokens": kept}}})
    (folder / "a.jsonl").write_text("\n".join([call(0, 100, 0, "a"), call(30, 10, 100, "b"), call(30, 10, 100, "b"),
                                               call(630, 10, 110, "c")]), encoding="utf-8")
    got = ttl([folder / "a.jsonl"])
    return (got["calls"] == 2 and got["late"] == 1 and abs(got["cost_1h"] - (20 + 10 + 20 + 11)) < 1e-9
            and abs(got["cost_5m"] - (12.5 + 10 + 150)) < 1e-9)


def rent_crash_selftest() -> bool:
    """A session that stopped on an API error is no run of either side (2026-12-13: 101 such sessions, graded WRONG at
    about $0, sat in usage.txt; nextGHM.graded and paired() already left them out, rent_sides did not)."""
    row = lambda arm, stop: {"sheet": "s", "q": "x", "model": "m", "arm": arm, "verdict": "WRONG",  # noqa: E731
                             "cost_list_usd": 0, "stop": stop}
    sides = rent_sides([row("p", "completed"), row("p~k", "api_error"), row("p~k", "completed")])
    pairs = [pair for _, ps in sides for pair in ps]
    return len(pairs) == 1 and len(pairs[0][2]) == 1


def rent_selftest() -> bool:
    """The rent ledger and the start-load table on made-up rows: no session, no tokens."""
    row = lambda arm, cost, cw, right="RIGHT": {"sheet": "s", "q": "x", "model": "m", "arm": arm,  # noqa: E731
                                                  "cost_list_usd": cost, "cache_write": cw, "turns": 3, "verdict": right}
    lines = rent([row("p", 0.5, 100), row("p~a", 0.7, 300), row("p~b", 0.4, 90, "WRONG"), row("bare", 0.9, 9)])
    faked = startload(Path("."), "none", record=None, run=lambda extra: {"start_tokens": 1000 - 100 * len(extra),
                      "cost_list_usd": 0, "tools": 1, "mcp_servers": 0, "skills": 0, "slash_commands": 0, "plugins": 0, "agents": 0})
    return (any(l.startswith("| a | p ") and "+0.200" in l and "+200" in l for l in lines)
            and any(l.startswith("| b | p ") and "-0.100" in l and "1/1 / 0/1" in l and "too few runs" in l for l in lines)
            and "RECEIPT" in rent([row("p", c, 1) for c in (0.3, 0.35, 0.4)] + [row("p~a", c, 1) for c in (0.5, 0.6, 0.7)])[2]
            and "no receipt yet" in rent([row("p", c, 1) for c in (0.3, 0.5, 0.6)] + [row("p~a", c, 1) for c in (0.4, 0.6, 0.7)])[2]
            and rent_stale_selftest(row)
            and unused_selftest() and ttl_selftest() and len(lines) == 5 and len(faked) == len(START_PARTS) and "(-100)" in faked[1])


def rent_stale_selftest(row) -> bool:
    """A verdict is marked STALE when its control ran on another machine or no run of it is within CONTROL_DAYS, to
    the second, and only then; a time that cannot be read, or one with a zone beside one without, breaks nothing."""
    def last(with_times: list, without_times: list, repo_with: str = "/home/x", repo_without: str = "/home/x") -> str:
        on = lambda arm, times, repo: [dict(row(arm, c, 1), t=when, repo=repo)  # noqa: E731
                                       for when, c in zip(times, (0.3, 0.35, 0.4) if arm == "p" else (0.5, 0.6, 0.7))]
        return rent(on("p", with_times, repo_with) + on("p~a", without_times, repo_without))[2]
    day20 = ["2026-11-20T00:00:00", "2026-11-20T01:00:00", "2026-11-20T02:00:00"]
    at = lambda stamp: [stamp, "2026-11-01T00:00:00", "2026-11-02T00:00:00"]  # noqa: E731
    return ("RECEIPT |" in last(day20, day20) and "RECEIPT |" in last(day20, at("2026-11-13T00:00:00"))          # 7 days to the second: one round
            and "RECEIPT (STALE: no run of one side is within 7 days" in last(day20, at("2026-11-12T23:59:59"))   # one second more
            and "STALE" in last(at("2026-11-12T23:59:59"), day20)
            and "STALE" not in last(day20, ["2026-11-01T00:00:00", "2026-11-19T00:00:00", "2026-12-25T00:00:00"])  # one fresh run of the control
            and "different machines" in last(day20, day20, "C:/GithubMaster", "/home/user/GithubMaster")
            and "RECEIPT |" in last(day20, ["2026-11-20T00:00:00Z", "not a time", "2026-11-20T03:00:00+02:00"])
            and "STALE" not in rent([row("p", c, 1) for c in (0.3, 0.35, 0.4)] + [row("p~a", c, 1) for c in (0.5, 0.6, 0.7)])[2])


def helper_selftest(tmp: Path) -> bool:
    """helper_cost on a fake Claude home: a helper's new transcript in the copy's folder (or under it) is billed, one
    that was there before, the lead's own kept one, and one of a folder that only starts with the same letters are not."""
    home, copy = tmp / "home", tmp / "exam-x" / "wide"
    copy.mkdir(parents=True)
    slug = re.sub(r"[^A-Za-z0-9]", "-", str(copy.resolve()))
    def say(folder: str, name: str, mid: str, tokens: int) -> None:
        line = {"type": "assistant", "message": {"id": mid, "model": "claude-haiku-5-5", "usage": {
            "input_tokens": tokens, "output_tokens": 0, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
        (home / "projects" / folder).mkdir(parents=True, exist_ok=True)
        (home / "projects" / folder / f"{name}.jsonl").write_text(json.dumps(line) + "\n", encoding="utf-8")
    was = os.environ.get("CLAUDE_CONFIG_DIR")
    os.environ["CLAUDE_CONFIG_DIR"] = str(home)
    try:
        say(slug, "old", "m0", 50_000)
        before = helper_transcripts(copy)
        say(slug, "helper", "m1", 50_000)              # $0.005 at $0.10 a million
        say(slug + "-sub", "deeper", "m2", 50_000)     # a helper started in a folder of the copy
        say(slug, "lead", "m3", 50_000)                # the lead's own kept session
        say(slug + "2", "other", "m4", 50_000)         # another copy whose path only starts the same
        got = helper_cost(copy, before, "lead")
        none = helper_cost(copy, helper_transcripts(copy), "lead")
    finally:
        os.environ.pop("CLAUDE_CONFIG_DIR") if was is None else os.environ.update(CLAUDE_CONFIG_DIR=was)
    return (got.get("helpers") == 2 and abs(got.get("helpers_usd", 0) - 0.01) < 1e-9 and none == {}
            and all_cost({"cost_list_usd": 0.3, "helpers_usd": 0.01}) == 0.31 and all_cost({"cost_list_usd": 0.3}) == 0.3)


def remotes_selftest() -> bool:
    """A repo whose branch tracks a remote: its exam copy reaches the session with no remote, so the bench's own
    commits do not read as unpushed work (gate.base runs every check at every stop when they do), and the real repo
    keeps its remote. No session, no tokens."""
    with tempfile.TemporaryDirectory(prefix="remotes-test-", ignore_cleanup_errors=True) as tmp:
        far, repo, seen = Path(tmp) / "far.git", Path(tmp) / "repo", {}
        git = lambda *a, at=repo: subprocess.run(["git", *NOMACHINE, "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=at,
                                                 capture_output=True, text=True)
        subprocess.run(["git", "init", "-q", "--template=", "--bare", str(far)], check=True)
        repo.mkdir()
        git("init", "-q")
        (repo / "a.txt").write_text("a", encoding="utf-8")
        git("add", "a.txt")
        git("commit", "-q", "--no-verify", "-m", "a")
        git("remote", "add", "origin", str(far))
        git("push", "-q", "-u", "origin", "HEAD")
        def sit(copy: Path, question: str, model: str) -> dict:
            seen["remotes"] = git("remote", at=copy).stdout.split()
            seen["upstream"] = git("rev-parse", "--abbrev-ref", "@{u}", at=copy).returncode == 0
            return {"answer": "1", "tokens": 1, "seconds": 0, "cost": 0.0}
        exam(repo, {"q": [{"id": "a", "ask": "a", "key": "python -c \"print('n 1')\"", "pick": r"^n (\d+)"}]}, "none",
             Path(tmp) / "exams.txt", ask=sit, quiet=True)
        # the real repo keeps both; the copy has neither (no upstream: gate.base sees no unpushed commits)
        return (seen == {"remotes": [], "upstream": False} and git("remote").stdout.split() == ["origin"]
                and git("rev-parse", "--abbrev-ref", "@{u}").returncode == 0)


def fill_selftest() -> bool:
    """A late question's fill is pasted in front of its ask, only the lines it names; one over FILL_MAX, or of a file
    that is not there, stops the exam before any session is asked (exit 2). No session, no tokens."""
    with tempfile.TemporaryDirectory(prefix="fill-test-", ignore_cleanup_errors=True) as tmp:
        repo, record, asked = Path(tmp) / "repo", Path(tmp) / "exams.txt", []
        (repo / ".claude").mkdir(parents=True)
        (repo / ".claude" / "settings.json").write_text('{"hooks": {}}', encoding="utf-8")
        (repo / "data.txt").write_text("alpha\nbravo\ncharlie\ndelta\n", encoding="utf-8")
        (repo / "big.txt").write_text("x" * (FILL_MAX + 1), encoding="utf-8")
        def kept(copy: Path, text: str, model: str, sources: str, session=None, persist=False, **how) -> dict:
            asked.append(text)
            return {"answer": "" if text == "one" else "3", "seconds": 0, "cost": 0.0, "tokens": 1, "session": "s1"}
        late = {"id": "l", "build": True, "ask": "one", "key": "python -c \"print('ok')\"",
                "then": [{"id": "a", "ask": "count", "key": "python -c \"print('n 3')\"", "pick": r"^n (\d+)",
                          "fill": {"path": "data.txt", "lines": [2, 3]}}]}
        exam(repo, {"q": [late]}, "none", record, ask=kept, quiet=True)
        pasted = len(asked) == 2 and "bravo\ncharlie" in asked[1] and "alpha" not in asked[1] and "delta" not in asked[1] \
            and asked[1].endswith("count")
        codes = []
        for fill in ({"path": "big.txt"}, {"path": "gone.txt"}):
            before = len(asked)
            code = exam(repo, {"q": [{**late, "then": [{**late["then"][0], "fill": fill}]}]}, "none", record, ask=kept, quiet=True)
            codes.append((code, len(asked) - before))
    return pasted and codes == [(2, 0), (2, 0)]


def arms_install(repo: Path, arms: list[str], apply=None) -> list[str]:
    """Every arm's preset installed once into a throwaway copy of `repo` before the first session of any arm: one
    line per arm that refuses. An arm that cannot install used to be found only when its turn came, after the arms
    before it had spent their sessions (2026-12-05: x-defs-where listed index.defs without dupes.graph; bare's
    5 sessions ran, then the arm stopped). Whether a piece's needs are met depends on the repo too (dupes.graph
    needs graphify in the repo's .mcp.json), so the trial is a real install, not a read of the preset. No tokens."""
    apply, said = apply or apply_arm, []
    for arm in dict.fromkeys(a for a in arms if a and a != "bare"):
        with tempfile.TemporaryDirectory(prefix="arm-trial-", ignore_cleanup_errors=True) as tmp:
            copy = Path(tmp) / "copy"
            try:                               # the copy too: a copy that fails is this arm's line, not the bench's end
                shutil.copytree(repo, copy, symlinks=True, copy_function=_copy_if_there,   # a vanished file is skipped
                                ignore=lambda folder, names: {n for n in names if n in COPY_SKIP or n == "index.lock"})
                if (copy / ".git").is_file():  # a worktree's pointer: left in, an installer could write the real .git
                    (copy / ".git").unlink()
                    subprocess.run(["git", "init", "-q"], cwd=copy, check=True, capture_output=True)
                shutil.rmtree(copy / ".claude", ignore_errors=True)
                apply(arm, copy)
            except (SystemExit, Exception) as why:     # any refusal or crash is this arm's line, not the bench's end
                said.append(f"arm {arm}: {'' if isinstance(why, SystemExit) else type(why).__name__ + ': '}{why}")
    return said


def arms_install_selftest() -> bool:
    """An arm that refuses is named, one that installs is not, bare is never tried, and the repo is left as it was."""
    with tempfile.TemporaryDirectory(prefix="arm-trial-test-", ignore_cleanup_errors=True) as tmp:
        repo, tried = Path(tmp) / "repo", []
        (repo / ".claude").mkdir(parents=True)
        (repo / "keep.txt").write_text("x", encoding="utf-8")
        def fake(arm: str, copy: Path) -> None:
            tried.append(arm)
            (copy / "written").write_text(arm, encoding="utf-8")
            if arm == "broken":
                raise SystemExit("STOPPED at kits/x: needs y installed first")
            if arm == "crash":
                raise ValueError("bad json")
        said = arms_install(repo, ["bare", "fine", "broken", "crash", "fine", None], apply=fake)
        return (tried == ["fine", "broken", "crash"] and len(said) == 2 and said[0].startswith("arm broken: STOPPED")
                and said[1] == "arm crash: ValueError: bad json"
                and not (repo / "written").exists() and (repo / ".claude").is_dir())


def preflight_selftest() -> bool:
    """A copy whose gate fails is refused before any session is asked, exit 2, and the copy is left as it was; one
    whose gate passes is asked; a copy with no gate is asked; a copy whose autoCompactWindow is under Claude Code's
    minimum is refused. No session, no tokens."""
    with tempfile.TemporaryDirectory(prefix="preflight-test-", ignore_cleanup_errors=True) as tmp:
        repo, record, asked = Path(tmp) / "repo", Path(tmp) / "exams.txt", []
        (repo / GATE).parent.mkdir(parents=True)
        (repo / GATE).write_bytes((G / "checks" / "gate" / "gate.base" / "check_gate.py").read_bytes())
        (repo / ".claude" / "settings.json").write_text('{"hooks": {}}', encoding="utf-8")
        (repo / "config").mkdir()
        sheet = {"q": [{"id": "a", "ask": "a", "key": "python -c \"print('n 1')\"", "pick": r"^n (\d+)"}]}
        def sit(copy: Path, question: str, model: str) -> dict:
            asked.append(question)
            return {"answer": "1", "tokens": 1, "seconds": 0, "cost": 0.0}
        codes = []
        for check in ("python -c \"open('left', 'w'); raise SystemExit(1)\"", "python -c \"print('fine')\""):
            (repo / "config" / "checks.txt").write_text(check + "\n", encoding="utf-8")
            codes.append((exam(repo, sheet, "none", record, ask=sit, quiet=True, gate_first=True), len(asked)))
        (repo / GATE).unlink()
        codes.append((exam(repo, sheet, "none", record, ask=sit, quiet=True, gate_first=True), len(asked)))
        # a window Claude Code ignores is refused; one it accepts is asked (the local file overrides the project's)
        for window in (80000, 300000):
            (repo / ".claude" / "settings.local.json").write_text(json.dumps({"autoCompactWindow": window}), encoding="utf-8")
            codes.append((exam(repo, sheet, "none", record, ask=sit, quiet=True, gate_first=True), len(asked)))
        # the failing check writes `left` in the throwaway trial copy; the repo the exam copies must not get it
        return codes == [(2, 0), (0, 1), (0, 2), (2, 2), (0, 3)] and not (repo / "left").exists() and not any(Path(tmp).glob("**/left"))


def exam_selftest() -> bool:
    """The exam's own check: no session, no tokens. A fake sitter, keys that print, fail and need the sheet's env."""
    say = {"n": "7", "rule": "`close > a`.", "broken": "x", "wrong": "8", "yes": "Yes.", "near": "Answer: -0.032"}
    def sit(repo: Path, question: str, model: str) -> dict:
        off = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8")).get("disableAllHooks")
        return {"answer": say[question] if off else "", "tokens": 1, "seconds": 0, "cost": 0.0}
    sheet = {"env": {"EXAM_N": 7}, "q": [
        {"id": "n", "ask": "n", "key": "python -c \"import os; print('n ' + os.environ['EXAM_N'])\"", "pick": r"^n (\d+)"},
        {"id": "rule", "ask": "rule", "key": "python -c \"print('rule close >  a')\"", "pick": r"^rule (.+)$"},
        {"id": "broken", "ask": "broken", "key": "python -c \"raise SystemExit(1)\"", "pick": r"(.+)"},
        {"id": "wrong", "ask": "wrong", "key": "python -c \"print('n 7')\"", "pick": r"^n (\d+)"},
        {"id": "yes", "ask": "yes", "key": "python -c \"print('record verifies')\"", "pick": r"^record (\S+)",
         "map": {"verifies": "yes"}, "default": "no"},
        {"id": "near", "ask": "near", "key": "python -c \"print('d -0.0317')\"", "pick": r"^d (\S+)", "tolerance": 0.0005}]}
    with tempfile.TemporaryDirectory(prefix="exam-test-", ignore_cleanup_errors=True) as tmp:
        repo, record = Path(tmp) / "repo", Path(tmp) / "exams.txt"
        (repo / ".claude").mkdir(parents=True)
        (repo / ".claude" / "settings.json").write_text('{"hooks": {}}', encoding="utf-8")
        code = exam(repo, sheet, "none", record, ask=sit, label="selftest", quiet=True)
        lines = record.read_text(encoding="utf-8").splitlines()
        def work(copy: Path, text: str, model: str, sources: str, **how) -> dict:   # each phase leaves its own file
            (copy / text).write_text("done", encoding="utf-8")
            return {"answer": "", "tokens": 1, "seconds": 0, "cost": 0.0}
        both = "python -c \"import os; raise SystemExit(not (os.path.isfile('one') and os.path.isfile('two')))\""
        exam(repo, {"q": [{"id": "r", "build": True, "ask": "one", "resume": "two", "key": both}]}, "none", record,
             ask=work, quiet=True)
        resumed = record.read_text(encoding="utf-8").splitlines()[-1]
        # --keep-phase1 then --from-phase1: the replay starts from session 1's files and runs only session 2
        saves, sat = Path(tmp) / "phase1", []
        def logged(copy: Path, text: str, model: str, sources: str, **how) -> dict:
            sat.append(text)
            return work(copy, text, model, sources, **how)
        rq = {"q": [{"id": "r", "build": True, "ask": "one", "resume": "two", "key": both}]}
        exam(repo, rq, "none", record, ask=logged, quiet=True, keep1=saves)
        before = record.read_text(encoding="utf-8")
        again = Path(tmp) / "replay.md"      # the verdict of the replay: --from-phase1 itself writes no exams line
        exam(repo, rq, "none", again, ask=logged, quiet=True, from1=saves)
        replay_ok = (sat == ["one", "two", "two"] and (saves / "r" / "copy" / "one").is_file()
                     and not (saves / "r" / "copy" / "two").is_file() and "| 1/1 right |" in again.read_text(encoding="utf-8")
                     and record.read_text(encoding="utf-8") == before)
        asked = []           # the late questions: each must reach the session the work kept, and be graded on its own
        def kept(copy: Path, text: str, model: str, sources: str, session=None, persist=False, **how) -> dict:
            asked.append((text, session, persist))
            if text in ("one", "two"):
                (copy / text).write_text("done", encoding="utf-8")
            return {"answer": {"one": "", "two": "", "seven": "7", "eight": "9"}[text], "seconds": 0, "cost": 0.0,
                    "tokens": {"one": 1, "seven": 3, "eight": 6, "two": 10}[text], "session": "s1"}   # so far, as --resume says
        seven = "python -c \"print('n 7')\""
        late = {"id": "l", "build": True, "ask": "one", "key": "python -c \"import os; raise SystemExit(not os.path.isfile('one'))\"",
                "then": [{"id": "a", "ask": "seven", "key": seven, "pick": r"^n (\d+)"},
                         {"id": "b", "ask": "eight", "key": "python -c \"print('n 8')\"", "pick": r"^n (\d+)"}]}
        exam(repo, {"q": [late]}, "none", record, ask=kept, quiet=True)
        lated = record.read_text(encoding="utf-8").splitlines()[-1]
        exam(repo, {"q": [{**late, "then": late["then"][:1]}]}, "none", record, ask=kept, quiet=True)
        good = record.read_text(encoding="utf-8").splitlines()[-1]
        made = "python -c \"import os; raise SystemExit(not os.path.isfile('{}'))\""   # later work, graded at the end
        exam(repo, {"q": [{**late, "then": late["then"][:1] + [{"id": "w", "build": True, "ask": "two", "key": made.format("two")}]}]},
             "none", record, ask=kept, quiet=True)
        worked = record.read_text(encoding="utf-8").splitlines()[-1]
        exam(repo, {"q": [{**late, "then": late["then"][:1] + [{"id": "w", "build": True, "ask": "two", "key": made.format("three")}]}]},
             "none", record, ask=kept, quiet=True)
        unworked = record.read_text(encoding="utf-8").splitlines()[-1]
        helpers = helper_selftest(Path(tmp))
    return (helpers and code == 0 and len(lines) == 2 and "| 4/5 right | 1 no key | 0 no answer |" in lines[1]
            and "| 1/1 right |" in resumed and "| 2 tokens |" in resumed and replay_ok
            and "| 0/1 right |" in lated and "| 6 tokens |" in lated and "| 1/1 right |" in good and "| 1/1 right |" in worked and "| 0/1 right |" in unworked
            and asked[:3] == [("one", None, True), ("seven", "s1", True), ("eight", "s1", True)])


def keep(repo: Path, sheet: dict) -> list[str]:
    """Grades kept like code (ticket 19, card 86). A build question's reference solution is what reference_of() finds
    (or the older `<question id>.reference.patch` beside the sheet), so no copy a session works in holds it, and the sheet's text
    (and so its label, which rounds are pooled by) does not change when one is added. Each is graded twice by exam() with no session: untouched, where the
    grade must say WRONG, and with the patch applied, where it must say RIGHT. Anything else is a fault: the grade
    passes the repo as committed, or its one known right answer no longer applies or no longer passes (a preset
    added on 2026-11-24 made the wide task's ask ambiguous and a round was run before anyone knew). Run it after
    every batch of new pieces and before a round is paid for. Returns the faults; none means every grade holds."""
    def idle(copy: Path, *said, **how) -> dict:
        return {"answer": "", "tokens": 0, "seconds": 0, "cost": 0.0}
    found = []
    for q in [q for q in sheet.get("q") or [] if q.get("build")]:
        # `reference` names another question's patch when the work is the same, so the patch is never copied (a twin)
        beside = (Path(sheet["_dir"]) / f"{q['id']}.reference.patch").resolve()       # the older place, still read
        patches = [beside] if beside.is_file() and not q.get("reference") else reference_of(sheet, q)
        patch = next((p for p in patches if not p.is_file()), patches[0])
        if not patch.is_file():
            found.append(f"{q['id']}: no reference solution is kept beside the sheet ({patch.name})")
            continue
        def solve(copy: Path, *said, **how) -> dict:       # every patch, once: the first turn applies them all
            if not (copy / ".keep-applied").exists():
                for one in patches:
                    subprocess.run(["git", "apply", "--whitespace=nowarn", str(one)], cwd=copy, capture_output=True)
                (copy / ".keep-applied").write_text("", encoding="utf-8")
            return idle(copy)
        for ask, want, fault in ((idle, "| 0/1 right |", "the grade passes on the repo as committed"),
                                 (solve, "| 1/1 right |", f"the reference {patch.name} no longer applies, or no longer passes")):
            with tempfile.TemporaryDirectory(prefix="keep-", ignore_cleanup_errors=True) as tmp:
                record = Path(tmp) / "record.txt"
                exam(repo, {**sheet, "q": [{**q, "resume": "", "then": [i for i in q.get("then") or [] if i.get("build")]}]},
                     "none", record, ask=ask, quiet=True)
                found += [f"{q['id']}: {fault}"] * (want not in record.read_text(encoding="utf-8"))
    return found


def keep_selftest() -> bool:
    """A grade that holds gives no fault; one that passes as committed, a patch that does not apply, and a build
    question with no reference each give one."""
    key = "python -c \"raise SystemExit(open('a.txt').read().strip() != 'new')\""
    patch = "--- a/a.txt\n+++ b/a.txt\n@@ -1 +1 @@\n-old\n+new\n"
    with tempfile.TemporaryDirectory(prefix="keep-test-", ignore_cleanup_errors=True) as tmp:
        repo, side = Path(tmp) / "repo", Path(tmp) / "sheet"
        (repo / ".claude").mkdir(parents=True)
        side.mkdir()
        (repo / ".claude" / "settings.json").write_text('{"hooks": {}}', encoding="utf-8")
        (repo / "a.txt").write_text("old\n", encoding="utf-8", newline="\n")   # as its patches: CRLF would not apply
        (side / "good.reference.patch").write_text(patch, encoding="utf-8", newline="\n")
        (side / "stale.reference.patch").write_text(patch.replace("-old", "-older"), encoding="utf-8", newline="\n")
        def faults(ident: str, **q) -> int:
            return len(keep(repo, {"_dir": str(side), "q": [{"id": ident, "build": True, "ask": "x", "key": key, **q}]}))
        return (faults("good") == 0 and faults("stale") == 1 and faults("none-kept") == 1
                and faults("good", key="python -c \"pass\"") == 1)


def base_selftest() -> bool:
    """A sheet with `base` grades the files as that commit has them, not as they stand (a.txt: committed `old`,
    then `new`, and the key wants `old`), never holds the hidden folder even where the base committed it, and a base
    that cannot be read falls back to the files as they stand (the key sees `new`: WRONG) without stopping. A folder
    in COPY_SKIP stays out though the base committed it, and a base that cannot be unpacked leaves no half copy."""
    key = ("python -c \"import os; raise SystemExit(open('a.txt').read().strip() != 'old' or os.path.exists('side') "
           "or os.path.exists('__pycache__'))\"")
    with tempfile.TemporaryDirectory(prefix="base-test-", ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "repo"
        (repo / "side").mkdir(parents=True)
        (repo / "side" / "answer.txt").write_text("hidden\n", encoding="utf-8")
        (repo / "a.txt").write_text("old\n", encoding="utf-8")
        (repo / "__pycache__").mkdir()
        (repo / "__pycache__" / "x.txt").write_text("skip\n", encoding="utf-8")
        run = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@localhost", *a], cwd=repo,  # noqa: E731
                                        check=True, capture_output=True, text=True).stdout.strip()
        run("init", "-q")
        run("add", "-A", "-f")
        run("commit", "-q", "--no-verify", "-m", "old")
        first = run("rev-parse", "HEAD")
        (repo / "a.txt").write_text("new\n", encoding="utf-8")
        run("commit", "-q", "--no-verify", "-am", "new")
        idle = lambda copy, text, model, sources, **how: {"answer": "", "tokens": 0, "seconds": 0, "cost": 0.0}  # noqa: E731
        def right(base: str) -> bool:
            record = Path(tmp) / "record.txt"
            exam(repo, {"_dir": str(repo / "side"), "base": base, "q": [{"id": "b", "build": True, "ask": "x", "key": key}]},
                 "none", record, ask=idle, quiet=True)
            return "| 1/1 right |" in record.read_text(encoding="utf-8").splitlines()[-1]
        side = Path(tmp) / "sheets"
        side.mkdir()
        (side / "base.txt").write_text(f"# pins\n* = {first}\nother.toml = abc\n", encoding="utf-8")
        read = sheet_of(side / "a.toml", 'q = []')
        from unittest import mock
        half = Path(tmp) / "half"
        def broke(*args, **how):      # some files out, then the unpack fails
            (half / "part").mkdir(parents=True)
            raise tarfile.TarError("planted")
        with mock.patch.object(tarfile.TarFile, "extractall", broke):
            unpacked = exam_base(repo, first, half, set())
        broken = Path(tmp) / "broken"
        broken.mkdir()
        (broken / "base.txt").write_bytes(b"\xff\xfe* = abc\n")
        return not unpacked and not half.exists() and "base" not in sheet_of(broken / "a.toml", "") and right(first) and not right("0" * 40) and read.get("base") == first and \
            sheet_of(side / "other.toml", "")["base"] == "abc" and "base" not in sheet_of(Path(tmp) / "a.toml", "")


def packed(head: str, items: list[str], tail: str = ".", width: int = WRAP) -> list[str]:
    """`head` then the items, comma-joined, as lines of at most `width` characters (an item longer than that
    gets a line of its own). Markdown joins the lines back into one paragraph; Read sees each line whole."""
    lines, line = [], head
    for item in items:
        if line != head and len(line) + len(item) + 2 > width:
            lines.append(line + ",")
            line = item
        else:
            line = (line + ", " if line != head else line + " ") + item
    return lines + [line + tail]


def key_fail(failed: dict[str, str], budget: int = 800) -> dict[str, str]:
    """The last lines each failed key printed, each cut from the front until all of them, as JSON, fit in
    `budget` characters (the row writer passes what the rest of the row leaves of 1900: Read cuts a line at 2000)."""
    keep = {work: text[-400:] for work, text in failed.items()}
    while len(json.dumps(keep)) > budget and any(keep.values()):
        longest = max(keep, key=lambda work: len(keep[work]))
        keep[longest] = keep[longest][max(len(keep[longest]) // 4, 1):]
    return keep


def render_grid(names: list[str], cells: dict[tuple[str, str], str]) -> list[str]:
    """The pair grid as tables of as many columns as fit in WRAP characters a line. Every table has every row,
    so a piece's row is its line in each table, read table after table."""
    lines = ["Row = installed first. Column = installed on top of it. ✓ = both installed, nothing of the "
             "first was dropped or overwritten, a second install changed nothing, and the start's own check "
             "still passes. The columns run on in the next table when they do not fit in one line.", ""]
    shown = {(f, t): "✓" if cells[f, t] == "ok" else "✗ " + cells[f, t] for f in names for t in names
             if not cells[f, names[0]].startswith("first:")}
    lead = max([len("| first \\ then |")] + [
        len(f"| **{short(f)}** | cannot go first: {cells[f, names[0]][6:]} |") if cells[f, names[0]].startswith("first:")
        else len(f"| **{short(f)}** |") for f in names])
    blocks, block, used = [], [], lead
    for then in names:
        width = max([len(short(then))] + [len(shown[f, then]) for f in names if (f, then) in shown]) + 3
        if block and used + width > WRAP:
            blocks.append(block)
            block, used = [], lead
        block.append(then)
        used += width
    blocks += [block] if block else []
    for number, block in enumerate(blocks):
        lines += ([""] if number else []) + ["| first \\ then | " + " | ".join(short(n) for n in block) + " |",
                                             "|---|" + "---|" * len(block)]
        for first in names:
            row = cells[first, names[0]]
            if row.startswith("first:"):
                lines.append(f"| **{short(first)}** | " + f"cannot go first: {row[6:]} |" + " |" * (len(block) - 1))
                continue
            lines.append(f"| **{short(first)}** | " + " | ".join(shown[first, t] for t in block) + " |")
    no_installer = sorted(p.relative_to(G).as_posix() for kind in KINDS
                          for p in (G / kind).glob("*/*") if p.is_dir() and not (p / "install.py").is_file())
    return lines + ["", *packed("No `install.py`, so not in the grid:", [f"`{p}`" for p in no_installer] or ["none"])]


def last_proof(name: str, order: list, verdict: str, page: str | None = None, on_path=shutil.which) -> str:
    """The stack's ✓ row already in STACKS.md, when this run could not prove it for want of a program and not of a
    piece: `needs-deck` on a machine without Deck says nothing about the stack. '' when the row is to be written new:
    any other verdict, a needed piece, a program that is here, the pieces changed since, or no ✓ row to keep.
    2026-12-18: a cloud run without Deck wrote ✗ over the stack deck row proven on Max's PC, and the checkup failed."""
    need = verdict[6:] if verdict.startswith("needs-") else ""
    if not need or need in {short(piece) for piece in pieces()} or on_path(need):
        return ""
    page = (OUT.read_text(encoding="utf-8") if OUT.is_file() else "") if page is None else page
    start = f"| **{name}** | {' + '.join(short(p) for p in order)} | ✓ |"
    return next((line for line in page.splitlines() if line.startswith(start)), "")


def held_selftest() -> bool:
    """last_proof keeps a ✓ row only for a missing program; carried counts graph_fresh's start hook as folded only
    once graph_map's is wired."""
    order = ["kits/limit/budget/budget.deck", "kits/remember/shutdown/shutdown.stub"]
    good = "| **stack deck** | budget.deck + shutdown.stub | ✓ | 5 |"
    none = lambda name: None  # noqa: E731
    kept = last_proof("stack deck", order, "needs-deck", good, none) == good
    here = last_proof("stack deck", order, "needs-deck", good, lambda name: "/bin/deck") == ""
    piece = last_proof("stack deck", order, "needs-" + short(pieces()[0]), good, none) == ""
    other = last_proof("stack deck", order, "drops", good, none) == "" and last_proof("stack deck", order, "ok", good, none) == ""
    changed = last_proof("stack deck", order[:1], "needs-deck", good, none) == ""
    failed = last_proof("stack deck", order, "needs-deck", good.replace("✓", "✗ error"), none) == ""
    group = lambda script: "hook:SessionStart:" + json.dumps({"hooks": [{"type": "command", "command": f"python {script}"}]}, sort_keys=True)  # noqa: E731
    with tempfile.TemporaryDirectory(prefix="bench-", ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp)
        (repo / ".claude").mkdir()
        wire = lambda script: (repo / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"SessionStart": [  # noqa: E731
            {"hooks": [{"type": "command", "command": f"python {script}"}]}]}}), encoding="utf-8")
        wire("graph_map.py")
        folded = carried(repo, {group("graph_fresh.py")}) == set() and carried(repo, {group("memory.py")}) != set()
        wire("other.py")
        dropped = carried(repo, {group("graph_fresh.py")}) != set()
    return all((kept, here, piece, other, changed, failed, folded, dropped))


def render_stacks(results: dict) -> list[str]:
    lines = ["## Stacks proven and measured", "",
             "Read at start = bytes every session in that workspace is made to read before anyone types "
             "(about 4 bytes to a token). Skill lists = what the plugins switched on in that workspace also put "
             "in front of every session: their skill descriptions, counted from the plugins' own files on this PC, "
             "so it moves when a plugin is installed. Hooks = how many run, and the milliseconds they take together, on "
             "every shell command, every edit, and every time a reply ends. Fresh Stop = whether a brand-new "
             "workspace lets a session end. Long output = what a session reads of one shell command that printed "
             f"{len(LONG_OUTPUT.encode()):,} bytes. Per subagent = bytes every subagent is handed when it starts.", "",
             "| stack | pieces | holds | files | read at start | skill lists | per shell command | per edit | per reply end "
             "| fresh Stop | long output | per subagent |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for name, (order, verdict, at, m) in results.items():
        held = last_proof(name, order, verdict)
        if held:
            lines.append(held)
            continue
        if verdict != "ok":
            lines.append(f"| **{name}** | {' + '.join(short(p) for p in order)} | ✗ {verdict} at {short(at)} | | | | | | | | | |")
            continue
        cell = lambda r: f"{r[0]} hooks, {r[2]:.0f} ms"
        lines.append(f"| **{name}** | {' + '.join(short(p) for p in order)} | ✓ | {m['files']} | "
                     f"{m['start'][1]:,} bytes (~{m['start'][1] // 4:,} tokens) | "
                     f"{m['listed'][0]} plugins, ~{m['listed'][1] // 4:,} tokens | {cell(m['bash'])} | {cell(m['edit'])} | "
                     f"{cell(m['stop'])} | {'✗ blocked' if m['stop'][3] else '✓ ends'} | "
                     f"{m.get('long', 0):,} bytes | {m.get('sub', 0):,} bytes |")
    return lines


def saved_grid() -> dict[tuple[str, str], str]:
    """The grid of the last full run, read back from STACKS.md. The full run takes many minutes; with this the
    map is rewritten in under a second (--map), so it never waits for a full run to be true again."""
    text = OUT.read_text(encoding="utf-8") if OUT.is_file() else ""
    table = [line for line in text[max(text.find("## Every pair"), 0):].splitlines() if line.startswith("| ")]
    if len(table) < 2:
        return {}
    full, cells, then = {short(piece): piece for piece in pieces()}, {}, []
    for line in table:                 # a header line starts each table; the columns run on table after table
        parts = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if parts[0] == "first \\ then":
            then = parts[1:]
            continue
        first, row = parts[0].strip("*"), parts[1:] + [""] * len(then)
        for name, cell in zip(then, row):
            if first in full and name in full:
                cells[full[first], full[name]] = ("first:" + row[0][17:] if row[0].startswith("cannot go first: ")
                                                  else "ok" if cell == "✓" else cell[2:])
    return cells


def write_map(names: list[str], cells: dict[tuple[str, str], str], check: bool = False) -> list[str]:
    """The wayfinder map (workshop/maps/PIECES.md) and the same thing as a picture for Obsidian
    (workshop/vaults/pieces/pieces.canvas): every piece, what its own docstring says it is, what it refuses
    to go without, and the stacks that hold it. Both are written from a grid, never by hand. With check=True
    nothing is written: it returns the pages that would change, which is how a stale map fails a commit."""
    sys.path.insert(0, str(APPLY.settings_merge.find_piece("obsidian.base+canvas")))
    import canvas_map

    stacks = {path.stem: stack_file(path.stem) for path in sorted((G / "stacks").glob("*.txt"))}
    full, rows, boxes, arrows = {short(name): name for name in names}, [], {}, []
    benched, cell_of = {first for first, _ in cells}, lambda first, then: cells.get((first, then), "")
    for piece in sorted(names, key=lambda name: (name not in STARTS, name)):
        script = G / piece / (STARTS[piece][0][0] if piece in STARTS else "install.py")
        says = APPLY.says(script)                             # its first sentence, as the plan and the guide show it
        needs = sorted({cell.split("needs-")[1] for first in names      # refused on top of `first`, or refused first
                        for cell in ("" if cell_of(first, piece).startswith("first:") else cell_of(first, piece),
                                     cell_of(piece, first) if cell_of(piece, first).startswith("first:") else "")
                        if "needs-" in cell})
        held = [name for name, pieces_in in stacks.items() if piece in pieces_in]
        asks = ", ".join("an empty folder" if need == "empty" else need for need in needs)   # "empty" alone reads as a piece
        if piece not in benched:
            asks = "not benched yet: run the full bench"
        cell = says.replace("|", "\\|")                    # a docstring that quotes a table (guide.terms) stays one cell
        rows.append(f"| `{piece}` | {cell} | {asks} | {', '.join(held)} |")
        boxes.setdefault(piece.split("/")[0], []).append((piece, f"**{short(piece)}**\n{says[:80]}"))
        arrows += [(full[need], piece) for need in needs if need in full]
    page = ["# Every piece, and where it is", "", "Generated by `workshop/bench/benchGHM.py`. Never edited by hand.", "",
            "A piece is `loadout/<path>/`, installed with `python loadout/<path>/install.py <repo>`. A start has no `install.py`: "
            "it is run by its own script on an empty folder (`README.md`, first table). A stack is "
            "applied with `python loadout/applyGHM.py <repo> <stack>`.", "",
            "| piece | what it is | refuses to go without | in stacks |", "|---|---|---|---|", *rows]
    workshop = G.parent / "workshop"
    pages = {workshop / "maps" / "PIECES.md": "\n".join(page) + "\n",
             workshop / "vaults" / "pieces" / "pieces.canvas": json.dumps(canvas_map.draw(boxes, arrows), indent=1)}
    behind = [path.relative_to(G.parent).as_posix() for path, text in pages.items()
              if not path.is_file() or path.read_text(encoding="utf-8").replace("\r\n", "\n") != text]
    if not check:
        for path, text in pages.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
    return behind


# A hostile finding that is not ours to fix, and why it is tolerated.
HOSTILE_KNOWN = {"rtk hook claude": "rtk's own program exits 1 on an unbalanced quote; the command then runs unshortened"}


def hostile() -> tuple[int, list[str]]:
    """Feed every hook of a max workspace input no hook should meet, then damage the workspace and run
    them all again. A hook that crashes exits 1, which Claude Code reads as "no opinion": the guard is off
    and nobody is told, or a session burns its turns working out what broke. So a hook must exit 0 or 2,
    print no traceback, say why when it refuses, and not start refusing because a file it reads is missing
    or broken. Returns (runs, findings)."""
    runs, found = 0, []
    with tempfile.TemporaryDirectory(prefix="bench-", ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "hostile"
        for args in ([str(G / "starts/project/project.base/new_project.py"), str(repo), "--purpose", "bench",
                      "--name", "benchpkg", "--no-graph"], [str(G / "applyGHM.py"), str(repo), "max"]):
            if subprocess.run([sys.executable, "-B", *args], capture_output=True).returncode:
                return 0, ["the hostile workspace could not be made: " + Path(args[0]).name + " failed, so no hook was tested"]
        subprocess.run(["git", "add", "."], cwd=repo, capture_output=True)
        subprocess.run(["git", *NOMACHINE, "-c", "user.name=bench", "-c", "user.email=bench@bench", "commit", "--no-verify", "-qm", "bench"],
                       cwd=repo, capture_output=True)
        base = {"session_id": "bench", "cwd": repo.as_posix(), "source": "startup", "stop_hook_active": False, "prompt": "go on"}
        inputs = {"Write": {"file_path": str(repo / "src/benchpkg/extra_part.py"), "content": "def extra_part():\n    return 1\n"},
                  "Edit": {"file_path": str(repo / "README.md"), "old_string": "a", "new_string": "b"},
                  "Bash": {"command": "git status"}, "Read": {"file_path": str(repo / "README.md")}}
        odd = {"file_path": str(repo / "src" / "a b" / "ç ü.py"), "content": "x = '" + "é" * 300_000 + "'\n",
               "command": 'echo "unbalanced', "old_string": "a", "new_string": "é" * 50_000}
        env = dict(os.environ, CLAUDE_PROJECT_DIR=repo.as_posix())

        def sweep(label: str, damaged: bool) -> None:
            nonlocal runs
            settings = json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8"))
            for kind, groups in settings.get("hooks", {}).items():
                for group in groups:
                    tools = [t for t in inputs if not group.get("matcher") or re.fullmatch(group["matcher"], t)] \
                        if kind == "PreToolUse" else [""]
                    for hook in group.get("hooks", []):
                        for tool in tools:
                            event = dict(base, hook_event_name=kind, **({"tool_name": tool, "tool_input": inputs[tool]} if tool else {}))
                            cases = {"normal": json.dumps(event)}
                            if not damaged:
                                cases.update({"empty": "", "not json": "not json {", "bare": "{}"})
                                if tool:
                                    cases.update({
                                        "no tool_input": json.dumps({k: v for k, v in event.items() if k != "tool_input"}),
                                        "wrong types": json.dumps(dict(event, tool_input=dict.fromkeys(odd, None) | {"command": 5})),
                                        "outside the repo": json.dumps(dict(event, tool_input=dict(odd, file_path="C:/Windows/Temp/x y.py"))),
                                        "odd text": json.dumps(dict(event, tool_input=odd))})
                            for case, text in cases.items():
                                command = hook["command"].replace("$CLAUDE_PROJECT_DIR", repo.as_posix())
                                try:
                                    done = subprocess.run(shlex.split(command), input=text, capture_output=True, text=True,
                                                          cwd=repo, env=env, encoding="utf-8", errors="replace", timeout=120)
                                    code, said = done.returncode, done.stderr.strip()
                                except (OSError, subprocess.TimeoutExpired) as error:
                                    code, said = type(error).__name__, ""
                                runs += 1
                                wrong = (f"exit {code}" if code not in (0, 2) else "traceback" if "Traceback" in said
                                         else "refused without a word" if code == 2 and not said
                                         else "refuses: " + said.splitlines()[0][:90] if code == 2 and kind != "Stop"
                                         and (damaged or case != "normal") else "")
                                script = hook["command"].split("/")[-1].strip('"')
                                if wrong and script not in HOSTILE_KNOWN:
                                    found.append(f"{label}: `{script}` on {tool or kind}, {case}: {wrong}")

        sweep("hostile input", False)
        for name in ("checks.txt", "memory-types.txt", "twins-allowed.txt", "allowed-new.txt", "do-not-edit.txt"):
            (repo / "config" / name).unlink(missing_ok=True)
        sweep("config files gone", True)
        (repo / "graphify-out").mkdir(exist_ok=True)
        (repo / "graphify-out" / "graph.json").write_text("{ broken", encoding="utf-8")
        sweep("graph broken", True)
        shutil.move(str(repo / ".git"), str(repo / ".git_off"))
        sweep("not a git repo", True)
    return runs, found


def relay_stacks() -> str:
    """--relay: STACKS.md laid out again as prove_all writes it, from what it already says. A Selftests line written
    whole is packed into lines; the pair grid is read back (saved_grid) and rendered again. No result changes: the
    grid read back after is the grid read back before, or nothing is written."""
    old = OUT.read_text(encoding="utf-8")
    if "## Every pair" not in old:
        return "STACKS.md has no pair grid: nothing laid out"
    head, before = old[:old.index("## Every pair")].split("\n"), saved_grid()
    for i, line in enumerate(head):
        if line.startswith("Selftests: ") and len(line) > WRAP:
            head[i:i + 1] = packed("Selftests:", line.removeprefix("Selftests: ").removesuffix(".").split(", "))
            break
    names = list(dict.fromkeys(then for _, then in before))
    text = "\n".join(head) + "\n".join(["## Every pair", ""] + render_grid(names, before)) + "\n"
    OUT.write_text(text, encoding="utf-8", newline="\n")
    if saved_grid() != before:
        OUT.write_text(old, encoding="utf-8", newline="\n")
        raise SystemExit("--relay: the grid read back changed; STACKS.md left as it was")
    return f"laid out STACKS.md again: {len(names)} pieces, longest line {max(map(len, text.splitlines()))}"


def prove_only(wanted: list) -> int:
    """--stacks --only: prove the named stacks and put just their rows into STACKS.md, in name order."""
    names = [n for n in STACKS if n in wanted or n.removeprefix("stack ") in wanted]
    missing = [w for w in wanted if not any(w in (n, n.removeprefix("stack ")) for n in names)]
    if missing or not OUT.is_file():
        print("REFUSED: " + (f"no such stack: {', '.join(missing)}" if missing else f"{OUT} is missing; run --stacks once"),
              file=sys.stderr)
        return 1
    results = {}
    for name in names:
        verdict, at, m = stack(STACKS[name], probe=measure, given=stack_args(name.removeprefix("stack ")))
        results[name] = (STACKS[name], verdict, at, m)
        print(f"stack {name:14} {verdict}" + (f" at {short(at)}" if at else ""), flush=True)
    lines = OUT.read_text(encoding="utf-8").split("\n")
    for name in names:
        row = next(line for line in render_stacks({name: results[name]}) if line.startswith(f"| **{name}** |"))
        at = next((i for i, line in enumerate(lines) if line.startswith(f"| **{name}** |")), None)
        if at is not None:
            lines[at] = row
            continue
        group = "| **stack " if name.startswith("stack ") else "| **"
        rows = [i for i, line in enumerate(lines) if line.startswith(group) and line.startswith("| **stack ") == name.startswith("stack ")]
        later = [i for i in rows if lines[i] > row]
        lines.insert(later[0] if later else (rows[-1] + 1 if rows else len(lines)), row)
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {len(names)} row(s) of {OUT}")
    return 0 if all(results[n][1] == "ok" for n in names) else 1


def build_parser() -> argparse.ArgumentParser:
    """Every flag the bench takes, with its --help text."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--hostile", action="store_true", help="only feed every hook hostile input and a damaged workspace")
    ap.add_argument("--stack", nargs="+", metavar="PIECE", help="install these pieces in order and report")
    ap.add_argument("--stacks", action="store_true", help="only the named stacks; keep the grid already in STACKS.md")
    ap.add_argument("--only", nargs="+", metavar="STACK", help="with --stacks: prove only these stacks (`foolproof` or `stack foolproof`) and swap only their rows in STACKS.md; every other row stays as it was (seconds, not minutes, and a PC missing rtk or graphify cannot mark other stacks failed)")
    ap.add_argument("--relay", action="store_true", help="lay STACKS.md out again as this bench writes it (selftests list "
                    "and pair grid wrapped), proving nothing: every result stays the one already written (under a second)")
    ap.add_argument("--selftests", action="store_true", help="only run every piece's --selftest (GithubMaster's own gate)")
    ap.add_argument("--changed", action="store_true", help="with --selftests: only the selftests the working tree "
                    "touches (a piece's whole folder; presetGHM for any preset), on the same hostile machine: seconds, "
                    "run before a commit so the gate's full pass does not find it 20 minutes later")
    ap.add_argument("--one", metavar="NAME", default="", help="with --selftests: one check, by the name the list gives it "
                    "(a script's path, or a label such as `bench --rent, --startload`)")
    ap.add_argument("--crlf", action="store_true", help="with --selftests: every Path.write_text writes \\r\\n, as on "
                    "Windows, so a Linux run finds the newline bugs only Windows showed (deep.check, 2026-12-02)")
    ap.add_argument("--incidents", action="store_true", help="only replay incidents.txt; writes INCIDENTS.md")
    ap.add_argument("--worktree", action="store_true", help="only ask every hook the same things in a checkout and in a worktree of it")
    ap.add_argument("--map", action="store_true", help="only rewrite PIECES.md and pieces.canvas, from the docstrings "
                    "and the grid of the last full run (under a second)")
    ap.add_argument("--map-check", action="store_true", help="write nothing; exit 1 if --map would change a page")
    ap.add_argument("--exam", metavar="REPO", help="the memory exam: fresh sessions answer REPO's config/exam.toml "
                    "(or --questions); its own code grades them; one line appended to exams.txt. Costs tokens")
    ap.add_argument("--questions", metavar="FILE", help="with --exam: the question sheet")
    ap.add_argument("--keep", action="store_true", help="with --exam: start no session; grade each build question "
                    "untouched (must be WRONG) and with <id>.reference.patch from beside the sheet (must be RIGHT)")
    ap.add_argument("--keep-phase1", metavar="DIR", help="with --exam: save each resume question's copy as its first "
                    "session left it (and that session's measures) under DIR/<id>/")
    ap.add_argument("--from-phase1", metavar="DIR", help="with --exam: start each resume question from DIR/<id>/ "
                    "(saved by --keep-phase1) and run only the second session and the grade; no usage row, no "
                    "exams line")
    ap.add_argument("--model", default="haiku", help="with --exam: the model that sits it")
    ap.add_argument("--plan-stop", type=float, default=PLAN_STOP, metavar="SHARE", help="with --exam: start no arm once the "
                    "plan's own window (seven-day or five-hour, read from the newest usage row) is at this share or over, "
                    "or the newest row hit the usage limit; default none (or GHM_PLAN_STOP): only the limit itself stops")
    ap.add_argument("--arm", action="append", metavar="PRESET", help="with --exam: sit it once per arm, `bare` (no "
                    "preset), a preset's name, or `<preset>~<piece>` (the preset without that piece), `<preset>+<piece>` (the preset and that piece; `x+<piece>`: the piece alone), `<preset>@<KEY>=<value>` (the preset with that one limit set), hooks on; each "
                    "question's measures go to usage.txt. Costs tokens")
    ap.add_argument("--no-preflight", action="store_true", help="with --exam --arm: skip running each arm's commit "
                    "gate on its copy before the first session (the exam refuses to start when it fails)")
    ap.add_argument("--keys", metavar="SHEET", nargs="+", help="every question graded by its key's answer must give one truth "
                    "on the copy a session would leave (the sheet's pinned base, its reference patches applied). No session, no tokens")
    ap.add_argument("--refs", metavar="SHEET", nargs="+", help="grades kept like code: each build question's grade must "
                    "fail on the repo as committed and pass with its reference solution (reference/<id>.patch beside "
                    "the sheet). No session, no tokens")
    ap.add_argument("--armer", action="store_true", help="armed and starved: each saver's hook is handed a planted waste of "
                    "the kind it claims to fix and a quiet case; it must act on the first and not on the second. No tokens")
    ap.add_argument("--startgate", nargs="*", metavar="PRESET", help="what each preset's own files put in front of every session, "
                    "in bytes, beside the size on record in its json (`start_bytes`; no limit); every preset when none is named. No tokens")
    ap.add_argument("--budgeted", action="store_true", help="with --startgate and no names: only the presets that set "
                    "`start_bytes` (12, about 2 minutes; every preset is 217 and half an hour). verifyGHM runs this")
    ap.add_argument("--paired", nargs=2, metavar=("ARM", "OTHER"), help="did ARM answer better than OTHER on the same frozen "
                    "questions, or is it a tie: WIN, LOSS or TIE by an exact sign test over the questions that parted them "
                    "(usage.txt rows; --model narrows it)")
    ap.add_argument("--power", action="store_true", help="how noisy one run's cost is (from usage.txt) and how many runs "
                    "a side each saving size needs before a test can see it (--model narrows it). No session, no tokens")
    ap.add_argument("--odds", action="store_true", help="how likely each saving in usage.txt is to be chance: every question a "
                    "piece was tried on together, by exact relabelling, with the calls held to one wrong in ten. No session, no tokens")
    ap.add_argument("--favourites", action="store_true", help="every arm ranked against bare on shared sheets: quality "
                    "(shrunk), cost, runs, sheets; Max's favourites=33. Reads only")
    ap.add_argument("--rent", action="store_true", help="what each piece of a preset bought: its leave-one-out arms "
                    "in usage.txt against the whole preset, per question. Reads only")
    ap.add_argument("--ttl", type=int, metavar="N", help="on the newest N transcripts: would a 5-minute prompt cache "
                    "(CLAUDE_CODE_PROMPT_CACHE_TTL=5m) cost less than the 1-hour one? Reads only")
    ap.add_argument("--hindsight", nargs="?", const="0", metavar="N|FOLDER", help="what the hooks in HINDSIGHT would have "
                    "done on the newest N transcripts on this PC (all of them without N), or on every transcript under FOLDER "
                    "(the bench keeps its exam sessions' in the temp folder's exam-transcripts): outputs replaced, bytes kept out, calls refused. No session, no tokens")
    ap.add_argument("--unused", metavar="REPO", help="what a session in REPO loads at start that no transcript on "
                    "this PC ever called: candidates to cut. One one-turn session, then reads only")
    ap.add_argument("--startload", metavar="REPO", help="what a session in REPO carries before anyone types, by "
                    "part (skills, MCP, user settings, hooks, tools, per-machine sections); rows to usage.txt. Costs tokens")
    ap.add_argument("--meter", metavar="REPO", help="the hook meter: every hook REPO has, timed on its own in a "
                    "throwaway worktree of it; prints a table, writes nothing")
    ap.add_argument("--skill-evals", nargs="+", metavar="THEME|FOLDER", help="every runnable eval case of these "
                    "loadout/skills themes, ideas or variants, once with the skill installed and once without (the Skill "
                    "tool on in both), graded by a haiku judge; verdict per skill and pooled (TOO FEW under 6 cases). Costs tokens")
    ap.add_argument("--workers", type=int, default=6, help="with --skill-evals: runs at once")
    ap.add_argument("--skill-evals-report", action="store_true", help="every skill ranked by its lift over no skill, from "
                    "skillevals.txt (each case's newest runs), and the skills NEVER CALLED or WORSE THAN NONE. Reads only")
    return ap


def keys_main(sheets: list) -> int:
    """--keys: every key of each sheet must give one truth on the copy a session would leave."""
    faults = []
    for name in sheets:
        path = Path(name).resolve()
        if not path.is_file():
            print(f"REFUSED: not a file: {path}")
            return 2
        loaded = sheet_of(path, path.read_text(encoding="utf-8"))
        found = keys_check(G.parent, loaded)
        faults += [f"{path.name}: {fault}" for fault in found]
        print(f"{path.name} [{(loaded.get('base') or 'HEAD')[:8]}]: " + ("every key gives one truth" if not found else f"{len(found)} faults"))
    print("\n".join(faults))
    return 1 if faults else 0


def refs_main(sheets: list) -> int:
    """--refs: each build question's grade fails as committed and passes with its reference."""
    faults = []
    for name in sheets:
        path = Path(name).resolve()
        if not path.is_file():
            print(f"REFUSED: not a file: {path}")
            return 2
        found = refs(G.parent, sheet_of(path, path.read_text(encoding="utf-8")))
        faults += [f"{path.name}: {fault}" for fault in found]
        # each sheet's faults beside its line, as found: a long run cut short (a session's time limit) keeps what it saw
        print(f"{path.name}: " + ("the grade fails as committed and passes with its reference" if not found else f"{len(found)} faults"),
              *(f"  {fault}" for fault in found), sep="\n", flush=True)
    return 1 if faults else 0


def exam_main(a) -> int:
    """--exam REPO: the memory exam, once per --arm, after its preflight checks."""
    repo = Path(a.exam).resolve()
    sheet = Path(a.questions).resolve() if a.questions else repo / "config" / "exam.toml"
    if not sheet.is_file():
        print(f"REFUSED: no question sheet at {sheet}", file=sys.stderr)
        return 1
    text = sheet.read_text(encoding="utf-8")
    label = f"{sheet.name} {hashlib.sha256(text.encode()).hexdigest()[:12]}"
    known = preset_tool().presets()
    unknown = [arm for arm in a.arm or [] if arm != "bare" and arm_unknown(arm, known)]
    if unknown:
        print("REFUSED: no preset named " + ", ".join(unknown), file=sys.stderr)
        return 1
    loaded = sheet_of(sheet, text)
    if a.keep:
        held = keep(repo, loaded)
        print("\n".join(held + [f"KEEP {'FAILED' if held else 'OK'} ({sheet.name}: {len(held)} faults)"]))
        return 1 if held else 0
    keep1, from1 = (Path(d).resolve() if d else None for d in (a.keep_phase1, a.from_phase1))
    if from1 and not from1.is_dir():
        print(f"REFUSED: no saved first sessions at {from1}", file=sys.stderr)
        return 1

    if a.arm and not a.no_preflight:       # ticket 36: a key with no truth makes every run of a turn WRONG; cheaper to refuse
        broken = keys_check(repo, loaded)
        if broken:
            print("REFUSED: the sheet's keys are broken, so every run would be graded wrong on them (--no-preflight runs it "
                  "anyway):\n" + "\n".join("  " + line for line in broken), file=sys.stderr)
            return 2
    if a.arm and not from1 and not a.no_preflight:
        refused = arms_install(repo, a.arm)
        if refused:
            print("\n".join(["ARMS REFUSED: an arm's preset does not install on this repo, so no session was "
                              "asked (or pass --no-preflight).", *refused]), file=sys.stderr)
            return 2
    worst = 0
    for arm in a.arm or [None]:       # the plan window is TOLL too: the bench stops before it spends the owner's week
        held = plan_held(a.plan_stop)
        if held:
            print(held)
            return 3
        code = exam(repo, loaded, a.model, None if from1 else EXAMS, label=label + (" replay" if from1 else ""),
                    arm=arm, gate_first=bool(arm) and not a.no_preflight, keep1=keep1, from1=from1)
        if code == 2:          # a gate that fails before the work: the other arms would not compare with nothing
            return 2
        worst = max(worst, code)
    return worst


def selftests_main() -> int:
    """--selftests: every piece's --selftest, the verdict last. In CI one line each; in a session only what failed or
    skipped a part, because 758 lines of `ok` were 36 KB for whoever ran it by hand."""
    tests = selftests()
    print("".join(f"{'ok      ' if ok else 'FAILED  '}{path}" + (f"  (skipped part: {SKIPS[path]})" if path in SKIPS else "") + "\n"
                  for path, ok in tests if not ok or path in SKIPS or os.environ.get("CI")), end="")
    if CHANGED is None and not ONLY:
        import scarsGHM                                      # a red that another piece caused, once repaired, is kept as a scar
        print("".join(line + "\n" for line in scarsGHM.saw(tests, G.parent)), end="")
    # The verdict last, naming what failed: a session that read `--selftests | tail -5` saw five ok lines and
    # tail's exit code, not line 215's FAILED, and reported a broken rent_selftest as passing (wide-resume, 2026-11-30).
    if ONLY and not tests:
        print(f"REFUSED: no check is named {ONLY!r} (a script's path from the repo, or a label the full run prints)")
        return 2
    print("\n".join(verdict(tests)))
    return int(not all(ok for _, ok in tests))


def verdict(tests: list) -> list[str]:
    """selftests_main's last lines. Under a full run's reds, the command that runs one alone: a session rebuilt that by
    hand for a week without knowing it was here (2026-12-31)."""
    failed = [path for path, ok in tests if not ok]
    if not failed:
        return [f"SELFTESTS OK ({len(tests)})"]
    crlf = " --crlf" * (Path.write_text.__name__ == "_crlf")
    alone = [f"  python -B workshop/bench/benchGHM.py --selftests{crlf} --one {shlex.quote(path)}" for path in failed]
    return [*(["one alone, on the same machine:", *alone] if len(tests) > 1 else []),
            f"SELFTESTS FAILED ({len(failed)} of {len(tests)}): {'; '.join(failed)}"]


def prove_all(a) -> int:
    """No mode flag: prove every named stack, the selftests, hostile input and worktrees; write STACKS.md."""
    results = {}
    for name, order in STACKS.items():
        verdict, at, m = stack(order, probe=measure, given=stack_args(name.removeprefix("stack ")))
        results[name] = (order, verdict, at, m)
        print(f"stack {name:14} {verdict}" + (f" at {short(at)}" if at else ""), flush=True)
    tests = selftests()
    runs, broke = hostile()
    print(f"hostile {runs} runs, {len(broke)} findings", flush=True)
    asked, apart = worktree()
    print(f"worktree {asked} things asked, {len(apart)} findings", flush=True)
    old = OUT.read_text(encoding="utf-8") if OUT.is_file() else ""
    wrong = []
    if a.stacks and "## Every pair" in old:      # the last full run's grid, laid out again as render_grid lays it out
        cells = saved_grid()
        names = list(dict.fromkeys(then for _, then in cells))
        pairs = (["## Every pair", ""] + render_grid(names, cells) if names
                 else old[old.index("## Every pair"):].rstrip().splitlines())
    else:
        names = pieces()
        cells = grid(names)
        pairs = ["## Every pair", ""] + render_grid(names, cells)
        wrong = [(k, v, cells.get(k)) for k, v in EXPECT.items() if cells.get(k) != v]
        write_map(names, cells)
    text = ["# What stacks on what", "", "Generated by `workshop/bench/benchGHM.py`. Never edited by hand: run it again instead.", "",
            *render_stacks(results), "",
            *packed("Selftests:", [f"`{path}` {'✓' if ok else '✗'}" for path, ok in tests]), "",
            f"Hostile input: every hook of a max workspace run {runs} times on input no hook should meet, then on "
            "a workspace with its config files gone, its graph broken and its git folder gone. "
            + ("No hook crashed, refused without saying why, or began refusing because of the damage."
               if not broke else f"{len(broke)} FINDINGS:"),
            *["- " + line for line in broke],
            *[f"- tolerated: `{name}`: {why}" for name, why in HOSTILE_KNOWN.items()], "",
            f"Worktrees: every hook of a new project with the max stack, and of GithubMaster itself, was asked {asked} "
            "things in a checkout and again in a git worktree of it, started as the desktop app starts one (the main "
            "checkout's hooks, the worktree only as `cwd` in their input). "
            + ("Every hook answered the same in both, told a session about its own worktree, and sent none back for the "
               "main checkout's files." if not apart else f"{len(apart)} FINDINGS:"),
            *["- " + line for line in apart], "", *pairs]
    OUT.write_text("\n".join(text) + "\n", encoding="utf-8", newline="\n")
    for (first, then), want, got in wrong:
        print(f"UNEXPECTED {short(first)} then {short(then)}: wanted {want}, got {got}", file=sys.stderr)
    failed = wrong or broke or apart or any(r[1] != "ok" for r in results.values()) or not all(ok for _, ok in tests)
    print(f"wrote {OUT}")
    return 1 if failed else 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = build_parser()
    a = ap.parse_args()
    if a.skill_evals_report:
        rows = [json.loads(line) for line in SKILLEVALS.read_text(encoding="utf-8").splitlines() if line.strip()] \
            if SKILLEVALS.is_file() else []
        print("\n".join(skill_report(rows)))
        return 0
    if a.skill_evals:
        rows, lines = skill_evals(a.skill_evals, a.model, a.workers)
        kept = SKILLEVALS
        stamp = time.strftime("%Y-%m-%dT%H:%M:%S")
        with kept.open("a", encoding="utf-8") as record:
            record.write("".join(json.dumps({"t": stamp, **row}) + "\n" for row in rows))
        cost = sum(row["cost"] + row["judge_cost"] for row in rows)
        print("\n".join(lines) + f"\n{len(rows)} runs, ${cost:.2f} (runs ${sum(r['cost'] for r in rows):.2f}, judge "
              f"${sum(r['judge_cost'] for r in rows):.2f}); Skill called in {sum(r['skill_called'] for r in rows if r['arm'] == 'with')} "
              f"of {sum(r['arm'] == 'with' for r in rows)} with-runs; rows: {kept}")
        return 0
    if a.meter:
        lines = meter(Path(a.meter))
        print("\n".join(lines))
        return 1 if lines[0].startswith("REFUSED") else 0
    if a.keys:
        return keys_main(a.keys)
    if a.refs:
        return refs_main(a.refs)
    if a.startgate is not None:
        known = preset_tool().presets() if a.budgeted and not a.startgate else {}
        lines, faults = startgate(a.startgate or sorted(n for n, p in known.items() if p.get("start_bytes")) or None)
        said, code = startgate_verdict(lines, faults)
        print("\n".join(lines + faults + [said]))
        return code
    if a.paired:
        named = any(arg == "--model" or arg.startswith("--model=") for arg in sys.argv)      # --model has a default for --exam
        lines = paired(*a.paired, model=a.model if named else "")
        print("\n".join(lines))
        return 0 if lines[0][:3] in ("WIN", "TIE", "LOS") else 1
    if a.armer:
        lines = armer()
        print("\n".join(lines))
        return 1 if any("ARMED" not in line for line in lines[:-1]) else 0
    if a.rent:
        print("\n".join(rent()))
        return 0
    if a.favourites:
        print("\n".join(favourites_report()))
        return 0
    if a.ttl:
        paths = sorted((Path.home() / ".claude" / "projects").rglob("*.jsonl"), key=lambda p: p.stat().st_mtime)[-a.ttl:]
        got = ttl(paths)
        print(f"{len(paths)} transcripts, {got['calls']} calls; {got['late'] / max(got['calls'], 1):.1%} after a gap over 5 minutes; "
              f"cache cost with a 5-minute cache = {got['cost_5m'] / max(got['cost_1h'], 1):.3f} x the 1-hour cache's")
        return 0
    if a.odds:
        print("\n".join(odds()))
        return 0
    if a.power:
        named = any(arg == "--model" or arg.startswith("--model=") for arg in sys.argv)      # --model has a default for --exam
        print("\n".join(power(model=a.model if named else "")))
        return 0
    if a.hindsight is not None:
        folder = Path.home() / ".claude" / "projects" if a.hindsight.isdigit() else Path(a.hindsight)
        if not folder.is_dir():
            print(f"REFUSED: {a.hindsight} is neither a number of transcripts nor a folder of them", file=sys.stderr)
            return 1
        found = sorted(folder.rglob("*.jsonl"), key=lambda p: p.stat().st_mtime)
        newest = int(a.hindsight) if a.hindsight.isdigit() else 0
        print("\n".join(hindsight(found[-newest:] if newest else found)))
        return 0
    if a.unused:
        print("\n".join(unused(Path(a.unused).resolve(), a.model)))
        return 0
    if a.startload:
        print("\n".join(startload(Path(a.startload).resolve(), a.model)))
        return 0
    if a.exam:
        return exam_main(a)
    if a.relay:
        print(relay_stacks())
        return 0
    if a.map or a.map_check:
        behind = write_map(pieces(), saved_grid(), check=a.map_check)
        if a.map_check and behind:
            print("BEHIND the pieces: " + ", ".join(behind) + ". Run: python workshop/bench/benchGHM.py --map", file=sys.stderr)
            return 1
        print("map is true to the pieces" if a.map_check else "wrote the map" + (": " + ", ".join(behind) if behind else " (no change)"))
        return 0
    if a.incidents:
        return incidents()
    if a.hostile:
        runs, found = hostile()
        print("\n".join(found + [f"HOSTILE {'FAILED' if found else 'OK'} ({runs} runs, {len(found)} findings)"]))
        return 1 if found else 0
    if a.worktree:
        asked, apart = worktree()
        print("\n".join(apart + [f"WORKTREE {'FAILED' if apart else 'OK'} ({asked} things asked, {len(apart)} findings)"]))
        return 1 if apart else 0
    if a.crlf and not a.selftests:
        print("REFUSED: --crlf goes with --selftests", file=sys.stderr)
        return 2
    if a.changed and not a.selftests:
        print("REFUSED: --changed goes with --selftests", file=sys.stderr)
        return 2
    if a.changed:
        global CHANGED
        CHANGED = changed_files()
        print(f"changed: {len(CHANGED)} files; only the selftests they reach", flush=True)
    global ONLY
    ONLY = a.one
    if a.selftests and a.crlf:
        return crlf_selftests(*["--changed"] * a.changed, *["--one", a.one] * bool(a.one))
    if a.selftests:
        return selftests_main()
    if a.stack:
        unknown = [p for p in a.stack if p not in pieces()]
        if unknown:
            print("REFUSED: not a piece: " + ", ".join(unknown), file=sys.stderr)
            return 1
        verdict, at, _ = stack(a.stack)
        print("STACK OK  " + " + ".join(short(p) for p in a.stack) if verdict == "ok"
              else f"STACK FAILS at {short(at)}: {verdict}")
        return 0 if verdict == "ok" else 1
    if a.only:
        return prove_only(a.only)
    return prove_all(a)


if __name__ == "__main__":
    # an exam runs real claude sessions, which keep their own state under TMPDIR: it is left as it is
    sys.exit(main() if "--exam" in sys.argv or "--skill-evals" in sys.argv else in_scratch(main))
