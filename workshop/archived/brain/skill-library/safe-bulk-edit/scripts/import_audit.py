"""import_audit.py - review an auto-fix diff (ruff --fix, isort, a peer's tidy-up) for what it really removed:
imports LOST or GAINED per Python file (by AST, so moved or reordered lines are not noise), lost imports that were
availability probes (inside try/except ImportError - they look unused to a linter), and removed `noqa` comments,
naming the ones that carried a reason. Read-only.

    python import_audit.py [--repo DIR] [--base HEAD] [--staged] [FILE ...]
    python import_audit.py --selftest

Default compares <base>:path with the working tree for every changed .py file (git diff --name-only <base>);
--staged compares <base> with the index instead (git diff --cached). Lines:
    path  LOST [...]  GAINED [...]
    path  PROBE_LOST pyarrow (line 12: inside try/except ImportError - an availability probe, keep it)
    path  NOQA_REASON_LOST line 7: '# noqa: E402 - sys.path is set above'
    path  NOQA_REMOVED line 9: '# noqa: F401'
Exit 0 nothing lost, 1 a LOST import / PROBE_LOST / NOQA_REASON_LOST, 2 bad arguments or git failure.
From session max-24 (2026-10-23, transcript L11578-L11814): 50 orphan files from an unknown ruff --fix had dropped a
pyarrow availability probe and stripped `noqa: E402` comments that explained the import order (RUF100 removes a
noqa for a rule that is not enabled). Prototype: scratchpad orphan_imports.py.
"""
from __future__ import annotations

import ast
import re
import subprocess
import sys
import tempfile
from pathlib import Path

NOQA = re.compile(r"#\s*noqa\b[^\n]*", re.I)
PROBE_EXC = {"ImportError", "ModuleNotFoundError", "Exception", "BaseException"}


def git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True)


def _name(node: ast.AST, alias: ast.alias) -> str:
    if isinstance(node, ast.ImportFrom):
        return f"{'.' * node.level}{node.module or ''}:{alias.asname or alias.name}"
    return alias.asname or alias.name


