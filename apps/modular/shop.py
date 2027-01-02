#!/usr/bin/env python3
"""Puts what was built in the GHM modular workshop where it works, takes it out again, or puts it on GHM's maps.

    python shop.py look  BUILD.json                     what is in it, file by file; changes nothing
    python shop.py put   BUILD.json PROJECT [--home]    into a project; --home also writes the parts for all your projects
    python shop.py unput NAME PROJECT                   takes that build out again; your own later changes are never lost
    python shop.py map   BUILD.json                     into this GithubMaster: apps/modular/builds/ and its index
    python shop.py index [--check]                      rebuilds that index, or says if it is out of date
    python shop.py --selftest

BUILD.json is the file the workshop saves (Get it, Save the build). put joins settings and connections with the ones that
are there, adds instructions to the end of a CLAUDE.md that exists, and stops before changing anything if a file of yours
would be replaced. Standard library only; it works alone, outside GithubMaster too (all but map and index).
"""
import json, os, pathlib, re, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
BUILDS = HERE / "builds"
NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,59}")
SECRET = re.compile(r"\b(?:sk-ant-[\w-]{10,}|sk-[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|xox[baprs]-[\w-]{10,}|AKIA[0-9A-Z]{16}|AIza[\w-]{30,})")
JOINED = {"CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", ".worktreeinclude"}
# where a part made for GHM itself lives in this repo
GHM_HOMES = {"stacks": "loadout/stacks", "presets": "loadout/presets/experiments/drafts",
             "blocks": "loadout/skills/flow/flow-blocks/blocks", "flows": "loadout/skills/flow/flow-blocks/flows"}


def stop(why):
    sys.exit(f"REFUSED: {why}. Nothing was changed.")


def load(path):
    """The build, with every path in it checked: a build can come from someone else."""
    try:
        b = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
        files = [(str(f["p"]), str(f["t"])) for f in b["files"]]
    except (OSError, ValueError, KeyError, TypeError) as why:
        stop(f"{path} is not a build from the workshop ({type(why).__name__})")
    if not NAME.fullmatch(str(b.get("name"))):
        stop("the build's name is not small letters, digits and dashes")
    for p, _ in files:
        rest = p[2:] if p.startswith("~/") else p
        if not rest or "\\" in rest or ":" in rest or rest.startswith("/") or ".." in rest.split("/") or ".git" in rest.split("/"):
            stop(f"{p} is not a path inside the project")
        if p.startswith("~/") and not rest.startswith(".claude/"):
            stop(f"{p} is outside ~/.claude")
    return b, files


def join(old, new):
    """Two settings files as one: lists gain what is missing, groups are joined, and a value that is there already stays."""
    if isinstance(old, dict) and isinstance(new, dict):
        return {**old, **{k: join(old[k], v) if k in old else v for k, v in new.items()}}
    if isinstance(old, list) and isinstance(new, list):
        return old + [x for x in new if x not in old]
    return old


def kept_values(old, new, at=""):
    """The settings where the project's own value stays because it differs."""
    if isinstance(old, dict) and isinstance(new, dict):
        return [x for k in new if k in old for x in kept_values(old[k], new[k], f"{at}.{k}".strip("."))]
    return [] if isinstance(old, list) or old == new else [at]


def merged(p, old, new, name):
    """What the file should hold after, or None when it is someone else's."""
    base = p.split("/")[-1]
    if old is None or old == new:
        return new
    if base in ("settings.json", "settings.local.json", ".mcp.json", "keybindings.json"):
        try:
            return json.dumps(join(json.loads(old), json.loads(new)), indent=2, ensure_ascii=False) + "\n"
        except ValueError:
            stop(f"{p} is there and is not valid JSON")
    if base == "MEMORY.md" or base == ".worktreeinclude":
        have = old.splitlines()
        return old.rstrip("\n") + "\n" + "".join(x + "\n" for x in new.splitlines() if x not in have)
    if base in JOINED:
        a, z = f"<!-- workshop: {name} -->", f"<!-- end of {name} -->"
        part = f"{a}\n{new.strip()}\n{z}"
        if a in old and z in old:
            return old[:old.index(a)] + part + old[old.index(z) + len(z):]
        return old.rstrip("\n") + "\n\n" + part + "\n"
    return None


def memory_file(project, name):
    git = project / ".git"
    return (git if git.is_dir() else project / ".claude") / f"workshop-{name}.json"


def read(path):
    try:
        return path.read_bytes().decode("utf-8")
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError):
        stop(f"{path} is there and can't be read as text")


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


