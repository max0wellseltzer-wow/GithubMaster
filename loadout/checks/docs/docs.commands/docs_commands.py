"""PostToolUse hook: a command written in a .md file is checked the moment the file is written, before anyone copies it.

    PostToolUse hook (Edit|Write|MultiEdit):  python -S -B .claude/hooks/docs_commands.py
    python docs_commands.py --selftest

A README's install line that does not work costs every reader a failed try, and the writer never sees it. Only the
code in the file is read (``` blocks and `inline` spans), and two kinds of line are checked:
  - `/plugin ...`: must be one of the forms Claude Code takes: `/plugin`, `/plugin marketplace add|remove|update
    <source>`, `/plugin marketplace list`, `/plugin install|uninstall|enable|disable <name>[@<marketplace>]`.
    A `--option` on it is named (the slash command takes none).
  - `python[3] [-flags] <path>.py` and `sh <path>.sh`: the path must exist, from the repo root or from the .md's
    own folder. Paths with no `/`, absolute paths and placeholders (`<`, `$`, `*`, `{`) are skipped. A skill's
    steps run in the workspace it is used in, so a path GithubMaster installs there also holds when this runs from
    GithubMaster: `.claude/hooks/<name>` when a piece ships a file of that name, and any path a piece ships at the
    end of its own (`tests/plants.py`, from a start's skeleton). An .md in an eval case's `files/` folder is a
    fixture the eval reads as it is, and is not checked.
At most 5 findings per edit, each told once per session (state: docs-commands.json in the git folder). Never
blocks: Claude is told what is wrong and where, and fixes it.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

STATE, MOST = "docs-commands.json", 5
FENCE = re.compile(r"^\s*```[^\n]*\n(.*?)^\s*```", re.S | re.M)
INLINE = re.compile(r"`([^`\n]+)`")
SCRIPT = re.compile(r"(?:python3?(?:\s+-[A-Za-z]+)*|sh)\s+(\S+\.(?:py|sh))\b")
PLUGIN = re.compile(r"(?<![\w/])/plugin(?=\s|$)[^\n`]*")   # not /plugin:skill
NAME = r"[\w.-]+(?:@[\w.-]+)?"
# a subcommand named alone ("`/plugin uninstall` removes it") is prose about the command, not a broken line
FORMS = [re.compile(f) for f in (r"/plugin", r"/plugin marketplace( (add|remove|update) \S+| list)?",
                                 rf"/plugin (install|uninstall|enable|disable)( {NAME})?")]
TEMPLATE = re.compile(r"[A-Z]{4,}")                       # PROJNAME, PROJSTAMP: filled in when a template is used
LOADOUT = next((p for p in HERE.parents if p.name == "loadout"), None)   # None in a workspace's installed copy
_SHIPPED: list = []


def shipped(path: str) -> bool:
    """GithubMaster ships `path` into a workspace: a file named as the hook is, for `.claude/hooks/<name>`, or one
    whose path ends with `path`. Only known when this runs from GithubMaster's own loadout/."""
    if LOADOUT is None:
        return False
    if not _SHIPPED:
        _SHIPPED.append({p.relative_to(LOADOUT).as_posix() for p in LOADOUT.rglob("*") if p.is_file()})
    files = _SHIPPED[0]
    if path.startswith(".claude/hooks/") and path.count("/") == 2:
        name = path.rsplit("/", 1)[1]
        return any(f == name or f.endswith("/" + name) for f in files)
    return any(f.endswith("/" + path) for f in files)


def fixture(md: Path) -> bool:
    """An .md inside an eval case's files/ folder: input an eval reads as it is, dead paths and all."""
    parts = md.parts
    return "evals" in parts and "files" in parts[parts.index("evals"):]


def code_lines(text: str) -> list:
    """(line number, code) for every line in a ``` block and every `inline` span outside them."""
    out, taken = [], []
    for block in FENCE.finditer(text):
        first = text.count("\n", 0, block.start(1)) + 1
        out += [(first + i, ln) for i, ln in enumerate(block.group(1).splitlines())]
        taken.append(block.span())
    for span in INLINE.finditer(text):
        if not any(a <= span.start() < b for a, b in taken):
            out.append((text.count("\n", 0, span.start()) + 1, span.group(1)))
    return sorted(out)


