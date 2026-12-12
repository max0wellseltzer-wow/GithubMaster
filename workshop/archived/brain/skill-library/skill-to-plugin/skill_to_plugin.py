"""Package one skill folder as an installable Claude Code plugin (a one-plugin marketplace). Nothing is published.

  python skill_to_plugin.py SKILL_DIR OUT_DIR [--name NAME] [--version 0.1.0] [--owner NAME]
                            [--exclude GLOB ...] [--include GLOB ...] [--license SPDX] [--no-validate]
  python skill_to_plugin.py --selftest

Layout written (the one skill-maestro-workspace/package_plugin.py used, same as typesafe-ai/skills):
  OUT/.claude-plugin/marketplace.json   OUT/.claude-plugin/plugin.json   OUT/skills/<name>/...   OUT/README.md
Excluded by default (and listed): state/, ledgers and chains, __pycache__ and tool caches, *.pyc, HISTORY files,
logs, .env files, lock files, personal notes (MAX_*, *personal*). --include GLOB brings one back; --exclude adds one.
Then: secret/email scan over everything written (staged-secret-scan's scanner when importable) and
`claude plugin validate OUT` when the claude CLI is on PATH.
Exit: 0 built and clean, 2 refused (OUT exists, no SKILL.md), 3 built but secret findings or validate failed.
"""
from __future__ import annotations

import fnmatch
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

DEFAULT_EXCLUDE = ["state/*", "state", "*ledger*", "*.chain.jsonl", "__pycache__", "*/__pycache__/*",
                   "__pycache__/*", "*.pyc", ".ruff_cache*", ".pytest_cache*", "*/.ruff_cache/*", "*/.pytest_cache/*",
                   "HISTORY*", "*/HISTORY*", "*.log", ".env*", "*.lock.json", "MAX_*", "*/MAX_*", "*personal*",
                   ".git", ".git/*", "*.bak", "*.tmp"]


def frontmatter(skill_md: Path) -> dict:
    text = skill_md.read_text(encoding="utf-8-sig")
    m = re.match(r"---\s*\n(.*?)\n---", text, re.S)
    out = {}
    for line in (m.group(1).splitlines() if m else []):
        k, sep, v = line.partition(":")
        if sep and k.strip() in ("name", "description"):
            out[k.strip()] = v.strip()
    return out


def excluded(rel: str, excl: list[str], incl: list[str]) -> str | None:
    if any(fnmatch.fnmatch(rel, g) for g in incl):
        return None
    parts = rel.split("/")
    for g in excl:
        if fnmatch.fnmatch(rel, g) or any(fnmatch.fnmatch(p, g) for p in parts):
            return g
    return None


def scanner():
    here = Path(__file__).resolve().parent.parent / "staged-secret-scan"
    try:
        sys.path.insert(0, str(here))
        import staged_scan  # noqa: PLC0415
        return staged_scan.scan_text, "staged-secret-scan"
    except Exception:   # fallback: emails and the most common key shapes only
        email = re.compile(r"(?<![\w.+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}\b")
        key = re.compile(r"\b(?:sk-[A-Za-z0-9_\-]{24,}|gh[pousr]_[A-Za-z0-9]{36,})")

        def scan_text(name, text):
            return [(name, i, code, m.group(0)[:2] + "***") for i, line in enumerate(text.splitlines(), 1)
                    for code, rx in (("EMAIL", email), ("KEY", key)) for m in rx.finditer(line)
                    if not m.group(0).lower().endswith(("example.com", "example.org"))]
        return scan_text, "built-in fallback"
    finally:
        if sys.path and sys.path[0] == str(here):
            sys.path.pop(0)


ROOT_REF = re.compile(r"parents\[1\]|\.parent\.parent\b")
QUOTED = re.compile(r"""["']([a-z0-9][a-z0-9-]*)["']""")
JOIN = re.compile(r"""/\s*["']([a-z0-9][a-z0-9-]*)["']""")                 # SK / "pov-core"
LOOP = re.compile(r"""for\s+(\w+)\s+in\s+[(\[]([^)\]]*)[)\]]""")          # for _s in ("a", "b"): ... SK / _s
IMPORT = re.compile(r"^\s*(?:from\s+([A-Za-z_]\w*)[\w.]*\s+import|import\s+([A-Za-z_]\w*))", re.MULTILINE)


