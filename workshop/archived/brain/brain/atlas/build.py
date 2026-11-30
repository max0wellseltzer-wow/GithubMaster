"""Skill Atlas builder: reads the skill library and writes ~/.claude/skill-atlas-state/out/{data.json, skill-atlas.html}.

The library is C:\\Autotrade\\skill-library (since 2026-10-29 the skills are kept there, not installed); the few
installed ones in ~/.claude/skills are flagged and their copies compared with the library. $env:ATLAS_SKILLS,
$env:ATLAS_HOME and $env:ATLAS_STATE override the three folders (tests use them).

Flags: none = full build; --quick (reuse the newest graph cache); --if-stale (SAME when count and newest SKILL.md
mtime match state.json); --no-usage; --no-graph; --scan-only; --published. Ends with one summary line.
Exit 0, or 2 when the pre-publish scan finds something.
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
URL = "https://claude.ai/artifact/B2C2oE3xDL2Km69ZVL5NsK"
SKIP = {"synced", "skill-maestro-extras", "__pycache__"}
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SPLIT = re.compile(r"\bUse (?:this|it|when|whenever|before|after|on|at|for|to)\b", re.I)
TRIGGER = re.compile(r"\b(?:use (?:this|it|when|whenever|before|after)|when(?:ever)? )", re.I)
MAX_WORD = re.compile(r"\bMax(?:'s)?\b")
FILE_IGNORE = ("__pycache__", ".ruff_cache", ".pytest_cache")


def lib_root() -> Path:
    return Path(os.environ.get("ATLAS_SKILLS") or r"C:\Autotrade\skill-library")


def home_root() -> Path:
    return Path(os.environ.get("ATLAS_HOME") or Path.home() / ".claude" / "skills")


def state_root() -> Path:
    return Path(os.environ.get("ATLAS_STATE") or Path.home() / ".claude" / "skill-atlas-state")


def _mod(skill: str, module: str):
    """Import a library skill's module read-only (no bytecode); None when it is missing. The helpers always come
    from the real library, even when $env:ATLAS_SKILLS points a test at a fixture library."""
    # Off the machine it came from, the library is the archived copy beside this one (workshop/archived/brain).
    home = Path(r"C:\Autotrade\skill-library")
    d = Path(os.environ.get("ATLAS_TOOLS") or (home if home.is_dir() else Path(__file__).resolve().parents[2] / "skill-library")) / skill
    if not (d / f"{module}.py").is_file():
        return None
    if str(d) not in sys.path:
        sys.path.insert(0, str(d))
    try:
        return __import__(module)
    except Exception:  # noqa: BLE001 - a broken helper skill must not stop the build
        return None


# ---------- frontmatter ----------

def _unquote(v: str) -> str:
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] == '"':
        return re.sub(r'\\(["\\nt])', lambda m: {"n": "\n", "t": "\t"}.get(m.group(1), m.group(1)), v[1:-1])
    if len(v) >= 2 and v[0] == v[-1] == "'":
        return v[1:-1].replace("''", "'")
    return v


def _block(lines: list, style: str) -> str:
    body = [ln.strip() for ln in lines]
    while body and not body[-1]:
        body.pop()
    if style.startswith("|"):
        return "\n".join(body)
    out, para = [], []
    for ln in body:
        if ln:
            para.append(ln)
        else:
            out.append(" ".join(para))
            para = []
    out.append(" ".join(para))
    return "\n".join(x for x in out if x)


def parse_frontmatter(text: str) -> dict:
    """The --- block as a dict: key: value, quoted values, > | >- block scalars, plain multi-line values and one
    level of nested keys (metadata:). No yaml module on this PC."""
    text = text.lstrip("\ufeff")
    m = re.match(r"---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)", text, re.S)
    if not m:
        return {}
    lines = m.group(1).splitlines()
    out, i = {}, 0
    while i < len(lines):
        ln = lines[i]
        km = re.match(r"^([A-Za-z_][\w-]*):(?:\s(.*)|)$", ln)
        if not km:
            i += 1
            continue
        key, v = km.group(1), (km.group(2) or "").strip()
        j = i + 1
        cont = []
        while j < len(lines) and (not lines[j].strip() or lines[j][:1].isspace()):
            cont.append(lines[j])
            j += 1
        if v in (">", "|", ">-", "|-", ">+", "|+"):
            out[key] = _block(cont, v)
        elif v == "" and any(re.match(r"^\s+[\w-]+:(\s|$)", c) for c in cont):
            sub = {}
            for c in cont:
                sm = re.match(r"^\s+([\w-]+):\s*(.*)$", c)
                if sm:
                    sub[sm.group(1)] = _unquote(sm.group(2))
            out[key] = sub
        elif v[:1] in "\"'" and not (len(v) > 1 and v[-1] == v[0]) and cont:
            out[key] = _unquote(" ".join([v] + [c.strip() for c in cont]))
        else:
            out[key] = _unquote(" ".join([v] + [c.strip() for c in cont if c.strip()]))
        i = j
    return out


# ---------- skills on disk ----------

def list_skills(root: Path) -> tuple[list, list]:
    """(skill dirs, archived copies). An archived copy is a folder whose name is not a skill slug."""
    dirs, archived = [], []
    for d in sorted(root.iterdir()):
        if not d.is_dir() or d.name in SKIP or d.name.endswith("-workspace") or not (d / "SKILL.md").is_file():
            continue
        (dirs if SLUG.match(d.name) else archived).append(d)
    return dirs, archived


def _files(d: Path) -> list:
    return [p for p in d.rglob("*") if p.is_file() and not any(x in p.parts for x in FILE_IGNORE)
            and p.suffix != ".pyc"]


def newest_mtime(dirs: list) -> int:
    return int(max((int((d / "SKILL.md").stat().st_mtime) for d in dirs), default=0))


# ---------- git ----------

def git_dates(repo: Path) -> dict:
    """{name: [first add, last change]} from one git log over both skill homes (old and new layout)."""
    try:
        out = subprocess.run(["git", "-C", str(repo), "log", "--format=%x00%aI", "--name-status", "--",
                              ".claude/skills", "skill-library"], capture_output=True, timeout=300).stdout
    except (OSError, subprocess.SubprocessError):
        return {}
    return parse_git_log(out.decode("utf-8", "replace"))


def _skill_of(path: str):
    for pre in (".claude/skills/", "skill-library/"):
        if path.startswith(pre):
            return path[len(pre):].split("/", 1)[0]
    return None


def parse_git_log(text: str) -> dict:
    res = {}
    for rec in text.split("\0"):
        lines = [x for x in rec.splitlines() if x.strip()]
        if not lines:
            continue
        date = lines[0].strip()[:10]
        for ln in lines[1:]:
            parts = ln.split("\t")
            code, paths = parts[0], parts[1:]
            for p in paths:
                n = _skill_of(p)
                if not n:
                    continue
                r = res.setdefault(n, [None, None])
                if r[1] is None:
                    r[1] = date             # newest first: the first sighting is the last change
                if code.startswith("A") or (code.startswith(("R", "C")) and p == paths[-1]):
                    r[0] = date             # the oldest add wins because it is seen last
    return res


def git_tracked(repo: Path) -> set:
    try:
        out = subprocess.run(["git", "-C", str(repo), "ls-files", "--", "skill-library", ".claude/skills"],
                             capture_output=True, timeout=120).stdout.decode("utf-8", "replace")
    except (OSError, subprocess.SubprocessError):
        return set()
    return {n for n in (_skill_of(p) for p in out.splitlines()) if n}


# ---------- health and lint ----------

def health_installed(home: Path, lib: Path, names: list) -> dict:
    """Installed copies vs the library: SAME, EOL-ONLY, DRIFTED (with the newer side) or MISSING."""
    ss = _mod("skill-sync-audit", "skill_sync")
    if ss is None or not names:
        return {}
    out = {}
    for row in ss.audit([home, lib], names=names):
        side = ""
        if row["state"] == "DRIFTED":
            side = "installed" if Path(row["source"]) == home else "library"
        elif row["state"] == "MISSING":
            side = "installed" if str(home) in row["missing"] else "library"
        out[row["name"]] = {"s": row["state"], "side": side}
    return out


def lint(d: Path, fm: dict, raw_desc_line: str) -> list:
    out = []
    md = d / "SKILL.md"
    sh = _mod("skill-health", "skill_health")
    if sh is not None:
        out += sh._description_problems(md)
        fn = sh._frontmatter_name(md)
        if fn and fn != d.name:
            out.append(f"name '{fn}' is not the folder name")
    desc = fm.get("description", "")
    if not desc and "no description in frontmatter" not in out and "empty description" not in out:
        out.append("no description")
    if len(desc) > 1024:
        out.append(f"description is {len(desc)} chars (over 1024)")
    if desc and not TRIGGER.search(desc):
        out.append("no trigger phrase (Use this / when)")
    sc = _mod("skill-foundry", "scaffold")
    if sc is not None and raw_desc_line and raw_desc_line[:1] not in "\"'>|":
        for p in sc.validate_description(raw_desc_line):
            if ("ONE line" in p or "special character" in p) and p not in out:
                out.append(p)
    return out


def _raw_desc_line(text: str) -> str:
    m = re.search(r"^description:[ \t]*(.*)$", text[:6000], re.M)
    return m.group(1).strip() if m else ""


# ---------- classification ----------

def load_taxonomy() -> dict:
    return json.loads((HERE / "taxonomy.json").read_text(encoding="utf-8"))


def _rx(stems: str, substring: bool):
    words = stems.split()
    if not words:
        return None
    return re.compile(("" if substring else r"\b") + "(?:" + "|".join(re.escape(w) for w in words) + ")", re.I)


def compile_classes(tax: dict, index_family_of: dict) -> list:
    """[(family id, class dict + compiled rx)]."""
    out = []
    for fam in tax["families"]:
        sub = fam.get("match") == "substring"
        for c in fam["classes"]:
            listed = set(c.get("names", []))
            for f in c.get("from_index", []):
                listed |= {n for n, ff in index_family_of.items() if ff == f}
            out.append({"fam": fam["id"], "id": c["id"], "listed": listed, "tags": set(c.get("tags", [])),
                        "name_rx": _rx(c.get("name_kw", ""), sub), "kw_rx": _rx(c.get("kw", ""), sub)})
    return out


def classify(name: str, desc: str, tags: list, classes: list, science: bool) -> tuple[list, dict]:
    """Top class plus others scoring >= 0.5 x top and >= 1, up to 3; below 1 -> other / sci-other.
    Returns (class ids, {class id: matched words})."""
    words = name.replace("-", " ")
    clean = MAX_WORD.sub(" ", desc)
    what = SPLIT.split(clean, 1)[0]
    rest = clean[len(what):]
    scored = []
    for c in classes:
        if (c["fam"] == "science") != science:
            continue
        why = []
        s = 0.0
        if name in c["listed"]:
            s += 5
            why.append("listed")
        if c["name_rx"]:
            hits = c["name_rx"].findall(words)
            s += 3 * len(hits)
            why += [h.lower() for h in hits]
        if c["kw_rx"]:
            hw = c["kw_rx"].findall(what)
            s += min(3, len(hw))
            why += [h.lower() for h in hw[:3]]
            s += 0.3 * min(3, len(c["kw_rx"].findall(rest)))
        tg = sorted(set(tags) & c["tags"])
        s += len(tg)
        why += ["#" + t for t in tg]
        if s > 0:
            scored.append((round(s, 3), c["id"], sorted(set(why))))
    scored.sort(key=lambda x: (-x[0], x[1]))
    if not scored or scored[0][0] < 1:
        return (["sci-other" if science else "other"], {})
    top = scored[0][0]
    keep = [x for x in scored if x[0] >= 0.5 * top and x[0] >= 1][:3]
    return [x[1] for x in keep], {x[1]: x[2] for x in keep}


def apply_overrides(cls: list, name: str, ov: dict) -> list:
    fx = (ov.get("fixes") or ov).get(name) if isinstance(ov.get("fixes") or ov, dict) else None
    if not isinstance(fx, dict):
        return cls
    out = [c for c in cls if c not in set(fx.get("remove", []))]
    out += [c for c in fx.get("add", []) if c not in out]
    return out or cls


def index_families() -> tuple[dict, str]:
    bi = _mod("skills-index", "build_index")
    if bi is None:
        return {}, ""
    return dict(bi.FAMILY_OF), bi.POV_FAMILY


def uses_pov_core(d: Path) -> bool:
    return any("from pov_core import" in p.read_text(encoding="utf-8", errors="replace") for p in d.glob("*.py"))


# ---------- cards ----------

def _last_rows(p: Path) -> dict:
    out = {}
    if p.is_file():
        for line in p.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line)
                out[r["name"]] = r          # the last row per name wins (meaning.py does the same)
            except (ValueError, KeyError, TypeError):
                continue
    return out


def load_cards() -> dict:
    for base in (home_root() / "skill-maestro" / "cards", lib_root() / "skill-maestro" / "cards"):
        if base.is_dir():
            vocab = json.loads((base / "vocab.json").read_text(encoding="utf-8")).get("tags", []) \
                if (base / "vocab.json").is_file() else []
            return {"tested": _last_rows(base / "tested.jsonl"), "mech": _last_rows(base / "mechanisms.jsonl"),
                    "cards": _last_rows(base / "cards.jsonl"), "vocab": vocab}
    return {"tested": {}, "mech": {}, "cards": {}, "vocab": []}


def card_of(name: str, cards: dict) -> tuple[dict, list, list]:
    t, m, c = cards["tested"].get(name, {}), cards["mech"].get(name, {}), cards["cards"].get(name, {})
    k = {"does": t.get("does") or m.get("does") or "", "verdict": t.get("verdict") or "",
         "side_effects": t.get("side_effects") or "", "cost": c.get("cost") or "", "input": c.get("input") or {},
         "output": c.get("output") or "", "not_for": c.get("not_for") or "", "assumes": c.get("assumes") or []}
    k = {a: b for a, b in k.items() if b}
    return k, list(m.get("tags", [])), list(t.get("asks", []))[:8]


# ---------- graph ----------

def graph_sig(dirs: list) -> str:
    h = hashlib.sha256()
    for d in dirs:
        for p in sorted([d / "SKILL.md"] + [q for q in d.rglob("*.py") if "__pycache__" not in q.parts]):
            st = p.stat()
            h.update(f"{p.relative_to(d.parent).as_posix()}\0{st.st_size}\0{int(st.st_mtime)}\n".encode())
    return h.hexdigest()[:16]


def load_graph(lib: Path, dirs: list, cache: Path, mode: str) -> dict | None:
    """mode: full (recompute when the sig changed), quick (newest cache), none."""
    if mode == "none":
        return None
    caches = sorted(cache.glob("graph_*.json"), key=lambda p: p.stat().st_mtime)
    if mode == "quick":
        return json.loads(caches[-1].read_text(encoding="utf-8")) if caches else None
    sig = graph_sig(dirs)
    p = cache / f"graph_{sig}.json"
    if p.is_file():
        return json.loads(p.read_text(encoding="utf-8"))
    sg = _mod("skill-graph", "skill_graph")
    if sg is None:
        return None
    g = sg.build(lib)
    r = sg.roles(g)
    out = {"sig": sig, "at": time.strftime("%Y-%m-%d"),
           "adj": {n: sorted(v) for n, v in g["adj"].items()},
           "dangling": {n: sorted(v) for n, v in g["dangling"].items()},
           "rows": {x["skill"]: [x["roles"], x["degree"], x["cuts_off"]] for x in r["rows"]},
           "nodes": r["nodes"], "edges": r["edges"], "components": r["components"]}
    cache.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, sort_keys=True), encoding="utf-8")
    for old in caches:                       # keep the newest two
        if old != p and old not in caches[-1:]:
            old.unlink(missing_ok=True)
    return out


# ---------- router check ----------

def router_note(lib: Path) -> str:
    rr = _mod("skill-health", "route_rank")
    if rr is None:
        return "router check not available"
    f = Path(tempfile.gettempdir()) / f"route_rank_{rr.library_hash(lib)[:16]}_top5.json"
    return "router check cached" if f.is_file() else "router check not cached"


# ---------- scan ----------

SEED_STOP = set("""a an the and or of to in on for with is are be it this that my our your we you do does how what which
when where why can should would could from by as at into about than then them they there use using want need help get
make find one not no all any each every more most some such only own same so too very just also its has have had was
were will shall may might must new old file files line lines skill skills run runs test tests code max""".split())


def seed_like(text: str, run: int = 12) -> list:
    """Spans of >= run consecutive space-separated tokens that look like seed-phrase words."""
    out, cur, start = [], 0, 0
    toks = text.split()
    for i, t in enumerate(toks + [""]):
        if re.fullmatch(r"[a-z]{3,8}", t) and t not in SEED_STOP:
            if cur == 0:
                start = i
            cur += 1
        else:
            if cur >= run:
                out.append(" ".join(toks[start:start + cur]))
            cur = 0
    return out


PRIVATE = re.compile(r"Users[\\/]+Max[\\/]+Private", re.I)


def scan(name: str, text: str, ok: set) -> list:
    """[(code, line, masked hit)] minus the hits Max reviewed as harmless (sha256 of the raw hit in scan_ok)."""
    out = []
    st = _mod("staged-secret-scan", "staged_scan")
    if st is not None:
        for _, ln, code, masked in st.scan_text(name, text):
            out.append((code, ln, masked, None))
    else:
        out.append(("NO-SCANNER", 0, "staged_scan.py not found", None))
    for i, line in enumerate(text.splitlines(), 1):
        for s in seed_like(line):
            out.append(("SEED-LIKE", i, f"{s[:2]}***({len(s)} chars)", s))
        for m in PRIVATE.finditer(line):
            out.append(("PRIVATE-PATH", i, "Users/Max/Pri***", m.group(0)))
    return [(c, ln, mk) for c, ln, mk, raw in out
            if raw is None or hashlib.sha256(raw.encode()).hexdigest() not in ok]


# ---------- similarity, dups, suggestions ----------

SIM_STOP = {"max", "use", "skill", "when", "whenever", "asks", "says", "this", "it"}
PAIRS = re.compile(r"\b(?:Pairs? with|Companion to|Companions?:)\s+([^.;]+)", re.I)
NAME_TOKEN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)+|[a-z0-9]{3,}")


def pairs_of(desc: str, names: set) -> list:
    out = []
    for m in PAIRS.finditer(desc):
        out += [t for t in NAME_TOKEN.findall(m.group(1).lower()) if t in names and t not in out]
    return out


def meaning_vectors(lib: Path, names: list):
    """{name: unit vector} from skill-maestro's stored bge-small vectors, only where the stored text sha is current.
    Reads the store file directly: never syncs, prunes or embeds."""
    import numpy as np
    mm = _mod("skill-maestro", "meaning")
    if mm is None:
        return {}
    texts = mm.skill_texts(lib)
    out = {}
    for f in sorted(mm.STATE.glob(f"meaning_{mm.MODEL.replace('/', '_')}_*.npz"), key=lambda p: p.stat().st_mtime):
        with np.load(f, allow_pickle=False) as z:
            ns, vs, shas = [str(x) for x in z["names"]], np.array(z["vecs"]), [str(x) for x in z["shas"]]
        for n, v, s in zip(ns, vs, shas):
            if n in texts and n not in out and mm._sha(texts[n]) == s:
                out[n] = v / (np.linalg.norm(v) + 1e-9)
    want = set(names)
    return {n: v for n, v in out.items() if n in want}


def word_matrix(docs: list, tok):
    """TF-IDF rows (L2 unit) over find_skill tokens; df 2..0.25N, at most 8000 terms. Also returns the vocabulary."""
    import numpy as np
    toks = [[t for t in tok(d) if t not in SIM_STOP] for d in docs]
    n = len(docs)
    df = {}
    for ts in toks:
        for t in set(ts):
            df[t] = df.get(t, 0) + 1
    vocab = sorted((t for t, c in df.items() if 2 <= c <= 0.25 * n), key=lambda t: (-df[t], t))[:8000]
    ix = {t: i for i, t in enumerate(vocab)}
    X = np.zeros((n, len(vocab)), dtype=np.float32)
    for r, ts in enumerate(toks):
        for t in ts:
            if t in ix:
                X[r, ix[t]] += 1
    X *= np.log(n / np.array([df[t] for t in vocab], dtype=np.float32))[None, :] if vocab else 1
    X /= np.linalg.norm(X, axis=1, keepdims=True) + 1e-9
    return X, vocab, toks


def _rank(S, mask):
    """Each cell's percentile rank (0..1) among the masked cells. Ranks, not z-scores: the word cosines are
    heavy-tailed, so their z-scores outran the meaning ones and word-only pairs crowded the top."""
    import numpy as np
    v = np.sort(S[mask])
    if not v.size:
        return S * 0
    return (np.searchsorted(v, S, side="right") / v.size).astype(np.float32)


def similarity(skills: list, docs: list, vecs: dict, overlaps: dict, adj: dict, co: dict, pairs: dict, tok):
    """Fills each skill's r (related top-5 with reasons) and x (near-duplicates). Returns (dup pairs, notes)."""
    import numpy as np
    names = [s["n"] for s in skills]
    n = len(names)
    if n < 2:
        return [], []
    X, _, _ = word_matrix(docs, tok)
    W = X @ X.T
    off = ~np.eye(n, dtype=bool)
    have = np.array([nm in vecs for nm in names])
    B = _rank(W, off)
    if have.sum() >= 2:
        V = np.zeros((n, len(next(iter(vecs.values())))), dtype=np.float32)
        for i, nm in enumerate(names):
            if nm in vecs:
                V[i] = vecs[nm]
        M = V @ V.T
        both = np.outer(have, have)
        B = np.where(both, (_rank(M, off & both) + B) / 2, B)
    else:
        M = None
    np.fill_diagonal(B, -np.inf)
    pos = {nm: i for i, nm in enumerate(names)}
    # dups: measured threshold (99.99th percentile of the blend) and mutual top-3. The 99.9th gave 562 pairs,
    # mostly siblings that share a field, not copies.
    thr = float(np.percentile(B[off], 99.99))
    top3 = np.argsort(-B, axis=1)[:, :3]
    dups = []
    for i in range(n):
        for j in top3[i]:
            j = int(j)
            # without both meaning vectors the words alone must be close to a copy
            alone = M is None or not (have[i] and have[j])
            if i < j and B[i, j] >= thr and i in top3[j] and not (alone and W[i, j] < 0.6):
                m = float(M[i, j]) if not alone else 0.0
                dups.append([i, j, round(float(B[i, j]), 4), round(m, 3), round(float(W[i, j]), 3)])
    dups.sort(key=lambda d: (-d[2], -(d[3] + d[4])))     # ranks tie near 1; the raw cosines break ties
    for s in skills:
        s["x"] = []
    for i, j, sc, *_ in dups:
        skills[i]["x"].append([j, sc])
        skills[j]["x"].append([i, sc])
    # related: blend plus boosts, with reasons
    for i, s in enumerate(skills):
        nm = s["n"]
        boost = {}
        for o in overlaps.get(nm, []):
            if o in pos:
                boost.setdefault(pos[o], []).append("tested overlap")
        for o in adj.get(nm, []):
            if o in pos:
                boost.setdefault(pos[o], []).append("links")
        mine = co.get(nm, {})
        for o, k in mine.items():
            if o in pos and k >= 2:
                boost.setdefault(pos[o], []).append("used together")
        for o in pairs.get(nm, []):
            boost.setdefault(pos[o], []).append("pairs with")
        sc = B[i].copy()
        for j, why in boost.items():
            if j != i:
                sc[j] += 0.02 * len(why)     # on the rank scale: lifts a pair from about the 98th percentile
        best = [int(j) for j in np.argsort(-sc)[:5] if np.isfinite(sc[j])]
        rel = []
        for j in best:
            why = list(boost.get(j, []))
            if M is not None and have[i] and have[j] and M[i, j] >= 0.75:
                why.insert(0, "meaning")
            if W[i, j] >= 0.25:
                why.insert(0, "words")
            rel.append([j, why or ["close"]])
        s["r"] = rel
    notes = [f"dups: {len(dups)} pairs at blend >= {thr:.4f} (99.99th pct) and mutual top-3; "
             f"meaning vectors for {int(have.sum())} of {n}"]
    return dups, notes


