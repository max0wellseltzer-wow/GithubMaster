"""pressGHM: one press starts a whole GHM process, here or on the owner's other machine, and code walks it.

    ghm press                                every button: its name, who does its steps, what it is for
    ghm press NAME [args]                    press it here. Code walks each step code can do; it stops at the first it cannot
    ghm press NAME                           pressed again while it stands in this checkout: on from where it stopped
    ghm press NAME --on pc|cloud|any         press it for another machine: git holds the press on origin's branch baton-held
    ghm press inbox                          the presses that wait for this machine, each taken and walked, oldest first
    ghm press inbox --look                   the same list, and nothing is taken
      options: --ws DIR (default: here)      --fenced (no free arguments; the dashboard adds it)
    python -B loadout/pressGHM.py --selftest

A button is one of two things that were there before, and this file is only the door to both:
a process is a line of loadout/baton/lines.txt (batonGHM.py walks it and keeps its proof), and a chain is a button of
chainGHM.py (ghm commands in a row). To add a process, add a line there: it is a button at once, in every place below.

Where it can be pressed: a terminal (`ghm press`), a Claude session in the cloud or on the PC (`/press NAME`), and the
dashboard's Buttons page (`ghm serve`). A press for another machine runs when somebody there looks: a session start there
says that one waits (the doctor's line, from what was last fetched), and `ghm press inbox` takes it. Nothing wakes by itself.

The fence: a press that came from another machine or from the dashboard may not carry free arguments, because a line such
as `dock` runs the words it is given. Only `button` carries one, and it must be the name of a chain this machine has.
A step that spends money is refused without the owner's yes, as everywhere in baton.
"""

from __future__ import annotations

import argparse
import contextlib
import difflib
import io
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] * (str(HERE) not in sys.path)
import batonGHM as baton  # noqa: E402
import chainGHM as chain  # noqa: E402

DATA = Path(os.environ.get("GHM_DATA") or Path.home() / ".githubmaster")
MACHINES = ("pc", "cloud", "any")
SHIP = HERE / "kits" / "limit" / "breath" / "breath.ship" / "ship.py"
CHAIN = "button"                     # the line that carries a chain, so git can hold one like any other process


def machine() -> str:
    """Which of the owner's machines this is: a cloud session says so itself."""
    return "cloud" if os.environ.get("CLAUDE_CODE_REMOTE") == "true" else "pc"


def free(line: dict) -> bool:
    """Whether a line is handed words by whoever presses it."""
    return any("{" in arg for state in line["states"].values() if state["verb"] == "run" for arg in state["args"])


def fence(name: str, args: list, every: dict, chains: dict) -> str:
    """Why a press that nobody typed on this machine may not run; '' when it may."""
    if name not in every:
        return f"no process named {name} here: this GHM is older than the press"
    if name == CHAIN:
        return "" if len(args) == 1 and args[0] in chains else f"no chain named {' '.join(args) or '(none)'} here"
    if args or free(every[name]):
        return f"{name} takes words of your own, so it is pressed in a terminal on the machine it runs on"
    return ""


def who(line: dict) -> str:
    """Its steps by who does them: `5 code, 2 mind`."""
    names = {"run": "code", "mind": "mind", "ask": "you", "wait": "clock"}
    count = {n: sum(names[s["verb"]] == n for s in line["states"].values()) for n in names.values()}
    return ", ".join(f"{n} {name}" for name, n in count.items() if n)


def described(data: Path = DATA) -> list:
    """Every button, for the list and for the apps (`ghm api chains`, key `processes`)."""
    return [{"name": name, "label": line["for"], "steps": who(line), "free": free(line), "machine": line.get("machine", False)}
            for name, line in baton.lines().items() if name != CHAIN]


def listing(data: Path) -> str:
    rows = [f"  {one['name']:12} {one['steps']:22} {one['label']}" for one in described(data)]
    chains = [f"  {name:12} {len(steps)} ghm command{'s' * (len(steps) != 1):16} {label}" for name, (label, steps) in chain.every(data).items()]
    return "\n".join(["processes (code walks them, and stops where a mind or you must answer):", *rows,
                      "chains (ghm commands in a row):", *chains,
                      "ghm press NAME   here     ghm press NAME --on pc|cloud   on the other machine     ghm press inbox   what waits here"])


