"""dietGHM: what GithubMaster costs a session, as a ceiling nothing may pass: every byte it tells Claude, every hook it
starts, every tool and limit that keeps a definition or an output small. No session, no tokens.

    python -B workshop/bench/dietGHM.py                    the default preset, moment by moment: hooks started, processor
                                                           time, bytes told to Claude, against the ceiling
    python -B workshop/bench/dietGHM.py show NAME          another preset, `stack:NAME` or one piece (`trim.pointer`)
    python -B workshop/bench/dietGHM.py --in FOLDER        a workspace as it is (its hooks run there: use a copy)
    python -B workshop/bench/dietGHM.py check              the gate: exit 1 names each piece that grew, at which moment, by
                                                           how much. The default, and every piece changed since master
    python -B workshop/bench/dietGHM.py update             write what is true now; a default that grew is REFUSED
    python -B workshop/bench/dietGHM.py update --raise "WHY"   the only way up: the reason is kept in the ledger
    python -B workshop/bench/dietGHM.py wire [NAME]        what the real Claude Code sends, bare beside NAME, read by
                                                           wire_stub's local server: no login, nothing reaches the API
    python -B workshop/bench/dietGHM.py --selftest         its own proof, then `check`: this is how the gate runs it

Max, 2026-12-26: "You MUST not cause GHM to stop or be worse at saving on tokens, context, claude weekly usage, and byte
expenditure from claude/anthropic". The ledger (diet/ledger.json) holds that line. It is one made-up day in one small repo
(DAY): a start, a prompt, reads, edits, commands, a failure, a stop, a compaction, the end, the next start. Each hook the
settings wire is started as Claude Code would start it, in order, in one session.
What counts as told: context text, a refusal's reason, a block's reason, text put in place of an output. What the owner
alone sees (systemMessage) is free. Beside the hooks: skill and agent listings, rules, CLAUDE.md, the denied tools (a tool
that comes back brings its definition: Agent's is about 5,000 characters) and the limits on what one read or call returns.
speedGHM holds the seconds and benchGHM --startgate the start text of a dozen presets; this holds the rest of the day.
Processor time is shown and never judged: it is the machine's. The parts that are judged are the same on every machine.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LOADOUT = ROOT / "loadout"
LEDGER = HERE / "diet" / "ledger.json"
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(LOADOUT), str(LOADOUT / "presets")]
import settings_merge  # noqa: E402
from benchGHM import event_payload, hook_argv, model_skills, skill_bytes  # noqa: E402

FILES = {"README.md": "# shop\n\nA small shop.\n", "CLAUDE.md": "# rules\n", "src/shop.py": "def total(prices):\n    return sum(prices)\n",
         "tests/test_shop.py": "from src.shop import total\n\n\ndef test_total():\n    assert total([1, 2]) == 3\n"}
SHOP, OK = "src/shop.py", {"stdout": "README.md\nsrc\ntests", "stderr": "", "interrupted": False, "isImage": False}
# One day: (moment, event, tool, what differs from benchGHM's plain event). Ordinary work, so a piece that speaks here speaks always.
DAY = (
    ("start", "SessionStart", "", {"source": "startup"}),
    ("prompt", "UserPromptSubmit", "", {"prompt": "add a discount to total() and test it"}),
    ("before Read", "PreToolUse", "Read", {"tool_input": {"file_path": SHOP}}),
    ("after Read", "PostToolUse", "Read", {"tool_input": {"file_path": SHOP}, "tool_response": {"type": "text", "file": {"filePath": SHOP, "content": FILES[SHOP], "numLines": 2, "startLine": 1, "totalLines": 2}}}),
    ("before Grep", "PreToolUse", "Grep", {"tool_input": {"pattern": "total"}}),
    ("after Grep", "PostToolUse", "Grep", {"tool_input": {"pattern": "total"}, "tool_response": {"mode": "files_with_matches", "filenames": [SHOP], "numFiles": 1}}),
    ("before Edit", "PreToolUse", "Edit", {"tool_input": {"file_path": SHOP, "old_string": "sum(prices)", "new_string": "sum(prices) * 1"}}),
    ("after Edit", "PostToolUse", "Edit", {"tool_input": {"file_path": SHOP, "old_string": "sum(prices)", "new_string": "sum(prices) * 1"}, "tool_response": {"filePath": SHOP}}),
    ("before Write", "PreToolUse", "Write", {"tool_input": {"file_path": "src/note.py", "content": "RATE = 1\n"}}),
    ("after Write", "PostToolUse", "Write", {"tool_input": {"file_path": "src/note.py", "content": "RATE = 1\n"}, "tool_response": {"type": "create", "filePath": "src/note.py"}}),
    ("before Bash", "PreToolUse", "Bash", {"tool_input": {"command": "ls"}}),
    ("after Bash", "PostToolUse", "Bash", {"tool_input": {"command": "ls"}, "tool_response": OK}),
    ("a failed Bash", "PostToolUseFailure", "Bash", {"tool_input": {"command": "cat nosuch"}, "error": "cat: nosuch: No such file or directory"}),
    ("stop", "Stop", "", {"last_assistant_message": "total() takes a discount now."}),
    ("before a compaction", "PreCompact", "", {"trigger": "auto"}),
    ("after a compaction", "PostCompact", "", {"trigger": "auto"}),
    ("start after it", "SessionStart", "", {"source": "compact"}),
    ("end", "SessionEnd", "", {"reason": "other"}),
    ("the next start", "SessionStart", "", {"source": "startup", "session_id": "diet-2"}),
)
ASLEEP = re.compile(r'\[ -z "\$(\w+)" \] \|\| ')      # settings_merge.ASLEEP
MATCHED = {"SessionStart": "source", "PreCompact": "trigger", "PostCompact": "trigger", "SessionEnd": "reason"}


# ------------------------------------------------------------------------------------------------ one workspace, one day

def told(event: str, code: int, out: str, err: str) -> str:
    """The part of a hook's answer that Claude reads (hooks reference: exit codes and JSON fields)."""
    if code == 2:
        return err if event not in ("SessionStart", "SessionEnd", "PreCompact") else ""
    if code:
        return ""
    try:
        said = json.loads(out) if out.lstrip().startswith("{") else None
    except ValueError:
        said = None
    if not isinstance(said, dict):
        return out if event in ("SessionStart", "UserPromptSubmit") else ""
    own = said.get("hookSpecificOutput") if isinstance(said.get("hookSpecificOutput"), dict) else {}
    parts = [own.get("additionalContext"), own.get("permissionDecisionReason") if own.get("permissionDecision") == "deny" else None,
             said.get("reason") if said.get("decision") == "block" else None]
    for key in ("updatedToolOutput", "updatedMCPToolOutput"):
        if key in own:
            parts.append(own[key] if isinstance(own[key], str) else json.dumps(own[key]))
    return "\n".join(part for part in parts if isinstance(part, str))


