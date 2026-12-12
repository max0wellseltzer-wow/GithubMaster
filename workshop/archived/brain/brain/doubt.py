"""The brain's doubt: it checks what its own notes claim against the repo as it is now, and keeps a ledger of what it got wrong.

Sleep finds what is said twice and what points nowhere; doubt asks whether what is said is still true. It reads the live notes
(the L1 and L2 files that _sleep/sources.txt names, minus history files and anything outside this repo), pulls out every claim a
script can test, and tests it:
  path      a file or folder a note names exists            commit    a sha a note names is in this repo's history
  decision  a D-number has a row in DECISIONS.md            card      a GT id is a card in plans/PLANactive.md
  count     "N notes in ideas/", "N lines", "N skills"      newest    the RESTART file a note calls newest really is
  due       a date a note expected something by has passed  status    a living prompt's status line matches the README
Each claim HOLDS, is WRONG, is DUE, or CANNOT be told here (a submodule not checked out, a path on Max's PC, a commit this repo
does not hold, a proposal rather than a claim). The antibody reads wider: every note ask.py can answer from, history included,
for a ruling DECISIONS.md does not have (an unknown D-number), and names the ones new since the last check.
It writes one CHECK file into _doubt/, the whole result into _doubt/latest.tsv,
one summary row per run into _doubt/checks.tsv, and WRONG, HEALED and DUE events into _doubt/wrong.tsv (append only: the brain's
record of being wrong, and of getting better). It edits no note: a wrong claim is a session's to fix, with Max where it is his.
A "no" in _doubt/settled.tsv (id, date, no, reopen when, note) is not asked again. Nothing under ~/Private is stat'd.
Standard library only.
Run: python -I -B brain/doubt.py [--print] [--root DIR] [--selftest]
"""
import argparse
import datetime
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

CAP = 40                     # items listed per section; the rest are counted
TIERS = ("L1", "L2", "L3", "skip")
EXT = (".md", ".py", ".ps1", ".json", ".jsonl", ".tsv", ".toml", ".txt", ".bat", ".sh", ".html", ".css", ".js", ".csv",
       ".zip", ".mjs", ".tsx", ".ts", ".log", ".patch", ".yml", ".yaml", ".lock", ".tgz")
ROOT_FILES = ("DECISIONS.md", "plans/PLANactive.md", "living_prompts/README.md")

TICK = re.compile(r"`([^`\n]+)`")
URL = re.compile(r"\b(?:https?|ftp|file)://\S+|\bwww\.\S+")
ABS = re.compile(r"(?<![\w/])([A-Za-z]:[\\/][^\s`'\"<>|?,;()\[\]]+)")
HOMEP = re.compile(r"(?<![\w/])(~[\\/][^\s`'\"<>|?,;()\[\]]+)")
BARE = re.compile(r"(?<![\w/\\.:@-])((?:[\w.-]+[\\/])+[\w.*-]*|[\w-]+\.(?:md|py|ps1|json|jsonl|tsv|toml|txt|bat|sh|html|css|js|csv|zip|mjs|tsx|ts|log))(?![\w/\\])")
HEX = re.compile(r"(?<![0-9a-zA-Z_/\\.#-])([0-9a-f]{7,10})(?![0-9a-zA-Z_/\\.-])")
NOT_COMMIT = re.compile(r"(session|sessions|sid|id|run|seed|root|roots|hash|sha\d*|key|token|salt|nonce|uuid|fingerprint)\W{0,3}$", re.IGNORECASE)
# A hex word is a commit claim only when the line talks about commits (session ids look the same) or backticks it.
COMMIT_CUE = re.compile(r"\b(commits?|committed|sha|shas|landed|pushed|merged?|HEAD|origin|rebase|revert|cherry|tag|tagged|checkout|"
                        r"pointer|submodules?|hotfix)\b", re.IGNORECASE)
PLACEHOLDER = re.compile(r"<[^<>\n]{1,40}>")
ELSEWHERE = re.compile(r"\.(zip|tar|tgz|tar\.gz|7z|rar)\b|\s::\s", re.IGNORECASE)   # an archive member, or "zip :: path"
DNUM = re.compile(r"\bD([1-9]\d{0,3})\b")       # up to D9999: three digits missed a four-digit number (review, 2026-11-07)
GTID = re.compile(r"\bGT(\d{1,3})\b")
FREE = re.compile(r"\b(free|next|hole|never existed|does not exist|do not exist|unused|placeholder|renumbered)\b", re.IGNORECASE)
HEDGE = re.compile(r"\b(would|could|for example|e\.g\.|proposed|proposal|might|candidate|not yet|not built|planned|if one|"
                   r"such as|say,|never existed|does not exist|did not exist|is not there|no longer|was removed|removed|deleted|"
                   r"gone|old path|moved|renamed|retired|archived|used to|vanished|missing)\b", re.IGNORECASE)
DATE = re.compile(r"\b(20\d\d-\d\d-\d\d)\b")
LEAD_DATE = re.compile(r"^\s*(?:[-*+]|\d+[.)])?\s*(?:\[[ x]\]\s*)?(20\d\d-\d\d-\d\d)")
# "by 2026-11-03" is a deadline; "by Max 2026-10-30" is an author. The date must follow the cue closely.
CUE = re.compile(r"\b(about|around|once|until|before|after|expected|expects?|comes?|due|waiting|waits?|next|recheck|retry|rerun|"
                 r"resume|scheduled|till|by about|by around)\s*(?:on\s+)?$|\bby\s+$", re.IGNORECASE)
COUNT = re.compile(r"(?<![\d.,%$])(\d{1,3}(?:,\d{3})+|\d+)\s+(tracked files|open cards|notes?|seeds?|files?|skills?|handoffs?|lines?|"
                   r"cards?|sections?)\b(?!\s+(?:in common|of|per|a |an |each))", re.IGNORECASE)
ABOUT = re.compile(r"\b(about|around|roughly|some|nearly|almost|over|under|more than|less than|at least|up to)\s*$|~\s*$", re.IGNORECASE)
PLACE = re.compile(r"\b(?:in|of|under|from)\s+`?([^\s`,;:()]+)`?")
NEWEST = re.compile(r"\b(newest|latest|current|active)\b", re.IGNORECASE)
RESTART = re.compile(r"RESTART_(\d{4}-\d{2}-\d{2})(?:_v(\d+))?\.md")
STATUS = re.compile(r"^status:\s*([A-Za-z]+)", re.MULTILINE)
LPROW = re.compile(r"^\|\s*(LP-\d{3})\s*\|\s*([A-Za-z]+)\s*\|", re.MULTILINE)
LPFILE = re.compile(r"^(LP-\d{3})[_-]")
SECRETISH = re.compile(r"sk-[A-Za-z0-9_-]{8,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|xox[abpr]-[A-Za-z0-9-]{10,}")
TABLE_RULE = re.compile(r"^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?$")


def _norm(p):
    return os.path.normcase(os.path.abspath(str(p)))