def problems(md: Path, top: Path) -> list:
    """What is wrong with the commands in `md`, one line each."""
    found = []
    if fixture(md):
        return found
    for n, line in code_lines(md.read_text(encoding="utf-8", errors="replace")):
        for cmd in PLUGIN.findall(line):
            cmd = " ".join(cmd.split()).rstrip(".,;")
            if " --" in cmd or cmd.startswith("/plugin --"):
                found.append(f"line {n}: `{cmd}`: the /plugin slash command takes no --options")
            elif not any(f.fullmatch(cmd) for f in FORMS):
                found.append(f"line {n}: `{cmd}` is not a /plugin form (marketplace add|remove|update|list, "
                             "install|uninstall|enable|disable <name>[@<marketplace>])")
        for path in SCRIPT.findall(line):
            path = path.strip("\"'")
            if "/" not in path or path.startswith(("/", "~")) or re.match(r"[A-Za-z]:[/\\]", path) or any(c in path for c in "<$*{") or TEMPLATE.search(path):
                continue
            # from the repo root, the .md's folder, or the folder that holds the repo ("python Repo/x.py")
            if not any((base / path).exists() for base in (top, md.parent, top.parent)) and not shipped(path):
                found.append(f"line {n}: `{path}` does not exist (from the repo root or from {md.name}'s folder)")
    return found


def reply(ev: dict) -> dict | None:
    name = str((ev.get("tool_input") or {}).get("file_path") or "")
    if not name.lower().endswith(".md"):
        return None
    top = kit.root(ev)
    md = Path(name) if Path(name).is_absolute() else top / name
    if not md.is_file():
        return None
    state = kit.load(top, STATE)
    if state.get("session") != ev.get("session_id"):
        state = {"session": ev.get("session_id"), "told": []}
    new = [p for p in problems(md, top) if f"{md}:{p}" not in state["told"]][:MOST]
    if not new:
        return None
    state["told"] += [f"{md}:{p}" for p in new]
    kit.save(top, STATE, state)
    where = md.relative_to(top) if md.is_relative_to(top) else md
    return kit.context("PostToolUse", f"[docs.commands] {where} has a command that will not work for a reader:\n"
                       + "\n".join(f"  {p}" for p in new) + "\nFix it in the file now.")


def _md(folder: Path, text: str) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "SKILL.md").write_text(text + "\n", encoding="utf-8")
    return folder / "SKILL.md"


def selftest() -> int:
    top, bad = kit.sandbox(), []
    (top / "tools").mkdir()
    (top / "tools" / "run.py").write_text("", encoding="utf-8")
    (top / "docs").mkdir()
    (top / "docs" / "near.sh").write_text("", encoding="utf-8")
    md = top / "docs" / "README.md"
    md.write_text("# x\n\nRun `python3 -B tools/run.py` and `sh near.sh`.\n\n```bash\n/plugin marketplace add acme/x\n"
                  "/plugin install x@x\n/plugin install x --marketplace acme\n/plugin get x\npython tools/gone.py\n"
                  "/plugin:skill and `/plugin uninstall`, python src/PROJNAME/a.py, python " + top.name + "/tools/run.py\n"
                  "python <GithubMaster>/loadout/a.py\npython run.py\n```\n\nNot code: python tools/prose.py\n",
                  encoding="utf-8")
    ev = {"cwd": str(top), "session_id": "s1", "tool_name": "Write", "tool_input": {"file_path": str(md)}}
    got = str((reply(ev) or {}).get("hookSpecificOutput", {}).get("additionalContext"))
    bad += [f"--option not named: {got}"] * ("line 8: `/plugin install x --marketplace acme`: the /plugin slash "
                                             "command takes no --options" not in got)
    bad += [f"bad form not named: {got}"] * ("line 9: `/plugin get x` is not a /plugin form" not in got)
    bad += [f"missing path not named: {got}"] * ("line 10: `tools/gone.py` does not exist" not in got)
    bad += [f"good line named: {got}"] * any(s in got for s in ("acme/x`", "x@x`", "run.py`", "near.sh", "prose",
                                                                "GithubMaster", "/plugin:skill", "`/plugin uninstall`", "PROJNAME"))
    bad += ["told twice in a session"] * (reply(ev) is not None)
    bad += ["new session not told"] * (reply(dict(ev, session_id="s2")) is None)
    md.write_text("".join(f"`python a/m{i}.py`\n" for i in range(9)), encoding="utf-8")
    got = str((reply(ev) or {}).get("hookSpecificOutput", {}).get("additionalContext"))
    bad += [f"more than {MOST} at once"] * (got.count("does not exist") != MOST)
    bad += ["a hook GithubMaster installs is named missing"] * bool(LOADOUT and problems(_md(top, "`python .claude/hooks/docs_commands.py`"), top))
    bad += ["a hook nothing ships is not named"] * (not problems(_md(top, "`python .claude/hooks/no_such_hook.py`"), top))
    bad += ["an eval fixture is checked"] * bool(problems(_md(top / "evals" / "case" / "files", "`python gone/x.py`"), top))
    bad += ["non-.md checked"] * (reply(dict(ev, tool_input={"file_path": str(top / "tools" / "run.py")})) is not None)
    return kit.report("DOCS.COMMANDS", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
