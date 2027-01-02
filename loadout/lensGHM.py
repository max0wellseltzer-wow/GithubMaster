"""lensGHM: small GithubMasters made from this one by a command, never written by hand and never kept up by hand.

    ghm lens                                      the small ones on this PC: what each is for, its size, whether it is current
    ghm lens make <folder> <name>...              one holding what the names need: a preset, a stack, a piece, or a workspace
    ghm lens check <folder>                       is it whole, unedited, and what this GithubMaster is today? exit 1: no
    ghm lens need <name>...                       the files it would hold, and which file asked for each

One source, many small copies (Max, 2026-12-26). GHM-half, a second GithubMaster kept by hand, was out of date within days.
A lens is written by code from the files here: the pieces a setup holds, and whatever those files import or name, followed
until nothing new turns up (needs()). Nobody lists files, so a new dependency comes along by itself. Its lens.json says
what it is for and what every file was when it was copied.

It is used without being asked. The preset everywhereGHM puts in each new folder, and `ghm preset apply <preset> <folder>
--local`, end in settle(): the lens of that setup is made in ~/.githubmaster/lenses/ (one for a setup, shared by its
folders), and the folder's two start hooks (doctorGHM, readyGHM) run from it. They run there compiled, and go on running
when the big folder was moved or deleted. Every start asks front() first: a file changed here since, a file
of the lens changed by hand, or a hook in the workspace the lens does not hold, and the lens is written again or the whole
GithubMaster does the work. On any doubt the whole one is used; no guard, hook or rule is ever chosen by a lens. A piece that
is not in it is refused by name (settings_merge.find_piece). GHM_LENS=0 turns settle() off.
workshop/bench/lensproofGHM.py proves a lens does what the whole does, at the gate, for the default and each changed piece.
Cost to a session: 0 bytes; the check at a start is one look at each file's size and time.
workshop/build/pocketGHM.py is the other cut: every piece, without the bench, for a session that makes pieces.
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

G = Path(__file__).resolve().parent                          # loadout/, of the whole GithubMaster or of a lens
MARK = "lens.json"
# What a workspace asks of GithubMaster after the install: its two start hooks, and the repair they start (ghm fix).
TOOLS = ("doctorGHM.py", "readyGHM.py", "lensGHM.py")
SKIP = {"__pycache__", "evals", "eval"}
WIDE, LIGHT = 25, 120_000      # a folder a program looks into comes along whole up to this many files, or bytes


def is_lens(top: Path) -> bool:
    return (top / MARK).is_file()


def data() -> Path:
    return Path(os.environ.get("GHM_DATA") or Path.home() / ".githubmaster") / "lenses"


# ------------------------------------------------------------------------------------------------ what a name needs

class Shelf:
    """The files of a loadout/, by path and by name, each read once."""

    def __init__(self, root: Path) -> None:
        self.root, self.files, self.named = root, {}, {}
        for at, folders, names in os.walk(root):
            folders[:] = sorted(f for f in folders if f not in SKIP)
            for name in sorted(names):
                rel = (Path(at) / name).relative_to(root).as_posix()
                self.files[rel] = Path(at) / name
                self.named.setdefault(name, []).append(rel)
        self.pieces = {}
        for rel in self.named.get("install.py", []):
            folder = rel.rpartition("/")[0]
            self.pieces.setdefault(folder.rpartition("/")[2], folder)
        self.owned = set(self.pieces.values())
        self.skills: dict = {}                                   # a skill's name -> its folders
        for rel in self.named.get("SKILL.md", []):
            folder = rel.rpartition("/")[0]
            last = folder.rpartition("/")[2]
            for name in {last, last.rpartition(".")[0], last.replace(".", "-")}:     # works.rare goes in as works-rare
                self.skills.setdefault(name, []).append(folder)
        self._refs: dict = {}

    def under(self, folder: str) -> list:
        return [rel for rel in self.files if rel.startswith(folder + "/")]

    def at(self, own: str, path: str) -> set:
        """The files at a path a program puts together (`HERE.parent / "x" / "y.txt"`): looked for from its own folder
        upward to GithubMaster's top. A folder counts whole up to WIDE files or LIGHT bytes; a bigger one is a place to look things up in,
        unless the path is three names long: that is one place and no other."""
        here = self.root / own
        for base in (here, *here.parents):
            place = base / path
            if place.is_file():
                rel = os.path.relpath(place, self.root).replace(os.sep, "/")
                if rel.startswith("../.") or rel.startswith("../") and rel.endswith(".py") and own not in self.owned:   # git's own; a tool's reports
                    return set()
                self.files.setdefault(rel, place)
                return {rel}
            if place.is_dir():
                inside = [p for p in sorted(place.rglob("*")) if p.is_file() and not SKIP & set(p.relative_to(place).parts)]
                if path.count("/") < 2 and len(inside) > WIDE and sum(p.stat().st_size for p in inside) > LIGHT or base == self.root.parent and (path[0] == "." or "/" not in path):
                    return set()
                rels = {os.path.relpath(p, self.root).replace(os.sep, "/"): p for p in inside}
                for rel, p in rels.items():
                    self.files.setdefault(rel, p)
                return set(rels)
            if base == self.root.parent:
                break
        return set()

    def refs(self, rel: str) -> set:
        """The files a program names: what it imports, and each text in it that is a file's or a piece's name or path.
        Its docstrings and its selftest are no need of its own."""
        if rel in self._refs:
            return self._refs[rel]
        out: set = set()
        if rel.startswith("../"):                       # the workshop's: what it imports beside itself, no more
            for word in re.findall(r"^(?:from|import) (\w+)", self.files[rel].read_text(encoding="utf-8"), re.M) if rel.endswith(".py") else ():
                out |= self.bench(word + ".py") | set(self.named.get(word + ".py", [])[:1])
        elif rel.endswith(".py") and not rel.startswith("skills/"):      # a skill is a page with its own tools beside it
            try:
                tree = ast.parse(self.files[rel].read_text(encoding="utf-8"))
            except (SyntaxError, ValueError):
                tree = ast.Module(body=[], type_ignores=[])
            own = rel.rpartition("/")[0]
            texts = sorted({n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and re.fullmatch(r"[\w-]+(\.\w+)+", n.value)})
            todo = [tree]
            while todo:
                node = todo.pop()
                body = getattr(node, "body", None)
                if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and body \
                        and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                    body[0].value.value = None                                                       # its docstring
                if isinstance(node, ast.FunctionDef) and "selftest" in node.name:
                    continue
                if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
                    parts, left = [], node
                    while isinstance(left, ast.BinOp) and isinstance(left.op, ast.Div) and isinstance(left.right, ast.Constant) and isinstance(left.right.value, str):
                        parts.insert(0, left.right.value.strip("/"))
                        left = left.left
                    # HERE, G, LOADOUT, Path(__file__)...: GithubMaster's own places are module constants; `repo / "docs"` is a workspace's
                    base = ast.dump(left)
                    if (re.search(r"id='_?[A-Z][A-Z_0-9]*'|__file__|attr='[A-Z]+'", base)) and parts and all(parts) and ".." not in parts and not re.search(r"[*?\s]", "".join(parts)):
                        whole = self.at(own, "/".join(parts))
                        if not whole:                            # too big to come along: the files in it the program itself names
                            for word in texts:
                                whole |= self.at(own, "/".join([*parts, word]))
                        out |= whole
                if isinstance(node, (ast.List, ast.Tuple, ast.Set)) and node.elts:                      # a list of skills
                    named = [getattr(each, "value", None) for each in node.elts]
                    if all(isinstance(name, str) and name in self.skills for name in named):
                        out |= {found for name in named for folder in self.skills[name] for found in self.under(folder)}
                if isinstance(node, ast.Import):
                    words = [alias.name.split(".")[0] + ".py" for alias in node.names]
                elif isinstance(node, ast.ImportFrom):
                    words = [node.module.split(".")[0] + ".py"] if node.module else []
                elif isinstance(node, ast.Constant) and isinstance(node.value, str) and len(node.value) < 300:
                    words = [node.value.strip(), *re.findall(r"\bneeds ([\w+-]+\.[\w+-]+)", node.value)]     # `X needs Y installed first`
                else:
                    words = []
                for word in words:
                    out |= self.find(word, own) | (self.bench(word) if isinstance(node, (ast.Import, ast.ImportFrom)) else set())
                todo += ast.iter_child_nodes(node)
        elif rel.endswith(".json") and rel.rpartition("/")[2] in ("moments.json",):
            for word in re.findall(r'"((?:[\w.+-]+/)+[\w.+-]+)"', self.files[rel].read_text(encoding="utf-8")):
                out |= self.find(word, "")
        self._refs[rel] = out - {rel}
        return self._refs[rel]

    def bench(self, module: str) -> set:
        """A program of workshop/bench a piece imports (tools.unused reads transcripts with benchGHM's own reader)."""
        place = self.root.parent / "workshop" / "bench" / module
        if module in self.named or not place.is_file():
            return set()
        self.files.setdefault(f"../workshop/bench/{module}", place)
        return {f"../workshop/bench/{module}"}

    def find(self, word: str, own: str) -> set:
        word = word.replace("\\", "/").strip("/")
        last = word.rpartition("/")[2]
        if last in self.pieces and (word == last or self.pieces[last].endswith(word)):
            return set(self.under(self.pieces[last]))
        if "-" in word and word in self.skills:
            return {rel for folder in self.skills[word] for rel in self.under(folder)}
        hits = self.named.get(last, [])
        beside = f"{own}/{word}" if own else word
        if beside in self.files:
            return {beside}
        if "/" in word:
            return {rel for rel in hits if rel == word or rel.endswith("/" + word)}
        return set(hits) if len(hits) <= 3 else set()            # README.md, install.py: a name so common says nothing


def held(names: list, shelf: Shelf) -> tuple[set, list]:
    """(the files the names themselves are, the names in full). A name nobody has is refused."""
    out, full = set(), []
    for name in names:
        kind, _, bare = name.rpartition(":")
        preset = [rel for rel in shelf.named.get(f"{bare}.json", []) if rel.startswith("presets/")] if kind in ("", "preset") else []
        stack = f"stacks/{bare}.txt" if kind in ("", "stack") else ""
        if preset:
            out.add(preset[0])
            made = json.loads(shelf.files[preset[0]].read_text(encoding="utf-8"))
            more, _ = held(["piece:" + p.split()[0] for p in [*made["pieces"], *made.get("dropped", [])]], shelf)
            out |= more
            full.append(f"preset:{bare}")
        elif stack in shelf.files:
            out.add(stack)
            for line in shelf.files[stack].read_text(encoding="utf-8").splitlines():
                word = line.split("#")[0].split()
                if word:                                        # `stack <name>` brings another stack in
                    more, _ = held([f"stack:{word[1]}" if word[0] == "stack" else "piece:" + word[0].rstrip("/").rpartition("/")[2]], shelf)
                    out |= more
            full.append(f"stack:{bare}")
        else:
            last = bare.rstrip("/").rpartition("/")[2]
            folder = shelf.pieces.get(last) or shelf.pieces.get(last.split("+")[0])
            if not folder:
                raise SystemExit(f"REFUSED: {name}: no preset, stack or piece of that name in {shelf.root}. Nothing was written.")
            out |= set(shelf.under(folder))
            full.append(f"piece:{folder.rpartition('/')[2]}")
    return out, list(dict.fromkeys(full))


def needs(names: list, shelf: Shelf) -> dict:
    """{file: the file that asked for it, "" for what the names are and the tools}: followed until nothing new turns up."""
    first, _ = held([*names, "piece:doctor.base", "piece:breath.ladder"], shelf)
    why = dict.fromkeys(sorted(first | {tool for tool in TOOLS if tool in shelf.files}), "")
    todo = list(why)
    while todo:
        rel = todo.pop()
        for new in sorted(shelf.refs(rel) - set(why)):
            why[new] = rel
            todo.append(new)
    return why


def wanted(repo: Path) -> list:
    """What a workspace holds, as names: its recorded preset and stacks, and each piece added beside them."""
    out = []
    record = repo / ".claude" / "preset.txt"
    if record.is_file():
        out += [f"preset:{line.strip()}" for line in record.read_text(encoding="utf-8", errors="replace").splitlines()[:1] if line.strip()]
    stack = repo / "config" / "stack.txt"
    if stack.is_file():
        import applyGHM
        stacks, extra, _ = applyGHM.chosen(repo)
        out += [f"stack:{name}" for name in stacks] + [f"piece:{piece.rpartition('/')[2]}" for piece in extra]
    return sorted(set(out))


# ------------------------------------------------------------------------------------------------ writing one

def note(path: Path) -> list:
    st = path.stat()
    return [st.st_size, st.st_mtime_ns]


def make(target: Path, names: list, source: Path = G, test: bool = True, shelf: Shelf | None = None) -> dict:
    """Write (or bring up to date) the lens of these names in target. Only a new or empty folder, or a lens, is written to.
    It is written beside first and its two tools are run there (tried): one that lacks a file it needs is refused, and what
    stood in target stays. Then each file goes in whole under its name, lens.json last."""
    if is_lens(source.parent):
        raise SystemExit(f"REFUSED: {source.parent} is a small GithubMaster itself. Make one from the whole: "
                         f"{json.loads((source.parent / MARK).read_text(encoding='utf-8'))['source']}")
    if target.exists() and any(target.iterdir()) and not is_lens(target):
        raise SystemExit(f"REFUSED: {target} holds other files, and is not a lens. Nothing was written.")
    shelf = shelf or Shelf(source)
    _, full = held(names, shelf)
    files = sorted(needs(names, shelf))
    if test:
        import tempfile
        with tempfile.TemporaryDirectory(prefix="lens-", ignore_cleanup_errors=True) as tmp:
            write(Path(tmp) / "small", full, files, shelf)
            wrong = tried(Path(tmp) / "small", source, Path(tmp))
        if wrong:
            raise SystemExit(f"REFUSED: a small GithubMaster for {', '.join(full)} does not do what the whole one does: {wrong}. Nothing was written.")
    return write(target, full, files, shelf)


def tried(top: Path, source: Path, tmp: Path) -> str:
    """What the lens's start tools say on an empty repo that the whole's do not; "" when they are the same."""
    repo = tmp / "empty"
    (repo / ".claude").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "--template=", str(repo)], capture_output=True)
    for tool in TOOLS[:2]:
        said = []
        for root in (source, top / "loadout"):
            done = subprocess.run([sys.executable, "-B", str(root / tool), "--start", str(repo)], input="{}", capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=120)
            said.append((done.returncode, "\n".join(part.replace(str(root), "<loadout>").replace(root.as_posix(), "<loadout>") for part in (done.stdout, done.stderr))))
        if said[0] != said[1]:
            return f"{tool} said {(said[1][1].strip().splitlines() or ['nothing'])[-1][:200]!r}"
    return ""


