"""readyGHM: says whether the programs a workspace's pieces run are on this PC, warns big when one is not, and installs them.

    python <GithubMaster>/loadout/readyGHM.py <repo>                    what its pieces need, and what is missing; exit 1 if any
    python <GithubMaster>/loadout/readyGHM.py <repo> --install-tools    installs what is missing, then says what still is
    python <GithubMaster>/loadout/readyGHM.py --start <repo>            the SessionStart hook: silent while all is ready

A piece is files and hooks; the program it runs is not always GithubMaster's to ship (rtk, graphify,
Obsidian...); the ones it does ship, Deck and Assay, are in vendor/ (programsGHM.py).
The programs, the pieces that need each and the commands that install them are one table, loadout/README.md.
Until 2026-11-20 a missing one was told only by the piece itself: rtk.base refused, graphify.base crashed,
obsidian.base said nothing. Now every stack and preset is checked against PROGRAMS before its first piece
is installed, and the owner is shown one banner: what is missing, which pieces it stops, the command that
fixes it. At a terminal the banner moves for about two seconds, so it is not scrolled past.

applyGHM.py and presetGHM.py wire --start into the workspace as a SessionStart hook, so every session after
that shows the same banner to the owner (systemMessage) and tells the session to say so (additionalContext),
until the program is there. It prints nothing while all is ready, so it costs nothing then. It runs where
GithubMaster keeps it, as the doctor does: what a workspace needs is read from its stack record and preset.

--install-tools runs each missing program's command for this system (Windows, macOS or Linux: the table has a column
for each) from that table, its launcher first when that is missing too
(uv before graphify). A program with no command (hc) is told, never guessed. A program winget installs
reaches PATH in a new terminal, not this one: it is then said to be installed, and to run again from a new one.

    --selftest
"""

from __future__ import annotations

import json
import re
import shlex
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

G = Path(__file__).resolve().parent        # loadout/
sys.dont_write_bytecode = True     # it loads other tools, and must leave no cache among the code, even when run without -B
sys.path.insert(0, str(G))
import applyGHM as apply  # noqa: E402

TABLE = G / "README.md"           # the one list: program, needed by, install command, what it is, also found at
ACCEPT = ["--accept-source-agreements", "--accept-package-agreements"]     # winget asks nothing when given these


