"""packet_check - check what pasted cloud packets / work orders CLAIM against what git says NOW.

Each paste file is one paste, in the order given (oldest first); --split TEXT also cuts a file wherever a line
starts with TEXT. Claims found on each line that names a known branch (any ref under --refs, matched by its full
name, e.g. claude/context-v4, with or without "origin/"):
  HEAD     "<branch> @ <sha>" or a 7-40 hex sha on the line -> MATCH / MOVED (+n since) / REWRITTEN (sha not in the
           branch: force-pushed) / UNKNOWN-SHA
  SCOPE    "<dir>/ only" or "only <dir>/" -> every path the branch changes (base...branch) must sit under it
  ORDER    "do not land" / "don't land" / "hold" -> HOLD; "land" / "merge" / "ready" -> LAND. The NEWEST paste's
           order for a branch wins (Max, 2026-10-15: "newest instruction wins"); older ones are shown as overridden.
Also: a "claude/<name>" token that is not a known ref -> GONE; "claims/takes/reserves D159" (or D159-D161) ->
TAKEN if the base's DECISIONS.md defines it, else FREE. Every branch row says whether it is already MERGED.
NEEDS MAX lists what only Max can settle: out-of-scope files, rewritten heads, HOLD orders, taken decision ids.

    python packet_check.py --repo R paste1.txt [paste2.txt ...] [--base origin/main] [--refs refs/remotes/origin/]
                           [--split "=== PASTE"] [--json]
    python packet_check.py --selftest
Exit: 0 nothing needs Max, 1 something does, 2 bad args / git error. Read-only (run `git fetch` first yourself).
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

SHA = re.compile(r"(?<![0-9a-zA-Z])([0-9a-f]{7,40})(?![0-9a-zA-Z])")
HOLD = re.compile(r"\b(do not land|don'?t land|do-not-land|not to land|hold)\b", re.I)
LAND = re.compile(r"\b(land|merge|ready)\b", re.I)
DCLAIM = re.compile(r"\b(?:claims?|claiming|takes?|taking|reserves?|reserving)\b", re.I)
DRANGE = re.compile(r"\bD(\d+)(?:\s*[-–]\s*D?(\d+))?\b")


class GitError(Exception):
    pass


def _git(repo: Path, *args: str, check: bool = True) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)
    if check and r.returncode != 0:
        raise GitError(f"git {' '.join(args)}: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout.decode("utf-8", "replace").strip() if r.returncode == 0 else ""


def _anc(repo: Path, a: str, b: str) -> bool:
    return subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", a, b],
                          capture_output=True).returncode == 0


def load_pastes(files: list, split: str | None) -> list:
    pastes = []
    for f in files:
        text = Path(f).read_bytes().decode("utf-8", "replace")
        if not split:
            pastes.append(text)
            continue
        cur = []
        for ln in text.splitlines():
            if ln.startswith(split) and cur:
                pastes.append("\n".join(cur))
                cur = []
            cur.append(ln)
        pastes.append("\n".join(cur))
    return pastes


def known_branches(repo: Path, prefix: str) -> dict:
    out = {}
    for ln in _git(repo, "for-each-ref", "--format=%(refname)", prefix).splitlines():
        if ln.endswith("/HEAD"):
            continue
        out[ln[len(prefix):]] = ln
    return out


def _mentions(line: str, names: list) -> list:
    found = []
    for n in sorted(names, key=len, reverse=True):
        pat = r"(?<![\w./-])(?:origin/)?" + re.escape(n) + r"(?![\w/-])"
        if re.search(pat, line) and not any(n in f for f in found):
            found.append(n)
    return found


def check(repo: Path, pastes: list, base: str, prefix: str) -> dict:
    branches = known_branches(repo, prefix)
    base_dec = _git(repo, "show", f"{base}:DECISIONS.md", check=False)
    defined = {int(m) for m in re.findall(r"^\|\s*D(\d+)\s*\|", base_dec, re.M)}
    rows, orders, needs = [], {}, []
    for pi, text in enumerate(pastes, 1):
        for li, line in enumerate(text.splitlines(), 1):
            where = f"paste {pi} line {li}"
            for tok in re.findall(r"(?<![\w/-])(?:origin/)?(claude/[\w.-]+[\w])", line):
                if tok not in branches:
                    rows.append((where, f"{tok}", "GONE: no such branch now (deleted, renamed or never pushed)"))
            ids = []
            for m in DCLAIM.finditer(line):                  # every id after the verb, to the end of the sentence
                seg = line[m.end():].split(". ")[0]
                ids += [(int(a), int(b) if b else int(a)) for a, b in DRANGE.findall(seg)]
            for lo, hi in dict.fromkeys(ids):
                for n in range(lo, min(hi, lo + 50) + 1):
                    state = "TAKEN on base" if n in defined else "FREE on base"
                    rows.append((where, f"claims D{n}", state))
                    if n in defined:
                        needs.append(f"D{n} is claimed in {where} but {base} already defines it")
            for b in _mentions(line, list(branches)):
                ref = branches[b]
                head = _git(repo, "rev-parse", ref)
                merged = _anc(repo, ref, base)
                tail = " (already MERGED into base)" if merged else ""
                rest = line.replace(b, " ")
                for sha in SHA.findall(rest):
                    full = _git(repo, "rev-parse", "--verify", "-q", f"{sha}^{{commit}}", check=False)
                    if not full:
                        st = "UNKNOWN-SHA: not in this repo (fetch?)"
                    elif full == head:
                        st = "MATCH"
                    elif _anc(repo, full, head):
                        n = _git(repo, "rev-list", "--count", f"{full}..{head}")
                        st = f"MOVED: head now {head[:7]} (+{n} since the paste)"
                    else:
                        st = f"REWRITTEN: {sha} is not in the branch any more (force-push); head {head[:7]}"
                        needs.append(f"{b}: head rewritten since {where}")
                    rows.append((where, f"{b} @ {sha}", st + tail))
                for scope in re.findall(r"([\w.-]+/)\s+only\b|\bonly\s+([\w.-]+/)", rest):
                    scope = scope[0] or scope[1]
                    paths = [p for p in _git(repo, "diff", "--name-only", f"{base}...{ref}").splitlines() if p]
                    out = [p for p in paths if not p.startswith(scope)]
                    st = ("IN SCOPE" if not out else "OUT OF SCOPE: " + ", ".join(out[:8])
                          + (f" (+{len(out) - 8} more)" if len(out) > 8 else ""))
                    rows.append((where, f"{b} scope {scope}", st + tail))
                    if out:
                        needs.append(f"{b}: claimed '{scope} only' in {where}, also changes {len(out)} other path(s)")
                order = "HOLD" if HOLD.search(rest) else ("LAND" if LAND.search(rest) else None)
                if order:
                    orders.setdefault(b, []).append((pi, li, order))
                    rows.append((where, f"{b} order {order}", ("MERGED already" if merged else "not merged")))
    state = {}
    for b, os_ in orders.items():
        newest = max(os_)
        older = [o for o in os_ if o != newest and o[2] != newest[2]]
        state[b] = {"newest": newest[2], "from": f"paste {newest[0]} line {newest[1]}",
                    "overrides": [f"{o[2]} (paste {o[0]} line {o[1]})" for o in older]}
        if newest[2] == "HOLD" and not _anc(repo, branches[b], base):
            needs.append(f"{b}: newest order is HOLD ({state[b]['from']}) - only Max lifts it")
    return {"rows": rows, "orders": state, "needs_max": needs}


def render(rep: dict) -> str:
    w = max([len(r[1]) for r in rep["rows"]] + [10])
    out = [f"{'where':<20} {'claim':<{w}}  state now"]
    out += [f"{r[0]:<20} {r[1]:<{w}}  {r[2]}" for r in rep["rows"]]
    if rep["orders"]:
        out += ["", "orders (newest instruction wins):"]
        for b, s in rep["orders"].items():
            out.append(f"  {b}: {s['newest']} from {s['from']}"
                       + (f"; overrides {', '.join(s['overrides'])}" if s["overrides"] else ""))
    out += ["", f"NEEDS MAX ({len(rep['needs_max'])}):"] + [f"  - {n}" for n in rep["needs_max"]]
    return "\n".join(out)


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
    tmp = Path(tempfile.mkdtemp(prefix="packet_selftest_"))
    cfg = tmp / "gitconfig"
    cfg.write_text("[user]\n\tname = selftest\n\temail = \n[core]\n\tautocrlf = false\n[init]\n\tdefaultBranch = main\n",
                   encoding="utf-8")
    os.environ["GIT_CONFIG_GLOBAL"] = str(cfg)
    os.environ["GIT_CONFIG_NOSYSTEM"] = "1"
    return tmp


def _selftest() -> bool:
    ok = {}
    tmp = _sandbox()
    try:
        r = tmp / "repo"
        r.mkdir()

        def put(name: str, text: str, msg: str) -> str:
            p = r / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
            _git(r, "add", "-A")
            _git(r, "commit", "-qm", msg)
            return _git(r, "rev-parse", "HEAD")
        _git(r, "init", "-q")
        put("DECISIONS.md", "| D158 | v3 |\n| D159 | ruling |\n", "base")
        _git(r, "checkout", "-qb", "claude/context-v4")
        first = put("plans/ctx.md", "v4\n", "ctx")
        put("WEEKLY_SHEET.md", "sheet\n", "sheet")
        _git(r, "checkout", "-qb", "claude/d70-retire", "main")
        put("plans/d70.md", "retire\n", "d70")
        _git(r, "checkout", "-qb", "claude/old", "main")
        old = put("plans/old.md", "o\n", "old")
        _git(r, "checkout", "-qb", "claude/rewritten", "main")
        gone_sha = put("x.md", "1\n", "x1")
        _git(r, "reset", "-q", "--hard", "main")
        put("x.md", "2\n", "x2 (force-pushed)")
        _git(r, "checkout", "-q", "main")
        _git(r, "merge", "-q", "--no-ff", "-m", "land old", "claude/old")
        p1 = (f"Packet A\nclaude/context-v4 @ {first[:7]} is plans/ only, ready to land\n"
              f"land claude/d70-retire after the check\nclaude/old @ {old[:7]}\n"
              f"claude/rewritten @ {gone_sha[:9]}\nclaude/ghost-branch has the rest\n")
        p2 = "Packet B (later)\nDO NOT LAND claude/d70-retire until Max reads it\nthis session takes D159 and D160\n"
        rep = check(r, [p1, p2], "main", "refs/heads/")
        st = {c: s for _, c, s in rep["rows"]}
        ok["moved head reported with count"] = st.get(f"claude/context-v4 @ {first[:7]}", "").startswith("MOVED") and \
            "(+1 since" in st[f"claude/context-v4 @ {first[:7]}"]
        ok["'plans/ only' violated -> OUT OF SCOPE names the file"] = "WEEKLY_SHEET.md" in st.get(
            "claude/context-v4 scope plans/", "")
        ok["newest instruction wins (HOLD over LAND)"] = (rep["orders"]["claude/d70-retire"]["newest"] == "HOLD"
                                                         and rep["orders"]["claude/d70-retire"]["overrides"])
        ok["merged branch says MERGED"] = "MERGED" in st.get(f"claude/old @ {old[:7]}", "")
        ok["force-pushed sha -> REWRITTEN"] = st.get(f"claude/rewritten @ {gone_sha[:9]}", "").startswith("REWRITTEN")
        ok["unknown claude/ branch -> GONE"] = st.get("claude/ghost-branch", "").startswith("GONE")
        ok["D159 TAKEN, D160 FREE"] = st.get("claims D159") == "TAKEN on base" and st.get("claims D160") == "FREE on base"
        nm = " | ".join(rep["needs_max"])
        ok["NEEDS MAX lists scope, HOLD, rewritten, taken id"] = all(
            k in nm for k in ("context-v4", "HOLD", "D159", "claude/rewritten"))
        f1, f2 = tmp / "p.txt", tmp / "q.txt"
        f1.write_text(p1 + "=== PASTE 2\n" + p2, encoding="utf-8")
        ok["--split cuts one file into two pastes"] = len(load_pastes([str(f1)], "=== PASTE")) == 2
        f2.write_text("claude/context-v4 is plans/ only\n", encoding="utf-8")
        rc = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "--repo", str(r), "--base", "main",
                             "--refs", "refs/heads/", str(f2)], capture_output=True, text=True)
        ok["CLI exits 1 when something needs Max"] = rc.returncode == 1 and "NEEDS MAX (1)" in rc.stdout
    finally:
        _rmtree(tmp)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    o = {"--repo": ".", "--base": "origin/main", "--refs": "refs/remotes/origin/", "--split": None}
    files, as_json, i = [], False, 0
    while i < len(argv):
        a = argv[i]
        if a in o and i + 1 < len(argv):
            o[a] = argv[i + 1]
            i += 2
            continue
        if a == "--json":
            as_json = True
        elif a.startswith("--"):
            print(f"bad argument {a}")
            return 2
        else:
            files.append(a)
        i += 1
    if not files:
        print(__doc__)
        return 2
    try:
        rep = check(Path(o["--repo"]), load_pastes(files, o["--split"]), o["--base"], o["--refs"])
    except (GitError, OSError) as e:
        print(f"ERROR {e}")
        return 2
    print(json.dumps(rep, indent=1) if as_json else render(rep))
    return 1 if rep["needs_max"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
