#!/usr/bin/env python3
"""Assay: backtest every check you own against your own history.

A repository's docs and skills are full of backticked read-only one-liners (`grep -c X file`, `wc -l file`).
Each is a latent test nobody has ever scored. Assay replays each one at many past commits of the repo and sorts
it by what it DID, not by what anyone thinks of it:

  INVARIANT  its files changed N times and the answer never moved: a law that survived N chances to break
  EVENT      the answer moved on some edits and held on others: a detector; every move is dated to a commit
  ODOMETER   the answer moved on every edit: a counter that restates the diff
  STILL      its files never changed in the window: no evidence either way
  BROKEN     it errors at every commit; VANISHED its file is gone at HEAD; ABSENT its file was never in git

and reports: the long-held answers that changed (ranked by how long they had held, pinned to the commit by
bisection), the laws still standing, probes that behave identically, and the few probes that see what all see.

No model is called. Nothing in the repo is written: each replay runs in a throwaway folder holding only the
files the command names, extracted with `git archive`. Only commands that pass a strict read-only gate run.

It also breeds its own candidates (one file x one mechanical reactor) and lets history rule on them, checks the
append-only law on every commit of every record file, and tests on the unseen half of history whether mined laws
keep holding. The laws that stand become a guard: `laws` says what must stay true of a file before it is edited,
`check` says whether uncommitted work broke one.

  python -I -B assay.py run     [--repo R] [--source skills|md:DIR|jsonl:FILE ...] [--snapshots daily|N] [--out DIR]
  python -I -B assay.py laws PATH                              what has always been true of PATH: read before editing it
  python -I -B assay.py check   [--all] [--min N] [--brief]    did uncommitted work break a law? exit 1 if so
  python -I -B assay.py diff A [B] [--strict]                  what a commit or a range did to the answers; broken laws first
  python -I -B assay.py explain PROBE                          one probe's whole history, each move pinned to its commit
  some-command | python -I -B assay.py keep NAME.csv - --gate  anything not in git: keep each version, refuse one that breaks a law
  python -I -B assay.py ack COMMIT PATH --by WHO --reason WHY  a person's ruling on a break, remembered
  python -I -B assay.py selftest                               planted worlds in a throwaway git repo; exits 1 on any miss

Standard library only. Windows, Linux, macOS. Needs git, and a POSIX sh (Git for Windows ships one).
"""
import argparse
import builtins
import collections as C
import functools
import hashlib
import json
import math
import os
import pathlib
import random
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from bisect import bisect_left
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import native  # noqa: E402  the laws of files, read from every commit; no shell
print = functools.partial(builtins.print, flush=True)      # progress lines reach a log file as they happen

# ---------------------------------------------------------------------------------------------------- the gate
# ALLOW and DENY are the run ledger's (brain/structures/runs.py), character for character; test_assay.py fails
# if they ever differ. EXTRA only refuses more. A command runs only if ALLOW matches, and DENY and EXTRA do not.
ALLOW = re.compile(r"^(grep|wc|awk|cut|sort|head|tail|uniq|tr|ls|cat|find|stat|du|diff|python(3)? -I -B? ?[\w./-]+\.py|git (log|ls-files|show|diff|status|rev-parse))\b")
DENY = re.compile(r"(?<![<\w])>|>>|\brm\b|\bmv\b|\bcp\b|sed -i|\btee\b|open\([^)]*['\"][wax]|\.write\(|writelines|shutil|os\.remove|unlink|rename\(|mkdir|git (commit|push|add|checkout|reset|rebase|merge|clean|stash|rm)|\$\(|\bcurl\b|\bwget\b|\bpip\b|powershell|ConvertFrom|Invoke-|\bexec\b|subprocess|\bsudo\b|chmod|\bdd\b|\btouch\b|-delete|--delete|xargs|write_|--output|\s-[dD]\b", re.I)
EXTRA = re.compile(r"system\s*\(|getline|-execdir|-ok\b|-fprint|-fls\b|print\w*\s*\||\bsort\b[^|;&]*\s-(?!-)\w*o|--compress-program|\bawk\b[^|;&]*\s(?-i:-f)\b|--files0-from|-i\s*inplace|--include=inplace|\|\s*\\?\x22|\|&", re.I)
TEMPLATE = re.compile(r"\b(FILE|FOLDER|PATH|DIR|NAME|OLD|NEW|RESULTS|BOOK|ARM_[AB]|STRATEGY_COL|BENCH_COL|N=\d|<[a-z_ ]+>|\[[A-Z_=0-9 ]+\])\b")
CLOCK = re.compile(r"\bstat\b|\bdu\b|\bls\s+-\w*[lt]|-mtime|-newer|-mmin|-ctime|\bdate\b")
CMD = re.compile(r"`((?:python|python3|grep|git|wc|cut|sort|awk|find|ls|cat|sed|head|tail|uniq|tr|diff|stat|du)\b[^`\n]*)`")
VALOPT = {"grep": {"-e", "-f", "-m", "-A", "-B", "-C", "--include", "--exclude", "--exclude-dir"}, "head": {"-n", "-c"},
          "tail": {"-n", "-c"}, "cut": {"-f", "-c", "-b"}, "sort": {"-k", "-t"}, "awk": {"-F", "-v", "-f"},
          "uniq": {"-f", "-s", "-w"}}
MAXFILES = 1500     # a probe that names a folder with more files than this is WIDE: not replayed
TAR_FILTER = hasattr(tarfile, "data_filter")
TIMEOUT = 20


def gate(cmd):
    """Static class of a command before anything runs. Only REPLAY commands ever execute."""
    if DENY.search(cmd) or EXTRA.search(cmd) or not ALLOW.match(cmd):
        return "UNSAFE"
    for argv in segments(cmd) or []:
        if argv[0] == "uniq" and sum(1 for x in argv[1:] if not x.startswith("-")) >= 2:
            return "UNSAFE"          # `uniq IN OUT` writes OUT
    if TEMPLATE.search(cmd):
        return "TEMPLATE"
    if re.search(r"(^|[\s'\"=])([A-Za-z]:[\\/]|~|/[\w.])|\\\\|\.ps1\b", cmd):
        return "OFFREPO"
    if cmd.startswith("git "):
        return "HISTORY"
    if cmd.startswith("python"):
        return "SCRIPT"
    if CLOCK.search(cmd):
        return "CLOCK"
    return "REPLAY"


def segments(cmd):
    lex = shlex.shlex(cmd, posix=True, punctuation_chars="|;&")
    lex.whitespace_split = True
    try:
        toks = list(lex)
    except ValueError:
        return None
    segs, cur = [], []
    for t in toks:
        if t and set(t) <= set("|;&"):
            if cur:
                segs.append(cur)
            cur = []
        else:
            cur.append(t)
    if cur:
        segs.append(cur)
    return segs


def paths_of(cmd):
    """The repo paths a command reads, from its argv: (paths, verdict). A glob is cut back to its folder.
    verdict is None, or NO-TARGET / WIDE / OFFREPO / UNPARSED when the inputs cannot be pinned down."""
    segs = segments(cmd)
    if segs is None:
        return [], "UNPARSED"
    found = []
    for argv in segs:
        prog, args = argv[0], argv[1:]
        if prog == "tr":
            continue
        pos, skip, explicit = [], False, False
        for i, a in enumerate(args):
            if skip:
                skip = False
                continue
            if prog == "find" and (a.startswith("-") or a in ("(", "!")):
                break
            if a.startswith("-") and a != "-":
                if a in VALOPT.get(prog, ()):
                    skip = True
                    explicit = explicit or a in ("-e", "-f")
                continue
            if a != "<":                 # `wc -l < file`: the redirection sign is not a file
                pos.append(a)
        if prog in ("grep", "awk") and not explicit:
            pos = pos[1:]
        found += pos
    out = []
    for p in found:
        p = p.replace("\\", "/")
        while p.startswith("./"):
            p = p[2:]
        if p.startswith("/") or p.startswith("~") or re.match(r"[A-Za-z]:", p) or ".." in p.split("/"):
            return [], "OFFREPO"
        parts = []
        for part in p.strip("/").split("/"):
            if re.search(r"[*?\[{]", part):
                break
            parts.append(part)
        if not parts or parts == ["."]:
            return [], "WIDE"
        out.append("/".join(parts))
    out = sorted(set(out))
    return out, (None if out else "NO-TARGET")


# ------------------------------------------------------------------------------------------------- git + shell
def git(repo, *a, check=False):
    r = subprocess.run(["git", "-c", "core.quotepath=off", *a], cwd=repo, capture_output=True)
    if check and r.returncode:
        raise RuntimeError(f"git {' '.join(a)[:200]}: {r.stderr.decode('utf8', 'replace')[:300]}")
    return r.returncode, r.stdout.decode("utf8", "replace")


def find_sh():
    if os.name != "nt":
        return "/bin/sh"
    rc, ep = git(".", "--exec-path")
    p = pathlib.Path(ep.strip())
    for up in [p, *p.parents]:      # the Git for Windows root holds usr/bin/sh.exe; System32's bash.exe is WSL, not this
        for cand in (up / "usr/bin/sh.exe", up / "bin/sh.exe"):
            if cand.exists():
                return str(cand)
    w = shutil.which("sh")
    if w:
        return w
    raise SystemExit("NO SHELL: a POSIX sh is needed (install Git for Windows)")


SH = None