def read_table(text: str) -> tuple[dict, dict]:
    """PROGRAMS (name -> (install command or None, what it is, paths that count too)) and NEEDS (a piece's
    last part, or a family ending in "." -> its programs), from the table in loadout/README.md."""
    programs, needs = {}, {}
    for line in text.splitlines():
        cells = [cell.strip() for cell in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
        if len(cells) != 5 or cells[0] in ("program", "") or set(cells[0]) <= set("-"):
            continue
        name, users, how, what, places = cells
        command = re.fullmatch(r"`(.+)`", how)
        programs[name] = (command.group(1).replace("\\|", "|") if command else None, what, re.findall(r"`([^`]+)`", places))
        for user in re.findall(r"`([^`]+)`", users):
            needs.setdefault(user[:-1] if user.endswith("*") else user, []).append(name)
    return programs, needs


def by_system(text: str, system: str = sys.platform) -> dict:
    """program -> its install command on this system, from the second table in loadout/README.md (program, macos,
    linux). Windows, and an empty cell, keep the first table's command."""
    column = {"darwin": 1}.get(system, 2 if system.startswith("linux") else 0)
    out = {}
    for line in text.splitlines():
        cells = [cell.strip() for cell in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
        if column and len(cells) == 3 and cells[0] not in ("program", "") and not set(cells[0]) <= set("-"):
            command = re.fullmatch(r"`(.+)`", cells[column])
            if command:
                out[cells[0]] = command.group(1).replace("\\|", "|")
    return out


PROGRAMS, NEEDS = read_table(TABLE.read_text(encoding="utf-8"))
PROGRAMS = {name: (by_system(TABLE.read_text(encoding="utf-8")).get(name) or how, what, places)
            for name, (how, what, places) in PROGRAMS.items()}
MANAGERS = (("apt-get", ["install", "-y"]), ("dnf", ["install", "-y"]), ("pacman", ["-S", "--noconfirm"]),
            ("zypper", ["install", "-y"]), ("apk", ["add"]))     # `pkg <name>`: whichever of these Linux has
ME = f'python "{(G / "readyGHM.py").as_posix()}"'
WIDTH = 78
# Apps a person opens on a desktop. Their pieces work without them (obsidian.inbox reads the notes as files), and a
# cloud container has no desktop to install one on, so a cloud start that was told "obsidian not ready, tell the
# owner first" spent a turn on a fix nobody could make (every cloud session, 2026-12-12). `--check` still lists them.
DESKTOP = {"obsidian"}


def there(name: str) -> bool:
    """Whether a program is ready to be run here. graphify on Windows also needs the python its MCP server
    is started with (graphify.base writes that path into .mcp.json)."""
    if name == "python":              # what every hook runs: a Windows Store stub or an old python does not count
        found = shutil.which("python")
        try:                          # a stub that opens the Store, or waits on the console, is no python either
            done = subprocess.run([found, "-c", "import sys; print(sys.version_info >= (3, 11))"], capture_output=True,
                                  text=True, stdin=subprocess.DEVNULL, timeout=60) if found else None
        except subprocess.TimeoutExpired:
            return False
        return bool(done) and done.stdout.strip() == "True"
    if name == "obsidian":
        return bool(shutil.which("obsidian")) or any(Path(place).expanduser().exists() for place in PROGRAMS[name][2])
    if name == "graphify" and os.name == "nt":
        server = apply.settings_merge.piece(apply.settings_merge.find_piece("graphify.base") / "install.py").GRAPHIFY_PY
        return bool(shutil.which("graphify")) and server.exists()
    return bool(shutil.which(name))


def needs(pieces: list[str]) -> dict[str, list[str]]:
    """program -> the pieces (by last part) that run it, in PROGRAMS' order."""
    found: dict = {}
    for piece in pieces:
        last = piece.rsplit("/", 1)[-1]
        for key, programs in NEEDS.items():
            if last == key or (key.endswith(".") and last.startswith(key)):
                for program in programs:
                    found.setdefault(program, []).append(last)
    found["git"] = found["python"] = ["every piece"] if pieces else []      # the table: every piece needs both
    return {name: found[name] for name in PROGRAMS if found.get(name)}


def workspace(repo: Path) -> list[str]:
    """Every piece a workspace recorded: its stacks less what it left out, plus what it added, plus its preset's."""
    pieces = [piece for piece, _, _ in apply.lineup(*apply.chosen(repo))]
    record = Path(repo) / ".claude" / "preset.txt"
    if record.is_file():
        sys.path.insert(0, str(G / "presets"))
        import presetGHM
        name = (record.read_text(encoding="utf-8").split() or [""])[0]
        pieces += [piece.split()[0] for piece in presetGHM.presets().get(name, {}).get("pieces", [])]
    return pieces


def missing(pieces: list[str]) -> dict[str, list[str]]:
    return {name: users for name, users in needs(pieces).items() if not there(name)}


def banner(gaps: dict, where: str, shift: int = 0, colour: bool = False) -> str:
    """The warning: a band that moves with shift, what is missing, what it stops, how to fix it."""
    if not gaps:
        return ""
    band = ("▓▒░ " * (WIDTH // 4 + 2))[shift % 4:][:WIDTH]
    red, yellow, off = ("\033[1;97;41m", "\033[1;93m", "\033[0m") if colour else ("", "", "")
    title = f"⚠  GITHUBMASTER: {len(gaps)} PROGRAM{'S' if len(gaps) > 1 else ''} NOT READY. THE PIECES BELOW WILL NOT WORK  ⚠"
    lines = [yellow + band + off, red + title.center(WIDTH) + off, yellow + band + off]
    for name, users in gaps.items():
        lines += [f"  ✗ {name:9} {PROGRAMS[name][1]}", f"      stops:  {', '.join(dict.fromkeys(users))}",
                  "      fix:    " + (PROGRAMS[name][0] or "by hand: there is no command to give")]
    typed = f'"{where}"' if " " in where else where
    lines += ["", f"  fix all:  {ME} {typed} --install-tools", yellow + band + off]
    return "\n".join(lines)


def shout(gaps: dict, where: str) -> None:
    """The banner at a terminal: it moves for about two seconds, then stays. Anywhere else, printed once."""
    if not gaps:
        return
    if not sys.stdout.isatty():
        print(banner(gaps, where))
        return
    if os.name == "nt":
        os.system("")                     # switches on colour codes in an old Windows console
    height = banner(gaps, where).count("\n") + 1
    for frame in range(12):
        print(("\033[F" * height if frame else "") + banner(gaps, where, frame, colour=frame % 2 == 0), flush=True)
        time.sleep(0.18)


def command(name: str) -> list[str]:
    """A program's install command as words, winget's questions answered in advance and `pkg` made this Linux's
    own package manager (with sudo when not root). [] when there is none."""
    words = shlex.split((PROGRAMS[name][0] or "").replace("{{GHM}}", G.parent.as_posix()))
    if words[:1] == ["pkg"]:
        manager = next(((tool, flags) for tool, flags in MANAGERS if shutil.which(tool)), None)
        if not manager:
            return []
        root = not hasattr(os, "geteuid") or os.geteuid() == 0
        words = (["sudo"] if not root and shutil.which("sudo") else []) + [manager[0], *manager[1], *words[1:]]
    return words + ACCEPT if words[:1] == ["winget"] else words


def order(gaps: dict) -> list[str]:
    """The missing programs in the order to install them: a missing launcher (uv for graphify) before what it installs."""
    out = []
    for name in gaps:
        launcher = (command(name) or [""])[0]
        if launcher in PROGRAMS and launcher not in out and (launcher in gaps or not there(launcher)):
            out.append(launcher)
        if name not in out:
            out.append(name)
    return out


def fresh_path() -> None:
    """On Windows, this process's PATH made what the registry now says. winget adds a program's folder to the
    user's PATH in the registry only, so the pieces installed next, in this same run, could not find what it had
    just installed ("Open a new terminal"). Elsewhere the installers put programs in folders already on PATH."""
    if os.name != "nt":
        return
    import winreg
    parts = []
    for root, key in ((winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
                      (winreg.HKEY_CURRENT_USER, "Environment")):
        try:
            with winreg.OpenKey(root, key) as opened:
                parts += os.path.expandvars(winreg.QueryValueEx(opened, "Path")[0]).split(os.pathsep)
        except OSError:
            pass
    known = os.environ.get("PATH", "").split(os.pathsep)
    os.environ["PATH"] = os.pathsep.join(known + [p for p in parts if p and p not in known])


def install(gaps: dict, run=subprocess.run) -> list[str]:
    """Run each missing program's command, in order(). Returns a line per program to show."""
    said, names = [], order(gaps)
    for name in names:
        words, what = command(name), PROGRAMS[name][1]
        found = shutil.which(words[0]) if words else None
        if not words:
            said.append(f"  {name}: no command to give. {what}")
        elif not found and words[0] not in names:
            said.append(f"  {name}: not installed, {words[0]} is not on this PC. By hand: {PROGRAMS[name][0]}")
        else:
            print(f"installing {name}: {PROGRAMS[name][0]}", flush=True)
            done = run([found or words[0], *words[1:]])
            if done.returncode == 0:
                fresh_path()
            said.append(f"  {name}: " + ("ready" if there(name) else
                                         "installed. Open a new terminal: this one's PATH is older" if done.returncode == 0 else
                                         f"the command failed (exit {done.returncode})"))
    return said


def start(repo: Path) -> str:
    """What the SessionStart hook prints: nothing while all is ready, else JSON with the banner for the owner
    and the order for the session."""
    back = apply.settings_merge.piece(G / "presets/presetGHM.py").restore(repo)
    gaps = missing(workspace(repo))
    if os.environ.get("CLAUDE_CODE_REMOTE") == "true":
        gaps = {name: users for name, users in gaps.items() if name not in DESKTOP}
    if not gaps:
        return json.dumps({"systemMessage": back}) if back else ""
    stopped = ", ".join(dict.fromkeys(user for users in gaps.values() for user in users))
    return json.dumps({"systemMessage": "\n" + banner(gaps, repo.as_posix()),
                       "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext":
                           f"readyGHM: {', '.join(gaps)} not ready on this PC, so these pieces do not work: {stopped}. "
                           f"Tell {apply.settings_merge.owner()} first; `{ME} . --install-tools` installs them."}})


def selftest() -> int:
    """What each stack needs, what the banner says, the order installs run in, and what the hook prints."""
    import tempfile
    global there
    real = there
    lineup = lambda stack, left=(): [piece for piece, _, _ in apply.lineup([stack], {}, list(left))]   # noqa: E731
    short = [piece.rsplit("/", 1)[-1] for piece in apply.installable()]
    text = TABLE.read_text(encoding="utf-8")
    WINDOWS, MAC, LINUX = read_table(text)[0], by_system(text, "darwin"), by_system(text, "linux")
    real_programs = dict(PROGRAMS)
    try:
        PROGRAMS.update(WINDOWS)               # the winget case is read as Windows reads it, on any system
        winget = command("rtk")[-2:] == ACCEPT
        PROGRAMS.update(real_programs)
        cases = [("on Windows, winget is asked nothing", winget),
                 ("macOS and Linux each have their own command for git, uv, rtk and claude, and none is winget's",
                  all(name in MAC and name in LINUX and "winget" not in MAC[name] + LINUX[name] for name in ("git", "uv", "rtk", "claude"))),
                 ("an empty cell keeps the first table's command", "graphify" not in MAC and by_system(text, "win32") == {}),
                 ("`pkg git` is this Linux's own package manager, or nothing",
                  sys.platform != "linux" or command("git")[-1:] == ["git"] and "pkg" not in command("git") or command("git") == []),
                 ("lean needs git, python and rtk only", list(needs(lineup("lean"))) == ["git", "python", "rtk"]),
                 ("lean without rtk.base needs git and python only", list(needs(lineup("lean", ["kits/shrink/rtk/rtk.base"]))) == ["git", "python"]),
                 ("swarm needs graphify through uv, and hc and claude for helpers",
                  {"uv", "graphify", "hc", "claude"} <= set(needs(lineup("swarm")))),
                 ("no pieces, no programs", needs([]) == {}),
                 ("the table has every program, git first", list(PROGRAMS)[:1] == ["git"] and {"uv", "graphify", "rtk", "claude", "hc", "obsidian"} <= set(PROGRAMS)),
                 ("a | inside a command is kept", WINDOWS["claude"][0].endswith("install.ps1 | iex\"") and "install.sh | bash" in MAC["claude"]),
                 ("a command that is not winget's is run as written", command("graphify") == ["uv", "tool", "install", "graphifyy[mcp]"]),
                 ("hc has no command", PROGRAMS["hc"][0] is None),
                 ("every row of NEEDS names a piece that is there",
                  all(any(s == k or (k.endswith(".") and s.startswith(k)) for s in short) for k in NEEDS))]
        there = lambda name: name in ("git", "uv", "python")      # noqa: E731
        gaps = missing(["kits/shrink/rtk/rtk.base", "kits/find/graphify/graphify.base+map", "kits/find/fractal/fractal.herdr"])
        text = banner(gaps, "C:/w")
        cases += [("the banner names what is missing, what it stops and its fix", all(s in text for s in
                   ("rtk", "rtk-ai", "graphify.base+map", "graphifyy", "hc", "by hand", "C:/w --install-tools"))),
                  ("a program that is there is not in the banner", "astral" not in text and not any(s in text for s in ("Git.Git", "xcode-select", "pkg git"))),
                  ("the band moves", banner(gaps, "x", 0) != banner(gaps, "x", 1)),
                  ("nothing missing, no banner", banner({}, "x") == "")]
        there = lambda name: name in ("git", "python")      # noqa: E731
        cases += [("a missing uv is installed before graphify", order({"graphify": ["graphify.base"]}) == ["uv", "graphify"]),
                  ("a program with no command is told, not run",
                   install({"hc": ["fractal.herdr"]}, run=lambda cmd: 1 / 0) == [f"  hc: no command to give. {PROGRAMS['hc'][1]}"])]
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            repo = Path(tmp)
            (repo / "config").mkdir()
            (repo / "config" / "stack.txt").write_text("lean\n", encoding="utf-8")
            said = json.loads(start(repo) or "{}")
            cases.append(("the hook shows the owner a banner and tells the session to say so",
                          "rtk-ai" in said.get("systemMessage", "")
                          and "Tell" in said.get("hookSpecificOutput", {}).get("additionalContext", "")))
            there = lambda name: name != "obsidian"      # noqa: E731
            (repo / "config" / "stack.txt").write_text("frugal\n", encoding="utf-8")
            held = os.environ.get("CLAUDE_CODE_REMOTE")
            os.environ["CLAUDE_CODE_REMOTE"] = "true"
            cloud = start(repo)
            os.environ["CLAUDE_CODE_REMOTE"] = "false"
            desk = start(repo)
            os.environ.pop("CLAUDE_CODE_REMOTE") if held is None else os.environ.update(CLAUDE_CODE_REMOTE=held)
            cases.append(("a desktop app is not asked for in the cloud, but is on a PC", cloud == "" and "obsidian" in desk))
            there = lambda name: True                    # noqa: E731
            cases.append(("the hook says nothing when all is ready", start(repo) == ""))
            gone = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), str(repo / "gone")], capture_output=True, text=True, timeout=120)
            cases.append(("a folder that is not there is refused, not called ready",
                          gone.returncode == 2 and gone.stdout.startswith("REFUSED:")))
    finally:
        there = real
        PROGRAMS.update(real_programs)
    problems = [label for label, held in cases if not held]
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("READY " + ("FAILED" if problems else f"OK ({len(cases)} cases)"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    args = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
    if "--start" in sys.argv:
        if (G.parent / "lens.json").is_file():      # a small GithubMaster: current, or the whole one answers (lensGHM.front)
            import lensGHM
            answered = lensGHM.front(__file__, sys.argv[1:])
            if answered is not None:
                sys.exit(answered)
        try:
            said = start(Path(args[0]).resolve()) if args else ""
        except (Exception, SystemExit) as error:       # never stops a session from starting
            said = f"readyGHM could not read this workspace: {type(error).__name__}: {error}"
        if said:
            print(said)
        sys.exit(0)
    if not args:
        print(__doc__)
        sys.exit(0)
    repo = Path(args[0]).resolve()
    if not repo.is_dir():
        print(f"REFUSED: {repo.as_posix()} is not a folder")
        sys.exit(2)
    gaps = missing(workspace(repo))
    if gaps and "--install-tools" in sys.argv:
        print("\n".join(install(gaps)))
        gaps = missing(workspace(repo))
    shout(gaps, repo.as_posix())
    print("ALL READY" if not gaps else f"NOT READY: {', '.join(gaps)}")
    sys.exit(1 if gaps else 0)
