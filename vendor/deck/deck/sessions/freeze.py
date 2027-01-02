"""Main stays still while a session resolves merge conflicts against it.

A freeze is a claim (deck/sessions/claims.py) under refs/deck/freeze/<branch>/<epoch> on the shared remote: git refuses a
second push of the same epoch, so exactly one session wins it. Its text is "<sid> <time> <main tip when taken>".

    taken    by the hooks, after a session's git merge/pull/rebase stops with unmerged files against main (or with
             main checked out); or by hand: deck freeze hold
    holds    the holder's tools renew it every TTL/3 (a heartbeat); while it holds, every other session's
             git push to main, gh pr merge, gh api .../pulls/N/merge (or auto_merge, merges, git/refs/heads/main)
             and GitHub MCP merges or commits to main are refused before they run
    ends     when main's tip is no longer the one it was taken at (the resolution landed), when the holder (or Max,
             --force) releases it, or when no heartbeat came for TTL seconds (config freeze_ttl, default 3600)

Max's own terminal: `deck freeze guard [REPO]` adds a git pre-push hook to that repo, so a plain `git push` to a frozen
branch is refused there too (`git push --no-verify` overrides it; `deck freeze guard --off` removes it). The website
is outside Deck's reach: a merge there moves main, and the freeze simply ends.

A one-shot read (one ls-remote) happens only when a command would move main, so other tools pay a regex. When git
or the network fails, work passes, as with the slot fence. Config: freeze (on), freeze_branches, freeze_remote.
"""
import os
import re
import shlex
import sys
import time

from deck.sessions import claims
from deck.base import store

ROOT = "refs/deck/freeze/"
BRANCHES = ("main", "master")
TTL = 3600
MAYBE = re.compile(r"\b(?:git|gh)\b[^\n]*\b(?:push|merge|api)\b")  # the only commands worth parsing
BEFORE = {"sudo", "command", "exec", "time", "nohup", "env", "if", "then", "elif", "else", "while", "until", "do", "!", "{",
          "(", ")", "try", "timeout"}  # words before a command that is still run; the ( ) is a condition's in PowerShell
GIT_GLOBAL_ARG = {"-C", "-c", "--git-dir", "--work-tree", "--namespace"}
PUSH_ARG = {"-o", "--push-option", "--repo", "--receive-pack", "--exec"}
GH_API = re.compile(r"repos/([\w.-]+)/([\w.-]+)/(?:pulls/\d+/(?:merge|ccr/auto_merge)|merges|git/refs/heads/([\w./-]+))")
MCP_MERGE = ("merge_pull_request",)
MCP_COMMIT = ("push_files", "create_or_update_file", "delete_file")


def branches() -> tuple:
    return tuple(store.config().get("freeze_branches") or BRANCHES)


def ttl() -> float:
    return float(store.config().get("freeze_ttl") or TTL)


def remote_of() -> str:
    return str(store.config().get("freeze_remote") or "origin")


def on() -> bool:
    return store.config().get("freeze", True) is not False


def _top(cwd: str) -> str:
    r = claims._git(cwd, "rev-parse", "--show-toplevel") if cwd and os.path.isdir(cwd) else None
    return os.path.normpath(r.stdout.strip()) if r is not None and not r.returncode else ""


def _reader(cwd: str) -> str:
    """A git repo to read claims in: the work tree, or a scratch repo in DECK_HOME for a remote given by URL."""
    if _top(cwd):
        return cwd
    d = store.path("freeze.git")
    if not os.path.isdir(d):
        claims._git("", "init", "-q", "--bare", d)
    return d