def map_radius(skills: list, vecs: dict):
    """Fills a: the skill's place in its primary class's map cluster, 0 (nearest the class's meaning centroid) to 1
    (farthest), as a rank within the class. Skills without a vector go to the rim (1)."""
    import numpy as np
    by = {}
    for i, s in enumerate(skills):
        by.setdefault(s["c"][0], []).append(i)
    for idx in by.values():
        withv = [i for i in idx if skills[i]["n"] in vecs]
        for i in idx:
            skills[i]["a"] = 1.0
        if len(withv) < 2:
            continue
        V = np.array([vecs[skills[i]["n"]] for i in withv], dtype=np.float32)
        c = V.mean(axis=0)
        dist = 1 - V @ (c / (np.linalg.norm(c) + 1e-9))
        order = np.argsort(dist, kind="stable")
        for r, k in enumerate(order):
            skills[withv[int(k)]]["a"] = round(r / (len(withv) - 1), 3)


def suggestions(skills: list, docs: list, tok) -> list:
    """Proposed classes for Other: terms shared by >= 5 Other skills that are rare elsewhere; at most 6."""
    pool = [i for i, s in enumerate(skills) if s["c"][0] in ("other", "sci-other")]
    if len(pool) < 10:
        return []
    toks = {i: set(t for t in tok(docs[i]) if t not in SIM_STOP) for i in range(len(skills))}
    df_all = {}
    for ts in toks.values():
        for t in ts:
            df_all[t] = df_all.get(t, 0) + 1
    left, out = set(pool), []
    while left and len(out) < 6:
        cnt = {}
        for i in left:
            for t in toks[i]:
                cnt[t] = cnt.get(t, 0) + 1
        best = max(((c / df_all[t], c, t) for t, c in cnt.items() if c >= 5), default=None)
        if not best or best[0] < 0.5:
            break
        _, _, t = best
        mem = sorted(i for i in left if t in toks[i])
        sci = sum(skills[i]["s"] == "K-Dense" for i in mem) > len(mem) / 2
        out.append({"id": "sug-" + t, "label": t.capitalize(), "family": "science" if sci else "",
                    "kw": t, "members": mem})
        left -= set(mem)
    return out


