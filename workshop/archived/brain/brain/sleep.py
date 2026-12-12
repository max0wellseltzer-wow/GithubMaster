"""The brain's sleep: what changed since the last sleep, what is said twice, what points nowhere, what is never read.

Reads the memory files that _sleep/sources.txt names and writes one REVIEW file into _sleep/. It moves, merges and
deletes nothing: Max answers each item, and a "no" written in _sleep/settled.tsv is not asked again.
Nothing under ~/Private is ever stat'd or read. Standard library only; the minhash and merkle-tree skills are used
when they are installed, and exact matching stands in when they are not.
Run: python brain/sleep.py [--replay [--days N]] [--print] [--selftest]   (or brain/sleep.ps1)
"""
import argparse
import fnmatch
import hashlib
import json
import os
import re
import stat
import sys
import tempfile
import time
from pathlib import Path

TIERS = ("L1", "L2", "L3", "skip")
MIN_WORDS = 8        # a block shorter than this is too small to call a fact
NEAR = 0.6           # word 3-gram Jaccard at which two blocks say the same thing (proposed)
PERMS, BANDS, ROWS = 64, 16, 4
STILL_DAYS = 30      # unchanged this long: still (proposed)
RIPE_DAYS = 14       # a seed this old is ripe, as in pulse.ps1
DORMANT_DAYS = 14    # never read and at least this old: dormant (proposed)
CAP = 40             # items listed per section; the rest are counted
PRUNE = {".git", "node_modules", ".venv", "venv", "__pycache__", ".pytest_cache", ".mypy_cache", "site-packages",
         "skills", "plugins", "data", "_archive", "_sleep", ".claude-flow"}
MEMORY_NAMES = ("claude.md", "memory.md", "context.md", "restart_*.md")

BULLET = re.compile(r"^([-*+]|\d+[.)])\s+")
GEN = re.compile(r"^<!--\s*[\w.-]+:(begin|end)\b")        # a generated block, copied in by a tool (tv_core.promptkit)
TABLE_RULE = re.compile(r"^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?$")
LP_ID = re.compile(r"^([A-Za-z]{1,6}-\d{2,4})[_-]")      # LP-001_name.md is also named by "LP-001"
WORDS = re.compile(r"[a-z0-9]+")
CONCEPT = re.compile(r"[a-z]{4,20}")
ABS = re.compile(r"(?<![\w/])([A-Za-z]:[\\/][^\s`'\"<>|*?,;()\[\]]*)")
HOMEP = re.compile(r"(?<![\w/])(~[\\/][^\s`'\"<>|*?,;()\[\]]*)")
TICK = re.compile(r"`([^`\n]{3,200})`")
LINK = re.compile(r"\]\(([^)\s]+)\)")
OLD = re.compile(r"\b(superseded|obsolete|outdated|deprecated)\b", re.I)
SECRETISH = re.compile(r"sk-[A-Za-z0-9_-]{8,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|xox[abpr]-[A-Za-z0-9-]{10,}"
                       r"|(?=[A-Za-z0-9+_=-]*\d)(?=[A-Za-z0-9+_=-]*[A-Za-z])[A-Za-z0-9+_=-]{32,}")
REMINDER = re.compile(r"<system-reminder>.*?</system-reminder>", re.S)
STOP = {"okay", "please", "thanks", "thank", "yeah", "gonna", "wanna", "hello", "sorry", "actually", "really"}


def _norm(p):
    return os.path.normcase(os.path.abspath(str(p)))


def _load_libs():
    """The minhash and merkle-tree skills, from the repo's skill-library/ first (the skills moved there on 2026-10-30,
    03a3a846), then the repo mirror .claude/skills, then ~/.claude/skills."""
    repo = Path(__file__).resolve().parent.parent
    libs = {}
    for name, folder in (("minhash", "minhash"), ("merkle", "merkle-tree")):
        for base in (repo / "skill-library", repo / ".claude" / "skills", Path.home() / ".claude" / "skills"):
            if (base / folder / (name + ".py")).is_file():
                if str(base / folder) not in sys.path:
                    sys.path.append(str(base / folder))
                try:
                    libs[name] = __import__(name)
                except Exception:
                    pass
                break
    return libs


class Ctx:
    """Where things are, and the one door every stat and read goes through (it refuses ~/Private)."""

    def __init__(self, root, home, brain, transcripts=None):
        self.root, self.home, self.brain = Path(root), Path(home), Path(brain)
        self.sleep = self.brain / "_sleep"
        self.private = _norm(self.home / "Private")
        self.transcripts = Path(transcripts) if transcripts else self.home / ".claude" / "projects"
        self.touched = []
        self._projects = None

    def blocked(self, p):
        n = _norm(p)
        return n == self.private or n.startswith(self.private + os.sep)

    def stat(self, p):
        if self.blocked(p):
            return None
        self.touched.append(str(p))
        try:
            return os.stat(p)
        except (OSError, ValueError):
            return None

    def read(self, p):
        if self.blocked(p):
            raise PermissionError("refused: under ~/Private")
        self.touched.append(str(p))
        return Path(p).read_bytes()

    def scandir(self, d):
        if self.blocked(d):
            return []
        self.touched.append(str(d))
        try:
            return [e for e in os.scandir(d) if not e.is_symlink() and not getattr(e, "is_junction", bool)()]
        except OSError:
            return []

    def show(self, p):
        n = os.path.abspath(str(p))
        for base, tag in ((self.root, ""), (self.home, "~/")):
            b = os.path.abspath(str(base))
            if os.path.normcase(n).startswith(os.path.normcase(b) + os.sep):
                return tag + n[len(b) + 1:].replace("\\", "/")
        return n.replace("\\", "/")

    def projects(self):
        if self._projects is None:
            self._projects = [Path(e.path) for e in self.scandir(self.root) if e.is_dir() and e.name not in PRUNE]
        return self._projects


# ---- sources.txt -------------------------------------------------------------------------------------------------

