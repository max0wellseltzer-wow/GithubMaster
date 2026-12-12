"""SKILL Maestro: pick and use the best skills for a task, with receipts, without cutting corners.

Stages (Max's verbs): CONSIDER a wide pool -> WEIGH each on fit, usefulness, fascination and favour -> SELECT under
the no-corner-cutting rule -> UNDERSTAND (read receipts) -> CONSTITUTE an agenda -> USE, then RATE so the next
choice is better. It reuses the library instead of re-implementing it: skill-finder (TF-IDF search + core pins),
skills-index (families), skill-graph (neighbours, optional), and keeps a registry so new skills are never missed.

    python maestro.py score "the task in plain words" [--top 6] [--pool] [--graph] [--json]
    python maestro.py read <run_id> <skill> [<skill> ...]       # UNDERSTAND: record that each SKILL.md was read
    python maestro.py rate <run_id> <skill> useful|fascinating|favourite|unused|wrong
    python maestro.py new                                       # NEW / CHANGED / REMOVED skills since the last look
    python maestro.py eval [--probes FILE]                      # selection quality on held-out Max prompts
    python maestro.py --selftest

State (append-only ledger, registry, favourites) lives in ./state beside this file, or --state DIR.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MARGIN = 0.15          # a candidate may outrank one with better fit only if its fit is within this (fit is 0..1)
POOL = 40              # CONSIDER: candidates taken from the finder before weighing
W_USE, W_FASC, W_FAV = 0.25, 0.15, 0.15
RATINGS = ("useful", "fascinating", "favourite", "unused", "wrong")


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
        idx = self.root / "skills-index" / "build_index.py"
        self.index = _load(idx, "build_index") if idx.is_file() else None

    def search(self, task: str, top: int) -> list[dict]:
        return self.pin.pinned_search(self.fs, self.skills, task, self.triggers, top=top)

    def family(self, name: str, desc: str) -> str:
        return self.index._family(name, desc) if self.index else "?"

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

    def stats(self) -> dict[str, dict[str, int]]:
        s: dict[str, dict[str, int]] = {}
        for r in self.rows():
            if r.get("kind") == "SCORE":
                for n in r.get("chosen", []):
                    s.setdefault(n, {}).setdefault("chosen", 0)
                    s[n]["chosen"] += 1
            elif r.get("kind") == "RATE":
                s.setdefault(r["skill"], {}).setdefault(r["rating"], 0)
                s[r["skill"]][r["rating"]] += 1
        return s


def diff_registry(old: dict[str, str], new: dict[str, str]) -> dict[str, list[str]]:
    return {"NEW": sorted(set(new) - set(old)), "REMOVED": sorted(set(old) - set(new)),
            "CHANGED": sorted(k for k in set(old) & set(new) if old[k] != new[k])}


def weigh(cands: list[dict], stats: dict, favs: set[str]) -> list[dict]:
    """Fit is the finder's score scaled to the best candidate. The other axes multiply fit, so nothing lifts a skill
    that does not fit; ease never earns points."""
    top = max((c["score"] for c in cands), default=0.0) or 1.0
    out = []
    for c in cands:
        st = stats.get(c["name"], {})
        good, bad = st.get("useful", 0) + st.get("favourite", 0), st.get("wrong", 0) + st.get("unused", 0)
        use = 0.5 * bool(c.get("tool")) + 0.5 * (good + 1) / (good + bad + 2)         # tool + Laplace-rated record
        fasc = 0.5 / (1 + st.get("chosen", 0)) + 0.5 * min(1.0, st.get("fascinating", 0) / 2)   # novelty + ratings
        fav = 1.0 if (c["name"] in favs or st.get("favourite", 0) > 0) else 0.0
        fit = c["score"] / top
        out.append({**c, "fit": round(fit, 3), "use": round(use, 3), "fasc": round(fasc, 3), "fav": fav,
                    "total": round(fit * (1 + W_USE * use + W_FASC * fasc + W_FAV * fav), 4)})
    return sorted(out, key=lambda r: (-r["total"], r["name"]))


def select(weighed: list[dict], top: int) -> tuple[list[dict], list[dict]]:
    """The no-corner-cutting rule: a skill ranked above another by its bonuses keeps that place only when its fit is
    within MARGIN of the other's; otherwise the better-fitting skill goes first and the swap is recorded."""
    order = list(weighed)
    notes: list[dict] = []
    changed = True
    while changed:
        changed = False
        for i in range(len(order) - 1):
            a, b = order[i], order[i + 1]
            if b["fit"] - a["fit"] > MARGIN:
                cheaper = (not a.get("tool")) and bool(b.get("tool"))
                notes.append({"demoted": a["name"], "for": b["name"], "fit_gap": round(b["fit"] - a["fit"], 3),
                              "why": "EASIER_NOT_CALLED_FOR" if cheaper else "BONUS_NOT_CALLED_FOR"})
                order[i], order[i + 1] = b, a
                changed = True
    for r in order[:top]:
        better = [o for o in order if o["fit"] > r["fit"]]
        if better and r.get("tool") is False and any(o.get("tool") for o in better):
            r["kept_because"] = "EASIER_BUT_CALLED_FOR (fit within margin; record or favour higher)"
    return order[:top], notes


