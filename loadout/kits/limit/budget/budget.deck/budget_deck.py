"""budget.deck's old hook, kept only so workspaces wired before Deck became its own program keep working.

Deck (repo max0wellseltzer-wow/deck) wires its own hooks (install.py runs `deck install <repo>`), so this file does nothing on a hook: it reads the event and exits 0 at once, and Deck's own hooks do the work. Any other
command is handed to the deck program (`status` is `deck slot`). Re-running install.py removes these old hooks.

    python -S -B budget_deck.py --hook        (a no-op)
    python -S -B budget_deck.py status|ARGS   (deck slot | deck ARGS; no ARGS is deck slot)
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path


def forward(args: list) -> int:
    deck = shutil.which("deck")
    if not deck:
        print("deck is not installed: install it from the deck repo (Install-Deck.bat on Windows)")
        return 1
    return subprocess.call([deck, *(["slot", *args[1:]] if args[:1] == ["status"] else args or ["slot"])])


def selftest() -> int:
    p = subprocess.run([sys.executable, "-S", "-B", __file__, "--hook"], input='{"hook_event_name":"Stop"}',
                       capture_output=True, text=True, timeout=30)
    ok = p.returncode == 0 and not p.stdout and not p.stderr
    if os.name != "nt":                      # forward(): a stand-in `deck` on PATH that echoes its arguments and exits 7
        import tempfile
        tmp = Path(tempfile.mkdtemp())
        (tmp / "deck").write_text("#!/bin/sh\necho \"deck: $*\"\nexit 7\n", encoding="utf-8", newline="\n")
        (tmp / "deck").chmod(0o755)
        gone = subprocess.run([sys.executable, "-S", "-B", __file__, "x"], env={"PATH": str(tmp / "none")}, capture_output=True, text=True)
        ok = ok and gone.returncode == 1 and "deck is not installed" in gone.stdout
        for args, want in (([], "deck: slot"), (["status"], "deck: slot"), (["status", "a"], "deck: slot a"), (["ls", "-l"], "deck: ls -l")):
            got = subprocess.run([sys.executable, "-S", "-B", __file__, *args], env={"PATH": str(tmp)}, capture_output=True, text=True)
            ok = ok and got.returncode == 7 and got.stdout.strip() == want
            if not (got.returncode == 7 and got.stdout.strip() == want):
                print(f"forward {args}: exit {got.returncode}, said {got.stdout.strip()!r}, wanted 7 and {want!r}")
    print("budget_deck selftest:", "ok, the old hook is a silent no-op" if ok else f"FAIL {p.returncode} {p.stdout!r} {p.stderr!r}")
    return 0 if ok else 1


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["--hook"]:
        sys.stdin.read()
        sys.exit(0)
    sys.exit(forward(sys.argv[1:]))