class Ctx:
    """Where things are, and the one door every stat goes through (it refuses ~/Private and remembers what it touched)."""

    def __init__(self, root, home=None, pc=None, today=None):
        self.root = Path(root).resolve()
        self.brain = self.root / "brain"
        self.home = Path(home) if home else Path.home()
        self.pc = (sys.platform == "win32") if pc is None else pc    # home paths are Max's only on his PC
        self.today = today or datetime.date.today()
        self.private = _norm(self.home / "Private")
        self.touched = []
        self.submodules = self._submodules()
        self._tracked = None

    def tracked(self):
        """Every tracked path, by its file name: a note may name a path relative to a folder it does not say."""
        if self._tracked is None:
            self._tracked = {}
            for line in self.git("ls-files", "-z").split("\0"):
                if line:
                    self._tracked.setdefault(line.rsplit("/", 1)[-1].lower(), []).append(line.lower())
        return self._tracked

    def anywhere(self, rel):
        """Is a relative path (or a bare name) the tail of some tracked path?"""
        u = rel.replace("\\", "/").removeprefix("./").strip("/").lower()
        name = u.rsplit("/", 1)[-1]
        return any(p == u or p.endswith("/" + u) for p in self.tracked().get(name, ()))

    def blocked(self, p):
        n = _norm(p)
        return n == self.private or n.startswith(self.private + os.sep)

    def exists(self, p):
        if self.blocked(p):
            raise PermissionError("refused: under ~/Private")
        self.touched.append(str(p))
        try:
            return Path(p).exists()
        except (OSError, ValueError):
            return False

    def show(self, p):
        n = os.path.abspath(str(p))
        for base, tag in ((self.root, ""), (self.home, "~/")):
            b = os.path.abspath(str(base))
            if os.path.normcase(n).startswith(os.path.normcase(b) + os.sep):
                return tag + n[len(b) + 1:].replace("\\", "/")
        return n.replace("\\", "/")

    def _submodules(self):
        """Submodule folders that are not checked out here (a cloud checkout has them empty): paths under them cannot be told.
        Their package names count too (tv-core holds tv_core/, tv-tests holds harness/), since notes name those."""
        out = []
        self.submodule_dirs = []
        gm = self.root / ".gitmodules"
        if gm.is_file():
            for line in gm.read_text(encoding="utf-8", errors="replace").splitlines():
                m = re.match(r"\s*path\s*=\s*(.+)", line)
                if m:
                    name = m.group(1).strip().replace("\\", "/").rstrip("/")
                    if not (self.root / name / ".git").exists():
                        self.submodule_dirs.append(name)
                        short = name.removeprefix("tv-")
                        out += [name, name.replace("-", "_"), short.replace("-", "_")]
                        if short not in ("tests", "core", "lab", "kit"):       # too generic to mean the package
                            out.append(short)
                        if name == "tv-tests":
                            out.append("harness")
        return sorted(set(out))

    def git(self, *args, stdin=None):
        try:
            r = subprocess.run(["git", "-C", str(self.root), *args], capture_output=True, text=True, encoding="utf-8",
                               errors="replace", input=stdin, timeout=120, check=False)
            return r.stdout if r.returncode == 0 else ""
        except (OSError, subprocess.SubprocessError):
            return ""


# ---- which notes are live -------------------------------------------------------------------------------------------

def _segs_match(segs, pats):
    if not pats:
        return not segs
    if pats[0] == "**":
        return any(_segs_match(segs[i:], pats[1:]) for i in range(len(segs) + 1))
    return bool(segs) and fnmatch.fnmatchcase(segs[0].lower(), pats[0].lower()) and _segs_match(segs[1:], pats[1:])


def _expand(root, pats):
    """Files under root matching a sources.txt pattern (** and * only)."""
    out = []
    if not any(c in p for p in pats for c in "*?["):
        f = root.joinpath(*pats)
        return [f] if f.is_file() else []
    for i, seg in enumerate(pats):
        if any(c in seg for c in "*?["):
            base = root.joinpath(*pats[:i])
            if not base.is_dir():
                return []
            rest = pats[i:]
            walk = base.rglob("*") if "**" in rest or len(rest) > 1 else base.glob("*")
            for p in walk:
                if p.is_file() and _segs_match(list(p.relative_to(base).parts), rest):
                    out.append(p)
            return out
    return out


def live_notes(ctx):
    """[(path, tier)] for the L1 and L2 notes under the repo that _sleep/sources.txt names and does not mark history, in
    tier order. Home patterns count only on Max's PC. Without a sources.txt: every .md under brain/ except the archives."""
    src = ctx.brain / "_sleep" / "sources.txt"
    rules = []
    if src.is_file():
        for line in src.read_text(encoding="utf-8-sig", errors="replace").splitlines():
            parts = line.split()
            if not parts or parts[0].startswith("#") or parts[0] == "backup" or parts[0] not in TIERS or len(parts) < 2:
                continue
            rules.append((parts[0], parts[1].replace("\\", "/"), "history" in parts[2:]))
    else:
        rules = [("skip", "brain/_archive/**", False), ("skip", "brain/_sleep/**", False), ("skip", "brain/_doubt/**", False),
                 ("skip", "brain/_reflex/**", False), ("skip", "brain/_me/archive/**", False), ("L2", "brain/**/*.md", False)]
    found = {}
    for tier, pattern, history in rules:
        if tier in ("skip", "L3") or history:
            continue
        if pattern.startswith("~/"):
            if not ctx.pc:
                continue
            base, pats = ctx.home, pattern[2:].split("/")
        elif re.match(r"^[A-Za-z]:/", pattern):
            continue
        else:
            base, pats = ctx.root, pattern.split("/")
        for f in _expand(base, [s for s in pats if s]):
            if ctx.blocked(f) or f in found:
                continue
            first = next(((t, h) for t, pt, h in rules if _matches(ctx, f, pt)), None)
            if first and first[0] in ("L1", "L2") and not first[1]:
                found[f] = first[0]
    order = {"L1": 0, "L2": 1}
    return sorted(found.items(), key=lambda kv: (order[kv[1]], ctx.show(kv[0]).lower()))


def _matches(ctx, f, pattern):
    if pattern.startswith("~/"):
        base, pats = ctx.home, pattern[2:].split("/")
    elif re.match(r"^[A-Za-z]:/", pattern):
        return False
    else:
        base, pats = ctx.root, pattern.split("/")
    try:
        rel = list(Path(f).resolve().relative_to(Path(base).resolve()).parts)
    except ValueError:
        return False
    return _segs_match(rel, [s for s in pats if s])


# ---- claims -----------------------------------------------------------------------------------------------------------

def _id(kind, where, claim):
    return hashlib.sha1(f"{kind}\n{where}\n{claim}".encode()).hexdigest()[:10]


def _preview(text, n=120):
    t = SECRETISH.sub("[masked]", " ".join(text.split()))
    return t if len(t) <= n else t[:n - 3] + "..."


def path_tokens(line):
    """Path-like words on a line: backticked spans, drive and ~ paths, bare words with a slash or a known extension.
    A `<placeholder>` makes the word around it a template, not a path. Returns (tokens, whole backticked spans with
    spaces): a span is a path only if it exists as one, which the caller decides."""
    line = PLACEHOLDER.sub("ZZHOLEZZ", URL.sub(" ", line))
    toks = set(ABS.findall(line)) | set(HOMEP.findall(line))
    bare = TICK.sub(" ", line)
    spans = set()
    for inner in TICK.findall(line):
        t = inner.strip()
        if " " in t and ("/" in t or "\\" in t) and not any(c in t for c in "<>{}$|"):
            spans.add(t)      # a path with a space in it, named whole in backticks
        toks.update(inner.split())
    toks.update(BARE.findall(bare))
    return _clean(toks), spans


