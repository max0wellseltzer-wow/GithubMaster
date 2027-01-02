"""unsaved.push: at every Stop, push all work that exists only on this machine to hidden refs, and name what could not be.

    Stop hook:        python -S -B .claude/hooks/unsaved_push.py --stop     (unsaved.push)
    Stop hook:        python -S -B .claude/hooks/unsaved_push.py --ask      (unsaved.push+ask, beside --stop)
    SessionEnd hook:  python -S -B .claude/hooks/unsaved_push.py --end
    python unsaved_push.py --say [folder]      what the hook would push and say, pushing nothing
    python unsaved_push.py --selftest

Which work. The repo the session works in, every git repo directly beside it (its parent folder's children, so a
cloud session's other clones count), every submodule of those, and every worktree of each. In each: files not
committed (untracked included, ignored left out, those left uncommitted on purpose with `sweep_hookfiles.py keep`
included: git status hides them, so nothing else would save them), commits on any local branch or detached worktree HEAD that no
remote-tracking ref reaches, stashes, and savepoints (refs/savepoints/, the savepoint kit's). "Pushed" means
reachable from a remote-tracking ref as this checkout last saw it: no fetch.

Stop. Each worktree's files are written as a commit through an index of its own (the savepoint kit's way): the
real index, HEAD, the branches and the stash are never touched. That commit, every unpushed branch tip, stash and
savepoint are pushed in one `git push --force` per repo to refs/backup/<session>/... on its remote (origin when
there is one). Those refs are not branches: no PR, no branch list, and a real branch is never written. A file
that looks like a secret (.env, *.pem, *.key, id_rsa, credentials, ... or text that looks like a token or a
private key) is left out of the snapshot and named; a branch, stash or savepoint whose changed files have such a
name is not pushed and is named. So is any of them whose unpushed commits carry a personal email address (gmail.com
and other webmail, PERSONAL): a push would publish it; the address is never printed. The pushes run the repo's own
pre-push hook (no --no-verify). Then ONE line, shown to the owner and never to the model (systemMessage), names
only what is still not saved: a repo whose push was refused or that has no remote, the secrets left out, files in
the scan folder outside any repo changed since the session began, and every branch with an upstream that has
fallen behind its remote's default branch (the 2026-11-28 "integrating-aligning" words). Silent when all is saved.
The same set is pushed and said once per session: a changed set is pushed and said again; a refused push is never
retried for the same set (a 403 is a policy, not a fault). A refusal that is about some of the refs (the repo's own
pre-push check, a server's rule for one branch) is halved until the refs that pass are saved and the one that spoils
the push is named alone.

--ask (unsaved.push+ask, a second Stop line beside --stop). It does the same survey and push with a state file of
its own (Claude Code runs a turn's Stop hooks side by side), says nothing, and when work is still only here sends the
session back once to commit it and push it to its own branch. Once per session per set, and never on a turn already
sent back (stop_hook_active).

SessionEnd. Silent. The same push; then, only where the backup push was refused (a cloud session's git proxy
answers 403 for any ref but the session's own branch), the last resort: in each repo whose current branch is
claude/*, the snapshot commit (secrets left out) is pushed to that same branch as a fast-forward. The local branch
and index are not moved; no other branch is ever pushed.

Exit 0 on every path. Standard library only (it runs as `python -S`). No model call, no tokens: a few git commands
per repo and worktree at each Stop, a push only when the set changed. Not measured on a large tree.
"""

from __future__ import annotations

import calendar
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATES, SHOWN, MAX_REPOS, READ = {False: "ghm-unsaved.json", True: "ghm-unsaved-ask.json"}, 3, 40, 256 * 1024
WHO = {"GIT_AUTHOR_NAME": "unsaved", "GIT_AUTHOR_EMAIL": "unsaved@localhost",
       "GIT_COMMITTER_NAME": "unsaved", "GIT_COMMITTER_EMAIL": "unsaved@localhost",
       # one date for every snapshot: the same files on the same parent are the same commit, so an unchanged set has an
       # unchanged digest and is not pushed again. With the clock's date every Stop made a new commit and pushed (~2 s)
       "GIT_AUTHOR_DATE": "2000-01-01T00:00:00+0000", "GIT_COMMITTER_DATE": "2000-01-01T00:00:00+0000"}
SECRET_NAME = re.compile(r"(^|/)(\.env(\.[^/]*)?|[^/]*\.(pem|key|p12|pfx|jks|keystore)|id_(rsa|dsa|ecdsa|ed25519)"
                         r"|credentials(\.[^/]*)?|\.netrc|\.npmrc|\.pypirc|secrets?\.(json|ya?ml|toml|txt|env))$", re.I)
HARMLESS = re.compile(r"\.(example|sample|template|dist)$", re.I)
# A personal address on a commit is published by a push (2026-11-30: GithubMaster's history was rewritten to take one
# out). Work whose unpushed commits carry one is left here and named; the address itself is never shown.
# Matched on the domain's first label (gmail.com, yahoo.co.uk, outlook.fr) or the whole domain (me.com, pm.me).
PERSONAL = {"gmail", "googlemail", "yahoo", "ymail", "hotmail", "outlook", "live", "msn", "icloud", "aol", "gmx",
            "proton", "protonmail", "fastmail", "zoho", "yandex", "me.com", "mac.com", "pm.me"}
SECRET_TEXT = re.compile(rb"(ghp|gho|ghs|ghu)_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|sk-[A-Za-z0-9_-]{32,}"
                         rb"|AKIA[0-9A-Z]{16}|xox[abprs]-[A-Za-z0-9-]{20,}|-----BEGIN [A-Z ]{0,20}PRIVATE KEY-----")


