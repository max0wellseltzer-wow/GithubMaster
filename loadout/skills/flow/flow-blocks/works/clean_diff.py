"""clean-diff's engine: what a reviewer would send back, found by code before the pull request is opened.

    scan     FINDINGS.json over the lines this branch adds since `base`: secrets (staged-secret-scan), swallowed errors,
             tests made weaker, checks switched off, comments that only repeat their line, leftovers
    rescan   the same scan now: every finding gone, or waived in WAIVED.json {id: why, in four words or more}; a secret can never be
             waived; and the suite (--set suite="...") passes
    words    gate: MESSAGE.md's first line fits, names no file the diff does not touch, and leaves no big file out
"""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

from workkit import SKILLS, Bench, Job, broken, done, git, main, reason, tail, word_list

sys.path.insert(0, str(SKILLS / "staged-secret-scan"))
import staged_scan  # noqa: E402
from red_lock import tested  # noqa: E402

BYPASS = re.compile(r"--no-verify|SKIP=\w+ git commit|core\.hooksPath\s*=?\s*/dev/null")
OFF = re.compile(r"@(?:pytest\.mark\.|unittest\.)?skip\b|pytest\.skip\(|\bxfail\b|\b(?:it|test|describe)\.skip\(|eslint-disable|# *type: *ignore|# *noqa\b(?!:)")
LEFT = re.compile(r"^(<<<<<<<|>>>>>>>)|\bbreakpoint\(\)|\bi?pdb\.set_trace|\bdebugger;|\bconsole\.log\(|(?:#|//|/\*|<!--).*\b(?:TODO|FIXME|XXX)\b|\b(?:TODO|FIXME|XXX)(?:\(|:)")
ASSERT = re.compile(r"\bassert\w*\b|\bexpect\(|\.check\(|\.expect\(")
HOLLOW = re.compile(r"\bassert\s+(?:True|1)\b\s*(?:,|#|$)|expect\(true\)\.toBe\(true\)")
CODE = (".py", ".js", ".ts", ".tsx", ".sh", ".ps1")


def branch_point(job: Job) -> str:
    base = job.var("base", "origin/HEAD")
    for name in (base, "origin/master", "origin/main", "master", "main"):
        found = git(job.repo, "merge-base", name, "HEAD").strip()
        if found:
            return found
    broken(f"no base commit: --set base=<branch or commit> (tried {base})")


def added(repo: Path, base: str) -> tuple[dict, dict]:
    """{file: [(line number, text)]} of the lines added since base (new files whole), and {file: [removed text]}."""
    plus, minus, name, at = {}, {}, "", 0
    for line in git(repo, "diff", "-U0", "--no-color", "--no-ext-diff", "--src-prefix=a/", "--dst-prefix=b/", base).splitlines():
        if line.startswith("+++ "):
            name = line[6:].rstrip("\t") if line.startswith("+++ b/") else ""       # git ends a name that holds a space with a tab
        elif line.startswith("--- "):
            name = line[6:].rstrip("\t") if line.startswith("--- a/") else ""
        elif line.startswith("@@"):
            at = int(re.search(r"\+(\d+)", line).group(1))
        elif line.startswith("+") and name:
            plus.setdefault(name, []).append((at, line[1:]))
            at += 1
        elif line.startswith("-") and name:
            minus.setdefault(name, []).append(line[1:])
    for name in git(repo, "ls-files", "-o", "--exclude-standard").splitlines():
        data = (repo / name).read_bytes() if (repo / name).is_file() else b"\0"
        if b"\0" not in data:
            plus[name] = list(enumerate(data.decode("utf-8", "replace").splitlines(), 1))
    plus.pop(".claude/flow/lessons.jsonl", None)      # the runner wrote that one
    return plus, minus


def says_nothing(node: ast.stmt) -> bool:
    """pass, ..., continue, or a return of nothing: the error is gone and nobody was told."""
    if isinstance(node, ast.Return):
        return node.value is None or (isinstance(node.value, ast.Constant) and not node.value.value) or (isinstance(node.value, (ast.List, ast.Dict)) and not ast.unparse(node.value).strip("[]{}"))
    return isinstance(node, (ast.Pass, ast.Continue)) or (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant))


