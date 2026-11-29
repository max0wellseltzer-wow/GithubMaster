"""SKILL Maestro: pick and use the best skills for a task, with receipts, without cutting corners.

Stages (Max's verbs): CONSIDER a wide pool -> WEIGH each on fit, usefulness, fascination and favour -> SELECT under
the no-corner-cutting rule -> UNDERSTAND (read receipts) -> CONSTITUTE an agenda -> USE, then RATE so the next
choice is better. It reuses the library instead of re-implementing it: skill-finder (TF-IDF search + core pins),
skills-index (families), skill-graph (neighbours, optional), max-lexicon (Max's own words), and keeps a registry so
new skills are never missed. Design notes and the evidence behind v2: references/brainstorm_2026-10-18.md.

    python maestro.py score "the task in plain words" [--top 6] [--pool] [--graph] [--json] [--project DIR]
                                                                [--quick] [--budget LINES]
    python maestro.py read <run_id> <skill> [<skill> ...]       # UNDERSTAND: record that each SKILL.md was read
    python maestro.py rate <run_id> <skill> useful|fascinating|favourite|unused|wrong
    python maestro.py rate <run_id> <skill|menu:A..E> --by max|claude inner=4 topic=5 curiosity=3 ... [why]
    python maestro.py metrics                                   # Max's metrics board, menus by idea, calibration
    python maestro.py close <run_id> "why"                      # a run never used for work: leaves the audit debt, counts for nothing
    python maestro.py plan <run_id> <skill> --on SUBJECT "what it should find"   # the pick's use-plan line (protocol step 4)
    python maestro.py baton <run_id>                            # where the run stands in the protocol, and the next move
    python maestro.py try <run_id> <skill> -- <its command on the real subject>   # FIT: run it on the task's subject
    python maestro.py fit <run_id> <skill> works|misfit "why"   # works needs a TRY; misfit is an antibody
    python maestro.py taste <run_id> <skill> --subject FILE -- <command with {subject}>   # null-contrast probe
    python maestro.py new                                       # NEW / CHANGED / REMOVED skills since the last look
    python maestro.py eval [--probes FILE] [--plain]            # selection quality on held-out Max prompts
    python maestro.py trend                                     # every past eval with the code hash it ran on
    python maestro.py selfcheck                                 # the reviewer skills as one skill-compose pipeline
    python maestro.py reflect                                   # useful, traps, wallflowers, duets: the Maestro looks back
    python maestro.py encore [RUN]                              # the next move of a run, phase by phase, until CLOSED
    python maestro.py --selftest

State (append-only ledger, registry, favourites, caches) lives in ~/.claude/skill-maestro-state, shared by every
copy of the skill (user library and project mirrors), or --state DIR. It never lives inside a skill folder.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
USER_LIB = Path.home() / ".claude" / "skills"
FINDER_FILES = ("find_skill.py", "core_pin.py")


def has_finder(root: Path) -> bool:
    return all((root / "skill-finder" / f).is_file() for f in FINDER_FILES)


if not has_finder(ROOT) and has_finder(USER_LIB):
    ROOT = USER_LIB    # a project mirror (C:\Autotrade\.claude\skills) has no skill-finder: use the user library's
STATE = Path.home() / ".claude" / "skill-maestro-state"
DIALS = HERE / "maestro_dials.md"
LOCKED = {"margin": "0.15", "book_ratings": "useful", "fascination_picks_max": "1", "rate_needs_read": "yes",
          "debt_shown": "yes", "ranking_label": "ORGANIZED", "bonuses_capped": "yes"}   # the spine maestro.py was tested with
BOOK_RATINGS = ("useful",)
FASC_PICKS_MAX = 1


class DialError(ValueError):
    pass


def load_dials(path: Path = DIALS) -> tuple[dict[str, str], str]:
    """Read the dial panel: rows `| Mnn | name | value | locked | meaning |`. Halts (DialError) when the rows do not
    number EXPECTED_DIALS or a LOCKED dial differs from the value maestro.py was tested with."""
    if not path.is_file():
        return {}, "no-panel"
    txt = path.read_text(encoding="utf-8")
    m = re.search(r"^EXPECTED_DIALS:\s*(\d+)", txt, re.M)
    rows = re.findall(r"^\| (M\d+) \| ([a-z_]+) \| ([^|]+?) \| (yes|no) \|", txt, re.M)
    if not m or int(m.group(1)) != len(rows):
        raise DialError(f"DIAL_COUNT: header says {m.group(1) if m else '?'}, panel has {len(rows)} rows")
    dials = {name: val.strip() for _, name, val, _ in rows}
    for _, name, val, locked in rows:
        if locked == "yes" and name in LOCKED and val.strip() != LOCKED[name]:
            raise DialError(f"LOCKED_DIAL_CHANGED: {name} = {val.strip()} (tested value {LOCKED[name]})")
    return dials, hashlib.sha256(txt.encode()).hexdigest()[:12]


def apply_dials(d: dict[str, str]) -> None:
    global MARGIN, POOL, W_USE, W_FASC, W_FAV, RRF_K, MEMORY_SIM, FAMILY_CAP
    num = lambda k, cur, f=float: f(d[k]) if k in d else cur  # noqa: E731
    MARGIN, POOL = num("margin", MARGIN), num("pool", POOL, int)
    W_USE, W_FASC, W_FAV = num("w_use", W_USE), num("w_fasc", W_FASC), num("w_fav", W_FAV)
    RRF_K, MEMORY_SIM, FAMILY_CAP = num("rrf_k", RRF_K, int), num("memory_sim", MEMORY_SIM), num("family_cap", FAMILY_CAP, int)
    for k in ("raw", "body", "network", "intents"):
        if f"weight_{k}" in d:
            WEIGHTS[k] = float(d[f"weight_{k}"])
MARGIN = 0.15          # a candidate may outrank one with better fit only if its fit is within this (fit is 0..1)
POOL = 40              # CONSIDER: candidates taken before weighing
W_USE, W_FASC, W_FAV = 0.25, 0.15, 0.15
RATINGS = ("useful", "fascinating", "favourite", "unused", "wrong")
# Max's metrics (2026-10-18), 0-5. INNER are Claude's experience of the work: only Claude can report them, so they
# are self-reports (S3) and never evidence. TOPIC are about the work and checkable: Max's TOPIC ratings feed memory.
METRICS_INNER = ("fascination", "enjoyment", "fun", "feelings", "love", "curiosity", "motivation", "creativity",
                 "abilities")
METRICS_TOPIC = ("generation", "research", "task", "relevant_research", "understanding")
METRIC_ALIAS = {"fascinating": "fascination", "enjoy": "enjoyment", "feeling": "feelings", "full_abilities": "abilities",
                "on_topic_generation": "generation", "gen": "generation", "on_topic_research": "research",
                "relevant_task_doing": "task", "task_doing": "task", "relresearch": "relevant_research",
                "understandings": "understanding", "conceptions": "understanding", "concepts": "understanding"}
MENU_IDEAS = (("A", "FIT", "the conductor's pick: best fit under the no-corner-cutting rule"),
              ("B", "CURIOSITY", "never chosen in any run; taxed: one extra check before trusting it"),
              ("C", "CREATIVE", "one skill per family not in A, builders first: the widest mix"),
              ("D", "RESEARCH", "two readers and a checker: understand the task, then try to break the answer"),
              ("E", "LOVED", "Max's best-rated skills (his topic metrics) that are in this pool"))
RRF_K = 60             # reciprocal rank fusion constant (Cormack et al. 2009)
PRF_TOP, PRF_WORDS = 5, 12   # pseudo-relevance feedback: words taken from the top hits' descriptions
MEMORY_SIM = 0.25      # word-Jaccard at which a past rated task counts as similar (immune memory, opening book)
NET_ALPHA, NET_SEEDS = 0.5, 8   # network reading: walk-on probability and how many top hits seed it
BM25_K1, BM25_B = 1.2, 0.75    # full-text reading (Robertson and Zaragoza 2009)
WEIGHTS = {"raw": 1.0, "lexicon": 0.0, "feedback": 0.0, "network": 0.5, "body": 1.0, "intents": 0.0}   # chosen on DEV (49 prompts), opened once on TEST: see SKILL.md
DIAL_SHA = "defaults"
FAMILY_CAP = 2         # diversity: a third skill of one family is replaced by a near-tie from another family
# Words that describe the asking, not the task: "use your full array of skills" pulls library-housekeeping skills
# (both GT175 test runs on 2026-10-18 needed them removed by hand).
META = {"use", "using", "your", "our", "full", "array", "skill", "skills", "consider", "considering", "please", "make",
        "sure", "best", "most", "fascinating", "inspiring", "enjoyable", "favorite", "favourite", "approach", "show",
        "tell", "let", "know", "which", "should", "would", "could", "every", "entire", "really", "actually", "just",
        "help", "want", "need", "way", "things", "thing", "stuff", "all", "any", "maestro", "optimal", "useful"}
CHECKER = re.compile(r"\b(test|tests|check|checks|audit|verify|verifies|lint|plant|falsif\w*|proof|prove|proves|"
                     r"refut\w*|replicat\w*|referee|mutation|red-team|adversar\w*)\b", re.I)
ROLES = {   # the work's own phases; a skill's role is read from its name and the first sentence of its description
    "UNDERSTAND": re.compile(r"\b(read|reads|map|lens|view|eye|explain|survey|index|find|finds|inventor\w*|presuppos\w*|"
                             r"assum\w*|context|catalog\w*|browse|trace|search)\b", re.I),
    "BUILD": re.compile(r"\b(build|builds|compose|composes|forge|scaffold|write|writes|generat\w*|create|creates|design|"
                        r"implement\w*|sketch|draft|breed|splice|add)\b", re.I),
    "VERIFY": CHECKER,
    "LAND": re.compile(r"\b(land|landing|pen|commit|merge|push|branch|handoff|hand-off|report|receipt|ledger|publish|"
                       r"mailbox|release|archive)\b", re.I),
}
PHASE_ORDER = ("UNDERSTAND", "BUILD", "VERIFY", "LAND")
KINDS = {   # what a skill takes as input / what a task works on (v7b; Max: does the skill work on the task at hand?)
    "LOG": re.compile(r"\b(append-only|ledger|log|logs|chain|jsonl|ordered record|decisions\.md|errata|timestamps?)\b", re.I),
    "SERIES": re.compile(r"\b(series|returns?|prices?|bars?|ohlc\w*|candles?|time-series|signal|signals|volatility)\b", re.I),
    "CODE": re.compile(r"\b(code|python|function|functions|module|modules|repo|git|commit|tests?|mutants?|bytecode)\b", re.I),
    "PLAN": re.compile(r"\b(plan|plans|card|cards|spec|roadmap|milestones?|phases?)\b", re.I),
    "TEXT": re.compile(r"\b(text|texts|note|notes|sentences?|prose|report|reports|document|draft|reply|claims?)\b", re.I),
    "GRAPH": re.compile(r"\b(graph|graphs|network|nodes|edges|dependency|dependencies)\b", re.I),
    "SKILLS": re.compile(r"\b(skill|skills|library|SKILL\.md)\b", re.I),
}


# Withheld (rule P1: a detector that fails its own test shows nothing). Bench E26, 2026-10-18: it missed the misfit
# it was built for (cross-cutting-check's description claims "numbered plans"; the misfit was its assumption that rows
# cite only ids above them, which the plan breaks on purpose) and flagged 5/100 labelled-good skills (Wilson 95%
# up to 0.112 > 0.10). Running the pick on the subject (try / fit) is what catches such a misfit.
KIND_FLAG_SHOWN = False


def kinds_of(text: str) -> set[str]:
    return {k for k, rx in KINDS.items() if rx.search(text)}


def kind_mismatch(skill_name: str, desc: str, task: str) -> str | None:
    """KIND_MISMATCH when the task names a subject kind and the skill's input kinds share none of it. TEXT counts
    as general (a text lens reads any written subject: a plan, a report, a note)."""
    tk = kinds_of(task) - {"SKILLS"}
    sk = kinds_of(skill_name.replace("-", " ") + " " + desc.split(". ")[0])
    if not tk or not sk:
        return None
    if "TEXT" in sk and tk & {"PLAN", "TEXT", "LOG"}:
        return None
    if sk & tk:
        return None
    return f"KIND_MISMATCH: it takes {'/'.join(sorted(sk))}, the task works on {'/'.join(sorted(tk))}"
SCOPE = re.compile(r"[^.;!?\n]*\b(?:do not|don't|dont|never|only|without|not yet|no more than|stop)\b[^.;!?\n]*", re.I)


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Library:
    """The skill library (or several: the user library plus a project's .claude/skills) seen through its own tools.
    The tools load from the first root; a skill present in two roots is taken from the first."""

    def __init__(self, root: Path, extra: tuple[Path, ...] = ()) -> None:
        self.root = Path(root)
        self.roots = [self.root] + [Path(e) for e in extra if Path(e).is_dir() and Path(e) != self.root]
        self.fs = _load(self.root / "skill-finder" / "find_skill.py", "find_skill")
        self.pin = _load(self.root / "skill-finder" / "core_pin.py", "core_pin")
        trig = self.root / "skill-finder" / "core_triggers.json"
        self.triggers = self.pin.load_triggers(trig) if trig.is_file() else {}
        seen: set[str] = set()
        self.skills = []
        for r in self.roots:
            for s in self.fs.load(r):
                if s["name"] not in seen:
                    seen.add(s["name"])
                    self.skills.append(s)
        self.desc = {s["name"]: s["desc"] for s in self.skills}
        idx = self.root / "skills-index" / "build_index.py"
        self.index = _load(idx, "build_index") if idx.is_file() else None
        self._body = None
        gl = self.root / "max-lexicon" / "glossary.json"
        self.glossary = json.loads(gl.read_text(encoding="utf-8")) if gl.is_file() else {}

    def search(self, task: str, top: int) -> list[dict]:
        return self.pin.pinned_search(self.fs, self.skills, task, self.triggers, top=top)

    def family(self, name: str) -> str:
        return self.index._family(name, self.desc.get(name, "")) if self.index else "?"

    def skill_md(self, name: str) -> Path:
        for r in self.roots:
            if (r / name / "SKILL.md").is_file():
                return r / name / "SKILL.md"
        return self.root / name / "SKILL.md"

    def snapshot(self) -> dict[str, str]:
        out: dict[str, str] = {}
        for r in self.roots:
            for d in sorted(q for q in r.iterdir() if q.is_dir() and (q / "SKILL.md").is_file()):
                out.setdefault(d.name, hashlib.sha256((d / "SKILL.md").read_bytes()).hexdigest()[:16])
        return out

    # --- CONSIDER: several readings of the task, fused -------------------------------------------------------------
    def variants(self, task: str) -> dict[str, str]:
        """The task read three ways and fused: as written; with Max's own terms expanded to their meaning
        (max-lexicon); with the top hits' description words added (pseudo-relevance feedback). Ablation on the probe
        sets (2026-10-18, workspace ablate.py, 12 subsets): this trio was the only one that kept held-out pool recall
        (40/58) while raising top-3 (14 -> 16/58) and training pool recall (18 -> 19/20). A fourth reading without the
        asking-words is kept apart (_plain): fused, it lowered held-out recall to 38-39/58."""
        words = re.findall(r"[A-Za-z0-9][A-Za-z0-9'-]*", task)
        plain = " ".join(w for w in words if w.lower() not in META) or task
        low = " " + task.lower() + " "
        lex = [e.get("meaning", "") for k, e in self.glossary.items()
               if any(f" {a.lower()} " in low for a in [k, *e.get("aliases", [])])]
        out = {"raw": task}
        if lex:
            out["lexicon"] = task + " " + " ".join(lex)
        top = self.search(task, PRF_TOP)
        fb: list[str] = []
        for r in top:
            fb += [w for w in self.fs._tokens(self.desc.get(r["name"], ""))[:PRF_WORDS] if w not in fb]
        if fb:
            out["feedback"] = task + " " + " ".join(fb)
        out["_plain"] = plain                      # not fused (it lowered held-out recall 40 -> 38); shown separately
        return out

    cache_dir: Path | None = None

    def _cache(self, kind: str):
        if self.cache_dir is None:
            return None, None
        key = hashlib.sha256(json.dumps(self.snapshot(), sort_keys=True).encode()).hexdigest()[:16]
        f = self.cache_dir / f"cache_{kind}_{key}.json"
        return f, (json.loads(f.read_text(encoding="utf-8")) if f.is_file() else None)

    def _save(self, f, data) -> None:
        if f is not None:
            for old in f.parent.glob(f.name.rsplit("_", 1)[0] + "_*.json"):
                old.unlink()                         # one cache per kind: the current library only
            f.write_text(json.dumps(data), encoding="utf-8")

    def graph(self) -> dict[str, set[str]]:
        """The library as a network: skills joined by their own "Pairs with" lines and imports (skill-graph)."""
        if not hasattr(self, "_adj"):
            f, cached = self._cache("graph")
            if cached is None:
                g = self.root / "skill-graph" / "skill_graph.py"
                built = _load(g, "skill_graph").build(self.root).get("adj", {}) if g.is_file() else {}
                cached = {k: sorted(v) for k, v in built.items()}
                self._save(f, cached)
            self._adj = {k: set(v) for k, v in cached.items()}
        return self._adj

    duets: dict[str, set[str]] = {}

    def network(self, seeds: list[tuple[str, float]], steps: int = 20) -> list[str]:
        """Personalized PageRank: activation starts on the top hits (weighted by score) and flows along the
        network, so a skill the leaders all pair with rises even when the task's words never name it."""
        adj = {k: set(v) for k, v in self.graph().items()}
        for a, bs in self.duets.items():                 # learned from use: rated useful together in one run
            if a in adj:
                adj[a] |= {b for b in bs if b in adj}
        tot = sum(s for _, s in seeds) or 1.0
        p0 = {n: s / tot for n, s in seeds}            # an unlinked seed keeps its mass (v6b, bench E07)
        if not p0:
            return []
        p = dict(p0)
        for _ in range(steps):
            nxt = {k: (1 - NET_ALPHA) * v for k, v in p0.items()}
            for n, v in p.items():
                nb = adj.get(n, ())
                if not nb:                               # no links: a self-loop, so the mass stays (not leaked)
                    nxt[n] = nxt.get(n, 0.0) + NET_ALPHA * v
                for m in nb:
                    nxt[m] = nxt.get(m, 0.0) + NET_ALPHA * v / len(nb)
            p = nxt
        return [n for n, _ in sorted(p.items(), key=lambda x: (-x[1], x[0]))]

    def body(self, task: str, top: int) -> list[str]:
        """BM25 over each skill's whole SKILL.md (the finder reads only name and description)."""
        import math
        if self._body is None:
            f, cached = self._cache("body")
            if cached is not None:
                self._body = (cached["tf"], cached["ln"], cached["df"], cached["avg"], cached["N"])
        if self._body is None:
            docs = {}
            for s in self.skills:
                md = self.skill_md(s["name"])
                txt = md.read_text(encoding="utf-8", errors="replace")[:20000] if md.is_file() else s["desc"]
                docs[s["name"]] = self.fs._tokens(s["name"] + " " + s["desc"] + " " + txt)
            df: dict[str, int] = {}
            for toks in docs.values():
                for w in set(toks):
                    df[w] = df.get(w, 0) + 1
            avg = sum(len(v) for v in docs.values()) / max(1, len(docs))
            tf = {n: {} for n in docs}
            for n, toks in docs.items():
                for w in toks:
                    tf[n][w] = tf[n].get(w, 0) + 1
            self._body = (tf, {n: len(v) for n, v in docs.items()}, df, avg, len(docs))
            self._save(f, {"tf": tf, "ln": self._body[1], "df": df, "avg": avg, "N": len(docs)})
        tf, ln, df, avg, N = self._body
        q = set(self.fs._tokens(task))
        sc = {}
        for n, d in tf.items():
            s = 0.0
            for w in q & d.keys():
                idf = math.log(1 + (N - df[w] + 0.5) / (df[w] + 0.5))
                f = d[w]
                s += idf * f * (BM25_K1 + 1) / (f + BM25_K1 * (1 - BM25_B + BM25_B * ln[n] / avg))
            if s > 0:
                sc[n] = s
        return [n for n, _ in sorted(sc.items(), key=lambda x: (-x[1], x[0]))[:top]]

    quick = False
    _intents = None

    def examples(self) -> dict[str, str]:
        """One synthetic user query per skill (the first kept one), shown in the pool so the judge sees what each
        skill is FOR in a user's words. Not a ranking signal: as a fused reading it lowered DEV top-1 (19 -> 14)."""
        f = HERE / "intents" / "intents.json"
        if not f.is_file():
            return {}
        return {n: qs[0] for n, qs in json.loads(f.read_text(encoding="utf-8")).items() if qs}

    def intents(self, task: str, top: int) -> list[str]:
        """BM25 over each skill's synthetic queries (intents/intents.json beside the tool). A query matches when its
        words meet the task's; a skill scores by its best-matching queries."""
        import math
        if self._intents is None:
            f = HERE / "intents" / "intents.json"
            data = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
            docs = {n: self.fs._tokens(" ".join(qs)) for n, qs in data.items() if n in self.desc}
            df: dict[str, int] = {}
            for toks in docs.values():
                for w in set(toks):
                    df[w] = df.get(w, 0) + 1
            avg = sum(len(v) for v in docs.values()) / max(1, len(docs))
            tf = {n: {} for n in docs}
            for n, toks in docs.items():
                for w in toks:
                    tf[n][w] = tf[n].get(w, 0) + 1
            self._intents = (tf, {n: len(v) for n, v in docs.items()}, df, avg, len(docs))
        tf, ln, df, avg, N = self._intents
        if not N:
            return []
        q = set(self.fs._tokens(task))
        sc = {}
        for n, d in tf.items():
            s = 0.0
            for w in q & d.keys():
                idf = math.log(1 + (N - df[w] + 0.5) / (df[w] + 0.5))
                f_ = d[w]
                s += idf * f_ * (BM25_K1 + 1) / (f_ + BM25_K1 * (1 - BM25_B + BM25_B * ln[n] / avg))
            if s > 0:
                sc[n] = s
        return [n for n, _ in sorted(sc.items(), key=lambda x: (-x[1], x[0]))[:top]]

    def fused(self, task: str, depth: int = 120) -> list[dict]:
        if self.quick:                               # the finder's own ranking (steelman s2: no worse at @1, 6x faster)
            return self.search(task, depth)
        """Reciprocal rank fusion of every variant's ranking; fit is the fused score scaled to the best."""
        scores: dict[str, float] = {}
        rows: dict[str, dict] = {}
        byname = {s["name"]: s for s in self.skills}

        def add(vname: str, names: list[str]) -> None:
            w = WEIGHTS.get(vname, 1.0)
            if not w:
                return
            for rank, n in enumerate(names, 1):
                if n not in byname:
                    continue
                scores[n] = scores.get(n, 0.0) + w / (RRF_K + rank)
                rows.setdefault(n, {"name": n, "score": 0.0, "tool": byname[n]["tool"],
                                    "when": byname[n]["desc"].split(". ")[0][:160], "via_q": []})["via_q"].append(vname)

        for vname, q in self.variants(task).items():
            if vname.startswith("_"):
                continue
            hits = self.search(q, depth)
            add(vname, [r["name"] for r in hits])
            for r in hits:
                if r.get("pin") and r["name"] in rows:
                    rows[r["name"]]["pin"] = r["pin"]
        if WEIGHTS.get("body"):
            add("body", self.body(task, depth))
        if WEIGHTS.get("intents"):
            add("intents", self.intents(task, depth))
        if WEIGHTS.get("network") and scores:
            seeds = sorted(scores.items(), key=lambda x: (-x[1], x[0]))[:NET_SEEDS]
            add("network", self.network(seeds)[:depth])
        ranked = sorted(rows.values(), key=lambda r: (-scores[r["name"]], r["name"]))
        for r in ranked:
            r["score"] = round(scores[r["name"]] * 1000, 4)
        return ranked


class State:
    """Append-only ledger, the registry snapshot, Max's favourites."""

    def __init__(self, d: Path) -> None:
        self.d = Path(d)
        self.d.mkdir(parents=True, exist_ok=True)
        self.ledger = self.d / "ledger.jsonl"
        self.registry = self.d / "registry.json"
        self.fav = self.d / "favourites.json"

    def append(self, row: dict) -> None:
        with self.ledger.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, sort_keys=True) + "\n")

    def rows(self) -> list[dict]:
        if not self.ledger.is_file():
            return []
        return [json.loads(x) for x in self.ledger.read_text(encoding="utf-8").splitlines() if x.strip()]

    def favourites(self) -> set[str]:
        return set(json.loads(self.fav.read_text(encoding="utf-8"))) if self.fav.is_file() else set()

    def stats(self, questions: list[str] | tuple = ()) -> dict[str, dict[str, int]]:
        """Each skill's record. With `questions`, verdicts count only from runs that asked one of them (v8f: a rating
        on a planning task no longer moves a forecasting task); the 'chosen' novelty count stays global."""
        s: dict[str, dict[str, int]] = {}
        allrows = self.rows()
        keep = None
        if questions:
            keep = {r["run"] for r in allrows if r.get("kind") == "SCORE" and set(r.get("questions") or ()) & set(questions)}
        for r in allrows:
            if keep is not None and r.get("kind") != "SCORE" and r.get("run") not in keep:
                continue
            if r.get("kind") == "SCORE":
                for n in r.get("chosen", []):
                    s.setdefault(n, {}).setdefault("chosen", 0)
                    s[n]["chosen"] += 1
            elif r.get("kind") == "RATE":
                s.setdefault(r["skill"], {}).setdefault(r["rating"], 0)
                s[r["skill"]][r["rating"]] += 1
        rows = [r for r in allrows if keep is None or r.get("kind") == "SCORE" or r.get("run") in keep]
        for r in rows:                               # a pick that did not work on its task's subject (v7 FIT gate)
            if r.get("kind") == "FIT" and r.get("verdict") == "misfit":
                s.setdefault(r["skill"], {}).setdefault("wrong", 0)
                s[r["skill"]]["wrong"] += 1
        menus_of = {r["run"]: r.get("menus", {}) for r in rows if r.get("kind") == "SCORE"}
        for r in latest_metrics(rows):               # Max's topic metrics join the record (v6c, bench E13)
            tm = group_mean(r["scores"], METRICS_TOPIC)
            if r["by"] != "max" or tm is None:
                continue
            tg = r["target"]
            if tg.startswith("menu:"):
                pairs = [(m, "useful") for m in menus_of.get(r["run"], {}).get(tg[5:], [])] if tm >= 4 else []
            else:
                lab = "useful" if tm >= 4 else "wrong" if tm <= 1 else "unused" if tm < 3 else None
                pairs = [(tg, lab)] if lab else []
            for name, lab in pairs:
                s.setdefault(name, {}).setdefault(lab, 0)
                s[name][lab] += 1
        return s

    def memory(self) -> list[tuple[set[str], str, str]]:
        """(task words, skill, rating) for every rating whose run stored its task words."""
        rows = self.rows()
        words = {r["run"]: set(r["words"]) for r in rows if r.get("kind") == "SCORE" and r.get("words")}
        out = [(words[r["run"]], r["skill"], r["rating"]) for r in rows if r.get("kind") == "RATE" and r.get("run") in words]
        out += [(words[r["run"]], r["skill"], "wrong") for r in rows
                if r.get("kind") == "FIT" and r.get("verdict") == "misfit" and r.get("run") in words]
        menus_of = {r["run"]: r.get("menus", {}) for r in rows if r.get("kind") == "SCORE"}
        for r in latest_metrics(rows):              # Max's topic metrics only: Claude cannot grade its own homework
            tm = group_mean(r["scores"], METRICS_TOPIC)
            if r["by"] != "max" or tm is None or r["run"] not in words:
                continue
            tg = r["target"]
            if tg.startswith("menu:"):              # a good menu vouches for its members; a bad one blames none
                out += [(words[r["run"]], m, "useful") for m in menus_of.get(r["run"], {}).get(tg[5:], []) if tm >= 4]
            elif tm >= 4 or tm <= 1:
                out.append((words[r["run"]], tg, "useful" if tm >= 4 else "wrong"))
        return out


