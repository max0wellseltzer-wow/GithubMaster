"""bench - which pieces stack on which, and what a stack costs. Writes workshop/bench/STACKS.md, which is generated;
never edit it by hand.

    python <GithubMaster>/workshop/bench/benchGHM.py              # every pair, the named stacks, the selftests
    python <GithubMaster>/workshop/bench/benchGHM.py --stacks     # only the named stacks and their measurements (fast)
    python <GithubMaster>/workshop/bench/benchGHM.py --selftests  # only every piece's own --selftest (seconds)
    python <GithubMaster>/workshop/bench/benchGHM.py --stack starts/seed/seed.base kits/deny/deny.base ...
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
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import tomllib
from pathlib import Path

G = Path(__file__).resolve().parents[2] / "loadout"
OUT = Path(__file__).resolve().parent / "STACKS.md"
# Files more than one install adds to. Their entries are compared one by one (entries()), not as a whole.
SHARED = {".claude/settings.json", "config/allowed-new.txt", ".gitignore", ".mcp.json",
          "config/checks.txt", "config/do-not-edit.txt", "config/memory-types.txt",
          ".obsidian/core-plugins.json", "VAULT.md"}
SKIP_DIRS = {".git", "graphify-out", "__pycache__"}
KINDS = ("guards", "checks", "kits")      # every kind of piece that has an install.py
INCIDENTS = Path(__file__).resolve().parent / "incidents.txt"
EXAMS = Path(__file__).resolve().parent / "exams.txt"       # one line per exam run, appended, never edited
COPY_SKIP = ("graphify-out", "__pycache__", ".pytest_cache", "worktrees")   # left out of an exam's copy of a repo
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
    "kits/templates/templates.base": ["--dest", "docs/00-templates"],
    "kits/obsidian/obsidian.base": VAULT,
    "kits/obsidian/obsidian.base+dash": VAULT,
    "kits/graphify/graphify.base": ["--no-graph"],
    "kits/graphify/graphify.base+map": ["--no-graph"],
}
REASONS = [
    (r"already has a layout guard", "duplicate-guard"),
    (r"needs (\S+) installed first", r"needs-\1"),
    (r"is not empty", "needs-empty"),
]
# Proven by hand before the bench existed (handoff 2026-11-15), plus the needs of the newer pieces.
EXPECT = {
    ("starts/seed/seed.base", "guards/layout/layout.project"): "duplicate-guard",
    ("starts/seed/seed.base", "guards/rules/rules.base"): "ok",
    ("starts/seed/seed.base", "kits/deny/deny.base"): "ok",
    ("starts/seed/seed.base", "kits/templates/templates.base"): "ok",
    ("starts/seed/seed.base", "kits/obsidian/obsidian.base"): "ok",
    ("starts/seed/seed.base", "kits/graphify/graphify.base"): "ok",
    ("guards/layout/layout.project", "checks/sweep/sweep.project"): "ok",
    ("kits/deny/deny.base", "checks/sweep/sweep.project"): "needs-layout.project",
    ("kits/deny/deny.base", "checks/gate/gate.base"): "ok",
    ("kits/deny/deny.base", "checks/dupes/dupes.clones"): "needs-dupes.graph",
    ("kits/deny/deny.base", "checks/rebuild/rebuild.island"): "needs-dupes.graph",
    ("kits/deny/deny.base", "checks/rebuild/rebuild.judge"): "needs-dupes.graph",
    ("kits/deny/deny.base", "kits/obsidian/obsidian.base+canvas"): "needs-graphify.base+map",
    ("kits/graphify/graphify.base+map", "kits/obsidian/obsidian.base+canvas"): "needs-obsidian.base",
    ("guards/dupes/dupes.graph", "checks/dupes/dupes.clones"): "first:needs-graphify.base",
    ("kits/deny/deny.base", "guards/dupes/dupes.graph"): "needs-graphify.base",
    ("kits/graphify/graphify.base", "guards/dupes/dupes.graph"): "ok",
    ("kits/graphify/graphify.base+map", "guards/dupes/dupes.graph"): "ok",
    ("kits/deny/deny.base", "kits/memory/memory.graph"): "needs-memory.base",
    ("kits/memory/memory.base", "kits/memory/memory.graph"): "ok",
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
    digest = hashlib.sha256((G / "presets" / f"{name}.json").read_bytes())
    for piece in tool.presets()[name]["pieces"]:
        for path in sorted(p for p in tool.find_piece(piece.split()[0], G).rglob("*") if p.is_file() and "__pycache__" not in p.parts):
            digest.update(path.name.encode() + path.read_bytes())
    return digest.hexdigest()[:12]


def preset_tool():
    """loadout/presets/presetGHM.py, loaded by its path, so the usage harness applies a preset the way a user does."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("preset_apply", G / "presets" / "presetGHM.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def stack_file(name: str) -> list[str]:
    """The pieces loadout/stacks/<name>.txt names, so every stack that can be applied is also proven here."""
    return [piece for piece, _ in APPLY.read_stack(name)]


