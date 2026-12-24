"""gauntletGHM - a workspace's hooks under the conditions of Max's PC, on any machine. No session, no tokens.

    ghm gauntlet <ws> [<ws> ...]      every hook the settings run, on a copy, under each strain; exit 1 on a finding
    ghm gauntlet <ws> --quick         only the hooks of the cheap, frequent events (the physiotherapist's own list)
    ghm gauntlet <ws> --only cp1252   one strain (may repeat)
    ghm gauntlet <ws> --no-own        skip the workspace's own gauntlet and replay tests
    ghm gauntlet --list               the strains, and what each one replays
    python loadout/gauntletGHM.py --selftest

Most of a week's fixes came from things that showed on the PC only (2026-12-08 to 12-14: a cp1252 console, a path
with a space, Windows paths in an event, two sessions writing at once, a session killed by an app restart). Each
repo found and pinned its own in its own tests. This is one suite any repo's hooks can be put through, on Linux
too, so a hook copied from one repo to the next is not found out on the PC a second time.

Built from parts that were already here:
    dechch's incident replays     the rule (tests/test_replays.py): a thing that went wrong on the PC is driven
                                  again through the real hook process. Here each strain names what it replays
    Deck's gauntlet               real processes, a throwaway home, no mocks (tests/test_gauntlet_core.py); its
                                  promises as strains for any hook: many at once, killed at any moment, cp1252
    the physiotherapist           the hooks in force, each event's body, a hook run as Claude Code runs it (Git's
                                  bash on Windows): hooks_of, tools_for, event_json, hook_call
    quarantine                    the copy of the workspace and the throwaway HOME (copy_in, playGHM.make_env)
warmrun was looked at for speed and left out: hook commands are `python -S -B "<path>"` run by a shell, which it
does not take, and it does not fork on Windows at all.

Each hook first gets its plain event, twice. A hook whose plain call ends in a traceback or no answer, or whose
answer changes between the two, is `not judged` (a strain could prove nothing about it). Then each strain: a
FOUND is a hook that answered its plain event and, under the strain, ends in another exit code, a traceback or no
answer. `backslash` is judged against the same event with the same path written with forward slashes: neither
file is there, so what is found is the way the path is written and never a missing file. The workspace's own
tests/test_gauntlet*.py and tests/test_replays*.py are run last, in the workspace.

Everything a hook does it does in the copy, with HOME a throwaway; the network and other processes are not held
back (quarantine's limit). A strain made on Linux is a likeness: the PC itself is still the last word.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
WAIT = 30          # seconds one hook call may take
SLOW = 8           # a hook slower than this on its plain event is not put through the strains
MANY = 6           # hooks started at once by `parallel`
OWN_WAIT = 900     # seconds one of the workspace's own test files may take
ODD = "caf\u00e9 \u201cquoted\u201d \u2192 \u2713"   # the arrow and tick cannot be written in cp1252; the closing
#                                                      quote's UTF-8 bytes hold 0x9D, which cp1252 cannot read
STRAINS = {
    "cp1252": "the PC's console code page: stdin and stdout are cp1252, and the event holds text it cannot carry "
              "(Deck gauntlet: what one session saves the next reads back, even on a cp1252 console)",
    "backslash": "the event's file path, command and prompt hold a path as Windows writes it, drive letter, backslashes "
                 "and a space (deck PR 126: Windows paths kept intact; GithubMaster 2026-12-04: a quoted path with a space)",
    "spaces": "the workspace in a folder whose name has a space and an accent: $CLAUDE_PROJECT_DIR unquoted splits "
              "in two (GithubMaster 2026-12-23: a hook command that is one quoted path)",
    "crlf": "Windows line ends inside the event's text and after it "
            "(GithubMaster CI: the selftests again with Windows newlines)",
    "parallel": f"{MANY} calls at once, as two sessions and their helpers make on one PC "
                "(Deck and dechch gauntlets: many writers at once lose nothing)",
    "killed": "the hook is stopped part way, then called again: what it left must not break the next call "
              "(Deck and dechch gauntlets: a writer killed at any moment; deck-lab 2026-12-09: the app restart)",
    "python3": "the command starts `python3`, a program Windows does not have (read, not run) "
               "(Ember docs/05-league: test lines that call python3)",
}
PYTHON3 = re.compile(r"(?:^|[\s;&|(])python3(?:\.\d+)?(?=\s|$)")   # the bare program name, not a path or a file's name
SHOWN = 70         # the end of a command is shown: its file name is there
WIN, NIX = "C:\\Users\\Max\\my project\\src\\app.py", "/Users/Max/my project/src/app.py"    # one path, written both ways
CALM = ["-c", "user.name=gauntlet", "-c", "user.email=g@g", "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false",
        "-c", "core.safecrlf=false", "-c", f"core.hooksPath={os.devnull}"]     # the copy's repo answers to no machine config


def body(physio, hook: dict, tool: str, ws: Path, strain: str = "") -> bytes:
    """The event a hook is handed: the physiotherapist's, changed as the strain says."""
    event = json.loads(physio.event_json(hook["event"], tool, ws))
    put = event.get("tool_input", {})
    if strain == "cp1252":
        event.update({k: f"{event[k]} {ODD}" for k in ("prompt", "message") if k in event})
        put.update({k: f"{v} {ODD}" if k == "command" else str(Path(v).with_name(f"{ODD}.md")) for k, v in put.items()})
        event["note"] = ODD
    elif strain in ("backslash", "slash"):               # `slash` is no strain: it is what `backslash` is judged against
        path = WIN if strain == "backslash" else NIX
        event.update({k: f"{event[k]} {path}" for k in ("prompt", "message") if k in event})
        put.update({k: f"echo {path}" if k == "command" else path for k in put})
    elif strain == "crlf":
        event.update({k: "line one\r\nline two" for k in ("prompt", "message") if k in event})
        put.update({k: "echo one\r\necho two" for k in put if k == "command"})
        return json.dumps(event).encode("utf-8") + b"\r\n"
    return json.dumps(event).encode("utf-8")


