"""strainGHM: strain a changed piece before commit: does it install, is it asleep, does a huge input break it, does it repeat itself?

    empty      its installer says installed and left nothing behind, or wired a hook to a file it did not bring
    asleep     it waits for a tool or an event by a name Claude Code no longer uses, so it never runs (sleepers.py)
    swollen    fed a command, prompt or transcript of 1 MB, it crashes or passes its ten seconds, and a guard is gone (supernova.py)
    again      told the same day twice, or on another clock or a Windows pipe, it answers differently (gage.py)

    python -B workshop/bench/strainGHM.py             the pieces changed against origin/master, uncommitted ones too
    python -B workshop/bench/strainGHM.py NAME...     these pieces (route.dupspawn, or a word: guard.)
    python -B workshop/bench/strainGHM.py --all       every piece (about five minutes)
    python -B workshop/bench/strainGHM.py --selftest

A change to loadout/kits/hookkit.py strains the guards, which all read commands through it, and it or settings_merge.py
also strains a sample of the other pieces that import it. Exit 1 when a piece is empty, asleep
or breaks; `slow` and `differs` lines are for you to judge (a line that prints the hour differs by design). Pieces are
installed in throwaway repos and no command is ever run. Why: each strain found a real fault with every selftest green, a
way past the guards on 2026-12-24 and two pieces silent since a tool was renamed on 2026-12-25. The three live in
workshop/research/2026-12-23_strange-wave/, whose README says what the others there are for. verifyGHM runs this.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "workshop" / "research" / "2026-12-23_strange-wave"))
import gage  # noqa: E402
import sleepers  # noqa: E402
import supernova  # noqa: E402

FAULTS = ("ASLEEP", "BREAKS", "EMPTY")
KIT = "loadout/kits/hookkit.py"
SHARED = {KIT: "hookkit", "loadout/settings_merge.py": "settings_merge"}   # files many pieces import
SAMPLE = 8                                                                  # importers strained for each one changed


def changed(top: Path = ROOT) -> list[str]:
    """Paths that differ from where this branch left origin/master, the uncommitted and the new ones too."""
    def git(*args: str) -> list[str]:
        return subprocess.run(["git", "-C", str(top), *args], capture_output=True, text=True, encoding="utf-8").stdout.splitlines()

    base = (git("merge-base", "HEAD", "origin/master") or git("rev-parse", "HEAD") or [""])[0]
    return sorted({*git("diff", "--name-only", base), *git("ls-files", "--others", "--exclude-standard")})


def touched(paths: list[str], homes: list[Path]) -> list[Path]:
    """The pieces these paths belong to. A shared file among them adds SAMPLE of the pieces that import it, spread over
    the list; the kit also adds every guard, which all read commands through it."""
    under = [h.relative_to(ROOT).as_posix() for h in homes]
    got = {h for h, name in zip(homes, under) if any(p.startswith(name + "/") for p in paths)
           or KIT in paths and name.startswith("loadout/guards/")}
    for path, module in SHARED.items():
        if path in paths:
            wants = re.compile(rf"(?m)^\s*(?:from|import)\s[^#\n]*\b{module}\b")
            users = [h for h in homes if h not in got and any(wants.search(f.read_text(encoding="utf-8", errors="replace")) for f in h.glob("*.py"))]
            got |= set(users[::max(1, -(-len(users) // SAMPLE))])
    return [h for h in homes if h in got]


def empty(piece: Path) -> str:
    """What is wrong with what the installer left in a bare repo, or "". One that refuses has said so itself. Why: with
    the one line that copies its file planted out, tools.mcpgate passed every proof (2026-12-26)."""
    with tempfile.TemporaryDirectory(prefix="strain-", ignore_cleanup_errors=True) as tmp:
        repo, home = Path(tmp) / "repo", Path(tmp) / "home"
        home.mkdir()
        subprocess.run(["git", "init", "-q", str(repo)], check=True, capture_output=True)
        tree = lambda: {f: f.read_bytes() for f in Path(tmp).rglob("*") if f.is_file() and not f.is_symlink()}  # noqa: E731
        before = tree()
        done = subprocess.run([sys.executable, "-B", str(piece / "install.py"), str(repo)], cwd=repo, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=120,
                              env={**os.environ, "HOME": str(home), "USERPROFILE": str(home)})
        if done.returncode:
            return ""
        said = re.search(r"\binstalled\b", done.stdout) and not re.search(r"\bnot installed\b", done.stdout)
        if said and tree() == before:            # some only take things out or look, and say so in other words
            return "its installer says installed and left nothing behind"
        settings = repo / ".claude" / "settings.json"
        hooks = json.loads(settings.read_text(encoding="utf-8")).get("hooks", {}) if settings.is_file() else {}
        for name in re.findall(r"\$CLAUDE_PROJECT_DIR/(\.claude/hooks/[\w.+-]+)", json.dumps(hooks)):
            if not (repo / name).exists():
                return f"its installer wires {name} and did not bring it"
    return ""


def strain(piece: Path) -> list[tuple[str, str]]:
    """[(word, line)] for one piece: ASLEEP and BREAKS are faults, the others are to look at."""
    out = [({"asleep": "ASLEEP"}.get(state, state), why) for _, state, why in sleepers.look(piece) or []]
    out += [("EMPTY", why) for why in [empty(piece)] if why]
    for state, _, event, shape, small, big, why in supernova.swell(piece):
        if state != "holds":
            out.append(({"breaks": "BREAKS"}.get(state, "slow"), f"{event}, {shape}: {small} s, swollen {big} s {why}".rstrip()))
    out += [("differs", f"{event}, {change}: {a!r} then {b!r}") for _, event, change, a, b in gage.gage(piece) or []]
    return out


def selftest() -> int:
    homes = gage.pieces([])
    names = lambda *paths: [h.name for h in touched(list(paths), homes)]  # noqa: E731
    assert names("loadout/kits/find/route/route.dupspawn/route_dupspawn.py") == ["route.dupspawn"]
    shared = names("loadout/settings_merge.py")
    assert 0 < len(shared) <= SAMPLE, shared
    assert set(names(KIT)) - {n for n in names(KIT) if n.startswith("guard.")}, "the kit strains more than the guards"
    assert not names("README.md", "loadout/kits/find/route/README.md") and "guard.forcepush" in names(KIT)
    with tempfile.TemporaryDirectory() as tmp:
        fake = Path(tmp) / "install.py"
        wire = "import sys, pathlib\np = pathlib.Path(sys.argv[1]) / '.claude'\np.mkdir()\n(p / 'settings.json').write_text('%s')\n"
        hook = '{"hooks": {"Stop": [{"hooks": [{"command": "python $CLAUDE_PROJECT_DIR/.claude/hooks/x.py"}]}]}}'
        for text, want in (("print('installed')\n", "nothing behind"), (wire % hook, "x.py and did not bring it"), (wire % "{}", ""), ("raise SystemExit('REFUSED')\n", "")):
            fake.write_text(text, encoding="utf-8")
            assert want in empty(Path(tmp)) and bool(want) == bool(empty(Path(tmp))), (text, empty(Path(tmp)))
    assert not [w for w, _ in strain(next(h for h in homes if h.name == "guard.grades")) if w in FAULTS]
    print("STRAIN OK")
    return 0


def main(argv: list[str]) -> int:
    if argv == ["--selftest"]:
        return selftest()
    if [a for a in argv if a.startswith("-") and a != "--all"]:
        print(__doc__)
        return 2
    words = [a for a in argv if a != "--all"]
    homes = gage.pieces(words)
    if words and not homes:
        print(f"no piece is called {' or '.join(words)}: workshop/maps/PIECES.md lists them")
        return 2
    if not argv:
        homes = touched(changed(), homes)
    with ThreadPoolExecutor(3) as pool:
        rows = [(home.name, *row) for home, got in zip(homes, pool.map(strain, homes)) for row in got]
    for name, word, line in rows:
        print(f"{word:9} {name:24} {line}")
    bad = sorted({name for name, word, _ in rows if word in FAULTS})
    print(f"STRAIN FAILED: {', '.join(bad)}" if bad else f"STRAIN OK ({len(homes)} pieces, {len(rows)} lines to look at)")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
