"""The git pre-commit hook that refuses a commit holding a placeholder where protected code belongs.

    git pre-commit hook:  python -S -B <git folder>/ghm-githooks/unfiltered_githook.py
    python unfiltered_githook.py --selftest

Only lines being added are read (`git diff --cached -U0`). An added line is refused when either is true:
- it names a block that .claude/.simplify-ignore-cache/ holds right now (any file: the code is hidden at this moment);
- in a file that is not prose, it ends in a comment that is only `BLOCK_<8 hex>` with an optional `: reason`, which is
  the form the hiding tool writes. This one still works after the cache is gone.
A line the same commit also removes is a line moved, already in history, and passes. Not seen: `git commit --no-verify`,
`git stash`, a placeholder in a .md, .rst or .txt file once the cache is gone, and one glued to code with no comment.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

CACHE = Path(".claude") / ".simplify-ignore-cache"
PROSE = (".md", ".mdx", ".rst", ".txt")
NAMED = re.compile(r"\bBLOCK_([0-9a-f]{8})\b")
COMMENT = re.compile(r"(?://|/\*|<!--|\(\*|#|--|;|%|^\s*\*)[ \t]*(BLOCK_[0-9a-f]{8})(?::.*?)?[ \t]*(?:\*/\}?|-->|\*\))?\s*$")


def held(tops: list) -> set:
    """The hashes of the blocks that are hidden right now: the cache names one file `<id>.block.<hash>` for each."""
    return {f.name.rsplit(".", 1)[1] for top in tops for f in (Path(top) / CACHE).glob("*.block.*")}


def placeholders(diff: str, hidden: set) -> list:
    """(file, BLOCK_name) for every added line of a unified diff that stands where code belongs, once each."""
    added, removed, name, body = [], set(), "", False
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            body = False
        elif not body and line.startswith("+++ "):
            name = line[4:].removeprefix("b/").rstrip("\t")
        elif line.startswith("@@"):
            body = True
        elif body and line.startswith("+"):
            added.append((name, line[1:]))
        elif body and line.startswith("-"):
            removed.add(line[1:].strip())
    out = []
    for name, line in added:
        found = [f"BLOCK_{h}" for h in NAMED.findall(line) if h in hidden]
        if not found and not name.lower().endswith(PROSE) and (m := COMMENT.search(line)):
            found = [m[1]]
        if line.strip() not in removed:
            out += [(name, block) for block in found if (name, block) not in out]
    return out


def main() -> int:
    def git(*args: str) -> str:
        return subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout

    diff = git("diff", "--cached", "-U0", "--no-color", "--text", "--no-textconv", "--no-ext-diff",
               "--src-prefix=a/", "--dst-prefix=b/", "--diff-filter=AMR")
    tops = [git("rev-parse", "--show-toplevel").strip() or ".", os.environ.get("CLAUDE_PROJECT_DIR") or "."]
    found = placeholders(diff, held(tops))
    for name, block in found:
        print(f"[unfiltered.commit] {name} holds {block}, a placeholder, where code belongs. Put the code back (a "
              "simplify-ignore session restores it when it stops), then `git add` the file again.", file=sys.stderr)
    import hookchain            # copied beside this file by the installer
    return 1 if hookchain.others("pre-commit", __file__) or found else 0


def selftest() -> int:
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")   # fixtures answer to no machine's git config
    os.environ.pop("CLAUDE_PROJECT_DIR", None)
    import importlib.util
    import tempfile
    mark = "BLOCK_" + "de115a1d"
    bad = []

    def read(name: str, line: str, hidden: tuple = (), before: str = "") -> bool:
        minus = f"-{before}\n" if before else ""
        diff = f"diff --git a/{name} b/{name}\n--- a/{name}\n+++ b/{name}\n@@ -1 +1 @@\n{minus}+{line}\n"
        return bool(placeholders(diff, set(hidden)))

    for name, line in (("a.js", f"  // {mark}: perf-critical"), ("a.py", f"# {mark}"), ("a.css", f"/* {mark} */"),
                       ("a.jsx", f"  {{/* {mark} */}}"), ("a.html", f"<!-- {mark}: x -->"), ("a.sql", f"-- {mark}"),
                       ("a.c", f"run(); // {mark}"), ("a.java", f" * {mark}")):
        bad += [f"let through: {name}: {line}"] * (not read(name, line))
    for name, line in (("a.py", f"ID = '{mark}'"), ("a.sh", f"printf '// {mark}'"), ("a.py", "# BLOCK_SIZE_LIMIT"),
                       ("a.c", "// BLOCK_deadbeef00"), ("DOC.md", f"// {mark}: perf-critical"), ("a.js", f"// see {mark}")):
        bad += [f"refused: {name}: {line}"] * read(name, line)
    bad += ["a hidden block named in prose was let through"] * (not read("DOC.md", f"the {mark} part", ("de115a1d",)))
    bad += ["a moved line was refused"] * read("a.js", f"    // {mark}", before=f"// {mark}")
    plus = f"diff --git a/a.js b/a.js\n--- a/a.js\n+++ b/a.js\n@@ -0,0 +1,2 @@\n+++ i;\n+// {mark}\n"
    bad += [f"an added line starting ++ was read as a file name: {placeholders(plus, set())}"] * (placeholders(plus, set()) != [("a.js", mark)])
    with tempfile.TemporaryDirectory() as tmp:               # end to end: a real pre-commit hook, a real commit
        here = Path(__file__).resolve().parent
        spec = importlib.util.spec_from_file_location("unfiltered_install", here / "install.py")
        install = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(install)
        top = Path(tmp)
        run = lambda *a: subprocess.run(["git", *a], cwd=top, capture_output=True, text=True)  # noqa: E731
        for setup in (("init", "-q"), ("config", "user.email", "t@t"), ("config", "user.name", "t"),
                      ("config", "commit.gpgsign", "false")):
            run(*setup)
        bad += ["not written"] * ("pre-commit written" not in install.install(top))
        (top / "a.js").write_text("// simplify-ignore-start\nfast();\n// simplify-ignore-end\n", encoding="utf-8")
        run("add", "a.js")
        bad += ["the real code was refused"] * (run("commit", "-qm", "code").returncode != 0)
        (top / "a.js").write_text(f"// {mark}\n", encoding="utf-8")
        run("add", "a.js")
        done = run("commit", "-qm", "wip")
        bad += ["a placeholder was committed"] * (done.returncode == 0)
        bad += ["the refusal did not name the file and block"] * (f"a.js holds {mark}" not in done.stderr)
        (top / CACHE).mkdir(parents=True)
        (top / CACHE / "0123.block.de115a1d").write_text("fast();", encoding="utf-8")
        (top / "a.js").write_text(f"x = '{mark}'\n", encoding="utf-8")      # no comment: only the cache can tell
        run("add", "a.js")
        bad += ["a block the cache holds was committed"] * (run("commit", "-qm", "cached").returncode == 0)
    for item in bad:
        print("  " + item)
    print("UNFILTERED.COMMIT FAILED" if bad else "UNFILTERED.COMMIT OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else sys.exit(main())