def siblings(src: Path, shipped: list[str]) -> dict[str, list[str]]:
    """The sibling skills each shipped .py file needs from the library around it, which a one-skill plugin does not
    ship: in a file that reaches the library root (`parents[1]`, `.parent.parent`), a skill joined to a path
    (`SK / "pov-core"`) or looped over and joined (`for _s in ("a", "b"): ... SK / _s`), the library's way of
    putting a sibling on sys.path; and a module imported that only a sibling folder holds. A skill name that is
    only a word in quotes ("momentum" as a signal) is not a dependency.
    Installed alone, such a plugin builds and validates, then fails on its first import."""
    lib = src.parent
    names = {d.name for d in lib.iterdir() if d.is_dir() and d != src and (d / "SKILL.md").is_file()}
    own = {p.stem for p in src.rglob("*.py")}
    mods: dict[str, str] = {}
    for n in sorted(names):
        for p in sorted((lib / n).glob("*.py")):
            mods.setdefault(p.stem, n)
    out: dict[str, list[str]] = {}
    for rel in shipped:
        if not rel.endswith(".py"):
            continue
        text = (src / rel).read_text(encoding="utf-8", errors="replace")
        need: set[str] = set()
        if ROOT_REF.search(text):
            need |= {q for q in JOIN.findall(text) if q in names}
            for var, items in LOOP.findall(text):
                if re.search(rf"/\s*{re.escape(var)}\b", text):
                    need |= {q for q in QUOTED.findall(items) if q in names}
        need |= {mods[m] for pair in IMPORT.findall(text) for m in pair if m and m in mods and m not in own}
        if need:
            out[rel] = sorted(need)
    return out


