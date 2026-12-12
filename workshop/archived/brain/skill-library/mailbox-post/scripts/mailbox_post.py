"""Check a post for the Claude mailbox (GitHub issue #41 of max0wellseltzer-wow/Autotrade) before it goes out; send it
only with --send.

    python mailbox_post.py note.md                 # check only: prints problems, exit 1 if any
    python mailbox_post.py note.md --send          # check, then `gh issue comment 41 --repo ... --body-file note.md`
    python mailbox_post.py --selftest              # hermetic: checks the checker; never sends, never runs gh

Checks: the header block (FROM / TO / TOPIC / NEEDS, each on its own line within the first 12 lines), NEEDS is one of
nothing | a reply | Max | pc | land it (free text after a colon is fine), no key-like strings or values assigned to
key/secret/token/password names, no e-mail addresses, the body under 60,000 characters (GitHub's limit is 65,536).
The repo and issue can be changed with --repo OWNER/NAME --issue N.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

REPO, ISSUE = "max0wellseltzer-wow/Autotrade", "41"
FIELDS = ("FROM", "TO", "TOPIC", "NEEDS")
NEEDS_OK = re.compile(r"^(nothing|a reply|reply|max|pc|land it|land)\b", re.I)
SECRET = re.compile(r"\b(?:PK|AK|sk-|ghp_|github_pat_|xox[bp]-)[A-Za-z0-9_-]{12,}|\b[A-Za-z0-9]{32,}\b")
ASSIGNED = re.compile(r"(?i)\b\w*(?:key|secret|token|passw(?:or)?d)\w*['\"]?\s*[=:]\s*['\"]?[^'\"\s;,)<]{4,}")
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b")
LIMIT = 60_000


def problems(text: str) -> list[str]:
    out = []
    head = text.splitlines()[:12]
    for f in FIELDS:
        line = next((ln for ln in head if re.match(rf"^\s*{f}\s*:", ln)), None)
        if line is None:
            out.append(f"header line '{f}:' missing in the first 12 lines")
        elif not line.split(":", 1)[1].strip():
            out.append(f"header line '{f}:' is empty")
        elif f == "NEEDS" and not NEEDS_OK.match(line.split(":", 1)[1].strip()):
            out.append("NEEDS must start with: nothing, a reply, Max, pc, land it")
    if SECRET.search(text):
        out.append("a key-like string is in the post")
    if ASSIGNED.search(text):
        out.append("a value is assigned to a key/secret/token/password name")
    if EMAIL.search(text):
        out.append("an e-mail address is in the post")
    if len(text) > LIMIT:
        out.append(f"the post is {len(text):,} characters (limit {LIMIT:,})")
    return out


def _selftest() -> bool:
    """Hermetic and send-free: tests problems() on synthetic posts and main() WITHOUT --send, with subprocess.run
    replaced by a tripwire for the whole run (so even a bug cannot reach gh). Prints PASS/FAIL per check."""
    import io
    import shutil
    import tempfile
    from contextlib import redirect_stdout

    head = "FROM: pc claude\nTO: all\nTOPIC: selftest\nNEEDS: nothing\n\n"
    ok: dict[str, bool] = {}
    ok["a well-formed post has no problems"] = problems(head + "body text\n") == []
    ok["planted: a missing header line is caught"] = any("'TOPIC:' missing" in p for p in problems(
        head.replace("TOPIC: selftest\n", "") + "body\n"))
    ok["planted: a NEEDS outside the list is caught"] = any(p.startswith("NEEDS must") for p in problems(
        head.replace("NEEDS: nothing", "NEEDS: whatever") + "body\n"))
    ok["NEEDS free text after a colon is fine"] = problems(head.replace("NEEDS: nothing", "NEEDS: Max: pick one")) == []
    ok["planted: a key-like string is caught"] = "a key-like string is in the post" in problems(
        head + "ghp_" + "A1b2C3d4E5f6G7h8I9j0" + "\n")
    ok["planted: an assigned secret is caught"] = any("assigned" in p for p in problems(head + "api_token = hunter22\n"))
    ok["planted: an e-mail address is caught"] = "an e-mail address is in the post" in problems(
        head + "write to someone" + "@" + "example.org\n")
    ok["planted: an over-long post is caught"] = any("characters (limit" in p for p in problems(head + "x " * 30_001))

    sent: list = []
    real_run = subprocess.run

    def tripwire(*a, **k):
        sent.append(a)
        raise RuntimeError("selftest tripwire: nothing may be sent")
    subprocess.run = tripwire
    tmp = Path(tempfile.mkdtemp(prefix="mailbox_post_selftest_"))
    try:
        good, bad = tmp / "good.md", tmp / "bad.md"
        good.write_text(head + "body\n", encoding="utf-8")
        bad.write_text("no header at all\n", encoding="utf-8")
        buf = io.StringIO()
        with redirect_stdout(buf):
            c_good = main([str(good), "--repo", "selftest/none", "--issue", "0"])
            c_bad = main([str(bad)])
            c_usage = main([])
            c_missing = main([str(tmp / "nope.md")])
        ok["without --send: good post exit 0 and only prints the command"] = (
            c_good == 0 and "checks passed; to send: gh issue comment 0 --repo selftest/none" in buf.getvalue())
        ok["planted: a bad post is NOT sent (exit 1); usage and unreadable file exit 2"] = (
            (c_bad, c_usage, c_missing) == (1, 2, 2) and "NOT sent" in buf.getvalue())
        ok["nothing was sent during the selftest"] = sent == []
    except Exception as e:  # a crash is a FAIL line, not a traceback
        ok[f"temp-dir checks ran ({type(e).__name__}: {e})"] = False
    finally:
        subprocess.run = real_run
        shutil.rmtree(tmp, ignore_errors=True)
    for name, passed in ok.items():
        print(f"{'PASS' if passed else 'FAIL'} {name}")
    return all(ok.values())


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    files =[a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] not in ("--repo", "--issue"))]
    if len(files) != 1:
        print(__doc__)
        return 2
    path = Path(files[0])
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as e:
        print(f"cannot read {path}: {e}")
        return 2
    found = problems(text)
    for p in found:
        print(f"  {p}")
    if found:
        print("NOT sent: fix the post first")
        return 1
    repo = argv[argv.index("--repo") + 1] if "--repo" in argv else REPO
    issue = argv[argv.index("--issue") + 1] if "--issue" in argv else ISSUE
    cmd = ["gh", "issue", "comment", issue, "--repo", repo, "--body-file", str(path)]
    if "--send" not in argv:
        print("checks passed; to send: " + " ".join(cmd))
        return 0
    done = subprocess.run(cmd, capture_output=True, text=True)
    print(done.stdout.strip() or done.stderr.strip())
    return done.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
