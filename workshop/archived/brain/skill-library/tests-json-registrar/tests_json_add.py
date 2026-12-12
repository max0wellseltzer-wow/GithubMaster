"""tests_json_add - the edge cases tv_core.testreg does not cover, for any project's tests.json.

FIRST CHOICE inside the Autotrade projects is the existing registrar (since 2026-10-10):
    python -m tv_core.testreg tests/test_x.py ["progress line"]           (cwd = the project folder)
    python -m tv_core.testreg retire <id or file::name> --reason "why"
It was called 11 times in all transcripts while 8 hand registrars were written after it. This tool adds what testreg
lacks, and never duplicates its convention (id = the test's name, status "passing"):

  via-testreg  run testreg from ANOTHER project: sets PYTHONPATH to the tv-core folder you name, cwd = the project.
  add          stdlib registration with a byte-exact ROUND-TRIP CHECK first (indent / ensure_ascii / trailing newline
               detected, hand-formatted files refused), CRLF files refused unless --fix-crlf (then reported), UTF-8 LF
               bytes written atomically and re-read to prove the old entries are an unchanged prefix. Collection by
               AST (no pytest needed) or --pytest (one id per parametrized case, like testreg). Ids that differ only
               by pytest's DOUBLED BACKSLASHES (`a\\\\b` vs `a\\b`) count as the same test - never registered twice.
  rename       repoint ONE entry to a renamed test (keeps the entry, its history and status; records renamed_from) -
               the job three repoint_guard_tests*.py scripts did by hand.
  stale        registered entries of one file whose test no longer exists (candidates for testreg retire).
  retire-file  retire a WHOLE test file (a ban test after Max lifts the ban): move it to tests/retired_<d>/<name>.py.txt
               byte for byte, mark every entry of the file not_applicable with reason/time/moved_to, keep the file's
               indent and line endings. Dry run unless --apply. AST `add` refuses parametrized tests: use --pytest.

    python tests_json_add.py via-testreg --tv-core TV_CORE_DIR --project PROJECT_DIR -- tests/test_x.py
    python tests_json_add.py add REPO/tests.json --file tests/test_x.py [--prefix x_] [--pytest] [--dry-run] [--fix-crlf]
    python tests_json_add.py rename REPO/tests.json OLD_NODEID NEW_NODEID [--new-id NAME]
    python tests_json_add.py stale REPO/tests.json --file tests/test_x.py
    python tests_json_add.py retire-file REPO/tests.json --file tests/test_x.py --decision D183 --reason "why" [--pytest] [--apply]
    python tests_json_add.py --selftest
Exit: 0 ok, 1 stale entries found, 2 refused (format, collision, scope, unknown id) or bad input.
"""
from __future__ import annotations

import ast
import datetime as _dt
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

BS = "\\"


def norm_id(t: str) -> str:
    """pytest -q prints a backslash inside a parametrize id as two; treat both spellings as one test."""
    return str(t).replace(BS + BS, BS)


def detect_format(raw: str):
    """Return (indent, ensure_ascii, trailing) that reproduces raw exactly, or None."""
    doc = json.loads(raw)
    trail = "\n" if raw.endswith("\n") else ""
    for ea in (False, True):
        for ind in (2, 4, 1, 3, "\t", None):
            if json.dumps(doc, indent=ind, ensure_ascii=ea) + trail == raw:
                return ind, ea, trail
    return None


def _read(tj: Path, fix_crlf: bool, keep_crlf: bool = False):
    raw = tj.read_bytes().decode("utf-8")
    crlf = "\r\n" in raw
    if crlf and not fix_crlf and not keep_crlf:
        raise ValueError("tests.json has CRLF line endings - refusing (pass --fix-crlf to convert it to LF, reported)")
    raw = raw.replace("\r\n", "\n")
    fmt = detect_format(raw)
    if fmt is None:
        raise ValueError("tests.json does not round-trip (hand formatting) - refusing to rewrite it")
    return json.loads(raw), fmt, crlf


def _write(tj: Path, doc, fmt, key: str, old_rows: list, crlf: bool = False):
    ind, ea, trail = fmt
    text = json.dumps(doc, indent=ind, ensure_ascii=ea) + trail
    if crlf:                                          # retire-file keeps the file's own line endings
        text = text.replace("\n", "\r\n")
    data = text.encode("utf-8")
    fd, tmp = tempfile.mkstemp(prefix=".tests_json_", dir=str(tj.parent))
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp, tj)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    back = json.loads(tj.read_bytes().decode("utf-8"))[key]
    if len(back) < len(old_rows):
        raise RuntimeError("post-write check failed: entries were lost")
    return back