def git(top, *args: str, index: Path | None = None) -> tuple[int, str]:
    """(exit code, stdout) of git in `top`, every GIT_* variable dropped (hookkit's reason); 1 on any failure."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update({**WHO, "GIT_TERMINAL_PROMPT": "0", **({"GIT_INDEX_FILE": str(index)} if index else {})})
    try:
        done = subprocess.run(["git", *args], cwd=str(top), capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=90, env=env)
    except (OSError, subprocess.SubprocessError):
        return 1, ""
    return done.returncode, (done.stdout if done.returncode == 0 else done.stderr).strip()


def out(top, *args: str, index: Path | None = None) -> str:
    code, text = git(top, *args, index=index)
    return text if code == 0 else ""


def each(fn, items: list) -> list:
    """fn over items side by side, results in items' order. A git call is mostly waiting on a process (~30 ms); one
    after another over 21 worktrees and 25 branches, this Stop hook took 7-19 s on such a machine (2026-12-23)."""
    if len(items) < 2:
        return [fn(i) for i in items]
    with ThreadPoolExecutor(max_workers=min(8, len(items))) as pool:
        return list(pool.map(fn, items))


def secret_name(path: str) -> bool:
    return bool(SECRET_NAME.search(path)) and not HARMLESS.search(path)


def secret_file(file: Path) -> bool:
    try:
        with open(file, "rb") as handle:
            tail = b""
            while part := handle.read(READ):                # the whole file, READ bytes at a time, with a seam kept
                if SECRET_TEXT.search(tail + part):
                    return True
                tail = part[-256:]
    except OSError:
        pass
    return False


def secret_files(tree: Path, paths: list[str], index: Path) -> set[str]:
    """The paths whose text looks like a token or a private key, by one `git grep` over the snapshot's index per 500
    paths: Python reading each file was ~3 ms a file, 2.7 s at 742 uncommitted files (2026-12-23). A grep that fails
    (exit 2) falls back to secret_file for its paths."""
    pattern = SECRET_TEXT.pattern.decode()
    found: set[str] = set()
    for start in range(0, len(paths), 500):
        part = paths[start:start + 500]
        code, text = git(tree, "--literal-pathspecs", "grep", "--cached", "--text", "-l", "-z", "-E", "-e", pattern, "--",
                         *part, index=index)
        if code == 0:
            found.update(name for name in text.split("\0") if name)
        elif code != 1:
            found.update(p for p in part if secret_file(tree / p))
    return found


# ---- what is only here ----


def leaked(repo: Path, *span: str) -> list[str]:
    """The files in which a commit of `span` adds or removes a token or a private key: a name says nothing of the text,
    and a key committed in notes.txt went to the remote under refs/backup."""
    # a stash is a merge commit, whose changes log shows only when told to
    text = out(repo, "log", "--diff-merges=first-parent", "--format=", "--name-only", "-G", SECRET_TEXT.pattern.decode(), *span)
    return sorted({n for n in text.splitlines() if n})


def named_or_holding(repo: Path, sha: str, base: str = "") -> list[str]:
    """The files of a commit that a push must not carry: by name, or by what a commit on the way wrote in them."""
    found = [n for n in changed_names(repo, sha, base) if secret_name(n)]
    span = (f"{base}..{sha}",) if base else (sha, "--not", "--remotes")
    return found + [n for n in leaked(repo, *span) if n not in found]

def repos(start: Path) -> tuple[list[Path], Path]:
    """(one checkout per repo, the scan folder): the start's repo, the repos beside it, their submodules."""
    top = out(start, "rev-parse", "--show-toplevel")
    scan = Path(top).parent if top else start
    found = [Path(top)] if top else []
    try:
        found += [child for child in sorted(scan.iterdir()) if child.is_dir() and (child / ".git").exists()]
    except OSError:
        pass
    for checkout in list(found):
        found += [checkout / row.split()[1] for row in out(checkout, "submodule", "status", "--recursive").splitlines()
                  if len(row.split()) > 1 and not row.startswith("-")]
    seen, kept = set(), []
    for checkout in found:
        common = out(checkout, "rev-parse", "--path-format=absolute", "--git-common-dir")
        if common and common not in seen:
            seen.add(common)
            kept.append(checkout)
    return kept[:MAX_REPOS], scan


def worktrees(repo: Path) -> list[dict]:
    rows, row = [], {}
    for line in out(repo, "worktree", "list", "--porcelain").splitlines() + [""]:
        if not line:
            if row.get("worktree") and Path(row["worktree"]).is_dir() and "bare" not in row:
                rows.append(row)
            row = {}
        else:
            key, _, value = line.partition(" ")
            row[key] = value or True
    return rows


def kept_unsaved(tree: Path, keeping: list[str]) -> list[str]:
    """The files `keep` hides from git status (hookkit.kept) that differ from what is committed: a new one it lists in
    .git/info/exclude, a tracked one it marks skip-worktree."""
    if not keeping:
        return []
    ask = lambda *args: [x for x in out(tree, "--literal-pathspecs", "ls-files", "-z", *args, "--", *keeping).split("\0") if x]  # noqa: E731
    new = ask("--others", "--exclude-per-directory=.gitignore")
    known = {row.partition("\t")[2]: row.split()[1] for row in ask("-s") if (tree / row.partition("\t")[2]).is_file()}
    now = out(tree, "hash-object", "--", *known).split() if known else []
    return new + [path for (path, sha), is_now in zip(known.items(), now) if sha != is_now]


def dirty(tree: Path, keeping: list[str] = ()) -> list[str]:
    parts, paths = out(tree, "status", "--porcelain", "-z", "-uall").split("\0"), []
    skip = False
    for part in parts:
        if skip or len(part) < 4:
            skip = False
            continue
        paths.append(part[3:])
        skip = part[0] in "RC"
    return paths + [p for p in kept_unsaved(tree, list(keeping)) if p not in paths]


def changed_names(repo: Path, sha: str, base: str = "") -> list[str]:
    """The files a commit (and what leads to it, not on a remote) changes; a stash's untracked files too."""
    if base:
        names = out(repo, "diff", "--name-only", base, sha).splitlines()
    else:
        names = out(repo, "log", "--format=", "--name-only", sha, "--not", "--remotes").splitlines()
    if out(repo, "rev-parse", "-q", "--verify", f"{sha}^3"):
        names += out(repo, "ls-tree", "-r", "--name-only", f"{sha}^3").splitlines()
    return [n for n in names if n]


