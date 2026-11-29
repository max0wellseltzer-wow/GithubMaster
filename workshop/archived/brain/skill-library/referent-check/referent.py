"""referent-check - does a recorded identifier still name the same thing?

A pid, a 'git log -1' sha, a file:line or a lint count can outlive the thing it named: the pid is reused, the
commit silently did nothing so HEAD is a peer's, the line moved, the count was taken with a different command.

  python referent.py pid PID [--image NAME] [--start ISO]   SAME / REUSED / GONE (no --start: prints the fingerprint)
  python referent.py sha REPO --subject TEXT [--before SHA]  MINE / NOT-MINE / NO-COMMIT
  python referent.py pushed REPO SHA [--remote NAME]         ON-REMOTE / NOT-ON-REMOTE (asks the remote via ls-remote)
  python referent.py line FILE LINE --text SUBSTR            SAME / MOVED (new lines) / GONE
  python referent.py ruler "OLD COMMAND" "NEW COMMAND"        SAME-RULER / DIFFERENT-RULER (token diff)
  python referent.py --selftest
Exit 0 on SAME / MINE / SAME-RULER (and a bare pid fingerprint), 1 on any drift, 2 on usage errors.
"""
from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path


def pid_fingerprint(pid: int) -> dict | None:
    """{'pid', 'image', 'start'} for a live process, None if gone. Windows via PowerShell, else /proc + ps."""
    if os.name == "nt":
        ps = (f"$p = Get-Process -Id {pid} -ErrorAction SilentlyContinue; "
              "if ($p) { $p.ProcessName; $p.StartTime.ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ') }")
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        out = r.stdout.split()
    else:
        r = subprocess.run(["ps", "-o", "comm=,lstart=", "-p", str(pid)], capture_output=True, text=True)
        out = [r.stdout.split()[0], " ".join(r.stdout.split()[1:])] if r.stdout.strip() else []
    return {"pid": pid, "image": out[0], "start": out[1]} if len(out) >= 2 else None


def check_pid(pid: int, image: str | None, start: str | None) -> tuple[str, str]:
    fp = pid_fingerprint(pid)
    if fp is None:
        return "GONE", f"no process {pid}"
    if start is None and image is None:
        return "FINGERPRINT", json.dumps(fp)
    bad = [f"{k} now {fp[k]!r}, recorded {v!r}" for k, v in (("image", image), ("start", start))
           if v is not None and fp[k].lower().removesuffix(".exe") != v.lower().removesuffix(".exe")]
    return ("REUSED", "; ".join(bad)) if bad else ("SAME", json.dumps(fp))


def _git(repo: Path, *a: str) -> str:
    r = subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    if r.returncode:
        raise RuntimeError((r.stderr.strip().splitlines() or ["git failed"])[0])
    return r.stdout.strip()


def check_sha(repo: Path, subject: str, before: str | None) -> tuple[str, str]:
    head, subj, who = _git(repo, "log", "-1", "--format=%h%x00%s%x00%an").split("\x00")
    if before and _git(repo, "rev-parse", before) == _git(repo, "rev-parse", "HEAD"):
        return "NO-COMMIT", f"HEAD is still {head} ({subj!r}); the commit did nothing - do not cite a sha"
    if subj.strip() != subject.strip().splitlines()[0].strip():
        return "NOT-MINE", f"HEAD {head} is {subj!r} by {who}; yours was {subject.splitlines()[0]!r}"
    return "MINE", f"{head} {subj}"


def check_pushed(repo: Path, sha: str, remote: str = "origin") -> tuple[str, str]:
    """Is sha contained in a branch on the remote? Asks the remote itself, not the possibly stale tracking refs."""
    full = _git(repo, "rev-parse", sha)
    heads = [ln.split("\t") for ln in _git(repo, "ls-remote", "--heads", remote).splitlines() if "\t" in ln]
    for tip, ref in heads:
        if tip == full or subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", full, tip],
                                         capture_output=True).returncode == 0:
            return "ON-REMOTE", f"{full[:7]} is in {remote} {ref.removeprefix('refs/heads/')} (tip {tip[:7]})"
    return "NOT-ON-REMOTE", f"{full[:7]} is in no {remote} branch - the push did not land; push again"


def check_line(path: Path, line: int, text: str) -> tuple[str, str]:
    rows = path.read_text(encoding="utf-8", errors="replace").splitlines()
    if 0 < line <= len(rows) and text in rows[line - 1]:
        return "SAME", f"L{line}: {rows[line - 1].strip()[:100]}"
    hits = [i + 1 for i, r in enumerate(rows) if text in r]
    if not hits:
        return "GONE", f"{text!r} is no longer in {path.name}"
    return "MOVED", f"L{line} -> " + ", ".join(f"L{h}" for h in hits[:8])


