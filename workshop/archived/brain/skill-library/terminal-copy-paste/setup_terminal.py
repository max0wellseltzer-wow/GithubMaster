"""setup_terminal - give Claude Code plain Ctrl+C / Ctrl+V on Windows: Windows Terminal + a Desktop shortcut.

Dry run by default (prints each step and whether it is already done). --apply does it:
  1. install Windows Terminal with winget (skipped when wt.exe already exists)
  2. write Desktop\\Claude Code.lnk -> wt.exe -d <home> cmd /k <claude.exe>  (rewritten only if it differs)
Never touches the default-terminal setting, so every other console window behaves exactly as before.

    python setup_terminal.py             # dry run
    python setup_terminal.py --apply
    python setup_terminal.py --selftest  # builds a shortcut in a temp folder and reads it back
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile

WT = os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WindowsApps\wt.exe")


def _ps(script: str) -> str:
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                       capture_output=True, text=True, timeout=600)
    if r.returncode:
        raise RuntimeError(r.stderr.strip()[:300])
    return r.stdout.strip()


def shortcut_args(home: str, claude: str) -> str:
    return f'-d "{home}" cmd /k "{claude}"'


def read_shortcut(path: str) -> tuple:
    if not os.path.exists(path):
        return ("", "")
    out = _ps(f"$s=(New-Object -ComObject WScript.Shell).CreateShortcut('{path}'); $s.TargetPath; '|'; $s.Arguments")
    target, _, args = out.partition("\n|\n")
    return (target.strip(), args.strip())


def write_shortcut(path: str, target: str, args: str, workdir: str) -> None:
    a = args.replace("'", "''")
    _ps(f"$s=(New-Object -ComObject WScript.Shell).CreateShortcut('{path}'); $s.TargetPath='{target}'; "
        f"$s.Arguments='{a}'; $s.WorkingDirectory='{workdir}'; "
        "$s.Description='Claude Code in Windows Terminal (Ctrl+C / Ctrl+V work)'; $s.Save()")


def _matches(found: tuple, home: str, claude: str) -> bool:
    # Windows paths are case-blind: shutil.which returns claude.EXE, the shortcut holds claude.exe (10-19)
    return tuple(x.lower() for x in found) == (WT.lower(), shortcut_args(home, claude).lower())


def _same(lnk: str, home: str, claude: str) -> bool:
    return _matches(read_shortcut(lnk), home, claude)


def plan(home: str, claude: str, desktop: str) -> list:
    lnk = os.path.join(desktop, "Claude Code.lnk")
    return [("install Windows Terminal (winget)", os.path.exists(WT) or bool(shutil.which("wt.exe"))),
            (f"shortcut {lnk}", _same(lnk, home, claude))]


def apply(home: str, claude: str, desktop: str) -> None:
    if not (os.path.exists(WT) or shutil.which("wt.exe")):
        r = subprocess.run(["winget", "install", "--id", "Microsoft.WindowsTerminal", "-e", "--source", "winget",
                            "--accept-package-agreements", "--accept-source-agreements", "--disable-interactivity"],
                           capture_output=True, text=True, timeout=900)
        print(r.stdout[-400:])
        if r.returncode or not os.path.exists(WT):
            raise RuntimeError("winget did not install Windows Terminal: " + (r.stderr or r.stdout)[-300:])
    lnk = os.path.join(desktop, "Claude Code.lnk")
    if not _same(lnk, home, claude):
        write_shortcut(lnk, WT, shortcut_args(home, claude), home)
    if not _same(lnk, home, claude):
        raise RuntimeError("shortcut did not read back as written")


def _selftest() -> bool:
    ok = {}
    home, claude = r"C:\Users\Someone", r"C:\Users\Someone\.local\bin\claude.exe"
    args = shortcut_args(home, claude)
    ok["args start wt in home and keep cmd open on claude"] = args == f'-d "{home}" cmd /k "{claude}"'
    ok["match: same target + args"] = _matches((WT, args), home, claude)
    ok["match ignores case (claude.EXE from shutil.which)"] = _matches((WT, args), home, claude[:-3] + "EXE")
    ok["match: a different claude path is NOT a match"] = not _matches((WT, args), home, r"C:\other\claude.exe")
    with tempfile.TemporaryDirectory() as td:
        lnk = os.path.join(td, "Claude Code.lnk")
        ok["missing shortcut reads as empty"] = read_shortcut(os.path.join(td, "none.lnk")) == ("", "")
        ok["plan marks a missing shortcut NOT done"] = not dict(plan(home, claude, td))[f"shortcut {lnk}"]
        if os.name != "nt":
            print("SKIP shortcut write/read-back: needs powershell + WScript.Shell (Windows only)")
        else:
            write_shortcut(lnk, WT, args, td)
            ok["shortcut written and read back identical (target + args)"] = read_shortcut(lnk) == (WT, args)
            ok["plan marks a matching shortcut done"] = dict(plan(home, claude, td))[f"shortcut {lnk}"]
            ok["plan ignores case (claude.EXE from shutil.which)"] = dict(plan(home, claude[:-3] + "EXE", td))[
                f"shortcut {lnk}"]
            ok["plan marks a different claude path NOT done"] = not dict(plan(home, r"C:\other\claude.exe", td))[
                f"shortcut {lnk}"]
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    home = os.path.expanduser("~")
    claude = shutil.which("claude") or os.path.join(home, ".local", "bin", "claude.exe")
    desktop = _ps("[Environment]::GetFolderPath('Desktop')")
    if "--apply" in argv:
        apply(home, claude, desktop)
    for step, done in plan(home, claude, desktop):
        print(("DONE  " if done else "TODO  ") + step)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