def build(src: Path, out: Path, name: str | None = None, version: str = "0.1.0", owner: str = "OWNER",
          exclude: list[str] | None = None, include: list[str] | None = None, validate: bool = True,
          license: str | None = None) -> dict:
    if out.exists():
        return {"refused": f"{out} exists: pick a new folder (never overwritten)"}
    if not (src / "SKILL.md").is_file():
        return {"refused": f"{src} has no SKILL.md"}
    fm = frontmatter(src / "SKILL.md")
    name = name or fm.get("name") or src.name
    desc = fm.get("description", "")
    excl = DEFAULT_EXCLUDE + list(exclude or [])
    shipped, dropped = [], []
    dst = out / "skills" / name
    for p in sorted(src.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(src).as_posix()
        why = excluded(rel, excl, list(include or []))
        if why:
            dropped.append((rel, why))
            continue
        (dst / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dst / rel)
        shipped.append(rel)
    meta = {"name": name, "version": version, "description": desc}
    (out / ".claude-plugin").mkdir(parents=True)
    (out / ".claude-plugin" / "plugin.json").write_text(json.dumps(
        {**meta, "author": {"name": owner}, **({"license": license} if license else {})}, indent=2), encoding="utf-8")
    (out / ".claude-plugin" / "marketplace.json").write_text(json.dumps(
        {"name": name, "description": desc, "owner": {"name": owner},
         "plugins": [{"name": name, "description": desc, "source": "./"}]}, indent=2), encoding="utf-8")
    (out / "README.md").write_text(f"# {name}\n\n{desc}\n\n## Install\n\n```\nclaude plugin marketplace add "
                                   f"<owner>/<repo>\nclaude plugin install {name}@{name}\n```\n\nStart with "
                                   f"`skills/{name}/SKILL.md`.\n", encoding="utf-8")
    scan, scan_name = scanner()
    findings = []
    for p in sorted(out.rglob("*")):
        if p.is_file():
            try:
                text = p.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            findings += scan(p.relative_to(out).as_posix(), text)
    res = {"name": name, "out": str(out), "shipped": shipped, "excluded": dropped, "scanner": scan_name,
           "findings": findings, "siblings": siblings(src, shipped), "validate": None}
    exe = shutil.which("claude")
    if validate and exe:
        p = subprocess.run([exe, "plugin", "validate", str(out)], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=120)
        res["validate"] = {"rc": p.returncode, "output": (p.stdout + p.stderr).strip()}
    elif validate:
        res["validate"] = {"rc": None, "output": "claude CLI not on PATH: validate skipped"}
    return res


def report(res: dict) -> int:
    if "refused" in res:
        print("REFUSED:", res["refused"])
        return 2
    print(f"BUILT {res['name']} -> {res['out']}  shipped {len(res['shipped'])} file(s)")
    for rel, why in res["excluded"]:
        print(f"  excluded {rel}  ({why})")
    print(f"SCAN ({res['scanner']}): {len(res['findings'])} finding(s)")
    for f in res["findings"]:
        print("  ", *f)
    sib = res.get("siblings") or {}
    if sib:
        print(f"NEEDS SIBLING SKILLS (not shipped): {', '.join(sorted({n for ns in sib.values() for n in ns}))}")
        for rel, ns in sib.items():
            print(f"  {rel} -> {', '.join(ns)}")
        print("  installed alone it fails on its first import: ship each sibling too, or copy what it uses in")
    v = res["validate"]
    if v:
        print(f"VALIDATE rc={v['rc']}:", v["output"])
    bad = res["findings"] or sib or (v and v["rc"] not in (0, None))
    return 3 if bad else 0


def _selftest() -> bool:
    ok = True

    def check(label, cond):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + label)
        ok &= bool(cond)

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        d = Path(td)
        s = d / "fake-skill"
        for rel, body in {"SKILL.md": "---\nname: fake-skill\ndescription: A fake skill. Use this whenever testing.\n"
                                      "---\n# fake\n",
                          "tool.py": "print('hi')\n", "refs/notes.md": "notes\n", "state/run.json": "{}\n",
                          "tool_ledger.jsonl": "{}\n", "__pycache__/tool.cpython-313.pyc": "x",
                          "HISTORY_2026.md": "log\n", "MAX_notes.md": "private\n"}.items():
            (s / rel).parent.mkdir(parents=True, exist_ok=True)
            (s / rel).write_text(body, encoding="utf-8")
        r = build(s, d / "out1", validate=False)
        check("shipped exactly SKILL.md, tool.py, refs/notes.md",
              sorted(r["shipped"]) == ["SKILL.md", "refs/notes.md", "tool.py"])
        check("excluded state, ledger, pycache, HISTORY, MAX_ (5 listed)", len(r["excluded"]) == 5)
        mk = json.loads((d / "out1/.claude-plugin/marketplace.json").read_text(encoding="utf-8"))
        pj = json.loads((d / "out1/.claude-plugin/plugin.json").read_text(encoding="utf-8"))
        check("marketplace + plugin.json carry name and description",
              mk["plugins"][0]["name"] == "fake-skill" and pj["description"].startswith("A fake skill"))
        check("skill copied under skills/<name>/", (d / "out1/skills/fake-skill/SKILL.md").is_file())
        check("clean build has no findings", r["findings"] == [] and report(r) == 0)
        check("refuses an existing OUT_DIR", "refused" in build(s, d / "out1", validate=False))
        r2 = build(s, d / "out2", include=["MAX_*"], validate=False)
        check("--include brings one file back", "MAX_notes.md" in r2["shipped"])
        (s / "refs/contact.md").write_text("mail " + "jane.doe" + "@" + "realmail" + ".net\n", encoding="utf-8")
        r3 = build(s, d / "out3", validate=False)
        check("planted email is found and exit is 3", any(f[2] == "EMAIL" for f in r3["findings"]) and report(r3) == 3)
        r4 = build(s, d / "out4", exclude=["refs"], validate=False)
        check("--exclude drops a folder", not any(x.startswith("refs/") for x in r4["shipped"]))
        check("refuses a folder with no SKILL.md", "refused" in build(d / "out1", d / "out5", validate=False))
        h = d / "helper-skill"
        h.mkdir()
        (h / "SKILL.md").write_text("---\nname: helper-skill\ndescription: x\n---\n", encoding="utf-8")
        (h / "helper_mod.py").write_text("def f():\n    return 1\n", encoding="utf-8")
        check("a clean skill names no sibling", build(s, d / "out6", exclude=["refs"], validate=False)["siblings"] == {})
        (s / "uses.py").write_text('SK = Path(__file__).resolve().parents[1]\nsys.path.insert(0, str(SK / "helper-skill"'
                                   '))\nfrom helper_mod import f\n', encoding="utf-8")
        r7 = build(s, d / "out7", exclude=["refs"], validate=False)
        check("a sibling loaded through the library root is named, and exit is 3",
              r7["siblings"] == {"uses.py": ["helper-skill"]} and report(r7) == 3)
        (s / "uses.py").write_text("from helper_mod import f\n", encoding="utf-8")
        (s / "uses.py").write_text('SK = Path(__file__).resolve().parents[1]\nKIND = "helper-skill"\n', encoding="utf-8")
        check("a skill's name as a plain word is not a dependency",
              build(s, d / "out9", exclude=["refs"], validate=False)["siblings"] == {})
        (s / "uses.py").write_text('SK = Path(__file__).resolve().parents[1]\nfor _s in ("helper-skill",):\n'
                                   '    sys.path.insert(0, str(SK / _s))\n', encoding="utf-8")
        check("a sibling looped over and joined is named",
              build(s, d / "out10", exclude=["refs"], validate=False)["siblings"] == {"uses.py": ["helper-skill"]})
        (s / "uses.py").write_text("from helper_mod import f\n", encoding="utf-8")
        check("an import of a module only a sibling holds is named too",
              build(s, d / "out8", exclude=["refs"], validate=False)["siblings"] == {"uses.py": ["helper-skill"]})
    print("SELFTEST", "PASSED" if ok else "FAILED")
    return ok


def main(argv: list[str]) -> int:
    try:
        sys.stdout.reconfigure(errors="replace")      # cp1252 console vs validate's check marks
    except (AttributeError, ValueError):
        pass
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--selftest":
        return 0 if _selftest() else 1
    pos, opts = [], {"--exclude": [], "--include": []}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("--exclude", "--include"):
            opts[a].append(argv[i + 1])
            i += 2
        elif a in ("--name", "--version", "--owner", "--license"):
            opts[a] = argv[i + 1]
            i += 2
        elif a == "--no-validate":
            opts[a] = True
            i += 1
        else:
            pos.append(a)
            i += 1
    if len(pos) != 2:
        print(__doc__)
        return 2
    return report(build(Path(pos[0]), Path(pos[1]), opts.get("--name"), opts.get("--version", "0.1.0"),
                        opts.get("--owner", "OWNER"), opts["--exclude"], opts["--include"],
                        not opts.get("--no-validate"), opts.get("--license")))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