def wired(repo: Path) -> dict:
    """{event: [(matcher, command)]} of settings.json and settings.local.json, the two a session in the folder reads."""
    out: dict = {}
    for name in ("settings.json", "settings.local.json"):
        page = repo / ".claude" / name
        held = json.loads(page.read_text(encoding="utf-8-sig")).get("hooks") if page.is_file() else None
        for event, groups in (held or {}).items():
            out.setdefault(event, []).extend((group.get("matcher") or "", hook["command"]) for group in groups
                                             for hook in group.get("hooks", []) if hook.get("command"))
    return out


def hears(matcher: str, value: str) -> bool:
    return matcher in ("", "*") or bool(re.fullmatch(matcher, value))


def ledger_name(command: str) -> str:
    """The hook's name in the ledger: its script's (no two hook files share one), or its first word."""
    found = re.findall(r"([\w.+-]+)\.(?:py|sh|js)\b", command)
    return found[-1] if found else (command.split() or ["?"])[0]


def placed(text: str, *folders) -> str:
    """The text with these folders' paths (and where a link in them leads) read as <at>: a longer temp folder is no growth.
    The home folder too: Deck names its own launcher's, and that line grew with the gate's temp folder (2027-01-01)."""
    forms = {form for folder in map(Path, folders) if folder.is_absolute() for at in (folder, folder.resolve()) for form in (str(at), at.as_posix())}
    for form in sorted(forms - {"/"}, key=len, reverse=True):
        text = text.replace(form, "<at>")
    return text


