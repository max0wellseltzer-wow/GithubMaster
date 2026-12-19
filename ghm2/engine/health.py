"""The examination: whether a workspace's pieces are present, current and running. Changes nothing.

faults(repo) runs a fixed sequence of examiners over one Exam (the workspace's settings, read once, with its
switchboard slots and start list read as the hooks they are). Each examiner returns fault lines, `<kind>  <what>`:

    nothing / broken / settings / off / differs / not run / missing / no limit / twice / preset / cloud / tool

A piece that ships no hook file (deny rules, templates) cannot be judged from outside.
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from engine import catalog, place, programs

BY_HAND = {"fractal_rules.py", "budget_count.py", "cache_lint.py", "changelog.py", "check_line.py", "chunk_store.py",
           "defs_map.py", "digests.py", "recall_probe.py", "skill_cap.py", "trigram_index.py", "guide_why.py",
           "guide_whyline.py", "fractal_helper.py", "fractal_vault.py"}
ELSEWHERE = {"first_bad.py": ".claude/skills/first-bad"}
RENAMED = {"session_guard.py": "guards/layout/guard.py"}
CORE = ("Bash", "Read", "Edit", "Write", "Grep", "Glob", "Task", "Agent", "ToolSearch")
SHELL_WORDS = ("cd", "echo", "exit", "true", "false", "test", "sh", "bash", "cmd", "powershell", "pwsh", "env")
KEPT = ".claude/hooks/kept-local.txt"


# ------------------------------------------------------------------ what GithubMaster ships

@lru_cache(maxsize=None)
def shipped() -> dict:
    """file name -> GithubMaster's copy, for every file a piece's installer copies (not install.py)."""
    merge = place.sdk("settings_merge")
    files = sorted(p for folder in merge.piece_folders(place.loadout()) for p in folder.glob("*.py"))
    return {path.name: path for path in files if path.name != "install.py"}


def source_of(path: Path) -> Path | None:
    if path.name in RENAMED:
        source = place.loadout() / RENAMED[path.name]
        first = lambda f: f.read_text(encoding="utf-8", errors="replace").lstrip().splitlines()[:1]  # noqa: E731
        return source if first(path) == first(source) else None
    return shipped().get(path.name)


def same(a: Path, b: Path) -> bool:
    return a.read_bytes().replace(b"\r\n", b"\n") == b.read_bytes().replace(b"\r\n", b"\n")


def fingerprint(source: Path) -> str:
    return hashlib.sha256(source.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:12]


def privates(hooks: Path) -> dict:
    note = hooks / "kept-local.txt"
    lines = note.read_text(encoding="utf-8", errors="replace").splitlines() if note.is_file() else []
    rows = (line.split(None, 2) for line in lines if line.strip() and not line.startswith("#"))
    return {parts[0]: parts[1] for parts in rows if len(parts) >= 2}


def gitfolder(repo: Path) -> Path | None:
    """The git folder whose hooks and config count for repo: .git itself, or a worktree's common folder."""
    dot = repo / ".git"
    if dot.is_dir():
        return dot
    try:
        pointer = dot.read_text(encoding="utf-8")
    except OSError:
        return None
    if "gitdir:" not in pointer:
        return None
    own = Path(pointer.split("gitdir:", 1)[1].strip())
    if not own.is_absolute():
        own = repo / own
    try:
        shared = (own / "commondir").read_text(encoding="utf-8").strip()
    except OSError:
        return own
    return (own / shared).resolve()


# ------------------------------------------------------------------ the exam: one workspace, read once

def enforced(repo: Path) -> list:
    return place.sdk("hookkit").hooks_in_force(repo)