class Rule:
    def __init__(self, ctx, tier, pattern, history, line):
        self.tier, self.pattern, self.history, self.line = tier, pattern, history, line
        self.base, self.pats = _split(ctx, pattern)
        # Both sides lowercase: _segs_match lowercases the file's segments, and _norm (os.path.normcase) lowercases
        # only on Windows. Before 2026-11-06 the base kept its case, so on Linux a root like /home/user/Autotrade
        # matched no file and the sleep read 0 files while printing "0 dead".
        self.segs = [s.lower() for s in _norm(self.base).split(os.sep)] + [s.lower() for s in self.pats]
        self.segs = [s for s in self.segs if s]

    def matches(self, path):
        return _segs_match([s for s in _norm(path).split(os.sep) if s], self.segs)


def _split(ctx, pattern):
    t = pattern.replace("\\", "/")
    if t.startswith("~/"):
        base, rest = ctx.home, t[2:]
    elif re.match(r"^[A-Za-z]:/", t):
        base, rest = Path(t[:3]), t[3:]
    else:
        base, rest = ctx.root, t
    return base, [s for s in rest.split("/") if s]


def _wild(seg):
    return any(c in seg for c in "*?[")


def _segs_match(segs, pats):
    if not pats:
        return not segs
    if pats[0] == "**":
        return any(_segs_match(segs[i:], pats[1:]) for i in range(len(segs) + 1))
    return bool(segs) and fnmatch.fnmatchcase(segs[0].lower(), pats[0]) and _segs_match(segs[1:], pats[1:])


def refusal(ctx, rule):
    """Why a pattern may not be used, or None. A wildcard that could reach ~/Private is refused."""
    fixed = rule.base
    rest = list(rule.pats)
    while rest and not _wild(rest[0]):
        fixed = fixed / rest.pop(0)
    f = _norm(fixed)
    if ctx.blocked(fixed):
        return "it is under ~/Private"
    if rest and (ctx.private == f or ctx.private.startswith(f.rstrip(os.sep) + os.sep)):
        return "its wildcard could reach ~/Private"
    return None


def load_rules(ctx):
    rules, backups, problems = [], [], []
    path = ctx.sleep / "sources.txt"
    if ctx.stat(path) is None:
        return rules, backups, ["no _sleep/sources.txt: nothing to read"]
    for n, line in enumerate(ctx.read(path).decode("utf-8", "replace").splitlines(), 1):
        parts = line.split()
        if not parts or parts[0].startswith("#"):
            continue
        if parts[0] == "backup":
            if len(parts) == 4 and parts[2] == "=":
                backups.append((parts[1], parts[3]))
            else:
                problems.append(f"sources.txt line {n}: a backup line is: backup COPY = LIVE")
            continue
        flags = parts[2:]
        if parts[0] not in TIERS or len(parts) < 2 or any(f != "history" for f in flags):
            problems.append(f"sources.txt line {n}: not understood: {line.strip()}")
            continue
        rules.append(Rule(ctx, parts[0], parts[1], "history" in flags, n))
    return rules, backups, problems


def _expand(ctx, base, pats, out):
    if ctx.blocked(base):
        return
    if not pats:
        st = ctx.stat(base)
        if st and stat.S_ISREG(st.st_mode):
            out.add(Path(base))
        return
    head = pats[0]
    if head == "**":
        for full, rel in _walk(ctx, Path(base)):
            if _segs_match([s.lower() for s in rel], [p.lower() for p in pats]):
                out.add(full)
    elif _wild(head):
        for e in ctx.scandir(base):
            if fnmatch.fnmatchcase(e.name.lower(), head.lower()) and (len(pats) == 1) == e.is_file():
                _expand(ctx, Path(e.path), pats[1:], out)
    else:
        _expand(ctx, Path(base) / head, pats[1:], out)


def _walk(ctx, base, rel=(), depth=None, prune=frozenset()):
    for e in ctx.scandir(base):
        if e.is_dir():
            if e.name in prune or (depth is not None and len(rel) + 1 >= depth):
                continue
            yield from _walk(ctx, Path(e.path), rel + (e.name,), depth, prune)
        elif e.is_file():
            yield Path(e.path), rel + (e.name,)


def collect(ctx, rules):
    found, refused = set(), []
    for r in rules:
        why = refusal(ctx, r)
        if why:
            refused.append(f"sources.txt line {r.line} ({r.pattern}): refused, {why}")
            continue
        if r.tier != "skip":
            _expand(ctx, r.base, r.pats, found)
    sources = {}
    for f in found:
        rule = next((r for r in rules if r.matches(f)), None)
        if rule and rule.tier != "skip" and not ctx.blocked(f):
            sources[f] = rule
    return sources, refused


# ---- reading ------------------------------------------------------------------------------------------------------

def units(text):
    """Blocks of a markdown file: a bullet with its wrapped lines, a paragraph, a heading or a table row.
    Front matter, code, table header rows and generated blocks (<!-- x:begin --> ... <!-- x:end -->) are skipped:
    a generated block is copied on purpose, and its home is the tool that writes it."""
    out, cur, fence, gen, start = [], [], False, False, 0
    lines = text.splitlines()

    def flush():
        if cur:
            out.append((start, " ".join(cur)))
            cur.clear()

    first = 0
    if lines and lines[0].strip() == "---":
        first = next((i + 1 for i in range(1, len(lines)) if lines[i].strip() in ("---", "...")), 0)
    for n, line in enumerate(lines[first:], first + 1):
        s = line.strip()
        m = GEN.match(s)
        if m:
            flush()
            gen = m.group(1) == "begin"
            continue
        if gen:
            continue
        if s.startswith("|") and (TABLE_RULE.match(s) or (n < len(lines) and TABLE_RULE.match(lines[n].strip()))):
            flush()
            continue
        if s.startswith(("```", "~~~")):
            flush()
            fence = not fence
            continue
        if fence:
            continue
        if not s or s == "---":
            flush()
            continue
        if s.startswith("#"):
            # A heading names a section; it states no fact, and templates repeat it on purpose.
            flush()
            continue
        if s.startswith("|") or BULLET.match(s):
            flush()
            start = n
            cur.append(s)
            if s.startswith("|"):
                flush()
            continue
        if not cur:
            start = n
        cur.append(s)
    flush()
    return out


