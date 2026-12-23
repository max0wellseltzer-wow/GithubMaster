"""The doors: api, play, new, init, preset, away, serve, shell-integration, setup, update."""

from __future__ import annotations

import argparse
import contextlib
import importlib.util
import json
import os
import queue
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

from engine import catalog, ledger, place
from engine.registry import verb

STARTS = {"prototype": "starts/prototype/prototype.base/prototype.py", "seed": "starts/seed/seed.base/seed.py",
          "project": "starts/project/project.base/new_project.py"}


def _program(script: Path, *args: str, alone: bool = False) -> int:
    """A start, a preset or a workshop tool, run as its own program; alone: stdin closed (nobody to answer)."""
    sys.stdout.flush()
    return subprocess.run([sys.executable, "-B", str(script), *args],
                          stdin=subprocess.DEVNULL if alone else None).returncode


# ------------------------------------------------------------------ api

@verb("api", help="<name> [args]: one JSON document for the apps")
def api_verb(args: list) -> int:
    from engine import api
    try:
        print(json.dumps(api.answer(args[0] if args else "", args[1:]), default=str))
        return 0
    except api.Misuse as fault:
        print(json.dumps({"error": str(fault), "usage": fault.usage}))
        return 1
    except (Exception, SystemExit) as error:
        print(json.dumps({"error": str(error)}))
        return 1


# ------------------------------------------------------------------ play

@verb("play", help="[--keep <dir>] <command>: any command in a throwaway sandbox, then what leaked")
def play(args: list) -> int:
    from engine import sandbox
    keep = None
    if args[:1] == ["--keep"]:
        if len(args) < 2:
            print("REFUSED: --keep needs a folder")
            return 1
        keep, args = Path(args[1]), args[2:]
    if args[:1] == ["play"]:
        print("REFUSED: ghm play inside ghm play proves nothing")
        return 1
    return sandbox.play(args, keep)


# ------------------------------------------------------------------ starts: new, init

@verb("new", help="<prototype|seed|project> <folder> --purpose \"<sentence>\": a start")
def new(args: list) -> int:
    if len(args) < 2 or args[0] not in STARTS:
        return place.refuse("REFUSED: 'new' is not a ghm command. `ghm help` lists them.")
    code = _program(place.loadout() / STARTS[args[0]], *args[1:])
    if not code:
        ledger.remember(Path(args[1]))
    return code


def _ask(question: str, default: str = "") -> str:
    answer = input(f"{question}{f' [{default}]' if default else ''}: ").strip()
    return answer or default


def _pick(question: str, options: list, default: int = 1) -> str:
    names = [name for name, _ in options]
    lines = [question]
    for at, (name, meaning) in enumerate(options, 1):
        lines.append(f"  {at}. {name}" + ("  (recommended)" if at == default else "") + f"\n     {meaning}")
    print("\n".join(lines))
    by_number = {str(at): name for at, name in enumerate(names, 1)}
    answer = _ask("Type a number", str(default))
    while answer not in names and answer not in by_number:
        print(f"  {answer!r} is not one of them.")
        answer = _ask("Type a number", str(default))
    return by_number.get(answer, answer)


