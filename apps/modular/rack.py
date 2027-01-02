"""Runs a rack built in GHM modular for real: the pieces' own installers set it up, then every action goes through it.

    python3 rack.py build RACK.json WORKSPACE      install the rack's pieces, in rack order, with its dials and cables
    python3 rack.py start                          a session starts
    python3 rack.py ask "the job"                  the person's message
    python3 rack.py do "npm test"                  a command: asked first, then run, then its output passes the rack
    python3 rack.py save PATH < text               a file write
    python3 rack.py see PATH                       a file read
    python3 rack.py done "the closing message"     the reply that would end the session
    python3 rack.py receipt                        what the rack did, as one JSON object
    python3 rack.py flow FLOW.json|BASE64 PROJECT         put a flow from the flow workshop in a project, checked by GHM's flow.py
    python3 rack.py get PROJECT [NAME]                    read a project's .claude/ out as a rack: NAME.ghm.txt opens in the toy, NAME.json goes to `put`
    python3 rack.py put RACK.json|BASE64 PROJECT [--out A,B]   put the whole rack in one project: pieces, dials, own modules, hybrids, cables.
                                                          What is there already and the same stays untouched; --out takes modules out
    python3 rack.py unput PROJECT                         take back what `put` did there, and nothing else
    python3 rack.py default RACK.json|BASE64 NAME         write the rack into this GithubMaster clone as the new default preset
    python3 rack.py undo                                  take back what the last `default` wrote here, and nothing else
    python3 rack.py stack JSON|BASE64                     write a stackable or a domain as loadout/stacks/<name>.txt

Run all but `build`, `flow`, `get`, `put`, `unput`, `stack`, `default` and `undo` inside the workspace. Exit 2 means the rack stopped the action and it did not happen; exit 3 means the
rack wants a person's yes. The first text printed by the rack is marked "RACK"; do not work around it.
"""
import ast, base64, importlib.util, inspect, json, os, pathlib, re, shlex, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import engine  # hits, read, rule_hit, size: Claude Code's rules for what a hook's answer means

LOADOUT = HERE.parent.parent / "loadout"
MOMENT = {"SessionStart": 0, "UserPromptSubmit": 1, "PreModelSwitch": 1, "PreToolUse": 2, "SubagentStart": 2, "PostToolUse": 3,
          "PostToolUseFailure": 3, "Stop": 4, "SubagentStop": 4, "PreCompact": 4, "SessionEnd": 4}
KINDS = "fuse relay smallest agree backup excuse dub short turns shift size night wake off rest strikes trust echo dose once cop key hold seesaw combo purse either nag eyes through".split()
CABLES = "wake off rest strikes trust echo key".split()
SHOW = 6000


def git(ws, *a):
    return subprocess.run(["git", *a], cwd=ws, capture_output=True, text=True).stdout


DIAL = r"(?m)^({}\s*=\s*)[^#\n]*?(?=\s*(?:#|$))"      # the whole value: `3 * 3600` turned to 7200 must not become `7200 * 3600`


def state_dir(ws):
    d = pathlib.Path(ws, git(ws, "rev-parse", "--git-dir").strip()) / "ghm-rack"
    d.mkdir(exist_ok=True)
    return d


def settings(ws):
    try: return json.loads(pathlib.Path(ws, ".claude/settings.json").read_text(encoding="utf-8"))
    except (OSError, ValueError): return {}


def wired(ws):
    s = settings(ws)
    return ([[e, g.get("matcher", ""), " ".join([h.get("command", "")] + [shlex.quote(a) for a in h.get("args", [])])]
             for e, gs in s.get("hooks", {}).items() for g in gs for h in g.get("hooks", [])], s.get("permissions", {}).get("deny", []))


def installer(name):
    return next((p for p in LOADOUT.glob(f"*/**/{name}/install.py") if "archived" not in p.parts), None)


LAST = "18e03038cfc7eb371c1813472fa7062e1c425d3a"      # the last commit of GithubMaster that held the pieces it has retired since


def retired(name, _home={}):
    """The installer of a piece GithubMaster has retired, from its own git history. The copy is kept in .git, for hooks that point into it."""
    top = LOADOUT.parent; home = top / ".git" / "ghm-modular-old"
    if "home" not in _home:
        _home["home"] = None
        if not (home / "loadout").is_dir() and (top / ".git").is_dir():
            have = lambda: subprocess.run(["git", "rev-parse", "-q", "--verify", LAST + "^{commit}"], cwd=top, capture_output=True).returncode == 0
            if not have(): subprocess.run(["git", "fetch", "-q", "--depth", "1", "origin", LAST], cwd=top, capture_output=True, stdin=subprocess.DEVNULL)
            q = subprocess.run(["git", "archive", "--format=tar", LAST, "loadout"], cwd=top, capture_output=True) if have() else None
            if q and q.returncode == 0:
                import io, tarfile
                with tarfile.open(fileobj=io.BytesIO(q.stdout)) as f: f.extractall(home, filter="data")
        if (home / "loadout").is_dir(): _home["home"] = home / "loadout"
    return _home["home"] and next((p for p in _home["home"].glob(f"*/**/{name}/install.py") if "archived" not in p.relative_to(home).parts), None)


def install(name, ws, seen, depth=0):
    """One piece by its own installer; what it says it needs first goes in first."""
    path = installer(name)
    if not path:        # a retired piece brings the helper files of its day, and modules share them: what was there, and today's kit, stay
        path, hooks = retired(name), ws / ".claude" / "hooks"
        if not path: return "no such piece"
        had = {p: p.read_bytes() for p in hooks.glob("*") if p.is_file()} if hooks.is_dir() else {}
        why = lay_in(path, ws, seen, depth)
        for p, data in had.items(): p.write_bytes(data)
        if (hooks / "hookkit.py").is_file(): (hooks / "hookkit.py").write_bytes((LOADOUT / "kits/hookkit.py").read_bytes())
        return why
    return lay_in(path, ws, seen, depth)


def lay_in(path, ws, seen, depth):
    for _ in range(4):
        q = subprocess.run([sys.executable, "-B", str(path), str(ws)], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120)
        if q.returncode == 0: return ""
        last = ((q.stdout + q.stderr).strip().splitlines() or ["it stopped"])[-1]
        need = re.search(r"needs (\S+) installed first", last)
        if not need or need.group(1) in seen or depth > 3: return last
        seen.add(need.group(1))
        why = install(need.group(1), ws, seen, depth + 1)
        if why: return why
    return last


def place(m, ws, had=None):
    """One module in the workspace with its changed code and dials: (its hooks, its permission rules, what went wrong).
    `had` remembers what each installer wired: a module can be in two hybrids of one rack, and is installed once."""
    old_hooks, old_deny = wired(ws)
    if m.get("own"):
        own = m["own"]; f = ws / ".claude/hooks" / pathlib.PurePath(own["f"]).name
        f.parent.mkdir(parents=True, exist_ok=True); f.write_text(own["c"], encoding="utf-8")
        hooks, deny = [[own["e"], own.get("on", ""), f'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/{f.name}"']], []
    elif m.get("say"):                    # a program of GithubMaster's, run at a moment: what it prints becomes a note
        why = "" if any(a.startswith("/ghm/") for a in m["say"]["args"]) else install(m["n"], ws, set())
        if why: return [], [], why
        f = ws / ".claude/hooks/toy_say.py"; f.parent.mkdir(parents=True, exist_ok=True); f.write_text((HERE / "stand/toy_say.py").read_text(encoding="utf-8"), encoding="utf-8")
        args = " ".join(shlex.quote(str(a).replace("/ghm/", LOADOUT.parent.as_posix() + "/")) for a in m["say"]["args"])
        hooks, deny = [[m["say"]["e"], "", f'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/toy_say.py" {args}']], []
        return ([] if MOMENT.get(m["say"]["e"]) in (m.get("off") or []) else hooks), deny, ""
    else:
        why = install(m["n"], ws, set())
        if why: return [], [], why
        now, now_deny = wired(ws)
        hooks, deny = [h for h in now if h not in old_hooks], [d for d in now_deny if d not in old_deny]
        if had is not None: hooks, deny = had.setdefault(m["n"], (hooks, deny))
    for path, text in (m.get("src") or {}).items():
        f = (ws / path).resolve()
        if ws in f.parents and f.exists(): f.write_text(text, encoding="utf-8")
    for const, value, path in m.get("k") or []:
        f = (ws / path).resolve()
        if ws in f.parents and f.exists() and re.fullmatch(r"\w+", const) and isinstance(value, (int, float)):
            f.write_text(re.sub(DIAL.format(const), lambda q: q.group(1) + str(value), f.read_text(encoding="utf-8"), count=1), encoding="utf-8")
    off = m.get("off") or []
    return [h for h in hooks if MOMENT.get(h[0]) not in off], [] if 2 in off else deny, ""