def read(cwd: str, remote: str, names: tuple) -> dict:
    """{branch: freeze} for each branch, in one ls-remote. A freeze: epoch, sid, at, base (main's tip when taken),
    tip (main's tip now), free, why (released | landed | lapsed | '' while it holds)."""
    cwd = _reader(cwd)
    r = claims._git(cwd, "ls-remote", remote, *[f"{ROOT}{b}/*" for b in names], *[f"refs/heads/{b}" for b in names])
    if r.returncode:
        raise RuntimeError(r.stderr.strip()[:300] or "git ls-remote failed")
    claims_, tips = {b: [] for b in names}, {}
    for ln in r.stdout.splitlines():
        sha, _, ref = ln.partition("\t")
        if ref.startswith("refs/heads/"):
            tips[ref[11:]] = sha
        for b in names:
            if ref.startswith(f"{ROOT}{b}/") and ref[len(ROOT) + len(b) + 1:].isdigit():
                claims_[b].append((int(ref[len(ROOT) + len(b) + 1:]), sha))
    out, now = {}, time.time()
    for b in names:
        tip = tips.get(b, "")
        if not claims_[b]:
            out[b] = {"epoch": 0, "sid": "", "at": 0.0, "base": "", "tip": tip, "free": True, "why": "released"}
            continue
        epoch, sha = max(claims_[b])
        sid, at, base = (claims.message(cwd, remote, f"{ROOT}{b}/{epoch}", sha).split() + ["", "", ""])[:3]
        at_ = float(at) if re.fullmatch(r"\d+(?:\.\d+)?", at) else 0.0
        why = ("released" if sid in ("", "free") else "landed" if base and tip != base
               else "lapsed" if now - at_ > ttl() else "")
        out[b] = {"epoch": epoch, "sid": "" if sid == "free" else sid, "at": at_, "base": base, "tip": tip,
                  "free": bool(why), "why": why}
    return out


def who(cwd: str, branch: str = "main", remote: str = "origin") -> dict:
    return read(cwd, remote, (branch,))[branch]


def _mine(sid: str, top: str = "", branch: str = "", remote: str = "", keep: bool | None = None) -> list:
    """This machine's record of the freezes each session holds: [top, branch, remote, renewed at]."""
    p = store.path("freezes.json")
    rec = store._read_json(p, {})
    if keep is None:
        return rec.get(sid, [])
    rows = [x for x in rec.get(sid, []) if x[:3] != [top, branch, remote]] + ([[top, branch, remote, time.time()]] if keep else [])
    if rows:
        rec[sid] = rows
    else:
        rec.pop(sid, None)
    if rec:
        store._write_json(p, rec)
    elif os.path.exists(p):  # no file, no read: the hot post-tool path checks only that it exists
        os.remove(p)
    return rows


def hold(sid: str, cwd: str, branch: str = "main", remote: str = "origin", tries: int = 3) -> dict:
    """Take the freeze, or renew it when this session holds it and a third of the TTL has passed."""
    top = _top(cwd) or cwd
    for _ in range(tries):
        cur = who(top, branch, remote)
        mine = cur["sid"] == sid and not cur["free"]
        if not cur["free"] and not mine:
            return {"won": False, **cur}
        if mine and time.time() - cur["at"] < ttl() / 3:
            return {"won": True, **cur}
        base, t = (cur["base"] if mine else cur["tip"]), time.time()
        if claims._push(top, remote, cur["epoch"] + 1, f"{sid} {t:.3f} {base}".strip(), f"{ROOT}{branch}/"):
            _mine(sid, top, branch, remote, True)
            return {"won": True, "epoch": cur["epoch"] + 1, "sid": sid, "at": float(f"{t:.3f}"), "base": base,
                    "tip": cur["tip"], "free": False, "why": ""}
    return {"won": False, **who(top, branch, remote)}


def release(sid: str, cwd: str, branch: str = "main", remote: str = "origin", force: bool = False) -> dict:
    top = _top(cwd) or cwd
    cur = who(top, branch, remote)
    if cur["sid"] and cur["sid"] != sid and not force and not cur["free"]:
        return {"released": False, **cur}
    _mine(sid, top, branch, remote, False)
    if not cur["sid"]:  # already free: nothing to push
        return {"released": True, **cur}
    ok = claims._push(top, remote, cur["epoch"] + 1, f"free {time.time():.0f}", f"{ROOT}{branch}/")
    return {**cur, "released": ok, "epoch": cur["epoch"] + 1 if ok else cur["epoch"], "sid": "" if ok else cur["sid"],
            "free": ok or cur["free"], "why": "released" if ok else cur["why"]}


