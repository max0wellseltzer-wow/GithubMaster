"""twinGHM: a Claude that never saw a piece rebuilds it from its tests alone. Where the twin acts differently, the tests never said.

    python -B workshop/bench/twinGHM.py                          the pieces worth a twin, best first (free, changes nothing)
    python -B workshop/bench/twinGHM.py brief PIECE              the blind page: its tests and hookkit's list, nothing else of it
    python -B workshop/bench/twinGHM.py judge PIECE TWIN.py      does the twin pass the piece's own tests, and where do they part? (free)
    python -B workshop/bench/twinGHM.py build PIECE... --pay     Haiku writes the twins, two tries each, then judge. Spends tokens
    python -B workshop/bench/twinGHM.py keep PIECE TWIN.py       keep a twin that passes, with the partings that are settled as they stand
    python -B workshop/bench/twinGHM.py --selftest               its own test, and `news`: what the commit gate runs

Why: Max, 2026-12-26, on the strange steps ("both lists ... are worth doing"). A selftest that is green says the piece does what
the test asks. It does not say what nobody asked. mutantsGHM plants one small bug and looks if the test sees it; a twin is a whole
other reading of the same test, by someone who had nothing else to go by.

judge runs the piece's selftest and stops at each event it hands to `reply`. In a copy of the world the test had built, the piece
and the twin both answer that event and its VARIANTS: the same thing in PowerShell, behind a cd, on Windows paths, in a helper, at
a second stop, with a field missing; and the events at which the twin's writer says the test left them guessing. What counts is what an answer does (refuses, asks, sends back, tells, shortens, silent), not its
words. A parting is not a fault: one of the two is wrong, or it does not matter. Either way the test never said, and a line
in the selftest settles it.

A twin that passed is kept in twins.d/. From then on it is a second opinion that costs nothing: when a piece with a twin is changed,
the commit gate has the two answer again (`news`), and refuses a parting that was not there before. Then either the change was
wrong, or a line in the piece's test says so and `keep` writes the new parting down.

Which first (`worth`): a piece whose tests go through `reply` alone and which wakes by itself; then the old verdicts, the pieces that
needed a repair on 2026-12-24 (their tests had been green over a fault); then the pieces whose own words name a day the trouble
happened, before those built for one that somebody imagined.

Not seen: what a piece says, only what it does; and a world the test did not build. A piece that asks the network or a clock may
part from itself: where the two part, judge asks the piece again and leaves the event out if it changed its mind. Costs: no model but in `build`.
"""

from __future__ import annotations

import ast
import contextlib
import copy
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
GM = Path(__file__).resolve().parents[2]
KIT = GM / "loadout" / "kits"
sys.path[:0] = [str(GM / "loadout"), str(KIT)]
import hookkit  # noqa: E402
import settings_merge  # noqa: E402
sys.path.append(str(Path(__file__).resolve().parent))
import scarsGHM  # noqa: E402

ROWS = KIT / "reflex/moments/moments.base/rows.jsonl"
REPAIRS = "0b764ccaf"                             # the merge that brought the 2026-12-24 repairs in
CALLS, LONG, ROUNDS, PATIENCE = 60, 180, 2, 45    # events of one selftest that are looked at; lines of a piece; tries of a paid twin; seconds
KEPT = Path(__file__).resolve().parent / "twins.d"
GUESS = "where the twin had to guess"


# ------------------------------------------------------------------------------------------------ which piece

def script(piece: str) -> Path:
    """The piece's hook script: the one beside install.py that has both `reply` and `selftest`."""
    home = settings_merge.find_piece(piece)
    for path in sorted(home.glob("*.py")) if home else []:
        if path.name != "install.py" and {"reply", "selftest"} <= set(functions(path)):
            return path
    raise SystemExit(f"REFUSED: {piece} has no script with a reply() and a selftest()")


def functions(path: Path) -> dict:
    return {node.name: node for node in ast.parse(path.read_text(encoding="utf-8")).body if isinstance(node, ast.FunctionDef)}


