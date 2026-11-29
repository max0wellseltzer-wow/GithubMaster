"""digest_cards - short, sha-stamped maps of the files sessions read most, so a session can jump to the right lines.

  top    rank files by how often sessions Read them x their size (the tokens those reads cost)
  build  write a card for each of the top N: path, size, lines, sha, and the map - markdown headings, python
         def/class, JSON top-level keys - each with its line number, plus the Read call for each section
  check  re-hash every card's file: OK, STALE (file changed; rebuild before trusting the card) or GONE

Cards live in ./cards/<name>.md beside this script. Files that may hold secrets are never opened: anything under
C:\\Users\\Max\\Private, .env, *.key, *secret*, *credential*, *token* names.

    python digest_cards.py top [--days 14] [-n 15]
    python digest_cards.py build [--days 14] [-n 10] | check
    python digest_cards.py --selftest
Stdlib only.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

PROJECTS = Path.home() / ".claude" / "projects"
CARDS = Path(__file__).resolve().parent / "cards"
SECRET = re.compile(r"[\\/]Users[\\/]Max[\\/]Private([\\/]|$)|\.env$|\.key$|secret|credential|token", re.I)
EPHEMERAL = re.compile(r"\\AppData\\Local\\Temp\\|\\\.claude\\jobs\\|\\scratchpad\\", re.I)  # gone tomorrow: no card
BINARY = {".png", ".jpg", ".jpeg", ".gif", ".pdf", ".zip", ".exe", ".dll", ".pyc", ".ipynb"}
HEAD = re.compile(r"^(#{1,4})\s+(.+)")
PYDEF = re.compile(r"^(class|def|async def)\s+(\w+)")
ROWID = re.compile(r"^\|\s*([A-Z]{1,4}\d+[a-z]?)\s*\|")


def norm(p: str) -> str:
    p = p.replace("/", "\\")
    if re.match(r"^\\[a-zA-Z]\\", p):  # /c/Autotrade -> C:\Autotrade
        p = p[1].upper() + ":" + p[2:]
    return p[0].upper() + p[1:] if len(p) > 1 and p[1] == ":" else p


def reads(days: float) -> Counter:
    cutoff, n = time.time() - days * 86400, Counter()
    for f in PROJECTS.glob("*/*.jsonl"):
        if f.stat().st_mtime < cutoff:
            continue
        for line in f.open(encoding="utf-8", errors="replace"):
            if '"name":"Read"' not in line.replace(" ", ""):
                continue
            try:
                c = (json.loads(line).get("message") or {}).get("content")
            except ValueError:
                continue
            for b in c if isinstance(c, list) else []:
                if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "Read":
                    p = (b.get("input") or {}).get("file_path")
                    if p:
                        n[norm(p)] += 1
    return n


def ranked(days: float) -> list:
    out = []
    for p, k in reads(days).items():
        f = Path(p)
        if SECRET.search(p) or EPHEMERAL.search(p) or f.suffix.lower() in BINARY or not f.is_file():
            continue
        out.append((k * f.stat().st_size, k, f.stat().st_size, p))
    return sorted(out, reverse=True)


def card(path: Path) -> str:
    raw = path.read_bytes()
    text = raw.decode("utf-8", "replace")
    lines = text.splitlines()
    sha = hashlib.sha256(raw).hexdigest()[:12]
    rows = []
    if path.suffix.lower() == ".json":
        try:
            keys = list(json.loads(text)) if text.strip().startswith("{") else []
        except ValueError:
            keys = []
        for k in keys[:40]:
            ln = next((i + 1 for i, s in enumerate(lines) if s.lstrip().startswith(f'"{k}"')), 0)
            rows.append((ln, f"key {k}"))
    elif path.suffix.lower() in (".md", ".txt", ""):
        heads = [(i + 1, len(m.group(1)), m.group(2)[:90]) for i, s in enumerate(lines) if (m := HEAD.match(s))]
        while len(heads) > 60 and len({d for _, d, _ in heads}) > 1:  # too many: drop the deepest level, not the tail
            heads = [h for h in heads if h[1] < max(d for _, d, _ in heads)]
        rows = [(ln, "  " * (d - 1) + t) for ln, d, t in heads[:60]]
        ids = [(i + 1, m.group(1)) for i, s in enumerate(lines) if (m := ROWID.match(s))]
        if len(ids) >= 10:  # a decision table (| D5 | ...): headings alone do not map it, so map the ids in ranges
            step = -(-len(ids) // 40)
            rows += [(ids[j][0], f"rows {ids[j][1]}..{ids[min(j + step, len(ids)) - 1][1]}")
                     for j in range(0, len(ids), step)]
            rows.sort()
    else:
        rows = [(i + 1, m.group(1) + " " + m.group(2)) for i, s in enumerate(lines) if (m := PYDEF.match(s))][:60]
    out = [f"# card: {path.name}", f"path: {path}", f"sha: {sha}", f"bytes: {len(raw)}  lines: {len(lines)}",
           f"built: {time.strftime('%Y-%m-%d %H:%M')}", "", "## map (line: section; read a section with Read offset/limit)"]
    for j, (ln, label) in enumerate(rows):
        end = rows[j + 1][0] - 1 if j + 1 < len(rows) else len(lines)
        out.append(f"{ln:>5}-{end:<5} {label}")
    if not rows:
        out.append("(no headings, defs or keys found: grep it instead)")
    return "\n".join(out) + "\n"


def slug(p: str) -> str:
    return re.sub(r"[^\w.-]+", "_", p.replace(":", ""))[-90:] + ".md"


def check(folder: Path) -> list:
    out = []
    for c in sorted(folder.glob("*.md")):
        meta = dict(l.split(": ", 1) for l in c.read_text(encoding="utf-8").splitlines()[1:3] if ": " in l)
        f = Path(meta.get("path", ""))
        if not f.is_file():
            out.append(("GONE", c.name, str(f)))
        else:
            now = hashlib.sha256(f.read_bytes()).hexdigest()[:12]
            out.append(("OK" if now == meta.get("sha") else "STALE", c.name, str(f)))
    return out


def _selftest() -> bool:
    ok = {}
    ok["/c/ path normalized"] = norm("/c/Autotrade/PLAN.md") == "C:\\Autotrade\\PLAN.md"
    ok["Private folder never opened"] = bool(SECRET.search("C:\\Users\\Max\\Private\\seed.txt"))
    ok["ordinary file allowed"] = not SECRET.search("C:\\Autotrade\\DECISIONS.md")
    ok["scratchpad files get no card"] = bool(EPHEMERAL.search("C:\\Users\\Max\\AppData\\Local\\Temp\\claude\\x\\scratchpad\\a.md"))
    with tempfile.TemporaryDirectory() as td:
        md = Path(td) / "D.md"
        md.write_text("# Top\ntext\n## Part A\nmore\n## Part B\nend\n", encoding="utf-8")
        cd = card(md)
        ok["headings mapped with ranges"] = bool(re.search(r"3-4 +Part A", cd) and re.search(r"5-6 +Part B", cd))
        js = Path(td) / "s.json"
        js.write_text('{\n  "permissions": {},\n  "hooks": {}\n}\n', encoding="utf-8")
        ok["json keys mapped"] = "key permissions" in card(js) and "key hooks" in card(js)
        py = Path(td) / "m.py"
        py.write_text("import x\n\ndef run():\n    pass\n\nclass K:\n    pass\n", encoding="utf-8")
        ok["python defs mapped"] = "def run" in card(py) and "class K" in card(py)
        dt = Path(td) / "DEC.md"
        dt.write_text("# DECISIONS\n| id | d |\n|---|---|\n" + "".join(f"| D{k} | x |\n" for k in range(1, 101)),
                      encoding="utf-8")
        ok["decision table mapped by id ranges"] = bool(re.search(r"4-6 +rows D1\.\.D3\n", card(dt)))
        many = Path(td) / "P.md"
        many.write_text("".join(f"# H{k}\n## s{k}a\n## s{k}b\n" for k in range(30)), encoding="utf-8")
        cm = card(many)
        ok["too many headings: deepest level dropped, ranges stay true"] = "s0a" not in cm and \
            bool(re.search(r"88-90 +H29", cm))
        cards = Path(td) / "cards"
        cards.mkdir()
        (cards / slug(str(md))).write_text(cd, encoding="utf-8")
        ok["unchanged -> OK"] = check(cards)[0][0] == "OK"
        md.write_text("# Top\nchanged\n", encoding="utf-8")
        ok["changed -> STALE"] = check(cards)[0][0] == "STALE"
        md.unlink()
        ok["deleted -> GONE"] = check(cards)[0][0] == "GONE"
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    days, n = float(opt("--days", 14)), int(opt("-n", 15 if argv[0] == "top" else 10))
    if argv[0] == "top":
        for w, k, size, p in ranked(days)[:n]:
            print(f"<={w // 4000:>6}k tok  {k:>4} reads x {size // 1024:>4} KB  {p}")
        print("(tok = reads x whole-file size / 4: an upper bound; a Read with offset/limit or the 2000-line cap costs less)")
        return 0
    if argv[0] == "build":
        CARDS.mkdir(exist_ok=True)
        for _, k, _, p in ranked(days)[:n]:
            (CARDS / slug(p)).write_text(card(Path(p)), encoding="utf-8")
            print(f"card  {k:>4} reads  {p}")
        return 0
    if argv[0] == "check":
        res = check(CARDS)
        for v, c, p in res:
            print(f"{v:<6} {p}")
        return 1 if any(v != "OK" for v, _, _ in res) else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
