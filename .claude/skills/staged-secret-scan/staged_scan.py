"""staged_scan - scan what is about to be pushed (the STAGED blobs, not the working files) for secrets and emails.

    python staged_scan.py [--repo DIR]                 # every staged added/changed text file (git diff --cached)
    python staged_scan.py --range origin/main..HEAD    # every file changed in commits not yet pushed (blob at HEAD)
    python staged_scan.py --paths a.md b.py            # plain files, no git
    python staged_scan.py --selftest

Findings are printed MASKED (first 2 characters, then the length): the scan never re-leaks what it finds.
Codes: K-AWS, K-GITHUB, K-SK (sk-... keys), K-SLACK, K-GOOGLE, K-PRIVATE (a PEM private-key header), K-TELEGRAM,
K-ASSIGN (a secret-named name assigned a long literal), EMAIL. Not emails: branch@sha (no dotted domain), pkg@1.2.3
versions, git@github.com, noreply@ addresses, and example.com/.org/.net/.invalid/.test domains. A line containing
`staged-scan-ok` is skipped. Binary blobs (a NUL byte) are skipped and counted. Exit 1 if anything is found.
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


def staged_blobs(repo: Path, rng: str | None):
    if rng:
        names = _git(repo, "diff", "--name-only", "--diff-filter=ACMR", "-z", rng).split(b"\0")
        tip = rng.split("..")[-1] or "HEAD"
        spec = lambda n: f"{tip}:{n}"          # noqa: E731
    else:
        names = _git(repo, "diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z").split(b"\0")
        spec = lambda n: f":{n}"               # noqa: E731
    names = [r.decode("utf-8", "replace") for r in names if r]
    if not names:
        return
    # one `git cat-file --batch` process for all blobs (one `git show` per file took minutes on 478 files)
    out = subprocess.run(["git", "-C", str(repo), "cat-file", "--batch"], capture_output=True, check=True,
                         input="".join(spec(n) + "\n" for n in names).encode("utf-8")).stdout
    pos = 0
    for n in names:
        nl = out.index(b"\n", pos)
        header = out[pos:nl].split()
        pos = nl + 1
        if len(header) == 3 and header[1] == b"blob":
            size = int(header[2])
            yield n, out[pos:pos + size]
            pos += size + 1
        else:          # "missing" or a gitlink/tree: a submodule pointer has no blob here; scan it in its own repo
            if len(header) == 3:
                pos += int(header[2]) + 1
            yield n, None


def run(blobs) -> tuple[list, int, int]:
    found, files, binary = [], 0, 0
    for name, data in blobs:
        files += 1
        if data is None:
            print(f"{name}: SKIPPED no blob (a submodule? run the scan inside it)")
            binary += 1
            continue
        if b"\0" in data[:8192]:
            binary += 1
            continue
        found += scan_text(name, data.decode("utf-8", "replace"))
    return found, files, binary


def report(found, files, binary) -> int:
    for name, line, code, masked in found:
        print(f"{name}:{line}: {code} {masked}")
    print(f"STAGED SCAN: {files} file(s), {binary} binary or no-blob skipped, {len(found)} finding(s)"
          + (" - do NOT push until each is removed or waived with a reason" if found else " - clean"))
    return 1 if found else 0


def selftest() -> bool:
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
    found, files, binary = run([("a.bin", b"\0\1" + key.encode()), ("b.txt", key.encode())])
    ok["binary blob skipped and counted"] = (files, binary, [f[2] for f in found]) == (2, 1, ["K-AWS"])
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
            f, n, _ = run(staged_blobs(d, None))
            ok["git: scans the STAGED blobs, not the working file or unstaged files"] = (
                n == 2 and [(x[0], x[1], x[2]) for x in f] == [("staged.md", 1, "EMAIL"), ("two.md", 2, "K-AWS")])
        finally:
            shutil.rmtree(d, ignore_errors=True)
    else:
        print("SKIP git not on PATH: staged-blob test not run")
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
        return 0 if selftest() else 1
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default=".")
    ap.add_argument("--range", help="scan files changed in this commit range, e.g. origin/main..HEAD")
    ap.add_argument("--paths", nargs="+", help="scan these plain files instead of git")
    a = ap.parse_args(argv)
    if a.paths:
        blobs = ((p, Path(p).read_bytes()) for p in a.paths)
    else:
        blobs = staged_blobs(Path(a.repo), a.range)
    try:
        return report(*run(blobs))
    except subprocess.CalledProcessError as exc:
        print("git failed: " + exc.stderr.decode("utf-8", "replace").strip())
        return 2


if __name__ == "__main__":
    sys.exit(main())
