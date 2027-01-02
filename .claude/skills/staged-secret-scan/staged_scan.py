"""staged_scan - scan what is about to be pushed (the STAGED blobs, not the working files) for secrets and emails.

    python staged_scan.py [--repo DIR]                 # every staged added/changed text file (git diff --cached)
    python staged_scan.py --range origin/main..HEAD    # every file in commits not yet pushed: at HEAD, and every
                                                       # earlier version that goes out with the history
    python staged_scan.py --paths a.md b.py            # plain files, no git
    python staged_scan.py --selftest

Findings are printed MASKED (first 2 characters, then the length): the scan never re-leaks what it finds.
Codes: K-AWS, K-GITHUB, K-SK (sk-... keys), K-SLACK, K-GOOGLE, K-PRIVATE (a PEM private-key header), K-TELEGRAM,
K-ASSIGN (a secret-named name assigned a long literal), EMAIL. Not emails: branch@sha (no dotted domain), pkg@1.2.3
versions, git@github.com, noreply@ addresses, and example.com/.org/.net/.invalid/.test domains. A line containing
`staged-scan-ok` is skipped. Binary blobs (a NUL byte, but not UTF-16 with its mark) are named, counted and only looked through for keys.
What should have been read and could not be is named as NOT READ, and the end is then not "clean".
Exit 0 clean, 1 if anything is found, 2 if git fails, 3 if nothing is found but something was not read.
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

# Patterns are assembled from pieces so that this file does not match itself (and no guard reads it as a key).
_A = "AK" + "IA"
PATTERNS = [
    ("K-AWS", re.compile(r"\b(?:" + _A + r"|AS" + r"IA)[0-9A-Z]{16}\b")),
    ("K-GITHUB", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github" + r"_pat_[A-Za-z0-9_]{60,})\b")),
    ("K-SK", re.compile(r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_\-]{24,}")),
    ("K-SLACK", re.compile(r"\bxox[abprs]-[A-Za-z0-9\-]{10,}")),
    ("K-GOOGLE", re.compile(r"\bAI" + r"za[0-9A-Za-z_\-]{35}\b")),
    ("K-PRIVATE", re.compile(r"-----BEGIN (?:[A-Z]+ )?PRIVATE " + r"KEY-----")),
    ("K-TELEGRAM", re.compile(r"\b\d{8,10}:[A-Za-z0-9_\-]{35}\b")),
    ("K-ASSIGN", re.compile(r"(?i)\b[\w-]*(?:api_?key|secret|token|passw(?:or)?d)[\w-]*\s*[:=]\s*[\"']"
                            r"(?!FAKE_)([A-Za-z0-9_\-+/=]{20,})[\"']")),
]
EMAIL = re.compile(r"(?<![\w.+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}\b")
NOT_EMAIL = re.compile(r"(?i)^(?:git@github\.com|noreply@.*|.*no-reply@.*|.*@(?:[\w-]+\.)*(?:example\.(?:com|org|net)"
                       r"|invalid|test|localhost))$")
WAIVER = "staged-scan-ok"


def _mask(s: str) -> str:
    return f"{s[:2]}***({len(s)} chars)"


def scan_text(name: str, text: str) -> list[tuple[str, int, str, str]]:
    out = []
    for i, line in enumerate(text.splitlines(), 1):
        if WAIVER in line:
            continue
        for code, rx in PATTERNS:
            for m in rx.finditer(line):
                hit = m.group(1) if m.groups() and m.group(1) else m.group(0)
                out.append((name, i, code, _mask(hit)))
        for m in EMAIL.finditer(line):
            if NOT_EMAIL.match(m.group(0)):
                continue
            if line[:m.start()].endswith("://"):       # abfss://container@account.host/... is a URL authority, not a mailbox
                continue
            out.append((name, i, "EMAIL", _mask(m.group(0))))
    return out


def _git(repo: Path, *args: str) -> bytes:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=True).stdout


def _cat(repo: Path, how: str, shas: list) -> bytes:
    # one `git cat-file` process for all blobs (one `git show` per file took minutes on 478 files). It is asked by id:
    # asked by name, a line break in a name put every file after it out of step
    return subprocess.run(["git", "-C", str(repo), "cat-file", how], capture_output=True, check=True,
                          input=b"".join(s + b"\n" for s in shas)).stdout


def _earlier(repo: Path, rng: str, seen: set) -> list:
    """(name, id) of every blob that goes out with the range's commits and is not among the ones at its tip."""
    todo, commit = {}, ""
    for line in _git(repo, "rev-list", "--objects", "--in-commit-order", rng.replace("...", ".."), "--").split(b"\n"):
        sha, named, name = line.partition(b" ")
        if not named:
            commit = sha[:9].decode()
        elif name and sha not in seen:
            todo.setdefault(sha, f"{name.decode('utf-8', 'replace')} (commit {commit}, not at the tip)")
    kinds = _cat(repo, "--batch-check", list(todo)).splitlines() if todo else []
    return [(n, sha) for (sha, n), kind in zip(todo.items(), kinds) if kind.split()[1] in (b"blob", b"missing")]