@verb("init", help="[<folder>]: the guide that asks, then sets a folder up")
def init(args: list) -> int:
    ap = argparse.ArgumentParser(prog="ghm init", description="Set up a folder for Claude sessions, step by step.")
    ap.add_argument("folder", nargs="?", type=Path)
    ap.add_argument("--kind", choices=[*STARTS, "existing"])
    ap.add_argument("--purpose", default="")
    ap.add_argument("--stack", default="")
    ap.add_argument("--owner", default="")
    ap.add_argument("--install-tools", action="store_true")
    ap.add_argument("--yes", action="store_true")
    given = ap.parse_args(args)
    scripted = bool(given.folder and given.yes)
    asking = sys.stdin is not None and sys.stdin.isatty() and not scripted
    if not asking and not scripted:
        raise SystemExit('REFUSED: nobody is at a terminal to answer. Give the answers instead, for example:\n'
                         '  ghm init <folder> --kind seed --purpose "<one sentence>" --stack knowing --yes')
    if asking:
        print("GithubMaster setup. Enter takes the answer in [brackets].\n")
    folder = (given.folder or Path(_ask("1. Which folder? A new one is made", str(Path.cwd())))).expanduser().resolve()
    empty = not folder.exists() or not any(folder.iterdir())
    kinds = [("seed", "small workspace, needs nothing afterwards: a README, a CLAUDE.md, guards"),
             ("project", "a project with docs, tests and data folders laid out, and its stack applied"),
             ("prototype", "a throwaway try: the folder and one file, no rules")]
    kind = given.kind or ("existing" if not empty else _pick("2. What kind of folder?", kinds) if asking else "seed")
    if kind != "existing" and not empty:
        raise SystemExit(f"REFUSED: {folder} already holds files, and a start needs a new or empty folder. "
                         "Use --kind existing to put a stack on it.")
    purpose = given.purpose or (_ask("3. In one sentence, what is it for?") if kind != "existing" and asking else "")
    if kind != "existing" and not purpose:
        raise SystemExit('REFUSED: a start needs --purpose "<one sentence>".')
    stack = given.stack
    if not stack and kind in ("seed", "existing") and asking:
        options = [("none", "no stack now: add one later with ghm apply")] + \
                  [(name, catalog.purpose(name)) for name in catalog.stacks() if name != "project"]
        best = next((at for want in ("frugal", "lean") for at, (name, _) in enumerate(options, 1) if name == want), 1)
        stack = _pick("4. Which stack of pieces?", options, best)
    stack = "" if stack == "none" else stack
    nobody = ledger.owner() == ledger.NOBODY
    name = given.owner or (_ask("5. What should sessions call you? Enter to skip") if nobody and asking else "")
    tools = given.install_tools or (asking and _ask("6. Install the programs the pieces need (rtk, graphify...)? y/n", "y")
                                    .lower().startswith("y"))
    steps = ([f"set the owner's name to {name!r}"] if name else []) + \
            ([f"make a {kind} in {folder}"] if kind != "existing" else []) + \
            ([f"apply the stack {stack!r} to {folder}"] if stack else []) + \
            (["install the programs its pieces need"] if tools else []) + [f"track {folder} so `ghm update` keeps it current"]
    print("This will:\n" + "".join(f"  - {step}\n" for step in steps))
    if not given.yes and not _ask("Go ahead? y/n", "y").lower().startswith("y"):
        print("Stopped. Nothing was changed.")
        return 1
    if name:
        ledger.christen(name)
    if kind != "existing":
        code = _program(place.loadout() / STARTS[kind], str(folder), "--purpose", purpose, alone=not asking)
        if code:
            return code
    if stack:
        from verbs.fit import apply_to
        code, _ = apply_to(folder, stack, [], [], tools=tools)
        if code:
            return code
    elif tools and ledger.is_workspace(folder):
        from engine import registry
        registry.VERBS["ready"]([str(folder), "--install-tools"])
    ledger.remember(folder)
    print(f"Done. Next: open {folder} in Claude Code. Check it any time with: ghm doctor {folder}")
    return 0


# ------------------------------------------------------------------ preset (a piece kind with its own tool)

@verb("preset", help="list | show | apply | restore: whole workflow presets")
def preset(args: list) -> int:
    return _program(place.loadout() / "presets" / "presetGHM.py", *args)


# ------------------------------------------------------------------ away

AWAY_RULES = ("You are an unattended overnight run on a git branch. Commit your work on this branch in small commits. "
              "Never push, never merge, never touch master. Stop when done or stuck. Your last lines must be "
              "'Next: <what is next>' and 'Needs Max: <what only he can decide or do>' (or 'Needs Max: nothing').")
