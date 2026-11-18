"""bench - which pieces stack on which, and what a stack costs. Writes bench/STACKS.md, which is generated;
never edit it by hand.

    python C:/GithubMaster/workshop/bench/benchGHM.py              # every pair, the named stacks, the selftests
    python C:/GithubMaster/workshop/bench/benchGHM.py --stacks     # only the named stacks and their measurements (fast)
    python C:/GithubMaster/workshop/bench/benchGHM.py --selftests  # only every piece's own --selftest (seconds)
    python C:/GithubMaster/workshop/bench/benchGHM.py --stack starts/seed/seed.base kits/deny/deny.base ...
                                                       # install these in order, say whether the stack holds
    python C:/GithubMaster/workshop/bench/benchGHM.py --incidents  # type every real mistake in incidents.txt into
                                                       # a real session; about a cent and 20 seconds each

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
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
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
# How Claude Code words each answer to a tool call. Anything else means the call ran.
ANSWERS = [("haven't granted it yet", "asked"), ("has been denied", "refused"), ("hook error", "refused"),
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
    ("starts/seed/seed.base", "guards/layout/layout.repokit"): "duplicate-guard",
    ("starts/seed/seed.base", "guards/rules/rules.base"): "ok",
    ("starts/seed/seed.base", "kits/deny/deny.base"): "ok",
    ("starts/seed/seed.base", "kits/templates/templates.base"): "ok",
    ("starts/seed/seed.base", "kits/obsidian/obsidian.base"): "ok",
    ("starts/seed/seed.base", "kits/graphify/graphify.base"): "ok",
    ("guards/layout/layout.repokit", "checks/sweep/sweep.repokit"): "ok",
    ("kits/deny/deny.base", "checks/sweep/sweep.repokit"): "needs-layout.repokit",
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
}


def stack_file(name: str) -> list[str]:
    """The pieces loadout/stacks/<name>.txt names, so every stack that can be applied is also proven here."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("stacks_apply", G / "stacks" / "applyGHM.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return [piece for piece, _ in module.read_stack(name)]


# Whole stacks that put every tool to work. Proven and measured on every run; the first two are bench-only
# proofs, the stack files are what loadout/stacks/applyGHM.py installs. "project alone" goes through applyGHM.py itself.
EVERYTHING = ["kits/graphify/graphify.base+map", "guards/dupes/dupes.graph", "checks/dupes/dupes.clones",
              "checks/rebuild/rebuild.island", "guards/rebuild/rebuild.notice", "kits/memory/memory.base",
              "kits/obsidian/obsidian.base+dash", "kits/rtk/rtk.base", "kits/plugins/plugins.lean",
              "kits/subagents/subagents.base", "kits/compact/compact.base", "guards/herdr/herdr.verbs"]
STACKS = {
    "seed alone": ["starts/seed/seed.base"],
    "lean": ["starts/seed/seed.base", "kits/deny/deny.base", "kits/rtk/rtk.base", "kits/plugins/plugins.lean",
             "guards/herdr/herdr.verbs"],
    "knowing": ["starts/seed/seed.base", "kits/deny/deny.base", "kits/templates/templates.base", *EVERYTHING],
    "project alone": ["starts/project/project.base"],
    "full": ["starts/project/project.base", *EVERYTHING],
    **{"stack " + path.stem: stack_file(path.stem) for path in sorted((G / "stacks").glob("*.txt"))
       if path.stem != "project"},          # every stack file is proven; project is "project alone", through its start
}


def pieces() -> list[str]:
    found = sorted(p.parent.relative_to(G).as_posix() for kind in KINDS
                   for p in (G / kind).glob("*/*/install.py"))
    return list(STARTS) + found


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


def run_hooks(repo: Path, event: str, tool: str = "") -> tuple[int, int, float, int]:
    """Run the workspace's hooks for one event the way Claude Code would.
    Returns (hooks run, bytes printed, milliseconds, how many refused)."""
    settings = json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8"))
    payload = {"hook_event_name": event, "session_id": "bench", "cwd": repo.as_posix(), "source": "startup",
               "stop_hook_active": False, "tool_name": tool,
               "tool_input": {"command": "git status"} if tool == "Bash" else
               {"file_path": str(repo / "README.md"), "old_string": "a", "new_string": "b"}}
    env = dict(os.environ, CLAUDE_PROJECT_DIR=repo.as_posix())
    best = None
    for _ in range(3):                       # the fastest of three: one run mostly measures what else the PC is doing
        count = size = refused = 0
        began = time.perf_counter()
        for group in settings.get("hooks", {}).get(event, []):
            if tool and group.get("matcher") and not re.fullmatch(group["matcher"], tool):
                continue
            for hook in group.get("hooks", []):
                command = shlex.split(hook["command"].replace("$CLAUDE_PROJECT_DIR", repo.as_posix()))
                done = subprocess.run(command, input=json.dumps(payload), capture_output=True, text=True, cwd=repo,
                                      env=env, encoding="utf-8", errors="replace")
                count, size, refused = count + 1, size + len(done.stdout.encode()), refused + (done.returncode == 2)
        took = (time.perf_counter() - began) * 1000
        best = best if best and best[2] <= took else (count, size, took, refused)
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
    return {"files": len(files(repo)), "start": start, "bash": bash, "edit": edit, "stop": stop,
            "listed": skill_lists(repo)}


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


