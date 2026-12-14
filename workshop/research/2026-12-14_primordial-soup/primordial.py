"""primordial.py: the HISTORY soup. Atoms, not pieces; git history is the world; fixes are the predators.

    python -B primordial.py run [--seed N] [--gens 80] [--pop 400] [--islands 8] [--horizon 8] [--test 0.3]
                                [--feed W1,W2] [--max-atoms 3] [--quiet]
                                         boil the soup; print the bestiary; save it beside this file (soup-<seed>.json)
    python -B primordial.py atoms [--horizon 8] [--top 30]   every atom alone: the raw chemistry, past and future lift
    python -B primordial.py bestiary [FILE]       the organisms of the last run (or FILE)
    python -B primordial.py probe NAME [FILE]     where one organism fired, newest first, and whether a fix followed
    python -B primordial.py hatch NAME [FILE]     write it out as a draft hook (births/<name>.py): a draft, not a piece
    python -B primordial.py --selftest

Its sibling `matter.py` is the MATTER soup (bytes, lines and organs of GHM, deck and library skills, bred by 22
operators). This one asks a narrower question with a real answer: which kinds of edit does history punish?

The world. Every non-merge commit in this checkout's git history is replayed oldest first. Each file a commit
touches is one EVENT: the moment a session edits that file. What the event looks like is measured from history
BEFORE it only (churn, age, how long since a fix touched the file, the commit's size and words, ...).

The predator. An event is TROUBLED when a fix-like commit (fix, revert, repair, broke, restore, regression, ...)
touches the same file within the next H commits (--horizon). Base rate: the share of events that are troubled.

The atoms. One fact about an event: `churn50>=4`, `top=loadout`, `msg~rename`, `born`, `since_fix>=3`... Each is
precomputed as a bitset over all events, so an organism's fire set is the AND of a few ints.

An organism. 1 to --max-atoms atoms, each may be negated (NOT). It FIRES on an event when all its atoms hold.
It would be a hook that warns a session as it edits that file ("files like this get fixed soon after").

Fitness, on the older (1 - --test) share of events only:
    lift  = Wilson 95% lower bound of P(troubled | fired), over the base rate
    score = ln(lift) * sqrt(min(fires, 400)) - 0.08 * atoms     (fires < 12: dead)
Species: an organism whose past fire set overlaps a fitter one's by >= 80% (Jaccard) is of its species; the
bestiary keeps one head per species, so the soup shows many kinds of life, not one champion and its clones.

Evolution. Islands; each generation keeps its top tenth, then fills up by tournament selection (k=3), crossover
(pool two parents' atoms), mutation (swap an atom, flip a NOT, step a threshold to its neighbour on the grid, add
or drop an atom) and SPONTANEOUS GENERATION: about 10% of every island is new random life each generation.
Each island's best migrates to the next every 10 generations.

Birth. Every species head is then judged on the newer --test share of events: the future it never saw.
BORN: its held-out lift lower bound > 1 and it fired >= 8 times there. STILLBORN: it looked good on the past only.
Temperament (from held-out precision): `deny`-grade (lower bound >= 0.6), `warn` (lift lb >= 1.5), `note` otherwise.

--feed W1,W2: extra food. Each word becomes atoms `path~W` and `msg~W` (an event whose file path / commit message
holds it), so you can drop in a guess ("selftest", "hooks", "preset") and see if life forms around it.

What it is not: a proof that a hook built from an organism saves anything. It finds kinds of edits that history
says are followed by fixes. The bench decides whether warning about them helps (workshop/bench/PROOF.md).
Standard library only; no model calls; reads `git log` once (a shallow clone sees only its own commits).
"""

from __future__ import annotations

import hashlib
import json
import math
import random
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FIX = re.compile(r"\b(fix|fixes|fixed|revert|reverts|repair|repairs|broke|broken|restore|restores|regression|"
                 r"hotfix|undo|put back|wrong)\b", re.I)
WORDS = ["fix", "add", "rename", "selftest", "test", "readme", "preset", "guard", "hook", "bench", "graph",
         "graphify", "skill", "split", "move", "condense", "trim", "new", "docs", "windows", "proof",
         "gate", "doctor", "soup", "fractal", "deck", "memory", "plugin", "cloud", "install", "stack"]