AWAY_DENY = ["Bash(git push:*)", "Bash(git merge:*)", "Bash(git checkout master:*)", "Bash(git switch master:*)",
             "Bash(git -C:*)", "Bash(git --git-dir:*)", "Bash(git update-ref:*)", "Bash(git branch -f:*)",
             "Bash(git branch -D:*)", "Bash(git reset --hard:*)", "Bash(git remote:*)", "Bash(git fetch:*)",
             "Bash(git pull:*)", "Bash(gh:*)"]


def _module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    loaded = sys.modules[name] = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def _git(repo: Path, *args: str) -> tuple[int, str]:
    done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    return done.returncode, done.stdout.decode("utf-8", "replace").strip()


def _last(text: str, key: str) -> str:
    """The value of the last `key: value` line in text ('' when none)."""
    pattern = re.compile(rf"^\W*{key}\s*:", re.I)
    for line in reversed(text.splitlines()):
        if pattern.match(line):
            return line.split(":", 1)[1].strip()
    return ""


class Away:
    """One capped headless run: an isolated local clone on its own branch, no remote; caps on dollars, tokens,
    minutes and the weekly plan; the branch fetched back; a stub left for the next session (shutdown.stub's)."""

    def __init__(self, task: str, repo: Path, max_usd: float, max_tokens: int, max_minutes: float, plan_stop: float):
        self.task, self.repo = task, repo.resolve()
        self.max_usd, self.max_tokens, self.max_minutes, self.plan_stop = max_usd, max_tokens, max_minutes, plan_stop
        slug = "-".join(re.findall(r"[a-z0-9]+", task.lower())[:6])[:40] or "task"
        self.branch = f"away/{time.strftime('%Y-%m-%d')}-{slug}"
        self.tree = self.repo.parent / f"{self.repo.name}.away" / self.branch.split("/", 1)[1]
        self.r = {"branch": self.branch, "worktree": self.tree, "state": "failed", "why": "", "text": "", "cost": 0.0,
                  "tokens": 0, "max_usd": max_usd, "fetched": False}

    def go(self) -> dict:
        loadout = place.loadout()
        shut = _module(loadout / "kits/remember/shutdown/shutdown.stub/shutdown_stub.py", "away_shutdown_stub")
        self.plan_held = _module(place.home() / "workshop/bench/benchGHM.py", "away_bench").plan_held
        self.base = "master" if _git(self.repo, "rev-parse", "--verify", "-q", "master")[0] == 0 else "HEAD"
        start = _git(self.repo, "rev-parse", self.base)[1]
        held = ""
        try:
            held = self.plan_held(self.plan_stop)
            if held:
                self.r.update(state="capped", why=held)
            else:
                self.tree.parent.mkdir(parents=True, exist_ok=True)
                code, out = _git(self.repo, "clone", "-q", "--local", "--no-hardlinks", str(self.repo), str(self.tree))
                if not code:
                    code, out = _git(self.tree, "checkout", "-q", "-b", self.branch, start)
                if not code:
                    code, out = _git(self.tree, "remote", "remove", "origin")
                if code or _git(self.tree, "remote")[1]:
                    self.r["why"] = f"could not make the isolated clone: {out}"
                else:
                    self.drive(shut)
        except Exception as error:
            self.r.update(state="failed", why=f"crashed: {type(error).__name__}: {error}")
        finally:
            try:
                if not held and (self.tree / ".git").exists():
                    self.r["commits"] = _git(self.tree, "log", f"{start}..{self.branch}", "--format=%h %s")[1].splitlines()
                    self.r["left"] = _git(self.tree, "status", "--porcelain")[1].splitlines()
                    if self.r["commits"]:
                        code, out = _git(self.repo, "fetch", "-q", str(self.tree), f"{self.branch}:{self.branch}")
                        self.r["fetched"] = not code
                        if code:
                            self.r["fetch_error"] = out or "git fetch failed (branch exists already?)"
                self.r["master_moved"] = _git(self.repo, "rev-parse", self.base)[1] != start
            except Exception as error:
                self.r["why"] = self.r.get("why", "") + f" (and the wrap-up crashed: {error})"
            self.stub(shut)
        return self.r

    def drive(self, shut) -> None:
        claude = shlex.split(os.environ.get("AWAY_CLAUDE", "claude"))
        cmd = [*claude, "-p", self.task, "--append-system-prompt", AWAY_RULES, "--output-format", "stream-json", "--verbose",
               "--max-budget-usd", str(self.max_usd), "--permission-mode", "acceptEdits",
               "--allowedTools", "Bash", "Read", "Edit", "Write", "Grep", "Glob", "--disallowedTools", *AWAY_DENY]
        try:
            bill = _module(place.loadout() / "kits/limit/budget/budget.bill/bill.py", "away_bill")
            prices = json.loads((bill.HERE / "prices.json").read_text(encoding="utf-8"))
        except Exception:
            bill = prices = None
        try:
            proc = subprocess.Popen(cmd, cwd=self.tree, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                    stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace")
        except OSError as error:
            self.r["why"] = f"could not start claude: {error}"
            return
        try:
            self.watch(proc, shut, bill, prices)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()

    def watch(self, proc, shut, bill, prices) -> None:
        lines: queue.Queue = queue.Queue()
        threading.Thread(target=lambda: ([lines.put(line) for line in proc.stdout], lines.put(None)), daemon=True).start()
        began, said, tokens, seen, estimate, stop = time.time(), [], 0, set(), 0.0, ""
        with tempfile.TemporaryDirectory(prefix="away-plan-", ignore_cleanup_errors=True) as tmp:
            usage = Path(tmp) / "usage.txt"
            while not stop:
                if time.time() - began > self.max_minutes * 60:
                    stop = f"wall time: over {self.max_minutes:g} min"
                    break
                try:
                    line = lines.get(timeout=0.5)
                except queue.Empty:
                    continue
                if line is None:
                    break
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(event, dict):
                    continue
                message = event.get("message") or {}
                if event.get("type") == "assistant" and message.get("id") not in seen:
                    seen.add(message.get("id"))
                    use = message.get("usage") or {}
                    tokens += sum(int(use.get(k) or 0) for k in ("input_tokens", "output_tokens", "cache_creation_input_tokens"))
                    said.append(event)
                    if bill:
                        got = bill.tally(use)
                        row = bill.cost(prices, {"model": str(message.get("model") or ""), "input": got["input"], "output": got["output"],
                                                 "cache_read": got["read"], "cache_write_5m": got["write_5m"], "cache_write_1h": got["write_1h"]})
                        estimate += sum(row.values()) if row else 0.0
                if event.get("type") == "rate_limit_event":
                    windows = (event.get("rate_limit_info") or {}).get("unifiedWindows") or {}
                    usage.write_text(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S"),
                                                 "plan_used": {n: w.get("utilization") for n, w in windows.items()}}) + "\n", encoding="utf-8")
                    stop = self.plan_held(self.plan_stop, usage, False)
                if event.get("type") == "result":
                    self.r["cost"] = float(event.get("total_cost_usd") or 0)
                    self.r["text"] = str(event.get("result") or "")
                    self.r["state"] = "failed" if event.get("is_error") else "done"
                    if event.get("subtype") == "error_max_budget_usd":
                        stop = f"dollar cap: claude's own --max-budget-usd {self.max_usd:g}"
                self.r["tokens"] = tokens
                self.r["cost"] = max(self.r["cost"], estimate, float(event.get("total_cost_usd") or 0))
                if not stop and self.r["cost"] > self.max_usd:
                    stop = (f"dollar cap: ${self.r['cost']:.2f} over ${self.max_usd:g} (estimated live from tokens; "
                            "claude's own --max-budget-usd is the hard stop)")
                if not stop and tokens > self.max_tokens:
                    stop = f"token cap: {tokens:,} over {self.max_tokens:,}"
        if stop:
            proc.kill()
            self.r.update(state="capped", why=stop)
        proc.wait()
        self.r["tokens"] = tokens
        if not self.r["text"]:
            self.r["text"] = shut.reply_text(said[-1]) if said else ""
        if self.r["state"] == "failed" and not self.r["why"]:
            self.r["why"] = f"claude exited {proc.returncode} without a result"

    def stub(self, shut) -> Path | None:
        code, folder = _git(self.repo, "rev-parse", "--absolute-git-dir")
        if code:
            return None
        folder = Path(folder) / shut.FOLDER
        folder.mkdir(exist_ok=True)
        r = self.r
        commits, left = r.get("commits", []), r.get("left", [])
        after = _last(r["text"], "Next") or ("continue the same task on the branch" if r["state"] != "done" else "review the branch")
        asked = _last(r["text"], "Needs Max")
        needs = [asked] if asked.lower() not in ("", "nothing") else []
        if r["state"] != "done":
            needs.append(f"{r['state']}: {r['why']}")
        if left:
            needs.append(f"{len(left)} file(s) left uncommitted in the clone")
        if commits and not r.get("fetched"):
            needs.append(f"the branch was NOT fetched into the repo: {r.get('fetch_error', 'unknown')}; commits are in the clone")
        if r.get("master_moved"):
            needs.append(f"WARNING: {self.base} moved during the run")
        needs.append(f"review and merge yourself: `git diff {self.base}...{r['branch']}`; the run had no remote and no master to touch")
        out = [f"# Ready to resume: what the away run left ({r['state']}, {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())})",
               f"Branch: {r['branch']}   Folder: {Path(r['worktree']).as_posix()}   Spent: ${r['cost']:.2f} (live estimate from tokens; "
               f"dollar stop = claude's --max-budget-usd {r.get('max_usd', 0):g}), {r['tokens']:,} tokens (cache reads left out)",
               f"Done: {len(commits)} commit(s)" + ("" if commits else " (none)")]
        out += ["  " + c[:100] for c in commits[: shut.COMMITS]]
        out += [f"Next: {after[:200]}", "Needs Max:"] + ["  " + n[:200] for n in needs]
        path = folder / f"{time.strftime('%Y%m%d-%H%M%S', time.gmtime())}_away.md"
        path.write_text("\n".join(out) + "\n", encoding="utf-8")
        for old in sorted(folder.glob("*_*.md"))[:-shut.KEEP]:
            old.unlink(missing_ok=True)
        return path