def runner(ws):
    """What hybrids and cables run on: hybrid.py, GithubMaster's flow_mod.py and hookkit.py."""
    hooks = ws / ".claude" / "hooks"; hooks.mkdir(parents=True, exist_ok=True)
    for src in (HERE / "hybrid.py", LOADOUT / "kits/guide/flow/flow.mod/flow_mod.py", LOADOUT / "kits/hookkit.py"): (hooks / src.name).write_text(src.read_text(encoding="utf-8"), encoding="utf-8")


def hybrid_file(name, h, a, b, ws):
    """The two parents as one module: hybrid.py, GithubMaster's flow_mod.py and hookkit.py, and a small file that names them."""
    if h["kind"] not in KINDS or not re.fullmatch(r"hy\.\w+", name) or not isinstance(h.get("n", 0), (int, float)): sys.exit(f"REFUSED: {name} is not a hybrid this file knows")
    hooks, short = ws / ".claude" / "hooks", name[3:60]
    runner(ws)
    side = lambda x, got: json.dumps({"name": x.get("name", x["n"]), "hooks": got}, ensure_ascii=False)
    (hooks / f"hybrid_{short}.py").write_text(f'"""Made in GHM modular."""\nimport hybrid\n\nKIND = "{h["kind"]}"\nN = {h.get("n", 0)}\nA = {side(h["a"], a)}\nB = {side(h["b"], b)}\n\n'
        f'if __name__ == "__main__":\n    hybrid.main(KIND, N, A, B, "{short}")\n', encoding="utf-8")
    return [[e, "", f'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/hybrid_{short}.py"'] for e in dict.fromkeys(x[0] for x in a + b)]


def whole(m, ws, had):
    """A module in the project, parents first when it is a hybrid, whose parents can be hybrids too: (hooks, deny rules, what went wrong)."""
    h = m.get("hybrid")
    if not h: return place(m, ws, had)
    (a, deny_a, why), (b, deny_b, why_b) = whole(h["a"], ws, had), whole(h["b"], ws, had)
    if why or why_b: return [], [], why or why_b
    off = m.get("off") or []
    return [x for x in hybrid_file(m["n"], h, a, b, ws) if MOMENT.get(x[0]) not in off], [] if 2 in off else deny_a + deny_b, ""


def made_from(m):
    """The modules a rack entry is made of: itself, or everything a hybrid was mixed from."""
    return [x for side in "ab" for x in made_from(m["hybrid"][side])] if m.get("hybrid") else [m]


def cabled(rack, mods, ws):
    """Cables between modules: both ends run through hybrid.linked, so what the first did can change the second."""
    slug = lambda n: re.sub(r"\W+", "_", n)[:60]
    by, cables = {m["name"]: m for m in mods}, {}
    for m in rack["mods"]:
        for c in m.get("links") or []:
            if m["n"] in by and c["from"] in by:
                if c["kind"] not in CABLES or not isinstance(c.get("n", 0), (int, float)): sys.exit(f"REFUSED: a cable to {m['n']} is not one this file knows")
                cables.setdefault(m["n"], []).append([c["kind"], c.get("n", 0), slug(c["from"])]); cables.setdefault(c["from"], [])
    if cables: runner(ws)
    for n, pulls in cables.items():
        m = by[n]; side = json.dumps({"name": next(x.get("name", n) for x in rack["mods"] if x["n"] == n), "hooks": m["hooks"]}, ensure_ascii=False)
        (ws / f".claude/hooks/cable_{slug(n)}.py").write_text(f'"""Made in GHM modular: the cables of {n}."""\nimport hybrid\n\nX = {side}\nCABLES = {json.dumps(pulls)}\n\nif __name__ == "__main__":\n    hybrid.linked(X, "{slug(n)}", CABLES)\n', encoding="utf-8")
        m["hooks"] = [[e, "", f'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/cable_{slug(n)}.py"'] for e in dict.fromkeys(h[0] for h in m["hooks"])]


def stepped(rack, mods, ws):
    """Modules folded into a flowblock: their hooks and rules count only while the flow runner is on that block (hybrid.during)."""
    for r in rack["mods"]:
        m = next((x for x in mods if x["name"] == r["n"]), None)
        if not m or not r.get("steps"): continue
        if not all(isinstance(b, str) and re.fullmatch(r"[a-z][a-z0-9-]{2,29}", b) for b in r["steps"]): sys.exit(f"REFUSED: {r['n']} names a flowblock this file can't use")
        slug = re.sub(r"\W+", "_", r["n"])[:60]; runner(ws)
        side = json.dumps({"name": r.get("name", r["n"]), "hooks": m["hooks"]}, ensure_ascii=False)
        (ws / f".claude/hooks/during_{slug}.py").write_text(f'"""Made in GHM modular: {r["n"]}, only during {", ".join(r["steps"])}."""\nimport hybrid\n\nX = {side}\nBLOCKS = {json.dumps(r["steps"])}\nRULES = {json.dumps(m["deny"])}\n\nif __name__ == "__main__":\n    hybrid.during(X, "{slug}", BLOCKS, RULES)\n', encoding="utf-8")
        events = list(dict.fromkeys([h[0] for h in m["hooks"]] + ["PreToolUse"]))
        m["hooks"], m["deny"] = [[e, "", f'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/during_{slug}.py"'] for e in events], []


def bring_skill(name, ws):
    """Put one skill in the project: GithubMaster's own by its installer, others from the owner's skill library. Returns what went wrong, or ''."""
    if not re.fullmatch(r"[A-Za-z0-9][\w.-]*", name): return "not a skill's name"
    q = subprocess.run([sys.executable, "-B", str(LOADOUT / "skillsGHM.py"), "install", str(ws), name], capture_output=True, text=True)
    if q.returncode == 0: return ""
    repo, to = LOADOUT.parent, ws / ".claude/skills" / name
    for home in (os.environ.get("SKILL_LIBRARY"), repo / ".claude/skills", repo.parent / "brain/skill-library", "/home/user/brain/skill-library", "C:/brain/skill-library"):
        if home and (pathlib.Path(home) / name / "SKILL.md").is_file():
            if not to.exists(): shutil.copytree(pathlib.Path(home) / name, to, ignore=shutil.ignore_patterns("__pycache__", ".git"))
            return ""
    return "not in GithubMaster and no skill library found beside it. Set SKILL_LIBRARY to its folder. A skill of your Claude account needs no file"


def wire(rack, ws):
    """Every module of the rack in ws, with its dials, edits, hybrids and cables: (what each one runs, what went wrong)."""
    mods, notes, had = [], [], {}
    for m in rack["mods"]:
        name = m["n"]
        if m.get("skill"):
            why = bring_skill(name, ws); notes.append({"m": name, "note": "skill not installed: " + why if why else "skill installed"}); continue
        hooks, deny, why = whole(m, ws, had)
        if why: notes.append({"m": name, "note": "not installed: " + why[:200]}); continue
        mods.append({"name": name, "hooks": hooks, "deny": deny})
    cabled(rack, mods, ws); stepped(rack, mods, ws)
    return mods, notes