def near(name: str, names: list) -> str:
    close = difflib.get_close_matches(name, names, n=3, cutoff=0.5)
    return f"REFUSED: no button named {name!r}." + (f" Nearest: {', '.join(close)}." if close else "") + " ghm press lists them"


# ---- on another machine --------------------------------------------------------------------------------------

def anchor(ws: str, line: dict) -> tuple:
    """(commit, branch) the press is about. A process about the work is about this branch, which must be pushed. One about
    the machine is about no branch: the newest commit both have for sure is where this branch left the default one."""
    head, branch = baton.git(ws, "rev-parse", "HEAD"), baton.git(ws, "rev-parse", "--abbrev-ref", "HEAD")
    if line.get("machine"):
        trunk = subprocess.run(["git", "-C", ws, "symbolic-ref", "-q", "--short", "refs/remotes/origin/HEAD"],
                               capture_output=True, text=True).stdout.strip()
        for name in filter(None, (trunk, "origin/master", "origin/main")):
            base = subprocess.run(["git", "-C", ws, "merge-base", "HEAD", name], capture_output=True, text=True)
            if not base.returncode:
                return base.stdout.strip(), name.removeprefix("origin/")
    if baton.git(ws, "status", "--porcelain", "--untracked-files=no"):
        raise SystemExit("REFUSED: uncommitted changes, which the other machine cannot see. Commit and push them first")
    if not baton.pushed(ws, head, branch):
        raise SystemExit(f"REFUSED: {head[:9]} is on no remote. Push {branch} first, or the other machine has nothing to work on")
    return head, branch


def post(name: str, args: list, on: str, ws: str, every: dict, chains: dict) -> int:
    """Git holds a press until the machine it is for takes it."""
    why = fence(name, args, every, chains)
    if why:
        raise SystemExit(f"REFUSED: {why}")
    if "origin" not in baton.git(ws, "remote").split():
        raise SystemExit("REFUSED: this repo has no origin, so no other machine can see a press")
    line = every[name]
    commit, branch = anchor(ws, line)
    say = f"pressed on {machine()} for {on}: {' '.join([name, *args])}"
    first = {"state": next(iter(line["states"])), "by": "session", "verdict": "start", "say": say, "commit": commit}
    return baton.hold(ws, {"next": "session", "on": on, "from": machine(), "say": say, "line": name, "at": first["state"], "args": args,
                           "branch": branch, "commit": commit, "trail": [first]})


def presses(rows: dict, here: str) -> list:
    """The waiting presses this machine may take, oldest first."""
    return sorted((row for row in rows.values() if row["state"] == "waits" and row["baton"].get("on") in (here, "any")),
                  key=lambda row: row["since"])


def inbox(ws: str, every: dict, chains: dict, look: bool) -> int:
    """Take each press meant for this machine and walk it. One that stops for a mind or the owner stays in the checkout,
    so the rest wait: a checkout holds one baton."""
    rows = presses(baton.rows_at(ws, baton.ledger(ws)[1]), machine())
    for number, row in enumerate(rows):
        out = row["baton"]
        why = fence(out["line"], list(out.get("args") or []), every, chains)
        if look or why:
            print(f"{row['job']}  {out['say']}  (for {baton.ago(time.time() - row['since'])})" + (f"\n    REFUSED: {why}" if why else ""))
            continue
        if baton.held(ws).is_file():
            print(f"INBOX: {len(rows) - number} still wait: this checkout holds a baton. Finish it, then ghm press inbox")
            return 0
        print(f"PRESS {row['job']}: {out['say']}", flush=True)
        try:
            code = baton.main(["take", row["job"], "--ws", ws])
        except SystemExit as no:             # its branch is not here, or another session was quicker: the next may still run
            print(no)
            code = 1
        if code == 2:
            return code
    print(f"INBOX: {len(rows)} press{'es' * (len(rows) != 1)} for this machine ({machine()})")
    return 0


# ---- steps that ship.py knows how to do, in the checkout the baton is about -----------------------------------------

def ship(verb: str, ws: str) -> int:
    """`ship.py VERB` run in WS (a station's own folder is GithubMaster's). `loose`: does the checkout hold work no commit has?"""
    if verb == "loose":
        names = sorted(baton.files(ws))
        print(f"LOOSE: {len(names)} files no commit holds: {', '.join(names[:5])}" if names else "LOOSE: 0 files")
        return 1 if names else 0
    return subprocess.run([sys.executable, "-B", str(SHIP), verb], cwd=ws).returncode