@verb("away", help='"<task>": a capped headless claude run on its own branch')
def away(args: list) -> int:
    ap = argparse.ArgumentParser(prog="ghm away", description="a capped overnight claude run on its own branch")
    ap.add_argument("task")
    ap.add_argument("--repo", type=Path, default=Path.cwd())
    ap.add_argument("--max-usd", type=float, default=5.0)
    ap.add_argument("--max-tokens", type=int, default=2_000_000)
    ap.add_argument("--max-minutes", type=float, default=120.0)
    ap.add_argument("--plan-stop", type=float, default=0.97)
    a = ap.parse_args(args)
    r = Away(a.task, a.repo, a.max_usd, a.max_tokens, a.max_minutes, a.plan_stop).go()
    print(f"away {r['state']}: {r['branch']} ({r['worktree']}) {r['why']}".rstrip())
    return {"done": 0, "capped": 3}.get(r["state"], 1)


# ------------------------------------------------------------------ serve

@verb("serve", help="[--port 8765] [--lan]: the dashboard and its JSON api")
def serve(args: list) -> int:
    ap = argparse.ArgumentParser(prog="ghm serve")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--lan", action="store_true", help="reachable from a phone on the same network (needs the token)")
    given = ap.parse_args(args)
    from engine import server
    return server.serve(given.port, given.lan)