def start(physio, hook: dict, stdin: bytes, ws: Path, env: dict, strain: str = ""):
    """The hook started as Claude Code starts it, its event already handed over (so several can run at once)."""
    call = physio.hook_call(hook["command"], ws)
    more = {"PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"} if strain == "cp1252" else {}
    proc = subprocess.Popen(call["args"], shell=call["shell"], cwd=ws, env={**env, "CLAUDE_PROJECT_DIR": str(ws), **more},
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            start_new_session=os.name != "nt")
    try:
        proc.stdin.write(stdin)
        proc.stdin.close()
    except OSError:
        pass                # it ended before it read: its exit code says the rest
    proc.stdin = None
    return proc


def stop(proc) -> None:
    """End the hook and whatever it started (its own process group, where there is one)."""
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
        else:
            os.killpg(proc.pid, 9)
    except OSError:
        pass
    proc.kill()


def answer(proc, wait: float = WAIT) -> tuple:
    """(exit code or 'no answer', whether it ended in a traceback, the last line it wrote to stderr)."""
    try:
        _, err = proc.communicate(timeout=wait)
    except subprocess.TimeoutExpired:
        stop(proc)
        proc.communicate()
        return "no answer", False, f"none in {wait:g} s"
    except OSError as error:
        return "no answer", False, str(error)
    lines = err.decode("utf-8", "replace").strip().splitlines()
    return proc.returncode, any(line.startswith("Traceback (most recent call last)") for line in lines), (lines or [""])[-1][:160]


def ask(physio, hook: dict, tool: str, ws: Path, env: dict, strain: str = "") -> tuple:
    try:
        return answer(start(physio, hook, body(physio, hook, tool, ws, strain), ws, env, strain))
    except OSError as error:
        return "no answer", False, str(error)


def spaceless() -> str | None:
    """A temp folder with no space in its path, for the copy: the machine's own, else the system's. None: there is
    none, and then every call is already made under `spaces` (a Windows user name with a space puts one in TEMP)."""
    system = os.path.join(os.environ["SystemRoot"], "Temp") if os.environ.get("SystemRoot") else ""
    for place in (tempfile.gettempdir(), "/tmp", "/var/tmp", system):
        if place and not re.search(r"\s", place) and os.path.isdir(place) and os.access(place, os.W_OK):
            return place
    return None


def linked(root: Path, ws: Path) -> Path | None:
    """The copy again under a name with a space and an accent: a link, on Windows a junction. None: not possible here."""
    for name in ("my w\u00f6rk space", "my work space"):           # an ASCII locale cannot name the first at all
        link = root / name
        try:
            if os.name == "nt":
                done = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(ws)], capture_output=True)
                if done.returncode == 0:
                    return link
            else:
                os.symlink(ws, link, target_is_directory=True)
                return link
        except (OSError, UnicodeError):
            continue
    return None


