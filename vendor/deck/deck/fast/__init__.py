"""The C++ floor for the two hooks Claude Code can only run as commands (SessionStart, the status line).

    deck fast build     compile deckfast.cpp into DECK_HOME/bin (g++, clang++ or cl; no libraries)
    deck fast           is it built, and how fast is it against the Python hook

The installer uses the binary when it is there; without it, the Python hook runs as before.
"""
import os
import shutil
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "deckfast.cpp")


def binary() -> str:
    from deck.base import store
    return store.path(os.path.join("bin", "deckfast.exe" if os.name == "nt" else "deckfast"))


def built() -> str:
    b = binary()
    return b if os.path.isfile(b) and os.path.getmtime(b) >= os.path.getmtime(SRC) else ""


def build() -> str:
    out = binary()
    os.makedirs(os.path.dirname(out), exist_ok=True)
    for cc in ("g++", "clang++", "c++"):
        if shutil.which(cc):
            cmd = [cc, "-O2", "-std=c++11", "-o", out, SRC] + (["-lws2_32"] if os.name == "nt" else [])
            break
    else:
        if not shutil.which("cl"):
            return "deck fast: no C++ compiler (g++, clang++ or cl); the Python hooks keep working"
        cmd = ["cl", "/nologo", "/O2", "/EHsc", f"/Fe:{out}", SRC]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        return f"deck fast: build failed: {(r.stderr or r.stdout).strip()[:400]}"
    return f"built {out}; run: deck install --everywhere  (SessionStart and the status line use it)"


def command(event: str, fallback: str) -> str:
    """The hook command: the binary first, the Python hook behind it."""
    from deck.sessions import live
    from deck.base import store
    return f'"{built()}" {event} "{store.path("live_token")}" {live.PORT} -- {fallback}'