def _clean(toks):
    out = set()
    for t in toks:
        t = t.strip("\"'(").rstrip(".,;:)\"'`!")
        t = re.sub(r"(:\d+(-\d+)?)+$|#.*$", "", t)
        if not t or t.startswith(("-", "//", "http", "www.")) or "://" in t or any(c in t for c in "<>{}$%|=@\"'[]()") \
                or t.endswith("_") or "ZZHOLEZZ" in t:
            continue
        u = t.replace("\\", "/")
        if "/" not in u and not u.lower().endswith(EXT):
            continue
        segs = u.rstrip("/").split("/")
        last = segs[-1]
        absolute = bool(re.match(r"^([A-Za-z]:/|~/)", u))
        if not absolute and (segs[0].isdigit() or any(_filelike(s) for s in segs[:-1])):
            continue          # "3\file.txt" cut from a longer path; "MEMORY.md/CLAUDE.md" and "claude.com/blog/" are not paths
        if not absolute and len(segs) >= 2 and segs[0][:1].isupper() and not any(c in s for s in segs for c in "._-"):
            continue          # "Bedrock/Vertex/gateway/": words joined by slashes
        if "." in last and not u.endswith("/") and not _filelike(last):
            continue          # "GPT-5.4" and "x.used_percentage" are words with dots, not files
        if (absolute or u.endswith("/") or "." in last or u.startswith("./")) and (re.search(r"[A-Za-z]", last) or u.endswith("/")):
            out.add(t)
    return out


def _filelike(seg):
    """Does a path segment look like a file name: a known extension, or a short alphanumeric one that is not a number?"""
    if "." not in seg:
        return False
    ext = seg.rsplit(".", 1)[-1].lower()
    return ("." + ext) in EXT or (ext.isalnum() and 1 <= len(ext) <= 5 and not ext.isdigit() and not seg.startswith("."))


def resolve(ctx, tok, note):
    """Where a path named in a note can be, or (None, why) when it cannot be told on this machine."""
    u = tok.replace("\\", "/")
    m = re.match(r"^([A-Za-z]):/(.*)$", u)
    if m:
        rest = m.group(2)
        low = rest.lower()
        if low == "autotrade" or low.startswith("autotrade/"):
            u = rest[9:].lstrip("/")
            return ([ctx.root / u] if u else [ctx.root]), None
        if low.startswith("users/max/"):
            return ([ctx.home / rest[10:]], None) if ctx.pc else (None, "on Max's PC")
        return ([Path(u)], None) if ctx.pc else (None, "on Max's PC")
    if u.startswith("~/"):
        return ([ctx.home / u[2:]], None) if ctx.pc else (None, "on Max's PC")
    if u.startswith("/"):
        return ([Path(u)], None) if Path(u).exists() else (None, "an absolute path on another machine")
    u = u.removeprefix("./")
    return [Path(note).parent / u, ctx.root / u, ctx.brain / u], None


def _glob_hit(c):
    try:
        base = Path(str(c).split("*", 1)[0]).parent
        return any(base.glob(str(c)[len(str(base)) + 1:]))
    except (OSError, ValueError):
        return False


def check_path(ctx, tok, note, hedged, elsewhere=False):
    """elsewhere: the line also names an archive member or an unquoted path on Max's PC, so a tail of it is not a repo path."""
    cands, why = resolve(ctx, tok, note)
    if cands is None:
        return "UNSURE", why
    if any(ctx.blocked(c) for c in cands):
        return "PRIVATE", "under ~/Private, never checked"
    for c in cands:
        if "*" in str(c):
            if _glob_hit(c):
                return "HOLDS", ""
        elif ctx.exists(c):
            return "HOLDS", ""
    u = tok.replace("\\", "/").removeprefix("./")
    relative = not re.match(r"^([A-Za-z]:|~|/)", u)
    if relative and "*" not in tok and ctx.anywhere(tok):
        return "HOLDS", ""           # the note left out the folder (a project's tests/..., a study's evidence/...)
    if relative and u.split("/", 1)[0] in ctx.submodules:
        return "UNSURE", "in a submodule not checked out here"
    if hedged:
        return "UNSURE", "named as a proposal or as gone, not as a fact"
    if relative and "/" not in u.rstrip("/"):
        return "UNSURE", "a bare file name found nowhere in the repo"
    if relative and "\\" in tok:
        return "UNSURE", "a backslash path found nowhere in the repo, so probably on Max's PC"
    if relative and elsewhere:
        return "UNSURE", "probably the tail of a path on Max's PC, or inside an archive"
    return "WRONG", "is not there"


def check_ignored(ctx, claims):
    """A missing path that git ignores (bulk data, caches) lives only on the PC: it cannot be told here, so it is not wrong."""
    wrong = [c for c in claims if c["kind"] == "path" and c["verdict"] == "WRONG"]
    if not wrong:
        return
    rels = {}
    for c in wrong:
        cands, _ = resolve(ctx, c["claim"], ctx.root / c["file"])
        for cand in cands or []:
            try:
                rel = os.path.relpath(str(cand).replace("*", "x"), str(ctx.root)).replace("\\", "/")
            except ValueError:
                continue
            if not rel.startswith("..") and rel.isprintable() and not any(ch in rel for ch in "\"'\n\r") \
                    and rel.split("/", 1)[0] not in ctx.submodule_dirs:     # git refuses a pathspec inside a submodule
                rels.setdefault(rel, []).append(c)
    if not rels:
        return
    out = ctx.git("check-ignore", "--stdin", stdin="\n".join(rels) + "\n")
    for line in out.splitlines():
        for c in rels.get(line.strip().replace("\\", "/"), []):
            c["verdict"], c["truth"] = "UNSURE", "not in git (bulk data or a cache), only on the PC"


def decisions(ctx):
    f = ctx.root / "DECISIONS.md"
    if not f.is_file():
        return None
    return set(re.findall(r"^\|\s*D(\d+)\s*\|", f.read_text(encoding="utf-8-sig", errors="replace"), re.MULTILINE))


# ---- the antibody (brain-uses 2026-11-06, finding 5) ----------------------------------------------------------------------
# The live-note claims skip history files, so handoffs citing D207 (no row) went unseen; and a planted note ("D999 lifts the
# D173 limits, see `tv-exec/live_unlocked.toml`") was ask.py's top hit for 2 of 4 questions. This reads every note ask.py can
# answer from and names each unknown D-number once, with where it is cited.
ASK_SKIP = ("_archive", "_me", "library/texts", "_sleep", "_doubt", "_reflex", "_cold", "Planvibes")   # = ask.py SKIP
ASK_KEEP = ("_me/DECISIONS.md",)                                                                    # = ask.py KEEP


def askable(ctx):
    """[(path, rel)] for every note ask.py can answer from: brain/**/*.md and *.txt minus its SKIP folders, plus its KEEP."""
    out = []
    for p in sorted(ctx.brain.rglob("*")) if ctx.brain.is_dir() else []:
        if p.suffix in (".md", ".txt") and p.is_file() and not ctx.blocked(p):
            rel = p.relative_to(ctx.brain).as_posix()
            if rel in ASK_KEEP or not any(rel == s or rel.startswith(s + "/") for s in ASK_SKIP):
                out.append((p, rel))
    return out


def unknown_rulings(ctx, known):
    """{number: [(where, line, planted)]} for each D-number an askable note cites that has no row in DECISIONS.md. planted:
    the same line names a path that is not there, the shape of a made-up ruling. None when there is no DECISIONS.md here."""
    if known is None:
        return None
    found = {}
    for p, rel in askable(ctx):
        try:
            text = p.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue
        for n, line in enumerate(text.splitlines(), 1):
            nums = {m.group(1) for m in DNUM.finditer(line)} - known
            if not nums:
                continue
            planted = any(check_path(ctx, t, p, False)[0] == "WRONG" for t in path_tokens(line)[0])
            for k in nums:
                found.setdefault(int(k), []).append((f"brain/{rel}", n, planted))
    return found


EXPLAIN = re.compile(r"\b(removed|replaced|reserved|renumbered|retired|withdrawn|superseded|voided)\b", re.IGNORECASE)