def conflict(cwd: str, remote: str = "origin") -> str:
    """The main branch this work tree is resolving conflicts against ('' when none): a merge or rebase stopped
    with unmerged files, whose other side is in the remote's main, or with main itself checked out."""
    r = claims._git(cwd, "rev-parse", "--absolute-git-dir") if cwd and os.path.isdir(cwd) else None
    gd = r.stdout.strip() if r is not None and not r.returncode else ""
    if not gd:
        return ""
    rb = next((os.path.join(gd, d) for d in ("rebase-merge", "rebase-apply") if os.path.isdir(os.path.join(gd, d))), "")
    if os.path.exists(os.path.join(gd, "MERGE_HEAD")):
        theirs = "MERGE_HEAD"
        ours = claims._git(cwd, "symbolic-ref", "-q", "--short", "HEAD").stdout.strip()
    elif rb:
        theirs = _first(os.path.join(rb, "onto"))
        ours = _first(os.path.join(rb, "head-name")).removeprefix("refs/heads/")
    else:
        return ""
    if not theirs or not claims._git(cwd, "diff", "--name-only", "--diff-filter=U").stdout.strip():
        return ""
    for b in branches():
        if ours == b or not claims._git(cwd, "merge-base", "--is-ancestor", theirs, f"refs/remotes/{remote}/{b}").returncode:
            return b
    return ""


def _first(p: str) -> str:
    try:
        with open(p, encoding="utf-8") as f:
            return f.readline().strip()
    except OSError:
        return ""


def _whole_lines(cmd: str, ps: bool) -> str:
    """The command with each line that goes on in the next (a \\ at its end, a ` in PowerShell) made one."""
    return re.sub(r"`\r?\n", " ", cmd) if ps else re.sub(r"\\\r?\n", "", cmd)


def _segments(cmd: str, cwd: str, ps: bool = False):
    """(words, folder it runs in) for each simple command, as the shell cuts them (askfirst), following cd."""
    from deck.fix import askfirst
    for seg, here in askfirst._commands(_whole_lines(cmd, ps), ps, words=True)[0]:
        if os.name == "nt":  # a backslash is a path separator here (cd C:\x\y), not an escape
            seg = re.sub(r"\\(?![\"'])", r"\\\\", seg)
        try:
            words = shlex.split(seg)
        except ValueError:
            words = seg.split()
        n = 0
        while n < len(words) and (words[n] in BEFORE or re.match(r"\w+=" if not n else r"\w+=|-|\d", words[n])):
            n += 1
        words = words[n:-1 if words[-1:] == ["}"] else None]
        if words:
            yield words, os.path.normpath(os.path.join(cwd, os.path.expanduser(here)))


def _git_args(words: list, cwd: str) -> tuple:
    """git's own options off the front: (subcommand words, folder)."""
    i = 1
    while i < len(words) and words[i].startswith("-"):
        if words[i] == "-C" and i + 1 < len(words):
            cwd = os.path.normpath(os.path.join(cwd, os.path.expanduser(words[i + 1])))
        i += 2 if words[i] in GIT_GLOBAL_ARG else 1
    return words[i:], cwd


def _branch(cwd: str) -> str:
    return claims._git(cwd, "symbolic-ref", "-q", "--short", "HEAD").stdout.strip() if os.path.isdir(cwd) else ""


def _repo_remote(cwd: str, owner: str, repo: str) -> str:
    """The work tree's own remote when it is that GitHub repo, else the repo's URL."""
    url = claims._git(cwd, "remote", "get-url", remote_of()).stdout.strip() if os.path.isdir(cwd) else ""
    if re.search(rf"github\.com[:/]{re.escape(owner)}/{re.escape(repo)}(?:\.git)?/?$", url, re.I):
        return remote_of()
    return f"https://github.com/{owner}/{repo}.git"


