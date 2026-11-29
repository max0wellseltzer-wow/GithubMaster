"""retire - take one skill out of the library safely by folding it into a host skill (backs the skill-retire skill;
the reverse of skill-foundry). Automates the hand fold of 2026-10-15/16 ("## X (merged from Y)" sections).

retire(old, host, root, archive_root, capability=None, dry_run=True) plans, and with dry_run=False performs:
  1. archive    copy root/<old> to archive_root/<date>_retired_<old> (never overwrites an archive)
  2. move       every file of old except SKILL.md into host, same relative name (refuses on any name collision)
  3. repoint    every whole-word mention of <old> in the library's SKILL.md and .py files -> <host> (each reported)
  4. section    append "## <capability> (merged from <old>)" + old's SKILL.md body (headings demoted) to host's SKILL.md
  5. describe   add old's distinctive trigger phrases + "(formerly <old>)" to host's one-line description, YAML-safe
  6. verify     skill-finder must route old's description to host at rank 1 (checked in memory BEFORE any write
                and again on disk after); a failed preflight refuses with nothing touched
  7. remove     delete root/<old>
dry_run (the default) prints every planned change and touches nothing.

    python retire.py OLD HOST [--root DIR] [--archive DIR] [--capability "..."] [--also DIR ...] [--outside-ok] [--apply]
    python retire.py --selftest
--also DIR (repeatable) also greps folders outside the library (a repo's tools/, .git/hooks, .claude/hooks) for the
old folder name: each hit is an OUTSIDE line, never edited; --apply refuses while any exist unless --outside-ok.
Exit 0 planned/done, 1 refused (collision, routing fails, unsafe description), 2 bad args.
"""
from __future__ import annotations

import datetime as dt
import re
import shutil
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "skill-finder"))
import find_skill  # noqa: E402

SKIP_DIRS = {"__pycache__", ".git"}


class Refused(Exception):
    pass


def _split(md: str):
    """(frontmatter lines, body) of a SKILL.md."""
    lines = md.splitlines()
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                return lines[: i + 1], "\n".join(lines[i + 1:])
    return [], md


def _desc(md: str) -> str:
    fm, _ = _split(md)
    for ln in fm:
        if ln.startswith("description:"):
            return ln.split(":", 1)[1].strip().strip("'\"")
    return ""


def yaml_safe(s: str) -> str:
    return re.sub(r"\s#", " no.", s.replace(": ", " - ")).rstrip(":").strip()


def triggers(old_desc: str, host_desc: str) -> list:
    """Old's distinctive phrases: its quoted asks, then its first clause; drop any the host already says."""
    cands = re.findall(r'"([^"]{3,80})"', old_desc)
    first = re.split(r"\. | - ", old_desc, maxsplit=1)[0].strip().rstrip(".")
    if first:
        cands.append(first[:160])
    low = host_desc.lower()
    out = []
    for c in cands:
        c = yaml_safe(c)
        if c and c.lower() not in low and c not in out:
            out.append(c)
    return out


def new_description(old: str, old_desc: str, host_desc: str) -> str:
    ph = triggers(old_desc, host_desc)
    add = f"Also (formerly {old}) - " + "; ".join(f'"{p}"' for p in ph) + "."
    m = re.search(r"\s(Pairs with .*)$", host_desc)
    d = (host_desc[: m.start()].rstrip() + " " + add + " " + m.group(1)) if m else (host_desc.rstrip() + " " + add)
    return yaml_safe(d)


def section(old: str, capability: str, old_md: str) -> str:
    _, body = _split(old_md)
    out = []
    for ln in body.strip("\n").splitlines():
        if re.match(r"#\s", ln):
            continue                                 # old's title line
        out.append("#" + ln if re.match(r"#{2,5}\s", ln) else ln)
    return f"\n\n## {capability} (merged from {old})\n\n" + "\n".join(out).strip("\n") + "\n"


def _route(skills: list, query: str):
    hit = find_skill.search(skills, query, top=3)
    return (hit[0]["name"] if hit else None), hit


def _library_without(root: Path, old: str, host: str, host_desc: str) -> list:
    sk = [s for s in find_skill.load(root) if s["name"] != old]
    for s in sk:
        if s["name"] == host:
            s["desc"] = host_desc
            s["toks"] = find_skill._tokens(host + " " + host_desc)
    return sk


def _files(d: Path) -> list:
    return [p for p in sorted(d.rglob("*")) if p.is_file() and not (set(p.relative_to(d).parts) & SKIP_DIRS)]


