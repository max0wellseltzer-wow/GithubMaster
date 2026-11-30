"""Triage a Stop hook's "push N unpushed commits / no remote branch" or "commit uncommitted changes" demand BEFORE
obeying it, while background agents or workflows may still be editing the tree. Read-only: it never pushes,
commits, stages, fetches or edits. Stdlib + the git CLI.

The incident (cloud session 012R3CnZ, 2026-11-07). The Stop hook fired at 08:30:21, 08:59:21, 09:00:02, 09:35:30 and
09:35:47 Z. At 08:59:21 it said "Branch 'claude/serene-brown-msrm19' has 1 unpushed commit(s) and no remote branch"
for tv-tests, and that was TRUE: the GT321 commit 20ee1cf was only local, and `git push -u origin ...` (08:59:25)
answered "* [new branch]" (08:59:29). At 09:00:02 the hook said the same thing again, and that was FALSE - caused by
that very `push -u`: the clone's single-branch fetch refspec mapped no refs/remotes/origin/claude/serene-brown-msrm19,
so @{upstream} still resolved to nothing (09:00:06: upstream=NONE). `git ls-remote` (09:00:13) printed 20ee1cf;
`git branch -u` failed with "upstream branch ... does not exist" (09:00:23) until the wildcard refspec was set
(09:00:29). AutoTradeGIT's same-named branch held nothing new (the 09:00:36 reply left it unpushed). At 09:35:30 and
09:35:47 it demanded a commit of plans/card_audit.py (root repo), harness/impostors.py and harness/confirm_route.py
(tv-tests). The two harness files belonged to the running GT325 build; card_audit.py was claimed by no card (GT331
changed plans/phase_check.py) and was still dirty at 11:12:15 after every build had finished - the session's "a build
agent is editing it" was a guess. A claims lookup makes the first two RUNNING_AGENT and card_audit.py unclaimed.

The real Stop hook (/root/.claude/stop-hook-git-check.sh) counts `git rev-list origin/<b>..HEAD` when the ref
origin/<b> resolves ("N unpushed commit(s) on branch"), else `origin/HEAD..HEAD` ("... and no remote branch"). It
reads the remote-tracking REF, not the upstream setting and not GitHub; `HEAD --not --remotes` is only the scope of
its commit-signing check.

Branches, per repo (the local head against `git ls-remote origin refs/heads/<b>`, never against the upstream setting):
  IN_SYNC              the remote branch is this sha AND this clone's refs/remotes/origin/<b> (the ref the hook reads)
                       is this sha; a missing upstream setting only adds a `git branch -u` line
  ALREADY_ON_REMOTE    the remote branch is this sha, but refs/remotes/origin/<b> is missing (narrow refspec, push
                       without -u) or stale (pushed from another clone): prints the refspec / fetch / `branch -u` fix
  EMPTY_BRANCH         no remote branch, and the tip equals the remote default HEAD (or is already inside a remote
                       branch): pushing would add an empty copy - do not push
  REAL_UNPUSHED n      n commits are in no remote head (and no tracking ref of a branch still on the remote), and
                       every remote head is a commit this clone holds (a lower bound in a shallow clone; it says so)
  REMOTE_MOVED         the remote branch is a sha this clone does not have, or is ahead; or the tip is in no remote
                       head this clone holds but some remote head is a commit it lacks (a stale or single-branch
                       clone), so the count is unprovable: fetch first (the fix lines say how), then run again
  DETACHED / REMOTE_UNREACHABLE   status only; nothing is guessed
Dirty paths, against a claims file {label: {globs, started_utc, done}} (or one parsed from a workflow script); the
most specific glob wins (peer-handoff's owner_check.who_owns); on an identical glob a running claim beats a done one,
then the later-started claim wins:
  CHAIN_EDITED         *.chain.jsonl whose HEAD lines are not a prefix of the disk lines OR of the staged (index)
                       lines, or that is deleted on disk or in the index, or renamed away (`git mv`, [R]) (limit 5):
                       alarm, exit 2
  CHAIN_UNVERIFIED     *.chain.jsonl whose index copy cannot be read (unmerged): no verdict (limit 0), exit 2
  CHAIN_APPEND +n      *.chain.jsonl with appended lines only, on disk and in the index (the intended append)
  RUNNING_AGENT <label>          leave it; a one-paragraph reply for the hook is printed
  FINISHED_AGENT_UNCOMMITTED <label>   a claim marked done but its file is still dirty: a real gap, tell the orchestrator
  MINE_DONE            claimed by --me: prints the exact `git add <paths>` (never a blanket add)
  UNTRACKED_SCRATCH    untracked, unclaimed, scratch-shaped (*.log, *.tmp, __pycache__, .pytest_cache, ...)
  ORPHAN               unclaimed and older than --orphan-minutes: peer-handoff's orphan protocol, patch backup first
  UNCLAIMED_DELETED    a tracked file is gone and nobody claims it; its age is unknowable, so it is never ORPHAN by
                       the clock: back up the deletion patch, ask every ListAgents session
  UNCLAIMED_RECENT     unclaimed and younger than that: wait, or ask every ListAgents session
Backups (peer-handoff 10(d)) go under --backup-dir (default: <tempdir>/hook_demand_triage_backup; pass your
scratchpad), never into the tree being triaged.

    python hook_demand_triage.py --repo /home/user/Autotrade --repo tv-tests=/home/user/autotrade-tv-tests \\
        --claims claims.json --me coordinator --backup-dir "$SCRATCHPAD"
    python hook_demand_triage.py --repo . --workflow phase3-close.js --plan plans/PLANactive.md --done build:GT321
    python hook_demand_triage.py --repo . --claims claims.json --reply-only     # just the paragraph for the hook
    python hook_demand_triage.py --selftest

Exit 0, or 2 when any CHAIN_EDITED / CHAIN_UNVERIFIED is found (or the selftest fails: 1).
"""
from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "peer-handoff"))
try:
    from owner_check import who_owns  # type: ignore  # the one ownership rule (most specific glob wins)
except ImportError:  # pragma: no cover - same rule, kept only so the tool runs outside skill-library
    def who_owns(path, owners):
        best = None
        for pat, owner in owners.items():
            if fnmatch.fnmatch(path, pat) and (best is None or len(pat) > len(best[0])):
                best = (pat, owner)
        return best[1] if best else None

SCRATCH = ("*.log", "*.tmp", "*.pyc", "*/__pycache__/*", "__pycache__/*", ".pytest_cache/*", "*/.pytest_cache/*",
           "*.orig", "*.rej", "*~", "*.swp", "scratch/*", "*/scratch/*", "tmp/*", "*.patch")