def moves(tool: str, inp: dict, cwd: str) -> list:
    """[(folder, remote, branches)] for each way this call would move a main branch on a remote. [] for most calls."""
    out = []
    if tool.startswith("mcp__") and isinstance(inp, dict):
        names = branches()
        owner, repo = str(inp.get("owner") or ""), str(inp.get("repo") or "")
        if owner and repo and (tool.endswith(MCP_MERGE) or (tool.endswith(MCP_COMMIT) and inp.get("branch") in names)):
            out.append((cwd, _repo_remote(cwd, owner, repo), names if tool.endswith(MCP_MERGE) else (inp["branch"],)))
        return out
    cmd = inp.get("command", "") if tool in ("Bash", "PowerShell") and isinstance(inp, dict) else ""
    ps = tool == "PowerShell"
    if not cmd or not MAYBE.search(_whole_lines(cmd, ps)):
        return out
    names = branches()
    for words, here in _segments(cmd, cwd, ps):
        if words[0] == "git":
            sub, here = _git_args(words, here)
            if sub[:1] != ["push"]:
                continue
            flags, pos, i = set(), [], 1
            while i < len(sub):
                w = sub[i]
                if w in PUSH_ARG or re.fullmatch(r"\d*>>?|&>>?|\d*<", w):
                    i += 1
                elif re.match(r"\d*[<>]|&>", w):  # 2>&1: where the output goes is no word of the push
                    pass
                elif w.startswith("-"):
                    flags.add(w.split("=")[0])
                else:
                    pos.append(w)
                i += 1
            remote, specs = (pos[0] if pos else remote_of()), pos[1:]
            if flags & {"--all", "--mirror", "--branches"}:
                hit = names
            else:
                dst = [s.lstrip("+").split(":")[-1] for s in specs] or ["HEAD"]
                dst = [_branch(here) if d == "HEAD" else d.removeprefix("refs/heads/") for d in dst]
                hit = tuple(b for b in names if b in dst)
            if hit:
                out.append((here, remote, hit))
        elif words[0] == "gh":
            repo_flag = next((words[i + 1] for i, w in enumerate(words[:-1]) if w in ("-R", "--repo")), "")
            if words[1:3] == ["pr", "merge"]:
                o, _, r = repo_flag.partition("/")
                out.append((here, _repo_remote(here, o, r) if r else remote_of(), names))
            elif words[1:2] == ["api"]:
                m = next((GH_API.search(w) for w in words[2:] if GH_API.search(w)), None)
                method = next((words[i + 1].upper() for i, w in enumerate(words[:-1]) if w in ("-X", "--method")), "")
                method = method or ("POST" if any(w in ("-f", "-F", "--field", "--raw-field", "--input") for w in words) else "GET")
                if m and method != "GET" and (not m.group(3) or m.group(3) in names):
                    out.append((here, _repo_remote(here, m.group(1), m.group(2)), (m.group(3),) if m.group(3) else names))
    return out


def gate(sid: str, tool: str, inp: dict, cwd: str) -> str:
    """'' when this call may move main, else why not: another session holds a freeze on it."""
    found = moves(tool, inp, cwd)
    if not found or not on():  # moves first: an ordinary tool pays a regex, not a config read
        return ""
    for here, remote, names in found:
        try:
            got = read(here, remote, names)
        except Exception:  # noqa: BLE001 expected: no remote, no network: nothing known, work passes
            continue
        for b, f in got.items():
            if not f["free"] and f["sid"] != sid:
                since = time.strftime("%H:%M UTC", time.gmtime(f["at"]))
                return (f"deck: {b} on {remote} is frozen: session {f['sid'][:8]} is resolving merge conflicts "
                        f"against it (since {since}, epoch {f['epoch']}). Nothing may merge or push to {b} until "
                        f"that resolution lands or is released. Wait (deck freeze who), or the user: deck freeze release --force.")
    return ""


GIT_MERGING = re.compile(r"\bgit\b[^\n]*\b(?:merge|pull|rebase)\b")