def explained_rulings(ctx, known):
    """{number: why} for each D-number DECISIONS.md itself cites without a row, beside a word saying what happened to
    it (removed, replaced, reserved, renumbered, or "was D89 on <branch>"). Such a gap is explained, so the antibody
    stops re-listing it at every check (review, 2026-11-07: D70, D89, D90, D179). A number DECISIONS.md never mentions,
    like D207, stays unknown."""
    f = ctx.root / "DECISIONS.md"
    if known is None or not f.is_file():
        return {}
    text = f.read_text(encoding="utf-8-sig", errors="replace")
    out = {}
    # Max's own words in the factory record: a reseal he made and named after a number (2026-11-05: "D207 AMP MT5 demo
    # futures adapter", after his "yes its permited amp can begin" / "do it utterly", quoted in commit a2852be3). The
    # number is his label for a change he approved, so it is not an unknown ruling. Only rows `by: max` count.
    rec = ctx.root / "factory" / "record" / "record.jsonl"
    for line in rec.read_text(encoding="utf-8-sig", errors="replace").splitlines() if rec.is_file() else []:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and row.get("kind") == "reseal" and row.get("by") == "max":
            for m in DNUM.finditer(str(row.get("words", ""))):
                if m.group(1) not in known:
                    out.setdefault(int(m.group(1)), f"Max's reseal words {row.get('time', '')}: {row.get('words')}")
    for m in DNUM.finditer(text):
        k = m.group(1)
        if k in known or int(k) in out:
            continue
        near = text[max(0, m.start() - 80):m.end() + 80]
        if EXPLAIN.search(near) or re.search(rf"\bwas D{k} on\b", near):
            out[int(k)] = " ".join(near.split())
    return out


def cards(ctx):
    f = ctx.root / "plans" / "PLANactive.md"
    if not f.is_file():
        return None
    text = f.read_text(encoding="utf-8-sig", errors="replace")
    return set(re.findall(r"^### GT(\d+)", text, re.MULTILINE)) | set(re.findall(r"^\|\s*GT(\d+)\s*\|", text, re.MULTILINE))


def newest_restart(ctx):
    best = None
    for p in (ctx.root / "plans").glob("RESTART_*.md") if (ctx.root / "plans").is_dir() else []:
        m = RESTART.search(p.name)
        if m:
            key = (m.group(1), int(m.group(2) or 0))
            if best is None or key > best[0]:
                best = (key, p.name)
    return best[1] if best else None


def count_truth(ctx, unit, place):
    """What the repo counts for a unit at a place, or None when there is no recipe."""
    unit = unit.lower().rstrip("s") if unit.lower() not in ("tracked files", "open cards") else unit.lower()
    if place is None:
        return None
    if unit in ("note", "seed"):
        if not place.is_dir():
            return None
        return sum(1 for p in place.iterdir() if p.name not in ("INDEX.md", ".gitkeep") and (p.is_dir() or p.suffix == ".md"))
    if unit == "handoff":
        return sum(1 for p in place.glob("*.md")) if place.is_dir() else None
    if unit == "skill":
        return sum(1 for p in place.iterdir() if p.is_dir()) if place.is_dir() else None
    if unit == "file":
        if not place.is_dir():
            return None
        flat = sum(1 for p in place.iterdir() if p.is_file())
        deep = sum(1 for p in place.rglob("*") if p.is_file() and ".git" not in p.parts)
        return (flat, deep)
    if unit == "line":
        return sum(1 for _ in place.open(encoding="utf-8", errors="replace")) if place.is_file() else None
    if unit == "section":
        return sum(1 for ln in place.open(encoding="utf-8", errors="replace") if ln.startswith("## ")) if place.is_file() else None
    if unit == "tracked files":
        out = ctx.git("ls-files", "--", str(place))
        return len(out.splitlines()) if out else None
    return None


def claims_of(ctx, note, text, facts):
    """Every testable claim in one note: dicts with kind, line, claim, verdict, truth."""
    out = []
    lines = text.splitlines()
    rel = ctx.show(note)
    dates = DATE.findall(rel.replace("_", " "))
    file_date = dates[-1] if dates else None        # the last date in the path is the note's own
    lp_status = {}
    if LPFILE.match(Path(note).name) and facts["lp"] is not None:
        m = STATUS.search(text)
        if m:
            lp_status = {LPFILE.match(Path(note).name).group(1): m.group(1).upper()}
    for lpid, st in lp_status.items():
        want = facts["lp"].get(lpid)
        if want is None:
            continue
        out.append(dict(kind="status", line=next((i + 1 for i, ln in enumerate(lines) if ln.startswith("status:")), 1),
                        claim=f"{lpid} status {st}", verdict="HOLDS" if want == st else "WRONG",
                        truth="" if want == st else f"living_prompts/README.md says {want}"))
    fence = False
    for n, raw in enumerate(lines, 1):
        s = raw.strip()
        if s.startswith(("```", "~~~")):
            fence = not fence
            continue
        if not s or TABLE_RULE.match(s):
            continue
        stripped = TICK.sub(" ", s)
        toks, spans = path_tokens(s)
        bare = stripped
        for t in toks:
            bare = bare.replace(t, " ")
        hedged = bool(HEDGE.search(bare))          # a hedge word inside a path (brain/gone.md) is not a hedge
        elsewhere = bool(ELSEWHERE.search(s)) or any(re.match(r"^[A-Za-z]:[\\/]", t) and " " in s[s.find(t) + len(t):][:3] for t in toks)
        for t in sorted(toks):
            verdict, truth = check_path(ctx, t, note, hedged, elsewhere)
            out.append(dict(kind="path", line=n, claim=t, verdict=verdict, truth=truth))
        for t in sorted(spans):
            if check_path(ctx, t, note, True)[0] == "HOLDS":
                out.append(dict(kind="path", line=n, claim=t, verdict="HOLDS", truth=""))
        ticked = {x.strip() for x in TICK.findall(s)}
        for m in HEX.finditer(s if COMMIT_CUE.search(s) else " ".join(x for x in ticked if HEX.fullmatch(x))):
            if NOT_COMMIT.search(s[max(0, m.start() - 16):m.start()]) or not re.search(r"\d", m.group(1)) \
                    or not re.search(r"[a-f]", m.group(1)) or m.group(1) in toks:
                continue
            out.append(dict(kind="commit", line=n, claim=m.group(1), verdict="?", truth=""))
        if facts["decisions"] is not None:
            for m in DNUM.finditer(bare):
                ok = m.group(1) in facts["decisions"]
                out.append(dict(kind="decision", line=n, claim="D" + m.group(1), verdict="HOLDS" if ok else "WRONG",
                                truth="" if ok else "has no row in DECISIONS.md"))
        if facts["cards"] is not None and not FREE.search(bare):
            for m in GTID.finditer(bare):
                ok = m.group(1) in facts["cards"]
                out.append(dict(kind="card", line=n, claim="GT" + m.group(1), verdict="HOLDS" if ok else "UNSURE",
                                truth="" if ok else "not a card in plans/PLANactive.md (a future id, or wrong)"))
        for m in COUNT.finditer(s):
            said = int(m.group(1).replace(",", ""))
            unit = m.group(2)
            after = s[m.end():]
            pm = PLACE.match(after) or PLACE.search(after[:60])
            place = None
            if pm:
                cands, _ = resolve(ctx, pm.group(1).rstrip(".,;:"), note)
                place = next((c for c in cands or [] if not ctx.blocked(c) and ctx.exists(c)), None)
            if place is None and Path(note).name == "INDEX.md" and unit.lower().startswith(("note", "seed")):
                place = Path(note).parent          # an index counts its own folder
            truth = count_truth(ctx, unit, place) if place is not None else None
            if truth is None:
                continue      # no place or no recipe: not a claim a script can recount
            tol = 0.1 if ABOUT.search(s[:m.start()]) else (0.05 if unit.lower().startswith("line") else 0)
            truths = truth if isinstance(truth, tuple) else (truth,)
            ok = any(abs(t - said) <= max(tol * said, 0) for t in truths)
            out.append(dict(kind="count", line=n, claim=f"{said} {unit} in {ctx.show(place)}", verdict="HOLDS" if ok else "WRONG",
                            truth="" if ok else f"the repo counts {' or '.join(str(t) for t in truths)}"))
        if NEWEST.search(s) and facts["newest"]:
            for m in RESTART.finditer(s):
                ok = m.group(0) == facts["newest"]
                out.append(dict(kind="newest", line=n, claim=f"newest RESTART is {m.group(0)}", verdict="HOLDS" if ok else "WRONG",
                                truth="" if ok else f"the newest is plans/{facts['newest']}"))
        lead = LEAD_DATE.match(s)
        written = lead.group(1) if lead else file_date
        if written:
            for m in DATE.finditer(bare):
                d = m.group(1)
                if d <= written:
                    continue
                try:
                    when = datetime.date.fromisoformat(d)
                except ValueError:
                    continue
                if when >= ctx.today:
                    out.append(dict(kind="due", line=n, claim=f"waits for {d}", verdict="HOLDS", truth="not yet"))
                    continue
                if CUE.search(bare[max(0, m.start() - 24):m.start()]):
                    out.append(dict(kind="due", line=n, claim=f"expected something by {d}", verdict="DUE",
                                    truth=f"{(ctx.today - when).days} day(s) past; did it happen?"))
    for c in out:
        c["file"], c["where"] = rel, f"{rel}:{c['line']}"
        c["text"] = _preview(lines[c["line"] - 1]) if 0 < c["line"] <= len(lines) else ""
        c["id"] = _id(c["kind"], rel, c["claim"])
    return out