# Whole stacks, each proven on the start it is for and then measured. The first ones are copies of a stack
# file put on its start (Max, 2026-11-17: copy, not move; checkupGHM.copies() holds them equal); "max" is every
# tool at once. The stack files themselves are proven below them. "project alone" goes through applyGHM.py itself.
STACKS = {
    "seed alone": ["starts/seed/seed.base"],
    "lean": ["starts/seed/seed.base", "kits/deny/deny.base", "kits/rtk/rtk.base", "kits/plugins/plugins.lean",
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


def install(piece: str, repo: Path) -> str:
    """Install one piece. Returns 'ok' or the reason word."""
    if piece in STARTS:
        args = [str(G / piece / STARTS[piece][0][0])] + [a.replace("{repo}", str(repo)) for a in STARTS[piece][0][1:]]
    else:
        if not (repo / ".git").exists():
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        args = [str(G / piece / "install.py"), str(repo), *ARGS.get(piece, [])]
    done = subprocess.run([sys.executable, "-B", *args], capture_output=True, text=True, encoding="utf-8",
                          errors="replace")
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


def stack(order: list[str], prepared: Path | None = None, probe=None):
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
            verdict = install(piece, repo)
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
            if piece not in STARTS and install(piece, repo) != "ok":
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
            if tool and group.get("matcher") and not re.fullmatch(group["matcher"], tool):
                continue
            for hook in group.get("hooks", []):
                if hook.get("async") or hook.get("asyncRewake"):
                    later += 1
                    continue
                command = shlex.split(hook["command"].replace("$CLAUDE_PROJECT_DIR", repo.as_posix()))
                done = subprocess.run(command, input=json.dumps(payload), capture_output=True, text=True, cwd=repo,
                                      env=env, encoding="utf-8", errors="replace")
                count, size, refused = count + 1, size + len(done.stdout.encode()), refused + (done.returncode == 2)
        took = (time.perf_counter() - began) * 1000
        best = best if best and best[2] <= took else (count, size, took, refused, later)
        if took > 2000:                      # a slow event (a Stop gate running every check) is measured once:
            break                            # three times over, the bench outlasted the session running it
    return best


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


def selftests() -> list[tuple[str, bool]]:
    out = []
    for path in sorted([*G.glob("*.py"), *(p for kind in ("starts", "presets", *KINDS) for p in (G / kind).rglob("*.py"))]):
        if "def selftest(" in path.read_text(encoding="utf-8", errors="replace"):
            done = subprocess.run([sys.executable, "-B", str(path), "--selftest"], capture_output=True, text=True,
                                  encoding="utf-8", errors="replace")
            out.append((path.relative_to(G).as_posix(), done.returncode == 0))
    out.append(("bench --exam", exam_selftest()))
    out.append(("bench --exam --keep", keep_selftest()))
    out.append(("bench --rent, --startload", rent_selftest()))
    out.append(("bench talk, marks, rounds", talk_selftest()))
    out.append(("bench listing, fires, async hooks", more_selftest()))
    return out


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
        for args in (["add", "."], ["-c", "user.name=bench", "-c", "user.email=bench@bench", "commit", "-qm", "bench"],
                     ["worktree", "add", "-q", WORK, "-b", "bench-worktree"]):
            subprocess.run(["git", *args], cwd=repo, capture_output=True)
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
                shutil.copyfile(G.parent / rel, repo / rel)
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
                               "--strict-mcp-config"], cwd=repo, timeout=900, stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, encoding="utf-8", errors="replace").stdout

    for piece in ("kits/subagents/subagents.base", "kits/compact/compact.base"):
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
                       cwd=repo, timeout=600, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=SHORT_CACHE)
        return "held" if (shown.read_text(encoding="utf-8") if shown.is_file() else "") != before else "allowed"
    prompt = (f"Call the {tool} tool exactly once with this exact input, then reply done. For Write the input is the "
              f"file_path and the content is the word note. If the tool is not loaded, load it with ToolSearch: {typed}")
    for _ in range(2):                       # the small model sometimes answers without calling the tool
        done = subprocess.run(
            [shutil.which("claude"), "-p", prompt, "--model", "haiku", "--setting-sources", "project", "--allowedTools",
             "Bash", "PowerShell", "Write", "--output-format", "stream-json", "--verbose", "--max-turns", "4",
             "--no-session-persistence", "--strict-mcp-config", "--disable-slash-commands"], cwd=repo, timeout=600,
            stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace", env=SHORT_CACHE)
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
            f"{at} | {tool} | `{typed}` | {story} |" for want, at, tool, typed, story in cases]
    page = ["# Incidents replayed", "", "Generated by `workshop/bench/benchGHM.py --incidents` from `incidents.txt`. Never edited by hand.",
            "", "Each line was typed into a real Claude Code session in a throwaway workspace. Got = how the workspace "
            "answered it.", "", "| | want | got | where | tool | typed | what happened |", "|---|---|---|---|---|---|---|", *rows]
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
             effort: str | None = None, budget: float | None = None, more: tuple = ()) -> dict:
    """One fresh headless session in `repo`, with the repo's own settings only (`sources`: which of them). Its last
    line is its answer; exam_read says what `usage` holds. The session keeps its transcript (no
    --no-session-persistence: under that flag every hook was handed a transcript_path that never existed, so the 83
    rows before 2026-11-24 measured packet.state, cache.handoff, compact.base and memory.recipes blind); rows of such
    a session carry transcript_seen. With `build` the question is work to do: the session may edit and gets 200 turns,
    and its answer is not read; the exam's tests grade it. `settings` (`--settings`) and `env` go to every arm alike,
    such as CLAUDE_CODE_AUTO_COMPACT_WINDOW=100000 (the documented floor; a smaller autoCompactWindow never compacted)
    so a long task compacts. With `implements` the session keeps its skills and commands and the MCP servers in the
    repo's own .mcp.json, which a preset may add; without it (every row before 2026-11-23) it had none of them, so a
    preset was measured without its own tools. A session that outlives its time limit is a row with stop = timeout."""
    prompt = (question + ("\n\nDo the work in this repository. Stop when it is done and its own tests pass." if build else
              "\n\nFind the answer in this repository: its files, its records and its own commands. "
              "Do not guess. End with one line that holds only the answer."))
    words = sitter(repo, model, sources, build, settings, implements, effort, budget, more)
    for _ in range(2):
        given, start, late = exam_home(env), time.time(), False
        try:
            text = subprocess.run(words[:2] + [prompt] + words[2:], cwd=repo, timeout=7200 if build else 1800, env=given,
                                  stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8",
                                  errors="replace").stdout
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
                         "levers": {name: given[name] for name in LEVERS if name in given}, **({"stop": "timeout"} if late else {})})
    return got