def day(repo: Path, home: dict | None = None, heard: list | None = None) -> dict:
    """{moment: {hook: [times started, bytes told, processor ms]}} for one DAY in the folder. `heard` is filled with each
    hook's whole answer (moment, hook, exit code, stdout, stderr): lensproofGHM compares two workspaces by it."""
    repo = repo.resolve()
    hooks, out = wired(repo), {}
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "GHM_OWNER"))}
    env.update(CLAUDE_PROJECT_DIR=repo.as_posix(), CLAUDECODE="1", CLAUDE_CODE_SESSION_ID="diet-1", **(home or {}))   # as the CLI hands them (2.1.358)
    script = repo.parent / "diet-transcript.jsonl"
    script.write_text("", encoding="utf-8")
    for moment, event, tool, more in DAY:
        put = {**event_payload(repo, event, tool), "session_id": "diet-1", "transcript_path": script.as_posix(), "tool_use_id": "t1", **more}
        given = dict(put["tool_input"])
        if "file_path" in given:
            given["file_path"] = str(repo / given["file_path"])
        put["tool_input"] = given
        if not tool:
            put.pop("tool_input"), put.pop("tool_name")
        if moment == "after Edit":
            page = repo / SHOP
            page.write_text(page.read_text(encoding="utf-8").replace("sum(prices)", "sum(prices) * 1", 1), encoding="utf-8")
        if moment == "after Write":
            (repo / "src" / "note.py").write_text("RATE = 1\n", encoding="utf-8")
        row = out.setdefault(moment, {})
        for matcher, command in hooks.get(event, []):
            if not hears(matcher, tool or str(put.get(MATCHED.get(event, ""), ""))):
                continue
            line = command.replace("${CLAUDE_PROJECT_DIR}", repo.as_posix()).replace("$CLAUDE_PROJECT_DIR", repo.as_posix())
            began = spent()
            done = subprocess.run(hook_argv(line), input=json.dumps(put), capture_output=True, text=True, encoding="utf-8",
                                  errors="replace", cwd=repo, env=env, timeout=300)
            text = told(event, done.returncode, done.stdout, done.stderr)
            if heard is not None:
                heard.append((moment, ledger_name(command), done.returncode, done.stdout, done.stderr))
            text = placed(text, repo, LOADOUT.parent, *(value for key, value in (home or {}).items() if key != "PATH"))
            cell = row.setdefault(ledger_name(command), [0, 0, 0])
            sleeper = ASLEEP.match(command)                       # its setting is off: the shell ended the line, no program started
            cell[0], cell[1], cell[2] = cell[0] + (not (sleeper and not env.get(sleeper[1]))), cell[1] + len(text.strip().encode("utf-8")), cell[2] + round((spent() - began) * 1000)
    script.unlink(missing_ok=True)
    return out


def spent() -> float:
    """Processor seconds of every program finished so far; wall seconds on Windows, which does not say."""
    try:
        import resource
    except ImportError:
        return time.perf_counter()
    used = resource.getrusage(resource.RUSAGE_CHILDREN)
    return used.ru_utime + used.ru_stime


