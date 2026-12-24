"""skill_lint.py: lint SKILL.md files and measure what their listing costs.

    python3 skill_lint.py PATH [PATH ...]      PATH = a SKILL.md, a skill folder, a folder of skills, or a .zip
    python3 skill_lint.py --selftest

Per skill: listing bytes (name + description; ~bytes/4 tokens, an estimate) and these checks:
  name: lowercase letters, digits, hyphens; <= 64 chars; equals its folder name when known
  description: present, <= 1024 characters, no < or >, aim 200-400 bytes, says what AND when ("Use when ..."),
  third person (does not start with I / You / We), single line; body not empty.
Claude.ai skills need only name and description. The 8,192-byte body cap is a Claude Code convention, shown as INFO.
"""
import re
import sys
import zipfile
from pathlib import Path

CAP = 8192


def parse(text):
    m = re.match(r"---\r?\n(.*?)\r?\n---\r?\n?(.*)", text, re.S)
    if not m:
        return None, text
    fields = {}
    for line in m.group(1).splitlines():
        k, _, v = line.partition(":")
        v = v.strip()
        if len(v) > 1 and v[0] == v[-1] and v[0] in "\"'":
            v = v[1:-1]
        if k.strip():
            fields[k.strip()] = v
    return fields, m.group(2)


def lint(text, folder=""):
    fields, body = parse(text)
    if fields is None:
        return {"listing": 0, "rows": [("FAIL", "no --- header at the top of the file")]}
    name, desc = fields.get("name", ""), fields.get("description", "")
    rows = []
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or len(name) > 64:
        rows.append(("FAIL", f"name '{name}' must be kebab-case (a-z, 0-9, hyphens), <= 64 chars"))
    if folder and name and name != folder:
        rows.append(("FAIL", f"name '{name}' differs from folder '{folder}'"))
    if not desc:
        rows.append(("FAIL", "description missing"))
    if len(desc) > 1024:
        rows.append(("FAIL", f"description {len(desc)} chars, over 1024"))
    if "<" in desc or ">" in desc:
        rows.append(("FAIL", "description holds < or >"))
    n = len(desc.encode())
    if desc and not 200 <= n <= 400:
        rows.append(("WARN", f"description {n} bytes; aim for 200 to 400"))
    if desc and not re.search(r"\buse (this )?(when|for|if)\b|\bwhen the user\b|\bwhen (you|they|asked)\b", desc, re.I):
        rows.append(("WARN", "no 'when' part: add 'Use when ...' with words users actually type"))
    if desc and re.match(r"(i|you|we|my)\b", desc, re.I):
        rows.append(("WARN", "write the description in third person"))
    extra = set(fields) - {"name", "description"}
    if extra:
        rows.append(("WARN", "extra header fields: " + ", ".join(sorted(extra)) + " (claude.ai reads only name and description)"))
    if not body.strip():
        rows.append(("FAIL", "empty body"))
    size = len(body.encode())
    if size > CAP:
        rows.append(("INFO", f"body {size:,} B is over 8,192 B (a Claude Code cap; claude.ai has none, but a long body costs on every use)"))
    return {"listing": len(name.encode()) + n, "body": size, "name": name, "rows": rows}


def load(arg):
    p = Path(arg)
    if p.suffix == ".zip":
        with zipfile.ZipFile(p) as z:
            for n in z.namelist():
                if n.endswith("SKILL.md"):
                    yield n, z.read(n).decode("utf-8", "replace"), Path(n).parent.name
    elif p.is_file():
        yield str(p), p.read_text(encoding="utf-8", errors="replace"), p.parent.name
    else:
        for f in sorted(p.rglob("SKILL.md")):
            yield str(f), f.read_text(encoding="utf-8", errors="replace"), f.parent.name


def main(argv):
    if argv[:1] == ["--selftest"]:
        r = lint("---\nname: Bad_Name\ndescription: I do <things>\n---\nbody", "other")
        kinds = [x[1] for x in r["rows"]]
        assert sum(x[0] == "FAIL" for x in r["rows"]) == 3 and r["listing"] == 8 + 13, r
        assert any("third person" in k for k in kinds)
        print("selftest: ok")
        return 0
    if not argv:
        print(__doc__)
        return 2
    total, count, fails = 0, 0, 0
    for arg in argv:
        for path, text, folder in load(arg):
            r = lint(text, folder)
            count += 1
            total += r["listing"]
            fails += sum(x[0] == "FAIL" for x in r["rows"])
            print(f"{path}: listing {r['listing']} B (~{r['listing'] // 4} tokens)" + (" ok" if not r["rows"] else ""))
            for level, what in r["rows"]:
                print(f"  {level} {what}")
    print(f"TOTAL: {count} skill(s), listing {total:,} B (~{total // 4:,} tokens) re-sent with every chat that has them on; {fails} FAIL")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