def put(path, project, home=False):
    b, files = load(path)
    root = pathlib.Path(project).resolve()
    if not root.is_dir():
        stop(f"there is no folder {root}")
    name, plan, clash, later, stays = b["name"], {}, [], [], []
    note = memory_file(root, name)
    before = json.loads(note.read_text(encoding="utf-8")) if note.is_file() else {}
    for p, text in files:
        if p.startswith(("ghm/", "paste/")):
            later.append(p)
            continue
        if p.startswith("~/"):
            if not home:
                later.append(p)
                continue
            at = pathlib.Path.home() / p[2:].replace("/PROJECT/", "/" + re.sub(r"[^A-Za-z0-9]", "-", str(root)) + "/")
        else:
            at = root / p
        if at.is_symlink() or root not in at.resolve().parents and not p.startswith("~/"):
            stop(f"{p} is a link to somewhere else")
        now, mine = read(at), before.get(str(at))
        # a second put starts from what was there before the first, unless the person changed the file since
        start = mine["was"] if mine and mine["now"] == now else now
        new = merged(p, start, text, name)
        if new is None:
            clash.append(p)
        else:
            if start is not None and p.endswith(".json"):
                stays += [f"{p}: {k}" for k in kept_values(json.loads(start), json.loads(text))]
            plan[at] = (start if mine and mine["now"] == now else now, new)
    if clash:
        stop("the project has its own " + ", ".join(clash) + ". Give the part another name in the workshop, or move that file away")
    gone = {p: x for p, x in before.items() if pathlib.Path(p) not in plan}
    for p, x in gone.items():
        if read(pathlib.Path(p)) == x["now"]:
            pathlib.Path(p).unlink() if x["was"] is None else write(pathlib.Path(p), x["was"])
    for at, (_, new) in plan.items():
        write(at, new)
    write(note, json.dumps({str(at): {"was": was, "now": new} for at, (was, new) in plan.items()}, indent=1))
    print(f"PUT {name} in {root}: {len(plan)} files")
    for at in plan:
        print("  " + (at.relative_to(root).as_posix() if root in at.parents else str(at)))
    for s in stays:
        print(f"KEPT your own value of {s}")
    for p in later:
        print(f"LEFT {p}: " + ("goes into GithubMaster (python apps/modular/shop.py map)" if p.startswith("ghm/")
                               else "paste it where it belongs" if p.startswith("paste/") else "for all your projects; add --home to write it"))
    print(f"Take it out again: python {pathlib.Path(__file__).name} unput {name} {project}\nStart a new Claude Code session there to use it.")


def unput(name, project):
    root = pathlib.Path(project).resolve()
    if not NAME.fullmatch(name):
        stop("that is not a build's name")
    note = memory_file(root, name)
    if not note.is_file():
        stop(f"no build called {name} was put in {root}")
    kept = json.loads(note.read_text(encoding="utf-8"))
    changed = [p for p, x in kept.items() if (now := read(pathlib.Path(p))) is not None and now != x["now"]]
    if changed:
        stop("these changed after the build went in: " + ", ".join(changed))
    for p, x in kept.items():
        at = pathlib.Path(p)
        if x["was"] is not None:
            write(at, x["was"])
            continue
        at.unlink(missing_ok=True)
        for d in at.parents:
            if d in (root, pathlib.Path.home()) or not d.is_dir() or any(d.iterdir()):
                break
            d.rmdir()
    note.unlink()
    print(f"OUT {name}: {len(kept)} files are as they were before it.")


def count(blocks):
    out = {}
    for b in blocks or []:
        out[b.get("k", "?")] = out.get(b.get("k", "?"), 0) + 1
        for k, n in count(b.get("kids")).items():
            out[k] = out.get(k, 0) + n
    return out


def index_text(folder):
    rows = []
    for p in sorted(folder.glob("*.json")):
        b = json.loads(p.read_text(encoding="utf-8"))
        cell = lambda t: " ".join(str(t or "").split()).replace("|", "/")[:160]  # noqa: E731
        inside = ", ".join(f"{n} {k}" for k, n in sorted(count(b.get("blocks")).items()))
        rows.append(f"| [`{p.stem}`]({p.name}) | {cell(b.get('desc'))} | {inside} | {cell(b.get('on'))} |")
    return ("# apps/modular/builds: what was built in the workshop\n\nOne file per build, made in GHM modular's workshop and put here by "
            "`python apps/modular/shop.py map BUILD.json`.\nUse one: `python apps/modular/shop.py put apps/modular/builds/NAME.json PROJECT`. "
            "This list is generated; do not edit it.\n\n| build | what it is for | parts | made |\n|---|---|---|---|\n"
            + ("\n".join(rows) if rows else "| none yet | | | |") + "\n")


def on_map(path, repo=None):
    """This repository is public, so a build with a real-looking key in it is refused."""
    b, files = load(path)
    root = repo or HERE.parent.parent
    folder = root / "apps/modular/builds"
    if not (root / "loadout").is_dir():
        stop("map works inside a GithubMaster clone")
    if SECRET.search(json.dumps(b)):
        stop("there is a real-looking key in this build, and GithubMaster is public")
    b.setdefault("about", str(b.get("desc") or "").split("\n")[0])  # the line the atlas shows
    plan = {folder / f"{b['name']}.json": json.dumps(b, indent=1, ensure_ascii=False) + "\n"}
    for p, text in files:
        kind, _, rest = p[4:].partition("/") if p.startswith("ghm/") else ("", "", "")
        if not kind:
            continue
        if kind not in GHM_HOMES or "/" in rest:
            stop(f"GithubMaster has no place for {p}")
        at = root / GHM_HOMES[kind] / rest
        if at.exists() and read(at) != text:
            stop(f"GithubMaster has a different {GHM_HOMES[kind]}/{rest} already. Rename that part in the workshop")
        plan[at] = text
    for at, text in plan.items():
        write(at, text)
        print("wrote " + at.relative_to(root).as_posix())
    write(folder / "README.md", index_text(folder))
    print("wrote apps/modular/builds/README.md")
    atlas = root / "workshop/bench/atlasGHM.py"
    if atlas.is_file() and "modular/builds" in atlas.read_text(encoding="utf-8"):  # the atlas draws the builds
        sys.exit(subprocess.run([sys.executable, "-B", str(atlas)], cwd=root).returncode)