def staged_blobs(repo: Path, rng: str | None):
    """(name, bytes), or (name, None) for a submodule pointer, or (name, why) for a blob git could not give."""
    if rng and ".." not in rng:
        rng += "..HEAD"
    raw = _git(repo, "diff", rng or "--cached", "--raw", "--no-abbrev", "--no-renames", "--diff-filter=ACMRT", "-z",
               "--").split(b"\0")
    want, links = [], set()
    for meta, path in zip(raw[::2], raw[1::2]):
        _, mode, _, sha, _ = meta.split()
        want.append((path.decode("utf-8", "replace"), sha))
        if mode == b"160000":
            links.add(sha)
    if rng:
        want += _earlier(repo, rng, {sha for _, sha in want})
    if not want:
        return
    out = _cat(repo, "--batch", [sha for _, sha in want])
    pos = 0
    for n, sha in want:
        n = n.replace("\r", "\\r").replace("\n", "\\n")
        nl = out.index(b"\n", pos)
        header = out[pos:nl].split()
        pos = nl + 1
        if len(header) == 3 and header[1] == b"blob":
            size = int(header[2])
            yield n, out[pos:pos + size]
            pos += size + 1
        else:          # "missing" or a gitlink: a submodule pointer has no blob here; scan it in its own repo
            if len(header) == 3:
                pos += int(header[2]) + 1
            yield n, None if sha in links else "git has no such blob here"


def plain_files(paths: list):
    for p in paths:
        try:
            if Path(p).exists() and not Path(p).is_file():
                yield p, "no plain file"
            else:
                yield p, Path(p).read_bytes()
        except OSError as e:
            yield p, e.strerror or str(e)


def wide(data: bytes) -> str:
    """Every run of 12 or more letters that stand with one to three zero bytes between them (UTF-16, UTF-32), one a line."""
    return "\n".join(m.group().replace(b"\0", b"").decode() for m in re.finditer(
        rb"(?:[\x20-\x7e]\0{1,3}){12,}|(?:\0{1,3}[\x20-\x7e]){12,}", data))


def run(blobs) -> tuple[list, int, int, list]:
    found, files, binary, unread = [], 0, 0, []
    for name, data in blobs:
        files += 1
        if isinstance(data, str):
            unread.append(f"{name}: NOT READ ({data})")
            continue
        if data is None:
            print(f"{name}: SKIPPED no blob (a submodule? run the scan inside it)")
            binary += 1
            continue
        if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
            found += (scan_text(name, data.decode("utf-16", "replace").replace("\0", ""))
                      or scan_text(name, data.replace(b"\0", b"").decode("latin-1")))
            continue
        if b"\0" in data[:8192]:
            print(f"{name}: SKIPPED binary (only looked through for keys)")
            binary += 1
            # text in UTF-16 without its mark looks binary: a key in it stands in every second byte
            hits = {(code, _mask(m.group(0))) for part in (data.decode("latin-1"), wide(data)) for code, rx in PATTERNS
                    if code in ("K-AWS", "K-GITHUB", "K-SK", "K-SLACK", "K-GOOGLE", "K-PRIVATE") for m in rx.finditer(part)}
            found += [(name, 1, code, masked) for code, masked in sorted(hits)]
            continue
        found += scan_text(name, data.decode("utf-8", "replace") + ("\n" + wide(data) if b"\0" in data else ""))
    return found, files, binary, unread


def report(found, files, binary, unread) -> int:
    for name, line, code, masked in found:
        print(f"{name}:{line}: {code} {masked}")
    for line in unread:
        print(line)
    print(f"STAGED SCAN: {files} file(s), {binary} binary or no-blob skipped, "
          + (f"{len(unread)} NOT READ, " if unread else "") + f"{len(found)} finding(s)"
          + (" - do NOT push until each is removed or waived with a reason" if found else
             " - do NOT push until each has been read" if unread else " - clean"))
    return 1 if found else 3 if unread else 0


