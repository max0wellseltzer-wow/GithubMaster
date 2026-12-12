"""Gate every "it is NOT in git history" claim on the clone actually holding that history.

A shallow, single-branch or half-fetched clone, or an empty submodule folder, cannot prove that a commit is absent.
On 2026-11-07 (cloud session 012R3CnZ) a fresh tv-blend clone was shallow (`--is-shallow-repository` true) with one
remote branch; `git log --all | grep -E "GT45|GT48"` printed nothing, and the 0322 handoff told the next session to
build GT45 and GT48. After `git fetch --unshallow` and the wildcard refspec: 64 commits on HEAD (66 across all
branches), 6 remote branches, and tv-blend 71fa51e "GT45 + GT47 + GT48: ..." (2026-10-19) - landed for 19 days. The
root's GT123 is 1e6f407d.

    python history_depth_gate.py --root /home/user/Autotrade              # one status per repo
    python history_depth_gate.py --root /home/user/Autotrade --grep GT45 GT123
    python history_depth_gate.py --root R --wrap python3 plans/card_audit.py --waves
    python history_depth_gate.py --root R --plan                           # prints fetch commands; runs nothing
    python history_depth_gate.py --lint plans                              # history reads with no shallow guard
    python history_depth_gate.py --selftest

Repo status: FULL, or any of SHALLOW commits=N oldest=sha@date (the oldest shallow boundary), HISTORY_UNREADABLE
(`git rev-list --all` fails: commits missing with no shallow flag, or git failed or timed out), GRAFTED (info/grafts),
REPLACED n (refs under refs/replace or GIT_REPLACE_REF_BASE), SINGLE_BRANCH, REFS_MISSING n (an origin head that no
local ref reaches: object missing, or only in FETCH_HEAD or an alternates store, or a stale tracking ref), TAGS_MISSING
n (the same for origin's tags), REFS_UNCHECKED (--no-remote: nothing compared, so no absence is proven), BEHIND n
origin/<default> (HEAD lacks commits of the default branch ls-remote names, so a counter reading `git log HEAD` misses
them), BEHIND_UNCHECKED, DEFAULT_UNKNOWN, NO_REMOTE_HEADS, NO_ORIGIN, REMOTE_UNREACHABLE, GIT_ERROR x, EMPTY, MISSING,
and under --wrap UNRESOLVED. --grep: FOUND sha@branch only for a commit SUBJECT that records a GT or H-A..H-G card as
landed (card_audit.py's rules: 'GT45 + GT48: ...', 'GT196 landed', 'Block C landed: GT117-GT123'; a range is expanded
and shown as 'in range'), searched in the card's own repos before root, oldest first; MENTIONED sha@branch when
commits only name the id (in a body, a range, a non-landing subject), followed by the landing's absence status;
ABSENT_PROVEN only with --root at a root that has a .gitmodules (card_audit pools the root and every submodule) and no
repo hiding commits (BEHIND does not, --all sees origin/*); else ABSENT_UNPROVEN repo:reason, where a repo nobody
checked is repo:NOT_CHECKED and a git log that failed is repo:LOG_FAILED. One ABSENT_UNPROVEN makes the verdict
UNREPRESENTATIVE (limit 0). Subjects are git's %s, as card_audit reads them. An id not written as the plan writes it
(gt45, GT045, GT7, h-c) prints NONCANONICAL_ID (UNREPRESENTATIVE). A commit id (7 to 40 hex digits) is compared as an
id: FOUND as the commit itself, UNREACHABLE, AMBIGUOUS, or 'no such commit' with the absence status. Any other PAT (a
regex, or an id such as O5 or D187 that card_audit records no landing for) prints MATCHED, never FOUND; one that does
not compile prints BAD_PATTERN (UNREPRESENTATIVE). --wrap also checks every `--git DIR` in the wrapped argv, every
checkout a card_audit.py (run as a path or `-m plans.card_audit`) reads from its own root, and the checkout each --repo
NAME shadows under --root. Every card depends on every repo (card_audit pools all their subjects), and while any repo
is not FULL the --wrap verdict is UNREPRESENTATIVE, whatever the tool printed. Exit 0 when every repo is FULL / the
verdict is REPRESENTATIVE (report, --plan, --grep, --wrap alike), 2 when not, 3 when the --wrap command exits non-zero
or cannot start (VERDICT WRAPPED_FAILED, whatever the clones), 1 lint findings or selftest failure. Read-only except
under --selftest (temp dir). Stdlib + git CLI.
"""
from __future__ import annotations

import argparse
import ast
import contextlib
import io
import os
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

WILDCARD = "+refs/heads/*:refs/remotes/origin/*"
PLAIN_FOLDERS = {"lens", "forge", "desk", "exec"}                 # plain folders of the root repo, not submodules
ALIASES = {"harness": "tv-tests", "tests": "tv-tests", "root": "root"}
REPO_WORD = re.compile(r"\b(root|harness|quality-kit|(?:tv-)?(?:core|screener|harvest|ledger|forward|tests|lab|guard"
                       r"|shapes|blend|lens|forge|desk|exec))\b")
HISTORY_ARGS = {"log", "rev-list", "merge-base", "--contains", "--is-ancestor"}
HISTORY_STR = re.compile(r"\bgit\s+(?:-C\s+\S+\s+)?(?:log|rev-list|merge-base|branch\b.*--contains)")
NOTES: dict[str, str] = {}
GUARD = re.compile(r"is-shallow-repository|\.git/shallow")      # in a code string (never a comment or docstring)
SHELL_CALLS = {"run", "Popen", "popen", "system", "check_output", "check_call", "call", "getoutput",
               "getstatusoutput"}
GUARD_CALL = re.compile(r"is_shallow")                          # or a call to a helper of that name
HEADLINE = re.compile(r"\b(open cards \d+|WAVES \d+, cards \d+|LANDED_ON_RECORD \d+|INCONSISTENCIES \d+)")


def git(repo: Path, *args: str, timeout: int = 120, stdin: str | None = None) -> subprocess.CompletedProcess:
    """Never raises: a git that cannot start or times out comes back as returncode 124, which callers must read as
    a failure (limit 0: an empty stdout from a failed git is no evidence of an empty history)."""
    try:
        return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=timeout, input=stdin,
                              env={**os.environ, "GIT_NO_LAZY_FETCH": "1"})   # a partial clone never fetches here
    except (OSError, subprocess.TimeoutExpired) as e:
        return subprocess.CompletedProcess(args, 124, "", str(e))


# ---------------------------------------------------------------- where each repo is, and how much of it is here
def resolve(root: Path | None, name: str, explicit: dict[str, Path]) -> Path:
    """A named repo's checkout: an explicit --repo, the root, root/<name> with a .git, else a sibling clone
    '<anything>-<name>' (card_audit.py's cloud layout), else root/<name> as it is (EMPTY or MISSING)."""
    if name in explicit:
        return explicit[name]
    if name == "root" or root is None:
        return root or Path(name)
    inside = root / name
    if (inside / ".git").exists():
        return inside
    for d in sorted(p for p in root.parent.iterdir() if p.is_dir() and p != root):
        if d.name.lower().endswith("-" + name.lower()) and (d / ".git").exists():
            return d
    return inside


def unseen_tips(path: Path, shas: list[str]) -> list[str]:
    """The shas `git log --all` here cannot read: the object is missing, or no local ref holds it (an object that
    only came in through FETCH_HEAD, an alternates store as `clone --shared` or `--reference` leave, or a stale
    tracking ref whose name still exists). A ref of the same name proves nothing on its own."""
    shas = list(dict.fromkeys(shas))
    if not shas:
        return []
    refs = git(path, "for-each-ref", "--format=%(objectname) %(*objectname)")
    chk = git(path, "cat-file", "--batch-check=%(objectname) %(objecttype)", stdin="\n".join(shas) + "\n")
    if refs.returncode or chk.returncode:
        return shas                                  # cannot tell: count every tip as unseen (limit 0)
    tips = set(refs.stdout.split())
    kind = dict(line.split()[:2] for line in chk.stdout.splitlines() if len(line.split()) >= 2)
    out = []
    for sha in shas:
        if sha in tips:
            continue                                 # a local ref (or a tag's peeled target) is this very commit
        if kind.get(sha, "missing") == "missing":    # not in this clone's object store
            out.append(sha)
        elif kind[sha] == "commit" and not git(path, "for-each-ref", "--count=1", "--contains", sha).stdout.strip():
            out.append(sha)                          # the object is here, but no ref reaches it
    return out


def replace_bases() -> list[str]:
    """refs/replace/, plus the base GIT_REPLACE_REF_BASE names: git honours replace refs under either."""
    env = os.environ.get("GIT_REPLACE_REF_BASE", "").strip()
    return list(dict.fromkeys(["refs/replace/", *([env] if env else [])]))


def status(path: Path, remote_check: bool = True) -> list[str]:
    """[] means FULL. Otherwise the reasons this clone cannot prove a commit absent."""
    if not path.exists():
        return ["MISSING"]
    if not (path / ".git").exists() or git(path, "rev-parse", "--verify", "--quiet", "HEAD").returncode:
        return ["EMPTY"]                                     # an uninitialised submodule folder, or no commit at all
    out: list[str] = []
    if git(path, "rev-parse", "--is-shallow-repository").stdout.strip() != "false":
        n = git(path, "rev-list", "--count", "HEAD").stdout.strip() or "?"
        rows = [x.split() for x in git(path, "log", "--max-parents=0", "--format=%ct %h %cs", "HEAD").stdout
                .splitlines() if len(x.split()) == 3 and x.split()[0].isdigit()]
        oldest = min(rows, key=lambda x: int(x[0])) if rows else ["", "?", "?"]   # git lists the NEWEST first
        out.append(f"SHALLOW commits={n} oldest={oldest[1]}@{oldest[2]}")
    if git(path, "rev-list", "--all", "--quiet", timeout=600).returncode:
        out.append("HISTORY_UNREADABLE")             # commits missing with no shallow flag, or git failed or timed out
    gp = git(path, "rev-parse", "--git-path", "info/grafts")       # relative to path, or absolute
    grafts = path / gp.stdout.strip() if not gp.returncode and gp.stdout.strip() else None
    if grafts is None:
        out.append("GIT_ERROR grafts")
    elif grafts.is_file() and grafts.read_text(encoding="utf-8", errors="replace").strip():
        out.append("GRAFTED")                        # info/grafts cuts history, and --is-shallow-repository says false
    rep = git(path, "for-each-ref", "--format=%(refname)", *replace_bases())
    if rep.returncode:
        out.append("GIT_ERROR replace")
    elif rep.stdout.split():
        out.append(f"REPLACED {len(rep.stdout.split())}")   # a replace ref can stand a parentless commit in
    specs = git(path, "config", "--get-all", "remote.origin.fetch").stdout.split()
    if not git(path, "remote").stdout.split().count("origin"):
        return out + ["NO_ORIGIN"]
    narrow = not any(s.lstrip("+") == WILDCARD.lstrip("+") for s in specs)
    if not remote_check:                             # --no-remote: origin may have moved on since the last fetch
        if narrow:
            out.append("SINGLE_BRANCH")
        out.append("REFS_UNCHECKED")
        return out + behind(path, local_default(path))
    ls = git(path, "ls-remote", "--symref", "origin", timeout=60)
    if ls.returncode:
        return out + ["REMOTE_UNREACHABLE"]
    heads: dict[str, str] = {}
    tags: dict[str, str] = {}
    sym = ""
    for line in ls.stdout.splitlines():
        left, _, ref = line.partition("\t")
        if left.startswith("ref: ") and ref == "HEAD":
            sym = left[5:].removeprefix("refs/heads/")
        elif ref.startswith("refs/heads/"):
            heads[ref[11:]] = left
        elif ref.startswith("refs/tags/"):
            name = ref[10:]
            if name.endswith("^{}"):
                tags[name[:-3]] = left               # an annotated tag: the commit it points at
            else:
                tags.setdefault(name, left)
    if not heads:                                    # an empty or new origin vouches for nothing
        return out + ["NO_REMOTE_HEADS"]
    miss = unseen_tips(path, list(heads.values()))
    if narrow and not miss:                          # fetched by hand with an explicit refspec: proof holds today
        NOTES[str(path)] = f"narrow fetch refspec, but all {len(heads)} heads are here now"
        narrow = False
    if narrow:
        out.append("SINGLE_BRANCH")
    if miss:
        out.append(f"REFS_MISSING {len(miss)}")
    tmiss = unseen_tips(path, list(tags.values()))
    if tmiss:                                        # a landing kept only under a tag: plain fetch does not follow it
        out.append(f"TAGS_MISSING {len(tmiss)}")
    name = sym if sym in heads else next(iter(heads)) if len(heads) == 1 else ""
    if not name:
        return out + ["DEFAULT_UNKNOWN"]
    if heads[name] in miss:
        return out                                   # REFS_MISSING already says it; re-run after the fetch
    track = git(path, "rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{name}^{{commit}}").stdout.strip()
    return out + behind(path, (f"origin/{name}" if track == heads[name] else heads[name][:12], heads[name]))


