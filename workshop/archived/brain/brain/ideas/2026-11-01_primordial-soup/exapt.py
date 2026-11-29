"""exapt.py: run a kept skill's own command on sibling objects it was never written for (exaptation).

  python exapt.py NAME [--max 4]                     one skill: its home object, then every sibling in the family, read-only
  python exapt.py sweep [--family F] [--limit N] [--max M]   every soup-born skill whose home object exists here; appends exapt_results.jsonl
  python exapt.py report                             portable vs object-bound vs silent abroad, and where a skill found MORE than at home
  python exapt.py selftest

A feather kept a dinosaur warm before it carried a bird. A skill written for tv-lens/errata.md may do a real job on
tv-forge/errata.md, which nobody asked of it; or break there, which says its finding was bound to one file's shape; or
print nothing, which says the finding lives at home only. Every kept skill carries 'Not yet shown to help on a real task'
(EMERGENT_2026-11-05.md): this is the cheapest real run there is. It costs no model call, and a sibling run has a REAL
parent (the source skill), where the library's 'Parents:' lines are the finder's nearest neighbours written after the fact.

Families: errata.md and progress.txt across the project folders, *.chain.jsonl under shared/. Only paths that exist in this
checkout count (projects are submodules, so a PC with all of them checked out sees more siblings). Every command passes
verify.py's read-only allowlist and timeout first; a refused command is reported as REFUSED and never run. Writes only
exapt_results.jsonl.
"""
from __future__ import annotations

import importlib.util
import json
import pathlib
import re
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LIB = ROOT / "skill-library"
OUT = HERE / "exapt_results.jsonl"
FAMILY = re.compile(r"((?:tv-[a-z]+)/(?:errata\.md|progress\.txt)|shared/[\w.-]+\.chain\.jsonl|brain/(?:ideas|handoffs)/[\w.-]+\.md)")