def gauntlet(ws: Path, root: Path, only: list | None = None, quick: bool = False, home: Path | None = None) -> tuple[list, dict]:
    """(lines, counts) for one workspace's hooks, run in a copy under root."""
    import physiotherapistGHM as physio
    import playGHM
    import quarantineGHM
    quarantineGHM.copy_in(ws, home or Path.home(), root)
    box, env = root / "ws", playGHM.make_env(root)
    for words in (["init", "-q", "--template="], ["add", "-A"], ["commit", "-q", "-m", "copy"]):
        subprocess.run(["git", *CALM, *words], cwd=box, capture_output=True, env=env)      # hooks ask git about the folder
    strains = [s for s in STRAINS if not only or s in only]
    spaced = bool(re.search(r"\s", str(root)))
    link = linked(root, box) if "spaces" in strains and not spaced else None
    lines, count = [], {"hooks": 0, "calls": 0, "found": 0, "unjudged": 0}
    for hook in physio.hooks_of(box):
        if quick and (hook["event"] not in physio.PROBE_EVENTS or hook["async"]):
            continue
        tool = physio.tools_for(hook)[0]
        shown = hook["command"] if len(hook["command"]) <= SHOWN else "..." + hook["command"][-SHOWN:]
        name = f"{hook['event']}{' ' + tool if tool else ''} `{shown}`"
        count["hooks"] += 1

        def found(strain: str, got: tuple, base: tuple, where: str) -> None:
            count["found"] += 1
            what = got[0] if isinstance(got[0], str) else f"exit {got[0]}" + (" and a traceback" if got[1] else "")
            lines.append(f"FOUND      {strain:<9} {name}: {what}, where {where} gave exit {base[0]}"
                         + (f" ({got[2]})" if got[2] else ""))
        if "python3" in strains and PYTHON3.search(hook["command"]):
            count["found"] += 1
            lines.append(f"FOUND      python3   {name}: Windows has no `python3`; the installers write `python`")
        began = time.monotonic()
        plain = ask(physio, hook, tool, box, env)
        took = time.monotonic() - began
        again = ask(physio, hook, tool, box, env) if took <= SLOW else plain
        count["calls"] += 2
        why = (f"its plain event gives {plain[0]}" + (f" ({plain[2]})" if plain[2] else "") if isinstance(plain[0], str) else
               f"its plain event ends in a traceback ({plain[2]})" if plain[1] else f"its plain event takes {took:.0f} s" if took > SLOW else
               f"its plain answer changes from call to call (exit {plain[0]}, then {again[0]})" if again[:2] != plain[:2] else "")
        if why:
            count["unjudged"] += 1
            lines.append(f"not judged {name}: {why}")
            continue
        for strain in strains:
            base, where = plain, "its plain event"
            if strain == "backslash":
                if body(physio, hook, tool, box, "slash") == body(physio, hook, tool, box):
                    continue                                     # an event with no path, command or prompt in it
                base, where = ask(physio, hook, tool, box, env, "slash"), f"the same path written {NIX}"
                count["calls"] += 1
                if isinstance(base[0], str) or base[1]:
                    continue                                     # it cannot take a file that is not there: nothing to judge
                got = [ask(physio, hook, tool, box, env, strain)]
            elif strain in ("cp1252", "crlf"):
                got = [ask(physio, hook, tool, box, env, strain)]
            elif strain == "spaces" and link:
                got = [ask(physio, hook, tool, link, env)]
            elif strain == "parallel":
                procs = [start(physio, hook, body(physio, hook, tool, box), box, env) for _ in range(MANY)]
                got = [answer(proc) for proc in procs]
            elif strain == "killed":
                for part in (0.1, 0.5):
                    proc = start(physio, hook, body(physio, hook, tool, box), box, env)
                    time.sleep(min(took * part, 2.0))
                    stop(proc)
                    proc.wait()
                got = [ask(physio, hook, tool, box, env)]
            else:
                continue
            count["calls"] += len(got) + (2 if strain == "killed" else 0)
            bad = [g for g in got if g[:2] != base[:2]]
            if bad:
                found(strain, bad[0], base, where)
    if "spaces" in strains and not link:
        lines.append("not run    spaces: " + ("this machine has no temp folder without a space in its path, so every call "
                                               "above was already made under it" if spaced else
                                               "no link with a space in its name could be made here"))
    return lines, count