def standing(repo: Path) -> dict:
    """What is there without any hook: listings and pages in bytes, the tools denied whole, the limits set."""
    page = lambda path: len(path.read_bytes().replace(b"\r\n", b"\n")) if path.is_file() else 0  # noqa: E731
    heads = [match.group(1) for path in sorted((repo / ".claude" / "agents").glob("*.md"))
             if (match := re.match(r"\A\ufeff?---\r?\n(.*?)\n---", path.read_text(encoding="utf-8", errors="replace"), re.S))]
    denied, limits = set(), {}
    for name in ("settings.json", "settings.local.json"):
        file = repo / ".claude" / name
        held = json.loads(file.read_text(encoding="utf-8-sig")) if file.is_file() else {}
        denied |= {rule for rule in held.get("permissions", {}).get("deny", []) if re.fullmatch(r"\w+", rule)}
        limits.update({key: str(value) for key, value in held.get("env", {}).items() if re.search(r"MAX|LIMIT|TOOL_SEARCH|DISABLE", key)})
        limits.update({key: str(held[key]) for key in ("skillListingBudgetFraction", "skillListingMaxDescChars") if key in held})
    return {"bytes": {"skills": sum(skill_bytes(head) for head in model_skills(repo).values()),
                      "agents": sum(skill_bytes(head) for head in heads),
                      "rules": sum(page(p) for p in (repo / ".claude" / "rules").glob("*.md") if not re.match(rb"\A(\xef\xbb\xbf)?---\r?\n(.*?\n)?paths:", p.read_bytes(), re.S)),
                      "CLAUDE.md": page(repo / "CLAUDE.md") + page(repo / ".claude" / "CLAUDE.md") - len(FILES["CLAUDE.md"])},
            "denied": sorted(denied), "limits": dict(sorted(limits.items()))}


def folder(tmp: Path) -> Path:
    repo = tmp / "shop"
    for rel, text in FILES.items():
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text, encoding="utf-8")
    commit(repo, "init")
    return repo


def commit(repo: Path, why: str) -> None:
    who = {**settings_merge.unsigned(), "GIT_AUTHOR_DATE": "2026-01-01T00:00:00Z", "GIT_COMMITTER_DATE": "2026-01-01T00:00:00Z", **{f"GIT_{role}_{part}": "t@t.invalid" for role in ("AUTHOR", "COMMITTER") for part in ("NAME", "EMAIL")}}
    for args in (["init", "-q", "--template="], ["config", "core.autocrlf", "false"], ["config", "core.safecrlf", "false"], ["add", "-A"], ["commit", "-qm", why, "--no-verify"]):
        subprocess.run(["git", "-c", "core.hooksPath=" + (repo.parent / "no-hooks").as_posix(), *args], cwd=repo, env=who, capture_output=True)     # a machine's own post-commit would draw its map here


def put_on(name: str, repo: Path, home: dict, loadout: Path = LOADOUT) -> str:
    """Install a preset, `stack:NAME` or one piece; "" or why not. A piece that needs another first gets it. `loadout`:
    from another GithubMaster, a small one (lensproofGHM)."""
    preset = loadout / "presets"
    if name.startswith("stack:"):
        command = [str(loadout / "applyGHM.py"), str(repo), name[6:]]
    elif any(preset.rglob(f"{name}.json")):
        command = [str(preset / "presetGHM.py"), "apply", name, str(repo)]
    else:
        try:
            command = [str(settings_merge.find_piece(name, loadout) / "install.py"), str(repo)]
        except LookupError as error:
            return str(error).partition(" under ")[0]
    for _ in range(4):
        done = subprocess.run([sys.executable, "-B", *command], capture_output=True, text=True, encoding="utf-8", errors="replace",
                              stdin=subprocess.DEVNULL, timeout=300, env={**os.environ, **home})
        said = done.stdout + done.stderr
        needs = re.search(r"needs (\S+) installed first", said) if done.returncode else None
        if not needs:
            break
        put_on(needs[1].strip(".,`'"), repo, home, loadout)
    return "" if not done.returncode else (said.strip().splitlines() or ["no output"])[-1][:600]      # whole: the path in it is longer on some machines


