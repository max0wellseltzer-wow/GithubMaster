"""scratch_landing_audit - what in the scratchpads never landed, and what got written twice (backs scratch-landing-audit).

audit:  walk scratch folders and list ONLY the source files whose content is in no live repo's object store
        (git blob hash of the raw bytes, of the LF form and of the CRLF form, looked up with one
        `git cat-file --batch-check` per repo, so a CRLF checkout of a landed file counts as landed).
        Identical copies are grouped: one row per content, with its copy count.
census: give every script (.py .ps1 .sh .bat) its purpose from its docstring or leading comments, cluster the
        purposes (word-set Jaccard, single link), and flag REPEAT clusters that span sessions, exact DUP copies across
        sessions, and (with --repo) the orphans that never landed.
Walking skips .git, __pycache__, node_modules, venvs (any folder holding pyvenv.cfg), git clones (a folder holding
.git, unless --include-clones) and any path containing maxwellsPersonalnotes. Read-only: nothing is written.

    python scratch_landing_audit.py audit  ROOT [ROOT...] --repo REPO [--repo REPO2] [--sessions] [--ext .py,.md]
    python scratch_landing_audit.py census ROOT [ROOT...] [--repo REPO] [--sessions] [--threshold 0.35]
    python scratch_landing_audit.py --selftest
--sessions: each ROOT is a folder of sessions; ROOT/<session>/scratchpad is walked and labelled with the session id.
--repo also adds the repo's direct sub-folders that hold a .git (submodules). Exit 0 clean, 1 something unlanded
(audit) or repeated (census), 2 bad arguments.
"""
from __future__ import annotations

import hashlib
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv", ".pytest_cache", ".ruff_cache", ".mypy_cache",
             ".tox", "site-packages"}
SRC_EXT = {".py", ".md", ".toml", ".json", ".jsonl", ".sh", ".bat", ".ps1", ".txt", ".yml", ".yaml", ".cfg", ".ini",
           ".js", ".ts", ".html", ".css", ".csv", ".sql"}
SCRIPT_EXT = {".py", ".ps1", ".sh", ".bat"}
STOP = set("the and for with from into that this then than are was were will not but all any each per its use uses "
           "using via one two out off over only also when what which who how why can may own new old file files "
           "script tool run runs read reads write writes print prints list lists make makes".split())
PERSONAL = "maxwellspersonalnotes"


def walk(roots, sessions=False, include_clones=False, max_depth=8):
    """Yield (label, root, path) for every file under the roots, honouring the skip rules."""
    pairs = []
    for r in map(Path, roots):
        if sessions:
            for s in sorted(r.iterdir()) if r.is_dir() else []:
                sp = s / "scratchpad"
                if sp.is_dir():
                    pairs.append((s.name[:8], sp))
        else:
            pairs.append((r.name, r))
    for label, root in pairs:
        base_depth = len(root.parts)
        for dp, dns, fns in os.walk(root):
            d = Path(dp)
            keep = []
            for n in dns:
                sub = d / n
                if n in SKIP_DIRS or PERSONAL in n.lower() or (sub / "pyvenv.cfg").exists():
                    continue
                if not include_clones and (sub / ".git").exists():
                    continue
                if len(sub.parts) - base_depth > max_depth:
                    continue
                keep.append(n)
            dns[:] = sorted(keep)
            for f in sorted(fns):
                if PERSONAL in f.lower():
                    continue
                yield label, root, d / f


def blob_ids(data: bytes) -> set:
    lf = data.replace(b"\r\n", b"\n")
    forms = {data, lf, lf.replace(b"\n", b"\r\n")}
    return {hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest() for b in forms}


def repos_of(repos) -> list:
    out = []
    for r in map(Path, repos):
        if (r / ".git").exists():
            out.append(r)
        out.extend(sorted(c for c in r.iterdir() if c.is_dir() and (c / ".git").exists()) if r.is_dir() else [])
    return out


