"""v7b (argv[1] = maestro.py): input kinds. Each skill's input kind is read from its name and the first sentence of
its description; the task's subject kind from the task's words. A pick whose kinds are all different from the
subject's is flagged KIND_MISMATCH on the sheet and in the FIT CHECK (a flag, not a demotion: its error rates are
measured by bench E26 before it may ever move a rank). Run 67d8232c4d: cross-cutting-check (an ordered record / log)
was picked for a plan."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
t = p.read_text(encoding="utf-8")


def rep(a: str, b: str) -> None:
    global t
    assert t.count(a) == 1, f"{t.count(a)}: {a[:70]}"
    t = t.replace(a, b)


rep('''PHASE_ORDER = ("UNDERSTAND", "BUILD", "VERIFY", "LAND")''', '''PHASE_ORDER = ("UNDERSTAND", "BUILD", "VERIFY", "LAND")
KINDS = {   # what a skill takes as input / what a task works on (v7b; Max: does the skill work on the task at hand?)
    "LOG": re.compile(r"\\b(append-only|ledger|log|logs|chain|jsonl|ordered record|decisions\\.md|errata|timestamps?)\\b", re.I),
    "SERIES": re.compile(r"\\b(series|returns?|prices?|bars?|ohlc\\w*|candles?|time-series|signal|signals|volatility)\\b", re.I),
    "CODE": re.compile(r"\\b(code|python|function|functions|module|modules|repo|git|commit|tests?|mutants?|bytecode)\\b", re.I),
    "PLAN": re.compile(r"\\b(plan|plans|card|cards|spec|roadmap|milestones?|phases?)\\b", re.I),
    "TEXT": re.compile(r"\\b(text|texts|note|notes|sentences?|prose|report|reports|document|draft|reply|claims?)\\b", re.I),
    "GRAPH": re.compile(r"\\b(graph|graphs|network|nodes|edges|dependency|dependencies)\\b", re.I),
    "SKILLS": re.compile(r"\\b(skill|skills|library|SKILL\\.md)\\b", re.I),
}


def kinds_of(text: str) -> set[str]:
    return {k for k, rx in KINDS.items() if rx.search(text)}


def kind_mismatch(skill_name: str, desc: str, task: str) -> str | None:
    """KIND_MISMATCH when the task names a subject kind and the skill's input kinds share none of it. TEXT counts
    as general (a text lens reads any written subject: a plan, a report, a note)."""
    tk = kinds_of(task) - {"SKILLS"}
    sk = kinds_of(skill_name.replace("-", " ") + " " + desc.split(". ")[0])
    if not tk or not sk:
        return None
    if "TEXT" in sk and tk & {"PLAN", "TEXT", "LOG"}:
        return None
    if sk & tk:
        return None
    return f"KIND_MISMATCH: it takes {'/'.join(sorted(sk))}, the task works on {'/'.join(sorted(tk))}"''')

rep('''    for c in sheet["chosen"]:
        L.append(f"  {c['name']:<30} its command: {c.get('first_cmd') or '(none in SKILL.md: read its tool section)'}")''',
    '''    for c in sheet["chosen"]:
        L.append(f"  {c['name']:<30} its command: {c.get('first_cmd') or '(none in SKILL.md: read its tool section)'}"
                 + (f"   <- {c['kind_flag']}" if c.get("kind_flag") else ""))''')
rep('''        c["grade"] = "S1" if c["name"] in book else ("S2" if (c["name"], c["sha"]) in reads else "S3")''',
    '''        c["grade"] = "S1" if c["name"] in book else ("S2" if (c["name"], c["sha"]) in reads else "S3")
        c["kind_flag"] = kind_mismatch(c["name"], lib.desc.get(c["name"], ""), task)''')
rep('''    wf = water_fill({"a": 30, "b": 200, "c": 120}, 240)''', '''    ok.append(kind_mismatch("cross-cutting-check", "Apply the law of cross-cutting relationships to an ordered record "
                            "(DECISIONS.md, errata, numbered log)", "improve the trading research plan and its cards")
              is not None and kind_mismatch("negative-space", "Diffs a text against a domain checklist", "improve the plan")
              is None and kind_mismatch("hmm-regimes", "regimes in a price series", "speed up this python function")
              is not None)
    wf = water_fill({"a": 30, "b": 200, "c": 120}, 240)''')
p.write_text(t, encoding="utf-8", newline="\n")
print("v7b patched")