def path_with_graphify(folder: Path) -> str:
    """PATH, with a silent graphify at its end: where the real one is not installed (GitHub's machines) the graph's hook
    says so at every start, and that line is the machine's, not the piece's (2027-01-02: 98 bytes called growth)."""
    folder.mkdir()
    (folder / "graphify").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8", newline="\n")
    (folder / "graphify").chmod(0o755)
    (folder / "graphify.cmd").write_text("@exit /b 0\n", encoding="utf-8")
    return os.pathsep.join(filter(None, (os.environ.get("PATH"), str(folder))))


def measured(name: str) -> dict:
    """{"day", "standing"} of a preset, stack or piece in a fresh repo, or {"refused": why}."""
    with tempfile.TemporaryDirectory(prefix="diet-", ignore_cleanup_errors=True) as tmp:
        repo, own = folder(Path(tmp)), Path(tmp) / "home"      # a home of its own: this PC's notes and lists are not the pieces' cost
        own.mkdir()
        home = {"HOME": str(own), "USERPROFILE": str(own), "GHM_DATA": str(own / ".githubmaster"), "PATH": path_with_graphify(Path(tmp) / "bin")}
        why = put_on(name, repo, home)
        if why:
            return {"refused": why.replace(str(Path(tmp)), "<at>")}
        commit(repo, "pieces")
        return {"day": day(repo, home), "standing": standing(repo)}


# ------------------------------------------------------------------------------------------------------------ the ledger

def judged(got: dict) -> dict:
    """What the ledger keeps: the same on every machine, so no milliseconds, and no moment where nothing starts."""
    if "refused" in got:
        return got
    return {"day": {moment: {hook: cell[:2] for hook, cell in sorted(row.items())} for moment, row in got["day"].items() if row},
            "standing": got["standing"]}


def grew(was: dict, now: dict) -> list[str]:
    """Each way `now` costs a session more than `was`, naming the hook. A moment that costs no more in all is no growth:
    two hooks made one, or a text that moved from one to the other, pass."""
    out = []
    if "refused" in now or "refused" in was:
        if re.search(r"needs [\w-]+ installed first", now.get("refused", "")):      # no dot in the name: not one of our pieces
            return []                # a tool this machine does not have (rtk on GitHub's) says nothing about the piece
        return [f"no longer installs: {now['refused']}"] if "refused" in now and "refused" not in was else []
    for moment, row in now["day"].items():
        old = was["day"].get(moment, {})
        for at, word in ((0, "hook starts"), (1, "bytes told to Claude")):
            before, after = sum(cell[at] for cell in old.values()), sum(cell[at] for cell in row.values())
            if after > before:
                more = [f"{hook} {old.get(hook, [0, 0])[at]} -> {cell[at]}" for hook, cell in row.items() if cell[at] > old.get(hook, [0, 0])[at]]
                out.append(f"{moment}: {before} -> {after} {word} ({', '.join(more)})")
    for part, size in now["standing"]["bytes"].items():
        if size > was["standing"]["bytes"].get(part, 0):
            out.append(f"every start: {part} {was['standing']['bytes'].get(part, 0)} -> {size} bytes")
    back = sorted(set(was["standing"]["denied"]) - set(now["standing"]["denied"]))
    out += [f"every request: the definition of {', '.join(back)} comes back (no longer denied)"] * bool(back)
    for key, value in was["standing"]["limits"].items():
        new = now["standing"]["limits"].get(key)
        number = lambda text: float(text) if re.fullmatch(r"\d+(\.\d+)?", text or "") else None  # noqa: E731
        if new is None or (new != value and (number(new) is None or number(value) is None or number(new) > number(value))):
            out.append(f"the limit {key} went {value} -> {new or 'gone'}")
    return out