def known_blobs(repos, shas: set) -> set:
    """The subset of shas present in any repo's object store (one cat-file --batch-check per repo)."""
    found = set()
    todo = "\n".join(sorted(shas)) + "\n"
    for repo in repos_of(repos):
        r = subprocess.run(["git", "-C", str(repo), "cat-file", "--batch-check"], input=todo, capture_output=True,
                           text=True)
        for line in r.stdout.splitlines():
            parts = line.split()
            if len(parts) >= 2 and parts[1] != "missing":
                found.add(parts[0])
    return found


def audit(roots, repos, exts=SRC_EXT, sessions=False, include_clones=False, max_mb=5.0):
    groups, skipped, scanned = {}, [], 0
    for label, root, p in walk(roots, sessions, include_clones):
        if p.suffix.lower() not in exts:
            continue
        try:
            size = p.stat().st_size
            if size == 0:
                continue
            if size > max_mb * 1e6:
                skipped.append(str(p))
                continue
            data = p.read_bytes()
        except OSError:
            skipped.append(str(p))
            continue
        scanned += 1
        key = hashlib.sha1(data.replace(b"\r\n", b"\n")).hexdigest()
        g = groups.setdefault(key, {"ids": blob_ids(data), "copies": [], "size": size})
        g["copies"].append(f"{label}:{p.relative_to(root).as_posix()}")
    allids = set().union(*[g["ids"] for g in groups.values()]) if groups else set()
    found = known_blobs(repos, allids) if allids else set()
    unlanded = [g for g in groups.values() if not (g["ids"] & found)]
    unlanded.sort(key=lambda g: g["copies"][0])
    return {"scanned": scanned, "unique": len(groups), "landed": len(groups) - len(unlanded), "unlanded": unlanded,
            "skipped": skipped}


def purpose(p: Path) -> str:
    try:
        t = p.read_text(encoding="utf-8", errors="replace")[:4000]
    except OSError:
        return ""
    m = re.search(r'^\s*(?:[rRuU]?)(?:"""|\'\'\')(.*?)(?:"""|\'\'\'|\Z)', t, re.S)
    d = m.group(1) if m else ""
    if not d.strip():
        d = " ".join(ln.lstrip("#:;@ ").replace("REM ", "").strip() for ln in t.splitlines()[:8]
                     if re.match(r"\s*(#(?!!)|::|REM\b|<#)", ln))
    return " ".join(d.split())[:200]


def words(text: str) -> set:
    return {w for w in re.findall(r"[a-z][a-z0-9]{2,}", text.lower()) if w not in STOP}