def jsonfile(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig")) if path.is_file() else {}
    except (ValueError, OSError):
        return None


@dataclass
class Exam:
    repo: Path
    text: str = "{}"                  # .claude/settings.json as written
    parsed: dict = field(default_factory=dict)
    wired: str = ""                   # settings text plus the commands slots and the start list run
    runs: str = ""                    # all text that can run a copied hook file
    board_off: dict = field(default_factory=dict)
    itself: bool = False

    @property
    def hooks(self) -> Path:
        return self.repo / ".claude" / "hooks"

    def hook_files(self) -> list[Path]:
        return sorted(self.hooks.glob("*.py")) if self.hooks.is_dir() else []

    def entries(self) -> list:
        return [hook for groups in self.parsed.get("hooks", {}).values() if isinstance(groups, list) for group in groups
                if isinstance(group, dict) and isinstance(group.get("hooks"), list) for hook in group["hooks"]]


def boarded(repo: Path, parsed: dict) -> dict:
    """The settings with .claude/switchboard.json's slots (not off) read as the hooks they are."""
    board = jsonfile(repo / ".claude" / "switchboard.json")
    slots = board.get("slots") if isinstance(board, dict) else None
    if not board:
        return parsed
    hooks = {event: list(groups) for event, groups in parsed.get("hooks", {}).items() if isinstance(groups, list)}
    on_board = {event for event, groups in hooks.items()
                if re.search(r"switchboard\.py\\?\"? run " + re.escape(event) + r"\b", json.dumps(groups))}
    for slot in slots if isinstance(slots, list) else []:
        if (isinstance(slot, dict) and slot.get("event") in on_board and slot.get("mode", "on") != "off"
                and isinstance(slot.get("command"), str)):
            hook = {"type": "command", "command": slot["command"], "timeout": slot.get("timeout", 1800)}
            hooks[slot["event"]].append({"matcher": slot["matcher"], "hooks": [hook]} if slot.get("matcher") else {"hooks": [hook]})
    return {**parsed, "hooks": hooks}


def listed_starts(repo: Path, parsed: dict) -> dict:
    """The settings with .claude/startpack.txt's lines read as SessionStart hooks, when the start list runs."""
    if not isinstance(parsed, dict) or not isinstance(parsed.get("hooks"), dict):
        return parsed
    hooks = parsed["hooks"]
    starts = list(hooks.get("SessionStart", []))
    extra = [row["command"] for row in enforced(repo) if row["source"] == "startpack.txt"]
    if not extra or "cache_startpack.py" not in json.dumps(starts):
        return parsed
    starts += [{"hooks": [{"type": "command", "command": command, "timeout": 1800}]} for command in extra]
    return dict(parsed, hooks=dict(hooks, SessionStart=starts))


def graph_server(repo: Path) -> str:
    data = jsonfile(Path.home() / ".claude.json")
    projects = data.get("projects") if isinstance(data, dict) and isinstance(data.get("projects"), dict) else {}
    mine = projects.get(Path(repo).resolve().as_posix()) or {}
    servers = mine.get("mcpServers") if isinstance(mine, dict) else None
    return " graph_serve" if "graphify.serve" in json.dumps(servers or {}) else ""


def open_exam(repo: Path) -> Exam | list:
    if not (repo / ".claude").is_dir():
        return [f"nothing     {repo} has no .claude folder: it is not a workspace, or the path is wrong"]
    settings = repo / ".claude" / "settings.json"
    exam = Exam(repo)
    exam.text = settings.read_text(encoding="utf-8-sig", errors="replace") if settings.is_file() else "{}"
    try:
        parsed = json.loads(exam.text)
    except ValueError:
        parsed = None
    if not isinstance(parsed, dict) or not isinstance(parsed.get("hooks", {}), dict):
        return ["broken      .claude/settings.json does not parse as settings, so no hook in it runs"]
    force = enforced(repo)
    slots = "\n".join(row["command"] for row in force if row["source"] == "switchboard.json")
    starts = "\n" + "\n".join(row["command"] for row in force if row["source"] == "startpack.txt")
    exam.wired = exam.text + "\n" + slots + starts
    exam.parsed = boarded(repo, parsed)
    others = (repo / "config" / "checks.txt", repo / ".mcp.json", repo / ".claude" / "settings.local.json",
              repo / ".claude" / "briefs.json")
    exam.runs = (exam.text if settings.is_file() else "") + "".join(
        p.read_text(encoding="utf-8-sig", errors="replace") for p in others if p.is_file()) + graph_server(repo) + slots + starts
    board = jsonfile(repo / ".claude" / "switchboard.json")
    slot_list = board.get("slots", []) if isinstance(board, dict) else []
    exam.board_off = {str(s.get("command", "")): str(s.get("id", s.get("event", "?"))) for s in slot_list
                      if isinstance(s, dict) and s.get("mode") == "off"} if isinstance(slot_list, list) else {}
    exam.itself = repo == place.home() or all((repo / n).is_file() for n in ("workshop/bench/checkupGHM.py", "loadout/doctorGHM.py"))
    return exam


# ------------------------------------------------------------------ examiners, in the order faults are told

def shape(text: str, where: str = ".claude/settings.json") -> list[str]:
    twice: list = []

    def pairs(items: list) -> dict:
        counts: dict = {}
        for key, _ in items:
            counts[key] = counts.get(key, 0) + 1
        twice.extend(sorted(key for key, n in counts.items() if n > 1 and key not in twice))
        return dict(items)

    try:
        parsed = json.loads(text, object_pairs_hook=pairs)
    except ValueError:
        return []
    deny = (parsed.get("permissions") or {}).get("deny") or [] if isinstance(parsed, dict) else []
    cut = [tool for tool in CORE if tool in deny]
    return ([f"settings    {where} names {', '.join(map(repr, twice))} twice in one place: JSON keeps the last, the first never runs"] * bool(twice)
            + [f"settings    {where} denies {', '.join(cut)}: no session can work without them"] * bool(cut))


def hooks_disabled(exam: Exam) -> list[str]:
    out = []
    for where, path in ((".claude/settings.json", exam.repo / ".claude" / "settings.json"),
                        (".claude/settings.local.json", exam.repo / ".claude" / "settings.local.json"),
                        ("~/.claude/settings.json", Path.home() / ".claude" / "settings.json")):
        held = jsonfile(path)
        if isinstance(held, dict) and held.get("disableAllHooks") is True:
            out.append(f"off         {where} sets disableAllHooks: no hook runs, so no piece here works")
    return out


def unrun(path: Path, runs: str) -> bool:
    if path.name in BY_HAND:
        return False
    whole = re.compile(r"(?<![\w.])" + re.escape(path.stem) + r"(?![\w])")
    if whole.search(runs):
        return False
    siblings = (other for other in path.parent.glob("*.py") if other != path)
    return all(not whole.search(other.read_text(encoding="utf-8", errors="replace")) for other in siblings)


def hook_copies(exam: Exam) -> list[str]:
    out, kept, root = [], privates(exam.hooks), place.loadout()
    for path in exam.hook_files():
        source = source_of(path)
        if not source:
            continue
        rel = source.relative_to(root).as_posix()
        if not same(path, source):
            merged = kept.get(path.name)
            if merged is None:
                out.append(f"differs     {path.name} is not the copy GithubMaster holds ({rel})")
            elif merged != fingerprint(source):
                out.append(f"differs     {path.name} keeps local edits on an older GithubMaster copy: merge GithubMaster's newer "
                           f"one ({rel}) in, then update {KEPT}")
        if unrun(path, exam.runs):
            ids = [ident for command, ident in exam.board_off.items() if not unrun(path, command)]
            installer = source.parent / "install.py"
            wire = f" (wire it: python {installer.relative_to(place.home()).as_posix()} <repo>)" if installer.is_file() else ""
            out.append(f"off         {path.name} is installed and its switchboard slot is switched off ({', '.join(ids)}): "
                       f"`switchboard.py on <id>` runs it again" if ids else
                       f"not run     {path.name} is installed and nothing runs it{wire}")
    return out


def project_paths(exam: Exam) -> list[str]:
    names = sorted(set(re.findall(r"\$CLAUDE_PROJECT_DIR/([^\"\\\s]+)", exam.wired)))
    return [f"broken      a hook runs {name}, which is not there" for name in names if not (exam.repo / name).is_file()]


def recorded_pieces(exam: Exam) -> list[str]:
    record, out, root = catalog.Record.read(exam.repo), [], place.loadout()
    for row in catalog.lineup(record.stacks, record.extra, record.without):
        out += [f"missing     {path.name} ({row.piece}, {row.source})" for path in sorted((root / row.piece).glob("*.py"))
                if path.name != "install.py" and not (exam.repo / ELSEWHERE.get(path.name, ".claude/hooks") / path.name).is_file()]
    return out


def not_commands(exam: Exam) -> list[str]:
    return [f"broken      a hook in the settings is not a command: {str(hook)[:60]}" for hook in exam.entries()
            if not isinstance(hook, dict) or not (isinstance(hook.get("command"), str)
                                                  or hook.get("type") == "http" and isinstance(hook.get("url"), str))]


def whole_paths(exam: Exam) -> list[str]:
    root = r"[A-Za-z]:/" if os.name == "nt" else "/"
    named = re.compile(r"(?<![\w$/])" + (r"[A-Za-z]:/" if os.name == "nt" else "/") + r"[^\"'\s]+\.py\b")
    quoted = re.compile(r"\"(" + root + r"[^\"]*\.py)\"")
    commands = [hook["command"] for hook in exam.entries() if isinstance(hook, dict) and isinstance(hook.get("command"), str)]
    found = {name for c in commands for name in quoted.findall(c) + named.findall(quoted.sub(" ", c))}
    return [f"broken      a hook runs {name}, which is not there" for name in sorted(found) if not Path(name).is_file()]


def limits(exam: Exam) -> list[str]:
    bare = [hook["command"][-40:] for hook in exam.entries()
            if isinstance(hook, dict) and isinstance(hook.get("command"), str) and "timeout" not in hook]
    return [f"no limit    {len(bare)} hooks have no time limit, first: ...{bare[0]}"] if bare else []


def dead(exam: Exam) -> list[str]:
    out, table = [], programs.programs()
    for hook in exam.entries():
        command = hook.get("command") if isinstance(hook, dict) else None
        words = shlex.split(command, posix=True) if isinstance(command, str) else []
        words = [w for w in words if not re.fullmatch(r"[A-Za-z_]\w*=.*", w)][:1]
        if words and re.fullmatch(r"[A-Za-z][\w.+-]*", words[0]) and words[0] not in table \
                and not shutil.which(words[0]) and words[0] not in SHELL_WORDS:
            out.append(f"broken      a hook starts {words[0]}, which is not a program on this PC: it fails at every call")
    for path in exam.hook_files():
        if not re.search(r"(?<![\w.])" + re.escape(path.stem) + r"(?![\w])", exam.runs):
            continue
        try:
            ast.parse(path.read_text(encoding="utf-8-sig", errors="replace"))
        except (SyntaxError, ValueError, RecursionError) as error:
            out.append(f"broken      {path.name} does not parse ({str(error)[:60]}): it fails at every call")
    return sorted(set(out))


def _hook_rows(settings) -> list:
    """(event, matcher or '*', command) for every hook a settings dict holds, however oddly it is shaped."""
    rows = []
    hooks = settings.get("hooks") if isinstance(settings, dict) else None
    for event, groups in (hooks or {}).items():
        for group in groups if isinstance(groups, list) else []:
            if not isinstance(group, dict):
                continue
            for hook in group.get("hooks") or []:
                if isinstance(hook, dict):
                    rows.append((event, group.get("matcher") or "*", hook.get("command")))
    return rows


def hookset(settings: dict, skip: set = frozenset()) -> set:
    """(event, matcher, the .py a hook runs or its command) for every hook not in skip."""
    out = set()
    for event, matcher, command in _hook_rows(settings):
        if isinstance(command, str) and (event, matcher, command) not in skip:
            script = re.search(r"([\w.+-]+\.py)\b", command)
            out.add((event, matcher, script.group(1) if script else " ".join(command.split())))
    return out


def exact(settings: dict) -> set:
    return set(_hook_rows(settings))


def doubled(exam: Exam) -> list[str]:
    parsed = listed_starts(exam.repo, exam.parsed)
    mine, out = hookset(parsed), []
    for where, path in ((".claude/settings.local.json", exam.repo / ".claude" / "settings.local.json"),
                        ("~/.claude/settings.json", Path.home() / ".claude" / "settings.json")):
        other = jsonfile(path)
        if other is None:
            continue
        for event, matcher, name in sorted(mine & hookset(other, exact(parsed))):
            out.append(f"twice       {event} ({matcher}) runs {name} from .claude/settings.json and from {where}")
    return out


def preset(exam: Exam) -> list[str]:
    record = exam.repo / ".claude" / "preset.txt"
    name = record.read_text(encoding="utf-8", errors="replace").splitlines()[:1] if record.is_file() else []
    if not name or not name[0].strip():
        return []
    from engine.tools import presetmod
    try:
        presetmod().preset_path(name[0].strip())
        return []
    except SystemExit as error:
        return [f"preset      .claude/preset.txt names {name[0].strip()}: {error}. No apply of it can run"]


def cloud(exam: Exam) -> list[str]:
    if not exam.itself or os.environ.get("CLAUDE_CODE_REMOTE") != "true":
        return []
    folder = gitfolder(exam.repo)
    if not folder:
        return []
    try:
        got = json.loads((folder / "cloudGHM.json").read_text(encoding="utf-8"))
    except OSError:
        return ["cloud       the cloud setup left no receipt: the environment's setup script did not run loadout/cloudGHM.py. "
                "Its one line is in cloudGHM.py's docstring"]
    except ValueError:
        return ["cloud       the cloud setup's receipt (.git/cloudGHM.json) does not parse"]
    if not isinstance(got, dict):
        return ["cloud       the cloud setup's receipt (.git/cloudGHM.json) is not a JSON object"]
    record = exam.repo / ".claude" / "preset.txt"
    named = (record.read_text(encoding="utf-8", errors="replace").splitlines() or [""])[0].strip() if record.is_file() else ""
    out = []
    if named and got.get("preset") != named and (got.get("preset") or not got.get("cut")):
        fix = "`python3 -B loadout/cloudGHM.py .` applies it now; the next session starts with it"
        head = str(got.get("head") or "")
        try:
            now = subprocess.run(["git", "-C", str(exam.repo), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=10).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            now = ""
        if head and now and head != now:
            out.append((f"cloud       the cloud setup ran at commit {head[:8]}, an older checkout than this one ({now[:8]}): it "
                        f"applied {got.get('preset')}, and .claude/preset.txt names {named} now. {fix}")[:400])
        else:
            out.append((f"cloud       the cloud setup applied {got.get('preset')}, and .claude/preset.txt names {named}: "
                        f"{got.get('told', '')}"[:300] + f". {fix}"))
    if got.get("cut"):
        out.append(f"cloud       the cloud setup was cut during '{got['cut']}' (stopped from outside, its time limit most likely): "
                   "that step and every one after it did not finish. `python3 -B loadout/cloudGHM.py <folder>` runs them now")
    why = got.get("why") if isinstance(got.get("why"), dict) else {}
    return out + [f"cloud       the cloud setup failed a step: {step}" + (f" ({why[step]})" if why.get(step) else "")
                  for step in got.get("failed") or []]


def programs_used(exam: Exam) -> list[str]:
    out, wired = [], exam.wired
    if "rtk_guard.py" in wired and not (shutil.which("rtk") and "rtk hook claude" in wired):
        out.append("tool        RTK is off: rtk is not installed, or `rtk hook claude` is not among the hooks")
    if shutil.which("hc") and "herdr_guard.py" not in wired:
        out.append("tool        herdr-core (hc) is on this PC and nothing here guards it: `hc exec` runs any command "
                   "unasked (guards/herdr/herdr.verbs)")
    graph = exam.repo / "graphify-out" / "graph.json"
    if "graph_fresh.py" not in wired and not graph.is_file():
        return out
    merge = place.sdk("settings_merge")
    folder = str(merge.find_piece("graphify.base", place.loadout()))
    if folder not in sys.path:
        sys.path.insert(0, folder)
    import graph_fresh
    built = int(graph.stat().st_mtime) if graph.is_file() else 0
    asks = (("log", f"--since=@{built}", *graph_fresh.CHANGED), ("rev-parse", "--git-path", "hooks"))
    jobs = [subprocess.Popen(["git", "-C", str(exam.repo), *a], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             text=True, encoding="utf-8", errors="replace") for a in asks]
    names, hooks_at = [job.communicate()[0].strip() for job in jobs]
    if not shutil.which("graphify"):
        out.append("tool        graphify is not installed")
    elif not graph.is_file() or graph_fresh.code_in(names):
        out.append("tool        the code graph is missing, or a commit newer than it changed code")
    hook = exam.repo / (hooks_at or ".git/hooks") / "post-commit"
    if "graphify" not in (hook.read_text(encoding="utf-8", errors="replace") if hook.is_file() else ""):
        out.append("tool        git does not run graphify's rebuild after a commit")
    refused = exam.repo / "graphify-out" / ".fresh.refused"
    if refused.is_file():
        out.append("tool        the code graph's last rebuild failed: " + refused.read_text(encoding="utf-8", errors="replace")[:120])
    return out


EXAMINERS = (lambda e: shape(e.text), hooks_disabled, hook_copies, project_paths, recorded_pieces, not_commands,
             whole_paths, limits, dead, doubled, preset, cloud, programs_used)


def faults(repo: Path) -> list[str]:
    repo = Path(repo)
    exam = open_exam(repo)
    if isinstance(exam, list):
        return exam
    checkup = None
    if exam.itself:                   # GithubMaster itself also gets its own checkup, the examined checkout's own
        sys.path.insert(0, str(repo / "workshop" / "bench"))
        import checkupGHM as checkup
        checkup.ask()
    out = [line for examiner in EXAMINERS for line in examiner(exam)]
    return out + (checkup.faults() if checkup else [])
