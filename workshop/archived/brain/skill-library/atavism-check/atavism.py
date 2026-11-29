"""atavism - find code that was deliberately deleted and later came back (atavism-check skill).

An atavism is an ancestral trait that reappears after generations of absence (a whale's hind-limb bones, a
human tail). In code it is the retry loop, workaround or flag someone removed ON PURPOSE - and that is now back,
often without anyone re-reading why it was removed. Method: replay the first-parent history as -U0 patches,
keep a whole-tree count per NORMALISED line (whitespace collapsed); a line DIES when its count drops to 0 (a
move in one commit nets to zero and is not a death) and is REBORN when it rises again. Report every line that
died, was reborn, and exists in the tree at REV now - with the deleting commit, its full message (the reason it
was removed), and the reintroducing commit.

    python atavism.py REPO [--rev HEAD] [--pattern REGEX] [--min-len 12] [--path P ...] [--top 20]
    python atavism.py --selftest
"""
from __future__ import annotations

import re
import sys
import tempfile
import time
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "ship-of-theseus"))
from theseus import GitError, build, git, make_repo, require_repo, rmtree, verify_rev  # noqa: E402

_WS = re.compile(r"\s+")


def norm(line: str) -> str:
    return _WS.sub(" ", line).strip()


def _worth(s: str, min_len: int, rx) -> bool:
    if len(s) < min_len or not any(ch.isalnum() for ch in s):
        return False
    return rx is None or bool(rx.search(s))


def find_atavisms(repo, rev="HEAD", pattern=None, min_len=12, paths=()) -> list:
    top = require_repo(repo)
    verify_rev(top, rev)
    rx = re.compile(pattern) if pattern else None
    args = ["log", "--reverse", "--first-parent", "--diff-merges=first-parent", "-p", "-U0", "--no-renames",
            "--no-color", "--format=%x1e%H%x1f%at%x1f%B%x1d", rev]
    if pattern:
        args.insert(1, f"-G{pattern}")       # only commits whose diff touches a matching line
    if paths:
        args += ["--", *paths]
    out = git(top, *args)
    count, death, events = {}, {}, {}
    for chunk in out.split("\x1e")[1:]:
        head, _, patch = chunk.partition("\x1d")
        sha, ts, msg = head.split("\x1f", 2)
        delta, in_hunk = {}, False
        for ln in patch.split("\n"):
            if ln.startswith("diff --git"):
                in_hunk = False
            elif ln.startswith("@@"):
                in_hunk = True
            elif in_hunk and ln[:1] in "+-" and ln:
                s = norm(ln[1:])
                if _worth(s, min_len, rx):
                    delta[s] = delta.get(s, 0) + (1 if ln[0] == "+" else -1)
        info = {"sha": sha, "time": int(ts), "msg": msg.strip()}
        for s, d in delta.items():
            old = count.get(s, 0)
            new = old + d
            count[s] = new
            if old > 0 and new <= 0:
                death[s] = info
            elif old <= 0 < new and s in death:
                events[s] = (death[s], info)
    present = set(norm(x) for x in git(top, "grep", "-I", "-h", "-e", "", rev, *(["--", *paths] if paths else [])
                                       ).split("\n"))
    res = []
    for s, (d, b) in events.items():
        if s in present and b["time"] >= d["time"] and count.get(s, 0) > 0:
            res.append({"line": s, "deleted": d, "reborn": b})
    res.sort(key=lambda r: (-r["reborn"]["time"], r["line"]))
    return res


def report(res, top=20) -> str:
    out = [f"{len(res)} atavism(s) - deliberately deleted lines that are back in the tree"]
    for r in res[:top]:
        d, b = r["deleted"], r["reborn"]
        out.append(f"  {r['line'][:90]}")
        out.append(f"    deleted  {d['sha'][:7]} {time.strftime('%Y-%m-%d', time.gmtime(d['time']))}  why: "
                   + " | ".join(d["msg"].splitlines())[:160])
        out.append(f"    reborn   {b['sha'][:7]} {time.strftime('%Y-%m-%d', time.gmtime(b['time']))}  "
                   + (b["msg"].splitlines() or [""])[0][:100])
    return "\n".join(out)