def census(roots, repos=(), sessions=False, include_clones=False, threshold=0.35):
    items = []
    for label, root, p in walk(roots, sessions, include_clones):
        if p.suffix.lower() not in SCRIPT_EXT:
            continue
        try:
            data = p.read_bytes()
        except OSError:
            continue
        if not data:
            continue
        pur = purpose(p)
        items.append({"session": label, "path": p.relative_to(root).as_posix(), "purpose": pur,
                      "words": words(pur + " " + p.stem.replace("_", " ")), "ids": blob_ids(data),
                      "norm": hashlib.sha1(data.replace(b"\r\n", b"\n")).hexdigest()})
    if repos:
        found = known_blobs(repos, set().union(*[i["ids"] for i in items])) if items else set()
        for i in items:
            i["landed"] = bool(i["ids"] & found)
    parent = list(range(len(items)))

    def root_of(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for a in range(len(items)):
        for b in range(a + 1, len(items)):
            wa, wb = items[a]["words"], items[b]["words"]
            if items[a]["norm"] == items[b]["norm"] or (wa and wb and len(wa & wb) / len(wa | wb) >= threshold):
                parent[root_of(a)] = root_of(b)
    clusters = {}
    for i, it in enumerate(items):
        clusters.setdefault(root_of(i), []).append(it)
    out = []
    for members in clusters.values():
        sess = sorted({m["session"] for m in members})
        dup = len({m["norm"] for m in members}) < len(members) and len(sess) > 1
        flag = "DUP" if dup else ("REPEAT" if len(members) > 1 and len(sess) > 1 else
                                  ("SIMILAR" if len(members) > 1 else "SINGLE"))
        common = set.intersection(*[m["words"] for m in members]) if len(members) > 1 else members[0]["words"]
        out.append({"flag": flag, "sessions": sess, "theme": " ".join(sorted(common)[:6]), "members": members})
    order = {"DUP": 0, "REPEAT": 1, "SIMILAR": 2, "SINGLE": 3}
    out.sort(key=lambda c: (order[c["flag"]], -len(c["members"])))
    return {"scripts": len(items), "clusters": out,
            "orphans": [i for i in items if i.get("landed") is False]}


def _opts(args, names, multi=()):
    opts, rest, i = {n: [] for n in multi}, [], 0
    while i < len(args):
        a = args[i]
        if a in names or a in multi:
            if i + 1 >= len(args):
                raise ValueError(f"{a} needs a value")
            if a in multi:
                opts[a].append(args[i + 1])
            else:
                opts[a] = args[i + 1]
            i += 2
        elif a in ("--sessions", "--include-clones"):
            opts[a] = True
            i += 1
        elif a.startswith("--"):
            raise ValueError(f"unknown flag {a}")
        else:
            rest.append(a)
            i += 1
    return opts, rest


def main(argv) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    if not argv or argv[0] not in ("audit", "census"):
        print(__doc__)
        return 2
    try:
        o, roots = _opts(argv[1:], {"--ext", "--threshold", "--max-mb"}, multi={"--repo"})
    except ValueError as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    if not roots or any(not Path(r).is_dir() for r in roots):
        print("REFUSED: give existing ROOT folders", file=sys.stderr)
        return 2
    ses, cl = bool(o.get("--sessions")), bool(o.get("--include-clones"))
    if argv[0] == "audit":
        if not o["--repo"]:
            print("REFUSED: audit needs at least one --repo", file=sys.stderr)
            return 2
        exts = {e if e.startswith(".") else "." + e for e in o["--ext"].split(",")} if "--ext" in o else SRC_EXT
        r = audit(roots, o["--repo"], exts, ses, cl, float(o.get("--max-mb", 5)))
        print("status\tcopies\tbytes\tfirst copy\tother copies")
        for g in r["unlanded"]:
            print(f"UNLANDED\t{len(g['copies'])}\t{g['size']}\t{g['copies'][0]}\t{'; '.join(g['copies'][1:4])}")
        print(f"scanned {r['scanned']} files, {r['unique']} distinct contents, {r['landed']} landed, "
              f"{len(r['unlanded'])} UNLANDED, {len(r['skipped'])} skipped (too big or unreadable)")
        return 1 if r["unlanded"] else 0
    r = census(roots, o["--repo"], ses, cl, float(o.get("--threshold", 0.35)))
    for c in r["clusters"]:
        if c["flag"] == "SINGLE":
            continue
        print(f"{c['flag']}\t{len(c['members'])} scripts\t{','.join(c['sessions'])}\ttheme: {c['theme']}")
        for m in c["members"][:8]:
            land = "" if "landed" not in m else ("  [landed]" if m["landed"] else "  [ORPHAN]")
            print(f"    {m['session']}:{m['path']}{land}  | {m['purpose'][:110]}")
    singles = sum(c["flag"] == "SINGLE" for c in r["clusters"])
    rep = sum(c["flag"] in ("DUP", "REPEAT") for c in r["clusters"])
    print(f"{r['scripts']} scripts, {len(r['clusters'])} clusters ({rep} DUP/REPEAT across sessions, {singles} single), "
          f"{len(r['orphans'])} orphans never landed" + ("" if o["--repo"] else " (no --repo: landing not checked)"))
    return 1 if rep else 0


def _selftest() -> bool:
    ok = {}
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid", GIT_COMMITTER_NAME="t",
               GIT_COMMITTER_EMAIL="t@example.invalid")
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        repo = td / "repo"
        repo.mkdir()
        (repo / "landed.py").write_bytes(b'"""fetch bars from the feed"""\nx = 1\n')
        subprocess.run(["git", "init", "-q", str(repo)], check=True, env=env)
        subprocess.run(["git", "-C", str(repo), "-c", "core.autocrlf=false", "add", "."], check=True, env=env)
        subprocess.run(["git", "-C", str(repo), "commit", "-qm", "c"], check=True, env=env)
        sess = td / "sessions"
        a = sess / "aaaaaaaa-1" / "scratchpad"
        b = sess / "bbbbbbbb-2" / "scratchpad"
        for d in (a, b, a / "__pycache__", a / "venvx", a / "clone", a / "maxwellsPersonalnotes"):
            d.mkdir(parents=True)
        (a / "landed_crlf.py").write_bytes(b'"""fetch bars from the feed"""\r\nx = 1\r\n')      # landed, CRLF form
        (a / "new_tool.py").write_bytes(b'"""rescue unlanded scratch files by blob hash"""\nprint(1)\n')
        (b / "copy_of_new.py").write_bytes(b'"""rescue unlanded scratch files by blob hash"""\nprint(1)\n')
        (b / "walker.py").write_bytes(b'# rescue unlanded scratch files and blob hash them\nprint(2)\n')
        (b / "other.ps1").write_bytes(b'# draw a chart of equity\nWrite-Host 1\n')
        (a / "__pycache__" / "junk.py").write_bytes(b"cached = 1\n")
        (a / "venvx" / "pyvenv.cfg").write_bytes(b"home = x\n")
        (a / "venvx" / "lib.py").write_bytes(b"venv = 1\n")
        (a / "clone" / ".git").write_bytes(b"gitdir: x\n")
        (a / "clone" / "c.py").write_bytes(b"clone = 1\n")
        (a / "maxwellsPersonalnotes" / "secret.py").write_bytes(b"personal = 1\n")
        (a / "empty.py").write_bytes(b"")
        r = audit([sess], [repo], sessions=True)
        firsts = [g["copies"][0] for g in r["unlanded"]]
        allc = [c for g in r["unlanded"] for c in g["copies"]]
        ok["a CRLF copy of a committed file counts as landed"] = not any("landed_crlf" in c for c in allc)
        ok["a never-committed file is UNLANDED"] = any("new_tool.py" in c for c in allc)
        ok["identical copies across sessions are one row with 2 copies"] = any(
            len(g["copies"]) == 2 and {"aaaaaaaa:new_tool.py", "bbbbbbbb:copy_of_new.py"} == set(g["copies"])
            for g in r["unlanded"])
        ok["pycache, venvs, clones and personal paths are never walked"] = not any(
            x in " ".join(allc) for x in ("junk", "lib.py", "c.py", "secret"))
        ok["empty files are ignored"] = not any("empty.py" in c for c in allc)
        ok["sessions are labelled by their 8-char id"] = all(c.split(":")[0] in ("aaaaaaaa", "bbbbbbbb") for c in firsts)
        c = census([sess], [repo], sessions=True)
        flags = {cl["flag"]: cl for cl in c["clusters"]}
        dup = flags.get("DUP")
        ok["census flags the same script in two sessions as DUP"] = dup is not None and len(dup["members"]) >= 2
        ok["census clusters a reworded walker with it (REPEAT or DUP cluster)"] = dup is not None and any(
            m["path"] == "walker.py" for m in dup["members"])
        ok["an unrelated script stays SINGLE"] = any(cl["flag"] == "SINGLE" and cl["members"][0]["path"] == "other.ps1"
                                                     for cl in c["clusters"])
        ok["purpose comes from the docstring or leading comments"] = any(
            "draw a chart" in m["purpose"] for cl in c["clusters"] for m in cl["members"])
        ok["orphans exclude the landed script"] = {o["path"] for o in c["orphans"]} == {
            "new_tool.py", "copy_of_new.py", "walker.py", "other.ps1"}
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()):
            rc = main(["audit", str(sess), "--sessions", "--repo", str(repo)])
            rc0 = main(["audit", str(repo), "--repo", str(repo), "--include-clones"])
        ok["audit exits 1 when something is unlanded and 0 when all landed"] = rc == 1 and rc0 == 0
        with contextlib.redirect_stderr(io.StringIO()):
            ok["audit without --repo is refused (2)"] = main(["audit", str(sess)]) == 2
            ok["an unknown flag is refused (2)"] = main(["census", str(sess), "--bogus", "1"]) == 2
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