def parse_metrics(tokens: list[str]) -> tuple[dict[str, float], list[str]]:
    """`key=value` words (0-5) -> scores; `inner=`/`topic=`/`all=` fill a group, a named metric overrides its group.
    Other words are the reason. Unknown keys and values outside 0-5 raise ValueError (nothing is guessed)."""
    group: dict[str, float] = {}
    named: dict[str, float] = {}
    why: list[str] = []
    for tok in tokens:
        if "=" not in tok:
            why.append(tok)
            continue
        k, v = tok.split("=", 1)
        k = METRIC_ALIAS.get(k.lower().replace("-", "_"), k.lower().replace("-", "_"))
        try:
            x = float(v)
        except ValueError:
            raise ValueError(f"METRIC_VALUE {tok}: a number 0-5") from None
        if not 0 <= x <= 5:
            raise ValueError(f"METRIC_RANGE {tok}: 0-5")
        if k in ("inner", "all"):
            group.update({m: x for m in METRICS_INNER})
        if k in ("topic", "all"):
            group.update({m: x for m in METRICS_TOPIC})
        if k in METRICS_INNER or k in METRICS_TOPIC:
            named[k] = x
        elif k not in ("inner", "topic", "all"):
            raise ValueError(f"METRIC_UNKNOWN {k}: one of {', '.join(METRICS_INNER + METRICS_TOPIC)}, inner, topic, all")
    if not group and not named:
        raise ValueError("METRIC_NONE: give at least one key=value")
    return {**group, **named}, why