def _preview(text, n=110):
    t = SECRETISH.sub("[masked]", " ".join(text.split()))
    return t if len(t) <= n else t[:n - 3] + "..."


def _id(kind, keys):
    return hashlib.sha1((kind + "\n" + "\n".join(sorted(keys))).encode("utf-8")).hexdigest()[:10]


def _groups(n, pairs):
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in pairs:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra
    g = {}
    for i in range(n):
        g.setdefault(find(i), []).append(i)
    return [sorted(m) for m in g.values() if len(m) > 1]


def said_twice(ctx, sources, texts, libs):
    """Groups of blocks that say the same thing, sorted into what each group means."""
    us = []
    for f, rule in sources.items():
        for line, text in units(texts[f]):
            w = WORDS.findall(text.lower())
            if len(w) >= MIN_WORDS:
                us.append({"file": f, "rule": rule, "line": line, "text": text, "words": w,
                           "key": hashlib.sha1(" ".join(w).encode()).hexdigest()})
    pairs, by_key = [], {}
    for i, u in enumerate(us):
        by_key.setdefault(u["key"], []).append(i)
    for idx in by_key.values():
        pairs += [(idx[0], j) for j in idx[1:]]
    mh = libs.get("minhash")
    if mh:
        sh = [{" ".join(u["words"][i:i + 3]) for i in range(len(u["words"]) - 2)} for u in us]
        firsts = {idx[0] for idx in by_key.values()}
        sigs = {i: mh.signature(sh[i], num_perm=PERMS, seed=1) for i in firsts}
        for a, b in mh.lsh_candidates(sigs, BANDS, ROWS):
            if mh.exact_jaccard(sh[a], sh[b]) >= NEAR:
                pairs.append((a, b))
    out = {"home": [], "archive": [], "copies": 0, "cited": 0, "inside": 0, "pointers": 0, "same_note": 0,
           "units": len(us)}
    found = {"home": {}, "archive": {}}
    for g in _groups(len(us), pairs):
        ms = [us[i] for i in g]
        # A block that names another member's file (a map line such as "`CONTEXT.md`: what is true now") points to
        # that file; it is not a second home. A shared name (two CLAUDE.md files) proves nothing, so it is kept.
        keep = [m for m in ms if not any(o["file"] != m["file"] and o["file"].name.lower() != m["file"].name.lower()
                                         and o["file"].name.lower() in m["text"].lower() for o in ms)]
        if len(keep) < len(ms):
            out["pointers"] += 1
        ms = keep
        if len(ms) < 2:
            continue
        files = {m["file"] for m in ms}
        live = [m for m in ms if m["rule"].tier in ("L1", "L2") and not m["rule"].history]
        hist = [m for m in ms if m["rule"].history]
        arch = [m for m in ms if m["rule"].tier == "L3"]
        live_files = {m["file"] for m in live}
        lead = (live or ms)[0]
        if len(live_files) >= 2:
            kind = "home"
        elif len(files) == 1:
            out["inside"] += 1 if live else 0
            continue
        elif live:
            out["copies" if arch else "cited"] += 1
            continue
        elif not hist and len({m["file"] for m in arch}) >= 2:
            # The same note filed in several folders (C--Autotrade/x.md, C--Users-Max/archive/x.md) is one memory
            # copied, not a fact that recurs; it is only counted.
            if len({m["file"].stem.lower() for m in arch}) < 2:
                out["same_note"] += 1
                continue
            kind = "archive"
        else:
            continue
        # Groups found in the same set of files are one item: two files that share ten lines are one choice.
        slot = found[kind].setdefault(frozenset(files), {"ms": ms, "keys": [], "lead": lead, "n": 0})
        slot["keys"] += [f"{ctx.show(m['file'])}|{m['key']}" for m in ms]
        slot["n"] += 1
    for kind, slots in found.items():
        rows = []
        for fs, s in slots.items():
            ms = sorted(s["ms"], key=lambda m: ctx.show(m["file"]))
            where = ", ".join(f"{ctx.show(m['file'])}:{m['line']}" for m in ms[:4]) + (f" and {len(ms) - 4} more" if len(ms) > 4 else "")
            more = f" ({s['n']} blocks in common; one is shown)" if s["n"] > 1 else ""
            rows.append((len({f.stem.lower() for f in fs}), s["n"], _id(kind, s["keys"]),
                         f"{where}{more}: \"{_preview(s['lead']['text'])}\""))
        rows.sort(key=lambda t: (-t[0], -t[1], t[2]))
        out[kind] = [(i, t) for _, _, i, t in rows]
    out["exact_only"] = not mh
    return out


def _tokens(line, exists=lambda t: False):
    """Path-like words on a line. A backticked path with spaces in it is one path when exists() finds it."""
    toks = set(ABS.findall(line)) | set(HOMEP.findall(line)) | set(LINK.findall(line))
    whole = set()
    for inner in TICK.findall(line):
        t = inner.strip()
        if " " in t and ("/" in t or "\\" in t) and exists(t):
            whole.add(t)
        else:
            toks.update(inner.split())
    toks = {t for t in toks if not any(w != t and w.startswith(t) for w in whole)} | whole
    out = set()
    for t in toks:
        t = t.strip("\"'(").rstrip(".,;:)\"'`")
        t = re.sub(r"(:\d+(-\d+)?)+$|#.*$", "", t)
        if not t or t.startswith(("-", "//", "http", "www.")) or "://" in t or any(c in t for c in "<>{}$%*?|=@") or t.endswith("_"):
            continue
        u = t.replace("\\", "/")
        absolute = bool(re.match(r"^([A-Za-z]:/|~/)", u))
        last = u.rstrip("/").rsplit("/", 1)[-1]
        if absolute or ("/" in u and ("." in last or u.endswith("/") or u.startswith("./"))):
            out.add(t)
    return out