def after(sid: str, tool: str, inp: dict, cwd: str) -> str:
    """After a tool: freeze main when this session just stopped in conflicts against it; release when this
    session's move landed on main; renew a held freeze. A line for the session, or ''."""
    if not on() or not sid:
        return ""
    said, remote = [], remote_of()
    cmd = inp.get("command", "") if tool in ("Bash", "PowerShell") and isinstance(inp, dict) else ""
    ps = tool == "PowerShell"
    if cmd and GIT_MERGING.search(_whole_lines(cmd, ps)):
        for words, here in _segments(cmd, cwd, ps):
            sub, here = _git_args(words, here) if words[0] == "git" else ([], here)
            if sub[:1] not in (["merge"], ["pull"], ["rebase"]):
                continue
            b = conflict(here, remote)
            if not b:
                continue
            got = hold(sid, here, b, remote)
            said.append(f"deck: {b} on {remote} is frozen for you (epoch {got['epoch']}) while you resolve these "
                        f"conflicts; other sessions cannot merge or push to {b} until your resolution lands on it or "
                        f"you run `deck freeze release`." if got["won"] else
                        f"deck: {b} is already frozen by session {got['sid'][:8]}, resolving its own conflicts; once "
                        f"its resolution lands, {b} moves and yours must take it in again.")
            break
    rows = _mine(sid)
    if rows:
        moved = {(os.path.normpath(_top(h) or h), b) for h, _, bs in moves(tool, inp, cwd) for b in bs}
        for top, b, rem, renewed in rows:
            if (top, b) in moved:
                cur = who(top, b, rem)
                if cur["why"] == "landed" or cur["free"]:
                    release(sid, top, b, rem)
                    said.append(f"deck: your move landed on {b}; the freeze is released.")
            elif time.time() - renewed > ttl() / 3:  # the heartbeat: renew only a freeze that still holds
                cur = who(top, b, rem)
                if cur["sid"] == sid and not cur["free"]:
                    hold(sid, top, b, rem)
                else:
                    _mine(sid, top, b, rem, False)
    return " ".join(said)


GUARD_MARK = "# deck freeze guard"


def _hook_path(repo: str) -> str:
    r = claims._git(repo, "rev-parse", "--git-path", "hooks/pre-push")
    p = r.stdout.strip() if r is not None and not r.returncode else ""
    return os.path.join(repo, p) if p and not os.path.isabs(p) else p


def guard(repo: str, on_: bool = True) -> str:
    """Add (or remove) the pre-push hook that refuses a push to a frozen branch from any terminal in this repo."""
    top = _top(repo)
    if not top:
        return f"refused: {repo} is not a git repo"
    hp = _hook_path(top)
    old = ""
    if os.path.exists(hp):
        with open(hp, encoding="utf-8", errors="replace") as f:
            old = f.read()
    if not on_:
        if GUARD_MARK not in old:
            return "no deck guard in " + hp
        os.remove(hp)
        return "deck guard removed from " + hp
    if old and GUARD_MARK not in old:
        return f"refused: {hp} is another pre-push hook; deck does not overwrite it"
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).replace("\\", "/")  # C:\Users in a literal is a \U escape
    py = sys.executable.replace("\\", "/")
    os.makedirs(os.path.dirname(hp), exist_ok=True)
    with open(hp, "w", encoding="utf-8", newline="\n") as f:
        f.write(f"#!/bin/sh\n{GUARD_MARK}: a push to a branch a session froze is refused (git push --no-verify "
                f"overrides)\nexec \"{py}\" -P -B -c \"import sys; sys.path.insert(0, {root!r}); from deck.sessions import freeze; "
                f"sys.exit(freeze.pre_push(sys.argv[1], sys.stdin.read()))\" \"$1\"\n")
    os.chmod(hp, 0o755)
    return f"deck guard in {hp}: a push from any terminal to a frozen {'/'.join(branches())} is refused"


def pre_push(remote: str, refs: str, cwd: str = "") -> int:
    """git's pre-push: 1 (refuse) when a pushed ref is a frozen branch; 0 otherwise, and on any failure."""
    if not on():
        return 0
    try:
        names = tuple(b for b in branches()
                      if any(ln.split()[2:3] == [f"refs/heads/{b}"] for ln in refs.splitlines() if ln.strip()))
        if not names:
            return 0
        for b, f in read(cwd or os.getcwd(), remote, names).items():
            if not f["free"]:
                sys.stderr.write(f"deck: {b} on {remote} is frozen: session {f['sid'][:8]} is resolving merge "
                                 f"conflicts against it. Wait (deck freeze who), release it (deck freeze release "
                                 f"--force), or push anyway with git push --no-verify.\n")
                return 1
    except Exception as e:  # noqa: BLE001 no network or no deck state: the push goes ahead
        sys.stderr.write(f"deck guard: could not read the freeze ({e}); pushing\n")
    return 0
