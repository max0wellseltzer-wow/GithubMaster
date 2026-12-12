"""Dry-run-first planner for a regex bulk edit: allowlist, per-file and total change caps, previews, compile check.

`plan()` takes {path: text}, a regex, a replacement, the allowlist of paths the task may touch, and caps. It returns a
plan listing every change with a one-line before/after preview, and REFUSES (plan["ok"] False, reasons listed) when a
match falls in a file outside the allowlist, a file exceeds the per-file cap, the total exceeds the total cap, or an
edited .py file no longer compiles. `apply_plan()` writes only an ok plan, preserves each file's line endings (reads
and writes bytes, so CRLF stays CRLF), and restores every file already written if any write fails (finally-style
rollback). Nothing is written by `plan()`.

Usage:
    python bulk_edit_plan.py --root DIR --pattern REGEX --repl TEXT --allow a.py,b.py [--glob *.py]
                             [--per-file-cap 5] [--total-cap 20] [--apply]
    python bulk_edit_plan.py --selftest
Library:
    from bulk_edit_plan import plan, apply_plan
"""
import fnmatch
import os
import re
import sys
import tempfile


def plan(files, pattern, repl, allow, per_file_cap=5, total_cap=20):
    rx = re.compile(pattern)
    allow = {os.path.normpath(a) for a in allow}
    out = {"ok": True, "reasons": [], "changes": [], "new_texts": {}}
    total = 0
    for path in sorted(files):
        text = files[path]
        matches = list(rx.finditer(text))
        if not matches:
            continue
        if os.path.normpath(path) not in allow:
            out["reasons"].append("%s: %d match(es) but file is not in the allowlist" % (path, len(matches)))
            continue
        if len(matches) > per_file_cap:
            out["reasons"].append("%s: %d changes > per-file cap %d" % (path, len(matches), per_file_cap))
        total += len(matches)
        new = rx.sub(repl, text)
        for m in matches:
            ls = text.rfind("\n", 0, m.start()) + 1
            le = text.find("\n", m.end())
            le = len(text) if le < 0 else le
            line = text[ls:le].rstrip("\r")
            after = line[:m.start() - ls] + m.expand(repl) + line[m.end() - ls:]
            out["changes"].append({"path": path, "line": text.count("\n", 0, m.start()) + 1,
                                   "before": line, "after": after})
        if path.endswith(".py"):
            try:
                compile(new, path, "exec")
            except SyntaxError as e:
                out["reasons"].append("%s: result does not compile (%s line %s)" % (path, e.msg, e.lineno))
        out["new_texts"][path] = new
    if total > total_cap:
        out["reasons"].append("total %d changes > total cap %d" % (total, total_cap))
    out["ok"] = not out["reasons"]
    return out


def format_plan(p):
    lines = ["%s:%d\n  - %s\n  + %s" % (c["path"], c["line"], c["before"], c["after"]) for c in p["changes"]]
    lines.append("%d change(s) in %d file(s): %s" % (len(p["changes"]), len(p["new_texts"]),
                                                       "OK" if p["ok"] else "REFUSED"))
    lines += ["REFUSED: " + r for r in p["reasons"]]
    return "\n".join(lines)


def read_tree(root, glob="*"):
    files, raw = {}, {}
    for dp, _, names in os.walk(root):
        for n in names:
            if fnmatch.fnmatch(n, glob):
                full = os.path.join(dp, n)
                rel = os.path.relpath(full, root)
                with open(full, "rb") as f:
                    b = f.read()
                try:
                    files[rel] = b.decode("utf-8")
                except UnicodeDecodeError:
                    continue
    return files


def apply_plan(p, root):
    """Write an ok plan. Text is kept exactly (decoded/encoded as UTF-8 bytes), so line endings survive."""
    if not p["ok"]:
        raise ValueError("refusing to apply a refused plan")
    originals = {}
    try:
        for path, new in p["new_texts"].items():
            full = os.path.join(root, path)
            with open(full, "rb") as f:
                originals[full] = f.read()
            with open(full, "wb") as f:
                f.write(new.encode("utf-8"))
        originals = {}
    finally:
        for full, b in originals.items():
            with open(full, "wb") as f:
                f.write(b)
    return len(p["new_texts"])


def _selftest():
    ok = True

    def check(cond, desc):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + desc)
        ok = ok and bool(cond)

    files = {"a.py": "x = old_name(1)\r\ny = old_name(2)\r\n", "b.py": "z = old_name(3)\n", "c.txt": "nothing\n"}
    p = plan(files, r"old_name", "new_name", allow=["a.py", "b.py"])
    check(p["ok"] and len(p["changes"]) == 3, "allowed rename plans 3 changes")
    check(p["changes"][0]["after"] == "x = new_name(1)", "preview shows the exact after-line")
    p2 = plan(files, r"old_name", "new_name", allow=["a.py"])
    check(not p2["ok"] and any("b.py" in r and "allowlist" in r for r in p2["reasons"]),
          "refuses a match in a file outside the allowlist")
    p3 = plan(files, r"old_name", "new_name", allow=["a.py", "b.py"], per_file_cap=1)
    check(not p3["ok"] and any("per-file cap" in r for r in p3["reasons"]), "refuses over the per-file cap")
    p4 = plan(files, r"old_name", "new_name", allow=["a.py", "b.py"], total_cap=2)
    check(not p4["ok"] and any("total cap" in r for r in p4["reasons"]), "refuses over the total cap")
    p5 = plan(files, r"\(1\)", "(1", allow=["a.py"])
    check(not p5["ok"] and any("does not compile" in r for r in p5["reasons"]), "refuses an edit that breaks syntax")
    with tempfile.TemporaryDirectory() as d:
        for k, v in files.items():
            with open(os.path.join(d, k), "wb") as f:
                f.write(v.encode("utf-8"))
        tree = read_tree(d, "*.py")
        check(set(tree) == {"a.py", "b.py"}, "read_tree honours the glob")
        n = apply_plan(plan(tree, r"old_name", "new_name", allow=["a.py", "b.py"]), d)
        with open(os.path.join(d, "a.py"), "rb") as f:
            got = f.read()
        check(n == 2 and got == b"x = new_name(1)\r\ny = new_name(2)\r\n", "apply keeps CRLF and edits exactly")
        try:
            apply_plan(p2, d)
            refused = False
        except ValueError:
            refused = True
        check(refused, "apply_plan refuses a refused plan")
    return ok


def _arg(argv, name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    root = _arg(argv, "--root", ".")
    files = read_tree(root, _arg(argv, "--glob", "*"))
    p = plan(files, _arg(argv, "--pattern"), _arg(argv, "--repl"), (_arg(argv, "--allow", "")).split(","),
             int(_arg(argv, "--per-file-cap", 5)), int(_arg(argv, "--total-cap", 20)))
    print(format_plan(p))
    if p["ok"] and "--apply" in argv:
        print("applied to %d file(s)" % apply_plan(p, root))
    return 0 if p["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
