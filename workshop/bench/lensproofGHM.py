"""lensproofGHM: does a small GithubMaster do what the whole one does, for the pieces it holds? No session, no tokens.

    python -B workshop/bench/lensproofGHM.py NAME...       a preset, `stack:NAME` or a piece: its lens (loadout/lensGHM.py) is
                                                           made, and set beside the whole; one line each, exit 1 when they differ
    python -B workshop/bench/lensproofGHM.py --all         every preset in use, every stack and every piece (some minutes)
    python -B workshop/bench/lensproofGHM.py --selftest    its own proof, then the default and every piece changed since master:
                                                           this is how the gate runs it

The same three times over, once from the whole GithubMaster and once from the lens:
    install   the same files, byte for byte (what names GithubMaster's own folder read as <ghm>), or the same refusal
    day       every hook of dietGHM's day answers the same: exit code, output, errors
    doctor    (the default only) the start hooks on a workspace hurt in each of HURTS' ways: the same words, the same repair
A lens lists its own files by following what each file names, so a file reached in a way nobody can follow is missing from
it. That shows here, by name, at the commit that brings it in, and is worth knowing without any lens: it is a link a cut or
a rename would break in silence.
"""

from __future__ import annotations

import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dietGHM as diet  # noqa: E402
import lensGHM as lens  # noqa: E402

MOVING = (re.compile(r"\d{4}-\d\d-\d\d[ T]\d\d:\d\d(:\d\d)?(\.\d+)?(Z|[+-]\d\d:?\d\d)?"), re.compile(r"\b\d+(\.\d+)? ?m?s\b"), re.compile(r"\b1[789]\d{8}(\.\d+)?\b"),
          re.compile(r"\b(?=[0-9a-f]*\d)[0-9a-f]{7,40}\b"))    # a commit's name: the settings it holds name GithubMaster's folder