def own_tests(ws: Path) -> list[tuple[str, bool, str]]:
    """The workspace's own gauntlet and replay test files, each run where it lives: (file, passed, its last line)."""
    out = []
    for path in sorted([*ws.glob("tests/test_gauntlet*.py"), *ws.glob("tests/test_replays*.py")]):
        module = ["-m", "unittest", f"tests.{path.stem}"] if (ws / "tests" / "__init__.py").is_file() else \
            ["-m", "unittest", "discover", "-s", "tests", "-p", path.name]
        try:
            run = subprocess.run([sys.executable, "-B", *module], cwd=ws, capture_output=True, text=True, encoding="utf-8",
                                 errors="replace", timeout=OWN_WAIT, stdin=subprocess.DEVNULL)
            said = (run.stderr.strip().splitlines() or run.stdout.strip().splitlines() or [""])
            counted = next((line for line in said if line.startswith("Ran ")), "")
            out.append((f"tests/{path.name}", run.returncode == 0, f"{counted}: {said[-1]}".strip(": ")))
        except (OSError, subprocess.TimeoutExpired) as error:
            out.append((f"tests/{path.name}", False, type(error).__name__))
    return out


def report(ws: Path, only: list | None = None, quick: bool = False, own: bool = True, home: Path | None = None) -> tuple[int, list[str]]:
    root = Path(tempfile.mkdtemp(prefix="ghm-gauntlet-", dir=spaceless()))
    began = time.monotonic()
    try:
        lines, count = gauntlet(ws, root, only, quick, home)
    finally:
        shutil.rmtree(root, ignore_errors=True)
    failed = 0
    for name, passed, last in own_tests(ws) if own else []:
        failed += not passed
        lines.append(f"{'own        ' if passed else 'FOUND      own       '}{name}: {last}")
    bad = count["found"] + failed
    lines.append(f"GAUNTLET {ws.name}: {'HELD' if not bad else f'{bad} FOUND'}: {count['hooks']} hooks, {count['calls']} calls on a copy"
                 + (f", {count['unjudged']} not judged" if count["unjudged"] else "") + f", {time.monotonic() - began:.0f} s")
    return (1 if bad else 0), lines