def _selftest() -> bool:
    ok, t0 = {}, time.time()
    repo = make_repo("atavism_")
    try:
        a0 = ("import os\nretry_with_backoff(max_tries=5)\ndead_code_path_forever()\nmoved_function_call(x)\n"
              "flip_flop_feature_flag()\n}\nkeep_this_line_forever()\n")
        build(repo, [
            {"msg": "c1 initial", "files": {"a.py": a0}, "day": 0},
            {"msg": "c2 remove retry\n\nIt hid real outages behind silent retries.",
             "files": {"a.py": "import os\nmoved_function_call(x)\nflip_flop_feature_flag()\nkeep_this_line_forever()\n"},
             "day": 1},
            {"msg": "c3 move a call between files",
             "files": {"a.py": "import os\nflip_flop_feature_flag()\nkeep_this_line_forever()\n",
                       "c.py": "moved_function_call(x)\n"}, "day": 2},
            {"msg": "c4 bring back flag", "files": {"b.py": "flip_flop_feature_flag()\n}\n"}, "day": 3},
            {"msg": "c5 drop flag + brace from a", "files": {"a.py": "import os\nkeep_this_line_forever()\n"}, "day": 4},
            {"msg": "c6 flaky network, add retry", "files": {"b.py": "}\n        retry_with_backoff(max_tries=5)\n"},
             "day": 5},
        ])
        res = find_atavisms(repo)
        lines = {r["line"]: r for r in res}
        ok["deleted-then-reintroduced line found (indent-insensitive)"] = "retry_with_backoff(max_tries=5)" in lines
        r = lines.get("retry_with_backoff(max_tries=5)")
        ok["deleting commit + its WHY message reported"] = bool(r) and r["deleted"]["msg"].startswith("c2") and "outages" in r["deleted"]["msg"]
        ok["reintroducing commit is c6"] = bool(r) and r["reborn"]["msg"].startswith("c6")
        ok["a move within one commit is not a death"] = "moved_function_call(x)" not in lines
        ok["deleted and never back is not an atavism"] = "dead_code_path_forever()" not in lines
        ok["line reborn then deleted again (gone now) is not reported"] = "flip_flop_feature_flag()" not in lines
        ok["short lines like '}' ignored (min_len)"] = "}" not in lines and len(res) == 1
        ok["pattern mode (-G) finds only matching lines"] = ([x["line"] for x in find_atavisms(repo, pattern="retry_with")]
                                                           == ["retry_with_backoff(max_tries=5)"]
                                                           and find_atavisms(repo, pattern="zzz_nothing") == [])
        ok["report shows why"] = "why: c2 remove retry" in report(res)
        try:
            find_atavisms(repo, rev="no-such-ref")
            ok["planted unknown rev raises GitError"] = False
        except GitError:
            ok["planted unknown rev raises GitError"] = True
        bad = tempfile.mkdtemp(prefix="atavism_nonrepo_")
        try:
            find_atavisms(bad)
            ok["non-repo path raises GitError"] = False
        except GitError:
            ok["non-repo path raises GitError"] = True
        finally:
            rmtree(bad)
    finally:
        rmtree(repo)
    ok["temp repo cleaned up"] = not repo.exists()
    ok["under 30 s"] = time.time() - t0 < 30
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    import argparse
    ap = argparse.ArgumentParser(description="deleted code that came back")
    ap.add_argument("repo")
    ap.add_argument("--rev", default="HEAD")
    ap.add_argument("--pattern")
    ap.add_argument("--min-len", type=int, default=12)
    ap.add_argument("--path", action="append", default=[])
    ap.add_argument("--top", type=int, default=20)
    a = ap.parse_args(argv)
    try:
        print(report(find_atavisms(a.repo, a.rev, a.pattern, a.min_len, a.path), a.top))
    except (GitError, re.error) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