HOOK_SCRIPT = Path("/root/.claude/stop-hook-git-check.sh")  # the real Stop hook; the selftest compares with it if present
PATHLIKE = re.compile(r"(?<![\w/.*-])((?:[\w.*-]+/)*[\w*-][\w.*-]*\.(?:py|json|jsonl|md|js|ts|toml|txt|csv|ya?ml|bat"
                      r"|ps1|cfg|ini))(?![\w/])")


# ---------------------------------------------------------------- git
def git(repo: Path, *args: str) -> tuple[int, str]:
    p = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    return p.returncode, p.stdout.strip()


def _has_commit(repo: Path, sha: str) -> bool:
    return git(repo, "cat-file", "-e", sha + "^{commit}")[0] == 0


def _remote_heads(repo: Path, remote: str) -> tuple[dict[str, str] | None, str | None]:
    """{branch: sha} of every head on the remote, and the remote default HEAD's sha; (None, None) if unreachable."""
    code, out = git(repo, "ls-remote", "--symref", remote, "HEAD", "refs/heads/*")
    if code != 0:
        return None, None
    heads, default = {}, None
    for line in out.splitlines():
        if line.startswith("ref:"):
            continue
        sha, _, ref = line.partition("\t")
        if ref == "HEAD":
            default = sha
        elif ref.startswith("refs/heads/"):
            heads[ref[len("refs/heads/"):]] = sha
    return heads, default


def branch_status(repo: Path, branch: str | None = None, remote: str = "origin") -> dict:
    if branch is None:
        code, branch = git(repo, "symbolic-ref", "--quiet", "--short", "HEAD")
        if code != 0:
            return {"status": "DETACHED", "branch": "", "detail": "HEAD is detached; nothing to push from here"}
    code, head = git(repo, "rev-parse", "refs/heads/" + branch)
    if code != 0:
        return {"status": "NO_SUCH_BRANCH", "branch": branch, "detail": ""}
    heads, default = _remote_heads(repo, remote)
    if heads is None:
        return {"status": "REMOTE_UNREACHABLE", "branch": branch, "head": head,
                "detail": f"`git ls-remote {remote}` failed; no verdict (limit 0)"}
    upstream = git(repo, "rev-parse", "--abbrev-ref", branch + "@{upstream}")
    tracking = upstream[1] if upstream[0] == 0 else ""
    shallow = git(repo, "rev-parse", "--is-shallow-repository")[1] == "true"
    r = {"branch": branch, "head": head, "tracking": tracking, "shallow": shallow, "fix": []}
    rsha = heads.get(branch)
    if rsha == head:
        # The Stop hook reads the remote-tracking REF refs/remotes/<remote>/<b>, not @{upstream}: a branch whose
        # upstream is origin/master (cut from it, pushed without -u) or whose origin/<b> is stale still fires it.
        c, tref = git(repo, "rev-parse", "--verify", "--quiet", f"refs/remotes/{remote}/{branch}^{{commit}}")
        tref = tref if c == 0 and tref else ""
        want = f"{remote}/{branch}"
        q = shlex.quote(str(repo))
        if tref == head:
            if tracking != want:
                r["fix"].append(f"git -C {q} branch -u {want} {branch}")
            r.update(status="IN_SYNC", detail=f"origin has {head[:8]} and this clone's {want} is {head[:8]}"
                                              + ("" if tracking == want else
                                                 f" (upstream is {tracking or 'unset'}; `branch -u` sets it)"))
            return r
        code, spec = git(repo, "config", "--get-all", f"remote.{remote}.fetch")
        narrow = "refs/heads/*" not in spec and f"refs/heads/{branch}:" not in spec
        if narrow:
            r["fix"].append(f"git -C {q} config --add remote.{remote}.fetch '+refs/heads/*:refs/remotes/{remote}/*'")
        r["fix"].append(f"git -C {q} fetch -q {remote} {branch}")
        if tracking != want:
            r["fix"].append(f"git -C {q} branch -u {want} {branch}")
        why = (f"this clone's {want} is {tref[:8]}, stale" if tref else
               f"this clone has no {want} ref" + (" (fetch refspec is narrow)" if narrow else ""))
        r.update(status="ALREADY_ON_REMOTE",
                 detail=f"{want} on the remote is already {head[:8]}, but {why} - the ref the Stop hook counts "
                        f"against, so it still says unpushed. Run the fix lines. Do not push.")
        return r
    if rsha is not None:
        if not _has_commit(repo, rsha):
            r.update(status="REMOTE_MOVED", detail=f"{remote}/{branch} is {rsha[:8]}, a commit not in this clone: "
                                                   f"fetch and compare before pushing")
            return r
        if git(repo, "merge-base", "--is-ancestor", head, rsha)[0] == 0:
            r.update(status="REMOTE_MOVED", detail=f"{remote}/{branch} {rsha[:8]} already contains {head[:8]}; "
                                                   f"nothing to push (pull if you need it)")
            return r
        n = int(git(repo, "rev-list", "--count", head, "--not", rsha)[1] or 0)
        r.update(status="REAL_UNPUSHED", n=n, detail=f"{n} commit(s) on {branch} beyond {remote}/{branch} "
                                                     f"{rsha[:8]}" + ("" if git(repo, "merge-base", "--is-ancestor",
                                                                                  rsha, head)[0] == 0
                                                                       else " (diverged: the remote is not an "
                                                                            "ancestor; never force)"))
        return r
    if default is not None and default == head:
        r.update(status="EMPTY_BRANCH", detail=f"no {remote}/{branch}, and the tip {head[:8]} IS the remote default "
                                               f"HEAD: pushing adds an empty copy. Do not push.")
        return r
    # What the remote is known to hold: every remote head this clone has, plus this clone's tracking ref of every
    # branch the remote still has (a stale ref is an older tip of that branch; a ref of a branch deleted on the remote
    # is NOT counted, since its commits may be gone). A stale clone otherwise counted the remote's own commits.
    known = {s for s in heads.values() if _has_commit(repo, s)}
    for b in heads:
        c, s = git(repo, "rev-parse", "--verify", "--quiet", f"refs/remotes/{remote}/{b}^{{commit}}")
        if c == 0 and s:
            known.add(s)
    missing = sorted(set(heads.values()) - {s for s in heads.values() if _has_commit(repo, s)})
    n = int(git(repo, "rev-list", "--count", head, "--not", *sorted(known))[1] or 0) if known else \
        int(git(repo, "rev-list", "--count", head)[1] or 0)
    if n == 0:
        r.update(status="EMPTY_BRANCH", detail=f"no {remote}/{branch}, and the tip {head[:8]} is already inside a "
                                               f"remote branch: nothing new to push")
        return r
    if missing:
        code, spec = git(repo, "config", "--get-all", f"remote.{remote}.fetch")
        if "refs/heads/*" not in spec:
            r["fix"].append(f"git -C {shlex.quote(str(repo))} config --add remote.{remote}.fetch "
                            f"'+refs/heads/*:refs/remotes/{remote}/*'")
        r["fix"].append(f"git -C {shlex.quote(str(repo))} fetch -q {remote}")
        r.update(status="REMOTE_MOVED", n_max=n,
                 detail=f"no {remote}/{branch}; up to {n} commit(s) are in no remote head this clone holds, but "
                        f"{len(missing)} remote head(s) are commits this clone lacks, so some may already be on the "
                        f"remote (a stale or single-branch clone): fetch, then run again before pushing")
        return r
    r.update(status="REAL_UNPUSHED", n=n,
             detail=f"{n} commit(s) exist only here; no {remote}/{branch} yet"
                    + (" (shallow clone: a lower bound)" if shallow else ""))
    return r


