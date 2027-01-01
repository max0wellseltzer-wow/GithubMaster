"""wounds: a sleeping piece wakes only where the failure it would have stopped has happened. A coin then says if it helps.

Run by moments.base, from its row there; on this computer alone, by code: no model is asked, and Claude is told nothing.

    python -S -B wounds.py run EVENT          the hook (stdin: the event's JSON)
    python -B wounds.py list                  what woke here and why, and how each coin toss stands
    python -B wounds.py sleep PIECE...        put a woken piece back to sleep here, until its failure comes again
    python -B wounds.py toss on|off           the coin, for every project on this computer
    python -B wounds.py --selftest

When a turn or a session ends, a process of its own reads the transcript for the signs in wound_signs.py. The hook does not
wait for it. A sign of a failure that a piece in PIECES stops writes that piece into ghm-wounds.json in the git folder (one
for all of the project's worktrees): from then on it runs here, and nowhere else. The owner, not Claude, is told once, at the
next start. After REST days without a sign or a word it sleeps again. Until something woke, no event but a stop and a start
runs any of this: moments.base looks for the file ghm-wounds.on and starts nothing without it.

The coin. A woken piece is left out of half the sessions, picked by a hash of the session's id, so nobody picks. So are, AT_ONCE
at a time, the pieces of ADVICE: awake in every project and never shown to help. Each session leaves one small file in
~/.githubmaster/tosses/ (GHM_DATA): for each piece, whether it was in, whether the failure could have come, whether it did, and
what a model call cost. After 10, 20 and 40 such sessions a side, and at no other time, the two halves are compared:

    helps     the failure came less often with it            it runs in every session
    harms     the failure came more often, or calls cost more   a woken piece sleeps for good; for advice the owner is told
    no help   40 a side and no difference                      the same

Never tossed: a piece of the core (loadout/core.jsonl, laid beside this file), or one that guards something (GUARDS). Three looks share one chance in twenty of being wrong. A failure is what
a sign can see, not everything a piece is good for. A cloud session that starts with a new disk remembers no wound and no toss.
Cost to a session: 0 bytes. Standard library only.
"""
from __future__ import annotations

import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
_LOADOUT = next((p for p in HERE.parents if p.name == "loadout"), HERE)
for _name, _folder in (("hookkit.py", _LOADOUT / "kits"), ("moments.py", _LOADOUT / "kits/reflex/moments/moments.base")):
    sys.path.insert(0, str(HERE if (HERE / _name).is_file() else _folder))
import ears  # noqa: E402
import hookkit as kit  # noqa: E402
import moments  # noqa: E402

STATE, FLAG, BUSY, REST, AT_ONCE = "ghm-wounds.json", "ghm-wounds.on", "ghm-wounds.look", 30, 3
LOOKS, WRONG = (10, 20, 40), 0.05
PIECES = {      # asleep until its failure happens: {piece: its script}
    "recall.ledger": "read_ledger.py", "subagents.card": "subagent_card.py", "sweep.pycache": "sweep_pycache.py", "memory.errors": "error_atlas.py",
    "rescue.reflog": "rescue_reflog.py", "watch.mood": "watch_mood.py", "watch.selfmood": "watch_selfmood.py", "claims.answers": "claims_answers.py",
    "cache.freeze": "cache_freeze.py", "paidfuse.fuse": "paidfuse_fuse.py", "deny.junk": "deny_junk.py", "deny.widesearch": "deny_widesearch.py",
    "tests.lastfail": "tests_lastfail.py", "tests.near": "tests_near.py", "dusk.promises": "dusk_promises.py"}
GUARDS = ("paidfuse.fuse", "tests.lastfail")     # never left out: the first guards money; the second speaks to the next session, so its own shows nothing
ADVICE = ("budget.meter", "route.allowance", "tests.autotest", "shutdown.mine", "tools.codemode")
LEAVES = {"recall.ledger": ".claude/ledger/", "memory.errors": ".claude/error-atlas.jsonl", "subagents.card": "scratch/agents/"}      # kept out of git status
SAYS = {"helps": "it helps, so it now runs in every session", "harms": "it made things worse", "no help": "it made no difference"}


# ------------------------------------------------------------------------------------------------ what is kept

def shared(top: Path) -> Path:
    """The git folder all worktrees of a project share, so a wound outlives the worktree it happened in."""
    home = kit.home(top)
    try:
        return (home / (home / "commondir").read_text(encoding="utf-8").strip()).resolve()
    except OSError:
        return home


