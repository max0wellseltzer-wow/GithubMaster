"""Maestro v3.1 (argv[1] = maestro.py), from the reviewer skills of 2026-10-18:
- skill-sync-audit: state lived inside the skill folder (it would be mirrored or committed) -> ~/.claude/skill-maestro-state
- steelman s3 (5 s per score): the full-text index and the network are cached in the state folder, keyed by the
  library snapshot hash
- steelman s2/s5 (ranking no better; baselines strong): --quick (the finder's ranking, Maestro's receipts and context)
- osmosis (conserve a total, even it out): --budget N lines shared across the chosen skills by water-filling
- skill-compose: `selfcheck` runs the bundled self-check pipeline with a receipt"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
t = p.read_text(encoding="utf-8")


def rep(a: str, b: str) -> None:
    global t
    assert t.count(a) == 1, f"{t.count(a)}: {a[:70]}"
    t = t.replace(a, b)


rep('''    python maestro.py trend                                     # every past eval with the code hash it ran on
    python maestro.py --selftest

State (append-only ledger, registry, favourites) lives in ./state beside this file, or --state DIR.''',
    '''    python maestro.py trend                                     # every past eval with the code hash it ran on
    python maestro.py selfcheck                                 # the reviewer skills as one skill-compose pipeline
    python maestro.py --selftest

State (append-only ledger, registry, favourites, caches) lives in ~/.claude/skill-maestro-state, shared by every
copy of the skill (user library and project mirrors), or --state DIR. It never lives inside a skill folder.''')
rep('''HERE = Path(__file__).resolve().parent
ROOT = HERE.parent''', '''HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
STATE = Path.home() / ".claude" / "skill-maestro-state"''')

# caches for the full-text index and the graph
rep('''    def graph(self) -> dict[str, set[str]]:
        """The library as a network: skills joined by their own "Pairs with" lines and imports (skill-graph)."""
        if not hasattr(self, "_adj"):
            g = self.root / "skill-graph" / "skill_graph.py"
            built = _load(g, "skill_graph").build(self.root).get("adj", {}) if g.is_file() else {}
            self._adj = {k: set(v) for k, v in built.items()}
        return self._adj''', '''    cache_dir: Path | None = None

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
        return self._adj''')
rep('''        if self._body is None:
            docs = {}''', '''        if self._body is None:
            f, cached = self._cache("body")
            if cached is not None:
                self._body = (cached["tf"], cached["ln"], cached["df"], cached["avg"], cached["N"])
        if self._body is None:
            docs = {}''')
rep('''            self._body = (tf, {n: len(v) for n, v in docs.items()}, df, avg, len(docs))''',
    '''            self._body = (tf, {n: len(v) for n, v in docs.items()}, df, avg, len(docs))
            self._save(f, {"tf": tf, "ln": self._body[1], "df": df, "avg": avg, "N": len(docs)})''')

# quick mode
rep('''    def fused(self, task: str, depth: int = 120) -> list[dict]:''', '''    quick = False

    def fused(self, task: str, depth: int = 120) -> list[dict]:
        if self.quick:                               # the finder's own ranking (steelman s2: no worse at @1, 6x faster)
            return self.search(task, depth)''')

# budget (water-filling) and selfcheck
rep('''def stay_inside(task: str) -> list[str]:''', '''def water_fill(need: dict[str, int], budget: int) -> dict[str, int]:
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


def stay_inside(task: str) -> list[str]:''')
rep('''    total = sum(c.get("lines", 0) for c in sheet["chosen"])
    L.append(f"UNDERSTAND ({total} lines to read): read each SKILL.md, then `maestro.py read {sheet['run']} <skills>`; "
             "a choice is not used until it is read.")
    L += [f"  {c['skill_md']}  sha {c['sha']}" for c in sheet["chosen"]]''', '''    total = sum(c.get("lines", 0) for c in sheet["chosen"])
    plan = sheet.get("reading") or {}
    L.append(f"UNDERSTAND ({total} lines" + (f", budget {sheet['budget']}" if plan else "") +
             f"): read each SKILL.md, then `maestro.py read {sheet['run']} <skills>`; a choice is not used until it is read.")
    for c in sheet["chosen"]:
        share = plan.get(c["name"])
        how = "" if share is None else ("  read whole" if share >= c.get("lines", 0) else
                                         f"  read the first {share} lines and its tool section")
        L.append(f"  {c['skill_md']}  sha {c['sha']}{how}")''')
rep('''    elif cmd == "trend":''', '''    elif cmd == "selfcheck":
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
    elif cmd == "trend":''')
rep('''    st = State(Path(_opt(argv, "--state", HERE / "state")))''', '''    st = State(Path(_opt(argv, "--state", STATE)))''')
rep('''    lib = Library(root, tuple(extra))''', '''    lib = Library(root, tuple(extra))
    lib.cache_dir = st.d
    lib.quick = "--quick" in flags''')
rep('''FLAGS = ("--graph", "--pool", "--json", "--plain")''', '''FLAGS = ("--graph", "--pool", "--json", "--plain", "--quick")''')
rep('''VALUED = ("--root", "--state", "--top", "--probes", "--project")''', '''VALUED = ("--root", "--state", "--top", "--probes", "--project", "--budget")''')
rep('''        sheet["show_pool"] = "--pool" in flags''', '''        sheet["show_pool"] = "--pool" in flags
        if _opt(argv, "--budget"):
            sheet["budget"] = int(_opt(argv, "--budget"))
            sheet["reading"] = water_fill({c["name"]: c.get("lines", 0) for c in sheet["chosen"]}, sheet["budget"])''')
rep('''    python maestro.py score "the task in plain words" [--top 6] [--pool] [--graph] [--json] [--project DIR]''',
    '''    python maestro.py score "the task in plain words" [--top 6] [--pool] [--graph] [--json] [--project DIR]
                                                                [--quick] [--budget LINES]''')
# selftest: water-filling conserves and evens out
rep('''    d = {"skill-finder": "Describe a need and find the best skills",''', '''    wf = water_fill({"a": 30, "b": 200, "c": 120}, 240)
    ok.append(wf == {"a": 30, "b": 105, "c": 105} and sum(wf.values()) == 240
              and water_fill({"a": 10, "b": 20}, 999) == {"a": 10, "b": 20})
    d = {"skill-finder": "Describe a need and find the best skills",''')
p.write_text(t, encoding="utf-8", newline="\n")
print("v3.1 patched")