# ---------- lineage ----------

LINE_PHRASES = [
    (re.compile(r"\b(budded|split|forked|derived|evolved|spun off|bred|born)\s+(?:out\s+)?from\s+`?([a-z0-9-]+)`?", re.I), None),
    (re.compile(r"\b(replaces|successor to|renamed from|merged from)\s+`?([a-z0-9-]+)`?", re.I), None),
    (re.compile(r"\b(cross) of\s+`?([a-z0-9-]+)`?\s+(?:and|x|×)\s+`?([a-z0-9-]+)`?", re.I), None),
]


def phrase_parents(text: str) -> list:
    """[(parent, how)] from lineage phrases in a description or body."""
    out = []
    for rx, _ in LINE_PHRASES:
        for m in rx.finditer(text):
            how = m.group(1).lower()
            for p in m.groups()[1:]:
                if p and (p.lower(), how) not in out:
                    out.append((p.lower(), how))
    return out


def archive_names() -> set:
    root = Path(os.environ.get("ATLAS_ARCHIVE") or Path.home() / ".claude" / "skills_archive")
    out = set()
    if root.is_dir():
        for batch in root.iterdir():
            if batch.is_dir():
                if (batch / "SKILL.md").is_file():
                    continue
                out |= {d.name for d in batch.iterdir() if d.is_dir() and SLUG.match(d.name)}
    return out