# ---- the command -------------------------------------------------------------------------------------------------------

def press(name: str, args: list, ws: str, every: dict, chains: dict) -> int:
    if name in every:
        place = baton.held(ws)
        if place.is_file() and not args:
            lies = json.loads(place.read_text(encoding="utf-8"))
            if lies["line"] == name:
                state = every[name]["states"].get(lies["at"], {"verb": ""})
                if lies.get("why") == "mind" and state["verb"] == "mind":      # it waits for an answer: say the step again
                    lies.pop("why")
                    return baton.told(lies, every, "mind", ws, False, baton.skills())
                return baton.main(["go", "--ws", ws])
        return baton.main(["start", name, *args, "--ws", ws])
    return chain.main(["chain", "run", name, ws], DATA)


def main(argv: list | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["--selftest"]:
        return selftest()
    if argv[:1] == ["ship"] and len(argv) == 3 and argv[1] in ("loose", "sync", "gate", "push", "pr"):
        return ship(argv[1], argv[2])          # the stations of the line `ship`; `press ship` has no such second word
    argv, tail = (argv[:argv.index("--")], argv[argv.index("--") + 1:]) if "--" in argv else (argv, [])
    ap = argparse.ArgumentParser(prog="ghm press", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name", nargs="?", default="")
    ap.add_argument("args", nargs="*")
    ap.add_argument("--on", choices=MACHINES, default="")
    ap.add_argument("--ws", default=".")
    ap.add_argument("--look", action="store_true")
    ap.add_argument("--fenced", action="store_true")
    got = ap.parse_intermixed_args(argv)
    every, chains, ws, args = baton.lines(), chain.every(DATA), str(Path(got.ws).resolve()), got.args + tail
    if not got.name:
        print(listing(DATA))
        return 0
    if got.name == "inbox":
        return inbox(ws, every, chains, got.look)
    if got.name not in every and got.name not in chains:
        print(near(got.name, [name for name in (*every, *chains) if name != CHAIN]))
        return 1
    if got.name in every or got.on:
        name, args = (got.name, args) if got.name in every else (CHAIN, [got.name, *args])
    else:
        name = got.name
    if got.fenced and name in every and fence(name, args, every, chains):
        print(f"REFUSED: {fence(name, args, every, chains)}")
        return 1
    try:
        return post(name, args, got.on, ws, every, chains) if got.on else press(name, args, ws, every, chains)
    except SystemExit as no:
        if isinstance(no.code, str):
            print(no.code)
            return 1
        raise


def selftest() -> int:
    global DATA
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
                      GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
    fails = []
    ok = lambda what, held: held or fails.append(what)
    every = baton.lines()
    with tempfile.TemporaryDirectory(prefix="press selftest ") as tmp:
        DATA = Path(tmp) / "data"
        chains = chain.every(DATA)

        def says(*words: str, on: str = "pc") -> tuple:
            out, was = io.StringIO(), os.environ.get("CLAUDE_CODE_REMOTE")
            os.environ["CLAUDE_CODE_REMOTE"] = "true" if on == "cloud" else ""
            try:
                with contextlib.redirect_stdout(out):
                    code = main(list(words))
            finally:
                os.environ.pop("CLAUDE_CODE_REMOTE") if was is None else os.environ.update(CLAUDE_CODE_REMOTE=was)
            return code, out.getvalue()
        ok("no chain hides behind a process of its name", not set(every) & set(chains) and "inbox" not in {*every, *chains})
        ok("the list names both kinds", all(f"  {name} " in says()[1] for name in ("ship", "morning")))
        ok("a wrong name runs nothing and names the nearest", says("shp")[0] == 1 and "ship" in says("shp")[1])
        ok("words of your own do not cross machines", "terminal" in fence("dock", ["python", "x.py"], every, chains))
        ok("a line that runs its words is fenced even bare", "terminal" in fence("dock", [], every, chains))
        ok("a chain crosses by name only", not fence(CHAIN, ["morning"], every, chains) and fence(CHAIN, ["nosuch"], every, chains)
           and fence(CHAIN, ["morning", "x"], every, chains) and fence(CHAIN, [], every, chains))
        ok("an unknown process is told, not run", "older" in fence("nosuch", [], every, chains))
        # one origin, the cloud's clone and the PC's
        origin, cloud, pc = (str(Path(tmp) / n) for n in ("origin.git", "cloud", "pc"))
        subprocess.run(["git", "init", "-q", "--bare", "-b", "master", origin], check=True)
        subprocess.run(["git", "clone", "-q", origin, cloud], check=True, capture_output=True)
        baton.git(cloud, "checkout", "-q", "-B", "master")
        baton.git(cloud, "commit", "-q", "--allow-empty", "-m", "one")
        baton.git(cloud, "push", "-q", "-u", "origin", "master")
        subprocess.run(["git", "clone", "-q", origin, pc], check=True, capture_output=True)
        baton.git(cloud, "checkout", "-q", "-b", "work")
        baton.git(cloud, "commit", "-q", "--allow-empty", "-m", "two")
        ok("work that is on no remote is not sent", "on no remote" in says("ship", "--on", "pc", "--ws", cloud, on="cloud")[1])
        code, out = says("morning", "--on", "pc", "--ws", cloud, on="cloud")
        ok("a press about the machine goes from any branch", code == 0 and "HELD button-" in out)
        ok("the cloud does not take the PC's press", "INBOX: 0 presses" in says("inbox", "--look", "--ws", cloud, on="cloud")[1])
        ok("the PC sees it", "pressed on cloud for pc: button morning" in says("inbox", "--look", "--ws", pc)[1])
        was_here, os.environ["CLAUDE_CODE_REMOTE"] = os.environ.get("CLAUDE_CODE_REMOTE"), ""
        ok("and a start there says so, once it has fetched", "pressed for this machine" in baton.held_note(pc))
        os.environ["CLAUDE_CODE_REMOTE"] = "true"
        ok("a start in the cloud does not", baton.held_note(pc) == "")
        os.environ.pop("CLAUDE_CODE_REMOTE") if was_here is None else os.environ.update(CLAUDE_CODE_REMOTE=was_here)
        ran = []
        was, baton.run = baton.run, lambda name, args, *more, **kw: ran.append((name, args)) or {
            "station": name, "verdict": "found", "say": "1 fault", "count": 1, "exit": 1, "seconds": 0, "receipt": "x"}
        try:
            code, out = says("inbox", "--ws", pc)
        finally:
            baton.run = was
        ok("the PC takes it and runs that chain", code == 0 and ran == [(CHAIN, ["morning"])] and "BATON DONE" in out)
        ok("it runs once", "INBOX: 0 presses" in says("inbox", "--look", "--ws", pc)[1])
        # a row somebody wrote by hand
        row = {"next": "session", "on": "pc", "from": "cloud", "say": "x", "line": "dock", "at": "dock", "args": ["rm", "x"],
               "branch": "master", "commit": baton.git(pc, "rev-parse", "HEAD"), "trail": [{"state": "dock", "by": "session", "say": "x"}]}
        with contextlib.redirect_stdout(io.StringIO()):
            baton.hold(pc, row)
        ok("a planted row with its own words is refused", "REFUSED" in says("inbox", "--ws", pc)[1] and not baton.held(pc).is_file())
        newest = baton.stations()["newest"]
        ok("a workspace fault does not make a newest GHM old", [baton.read_answer(newest, 1, f"GHM {word}: x\nNOT ALIVE: 3 faults")["verdict"]
                                                               for word in ("OK", "CHECK")] == ["clear", "found"])
        # a step that waits for a mind
        (Path(cloud) / "new.txt").write_text("x", encoding="utf-8")
        ok("loose work is counted", ship_says("loose", cloud)[0] == 1 and ship_says("loose", pc)[0] == 0)
        code, out = says("ship", "--ws", cloud, on="cloud")
        ok("code walks to the first step a mind must do", code == 0 and "YOURS save" in out)
        ok("pressed again, it says that step again and starts nothing new", says("ship", "--ws", cloud, on="cloud")[1].startswith("YOURS save"))
    print("\n".join(f"FAILED: {what}" for what in fails) or "pressGHM selftest: ok")
    return 1 if fails else 0


def ship_says(verb: str, ws: str) -> tuple:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = ship(verb, ws)
    return code, out.getvalue()


if __name__ == "__main__":
    sys.exit(main())