# ---------------------------------------------------------------- claims
def _utc(s: str | None) -> float | None:
    if not s:
        return None
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def load_claims(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    out = {}
    for label, c in data.items():
        globs = c.get("globs", [])
        out[label] = {"globs": [globs] if isinstance(globs, str) else list(globs),
                      "started_utc": c.get("started_utc"), "done": bool(c.get("done", False))}
    return out


def paths_in(text: str) -> list[str]:
    return list(dict.fromkeys(m.group(1) for m in PATHLIKE.finditer(text)))


def claims_from_workflow(script_text: str, plan_text: str = "", started_utc: str | None = None,
                         done: tuple[str, ...] = ()) -> dict:
    """GROUPS = { name: { ..., files: '<paths and prose>' } } -> fix:<name>; CARDS = ['GT321', ...] -> build:<id>,
    globs from the card's `- repo:` line in the plan (every backticked or bare path on it)."""
    claims: dict[str, dict] = {}
    m = re.search(r"const\s+GROUPS\s*=\s*\{(.*?)\n\}", script_text, re.S)
    if m:
        for g in re.finditer(r"^\s*([\w-]+)\s*:\s*\{.*?files\s*:\s*'((?:[^'\\]|\\.)*)'", m.group(1), re.M):
            claims["fix:" + g.group(1)] = {"globs": paths_in(g.group(2).replace("\\'", "'")),
                                           "started_utc": started_utc, "done": False}
    m = re.search(r"const\s+CARDS\s*=\s*\[([^\]]*)\]", script_text)
    for cid in re.findall(r"'(\w+)'", m.group(1)) if m else []:
        cm = re.search(r"^### " + re.escape(cid) + r":.*?\n(- repo:[^\n]*)", plan_text, re.M | re.S)
        claims["build:" + cid] = {"globs": paths_in(cm.group(1)) if cm else [], "started_utc": started_utc,
                                  "done": False}
    for label in done:
        if label in claims:
            claims[label]["done"] = True
    return claims


def owners_for(repo: Path, name: str, claims: dict) -> dict[str, str]:
    """Repo-relative glob -> label. A glob may be repo-relative, absolute, or 'name:glob'. Done claims are laid down
    first, then by start time, so that on an identical glob the running claim wins, then the later-started one."""
    owners: dict[str, str] = {}
    root = str(repo.resolve()).replace("\\", "/").rstrip("/") + "/"
    for label, c in sorted(claims.items(), key=lambda kv: (not kv[1]["done"], _utc(kv[1].get("started_utc")) or 0)):
        for gl in c["globs"]:
            gl = gl.replace("\\", "/")
            if ":" in gl and not re.match(r"^[A-Za-z]:/", gl):
                pre, gl = gl.split(":", 1)
                if pre != name:
                    continue
            if gl.startswith("/") or re.match(r"^[A-Za-z]:/", gl):
                if not gl.startswith(root):
                    continue
                gl = gl[len(root):]
            while gl.startswith("./"):
                gl = gl[2:]
            owners[gl] = label
    return owners


# ---------------------------------------------------------------- dirty paths
def dirty_paths(repo: Path) -> list[tuple[str, str, str | None]]:
    """(XY, path, orig) from porcelain v1 -z, untracked files expanded; a rename/copy gives the new path and its
    ORIG_PATH (the next -z field), else orig is None."""
    p = subprocess.run(["git", "-C", str(repo), "status", "--porcelain=v1", "-z", "--untracked-files=all"],
                       capture_output=True)
    parts = p.stdout.decode("utf-8", "replace").split("\0")
    out, i = [], 0
    while i < len(parts):
        e = parts[i]
        i += 1
        if len(e) < 4:
            continue
        xy, path, orig = e[:2], e[3:], None
        if "R" in xy or "C" in xy:
            orig = parts[i] if i < len(parts) else None
            i += 1
        out.append((xy, path, orig))
    return out


def _lines(b: bytes) -> list[str]:
    out = [ln.rstrip("\r") for ln in b.decode("utf-8", "replace").split("\n")]
    if out and out[-1] == "":
        out.pop()
    return out


def _prefix_break(old: list[str], new: list[str], where: str) -> str | None:
    for k, line in enumerate(old):
        if k >= len(new):
            return f"{where} truncated: HEAD has {len(old)} lines, {where} {len(new)} (limit 5)"
        if new[k] != line:
            return f"line {k + 1} of {len(old)} differs from HEAD in the {where} copy (limit 5: never edit, append)"
    return None


def chain_check(repo: Path, path: str, xy: str) -> tuple[str, str]:
    """Both copies a commit could record are held against HEAD: the disk copy (`git commit -a`, `git add`) and the
    index copy (a plain `git commit`). A deletion in either place is the extreme truncation."""
    tracked = xy != "??"
    full = repo / path
    disk = _lines(full.read_bytes()) if full.exists() else None
    if not tracked:
        return "CHAIN_APPEND", f"+{len(disk or [])} (new chain, not yet in git)"
    p = subprocess.run(["git", "-C", str(repo), "show", "HEAD:" + path], capture_output=True)
    if p.returncode != 0:  # added since HEAD: nothing committed to break yet
        return "CHAIN_APPEND", f"+{len(disk or [])} (not at HEAD)"
    old = _lines(p.stdout)
    if disk is None:
        return "CHAIN_EDITED", f"deleted on disk: HEAD has {len(old)} lines (limit 5: the extreme truncation)"
    if xy[0] == "D":
        return "CHAIN_EDITED", f"deleted in the index (staged): HEAD has {len(old)} lines (limit 5)"
    q = subprocess.run(["git", "-C", str(repo), "show", ":" + path], capture_output=True)
    if q.returncode != 0:
        return "CHAIN_UNVERIFIED", f"the index copy cannot be read ([{xy}], unmerged?): no verdict (limit 0)"
    idx = _lines(q.stdout)
    for copy, where in ((idx, "index"), (disk, "disk")):
        why = _prefix_break(old, copy, where)
        if why:
            return "CHAIN_EDITED", why
    note = "" if idx == disk else f" (index +{len(idx) - len(old)})"
    return "CHAIN_APPEND", f"+{len(disk) - len(old)} line(s) after HEAD's {len(old)}" + note


def classify(repo: Path, name: str, claims: dict, me: str, orphan_minutes: float, now: float | None = None) -> list:
    now = time.time() if now is None else now
    owners = owners_for(repo, name, claims)
    rows = []
    for xy, path, orig in dirty_paths(repo):
        if orig and "R" in xy and fnmatch.fnmatch(orig, "*.chain.jsonl"):
            # a rename takes the tracked chain away from its path: the staged-delete case, under another name
            p = subprocess.run(["git", "-C", str(repo), "show", "HEAD:" + orig], capture_output=True)
            if p.returncode == 0:
                lab = who_owns(orig, owners)
                rows.append({"path": orig, "xy": xy, "owner": lab, "age_min": None, "status": "CHAIN_EDITED",
                             "detail": f"renamed away to {path} ([{xy.strip()}]): HEAD's {len(_lines(p.stdout))} "
                                       f"lines are gone from {orig} (limit 5: never move or delete a chain)"
                                       + (f"; written by {lab}" if lab else "")})
        tracked = xy != "??"
        label = who_owns(path, owners)
        full = repo / path
        mtime = full.stat().st_mtime if full.exists() else None
        age_min = (now - mtime) / 60 if mtime is not None else None
        row = {"path": path, "xy": xy, "owner": label, "age_min": None if age_min is None else round(age_min, 1)}
        if fnmatch.fnmatch(path, "*.chain.jsonl"):
            st, why = chain_check(repo, path, xy)
            row.update(status=st, detail=why + (f" (renamed from {orig})" if orig else "")
                       + (f"; written by {label}" if label else ""))
        elif label is not None and label == me:
            row.update(status="MINE_DONE", detail="yours: stage it by name")
        elif label is not None and not claims[label]["done"]:
            started = _utc(claims[label].get("started_utc"))
            note = ""
            if started is not None and mtime is not None and mtime < started:
                note = f"; NOTE: dirty before {label} started - the claim may not explain it"
            row.update(status="RUNNING_AGENT", detail=f"{label} is still running: leave it" + note)
        elif label is not None:
            row.update(status="FINISHED_AGENT_UNCOMMITTED",
                       detail=f"{label} is marked done but did not commit this: a real gap, report it")
        elif not tracked and any(fnmatch.fnmatch(path, s) for s in SCRATCH):
            row.update(status="UNTRACKED_SCRATCH", detail="scratch output; leave or delete, never commit blindly")
        elif mtime is None:
            row.update(status="UNCLAIMED_DELETED", detail="a tracked file is gone and nobody claims it; its age is "
                                                          "unknowable: back up the deletion, ask every ListAgents "
                                                          "session, Max decides")
        elif age_min is not None and age_min >= orphan_minutes:
            row.update(status="ORPHAN", detail=f"unclaimed, last written {age_min:.0f} min ago: peer-handoff "
                                               f"orphan protocol (back up, ask every ListAgents session, Max decides)")
        else:
            row.update(status="UNCLAIMED_RECENT", detail="unclaimed but fresh: ask every ListAgents session, or "
                                                         "wait and run again")
        rows.append(row)
    return rows


# ---------------------------------------------------------------- report
def report(repos: list[tuple[str, Path]], claims: dict, me: str, orphan_minutes: float,
           remote: str = "origin", now: float | None = None) -> dict:
    out = {"repos": [], "exit": 0}
    for name, repo in repos:
        b = branch_status(repo, remote=remote)
        rows = classify(repo, name, claims, me, orphan_minutes, now)
        out["repos"].append({"name": name, "path": str(repo), "branch": b, "dirty": rows})
        if any(r["status"] in ("CHAIN_EDITED", "CHAIN_UNVERIFIED") for r in rows):
            out["exit"] = 2
    return out


def hook_reply(rep: dict) -> str:
    running = [(x["name"], r) for x in rep["repos"] for r in x["dirty"] if r["status"] == "RUNNING_AGENT"]
    if not running:
        return ""
    by: dict[str, list[str]] = {}
    for name, r in running:
        by.setdefault(r["owner"], []).append(f"{name}:{r['path']}")
    who = "; ".join(f"{lab} ({', '.join(ps)})" for lab, ps in by.items())
    br = "; ".join(f"{x['name']} {x['branch']['status']}" + (f" {x['branch'].get('n')}"
                                                                if x["branch"].get("n") is not None else "")
                   for x in rep["repos"])
    return (f"Leaving {len(running)} file(s) uncommitted on purpose: running agents are still editing them - {who}. "
            f"Each agent commits its own files under its own label or card id when it finishes; committing their "
            f"half-finished edits now would make an incomplete commit and take the card's landing record. "
            f"Branches: {br}. I will commit what is mine by name and push once they finish.")


def default_backup_dir() -> Path:
    return Path(tempfile.gettempdir()) / "hook_demand_triage_backup"


def backup_lines(repo_path: str, path: str, xy: str, backup_dir: Path, stamp: str) -> list[str]:
    """peer-handoff 10(d): back up first, into the scratchpad - never into the tree being triaged. One file per
    path, so two ORPHAN rows never overwrite each other's patch."""
    dest = (backup_dir / f"orphan_{stamp}").resolve()
    q, rp, qd = shlex.quote(repo_path), shlex.quote(path), shlex.quote(str(dest))
    flat = shlex.quote(str(dest / (path.replace("/", "__") + ".patch")))
    if xy == "??":
        line = f"mkdir -p {qd} && (cd {q} && cp --parents {rp} {qd}/)"
    else:
        line = f"mkdir -p {qd} && git -C {q} diff HEAD -- {rp} > {flat}"
    out = [f"    backup first: {line}"]
    root = Path(repo_path).resolve()
    if dest == root or root in dest.parents:
        out.append(f"    WARNING: --backup-dir {backup_dir} is inside {repo_path}; the backup would add files to "
                   f"the tree being triaged - pass your scratchpad")
    return out


def render(rep: dict, backup_dir: Path | None = None) -> str:
    backup_dir = default_backup_dir() if backup_dir is None else backup_dir
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d_%H%M")
    L = []
    for x in rep["repos"]:
        b = x["branch"]
        L.append(f"== {x['name']}  ({x['path']})")
        L.append(f"  branch {b.get('branch', '')}: {b['status']}" + (f" {b['n']}" if b.get("n") is not None else "")
                 + f" - {b.get('detail', '')}")
        for f in b.get("fix", []):
            L.append(f"    fix: {f}")
        mine = []
        for r in x["dirty"]:
            L.append(f"  {r['status']:<27} {r['path']}  [{r['xy'].strip() or '-'}] {r['detail']}")
            if r["status"] == "MINE_DONE":
                mine.append(r["path"])
            if r["status"] in ("ORPHAN", "UNCLAIMED_DELETED"):
                L += backup_lines(x["path"], r["path"], r["xy"], backup_dir, stamp)
        if mine:
            L.append(f"  stage yours by name: cd {shlex.quote(x['path'])} && git add "
                     + " ".join(shlex.quote(p) for p in mine))
        if not x["dirty"]:
            L.append("  clean")
    gaps = [(x["name"], r) for x in rep["repos"] for r in x["dirty"] if r["status"] == "FINISHED_AGENT_UNCOMMITTED"]
    if gaps:
        L.append("To the orchestrator: " + "; ".join(f"{r['owner']} finished but left {n}:{r['path']} uncommitted"
                                                      for n, r in gaps))
    if rep["exit"] == 2:
        L.append("ALARM: an append-only chain was edited, deleted or cannot be verified (limit 5). Stop; do not "
                 "commit it; a correction is a new entry.")
    reply = hook_reply(rep)
    if reply:
        L.append("Reply for the hook: " + reply)
    return "\n".join(L)


# ---------------------------------------------------------------- CLI
def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--repo", action="append", default=[], help="PATH or NAME=PATH (repeatable; default: cwd)")
    ap.add_argument("--claims", help="claims JSON {label: {globs, started_utc, done}}")
    ap.add_argument("--workflow", help="workflow script: GROUPS file lists -> fix:<g>, CARDS -> build:<id>")
    ap.add_argument("--plan", help="plan file whose '### GTnnn:' '- repo:' lines give card paths (with --workflow)")
    ap.add_argument("--started", help="started_utc for workflow-parsed claims (default: the script's mtime)")
    ap.add_argument("--done", action="append", default=[], help="label finished (repeatable)")
    ap.add_argument("--me", default="me", help="your own claim label")
    ap.add_argument("--orphan-minutes", type=float, default=60.0)
    ap.add_argument("--remote", default="origin")
    ap.add_argument("--backup-dir", help="where the printed ORPHAN backups go (pass your scratchpad; default: "
                                         "<tempdir>/hook_demand_triage_backup); never inside a triaged repo")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--reply-only", action="store_true", help="print only the paragraph for the hook")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    claims: dict = {}
    if a.workflow:
        sp = Path(a.workflow)
        started = a.started or dt.datetime.fromtimestamp(sp.stat().st_mtime, dt.timezone.utc).isoformat()
        claims.update(claims_from_workflow(sp.read_text(encoding="utf-8"),
                                           Path(a.plan).read_text(encoding="utf-8") if a.plan else "", started))
    if a.claims:
        claims.update(load_claims(Path(a.claims)))
    for label in a.done:
        if label in claims:
            claims[label]["done"] = True
    repos = []
    for spec in a.repo or ["."]:
        name, _, p = spec.rpartition("=") if "=" in spec else ("", "", spec)
        path = Path(p).resolve()
        repos.append((name or path.name, path))
    rep = report(repos, claims, a.me, a.orphan_minutes, a.remote)
    if a.json:
        print(json.dumps(rep, indent=1))
    elif a.reply_only:
        print(hook_reply(rep) or "Nothing is held by a running agent.")
    else:
        print(render(rep, Path(a.backup_dir) if a.backup_dir else None))
    return rep["exit"]


# ---------------------------------------------------------------- selftest: the 2026-11-07 hook fires, replayed
GROUPS_REAL = """const GROUPS = {
  engine: { idx: [0, 1, 2], files: 'wild/expr.py, wild/kernels.py, new wild/tests/test_review_engine.py' },
  twins: { idx: [15], files: 'tools/twins.py, tools/test_twins.py (add tests; keep every existing test). tools/tests.json already registers test_twins.py' },
}
const CARDS = ['GT321','GT325']
"""
PLAN_REAL = """### GT325: the impostor judge's power is printed at the effect the card promises
- repo: tv-tests (`harness/impostors.py`, `harness/confirm_route.py`, `tests/test_impostors_power.py` (new)) · class TRUST
"""


def selftest() -> int:
    ok: list[bool] = []

    def check(name: str, cond: bool, got: object = "") -> None:
        ok.append(bool(cond))
        print(f"{'PASS' if cond else 'FAIL'} {name}" + ("" if cond else f"  got: {got}"))

    cfg = ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "init.defaultBranch=master", "-c", "commit.gpgsign=false"]
    br = "claude/serene-brown-msrm19"
    texts: list[str] = []
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)

        def g(repo: Path, *args: str) -> str:
            return subprocess.run(["git", *cfg, "-C", str(repo), *args], capture_output=True, text=True,
                                  check=True).stdout.strip()
        bare, a_, b_ = t / "origin.git", t / "a", t / "b"
        subprocess.run(["git", *cfg, "init", "-q", "--bare", str(bare)], check=True)
        subprocess.run(["git", *cfg, "clone", "-q", f"file://{bare}", str(a_)], check=True, capture_output=True)
        (a_ / "README.md").write_text("tv-tests\n", encoding="utf-8")
        (a_ / "harness").mkdir()
        (a_ / "harness/impostors.py").write_text("x = 1\n", encoding="utf-8")
        (a_ / "harness/confirm_route.py").write_text("x = 1\n", encoding="utf-8")
        (a_ / "notes.md").write_text("notes\n", encoding="utf-8")
        (a_ / "old_tool.py").write_text("x = 1\n", encoding="utf-8")
        (a_ / "hypotheses.chain.jsonl").write_text('{"n":1}\n{"n":2}\n{"n":3}\n', encoding="utf-8")
        g(a_, "add", ".")
        g(a_, "commit", "-q", "-m", "GT134: one split contract - chronological, purge and embargo, nested")
        g(a_, "push", "-q", "origin", "master")
        # tv-tests as it was: ONE shallow single-branch clone (fetch refspec maps master only)
        subprocess.run(["git", *cfg, "clone", "-q", "--depth", "1", "--single-branch", f"file://{bare}", str(b_)],
                       check=True, capture_output=True)
        # the root repo (Autotrade): plans/card_audit.py lives here, not in tv-tests (09:35:39Z: "in the root repo")
        rbare, r_ = t / "root.git", t / "root"
        subprocess.run(["git", *cfg, "init", "-q", "--bare", str(rbare)], check=True)
        subprocess.run(["git", *cfg, "clone", "-q", f"file://{rbare}", str(r_)], check=True, capture_output=True)
        (r_ / "plans").mkdir()
        (r_ / "plans/card_audit.py").write_text("x = 1\n", encoding="utf-8")
        (r_ / "plans/phase_check.py").write_text("x = 1\n", encoding="utf-8")
        g(r_, "add", ".")
        g(r_, "commit", "-q", "-m", "root")
        g(r_, "push", "-q", "origin", "master")
        c_ = t / "c"  # a full clone made now, left stale while the remote master moves on (finding: limit 0)
        subprocess.run(["git", *cfg, "clone", "-q", f"file://{bare}", str(c_)], check=True, capture_output=True)
        g(b_, "checkout", "-q", "-b", br)
        g(b_, "commit", "-q", "--allow-empty", "-m", "GT321: the look's unpublished-bar guard compares config stems")
        gt321 = g(b_, "rev-parse", "HEAD")

        def hook_count(repo: Path) -> int:
            """The real Stop hook's count: origin/<b>..HEAD when that REF resolves, else origin/HEAD..HEAD (0 when
            neither resolves). Not `HEAD --not --remotes`, which is only its signing check's scope."""
            b = g(repo, "branch", "--show-current")
            up = f"origin/{b}" if subprocess.run(["git", "-C", str(repo), "rev-parse", "--verify", "--quiet",
                                                  f"origin/{b}"], capture_output=True).returncode == 0 \
                else "origin/HEAD"
            p = subprocess.run(["git", "-C", str(repo), "rev-list", "--count", f"{up}..HEAD"], capture_output=True,
                               text=True)
            return int(p.stdout.strip() or 0) if p.returncode == 0 else 0

        hook_seen: list[tuple[str, int, int | None]] = []

        def real_hook(repo: Path, label: str) -> None:
            """Run the real hook script, if this machine has it, with git's global/system config shut out (its
            signing check reads commit.gpgsign). Records (label, modelled count, real count) for one later check."""
            if not (HOOK_SCRIPT.is_file() and shutil.which("jq") and shutil.which("bash")):
                return
            env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
            p = subprocess.run(["bash", str(HOOK_SCRIPT)], cwd=repo, input="{}", capture_output=True, text=True,
                               env=env)
            m = re.search(r"has (\d+) unpushed|There are (\d+) unpushed", p.stderr)
            real = 0 if p.returncode == 0 else (int(m.group(1) or m.group(2)) if m else None)
            hook_seen.append((label, hook_count(repo), real))
        real_hook(b_, "08:59:21Z")
        s0 = branch_status(b_)
        texts.append(json.dumps(s0))
        check("08:59:21Z, GT321 really unpushed: hook says 1, tool REAL_UNPUSHED 1",
              hook_count(b_) == 1 and s0["status"] == "REAL_UNPUSHED" and s0.get("n") == 1, (hook_count(b_), s0))
        g(b_, "push", "-q", "-u", "origin", br)            # 08:59:25Z, '* [new branch]' at 08:59:29Z
        real_hook(b_, "09:00:02Z")
        st = branch_status(b_)
        texts.append(json.dumps(st))
        check("09:00:02Z, after `push -u` under the narrow refspec: hook still says 1, @{u} resolves to nothing",
              hook_count(b_) == 1 and not st["tracking"], (hook_count(b_), st))
        check("tool: ALREADY_ON_REMOTE at the GT321 sha", st["status"] == "ALREADY_ON_REMOTE" and st["head"] == gt321,
              st)
        check("fix names the wildcard refspec and `git branch -u`",
              any("+refs/heads/*:refs/remotes/origin/*" in f for f in st["fix"])
              and any(f" branch -u origin/{br}" in f for f in st["fix"]), st["fix"])
        for f in st["fix"]:
            subprocess.run(f, shell=True, capture_output=True)  # a failing fix shows as a FAIL below
        real_hook(b_, "after the 09:00:29Z fix")
        st2 = branch_status(b_)
        check("after running the printed fix (as at 09:00:29Z): IN_SYNC, hook's count 0",
              st2["status"] == "IN_SYNC" and hook_count(b_) == 0, st2)

        # Case A: a narrow-refspec clone cuts feat from origin/master (so @{u} = origin/master), then pushes WITHOUT
        # -u: the remote has feat at HEAD, but refs/remotes/origin/feat does not exist, so the hook says
        # "1 unpushed ... no remote branch". Upstream being set must not read as IN_SYNC.
        d_ = t / "d"
        subprocess.run(["git", *cfg, "clone", "-q", "--single-branch", f"file://{bare}", str(d_)], check=True,
                       capture_output=True)
        g(d_, "checkout", "-q", "-b", "feat", "origin/master")
        g(d_, "commit", "-q", "--allow-empty", "-m", "feat work")
        g(d_, "push", "-q", "origin", "feat")
        real_hook(d_, "case A")
        sa = branch_status(d_)
        texts.append(json.dumps(sa))
        check("case A: pushed without -u, @{u}=origin/master, no origin/feat ref: hook says 1, tool "
              "ALREADY_ON_REMOTE (not IN_SYNC) with refspec + fetch + `branch -u`",
              hook_count(d_) == 1 and sa["status"] == "ALREADY_ON_REMOTE"
              and any("+refs/heads/*:refs/remotes/origin/*" in f for f in sa["fix"])
              and any(" fetch -q origin feat" in f for f in sa["fix"])
              and any(" branch -u origin/feat" in f for f in sa["fix"]), (hook_count(d_), sa))
        for f in sa["fix"]:
            subprocess.run(f, shell=True, capture_output=True)  # a failing fix shows as a FAIL below
        real_hook(d_, "case A fixed")
        sa2 = branch_status(d_)
        check("case A after the printed fix: IN_SYNC, hook's count 0", sa2["status"] == "IN_SYNC"
              and hook_count(d_) == 0, (hook_count(d_), sa2))

        g(b_, "branch", "Y", "origin/master")
        sy = branch_status(b_, "Y")
        texts.append(json.dumps(sy))
        check("branch Y equal to the remote default HEAD: EMPTY_BRANCH (AutoTradeGIT case)",
              sy["status"] == "EMPTY_BRANCH", sy)

        g(b_, "commit", "-q", "--allow-empty", "-m", "GT322: the route reads the forward log without creating it")
        s3 = branch_status(b_)
        texts.append(json.dumps(s3))
        check("an extra local commit: REAL_UNPUSHED 1", s3["status"] == "REAL_UNPUSHED" and s3.get("n") == 1, s3)

        # stale clone C: the remote master moves on; C's branch Y sits at the old master tip
        g(a_, "commit", "-q", "--allow-empty", "-m", "GT323: next master commit")
        g(a_, "push", "-q", "origin", "master")
        g(c_, "branch", "Y", "origin/master")
        sc = branch_status(c_, "Y")
        texts.append(json.dumps(sc))
        check("stale clone, Y at the old master tip (inside origin/master): EMPTY_BRANCH, not a count",
              sc["status"] == "EMPTY_BRANCH", sc)
        g(c_, "checkout", "-q", "-b", "Z", "origin/master")
        g(c_, "commit", "-q", "--allow-empty", "-m", "local work")
        sz = branch_status(c_, "Z")
        texts.append(json.dumps(sz))
        check("stale clone, one commit on top: REMOTE_MOVED 'fetch first' (no unprovable count)",
              sz["status"] == "REMOTE_MOVED" and sz.get("n") is None and any(" fetch -q origin" in f
                                                                              for f in sz["fix"]), sz)
        g(c_, "fetch", "-q", "origin")
        sz2 = branch_status(c_, "Z")
        check("after the fetch: REAL_UNPUSHED 1", sz2["status"] == "REAL_UNPUSHED" and sz2.get("n") == 1, sz2)

        # Case B: the remote branch X is at HEAD but this clone's origin/X is one commit behind (pushed from
        # another clone or worktree): the hook says "1 unpushed commit(s) on branch 'X'" until a fetch.
        g(c_, "checkout", "-q", "-b", "X")
        g(c_, "commit", "-q", "--allow-empty", "-m", "one")
        g(c_, "push", "-q", "-u", "origin", "X")
        g(c_, "commit", "-q", "--allow-empty", "-m", "two")
        g(c_, "push", "-q", "origin", "X")
        g(c_, "update-ref", "refs/remotes/origin/X", "X~1")
        real_hook(c_, "case B")
        sb = branch_status(c_)
        texts.append(json.dumps(sb))
        check("case B: stale origin/X one behind the remote: hook says 1, tool ALREADY_ON_REMOTE with a fetch line",
              hook_count(c_) == 1 and sb["status"] == "ALREADY_ON_REMOTE"
              and any(" fetch -q origin X" in f for f in sb["fix"]), (hook_count(c_), sb))
        for f in sb["fix"]:
            subprocess.run(f, shell=True, capture_output=True)  # a failing fix shows as a FAIL below
        real_hook(c_, "case B fixed")
        sb2 = branch_status(c_)
        check("case B after the printed fetch: IN_SYNC, hook's count 0", sb2["status"] == "IN_SYNC"
              and hook_count(c_) == 0, (hook_count(c_), sb2))
        if hook_seen:
            check(f"the real Stop hook agrees with the modelled count at all {len(hook_seen)} replayed points",
                  all(m == r for _, m, r in hook_seen), hook_seen)
        else:
            print(f"SKIP the real Stop hook ({HOOK_SCRIPT}, jq or bash) is not on this machine: the modelled "
                  f"count was not compared with it")

        # dirty tree in A while build agents run (09:35:30Z / 09:35:47Z)
        now = time.time()
        started = dt.datetime.fromtimestamp(now - 600, dt.timezone.utc).isoformat()
        for rp, p in ((r_, "plans/card_audit.py"), (a_, "harness/impostors.py"), (a_, "harness/confirm_route.py"),
                      (a_, "notes.md")):
            with open(rp / p, "a", encoding="utf-8") as fh:
                fh.write("y = 2\n")
        (a_ / "pytest_run.log").write_text("ok\n", encoding="utf-8")
        with open(a_ / "hypotheses.chain.jsonl", "a", encoding="utf-8") as fh:
            fh.write('{"n":4}\n')
        (a_ / "old_tool.py").write_text("x = 2\n", encoding="utf-8")
        os.utime(a_ / "old_tool.py", (now - 7200, now - 7200))
        (a_ / "harness/stray.py").write_text("z = 1\n", encoding="utf-8")   # untracked, unclaimed, 2 h old
        os.utime(a_ / "harness/stray.py", (now - 7200, now - 7200))
        bk = t / "scratchpad"                                              # outside every triaged repo
        # GT331 (running) claims what it really changed, plans/phase_check.py in the root repo; no card claims
        # plans/card_audit.py (phase3_results.json), so it must come out unclaimed, never RUNNING_AGENT
        claims = {"build:GT331": {"globs": ["root:plans/phase_check.py"], "started_utc": started, "done": False},
                  "build:GT325": {"globs": ["harness/impostors.py", "harness/confirm_route.py"],
                                  "started_utc": started, "done": False},
                  "build:GT321": {"globs": ["harness/confirm_route.py"], "started_utc": started, "done": True},
                  "fix:docs": {"globs": ["*.md"], "started_utc": started, "done": False},
                  "me": {"globs": ["notes.md"], "started_utc": started, "done": False}}
        rep = report([("root", r_), ("tv-tests", a_)], claims, "me", 60, now=now)
        txt = render(rep, bk)
        texts.append(txt)
        rby = {r["path"]: r for r in rep["repos"][0]["dirty"]}
        by = {r["path"]: r for r in rep["repos"][1]["dirty"]}
        check("09:35Z: tv-tests impostors.py and confirm_route.py are RUNNING_AGENT build:GT325; root "
              "card_audit.py is UNCLAIMED_RECENT (no card claims it)",
              [(by[p]["status"], by[p]["owner"]) for p in ("harness/impostors.py", "harness/confirm_route.py")]
              == [("RUNNING_AGENT", "build:GT325")] * 2
              and (rby["plans/card_audit.py"]["status"], rby["plans/card_audit.py"]["owner"])
              == ("UNCLAIMED_RECENT", None), (rby, by))
        check("identical glob: running build:GT325 beats done build:GT321 for confirm_route.py",
              by["harness/confirm_route.py"]["owner"] == "build:GT325", by["harness/confirm_route.py"])
        check("no `git add` printed for a running agent's file",
              not any(("git add" in ln and ("card_audit" in ln or "impostors" in ln or "confirm_route" in ln))
                      for ln in txt.splitlines()), txt)
        check("notes.md claimed by me: MINE_DONE with `git add notes.md`",
              by["notes.md"]["status"] == "MINE_DONE" and "git add notes.md" in txt, txt)
        check("chain with one appended line: CHAIN_APPEND +1",
              by["hypotheses.chain.jsonl"]["status"] == "CHAIN_APPEND"
              and by["hypotheses.chain.jsonl"]["detail"].startswith("+1"), by["hypotheses.chain.jsonl"])
        check("unclaimed file 2 h old: ORPHAN with a patch backup line",
              by["old_tool.py"]["status"] == "ORPHAN" and "diff HEAD -- old_tool.py > " in txt,
              by["old_tool.py"])
        bl = [ln for ln in txt.splitlines() if "backup first:" in ln]
        check("10(d): both ORPHAN backups (tracked patch, untracked copy) go under --backup-dir, one file each, none "
              "into the repo", by["harness/stray.py"]["status"] == "ORPHAN" and len(bl) == 2
              and all(str(bk.resolve()) in ln for ln in bl) and "old_tool.py.patch" in txt
              and f"cp --parents harness/stray.py {bk.resolve()}" in txt and "WARNING" not in txt, bl)
        check("a --backup-dir inside the repo is warned about",
              "WARNING: --backup-dir" in render(rep, a_ / "bk"), "")
        check("untracked pytest_run.log: UNTRACKED_SCRATCH", by["pytest_run.log"]["status"] == "UNTRACKED_SCRATCH",
              by["pytest_run.log"])
        reply = hook_reply(rep)
        check("one-paragraph hook reply names build:GT325 and does not pass card_audit.py off as an agent's",
              "build:GT325" in reply and "card_audit" not in reply and "\n" not in reply, reply)
        rep_late = report([("root", r_)], {k: dict(v, done=True) for k, v in claims.items()}, "me", 60,
                          now=now + 97 * 60)
        txt_late = render(rep_late, bk)
        texts.append(txt_late)
        late = {r["path"]: r for r in rep_late["repos"][0]["dirty"]}["plans/card_audit.py"]
        check("11:12Z, every build done, card_audit.py still dirty: ORPHAN with a backup line under --backup-dir",
              late["status"] == "ORPHAN" and f"{bk.resolve()}" in txt_late
              and "diff HEAD -- plans/card_audit.py > " in txt_late, late)

        claims["build:GT325"]["done"] = True
        rep2 = report([("tv-tests", a_)], claims, "me", 60, now=now)
        txt2 = render(rep2, bk)
        texts.append(txt2)
        by2 = {r["path"]: r for r in rep2["repos"][0]["dirty"]}
        check("GT325 marked done with no commit: FINISHED_AGENT_UNCOMMITTED, reported to the orchestrator",
              by2["harness/impostors.py"]["status"] == "FINISHED_AGENT_UNCOMMITTED"
              and "build:GT325 finished but left tv-tests:harness/impostors.py" in txt2, by2["harness/impostors.py"])

        (a_ / "hypotheses.chain.jsonl").write_text('{"n":1}\n{"n":2,"edited":true}\n{"n":3}\n{"n":4}\n',
                                                   encoding="utf-8")
        rep3 = report([("tv-tests", a_)], claims, "me", 60, now=now)
        texts.append(render(rep3, bk))
        by3 = {r["path"]: r for r in rep3["repos"][0]["dirty"]}
        check("chain with an edited middle line: CHAIN_EDITED at line 2, exit 2",
              by3["hypotheses.chain.jsonl"]["status"] == "CHAIN_EDITED" and "line 2" in
              by3["hypotheses.chain.jsonl"]["detail"] and rep3["exit"] == 2, by3["hypotheses.chain.jsonl"])

        ch = a_ / "hypotheses.chain.jsonl"
        g(a_, "add", "hypotheses.chain.jsonl")                       # the edited copy is now STAGED
        ch.write_text('{"n":1}\n{"n":2}\n{"n":3}\n{"n":4}\n', encoding="utf-8")   # disk = HEAD + 1 append
        rep4 = report([("tv-tests", a_)], claims, "me", 60, now=now)
        texts.append(render(rep4, bk))
        r4 = {r["path"]: r for r in rep4["repos"][0]["dirty"]}["hypotheses.chain.jsonl"]
        check("staged edit under an append-only disk copy ([MM]): CHAIN_EDITED in the index copy, exit 2",
              r4["xy"] == "MM" and r4["status"] == "CHAIN_EDITED" and "index" in r4["detail"]
              and rep4["exit"] == 2, r4)
        g(a_, "reset", "-q", "--", "hypotheses.chain.jsonl")
        ch.unlink()
        (a_ / "old_tool.py").unlink()
        rep5 = report([("tv-tests", a_)], claims, "me", 60, now=now)
        txt5 = render(rep5, bk)
        texts.append(txt5)
        by5 = {r["path"]: r for r in rep5["repos"][0]["dirty"]}
        check("deleted tracked chain ([ D]): CHAIN_EDITED 'deleted', exit 2",
              by5["hypotheses.chain.jsonl"]["status"] == "CHAIN_EDITED"
              and "deleted" in by5["hypotheses.chain.jsonl"]["detail"] and rep5["exit"] == 2,
              by5["hypotheses.chain.jsonl"])
        check("deleted unclaimed tracked file: UNCLAIMED_DELETED with a backup line, not UNCLAIMED_RECENT",
              by5["old_tool.py"]["status"] == "UNCLAIMED_DELETED" and "diff HEAD -- old_tool.py > " in txt5,
              by5["old_tool.py"])

        # Case C: a staged `git mv` of a tracked chain removes it from the index just like a staged delete
        g(a_, "checkout", "-q", "--", "hypotheses.chain.jsonl")
        for dest in ("renamed.chain.jsonl", "h.bak"):
            g(a_, "mv", "hypotheses.chain.jsonl", dest)
            rep6 = report([("tv-tests", a_)], claims, "me", 60, now=now)
            texts.append(render(rep6, bk))
            by6 = {r["path"]: r for r in rep6["repos"][0]["dirty"]}
            r6 = by6.get("hypotheses.chain.jsonl", {})
            check(f"case C: staged `git mv` of the chain to {dest} ([R]): CHAIN_EDITED on the old path, exit 2",
                  r6.get("status") == "CHAIN_EDITED" and "renamed" in r6.get("detail", "") and rep6["exit"] == 2,
                  rep6["repos"][0]["dirty"])
            g(a_, "mv", dest, "hypotheses.chain.jsonl")

        wf = claims_from_workflow(GROUPS_REAL, PLAN_REAL, started, done=("build:GT321",))
        check("workflow parse: GROUPS -> fix:engine/fix:twins file lists, CARDS -> build:GT325 from its repo line",
              wf["fix:engine"]["globs"] == ["wild/expr.py", "wild/kernels.py", "wild/tests/test_review_engine.py"]
              and wf["fix:twins"]["globs"][:3] == ["tools/twins.py", "tools/test_twins.py", "tools/tests.json"]
              and wf["build:GT325"]["globs"] == ["harness/impostors.py", "harness/confirm_route.py",
                                                 "tests/test_impostors_power.py"]
              and wf["build:GT321"]["done"] and wf["build:GT321"]["globs"] == [], wf)

    allout = "\n".join(texts)
    check("no output ever contains '-A'", "-A" not in allout, [ln for ln in allout.splitlines() if "-A" in ln])
    print(f"selftest {sum(ok)}/{len(ok)}")
    return 0 if all(ok) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