def _checks() -> dict[str, bool]:
    import tempfile
    ok: dict[str, bool] = {}
    key = _A + "Z" * 16
    mail = "some.one" + "@" + "mailhost" + ".io"
    tok = "API_" + "TOKEN"      # fixture lines are assembled at run time: this file holds no secret shape

    def codes(t):
        return [c for _, _, c, _ in scan_text("t", t)]
    ok["AWS-shaped key found"] = codes(f"x = {key}\n") == ["K-AWS"]
    ok["sk- key found"] = codes("k = 'sk-" + "ant-" + "a1" * 20 + "'\n") == ["K-SK"]
    ok["PEM private key header found"] = codes("-----BEGIN RSA PRIVATE " + "KEY-----\n") == ["K-PRIVATE"]
    ok["long literal in a secret-named assignment found"] = codes(f"{tok} = '" + "q7" * 12 + "'\n") == ["K-ASSIGN"]
    ok["FAKE_ sentinel is not a secret"] = codes(f"{tok} = '" + "FAKE_" + "KEY_" + "9f3a" * 4 + "'\n") == []
    ok["email found"] = codes(f"contact {mail}\n") == ["EMAIL"]
    ok["branch@sha, pkg@version, git@github.com, noreply, example.com are not emails"] = codes(
        "wip/autotrade-f8@a5d00c5 react@18.3.1 git@github.com:x/y noreply@anthropic.com a@example.com\n") == []
    ok["a URL's user@host authority (abfss://container@account.dfs.core.windows.net) is not an email"] = codes(
        'pl.read_parquet("abfss://container@account.dfs.core.windows.net/path/file.parquet")\n') == []
    ok["findings are masked"] = all(key not in m and mail not in m for _, _, _, m in scan_text("t", f"{key} {mail}"))
    ok["waiver skips a line"] = codes(f"{mail}  # staged-scan-ok: public contact\n") == []
    found, files, binary, _ = run([("a.bin", b"\0\1" + key.encode()), ("b.txt", key.encode())])
    ok["binary blob counted, a key in it found"] = (files, binary, [f[2] for f in found]) == (2, 1, ["K-AWS", "K-AWS"])
    found, files, binary, _ = run([("a.bin", bytes(range(256)) * 40), ("b.txt", ("note " + key).encode("utf-16-le"))])
    ok["UTF-16 without its mark: the key is found; plain binary is quiet"] = [(f[0], f[2]) for f in found] == [("b.txt", "K-AWS")]
    for how, blob in (("a UTF-16 line after an ASCII one", b"a\n" + f"{key}\n".encode("utf-16-le")), ("UTF-32", f"{key}\n".encode("utf-32-be"))):
        ok[how + ": the key is found"] = [f[2] for f in run([("a.txt", blob)])[0]] == ["K-AWS"]
    found, *_ = run([("a.txt", b"\xff\xfe" + "note\r\n".encode("utf-16-le") + f" {key}\n".encode())])
    ok["UTF-16 with a one-byte line appended: the key is found"] = [f[2] for f in found] == ["K-AWS"]
    found, files, binary, _ = run([("a.txt", ("caf\u00e9 " + key).encode("utf-16"))])
    ok["a UTF-16 file with its mark is read, not called binary"] = (binary, [f[2] for f in found]) == (0, ["K-AWS"])
    here = Path(__file__).resolve().parent
    ok["--paths: a folder or a missing file is NOT READ (exit 3)"] = (
        main(["--paths", str(here), str(here / "no such file")]) == 3)
    if shutil.which("git"):
        import os   # the fixture repo answers to no machine's git config (the bench plays a hostile one: autocrlf, hooks)
        os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        d = Path(tempfile.mkdtemp(prefix="staged_scan_selftest_"))
        try:
            subprocess.run(["git", "init", "-q", str(d)], check=True, capture_output=True)
            (d / "staged.md").write_bytes(f"mail {mail}\n".encode())
            (d / "unstaged.md").write_bytes(f"{key}\n".encode())
            (d / "two.md").write_bytes(b"first line\n" + f"x {key}\n".encode())
            subprocess.run(["git", "-C", str(d), "add", "staged.md", "two.md"], check=True, capture_output=True)
            (d / "staged.md").write_bytes(b"clean in the working tree now\n")
            f, n, _, _ = run(staged_blobs(d, None))
            ok["git: scans the STAGED blobs, not the working file or unstaged files"] = (
                n == 2 and [(x[0], x[1], x[2]) for x in f] == [("staged.md", 1, "EMAIL"), ("two.md", 2, "K-AWS")])

            def git(*a, **k):
                return subprocess.run(["git", "-C", str(d), "-c", "user.name=t", "-c", "user.email=t@example.com", "-c",
                                       "commit.gpgsign=false", "-c", "core.hooksPath=none", "-c", "core.protectNTFS=false",
                                       *a], check=True, capture_output=True, **k).stdout
            git("rm", "-rqf", "--cached", ".")
            blob = git("hash-object", "-w", "--stdin", input=f"{key}\n".encode()).strip()
            quiet = git("hash-object", "-w", "--stdin", input=b"quiet\n").strip()
            # the index takes a name with a line break on every system, also where the disk does not
            git("update-index", "-z", "--index-info", input=b"100644 " + quiet + b"\tb\nc.txt\0" b"100644 " + blob + b"\tz.txt\0")
            f, n, _, u = run(staged_blobs(d, None))
            ok["git: a line break in a name does not hide the file after it"] = (n, u, [x[0] for x in f]) == (2, [], ["z.txt"])
            git("update-index", "-z", "--index-info", input=b"100644 " + blob + b"\tb\nc.txt\0" b"100644 " + quiet + b"\tz.txt\0")
            f, n, _, u = run(staged_blobs(d, None))
            ok["git: a key IN the file with the line break is found, on one line"] = (n, u, [x[0] for x in f]) == (2, [], ["b\\nc.txt"])
            git("rm", "-rqf", "--cached", ".")
            git("commit", "-q", "--allow-empty", "-m", "base")
            git("tag", "base")
            git("update-index", "--add", "--cacheinfo", f"100644,{blob.decode()},gone.txt")
            git("commit", "-q", "-m", "key in")
            git("rm", "-q", "--cached", "gone.txt")
            git("update-index", "--add", "--cacheinfo", f"100644,{quiet.decode()},z.txt")
            git("commit", "-q", "-m", "key out")
            git("tag", "-a", "-m", "x", "named")
            f, n, _, u = run(staged_blobs(d, "base..named"))
            ok["git: --range finds a key added in one commit and deleted in the next"] = (
                n == 2 and u == [] and [x[2] for x in f] == ["K-AWS"] and f[0][0].startswith("gone.txt (commit "))
            f, n, _, u = run(staged_blobs(d, "HEAD~1..HEAD"))
            ok["git: --range leaves out what was pushed before it"] = (f, n, u) == ([], 1, [])
            git("update-index", "--add", "--info-only", "--cacheinfo", f"100644,{'1' * 40},lost.txt")
            f, n, b, u = run(staged_blobs(d, None))
            ok["git: a blob git cannot give is NOT READ, and the end is not clean (exit 3)"] = (
                len(u) == 1 and u[0].startswith("lost.txt") and report(f, n, b, u) == 3)
        finally:
            shutil.rmtree(d, ignore_errors=True)
    else:
        print("SKIP git not on PATH: staged-blob test not run", file=sys.stderr)
    return ok


def _selftest() -> bool:
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):          # what the planted scans print is not the selftest's answer
        ok = _checks()
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    for stream in (sys.stdout, sys.stderr):
        reconf = getattr(stream, "reconfigure", None)
        if reconf is not None:
            reconf(errors="backslashreplace")
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    for s in (sys.stdout, sys.stderr):          # a file name must not crash a Windows console
        if hasattr(s, "reconfigure"):
            s.reconfigure(errors="backslashreplace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default=".")
    ap.add_argument("--range", help="scan every file version in this commit range, e.g. origin/main..HEAD")
    ap.add_argument("--paths", nargs="+", help="scan these plain files instead of git")
    a = ap.parse_args(argv)
    if a.paths:
        blobs = plain_files(a.paths)
    else:
        blobs = staged_blobs(Path(a.repo), a.range)
    try:
        return report(*run(blobs))
    except subprocess.CalledProcessError as exc:
        print("git failed: " + exc.stderr.decode("utf-8", "replace").strip())
        return 2


if __name__ == "__main__":
    sys.exit(main())