def selftest() -> int:
    """Hooks written to fail under one strain each, and one that holds under all."""
    hooks = {
        "good": "import json, sys\nev = json.loads(sys.stdin.buffer.read().decode('utf-8'))\nsys.stdout.buffer.write(b'ok')\n",
        "charmap": "import json, sys\nprint(json.load(sys.stdin).get('prompt'))\n",
        "winpath": "import json, re, sys\nev = json.loads(sys.stdin.buffer.read())\nre.sub('WHERE', ev['prompt'], 'said WHERE')\n",
        "newline": "import json, sys\nev = json.loads(sys.stdin.buffer.read())\nassert '\\r' not in ev.get('prompt', '')\n",
        "racer": "import os, sys, time\nfrom pathlib import Path\nsys.stdin.buffer.read()\nlock = Path(os.environ['CLAUDE_PROJECT_DIR']) / 'racer.lock'\n"
                 "fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)\nos.close(fd)\ntime.sleep(0.3)\nlock.unlink()\n",
        "torn": "import os, sys, time\nfrom pathlib import Path\nsys.stdin.buffer.read()\nmark = Path(os.environ['CLAUDE_PROJECT_DIR']) / 'torn.half'\n"
                "assert not mark.exists(), 'a half-written state'\nmark.write_text('x')\ntime.sleep(0.6)\nmark.unlink()\n",
        "loud": "raise SystemExit(sum(1 for _ in open('/no/such/file')))\n",
    }
    python = f'"{Path(sys.executable).as_posix()}"'
    with tempfile.TemporaryDirectory(prefix="ghm-gauntlet-test-") as tmp:
        ws, home = Path(tmp) / "ws", Path(tmp) / "home"
        (ws / ".claude" / "hooks").mkdir(parents=True)
        (ws / "tests").mkdir()
        (home / ".claude").mkdir(parents=True)
        for name, text in hooks.items():
            (ws / ".claude" / "hooks" / f"{name}.py").write_text(text, encoding="utf-8")
        quoted = lambda name: {"type": "command", "command": f'{python} "$CLAUDE_PROJECT_DIR/.claude/hooks/{name}.py"', "timeout": 1800}  # noqa: E731
        bare = {"type": "command", "command": f"{python} $CLAUDE_PROJECT_DIR/.claude/hooks/good.py", "timeout": 1800}
        three = {"type": "command", "command": 'python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/good.py"', "timeout": 1800}
        (ws / ".claude" / "settings.json").write_text(json.dumps({"hooks": {
            "UserPromptSubmit": [{"hooks": [quoted(n) for n in ("good", "charmap", "winpath", "newline", "racer", "torn", "loud")] + [bare]}],
            "Stop": [{"hooks": [three]}]}}), encoding="utf-8")
        (ws / "tests" / "test_gauntlet_mine.py").write_text("import unittest\nclass T(unittest.TestCase):\n    def test_a(self):\n        pass\n", encoding="utf-8")
        (ws / "tests" / "test_replays.py").write_text("import unittest\nclass T(unittest.TestCase):\n    def test_a(self):\n        self.fail('an incident came back')\n", encoding="utf-8")
        code, lines = report(ws, home=home)
        said = "\n".join(lines)
        want = {"cp1252": "charmap.py", "backslash": "winpath.py", "crlf": "newline.py", "parallel": "racer.py", "killed": "torn.py"}
        for strain, name in want.items():
            assert any(line.startswith(f"FOUND      {strain:<9} UserPromptSubmit") and name in line for line in lines), (strain, said)
        assert not any("good.py" in line and line.startswith("FOUND") and "python3" not in line and "spaces" not in line for line in lines), said
        assert any(line.startswith("not judged ") and "loud.py" in line and "traceback" in line for line in lines), said
        assert any(line.startswith("FOUND      python3   Stop") for line in lines), said
        assert any(line.startswith(("FOUND      spaces ", "not run    spaces")) and ("good.py" in line or "not run" in line) for line in lines), said
        assert "own        tests/test_gauntlet_mine.py: Ran 1 test" in said and "FOUND      own       tests/test_replays.py" in said, said
        assert code == 1 and " FOUND: 9 hooks, " in lines[-1] and "1 not judged" in lines[-1], lines[-1]
        assert not (ws / "racer.lock").exists() and not (ws / "torn.half").exists(), "a hook ran in the workspace itself"
        only = report(ws, only=["crlf"], quick=True, own=False, home=home)
        assert [line.split()[1] for line in only[1] if line.startswith("FOUND")] == ["crlf"] and "8 hooks" in only[1][-1], only
        (ws / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"UserPromptSubmit": [{"hooks": [quoted("good")]}]}}), encoding="utf-8")
        (ws / "tests" / "test_replays.py").unlink()
        held = report(ws, home=home)
        assert held[0] == 0 and held[1][-1].startswith("GAUNTLET ws: HELD: 1 hooks, "), held
    assert PYTHON3.search('python3 "x.py"') and PYTHON3.search("cd x && python3.11 x.py") and not PYTHON3.search('python "python3_notes.py"')
    assert not PYTHON3.search('"/usr/bin/python3" x.py') and not PYTHON3.search("/usr/bin/python3 x.py")
    assert set(STRAINS) == {"cp1252", "backslash", "spaces", "crlf", "parallel", "killed", "python3"}
    print("gauntletGHM selftest OK")
    return 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return selftest()
    if argv[:1] == ["--list"]:
        print("\n".join(f"{name:<10} {what}" for name, what in STRAINS.items()))
        return 0
    only = [argv[i + 1] for i, a in enumerate(argv[:-1]) if a == "--only"]
    places = [a for i, a in enumerate(argv) if not a.startswith("-") and (i == 0 or argv[i - 1] != "--only")]
    flags = {a for a in argv if a.startswith("-")}
    if not places or flags - {"--quick", "--only", "--no-own"} or set(only) - set(STRAINS) or ("--only" in flags and not only):
        print(__doc__.split("\n\n")[1])
        return 2
    code = 0
    for place in places:
        ws = Path(place).resolve()
        if not ws.is_dir():
            print(f"REFUSED: {ws.as_posix()} is not a folder")
            return 2
        one, lines = report(ws, only or None, "--quick" in flags, "--no-own" not in flags)
        print("\n".join(lines))
        code = max(code, one)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
