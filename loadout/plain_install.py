"""The whole of a plain piece's install.py: one script copied beside hookkit.py, its hooks wired, one selftest for all.

    from plain_install import installer
    install = installer(__file__, "guide_terms.py", {"UserPromptSubmit": ""})
    def selftest() -> int:
        return install.selftest()
    if __name__ == "__main__":
        install.main(__doc__)

`install(repo)` does what settings_merge.kit() does; `install.main(__doc__)` is the command line: a folder, or --selftest.
Some 30 installers each held their own copy of these lines and of that test, or no test at all. The smaller copy of
GithubMaster compared on 2026-12-26 had folded them into one, and every install came out the same, byte for byte. The
two lines of selftest stay in each piece: the bench, the gate and six more tools find what to test by that name.
A piece that copies more than its script, or asks something first, keeps an install.py of its own.
"""
import json
import sys
import tempfile
from pathlib import Path

import settings_merge


def installer(file: str, script: str, hooks: dict, args: str = ""):
    """The install function of the piece `file` belongs to: `hooks` is {event: matcher or ""}, `args` follow the script."""
    here = Path(file).resolve().parent

    def install(repo: Path) -> None:
        settings_merge.kit(here, repo, script, hooks, args)

    def selftest() -> int:
        check(install, here, script, hooks, args)
        print(f"{here.name} selftest OK")
        return 0

    def main(doc: str | None) -> None:
        if sys.argv[1:] == ["--selftest"]:
            sys.exit(selftest())
        install(settings_merge.repo_arg(sys.argv[1:], doc))
        print(f"{here.name} installed")

    install.main, install.selftest = main, selftest
    return install


def check(install, here: Path, script: str, hooks: dict, args: str = "") -> None:
    """A plain piece in a throwaway repo: its files whole and nothing else written, every event it names wired once and
    no other, a person's own hook and setting kept, the same bytes on a second run, a path that is no folder refused."""
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t) / "repo"
        settings = repo / ".claude" / "settings.json"
        settings.parent.mkdir(parents=True)
        own = {"hooks": [{"type": "command", "command": "echo mine"}]}
        settings.write_text(json.dumps({"model": "x", "hooks": {"Stop": [own]}}), encoding="utf-8")
        files = lambda: {p.relative_to(repo).as_posix(): p.read_bytes() for p in repo.rglob("*") if p.is_file()}  # noqa: E731
        install(repo)
        made, data = files(), json.loads(settings.read_text(encoding="utf-8"))
        assert data.get("model") == "x" and own in data["hooks"].get("Stop", []), "a person's own setting or hook was lost"
        wired = {event: [(g.get("matcher", ""), h["command"]) for g in groups for h in g["hooks"] if g != own] for event, groups in data["hooks"].items()}
        assert {event for event, lines in wired.items() if lines} == set(hooks), f"wired {wired}, wanted {sorted(hooks)}"
        for event, match in hooks.items():
            assert len(wired[event]) == 1, f"{event}: wired {len(wired[event])} times"
            matcher, line = wired[event][0]
            assert matcher == match, f"{event}: matcher {matcher!r}, wanted {match!r}"
            assert line.endswith(f'/.claude/hooks/{script}"' + (f" {args}" if args else "")), f"{event}: {line}"
        assert made.keys() == {".claude/settings.json", ".claude/hooks/hookkit.py", f".claude/hooks/{script}"}, sorted(made)
        for name, source in ((script, here / script), ("hookkit.py", settings_merge.LOADOUT / "kits" / "hookkit.py")):
            assert made[f".claude/hooks/{name}"] == source.read_bytes(), f"{name} is not the one GithubMaster holds"
        install(repo)
        assert files() == made, "a second run changed something"
        ghost = Path(t) / "ghost"
        try:
            install(ghost)
        except SystemExit as stop:
            assert str(stop).startswith("REFUSED"), stop
        else:
            raise AssertionError("a path that is no folder was not refused")
        assert not ghost.exists() and files() == made, "a refused run wrote something"


def selftest() -> int:
    """check() passes a sound installer and names each of these broken ones: a check that cannot fail proves nothing."""
    here = settings_merge.find_piece("guide.terms")
    script, hooks = "guide_terms.py", {"UserPromptSubmit": ""}
    sound = installer(here / "install.py", script, hooks)
    check(sound, here, script, hooks)
    kit = settings_merge.kit

    def over(repo):                                    # the owner's settings replaced, not joined
        sound(repo)
        (Path(repo) / ".claude" / "settings.json").write_text('{"hooks": {}}', encoding="utf-8")

    def litter(repo):
        sound(repo)
        (Path(repo) / "left.txt").write_text("x", encoding="utf-8")

    runs = []

    def grows(repo):                                   # one more space at the end each time
        sound(repo)
        runs.append(1)
        with open(Path(repo) / ".claude" / "settings.json", "a", encoding="utf-8") as held:
            held.write(" " * len(runs))

    def makes(repo):
        Path(repo).mkdir(exist_ok=True)
        sound(repo)

    broken = {"the owner's settings lost": over, "a file nobody named": litter, "a second run that changes something": grows,
              "a folder made for a wrong path": makes, "another matcher": lambda repo: kit(here, repo, script, {"UserPromptSubmit": "x"}),
              "another event": lambda repo: kit(here, repo, script, {"Stop": ""}), "other arguments": lambda repo: kit(here, repo, script, hooks, "--hook")}
    missed = []
    for what, install in broken.items():
        try:
            check(install, here, script, hooks)
            missed.append(what)
        except AssertionError:
            pass
    print("\n".join(f"  not noticed: {what}" for what in missed) or "PLAIN INSTALL OK (1 sound, 7 broken)")
    return 1 if missed else 0


if __name__ == "__main__":
    if sys.argv[1:] != ["--selftest"]:
        sys.exit(__doc__ + "\nnext: python -B loadout/plain_install.py --selftest")
    sys.exit(selftest())