def write(target: Path, full: list, wanted_files: list, shelf: Shelf) -> dict:
    import py_compile

    import settings_merge
    source = shelf.root
    was = json.loads((target / MARK).read_text(encoding="utf-8"))["files"] if is_lens(target) else {}
    files = {}
    for rel in wanted_files:
        home, copy = source / rel, target / "loadout" / rel
        copy.parent.mkdir(parents=True, exist_ok=True)
        seen = note(home)
        if not copy.is_file() or was.get(rel, [0, 0, 0])[1:] != [seen, note(copy)]:
            settings_merge.swap_in(copy, home.read_bytes())
            shutil.copystat(home, copy)
            if rel.endswith(".py") and (rel.count("/") == 0 or rel.startswith("presets/") or rel == "kits/hookkit.py"):
                # `python -B` reads what is there: the tools need not be compiled at every start
                py_compile.compile(str(copy), quiet=2, invalidation_mode=py_compile.PycInvalidationMode.CHECKED_HASH)
        files[rel] = [hashlib.sha256(copy.read_bytes()).hexdigest()[:16], seen, note(copy)]
    for rel in set(was) - set(files):
        (target / "loadout" / rel).unlink(missing_ok=True)
    folders = sorted({rel.rpartition("/")[0] for rel in files})
    card = {"for": full, "source": source.parent.as_posix(), "files": files,
            "folders": {folder: sorted(p.name for p in (source / folder).iterdir() if p.is_file()) for folder in folders if folder.rpartition("/")[2] in shelf.pieces},
            "outside": sorted({name for name in shelf.named if name.endswith(".py")} - {rel.rpartition("/")[2] for rel in files})}
    settings_merge.swap_in(target / "README.md", page(card, len(shelf.files)))
    settings_merge.swap_in(target / MARK, json.dumps(card) + "\n")
    return card


