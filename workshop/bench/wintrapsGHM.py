"""wintraps - candidates for the traps that Windows adds to code written on Linux. Reads every .py under loadout/ and
workshop/bench/ with ast and reports, file:line, each place that matches a rule. It finds CANDIDATES by reading the
code: it does not run Windows, and a hit can be safe where it stands (a path that cannot reach the trap, a call a
caller already guards). The repo is developed in a Linux cloud and used on Max's Windows PC; three reviews found
the same Windows traps by reading, which is why this reads too.

    python -B workshop/bench/wintrapsGHM.py              # counts by rule, the 20 files with most hits
    python -B workshop/bench/wintrapsGHM.py --rule shlex-split   # every hit of one rule, file:line and the code
    python -B workshop/bench/wintrapsGHM.py --json FILE  # every hit, as JSON
    python -B workshop/bench/wintrapsGHM.py --selftest   # each rule fires on its planted example, not on the safe form

Rules (why, in a line; the safe form is what the selftest checks):
    shlex-split      shlex.split reads backslashes as escapes, so C:\\Users\\max becomes C:Usersmax.
                     Safe: posix=False.
    rename-no-retry  os.replace, os.rename, shutil.move and a one-argument Path.replace/rename raise when another
                     process holds the file open (Windows will not replace an open file). Safe: in the body of a try,
                     inside a loop of the same function, whose handler catches PermissionError (or OSError, Exception, a
                     bare except) and has no raise, return or break at its top level. A loop alone is not (a loop over
                     files tries each once), nor a try alone, nor one that only re-raises or catches other errors. A hit
                     in a hook's file (the usage lines atop its docstring name a hook event) says so: hooks of one start,
                     or of parallel calls, run at once, so there two processes can really meet (ticket 49).
    no-encoding      open() in text mode, read_text and write_text without encoding=: Windows reads the locale code
                     page (cp1252), so UTF-8 text comes back wrong or fails. Safe: encoding=, or binary mode.
    print-content    print of file text: a cp1252 stdout raises on characters outside it. Safe: the file calls
                     stdout.reconfigure(errors=...).
    stdin-text       sys.stdin.read() and json.load(sys.stdin) decode with the console code page; hook JSON with
                     non-ASCII text arrives garbled. Safe: sys.stdin.buffer.read().decode("utf-8").
    posix-path       a literal /tmp, /home, /root, /usr, /var, /etc, /opt or /Users path is not on Windows. Safe:
                     tempfile.gettempdir(), Path.home(), a path built from a known folder.
    subprocess-str   a string passed to subprocess without shell=True: Linux reads it as one program name, Windows
                     as a command line, so quoting and spaces in a path differ. Safe: a list of arguments.
    python3-mode     the command python3 is not on every Windows install (the launcher is py or python), and
                     Windows has no executable bit: os.access(X_OK), chmod and st_mode are not reliable there.
                     Safe: sys.executable, and a check of the file's content instead of its mode.
    newline-hash     text mode writes \\n as \\r\\n on Windows, so a file's bytes (a hash, a filecmp) differ between
                     the two systems. Fires only in a file that compares bytes. Safe: newline="\\n" or binary.

Not counted: docstrings, the bodies of selftest() functions and a module-level CASES list. Those hold the words
about a trap and the planted examples the selftests run, so they would count as traps in the code they describe.
Standard library only, and settings_merge.LOADOUT for the folder it reads.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "loadout"))
from settings_merge import LOADOUT  # noqa: E402  (the one folder of pieces; the same one every installer finds)

POSIX_PATH = re.compile(r"^/(tmp|home|root|usr|var|etc|opt|Users)(/|$)")
SUBPROCESS = {"run", "call", "check_call", "check_output", "Popen"}
RENAME = {"os.replace", "os.rename", "shutil.move"}
PATH_RENAME = {"replace", "rename"}
CAUGHT = {"PermissionError", "OSError", "Exception", "BaseException", "IOError", "EnvironmentError"}
HOOK = re.compile(r"\b(PreToolUse|PostToolUse|SessionStart|UserPromptSubmit|PreCompact|SubagentStop|Stop hook)\b")


def dotted(node: ast.AST) -> str:
    """'os.replace' for an attribute chain of names; '.read_text' when the object is not a plain name."""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = dotted(node.value)
        return f"{base}.{node.attr}" if base and not base.startswith(".") else "." + node.attr
    return ""


def attr_of(call: ast.Call) -> str:
    """The method name of a call (p.read_text() gives read_text), or '' for a plain function."""
    return call.func.attr if isinstance(call.func, ast.Attribute) else ""


def keyword(call: ast.Call, name: str):
    return next((k.value for k in call.keywords if k.arg == name), None)


def is_str(node: ast.AST | None) -> bool:
    return isinstance(node, ast.JoinedStr) or (isinstance(node, ast.Constant) and isinstance(node.value, str)) or (
        isinstance(node, ast.BinOp) and is_str(node.left))


def text_mode(call: ast.Call) -> bool:
    mode = call.args[1] if len(call.args) > 1 else keyword(call, "mode")
    return mode is None or (isinstance(mode, ast.Constant) and isinstance(mode.value, str) and "b" not in mode.value)


def reads_file(node: ast.AST) -> bool:
    for sub in ast.walk(node):
        if isinstance(sub, ast.Call):
            name = dotted(sub.func)
            if name == "open" or attr_of(sub) in ("read_text", "read"):
                return True
    return False


def retries(handler: ast.ExceptHandler) -> bool:
    """True when the handler catches the error Windows raises for a held file and does not give up at once: no raise,
    return or break at its top level (one under an if, as in `if attempt == 99: raise`, is the last try)."""
    kinds = handler.type.elts if isinstance(handler.type, ast.Tuple) else [handler.type]
    return (handler.type is None or {dotted(e) for e in kinds} & CAUGHT) and not any(
        isinstance(s, (ast.Raise, ast.Return, ast.Break)) for s in handler.body)


def in_retry(node: ast.AST, parents: dict) -> bool:
    """True when node is in the body (not a handler, else or finally) of a try whose handler retries, and that try sits
    in the body of a loop of the same function: a try alone tries once, a loop alone does each file once."""
    tries = []
    while node in parents:
        node, inner = parents[node], node
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)):
            return False
        if isinstance(node, ast.Try) and inner in node.body and any(retries(h) for h in node.handlers):
            tries.append(node)
        if isinstance(node, (ast.For, ast.AsyncFor, ast.While)) and inner in node.body and tries:
            return True
    return False


def hits_shlex(tree, text, parents):
    for call in (n for n in nodes(tree) if isinstance(n, ast.Call)):
        if dotted(call.func) == "shlex.split" and not (
                isinstance(keyword(call, "posix"), ast.Constant) and keyword(call, "posix").value is False):
            yield call, "shlex.split without posix=False"


def hits_rename(tree, text, parents):
    usage = "\n".join((ast.get_docstring(tree) or "").splitlines()[:6])     # the usage lines at the top, not prose below
    where = " (in a hook: other processes run at once)" if HOOK.search(usage) else ""
    for call in (n for n in nodes(tree) if isinstance(n, ast.Call)):
        name = dotted(call.func)
        path_style = attr_of(call) in PATH_RENAME and len(call.args) == 1
        if (name in RENAME or path_style) and not in_retry(call, parents):
            yield call, f"{name or attr_of(call)} with no retry loop around it that catches PermissionError{where}"


def hits_encoding(tree, text, parents):
    for call in (n for n in nodes(tree) if isinstance(n, ast.Call)):
        name = dotted(call.func)
        if keyword(call, "encoding") is not None:
            continue
        if name == "open" and text_mode(call):
            yield call, "open in text mode without encoding="
        elif attr_of(call) in ("read_text", "write_text") and not call.args:
            yield call, f"{attr_of(call)} without encoding="


def hits_print(tree, text, parents):
    if "reconfigure(" in text:
        return
    for call in (n for n in nodes(tree) if isinstance(n, ast.Call)):
        if dotted(call.func) == "print" and any(reads_file(arg) for arg in call.args):
            yield call, "print of file content, stdout not set to replace bad characters"


def hits_stdin(tree, text, parents):
    for call in (n for n in nodes(tree) if isinstance(n, ast.Call)):
        name = dotted(call.func)
        if name == "sys.stdin.read" or name == "json.load" and call.args and dotted(call.args[0]) == "sys.stdin":
            yield call, "stdin decoded with the console code page"


def hits_posix(tree, text, parents):
    docs = {id(e.value) for n in nodes(tree) if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef))
            for e in n.body[:1] if isinstance(e, ast.Expr) and isinstance(e.value, ast.Constant)}
    for node in nodes(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs \
                and POSIX_PATH.match(node.value):
            yield node, f"literal path {node.value[:40]!r}"


def hits_subprocess(tree, text, parents):
    for call in (n for n in nodes(tree) if isinstance(n, ast.Call)):
        name = dotted(call.func)
        if name.split(".")[-1] in SUBPROCESS and name.startswith("subprocess") and call.args and is_str(call.args[0]):
            shell = keyword(call, "shell")
            if not (isinstance(shell, ast.Constant) and shell.value is True):
                yield call, "a string command without shell=True"


def hits_python3(tree, text, parents):
    for node in nodes(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and (
                node.value == "python3" or node.value.startswith("python3 ")):
            yield node, "the command python3"
        elif isinstance(node, ast.Attribute) and node.attr in ("X_OK", "st_mode"):
            yield node, f"mode bits ({node.attr})"
        elif isinstance(node, ast.Call) and (attr_of(node) == "chmod" or dotted(node.func) == "os.chmod"):
            yield node, "chmod"


def hits_newline(tree, text, parents):
    if not re.search(r"hashlib|read_bytes|filecmp", text):
        return
    for call in (n for n in nodes(tree) if isinstance(n, ast.Call)):
        name = dotted(call.func)
        if keyword(call, "newline") is not None:
            continue
        if name == "open" and text_mode(call) and len(call.args) > 1 and isinstance(call.args[1], ast.Constant) \
                and any(c in str(call.args[1].value) for c in "wa"):
            yield call, "text write of a file whose bytes are compared"
        elif attr_of(call) == "write_text":
            yield call, "write_text of a file whose bytes are compared"


RULES = {
    "shlex-split": hits_shlex,
    "rename-no-retry": hits_rename,
    "no-encoding": hits_encoding,
    "print-content": hits_print,
    "stdin-text": hits_stdin,
    "posix-path": hits_posix,
    "subprocess-str": hits_subprocess,
    "python3-mode": hits_python3,
    "newline-hash": hits_newline,
}

# Planted examples for the selftest: (rule, code that must fire it, the safe form that must not).
CASES = [
    ("shlex-split", "import shlex\nargs = shlex.split(cmd)\n", "import shlex\nargs = shlex.split(cmd, posix=False)\n"),
    ("rename-no-retry", "import os\nos.replace(a, b)\n",                                    # the retry graph_fresh.py has
     "import os, time\nfor n in range(100):\n    try:\n        os.replace(a, b)\n        break\n    except PermissionError:\n        if n == 99:\n            raise\n        time.sleep(0.05)\n"),
    ("rename-no-retry", "import os\nfor a in files:\n    os.replace(a, b)\n",            # a loop over files, not a retry
     "import os\nfor n in range(9):\n    try:\n        os.replace(a, b)\n        break\n    except (OSError, ValueError):\n        pass\n"),
    ("rename-no-retry", "import os\ntry:\n    os.replace(a, b)\nexcept PermissionError:\n    pass\n",   # one try: no retry
     "import os\nwhile True:\n    try:\n        os.replace(a, b)\n        break\n    except Exception:\n        time.sleep(0.05)\n"),
    ("rename-no-retry", "import os\nfor n in range(9):\n    try:\n        os.replace(a, b)\n    except:\n        raise\n",
     "import os\nfor n in range(9):\n    try:\n        os.replace(a, b)\n        break\n    except:\n        continue\n"),
    ("rename-no-retry", "import os\nfor n in range(9):\n    try:\n        os.replace(a, b)\n    except OSError:\n        raise\n",
     "import os\nfor n in range(9):\n    try:\n        os.replace(a, b)\n        break\n    except OSError:\n        pass\n"),
    ("rename-no-retry", "import os\nfor n in range(9):\n    try:\n        os.replace(a, b)\n    except FileNotFoundError:\n        pass\n",
     "import os\nfor n in range(9):\n    try:\n        os.replace(a, b)\n        break\n    except (EnvironmentError, KeyError):\n        pass\n"),
    ("rename-no-retry", "import os\nfor n in range(9):\n    try:\n        pass\n    except OSError:\n        os.replace(a, b)\n",
     "import os\nfor n in range(9):\n    try:\n        os.replace(a, b)\n        break\n    except BaseException:\n        pass\n"),
    ("rename-no-retry", "import os\nfor n in range(9):\n    try:\n        pass\n    except OSError:\n        pass\n    finally:\n        os.replace(a, b)\n",
     "import os\nfor n in range(9):\n    try:\n        os.replace(a, b)\n        break\n    except IOError:\n        pass\n"),
    ("rename-no-retry", "import os\nfor n in range(9):\n    pass\nelse:\n    try:\n        os.replace(a, b)\n    except OSError:\n        pass\n",
     "import os\nfor n in range(9):\n    try:\n        os.replace(a, b)\n        break\n    except OSError:\n        continue\n"),
    ("rename-no-retry", "import os\nfor n in range(9):\n    def go():\n        try:\n            os.replace(a, b)\n        except OSError:\n            pass\n",
     "import os\ndef go():\n    for n in range(9):\n        try:\n            os.replace(a, b)\n            break\n        except OSError:\n            pass\n"),
    ("no-encoding", "text = open(p).read()\n", "text = open(p, encoding='utf-8').read()\ndata = open(p, 'rb').read()\n"),
    ("print-content", "import sys\nprint(open(p, encoding='utf-8').read())\n",
     "import sys\nsys.stdout.reconfigure(errors='replace')\nprint(open(p, encoding='utf-8').read())\n"),
    ("stdin-text", "import sys\nraw = sys.stdin.read()\n", "import sys\nraw = sys.stdin.buffer.read().decode('utf-8')\n"),
    ("posix-path", "TMP = '/tmp/x'\n", "import tempfile\nTMP = tempfile.gettempdir()\n"),
    ("subprocess-str", "import subprocess\nsubprocess.run('git status')\n",
     "import subprocess\nsubprocess.run(['git', 'status'])\n"),
    ("python3-mode", "CMD = 'python3 hook.py'\n", "import sys\nCMD = sys.executable + ' hook.py'\n"),
    ("newline-hash", "import hashlib\nopen(p, 'w').write(t)\n",
     "import hashlib\nopen(p, 'w', newline='\\n', encoding='utf-8').write(t)\n"),
]


def skipped(tree: ast.AST) -> set[int]:
    """ids of the nodes not counted: docstrings, selftest() bodies and a module-level CASES list."""
    out = set()
    for node in nodes(tree):
        body = getattr(node, "body", None)
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and body \
                and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
            out.add(id(body[0].value))
        if (isinstance(node, ast.FunctionDef) and node.name == "selftest") or (
                isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "CASES" for t in node.targets)):
            out.update(id(sub) for sub in ast.walk(node))
    return out


_WALKED: list = [None, []]       # [the tree scan_text parsed, its nodes in ast.walk order]


def nodes(tree):
    """ast.walk(tree), walked once per parsed file: each rule walked it again (14 walks a file; 61 s on Max's Windows
    PC for the selftest's scan of the repo, 2026-12-12). The tree is held, so `is` never matches another file's."""
    if _WALKED[0] is not tree:
        _WALKED[:] = [tree, list(ast.walk(tree))]
    return iter(_WALKED[1])


def scan_text(text: str, name: str, rules=None) -> list[dict]:
    tree = ast.parse(text)
    parents = {child: node for node in nodes(tree) for child in ast.iter_child_nodes(node)}
    quiet = skipped(tree)
    found = []
    for rule, check in RULES.items():
        if rules and rule not in rules:
            continue
        for node, note in check(tree, text, parents):
            if id(node) in quiet:
                continue
            line = node.lineno
            found.append({"rule": rule, "file": name, "line": line, "note": note,
                          "code": text.split("\n")[line - 1].strip()[:110]})
    return sorted(found, key=lambda h: (h["file"], h["line"], h["rule"]))


def files() -> list[Path]:
    paths = [*LOADOUT.rglob("*.py"), *HERE.glob("*.py")]
    return sorted({p for p in paths if "__pycache__" not in p.parts})


def scan_all(rules=None) -> tuple[list[dict], int]:
    hits, unread = [], 0
    for path in files():
        try:
            text = path.read_text(encoding="utf-8")
            found = scan_text(text, path.relative_to(HERE.parents[1]).as_posix(), rules)
        except (SyntaxError, UnicodeDecodeError):
            unread += 1
            continue
        hits.extend(found)
    return hits, unread


def selftest() -> int:
    problems = []
    for rule, planted, safe in CASES:
        fired = [h for h in scan_text(planted, "planted", [rule])]
        quiet = [h for h in scan_text(safe, "safe", [rule])]
        if not fired:
            problems.append(f"{rule} does not fire on its planted example")
        if quiet:
            problems.append(f"{rule} fires on its safe form: {quiet[0]['note']} at line {quiet[0]['line']}")
    hooked = scan_text('"""PostToolUse hook for Read."""\nimport os\nos.replace(a, b)\n', "hook", ["rename-no-retry"])
    started = scan_text('"""Graph notes.\n\nUsage:\n    python x.py   # SessionStart hook\n"""\nimport os\nos.replace(a, b)\n',
                        "start", ["rename-no-retry"])                      # SessionStart, on usage line 4 of the docstring
    plain = scan_text('"""A command a person runs.\n\n\n\n\n\nIt is not a PostToolUse hook."""\nimport os\nos.replace(a, b)\n', "cli",
                      ["rename-no-retry"])
    if not all(h and "in a hook" in h[0]["note"] for h in (hooked, started)) or not plain or "in a hook" in plain[0]["note"]:
        problems.append("rename-no-retry does not say which unretried rename is in a hook's file")
    if set(RULES) != {rule for rule, _, _ in CASES}:
        problems.append("a rule has no planted case, or a case has no rule")
    hits, unread = scan_all()
    if not hits:
        problems.append("the scan of the repo found nothing at all")
    if not any("in a hook" in h["note"] for h in hits if h["rule"] == "rename-no-retry"):
        problems.append("no unretried rename in the repo is labelled as in a hook's file (seen_bloom.py's is one)")
    for p in problems:
        print("FAIL:", p)
    print(f"wintrapsGHM selftest: {len(RULES)} rules fire on their {len(CASES)} planted examples and not on the safe forms; "
          f"the repo scan reads {len(files()) - unread} files")
    return 1 if problems else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Candidates for the Windows traps, by reading the code.")
    ap.add_argument("--rule", choices=sorted(RULES), help="only this rule; every hit")
    ap.add_argument("--worst", type=int, default=20, help="how many files to list")
    ap.add_argument("--json", help="write every hit to this file")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    hits, unread = scan_all([a.rule] if a.rule else None)
    if a.json:
        Path(a.json).write_text(json.dumps(hits, indent=1), encoding="utf-8")
    if a.rule:
        for h in hits:
            print(f"{h['file']}:{h['line']}  {h['note']}\n    {h['code']}")
        print(f"\n{len(hits)} hits for {a.rule}" + (f", {sum('in a hook' in h['note'] for h in hits)} of them in a hook's file"
                                                    if a.rule == "rename-no-retry" else ""))
        return 0
    by_rule = Counter(h["rule"] for h in hits)
    print(f"{len(hits)} candidate hits in {len({h['file'] for h in hits})} files ({unread} files not read)\n")
    for rule in RULES:
        print(f"  {rule:16} {by_rule.get(rule, 0):5}")
    per_file = Counter(h["file"] for h in hits)
    print(f"\n{'file':70} hits  rules")
    for name, count in per_file.most_common(a.worst):
        kinds = Counter(h["rule"] for h in hits if h["file"] == name)
        print(f"{name:70} {count:4}  " + ", ".join(f"{k} {v}" for k, v in kinds.most_common()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