def personal(repo: Path, sha: str, remote: str = "origin") -> bool:
    """True when a commit that a push of `sha` to `remote` would send (one none of that remote's tracking refs
    reaches) has a personal address as its author or committer."""
    span = ["--not", f"--remotes={remote}"] if remote else []
    mails = out(repo, "log", "--format=%ae%n%ce", sha, *span).lower().split()
    return any(d in PERSONAL or d.split(".")[0] in PERSONAL for d in (m.rpartition("@")[2] for m in mails))


def snapshot(tree: Path, paths: list[str], keeping: list[str] = ()) -> tuple[str, list[str]]:
    """(a commit of the worktree's files with secrets left out, or "", the secrets left out)."""
    kept = [p for p in paths if any(p == k.rstrip("/") or p.startswith(k.rstrip("/") + "/") for k in keeping)]
    folder = out(tree, "rev-parse", "--absolute-git-dir")
    if not folder:
        return "", []
    side = Path(folder) / "ghm-unsaved.index"
    git(tree, "add", "-A", index=side)
    # a file committed although .gitignore covers it is tracked, and add -A into an index of its own passes it by: the copy said
    # 39 files of GithubMaster were deleted, and an edit to one was not in it (2026-12-31)
    kept += [p for p in out(tree, "ls-files", "-z", "-ci", "--exclude-standard").split("\0") if p and p not in kept and os.path.lexists(tree / p)]
    for start in range(0, len(kept), 500):               # `keep` lists these in .git/info/exclude, which add -A obeys
        git(tree, "--literal-pathspecs", "add", "-f", "--", *kept[start:start + 500], index=side)
    by_text = secret_files(tree, paths, side)
    secrets = [p for p in paths if secret_name(p) or p in by_text]
    head = out(tree, "rev-parse", "-q", "--verify", "HEAD")
    if secrets and head:
        git(tree, "reset", "-q", "HEAD", "--", *secrets, index=side)
    elif secrets:
        git(tree, "rm", "-q", "--cached", "--ignore-unmatch", "--", *secrets, index=side)
    made = out(tree, "write-tree", index=side)
    if not made or (head and made == out(tree, "rev-parse", f"{head}^{{tree}}")):
        return "", secrets
    commit = out(tree, "commit-tree", made, *(["-p", head] if head else []), "-m", f"unsaved: {tree.name}")
    return commit, secrets


def remote_default_branch(repo: Path, remote: str) -> str:
    named = out(repo, "rev-parse", "--abbrev-ref", f"{remote}/HEAD")
    return named if named and named != f"{remote}/HEAD" else next(
        (f"{remote}/{b}" for b in ("main", "master") if out(repo, "rev-parse", "-q", "--verify", f"{remote}/{b}")), "")


def survey(repo: Path, session: str, push: bool) -> dict:
    """Everything in one repo that is only here, its backup refspecs, and (with push) the push's outcome."""
    remotes = out(repo, "remote").split()
    remote = "origin" if "origin" in remotes else (remotes[0] if remotes else "")
    unpushed = ["--not", "--remotes"] if remote else []
    found = {"repo": repo.name, "remote": remote, "what": [], "secrets": [], "personal": [], "behind": [], "specs": [],
             "tips": []}

    keeping = kit.kept(repo)                             # one list for the clone, its worktrees included

    def look(row: dict) -> tuple:
        tree = Path(row["worktree"])
        paths = dirty(tree, keeping)
        made = snapshot(tree, paths, keeping) if paths else ("", [])
        count = int(out(repo, "rev-list", "--count", row["HEAD"], *unpushed) or 0) \
            if row.get("detached") and row.get("HEAD") else 0
        mine = [bool(sha) and personal(repo, sha, remote) for sha in (made[0], count and row["HEAD"])]
        return row, tree, paths, made, count, mine
    for row, tree, paths, (commit, secrets), count, (files_mine, head_mine) in each(look, worktrees(repo)):
        if paths:
            found["secrets"] += [f"{tree.name}/{p}" if tree != repo else p for p in secrets]
            if files_mine:
                found["personal"].append(f"files in {tree.name}")
            elif commit:
                name = row.get("branch", "detached").replace("refs/heads/", "") if isinstance(row.get("branch"), str) else "detached"
                found["specs"].append(f"{commit}:refs/backup/{session}/files/{tree.name}")
                found["what"].append(f"{len(paths) - len(secrets)} file{'s' * (len(paths) - len(secrets) != 1)} uncommitted in {tree.name}")
                found["tips"].append((name, commit, str(tree)))
        if row.get("detached") and row.get("HEAD"):
            if head_mine:
                found["personal"].append(f"detached {tree.name}")
            elif count and (held := leaked(repo, row["HEAD"], *unpushed)):
                found["secrets"].append(f"detached {tree.name} ({', '.join(held[:SHOWN])})")
            elif count:
                found["specs"].append(f"{row['HEAD']}:refs/backup/{session}/detached/{tree.name}")
                found["what"].append(f"detached {tree.name} {count} commit{'s' * (count != 1)}")
    base = remote_default_branch(repo, remote) if remote else ""
    # one walk finds every commit on a local branch that no remote reaches: a branch whose tip is not one needs no count
    only_here = set(out(repo, "rev-list", "--branches", *unpushed).split()) if remote else None

    def weigh(line: str) -> tuple:
        branch, sha, upstream = (line.split("\t") + ["", ""])[:3]
        count = int(out(repo, "rev-list", "--count", sha, *unpushed) or 0) if only_here is None or sha in only_here else 0
        secret = named_or_holding(repo, sha) if count else []
        behind = int(out(repo, "rev-list", "--count", f"{sha}..{base}") or 0) if upstream and base and upstream != base else 0
        return branch, sha, count, secret, behind, bool(count) and personal(repo, sha, remote)
    refs = out(repo, "for-each-ref", "refs/heads", "--format=%(refname:short)\t%(objectname)\t%(upstream:short)").splitlines()
    for branch, sha, count, secret, behind, mine in each(weigh, refs):
        if count:
            if secret:
                found["secrets"].append(f"branch {branch} ({', '.join(secret[:SHOWN])})")
            elif mine:
                found["personal"].append(f"branch {branch}")
            else:
                found["specs"].append(f"{sha}:refs/backup/{session}/heads/{branch}")
                found["what"].append(f"branch {branch} {count} commit{'s' * (count != 1)}")
        if behind:
                found["behind"].append(f"{branch} is {behind} behind {base}")
    stashes = out(repo, "stash", "list", "--format=%H").split()
    for n, sha in enumerate(stashes):
        secret = named_or_holding(repo, sha, f"{sha}^1")
        if secret:
            found["secrets"].append(f"stash@{{{n}}} ({', '.join(secret[:SHOWN])})")
        elif personal(repo, sha, remote):
            found["personal"].append(f"stash@{{{n}}}")
        else:
            found["specs"].append(f"{sha}:refs/backup/{session}/stash/{n}")
    if stashes:
        found["what"].append(f"{len(stashes)} stash{'es' * (len(stashes) != 1)}")
    points = out(repo, "for-each-ref", "refs/savepoints", "--format=%(refname:lstrip=2)\t%(objectname)").splitlines()
    head = out(repo, "rev-parse", "-q", "--verify", "HEAD")
    for line in points:
        name, sha = line.split("\t")
        secret = named_or_holding(repo, sha, head) if head else []
        if not secret and personal(repo, sha, remote):
            found["personal"].append(f"savepoint {name}")
        elif not secret:
            found["specs"].append(f"{sha}:refs/backup/{session}/savepoints/{name}")
    if points:
        found["what"].append(f"{len(points)} savepoint{'s' * (len(points) != 1)}")
    found["digest"] = hashlib.sha1(json.dumps([sorted(found["specs"]), found["secrets"], found["personal"]]).encode()).hexdigest()
    found["outcome"] = "nothing" if not found["specs"] else ("no remote" if not remote else "")
    return found


