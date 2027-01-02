"""Deck: one shared command deck for Max and every Claude session (desktop and cloud).

Focus (one task at a time), session holds, one-button command strings, notes, a web dashboard.
Standard-library Python 3.11+. Run: python -m deck help
"""
import os as _os
import sys as _sys

__version__ = "0.4.0"

NO_WINDOW = 0x08000000  # CREATE_NO_WINDOW: a console that is never shown
ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))  # the folder that holds this package
_START = ("import sys; sys.path.insert(0, sys.argv.pop(1)); del sys.argv[1]; import runpy; "
          "runpy.run_module(sys.argv.pop(1), run_name='__main__', alter_sys=True)")


def own(*args, exe: str = "") -> list:
    """The command that starts this Deck's module args[0] in a Python of its own, in any folder: `python -m` alone looks
    in the folder it starts in first, so a project's json.py or deck/ was loaded in place of Python's or Deck's. -P
    leaves that folder out; this Deck comes first. The program a step starts (`"{python}" -m unittest`) is no child of
    -P: it finds its own project as ever."""
    return [exe or _sys.executable, "-P", "-B", "-c", _START, ROOT, "-m", *args]


def _folder_last():
    """`python -m deck` typed in a project, the MCP server, and the launchers and git hooks an older Deck wrote (no -P;
    or PYTHONPATH=":/x"): the folder it was started in goes behind Python's library, before Deck loads anything from there."""
    try:
        here = _os.getcwd()
        by = (getattr(_sys, "argv", None) or [""])[0]
        if (by in ("-m", "-c") or by.endswith("mcprun.py")) and not _os.path.samefile(here, ROOT):
            _sys.path[:] = sorted(_sys.path, key=lambda d: _os.path.abspath(d) == here)
    except OSError:  # the folder is gone
        pass


_folder_last()


def _hide_child_consoles():
    """A Deck process with no console of its own (a background link, runner or cell, or the pythonw app) gives
    every console program it starts (git, gh, powershell, tasklist) a new console window, which flashes on Max's
    screen. Start those children with CREATE_NO_WINDOW instead: same program, same pipes, no window. A process
    that has a console leaves its children alone, so they still print where the user sees them; a child asked
    for its own console (`start`, CREATE_NEW_CONSOLE) or started detached keeps what it asked for."""
    import ctypes
    import subprocess
    try:
        if ctypes.windll.kernel32.GetConsoleWindow():
            return
    except (AttributeError, OSError):
        return
    if getattr(subprocess.Popen.__init__, "_deck_hidden", False):
        return
    start = subprocess.Popen.__init__

    def __init__(self, args, *rest, **kw):
        if not rest:  # creationflags given by position: leave the call as written
            flags = kw.get("creationflags") or 0
            if not flags & (0x00000010 | 0x00000008 | NO_WINDOW):  # NEW_CONSOLE, DETACHED_PROCESS, NO_WINDOW
                kw["creationflags"] = flags | NO_WINDOW
        start(self, args, *rest, **kw)

    __init__._deck_hidden = True
    subprocess.Popen.__init__ = __init__


if _os.name == "nt":
    _hide_child_consoles()
