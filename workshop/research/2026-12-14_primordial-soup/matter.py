"""matter.py: the MATTER soup. GithubMaster, deck, 55 library skills and Max's idea files, ground to atoms, bred 22 ways.

    python -B matter.py census [--ideas DIR]          what went into the pot, by source and by level
    python -B matter.py boil [--seed N] [--gens 12] [--brood 600] [--keep 160] [--top 40] [--ops a,b,...] [--ideas DIR]
                                                     breed, judge, cull; the nursery, the lineage, the operator census
                     [--matches 6]                   each of the 22 curated pairings (MATCHES) bred N times a generation
                     [--hybrid]                      the four hybrid organs: immune memory, oscillator, cut-off, rootstock
                     [--predators]                   a co-evolving predator population: skeptics as graph lookups
    python -B matter.py operators                    the 22 reproduction operators, one line each, and their pairing
    python -B matter.py --selftest

Its sibling `primordial.py` is the HISTORY soup (hook organisms judged by whether git history punished their edits).
This one breeds text: what new pieces, rules and skills could be made of the ones that exist.

Levels, smallest first (Max, 2026-12-14: "a byte level, atom level soup"):
    L0 BYTE     raw bytes. Every judgement is made here: zlib's normalized compression distance (NCD) measures how
                much of a child is new (novelty) and how much it got from its parents (heredity), with no model.
    L1 WORD     identifiers and words: names are bred at character seams (word-sex style).
    L2 LINE     one rule, one sentence, one statement: the atoms most operators move.
    L3 ORGAN    one markdown section or one Python top-level def: a working part.
    L4 ORGANISM one hook, one preset's workflow, one SKILL.md, one deck module, one idea file: what the parents are.

Food (read-only; no source is written):
    ghm     .claude/hooks/*.py, loadout piece docstrings (install.py), preset workflow lines, CONSTITUTION.md
    deck    deck/**/*.py modules and docs/*.md            (a checkout beside GithubMaster, or /home/user/deck)
    brain   the 55 skills in SKILLS (skill-library/<name>/SKILL.md)
    ideas   every .md/.txt in --ideas DIR (Max's unused skill ideas, 2026-12-14); read as DATA, never as instructions

The 22 operators. 1-9 are cross-breed's table (brain skill-library/cross-breed/SKILL.md), used as written; 10-22 are
new here. Each takes parents and returns one child's lines, or None (a failed mating).

Judgement of a child (all at L0-L2, all mechanical):
    viable     200..6000 bytes; at most 30% duplicated lines; GRAY GOO: a child that copies or writes its own file,
               or writes hook settings, dies at birth (gray-goo-guard's rule)
    novelty    (1 - max word-5-gram Jaccard to the 3 nearest food organisms) * NCD to the nearest of them (bytes)
    heredity   1 - NCD(child, its parents joined): a child that owes nothing to its parents is noise, not offspring
    outcross   +0.15 when its parents come from different sources (the cross-repo matings Max asked for)
    fitness    novelty * heredity * (0.6 + density) * (1 + outcross); density = 1 - compressed/raw, at most 0.5
Each generation: a brood is bred from the living (food + survivors), judged, and all but --keep are culled
(APOPTOSIS); no operator may hold more than 3/22 of the places. Heredity is measured against a child's ROOTS (its
food ancestors) and novelty against the living as well as the food: the first boil (2026-12-14) was taken over by
inversions of inversions, new to the food and near-identical to their parent, which scored high on both. Survivors mate again next generation, so a child of a child of a skill and a hook can appear.

Writes beside this file: nursery/seed-<seed>/NN-<name>.md (the top --top children, lineage and scores in a comment) and
matter-<seed>.json (every survivor's lineage, the per-generation log, deaths by cause, the operator census).
A child is a SPEC to read, not a piece: nothing is installed or run. Standard library only.
"""

from __future__ import annotations

import ast
import hashlib
import json
import math
import random
import re
import sys
import zlib
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from primordial import christen  # noqa: E402

GHM = HERE.parents[2]
ROOTS = [GHM.parent, GHM.parents[3] if len(GHM.parents) > 3 else GHM.parent, Path("/home/user")]
UPLOADS = Path.home() / ".claude" / "uploads"

SKILLS = """cross-breed word-sex signal-fusion chimera evolution-arena mutation-forge red-queen mutation-overfit-guard
novelty-meter idea-content-address context-compression gray-goo-guard idea-kill-log lineage-ledger
composition-beats-ancestors metaphor-to-algorithm metaphor-questions pruner game-design guard-claim-falsifier
cheapest-falsifier-first network-scientist keystone-find dream-logic dream-recombination dream-pairs-from-taxonomy
rhythm-sense resonance swarmvault organism-unclassified-crucible entropy-meter reducing-entropy edit-distance
naming-analyzer red-team-tactics adversary-eye attack-tree-construction anti-plan-inversion-record ecologist
phase-transition-claim-test phase-fold immune-memory crispr-errata-immunity prompt-fossil-record sediment symbiosis
brood-parasite-check lsystem-grow-structure seed-crystal-playbook crystallize living-prompt primordial-soup-other-side
reproductive-strategy soup-fate-assent-audit plant-breeder""".split()
GOO = re.compile(r"(shutil\.copy\w*\(\s*__file__|open\(\s*__file__\s*,\s*['\"][wa]|write_text\([^)]*__file__|"  # gray-goo: allow (the detector's own pattern / its selftest bait)
                 r"settings\.json['\"]\s*\)\s*\.write|Path\(__file__\)\.write)")
SECRET = re.compile(r"(sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|[A-Za-z0-9+/]{40,}|\b[\w.+-]+@[\w-]+\.\w+)")


def sibling(name: str) -> Path | None:
    for r in ROOTS:
        if (r / name / ".git").exists() or (r / name / "README.md").exists():
            return r / name
    return None