def lineage(skills: list, bodies: dict, live: set, lib: Path, brain_md: Path) -> list:
    """Fills l [[parent, how, chooser]] and y (chooser). Returns the extinct ancestors named as parents.
    LINEAGE.jsonl prompt text is never read into the data."""
    gone = archive_names() - live
    known = live | gone
    lin = {}
    p = lib / "lineage-ledger" / "LINEAGE.jsonl"
    if p.is_file():
        for line in p.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if isinstance(r, dict) and r.get("skill"):
                lin[r["skill"]] = {"parents": [x for x in r.get("parents", []) if isinstance(x, str)],
                                   "op": str(r.get("operator", "")), "by": str(r.get("chooser", ""))}
    md = {}
    if brain_md.is_file():
        for line in brain_md.read_text(encoding="utf-8").splitlines():
            ns = [x for x in re.findall(r"`([a-z0-9-]+)`", line) if x in known]
            if len(ns) >= 2 and ns[0] in live:
                md.setdefault(ns[0], []).extend(x for x in ns[1:] if x != ns[0])
    extinct = set()
    for s in skills:
        nm = s["n"]
        par = []
        r = lin.get(nm)
        if r:
            par += [[x, r["op"], r["by"]] for x in r["parents"] if x != nm]
            if r["by"]:
                s["y"] = r["by"]
        have = {x[0] for x in par}
        for x in md.get(nm, []):
            if x not in have:
                par.append([x, "brain lineage", ""])
                have.add(x)
        for x, how in phrase_parents(bodies.get(nm, "")):
            if x in known and x != nm and x not in have:
                par.append([x, how, ""])
                have.add(x)
        s["l"] = par
        extinct |= {x[0] for x in par if x[0] in gone}
    return sorted(extinct)


