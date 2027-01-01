"""paid.py: the `claude` an agent's session finds first. Every paid run goes through one spend book, so a cap is a cap.

The launcher puts a folder with a small `claude` in it at the front of the agent's PATH (`gate`). That command is this file.
Before a paid session starts it takes its share from the book (seriesGHM.Purse), gives the session that many dollars and no
more (--max-budget-usd), and afterwards writes down what it did cost. No share left: it starts nothing and says so.
Why (2026-12-31): the launcher counted the rows of workshop/bench/usage.d only, and looked before a command, never during it.
The SWE runs, the three-session exam and the recall probe write their rows elsewhere, so the bench-buyer's cap did not see them.

    python -B workshop/agents/paid.py --selftest

Costs: about 0.1 s a session. No model of its own.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "bench"))

BOOK, CAP, REAL = "GHM_AGENT_BOOK", "GHM_AGENT_BOOK_CAP", "GHM_AGENT_CLAUDE"
FREE = {"--version", "-v", "--help", "-h", "mcp", "doctor", "config", "plugin", "update", "install", "auth", "agents"}
WAIT = 900          # seconds to wait for a share that other runs of this agent hold, before saying no
NO_CREDIT = "Credit balance is too low"
LEAST = 1.0         # a session cut off for money reads as a wrong answer, so none starts on less than this


def purse(environ=os.environ):
    import seriesGHM
    return seriesGHM.Purse(environ[BOOK], float(environ[CAP]))


def price(said: str):
    """What the session says it cost, from its last result (json or stream-json), or None."""
    found = re.findall(r'"total_cost_usd"\s*:\s*([0-9.eE+-]+)', said)
    try:
        return float(found[-1]) if found else None
    except ValueError:
        return None


def life_of(said: str) -> str | None:
    """The session's id: a resumed one reports its whole life's cost, and the book takes off what it holds already."""
    found = re.findall(r'"session_id"\s*:\s*"([^"]+)"', said)
    return found[-1] if found else None


def share(book, wait: float = WAIT):
    """One run's share, or None when the cap is spent. Money that other runs hold comes back when they end: wait for it. On
    2027-01-01 runs side by side held $5 each, and eight were turned away with most of the cap unspent."""
    until = time.time() + wait
    while True:
        grant = book.take("a paid run") if book.left() >= LEAST else None
        held = sum(r["usd"] for r in book.rows().values() if r.get("state") == "held")
        if grant or book.left() + held < LEAST or time.time() > until:
            return grant
        time.sleep(min(5.0, wait / 4 + 0.05))


def capped(args: list, usd: float) -> list:
    """The arguments with a budget of at most `usd`, whatever budget they asked for."""
    kept, asked, skip = [], usd, False
    for n, word in enumerate(args):
        if skip:
            skip = False
        elif word == "--max-budget-usd" and n + 1 < len(args):
            asked, skip = float(args[n + 1]), True
        elif word.startswith("--max-budget-usd="):
            asked = float(word.split("=", 1)[1])
        else:
            kept.append(word)
    return ["--max-budget-usd", str(min(usd, asked)), *kept]


def die_together() -> None:
    """Linux: a bench that kills this command at its time limit ends the paid session too, not only this wrapper."""
    import ctypes
    import signal
    ctypes.CDLL(None).prctl(1, signal.SIGKILL)          # PR_SET_PDEATHSIG


def main(args: list, environ=os.environ) -> int:
    real = environ[REAL]
    if args and args[0] in FREE:
        return subprocess.run([real, *args]).returncode
    book = purse(environ)
    grant = share(book)
    if not grant:
        print(f"CAP REACHED: ${book.total():.2f} of this agent's ${book.cap:.2f} for paid runs is spent or held; no session started. "
              "Stop buying runs and report.", file=sys.stderr)
        return 3
    # stdout passes through as it is; killed before it ends, the share stays charged in full
    done = subprocess.run([real, *capped(args, grant[1])], stdout=subprocess.PIPE,
                          preexec_fn=die_together if sys.platform.startswith("linux") else None)
    sys.stdout.buffer.write(done.stdout)
    sys.stdout.buffer.flush()
    said = done.stdout.decode("utf-8", "replace")
    book.settle(grant[0], price(said), life_of(said))
    if done.returncode and re.search(r'"result"\s*:\s*"' + NO_CREDIT, said):
        print("NO CREDIT: the API key is out of credit; nothing ran. Stop buying runs and report.", file=sys.stderr)
        return 3
    return done.returncode


def gate(folder: Path, book: Path, cap: float, real: str | None = None) -> dict:
    """Puts the `claude` of this file in `folder`; the environment that makes a session, and all it starts, find it."""
    folder.mkdir(parents=True, exist_ok=True)
    real = real or shutil.which("claude") or "claude"
    if os.name == "nt":
        (folder / "claude.cmd").write_text(f'@"{sys.executable}" -B "{Path(__file__).resolve()}" %*\r\n', encoding="utf-8")
    else:
        script = folder / "claude"
        script.write_text(f'#!/bin/sh\nexec "{sys.executable}" -B "{Path(__file__).resolve()}" "$@"\n', encoding="utf-8", newline="\n")
        script.chmod(0o755)
    return {"PATH": str(folder) + os.pathsep + os.environ.get("PATH", ""), BOOK: str(book), CAP: str(cap), REAL: real}


def selftest() -> int:
    bad = []

    def check(ok, what):
        bad.extend([] if ok else [what])

    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        fake = t / "real.py"
        fake.write_text("import sys, json\nprint(json.dumps({'args': sys.argv[1:]}))\n"
                        "print(json.dumps({'type': 'result', 'total_cost_usd': 1.25}))\n"
                        "sys.exit(7 if 'fail' in sys.argv else 0)\n", encoding="utf-8")
        real = t / ("real.cmd" if os.name == "nt" else "real")
        real.write_text(f'@"{sys.executable}" "{fake}" %*\r\n' if os.name == "nt"
                        else f'#!/bin/sh\nexec "{sys.executable}" "{fake}" "$@"\n', encoding="utf-8", newline="\n")
        real.chmod(0o755)
        env = {**os.environ, **gate(t / "gate", t / "book.jsonl", 5.0, str(real))}        # $3 to hand out, $2 held back

        def go(*words):
            return subprocess.run([shutil.which("claude", path=env["PATH"]), *words], env=env, capture_output=True, text=True,
                                  encoding="utf-8", stdin=subprocess.DEVNULL)

        first = go("-p", "hello there", "--model", "haiku")
        lines = first.stdout.splitlines()
        check(first.returncode == 0 and len(lines) == 2, f"a paid run's output did not come through: {first.stdout!r} {first.stderr[-300:]!r}")
        check(lines and json.loads(lines[0])["args"] == ["--max-budget-usd", "3.0", "-p", "hello there", "--model", "haiku"],
              f"no budget on the run: {lines[:1]}")
        check(purse(env).total() == 1.25, f"the book says {purse(env).total()}, not 1.25")
        check(go("--version").returncode == 0 and purse(env).total() == 1.25, "--version was charged")
        check(go("-p", "fail").returncode == 7, "the exit code is lost")                  # $2.50 spent, $0.50 left
        last = go("-p", "one more")
        check(last.returncode == 3 and "CAP REACHED" in last.stderr and purse(env).total() == 2.5, "a run started past the cap")
        none = {**env, **{BOOK: str(t / "none.jsonl"), CAP: "0"}}
        check(subprocess.run([shutil.which("claude", path=env["PATH"]), "-p", "x"], env=none, capture_output=True,
                             stdin=subprocess.DEVNULL).returncode == 3, "an agent with no budget bought a run")
    check(capped(["-p", "x", "--max-budget-usd", "0.5"], 3.0) == ["--max-budget-usd", "0.5", "-p", "x"], "a smaller budget was raised")
    check(capped(["-p", "x", "--max-budget-usd=9"], 3.0) == ["--max-budget-usd", "3.0", "-p", "x"], "a larger budget was kept")
    with tempfile.TemporaryDirectory() as tmp:
        import seriesGHM
        book = seriesGHM.Purse(Path(tmp) / "b.jsonl", 8.0)                                  # $6 to hand out
        for so_far in (1.0, 1.5, 2.25):                                                     # one session, resumed twice
            book.settle(book.take("a paid run")[0], so_far, "s1")
        check(book.total() == 2.25, f"a resumed session was charged {book.total()}, not 2.25")
        first = book.take("a paid run", 3.5)                                                # $0.25 left, $3.50 held
        check(share(book, 0.1) is None, "a share out of money that is held")
        back = threading.Timer(0.3, lambda: book.settle(first[0], 0.5))
        back.start()
        check((share(book, 20) or (0, 0))[1] > 1, "the run did not wait for the money that came back")
        back.join()
        began = time.time()
        check(share(seriesGHM.Purse(Path(tmp) / "c.jsonl", 2.5), 20) is None and time.time() - began < 5, "an empty book made a run wait")
    check(life_of('{"session_id":"a"}\n{"type":"result", "session_id": "b"}') == "b", "the session's id was not read")
    check(price("no price") is None, "a price out of nothing")
    for line in bad:
        print("FAILED", line)
    print("paid.py selftest", "FAILED" if bad else "OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:] == ["--selftest"] and not os.environ.get(BOOK) else main(sys.argv[1:]))