FEATURES_NUM = ["churn50", "churn200", "age", "since_last", "since_fix", "fixes_before", "n_files", "added",
                "deleted", "size_ratio", "depth", "hour", "twins", "dir_heat", "streak"]
GRID = [1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50, 75, 100, 150, 200, 300, 500, 1000]


# ---- the world ---------------------------------------------------------------------------------------------------
def history(repo: Path) -> list[dict]:
    out = subprocess.run(["git", "-C", str(repo), "log", "--reverse", "--no-merges", "--format=@@%H|%at|%s",
                          "--numstat", "--no-renames"], capture_output=True, text=True, encoding="utf-8",
                         errors="replace").stdout
    commits = []
    for block in ("\n" + out).split("\n@@"):
        lines = block.splitlines()
        if not lines:
            continue
        sha, at, msg = (lines[0].split("|", 2) + ["", ""])[:3]
        files = []
        for ln in lines[1:]:
            parts = ln.split("\t")
            if len(parts) == 3:
                a, d, f = parts
                files.append((f, int(a) if a.isdigit() else 0, int(d) if d.isdigit() else 0))
        if files:
            commits.append({"sha": sha, "at": int(at or 0), "msg": msg, "files": files})
    return commits


def world(commits: list[dict], horizon: int) -> tuple[list[dict], list[int]]:
    """Events with their features (measured from the past only), and troubled flags (from the future)."""
    seen_first, last_edit, last_fix, fixes = {}, {}, {}, Counter()
    edits_at, names, dir_edits = defaultdict(list), defaultdict(set), defaultdict(list)
    events = []
    for i, c in enumerate(commits):
        msg = c["msg"].lower()
        is_fix = bool(FIX.search(c["msg"]))
        hour = time.gmtime(c["at"]).tm_hour
        for f, a, d in c["files"]:
            parts = f.split("/")
            past = edits_at[f]
            dpath = "/".join(parts[:-1])
            events.append({
                "i": i, "file": f, "sha": c["sha"][:10], "msg": c["msg"][:90],
                "top": parts[0] if len(parts) > 1 else "(root)",
                "sub": "/".join(parts[:2]) if len(parts) > 2 else parts[0],
                "ext": (f.rsplit(".", 1)[-1].lower() if "." in parts[-1] else "(none)")[:8],
                "born": f not in seen_first,
                "fix_commit": is_fix,
                "churn50": sum(1 for j in past if j >= i - 50),
                "churn200": sum(1 for j in past if j >= i - 200),
                "age": i - seen_first.get(f, i),
                "since_last": i - last_edit[f] if f in last_edit else 1000,
                "since_fix": i - last_fix[f] if f in last_fix else 1000,
                "fixes_before": fixes[f],
                "n_files": len(c["files"]), "added": a, "deleted": d,
                "size_ratio": int(100 * d / (a + d)) if a + d else 0,
                "depth": len(parts), "hour": hour,
                "twins": len(names[parts[-1]] - {f}),
                "dir_heat": sum(1 for j in dir_edits[dpath] if j >= i - 20),
                "streak": sum(1 for j in past[-10:] if j >= i - 10),
                "words": {w for w in WORDS if w in msg},
            })
        for f, _, _ in c["files"]:
            seen_first.setdefault(f, i)
            last_edit[f] = i
            edits_at[f].append(i)
            names[f.split("/")[-1]].add(f)
            dir_edits["/".join(f.split("/")[:-1])].append(i)
            if is_fix:
                last_fix[f] = i
                fixes[f] += 1
    fix_at = defaultdict(list)
    for i, c in enumerate(commits):
        if FIX.search(c["msg"]):
            for f, _, _ in c["files"]:
                fix_at[f].append(i)
    troubled = [int(any(ev["i"] < j <= ev["i"] + horizon for j in fix_at[ev["file"]])) for ev in events]
    return events, troubled


