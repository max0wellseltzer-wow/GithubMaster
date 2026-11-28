"""Maestro v3b (argv[1] = maestro.py): the phased agenda (UNDERSTAND, BUILD, VERIFY, LAND) and the contextualizer
(the project's phase map and the plan cards a task touches)."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
t = p.read_text(encoding="utf-8")


def rep(a: str, b: str) -> None:
    global t
    assert t.count(a) == 1, f"{t.count(a)}: {a[:60]}"
    t = t.replace(a, b)


rep('SCOPE = re.compile(', '''ROLES = {   # the work's own phases; a skill's role is read from its name and the first sentence of its description
    "UNDERSTAND": re.compile(r"\\b(read|reads|map|lens|view|eye|explain|survey|index|find|finds|inventor\\w*|presuppos\\w*|"
                             r"assum\\w*|context|catalog\\w*|browse|trace|search)\\b", re.I),
    "BUILD": re.compile(r"\\b(build|builds|compose|composes|forge|scaffold|write|writes|generat\\w*|create|creates|design|"
                        r"implement\\w*|sketch|draft|breed|splice|add)\\b", re.I),
    "VERIFY": CHECKER,
    "LAND": re.compile(r"\\b(land|landing|pen|commit|merge|push|branch|handoff|hand-off|report|receipt|ledger|publish|"
                       r"mailbox|release|archive)\\b", re.I),
}
PHASE_ORDER = ("UNDERSTAND", "BUILD", "VERIFY", "LAND")
SCOPE = re.compile(''')

rep("def stay_inside(task: str) -> list[str]:", '''def roles_of(name: str, desc: str) -> list[str]:
    text = name.replace("-", " ") + " " + desc.split(". ")[0]
    return [r for r in PHASE_ORDER if ROLES[r].search(text)]


def agenda(chosen: list[dict], pool: list[dict], desc: dict) -> list[tuple[str, str, str]]:
    """The work in phases: for each phase the best chosen skill that serves it, else the best pooled one (marked)."""
    out = []
    used: set[str] = set()
    for ph in PHASE_ORDER:
        pick = next((c["name"] for c in chosen if ph in roles_of(c["name"], desc.get(c["name"], "")) and c["name"] not in used), None)
        src = "chosen"
        if pick is None:
            pick = next((c["name"] for c in pool if ph in roles_of(c["name"], desc.get(c["name"], "")) and c["name"] not in used), None)
            src = "from the pool"
        if pick:
            used.add(pick)
            out.append((ph, pick, src))
        else:
            out.append((ph, "-", "no skill in the pool serves this phase: do it by hand and say so"))
    return out


def context(task_words: set[str], tokens) -> list[str]:
    """The contextualizer: when the working folder holds a phased plan (plans/PLAN.md with §0 and
    plans/phase_check.py), say where the project stands and which cards the task touches, with their phases."""
    cwd = Path.cwd()
    plan, chk = cwd / "plans" / "PLAN.md", cwd / "plans" / "phase_check.py"
    if not plan.is_file():
        return []
    out = []
    if chk.is_file():
        try:
            pc = _load(chk, "phase_check")
            rows = pc.table(cwd)
            first_open = next((r for r in rows if r[1] in ("OPEN", "NEEDS_MAX")), None)
            out.append("project phases: " + "; ".join(f"{r[0].split()[0]} {r[1]}" for r in rows))
            if first_open:
                out.append(f"first phase still open: {first_open[0]} ({first_open[1]}: {first_open[2][:90]})")
        except Exception as exc:                     # noqa: BLE001 - context is a courtesy, never a blocker
            out.append(f"phase map unreadable ({type(exc).__name__})")
    text = plan.read_text(encoding="utf-8", errors="replace")
    phase_of: dict[str, str] = {}
    if "## 0. " in text and "## 1. " in text:
        s0 = text[text.index("## 0. "):text.index("## 1. ")]
        for line in s0.splitlines():
            mm = re.match(r"^\\| (\\d) [^|]+\\| ([^|]*) \\|", line)
            if mm and mm.group(1) != "6":
                span = mm.group(2)
                ids = set(re.findall(r"GT\\d+", span))
                for a, b in re.findall(r"GT(\\d+)-GT(\\d+)", span):
                    ids |= {f"GT{i}" for i in range(int(a), int(b) + 1)}
                for c in ids:
                    phase_of[c] = mm.group(1)
    cards = []
    for mm in re.finditer(r"^### (GT\\d+): ([^\\n]+)", text, re.M):
        w = set(tokens(mm.group(2)))
        hit = len(w & task_words)
        if hit:
            cards.append((hit / (len(w) ** 0.5), mm.group(1), mm.group(2)[:70]))
    named = set(re.findall(r"GT\\d+", " ".join(task_words).upper()))
    for c in named:
        mm = re.search(rf"^### {c}: ([^\\n]+)", text, re.M)
        if mm:
            cards.append((99.0, c, mm.group(1)[:70]))
    best: dict[str, tuple] = {}
    for sc, c, title in cards:
        if c not in best or sc > best[c][0]:
            best[c] = (sc, c, title)
    for _, c, title in sorted(best.values(), reverse=True)[:3]:
        out.append(f"plan card {c} (phase {phase_of.get(c, '6')}): {title}")
    return out


def stay_inside(task: str) -> list[str]:''')

rep('''    run_id = hashlib.sha256(f"{task}|{time.time()}".encode()).hexdigest()[:10]
    st.append({"kind": "SCORE",''', '''    plan_ctx = context(words | {w.upper() for w in re.findall(r"gt\\d+", task.lower())}, lib.fs._tokens)
    phased = agenda(chosen, weigh(pool, st.stats(), st.favourites()), lib.desc)
    run_id = hashlib.sha256(f"{task}|{time.time()}".encode()).hexdigest()[:10]
    st.append({"kind": "SCORE",''')
rep('''            "readings": [k for k in var if not k.startswith("_")],''',
    '''            "readings": [k for k in var if not k.startswith("_")], "context": plan_ctx, "agenda": phased,''')
rep('''    lib = sheet["library"]
    if any(lib.values()):''', '''    for line in sheet.get("context", []):
        L.append("CONTEXT " + line)
    lib = sheet["library"]
    if any(lib.values()):''')
rep('''    total = sum(c.get("lines", 0) for c in sheet["chosen"])''', '''    if sheet.get("agenda"):
        L.append("AGENDA by phase: " + "  ->  ".join(f"{i}. {ph} {name}" + ("" if src == "chosen" else f" ({src})")
                                                     for i, (ph, name, src) in enumerate(sheet["agenda"], 1)))
    total = sum(c.get("lines", 0) for c in sheet["chosen"])''')
# selftest: agenda and roles
rep('''    print(f"SELFTEST {'PASS' if all(ok) else 'FAIL'} {sum(ok)}/{len(ok)}")''',
    '''    d = {"skill-finder": "Describe a need and find the best skills", "plant-the-bug": "Prove a test can fail by planting bugs",
         "land-a-change": "The exact landing ritual for a change", "skill-foundry": "Build a new skill through every gate"}
    ag = agenda([{"name": "plant-the-bug"}], [{"name": n} for n in d], d)
    ok.append([a[0] for a in ag] == list(PHASE_ORDER) and ag[2][1] == "plant-the-bug" and ag[3][1] == "land-a-change"
              and ag[0][2] == "from the pool")
    print(f"SELFTEST {'PASS' if all(ok) else 'FAIL'} {sum(ok)}/{len(ok)}")''')
p.write_text(t, encoding="utf-8", newline="\n")
print("v3b patched")