def totals(got: dict) -> tuple[int, int, int]:
    cells = [cell for row in got["day"].values() for cell in row.values()]
    return sum(c[0] for c in cells), sum(c[1] for c in cells) + sum(got["standing"]["bytes"].values()), sum((c + [0])[2] for c in cells)


def default() -> str:
    import everywhereGHM
    return everywhereGHM.DEFAULT


def ledger() -> dict:
    return json.loads(LEDGER.read_text(encoding="utf-8")) if LEDGER.is_file() else {"default": {}, "pieces": {}, "raised": []}


def write(book: dict) -> None:
    """One line a moment and one a piece, sorted: two branches that touch different pieces merge."""
    row = lambda value: json.dumps(value, ensure_ascii=False, sort_keys=True)  # noqa: E731
    top = book["default"]
    lines = ["{", f' "default": {{"name": {row(top["name"])}, "standing": {row(top["standing"])}, "day": {{',
             ",\n".join(f"  {row(moment)}: {row(cells)}" for moment, cells in top["day"].items()), " }},", ' "pieces": {',
             ",\n".join(f"  {row(name)}: {row(book['pieces'][name])}" for name in sorted(book["pieces"])), " },",
             ' "raised": [' + ",".join("\n  " + row(r) for r in book["raised"]) + ("\n ]" if book["raised"] else "]"), "}"]
    LEDGER.parent.mkdir(exist_ok=True)
    settings_merge.swap_in(LEDGER, "\n".join(lines) + "\n")
    json.loads(LEDGER.read_text(encoding="utf-8"))


def pieces_changed() -> list[str]:
    import strainGHM
    homes = [path for paths in settings_merge._pieces(LOADOUT).values() for path in paths]
    kit = "loadout/kits/hookkit.py"                       # shared by all: the default's day already runs through it
    return sorted({home.name for home in strainGHM.touched([p for p in strainGHM.changed() if p != kit], homes)})


def many(names: list[str]) -> dict:
    with ThreadPoolExecutor(min(4, os.cpu_count() or 2)) as pool:
        return dict(zip(names, map(judged, pool.map(measured, names))))


def calmer(was: dict, now: dict, measure=None) -> dict:
    """{name: its second day} for each name whose first day cost more than the ledger says and whose second did not."""
    loud = [name for name, row in was.items() if row and grew(row, now[name])]
    later = (measure or many)(loud) if loud else {}
    return {name: later[name] for name in loud if not grew(was[name], later[name])}


def check(book: dict | None = None, now: dict | None = None, changed: list | None = None) -> list[str]:
    """The faults, each a sentence that names the piece and the growth."""
    book = ledger() if book is None else book
    changed = pieces_changed() if changed is None else changed
    again = now is None
    now = many([default(), *changed]) if now is None else now
    if again:                 # growth counts when a second day shows it too: on a busy machine Deck says once which slow part it set aside
        now.update(calmer({default(): book["default"], **{n: book["pieces"].get(n) for n in changed}}, now))
    top = now[default()]
    bad = [f"{default()} (the default, in every session): {line}" for line in grew(book["default"], top)] if book["default"] else ["no ledger yet"]
    for name in changed:
        if name not in book["pieces"]:
            starts, size, _ = totals(now[name]) if "refused" not in now[name] else (0, 0, 0)
            bad.append(f"{name}: a new piece with no line in the ledger ({starts} hook starts, {size} bytes told in a day)")
        else:
            bad += [f"{name}: {line}" for line in grew(book["pieces"][name], now[name])]
    return bad