def _parametrized(fn) -> bool:
    return any("parametrize" in ast.unparse(d) for d in getattr(fn, "decorator_list", []))


def collect_ast(test_path: Path, rel: str, allow_parametrized: bool = False) -> list:
    """Node ids by AST. A @pytest.mark.parametrize test is REFUSED unless allow_parametrized: AST sees one name where
    pytest collects one id per case, and registering the bare name made test_tests_json fail after a 6.6-minute
    tv-core check (2026-10-21, L4559). Use --pytest (pytest --collect-only) for those files."""
    tree = ast.parse(test_path.read_text(encoding="utf-8-sig"))
    out, par = [], []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test"):
            out.append(f"{rel}::{node.name}")
            par += [out[-1]] if _parametrized(node) else []
        elif isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
            for m in node.body:
                if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)) and m.name.startswith("test"):
                    out.append(f"{rel}::{node.name}::{m.name}")
                    par += [out[-1]] if (_parametrized(m) or _parametrized(node)) else []
    if par and not allow_parametrized:
        raise ValueError(f"{len(par)} parametrized test(s) in {rel} (first {par[0]}): AST cannot list their ids - "
                         "rerun with --pytest (pytest --collect-only gives one id per case)")
    return out


def collect_pytest(repo: Path, rel: str) -> list:
    r = subprocess.run([sys.executable, "-m", "pytest", rel, "--collect-only", "-q", "-p", "no:cacheprovider"],
                       cwd=str(repo), capture_output=True, text=True, encoding="utf-8", errors="replace")
    ids = [norm_id(line.strip()) for line in r.stdout.splitlines() if line.startswith(rel + "::")]
    if r.returncode != 0 or not ids:
        raise ValueError(f"pytest collected nothing from {rel}: {(r.stdout or r.stderr).strip()[-300:]}")
    return list(dict.fromkeys(ids))


def _id_for(nodeid: str, prefix: str) -> str:
    name = nodeid.split("::")[-1]
    if not prefix:
        return name                                   # testreg's convention: id = the test's own name
    return prefix + (name[5:] if name.startswith("test_") else name)


def plan(tests_json, rel: str, prefix: str = "", key: str = "checks", status: str = "passing",
         use_pytest: bool = False, fix_crlf: bool = False) -> dict:
    tj = Path(tests_json)
    doc, fmt, crlf = _read(tj, fix_crlf)
    rows = doc.get(key)
    if not isinstance(rows, list):
        raise ValueError(f"tests.json has no list under {key!r}")
    rel = rel.replace(BS, "/")
    test_path = tj.parent / rel
    if not test_path.is_file():
        raise ValueError(f"test file not found: {test_path}")
    nodeids = collect_pytest(tj.parent, rel) if use_pytest else collect_ast(test_path, rel)
    have_tests = {norm_id(r.get("test")) for r in rows}
    have_ids = {r.get("id"): norm_id(r.get("test")) for r in rows}
    new = []
    for nid in nodeids:
        if norm_id(nid) in have_tests:
            continue
        i = _id_for(nid, prefix)
        if i in have_ids and have_ids[i] != norm_id(nid):
            raise ValueError(f"id collision: {i!r} already registered for {have_ids[i]!r} (use --prefix or rename)")
        if any(n["id"] == i for n in new):
            raise ValueError(f"id collision inside {rel}: {i!r} (two tests with the same name)")
        new.append({"id": i, "test": nid, "status": status})
    return {"doc": doc, "fmt": fmt, "key": key, "new": new, "collected": nodeids, "rows_before": len(rows),
            "crlf_fixed": crlf}


def apply(tests_json, p: dict) -> int:
    if not p["new"] and not p["crlf_fixed"]:
        return 0
    old_rows = list(p["doc"][p["key"]])
    p["doc"][p["key"]] = old_rows + p["new"]
    back = _write(Path(tests_json), p["doc"], p["fmt"], p["key"], old_rows)
    if back[:len(old_rows)] != old_rows or back[len(old_rows):] != p["new"]:
        raise RuntimeError("post-write check failed: old entries changed")
    return len(p["new"])