# A remote that refuses refs/backup (the cloud proxy answers 403) refuses it for every session. The refusal is kept
# beside the repo's shared git folder, by the set less its session's name, so the next session or worktree with the
# same unsaved set does not upload it again to be refused: each new session paid that push (7 to 9 s on a clone
# with 742 staged files, 2026-12-24) and the speed proof's SessionEnd failed in every worktree of it. Kept a day: a
# policy can change. Only a refusal is kept (403, denied, rejected), never a network failure.
# The answer 403 itself, never the digits: a commit id such as 7a403f1 in a refusal of one branch is not the remote's 403.
NO_ENTRY = re.compile(r"\b(?:HTTP(?:/[\d.]+)?|error|status|code)\W{0,3}403\b|\b403 Forbidden\b", re.I)
REFUSED, REFUSED_FOR = "ghm-unsaved-refused.json", 24 * 3600


def policy(text: str) -> str:
    """The line of a failed push that says it was refused by a rule, not lost to the network: the proxy's 403, a
    server's denied or rejected, or the repo's own pre-push check ("Push refused: lossy merge ..." from
    pushcheckGHM: it refused the 38 backup refs of this clone at every SessionEnd, 3 s each, 2026-12-24). '' if none."""
    return next((line.strip() for line in text.splitlines() if NO_ENTRY.search(line) or "denied" in line.lower()
                 or "rejected" in line or "refused" in line.lower()), "")[:80]


def refusals(repo: Path) -> Path | None:
    code, shared = git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir")
    return Path(shared.strip()) / REFUSED if code == 0 and shared.strip() else None


def shared_digest(found: dict, session: str) -> str:
    specs = sorted(s.replace(f"refs/backup/{session}/", "refs/backup/*/") for s in found["specs"])
    return hashlib.sha1(json.dumps([found["remote"], specs, found["secrets"], found["personal"]]).encode()).hexdigest()


SPLIT_FOR = 30      # seconds in which a refused push is still halved; after that a part that is refused stays whole