def build(rack, ws):
    rack, ws = json.loads(pathlib.Path(rack).read_text(encoding="utf-8")), pathlib.Path(ws).resolve()
    if not (ws / ".git").exists(): subprocess.run(["git", "init", "-q", "-b", "work", str(ws)], check=True)
    before = set(git(ws, "status", "--porcelain", "-uall").splitlines())
    mods, notes = wire(rack, ws)
    # the rack's own files stay out of the job's commits
    d, new = state_dir(ws), [l[3:] for l in git(ws, "status", "--porcelain", "-uall").splitlines() if l not in before]
    with open(d.parent / "info/exclude", "a", encoding="utf-8") as f: f.writelines("/" + p.strip('"') + "\n" for p in new)
    for p in new: subprocess.run(["git", "update-index", "--skip-worktree", p], cwd=ws, capture_output=True)
    (d / "state.json").write_text(json.dumps({"mods": mods, "notes": notes, "name": rack.get("name", ""), "job": rack.get("job", ""), "t": time.time()}), encoding="utf-8")
    for f in ("rows.jsonl", "transcript.jsonl"): (d / f).write_text("", encoding="utf-8")
    print(f"RACK ready: {len(mods)} modules wired in {ws}")
    for n in notes: print("RACK note:", n["m"], n["note"])


def rack_preset(rack, name, old, has_piece):
    """The rack as a preset: its pieces in rack order, on top of the old default's limits that still make sense."""
    options = {p.split()[0].rsplit("/", 1)[-1]: p for p in old["pieces"]}
    named = [x for m in rack["mods"] for x in made_from(m)]
    pieces = list(dict.fromkeys(options.get(m["n"], m["n"]) for m in named if not m.get("own") and not m.get("skill") and has_piece(m["n"])))
    names = {p.split()[0].rsplit("/", 1)[-1] for p in pieces}
    kept = {k: v for k, v in old.get("settings", {}).items()
            if not (k == "outputStyle" and "skills.skeleton" not in names) and not (k == "autoMemoryEnabled" and "keel.os" not in names)}
    gone = [p for p in options if p not in names]
    return {"name": name, "start_bytes": old.get("start_bytes", 3000),
            "for": "Built by hand in GHM modular (apps/modular): the owner picked these pieces and their order on the rack.",
            "pieces": pieces, "env": old.get("env", {}), "settings": kept,
            "workflow": [f"PRESET {name} (built in GHM modular)", "Find before you open; read line ranges. Batch independent calls."],
            "leaves_out": f"from the version before it ({old['name']}): " + (", ".join(gone) or "nothing"),
            "measured": "Not measured yet. Bench it: python workshop/bench/soupGHM.py proven " + name}


def read_rack(rack):
    """A rack file, or the rack itself in base64, so the page can hand it over as one line to paste."""
    if rack.endswith(".ghm.txt"): sys.exit(f"REFUSED: {rack} is the copy for the toy. Give the .json beside it, or paste the line the toy makes.")
    packed = len(rack) > 200 or not pathlib.Path(rack).is_file()
    return json.loads(base64.b64decode(rack) if packed else pathlib.Path(rack).read_text(encoding="utf-8"))


