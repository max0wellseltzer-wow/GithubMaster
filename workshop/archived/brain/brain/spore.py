"""A spore: the whole brain, reduced to what can grow a new brain anywhere, in one file that carries its own genome.

Usage: python -I -B brain/spore.py TARGET_DIR    grow a new brain in an empty or missing folder
       python -I -B brain/spore.py --kin         is this brain's charter still the one it was born with?
       python -I -B brain/spore.py --selftest    grow one in a temp folder, then let the child grow a grandchild

The charter says the brain may grow outside and reproduce. breed_brain.py (PR #84) breeds children beside the parent; a
spore grows a brain somewhere else, in any folder or repo, and needs nothing but this file. The child gets: CLAUDE.md (a map
of what it has), CONTEXT.md, START-HERE.md, _decisions.md, _lineage.md (its first line names the parent and the generation),
ideas/ with the four reproduction ways, _archive/, _me/charter.md byte for byte, SPORE.md (its birth record) and a copy of
this file with the charter sealed inside, so the child can spore in turn even when moved alone. It refuses a folder that is
not empty and writes nothing in the parent. Reproduction here mutates the map, never the charter: a child whose charter
differs from its parent's is not a child, it is another species, and --kin says so.
"""
import datetime
import hashlib
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

GENOME = None  # sealed in by the parent when this copy was written; the original brain reads _me/charter.md instead
HERE = pathlib.Path(__file__).resolve().parent
RULES = "ideas/2026-10-27_how-ideas-reproduce.md"


def charter():
    p = HERE / "_me" / "charter.md"
    if p.exists():
        return p.read_text(encoding="utf8")
    if GENOME is None:
        sys.exit("no charter: neither _me/charter.md beside this file nor a sealed GENOME")
    return GENOME


def birth():
    s = HERE / "SPORE.md"
    out = {}
    if s.exists():
        for line in s.read_text(encoding="utf8").splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                out[k.strip()] = v.strip()
    return out


def head(cwd):
    try:
        r = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=cwd, capture_output=True, text=True, timeout=20)
        return r.stdout.strip() or "?"
    except (OSError, subprocess.SubprocessError):
        return "?"


def grow(target):
    target = pathlib.Path(target)
    if target.exists() and any(target.iterdir()):
        print(f"REFUSED: {target.as_posix()} is not empty; a spore grows only in bare ground")
        return 2
    gen = int(birth().get("generation", 0)) + 1
    text = charter()
    sha = hashlib.sha256(text.encode("utf8")).hexdigest()
    today = datetime.date.today().isoformat()
    parent, commit = HERE.as_posix(), head(HERE)
    files = {
        "CLAUDE.md": (
            f"Map of this brain (generation {gen}, spored from {parent} on {today}). Charter: `_me/charter.md`; it is the genome "
            "and is not edited here.\n`CONTEXT.md` now and next. `_decisions.md` decisions, one line each. `ideas/` one "
            f"experimental note per file; `{RULES}` the four ways a ripe one goes.\n`_lineage.md` what was born from what. "
            "`_archive/` never deleted. `SPORE.md` this brain's birth record. To reproduce: `python -I -B spore.py TARGET_DIR`; "
            "`python -I -B spore.py --kin` checks the genome is still the one it was born with.\n"),
        "CONTEXT.md": (f"What is true right now, and what happens next.\n\n- {today}: born from a spore of {parent} "
                       f"(generation {gen}). Nothing has happened here yet.\n- Next: whatever its keeper asks.\n"),
        "START-HERE.md": "For you, the human. What to fill in first.\n\n1. `_me/charter.md` (it came from the parent; read it)\n2. `CONTEXT.md`\n",
        "_decisions.md": "1 line per decision, dated, newest on top.\n",
        "_lineage.md": (f"What was born from what. One line each, newest on top. Append only.\n\n- {today}: this brain was spored "
                        f"from {parent} at commit {commit}, generation {gen}. Charter sha256 {sha}.\n"),
        "SPORE.md": f"generation: {gen}\nparent: {parent}\nparent_commit: {commit}\nborn: {today}\ncharter_sha256: {sha}\n",
        "ideas/.gitkeep": "",
        "_archive/.gitkeep": "",
        "_me/charter.md": text,
    }
    rules = HERE / RULES
    if rules.exists():
        files[RULES] = rules.read_text(encoding="utf8")
    src = pathlib.Path(__file__).read_text(encoding="utf8")
    sealed = f"GENOME = {text!r}  # sealed by the parent"
    files["spore.py"] = re.sub(r"^GENOME = .*$", lambda m: sealed, src, count=1, flags=re.M)
    for rel, body in files.items():
        p = target / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf8", newline="\n")
    print(f"grown: {target.as_posix()}  generation {gen}, {len(files)} files, charter sha256 {sha[:12]}")
    return 0