def dead_pointers(ctx, sources, texts):
    dead, private = [], 0
    for f, rule in sources.items():
        if rule.tier not in ("L1", "L2") or rule.history:
            continue
        def where(t, dirs=()):
            """Where a path on a line of f could be: it may be relative to f, the root, f's project, any project,
            or a folder named on the same line (`my-business/` ... `clients/`)."""
            u = t.replace("\\", "/")
            if u.startswith("~/"):
                return [ctx.home / u[2:]]
            if re.match(r"^[A-Za-z]:/", u):
                return [Path(u)]
            u = u[2:] if u.startswith("./") else u
            cands = [f.parent / u, ctx.root / u]
            if _norm(f).startswith(_norm(ctx.root) + os.sep):
                top = Path(_norm(f)[len(_norm(ctx.root)) + 1:]).parts[0]
                cands.append(ctx.root / top / u)
            cands += [p / u for p in ctx.projects()]
            cands += [b / d / u for d in dirs if d != t for b in (f.parent, ctx.root)]
            return cands

        def found(t):
            cs = where(t)
            return not any(ctx.blocked(c) for c in cs) and any(ctx.stat(c) is not None for c in cs)

        seen = set()
        for n, line in enumerate(texts[f].splitlines(), 1):
            toks = _tokens(line, found)
            dirs = [d for d in toks if d.endswith(("/", "\\")) and not re.match(r"^([A-Za-z]:|~)[\\/]", d)]
            for t in sorted(toks - seen):
                seen.add(t)
                cands = where(t, dirs)
                if any(ctx.blocked(c) for c in cands):
                    private += 1
                    continue
                if not any(ctx.stat(c) is not None for c in cands):
                    dead.append((_id("dead", [f"{ctx.show(f)}|{t}"]), f"{ctx.show(f)}:{n} names `{t}`, which is not there"))
    return dead, private


def orphans(ctx, sources, texts):
    """brain/ and living_prompts/ files that nothing else names, by file name or by their folder."""
    extra = [ctx.read(p).decode("utf-8", "replace").lower() for p in ctx.brain.glob("*.p[sy]*")
             if p.suffix in (".ps1", ".py") and ctx.stat(p)]
    homes = [_norm(ctx.brain), _norm(ctx.root / "living_prompts")]
    out = []
    for f in sources:
        n = _norm(f)
        if not any(n.startswith(h + os.sep) for h in homes):
            continue
        # A file in a named subfolder (ideas/, my-business/) counts as named; brain/ itself is named everywhere.
        name = f.name.lower()
        folder = None if _norm(f.parent) in homes else f.parent.name.lower() + "/"
        others = [t.lower() for g, t in texts.items() if g != f] + extra
        ident = LP_ID.match(f.stem)
        ident = ident.group(1).lower() if ident else None
        if not any(name in t or f.stem.lower() in t or (folder and folder in t) or (ident and ident in t) for t in others):
            out.append((_id("orphan", [ctx.show(f)]), f"{ctx.show(f)}: no other memory file or brain script names it"))
    return out


def census(ctx, rules, sources):
    """Memory-shaped files the sleep does not read (a new CLAUDE.md, MEMORY.md, RESTART file, or auto-memory)."""
    known = {_norm(f) for f in sources}
    found = set()
    for full, rel in _walk(ctx, ctx.root, depth=3, prune=PRUNE):
        if any(fnmatch.fnmatchcase(rel[-1].lower(), m) for m in MEMORY_NAMES):
            found.add(full)
    _expand(ctx, ctx.home / ".claude", ["CLAUDE.md"], found)
    _expand(ctx, ctx.transcripts, ["*", "memory", "**"], found)
    out = []
    for f in sorted(found):
        if _norm(f) in known or any(r.matches(f) for r in rules if r.tier == "skip"):
            continue
        out.append((_id("census", [ctx.show(f)]), f"{ctx.show(f)}: add it to sources.txt, or a skip line"))
    return out


def archive_health(ctx, sources, texts):
    """memory-prune's scan on archive folders that have a MEMORY.md, unless a file there names ~/Private."""
    try:
        repo = Path(__file__).resolve().parent.parent
        here = next((d for d in (repo / "skill-library" / "memory-prune", repo / ".claude" / "skills" / "memory-prune")
                     if (d / "memory_prune.py").is_file()), repo / "skill-library" / "memory-prune")
        if str(here) not in sys.path:
            sys.path.append(str(here))
        import memory_prune
    except Exception:
        return ["memory-prune skill not found: archive health not checked"]
    out = []
    for f, rule in sorted(sources.items()):
        if rule.tier != "L3" or f.name.lower() != "memory.md":
            continue
        folder = f.parent
        mentions = [t for g, t in texts.items() if g.parent == folder and re.search(r"[\\/]private\b", t, re.I)]
        if mentions:
            out.append(f"{ctx.show(folder)}: not scanned, a file there names a Private path")
            continue
        try:
            r = memory_prune.scan(str(folder))
        except Exception as e:
            out.append(f"{ctx.show(folder)}: memory-prune failed ({type(e).__name__})")
            continue
        kinds = ", ".join(f"{k} {v}" for k, v in sorted(r["counts"].items())) or "nothing to prune"
        out.append(f"{ctx.show(folder)}: {r['n_memories']} memories; {kinds}")
    return out


# ---- replay: the transcripts --------------------------------------------------------------------------------------

def replay(ctx, days, now):
    """Which memory files sessions read (Read tool calls), and the words Max types most."""
    reads, last, words = {}, {}, {}
    stats = {"files": 0, "mb": 0.0, "prompts": 0}
    for f, rel in _walk(ctx, ctx.transcripts):
        if not f.name.endswith(".jsonl"):
            continue
        st = ctx.stat(f)
        if not st or (days is not None and now - st.st_mtime > days * 86400):
            continue
        stats["files"] += 1
        stats["mb"] += st.st_size / 1e6
        sub = "subagents" in [r.lower() for r in rel]
        session = f.stem
        with open(f, "rb") as fh:
            for line in fh:
                if b'"name":"Read"' in line:
                    try:
                        d = json.loads(line)
                    except ValueError:
                        continue
                    content = (d.get("message") or {}).get("content")
                    for it in content if isinstance(content, list) else []:
                        if isinstance(it, dict) and it.get("type") == "tool_use" and it.get("name") == "Read":
                            fp = (it.get("input") or {}).get("file_path")
                            if isinstance(fp, str):
                                k = _norm(fp)
                                reads[k] = reads.get(k, 0) + 1
                                last[k] = max(last.get(k, ""), d.get("timestamp") or "")
                elif not sub and b'"role":"user","content":"' in line:
                    try:
                        d = json.loads(line)
                    except ValueError:
                        continue
                    if d.get("type") != "user" or d.get("isMeta") or d.get("isCompactSummary") or d.get("isSidechain"):
                        continue
                    text = (d.get("message") or {}).get("content")
                    if not isinstance(text, str) or text.lstrip().startswith(("<", "Caveat:")):
                        continue
                    text = REMINDER.sub(" ", text)[:4000].lower()
                    stats["prompts"] += 1
                    pid = hashlib.sha1(text.encode()).hexdigest()[:12]
                    for w in set(CONCEPT.findall(text)):
                        e = words.setdefault(w, (set(), set()))
                        e[0].add(pid)
                        e[1].add(session)
    return reads, last, words, stats