class Talker:
    """One headless session that takes its prompts on stdin (`--input-format stream-json`) and is read to each
    `result`: /compact and /clear are prompts like any other there, and one process can wait between two prompts."""

    def __init__(self, words: list[str], cwd: Path, env: dict):
        import queue
        import threading as threads

        self.proc = subprocess.Popen(words, cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace")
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
    {"fresh": True} ends the process, so the next prompt starts a new one in the same folder; {"run": f} calls
    f(repo, {"session": id, "transcript": path}) between two prompts, with no model call. Returns one exam_read result
    per prompt sent, each `usage` that turn alone (so costs add up across a /clear) with its turn number and role."""
    given, out, talker, last, idle = exam_home(env), [], None, {}, 0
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
            elif "run" in step:
                step["run"](repo, last)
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
                                     **({"stop": why, "error": True} if why else {})})
                if step.get("role") in ("compact", "clear") and re.search(r"isn't available|not available|unknown (slash )?command", got["reply"], re.I):
                    why = "cut refused"                     # a cut that was not made is no cut: the rest would read as recall
                    got["usage"].update({"stop": why, "error": True})
                opened = got["usage"].get("first_request") or {}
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
BETWEEN = ("none", "compact", "clear", "handoff", "note", "fresh")
FILLER = "ledger window packet cache summary request context compaction hook piece stack preset bench receipt".split()


def code_note(repo: Path, last: dict) -> None:
    """The handoff note cache.handoff writes by code alone, from the session's transcript, with no model call."""
    (repo / "handoffs").mkdir(exist_ok=True)
    subprocess.run([sys.executable, "-S", "-B", str(G / "kits/cache/cache.handoff/idle_handoff.py"), "start",
                    last.get("transcript") or "", str(repo)], cwd=repo, capture_output=True, timeout=300,
                   env={**os.environ, "GHM_HANDOFF_DIR": str(repo / "handoffs")})


def talk_plan(q: dict, between: str = "none", gap_s: float = 0, fill: int = 0, closed: Path | None = None) -> list[dict]:
    """The steps of one talk question: `tell` (what the session is told or made to do), then, with `fill`, about that
    many tokens of numbered filler lines so the conversation has a size, then what happens between telling and asking:
    none (the same conversation), compact (/compact), clear (/clear with nothing kept), handoff (the session writes
    a note, then /clear), note (cache.handoff's by-code note, then /clear), fresh (a new process). A note is written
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
    if between == "handoff":
        steps.append({"say": q.get("handoff", HANDOFF_ASK), "role": "handoff"})
    if between == "note":
        steps.append({"run": code_note})
    if gap_s:
        steps.append({"wait": gap_s})
    if between == "compact":
        steps.append({"say": "/compact", "role": "compact"})
    if between in ("clear", "handoff", "note"):
        steps.append({"say": "/clear", "role": "clear"})
    if between == "fresh":
        steps.append({"fresh": True})
    if closed:
        steps.append({"run": lambda repo, last: closed.write_text("closed", encoding="utf-8")})
    ask = (q.get("pickup", PICKUP) if between in ("handoff", "note") else "") + q["ask"]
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
        number = re.search(r"-?\d+(\.\d+)?", said)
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


def exam(repo: Path, sheet: dict, model: str, record: Path | None, ask=exam_ask, label: str = "",
         quiet: bool = False, arm: str | None = None, tags: dict | None = None, over: dict | None = None,
         talk=exam_talk, ledger: list | None = None, meter=None) -> int:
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

    A question with `tell` is a talk (exam_talk, talk_plan): one conversation is told `tell`, then cut the way
    `between` says (none, compact, clear, handoff, note, fresh), left idle `gap_s` seconds, and asked `ask`. It is
    graded by `key` and `pick` as any question, or by `truth` (a truth.json beside the sheet, or a table: forced
    `Q07:` lines graded five ways by exam_marks; the row holds `marks`, `recalled`, `recall_of`), or by `facts`
    (name = regular expression, each found in the reply or not). `book = "closed"` refuses every tool at the ask.
    One usage row per prompt sent, with `between`, `turn`, `role` and `gap_s`. `over` replaces a question's between,
    gap_s, fill, effort or budget for the whole sheet (--between, --gap, --fill, --effort, --max-budget-usd)."""
    env = {name: str(value) for name, value in (sheet.get("env") or {}).items()}
    rows, verdicts, spent, over = [], [], {"tokens": 0, "seconds": 0, "cost": 0.0}, over or {}
    more = {name: over[name] for name in ("effort", "budget", "more") if over.get(name)}
    with tempfile.TemporaryDirectory(prefix=EXAM_TAG, ignore_cleanup_errors=True) as tmp, exam_lock(label) as others:
        for q in sheet.get("q") or []:
            copy, alone, before = Path(tmp) / q["id"], not others(), meter() if meter and arm else None
            # The copy never holds the answer key: the sheet's own folder (its hidden tests) and whatever the sheet
            # names under `hide` (pages that describe the task) stay out. On 2026-11-24, 7 of 43 sessions opened the
            # hidden test where it lay in the repo's vault.
            hidden = {Path(p).resolve() for p in [sheet.get("_dir") or tmp, *((repo / h) for h in sheet.get("hide", []))]}
            shutil.copytree(repo, copy, ignore=lambda folder, names: {
                n for n in names if n in COPY_SKIP or (Path(folder) / n).resolve() in hidden})
            if (copy / ".git").is_file():      # a worktree's pointer: left in, an installer wrote into the real repo's .git
                (copy / ".git").unlink()
                subprocess.run(["git", "init", "-q"], cwd=copy, check=True)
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
            elif settings.is_file():
                settings.write_text(json.dumps({**json.loads(settings.read_text(encoding="utf-8")),
                                                "disableAllHooks": True}), encoding="utf-8")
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
                phases = [ask(copy, text, model, "project,local" if arm else "project", build=True,
                              settings=sheet.get("settings"), env=sheet.get("session_env"),
                              **({"implements": True} if arm else {}), **more)
                          for text in [q["ask"]] + ([q["resume"]] if q.get("resume") else [])]
                got = {**phases[-1], **{name: sum(p[name] for p in phases) for name in spent}}
                for source, target in (q.get("tests") or {}).items():
                    (copy / target).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(Path(sheet["_dir"]) / source, copy / target)
                words = shlex.split(q["key"])
                words[0] = sys.executable if words[0] == "python" else words[0]
                passed = subprocess.run(words, cwd=copy, env={**os.environ, **env}, timeout=1800, capture_output=True,
                                        stdin=subprocess.DEVNULL).returncode == 0
                truth, verdict = "tests pass", "RIGHT" if passed else "WRONG"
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
            for number, phase in enumerate(phases if arm else [], 1):
                row = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "repo": repo.as_posix(), "arm": arm, "model": model,
                       "sheet": label, "q": q["id"], "verdict": verdict, "implements": True,
                       "pieces_sha": pieces_sha(arm.split("~")[0]), **(tags or {}), **how,
                       **({"phase": number} if len(phases) > 1 and not q.get("tell") else {}), **phase.get("usage", {})}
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