def patient(act, *given, tries: int = 40):
    """act(*given), again while Windows says no: there a file another process has open can be neither replaced nor taken away,
    and the look back of the turn before may be at it just now (windows-latest, 2026-12-31). One second at most."""
    for left in range(tries - 1, -1, -1):
        try:
            return act(*given)
        except PermissionError:
            if not left:
                raise
            time.sleep(0.025)


def held(path: Path) -> dict:
    data, until = kit.state_bytes(path), time.monotonic() + 1
    while data is None and os.name == "nt" and path.is_file() and time.monotonic() < until:      # being replaced: not the same as empty
        time.sleep(0.025)
        data = kit.state_bytes(path)
    try:
        got = json.loads((data or b"{}").decode("utf-8"))
    except ValueError:
        return {}
    return got if isinstance(got, dict) else {}


def woken(top: Path) -> dict:
    """{piece: {"day", "why", "last", "told"}} of the pieces awake in this project."""
    return {piece: one for piece, one in held(shared(top) / STATE).items() if piece in PIECES and isinstance(one, dict)}


def keep(top: Path, state: dict) -> None:
    patient(kit.put, shared(top) / STATE, json.dumps(state, indent=1, sort_keys=True) + "\n")
    for line in filter(None, map(LEAVES.get, state)):
        kit.exclude(top, line)
    raise_flag(top, state)


def raise_flag(top: Path, state: dict) -> None:
    flag = kit.home(top) / FLAG
    if state:
        patient(flag.touch)
    else:
        patient(flag.unlink, True)


def tosses() -> Path:
    return ears.data().with_name("tosses")


def verdicts() -> dict:
    """{piece: {"says", "day", "looked", "numbers", "told"}}, with "" for the coin's own switch."""
    return held(tosses() / "verdicts.json")


# ------------------------------------------------------------------------------------------------ the coin

def left_out(piece: str, sid: str) -> bool:
    """Is this session one of the half that goes without the piece?"""
    from hashlib import sha256
    return bool(sid) and sha256(f"{piece}:{sid}".encode()).digest()[0] & 1 == 1


def core() -> set | None:
    """The pieces no session may go without, read from the core's own list each time, so one that joins it later counts at once."""
    page = next((p for p in (HERE / "core.jsonl", _LOADOUT / "core.jsonl") if p.is_file()), None)
    try:
        return {json.loads(line)["piece"] for line in page.read_text(encoding="utf-8").splitlines() if line.strip()} or None if page else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def on_trial(found: dict, here) -> list:
    """The pieces whose toss is open: every woken one, and the first few of the advice with no verdict yet. No piece of the core;
    and none at all where the core's list cannot be read."""
    never = core()
    if (found.get("") or {}).get("says") == "off" or never is None:
        return []
    open_ = lambda piece: not (found.get(piece) or {}).get("says")      # noqa: E731
    return [p for p in here if p not in GUARDS and p not in never and open_(p)] + [p for p in ADVICE if p not in never and open_(p)][:AT_ONCE]


def fewer(a: int, n: int, b: int, m: int) -> float:
    """Fisher's exact test: how often chance alone gives the first side `a` or fewer of the a + b hits, with n and m sessions."""
    return sum(math.comb(n, k) * math.comb(m, a + b - k) for k in range(max(0, a + b - m), a + 1)) / math.comb(n + m, a + b)


