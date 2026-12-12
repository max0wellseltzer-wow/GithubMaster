"""The parasite's only organ: brain_5 reads its hosts' memory live and keeps none of its own.

Hosts: <project>/errata.md (one entry per mistake: "- E<n> [CLASS] date: what, where, fix") and <project>/tests.json
({"checks": [{"id", "test", "status"}]}). Nothing is cached, copied or written.

Usage:
  host.py hosts                      which projects carry both host files in this checkout
  host.py render <project>           errata count, test count, tests not passing, newest erratum
  host.py ask <project> <words>      errata entries and test ids whose text holds the words, quoted with file:line
  host.py --selftest
Absent or empty host: prints NO HOST and exits 2. It never fills a gap from memory.
"""
from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENTRY = re.compile(r"^- (E\d+) \[([A-Z-]+)\] (\d{4}-\d{2}-\d{2}): ?(.*)")


def hosts(root: Path = ROOT) -> list[str]:
    return sorted(p.name for p in root.iterdir() if p.is_dir() and (p / "errata.md").is_file() and (p / "tests.json").is_file()
                  and (p / "errata.md").stat().st_size and (p / "tests.json").stat().st_size)


def errata(project: str, root: Path = ROOT) -> list[dict]:
    f = root / project / "errata.md"
    if not f.is_file() or not f.stat().st_size:
        return []
    out = []
    for i, line in enumerate(f.read_text(encoding="utf8", errors="replace").splitlines(), 1):
        m = ENTRY.match(line)
        if m:
            out.append({"id": m.group(1), "cls": m.group(2), "date": m.group(3), "text": m.group(4), "line": i})
        elif out and line.startswith("  ") and line.strip():
            out[-1]["text"] += " " + line.strip()
    return out


def tests(project: str, root: Path = ROOT) -> list[dict]:
    f = root / project / "tests.json"
    if not f.is_file() or not f.stat().st_size:
        return []
    try:
        return list(json.loads(f.read_text(encoding="utf8")).get("checks", []))
    except ValueError:
        return []


def render(project: str, root: Path = ROOT) -> list[str]:
    e, t = errata(project, root), tests(project, root)
    if not e and not t:
        return ["NO HOST"]
    bad = [c for c in t if c.get("status") != "passing"]
    out = [f"{project}: {len(e)} errata, {len(t)} registered tests, {len(bad)} not passing"]
    if e:
        n = e[-1]
        out.append(f"newest erratum {n['id']} [{n['cls']}] {n['date']} {project}/errata.md:{n['line']}: {n['text'][:120]}")
    if not e:
        out.append(f"finding about the host: {project} records no mistakes at all")
    for c in bad[:5]:
        out.append(f"not passing: {c.get('id')} ({c.get('status')})")
    return out


def ask(project: str, words: list[str], root: Path = ROOT) -> list[str]:
    e, t = errata(project, root), tests(project, root)
    if not e and not t:
        return ["NO HOST"]
    ws = [w.lower() for w in words if w]
    hit = lambda s: all(w in s.lower() for w in ws)  # noqa: E731
    out = [f"{project}/errata.md:{x['line']} {x['id']} [{x['cls']}] {x['text'][:140]}" for x in e if hit(x["id"] + " " + x["text"])]
    out += [f"{project}/tests.json {c.get('id')} {c.get('status')}" for c in t if hit(json.dumps(c))]
    return out[:12] or ["(the host says nothing about that)"]


def _selftest() -> bool:
    ok = {}
    with tempfile.TemporaryDirectory() as d:
        r = Path(d); (r / "p").mkdir(); (r / "q").mkdir()
        (r / "p" / "errata.md").write_text("# errata\n- E1 [DOC] 2026-10-15: fee was wrong,\n  fixed to 0.80%.\n- E2 [CRASH] 2026-10-16: loader crashed.\n", encoding="utf8")
        (r / "p" / "tests.json").write_text(json.dumps({"checks": [{"id": "t_fee", "test": "t.py::t_fee", "status": "passing"},
                                                                    {"id": "t_x", "test": "t.py::t_x", "status": "skipped"}]}), encoding="utf8")
        (r / "q" / "errata.md").write_text("", encoding="utf8")
        ok["hosts lists only projects with both files non-empty"] = hosts(r) == ["p"]
        ok["render counts errata, tests and not-passing"] = render("p", r)[0] == "p: 2 errata, 2 registered tests, 1 not passing"
        ok["continuation lines join the entry"] = "0.80%" in errata("p", r)[0]["text"]
        ok["ask quotes the erratum with file:line"] = ask("p", ["fee"], r)[0].startswith("p/errata.md:2 E1")
        ok["an absent host is NO HOST, never filled in"] = render("q", r) == ["NO HOST"] and ask("zz", ["x"], r) == ["NO HOST"]
        ok["nothing was written to a host"] = sorted(x.name for x in (r / "p").iterdir()) == ["errata.md", "tests.json"]
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"{sum(ok.values())}/{len(ok)}")
    return all(ok.values())


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return 0 if _selftest() else 1
    cmd = argv[0] if argv else "hosts"
    if cmd == "hosts":
        print("\n".join(hosts()) or "NO HOST")
        return 0
    if len(argv) < 2:
        print(__doc__.strip().splitlines()[0]); return 2
    lines = render(argv[1]) if cmd == "render" else ask(argv[1], argv[2:])
    print("\n".join(lines))
    return 2 if lines == ["NO HOST"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