TEXT_SUFFIXES = {".py", ".sh", ".bat", ".cmd", ".ps1", ".json", ".jsonl", ".toml", ".yaml", ".yml", ".md", ".txt", ""}


def outside_refs(old: str, dirs) -> list:
    """(path, line, text) for each mention of the old folder name in files OUTSIDE the library (repo tools/, git
    hooks, settings). Read-only: these are never repointed, a person fixes them (they may be repo code that lands).
    2026-10-24 (transcript L11526): conflict-marker-gate was folded into precommit-bundle, but the repo's
    tools/landing_guard.py still loaded .claude/skills/conflict-marker-gate/marker_gate.py and the push failed."""
    word = re.compile(r"(?<![\w-])" + re.escape(old) + r"(?![\w-])")
    out = []
    for d in dirs:
        d = Path(d)
        files = [d] if d.is_file() else (_files(d) if d.is_dir() else [])
        for p in files:
            if p.suffix.lower() not in TEXT_SUFFIXES:
                continue
            try:
                text = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            for i, ln in enumerate(text.splitlines(), 1):
                if word.search(ln):
                    out.append((p, i, ln.strip()[:120]))
    return out


def retire(old: str, host: str, root, archive_root, capability: str | None = None, dry_run: bool = True,
           log=print, also=(), outside_ok: bool = False) -> dict:
    root, archive_root = Path(root), Path(archive_root)
    od, hd = root / old, root / host
    if old == host or not (od / "SKILL.md").is_file() or not (hd / "SKILL.md").is_file():
        raise ValueError(f"need two different skill folders with SKILL.md under {root}: {old!r}, {host!r}")
    old_md = (od / "SKILL.md").read_text(encoding="utf-8")
    host_md = (hd / "SKILL.md").read_text(encoding="utf-8")
    old_desc, host_desc = _desc(old_md), _desc(host_md)
    capability = yaml_safe(capability or old.replace("-", " ").capitalize())
    plan = []

    moves = [(p, hd / p.relative_to(od)) for p in _files(od) if p.name != "SKILL.md"]
    clash = [str(dst.relative_to(root)) for _, dst in moves if dst.exists()]
    if clash:
        raise Refused(f"name collision in {host}: {', '.join(clash)} - rename one first; nothing touched")
    new_desc = new_description(old, old_desc, host_desc)
    if ": " in new_desc or " #" in new_desc or "\n" in new_desc:
        raise Refused("new host description is not YAML-safe; nothing touched")
    top, hits = _route(_library_without(root, old, host, new_desc), old_desc)
    if top != host:
        raise Refused(f"preflight - old description would route to {top!r}, not {host!r} "
                      f"({[(h['name'], h['score']) for h in hits]}); nothing touched")

    stamp = dt.date.today().isoformat()
    arch = archive_root / f"{stamp}_retired_{old}"
    n = 2
    while arch.exists():
        arch, n = archive_root / f"{stamp}_retired_{old}_{n}", n + 1
    plan.append(f"ARCHIVE  {od} -> {arch}")
    plan += [f"MOVE     {old}/{s.relative_to(od).as_posix()} -> {host}/{d.relative_to(hd).as_posix()}" for s, d in moves]

    word = re.compile(r"(?<![\w-])" + re.escape(old) + r"(?![\w-])")
    refs = []                                         # (path as it will be after the move, line no, text)
    targets = [p for p in _files(root) if p.suffix in (".py",) or p.name == "SKILL.md"]
    targets = [p for p in targets if od not in p.parents] + [d for s, d in moves if s.suffix == ".py"]
    src_of = {d: s for s, d in moves}
    for p in targets:
        text = src_of.get(p, p).read_text(encoding="utf-8", errors="replace")
        for i, ln in enumerate(text.splitlines(), 1):
            if word.search(ln):
                refs.append((p, i, ln.strip()[:120]))
    plan += [f"REPOINT  {p.relative_to(root).as_posix()}:{i}  {t}" for p, i, t in refs]
    outside = outside_refs(old, also)
    plan += [f"OUTSIDE  {p.as_posix()}:{i}  {t}   (not repointed - fix by hand or land a repo change)"
             for p, i, t in outside]
    if outside and not dry_run and not outside_ok:
        raise Refused(f"{len(outside)} mention(s) of {old!r} outside the library (first: {outside[0][0]}:"
                      f"{outside[0][1]}) would break - fix them first or pass --outside-ok; nothing touched")
    plan.append(f"SECTION  {host}/SKILL.md += '## {capability} (merged from {old})'")
    plan.append(f"DESCRIBE {host} += {new_desc[len(host_desc.split(' Pairs with ')[0]):][:200]!r}")
    plan.append(f"VERIFY   preflight ok - old description routes to {host} at rank 1")
    plan.append(f"REMOVE   {od}")
    res = {"plan": plan, "refs": [(str(p), i) for p, i, _ in refs], "archive": str(arch), "new_desc": new_desc,
           "verified": None, "done": False, "outside": [(str(p), i) for p, i, _ in outside]}
    if dry_run:
        for ln in plan:
            log("[dry run] " + ln)
        return res

    archive_root.mkdir(parents=True, exist_ok=True)
    shutil.copytree(od, arch, ignore=shutil.ignore_patterns(*SKIP_DIRS))
    for s, d in moves:
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(s), str(d))
    for p in sorted({p for p, _, _ in refs}):
        t = p.read_text(encoding="utf-8")
        p.write_text(word.sub(host, t), encoding="utf-8")
    md = (hd / "SKILL.md").read_text(encoding="utf-8")
    fm, body = _split(md)
    fm = [("description: " + new_desc) if ln.startswith("description:") else ln for ln in fm]
    (hd / "SKILL.md").write_text("\n".join(fm) + "\n" + body.rstrip("\n") + section(old, capability, old_md),
                                 encoding="utf-8")
    top, hits = _route(_library_without(root, old, host, _desc((hd / "SKILL.md").read_text(encoding="utf-8"))),
                       old_desc)
    res["verified"] = top == host
    if not res["verified"]:
        log(f"VERIFY FAILED: old description routes to {top!r}; {od} kept, archive at {arch}")
        return res
    shutil.rmtree(od)
    res["done"] = True
    for ln in plan:
        log("[done] " + ln)
    return res


