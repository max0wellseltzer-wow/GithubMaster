"""Find mailbox reports of a red state whose resolution was never posted.

A RED comment says red / failed / FAIL / REFUSED / broken and names at least one key: a sha (7-40 hex), a wave
("wave 3"), or a branch (wip/..., claude/..., land/...). It is RESOLVED when a later comment names one of the same keys
and says green / passed / PASSED / landed / fixed / resolved; otherwise it is UNRESOLVED and listed, newest first.

    gh api --paginate repos/OWNER/REPO/issues/41/comments > comments.json   (or let the tool call gh: --live)
    python green_after_red.py comments.json
    python green_after_red.py --live max0wellseltzer-wow/Autotrade 41
    python green_after_red.py --selftest
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

RED = re.compile(r"\b(?:check red|is red|red on|failed|FAIL(?:ED)?|REFUSED|broken)\b")
GREEN = re.compile(r"\b(?:green|passed|PASSED|landed|fixed|resolved)\b", re.I)
KEYS = re.compile(r"\b[0-9a-f]{7,40}\b|\bwave \d+\b|\b(?:wip|claude|land)/[\w./-]+", re.I)


def keys(body: str) -> set[str]:
    return {k.lower()[:7] if re.fullmatch(r"[0-9a-f]{7,40}", k, re.I) else k.lower() for k in KEYS.findall(body)}


def scan(comments: list[dict]) -> list[dict]:
    cs = sorted(comments, key=lambda c: c.get("created_at", ""))
    out = []
    for i, c in enumerate(cs):
        body = c.get("body", "")
        if not RED.search(body):
            continue
        ks = keys(body)
        if not ks:
            continue
        later = [d for d in cs[i + 1:] if GREEN.search(d.get("body", "")) and keys(d.get("body", "")) & ks]
        if not later:
            out.append({"at": c.get("created_at", "?"), "url": c.get("html_url", ""), "keys": sorted(ks)[:6],
                        "line": next((ln for ln in body.splitlines() if RED.search(ln)), "")[:140]})
    return sorted(out, key=lambda r: r["at"], reverse=True)


def _selftest() -> int:
    cs = [{"created_at": "1", "body": "Wave 3 merged, check red: 3 failed"},
          {"created_at": "2", "body": "branch wip/a/b REFUSED by land"},
          {"created_at": "3", "body": "wip/a/b landed at 1234567, CHECK PASSED"},
          {"created_at": "4", "body": "nothing to see"},
          {"created_at": "5", "body": "tests failed but no key here"}]
    got = [r["keys"] for r in scan(cs)]
    ok = got == [["wave 3"]]
    print(f"SELFTEST {'PASS 1/1' if ok else 'FAIL'}" + ("" if ok else f" got {got}"))
    return 0 if ok else 1


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(_selftest())
    if sys.argv[1] == "--live":
        r = subprocess.run(["gh", "api", "--paginate", f"repos/{sys.argv[2]}/issues/{sys.argv[3]}/comments"],
                           capture_output=True, text=True, check=True)
        data = json.loads("[" + r.stdout.replace("][", ",").strip().strip("[]") + "]")
    else:
        data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    rows = scan(data)
    for r in rows[:40]:
        print(f"{r['at'][:16]}  {', '.join(r['keys'])}  | {r['line']}\n    {r['url']}")
    print(f"unresolved_red={len(rows)} of {len(data)} comments")
    sys.exit(0 if not rows else 1)
