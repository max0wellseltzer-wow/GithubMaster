"""cloud_port_audit - find the Linux-only failures in tools written on a Windows PC before a cloud session hits them
(backs the cloud-port-audit skill; the mirror image of windows-port-audit).

Born from 2026-10-20: skill-health found 144 of 671 tools failing in a cloud (Linux) session, 143 of them from ONE
pattern, and three more Linux-only traps in the rest. Each check below is one of those scars:

  LONG_NAME_STAT   Path(x).is_file()/is_dir()/exists() in a function that also guards text-vs-path (len(str(x)) < N,
                   "\\n" not in x, isinstance(x, (str, Path))): Windows answers False for a long sentence, Linux
                   raises OSError "File name too long" (255 bytes). Quiet when the call sits in a try that catches
                   OSError, ValueError or Exception, or goes through os.path.isfile/isdir/exists.
  HOOK_NO_CHMOD    a function writes a file under hooks/ (pre-commit, pre-push, ...) and never calls chmod: Linux
                   git ignores a hook that is not executable. Windows runs it anyway.
  GPGSIGN_TEMP_REPO a file that git-inits a temporary repo and commits in it without setting commit.gpgsign: a
                   cloud container signs every commit globally and the test commit fails.
  PYTHON_NOT_PY3   a subprocess argv or shell string that starts with "python" (not sys.executable): many Linux
                   images have only python3.
  CRLF_SHEBANG     a file whose "#!" line ends in CRLF: the kernel looks for "/bin/sh\\r".
  WIN_PATH_LITERAL a string constant that is a Windows drive path (C:\\..., D:/...) outside comments and docstrings.
  WIN_ONLY_IMPORT  winreg, msvcrt, _winapi or os.startfile with no sys.platform / os.name guard in the file.

    python cloud_port_audit.py <root> [<root> ...] [--json]     # every .py under the roots; exit 1 when anything is found
    python cloud_port_audit.py --selftest                       # plants one file per trap plus a clean one; 9 checks
"""
from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

STAT_CALLS = {"is_file", "is_dir", "exists"}
TEXT_GUARD = re.compile(r"len\(str\(|\"\\n\" not in|'\\n' not in|isinstance\([^)]*\(str, Path\)")
HOOK_WORDS = re.compile(r"hooks|pre-commit|pre-push|post-commit|commit-msg", re.I)
WIN_PATH = re.compile(r"^[A-Za-z]:[\\/]")
WIN_ONLY = re.compile(r"\b(import winreg|import msvcrt|import _winapi|os\.startfile)\b")
PLATFORM_GUARD = re.compile(r"sys\.platform|os\.name|platform\.system")


def _catches_oserror(node: ast.Try) -> bool:
    for h in node.handlers:
        if h.type is None:
            return True
        names = [n.id for n in ast.walk(h.type) if isinstance(n, ast.Name)]
        if {"OSError", "ValueError", "Exception", "BaseException", "IOError"} & set(names):
            return True
    return False


def _guarded(stack: list[ast.AST]) -> bool:
    return any(isinstance(n, ast.Try) and _catches_oserror(n) for n in stack)


def _walk(node: ast.AST, stack: list[ast.AST]):
    """Yield (node, enclosing stack) for every node, stack innermost-last."""
    yield node, stack
    for child in ast.iter_child_nodes(node):
        yield from _walk(child, stack + [node])