def score(lib: Library, st: State, task: str, top: int = 6, graph: bool = False) -> dict:
    snap = lib.snapshot()
    old = json.loads(st.registry.read_text(encoding="utf-8")) if st.registry.is_file() else {}
    news = diff_registry(old, snap) if old else {"NEW": [], "REMOVED": [], "CHANGED": []}
    pool = lib.search(task, POOL)
    names = {c["name"] for c in pool}
    allr = {r["name"]: r for r in lib.search(task, len(lib.skills))}
    for n in news["NEW"]:                                   # a new skill that matches at all is always considered
        if n in allr and n not in names:
            pool.append({**allr[n], "new": True})
            names.add(n)
    if graph and pool:
        g = _load(lib.root / "skill-graph" / "skill_graph.py", "skill_graph").build(lib.root)
        for c in list(pool[:3]):
            for nb in sorted(g.get("adj", {}).get(c["name"], ())):
                if nb not in names and nb in allr:
                    pool.append({**allr[nb], "via": f"graph neighbour of {c['name']}"})
                    names.add(nb)
    desc = {s["name"]: s["desc"] for s in lib.skills}
    chosen, notes = select(weigh(pool, st.stats(), st.favourites()), top)
    for c in chosen:
        c["family"] = lib.family(c["name"], desc.get(c["name"], ""))
        md = lib.skill_md(c["name"])
        c["skill_md"] = str(md)
        c["sha"] = hashlib.sha256(md.read_bytes()).hexdigest()[:16] if md.is_file() else None
    run_id = hashlib.sha256(f"{task}|{time.time()}".encode()).hexdigest()[:10]
    st.append({"kind": "SCORE", "run": run_id, "t": int(time.time()), "task_sha": hashlib.sha256(task.encode()).hexdigest()[:16],
               "chosen": [c["name"] for c in chosen], "notes": notes, "pool": len(pool)})
    st.registry.write_text(json.dumps(snap, indent=0, sort_keys=True), encoding="utf-8")
    pool_lines = [f"{r['name']} [{'T' if r.get('tool') else 'D'}] {desc.get(r['name'], '')[:110]}" for r in pool]
    return {"run": run_id, "task": task, "pool": len(pool), "pool_lines": pool_lines, "chosen": chosen, "notes": notes, "library": news,
            "families": sorted({c["family"] for c in chosen})}


def render(sheet: dict) -> str:
    L = [f"MAESTRO run {sheet['run']}: {sheet['pool']} considered, {len(sheet['chosen'])} chosen, "
         f"families {', '.join(sheet['families'])}"]
    lib = sheet["library"]
    if any(lib.values()):
        L.append(f"library since last look: NEW {lib['NEW'][:8]} CHANGED {len(lib['CHANGED'])} REMOVED {lib['REMOVED'][:8]}")
    L.append("rank skill                          total  fit   use   fasc  fav  [T/D] why")
    for i, c in enumerate(sheet["chosen"], 1):
        why = c.get("pin") and f"pinned by {c['pin']}" or c.get("via") or ("NEW skill" if c.get("new") else c["when"][:60])
        L.append(f"{i:>4} {c['name']:<30} {c['total']:<6} {c['fit']:<5} {c['use']:<5} {c['fasc']:<5} {c['fav']:<4} "
                 f"[{'T' if c.get('tool') else 'D'}] {why}")
        if c.get("kept_because"):
            L.append(f"       {c['kept_because']}")
    for n in sheet["notes"]:
        L.append(f"SELECT {n['why']}: {n['demoted']} below {n['for']} (fit gap {n['fit_gap']})")
    if sheet.get("show_pool"):
        L.append("POOL (judge these yourself; the ranking above is keyword evidence, not the verdict):")
        L += [f"  {x}" for x in sheet["pool_lines"]]
    L.append("UNDERSTAND: read each SKILL.md below, then `maestro.py read " + sheet["run"] + " <skills>`; "
             "a choice is not used until it is read.")
    L += [f"  {c['skill_md']}  sha {c['sha']}" for c in sheet["chosen"]]
    if sheet["chosen"]:
        c = sheet["chosen"][0]
        L.append(f"FIRST MOVE: open {c['name']} and run its tool on the task; then rate: "
                 f"`maestro.py rate {sheet['run']} {c['name']} useful|fascinating|favourite|unused|wrong`")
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