def kin():
    b = birth()
    if not b:
        print("the original brain: no SPORE.md, so no birth to compare with")
        return 0
    now = hashlib.sha256(charter().encode("utf8")).hexdigest()
    if now == b.get("charter_sha256"):
        print(f"KIN: generation {b.get('generation')}, charter unchanged since birth ({b.get('born')})")
        return 0
    print(f"ANOTHER SPECIES: the charter changed since birth ({b.get('born')}); born {b.get('charter_sha256', '?')[:12]}, now {now[:12]}")
    return 1


def selftest():
    fails = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        a = tmp / "child"
        if grow(a) != 0 or (a / "_me/charter.md").read_text(encoding="utf8") != charter():
            fails.append("child grown with the parent's charter")
        if "generation: 1" not in (a / "SPORE.md").read_text(encoding="utf8"):
            fails.append("child is generation 1")
        b = tmp / "grandchild"
        r = subprocess.run([sys.executable, "-I", "-B", str(a / "spore.py"), str(b)], capture_output=True, text=True)
        if r.returncode != 0 or not (b / "SPORE.md").exists() or "generation: 2" not in (b / "SPORE.md").read_text(encoding="utf8"):
            fails.append("the child spores a grandchild of generation 2: " + r.stdout + r.stderr[-300:])
        if not (b / "_me/charter.md").exists() or (b / "_me/charter.md").read_bytes() != (a / "_me/charter.md").read_bytes():
            fails.append("the grandchild's charter is byte for byte the child's")
        c = tmp / "lone"
        c.mkdir()
        shutil.copy(a / "spore.py", c / "spore.py")
        d = tmp / "from_lone"
        r = subprocess.run([sys.executable, "-I", "-B", str(c / "spore.py"), str(d)], capture_output=True, text=True)
        if r.returncode != 0 or not (d / "_me/charter.md").exists() or (d / "_me/charter.md").read_text(encoding="utf8") != charter():
            fails.append("a spore moved alone still carries the genome: " + r.stdout + r.stderr)
        r = subprocess.run([sys.executable, "-I", "-B", str(d / "spore.py"), "--kin"], capture_output=True, text=True)
        if r.returncode != 0 or "KIN" not in r.stdout:
            fails.append("--kin on an unchanged child says KIN: " + r.stdout)
        if (d / "_me").exists():
            (d / "_me/charter.md").write_text("mutated", encoding="utf8")
        r = subprocess.run([sys.executable, "-I", "-B", str(d / "spore.py"), "--kin"], capture_output=True, text=True)
        if r.returncode != 1 or "ANOTHER SPECIES" not in r.stdout:
            fails.append("--kin on a changed charter says ANOTHER SPECIES: " + r.stdout)
        if grow(a) != 2:
            fails.append("a spore refuses ground that is not bare")
    for f in fails:
        print("FAIL", f)
    print("selftest", "OK 7/7" if not fails else f"FAIL {7 - len(fails)}/7")
    return 1 if fails else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    if a == ["--kin"]:
        sys.exit(kin())
    if len(a) != 1 or a[0].startswith("-"):
        print(__doc__)
        sys.exit(2)
    sys.exit(grow(a[0]))
