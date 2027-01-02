"""wakesGHM.py: what wakes each piece, and did it change what Claude did next. No piece is born without a moment.

    python -B workshop/bench/wakesGHM.py                 every piece by what wakes it, and what the ears heard; changes nothing
    python -B workshop/bench/wakesGHM.py asleep          only the pieces nothing wakes, with the stacks that hold them
    python -B workshop/bench/wakesGHM.py ears [--days N] what each piece that woke on this computer led to
    python -B workshop/bench/wakesGHM.py check           a fault line for each piece without a moment; exit 1 if any
    python -B workshop/bench/wakesGHM.py prove [PIECE]   drive a row's own example through a fresh install (new pieces when none is named)
    python -B workshop/bench/wakesGHM.py --selftest

Why: Max, 2026-12-26: "Do all seven ... all seven need to get used automatically or semi automatically at key points". Of
the 282 pieces the smaller GithubMaster cut, 37 worked and 117 wanted a repair: good parts that nothing woke.

A moment is one of these, read from the code and never from a docstring, a comment or a README (those only talk):
    row      a row of moments.base's rows.jsonl: by itself (auto) or when the owner asks (request); on in the default setup
    default  the preset every folder gets (everywhereGHM.DEFAULT) holds it
    fits     a stack that `ghm go` puts on a folder by itself (fitGHM.pick) holds it
    here     GithubMaster's own settings, switchboard (slots that are on), git hooks, gate or CI run it
    started  the code of something awake, or a `ghm` command, runs its script or its installer
Being in a stack or a preset that someone must know by name is no moment: that is how 160 good pieces went unused.

What `check` refuses (moments.base's selftest runs it in the commit gate, the checkup in CI and at a GithubMaster session's start):
a living piece with no moment that no row calls asleep; a NEW piece (not on master) that its row calls asleep or left out;
a new auto row without an `example`, or one that waits for an event or a tool Claude Code does not have; a row for a piece that is gone. `prove` then installs the default moments in a
throwaway repo, plays the example's events and wants the piece to answer the last one and to stay silent on ordinary work,
so a moment that can never come, or a piece that has nothing to say at it, does not pass.
    "example": {"files": {path: text}, "events": [{"event": ..., ...}, ...], "says": "a word of its answer"}
    (a file whose text starts with #! can be run)
`{TOP}` in an event stands for the repo. The makers of a piece write its row: `makeGHM.py piece ... --wakes`.

Not seen: that the moment is a good one, or comes often: the ears (loadout/kits/ears.py) count that later. A starter named
in code that never runs passes as `started`. Reads files and one git question. Cost to a session: nothing.
"""
from __future__ import annotations

import ast
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
GM = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(GM / "loadout"), str(GM / "loadout" / "kits")]
import ears  # noqa: E402
import settings_merge  # noqa: E402  its unsigned(): commits in a throwaway repo, whatever this machine's git is told

BASE = "loadout/kits/reflex/moments/moments.base"
AWAKE = ("auto", "request")
JUDGES = {"doctorGHM.py": "looks whether copies are current", "allergistGHM.py": "looks for clashes", "settings_merge.py": "time limits",
          "hearGHM.py": "tries chorus.five when asked, which is no moment", "guard.canary": "feeds other guards bad input in a throwaway repo"}      # their code names pieces and starts none
ORDINARY = (      # work no piece should answer: each new row must stay silent on all of it
    {"event": "UserPromptSubmit", "prompt": "fix the failing test"}, {"event": "UserPromptSubmit", "prompt": "ok, go on"},
    {"event": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "ls"}},
    {"event": "PreToolUse", "tool_name": "Read", "tool_input": {"file_path": "{TOP}/README.md"}},
    {"event": "PostToolUse", "tool_name": "Bash", "tool_input": {"command": "ls"}, "tool_response": {"stdout": "README.md\n"}},
    {"event": "PostToolUse", "tool_name": "Edit", "tool_input": {"file_path": "{TOP}/README.md", "old_string": "a", "new_string": "b"},
     "tool_response": {"filePath": "{TOP}/README.md"}},
    {"event": "Stop", "last_assistant_message": "The README says it now."}, {"event": "SessionEnd", "reason": "exit"})


