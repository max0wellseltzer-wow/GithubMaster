"""patch_apply - apply a saved .patch whose target moved on: git where it can, exact-block hunks where it cannot,
and a per-hunk report of what applied, what was already there, and what needs a hand.

Order:
  1. `git apply --check PATCH` on the whole patch. Clean -> `git apply` (with --apply). Done.
  2. Per file: `git apply --check --include=<file>`. Files that pass go through git together.
  3. Files that fail go hunk by hunk in Python: the hunk's OLD block (context + removed lines) must occur EXACTLY
     ONCE in the current file, compared without line endings, and is replaced by the NEW block written in the
     file's own newline style (CRLF-safe). If OLD is absent but NEW occurs once -> ALREADY (applied before).
     Otherwise FAILED (absent) or AMBIGUOUS (more than once); nothing is guessed. A hunk with no OLD lines is
     only applied to an empty or missing file.
  4. Intent check: every hunk's NEW block must be in the final text (from git or from step 3).
Default is a dry run (nothing written); --apply writes. Failed hunks are printed in full for hand application.

    python patch_apply.py --repo R PATCH [--apply]
    python patch_apply.py --selftest
Exit: 0 every hunk applied or already there, 1 some hunk FAILED/AMBIGUOUS, 2 bad args / unreadable patch.
"""
from __future__ import annotations

import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def _git(repo: Path, *args: str) -> tuple:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    return r.returncode, r.stdout.decode("utf-8", "replace") + r.stderr.decode("utf-8", "replace")


def parse_patch(text: str) -> list:
    files, cur, lines, i = [], None, text.splitlines(), 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("diff --git "):
            cur = {"path": None, "new_file": False, "deleted": False, "hunks": []}
            files.append(cur)
            m = re.match(r"diff --git a/(.*) b/(.*)$", ln)
            if m:
                cur["path"] = m.group(2)
        elif ln.startswith("--- ") and cur is not None:
            if ln[4:].strip() == "/dev/null":
                cur["new_file"] = True
        elif ln.startswith("+++ ") and cur is not None:
            p = ln[4:].strip()
            if p == "/dev/null":
                cur["deleted"] = True
            else:
                cur["path"] = p[2:] if p.startswith("b/") else p
        elif ln.startswith("@@") and cur is not None:
            m = HUNK.match(ln)
            if not m:
                raise ValueError(f"bad hunk header {ln!r}")
            n_old = int(m.group(2)) if m.group(2) is not None else 1
            n_new = int(m.group(4)) if m.group(4) is not None else 1
            old, new, body = [], [], []
            i += 1
            while (len(old) < n_old or len(new) < n_new) and i < len(lines):
                b = lines[i]
                tag, txt = (b[0], b[1:]) if b else (" ", "")
                if tag == "\\":
                    i += 1
                    continue
                if tag not in " +-":
                    break
                if tag in " -":
                    old.append(txt)
                if tag in " +":
                    new.append(txt)
                body.append(b)
                i += 1
            cur["hunks"].append({"header": ln, "start": int(m.group(1)), "old": old, "new": new, "body": body})
            continue
        i += 1
    if not files:
        raise ValueError("no 'diff --git' sections in the patch")
    return files


def _find(hay: list, needle: list) -> list:
    if not needle:
        return []
    n = len(needle)
    return [k for k in range(len(hay) - n + 1) if hay[k:k + n] == needle]


def apply_hunks(text: str | None, f: dict) -> tuple:
    """-> (new_text or None for delete, [(header, state)])"""
    nl = "\r\n" if text and "\r\n" in text else "\n"
    lines = [] if text is None else text.replace("\r\n", "\n").split("\n")
    trailing = bool(lines) and lines[-1] == ""
    if trailing:
        lines = lines[:-1]
    states = []
    for h in f["hunks"]:
        if f["deleted"]:
            if text is None:
                states.append((h["header"], "ALREADY"))
            elif lines == h["old"]:
                lines = None
                states.append((h["header"], "APPLIED"))
            else:
                states.append((h["header"], "FAILED"))
            continue
        if not h["old"]:
            if not lines:
                lines = list(h["new"])
                states.append((h["header"], "APPLIED"))
            elif _find(lines, h["new"]) and len(_find(lines, h["new"])) == 1:
                states.append((h["header"], "ALREADY"))
            else:
                states.append((h["header"], "FAILED"))
            continue
        at = _find(lines, h["old"])
        if len(at) == 1:
            k = at[0]
            lines = lines[:k] + h["new"] + lines[k + len(h["old"]):]
            states.append((h["header"], "APPLIED"))
        elif len(at) > 1:
            states.append((h["header"], "AMBIGUOUS"))
        elif len(_find(lines, h["new"])) == 1:
            states.append((h["header"], "ALREADY"))
        else:
            states.append((h["header"], "FAILED"))
    if lines is None:
        return None, states
    out = nl.join(lines) + (nl if (trailing or text is None) and lines else "")
    return out, states