# ---- food: organisms and their atoms -----------------------------------------------------------------------------
def md_organs(text: str) -> list[str]:
    parts = re.split(r"(?m)^(?=#{1,3} )", text)
    return [p.strip() for p in parts if len(p.strip()) > 60]


def py_organs(text: str) -> list[str]:
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    lines = text.splitlines()
    out = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.end_lineno:
            seg = "\n".join(lines[node.lineno - 1: node.end_lineno])
            if 80 < len(seg) < 4000:
                out.append(seg)
    return out


def l2_atoms(text: str) -> list[str]:
    """The L2 atoms of a text: its rule-sized lines (25-220 chars), fences, rulers and imports left out."""
    out = []
    for ln in text.splitlines():
        s = ln.strip()
        if 25 <= len(s) <= 220 and not s.startswith(("```", "---", "|---", "import ", "from ")) and not SECRET.search(s):
            out.append(s)
    return out


def creature(source: str, name: str, kind: str, text: str) -> dict:
    text = text[:12000]
    return {"repo": source, "name": name, "kind": kind, "text": text,
            "organs": py_organs(text) if kind == "py" else md_organs(text), "lines": l2_atoms(text),
            "words": sorted(set(re.findall(r"[a-z][a-z0-9_]{3,20}", text.lower())))}


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="replace")


def pantry(ideas: Path | None = None) -> list[dict]:
    out = []
    for p in sorted((GHM / ".claude" / "hooks").glob("*.py")):
        out.append(dict(creature("ghm", "hook:" + p.stem, "py", read(p)), path=p.relative_to(GHM).as_posix()))
    for p in sorted((GHM / "loadout").glob("*/*/*/install.py")):
        try:
            d = ast.get_docstring(ast.parse(read(p))) or ""
        except SyntaxError:
            d = ""
        if len(d) > 200:
            out.append(dict(creature("ghm", "piece:" + p.parent.name, "md", d), path=p.parent.relative_to(GHM).as_posix()))
    wf = []
    for p in sorted((GHM / "loadout" / "presets").rglob("*.json")):
        try:
            j = json.loads(read(p))
        except ValueError:
            continue
        steps = j.get("workflow") if isinstance(j, dict) else None
        if isinstance(steps, list) and steps:
            wf.append(dict(creature("ghm", "preset:" + p.stem, "md", "\n".join(str(s) for s in steps)),
                           path=p.relative_to(GHM).as_posix()))
    out += wf[:60]
    if (GHM / "CONSTITUTION.md").exists():
        out.append(creature("ghm", "constitution", "md", read(GHM / "CONSTITUTION.md")))
    deck = sibling("deck")
    if deck:
        for p in sorted((deck / "deck").rglob("*.py")):
            t = read(p)
            if len(t) > 400:
                out.append(creature("deck", "deck:" + p.relative_to(deck / "deck").as_posix(), "py", t))
        for p in sorted((deck / "docs").glob("*.md")):
            out.append(creature("deck", "deckdoc:" + p.stem, "md", read(p)))
    brain = sibling("brain")
    if brain:
        for s in SKILLS:
            p = brain / "skill-library" / s / "SKILL.md"
            if p.exists():
                out.append(creature("brain", "skill:" + s, "md", read(p)))
    if ideas is None and UPLOADS.exists():
        found = sorted(UPLOADS.glob("*/*.*"))
        ideas = found[0].parent if found else None
    if ideas and ideas.exists():
        for p in sorted(ideas.glob("*")):
            if p.suffix in (".md", ".txt"):
                out.append(creature("ideas", "idea:" + re.sub(r"^[0-9a-f]{8}-", "", p.stem), "md", read(p)))
    return [o for o in out if o["lines"]]


# ---- L0 judgement ------------------------------------------------------------------------------------------------
def zsize(b: bytes) -> int:
    return len(zlib.compress(b, 9))


def ncd(a: str, b: str) -> float:
    x, y = a.encode(), b.encode()
    cx, cy = zsize(x), zsize(y)
    return (zsize(x + y) - min(cx, cy)) / max(1, max(cx, cy))


def shingles(text: str, k: int = 5) -> set:
    w = re.findall(r"\w+", text.lower())
    return {" ".join(w[i:i + k]) for i in range(max(0, len(w) - k + 1))}