def audit_file(path: Path) -> list[dict]:
    out: list[dict] = []
    raw = path.read_bytes()
    text = raw.decode("utf-8", errors="replace")
    if raw.startswith(b"#!") and b"\r\n" in raw.split(b"\n", 1)[0] + b"\n":
        out.append({"kind": "CRLF_SHEBANG", "file": str(path), "line": 1, "detail": "the #! line ends in CRLF"})
    if WIN_ONLY.search(text) and not PLATFORM_GUARD.search(text):
        m = WIN_ONLY.search(text)
        out.append({"kind": "WIN_ONLY_IMPORT", "file": str(path), "line": text[:m.start()].count("\n") + 1,
                    "detail": f"{m.group(1)} with no sys.platform / os.name guard"})
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        return out + [{"kind": "SYNTAX", "file": str(path), "line": exc.lineno or 0, "detail": str(exc.msg)}]
    docstrings = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body \
                and isinstance(n.body[0], ast.Expr) and isinstance(getattr(n.body[0], "value", None), ast.Constant):
            docstrings.add(id(n.body[0].value))
    has_tempdir = bool(re.search(r"TemporaryDirectory|mkdtemp", text))
    git_init = git_commit = gpgsign = False
    for node, stack in _walk(tree, []):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            v = node.value
            if WIN_PATH.match(v) and id(node) not in docstrings:
                out.append({"kind": "WIN_PATH_LITERAL", "file": str(path), "line": node.lineno, "detail": v[:60]})
            if v == "init":
                git_init = True
            if v == "commit":
                git_commit = True
            if "gpgsign" in v:
                gpgsign = True
            if v.startswith("python ") or v.startswith("python\t"):
                out.append({"kind": "PYTHON_NOT_PY3", "file": str(path), "line": node.lineno,
                            "detail": "shell string starts with 'python': use sys.executable"})
        if isinstance(node, ast.List) and node.elts and isinstance(node.elts[0], ast.Constant) \
                and node.elts[0].value in ("python", "py"):
            out.append({"kind": "PYTHON_NOT_PY3", "file": str(path), "line": node.lineno,
                        "detail": "argv starts with 'python': use sys.executable"})
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in STAT_CALLS:
            fn = next((s for s in reversed(stack) if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef))), None)
            body = ast.get_source_segment(text, fn) if fn is not None else text
            recv = node.func.value
            # the receiver must be the text itself: Path(<expr>) called on the spot, or a name this function bound to
            # a Path(...) built from text (Path(str(x)) or a Path(...) if <guard> else None); a loop variable from
            # iterdir() or a real path argument is not it
            textish = set()
            for a in ast.walk(fn) if fn is not None else []:
                if isinstance(a, ast.Assign) and len(a.targets) == 1 and isinstance(a.targets[0], ast.Name):
                    seg = ast.get_source_segment(text, a.value) or ""
                    if "Path(str(" in seg or ("Path(" in seg and TEXT_GUARD.search(seg)):
                        textish.add(a.targets[0].id)
            direct = isinstance(recv, ast.Call) and isinstance(recv.func, ast.Name) and recv.func.id == "Path"
            named = isinstance(recv, ast.Name) and recv.id in textish
            if body and TEXT_GUARD.search(body) and (direct or named) and not _guarded(stack):
                out.append({"kind": "LONG_NAME_STAT", "file": str(path), "line": node.lineno,
                            "detail": f".{node.func.attr}() on text that may not be a path, with no try/except OSError"})
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not re.match(r"_?selftest|test_", node.name):
            src = ast.get_source_segment(text, node) or ""      # selftests plant hook fixtures: not a shipped hook
            writes = re.search(r"\.(write_text|write_bytes)\(|open\([^)]*['\"]w", src)
            if writes and HOOK_WORDS.search(src) and "chmod" not in src and "S_IXUSR" not in src:
                out.append({"kind": "HOOK_NO_CHMOD", "file": str(path), "line": node.lineno,
                            "detail": f"{node.name}() writes a hook file and never chmods it"})
    if has_tempdir and git_init and git_commit and not gpgsign and ('"git"' in text or "'git'" in text):
        out.append({"kind": "GPGSIGN_TEMP_REPO", "file": str(path), "line": 0,
                    "detail": "git init + commit in a temp repo without `config commit.gpgsign false`"})
    return out


def audit(roots: list[Path]) -> list[dict]:
    found: list[dict] = []
    for root in roots:
        files = [root] if root.is_file() else sorted(p for p in root.rglob("*.py") if "__pycache__" not in p.parts
                                                      and ".git" not in p.parts)
        for f in files:
            try:
                found.extend(audit_file(f))
            except (OSError, RecursionError) as exc:
                found.append({"kind": "UNREADABLE", "file": str(f), "line": 0, "detail": str(exc)[:80]})
    return found