def evaluate(lib: Library, st: State, probes: Path) -> dict:
    rows = [ln.split("\t") for ln in probes.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.startswith("#") and "\t" in ln]
    hits = {"finder@1": 0, "finder@3": 0, "maestro@1": 0, "maestro@3": 0, f"pool@{POOL}": 0}
    stats, favs = st.stats(), st.favourites()
    for prompt, ok in rows:
        good = {x.strip() for x in ok.split(",")}
        f = [r["name"] for r in lib.search(prompt, 3)]
        m = [r["name"] for r in select(weigh(lib.search(prompt, POOL), stats, favs), 3)[0]]
        hits["finder@1"] += bool(f[:1] and f[0] in good)
        hits["finder@3"] += bool(good & set(f))
        hits["maestro@1"] += bool(m[:1] and m[0] in good)
        hits["maestro@3"] += bool(good & set(m))
        hits[f"pool@{POOL}"] += bool(good & {r["name"] for r in lib.search(prompt, POOL)})
    return {"n": len(rows), **{k: f"{v}/{len(rows)}" for k, v in hits.items()}}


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
    ok.append(diff_registry({"x": "1", "y": "2"}, {"y": "3", "z": "4"}) ==
              {"NEW": ["z"], "REMOVED": ["x"], "CHANGED": ["y"]})
    ok.append(all(r["total"] <= r["fit"] * (1 + W_USE + W_FASC + W_FAV) + 1e-9 for r in w))   # bonuses bounded
    print(f"SELFTEST {'PASS' if all(ok) else 'FAIL'} {sum(ok)}/{len(ok)}")
    return all(ok)


VALUED = ("--root", "--state", "--top", "--probes", "--project")
FLAGS = ("--graph", "--pool", "--json")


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
    root = Path(_opt(argv, "--root", ROOT))
    st = State(Path(_opt(argv, "--state", HERE / "state")))
    top, probes_opt = int(_opt(argv, "--top", 6)), _opt(argv, "--probes")
    flags = {a for a in argv if a in FLAGS}
    pos = _positional(argv)
    cmd = pos[0] if pos else ""
    extra = [Path(_opt(argv, '--project'))] if _opt(argv, '--project') else []
    if not extra and (Path.cwd() / '.claude' / 'skills').is_dir():
        extra = [Path.cwd() / '.claude' / 'skills']     # the project library of the folder you work in
    lib = Library(root, tuple(extra))
    if cmd == "score" and len(pos) > 1:
        sheet = score(lib, st, " ".join(pos[1:]), top, "--graph" in flags)
        sheet["show_pool"] = "--pool" in flags
        print(json.dumps(sheet, indent=1) if "--json" in flags else render(sheet))
    elif cmd == "read" and len(pos) > 2:
        print("\n".join(read_receipt(lib, st, pos[1], pos[2:])))
    elif cmd == "rate" and len(pos) > 3 and pos[3] in RATINGS:
        st.append({"kind": "RATE", "run": pos[1], "skill": pos[2], "rating": pos[3], "t": int(time.time())})
        print(f"RATED {pos[2]} {pos[3]}")
    elif cmd == "new":
        snap = lib.snapshot()
        old = json.loads(st.registry.read_text(encoding="utf-8")) if st.registry.is_file() else {}
        d = diff_registry(old, snap)
        print("FIRST_SNAPSHOT" if not old else "", {k: v[:20] for k, v in d.items()}, f"total {len(snap)}")
        st.registry.write_text(json.dumps(snap, indent=0, sort_keys=True), encoding="utf-8")
    elif cmd == "eval":
        probes = Path(probes_opt) if probes_opt else root / "skill-finder" / "probes_heldout.tsv"
        print(json.dumps(evaluate(lib, st, probes)))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