def _rtk_install():
    """rtk.base's installer, which says what GHM_HOME it writes: one reader of that, not a copy."""
    spec = importlib.util.spec_from_file_location("rtk_base_install", diet.LOADOUT / "kits" / "shrink" / "rtk" / "rtk.base" / "install.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@lru_cache(maxsize=None)
def ghm_home(root: Path) -> Path:
    """What rtk.base names as GithubMaster's folder (GHM_HOME) when installed from root: from a linked worktree the
    whole says its main checkout and a lens, in no git repo, says itself. Both are read as <ghm>."""
    return _rtk_install().main_checkout(root)


def plain(text: str, repo: Path, root: Path) -> str:
    """The text with the two folders named the same in both runs, and the clock taken out."""
    forms = {form: word for given, word in ((ghm_home(root), "<ghm>"), (root, "<ghm>"), (repo.parent, "<tmp>")) for path in (given, given.resolve())
             for form in (str(path), path.as_posix(), json.dumps(str(path))[1:-1])}
    for form in sorted(forms, key=len, reverse=True):          # a folder inside another first
        text = text.replace(form, forms[form])
    for moving in MOVING:
        text = moving.sub("<time>", text)
    return text


def tree(repo: Path, root: Path) -> dict:
    out = {}
    for path in sorted(repo.rglob("*")):
        rel = path.relative_to(repo).as_posix()
        if path.is_file() and not rel.startswith((".git/", "graphify-out/")) and "__pycache__" not in rel:      # graphify-out: a map drawn in the background, at its own pace
            out[rel] = plain(path.read_bytes().decode("utf-8", "replace"), repo, root)
    return out


def apart(a: dict, b: dict) -> str:
    """The first way two trees differ, "" when they do not."""
    for rel in sorted(set(a) | set(b)):
        if a.get(rel) != b.get(rel):
            return f"{rel} " + ("only from the whole" if rel not in b else "only from the lens" if rel not in a else "differs")
    return ""


def lived(name: str, root: Path, tmp: Path, days: bool = True) -> tuple:
    """(why it would not install, the tree, every hook's answers over a day) with the pieces taken from root."""
    home = {"HOME": str(tmp / "home"), "USERPROFILE": str(tmp / "home"), "GHM_DATA": str(tmp / "home" / ".githubmaster"), "GHM_HOME": ""}
    (tmp / "home").mkdir(parents=True)
    repo, heard = diet.folder(tmp), []
    why = diet.put_on(name, repo, home, root / "loadout")
    held = tree(repo, root)
    if not why and days:
        diet.commit(repo, "pieces")
        diet.day(repo, home, heard)
    return plain(why, repo, root), held, [(m, h, code, plain(out, repo, root), plain(err, repo, root)) for m, h, code, out, err in heard], repo


SHELF = lens.Shelf(diet.LOADOUT)          # each file read once for all the lenses made here


def differs(name: str, whole: Path = diet.ROOT, spoil: str = "") -> str:
    """How a lens of this name parts from the whole, "" when it does not. `spoil`: a file taken out of it first (the test)."""
    with tempfile.TemporaryDirectory(prefix="lensproof-", ignore_cleanup_errors=True) as made:
        tmp = Path(made)
        small = tmp / "small"
        lens.make(small, [name], whole / "loadout", test=False, shelf=SHELF)
        # asked as itself: its card says its source is gone, so neither front() nor a repair hands the question to the whole
        card = json.loads((small / lens.MARK).read_text(encoding="utf-8"))
        (small / lens.MARK).write_text(json.dumps({**card, "source": str(tmp / "gone")}), encoding="utf-8")
        if spoil:
            (small / "loadout" / spoil).unlink()
        big, little = lived(name, whole, tmp / "a"), lived(name, small, tmp / "b")
        if big[0] != little[0]:
            return f"install: {little[0] or 'it installs, and from the whole it does not: ' + big[0]}"
        found = apart(big[1], little[1])
        if found:
            return f"install: {found}"
        for one, other in zip(big[2], little[2]):
            if one != other:
                return f"{one[0]}: {one[1]} answered (exit {other[2]}) {(other[3] + other[4])[:300]!r}, from the whole (exit {one[2]}) {(one[3] + one[4])[:300]!r}"
        if len(big[2]) != len(little[2]):
            return f"a day started {len(little[2])} hooks, from the whole {len(big[2])}"
        return hurt(whole, small, big[3], little[3], tmp) if name == diet.default() else ""


def hooks_in(repo: Path) -> list:
    return sorted((repo / ".claude" / "hooks").glob("*.py"))


def reworded(path: Path, change) -> None:
    path.write_text(change(path.read_text(encoding="utf-8")), encoding="utf-8")


HURTS = {      # what goes wrong in a workspace, each on a copy of its own: the doctor must say and mend the same
    "nothing wrong": lambda repo: None,
    "a hook deleted": lambda repo: hooks_in(repo)[0].unlink(),
    "every hook deleted": lambda repo: [path.unlink() for path in hooks_in(repo)],
    "a hook emptied": lambda repo: hooks_in(repo)[-1].write_text("", encoding="utf-8"),
    "a hook that does not parse": lambda repo: hooks_in(repo)[1].write_text("def (", encoding="utf-8"),
    "a hook changed by hand": lambda repo: reworded(hooks_in(repo)[1], lambda text: text + "\n# mine\n"),
    "a hook of another piece": lambda repo: shutil.copy2(diet.LOADOUT / "guards/mainpush/mainpush.refuse/mainpush_refuse.py", repo / ".claude" / "hooks"),
    "a module that stands in for json": lambda repo: (repo / ".claude" / "hooks" / "json.py").write_text("", encoding="utf-8"),
    "settings with no hooks": lambda repo: reworded(repo / ".claude" / "settings.json", lambda text: json.dumps({**json.loads(text), "hooks": {}})),
    "settings that do not parse": lambda repo: reworded(repo / ".claude" / "settings.json", lambda text: text[:-20]),
    "settings gone": lambda repo: (repo / ".claude" / "settings.json").unlink(),
    "all hooks switched off": lambda repo: reworded(repo / ".claude" / "settings.json", lambda text: json.dumps({**json.loads(text), "disableAllHooks": True})),
    "no limits": lambda repo: (repo / ".claude" / "settings.local.json").unlink(missing_ok=True),
    "no record of the preset": lambda repo: (repo / ".claude" / "preset.txt").unlink(),
    "a record of a preset nobody has": lambda repo: (repo / ".claude" / "preset.txt").write_text("nosuch\n[]\n[]\n", encoding="utf-8"),
}


def hurt(whole: Path, small: Path, one_repo: Path, other_repo: Path, tmp: Path) -> str:
    """Both start hooks, from the whole and from the lens, on a workspace hurt each way."""

    def one(row: tuple) -> str:
        what, change = row
        ends = []
        for side, root, repo in (("whole", whole, one_repo), ("lens", small, other_repo)):
            at = tmp / f"hurt-{sorted(HURTS).index(what)}-{side}"
            copy, home = at / "shop", {"HOME": str(at / "home"), "USERPROFILE": str(at / "home"), "GHM_DATA": str(at / "home" / ".githubmaster"), "GHM_HOME": ""}
            (at / "home").mkdir(parents=True)
            shutil.copytree(repo, copy, symlinks=True)
            change(copy)
            said = []
            for tool in lens.TOOLS[:2]:
                done = subprocess.run([sys.executable, "-B", str(root / "loadout" / tool), "--start", str(copy)], capture_output=True, text=True, encoding="utf-8",
                                      errors="replace", input=json.dumps({"hook_event_name": "SessionStart", "source": "startup", "session_id": "x", "cwd": str(copy)}),
                                      env={**{k: v for k, v in diet.os.environ.items() if not k.startswith("CLAUDE")}, **home}, timeout=300)
                said.append((tool, done.returncode, plain(done.stdout, copy, root), plain(done.stderr, copy, root)))
            ends.append((said, tree(copy, root)))
        if ends[0][0] != ends[1][0]:
            return f"{what}: from the lens {str(ends[1][0])[:300]}, from the whole {str(ends[0][0])[:300]}"
        found = apart(ends[0][1], ends[1][1])
        return f"{what}: after the repair {found}" if found else ""

    with ThreadPoolExecutor(4) as pool:
        return next((line for line in pool.map(one, HURTS.items()) if line), "")


def prove(names: list) -> list:
    """The faults; a line for each name as it ends."""
    bad = []

    def one(name: str) -> str:
        try:
            return differs(name)
        except (Exception, SystemExit) as error:      # noqa: BLE001 a proof that broke proved nothing
            return f"{type(error).__name__}: {error}"
    with ThreadPoolExecutor(4) as pool:
        for name, found in zip(names, pool.map(one, names)):
            print(f"{'DIFFERS' if found else 'same   '} {name}{': ' + found if found else ''}", flush=True)
            bad += [f"{name}: {found}"] * bool(found)
    return bad


def everything() -> list:
    presets = sorted(p.stem for p in (diet.LOADOUT / "presets" / "use").glob("*.json"))
    return [diet.default(), *presets, *(f"stack:{p.stem}" for p in sorted((diet.LOADOUT / "stacks").glob("*.txt"))), *sorted(diet.settings_merge._pieces(diet.LOADOUT))]


def selftest() -> int:
    """A lens that lost a file it needs must be told apart, a piece outside it refused by name; then the gate itself."""
    bad = []
    lost = differs("keel.os", spoil="kits/hookkit.py")
    bad += [f"a lens without hookkit.py passed: {lost!r}"] * ("hookkit.py" not in lost)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        small, repo = Path(tmp) / "small", Path(tmp) / "repo"
        lens.make(small, ["trim.pointer"], test=False)
        repo.mkdir()
        done = subprocess.run([sys.executable, "-B", "-c", "import sys; sys.path.insert(0, sys.argv[1]); import settings_merge; settings_merge.find_piece('loop.repeat')",
                               str(small / "loadout")], capture_output=True, text=True)
        bad += [f"a piece left out was not refused by name: {done.stderr[-200:]}"] * (not done.returncode or "loop.repeat: no piece of that name" not in done.stderr)
        # the source changed: the whole one answers, and the lens is written again behind it
        fake = Path(tmp) / "whole"
        shutil.copytree(small, fake)
        (fake / lens.MARK).unlink()
        lens.make(Path(tmp) / "used", ["trim.pointer"], fake / "loadout", test=False)
        with open(fake / "loadout" / "doctorGHM.py", "a", encoding="utf-8") as page:
            page.write('\n\nif "--start" in sys.argv:\n    print("NEWER")\n')
        text = (fake / "loadout" / "doctorGHM.py").read_text(encoding="utf-8")
        (fake / "loadout" / "doctorGHM.py").write_text(text.replace('if __name__ == "__main__":', 'if "--start" in sys.argv:\n    print("NEWER")\nif __name__ == "__main__":'), encoding="utf-8")
        start = lambda: subprocess.run([sys.executable, "-B", str(Path(tmp) / "used" / "loadout" / "doctorGHM.py"), "--start", str(repo)], input="{}", capture_output=True, text=True).stdout  # noqa: E731
        bad += ["the source changed and the lens answered from its old copy"] * ("NEWER" not in start())
        for _ in range(100):
            if not any(lens.stale(Path(tmp) / "used", json.loads((Path(tmp) / "used" / lens.MARK).read_text(encoding="utf-8")))):
                break
            diet.time.sleep(0.2)
        bad += ["the lens was not written again after its source changed"] * ("NEWER" not in (Path(tmp) / "used" / "loadout" / "doctorGHM.py").read_text(encoding="utf-8"))
        shutil.rmtree(fake, ignore_errors=True)
        bad += ["with its source gone the lens said nothing"] * ("NEWER" not in start())
    bad += prove([diet.default(), *diet.pieces_changed()])
    for line in bad:
        print("  " + line)
    if bad:
        print("next: name the missing file in the code that uses it (its path as one text), so lensGHM can follow it")
    print("LENS PROOF " + ("FAILED" if bad else "OK"))
    return 1 if bad else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--selftest"]:
        sys.exit(selftest())
    if not args or args[0].startswith("-") and args != ["--all"]:
        print(__doc__)
        sys.exit(0 if args[:1] in ([], ["--help"], ["-h"]) else 2)
    sys.exit(1 if prove(everything() if args == ["--all"] else args) else 0)
