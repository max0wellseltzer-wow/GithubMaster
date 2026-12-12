"""since_last_look - only the commits that landed since you last looked, across a root's repos and submodules
(backs the submodule-since-last-look skill).

Repos = the root plus every directory under it (to --depth levels) holding a .git directory or a .git file (a
submodule or worktree). For each repo, HEAD is read with `git -C <repo> rev-parse HEAD` and compared with the sha
stored for that repo in the state file:
  NEW       never looked at before - shows the last --first commits
  MOVED     HEAD moved forward - shows `git -C <repo> log --oneline <last>..HEAD`
  REWRITTEN the stored sha is no longer an ancestor of HEAD (rebase/reset) - shows the last --first commits
  same      nothing new (counted, not printed unless --verbose)
Every git call is read-only and runs with GIT_OPTIONAL_LOCKS=0, so even the index is never refreshed.
The state file is only written with --mark (atomic replace), and a state file that is not a JSON object
is refused instead of overwritten.

    python since_last_look.py ROOT [--state FILE] [--depth 3] [--first 5] [--max 40] [--mark] [--verbose]
    python since_last_look.py --selftest
--state defaults to ~/.claude/state/since_last_look.json (or $SINCE_LAST_LOOK_STATE). Exit 0, 2 bad args/state.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
SKIP = {"node_modules", "__pycache__", ".venv", "venv", "site-packages", ".git"}


def default_state() -> Path:
    return Path(os.environ.get("SINCE_LAST_LOOK_STATE") or Path.home() / ".claude" / "state" / "since_last_look.json")


def git(repo: Path, *args) -> tuple:
    env = {**os.environ, "GIT_OPTIONAL_LOCKS": "0", "GIT_TERMINAL_PROMPT": "0"}
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, env=env,
                       encoding="utf-8", errors="replace", timeout=60)
    return r.returncode, r.stdout.strip()


def find_repos(root: Path, depth: int) -> list:
    root = Path(root).resolve()
    out = [root] if (root / ".git").exists() else []
    stack = [(root, 0)]
    while stack:
        d, lvl = stack.pop()
        if lvl >= depth:
            continue
        try:
            subs = [e for e in os.scandir(d) if e.is_dir(follow_symlinks=False) and e.name not in SKIP]
        except OSError:
            continue
        for e in subs:
            p = Path(e.path)
            if (p / ".git").exists():
                out.append(p)
            stack.append((p, lvl + 1))
    return sorted(set(out))


def load_state(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        st = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        raise ValueError(f"state file {path} is not valid JSON ({e}); refusing to touch it") from e
    if not isinstance(st, dict) or not all(isinstance(v, str) for v in st.values()):
        raise ValueError(f"state file {path} is not a {{repo: sha}} object; refusing to touch it")
    return st


def look(root, state: dict, depth: int = 3, first: int = 5, max_lines: int = 40) -> list:
    rows = []
    for repo in find_repos(Path(root), depth):
        rc, head = git(repo, "rev-parse", "HEAD")
        if rc != 0:
            rows.append({"repo": str(repo), "status": "NO-HEAD", "head": "", "commits": []})
            continue
        key = str(repo)
        last = state.get(key)
        if last == head:
            rows.append({"repo": key, "status": "same", "head": head, "commits": []})
            continue
        if last and git(repo, "merge-base", "--is-ancestor", last, head)[0] == 0:
            status, rng = "MOVED", [f"{last}..{head}"]
        else:
            status, rng = ("REWRITTEN" if last else "NEW"), ["-n", str(first), head]
        rc, log = git(repo, "log", "--oneline", "--no-decorate", "--format=%h %ad %s", "--date=short", *rng)
        commits = log.splitlines() if rc == 0 else []
        n_total = len(commits)
        rows.append({"repo": key, "status": status, "head": head, "last": last, "total": n_total,
                     "commits": commits[:max_lines]})
    return rows


def mark(path: Path, state: dict, rows: list) -> dict:
    new = {**state, **{r["repo"]: r["head"] for r in rows if r["head"]}}
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(new, indent=1, sort_keys=True), encoding="utf-8")
    os.replace(tmp, path)
    return new


def render(rows: list, root, verbose: bool) -> str:
    same = sum(r["status"] == "same" for r in rows)
    out = [f"# {len(rows)} repo(s) under {root}: {same} unchanged since last look"]
    for r in rows:
        if r["status"] == "same" and not verbose:
            continue
        rel = os.path.relpath(r["repo"], root) if r["repo"] != str(Path(root).resolve()) else "."
        what = {"MOVED": f"{r.get('total', 0)} new commit(s)", "NEW": "first look, latest shown",
                "REWRITTEN": f"history rewritten since {str(r.get('last'))[:8]}, latest shown",
                "same": "unchanged", "NO-HEAD": "no commits / not readable"}[r["status"]]
        out.append(f"\n## {rel}  [{r['status']}] {what}  head {r['head'][:8]}")
        out += ["   " + c for c in r["commits"]]
        if r.get("total", 0) > len(r["commits"]):
            out.append(f"   ... +{r['total'] - len(r['commits'])} more")
    return "\n".join(out)


def _selftest() -> bool:
    ok = {}
    ident = ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false"]

    def commit(repo, msg):
        (repo / "f.txt").write_text(msg, encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "add", "f.txt"], capture_output=True)
        subprocess.run(["git", "-C", str(repo), *ident, "commit", "-q", "-m", msg], capture_output=True)

    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "root"
        sub = root / "tv-sub"
        sub.mkdir(parents=True)
        for r in (root, sub):
            subprocess.run(["git", "init", "-q", str(r)], capture_output=True)
        commit(root, "root one")
        commit(sub, "sub one")
        commit(sub, "sub two")
        state_p = Path(td) / "state" / "seen.json"
        rows = look(root, load_state(state_p))
        S = {Path(r["repo"]).name: r for r in rows}
        ok["the root and a nested repo are both found"] = set(S) == {"root", "tv-sub"}
        ok["first look is NEW and shows the latest commits"] = (
            S["tv-sub"]["status"] == "NEW" and len(S["tv-sub"]["commits"]) == 2)
        ok["a look without --mark writes no state"] = not state_p.exists()
        st = mark(state_p, {}, rows)
        commit(sub, "sub three")
        commit(sub, "sub four")
        rows2 = look(root, load_state(state_p))
        S2 = {Path(r["repo"]).name: r for r in rows2}
        ok["planted known answer: after mark + 2 commits, exactly those 2 show as MOVED"] = (
            S2["tv-sub"]["status"] == "MOVED" and [c.split(" ", 2)[2] for c in S2["tv-sub"]["commits"]]
            == ["sub four", "sub three"])
        ok["an unchanged repo is 'same' and prints nothing"] = (
            S2["root"]["status"] == "same" and "## ." not in render(rows2, root, False))
        subprocess.run(["git", "-C", str(sub), "reset", "-q", "--hard", "HEAD~3"], capture_output=True)
        commit(sub, "sub rewritten")
        rows3 = look(root, load_state(state_p))
        ok["a rebased/reset repo is REWRITTEN, not silently MOVED"] = (
            {Path(r["repo"]).name: r for r in rows3}["tv-sub"]["status"] == "REWRITTEN")
        bad = Path(td) / "bad.json"
        bad.write_text("[1, 2", encoding="utf-8")
        try:
            load_state(bad)
            ok["planted bad input: a corrupt state file is refused, not overwritten"] = False
        except ValueError:
            ok["planted bad input: a corrupt state file is refused, not overwritten"] = (
                bad.read_text(encoding="utf-8") == "[1, 2"
                and main([str(root), "--state", str(bad), "--mark"]) == 2
                and bad.read_text(encoding="utf-8") == "[1, 2")
        ok["the state file holds one sha per repo"] = len(st) == 2 and all(len(v) == 40 for v in st.values())
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def _opt(argv, name, default, cast=str):
    if name in argv:
        i = argv.index(name)
        v = cast(argv[i + 1])
        del argv[i:i + 2]
        return v
    return default


def main(argv) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    argv = list(argv)
    state_p = Path(_opt(argv, "--state", str(default_state()))).expanduser()
    depth = _opt(argv, "--depth", 3, int)
    first = _opt(argv, "--first", 5, int)
    mx = _opt(argv, "--max", 40, int)
    flags = {a for a in argv if a.startswith("--")}
    pos = [a for a in argv if not a.startswith("--")]
    if len(pos) != 1 or not Path(pos[0]).is_dir():
        print("bad args: need one existing ROOT directory", file=sys.stderr)
        return 2
    try:
        state = load_state(state_p)
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2
    rows = look(pos[0], state, depth, first, mx)
    print(render(rows, pos[0], "--verbose" in flags))
    if "--mark" in flags:
        mark(state_p, state, rows)
        print(f"# marked {sum(bool(r['head']) for r in rows)} repo head(s) in {state_p}")
    else:
        print(f"# state not updated (pass --mark to remember these heads in {state_p})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