def group_mean(scores: dict[str, float], names: tuple[str, ...]) -> float | None:
    xs = [scores[m] for m in names if m in scores]
    return round(sum(xs) / len(xs), 2) if xs else None


def latest_metrics(rows: list[dict]) -> list[dict]:
    """One METRIC row per (run, target, by): the latest (a re-rating replaces, the ledger keeps both)."""
    last: dict[tuple, dict] = {}
    for r in rows:
        if r.get("kind") == "METRIC":
            last[(r["run"], r["target"], r["by"])] = r
    return list(last.values())


def rated_pairs(rows: list[dict]) -> set[tuple[str, str]]:
    """(run, skill) pairs that carry a rating: RATE rows, METRIC rows on a skill, METRIC rows on a menu (its skills)."""
    menus = {r["run"]: r.get("menus", {}) for r in rows if r.get("kind") == "SCORE"}
    out = {(r.get("run"), r.get("skill")) for r in rows if r.get("kind") == "RATE"}
    for r in rows:
        if r.get("kind") == "METRIC":
            tg = r["target"]
            members = menus.get(r["run"], {}).get(tg[5:], []) if tg.startswith("menu:") else [tg]
            out |= {(r["run"], m) for m in members}
    return out


def menus(weighed: list[dict], chosen: list[dict], rows: list[dict], desc: dict, family, k: int = 3) -> dict[str, list[str]]:
    """Several answers from one pool, one idea each, no skill in two menus (so Max compares ideas, not repeats)."""
    taken: set[str] = set()

    def take(names: list[str]) -> list[str]:
        picked: list[str] = []
        for n in names:
            if n not in taken and n not in picked:
                picked.append(n)
            if len(picked) == k:
                break
        taken.update(picked)
        return picked

    by_fit = [w["name"] for w in sorted(weighed, key=lambda r: (-r["fit"], r["name"]))]
    out = {"A": take([c["name"] for c in chosen])}
    ever = {n for r in rows if r.get("kind") == "SCORE" for n in r.get("chosen", [])}
    on_sheet = {c["name"] for c in chosen}            # the sheet's own lower ranks are not wallflowers
    out["B"] = take([n for n in by_fit if n not in ever and n not in on_sheet])
    fam_a = {family(n) for n in out["A"]}
    seen: set[str] = set()
    mix: list[str] = []
    for n in [n for n in by_fit if "BUILD" in roles_of(n, desc.get(n, ""))] + by_fit:
        f = family(n)
        if n in taken or f in fam_a or f in seen:
            continue
        seen.add(f)
        mix.append(n)
    out["C"] = take(mix)
    readers = [n for n in by_fit if n not in taken and "UNDERSTAND" in roles_of(n, desc.get(n, ""))][:k - 1]
    checks = [n for n in by_fit if n not in taken and n not in readers and is_checker(n, desc.get(n, ""))][:1]
    out["D"] = take(readers + checks + by_fit)
    loved: dict[str, list[float]] = {}
    menus_of = {r["run"]: r.get("menus", {}) for r in rows if r.get("kind") == "SCORE"}
    for r in latest_metrics(rows):
        if r["by"] != "max":
            continue
        tm = group_mean(r["scores"], METRICS_TOPIC)
        if tm is None:
            continue
        tg = r["target"]
        for m in (menus_of.get(r["run"], {}).get(tg[5:], []) if tg.startswith("menu:") else [tg]):
            loved.setdefault(m, []).append(tm)
    best = sorted((n for n in by_fit if n in loved and sum(loved[n]) / len(loved[n]) >= 3),
                  key=lambda n: (-sum(loved[n]) / len(loved[n]), n))
    out["E"] = take(best)
    return out


def board(rows: list[dict]) -> list[str]:
    """Max's metrics board: each menu idea by Max and by Claude, the best skills by Max's topic ratings, and the
    calibration line (Claude's self-ratings against Max's on the same targets)."""
    M = latest_metrics(rows)
    if not M:
        return ["METRICS: none yet. After a run: `maestro.py rate RUN <skill|menu:A..E> --by max|claude inner=4 topic=5 ...`"]
    L = [f"METRICS over {len(M)} ratings (0-5). inner = {', '.join(METRICS_INNER)} (self-report when by Claude); "
         f"topic = {', '.join(METRICS_TOPIC)}"]
    L.append("menu idea       by Max: inner topic (n)    by Claude: inner topic (n)")
    for letter, name, _ in MENU_IDEAS:
        cells = []
        for who in ("max", "claude"):
            rs = [r for r in M if r["by"] == who and r["target"] == f"menu:{letter}"]
            im = [x for x in (group_mean(r["scores"], METRICS_INNER) for r in rs) if x is not None]
            tm = [x for x in (group_mean(r["scores"], METRICS_TOPIC) for r in rs) if x is not None]
            f = lambda xs: f"{sum(xs) / len(xs):.1f}" if xs else " -"  # noqa: E731
            cells.append(f"{f(im):>5} {f(tm):>5} ({len(rs)})")
        L.append(f"  {letter} {name:<11}  {cells[0]:<22}    {cells[1]}")
    sk: dict[str, list[float]] = {}
    for r in M:
        tm = group_mean(r["scores"], METRICS_TOPIC)
        if r["by"] == "max" and tm is not None and not r["target"].startswith("menu:"):
            sk.setdefault(r["target"], []).append(tm)
    if sk:
        L.append("skills Max rated on topic: " + ", ".join(f"{n} {sum(v) / len(v):.1f} (n{len(v)})" for n, v in
                                                          sorted(sk.items(), key=lambda x: -sum(x[1]) / len(x[1]))[:10]))
    L += calibration(M)
    return L


def calibration(M: list[dict]) -> list[str]:
    both: dict[tuple, dict] = {}
    for r in M:
        both.setdefault((r["run"], r["target"]), {})[r["by"]] = r["scores"]
    pairs = [v for v in both.values() if "max" in v and "claude" in v]
    if not pairs:
        return ["CALIBRATION: nothing rated by both Max and Claude yet; Claude's numbers are unchecked self-reports (S3)"]
    out = []
    for gname, names in (("inner", METRICS_INNER), ("topic", METRICS_TOPIC)):
        d = [group_mean(p["claude"], names) - group_mean(p["max"], names) for p in pairs
             if group_mean(p["claude"], names) is not None and group_mean(p["max"], names) is not None]
        if not d:
            continue
        mean = sum(d) / len(d)
        if len(d) >= 3 and mean > 1.0:
            out.append(f"SELF_INFLATION ({gname}): Claude rates {mean:+.1f} above Max over {len(d)} shared targets; "
                       "trust Max's numbers")
        else:
            out.append(f"CALIBRATION ({gname}): Claude minus Max {mean:+.1f} over {len(d)} shared target(s)"
                       + ("" if len(d) >= 3 else "; too few to judge"))
    return out


SAME_AT = 0.9     # (choice) output similarity at or above which a control "says the same"; bench E27 measures it