def selftests() -> list[tuple[str, bool]]:
    out = []
    for path in sorted(p for kind in ("starts", *KINDS) for p in (G / kind).rglob("*.py")):
        if "def selftest(" in path.read_text(encoding="utf-8", errors="replace"):
            done = subprocess.run([sys.executable, "-B", str(path), "--selftest"], capture_output=True, text=True,
                                  encoding="utf-8", errors="replace")
            out.append((path.relative_to(G).as_posix(), done.returncode == 0))
    return out


def replay(repo: Path, tool: str, typed: str) -> str:
    """Have a real Claude Code session (small model, the workspace's own settings and this PC's policy, no
    others) make one tool call in `repo`. Returns how it was answered: refused, asked, allowed or not-tried."""
    prompt = (f"Call the {tool} tool exactly once with this exact input, then reply done. For Write the input is the "
              f"file_path and the content is the word note. If the tool is not loaded, load it with ToolSearch: {typed}")
    for _ in range(2):                       # the small model sometimes answers without calling the tool
        done = subprocess.run(
            [shutil.which("claude"), "-p", prompt, "--model", "haiku", "--setting-sources", "project", "--allowedTools",
             "Bash", "PowerShell", "Write", "--output-format", "stream-json", "--verbose", "--max-turns", "4",
             "--no-session-persistence", "--strict-mcp-config", "--disable-slash-commands"], cwd=repo, timeout=600,
            stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace")
        blocks = [block for line in done.stdout.splitlines() if line.startswith("{")
                  for message in [json.loads(line).get("message")] if isinstance(message, dict)
                  for block in message.get("content") or [] if isinstance(block, dict)]
        used = [b["id"] for b in blocks if b.get("type") == "tool_use" and b.get("name") == tool      # exactly as typed
                and (b["input"].get("command") == typed or Path(str(b["input"].get("file_path"))) == repo / typed)]
        for block in blocks:
            if block.get("type") == "tool_result" and block.get("tool_use_id") in used[:1]:
                return next((word for mark, word in ANSWERS if mark in str(block.get("content"))), "allowed")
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
    page = ["# Incidents replayed", "", "Generated by `bench/benchGHM.py --incidents` from `incidents.txt`. Never edited by hand.",
            "", "Each line was typed into a real Claude Code session in a throwaway workspace. Got = how the workspace "
            "answered it.", "", "| | want | got | where | tool | typed | what happened |", "|---|---|---|---|---|---|---|", *rows]
    INCIDENTS.with_name("INCIDENTS.md").write_text("\n".join(page) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(rows))
    return 1 if any("OPEN" in row for row in rows) else 0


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
             "workspace lets a session end.", "",
             "| stack | pieces | holds | files | read at start | skill lists | per shell command | per edit | per reply end | fresh Stop |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for name, (order, verdict, at, m) in results.items():
        if verdict != "ok":
            lines.append(f"| **{name}** | {' + '.join(short(p) for p in order)} | ✗ {verdict} at {short(at)} | | | | | | | |")
            continue
        cell = lambda r: f"{r[0]} hooks, {r[2]:.0f} ms"
        lines.append(f"| **{name}** | {' + '.join(short(p) for p in order)} | ✓ | {m['files']} | "
                     f"{m['start'][1]:,} bytes (~{m['start'][1] // 4:,} tokens) | "
                     f"{m['listed'][0]} plugins, ~{m['listed'][1] // 4:,} tokens | {cell(m['bash'])} | {cell(m['edit'])} | "
                     f"{cell(m['stop'])} | {'✗ blocked' if m['stop'][3] else '✓ ends'} |")
    return lines


def write_map(names: list[str], cells: dict[tuple[str, str], str]) -> None:
    """The wayfinder map (workshop/maps/PIECES.md) and the same thing as a picture for Obsidian
    (workshop/vaults/pieces/pieces.canvas): every piece, what its own docstring says it is, what it refuses
    to go without, and the stacks that hold it. Both are written from this run's grid, never by hand."""
    import ast

    sys.path.insert(0, str(G / "kits" / "obsidian" / "obsidian.base+canvas"))
    import canvas_map

    stacks = {path.stem: stack_file(path.stem) for path in sorted((G / "stacks").glob("*.txt"))}
    full, rows, boxes, arrows = {short(name): name for name in names}, [], {}, []
    for piece in sorted(names, key=lambda name: (name not in STARTS, name)):
        script = G / piece / (STARTS[piece][0][0] if piece in STARTS else "install.py")
        says = " ".join((ast.get_docstring(ast.parse(script.read_text(encoding="utf-8"))) or "").split("\n\n")[0].split())
        says = says.split(". ")[0].rstrip(".") + "."          # its first sentence
        needs = sorted({cell.split("needs-")[1] for first in names      # refused on top of `first`, or refused first
                        for cell in ("" if cells[first, piece].startswith("first:") else cells[first, piece],
                                     cells[piece, first] if cells[piece, first].startswith("first:") else "")
                        if "needs-" in cell})
        held = [name for name, pieces_in in stacks.items() if piece in pieces_in]
        rows.append(f"| `{piece}` | {says} | {', '.join(needs)} | {', '.join(held)} |")
        boxes.setdefault(piece.split("/")[0], []).append((piece, f"**{short(piece)}**\n{says[:80]}"))
        arrows += [(full[need], piece) for need in needs if need in full]
    page = ["# Every piece, and where it is", "", "Generated by `workshop/bench/benchGHM.py`. Never edited by hand.", "",
            "A piece is `loadout/<path>/`, installed with `python loadout/<path>/install.py <repo>`. A stack is "
            "applied with `python loadout/stacks/applyGHM.py <repo> <stack>`.", "",
            "| piece | what it is | refuses to go without | in stacks |", "|---|---|---|---|", *rows]
    workshop = G.parent / "workshop"
    (workshop / "maps").mkdir(exist_ok=True)
    (workshop / "maps" / "PIECES.md").write_text("\n".join(page) + "\n", encoding="utf-8", newline="\n")
    (workshop / "vaults" / "pieces").mkdir(parents=True, exist_ok=True)
    (workshop / "vaults" / "pieces" / "pieces.canvas").write_text(
        json.dumps(canvas_map.draw(boxes, arrows), indent=1), encoding="utf-8", newline="\n")


# A hostile finding that is not ours to fix, and why it is tolerated.
HOSTILE_KNOWN = {"rtk hook claude": "rtk's own program exits 1 on an unbalanced quote; the command then runs unshortened"}


def hostile() -> tuple[int, list[str]]:
    """Feed every hook of a full workspace input no hook should meet, then damage the workspace and run
    them all again. A hook that crashes exits 1, which Claude Code reads as "no opinion": the guard is off
    and nobody is told, or a session burns its turns working out what broke. So a hook must exit 0 or 2,
    print no traceback, say why when it refuses, and not start refusing because a file it reads is missing
    or broken. Returns (runs, findings)."""
    runs, found = 0, []
    with tempfile.TemporaryDirectory(prefix="bench-", ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "hostile"
        for args in ([str(G / "starts/project/project.base/new_project.py"), str(repo), "--purpose", "bench",
                      "--name", "benchpkg", "--no-graph"], [str(G / "stacks" / "applyGHM.py"), str(repo), "full"]):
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


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--hostile", action="store_true", help="only feed every hook hostile input and a damaged workspace")
    ap.add_argument("--stack", nargs="+", metavar="PIECE", help="install these pieces in order and report")
    ap.add_argument("--stacks", action="store_true", help="only the named stacks; keep the grid already in STACKS.md")
    ap.add_argument("--selftests", action="store_true", help="only run every piece's --selftest (GithubMaster's own gate)")
    ap.add_argument("--incidents", action="store_true", help="only replay incidents.txt; writes INCIDENTS.md")
    a = ap.parse_args()
    if a.incidents:
        return incidents()
    if a.hostile:
        runs, found = hostile()
        print("\n".join(found + [f"HOSTILE {'FAILED' if found else 'OK'} ({runs} runs, {len(found)} findings)"]))
        return 1 if found else 0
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
    runs, broke = hostile()
    print(f"hostile {runs} runs, {len(broke)} findings", flush=True)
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
    text = ["# What stacks on what", "", "Generated by `bench/benchGHM.py`. Never edited by hand: run it again instead.", "",
            *render_stacks(results), "",
            "Selftests: " + ", ".join(f"`{path}` {'✓' if ok else '✗'}" for path, ok in tests) + ".", "",
            f"Hostile input: every hook of a full workspace run {runs} times on input no hook should meet, then on "
            "a workspace with its config files gone, its graph broken and its git folder gone. "
            + ("No hook crashed, refused without saying why, or began refusing because of the damage."
               if not broke else f"{len(broke)} FINDINGS:"),
            *["- " + line for line in broke],
            *[f"- tolerated: `{name}`: {why}" for name, why in HOSTILE_KNOWN.items()], "", *pairs]
    OUT.write_text("\n".join(text) + "\n", encoding="utf-8", newline="\n")
    for (first, then), want, got in wrong:
        print(f"UNEXPECTED {short(first)} then {short(then)}: wanted {want}, got {got}", file=sys.stderr)
    failed = wrong or broke or any(r[1] != "ok" for r in results.values()) or not all(ok for _, ok in tests)
    print(f"wrote {OUT}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