def local_default(path: Path) -> tuple[str, str] | None:
    """--no-remote: origin's default branch as this clone last saw it (origin/HEAD only when it still resolves)."""
    for ref in ("refs/remotes/origin/HEAD", "refs/remotes/origin/main", "refs/remotes/origin/master"):
        sha = git(path, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}").stdout.strip()
        if sha:
            short = git(path, "rev-parse", "--abbrev-ref", ref).stdout.strip() or ref.removeprefix("refs/remotes/")
            return short, sha
    return None


def behind(path: Path, dflt: tuple[str, str] | None) -> list[str]:
    """BEHIND n <label> when HEAD lacks commits of origin's default branch (a counter reading `git log HEAD` misses
    them); a status, never silence, when the branch cannot be named or the count fails."""
    if dflt is None:
        return ["DEFAULT_UNKNOWN"]
    label, sha = dflt
    r = git(path, "rev-list", "--count", f"HEAD..{sha}")
    n = r.stdout.strip()
    if r.returncode or not n.isdigit():
        return ["BEHIND_UNCHECKED"]
    return [f"BEHIND {n} {label}"] if int(n) else []


def reason(st: list[str]) -> str:
    return "+".join(s.split()[0] if s.startswith("SHALLOW") else "=".join(s.split()[:2]) if s.startswith("BEHIND")
                    else s.replace(" ", "=") for s in st) or "FULL"


def hides(st: list[str]) -> list[str]:
    """The statuses that can hide a commit from `git log --all`. BEHIND, BEHIND_UNCHECKED and DEFAULT_UNKNOWN cannot:
    they are about what HEAD holds, and every head and tag is already checked to be reachable from a ref."""
    return [s for s in st if not s.startswith(("BEHIND", "DEFAULT_UNKNOWN"))]


# ---------------------------------------------------------------- the plan's cards and their repos
def submodules(root: Path | None) -> list[str]:
    f = root / ".gitmodules" if root else None
    return re.findall(r"^\s*path = (\S+)", f.read_text(encoding="utf-8"), re.M) if f and f.is_file() else []


def norm(word: str) -> str:
    w = ALIASES.get(word, word)
    bare = w.removeprefix("tv-")
    if w == "root" or bare in PLAIN_FOLDERS:
        return "root"
    return w if w in ("tv-tests", "quality-kit") else "tv-" + bare


def card_repos(plan_text: str) -> dict[str, set[str]]:
    """GTnnn -> the repos its '- repo:' line names (plus root, where the plan's own records live)."""
    out: dict[str, set[str]] = {}
    for sec in re.split(r"^(?=### GT\d+)", plan_text, flags=re.M):
        m = re.match(r"### (GT\d+)", sec)
        if not m:
            continue
        line = re.search(r"^- repo: ([^\n]*)", sec, re.M)
        names = {norm(w) for w in REPO_WORD.findall(line.group(1).split(" · ")[0])} if line else set()
        out[m.group(1)] = names | {"root"} if names else set()          # empty: could have landed anywhere
    return out


# ---------------------------------------------------------------- --grep
def in_ranges(msg: str, prefix: str, n: int) -> list[str]:
    """The ranges in msg that cover prefix+n, exactly as card_audit.card_ids reads them: 'GT117-GT123' on word
    boundaries (no en dash, no bare upper end 'GT117-123', no spaces), so FOUND never goes wider than the counter."""
    p = re.escape(prefix)
    return [m.group(0) for m in re.finditer(rf"\b{p}(\d+)-{p}(\d+)\b", msg)
            if int(m.group(1)) <= n <= int(m.group(2))]


# card_audit.py's landing rules for a commit SUBJECT (its _PREFIX, near_landed and "built: ids" clause), copied so
# this tool stays standalone: "GT88: ...", "GT45 + GT47 + GT48: ...", "GT196 landed", "Block C landed: GT117-GT123"
_WORD = re.compile(r"\b(?:landed|built|LANDED|BUILT|Landed|Built)\b")
_NEGATED = re.compile(r"\b(?:not|never|nothing|no|until|unless|before|yet to be)\s*(?:yet\s*)?(?:been\s*)?\W*$", re.I)
_PARTIAL = re.compile(r"\b(?:part|half|halves|side)\b", re.I)
_PREFIX = re.compile(r"^(?:O\d+ \()?((?:GT\d+|H-[A-G])(?:(?: \+ |, )(?:GT\d+|H-[A-G]))*)\)?(?: fix)?: ")


def names(text: str, prefix: str, n: int | None, rx: re.Pattern) -> str | None:
    """'' when text names the id literally, ' (in range R)' when only inside a range, None when not at all."""
    if rx.search(text):
        return ""
    r = in_ranges(text, prefix, n) if n is not None else []         # H-A..H-G ids have no ranges
    return f" (in range {r[0]})" if r else None


def landing(subject: str, prefix: str, n: int | None, rx: re.Pattern) -> str | None:
    """How the subject records the card as built/landed ('' or ' (in range R)'), or None when it does not."""
    m = _PREFIX.match(subject)
    if m and (how := names(m.group(1), prefix, n, rx)) is not None:
        return how
    for clause in subject.split(";"):
        for part in re.split(r"[.|]", clause):
            for mm in rx.finditer(part):
                tail = part[mm.end():mm.end() + 100]
                w = _WORD.search(tail[:46])
                if w and not _NEGATED.search(tail[:w.start()]) and not _PARTIAL.search(tail[:w.start()]):
                    return ""
        head, colon, rest = clause.partition(":")
        if colon and "GT" not in head and (w := _WORD.search(head)) and not _NEGATED.search(head[:w.start()]):
            if (how := names(rest, prefix, n, rx)) is not None:
                return how
    return None


def commit_id(repos: dict[str, Path], sts: dict[str, list[str]], sha: str, logs: dict, where, absent
              ) -> tuple[str, bool]:
    """--grep for a commit id (7 to 40 hex digits): FOUND when a checked repo holds that commit and a ref reaches
    it; UNREACHABLE when the object is here but no ref holds it; AMBIGUOUS when the prefix names several commits;
    else MENTIONED (only quoted in a message) and the absence status. Never matched as message text."""
    hits, loose = [], []
    for n, p in repos.items():
        if any(s in ("EMPTY", "MISSING") for s in sts[n]):
            continue
        cands = git(p, "rev-parse", "--disambiguate=" + sha).stdout.split() if len(sha) < 40 else [sha]
        for full in cands:
            if git(p, "cat-file", "-t", full).stdout.strip() != "commit":
                continue
            reach = git(p, "for-each-ref", "--count=1", "--contains", full).stdout.strip()
            (hits if reach else loose).append((n, full))
    if len({f for _, f in hits}) > 1:
        return f"AMBIGUOUS {', '.join(sorted({f[:12] for _, f in hits}))} (give more digits)", False
    if hits:
        n, full = hits[0]
        subject = git(repos[n], "log", "-1", "--format=%s", full).stdout.strip()
        return f"FOUND {where(n, full)} (the commit itself, {n}) {subject[:70]}", True
    if loose:
        n, full = loose[0]
        return (f"UNREACHABLE {full[:7]} ({n}): the object is here but no ref holds it, so it is in no history "
                f"this clone can show"), False
    text, proven = absent(sha)
    said = [(n, h) for n, rows in logs.items() for h, _, msg in rows if sha in msg.lower()]
    if said:
        n, h = said[0]
        more = f" +{len(said) - 1} more" if len(said) > 1 else ""
        return f"MENTIONED {where(n, h)} ({n}){more}; no such commit: {text}", proven
    return f"no such commit: {text}", proven


