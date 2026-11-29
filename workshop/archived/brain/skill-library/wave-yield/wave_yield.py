"""wave_yield - what survived the wave? Compare two skill-library snapshots (backs the wave-yield skill).

A "wave" is any batch of library edits: a merge pass, a cull, a burst of new skills. Given the folder root
before and after, this reports
  births    skills in AFTER only
  deaths    skills in BEFORE only, split into
     merged   a surviving SKILL.md says "(merged from X)", or X's non-SKILL.md files (by content hash) now
              live in a surviving folder -> "X merged into Y"
     killed   no trace of X anywhere in AFTER
  yield     per family (if a family map is given): survivors / before, plus born/merged/killed counts.

    python wave_yield.py BEFORE_ROOT [AFTER_ROOT] [--families index]   # AFTER defaults to ~/.claude/skills
    python wave_yield.py --selftest

Pure stdlib, no network. A folder counts as a skill when it holds a SKILL.md; `synced/` is ignored.
"""
from __future__ import annotations

import hashlib
import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
SK = Path(__file__).resolve().parents[1]
IGNORE = {"synced", "__pycache__"}
MERGED_FROM = re.compile(r"merged from ([a-z0-9][a-z0-9-]*(?:\s*(?:,|and)\s*[a-z0-9][a-z0-9-]*)*)", re.I)


def snapshot(root: Path) -> dict:
    """{skill folder name: folder path} for every folder under root holding a SKILL.md."""
    root = Path(root)
    if not root.is_dir():
        raise FileNotFoundError(f"not a library root: {root}")
    return {d.name: d for d in sorted(root.iterdir())
            if d.is_dir() and d.name not in IGNORE and (d / "SKILL.md").is_file()}


def _file_hashes(d: Path, skip_skill_md: bool = True) -> set:
    out = set()
    for p in d.rglob("*"):
        if p.is_file() and "__pycache__" not in p.parts and not (skip_skill_md and p.name == "SKILL.md"):
            out.add(hashlib.sha1(p.read_bytes()).hexdigest())
    return out


def merged_from_claims(after: dict) -> dict:
    """{absorbed name: surviving skill} from '(merged from X)' / 'merged from X and Y' text in SKILL.md."""
    claims = {}
    for name, d in after.items():
        text = (d / "SKILL.md").read_text(encoding="utf-8", errors="replace")
        for m in MERGED_FROM.finditer(text):
            for x in re.split(r"\s*(?:,|\band\b)\s*", m.group(1)):
                x = x.strip().lower()
                if x and x != name:
                    claims.setdefault(x, name)
    return claims


def merge_targets(dead: list, before: dict, after: dict) -> dict:
    """{dead skill: (surviving skill, evidence)} - text claim first, else a shared non-SKILL.md file hash."""
    claims = merged_from_claims(after)
    out = {}
    hashes_after = None
    for x in dead:
        if x in claims:
            out[x] = (claims[x], "text")
            continue
        hx = _file_hashes(before[x])
        if not hx:
            continue
        if hashes_after is None:
            hashes_after = {n: _file_hashes(d, skip_skill_md=False) for n, d in after.items()}
        best = max(after, key=lambda n: (len(hx & hashes_after[n]), n), default=None)
        if best and hx & hashes_after[best]:
            out[x] = (best, "files")
    return out


def load_families(spec) -> dict:
    """spec: None, a {family: names (list or space-separated str)} dict, or 'index' (skills-index FAMILIES).
    Returns {skill: family}; the first family listing a skill wins."""
    if spec is None:
        return {}
    if spec == "index":
        sys.path.insert(0, str(SK / "skills-index"))
        import build_index
        spec = build_index.FAMILIES
    if not isinstance(spec, dict):
        raise TypeError("families must be a dict, 'index' or None")
    fam_of = {}
    for fam, names in spec.items():
        for n in (names.split() if isinstance(names, str) else names):
            fam_of.setdefault(n, fam)
    return fam_of