def check_ruler(old: str, new: str) -> tuple[str, str]:
    def toks(c):
        try:
            return shlex.split(c, posix=False)
        except ValueError:
            return c.split()
    a, b = toks(old), toks(new)
    if a == b:
        return "SAME-RULER", "identical command - the counts compare"
    gone = [t for t in a if t not in b]
    added = [t for t in b if t not in a]
    return "DIFFERENT-RULER", f"only in old: {gone or '-'}; only in new: {added or '-'} - do not compare the counts"


def _selftest() -> bool:
    ok = True

    def t(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)
    me = pid_fingerprint(os.getpid())
    t("own pid has a fingerprint", me and me["image"])
    t("own pid with its start -> SAME", me and check_pid(os.getpid(), me["image"], me["start"])[0] == "SAME")
    t("own pid with a wrong start -> REUSED",
      me and check_pid(os.getpid(), None, "1999-01-01T00:00:00Z")[0] == "REUSED")
    t("dead pid -> GONE", check_pid(4_000_000 + 7, None, None)[0] == "GONE")
    with tempfile.TemporaryDirectory() as d:
        repo = Path(d)
        g = lambda *a: subprocess.run(["git", "-C", d, *a], capture_output=True)  # noqa: E731
        g("init", "-q")
        g("-c", "user.name=peer", "-c", "user.email=p@x", "commit", "-q", "--allow-empty", "-m", "peer work")
        before = _git(repo, "rev-parse", "HEAD")
        t("no-op commit -> NO-COMMIT", check_sha(repo, "my work", before)[0] == "NO-COMMIT")
        t("peer HEAD -> NOT-MINE", check_sha(repo, "my work", None)[0] == "NOT-MINE")
        g("-c", "user.name=me", "-c", "user.email=m@x", "commit", "-q", "--allow-empty", "-m", "my work")
        t("own commit -> MINE", check_sha(repo, "my work\n\nbody", before)[0] == "MINE")
        bare = Path(d) / "remote.git"
        subprocess.run(["git", "init", "-q", "--bare", str(bare)], capture_output=True)
        g("remote", "add", "origin", str(bare))
        mine = _git(repo, "rev-parse", "HEAD")
        t("unpushed commit -> NOT-ON-REMOTE", check_pushed(repo, mine)[0] == "NOT-ON-REMOTE")
        g("push", "-q", "origin", "HEAD:refs/heads/main")
        t("pushed commit -> ON-REMOTE", check_pushed(repo, mine)[0] == "ON-REMOTE")
        t("older commit under the tip -> ON-REMOTE", check_pushed(repo, before)[0] == "ON-REMOTE")
        f = repo / "s.json"
        f.write_text("a\nb\nwhisper_gate\n", encoding="utf-8")
        t("line in place -> SAME", check_line(f, 3, "whisper_gate")[0] == "SAME")
        t("line moved -> MOVED L3", check_line(f, 1, "whisper_gate") == ("MOVED", "L1 -> L3"))
        t("text removed -> GONE", check_line(f, 3, "moment_whisper")[0] == "GONE")
    old = 'ruff check . -q --statistics --exclude "tv-*,experiments,data,ideas"'
    t("same command -> SAME-RULER", check_ruler(old, old)[0] == "SAME-RULER")
    v, why = check_ruler(old, "ruff check . --statistics")
    t("dropped --exclude -> DIFFERENT-RULER naming it", v == "DIFFERENT-RULER" and "--exclude" in why)
    return ok


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if argv else 2
    if argv[0] == "--selftest":
        return 0 if _selftest() else 1
    opt = lambda k: argv[argv.index(k) + 1] if k in argv and argv.index(k) + 1 < len(argv) else None  # noqa: E731
    try:
        cmd = argv[0]
        if cmd == "pid" and len(argv) > 1 and argv[1].isdigit():
            v, why = check_pid(int(argv[1]), opt("--image"), opt("--start"))
        elif cmd == "sha" and len(argv) > 1 and opt("--subject"):
            v, why = check_sha(Path(argv[1]), opt("--subject"), opt("--before"))
        elif cmd == "pushed" and len(argv) > 2:
            v, why = check_pushed(Path(argv[1]), argv[2], opt("--remote") or "origin")
        elif cmd == "line" and len(argv) > 2 and argv[2].isdigit() and opt("--text"):
            v, why = check_line(Path(argv[1]), int(argv[2]), opt("--text"))
        elif cmd == "ruler" and len(argv) == 3:
            v, why = check_ruler(argv[1], argv[2])
        else:
            print(__doc__)
            return 2
    except (RuntimeError, OSError) as e:
        print(f"cannot check: {e}")
        return 2
    print(f"{v}: {why}")
    return 0 if v in ("SAME", "MINE", "SAME-RULER", "FINGERPRINT", "ON-REMOTE") else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