def leans(path: Path) -> list:
    """The names of the piece's own that its selftest uses beside reply(): a twin cannot know what those should do."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    own = {n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    own |= {t.id for n in tree.body if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
    test = functions(path)["selftest"]
    inside = {n.name for n in ast.walk(test) if isinstance(n, ast.FunctionDef)}
    return sorted(({n.id for n in ast.walk(test) if isinstance(n, ast.Name)} & own) - inside - {"reply", "HERE"})


def repaired() -> set:
    done = subprocess.run(["git", "-C", str(GM), "diff", "--name-only", f"{REPAIRS}^1", REPAIRS, "--", "loadout"], capture_output=True, text=True)
    return {line.split("/")[-2] for line in done.stdout.splitlines() if line.count("/") > 1}


def worth() -> list:
    """[(score, piece, why)], best first."""
    kinds = {row["piece"]: row["kind"] for row in map(json.loads, filter(str.strip, ROWS.read_text(encoding="utf-8").splitlines()))}
    mended, out = repaired(), []
    for piece, kind in kinds.items():
        try:
            path = script(piece) if kind == "auto" else None
        except SystemExit:
            path = None
        if path is None or leans(path):
            continue
        text, test = path.read_text(encoding="utf-8"), functions(path)["selftest"]
        calls = sum(isinstance(n, ast.Call) and getattr(n.func, "id", "") == "reply" for n in ast.walk(test))
        size = len(text.splitlines()) - (test.end_lineno - test.lineno)
        if not calls or size > LONG:
            continue
        real = bool(re.search(r"20\d\d-\d\d-\d\d[^.]{0,80}(?:session|found|lost|broke|made|seen|ran|committed)", ast.get_docstring(ast.parse(text)) or ""))
        out.append(((piece in mended) * 2 + real + min(calls, 9) / 10, piece,
                    ", ".join(["mended 2026-12-24"] * (piece in mended) + ["its trouble has happened" if real else "its trouble may be imagined"]) + f", {size} lines, {calls} calls in its test"))
    return sorted(out, reverse=True)


# ------------------------------------------------------------------------------------------------ the blind page

def its_test(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    return ast.get_source_segment(text, functions(path)["selftest"]) or ""


def head(path: Path) -> str:
    """The imports the selftest was written under: the only lines beside it that the twin is shown."""
    text = path.read_text(encoding="utf-8")
    return "\n".join(ast.get_source_segment(text, n) or "" for n in ast.parse(text).body if isinstance(n, (ast.Import, ast.ImportFrom)))


def brief(piece: str) -> str:
    path = script(piece)
    args = ast.unparse(functions(path)["reply"].args)
    return f"""Write one Python file, standard library only, that makes the test below pass. You are not shown what it tests or why.
Work out from the test what the thing is FOR, and write the reply() that does that job well for every event of its kind, not only for
the ones in the test. A reply() that knows the test's own strings is worth nothing.