def load(path: Path):
    spec = importlib.util.spec_from_file_location(path.stem + "_of_wakes", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def running(path: Path) -> str:
    """A program's code without what only talks (docstrings, comments) and without its selftest."""
    text = read(path)
    if path.suffix != ".py":
        return re.sub(r"(?m)^\s*#.*$", "", text)
    text = re.sub(r"(?ms)^def \w*selftest\w*\(.*?(?=^\S)", "", text + "\nend\n")
    return re.sub(r"(?m)^\s*#.*$|\s{2,}#\s.*$", "", re.sub(r'"""[\s\S]*?"""', '""', text))


def pieces(top: Path) -> dict:
    return {p.parent.name: p.parent for p in sorted((top / "loadout").rglob("install.py")) if "archive" not in p.parts and p.relative_to(top).parts[1] != "skills"}


def rows(top: Path) -> list:
    """moments.base's rows: the core's, which wait for a moment, then everybody else's (its install.py reads them the same way)."""
    page = top / "loadout" / "core.jsonl"
    core = [json.loads(line) for line in read(page).splitlines() if line.strip()] if page.is_file() else []
    return [row for row in core if row["holds"] == "moment"] + outer_rows(top)


def outer_rows(top: Path) -> list:
    return [json.loads(line) for line in read(top / BASE / "rows.jsonl").splitlines() if line.strip()]


def stacks(top: Path) -> dict:
    """{stack: {pieces}}, with the stacks a stack pulls in."""
    said = {p.stem: [line.split("#")[0].split() for line in read(p).splitlines()] for p in (top / "loadout/stacks").glob("*.txt")}

    def held(name: str, seen: tuple = ()) -> set:
        out: set = set()
        for words in said.get(name, []):
            if words[:1] == ["stack"] and words[1:] and words[1] not in seen:
                out |= held(words[1], (*seen, name))
            elif words and words[0] != "stack":
                out.add((words[1] if words[0] == "with" and words[1:] else words[0]).split("/")[-1])
        return out
    return {name: held(name) for name in said}


def preset(top: Path, name: str) -> set:
    page = next((top / "loadout/presets").rglob(f"{name}.json"), None)
    try:
        return {str(p).split()[0].split("/")[-1] for p in json.loads(read(page)).get("pieces", [])} if page else set()
    except ValueError:
        return set()


def picked(top: Path) -> set:
    """The stacks fitGHM.pick can name: the first word of each pair it returns."""
    for node in ast.walk(ast.parse(read(top / "workshop/bench/fitGHM.py") or "0")):
        if isinstance(node, ast.FunctionDef) and node.name == "pick":
            return {t.elts[0].value for t in ast.walk(node) if isinstance(t, ast.Tuple) and len(t.elts) == 2 and isinstance(t.elts[0], ast.Constant)}
    return set()


def own(top: Path) -> str:
    """What GithubMaster runs of its own: settings, switchboard slots that are on, git hooks, the gate's list, CI."""
    try:
        slots = [s for s in json.loads(read(top / ".claude/switchboard.json") or "{}").get("slots", []) if s.get("mode", "on") != "off"]
    except (ValueError, AttributeError):
        slots = []
    pages = [top / ".claude/settings.json", top / "config/checks.txt", *(top / ".githooks").glob("*"), *(top / ".github/workflows").glob("*.yml")]
    return "\n".join([str(s.get("command")) for s in slots] + [running(p) for p in pages if p.is_file()])


def moments(top: Path = GM) -> dict:
    """{piece: (kind of moment, by what)}; a piece nothing wakes is ("", the stacks and presets that hold it)."""
    living, held, out = pieces(top), stacks(top), {}
    for row in rows(top):
        if row["kind"] in AWAKE and row["piece"] in living:
            out[row["piece"]] = ("row", ("by itself: " if row["kind"] == "auto" else "asked: ") + row["moment"])
    found = re.search(r'(?m)^DEFAULT = "([\w-]+)"', read(top / "loadout/presets/everywhereGHM.py"))
    by_default = found[1] if found else ""
    groups = [("default", f"preset {by_default}", preset(top, by_default))]
    groups += [("fits", f"stack {name}, put on by `ghm go`", held[name]) for name in sorted(picked(top) & set(held))]
    floor = re.search(r"(?m)^FLOOR = \[([^\]]*)\]", read(top / "loadout/settings_merge.py"))
    groups.append(("fits", "under every stack that `ghm go` or `ghm apply` puts on", {p.split("/")[-1] for p in re.findall(r'"(kits/[^"]+|checks/[^"]+|guards/[^"]+)"', floor[1] if floor else "")}))
    for kind, by, names in groups:
        for name in names & set(living):
            out.setdefault(name, (kind, by))
    scripts = {n: [p.name for p in home.glob("*.py") if p.name not in ("install.py", "conftest.py")] for n, home in living.items()}
    owner = {s: name for name, those in scripts.items() for s in those}
    byway = {f"{home.parent.name}/{name}": name for name, home in living.items()}

    def runs(code: str, asked: bool = False) -> set:
        """The pieces a program's code runs: by script, by folder; `asked`: by name too, as `ghm apply` lays its floor."""
        return ({owner[w] for w in set(re.findall(r"(?<![\w.])[\w.-]+\.py\b", code)) if w in owner}
                | {byway[w] for w in set(re.findall(r"[\w+-]+/[\w.+-]+(?=/install)", code)) if w in byway}
                | ({w for w in set(re.findall(r"""["']([\w-]+\.[\w.+-]+)["']""", code)) if w in living} if asked else set()))
    here = own(top)
    mine = {read(top / ".claude/preset.txt").split("\n")[0].strip()}                    # pieces with no script are settings: applied, they are on
    lines = [line.split() for line in read(top / "config/stack.txt").splitlines() if line.strip() and line[0] != "#"]
    settled = set().union(*(preset(top, n) for n in mine if n), *(held.get(w[0], set()) for w in lines), {w[1].split("/")[-1] for w in lines if w[0] == "with" and w[1:]})
    at_home = runs(here)
    for name in living:
        if name not in out and (name in at_home or name in settled and not scripts[name]):
            out[name] = ("here", "GithubMaster's own sessions, gate or CI")
    of = lambda name: runs("\n".join(running(p) for p in living[name].glob("*.py"))) - {name}      # noqa: E731
    fresh = [(f"ghm ({p.name})", runs(running(p), asked=True)) for p in sorted((top / "loadout").glob("*.py")) if p.name not in JUDGES]
    fresh += [(name, of(name)) for name in list(out) if name not in JUDGES]
    while fresh:                                   # what something awake starts is awake; two that only name each other are not
        found_now = {}
        for who, started in fresh:
            for name in started - set(out):
                found_now.setdefault(name, who)
        out.update({name: ("started", f"by {who}") for name, who in found_now.items()})
        fresh = [(name, of(name)) for name in found_now if name not in JUDGES]
    presets = {p.stem: preset(top, p.stem) for p in (top / "loadout/presets/use").glob("*.json")}
    for name in living:
        if name not in out:
            out[name] = ("", ", ".join([f"stack {s}" for s in sorted(held) if name in held[s]] + [f"preset {p}" for p in sorted(presets) if name in presets[p]]) or "nothing holds it")
    return out


def master(top: Path = GM) -> set | None:
    """The pieces master had where this branch left it; on master itself, before its last commit. None without git.
    While master is being merged in, what it brings counts too: those pieces are not this branch's, and calling them new
    refused the merge's own commit (2026-12-30)."""
    def git(*args: str) -> str:
        done = subprocess.run(["git", "-C", str(top), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
        return done.stdout.strip() if done.returncode == 0 else ""
    head, base = git("rev-parse", "HEAD"), git("merge-base", "HEAD", "origin/master")
    if not head:
        return None
    if base in ("", head):
        base = git("rev-parse", "--verify", "-q", "HEAD^1") or head
    coming = git("rev-parse", "--verify", "-q", "MERGE_HEAD") and git("merge-base", "MERGE_HEAD", "origin/master")
    return {p.split("/")[-2] for tree in filter(None, (base, coming))
            for p in git("ls-tree", "-r", "--name-only", tree, "loadout").splitlines() if p.endswith("/install.py")}


def unknown(row: dict) -> str:
    """An event or a tool the row, or its example, waits for that Claude Code does not have (hook-preflight's lists)."""
    names = load(GM / ".claude/skills/hook-preflight/hook_preflight.py")
    events = {on["event"] for on in row["on"]} | {ev.get("event") for ev in (row.get("example") or {}).get("events", [])}
    tools = {word for on in row["on"] for word in str(on.get("matcher") or "").split("|") if re.fullmatch(r"\w+", word)}
    tools |= {ev["tool_name"] for ev in (row.get("example") or {}).get("events", []) if ev.get("tool_name")}
    return ", ".join([f"the event {e}" for e in sorted(map(str, events)) if e not in names.KNOWN_EVENTS]
                     + [f"the tool {t}" for t in sorted(tools) if t not in names.KNOWN_TOOLS and not t.startswith("mcp__")])


def check(top: Path = GM, before: set | None = None) -> list:
    """The fault lines (see the docstring)."""
    awake, said, old = moments(top), {row["piece"]: row for row in rows(top)}, master(top) if before is None else before
    how = f"add its row to {BASE}/rows.jsonl (kind auto or request, with an example) and run install.py build there, or have something awake start it"
    out = []
    for name, (kind, by) in awake.items():
        row, new = said.get(name), old is not None and name not in old
        if not kind and (row is None or row["kind"] in AWAKE):
            out.append(f"{name}: nothing wakes it ({by})")
        elif not kind and new:
            out.append(f"{name} is new and its row says {row['kind']}: a new piece needs a moment ({by})")
        elif new and kind == "row" and (wrong := unknown(row)):
            out.append(f"{name}: its row waits for {wrong}, and Claude Code has no such thing: it can never wake")
        elif new and kind == "row" and row["kind"] == "auto" and not (row.get("example") or {}).get("events"):
            out.append(f"{name}: its new row has no example, so nothing shows that its moment can come")
        if row and new and "TODO" in json.dumps(row):
            out.append(f"{name}: its row still says TODO")
    out[:1] = [f"{line}: {how}" for line in out[:1]]           # said once, however many lines
    return out + [f"{name}: rows.jsonl has a row for it and loadout/ has no such piece: take the row out" for name in said if name not in awake]


def prove(names: list | None = None, top: Path = GM) -> list:
    """Each named row's example, played through a fresh install of moments.base. None: the new pieces' rows."""
    said = {row["piece"]: row for row in rows(top)}
    old = master(top)
    wanted = names if names is not None else [n for n, row in said.items() if row["kind"] in AWAKE and old is not None and n not in old]
    if not wanted:
        return []
    out = [f"{n}: no awake row" for n in wanted if said.get(n, {}).get("kind") not in AWAKE]
    table = {row["piece"]: row for row in json.loads(read(top / BASE / "moments.json"))["rows"]}
    for name in (n for n in wanted if n not in " ".join(out).split(": ")[0]):
        row = said[name]
        example = row.get("example") or ({"events": [{"event": "UserPromptSubmit", "prompt": row["words"][0]}]} if row.get("words") else None)
        if name not in table or not example or not example.get("events"):
            out.append(f"{name}: " + ("moments.json lacks it: run install.py build" if name not in table else "its row has no example to play"))
            continue
        with tempfile.TemporaryDirectory(prefix="wakes", ignore_cleanup_errors=True) as tmp:
            repo = Path(tmp).resolve() / "repo"
            for rel, text in {"README.md": "# probe\n", **example.get("files", {})}.items():
                (repo / rel).parent.mkdir(parents=True, exist_ok=True)
                (repo / rel).write_text(text, encoding="utf-8", newline="\n" if text.startswith("#!") else None)      # no shell runs a script with Windows newlines
                if text.startswith("#!"):
                    (repo / rel).chmod(0o755)
            env = {**{k: v for k, v in settings_merge.unsigned().items() if k != "CLAUDE_CODE_CHILD_SESSION"}, "CLAUDE_PROJECT_DIR": str(repo), "GHM_DATA": str(Path(tmp) / "data"),
                   **{f"GIT_{r}_{p}": "t@t.invalid" for r in ("AUTHOR", "COMMITTER") for p in ("NAME", "EMAIL")}}
            for args in (["init", "-q"], ["config", "core.autocrlf", "false"], ["config", "core.hooksPath", ".git/none"], ["add", "-A"], ["commit", "-qm", "probe"]):
                subprocess.run(["git", *args], cwd=repo, env=env, capture_output=True)
            subprocess.run([sys.executable, "-B", str(top / BASE / "install.py"), str(repo)], env=env, capture_output=True)
            page = repo / ".claude/moments/moments.json"
            board = json.loads(page.read_text(encoding="utf-8"))
            board["rows"] = [r for r in board["rows"] if r["piece"] == name]
            page.write_text(json.dumps(board), encoding="utf-8")

            def play(ev: dict, sid: str) -> str:
                ev = json.loads(json.dumps(ev).replace("{TOP}", repo.as_posix()))
                event = ev.pop("event")
                done = subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude/moments/wake.py"), "run", event], cwd=repo, env=env, text=True, encoding="utf-8",
                                      input=json.dumps({"hook_event_name": event, "session_id": sid, "cwd": str(repo), **ev}), capture_output=True)
                return (done.stdout + done.stderr).strip()
            loud = [ev for ev in ORDINARY if play(ev, "plain")]
            heard = [play(ev, "example") for ev in example["events"]][-1]
        out += [f"{name}: it answers ordinary work: {json.dumps(ev)[:120]}" for ev in loud]
        if not heard:
            out.append(f"{name}: at its own example it says nothing: the moment never comes, or the piece has nothing to say")
        elif str(example.get("says") or "") not in heard:
            out.append(f"{name}: at its own example it says something else than {example['says']!r}: {heard[:160]!r}")
    return out


def by_piece(found: dict, top: Path = GM) -> dict:
    """The ears' tally by piece: a switchboard slot is known by its script."""
    script = {p.name: name for name, home in pieces(top).items() for p in home.glob("*.py") if p.name not in ("install.py", "conftest.py")}
    out: dict = {}
    for who, one in found.items():
        name = script.get(who, who)
        if name in out:
            out[name] = {"came": out[name]["came"] + one["came"], "sessions": out[name]["sessions"] | one["sessions"], "last": max(out[name]["last"], one["last"])}
        else:
            out[name] = one
    return out


def dull(days: float = 60, top: Path = GM) -> list:
    """For the checkup: a line for each piece that woke often on this computer and never changed what Claude did next."""
    return [f"{who} woke {n} times in {days:g} days and nothing came of it (wakesGHM.py ears): mend its words or its moment, or retire it"
            for who, n in ears.asleep(by_piece(ears.tally(days), top))]


def ears_page(days: float = 0) -> str:
    found = by_piece(ears.tally(days))
    if not found:
        return f"nothing heard on this computer yet ({ears.data()})"
    lines = [f"{who:22} {ears.shown(one)}, unclear {one['came']['unclear'] + one['came']['owner']}, {len(one['sessions'])} sessions, last {one['last']}"
             for who, one in sorted(found.items(), key=lambda kv: (-ears.used(kv[1]), kv[0]))]
    return "\n".join([*lines, "", "acted on = the next calls used what it named, went on, or changed course: a sign, not a proof that it helped"])


def report(top: Path = GM, only_asleep: bool = False) -> str:
    awake, out = moments(top), []
    for kind, title in (("row", "wakes at its moment or when asked, in the default setup"), ("default", "always on, in the default setup"),
                        ("fits", "on when `ghm go` sees that the folder needs it"), ("here", "on in GithubMaster itself"),
                        ("started", "started by something awake"), ("", "ASLEEP: nothing wakes it; someone must know its stack or preset")):
        names = sorted(n for n, (k, _) in awake.items() if k == kind)
        if only_asleep and kind:
            continue
        out.append(f"{len(names):4} {title}")
        out += [f"       {n:22} {awake[n][1]}" for n in names] if not kind else []
    return "\n".join([*out, f"{len(awake)} pieces"])


def selftest() -> int:
    bad: list = []
    says = lambda what, ok: bad.append(what) if not ok else None      # noqa: E731
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        top = Path(tmp)

        def lay(files: dict) -> None:
            for rel, text in files.items():
                (top / rel).parent.mkdir(parents=True, exist_ok=True)
                (top / rel).write_text(text, encoding="utf-8")
        kit = "loadout/kits/g"
        lay({f"{kit}/{n}/{n}.base/{f}": text for n, more in {
            "row": {"row.py": ""}, "def": {}, "fit": {"fit.py": ""}, "own": {"own.py": ""}, "offslot": {"offslot.py": ""}, "deep": {"deep.py": "X = 'far.py'\n"},
            "far": {"far.py": ""}, "talk": {"talk.py": ""}, "twin": {"twin.py": "X = 'pair.py'\n"}, "pair": {"pair.py": "X = 'twin.py'\n"}, "shelf": {"shelf.py": ""},
        }.items() for f, text in {"install.py": '"""x"""\n', **more}.items()})
        lay({"loadout/presets/everywhereGHM.py": 'DEFAULT = "dawn"\n', "loadout/presets/use/dawn.json": '{"pieces": ["def.base --x"]}',
             "loadout/stacks/quick.txt": "# talk.base\nstack inner\n", "loadout/stacks/inner.txt": "kits/g/fit/fit.base\n", "loadout/stacks/known.txt": "shelf.base\n",
             "workshop/bench/fitGHM.py": 'def pick(f):\n    return [("quick", "because")]\n',
             "loadout/xGHM.py": '"""runs talk.py"""\n# talk.py\nRUN = "deep.py"\ndef selftest() -> int:\n    return "talk.py"\n',
             ".claude/switchboard.json": json.dumps({"slots": [{"command": "python own.py"}, {"command": "python offslot.py", "mode": "off"}]}),
             f"{BASE}/rows.jsonl": '{"piece": "row.base", "kind": "auto", "moment": "m", "on": []}\n'})
        got = {n.split(".")[0]: k for n, (k, _) in moments(top).items()}
        want = {"row": "row", "def": "default", "fit": "fits", "own": "here", "offslot": "", "deep": "started", "far": "started", "talk": "", "twin": "", "pair": "", "shelf": ""}
        says(f"moments: {got}", got == want)
        everyone = set(moments(top))
        lines = check(top, everyone)
        says("a piece nothing wakes passed", sorted(x.split(":")[0] for x in lines) == ["offslot.base", "pair.base", "shelf.base", "talk.base", "twin.base"])
        lay({f"{BASE}/rows.jsonl": "\n".join(json.dumps(r) for r in [{"piece": "row.base", "kind": "auto", "moment": "m", "on": []}, {"piece": "gone.base", "kind": "leave"},
            *({"piece": f"{n}.base", "kind": "asleep"} for n in ("offslot", "pair", "shelf", "talk", "twin"))])})
        says("a row for a piece that is gone passed, or an old sleeper did not", [x.split(":")[0] for x in check(top, everyone)] == ["gone.base"])
        lines = " | ".join(check(top, everyone - {"shelf.base", "row.base"}))
        says(f"a new piece called asleep passed: {lines}", "shelf.base is new and its row says asleep" in lines)
        row = {"piece": "row.base", "kind": "auto", "moment": "m", "on": [{"event": "BeforeLunch", "matcher": "Bash|Saw"}], "example": {"events": [{"event": "Stop"}]}}
        says(f"a moment that can never come passed: {unknown(row)}", unknown(row) == "the event BeforeLunch, the tool Saw")
        says("a new row without an example passed", "row.base: its new row has no example" in lines)
        tally = {"row.py": {"came": ears.Counter(nothing=9), "sessions": {"a", "b"}, "last": "1"}, "row.base": {"came": ears.Counter(nothing=1), "sessions": {"c"}, "last": "2"}}
        says("a slot and its piece are two", ears.asleep(by_piece(tally, top)) == [("row.base", 10)])
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:     # an older branch, master half merged into it
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")} | {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
        env |= {f"GIT_{who}_{part}": "t@t.invalid" for who in ("AUTHOR", "COMMITTER") for part in ("NAME", "EMAIL")}

        def step(*args: str) -> None:
            subprocess.run(["git", "-C", tmp, *args], check=True, capture_output=True, env=env)

        def piece(name: str) -> None:
            (Path(tmp) / "loadout/kits/x" / name).mkdir(parents=True)
            (Path(tmp) / "loadout/kits/x" / name / "install.py").write_text("", encoding="utf-8")
            step("add", "-A")
            step("commit", "-qm", name)
        step("init", "-q", "-b", "trunk")
        piece("x.old")
        step("checkout", "-qb", "mine")
        piece("x.mine")
        step("checkout", "-q", "trunk")
        piece("x.theirs")
        step("update-ref", "refs/remotes/origin/master", "trunk")
        step("checkout", "-q", "mine")
        step("merge", "--no-commit", "--no-ff", "trunk")
        says(f"a piece master brings into a merge counts as this branch's: {master(Path(tmp))}", master(Path(tmp)) == {"x.old", "x.theirs"})
    for what in bad:
        print("  " + what)
    print("WAKES " + ("FAILED" if bad else "OK"))
    return int(bool(bad))


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if argv[:1] in (["check"], ["prove"]):
        faults = check() if argv[0] == "check" else prove(argv[1:] or None)
        print("\n".join(faults) or f"{argv[0].upper()} OK")
        return int(bool(faults))
    days = float(argv[argv.index("--days") + 1]) if "--days" in argv[:-1] else 0
    if argv and argv[0] not in ("ears", "asleep"):
        print(__doc__)
        return 2
    print(ears_page(days) if argv[:1] == ["ears"] else report(only_asleep=argv[:1] == ["asleep"]))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