def intent_ok(text: str | None, f: dict) -> bool:
    if f["deleted"]:
        return text is None
    lines = (text or "").replace("\r\n", "\n").split("\n")
    return all(len(_find(lines, h["new"])) >= 1 for h in f["hunks"] if h["new"])


def run(repo: Path, patch: Path, write: bool) -> dict:
    patch = patch.resolve()
    files = parse_patch(patch.read_bytes().decode("utf-8"))
    report = {"files": [], "failed": 0}
    rc, _ = _git(repo, "apply", "--check", str(patch))
    git_ok = [f["path"] for f in files] if rc == 0 else [
        f["path"] for f in files if _git(repo, "apply", "--check", f"--include={f['path']}", str(patch))[0] == 0]
    if git_ok and write:
        rc, out = _git(repo, "apply", *[f"--include={p}" for p in git_ok], str(patch))
        if rc != 0:
            raise RuntimeError(f"git apply failed after --check passed: {out.strip()}")
    for f in files:
        target = repo / f["path"]
        if f["path"] in git_ok:
            text = target.read_bytes().decode("utf-8") if target.exists() else None
            states = [(h["header"], "GIT") for h in f["hunks"]]
            good = intent_ok(text, f) if write else True
            report["files"].append({"path": f["path"], "how": "git", "states": states, "intent": good})
            report["failed"] += 0 if good else 1
            continue
        text = target.read_bytes().decode("utf-8") if target.exists() else None
        new, states = apply_hunks(text, f)
        bad = [s for s in states if s[1] in ("FAILED", "AMBIGUOUS")]
        good = intent_ok(new, f) if not bad else False
        if write and new != text:
            if new is None:
                target.unlink()
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(new.encode("utf-8"))
        report["files"].append({"path": f["path"], "how": "hunks", "states": states, "intent": good,
                                "failed_bodies": [h["header"] + "\n" + "\n".join(h["body"])
                                                  for h, s in zip(f["hunks"], states) if s[1] in ("FAILED", "AMBIGUOUS")]})
        report["failed"] += len(bad)
    return report


# ---------------------------------------------------------------- selftest ----------------------------------------

def _rmtree(p: Path) -> None:
    def onerr(func, path, _exc):
        os.chmod(path, stat.S_IWRITE)
        func(path)
    if sys.version_info >= (3, 12):
        shutil.rmtree(p, onexc=onerr)
    else:
        shutil.rmtree(p, onerror=onerr)


def _sandbox() -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="patchapply_selftest_"))
    cfg = tmp / "gitconfig"
    cfg.write_text("[user]\n\tname = selftest\n\temail = \n[core]\n\tautocrlf = false\n[init]\n\tdefaultBranch = main\n",
                   encoding="utf-8")
    os.environ["GIT_CONFIG_GLOBAL"] = str(cfg)
    os.environ["GIT_CONFIG_NOSYSTEM"] = "1"
    return tmp