# ---- the atoms ---------------------------------------------------------------------------------------------------
def atoms(events: list[dict], feed: list[str]) -> dict[str, int]:
    """name -> bitset over events. Kept only when it splits the events (0.2% to 98% of them hold it)."""
    n = len(events)
    pool: dict[str, int] = {}

    def add(name: str, pred) -> None:
        bits = 0
        for k, ev in enumerate(events):
            if pred(ev):
                bits |= 1 << k
        if 0.002 * n <= bits.bit_count() <= 0.98 * n:
            pool[name] = bits

    for feat in FEATURES_NUM:
        vals = sorted({ev[feat] for ev in events})
        for g in GRID:
            if vals and vals[0] < g <= vals[-1]:
                add(f"{feat}>={g}", lambda ev, f=feat, g=g: ev[f] >= g)
    for feat in ("top", "sub", "ext"):
        for v, _ in Counter(ev[feat] for ev in events).most_common(40):
            add(f"{feat}={v}", lambda ev, f=feat, v=v: ev[f] == v)
    for w in WORDS:
        add(f"msg~{w}", lambda ev, w=w: w in ev["words"])
    add("born", lambda ev: ev["born"])
    add("fix_commit", lambda ev: ev["fix_commit"])
    for w in feed:
        w = w.lower()
        add(f"path~{w}", lambda ev, w=w: w in ev["file"].lower())
        add(f"msg~{w}", lambda ev, w=w: w in ev["msg"].lower())
    return pool


