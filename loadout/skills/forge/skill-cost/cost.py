"""cost.py - what each skill costs a session: listing bytes paid on every request, and body bytes paid on each use.

    python cost.py [<repo>] [--skill <name>] [--cap BYTES]
    python cost.py --selftest

Reads every SKILL.md Claude Code would list for <repo> (default: here): <repo>/.claude/skills/*/SKILL.md and
~/.claude/skills/**/SKILL.md. Listing = the name and description, which every session start puts in context and
every later request re-sends. Body = the rest, read only when the skill is used. Tokens are bytes / 4, an
estimate (for real counts: loadout/kits/find/index/index.count). Body faults come from GithubMaster's skills.cap
rule (skill_cap.py), so this and the cap can never disagree. Standard library only. Reads only.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

GHM = next(p for p in Path(__file__).resolve().parents if (p / "loadout" / "skillsGHM.py").is_file())
sys.path.insert(0, str(GHM / "loadout"))
import skillsGHM  # noqa: E402  (header parsing and the skills.cap rule, shared)

HOME = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")


def listed(repo: Path) -> list[Path]:
    found = sorted((repo / ".claude" / "skills").glob("*/SKILL.md")) + sorted((HOME / "skills").rglob("SKILL.md"))
    return [p for p in found if "evals" not in p.parts]


def measure(skill_md: Path, cap: int = skillsGHM.skill_cap.CAP) -> dict:
    fields = skillsGHM.header(skill_md)
    text = skill_md.read_text(encoding="utf-8")
    listing = len(fields.get("name", "").encode()) + len(fields.get("description", "").encode())
    body = len(skillsGHM.skill_cap.body_of(text).encode())
    size, problems = skillsGHM.skill_cap.judge(skill_md, cap)
    if size > cap:  # the same cap skill_cap.py enforces: over it, the body must move to references/
        problems = [f"body {size:,} B is {size - cap:,} B over the {cap:,} B cap"] + problems
    return {"name": fields.get("name", skill_md.parent.name), "listing": listing, "body": body,
            "faults": problems, "path": skill_md}


def report(repo: Path, only: str = "", cap: int = skillsGHM.skill_cap.CAP) -> list[str]:
    rows = [measure(p, cap) for p in listed(repo)]
    total = sum(r["listing"] for r in rows)
    lines = [f"LISTED: {len(rows)} skills, listing {total:,} bytes (~{total // 4:,} tokens) on every request"]
    for r in sorted(rows, key=lambda r: -r["listing"]):
        if only and r["name"] != only:
            continue
        share = 100 * r["listing"] / total if total else 0
        lines.append(f"  {r['name']:<34} listing {r['listing']:>5} B ({share:4.1f}%)  body {r['body']:>6} B"
                     + ("  FAULT: " + "; ".join(r["faults"]) if r["faults"] else ""))
    return lines


def selftest() -> int:
    import tempfile
    repo = Path(tempfile.mkdtemp())
    page = repo / ".claude" / "skills" / "demo" / "SKILL.md"
    page.parent.mkdir(parents=True)
    page.write_text("---\nname: demo\ndescription: Twelve bytes\n---\n\nBody text.\n", encoding="utf-8")
    row = measure(page)
    bad = [f"listing should be 4+12=16 bytes, got {row['listing']}"] * (row["listing"] != 16)
    bad += ["the demo skill is not in the report"] * (not any("demo" in line for line in report(repo)))
    big = repo / ".claude" / "skills" / "bulky" / "SKILL.md"
    big.parent.mkdir(parents=True)
    big.write_text("---\nname: bulky\ndescription: Big body\n---\n\n" + "x" * 9000, encoding="utf-8")
    bad += ["an 9,000-byte body is not reported as over the cap"] * (not any("over the 8,192 B cap" in line for line in report(repo, "bulky")))
    print("\n".join(bad) or "selftest: ok")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--selftest":
        return selftest()
    if argv and argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    pick = lambda flag, default: argv[argv.index(flag) + 1] if flag in argv else default  # noqa: E731
    repo = Path(argv[0]) if argv and not argv[0].startswith("--") else Path.cwd()
    print("\n".join(report(repo, pick("--skill", ""), int(pick("--cap", skillsGHM.skill_cap.CAP)))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