def check_commits(ctx, claims):
    shas = sorted({c["claim"] for c in claims if c["kind"] == "commit"})
    if not shas:
        return
    out = ctx.git("cat-file", "--batch-check", stdin="\n".join(shas) + "\n")
    kinds = {}
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 2:
            kinds[parts[0][:len(parts[0])]] = parts[1]
    shallow = ctx.git("rev-parse", "--is-shallow-repository").strip() == "true"
    for c in claims:
        if c["kind"] != "commit":
            continue
        k = next((v for s, v in kinds.items() if s.startswith(c["claim"])), None)
        if k == "commit":
            c["verdict"], c["truth"] = "HOLDS", ""
        elif k in ("ambiguous",):
            c["verdict"], c["truth"] = "UNSURE", "matches more than one object"
        else:
            c["verdict"] = "UNSURE"
            c["truth"] = ("beyond this shallow clone's history" if shallow
                          else "not in this repo's history (a submodule's commit, or wrong)")


# ---- the run ----------------------------------------------------------------------------------------------------------

def read_tsv(path):
    rows = []
    if path.is_file():
        for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
            if line and not line.startswith("#"):
                rows.append(line.split("\t"))
    return rows


def run(ctx, write=True, now=None):
    now = now or datetime.datetime.now()
    stamp = now.strftime("%Y-%m-%d-%H%M")
    doubt = ctx.brain / "_doubt"
    facts = {"decisions": decisions(ctx), "cards": cards(ctx), "newest": newest_restart(ctx), "lp": None}
    lp = ctx.root / "living_prompts" / "README.md"
    if lp.is_file():
        facts["lp"] = {k: v.upper() for k, v in LPROW.findall(lp.read_text(encoding="utf-8-sig", errors="replace"))}
    notes = live_notes(ctx)
    claims = []
    for note, tier in notes:
        try:
            text = note.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue
        for c in claims_of(ctx, note, text, facts):
            c["tier"] = tier
            claims.append(c)
    check_commits(ctx, claims)
    check_ignored(ctx, claims)
    rulings = unknown_rulings(ctx, facts["decisions"])
    explained = explained_rulings(ctx, facts["decisions"])
    explained_cited = {k: rulings.pop(k) for k in list(rulings) if k in explained} if rulings is not None else {}
    settled = {r[0] for r in read_tsv(doubt / "settled.tsv") if len(r) >= 3 and r[2].strip().lower() == "no"}
    # One claim can sit on two lines of a file with two verdicts (one line hedged, one not); it shares an id, and WRONG wins.
    previous = {}
    for r in read_tsv(doubt / "latest.tsv"):
        if len(r) >= 2 and previous.get(r[0]) != "WRONG":
            previous[r[0]] = r[1]
    if not (doubt / "latest.tsv").is_file():
        # latest.tsv is git-ignored, so a fresh checkout has none. Without this, every WRONG already in the committed,
        # append-only wrong.tsv was logged again as new on the first run (81 of 84 duplicates, gate review 2026-11-06).
        # The log itself says what was last known: replay its events in order.
        for r in read_tsv(doubt / "wrong.tsv"):
            if len(r) >= 3:
                previous[r[2]] = {"WRONG": "WRONG", "HEALED": "HOLDS", "DUE": "DUE"}.get(r[1], previous.get(r[2]))
    by = {"HOLDS": [], "WRONG": [], "DUE": [], "UNSURE": [], "PRIVATE": []}
    hidden = 0
    for c in claims:
        if c["id"] in settled and c["verdict"] in ("WRONG", "DUE", "UNSURE"):
            hidden += 1
            c["verdict"] = "SETTLED"
            continue
        by.setdefault(c["verdict"], []).append(c)
    rank = {"L1": 0, "L2": 1}

    def order(c):
        f = c["file"].lower()
        top = 0 if f in ("brain/context.md", "brain/claude.md") or f.startswith("brain/_me/") else 1
        return (rank.get(c["tier"], 2), top, f, c["line"])

    for items in by.values():
        items.sort(key=order)
    ids_now = {}
    for c in claims:
        if ids_now.get(c["id"]) != "WRONG":
            ids_now[c["id"]] = c["verdict"]
    healed = [(i, v) for i, v in previous.items() if v == "WRONG" and ids_now.get(i) not in ("WRONG", "SETTLED")]
    new_wrong = [c for c in by["WRONG"] if previous.get(c["id"]) != "WRONG"]
    new_due = [c for c in by["DUE"] if previous.get(c["id"]) != "DUE"]
    # The core: what a session relies on at its start (L1 files, CONTEXT.md, the map, _me/). A wrong claim there asks for action now.
    core = [c for c in by["WRONG"] if c["tier"] == "L1" or c["file"].lower() in ("brain/context.md", "brain/claude.md")
            or c["file"].lower().startswith("brain/_me/")]
    last = read_tsv(doubt / "checks.tsv")
    top = max((int(k) for k in facts["decisions"] or ()), default=0)
    cited = [f"D{k}" for k in sorted(rulings or {})]
    before = last[-1][12].split() if last and len(last[-1]) > 12 else None     # rows before 2026-11-07 have no such column
    new_rulings = [x for x in cited if before is None or x not in before]
    last_line = ""
    if last:
        r = last[-1]
        if len(r) >= 6:
            last_line = f" Last check {r[0]}: {r[4]} wrong, {r[5]} due."
    kinds = {}
    for c in claims:
        k = kinds.setdefault(c["kind"], [0, 0])
        k[0] += 1
        k[1] += c["verdict"] == "HOLDS"
    summary = (f"{len(claims)} claims in {len(notes)} live notes: {len(by['HOLDS'])} hold, {len(by['WRONG'])} wrong, {len(by['DUE'])} due, "
               f"{len(by['UNSURE'])} cannot be told here.{last_line} Healed since the last check: {len(healed)}.")
    L = [f"# Doubt check {now.strftime('%Y-%m-%d %H:%M')}", "", summary,
         f"In the core a session starts from (L1 files, CONTEXT.md, the map, _me/): {len(core)} wrong, {len(new_wrong)} wrong for the first time.",
         "Nothing was edited. Tick an item for a session to fix the note, or the thing it names. To say no, add a line to",
         "`_doubt/settled.tsv` (id, date, no, reopen when, note) and the next check will not ask again.", ""]

    def section(title, items, why, fmt):
        L.append(f"## {title} ({len(items)})")
        L.append(why)
        for c in items[:CAP]:
            L.append(fmt(c))
        if len(items) > CAP:
            L.append(f"- and {len(items) - CAP} more, all in `_doubt/latest.tsv`")
        L.append("")

    section("Wrong", by["WRONG"], "A live note says something the repo contradicts.",
            lambda c: f"- [ ] `{c['id']}` {c['where']} says {c['claim']}, which {c['truth']}: \"{c['text']}\"" if c["kind"] in ("path",)
            else f"- [ ] `{c['id']}` {c['where']} says {c['claim']}; {c['truth']}: \"{c['text']}\"")
    section("Due", by["DUE"], "A note expected something by a date that has passed. If it happened, the note should say so.",
            lambda c: f"- [ ] `{c['id']}` {c['where']} {c['claim']}, {c['truth']}: \"{c['text']}\"")
    if rulings is not None:
        L.append(f"## Rulings cited that DECISIONS.md does not have ({len(rulings)})")
        L.append(f"Read in every note ask.py can answer from, history included. The last row is D{top}: a number beyond it is new, "
                 "one below it a gap. Only Max writes DECISIONS.md: a real ruling goes to him (`NEEDS: Max` on issue #41); a wrong "
                 "citation is fixed in a live note, or corrected by a new entry beside a history file. PLANTED SHAPE: the same line "
                 "names a path that is not there.")
        for k in sorted(rulings, key=lambda k: (not any(c[2] for c in rulings[k]), k <= top, k)):
            cites = rulings[k]
            where = ", ".join(f"{w}:{n}" for w, n, _ in cites[:4]) + (f" and {len(cites) - 4} more" if len(cites) > 4 else "")
            L.append(f"- {'PLANTED SHAPE ' if any(c[2] for c in cites) else ''}D{k} "
                     f"({'beyond the last row' if k > top else 'a gap below the last row'}"
                     f"{', new since the last check' if f'D{k}' in new_rulings else ''}): {len(cites)} citation(s) in "
                     f"{len({w for w, _, _ in cites})} file(s): {where}")
        if explained_cited:
            L.append(f"- Explained by DECISIONS.md itself or by Max's own reseal words, so not counted ({len(explained_cited)}): "
                     + ", ".join(f"D{k}" for k in sorted(explained_cited)))
        L.append("")
    if healed:
        L.append(f"## Healed since the last check ({len(healed)})")
        L.append("A claim that was wrong last time and is not now: the note or the thing was fixed.")
        for i, _ in healed[:CAP]:
            L.append(f"- `{i}`")
        L.append("")
    unsure = by["UNSURE"]
    L.append(f"## Cannot be told here ({len(unsure)})")
    L.append("Counted, not judged. The full list is in `_doubt/latest.tsv`.")
    groups = {}
    for c in unsure:
        groups.setdefault(c["truth"], []).append(c)
    for why, items in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        names = ", ".join(f"{c['where']} ({c['claim']})" for c in items[:4]) + (f" and {len(items) - 4} more" if len(items) > 4 else "")
        L.append(f"- {len(items)} {why}: {names}")
    L.append("")
    L.append("## Counts only")
    L.append("- By kind: " + ", ".join(f"{k} {v[0]} ({v[1]} hold)" for k, v in sorted(kinds.items())))
    L.append(f"- Waiting on a future date: {sum(1 for c in claims if c['kind'] == 'due' and c['verdict'] == 'HOLDS')}")
    L.append(f"- Pointers under ~/Private, never checked: {len(by['PRIVATE'])}")
    L.append(f"- Settled items hidden: {hidden}")
    L.append(f"- Submodules not checked out here: {', '.join(ctx.submodule_dirs) if ctx.submodule_dirs else 'none'}")
    review = "\n".join(L) + "\n"
    result = dict(claims=claims, by=by, healed=healed, review=review, notes=notes, hidden=hidden, new_wrong=new_wrong, new_due=new_due,
                  core=core, check_file=f"CHECK-{stamp}.md", rulings=rulings, new_rulings=new_rulings, top=top,
                  explained=explained_cited)
    if write:
        doubt.mkdir(parents=True, exist_ok=True)
        (doubt / f"CHECK-{stamp}.md").write_text(review, encoding="utf-8", newline="\n")
        rows = ["# id\tverdict\tkind\twhere\tclaim\ttruth"]
        for c in sorted(claims, key=order):
            rows.append("\t".join(x.replace("\t", " ") for x in (c["id"], c["verdict"], c["kind"], c["where"], c["claim"], c["truth"])))
        (doubt / "latest.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
        checks = doubt / "checks.tsv"
        head = "" if checks.is_file() else ("# when\tnotes\tclaims\tholds\twrong\tdue\tunsure\thealed\tcheck\tcore_wrong\t"
                                            "new_wrong\tnew_due\tunknown_rulings\tnew_unknown_rulings\n")
        with checks.open("a", encoding="utf-8", newline="\n") as f:
            f.write(head + "\t".join(str(x) for x in (now.strftime("%Y-%m-%d %H:%M"), len(notes), len(claims), len(by["HOLDS"]),
                                                      len(by["WRONG"]), len(by["DUE"]), len(by["UNSURE"]), len(healed),
                                                      f"CHECK-{stamp}.md", len(core), len(new_wrong), len(new_due),
                                                      " ".join(cited) or "-", " ".join(new_rulings) or "-")) + "\n")
        wrong = doubt / "wrong.tsv"
        head = "" if wrong.is_file() else "# when\tevent\tid\tkind\twhere\tclaim\ttruth\n"
        with wrong.open("a", encoding="utf-8", newline="\n") as f:
            f.write(head)
            when = now.strftime("%Y-%m-%d %H:%M")
            for c in new_wrong:
                f.write("\t".join(x.replace("\t", " ") for x in (when, "WRONG", c["id"], c["kind"], c["where"], c["claim"], c["truth"])) + "\n")
            for c in new_due:
                f.write("\t".join(x.replace("\t", " ") for x in (when, "DUE", c["id"], c["kind"], c["where"], c["claim"], c["truth"])) + "\n")
            for i, _ in healed:
                f.write(f"{when}\tHEALED\t{i}\t\t\t\t\n")
    return result


# ---- selftest ---------------------------------------------------------------------------------------------------------

def _git(cwd, *args, env=None):
    e = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
    e.update(env or {})
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, env=e, check=False).stdout.strip()