def controls(text: str, seed: int = 0) -> dict[str, str]:
    """HALF, SALAD and BLANKED versions of a subject (seeded, so a taste reruns identically)."""
    import random
    rng = random.Random(seed)
    lines = text.splitlines()
    keep = sorted(rng.sample(range(len(lines)), max(1, len(lines) // 2))) if lines else []
    half = "\n".join(lines[i] for i in keep)
    words = text.split()
    rng.shuffle(words)
    width = max(1, round(sum(len(x) for x in lines) / max(1, len(lines)) / 6))
    salad = "\n".join(" ".join(words[i:i + width]) for i in range(0, len(words), width))
    alpha = "abcdefghijklmnopqrstuvwxyz"
    blank = "\n".join(" ".join("".join(rng.choice(alpha) for _ in w) if w.isalpha() else w for w in ln.split(" "))
                       for ln in lines)
    return {"HALF": half, "SALAD": salad, "BLANKED": blank}


TASTE_CALIBRATED = False   # rule P1: shown as UNCALIBRATED until a taste version passes its pre-registered bench test


def taste_verdict(sims: dict[str, float], question: str | None = None) -> str:
    """v8b: CONSTANT = same on all three controls; SIZE_ONLY = same on SALAD and BLANKED only; for a FIND_GAPS skill
    HALF is no evidence (deleting text cannot fill a gap) and SATURATED means the same gaps on BLANKED."""
    same = {k for k, v in sims.items() if v >= SAME_AT}
    if {"HALF", "SALAD", "BLANKED"} <= same:
        return "CONSTANT"
    if {"SALAD", "BLANKED"} <= same:
        return "SIZE_ONLY"
    if question == "FIND_GAPS":
        if "BLANKED" in same:
            return "SATURATED"
    elif "HALF" in same:
        return "SATURATED"
    if "SALAD" in same:
        return "LEXICAL"
    if "BLANKED" in same:
        return "STRUCTURAL"
    return "READS_IT"


def echo_masked(out: str, source: str) -> str:
    """The tool's own words: every 4+ character token that also occurs in the subject variant is removed (v8b)."""
    seen = set(re.findall(r"[A-Za-z0-9_'-]{4,}", source))
    return re.sub(r"\s+", " ", re.sub(r"[A-Za-z0-9_'-]{4,}", lambda mt: "" if mt.group(0) in seen else mt.group(0), out))


def taste(cmd: list[str], subject: Path, work: Path, seed: int = 0, question: str | None = None) -> dict:
    """Run cmd (with {subject}) on the subject and its three controls; return outputs' similarities and a verdict."""
    import difflib
    import subprocess
    work.mkdir(parents=True, exist_ok=True)
    text = subject.read_text(encoding="utf-8", errors="replace")
    files = {"REAL": subject}
    for k, v in controls(text, seed).items():
        f = work / f"{k.lower()}{subject.suffix}"
        f.write_text(v, encoding="utf-8")
        files[k] = f
    outs, texts = {}, {"REAL": text}
    for k, f in files.items():
        texts.setdefault(k, f.read_text(encoding="utf-8", errors="replace"))
        argv = [a.replace("{subject}", str(f)) for a in cmd]
        argv = [sys.executable if argv[0] in ("python", "py") else argv[0], *argv[1:]]
        try:
            r = subprocess.run(argv, capture_output=True, text=True, timeout=600, encoding="utf-8", errors="replace",
                               env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})
            out = r.stdout + r.stderr
        except (OSError, subprocess.TimeoutExpired) as exc:
            out = f"{type(exc).__name__}: {exc}"
        outs[k] = out.replace(str(f), "<SUBJECT>").replace(f.name, "<SUBJECT>")
    own = {k: echo_masked(v, texts[k]) for k, v in outs.items()}
    sims = {k: round(difflib.SequenceMatcher(None, own["REAL"], own[k], autojunk=False).ratio(), 3)
            for k in ("HALF", "SALAD", "BLANKED")}
    return {"sims": sims, "verdict": taste_verdict(sims, question), "real_out": outs["REAL"][:600],
            "real_lines": len(outs["REAL"].splitlines()), "calibrated": TASTE_CALIBRATED}


CARDS_RANK = False   # set only after bench E29 shows card ranking is at least as good as the fused ranking


def load_cards(path: Path | None = None) -> dict[str, dict]:
    f = path or (HERE / "cards" / "cards.jsonl")
    if not f.is_file():
        return {}
    out = {}
    for ln in f.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            c = json.loads(ln)
            out[c["name"]] = c
    return out


def card_score(task: dict, card: dict | None) -> int:
    """2 per question the task and the skill share, 1 when the skill takes the subject's kind (PREREG Amendment 9)."""
    if not card:
        return -1
    s = 2 * len(set(task.get("questions", [])) & set(card.get("questions", [])))
    return s + (1 if task.get("kind") and task.get("kind") == card.get("input", {}).get("kind") else 0)


def card_rank(names: list[str], task: dict, cards: dict[str, dict]) -> list[str]:
    """Carded skills with score >= 2 first, by score then by their place in `names` (the fused order); then the
    remaining carded skills; uncarded skills last, in their fused order."""
    pos = {n: i for i, n in enumerate(names)}
    sc = {n: card_score(task, cards.get(n)) for n in names}
    return sorted(names, key=lambda n: (0 if sc[n] >= 2 else 1 if sc[n] >= 0 else 2, -sc[n], pos[n]))


def fit_of(rows: list[dict], run: str, skill: str) -> str | None:
    """The latest FIT verdict of a skill in a run: 'works', 'misfit' or None."""
    v = None
    for r in rows:
        if r.get("kind") == "FIT" and r.get("run") == run and r.get("skill") == skill:
            v = r["verdict"]
    return v


def diff_registry(old: dict[str, str], new: dict[str, str]) -> dict[str, list[str]]:
    return {"NEW": sorted(set(new) - set(old)), "REMOVED": sorted(set(old) - set(new)),
            "CHANGED": sorted(k for k in set(old) & set(new) if old[k] != new[k])}


def jaccard(a: set[str], b: set[str]) -> float:
    return len(a & b) / len(a | b) if a | b else 0.0


def recall(memory: list, words: set[str]) -> tuple[dict[str, float], dict[str, float]]:
    """Immune memory and opening book: for each skill, the strongest similarity of a past task where it was rated
    good (book) or wrong (antibody)."""
    book: dict[str, float] = {}
    anti: dict[str, float] = {}
    for w, skill, rating in memory:
        sim = jaccard(w, words)
        if sim < MEMORY_SIM:
            continue
        if rating == "wrong":
            anti[skill] = max(anti.get(skill, 0.0), sim)
        elif rating in BOOK_RATINGS:                     # fascination and favour are never evidence (excitement tax)
            book[skill] = max(book.get(skill, 0.0), sim)
    return book, anti


def weigh(cands: list[dict], stats: dict, favs: set[str]) -> list[dict]:
    """Fit is the fused score scaled to the best candidate. The other axes multiply fit, so nothing lifts a skill
    that does not fit; ease never earns points."""
    top = max((c["score"] for c in cands), default=0.0) or 1.0
    out = []
    for c in cands:
        st = stats.get(c["name"], {})
        good, bad = st.get("useful", 0) + st.get("favourite", 0), st.get("wrong", 0) + st.get("unused", 0)
        use = 0.5 * bool(c.get("tool")) + 0.5 * (good + 1) / (good + bad + 2)         # tool + Laplace-rated record
        fasc = 0.5 * min(1.0, st.get("fascinating", 0) / 2)   # rated fascination only (v8g: novelty drifted rank 1, E31)
        fav = 1.0 if (c["name"] in favs or st.get("favourite", 0) > 0) else 0.0
        fit = c["score"] / top
        out.append({**c, "fit": round(fit, 3), "use": round(use, 3), "fasc": round(fasc, 3), "fav": fav,
                    "total": round(fit * (1 + W_USE * use + W_FASC * fasc + W_FAV * fav), 4)})
    return sorted(out, key=lambda r: (-r["total"], r["name"]))


def select(weighed: list[dict], top: int, family=None) -> tuple[list[dict], list[dict]]:
    """The no-corner-cutting rule: a skill ranked above another by its bonuses keeps that place only when its fit is
    within MARGIN of the other's; otherwise the better-fitting skill goes first and the swap is recorded. Then
    diversity: a third skill from one family yields to a near-tie (fit within MARGIN) from a family not yet chosen.
    The rule holds for EVERY pair, not only neighbours: each place goes to the best total among the skills whose fit is
    within MARGIN of the best fit still unplaced. (v5 swapped neighbours only, so a chain of small steps could lift a
    skill above one that fit better by more than MARGIN: bench E09 found 8 such pools in 2000.)"""
    left = sorted(weighed, key=lambda r: (-r["total"], r["name"]))
    order: list[dict] = []
    notes: list[dict] = []
    while left:
        bar = max(r["fit"] for r in left) - MARGIN
        pick = next(r for r in left if r["fit"] >= bar - 1e-12)     # the best total among the eligible
        if left[0] is not pick and all(n["demoted"] != left[0]["name"] for n in notes):
            a = left[0]
            cheaper = (not a.get("tool")) and bool(pick.get("tool"))
            notes.append({"demoted": a["name"], "for": pick["name"], "fit_gap": round(pick["fit"] - a["fit"], 3),
                          "why": "EASIER_NOT_CALLED_FOR" if cheaper else "BONUS_NOT_CALLED_FOR"})
        left.remove(pick)
        order.append(pick)
    chosen: list[dict] = []
    rest = list(order)
    while rest and len(chosen) < top:
        c = rest.pop(0)
        if family:
            fam = family(c["name"])
            if sum(family(x["name"]) == fam for x in chosen) >= FAMILY_CAP:
                have = {family(x["name"]) for x in chosen}
                bar = max([c["fit"]] + [r["fit"] for r in rest]) - MARGIN
                alt = next((r for r in rest if c["fit"] - r["fit"] <= MARGIN and r["fit"] >= bar - 1e-12
                            and family(r["name"]) not in have), None)
                if alt is not None:
                    rest.remove(alt)
                    rest.insert(0, c)
                    notes.append({"demoted": c["name"], "for": alt["name"], "fit_gap": round(c["fit"] - alt["fit"], 3),
                                  "why": "DIVERSITY (third of one family; a near-tie from another family)"})
                    c = alt
        chosen.append(c)
    for r in chosen:
        better = [o for o in order if o["fit"] > r["fit"]]
        if better and r.get("tool") is False and any(o.get("tool") for o in better):
            r["kept_because"] = "EASIER_BUT_CALLED_FOR (fit within margin; record or favour higher)"
    return chosen, notes


def is_checker(name: str, desc: str) -> bool:
    return bool(CHECKER.search(name.replace("-", " ") + " " + desc[:200]))


def first_command(md: Path) -> str | None:
    """Mise en place: the first runnable line of the skill's own instructions (a fenced `python ...` line)."""
    if not md.is_file():
        return None
    inside = False
    for line in md.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.strip().startswith("```"):
            inside = not inside
            continue
        s = line.strip()
        if inside and re.match(r"(python|py|\.\\|bash|pwsh|node)\b", s) and "--selftest" not in s:
            return s[:140]
    return None


def roles_of(name: str, desc: str) -> list[str]:
    text = name.replace("-", " ") + " " + desc.split(". ")[0]
    return [r for r in PHASE_ORDER if ROLES[r].search(text)]


def agenda(chosen: list[dict], pool: list[dict], desc: dict) -> list[tuple[str, str, str]]:
    """The work in phases: for each phase the best chosen skill that serves it, else the best pooled one (marked)."""
    out = []
    used: set[str] = set()
    for ph in PHASE_ORDER:
        pick = next((c["name"] for c in chosen if ph in roles_of(c["name"], desc.get(c["name"], "")) and c["name"] not in used), None)
        src = "chosen"
        if pick is None:
            pick = next((c["name"] for c in pool if ph in roles_of(c["name"], desc.get(c["name"], "")) and c["name"] not in used), None)
            src = "from the pool"
        if pick:
            used.add(pick)
            out.append((ph, pick, src))
        else:
            out.append((ph, "-", "no skill in the pool serves this phase: do it by hand and say so"))
    return out


def context(task_words: set[str], tokens) -> list[str]:
    """The contextualizer: when the working folder holds a phased plan (plans/PLAN.md with §0 and
    plans/phase_check.py), say where the project stands and which cards the task touches, with their phases."""
    cwd = Path.cwd()
    plan, chk = cwd / "plans" / "PLAN.md", cwd / "plans" / "phase_check.py"
    if not plan.is_file():
        return []
    out = []
    if chk.is_file():
        try:
            pc = _load(chk, "phase_check")
            rows = pc.table(cwd)
            first_open = next((r for r in rows if r[1] == "OPEN"), None)      # the first phase WORK can move
            waiting = [r[0].split()[0] for r in rows if r[1] == "NEEDS_MAX"]
            out.append("project phases: " + "; ".join(f"{r[0].split()[0]} {r[1]}" for r in rows))
            if first_open:
                out.append(f"first phase work can move: {first_open[0]} ({first_open[2][:90]})")
            if waiting:
                out.append(f"phases waiting on Max: {', '.join(waiting)}")
        except Exception as exc:                     # noqa: BLE001 - context is a courtesy, never a blocker
            out.append(f"phase map unreadable ({type(exc).__name__})")
    text = plan.read_text(encoding="utf-8", errors="replace")
    phase_of: dict[str, str] = {}
    if "## 0. " in text and "## 1. " in text:
        s0 = text[text.index("## 0. "):text.index("## 1. ")]
        for line in s0.splitlines():
            mm = re.match(r"^\| (\d) [^|]+\| ([^|]*) \|", line)
            if mm and mm.group(1) != "6":
                span = mm.group(2)
                ids = set(re.findall(r"GT\d+", span))
                for a, b in re.findall(r"GT(\d+)-GT(\d+)", span):
                    ids |= {f"GT{i}" for i in range(int(a), int(b) + 1)}
                for c in ids:
                    phase_of[c] = mm.group(1)
    cards = []
    for mm in re.finditer(r"^### (GT\d+): ([^\n]+)", text, re.M):
        w = set(tokens(mm.group(2)))
        hit = len(w & task_words)
        if hit:
            cards.append((hit / (len(w) ** 0.5), mm.group(1), mm.group(2)[:70]))
    named = set(re.findall(r"GT\d+", " ".join(task_words).upper()))
    for c in named:
        mm = re.search(rf"^### {c}: ([^\n]+)", text, re.M)
        if mm:
            cards.append((99.0, c, mm.group(1)[:70]))
    best: dict[str, tuple] = {}
    for sc, c, title in cards:
        if c not in best or sc > best[c][0]:
            best[c] = (sc, c, title)
    for _, c, title in sorted(best.values(), reverse=True)[:3]:
        out.append(f"plan card {c} (phase {phase_of.get(c, '6')}): {title}")
    return out


def water_fill(need: dict[str, int], budget: int) -> dict[str, int]:
    """Share `budget` reading lines across skills the way osmosis evens a quantity out while conserving it: every
    skill gets an equal level, a skill that needs less than the level is read whole and gives the rest back, and
    the shares sum to min(budget, total need)."""
    left, out = budget, {}
    todo = sorted(need, key=lambda n: need[n])
    while todo:
        level = left // len(todo)
        n = todo[0]
        if need[n] <= level:
            out[n] = need[n]
            left -= need[n]
            todo.pop(0)
        else:
            for m in todo:
                out[m] = level
            left -= level * len(todo)
            for m in todo[:left]:
                out[m] += 1                          # hand out the remainder so the total is conserved exactly
            break
    return out


def learned_duets(rows: list[dict]) -> dict[str, set[str]]:
    """Two skills rated useful in the same run are a duet; duets join the network as edges."""
    by_run: dict[str, set[str]] = {}
    for r in rows:
        if r.get("kind") == "RATE" and r.get("rating") == "useful":
            by_run.setdefault(r["run"], set()).add(r["skill"])
    out: dict[str, set[str]] = {}
    for names in by_run.values():
        for a in names:
            out.setdefault(a, set()).update(names - {a})
    return out


def purpose(ctx: list[str]) -> str | None:
    """Motivation as focus: tie the task to the first phase work can move (OPEN; a phase waiting on Max cannot be
    moved by work), or say plainly that it does not advance it."""
    open_line = next((c for c in ctx if c.startswith("first phase work can move:")), None)
    if not open_line:
        return None
    phase = open_line.split(":", 1)[1].strip().split(" (")[0]
    num = phase.split()[0] if phase else "?"
    serving = [c for c in ctx if c.startswith("plan card ") and f"(phase {num})" in c]
    if serving:
        card = re.match(r"plan card (\S+)", serving[0])
        return (f"PURPOSE: this serves phase {phase} through {card.group(1) if card else serving[0][10:]}; that is the "
                "work that moves the project.")
    return (f"PURPOSE: the first phase work can move is {phase}; this task does not touch its cards. Say in one line "
            "why it is worth doing now, or turn to that phase.")


def reflect(rows: list[dict], top: int = 8) -> list[str]:
    """The Maestro looks back: proved useful, traps learned (wrong with reasons), wallflowers (pooled often, chosen
    never: the curiosity queue), duets."""
    from collections import Counter
    useful = Counter(r["skill"] for r in rows if r.get("kind") == "RATE" and r.get("rating") == "useful")
    wrong = [(r["skill"], r.get("why", "")) for r in rows if r.get("kind") == "RATE" and r.get("rating") == "wrong"]
    pooled = Counter(n for r in rows if r.get("kind") == "SCORE" for n in r.get("pool_names", []))
    chosen = {n for r in rows if r.get("kind") == "SCORE" for n in r.get("chosen", [])}
    wall = [(n, c) for n, c in pooled.most_common() if n not in chosen and c >= 2][:top]
    L = [f"REFLECT over {sum(1 for r in rows if r.get('kind') == 'SCORE')} runs, "
         f"{sum(1 for r in rows if r.get('kind') == 'RATE')} ratings, {sum(1 for r in rows if r.get('kind') == 'READ')} reads"]
    L.append("proved useful: " + (", ".join(f"{n} x{c}" for n, c in useful.most_common(top)) or "nothing rated useful yet"))
    L.append("traps learned (antibodies): " + ("; ".join(f"{n} ({w[:60]})" if w else n for n, w in wrong) or "none yet"))
    L.append("wallflowers (in the pool again and again, never chosen; try one): "
             + (", ".join(f"{n} x{c}" for n, c in wall) or "none yet (pools are recorded from v5 on)"))
    d = learned_duets(rows)
    pairs = sorted({tuple(sorted((a, b))) for a, bs in d.items() for b in bs})
    L.append("duets learned (rated useful together; now network edges): " + (", ".join(f"{a}+{b}" for a, b in pairs[:top]) or "none yet"))
    return L


def encore(rows: list[dict], run: str | None = None) -> list[str]:
    """The next move of a run: phases done (skill read and rated in the run), the next phase and its command, one
    wallflower as the curiosity pick, or CLOSED."""
    scores = [r for r in rows if r.get("kind") == "SCORE" and r.get("agenda")]
    if not scores:
        return ["ENCORE: no run with an agenda yet (runs record their agenda from v5 on)"]
    s = next((r for r in scores if r["run"] == run), None) if run else scores[-1]
    if s is None:
        return [f"ENCORE: run {run} not found"]
    read = {r["skill"] for r in rows if r.get("kind") == "READ" and r.get("run") == s["run"]}
    rated = {r["skill"]: r["rating"] for r in rows if r.get("kind") == "RATE" and r.get("run") == s["run"]}
    for run_, sk in rated_pairs(rows):
        if run_ == s["run"]:
            rated.setdefault(sk, "metrics")
    L = [f"ENCORE for run {s['run']}"]
    nxt = None
    for ph, name in s["agenda"]:
        if name == "-":
            L.append(f"  {ph:<10} -  (no skill served it; done by hand)")
        elif name in read and name in rated and fit_of(rows, s["run"], name):
            L.append(f"  {ph:<10} {name}: done ({rated[name]}, FIT {fit_of(rows, s['run'], name)})")
        else:
            state = ("no FIT verdict yet (`maestro.py try` it on the subject, then `fit`)" if name in read and name in rated
                     else "read, not yet rated" if name in read else "not yet read")
            L.append(f"  {ph:<10} {name}: {state}")
            nxt = nxt or (ph, name)
    if nxt is None:
        L.append("CLOSED: every phase was read and rated. Start the next task with `maestro.py score`.")
        return L
    cmd = (s.get("first_cmds") or {}).get(nxt[1])
    L.append(f"NEXT: {nxt[0]} with {nxt[1]}" + (f": run `{cmd}`" if cmd else ": open its SKILL.md") +
             f"; then `maestro.py read {s['run']} {nxt[1]}` and `maestro.py rate {s['run']} {nxt[1]} <rating>`")
    chosen_ever = {n for r in rows if r.get("kind") == "SCORE" for n in r.get("chosen", [])}
    on_agenda = {name for _, name in s["agenda"]}
    pick = thompson_pick(rows, s, exclude=on_agenda)
    if pick:
        L.append(f"CURIOSITY (one, taxed: one extra check before trusting it): {pick[0]} - Thompson draw {pick[1]:.2f} "
                 f"from its record on this run's questions ({pick[2]})")
    return L


def thompson_pick(rows: list[dict], s: dict, exclude: set = frozenset()) -> tuple[str, float, str] | None:
    """The curiosity pick: for each skill in the run's pool (not on its agenda), draw theta ~ Beta(good+1, bad+1) from
    its record on the run's questions (good = useful / FIT works / Max >= 4; bad = wrong, unused, misfit, Max <= 1) and
    take the highest draw. Untried skills draw from Beta(1, 1), known misfits from a low Beta: exploration with memory."""
    import random
    qs = tuple(s.get("questions") or ())
    rng = random.Random(s["run"])
    st = State.__new__(State)
    st.rows = lambda: rows                                   # reuse stats() over the given rows
    rec = State.stats(st, qs)
    works = {r["skill"] for r in rows if r.get("kind") == "FIT" and r.get("verdict") == "works"
             and (not qs or r.get("run") in {x["run"] for x in rows if x.get("kind") == "SCORE"
                                             and set(x.get("questions") or ()) & set(qs)})}
    best = None
    for n in s.get("pool_names", []):
        if n in exclude:
            continue
        r = rec.get(n, {})
        good = r.get("useful", 0) + r.get("favourite", 0) + (1 if n in works else 0)
        bad = r.get("wrong", 0) + r.get("unused", 0)
        theta = rng.betavariate(good + 1, bad + 1)
        if best is None or theta > best[1]:
            best = (n, theta, f"{good} good, {bad} bad" + (f" on {'/'.join(qs)}" if qs else " overall"))
    return best


def baton(rows: list[dict], run: str) -> list[str]:
    """The Conductor's Protocol as state: each step met or not, the two pause points, and the next move."""
    s = next((r for r in rows if r.get("kind") == "SCORE" and r.get("run") == run), None)
    if s is None:
        return [f"BATON: no run {run}"]
    mine = [r for r in rows if r.get("run") == run]
    plans = {r["skill"]: r for r in mine if r.get("kind") == "USE_PLAN"}
    picks = list(plans) or list(s.get("chosen", []))
    tried = {r["skill"] for r in mine if r.get("kind") == "TRY"}
    tasted = {r["skill"] for r in mine if r.get("kind") == "TRY" and r.get("taste")}
    read = {r["skill"] for r in mine if r.get("kind") == "READ"}
    fits = {}
    for r in mine:
        if r.get("kind") == "FIT":
            fits[r["skill"]] = r["verdict"]
    rated = {sk for (_, sk) in rated_pairs(mine)}
    subject = next((pl.get("on") for pl in plans.values() if pl.get("on")), None) or \
        next((r.get("subject") for r in mine if r.get("subject")), None)
    steps = [
        ("0 SUBJECT", bool(subject), f"named: {subject}" if subject else "name the exact subject (`plan ... --on FILE`)"),
        ("1 QUESTIONS", bool(s.get("questions")), "/".join(s.get("questions") or []) or "re-score with --questions"),
        ("2 CANDIDATES", bool(s.get("chosen")), f"{len(s.get('chosen', []))} on the sheet, menus {sorted(s.get('menus', {}))}"),
        ("3 TASTE", bool(tasted), f"{len(tasted)} tasted (optional; UNCALIBRATED)"),
        ("4 COMMIT", bool(plans) and 1 <= len(plans) <= 6,
         f"{len(plans)} picks with a use-plan line" if plans else "write a use-plan line per pick (`plan`)"),
        ("5 USE", bool(picks) and all(n in read and n in tried for n in picks),
         f"read {len(read & set(picks))}/{len(picks)}, run on the subject {len(tried & set(picks))}/{len(picks)}"),
        ("6 VERDICT", bool(picks) and all(n in fits for n in picks),
         f"{sum(n in fits for n in picks)}/{len(picks)} with works|misfit"),
        ("7 LEARN", bool(picks) and any(n in rated for n in picks), f"{len(rated & set(picks))}/{len(picks)} rated"),
    ]
    L = [f"BATON for run {run}" + (" (CLOSED)" if any(r.get("kind") == "CLOSE" for r in mine) else "")]
    for name, met, note in steps:
        L.append(f"  [{'x' if met else ' '}] {name:<13} {note}")
    p1 = bool(subject) and bool(plans) and all(n in tried for n in plans)
    p2 = bool(picks) and all(n in fits for n in picks)
    L.append(f"  PAUSE 1 (before using): {'clear' if p1 else 'NOT clear: subject named, a use-plan line and a run on the subject for every pick'}")
    L.append(f"  PAUSE 2 (before reporting): {'clear' if p2 else 'NOT clear: every pick needs works|misfit'}; then sweep the "
             "person's own words (open-steps-sweep) before saying done")
    nxt = next((name for name, met, _ in steps if not met and not name.startswith("3")), None)
    L.append(f"NEXT: {nxt}" if nxt else "NEXT: report, with each finding beside the pick and subject that produced it")
    return L


def task_parts(task: str) -> list[str]:
    """The task's sentences; a one-sentence task is cut into three word-thirds (E34's split)."""
    import math
    ps = [x.strip() for x in re.split(r"(?<=[.?!])\s+|\n+", task) if x.strip()]
    if len(ps) >= 2:
        return ps
    w = task.split()
    k = max(1, math.ceil(len(w) / 3))
    return [" ".join(w[i:i + k]) for i in range(0, len(w), k)]


def stability(lib, task: str, names: list[str], stats: dict, favs: set) -> dict[str, float]:
    """Share of leave-one-part-out variants whose top 6 still holds each name (STABLE at >= 0.75; E34)."""
    ps = task_parts(task)
    variants = [" ".join(ps[:i] + ps[i + 1:]) for i in range(min(4, len(ps)))] if len(ps) > 1 else []
    tops = []
    for v in variants:
        if v.strip():
            pool = lib.fused(v)[:POOL]
            tops.append({c["name"] for c in select(weigh(pool, stats, favs), 6, lib.family)[0]})
    return {n: (sum(n in tp for tp in tops) / len(tops) if tops else 1.0) for n in names}


def stay_inside(task: str) -> list[str]:
    return [m.group(0).strip()[:160] for m in SCOPE.finditer(task)][:4]


def score(lib: Library, st: State, task: str, top: int = 6, graph: bool = False, questions: tuple = ()) -> dict:
    snap = lib.snapshot()
    old = json.loads(st.registry.read_text(encoding="utf-8")) if st.registry.is_file() else {}
    news = diff_registry(old, snap) if old else {"NEW": [], "REMOVED": [], "CHANGED": []}
    ranked = lib.fused(task)
    allr = {r["name"]: r for r in ranked}
    var = lib.variants(task)
    words = set(lib.fs._tokens(var["_plain"]))
    book, anti = recall(st.memory(), words)
    pool = ranked[:POOL]
    names = {c["name"] for c in pool}
    for n in news["NEW"]:                                   # a new skill that matches at all is always considered
        if n in allr and n not in names:
            pool.append({**allr[n], "new": True})
            names.add(n)
    for n, sim in sorted(book.items(), key=lambda x: -x[1]):   # opening book: a similar past task's good picks
        if n not in names and n in lib.desc:
            base = allr.get(n, {"name": n, "score": 0.0, "tool": any(s["tool"] for s in lib.skills if s["name"] == n),
                                "when": lib.desc[n].split(". ")[0][:160]})
            pool.append({**base, "score": max(base["score"], min(r["score"] for r in pool) if pool else 0.0),
                         "via": f"opening book (similar past task, sim {sim:.2f})"})
            names.add(n)
    if graph and pool:
        g = _load(lib.root / "skill-graph" / "skill_graph.py", "skill_graph").build(lib.root)
        for c in list(pool[:3]):
            for nb in sorted(g.get("adj", {}).get(c["name"], ())):
                if nb not in names and nb in allr:
                    pool.append({**allr[nb], "via": f"graph neighbour of {c['name']}"})
                    names.add(nb)
    blocked = [c for c in pool if c["name"] in anti]       # immune memory: wrong on a similar task before
    pool = [c for c in pool if c["name"] not in anti]
    chosen, notes = select(weigh(pool, st.stats(questions), st.favourites()), top, lib.family)
    for c in blocked:
        notes.append({"demoted": c["name"], "for": "-", "fit_gap": 0,
                      "why": f"ANTIBODY (rated wrong on a similar task, sim {anti[c['name']]:.2f})"})
    if chosen and not any(is_checker(c["name"], lib.desc.get(c["name"], "")) for c in chosen):
        chk = next((c for c in weigh(pool, st.stats(questions), st.favourites())
                    if is_checker(c["name"], lib.desc.get(c["name"], "")) and c not in chosen), None)
        if chk is not None:
            chosen.append({**chk, "role_added": "verify"})
            notes.append({"demoted": "-", "for": chk["name"], "fit_gap": 0,
                          "why": "ROLE_ADDED: no chosen skill can make the work fail a check; this one can"})
    fit_order = sorted(pool, key=lambda r: (-r["score"], r["name"]))
    fit_top = {r["name"] for r in fit_order[:top]}
    weighed_all = {r["name"]: r for r in weigh(pool, st.stats(questions), st.favourites())}
    taxed = 0
    for i, c in enumerate(list(chosen)):
        w = weighed_all.get(c["name"], c)
        if c["name"] not in fit_top and not c.get("role_added") and (w.get("fasc", 0) or w.get("fav", 0)):
            if taxed < FASC_PICKS_MAX:
                c["taxed"] = "FASCINATION PICK: its place is owed to the fascination/favour bonus; run one extra check before using it"
                taxed += 1
            else:
                alt = next((r for r in fit_order if r["name"] not in {x["name"] for x in chosen}), None)
                if alt is not None:
                    notes.append({"demoted": c["name"], "for": alt["name"], "fit_gap": 0,
                                  "why": "EXCITEMENT_TAX (a second pick owed only to fascination/favour)"})
                    chosen[i] = {**weighed_all.get(alt["name"], alt)}
    reads = {(r["skill"], r.get("sha")) for r in st.rows() if r.get("kind") == "READ"}
    stab = stability(lib, task, [c["name"] for c in chosen], st.stats(questions), st.favourites()) if not lib.quick else {}
    for c in chosen:
        c["stability"] = stab.get(c["name"])
    cards = load_cards()
    for c in chosen:
        c["card"] = cards.get(c["name"])
        c["family"] = lib.family(c["name"])
        md = lib.skill_md(c["name"])
        c["skill_md"] = str(md)
        c["sha"] = hashlib.sha256(md.read_bytes()).hexdigest()[:16] if md.is_file() else None
        c["lines"] = len(md.read_text(encoding="utf-8", errors="replace").splitlines()) if md.is_file() else 0
        c["first_cmd"] = first_command(md)
        c["grade"] = "S1" if c["name"] in book else ("S2" if (c["name"], c["sha"]) in reads else "S3")
        c["kind_flag"] = kind_mismatch(c["name"], lib.desc.get(c["name"], ""), task) if KIND_FLAG_SHOWN else None
    plan_ctx = context(words | {w.upper() for w in re.findall(r"gt\d+", task.lower())}, lib.fs._tokens)
    phased = agenda(chosen, weigh(pool, st.stats(questions), st.favourites()), lib.desc)
    rated = rated_pairs(st.rows())
    offered = menus(weigh(pool, st.stats(questions), st.favourites()), chosen, st.rows(), lib.desc, lib.family)
    closed = {r["run"] for r in st.rows() if r.get("kind") == "CLOSE"}
    debt = [r["run"] for r in st.rows() if r.get("kind") == "SCORE" and r.get("chosen") and r["run"] not in closed
            and not any((r["run"], n) in rated for n in r["chosen"])]
    run_id = hashlib.sha256(f"{task}|{time.time()}".encode()).hexdigest()[:10]
    st.append({"kind": "SCORE", "dials": DIAL_SHA, "pool_names": [c["name"] for c in pool[:POOL]],
               "agenda": [[ph, name] for ph, name, _ in phased], "menus": offered, "questions": list(questions),
               "first_cmds": {c["name"]: c.get("first_cmd") for c in chosen}, "run": run_id, "t": int(time.time()), "task_sha": hashlib.sha256(task.encode()).hexdigest()[:16],
               "words": sorted(words), "chosen": [c["name"] for c in chosen], "notes": notes, "pool": len(pool)})
    st.registry.write_text(json.dumps(snap, indent=0, sort_keys=True), encoding="utf-8")
    ex = lib.examples()
    pool_lines = [f"{r['name']} [{'T' if r.get('tool') else 'D'}] {lib.desc.get(r['name'], '')[:110]}"
                  + (f"  | e.g. '{ex[r['name']][:90]}'" if r["name"] in ex else "") for r in pool]
    return {"run": run_id, "task": task, "pool": len(pool), "pool_lines": pool_lines, "chosen": chosen, "notes": notes,
            "library": news, "families": sorted({c["family"] for c in chosen}), "stay_inside": stay_inside(task),
            "readings": [k for k in [*var, "body", "intents", "network"] if not k.startswith("_") and WEIGHTS.get(k, 1.0) > 0
                         and (k in var or k in ("body", "intents", "network"))],
            "context": plan_ctx, "agenda": phased, "debt": debt, "purpose": purpose(plan_ctx), "menus": offered,
            "plain_adds": [r["name"] for r in lib.search(var["_plain"], 12) if r["name"] not in names][:6]}


def render(sheet: dict) -> str:
    L = [f"MAESTRO run {sheet['run']}: {sheet['pool']} considered (task read {len(sheet['readings'])} ways: "
         f"{', '.join(sheet['readings'])}), {len(sheet['chosen'])} chosen, families {', '.join(sheet['families'])}"]
    if sheet.get("debt"):
        L.insert(0, f"AUDIT DEBT: {len(sheet['debt'])} earlier run(s) chose skills that were never rated "
                    f"(latest {', '.join(sheet['debt'][-3:])}); rate them or say they went unused")
    L[-1] = L[-1] + "  [ranking ORGANIZED, not VERIFIED: S1 useful on a similar task, S2 read at this version, S3 unread]"
    for line in sheet.get("context", []):
        L.append("CONTEXT " + line)
    lib = sheet["library"]
    if any(lib.values()):
        L.append(f"library since last look: NEW {lib['NEW'][:8]} CHANGED {len(lib['CHANGED'])} REMOVED {lib['REMOVED'][:8]}")
    if sheet.get("purpose"):
        L.append(sheet["purpose"])
    if sheet.get("plain_adds"):
        L.append("PLAIN READING ADDS (the task without its asking-words finds these too; judge them with the pool): "
                 + ", ".join(sheet["plain_adds"]))
    if sheet.get("stay_inside"):
        L.append("STAY INSIDE (the task's own limits): " + " | ".join(sheet["stay_inside"]))
    L.append("rank skill                          total  fit   use   fasc  fav  [T/D] lines grade why")
    for i, c in enumerate(sheet["chosen"], 1):
        why = (c.get("role_added") and "VERIFY role, added") or (c.get("pin") and f"pinned by {c['pin']}") \
            or c.get("via") or ("NEW skill" if c.get("new") else c["when"][:56])
        L.append(f"{i:>4} {c['name']:<30} {c['total']:<6} {c['fit']:<5} {c['use']:<5} {c['fasc']:<5} {c['fav']:<4} "
                 f"[{'T' if c.get('tool') else 'D'}] {c.get('lines', 0):>4}  {c.get('grade', 'S3')}    {why}")
        if c.get("stability") is not None:
            L.append(f"       {'STABLE' if c['stability'] >= 0.75 else 'unstable'}: in {c['stability']:.0%} of the "
                     "leave-one-sentence-out readings (E34: stable picks were right 3x as often)")
        if c.get("taxed"):
            L.append(f"       {c['taxed']}")
        if c.get("kept_because"):
            L.append(f"       {c['kept_because']}")
        cd = c.get("card")
        if cd:
            L.append(f"       card: answers {'/'.join(cd['questions'])}; takes {cd['input']['kind']} "
                     f"({cd['input']['shape'][:70]}); assumes: {'; '.join(a[:70] for a in cd['assumes'])}")
            L.append(f"       not for: {cd['not_for'][:110]}")
    for n in sheet["notes"]:
        L.append(f"SELECT {n['why']}: {n['demoted']} -> {n['for']}" + (f" (fit gap {n['fit_gap']})" if n["fit_gap"] else ""))
    if sheet.get("show_pool"):
        L.append("POOL (judge these yourself; the ranking above is keyword evidence, not the verdict):")
        L += [f"  {x}" for x in sheet["pool_lines"]]
    if sheet.get("agenda"):
        L.append("AGENDA by phase: " + "  ->  ".join(f"{i}. {ph} {name}" + ("" if src == "chosen" else f" ({src})")
                                                     for i, (ph, name, src) in enumerate(sheet["agenda"], 1)))
    if sheet.get("menus"):
        L.append(f"MENUS (one idea each, no skill twice; rate any: `maestro.py rate {sheet['run']} menu:B --by max "
                 "topic=4 inner=5`):")
        for letter, name, idea in MENU_IDEAS:
            got = sheet["menus"].get(letter, [])
            L.append(f"  {letter} {name:<10} " + (", ".join(got) if got else "(empty)") + f"   [{idea}]")
    L.append(f"FIT CHECK (first, before trusting any pick): name the task's exact subject (file, section, data), then run "
             f"each pick ON IT: `maestro.py try {sheet['run']} <skill> -- <its command on the subject>`, and record "
             f"`maestro.py fit {sheet['run']} <skill> works|misfit \"why\"`. A skill whose input is a different kind of "
             "thing (a log, a series, code) than the subject is a misfit: drop it and take the next pick.")
    for c in sheet["chosen"]:
        probe = (c.get("card") or {}).get("probe")
        cmd = c.get("first_cmd") or (probe and probe.replace("{skill_dir}", str(Path(c["skill_md"]).parent)))
        L.append(f"  {c['name']:<30} its command: {cmd or '(none in SKILL.md: read its tool section)'}"
                 + (f"   <- {c['kind_flag']}" if c.get("kind_flag") else ""))
    total = sum(c.get("lines", 0) for c in sheet["chosen"])
    plan = sheet.get("reading") or {}
    L.append(f"UNDERSTAND ({total} lines" + (f", budget {sheet['budget']}" if plan else "") +
             f"): read each SKILL.md, then `maestro.py read {sheet['run']} <skills>`; a choice is not used until it is read.")
    for c in sheet["chosen"]:
        share = plan.get(c["name"])
        how = "" if share is None else ("  read whole" if share >= c.get("lines", 0) else
                                         f"  read the first {share} lines and its tool section")
        L.append(f"  {c['skill_md']}  sha {c['sha']}{how}")
    if sheet["chosen"]:
        c = sheet["chosen"][0]
        cmd = c.get("first_cmd")
        L.append(f"FIRST MOVE (minutes, not hours): {('run `' + cmd + '`') if cmd else 'open ' + c['skill_md']} "
                 f"on the task; afterwards `maestro.py rate {sheet['run']} {c['name']} useful|fascinating|favourite|unused|wrong` "
                 f"or with Max's metrics `maestro.py rate {sheet['run']} {c['name']} --by claude inner=4 topic=5 ...`")
    return "\n".join(L)


def read_receipt(lib: Library, st: State, run: str, names: list[str]) -> list[str]:
    out = []
    for n in names:
        md = lib.skill_md(n)
        if not md.is_file():
            out.append(f"NO_SKILL {n}")
            continue
        sha = hashlib.sha256(md.read_bytes()).hexdigest()[:16]
        st.append({"kind": "READ", "run": run, "skill": n, "sha": sha, "t": int(time.time())})
        out.append(f"READ {n} sha {sha}")
    return out


def evaluate(lib: Library, st: State, probes: Path, fused: bool = True) -> dict:
    rows = [ln.split("\t") for ln in probes.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.startswith("#") and "\t" in ln]
    hits = {"finder@1": 0, "finder@3": 0, "finder_pool@40": 0, "maestro@1": 0, "maestro@3": 0, f"pool@{POOL}": 0}
    stats, favs = st.stats(), st.favourites()
    for prompt, ok in rows:
        good = {x.strip() for x in ok.split(",")}
        f = lib.search(prompt, POOL)
        pool = lib.fused(prompt)[:POOL] if fused else f
        m = [r["name"] for r in select(weigh(pool, stats, favs), 3, lib.family)[0]]
        hits["finder@1"] += bool(f[:1] and f[0]["name"] in good)
        hits["finder@3"] += bool(good & {r["name"] for r in f[:3]})
        hits["finder_pool@40"] += bool(good & {r["name"] for r in f})
        hits["maestro@1"] += bool(m[:1] and m[0] in good)
        hits["maestro@3"] += bool(good & set(m))
        hits[f"pool@{POOL}"] += bool(good & {r["name"] for r in pool})
    return {"n": len(rows), "probes": probes.name, **{k: f"{v}/{len(rows)}" for k, v in hits.items()}}


def _selftest() -> bool:
    ok = []
    cands = [{"name": "deep", "score": 10.0, "tool": True}, {"name": "easy", "score": 7.0, "tool": False},
             {"name": "near", "score": 9.5, "tool": False}]
    stats = {"easy": {"favourite": 5, "useful": 9}, "near": {"useful": 3}}
    w = weigh(cands, stats, {"easy"})
    chosen, notes = select(w, 3)
    ok.append(chosen[0]["name"] in ("deep", "near"))                       # easy (fit 0.7) never leads
    ok.append(all(n["demoted"] != "deep" for n in notes))
    ok.append([c["name"] for c in chosen].index("easy") == 2)              # fit gap 0.3 > MARGIN: easy demoted
    w2 = weigh([{"name": "a", "score": 10.0, "tool": True}, {"name": "b", "score": 9.7, "tool": False}],
               {"b": {"favourite": 3}}, {"b"})
    ok.append(select(w2, 2)[0][0]["name"] == "b")                          # within margin: favour may win
    chain = [{"name": "a", "fit": 0.80, "total": 3.0}, {"name": "b", "fit": 0.93, "total": 2.0},
             {"name": "c", "fit": 1.0, "total": 1.0}]                     # bench E09: neighbours fine, a-c gap 0.20
    ok.append([r["name"] for r in select(chain, 3)[0]] == ["b", "c", "a"])
    ok.append(diff_registry({"x": "1", "y": "2"}, {"y": "3", "z": "4"}) ==
              {"NEW": ["z"], "REMOVED": ["x"], "CHANGED": ["y"]})
    ok.append(all(r["total"] <= r["fit"] * (1 + W_USE + W_FASC + W_FAV) + 1e-9 for r in w))   # bonuses bounded
    # diversity: two of family A at the top, a near-tie from B -> the third pick is B, not a third A
    fam = {"a1": "A", "a2": "A", "a3": "A", "b1": "B"}.get
    w3 = weigh([{"name": "a1", "score": 10}, {"name": "a2", "score": 9.9}, {"name": "a3", "score": 9.8},
                {"name": "b1", "score": 9.0}], {}, set())
    ok.append([c["name"] for c in select(w3, 3, fam)[0]] == ["a1", "a2", "b1"])
    # immune memory: wrong on "review the concept cards" blocks concept-card for a similar task, not a distant one
    mem = [({"review", "plan", "card", "risk"}, "concept-card", "wrong"), ({"review", "plan", "card"}, "gradable", "useful")]
    book, anti = recall(mem, {"review", "plan", "card", "riskiest"})
    ok.append("concept-card" in anti and "gradable" in book)
    ok.append(recall(mem, {"lint", "concept", "definition", "formal"}) == ({}, {}))
    # scope clauses and checker role
    ok.append(any("do not start" in s.lower() for s in stay_inside("Do not start the plan, just perfect it. Then stop.")))
    ok.append(is_checker("plant-the-bug", "") and not is_checker("trie-search", "prefix trie for autocomplete"))
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        good = DIALS.read_text(encoding="utf-8") if DIALS.is_file() else ""
        fp = Path(td) / "d.md"
        fp.write_text(good.replace("EXPECTED_DIALS: 18", "EXPECTED_DIALS: 17"), encoding="utf-8")
        try:
            load_dials(fp)
            bad_count = False
        except DialError:
            bad_count = True
        fp.write_text(good.replace("| M01 | margin | 0.15 | yes |", "| M01 | margin | 0.5 | yes |"), encoding="utf-8")
        try:
            load_dials(fp)
            bad_lock = False
        except DialError:
            bad_lock = True
        ok.append(bad_count and bad_lock and load_dials()[0].get("margin") == "0.15")
    b2, _ = recall([({"a", "b", "c"}, "shiny", "fascinating"), ({"a", "b", "c"}, "solid", "useful")], {"a", "b", "c"})
    ok.append("solid" in b2 and "shiny" not in b2)
    led = [{"kind": "RATE", "run": "r1", "skill": "a", "rating": "useful"},
           {"kind": "RATE", "run": "r1", "skill": "b", "rating": "useful"},
           {"kind": "RATE", "run": "r2", "skill": "c", "rating": "wrong", "why": "trap"},
           {"kind": "SCORE", "run": "r1", "chosen": ["a"], "pool_names": ["a", "w", "x"]},
           {"kind": "SCORE", "run": "r2", "chosen": ["c"], "pool_names": ["c", "w"]}]
    ok.append(learned_duets(led) == {"a": {"b"}, "b": {"a"}})
    rf = "\n".join(reflect(led))
    ok.append("w x2" in rf and "c (trap)" in rf and "a+b" in rf)
    ok.append(purpose(["first phase work can move: 3 Honest testing (x)", "plan card GT175 (phase 3): y"]).startswith(
        "PURPOSE: this serves phase 3") and "does not touch" in purpose(["first phase work can move: 3 Honest testing (x)"]))
    er = [{"kind": "SCORE", "run": "z", "chosen": ["u", "b"], "pool_names": ["u", "b", "shy"],
           "agenda": [["UNDERSTAND", "u"], ["BUILD", "b"]], "first_cmds": {"b": "python b.py go"}},
          {"kind": "READ", "run": "z", "skill": "u"}, {"kind": "RATE", "run": "z", "skill": "u", "rating": "useful"},
          {"kind": "FIT", "run": "z", "skill": "u", "verdict": "works", "why": "x"}]
    e1 = "\n".join(encore(er))
    er += [{"kind": "READ", "run": "z", "skill": "b"}, {"kind": "RATE", "run": "z", "skill": "b", "rating": "unused"}]
    ok.append("CLOSED" not in "\n".join(encore(er)))                     # v7: no FIT verdict yet, so not closed
    er += [{"kind": "FIT", "run": "z", "skill": "b", "verdict": "misfit", "why": "y"}]
    ok.append("NEXT: BUILD with b: run `python b.py go`" in e1 and "CURIOSITY" in e1 and "shy" in e1
              and "CLOSED" in "\n".join(encore(er)))
    sc, why = parse_metrics(["inner=4", "curiosity=5", "topic=3", "loved", "it"])
    ok.append(sc["curiosity"] == 5 and sc["fun"] == 4 and sc["task"] == 3 and why == ["loved", "it"])
    bad = 0
    for toks in (["fun=6"], ["vibes=3"], ["fun=x"], ["just", "words"]):
        try:
            parse_metrics(toks)
        except ValueError:
            bad += 1
    ok.append(bad == 4)
    wm = weigh([{"name": n, "score": s} for n, s in (("f1", 10), ("f2", 9.8), ("b1", 9.5), ("r1", 9.0), ("x1", 8))],
               {}, set())
    dm = {"f1": "build the thing", "f2": "build more", "b1": "write a draft", "r1": "read and map it", "x1": "audit it"}
    mn = menus(wm, [{"name": "f1"}, {"name": "f2"}], [{"kind": "SCORE", "run": "o", "chosen": ["b1"]}], dm,
               {"f1": "F", "f2": "F", "b1": "B", "r1": "R", "x1": "X"}.get)
    flat = [n for v in mn.values() for n in v]
    ok.append(mn["A"] == ["f1", "f2"] and "b1" not in mn["B"] and len(flat) == len(set(flat)))
    mr = [{"kind": "SCORE", "run": "q", "words": ["w"], "chosen": ["a"], "menus": {"A": ["a", "b"]}},
          {"kind": "METRIC", "run": "q", "target": "menu:A", "by": "max", "scores": {"task": 5.0, "research": 4.0}},
          {"kind": "METRIC", "run": "q", "target": "c", "by": "claude", "scores": {"task": 5.0}},
          {"kind": "METRIC", "run": "q", "target": "d", "by": "max", "scores": {"task": 0.0}}]
    import tempfile as _tf
    with _tf.TemporaryDirectory() as td2:
        s2 = State(Path(td2))
        for r in mr:
            s2.append(r)
        mem = s2.memory()
    with _tf.TemporaryDirectory() as td3:
        s3 = State(Path(td3))
        for r in mr:
            s3.append(r)
        stt = s3.stats()
    ok.append(stt["a"].get("useful") == 1 and stt["b"].get("useful") == 1 and stt["d"].get("wrong") == 1
              and "c" not in stt)
    ok.append(({"w"}, "a", "useful") in mem and ({"w"}, "b", "useful") in mem and ({"w"}, "d", "wrong") in mem
              and not any(m[1] == "c" for m in mem))
    infl = [{"kind": "METRIC", "run": f"r{i}", "target": "s", "by": b, "scores": {"fun": v}}
            for i in range(3) for b, v in (("max", 2.0), ("claude", 5.0))]
    ok.append(any(x.startswith("SELF_INFLATION (inner)") for x in board(infl))
              and ("q", "b") in rated_pairs(mr))
    nl = Library.__new__(Library)
    nl._adj, nl.duets = {"x": {"y"}, "y": {"x"}}, {}
    ok.append(nl.network([("lone", 0.6), ("x", 0.4)])[0] == "lone")       # bench E07: an unlinked seed is not dropped
    fr = [{"kind": "SCORE", "run": "f", "words": ["plan", "card"], "chosen": ["log-reader", "lens"]},
          {"kind": "FIT", "run": "f", "skill": "log-reader", "verdict": "misfit", "why": "reads append-only logs"},
          {"kind": "FIT", "run": "f", "skill": "lens", "verdict": "works", "why": "x"}]
    with _tf.TemporaryDirectory() as td4:
        s4 = State(Path(td4))
        for r in fr:
            s4.append(r)
        fm, fs = s4.memory(), s4.stats()
    ok.append(({"plan", "card"}, "log-reader", "wrong") in fm and fs["log-reader"].get("wrong") == 1
              and fit_of(fr, "f", "lens") == "works" and fit_of(fr, "f", "nope") is None)
    ok.append(kind_mismatch("cross-cutting-check", "Apply the law of cross-cutting relationships to an ordered record "
                            "(DECISIONS.md, errata, numbered log)", "improve the trading research plan and its cards")
              is not None and kind_mismatch("negative-space", "Diffs a text against a domain checklist", "improve the plan")
              is None and kind_mismatch("hmm-regimes", "regimes in a price series", "speed up this python function")
              is not None)
    ok.append(taste_verdict({"HALF": 0.5, "SALAD": 0.95, "BLANKED": 0.97}) == "SIZE_ONLY"
              and taste_verdict({"HALF": 0.99, "SALAD": 0.2, "BLANKED": 0.3}, "FIND_GAPS") == "READS_IT"
              and taste_verdict({"HALF": 0.4, "SALAD": 0.2, "BLANKED": 0.95}, "FIND_GAPS") == "SATURATED"
              and echo_masked("PHANTOM alpha bet", "alpha betas") == "PHANTOM bet"
              and taste_verdict({"HALF": 1.0, "SALAD": 0.95, "BLANKED": 0.97}) == "CONSTANT"
              and taste_verdict({"HALF": 0.99, "SALAD": 0.5, "BLANKED": 0.4}) == "SATURATED"
              and taste_verdict({"HALF": 0.5, "SALAD": 0.93, "BLANKED": 0.2}) == "LEXICAL"
              and taste_verdict({"HALF": 0.4, "SALAD": 0.3, "BLANKED": 0.2}) == "READS_IT")
    cc = controls("alpha beta gamma\ndelta epsilon\nzeta eta theta iota\nkappa", seed=1)
    ok.append(sorted(cc["SALAD"].split()) == sorted("alpha beta gamma delta epsilon zeta eta theta iota kappa".split())
              and len(cc["BLANKED"].splitlines()) == 4 and "alpha" not in cc["BLANKED"]
              and len(cc["HALF"].splitlines()) == 2)
    cd = {"a": {"questions": ["FIND_GAPS"], "input": {"kind": "PLAN"}}, "b": {"questions": ["MEASURE"], "input": {"kind": "SERIES"}},
          "c": {"questions": ["FIND_GAPS", "ORDER"], "input": {"kind": "LOG"}}}
    ok.append(card_rank(["b", "x", "a", "c"], {"kind": "PLAN", "questions": ["FIND_GAPS"]}, cd) == ["a", "c", "b", "x"]
              and card_score({"kind": "PLAN", "questions": ["ORDER", "FIND_GAPS"]}, cd["c"]) == 4)
    qr = [{"kind": "SCORE", "run": "p", "chosen": ["x"], "questions": ["FIND_GAPS"]},
          {"kind": "SCORE", "run": "f", "chosen": ["y"], "questions": ["FORECAST"]},
          {"kind": "RATE", "run": "p", "skill": "x", "rating": "useful"},
          {"kind": "RATE", "run": "f", "skill": "x", "rating": "wrong"}]
    with _tf.TemporaryDirectory() as td5:
        s5 = State(Path(td5))
        for r in qr:
            s5.append(r)
        g, fq = s5.stats(), s5.stats(("FIND_GAPS",))
    ok.append(g["x"].get("useful") == 1 and g["x"].get("wrong") == 1 and fq["x"].get("useful") == 1
              and "wrong" not in fq["x"] and fq["y"].get("chosen") == 1)
    tp = thompson_pick(qr + [{"kind": "FIT", "run": "p", "skill": "bad", "verdict": "misfit", "why": "w"}] * 9,
                       {"run": "z", "questions": ["FIND_GAPS"], "pool_names": ["bad", "fresh"]})
    ok.append(tp is not None and tp[0] == "fresh")
    br = [{"kind": "SCORE", "run": "b", "chosen": ["k", "j"], "questions": ["ORDER"], "menus": {"A": ["k"]}},
          {"kind": "USE_PLAN", "run": "b", "skill": "k", "on": "plan.md", "expect": "keystones"}]
    b0 = "\n".join(baton(br, "b"))
    br += [{"kind": "READ", "run": "b", "skill": "k"}, {"kind": "TRY", "run": "b", "skill": "k"},
           {"kind": "FIT", "run": "b", "skill": "k", "verdict": "works", "why": "x"},
           {"kind": "RATE", "run": "b", "skill": "k", "rating": "useful"}]
    b1 = "\n".join(baton(br, "b"))
    ok.append("PAUSE 1 (before using): NOT clear" in b0 and "NEXT: 5 USE" in b0 and "PAUSE 1 (before using): clear" in b1
              and "PAUSE 2 (before reporting): clear" in b1 and "NEXT: report" in b1)
    ok.append(task_parts("Fix the plan. Then land it!") == ["Fix the plan.", "Then land it!"]
              and task_parts("one two three four five six") == ["one two", "three four", "five six"])
    wf = water_fill({"a": 30, "b": 200, "c": 120}, 240)
    ok.append(wf == {"a": 30, "b": 105, "c": 105} and sum(wf.values()) == 240
              and water_fill({"a": 10, "b": 20}, 999) == {"a": 10, "b": 20})
    d = {"skill-finder": "Describe a need and find the best skills", "plant-the-bug": "Prove a test can fail by planting bugs",
         "land-a-change": "The exact landing ritual for a change", "skill-foundry": "Build a new skill through every gate"}
    ag = agenda([{"name": "plant-the-bug"}], [{"name": n} for n in d], d)
    ok.append([a[0] for a in ag] == list(PHASE_ORDER) and ag[2][1] == "plant-the-bug" and ag[3][1] == "land-a-change"
              and ag[0][2] == "from the pool")
    print(f"SELFTEST {'PASS' if all(ok) else 'FAIL'} {sum(ok)}/{len(ok)}"
          + ("" if all(ok) else f"  failed check(s) {[i + 1 for i, x in enumerate(ok) if not x]}"))
    return all(ok)


VALUED = ("--root", "--state", "--top", "--probes", "--project", "--budget", "--by", "--subject", "--question",
          "--questions", "--on")
FLAGS = ("--graph", "--pool", "--json", "--plain", "--quick")


def _opt(argv: list[str], flag: str, default=None):
    return argv[argv.index(flag) + 1] if flag in argv and argv.index(flag) + 1 < len(argv) else default


def _positional(argv: list[str]) -> list[str]:
    """The words that are not options or option values, in order; options may appear anywhere."""
    out, skip = [], False
    for a in argv:
        if skip:
            skip = False
        elif a in VALUED:
            skip = True
        elif a not in FLAGS:
            out.append(a)
    return out


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if "--selftest" in argv:
        return 0 if _selftest() else 1
    global DIAL_SHA
    try:
        dials, DIAL_SHA = load_dials()
        apply_dials(dials)
    except DialError as exc:
        print(f"HALT {exc}  ({DIALS})")
        return 4
    root = Path(_opt(argv, "--root", ROOT))
    if not has_finder(root):
        print(f"NO_FINDER: {root} lacks skill-finder's {' or '.join(FINDER_FILES)} (and so does {USER_LIB}); pass "
              "--root <a skill library that holds skill-finder>")
        return 5
    st = State(Path(_opt(argv, "--state", STATE)))
    top, probes_opt = int(_opt(argv, "--top", 6)), _opt(argv, "--probes")
    flags = {a for a in argv if a in FLAGS}
    pos = _positional(argv)
    cmd = pos[0] if pos else ""
    extra = [Path(_opt(argv, '--project'))] if _opt(argv, '--project') else []
    if not extra and (Path.cwd() / '.claude' / 'skills').is_dir():
        extra = [Path.cwd() / '.claude' / 'skills']     # the project library of the folder you work in
    lib = Library(root, tuple(extra))
    lib.cache_dir = st.d
    lib.duets = learned_duets(st.rows())
    lib.quick = "--quick" in flags
    if cmd in ("read", "try", "fit", "taste", "close", "plan", "baton") and len(pos) > 1 and not any(
            r.get("kind") == "SCORE" and r.get("run") == pos[1] for r in st.rows()):
        print(f"RUN_UNKNOWN: no score run {pos[1]!r} in the ledger; use the run id the score sheet printed")
        return 3
    if cmd == "score" and len(pos) > 1:
        qs = tuple(q.strip().upper() for q in (_opt(argv, "--questions") or "").split(",") if q.strip())
        sheet = score(lib, st, " ".join(pos[1:]), top, "--graph" in flags, qs)
        sheet["show_pool"] = "--pool" in flags
        if _opt(argv, "--budget"):
            sheet["budget"] = int(_opt(argv, "--budget"))
            sheet["reading"] = water_fill({c["name"]: c.get("lines", 0) for c in sheet["chosen"]}, sheet["budget"])
        print(json.dumps(sheet, indent=1, default=list) if "--json" in flags else render(sheet))
    elif cmd == "read" and len(pos) > 2:
        print("\n".join(read_receipt(lib, st, pos[1], pos[2:])))
    elif cmd == "rate" and len(pos) > 3 and any("=" in a for a in pos[3:]):
        by = _opt(argv, "--by")
        if by not in ("max", "claude"):
            print("RATE_REFUSED: say who rates: --by max or --by claude (a metric is never attributed silently)")
            return 2
        try:
            scores, why = parse_metrics(pos[3:])
        except ValueError as exc:
            print(f"RATE_REFUSED {exc}")
            return 2
        rows = st.rows()
        run_row = next((r for r in rows if r.get("kind") == "SCORE" and r.get("run") == pos[1]), None)
        if run_row is None:
            print(f"RATE_REFUSED: no run {pos[1]}")
            return 3
        target = pos[2]
        if target.lower().startswith("menu:"):
            target = "menu:" + target[5:].upper()
            members = run_row.get("menus", {}).get(target[5:])
            if not members:
                print(f"RATE_REFUSED: run {pos[1]} has no {target} (menus are recorded from v6 on)")
                return 3
        else:
            members = [target]
        if by == "claude" and not all(fit_of(rows, pos[1], m) == "works" for m in members) and (
                group_mean(scores, METRICS_TOPIC) or 0) > 1:
            print(f"RATE_REFUSED: Claude rates a pick above 1 only after it WORKED on the task's subject in run "
                  f"{pos[1]}: `maestro.py try {pos[1]} <skill> -- <command>` then `fit ... works`")
            return 3
        if by == "claude" and not any(r.get("kind") == "READ" and r.get("run") == pos[1] and r.get("skill") in members
                                      for r in rows):
            print(f"RATE_REFUSED: Claude rates only what it read in run {pos[1]}; `maestro.py read {pos[1]} "
                  f"{' '.join(members)}` first")
            return 3
        st.append({"kind": "METRIC", "run": pos[1], "target": target, "by": by, "scores": scores,
                   "why": " ".join(why)[:300], "t": int(time.time())})
        im, tm = group_mean(scores, METRICS_INNER), group_mean(scores, METRICS_TOPIC)
        print(f"METRIC {target} by {by}: inner {im if im is not None else '-'} topic {tm if tm is not None else '-'}"
              + ("  (self-report, S3: never evidence for the ranking)" if by == "claude" else
                 "  (Max's topic score feeds the opening book at >= 4, an antibody at <= 1)"))
    elif cmd == "try" and len(pos) > 2 and "--" in argv:
        import subprocess
        run_cmd = argv[argv.index("--") + 1:]
        if not run_cmd:
            print("TRY_REFUSED: give the command after --")
            return 2
        exe = [sys.executable if run_cmd[0] in ("python", "py") else run_cmd[0], *run_cmd[1:]]
        try:
            r = subprocess.run(exe, capture_output=True, text=True, timeout=600, encoding="utf-8", errors="replace",
                               env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})
            out, code = (r.stdout + r.stderr), r.returncode
        except (OSError, subprocess.TimeoutExpired) as exc:
            out, code = f"{type(exc).__name__}: {exc}", -1
        lines = out.splitlines()
        st.append({"kind": "TRY", "run": pos[1], "skill": pos[2], "cmd": run_cmd, "exit": code, "lines": len(lines),
                   "head": out[:600], "t": int(time.time())})
        print("\n".join(lines[:40]) + (f"\n... ({len(lines) - 40} more lines)" if len(lines) > 40 else ""))
        print(f"TRY {pos[2]} exit {code}, {len(lines)} lines. Now judge it on the TASK, not the exit code: did it read "
              f"the subject as the kind of thing it is, and say something the task can use? `maestro.py fit {pos[1]} "
              f"{pos[2]} works|misfit \"why\"`")
    elif cmd == "taste" and len(pos) > 2 and "--" in argv and _opt(argv, "--subject"):
        subject = Path(_opt(argv, "--subject"))
        run_cmd = argv[argv.index("--") + 1:]
        if not subject.is_file() or not any("{subject}" in a for a in run_cmd):
            print("TASTE_REFUSED: --subject must be a file and the command must contain {subject}")
            return 2
        res = taste(run_cmd, subject, st.d / "taste" / pos[1] / pos[2], question=_opt(argv, "--question"))
        st.append({"kind": "TRY", "run": pos[1], "skill": pos[2], "cmd": run_cmd, "exit": 0, "lines": res["real_lines"],
                   "head": res["real_out"], "taste": res["sims"], "verdict": res["verdict"], "subject": str(subject),
                   "t": int(time.time())})
        print(res["real_out"].rstrip()[:600])
        meaning = {"CONSTANT": "its output ignores the subject: drop it",
                   "SATURATED": "it gives the same answer without the subject's substance: aim it narrower, or drop it",
                   "SIZE_ONLY": "it responds to how much there is, not to what it says",
                   "LEXICAL": "it reads the subject's words, not its structure: fine for word questions only",
                   "STRUCTURAL": "it reads the subject's layout, not its words",
                   "READS_IT": "its output depends on this subject's words and structure"}[res["verdict"]]
        print(f"TASTE {pos[2]}: {res['verdict']}{'' if res['calibrated'] else ' [UNCALIBRATED: bench E28 not passed]'} (similarity to HALF {res['sims']['HALF']}, SALAD {res['sims']['SALAD']}, "
              f"BLANKED {res['sims']['BLANKED']}; same at >= {SAME_AT}) - {meaning}. Then `maestro.py fit {pos[1]} "
              f"{pos[2]} works|misfit \"why\"`")
    elif cmd == "fit" and len(pos) > 3 and pos[3] in ("works", "misfit"):
        rows = st.rows()
        if pos[3] == "works" and not any(r.get("kind") == "TRY" and r.get("run") == pos[1] and r.get("skill") == pos[2]
                                         for r in rows):
            print(f"FIT_REFUSED: 'works' needs a TRY of {pos[2]} on the subject in run {pos[1]} "
                  f"(`maestro.py try {pos[1]} {pos[2]} -- <command>`)")
            return 3
        if not pos[4:]:
            print("FIT_REFUSED: say why in words (what it found on the subject, or why the subject is the wrong kind)")
            return 2
        st.append({"kind": "FIT", "run": pos[1], "skill": pos[2], "verdict": pos[3], "why": " ".join(pos[4:])[:300],
                   "t": int(time.time())})
        print(f"FIT {pos[2]} {pos[3]}" + ("  (an antibody: similar tasks will not get it again)" if pos[3] == "misfit" else ""))
    elif cmd == "plan" and len(pos) > 3 and _opt(argv, "--on"):
        st.append({"kind": "USE_PLAN", "run": pos[1], "skill": pos[2], "on": _opt(argv, "--on"),
                   "expect": " ".join(pos[3:])[:300], "t": int(time.time())})
        print(f"USE_PLAN {pos[2]} on {_opt(argv, '--on')}: {' '.join(pos[3:])[:120]}")
    elif cmd == "baton" and len(pos) > 1:
        print("\n".join(baton(st.rows(), pos[1])))
    elif cmd == "close" and len(pos) > 2:
        st.append({"kind": "CLOSE", "run": pos[1], "why": " ".join(pos[2:])[:300], "t": int(time.time())})
        print(f"CLOSED {pos[1]} without ratings: {' '.join(pos[2:])[:120]}")
    elif cmd == "metrics":
        print("\n".join(board(st.rows())))
    elif cmd == "rate" and len(pos) > 3 and pos[3] in RATINGS:
        read = any(r.get("kind") == "READ" and r.get("run") == pos[1] and r.get("skill") == pos[2] for r in st.rows())
        if pos[3] in ("useful", "fascinating", "favourite") and fit_of(st.rows(), pos[1], pos[2]) != "works":
            print(f"RATE_REFUSED: {pos[2]} has no FIT works in run {pos[1]}; run it on the task's subject first "
                  f"(`maestro.py try {pos[1]} {pos[2]} -- <command>`, then `maestro.py fit {pos[1]} {pos[2]} works \"why\"`)")
            return 3
        if pos[3] in ("useful", "fascinating", "favourite") and not read:
            print(f"RATE_REFUSED: {pos[2]} has no READ receipt in run {pos[1]}; read it (`maestro.py read {pos[1]} {pos[2]}`) "
                  "before calling it useful")
            return 3
        st.append({"kind": "RATE", "run": pos[1], "skill": pos[2], "rating": pos[3], "t": int(time.time()),
                   "why": " ".join(pos[4:])[:300]})
        print(f"RATED {pos[2]} {pos[3]}" + (f" ({' '.join(pos[4:])})" if pos[4:] else ""))
    elif cmd == "new":
        snap = lib.snapshot()
        old = json.loads(st.registry.read_text(encoding="utf-8")) if st.registry.is_file() else {}
        d = diff_registry(old, snap)
        print("FIRST_SNAPSHOT" if not old else "", {k: v[:20] for k, v in d.items()}, f"total {len(snap)}")
        st.registry.write_text(json.dumps(snap, indent=0, sort_keys=True), encoding="utf-8")
    elif cmd == "eval":
        probes = Path(probes_opt) if probes_opt else root / "skill-finder" / "probes_heldout.tsv"
        res = evaluate(lib, st, probes, fused="--plain" not in flags)
        code = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:12]
        st.append({"kind": "EVAL", "t": int(time.time()), "code": code, "fused": "--plain" not in flags, **res})
        print(json.dumps({**res, "code": code}))
    elif cmd == "encore":
        print("\n".join(encore(st.rows(), pos[1] if len(pos) > 1 else None)))
    elif cmd == "reflect":
        print("\n".join(reflect(st.rows())))
    elif cmd == "selfcheck":
        sc = HERE / "selfcheck"
        comp = root / "skill-compose" / "skill_compose.py"
        import subprocess
        mods = json.loads((sc / "modules.json").read_text(encoding="utf-8"))
        pipe = json.loads((sc / "pipeline.json").read_text(encoding="utf-8"))
        pipe["inputs"] = {"skills": str(root), "maestro": str(HERE / "maestro.py"), "project": str(Path.cwd()),
                          "state": str(st.d)}
        work = st.d / "selfcheck"
        work.mkdir(exist_ok=True)
        (work / "modules.json").write_text(json.dumps(mods), encoding="utf-8")
        (work / "pipeline.json").write_text(json.dumps(pipe), encoding="utf-8")
        r = subprocess.run([sys.executable, str(comp), "run", str(work / "modules.json"), str(work / "pipeline.json"),
                            "--receipt", str(work / "receipt.json")], cwd=str(work))
        return r.returncode
    elif cmd == "trend":
        for r in st.rows():
            if r.get("kind") == "EVAL":
                print(time.strftime("%Y-%m-%d %H:%M", time.gmtime(r["t"])), r["code"], r["probes"],
                      "fused" if r.get("fused") else "plain",
                      {k: v for k, v in r.items() if "@" in k})
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
