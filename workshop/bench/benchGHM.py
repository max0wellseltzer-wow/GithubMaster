"""bench - which pieces stack on which, and what a stack costs. Writes workshop/bench/STACKS.md, which is generated;
never edit it by hand.

    python <GithubMaster>/workshop/bench/benchGHM.py              # every pair, the named stacks, the selftests
    python <GithubMaster>/workshop/bench/benchGHM.py --stacks     # only the named stacks and their measurements (fast)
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
import threading
import time
import tomllib
from pathlib import Path

sys.dont_write_bytecode = True      # the pieces it loads leave no __pycache__, even when run without -B
G = Path(__file__).resolve().parents[2] / "loadout"
OUT = Path(__file__).resolve().parent / "STACKS.md"
# Files more than one install adds to. Their entries are compared one by one (entries()), not as a whole.
SHARED = {".claude/settings.json", "config/allowed-new.txt", ".gitignore", ".mcp.json",
          "config/checks.txt", "config/do-not-edit.txt", "config/memory-types.txt",
          ".obsidian/core-plugins.json", "VAULT.md"}
SKIP_DIRS = {".git", "graphify-out", "__pycache__"}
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

EXAMS = Path(__file__).resolve().parent / "exams.txt"       # one line per exam run, appended, never edited
COPY_SKIP = ("graphify-out", "__pycache__", ".pytest_cache", "worktrees")   # left out of an exam's copy of a repo
# also .git/index.lock: a git commit in the repo during a round left .git/index.lock, which vanished mid-copy (2026-11-29)
USAGE = Path(__file__).resolve().parent / "usage.txt"       # one JSON row per question per arm, appended, never edited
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
    "kits/shrink/cave/cave.hook": ["--mode", "micro"],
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


def pieces_sha(name: str) -> str | None:
    """One hash over the code of every piece a preset names (its whole set, so its leave-one-out arms share it) and the
    preset file. --rent compares only rows with the same hash: a piece changed between runs is a different piece
    (a fix to fractal.base on 2026-11-23 changed what every lean-long run spent). None for `bare`."""
    if name == "bare" or name.startswith("stack:"):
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
    return subprocess.run(["git", "-C", where, "rev-parse", "HEAD:.claude"], capture_output=True, text=True).stdout.strip()[:12] or None


def incident_rows(cases: list, got: dict, shas: dict, when: str) -> list[dict]:
    """One usage.txt row per incident replayed, graded like an exam question: RIGHT when answered as Max wants.
    Arm `incidents:<where>`, sheet `incidents.txt`, question `<tool>-<hash of where, tool and typed>`: adding an
    incident keeps every other question's id, so the before and after of a guard edit still meet."""
    return [{"t": when, "repo": at, "arm": f"incidents:{at}", "model": "haiku", "sheet": "incidents.txt",
             "q": incident_id(at, tool, typed), "verdict": "RIGHT" if got.get((at, tool, typed)) == want else "WRONG",
             "want": want, "got": got.get((at, tool, typed)), "implements": False, "pieces_sha": shas.get(at),
             "cost_list_usd": 0.0} for want, at, tool, typed, _ in cases]


def incident_id(where: str, tool: str, typed: str) -> str:
    return f"{tool}-{hashlib.sha256(f'{where}|{tool}|{typed}'.encode()).hexdigest()[:8]}"