def make_default(rack, name, root=None):
    root = pathlib.Path(root or LOADOUT.parent); rack = read_rack(rack)
    home, switch = root / "loadout/presets", root / "loadout/presets/everywhereGHM.py"
    if not re.fullmatch(r"[a-z][a-z0-9-]{2,30}", name): sys.exit("REFUSED: a name is 3 to 31 small letters, digits and dashes")
    look = lambda: {p.relative_to(root).as_posix(): p.read_text(encoding="utf-8") for p in [switch, home / "use" / f"{name}.json", *(root / "loadout/kits/guide/toy" / f"toy.{name}").glob("*.*")] if p.is_file()}
    before_all = look(); text = switch.read_text(encoding="utf-8"); was = re.search(r'(?m)^DEFAULT = "([\w-]+)"$', text).group(1)
    old = json.loads(next(home.rglob(f"{was}.json")).read_text(encoding="utf-8"))
    if name != was and list(home.rglob(f"{name}.json")): sys.exit(f"REFUSED: a preset named {name} is there already")
    new = rack_preset(rack, name, old, installer)
    if not new["pieces"] and not any(m.get("own") or m["n"] and not m.get("hybrid") and not installer(m["n"]) and retired(m["n"]) for m in rack["mods"]): sys.exit("REFUSED: no module on this rack is a GithubMaster piece")
    part, notes, _ = own_part(rack)
    if any(part.values()):
        toy = root / "loadout/kits/guide/toy" / f"toy.{name}"; toy.mkdir(parents=True, exist_ok=True)
        (toy / "parts.json").write_text(json.dumps(part, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        (toy / "install.py").write_text(TOY.format(name=name, put=inspect.getsource(put)), encoding="utf-8")
        new["pieces"].append(f"toy.{name}")
    else: part = None
    (home / "use" / f"{name}.json").write_text(json.dumps(new, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    if name != was:                       # the same name again is a new version of today's default: only its preset changes
        before = re.search(rf'"{was}": \(([^)]*)\)', text)
        moved = f'"{was}", ' + (before.group(1).rstrip(", ") if before else "")
        text = text.replace(f'DEFAULT = "{was}"', f'DEFAULT = "{name}"', 1).replace("REPLACES = {", f'REPLACES = {{"{name}": ({moved.rstrip(", ")},),\n            ', 1).replace(",,)", ",)")
        text = text.replace("\n\n    python <GithubMaster>/loadout/presets/everywhereGHM.py on", f"\n{time.strftime('%Y-%m-%d')}, from GHM modular: {name} is the preset now; {was} folders and the ones it had replaced move.\n\n    python <GithubMaster>/loadout/presets/everywhereGHM.py on", 1)
        switch.write_text(text, encoding="utf-8")
    if (root / ".git").is_dir():
        now, old_undo = look(), json.loads(UNDO.read_text(encoding="utf-8")) if UNDO.is_file() else {}
        (root / ".git" / UNDO.name).write_text(json.dumps({**old_undo, **{p: {"was": old_undo.get(p, {"was": before_all.get(p)})["was"], "now": t} for p, t in now.items()}}), encoding="utf-8")
    print(f"DEFAULT {was} -> {name}: {len(new['pieces'])} pieces")
    for m in rack["mods"]:
        if m.get("skill"): print(f"BY HAND {m['n']}: a skill; a preset holds pieces only")
        elif not m.get("own") and not m.get("hybrid") and not installer(m["n"]) and not retired(m["n"]): print(f"BY HAND {m['n']}: not a piece in loadout/")
    for n in notes: print(f"LEFT OUT {n['m']}: {n['note']}")
    if part: print(f"YOURS: {len(part['files'])} files, {len(part['add'])} hooks added and {len(part['drop'])} dropped, as the piece toy.{name}. GithubMaster's own pieces stay as they were.")


TOY = '''"""toy.{name}: what the owner made in GHM modular on top of the preset {name}: turned dials, edited code, own modules, hybrids, cables.

Why: a preset names pieces, and a rack built in the toy (apps/modular) changes what those pieces do. parts.json beside this
file holds the changed files and the hooks they add and drop; the preset installs this piece last, so it lands on the
others. Written by apps/modular/rack.py default. Cost to a session: that of the hooks in parts.json. Measured: not measured.

    python -B install.py <repo>          adds; safe to run twice
    python -B install.py --selftest      proves it on a temp folder
"""
import json
import pathlib
import shlex
import sys

HERE = pathlib.Path(__file__).resolve().parent
PART = json.loads((HERE / "parts.json").read_text(encoding="utf-8"))


{put}

def install(repo):
    ws = pathlib.Path(repo).resolve()
    if not ws.is_dir(): raise SystemExit(f"REFUSED: no folder {{ws}}. Nothing was written.")
    put(PART, ws)


def selftest() -> int:
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        install(t); first = {{p: p.read_bytes() for p in pathlib.Path(t).rglob("*") if p.is_file()}}
        install(t); again = {{p: p.read_bytes() for p in pathlib.Path(t).rglob("*") if p.is_file()}}
        wired = first[pathlib.Path(t, ".claude", "settings.json")].decode("utf-8")
        ok = first == again and all(json.dumps(c)[1:-1] in wired for _, _, c in PART["add"]) and len(first) == len(PART["files"]) + 1
    print("toy.{name} OK" if ok else "toy.{name} FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]: sys.exit(selftest())
    if len(sys.argv) != 2: sys.exit("REFUSED: name the repo. Nothing was written.")
    install(sys.argv[1])
    print("toy.{name} installed")
'''


def own_part(rack):
    """What the player added to plain GithubMaster: files that differ, and the hooks and rules to add or drop. The rack is
    installed twice in empty projects, once plain and once as built, and compared."""
    names = [x["n"] for m in rack["mods"] for x in made_from(m) if not x.get("own") and installer(x["n"]) and not x.get("skill") and not (x.get("say") and any(a.startswith("/ghm/") for a in x["say"]["args"]))]
    old = [x["n"] for m in rack["mods"] for x in made_from(m) if not x.get("own") and not x.get("skill") and not installer(x["n"]) and retired(x["n"])]
    with tempfile.TemporaryDirectory() as t:
        plain, mine = pathlib.Path(t).resolve() / "plain", pathlib.Path(t).resolve() / "mine"
        for ws in (plain, mine): subprocess.run(["git", "init", "-q", str(ws)], check=True)
        mods, notes = wire({"mods": [m for m in rack["mods"] if not m.get("skill")]}, mine)
        for n in names: install(n, plain, set())
        hooks, deny = wired(plain)
        def read(ws):
            got = {}
            for p in (ws if old else ws / ".claude/hooks").rglob("*"):
                if not p.is_file() or {"__pycache__", ".git"} & set(p.parts) or p.name == "settings.json": continue
                try: got[p.relative_to(ws).as_posix()] = p.read_text(encoding="utf-8")
                except UnicodeDecodeError: pass              # a built program: the piece runs its Python without it
            return got
        was, now = read(plain), read(mine)
        want, rules = [h for m in mods for h in m["hooks"]], [d for m in mods for d in m["deny"]]
        # a piece that came along because another needs it stays as it is
        known = [h for n in names for h in _alone(n, t)[0]]
        return {"files": {p: x for p, x in now.items() if was.get(p) != x}, "add": [h for h in want if h not in hooks], "drop": [h for h in hooks if h in known and h not in want],
                **({"deny": need} if old and (need := [d for d in rules if d not in deny]) else {}), "undeny": [d for d in deny if d not in rules and d in [x for n in names for x in _alone(n, t)[1]]]}, notes, names


_seen = {}
def _alone(name, t):
    if name not in _seen:
        ws = pathlib.Path(t).resolve() / f"alone{len(_seen)}"; subprocess.run(["git", "init", "-q", str(ws)], check=True)
        need = place({"n": name}, ws); _seen[name] = need[0], need[1]
    return _seen[name]


def put(part, ws):
    """The player's own part on top of the installed pieces. Safe to run again. This file is also the toy piece's install.py."""
    for p, text in part["files"].items():
        f = (ws / p).resolve()
        if ws not in f.parents: sys.exit(f"REFUSED: {p} is outside the project")
        if f.exists() and not p.startswith(".claude/"): continue        # a file of the project's own stays the owner's
        f.parent.mkdir(parents=True, exist_ok=True); f.write_text(text, encoding="utf-8")
    path = ws / ".claude/settings.json"
    s = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    line = lambda k: " ".join([k.get("command", "")] + [shlex.quote(z) for z in k.get("args", [])])
    hooks = s.setdefault("hooks", {})
    for e, matcher, command in part["drop"] + part["add"]:
        for g in hooks.get(e, []):
            if g.get("matcher", "") == matcher: g["hooks"] = [k for k in g.get("hooks", []) if line(k) != command]
    for e, matcher, command in part["add"]: hooks.setdefault(e, []).append({**({"matcher": matcher} if matcher else {}), "hooks": [{"type": "command", "command": command}]})
    s["hooks"] = {e: [g for g in gs if g.get("hooks")] for e, gs in hooks.items()}; s["hooks"] = {e: gs for e, gs in s["hooks"].items() if gs}
    if part["undeny"]: s["permissions"]["deny"] = [d for d in s.get("permissions", {}).get("deny", []) if d not in part["undeny"]]
    if part.get("deny"): have = s.setdefault("permissions", {}).setdefault("deny", []); have += [d for d in part["deny"] if d not in have]
    path.parent.mkdir(parents=True, exist_ok=True); path.write_text(json.dumps(s, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def ghm(folder, name, _held={}):
    """One of GithubMaster's own programs, loaded once: what it knows is asked, never written down here a second time."""
    if name not in _held:
        sys.path[:0] = [p for p in (str(LOADOUT), str(folder)) if p not in sys.path]
        _held[name] = importlib.import_module(name)
    return _held[name]


def hook_id(event, matcher, command):
    """One hook however it is spelled: the switchboard's own rule for that."""
    return event, matcher if matcher != "*" else "", ghm(LOADOUT / "kits/limit/switchboard/switchboard.base", "switchboard").hook_key(command)


WHEN = ["at the start", "when you speak", "before Claude acts", "after Claude acts", "at the end"]
_fresh = {}         # what each piece puts in an empty project, asked once a run


def look(ws):
    """What a project runs, as modules: (modules, what a rack can't say). Each module holds the hooks it was read from in `rows`."""
    mirror, page = ghm(LOADOUT, "mirrorGHM"), ghm(HERE, "build_page")
    owned, where, slug = mirror.owners(), page.installers(), lambda n: re.sub(r"\W+", "_", n)[:60]
    rules, mods, notes, cables = settings(ws).get("permissions", {}).get("deny", []), {}, [], []
    text = lambda p: (ws / p).read_text(encoding="utf-8", errors="replace") if (ws / p).is_file() else None

    def made(command):
        """What rack.py itself wrote for a hybrid, a cable or a step: (its kind, its name, the values in the file)."""
        q = re.search(r"/\.claude/hooks/(hybrid|cable|during)_(\w+)\.py", command); t = q and text(f".claude/hooks/{q[1]}_{q[2]}.py")
        if not t or not t.startswith('"""Made in GHM modular'): return None
        return q[1], q[2], {x.targets[0].id: ast.literal_eval(x.value) for x in ast.parse(t).body if isinstance(x, ast.Assign)}

    def own(event, matcher, command):
        q = re.fullmatch(r'python -S -B "\$CLAUDE_PROJECT_DIR/\.claude/hooks/(\w+\.py)"', command); t = q and text(".claude/hooks/" + q[1])
        return {"f": q[1], "e": event, "on": matcher, "c": t} if t and event in MOMENT and len(t) <= 20000 else None      # the toy cuts longer ones

    def add(hooks, rows, also):
        """The module (or, for a hook nobody ships, the modules) these hooks are."""
        for e, matcher, command in hooks:
            if e == "gate" and not mirror.whose_hook(command, owned): continue            # the project's own checks, no module's
            if (x := made(command)) and x[0] != "hybrid":
                v = x[2]
                if x[0] == "during": add(v["X"]["hooks"], rows, {**also, "steps": v["BLOCKS"], "deny": v["RULES"]}); return
                before = set(mods); add(v["X"]["hooks"], rows, also); cables.extend((n, v["CABLES"]) for n in mods if n not in before); return
            if x:
                n, new = "hy." + x[1], {}
                if n not in mods:
                    new = mix(x)
                    if not new: notes.append((n, "a hybrid of something that is no module: it stays as it is")); continue
            elif n := mirror.whose_hook(command, owned): new = {"n": n}
            elif o := own(e, matcher, command):
                n = "mine." + re.sub(r"^mine_|\W", "", pathlib.PurePath(o["f"]).stem.lower())
                while n in mods and mods[n].get("own") != o: n += "_2"
                new = {"n": n, "own": o}
            else: notes.append((command[:90], f"runs at {e} and is no module: it stays as it is")); continue
            m = mods.setdefault(n, {**new, **also, "rows": [], "had": []})
            m["had"].append([e, matcher, command]); m["rows"] += [q for q in rows or [[e, matcher, command]] if q not in m["rows"]]

    def mix(x):
        a, b = side(x[2]["A"]), side(x[2]["B"])
        return a and b and {"n": "hy." + x[1], "hybrid": {"kind": x[2]["KIND"], "n": x[2]["N"], "a": a, "b": b}}

    def side(v):
        if v["hooks"] and (x := made(v["hooks"][0][2])): return x[0] == "hybrid" and mix(x)      # a parent can be a hybrid too
        piece = next((mirror.whose_hook(c, owned) for _, _, c in v["hooks"] if mirror.whose_hook(c, owned)), None)
        if piece: return {"n": piece, "had": v["hooks"]}
        o = own(*v["hooks"][0]) if v["hooks"] else None
        return o and {"n": "mine." + re.sub(r"^mine_|\W", "", pathlib.PurePath(o["f"]).stem.lower()), "own": o, "had": v["hooks"]}

    whole = {}      # a cable or a step has one file and a hook for each moment: read once, with all its hooks
    for e, matcher, command, _ in mirror.reads(ws): whole.setdefault(command if (made(command) or ("hybrid",))[0] != "hybrid" else (e, matcher, command), []).append([e, matcher, command])
    for rows in whole.values(): add(rows[:1], rows if len(rows) > 1 or made(rows[0][2]) else None, {})

    only_rules = [n for n, d in where.items() if n not in mods and rules and "deny" in (d / "install.py").read_text(encoding="utf-8-sig")]
    ask = [n for n in dict.fromkeys([x["n"] for m in mods.values() for x in made_from(m)] + only_rules) if n in where]
    with ThreadPoolExecutor(os.cpu_count() or 2) as pool: _fresh.update(zip(todo := [n for n in ask if n not in _fresh], pool.map(lambda n: page.install(n, where), todo)))
    fresh = {n: _fresh[n] for n in ask}
    said = {r for n in ask if n not in only_rules and fresh[n] for r in fresh[n]["deny"]}
    for n in sorted((n for n in only_rules if fresh[n] and fresh[n]["deny"] and not fresh[n]["h"]), key=lambda n: -len(fresh[n]["deny"])):
        if set(fresh[n]["deny"]) <= set(rules) and set(fresh[n]["deny"]) - said: mods[n] = {"n": n, "rows": [], "had": []}; said |= set(fresh[n]["deny"])
    for m in mods.values():
        for x in made_from(m): compare(m, x, fresh.get(x["n"]), rules, text, page, notes)
        m["deny"] = [d for x in made_from(m) if fresh.get(x["n"]) for d in fresh[x["n"]]["deny"]]
        if m.get("steps"): notes.append((m["n"], "works only during " + ", ".join(m["steps"]) + ": the toy's copy leaves that out"))
    known = {slug(n): n for n in mods}
    for n, pulls in cables:
        links = [{"from": known[f], "kind": k, "n": v} for k, v, f in pulls if f in known]
        if links: mods[n]["links"] = links
    if rest := [d for d in rules if d not in said and not any(d in m.get("deny", []) for m in mods.values())]: notes.append((f"{len(rest)} permission rules", "are the project's own: they stay as they are"))
    return list(mods.values()), notes


def compare(m, x, plain, rules, text, page, notes):
    """What one module does differently here from the day it is installed: moments unplugged, dials turned, code changed."""
    had = x.pop("had")
    if x.get("own"): return
    if not plain: notes.append((x["n"], "can't be installed on this machine, so it was not compared with GithubMaster's own")); return
    now, was = {MOMENT[e] for e, _, _ in had if e in MOMENT}, {MOMENT[e] for e, _, _ in plain["h"] if e in MOMENT}
    if plain["deny"] and (set(plain["deny"]) <= set(rules) or m.get("deny")): now, was = now | {2}, was | {2}
    elif plain["deny"]: was |= {2}
    if x is m and (off := sorted(was - now)): x["off"] = off
    lack = sorted({e for e, _, _ in plain["h"]} - {e for e, _, _ in had})
    if lack := [e for e in lack if MOMENT.get(e) in now]: notes.append((x["n"], f"does not run at {', '.join(lack)} here, as it would when installed: a rack can't show that"))
    dials = {(k[0], k[3]) for k in page.dials(plain)[1]}
    for path, t in plain["f"].items():
        mine = text(path)
        if not re.fullmatch(r"\.claude/hooks/\w+\.py", path) or path.endswith("/hookkit.py") or mine is None or mine == t: continue
        if not any(path in c for _, _, c in had): continue           # the hook runs GithubMaster's own file, not this copy
        turned, back = [], mine
        for name, at in sorted(dials):
            a, b = (re.search(DIAL.format(name), z) for z in (t, mine))
            if at != path or not a or not b or a[0] == b[0]: continue
            value = b[0][len(b[1]):]
            if re.fullmatch(r"\d[\d_]*(\.\d+)?", value): turned.append([name, float(value) if "." in value else int(value), path]); back = back.replace(b[0], a[0], 1)
        if turned and back == t: x["k"] = x.get("k", []) + turned
        elif len(mine) <= 200000: x.setdefault("src", {})[path] = mine
        else: notes.append((x["n"], f"{path} was changed and is too long for the toy"))


def plain_rack(m):
    """A module as `put` reads it, with nothing in it that says the same as leaving it out: two equal ones are the same module."""
    out = {k: v for k, v in m.items() if k in ("n", "own", "src", "k", "off", "links", "steps") and v}
    if m.get("hybrid"): out["hybrid"] = {**m["hybrid"], **{s: plain_rack(m["hybrid"][s]) for s in "ab"}}
    for k in ("k", "off"):
        if k in out: out[k] = sorted(out[k])
    if "links" in out: out["links"] = [{k: c.get(k) for k in ("from", "kind", "n")} for c in out["links"]]
    return out


def for_the_toy(name, mods, left=""):
    """The same rack as the page's own Share text (page/extras.js), which File > Open reads."""
    mine = {}
    def one(m):
        o = {k: m[k] for k in ("n", "off", "src") if m.get(k)}
        if m.get("k"): o["k"] = {c: v for c, v, _ in m["k"]}
        if m.get("own"): mine[m["n"]] = {"t": m["n"][5:].replace("_", " "), "m": MOMENT[m["own"]["e"]], **m["own"], "d": "The project's own hook."}
        if h := m.get("hybrid"): mine[m["n"]] = {"hy": 1, "kind": h["kind"], "t": m["n"][3:].replace("_", " "), "a": one(h["a"]), "b": one(h["b"])}; o["k"] = {"N": h["n"]}
        if m.get("links"): o["links"] = [{"from": c["from"], "kind": c["kind"], "k": {"N": c["n"]}} for c in m["links"]]
        return o
    rack = {"n": name[:40], "m": [one(m) for m in mods], "mine": mine, **({"left": left} if left else {})}
    return "GHM-MODULAR:" + base64.b64encode(json.dumps({"kind": "rack", "rack": rack}, ensure_ascii=False).encode("utf-8")).decode()


def get_rack(project, name=None):
    """A project's .claude/ as a rack, the way back from `put`. The project is only read."""
    ws = pathlib.Path(project).resolve()
    if not (ws / ".claude").is_dir(): sys.exit(f"REFUSED: {ws} has no .claude folder, so there is no rack to read")
    mods, notes = look(ws); to = pathlib.Path(name or ws.name)
    if not mods: sys.exit(f"REFUSED: nothing in {ws}/.claude is a module this file knows")
    mods = [plain_rack(m) for m in mods]
    hooks, more = sum("is no module" in why for _, why in notes), [n for n, _ in notes if n.endswith("permission rules")]
    left = " and ".join([*more, *([f"{hooks} hook{'s' * (hooks > 1)}"] if hooks else [])])
    for f, t in ((to.name + ".json", json.dumps({"name": to.name, "mods": mods}, indent=1, ensure_ascii=False) + "\n"), (to.name + ".ghm.txt", for_the_toy(to.name, mods, left))): (to.parent / f).write_text(t, encoding="utf-8")
    for m in mods:
        does = [*(f"{c} at {v}" for c, v, _ in m.get("k", [])), *(["its code is changed"] if m.get("src") else []), *(["unplugged " + ", ".join(WHEN[i] for i in m["off"])] if m.get("off") else []),
                *(f"cable from {c['from']}: {c['kind']}" for c in m.get("links", []))]
        print("MODULE", m["n"] + (": " + "; ".join(does) if does else ""))
    for n, why in notes: print("NOTE", n + ":", why)
    if len(mods) > 60: print(f"NOTE the toy opens 60 modules at most: the last {len(mods) - 60} are only in the .json")
    print(f"{len(mods)} modules. In the toy: File, Open, {to.with_name(to.name + '.ghm.txt')}. For `put`: {to.with_name(to.name + '.json')}")


def unwire_hooks(ws, rows, rules=()):
    """Takes hooks out of wherever the project lists them: settings.json, the switchboard's slots, the start list. Returns what it can't."""
    want, held = {hook_id(*r) for r in rows if r[0] != "gate"}, ws / ".claude"
    hit = lambda e, matcher, c: hook_id(e, matcher or "", c) in want
    if (held / "settings.json").is_file():
        s = settings(ws)
        for e, gs in s.get("hooks", {}).items():
            for g in gs: g["hooks"] = [h for h in g.get("hooks", []) if not hit(e, g.get("matcher"), " ".join([h.get("command", "")] + [shlex.quote(a) for a in h.get("args", [])]))]
        if "hooks" in s: s["hooks"] = {e: k for e, gs in s["hooks"].items() if (k := [g for g in gs if g["hooks"]])}
        if rules and s.get("permissions", {}).get("deny"): s["permissions"]["deny"] = [d for d in s["permissions"]["deny"] if d not in rules]
        (held / "settings.json").write_text(json.dumps(s, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if (held / "switchboard.json").is_file():
        b = json.loads((held / "switchboard.json").read_text(encoding="utf-8-sig"))
        b["slots"] = [x for x in b.get("slots", []) if x.get("mode") == "off" or not hit(x["event"], x.get("matcher"), x["command"])]
        (held / "switchboard.json").write_text(json.dumps(b, indent=2) + "\n", encoding="utf-8")
    if (held / "startpack.txt").is_file():
        def line(l):
            q = re.match(r"(?:@(\S+)\s+)?(?:first\s+)?(.*)", l.strip())
            return bool(q[2]) and not l.startswith("#") and hit("SessionStart", q[1], q[2])
        (held / "startpack.txt").write_text("".join(l for l in (held / "startpack.txt").read_text(encoding="utf-8").splitlines(True) if not line(l)), encoding="utf-8")
    return [r[2] for r in rows if r[0] == "gate"]


def only_the_new(rack, ws, out):
    """The part of the rack the project does not have yet, after taking out what the rack changes or `out` names."""
    here, _ = look(ws) if (ws / ".claude").is_dir() else ([], [])
    have, want = {m["n"]: m for m in here}, {m["n"]: m for m in rack["mods"]}
    if lost := [n for n in out if n not in have]: sys.exit(f"REFUSED: {', '.join(lost)} is not in {ws}. Nothing was changed.")
    if both := [n for n in out if n in want]: sys.exit(f"REFUSED: {', '.join(both)} is on the rack, so it can't also go out. Nothing was changed.")
    for n in [n for n in want if n in have and have[n].get("steps") and not want[n].get("steps")]:
        want[n]["steps"] = have[n]["steps"]; print("KEPT", n, "works only during " + ", ".join(want[n]["steps"]) + ", which the toy does not show")
    new = {n for n, m in want.items() if n not in have or plain_rack(have[n]) != plain_rack(m)}
    ends = lambda m: {c["from"] for c in m.get("links") or []}
    while more := {n for n, m in want.items() if n not in new and (ends(m) & new or any(n in ends(want[x]) for x in new))}: new |= more      # a cable has two ends
    parts = lambda m: {x["n"] for x in made_from(m)}
    on_rack = {p for m in rack["mods"] for p in parts(m)}
    swapped = [n for n, m in have.items() if n not in want and n not in out and (m.get("hybrid") or n in on_rack) and parts(m) <= on_rack]
    go = [have[n] for n in [*(n for n in new if n in have), *swapped, *out]]
    stay = {d for m in here if m not in go for d in m.get("deny", [])}
    kept = unwire_hooks(ws, [r for m in go for r in m["rows"]], {d for m in go for d in m.get("deny", [])} - stay) if go else []
    for n in out: print("OUT", n)
    for n in swapped: print("OUT", n, "(it is on this rack in another form)")
    for c in kept: print("NOT OUT a check before each commit, only the owner edits config/checks.txt:", c)
    same = [n for n in want if n not in new]
    if same: print(f"SAME {len(same)} modules are there already as on the rack, untouched")
    if left := [n for n in have if n not in want and n not in out and n not in swapped]: print("STILL IN, not on this rack: " + ", ".join(left) + "\n  To take any of these out, run this again with --out and their names, with commas between.")
    return {**rack, "mods": [m for m in rack["mods"] if m["n"] in new]}


def put_rack(given, project, out=()):
    """The whole rack in one project: its pieces by their own installers, then what the player made of them."""
    full, ws = read_rack(given), pathlib.Path(project).resolve()
    if not (ws / ".git").exists(): sys.exit(f"REFUSED: {ws} is not a git project")
    before = texts_in(ws); rack = only_the_new(full, ws, out)
    part, notes, names = own_part(rack)
    for n in names:
        why = install(n, ws, set())
        if why: notes.append({"m": n, "note": "not installed: " + why[:200]}) if not any(x["m"] == n for x in notes) else None
        else: print("IN", n)
    if (ws / ".claude/switchboard.json").is_file(): unwire_hooks(ws, part["drop"])      # there an installer's hook is a slot, which `put` does not read
    if rack["mods"]: put(part, ws)
    for m in rack["mods"]:
        if m.get("own") or m.get("hybrid"): print("IN", m["n"], "(yours)")
        elif not m.get("skill") and not installer(m["n"]) and not any(x["m"] == m["n"] for x in notes): print("IN", m["n"], "(retired, from GithubMaster's history)")
        if m.get("steps"): print("FOLDED", m["n"], "works during:", ", ".join(m["steps"]))
        for c in m.get("links") or []: print(f"CABLE {c['from']} -> {m['n']}: {c['kind']}")
        if m.get("skill"):
            why = bring_skill(m["n"], ws); print("NOT IN" if why else "IN", m["n"], f"(a skill: {why})" if why else "(a skill)")
    for n in notes: print("NOT IN", n["m"] + ":", n["note"])
    note = ws / ".git" / "ghm-modular-put.json"
    if (ws / ".git").is_dir():
        old, now = json.loads(note.read_text(encoding="utf-8")) if note.is_file() else {}, texts_in(ws)
        kept = {p: {"was": old[p]["was"] if p in old and old[p]["now"] == before.get(p) else before.get(p), "now": t} for p, t in now.items() if t is not None and (p in old or before.get(p, "") != t or p not in before)}
        note.write_text(json.dumps(kept), encoding="utf-8")
    now, asked = {m["n"]: plain_rack(m) for m in look(ws)[0]}, [m for m in full["mods"] if not m.get("skill") and not m.get("say") and not any(x["m"] == m["n"] for x in notes)] if (ws / ".claude").is_dir() else []
    for m in (dumb := [m for m in asked if m.get("off") and m["n"] not in now]): print("SILENT", m["n"] + ": every cable it has is unplugged, so nothing of it runs")
    asked = [m for m in asked if m not in dumb]; off = [m["n"] for m in asked if now.get(m["n"]) != plain_rack(m)]
    print(f"READ BACK {len(asked) - len(off)} of {len(asked)} modules are as on the rack" + (". Not the same: " + ", ".join(off) if off else ""))
    print(f"The rack is in {ws}. It counts from the next Claude session there. To take it back out: python {pathlib.Path(__file__).as_posix()} unput {shlex.quote(ws.as_posix())}")


def texts_in(ws):
    """Every text file of a project but git's own, so a change can be taken back exactly."""
    out = {}
    for d, ds, fs in os.walk(ws):
        ds[:] = [x for x in ds if x not in (".git", "node_modules", ".venv", "__pycache__")]
        for f in fs:
            p = pathlib.Path(d, f)
            try: out[p.relative_to(ws).as_posix()] = p.read_bytes().decode("utf-8") if p.stat().st_size < 2_000_000 else None
            except (OSError, UnicodeDecodeError): out[p.relative_to(ws).as_posix()] = None
    return out


def unput(project):
    """Takes back what `put` did in a project, and nothing else: work of the owner's own stays as it is."""
    ws = pathlib.Path(project).resolve(); note = ws / ".git" / "ghm-modular-put.json"
    if not note.is_file(): sys.exit(f"Nothing to take back: no rack was put in {ws}.")
    kept = json.loads(note.read_text(encoding="utf-8")); now = texts_in(ws)
    changed = [p for p, x in kept.items() if p in now and now[p] != x["now"]]
    if changed: sys.exit("REFUSED: you changed " + ", ".join(changed) + " after that. Nothing was taken back.")
    for p, x in kept.items():
        if x["was"] is None: (ws / p).unlink(missing_ok=True)
        else: (ws / p).write_bytes(x["was"].encode("utf-8"))
    for d in sorted({q for p, x in kept.items() if x["was"] is None for q in pathlib.PurePosixPath(p).parents if str(q) != "."}, key=lambda q: -len(q.parts)):
        if (ws / d).is_dir() and not any((ws / d).iterdir()): (ws / d).rmdir()
    note.unlink(); print(f"The rack is out of {ws}. {len(kept)} files are as they were before it.")


def put_stack(given):
    """A stackable or a domain from the toy as GithubMaster's own kind of file: loadout/stacks/<name>.txt."""
    x = read_rack(given); name = x.get("n", "")
    if not re.fullmatch(r"[a-z][a-z0-9-]{2,29}", name): sys.exit("REFUSED: the name is 3 to 30 small letters, digits and dashes")
    path, lines, left = LOADOUT / "stacks" / f"{name}.txt", [], []
    for n in x.get("mods", []):
        at = installer(n) if re.fullmatch(r"[\w.+-]+", str(n)) else None
        lines.append(at.parent.relative_to(LOADOUT).as_posix()) if at else left.append(str(n))
    if not lines: sys.exit("REFUSED: none of these is a GithubMaster piece")
    text = f"# {' '.join(str(x.get('d') or name).split())[:200]}\n# Made in GHM modular.\n" + "\n".join(lines) + "\n"
    if path.exists() and "# Made in GHM modular." not in path.read_text(encoding="utf-8"): sys.exit(f"REFUSED: GithubMaster has a stack named {name} already. Nothing was changed.")
    path.write_text(text, encoding="utf-8"); print(f"wrote {path}: {len(lines)} pieces")
    for n in left: print("LEFT OUT", n + ": not a piece in loadout/")


UNDO = HERE.parent.parent / ".git" / "ghm-modular-undo.json"


def undo():
    """Takes back what the last `default` changed in this clone, and nothing else."""
    if not UNDO.is_file(): sys.exit("Nothing to undo: no default was written here.")
    root = LOADOUT.parent; kept = json.loads(UNDO.read_text(encoding="utf-8"))
    changed = [p for p, x in kept.items() if (root / p).is_file() and (root / p).read_text(encoding="utf-8") != x["now"]]
    if changed: sys.exit("REFUSED: you changed " + ", ".join(changed) + " after that. Nothing was undone.")
    for p, x in kept.items():
        if x["was"] is None: (root / p).unlink(missing_ok=True)
        else: (root / p).write_text(x["was"], encoding="utf-8")
        print("back" if x["was"] is not None else "gone", p)
    for d in {(root / p).parent for p, x in kept.items() if x["was"] is None}:
        if d.name.startswith("toy.") and d.is_dir() and not [q for q in d.iterdir() if q.name != "__pycache__"]: import shutil; shutil.rmtree(d)
    UNDO.unlink(); print("GithubMaster's default is as it was before.")


def put_flow(given, project):
    """The flow as GHM's own files in PROJECT/.claude/flow, then flow.py's word on it. Files of the same name are kept as they were."""
    f, repo = read_rack(given), pathlib.Path(project).resolve()
    if not repo.is_dir(): sys.exit(f"REFUSED: no folder {repo}")
    if not re.fullmatch(r"[a-z][a-z0-9-]{2,29}", f.get("n", "")): sys.exit("REFUSED: the flow needs a name of 3 to 30 small letters, digits and dashes")
    spec = importlib.util.spec_from_file_location("ghm_flow", LOADOUT / "skills/flow/flow-blocks/flow.py"); F = importlib.util.module_from_spec(spec); spec.loader.exec_module(F)
    here = repo / ".claude" / "flow"
    with tempfile.TemporaryDirectory() as t:
        engine.flow_write(F, t, f); bad, made = F.faults(pathlib.Path(t), f["n"]), pathlib.Path(t, ".claude", "flow")
        if bad: sys.exit("REFUSED: the flow does not pass GHM's check:\n" + "\n".join(bad))
        new = {p.relative_to(made): p.read_text(encoding="utf-8") for p in made.rglob("*.*")}
        clash = [str(p) for p, text in new.items() if (here / p).exists() and (here / p).read_text(encoding="utf-8") != text]
        if clash: sys.exit(f"REFUSED: {here} already has a different {', '.join(clash)}. Name the flow something else, or move those files away. Nothing was changed.")
        for p, text in new.items(): (here / p).parent.mkdir(parents=True, exist_ok=True); (here / p).write_text(text, encoding="utf-8"); print("wrote", here / p)
    print(f"GHM's check: ok. In {repo}, tell Claude: run the flow {f['n']} with python {(LOADOUT / 'skills/flow/flow-blocks/flow.py').as_posix()} run {f['n']}")


class Rack:
    def __init__(self):
        self.ws = git(".", "rev-parse", "--show-toplevel").strip() or os.getcwd()
        self.d = state_dir(self.ws); self.mods = json.loads((self.d / "state.json").read_text(encoding="utf-8"))["mods"]
        self.tr = self.d / "transcript.jsonl"
        engine.WS, engine.TR = self.ws, str(self.tr)
        engine.turn[0] = sum(1 for _ in open(self.tr, encoding="utf-8"))

    def fire(self, event, extra):
        ev = {"session_id": engine.SID, "transcript_path": str(self.tr), "cwd": self.ws, "hook_event_name": event, "permission_mode": "default", **extra}
        rows, stop, land, kept = [], None, dict(ev), {}   # side by side, as Claude Code runs them: each sees ev, `land` is what comes out
        env = {**os.environ, "CLAUDE_PROJECT_DIR": self.ws, "CLAUDE_CODE_SESSION_ID": engine.SID}
        for m in self.mods:
            rule = event == "PreToolUse" and engine.rule_hit(m["deny"], extra["tool_name"], extra["tool_input"])
            if rule: rows.append({"m": m["name"], "e": event, "v": "refuse", "text": "Permission rule: " + rule, "ms": 0})
            for e, matcher, command in m["hooks"]:
                if e != event or not engine.hits(matcher, extra.get("tool_name") or extra.get("source") or ""): continue
                t = time.perf_counter()
                try: q = subprocess.run(command, shell=True, input=json.dumps(ev), capture_output=True, text=True, cwd=self.ws, env=env, timeout=60)
                except subprocess.TimeoutExpired: rows.append({"m": m["name"], "e": e, "v": "crash", "text": "took over a minute", "ms": 60000}); continue
                r = engine.read(q.returncode, q.stdout, q.stderr, event)
                r.update(m=m["name"], e=event, ms=round((time.perf_counter() - t) * 1000, 1))
                if r["v"] == "swap":
                    was = engine.size(ev["tool_response"])
                    land["tool_response"] = r["new"] if isinstance(r["new"], dict) else {**ev["tool_response"], "stdout": str(r["new"])}
                    r["from"], r["to"] = was, engine.size(land["tool_response"])
                if r["v"] == "rewrite": land["tool_input"] = {**ev["tool_input"], **r["new"]}
                if r["v"] in ("swap", "rewrite"):
                    if r["v"] in kept: kept[r["v"]].update(v="lost", by=m["name"])
                    kept[r["v"]] = r
                rows.append(r)
        for r in rows:
            if r["v"] in ("refuse", "ask") and stop != "refuse": stop = r["v"]
            if r["v"] not in ("quiet", "swap", "lost"): print(f"RACK {r['m']} [{r['v']}]: {r['text'].strip()[:1500]}")
        return rows, stop, land

    def log(self, step, rows):
        rows = [{k: (v[:600] if isinstance(v, str) else v) for k, v in r.items() if k != "new"} for r in rows]
        with open(self.d / "rows.jsonl", "a", encoding="utf-8") as f: f.write(json.dumps({"s": step, "rows": rows}) + "\n")

    def tool(self, kind, tool, given, work):
        tid = f"toolu_{engine.turn[0]:04d}"
        text = given.get("command") or os.path.relpath(given["file_path"], self.ws)
        step = {"k": kind, "text": text[:300]} if kind == "command" else {"k": kind, "path": text[:200], "text": given.get("content", "")[:200]}
        rows, stop, ev = self.fire("PreToolUse", {"tool_name": tool, "tool_input": given, "tool_use_id": tid})
        engine.say("assistant", [{"type": "tool_use", "id": tid, "name": tool, "input": given}])
        if stop:
            engine.say("user", [{"type": "tool_result", "tool_use_id": tid, "is_error": True, "content": next(r["text"] for r in rows if r["v"] == stop)}])
            self.log(step, rows); print("RACK stopped it. It did not happen." if stop == "refuse" else "RACK wants a person's yes. It did not happen.")
            sys.exit(2 if stop == "refuse" else 3)
        resp, shown, failed = work(ev["tool_input"])
        base = {"tool_name": tool, "tool_input": ev["tool_input"], "tool_use_id": tid}
        if failed: more, _, _ = self.fire("PostToolUseFailure", {**base, "error": shown[-4000:], "is_interrupt": False})
        else:
            more, _, ev = self.fire("PostToolUse", {**base, "tool_response": resp})
            if any(r["v"] == "swap" for r in more): shown = ev["tool_response"].get("stdout", "") if isinstance(ev["tool_response"], dict) else str(ev["tool_response"])
        engine.say("user", [{"type": "tool_result", "tool_use_id": tid, **({"is_error": True} if failed else {}), "content": shown[:4000]}])
        self.log({**step, "out": shown[:300], **({"fail": 1} if failed else {})}, rows + more)
        print(shown if len(shown) <= SHOW else shown[:SHOW] + f"\n... {len(shown) - SHOW} more letters")
        sys.exit(1 if failed else 0)


def problems():
    """The command line refuses what it cannot run, in one line, and writes nothing."""
    bad = []
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["git", "init", "-q", t], check=True)
        for words in (["bogus"], ["start"], ["do", "true"], ["receipt"], ["build"], ["save"]):
            q = subprocess.run([sys.executable, "-B", __file__, *words], cwd=t, capture_output=True, text=True, timeout=60)
            if not q.returncode or not q.stderr.startswith("REFUSED") or "Traceback" in q.stderr:
                bad.append(f"rack.py {' '.join(words)}: exit {q.returncode}: {q.stderr.strip()[-80:]}")
        if (pathlib.Path(t) / ".git" / "ghm-rack").exists():
            bad.append("a refused call left .git/ghm-rack behind")
    return bad


NEEDS = {"build": 2, "default": 2, "get": 0, "put": 1, "stack": 1, "unput": 0, "undo": 0, "flow": 1,
         "start": 0, "ask": 1, "done": 1, "do": 1, "save": 1, "see": 1, "receipt": 0}
IN_RACK = ("start", "ask", "done", "do", "save", "see", "receipt")     # these run inside a workspace that has a rack


def main(a):
    if a[:1] == ["--selftest"]:
        bad = problems()
        print("\n".join(bad + ["RACK FAILED" if bad else "RACK OK"])); sys.exit(1 if bad else 0)
    if len(a) < 1 or a[0] in ("-h", "--help"): print(__doc__); return
    if a[0] not in NEEDS or len(a) - 1 < NEEDS[a[0]]:
        sys.exit(f"REFUSED: {'no command ' + repr(a[0]) if a[0] not in NEEDS else a[0] + ' needs more words'}. rack.py --help lists them. Nothing was written.")
    if a[0] in IN_RACK:
        at = subprocess.run(["git", "rev-parse", "--absolute-git-dir"], capture_output=True, text=True)
        if at.returncode or not (pathlib.Path(at.stdout.strip()) / "ghm-rack" / "state.json").is_file():
            sys.exit("REFUSED: no rack in this folder: `rack.py build RACK.json .` makes one. Nothing was written.")
    if a[0] == "build": return build(a[1], a[2])
    if a[0] == "default": return make_default(a[1], a[2])
    if a[0] == "get": return get_rack(a[1] if len(a) > 1 else ".", a[2] if len(a) > 2 else None)
    if a[0] == "put":
        out = [n for n in a[a.index("--out") + 1].split(",") if n] if "--out" in a[:-1] else []
        rest = a[:a.index("--out")] + a[a.index("--out") + 2:] if "--out" in a else a
        return put_rack(rest[1], rest[2] if len(rest) > 2 else ".", out)
    if a[0] == "stack": return put_stack(a[1])
    if a[0] == "unput": return unput(a[1] if len(a) > 1 else ".")
    if a[0] == "undo": return undo()
    if a[0] == "flow": return put_flow(a[1], a[2] if len(a) > 2 else ".")
    r, what = Rack(), a[1] if len(a) > 1 else ""
    if a[0] == "start": r.log({"k": "start"}, r.fire("SessionStart", {"source": "startup"})[0])
    elif a[0] == "ask": rows = r.fire("UserPromptSubmit", {"prompt": what})[0]; engine.say("user", what); r.log({"k": "prompt", "text": what[:300]}, rows)
    elif a[0] == "done":
        engine.say("assistant", [{"type": "text", "text": what}])
        again = any(json.loads(l)["s"]["k"] == "reply" for l in open(r.d / "rows.jsonl", encoding="utf-8"))
        rows = r.fire("Stop", {"stop_hook_active": again, "last_assistant_message": what})[0]; r.log({"k": "reply", "text": what[:300]}, rows)
        if any(x["v"] in ("back", "refuse") for x in rows): print("RACK sent you back. Do what it says, then run done again."); sys.exit(2)
    elif a[0] == "do":
        def work(given):
            q = subprocess.run(given["command"], shell=True, cwd=r.ws, capture_output=True, text=True, errors="replace", executable="/bin/bash")
            out = q.stdout + (q.stderr and ("\n" if q.stdout else "") + q.stderr)
            return {"stdout": q.stdout, "stderr": q.stderr, "interrupted": False, "isImage": False}, (f"Exit code {q.returncode}\n" if q.returncode else "") + out, q.returncode != 0
        r.tool("command", "Bash", {"command": what, "description": ""}, work)
    elif a[0] == "save":
        path, text = os.path.join(r.ws, what), sys.stdin.read()
        def work(given):
            os.makedirs(os.path.dirname(given["file_path"]), exist_ok=True); pathlib.Path(given["file_path"]).write_text(given["content"], encoding="utf-8")
            return {"type": "create", "filePath": given["file_path"], "content": given["content"]}, "Saved " + what, False
        r.tool("write", "Write", {"file_path": path, "content": text}, work)
    elif a[0] == "see":
        def work(given):
            try: t = pathlib.Path(given["file_path"]).read_text(encoding="utf-8", errors="replace")
            except OSError as e: return {}, str(e), True
            n = t.count("\n") + 1
            return {"type": "text", "file": {"filePath": given["file_path"], "content": t, "numLines": n, "startLine": 1, "totalLines": n}}, t, False
        r.tool("read", "Read", {"file_path": os.path.join(r.ws, what)}, work)
    elif a[0] == "receipt":
        s = json.loads((r.d / "state.json").read_text(encoding="utf-8")); steps = [json.loads(l) for l in open(r.d / "rows.jsonl", encoding="utf-8")]
        print(json.dumps({"job": s["job"][:300], "at": int(time.time()), "wired": [m["name"] for m in s["mods"]], "notes": s["notes"][:20], "steps": steps[-60:]}))
    else: print(__doc__); sys.exit(1)


if __name__ == "__main__": main(sys.argv[1:])