def update(why: str = "", every: bool = False) -> int:
    book = ledger()
    names = sorted(settings_merge._pieces(LOADOUT)) if every or not book["pieces"] else pieces_changed()
    now = many([default(), *names])
    worse = grew(book["default"], now[default()]) if book["default"] else []
    if worse and not why:
        print("REFUSED: the default would cost every session more:\n  " + "\n  ".join(worse) + "\nMake it smaller, or wake the piece at a rarer "
              "moment. Only the owner's word raises the ceiling: update --raise \"<their words>\"")
        return 1
    if worse:
        book["raised"].append({"on": time.strftime("%Y-%m-%d"), "why": why, "what": worse})
    book["default"] = {"name": default(), **now[default()]}
    here = settings_merge._pieces(LOADOUT)
    book["pieces"] = {name: row for name, row in {**book["pieces"], **{n: now[n] for n in names}}.items() if name in here}
    write(book)
    print(f"ledger written: {default()} and {len(names)} pieces")
    return 0


# ------------------------------------------------------------------------------------------------------------ what it says

def table(name: str, got: dict, was: dict | None = None) -> str:
    if "refused" in got:
        return f"{name}: does not install here: {got['refused']}"
    lines = [f"{name}: one small day, hook by hook", f"{'moment':22}{'hooks':>6}{'cpu ms':>8}{'told':>7}  who"]
    for moment, row in got["day"].items():
        if row:
            who = ", ".join(f"{hook}{f' ({cell[1]} B)' if cell[1] else '' if cell[0] else ' (asleep)'}" for hook, cell in row.items())
            lines.append(f"{moment:22}{sum(c[0] for c in row.values()):>6}{sum((c + [0])[2] for c in row.values()):>8}{sum(c[1] for c in row.values()):>7}  {who}")
    starts, size, ms = totals(got)
    stand = got["standing"]
    lines += [f"{'the day':22}{starts:>6}{ms:>8}{size:>7}  with " + ", ".join(f"{k} {v}" for k, v in stand["bytes"].items()) + " bytes",
              f"tools kept out of every request: {', '.join(stand['denied']) or 'none'}", f"limits: {', '.join(f'{k}={v}' for k, v in stand['limits'].items()) or 'none'}"]
    if was:
        old = totals(was)
        lines.append(f"ceiling: {old[0]} hook starts, {old[1]} bytes")
    return "\n".join(lines)


def wire(name: str) -> int:
    """wire_stub's count of the first request, bare beside NAME. A made-up key for a server on this machine."""
    import wire_stub
    env = {"ANTHROPIC_API_KEY": "none-local-stub"}
    for target in ("empty", name):
        with tempfile.TemporaryDirectory(prefix="diet-wire-", ignore_cleanup_errors=True) as tmp:
            wire_stub.prepare_folder(target, Path(tmp) / "ws")
            runs = [wire_stub.wire_capture(Path(tmp) / "ws", env=env)["main"] for _ in range(2)]
        got = runs[-1]
        print(f"{target:10} " + (f"{got['bytes']:>7,} bytes: tools {got['tools']} ({got['tools_bytes']:,}), system {got['system_bytes']:,}, messages {got['messages_bytes']:,}"
                                 if got else "Claude Code sent nothing: is `claude` on this machine?"))
    return 0


