"""skill-shelf - hide the skills nobody is using from Claude's listing, without moving a single folder (2026-10-28).

Claude Code lists every skill's name (or name and description) at the start of each session. With 1,266 skills that
is about 10,000 tokens. skillOverrides "user-invocable-only" takes a skill out of Claude's listing but keeps it in the
/ menu, so Max can still type /name (code.claude.com/docs/en/skills.md). Folders stay where they are, so every path
another skill or hook opens keeps working, the GitHub mirror stays complete, and the Maestro and the whisper hook
(which read SKILL.md from disk) still see every skill.

Where it writes: the PC-only <project>/.claude/settings.local.json (it wins over the project file, so cloud sessions,
which read only the committed project file, are unchanged) and the user ~/.claude/settings.json (for sessions outside
a project). It only ever writes "user-invocable-only" or removes what it wrote. An entry someone else set ("off", or a
/skills menu choice) is never changed unless --force is given. Every write is atomic, with a backup in the state folder.

    python shelf.py status                 counts: listed, hidden, kept
    python shelf.py plan  [--days 14]      what `apply` would do, with the reason each kept skill stays listed
    python shelf.py apply [--days 14]      hide every skill not kept; list again any kept skill the shelf hid
    python shelf.py hide NAME...           take skills out of Claude's listing
    python shelf.py show NAME... [--force] put them back (Claude can then start them with the Skill tool)
    python shelf.py show-all               undo everything the shelf did
    python shelf.py find WORDS...          search every skill, hidden or not, by name and description
    python shelf.py list [--hidden|--shown] [--json]
    python shelf.py --selftest

Kept (never hidden by apply): keep.txt beside this file; skill-maestro's listing_core.txt; skills named in the rule
files (CLAUDE.md files, plans/RULES_CARD.md) and in settings hooks; skills started with the Skill tool in the last
--days days of transcripts; and the companions the kept skills' SKILL.md files and scripts name.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOME = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
PROJECTS = [Path(p) for p in os.environ.get("SKILL_SHELF_PROJECTS", "C:/Autotrade").split(";") if p]
STATE = HOME / "skill-shelf-state"            # outside the skill folder, so it is never mirrored to GitHub
OWNED = STATE / "shelved.json"                # the names this tool hid; it only ever unhides these
HIDE = "user-invocable-only"
KEEP_FILE = HERE / "keep.txt"
CORE_FILE = HERE.parent / "skill-maestro" / "listing_core.txt"
NAME_RE = re.compile(r"(?<![\w/.-])/?([a-z0-9]+(?:-[a-z0-9]+)+)(?![\w-])")


# ---------- reading ----------

def _read(f: Path) -> dict:
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}


def roots() -> list[Path]:
    return [HOME] + [p / ".claude" for p in PROJECTS if (p / ".claude").is_dir()]


def skills() -> dict[str, Path]:
    """name -> SKILL.md, from every root (the user copy wins when both have one)."""
    out: dict[str, Path] = {}
    for r in reversed(roots()):
        sk = r / "skills"
        if sk.is_dir():
            for d in sk.iterdir():
                if d.is_dir() and d.name != "synced" and (d / "SKILL.md").is_file():
                    out[d.name] = d / "SKILL.md"
    return out


def description(md: Path) -> str:
    try:
        head = md.read_text(encoding="utf-8", errors="replace")[:4000]
    except OSError:
        return ""
    m = re.search(r"^description:\s*(.+?)(?=^\w[\w-]*:|^---)", head, re.M | re.S)
    return " ".join(m.group(1).split()).strip("'\"") if m else ""


def names_file(f: Path) -> set[str]:
    if not f.is_file():
        return set()
    return {ln.split("#")[0].strip() for ln in f.read_text(encoding="utf-8").splitlines()} - {""}


def mentioned(text: str, known: set[str]) -> set[str]:
    return {m for m in NAME_RE.findall(text) if m in known}


def recent_uses(days: int, known: set[str]) -> set[str]:
    """Skills started with the Skill tool in session transcripts changed in the last `days` days."""
    return set(uses(days, known))


def uses(days: int, known: set[str]) -> dict[str, int]:
    """How many times each skill was started with the Skill tool in transcripts changed in the last `days` days."""
    cut, out = time.time() - days * 86400, {}
    pat = re.compile(r'"name":\s*"Skill",\s*"input":\s*\{\s*"skill":\s*"([^"]+)"')
    pd = HOME / "projects"
    if not pd.is_dir():
        return out
    # Per-transcript counts keyed by (mtime, size): only new or grown files are read again.
    cache_f = STATE / "uses_cache.json"
    try:
        cache = json.loads(cache_f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    fresh = {}
    for f in pd.rglob("*.jsonl"):
        try:
            st = f.stat()
            if st.st_mtime < cut:
                continue
            key, stamp = str(f), [st.st_mtime, st.st_size]
            hit = cache.get(key)
            if hit and hit[0] == stamp:
                counts = hit[1]
            else:
                counts = {}
                with f.open(encoding="utf-8", errors="replace") as h:
                    for line in h:
                        if '"Skill"' in line:
                            for n in pat.findall(line):
                                counts[n] = counts.get(n, 0) + 1
            fresh[key] = [stamp, counts]
            for n, k in counts.items():
                if n in known:
                    out[n] = out.get(n, 0) + k
        except OSError:
            continue
    if fresh != cache:
        try:
            STATE.mkdir(parents=True, exist_ok=True)
            tmp = cache_f.with_suffix(".tmp")
            tmp.write_text(json.dumps(fresh), encoding="utf-8")
            os.replace(tmp, cache_f)
        except OSError:
            pass
    return out


def keep_set(days: int = 14) -> dict[str, str]:
    """name -> why it stays listed."""
    lib = skills()
    known = set(lib)
    why: dict[str, str] = {}

    def add(ns, reason):
        for n in ns:
            if n in known and n not in why:
                why[n] = reason

    add(names_file(KEEP_FILE), "keep.txt")
    add(names_file(CORE_FILE), "listing_core.txt")
    rule_files = [HOME / "CLAUDE.md"] + [p / "CLAUDE.md" for p in PROJECTS] + [p / "plans" / "RULES_CARD.md" for p in PROJECTS]
    rule_files += [d / "CLAUDE.md" for p in PROJECTS if p.is_dir() for d in p.iterdir() if d.is_dir()]
    for f in rule_files:
        if f.is_file():
            add(mentioned(f.read_text(encoding="utf-8", errors="replace"), known), f"named in {f.name}")
    for r in roots():
        for f in (r / "settings.json", r / "settings.local.json"):
            if f.is_file():
                add({m for m in re.findall(r"skills/([a-z0-9-]+)", f.read_text(encoding="utf-8")) if m in known},
                    f"a hook in {f.parent.name}/{f.name}")
    add(recent_uses(days, known), f"used in the last {days} days")
    seeds = list(why)                         # companions: one level out from every kept skill
    for n in seeds:
        d = lib[n].parent
        texts = [lib[n].read_text(encoding="utf-8", errors="replace")]
        texts += [p.read_text(encoding="utf-8", errors="replace") for p in d.glob("*.py") if "test" not in p.name]
        add(mentioned("\n".join(texts), known) - {n}, f"companion of {n}")
    return why


def overrides(f: Path) -> dict:
    return dict(_read(f).get("skillOverrides") or {})


def targets() -> list[Path]:
    """The files the shelf writes: each project's local file, then the user file."""
    return [p / ".claude" / "settings.local.json" for p in PROJECTS if (p / ".claude").is_dir()] + [HOME / "settings.json"]