# ---------- assemble ----------

def build_data(lib: Path, home: Path, graph_mode: str, usage_mode: str = "none") -> tuple[dict, list]:
    dirs, archived = list_skills(lib)
    names = [d.name for d in dirs]
    pos = {n: i for i, n in enumerate(names)}
    repo = lib.parent
    tax = load_taxonomy()
    fam_of, pov = index_families()
    classes = compile_classes(tax, fam_of)
    ovp = HERE / "overrides.json"
    ov = json.loads(ovp.read_text(encoding="utf-8")) if ovp.is_file() else {}
    hide = set(ov.get("hide_desc", []))
    cards = load_cards()
    dates = git_dates(repo)
    tracked = git_tracked(repo)
    installed = sorted(n for n in names if (home / n / "SKILL.md").is_file())
    health = health_installed(home, lib, installed)
    graph = load_graph(lib, dirs, state_root() / "cache", graph_mode)
    skills, notes, docs, bodies, overlaps, pairs = [], [], [], {}, {}, {}
    live = set(names)
    for d in dirs:
        text = (d / "SKILL.md").read_text(encoding="utf-8", errors="replace")
        fm = parse_frontmatter(text)
        meta = fm.get("metadata") if isinstance(fm.get("metadata"), dict) else {}
        desc = fm.get("description", "") if isinstance(fm.get("description"), str) else ""
        science = meta.get("author") == "K-Dense"
        k, tags, asks = card_of(d.name, cards)
        cls, why = classify(d.name, desc, tags, classes, science)
        if not science and pov and (d.name == "pov-core" or (d.name not in fam_of and uses_pov_core(d))):
            cls = ["lenses"] + [c for c in cls if c not in ("lenses", "other")][:2]
            why.setdefault("lenses", ["pov-core"])
        cls = apply_overrides(cls, d.name, ov)
        lt = lint(d, fm, _raw_desc_line(text))
        if graph and graph["dangling"].get(d.name):
            lt.append("dangling refs: " + ", ".join(graph["dangling"][d.name][:5]))
        fs = _files(d)
        gd = dates.get(d.name, [None, None])
        h = dict(health.get(d.name, {"s": "LIBRARY", "side": ""}))
        h["git"] = int(d.name in tracked)
        h["lint"] = lt
        rec = {"n": d.name, "d": "" if d.name in hide else desc, "s": "K-Dense" if science else "home",
               "c": cls, "w": {c: why.get(c, []) for c in cls},
               "b": gd[0] or "", "m": time.strftime("%Y-%m-%d", time.localtime(max(p.stat().st_mtime for p in fs))),
               "gm": gd[1] or "", "z": (d / "SKILL.md").stat().st_size, "f": len(fs),
               "t": int(any(p.suffix == ".py" and "evals" not in p.parts and not p.name.startswith("test_")
                            for p in fs)),
               "h": h, "i": int(d.name in installed),
               "v": [fm.get("license", ""), str(meta.get("version", fm.get("version", ""))),
                     str(meta.get("last-reviewed", "")), str(meta.get("author", meta.get("skill-author", "")))],
               "k": k, "o": tags, "q": asks}
        docs.append(" ".join([d.name.replace("-", " ")] * 2 + [k.get("does", ""), desc]))
        bodies[d.name] = text
        overlaps[d.name] = [x for x in (cards["tested"].get(d.name, {}).get("overlaps") or []) if isinstance(x, str)]
        pairs[d.name] = [x for x in pairs_of(desc + " " + text[:4000], live) if x != d.name]
        rec["p"] = pairs[d.name]
        if graph and d.name in graph["rows"]:
            roles, deg, cut = graph["rows"][d.name]
            rec["g"] = [roles, deg, cut]
            rec["j"] = sorted(pos[m] for m in graph["adj"].get(d.name, []) if m in pos)
        skills.append(rec)
    use = None
    if usage_mode != "none":
        import usage as um
        use = um.summarize(um.update()) if usage_mode == "full" else um.load_summary()
    co = {}
    if use:
        for s in skills:
            s["u"] = use["use"].get(s["n"]) or [0, "", 0]
            co[s["n"]] = {o: k for o, k in use["co"].get(s["n"], {}).items() if o in live}
    fsk = _mod("skill-finder", "find_skill")
    tok = (lambda x: list(fsk._tokens(x))) if fsk else (lambda x: re.findall(r"[a-z0-9]{3,}", x.lower()))
    vecs = meaning_vectors(lib, names)
    dups, sn = similarity(skills, docs, vecs, overlaps, graph["adj"] if graph else {}, co, pairs, tok)
    map_radius(skills, vecs)
    notes += sn
    sugg = suggestions(skills, docs, tok)
    extinct = lineage(skills, bodies, live, lib, HERE.parent / "_lineage.md")
    counts = {}
    for s in skills:
        for c in s["c"]:
            counts[c] = counts.get(c, 0) + 1
    fams = [{"id": f["id"], "label": f["label"], "classes": [c["id"] for c in f["classes"]]} for f in tax["families"]]
    cl = [{"id": c["id"], "label": c["label"], "fam": f["id"], "n": counts.get(c["id"], 0)}
          for f in tax["families"] for c in f["classes"]]
    cl += [{"id": "other", "label": "Other", "fam": "", "n": counts.get("other", 0)},
           {"id": "sci-other", "label": "Science: other", "fam": "science", "n": counts.get("sci-other", 0)}]
    toks = json.loads((HERE / "tok_cases.json").read_text(encoding="utf-8"))
    syn = json.loads((HERE / "synonyms.json").read_text(encoding="utf-8"))
    data = {"url": URL, "families": fams, "classes": cl, "ops": cards["vocab"], "stop": toks["stop"],
            "synonyms": syn["groups"], "skills": skills, "archived": [a.name for a in archived],
            "graph_at": graph["at"] if graph else "", "notes": notes, "dups": dups, "suggestions": sugg,
            "extinct": extinct, "usage": {"since": use["oldest"], "at": use["at"][:10]} if use else {},
            "counts": {"skills": len(skills), "installed": len(installed),
                       "kdense": sum(s["s"] == "K-Dense" for s in skills),
                       "untracked": sum(not s["h"]["git"] for s in skills),
                       "lint": sum(bool(s["h"]["lint"]) for s in skills)}}
    data["skill_notes"] = load_notes({s["n"] for s in skills})
    data["build"] = hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()[:12]
    return data, dirs