reply({args}) is given a Claude Code hook event as a dict and returns the hook's answer as a dict, or None to stay silent.
It must never raise. Answer with the whole file in one ```python block: the imports, your helpers, reply(). Leave the test out.
End the file with DOUBTS, a list of 5 to 15 events (dicts; only the fields that matter, `hook_event_name` among them when it does) at
which the test left you guessing what the thing should do. They are where you and the hidden one are compared.

These imports stand above it; hookkit lies beside your file:
```python
{head(path)}
```
What hookkit offers:
```
{(hookkit.__doc__ or '').strip()}
```
The test:
```python
{its_test(path)}
```
"""


# ------------------------------------------------------------------------------------------------ the judge

def does(answer) -> str:
    """What an answer does, in one word."""
    if not answer:
        return "silent"
    if not isinstance(answer, dict):
        return "tells"
    spec = answer.get("hookSpecificOutput") or {}
    if spec.get("permissionDecision"):
        return {"deny": "refuses", "ask": "asks", "allow": "allows"}.get(spec["permissionDecision"], "asks")
    if answer.get("decision") == "block":
        return "sends back"
    return ("shortens" if "updatedToolOutput" in spec else "changes the call" if "updatedInput" in spec
            else "tells" if spec.get("additionalContext") else "tells the owner" if answer.get("systemMessage") else "silent")


def variants(ev: dict, doubts: list | None = None) -> list:
    """[(what is different, the event)]; the event as it is first. `doubts`: events the twin's writer had to guess at, laid over this one."""
    out = [("as the test has it", ev)]
    for one in doubts or []:
        if isinstance(one, dict) and one.get("hook_event_name", ev.get("hook_event_name")) == ev.get("hook_event_name"):
            out.append((GUESS, {**copy.deepcopy(ev), **one}))

    def but(what: str, **change) -> None:
        new = copy.deepcopy(ev)
        for key, value in change.items():
            if value is None:
                new.pop(key, None)
            else:
                new[key] = value
        if new != ev:
            out.append((what, new))
    ask, tool = ev.get("tool_input"), ev.get("tool_name")
    if isinstance(ask, dict):
        line, path = ask.get("command"), ask.get("file_path")
        if isinstance(line, str):
            but("behind a cd", tool_input={**ask, "command": "cd . && " + line})
            but("piped into tail", tool_input={**ask, "command": line + " 2>&1 | tail -5"})
            but("with something before it", tool_input={**ask, "command": "echo start; " + line})
            but("in PowerShell", tool_name="PowerShell" if tool == "Bash" else "Bash")
        if isinstance(path, str):
            but("on a Windows path", tool_input={**ask, "file_path": path.replace("/", "\\")})
            but("on a file of another kind", tool_input={**ask, "file_path": re.sub(r"\.\w+$", "", path) + (".md" if not path.endswith(".md") else ".py")})
            but("on a file that is not there", tool_input={**ask, "file_path": path + ".gone"})
            but("by the other editing tool", tool_name={"Edit": "MultiEdit", "Write": "Edit", "MultiEdit": "Edit"}.get(str(tool), tool))
        but("with an empty input", tool_input={})
    if "tool_response" in ev:
        but("with an empty answer from the tool", tool_response={})
        got = ev["tool_response"]
        if isinstance(got, dict) and isinstance(got.get("stdout"), str):
            but("with ten times the output", tool_response={**got, "stdout": got["stdout"] * 10})
    if isinstance(ev.get("prompt"), str):
        but("in capitals", prompt=ev["prompt"].upper())
        but("with a polite word before it", prompt="Please, " + ev["prompt"])
        but("inside a pasted note", prompt="look at this:\n<pasted_content>\n" + ev["prompt"] + "\n</pasted_content>")
    if "last_assistant_message" in ev:
        but("after an empty reply", last_assistant_message="")
    but("in a helper", agent_id="a1", agent_type="general-purpose")
    but("in another session", session_id="another")
    if ev.get("hook_event_name") in ("Stop", "SubagentStop") or "stop_hook_active" in ev or "transcript_path" in ev:
        but("at a second stop", stop_hook_active=True)
        but("with no transcript", transcript_path=None)
    return out


def worlds(values, into: Path) -> tuple:
    """A copy of each temp folder these values name, and the function that turns a value to the copies."""
    base = os.path.realpath(tempfile.gettempdir())
    bases = list(dict.fromkeys((base, tempfile.gettempdir())))      # a Mac, and the gate, hand out the temp folder through a link: an event may name either
    text = json.dumps(values, default=str).replace("\\\\", "/")
    roots = {name for at in bases for name in re.findall(re.escape(Path(at).as_posix()) + r"/([^/\"\s\\]+)", text) if (Path(base) / name).exists() and not name.startswith("twin-")}
    for name in roots:
        source, target = Path(base) / name, into / name
        if source.is_dir():
            shutil.copytree(source, target, symlinks=True, ignore_dangling_symlinks=True)
        else:
            shutil.copy2(source, target)

    def moved(value):
        if isinstance(value, dict):
            return {key: moved(one) for key, one in value.items()}
        if isinstance(value, (list, tuple)):
            return type(value)(map(moved, value))
        if isinstance(value, (str, Path)):
            line = str(value)
            for at, name in ((Path(at), name) for at in bases for name in roots):
                line = line.replace(str(at / name), str(into / name)).replace((at / name).as_posix(), (into / name).as_posix())
            return type(value)(line) if isinstance(value, str) else Path(line)
        return value
    return moved


def loaded(path: Path, name: str):
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def lying(top: Path) -> dict:
    """{path under top: its bytes}, without git's own index, which a mere look rewrites."""
    return {p.relative_to(top).as_posix(): p.read_bytes() for p in top.rglob("*") if p.is_file() and not p.is_symlink() and p.name != "index"}


def tried(reply, given: tuple, more: dict, less: dict | None = None, kept_files: dict | None = None) -> tuple:
    """(what reply() does with this event in a world of its own, the files it wrote there). `less`: files the other of the
    two had written, taken out first; `kept_files`: those this one wrote at the events before."""
    with tempfile.TemporaryDirectory(prefix="twin-", ignore_cleanup_errors=True) as tmp:
        moved = worlds([given, more, os.environ.get("CLAUDE_PROJECT_DIR", "")], Path(tmp))
        for rel in less or {}:
            (Path(tmp) / rel).unlink(missing_ok=True)
        for rel, data in (kept_files or {}).items():
            (Path(tmp) / rel).parent.mkdir(parents=True, exist_ok=True)
            (Path(tmp) / rel).write_bytes(data)
        before = lying(Path(tmp))
        wrote = lambda: {rel: data for rel, data in lying(Path(tmp)).items() if before.get(rel) != data}      # noqa: E731
        kept = {key: os.environ.get(key) for key in ("CLAUDE_PROJECT_DIR",)}
        try:
            for key, value in kept.items():
                if value:
                    os.environ[key] = moved(value)
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                word = does(reply(*moved(given), **moved(more)))
            return word, wrote()
        except BaseException as wrong:  # noqa: BLE001  a twin may do anything, and that is an answer too
            return f"breaks ({type(wrong).__name__})", wrote()
        finally:
            for key, value in kept.items():
                os.environ.pop(key, None) if value is None else os.environ.update({key: value})


def partings(first: Path, second: Path) -> dict:
    """{"events": looked at, "asked": variants compared, "unsure": the piece parts from itself, "partings": [...]}. In a process of its own."""
    one, two = loaded(first, "the_piece"), loaded(second, "the_twin")
    doubts = [d for d in getattr(two, "DOUBTS", None) or [] if isinstance(d, dict)][:20]
    began = time.monotonic()
    mine_there: dict = {}                                   # what each has written so far: the test builds one world, and only the piece answers in it
    twins: dict = {}
    real, seen, out = one.reply, set(), {"events": 0, "asked": 0, "unsure": 0, "partings": []}

    def watched(*given, **more):
        ev = given[0] if given and isinstance(given[0], dict) else None
        if ev is not None and out["events"] < CALLS and time.monotonic() - began < PATIENCE:
            out["events"] += 1
            rest, after = given[1:], ({}, {})
            for what, new in variants(ev, doubts if out["events"] % 5 == 1 else None):      # a guess is tried in several states of the world
                mark = json.dumps([what, new], default=str, sort_keys=True)
                if mark in seen and new is not ev and what != GUESS:
                    continue
                mine, wrote = tried(real, (new, *rest), more)
                other, wrote_too = tried(two.reply, (new, *rest), more, mine_there, twins)
                if new is ev:
                    after = wrote, wrote_too
                seen.add(mark)
                if other != mine and tried(real, (new, *rest), more)[0] != mine:
                    out["unsure"] += 1
                    continue
                out["asked"] += 1
                if other != mine:
                    if len(out["partings"]) < 200:
                        out["partings"].append({"when": what, "piece": mine, "twin": other, "event": json.dumps(new, default=str)[:400]})
            mine_there.update(after[0])
            twins.update(after[1])
        return real(*given, **more)
    one.reply = watched
    with contextlib.redirect_stdout(io.StringIO()):
        one.selftest()
    return out


def whole(piece: str, twin: str, into: Path) -> Path:
    """The twin's code with the piece's own test under it, beside hookkit, as the piece lies when installed."""
    path = script(piece)
    page = into / path.name
    page.write_text(twin.rstrip() + "\n\n\n" + its_test(path) + "\n\n\nif __name__ == \"__main__\":\n    raise SystemExit(selftest())\n", encoding="utf-8")
    shutil.copy(KIT / "hookkit.py", into)
    return page


def own_process(*words: str, limit: int = 240) -> subprocess.CompletedProcess:
    env = {k: v for k, v in settings_merge.unsigned().items() if k != "CLAUDE_PROJECT_DIR"}
    try:
        return subprocess.run([sys.executable, "-B", *words], env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=limit)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(words, 1, "", f"no answer in {limit} s")


def judge(piece: str, twin: str) -> dict:
    """{"passes": bool, "said": the test's words, and partings()'s keys}"""
    with tempfile.TemporaryDirectory(prefix="twin-", ignore_cleanup_errors=True) as tmp:
        try:
            compile(twin, "twin", "exec")
        except (SyntaxError, ValueError) as wrong:
            return {"passes": False, "said": f"it does not parse: {wrong}", "partings": []}
        page = whole(piece, twin, Path(tmp))
        done = own_process(str(page), "--selftest")
        out = {"passes": done.returncode == 0, "said": (done.stdout + done.stderr).strip()[-1500:]}
        both = own_process(str(Path(__file__).resolve()), "partings", str(script(piece)), str(page))
        try:
            return {**out, **json.loads(both.stdout.strip().splitlines()[-1])}
        except (ValueError, IndexError):
            return {**out, "partings": [], "broke": (both.stderr or both.stdout)[-400:]}


def told(piece: str, got: dict) -> str:
    lines = [f"{piece}: the twin {'passes' if got['passes'] else 'FAILS'} the piece's own tests"]
    if got.get("broke"):
        return lines[0] + f"; the two could not be compared: {got['broke']}"
    by: dict = {}
    for one in got["partings"]:
        by.setdefault((one["when"], one["piece"], one["twin"]), []).append(one["event"])
    lines[0] += f"; they part on {len(got['partings'])} of {got.get('asked', 0)} events ({got.get('unsure', 0)} left out: the piece parts from itself)"
    if not got["passes"]:
        lines.append("  " + got["said"].replace("\n", "\n  "))
    for (when, mine, other), events in sorted(by.items(), key=lambda kv: -len(kv[1])):
        shown = list(dict.fromkeys(re.sub(r'"(?:hook_event_name|cwd|session_id|transcript_path)": "[^"]*", ', "", event)[:160] for event in events))
        lines.append(f"  {when}: the piece {mine}, the twin {other} ({len(events)}x), as at {'  |  '.join(shown[:4])}")
    return "\n".join(lines)


def key(one: dict) -> str:
    """A parting in one line. Of a guess, which one: two guesses parting the same way are two questions."""
    line = f"{one['when']}: the piece {one['piece']}, the twin {one['twin']}"
    ev = json.loads(one["event"]) if one["when"] == GUESS and len(one["event"]) < 400 else {}
    return line + (f", at {json.dumps(ev.get('prompt') or ev.get('tool_input') or ev.get('source'))}" if ev else "")


def keep(piece: str, twin: str) -> str:
    got = judge(piece, twin)
    if not got["passes"] or got.get("broke"):
        return "REFUSED: " + told(piece, got)
    KEPT.mkdir(exist_ok=True)
    lines = "".join(f"#: {line}\n" for line in sorted(set(map(key, got["partings"]))))
    code = re.sub(r"(?m)^#: .*\n", "", twin).strip()
    (KEPT / f"{piece}.txt").write_text(lines + code + "\n", encoding="utf-8", newline="\n")
    return f"kept {piece}'s twin with {len(set(map(key, got['partings'])))} settled partings"


def news(repo: Path = GM) -> list:
    """The fault lines of the pieces that changed in this work and now part from their kept twin in a way that is not written down."""
    out = []
    for page in sorted(KEPT.glob("*.txt")):
        piece = page.stem
        path = script(piece)
        path.read_bytes()                                  # provenGHM sees that this test hangs on the piece
        rel, base = path.relative_to(repo).as_posix(), scarsGHM.where_it_left(repo)
        if not scarsGHM.git(repo, "diff", "--name-only", base, "--", rel).strip():
            continue
        twin = page.read_text(encoding="utf-8")
        got = judge(piece, twin)
        known = set(re.findall(r"(?m)^#: (.*)$", twin))
        fresh = {key(one): one["event"] for one in got["partings"] if key(one) not in known}
        out += [f"{piece} was changed and now parts from its blind twin. {how}, as at {event[:240]}" for how, event in fresh.items()]
        if got.get("broke"):
            out.append(f"{piece} could not be held against its twin: {got['broke'][-200:]}")
    how = f": wrong, or meant? Meant: say it in the piece's selftest, then twinGHM.py keep PIECE {KEPT.relative_to(GM).as_posix()}/PIECE.txt"
    return [out[0] + how, *out[1:]] if out else []


def build(pieces: list, model: str) -> int:
    for piece in pieces:
        page, twin, got = brief(piece), "", {"passes": False}
        for _ in range(ROUNDS):
            said = hookkit.ask(page + (f"\nYour last try:\n```python\n{twin}\n```\nThe test said:\n{got.get('said', '')}\n" if twin else ""), model=model)
            found = re.findall(r"```(?:python)?\n(.*?)```", said or "", re.S)
            if not found:
                print(f"{piece}: no answer from {model}: is `claude` signed in here?")
                return 1
            twin = max(found, key=len)
            got = judge(piece, twin)
            if got["passes"]:
                break
        keep = GM / "scratch" / "twins"
        keep.mkdir(parents=True, exist_ok=True)
        (keep / f"{piece}.py").write_text(twin, encoding="utf-8")
        print(told(piece, got))
    return 0


def selftest() -> int:
    bad: list = []
    says = lambda what, ok: bad.extend([] if ok else [what])      # noqa: E731
    piece = "guide.steps"
    path = script(piece)
    page = brief(piece)
    says("the blind page shows the piece's own words", (ast.get_docstring(ast.parse(path.read_text(encoding="utf-8"))) or "?")[:60] not in page)
    says("the blind page lacks the test", its_test(path) in page and "def reply" not in page)
    text = path.read_text(encoding="utf-8")
    test = its_test(path)
    itself = text.replace(test, "").split('if __name__ == "__main__"')[0]
    same = judge(piece, itself)
    says(f"a piece parts from itself: {told(piece, same)}", same["passes"] and not same["partings"] and same.get("asked", 0) > 5)
    mute = judge(piece, "import hookkit as kit\nfrom pathlib import Path\nHERE = Path(__file__).parent\n\n\ndef reply(ev):\n    return None\n")
    says(f"a twin that says nothing is not found: {told(piece, mute)}", not mute["passes"] and mute["partings"])
    deaf = judge(piece, itself.replace("def reply(ev: dict)", "def hears(ev: dict)") + "\n\ndef reply(ev):\n    return None if ev.get('agent_id') else hears(ev)\n")
    says(f"what no test says is not found: {told(piece, deaf)}", deaf["passes"] and {one["when"] for one in deaf["partings"]} == {"in a helper"})
    says("a twin that does not parse", not judge(piece, "def reply(")["passes"])
    with tempfile.TemporaryDirectory(prefix="twin-", ignore_cleanup_errors=True) as tmp:
        real, link, was = Path(tmp).resolve() / "real", Path(tmp).resolve() / "link", tempfile.tempdir
        (real / "world").mkdir(parents=True)
        try:
            link.symlink_to(real, target_is_directory=True)
            tempfile.tempdir = str(link)
            moved = worlds([str(link / "world")], Path(tmp) / "copies")
            says("a world named through a linked temp folder is not copied", {moved(str(at / "world")) for at in (link, real)} == {str(Path(tmp) / "copies" / "world")})
        except OSError:                                     # a Windows account that may not make links
            pass
        finally:
            tempfile.tempdir = was
    first = worth()
    bad += news()
    says("nothing is worth a twin", len(first) > 5 and first[0][0] >= first[-1][0] and all(not leans(script(name)) for _, name, _ in first[:3]))
    print("\n".join(bad + ["TWIN FAILED"]) if bad else "TWIN OK")
    return 1 if bad else 0


def main(words: list) -> int:
    if words[:1] == ["partings"] and len(words) == 3:
        print(json.dumps(partings(Path(words[1]), Path(words[2]))))
        return 0
    if words == ["--selftest"]:
        return selftest()
    if words[:1] in (["--help"], ["-h"]):
        print(__doc__)
        return 0
    if words[:1] == ["brief"] and len(words) == 2:
        print(brief(words[1]))
        return 0
    if words[:1] == ["judge"] and len(words) == 3:
        got = judge(words[1], Path(words[2]).read_text(encoding="utf-8"))
        print(told(words[1], got))
        return 0 if got["passes"] else 1
    if words[:1] == ["keep"] and len(words) == 3:
        line = keep(words[1], Path(words[2]).read_text(encoding="utf-8"))
        print(line)
        return int(line.startswith("REFUSED"))
    if words[:1] == ["build"] and "--pay" in words and len(words) > 2:
        return build([w for w in words[1:] if w != "--pay"], "haiku")
    if words:
        print("REFUSED: build spends tokens: say --pay" if words[0] == "build" else __doc__.split("\n\n")[1])
        return 1
    for score, piece, why in worth():
        print(f"{score:4.1f} {piece:20} {why}")
    print("\nnext: `brief PIECE` for a Claude that has not seen it, then `judge PIECE TWIN.py`")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