def wave_yield(before_root: Path, after_root: Path, families=None) -> dict:
    before, after = snapshot(before_root), snapshot(after_root)
    births = sorted(set(after) - set(before))
    deaths = sorted(set(before) - set(after))
    survivors = sorted(set(before) & set(after))
    merges = merge_targets(deaths, before, after)
    killed = [x for x in deaths if x not in merges]
    rep = {"before": len(before), "after": len(after), "births": births, "deaths": deaths,
           "survivors": survivors, "merges": {x: t for x, (t, _) in merges.items()},
           "merge_evidence": {x: e for x, (_, e) in merges.items()}, "killed": killed,
           "yield": len(survivors) / len(before) if before else None, "families": {}}
    fam_of = load_families(families)
    if fam_of:
        for x, (t, _) in merges.items():      # an unmapped absorbed skill counts in its host's family
            if x not in fam_of and t in fam_of:
                fam_of[x] = fam_of[t]
        fams = {}
        for n in set(before) | set(after):
            f = fams.setdefault(fam_of.get(n, "Other"), {"before": 0, "after": 0, "born": 0, "survived": 0,
                                                         "merged": 0, "killed": 0})
            f["before"] += n in before
            f["after"] += n in after
            f["born"] += n in births
            f["survived"] += n in survivors
            f["merged"] += n in merges
            f["killed"] += n in killed
        for f in fams.values():
            f["yield"] = f["survived"] / f["before"] if f["before"] else None
        rep["families"] = fams
    return rep


def _print(rep: dict) -> None:
    y = f"{rep['yield']:.0%}" if rep["yield"] is not None else "n/a"
    print(f"before {rep['before']}  after {rep['after']}  survived {len(rep['survivors'])}  yield {y}")
    print(f"births  {len(rep['births'])}: {', '.join(rep['births']) or '-'}")
    print(f"merged  {len(rep['merges'])}: " + (", ".join(f"{x}->{t}" for x, t in sorted(rep['merges'].items())) or "-"))
    print(f"killed  {len(rep['killed'])}: {', '.join(rep['killed']) or '-'}")
    if rep["families"]:
        print(f"\n{'family':42s} before after born merged killed yield")
        for fam, f in sorted(rep["families"].items(), key=lambda kv: -kv[1]["before"]):
            yy = f"{f['yield']:.0%}" if f["yield"] is not None else "new"
            print(f"{fam[:42]:42s} {f['before']:6d} {f['after']:5d} {f['born']:4d} {f['merged']:6d} "
                  f"{f['killed']:6d} {yy:>5s}")


def _selftest() -> bool:
    ok = {}
    tmp = Path(tempfile.mkdtemp(prefix="waveyield_"))
    try:
        def mk(root, name, body="", files=None):
            d = root / name
            d.mkdir(parents=True)
            (d / "SKILL.md").write_text(f"---\nname: {name}\ndescription: x\n---\n{body}\n", encoding="utf-8")
            for fn, txt in (files or {}).items():
                (d / fn).write_text(txt, encoding="utf-8")
        a, b = tmp / "before", tmp / "after"
        for n in ("keep", "partheno", "moved", "gone"):
            mk(a, n, files={"moved": {"tool.py": "print('unique moved tool')\n"}}.get(n))
        mk(b, "keep", body="## Single-parent variants (merged from partheno)")
        mk(b, "host", files={"tool.py": "print('unique moved tool')\n"})
        mk(b, "fresh")
        (b / "synced").mkdir()
        (b / "notaskill").mkdir()
        rep = wave_yield(a, b, families={"Fam A": "keep host", "Fam B": ["moved", "gone"]})
        ok["births are exactly the new folders (synced/ and SKILL.md-less dirs ignored)"] = \
            rep["births"] == ["fresh", "host"]
        ok["deaths are exactly the removed folders"] = rep["deaths"] == ["gone", "moved", "partheno"]
        ok["'(merged from X)' text maps X into the surviving skill"] = rep["merges"].get("partheno") == "keep"
        ok["a removed skill whose file now lives elsewhere is merged, by file hash"] = \
            rep["merges"].get("moved") == "host" and rep["merge_evidence"]["moved"] == "files"
        ok["a removed skill with no trace is killed, not merged"] = rep["killed"] == ["gone"]
        fa, fb = rep["families"]["Fam A"], rep["families"]["Fam B"]
        ok["per-family yield counts survivors over before; unmapped partheno inherits its host's family"] = (
            fa["yield"] == 0.5 and fa["merged"] == 1 and fb["yield"] == 0.0
            and rep["families"]["Other"]["born"] == 1)
        try:
            wave_yield(tmp / "no_such_root", b)
            ok["planted bad input: a missing root raises instead of reporting an empty wave"] = False
        except FileNotFoundError:
            ok["planted bad input: a missing root raises instead of reporting an empty wave"] = True
        try:
            load_families(42)
            ok["a non-dict family map is rejected"] = False
        except TypeError:
            ok["a non-dict family map is rejected"] = True
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    fams = None
    if "--families" in argv:
        i = argv.index("--families")
        fams = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    before = Path(argv[0])
    after = Path(argv[1]) if len(argv) > 1 else Path.home() / ".claude" / "skills"
    _print(wave_yield(before, after, families=fams))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
