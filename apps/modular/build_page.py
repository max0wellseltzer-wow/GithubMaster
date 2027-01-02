#!/usr/bin/env python3
"""Build the toy's page from this repo alone, so it opens in a browser.

    python3 apps/modular/build_page.py OUT [--pyodide DIR]
    python3 -m http.server 8124 -d OUT        then open http://localhost:8124

Every live piece is installed into an empty folder by its own install.py, and what it put there (its hook scripts, its
settings, the numbers in its source) becomes a module on the rack. The page's own files are copied beside it.

OUT holds three pages that share those files: index.html (the workshop), soup.html and games.html. See toys.py.

--pyodide DIR  a folder with the unpacked npm package `pyodide` (version below). Without it, `npm pack` fetches it.

Not in here, because it is not in this repo: a personal skill library, and the pieces of private repos. The page works without
them. Pieces GHM has retired are left out too.
Standard library only.
"""
import argparse, ast, collections, hashlib, json, os, pathlib, re, shutil, subprocess, sys, tarfile, tempfile, zipfile
from concurrent.futures import ThreadPoolExecutor

import toys

HERE = pathlib.Path(__file__).resolve().parent
GHM = HERE.parent.parent
LOADOUT, PAGE = GHM / "loadout", HERE / "page"
PYODIDE = "0.27.7"
MOMENT = {"SessionStart": 0, "UserPromptSubmit": 1, "PreModelSwitch": 1, "PreToolUse": 2, "SubagentStart": 2, "PostToolUse": 3,
          "PostToolUseFailure": 3, "Stop": 4, "SubagentStop": 4, "PreCompact": 4, "SessionEnd": 4}
# what an installer has to be told
ARGS = {"obsidian.base": ["--templates", "notes/templates", "--new-notes", "notes"], "logs.append": ["LOG.md"],
        "templates.base": ["--dest", "notes/templates"], "tools.connectors": ["--unused"]}
ARGS["obsidian.base+dash"] = ARGS["obsidian.base"]
SEEDS = {"README.md": "# Demo\n", "LOG.md": "one\n", "memory/notes.md": "# Notes\n"}
# modules with something of their own to set: a longer leash, or a library of GHM's beside them
EXTRA = {"flow.works": {"lib": ["ghm"], "far": 1}}


def installers():
    """piece name -> its folder, for every piece that is not archived"""
    return {p.parent.name: p.parent for p in sorted(LOADOUT.rglob("install.py")) if "." in p.parent.name and "archived" not in p.parts}


def folder(root):
    out = {}
    for d, ds, fs in os.walk(root):
        ds[:] = [x for x in ds if x not in (".git", "__pycache__", "graphify-out")]
        for f in fs:
            p = pathlib.Path(d, f)
            try:
                out[p.relative_to(root).as_posix()] = p.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                pass
    return out