def push_parts(repo: Path, remote: str, specs: list[str]) -> tuple[list[str], str]:
    """(the refspecs that did not arrive, git's words on the last refusal). One push for all of them; refused by a rule,
    each half again, so one bad ref does not keep the others here. A 403 is the remote refusing
    every backup and a network failure is no refusal: neither is halved."""
    left, words, until, waiting = [], "", time.time() + SPLIT_FOR, [specs]
    while waiting:
        part = waiting.pop(0)
        # --force: the refs are this session's own backups, moved as the work moves. No --no-verify: the repo's pre-push
        # hook (GithubMaster's refuses a retired address) has its say on every push.
        code, text = git(repo, "push", "--force", "--quiet", remote, *part)
        if code == 0:
            continue
        words = text
        if len(part) == 1 or NO_ENTRY.search(text) or not policy(text) or time.time() > until:
            left += part
        else:
            waiting[:0] = [part[:len(part) // 2], part[len(part) // 2:]]
    return left, words


def still_here(found: dict, names) -> None:
    """After a push that saved a part: only the refs that were refused are said to exist only here."""
    if isinstance(names, list) and names:
        found["left"] = [str(n) for n in names]
        found["what"] = [re.sub("^heads/", "branch ", n) for n in found["left"]]


def backup(repo: Path, found: dict, done: dict, session: str = "") -> None:
    """Push the refspecs once per set; a refused set is not retried, by this session or another. Sets
    found['outcome'], and found['what'] to the refused ones when the others were saved."""
    if found["outcome"]:
        return
    key = str(repo)
    if done.get(key, {}).get("digest") == found["digest"]:
        found["outcome"] = done[key]["outcome"]
        still_here(found, done[key].get("left"))
        return
    kept, shared = refusals(repo), shared_digest(found, session)
    try:
        before = json.loads(kept.read_text(encoding="utf-8")) if kept and kept.is_file() else {}
    except (OSError, ValueError):
        before = {}
    seen = before.get(shared) if isinstance(before, dict) else None
    if isinstance(seen, dict) and isinstance(seen.get("at"), (int, float)) and time.time() - seen["at"] < REFUSED_FOR:
        found["outcome"] = f"refused ({str(seen.get('why', 'refused'))[:60]}; kept from an earlier push)"
        still_here(found, seen.get("left"))
        done[key] = {"digest": found["digest"], "outcome": found["outcome"], "left": found.get("left")}
        return
    left, text = push_parts(repo, found["remote"], found["specs"])
    why = policy(text)
    refused = why or next((line.strip() for line in text.splitlines() if "error" in line.lower()), "refused")[:80]
    found["outcome"] = f"refused ({refused})" if left else "pushed"
    if left and len(left) < len(found["specs"]):
        still_here(found, [spec.split(f":refs/backup/{session}/", 1)[-1] for spec in left])
    done[key] = {"digest": found["digest"], "outcome": found["outcome"], "left": found.get("left")}
    if left and why and kept:
        now = time.time()
        fresh = {k: v for k, v in (before if isinstance(before, dict) else {}).items()
                 if isinstance(v, dict) and isinstance(v.get("at"), (int, float)) and now - v["at"] < REFUSED_FOR}
        fresh[shared] = {"at": now, "why": why, "left": found.get("left")}
        try:
            tmp = kept.with_name(f"{kept.name}.{os.getpid()}.tmp")
            tmp.write_text(json.dumps(fresh), encoding="utf-8")
            os.replace(tmp, kept)
        except OSError:
            pass


def outside(scan: Path, since: float) -> list[str]:
    """Files and folders in the scan folder, in no repo, changed since the session began."""
    if not since:
        return []
    try:
        return sorted(p.name for p in scan.iterdir() if not p.name.startswith(".") and not (p / ".git").exists()
                      and p.stat().st_mtime >= since)
    except OSError:
        return []


def began(ev: dict) -> float:
    """When the session began: its transcript's first timestamp, else 0 (then no outside files are listed)."""
    try:
        with open(ev.get("transcript_path") or "", encoding="utf-8") as handle:
            for raw in handle:
                stamp = json.loads(raw).get("timestamp", "")
                if stamp:
                    return float(calendar.timegm(time.strptime(stamp[:19], "%Y-%m-%dT%H:%M:%S")))
    except (OSError, ValueError, AttributeError):
        pass
    return 0.0


def few(names: list[str]) -> str:
    return ", ".join(names[:SHOWN]) + (f" and {len(names) - SHOWN} more" if len(names) > SHOWN else "")


def line(found: list[dict], loose: list[str]) -> str:
    parts = []
    for f in found:
        if f["outcome"] not in ("pushed", "nothing"):
            parts.append(f"{f['repo']}: {f['outcome']}, so {few(f['what'])} exist only here")
        if f["personal"]:
            parts.append(f"{f['repo']}: a commit carries a personal email address, not saved: {few(f['personal'])}")
        if f["secrets"]:
            parts.append(f"{f['repo']}: looks secret, not saved: {few(f['secrets'])}")
        if f["behind"]:
            parts.append(f"{f['repo']}: {few(f['behind'])}")
    if loose:
        parts.append(f"outside any repo, changed this session: {few(loose)}")
    return ("[unsaved] " + " ; ".join(parts)) if parts else ""


def last_resort(repo: Path, found: dict) -> None:
    """SessionEnd, push refused: the snapshot goes to the session's own claude/* branch, as a fast-forward."""
    if not found["outcome"].startswith("refused"):
        return
    for branch, commit, tree in found["tips"]:
        if "left" in found and f"files/{Path(tree).name}" not in found["left"]:
            continue                             # the files are in their backup ref; another ref was the refused one
        if branch.startswith("claude/") and Path(tree).resolve() == repo.resolve():
            if not personal(repo, commit, found["remote"]):
                git(repo, "push", "--quiet", found["remote"], f"{commit}:refs/heads/{branch}")


def reply(ev: dict, push: bool = True) -> dict | None:
    name = ev.get("hook_event_name")
    if name not in ("Stop", "SessionEnd"):
        return None
    push = push and not os.environ.get("GHM_NO_UPLOAD")     # the hook meter: a run that is only timed uploads nothing
    start = Path(ev.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or ".").resolve()
    session = re.sub(r"[^A-Za-z0-9_-]", "", str(ev.get("session_id") or "session"))[:36] or "session"
    checkouts, scan = repos(start)
    loose = outside(scan, began(ev))
    if not checkouts and not loose:
        return None if push else {"systemMessage": "[unsaved] no git repo here or beside it"}
    top = kit.root(ev)
    ask = bool(ev.get("ask"))
    state = kit.load(top, STATES[ask])
    mine = state.get(session, {}) if isinstance(state.get(session), dict) else {}
    done = mine.setdefault("pushed", {})
    found = []
    for repo in checkouts:
        f = survey(repo, session, push)
        if push:
            backup(repo, f, done, session)
            if name == "SessionEnd":
                last_resort(repo, f)
        found.append(f)
    if not push:
        for f in found:
            f["outcome"] = f["outcome"] or "not backed up yet"
    said = line(found, loose)
    if not push:
        return {"systemMessage": said or "[unsaved] nothing only here: everything is pushed or backed up"}
    unsaved = [f for f in found if f["outcome"] not in ("pushed", "nothing")]
    sent_back = name == "Stop" and ask and unsaved and not ev.get("stop_hook_active") \
        and mine.get("asked") != said
    if sent_back:
        mine["asked"] = said
    speak = name == "Stop" and not ask and said and mine.get("said") != said
    mine["said"] = said if name == "Stop" else mine.get("said", "")
    state = {session: mine}                      # one session's state is kept; an older one's is dropped
    kit.save(top, STATES[ask], state)
    if sent_back:
        branch = out(top, "rev-parse", "--abbrev-ref", "HEAD")
        return kit.block(f"{said}. This work exists only on this machine. Commit it and push it to this session's "
                         f"own branch (git push -u origin {branch}), or say in your reply why it stays here.")
    return {"systemMessage": said} if speak else None


# ---- proof ----

def selftest() -> int:
    import shutil
    import tempfile
    bad = []
    nest = Path(tempfile.mkdtemp(prefix="unsaved-"))
    origin = nest / "origin.git"
    git(nest, "init", "-q", "--bare", str(origin))
    git(nest, "clone", "-q", str(origin), str(nest / "work"))
    top = nest / "work"
    for args in (("symbolic-ref", "HEAD", "refs/heads/master"), ("config", "user.email", "t@t"), ("config", "user.name", "t"), ("config", "commit.gpgsign", "false")):
        git(top, *args)
    (top / "README.md").write_text("# t\n", encoding="utf-8")
    (top / ".gitignore").write_text("out/\n", encoding="utf-8")
    (top / "out").mkdir()
    (top / "out" / "r.txt").write_text("one\n", encoding="utf-8")
    git(top, "add", "README.md", ".gitignore")
    git(top, "add", "-f", "out/r.txt")
    git(top, "commit", "-q", "--no-verify", "-m", "first")
    git(top, "push", "-q", "-u", "origin", "HEAD:refs/heads/master")
    git(top, "branch", "-q", "--set-upstream-to=origin/master")
    remote_refs = lambda: out(origin, "for-each-ref", "--format=%(refname)").splitlines()
    ev = lambda name="Stop", sid="s1", **kw: {"hook_event_name": name, "cwd": str(top), "session_id": sid, **kw}
    state0 = (out(top, "rev-parse", "HEAD"), out(top, "branch", "--list"), (top / ".git" / "index").read_bytes())

    bad += ["clean and pushed, yet it spoke"] * (reply(ev(sid="s0")) is not None)

    (top / "src.py").write_text("x = 1\n", encoding="utf-8")
    (top / ".env").write_text("TOKEN=1\n", encoding="utf-8")
    (top / "notes.txt").write_text("key: " + "gh" + "p_" + "a" * 36 + "\n", encoding="utf-8")
    os.environ["GHM_NO_UPLOAD"] = "1"
    reply(ev(sid="timed"))
    del os.environ["GHM_NO_UPLOAD"]
    bad += ["a run that is only timed uploaded something"] * (remote_refs() != ["refs/heads/master"])
    said = reply(ev())
    refs = remote_refs()
    bad += ["files snapshot was not pushed to refs/backup"] * ("refs/backup/s1/files/work" not in refs)
    tree = out(origin, "ls-tree", "-r", "--name-only", "refs/backup/s1/files/work").split()
    bad += ["src.py missing from the backup"] * ("src.py" not in tree)
    bad += ["a tracked file that .gitignore covers is missing from the backup, which reads as deleted"] * ("out/r.txt" not in tree)
    bad += [".env was uploaded"] * (".env" in tree)
    bad += ["a file holding a token was uploaded"] * ("notes.txt" in tree)
    text = (said or {}).get("systemMessage", "")
    bad += [f"secrets not named: {text!r}"] * (".env" not in text or "notes.txt" not in text)
    bad += ["a real branch was written on the remote"] * any(r.startswith("refs/heads/") and r != "refs/heads/master" for r in refs)
    bad += ["HEAD, branches or index were touched"] * (state0 != (out(top, "rev-parse", "HEAD"), out(top, "branch", "--list"),
                                                                  (top / ".git" / "index").read_bytes()))
    bad += ["the same set was said twice"] * (reply(ev()) is not None)
    snap = snapshot(top, dirty(top))[0]
    bad += ["a snapshot carries the clock's date, so the same files make a new commit and push again"] * (
        not snap or out(top, "log", "-1", "--format=%at %ct", snap) != "946684800 946684800")
    (top / ".env").unlink()
    (top / "notes.txt").unlink()

    git(top, "add", "src.py")
    git(top, "commit", "-q", "--no-verify", "-m", "local only")
    git(top, "checkout", "-q", "-b", "side")
    (top / "b.txt").write_text("b\n", encoding="utf-8")
    git(top, "add", "b.txt")
    git(top, "commit", "-q", "--no-verify", "-m", "side")
    git(top, "checkout", "-q", "master")
    git(top, "worktree", "add", "-q", str(nest / "wt"), "-b", "wtb")
    (nest / "wt" / "w.txt").write_text("w\n", encoding="utf-8")
    (top / "s.txt").write_text("s\n", encoding="utf-8")
    git(top, "stash", "push", "-q", "-u")
    git(top, "update-ref", "refs/savepoints/1", out(top, "rev-parse", "HEAD"))
    reply(ev(sid="s2"))
    refs = remote_refs()
    for want in ("refs/backup/s2/heads/master", "refs/backup/s2/heads/side", "refs/backup/s2/files/wt",
                 "refs/backup/s2/stash/0", "refs/backup/s2/savepoints/1"):
        bad += [f"not backed up: {want}"] * (want not in refs)

    git(top, "push", "-q", "origin", "master", "side:refs/heads/side")
    git(top, "branch", "-q", "--set-upstream-to=origin/side", "side")
    (top / "m.txt").write_text("m\n", encoding="utf-8")
    git(top, "add", "m.txt")
    git(top, "commit", "-q", "--no-verify", "-m", "m")
    git(top, "push", "-q", "origin", "master")
    text = (reply(ev(sid="s3")) or {}).get("systemMessage", "")
    bad += [f"a branch behind master was not named: {text!r}"] * ("side is 1 behind origin/master" not in text)

    ran = top / ".git" / "prepush-ran"                   # the repo's pre-push hook runs: no --no-verify
    (top / ".git" / "hooks" / "pre-push").write_bytes(b"#!/bin/sh\ntouch .git/prepush-ran\n")
    (top / ".git" / "hooks" / "pre-push").chmod(0o755)
    git(top, "checkout", "-q", "-b", "mine")
    (top / "p.txt").write_text("p\n", encoding="utf-8")
    git(top, "add", "p.txt")
    who = {**os.environ, "GIT_AUTHOR_NAME": "o", "GIT_AUTHOR_EMAIL": "owner@gmail.com",
           "GIT_COMMITTER_NAME": "o", "GIT_COMMITTER_EMAIL": "owner@gmail.com"}
    subprocess.run(["git", "commit", "-q", "--no-verify", "-m", "personal"], cwd=top, env=who, capture_output=True)
    git(top, "checkout", "-q", "-b", "under", "master")       # older, committer only, in yahoo.co.uk; a clean tip on it
    (top / "u.txt").write_text("u\n", encoding="utf-8")
    git(top, "add", "u.txt")
    subprocess.run(["git", "commit", "-q", "--no-verify", "-m", "under"], cwd=top, capture_output=True,
                   env={**os.environ, "GIT_AUTHOR_NAME": "a", "GIT_AUTHOR_EMAIL": "a@work.example",
                        "GIT_COMMITTER_NAME": "o", "GIT_COMMITTER_EMAIL": "owner@yahoo.co.uk"})
    (top / "v.txt").write_text("v\n", encoding="utf-8")
    git(top, "add", "v.txt")
    git(top, "commit", "-q", "--no-verify", "-m", "clean tip")
    git(top, "checkout", "-q", "mine")
    (top / "q.txt").write_text("q\n", encoding="utf-8")     # files on top of it: the snapshot would carry it too
    text = (reply(ev(sid="s8")) or {}).get("systemMessage", "")
    refs = remote_refs()
    bad += ["a branch with a personal address was pushed"] * ("refs/backup/s8/heads/mine" in refs)
    bad += ["a snapshot over a personal address was pushed"] * ("refs/backup/s8/files/work" in refs)
    bad += [f"the personal address was not named: {text!r}"] * ("personal email" not in text or "branch mine" not in text)
    bad += ["a branch whose older commit carries a personal address was pushed"] * ("refs/backup/s8/heads/under" in refs)
    bad += ["the address itself was printed"] * ("owner@gmail.com" in text)
    bad += ["owner@gmail.com reached the remote"] * ("owner@gmail.com" in out(origin, "log", "--all", "--format=%ae %ce"))
    bad += ["the repo's pre-push hook did not run"] * (not ran.exists())
    (top / "q.txt").unlink()
    git(top, "checkout", "-q", "master")
    git(top, "branch", "-q", "-D", "mine", "under")
    (top / ".git" / "hooks" / "pre-push").unlink()

    hook = origin / "hooks" / "pre-receive"
    # bytes, so a \r never reaches the shebang (benchGHM --selftests --crlf makes write_text write \r\n)
    hook.write_bytes(b"#!/bin/sh\nwhile read o n r; do case $r in refs/backup/*) echo x >> tried.txt; echo 'HTTP 403' >&2;"
                     b" exit 1;; esac; done\n")
    hook.chmod(0o755)
    git(top, "checkout", "-q", "-b", "claude/x")
    git(top, "push", "-q", "-u", "origin", "claude/x")
    (top / "late.txt").write_text("late\n", encoding="utf-8")
    text = (reply(ev(sid="s4")) or {}).get("systemMessage", "")
    bad += [f"a refused push was not said: {text!r}"] * ("refused" not in text or "only here" not in text)
    asked = reply(ev(sid="s5", ask=True)) or {}
    bad += ["--ask did not send the session back"] * (asked.get("decision") != "block")
    again = reply(ev(sid="s6", ask=True, stop_hook_active=True)) or {}
    bad += ["--ask spoke a line (that is --stop's job)"] * ("systemMessage" in again)
    bad += ["--ask sent back a turn already sent back"] * (again.get("decision") == "block")
    bad += ["SessionEnd spoke"] * (reply(ev("SessionEnd", sid="s7")) is not None)
    tried = lambda: len((origin / "tried.txt").read_text().split()) if (origin / "tried.txt").exists() else 0  # noqa: E731
    bad += [f"a set refused once was uploaded again by later sessions ({tried()} pushes)"] * (tried() != 1)
    kept = json.loads((top / ".git" / REFUSED).read_text(encoding="utf-8"))
    for row in kept.values():
        row["at"] -= REFUSED_FOR + 1                                                    # a day on: the policy may have changed
    (top / ".git" / REFUSED).write_text(json.dumps(kept), encoding="utf-8")
    reply(ev(sid="s7b"))
    bad += [f"a refusal older than a day was still kept ({tried()} pushes)"] * (tried() != 2)
    for said, rule in (("error: RPC failed; HTTP 403 curl 22", True), ("Push refused: lossy merge, these files", True),
                       (" ! [remote rejected] refs/backup/x (denied)", True),
                       ("fatal: unable to access 'https://x/': Could not resolve host: x", False),
                       ("fatal: unable to access 'https://x/': The requested URL returned error: 403", True),
                       ("fatal: the remote end hung up at 7a403f1", False),
                       ("error: failed to push some refs to 'https://x'", False)):
        bad += [f"policy() misread {said!r}"] * (bool(policy(said)) != rule)
    pushed = out(origin, "ls-tree", "-r", "--name-only", "refs/heads/claude/x").split()
    bad += ["SessionEnd's last resort did not push to the session's own branch"] * ("late.txt" not in pushed)
    bad += ["the local branch was moved"] * ("late.txt" in out(top, "ls-tree", "-r", "--name-only", "HEAD").split())
    bad += ["a branch other than claude/x was pushed by the last resort"] * (
        "late.txt" in out(origin, "ls-tree", "-r", "--name-only", "refs/heads/master").split())

    hook.unlink()                                         # one bad branch among good ones: the repo's own check refuses it
    git(top, "checkout", "-q", "master")
    for branch in ("good1", "spoils", "good2", "good3"):
        git(top, "checkout", "-q", "-b", branch, "master")
        (top / f"{branch}.txt").write_text(branch + "\n", encoding="utf-8")
        git(top, "add", f"{branch}.txt")
        git(top, "commit", "-q", "--no-verify", "-m", branch)
    git(top, "checkout", "-q", "master")
    (top / ".git" / "hooks" / "pre-push").write_bytes(b"#!/bin/sh\nif grep -q spoils; then echo 'Push refused: lossy merge, 7a403f1: a.py' >&2; exit 1; fi\n")
    (top / ".git" / "hooks" / "pre-push").chmod(0o755)
    text = (reply(ev(sid="s9")) or {}).get("systemMessage", "")
    refs = remote_refs()
    for branch in ("good1", "good2", "good3"):
        bad += [f"one refused branch kept {branch} from being backed up"] * (f"refs/backup/s9/heads/{branch}" not in refs)
    bad += [f"the refused branch alone was not named: {text!r}"] * ("so branch spoils exist only here" not in text)
    later = (reply(ev(sid="s10")) or {}).get("systemMessage", "")
    bad += [f"a later session was told that the saved branches exist only here: {later!r}"] * (
        "kept from an earlier push" not in later or "so branch spoils exist only here" not in later)
    (top / ".git" / "hooks" / "pre-push").unlink()

    git(top, "checkout", "-q", "-b", "held", "master")   # files kept uncommitted on purpose: hidden from git status, saved here
    git(top, "clean", "-fdq")
    (top / "kept.txt").write_text("finished, waiting for a yes\n", encoding="utf-8")
    (top / "kept dir").mkdir()
    for name in ("in.txt", ".env"):
        (top / "kept dir" / name).write_text("x\n", encoding="utf-8")
    (top / "README.md").write_text("# changed, kept\n", encoding="utf-8")
    (top / ".git" / "info").mkdir(exist_ok=True)
    (top / ".git" / kit.KEEP_LIST).write_text("kept.txt\nkept dir\nREADME.md\nm.txt\nnot-there.txt\n", encoding="utf-8")
    (top / ".git" / "info" / "exclude").write_text("/kept.txt\n/kept dir\n", encoding="utf-8")
    git(top, "update-index", "--skip-worktree", "--", "README.md")
    bad += ["the case is wrong: a kept file shows in git status"] * (out(top, "status", "--porcelain") != "")
    found = dirty(top, kit.kept(top))
    bad += [f"the kept files that differ were misread: {found}"] * (sorted(found) != ["README.md", "kept dir/.env", "kept dir/in.txt", "kept.txt"])
    reply(ev(sid="s11"))
    tree = out(origin, "ls-tree", "-r", "--name-only", "refs/backup/s11/files/work").splitlines()
    bad += [f"files kept uncommitted on purpose were not backed up: {tree}"] * (not {"kept.txt", "kept dir/in.txt"} <= set(tree))
    bad += ["a kept change to a tracked file was not backed up"] * (
        "changed, kept" not in out(origin, "show", "refs/backup/s11/files/work:README.md"))
    bad += ["a kept secret was uploaded"] * ("kept dir/.env" in tree)

    far, near = nest / "far.git", nest / "near"          # a key in a committed file, under a harmless name
    git(nest, "init", "-q", "--bare", str(far))
    git(nest, "clone", "-q", str(far), str(near))
    for args in (("config", "user.email", "t@t"), ("config", "user.name", "t"), ("config", "commit.gpgsign", "false")):
        git(near, *args)
    (near / "r").write_text("x", encoding="utf-8")
    for args in (("add", "-A"), ("commit", "-q", "-m", "a"), ("push", "-q", "origin", "HEAD:main"), ("fetch", "-q")):
        git(near, *args)
    (near / "notes.txt").write_text("key: " + "gh" + "p_" + "a" * 36 + "\n", encoding="utf-8")
    git(near, "add", "-A")
    git(near, "commit", "-q", "-m", "b")
    said = reply({"hook_event_name": "Stop", "cwd": str(near), "session_id": "leak"}) or {}
    bad += ["a committed token was pushed under refs/backup"] * bool(out(far, "for-each-ref", "refs/backup"))
    bad += ["the file holding the token was not named"] * ("notes.txt" not in str(said))

    git(near, "reset", "-q", "--hard", "origin/main")
    (near / "r").write_text("gh" + "p_" + "a" * 36 + "\n", encoding="utf-8")
    git(near, "stash", "push", "-q")
    reply({"hook_event_name": "Stop", "cwd": str(near), "session_id": "leak2"})
    bad += ["a stashed token was pushed under refs/backup"] * ("/stash/" in out(far, "for-each-ref", "refs/backup"))

    plain = Path(tempfile.mkdtemp(prefix="unsaved-plain-"))
    bad += ["spoke outside git"] * (reply({"hook_event_name": "Stop", "cwd": str(plain), "session_id": "p"}) is not None)
    bad += ["spoke on another event"] * (reply(ev("UserPromptSubmit")) is not None)
    shutil.rmtree(nest, ignore_errors=True)
    shutil.rmtree(plain, ignore_errors=True)
    # the fallback read the first READ bytes only: a token further down was pushed
    deep = Path(tempfile.mkdtemp()) / "deep.txt"
    for at in (READ + 5000, READ - 10):
        deep.write_bytes(b"." * at + b" " + b"ghp_" + b"a1B2" * 9 + b"\n")
        bad += [f"a token at byte {at} passed the fallback scan"] * (not secret_file(deep))
    return kit.report("unsaved.push", bad)


def main() -> None:
    args = sys.argv[1:]
    if args[:1] == ["--selftest"]:
        sys.exit(selftest())
    if args[:1] == ["--say"]:
        where = Path(args[1]) if len(args) > 1 else Path.cwd()
        print(reply({"hook_event_name": "Stop", "cwd": str(where), "session_id": "say"}, push=False)["systemMessage"])
        return
    ask = "--ask" in args                         # --stop and --end need nothing more: the event names itself
    kit.run(lambda ev: reply({**ev, "ask": ask}))


if __name__ == "__main__":
    main()