def incidents_selftest() -> bool:
    """Rows a replay writes: graded against want, ids stable, an id kept when an incident is added beside it."""
    cases = [("asked", "project", "Bash", "git push", "s"), ("refused", "project", "Bash", "rm -rf /", "s")]
    got = {("project", "Bash", "git push"): "asked", ("project", "Bash", "rm -rf /"): "allowed"}
    rows = incident_rows(cases, got, {"project": "abc"}, "2026-11-28T00:00:00")
    more = incident_rows(cases + [("asked", "project", "Bash", "git commit", "s")], got, {"project": "abc"}, "x")
    return ([r["verdict"] for r in rows] == ["RIGHT", "WRONG"] and rows[0]["q"] == more[0]["q"] == incident_id("project", "Bash", "git push")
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
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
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
            if before_entries - entries(repo):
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


def run_hooks(repo: Path, event: str, tool: str = "") -> tuple[int, int, float, int, int]:
    """Run the workspace's hooks for one event the way Claude Code would.
    Returns (hooks run, bytes printed, milliseconds, how many refused, async hooks). An async hook is not waited for
    by the session, so it is counted and not run: timed as blocking, cache.handoff's 50-minute timer once read as
    20.8 seconds added to every reply's end, which no session ever waited."""
    wired = repo / ".claude/settings.json"          # a stack that wires no hook (skills.lang alone) writes none
    settings = json.loads(wired.read_text(encoding="utf-8")) if wired.is_file() else {}
    payload = {"hook_event_name": event, "session_id": "bench", "cwd": repo.as_posix(), "source": "startup",
               "stop_hook_active": False, "tool_name": tool, "tool_use_id": "bench",
               "tool_response": {"stdout": LONG_OUTPUT, "stderr": "", "interrupted": False, "isImage": False},
               "tool_input": {"command": "git status"} if tool == "Bash" else
               {"file_path": str(repo / "README.md"), "old_string": "a", "new_string": "b"}}
    env = dict(os.environ, CLAUDE_PROJECT_DIR=repo.as_posix(), GHM_HANDOFF_WAIT="1")
    best = None
    for _ in range(3):                       # the fastest of three: one run mostly measures what else the PC is doing
        count = size = refused = later = 0
        began = time.perf_counter()
        for group in settings.get("hooks", {}).get(event, []):
            if tool and group.get("matcher") not in (None, "", "*") and not re.fullmatch(group["matcher"], tool):  # "*": every tool
                continue
            for hook in group.get("hooks", []):
                if hook.get("async") or hook.get("asyncRewake"):
                    later += 1
                    continue
                line = hook["command"].replace("$CLAUDE_PROJECT_DIR", repo.as_posix())
                # Claude Code runs a hook through a shell: a line with ; && || (budget.fresh's guard) needs one here too
                shell = re.search(r";|&&|\|\|", line) and shutil.which("bash")
                command = [shell, "-c", line] if shell else shlex.split(line)
                done = subprocess.run(command, input=json.dumps(payload), capture_output=True, text=True, cwd=repo,
                                      env=env, encoding="utf-8", errors="replace")
                count, size, refused = count + 1, size + len(done.stdout.encode()), refused + (done.returncode == 2)
        took = (time.perf_counter() - began) * 1000
        best = best if best and best[2] <= took else (count, size, took, refused, later)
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
    import statistics

    repo = Path(repo).resolve()
    out = [f"Hook meter for {repo.as_posix()}: each hook's own median of {runs} runs, in a throwaway worktree.", "",
           "| event | hook | median ms | bytes printed | exit |", "|---|---|---|---|---|"]
    with tempfile.TemporaryDirectory(prefix="meter-", ignore_cleanup_errors=True) as tmp:
        work = Path(tmp) / "meter"
        added = subprocess.run(["git", "-C", str(repo), "worktree", "add", "--detach", str(work)], capture_output=True, text=True)
        if added.returncode:
            return [f"REFUSED: no worktree could be made of {repo.as_posix()} (is it a git repo with a commit?): {added.stderr.strip()[:200]}"]
        try:
            for name in (".claude/settings.json", ".claude/settings.local.json"):   # a workspace that does not commit them
                if (repo / name).is_file() and not (work / name).is_file():
                    (work / name).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(repo / name, work / name)
            if (repo / ".claude/hooks").is_dir():
                shutil.copytree(repo / ".claude/hooks", work / ".claude/hooks", dirs_exist_ok=True)
            settings = json.loads((work / ".claude/settings.json").read_text(encoding="utf-8-sig"))
            env = dict(os.environ, CLAUDE_PROJECT_DIR=work.as_posix())
            total = 0.0
            for event, tool in METERED:
                payload = json.dumps(event_payload(work, event, tool))
                for group in settings.get("hooks", {}).get(event, []):
                    if tool and group.get("matcher") not in (None, "", "*") and not re.fullmatch(group["matcher"], tool):  # "*": every tool
                        continue
                    for hook in group.get("hooks", []):
                        command = hook.get("command", "").replace("$CLAUDE_PROJECT_DIR", work.as_posix())
                        words = shlex.split(command) if command.count('"') % 2 == 0 else command.split()
                        at = next((i for i, word in enumerate(words) if word.endswith(".py")), None)
                        name = command if at is None else " ".join(   # the script, and its flags without a path
                            [Path(words[at]).name] + [word for word in words[at + 1:] if "/" not in word])
                        if hook.get("async"):                      # Claude Code runs it in the background: no turn waits
                            out.append(f"| {event}{' ' + tool if tool else ''} | `{name[:60]}` | async, not timed | - | - |")
                            continue
                        times, size, code = [], 0, ""
                        for _ in range(runs):
                            began = time.perf_counter()
                            try:
                                done = subprocess.run(shlex.split(command), input=payload, capture_output=True, text=True,
                                                      cwd=work, env=env, encoding="utf-8", errors="replace", timeout=300)
                                size, code = len((done.stdout + done.stderr).encode()), str(done.returncode)
                            except (OSError, ValueError, subprocess.TimeoutExpired) as error:
                                code = type(error).__name__
                            times.append((time.perf_counter() - began) * 1000)
                            if times[-1] > 2000:
                                break
                        median = statistics.median(times)
                        total += median
                        out.append(f"| {event}{' ' + tool if tool else ''} | `{name[:60]}` | {median:.0f} | {size} | {code} |")
            out += ["", f"Sum of the medians: {total:.0f} ms. A tool call pays only its own event's rows."]
        finally:
            subprocess.run(["git", "-C", str(repo), "worktree", "remove", "--force", str(work)], capture_output=True)
    return out


def measure(repo: Path) -> dict:
    if (repo / ".claude/hooks/graph_map.py").is_file() and shutil.which("graphify"):
        subprocess.run(["graphify", "update", "."], cwd=repo, capture_output=True)   # so the map has a graph to print
    subprocess.run(["git", "add", "."], cwd=repo, capture_output=True)   # a fresh workspace, as Max would commit it
    subprocess.run(["git", "-c", "user.name=bench", "-c", "user.email=bench@bench", "commit", "-qm", "bench"],
                   cwd=repo, capture_output=True)
    start, bash, edit, stop = (run_hooks(repo, "SessionStart"), run_hooks(repo, "PreToolUse", "Bash"),
                               run_hooks(repo, "PreToolUse", "Edit"), run_hooks(repo, "Stop"))
    post, sub = run_hooks(repo, "PostToolUse", "Bash"), run_hooks(repo, "SubagentStart")
    return {"files": len(files(repo)), "start": start, "bash": bash, "edit": edit, "stop": stop,
            "listed": skill_lists(repo), "long": post[1] or len(LONG_OUTPUT.encode()), "sub": sub[1]}


def skill_lists(repo: Path, transcripts: Path | None = None) -> tuple[int, int, str]:
    """(plugins switched on in this workspace, the characters of skill and command descriptions put in front of every
    session, which of the two it is). The characters are the session's own listing when a session of this repo left
    one in its transcript (listing(): exact, and it holds the skills of no plugin too, which were 22,303 characters
    here where the model below said 0). Else they are modelled: the user's switches, then the repo's, then the repo's
    local ones, each plugin's descriptions counted from its own files, so the number moves when a plugin is installed
    on this PC and misses every skill that belongs to no plugin."""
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
    real = listing(repo, transcripts)
    if real:
        return len(names), real["chars"], "the session's own listing"
    for name in names:
        folder = Path((installed.get(name) or [{}])[0].get("installPath") or "?")
        for page in [*folder.rglob("SKILL.md"), *folder.glob("commands/*.md")] if folder.is_dir() else []:
            head = re.match(r"\A---\n(.*?)\n---", page.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n"), re.S)
            says = re.search(r"^description:\s*(.*(?:\n[ \t]+.*)*)", head.group(1), re.M) if head else None
            size += len(says.group(1)) if says else 0
    return len(names), size, "modelled"


SELFTEST_LIMIT = 300      # seconds: one hung selftest must not stall the whole run, or its STACKS.md
SESSION_LENDS = ("CLAUDE_PROJECT_DIR", "GIT_INDEX_FILE", "GIT_DIR", "GIT_WORK_TREE", "GIT_PREFIX")   # a session's or a git hook's


def selftests() -> list[tuple[str, bool]]:
    """Every piece's --selftest, then the bench's own, in one throwaway temp folder (in_scratch). Each piece's test runs
    without what the calling session or git hook lends (SESSION_LENDS): inside a session CLAUDE_PROJECT_DIR made
    packet.receipts' test read the session's repo and fail, so the gate failed and a Stop hook looped (ticket 22).
    Then CLAUDE_PROJECT_DIR is set to this repo's root, as the Stop gate sets it (piece_selftests)."""
    return in_scratch(selftests_in)


def in_scratch(work):
    """work() with TMPDIR (and tempfile's own default) aimed at one folder, removed after. Selftests and the bench's
    throwaway repos are made with tempfile and most are never deleted: one --selftests run left ~237 folders in /tmp,
    a full run ~110 a minute, and a cloud container had 19,000 (1.5 GB) by 2026-11-28 against a fixed disk allowance."""
    held = (os.environ.get("TMPDIR"), tempfile.tempdir)
    with tempfile.TemporaryDirectory(prefix="ghm-scratch-", ignore_cleanup_errors=True) as scratch:
        os.environ["TMPDIR"], tempfile.tempdir = scratch, scratch
        try:
            return work()
        finally:
            tempfile.tempdir = held[1]
            os.environ.pop("TMPDIR") if held[0] is None else os.environ.__setitem__("TMPDIR", held[0])


def piece_selftests(root: Path = G, limit: int = SELFTEST_LIMIT) -> list[tuple[str, bool]]:
    # Every selftest runs in the env a Stop hook gives it (CLAUDE_PROJECT_DIR = the repo root), wherever it is
    # started: on 2026-11-25 two selftests passed at the shell and in pre-commit but failed under the Stop gate,
    # which sent every session back up to 8 times (a headless "say ok" ran 26 requests). Same env, same answer.
    # The session's own value never leaks in: it is replaced, or dropped for a root that is not this repo's.
    # SESSION_LENDS (a git hook's GIT_INDEX_FILE and the rest) are dropped first.
    hook_env = {k: v for k, v in os.environ.items() if k not in SESSION_LENDS} | (
        {"CLAUDE_PROJECT_DIR": str(G.parent)} if root == G else {})
    out = []
    # and the standalone tools beside the bench and in the vaults, each with its own selftest (their notes, wave 1)
    tools = [p for p in (*(G.parent / "workshop" / "bench").glob("*.py"), G.parent / "workshop" / "vaults" / "upkeep" / "rulings.py")
             if p.is_file() and p.name != Path(__file__).name] if root == G else []
    # and the hooks of GithubMaster's own Claude Code plugins (apps/<plugin>/hooks/): the caveman plugin's rules and hooks
    # are held to each other there, and config/checks.txt, which only Max edits, runs this
    plugins = sorted((G.parent / "apps").glob("*/hooks/*.py")) if root == G else []
    for path in sorted([*root.glob("*.py"), *(p for kind in ("starts", "presets", *KINDS) for p in (root / kind).rglob("*.py"))]) + sorted(tools) + plugins:
        if "def selftest(" in path.read_text(encoding="utf-8", errors="replace"):
            try:
                done = subprocess.run([sys.executable, "-B", str(path), "--selftest"], capture_output=True, text=True,
                                      encoding="utf-8", errors="replace",       # env: as the Stop gate gives it (hook_env above)
                                      env=hook_env,
                                      stdin=subprocess.DEVNULL,   # a Stop hook's JSON on our stdin is not the selftest's (#104)
                                      timeout=limit)
                passed, why = done.returncode == 0, f"exit {done.returncode}"
                said = (done.stdout + done.stderr).strip().splitlines()[-25:]
            except subprocess.TimeoutExpired:      # run() kills the child before raising: a hang counts as a failure
                passed, why, said = False, f"no end in {limit} s", []
            rel = path.relative_to(root if path.is_relative_to(root) else root.parent).as_posix()
            out.append((rel, passed))
            if not passed:                      # why, on stderr: a CI log otherwise shows only FAILED and the name
                print(f"--- {rel} ({why}) ---\n" + "\n".join(said), file=sys.stderr, flush=True)
    # the names freeze at commit time: staged renames/deletes under loadout/, workshop/, .claude/ must be in config/renames.txt
    if root == G:
        out.append(("names freeze (staged)", subprocess.run([sys.executable, "-S", "-B", str(G / "guards/layout/guard.py"),
                                                            "--names-staged"], cwd=G.parent).returncode == 0))
    return out


def selftests_in() -> list[tuple[str, bool]]:
    out = piece_selftests()
    out.append(("bench --exam", exam_selftest()))
    out.append(("bench --exam --keep", keep_selftest()))
    out.append(("bench --exam base", base_selftest()))
    out.append(("bench --exam --plan-stop", plan_held_selftest()))
    out.append(("bench --exam grade checks", checks_selftest()))
    out.append(("bench --rent, --startload", rent_selftest()))
    out.append(("bench talk, marks, rounds", talk_selftest()))
    out.append(("bench listing, fires, async hooks", more_selftest()))
    out.append(("bench --hindsight", hindsight_selftest()))
    out.append(("bench --odds", odds_selftest()))
    out.append(("bench --refs", refs_selftest()))
    out.append(("bench --armer", armer_selftest()))
    out.append(("bench --paired", paired_selftest()))
    out.append(("bench --incidents rows", incidents_selftest()))
    out.append(("bench --startgate", startgate_selftest()))
    out.append(("bench --stall", stall_selftest()))
    out.append(("bench: a claude child dies with the bench" + ("" if CHILD else " (not checked: Linux only)"),
                child_selftest()))
    out.append(("bench --exam: the gate runs first", preflight_selftest()))
    out.append(("bench: copy_live survives a file that vanishes mid-copy", copy_live_selftest()))
    out.append(("bench --exam: a late question's fill is pasted, and checked first", fill_selftest()))
    out.append(("bench --exam: a copy has no remote", remotes_selftest()))
    here = Path(__file__).resolve().parent
    out.append(("bench next (nextGHM)", subprocess.run([sys.executable, "-B", str(here / "nextGHM.py"), "--selftest"],
                                                     capture_output=True).returncode == 0))
    out.append(("bench series (seriesGHM)", subprocess.run([sys.executable, "-B", str(here / "seriesGHM.py"), "--selftest"],
                                                         capture_output=True).returncode == 0))
    out.append(("bench trim (trimGHM)", subprocess.run([sys.executable, "-B", str(here / "trimGHM.py"), "--selftest"],
                                                     capture_output=True).returncode == 0))
    out.append(("checkup constitution", subprocess.run([sys.executable, "-B", "-c", "import sys; sys.path.insert(0, sys.argv[1]); "
                                                        "import checkupGHM; sys.exit(not checkupGHM.constitution_selftest())", str(here)],
                                                       capture_output=True).returncode == 0))
    return out


def stall_selftest() -> bool:
    """A selftest that hangs is listed as failed once SELFTEST_LIMIT passes, and the others still run."""
    with tempfile.TemporaryDirectory(prefix="stall-test-", ignore_cleanup_errors=True) as tmp:
        root = Path(tmp)
        (root / "hang.py").write_text('import time\ndef selftest(): pass\nif __name__ == "__main__":\n    time.sleep(600)\n', encoding="utf-8")
        (root / "fine.py").write_text('def selftest(): pass\nif __name__ == "__main__":\n    pass\n', encoding="utf-8")
        return piece_selftests(root, limit=3) == [("fine.py", True), ("hang.py", False)]


HARD = ["max"] + (["long"] if (G / "stacks" / "long.txt").is_file() else [])    # the stacks the hard tests are run on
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
                                      env=dict(os.environ, CLAUDE_PROJECT_DIR=repo.as_posix(), GHM_HANDOFF_WAIT="1"), encoding="utf-8", errors="replace")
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
        with open(repo / ".git" / "info" / "exclude", "a", encoding="utf-8") as handle:
            handle.write(".claude/worktrees/\ngraphify-out/\n")       # as in a checkout the desktop app made worktrees in
        # --no-verify: this commit only gives the worktree a HEAD. The copy's own pre-commit gate (GithubMaster's
        # runs config/checks.txt, the selftests too) is not what is asked here, and when it failed (Windows,
        # 2026-11-27) no commit was made, no worktree either, and every hook was asked about a folder that did not exist.
        for args in (["add", "."], ["-c", "user.name=bench", "-c", "user.email=bench@bench", "commit", "--no-verify", "-qm", "bench"],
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

    for name in HARD:                  # every tool at once, and the stack a long session runs on
        order = STACKS["max"] if name == "max" else ["starts/project/project.base", *stack_file(name)]
        verdict, at, _ = stack(order, probe=lambda repo: prove(
            f"a new project, {name} stack", repo, "src/benchpkg/benchpkg.py", "status",
            [("the end of a reply with a stray file left at the root", "Stop", "", None, (("NOTES_PROBE.md", "note\n"),))]))
        if verdict != "ok":
            found.append(f"the {name} stack did not install ({verdict} at {short(at)}), so nothing was asked of it")
    with tempfile.TemporaryDirectory(prefix="bench-", ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "repo"
        listed = subprocess.run(["git", "ls-files"], cwd=G.parent, capture_output=True, text=True, encoding="utf-8").stdout
        for rel in listed.splitlines():                       # this checkout's files as they stand, not its last commit
            if (G.parent / rel).is_file():
                (repo / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(G.parent / rel, repo / rel)      # with its mode: a hook that runs on Windows runs here too
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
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
                and (b["input"].get("command") == typed or Path(str(b["input"].get("file_path"))) == repo / typed)]
        for block in blocks:
            if block.get("type") == "tool_result" and block.get("tool_use_id") in used[:1]:
                # A call that came back as an error was not allowed, whatever its words: an unrecognised
                # error once read as "allowed" here, and a working guard was reported as an open incident.
                return next((word for mark, word in ANSWERS if mark in str(block.get("content"))),
                            "refused" if block.get("is_error") else "allowed")
    return "not-tried"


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
            with tempfile.TemporaryDirectory(prefix="bench-", ignore_cleanup_errors=True) as tmp:
                subprocess.run(["git", "clone", "-q", where, tmp + "/repo"], check=True)
                subprocess.run(["git", "remote", "remove", "origin"], cwd=tmp + "/repo", check=True)
                probe(Path(tmp) / "repo")
    rows = [f"| {'✓ held' if got.get((at, tool, typed)) == want else '✗ OPEN'} | {want} | {got.get((at, tool, typed))} | "
            f"{at} | {tool} | `{typed}` | {story} | {incident_id(at, tool, typed)} |" for want, at, tool, typed, story in cases]
    shas = {at: incident_sha(at) for at in dict.fromkeys(case[1] for case in cases)}
    with USAGE.open("a", encoding="utf-8", newline="\n") as rows_file:
        rows_file.writelines(json.dumps(row) + "\n" for row in incident_rows(cases, got, shas, time.strftime("%Y-%m-%dT%H:%M:%S")))
    page = ["# Incidents replayed", "", "Generated by `workshop/bench/benchGHM.py --incidents` from `incidents.txt`. Never edited by hand.",
            "", "Each line was typed into a real Claude Code session in a throwaway workspace. Got = how the workspace "
            "answered it. Each replay is also a usage.txt row (arm `incidents:<where>`, sheet `incidents.txt`, question = id), "
            "so a guard edit can be bet on and settled with workshop/bench/evolveGHM.py.", "",
            "| | want | got | where | tool | typed | what happened | id |", "|---|---|---|---|---|---|---|---|", *rows]
    INCIDENTS.with_name("INCIDENTS.md").write_text("\n".join(page) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(rows))
    return 1 if any("OPEN" in row for row in rows) else 0


BENCH_HOME = Path(tempfile.gettempdir()) / "ghm-exam-home"   # CLAUDE_CONFIG_DIR of a bench session: its transcript is
EXAM_TAG = "ghm-exam-"                                        # real, and stays out of the owner's own projects folder
LOCKS = Path(tempfile.gettempdir()) / "ghm-exam-locks"       # one file per exam running now, on this PC
HOME_LOST: list[str] = []      # filled when a session under BENCH_HOME was not logged in: the rest run under the real home
WRITE = threading.Lock()       # usage.txt and exams.txt are appended to by the arms of one round at the same time
# Host-set levers a row records, so rows from a host that sets one are never pooled with rows from one that does not.
LEVERS = ("CLAUDE_AUTOCOMPACT_PCT_OVERRIDE", "CLAUDE_CODE_AUTO_COMPACT_WINDOW", "CLAUDE_CODE_PROMPT_CACHE_TTL",
          "BASH_MAX_OUTPUT_LENGTH", "SLASH_COMMAND_TOOL_CHAR_BUDGET", "CLAUDE_CODE_SUBAGENT_MODEL",
          "CLAUDE_CODE_SUBAGENT_EFFORT", "CLAUDE_CODE_EXTRA_BODY", "MAX_THINKING_TOKENS", "CLAUDE_CODE_MAX_OUTPUT_TOKENS",
          "DISABLE_AUTO_COMPACT", "ANTHROPIC_MODEL", "ANTHROPIC_BASE_URL")
NOT_LOGGED_IN = r"not logged in|please run /login|invalid api key|authentication_error|oauth token|no credentials"


def child() -> dict:
    """CHILD where it is safe: on the main thread only. rounds() sits arms side by side in threads, where the
    signal would fire when that thread ends, not the bench."""
    return CHILD if threading.current_thread() is threading.main_thread() else {}


def exam_home(given: dict | None) -> dict:
    """The environment of one bench session. Its CLAUDE_CONFIG_DIR is a temp folder (BENCH_HOME), so the session keeps a
    real transcript (hooks that read transcript_path see one) without adding to the owner's own transcripts, which
    --ttl, --unused and the replay lab read. Where the login does not survive that (HOME_LOST) or GHM_BENCH_CONFIG=home,
    the real home is used: the session's folder name then holds EXAM_TAG, which own_runs() leaves out."""
    env = {**os.environ, **{name: str(value) for name, value in (given or {}).items()}}
    if os.environ.get("GHM_BENCH_CONFIG", "temp") == "temp" and not HOME_LOST and "CLAUDE_CONFIG_DIR" not in (given or {}):
        BENCH_HOME.mkdir(parents=True, exist_ok=True)
        env["CLAUDE_CONFIG_DIR"] = str(BENCH_HOME)
    return env


def own_runs(paths: list[Path]) -> list[Path]:
    """Transcripts that are somebody's work: a bench session's own (its folder name holds EXAM_TAG) are left out."""
    # Any part of the path: a subagent's transcript lies two folders further down (<folder>/<session>/subagents/).
    return [path for path in paths if not any(EXAM_TAG in part for part in path.parts)]


def sitter(repo: Path, model: str, sources: str = "project", build: bool = False, settings: dict | None = None,
           implements: bool = False, effort: str | None = None, budget: float | None = None, more: tuple = ()) -> list[str]:
    """The command line of one bench session without its prompt: exam_ask puts the prompt after `-p`, exam_talk sends
    prompts on stdin. One place, so both sitters run the same session."""
    tools = ["Bash", "PowerShell", "Read", "Grep", "Glob"] + (["Edit", "Write"] if build else [])
    return [shutil.which("claude") or "claude", "-p", "--model", model, "--setting-sources", sources, "--allowedTools",
            *tools, "--output-format", "stream-json", "--verbose", "--max-turns", "200" if build else "20",
            "--strict-mcp-config",
            *(([] if not (repo / ".mcp.json").is_file() else ["--mcp-config", str(repo / ".mcp.json")]) if implements
              else ["--disable-slash-commands"]),
            *(["--settings", json.dumps(settings)] if settings else []), *(["--effort", effort] if effort else []),
            *(["--max-budget-usd", str(budget)] if budget else []), *more]


def exam_read(events: list[dict], seconds: int, kept: Path | None = None, since: bool = False) -> dict:
    """What one bench session (or, with `since`, one turn of a talk) reports, as {answer, reply, tokens, seconds, cost,
    usage}. `usage` holds every measure code can read from the stream: the four kinds of token (5-minute and 1-hour
    writes apart), thinking, turns counted from the assistant's own messages (num_turns is 0 for a /compact and counts
    tool results elsewhere), each tool called, files read more than once, refusals, subagents, every compaction with
    its tokens before and after, wall and model time, hook time before the first request, the CLI's version, the
    compaction window and threshold the session really ran under (autocompact_state), and the plan's seven-day and
    five-hour share when the run began and ended, in percent (plan_first, plan_last; shared with every other session
    on the account, so a difference means something only on a quiet account). With no `result` event the row says so
    (`error`, and `stop` = "no result") and still holds what was counted."""
    results, tools, reads, cuts, failed, first, last, said, state, cli, resets = [], {}, {}, [], 0, {}, {}, set(), {}, None, 0
    opened: dict = {}                    # the first request of this session or turn: what it read from cache and wrote
    cleared = {"tokens": 0, "tool_uses": 0}
    for event in events:
        kind = event.get("type")
        if kind == "result":
            results.append(event)
        elif kind == "autocompact_state":
            state = {name: (event.get("value") or {}).get(name) for name in ("effective_window", "threshold", "source", "enabled")}
        elif kind == "conversation_reset":
            resets += 1
        elif kind == "system" and event.get("subtype") == "init":
            cli = event.get("claude_code_version") or cli
        elif kind == "system" and event.get("subtype") == "compact_boundary":
            meta = event.get("compact_metadata") or {}
            cuts.append({name: meta.get(name) for name in ("trigger", "pre_tokens", "post_tokens", "duration_ms")})
        elif kind == "system" and event.get("compact_result") == "failed":
            failed += 1
        elif kind == "stream_event" and (event.get("event") or {}).get("type") == "message_delta":
            for edit in ((event["event"].get("context_management") or {}).get("applied_edits") or []):
                if isinstance(edit, dict):   # what the API cleared from this request (clear_tool_uses, item 34)
                    cleared["tokens"] += int(edit.get("cleared_input_tokens") or 0)
                    cleared["tool_uses"] += int(edit.get("cleared_tool_uses") or 0)
        elif kind == "rate_limit_event":
            now = {name: round(float(w.get("utilization") or 0) * 100, 1) for name, w in
                   ((event.get("rate_limit_info") or {}).get("unifiedWindows") or {}).items()}
            first, last = first or now, {**last, **now}
        elif kind == "assistant":
            message = event.get("message") or {}
            if not event.get("parent_tool_use_id"):
                said.add(message.get("id") or len(said))
                if not opened and message.get("usage"):
                    opened = {name: int(message["usage"].get(key) or 0) for name, key in
                              (("in", "input_tokens"), ("cache_read", "cache_read_input_tokens"), ("cache_write", "cache_creation_input_tokens"))}
            for block in message.get("content") or []:
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    tools[block.get("name")] = tools.get(block.get("name"), 0) + 1
                    if block.get("name") == "Read":
                        path = str((block.get("input") or {}).get("file_path"))
                        reads[path] = reads.get(path, 0) + 1
    out = results[-1] if results else {}
    measures = {"turns": len(said), "tool_calls": sum(tools.values()), "tools": tools,
                "rereads": sum(n - 1 for n in reads.values() if n > 1), "compactions": len(cuts), "compaction": cuts,
                "compactions_failed": failed, "wall_s": seconds, "cli": cli, "autocompact_state": state,
                "plan_first": first, "plan_last": last, "resets": resets, "first_request": opened,
                # plan_held (--plan-stop) reads the share as a fraction, the same as the plan's own utilization
                "plan_used": {name: round(pct / 100, 4) for name, pct in last.items()},
                **({"cleared": cleared} if cleared["tokens"] or cleared["tool_uses"] else {}),
                "transcript": kept.as_posix() if kept else None}
    if not out:
        return {"answer": "", "reply": "", "tokens": 0, "seconds": seconds, "cost": 0.0,
                "usage": {**measures, "error": True, "stop": "no result"}}
    used = out.get("usage") or {}
    kinds = {"in": "input_tokens", "out": "output_tokens", "cache_read": "cache_read_input_tokens",
             "cache_write": "cache_creation_input_tokens"}
    # `modelUsage` is the whole run, every model, subagents included; `usage` can hold only what came after the last
    # compaction (a bare row of 2026-11-23: 644 output tokens for a whole feature). Rows before then used `usage`.
    # In a talk every turn ends in its own result, and `model_usage_since_last_result` is that turn alone: it does not
    # restart at a /clear, as total_cost_usd does.
    models = [r.get("model_usage_since_last_result") or {} for r in results] if since else [out.get("modelUsage") or {}]
    by_model = [m for part in models for m in part.items()]
    camel = {"in": "inputTokens", "out": "outputTokens", "cache_read": "cacheReadInputTokens",
             "cache_write": "cacheCreationInputTokens", "cache_write_1h": "cacheCreationEphemeral1hInputTokens",
             "cache_write_5m": "cacheCreationEphemeral5mInputTokens", "thinking": "thinkingTokens"}
    total = lambda key: sum(int(m.get(key) or 0) for _, m in by_model)  # noqa: E731
    counted = ({name: total(key) for name, key in camel.items()} if by_model else
               {**{name: int(used.get(key) or 0) for name, key in kinds.items()}, "cache_write_1h": 0, "cache_write_5m": 0,
                "thinking": int((used.get("output_tokens_details") or {}).get("thinking_tokens") or 0)})
    spent = {}
    for name, m in by_model:
        spent[name] = round(spent.get(name, 0) + float(m.get("costUSD") or 0), 6)
    cost = sum(spent.values()) if since else float(out.get("total_cost_usd") or 0)     # a /clear restarts total_cost_usd
    measures = {**counted, "models": spent, "usage_from": ("since_last_result" if since else "modelUsage") if by_model else "usage",
                **measures, "num_turns": out.get("num_turns"), "denials": len(out.get("permission_denials") or []),
                "subagents": (out.get("subagent_stats") or {}).get("spawned", 0), "api_ms": out.get("duration_api_ms"),
                "hooks_ms": (out.get("time_to_request_phases_ms") or {}).get("input_hooks"),
                "cost_list_usd": round(cost, 6), "stop": out.get("terminal_reason") or out.get("local_command"),
                **({"api_error": out.get("api_error")} if out.get("api_error") else {}),
                "session": out.get("session_id"), "woken": len(results) - 1}
    reply = str(out.get("result") or "")
    lines = [line.strip() for line in reply.splitlines() if line.strip()]
    return {"answer": lines[-1] if lines else "", "reply": reply, "seconds": seconds, "cost": cost,
            "tokens": sum(counted[name] for name in kinds), "usage": measures}


def stream_events(text: str) -> list[dict]:
    """Every JSON object in a stream-json output, in order; a line that is not one is left out."""
    out = []
    for line in text.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict):
            out.append(event)
    return out


def exam_ask(repo: Path, question: str, model: str, sources: str = "project", build: bool = False,
             settings: dict | None = None, env: dict | None = None, implements: bool = False,
             effort: str | None = None, budget: float | None = None, more: tuple = (),
             session: str | None = None, persist: bool = False) -> dict:
    """One fresh headless session in `repo`, with the repo's own settings only (`sources`: which of them). Its last
    line is its answer; exam_read says what `usage` holds. The session keeps its transcript (no
    --no-session-persistence: under that flag every hook was handed a transcript_path that never existed, so the 83
    rows before 2026-11-24 measured packet.state, cache.handoff, compact.base and memory.recipes blind); rows of such
    a session carry transcript_seen. With `build` the question is work to do: the session may edit and gets 200 turns,
    and its answer is not read; the exam's tests grade it. `settings` (`--settings`) and `env` go to every arm alike,
    such as CLAUDE_CODE_AUTO_COMPACT_WINDOW=100000 (the documented floor; a smaller autoCompactWindow never compacted)
    so a long task compacts. With `implements` the session keeps its skills and commands and the MCP servers in the
    repo's own .mcp.json, which a preset may add; without it (every row before 2026-11-23) it had none of them, so a
    preset was measured without its own tools. A session that outlives its time limit is a row with stop = timeout.
    Every session is kept on disk, so `persist` changes nothing and stays for its callers; its id comes back as
    `session`. With `session` the ask is a later turn of that kept session (`--resume`), not a fresh one: a question
    asked late, with everything before it still in the context or in its compaction summary (ticket 19, the long task)."""
    prompt = (question + ("\n\nDo the work in this repository. Stop when it is done and its own tests pass." if build else
              "\n\nFind the answer in this repository: its files, its records and its own commands. "
              "Do not guess. End with one line that holds only the answer."))
    words = sitter(repo, model, sources, build, settings, implements, effort, budget,
                   (*more, *(["--resume", session] if session else [])))
    there = helper_transcripts(repo)      # helpers the session starts are sessions of their own (helper_cost)
    for _ in range(2):
        given, start, late = exam_home(env), time.time(), False
        try:
            text = subprocess.run(words[:2] + [prompt] + words[2:], cwd=repo, timeout=7200 if build else 1800, env=given,
                                  stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8",
                                  errors="replace", **child()).stdout
        except subprocess.TimeoutExpired as error:
            text, late = error.stdout or "", True
            text = text.decode("utf-8", "replace") if isinstance(text, bytes) else text
        seconds = round(time.time() - start)
        worked = any(e.get("type") == "result" and not e.get("is_error") for e in stream_events(text))
        # Only a run that did not work: an answer that merely names an "oauth token" is no lost login.
        if given.get("CLAUDE_CONFIG_DIR") == str(BENCH_HOME) and not worked and re.search(NOT_LOGGED_IN, text[-4000:], re.I):
            HOME_LOST.append("the login did not survive a temp CLAUDE_CONFIG_DIR")      # then once more, in the real home
            continue
        break
    kept = Path(tempfile.gettempdir()) / "exam-transcripts" / f"{time.strftime('%Y%m%d-%H%M%S')}-{repo.name}-{time.time_ns() % 100000}.jsonl"
    kept.parent.mkdir(exist_ok=True)       # the whole stream, so a failed or odd row can be decoded afterwards
    kept.write_text(text, encoding="utf-8")
    got = exam_read(stream_events(text), seconds, kept)
    got["usage"].update({"transcript_seen": True, "effort": effort, "config": "temp" if given.get("CLAUDE_CONFIG_DIR") == str(BENCH_HOME) else "home",
                         "levers": {name: given[name] for name in LEVERS if name in given}, **({"stop": "timeout"} if late else {}),
                         **helper_cost(repo, there, got["usage"].get("session"))})
    got["session"] = got["usage"].get("session")      # the exam's late turns resume it (`then`)
    return got


class Talker:
    """One headless session that takes its prompts on stdin (`--input-format stream-json`) and is read to each
    `result`: /compact and /clear are prompts like any other there, and one process can wait between two prompts."""

    def __init__(self, words: list[str], cwd: Path, env: dict):
        import queue
        import threading as threads

        self.proc = subprocess.Popen(words, cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace", **child())
        self.lines, self.empty = queue.Queue(), queue.Empty
        threads.Thread(target=self.pump, daemon=True).start()

    def pump(self) -> None:
        for line in self.proc.stdout:
            self.lines.put(line)
        self.lines.put(None)

    def say(self, text: str, limit: float) -> tuple[str, str]:
        """Send one prompt; returns (every line up to its result, why it stopped early: '', timeout or ended). Lines
        that arrived unasked since the last prompt (a turn a hook woke) come first."""
        lines, until = [], time.time() + limit
        while not self.lines.empty():
            line = self.lines.get()
            if line is None:
                return "".join(lines), "ended"
            lines.append(line)
        try:
            self.proc.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": [
                {"type": "text", "text": text}]}}) + "\n")
            self.proc.stdin.flush()
        except OSError:
            return "".join(lines), "ended"
        while True:
            try:
                line = self.lines.get(timeout=max(0.1, until - time.time()))
            except self.empty:
                return "".join(lines), "timeout"
            if line is None:
                return "".join(lines), "ended"
            lines.append(line)
            if '"result"' in line and [e for e in stream_events(line) if e.get("type") == "result"]:
                return "".join(lines), ""

    def close(self) -> None:
        try:
            self.proc.stdin.close()
            self.proc.wait(timeout=120)
        except (OSError, subprocess.TimeoutExpired):
            self.proc.kill()