def _selftest() -> bool:
    ok = {}
    tmp = _sandbox()
    body = "".join(f"line {i}\n" for i in range(1, 31))
    try:
        r = tmp / "repo"
        r.mkdir()
        assert _git(r, "init", "-q")[0] == 0
        for n in "abcd":
            (r / f"{n}.txt").write_text(body, encoding="utf-8")
        _git(r, "add", ".")
        _git(r, "commit", "-qm", "base")
        for n in "abcd":                                    # two separate hunks per file
            (r / f"{n}.txt").write_text(body.replace("line 5\n", "line 5 CHANGED\n")
                                        .replace("line 25\n", "line 25 CHANGED\n"), encoding="utf-8")
        (r / "new.txt").write_text("brand new\n", encoding="utf-8")
        _git(r, "add", "-N", "new.txt")
        patch = tmp / "saved.patch"
        patch.write_bytes(_git(r, "diff")[1].encode("utf-8"))
        _git(r, "checkout", "--", ".")
        (r / "new.txt").unlink()
        _git(r, "reset", "-q")
        # the target moves on:
        (r / "b.txt").write_bytes(body.replace("\n", "\r\n").encode("utf-8"))        # b: CRLF now
        (r / "c.txt").write_bytes(body.replace("line 5\n", "line 5 CHANGED\n").replace("\n", "\r\n")
                                  .encode("utf-8"))                       # c: hunk 1 landed meanwhile, and CRLF
        (r / "d.txt").write_text(body.replace("line 24\n", "line 24 edited\n"), encoding="utf-8")  # d: hunk 2 context gone
        dry = run(r, patch, write=False)
        ok["dry run writes nothing"] = (r / "a.txt").read_text(encoding="utf-8") == body and not (r / "new.txt").exists()
        rep = run(r, patch, write=True)
        by = {f["path"]: f for f in rep["files"]}
        both = body.replace("line 5\n", "line 5 CHANGED\n").replace("line 25\n", "line 25 CHANGED\n")
        ok["untouched file and new file go through git"] = by["a.txt"]["how"] == "git" and by["new.txt"]["how"] == "git"
        ok["CRLF target (git path): both changes in, CRLF kept"] = (
            (r / "b.txt").read_bytes() == both.replace("\n", "\r\n").encode("utf-8"))
        ok["half-landed CRLF target: ALREADY then APPLIED, CRLF kept"] = (
            [s for _, s in by["c.txt"]["states"]] == ["ALREADY", "APPLIED"]
            and (r / "c.txt").read_bytes() == both.replace("\n", "\r\n").encode("utf-8"))
        ok["moved context: hunk 1 APPLIED, hunk 2 FAILED and printed"] = (
            [s for _, s in by["d.txt"]["states"]] == ["APPLIED", "FAILED"]
            and "line 25 CHANGED" in by["d.txt"]["failed_bodies"][0])
        ok["d.txt kept hunk 1 and its own edit"] = ((r / "d.txt").read_text(encoding="utf-8") ==
                                                    body.replace("line 5\n", "line 5 CHANGED\n")
                                                    .replace("line 24\n", "line 24 edited\n"))
        ok["failure count = 1 and dry run predicted the same"] = rep["failed"] == 1 and dry["failed"] == 1
        ok["intent check true where applied"] = all(by[p]["intent"] for p in ("a.txt", "b.txt", "c.txt", "new.txt"))
        f = {"deleted": False, "hunks": [{"header": "@@", "old": ["x"], "new": ["y"], "body": []}]}
        ok["AMBIGUOUS when the old block occurs twice"] = apply_hunks("x\nx\n", f)[1][0][1] == "AMBIGUOUS"
        rc = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "--repo", str(r), str(patch)],
                            capture_output=True, text=True)
        ok["CLI dry run on the applied tree exits 1 (d still failing)"] = rc.returncode == 1 and "FAILED" in rc.stdout
    finally:
        _rmtree(tmp)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    repo, write, pos, i = Path.cwd(), False, [], 0
    while i < len(argv):
        if argv[i] == "--repo" and i + 1 < len(argv):
            repo, i = Path(argv[i + 1]), i + 2
            continue
        if argv[i] == "--apply":
            write = True
        elif argv[i].startswith("--"):
            print(f"unknown option {argv[i]}")
            return 2
        else:
            pos.append(argv[i])
        i += 1
    if len(pos) != 1:
        print(__doc__)
        return 2
    try:
        rep = run(repo, Path(pos[0]), write)
    except (ValueError, OSError, UnicodeDecodeError, RuntimeError) as e:
        print(f"ERROR {e}")
        return 2
    for f in rep["files"]:
        print(f"{f['path']}  via {f['how']}  " + "  ".join(s for _, s in f["states"])
              + ("" if f["intent"] else "  (intent NOT met)"))
        for b in f.get("failed_bodies", []):
            print("    apply by hand:\n      " + b.replace("\n", "\n      "))
    print(f"{'APPLIED' if write else 'DRY RUN (use --apply to write)'}: {rep['failed']} hunk(s) need a hand")
    return 1 if rep["failed"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