def swallowed(text: str) -> list[int]:
    """Lines of `except` handlers that catch everything and do nothing with the error."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler):
            wide = node.type is None or (isinstance(node.type, ast.Name) and node.type.id in ("Exception", "BaseException"))
            if wide and all(says_nothing(x) for x in node.body):
                found.append(node.lineno)
    return found


def restates(comment: str, code: str) -> bool:
    said = {w for w in word_list(comment)} - {"the", "and", "for", "this", "then", "now", "with", "from", "into"}
    there = set(word_list(re.sub(r"[_.()]", " ", code)))
    return len(said) >= 2 and bool(there) and all(any(w.rstrip("s") == t.rstrip("s") or w in t for t in there) for w in said)


def findings(job: Job) -> list[dict]:
    repo, found = job.repo, []
    base = branch_point(job)
    plus, minus = added(repo, base)
    commits = git(repo, "rev-list", f"{base}..HEAD").split()
    if not plus and not minus and not commits:
        broken(f"nothing to look at: no line differs from {base[:9]}. Name what this work started from: --set base=<commit>")

    def add(kind: str, name: str, line: int, text: str) -> None:
        found.append({"id": f"{kind}:{name}:{line}", "kind": kind, "file": name, "line": line, "text": text.strip()[:140]})

    for name, lines in plus.items():
        mine = {n for n, _ in lines}
        for _, line, code, shown in staged_scan.scan_text(name, "\n".join(t for _, t in lines)):
            add("secret", name, lines[line - 1][0] if 0 < line <= len(lines) else line, f"{code} {shown}")
        for line, text in lines:
            if re.match(r"(<<<<<<<|>>>>>>>) ", text) and not name.endswith(CODE):       # a merge left half done breaks any file
                add("leftover", name, line, text)
        if not name.endswith(CODE):
            continue
        whole = (repo / name).read_text(encoding="utf-8", errors="replace") if (repo / name).is_file() else ""
        for line in swallowed(whole) if name.endswith(".py") else []:
            if line in mine:
                add("swallowed", name, line, whole.splitlines()[line - 1])
        texts = dict(lines)
        for line, text in lines:
            if "re.compile(" in text:                # a rule about these words, not one of them
                continue
            for kind, rule in (("bypass", BYPASS), ("switched-off", OFF), ("leftover", LEFT)):
                own = kind == "bypass" and name.endswith(".py") and tested(whole, line)       # a test makes its own throwaway repo
                if rule.search(text) and not own:
                    add(kind, name, line, text)
            comment = re.match(r"^\s*(?:#|//)\s*(\w.*)$", text)
            if comment and restates(comment.group(1), texts.get(line + 1, "")):
                add("restates", name, line, text)
    for one in commits:                 # taken out later, a key is still pushed with the commit that held it
        was = "\n".join(t[1:] for t in git(repo, "show", "--no-color", "--no-ext-diff", "--format=", "-U0", one).splitlines() if t.startswith("+"))
        for _, _, code, shown in staged_scan.scan_text(one, was):
            if not any(f["kind"] == "secret" and shown in f["text"] for f in found):
                add("secret", f"commit {one[:9]}", 0, f"{code} {shown}")
    for name in sorted(minus):
        if re.search(r"(^|/)(tests?[_/.]|test_)|[._]test\.", name) and name.endswith(CODE):
            was, now = (sum(bool(ASSERT.search(t)) and not HOLLOW.search(t) for t in side) for side in (minus[name], [t for _, t in plus.get(name, [])]))
            if was > now:
                add("weaker-test", name, 0, f"{was} checks taken out, {now} put in")
    return found


def since(job: Job) -> str:
    """What was looked at: the owner may have meant fewer commits than the default base gives."""
    base = branch_point(job)
    return f"since {base[:9]} ({len(git(job.repo, 'rev-list', f'{base}..HEAD').split())} commits; another start: --set base=<commit>)"


def scan(job: Job) -> None:
    found = findings(job)
    job.save("FINDINGS.json", found)
    done("done", *[f"{f['id']}  {f['text']}" for f in found], f"{len(found)} findings {since(job)}")


def rescan(job: Job) -> None:
    waived = job.load("WAIVED.json") if (job.dir / "WAIVED.json").is_file() else {}
    now = findings(job)
    left = [f for f in now if f["kind"] == "secret" or not reason(waived.get(f["id"]))]
    suite = job.vars.get("suite", "")
    code, said, _ = job.sh(suite) if suite else (0, "", 0)
    lines = [f"{f['id']}  {f['text']}" for f in left] + [f"the suite is red: {tail(said)}"] * bool(code)
    done("fail" if left or code else "pass", *lines, f"{len(left)} open, {len(now) - len(left)} waived, suite "
         f"{'red' if code else 'green' if suite else 'not given'}")


def words(job: Job) -> None:
    text, (plus, minus) = job.text("MESSAGE.md").strip(), added(job.repo, branch_point(job))
    named = git(job.repo, "diff", "--name-only", "-z", branch_point(job)).split("\0")       # a binary file has no lines, and is touched all the same
    touched, first = set(plus) | set(minus) | set(named) - {""}, (text.splitlines() or [""])[0]
    bad = [f"the first line has {len(first)} characters (72 at most)"] * (not 0 < len(first) <= 72)
    bad += ["the first line says nothing: " + first] * bool(re.fullmatch(r"(?i)(update|fix|changes?|misc|wip|various.*|cleanup)\W*", first))
    for name in re.findall(r"`([\w./-]+\.\w{1,5})`", text):
        bad += [f"it names `{name}`, which this diff does not touch"] * (not any(t == name or t.endswith("/" + name) for t in touched))
    size = {t: len(plus.get(t, [])) + len(minus.get(t, [])) for t in touched}
    whole = sum(size.values()) or 1
    for name, lines in size.items():
        parts = {Path(name).name.lower(), Path(name).stem.lower(), Path(name).parent.name.lower()} - {""}
        if lines / whole > 0.3 and not any(p in text.lower() for p in parts):
            bad.append(f"{name} is {lines * 100 // whole}% of the diff and the message never mentions it")
    done("refused" if bad else "done", *bad, f"{len(touched)} files, {whole} lines, " + ("the suite was green" if job.vars.get("suite") else "no suite was run: none was given"))


def selftest() -> int:
    b = Bench("clean_diff", {"app.py": "x = 1\n", "test_app.py": "assert 1 < 2\nassert 2\nassert 3\n"})
    first = git(b.repo, "rev-parse", "HEAD").strip()
    b.job.vars.update(base=first, suite="python test_app.py")
    b.write({"app.py": "x = 1\n# load the config file\nconfig = load(file)\ntry:\n    go()\nexcept Exception:\n    pass\n",
             "test_app.py": "assert 1 < 2\nassert True\nassert True  # later\n", "key.py": "token = '" + "ghp_" + "a1B2" * 9 + "'\n"})
    text = b.expect("a dirty branch", scan, "done")
    for kind in ("secret:key.py", "swallowed:app.py:6", "restates:app.py:2", "weaker-test:test_app.py"):
        b.check(f"scan missed {kind}", kind in text)
    b.check("a secret was printed whole", "a1B2a1B2" not in text)
    b.job.save("WAIVED.json", {f["id"]: "it is meant to be so" for f in b.job.load("FINDINGS.json")})
    b.expect("a waived secret", rescan, "fail", "secret:key.py")
    (b.repo / "key.py").unlink()
    b.expect("all else waived", rescan, "pass", "3 waived")
    (b.job.dir / "WAIVED.json").unlink()
    b.write({"app.py": "x = 2\n", "test_app.py": "assert 1\nassert 2\nassert 3\nassert 0\n"})
    b.expect("a red suite", rescan, "fail", "suite is red")
    b.write({"test_app.py": "assert 1\nassert 2\nassert 3\nassert 4\n"})
    b.expect("a clean branch", rescan, "pass", "0 open")
    git(b.repo, "config", "diff.noprefix", "true")
    b.write({"my app.py": "breakpoint()\ntry:\n    go()\nexcept Exception:\n    return_ = 1\n", "b.py": "def f():\n    try:\n        go()\n    except Exception:\n        return None\n", "notes.md": "<<<<<<< HEAD\nx\n"})
    b.commit("three more")
    said = b.expect("a name with a space, git's own prefix setting, a page left in conflict", scan, "done", "leftover:my app.py:1")
    b.check("an error returned as nothing, or a conflict in a page, got by", "swallowed:b.py:4" in said and "leftover:notes.md:1" in said)
    b.write({"key.txt": "ghp_" + "a1B2" * 9 + "\n"})
    b.commit("oops")
    (b.repo / "key.txt").unlink()
    b.commit("take the key out")
    b.expect("a key that is out again but still in a commit", scan, "done", "secret:commit")
    b.job.vars["base"] = "HEAD"
    b.expect("a branch that is compared with itself", scan, "", "nothing to look at")
    b.job.vars["base"] = first
    for name in ("my app.py", "b.py", "notes.md"):
        (b.repo / name).unlink()
    b.job.save("MESSAGE.md", "Update\n\nSee `other.py`.\n")
    said = b.expect("a message about nothing", words, "refused", "says nothing")
    b.check("a file that is not in the diff got by", "`other.py`" in said and "never mentions" in said)
    b.job.save("MESSAGE.md", "Set x to 2 in `app.py`, with a fourth check in test_app\n")
    b.expect("a message about this diff", words, "done", "the suite was green")
    (b.repo / "app.zip").write_bytes(b"PK\0\0")
    b.commit("a zip")
    b.job.save("MESSAGE.md", "Set x to 2 in `app.py` and pack `app.zip`, with a check in test_app\n")
    del b.job.vars["suite"]
    b.expect("a binary file the diff does touch, and no suite", words, "done", "no suite was run")
    b.expect("the start is named", scan, "done", f"since {first[:9]}")
    return b.end()


if __name__ == "__main__":
    main({"scan": scan, "rescan": rescan, "words": words}, selftest)
