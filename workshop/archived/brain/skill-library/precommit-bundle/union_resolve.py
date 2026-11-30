"""union_resolve - resolve merge conflicts in append-only files by keeping BOTH sides, never editing a line.

Strategies (picked by file name, or forced with --as):
  json     tests.json-style registries: the entry list is unioned by key ("test" if every entry has one, else
           "id"), ours first; an incoming entry whose key we already have is skipped; one whose id collides with a
           different entry gets an "_2" suffix. Read from the index stages :2: (ours) and :3: (theirs).
  errata   errata.md-style ledgers: every conflict hunk becomes ours-then-theirs; an id that theirs DEFINES (a line
           like "- E5 ..." / "## E5" / "| E5 |") and ours already defines is renumbered to the next free id inside
           theirs' hunk, and its defining line is tagged "(drafted as E5 on <label>; renumbered at landing)".
  text     progress.txt, MAX_PROMPTS_*, any other add-only text: ours then theirs; a line of theirs that is
           byte-identical to a non-blank line of ours in the same hunk is dropped (both sides appended it).
  (refused) *.chain.jsonl (a hash chain cannot be unioned: use chain-fork-guard), a file with no conflict
           markers, unbalanced markers, and a diff3 hunk whose base section is non-empty (a side changed existing
           lines, so the file was not append-only there).

CRLF: line endings are kept per line as they are on disk; marker lines are recognised with or without "\\r".
After writing, the file is re-read and must contain no marker line. Nothing is staged unless --stage.

    python union_resolve.py progress.txt errata.md tests.json [--repo R] [--label claude/x] [--dry-run] [--stage]
    python union_resolve.py --selftest
Exit: 0 resolved (or dry run clean), 1 a file was refused, 2 bad arguments.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

ID_DEF = r"^(?:[ \t]*(?:[-*|#]+[ \t]*)*)(?:\*\*)?({p}(\d+))\b"


class Refuse(Exception):
    pass


def _git(repo: Path, *args: str, check: bool = True) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    if check and r.returncode != 0:
        raise Refuse(f"git {' '.join(args)}: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout.decode("utf-8")


def _marker(line: str) -> str | None:
    body = line.rstrip("\r\n")
    if body.startswith("<<<<<<<") and (len(body) == 7 or body[7] == " "):
        return "start"
    if body.startswith("|||||||") and (len(body) == 7 or body[7] == " "):
        return "base"
    if body == "=======":
        return "mid"
    if body.startswith(">>>>>>>") and (len(body) == 7 or body[7] == " "):
        return "end"
    return None


def split_hunks(text: str) -> list:
    """-> list of str (plain runs) and dict(ours=[lines], theirs=[lines], base=[lines]) for each hunk."""
    out, mode, cur, plain = [], None, None, []
    for ln in text.splitlines(keepends=True):
        m = _marker(ln)
        if mode is None:
            if m == "start":
                if plain:
                    out.append("".join(plain))
                    plain = []
                cur, mode = {"ours": [], "base": [], "theirs": []}, "ours"
            elif m in ("base", "end"):
                raise Refuse(f"stray marker line {ln.rstrip()!r}")
            else:
                plain.append(ln)
            continue
        if m == "start":
            raise Refuse("nested conflict start marker")
        if m == "base" and mode == "ours":
            mode = "base"
        elif m == "mid" and mode in ("ours", "base"):
            mode = "theirs"
        elif m == "end" and mode == "theirs":
            out.append(cur)
            cur, mode = None, None
        elif m is not None and m != "mid":
            raise Refuse(f"marker {ln.rstrip()!r} out of order")
        else:
            cur[mode].append(ln)
    if mode is not None:
        raise Refuse("unterminated conflict hunk")
    if plain:
        out.append("".join(plain))
    if not any(isinstance(x, dict) for x in out):
        raise Refuse("no conflict markers (nothing to resolve, or already resolved)")
    for h in out:
        if isinstance(h, dict) and any(x.strip() for x in h["base"]):
            raise Refuse("diff3 base section is non-empty: a side changed existing lines (not append-only)")
    return out


def _dominant_nl(text: str) -> str:
    return "\r\n" if text.count("\r\n") * 2 >= text.count("\n") and "\r\n" in text else "\n"


def _fix_nl(lines: list, nl: str) -> list:
    return [ln.rstrip("\r\n") + nl if ln.endswith("\n") else ln for ln in lines]


def union_text(text: str) -> tuple[str, dict]:
    parts = split_hunks(text)
    nl = _dominant_nl(text)
    res, dropped, hunks = [], 0, 0
    for p in parts:
        if isinstance(p, str):
            res.append(p)
            continue
        hunks += 1
        ours = _fix_nl(p["ours"], nl)
        seen = {ln.rstrip("\r\n") for ln in ours if ln.strip()}
        theirs = []
        for ln in _fix_nl(p["theirs"], nl):
            if ln.strip() and ln.rstrip("\r\n") in seen:
                dropped += 1
                continue
            theirs.append(ln)
        if ours and not ours[-1].endswith("\n") and theirs:
            ours[-1] += nl
        res.append("".join(ours + theirs))
    return "".join(res), {"hunks": hunks, "duplicate_lines_dropped": dropped}


def union_errata(text: str, prefix: str = "E", label: str = "the incoming branch") -> tuple[str, dict]:
    parts = split_hunks(text)
    nl = _dominant_nl(text)
    pat = re.compile(ID_DEF.format(p=re.escape(prefix)))
    ours_all = "".join(p if isinstance(p, str) else "".join(p["ours"]) for p in parts)
    theirs_all = "".join("".join(p["theirs"]) for p in parts if isinstance(p, dict))
    ours_ids = {int(m.group(2)) for ln in ours_all.splitlines() for m in [pat.match(ln)] if m}
    theirs_defs = [int(m.group(2)) for ln in theirs_all.splitlines() for m in [pat.match(ln)] if m]
    used = ours_ids | set(theirs_defs) | {int(x) for x in re.findall(rf"\b{re.escape(prefix)}(\d+)\b", ours_all)}
    nxt, mapping = (max(used) + 1 if used else 1), {}
    for n in theirs_defs:
        if n in ours_ids and n not in mapping:
            mapping[n] = nxt
            nxt += 1
    word = re.compile(rf"\b{re.escape(prefix)}(\d+)\b")

    def ren(line: str) -> str:
        body, end = line.rstrip("\r\n"), line[len(line.rstrip("\r\n")):]
        m = pat.match(body)
        tag_old = int(m.group(2)) if m and int(m.group(2)) in mapping else None
        body = word.sub(lambda k: f"{prefix}{mapping.get(int(k.group(1)), int(k.group(1)))}", body)
        if tag_old is not None:
            m2 = pat.match(body)
            body = (body[:m2.end(1)] + f" (drafted as {prefix}{tag_old} on {label}; renumbered at landing)"
                    + body[m2.end(1):])
        return body + end

    res, hunks = [], 0
    for p in parts:
        if isinstance(p, str):
            res.append(p)
            continue
        hunks += 1
        ours = _fix_nl(p["ours"], nl)
        theirs = [ren(ln) for ln in _fix_nl(p["theirs"], nl)]
        if ours and not ours[-1].endswith("\n") and theirs:
            ours[-1] += nl
        res.append("".join(ours + theirs))
    return "".join(res), {"hunks": hunks, "renumbered": {f"{prefix}{a}": f"{prefix}{b}" for a, b in mapping.items()}}


def union_json(ours_raw: str, theirs_raw: str) -> tuple[str, dict]:
    try:
        a, b = json.loads(ours_raw), json.loads(theirs_raw)
    except ValueError as e:
        raise Refuse(f"a side is not JSON: {e}")

    def entry_list(doc):
        if isinstance(doc, list):
            return None
        for k, v in doc.items():
            if isinstance(v, list) and v and all(isinstance(e, dict) for e in v):
                return k
        raise Refuse("no list of entry objects in the JSON")

    ka, kb = entry_list(a), entry_list(b)
    la = a if ka is None else a[ka]
    lb = b if kb is None else b.get(kb, [])
    key = "test" if all("test" in e for e in la + lb) else "id"
    if not all(key in e for e in la + lb):
        raise Refuse(f"entries lack a '{key}' key")
    have = {e[key]: e for e in la}
    ids = {e.get("id") for e in la}
    added, differs, suffixed = 0, [], []
    for e in lb:
        if e[key] in have:
            if have[e[key]] != e:
                differs.append(e[key])
            continue
        e = dict(e)
        if key != "id" and e.get("id") in ids:
            base, n = e["id"], 1
            while e["id"] in ids:
                n += 1
                e["id"] = f"{base}_{n}"
            suffixed.append(e["id"])
        la.append(e)
        have[e[key]] = e
        ids.add(e.get("id"))
        added += 1
    m = re.match(r"[\[{]\r?\n([ \t]+)", ours_raw)
    indent = (len(m.group(1)) if m.group(1).startswith(" ") else "\t") if m else None
    out = json.dumps(a, indent=indent, ensure_ascii=False) + "\n"
    if "\r\n" in ours_raw:
        out = out.replace("\n", "\r\n")
    return out, {"key": key, "added": added, "kept_ours_where_differs": differs, "id_suffixed": suffixed}


def strategy_for(path: Path) -> str:
    n = path.name.lower()
    if n.endswith(".chain.jsonl"):
        return "refuse-chain"
    if n.endswith(".json"):
        return "json"
    if "errata" in n:
        return "errata"
    return "text"


def resolve(path: Path, repo: Path | None = None, how: str | None = None, label: str = "the incoming branch",
            prefix: str = "E", dry: bool = False) -> dict:
    how = how or strategy_for(path)
    if how == "refuse-chain":
        raise Refuse("hash chain: never union (use chain-fork-guard and archive the incoming entries)")
    raw = path.read_bytes().decode("utf-8")
    if how == "json":
        repo = repo or path.parent
        top = Path(_git(repo, "rev-parse", "--show-toplevel").strip())
        rel = path.resolve().relative_to(top.resolve()).as_posix()
        new, info = union_json(_git(top, "show", f":2:{rel}"), _git(top, "show", f":3:{rel}"))
    elif how == "errata":
        new, info = union_errata(raw, prefix, label)
    else:
        new, info = union_text(raw)
    if any(_marker(ln) in ("start", "end", "base") for ln in new.splitlines()):
        raise Refuse("markers survived the resolve")
    if how == "json":
        json.loads(new)
    if not dry:
        path.write_bytes(new.encode("utf-8"))
        back = path.read_bytes().decode("utf-8")
        if back != new or any(_marker(ln) in ("start", "end", "base") for ln in back.splitlines()):
            raise Refuse("re-read after write does not match")
    info["strategy"] = how
    info["newline"] = "CRLF" if "\r\n" in new else "LF"
    return info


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
    tmp = Path(tempfile.mkdtemp(prefix="union_selftest_"))
    cfg = tmp / "gitconfig"
    cfg.write_text("[user]\n\tname = selftest\n\temail = \n[core]\n\tautocrlf = false\n[init]\n\tdefaultBranch = main\n",
                   encoding="utf-8")
    os.environ["GIT_CONFIG_GLOBAL"] = str(cfg)
    os.environ["GIT_CONFIG_NOSYSTEM"] = "1"
    return tmp


def _selftest() -> bool:
    ok = {}
    crlf = "head\r\n<<<<<<< HEAD\r\nours 1\r\nsame\r\n=======\r\ntheirs 1\r\nsame\r\n>>>>>>> br\r\ntail\r\n"
    out, info = union_text(crlf)
    ok["text: ours then theirs, duplicate appended line dropped once"] = (
        out == "head\r\nours 1\r\nsame\r\ntheirs 1\r\ntail\r\n" and info["duplicate_lines_dropped"] == 1)
    ok["text: CRLF kept on every line (no bare LF)"] = out.count("\n") == out.count("\r\n")
    for bad, why in [("a\n", "no markers"), ("<<<<<<< H\na\n=======\nb\n", "unterminated"),
                     ("<<<<<<< H\na\n||||||| base\nold\n=======\nb\n>>>>>>> x\n", "diff3 base edited"),
                     ("a\n>>>>>>> x\n", "stray end")]:
        try:
            union_text(bad)
            ok[f"refuses: {why}"] = False
        except Refuse:
            ok[f"refuses: {why}"] = True
    ok["diff3 with EMPTY base is an append and resolves"] = union_text(
        "<<<<<<< H\na\n||||||| b\n=======\nb\n>>>>>>> x\n")[0] == "a\nb\n"
    ok["a setext heading '=======' outside a hunk is plain text"] = union_text(
        "Title\n=======\n<<<<<<< H\na\n=======\nb\n>>>>>>> x\n")[0] == "Title\n=======\na\nb\n"
    er = ("# errata\r\n- E4 old\r\n<<<<<<< HEAD\r\n- E5 [WIN] main fix\r\n- E6 [WIN] main fix 2\r\n=======\r\n"
          "- E5 [GT] branch thing, see E6\r\n- E6 [GT] branch other\r\n>>>>>>> claude/blend\r\n")
    out, info = union_errata(er, "E", "claude/blend")
    ok["errata: clashing E5/E6 renumbered to E7/E8 in theirs only"] = info["renumbered"] == {"E5": "E7", "E6": "E8"}
    ok["errata: header tagged, cross-reference moved, ours untouched"] = (
        "- E7 (drafted as E5 on claude/blend; renumbered at landing) [GT] branch thing, see E8\r\n" in out
        and "- E5 [WIN] main fix\r\n" in out and "- E8 (drafted as E6 on claude/blend; renumbered at landing)" in out)
    ok["errata: CRLF kept (the 2026-10-15 resolve_blend crash)"] = out.count("\n") == out.count("\r\n")
    out2, info2 = union_errata("<<<<<<< H\n- E9 a\n=======\n- E10 b\n>>>>>>> x\n")
    ok["errata: no clash -> nothing renumbered"] = info2["renumbered"] == {} and out2 == "- E9 a\n- E10 b\n"
    o = json.dumps({"tests": [{"id": "a", "test": "t::a"}, {"id": "b", "test": "t::b"}]}, indent=2)
    t = json.dumps({"tests": [{"id": "a", "test": "t::a"}, {"id": "b", "test": "t::c"},
                              {"id": "d", "test": "t::d"}]}, indent=2)
    out, info = union_json(o, t)
    got = json.loads(out)["tests"]
    ok["json: union by test name, colliding id suffixed, indent kept"] = (
        [e["id"] for e in got] == ["a", "b", "b_2", "d"] and info["added"] == 2 and out.startswith('{\n  "'))
    try:
        resolve(Path("x.chain.jsonl"))
        ok["chain file refused"] = False
    except Refuse:
        ok["chain file refused"] = True
    tmp = _sandbox()
    try:
        r = tmp / "repo"
        r.mkdir()
        _git(r, "init", "-q")
        (r / "tests.json").write_text(json.dumps({"checks": [{"id": "x"}]}, indent=2) + "\n", encoding="utf-8")
        (r / "progress.txt").write_bytes(b"start\r\n")
        _git(r, "add", ".")
        _git(r, "commit", "-qm", "base")
        _git(r, "checkout", "-qb", "br")
        (r / "tests.json").write_text(json.dumps({"checks": [{"id": "x"}, {"id": "y"}]}, indent=2) + "\n",
                                      encoding="utf-8")
        (r / "progress.txt").write_bytes(b"start\r\nbranch line\r\n")
        _git(r, "commit", "-qam", "br")
        _git(r, "checkout", "-q", "main")
        (r / "tests.json").write_text(json.dumps({"checks": [{"id": "x"}, {"id": "z"}]}, indent=2) + "\n",
                                      encoding="utf-8")
        (r / "progress.txt").write_bytes(b"start\r\nmain line\r\n")
        _git(r, "commit", "-qam", "main")
        _git(r, "merge", "br", check=False)
        i1 = resolve(r / "tests.json", r)
        i2 = resolve(r / "progress.txt", r)
        ids = [e["id"] for e in json.loads((r / "tests.json").read_text(encoding="utf-8"))["checks"]]
        ok["git: tests.json from index stages -> x, z, y"] = ids == ["x", "z", "y"] and i1["added"] == 1
        ok["git: progress.txt CRLF union on disk"] = (r / "progress.txt").read_bytes() == \
            b"start\r\nmain line\r\nbranch line\r\n" and i2["newline"] == "CRLF"
        _git(r, "add", "tests.json", "progress.txt")
        _git(r, "commit", "-qm", "merge")
        ok["git: merge commits after resolve"] = "merge" in _git(r, "log", "-1", "--format=%s")
    finally:
        _rmtree(tmp)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    opts = {"--repo": None, "--label": "the incoming branch", "--as": None, "--prefix": "E"}
    files, flags, i = [], set(), 0
    while i < len(argv):
        a = argv[i]
        if a in opts:
            if i + 1 >= len(argv):
                print(f"{a} needs a value")
                return 2
            opts[a] = argv[i + 1]
            i += 2
            continue
        if a in ("--dry-run", "--stage"):
            flags.add(a)
        elif a.startswith("--"):
            print(f"unknown option {a}")
            return 2
        else:
            files.append(Path(a))
        i += 1
    if not files:
        print(__doc__)
        return 2
    repo = Path(opts["--repo"]) if opts["--repo"] else None
    bad = 0
    for f in files:
        try:
            info = resolve(f, repo or f.parent, opts["--as"], opts["--label"], opts["--prefix"], "--dry-run" in flags)
            print(f"RESOLVED {f} {info}" + (" (dry run, not written)" if "--dry-run" in flags else ""))
            if "--stage" in flags and "--dry-run" not in flags:
                _git(repo or f.parent, "add", "--", str(f.resolve()))
        except Refuse as e:
            bad += 1
            print(f"REFUSED  {f}: {e}")
        except (OSError, UnicodeDecodeError) as e:
            bad += 1
            print(f"REFUSED  {f}: {e}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