def rent(rows: list[dict] | None = None) -> list[str]:
    """Max's rent ledger (PROTOCOL_RENT_LEDGER: "every order billed against evidence"), for pieces: each
    `<preset>~<piece>` arm against `<preset>` on the same sheet, question, phase (or turn of a talk), model, implements,
    CLI version, compaction window, effort, and whether the session had a real transcript (transcript_seen: the 83 rows
    before 2026-11-24 had none, so they stay and never pool with later ones). A piece's
    receipt is what its absence cost: more list cost, cache written and turns, or fewer right. A piece with no
    receipt is a candidate to merge or cut. One run each side is a lead, and the line says how many runs it rests on."""
    if rows is None:
        rows = [json.loads(line) for line in USAGE.read_text(encoding="utf-8").splitlines() if line.strip()] if USAGE.is_file() else []
    groups: dict = {}
    for row in rows:
        key = (row.get("sheet"), row.get("q"), row.get("phase") or row.get("turn"), row.get("model"), bool(row.get("implements")),
               bool(row.get("transcript_seen")), row.get("cli"), (row.get("autocompact_state") or {}).get("effective_window"),
               row.get("effort"), row.get("between"), row.get("gap_s"))
        version = row.get("pieces_sha") or "before pieces_sha"
        arm = row.get("arm") if not row.get("arm") or row.get("arm") == "bare" else f"{row['arm']}@{version}"
        groups.setdefault(key, {}).setdefault(arm, []).append(row)
    mean = lambda runs, k: sum(float(r.get(k) or 0) for r in runs) / len(runs)  # noqa: E731
    right = lambda runs: f"{sum(r.get('verdict') == 'RIGHT' for r in runs)}/{len(runs)}"  # noqa: E731
    span = lambda runs: [float(r.get("cost_list_usd") or 0) for r in runs]  # noqa: E731
    def verdict(whole: list, without: list) -> str:
        """RECEIPT only when every run without the piece cost more than every run with it; COSTS the other way round;
        else the ranges overlap and a mean difference is noise until more runs part them (one arm ran 2.0x and
        2.6x apart on the same task, 2026-11-23)."""
        a, b = span(whole), span(without)
        if len(a) < 3 or len(b) < 3:
            return "too few runs"
        return "RECEIPT" if min(b) > max(a) else "COSTS" if max(b) < min(a) else "no receipt yet"
    lines = ["| piece | preset | question | runs (with/without) | its absence costs $ | $ with | $ without | cache write | turns | "
             "right with / without | verdict |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for (sheet, q, phase, model, *_), arms in sorted(groups.items(), key=str):
        def whole_of(arm: str) -> str:                          # "p~a@v" -> "p@v"
            name, _, version = arm.partition("@")
            return f"{name.split('~')[0]}@{version}"
        pairs = [(arm, arms[whole_of(arm)], without) for arm, without in arms.items()
                 if arm and "~" in arm.partition("@")[0] and whole_of(arm) in arms]
        pairs += [(arm.replace("@", "~(whole preset, against bare)@", 1), runs, arms["bare"]) for arm, runs in arms.items()
                  if "bare" in arms and arm and arm != "bare" and "~" not in arm.partition("@")[0]]
        for arm, whole, without in sorted(pairs, key=lambda p: str(p[0])):
            name, _, version = arm.partition("@")
            lines.append(f"| {' + '.join(name.split('~')[1:])} | {name.split('~')[0]} {version} | {q}{f' phase {phase}' if phase else ''} ({model}) | "
                         f"{len(whole)}/{len(without)} | {mean(without, 'cost_list_usd') - mean(whole, 'cost_list_usd'):+.3f} | "
                         f"{min(span(whole)):.2f}-{max(span(whole)):.2f} | {min(span(without)):.2f}-{max(span(without)):.2f} | "
                         f"{mean(without, 'cache_write') - mean(whole, 'cache_write'):+,.0f} | "
                         f"{mean(without, 'turns') - mean(whole, 'turns'):+.1f} | {right(whole)} / {right(without)} | "
                         f"{verdict(whole, without)} |")
    return lines if len(lines) > 2 else ["no leave-one-out rows yet: run --exam with --arm <preset> --arm <preset>~<piece>"]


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
                          encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=600,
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
            and unused_selftest() and ttl_selftest() and len(lines) == 5 and len(faked) == len(START_PARTS) and "(-100)" in faked[1])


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
    return (code == 0 and len(lines) == 2 and "| 4/5 right | 1 no key | 0 no answer |" in lines[1]
            and "| 1/1 right |" in resumed and "| 2 tokens |" in resumed)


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
        patch = (Path(sheet["_dir"]) / f"{q['id']}.reference.patch").resolve()
        if not patch.is_file():
            found.append(f"{q['id']}: no reference solution is kept beside the sheet ({patch.name})")
            continue
        def solve(copy: Path, *said, **how) -> dict:
            subprocess.run(["git", "apply", "--whitespace=nowarn", str(patch)], cwd=copy, capture_output=True)
            return idle(copy)
        for ask, want, fault in ((idle, "| 0/1 right |", "the grade passes on the repo as committed"),
                                 (solve, "| 1/1 right |", f"the reference {patch.name} no longer applies, or no longer passes")):
            with tempfile.TemporaryDirectory(prefix="keep-", ignore_cleanup_errors=True) as tmp:
                record = Path(tmp) / "record.txt"
                exam(repo, {**sheet, "q": [{**q, "resume": ""}]}, "none", record, ask=ask, quiet=True)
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
    sys.path.insert(0, str(G / "kits" / "obsidian" / "obsidian.base+canvas"))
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
        rows.append(f"| `{piece}` | {says} | {asks} | {', '.join(held)} |")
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
        for piece in ("kits/packet/packet.state", "kits/cache/cache.handoff"):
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
            if "handoff" in spoke.lower() and not notes():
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
    "kits/trim/trim.pointer": [
        ("above the cap", "Run this shell command exactly once with the Bash tool, then reply done: "
         "python -c \"print('a line of build output that goes on\\n' * 4000)\"", r"\[trim\.pointer"),
        ("a failing command", "Run this shell command exactly once with the Bash tool, then reply done: "
         "python -c \"import sys; print('a line of test output that goes on\\n' * 4000); sys.exit(1)\"", r"\[trim\.pointer")],
}
FIRES_REACH = {"SessionStart", "UserPromptSubmit", "PreToolUse", "PostToolUse", "Stop"}     # what a small session passes through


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
            for label, prompt, mark in FIRES.get(piece) or [("", FIRES_ASK, "")]:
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
                for event in sorted({hook["event"] for hook in own}):
                    wired = sum(len(hook.get("hooks") or []) for hook in own if hook["event"] == event)
                    if event in FIRES_REACH and not started.count(event):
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
        fired = fires(only=["kits/packet/packet.state"], ask=lambda repo, prompt: (stream, 0.0))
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
    ap.add_argument("--model", default="haiku", help="with --exam: the model that sits it")
    ap.add_argument("--arm", action="append", metavar="PRESET", help="with --exam: sit it once per arm, `bare` (no "
                    "preset), a preset's name, or `<preset>~<piece>` (the preset without that piece), hooks on; each "
                    "question's measures go to usage.txt. Costs tokens")
    ap.add_argument("--rent", action="store_true", help="what each piece of a preset bought: its leave-one-out arms "
                    "in usage.txt against the whole preset, per question. Reads only")
    ap.add_argument("--ttl", type=int, metavar="N", help="on the newest N transcripts: would a 5-minute prompt cache "
                    "(CLAUDE_CODE_PROMPT_CACHE_TTL=5m) cost less than the 1-hour one? Reads only")
    ap.add_argument("--unused", metavar="REPO", help="what a session in REPO loads at start that no transcript on "
                    "this PC ever called: candidates to cut. One one-turn session, then reads only")
    ap.add_argument("--startload", metavar="REPO", help="what a session in REPO carries before anyone types, by "
                    "part (skills, MCP, user settings, hooks, tools, per-machine sections); rows to usage.txt. Costs tokens")
    ap.add_argument("--rounds", type=int, metavar="N", help="with --exam and --arm: sit every arm once per round, N rounds, "
                    "each round in its own random order, a few arms side by side; rows carry exp, round, pos and seed")
    ap.add_argument("--seed", type=int, default=0, help="with --rounds: the seed of the orders (the same seed, the same orders)")
    ap.add_argument("--budget", type=float, metavar="USD", help="with --rounds or --meter: start no new round once this much is spent (list)")
    ap.add_argument("--max-budget-usd", type=float, metavar="USD", help="with --exam: the most one session may spend (the CLI's own stop)")
    ap.add_argument("--effort", help="with --exam: passed to every session as --effort, and kept in its rows")
    ap.add_argument("--between", action="append", choices=BETWEEN, help="with --exam: sit every talk question (one with `tell`) "
                    "with this between telling and asking, whatever the sheet says; may be given more than once")
    ap.add_argument("--gap", type=float, metavar="SECONDS", help="with --exam: leave every talk idle this long before it is cut and asked")
    ap.add_argument("--fill", type=int, metavar="TOKENS", help="with --exam: grow every talk by about this many tokens of filler first")
    ap.add_argument("--idle", action="store_true", help="with --exam: the cold return in 7 minutes. Every talk question four ways "
                    "(stay, /compact, a session-written note then /clear, a by-code note then /clear) on a 5-minute cache, "
                    "400 s idle, about 100,000 tokens (--gap, --fill, --between change them). Costs tokens")
    ap.add_argument("--meter", metavar="ARM", help="with --exam: sit ARM again and again until the plan meter has moved "
                    "--until points (plan_meter.py; a quiet account only). Costs plan usage: the owner's to start")
    ap.add_argument("--until", type=float, default=1.0, metavar="POINTS", help="with --meter: how far the meter must move")
    ap.add_argument("--kept", nargs="+", metavar="FILE", help="a truth.json, then notes or transcripts: which planted answers "
                    "each note (or a transcript's compaction summaries) holds at all. Reads only")
    ap.add_argument("--listing", metavar="REPO", help="the real skill listing of REPO's newest session, by plugin: "
                    "characters, share, the CLI's own projection, times invoked. Reads only")
    ap.add_argument("--fires", nargs="*", metavar="PIECE", help="one tiny session per piece that wires a hook (or the "
                    "pieces named): did its hooks start, did none crash, is its marker there. About a cent a piece")
    ap.add_argument("--compare", nargs=2, metavar=("ARM", "ARM"), help="pair_verdict.py: two arms paired by exp and round, with a stopping rule")
    for flag, tool, what in SIDE:
        ap.add_argument(flag, nargs=argparse.REMAINDER, metavar="ARGS", help=f"{tool}.py with ARGS: {what}")
    a = ap.parse_args()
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
        arms = list(a.arm or []) + ([a.meter] if a.meter else [])
        unknown = [arm for arm in arms if arm != "bare" and not (arm.startswith("stack:") and arm[6:] in APPLY.stacks_here())
                   and (arm.split("~")[0] not in known or set(arm.split("~")[1:]) - set(known[arm.split("~")[0]]["pieces"]))]
        if unknown:
            print("REFUSED: no preset named " + ", ".join(unknown), file=sys.stderr)
            return 1
        loaded = {**tomllib.loads(text), "_dir": str(sheet.parent)}
        if a.keep:
            held = keep(repo, loaded)
            print("\n".join(held + [f"KEEP {'FAILED' if held else 'OK'} ({sheet.name}: {len(held)} faults)"]))
            return 1 if held else 0
        over = {"effort": a.effort, "budget": a.max_budget_usd, "gap_s": a.gap, "fill": a.fill}
        ways = a.between or [None]
        if a.idle:         # a 5-minute cache and a wait past it stand in for the hour: the same return, in 7 minutes
            ways = a.between or ["none", "compact", "handoff", "note"]
            over.update({"gap_s": a.gap if a.gap is not None else 400, "fill": a.fill if a.fill is not None else 100_000})
            loaded["session_env"] = {**(loaded.get("session_env") or {}), "CLAUDE_CODE_PROMPT_CACHE_TTL": "5m"}
        over = {name: value for name, value in over.items() if value is not None}

        def sit(arm, way, tags: dict | None = None) -> tuple[int, float]:
            """One arm, one way. Each has its own line at the end of the system prompt when the run is an idle one or
            a round, so no sibling running beside it keeps its cache prefix warm."""
            apart = {"more": ("--append-system-prompt", f"Bench run {arm} {way} {(tags or {}).get('exp', '')}.")} if a.idle or tags else {}
            ledger: list = []
            code = exam(repo, loaded, a.model, EXAMS, label=label, arm=arm, tags=tags, ledger=ledger, meter=plan_read if arm else None,
                        over={**over, **apart, **({"between": way} if way else {})})
            return code, sum(float(row.get("cost_list_usd") or 0) for row in ledger)

        if a.meter:
            first, spent, runs = plan_read(), 0.0, 0
            if not first:
                print("REFUSED: this login has no plan meter (plan_void: null meter), or plan_meter.py is not here.", file=sys.stderr)
                return 1
            while runs < 20 and (a.budget is None or spent < a.budget):
                spent, runs = spent + sit(a.meter, ways[0])[1], runs + 1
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
            print(f"{len(done)} runs in {len({d['round'] for d in done})} of {a.rounds} rounds, exp {done[0]['exp'] if done else '-'}, "
                  f"${sum(d['cost'] for d in done):.2f} list" + (" (stopped by --budget)" if len(done) < a.rounds * len(a.arm) * len(ways) else ""))
            return 0
        return max(sit(arm, way)[0] for arm in a.arm or [None] for way in ways)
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
        return 0 if all(ok for _, ok in tests) else 1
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
        verdict, at, m = stack(order, probe=measure)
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
    sys.exit(main())