def grep(repos: dict[str, Path], sts: dict[str, list[str]], pats: list[str],
         cards: dict[str, set[str]] | None = None, *, scope: str) -> tuple[list[str], bool]:
    """FOUND only for a commit whose subject records the card as landed (card_audit.py's rules): the card's own
    repos first, root after, the oldest such commit. A commit that only mentions the id (in its body, inside a
    range, in a non-landing subject) is MENTIONED, and the landing is then still ABSENT_PROVEN or ABSENT_UNPROVEN.
    scope: '' when the repos are the whole set card_audit.py pools (--root with a .gitmodules: the root, every
    submodule, every repo a card names); else the part of that set nobody checked, as 'name:NOT_CHECKED (why)'. A
    landing may sit there, so no absence is then ABSENT_PROVEN (limit 0)."""
    logs: dict[str, list[tuple[str, str, str]]] = {}
    failed: list[str] = []
    for name, p in repos.items():
        if not any(s in ("EMPTY", "MISSING") for s in sts[name]):
            # %s, as card_audit.git_subjects reads it: git joins the whole first paragraph onto one line, so a
            # landing wrapped onto a second line with no blank line ('Block C landed:\nGT117-GT123') still counts
            r = git(p, "log", "--all", "--format=%H%x00%s%x00%B%x01", timeout=600)
            logs[name] = [tuple(c.strip("\n").split("\x00", 2)) for c in r.stdout.split("\x01")
                          if c.count("\x00") >= 2]
            if r.returncode:                         # a failed or timed-out log is no empty history (limit 0)
                failed.append(f"{name}:LOG_FAILED(exit {r.returncode})")

    def where(n: str, sha: str) -> str:
        br = git(repos[n], "branch", "-a", "--contains", sha, "--format=%(refname:short)").stdout.split()
        br = sorted(br, key=lambda b: (not b.endswith(("/master", "/main")), b)) or \
            ["tag:" + t for t in git(repos[n], "tag", "--contains", sha).stdout.split()]
        return f"{sha[:7]}@{br[0] if br else '?'}"

    lines, ok = [], True
    hidden = [f"{n}:{reason(hides(s))}" for n, s in sts.items() if hides(s)] + failed

    def unseen(pat: str) -> list[str]:
        """The repos the absence proof lacks: the card's own repos not checked, and without --root the rest of
        the set card_audit.py pools (root and every submodule), which the gate cannot name."""
        own = sorted(set((cards or {}).get(pat, ())) - set(repos))
        return [f"{n}:NOT_CHECKED" for n in own] + ([scope] if scope else [])

    def absent(pat: str) -> tuple[str, bool]:
        bad = hidden + unseen(pat)
        return ((f"ABSENT_UNPROVEN {', '.join(bad)}", False) if bad else
                (f"ABSENT_PROVEN in {', '.join(repos)} (every head fetched, no shallow boundary)", True))
    for pat in pats:
        if re.fullmatch(r"[0-9a-fA-F]{7,40}", pat):   # a commit id: compared as an id, never as message text
            text, good = commit_id(repos, sts, pat.lower(), logs, where, absent)
            ok = ok and good
            lines.append(f"{pat}: {text}")
            continue
        gm, hm = re.fullmatch(r"(?i)gt(\d+)", pat), re.fullmatch(r"(?i)h-([a-g])", pat)
        canon = f"GT{int(gm.group(1)):02d}" if gm else f"H-{hm.group(1).upper()}" if hm else pat
        if canon != pat:                             # git log is case- and digit-exact: gt45 or GT045 never meets GT45
            ok = False
            lines.append(f"{pat}: NONCANONICAL_ID (write it as the plan does: {canon}; not searched)")
            continue
        idm = re.fullmatch(r"(GT)(\d+)", pat)        # card_audit records landings for GT and H-A..H-G ids alone
        hid = re.fullmatch(r"H-[A-G]", pat)          # card_audit's H-A..H-G ids: no digits, no ranges
        other = re.fullmatch(r"[A-Za-z][A-Za-z-]*\d+", pat)   # O5, D187: searched as a word, MATCHED at most
        try:                                         # an id on word boundaries, as card_audit's _ID: not _GT45, GT45a
            rx = re.compile(rf"\b{re.escape(pat)}\b" if idm or hid or other else pat)
        except re.error as e:                        # limit 0: a status, never a traceback or a silent pass
            ok = False
            lines.append(f"{pat}: BAD_PATTERN ({e})")
            continue
        if not (idm or hid):                         # a free pattern or another id has no landing form: MATCHED
            hit = next(((n, sha, sub) for n, rows in logs.items() for sha, sub, msg in rows if rx.search(msg)), None)
            if hit:
                lines.append(f"{pat}: MATCHED {where(hit[0], hit[1])} ({hit[0]}) {hit[2][:70]}")
                continue
            text, proven = absent(pat)
            ok = ok and proven
            lines.append(f"{pat}: {text}")
            continue
        pre, num = (idm.group(1), int(idm.group(2))) if idm else ("H-", None)
        own = sorted(logs, key=lambda n: (n not in (cards or {}).get(pat, ()) or n == "root", n == "root"))
        land, said = None, []
        for n in own:
            for sha, subject, msg in reversed(logs[n]):  # oldest first: the card's landing, not a later mention
                how = landing(subject, pre, num, rx)
                if how is not None and land is None:
                    land = (n, sha, subject, how)
                elif how is None and (h := names(msg, pre, num, rx)) is not None:
                    said.append((n, sha, subject, h))
            if land:
                break
        if land:
            n, sha, subject, how = land
            lines.append(f"{pat}: FOUND {where(n, sha)}{how} ({n}) {subject[:70]}")
            continue
        text, proven = absent(pat)
        ok = ok and proven
        if said:
            n, sha, subject, how = said[-1]          # the newest mention
            more = f" +{len(said) - 1} more" if len(said) > 1 else ""
            lines.append(f"{pat}: MENTIONED {where(n, sha)}{how} ({n}) {subject[:60]}{more}; no landing commit: {text}")
        else:
            lines.append(f"{pat}: {text}")
    lines.append(f"VERDICT {'REPRESENTATIVE' if ok else 'UNREPRESENTATIVE (limit 0: report a status, not a count)'}")
    return lines, ok


# ---------------------------------------------------------------- --wrap
CARD_ID = re.compile(r"\b(?:GT\d+|H-[A-G])\b")                  # card_audit's _ID: GT ids and its H-A..H-G ids