def judged(rows: list, looked: int) -> tuple:
    """(the look taken, "" or the verdict, the numbers) for one piece. rows: (in, failed, cost a call), a session each."""
    sides = [[row for row in rows if row[0] is side] for side in (True, False)]
    n = min(map(len, sides))
    look = max((x for x in LOOKS if looked < x <= n), default=0)
    if not look:
        return looked, "", ""
    hits, bar = [sum(row[1] for row in side) for side in sides], WRONG / len(LOOKS)
    middle = sorted(row[2] for row in rows)[len(rows) // 2]
    dear = [sum(row[2] > middle for row in side) for side in sides]
    size = [len(side) for side in sides]
    numbers = f"the failure came in {hits[0]} of {size[0]} sessions with it and {hits[1]} of {size[1]} without"
    if fewer(hits[0], size[0], hits[1], size[1]) <= bar:
        return look, "helps", numbers
    if fewer(hits[1], size[1], hits[0], size[0]) <= bar:
        return look, "harms", numbers
    if fewer(dear[1], size[1], dear[0], size[0]) <= bar:
        return look, "harms", f"a model call cost more than usual in {dear[0]} of {size[0]} sessions with it and {dear[1]} of {size[1]} without"
    return look, "no help" if look == LOOKS[-1] else "", numbers


def weigh() -> dict:
    """Read every session's file, take the looks that are due, keep the verdicts."""
    found, by = verdicts(), {}
    for page in tosses().glob("s-*.json"):
        for piece, one in (held(page).get("pieces") or {}).items():
            if one.get("chance"):
                by.setdefault(piece, []).append((bool(one["in"]), bool(one["failed"]), float(one["cost"])))
    changed = False
    for piece, rows in by.items():
        mine = found.get(piece) or {}
        if mine.get("says"):
            continue
        look, says, numbers = judged(rows, mine.get("looked", 0))
        if look != mine.get("looked", 0):
            found[piece], changed = {"looked": look, "says": says, "numbers": numbers, "day": time.strftime("%Y-%m-%d")}, True
    if changed:
        patient(kit.put, tosses() / "verdicts.json", json.dumps(found, indent=1, sort_keys=True) + "\n")
    return found


# ------------------------------------------------------------------------------------------------ the look back

def look(path: str, sid: str, top: Path) -> list:
    """Read the session, wake what it shows was missing, keep its toss. Returns the pieces woken."""
    import wound_signs
    tale = wound_signs.read(path)
    if not tale.steps:
        return []
    seen, state, today = wound_signs.signs(tale), woken(top), time.strftime("%Y-%m-%d")
    found, before = verdicts(), dict(state)
    fresh = []
    for piece, (_, facts) in seen.items():
        if piece in PIECES and facts and (found.get(piece) or {}).get("says") not in ("harms", "no help"):
            if piece not in state:
                fresh.append(piece)
            state[piece] = {"day": today, **state.get(piece, {}), "why": facts[-1], "last": today}
    old = time.strftime("%Y-%m-%d", time.localtime(time.time() - REST * 86400))
    state = {piece: one for piece, one in state.items() if str(one.get("last", today)) >= old and (found.get(piece) or {}).get("says") not in ("harms", "no help")}
    if state != before:
        keep(top, state)
    temp = os.path.realpath(tempfile.gettempdir()) + os.sep
    if os.environ.get("GHM_DATA") or not os.path.realpath(top).startswith(temp):
        cost, page = round(tale.weight()), tosses() / f"s-{re.sub(r'[^A-Za-z0-9-]', '', sid)[:40] or 'none'}.json"
        mine = {piece: {"in": not left_out(piece, sid), "chance": seen[piece][0], "failed": len(seen[piece][1]), "cost": cost}
                for piece in on_trial(found, [p for p in before if p not in fresh]) if piece in seen}      # from the session after the one it woke in
        if mine:
            patient(kit.put, page, json.dumps({"day": today, "pieces": mine}) + "\n")
            weigh()
    return fresh


def later(ev: dict, top: Path) -> None:
    """look(), in a process of its own that the session does not wait for."""
    if not ev.get("transcript_path"):
        return
    patient((kit.home(top) / BUSY).touch)
    apart = {"creationflags": 0x08000008} if os.name == "nt" else {"start_new_session": True}      # no window, no parent
    subprocess.Popen([sys.executable, "-S", "-B", str(HERE / "wounds.py"), "look", str(ev["transcript_path"]), str(ev.get("session_id") or ""), str(top)],
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=str(top), **apart)


# ------------------------------------------------------------------------------------------------ the hook

def settled(top: Path) -> None:
    """A session started right after another ended: up to two seconds for the look back at that one."""
    busy, until = kit.home(top) / BUSY, time.monotonic() + 2
    try:
        while time.monotonic() < until and time.time() - busy.stat().st_mtime < 20:      # an older one is of a look that was cut off
            time.sleep(0.02)
    except OSError:
        pass                                               # it is done, or there was none


def news(top: Path, state: dict) -> str:
    """For the owner's eyes: what woke since the last start, and what the coin decided. Each once."""
    lines, found, fresh = [], verdicts(), [piece for piece, one in state.items() if not one.get("told")]
    if fresh:
        lines += [f"GithubMaster woke {piece} in this project: {state[piece].get('why')}." for piece in fresh]
        lines.append(f"To undo: python .claude/moments/wounds.py sleep {' '.join(fresh)}")
        keep(top, {piece: {**one, "told": True} for piece, one in state.items()})
    told = [piece for piece, one in found.items() if piece and one.get("says") and not one.get("told")]
    for piece in told:
        lines.append(f"GithubMaster tried sessions with and without {piece}: {SAYS[found[piece]['says']]} ({found[piece]['numbers']})."
                     + (f" To switch it off: ghm moments off {piece}" if piece in ADVICE and found[piece]["says"] != "helps" else ""))
        found[piece]["told"] = True
    if told:
        patient(kit.put, tosses() / "verdicts.json", json.dumps(found, indent=1, sort_keys=True) + "\n")
    return "\n".join(lines)


def answer(event: str, ev: dict, top: Path) -> tuple:
    """(exit code, JSON, stderr) of the pieces awake here, as moments.py merges its own."""
    if event == "SessionStart" and ev.get("source") == "startup":
        settled(top)
    state, sid = woken(top), str(ev.get("session_id") or "")
    book, found = moments.Book(top, sid), verdicts()
    trial = on_trial(found, state)
    if event == "SessionStart":
        raise_flag(top, state)                             # a new worktree learns what the project knows
        for piece in ADVICE:
            if piece in trial and left_out(piece, sid):
                book.mark("rests", piece)                  # moments.py's own word for: not in this session
    elif event in ("Stop", "SessionEnd"):
        later(ev, top)
    board = held(HERE / "wounds.json").get("hooks") or {}
    asleep, scene, others, jobs = set(moments.off(top)), moments.Scene(ev, top), None, []
    for piece in state:
        row = {"piece": piece, "kind": "auto", "hooks": board.get(piece) or {}}
        if event not in row["hooks"] or piece in asleep or piece in trial and left_out(piece, sid):
            continue
        others = moments.elsewhere(top) if others is None else others
        if not re.search(r"(?<![\w.])" + re.escape(PIECES[piece]), others):      # another hook of this project runs it already
            jobs.append((row, moments.launched(row, scene, event)))
    results = [got for row, started in jobs for got in moments.heard(row, started, scene, event, book)]
    spoke = {got["piece"] for got in results if got["json"] or got["plain"] or got["code"] == 2}
    today = time.strftime("%Y-%m-%d")
    if any(state[piece].get("last") != today for piece in spoke):
        keep(top, {piece: {**one, "last": today} if piece in spoke else one for piece, one in state.items()})
    if spoke:
        moments.listen(event, ev, top, ears.heard, ears.spoken_by(event, results))
    code, out, err = moments.merged(event, results, None)
    changed = [got["json"]["hookSpecificOutput"]["updatedToolOutput"] for got in results if "updatedToolOutput" in (got["json"].get("hookSpecificOutput") or {})]
    if changed and code == 0:
        out.setdefault("hookSpecificOutput", {"hookEventName": event})["updatedToolOutput"] = changed[-1]
    line = news(top, woken(top)) if event == "SessionStart" and ev.get("source") == "startup" else ""
    if line and code == 0:
        out["systemMessage"] = "\n".join(p for p in (out.get("systemMessage"), line) if p)
    return code, out, err


def hook(event: str) -> int:
    ev: dict = {}
    try:
        ev = kit.event()
        code, out, err = answer(event, ev, Path(os.environ.get("CLAUDE_PROJECT_DIR") or kit.root(ev)).resolve())
    except Exception as wrong:                             # a wound missed is nothing lost
        kit.swallowed(ev, wrong)
        return 0
    if err:
        sys.stderr.write(err + "\n")
    if out:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stdout.write(json.dumps(out))
    return code


# ------------------------------------------------------------------------------------------------ by hand

def standing(top: Path) -> str:
    state, found, by = woken(top), verdicts(), {}
    lines = [f"awake here  {piece:16} since {one.get('day')}: {one.get('why')}" for piece, one in sorted(state.items())]
    lines.append(f"{len(PIECES) - len(state)} pieces asleep here, each until its failure comes: {', '.join(p for p in PIECES if p not in state)}")
    for page in tosses().glob("s-*.json"):
        for piece, one in (held(page).get("pieces") or {}).items():
            if one.get("chance"):
                by.setdefault(piece, []).append(bool(one["in"]))
    for piece in sorted({*by, *(p for p in found if p)}):
        sides, says = by.get(piece, []), (found.get(piece) or {}).get("says")
        lines.append(f"coin        {piece:16} {sum(sides)} sessions with it, {len(sides) - sum(sides)} without: "
                     + (f"{says}, {found[piece].get('numbers')}" if says else f"open until {LOOKS[-1]} a side at most"))
    return "\n".join(lines + ["the coin is off" if (found.get("") or {}).get("says") == "off" else "the coin is on: python wounds.py toss off"])


def main(words: list) -> int:
    top = Path(os.environ.get("CLAUDE_PROJECT_DIR") or kit.git(Path.cwd(), "rev-parse", "--show-toplevel").strip() or Path.cwd())
    if words[:1] == ["run"] and len(words) == 2:
        return hook(words[1])
    if words[:1] == ["look"] and len(words) == 4:
        try:
            look(words[1], words[2], Path(words[3]))
        except Exception as wrong:                         # nobody reads this process: the owner hears of it from watch.swallowed
            kit.swallowed({"hook_event_name": "Stop", "cwd": words[3]}, wrong)
        finally:
            patient((kit.home(Path(words[3])) / BUSY).unlink, True)
        return 0
    if words[:1] == ["sleep"] and words[1:]:
        state = woken(top)
        wrong = [piece for piece in words[1:] if piece not in state]
        if wrong:
            print(f"REFUSED: {', '.join(wrong)} is not awake here")
            return 1
        keep(top, {piece: one for piece, one in state.items() if piece not in words[1:]})
        print("asleep again: " + ", ".join(words[1:]))
        return 0
    if words[:1] == ["toss"] and words[1:] in (["on"], ["off"]):
        patient(kit.put, tosses() / "verdicts.json", json.dumps({**verdicts(), "": {"says": words[1]}}, indent=1, sort_keys=True) + "\n")
        print(f"the coin is {words[1]}")
        return 0
    if words[:1] == ["list"]:
        print(standing(top))
        return 0
    print(__doc__.split("\n\n")[2] if words else __doc__)
    return 1 if words else 0


def selftest() -> int:
    import shutil

    import wound_signs
    bad: list = []
    says = lambda what, ok: bad.extend([] if ok else [what])      # noqa: E731
    bad += ["the signs"] * wound_signs.selftest()
    says("a piece with no sign, or a sign for no piece", set(wound_signs.SIGNS) == {*PIECES, *ADVICE})
    before = os.environ.get("GHM_DATA")
    top = kit.sandbox()
    data = Path(tempfile.mkdtemp(prefix="wounds-"))
    os.environ["GHM_DATA"] = str(data)
    page = data / "t.jsonl"
    out_of = lambda piece: next(s for s in map(str, range(99)) if left_out(piece, s))            # noqa: E731
    in_with = lambda piece: next(s for s in map(str, range(99)) if not left_out(piece, s))       # noqa: E731

    def session(steps: list, sid: str) -> list:
        page.write_text("\n".join(json.dumps(row) for row in wound_signs.told(*steps)), encoding="utf-8")
        return look(str(page), sid, top)
    try:
        script = top / re.search(r"\$CLAUDE_PROJECT_DIR/([^\"]+)", json.dumps(held(HERE / "wounds.json")["hooks"]["rescue.reflog"]).replace('\\"', '"'))[1]
        script.parent.mkdir(parents=True)
        for needed in (wound_signs.borrowed("rescue_reflog").__file__, kit.__file__):
            shutil.copy(needed, script.parent)
        calm = ["add a field", ("Bash", {"command": "ls"}, "a.py"), ("say", "Added.")]
        hurt, _ = wound_signs.cases()["rescue.reflog"]
        says("a calm session woke something", session(calm, "1") == [] and not (kit.home(top) / FLAG).exists())
        says("the failure did not wake its piece alone", session(hurt, "1") == ["rescue.reflog"] and list(woken(top)) == ["rescue.reflog"])
        says("the flag is not up", (kit.home(top) / FLAG).is_file())
        gone = {"tool_name": "Bash", "tool_input": {"command": "git branch -D old"}, "tool_response": {"stdout": "Deleted branch old (was 1234567)."}, "cwd": str(top)}
        told = lambda sid, event="PostToolUse", **more: answer(event, {**gone, "session_id": sid, **more}, top)[1]       # noqa: E731
        says("the woken piece does not speak", "1234567" in json.dumps(told(in_with("rescue.reflog"))))
        says("it speaks in a session of the other half", told(out_of("rescue.reflog")) == {})
        start = told("5", "SessionStart", source="startup")
        says("the owner is not told", "woke rescue.reflog" in start.get("systemMessage", "") and "hookSpecificOutput" not in start)
        says("the owner is told twice", "rescue.reflog" not in told("6", "SessionStart", source="startup").get("systemMessage", ""))
        away = top.parent / (top.name + "-tree")
        kit.git(top, "worktree", "add", "-q", str(away))
        says("a worktree does not know", list(woken(away)) == ["rescue.reflog"])
        first = ADVICE[0]
        told(out_of(first), "SessionStart", source="startup")
        says("advice is not left out by the coin", moments.Book(top, out_of(first)).marked("rests", first))
        told(in_with(first), "SessionStart", source="startup")
        says("advice is left out of the wrong half", not moments.Book(top, in_with(first)).marked("rests", first))
        for n in range(200):                                   # without it the failure always comes, with it never
            sid = f"s{n}"
            session(hurt if left_out("rescue.reflog", sid) else hurt[:2], sid)
        says("a piece that helps is not found", verdicts()["rescue.reflog"]["says"] == "helps")
        says("a piece that helps is still left out", "1234567" in json.dumps(told(out_of("rescue.reflog"))))
        says("the owner is not told what the coin said", "it helps" in told("7", "SessionStart", source="startup").get("systemMessage", ""))
        shutil.rmtree(data / "tosses")
        for n in range(200):                                   # it comes as often either way
            session(hurt, f"s{n}")
        says("a piece that does nothing is not found", verdicts()["rescue.reflog"]["says"] == "no help")
        says("it is still awake", woken(top) == {} and not (kit.home(top) / FLAG).exists() and session(hurt, "x") == [])
        shutil.rmtree(data / "tosses")
        keep(top, {"deny.junk": {"day": "2020-01-01", "last": "2020-01-01", "why": "x"}})
        session(calm, "1")
        says("a wound that healed stays awake", woken(top) == {})
        real, no = os.replace, [PermissionError("in use")] * 3
        os.replace = lambda *pair: real(*pair) if not no else (_ for _ in ()).throw(no.pop())
        try:
            keep(top, {"deny.junk": {"day": "2026-01-01", "why": "x"}})
        finally:
            os.replace = real
        says("a file in use was given up at once", list(woken(top)) == ["deny.junk"] and not no)
        keep(top, {})
        (shared(top) / STATE).write_text("[1", encoding="utf-8")
        says("a torn file broke it", woken(top) == {} and session(hurt, "1") == ["rescue.reflog"])
        toss = [judged([(True, False, 1.0)] * 10 + [(False, True, 1.0)] * 10, 0), judged([(True, False, 1.0)] * 9 + [(False, True, 1.0)] * 30, 0),
                judged([(True, True, 1.0)] * 20 + [(False, False, 1.0)] * 20, 10), judged([(True, False, 9.0 + n) for n in range(20)] + [(False, False, 1.0)] * 20, 10)]
        says(f"the looks: {toss}", [x[:2] for x in toss] == [(10, "helps"), (0, ""), (20, "harms"), (20, "harms")])
        says("chance is not counted right", abs(fewer(0, 10, 10, 10) - 1 / math.comb(20, 10)) < 1e-12 and fewer(5, 10, 5, 10) > 0.5)
        real, whole = core, core() or set()
        says("the core's own list is not read", {"moments.base", "deny.base"} <= whole and not whole & set(on_trial({}, {**PIECES, "moments.base": ""})))
        for listed, want in ((whole | {ADVICE[0], "deny.junk"}, [*ADVICE[1:4]]), (None, [])):      # two that joined the core later; a list that cannot be read
            globals()["core"] = lambda now=listed: now
            says(f"with that core the coin takes {on_trial({}, ['deny.junk'])}", on_trial({}, ["deny.junk"]) == want)
        globals()["core"] = real
        board = held(HERE / "wounds.json").get("hooks") or {}
        says("wounds.json: run install.py build", set(board) == set(PIECES) and all(PIECES[p] in json.dumps(hooks) for p, hooks in board.items()))
    finally:
        os.environ.pop("GHM_DATA", None)
        os.environ.update({"GHM_DATA": before} if before is not None else {})
        for folder in (top, data, top.parent / (top.name + "-tree")):
            shutil.rmtree(folder, ignore_errors=True)
    return kit.report("WOUNDS", bad)


if __name__ == "__main__":
    raise SystemExit(selftest() if sys.argv[1:] == ["--selftest"] else main(sys.argv[1:]))