def page(card: dict, whole: int) -> str:
    return (f"# A small GithubMaster, made by code\n\nIt holds what `{'`, `'.join(card['for'])}` needs: {len(card['files'])} of the {whole} files under "
            f"`loadout/`. Never edit it: change the whole one, `{card['source']}`, and this is written again by itself.\n"
            "A piece that is not in it is refused by name. `ghm lens check <this folder>` says whether it is current.\n")


def stale(top: Path, card: dict) -> tuple[list, list]:
    """(files of the lens changed by hand or gone, files of the source changed, new or gone since). By size and time only."""
    source, own, moved = Path(card["source"]) / "loadout", [], []
    for rel, (_, seen, copied) in card["files"].items():
        try:
            if note(top / "loadout" / rel) != copied:
                own.append(rel)
        except OSError:
            own.append(rel)
        try:
            if note(source / rel) != seen:
                moved.append(rel)
        except OSError:
            moved.append(rel)
    for folder, names in card["folders"].items():
        now = sorted(p.name for p in (source / folder).iterdir() if p.is_file()) if (source / folder).is_dir() else []
        moved += [f"{folder}/{name}" for name in set(now) - set(names)]
    return own, moved


# ------------------------------------------------------------------------------------------------ used by itself

def settle(repo: Path) -> str:
    """After a preset was put on a folder with --local: the lens of that setup is there and current, and the folder's two
    start hooks run from it. One line for the owner, "" when there is nothing to do. Never raises: the hooks then stay on
    the whole GithubMaster. Only settings.local.json is touched, this clone's own file: settings.json goes to other
    PCs and fresh cloud containers through git, where this PC's lens is not, so what stands there keeps the whole one's path."""
    try:
        import settings_merge
        repo = Path(repo).resolve()
        local = repo / ".claude" / "settings.local.json"
        if os.environ.get("GHM_LENS") == "0" or is_lens(G.parent) or repo == G.parent or G.is_relative_to(repo) or not local.is_file():
            return ""
        settings, names = json.loads(local.read_text(encoding="utf-8-sig")), wanted(repo)
        if not names or turned(settings, G.as_posix(), "x") == settings:
            return ""
        top = data() / ("-".join(name.partition(":")[2] for name in names)[:40] + "-" + hashlib.sha1("\n".join([G.as_posix(), *names]).encode()).hexdigest()[:8])
        card = json.loads((top / MARK).read_text(encoding="utf-8")) if is_lens(top) else None
        if card is None or any(stale(top, card)):
            top.mkdir(parents=True, exist_ok=True)
            card = make(top, names)
        if strangers(repo, card):                       # a hook of a piece no record names: the whole one looks after this folder
            return ""
        settings_merge.save(local, turned(settings, G.as_posix(), f"{top.as_posix()}/loadout"))
        return "lens       the two start hooks run from this setup's own small GithubMaster (ghm lens)"
    except (Exception, SystemExit) as error:            # noqa: BLE001 a saving that fails is no fault of the install
        return f"lens       not made, the start hooks run from {G.parent}: {type(error).__name__}: {error}"