# ---- the sleep ----------------------------------------------------------------------------------------------------

def _tsv(ctx, name):
    p = ctx.sleep / name
    if ctx.stat(p) is None:
        return []
    return [l.split("\t") for l in ctx.read(p).decode("utf-8", "replace").splitlines() if l and not l.startswith("#")]


def _fingerprint(libs, leaves):
    mk = libs.get("merkle")
    if mk and leaves:
        return mk.MerkleTree(leaves).root.hex()[:12]
    return hashlib.sha256(b"\n".join(leaves)).hexdigest()[:12]


def run(ctx, replay_on=False, days=None, write=True, now=None, libs=None):
    now = now or time.time()
    libs = _load_libs() if libs is None else libs
    stamp = time.strftime("%Y-%m-%d %H:%M", time.localtime(now))
    rules, backups, problems = load_rules(ctx)
    sources, refused = collect(ctx, rules)
    raw = {f: ctx.read(f) for f in sources}
    texts = {f: b.decode("utf-8", "replace").lstrip("﻿") for f, b in raw.items()}
    sha = {f: hashlib.sha256(b).hexdigest() for f, b in raw.items()}
    mtime = {f: ctx.stat(f).st_mtime for f in sources}
    tiers = {t: [f for f, r in sources.items() if r.tier == t] for t in ("L1", "L2", "L3")}
    l1_bytes = sum(len(raw[f]) for f in tiers["L1"])

    # REPLAY and FINGERPRINT: what changed since the last sleep, and one root for all of it.
    leaves = sorted(f"{ctx.show(f)}\t{sha[f]}".encode("utf-8") for f in sources)
    root = _fingerprint(libs, leaves)
    before = {row[0]: row for row in _tsv(ctx, "manifest.tsv") if len(row) >= 3}
    now_rows = {ctx.show(f): [ctx.show(f), sources[f].tier, sha[f][:12], str(len(raw[f])),
                              time.strftime("%Y-%m-%d", time.localtime(mtime[f]))] for f in sources}
    new = sorted(set(now_rows) - set(before))
    gone = sorted(set(before) - set(now_rows))
    changed = sorted(p for p in set(now_rows) & set(before) if now_rows[p][2] != before[p][2])
    history = _tsv(ctx, "roots.tsv")
    prev = history[-1] if history else None

    twice = said_twice(ctx, sources, texts, libs)
    dead, private_ptrs = dead_pointers(ctx, sources, texts)
    orph = orphans(ctx, sources, texts)
    cens = census(ctx, rules, sources)
    health = archive_health(ctx, sources, texts)
    old = []
    for f in tiers["L1"] + tiers["L2"]:
        if sources[f].history:
            continue
        for n, line in enumerate(texts[f].splitlines(), 1):
            if OLD.search(line):
                old.append((_id("old", [f"{ctx.show(f)}|{line.strip()}"]), f"{ctx.show(f)}:{n}: \"{_preview(line)}\""))
    drift = []
    for copy, live in backups:
        c, l = _split(ctx, copy), _split(ctx, live)
        c, l = Path(c[0], *c[1]), Path(l[0], *l[1])
        if ctx.blocked(c) or ctx.blocked(l):
            problems.append(f"backup {copy} = {live}: refused, it is under ~/Private")
            continue
        if ctx.stat(c) is None or ctx.stat(l) is None:
            drift.append((_id("drift", [copy, "missing"]), f"{copy} or {live} is missing"))
        elif hashlib.sha256(ctx.read(c)).digest() != hashlib.sha256(ctx.read(l)).digest():
            drift.append((_id("drift", [copy, hashlib.sha256(ctx.read(l)).hexdigest()]),
                          f"{copy} differs from {live}: run brain/snapshot.ps1"))
    ripe = []
    for e in ctx.scandir(ctx.brain / "ideas"):
        if e.is_file() and e.name != ".gitkeep":
            age = int((now - ctx.stat(e.path).st_mtime) / 86400)
            if age >= RIPE_DAYS:
                ripe.append((_id("ripe", [e.name]), f"brain/ideas/{e.name}: {age} days old; bud it, cross it or compost it"))
    still = sorted((f for f in tiers["L1"] + tiers["L2"] if now - mtime[f] >= STILL_DAYS * 86400), key=lambda f: mtime[f])

    # RENT: does each live file earn its place? Only the transcripts can say, so without --replay it is unassessed.
    rent, dormant, concepts, rstats, top_reads = {}, [], [], None, []
    if replay_on:
        reads, last, words, rstats = replay(ctx, days, now)
        for f in tiers["L1"] + tiers["L2"]:
            n = reads.get(_norm(f), 0)
            if sources[f].tier == "L1" or f.name.lower() == "claude.md":
                rent[f] = "STRUCTURAL"
            elif n:
                rent[f] = "RECEIPTED"
            elif now - mtime[f] >= DORMANT_DAYS * 86400:
                rent[f] = "DORMANT"
                dormant.append((_id("dormant", [ctx.show(f)]),
                                f"{ctx.show(f)}: no session has opened it with Read; merge it or let it earn its place"))
            else:
                rent[f] = "NEW"
        top_reads = sorted(((reads.get(_norm(f), 0), ctx.show(f), last.get(_norm(f), "")[:10]) for f in sources
                            if reads.get(_norm(f))), reverse=True)[:8]
        vocab = set()
        for f in tiers["L1"] + tiers["L2"]:
            vocab.update(CONCEPT.findall(texts[f].lower()))
        for w, (ps, ss) in words.items():
            if len(ps) >= 3 and len(ss) >= 2 and w not in vocab and w not in STOP:
                concepts.append((len(ps), len(ss), w))
        concepts.sort(key=lambda t: (-t[0], -t[1], t[2]))
        concepts = [(_id("concept", [w]), f"\"{w}\": in {p} of Max's prompts across {s} sessions; no live memory file has it")
                    for p, s, w in concepts[:25]]

    settled = {row[0] for row in _tsv(ctx, "settled.tsv") if len(row) >= 3 and row[2].strip().lower().startswith("no")}
    sections = [
        ("Pick one home", "Live memory says the same thing in two files. Pick the file that owns it; the other points to it.", twice["home"]),
        ("Dead pointers", "A live memory file names a path that is not there.", dead),
        ("Recurs in the archive", "Said in two or more archived memories and in no live file. Promote it? Max's call.", twice["archive"]),
        ("Concepts with no home", "Words Max keeps using that no live memory file holds (from --replay).", concepts),
        ("Never read", "Live files no session opened with Read (from --replay). Merge or earn.", dormant),
        ("Orphans", "Brain or living-prompt files that nothing names.", orph),
        ("Still says it is old", "A live line calls something superseded, obsolete, outdated or deprecated.", old),
        ("Ripe seeds", f"Ideas {RIPE_DAYS} or more days old.", ripe),
        ("Backup drift", "A backup copy is not the same as its live file.", drift),
        ("Not read by the sleep", "Memory-shaped files no sources.txt line covers.", cens),
    ]
    hidden = sum(1 for _, _, items in sections for i, _ in items if i in settled)
    shown = [(t, why, [(i, x) for i, x in items if i not in settled]) for t, why, items in sections]
    n_items = sum(len(items) for _, _, items in shown)

    lines = [f"# Sleep review {stamp}", "",
             f"Root `{root}` over {len(sources)} memory files (L1 {len(tiers['L1'])}, L2 {len(tiers['L2'])}, "
             f"L3 {len(tiers['L3'])}). Last sleep: {prev[0] + ', root ' + prev[1] if prev else 'none'}.",
             "Nothing was moved, merged or deleted. Tick an item for a session to act on it with Max. To say no, add a line",
             "to `_sleep/settled.tsv` (id, date, no, reopen when, note) and the next sleep will not ask again.", ""]
    if prev and prev[1] == root:
        lines += ["The root is the same as the last sleep: no memory file changed.", ""]
    for title, why, items in shown:
        if not items:
            continue
        lines += [f"## {title} ({len(items)})", why]
        lines += [f"- [ ] `{i}` {x}" for i, x in items[:CAP]]
        if len(items) > CAP:
            lines.append(f"- and {len(items) - CAP} more")
        lines.append("")
    prev_l1 = int(prev[3]) if prev and len(prev) > 3 and prev[3].isdigit() else None
    lines += ["## Counts only",
              f"- Since the last sleep: {len(new)} new, {len(changed)} changed, {len(gone)} gone"
              + (f" (changed: {', '.join(changed[:8])}{' ...' if len(changed) > 8 else ''})" if changed and before else ""),
              f"- L1 size: {l1_bytes} bytes" + (f" (was {prev_l1})" if prev_l1 is not None else "")
              + "; " + ", ".join(f"{ctx.show(f)} {len(raw[f])}" for f in sorted(tiers["L1"], key=lambda f: -len(raw[f]))[:4]),
              f"- Blocks compared: {twice['units']}"
              + (" (exact matches only: the minhash skill was not found)" if twice["exact_only"] else
                 f" (near-duplicates at word 3-gram Jaccard {NEAR}, proposed)"),
              f"- Live facts also in the archive: {twice['copies']}; live text that cites a history file: {twice['cited']}; "
              f"said twice inside one live file: {twice['inside']}; map lines that point to the file they match: "
              f"{twice['pointers']}; one archived note filed in several folders: {twice['same_note']}",
              f"- Still (unchanged {STILL_DAYS}+ days): {len(still)}"
              + (f", oldest {', '.join(ctx.show(f) for f in still[:4])}" if still else ""),
              f"- Pointers under ~/Private, never checked: {private_ptrs}",
              f"- Settled items hidden: {hidden}"]
    if replay_on:
        counts = {k: sum(1 for v in rent.values() if v == k) for k in ("STRUCTURAL", "RECEIPTED", "DORMANT", "NEW")}
        lines += [f"- Replay: {rstats['files']} transcripts, {rstats['mb']:.0f} MB, {rstats['prompts']} typed prompts"
                  + (f" (last {days} days)" if days is not None else ""),
                  "- Rent (Read tool calls only): " + ", ".join(f"{k} {v}" for k, v in counts.items()),
                  "- Most read: " + ("; ".join(f"{p} {n}x (last {d})" for n, p, d in top_reads) or "none")]
    else:
        lines.append("- Rent: UNASSESSED (run with --replay to count what sessions read)")
    lines += [f"- Archive health (memory-prune): {h}" for h in health]
    lines += [f"- {p}" for p in problems + refused]
    lines.append("")
    text = "\n".join(lines)

    name = f"REVIEW-{time.strftime('%Y-%m-%d-%H%M', time.localtime(now))}.md"
    if write:
        ctx.sleep.mkdir(exist_ok=True)
        _write(ctx, name, text)
        _write(ctx, "manifest.tsv", "# path\ttier\tsha12\tbytes\tmodified\n"
               + "".join("\t".join(now_rows[p]) + "\n" for p in sorted(now_rows)))
        rows = history + [[stamp, root, str(len(sources)), str(l1_bytes), str(n_items), name]]
        _write(ctx, "roots.tsv", "# when\troot\tfiles\tl1_bytes\titems\treview\n" + "".join("\t".join(r) + "\n" for r in rows))
        if ctx.stat(ctx.sleep / "settled.tsv") is None:
            _write(ctx, "settled.tsv", "# id\tdate\tanswer (no)\treopen when\tnote\n")
    summary = [f"SLEPT      {stamp}, root {root}" + (f" (was {prev[1]})" if prev and prev[1] != root else " (same as last sleep)" if prev else ""),
               f"READ       {len(sources)} files: L1 {len(tiers['L1'])} ({l1_bytes} bytes), L2 {len(tiers['L2'])}, L3 {len(tiers['L3'])}; "
               f"{len(new)} new, {len(changed)} changed, {len(gone)} gone since the last sleep",
               f"SAID TWICE {len(twice['home'])} pick-one-home, {len(twice['archive'])} recur in the archive, {twice['copies']} archived copies",
               f"POINTERS   {len(dead)} dead; ORPHANS {len(orph)}; OLD {len(old)}; RIPE {len(ripe)}; DRIFT {len(drift)}; CENSUS {len(cens)}",
               "RENT       " + (f"{len(dormant)} dormant, {len(concepts)} homeless concepts ({rstats['files']} transcripts, {rstats['mb']:.0f} MB)"
                                if replay_on else "unassessed (add --replay)"),
               f"REVIEW     {('brain/_sleep/' + name) if write else '(printed, not written)'}: {n_items} items, {hidden} settled hidden"]
    if not sources:
        summary.insert(1, "UNASSESSED read 0 files: no rule matched any file, so every 0 below is unproven, not clean")
    for p in problems + refused:
        summary.append(f"WARNING    {p}")
    return {"root": root, "sources": sources, "sections": dict((t, items) for t, _, items in shown), "twice": twice,
            "refused": refused, "problems": problems, "private_ptrs": private_ptrs, "rent": rent, "review": text,
            "summary": summary, "name": name}