def selftest() -> int:
    """Its own proof on planted growth, then the gate itself."""
    bad = []
    plain = {"day": {"start": {"a": [1, 10]}, "before Bash": {"a": [1, 0]}}, "standing": {"bytes": {"skills": 5}, "denied": ["Agent"], "limits": {"MAX": "8000"}}}
    copy = lambda: json.loads(json.dumps(plain))  # noqa: E731
    cases = {"a wordier start": (lambda d: d["day"]["start"].update(a=[1, 11]), "start: 10 -> 11 bytes"), "a second hook": (lambda d: d["day"]["before Bash"].update(b=[1, 0]), "b 0 -> 1"),
             "a hook at a new moment": (lambda d: d["day"].update(stop={"c": [1, 0]}), "stop: 0 -> 1 hook starts"), "a tool that comes back": (lambda d: d["standing"].update(denied=[]), "Agent"),
             "a raised limit": (lambda d: d["standing"]["limits"].update(MAX="9000"), "MAX went 8000 -> 9000"), "a longer skill list": (lambda d: d["standing"]["bytes"].update(skills=6), "skills 5 -> 6")}
    for what, (change, want) in cases.items():
        new = copy()
        change(new)
        found = grew(plain, new)
        bad += [f"{what}: {found}"] * (len(found) != 1 or want not in found[0])
    new = copy()
    new["day"]["start"] = {"b": [1, 9]}
    bad += ["less said by another hook was called growth"] * bool(grew(plain, new))
    for given, want in ((("PreToolUse", 0, '{"hookSpecificOutput": {"permissionDecision": "deny", "permissionDecisionReason": "no"}}', ""), "no"),
                        (("SessionStart", 0, '{"systemMessage": "for the owner"}', ""), ""), (("PostToolUse", 0, "chatter", ""), ""),
                        (("Stop", 2, "", "go on"), "go on"), (("Stop", 1, "", "crash"), "")):
        bad += [f"told{given} is {told(*given)!r}"] * (told(*given) != want)
    more = copy()
    more["day"]["start"]["a"] = [1, 99]
    got = calmer({"once": plain, "always": plain, "never": plain, "new": None}, {"once": more, "always": more, "never": plain, "new": more},
                 lambda names: {name: plain if name == "once" else more for name in names})
    bad += [f"growth of one day alone, and growth that stays, were not told apart: {sorted(got)}"] * (sorted(got) != ["once"])
    short, long = Path(tempfile.gettempdir()).resolve() / "h", Path(tempfile.gettempdir()).resolve() / ("h" * 60)
    said = [placed(f"installed in {(home / 'bin').as_posix()}, not on PATH", home) for home in (short, long)]
    bad += [f"a longer home folder was counted as growth: {said}"] * (said[0] != said[1] or "<at>/bin" not in said[0])
    with tempfile.TemporaryDirectory(prefix="diet-test-", ignore_cleanup_errors=True) as tmp:      # a loud hook is seen at its moment only
        repo = folder(Path(tmp))
        (repo / ".claude" / "hooks").mkdir(parents=True)
        (repo / ".claude" / "hooks" / "loud.py").write_text("print('x' * 50)\n", encoding="utf-8")
        run = [{"type": "command", "command": f'"{Path(sys.executable).as_posix()}" -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/loud.py"'}]
        (repo / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"SessionStart": [{"matcher": "compact", "hooks": run}], "PreToolUse": [{"matcher": "Bash", "hooks": run}]}}), encoding="utf-8")
        got = {moment: {hook: cell[:2] for hook, cell in row.items()} for moment, row in day(repo).items() if row}
        bad += [f"the planted hook read as {got}"] * (got != {"start after it": {"loud": [1, 50]}, "before Bash": {"loud": [1, 0]}})
    bad += check()
    for line in bad:
        print("  " + line)
    if bad:
        print("next: make it smaller or wake it later; a new or changed piece that costs the default nothing: dietGHM.py update")
    print("DIET " + ("FAILED" if bad else "OK"))
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if argv[:1] == ["check"]:
        bad = check()
        print("\n".join(bad) or f"DIET HOLDS: {default()} and the changed pieces cost a session no more than the ledger says")
        return 1 if bad else 0
    if argv[:1] == ["update"]:
        if "--raise" in argv and not argv[argv.index("--raise") + 1:]:
            print("REFUSED: --raise needs the owner's words for it")
            return 2
        return update(argv[argv.index("--raise") + 1] if "--raise" in argv else "", "--all" in argv)
    if argv[:1] == ["wire"]:
        return wire(argv[1] if len(argv) > 1 else default())
    if len(argv) == 2 and argv[0] == "--in":
        repo = Path(argv[1]).resolve()
        print(table(str(repo), {"day": day(repo), "standing": standing(repo)}))
        return 0
    if not argv or (len(argv) == 2 and argv[0] == "show"):
        name = argv[1] if argv else default()
        print(table(name, measured(name), ledger()["default"] if name == default() else None))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