def load_notes(names: set, path: Path | None = None) -> list:
    """Notes from notes.jsonl ({id, skill, text, by: max|session, at}; db_sync.py and cloud sessions append to it) for skills that
    exist, oldest first. Bad lines are skipped; text is capped at 2000 characters."""
    p = path or HERE / "notes.jsonl"
    out = []
    if not p.is_file():
        return out
    for ln in p.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            n = json.loads(ln)
        except ValueError:
            continue
        if isinstance(n, dict) and n.get("skill") in names and str(n.get("text") or "").strip():
            out.append({"id": str(n.get("id") or "")[:80], "skill": n["skill"], "text": str(n["text"])[:2000],
                        "by": "max" if n.get("by") == "max" else "session", "at": str(n.get("at") or "")[:25]})
    return sorted(out, key=lambda n: n["at"])


def class_table(data: dict) -> list:
    n = data["counts"]["skills"] or 1
    lines = []
    for c in data["classes"]:
        if not c["n"]:
            continue
        pct = 100 * c["n"] / n
        warn = (c["id"] in ("other", "sci-other") and pct > 8) or (c["id"] not in ("other", "sci-other") and pct > 12)
        lines.append(f"  {c['n']:4d} {pct:5.1f}%  {c['fam'] or '-':8s} {c['label']}{'  WARN' if warn else ''}")
    return lines