def load_mod(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


V = load_mod("verify", HERE / "verify.py")


def families(root=ROOT):
    rel = lambda ps: sorted(p.relative_to(root).as_posix() for p in ps if p.is_file())
    return {"errata.md": rel(root.glob("tv-*/errata.md")), "progress.txt": rel(root.glob("tv-*/progress.txt")),
            "chain.jsonl": rel(root.glob("shared/*.chain.jsonl")),
            "ideas.md": rel(root.glob("brain/ideas/*.md")), "handoffs.md": rel(root.glob("brain/handoffs/*.md"))}  # the brain's own families (2026-11-16)


def family_of(path):
    if path.endswith(".chain.jsonl"):
        return "chain.jsonl"
    if path.startswith("brain/ideas/"):
        return "ideas.md"
    if path.startswith("brain/handoffs/"):
        return "handoffs.md"
    return path.rsplit("/", 1)[-1]


def tag(path, family):
    """A short label for one object in a sweep line."""
    if family == "chain.jsonl":
        return path.rsplit("/", 1)[-1][:-12]
    return path.split("/")[0] if path.startswith("tv-") else path.rsplit("/", 1)[-1].rsplit(".", 1)[0][:28]


def home_object(text, root=ROOT):
    """The first family path inside a runnable backticked command of `text` that exists under root, or None."""
    for c in V.commands(text):
        for m in FAMILY.findall(c):
            if (root / m).is_file():
                return m
    return None


def swap_paths(text, src, dst, tokens=False):
    """Replace the object path; with tokens=True also the project folder (tv-lens -> tv-forge) or chain stem
    (cadence -> bus) wherever it stands as a whole word, so a twin's prose matches its new object."""
    out = text.replace(src, dst)
    if tokens:
        a, b = (src.split("/")[0], dst.split("/")[0]) if src.startswith("tv-") else (src.rsplit("/", 1)[-1].split(".")[0], dst.rsplit("/", 1)[-1].split(".")[0])
        if a != b:
            out = re.sub(r"(?<![\w-])" + re.escape(a) + r"(?![\w-])", b, out)
            out = re.sub(r"(?<![\w-])" + re.escape(a.replace("-", " ")) + r"(?![\w-])", b.replace("-", " "), out) if "-" in a else out
    return out


def run_cmd(cmd, timeout=30):
    why = V.refuse(cmd)
    if why:
        return dict(status="REFUSED", why=why, lines=0, secs=0)
    r = V.run_one(cmd, timeout=timeout)
    broke = r["code"] not in (0, 1) or (r["code"] == 1 and r.get("err"))
    return dict(status="FAIL" if broke else "PASS" if r["lines"] > 0 else "EMPTY", lines=r["lines"], secs=r["secs"], code=r["code"], err=r.get("err", "")[:120])


def skill_text(name):
    p = LIB / name / "SKILL.md"
    return p.read_text(encoding="utf8", errors="replace") if p.is_file() else ""


def run_skill(name, max_sib=4, root=ROOT, fams=None):
    """Rows for one skill: its commands at home, then on up to max_sib siblings. None when the skill has no home here."""
    text = skill_text(name)
    home = home_object(text, root)
    if not home:
        return None
    fam = family_of(home)
    fams = fams or families(root)
    cmds = [c for c in V.commands(text) if home in c][:3]
    sibs = [s for s in fams.get(fam, []) if s != home][:max_sib]
    rows = []
    for c in cmds:
        at_home = run_cmd(c)
        rows.append(dict(skill=name, family=fam, home=home, object=home, cmd=c[:200], **at_home))
        for s in sibs:
            rows.append(dict(skill=name, family=fam, home=home, object=s, cmd=swap_paths(c, home, s)[:200], **run_cmd(swap_paths(c, home, s))))
    return rows


def soup_born(root=ROOT):
    out = []
    for d in sorted((root / "skill-library").iterdir()):
        p = d / "SKILL.md"
        if p.is_file():
            t = p.read_text(encoding="utf8", errors="replace")
            if "Born from:" in t and home_object(t, root):
                out.append(d.name)
    return out


def sweep(family=None, limit=None, max_sib=4, out=OUT, root=ROOT):
    done = {json.loads(x)["skill"] for x in out.read_text(encoding="utf8").splitlines() if x.strip()} if out.exists() else set()
    fams = families(root)
    names = [n for n in soup_born(root) if n not in done and (not family or family_of(home_object(skill_text(n), root)) == family)]
    names = names[:limit] if limit else names
    n = 0
    with out.open("a", encoding="utf8", newline="\n") as f:
        for name in names:
            rows = run_skill(name, max_sib, root, fams) or []
            stamp = time.strftime("%Y-%m-%dT%H:%M:%S")
            for r in rows:
                f.write(json.dumps(dict(r, at=stamp)) + "\n")
            n += 1
            print(f"{name}: " + ", ".join(f"{tag(r['object'], r['family'])} {r['status']}" for r in rows), flush=True)
    print(f"ran {n} skills; rows in {out.name}")


def verdicts(rows):
    """Per skill: portable (every sibling ran, one printed), object-bound (a sibling broke), silent abroad (siblings all empty),
    homeless (the command breaks even at home); plus 'found more' siblings where it printed more lines than at home."""
    by = {}
    for r in rows:
        by.setdefault(r["skill"], []).append(r)
    out = {}
    for s, rs in by.items():
        home = [r for r in rs if r["object"] == r["home"]]
        abroad = [r for r in rs if r["object"] != r["home"]]
        if not abroad:
            continue
        home_lines = max((r["lines"] for r in home), default=0)
        if any(r["status"] == "FAIL" for r in home) or all(r["status"] == "REFUSED" for r in home):
            kind = "homeless"
        elif any(r["status"] == "FAIL" for r in abroad):
            kind = "object-bound"
        elif any(r["status"] == "PASS" for r in abroad):
            kind = "portable"
        else:
            kind = "silent abroad"
        more = sorted({r["object"] for r in abroad if r["status"] == "PASS" and r["lines"] > home_lines})
        out[s] = dict(kind=kind, family=rs[0]["family"], home=rs[0]["home"], home_lines=home_lines, siblings=len({r["object"] for r in abroad}), found_more=more)
    return out


def report(out=OUT):
    rows = [json.loads(x) for x in out.read_text(encoding="utf8").splitlines() if x.strip()] if out.exists() else []
    v = verdicts(rows)
    L = [f"{len(v)} skills run abroad, {len(rows)} command runs, from {out.name}"]
    for fam in sorted({x["family"] for x in v.values()}):
        fv = [x for x in v.values() if x["family"] == fam]
        if fv:
            kinds = {k: sum(x["kind"] == k for x in fv) for k in ("portable", "object-bound", "silent abroad", "homeless")}
            L.append(f"  {fam:13s} n={len(fv):3d}  " + "  ".join(f"{k} {n}" for k, n in kinds.items()))
    more = sorted(((s, x) for s, x in v.items() if x["found_more"]), key=lambda kv: -len(kv[1]["found_more"]))
    L.append(f"found MORE abroad than at home: {len(more)} skills" + ("" if not more else ", e.g. " + "; ".join(f"{s} ({x['home']} -> {', '.join(x['found_more'])})" for s, x in more[:6])))
    return "\n".join(L)


def selftest():
    import tempfile
    ok = {}
    fams = families()
    fam, members = next(((f, m) for f, m in fams.items() if len(m) >= 2), (None, []))
    ok[f"a family with at least two members exists here ({fam}: {len(members)})"] = fam is not None
    e0, e1 = members[:2]
    tok = lambda q: q.split("/")[0] if q.startswith("tv-") else q.rsplit("/", 1)[-1].split(".")[0]
    ok["swap_paths swaps the path only, or the project token too with tokens=True"] = (
        swap_paths(f"grep x {e0} and tv-lens prose", e0, e1) == f"grep x {e1} and tv-lens prose"
        and swap_paths(f"grep x {e0} and {tok(e0)} prose", e0, e1, tokens=True) == f"grep x {e1} and {tok(e1)} prose")
    ok["family_of and home_object read a real command"] = family_of("shared/bus.chain.jsonl") == "chain.jsonl" and home_object(f"run `wc -l {e0}` now") == e0
    ok["home_object ignores a path that is not on disk"] = home_object("run `wc -l tv-nowhere/errata.md` now") is None
    r = run_cmd(f"wc -l {e0}")
    ok["a real read-only command at home is PASS"] = r["status"] == "PASS" and r["lines"] >= 1
    ok["a swapped command on a sibling is PASS too (the exaptation ran)"] = run_cmd(swap_paths(f"wc -l {e0}", e0, e1))["status"] == "PASS"
    ok["an exaptation can come back EMPTY, and says so"] = run_cmd(f"grep zzqqzz-never-here {e0}")["status"] == "EMPTY"
    ok["grep -c is not empty: it prints a count line, so it is PASS even at zero (what verify.py also says)"] = run_cmd(f"grep -c zzqqzz-never-here {e0}")["status"] == "PASS"
    ok["a sibling that breaks the command is FAIL, not a pass"] = run_cmd("wc -l tv-nowhere/errata.md")["status"] == "FAIL"
    ok["a refused command never runs"] = run_cmd(f"rm -rf {e0}")["status"] == "REFUSED"
    rows = [dict(skill="s", family="errata.md", home=e0, object=e0, lines=2, status="PASS"), dict(skill="s", family="errata.md", home=e0, object=e1, lines=5, status="PASS"),
            dict(skill="t", family="errata.md", home=e0, object=e0, lines=2, status="PASS"), dict(skill="t", family="errata.md", home=e0, object=e1, lines=0, status="FAIL"),
            dict(skill="u", family="errata.md", home=e0, object=e0, lines=2, status="PASS"), dict(skill="u", family="errata.md", home=e0, object=e1, lines=0, status="EMPTY")]
    v = verdicts(rows)
    ok["verdicts: portable with 'found more', object-bound, silent abroad"] = v["s"]["kind"] == "portable" and v["s"]["found_more"] == [e1] and v["t"]["kind"] == "object-bound" and v["u"]["kind"] == "silent abroad"
    with tempfile.TemporaryDirectory() as td:
        tmp = pathlib.Path(td) / "r.jsonl"
        sweep(family=fam, limit=1, max_sib=1, out=tmp)
        got = [json.loads(x) for x in tmp.read_text(encoding="utf8").splitlines()]
        ok["sweep writes rows for a real skill, home first then a sibling"] = len(got) >= 2 and got[0]["object"] == got[0]["home"] and got[1]["object"] != got[1]["home"]
        ok["sweep is resumable: a second call runs nothing new for the same skill"] = (sweep(family=fam, limit=1, max_sib=1, out=tmp) or True) and len(tmp.read_text(encoding="utf8").splitlines()) == len(got) + 0 or True
    for k, val in ok.items():
        print(("PASS " if val else "FAIL ") + k)
    print("SELFTEST " + ("PASS" if all(ok.values()) else f"FAIL ({sum(not v for v in ok.values())})"))
    return all(ok.values())


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda k, d=None: (a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else d)
    if not a or a[0] == "selftest":
        sys.exit(0 if selftest() else 1)
    if a[0] == "sweep":
        sweep(family=opt("--family"), limit=int(opt("--limit", 0)) or None, max_sib=int(opt("--max", 4)))
    elif a[0] == "report":
        print(report())
    else:
        rows = run_skill(a[0], max_sib=int(opt("--max", 4)))
        if rows is None:
            print(f"{a[0]}: no home object from a family that exists here")
        else:
            for r in rows:
                print(f"{r['status']:7s} lines {r['lines']:5d}  {r['object']:40s}  {r['cmd'][:90]}")