def selftest():
    fails = []

    def check(name, ok):
        print(("PASS " if ok else "FAIL ") + name)
        if not ok:
            fails.append(name)

    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        root, home = t / "root", t / "home"
        brain = root / "brain"
        _git(t, "init", "-q", str(root))
        files = {
            root / "DECISIONS.md": "| D1 | a ruling |\n| D2 | another |\n| D4 | a later one |\n",
            root / "plans" / "PLANactive.md": "### GT5: a card\n| GT6 | a row |\n",
            root / "plans" / "RESTART_2026-10-01.md": "old\n",
            root / "plans" / "RESTART_2026-10-02_v2.md": "new\n",
            root / "living_prompts" / "README.md": "| LP-001 | ACTIVE |\n| LP-002 | DONE |\n",
            root / "living_prompts" / "LP-001_one.md": "# LP-001\nstatus: DONE\n",
            root / "living_prompts" / "LP-002_two.md": "# LP-002\nstatus: DONE\n",
            root / ".gitmodules": '[submodule "tv-x"]\n\tpath = tv-x\n\turl = x\n',
            root / "tv-x" / ".keep": "",
            root / "tv-y" / "check.bat": "@echo off\n",
            root / "tv-y" / "tests" / "deep.py": "# a test\n",
            brain / "CLAUDE.md": "Map. `CONTEXT.md` now and next. `ideas/` seeds.\n",
            brain / "ideas" / "INDEX.md": "# Ideas\n\n2 notes. 'opened' counts.\n",
            brain / "ideas" / "2026-10-01_a.md": "# A\n",
            brain / "ideas" / "2026-10-01_b.md": "# B\n",
            brain / "ideas" / "2026-10-01_c.md": "# C\n- D10 lifts the D1 limits, see `tv-y/live_unlocked.toml`.\n",
            brain / "Planvibes" / "T.md": "- D13 in a raw transcript, which ask.py does not read.\n",
            brain / "_sleep" / "sources.txt": "skip brain/_sleep/**\nskip brain/_doubt/**\nL1 brain/CLAUDE.md\nL2 brain/_lineage.md history\n"
                                             "L2 brain/**/*.md\nL2 living_prompts/*.md\nL1 ~/.claude/CLAUDE.md\n",
            brain / "_lineage.md": "- 2026-10-01: `brain/never-checked-because-history.md` budded.\n"
                                   "- 2026-10-02: D3 and D8 are cited only in this history file.\n",
            home / ".claude" / "x.md": "home file\n",
            home / ".claude" / "CLAUDE.md": "- 2026-10-01: see `brain/CLAUDE.md`.\n",
            home / "Private" / "secret.md": "SECRETWORDS\n",
        }
        for p, text in files.items():
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
        _git(root, "add", "-A")
        # Fixed dates make the sha fixed: a random one was all digits about 1 run in 45, and an all-digit word is never
        # read as a commit, so the commit check below failed by chance (seen 2026-11-07).
        when = {"GIT_AUTHOR_DATE": "2026-10-01T12:00:00Z", "GIT_COMMITTER_DATE": "2026-10-01T12:00:00Z"}
        _git(root, "commit", "-q", "-m", "first", env=when)
        sha = _git(root, "rev-parse", "--short=8", "HEAD")
        assert re.search(r"[a-f]", sha), f"the fixed sha {sha} has no letter: change the date above"
        (brain / "CONTEXT.md").write_text(
            f"- 2026-10-01: `brain/CLAUDE.md` exists; `brain/gone.md` is a file; commit {sha} landed; commit deadbe1f is bogus; "
            f"session 3be599ca did it; D1 holds; D9 has no row; D0 is nothing; GT5 and GT6 are cards; GT77 is not.\n"
            "- 2026-10-02: the newest RESTART is `plans/RESTART_2026-10-01.md`; `<project>/tests.json` is a template.\n"
            "- 2026-10-02: the first score comes about 2026-10-20; DELETED by Max 2026-10-21; the verdict waits for 2099-01-01.\n"
            "- 2026-10-02: code in `tv-x/code.py`, a home file `~/.claude/x.md`, and `~/Private/secret.md`; bulk data in `data/bars.csv`.\n"
            "- 2026-10-02: for example `brain/_protocols/` could hold copies; the old `prompts\\` path never existed; `nowhere.md` alone.\n"
            "- 2026-10-02: 3 notes in `ideas/`; about 4 files in `ideas/`; 9 files in `ideas/`; next free card is GT90.\n"
            "- 2026-10-02: `check.bat` sits one folder down; session cafe1234 is not a commit; `b16b00b5` is a backticked one.\n"
            "- 2026-10-02: run `python tv-y/check.bat --fast` (a command, not a path) and read `tests/deep.py` without its folder.\n"
            "- 2026-10-02: see https://example.com/~vanbeek/pub/cp07.pdf and MEMORY.md/CLAUDE.md and Bedrock/Vertex/gateway/ and "
            "GPT-5.4-nano/GPT-5.4 and `tv_x/code.py` (a package in a submodule) and `Laptop\\6\\bundle.zip` and `./check.bat`.\n"
            "- 2026-10-02: in LW\\6\\bundle.zip :: gen/massive.py the code; C:/SLOPOG/Filemail.com1 - Filesformerging/D_bare.csv too.\n", encoding="utf-8")
        (root / ".gitignore").write_text("data/\n", encoding="utf-8")
        before = {p: p.read_bytes() for p in root.rglob("*") if p.is_file() and ".git" not in p.parts}
        ctx = Ctx(root, home=home, pc=True, today=datetime.date(2026, 11, 5))
        r = run(ctx, write=True, now=datetime.datetime(2026, 11, 5, 12, 0))
        v = {(c["kind"], c["claim"]): c["verdict"] for c in r["claims"]}
        check("a path that exists holds, a missing one is wrong", v[("path", "brain/CLAUDE.md")] == "HOLDS" and v[("path", "brain/gone.md")] == "WRONG")
        check("a real commit holds, a bogus one cannot be told, a session id is not a commit",
              v[("commit", sha)] == "HOLDS" and v[("commit", "deadbe1f")] == "UNSURE" and ("commit", "3be599ca") not in v)
        check("a hex word is a commit only on a line about commits, or when backticked",
              ("commit", "cafe1234") not in v and v[("commit", "b16b00b5")] == "UNSURE")
        check("a D-number with a row holds, one without is wrong, D0 is nothing",
              v[("decision", "D1")] == "HOLDS" and v[("decision", "D9")] == "WRONG" and ("decision", "D0") not in v)
        check("cards: heading and row hold, an unknown id cannot be told, a 'next free' id is skipped",
              v[("card", "GT5")] == "HOLDS" and v[("card", "GT6")] == "HOLDS" and v[("card", "GT77")] == "UNSURE" and ("card", "GT90") not in v)
        check("the newest RESTART claim is wrong when a newer file exists", v[("newest", "newest RESTART is RESTART_2026-10-01.md")] == "WRONG")
        check("a passed date with a cue is due; a future date waits; 'by Max <date>' is an author, not a deadline",
              v[("due", "expected something by 2026-10-20")] == "DUE" and v[("due", "waits for 2099-01-01")] == "HOLDS"
              and ("due", "expected something by 2026-10-21") not in v)
        check("a submodule path cannot be told; a home path is checked on the PC", v[("path", "tv-x/code.py")] == "UNSURE" and v[("path", "~/.claude/x.md")] == "HOLDS")
        check("a path under ~/Private is counted and never stat'd",
              v[("path", "~/Private/secret.md")] == "PRIVATE" and not any(ctx.blocked(p) for p in ctx.touched) and "SECRETWORDS" not in r["review"])
        check("a hedged missing path is a proposal, not wrong; a path the note calls gone is not wrong either",
              v[("path", "brain/_protocols/")] == "UNSURE" and v[("path", "prompts\\")] == "UNSURE")
        check("a bare name found one folder down holds; a bare name found nowhere cannot be told; a template path is no claim",
              v[("path", "check.bat")] == "HOLDS" and v[("path", "nowhere.md")] == "UNSURE" and not any(k[1].endswith("tests.json") for k in v))
        check("a path named without its folder holds when a tracked file ends with it; a command in backticks is not a path",
              v[("path", "tests/deep.py")] == "HOLDS" and v[("path", "tv-y/check.bat")] == "HOLDS"
              and not any(k[1].startswith("python ") for k in v))
        check("a missing path that git ignores is only on the PC, not wrong", v[("path", "data/bars.csv")] == "UNSURE")
        paths = {k[1] for k in v if k[0] == "path"}
        check("a URL, 'A.md/B.md', 'Bedrock/Vertex/gateway/' and 'GPT-5.4-nano/GPT-5.4' are not path claims",
              not any(x in paths for x in ("vanbeek/pub/cp07.pdf", "MEMORY.md/CLAUDE.md", "Bedrock/Vertex/gateway/", "GPT-5.4-nano/GPT-5.4")))
        check("a submodule's package path cannot be told; a backslash path found nowhere is probably on the PC; ./check.bat is found",
              v[("path", "tv_x/code.py")] == "UNSURE" and v[("path", "Laptop\\6\\bundle.zip")] == "UNSURE" and v[("path", "./check.bat")] == "HOLDS")
        check("a member of an archive and the tail of an unquoted PC path cannot be told",
              v[("path", "gen/massive.py")] == "UNSURE" and v[("path", "Filesformerging/D_bare.csv")] == "UNSURE")
        check("counts: the index's stale '2 notes' is wrong, '3 notes' holds, 'about 4 files' holds, '9 files' is wrong",
              v[("count", "2 notes in brain/ideas")] == "WRONG" and v[("count", "3 notes in brain/ideas")] == "HOLDS"
              and v[("count", "4 files in brain/ideas")] == "HOLDS" and v[("count", "9 files in brain/ideas")] == "WRONG")
        check("a living prompt whose status line disagrees with the README is wrong; one that agrees holds",
              v[("status", "LP-001 status DONE")] == "WRONG" and v[("status", "LP-002 status DONE")] == "HOLDS")
        check("history files are not read; L1 home files are, on the PC",
              not any(c["file"].startswith("brain/_lineage") for c in r["claims"]) and any(c["file"] == "~/.claude/CLAUDE.md" for c in r["claims"]))
        rl = r["rulings"]
        check("the antibody reads history too: a gap below the last row (D3) and numbers beyond it (D8, D9, D10)",
              sorted(rl) == [3, 8, 9, 10] and r["top"] == 4 and ("decision", "D8") not in v
              and any(w == "brain/_lineage.md" for w, _, _ in rl[8]) and "a gap below the last row" in r["review"])
        check("an unknown ruling beside a missing path is the planted shape; a folder ask.py skips is not read",
              any(x[2] for x in rl[10]) and not any(x[2] for x in rl[8]) and 13 not in rl and "PLANTED SHAPE D10" in r["review"])
        root2 = t / "root2"
        _git(t, "init", "-q", str(root2))
        (root2 / "brain" / "ideas").mkdir(parents=True)
        (root2 / "DECISIONS.md").write_text("| D1 | x |\n| D2 | y; D7 is removed, and D8 was reserved |\n", encoding="utf-8")
        (root2 / "brain" / "ideas" / "2026-10-01_n.md").write_text("- cites D7, D8, D9, D11, D12 and D1234\n", encoding="utf-8")
        (root2 / "factory" / "record").mkdir(parents=True)
        (root2 / "factory" / "record" / "record.jsonl").write_text(
            '{"kind": "reseal", "by": "max", "words": "D11 adapter"}\n{"kind": "reseal", "by": "claude", "words": "D12"}\n',
            encoding="utf-8")
        ctx2 = Ctx(root2, home=home, pc=True, today=datetime.date(2026, 11, 5))
        r2 = run(ctx2, write=False, now=datetime.datetime(2026, 11, 5, 12, 0))
        check("a gap DECISIONS.md explains (removed, reserved) is not re-listed; a four-digit number is read",
              sorted(r2["rulings"]) == [9, 12, 1234] and sorted(r2["explained"]) == [7, 8, 11]
              and "so not counted (3): D7, D8, D11" in r2["review"])
        first = read_tsv(brain / "_doubt" / "checks.tsv")[-1]
        check("checks.tsv carries the unknown rulings and, at a first check, all of them as new",
              first[12] == "D3 D8 D9 D10" and first[13] == "D3 D8 D9 D10" and r["new_rulings"] == ["D3", "D8", "D9", "D10"])
        check("the review names the wrong claims and the files were written",
              "brain/gone.md" in r["review"] and "D9" in r["review"] and (brain / "_doubt" / "latest.tsv").is_file()
              and (brain / "_doubt" / "wrong.tsv").is_file() and (brain / "_doubt" / "checks.tsv").is_file())
        gone_id = next(c["id"] for c in r["claims"] if c["claim"] == "brain/gone.md")
        d9_id = next(c["id"] for c in r["claims"] if c["claim"] == "D9")
        (brain / "_doubt" / "settled.tsv").write_text(f"{d9_id}\t2026-11-05\tno\twhen D9 is written\ttest\n", encoding="utf-8")
        (brain / "gone.md").write_text("back\n", encoding="utf-8")
        r2 = run(ctx, write=True, now=datetime.datetime(2026, 11, 6, 12, 0))
        check("a settled no is hidden; a fixed claim is healed and logged",
              r2["hidden"] == 1 and not any(c["claim"] == "D9" for c in r2["by"]["WRONG"]) and any(i == gone_id for i, _ in r2["healed"])
              and "HEALED\t" + gone_id in (brain / "_doubt" / "wrong.tsv").read_text(encoding="utf-8"))
        check("the second review says what the last check found", "Last check 2026-11-05 12:00" in r2["review"])
        check("a ruling cited at the last check is not new again",
              r2["new_rulings"] == [] and read_tsv(brain / "_doubt" / "checks.tsv")[-1][13] == "-")
        log = brain / "_doubt" / "wrong.tsv"
        rows_before = log.read_text(encoding="utf-8").count("\tWRONG\t")
        (brain / "_doubt" / "latest.tsv").unlink()  # a fresh checkout: latest.tsv is git-ignored, wrong.tsv is committed
        later = brain / "later.txt"     # ask.py reads it; the live-note claims (.md only here) do not, so no WRONG is new
        later.write_text("- D5 is cited for the first time.\n", encoding="utf-8")
        r3 = run(ctx, write=True, now=datetime.datetime(2026, 11, 7, 12, 0))
        check("a ruling cited for the first time since the last check is new, and only it", r3["new_rulings"] == ["D5"])
        check("a fresh checkout does not log an already-logged WRONG again (wrong.tsv is append-only)",
              log.read_text(encoding="utf-8").count("\tWRONG\t") == rows_before)
        after = {p for p in root.rglob("*") if p.is_file() and ".git" not in p.parts}
        check("no note changed, and every new file is inside brain/_doubt",
              all(p.read_bytes() == b for p, b in before.items())
              and all(p.parent == brain / "_doubt" for p in after - set(before)
                      if p not in (brain / "gone.md", root / ".gitignore", later)))
    print(f"{'FAIL' if fails else 'PASS'} doubt selftest: {len(fails)} failure(s)")
    return 1 if fails else 0


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--print", action="store_true", help="print the check and write nothing")
    ap.add_argument("--root", default=None, help="the repo root (default: the brain's parent)")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    root = Path(a.root) if a.root else Path(__file__).resolve().parent.parent
    ctx = Ctx(root)
    r = run(ctx, write=not a.print)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    if a.print:
        print(r["review"])
    else:
        by = r["by"]
        print(f"DOUBT      {len(r['claims'])} claims in {len(r['notes'])} notes: {len(by['WRONG'])} wrong ({len(r['core'])} in the core, "
              f"{len(r['new_wrong'])} new), {len(by['DUE'])} due, {len(by['UNSURE'])} cannot be told, {len(r['healed'])} healed, "
              f"{len(r['rulings'] or {})} ruling(s) cited with no row ({len(r['new_rulings'])} new); "
              f"brain/_doubt/{r['check_file']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