# ------------------------------------------------------------------ shell-integration, setup, update

def _launcher() -> list[str]:
    found = shutil.which("ghm")
    return [found] if found else [sys.executable, str(place.GHM2 / "ghm.py")]


@verb("shell-integration", help="install | remove: \"Make GHM workspace\" in the file managers")
def shellhook(args: list) -> int:
    action = args[0] if args else "install"
    if action not in ("install", "remove"):
        print("REFUSED: ghm shell-integration [install|remove]")
        return 2
    launcher = _launcher()
    command = subprocess.list2cmdline(launcher) if os.name == "nt" else shlex.join(launcher)
    platform = "windows" if os.name == "nt" else "mac" if sys.platform == "darwin" else "linux"
    done = SHELLS[platform](action == "install", command, "Make GHM workspace")
    if action == "remove":
        print("taken out of the file managers")
    else:
        print("\n".join(["added:"] + ["  " + line for line in done]))
    return 0


def _explorer(adding: bool, command: str, label: str) -> list:
    import winreg
    for base in (r"Software\Classes\Directory\shell\GithubMaster", r"Software\Classes\Directory\Background\shell\GithubMaster"):
        if not adding:
            for sub in (base + r"\command", base):
                with contextlib.suppress(OSError):
                    winreg.DeleteKey(winreg.HKEY_CURRENT_USER, sub)
            continue
        target = "%V" if "Background" in base else "%1"
        for key_path, value in ((base, label), (base + r"\command", f'cmd.exe /k {command} init "{target}"')):
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path) as key:
                winreg.SetValueEx(key, "", 0, winreg.REG_SZ, value)
    return ["Explorer: right-click a folder, or inside one (Windows 11: Show more options)"] if adding else []


