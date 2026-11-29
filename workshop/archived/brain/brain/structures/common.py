"""Shared loader for the brain's structures. Reads the whole skill library (soup-born or not), the soup ledger and the
lineage ledger. Writes nothing. Standard library only. Every structure script imports this and prints or writes only
inside brain/structures/.
"""
import collections as C, json, pathlib, re, subprocess

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LIB = ROOT / "skill-library"
SOUP = ROOT / "brain/ideas/2026-11-01_primordial-soup"
PATH = re.compile(r"(?<![\w/])((?:shared|brain|tv-[a-z]+|data|plans|skill-library|receipts|mindpack|skills-archive|living_prompts|tools|harness|nodules|blocks|factory|quality-kit|brace)/[\w./\-]+|[A-Z_]+\.md|[a-z_]+\.(?:jsonl|tsv|toml))")
CMD = re.compile(r"`((?:python|python3|grep|git|wc|cut|sort|awk|find|ls|cat|sed|head|tail|uniq|tr|diff|stat|du)\b[^`]*)`")
REPORT_ONLY = re.compile(r"report only|edit nothing|change no file|changes nothing|never edit|leave .* unchanged|append nothing|do not edit|do not write|reads only|writes nothing", re.I)
FORMS = [("predict", re.compile(r"prereg|preregister|before (reading|looking|opening)|write (down )?(the|your|a) (prediction|forecast|expected)|lock (the|a) (prediction|forecast|guess)|\bwager\b", re.I)),
         ("compare-dates", re.compile(r"two dates|two versions|newer than|\blag\b|since the|older than|days? ago|between .* and .* dates", re.I)),
         ("plant", re.compile(r"plant(ed)? (a|one|the|two|three) (fault|bad|decoy|fake|wrong|broken|false)|\bdecoy\b|fault on purpose|forced firing", re.I)),
         ("run-other", re.compile(r"run (the|every|each|all) skill|maestro\.py|find\.py|skill-library/[\w-]+/[\w-]+\.py", re.I)),
         ("write", re.compile(r"append (a|one|the) (line|row)|write (the|a|one) (file|row|line|note|card)|record (it|the result) in", re.I)),
         ("count", re.compile(r"\bcount|census|tally|how many|\bwc\b|uniq -c", re.I)),
         ("compare", re.compile(r"compare|against|versus|\bvs\b|mismatch|differs?", re.I)),
         ("read", re.compile(r".", re.S))]
AREAS = [("soup", r"primordial-soup"), ("brain-ideas", r"^brain/ideas"), ("brain", r"^brain/"), ("chains", r"^shared/.*chain"), ("errata", r"errata\.md"), ("progress", r"progress\.txt"),
         ("tests", r"tests\.json|/tests?/"), ("decisions", r"DECISIONS|_decisions"), ("plans", r"^plans/|PLAN"), ("data", r"^data/"), ("limits", r"limits\.toml"),
         ("code", r"\.py$"), ("library", r"^skill-library|skills-archive|lineage"), ("agents", r"\.claude|agents"), ("mindpack", r"mindpack|packet")]


def jl(p):
    p = pathlib.Path(p)
    return [json.loads(x) for x in p.read_text(encoding="utf8").splitlines() if x.strip()] if p.exists() else []


def area_of(path):
    for name, pat in AREAS:
        if path and re.search(pat, path):
            return name
    return "other" if path else "none"


def skills():
    """Every skill in skill-library with name, description, steps, paths named, commands, form, born, fate."""
    lin = {r["skill"]: r for r in jl(LIB / "lineage-ledger/LINEAGE.jsonl")}
    led = {r["name"]: r for r in jl(SOUP / "ledger.jsonl") if "name" in r}
    out = []
    for d in sorted(LIB.iterdir()):
        p = d / "SKILL.md"
        if not d.is_dir() or not p.exists():
            continue
        t = p.read_text(encoding="utf8", errors="replace")
        m = re.search(r"^description:\s*(.+)$", t, re.M)
        body = t.split("Born from:")[0]
        paths = sorted({x.rstrip(".") for x in PATH.findall(body)})
        op = str(lin.get(d.name, {}).get("operator", ""))
        L = led.get(d.name, {})
        form = next(f for f, rx in FORMS if rx.search(body))
        obj = L.get("object") or (paths[0] if paths else None)
        out.append(dict(name=d.name, desc=(m.group(1).strip() if m else "")[:300], body=body, paths=paths, cmds=CMD.findall(body),
                        form=form, report_only=bool(REPORT_ONLY.search(body)), born="soup" if op.startswith("soup") else ("bred" if op else "older"),
                        operator=op, parents=lin.get(d.name, {}).get("parents") or [], fate=L.get("fate"), reactor=L.get("reactor"), object=obj, area=area_of(obj),
                        fas=L.get("fas"), use=L.get("use"), lines=t.count("\n"), run=bool(re.search(r"Tested: its commands were run", t))))
    return out


def git(*a, cwd=ROOT):
    r = subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, encoding="utf8", errors="replace")
    return r.stdout.strip()


def words(s):
    return set(re.findall(r"[a-z]{3,}", s.lower()))


def jaccard(a, b):
    return len(a & b) / len(a | b) if a or b else 0.0


def write(name, text):
    (HERE / name).write_text(text, encoding="utf8", newline="\n")
    print(f"wrote brain/structures/{name} ({len(text)} chars)")