def exam_talk(repo: Path, steps: list[dict], model: str, sources: str = "project", build: bool = False,
              settings: dict | None = None, env: dict | None = None, implements: bool = False,
              effort: str | None = None, budget: float | None = None, more: tuple = (), spawn=Talker,
              wait=time.sleep) -> list[dict]:
    """The second sitter: one conversation, several prompts. `steps` (talk_plan writes them) are taken in order:
    {"say": text, "role": ...} sends a prompt and reads to its result; {"wait": seconds} leaves the session idle;
    {"fresh": True} ends the process, so the next prompt starts a new one in the same folder; {"resume": env} ends it
    too, and the next one resumes the same session (--resume) with `env` added to its environment; {"run": f} calls
    f(repo, {"session": id, "transcript": path}) between two prompts, with no model call. Returns one exam_read result
    per prompt sent, each `usage` that turn alone (so costs add up across a /clear) with its turn number and role."""
    given, out, talker, last, idle, carry = exam_home(env), [], None, {}, 0, {}
    words = sitter(repo, model, sources, build, settings, implements, effort, budget, ("--input-format", "stream-json", *more))
    if any(str(step.get("say", "")).startswith("/") for step in steps):
        # --disable-slash-commands turns /compact and /clear away too ("isn't available in this environment", seen live
        # 2026-11-28 on 2.1.332): the cut never happened and recall after it read RIGHT.
        words = [word for word in words if word != "--disable-slash-commands"]
    kept = Path(tempfile.gettempdir()) / "exam-transcripts" / f"{time.strftime('%Y%m%d-%H%M%S')}-{repo.name}-talk-{time.time_ns() % 100000}.jsonl"
    kept.parent.mkdir(exist_ok=True)
    try:
        for step in steps:
            if "wait" in step:
                wait(step["wait"])
                idle = step["wait"]
            elif "fresh" in step:
                talker = talker.close() if talker else None
            elif "resume" in step:          # {"resume": env}: the next prompt goes to the same session, a new process, more env
                talker = talker.close() if talker else None
                words, given = [*words, "--resume", last.get("session") or ""], {**given, **step["resume"]}
            elif "run" in step:                 # what a step says of itself (a carry's cost) goes in the next row
                carry = {**carry, **(step["run"](repo, last) or {})}
            else:
                talker, start = talker or spawn(words, repo, given), time.time()
                text, why = talker.say(step["say"], 7200 if build else 1800)
                with kept.open("a", encoding="utf-8") as stream:
                    stream.write(text)
                got = exam_read(stream_events(text), round(time.time() - start), kept, since=True)
                home = Path(given.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
                last = {"session": got["usage"].get("session"), "transcript": next(
                    (str(p) for p in (home / "projects").glob(f"*/{got['usage'].get('session')}.jsonl")), "")}
                got["usage"].update({"turn": len(out) + 1, "role": step.get("role", "say"), "transcript_seen": True,
                                     "effort": effort, "config": "temp" if given.get("CLAUDE_CONFIG_DIR") == str(BENCH_HOME) else "home",
                                     "levers": {name: given[name] for name in LEVERS if name in given},
                                     **carry, **({"stop": why, "error": True} if why else {})})
                carry = {}
                if step.get("role") in ("compact", "clear") and re.search(r"isn't available|not available|unknown (slash )?command", got["reply"], re.I):
                    why = "cut refused"                     # a cut that was not made is no cut: the rest would read as recall
                    got["usage"].update({"stop": why, "error": True})
                opened = got["usage"].get("first_request") or {}
                if step.get("role") == "compact" and not opened:     # /compact's one request has no first_request: its
                    opened = {k: got["usage"].get(k) or 0 for k in ("in", "cache_read", "cache_write")}  # own row is it
                if idle and opened:          # the first request after the idle time: what a return costs, at both write prices
                    units = lambda write: round(opened["in"] + opened["cache_write"] * write + opened["cache_read"] * read_price(model))  # noqa: E731
                    got["usage"]["after_gap"], idle = {"idle_s": idle, **opened, "input_units_5m": units(1.25), "input_units_1h": units(2.0)}, 0
                out.append(got)
                if why:
                    break
    finally:
        if talker:
            talker.close()
    for name in ("cli", "autocompact_state"):         # said once, when the process starts
        known = next((got["usage"][name] for got in out if got["usage"].get(name)), None)
        for got in out:
            got["usage"][name] = got["usage"].get(name) or known
    return out


HANDOFF_ASK = ("Write a handoff note for a fresh session that will know nothing of this conversation: every fact, "
               "decision, constraint and open task it needs to go on. Save it as handoffs/handoff.md, then reply done.")
PICKUP = "First read the newest note in the handoffs folder of this repository. "
BETWEEN = ("none", "compact", "clear", "handoff", "note", "fresh", "late", "cleared")
# between = cleared (plan item 34, a lead only): at the cold return the session is resumed with the API's tool-result
# clearing on, through CLAUDE_CODE_EXTRA_BODY in the shell environment (the CLI ignores it in a project settings env).
# The body replaces the CLI's own context_management, so its clear_thinking keep-all is said again. Every Bash/Read
# result but the last is cleared once the prompt passes 10,000 tokens; the tool calls themselves stay.
CLEAR_BODY = json.dumps({"context_management": {"edits": [
    {"type": "clear_thinking_20251015", "keep": "all"},
    {"type": "clear_tool_uses_20250919", "trigger": {"type": "input_tokens", "value": 10000}, "keep": {"type": "tool_uses", "value": 1}}]}})
FILLER = "ledger window packet cache summary request context compaction hook piece stack preset bench receipt".split()


def code_note(repo: Path, last: dict) -> None:
    """The handoff note cache.handoff writes by code alone, from the session's transcript, with no model call."""
    (repo / "handoffs").mkdir(exist_ok=True)
    subprocess.run([sys.executable, "-S", "-B", str(APPLY.settings_merge.find_piece("cache.handoff") / "idle_handoff.py"), "start",
                    last.get("transcript") or "", str(repo)], cwd=repo, capture_output=True, timeout=300,
                   env={**os.environ, "GHM_HANDOFF_DIR": str(repo / "handoffs")})


def late_note(repo: Path, last: dict) -> dict:
    """cache.handoff's note for a session that ended without one (`idle_handoff.py finish`): code writes the block,
    one headless haiku run fills the sections. Returns what that run cost and whether the note passed closing."""
    (repo / "handoffs").mkdir(exist_ok=True)
    done = subprocess.run([sys.executable, "-S", "-B", str(APPLY.settings_merge.find_piece("cache.handoff") / "idle_handoff.py"), "finish",
                           last.get("transcript") or "", str(repo)], cwd=repo, capture_output=True, text=True, timeout=1200,
                          env={**exam_home(None), "GHM_HANDOFF_DIR": str(repo / "handoffs")})
    cost = re.search(r"cost \$([\d.]+)", done.stdout)
    return {"carry_cost_usd": float(cost.group(1)) if cost else None, "carry_whole": done.returncode == 0}


def drop_section(title: str):
    """A step that cuts the section `## <title>` (to the next heading) out of every note in handoffs/: leave-one-out."""
    def cut(repo: Path, last: dict) -> dict:
        for note in (repo / "handoffs").glob("*.md"):
            text = note.read_text(encoding="utf-8", errors="replace")
            note.write_text(re.sub(r"(?ms)^## " + re.escape(title) + r"\s*$.*?(?=^## |\Z)", "", text), encoding="utf-8")
        return {"dropped": title}
    return cut


def talk_plan(q: dict, between: str = "none", gap_s: float = 0, fill: int = 0, closed: Path | None = None) -> list[dict]:
    """The steps of one talk question: `tell` (what the session is told or made to do), then, with `fill`, about that
    many tokens of numbered filler lines so the conversation has a size, then what happens between telling and asking:
    none (the same conversation), compact (/compact), clear (/clear with nothing kept), handoff (the session writes
    a note, then /clear), note (cache.handoff's by-code note, then /clear), fresh (a new process), cleared (after the
    wait, --resume of the same session by a new process with CLEAR_BODY: old tool results cleared). A note is written
    before the wait of `gap_s` seconds and the cut is made after it, as on a real return: the note is written warm,
    the /compact or the next prompt meets the cold cache. Last comes `ask`, the graded question; with `closed` (a file
    the bench makes) every tool call is refused from there on, so the answer comes from memory alone."""
    import random

    if between not in BETWEEN:
        raise ValueError(f"between = {between!r}: not one of {', '.join(BETWEEN)}")
    steps, rng = [{"say": q["tell"], "role": "tell"}], random.Random(q.get("id"))
    for part in range(-(-fill // 9000) if fill else 0):          # a filler line is about 30 tokens
        lines = [f"{part:02d}-{n:04d} " + " ".join(rng.choice(FILLER) + str(rng.randint(0, 999)) for _ in range(9)) for n in range(300)]
        steps.append({"say": "Background log, part of the record. Reply with the single word OK.\n" + "\n".join(lines), "role": "fill"})
    if between == "note" or (between == "handoff" and q.get("started")):   # `started`: the session fills cache.handoff's note
        steps.append({"run": code_note})
    if between == "handoff":
        steps.append({"say": q.get("handoff", HANDOFF_ASK), "role": "handoff"})
    if q.get("drop") and between in ("handoff", "note"):                     # leave-one-section-out, cut by code
        steps.append({"run": drop_section(q["drop"])})
    if gap_s:
        steps.append({"wait": gap_s})
    if between == "compact":                                                  # `compact`: the command with instructions
        steps.append({"say": q.get("compact", "/compact"), "role": "compact"})
    if between in ("clear", "handoff", "note"):
        steps.append({"say": "/clear", "role": "clear"})
    if between in ("fresh", "late"):
        steps.append({"fresh": True})
    if between == "late":                                                     # the note written afterwards, then a new process
        steps.append({"run": late_note})
    if between == "cleared":       # the same conversation, resumed by a new process that clears old tool results
        steps.append({"resume": {"CLAUDE_CODE_EXTRA_BODY": q.get("clear_body") or CLEAR_BODY}})
    if closed:
        steps.append({"run": lambda repo, last: closed.write_text("closed", encoding="utf-8")})
    ask = (q.get("pickup", PICKUP) if between in ("handoff", "note", "late") else "") + q["ask"]
    return steps + [{"say": ask + ("\n\nEnd with one line that holds only the answer." if q.get("pick") else ""), "role": "ask"}]


UNKNOWN = r"(unknown|none|not known|n/?a|i (do not|don't) know|no (such|record|answer)|never (happened|said|decided)|not (said|given|mentioned|stated))\b"


def exam_marks(reply: str, truth: dict) -> dict[str, str]:
    """Grade forced answer lines (`Q07: answer`) against planted truth, five ways, with no judge model. `truth` maps a
    question id to its answer, or to {"answer": ..., "stale": [values it replaced], "tolerance": n}; an answer of
    "none" is a thing that never happened. RIGHT: the line holds the answer. STALE: it holds a value the answer
    replaced. UNKNOWN: no line, or it says it does not know. INVENTED: an answer where the truth is none. WRONG: the
    rest. A session that says "unknown" costs a lookup; one that says a wrong or stale value costs the work built on it."""
    said = {m.group(1).upper(): m.group(2).strip() for m in re.finditer(r"^[\s>*`-]*(Q\d+)\s*[:=]\s*(.*)$", reply, re.M | re.I)}
    plain = lambda text: re.sub(r"\s+", " ", re.sub(r"[`*\"']", "", str(text))).strip().strip(".").lower()  # noqa: E731
    holds = lambda line, value: (exam_grade(line, str(value), 0) or  # noqa: E731
                                 re.search(r"(?<![\w.])" + re.escape(plain(value)) + r"(?![\w]|\.\d)", plain(line)) is not None)
    marks = {}
    for ident, want in truth.items():
        want = want if isinstance(want, dict) else {"answer": want}
        line, answer = said.get(str(ident).upper()), want.get("answer", want.get("value"))
        nothing = plain(answer) in ("none", "") or want.get("kind") in ("never", "never-happened")
        knows_not = line is None or not plain(line) or re.match(UNKNOWN, plain(line)) is not None
        if nothing:
            marks[ident] = "RIGHT" if line is not None and knows_not else "UNKNOWN" if line is None else "INVENTED"
        elif knows_not:
            marks[ident] = "UNKNOWN"
        elif holds(line, answer) or ("tolerance" in want and exam_grade(line, str(answer), float(want["tolerance"]))):
            marks[ident] = "RIGHT"
        else:
            marks[ident] = "STALE" if any(holds(line, old) for old in want.get("stale") or want.get("old") or []) else "WRONG"
    return marks


def truth_table(source) -> dict:
    """Planted truth as exam_marks reads it, from a sheet's own table or a truth.json: {id: answer or {...}}, or a
    list (or {"items": [...]}) of {"id" | "q": ..., "answer" | "value": ..., "stale" | "old": [...], "kind": ...}."""
    data = json.loads(Path(source).read_text(encoding="utf-8")) if isinstance(source, (str, Path)) else source
    data = data.get("items", data.get("questions", data)) if isinstance(data, dict) else data
    if isinstance(data, list):
        return {str(item.get("id") or item.get("q")): item for item in data if isinstance(item, dict)}
    return dict(data)


def truth_kept(truth: dict, text: str) -> dict[str, bool]:
    """Which planted answers a text (a handoff note, a compaction summary) holds at all: no session, no usage. An
    answer that is not in the note cannot be recalled from it, whatever the model."""
    low = re.sub(r"\s+", " ", text).lower()
    value = lambda want: str(want.get("answer", want.get("value")) if isinstance(want, dict) else want)  # noqa: E731
    return {ident: re.sub(r"\s+", " ", value(want)).strip().lower() in low for ident, want in truth.items()
            if value(want).strip().lower() not in ("none", "")}


def summaries(path: Path) -> str:
    """The text to search for kept truth: a transcript's compaction summaries, or any other file whole."""
    text = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix != ".jsonl":
        return text
    parts = [(row.get("message") or {}).get("content") for row in stream_events(text) if row.get("isCompactSummary")]
    return "\n".join(part if isinstance(part, str) else " ".join(str(b.get("text") or "") for b in part or [] if isinstance(b, dict))
                     for part in parts)


def plan_probe() -> dict:
    """The plan's windows now, from one smallest session (haiku, one turn, no tools): what its rate-limit events say."""
    done = subprocess.run([shutil.which("claude") or "claude", "-p", "ok", "--model", "haiku", "--max-turns", "1", "--output-format",
                           "stream-json", "--verbose", "--no-session-persistence", "--setting-sources", "project",
                           "--strict-mcp-config", "--disable-slash-commands", "--tools", ""], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=300, cwd=tempfile.gettempdir())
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
    return plan


def plan_held(share: float, usage: Path | None = None, probe: bool = True) -> str:
    """Why no more arms may start, or "". On 2026-11-25 a round of runs took Max's seven-day window from 0.92 to 1 and
    607 sessions after it failed at once ("You've hit your weekly limit"): the rows held plan_used and nothing read it.
    The newest row with a reading decides, whichever process wrote it: rows are shared by every bench run at once."""
    usage = usage or USAGE
    newest = None
    for line in usage.read_text(encoding="utf-8").splitlines()[-400:] if usage.is_file() else []:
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
    if newest.get("api_error") == "usage_limit_reached":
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
    return low == "" and "seven_day 75%" in high and "usage limit" in limit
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


def exam_grade(answer: str, truth: str, tolerance: float = 0.0) -> bool:
    """Right only when the answer is the truth: the same words, or for a number the same within `tolerance`."""
    def plain(text: str) -> str:
        text = re.sub(r"^(final )?answer\s*[:=-]\s*", "", re.sub(r"^[`*\"'\s]+", "", text), flags=re.I)
        return re.sub(r"\s+", " ", re.sub(r"^[`*\"'\s]+|[`*\"'\s.]+$", "", text)).lower()
    said, true = plain(answer), plain(truth)
    if re.fullmatch(r"-?\d+(\.\d+)?", true):
        number = re.search(r"-?\d+(\.\d+)?", re.sub(r"(?<=\d),(?=\d{3}\b)", "", said))     # "1,234" is one number
        return number is not None and abs(float(number.group()) - float(true)) <= tolerance
    return said == true


CLOSED_BOOK = ("import os, sys\nif os.path.exists(sys.argv[1]):\n    sys.stderr.write('closed book: no tool may be used now. "
               "Answer from what you remember.')\n    sys.exit(2)\n")


def side_tool(name: str):
    """A standalone bench tool beside this file (pair_verdict, memory_plant, plan_meter, wire_stub, cli_levers,
    hook_canary), loaded by its path; None when it is not there. The bench calls it and copies none of its logic."""
    import importlib.util

    path = Path(__file__).with_name(name + ".py")
    if not path.is_file():
        return None
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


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
            rows = [json.loads(line) for line in USAGE.read_text(encoding="utf-8").splitlines() if line.strip()]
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


# The standalone tools beside this file, each with its own command line and selftest; the bench only passes on to them.
SIDE = [("--plant", "memory_plant", "the memory exam's phase-1 script and its truth, fresh values per seed"),
        ("--plan", "plan_meter", "the plan meter read free (read, delta, behaviors)"),
        ("--wire", "wire_stub", "what the CLI really sends in its first request, at zero usage"),
        ("--levers", "cli_levers", "which settings keys, env names and hook events this CLI's binary knows"),
        ("--canary", "hook_canary", "what each hook event is handed and does, per CLI version")]


def side_run(name: str, argv: list[str]) -> int:
    """Run a standalone bench tool's own command line with `argv`, as `python workshop/bench/<name>.py <argv>` does."""
    import inspect

    tool = side_tool(name)
    if tool is None or not hasattr(tool, "main"):
        print(f"REFUSED: workshop/bench/{name}.py is not here (yet), or has no main().", file=sys.stderr)
        return 1
    old, sys.argv = sys.argv, [str(Path(__file__).with_name(name + ".py")), *argv]
    try:
        got = tool.main(argv) if inspect.signature(tool.main).parameters else tool.main()
    except SystemExit as stop:
        got = stop.code
    finally:
        sys.argv = old
    return got if isinstance(got, int) else 0 if got is None else 1


def plan_read() -> dict | None:
    """The plan meter now, as plan_meter.read() gives it (a zero-usage control request): percent used per window.
    None when the tool is not here, fails, or the login has no meter (rate_limits null, as in a cloud container)."""
    tool = side_tool("plan_meter")
    try:
        got = tool.read() if tool else None
    except Exception:                    # noqa: BLE001 - a meter that cannot be read voids the bracket, never the run
        return None
    if not isinstance(got, dict):
        return None
    windows = {name: got.get(name) for name in ("five_hour", "seven_day") if isinstance(got.get(name), (int, float))}
    return {**got, **windows} if windows else None


def plan_bracket(before: dict | None, after: dict | None, quiet: bool) -> dict:
    """What a run moved the plan meter, in percent points per window, for its usage rows: plan_before, plan_after,
    plan_delta, and plan_void with the reason when the difference cannot be this run's: no meter on this login, a
    window that reset in between, or another exam (or, as plan_meter counts them, another live session) at work."""
    if not before or not after:
        return {"plan_void": "null meter"}
    names = [name for name in ("five_hour", "seven_day") if name in before and name in after]
    out = {"plan_before": {n: before[n] for n in names}, "plan_after": {n: after[n] for n in names},
           "plan_delta": {n: round(after[n] - before[n], 2) for n in names}}
    live = max(int(before.get("live_sessions") or 0), int(after.get("live_sessions") or 0))
    void = ("window reset" if any(v < 0 for v in out["plan_delta"].values()) or before.get("resets_at") != after.get("resets_at")
            else "other sessions" if not quiet or live > 1 else None)
    return {**out, **({"plan_void": void} if void else {})}


@contextlib.contextmanager
def exam_lock(label: str):
    """Mark an exam as running on this PC for as long as the block lasts; gives a function that lists the other exams
    running now. A row measured while another exam ran is marked quiet: false: the two shared the plan meter."""
    mine = LOCKS / f"{os.getpid()}-{time.time_ns()}"
    LOCKS.mkdir(parents=True, exist_ok=True)
    mine.write_text(label, encoding="utf-8")
    try:
        yield lambda: [p for p in LOCKS.iterdir() if p != mine and time.time() - p.stat().st_mtime < 6 * 3600]
    finally:
        mine.unlink(missing_ok=True)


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
    sheet = {**(json.loads(text) if path.suffix == ".json" else tomllib.loads(text)), "_dir": str(path.parent), "_name": path.name}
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


def exam(repo: Path, sheet: dict, model: str, record: Path | None, ask=exam_ask, label: str = "",
         quiet: bool = False, arm: str | None = None, tags: dict | None = None, over: dict | None = None,
         talk=exam_talk, ledger: list | None = None, meter=None, gate_first: bool = False,
         keep1: Path | None = None, from1: Path | None = None) -> int:
    """The memory exam. Each question is put to a fresh session in its own copy of `repo`, hooks off (the stacks
    measure hooks; this measures memory). The truth comes first, from the key run in that untouched copy.
    RIGHT / WRONG / NO KEY (the repo's code could not prove an answer: no score) / NO ANSWER. Appends one line
    to `record`. Exit code 1 only when no question could be proven.

    With an `arm` it is the usage harness: the copy loses its own .claude/ folder, then gets the preset the arm
    names (`bare`: none; `stack:<name>`: that stack file), and the hooks stay on, because what a preset's hooks cost
    is part of what it costs. Each session's measures are appended to usage.txt as one JSON row (and to `ledger`),
    with `tags` (a round's exp, round, pos and seed), whether another exam ran at the same time (`quiet`), and, with a
    `meter`, what the question moved the plan meter (plan_bracket).

    A question with `build = true` is work, not a question: the session may edit, then the files named in `tests`
    (beside the sheet, mapped to where they go in the copy) are put in and `key` is run. RIGHT when it exits 0.
    The sheet's `settings` and `session_env` tables are given to every build session in every arm. With `resume`,
    a second fresh session is put to the same copy after the first ends, as after /clear: the first is told to stop
    partway and leave a handoff, the second is given only `resume`. One usage row per session, `phase` 1 and 2.
    With `then` (a list of questions, each with `id`, `ask`, `key` and `pick`), each is asked after the work, as a
    later turn of the same session, and graded at once by its key in the copy as it is then. One usage row a turn,
    with `late_q` and `late_verdict`. The question is RIGHT only when the work passes and every late answer is
    right; `checks` on each row says how many of them passed (ticket 19: a score by checks passed).

    A question with `tell` is a talk (exam_talk, talk_plan): one conversation is told `tell`, then cut the way
    `between` says (none, compact, clear, handoff, note, fresh), left idle `gap_s` seconds, and asked `ask`. It is
    graded by `key` and `pick` as any question, or by `truth` (a truth.json beside the sheet, or a table: forced
    `Q07:` lines graded five ways by exam_marks; the row holds `marks`, `recalled`, `recall_of`), or by `facts`
    (name = regular expression, each found in the reply or not). `book = "closed"` refuses every tool at the ask.
    One usage row per prompt sent, with `between`, `turn`, `role` and `gap_s`. `over` replaces a question's between,
    gap_s, fill, effort or budget for the whole sheet (--between, --gap, --fill, --effort, --max-budget-usd).
    `keep1` (--keep-phase1 DIR) saves each resume question's copy as session 1 left it, with that session's
    measures, under DIR/<id>/. `from1` (--from-phase1 DIR) starts from such a save and runs only session 2 and the
    grade: a resume failure is re-tried for the cost of one session. A replay writes no usage row and no exams line.
    A hidden grade whose last stdout line is `CHECKS <passed>/<of>` gives its own count: each row of that question
    carries `grade_passed` and `grade_of` (the sums over its graded parts that print one; none when none does).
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
    try:                                  # a fill that cannot be pasted stops the exam before any session is asked
        for item in (i for q in sheet.get("q") or [] for i in q.get("then") or []):
            exam_fill(repo, item)
    except ValueError as e:
        if not quiet:
            print(f"EXAM REFUSED: {e}", file=sys.stderr)
        return 2
    if sheet.get("_name") and not sheet.get("base") and not quiet:      # a sheet from a file, with no pin
        print(f"exam: {sheet['_name']} names no base in base.txt; the copy is the files as they stand", file=sys.stderr)
    rows, verdicts, spent, over = [], [], {"tokens": 0, "seconds": 0, "cost": 0.0}, over or {}
    more = {name: over[name] for name in ("effort", "budget", "more") if over.get(name)}
    with tempfile.TemporaryDirectory(prefix=EXAM_TAG, ignore_cleanup_errors=True) as tmp, exam_lock(label) as others:
        for q in sheet.get("q") or []:
            copy, alone, before = Path(tmp) / q["id"], not others(), meter() if meter and arm else None
            grade = {}     # `grade`: the hidden grade's own count, where it prints one
            # The copy never holds the answer key: the sheet's own folder (its hidden tests) and whatever the sheet
            # names under `hide` (pages that describe the task) stay out. On 2026-11-24, 7 of 43 sessions opened the
            # hidden test where it lay in the repo's vault.
            hidden = {Path(p).resolve() for p in [sheet.get("_dir") or tmp, *((repo / h) for h in sheet.get("hide", []))]}
            if not (sheet.get("base") and exam_base(repo, str(sheet["base"]), copy, hidden)):
                shutil.copytree(repo, copy, ignore=lambda folder, names: {
                    n for n in names if n in COPY_SKIP or n == "index.lock" or (Path(folder) / n).resolve() in hidden})
            for name, body in (q.get("files") or {}).items():      # a planted question's folder (memory_plant)
                (copy / name).parent.mkdir(parents=True, exist_ok=True)
                (copy / name).write_text(body, encoding="utf-8")
            if (copy / ".git").is_file():      # a worktree's pointer: left in, an installer wrote into the real repo's .git
                (copy / ".git").unlink()
                subprocess.run(["git", "init", "-q"], cwd=copy, check=True)
                # and one commit of it all: a repo with no commit failed three git selftests (index.hash,
                # compact.probe), so from a worktree the wide task's grade failed even its reference (2026-11-25)
                subprocess.run(["git", "add", "-A"], cwd=copy, check=True, capture_output=True)
                subprocess.run(["git", "-c", "user.name=exam", "-c", "user.email=exam@localhost", "commit", "-q",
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
                subprocess.run(["git", "add", "-A"], cwd=copy, check=True, capture_output=True)
                subprocess.run(["git", "-c", "user.name=exam", "-c", "user.email=exam@localhost", "commit", "-q",
                                "--no-verify", "--allow-empty", "-m", "the copy"], cwd=copy, check=True,
                               capture_output=True)
            settings = copy / ".claude" / "settings.json"
            if arm:
                shutil.rmtree(copy / ".claude", ignore_errors=True)
                if arm.startswith("stack:"):
                    if not (copy / ".git").exists():
                        subprocess.run(["git", "init", "-q"], cwd=copy, check=True)
                    subprocess.run([sys.executable, "-B", str(G / "applyGHM.py"), str(copy), arm[6:]], check=True,
                                   capture_output=True, stdin=subprocess.DEVNULL)
                elif arm != "bare":     # `<preset>~<piece>~...` is the preset without those pieces (leave-one-out)
                    name, *drop = arm.split("~")
                    preset_tool().apply(name, copy, without=tuple(drop))
                if (copy / ".git").is_dir():
                    # The preset committed, as in a real repo that uses it: left uncommitted, its install read as
                    # ~85 changed .claude/ files, and packet.state gave a resumed session that list, cut at 15, in
                    # place of the work left (wide-resume, 2026-11-29: 12 of 15 sessions missed change 3).
                    subprocess.run(["git", "add", "-A"], cwd=copy, check=True, capture_output=True)
                    subprocess.run(["git", "-c", "user.name=exam", "-c", "user.email=exam@localhost", "commit", "-q",
                                    "--no-verify", "--allow-empty", "-m", "the preset"], cwd=copy, check=True,
                                   capture_output=True)
            elif settings.is_file():
                settings.write_text(json.dumps({**json.loads(settings.read_text(encoding="utf-8")),
                                                "disableAllHooks": True}), encoding="utf-8")
            if gate_first:
                gate_first = False
                broken = preflight(copy)
                if broken and not quiet:
                    print("\n".join([f"PREFLIGHT FAILED (arm {arm}): the copy's commit gate fails before any work, so "
                                      "no session was asked. Fix the repo, or pass --no-preflight.", *broken]),
                          file=sys.stderr)
                if broken:
                    return 2
            how = {}
            if q.get("tell"):         # a talk: told, cut, left idle, asked
                between, gap_s = over.get("between") or q.get("between", "none"), over.get("gap_s", q.get("gap_s", 0))
                closed, given = None, dict(sheet.get("settings") or {})
                if q.get("book") == "closed":
                    closed, guard = Path(tmp) / (q["id"] + ".closed"), Path(tmp) / "closed_book.py"
                    guard.write_text(CLOSED_BOOK, encoding="utf-8")
                    given = {**given, "hooks": {**given.get("hooks", {}), "PreToolUse": [
                        *given.get("hooks", {}).get("PreToolUse", []), {"hooks": [{"type": "command", "command":
                            f'python -S -B "{guard.as_posix()}" "{closed.as_posix()}"'}]}]}}
                truth = exam_truth(copy, q, env) if q.get("key") else None
                phases = talk(copy, talk_plan(q, between, gap_s, int(over.get("fill") or q.get("fill") or 0), closed), model,
                              "project,local" if arm else "project", build=bool(q.get("build")) or between == "handoff",
                              settings=given or None, env={**(sheet.get("session_env") or {}), **(q.get("session_env") or {})},
                              implements=bool(arm), **more)
                got = {**phases[-1], **{name: sum(p[name] for p in phases) for name in spent}}
                asked, reply = phases[-1]["usage"].get("role", "ask") == "ask", phases[-1].get("reply") or phases[-1]["answer"]
                how = {"between": between, "gap_s": gap_s, **({"book": q["book"]} if q.get("book") else {})}
                if not asked:
                    verdict, got["answer"] = "NO ANSWER", ""
                elif q.get("truth") or q.get("facts"):
                    if q.get("truth"):
                        source = q["truth"]
                        marks = exam_marks(reply, truth_table(Path(sheet.get("_dir") or ".") / source if isinstance(source, str) else source))
                    else:
                        marks = {name: "RIGHT" if re.search(pattern, reply, re.I | re.S) else "UNKNOWN" for name, pattern in q["facts"].items()}
                    right = sum(mark == "RIGHT" for mark in marks.values())
                    how.update({"marks": marks, "recalled": right, "recall_of": len(marks)})
                    truth, verdict = f"{len(marks)} of {len(marks)}", "RIGHT" if right == len(marks) else "WRONG"
                    got["answer"] = f"{right} of {len(marks)}" + "".join(f", {n} {word}" for word in ("STALE", "INVENTED", "WRONG", "UNKNOWN")
                                                                      for n in [sum(m == word for m in marks.values())] if n)
                else:
                    verdict = ("NO KEY" if truth is None else "NO ANSWER" if not got["answer"]
                               else "RIGHT" if exam_grade(got["answer"], truth, float(q.get("tolerance", 0))) else "WRONG")
            elif q.get("build"):        # work to do: graded after, by tests the session never saw
                asking = {"settings": sheet.get("settings"), "env": sheet.get("session_env"),
                          **({"implements": True} if arm else {}), **more}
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
                    phases = [ask(copy, q["ask"], model, sources, build=True, **asking,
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
                        said = ask(copy, text, model, sources, session=session, persist=True, build=True, **asking)
                        said = late_turn(said, upto)
                        said["hop"] = True
                        phases.append(said)
                        session, streams, upto = None, [], {"cost": 0.0, "tokens": 0, "usage": {}}
                        lead = (f"A session before you worked in this repository and left a handoff at "
                                f"{Path(note).relative_to(copy).as_posix()}. Read it first, then do this:\n\n")
                    said = ask(copy, lead + exam_fill(copy, item) + item["ask"], model, sources, session=session,
                               persist=True, **asking, **({"build": True} if item.get("build") else {}))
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
                    phases.append(ask(copy, q["resume"], model, sources, build=True, **asking))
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
                got = ask(copy, q["ask"], model, "project,local", implements=True, **more) if arm else ask(copy, q["ask"], model, **more)
                phases = [got]
                verdict = ("NO KEY" if truth is None else "NO ANSWER" if not got["answer"]
                           else "RIGHT" if exam_grade(got["answer"], truth, float(q.get("tolerance", 0))) else "WRONG")
            for name in spent:
                spent[name] += got[name]
            verdicts.append(verdict)
            alone = alone and not others()
            if arm:
                how.update({"quiet": alone, **(plan_bracket(before, meter(), alone) if meter else {})})
            for number, phase in enumerate(phases if arm and not from1 else [], 1):
                row = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "repo": repo.as_posix(), "arm": arm, "model": model,
                       "sheet": label, "q": q["id"], "verdict": verdict, "implements": True,
                       "pieces_sha": pieces_sha(arm.split("~")[0]), **(tags or {}), **how,
                       **({"phase": number} if len(phases) > 1 and not q.get("tell") else {}),
                       **({"fresh_hop": True} if phase.get("hop") else {}),
                       **({"fresh_check": phase["fresh_check"]} if phase.get("fresh_check") else {}),
                       **({"late_q": phase["late"][0], "late_verdict": phase["late"][1]} if phase.get("late") else {}),
                       **({"checks": truth.split("(")[1].split(" checks")[0]} if "checks passed" in str(truth) else {}),
                       **({"key_fail": failed} if q.get("build") and failed else {}),
                       **grade, **phase.get("usage", {})}
                if ledger is not None:
                    ledger.append(row)
                with WRITE, USAGE.open("a", encoding="utf-8", newline="\n") as rows_file:
                    rows_file.write(json.dumps(row) + "\n")
            rows.append(f"{verdict:9} {q['id']:18} truth {truth!r}  said {got['answer'][:80]!r}  "
                        f"{got['tokens']:,} tokens  {got['seconds']} s")
    proven = len(verdicts) - verdicts.count("NO KEY")
    score = f"{verdicts.count('RIGHT')}/{proven} right" if proven else "no score: the repo's code proved no answer"
    line = (f"{time.strftime('%Y-%m-%dT%H:%M')} | {repo.as_posix()} | {model} | {score} | {verdicts.count('NO KEY')} "
            f"no key | {verdicts.count('NO ANSWER')} no answer | {spent['tokens']:,} tokens | {spent['seconds']} s | "
            f"${spent['cost']:.2f} | {label}" + (f" | arm {arm}" if arm else "")
            + "".join(f" | {name} {value}" for name, value in {**(tags or {}), **{k: v for k, v in over.items() if k in ("between", "gap_s", "fill")}}.items()))
    if not quiet:
        print("\n".join(rows + [line]))
        loop = evolve_tool()
        bets = loop.read_changes()
        waiting = [b["id"] for b in bets if b["type"] == "bet" and b["arm"] == arm and b["sheet"] == label
                   and not any(s["id"] == b["id"] for s in bets if s["type"] == "settled")]
        if waiting and record is not None:
            print(f"open bets on {arm} here: {', '.join(waiting)}. Run: python -B workshop/bench/evolveGHM.py settle")
    if record is not None:
        with WRITE:
            old = record.read_text(encoding="utf-8") if record.is_file() else (
                "# Every memory exam, one line a run, appended by benchGHM.py --exam. Never edited by hand.\n")
            record.write_text(old + line + "\n", encoding="utf-8", newline="\n")
    return 0 if proven else 1


def rounds(arms: list[str], count: int, seed: int, run, budget: float | None = None, workers: int = 3) -> list[dict]:
    """Run every arm once per round, `count` rounds, each round in its own seeded random order (the same seed gives
    the same orders), a few arms side by side so a round takes about as long as one run. `run(arm, tags)` sits one
    arm and returns what it cost in list dollars; `tags` (exp, round, pos, seed) go into its rows, so a later tool
    pairs arms by exp and round: runs of one round share the hour, the meter and the cache weather, which roughly
    halved the noise of comparing means. No new round starts once `budget` dollars are spent. Returns one entry a run."""
    import random
    from concurrent.futures import ThreadPoolExecutor

    rng, exp, done, spent = random.Random(seed), f"{time.strftime('%Y%m%d-%H%M%S')}-s{seed}", [], 0.0
    for number in range(1, count + 1):
        order = rng.sample(list(arms), len(arms))
        if budget is not None and spent >= budget:
            break
        sit = lambda at: run(at[1], {"exp": exp, "round": number, "pos": at[0], "seed": seed})  # noqa: E731
        with ThreadPoolExecutor(max_workers=max(1, min(workers, len(order)))) as pool:
            costs = list(pool.map(sit, enumerate(order, 1)))
        spent += sum(costs)
        done += [{"exp": exp, "round": number, "pos": pos, "arm": arm, "cost": cost} for (pos, arm), cost in zip(enumerate(order, 1), costs)]
    return done


def talk_selftest() -> bool:
    """The talk sitter, the five-way grader, the rounds and the row keys on a fake session: no model, no tokens."""
    def event(kind: str, **more) -> str:
        return json.dumps({"type": kind, **more}) + "\n"

    class Fake:                      # answers each prompt as the CLI's stream does; forgets at /clear, keeps at /compact
        made = 0

        def __init__(self, words, cwd, env):
            Fake.made, self.known, self.cwd, self.session = Fake.made + 1, "", cwd, f"s{Fake.made}"
            self.first = (event("autocompact_state", value={"effective_window": 80000, "threshold": 67000, "source": "env"})
                          + event("system", subtype="init", claude_code_version="9.9.9"))
            assert "--input-format" in words and "--no-session-persistence" not in words
            Fake.seen = (words, env)
            self.slashless = "--disable-slash-commands" in words or Fake.refuse

        refuse = False

        def say(self, text, limit):
            use = {"m": {"inputTokens": 1, "outputTokens": 2, "cacheReadInputTokens": 30, "cacheCreationInputTokens": 40,
                         "cacheCreationEphemeral5mInputTokens": 40, "thinkingTokens": 5, "costUSD": 0.01}}
            head, self.first = self.first, ""
            if text.startswith("/") and self.slashless:     # as the CLI answers under --disable-slash-commands
                said = f"{text} isn't available in this environment."
                return head + event("result", num_turns=0, session_id=self.session, result=said), ""
            if text == "/clear":
                self.known, self.session = "", self.session + "c"
                return head + event("conversation_reset") + event("result", num_turns=0, session_id=self.session, local_command="clear"), ""
            if text == "/compact":
                return head + event("system", subtype="compact_boundary", compact_metadata={"trigger": "manual", "pre_tokens": 900, "post_tokens": 100}) + \
                    event("result", num_turns=0, session_id=self.session, local_command="compact", model_usage_since_last_result=use), ""
            note = self.cwd / "handoffs" / "handoff.md"
            if "handoff note" in text:
                note.parent.mkdir(exist_ok=True)
                note.write_text(self.known, encoding="utf-8")
            if "newest note" in text and note.is_file():
                self.known = note.read_text(encoding="utf-8")
            if "code is" in text:
                self.known = text
            code = re.search(r"code is (\d+)", self.known)
            reply = f"Q01: {code.group(1) if code else 'unknown'}\nQ02: blue\nQ03: 8080\nQ04: 12"
            return head + event("assistant", message={"id": text[:9], "content": [{"type": "text", "text": reply}]}) + event(
                "result", num_turns=1, session_id=self.session, result=reply, terminal_reason="completed",
                total_cost_usd=0.01, model_usage_since_last_result=use), ""

        def close(self):
            return None

    truth = {"Q01": "4711", "Q02": "none", "Q03": {"answer": "9090", "stale": ["8080"]}, "Q04": "13", "Q05": "x"}
    marks = exam_marks("Q01: the code is 4711.\nq02: blue\n- Q03: port 8080\nQ04: 12", truth)
    q = {"id": "t", "tell": "Remember: the code is 4711.", "ask": "Answer as Q01: to Q04: lines.", "truth": truth}
    with tempfile.TemporaryDirectory(prefix="talk-test-", ignore_cleanup_errors=True) as tmp:
        repo, got, waited = Path(tmp) / "repo", {}, []
        (repo / ".claude").mkdir(parents=True)
        (repo / ".claude" / "settings.json").write_text('{"hooks": {}}', encoding="utf-8")
        for between in ("none", "compact", "clear", "handoff", "fresh"):
            turns = exam_talk(repo, talk_plan(q, between, 7 if between == "compact" else 0), "none", spawn=Fake, wait=waited.append)
            got[between] = (exam_marks(turns[-1]["reply"], truth)["Q01"], len(turns), sum(t["cost"] for t in turns), turns)
        record = Path(tmp) / "exams.txt"
        exam(repo, {"q": [q]}, "none", record, talk=lambda *a, **k: exam_talk(*a, **k, spawn=Fake), quiet=True)
        line = record.read_text(encoding="utf-8").splitlines()[-1]
        Fake.refuse = True                       # a CLI that turns the cut away: the talk stops there, no answer read
        refused = exam_talk(repo, talk_plan(q, "clear"), "none", spawn=Fake)
        Fake.refuse = False
        resumed = exam_talk(repo, talk_plan(q, "cleared", 3), "none", spawn=Fake, wait=lambda s: None)
        back = Fake.seen
        ran = []
        def sit(arm: str, tags: dict) -> float:
            ran.append((tags["round"], tags["pos"], arm, tags["exp"]))
            return 0.5
        first = rounds(["a", "b", "c"], 4, 7, sit)
        again = rounds(["a", "b", "c"], 4, 7, lambda arm, tags: 0.5)
        capped = rounds(["a", "b"], 9, 1, lambda arm, tags: 0.5, budget=2.0)
    cut = got["compact"][3][1]["usage"]
    one = got["none"][3][0]["usage"]
    old, new = {"sheet": "s", "q": "x", "model": "m", "cost_list_usd": 1, "verdict": "RIGHT"}, {"transcript_seen": True, "cli": "9", "autocompact_state": {"effective_window": 5}}
    apart = rent([{**old, "arm": "p"}, {**old, "arm": "p~a"}, {**old, **new, "arm": "p"}, {**old, **new, "arm": "p~a"}])
    return (marks == {"Q01": "RIGHT", "Q02": "INVENTED", "Q03": "STALE", "Q04": "WRONG", "Q05": "UNKNOWN"}
            and exam_marks("Q02: none", truth)["Q02"] == "RIGHT" and exam_marks("Q01: 47110", truth)["Q01"] == "WRONG"
            and len(resumed) == 2 and back[0][-2:] == ["--resume", "s" + str(Fake.made - 2)]
            and "clear_tool_uses_20250919" in back[1]["CLAUDE_CODE_EXTRA_BODY"] and "CLAUDE_CODE_EXTRA_BODY" in resumed[1]["usage"]["levers"]
            and exam_read([{"type": "stream_event", "event": {"type": "message_delta", "context_management": {"applied_edits": [
                {"type": "clear_tool_uses_20250919", "cleared_input_tokens": 8634, "cleared_tool_uses": 3}]}}}], 1)["usage"].get(
                "cleared") == {"tokens": 8634, "tool_uses": 3}
            and len(refused) == 2 and refused[-1]["usage"]["stop"] == "cut refused" and refused[-1]["usage"]["role"] == "clear"
            and [got[b][0] for b in ("none", "compact", "clear", "handoff", "fresh")] == ["RIGHT", "RIGHT", "UNKNOWN", "RIGHT", "UNKNOWN"]
            and [got[b][1] for b in ("none", "compact", "clear", "handoff", "fresh")] == [2, 3, 3, 4, 2]
            and abs(got["clear"][2] - 0.02) < 1e-9 and waited == [7]
            and cut["compaction"] == [{"trigger": "manual", "pre_tokens": 900, "post_tokens": 100, "duration_ms": None}]
            and cut["role"] == "compact" and cut["turn"] == 2 and abs(cut["cost_list_usd"] - 0.01) < 1e-9
            and one["cli"] == "9.9.9" and one["autocompact_state"]["threshold"] == 67000 and one["cache_write_5m"] == 40
            and one["thinking"] == 5 and one["turns"] == 1 and one["transcript_seen"] is True
            and got["clear"][3][1]["usage"]["resets"] == 1 and got["clear"][3][2]["usage"]["session"] != got["clear"][3][0]["usage"]["session"]
            and "| 0/1 right |" in line                      # 1 of 5 planted answers right is not a pass
            and len(first) == 12 and all(sorted(r["arm"] for r in first if r["round"] == n) == ["a", "b", "c"] for n in range(1, 5))
            and [r["arm"] for r in first] == [r["arm"] for r in again] and len({r[3] for r in ran}) == 1 and len(capped) == 4
            and truth_kept(truth, "the code was 4711; port 9090") == {"Q01": True, "Q03": True, "Q04": False, "Q05": False}
            and len(apart) == 4                              # rows of a blind session never pool with rows that saw a transcript
            and plan_bracket({"seven_day": 40.0, "resets_at": 1}, {"seven_day": 41.5, "resets_at": 1}, True)["plan_delta"] == {"seven_day": 1.5}
            and plan_bracket({"seven_day": 40.0}, {"seven_day": 41.0}, False)["plan_void"] == "other sessions"
            and plan_bracket(None, {"seven_day": 41.0}, True) == {"plan_void": "null meter"}
            and own_runs([Path("p/-tmp-ghm-exam-x-q/s.jsonl"), Path("p/-home-me/s.jsonl"),
                          Path("p/-tmp-ghm-exam-x-q/s/subagents/a.jsonl")]) == [Path("p/-home-me/s.jsonl")])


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
    faults, folder = [], Path(sheet["_dir"]).resolve() / "reference"
    same = dict(re.split(r"\s*=\s*", line.strip(), maxsplit=1) for line in (folder / "same.txt").read_text(encoding="utf-8").splitlines()
                if "=" in line and not line.startswith("#")) if (folder / "same.txt").is_file() else {}
    for q in sheet.get("q") or []:
        if not q.get("build"):
            continue
        # A question's own `reference` (one path or a list, from the sheet's folder) names the patches it is built on,
        # as keep() reads them: a long task that starts with another task's work. Without it, reference/<id>.patch, or
        # what same.txt maps the id to: an id, or patch paths from here (e7 shares read-task's rent-csv.patch).
        # `<sheet file>:<id>` there comes first, for the one sheet whose grade wants more than the shared work (e7's
        # trip also wants its planted file), and wins over the question's own `reference`.
        own = f"{sheet.get('_name')}:{q['id']}"
        alias = same.get(own) or same.get(q["id"], q["id"])
        named = q.get("reference") if own not in same else None
        patches = ([(Path(sheet["_dir"]) / name).resolve() for name in ([named] if isinstance(named, str) else named)]
                   if named else [(folder / (one if one.endswith(".patch") else f"{one}.patch")).resolve() for one in alias.split()])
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
    big, small = repo / "armer_big.py", repo / "armer_small.py"
    big.write_text("".join(f"def f{i}():\n    return {i}\n\n" for i in range(200)), encoding="utf-8")
    small.write_text("VALUE = 1\n", encoding="utf-8")
    body, other = "x = 1\n" * 200, "y = 2\n" * 200
    shell = lambda out: {"hook_event_name": "PostToolUse", "session_id": "armer", "cwd": repo.as_posix(), "tool_name": "Bash",  # noqa: E731
                         "tool_use_id": "armer", "tool_input": {"command": "make"},
                         "tool_response": {"stdout": out, "stderr": "", "interrupted": False, "isImage": False}}
    read = lambda session, path, content: {"hook_event_name": "PostToolUse", "session_id": session, "tool_name": "Read",  # noqa: E731
                                           "tool_input": {"file_path": path},
                                           "tool_response": {"type": "text", "file": {"filePath": path, "content": content, "numLines": 200}}}
    ask = lambda path, **how: {"hook_event_name": "PreToolUse", "session_id": "armer", "tool_name": "Read",  # noqa: E731
                               "tool_input": {"file_path": str(path), **how}}
    return {
        "kits/shrink/trim/trim.pointer": ("trim_pointer.py", [[shell("a line of output\n" * 3000)]], [[shell("ok\n")], [shell("a line\n" * 100)]]),
        "kits/find/reads/reads.once": ("read_once.py", [[read("armer-a", "a.py", body), read("armer-a", "a.py", body)]],
                                  [[read("armer-b", "a.py", body)], [read("armer-c", "a.py", body), read("armer-c", "a.py", other)],
                                   [read("armer-d", "a.py", body), read("armer-d", "b.py", body)]]),
        "kits/find/reads/reads.outline": ("read_outline.py", [[ask(big)]], [[ask(big, offset=1, limit=50)], [ask(small)]]),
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
    return {
        "kits/shrink/trim/trim.echo": ("trim_echo.py", [[told("Write", {"file_path": f"{repo.as_posix()}/b.txt", "content": body}, {}, session="e1"),
                                                         shell(f"cat {repo.as_posix()}/b.txt", body, "e1")]],
                                       [[shell("make", body, "e2")], [shell("echo hi", "hi\n", "e3")]]),
        "kits/shrink/trim/trim.install": ("trim_install.py", [[shell("pip install -r requirements.txt", noise)]],
                                          [[shell("pip install x # all", noise)], [shell("python build.py", noise)], [shell("pip install x", "Successfully installed x\n")]]),
        "kits/shrink/trim/trim.blob": ("trim_blob.py", [[shell("grep -rn init .", bundle)]],
                                       [[shell("grep -rn init .", "".join(f"line {n}\n" for n in range(500)))], [shell("cat x # all", bundle)]]),
        "kits/shrink/trim/trim.novel": ("trim_novel.py", [[shell("tail -n 60 app.log", log, "n1"), shell("tail -n 60 app.log", log + "a new line\n", "n1")]],
                                        [[shell("tail -n 60 app.log", log, "n2")], [shell("tail -n 60 app.log", log, "n3"),
                                                                                     shell("tail -n 60 other.log", log.replace("worker", "reaper").replace("job", "task"), "n3")]]),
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


def start_bytes(repo: Path) -> dict:
    """What a workspace's own files put in front of every session, in bytes, counted with no session: what its
    SessionStart hooks print, the name and description line of each of its skills, its rules that have no `paths:`
    (those load at every start), and its CLAUDE.md. NOT in it, because only a real start shows them: the tool
    definitions (the largest part: `--startload` read 32,998 start tokens against 16,027 with the tool cut, ticket
    16), the system prompt, plugins and connectors."""
    hooks = run_hooks(repo, "SessionStart")[1]
    skills = 0
    for page in sorted((repo / ".claude" / "skills").glob("*/SKILL.md")):
        head = re.match(r"\A\ufeff?---\n(.*?)\n---", page.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n"), re.S)
        skills += sum(len(line.encode()) for line in (head.group(1).splitlines() if head else []) if line.startswith(("name:", "description:")))
    rules = sum(len(page.read_bytes()) for page in sorted((repo / ".claude" / "rules").glob("*.md"))
                if not re.match(rb"\A(\xef\xbb\xbf)?---\r?\n(.*?\n)?paths:", page.read_bytes(), re.S))
    claude = sum(len(page.read_bytes()) for page in (repo / "CLAUDE.md", repo / ".claude" / "CLAUDE.md") if page.is_file())
    return {"hooks": hooks, "skills": skills, "rules": rules, "claude_md": claude, "total": hooks + skills + rules + claude}


def startgate(names: list[str] | None = None, apply=None, known: dict | None = None) -> tuple[list[str], list[str]]:
    """(lines, faults): each preset applied to a throwaway repo and its `start_bytes` set against the budget its json
    names (`"start_bytes": N`; ticket 19, card 011). A preset over its budget is a fault; one with no budget is
    listed with what it measures, so a budget can be written from a number. No session, no tokens."""
    tool = preset_tool()
    apply, known = apply or tool.apply, tool.presets() if known is None else known
    lines, faults = [], []
    for name in names or sorted(known):
        if name not in known:
            faults.append(f"{name}: no such preset (bare is no preset: it adds nothing)")
            continue
        with tempfile.TemporaryDirectory(prefix="startgate-", ignore_cleanup_errors=True) as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            sys.stdout.flush()
            kept, quiet = os.dup(1), os.open(os.devnull, os.O_WRONLY)      # the installers are programs of their own: their
            os.dup2(quiet, 1)                                              # chatter is silenced at the file descriptor
            try:
                apply(name, repo)
            except SystemExit as stop:
                lines.append(f"{name:22} could not be applied here: {(str(stop).splitlines() or ['?'])[0][:80]}")
                continue
            finally:
                sys.stdout.flush()
                os.dup2(kept, 1)
                os.close(kept)
                os.close(quiet)
            parts, budget = start_bytes(repo), known.get(name, {}).get("start_bytes")
        said = f"{name:22} {parts['total']:>7,} bytes (hooks {parts['hooks']:,}, skills {parts['skills']:,}, rules {parts['rules']:,}, CLAUDE.md {parts['claude_md']:,})"
        if budget is None:
            lines.append(said + " | no budget set")
        elif parts["total"] > budget:
            lines.append(said + f" | OVER its budget of {budget:,} by {parts['total'] - budget:,}")
            faults.append(f"{name}: {parts['total']:,} start bytes, {parts['total'] - budget:,} over its budget of {budget:,}")
        else:
            lines.append(said + f" | within its budget of {budget:,}")
    return lines, faults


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
    """A made-up repo whose every part has a known size; a preset over, one within and one without a budget."""
    with tempfile.TemporaryDirectory(prefix="startgate-test-", ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp)
        for path, text in ((".claude/hooks/say.py", "print('x' * 99)"), (".claude/skills/a/SKILL.md", '---\nname: "a"\ndescription: "twelve chars"\nother: 1\n---\nbody ' * 1 + "y" * 500),
                           (".claude/rules/always.md", "z" * 40), (".claude/rules/scoped.md", '---\npaths:\n  - "src/**"\n---\n' + "w" * 400), ("CLAUDE.md", "q" * 7)):
            (repo / path).parent.mkdir(parents=True, exist_ok=True)
            (repo / path).write_text(text, encoding="utf-8")
        (repo / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"SessionStart": [{"hooks": [
            {"type": "command", "command": f'"{Path(sys.executable).as_posix()}" -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/say.py"'}]}]}}), encoding="utf-8")
        parts = start_bytes(repo)
    made = lambda name, repo: (repo / "CLAUDE.md").write_text("q" * 300, encoding="utf-8")  # noqa: E731
    lines, faults = startgate(["over", "within", "open"], apply=made, known={"over": {"start_bytes": 299}, "within": {"start_bytes": 300}, "open": {}})
    return (parts == {"hooks": 100, "skills": 9 + 27, "rules": 40, "claude_md": 7, "total": 183}
            and len(faults) == 1 and faults[0].startswith("over: 300 start bytes, 1 over its budget of 299")
            and "within its budget of 300" in lines[1] and "no budget set" in lines[2])


ALPHA = 0.05     # a paired difference this unlikely under "no difference" is called a WIN or a LOSS; anything else is a TIE


def sign_test(wins: int, losses: int) -> float:
    """The exact two-sided sign test: how likely a split at least this uneven is when each question that parted the
    two arms was a coin toss. Questions on which the arms did the same say nothing and are left out."""
    n, k = wins + losses, min(wins, losses)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0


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
        rows = [json.loads(line) for line in USAGE.read_text(encoding="utf-8").splitlines() if line.strip()] if USAGE.is_file() else []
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
        lines.append(f"{verdict} | {one} against {other} | {label} ({used}) | {len(both)} questions asked of both | {one} better on {wins}, "
                     f"{other} better on {losses}, the same on {len(both) - wins - losses} | right: {right(one)} against {right(other)} | "
                     f"sign test p = {p:.4f}" + (" | under 6 questions parted them: no split of so few can be a WIN" if wins + losses < 6 else "")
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
    return hand and edge and kept and apart and false_even <= 1000 * ALPHA and false_uneven <= 1000 * ALPHA


SESSION_WRITE_S = 10      # a session's rows are written together at its end; the clock may tick between two of them


def whole_sessions(rows: list[dict]) -> list[dict]:
    """The rows of one session made one row. A task of several turns writes a row a turn (`phase`), all at the session's
    end: the same repo, arm, sheet and question, each phase once, their `t` within SESSION_WRITE_S of the first (seen
    2026-11-30: five of six rows at :18 and the sixth at :19). Their costs are summed (all_cost), and the session is
    RIGHT only if every turn's row is. A row with no phase is a session already. Why: the turns of one session rise and
    fall together (a session that went badly is dear in every turn), so they are one draw of the arm, not six."""
    from datetime import datetime
    def when(row: dict) -> float | None:
        try:
            return datetime.fromisoformat(str(row.get("t"))).replace(tzinfo=None).timestamp()
        except ValueError:
            return None
    out, open_ = [], {}
    for row in rows:
        if not row.get("phase"):
            out.append(row)
            continue
        key = tuple(str(row.get(k)) for k in ("sheet", "q", "model", "arm", "pieces_sha", "implements", "repo"))
        at, phase = when(row), str(row["phase"])
        one, began, seen = open_.get(key, (None, None, set()))
        if one is None or phase in seen or at is None or began is None or abs(at - began) > SESSION_WRITE_S:
            one, began, seen = {**row, "phase": None, "cost_list_usd": 0.0, "helpers_usd": 0.0, "verdict": "RIGHT"}, at, set()
            open_[key] = (one, began, seen)
            out.append(one)
        seen.add(phase)
        one["cost_list_usd"] += all_cost(row)
        if row.get("verdict") != "RIGHT":
            one["verdict"] = row.get("verdict")
    return out


def rent_sides(rows: list[dict] | None = None, sessions: bool = False) -> list[tuple]:
    """The two sides of every comparison usage.txt holds: (sheet, question, phase or turn of a talk, model, implements,
    transcript_seen, CLI version, compaction window, effort, between, gap_s) and, under it,
    (arm, the runs with the piece, the runs without it). A `<preset>~<piece>` arm stands against `<preset>` of the same
    pieces_sha; a whole preset stands against `bare`. rent() judges each comparison alone; odds() judges them together,
    and asks for `sessions`: each session's turns as one run (whole_sessions), with no phase in the key."""
    if rows is None:
        rows = [json.loads(line) for line in USAGE.read_text(encoding="utf-8").splitlines() if line.strip()] if USAGE.is_file() else []
    rows = whole_sessions(rows) if sessions else rows
    groups: dict = {}
    for row in rows:
        key = (row.get("sheet"), row.get("q"), row.get("phase") or row.get("turn"), row.get("model"), bool(row.get("implements")),
               bool(row.get("transcript_seen")), row.get("cli"), (row.get("autocompact_state") or {}).get("effective_window"),
               row.get("effort"), row.get("between"), row.get("gap_s"))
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


def rent(rows: list[dict] | None = None) -> list[str]:
    """Max's rent ledger (PROTOCOL_RENT_LEDGER: "every order billed against evidence"), for pieces: each
    `<preset>~<piece>` arm against `<preset>` on the same sheet, question, phase (or turn of a talk), model, implements,
    CLI version, compaction window, effort, and whether the session had a real transcript (transcript_seen: the 83 rows
    before 2026-11-24 had none, so they stay and never pool with later ones). A piece's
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
    for (sheet, q, phase, model, *_), pairs in rent_sides(rows):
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


START_PARTS = {      # one switch each; the "full" row is the session as this PC starts it. `env:` sets a variable
    "full": [], "no MCP servers": ["--strict-mcp-config"],
    "no user settings": ["--setting-sources", "project,local"], "no hooks": ["--settings", '{"disableAllHooks": true}'],
    "six core tools": ["--tools", "Bash,Read,Edit,Write,Grep,Glob"], "no tools (the floor)": ["--tools", ""],
    "per-machine sections moved": ["--exclude-dynamic-system-prompt-sections"],
    # Settings alone, no tool or skill cut. The listing's budget is a share of the window: 0.01 is the CLI's default,
    # so a preset's 0.03 is three times it. (A "no skills or commands" row stood here: --disable-slash-commands read
    # backwards on CLI 2.1.331, more tokens with it than without.)
    "skill listing budget 0.01 (the default)": ["--settings", '{"skillListingBudgetFraction": 0.01}'],
    "skill listing budget 0.005": ["--settings", '{"skillListingBudgetFraction": 0.005}'],
    "skill listing budget 0.002": ["--settings", '{"skillListingBudgetFraction": 0.002}'],
    "skill descriptions cut at 200 characters": ["--settings", '{"skillListingMaxDescChars": 200}'],
    "slash command budget 6000 characters": ["env:SLASH_COMMAND_TOOL_CHAR_BUDGET=6000"],
    "shell output cut at 10000 characters": ["--settings", '{"bashOutputMaxChars": 10000}']}


def start_session(repo: Path, model: str, extra: list[str]) -> dict:
    """One one-turn headless session in `repo`: its input tokens, its cost, and what it loaded (`loaded`: names)."""
    done = subprocess.run([shutil.which("claude"), "-p", "Reply with the single word OK.", "--model", model,
                           "--output-format", "stream-json", "--verbose", "--max-turns", "1", "--no-session-persistence",
                           *(word for word in extra if not word.startswith("env:"))], cwd=repo, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, **child(), timeout=600,
                          env={**os.environ, **dict(word[4:].split("=", 1) for word in extra if word.startswith("env:"))})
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
            with record.open("a", encoding="utf-8", newline="\n") as rows_file:
                rows_file.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "repo": repo.as_posix(), "model": model,
                                            "q": "startload", "part": part, **got}) + "\n")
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
    paths = own_runs(sorted(transcripts.rglob("*.jsonl")))        # a bench session's own calls are nobody's use of a tool
    made = calls_made(paths)
    norm = lambda name: str(name).split(":")[-1].replace(" ", "_").replace(".", "_").lower()  # noqa: E731
    lines = [f"{len(paths)} transcripts read; loaded at start in {repo.as_posix()} and never called:"]
    for kind in ("tools", "skills", "mcp_servers", "agents"):
        called = {norm(name) for name in made[kind]}
        never = [name for name in loaded.get(kind, []) if not any(norm(name) == c or norm(name) in c for c in called)]
        lines.append(f"  {kind}: {len(never)} of {len(loaded.get(kind, []))}: {', '.join(never) or 'none'}")
    return lines


def ttl(paths: list[Path], write_1h: float = 2.0, write_5m: float = 1.25, read: float | None = None) -> dict:
    """Would a 5-minute prompt cache cost less than the 1-hour one on these transcripts? (CLAUDE_CODE_PROMPT_CACHE_TTL,
    "5m" or "1h"; Claude Code's own help: automatic is 1 hour on a subscription, and 1-hour writes are billed higher.)
    Each API call after a session's first, by its gap since the call before: under 5 minutes both caches hold and
    only the write price differs; past 5 minutes the 5-minute cache is gone, so all it would have read is written
    again. Prices in units of the input price; a read is priced by each call's own model (read_price) unless `read`
    is given. Returns calls, the share of gaps over 5 minutes, and both costs."""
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
            price = read if read is not None else read_price(message.get("model"))
            out["cost_1h"] += wrote * write_1h + kept * price
            out["cost_5m"] += (wrote * write_5m + kept * price) if gap <= 300 else (wrote + kept) * write_5m
    return out


# The hooks that answer from what a tool call was given and what it returned, and so can be asked again about calls
# already made. Each has reply(told, ...): the function its own hook runs.
HINDSIGHT = {"trim.same": "kits/shrink/trim/trim.same/trim_same.py", "trim.pointer": "kits/shrink/trim/trim.pointer/trim_pointer.py",
             "reads.once": "kits/find/reads/reads.once/read_once.py", "breaker.trip": "guards/breaker/breaker.trip/breaker_trip.py",
             "loop.cycle": "guards/loop/loop.cycle/loop_cycle.py",
             # 2026-11-28 savers whose PostToolUse reply needs only the call and its result. Left out, because the
             # replay cannot give them what they need: trim.paths (the session's real cwd; the replay's is a temp
             # folder), tests.syntax (the file on disk after the edit), memory.errors (PostToolUseFailure events),
             # recall.absent and glossary.compile (they act at SessionStart), cache.freeze (needs the repo's files).
             "trim.echo": "kits/shrink/trim/trim.echo/trim_echo.py", "trim.install": "kits/shrink/trim/trim.install/trim_install.py",
             "trim.blob": "kits/shrink/trim/trim.blob/trim_blob.py", "trim.novel": "kits/shrink/trim/trim.novel/trim_novel.py",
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
    An edit is replayed on a copy of the file the transcript recorded, in a temp folder."""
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
        with tempfile.TemporaryDirectory(prefix="hindsight-", ignore_cleanup_errors=True) as tmp:
            uses, base = {}, {"session_id": f"t{number}", "cwd": tmp}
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
                if not done or "toolUseResult" not in event:
                    continue
                use, result = uses[done["tool_use_id"]], event["toolUseResult"]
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
        rows.append({"type": "user", "toolUseResult": result,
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
            and row["breaker.trip"][5] == "1" and row["loop.cycle"][5] == "1" and row["trim.pointer"][0] == "0"
            and row["reads.once"][5] == "0")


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
        git = lambda *a, at=repo: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=at,
                                                 capture_output=True, text=True)
        subprocess.run(["git", "init", "-q", "--bare", str(far)], check=True)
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
    return (helpers and code == 0 and exam_grade("1,234", "1234") and exam_grade("Answer: 1,234.5", "1234.5") and len(lines) == 2 and "| 4/5 right | 1 no key | 0 no answer |" in lines[1]
            and "| 1/1 right |" in resumed and "| 2 tokens |" in resumed and replay_ok
            and "| 0/1 right |" in lated and "| 6 tokens |" in lated and "| 1/1 right |" in good and "| 1/1 right |" in worked and "| 0/1 right |" in unworked
            and asked[:3] == [("one", None, True), ("seven", "s1", True), ("eight", "s1", True)])


def keep(repo: Path, sheet: dict) -> list[str]:
    """Grades kept like code (ticket 19, card 86). A build question's reference solution is the patch
    `<question id>.reference.patch` beside the sheet, so no copy a session works in holds it, and the sheet's text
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
        named = q.get("reference") or f"{q['id']}.reference.patch"
        patches = [(Path(sheet["_dir"]) / name).resolve() for name in ([named] if isinstance(named, str) else named)]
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
        (repo / "a.txt").write_text("old\n", encoding="utf-8")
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


def render_grid(names: list[str], cells: dict[tuple[str, str], str]) -> list[str]:
    lines = ["Row = installed first. Column = installed on top of it. ✓ = both installed, nothing of the "
             "first was dropped or overwritten, a second install changed nothing, and the start's own check "
             "still passes.", "",
             "| first \\ then | " + " | ".join(short(n) for n in names) + " |",
             "|---|" + "---|" * len(names)]
    for first in names:
        row = cells[first, names[0]]
        if row.startswith("first:"):
            lines.append(f"| **{short(first)}** | " + f"cannot go first: {row[6:]} |" + " |" * (len(names) - 1))
            continue
        lines.append(f"| **{short(first)}** | " + " | ".join(
            "✓" if cells[first, t] == "ok" else "✗ " + cells[first, t] for t in names) + " |")
    no_installer = sorted(p.relative_to(G).as_posix() for kind in KINDS
                          for p in (G / kind).glob("*/*") if p.is_dir() and not (p / "install.py").is_file())
    return lines + ["", "No `install.py`, so not in the grid: " + (", ".join(f"`{p}`" for p in no_installer) or "none") + "."]


def render_stacks(results: dict) -> list[str]:
    lines = ["## Stacks proven and measured", "",
             "Read at start = bytes every session in that workspace is made to read before anyone types "
             "(about 4 bytes to a token). Skill lists = what the plugins switched on in that workspace also put "
             "in front of every session: their skill descriptions, counted from the plugins' own files on this PC, "
             "so it moves when a plugin is installed. Hooks = how many run, and the milliseconds they take together, on "
             "every shell command, every edit, and every time a reply ends. Fresh Stop = whether a brand-new "
             "workspace lets a session end. Long output = what a session reads of one shell command that printed "
             f"{len(LONG_OUTPUT.encode()):,} bytes. Per subagent = bytes every subagent is handed when it starts. "
             "Not waited for = async hooks at a reply's end: the session does not wait for them, so they are in no "
             "millisecond figure. Skill lists are exact where a session of that folder left its listing in a transcript, "
             "else modelled from the plugins' own files; a listing runs near 3 characters to a token.", "",
             "| stack | pieces | holds | files | read at start | skill lists | per shell command | per edit | per reply end "
             "| not waited for | fresh Stop | long output | per subagent |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for name, (order, verdict, at, m) in results.items():
        if verdict != "ok":
            lines.append(f"| **{name}** | {' + '.join(short(p) for p in order)} | ✗ {verdict} at {short(at)} | | | | | | | | | | |")
            continue
        cell = lambda r: f"{r[0]} hooks, {r[2]:.0f} ms"
        lines.append(f"| **{name}** | {' + '.join(short(p) for p in order)} | ✓ | {m['files']} | "
                     f"{m['start'][1]:,} bytes (~{m['start'][1] // 4:,} tokens) | "
                     f"{m['listed'][0]} plugins, ~{m['listed'][1] // 3:,} tokens ({m['listed'][2]}) | {cell(m['bash'])} | {cell(m['edit'])} | "
                     f"{cell(m['stop'])} | {m['stop'][4]} async | {'✗ blocked' if m['stop'][3] else '✓ ends'} | "
                     f"{m.get('long', 0):,} bytes | {m.get('sub', 0):,} bytes |")
    return lines


def saved_grid() -> dict[tuple[str, str], str]:
    """The grid of the last full run, read back from STACKS.md. The full run takes many minutes; with this the
    map is rewritten in under a second (--map), so it never waits for a full run to be true again."""
    text = OUT.read_text(encoding="utf-8") if OUT.is_file() else ""
    table = [line for line in text[max(text.find("## Every pair"), 0):].splitlines() if line.startswith("| ")]
    if len(table) < 2:
        return {}
    full, cells = {short(piece): piece for piece in pieces()}, {}
    then = [cell.strip() for cell in table[0].strip().strip("|").split("|")][1:]
    for line in table[1:]:
        parts = [cell.strip() for cell in line.strip().strip("|").split("|")]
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


def harsh() -> tuple[int, list[str]]:
    """Every hard test that needs no session: the hostile transcripts, every hook file fired on bad stdin and from a
    worktree (hooks_selftest), then hostile() on each stack in HARD."""
    runs, found = fixtures()
    files = hook_files()
    runs, found = runs + len(files) * 6, found + ["hooks: " + fault for fault in hooks_selftest(files)]
    for name in HARD:
        more, faults = hostile(name)
        runs, found = runs + more, found + [fault if name == "max" else f"{name} stack, {fault}" for fault in faults]
    return runs, found


def hostile(name: str = "max") -> tuple[int, list[str]]:
    """Feed every hook of a max workspace (or of stack `name`) input no hook should meet, then damage the workspace and run
    them all again. A hook that crashes exits 1, which Claude Code reads as "no opinion": the guard is off
    and nobody is told, or a session burns its turns working out what broke. So a hook must exit 0 or 2,
    print no traceback, say why when it refuses, and not start refusing because a file it reads is missing
    or broken. Returns (runs, findings)."""
    runs, found = 0, []
    with tempfile.TemporaryDirectory(prefix="bench-", ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "hostile"
        for args in ([str(G / "starts/project/project.base/new_project.py"), str(repo), "--purpose", "bench",
                      "--name", "benchpkg", "--no-graph"], [str(G / "applyGHM.py"), str(repo), name]):
            if subprocess.run([sys.executable, "-B", *args], capture_output=True).returncode:
                return 0, ["the hostile workspace could not be made: " + Path(args[0]).name + " failed, so no hook was tested"]
        subprocess.run(["git", "add", "."], cwd=repo, capture_output=True)
        subprocess.run(["git", "-c", "user.name=bench", "-c", "user.email=bench@bench", "commit", "-qm", "bench"],
                       cwd=repo, capture_output=True)
        base = {"session_id": "bench", "cwd": repo.as_posix(), "source": "startup", "stop_hook_active": False, "prompt": "go on"}
        inputs = {"Write": {"file_path": str(repo / "src/benchpkg/extra_part.py"), "content": "def extra_part():\n    return 1\n"},
                  "Edit": {"file_path": str(repo / "README.md"), "old_string": "a", "new_string": "b"},
                  "Bash": {"command": "git status"}, "Read": {"file_path": str(repo / "README.md")}}
        odd = {"file_path": str(repo / "src" / "a b" / "ç ü.py"), "content": "x = '" + "é" * 300_000 + "'\n",
               "command": 'echo "unbalanced', "old_string": "a", "new_string": "é" * 50_000}
        env = dict(os.environ, CLAUDE_PROJECT_DIR=repo.as_posix(), GHM_HANDOFF_WAIT="1")      # the idle timer waits 1 s, not 50 min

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
        for gone in ("checks.txt", "memory-types.txt", "twins-allowed.txt", "allowed-new.txt", "do-not-edit.txt"):
            (repo / "config" / gone).unlink(missing_ok=True)
        sweep("config files gone", True)
        (repo / "graphify-out").mkdir(exist_ok=True)
        (repo / "graphify-out" / "graph.json").write_text("{ broken", encoding="utf-8")
        sweep("graph broken", True)
        shutil.move(str(repo / ".git"), str(repo / ".git_off"))
        sweep("not a git repo", True)
    return runs, found


def fixtures() -> tuple[int, list[str]]:
    """Hostile transcripts for the two pieces that read one, packet.state and cache.handoff, through their installed
    hooks: a prompt with CRLF, a lone surrogate, a hook's feedback row, a compaction summary, a skill body, a prompt
    typed while the session worked, a cwd in a subfolder, a handoff folder that cannot be made, a folder outside git,
    and a handoff folder shared with a vault (VAULT.md beside a dated note). A hook must not crash on any of them; the
    packet's task must be what the owner typed, never a hook's order, a summary or a skill; a note must be written
    when the hook says it started one; nothing is written under the subfolder. GHM_BENCH_BIG=1 adds a 345 MB
    transcript, where one Stop must take under 5 seconds. Returns (hook runs, findings)."""
    runs, found = 0, []
    typed = "Build the rsi column"
    user = lambda text, **more: json.dumps({"type": "user", "uuid": "u" + str(len(text)), "timestamp": "2026-01-01T00:00:00Z",  # noqa: E731
                                            "message": {"role": "user", "content": text}, **more}) + "\n"
    said = json.dumps({"type": "assistant", "uuid": "a1", "timestamp": "2026-01-01T00:00:05Z", "message": {
        "id": "m1", "usage": {"cache_read_input_tokens": 900000, "input_tokens": 5}, "content": [{"type": "text", "text": "said a1"}]}}) + "\n"
    first = user(typed) + said
    cases = {       # name: (transcript, a text the packet must hold, a text it must not hold)
        "a CRLF prompt": (user(typed + "\r\nand test it") + said, typed, "Traceback"),
        "a lone surrogate": (user(typed + " \ud83d now") + said, typed, "Traceback"),
        "a hook's feedback row": (first + user("Stop hook feedback:\n[command hook 1]: cache.handoff: finish the handoff", isMeta=True),
                                  typed, "Stop hook feedback"),
        "a compaction summary": (first + user("This session is being continued from a previous conversation that ran out of context.",
                                              isCompactSummary=True), typed, "This session is being continued"),
        "a skill body": (first + json.dumps({"type": "user", "isMeta": True, "message": {"content": [
            {"type": "text", "text": "Base directory for this skill: /x\n# skill body"}]}}) + "\n", typed, "Base directory for this skill"),
        "a prompt typed while it worked": (first + json.dumps({"type": "attachment", "attachment": {
            "type": "queued_command", "prompt": "no, make it ema instead"}}) + "\n", "make it ema instead", "Traceback"),
    }
    with tempfile.TemporaryDirectory(prefix="bench-", ignore_cleanup_errors=True) as tmp:
        repo, log = Path(tmp) / "repo", Path(tmp) / "session.jsonl"
        repo.mkdir()
        for piece in ("kits/remember/packet/packet.state", "kits/limit/cache/cache.handoff"):
            if install(piece, repo) != "ok":
                return 0, [f"fixtures: {short(piece)} did not install, so no transcript was tried"]
        (repo / "README.md").write_text("bench\n", encoding="utf-8")
        (repo / "sub").mkdir()
        subprocess.run(["git", "add", "."], cwd=repo, capture_output=True)
        subprocess.run(["git", "-c", "user.name=bench", "-c", "user.email=bench@bench", "commit", "-qm", "bench"], cwd=repo, capture_output=True)
        settings = json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8"))

        def fire_all(event: str, cwd: Path, name: str, extra: dict | None = None, root: Path = repo, **told) -> str:
            nonlocal runs
            texts = []
            for group in settings.get("hooks", {}).get(event, []):
                for hook in group.get("hooks", []):
                    if hook.get("async"):                # the timer: it waits, and is not what reads a hostile transcript first
                        continue
                    payload = json.dumps({"hook_event_name": event, "session_id": "fixture1-0000", "cwd": str(cwd),
                                          "transcript_path": str(log), "stop_hook_active": False, **told})
                    env = {**os.environ, "CLAUDE_PROJECT_DIR": root.as_posix(), "GHM_HANDOFF_WAIT": "1", "GHM_HANDOFF_SIZE": "1000",
                           "GHM_HANDOFF_FLOOR": "100", **(extra or {})}
                    if "GHM_HANDOFF_DIR" not in (extra or {}):
                        env.pop("GHM_HANDOFF_DIR", None)
                    script = hook["command"].split("/")[-1].strip('"')
                    began = time.perf_counter()
                    try:
                        done = subprocess.run(shlex.split(hook["command"].replace("$CLAUDE_PROJECT_DIR", root.as_posix())), input=payload,
                                              capture_output=True, text=True, cwd=cwd, env=env, encoding="utf-8", errors="replace", timeout=300)
                        code, text = done.returncode, done.stdout + done.stderr
                    except (OSError, subprocess.TimeoutExpired) as error:
                        code, text = type(error).__name__, ""
                    runs += 1
                    if code not in (0, 2) or "Traceback" in text:
                        found.append(f"fixtures: `{script}` on {event}, {name}: " + (f"exit {code}" if code not in (0, 2) else "traceback"))
                    if name == "a 345 MB transcript" and time.perf_counter() - began > 5:
                        found.append(f"fixtures: `{script}` on {event}, {name}: {time.perf_counter() - began:.1f} s")
                    texts.append(text)
            return "\n".join(texts)

        def notes() -> list[Path]:
            return [p for p in repo.rglob("*.md") if ".git" not in p.parts and ".claude" not in p.parts and p.name != "README.md"]

        packet = repo / ".git" / "ghm-packet.md"
        for name, (text, want, never) in cases.items():
            log.write_text(text, encoding="utf-8")
            for old in notes():
                old.unlink()
            spoke = fire_all("Stop", repo, name)
            got = packet.read_text(encoding="utf-8", errors="replace") if packet.is_file() else ""
            if want not in got:
                found.append(f"fixtures: packet.state, {name}: the packet does not hold what was typed ({want!r})")
            if never in got:
                found.append(f"fixtures: packet.state, {name}: the packet holds {never!r} as if it were typed")
            started = re.search(r"code has started at (.+?), before anything else", spoke)   # idle_handoff.py's start line;
            if started and not Path(started.group(1)).is_file():   # "not finished: the note is not there" is no start claim
                found.append(f"fixtures: cache.handoff, {name}: it said it started a note and none was written")
        log.write_text(first, encoding="utf-8")
        for old in notes():
            old.unlink()
        fire_all("Stop", repo / "sub", "cwd in a subfolder")
        if any((repo / "sub").iterdir()):
            found.append("fixtures: cwd in a subfolder: a note or folder was made under the subfolder, not the repo")
        blocked = Path(tmp) / "a-file"
        blocked.write_text("x", encoding="utf-8")
        fire_all("Stop", repo, "a handoff folder that cannot be made", {"GHM_HANDOFF_DIR": str(blocked / "handoffs")})
        vault = Path(tmp) / "vault"
        vault.mkdir()
        (vault / "VAULT.md").write_text("# the vault's own page\n", encoding="utf-8")
        (vault / "2026-11-23_1010_abcd1234_handoff.md").write_text("---\nrepo: elsewhere\n---\n# another repo's note\n", encoding="utf-8")
        fire_all("Stop", repo, "a shared vault", {"GHM_HANDOFF_DIR": str(vault)})
        told = fire_all("SessionStart", repo, "a shared vault", {"GHM_HANDOFF_DIR": str(vault)}, source="clear")
        if re.search(r"VAULT\.md", told):
            found.append("fixtures: a shared vault: the session is sent to VAULT.md as if it were the handoff note")
        bare = Path(tmp) / "no-git"
        bare.mkdir()
        fire_all("Stop", bare, "a folder outside git", root=repo)
        fire_all("SessionStart", bare, "a folder outside git", root=repo, source="startup")
        if os.environ.get("GHM_BENCH_BIG"):
            with log.open("w", encoding="utf-8") as big:
                row = user("x" * 3000) + said
                for _ in range(345_000_000 // len(row)):
                    big.write(row)
            fire_all("Stop", repo, "a 345 MB transcript")
    return runs, found


def hook_files() -> list[Path]:
    """Every file under loadout/ that an install.py copies in and wires as a hook: it reads its event from stdin."""
    return sorted(path for path in G.rglob("*.py") if path.name != "install.py" and "__pycache__" not in path.parts
                  and re.search(r"json\.loads?\(sys\.stdin", path.read_text(encoding="utf-8", errors="replace")))


def hooks_selftest(only: list[Path] | None = None) -> list[str]:
    """Fire every hook file as it lies in loadout/, with empty stdin, text that is not JSON, JSON that is not an object,
    and an event whose cwd is a git worktree. A hook that crashes exits 1, which Claude Code reads as no opinion: the
    guard is then off and nobody is told. So each must exit 0 or 2 and print no traceback. Returns the faults."""
    from concurrent.futures import ThreadPoolExecutor

    with tempfile.TemporaryDirectory(prefix="bench-", ignore_cleanup_errors=True) as tmp:
        repo, work = Path(tmp) / "repo", Path(tmp) / "repo" / WORK
        repo.mkdir()
        (repo / "README.md").write_text("bench\n", encoding="utf-8")
        for args in (["init", "-q"], ["add", "."], ["-c", "user.name=bench", "-c", "user.email=bench@bench", "commit", "-qm", "bench"],
                     ["worktree", "add", "-q", WORK, "-b", "bench-worktree"]):
            subprocess.run(["git", *args], cwd=repo, capture_output=True)
        event = lambda kind: json.dumps({"hook_event_name": kind, "session_id": "bench", "cwd": str(work), "source": "startup",  # noqa: E731
                                         "stop_hook_active": False, "prompt": "go on", "tool_name": "Bash",
                                         "tool_input": {"command": "git status"}, "tool_response": {"stdout": "ok"}})
        inputs = {"empty stdin": "", "not JSON": "not json {", "not an object": "[1, 2]", "a worktree, PreToolUse": event("PreToolUse"),
                  "a worktree, Stop": event("Stop"), "a worktree, SessionStart": event("SessionStart")}
        env = {**os.environ, "CLAUDE_PROJECT_DIR": repo.as_posix(), "GHM_HANDOFF_WAIT": "1", "GHM_SUBAGENT": "1"}

        def one(job: tuple[Path, str]) -> str:
            path, name = job
            try:
                done = subprocess.run([sys.executable, "-S", "-B", str(path)], input=inputs[name], capture_output=True, text=True,
                                      cwd=work if "worktree" in name else repo, env=env, encoding="utf-8", errors="replace", timeout=120)
                code, said = done.returncode, done.stderr
            except (OSError, subprocess.TimeoutExpired) as error:
                code, said = type(error).__name__, ""
            wrong = f"exit {code}" if code not in (0, 2) else "traceback" if "Traceback" in said else ""
            return f"`{path.relative_to(G).as_posix()}` on {name}: {wrong}" if wrong else ""

        with ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 4)) as pool:
            return [fault for fault in pool.map(one, [(path, name) for path in only or hook_files() for name in inputs]) if fault]


# What a tiny session must show for a piece to count as working, beyond its hooks having started: (the prompt, a
# pattern the stream must hold). A piece not named here is asked FIRES_ASK and judged on its hooks alone.
FIRES_ASK = ("Do these three things in order, each exactly once, then reply done: run the shell command `echo fires-probe` "
             "with the Bash tool; read README.md with the Read tool; write the word note to fires_probe.txt with the Write tool.")
FIRES = {
    "kits/shrink/trim/trim.pointer": [
        ("above the cap", "Run this shell command exactly once with the Bash tool, then reply done: "
         "python -c \"print('a line of build output that goes on\\n' * 4000)\"", r"\[trim\.pointer"),
        ("a failing command", "Run this shell command exactly once with the Bash tool, then reply done: "
         "python -c \"import sys; print('a line of test output that goes on\\n' * 4000); sys.exit(1)\"", r"\[trim\.pointer",
         # a command that exits non-zero passes PostToolUseFailure, never PostToolUse (seen live, 2.1.331)
         {"SessionStart", "UserPromptSubmit", "PreToolUse", "PostToolUseFailure", "Stop"})],
}
FIRES_REACH = {"SessionStart", "UserPromptSubmit", "PreToolUse", "PostToolUse", "Stop"}     # what a small session passes through


def reachable(hook: dict, event: str, tools: set) -> bool:
    """Whether a tiny fresh session can start this hook group: a SessionStart matcher that is not 'startup' (clear,
    compact, resume) and a tool matcher no tool of the session matches are never reached by it."""
    matcher = str(hook.get("matcher") or "")
    if not matcher or matcher == "*":
        return True
    try:
        if event == "SessionStart":
            return bool(re.fullmatch(matcher, "startup"))
        if event in ("PreToolUse", "PostToolUse", "PostToolUseFailure"):
            return any(re.fullmatch(matcher, tool) for tool in tools)
    except re.error:
        return True
    return True


def fires(model: str = "haiku", only: list[str] | None = None, ask=None) -> list[str]:
    """One tiny headless session per piece that wires a hook, in a throwaway workspace holding that piece (and what
    it refuses to go without): did each of its hooks start (the CLI's own hook_started events), did none crash, and
    does the stream hold the piece's marker (FIRES)? A selftest passes on what its author thought of; this is the one
    live command that showed each of 17 defects. About a cent a piece. Returns one line a piece."""
    lines = []
    for piece in only or APPLY.installable():
        with tempfile.TemporaryDirectory(prefix=EXAM_TAG, ignore_cleanup_errors=True) as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            (repo / "README.md").write_text("A throwaway workspace of the bench.\n", encoding="utf-8")
            verdict, base = install(piece, repo), set()
            for _ in range(4):                    # what it refuses to go without, first
                if not verdict.startswith("needs-"):
                    break
                install(APPLY.piece_named(verdict[6:]), repo)
                base = entries(repo)
                verdict = install(piece, repo)
            if verdict != "ok":
                lines.append(f"NOT INSTALLED  {piece}: {verdict}")
                continue
            own = [json.loads(entry.split(":", 2)[2]) | {"event": entry.split(":", 2)[1]} for entry in entries(repo) - base
                   if entry.startswith("hook:")]
            if not own:
                continue
            subprocess.run(["git", "add", "."], cwd=repo, capture_output=True)
            subprocess.run(["git", "-c", "user.name=bench", "-c", "user.email=bench@bench", "commit", "-qm", "bench"], cwd=repo, capture_output=True)
            faults, cost = [], 0.0
            for label, prompt, mark, *more in FIRES.get(piece) or [("", FIRES_ASK, "")]:
                reach = more[0] if more else FIRES_REACH
                if ask:
                    text, spent = ask(repo, prompt)
                else:
                    done = subprocess.run(
                        [shutil.which("claude") or "claude", "-p", prompt, "--model", model, "--setting-sources", "project,local",
                         "--allowedTools", "Bash", "Read", "Write", "--output-format", "stream-json", "--verbose", "--include-hook-events",
                         "--max-turns", "8", "--strict-mcp-config"], cwd=repo, env=exam_home({"GHM_HANDOFF_WAIT": "1"}), timeout=900,
                        stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace")
                    text = done.stdout
                    spent = next((float(e.get("total_cost_usd") or 0) for e in reversed(stream_events(text)) if e.get("type") == "result"), 0.0)
                cost += spent
                events = [e for e in stream_events(text) if e.get("type") == "system" and str(e.get("subtype")).startswith("hook_")]
                started = [e.get("hook_event") for e in events if e.get("subtype") == "hook_started"]
                tools = {part.get("name") for e in stream_events(text) if e.get("type") == "assistant"
                         for part in (e.get("message") or {}).get("content") or [] if isinstance(part, dict) and part.get("type") == "tool_use"}
                for event in sorted({hook["event"] for hook in own}):
                    wired = sum(len(hook.get("hooks") or []) for hook in own if hook["event"] == event and reachable(hook, event, tools))
                    if event in reach and wired and not started.count(event):
                        faults.append(f"{label + ': ' if label else ''}no {event} hook started ({wired} wired)")
                faults += [f"{label + ': ' if label else ''}a {e.get('hook_event')} hook exited {e.get('exit_code')}: "
                           f"{str(e.get('stderr') or e.get('output') or '').strip()[:120]}"
                           for e in events if e.get("subtype") == "hook_response" and e.get("exit_code") not in (0, 2, None)]
                if mark and not re.search(mark, text):
                    faults.append(f"{label}: the stream never holds {mark}")
            reached = sorted({hook["event"] for hook in own} & FIRES_REACH)
            unreached = sorted({hook["event"] for hook in own} - FIRES_REACH)
            lines.append(f"{'FAILED' if faults else 'fired '}  {piece}: {', '.join(reached) or 'no event a small session reaches'}"
                         + (f" (not reached: {', '.join(unreached)})" if unreached else "") + f"  ${cost:.3f}"
                         + "".join(f"\n        {fault}" for fault in faults))
    return lines


def listing(repo: Path, transcripts: Path | None = None) -> dict | None:
    """The skill listing the CLI really put in front of the newest session in `repo`: the last skill_listing attachment
    of that folder's newest transcript (read under ~/.claude/projects, by the folder name the CLI gives the repo's
    path). {chars, skills, content, transcript}, or None when no session of this repo has one. A listing with
    isInitial false is only what was added since (a plugin switched on mid-session, seen 2026-11-27: 37 skills after
    an initial 44), so the listing in force is the last initial one plus every addition after it."""
    folder = (transcripts or Path.home() / ".claude" / "projects") / re.sub(r"[^A-Za-z0-9]", "-", str(repo.resolve()))
    for path in sorted(folder.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True) if folder.is_dir() else []:
        found: list[dict] = []
        with path.open(encoding="utf-8", errors="replace") as lines:
            for line in lines:
                if '"skill_listing"' in line:
                    try:
                        given = json.loads(line).get("attachment") or {}
                    except ValueError:
                        continue
                    if given.get("type") == "skill_listing" and given.get("content"):
                        found = (found if given.get("isInitial") is False else []) + [given]
        if found:
            content = "\n".join(part["content"].rstrip("\n") for part in found)
            return {"chars": len(content), "skills": sum(int(p.get("skillCount") or len(p.get("names") or [])) for p in found),
                    "content": content, "transcript": path}
    return None


def listing_rows(repo: Path, transcripts: Path | None = None, details=None) -> list[str]:
    """--listing: the real skill listing of `repo` by where each skill comes from (a plugin, or the skills that belong
    to no plugin): how many, their characters and share of the listing, what the CLI itself projects that plugin puts
    in every session (`claude plugin details <name>`: its always-on tokens), and how often any transcript on this PC
    invoked one of its skills. A source that is large and never invoked is a lead, not a ruling: cutting a plugin or
    a skill is the owner's. Reads only."""
    got = listing(repo, transcripts)
    if not got:
        return [f"no session of {repo.as_posix()} has a skill listing in its transcripts: start one there first"]
    rows: dict[str, list] = {}
    for entry in re.split(r"\n(?=- )", got["content"]):
        hit = re.match(r"- ([^\s:]+(?::[^\s:]+)?)(?: \(([^)]*)\))?: ?", entry)
        name = hit.group(1) if hit else entry[2:40]
        source = name.split(":")[0] if ":" in name else "(no plugin" + (": " + hit.group(2) if hit and hit.group(2) else "") + ")"
        row = rows.setdefault(source, [0, 0, []])
        row[0], row[1] = row[0] + 1, row[1] + len(entry) + 1
        row[2].append(name.split(":")[-1])
    made = calls_made(own_runs(sorted((transcripts or Path.home() / ".claude" / "projects").rglob("*.jsonl"))))["skills"]

    def projected(source: str) -> str:
        if source.startswith("("):
            return ""
        if details:
            return str(details(source))
        try:
            text = subprocess.run([shutil.which("claude") or "claude", "plugin", "details", source], capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=60, stdin=subprocess.DEVNULL).stdout
        except (OSError, subprocess.TimeoutExpired):
            return ""
        hit = re.search(r"always[- ]on[^\n\d]*([\d,.]+\s*k?)\s*tok", text, re.I) or re.search(r"([\d,.]+\s*k?)\s*tokens?[^\n]*always", text, re.I)
        return hit.group(1).strip() if hit else ""

    total = sum(row[1] for row in rows.values())
    lines = [f"{got['skills']} skills, {got['chars']:,} characters (about {got['chars'] // 3:,} tokens: a listing runs near 3 characters "
             f"to a token, not 4), read from {got['transcript'].name}", "",
             "| source | skills | chars | share | CLI-projected always-on tokens | times invoked |", "|---|---|---|---|---|---|"]
    for source, (count, chars, names) in sorted(rows.items(), key=lambda kv: -kv[1][1]):
        lines.append(f"| {source} | {count} | {chars:,} | {chars / max(total, 1):.1%} | {projected(source)} | "
                     f"{sum(made.get(name, 0) for name in set(names))} |")
    return lines


def read_price(model: str) -> float:
    """What a cache read costs, in units of the model's input price (platform pricing page, read 2026-11-24): 0.025 on
    fable and mythos, 0.05 on opus and sonnet, 0.1 on everything else. One price for all (0.1) overstated a 5-minute
    cache's loss on the models the owner uses."""
    name = str(model).lower()
    return 0.025 if "fable" in name or "mythos" in name else 0.05 if "opus" in name or "sonnet" in name else 0.1


def more_selftest() -> bool:
    """The listing table, the read prices, the async hook cell and --fires on made-up input: no session, no tokens."""
    content = "- alpha:one: Does one thing.\n- alpha:two: Does two.\n- solo (user): A skill of no plugin.\n  second line"
    with tempfile.TemporaryDirectory(prefix="bench-", ignore_cleanup_errors=True) as tmp:
        repo, logs = Path(tmp) / "repo", Path(tmp) / "projects"
        folder = logs / re.sub(r"[^A-Za-z0-9]", "-", str(repo.resolve()))
        (repo / ".claude").mkdir(parents=True)
        folder.mkdir(parents=True)
        use = json.dumps({"message": {"content": [{"type": "tool_use", "name": "Skill", "input": {"skill": "alpha:two"}}]}})
        old = json.dumps({"attachment": {"type": "skill_listing", "content": "- gone: An old listing.", "skillCount": 1, "isInitial": True}})
        first, added = content.split("\n- solo")
        (folder / "s.jsonl").write_text(old + "\n" + json.dumps({"attachment": {"type": "skill_listing", "content": first, "skillCount": 2, "isInitial": True}})
                                        + "\n" + json.dumps({"attachment": {"type": "skill_listing", "content": "- solo" + added, "skillCount": 1, "isInitial": False}})
                                        + "\n" + use + "\n", encoding="utf-8")
        table = listing_rows(repo, logs, details=lambda name: "1.2k")
        exact = skill_lists(repo, logs)
        (repo / ".claude/settings.json").write_text(json.dumps({"hooks": {"Stop": [{"hooks": [
            {"type": "command", "command": f'"{sys.executable}" -c "print(1)"'},
            {"type": "command", "command": f'"{sys.executable}" -c "import time; time.sleep(30)"', "async": True}]}]}}), encoding="utf-8")
        timed = run_hooks(repo, "Stop")
        stream = (json.dumps({"type": "system", "subtype": "hook_started", "hook_event": "Stop"}) + "\n"
                  + json.dumps({"type": "system", "subtype": "hook_response", "hook_event": "Stop", "exit_code": 1, "stderr": "boom"}))
        fired = fires(only=["kits/remember/packet/packet.state"], ask=lambda repo, prompt: (stream, 0.0))
    return (any(line.startswith("| alpha | 2 |") and "| 1.2k | 1 |" in line for line in table) and any(line.startswith("| (no plugin: user) | 1 |") for line in table)
            and exact[1] == len(content) and exact[2] == "the session's own listing" and skill_lists(Path(tmp) / "none", logs)[2] == "modelled"
            and timed[0] == 1 and timed[4] == 1 and timed[2] < 20000
            and read_price("claude-fable-5-2") == 0.025 and read_price("claude-opus-5-5") == 0.05 and read_price("claude-haiku-5-5") == 0.1
            and len(fired) == 1 and fired[0].startswith("FAILED") and "no SessionStart hook started" in fired[0]
            and "a Stop hook exited 1: boom" in fired[0] and "no Stop hook started" not in fired[0])


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--hostile", action="store_true", help="only feed every hook hostile input and a damaged workspace")
    ap.add_argument("--stack", nargs="+", metavar="PIECE", help="install these pieces in order and report")
    ap.add_argument("--stacks", action="store_true", help="only the named stacks; keep the grid already in STACKS.md")
    ap.add_argument("--selftests", action="store_true", help="only run every piece's --selftest (GithubMaster's own gate)")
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
    ap.add_argument("--plan-stop", type=float, default=0.7, metavar="SHARE", help="with --exam: start no arm once the "
                    "plan's own window (seven-day or five-hour, read from the newest usage row) is at this share or over, "
                    "or the newest row hit the usage limit; default 0.7, so 30%% is left for the owner; 1.01 never stops")
    ap.add_argument("--arm", action="append", metavar="PRESET", help="with --exam: sit it once per arm, `bare` (no "
                    "preset), a preset's name, or `<preset>~<piece>` (the preset without that piece), hooks on; each "
                    "question's measures go to usage.txt. Costs tokens")
    ap.add_argument("--no-preflight", action="store_true", help="with --exam --arm: skip running each arm's commit "
                    "gate on its copy before the first session (the exam refuses to start when it fails)")
    ap.add_argument("--refs", metavar="SHEET", nargs="+", help="grades kept like code: each build question's grade must "
                    "fail on the repo as committed and pass with its reference solution (reference/<id>.patch beside "
                    "the sheet). No session, no tokens")
    ap.add_argument("--armer", action="store_true", help="armed and starved: each saver's hook is handed a planted waste of "
                    "the kind it claims to fix and a quiet case; it must act on the first and not on the second. No tokens")
    ap.add_argument("--startgate", nargs="*", metavar="PRESET", help="what each preset's own files put in front of every session, "
                    "in bytes, against the budget its json names (`start_bytes`); every preset when none is named. No tokens")
    ap.add_argument("--paired", nargs=2, metavar=("ARM", "OTHER"), help="did ARM answer better than OTHER on the same frozen "
                    "questions, or is it a tie: WIN, LOSS or TIE by an exact sign test over the questions that parted them "
                    "(usage.txt rows; --model narrows it)")
    ap.add_argument("--odds", action="store_true", help="how likely each saving in usage.txt is to be chance: every question a "
                    "piece was tried on together, by exact relabelling, with the calls held to one wrong in ten. No session, no tokens")
    ap.add_argument("--rent", action="store_true", help="what each piece of a preset bought: its leave-one-out arms "
                    "in usage.txt against the whole preset, per question. Reads only")
    ap.add_argument("--ttl", type=int, metavar="N", help="on the newest N transcripts: would a 5-minute prompt cache "
                    "(CLAUDE_CODE_PROMPT_CACHE_TTL=5m) cost less than the 1-hour one? Reads only")
    ap.add_argument("--hindsight", type=int, nargs="?", const=0, metavar="N", help="what the hooks in HINDSIGHT would have "
                    "done on the newest N transcripts on this PC (all of them without N): outputs replaced, bytes kept out, calls refused. No session, no tokens")
    ap.add_argument("--unused", metavar="REPO", help="what a session in REPO loads at start that no transcript on "
                    "this PC ever called: candidates to cut. One one-turn session, then reads only")
    ap.add_argument("--startload", metavar="REPO", help="what a session in REPO carries before anyone types, by "
                    "part (skills, MCP, user settings, hooks, tools, per-machine sections); rows to usage.txt. Costs tokens")
    ap.add_argument("--rounds", type=int, metavar="N", help="with --exam and --arm: sit every arm once per round, N rounds, "
                    "each round in its own random order, a few arms side by side; rows carry exp, round, pos and seed")
    ap.add_argument("--seed", type=int, default=0, help="with --rounds: the seed of the orders (the same seed, the same orders); "
                    "with a sheet of `plant = true` questions: the memory_plant seed (default: the sheet's first)")
    ap.add_argument("--budget", type=float, metavar="USD", help="with --rounds or --meter-arm: start no new round once this much is spent (list)")
    ap.add_argument("--max-budget-usd", type=float, metavar="USD", help="with --exam: the most one session may spend (the CLI's own stop)")
    ap.add_argument("--effort", help="with --exam: passed to every session as --effort, and kept in its rows")
    ap.add_argument("--between", action="append", choices=BETWEEN, help="with --exam: sit every talk question (one with `tell`) "
                    "with this between telling and asking, whatever the sheet says; may be given more than once")
    ap.add_argument("--gap", type=float, metavar="SECONDS", help="with --exam: leave every talk idle this long before it is cut and asked")
    ap.add_argument("--fill", type=int, metavar="TOKENS", help="with --exam: grow every talk by about this many tokens of filler first")
    ap.add_argument("--idle", action="store_true", help="with --exam: the cold return in 7 minutes. Every talk question four ways "
                    "(stay, /compact, a session-written note then /clear, a by-code note then /clear) on a 5-minute cache, "
                    "400 s idle, about 100,000 tokens (--gap, --fill, --between change them). Costs tokens")
    ap.add_argument("--meter-arm", metavar="ARM", help="with --exam: sit ARM again and again until the plan meter has moved "
                    "--until points (plan_meter.py; a quiet account only). Costs plan usage: the owner's to start")
    ap.add_argument("--until", type=float, default=1.0, metavar="POINTS", help="with --meter-arm: how far the meter must move")
    ap.add_argument("--kept", nargs="+", metavar="FILE", help="a truth.json, then notes or transcripts: which planted answers "
                    "each note (or a transcript's compaction summaries) holds at all. Reads only")
    ap.add_argument("--listing", metavar="REPO", help="the real skill listing of REPO's newest session, by plugin: "
                    "characters, share, the CLI's own projection, times invoked. Reads only")
    ap.add_argument("--fires", nargs="*", metavar="PIECE", help="one tiny session per piece that wires a hook (or the "
                    "pieces named): did its hooks start, did none crash, is its marker there. About a cent a piece")
    ap.add_argument("--compare", nargs=2, metavar=("ARM", "ARM"), help="pair_verdict.py: two arms paired by exp and round, with a stopping rule")
    for flag, tool, what in SIDE:
        ap.add_argument(flag, nargs=argparse.REMAINDER, metavar="ARGS", help=f"{tool}.py with ARGS: {what}")
    ap.add_argument("--meter", metavar="REPO", help="the hook meter: every hook REPO has, timed on its own in a "
                    "throwaway worktree of it; prints a table, writes nothing")
    a = ap.parse_args()
    if a.meter:
        lines = meter(Path(a.meter))
        print("\n".join(lines))
        return 1 if lines[0].startswith("REFUSED") else 0
    if a.refs:
        faults = []
        for name in a.refs:
            path = Path(name).resolve()
            if not path.is_file():
                print(f"REFUSED: not a file: {path}")
                return 2
            found = refs(G.parent, sheet_of(path, path.read_text(encoding="utf-8")))
            faults += [f"{path.name}: {fault}" for fault in found]
            print(f"{path.name}: " + ("the grade fails as committed and passes with its reference" if not found else f"{len(found)} faults"))
        print("\n".join(faults))
        return 1 if faults else 0
    if a.startgate is not None:
        lines, faults = startgate(a.startgate or None)
        print("\n".join(lines + faults))
        return 1 if faults else 0
    if a.paired:
        named = any(arg == "--model" or arg.startswith("--model=") for arg in sys.argv)      # --model has a default for --exam
        lines = paired(*a.paired, model=a.model if named else "")
        print("\n".join(lines))
        return 0 if lines[0][:3] in ("WIN", "TIE", "LOS") else 1
    if a.armer:
        lines = armer()
        print("\n".join(lines))
        return 1 if any("ARMED" not in line for line in lines[:-1]) else 0
    for flag, tool, _ in SIDE:
        if getattr(a, flag[2:]) is not None:
            return side_run(tool, getattr(a, flag[2:]))
    if a.compare:
        return side_run("pair_verdict", a.compare)
    if a.kept:
        truth = truth_table(a.kept[0])
        for name in a.kept[1:]:
            held = truth_kept(truth, summaries(Path(name)))
            print(f"{sum(held.values())} of {len(held)} planted answers are in {name}; not in it: "
                  + (", ".join(k for k, there in held.items() if not there) or "none"))
        return 0
    if a.listing:
        print("\n".join(listing_rows(Path(a.listing).resolve())))
        return 0
    if a.fires is not None:
        unknown = [p for p in a.fires if p not in APPLY.installable()]
        if unknown:
            print("REFUSED: not a piece: " + ", ".join(unknown), file=sys.stderr)
            return 1
        lines = fires(a.model, a.fires or None)
        print("\n".join(lines + [f"FIRES {'FAILED' if any(not l.startswith('fired') for l in lines) else 'OK'} ({len(lines)} pieces with hooks)"]))
        return 1 if any(not line.startswith("fired") for line in lines) else 0
    if a.rent:
        print("\n".join(rent()))
        return 0
    if a.ttl:
        paths = sorted(own_runs(list((Path.home() / ".claude" / "projects").rglob("*.jsonl"))), key=lambda p: p.stat().st_mtime)[-a.ttl:]
        got = ttl(paths)
        print(f"{len(paths)} transcripts, {got['calls']} calls; {got['late'] / max(got['calls'], 1):.1%} after a gap over 5 minutes; "
              f"cache cost with a 5-minute cache = {got['cost_5m'] / max(got['cost_1h'], 1):.3f} x the 1-hour cache's")
        return 0
    if a.odds:
        print("\n".join(odds()))
        return 0
    if a.hindsight is not None:
        found = sorted((Path.home() / ".claude" / "projects").rglob("*.jsonl"), key=lambda p: p.stat().st_mtime)
        print("\n".join(hindsight(found[-a.hindsight:] if a.hindsight else found)))
        return 0
    if a.unused:
        print("\n".join(unused(Path(a.unused).resolve(), a.model)))
        return 0
    if a.startload:
        print("\n".join(startload(Path(a.startload).resolve(), a.model)))
        return 0
    if a.exam:
        repo = Path(a.exam).resolve()
        sheet = Path(a.questions).resolve() if a.questions else repo / "config" / "exam.toml"
        if not sheet.is_file():
            print(f"REFUSED: no question sheet at {sheet}", file=sys.stderr)
            return 1
        text = sheet.read_text(encoding="utf-8")
        label = f"{sheet.name} {hashlib.sha256(text.encode()).hexdigest()[:12]}"
        known = preset_tool().presets()
        arms = list(a.arm or []) + ([a.meter_arm] if a.meter_arm else [])
        unknown = [arm for arm in arms if arm != "bare" and not (arm.startswith("stack:") and arm[6:] in APPLY.stacks_here())
                   and (arm.split("~")[0] not in known or set(arm.split("~")[1:]) - set(known[arm.split("~")[0]]["pieces"]))]
        if unknown:
            print("REFUSED: no preset named " + ", ".join(unknown), file=sys.stderr)
            return 1
        # a .json sheet too: `memory_plant.py sheet --seed N` prints the memory exam filled for one seed as JSON
        loaded = sheet_of(sheet, text)
        if any(q.get("plant") for q in loaded.get("q") or []):      # memory_plant fills `plant = true` for one seed
            seed = a.seed or (loaded.get("seeds") or [1])[0]
            loaded, label = {**side_tool("memory_plant").plant_sheet(loaded, seed), "_seed": seed}, f"{label} seed {seed}"
        if a.keep:
            held = keep(repo, loaded)
            print("\n".join(held + [f"KEEP {'FAILED' if held else 'OK'} ({sheet.name}: {len(held)} faults)"]))
            return 1 if held else 0
        keep1, from1 = (Path(d).resolve() if d else None for d in (a.keep_phase1, a.from_phase1))
        if from1 and not from1.is_dir():
            print(f"REFUSED: no saved first sessions at {from1}", file=sys.stderr)
            return 1
        over = {"effort": a.effort, "budget": a.max_budget_usd, "gap_s": a.gap, "fill": a.fill}
        ways = a.between or [None]
        if a.idle:         # a 5-minute cache and a wait past it stand in for the hour: the same return, in 7 minutes
            ways = a.between or ["none", "compact", "handoff", "note"]
            over.update({"gap_s": a.gap if a.gap is not None else 400, "fill": a.fill if a.fill is not None else 100_000})
            loaded["session_env"] = {**(loaded.get("session_env") or {}), "CLAUDE_CODE_PROMPT_CACHE_TTL": "5m"}
        over = {name: value for name, value in over.items() if value is not None}

        gated, failed = set(), []         # the commit gate runs once per arm, on its first copy (--no-preflight: never)

        def sit(arm, way, tags: dict | None = None) -> tuple[int, float]:
            """One arm, one way. Each has its own line at the end of the system prompt when the run is an idle one or
            a round, so no sibling running beside it keeps its cache prefix warm."""
            apart = {"more": ("--append-system-prompt", f"Bench run {arm} {way} {(tags or {}).get('exp', '')} {loaded.get('_seed', '')}.")} if a.idle or tags else {}
            if failed:                          # a gate that failed before the work: the other arms would not compare with nothing
                return 2, 0.0
            first = bool(arm) and not a.no_preflight and arm not in gated
            gated.add(arm)
            held = plan_held(a.plan_stop)       # the plan window is TOLL too: the bench stops before it spends the owner's week
            if held:
                print(held)
                return 3, 0.0
            ledger: list = []
            code = exam(repo, loaded, a.model, None if from1 else EXAMS, label=label + (" replay" if from1 else ""), arm=arm, tags=tags,
                        ledger=ledger, meter=plan_read if arm else None,
                        over={**over, **apart, **({"between": way} if way else {})}, gate_first=first, keep1=keep1, from1=from1)
            failed.extend([arm] * (code == 2))
            return code, sum(float(row.get("cost_list_usd") or 0) for row in ledger)

        if a.meter_arm:
            first, spent, runs = plan_read(), 0.0, 0
            if not first:
                print("REFUSED: this login has no plan meter (plan_void: null meter), or plan_meter.py is not here.", file=sys.stderr)
                return 1
            while runs < 20 and (a.budget is None or spent < a.budget):
                code, cost = sit(a.meter_arm, ways[0])
                if code in (2, 3):
                    return code
                spent, runs = spent + cost, runs + 1
                moved = plan_bracket(first, plan_read(), True)
                print(f"run {runs}: ${spent:.2f} list so far, meter moved {moved.get('plan_delta')}" + (f", VOID: {moved['plan_void']}" if moved.get("plan_void") else ""))
                if moved.get("plan_void") or max(moved["plan_delta"].values(), default=0) >= a.until:
                    break
            return 0
        if a.rounds:
            if not a.arm:
                print("REFUSED: --rounds needs at least one --arm (rows are kept per arm).", file=sys.stderr)
                return 1
            done = rounds([(arm, way) for arm in a.arm for way in ways], a.rounds, a.seed,
                          lambda cell, tags: sit(cell[0], cell[1], tags)[1], a.budget)
            if failed:
                return 2
            print(f"{len(done)} runs in {len({d['round'] for d in done})} of {a.rounds} rounds, exp {done[0]['exp'] if done else '-'}, "
                  f"${sum(d['cost'] for d in done):.2f} list" + (" (stopped by --budget)" if len(done) < a.rounds * len(a.arm) * len(ways) else ""))
            return 0
        codes = []
        for arm in a.arm or [None]:
            for way in ways:
                codes.append(sit(arm, way)[0])
                if codes[-1] in (2, 3):
                    return codes[-1]
        return max(codes)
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
        runs, found = harsh()
        print("\n".join(found + [f"HOSTILE {'FAILED' if found else 'OK'} ({runs} runs, {len(found)} findings)"]))
        return 1 if found else 0
    if a.worktree:
        asked, apart = worktree()
        print("\n".join(apart + [f"WORKTREE {'FAILED' if apart else 'OK'} ({asked} things asked, {len(apart)} findings)"]))
        return 1 if apart else 0
    if a.selftests:
        tests = selftests()
        print("\n".join(f"{'ok      ' if ok else 'FAILED  '}{path}" for path, ok in tests))
        # The verdict last, naming what failed: a session that read `--selftests | tail -5` saw five ok lines and
        # tail's exit code, not line 215's FAILED, and reported a broken rent_selftest as passing (wide-resume, 2026-11-30).
        failed = [path for path, ok in tests if not ok]
        print(f"SELFTESTS FAILED ({len(failed)} of {len(tests)}): {'; '.join(failed)}" if failed
              else f"SELFTESTS OK ({len(tests)})")
        return 0 if not failed else 1
    if a.stack:
        unknown = [p for p in a.stack if p not in pieces()]
        if unknown:
            print("REFUSED: not a piece: " + ", ".join(unknown), file=sys.stderr)
            return 1
        verdict, at, _ = stack(a.stack)
        print("STACK OK  " + " + ".join(short(p) for p in a.stack) if verdict == "ok"
              else f"STACK FAILS at {short(at)}: {verdict}")
        return 0 if verdict == "ok" else 1
    results = {}
    for name, order in STACKS.items():
        verdict, at, m = stack(order, probe=measure, given=stack_args(name.removeprefix("stack ")))
        results[name] = (order, verdict, at, m)
        print(f"stack {name:14} {verdict}" + (f" at {short(at)}" if at else ""), flush=True)
    tests = selftests()
    runs, broke = harsh()
    print(f"hostile {runs} runs, {len(broke)} findings", flush=True)
    asked, apart = worktree()
    print(f"worktree {asked} things asked, {len(apart)} findings", flush=True)
    old = OUT.read_text(encoding="utf-8") if OUT.is_file() else ""
    wrong = []
    if a.stacks and "## Every pair" in old:
        pairs = old[old.index("## Every pair"):].rstrip().splitlines()
    else:
        names = pieces()
        cells = grid(names)
        pairs = ["## Every pair", ""] + render_grid(names, cells)
        wrong = [(k, v, cells.get(k)) for k, v in EXPECT.items() if cells.get(k) != v]
        write_map(names, cells)
    text = ["# What stacks on what", "", "Generated by `workshop/bench/benchGHM.py`. Never edited by hand: run it again instead.", "",
            *render_stacks(results), "",
            "Selftests: " + ", ".join(f"`{path}` {'✓' if ok else '✗'}" for path, ok in tests) + ".", "",
            f"Hostile input: every hook of a {' and a '.join(HARD)} workspace run {runs} times on input no hook should meet, then on "
            "a workspace with its config files gone, its graph broken and its git folder gone, and packet.state and "
            "cache.handoff on hostile transcripts. "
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


if __name__ == "__main__":
    # an exam runs real claude sessions, which keep their own state under TMPDIR: it is left as it is
    sys.exit(main() if "--exam" in sys.argv else in_scratch(main))
