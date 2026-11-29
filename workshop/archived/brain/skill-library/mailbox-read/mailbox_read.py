"""mailbox-read - read the issue-41 mailbox (or any issue) without shell quoting traps.

PowerShell splits `--jq '.[] | ...'` into extra args ("accepts 1 arg(s), received 3") and `gh issue view
--comments --json` is refused ("specify only one of --comments or --json"). This calls `gh api` from Python with
an argument list, so nothing is re-quoted, and prints the last N comments.

  python mailbox_read.py [--repo OWNER/NAME] [--issue N] [--last N] [--since ISO] [--grep TEXT] [--full]
  python mailbox_read.py --selftest
Defaults - repo max0wellseltzer-wow/Autotrade, issue 41, last 5, bodies cut at 600 chars unless --full.
Exit 0 ok, 1 no comments matched, 2 gh failed or usage error.
"""
from __future__ import annotations

import json
import subprocess
import sys

REPO, ISSUE = "max0wellseltzer-wow/Autotrade", 41


def fetch(repo: str, issue: int, runner=subprocess.run) -> list[dict]:
    """All comments, oldest first (gh --paginate --slurp joins the pages into one JSON array of pages)."""
    r = runner(["gh", "api", "--paginate", "--slurp", f"repos/{repo}/issues/{issue}/comments?per_page=100"],
               capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise RuntimeError((r.stderr.strip().splitlines() or ["gh api failed"])[-1])
    pages = json.loads(r.stdout or "[]")
    return [c for p in pages for c in (p if isinstance(p, list) else [p])]


def pick(comments: list[dict], last: int, since: str | None, grep: str | None) -> list[dict]:
    out = [c for c in comments if (not since or c.get("created_at", "") >= since)
           and (not grep or grep.lower() in (c.get("body") or "").lower())]
    return out[-last:] if last > 0 else out


def render(c: dict, full: bool) -> str:
    body = (c.get("body") or "").strip()
    if not full and len(body) > 600:
        body = body[:600] + f" ... [{len(body) - 600} more chars, --full]"
    who = (c.get("user") or {}).get("login", "?")
    return f"--- {c.get('created_at', '?')} {who} id {c.get('id', '?')}\n{body}"


def _selftest() -> bool:
    ok = True

    def t(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)
    pages = [[{"id": 1, "created_at": "2026-10-26T01:00:00Z", "body": "old note", "user": {"login": "a"}},
              {"id": 2, "created_at": "2026-10-27T01:00:00Z", "body": "WHISPER removed", "user": {"login": "b"}}],
             [{"id": 3, "created_at": "2026-10-27T02:00:00Z", "body": "x" * 700, "user": {"login": "a"}}]]

    class R:
        def __init__(self, rc, out="", err=""):
            self.returncode, self.stdout, self.stderr = rc, out, err
    seen = []

    def fake(argv, **kw):
        seen.append(argv)
        return R(0, json.dumps(pages))
    cs = fetch("o/r", 41, fake)
    t("pages flattened, order kept", [c["id"] for c in cs] == [1, 2, 3])
    t("argv is a list, jq-free, paginated", seen[0][:4] == ["gh", "api", "--paginate", "--slurp"])
    t("last 2", [c["id"] for c in pick(cs, 2, None, None)] == [2, 3])
    t("since filter", [c["id"] for c in pick(cs, 0, "2026-10-27", None)] == [2, 3])
    t("grep is case-insensitive", [c["id"] for c in pick(cs, 5, None, "whisper")] == [2])
    t("long body cut, --full keeps it", "more chars" in render(cs[2], False) and "more" not in render(cs[2], True))
    try:
        fetch("o/r", 41, lambda a, **k: R(1, "", "HTTP 404: Not Found"))
        t("gh failure raises", False)
    except RuntimeError as e:
        t("gh failure raises with gh's last stderr line", "404" in str(e))
    return ok


def main(argv: list[str]) -> int:
    if argv[:1] in (["-h"], ["--help"]):
        print(__doc__)
        return 0
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv[:-1] else d  # noqa: E731
    try:
        issue, last = int(opt("--issue", ISSUE)), int(opt("--last", 5))
        cs = pick(fetch(opt("--repo", REPO), issue), last, opt("--since"), opt("--grep"))
    except ValueError:
        print(__doc__)
        return 2
    except (RuntimeError, OSError, json.JSONDecodeError) as e:
        print(f"cannot read the mailbox: {e}")
        return 2
    print("\n".join(render(c, "--full" in argv) for c in cs) or "no comments matched")
    return 0 if cs else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