def wrap(cmd: list[str], every: list[str], sts: dict[str, list[str]], cwd: Path | None) -> tuple[list[str], int]:
    """Every card depends on every repo in `every` (the gate's repos plus the wrapped tool's own --git DIRs and own
    root, see wrapped_repos): card_audit pools the commit subjects of all the repos it reads, so a card's landing may
    sit in any of them, whatever its '- repo:' line says. While one of them is not FULL, every OPEN/NOT_BUILT id is
    UNASSESSED and the verdict is UNREPRESENTATIVE, whether or not the tool printed an id the gate could tag (a
    headline alone, 'open cards 7', is a count the missing history can change). Returns the tagged lines and the
    gate's exit: 0 REPRESENTATIVE, 2 UNREPRESENTATIVE, 3 WRAPPED_FAILED (the wrapped command exited non-zero or could
    not start, so its output is no clean count, whatever the clones)."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd, encoding="utf-8", errors="replace")
    except OSError as e:                             # no such command, not executable
        r = subprocess.CompletedProcess(cmd, 127, "", f"could not start {shlex.join(cmd)}: {e}")
    bad = ",".join(f"{n}:{reason(sts[n])}" for n in dict.fromkeys(every) if sts.get(n))
    before, after, unassessed = set(), set(), {}
    out, claimed = [], []
    for line in (r.stdout + r.stderr).splitlines():
        claimed += HEADLINE.findall(line)
        ids = CARD_ID.findall(line)
        claim = re.search(r"\b(OPEN|NOT_BUILT)\b", line)
        listing = re.match(r"\s*(wave \w+ \(\d+\):|phase \d+: \d+ open|CRITICAL_PATH\b|unlocks the most:)", line)
        if ids and (claim or listing):
            for c in dict.fromkeys(ids):
                before.add(c)
                if not bad:
                    after.add(c)
                    continue
                unassessed[c] = bad
                if claim and len(set(ids)) == 1:
                    line = line.replace(claim.group(1), f"UNASSESSED {bad}", 1)
                else:
                    line = re.sub(rf"\b{re.escape(c)}\b(?!\[)", f"{c}[UNASSESSED {bad}]", line)
        elif bad and (HEADLINE.search(line) or re.search(r"(?i)\b(open|not_built|waves|landed)\b", line)
                      and re.search(r"\d", line)):
            line += "  [UNREPRESENTATIVE: not every repo is FULL]"
        out.append(line)
    out.append(f"COUNTS the tool's own: {'; '.join(claimed) or 'none recognised'}"
               f"{' (UNREPRESENTATIVE)' if bad else ''} | distinct ids on its OPEN/NOT_BUILT/listing lines: "
               f"{len(before)} -> OPEN/NOT_BUILT {len(after)}, UNASSESSED {len(unassessed)}")
    verdict = f"UNREPRESENTATIVE (not FULL: {bad})" if bad else "REPRESENTATIVE"
    if r.returncode:                                 # limit 0: a crashed or failing counter is never a clean bill
        out.append(f"VERDICT WRAPPED_FAILED (wrapped exit {r.returncode}; read its output, it is no clean count; "
                   f"clones: {verdict})")
        return out, 3
    out.append(f"VERDICT {verdict} (wrapped exit 0)")
    return out, 2 if bad else 0


CARD_AUDIT = re.compile(r"(?<![A-Za-z0-9_])card_audit(?:\.py)?(?![\w.])")


def wrapped_repos(cmd: list[str], cwd: Path, known: dict[str, Path], root: Path | None,
                  shadowed: list[str] = ()) -> dict[str, Path | None]:
    """The repos the wrapped tool reads that the gate did not already resolve: every `--git DIR` / `--git=DIR` in its
    argv (resolved against its cwd, as card_audit.py does); for a card_audit.py run as a path or as `-m
    plans.card_audit`, every checkout its default_repos(own root) finds (the root the script sits in, whatever
    --root says, and the sibling or submodule checkout of each name, also one a --repo override shadows); and the
    checkout each --repo NAME would have resolved to under --root (`shadowed`), which a tool reading the root's
    own layout reads instead. A card_audit named some other way (inside a `-c` string, a shell line, a path that is
    no file) maps to None: the gate cannot tell which repos it reads, and says so (UNRESOLVED)."""
    seen = {p.resolve() for p in known.values()}
    out: dict[str, Path | None] = {}

    def add(label: str, p: Path) -> None:
        if p.resolve() not in seen:
            seen.add(p.resolve())
            out[label] = p
    used: set[int] = set()
    for k, arg in enumerate(cmd):
        d = arg[len("--git="):] if arg.startswith("--git=") else cmd[k + 1] if arg == "--git" and k + 1 < len(cmd) \
            else None
        if d:
            add(f"git:{d}", (cwd / d) if not Path(d).is_absolute() else Path(d))
    scripts: list[Path] = []
    for k, arg in enumerate(cmd):
        mod = (k + 1, cmd[k + 1]) if arg == "-m" and k + 1 < len(cmd) else \
            (k, arg[2:]) if arg.startswith("-m") and not arg.startswith("--") and len(arg) > 2 else None
        if mod and mod[1].rsplit(".", 1)[-1] == "card_audit":
            f = cwd / (mod[1].replace(".", "/") + ".py")
            if f.is_file():
                scripts.append(f)
                used.add(mod[0])
        elif Path(arg).name == "card_audit.py":
            f = (cwd / arg) if not Path(arg).is_absolute() else Path(arg)
            if f.is_file():
                scripts.append(f)
                used.add(k)
    for k, arg in enumerate(cmd):
        if k not in used and CARD_AUDIT.search(arg):
            out[f"unresolved:{arg[:40]}"] = None
    for f in scripts:
        own = f.resolve().parents[1]
        add(f"script-root:{own}", own)
        for m in submodules(own):
            add(f"script-root/{m}", resolve(own, m, {}))
    for n in shadowed if root else ():               # a name the root's layout knows: root, a submodule, a checkout
        twin = resolve(root, n, {})
        if n == "root" or n in submodules(root) or twin.exists():
            add(f"shadowed:{n}", twin)
    return out


# ---------------------------------------------------------------- --plan and --lint
def plan(name: str, path: Path, st: list[str], root: Path | None) -> list[str]:
    q = shlex.quote(str(path))
    if "MISSING" in st or "EMPTY" in st:
        cmd = f"git -C {shlex.quote(str(root))} submodule update --init {name}" if root else f"# clone {name}"
        return [f"# {name}: {reason(st)} - attach it, then re-run the gate", cmd]
    out = [f"# {name}: {reason(st)}"]
    if any(s.startswith("SHALLOW") for s in st):
        out += [f"git -C {q} fetch --unshallow origin",
                f"# (if a git policy hook refuses --unshallow: git -C {q} fetch --depth=1000 origin - it ends FULL only"
                f" when history is under 1000 deep; re-run the gate, which reports SHALLOW while it is not)"]
    if "SINGLE_BRANCH" in st:
        out.append(f"git -C {q} config remote.origin.fetch '{WILDCARD}'")
    if "REFS_UNCHECKED" in st:
        out.append("# heads never compared (--no-remote): after the fetch, re-run the gate without --no-remote")
    if "GRAFTED" in st:                              # a local edit, never printed as a command to run
        out.append(f"# info/grafts cuts this clone's history: see `git -C {q} rev-parse --git-path info/grafts`;"
                   f" moving it aside is your call (it is local, nothing on origin changes)")
    if any(s.startswith("REPLACED") for s in st):
        out.append(f"# replace refs stand other commits in for real ones: see `git -C {q} replace -l`;"
                   f" `git replace -d` is your call (local refs only)")
    if "UNRESOLVED" in st:
        return [f"# {name}: UNRESOLVED - the wrapped command runs card_audit in a form the gate cannot follow; run it"
                f" as `python3 plans/card_audit.py ...` or `python3 -m plans.card_audit ...` from the root"]
    if "HISTORY_UNREADABLE" in st:
        out += [f"# `git rev-list --all` fails here: commits are missing with no shallow flag (a deleted .git/shallow,"
                f" a lost pack) or git timed out; `git -C {q} fsck --connectivity-only` names them",
                f"git -C {q} fetch --refetch origin"]
    if "NO_REMOTE_HEADS" in st:
        out.append(f"# origin lists no branches: it vouches for nothing; check `git -C {q} remote get-url origin`")
    if "DEFAULT_UNKNOWN" in st or "BEHIND_UNCHECKED" in st:
        out.append(f"# origin's default branch could not be named or counted: `git -C {q} ls-remote --symref origin"
                   f" HEAD` names it; then `git -C {q} rev-list --count HEAD..origin/<it>`")
    if any(s.startswith("GIT_ERROR") for s in st):
        out.append(f"# a git probe failed in {q}: run `git -C {q} status` and re-run the gate")
    if any(s.startswith(("SINGLE_BRANCH", "REFS_MISSING", "SHALLOW", "REFS_UNCHECKED")) for s in st):
        out.append(f"git -C {q} fetch origin")
    if any(s.startswith("TAGS_MISSING") for s in st):
        out.append(f"git -C {q} fetch --tags origin")
    for s in st:
        if s.startswith("BEHIND"):
            b = s.split()[2]
            out += [f"# HEAD lacks {s.split()[1]} commit(s) of {b}: a counter reading `git log HEAD` misses them",
                    f"git -C {q} merge --ff-only {b}",
                    "# (refused if HEAD has commits of its own: merge or rebase is then your call; in a submodule the"
                    " root's pointer moves)"]
    return out


def _text(n: ast.AST, gitnames: frozenset[str] = frozenset()) -> str | None:
    """A string constant, a name that holds the git executable (GIT = 'git') read as 'git', or an f-string with
    {GIT} read as git and every other {field} as X; else None."""
    if isinstance(n, ast.Constant) and isinstance(n.value, str):
        return n.value
    if isinstance(n, ast.Name) and n.id in gitnames:
        return "git"
    if isinstance(n, ast.JoinedStr):
        return "".join(v.value if isinstance(v, ast.Constant) and isinstance(v.value, str) else
                       "git" if isinstance(v, ast.FormattedValue) and _text(v.value, gitnames) == "git" else "X"
                       for v in n.values)
    return None


GIT_EXE = re.compile(r"(?:.*[/\\])?git(?:\.exe)?")                 # 'git', '/usr/bin/git', 'C:\\...\\git.exe'


def _gitnames(tree: ast.AST) -> frozenset[str]:
    """Names assigned a string constant that is the git executable: GIT = 'git', self.git = '/usr/bin/git'."""
    out = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Assign, ast.AnnAssign)) and isinstance(n.value, ast.Constant) \
                and isinstance(n.value.value, str) and GIT_EXE.fullmatch(n.value.value):
            for tg in (n.targets if isinstance(n, ast.Assign) else [n.target]):
                if isinstance(tg, ast.Name):
                    out.add(tg.id)
    return frozenset(out)


def _scan(src: str) -> tuple[set[int], bool, bool] | None:
    """(history-read lines, a shallow guard in code, git init/clone of its own) for one file; None if unparsable."""
    try:
        tree = ast.parse(src)
    except (SyntaxError, ValueError):
        return None
    docs = {id(b[0].value) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.FunctionDef,
            ast.AsyncFunctionDef, ast.ClassDef)) and (b := n.body) and isinstance(b[0], ast.Expr)
            and isinstance(b[0].value, ast.Constant)}
    inner = {id(v) for n in ast.walk(tree) if isinstance(n, ast.JoinedStr) for v in n.values}
    shell = {id(x) for n in ast.walk(tree) for x in (
        [x for a in n.args for x in ast.walk(a)] if isinstance(n, ast.Call) and getattr(
            n.func, "id", getattr(n.func, "attr", "")) in SHELL_CALLS else
        [n.value] if isinstance(n, (ast.Assign, ast.AnnAssign)) and n.value is not None else [])}
    gn = _gitnames(tree)
    reads: set[int] = set()
    guarded = builds = False
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            consts = [t for a in node.args for n in ast.walk(a) if (t := _text(n, gn)) is not None]
            fname = getattr(node.func, "id", getattr(node.func, "attr", ""))
            if "git" in consts and HISTORY_ARGS & set(consts) \
                    or ("git" in fname.lower() and HISTORY_ARGS & set(consts[:2])):
                reads.add(node.lineno)
            if GUARD_CALL.search(fname) or ("git" in consts or "git" in fname.lower()) and "--unshallow" in consts:
                guarded = True
            if ("git" in consts[:1] or "git" in fname.lower()) and {"init", "clone"} & set(consts[:2]):
                builds = True
        elif isinstance(node, (ast.List, ast.Tuple)):
            elts = [_text(e, gn) for e in node.elts]
            if "git" in elts and HISTORY_ARGS & set(elts):
                reads.add(node.lineno)
            if "git" in elts and "--unshallow" in elts:
                guarded = True
            if elts[:1] == ["git"] and {"init", "clone"} & set(elts[1:2]):
                builds = True
        elif isinstance(node, (ast.Constant, ast.JoinedStr)) and (t := _text(node, gn)) is not None \
                and id(node) not in docs and id(node) not in inner:
            if id(node) in shell and HISTORY_STR.search(t):
                reads.add(node.lineno)
            if GUARD.search(t):
                guarded = True
    return reads, guarded, builds


def _conftest_builds(f: Path, cache: dict[Path, bool]) -> Path | None:
    """The conftest.py in a test file's folder or a parent folder (up to the repo's top, the folder with a .git)
    that git-inits or clones, so the test's repos come from a pytest fixture (factory/tests/conftest.py,
    fleet/tests/conftest.py); None when there is none."""
    for d in f.resolve().parents:
        c = d / "conftest.py"
        if c not in cache:
            try:
                got = _scan(c.read_text(encoding="utf-8")) if c.is_file() else None
            except (OSError, UnicodeDecodeError):
                got = None
            cache[c] = bool(got and got[2])
        if cache[c]:
            return c
        if (d / ".git").exists():
            return None
    return None


def lint(d: Path) -> tuple[list[str], int]:
    """History reads: a call whose string args hold 'git' and log/rev-list/merge-base/--contains, a git(...) helper
    called with one of those first, an argv list or tuple held anywhere (cmd = ['git', ..., 'log']), and a shell
    string or f-string ('git -C {r} log') passed to run/Popen/popen/system/check_output/getoutput or assigned to a
    name (cmd = f"git -C {r} log"); prose inside data or a print/logging call is not a read, but prose assigned
    straight to a name (HINT = "run git log --all ...") is, a documented over-flag. A guard counts only in code: an
    is-shallow-repository or .git/shallow string that is not a docstring, a '--unshallow' git argument, or a call to
    an is_shallow helper. Comments and docstrings never count."""
    out, bad = [], 0
    cache: dict[Path, bool] = {}
    for f in sorted(d.rglob("*.py")) if d.is_dir() else [d]:
        try:
            src = f.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if "git" not in src or (got := _scan(src)) is None:
            continue
        reads, guarded, builds = got
        if not reads:
            continue
        if guarded:
            out.append(f"OK {f}: {len(reads)} history read line(s), shallow guard present")
        elif re.fullmatch(r"test_\w+\.py|\w+_test\.py", f.name) and (
                builds or (conf := _conftest_builds(f, cache))):
            how = "git-inits or clones its own repos" if builds else f"takes its repos from {conf}, which builds them"
            out.append(f"SELF_BUILT {f}: {len(reads)} history read line(s) in a test that {how}")
        else:
            bad += 1
            out.append(f"UNGUARDED {f}:{min(reads)}: {len(reads)} git history read line(s), no is-shallow guard")
    out.append(f"LINT {bad} unguarded")
    return out, bad


# ---------------------------------------------------------------- CLI
def collect(a) -> tuple[Path | None, dict[str, Path], dict[str, set[str]]]:
    root = Path(a.root).resolve() if a.root else None
    explicit = {}
    for r in a.repo:
        n, _, p = r.rpartition("=")
        explicit[n or Path(p).name] = Path(p).resolve()
    cards = {}
    pf = Path(a.cards) if a.cards else (root / "plans" / "PLANactive.md" if root else None)
    if pf and pf.is_file():
        cards = card_repos(pf.read_text(encoding="utf-8"))
    names = list(explicit)
    if root:
        names = ["root"] + submodules(root) + names + sorted({n for s in cards.values() for n in s})
    names = list(dict.fromkeys(names))
    return root, {n: resolve(root, n, explicit) for n in names}, cards


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                 allow_abbrev=False)
    ap.add_argument("--root", help="the Autotrade root: itself, its submodules and the repos the plan's cards name")
    ap.add_argument("--repo", action="append", default=[], help="NAME=PATH or PATH (repeatable)")
    ap.add_argument("--cards", help="plan file for card -> repo (default ROOT/plans/PLANactive.md)")
    ap.add_argument("--no-remote", action="store_true",
                    help="skip ls-remote: every clone is then REFS_UNCHECKED, so nothing is ABSENT_PROVEN")
    ap.add_argument("--grep", nargs="+", metavar="PAT")
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--lint", metavar="DIR")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--wrap", nargs=argparse.REMAINDER, metavar="CMD")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if a.lint:
        lines, bad = lint(Path(a.lint))
        print("\n".join(lines))
        return 1 if bad else 0
    root, repos, cards = collect(a)
    if not repos:
        ap.error("give --root or --repo")
    shadowed = [r.rpartition("=")[0] or Path(r).name for r in a.repo]
    extra = wrapped_repos(a.wrap, root or Path.cwd(), repos, root, shadowed) if a.wrap else {}
    sts = {n: status(p, not a.no_remote) for n, p in repos.items()}
    sts.update({n: status(p, not a.no_remote) if p else ["UNRESOLVED"] for n, p in extra.items()})
    repos.update({n: p or Path("?") for n, p in extra.items()})
    for n, p in repos.items():
        note = f"; {NOTES[str(p)]}" if str(p) in NOTES else ""
        print(f"{n:<12} {' + '.join(sts[n]) or 'FULL'}  ({p}{note})")
    if a.plan:
        print("# run these yourself (fetches only; nothing here rewrites history):")
        for n, p in repos.items():
            if sts[n]:
                print("\n".join(plan(n, p, sts[n], root)))
        return 0 if not any(sts.values()) else 2
    if a.grep:
        scope = ("root+submodules:NOT_CHECKED (no --root)" if root is None else ""
                 if (root / ".gitmodules").is_file() else "submodules:NOT_CHECKED (--root has no .gitmodules)")
        lines, ok = grep(repos, sts, a.grep, cards, scope=scope)
        print("\n".join(lines))
        return 0 if ok else 2
    if a.wrap:
        lines, code = wrap(a.wrap, list(repos), sts, root)
        print("\n".join(lines))
        return code
    return 0 if not any(sts.values()) else 2


# ---------------------------------------------------------------- selftest: the 2026-11-07 incident in miniature
def selftest() -> int:
    ok: list[bool] = []

    def check(name: str, cond: bool, got: object = "") -> None:
        ok.append(bool(cond))
        print(f"{'PASS' if cond else 'FAIL'} {name}" + ("" if cond else f"  got: {got}"))

    env_git = ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "init.defaultBranch=master",
               "-c", "commit.gpgsign=false"]
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        o = t / "origin"
        o.mkdir()

        def g(*args: str) -> str:
            return subprocess.run(["git", "-C", str(o), *env_git, *args], capture_output=True, text=True,
                                  check=True).stdout.strip()
        g("init", "-q")
        (o / "README.md").write_text("tv-blend\n", encoding="utf-8")
        g("add", "README.md")
        g("commit", "-q", "-m", "base: initial commit")
        g("commit", "-q", "--allow-empty", "-m", "GT45 + GT47 + GT48: the door charges the declared search size "
          "floored by the Tries Log; books are linted when built; every run reports 1x and 2x cost")  # tv-blend 71fa51e
        gt45 = g("rev-parse", "HEAD")
        g("commit", "-q", "--allow-empty", "-m", "GT48 fix: lint the books once more")   # a later landing-form subject
        g("commit", "-q", "--allow-empty", "-m", "tests/plants: repair two stale mutation anchors")
        g("commit", "-q", "--allow-empty", "-m", "test_cli: keep APPDATA in the scrubbed child env")
        g("checkout", "-q", "-b", "agent/wave1", "HEAD~4")
        g("commit", "-q", "--allow-empty", "-m", "Phase 3 Block C landed: GT117-GT123, GT151, GT161, GT175, GT179 "
          "pointers; O5 receipt; the calendars terms note")                       # real subject of root 1e6f407d
        gt123 = g("rev-parse", "HEAD")
        g("checkout", "-q", "master")
        g("commit", "-q", "--allow-empty", "-m", "plan: the ERN build cards GT230-GT250 (phase 6)")  # root 6889946
        g("commit", "-q", "--allow-empty", "-m", "handoff: 0838 after-114", "-m",            # root 1099e76's kind
          "The 0322 handoff said build GT45 then GT48; GT45/GT48 were already landed. GT46 is not built.")
        clone, empty = t / "tv-blend", t / "tv-core"
        subprocess.run(["git", "clone", "-q", "--depth", "1", "--single-branch", f"file://{o}", str(clone)],
                       check=True, capture_output=True)
        empty.mkdir()
        st = status(clone)
        check("clone is SHALLOW commits=1 + SINGLE_BRANCH + REFS_MISSING 1",
              len(st) == 3 and st[0].startswith("SHALLOW commits=1 ") and st[1:] == ["SINGLE_BRANCH", "REFS_MISSING 1"],
              st)
        check("empty submodule folder is EMPTY", status(empty) == ["EMPTY"], status(empty))
        check("absent folder is MISSING", status(t / "tv-lab") == ["MISSING"])
        repos = {"tv-blend": clone, "root": clone}
        sts = {n: status(p) for n, p in repos.items()}
        lines, rep = grep(repos, sts, ["GT45", "GT123", "GT120"], scope="")
        check("GT45, GT123 and GT120 ABSENT_UNPROVEN, verdict UNREPRESENTATIVE",
              not rep and sum("ABSENT_UNPROVEN" in x for x in lines) == 3, lines)
        quiet = io.StringIO()
        with contextlib.redirect_stdout(quiet):
            pcode = main(["--repo", f"tv-blend={clone}", "--plan"])
        check("--plan exits 2 while a repo is not FULL", pcode == 2, pcode)
        plan_md = t / "PLAN.md"
        plan_md.write_text("### GT45: the door\n- repo: blend · class TRUST · cost M\n\n"
                           "### GT123: pointers\n- repo: root (`plans/x.py`) · class CRAFT\n\n"
                           "### GT46: core part\n- repo: tv-core · class CONTRACT\n", encoding="utf-8")
        counter = t / "mini_card_audit.py"
        counter.write_text("print('GT45: OPEN')\nprint('GT123: NOT_BUILT')\nprint('wave 6a (2): GT45, GT123')\n"
                           "print('CRITICAL_PATH phase 6 weight 6 (GT45 -> GT123); unlocks most: GT45 (1 cards)')\n"
                           "print('open cards 7')\n", encoding="utf-8")
        cards = card_repos(plan_md.read_text(encoding="utf-8"))
        check("plan cards map to repos", cards["GT45"] == {"tv-blend", "root"} and cards["GT46"] == {"tv-core", "root"},
              cards)
        out, rep = wrap([sys.executable, str(counter)], list(repos), sts, None)
        check("wrapped mini card-audit: OPEN -> UNASSESSED (CRITICAL_PATH ids too), its own 'open cards 7' kept apart"
              " from the 2 ids seen", rep == 2 and out[0].startswith("GT45: UNASSESSED ")
              and "tv-blend:SHALLOW+SINGLE_BRANCH+REFS_MISSING=1" in out[0] and ",root:SHALLOW" in out[1]
              and "GT45[UNASSESSED" in out[2] and out[3].count("[UNASSESSED") == 3
              and "the tool's own: open cards 7 (UNREPRESENTATIVE)" in out[-2]
              and "listing lines: 2 -> OPEN/NOT_BUILT 0, UNASSESSED 2" in out[-2], out)
        cmds = plan("tv-blend", clone, sts["tv-blend"], None)
        check("--plan prints unshallow, wildcard refspec, fetch origin",
              [c.split()[3] for c in cmds if c.startswith("git")] == ["fetch", "config", "fetch"], cmds)
        check("--plan for an EMPTY folder says attach, not fetch", "attach" in plan("tv-core", empty, ["EMPTY"], t)[0])
        for c in cmds:
            if c.startswith("git"):
                subprocess.run(shlex.split(c), check=True, capture_output=True)
        sts = {n: status(p) for n, p in repos.items()}
        check("after the --plan commands the clone is FULL", sts["tv-blend"] == [], sts)
        lines, rep = grep(repos, sts, ["GT45", "GT48", "GT123", "GT120", "GT124", "GT999"], scope="")
        check("GT45 and GT48 FOUND at the right sha on origin/master (GT48 at the landing, not the later 'GT48 fix:')",
              f"FOUND {gt45[:7]}@origin/master (" in lines[0] and f"FOUND {gt45[:7]}@origin/master (" in lines[1],
              lines)
        check("GT123 FOUND at the right sha on its side branch",
              f"FOUND {gt123[:7]}@origin/agent/wave1 (" in lines[2], lines)
        check("GT120, named only inside GT117-GT123, FOUND in range",
              f"FOUND {gt123[:7]}@origin/agent/wave1 (in range GT117-GT123)" in lines[3], lines)
        lo5, _ = grep(repos, sts, ["O5"], scope="")
        check("an id card_audit records no landing for (O5) is MATCHED, never FOUND", lo5[0].startswith(
            f"O5: MATCHED {gt123[:7]}@origin/agent/wave1 "), lo5)
        lines2, rep2 = grep(repos, sts, ["GT46", "GT240"], cards, scope="")
        check("GT46 (named only in a handoff body) and GT240 (inside a plan commit's range) MENTIONED, not FOUND; "
              "GT240 ABSENT_PROVEN, GT46 ABSENT_UNPROVEN because its card's tv-core was never checked",
              not rep2 and lines2[0].startswith("GT46: MENTIONED ")
              and lines2[0].endswith("no landing commit: ABSENT_UNPROVEN tv-core:NOT_CHECKED")
              and lines2[1].startswith("GT240: MENTIONED ") and "no landing commit: ABSENT_PROVEN" in lines2[1]
              and "(in range GT230-GT250)" in lines2[1] and "FOUND" not in "".join(lines2), lines2)
        rootx = t / "rootx"                          # a root whose own pointer commit also reads as a landing
        subprocess.run(["git", "init", "-q", str(rootx)], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(rootx), *env_git, "commit", "-q", "--allow-empty", "-m",
                        "GT45 landed: pointer bump"], check=True, capture_output=True)
        lines3, _ = grep({"root": rootx, "tv-blend": clone}, {"root": [], "tv-blend": []}, ["GT45"], cards,
                         scope="")
        check("the card's own repo (tv-blend) is searched before root", lines3[0].startswith(
            f"GT45: FOUND {gt45[:7]}@origin/master (tv-blend)"), lines3)
        for m in ("H-C: the hedge rule", "plan: H-D waits on H-C"):
            subprocess.run(["git", "-C", str(rootx), *env_git, "commit", "-q", "--allow-empty", "-m", m],
                           check=True, capture_output=True)
        try:
            lines4, rep4 = grep({"root": rootx}, {"root": []}, ["H-C", "H-D", "GT4["], scope="")
        except re.error as e:
            lines4, rep4 = [repr(e)], True
        check("H-ids get landing rules (H-C FOUND, H-D MENTIONED); a bad regex is BAD_PATTERN, UNREPRESENTATIVE",
              lines4[0].startswith("H-C: FOUND ") and lines4[1].startswith("H-D: MENTIONED ")
              and lines4[2].startswith("GT4[: BAD_PATTERN") and not rep4, lines4)
        corex = t / "corex"                          # another repo whose own commit also reads as GT45's landing
        subprocess.run(["git", "init", "-q", str(corex)], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(corex), *env_git, "commit", "-q", "--allow-empty", "-m",
                        "GT45 landed: core side"], check=True, capture_output=True)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            main(["--repo", f"tv-core={corex}", "--repo", f"tv-blend={clone}", "--cards", str(plan_md),
                  "--no-remote", "--grep", "GT45"])
        check("the CLI's --grep also searches the card's own repo (tv-blend) before another submodule",
              f"GT45: FOUND {gt45[:7]}@origin/master (tv-blend)" in buf.getvalue(), buf.getvalue())
        check("GT124 and GT999 ABSENT_PROVEN and verdict REPRESENTATIVE",
              rep and "ABSENT_PROVEN" in lines[4] and "ABSENT_PROVEN" in lines[5]
              and lines[-1] == "VERDICT REPRESENTATIVE", lines)
        aorigin, aroot = t / "aroot-origin", t / "aroot"  # an Autotrade-like root whose own commit lands GT124
        subprocess.run(["git", "init", "-q", str(aorigin)], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(aorigin), *env_git, "commit", "-q", "--allow-empty", "-m",
                        "Phase 3 Block D landed: GT124 pointers"], check=True, capture_output=True)
        subprocess.run(["git", "clone", "-q", f"file://{aorigin}", str(aroot)], check=True, capture_output=True)
        (aroot / ".gitmodules").write_text('[submodule "tv-blend"]\n\tpath = tv-blend\n', encoding="utf-8")
        plan2 = t / "PLAN2.md"
        plan2.write_text("### GT124: ties\n- repo: tv-core (the module), then tv-tests · phase 3\n\n"
                         "### GT125: blend\n- repo: blend · phase 3\n", encoding="utf-8")
        codes, bufs = [], []                         # tv-blend FULL with no GT124; root and the card's repos unchecked
        for args in (["--repo", f"tv-blend={clone}", "--grep", "GT124", "GT125", "x[y]z"],
                     ["--repo", f"tv-blend={clone}", "--cards", str(plan2), "--grep", "GT124"],
                     ["--root", str(aroot), "--repo", f"tv-blend={clone}", "--cards", str(plan2), "--grep", "GT124"]):
            bufs.append(io.StringIO())
            with contextlib.redirect_stdout(bufs[-1]):
                codes.append(main(args))
        got = [b.getvalue() for b in bufs]
        check("--grep without --root never says ABSENT_PROVEN (card_audit pools root and every submodule): GT124, "
              "landed in an unchecked root, is ABSENT_UNPROVEN and NOT_CHECKED names the card's own repos, exit 2; "
              "with --root it is FOUND in root", codes == [2, 2, 0]
              and "GT124: ABSENT_UNPROVEN root+submodules:NOT_CHECKED (no --root)" in got[0]
              and "GT125: ABSENT_UNPROVEN root+submodules:NOT_CHECKED" in got[0]
              and "x[y]z: ABSENT_UNPROVEN root+submodules:NOT_CHECKED" in got[0]
              and "GT124: ABSENT_UNPROVEN root:NOT_CHECKED, tv-core:NOT_CHECKED, tv-tests:NOT_CHECKED, root+submodules:"
                  in got[1] and not any("ABSENT_PROVEN" in x or "VERDICT REPRESENTATIVE" in x for x in got[:2])
              and "GT124: FOUND " in got[2] and "(root) Phase 3 Block D landed: GT124" in got[2], (codes, got))
        bufs = [io.StringIO()]                       # --root, every repo FULL and named: absence is proven
        plan2.write_text("### GT125: blend\n- repo: blend · phase 3\n", encoding="utf-8")
        with contextlib.redirect_stdout(bufs[0]):
            code = main(["--root", str(aroot), "--repo", f"tv-blend={clone}", "--cards", str(plan2), "--grep", "GT125"])
        bufs.append(io.StringIO())                   # --root at a repo with no .gitmodules (a submodule clone)
        with contextlib.redirect_stdout(bufs[1]):
            code2 = main(["--root", str(clone), "--grep", "GT125"])
        check("--root with every pooled repo FULL: GT125 ABSENT_PROVEN, REPRESENTATIVE, exit 0; --root at a repo with "
              "no .gitmodules (a submodule clone, not the root card_audit pools) is ABSENT_UNPROVEN, exit 2",
              code == 0 and "GT125: ABSENT_PROVEN in root, tv-blend" in bufs[0].getvalue() and code2 == 2
              and "GT125: ABSENT_UNPROVEN submodules:NOT_CHECKED (--root has no .gitmodules)" in bufs[1].getvalue(),
              (code, code2, [b.getvalue() for b in bufs]))
        ahead = subprocess.run(["git", "-C", str(aroot), "rev-parse", "HEAD"], capture_output=True, text=True,
                               check=True).stdout.strip()
        bufs.append(io.StringIO())                   # commit ids are compared as ids, never as message text
        with contextlib.redirect_stdout(bufs[-1]):
            code3 = main(["--root", str(aroot), "--repo", f"tv-blend={clone}", "--cards", str(plan2), "--grep",
                          ahead[:7], gt45, gt45[:8].upper(), "abcdef1"])
        got3 = bufs[-1].getvalue()
        check("--grep of a commit id: the root's HEAD (7 digits), tv-blend's GT45 (40, and 8 in capitals) FOUND as the "
              "commit itself; an id in no repo is 'no such commit', never MATCHED against message text", code3 == 0
              and f"{ahead[:7]}: FOUND {ahead[:7]}@" in got3 and f"(the commit itself, root)" in got3
              and f"{gt45}: FOUND {gt45[:7]}@origin/master (the commit itself, tv-blend)" in got3
              and f"{gt45[:8].upper()}: FOUND {gt45[:7]}@" in got3
              and "abcdef1: no such commit: ABSENT_PROVEN" in got3, (code3, got3))
        with contextlib.redirect_stdout(quiet):
            pcode = main(["--repo", f"tv-blend={clone}", "--plan"])
        check("--plan exits 0 once every repo is FULL", pcode == 0, pcode)
        out, rep = wrap([sys.executable, str(counter)], list(repos), sts, None)
        check("wrapped again on FULL clones: OPEN stays OPEN", rep == 0 and out[0] == "GT45: OPEN", out)
        shallow2 = t / "shallow-copy"                # the counter reads a shallow clone of its own via --git DIR
        subprocess.run(["git", "clone", "-q", "--depth", "1", f"file://{o}", str(shallow2)], check=True,
                       capture_output=True)
        scratch = t / "mergetest" / "plans"            # a scratch copy of card_audit.py: it reads its own root
        scratch.mkdir(parents=True)
        (scratch / "card_audit.py").write_text("print('GT45: OPEN')\n", encoding="utf-8")
        codes, bufs = [], []
        for w in (["-c", "print('GT45: OPEN')", "--git", str(shallow2)], [str(scratch / "card_audit.py")]):
            bufs.append(io.StringIO())
            with contextlib.redirect_stdout(bufs[-1]):
                codes.append(main(["--repo", f"tv-blend={clone}", "--cards", str(plan_md), "--wrap", sys.executable,
                                   *w]))         # --cards: GT45 maps to tv-blend alone, the --git DIR is no card's
        check("a FULL --repo with the counter reading a shallow --git DIR, or a scratch card_audit.py outside --root,"
              " is UNREPRESENTATIVE, not REPRESENTATIVE", codes == [2, 2]
              and "UNASSESSED git:" in bufs[0].getvalue() and "UNASSESSED script-root:" in bufs[1].getvalue(),
              (codes, [b.getvalue() for b in bufs]))
        codes, bufs = [], []                         # tv-blend FULL, tv-core a shallow clone; GT45's card names blend
        for pr in ("print('open cards 7; weights S=1')", "print('H-C: OPEN')", "print('GT45: OPEN')"):
            bufs.append(io.StringIO())
            with contextlib.redirect_stdout(bufs[-1]):
                codes.append(main(["--repo", f"tv-blend={clone}", "--repo", f"tv-core={shallow2}", "--cards",
                                   str(plan_md), "--wrap", sys.executable, "-c", pr]))
        got = [b.getvalue() for b in bufs]
        check("one repo not FULL: a headline-only counter, an H-id 'H-C: OPEN' and a GT45 whose landing could sit in "
              "tv-core (card_audit pools every repo) are all UNREPRESENTATIVE, exit 2",
              codes == [2, 2, 2] and all("VERDICT UNREPRESENTATIVE" in x for x in got)
              and "open cards 7; weights S=1  [UNREPRESENTATIVE" in got[0] and "H-C: UNASSESSED tv-core:" in got[1]
              and "GT45: UNASSESSED tv-core:" in got[2], (codes, got))
        wrapped = t / "wrapped"                      # a FULL repo whose landings test %s and card_audit's id edges
        subprocess.run(["git", "init", "-q", str(wrapped)], check=True, capture_output=True)
        for m in ("Phase 3 Block C landed:\nGT117-GT123 pointers and receipts", "GT45a: a variant card",
                  "x_GT46 landed", "Block D landed: GT130–GT132", "Block E landed: GT140-145",
                  "GT44 (tv-core part LANDED)", "not landed: GT150 waits on GT149", "GT152 not yet landed"):
            subprocess.run(["git", "-C", str(wrapped), *env_git, "commit", "-q", "--allow-empty", "-m", m],
                           check=True, capture_output=True)
        lw, okw = grep({"tv-blend": wrapped}, {"tv-blend": []},
                       ["GT120", "GT123", "GT45", "GT46", "GT131", "GT142", "GT44", "GT150", "GT152"], scope="")
        check("a landing wrapped onto a second subject line ('landed:' then 'GT117-GT123') is FOUND as card_audit's %s "
              "reads it; GT45a, x_GT46, an en-dash range and 'GT140-145' are no landing (card_audit's \\b and range)",
              okw and lw[0].startswith("GT120: FOUND ") and "(in range GT117-GT123)" in lw[0]
              and lw[1].startswith("GT123: FOUND ") and not any("FOUND" in x for x in lw[2:6]), lw)
        check("card_audit's _PARTIAL and _NEGATED rules: 'GT44 (tv-core part LANDED)', 'not landed: GT150 ...' (a "
              "negated clause head) and 'GT152 not yet landed' are MENTIONED, never FOUND",
              [x.split()[1] for x in lw[6:9]] == ["MENTIONED"] * 3, lw)
        ln, okn = grep({"tv-blend": clone}, {"tv-blend": []}, ["gt45", "GT045", "GT7", "h-c", "GT07"], scope="")
        check("a non-canonical id (gt45, GT045, GT7, h-c) is NONCANONICAL_ID and UNREPRESENTATIVE, never "
              "ABSENT_PROVEN; GT07 is searched", not okn and [x.split()[1] for x in ln[:4]] == ["NONCANONICAL_ID"] * 4
              and "write it as the plan does: GT45;" in ln[0] and "GT07;" in ln[2] and "H-C;" in ln[3]
              and ln[4].startswith("GT07: ABSENT_PROVEN"), ln)
        full, fails = {"tv-blend": []}, []
        for cmd in ([sys.executable, "-c", "raise SystemExit('boom')"],
                    [sys.executable, "-c", "import sys; print('GT45: OPEN'); sys.exit(3)"], [str(t / "no-such-tool")]):
            try:
                fails.append(wrap(cmd, ["tv-blend"], full, None))
            except OSError as e:
                fails.append(([repr(e)], 0))
        with contextlib.redirect_stdout(quiet):
            mcode = main(["--repo", f"tv-blend={clone}", "--wrap", sys.executable, "-c", "raise SystemExit(4)"])
        check("on FULL clones a wrapped tool that crashes, exits non-zero or cannot start is WRAPPED_FAILED, never "
              "REPRESENTATIVE, and the gate exits 3", mcode == 3 and all(
                  c == 3 and o[-1].startswith("VERDICT WRAPPED_FAILED") for o, c in fails), (mcode, fails))
        cut = t / "tv-blend-cut"                       # a FULL clone whose history is cut without a shallow flag
        subprocess.run(["git", "clone", "-q", f"file://{o}", str(cut)], check=True, capture_output=True)
        base_st = status(cut)
        tip = subprocess.run(["git", "-C", str(cut), "rev-parse", "origin/master"], capture_output=True, text=True,
                             check=True).stdout.strip()
        (cut / ".git" / "info").mkdir(exist_ok=True)
        (cut / ".git" / "info" / "grafts").write_text(tip + "\n", encoding="utf-8")   # the tip loses its parents
        st_g = status(cut)
        lg, okg = grep({"tv-blend": cut}, {"tv-blend": st_g}, ["GT45"], scope="")
        (cut / ".git" / "info" / "grafts").unlink()
        fake = subprocess.run(["git", "-C", str(cut), *env_git, "commit-tree", "-m", "stand-in", f"{tip}^{{tree}}"],
                              capture_output=True, text=True, check=True).stdout.strip()
        subprocess.run(["git", "-C", str(cut), "replace", tip, fake], check=True, capture_output=True)
        st_r = status(cut)
        lr, okr = grep({"tv-blend": cut}, {"tv-blend": st_r}, ["GT45"], scope="")
        check("a grafts file or a replace ref hides GT45 from `git log --all` with no shallow flag: GRAFTED / "
              "REPLACED 1, ABSENT_UNPROVEN, never ABSENT_PROVEN", base_st == [] and "GRAFTED" in st_g
              and "REPLACED 1" in st_r and not okg and not okr
              and lg[0].endswith("ABSENT_UNPROVEN tv-blend:GRAFTED") and "FOUND" not in lg[0]
              and lr[0] == "GT45: ABSENT_UNPROVEN tv-blend:REPLACED=1"
              and any("replace -l" in c for c in plan("tv-blend", cut, st_r, None)), (base_st, st_g, lg, st_r, lr))
        g("commit", "-q", "--allow-empty", "-m", "GT200 new card landed")    # origin moves on after the full fetch
        stale = {"tv-blend": clone}
        st_off, st_on = {"tv-blend": status(clone, False)}, {"tv-blend": status(clone)}
        lines, rep = grep(stale, st_off, ["GT200"], scope="")
        check("--no-remote: a full clone whose origin moved on is REFS_UNCHECKED, GT200 ABSENT_UNPROVEN",
              st_off["tv-blend"] == ["REFS_UNCHECKED"] and not rep
              and lines[0] == "GT200: ABSENT_UNPROVEN tv-blend:REFS_UNCHECKED", (st_off, lines))
        check("with the remote check the same clone is REFS_MISSING 1", st_on["tv-blend"] == ["REFS_MISSING 1"], st_on)
        behind = t / "tv-blend-full"                    # a FULL clone whose HEAD is behind origin (fetched, not merged)
        subprocess.run(["git", "clone", "-q", f"file://{o}", str(behind)], check=True, capture_output=True)
        g("commit", "-q", "--allow-empty", "-m", "GT300: the card is built")
        subprocess.run(["git", "-C", str(behind), "fetch", "-q", "origin"], check=True, capture_output=True)
        sb = {"tv-blend": status(behind)}
        out, rep = wrap([sys.executable, "-c", "print('GT300: OPEN')"], ["tv-blend"], sb, None)
        lines, grep_ok = grep({"tv-blend": behind}, sb, ["GT300"], scope="")
        check("a fetched-but-not-merged clone is BEHIND 1: --wrap UNASSESSED, --plan merge --ff-only, --grep FOUND",
              sb["tv-blend"] == ["BEHIND 1 origin/master"] and rep == 2 and "UNASSESSED tv-blend:BEHIND=1" in out[0]
              and any("merge --ff-only origin/master" in c for c in plan("tv-blend", behind, sb["tv-blend"], None))
              and grep_ok and lines[0].startswith("GT300: FOUND "), (sb, out, lines))
        # ---- round 3: the false cleans an outside attack found (each check failed on the code before its fix)
        def sh(*args: str, env: dict | None = None) -> str:
            return subprocess.run(["git", *env_git, *map(str, args)], capture_output=True, text=True, check=True,
                                  env=env).stdout.strip()

        def ask(*args: str) -> tuple[int, str]:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = main([str(x) for x in args])
            return code, buf.getvalue()
        shared = t / "fc1-shared"                    # alternates, as `clone --shared` or a --reference cache leave
        sh("clone", "-q", "--shared", o, shared)
        g("commit", "-q", "--allow-empty", "-m", "GT55: landed on master")
        st1a = status(shared)
        l1a, ok1a = grep({"tv-blend": shared}, {"tv-blend": st1a}, ["GT55"], scope="")
        narrowc = t / "fc1-narrow"                   # tv-blend's real layout: a narrow refspec, side heads by hand
        sh("clone", "-q", f"file://{o}", narrowc)
        sh("-C", narrowc, "config", "remote.origin.fetch", "+refs/heads/master:refs/remotes/origin/master")
        g("checkout", "-q", "agent/wave1")
        g("commit", "-q", "--allow-empty", "-m", "GT52: the side-branch landing")
        g("checkout", "-q", "master")
        sh("-C", narrowc, "fetch", "-q", "origin", "agent/wave1")    # FETCH_HEAD only: origin/agent/wave1 stays
        st1b = status(narrowc)
        l1b, ok1b = grep({"tv-blend": narrowc}, {"tv-blend": st1b}, ["GT52"], scope="")
        check("a head whose object is here but that no ref reaches (alternates of `clone --shared`; a FETCH_HEAD-only "
              "fetch under a narrow refspec) is REFS_MISSING, and GT55 / GT52 ABSENT_UNPROVEN, never ABSENT_PROVEN",
              st1a == ["REFS_MISSING 1"] and not ok1a and l1a[0] == "GT55: ABSENT_UNPROVEN tv-blend:REFS_MISSING=1"
              and st1b == ["SINGLE_BRANCH", "REFS_MISSING 1"] and not ok1b and "ABSENT_UNPROVEN" in l1b[0],
              (st1a, l1a, st1b, l1b))
        broken = t / "fc2-broken"                    # commits missing with no shallow flag
        sh("clone", "-q", "--no-single-branch", "--depth", "3", f"file://{o}", broken)
        (broken / ".git" / "shallow").unlink()
        st2 = status(broken)
        l2, ok2 = grep({"tv-blend": broken}, {"tv-blend": st2}, ["GT45"], scope="")
        l2b, ok2b = grep({"tv-blend": broken}, {"tv-blend": []}, ["GT45"], scope="")   # a FULL claim from elsewhere
        cmds2 = plan("tv-blend", broken, st2, None)
        for c in cmds2:
            if c.startswith("git"):
                subprocess.run(shlex.split(c), check=True, capture_output=True)
        check("a clone whose .git/shallow was deleted is HISTORY_UNREADABLE, GT45 ABSENT_UNPROVEN; grep reads a failed "
              "`git log` as LOG_FAILED, never as an empty history; --plan's fetch --refetch makes it FULL",
              st2 == ["HISTORY_UNREADABLE"] and not ok2 and not ok2b and "LOG_FAILED(exit 128)" in l2b[0]
              and status(broken) == [], (st2, l2, l2b, cmds2, status(broken)))
        o3 = t / "fc3-origin"                        # origin renames its default branch; set-head to a stale branch
        sh("init", "-q", o3)
        sh("-C", o3, "commit", "-q", "--allow-empty", "-m", "base")
        sh("-C", o3, "branch", "stale")
        sh("-C", o3, "commit", "-q", "--allow-empty", "-m", "second")
        ren = t / "fc3-renamed"
        sh("clone", "-q", f"file://{o3}", ren)
        st3_0 = status(ren)
        sh("-C", o3, "branch", "-m", "master", "main")
        sh("-C", o3, "commit", "-q", "--allow-empty", "-m", "GT58: landed on the renamed default branch")
        sh("-C", ren, "fetch", "-q", "--prune", "origin")       # origin/HEAD now names the pruned origin/master
        st3a = status(ren)
        out3a, code3a = wrap([sys.executable, "-c", "print('GT58: OPEN')"], ["tv-blend"], {"tv-blend": st3a}, None)
        seth = t / "fc3-sethead"
        sh("clone", "-q", f"file://{o3}", seth)
        sh("-C", seth, "remote", "set-head", "origin", "stale")
        sh("-C", o3, "commit", "-q", "--allow-empty", "-m", "GT57: landed on main")
        sh("-C", seth, "fetch", "-q", "origin")
        st3b = status(seth)
        check("BEHIND is judged against ls-remote's HEAD, not a dangling or stale local origin/HEAD: a renamed default "
              "branch and a set-head to an old branch are BEHIND 1 origin/main, and --wrap UNASSESSED, exit 2",
              st3_0 == [] and st3a == ["BEHIND 1 origin/main"] and code3a == 2 and "UNASSESSED" in out3a[0]
              and st3b == ["BEHIND 1 origin/main"], (st3_0, st3a, out3a, st3b))
        e0 = t / "fc7-empty-origin"                  # an origin with no heads vouches for nothing
        sh("init", "-q", "--bare", e0)
        zh = t / "fc7-zero"
        sh("clone", "-q", f"file://{o}", zh)
        sh("-C", zh, "remote", "set-url", "origin", f"file://{e0}")
        rb = t / "fc7-replbase"                      # a replace ref under GIT_REPLACE_REF_BASE, not refs/replace
        sh("clone", "-q", f"file://{o}", rb)
        rtip = sh("-C", rb, "rev-parse", "origin/master")
        rfake = sh("-C", rb, "commit-tree", "-m", "stand-in", f"{rtip}^{{tree}}")
        sh("-C", rb, "replace", rtip, rfake, env={**os.environ, "GIT_REPLACE_REF_BASE": "refs/myrepl/"})
        before = os.environ.get("GIT_REPLACE_REF_BASE")
        os.environ["GIT_REPLACE_REF_BASE"] = "refs/myrepl/"
        try:
            st7b = status(rb)
        finally:
            os.environ.pop("GIT_REPLACE_REF_BASE") if before is None else os.environ.update(
                GIT_REPLACE_REF_BASE=before)
        check("an origin with zero heads is NO_REMOTE_HEADS; a replace ref under GIT_REPLACE_REF_BASE is REPLACED 1",
              status(zh) == ["NO_REMOTE_HEADS"] and st7b == ["REPLACED 1"], (status(zh), st7b))
        o4 = t / "fc9-origin"                        # a merge: depth 2 leaves two boundaries, 15 days apart
        sh("init", "-q", o4)

        def at(day: str) -> dict:
            stamp = f"2026-{day}T00:00:00Z"
            return {**os.environ, "GIT_AUTHOR_DATE": stamp, "GIT_COMMITTER_DATE": stamp}
        sh("-C", o4, "commit", "-q", "--allow-empty", "-m", "base", env=at("10-01"))
        sh("-C", o4, "commit", "-q", "--allow-empty", "-m", "a: on master", env=at("10-05"))
        old4 = sh("-C", o4, "rev-parse", "--short=7", "HEAD")
        sh("-C", o4, "checkout", "-q", "-b", "side", "HEAD~1")
        sh("-C", o4, "commit", "-q", "--allow-empty", "-m", "s1: on side", env=at("10-20"))
        sh("-C", o4, "checkout", "-q", "master")
        sh("-C", o4, "merge", "-q", "--no-ff", "side", "-m", "merge side", env=at("11-01"))
        d4 = t / "fc9-depth2"
        sh("clone", "-q", "--depth", "2", f"file://{o4}", d4)
        st9 = status(d4)
        check("SHALLOW names the OLDEST boundary (git lists the newest first) and counts commits, not clone depth",
              st9[:1] == [f"SHALLOW commits=3 oldest={old4}@2026-10-05"], st9)
        sd, sd2 = t / "shadow", t / "shadow-clean"   # card_audit reads its own root's sibling, not the --repo given
        for d in (sd, sd2):
            d.mkdir()
            ro = d / "rorigin"
            sh("init", "-q", ro)
            (ro / ".gitmodules").write_text('[submodule "tv-blend"]\n\tpath = tv-blend\n', encoding="utf-8")
            (ro / "plans").mkdir()
            (ro / "plans" / "card_audit.py").write_text("print('GT45: OPEN')\nprint('open cards 1')\n",
                                                        encoding="utf-8")
            sh("-C", ro, "add", "-A")
            sh("-C", ro, "commit", "-q", "-m", "root: the plan's counter")
            sh("clone", "-q", f"file://{ro}", d / "Root")
            sh("clone", "-q", *(["--depth", "1"] if d == sd else []), f"file://{o}", d / "Root-tv-blend")
        fullb = t / "full-blend"
        sh("clone", "-q", f"file://{o}", fullb)
        r1, r2, py = sd / "Root", sd2 / "Root", sys.executable
        runs = [ask("--root", r1, "--repo", f"tv-blend={fullb}", "--wrap", py, "plans/card_audit.py"),
                ask("--root", r1, "--repo", f"tv-blend={fullb}", "--wrap", py, "-c", "print('GT45: OPEN')")]
        with contextlib.chdir(r1):
            runs.append(ask("--repo", f"tv-blend={fullb}", "--wrap", py, "-m", "plans.card_audit"))
        runs += [ask("--root", r2, "--wrap", "sh", "-c", f"{py} plans/card_audit.py"),
                 ask("--root", r2, "--wrap", py, "plans/card_audit.py"),
                 ask("--root", r2, "--repo", f"tv-blend={fullb}", "--wrap", py, "-m", "plans.card_audit")]
        check("--wrap checks the checkout a --repo override shadows and every checkout a card_audit run as a path or "
              "`-m plans.card_audit` reads; a card_audit it cannot follow is UNRESOLVED; all-FULL controls stay "
              "REPRESENTATIVE", [c for c, _ in runs] == [2, 2, 2, 2, 0, 0]
              and "GT45: UNASSESSED script-root/tv-blend:SHALLOW" in runs[0][1]
              and "GT45: UNASSESSED shadowed:tv-blend:SHALLOW" in runs[1][1]
              and "GT45: UNASSESSED script-root/tv-blend:SHALLOW" in runs[2][1]
              and "UNRESOLVED" in runs[3][1] and "VERDICT REPRESENTATIVE" in runs[4][1]
              and "VERDICT REPRESENTATIVE" in runs[5][1], runs)
        tagc = t / "fc6-tags"                        # a landing reachable only from a tag plain fetch does not follow
        sh("clone", "-q", f"file://{o}", tagc)
        g("checkout", "-q", "-b", "rel-tmp")
        g("commit", "-q", "--allow-empty", "-m", "GT56: landed, kept only under a release tag")
        g("tag", "-a", "-m", "release", "rel-gt56")
        g("checkout", "-q", "master")
        g("branch", "-q", "-D", "rel-tmp")
        sh("-C", tagc, "fetch", "-q", "origin")
        st6 = status(tagc)
        l6, ok6 = grep({"tv-blend": tagc}, {"tv-blend": st6}, ["GT56"], scope="")
        cmds6 = plan("tv-blend", tagc, st6, None)
        for c in cmds6:
            if c.startswith("git"):
                subprocess.run(shlex.split(c), check=True, capture_output=True)
        st6b = status(tagc)
        l6b, ok6b = grep({"tv-blend": tagc}, {"tv-blend": st6b}, ["GT56"], scope="")
        check("a landing reachable only from a tag is TAGS_MISSING 1 and ABSENT_UNPROVEN; after --plan's fetch --tags "
              "it is FULL and GT56 FOUND @tag:rel-gt56", st6 == ["TAGS_MISSING 1"] and not ok6
              and "ABSENT_UNPROVEN tv-blend:TAGS_MISSING=1" in l6[0] and st6b == [] and ok6b
              and l6b[0].startswith("GT56: FOUND ") and "@tag:rel-gt56" in l6b[0], (st6, l6, cmds6, st6b, l6b))
        fx = t / "lintfx"
        fx.mkdir()
        (fx / "guarded.py").write_text(
            "import subprocess\ndef f(r):\n    if subprocess.run(['git','-C',r,'rev-parse','--is-shallow-repository']"
            ").stdout.strip()=='true': return None\n    return subprocess.run(['git','-C',r,'log','--format=%s'])\n")
        (fx / "unguarded.py").write_text(
            "import subprocess\ndef f(r):\n"
            "    return subprocess.run(['git','-C',r,'log','--format=%h%x09%s','HEAD'])\n")
        (fx / "unrelated.py").write_text("import logging\nlogging.getLogger('x').log(10, 'log')\n")
        (fx / "varcmd.py").write_text(
            "import subprocess\ndef f(r):\n    cmd = ['git','-C',r,'log','--format=%s']\n"
            "    return subprocess.run(cmd)\n")
        (fx / "fstring.py").write_text(
            "import os\ndef f(r):\n    return os.popen(f'git -C {r} log --oneline').read()\n")
        (fx / "commentguard.py").write_text(
            '\"\"\"We check is-shallow-repository.\"\"\"\nimport subprocess\ndef f(r):\n'
            "    # TODO: check is-shallow-repository first\n    return subprocess.run(['git','-C',r,'log'])\n")
        (fx / "prose.py").write_text("IDEAS = {'a': ('seed', 'git log -1 plus plans_in_use.py next')}\n"
                                     "print('read #41 and `git log` before writing')\n")
        (fx / "test_selfbuilt.py").write_text(
            "import subprocess\ndef test_it(tmp_path):\n    subprocess.run(['git','clone','--depth','1','file://x',"
            "str(tmp_path)])\n    subprocess.run(['git','-C',str(tmp_path),'rev-list','--max-parents=0','HEAD'])\n")
        (fx / "selfclone.py").write_text(
            "import subprocess\ndef f(p):\n    subprocess.run(['git','clone','--depth','1','file://x',p])\n"
            "    return subprocess.run(['git','-C',p,'log','--format=%s'])\n")
        (fx / "gitvar.py").write_text(
            "import subprocess\nGIT = 'git'\ndef f(r):\n"
            "    return subprocess.run([GIT, '-C', r, 'log', '--format=%s'])\n")
        (fx / "gitvarf.py").write_text(
            "import os\nGIT = 'git'\ndef f(r):\n    return os.popen(f'{GIT} -C {r} log --oneline').read()\n")
        (fx / "hint.py").write_text("HINT = 'run git log --all | grep GTnnn in a full clone'\nprint(HINT)\n")
        (fx / "fixt").mkdir()                        # repos built by a pytest fixture in a conftest.py
        (fx / "fixt" / "conftest.py").write_text(
            "import subprocess, pytest\n@pytest.fixture\ndef repo(tmp_path):\n"
            "    subprocess.run(['git', 'init', '-q', str(tmp_path)])\n    return tmp_path\n")
        (fx / "fixt" / "test_fixture_repo.py").write_text(
            "import subprocess\ndef test_it(repo):\n"
            "    subprocess.run(['git', '-C', str(repo), 'log', '--format=%s'])\n")
        (fx / "test_noconf.py").write_text(
            "import subprocess\ndef test_it(r):\n    subprocess.run(['git', '-C', str(r), 'log', '--format=%s'])\n")
        lines, bad = lint(fx)
        flagged = {Path(x.split(":")[0].split()[1]).name for x in lines if x.startswith("UNGUARDED")}
        check("lint passes the guarded fixture; flags unguarded, a held argv list, an f-string shell command, a "
              "comment/docstring-only guard, git held in a name (argv and f-string) and a non-test tool that clones "
              "then reads; a test file that builds its own repos, or whose conftest.py does, is SELF_BUILT (a test "
              "with neither is flagged); ignores prose inside data and "
              "print/logging calls, but flags prose assigned straight to a name (hint.py: the documented over-flag)",
              flagged == {"unguarded.py", "varcmd.py", "fstring.py", "commentguard.py", "selfclone.py", "gitvar.py",
                          "gitvarf.py", "hint.py", "test_noconf.py"}
              and any(x.startswith("SELF_BUILT") and "test_selfbuilt.py" in x for x in lines)
              and any(x.startswith("SELF_BUILT") and "test_fixture_repo.py" in x and "conftest.py" in x for x in lines)
              and any(x.startswith("OK") and "guarded.py" in x for x in lines)
              and not any(n in x for x in lines for n in ("unrelated.py", "prose.py")), lines)
    real = Path(__file__).resolve().parents[2]
    need = [real / "plans" / "card_audit.py", real / "tools" / "history_check.py", real / "tools" / "versions.py",
            real / "tools" / "hooks" / "test_history_guard.py", real / "factory" / "tests" / "test_merge.py",
            real / "fleet" / "tests" / "test_claims.py"]
    if all(f.is_file() for f in need):
        flagged = lint(need[0])[1] == 1
        guarded = all(lint(f)[1] == 0 and lint(f)[0][0].startswith("OK") for f in need[1:3])
        own = all(lint(f)[1] == 0 and lint(f)[0][0].startswith("SELF_BUILT") for f in need[3:])
        check("real repo: lint flags plans/card_audit.py, passes tools/history_check.py and tools/versions.py, and "
              "calls tools/hooks/test_history_guard.py SELF_BUILT, and factory/tests/test_merge.py and "
              "fleet/tests/test_claims.py too (their repos come from conftest.py)", flagged and guarded and own,
              [lint(f)[0][0] for f in need])
    else:
        print(f"SKIP real-repo lint check: not under an Autotrade checkout ({real}); missing "
              f"{', '.join(str(f.relative_to(real)) for f in need if not f.is_file())}")
    print(f"selftest {sum(ok)}/{len(ok)}")
    return 0 if all(ok) else 1


if __name__ == "__main__":
    sys.exit(main())