def owned() -> set[str]:
    return set(json.loads(OWNED.read_text(encoding="utf-8"))) if OWNED.is_file() else set()


def hidden_now() -> set[str]:
    """Skills Claude cannot see in the session that matters most (the first target wins, as local wins)."""
    eff: dict[str, str] = {}
    for f in reversed(targets()):
        eff.update(overrides(f))
    for p in PROJECTS:                         # the committed project file sits between user and local
        proj = overrides(p / ".claude" / "settings.json")
        loc = overrides(p / ".claude" / "settings.local.json")
        eff.update({k: v for k, v in proj.items() if k not in loc})
    return {k for k, v in eff.items() if v in (HIDE, "off")}


# ---------- writing ----------

def _write(f: Path, data: dict) -> None:
    """Atomic: temp file in the same folder, then os.replace; the old file is backed up first."""
    (STATE / "backups").mkdir(parents=True, exist_ok=True)
    if f.is_file():
        tag = f"{f.parent.parent.name}_{f.name}".replace(":", "")
        shutil.copy2(f, STATE / "backups" / f"{tag}.{time.strftime('%Y%m%d-%H%M%S')}.bak")
    fd, tmp = tempfile.mkstemp(dir=f.parent, prefix=".settings.", suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as h:
        json.dump(data, h, indent=2, ensure_ascii=False)
        h.write("\n")
    os.replace(tmp, f)


def change(hide: set[str], show: set[str], force: bool = False) -> list[str]:
    """Hide and show names in every target file. Returns what it refused."""
    mine, refused = owned(), []
    core = names_file(CORE_FILE)
    did, theirs = set(), set()                 # hidden by this call; hidden before by someone else
    for f in targets():
        data = _read(f)                        # read right before writing: Claude Code writes these files too
        cur = dict(data.get("skillOverrides") or {})
        new = dict(cur)
        is_user = f == HOME / "settings.json"
        for n in hide:
            if cur.get(n) == "off" and not force:
                continue                       # someone switched it off; stricter than hiding
            if cur.get(n) == HIDE and n not in mine:
                theirs.add(n)                  # the owner's own choice stays the owner's to undo
            new[n] = HIDE
            did.add(n)
        for n in show:
            if cur.get(n) != HIDE:
                continue
            if n not in mine and not force:
                refused.append(f"{n} in {f} (not hidden by the shelf; --force to change it)")
                continue
            if is_user and n not in core:
                new[n] = "name-only"           # what listing.py keeps in the user file
            else:
                new.pop(n)
        if new != cur:
            data["skillOverrides"] = new
            _write(f, data)
    mine = (mine | did - theirs) - {n for n in show if not any(r.startswith(f"{n} in ") for r in refused)}
    STATE.mkdir(parents=True, exist_ok=True)
    OWNED.write_text(json.dumps(sorted(mine), indent=0), encoding="utf-8")
    return sorted(set(refused))


# ---------- commands ----------

def cmd_plan(days: int, go: bool) -> int:
    lib, why = skills(), keep_set(days)
    hid = hidden_now()
    to_hide = {n for n in lib if n not in why and n not in hid}
    to_show = {n for n in why if n in hid and n in owned()}
    reasons: dict[str, list[str]] = {}
    for n, r in why.items():
        reasons.setdefault(r.split(" of ")[0] if r.startswith("companion") else r, []).append(n)
    print(f"{len(lib)} skills on disk; {len(why)} kept listed, {len(hid)} hidden now, "
          f"{len(to_hide)} to hide, {len(to_show)} to list again")
    for r, ns in sorted(reasons.items()):
        print(f"  KEEP {r} ({len(ns)}): {', '.join(sorted(ns))[:400]}")
    if not go:
        print("dry run: `apply` does it")
        return 0
    refused = change(to_hide, to_show)
    for r in refused:
        print(f"  REFUSED {r}")
    print(f"APPLIED: hid {len(to_hide)}, listed again {len(to_show)}. Undo: shelf.py show-all")
    return 0


def cmd_find(words: list[str]) -> int:
    lib, hid = skills(), hidden_now()
    off = {n for f in targets() for n, v in overrides(f).items() if v == "off"}
    shelf = {n: md for n, md in library().items() if n not in lib}   # skill-library/ skills are not installed; find them too
    lib = {**lib, **shelf}
    ws = [w.lower() for w in " ".join(words).split()]   # a quoted phrase is several words
    rows = []
    for n, md in lib.items():
        d = description(md)
        hay = f"{n} {d}".lower()
        score = sum((3 if w in n else 0) + hay.count(w) for w in ws)
        if score and all(w in hay for w in ws[:1]):
            rows.append((score, n, d, md))
    for score, n, d, md in sorted(rows, key=lambda r: (-r[0], r[1]))[:15]:
        tag = ("switched off by the owner: ask before using it" if n in off
               else "HIDDEN: Read and follow " + str(md) if n in hid
               else "library, not installed: Read and follow " + str(md) if n in shelf
               else "listed: Skill tool or /" + n)
        print(f"{n}  [{tag}]\n    {d[:220]}")
    if not rows:
        print("no skill matches")
    return 0


def family_of():
    """skills-index's family rule (curated map, then keywords), or None when that skill is absent."""
    f = HOME / "skills" / "skills-index" / "build_index.py"
    if not f.is_file():
        return None
    import importlib.util
    spec = importlib.util.spec_from_file_location("_shelf_build_index", f)
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
    except Exception:
        return None

    def fam(n: str, d: str, md: Path) -> str:
        if n not in mod.FAMILY_OF and any("from pov_core import" in p.read_text(encoding="utf-8", errors="replace")
                                          for p in md.parent.glob("*.py")):
            return mod.POV_FAMILY
        return mod._family(n, d)
    return fam


def library() -> dict[str, Path]:
    """name -> SKILL.md in skill-library/, which holds this script. Not installed, so Claude finds them on demand."""
    return {d.name: d / "SKILL.md" for d in HERE.parent.iterdir() if d.is_dir() and (d / "SKILL.md").is_file()}


def cmd_list(which: str, as_json: bool, days: int = 14) -> int:
    installed, hid = skills(), hidden_now()
    lib = {**library(), **installed}
    fam = family_of() if as_json else None
    used = uses(days, set(lib)) if as_json else {}
    rows = []
    for n, md in sorted(lib.items()):
        off = n in hid or n not in installed
        if which == "all" or (which == "hidden") == off:
            d = description(md)
            rows.append({"name": n, "hidden": off, "installed": n in installed, "description": d,
                         "dir": md.parent.as_posix(), "family": fam(n, d, md) if fam else "Other",
                         "uses": used.get(n, 0)})
    if as_json:
        # bytes, not print: the Windows console code page cannot encode every description
        sys.stdout.buffer.write(json.dumps(rows, ensure_ascii=False).encode("utf-8"))
    else:
        for r in rows:
            print(f"{'H' if r['hidden'] else ' '} {r['name']}")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    if not argv:
        print(__doc__)
        return 2
    cmd, rest = argv[0], [a for a in argv[1:] if not a.startswith("--")]
    days = int(argv[argv.index("--days") + 1]) if "--days" in argv else 14
    if "--days" in argv:
        rest = [a for a in rest if a != str(days)]
    lib = skills()
    if cmd == "status":
        hid = hidden_now()
        print(f"{len(lib)} skills: {len(lib) - len(hid & set(lib))} in Claude's listing, {len(hid & set(lib))} hidden "
              f"({len(owned())} by the shelf). Files: {', '.join(map(str, targets()))}")
        return 0
    if cmd in ("plan", "apply"):
        return cmd_plan(days, cmd == "apply")
    if cmd in ("hide", "show"):
        bad = [n for n in rest if n not in lib]
        if bad or not rest:
            print(f"no such skill: {', '.join(bad) or '(none given)'}")
            return 1
        refused = change(set(rest) if cmd == "hide" else set(), set(rest) if cmd == "show" else set(),
                         "--force" in argv)
        for r in refused:
            print(f"REFUSED {r}")
        print(f"{'hidden' if cmd == 'hide' else 'listed'}: {', '.join(rest)}"
              + (" (a running session may only notice at its next start)" if cmd == "show" else ""))
        return 1 if refused else 0
    if cmd == "show-all":
        mine = owned()
        change(set(), mine)
        print(f"listed again: {len(mine)}")
        return 0
    if cmd == "find":
        return cmd_find(rest)
    if cmd == "list":
        which = "hidden" if "--hidden" in argv else "shown" if "--shown" in argv else "all"
        return cmd_list(which, "--json" in argv, days)
    print(__doc__)
    return 2


def selftest() -> int:
    """Runs every command against a throwaway home and project, never the real files."""
    global HOME, PROJECTS, STATE, OWNED, KEEP_FILE, CORE_FILE
    saved = HOME, PROJECTS, STATE, OWNED, KEEP_FILE, CORE_FILE
    ok = True

    def eq(a, b, what):
        nonlocal ok
        if a != b:
            ok = False
            print(f"FAIL {what}: {a!r} != {b!r}")

    with tempfile.TemporaryDirectory() as t:
        tp = Path(t)
        HOME, PROJECTS = tp / "home", [tp / "proj"]
        STATE, OWNED = HOME / "skill-shelf-state", HOME / "skill-shelf-state" / "shelved.json"
        KEEP_FILE, CORE_FILE = tp / "keep.txt", HOME / "skills" / "skill-maestro" / "listing_core.txt"
        for n in ("skill-maestro", "alpha-one", "beta-two", "gamma-three", "off-skill"):
            d = HOME / "skills" / n
            d.mkdir(parents=True)
            body = "see beta-two" if n == "skill-maestro" else ""
            (d / "SKILL.md").write_text(f"---\nname: {n}\ndescription: the {n} skill\n---\n{body}\n", encoding="utf-8")
        CORE_FILE.write_text("skill-maestro\n", encoding="utf-8")
        KEEP_FILE.write_text("alpha-one  # Max\n", encoding="utf-8")
        (PROJECTS[0] / ".claude").mkdir(parents=True)
        (PROJECTS[0] / ".claude" / "settings.json").write_text(json.dumps({"skillOverrides": {
            "alpha-one": "name-only", "beta-two": "name-only", "gamma-three": "name-only"}}), encoding="utf-8")
        local = PROJECTS[0] / ".claude" / "settings.local.json"
        local.write_text(json.dumps({"permissions": {"allow": ["x"]}, "skillOverrides": {"off-skill": "off"}}),
                         encoding="utf-8")
        (HOME / "settings.json").write_text(json.dumps({"hooks": {}, "skillOverrides": {"gamma-three": "name-only"}}),
                                            encoding="utf-8")
        why = keep_set()
        eq(sorted(why), ["alpha-one", "beta-two", "skill-maestro"], "kept: keep.txt, core, companion")
        eq(why["beta-two"], "companion of skill-maestro", "companion reason")
        eq(cmd_plan(14, True), 0, "apply runs")
        eq(overrides(local), {"off-skill": "off", "gamma-three": HIDE}, "local: hid gamma, kept the off entry")
        eq(_read(local)["permissions"], {"allow": ["x"]}, "other keys untouched")
        eq(overrides(HOME / "settings.json")["gamma-three"], HIDE, "user file hid gamma")
        eq(hidden_now(), {"gamma-three", "off-skill"}, "hidden now")
        eq(change(set(), {"off-skill"}), [], "show leaves an off entry alone")
        eq(overrides(local)["off-skill"], "off", "off stays off")
        change({"beta-two"}, set())
        eq("beta-two" in hidden_now(), True, "hide one")
        change(set(), {"beta-two", "gamma-three"})
        eq(overrides(local), {"off-skill": "off"}, "show removes the local entries")
        eq(overrides(HOME / "settings.json")["gamma-three"], "name-only", "show puts the user entry back to name-only")
        lj = json.loads(local.read_text(encoding="utf-8"))
        lj["skillOverrides"]["alpha-one"] = HIDE           # Max's own /skills menu choice
        local.write_text(json.dumps(lj), encoding="utf-8")
        eq(len(change(set(), {"alpha-one"})), 1, "refuses to undo a choice the shelf did not make")
        eq(overrides(local)["alpha-one"], HIDE, "Max's choice kept")
        change({"alpha-one"}, set())
        eq("alpha-one" in owned(), False, "hiding what Max had hidden does not make it the shelf's")
        eq(len(list((STATE / "backups").iterdir())) > 0, True, "backups written")
    HOME, PROJECTS, STATE, OWNED, KEEP_FILE, CORE_FILE = saved
    print("selftest OK" if ok else "selftest FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