# ---- life --------------------------------------------------------------------------------------------------------
def wilson_lb(k: int, n: int, z: float = 1.96) -> float:
    if n == 0:
        return 0.0
    p = k / n
    d = 1 + z * z / n
    return max(0.0, (p + z * z / (2 * n) - z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / d)


def atom_family(atom: str) -> str:
    """Two atoms of one family cannot sit in one organism: `churn50>=3` and `churn50>=8` are one family."""
    return re.split(r">=|=", atom)[0] if "~" not in atom else atom


class Soup:
    def __init__(self, pool: dict[str, int], trouble: int, train: int, test: int, rng: random.Random,
                 max_atoms: int = 3):
        self.pool, self.names = pool, sorted(pool)
        self.trouble, self.train, self.test = trouble, train, test
        self.full = train | test
        self.rng, self.max_atoms = rng, max_atoms
        self.base_train = (trouble & train).bit_count() / max(1, train.bit_count())
        self.base_test = (trouble & test).bit_count() / max(1, test.bit_count())
        self.cache: dict[tuple, tuple] = {}
        num = defaultdict(list)
        for a in self.names:
            m = re.match(r"(\w+)>=(\d+)$", a)
            if m:
                num[m.group(1)].append((int(m.group(2)), a))
        self.ladder = {a: [x for _, x in sorted(v)] for v in num.values() for _, a in v}

    def fires(self, org: tuple) -> int:
        bits = self.full
        for neg, a in org:
            bits &= (~self.pool[a] & self.full) if neg else self.pool[a]
        return bits

    def judge(self, org: tuple, part: str = "train") -> tuple[int, int, float]:
        mask, base = (self.train, self.base_train) if part == "train" else (self.test, self.base_test)
        f = self.fires(org) & mask
        n, k = f.bit_count(), (f & self.trouble).bit_count()
        return n, k, (wilson_lb(k, n) / base if base else 0.0)

    def score(self, org: tuple) -> float:
        if org not in self.cache:
            n, k, lift = self.judge(org)
            s = -9.0 if n < 12 or lift <= 0 else math.log(lift) * math.sqrt(min(n, 400)) - 0.08 * len(org)
            self.cache[org] = (s, n, k, lift)
        return self.cache[org][0]

    def norm(self, org) -> tuple:
        out, fams = [], set()
        for neg, a in sorted(set(org), key=lambda x: x[1]):
            fam = atom_family(a)
            if fam not in fams:
                out.append((neg, a))
                fams.add(fam)
        return tuple(out[: self.max_atoms]) or ((False, self.rng.choice(self.names)),)

    def spawn(self) -> tuple:
        k = self.rng.choice([1, 2, 2, 3, 3][: 2 * self.max_atoms - 1])
        return self.norm([(self.rng.random() < 0.2, self.rng.choice(self.names)) for _ in range(k)])

    def mutate(self, org: tuple) -> tuple:
        o = list(org)
        r = self.rng.random()
        i = self.rng.randrange(len(o))
        if r < 0.3:
            o[i] = (o[i][0], self.rng.choice(self.names))
        elif r < 0.45:
            o[i] = (not o[i][0], o[i][1])
        elif r < 0.7 and o[i][1] in self.ladder:
            lad = self.ladder[o[i][1]]
            j = lad.index(o[i][1]) + self.rng.choice([-1, 1])
            if 0 <= j < len(lad):
                o[i] = (o[i][0], lad[j])
        elif r < 0.85 and len(o) < self.max_atoms:
            o.append((self.rng.random() < 0.2, self.rng.choice(self.names)))
        elif len(o) > 1:
            o.pop(i)
        return self.norm(o)

    def cross(self, a: tuple, b: tuple) -> tuple:
        genes = list(set(a) | set(b))
        self.rng.shuffle(genes)
        return self.norm(genes[: self.rng.randint(1, self.max_atoms)])

    def species(self, orgs, limit: int = 40) -> list[tuple]:
        """Heads of species, best first; one whose past fires overlap a kept head's >= 80% (Jaccard) joins it."""
        heads, sets = [], []
        for o in sorted(set(orgs), key=self.score, reverse=True):
            if self.score(o) <= 0:
                break
            f = self.fires(o) & self.train
            if any((f & g).bit_count() >= 0.8 * (f | g).bit_count() for g in sets):
                continue
            heads.append(o)
            sets.append(f)
            if len(heads) >= limit:
                break
        return heads

    def boil(self, pop: int, islands: int, gens: int, quiet: bool = False) -> tuple[list[tuple], list[dict]]:
        size = max(6, pop // islands)
        isl = [[self.spawn() for _ in range(size)] for _ in range(islands)]
        log = []
        for g in range(gens):
            for k, people in enumerate(isl):
                def pick(people=people):
                    return max(self.rng.sample(people, 3), key=self.score)
                kids = sorted(people, key=self.score, reverse=True)[: max(2, len(people) // 10)]
                while len(kids) < len(people):
                    r = self.rng.random()
                    if r < 0.10:
                        kids.append(self.spawn())
                    elif r < 0.45:
                        kids.append(self.cross(pick(), pick()))
                    else:
                        kids.append(self.mutate(pick()))
                isl[k] = kids
            if g % 10 == 9:
                bests = [max(p, key=self.score) for p in isl]
                for k in range(islands):
                    isl[k][-1] = bests[(k + 1) % islands]
            everyone = [o for p in isl for o in p]
            best = max(everyone, key=self.score)
            alive = sum(1 for o in everyone if self.score(o) > 0)
            log.append({"gen": g + 1, "best": round(self.score(best), 2), "alive": alive,
                        "distinct": len(set(everyone)), "ever": len(self.cache)})
            if not quiet and (g % 10 == 9 or g == 0):
                print(f"  gen {g + 1:3d}  best {self.score(best):6.2f}  alive {alive:4d}/{len(everyone)}  "
                      f"ever lived {len(self.cache):6d}  {show(best)}", flush=True)
        return self.species(list(self.cache), 60), log


def show(org) -> str:
    return " & ".join(("NOT " if neg else "") + a for neg, a in org)


SYL = ["ka", "zu", "mi", "tor", "vex", "lo", "qua", "rin", "sel", "dra", "nu", "phi", "gol", "eth", "ix", "bo", "ra",
       "kel", "osh", "ven", "tul", "ari", "mox", "pel"]


def christen(text: str) -> str:
    h = int.from_bytes(hashlib.sha1(text.encode()).digest()[:6], "big")
    name = ""
    for _ in range(3):
        name += SYL[h % len(SYL)]
        h //= len(SYL)
    return name


def temperament(n: int, k: int, base: float) -> str:
    lb = wilson_lb(k, n)
    if lb >= 0.6:
        return "deny"
    if base and lb / base >= 1.5:
        return "warn"
    return "note"


# ---- commands ----------------------------------------------------------------------------------------------------
def setup(args: dict):
    horizon = int(args.get("horizon", 8))
    commits = history(Path(args.get("repo") or ROOT))
    events, troubled = world(commits, horizon)
    # The newest `horizon` commits cannot be judged: their future has not happened yet. They leave the world.
    last_ok = len(commits) - horizon
    keep = [k for k, ev in enumerate(events) if ev["i"] < last_ok]
    events, troubled = [events[k] for k in keep], [troubled[k] for k in keep]
    feed = args.get("feed")
    pool = atoms(events, [w for w in str(feed).split(",") if w] if isinstance(feed, str) else [])
    cut = int(len(events) * (1 - float(args.get("test", 0.3))))
    train = (1 << cut) - 1
    test = ((1 << len(events)) - 1) ^ train
    trouble = sum(1 << k for k, t in enumerate(troubled) if t)
    soup = Soup(pool, trouble, train, test, random.Random(int(args.get("seed", 1))), int(args.get("max-atoms", 3)))
    return soup, events, troubled


def run(args: dict) -> dict:
    soup, events, troubled = setup(args)
    print(f"world: {len(events)} edit events over {events[-1]['i'] + 1} commits; {len(soup.pool)} atoms; "
          f"base trouble rate past {soup.base_train:.1%}, future {soup.base_test:.1%} "
          f"(a fix touches the file within {args.get('horizon', 8)} commits)")
    heads, log = soup.boil(int(args.get("pop", 400)), int(args.get("islands", 8)), int(args.get("gens", 80)),
                           bool(args.get("quiet")))
    beasts = []
    for o in heads:
        s, n, k, lift = soup.cache[o]
        tn, tk, tl = soup.judge(o, "test")
        beasts.append({"name": christen(show(o)), "dna": [[neg, a] for neg, a in o], "show": show(o),
                       "past": {"fires": n, "troubled": k, "lift_lb": round(lift, 2), "score": round(s, 2)},
                       "future": {"fires": tn, "troubled": tk, "lift_lb": round(tl, 2)},
                       "fate": "BORN" if tl > 1 and tn >= 8 else "STILLBORN",
                       "temper": temperament(tn, tk, soup.base_test)})
    out = {"args": args, "events": len(events), "atoms": len(soup.pool), "ever_lived": len(soup.cache),
           "base": {"past": round(soup.base_train, 4), "future": round(soup.base_test, 4)},
           "log": log, "bestiary": beasts}
    tag = str(args.get("seed", 1)) + (("-" + str(args["feed"]).replace(",", "+")) if args.get("feed") else "")
    path = HERE / f"soup-{tag}.json"
    path.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    bestiary(out)
    print(f"saved: {path.relative_to(ROOT).as_posix()}")
    return out


def bestiary(out: dict) -> None:
    b = out["bestiary"]
    born = [x for x in b if x["fate"] == "BORN"]
    print(f"\nBESTIARY: {out.get('ever_lived', '?')} organisms ever lived; {len(b)} species heads; {len(born)} BORN "
          f"(held on the newer {out['args'].get('test', 0.3)} of history), {len(b) - len(born)} stillborn. "
          f"Base rate future {out['base']['future']:.1%}")
    print(f"  {'name':10} {'fate':9} {'temper':6} {'past fires/fixed/lift':>22} {'future fires/fixed/lift':>24}  dna")
    for x in sorted(b, key=lambda x: (x["fate"] != "BORN", -x["future"]["lift_lb"])):
        t, f = x["past"], x["future"]
        print(f"  {x['name']:10} {x['fate']:9} {x['temper']:6} {t['fires']:9}/{t['troubled']:<5}{t['lift_lb']:6.2f}"
              f" {f['fires']:11}/{f['troubled']:<5}{f['lift_lb']:6.2f}  {x['show']}")


def latest(file: str | None) -> dict:
    p = Path(file) if file else max(HERE.glob("soup-*.json"), key=lambda p: p.stat().st_mtime)
    return json.loads(p.read_text(encoding="utf-8"))


def organism(out: dict, name: str) -> dict:
    for x in out["bestiary"]:
        if x["name"] == name:
            return x
    raise SystemExit(f"no organism {name} in that soup")


def probe(name: str, file: str | None) -> None:
    out = latest(file)
    x = organism(out, name)
    soup, events, troubled = setup(out["args"])
    bits = soup.fires(tuple((neg, a) for neg, a in x["dna"]))
    hits = [k for k in range(len(events)) if bits >> k & 1]
    print(f"{name}: {x['show']}  fired {len(hits)} times; newest 25 (! = a fix followed):")
    for k in hits[::-1][:25]:
        ev = events[k]
        print(f"  {'!' if troubled[k] else ' '} {ev['sha']} {ev['file'][:60]:60} {ev['msg'][:50]}")


HATCH = '''"""{name}: a draft hook hatched from the primordial soup (workshop/research/2026-12-14_primordial-soup).
DNA: {show}
Past: fired {tn} times, a fix followed {tk} ({tp:.0%}). Future (held out): fired {fn}, a fix followed {fk} ({fp:.0%}),
base rate {base:.1%}. Temperament: {temper}. A DRAFT: no bench rows; not installed anywhere.

PostToolUse on Edit|Write: measures the edited file from git history the way the soup did and, when the DNA holds,
adds one line of context. `streak` and `added` are measured live (added: lines the working tree adds to the file
against HEAD). An atom it cannot measure mid-edit (the commit's words, size, hour) counts as NOT holding: the hook
stays quiet rather than guess (2026-12-14: a skeptic found the first draft fired on every edit). Fails open.
"""
import json
import os
import re
import subprocess
import sys

DNA = {dna}
FIX = re.compile(r"""{fix}""", re.I)


def git(*a):
    try:
        return subprocess.run(["git", *a], capture_output=True, text=True, timeout=5).stdout
    except Exception:
        return ""


def facts(rel):
    shas = git("log", "--no-merges", "--format=%H", "-n", "300").splitlines()
    mine = git("log", "--no-merges", "--format=%H|%s", "-n", "300", "--", rel).splitlines()
    where = {{h: i for i, h in enumerate(shas)}}
    pos = [where[m.split("|", 1)[0]] for m in mine if m.split("|", 1)[0] in where]
    fixes = [where[m.split("|", 1)[0]] for m in mine if m.split("|", 1)[0] in where and FIX.search(m)]
    parts = rel.split("/")
    try:
        added = sum(int(r.split("\\t")[0]) for r in git("diff", "--numstat", "HEAD", "--", rel).splitlines()
                    if r.split("\\t")[0].isdigit())
        if not pos and not added and os.path.isfile(rel):
            added = sum(1 for _ in open(rel, "rb"))
    except Exception:
        added = None
    return {{"streak": sum(1 for i in pos if i < 10), **({{"added": added}} if added is not None else {{}}),
            "churn50": sum(1 for i in pos if i < 50), "churn200": sum(1 for i in pos if i < 200),
            "since_last": (pos[0] + 1) if pos else 1000, "since_fix": (fixes[0] + 1) if fixes else 1000,
            "fixes_before": len(fixes), "born": not pos, "age": (pos[-1] + 1) if pos else 0,
            "top": parts[0] if len(parts) > 1 else "(root)", "sub": "/".join(parts[:2]) if len(parts) > 2 else parts[0],
            "ext": parts[-1].rsplit(".", 1)[-1].lower() if "." in parts[-1] else "(none)", "depth": len(parts),
            "path": rel.lower()}}


def holds(atom, f):
    m = re.match(r"(\\w+)>=(\\d+)$", atom)
    if m:
        return f[m.group(1)] >= int(m.group(2)) if m.group(1) in f else None
    m = re.match(r"(top|sub|ext)=(.+)$", atom)
    if m:
        return str(f[m.group(1)]) == m.group(2)
    if atom.startswith("path~"):
        return atom[5:] in f["path"]
    if atom == "born":
        return f["born"]
    return None


def main():
    try:
        ev = json.load(sys.stdin)
        path = (ev.get("tool_input") or {{}}).get("file_path", "")
        root = git("rev-parse", "--show-toplevel").strip().replace("\\\\", "/")
        if not path or not root:
            return
        rel = os.path.realpath(path).replace("\\\\", "/").replace(os.path.realpath(root).replace("\\\\", "/") + "/", "")
        f = facts(rel)
        for neg, atom in DNA:
            h = holds(atom, f)
            if h is None or h == neg:   # unknown is not a yes
                return
        print(json.dumps({{"hookSpecificOutput": {{"hookEventName": "PostToolUse", "additionalContext":
            "{name}: in this repo's history, edits like this one to " + rel + " were followed within {horizon} commits "
            "by a commit whose subject says fix {fp:.0%} of the time (base {base:.1%}); mostly because the file gets "
            "edited again soon. Re-read the change and run its check."}}}}))
    except Exception:
        pass


if __name__ == "__main__":
    main()
'''


def hatch(name: str, file: str | None) -> Path:
    out = latest(file)
    x = organism(out, name)
    t, f = x["past"], x["future"]
    code = HATCH.format(name=name, show=x["show"], dna=repr([tuple(d) for d in x["dna"]]), tn=t["fires"],
                        tk=t["troubled"], tp=t["troubled"] / max(1, t["fires"]), fn=f["fires"], fk=f["troubled"],
                        fp=f["troubled"] / max(1, f["fires"]), base=out["base"]["future"], temper=x["temper"],
                        horizon=out["args"].get("horizon", 8), fix=FIX.pattern)
    p = HERE / "births" / f"{name}.py"
    p.parent.mkdir(exist_ok=True)
    p.write_text(code, encoding="utf-8")
    print(f"hatched {p.relative_to(ROOT).as_posix()}  ({x['show']})")
    return p


def atoms_cmd(args: dict) -> None:
    soup, events, troubled = setup(args)
    rows = []
    for a in soup.names:
        for neg in (False, True):
            n, k, lift = soup.judge(((neg, a),))
            tn, tk, tl = soup.judge(((neg, a),), "test")
            if n >= 12:
                rows.append((lift, ("NOT " if neg else "") + a, n, k, tn, tk, tl))
    rows.sort(reverse=True)
    top = int(args.get("top", 30))
    print(f"{len(soup.pool)} atoms; base past {soup.base_train:.1%}, future {soup.base_test:.1%}. "
          f"Top {top} alone (fires/fixed/lift lb):")
    for lift, a, n, k, tn, tk, tl in rows[:top]:
        print(f"  {a:30} past {n:5}/{k:<5}{lift:5.2f}   future {tn:5}/{tk:<5}{tl:5.2f}")


def selftest() -> int:
    bad = []
    if abs(wilson_lb(50, 100) - 0.4038) > 0.001:
        bad.append(f"wilson_lb {wilson_lb(50, 100)}")
    commits = [{"sha": f"{i:040d}", "at": 0, "msg": "fix a" if i % 5 == 4 else "add b",
                "files": [("a/x.py", 1, 0)] + ([("b/y.md", 2, 1)] if i % 2 else [])} for i in range(60)]
    events, troubled = world(commits, 3)
    if not events or not any(troubled):
        bad.append("world: no trouble seen")
    if any(ev["born"] for ev in events[2:] if ev["file"] == "a/x.py"):
        bad.append("born twice")
    pool = atoms(events, ["x"])
    if "path~x" not in pool:
        bad.append(f"feed atom missing: {sorted(pool)[:8]}")
    n = len(events)
    train = (1 << (n // 2)) - 1
    soup = Soup(pool, sum(1 << k for k, t in enumerate(troubled) if t), train, ((1 << n) - 1) ^ train,
                random.Random(3))
    heads, log = soup.boil(40, 2, 5, quiet=True)
    if len(log) != 5:
        bad.append("boil log")
    o = soup.spawn()
    if soup.norm(o) != o or not 1 <= len(o) <= 3:
        bad.append(f"spawn {o}")
    for p in bad:
        print("  -", p)
    print("PRIMORDIAL OK" if not bad else "PRIMORDIAL FAILED")
    return 1 if bad else 0


def parse(argv: list[str]) -> tuple[list[str], dict]:
    pos, opts, i = [], {}, 0
    while i < len(argv):
        a = argv[i]
        if a.startswith("--"):
            if i + 1 < len(argv) and not argv[i + 1].startswith("--"):
                opts[a[2:]] = argv[i + 1]
                i += 1
            else:
                opts[a[2:]] = True
        else:
            pos.append(a)
        i += 1
    return pos, opts


def main(argv: list[str]) -> int:
    pos, opts = parse(argv)
    if opts.get("selftest"):
        return selftest()
    cmd = pos[0] if pos else "run"
    if cmd == "run":
        run(opts)
    elif cmd == "atoms":
        atoms_cmd(opts)
    elif cmd == "bestiary":
        bestiary(latest(pos[1] if len(pos) > 1 else None))
    elif cmd == "probe":
        probe(pos[1], pos[2] if len(pos) > 2 else None)
    elif cmd == "hatch":
        hatch(pos[1], pos[2] if len(pos) > 2 else None)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