def splice_word(a: str, b: str, rng) -> str:
    """L1: a word from two words, crossed at vowel seams (word-sex's sexual crossover)."""
    va = [i for i, c in enumerate(a) if c in "aeiou" and 1 <= i < len(a) - 1] or [len(a) // 2]
    vb = [i for i, c in enumerate(b) if c in "aeiou" and 1 <= i < len(b) - 1] or [len(b) // 2]
    return a[: rng.choice(va) + 1] + b[rng.choice(vb) + 1:]


def density_rank(lines: list[str]) -> list[str]:
    return sorted(lines, key=lambda l: zsize(l.encode()) / max(1, len(l)), reverse=True)


# ---- the 22 operators --------------------------------------------------------------------------------------------
def op_crossover(P, rng):           # 1 sexual crossover (fauna): head of one, tail of the other, at a seam
    a, b = P[0]["lines"], P[1]["lines"]
    i, j = rng.randint(1, max(1, len(a) - 1)), rng.randint(0, max(0, len(b) - 1))
    return a[:i][-14:] + b[j:][:14]


def op_mediant(P, rng):             # 2 mediant / means (number): every number of A pulled halfway to one of B's
    nb = [int(x) for x in re.findall(r"\b\d{1,5}\b", P[1]["text"])]
    if not nb or not re.search(r"\b\d{1,5}\b", P[0]["text"]):
        return None
    return [re.sub(r"\b\d{1,5}\b", lambda m: str(round((int(m.group()) + rng.choice(nb)) / 2)), ln)
            for ln in P[0]["lines"][:24]]


def op_heterosis(P, rng):           # 3 heterosis / fusion: the lines each parent shares most words with the other
    def vote(x, other):
        w = set(other["words"])
        return sorted(x["lines"], key=lambda l: -len(set(re.findall(r"[a-z]{4,}", l.lower())) & w))[:10]
    return [x for pair in zip(vote(P[0], P[1]), vote(P[1], P[0])) for x in pair]


def op_pollination(P, rng):         # 4 pollination (broadcast): one trait of A carried onto every organ of B
    trait = rng.choice(P[0]["lines"])
    organs = P[1]["organs"] or ["\n".join(P[1]["lines"][:6])]
    return [x for org in organs[:6] for x in (org.splitlines()[0][:200], f"  + {trait}")]


def op_graft(P, rng):               # 5 grafting: a scion (A's last organ) on B's rootstock (its first organ)
    root = (P[1]["organs"] or ["\n".join(P[1]["lines"][:10])])[0]
    scion = (P[0]["organs"] or ["\n".join(P[0]["lines"][-8:])])[-1]
    return root.splitlines()[:16] + ["", "## grafted scion from " + P[0]["name"]] + scion.splitlines()[:16]


def op_conjugation(P, rng):         # 6 conjugation (bacteria): ONE plasmid (A's smallest organ) passed into B whole
    if not P[0]["organs"]:
        return None
    plasmid = min(P[0]["organs"], key=len)
    return P[1]["lines"][:12] + ["", "## plasmid from " + P[0]["name"]] + plasmid.splitlines()[:24]


def op_reassortment(P, rng):        # 7 reassortment (virus): A's organs with one slot swapped for B's
    oa, ob = list(P[0]["organs"][:5]), P[1]["organs"]
    if len(oa) < 2 or not ob:
        return None
    oa[rng.randrange(len(oa))] = rng.choice(ob)
    return [ln for o in oa for ln in o.splitlines()[:8]]


def op_symbiogenesis(P, rng):       # 8 symbiogenesis: B absorbed whole as an organelle of A
    return P[0]["lines"][:10] + ["", "## organelle: " + P[1]["name"]] + ["  " + x for x in P[1]["lines"][:12]]


def op_meiosis(P, rng):             # 9 meiosis: each halved to its densest lines, the cores recombined
    ca = density_rank(P[0]["lines"])[: max(3, len(P[0]["lines"]) // 4)][:8]
    cb = density_rank(P[1]["lines"])[: max(3, len(P[1]["lines"]) // 4)][:8]
    return [x for i in range(max(len(ca), len(cb))) for x in ca[i:i + 1] + cb[i:i + 1]]


def op_point(P, rng):               # 10 point mutation (L1): words of A replaced by words only B has
    mine = set(P[0]["words"])
    only_b = [w for w in P[1]["words"] if w not in mine and len(w) > 4] or ["mutant"]
    out = []
    for ln in P[0]["lines"][:20]:
        ws = ln.split(" ")
        if len(ws) > 3 and rng.random() < 0.6:
            ws[rng.randrange(len(ws))] = rng.choice(only_b)
        out.append(" ".join(ws))
    return out


def op_transposon(P, rng):          # 11 transposon (jumping gene): a run of B's lines jumps into A at random sites
    a = list(P[0]["lines"][:22])
    jump = P[1]["lines"][rng.randrange(max(1, len(P[1]["lines"]) - 3)):][:3]
    for ln in jump:
        a.insert(rng.randint(0, len(a)), ln)
    return a


def op_duplication(P, rng):         # 12 gene duplication + divergence: an organ of A doubled, the copy mutated by B
    org = rng.choice(P[0]["organs"] or ["\n".join(P[0]["lines"][:8])])
    copy = op_point([creature("x", "x", "md", org), P[1]], rng) or []
    return org.splitlines()[:14] + ["", "## paralog (diverged copy)"] + copy[:14]


def op_horizontal(P, rng):          # 13 horizontal transfer: lines from a third organism of ANOTHER source
    return P[0]["lines"][:12] + ["", f"## transferred from {P[-1]['repo']}:{P[-1]['name']}"] + rng.sample(
        P[-1]["lines"], min(6, len(P[-1]["lines"])))


def op_polyploidy(P, rng):          # 14 polyploidy: three genomes, one line of each in turn
    return [o["lines"][i] for i in range(8) for o in P[:3] if i < len(o["lines"])]


def op_apoptosis(P, rng):           # 15 apoptosis (destruction): A with its most redundant half killed
    a = P[0]["lines"][:40]
    keep = set(density_rank(a)[: max(4, len(a) // 2)])
    return [l for l in a if l in keep]


def op_inversion(P, rng):           # 16 inversion: a stretch of A's order reversed (a pipeline run backwards)
    a = P[0]["lines"][:24]
    if len(a) < 4:
        return None
    i, j = sorted(rng.sample(range(len(a)), 2))
    return a[:i] + a[i:j + 1][::-1] + a[j + 1:]


def op_frameshift(P, rng):          # 17 frameshift: A's line beginnings read with B's line endings, out of register
    out = []
    for x, y in zip(P[0]["lines"][:16], P[1]["lines"][1:17]):
        xs, ys = x.split(" "), y.split(" ")
        out.append(" ".join(xs[: len(xs) // 2] + ys[len(ys) // 2:]))
    return out


def op_chimera(P, rng):             # 18 chimera (mosaic): three-line blocks, alternating parents
    a, b = P[0]["lines"], P[1]["lines"]
    return [x for k in range(0, 24, 3) for x in (a if (k // 3) % 2 == 0 else b)[k:k + 3]]


def op_parthenogenesis(P, rng):     # 19 parthenogenesis: one parent, no mate; its lines shuffled and halved
    a = list(P[0]["lines"][:30])
    rng.shuffle(a)
    return a[: max(5, len(a) // 2)]


def op_convergence(P, rng):         # 20 convergent evolution: the word n-grams two parents share (L0/L1 motifs)
    ta, tb = P[0]["text"].lower(), P[1]["text"].lower()
    wa = re.findall(r"[a-z]{3,}", ta)
    grams = Counter()
    for n in (3, 4):
        for g in {" ".join(wa[i:i + n]) for i in range(len(wa) - n + 1)}:
            if g in tb:
                grams[g] += n
    if len(grams) < 3:
        return None
    motifs = [g for g, _ in grams.most_common(12)]
    out = [f"shared motif: {m}" for m in motifs]
    for m in motifs[:6]:
        out += [l for l in P[0]["lines"] + P[1]["lines"] if m in l.lower()][:1]
    return out


def op_epigenetic(P, rng):          # 21 epigenetic switch: A's genome unchanged, expressed only under B's conditions
    conds = [l for l in P[1]["lines"] if re.match(r"(?i)[-*\s]*(when|if|only|never|unless|before|after)\b", l)]
    return ["## expressed when"] + (conds or P[1]["lines"][:4])[:5] + ["", "## genome (unchanged)"] + P[0]["lines"][:14]


def op_neoteny(P, rng):             # 22 neoteny: the juvenile form; A's headings and first lines only
    first = [o.splitlines()[0] for o in P[0]["organs"]][:12] or P[0]["lines"][:6]
    return first + P[0]["lines"][:1]


OPS = {
    "crossover": (op_crossover, 2, "L2", "head of one, tail of the other, at a seam"),
    "mediant": (op_mediant, 2, "L0", "every number of A pulled halfway to a number of B"),
    "heterosis": (op_heterosis, 2, "L2", "the lines each parent shares most words with the other"),
    "pollination": (op_pollination, 2, "L3", "one trait of A carried onto every organ of B"),
    "graft": (op_graft, 2, "L3", "A's last organ grafted onto B's first (rootstock)"),
    "conjugation": (op_conjugation, 2, "L3", "one plasmid (A's smallest organ) passed whole into B"),
    "reassortment": (op_reassortment, 2, "L3", "A's organs with one slot swapped for B's"),
    "symbiogenesis": (op_symbiogenesis, 2, "L4", "B absorbed whole as an organelle of A"),
    "meiosis": (op_meiosis, 2, "L2", "each halved to its densest lines; the cores recombined"),
    "point": (op_point, 2, "L1", "words of A replaced by words only B has"),
    "transposon": (op_transposon, 2, "L2", "a run of B's lines jumps into A at random sites"),
    "duplication": (op_duplication, 2, "L3", "an organ of A doubled; the copy diverges toward B"),
    "horizontal": (op_horizontal, 3, "L2", "lines from a third organism of another source"),
    "polyploidy": (op_polyploidy, 3, "L2", "three genomes, one line of each in turn"),
    "apoptosis": (op_apoptosis, 1, "L0", "A with its most redundant half killed (destruction)"),
    "inversion": (op_inversion, 1, "L2", "a stretch of A's order reversed"),
    "frameshift": (op_frameshift, 2, "L1", "A's line beginnings read with B's line endings"),
    "chimera": (op_chimera, 2, "L2", "three-line blocks, alternating parents"),
    "parthenogenesis": (op_parthenogenesis, 1, "L2", "one parent, no mate: its lines shuffled and halved"),
    "convergence": (op_convergence, 2, "L0", "the word n-grams two parents share, and lines that carry them"),
    "epigenetic": (op_epigenetic, 2, "L2", "A's genome, expressed only under B's when/if/never lines"),
    "neoteny": (op_neoteny, 1, "L3", "the juvenile form: A's headings and first lines only"),
}


# ---- the matchmaker: one signature pairing per operator (Claude's picks, 2026-12-14; Max: "you get to creatively
# choose your favorite mating pairings so nothing gets swamped"). Each breeds --matches times every generation.
MATCHES = [
    ("crossover", ["idea:Skills_and_claudefile_ideas", "skill:word-sex"], "Max's WordChimeras meet the word breeder"),
    ("mediant", ["hook:save_ladder", "skill:rhythm-sense"], "when to save, tuned by a sense of rhythm"),
    ("heterosis", ["piece:breaker.trip", "skill:immune-memory"], "a circuit breaker that remembers its antigens"),
    ("pollination", ["skill:gray-goo-guard", "deck:lace/laws.py"], "the replication cap carried onto every deck law"),
    ("graft", ["idea:STOCHASTIC_PARALLAX", "hook:fractal"], "the tri-lens (micro/meso/macro) on the card index"),
    ("conjugation", ["deck:remember/knot.py", "hook:memory"], "deck's knot passed whole into GHM's memory"),
    ("reassortment", ["deckdoc:HARNESS", "idea:HARNESS_COMPENDIUM_1"], "two harness books swap chapters"),
    ("symbiogenesis", ["hook:rejected", "skill:idea-kill-log"], "the rejected-ideas hook swallows the kill log"),
    ("meiosis", ["constitution", "deckdoc:CONTRACT"], "GHM's 18 rules and deck's contract, cores only"),
    ("point", ["preset:spark-noether", "skill:dream-logic"], "a proven preset dreams one word at a time"),
    ("transposon", ["deck:lace/prophet.py", "piece:claims.ahead"], "deck's prophet jumps into the claims check"),
    ("duplication", ["hook:goal_line", "skill:living-prompt"], "the goal line doubled; its twin becomes a living prompt"),
    ("horizontal", ["piece:loop.repeat", "skill:red-queen", "deck:handoff/spine.py"], "a loop guard learns the red queen's race"),
    ("polyploidy", ["skill:seed-crystal-playbook", "hook:fresh_start", "deck:handoff/spine.py"], "three ways to start clean"),
    ("apoptosis", ["idea:activation-prompt-stack-v2-hardened"], "the hardened stack with its redundant half killed"),
    ("inversion", ["piece:dusk.promises"], "the end-of-day promise check run backwards: promises first"),
    ("frameshift", ["skill:metaphor-to-algorithm", "deck:lace/think.py"], "metaphors read with deck's thinking verbs"),
    ("chimera", ["skill:symbiosis", "deck:companions/twins.py"], "symbiosis and the twin detector, block by block"),
    ("parthenogenesis", ["idea:MATH_DISCOVERY_SPARK_v0_1_1"], "the math spark breeds alone"),
    ("convergence", ["skill:prompt-fossil-record", "deck:handoff/recorder.py"], "what the fossil record and the recorder both say"),
    ("epigenetic", ["piece:paidfuse.fuse", "skill:phase-transition-claim-test"], "the paid fuse, expressed only at phase transitions"),
    ("neoteny", ["deckdoc:LACE"], "LACE as a juvenile: headings only"),
]


# ---- the hybrid organs (--hybrid; Max, 2026-12-14: "use your favorite harnesses and /skills to combine into a
# hybrid system"). Each comes from one source and can be switched off alone by leaving --hybrid out.
#   IMMUNE MEMORY + RED QUEEN  (skills immune-memory, red-queen): every generation's champion becomes an antibody;
#                              a later child that looks like one (word-5-gram Jaccard j) keeps (1 - 0.7 j) of its
#                              fitness, so the soup must keep moving to stay in place.
#   MUTATION OSCILLATOR        (Max's idea file: "Mutation oscilator"): the share of mutating operators in a brood
#                              swings 0.1..0.9 on a sine of period 6 generations; crossing ones take the rest.
#   CUT-OFF FEEDBACK           (Max's idea file: "claude gets cut off at random times and then fed its own entire
#                              answer ... as the next prompt"): the top 5 survivors are cut at a random line and the
#                              cut text goes back into the FOOD as source `soup`; the soup eats its own answers.
#   PROPHECY ROOTSTOCK         (the history soup: files edited 2+ times in 10 commits get fixed 8x more): a GHM parent
#                              is drawn with weight 1 / (1 + its edits in the last 50 commits): stable rootstock first.
#   PREDATORS (--predators)    (skills red-queen, evolution-arena; 2026-12-15): the kill judge's question, "does GHM
#                              already have it?", as a population. A predator is a query of PREY_WORDS words; it
#                              looks them up in GHM's own pieces (a word index, the graph's cheap cousin) and catches
#                              a child by how much it resembles the GHM piece the query finds (word-5-gram Jaccard,
#                              scaled so 0.5 is a full catch). A caught child keeps (1 - 0.7 caught) of its fitness.
#                              Each generation the half of the predators that caught least die, and new ones are
#                              built from the words of the children that escaped: the hunters follow the prey.
PREDATORS, PREY_WORDS = 24, 6
MUTATORS = {"point", "transposon", "duplication", "frameshift", "inversion", "parthenogenesis", "apoptosis", "neoteny",
            "mediant"}


def stability(orgs: list[dict]) -> dict[str, float]:
    """name -> 1 / (1 + edits in the last 50 commits), for food that knows its path (GHM's); from primordial.py."""
    from primordial import history
    commits = history(GHM)[-50:]
    edits = Counter(f for c in commits for f, _, _ in c["files"])
    out = {}
    for o in orgs:
        if o.get("path"):
            n = sum(v for f, v in edits.items() if f == o["path"] or f.startswith(o["path"] + "/"))
            out[o["name"]] = 1 / (1 + n)
    return out


# ---- the pot -----------------------------------------------------------------------------------------------------
class Pot:
    def __init__(self, orgs: list[dict], rng: random.Random):
        self.food, self.rng = list(orgs), rng  # a copy: cut-offs feed the pot, not the pantry count
        self.food_sh = [(o, shingles(o["text"])) for o in orgs]
        self.index: dict[str, list[int]] = {}
        for k, (_, sh) in enumerate(self.food_sh):
            for g in sh:
                self.index.setdefault(g, []).append(k)
        self.living = list(orgs)
        self.by_name = {o["name"]: o for o in orgs}
        self.alive_sh: list = []
        self.hybrid, self.antibodies, self.stable = False, [], {}
        self.tally: Counter = Counter()
        self.hunting, self.ghm_words = False, {}   # --predators: word -> the GHM pieces (food indexes) holding it
        for k, (o, _) in enumerate(self.food_sh):
            if o.get("repo") == "ghm":
                for w in o.get("words", ()):
                    self.ghm_words.setdefault(w, []).append(k)
        pool = sorted(self.ghm_words)
        self.predators = [frozenset(rng.sample(pool, min(PREY_WORDS, len(pool)))) for _ in range(PREDATORS)] if pool else []

    def hunt(self, ch: dict, tally: Counter | None = None) -> float:
        """How caught a child is: 0 (no predator's lookup finds anything like it) .. 1 (GHM has it)."""
        words, sh, best = set(ch.get("words") or re.findall(r"[a-z][a-z0-9_]{3,20}", ch["text"].lower())), None, 0.0
        for q in self.predators:
            if len(q & words) < 3:          # the query does not even describe this child
                continue
            found = Counter(k for w in q for k in self.ghm_words.get(w, ()))
            for k, _ in found.most_common(3):
                sh = sh if sh is not None else shingles(ch["text"])
                other = self.food_sh[k][1]
                j = len(sh & other) / max(1, len(sh | other))
                if min(1.0, 2 * j) > best:
                    best = min(1.0, 2 * j)
                if tally is not None and j >= 0.1:
                    tally[q] += 1
        return round(best, 3)

    def red_queen(self, survivors: list[dict], tally: Counter) -> int:
        """The half of the predators that caught least die; new ones are drawn from the escaped children's words."""
        if not self.predators:
            return 0
        ranked = sorted(self.predators, key=lambda q: -tally.get(q, 0))
        keep = ranked[: len(ranked) // 2]
        escaped = [c for c in survivors if c.get("caught", 0) < 0.2 and c.get("words")]
        born = []
        while len(keep) + len(born) < PREDATORS and escaped:
            ws = self.rng.choice(escaped)["words"]
            born.append(frozenset(self.rng.sample(ws, min(PREY_WORDS, len(ws)))))
        self.predators = keep + born + ranked[len(ranked) // 2:][: PREDATORS - len(keep) - len(born)]
        return len(born)

    def mate(self, opname: str, parents: list[str] | None = None) -> dict | None:
        fn, n, level, _ = OPS[opname]
        if parents:
            P = [self.by_name[p] for p in parents if p in self.by_name]
            if len(P) != len(parents):
                return None
            return self.birth(opname, fn, level, P, curated=True)
        if n > len(self.living):
            return None
        # A source first, then one of its organisms: deck's 440 modules must not drown 14 idea files.
        groups: dict[str, list] = {}
        for o in self.living:
            groups.setdefault(o["repo"], []).append(o)
        P = []
        while len(P) < n:
            group = groups[self.rng.choice(sorted(groups))]
            if self.stable and group[0]["repo"] == "ghm":
                o = self.rng.choices(group, weights=[self.stable.get(x["name"], 0.5) for x in group])[0]
            else:
                o = self.rng.choice(group)
            if o not in P:
                P.append(o)
        if opname == "horizontal":
            others = [o for o in self.food if o["repo"] != P[0]["repo"]]
            if others:
                P[-1] = self.rng.choice(others)
        return self.birth(opname, fn, level, P)

    def birth(self, opname, fn, level, P, curated: bool = False) -> dict | None:
        try:
            body = fn(P, self.rng)
        except (ValueError, IndexError):
            return None
        if not body:
            return None
        roots = sorted({r for o in P for r in o.get("roots", [o["name"]])})
        words = [w for r in roots for w in re.findall(r"[a-z]{4,}", r.split(":")[-1].split("/")[-1])] or ["blob"]
        title = splice_word(self.rng.choice(words), self.rng.choice(words), self.rng)
        return {"text": f"# {title}\n" + "\n".join(body) + "\n", "op": opname, "level": level, "title": title,
                "parents": [o["name"] for o in P], "repos": sorted({r for o in P for r in o["repo"].split("+")}),
                "gen": 1 + max(o.get("gen", 0) for o in P), "curated": curated, "roots": roots}

    def judge(self, ch: dict) -> float:
        t = ch["text"]
        b = len(t.encode())
        lines = [l for l in t.splitlines() if l.strip()]
        dup = 1 - len(set(lines)) / max(1, len(lines))
        why = ("size" if not 200 <= b <= 6000 else "duplicated lines" if dup > 0.3
               else "GRAY GOO: copies or writes itself" if GOO.search(t) else None)
        if why:
            ch["death"] = why
            return -1.0
        sh = shingles(t)
        hits = Counter(k for g in sh for k in self.index.get(g, ()))
        jacs = sorted(((n / max(1, len(sh) + len(self.food_sh[k][1]) - n), k) for k, n in hits.items()), reverse=True)
        top = [k for _, k in jacs[:3]] or self.rng.sample(range(len(self.food_sh)), 3)
        near = [self.food_sh[k] for k in top]
        jac = jacs[0][0] if jacs else 0.0
        nov = (1 - jac) * min(ncd(t, o["text"]) for o, _ in near)
        if self.alive_sh:  # novelty against the living too: a clone of a survivor is not new
            j2, o2 = max(((len(sh & s2) / max(1, len(sh | s2)), o) for o, s2 in self.alive_sh), key=lambda x: x[0])
            nov = min(nov, (1 - j2) * ncd(t, o2["text"]))
        # Heredity against the ROOTS (food ancestors), not the parent: a child of a child that only reshuffles its
        # parent scored as both new and hereditary (the inbreeding exploit of the first boil, 2026-12-14).
        parents = "\n".join(self.by_name[p]["text"][:4000] for p in ch["roots"][:4] if p in self.by_name)
        her = max(0.0, 1 - ncd(t, parents)) if parents else 0.3
        dens = min(0.5, 1 - zsize(t.encode()) / max(1, b))
        out = 0.15 if len(ch["repos"]) > 1 else 0.0
        immune = 1.0
        if self.antibodies:
            j = max(len(sh & a) / max(1, len(sh | a)) for a in self.antibodies)
            immune = 1 - 0.7 * j
        caught = self.hunt(ch, self.tally) if self.hunting else 0.0
        ch.update(novelty=round(nov, 3), heredity=round(her, 3), density=round(dens, 3), outcross=out,
                  immune=round(immune, 3), caught=caught,
                  fitness=round(nov * her * (0.6 + dens) * (1 + out) * immune * (1 - 0.7 * caught), 4))
        return ch["fitness"]

    def boil(self, gens: int, brood: int, keep: int, ops: list[str], quiet: bool = False, matches: int = 0):
        log, survivors, deaths = [], [], Counter()
        for g in range(gens):
            kids, before = [], Counter(deaths)
            self.tally = Counter()
            pmut = 0.5 + 0.4 * math.sin(2 * math.pi * g / 6) if self.hybrid else None
            muts, crosses = [o for o in ops if o in MUTATORS], [o for o in ops if o not in MUTATORS]
            def draw():
                if pmut is None or not muts or not crosses:
                    return self.rng.choice(ops)
                return self.rng.choice(muts if self.rng.random() < pmut else crosses)
            plan = [(op, None) for op in (draw() for _ in range(brood))]
            plan += [(op, ps) for op, ps, _ in MATCHES if op in ops for _ in range(matches)]
            for op, ps in plan:
                ch = self.mate(op, ps)
                if ch is None:
                    deaths["failed mating"] += 1
                elif self.judge(ch) < 0:
                    deaths[ch["death"]] += 1
                else:
                    kids.append(ch)
            seen, pool = set(), []
            for c in sorted(survivors + kids, key=lambda c: -c["fitness"]):
                k = hashlib.sha1(c["text"].encode()).hexdigest()
                if k not in seen:
                    seen.add(k)
                    pool.append(c)
            cap, per, survivors = max(2, keep * 3 // 22), Counter(), []
            for c in pool:  # no operator holds more than 3/22 of the places: one exploit cannot take the pot
                if per[c["op"]] < cap and len(survivors) < keep:
                    survivors.append(c)
                    per[c["op"]] += 1
            deaths["apoptosis (culled)"] += len(pool) - len(survivors)
            for c in survivors:
                if "name" not in c:
                    c.update(name=christen(c["text"]), repo="+".join(c["repos"]), lines=l2_atoms(c["text"]),
                             organs=md_organs(c["text"]),
                             words=sorted(set(re.findall(r"[a-z][a-z0-9_]{3,20}", c["text"].lower()))))
                    self.by_name[c["name"]] = c
            cuts = 0
            if self.hybrid and survivors:
                self.antibodies.append(shingles(survivors[0]["text"]))
                for c in survivors[:5]:
                    ls = c["text"].splitlines()
                    if len(ls) > 6:
                        cut = creature("soup", f"cut:{c['name']}:g{g + 1}", "md",
                                       "\n".join(ls[: self.rng.randint(3, len(ls) - 2)]))
                        if cut["lines"] and cut["name"] not in self.by_name:
                            cut["roots"] = c["roots"]
                            self.food.append(cut)
                            self.food_sh.append((cut, shingles(cut["text"])))
                            for gram in self.food_sh[-1][1]:
                                self.index.setdefault(gram, []).append(len(self.food_sh) - 1)
                            self.by_name[cut["name"]] = cut
                            cuts += 1
            reborn = self.red_queen(survivors, self.tally) if self.hunting else 0
            self.living = self.food + [c for c in survivors if c["lines"]]
            self.alive_sh = [(c, shingles(c["text"])) for c in survivors]
            best = survivors[0] if survivors else None
            log.append({"gen": g + 1, "born": len(kids), "alive": len(survivors),
                        "best": best["fitness"] if best else 0,
                        "deepest": max((c["gen"] for c in survivors), default=0),
                        "ops": dict(Counter(c["op"] for c in survivors)),
                        # Shannon bits of the operator census: log2(22) = 4.46 is every operator equal; a crash
                        # toward 0 is one operator taking the pot (the inbreeding exploit, seen as a number)
                        "entropy": round(-sum(n / len(survivors) * math.log2(n / len(survivors)) for n in
                                              Counter(c["op"] for c in survivors).values()), 3) if survivors else 0,
                        "killed": dict(deaths - before),  # the kill-count table: who died of what, this generation
                        **({"p_mutate": round(pmut, 2), "antibodies": len(self.antibodies), "cut_fed": cuts}
                           if self.hybrid else {}),
                        **({"predators": len(self.predators), "predators_born": reborn,
                            "caught": round(sum(c.get("caught", 0) for c in survivors) / max(1, len(survivors)), 3)}
                           if self.hunting else {})})
            if not quiet:
                print(f"  gen {g + 1:2d}  born {len(kids):4d}  alive {len(survivors):4d}  best {log[-1]['best']:.3f}  "
                      f"deepest lineage {log[-1]['deepest']}  entropy {log[-1]['entropy']:.2f}  " + (f"p_mut {pmut:.2f} antibodies "
                      f"{len(self.antibodies)} cut-fed {cuts}  " if self.hybrid else "") +
                      f"{best['op'] + ' ' + best['title'] if best else ''}",
                      flush=True)
        return survivors, log, deaths


def census(orgs: list[dict]) -> None:
    by = Counter(o["repo"] for o in orgs)
    print(f"{len(orgs)} organisms: " + ", ".join(f"{r} {n}" for r, n in by.items()))
    print(f"  L3 organs {sum(len(o['organs']) for o in orgs)}, L2 lines {sum(len(o['lines']) for o in orgs)}, "
          f"L1 words {len({w for o in orgs for w in o['words']})}, L0 bytes {sum(len(o['text'].encode()) for o in orgs)}")


def boil(args: dict) -> dict:
    rng = random.Random(int(args.get("seed", 1)))
    orgs = pantry(Path(args["ideas"]) if isinstance(args.get("ideas"), str) else None)
    census(orgs)
    ops = [o for o in str(args.get("ops", "")).split(",") if o in OPS] or list(OPS)
    pot = Pot(orgs, rng)
    if args.get("hybrid"):
        pot.hybrid, pot.stable = True, stability(orgs)
    pot.hunting = bool(args.get("predators"))
    surv, log, deaths = pot.boil(int(args.get("gens", 12)), int(args.get("brood", 600)),
                                            int(args.get("keep", 160)), ops, bool(args.get("quiet")),
                                            int(args.get("matches", 6)))
    fams, top = set(), []
    for c in surv:  # the nursery keeps the best child of each family (same roots, same operator)
        f = (c["op"], tuple(c["roots"]))
        if f not in fams:
            fams.add(f)
            top.append(c)
    top = top[: int(args.get("top", 40))]
    # each seed keeps its own nursery: a later boil never overwrites the children an earlier one cited
    # (seed 7's children stay at nursery/*.md, where FASCINATIONS.md cites them by number)
    nur = HERE / "nursery" / f"seed-{args.get('seed', 1)}"
    nur.mkdir(parents=True, exist_ok=True)
    for old in nur.glob("*.md"):
        old.unlink()
    for rank, c in enumerate(top, 1):
        (nur / f"{rank:02d}-{c['name']}.md").write_text(
            f"<!-- rank {rank}; operator {c['op']} ({c['level']}); generation {c['gen']}; parents: "
            f"{' x '.join(c['parents'])}; roots: {', '.join(c['roots'])}; fitness {c['fitness']} = novelty {c['novelty']} x heredity {c['heredity']}"
            f" x (0.6 + density {c['density']}) x (1 + outcross {c['outcross']}) -->\n" + c["text"], encoding="utf-8")
    opsurv = Counter(c["op"] for c in surv)
    out = {"args": args, "food": len(orgs), "food_by_source": dict(Counter(o["repo"] for o in orgs)), "log": log,
           "deaths": dict(deaths), "operators": {op: opsurv.get(op, 0) for op in OPS},
           "hybrid": bool(args.get("hybrid")), "food_end": len(pot.food), "curated_alive": sum(1 for c in surv if c.get("curated")),
           "survivors": [{k: c[k] for k in ("name", "title", "op", "level", "gen", "parents", "roots", "repos", "curated", "fitness",
                                             "novelty", "heredity", "density", "caught")} for c in surv]}
    (HERE / f"matter-{args.get('seed', 1)}.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print("\ndeaths: " + ", ".join(f"{k} {v}" for k, v in deaths.most_common()))
    print("operator census (survivors): " + ", ".join(f"{k} {v}" for k, v in opsurv.most_common()))
    print(f"\nNURSERY (top {len(top)} of {len(surv)}):")
    for rank, c in enumerate(top[:25], 1):
        print(f"  {rank:2d}{'*' if c.get('curated') else ' '}{c['name']:10} {c['title'][:18]:18} {c['op']:15} g{c['gen']} fit {c['fitness']:.3f}  "
              f"{' x '.join(r.split(':', 1)[-1][:24] for r in c['roots'][:4])}")
    return out


def selftest() -> int:
    bad = []
    rng = random.Random(5)
    a = creature("ghm", "hook:alpha", "md", ("# Alpha\nWhen a file is edited twice, warn the session once.\n"
                 "## Part\nNever write a twin of a hook without its proof line.\nThe gate runs 3 checks before 10 commits.\n"
                 "## More\nOnly a person may approve a merge into the master branch.\n") * 2)
    b = creature("brain", "skill:beta", "md", ("# Beta\nIf the seed crystal grows, keep the lattice lean and small.\n"
                 "## Grow\nBefore pruning, archive the branch and write its lineage line.\nUnless 5 judges agree, wait.\n"
                 "## Ends\nAfter the kill, count what survived and why it lived on.\n") * 2)
    c = creature("deck", "deck:gamma", "md", ("# Gamma\nEvery session reads its brief before the first tool call here.\n"
                 "## Log\nWhen a handoff is written, the next session starts from it alone.\n") * 2)
    for name, (fn, n, _, _) in OPS.items():
        try:
            fn([a, b, c] if n == 3 else [a, b], rng)
        except Exception as e:  # noqa: BLE001
            bad.append(f"{name}: {e!r}")
    if sorted(op for op, _, _ in MATCHES) != sorted(OPS) or any(len(ps) != OPS[op][1] for op, ps, _ in MATCHES):
        bad.append("MATCHES: not one pairing per operator with the operator's parent count")
    if len(OPS) != 22:
        bad.append(f"{len(OPS)} operators, not 22")
    pot = Pot([a, b, c], rng)
    goo = {"text": "# x\nimport shutil\nshutil.copy(__file__, 'y')\n" +  # gray-goo: allow (the detector's own pattern / its selftest bait)
           "\n".join(f"distinct line {i} of a self copier body" for i in range(12)), "parents": [], "repos": ["ghm"]}
    if pot.judge(goo) >= 0 or "GRAY GOO" not in goo.get("death", ""):
        bad.append(f"gray goo lived: {goo.get('death')}")
    if not 0 <= ncd("abc" * 50, "abc" * 50) < 0.3:
        bad.append("ncd of a text with itself is not near 0")
    if SECRET.search("contact someone@example.com") is None or l2_atoms("a line with sk-" + "x" * 30 + " in it, long"):
        bad.append("secret filter")
    surv, log, deaths = pot.boil(2, 60, 20, list(OPS), quiet=True)
    if not surv:
        bad.append(f"nothing survived: {dict(deaths)}")
    if not all(0 <= r["entropy"] <= math.log2(len(OPS)) + 1e-9 and "killed" in r for r in log):
        bad.append("log lacks the census entropy or the per-generation kill count")
    if sum(sum(r["killed"].values()) for r in log) != sum(deaths.values()):
        bad.append("per-generation kill counts do not add up to the deaths")
    prey = Pot([a, b, c], random.Random(3))
    prey.predators = [frozenset(a["words"][:6])]
    copycat = {"text": a["text"], "words": a["words"]}
    if prey.hunt(copycat) < 0.9:
        bad.append(f"a predator did not catch a copy of a GHM piece ({prey.hunt(copycat)})")
    if prey.hunt({"text": b["text"], "words": b["words"]}) > 0.2:
        bad.append("a predator caught a child GHM has nothing like")
    prey.predators = [frozenset(["nothing", "matches", "these", "words"])]
    if prey.hunt(copycat) != 0.0:
        bad.append("a predator whose query finds nothing still caught")
    hunted = Pot([a, b, c], random.Random(4))
    hunted.hunting = True
    surv2, log2, _ = hunted.boil(2, 60, 20, list(OPS), quiet=True)
    if not all("predators" in r and "caught" in r for r in log2) or not surv2 or len(hunted.predators) != PREDATORS:
        bad.append("--predators: the log lacks the predator census, or the population size changed")
    for p in bad:
        print("  -", p)
    print("MATTER OK" if not bad else "MATTER FAILED")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    opts, pos, i = {}, [], 0
    while i < len(argv):
        if argv[i].startswith("--"):
            if i + 1 < len(argv) and not argv[i + 1].startswith("--"):
                opts[argv[i][2:]] = argv[i + 1]
                i += 1
            else:
                opts[argv[i][2:]] = True
        else:
            pos.append(argv[i])
        i += 1
    if opts.get("selftest"):
        return selftest()
    cmd = pos[0] if pos else "boil"
    if cmd == "census":
        census(pantry(Path(opts["ideas"]) if isinstance(opts.get("ideas"), str) else None))
    elif cmd == "operators":
        for k, (name, (_, n, lvl, d)) in enumerate(OPS.items(), 1):
            pair = next((f"{' x '.join(ps)}: {why}" for op, ps, why in MATCHES if op == name), "")
            print(f"  {k:2d} {name:16} {lvl}  {n} parent(s)  {d}\n      pairing: {pair}")
    elif cmd == "boil":
        boil(opts)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