def settings(root):
    try:
        s = json.loads((root / ".claude/settings.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return [], [], {}
    hooks = [[e, g.get("matcher", ""), " ".join([h.get("command", ""), *h.get("args", [])]).strip()]
             for e, gs in s.get("hooks", {}).items() for g in gs for h in g["hooks"]]
    return hooks, s.get("permissions", {}).get("deny", []), s.get("env", {})


def install(name, where):
    """What one piece puts in an empty project, without what the pieces it needs put there. None: it can't be installed alone."""
    with tempfile.TemporaryDirectory(prefix="ghm-page-") as t:
        t = pathlib.Path(t)
        env = dict(os.environ, HOME=str(t / "home"), USERPROFILE=str(t / "home"), GHM_DATA=str(t / "data"), PYTHONDONTWRITEBYTECODE="1")
        (t / "home").mkdir()

        def fresh(n):
            root = t / n
            subprocess.run(["git", "init", "-q", "-b", "work", str(root)], env=env, check=True)
            for f, text in SEEDS.items():
                (root / f).parent.mkdir(parents=True, exist_ok=True)
                (root / f).write_text(text, encoding="utf-8")
            who = ["git", "-c", "user.name=a", "-c", "user.email=a@example.com"]
            subprocess.run([*who, "add", "-A"], cwd=root, env=env, check=True)
            subprocess.run([*who, "commit", "-qm", "start"], cwd=root, env=env, check=True)
            return root

        needs = []

        def put(n, root, depth=0):
            for _ in range(5):
                r = subprocess.run([sys.executable, "-B", str(where[n] / "install.py"), str(root), *ARGS.get(n, [])], cwd=root, env=env,
                                   capture_output=True, text=True, timeout=90, stdin=subprocess.DEVNULL)
                if r.returncode == 0:
                    return True
                m = re.search(r"needs (\S+) installed first", (r.stdout + r.stderr).strip().rpartition("\n")[2])
                if not m or m[1] not in where or m[1] in needs or depth > 3:
                    return False
                needs.append(m[1])
                if not put(m[1], root, depth + 1):
                    return False
            return False

        root = fresh("a")
        try:
            if not put(name, root):
                return None
        except subprocess.TimeoutExpired:
            return None
        files, (hooks, deny, envs) = folder(root), settings(root)
        if needs:
            base = fresh("b")
            for n in reversed(list(needs)):
                put(n, base)
            had, (h0, d0, _) = folder(base), settings(base)
            files = {k: v for k, v in files.items() if had.get(k) != v}
            hooks, deny = [h for h in hooks if h not in h0], [d for d in deny if d not in d0]
        for f in (*SEEDS, ".claude/settings.json"):
            files.pop(f, None)
        hooks = [[e, m, c.replace(f"{GHM.as_posix()}/", "/ghm/")] for e, m, c in hooks]
        return {"f": files, "h": hooks, "deny": deny, "needs": needs, "env": envs}


def skills():
    """skill name, as the toy writes it -> its SKILL.md"""
    out = {}
    for f in [*sorted(LOADOUT.glob("skills/**/SKILL.md")), *sorted((GHM / ".claude/skills").glob("*/SKILL.md"))]:
        if "archived" not in f.parts:
            named = re.search(r"^name:\s*(\S+)", f.read_text(encoding="utf-8")[:3000], re.M)
            for n in {f.parent.name, f.parent.name.replace(".", "-"), named and named[1]} - {None}:
                out.setdefault(n, f)
    return out


def words(name, f):
    """A skill as a module: its text, and a small stand-in for what Claude Code does with it at the start and when it is called"""
    path, run = f".claude/skills/{name}/SKILL.md", ".claude/hooks/claude_code.py"
    return {"f": {run: (HERE / "stand/claude_code.py").read_text(encoding="utf-8"), path: f.read_text(encoding="utf-8")}, "main": path,
            "h": [[e, "", f'python -S -B "$CLAUDE_PROJECT_DIR/{run}" skill {name}'] for e in ("SessionStart", "UserPromptSubmit")],
            "deny": [], "needs": [], "env": {}}


def dials(m):
    """The numbers in a piece's own hook script that a person could turn: [name, value, comment, file]"""
    out, seen = [], []
    rows = {"trim_pointer.py": ("LIMIT", "KEEP")}  # numbers set together on one line that are worth a knob each
    for _, _, c in m["h"]:
        f = re.search(r'\$CLAUDE_PROJECT_DIR/([^"\s]+\.py)', c)
        if not f or f[1] in seen or f[1] not in m["f"] or f[1].endswith("hookkit.py"):
            continue
        seen.append(f[1])
        lines = m["f"][f[1]].splitlines()
        for s in ast.parse(m["f"][f[1]]).body:
            if isinstance(s, ast.Assign) and isinstance(s.targets[0], ast.Tuple) and isinstance(s.value, ast.Tuple) and s.lineno == s.end_lineno:
                notes = lines[s.lineno - 1].partition("#")[2].split(";")
                for i, (t, v) in enumerate(zip(s.targets[0].elts, s.value.elts)):
                    if isinstance(t, ast.Name) and t.id in rows.get(f[1].rsplit("/", 1)[-1], ()):
                        out.append([t.id, v.value, notes[i].strip() if i < len(notes) else "", f[1]])
                continue
            if not (isinstance(s, ast.Assign) and len(s.targets) == 1 and isinstance(s.targets[0], ast.Name) and s.lineno == s.end_lineno):
                continue
            name = s.targets[0].id
            if not name.isupper() or re.search("TIMEOUT|SECONDS|VERSION|CHUNK|SEED", name):
                continue
            try:
                v = eval(compile(ast.Expression(s.value), "", "eval"), {"__builtins__": {}})  # a sum of literals in our own code
            except Exception:
                continue
            if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0:
                note = re.sub(r"\bMax\b[^:.;]*[:;,]?\s*", "", lines[s.lineno - 1].partition("#")[2].strip())[:110]
                out.append([name, v, note, f[1]])
    return (seen[0] if seen else ""), out[:4]


def programs(out, tried, kind, got):
    """Pieces a person runs by hand. page/programs.json says how the toy tries each one; the code is what its installer brings,
    or this repo's own file for the ones that start with /ghm/."""
    (out / "code").mkdir()
    code = collections.defaultdict(lambda: {"b": {}, "p": {}})
    for n, v in tried.items():
        files = {}
        for p, text in ((got.get(n) or {}).get("f") or {}).items():
            files[p] = hashlib.sha1(text.encode()).hexdigest()[:9]
            code[kind[n]]["b"][files[p]] = text
        code[kind[n]]["p"][n] = {**v, "f": files}
        p = v.get("p", "")
        if p and not p.startswith("/ghm/") and p not in files and p not in v.get("g", {}):
            print("this program can't be run in the page:", n)
    for k, v in code.items():
        write(out / f"code/p-{k}.json", v)
    paths = (PAGE / "ghm_files.txt").read_text(encoding="utf-8").split()
    write(out / "code/lib-ghm.json", {p: (GHM / p).read_text(encoding="utf-8") for p in paths if (GHM / p).exists()})


def modules(out):
    where, known = installers(), json.loads((PAGE / "modules.json").read_text(encoding="utf-8"))
    texts = skills()
    tried = json.loads((PAGE / "programs.json").read_text(encoding="utf-8"))
    names = [r[0] for r in known if r[0] in where and r[4] in ("live", "prog")]
    with ThreadPoolExecutor(os.cpu_count() or 2) as pool:
        got = dict(zip(names, pool.map(lambda n: install(n, where), names)))
    got.update({r[0]: words(r[0], texts[r[0]]) for r in known if r[1] == "skill" and r[0] in texts})
    kind = {r[0]: r[1] for r in known}
    programs(out, tried, kind, got)
    for n in tried:
        got.pop(n, None)
    key = lambda text: hashlib.sha1(text.encode()).hexdigest()[:9]
    owners, text_of = collections.defaultdict(set), {}
    for n, m in got.items():
        for text in (m or {"f": {}})["f"].values():
            owners[key(text)].add(kind[n])
            text_of[key(text)] = text
    code = collections.defaultdict(lambda: {"b": {}, "m": {}})
    for h, ks in owners.items():
        code["shared" if len(ks) > 1 else next(iter(ks))]["b"][h] = text_of[h]
    rows, gone = [], []
    for r in known:
        n, m = r[0], got.get(r[0])
        if n in tried or r[1] == "claude":  # Claude Code's own parts come as they are, from page/claude.json
            rows.append(r)
            continue
        if n not in where and n not in got:
            r[4] = "cloud"  # a skill that has since gone
        elif r[4] == "live" and not m:
            gone.append(n)
            continue
        if m:
            main, kn = (m["main"], []) if "main" in m else dials(m)
            r[2] = "".join(map(str, sorted({MOMENT[e] for e, _, _ in m["h"] if e in MOMENT} | ({2} if m["deny"] else set()))))
            r[6] = kn
            code[r[1]]["m"][n] = [{p: key(t) for p, t in m["f"].items()}, m["h"], m["deny"], m["needs"], main,
                                  {**({"env": m["env"]} if m["env"] else {}), **EXTRA.get(n, {})}]
        rows.append(r)
    for k, v in {"shared": {"b": {}, "m": {}}, **code}.items():
        write(out / f"code/{k}.json", v)
    own, stand = json.loads((PAGE / "claude.json").read_text(encoding="utf-8")), (HERE / "stand/claude_code.py").read_text(encoding="utf-8")
    own["b"][key(stand)] = stand
    for n, m in own["m"].items():
        if missing := [p for p, h in m[0].items() if h not in own["b"]]:
            print("page/claude.json is older than stand/claude_code.py:", n, *missing)
    write(out / "code/claude.json", own)
    write(out / "pieces.json", rows)
    return {r[0] for r in rows}, gone


def stacks(have):
    def held(f, seen=()):
        for line in f.read_text(encoding="utf-8").splitlines():
            w = line.split()
            if not w or line[0] == "#":
                continue
            inner = LOADOUT / f"stacks/{w[1]}.txt" if w[0] == "stack" else None
            if inner and inner not in seen and inner.exists():
                yield from held(inner, (*seen, f))
            elif not inner:
                yield w[0].split("/")[-1]

    out = []
    keel = LOADOUT / "presets/experiments/keel/keel.json"
    if keel.exists():
        out.append(["keel", [p.split()[0].split("/")[-1] for p in json.loads(keel.read_text(encoding="utf-8"))["pieces"]], "GHM’s default today", 2])
    for f in sorted((LOADOUT / "stacks").glob("*.txt")):
        first = f.read_text(encoding="utf-8").partition("\n")[0].strip("# ")
        out.append([f.stem, list(dict.fromkeys(held(f))), first[:1].upper() + first[1:]])
    return [[n, [p for p in l if p in have], *rest] for n, l, *rest in out if any(p in have for p in l)]


def python_in_the_page(out, given):
    """Pyodide's own four files, and the parts of Python's library the engine reads, as text"""
    with tempfile.TemporaryDirectory(prefix="ghm-pyodide-") as t:
        src = pathlib.Path(given) if given else pathlib.Path(t, "package")
        if not given:
            npm = shutil.which("npm") or sys.exit("npm is not here to fetch Pyodide. Give its unpacked folder with --pyodide")
            subprocess.run([npm, "pack", f"pyodide@{PYODIDE}", "--silent"], cwd=t, check=True, stdout=subprocess.DEVNULL)
            with tarfile.open(next(pathlib.Path(t).glob("*.tgz"))) as tar:
                tar.extractall(t, filter="data")
        (out / "py").mkdir()
        for f in ("pyodide.js", "pyodide.asm.js", "pyodide.asm.wasm", "pyodide-lock.json"):
            shutil.copy(src / f, out / "py")
        first, rest = {}, {}
        used = set((PAGE / "stdlib.txt").read_text(encoding="utf-8").split())
        skip = re.compile(r"(idlelib|tkinter|turtledemo|lib2to3|ensurepip|pydoc_data|distutils|site-packages|ctypes/macholib|xmlrpc|wsgiref|curses)/|/tests?/")
        with zipfile.ZipFile(src / "python_stdlib.zip") as z:
            for n in z.namelist():
                if n.endswith(".py") and not skip.search(n):
                    (first if n in used else rest)[n] = z.read(n).decode("utf-8", "replace")
        missing = used - set(first)
        if missing:
            print("not in this Pyodide:", *sorted(missing))
        rest["minigit.py"], rest["pytest.py"] = (HERE / "minigit.py").read_text(encoding="utf-8"), (HERE / "minitest.py").read_text(encoding="utf-8")
        write(out / "py/pylib.json", first)
        write(out / "py/more.json", rest)


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("out")
    a.add_argument("--pyodide", metavar="DIR")
    a = a.parse_args()
    out = pathlib.Path(a.out).resolve()
    if out.exists() and any(out.iterdir()):
        sys.exit(f"{out} is not empty. Give a new folder")
    out.mkdir(parents=True, exist_ok=True)
    for name, text in toys.pages((PAGE / "index.html").read_text(encoding="utf-8")).items():
        (out / name).write_text(text, encoding="utf-8")
    for f in [*PAGE.glob("*.js"), *PAGE.glob("*.css"), PAGE / "power.json", PAGE / "map.json", PAGE / "scenes.json", PAGE / "lame.LICENSE.txt"]:
        shutil.copy(f, out)
    for f, to in (("engine.py", "engine.txt"), ("hybrid.py", "hybrid.txt"), ("stand/toy_say.py", "toy_say.txt"), ("shoprun.py", "shoprun.txt"), ("shop.py", "put.txt")):
        shutil.copy(HERE / f, out / to)
    have, gone = modules(out)
    write(out / "stacks.json", stacks(have))
    subprocess.run([sys.executable, "-B", str(PAGE / "build_flows.py"), str(out)], check=True)
    python_in_the_page(out, a.pyodide)
    print(f"{len(have)} modules in {out}")
    if gone:
        print("not installed here, so left out (most need `graphify` on this machine):", *gone)
    print(f"python3 -m http.server 8124 -d {out}")


if __name__ == "__main__":
    main()