def turned(settings: dict, here: str, there: str) -> dict:
    """The settings with the two start hooks' programs named in `there` instead of `here`. Every other word stays."""
    out = json.loads(json.dumps(settings))
    for group in (out.get("hooks") or {}).get("SessionStart") or []:
        for hook in group.get("hooks", []):
            for tool in TOOLS[:2]:
                hook["command"] = str(hook.get("command", "")).replace(f'"{here}/{tool}" --start', f'"{there}/{tool}" --start')
    return out


def back(settings: dict) -> dict:
    """The settings as they were before settle(): for an installer that compares them with what it wrote."""
    found = {m[1] for m in re.finditer(r'"((?:[^"\\\\]|\\\\.)*?/lenses/[^/"]+/loadout)/(?:doctorGHM|readyGHM)\.py', "\n".join(
        str(hook.get("command", "")) for group in (settings.get("hooks") or {}).get("SessionStart") or [] for hook in group.get("hooks", [])))}
    for there in found:
        settings = turned(settings, there, G.as_posix())
    return settings


def strangers(repo: Path, card: dict) -> list:
    """GithubMaster's own scripts in the workspace's hooks that this lens does not hold."""
    folder = repo / ".claude" / "hooks"
    outside = set(card["outside"])
    return sorted(p.name for p in folder.glob("*.py") if p.name in outside) if folder.is_dir() else []