def run_cmd(cmd, cwd):
    """Run one gated command. Returns (status, rc, out). OK: printed something. EMPTY: printed nothing, cleanly.
    ERROR: stderr, rc >= 2, or timeout. rc 1 with clean stderr is an answer (grep found nothing), not an error."""
    env = dict(os.environ, LC_ALL="C", TZ="UTC", PYTHONDONTWRITEBYTECODE="1", GIT_OPTIONAL_LOCKS="0")
    p = subprocess.Popen([SH, "-c", cmd], cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, env=env)
    try:
        o, e = p.communicate(timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
        else:
            p.kill()
        try:
            p.communicate(timeout=5)
        except Exception:
            pass
        return "ERROR", -9, "timeout"
    out = o.decode("utf8", "replace").replace("\r\n", "\n").strip()
    err = e.decode("utf8", "replace").strip()
    if p.returncode in (0, 1) and not err:
        return ("OK" if out else "EMPTY"), p.returncode, out
    return "ERROR", p.returncode, (err or out)[-400:]


def h(*parts):
    m = hashlib.sha256()
    for x in parts:
        m.update(str(x).encode("utf8", "replace"))
        m.update(b"\0")
    return m.hexdigest()[:20]


def chunks(items, limit=6000):
    """Split path strings so that no git command line grows past a few thousand characters."""
    batch, size = [], 0
    for x in items:
        if batch and size + len(x) + 3 > limit:
            yield batch
            batch, size = [], 0
        batch.append(x)
        size += len(x) + 3
    if batch:
        yield batch


def unpack(tf, m, base):
    """One archive member, safely: with the tarfile filter where Python has it, else plain files and folders only."""
    try:
        if TAR_FILTER:
            tf.extract(m, base, filter="data")
        elif not (m.issym() or m.islnk() or m.name.startswith(("/", "..")) or "/../" in m.name):
            tf.extract(m, base)
        return True
    except (OSError, tarfile.TarError, ValueError):
        return False


def extract(repo, rev, paths, base):
    """`git archive` of some paths (the whole tree when none are named), unpacked under base. Returns members that failed."""
    proc = subprocess.Popen(["git", "archive", "--format=tar", rev, *(["--", *paths] if paths else [])], cwd=repo, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    bad = 0
    try:
        with tarfile.open(fileobj=proc.stdout, mode="r|") as tf:
            for m in tf:
                bad += not unpack(tf, m, base)
    except tarfile.TarError:
        bad += 1
    finally:
        proc.stdout.close()       # never wait on a writer whose pipe nobody reads: git would block for good
        proc.wait()
    return bad


class Repo:
    def __init__(self, root):
        self.root = pathlib.Path(root).resolve()
        self._sub_ok = {}
        self._size = {}
        self._files = None

    def snapshots(self, mode):
        """Oldest to newest, first-parent. 'daily': the last commit of each day. N: N commits evenly spaced."""
        rc, out = git(self.root, "log", "--first-parent", "--reverse", "--format=%H %cs", check=True)
        rows = [x.split() for x in out.splitlines() if x.strip()]
        if not rows:
            raise SystemExit("NO HISTORY: the repo has no commits")
        if str(mode).isdigit():
            n = max(2, int(mode))
            idx = sorted({round(i * (len(rows) - 1) / (n - 1)) for i in range(n)}) if len(rows) > 1 else [0]
            return [tuple(rows[i]) for i in idx]
        last = {}
        for sha, day in rows:
            last[day] = sha
        return [(sha, day) for day, sha in sorted(last.items())]

    def between(self, a, b):
        rc, out = git(self.root, "rev-list", "--first-parent", "--reverse", f"{a}..{b}", check=True)
        return out.split()

    def _ls(self, repo, rev, paths):
        got = {}
        for chunk in chunks(paths):
            rc, out = git(repo, "ls-tree", "-z", rev, "--", *chunk)
            for ent in out.split("\0"):
                if "\t" in ent:
                    meta, name = ent.split("\t", 1)
                    got[name] = tuple(meta.split()[1:3])
        return got

    def resolve(self, rev, paths):
        """path -> (repo_dir, rev_in_that_repo, relpath, sha) or None if absent at rev. Follows gitlinks into
        submodule repos checked out under the root, so a path inside a submodule resolves at the pinned commit."""
        tops = sorted({p.split("/")[0] for p in paths})
        top = self._ls(self.root, rev, tops)
        res, direct, bysub = {}, [], C.defaultdict(list)
        for p in paths:
            t = p.split("/")[0]
            if t not in top:
                res[p] = None
            elif top[t][0] == "commit":
                bysub[t].append(p)
            else:
                direct.append(p)
        got = self._ls(self.root, rev, direct)
        for p in direct:
            res[p] = (self.root, rev, p, got[p][1]) if p in got else None
        for t, ps in bysub.items():
            link = top[t][1]
            sub = self.root / t
            if (t, link) not in self._sub_ok:
                self._sub_ok[(t, link)] = (sub / ".git").exists() and git(sub, "cat-file", "-e", link + "^{commit}")[0] == 0
            if not self._sub_ok[(t, link)]:
                for p in ps:
                    res[p] = None
                continue
            rels = [p[len(t) + 1:] for p in ps if p != t]
            got = self._ls(sub, link, rels) if rels else {}
            for p in ps:
                rel = p[len(t) + 1:]
                res[p] = (sub, link, "", link) if p == t else ((sub, link, rel, got[rel][1]) if rel in got else None)
        return res

    def size_at_head(self, path):
        """How many tracked files sit at or under path at HEAD, submodules included. One listing per repo, then a
        binary search per question (a git call per path took minutes on 2,000 paths)."""
        if self._files is None:
            names = []
            rc, out = git(self.root, "ls-tree", "-r", "-z", "HEAD")
            for ent in out.split("\0"):
                if "\t" not in ent:
                    continue
                meta, name = ent.split("\t", 1)
                if meta.split()[1] == "commit" and (self.root / name / ".git").exists():
                    rc2, sub = git(self.root / name, "ls-tree", "-r", "-z", "--name-only", meta.split()[2])
                    names += [f"{name}/{x}" for x in sub.split("\0") if x] if rc2 == 0 else [name]
                else:
                    names.append(name)
            self._files = sorted(names)
        if path not in self._size:
            lo = bisect_left(self._files, path)
            n = 1 if lo < len(self._files) and self._files[lo] == path else 0
            self._size[path] = n + bisect_left(self._files, path + "0") - bisect_left(self._files, path + "/")
        return self._size[path]

    def materialize(self, resolved, dest):
        """Extract just the resolved paths into dest, laid out as in the repo. Returns the members that failed."""
        groups = C.defaultdict(set)
        for r in resolved.values():
            if r:
                groups[(str(r[0]), r[1])].add(r[2])
        bad = 0
        for (repo, rev), rels in groups.items():
            base = dest / pathlib.Path(repo).relative_to(self.root)
            base.mkdir(parents=True, exist_ok=True)
            for chunk in ([[]] if "" in rels else chunks(sorted(rels))):       # "" names the whole tree
                bad += extract(repo, rev, chunk, base)
        return bad


# ------------------------------------------------------------------------------------------------------ sources
def load_skills(root):
    """Autotrade adapter: every skill folder with a SKILL.md, plus the soup's killed skills in the brain archive.
    Joins the soup ledger and the living judge's verdicts when they exist, so behaviour can be set against opinion."""
    root = pathlib.Path(root)
    soup = root / "brain/ideas/2026-11-01_primordial-soup"
    led = {}
    for r in jl(soup / "ledger.jsonl"):
        if "name" in r:
            led[r["name"]] = r
    living = {}
    for r in jl(soup / "living_verdicts.jsonl"):
        if r.get("id"):
            living[r["id"]] = r.get("verdict")
    lin = {r.get("skill"): r for r in jl(root / "skill-library/lineage-ledger/LINEAGE.jsonl")}
    out = []
    for base, where in ((root / "skill-library", "library"), (root / "brain/_archive/2026-11-02_soup-killed", "killed")):
        if not base.is_dir():
            continue
        for d in sorted(base.iterdir()):
            f = d / "SKILL.md"
            if not f.is_file():
                continue
            body = f.read_text(encoding="utf8", errors="replace").split("Born from:")[0]
            L = led.get(d.name, {})
            op = str(lin.get(d.name, {}).get("operator", ""))
            born = "soup" if (op.startswith("soup") or d.name in led or where == "killed") else ("bred" if op else "older")
            for i, cmd in enumerate(dict.fromkeys(c.replace("`", "").strip() for c in CMD.findall(body))):
                if i >= 5:
                    break
                out.append(dict(id=f"{d.name}#{i + 1}", src=d.name, srcfile=f.relative_to(root).as_posix(), cmd=cmd, where=where, born=born, reactor=L.get("reactor"),
                                use=L.get("use"), fas=L.get("fas"), living=living.get(d.name)))
    return out


def load_md(root, sub):
    """Every backticked read-only command in every .md under root/sub: docs as probes."""
    root = pathlib.Path(root)
    out = []
    skip = {"_archive", "library", "assay", "node_modules", ".git"}
    for f in sorted((root / sub).rglob("*.md")):
        rel = f.relative_to(root).as_posix()
        if skip & set(rel.split("/")) or f.name == "SKILL.md":
            continue
        try:
            text = f.read_text(encoding="utf8", errors="replace")
        except OSError:
            continue
        for n, line in enumerate(text.splitlines(), 1):
            for cmd in CMD.findall(line):
                out.append(dict(id=f"{rel}:{n}", src=rel, srcfile=rel, cmd=cmd.strip(), where="doc", born="doc"))
    return out


def jl(p):
    p = pathlib.Path(p)
    if not p.exists():
        return []
    rows = []
    for x in p.read_text(encoding="utf8", errors="replace").splitlines():
        if x.strip():
            try:
                rows.append(json.loads(x))
            except ValueError:
                pass
    return rows


def load_sources(root, sources):
    probes = []
    for s in sources:
        if s == "skills":
            probes += load_skills(root)
        elif s.startswith("md:"):
            probes += load_md(root, s[3:])
        elif s.startswith("jsonl:"):
            for i, r in enumerate(jl(s[6:])):
                probes.append(dict(id=r.get("id") or f"probe{i + 1}", src=r.get("src") or r.get("id") or f"probe{i + 1}", cmd=r["cmd"],
                                   where="file", born=r.get("born", "file")))
        else:
            raise SystemExit(f"UNKNOWN SOURCE {s}: use skills, md:DIR or jsonl:FILE")
    seen, uniq = {}, []
    for p in probes:            # one probe per distinct command; later citations are counted, not re-run
        if p["cmd"] in seen:
            seen[p["cmd"]]["cited"] += 1
            continue
        p["cited"] = 1
        seen[p["cmd"]] = p
        uniq.append(p)
    return uniq


# -------------------------------------------------------------------------------------------------------- breed
# The soup's cell, with no model: one real file x one mechanical reactor = one candidate law. History judges it.
BREED_EXT = {".jsonl", ".tsv", ".csv", ".md", ".txt", ".toml", ".json", ".py", ".log"}
SAFE_NAME = re.compile(r"^[\w./-]+$")


def reactors(path):
    ext = pathlib.PurePosixPath(path).suffix.lower()
    out = [("no-duplicate-lines", f"sort {path} | uniq -c | awk '$1!=1' | wc -l"),
           ("ends-with-newline", f"tail -c 1 {path} | wc -l"),
           ("first-line", f"head -1 {path}")]
    if ext == ".jsonl":
        out += [("non-object-lines", f"grep -c -v '^{{' {path}"), ("key-set", f"grep -o '\"[A-Za-z_]*\":' {path} | sort -u")]
    if ext == ".tsv":
        out += [("column-counts", f"awk -F'\\t' '{{print NF}}' {path} | sort -u")]
    if ext in (".md", ".py", ".txt"):
        out += [("todo-count", f"grep -c -E 'TODO|FIXME' {path}")]
    return out


def breed(repo, snaps, n, taken):
    """Candidate laws for the n most-edited text files at HEAD (root repo; at least 3 edits between snapshots)."""
    if n <= 0:
        return []
    edits, prev = C.Counter(), {}
    for rev, _ in snaps:
        rc, out = git(repo.root, "ls-tree", "-r", "-z", rev)
        cur = {}
        for ent in out.split("\0"):
            if "\t" in ent:
                meta, name = ent.split("\t", 1)
                cur[name] = meta.split()[2]
        for name, sha in cur.items():
            if name in prev and prev[name] != sha:
                edits[name] += 1
        prev = cur
    rc, out = git(repo.root, "ls-tree", "-r", "-l", "-z", "HEAD")
    size = {}
    for ent in out.split("\0"):
        if "\t" in ent:
            meta, name = ent.split("\t", 1)
            m = meta.split()
            if m[1] == "blob" and m[3].isdigit():
                size[name] = int(m[3])
    files = [f for f, k in edits.most_common() if k >= 3 and f in size and size[f] <= 3_000_000 and SAFE_NAME.match(f)
             and pathlib.PurePosixPath(f).suffix.lower() in BREED_EXT]
    probes = []
    for f in files[:n]:
        for name, cmd in reactors(f):
            if cmd not in taken:
                probes.append(dict(id=f"bred:{name}:{f}", src="bred", cmd=cmd, where="bred", born="assay", reactor=f"assay:{name}", cited=1))
    return probes


# ------------------------------------------------------------------------------------------------- prefix law
RECORD_EXT = (".jsonl", ".tsv", ".csv", ".log")


def prefix_laws(repo, min_edits=3, maxbytes=8_000_000, say=print):
    """The append-only law, checked exactly: for every record file at HEAD, walk every first-parent commit that
    changed it and ask whether the new bytes begin with the old bytes. Reads blobs only. A break is a fact about
    bytes (a merge that interleaves rows breaks it too); 'lost' counts old lines that are no longer in the file."""
    rc, out = git(repo.root, "ls-tree", "-r", "-l", "-z", "HEAD")
    want = set()
    for ent in out.split("\0"):
        if "\t" in ent:
            meta, name = ent.split("\t", 1)
            m = meta.split()
            if m[1] == "blob" and name.lower().endswith(RECORD_EXT) and m[3].isdigit() and int(m[3]) <= maxbytes and "\n" not in name:
                want.add(name)
    rc, out = git(repo.root, "log", "--first-parent", "--reverse", "--diff-merges=first-parent", "--no-renames", "--name-only", "--format=%x01%H", check=True)
    touched = C.defaultdict(list)
    for block in out.split("\x01"):
        lines = [x for x in block.splitlines() if x.strip()]
        if lines:
            for name in lines[1:]:
                if name in want:
                    touched[name].append(lines[0])
    proc = subprocess.Popen(["git", "cat-file", "--batch"], cwd=repo.root, stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def blob(commit, path):
        proc.stdin.write(f"{commit}:{path}\n".encode("utf8"))
        proc.stdin.flush()
        head = proc.stdout.readline().decode("utf8", "replace").split()
        if len(head) < 3 or head[-1] == "missing" or not head[2].isdigit():
            return None
        data = proc.stdout.read(int(head[2]))
        proc.stdout.read(1)
        return data if head[1] == "blob" else None
    rows = []
    try:
        for path in sorted(touched):
            commits = touched[path]
            if len(commits) < min_edits + 1:
                continue
            prev, appends, breaks, lost_total, first = None, 0, 0, 0, None
            for c in commits:
                cur = blob(c, path)
                if cur is None:
                    continue
                if prev is not None and cur != prev:
                    if cur.startswith(prev):
                        appends += 1
                    else:
                        breaks += 1
                        gone = C.Counter(x.rstrip(b"\r") for x in prev.split(b"\n")) - C.Counter(x.rstrip(b"\r") for x in cur.split(b"\n"))
                        lost = sum(gone.values())
                        lost_total += lost
                        if first is None or (lost and not first[1]):
                            first = (c, lost)
                prev = cur
            if appends + breaks >= min_edits:
                rows.append(dict(path=path, edits=appends + breaks, appends=appends, breaks=breaks, lost=lost_total, commit=first[0] if first else None))
    finally:
        proc.stdin.close()
        proc.wait()
    for r in rows:
        if r["commit"]:
            rc, out = git(repo.root, "log", "-1", "--format=%h\t%cs\t%s", r["commit"])
            r["commit"], r["day"], r["subject"] = (out.strip().split("\t") + ["", "", ""])[:3]
    say(f"  prefix law: {len(rows)} record files with {min_edits}+ edits")
    return rows


# ------------------------------------------------------------------------------------------------------- replay
class Cache:
    def __init__(self, path, fresh=False):
        self.path = pathlib.Path(path)
        rows = [] if fresh else jl(self.path)
        self.d = {r["k"]: r for r in rows if "st" in r}
        self.audits = [r for r in rows if r.get("audit")]
        self.f = None
        self.mode = "w" if fresh else "a"        # fresh: the memo is rebuilt from nothing, so one run proves every number

    def audit(self, rerun, flaky, ids):
        """One line per replay that ran anything: how many runs were repeated and how many disagreed."""
        r = dict(k=f"audit-{len(self.audits) + 1}", audit=True, rerun=rerun, flaky=flaky, ids=sorted(set(ids)))
        self.audits.append(r)
        if self.f is None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.f = self.path.open(self.mode, encoding="utf8", newline="\n")
        self.f.write(json.dumps(r) + "\n")
        self.f.flush()

    def put(self, k, st, rc, out):
        r = dict(k=k, st=st, rc=rc, oh=h(st, out), n=out.count("\n") + 1 if out else 0, head=out[:300])
        self.d[k] = r
        if self.f is None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.f = self.path.open(self.mode, encoding="utf8", newline="\n")
        self.f.write(json.dumps(r) + "\n")
        self.f.flush()
        return r


def prepare(repo, probes):
    """Static pass: gate class, input paths, WIDE check. Sets p['static'] to REPLAY or the reason it will not run."""
    for p in probes:
        g = gate(p["cmd"])
        p["paths"] = []
        if g == "REPLAY":
            paths, why = paths_of(p["cmd"])
            if why:
                g = why
            elif any(repo.size_at_head(q) > MAXFILES for q in paths):
                g = "WIDE"
            else:
                p["paths"] = paths
        p["static"] = g
    return [p for p in probes if p["static"] == "REPLAY"]


def state_at(repo, rev, live, cache, jobs, stats, rng):
    """For one commit: each live probe's (input signature, cache row) or (None, None) if a path is absent.
    Runs only commands whose (command, input hashes) pair has never been seen; everything else is a cache hit."""
    allpaths = sorted({q for p in live for q in p["paths"]})
    res = repo.resolve(rev, allpaths)
    states, need = {}, {}
    for p in live:
        rs = [res[q] for q in p["paths"]]
        if any(r is None for r in rs):
            states[p["id"]] = (None, None)
            continue
        insig = h(*[f"{q}={r[3]}" for q, r in zip(p["paths"], rs)])
        key = h(p["cmd"], insig)
        states[p["id"]] = (insig, key)
        if key not in cache.d:
            need.setdefault(key, p)
    if need:
        tmp = pathlib.Path(tempfile.mkdtemp(prefix="assay_"))
        try:
            want = {q: res[q] for p in need.values() for q in p["paths"]}
            stats["extract_failed"] += repo.materialize(want, tmp)
            items = list(need.items())
            with ThreadPoolExecutor(max_workers=jobs) as ex:
                outs = list(ex.map(lambda kp: run_cmd(kp[1]["cmd"], tmp), items))
            for (key, p), (st, rc, out) in zip(items, outs):
                cache.put(key, st, rc, out)
            stats["ran"] += len(items)
            again = rng.sample(items, max(1, len(items) // 20)) if items else []     # determinism audit: re-run 5%
            for key, p in again:
                st, rc, out = run_cmd(p["cmd"], tmp)
                stats["rerun"] += 1
                if h(st, out) != cache.d[key]["oh"]:
                    stats["flaky"] += 1
                    stats["flaky_ids"].append(p["id"])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return {pid: (insig, cache.d[key] if key else None) for pid, (insig, key) in states.items()}


def classify(seq):
    """seq: one (insig, outsig) per snapshot, oldest first; (None, None) where the inputs were absent.
    Returns (class, edits, moves, held, events). edits: times the inputs changed between consecutive present
    snapshots. moves: times the answer changed. held: edits survived since the last move. events: one
    (index_before, index_after, edits_survived_before_this_move) per move."""
    present = [(i, a, b) for i, (a, b) in enumerate(seq) if a is not None]
    if not present:
        return "ABSENT", 0, 0, 0, []
    edits = moves = held = 0
    events = []
    for (i0, a0, b0), (i1, a1, b1) in zip(present, present[1:]):
        if a1 != a0:
            edits += 1
            if b1 != b0:
                moves += 1
                events.append((i0, i1, held))
                held = 0
            else:
                held += 1
    if seq[-1][0] is None:
        cls = "VANISHED"
    elif all(b.startswith("ERROR") for _, _, b in present):
        cls = "BROKEN"
    elif edits == 0:
        cls = "STILL"
    elif moves == 0:
        cls = "INVARIANT"
    elif moves == edits:
        cls = "ODOMETER"
    else:
        cls = "EVENT"
    return cls, edits, moves, held, events


def replay(repo, probes, snaps, cache, jobs=3, seed=7, say=print):
    live = prepare(repo, probes)
    stats = C.Counter()
    stats["flaky_ids"] = []
    rng = random.Random(seed)
    seqs = {p["id"]: [] for p in live}
    heads = {}
    for n, (rev, day) in enumerate(snaps, 1):
        t0, before = time.time(), stats["ran"]
        st = state_at(repo, rev, live, cache, jobs, stats, rng)
        for p in live:
            insig, row = st[p["id"]]
            seqs[p["id"]].append((insig, f"{row['st']}:{row['oh']}" if row else None))
            if row:
                heads.setdefault(p["id"], {})[len(seqs[p["id"]]) - 1] = (row["st"], row["head"], row["n"])
        say(f"  snapshot {n}/{len(snaps)} {day} {rev[:8]}: ran {stats['ran'] - before} new, {time.time() - t0:.0f}s")
    if stats["rerun"]:
        cache.audit(stats["rerun"], stats["flaky"], stats["flaky_ids"])
    flaky = {i for r in cache.audits for i in r["ids"]} | set(stats["flaky_ids"])
    for p in live:
        p["seq"] = seqs[p["id"]]
        p["heads"] = heads.get(p["id"], {})
        p["cls"], p["edits"], p["moves"], p["held"], p["events"] = classify(p["seq"])
        p["ratchet"] = ratchet(p)
        if p["id"] in flaky:            # the same command on the same files answered twice differently: set aside, never scored
            p["cls"], p["events"], p["ratchet"] = "FLAKY", [], None
    return live, stats


def as_int(head):
    """The answer as an integer, when the whole answer is one integer (or `N path`, as wc prints). Else None."""
    if not head or head[0] != "OK" or head[2] != 1:
        return None
    m = re.fullmatch(r"\s*(\d+)(\s+\S+)?\s*", head[1])
    return int(m.group(1)) if m else None


def ratchet(p):
    """For a probe whose every answer is one integer: how it moved. ups: moves upward. slips: one
    (index_before, index_after, ups_before_it, was, now) per downward move. run: ups since the last slip.
    A count that has only ever grown is a law too: it restates no single edit, it bounds all of them."""
    vals = [(i, as_int(p["heads"].get(i))) for i, (a, _) in enumerate(p["seq"]) if a is not None]
    if len(vals) < 2 or any(v is None for _, v in vals):
        return None
    ups, run, slips = 0, 0, []
    for (i0, v0), (i1, v1) in zip(vals, vals[1:]):
        if v1 > v0:
            ups += 1
            run += 1
        elif v1 < v0:
            slips.append((i0, i1, run, v0, v1))
            run = 0
    return dict(ups=ups, run=run, slips=slips, value=vals[-1][1])


def pin_slip(repo, p, snaps, slip, cache, stats, rng):
    """The first commit between two snapshots where the count is lower than at the commit before it. A count can
    rise and fall inside one interval, so this walks every commit instead of bisecting."""
    i0, i1, run, was, now = slip
    prev = was
    for c in repo.between(snaps[i0][0], snaps[i1][0]):
        insig, row = state_at(repo, c, [p], cache, 1, stats, rng)[p["id"]]
        v = as_int((row["st"], row["head"], row["n"])) if row else None
        if v is not None:
            if v < prev:
                rc, out = git(repo.root, "log", "-1", "--format=%h\t%cs\t%s", c)
                sha, day, subj = (out.strip().split("\t") + ["", "", ""])[:3]
                return dict(commit=sha, day=day, subject=subj[:140], was=prev, now=v)
            prev = v
    return None


def bisect(repo, p, snaps, ev, cache, stats, rng):
    """Pin one move to the first-parent commit where the answer first differs from the old one."""
    i0, i1, held = ev
    old = p["seq"][i0][1]
    commits = repo.between(snaps[i0][0], snaps[i1][0])
    if not commits:
        return None

    def sig(c):
        insig, row = state_at(repo, c, [p], cache, 1, stats, rng)[p["id"]]
        return insig, (f"{row['st']}:{row['oh']}" if row else "ABSENT")
    lo, hi = -1, len(commits) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if sig(commits[mid])[1] == old:
            lo = mid
        else:
            hi = mid
    c = commits[hi]
    prev = commits[hi - 1] if hi > 0 else snaps[i0][0]
    touched = sig(c)[0] != sig(prev)[0]        # engine check: the pinned commit must change the probe's inputs
    rc, out = git(repo.root, "log", "-1", "--format=%h\t%cs\t%s", c)
    sha, day, subj = (out.strip().split("\t") + ["", "", ""])[:3]
    return dict(commit=sha, day=day, subject=subj[:140], touched=touched, steps=len(commits))


# ----------------------------------------------------------------------------------------------------- analysis
def clones(live):
    """Probes that gave the same answer at every snapshot. 'moving': the shared answer changed at least once
    (strong evidence of one behaviour). 'twins': same files, same constant answer (indistinguishable so far)."""
    moving, twins = C.defaultdict(list), C.defaultdict(list)
    for p in live:
        if p["cls"] in ("ABSENT", "BROKEN", "FLAKY"):
            continue
        outs = tuple(b for _, b in p["seq"])
        if p["moves"] > 0:
            moving[outs].append(p["id"])
        else:
            twins[(outs, tuple(p["paths"]))].append(p["id"])
    return sorted((v for v in moving.values() if len(v) > 1), key=len, reverse=True), sorted((v for v in twins.values() if len(v) > 1), key=len, reverse=True)


def units_of(p, lo, hi):
    """(interval, path-set signature) units a probe noticed: one per move whose later snapshot index is in (lo, hi]."""
    return {(i1, q) for (i0, i1, _) in p["events"] if lo < i1 <= hi for q in p["paths"]}


def minimum_net(live, nsnap, seed=7, draws=2000):
    """Greedy cover: the fewest probes that notice every (day, file) move the whole net noticed in the first half
    of history; then how much of the second half's moves that set notices, against random sets of the same size."""
    mid = (nsnap - 1) // 2
    movers = [p for p in live if p["moves"]]
    train = {p["id"]: units_of(p, 0, mid) for p in movers}
    test = {p["id"]: units_of(p, mid, nsnap) for p in movers}
    universe = set().union(*train.values()) if train else set()
    all_test = set().union(*test.values()) if test else set()
    chosen, covered = [], set()
    while covered != universe:
        best = max(train, key=lambda k: (len(train[k] - covered), k))
        if not train[best] - covered:
            break
        chosen.append(best)
        covered |= train[best]
    if not chosen or not all_test:
        return dict(status="UNREPRESENTATIVE", why="no moves in one half of history", size=len(chosen), movers=len(movers))
    got = len(set().union(*(test[k] for k in chosen))) / len(all_test)
    rng = random.Random(seed)
    pool = [k for k in train if train[k]]
    null = sorted(len(set().union(*(test[k] for k in rng.sample(pool, len(chosen))))) / len(all_test) for _ in range(draws)) if len(pool) >= len(chosen) else []
    beat = sum(1 for x in null if x < got) / len(null) if null else None
    return dict(status="OK", size=len(chosen), movers=len(movers), train_units=len(universe), test_units=len(all_test), test_cover=round(got, 4),
                null_median=round(null[len(null) // 2], 4) if null else None, null_p95=round(null[int(len(null) * 0.95)], 4) if null else None,
                beats_share=round(beat, 4) if beat is not None else None, chosen=chosen)


def out_of_sample(live, nsnap):
    """Does a law mined on the first half of history keep holding on the second half, which it never saw?
    Laws: constant through k >= 1 edits in the first half. Scored only where the second half has edits.
    Laplace's rule of succession says a law that held k edits survives m more with chance (k+1)/(k+m+1)."""
    mid = (nsnap - 1) // 2
    laws, movers = [], []
    for p in live:
        tr, te = classify(p["seq"][:mid + 1]), classify(p["seq"][mid:])
        if te[1] == 0 or te[0] in ("ABSENT", "VANISHED", "BROKEN"):
            continue
        if tr[0] == "INVARIANT":
            laws.append((tr[1], te[1], te[2] == 0, p.get("where") == "bred"))
        elif tr[0] in ("EVENT", "ODOMETER"):
            movers.append(te[2] == 0)
    buckets = []
    for name, lo, hi in (("1-2", 1, 2), ("3-5", 3, 5), ("6-10", 6, 10), ("11+", 11, 10 ** 9)):
        g = [x for x in laws if lo <= x[0] <= hi]
        if g:
            buckets.append(dict(held=name, n=len(g), survived=sum(1 for x in g if x[2]), laplace=round(sum((k + 1) / (k + m + 1) for k, m, _, _ in g), 1)))
    strong = [x for x in laws if x[0] >= 3]
    return dict(mid_day_index=mid, laws=len(laws), laws_survived=sum(1 for x in laws if x[2]), strong=len(strong), strong_survived=sum(1 for x in strong if x[2]),
                strong_laplace=round(sum((k + 1) / (k + m + 1) for k, m, _, _ in strong), 1),
                movers=len(movers), movers_constant=sum(1 for x in movers if x), buckets=buckets,
                bred=dict(n=sum(1 for x in laws if x[3]), survived=sum(1 for x in laws if x[3] and x[2])),
                written=dict(n=sum(1 for x in laws if not x[3]), survived=sum(1 for x in laws if not x[3] and x[2])))


def stale_evidence(repo, live, snaps):
    """Notes whose own evidence has moved: the command a note or skill cites gives a different answer at HEAD
    than at the end of the day the note was last edited. Day resolution: a move on the edit day itself is missed."""
    files = {p["srcfile"] for p in live if p.get("srcfile")}
    if not files:
        return None
    rc, out = git(repo.root, "log", "--first-parent", "--diff-merges=first-parent", "--no-renames", "--name-only", "--format=%x01%cs")
    touch = {}
    for block in out.split("\x01"):
        lines = [x for x in block.splitlines() if x.strip()]
        for name in lines[1:]:
            if name in files and name not in touch:
                touch[name] = lines[0]
    days = [d for _, d in snaps]
    rows, checked = [], 0
    for p in live:
        day = touch.get(p.get("srcfile"))
        if not day or p["seq"][-1][0] is None:
            continue
        idx = next((i for i, d in enumerate(days) if d >= day), None)
        if idx is None or idx >= len(days) - 1 or p["seq"][idx][0] is None:
            continue
        checked += 1
        if p["seq"][idx][1] != p["seq"][-1][1]:
            then, now = p["heads"].get(idx), p["heads"].get(len(days) - 1)
            rows.append(dict(probe=p["id"], where=p.get("where"), file=p["srcfile"], edited=day, moves=sum(1 for e in p["events"] if e[1] > idx), cls=p["cls"],
                             then=f"{then[0]}: {short(then[1], 50)}" if then else "", now=f"{now[0]}: {short(now[1], 50)}" if now else "", cmd=p["cmd"]))
    rows.sort(key=lambda r: (r["cls"] == "ODOMETER", r["edited"], r["probe"]))
    return dict(checked=checked, moved=len(rows), moved_not_counter=sum(1 for r in rows if r["cls"] != "ODOMETER"), rows=rows)


def perm_diff(a, b, seed=7, draws=5000):
    """Mean(a) - mean(b) with a two-sided permutation p. None when either group is under 8."""
    if len(a) < 8 or len(b) < 8:
        return None
    obs = sum(a) / len(a) - sum(b) / len(b)
    pool, rng, hit = a + b, random.Random(seed), 0
    for _ in range(draws):
        rng.shuffle(pool)
        x, y = pool[:len(a)], pool[len(a):]
        if abs(sum(x) / len(x) - sum(y) / len(y)) >= abs(obs) - 1e-12:
            hit += 1
    return dict(diff=round(obs, 3), p=round((hit + 1) / (draws + 1), 4), n_a=len(a), n_b=len(b))


def short(s, n=70):
    s = " / ".join(x.strip() for x in str(s).splitlines() if x.strip())
    return (s[:n] + "...") if len(s) > n else s


def cell(s):
    return str(s).replace("|", "\\|").replace("`", "'")


def analyse(repo, probes, live, snaps, cache, stats, top=40, say=print):
    rng = random.Random(11)
    events = []
    for p in live:
        for ev in p["events"]:
            events.append((ev[2], ev[1], p["id"], p, ev))
    events.sort(key=lambda e: (-e[0], -e[1], e[2]))
    pinned, count, seen = [], C.Counter(), {}
    for held, i1, pid, p, ev in events:
        kind = "bred" if p.get("where") == "bred" else "written"
        if held < 2:
            break
        key = (kind, i1, tuple(p["paths"]))       # several probes seeing the same files move in the same interval: one event
        if key in seen:
            seen[key]["also"].append(pid)
            continue
        if count[kind] >= top:
            continue
        count[kind] += 1
        b = bisect(repo, p, snaps, ev, cache, stats, rng)
        before, after = p["heads"].get(ev[0]), p["heads"].get(ev[1])
        seen[key] = dict(probe=pid, kind=kind, cmd=p["cmd"], held=held, bits=round(math.log2(held + 2), 2), frm=snaps[ev[0]][1], to=snaps[ev[1]][1], also=[],
                         before=f"{before[0]}: {short(before[1])}" if before else "ABSENT", after=f"{after[0]}: {short(after[1])}" if after else "ABSENT", **(b or {}))
        pinned.append(seen[key])
    say(f"  pinned {len(pinned)} moves to commits")
    rats = sorted((p for p in live if p["ratchet"] and not p["ratchet"]["slips"] and p["ratchet"]["ups"] >= 3 and p["seq"][-1][0] is not None),
                  key=lambda p: (-p["ratchet"]["ups"], p["id"]))
    slips, seen_slip = [], set()
    for run, i1, pid, p, sl in sorted(((sl[2], sl[1], p["id"], p, sl) for p in live if p["ratchet"] for sl in p["ratchet"]["slips"]), key=lambda x: (-x[0], -x[1], x[2])):
        key = (i1, tuple(p["paths"]))
        if run < 2 or key in seen_slip or len(slips) >= top // 2:
            continue
        seen_slip.add(key)
        b = pin_slip(repo, p, snaps, sl, cache, stats, rng)
        slips.append({**dict(probe=pid, cmd=p["cmd"], grew=run, frm=snaps[sl[0]][1], to=snaps[sl[1]][1], was=sl[3], now=sl[4], kind="bred" if p.get("where") == "bred" else "written"), **(b or {})})
    say(f"  {len(rats)} ratchets, {len(slips)} slips pinned")
    static = C.Counter(p["static"] for p in probes)
    classes = C.Counter(p["cls"] for p in live)
    moving, twins = clones(live)
    scored = [p for p in live if p["cls"] not in ("ABSENT", "BROKEN", "FLAKY")]
    in_clone = sum(len(v) for v in moving) + sum(len(v) for v in twins)
    behaviours = len(scored) - (in_clone - len(moving) - len(twins))
    net = minimum_net(live, len(snaps))
    laws = sorted((p for p in live if p["cls"] == "INVARIANT" and p.get("where") != "bred"), key=lambda p: (-p["edits"], p["id"]))
    bredlaws = sorted((p for p in live if p["cls"] == "INVARIANT" and p.get("where") == "bred"), key=lambda p: (-p["edits"], p["id"]))
    last = len(snaps) - 1
    by = {}
    for field in ("born", "reactor", "where", "living"):
        t = C.defaultdict(C.Counter)
        for p in live:
            if p.get(field) is not None:
                t[str(p[field])][p["cls"]] += 1
        by[field] = {k: dict(v) for k, v in t.items()}
    alive = {"INVARIANT", "EVENT", "ODOMETER", "STILL"}
    judge = {}
    for score in ("use", "fas"):
        a = [p[score] for p in live if p.get(score) is not None and p["cls"] in alive]
        b = [p[score] for p in live if p.get(score) is not None and p["cls"] not in alive]
        judge[score] = perm_diff(a, b) or dict(status="UNREPRESENTATIVE", n_a=len(a), n_b=len(b))
        a = [p[score] for p in live if p.get(score) is not None and p["cls"] in ("INVARIANT", "EVENT")]
        b = [p[score] for p in live if p.get(score) is not None and p["cls"] == "ODOMETER"]
        judge[score + "_selective_vs_odometer"] = perm_diff(a, b) or dict(status="UNREPRESENTATIVE", n_a=len(a), n_b=len(b))
    keep = [p for p in live if p.get("living") == "KEEP"]
    kill = [p for p in live if p.get("living") == "KILL"]
    judge["living"] = dict(keep=dict(C.Counter(p["cls"] for p in keep)), kill=dict(C.Counter(p["cls"] for p in kill)))
    a = [1.0 if p["cls"] in alive else 0.0 for p in keep]
    b = [1.0 if p["cls"] in alive else 0.0 for p in kill]
    judge["living_alive_share"] = perm_diff(a, b) or dict(status="UNREPRESENTATIVE", n_a=len(a), n_b=len(b))
    return dict(
        at=time.strftime("%Y-%m-%dT%H:%M:%S"), repo=str(repo.root), head=snaps[-1][0], snapshots=[list(s) for s in snaps],
        probes=len(probes), static=dict(static), replayed=len(live), classes=dict(classes),
        classes_written=dict(C.Counter(p["cls"] for p in live if p.get("where") != "bred")),
        commands_run=stats["ran"], rerun=sum(r["rerun"] for r in cache.audits), flaky=sum(r["flaky"] for r in cache.audits),
        flaky_ids=sorted({i for r in cache.audits for i in r["ids"]}), extract_failed=stats["extract_failed"],
        scored=len(scored), behaviours=behaviours, moving_clone_families=moving, twin_families=twins, clone_share=round((len(scored) - behaviours) / len(scored), 4) if scored else None,
        total_edits=sum(p["edits"] for p in live), total_moves=sum(p["moves"] for p in live),
        pinned=pinned, pinned_touched=sum(1 for e in pinned if e.get("touched")),
        laws=[dict(probe=p["id"], cmd=p["cmd"], edits=p["edits"], answer=(lambda x: f"{x[0]}: {short(x[1])}" if x else "")(p["heads"].get(last))) for p in laws[:top]],
        laws_total=len(laws), net=net, by=by, judge=judge,
        ratchets_total=len(rats), ratchets=[dict(probe=p["id"], cmd=p["cmd"], ups=p["ratchet"]["ups"], value=p["ratchet"]["value"]) for p in rats[:top]], slips=slips,
        integer_probes=sum(1 for p in live if p["ratchet"]), slipped_probes=sum(1 for p in live if p["ratchet"] and p["ratchet"]["slips"]),
        bred_laws=[dict(probe=p["id"], cmd=p["cmd"], edits=p["edits"], answer=(lambda x: f"{x[0]}: {short(x[1])}" if x else "")(p["heads"].get(last))) for p in bredlaws[:top * 10]],
        bred_laws_total=len(bredlaws), bred_laws_strong=sum(1 for p in bredlaws if p["edits"] >= 5),
        bred_by_reactor={k: dict(v) for k, v in by["reactor"].items() if k.startswith("assay:")},
        oos=out_of_sample(live, len(snaps)), stale=stale_evidence(repo, live, snaps))


# ------------------------------------------------------------------------------------------------------- output
def write_outputs(out, probes, live, res, prereg=None, nat=None):
    out.mkdir(parents=True, exist_ok=True)
    if nat:
        with (out / "breaks.tsv").open("w", encoding="utf8", newline="\n") as f:
            f.write("day\tcommit\tfile\tlaw\theld_versions\twhat\tput_back_by\thours_broken\tregrown_by\tregrown_hours\tsubject\n")
            for b in sorted(nat["breaks"], key=lambda b: (-b["held"], b["at"])):
                f.write("\t".join(str(v).replace("\t", " ").replace("\n", " ") for v in (
                    time.strftime("%Y-%m-%d", time.gmtime(b["at"])), b["commit"], b["path"], b["law"], b["held"], b.get("note", ""), b.get("repaired", ""), b.get("hours", ""),
                    b.get("regrown", ""), b.get("regrown_hours", ""), b["subject"])) + "\n")
    with (out / "probes.tsv").open("w", encoding="utf8", newline="\n") as f:
        f.write("probe\tclass\tedits\tmoves\theld\tborn\treactor\tcited\tpaths\tcommand\n")
        lv = {p["id"]: p for p in live}
        for p in sorted(probes, key=lambda p: p["id"]):
            q = lv.get(p["id"])
            f.write("\t".join(str(x).replace("\t", " ").replace("\n", " ") for x in (
                p["id"], q["cls"] if q else p["static"], q["edits"] if q else "", q["moves"] if q else "", q["held"] if q else "",
                p.get("born", ""), p.get("reactor") or "", p.get("cited", 1), " ".join(p.get("paths") or []), p["cmd"])) + "\n")
    with (out / "events.tsv").open("w", encoding="utf8", newline="\n") as f:
        f.write("held_edits\tbits\tbetween\tcommit\tcommit_day\tprobe\tbefore\tafter\tsubject\tcommand\n")
        for e in res["pinned"]:
            f.write("\t".join(str(x).replace("\t", " ").replace("\n", " ") for x in (
                e["held"], e["bits"], f"{e['frm']}..{e['to']}", e.get("commit", ""), e.get("day", ""), e["probe"], e["before"], e["after"], e.get("subject", ""), e["cmd"])) + "\n")
    rows = []
    for p in sorted(live, key=lambda p: p["id"]):       # one character per snapshot: . absent, o first seen, - no edit, h edit held, M moved, x error
        s, seen, prev = "", False, None
        for a, b in p["seq"]:
            if a is None:
                s += "."
            elif not seen:
                s += "x" if b.startswith("ERROR") else "o"
            elif a == prev[0]:
                s += "x" if b.startswith("ERROR") else "-"
            else:
                s += "M" if b != prev[1] else ("x" if b.startswith("ERROR") else "h")
            if a is not None:
                seen, prev = True, (a, b)
        last = p["heads"].get(len(p["seq"]) - 1)
        rows.append(dict(id=p["id"], cls=p["cls"], edits=p["edits"], moves=p["moves"], held=p["held"], where=p.get("where"), cmd=p["cmd"], s=s, now=short(last[1], 120) if last else ""))
    (out / "timeline.json").write_text(json.dumps(dict(days=[d for _, d in res["snapshots"]], rows=rows), separators=(",", ":")) + "\n", encoding="utf8", newline="\n")
    by = C.defaultdict(list)
    lv = {p["id"]: p for p in live}
    for p in probes:
        if p.get("where") in ("library", "killed"):
            by[p["src"]].append(p)
    if by:      # what each skill's commands did: the record of real use the soup never had
        with (out / "evidence.tsv").open("w", encoding="utf8", newline="\n") as f:
            f.write("skill\tfate\tborn\treactor\tliving_judge\tcommands\treplayed\tbehaviour\tmost_edits_survived\tmoves\n")
            for name in sorted(by):
                ps = by[name]
                got = [lv[p["id"]] for p in ps if p["id"] in lv]
                beh = C.Counter(q["cls"] for q in got)
                f.write("\t".join(str(v) for v in (name, ps[0]["where"], ps[0].get("born") or "", ps[0].get("reactor") or "", ps[0].get("living") or "", len(ps), len(got),
                                                    " ".join(f"{k}:{n}" for k, n in sorted(beh.items())) or "NOT-REPLAYED:" + ",".join(sorted({p["static"] for p in ps})),
                                                    max((q["edits"] for q in got if q["cls"] == "INVARIANT"), default=""), sum(q["moves"] for q in got))) + "\n")
    if res.get("prefix"):
        with (out / "prefix.tsv").open("w", encoding="utf8", newline="\n") as f:
            f.write("file\tedits\tappends\tprefix_breaks\tlines_lost\tcommit\tday\tsubject\n")
            for x in sorted(res["prefix"], key=lambda x: x["path"]):
                f.write("\t".join(str(v).replace("\t", " ") for v in (x["path"], x["edits"], x["appends"], x["breaks"], x["lost"], x.get("commit") or "", x.get("day", ""), x.get("subject", ""))) + "\n")
    if res.get("stale"):
        with (out / "stale.tsv").open("w", encoding="utf8", newline="\n") as f:
            f.write("note_last_edited\tprobe\tclass\tmoves_since\tthen\tnow\tfile\tcommand\n")
            for x in res["stale"]["rows"]:
                f.write("\t".join(str(v).replace("\t", " ").replace("\n", " ") for v in (x["edited"], x["probe"], x["cls"], x["moves"], x["then"], x["now"], x["file"], x["cmd"])) + "\n")
    (out / "run.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf8", newline="\n")
    (out / "ASSAY.md").write_text(render(res, prereg, nat), encoding="utf8", newline="\n")


def render(r, prereg=None, nat=None):
    s, c, n = r["static"], r["classes"], r["net"]
    order = ["INVARIANT", "EVENT", "ODOMETER", "STILL", "VANISHED", "BROKEN", "ABSENT"]
    L = [f"# Assay ({r['at'][:10]}, generated by assay.py; do not edit)", ""]
    if nat:
        L += native.render(nat) + ["", "# The probes: commands the skills and notes cite, replayed across history", ""]
    L += [
         f"{r['probes']} distinct backticked commands were read from the sources. {r['replayed']} passed the read-only gate with files that can be pinned, "
         f"and each was replayed at {len(r['snapshots'])} commits of this repo ({r['snapshots'][0][1]} to {r['snapshots'][-1][1]}, first-parent, HEAD {r['head'][:8]}). "
         f"{r['commands_run']} command runs; the rest were cache hits, because a command whose files have the same git hashes gives the same answer. "
         f"No model was called and nothing in the repo was written.", "",
         "Not replayed: " + ", ".join(f"{k} {v}" for k, v in sorted(s.items(), key=lambda x: -x[1]) if k != "REPLAY") + ". "
         "(UNSAFE: refused by the gate. HISTORY: reads git itself. SCRIPT: runs a script with unknown inputs. WIDE: names a folder over "
         f"{MAXFILES} files. CLOCK: reads file times. OFFREPO, TEMPLATE, NO-TARGET, UNPARSED: nothing to pin.)", "",
         "## What each probe did", "",
         "| class | probes | meaning |", "|---|---|---|"]
    mean = {"INVARIANT": "files changed, answer never moved: a law that held", "EVENT": "answer moved on some edits, held on others: a detector",
            "ODOMETER": "answer moved on every edit: a counter", "STILL": "its files never changed in the window: no evidence",
            "VANISHED": "its file is not in git at HEAD", "BROKEN": "errors at every commit", "ABSENT": "its file was never in git at these commits"}
    L += [f"| {k} | {c.get(k, 0)} | {mean[k]} |" for k in order]
    if c.get("FLAKY"):
        L.append(f"| FLAKY | {c['FLAKY']} | answered twice differently on the same files: set aside, not scored |")
    L += ["", f"Across all probes: {r['total_edits']} times a probe's files changed between snapshots, {r['total_moves']} times an answer moved. "
          f"Determinism audit (over the life of the replay memo): {r['rerun']} runs repeated, {r['flaky']} differed. Files that failed to extract: {r['extract_failed']}.", "",
          "## Long-held answers that changed", "",
          "Each row is a probe whose answer had survived `held` changes to its files and then moved. The commit is the first one (first-parent) "
          "where the answer differs, found by bisection. This is where to look first: a law broke, or a fact changed, on that commit.", "",
          "`seen by` counts the probes on the same files that moved in the same interval; the row shows the one that had held longest.", "",
          "| held | commit | day | probe | seen by | before | after | commit subject |", "|---|---|---|---|---|---|---|---|"]
    for e in r["pinned"]:
        if e.get("kind") != "bred":
            L.append(f"| {e['held']} | `{e.get('commit', '?')}` | {e.get('day', '')} | `{cell(e['probe'])}` | {1 + len(e.get('also', []))} | {cell(e['before'])} | {cell(e['after'])} | {cell(e.get('subject', ''))[:90]} |")
    L += ["", f"Engine check: {r['pinned_touched']} of {len(r['pinned'])} pinned commits (this table and the bred one below) change the probe's own input files (must be all).", "",
          f"## Laws still standing ({r['laws_total']})", "",
          "Answers that never moved while their files changed `edits` times. The top rows are the cheapest real tests this repo does not have: "
          "each already passed that many times, unasked. Promoting one into a registered test is Max's call.", "",
          "| edits survived | probe | answer now | command |", "|---|---|---|---|"]
    for e in r["laws"][:25]:
        L.append(f"| {e['edits']} | `{cell(e['probe'])}` | {cell(e['answer'])} | `{cell(e['cmd'])[:110]}` |")
    if r.get("integer_probes"):
        L += ["", f"## Counts that only ever grew ({r['ratchets_total']} ratchets)", "",
              f"{r['integer_probes']} probes answer with one integer at every snapshot. {r['ratchets_total']} of them moved 3 or more times and never once downward: "
              f"a ratchet, which `check` guards as \"never below its value at HEAD\". {r['slipped_probes']} integer probes went down at least once. "
              "A count that had only grown and then shrank is a row removed, a file rewritten, or a fact withdrawn; the commit is the first where the count is lower than at the commit before.", "",
              "| grew | commit | day | probe | was | now | commit subject |", "|---|---|---|---|---|---|---|"]
        L += [f"| {e['grew']} | `{e.get('commit', '?')}` | {e.get('day', '')} | `{cell(e['probe'])}` | {e.get('was')} | {e.get('now')} | {cell(e.get('subject', ''))[:90]} |" for e in r["slips"]]
        L += ["", "Longest ratchets: " + ", ".join(f"`{cell(e['probe'])}` ({e['ups']} up, now {e['value']})" for e in r["ratchets"][:8]) + "."]
    if r.get("bred_by_reactor"):
        L += ["", f"## Laws nobody wrote ({r['bred_laws_total']} held; {r['bred_laws_strong']} through 5 or more edits)", "",
              "Assay bred its own candidates the way the soup does, one real file times one mechanical reactor, and let history rule: "
              "no judge, no model. A bred law is a property of a file that survived every edit in the window.", "",
              "| reactor | bred | law | detector | counter | still |", "|---|---|---|---|---|---|"]
        for k, v in sorted(r["bred_by_reactor"].items()):
            L.append(f"| {k[6:]} | {sum(v.values())} | {v.get('INVARIANT', 0)} | {v.get('EVENT', 0)} | {v.get('ODOMETER', 0)} | {v.get('STILL', 0)} |")
        common = sorted(k[6:] for k, v in r["bred_by_reactor"].items() if sum(v.values()) >= 10 and v.get("INVARIANT", 0) / sum(v.values()) >= 0.9)
        rare = [e for e in r["bred_laws"] if e["probe"].split(":")[1] not in common]
        L += ["", ("Nearly every file obeys " + ", ".join(f"`{x}`" for x in common) + ", so those are stated once in the table above and their exceptions are the news. " if common else "")
              + "The longest-held of the rest:", "", "| edits survived | bred law | answer now |", "|---|---|---|"]
        L += [f"| {e['edits']} | `{cell(e['probe'][5:])}` | {cell(e['answer'])} |" for e in rare[:20]]
        L += ["", "**Bred laws that broke** (held, then moved; pinned the same way):", "", "| held | commit | day | bred law | before | after | commit subject |", "|---|---|---|---|---|---|---|"]
        for e in [e for e in r["pinned"] if e.get("kind") == "bred"][:25]:
            L.append(f"| {e['held']} | `{e.get('commit', '?')}` | {e.get('day', '')} | `{cell(e['probe'][5:])}` | {cell(e['before'])} | {cell(e['after'])} | {cell(e.get('subject', ''))[:90]} |")
    o = r.get("oos")
    if o:
        L += ["", "## Do mined laws keep holding? (out of sample)", "",
              f"Laws were mined on the first half of the snapshots only, then scored on the second half, which they never saw. "
              f"{o['laws']} first-half laws had their files edited again in the second half; {o['laws_survived']} still held at the end "
              + (f"({o['laws_survived'] / o['laws']:.0%}). " if o["laws"] else ". ")
              + f"Of {o['movers']} probes that had already moved in the first half, {o['movers_constant']} stayed constant in the second"
              + (f" ({o['movers_constant'] / o['movers']:.0%})." if o["movers"] else "."), "",
              "| edits held in first half | laws | survived second half | Laplace's rule expected |", "|---|---|---|---|"]
        L += [f"| {b['held']} | {b['n']} | {b['survived']} | {b['laplace']} |" for b in o["buckets"]]
        L += ["", f"Written probes: {o['written']['survived']} of {o['written']['n']} laws survived. Bred: {o['bred']['survived']} of {o['bred']['n']}. "
              "Laplace's rule of succession treats each edit as an independent trial; where the observed column is above it, a law that has held is safer than a coin that has landed heads that often."]
    pf = r.get("prefix")
    if pf:
        chains = [x for x in pf if x["path"].endswith(".chain.jsonl")]
        clean = [x for x in pf if not x["breaks"]]
        L += ["", "## The append-only law, checked on every commit", "",
              f"{len(pf)} record files (.jsonl .tsv .csv .log, in the root repo at HEAD) were changed 3 or more times. For each, every first-parent commit that touched it was checked: "
              f"do the new bytes begin with the old bytes? {len(clean)} files were append-only at every commit. "
              f"Of the {len(chains)} named `*.chain.jsonl`, {sum(1 for x in chains if not x['breaks'])} were append-only at every commit and {sum(1 for x in chains if x['lost'])} lost at least one earlier line at some commit.", "",
              "Rows below are facts about bytes, not verdicts: a merge that interleaves two branches' rows breaks the prefix without losing a line, and a recorded torn-tail set-aside is allowed. `lost` is old lines no longer present after the commit.", "",
              "| file | edits | prefix breaks | lines lost | first commit that lost lines (or first break) | day | subject |", "|---|---|---|---|---|---|---|"]
        rows = sorted((x for x in pf if x["breaks"]), key=lambda x: (not x["path"].endswith(".chain.jsonl"), -x["lost"], -x["breaks"], x["path"]))
        L += [f"| `{cell(x['path'])}` | {x['edits']} | {x['breaks']} | {x['lost']} | `{x.get('commit') or ''}` | {x.get('day', '')} | {cell(x.get('subject', ''))[:80]} |" for x in rows[:30]]
        if len(rows) > 30:
            L.append(f"\n{len(rows) - 30} more in `prefix.tsv`.")
    st = r.get("stale")
    if st:
        L += ["", "## Notes whose own evidence has moved", "",
              f"{st['checked']} probes sit in a note or skill that was last edited before the newest snapshot. For {st['moved']} of them the cited command now gives a different answer "
              f"than at the end of the day the note was last edited ({st['moved_not_counter']} are not plain counters). The note may still be right; its evidence is no longer what its author saw.", "",
              "| note last edited | probe | class | answer then | answer now |", "|---|---|---|---|---|"]
        L += [f"| {x['edited']} | `{cell(x['probe'])}` | {x['cls']} | {cell(x['then'])} | {cell(x['now'])} |" for x in st["rows"][:25]]
        if len(st["rows"]) > 25:
            L.append(f"\n{len(st['rows']) - 25} more in `stale.tsv`.")
    L += ["", "## Same behaviour", "",
          f"{r['scored']} probes answered at some commit; they show {r['behaviours']} distinct behaviours (clone share {r['clone_share']}). "
          f"{len(r['moving_clone_families'])} families moved together at every snapshot; {len(r['twin_families'])} families read the same files and gave the same constant answer.", ""]
    for fam in r["moving_clone_families"][:8]:
        L.append(f"- moved together ({len(fam)}): " + ", ".join(f"`{x}`" for x in fam[:6]) + (" ..." if len(fam) > 6 else ""))
    for fam in r["twin_families"][:6]:
        L.append(f"- constant twins ({len(fam)}): " + ", ".join(f"`{x}`" for x in fam[:6]) + (" ..." if len(fam) > 6 else ""))
    L += ["", "## The minimum net", ""]
    if n.get("status") == "OK":
        L += [f"{n['size']} probes notice every (day, file) move that all {n['movers']} moving probes noticed in the first half of history ({n['train_units']} moves). "
              f"On the second half, which they were not picked on, they notice {n['test_cover']:.0%} of {n['test_units']} moves; random sets of {n['size']} moving probes notice "
              f"{n['null_median']:.0%} at the median and {n['null_p95']:.0%} at the 95th percentile (the picked set beats {n['beats_share']:.0%} of them). "
              "A move noticed is not a fault found; this measures redundancy among change detectors, nothing more.", "",
              "The net: " + ", ".join(f"`{x}`" for x in n["chosen"][:40]) + (" ..." if len(n["chosen"]) > 40 else "")]
    else:
        L.append(f"{n.get('status')}: {n.get('why')}")
    if r["by"].get("born") or r["by"].get("reactor"):
        L += ["", "## What this says back to the soup", ""]
        for field, title in (("born", "By birth"), ("where", "By fate (library = kept, killed = the archive)"), ("living", "By the living judge's verdict")):
            t = r["by"].get(field) or {}
            if t:
                L += [f"**{title}.**", "", "| | " + " | ".join(order) + " |", "|---|" + "---|" * len(order)]
                L += [f"| {k} | " + " | ".join(str(v.get(o, 0)) for o in order) + " |" for k, v in sorted(t.items())]
                L.append("")
        t = r["by"].get("reactor") or {}
        rows = sorted(((k, v, sum(v.values())) for k, v in t.items() if sum(v.values()) >= 8), key=lambda x: -(x[1].get("INVARIANT", 0) + x[1].get("EVENT", 0)) / x[2])
        if rows:
            L += ["**By reactor (8 or more replayed probes), ordered by the share that became a law or a detector.**", "", "| reactor | probes | law or detector | counter | still | vanished, broken or absent |", "|---|---|---|---|---|---|"]
            L += [f"| {k} | {tot} | {(v.get('INVARIANT', 0) + v.get('EVENT', 0)) / tot:.0%} | {v.get('ODOMETER', 0) / tot:.0%} | {v.get('STILL', 0) / tot:.0%} | {(v.get('VANISHED', 0) + v.get('BROKEN', 0) + v.get('ABSENT', 0)) / tot:.0%} |" for k, v, tot in rows]
            L.append("")
        j = r["judge"]
        L.append("**Did the judges' opinions predict behaviour?** Each line is a difference in means with a two-sided permutation p; UNREPRESENTATIVE means a group had under 8.")
        L.append("")
        names = {"use": "automated judge's usefulness score, probes that answer vs probes that are vanished, broken or absent",
                 "fas": "automated judge's fascination score, same split",
                 "use_selective_vs_odometer": "usefulness score, laws and detectors vs counters", "fas_selective_vs_odometer": "fascination score, laws and detectors vs counters",
                 "living_alive_share": "share of probes that answer, living judge KEEP vs KILL"}
        for k, title in names.items():
            v = j.get(k) or {}
            L.append(f"- {title}: " + (f"difference {v['diff']:+}, p = {v['p']} (n {v['n_a']} vs {v['n_b']})" if "diff" in v else f"UNREPRESENTATIVE (n {v.get('n_a')} vs {v.get('n_b')})"))
    if prereg:
        L += ["", "## Predictions written before the replay", "", f"Sealed in `PREREG.md` (sha256 {prereg['sha'][:16]}...). Outcomes are computed from the numbers above by `assay.py`.", ""]
        L += [f"- **{p['id']} {p['outcome']}**: {p['text']} Observed: {p['observed']}." for p in prereg["rows"]]
    L += ["", "## What this is not", "",
          "A probe that moved is not a fault found, and a law that held is not a law that matters: both are facts about behaviour over "
          f"{len(r['snapshots'])} daily snapshots, and a person still has to read the row. Paths are taken from each command's argv; a command that reads a file it does not name is scored on the wrong inputs. "
          "Probes refused by the gate (most are inline `python -c`) are not scored at all.", "",
          "Kill: if Max reads the first 20 rows of \"Long-held answers that changed\" and fewer than 3 are worth knowing, the ranking is finding edits, not events, and this page should be called a change log.", ""]
    return "\n".join(L)


def check_prereg(path, r):
    p = pathlib.Path(path)
    if not p.exists():
        return None
    sha = hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    c, n, j = r["classes_written"], r["net"], r["judge"]
    three = {k: c.get(k, 0) for k in ("INVARIANT", "EVENT", "ODOMETER")}
    rows = []

    def add(pid, text, ok, observed):
        rows.append(dict(id=pid, text=text, outcome="HELD" if ok is True else ("FAILED" if ok is False else "UNREPRESENTATIVE"), observed=observed))
    add("P1", "Fewer than 10% of scored probes are behavioural clones of another.", (r["clone_share"] < 0.10) if r["clone_share"] is not None else None, f"clone share {r['clone_share']}")
    add("P2", "Among written probes (not bred), ODOMETER is the largest of the three classes INVARIANT, EVENT, ODOMETER.", max(three, key=three.get) == "ODOMETER" if sum(three.values()) else None, str(three))
    add("P3", "The minimum net picked on the first half notices more second-half moves than 95% of random sets of its size.",
        (n["beats_share"] >= 0.95) if n.get("beats_share") is not None else None, f"beats {n.get('beats_share')} of random sets; covers {n.get('test_cover')}")
    u = j.get("use") or {}
    add("P4", "The automated judge's usefulness score does not separate probes that answer from probes that do not (permutation p above 0.05).",
        (u["p"] > 0.05) if "p" in u else None, f"difference {u.get('diff')}, p {u.get('p')}, n {u.get('n_a')} vs {u.get('n_b')}")
    add("P5", "At least 99% of repeated runs reproduce the same output.", (1 - r["flaky"] / r["rerun"] >= 0.99) if r["rerun"] else None, f"{r['flaky']} of {r['rerun']} differed")
    lv = j.get("living_alive_share") or {}
    add("P6", "The living judge's KEEP and KILL do not differ in the share of probes that answer (permutation p above 0.05).",
        (lv["p"] > 0.05) if "p" in lv else None, f"difference {lv.get('diff')}, p {lv.get('p')}, n {lv.get('n_a')} vs {lv.get('n_b')}")
    o = r.get("oos") or {}
    if o.get("strong") and o.get("movers"):
        rate, base = o["strong_survived"] / o["strong"], o["movers_constant"] / o["movers"]
        add("P7", "Laws that held 3 or more edits in the first half survive the second half at 80% or more, and at least 20 points above the share of first-half movers that stay constant.",
            rate >= 0.80 and rate - base >= 0.20, f"{o['strong_survived']} of {o['strong']} laws survived ({rate:.0%}); {o['movers_constant']} of {o['movers']} movers stayed constant ({base:.0%})")
        add("P8", "Laplace's rule of succession under-predicts: more of those laws survive than it expects.",
            o["strong_survived"] > o["strong_laplace"], f"{o['strong_survived']} survived, Laplace expected {o['strong_laplace']}")
    else:
        add("P7", "Laws that held 3 or more edits in the first half survive the second half at 80% or more, and at least 20 points above movers.", None, f"laws {o.get('strong')}, movers {o.get('movers')}")
        add("P8", "Laplace's rule of succession under-predicts survival.", None, f"laws {o.get('strong')}")
    s = r.get("standing") or {}
    add("P9", "At least 90% of the standing laws whose files are clean give the same answer on the working tree as in the replay.",
        (s["reproduce_live"] / s["calibrated"] >= 0.90) if s.get("calibrated") else None, f"{s.get('reproduce_live')} of {s.get('calibrated')} reproduce")
    pf = r.get("prefix")
    chains = [x for x in pf if x["path"].endswith(".chain.jsonl")] if pf else []
    add("P10", "At least one `*.chain.jsonl` file shows a prefix break at some first-parent commit (bytes alone do not prove append-only through merges).",
        any(x["breaks"] for x in chains) if chains else None, f"{sum(1 for x in chains if x['breaks'])} of {len(chains)} chains have a break; {sum(1 for x in chains if x['lost'])} lost a line")
    return dict(sha=sha, rows=rows)


# ------------------------------------------------------------------------------------------------------ commands
def default_sources(root):
    return ["skills", "md:brain"] if (pathlib.Path(root) / "skill-library").is_dir() else ["md:."]


def cmd_run(a):
    global SH
    SH = find_sh()
    repo = Repo(a.repo)
    out = pathlib.Path(a.out)
    probes = load_sources(repo.root, a.source or default_sources(repo.root))
    if a.limit:
        probes = probes[:a.limit]
    snaps = repo.snapshots(a.snapshots)
    print(f"assay: {len(probes)} distinct commands, {len(snaps)} snapshots {snaps[0][1]}..{snaps[-1][1]}, shell {SH}")
    bred = breed(repo, snaps, a.breed, {p["cmd"] for p in probes})
    probes += bred
    res_bred_files = len({b["id"].split(":", 2)[2] for b in bred})
    print(f"assay: bred {len(bred)} candidate laws for the {res_bred_files} most-edited text files (cap {a.breed}; a file needs 3 or more edits)")
    cache = Cache(out / "cache.jsonl", fresh=getattr(a, "fresh", False))
    live, stats = replay(repo, probes, snaps, cache, jobs=a.jobs)
    res = analyse(repo, probes, live, snaps, cache, stats, top=a.top)
    res["bred"], res["bred_files"] = len(bred), res_bred_files
    if not a.no_prefix:
        res["prefix"] = prefix_laws(repo)
    nat = None
    if not a.no_native:
        nat = native.mine(repo.root, say=print, merges=getattr(a, "merges", False))
        nat["acks"] = jl(out / "acks.jsonl")              # rulings a person has given: remembered, never asked twice
        res["native"] = dict(files=nat["files"], commits=nat["commits"], skipped_large=nat["skipped_large"], score=nat["score"],
                             laws=sum(len(v) for v in nat["laws"].values()), law_files=len(nat["laws"]), breaks=len(nat["breaks"]))
        rc, every = git(repo.root, "rev-list", "--count", "HEAD")
        if not nat["merges"] and int(every.strip() or 0) > 2 * nat["commits"]:
            print(f"native: {int(every) - nat['commits']} of {every.strip()} commits are inside merges and were not read; --merges reads them")
        print(f"native: {nat['files']} files, {res['native']['laws']} laws, {len(nat['breaks'])} breaks, {nat['score']['alarms']} of laws held {native.LAW_AT}+")
    laws = standing_laws(repo, live, snaps)
    res["standing"] = dict(total=len(laws), calibrated=sum(1 for x in laws if x["live_ok"] is not None), reproduce_live=sum(1 for x in laws if x["live_ok"]),
                           machine_bound=sum(1 for x in laws if x["live_ok"] is False))
    prereg = check_prereg(out / "PREREG.md", res)
    if prereg:
        res["prereg"] = prereg
    write_outputs(out, probes, live, res, prereg, nat)
    (out / "laws.json").write_text(json.dumps(dict(at=res["at"], head=res["head"], snapshots=len(snaps), laws=laws, native=nat["laws"] if nat else {}, families=nat["families"] if nat else {}), indent=0) + "\n", encoding="utf8", newline="\n")
    with (out / "history.jsonl").open("a", encoding="utf8", newline="\n") as f:        # append-only: one line per run, so trends show
        f.write(json.dumps(dict(at=res["at"], head=res["head"][:12], snapshots=len(snaps), probes=res["probes"], replayed=res["replayed"], classes=res["classes"],
                                laws=res["laws_total"], bred_laws=res["bred_laws_total"], ratchets=res["ratchets_total"], standing=res["standing"],
                                moves=res["total_moves"], edits=res["total_edits"], flaky=res["flaky"],
                                prereg={r["id"]: r["outcome"] for r in prereg["rows"]} if prereg else None)) + "\n")
    print(f"standing laws {res['standing']}")
    print(f"classes {res['classes']}; pinned {len(res['pinned'])}; laws {res['laws_total']}; behaviours {res['behaviours']}/{res['scored']}; flaky {res['flaky']}/{res['rerun']}")
    print(f"wrote {out / 'ASSAY.md'}")
    if res["pinned_touched"] != len(res["pinned"]):
        print("ENGINE CHECK FAILED: a pinned commit does not change its probe's inputs")
        return 2
    return 0


def dirty_paths(root):
    """Files that differ from HEAD in the working tree (modified, added, deleted, untracked), repo-relative."""
    rc, out = git(root, "status", "--porcelain", "-z", "--untracked-files=all")
    names, skip = set(), False
    for ent in out.split("\0"):
        if skip:
            skip = False
            continue
        if len(ent) > 3:
            names.add(ent[3:].replace("\\", "/").rstrip("/"))
            skip = ent[0] in "RC"
    return names


def touches(law_paths, changed):
    return any(c == q or c.startswith(q + "/") or q.startswith(c + "/") for q in law_paths for c in changed)


def standing_laws(repo, live, snaps):
    """Every law that holds at HEAD, with the answer it has always given. Each is then run once on the working
    tree: where its files are clean and the answer still differs, the law depends on this machine (line endings,
    locale) and is marked live_ok false, so `check` never raises a false alarm from it."""
    last = len(snaps) - 1
    dirty = dirty_paths(repo.root)
    laws = []
    for p in live:
        if p["cls"] != "INVARIANT" or p["seq"][-1][0] is None:
            continue
        st, head, n = p["heads"][last]
        laws.append(dict(id=p["id"], kind="law", cmd=p["cmd"], paths=p["paths"], edits=p["edits"], oh=p["seq"][-1][1].split(":", 1)[1], answer=f"{st}: {short(head, 90)}", bred=p.get("where") == "bred"))
    for p in live:
        r = p.get("ratchet")
        if r and not r["slips"] and r["ups"] >= 3 and p["seq"][-1][0] is not None and p["cls"] != "FLAKY":
            laws.append(dict(id=p["id"], kind="ratchet", cmd=p["cmd"], paths=p["paths"], edits=r["ups"], floor=r["value"], oh=p["seq"][-1][1].split(":", 1)[1],
                             answer=f"never below {r['value']} (grew {r['ups']} times, never shrank)", bred=p.get("where") == "bred"))
    clean = [x for x in laws if not touches(x["paths"], dirty)]
    with ThreadPoolExecutor(max_workers=3) as ex:
        outs = list(ex.map(lambda x: run_cmd(x["cmd"], repo.root), clean))
    for x, (st, rc, out) in zip(clean, outs):
        x["live_ok"] = h(st, out) == x["oh"]
    for x in laws:
        x.setdefault("live_ok", None)        # None: its files were not clean at mining time, so it could not be calibrated
    return sorted(laws, key=lambda x: (-x["edits"], x["id"]))


def load_laws(out):
    f = pathlib.Path(out) / "laws.json"
    if not f.exists():
        raise SystemExit(f"NO LAWS: {f} is missing; run `assay.py run` first")
    return json.loads(f.read_text(encoding="utf8"))


def cmd_laws(a):
    """What must stay true here: the laws that name PATH (or a folder above or below it), longest-held first."""
    doc = load_laws(a.out)
    want = a.path.replace("\\", "/").strip("/")
    rows = [x for x in doc["laws"] if touches(x["paths"], {want}) and x["edits"] >= a.min]
    mine_ = sorted((doc.get("native") or {}).get(want, {}).items(), key=lambda x: -x[1])
    if a.json:
        print(json.dumps(dict(path=want, mined_at=doc["head"], mined_on=doc["at"], snapshots=doc["snapshots"], laws=rows[:a.top],
                              file_laws=[dict(law=k, held=n, says=f"{want} {native.stands(k)}") for k, n in mine_])))
        return 0
    fam = native.family_laws(want, {**commons_families(), **(doc.get("families") or {})}) if not mine_ else {}
    if fam:
        print(f"{want} has no laws of its own yet; its siblings set the expectation:")
        for k, n in sorted(fam.items(), key=lambda x: -x[1]):
            print(f"  {n:>3} siblings each {native.stands(k)}")
    if mine_:
        print(f"{want}: {len(mine_)} laws of the file itself, from every commit that touched it")
        for k, n in mine_:
            print(f"  through {n:>3} versions it {native.stands(k)}")
    print(f"{len(rows)} laws on {want} (mined at {doc['head'][:8]}, {doc['at'][:10]}; each held through every edit to its files in {doc['snapshots']} snapshots)")
    for x in rows[:a.top]:
        print(f"  held {x['edits']:>3} edits | {x['answer']} | {x['cmd']}")
    return 0


def law_broken(x, st, out):
    """A law breaks when its answer differs; a ratchet only when its count is lower than at mining time."""
    if x.get("kind") == "ratchet":
        v = as_int((st, out, out.count("\n") + 1 if out else 0))
        return v is None or v < x["floor"]
    return h(st, out) != x["oh"]


def commons_families():
    """What files of each kind keep across many repositories (commons.json beside this file), as family patterns."""
    import commons
    return commons.load()


def blob_at(root, rev, path):
    r = subprocess.run(["git", "show", f"{rev}:{path}"], cwd=root, capture_output=True)
    return r.stdout if r.returncode == 0 else None


def file_breaks(root, doc, changed, rev, least):
    """Native laws that a change breaks: [(path, law, held, note)], longest-held first. rev None: the working tree
    against the commit the laws were mined at. rev (a, b): commit b against commit a."""
    out = []
    nat, fams = doc.get("native") or {}, {**commons_families(), **(doc.get("families") or {})}      # the repo's own families outrank the commons

    def after(path):
        f = pathlib.Path(root) / path
        return blob_at(root, rev[1], path) if rev else f.read_bytes() if f.is_file() else None
    for path in sorted(changed):
        if not nat.get(path) and not native.family_laws(path, fams):
            continue                                  # nothing is known of this file or its siblings: no blob is read
        if rev is None:
            prev = blob_at(root, doc["head"], path)
        else:
            prev = blob_at(root, rev[0], path)
        cur = after(path)
        out += [(path, law, held, note) for law, held, note in native.judge_file(path, prev, cur, nat.get(path), fams, least, peer=after)]
    return sorted(out, key=lambda x: -abs(x[2]))


def cmd_ack(a):
    """Record a ruling on a break, so it is remembered and not asked about again. The ruling is a person's: name them."""
    repo, out = pathlib.Path(a.repo).resolve(), pathlib.Path(a.out)
    rc, sha = git(repo, "rev-parse", "--verify", a.commit + "^{commit}")
    if rc:
        raise SystemExit(f"UNKNOWN COMMIT {a.commit}")
    row = dict(at=time.strftime("%Y-%m-%dT%H:%M:%S"), commit=sha.strip()[:10], path=a.path.replace("\\", "/"), law=a.law, reason=a.reason, by=a.by)
    out.mkdir(parents=True, exist_ok=True)
    with (out / "acks.jsonl").open("a", encoding="utf8", newline="\n") as f:       # append-only: a changed mind is a new line
        f.write(json.dumps(row) + "\n")
    print(f"ruled: {row['commit']} {row['path']}" + (f" {row['law']}" if row["law"] else "") + f" by {row['by']}: {row['reason']}")
    return 0


def cmd_check(a):
    """Did the uncommitted work break a law? Runs only the laws whose files differ from HEAD (or all with --all)
    on the working tree. Exit 1 if a law that held --min or more edits now gives a different answer; else 0."""
    global SH
    SH = find_sh()
    root = pathlib.Path(a.repo).resolve()
    doc = load_laws(a.out)
    changed = dirty_paths(root)
    if doc.get("head"):
        rc, out = git(root, "diff", "--name-only", "--no-renames", doc["head"], "HEAD")
        if rc == 0:
            changed |= {x.strip() for x in out.splitlines() if x.strip()}
        else:
            print(f"UNREPRESENTATIVE: the laws were mined at {doc['head'][:8]}, which this repo cannot see; only uncommitted changes are checked")
    laws = [x for x in doc["laws"] if x.get("live_ok") is not False and x["edits"] >= a.min and (a.all or touches(x["paths"], changed))]
    with ThreadPoolExecutor(max_workers=a.jobs) as ex:
        outs = list(ex.map(lambda x: run_cmd(x["cmd"], root), laws))
    broken = sorted(((x, st, out) for x, (st, rc, out) in zip(laws, outs) if law_broken(x, st, out)), key=lambda b: -b[0]["edits"])
    fbroke = file_breaks(root, doc, changed, None, a.min)
    if a.json:
        print(json.dumps(dict(mined_at=doc["head"], files_changed=len(changed), laws_checked=len(laws),
                              broken=[dict(id=x["id"], kind=x.get("kind", "law"), held=x["edits"], cmd=x["cmd"], always=x["answer"], now=f"{st}: {short(out, 200)}") for x, st, out in broken],
                              file_laws_broken=[dict(path=p_, law=k, held=n, says=native.say(p_, k, n), now=note) for p_, k, n, note in fbroke])))
        return 1 if broken or fbroke else 0
    if fbroke and not a.brief:
        print(f"check: {len(fbroke)} laws of the files themselves no longer hold")
        import commons
        for p_, k, n, note in fbroke[:a.top]:
            print("  BROKE: " + native.say(p_, k, n, note) + (". " + commons.note(p_, k) if commons.note(p_, k) else ""))
    if a.brief and fbroke:
        print(f"ASSAY {len(fbroke)} file laws BROKEN, longest-held: " + native.say(*fbroke[0]))
        return 1
    if a.brief:          # one line, for a session start or a prompt
        print(f"ASSAY {len(doc['laws'])} laws mined at {doc['head'][:8]} ({doc['at'][:10]}); {len(changed)} files changed since; {len(laws)} laws name them; "
              + ("none broken" if not broken else f"{len(broken)} BROKEN, longest-held: {broken[0][0]['cmd'][:80]}"))
        return 1 if broken else 0
    print(f"check: {len(changed)} files differ from the mined commit {doc['head'][:8]}; {len(laws)} laws name them; {len(broken)} now give a different answer")
    for x, st, out in broken[:a.top]:
        what = f"a ratchet that grew {x['edits']} times and never shrank" if x.get("kind") == "ratchet" else f"a law that held {x['edits']} edits"
        print(f"  BROKE {what}: {x['cmd']}\n    always: {x['answer']}\n    now:    {st}: {short(out, 90)}")
    if broken or fbroke:
        print("A broken law is a question, not a verdict: either the change is a mistake, or the law is retired by it. `assay.py run` re-mines.")
    return 1 if broken or fbroke else 0


def cmd_diff(a):
    """What a change did to the answers: every probe and law that names a file changed between two commits,
    run at both. One argument means that commit against its parent. Laws mined earlier that the change breaks come
    first. Exit 0, or 1 with --strict when a law broke: a review aid for a commit, a branch or a pull request."""
    global SH
    SH = find_sh()
    repo = Repo(a.repo)
    A, B = (a.a + "^", a.a) if a.b is None else (a.a, a.b)
    rc, names = git(repo.root, "diff", "--name-only", "--no-renames", A, B)
    if rc:
        raise SystemExit(f"UNKNOWN REVISION: git cannot diff {A} {B}")
    changed = {x.strip() for x in names.splitlines() if x.strip()}
    lawf = pathlib.Path(a.out) / "laws.json"
    laws = {x["cmd"]: x for x in json.loads(lawf.read_text(encoding="utf8"))["laws"]} if lawf.exists() else {}
    probes = load_sources(repo.root, a.source or default_sources(repo.root))
    have = {p["cmd"] for p in probes}
    probes += [dict(id=x["id"], src="law", cmd=c, where="law") for c, x in laws.items() if c not in have]
    cand = []
    for p in probes:
        if gate(p["cmd"]) != "REPLAY":
            continue
        paths, why = paths_of(p["cmd"])
        if not why and touches(paths, changed) and not any(repo.size_at_head(q) > MAXFILES for q in paths):
            p["paths"] = paths
            cand.append(p)
    stats, rng, cache = C.Counter(), random.Random(7), Cache(pathlib.Path(a.out) / "cache.jsonl")
    stats["flaky_ids"] = []
    sa, sb = state_at(repo, A, cand, cache, a.jobs, stats, rng), state_at(repo, B, cand, cache, a.jobs, stats, rng)
    moved = []
    for p in cand:
        (ia, ra), (ib, rb) = sa[p["id"]], sb[p["id"]]
        if (ra and ra["oh"]) == (rb and rb["oh"]) and (ra is None) == (rb is None):
            continue
        law = laws.get(p["cmd"])
        if law and law.get("kind") == "ratchet":
            va, vb = (as_int((r["st"], r["head"], r["n"])) if r else None for r in (ra, rb))
            broke = va is not None and (vb is None or vb < va)
        else:
            broke = bool(law and ra and ra["oh"] == law["oh"])
        moved.append(dict(id=p["id"], cmd=p["cmd"], broke=broke, held=law["edits"] if law else 0, kind=law.get("kind", "law") if law else None,
                          before=f"{ra['st']}: {short(ra['head'], 80)}" if ra else "ABSENT", after=f"{rb['st']}: {short(rb['head'], 80)}" if rb else "ABSENT"))
    moved.sort(key=lambda m: (not m["broke"], -m["held"], m["id"]))
    nb = sum(1 for m in moved if m["broke"])
    doc = json.loads(lawf.read_text(encoding="utf8")) if lawf.exists() else {}
    fbroke = file_breaks(repo.root, doc, changed, (A, B), 1) if doc else []
    if a.json:
        print(json.dumps(dict(a=A, b=B, files_changed=len(changed), probes=len(cand), probes_run=[p["id"] for p in cand], moved=moved, laws_broken=nb + len(fbroke),
                              file_laws_broken=[dict(path=p_, law=k, held=n, says=native.say(p_, k, n), now=note) for p_, k, n, note in fbroke])))
    else:
        print(f"diff {A} {B}: {len(changed)} files changed; {len(fbroke)} laws of those files broken; {len(cand)} probes name them; {len(moved)} answers moved; {nb} probe laws broken")
        for p_, k, n, note in fbroke[:a.top]:
            print("  BROKE: " + native.say(p_, k, n, note))
        for m in moved[:a.top]:
            tag = (f"BROKE a {'ratchet' if m['kind'] == 'ratchet' else 'law'} held {m['held']}" if m["broke"] else "moved")
            print(f"  {tag}: {m['cmd'][:120]}\n    {m['before']}  ->  {m['after']}")
        if len(moved) > a.top:
            print(f"  ... {len(moved) - a.top} more (--top N, or --json)")
    return 1 if ((nb or fbroke) and a.strict) else 0


def cmd_explain(a):
    """One probe's whole history: every day its answer moved, what it said before and after, and the commit."""
    global SH
    SH = find_sh()
    repo, out = Repo(a.repo), pathlib.Path(a.out)
    for name in ("timeline.json", "run.json"):
        if not (out / name).exists():
            raise SystemExit(f"NO RUN: {out / name} is missing; run `assay.py run` first")
    rows = json.loads((out / "timeline.json").read_text(encoding="utf8"))["rows"]
    snaps = [tuple(s) for s in json.loads((out / "run.json").read_text(encoding="utf8"))["snapshots"]]
    hit = [r for r in rows if r["id"] == a.probe] or [r for r in rows if a.probe.lower() in r["id"].lower()]
    if len(hit) != 1:
        print(f"{len(hit)} probes match '{a.probe}'" + (": " + ", ".join(r["id"] for r in hit[:15]) if hit else "; see probes.tsv"))
        return 2
    p = dict(id=hit[0]["id"], cmd=hit[0]["cmd"])
    p["paths"], why = paths_of(p["cmd"])
    stats, rng, cache = C.Counter(), random.Random(7), Cache(out / "cache.jsonl")
    stats["flaky_ids"] = []
    p["seq"], p["heads"] = [], {}
    for i, (rev, day) in enumerate(snaps):
        insig, row = state_at(repo, rev, [p], cache, 1, stats, rng)[p["id"]]
        p["seq"].append((insig, f"{row['st']}:{row['oh']}" if row else None))
        if row:
            p["heads"][i] = (row["st"], row["head"], row["n"])
    cls, edits, moves, held, events = classify(p["seq"])
    print(f"{p['id']}: {cls}; its files changed {edits} times in {len(snaps)} snapshots, its answer moved {moves} times, and has held {held} edits since\n  {p['cmd']}\n  reads: {', '.join(p['paths'])}")
    for ev in events:
        b = bisect(repo, p, snaps, ev, cache, stats, rng) or {}
        before, after = p["heads"].get(ev[0]), p["heads"].get(ev[1])
        print(f"  {b.get('day', snaps[ev[1]][1])} {b.get('commit', '?')} after holding {ev[2]} edits: {short(before[1], 60) if before else 'ABSENT'}  ->  {short(after[1], 60) if after else 'ABSENT'}\n      {b.get('subject', '')}")
    last = p["heads"].get(len(snaps) - 1)
    print(f"  now: {short(last[1], 200) if last else 'ABSENT at HEAD'}")
    return 0


def cmd_selftest(a):
    """Planted worlds: a throwaway repo whose history is known, so every class and the pinned commit have one
    right answer. Prints PASS/FAIL per check and exits 1 on any FAIL."""
    global SH
    SH = find_sh()
    fails = []

    def ok(name, cond, got=""):
        print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  got: {got}"))
        if not cond:
            fails.append(name)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="assay_selftest_"))
    try:
        repo = tmp / "world"
        repo.mkdir()
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")

        def g(*args, day=None):
            e = dict(env)
            if day:
                e["GIT_AUTHOR_DATE"] = e["GIT_COMMITTER_DATE"] = f"2026-01-{day:02d}T12:00:00+0000"
            subprocess.run(["git", "-c", "core.autocrlf=false", *args], cwd=repo, env=e, check=True, capture_output=True)
        g("init", "-q", "-b", "main")
        (repo / "still.txt").write_text("fixed\n", newline="\n")
        (repo / "sub").mkdir()
        shas = []
        for i in range(1, 13):                       # 12 commits; the word BAD enters law.txt at commit 8 and stays
            lines = [f"row {k}" for k in range(1, i + 1)] + (["BAD row"] if i >= 8 else [])
            (repo / "law.txt").write_text("\n".join(lines) + "\n", newline="\n")
            (repo / "sub" / "a.md").write_text(f"note {i // 5}\n", newline="\n")       # changes at commits 5 and 10 only
            (repo / "plain.jsonl").write_text("".join(f'{{"n": {k}}}\n' for k in range(i)), newline="\n")              # append-only
            (repo / "torn.jsonl").write_text("".join(f'{{"n": {k}}}\n' for k in range(i) if not (i >= 7 and k == 2)), newline="\n")  # row 2 is dropped at commit 7
            (repo / "doc.md").write_text("The file has no BAD rows: `grep -c BAD law.txt`\n" + ("edited\n" if i >= 4 else ""), newline="\n")   # last edited at commit 4
            (repo / "shrink.txt").write_text("".join(f"line {k}\n" for k in range(i if i < 9 else i - 4)), newline="\n")   # 8 lines at commit 8, 5 at commit 9
            if i == 6:
                (repo / "gone.txt").write_text("here\n", newline="\n")
            if i == 9:
                (repo / "gone.txt").unlink()
            g("add", "-A")
            g("commit", "-q", "--allow-empty", "-m", f"commit {i}", day=i)
            shas.append(subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True).stdout.strip())
        probes = [dict(id=i, src=i, cmd=c, where="file", born="file") for i, c in (
            ("law", "grep -c BAD law.txt"), ("law-clone", "grep -c 'BAD row' law.txt"), ("odo", "wc -l law.txt"), ("never", "grep -c NEVER law.txt"),
            ("still", "cat still.txt"), ("absent", "grep -c x missing.txt"), ("gone", "cat gone.txt"), ("broken", "awk 'BEGIN{exit 3}' law.txt"),
            ("glob", "grep -c note sub/*.md"), ("twin-a", "grep -c ZZZ still.txt"), ("twin-b", "grep -c QQQ still.txt"),
            ("unsafe-write", "cat law.txt > out.txt"), ("unsafe-py", "python -c \"open('x','w')\""), ("unsafe-awk", "awk 'BEGIN{system(\"echo hi\")}' law.txt"),
            ("history", "git log --oneline"), ("clock", "ls -l law.txt"), ("wide", "grep -r x ."), ("offrepo", "cat /etc/passwd"), ("notarget", "wc -w"),
            ("template", "grep -c x FILE"), ("shrink", "wc -l shrink.txt"))]
        r = Repo(repo)
        snaps = r.snapshots(5)                         # commits 1, 4, 7, 9, 12: the BAD move hides between 7 and 9
        ok("snapshots are evenly spaced, oldest first, ending at HEAD", [s[0] for s in snaps] == [shas[i] for i in (0, 3, 6, 8, 11)], [s[1] for s in snaps])
        cache = Cache(tmp / "cache.jsonl")
        live, stats = replay(r, probes, snaps, cache, jobs=2, say=lambda *_: None)
        res = analyse(r, probes, live, snaps, cache, stats, say=lambda *_: None)
        P = {p["id"]: p for p in probes}
        for pid, want in (("unsafe-write", "UNSAFE"), ("unsafe-py", "UNSAFE"), ("unsafe-awk", "UNSAFE"), ("history", "HISTORY"), ("clock", "CLOCK"),
                          ("wide", "WIDE"), ("offrepo", "OFFREPO"), ("notarget", "NO-TARGET"), ("template", "TEMPLATE")):
            ok(f"gate: {pid} is {want} and never runs", P[pid]["static"] == want and "seq" not in P[pid], P[pid]["static"])
        for pid, want in (("law", "EVENT"), ("odo", "ODOMETER"), ("never", "INVARIANT"), ("still", "STILL"), ("absent", "ABSENT"),
                          ("gone", "VANISHED"), ("broken", "BROKEN"), ("glob", "INVARIANT")):
            ok(f"class: {pid} is {want}", P[pid].get("cls") == want, P[pid].get("cls"))
        ok("law: 4 edits, 1 move, held 2 before it and 1 since", (P["law"]["edits"], P["law"]["moves"], P["law"]["held"], P["law"]["events"]) == (4, 1, 1, [(2, 3, 2)]), (P["law"]["edits"], P["law"]["moves"], P["law"]["held"], P["law"]["events"]))
        ok("never: survived all 4 edits", (P["never"]["edits"], P["never"]["moves"]) == (4, 0), (P["never"]["edits"], P["never"]["moves"]))
        ok("glob: a glob is cut back to its folder", P["glob"]["paths"] == ["sub"], P["glob"]["paths"])
        ok("no file was written into the world", not (repo / "out.txt").exists() and not (repo / "x").exists())
        pin = [e for e in res["pinned"] if e["probe"] in ("law", "law-clone")]
        ok("bisect: the move is pinned to commit 8, not to the snapshot at 9", bool(pin) and all(e.get("commit") and shas[7].startswith(e["commit"]) for e in pin), [(e.get("commit"), e.get("subject")) for e in pin])
        snaps2 = r.snapshots(2)                        # commits 1 and 12: eleven commits between, the move sits in the middle
        l2, s2 = replay(r, [dict(id="law2", src="law2", cmd="grep -c BAD law.txt", where="file", born="file")], snaps2, cache, jobs=1, say=lambda *_: None)
        b2 = bisect(r, l2[0], snaps2, l2[0]["events"][0], cache, s2, random.Random(1)) if l2[0]["events"] else {}
        ok("bisect: across eleven commits the move is pinned to commit 8 exactly", bool(b2) and shas[7].startswith(b2["commit"]) and b2["touched"] and b2["steps"] == 11, b2)
        ok("engine check: every pinned commit changes its probe's inputs", res["pinned_touched"] == len(res["pinned"]) > 0, (res["pinned_touched"], len(res["pinned"])))
        ok("clones: law and law-clone moved together", ["law", "law-clone"] in [sorted(f) for f in res["moving_clone_families"]], res["moving_clone_families"])
        ok("clones: twin-a and twin-b are constant twins", ["twin-a", "twin-b"] in [sorted(f) for f in res["twin_families"]], res["twin_families"])
        ok("clones: odo is nobody's clone", not any("odo" in f for f in res["moving_clone_families"] + res["twin_families"]))
        ok("determinism: repeated runs agree", stats["rerun"] > 0 and stats["flaky"] == 0, (stats["rerun"], stats["flaky"]))
        before = stats["ran"]
        live2, stats2 = replay(r, [dict(p) for p in probes], snaps, Cache(tmp / "cache.jsonl"), jobs=2, say=lambda *_: None)
        ok("cache: the determinism audit is remembered with the memo", sum(x["rerun"] for x in Cache(tmp / "cache.jsonl").audits) > 0 and res["rerun"] > 0, Cache(tmp / "cache.jsonl").audits)
        ok("cache: a second replay runs nothing and classifies the same", stats2["ran"] == 0 and {p["id"]: p["cls"] for p in live2} == {p["id"]: p["cls"] for p in live}, stats2["ran"])
        ok("commands ran fewer times than probes x snapshots (same hashes, same answer)", 0 < before < len(live) * len(snaps), (before, len(live) * len(snaps)))
        # classify() on hand-made sequences: each has one right answer
        A, B, X = ("a", "OK:1"), ("b", "OK:1"), (None, None)
        ok("classify: inputs change, answer holds -> INVARIANT 2", classify([A, B, ("c", "OK:1")])[:4] == ("INVARIANT", 2, 0, 2))
        ok("classify: absent at the end -> VANISHED", classify([A, B, X])[0] == "VANISHED")
        ok("classify: absent at the start is skipped", classify([X, A, ("b", "OK:2")])[:3] == ("ODOMETER", 1, 1))
        ok("classify: an answer that turns into an error is a move", classify([A, ("b", "ERROR:9"), ("c", "ERROR:9")])[:3] == ("EVENT", 2, 1))
        ok("classify: errors everywhere -> BROKEN", classify([("a", "ERROR:1"), ("b", "ERROR:1")])[0] == "BROKEN")
        # rc 1 with clean stderr is an answer; stderr is an error
        ok("run: grep that finds nothing answers 0, not ERROR", run_cmd("grep -c NEVER law.txt", repo)[:1] == ("OK",))
        ok("run: a missing file is ERROR", run_cmd("grep -c x nothere.txt", repo)[0] == "ERROR")
        net = res["net"]
        ok("minimum net: reports a status", net.get("status") in ("OK", "UNREPRESENTATIVE"), net)
        bred = breed(r, snaps, 10, set())
        ok("breed: every bred command passes the same gate and names exactly its file", bool(bred) and all(gate(b["cmd"]) == "REPLAY" and paths_of(b["cmd"]) == ([b["id"].split(":", 2)[2]], None) for b in bred), [b["cmd"] for b in bred if gate(b["cmd"]) != "REPLAY"])
        ok("breed: only files edited 3 or more times between snapshots", {b["id"].split(":", 2)[2] for b in bred} == {"law.txt", "plain.jsonl", "torn.jsonl", "shrink.txt"}, sorted({b["id"].split(":", 2)[2] for b in bred}))
        blive, bstats = replay(r, bred, snaps, cache, jobs=2, say=lambda *_: None)
        B = {b["id"]: b for b in blive}
        ok("breed: law.txt never held a duplicate line (a law nobody wrote)", B["bred:no-duplicate-lines:law.txt"]["cls"] == "INVARIANT" and B["bred:no-duplicate-lines:law.txt"]["edits"] == 4, B["bred:no-duplicate-lines:law.txt"]["cls"])
        ok("breed: plain.jsonl key-set is a law, its first line too", B["bred:key-set:plain.jsonl"]["cls"] == "INVARIANT" and B["bred:first-line:plain.jsonl"]["cls"] == "INVARIANT")
        pf = {x["path"]: x for x in prefix_laws(r, say=lambda *_: None)}
        ok("prefix: plain.jsonl is append-only at every commit", pf.get("plain.jsonl", {}).get("breaks") == 0 and pf["plain.jsonl"]["appends"] == 11, pf.get("plain.jsonl"))
        ok("prefix: torn.jsonl broke once, lost one line, at commit 7", (pf.get("torn.jsonl", {}).get("breaks"), pf["torn.jsonl"]["lost"]) == (1, 1) and shas[6].startswith(pf["torn.jsonl"]["commit"]), pf.get("torn.jsonl"))
        import contextlib
        import io
        laws = standing_laws(r, live + blive, snaps)
        ok("standing laws: mined, and every one reproduces on the clean working tree", len(laws) >= 5 and all(x["live_ok"] for x in laws), [(x["id"], x["live_ok"]) for x in laws if not x["live_ok"]])
        real_run = run_cmd
        try:
            globals()["run_cmd"] = lambda cmd, cwd: ("OK", 0, "an answer no replay ever gave")
            off = standing_laws(r, live + blive, snaps)
        finally:
            globals()["run_cmd"] = real_run
        ok("standing laws: a law whose answer here differs from the replay is marked machine-bound", bool(off) and all(x["live_ok"] is False for x in off))
        outd = tmp / "out"
        outd.mkdir()
        (outd / "laws.json").write_text(json.dumps(dict(at="2026-01-12", head=shas[-1], snapshots=len(snaps), laws=laws)), encoding="utf8")
        ns = argparse.Namespace(repo=str(repo), out=str(outd), min=3, all=False, jobs=2, top=20, json=False, brief=False)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc_clean = cmd_check(ns)
        ok("check: a clean tree breaks no law and runs none", rc_clean == 0 and "; 0 laws name them" in buf.getvalue(), buf.getvalue())
        keep = (repo / "law.txt").read_bytes()
        (repo / "law.txt").write_bytes(keep + b"row 1\n")                      # an uncommitted duplicate line
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc_dirty = cmd_check(ns)
        ok("check: an uncommitted duplicate line breaks the no-duplicate law, exit 1", rc_dirty == 1 and "uniq -c" in buf.getvalue() and "held 4 edits" in buf.getvalue(), buf.getvalue())
        ok("check: the file grew by a line, so its ratchet is not broken", "ratchet" not in buf.getvalue() and any(x["kind"] == "ratchet" and x["paths"] == ["law.txt"] for x in laws), buf.getvalue())
        ok("check: laws on files that did not change are not run", "still.txt" not in buf.getvalue())
        fake = dict(id="fake", cmd="grep -c row law.txt", paths=["law.txt"], edits=9, oh="not-the-answer", answer="OK: 0", bred=False)
        codes = []
        for flag in (False, True):
            (outd / "laws.json").write_text(json.dumps(dict(at="2026-01-12", head=shas[-1], snapshots=len(snaps), laws=[dict(fake, live_ok=flag)])), encoding="utf8")
            with contextlib.redirect_stdout(io.StringIO()):
                codes.append(cmd_check(ns))
        ok("check: a law that did not reproduce on this machine never alarms; one that did, does", codes == [0, 1], codes)
        (outd / "laws.json").write_text(json.dumps(dict(at="2026-01-12", head=shas[-1], snapshots=len(snaps), laws=laws)), encoding="utf8")
        (repo / "law.txt").write_bytes(keep)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            cmd_laws(argparse.Namespace(out=str(outd), path="law.txt", min=1, top=30, json=False))
        ok("laws: asking about law.txt lists its laws and no other file's", "uniq -c" in buf.getvalue() and "plain.jsonl" not in buf.getvalue(), buf.getvalue())
        o = out_of_sample(live, len(snaps))
        ok("out of sample: law held the first half and broke in the second; never survived", (o["laws"], o["laws_survived"]) == (4, 2), (o["laws"], o["laws_survived"], o["buckets"]))
        dp = [dict(id="doc.md:1", src="doc.md", srcfile="doc.md", cmd="grep -c BAD law.txt", where="doc", born="doc")]
        dlive, _ = replay(r, dp, snaps, cache, jobs=1, say=lambda *_: None)
        st = stale_evidence(r, dlive, snaps)
        ok("stale: doc.md was last edited at commit 4 and its command's answer has moved since", st["moved"] == 1 and st["rows"][0]["edited"] == "2026-01-04" and st["rows"][0]["then"].endswith("0") and st["rows"][0]["now"].endswith("1"), st)
        text = render(res)
        ok("report: renders with the pinned commit in it", shas[7][:7] in text and "## Laws still standing" in text)
        # ratchets: a count that only grew is a law; one that shrank is pinned to the commit where it shrank
        ok("ratchet: wc -l law.txt grew at every edit and never shrank", P["odo"]["ratchet"] and P["odo"]["ratchet"]["ups"] == 4 and not P["odo"]["ratchet"]["slips"], P["odo"]["ratchet"])
        ok("ratchet: shrink.txt slipped once, from 7 to 5, after growing twice", P["shrink"]["ratchet"]["slips"] == [(2, 3, 2, 7, 5)], P["shrink"]["ratchet"])
        ok("ratchet: an answer that is not one integer is no ratchet", P["still"]["ratchet"] is None and as_int(("OK", "12 a.txt", 1)) == 12 and as_int(("OK", "1 2 3", 1)) is None and as_int(("OK", "3\n4", 2)) is None)
        ok("ratchet: the slip is pinned to commit 9, where 8 lines became 5", [(e["probe"], e.get("commit"), e.get("was"), e.get("now")) for e in res["slips"]] == [("shrink", shas[8][:len(res["slips"][0]["commit"])], 8, 5)] if res["slips"] else False, res["slips"])
        ok("grouping: law and law-clone moved on the same file the same day, so they are one row seen by two", [(e["probe"], e["also"]) for e in res["pinned"]] == [("law", ["law-clone"])], [(e["probe"], e["also"]) for e in res["pinned"]])
        # end to end: the real `run` on the world, then every reader command against what it wrote
        e2e = tmp / "e2e"
        pj = tmp / "probes.jsonl"
        pj.write_text("".join(json.dumps(dict(id=q["id"], cmd=q["cmd"])) + "\n" for q in probes), encoding="utf8")
        (e2e).mkdir()
        (e2e / "PREREG.md").write_text("sealed\n", encoding="utf8")
        run_ns = argparse.Namespace(repo=str(repo), out=str(e2e), source=["jsonl:" + str(pj)], snapshots="5", limit=0, breed=10, no_prefix=False, no_native=False, jobs=2, top=40)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc_run = cmd_run(run_ns)
        made = sorted(f.name for f in e2e.iterdir())
        ok("run: exits 0 and writes every output", rc_run == 0 and {"ASSAY.md", "laws.json", "probes.tsv", "events.tsv", "run.json", "timeline.json", "prefix.tsv", "history.jsonl", "cache.jsonl", "breaks.tsv"} <= set(made), (rc_run, made, buf.getvalue()[-300:]))
        doc = json.loads((e2e / "laws.json").read_text(encoding="utf8"))
        kinds = C.Counter(x["kind"] for x in doc["laws"])
        ok("run: laws.json holds laws and ratchets, all reproduced on the working tree", kinds["law"] >= 5 and kinds["ratchet"] >= 1 and all(x["live_ok"] for x in doc["laws"]), kinds)
        rj = json.loads((e2e / "run.json").read_text(encoding="utf8"))
        ok("run: the prereg file is hashed and all ten predictions get an outcome", len(rj["prereg"]["rows"]) == 10 and all(r["outcome"] in ("HELD", "FAILED", "UNREPRESENTATIVE") for r in rj["prereg"]["rows"]), rj.get("prereg"))
        nl = doc.get("native", {})
        ok("run: the laws of files are mined: plain.jsonl was only ever appended to, through 11 edits", nl.get("plain.jsonl", {}).get("append_only") == 11 and nl["plain.jsonl"].get("never_loses_a_line") == 11 and nl["plain.jsonl"].get("every_line_parses") == 12, nl.get("plain.jsonl"))
        ok("run: torn.jsonl lost a row at commit 7, so never losing a line is no law of it yet", "never_loses_a_line" not in nl.get("torn.jsonl", {}) or nl["torn.jsonl"]["never_loses_a_line"] <= 5, nl.get("torn.jsonl"))
        btsv = (e2e / "breaks.tsv").read_text(encoding="utf8")
        ok("run: breaks.tsv pins torn.jsonl's lost row to commit 7", any(shas[6][:10] in ln and "torn.jsonl" in ln and "never_loses_a_line" in ln for ln in btsv.splitlines()), btsv[:400])
        amd = (e2e / "ASSAY.md").read_text(encoding="utf8")
        ok("run: the report leads with what broke, in words", amd.index("## What changed that had always been true") < amd.index("## What each probe did") and "`torn.jsonl` (1 earlier line(s) are gone" in amd and "after 5 versions" in amd, amd[:600])
        pk = (repo / "plain.jsonl").read_bytes()
        (repo / "plain.jsonl").write_bytes(pk.split(b"\n", 1)[1])                 # an uncommitted edit drops the first row
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc_n = cmd_check(argparse.Namespace(repo=str(repo), out=str(e2e), min=3, all=False, jobs=2, top=20, json=False, brief=False))
        ok("check: dropping a row from an append-only file breaks its laws, in words, exit 1", rc_n == 1 and "plain.jsonl had never lost a line through 11 versions" in buf.getvalue() and "1 earlier line(s) are gone" in buf.getvalue(), buf.getvalue())
        (repo / "plain.jsonl").write_bytes(pk + b'{"n": 99}\n')                  # an append breaks nothing
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc_n = cmd_check(argparse.Namespace(repo=str(repo), out=str(e2e), min=3, all=False, jobs=2, top=20, json=False, brief=False))
        ok("check: appending a row breaks no law of the file", "BROKE: plain.jsonl" not in buf.getvalue(), buf.getvalue())
        (repo / "plain.jsonl").write_bytes(pk)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            cmd_laws(argparse.Namespace(out=str(e2e), path="plain.jsonl", min=1, top=30, json=False))
        ok("laws: a file's own laws are listed in words", "has only ever been appended to" in buf.getvalue() and "through  11 versions" in buf.getvalue(), buf.getvalue())
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc_t = cmd_diff(argparse.Namespace(repo=str(repo), out=str(e2e), source=["jsonl:" + str(pj)], a=shas[6], b=None, strict=True, jobs=2, top=30, json=False))
        ok("diff: commit 7 is reported as breaking nothing that stands today (torn.jsonl has no such law), and says so plainly", "diff " in buf.getvalue() and "laws of those files broken" in buf.getvalue(), buf.getvalue()[:300])
        ok("run: the families are saved beside the laws", isinstance(doc.get("families"), dict))
        (repo / "newborn.jsonl").write_text('{"n": 1}\n{oops\n', newline="\n")           # an untracked file with no history at all
        fam_doc = dict(head=shas[-1], native={}, core={}, families={"*/newborn.jsonl": {"members": 6, "laws": {"every_line_parses": 6}}})
        fb = file_breaks(repo, fam_doc, {"newborn.jsonl", "law.txt"}, None, 3)
        ok("family: a newborn file is judged by what its siblings all keep, and the sentence says it is young", [(x[0], x[1], x[2]) for x in fb] == [("newborn.jsonl", "every_line_parses", -6)] and "too young" in native.say(*fb[0]), fb)
        (repo / "newborn.jsonl").unlink()
        (repo / "twin_a.sh").write_text("echo new\n", newline="\n")
        (repo / "twin_b.sh").write_text("echo old\n", newline="\n")
        twins = dict(head=shas[-1], native={"twin_a.sh": {"same_as:twin_b.sh": 5}, "twin_b.sh": {"same_as:twin_a.sh": 5}}, families={})
        fb = file_breaks(repo, twins, {"twin_a.sh"}, None, 3)
        (repo / "twin_b.sh").write_text("echo new\n", newline="\n")
        ok("copies: check compares a changed file with its twin as it is on disk now", [x[:3] for x in fb] == [("twin_a.sh", "same_as:twin_b.sh", 5)] and file_breaks(repo, twins, {"twin_a.sh", "twin_b.sh"}, None, 3) == [], fb)
        (repo / "twin_a.sh").unlink()
        (repo / "twin_b.sh").unlink()
        torn7 = next(ln.split("\t")[1] for ln in btsv.splitlines() if "torn.jsonl" in ln and "never_loses_a_line" in ln)
        with contextlib.redirect_stdout(io.StringIO()):
            rc_ack = cmd_ack(argparse.Namespace(repo=str(repo), out=str(e2e), commit=torn7, path="torn.jsonl", law=None, reason="test row removed on purpose", by="Max"))
            cmd_run(run_ns)
        amd2 = (e2e / "ASSAY.md").read_text(encoding="utf8")
        ok("ack: a ruling is appended, and the next report lists the break under its reason instead of asking again", rc_ack == 0 and "### Ruled (" in amd2 and "Max: test row removed on purpose" in amd2 and "`torn.jsonl` (1 earlier line(s) are gone" not in amd2, amd2[:1500])
        tl = json.loads((e2e / "timeline.json").read_text(encoding="utf8"))
        ok("run: the timeline draws law as seen, held, held, moved, held", {r["id"]: r["s"] for r in tl["rows"]}.get("law") == "ohhMh", {r["id"]: r["s"] for r in tl["rows"]}.get("law"))
        cmd_run_again = io.StringIO()
        with contextlib.redirect_stdout(cmd_run_again):
            cmd_run(run_ns)
        ok("run: history.jsonl gains one line per run and loses none", len((e2e / "history.jsonl").read_text(encoding="utf8").splitlines()) == 3)
        ns2 = argparse.Namespace(repo=str(repo), out=str(e2e), min=3, all=False, jobs=2, top=20, json=False, brief=False)
        (repo / "law.txt").write_bytes(b"row 1\n")                             # an uncommitted truncation: the count falls
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc_cut = cmd_check(ns2)
        ok("check: a truncated file breaks its ratchet", rc_cut == 1 and "ratchet that grew 4 times" in buf.getvalue(), buf.getvalue())
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc_json = cmd_check(argparse.Namespace(**dict(vars(ns2), json=True)))
        js = json.loads(buf.getvalue())
        ok("check --json: one JSON object naming the broken laws", rc_json == 1 and js["broken"] and {"id", "kind", "held", "cmd", "always", "now"} <= set(js["broken"][0]), buf.getvalue()[:200])
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc_brief = cmd_check(argparse.Namespace(**dict(vars(ns2), brief=True)))
        ok("check --brief: one line that says BROKEN", rc_brief == 1 and buf.getvalue().count("\n") == 1 and "BROKEN" in buf.getvalue(), buf.getvalue())
        (repo / "law.txt").write_bytes(keep)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc_ok = cmd_check(argparse.Namespace(**dict(vars(ns2), brief=True)))
        ok("check --brief: restored, one line that says none broken", rc_ok == 0 and "none broken" in buf.getvalue(), buf.getvalue())
        dns = argparse.Namespace(repo=str(repo), out=str(e2e), source=["jsonl:" + str(pj)], a=shas[7], b=None, strict=True, jobs=2, top=30, json=True)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc_d = cmd_diff(dns)
        dj = json.loads(buf.getvalue())
        mv = {m["cmd"]: m for m in dj["moved"]}
        ok("diff: commit 8 moved `grep -c BAD` from 0 to 1 and left `grep -c NEVER` alone", rc_d == 0 and mv.get("grep -c BAD law.txt", {}).get("after", "").endswith("1") and "grep -c NEVER law.txt" not in mv and dj["laws_broken"] == 0, sorted(mv))
        ok("diff: only probes that name a changed file are run", "cat still.txt" not in mv and dj["files_changed"] == 4 and "still" not in dj["probes_run"] and "law" in dj["probes_run"], (dj["files_changed"], dj["probes"]))
        g("checkout", "-q", "-b", "side")
        (repo / "law.txt").write_bytes(keep + b"row 1\n")
        g("commit", "-q", "-am", "side: a duplicate row", day=13)
        side = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True).stdout.strip()
        g("checkout", "-q", "main")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc_side = cmd_diff(argparse.Namespace(**dict(vars(dns), a="main", b=side, json=False)))
        ok("diff --strict: a branch that adds a duplicate row breaks the no-duplicate law, exit 1", rc_side == 1 and "BROKE a law held 4" in buf.getvalue() and "uniq -c" in buf.getvalue(), buf.getvalue())
        ok("diff: a count that rose on the branch is a move, not a broken ratchet", "BROKE a ratchet" not in buf.getvalue() and "wc -l law.txt" in buf.getvalue(), buf.getvalue())
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc_e = cmd_explain(argparse.Namespace(repo=str(repo), out=str(e2e), probe="twin"))
        ok("explain: an ambiguous name lists the candidates and exits 2", rc_e == 2 and "twin-a, twin-b" in buf.getvalue(), buf.getvalue())
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc_e = cmd_explain(argparse.Namespace(repo=str(repo), out=str(e2e), probe="never"))
        ok("explain: a law says INVARIANT and lists no move", rc_e == 0 and "INVARIANT" in buf.getvalue() and "after holding" not in buf.getvalue(), buf.getvalue())
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc_e = cmd_explain(argparse.Namespace(repo=str(repo), out=str(e2e), probe="law-clone"))
        ok("explain: the move is dated 2026-01-08 and pinned to commit 8", rc_e == 0 and "2026-01-08 " + shas[7][:7] in buf.getvalue() and "after holding 2 edits: 0  ->  1" in buf.getvalue(), buf.getvalue())
        pa = place(argparse.Namespace(repo=str(repo), out=None))
        ok("place: on a foreign repo results default to REPO/.assay", pathlib.Path(pa.out) == repo.resolve() / ".assay", pa.out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("SELFTEST " + ("PASS" if not fails else f"FAIL ({len(fails)})"))
    return 1 if fails else 0


def place(a):
    """Default --repo and --out. Inside Autotrade's brain the repo is two folders up and results live beside this
    file; anywhere else the repo is the current folder and results go to REPO/.assay."""
    home = HERE.parents[1] if HERE.parent.name == "brain" and (HERE.parents[1] / ".git").exists() else None
    if getattr(a, "repo", None) is None:
        a.repo = str(home) if home else "."
    if getattr(a, "out", None) is None:
        a.out = str(HERE) if home and pathlib.Path(a.repo).resolve() == home.resolve() else str(pathlib.Path(a.repo).resolve() / ".assay")
    return a


def main(argv=None):
    ap = argparse.ArgumentParser(description="Assay: backtest every check you own against your own history.")
    sub = ap.add_subparsers(dest="command", required=True)

    def parser(name, text, source=False, jobs=False, top=None, js=False):
        s = sub.add_parser(name, help=text, description=text)
        s.add_argument("--repo", help="the git repo (default: Autotrade when run from its brain, else the current folder)")
        s.add_argument("--out", help="where results live (default: beside assay.py in Autotrade, else REPO/.assay)")
        if source:
            s.add_argument("--source", action="append", help="skills | md:DIR | jsonl:FILE (repeatable; default: md:. , or skills + md:brain in Autotrade)")
        if jobs:
            s.add_argument("--jobs", type=int, default=3)
        if top:
            s.add_argument("--top", type=int, default=top)
        if js:
            s.add_argument("--json", action="store_true", help="print one JSON object instead of text")
        return s
    s = parser("run", "mine: replay every probe across history and write the report", source=True, jobs=True, top=40)
    s.add_argument("--snapshots", default="daily", help="daily, or a number of evenly spaced commits")
    s.add_argument("--limit", type=int, default=0)
    s.add_argument("--breed", type=int, default=300, help="breed candidate laws for this many most-edited files (0: none)")
    s.add_argument("--no-prefix", action="store_true", help="skip the append-only check")
    s.add_argument("--no-native", action="store_true", help="skip the laws of files (native.py)")
    s.add_argument("--merges", action="store_true", help="read the laws of files from the commits inside merges too, not only the main line")
    s.add_argument("--fresh", action="store_true", help="ignore the replay memo and run every command again")
    s = parser("laws", "the laws that name a path: read before editing it", top=30, js=True)
    s.add_argument("path")
    s.add_argument("--min", type=int, default=1)
    s = parser("check", "did the uncommitted work break a law? exit 1 if so", jobs=True, top=20, js=True)
    s.add_argument("--min", type=int, default=3, help="only laws that held this many edits")
    s.add_argument("--all", action="store_true", help="run every law, not only those whose files changed")
    s.add_argument("--brief", action="store_true", help="one line, for a session start")
    s = parser("diff", "what a commit or a range did to the answers; laws it broke come first", source=True, jobs=True, top=30, js=True)
    s.add_argument("a", help="a commit (compared with its parent), or the older of two")
    s.add_argument("b", nargs="?", help="the newer commit")
    s.add_argument("--strict", action="store_true", help="exit 1 when a standing law broke")
    s = parser("ack", "record a person's ruling on a break, so it is remembered and not asked about again")
    s.add_argument("commit")
    s.add_argument("path", help="the file, or * for every file that commit broke")
    s.add_argument("--by", required=True, help="who ruled")
    s.add_argument("--reason", required=True)
    s.add_argument("--law", help="only this law (default: every law the commit broke on the path)")
    s = parser("keep", "hand over the next version of anything that is not in git (a file, or a command's output piped in); --gate refuses one that breaks a law")
    s.add_argument("name", help="what to call it; its ending says what kind it is (.csv .jsonl .json .toml .md .txt .log .py)")
    s.add_argument("file", nargs="?", default="-", help="the file to read, or - for standard input")
    s.add_argument("--gate", action="store_true", help="refuse (exit 1) a version that breaks a law, and do not keep it")
    s.add_argument("--label", default="", help="a note kept with this version")
    s = parser("mend", "the smallest edit that makes a file's broken laws hold again, as a diff; it is offered only if the gate then passes")
    s.add_argument("path")
    s.add_argument("--prev", help="the earlier version to mend from (default: the file at HEAD in git)")
    s.add_argument("--write", action="store_true", help="apply the mend to the file")
    s = parser("break", "the opposite use: write a copy of a file with the smallest edit that breaks one law, to test whether a pipeline notices")
    s.add_argument("path")
    s.add_argument("law")
    s.add_argument("--to", help="where to write the broken copy (default: beside the file)")
    s = parser("kept", "the laws of a kept thing, and every break in its kept history")
    s.add_argument("name")
    s = parser("explain", "one probe's whole history: every move, dated and pinned to its commit")
    s.add_argument("probe", help="a probe id from probes.tsv, or a unique part of one")
    sub.add_parser("selftest", help="planted worlds; exit 1 on any miss")
    a = place(ap.parse_args(argv))
    return {"run": cmd_run, "laws": cmd_laws, "check": cmd_check, "diff": cmd_diff, "explain": cmd_explain, "ack": cmd_ack, "selftest": cmd_selftest,
            "keep": lambda a: native.main(["keep", a.name, a.file, "--store", str(pathlib.Path(a.out) / "keep"), "--label", a.label] + (["--gate"] if a.gate else [])),
            "kept": lambda a: native.main(["kept", a.name, "--store", str(pathlib.Path(a.out) / "keep")]),
            "mend": lambda a: __import__("remedy").main(["mend", a.path] + (["--prev", a.prev] if a.prev else []) + (["--write"] if a.write else [])),
            "break": lambda a: __import__("remedy").main(["break", a.path, a.law] + (["--out", a.to] if a.to else []))}[a.command](a)


if __name__ == "__main__":
    sys.exit(main())