def inline(data: dict) -> str | None:
    tpl = HERE / "tpl.html"
    if not tpl.is_file():
        return None
    part = {k: (HERE / f).read_text(encoding="utf-8") if (HERE / f).is_file() else ""
            for k, f in (("__CSS__", "style.css"), ("__CORE__", "core.js"), ("__APP__", "app.js"))}
    html = tpl.read_text(encoding="utf-8")
    for k, v in part.items():
        html = html.replace(k, v)
    return html.replace("__DATA__", json.dumps(data, ensure_ascii=False, sort_keys=True).replace("</", "<\\/"))


def read_state() -> dict:
    p = state_root() / "state.json"
    try:
        return json.loads(p.read_text(encoding="ascii"))
    except (OSError, ValueError):
        return {}


def write_state(st: dict) -> None:
    p = state_root() / "state.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(st, sort_keys=True, ensure_ascii=True), encoding="ascii")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    for f in ("--quick", "--if-stale", "--no-usage", "--no-graph", "--scan-only", "--published"):
        ap.add_argument(f, action="store_true")
    a = ap.parse_args(argv)
    lib, home, state = lib_root(), home_root(), state_root()
    st = read_state()
    if a.published:
        st["published"] = st.get("built", "")
        write_state(st)
        print(f"PUBLISHED {st['published'] or '(nothing built)'}")
        return 0
    dirs, _ = list_skills(lib)
    count, newest = len(dirs), newest_mtime(dirs)
    if a.if_stale and st.get("count") == count and st.get("newest") == newest:
        print(f"SAME ({count} skills)")
        return 0
    t0 = time.time()
    data, _ = build_data(lib, home, "none" if a.no_graph else ("quick" if a.quick else "full"),
                         "none" if a.no_usage else ("cache" if a.quick else "full"))
    out = state / "out"
    out.mkdir(parents=True, exist_ok=True)
    ov = json.loads((HERE / "overrides.json").read_text(encoding="utf-8")) if (HERE / "overrides.json").is_file() else {}
    ok = set(ov.get("scan_ok", []))
    html = inline(data)
    body = html if html is not None else json.dumps(data, ensure_ascii=False, sort_keys=True)
    hits = scan("skill-atlas.html" if html is not None else "data.json", body, ok)
    c = data["counts"]
    other = sum(x["n"] for x in data["classes"] if x["id"] in ("other", "sci-other"))
    hs = {}
    for s in data["skills"]:
        hs[s["h"]["s"]] = hs.get(s["h"]["s"], 0) + 1
    if not a.scan_only:
        print(f"{c['skills']} skills ({c['kdense']} K-Dense), {c['installed']} installed, "
              f"{len(data['archived'])} archived copies skipped")
        print("health " + ", ".join(f"{k} {v}" for k, v in sorted(hs.items()))
              + f"; {c['untracked']} not in git; {c['lint']} with lint")
        for ln in class_table(data):
            print(ln)
        if data["graph_at"]:
            print(f"graph as of {data['graph_at']}")
        else:
            print("graph not built")
        print(router_note(lib))
        for note in data["notes"]:
            print(note)
        nm = [s["n"] for s in data["skills"]]
        for i, j, sc, m, w in data["dups"][:10]:
            print(f"  dup  meaning {m:.2f}  words {w:.2f}  {nm[i]}  ~  {nm[j]}")
        print(f"lineage: {sum(bool(s.get('l')) for s in data['skills'])} skills with parents, "
              f"{len(data['extinct'])} extinct ancestors; suggestions {len(data['suggestions'])}: "
              + ", ".join(f"{g['kw']}({len(g['members'])})" for g in data["suggestions"]))
        if data["usage"]:
            print(f"usage since {data['usage']['since']}: {sum(s['u'][0] > 0 for s in data['skills'])} skills used")
        (out / "data.json").write_text(json.dumps(data, ensure_ascii=False, sort_keys=True), encoding="utf-8")
        if html is not None:
            (out / "skill-atlas.html").write_text(html, encoding="utf-8")
        else:
            print("page not built (no tpl.html yet)")
        st.update({"url": URL, "count": count, "newest": newest, "built": data["build"],
                   "built_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "graph_at": data["graph_at"]})
        write_state(st)
    for code, ln, masked in hits:
        print(f"SCAN {code} line {ln}: {masked}")
    size = len(body.encode("utf-8"))
    verdict = "SCAN CLEAN" if not hits else f"SCAN FOUND {len(hits)}"
    print(f"{c['skills']} skills, other {100 * other / max(1, c['skills']):.1f}%, {verdict}, "
          f"{size / 1e6:.2f} MB, build {data['build']}, {time.time() - t0:.0f} s")
    return 2 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