def _write(ctx, name, text):
    p = ctx.sleep / name
    if not _norm(p).startswith(_norm(ctx.sleep) + os.sep):
        raise PermissionError("the sleep writes only inside brain/_sleep")
    p.write_text(text, encoding="utf-8", newline="\n")


# ---- self-test ----------------------------------------------------------------------------------------------------

def selftest():
    fails = []

    def check(desc, ok):
        print(("PASS " if ok else "FAIL ") + desc)
        if not ok:
            fails.append(desc)

    fact = "Once the changed project's checks pass, commit and push it, then post the commit shas on the mailbox issue."
    rec = "Every archived memory here says the same long thing about keeping one home for each fact in the brain."
    rec2 = "A second line that the same two archived memories share, so the pair is still one item to decide."
    heading = "## Max's edits (read first at every step; they win over everything below)"
    copied = "A second archived note filed in two folders with the very same file name both times."
    shared = "This generated paragraph is copied into every project file by a tool, on purpose, word for word."
    front = "---\nname: keeping one home for every fact said in the brain memory\ntype: feedback\n---\n"
    now_line = "What is true right now in the brain, and what happens next after this sleep."
    # A capital letter in every path on purpose: on Linux a case bug hid behind an all-lowercase /tmp (2026-11-06).
    with tempfile.TemporaryDirectory(prefix="Sleep_SelfTest_") as t:
        t = Path(t)
        home, root = t / "Home", t / "Root"
        brain = root / "brain"
        files = {
            home / ".claude" / "CLAUDE.md": f"# Global\n- {fact}\n- Never read `~/Private/seed.txt`.\n",
            root / "CLAUDE.md": f"# Root\n- {fact.replace('mailbox', 'mailbox')}\n- See `plans/gone.md` and `brain/sleep.py`.\n",
            root / "DECISIONS.md": "- D1 2026-10-01: a ruling that is old history, which names `plans/also-gone.md` on purpose.\n",
            home / ".claude" / "memory-archive" / "a" / "one.md": f"{front}{rec}\n\n{rec2}\n",
            home / ".claude" / "memory-archive" / "b" / "two.md": f"{front}{rec}\n\n{rec2}\n",
            home / ".claude" / "memory-archive" / "a" / "same.md": f"{copied}\n",
            home / ".claude" / "memory-archive" / "c" / "same.md": f"{copied}\n",
            root / "tv-a" / "CLAUDE.md": f"# A\n{heading}\n<!-- shared:begin (generated) -->\n{shared}\n<!-- shared:end -->\n",
            root / "tv-b" / "CLAUDE.md": f"# B\n{heading}\n<!-- shared:begin (generated) -->\n{shared}\n<!-- shared:end -->\n",
            root / "research notes" / "Free sources US" / "x.txt": "a folder with spaces in its name\n",
            root / "living_prompts" / "LP-001_a-long-name.md": "A living prompt that the index names by its id only.\n",
            root / "living_prompts" / "README.md": "| id | state |\n|---|---|\n| LP-001 | ACTIVE |\n",
            brain / "CONTEXT.md": f"{now_line}\n",
            brain / "my-biz" / "clients" / ".keep": "",
            brain / "my-biz" / "done" / ".keep": "",
            home / "Private" / "seed.txt": "SECRETWORDS do not read\n",
            home / "notes.md": "a file outside every pattern\n",
            brain / "CLAUDE.md": f"- `ideas/`: seeds\n- `pulse.ps1`\n- `CONTEXT.md`: {now_line.lower()}\n"
                                 "- `my-biz/`: a business, plus `clients/` and `done/`\n"
                                 "- Notes in `research notes/Free sources US/` and `README.md`\n",
            brain / "lonely.md": "Nobody names this file anywhere at all in the brain.\n",
            brain / "ideas" / "old-seed.md": "An old idea.\n",
            brain / "_me" / "global-CLAUDE.md": "an older copy\n",
            brain / "sleep.py": "# names nothing\n",
            root / "tv-x" / "MEMORY.md": "a memory file the sources miss\n",
            brain / "_sleep" / "sources.txt": "\n".join([
                "skip brain/_sleep/**", "skip brain/_me/global-CLAUDE.md", "L1 ~/.claude/CLAUDE.md", "L1 CLAUDE.md",
                "L1 */CLAUDE.md", "L2 DECISIONS.md history", "L2 brain/**/*.md", "L2 living_prompts/*.md",
                "L3 ~/.claude/memory-archive/**/*.md",
                "L2 ~/*.md", "L1 ~/Private/seed.txt", "L9 nonsense",
                "backup brain/_me/global-CLAUDE.md = ~/.claude/CLAUDE.md", ""]),
        }
        sessions = [("s1", ["zorblax plan one", "zorblax plan two"]), ("s2", ["the zorblax again"])]
        for s, prompts in sessions:
            lines = [json.dumps({"type": "user", "message": {"role": "user", "content": p}, "sessionId": s},
                                separators=(",", ":")) for p in prompts]
            lines.append(json.dumps({"type": "assistant", "timestamp": "2026-10-20T10:00:00Z", "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": "x", "name": "Read", "input": {"file_path": str(root / "DECISIONS.md")}}]}},
                separators=(",", ":")))
            files[home / ".claude" / "projects" / "p" / f"{s}.jsonl"] = "\n".join(lines) + "\n"
        for p, text in files.items():
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
        long_ago = time.time() - 40 * 86400
        os.utime(brain / "ideas" / "old-seed.md", (long_ago, long_ago))
        os.utime(root / "DECISIONS.md", (long_ago, long_ago))
        before = {p: p.read_bytes() for p in files}

        for libs, label in ((_load_libs(), "with the skills"), ({}, "exact-only fallback")):
            for p in (brain / "_sleep").glob("*.tsv"):
                p.unlink()
            ctx = Ctx(root, home, brain)
            r = run(ctx, replay_on=True, write=True, libs=libs)
            homes = r["sections"]["Pick one home"]
            check(f"{label}: the same fact in two live files is a pick-one-home item",
                  len(homes) == 1 and "CLAUDE.md" in homes[0][1] and "~/.claude/CLAUDE.md" in homes[0][1])
            text = " ".join(x for _, x in homes)
            check(f"{label}: a generated shared block, a heading and a map line are not pick-one-home items",
                  "tv-a" not in text and "CONTEXT.md" not in text)
            rec_items = r["sections"]["Recurs in the archive"]
            check(f"{label}: two archived files sharing two facts are one item; front matter is not a fact",
                  len(rec_items) == 1 and "2 blocks in common" in rec_items[0][1])
            check(f"{label}: one note filed under one name in two folders is counted, not listed",
                  r["twice"]["same_note"] == 1)
            dead = " ".join(x for _, x in r["sections"]["Dead pointers"])
            check(f"{label}: a missing path is a dead pointer; one in a history file is not",
                  "plans/gone.md" in dead and "also-gone" not in dead and "sleep.py" not in dead)
            check(f"{label}: a path with spaces and a folder named on the same line are found",
                  "sources" not in dead and "US" not in dead and "clients" not in dead and "done/" not in dead)
            check(f"{label}: a living prompt named by its id is not an orphan",
                  not any("LP-001" in x for _, x in r["sections"]["Orphans"]))
            check(f"{label}: a pointer under ~/Private is counted and never stat'd", r["private_ptrs"] == 1)
            check(f"{label}: patterns reaching ~/Private are refused, nonsense is reported",
                  len(r["refused"]) == 2 and any("L9" in p for p in r["problems"]))
            check(f"{label}: nothing under ~/Private was touched", not any(ctx.blocked(p) for p in ctx.touched))
            check(f"{label}: the review never quotes the private file", "SECRETWORDS" not in r["review"])
            check(f"{label}: orphan, ripe seed, drift and census are found",
                  any("lonely.md" in x for _, x in r["sections"]["Orphans"])
                  and len(r["sections"]["Ripe seeds"]) == 1 and len(r["sections"]["Backup drift"]) == 1
                  and any("tv-x/MEMORY.md" in x for _, x in r["sections"]["Not read by the sleep"]))
            check(f"{label}: replay finds the homeless concept and the rent",
                  any("zorblax" in x for _, x in r["sections"]["Concepts with no home"])
                  and r["rent"].get(root / "DECISIONS.md") == "RECEIPTED")
            first = homes[0][0] if homes else ""
            (brain / "_sleep" / "settled.tsv").write_text(f"{first}\t2026-10-27\tno\twhen either file changes\ttest\n", encoding="utf-8")
            r2 = run(Ctx(root, home, brain), write=True, libs=libs)
            check(f"{label}: a settled no is not asked again, and the root holds when nothing changed",
                  not r2["sections"]["Pick one home"] and r2["root"] == r["root"] and "same as last sleep" in r2["summary"][0])
            (brain / "_sleep" / "settled.tsv").unlink()
        check("no source file changed, and every write is inside brain/_sleep",
              all(p.read_bytes() == b for p, b in before.items())
              and all(p.parent == brain / "_sleep" for p in root.rglob("*") if p.is_file() and p not in before))
        for p in (brain / "_sleep").glob("REVIEW-*.md"):
            p.unlink()
        was = {p.name: p.read_bytes() for p in (brain / "_sleep").iterdir()}
        run(Ctx(root, home, brain), write=False, libs={})
        check("--print writes nothing", {p.name: p.read_bytes() for p in (brain / "_sleep").iterdir()} == was)
    print("SELFTEST " + ("PASS" if not fails else f"FAIL ({len(fails)})"))
    return 0 if not fails else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="The brain's sleep: drafts a REVIEW list; moves nothing.")
    ap.add_argument("--replay", action="store_true", help="also read the session transcripts (slow: about 1.6 GB)")
    ap.add_argument("--days", type=float, help="with --replay: only transcripts changed in the last N days")
    ap.add_argument("--print", action="store_true", help="print the review; write nothing")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(errors="replace")
    except AttributeError:
        pass
    if a.selftest:
        return selftest()
    brain = Path(__file__).resolve().parent
    ctx = Ctx(brain.parent, Path.home(), brain)
    t0 = time.time()
    r = run(ctx, replay_on=a.replay, days=a.days, write=not a.print)
    if a.print:
        print(r["review"])
    print("\n".join(r["summary"]))
    print(f"TOOK       {time.time() - t0:.1f} s")
    return 2 if not r["sources"] else 0


if __name__ == "__main__":
    sys.exit(main())