def imports(src: str) -> tuple[set[str], dict[str, int]]:
    """(all imported names, probe names -> line) ; a probe is an import inside a try whose handler catches
    ImportError (or a bare / broad except)."""
    tree = ast.parse(src)
    names, probes = set(), {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names |= {_name(node, a) for a in node.names}
        if isinstance(node, ast.Try):
            caught = set()
            for h in node.handlers:
                if h.type is None:
                    caught.add("BaseException")
                for t in ([h.type] if h.type is not None else []):
                    for e in (t.elts if isinstance(t, ast.Tuple) else [t]):
                        if isinstance(e, ast.Name):
                            caught.add(e.id)
            if caught & PROBE_EXC:
                for stmt in node.body:
                    for sub in ast.walk(stmt):
                        if isinstance(sub, (ast.Import, ast.ImportFrom)):
                            for a in sub.names:
                                probes[_name(sub, a)] = sub.lineno
    return names, probes


def noqas(src: str) -> list[tuple[int, str]]:
    out = []
    for i, line in enumerate(src.splitlines(), 1):
        m = NOQA.search(line)
        if m:
            out.append((i, m.group(0).strip()))
    return out


def has_reason(comment: str) -> bool:
    """'# noqa: E402 - sys.path set above' has a reason; '# noqa: F401' or '# noqa' does not."""
    rest = re.sub(r"^#\s*noqa\s*(:\s*[A-Z]+[0-9]+(\s*,\s*[A-Z]+[0-9]+)*)?", "", comment, flags=re.I).strip()
    return bool(re.search(r"[A-Za-z]{3,}", rest))


def audit_pair(path: str, old: str, new: str) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    try:
        on, op = imports(old)
        nn, _ = imports(new)
    except SyntaxError as e:
        return [("SYNTAX", f"{path} {e}")]
    lost, gained = on - nn, nn - on
    if lost or gained:
        out.append(("LOST" if lost else "GAINED", f"{path}  LOST {sorted(lost)}  GAINED {sorted(gained)}"))
    for n in sorted(lost & set(op)):
        out.append(("PROBE_LOST", f"{path}  PROBE_LOST {n} (line {op[n]}: inside try/except ImportError - an "
                                  "availability probe, keep it)"))
    new_comments = [c for _, c in noqas(new)]
    for ln, c in noqas(old):
        if c in new_comments:
            new_comments.remove(c)
            continue
        kind = "NOQA_REASON_LOST" if has_reason(c) else "NOQA_REMOVED"
        out.append((kind, f"{path}  {kind} line {ln}: {c!r}"))
    return out


def run(repo: Path, base: str, staged: bool, files: list[str]) -> tuple[list[tuple[str, str]], str | None]:
    if not files:
        r = git(repo, "diff", "--name-only", *(["--cached"] if staged else []), base)
        if r.returncode != 0:
            return [], r.stderr.decode("utf-8", "replace").strip()
        files = [f for f in r.stdout.decode("utf-8", "replace").split("\n") if f.strip()]
    found: list[tuple[str, str]] = []
    for f in files:
        if not f.endswith(".py"):
            continue
        o = git(repo, "show", f"{base}:{f}")
        if o.returncode != 0:
            found.append(("NEW_FILE", f"{f}  not in {base} (new file; nothing to lose)"))
            continue
        if staged:
            n = git(repo, "show", f":{f}")
            if n.returncode != 0:
                found.append(("DELETED", f"{f}  deleted in the index"))
                continue
            new_b = n.stdout
        else:
            p = repo / f
            if not p.exists():
                found.append(("DELETED", f"{f}  deleted in the working tree"))
                continue
            new_b = p.read_bytes()
        found += audit_pair(f, o.stdout.decode("utf-8-sig", "replace"), new_b.decode("utf-8-sig", "replace"))
    return found, None


HARD = {"LOST", "PROBE_LOST", "NOQA_REASON_LOST", "SYNTAX"}


def _selftest() -> int:
    ok: dict[str, bool] = {}
    old = ("import os\nimport sys\nsys.path.insert(0, '.')\n"
           "import helper  # noqa: E402 - sys.path is set above\n"
           "try:\n    import pyarrow  # probe\nexcept ImportError:\n    pyarrow = None\n"
           "from json import dumps  # noqa: F401\n")
    new = ("import os\nimport re\nimport sys\nsys.path.insert(0, '.')\n"
           "import helper\n"
           "pyarrow = None\n"
           "from json import dumps\n")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        t = Path(td)
        for a in (["init", "-q"], ["config", "user.email", "t@t"], ["config", "user.name", "t"]):
            git(t, *a)
        (t / "m.py").write_text(old, encoding="utf-8")
        (t / "same.py").write_text("import os\n", encoding="utf-8")
        (t / "notes.txt").write_text("x\n", encoding="utf-8")
        git(t, "add", "m.py", "same.py", "notes.txt")
        git(t, "commit", "-qm", "base")
        (t / "m.py").write_text(new, encoding="utf-8")                  # the planted auto-fix
        (t / "same.py").write_text("import os\n\n", encoding="utf-8")    # whitespace only
        (t / "notes.txt").write_text("y\n", encoding="utf-8")
        f, err = run(t, "HEAD", False, [])
        kinds = [k for k, _ in f]
        text = "\n".join(m for _, m in f)
        ok["working tree: planted dropped probe import is PROBE_LOST"] = "PROBE_LOST" in kinds and "pyarrow" in text
        ok["... and LOST lists it, GAINED lists re"] = "LOST ['pyarrow']" in text and "GAINED ['re']" in text
        ok["noqa with a reason stripped is NOQA_REASON_LOST"] = any(
            k == "NOQA_REASON_LOST" and "E402" in m for k, m in f)
        ok["bare noqa removed is only NOQA_REMOVED"] = any(k == "NOQA_REMOVED" and "F401" in m for k, m in f)
        ok["an unchanged import set reports nothing for that file"] = "same.py" not in text
        ok["non-.py files are skipped"] = "notes.txt" not in text
        fs, _ = run(t, "HEAD", True, [])
        ok["--staged sees nothing when nothing is staged"] = fs == []
        git(t, "add", "m.py")
        fs, _ = run(t, "HEAD", True, [])
        ok["--staged sees the staged auto-fix"] = any(k == "PROBE_LOST" for k, _ in fs)
        _, err = run(t, "NO_SUCH_REF", False, [])
        ok["a bad base is an error, not a clean pass"] = err is not None
    ok["has_reason reads codes vs prose"] = has_reason("# noqa: E402 - path set above") and not has_reason(
        "# noqa: E402, F401") and not has_reason("# noqa")
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"selftest {sum(ok.values())}/{len(ok)}")
    return 0 if all(ok.values()) else 1


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--selftest" in argv:
        return _selftest()
    repo, base, files, staged = Path("."), "HEAD", [], "--staged" in argv
    it = iter([a for a in argv if a != "--staged"])
    for a in it:
        if a == "--repo":
            repo = Path(next(it, "."))
        elif a == "--base":
            base = next(it, "HEAD")
        elif a.startswith("--"):
            print(__doc__)
            return 2
        else:
            files.append(a)
    found, err = run(repo, base, staged, files)
    if err:
        print(f"ERROR {err}")
        return 2
    for _, m in found:
        print(m)
    hard = [k for k, _ in found if k in HARD]
    print(f"IMPORT_AUDIT {'CLEAN' if not hard else 'REVIEW'} - {len(found)} finding(s), {len(hard)} to review")
    return 1 if hard else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