def _selftest() -> bool:
    import tempfile
    ok = {}
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        (d / "lens.py").write_text(
            "from pathlib import Path\n"
            "def load(arg):\n"
            "    p = Path(str(arg)) if isinstance(arg, (str, Path)) and len(str(arg)) < 400 and '\\n' not in str(arg) else None\n"
            "    if p is not None and p.is_file():\n        return p.read_text()\n    return str(arg)\n", encoding="utf-8")
        (d / "lens_fixed.py").write_text(
            "from pathlib import Path\n"
            "def load(arg):\n"
            "    p = Path(str(arg)) if isinstance(arg, (str, Path)) and len(str(arg)) < 400 else None\n"
            "    try:\n        ok = p is not None and p.is_file()\n    except (OSError, ValueError):\n        ok = False\n"
            "    return ok\n", encoding="utf-8")
        (d / "hook.py").write_text(
            "from pathlib import Path\n"
            "def install_hook(repo):\n    dest = repo / '.git' / 'hooks' / 'pre-commit'\n"
            "    dest.write_text('#!/bin/sh\\nexit 1\\n')\n    return dest\n", encoding="utf-8")
        (d / "gpg.py").write_text(
            "import subprocess, tempfile\n"
            "def t():\n    with tempfile.TemporaryDirectory() as r:\n"
            "        subprocess.run(['git', '-C', r, 'init'])\n        subprocess.run(['git', '-C', r, 'commit', '-m', 'x'])\n",
            encoding="utf-8")
        (d / "py.py").write_text("import subprocess\nsubprocess.run(['python', 'x.py'])\n", encoding="utf-8")
        (d / "crlf.py").write_bytes(b"#!/usr/bin/env python\r\nprint(1)\r\n")
        (d / "win.py").write_text('import winreg\nROOT = "C:\\\\Autotrade"\n', encoding="utf-8")
        (d / "clean.py").write_text(
            '"""Doc mentions C:\\\\Users but that is a docstring."""\nimport sys, os\nfrom pathlib import Path\n'
            "def ok(root):\n    return Path(root).is_dir() and os.path.isfile(str(root))\n"
            "def run():\n    import subprocess\n    subprocess.run([sys.executable, 'x.py'])\n"
            "if sys.platform == 'win32':\n    import msvcrt\n", encoding="utf-8")
        f = audit([d])
        by = {}
        for it in f:
            by.setdefault(it["kind"], []).append(Path(it["file"]).name)
        ok["LONG_NAME_STAT caught in lens.py, not in the try/except fix"] = by.get("LONG_NAME_STAT") == ["lens.py"]
        ok["HOOK_NO_CHMOD caught"] = by.get("HOOK_NO_CHMOD") == ["hook.py"]
        ok["GPGSIGN_TEMP_REPO caught"] = by.get("GPGSIGN_TEMP_REPO") == ["gpg.py"]
        ok["PYTHON_NOT_PY3 caught"] = by.get("PYTHON_NOT_PY3") == ["py.py"]
        ok["CRLF_SHEBANG caught"] = by.get("CRLF_SHEBANG") == ["crlf.py"]
        ok["WIN_PATH_LITERAL caught, docstring ignored"] = by.get("WIN_PATH_LITERAL") == ["win.py"]
        ok["WIN_ONLY_IMPORT caught, guarded import ignored"] = by.get("WIN_ONLY_IMPORT") == ["win.py"]
        ok["clean.py raises nothing"] = not any(Path(it["file"]).name == "clean.py" for it in f)
        ok["planted bad input: a non-folder root is reported, not a crash"] = (
            audit([d / "nowhere"]) == [] and any(it["kind"] == "SYNTAX" for it in audit_file(_write(d, "bad.py", "def (:\n"))))
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def _write(d: Path, name: str, text: str) -> Path:
    p = d / name
    p.write_text(text, encoding="utf-8")
    return p


HIGH = {"LONG_NAME_STAT", "HOOK_NO_CHMOD", "GPGSIGN_TEMP_REPO", "CRLF_SHEBANG", "WIN_ONLY_IMPORT", "SYNTAX", "UNREADABLE"}
# LOW: PYTHON_NOT_PY3 and WIN_PATH_LITERAL are often test fixtures or examples (winlint, winbypass); shown with --all


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    roots = [Path(a) for a in argv if not a.startswith("--")]
    found = audit(roots)
    high = [it for it in found if it["kind"] in HIGH]
    shown = found if "--all" in argv else high
    if "--json" in argv:
        print(json.dumps(shown, indent=1))
    else:
        for it in shown:
            print(f"{it['kind']:<18} {it['file']}:{it['line']}  {it['detail']}")
        counts = {}
        for it in found:
            counts[it["kind"]] = counts.get(it["kind"], 0) + 1
        print(f"cloud-port-audit: {len(high)} HIGH finding(s), {len(found) - len(high)} low (--all shows them) "
              + (json.dumps(counts, sort_keys=True) if found else "- clean"))
    return 1 if high else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