def front(program: str, args: list) -> int | None:
    """Asked by doctorGHM and readyGHM at a start, before anything else. None: go on here. A number: the whole
    GithubMaster answered, with that exit code. In the whole GithubMaster this is one look at a file that is not there."""
    top = Path(program).resolve().parent.parent
    if not is_lens(top):
        return None
    whole = None
    try:
        card = json.loads((top / MARK).read_text(encoding="utf-8"))
        whole = Path(card["source"]) / "loadout" / Path(program).name
        if not whole.is_file():
            return None                                 # moved, deleted, another PC: this copy is what there is
        own, moved = stale(top, card)
        repo = next((Path(arg) for arg in args if not arg.startswith("--")), None)
        odd = strangers(repo.resolve(), card) if repo else []
        if own or moved:                                # written again from the source, then used from the next start on
            tool = Path(card["source"]) / "loadout" / "lensGHM.py"
            subprocess.Popen([sys.executable, "-B", str(tool), "make", str(top), *card["for"]], stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        if not (own or moved or odd):
            return None
    except Exception:                                   # noqa: BLE001 an unreadable lens: the whole one, if there is one
        if whole is None or not whole.is_file():
            return None
    sys.stdout.flush()
    return subprocess.run([sys.executable, "-B", str(whole), *args]).returncode


# ------------------------------------------------------------------------------------------------ the command

def listing() -> str:
    rows = []
    for top in sorted(data().iterdir()) if data().is_dir() else []:
        if is_lens(top):
            card = json.loads((top / MARK).read_text(encoding="utf-8"))
            own, moved = stale(top, card)
            state = "current" if not (own or moved) else "its source is gone: used as it is" if not Path(card["source"]).is_dir() else "written again at the next session start"
            rows.append(f"{top.name}: {', '.join(card['for'])}; {len(card['files'])} files, {sum(f[1][0] for f in card['files'].values()) // 1024:,} KB; {state}")
    return "\n".join(rows) or "no small GithubMaster on this PC yet: `ghm go <folder>` or `ghm preset apply <preset> <folder>` makes one"


def main(argv: list) -> int:
    if not argv:
        print(listing())
        return 0
    verb, rest = argv[0], argv[1:]
    if verb in ("make", "need") and rest[verb == "make":]:
        names = []
        for name in rest[verb == "make":]:
            names += wanted(Path(name).resolve()) if (Path(name) / ".claude").is_dir() else [name]
        if not names:
            print("REFUSED: that workspace records no preset and no stack: name one")
            return 1
        if verb == "need":
            shelf = Shelf(G)
            why = needs(names, shelf)
            print("\n".join(f"{rel}{f'   (named by {by})' if by else ''}" for rel, by in why.items()) + f"\n{len(why)} of {len(shelf.files)} files")
            return 0
        card = make(Path(rest[0]).resolve(), names)
        print(f"made {rest[0]}: {', '.join(card['for'])}, {len(card['files'])} files")
        return 0
    if verb == "check" and len(rest) == 1:
        top = Path(rest[0]).resolve()
        if not is_lens(top):
            print(f"REFUSED: {top} is no small GithubMaster ({MARK} is not there)")
            return 1
        card = json.loads((top / MARK).read_text(encoding="utf-8"))
        own, moved = stale(top, card)
        print("\n".join([f"changed by hand or gone  {rel}" for rel in own] + [f"changed in the source    {rel}" for rel in moved])
              or f"LENS OK: {len(card['files'])} files, as {card['source']} has them")
        return 1 if own or moved else 0
    if verb == "--selftest":
        return selftest()
    print(__doc__)
    return 0 if verb in ("--help", "-h") else 2


def selftest() -> int:
    import tempfile
    bad, sys.dont_write_bytecode = [], True
    shelf = Shelf(G)
    small = needs(["trim.pointer"], shelf)
    bad += [f"trim.pointer's lens lacks {rel}" for rel in ("kits/hookkit.py", "settings_merge.py", "doctorGHM.py", "ghmGHM.py") if rel not in small]
    bad += [f"a lens for one piece holds {len(small)} of {len(shelf.files)} files"] * (len(small) > len(shelf.files) // 3)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        fake = Path(tmp) / "whole" / "loadout"                 # a made-up source: a.one needs shared.py, which reads words.txt
        for rel, text in {"kits/a/a.one/install.py": "import shared\n", "shared.py": '"""names other.py"""\nopen("words.txt")\n', "words.txt": "x", "other.py": "",
                          "kits/b/b.two/install.py": "", "checks/doctor/doctor.base/install.py": "", "kits/breath/breath.ladder/install.py": "",
                          "doctorGHM.py": "", "readyGHM.py": ""}.items():
            (fake / rel).parent.mkdir(parents=True, exist_ok=True)
            (fake / rel).write_text(text, encoding="utf-8")
        top = Path(tmp) / "small"
        card = make(top, ["a.one"], fake, test=False)
        got = set(card["files"])
        bad += [f"followed wrongly: {sorted(got)}"] * bool({"kits/a/a.one/install.py", "shared.py", "words.txt"} - got or {"other.py", "kits/b/b.two/install.py"} & got)
        bad += ["fresh, yet stale"] * any(stale(top, card))
        first = (top / MARK).read_bytes()
        make(top, ["a.one"], fake, test=False)
        bad += ["made twice, not the same"] * ((top / MARK).read_bytes() != first)
        (fake / "kits/a/a.one/more.py").write_text("", encoding="utf-8")
        bad += ["a file added to a piece was not seen"] * (stale(top, card)[1] != ["kits/a/a.one/more.py"])
        (top / "loadout" / "shared.py").write_text("edited = 1\n", encoding="utf-8")
        bad += ["a hand edit was not seen"] * (stale(top, card)[0] != ["shared.py"])
        card = make(top, ["a.one"], fake, test=False)
        bad += ["a hand edit was kept"] * ("edited" in (top / "loadout" / "shared.py").read_text(encoding="utf-8") or any(stale(top, card)))
        for what, call in (("a folder of someone's files", lambda: make(Path(tmp), ["a.one"], fake)), ("a lens of a lens", lambda: make(Path(tmp) / "x", ["a.one"], top / "loadout")),
                           ("a name nobody has", lambda: make(Path(tmp) / "y", ["no.such"], fake))):
            try:
                call()
                bad.append(f"{what} was not refused")
            except SystemExit as said:
                bad += [f"{what}: {said}"] * ("REFUSED" not in str(said))
    for line in bad:
        print("  " + line)
    print("LENS " + ("FAILED" if bad else "OK"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