def _finder(adding: bool, command: str, label: str) -> list:
    app = Path.home() / "Applications" / f"{label}.app"
    if not adding:
        shutil.rmtree(app, ignore_errors=True)
        return []
    if not shutil.which("osacompile"):
        return []
    run = f'tell application "Terminal" to do script "{command} init " & quoted form of '
    script = "\n".join([
        "on open dropped", "repeat with one in dropped", f"{run}POSIX path of one", "end repeat",
        'activate application "Terminal"', "end open",
        "on run", 'tell application "Finder" to set here to POSIX path of (target of front window as alias)',
        f"{run}here", 'activate application "Terminal"', "end run", ""])
    app.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["osacompile", "-o", str(app), "-e", script], check=True)
    return [f"Finder: {app} (drop a folder on it, or Cmd-drag it into a Finder window's toolbar)"]


def _linux_menus(adding: bool, command: str, label: str) -> list:
    opener = ('for t in x-terminal-emulator gnome-terminal konsole xfce4-terminal xterm; do command -v "$t" >/dev/null && break; '
              f'done\n[ "$t" = gnome-terminal ] && exec "$t" -- {command} init "$d"\nexec "$t" -e {command} init "$d"\n')
    share = Path.home() / ".local" / "share"
    files = [
        (share / "nautilus" / "scripts" / label,
         '#!/bin/sh\nd="$(printf %s "$NAUTILUS_SCRIPT_SELECTED_FILE_PATHS" | head -n 1)"\n[ -d "$d" ] || d="$(pwd)"\n' + opener),
        (share / "nemo" / "actions" / "githubmaster.nemo_action",
         f"[Nemo Action]\nName={label}\nExec=sh -c 'd=\"%F\"; {opener.replace(chr(10), '; ')}'\nSelection=any\nExtensions=dir;\n"),
        (share / "kio" / "servicemenus" / "githubmaster.desktop",
         "[Desktop Entry]\nType=Service\nMimeType=inode/directory;\nActions=ghm;\nX-KDE-ServiceTypes=KonqPopupMenu/Plugin\n\n"
         f"[Desktop Action ghm]\nName={label}\nExec=konsole -e {command} init %f\n"),
    ]
    written = []
    for path, text in files:
        if not adding:
            path.unlink(missing_ok=True)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        path.chmod(0o755)
        written.append(str(path))
    return written