def look(path):
    b, files = load(path)
    print(f"{b['name']}: {b.get('desc') or 'no description'}")
    for p, text in files:
        print(f"  {p}  ({len(text.encode())} bytes)")


def index(check=False):
    now, at = index_text(BUILDS), BUILDS / "README.md"
    if check:
        if not at.is_file() or at.read_text(encoding="utf-8") != now:
            sys.exit("apps/modular/builds/README.md is out of date: python apps/modular/shop.py index")
        print("the index is up to date")
    else:
        write(at, now)
        print("wrote apps/modular/builds/README.md")


def selftest():
    import contextlib, io
    bad = []

    def ok(what, is_so):
        if not is_so:
            bad.append(what)

    def refused(fn, *a):
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                fn(*a)
        except SystemExit as why:
            return str(why.code).startswith("REFUSED")
        return False

    with tempfile.TemporaryDirectory(prefix="shop-") as t, contextlib.redirect_stdout(io.StringIO()):
        t = pathlib.Path(t)
        ws = t / "ws"
        (ws / ".claude").mkdir(parents=True)
        mine = {"permissions": {"allow": ["Read"]}, "model": "opus"}
        write(ws / ".claude/settings.json", json.dumps(mine))
        write(ws / "CLAUDE.md", "# Mine\n")

        def build(files, name="one", **more):
            p = t / f"{name}.json"
            write(p, json.dumps({"name": name, "desc": "d", "files": [{"p": a, "t": b} for a, b in files.items()], "blocks": [], **more}))
            return p

        good = build({"CLAUDE.md": "New line\n", ".claude/settings.json": json.dumps({"permissions": {"allow": ["Bash(ls)"]}, "model": "haiku"}),
                      ".claude/skills/a/SKILL.md": "x\n", "ghm/stacks/a.txt": "deny.base\n"})
        was = {p: p.read_bytes() for p in ws.rglob("*") if p.is_file()}
        put(good, ws)
        s = json.loads((ws / ".claude/settings.json").read_text())
        ok("settings are joined", s["permissions"]["allow"] == ["Read", "Bash(ls)"])
        ok("the project's own value stays", s["model"] == "opus")
        ok("instructions are added, not replaced", (ws / "CLAUDE.md").read_text().startswith("# Mine\n") and "New line" in (ws / "CLAUDE.md").read_text())
        once = (ws / "CLAUDE.md").read_text()
        put(good, ws)
        ok("a second put changes nothing", (ws / "CLAUDE.md").read_text() == once)
        write(ws / ".claude/skills/a/SKILL.md", "my own edit\n")
        ok("unput stops at a later edit", refused(unput, "one", ws))
        ok("put stops at a later edit", refused(put, good, ws))
        write(ws / ".claude/skills/a/SKILL.md", "x\n")
        unput("one", ws)
        ok("unput puts everything back", {p: p.read_bytes() for p in ws.rglob("*") if p.is_file()} == was)
        for path in ("../x", "/x", "~/x", "a/../../x", ".git/hooks/pre-commit", "C:/x", "a\\..\\x"):
            ok(f"{path} is refused", refused(put, build({path: "x"}, "bad"), ws))
        repo = t / "repo"
        (repo / "loadout/stacks").mkdir(parents=True)
        on_map(good, repo)
        ok("map writes the build, its GHM part and the index", (repo / "loadout/stacks/a.txt").is_file()
           and "`one`" in (repo / "apps/modular/builds/README.md").read_text(encoding="utf-8"))
        ok("map refuses a key", refused(on_map, build({"a.txt": "ghp_" + "a1B2" * 9}, "two"), repo))
        ok("map refuses to replace a stack", refused(on_map, build({"ghm/stacks/a.txt": "other\n"}, "three"), repo))
    print("SELFTEST " + ("OK" if not bad else "FAILED: " + "; ".join(bad)))
    return 1 if bad else 0


def main(a):
    flags, a = [x for x in a if x.startswith("--")], [x for x in a if not x.startswith("--")]
    if "--selftest" in flags:
        return selftest()
    want = {"look": 1, "put": 2, "unput": 2, "map": 1, "index": 0}
    if not a or a[0] not in want or len(a) != want[a[0]] + 1 or set(flags) - {"--home", "--check"}:
        print(__doc__)
        return 2
    if a[0] == "put":
        put(a[1], a[2], "--home" in flags)
    elif a[0] == "index":
        index("--check" in flags)
    else:
        {"look": look, "unput": unput, "map": on_map}[a[0]](*a[1:])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