def _selftest() -> bool:
    import hashlib
    import subprocess
    import tempfile
    ok = {}

    def snap(d: Path) -> str:
        h = hashlib.sha256()
        for p in _files(d):
            h.update(str(p.relative_to(d)).encode() + p.read_bytes())
        return h.hexdigest()

    def mk(root, name, desc, files=None, body="\n# t\n\nbody\n"):
        d = root / name
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {desc}\n---\n{body}", encoding="utf-8")
        for fn, src in (files or {}).items():
            (d / fn).write_text(src, encoding="utf-8")

    tool = ("import sys\ndef main(a):\n    print('PASS tide ok')\n    return 0\n"
            "if __name__ == '__main__':\n    sys.exit(main(sys.argv[1:]))\n")
    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        root, arch = t / "skills", t / "archive"
        mk(root, "tide-clock", 'Predict harbour tide heights from lunar phase. Use this whenever Max asks "when is '
           'high water?". Pairs with harbour-kit.', {"tide.py": tool},
           "\n# tide-clock\n\n## Procedure\nrun tide.py\n")
        mk(root, "harbour-kit", "Plan berths and moorings for a small harbour. Use this whenever Max asks about "
           "berths. Pairs with sailor-log.", {"harbour.py": tool})
        mk(root, "sailor-log", "Keep a voyage log. Use this whenever Max logs a trip. Pairs with tide-clock.",
           {"log.py": 'SK = None\nSIB = "tide-clock"\nOTHER = "tide-clock-pro"\n'})
        mk(root, "bread", "Bake sourdough loaves. Use this whenever Max bakes.")
        before = snap(t)
        r = retire("tide-clock", "harbour-kit", root, arch, log=lambda *_: None)
        ok["dry run touches nothing and plans archive, move, repoint, section, describe, remove"] = (
            snap(t) == before and all(any(p.startswith(k) for p in r["plan"])
                                      for k in ("ARCHIVE", "MOVE", "REPOINT", "SECTION", "DESCRIBE", "REMOVE")))
        ok["each reference is reported (SKILL.md + .py), tide-clock-pro is not a match"] = len(r["refs"]) == 2
        r = retire("tide-clock", "harbour-kit", root, arch, capability="Tide heights", dry_run=False, log=lambda *_: None)
        hk = root / "harbour-kit"
        md = (hk / "SKILL.md").read_text(encoding="utf-8")
        ok["old folder removed, archive copy kept, tool moved under its own name"] = (
            r["done"] and not (root / "tide-clock").exists() and (Path(r["archive"]) / "SKILL.md").exists()
            and (hk / "tide.py").exists())
        d = _desc(md)
        ok["host gains '## Tide heights (merged from tide-clock)' + a YAML-safe description with old's triggers"] = (
            "## Tide heights (merged from tide-clock)" in md and "### Procedure" in md and ": " not in d
            and " #" not in d and "when is high water?" in d and d.rstrip().endswith("Pairs with sailor-log."))
        log_py = (root / "sailor-log" / "log.py").read_text(encoding="utf-8")
        ok["references repointed to the host, near-names left alone"] = (
            "Pairs with harbour-kit." in (root / "sailor-log" / "SKILL.md").read_text(encoding="utf-8")
            and 'SIB = "harbour-kit"' in log_py and 'OTHER = "tide-clock-pro"' in log_py)
        ok["skill-finder routes the old description to the host at rank 1 (verified on disk)"] = r["verified"] is True
        p = subprocess.run([sys.executable, "-B", str(hk / "tide.py")], capture_output=True, text=True, cwd=td)
        ok["moved tool keeps its file name and CLI"] = p.returncode == 0 and "tide ok" in p.stdout
        mk(root, "old-dup", "Duplicate harbour planner. Use this whenever Max dups.", {"harbour.py": "x = 1\n"})
        before = snap(t)
        try:
            retire("old-dup", "harbour-kit", root, arch, dry_run=False, log=lambda *_: None)
            ok["planted name collision (harbour.py) refuses with nothing touched"] = False
        except Refused:
            ok["planted name collision (harbour.py) refuses with nothing touched"] = snap(t) == before
        mk(root, "alpha-beta", "alpha beta gamma delta. Use this whenever Max greeks.")
        mk(root, "zz-old", "alpha beta gamma. Use this whenever Max greeks.")
        before = snap(t)
        try:
            retire("zz-old", "bread", root, arch, dry_run=False, log=lambda *_: None)
            ok["routing preflight fails (a sibling owns the words) -> refused, nothing touched"] = False
        except Refused:
            ok["routing preflight fails (a sibling owns the words) -> refused, nothing touched"] = snap(t) == before
        # 2026-10-24 L11526: a repo tool outside the library still names the old folder
        repo_tools = t / "repo" / "tools"
        repo_tools.mkdir(parents=True)
        (repo_tools / "landing_guard.py").write_text(
            'GATE = ROOT / ".claude" / "skills" / "bread" / "gate.py"\nNEAR = "bread-pro"\n', encoding="utf-8")
        mk(root, "bakery", "Bake sourdough loaves and run a bakery. Use this whenever Max bakes or sells bread.")
        r = retire("bread", "bakery", root, arch, log=lambda *_: None, also=[repo_tools])
        ok["a mention outside the library is listed as OUTSIDE in the dry run (near-name ignored)"] = (
            r["outside"] == [(str(repo_tools / "landing_guard.py"), 1)]
            and any(p.startswith("OUTSIDE") for p in r["plan"]))
        before = snap(t)
        try:
            retire("bread", "bakery", root, arch, dry_run=False, log=lambda *_: None, also=[repo_tools])
            ok["planted outside reference refuses --apply with nothing touched"] = False
        except Refused:
            ok["planted outside reference refuses --apply with nothing touched"] = snap(t) == before
        try:
            retire("bread", "bread", root, arch, log=lambda *_: None)
            ok["old == host is bad input"] = False
        except ValueError:
            ok["old == host is bad input"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    pos, opt, apply_, also, outside_ok = [], {}, False, [], False
    it = iter(argv)
    for a in it:
        if a == "--apply":
            apply_ = True
        elif a == "--outside-ok":
            outside_ok = True
        elif a == "--also":
            also.append(next(it, ""))
        elif a in ("--root", "--archive", "--capability"):
            opt[a] = next(it, "")
        elif a.startswith("--"):
            print(f"unknown argument {a}", file=sys.stderr)
            return 2
        else:
            pos.append(a)
    if len(pos) != 2:
        print("usage: retire.py OLD HOST [--root DIR] [--archive DIR] [--capability TEXT] [--also DIR ...] "
              "[--outside-ok] [--apply]", file=sys.stderr)
        return 2
    root = Path(opt.get("--root") or SK)
    try:
        r = retire(pos[0], pos[1], root, Path(opt.get("--archive") or root.parent / "skills_archive"),
                   opt.get("--capability"), dry_run=not apply_, also=[a for a in also if a], outside_ok=outside_ok)
    except ValueError as e:
        print(f"bad input: {e}", file=sys.stderr)
        return 2
    except Refused as e:
        print(f"REFUSED: {e}")
        return 1
    return 0 if (not apply_ or r["done"]) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