SHELLS = {"windows": _explorer, "mac": _finder, "linux": _linux_menus}


def _python_problem(name: str = "python") -> str:
    found = shutil.which(name)
    if found is None:
        return f"`{name}` is not on PATH, and every hook runs `{name}`"
    probe = subprocess.run([found, "-c", "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 3)"], capture_output=True)
    if probe.returncode == 0:
        return ""
    return f"`{name}` at {found} is not python 3.11 or newer (a Store stub, or too old)"


@verb("setup", help="[--link] [--source S] [--quiet] [--strict]: GithubMaster kept where hooks find it, python checked")
def setup(args: list) -> int:
    data = place.data()
    if "--link" in args:
        data.mkdir(parents=True, exist_ok=True)
        (data / "home.txt").write_text(place.CLONE.as_posix() + "\n", encoding="utf-8")
    if "--source" in args and args.index("--source") + 1 < len(args):
        data.mkdir(parents=True, exist_ok=True)
        (data / "source.txt").write_text(args[args.index("--source") + 1] + "\n", encoding="utf-8")
    wrong = _python_problem()
    if "--quiet" not in args:
        print(f"GithubMaster {place.VERSION} is kept at {place.home()}")
        print(f"  ! {wrong}. Fix: uv python install 3.12 --default   (then open a new terminal)" if wrong else "  python: ready")
        print("Next:\n  ghm init            set up a folder, step by step\n  ghm ready --all     the programs the pieces run")
    return 1 if wrong and "--strict" in args else 0


def backup(repo: Path, paths: list, why: str) -> Path | None:
    from engine import rehearsal
    return rehearsal.backup(repo, paths, why)


@verb("update", help="[--no-apply]: the clone pulled, then every tracked workspace brought up to date")
def update(args: list) -> int:
    target = place.home()
    if (target / ".git").exists():
        print(f"updating the clone at {target}")
        if subprocess.run(["git", "-C", str(target), "pull", "--ff-only"]).returncode:
            raise SystemExit("STOPPED: git could not update the clone (local changes, or another branch). Nothing else was run.")
    else:
        uv = shutil.which("uv")
        listed = subprocess.run([uv, "tool", "list"], capture_output=True, text=True).stdout if uv else ""
        source_file = place.data() / "source.txt"
        source = source_file.read_text(encoding="utf-8").strip() if source_file.is_file() else ""
        command = ([uv, "tool", "install", "--force", "--reinstall", source] if source else [uv, "tool", "upgrade", "githubmaster"]) \
            if "githubmaster" in listed else [sys.executable, "-m", "pip", "install", "--upgrade", source or "githubmaster"]
        print("updating the package: " + " ".join(command))
        if subprocess.run(command).returncode:
            raise SystemExit("STOPPED: the package could not be updated. Nothing else was run.")
    if "--no-apply" in args:
        return 0
    from verbs.fit import apply_to
    bad = 0
    for repo in ledger.known():
        if not ledger.is_workspace(repo):
            print(f"skipped {repo}: no stack or preset recorded there")
            continue
        saved = backup(repo, [repo / ".claude" / "settings.json", repo / ".claude" / "settings.local.json",
                              *(repo / ".claude" / "hooks").glob("*.py")], "update")
        print(f"\n{repo}" + (f"  (settings and hooks saved in {saved})" if saved else ""))
        try:
            code, _ = apply_to(repo, None, [], [])
        except SystemExit as stop:
            print(stop.code if isinstance(stop.code, str) else "", file=sys.stderr)
            code = 1
        bad += bool(code)
    print("UPDATE OK" if not bad else f"UPDATE: {bad} workspace(s) stopped; each says why above")
    return 1 if bad else 0