def rename(tests_json, old: str, new: str, new_id: str | None = None, key: str = "checks",
           fix_crlf: bool = False) -> dict:
    tj = Path(tests_json)
    doc, fmt, _ = _read(tj, fix_crlf)
    rows = doc[key]
    hits = [r for r in rows if norm_id(r.get("test")) == norm_id(old)]
    if len(hits) != 1:
        raise ValueError(f"{old!r} matches {len(hits)} entries (need exactly one)")
    if any(norm_id(r.get("test")) == norm_id(new) for r in rows):
        raise ValueError(f"{new!r} is already registered - nothing to repoint")
    if new_id and any(r.get("id") == new_id for r in rows):
        raise ValueError(f"id {new_id!r} already exists")
    before = json.loads(json.dumps(rows))
    e = hits[0]
    e.setdefault("renamed_from", []).append({"test": e["test"], "id": e["id"],
                                             "utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})
    e["test"] = new
    if new_id:
        e["id"] = new_id
    back = _write(tj, doc, fmt, key, before)
    changed = [i for i, (a, b) in enumerate(zip(before, back)) if a != b]
    if len(back) != len(before) or len(changed) != 1:
        raise RuntimeError("post-write check failed: more than one entry changed")
    return e


def stale(tests_json, rel: str, key: str = "checks") -> list:
    tj = Path(tests_json)
    rows = json.loads(tj.read_bytes().decode("utf-8"))[key]
    rel = rel.replace(BS, "/")
    test_path = tj.parent / rel
    live = {norm_id(x) for x in collect_ast(test_path, rel, True)} if test_path.is_file() else set()
    return [r for r in rows if str(r.get("test", "")).startswith(rel + "::") and r.get("status") != "not_applicable"
            and norm_id(r["test"]).split("[")[0] not in live and norm_id(r["test"]) not in live]


def retire_file(tests_json, rel: str, decision: str, reason: str, key: str = "checks", use_pytest: bool = False,
                do_apply: bool = False) -> dict:
    """Retire a WHOLE test file (a ban test after Max lifts the ban, 2026-10-22 D183, L10332-10386): move it to
    <dir>/retired_<d>/<name>.py.txt byte for byte (pytest no longer collects it, the text stays on file), and mark
    every registered entry of the file - parametrized cases included - not_applicable with the reason and time
    (testreg's fields). tests.json keeps its own indent, ensure_ascii, trailing newline AND line endings (a by-hand
    json.dump reflowed indent 1 to 2 there, L10380). Dry run unless do_apply."""
    import re
    tj = Path(tests_json)
    reason = (reason or "").strip()
    if not re.fullmatch(r"D\d+[a-z]?", decision or ""):
        raise ValueError(f"--decision must look like D183, got {decision!r}")
    if not reason:
        raise ValueError("a retirement needs a reason: say why the tests no longer apply")
    doc, fmt, crlf = _read(tj, False, keep_crlf=True)
    rows = doc.get(key)
    if not isinstance(rows, list):
        raise ValueError(f"tests.json has no list under {key!r}")
    rel = rel.replace(BS, "/")
    src = tj.parent / rel
    if not src.is_file():
        raise ValueError(f"test file not found: {src}")
    dest = src.parent / f"retired_{decision.lower()}" / (src.name + ".txt")
    if dest.exists():
        raise ValueError(f"{dest} already exists - refusing to overwrite a retired copy")
    collected = collect_pytest(tj.parent, rel) if use_pytest else collect_ast(src, rel, True)
    mine = [r for r in rows if norm_id(r.get("test", "")).startswith(rel + "::")]
    todo = [r for r in mine if r.get("status") != "not_applicable"]
    already = len(mine) - len(todo)
    reg = {norm_id(r["test"]) for r in mine}
    reg_base = {t.split("[")[0] for t in reg}
    unreg = [c for c in collected if norm_id(c) not in reg and norm_id(c) not in reg_base]
    moved = dest.relative_to(tj.parent).as_posix()
    out = {"dest": moved, "retire": [r["id"] for r in todo], "already_retired": already, "unregistered": unreg,
           "collected": len(collected), "crlf": crlf, "applied": False}
    if not do_apply:
        return out
    before = json.loads(json.dumps(rows))
    now = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for r in todo:
        r.update(status="not_applicable", reason=f"{decision}: {reason}", retired_utc=now, moved_to=moved)
    data = src.read_bytes()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
    if dest.read_bytes() != data:
        raise RuntimeError("retired copy differs from the source - nothing else changed")
    try:
        back = _write(tj, doc, fmt, key, before, crlf)
    except Exception:
        dest.unlink()
        raise
    changed = [i for i, (a, b) in enumerate(zip(before, back)) if a != b]
    if len(back) != len(before) or len(changed) != len(todo):
        raise RuntimeError("post-write check failed: entries other than this file's changed")
    src.unlink()
    out["applied"] = True
    return out


def via_testreg(tv_core: str, project: str, args: list) -> int:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(Path(tv_core).resolve()) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run([sys.executable, "-m", "tv_core.testreg", *args], cwd=project, env=env).returncode


# ---------------------------------------------------------------- selftest
def _selftest() -> int:
    import shutil
    fails = 0

    def check(name, cond):
        nonlocal fails
        print(("PASS " if cond else "FAIL ") + name)
        fails += 0 if cond else 1

    tmp = Path(tempfile.mkdtemp(prefix="tjadd_st_"))
    try:
        (tmp / "tests").mkdir()
        (tmp / "tests" / "test_x.py").write_text(
            "def test_alpha():\n    pass\n\n\ndef test_beta():\n    pass\n\n\ndef helper():\n    pass\n\n\n"
            "class TestGroup:\n    def test_gamma(self):\n        pass\n", encoding="utf-8")
        doc = {"note": "never deletes entries - café", "checks": [
            {"id": "test_alpha", "test": "tests/test_x.py::test_alpha", "status": "passing"},
            {"id": "other", "test": "tests/test_y.py::test_q[a" + BS + "b]", "status": "passing"}]}
        tj = tmp / "tests.json"
        tj.write_bytes((json.dumps(doc, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
        before = tj.read_bytes()
        p = plan(tj, "tests/test_x.py")
        check("collects top-level and class tests, skips helpers",
              p["collected"] == ["tests/test_x.py::test_alpha", "tests/test_x.py::test_beta",
                                 "tests/test_x.py::TestGroup::test_gamma"])
        check("testreg id convention by default; registered test skipped",
              [n["id"] for n in p["new"]] == ["test_beta", "test_gamma"])
        n = apply(tj, p)
        after = tj.read_bytes()
        check("two added, file still LF with trailing newline", n == 2 and b"\r" not in after and after.endswith(b"}\n"))
        check("non-ASCII kept literally", "café".encode("utf-8") in after and b"\\u00e9" not in after)
        end = before.rindex(b"}", 0, before.rindex(b"]")) + 1          # close of the old last entry
        check("old bytes are untouched up to the old last entry", after[:end] == before[:end])
        check("rerun adds nothing (idempotent)", apply(tj, plan(tj, "tests/test_x.py")) == 0)
        check("doubled-backslash spelling counts as the same test",
              norm_id("tests/test_y.py::test_q[a" + BS + BS + "b]") in {norm_id(r["test"]) for r in
                                                                          json.loads(after)["checks"]})
        tj2 = tmp / "t2.json"
        tj2.write_bytes(b'{"checks": [ {"id":"a", "test":"t"} ]}\n')
        try:
            plan(tj2, "tests/test_x.py")
            check("hand-formatted file refused", False)
        except ValueError:
            check("hand-formatted file refused", True)
        tj3 = tmp / "t3.json"
        tj3.write_bytes(before.replace(b"\n", b"\r\n"))
        try:
            plan(tj3, "tests/test_x.py")
            check("CRLF file refused without --fix-crlf", False)
        except ValueError:
            check("CRLF file refused without --fix-crlf", True)
        p3 = plan(tj3, "tests/test_x.py", fix_crlf=True)
        apply(tj3, p3)
        check("--fix-crlf converts to LF and still adds", b"\r" not in tj3.read_bytes() and p3["crlf_fixed"]
              and len(p3["new"]) == 2)
        doc4 = {"checks": [{"id": "test_beta", "test": "tests/test_z.py::test_beta", "status": "passing"}]}
        tj4 = tmp / "t4.json"
        tj4.write_bytes((json.dumps(doc4, indent=2) + "\n").encode("utf-8"))
        try:
            plan(tj4, "tests/test_x.py")
            check("id collision with a different test refused", False)
        except ValueError:
            check("id collision with a different test refused", True)
        check("--prefix avoids the collision", [n["id"] for n in plan(tj4, "tests/test_x.py", "x_")["new"]]
              == ["x_alpha", "x_beta", "x_gamma"])
        e = rename(tj, "tests/test_x.py::test_beta", "tests/test_x.py::test_beta_renamed")
        rows = json.loads(tj.read_bytes())["checks"]
        check("rename repoints exactly one entry and records where it came from",
              e["renamed_from"][0]["test"] == "tests/test_x.py::test_beta" and len(rows) == 4
              and sum(r["test"] == "tests/test_x.py::test_beta_renamed" for r in rows) == 1)
        try:
            rename(tj, "tests/test_x.py::nope", "tests/test_x.py::x")
            check("rename of an unknown test refused", False)
        except ValueError:
            check("rename of an unknown test refused", True)
        tj6 = tmp / "t6.json"
        dup = {"checks": [{"id": "a", "test": "tests/test_x.py::t"}, {"id": "b", "test": "tests/test_x.py::t"}]}
        tj6.write_bytes((json.dumps(dup, indent=2) + "\n").encode("utf-8"))
        try:
            rename(tj6, "tests/test_x.py::t", "tests/test_x.py::u")
            check("rename refuses an ambiguous (duplicated) test", False)
        except ValueError:
            check("rename refuses an ambiguous (duplicated) test", True)
        (tmp / "tests" / "test_x.py").write_text("def test_alpha():\n    pass\n", encoding="utf-8")
        st = stale(tj, "tests/test_x.py")
        check("stale lists registered tests that no longer exist, only for this file",
              sorted(r["id"] for r in st) == ["test_beta", "test_gamma"])
        tj5 = tmp / "t5.json"
        tj5.write_bytes(json.dumps({"checks": []}, indent=4).encode("utf-8"))
        p5 = plan(tj5, "tests/test_x.py")
        apply(tj5, p5)
        check("indent 4 and no trailing newline are preserved",
              tj5.read_bytes() == json.dumps({"checks": p5["new"]}, indent=4).encode("utf-8"))
        # ---- parametrized refusal + retire-file (2026-10-24)
        r = tmp / "rf"
        (r / "tests").mkdir(parents=True)
        ban = ("import pytest\n\n\n@pytest.mark.parametrize('x', ['a', 'b'])\ndef test_ban(x):\n    pass\n\n\n"  # staged-scan-ok: decorator text, not an email
               "def test_plain():\n    pass\n").encode("utf-8")
        (r / "tests" / "test_ban.py").write_bytes(ban)
        (r / "tests" / "test_ban_more.py").write_bytes(b"def test_other():\n    pass\n")
        rdoc = {"note": "never delete", "checks": [
            {"id": "ban_a", "test": "tests/test_ban.py::test_ban[a]", "status": "passing"},
            {"id": "ban_b", "test": "tests/test_ban.py::test_ban[b]", "status": "passing"},
            {"id": "plain", "test": "tests/test_ban.py::test_plain", "status": "passing"},
            {"id": "other", "test": "tests/test_ban_more.py::test_other", "status": "passing"}]}
        rtj = r / "tests.json"
        rbefore = (json.dumps(rdoc, indent=1, ensure_ascii=False) + "\n").replace("\n", "\r\n").encode("utf-8")
        rtj.write_bytes(rbefore)
        try:
            collect_ast(r / "tests" / "test_ban.py", "tests/test_ban.py")
            check("AST collection refuses a parametrized test (use --pytest)", False)
        except ValueError as ex:
            check("AST collection refuses a parametrized test (use --pytest)", "--pytest" in str(ex))
        dry = retire_file(rtj, "tests/test_ban.py", "D183", "Max switched Kraken back on")
        check("retire-file dry run lists the 3 entries and writes nothing",
              dry["retire"] == ["ban_a", "ban_b", "plain"] and rtj.read_bytes() == rbefore
              and (r / "tests" / "test_ban.py").exists() and not (r / "tests" / "retired_d183").exists())
        for bad in (("d183", "why"), ("D183", "  ")):
            try:
                retire_file(rtj, "tests/test_ban.py", *bad)
                check(f"retire-file refuses decision/reason {bad!r}", False)
            except ValueError:
                check(f"retire-file refuses decision/reason {bad!r}", True)
        res = retire_file(rtj, "tests/test_ban.py", "D183", "Max switched Kraken back on", do_apply=True)
        moved = r / "tests" / "retired_d183" / "test_ban.py.txt"
        after_rows = json.loads(rtj.read_bytes().decode("utf-8"))["checks"]
        check("source moved byte for byte to retired_d183/*.py.txt", res["applied"] and moved.read_bytes() == ban
              and not (r / "tests" / "test_ban.py").exists())
        check("all 3 entries not_applicable with reason, time and moved_to",
              all(x["status"] == "not_applicable" and x["reason"].startswith("D183: ") and x["retired_utc"]
                  and x["moved_to"] == "tests/retired_d183/test_ban.py.txt" for x in after_rows[:3]))
        check("planted prefix trap: test_ban_more.py entry untouched", after_rows[3] == rdoc["checks"][3])
        rb = rtj.read_bytes()
        check("CRLF and indent 1 kept (every newline is CRLF, 1-space indent)",
              rb.count(b"\n") == rb.count(b"\r\n") > 0 and b'\r\n "checks"' in rb)
        try:
            (r / "tests" / "test_ban.py").write_bytes(ban)
            retire_file(rtj, "tests/test_ban.py", "D183", "again", do_apply=True)
            check("second retire into the same folder refused", False)
        except ValueError:
            check("second retire into the same folder refused", True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("selftest:", "ALL PASS" if not fails else f"{fails} FAILED")
    return 0 if not fails else 1


def main(argv) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--selftest":
        return _selftest()
    cmd, args = argv[0], list(argv[1:])

    def opt(name, default=None):
        if name in args:
            i = args.index(name)
            v = args[i + 1]
            del args[i:i + 2]
            return v
        return default

    def flag(name):
        if name in args:
            args.remove(name)
            return True
        return False
    try:
        if cmd == "via-testreg":
            tv_core, project = opt("--tv-core"), opt("--project", ".")
            if not tv_core:
                raise ValueError("--tv-core is required")
            rest = args[args.index("--") + 1:] if "--" in args else args
            return via_testreg(tv_core, project, rest)
        key = opt("--key", "checks")
        fix = flag("--fix-crlf")
        if cmd == "rename":
            e = rename(args[0], args[1], args[2], opt("--new-id"), key, fix)
            print(f"renamed {e['renamed_from'][-1]['test']} -> {e['test']} (id {e['id']})")
            return 0
        rel = opt("--file")
        if not rel:
            raise ValueError("--file is required")
        if cmd == "retire-file":
            res = retire_file(args[0], rel, opt("--decision", ""), opt("--reason", ""), key, flag("--pytest"),
                              flag("--apply"))
            for i in res["retire"]:
                print(f"RETIRE {i}")
            for u in res["unregistered"]:
                print(f"NOTE collected but never registered: {u}")
            print(f"{len(res['retire'])} to retire, {res['already_retired']} already retired, {res['collected']} "
                  f"collected; file -> {res['dest']}" + ("; CRLF kept" if res["crlf"] else ""))
            print("applied" if res["applied"] else "dry run - nothing written (add --apply)")
            return 0
        if cmd == "stale":
            st = stale(args[0], rel, key)
            for r in st:
                print(f"STALE {r['id']}  {r['test']}")
            print(f"{len(st)} stale entries for {rel} (retire them with tv_core.testreg retire ... --reason)")
            return 1 if st else 0
        if cmd == "add":
            dry, use_pytest = flag("--dry-run"), flag("--pytest")
            p = plan(args[0], rel, opt("--prefix", ""), key, opt("--status", "passing"), use_pytest, fix)
            for n in p["new"]:
                print(f"ADD {n['id']}  {n['test']}")
            print(f"{len(p['collected'])} collected, {len(p['new'])} new, {p['rows_before']} already in the file"
                  + ("; CRLF -> LF" if p["crlf_fixed"] else ""))
            if dry:
                print("dry run - nothing written")
                return 0
            print(f"wrote {apply(args[0], p)} entries")
            return 0
    except (ValueError, RuntimeError, OSError, IndexError, SyntaxError) as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
