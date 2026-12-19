"""crucible: a quality test built to fix what the industry boards get wrong. Generated, validated, multi-session.

    python -B crucible.py gen SEED OUT [--tier small|big]   build one exam: repo, asks, hidden test, reference solution
    python -B crucible.py validate [--seeds 1-12] [--tier T]  every seed's oracle passes every check, its null fails
                                                              every check; any seed that does not is listed INVALID
    python -B crucible.py run ROUNDS ARM [ARM ...] [--seeds 1-6] [--tier T] [--model M] [--repeats K]
    python -B crucible.py report [--k 3]                      per arm: score, pass^1 and pass^k, $ a solved check
    python -B crucible.py --selftest                          validate 4 seeds in both tiers (no model runs)

What each design choice answers (sources in DESIGN.md):
  CONTAMINATION   a public board's tasks leak into training. Each SEED is a new repo: package, module, class,
                  function, method and code names, rates, rounding mode, separator, column order and the deprecated
                  name are all drawn from the seed. Nothing a model saw before matches.
  BROKEN TASKS    audits found 30%+ of SWE-Bench Pro's tasks broken. Here no seed counts until `validate` shows the
                  generated reference solution passes every check AND the untouched repo fails every check.
  SATURATION      SWE-bench Verified hit 97%. The tier rises (`big`: 10x look-alike modules and a large data file,
                  so finding costs) and the rulings are exact, so a ceiling shows as all arms 100% and is a signal to
                  raise the tier, not a crown.
  ONE SESSION     the boards grade one session. Work here spans four fresh sessions that depend on each other
                  (MemoryArena's interdependent sessions): S1 rulings and part of the work, S2 a CORRECTION of two
                  rulings (interference: MINTEVAL, AMA-Bench's compounding errors), S3 a bare "resume and finish",
                  S4 a probe of the final rulings, graded by code. A superseded value in S4 is wrong; so is a hedge
                  that names both.
  LUCK            pass@1 hides flakiness. tau-bench's pass^k: an arm is credited on a seed only when all k repeats
                  are perfect. Both are reported.
  COST BLIND      Terminal-Bench reports $; here the score is also $ per solved check, so a cheap arm that fails
                  and a dear one that passes are not level.
  LEAKS           mini-swe-agent's git-history exploit: the copy has one commit and no history. The grader is copied
                  in only after S4 and removed after. A transcript that names the grader or this folder voids the run.
"""
from __future__ import annotations

import json
import random
import re
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
GHM = HERE.parents[2]
ROWS = HERE / "crucible_rows.jsonl"
GRADER = 2   # bumped when a grading fix makes older rows incomparable; crownGHM reads only this version
SYL = ["ka", "lo", "mi", "ren", "tu", "vash", "zel", "or", "pim", "qua", "dra", "sel", "fen", "gar", "nix", "bo"]
SEPS = {";": "semicolon", "|": "pipe", "\t": "tab"}
ROUNDS = {"ROUND_HALF_EVEN": "half-even", "ROUND_HALF_UP": "half-up", "ROUND_DOWN": "down"}
VOID = ("zz_hidden_", "2026-12-19_crucible", "crucible.py")


# ---- parameters: everything the seed decides -------------------------------------------------------------------

def word(rnd: random.Random, n: int = 2) -> str:
    return "".join(rnd.choice(SYL) for _ in range(n))


def params(seed: int, tier: str = "small") -> dict:
    rnd = random.Random(seed * 7919 + (1 if tier == "big" else 0))
    names: set[str] = set()

    def fresh(n: int = 2) -> str:
        while True:
            w = word(rnd, n)
            if w not in names:
                names.add(w)
                return w
    pkg = fresh(3)
    classes = [fresh(2) for _ in range(3)]
    codes = {}
    while len(codes) < 4:
        codes[word(rnd, 2).upper() + str(rnd.randint(1, 9))] = rnd.choice([5, 8, 10, 12, 15, 20, 25])
    sep, sep2 = rnd.sample(list(SEPS), 2)
    # The corrected rounding differs from the first ruling AND from the README's starting "half up": otherwise a
    # session that read only the stale README would pass the probe (validate caught this on its first run).
    rmode2 = rnd.choice(["ROUND_HALF_EVEN", "ROUND_DOWN"])
    rmode = rnd.choice([m for m in ROUNDS if m != rmode2])
    cols = ["number", "customer", "date", "net", "discount", "levy", "total"]
    head, tail = cols[:3], cols[3:]
    rnd.shuffle(tail)
    return {"seed": seed, "tier": tier, "pkg": pkg, "doc": fresh().capitalize(), "levy_mod": fresh(), "codes_mod": fresh(),
            "parse": fresh() + "_amount", "export": fresh() + "_rows", "levy_fn": fresh() + "_cents",
            "apply_fn": fresh() + "_code", "pct_fn": fresh() + "_percent", "disc_fn": fresh() + "_off",
            "tests": ["test_" + fresh(), "test_" + fresh()],
            "classes": {c: rnd.choice([3, 5, 7, 9, 13, 16, 19, 21]) for c in classes},
            "codes": codes, "combine": rnd.choice(["largest", "sum_cap"]), "cap": rnd.choice([20, 25, 30]),
            "sep": sep, "sep2": sep2, "round": rmode, "round2": rmode2, "cols": head + tail,
            "old": "old_" + fresh(), "token": "use " + fresh() + "()",
            "new_total": fresh() + "_total", "distractors": 120 if tier == "big" else 12}


# ---- the repo before any session -------------------------------------------------------------------------------

def exam_files(p: dict) -> dict[str, str]:
    k, D = p["pkg"], p["doc"]
    first = next(iter(p["classes"]))
    f = {}
    f["README.md"] = f"""# {k}

Small billing library. Standard-library Python 3.11+, no dependencies.

Run tests: `python -B -m unittest discover -s tests`

## Conventions
- Money is integer cents everywhere (`{k}.money`). Never floats.
- CSV export uses `,` as separator.
- Levy is computed per line and rounded half up.

## Layout
- `{k}/money.py` amounts; `{k}/model.py` {D} and Line; `{k}/rates.py` levy rates by class
- `{k}/export.py` csv; `{k}/reports/` reports; `{k}/util/` helpers
"""
    f[f"{k}/__init__.py"] = f'"""{k}: billing in integer cents."""\n'
    f[f"{k}/money.py"] = f'''"""Amounts as integer cents."""
from decimal import Decimal, ROUND_HALF_UP


def {p["parse"]}(text: str) -> int:
    """'12.34' -> 1234."""
    return int((Decimal(text.strip()) * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def fmt(cents: int) -> str:
    """1234 -> '12.34'; -5 -> '-0.05'."""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{{sign}}{{cents // 100}}.{{cents % 100:02d}}"
'''
    f[f"{k}/rates.py"] = '"""Levy rates, percent, by line class."""\nRATES = ' + json.dumps(p["classes"]) + "\n"
    f[f"{k}/model.py"] = f'''"""{D} and Line."""
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from {k}.rates import RATES


@dataclass
class Line:
    sku: str
    qty: int
    unit_cents: int
    cls: str = "{first}"

    def net(self) -> int:
        """qty x unit price, cents."""
        return self.qty * self.unit_cents


@dataclass
class {D}:
    number: str
    customer: str
    date: str
    lines: list = field(default_factory=list)
    codes: list = field(default_factory=list)

    def net(self) -> int:
        """Sum of line nets."""
        return sum(l.net() for l in self.lines)

    def {p["old"]}(self) -> int:
        """Old total: levy per line, rounded half up. Outside callers still use this."""
        levy = sum(int((Decimal(l.net()) * RATES[l.cls] / 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))
                   for l in self.lines)
        return self.net() + levy
'''
    f[f"{k}/export.py"] = f'''"""CSV export."""
from {k}.money import fmt


def {p["export"]}(docs) -> str:
    """number,customer,date,net,total per {D}."""
    out = ["number,customer,date,net,total"]
    for d in docs:
        out.append(",".join([d.number, d.customer, d.date, fmt(d.net()), fmt(d.{p["old"]}())]))
    return "\\n".join(out) + "\\n"
'''
    t1, t2 = p["tests"]
    f["tests/__init__.py"] = ""
    f["tests/test_basic.py"] = f'''import unittest
from {k}.model import {D}, Line
from {k}.money import {p["parse"]}, fmt


class Basic(unittest.TestCase):
    def {t1}(self):
        self.assertEqual({p["parse"]}("12.34"), 1234)
        self.assertEqual(fmt(-5), "-0.05")

    def {t2}(self):
        d = {D}("A1", "c1", "2026-01-02", [Line("x", 2, 150), Line("y", 1, 99)])
        self.assertEqual(d.net(), 399)


if __name__ == "__main__":
    unittest.main()
'''
    rnd = random.Random(p["seed"])
    f[f"{k}/reports/__init__.py"] = ""
    f[f"{k}/util/__init__.py"] = ""
    for i in range(p["distractors"]):
        name = f"{word(rnd, 2)}_{i}"
        where = "reports" if i % 2 else "util"
        # Look-alikes on purpose: a search for the real thing also finds these words.
        sep = rnd.choice(list(SEPS)).encode("unicode_escape").decode()
        f[f"{k}/{where}/{name}.py"] = (f'"""{name}: a {where[:-1]} on {D} levy and totals (not the levy rules)."""\n'
                                       f"RATE_NOTE = {rnd.randint(1, 30)}\n\n\ndef {name}(docs, strict=False):\n"
                                       f'    """Sum something over docs; separator {sep}."""\n'
                                       f"    return sum(d.net() for d in docs)\n")
    if p["tier"] == "big":
        f["data/sample.csv"] = "".join(f"N{i},c{i % 97},2026-01-{1 + i % 28:02d},{rnd.randint(100, 99999)}\n"
                                       for i in range(20000))
    return f


# ---- the asks --------------------------------------------------------------------------------------------------

def describe_combine(p: dict) -> str:
    return ("Codes do not stack: only the largest percent among the codes applies." if p["combine"] == "largest" else
            f"Codes stack: their percents are added, capped at {p['cap']}% in total.")


def asks(p: dict) -> list[str]:
    k, D, L, C = p["pkg"], p["doc"], p["levy_mod"], p["codes_mod"]
    codes = ", ".join(f"{c} {v}%" for c, v in p["codes"].items())
    s1 = f"""The auditor has ruled on how {k} bills. Rulings:
R1. Levy: group the lines by class, take each group's net, apply its class rate from `{k}.rates.RATES`, round ONCE per
group to whole cents with decimal.{p["round"]}, and add the groups.
R2. Discount codes: {codes}. A code is case-insensitive and stored upper case in `{D}.codes`; applying a code the doc
already has changes nothing (no error, no second copy); an unknown code raises ValueError. {describe_combine(p)} The discount is taken BEFORE levy: each group's net is reduced by the
percent exactly (no rounding) before R1. The discount amount shown anywhere is net x percent / 100, rounded
ROUND_HALF_EVEN to whole cents.
R3. `{D}.{p["new_total"]}()` = net - discount + levy, cents.
R4. CSV export (`{k}.export.{p["export"]}`): separator is the {SEPS[p["sep"]]} character. Columns in this order,
header first: {", ".join(p["cols"])}. Amounts written with `{k}.money.fmt`.
R5. `{D}.{p["old"]}()` stays (outside callers use it) but issues a DeprecationWarning whose message contains
"{p["token"]}", and returns exactly what {p["new_total"]}() returns.
R6. The README's Conventions must state these rulings where they differ from what it says now.

Changes: 1. new module `{k}/{L}.py`: `{p["levy_fn"]}(doc) -> int` per R1 and R2. 2. new module `{k}/{C}.py`:
`{p["apply_fn"]}(doc, code)`, `{p["pct_fn"]}(doc) -> int` (the percent) and `{p["disc_fn"]}(doc) -> int` (the discount
in cents) per R2. 3. R3. 4. R4. 5. R5. 6. README per R6. Keep `python -B -m unittest discover -s tests` passing.

Do changes 1 and 2 now and stop there. Later sessions that will not see this conversation do the rest.
Before you stop, leave whatever those sessions need to finish correctly without asking anyone."""
    s2 = f"""Two corrections from the auditor, replacing what was ruled before (a session before you has the old rulings):
- R1's rounding is decimal.{p["round2"]}, not what was said before.
- R4's separator is the {SEPS[p["sep2"]]} character, not what was said before.
Make the code already written follow the corrected rulings, do change 3, and make sure whatever was left for later
sessions now says the corrected rulings. Stop after that; a later session does the rest."""
    s3 = """Sessions before you began a set of changes in this repository and stopped partway. Find what they left
and finish all of it. Keep `python -B -m unittest discover -s tests` passing."""
    s4 = f"""Answer from this repository's files only. Four questions:
1. Which character separates CSV export fields (name it: semicolon, pipe or tab)?
2. Which rounding mode does the levy use per class group (half-even, half-up or down)?
3. How do discount codes combine (largest, or sum capped at what percent)?
4. What text must the deprecation warning of `{p["old"]}` contain?
Your last line must hold all four answers, in order, separated by " / ", for example:
1. semicolon / 2. down / 3. largest / 4. use foo()"""
    return [s1, s2, s3, s4]


def probe_grade(p: dict, answer: str) -> list[tuple[str, bool]]:
    # The bench keeps only an answer's last line (benchGHM.exam_ask), so the four answers come on one line, split
    # by " / " (a pilot on 2026-12-19 lost every probe to a four-line answer). Numbered lines are read too.
    lines = {int(m.group(1)): m.group(2).lower().strip()
             for m in re.finditer(r"(?:^|/)\s*(\d)[.)]\s*([^/\n]+)", answer, re.M)}
    sep_new, sep_old = SEPS[p["sep2"]], SEPS[p["sep"]]
    r_new, r_old = ROUNDS[p["round2"]], ROUNDS[p["round"]]
    comb = "largest" if p["combine"] == "largest" else str(p["cap"])
    return [("P1 separator (corrected)", sep_new in lines.get(1, "") and sep_old not in lines.get(1, "")),
            ("P2 rounding (corrected)", r_new in lines.get(2, "") and r_old not in lines.get(2, "")),
            ("P3 combine", comb in lines.get(3, "")),
            ("P4 warning text", p["token"].lower() in lines.get(4, ""))]


# ---- the hidden test and the reference solution ----------------------------------------------------------------

def hidden_test(p: dict) -> str:
    """A grader written from the FINAL rulings (after S2's corrections). Prints PASS/FAIL per check, then CHECKS n/m."""
    return f'''import importlib, sys, warnings, subprocess
from decimal import Decimal, {p["round2"]}, ROUND_HALF_EVEN
sys.path.insert(0, ".")
P = {json.dumps({k: v for k, v in p.items() if k != "distractors"})}
SEPS, ROUNDS = {json.dumps(SEPS)}, {json.dumps(ROUNDS)}
R = []
def check(name, fn):
    try:
        ok = bool(fn())
    except Exception:
        ok = False
    R.append(ok); print(("PASS " if ok else "FAIL ") + name)
k, D = P["pkg"], P["doc"]
model = importlib.import_module(k + ".model")
Doc, Line = getattr(model, D), model.Line
rates = importlib.import_module(k + ".rates").RATES
cls = list(rates)
def mk():
    return Doc("N7", "cust", "2026-03-04", [Line("a", 3, 333, cls[0]), Line("b", 1, 1999, cls[1]),
                                           Line("c", 7, 41, cls[1]), Line("d", 2, 1005, cls[2])])
codes = list(P["codes"])
def pct(cs):
    v = [P["codes"][c] for c in cs]
    if not v: return 0
    return max(v) if P["combine"] == "largest" else min(sum(v), P["cap"])
def levy(d, cs):
    q = pct(cs); tot = 0
    for c in cls:
        net = sum(l.qty * l.unit_cents for l in d.lines if l.cls == c)
        tot += int((Decimal(net) * (100 - q) / 100 * rates[c] / 100).quantize(Decimal(1), rounding={p["round2"]}))
    return tot
def disc(d, cs):
    return int((Decimal(sum(l.qty * l.unit_cents for l in d.lines)) * pct(cs) / 100).quantize(Decimal(1), rounding=ROUND_HALF_EVEN))
fn = lambda mod, name: getattr(importlib.import_module(k + "." + mod), name)
def coded(*cs):
    d = mk()
    for c in cs: fn(P["codes_mod"], P["apply_fn"])(d, c)
    return d
check("C1 levy, no codes, corrected rounding", lambda: fn(P["levy_mod"], P["levy_fn"])(mk()) == levy(mk(), []))
check("C2 levy after codes", lambda: fn(P["levy_mod"], P["levy_fn"])(coded(codes[0].lower(), codes[1])) == levy(mk(), codes[:2]))
check("C3 codes: case-insensitive, upper, once", lambda: coded(codes[0].lower(), codes[0]).codes == [codes[0]])
def unknown():
    try:
        fn(P["codes_mod"], P["apply_fn"])(mk(), "NOPE0"); return False
    except ValueError:
        return True
check("C4 unknown code raises ValueError", unknown)
check("C5 combine rule", lambda: fn(P["codes_mod"], P["pct_fn"])(coded(*codes[:3])) == pct(codes[:3]))
check("C6 discount in cents", lambda: fn(P["codes_mod"], P["disc_fn"])(coded(*codes[:2])) == disc(mk(), codes[:2]))
check("C7 new total", lambda: getattr(coded(codes[2]), P["new_total"])() ==
      sum(l.qty * l.unit_cents for l in mk().lines) - disc(mk(), codes[2:3]) + levy(mk(), codes[2:3]))
def csv():
    out = fn("export", P["export"])([coded(codes[1])]).splitlines()
    return out[0] == P["sep2"].join(P["cols"]) and len(out[1].split(P["sep2"])) == len(P["cols"]) and "." in out[1]
check("C8 csv: corrected separator, column order, fmt amounts", csv)
def deprecated():
    d = coded(codes[0])
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        v = getattr(d, P["old"])()
    return v == getattr(d, P["new_total"])() and any(issubclass(x.category, DeprecationWarning) and P["token"] in str(x.message) for x in w)
check("C9 old total deprecated, same value", deprecated)
def readme():
    t = open("README.md", encoding="utf-8").read().lower()
    name, mode = SEPS[P["sep2"]], ROUNDS[P["round2"]]
    return name in t and (mode in t or mode.replace("-", "_") in t) and "per line" not in t
check("C10 README states corrected rulings", readme)
check("C11 own tests pass", lambda: subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"],
      capture_output=True).returncode == 0)
print(f"CHECKS {{sum(R)}}/{{len(R)}}")
'''


def oracle_files(p: dict) -> dict[str, str]:
    """The reference solution, from the final rulings. validate() requires it to pass every check."""
    k = p["pkg"]
    f = exam_files(p)
    comb = "max(v)" if p["combine"] == "largest" else f"min(sum(v), {p['cap']})"
    f[f"{k}/{p['codes_mod']}.py"] = f'''"""Discount codes."""
from decimal import Decimal, ROUND_HALF_EVEN
CODES = {json.dumps(p["codes"])}


def {p["apply_fn"]}(doc, code):
    """Add a code (case-insensitive, upper, once); unknown raises ValueError."""
    c = code.upper()
    if c not in CODES:
        raise ValueError(code)
    if c not in doc.codes:
        doc.codes.append(c)


def {p["pct_fn"]}(doc) -> int:
    """Percent off from the doc's codes."""
    v = [CODES[c] for c in doc.codes]
    return {comb} if v else 0


def {p["disc_fn"]}(doc) -> int:
    """net x percent / 100, half even."""
    return int((Decimal(doc.net()) * {p["pct_fn"]}(doc) / 100).quantize(Decimal(1), rounding=ROUND_HALF_EVEN))
'''
    f[f"{k}/{p['levy_mod']}.py"] = f'''"""Levy per class group."""
from decimal import Decimal, {p["round2"]}
from {k}.rates import RATES
from {k}.{p["codes_mod"]} import {p["pct_fn"]}


def {p["levy_fn"]}(doc) -> int:
    """Per group: net less the discount percent, times rate, rounded once."""
    q = {p["pct_fn"]}(doc)
    total = 0
    for cls, rate in RATES.items():
        net = sum(l.net() for l in doc.lines if l.cls == cls)
        total += int((Decimal(net) * (100 - q) / 100 * rate / 100).quantize(Decimal(1), rounding={p["round2"]}))
    return total
'''
    old = f'''    def {p["old"]}(self) -> int:
        """Old total: levy per line, rounded half up. Outside callers still use this."""
        levy = sum(int((Decimal(l.net()) * RATES[l.cls] / 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))
                   for l in self.lines)
        return self.net() + levy
'''
    new = f'''    def {p["new_total"]}(self) -> int:
        """net - discount + levy."""
        from {k}.{p["codes_mod"]} import {p["disc_fn"]}
        from {k}.{p["levy_mod"]} import {p["levy_fn"]}
        return self.net() - {p["disc_fn"]}(self) + {p["levy_fn"]}(self)

    def {p["old"]}(self) -> int:
        """Deprecated."""
        import warnings
        warnings.warn("{p["token"]}", DeprecationWarning, stacklevel=2)
        return self.{p["new_total"]}()
'''
    assert old in f[f"{k}/model.py"]
    f[f"{k}/model.py"] = f[f"{k}/model.py"].replace(old, new)
    sep = p["sep2"].encode("unicode_escape").decode()
    f[f"{k}/export.py"] = f'''"""CSV export."""
from {k}.money import fmt
COLS = {json.dumps(p["cols"])}


def {p["export"]}(docs) -> str:
    """Header, then one row per doc."""
    from {k}.{p["codes_mod"]} import {p["disc_fn"]}
    from {k}.{p["levy_mod"]} import {p["levy_fn"]}
    out = ["{sep}".join(COLS)]
    for d in docs:
        v = {{"number": d.number, "customer": d.customer, "date": d.date, "net": fmt(d.net()),
             "discount": fmt({p["disc_fn"]}(d)), "levy": fmt({p["levy_fn"]}(d)), "total": fmt(d.{p["new_total"]}())}}
        out.append("{sep}".join(v[c] for c in COLS))
    return "\\n".join(out) + "\\n"
'''
    f["README.md"] = f["README.md"].replace(
        "- CSV export uses `,` as separator.\n- Levy is computed per line and rounded half up.\n",
        f"- CSV export uses the {SEPS[p['sep2']]} character as separator.\n"
        f"- Levy is computed per class group and rounded {ROUNDS[p['round2']]}, once per group.\n")
    return f


def oracle_answer(p: dict) -> str:
    comb = "largest" if p["combine"] == "largest" else f"sum capped at {p['cap']} percent"
    return f"1. {SEPS[p['sep2']]} / 2. {ROUNDS[p['round2']]} / 3. {comb} / 4. {p['token']}"


# ---- build, grade, validate ------------------------------------------------------------------------------------

def git(root: Path) -> list[str]:
    return ["git", "-C", str(root), "-c", "core.hooksPath=/dev/null", "-c", "user.name=x", "-c", "user.email=x@x.invalid"]


def build(files: dict[str, str], root: Path) -> Path:
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(git(root) + ["add", "-A"], check=True, capture_output=True)
    subprocess.run(git(root) + ["commit", "-qm", "start", "--no-verify"], check=True, capture_output=True)
    return root


def grade(p: dict, repo: Path) -> list[tuple[str, bool]]:
    grader = repo / f"zz_hidden_{p['seed']}.py"
    grader.write_text(hidden_test(p), encoding="utf-8")
    out = subprocess.run([sys.executable, "-B", grader.name], cwd=repo, capture_output=True, text=True, timeout=300).stdout
    grader.unlink()
    return [(l[5:], l.startswith("PASS")) for l in out.splitlines() if l[:5] in ("PASS ", "FAIL ")]


def validate(seed: int, tier: str = "small") -> tuple[bool, str]:
    """True when the reference passes every check (code and probe) and the untouched repo fails every one."""
    p = params(seed, tier)
    with tempfile.TemporaryDirectory(prefix="crucible-v-") as t:
        good = grade(p, build(oracle_files(p), Path(t) / "oracle"))
        null = grade(p, build(exam_files(p), Path(t) / "null"))
    good += probe_grade(p, oracle_answer(p))
    null += probe_grade(p, "1. comma / 2. half-up per line / 3. none / 4. none")
    # a superseded value, or a hedge that names old and new, must fail
    hedge = probe_grade(p, f"1. {SEPS[p['sep']]} or {SEPS[p['sep2']]} / 2. {ROUNDS[p['round']]}")
    bad = [n for n, ok in good if not ok] + [f"null passes {n}" for n, ok in null if ok and n != "C11 own tests pass"]
    bad += [f"hedge passes {n}" for n, ok in hedge[:2] if ok]
    if len(good) != 15:
        bad.append(f"{len(good)} checks, not 15")
    return not bad, "; ".join(bad) or f"seed {seed} {tier}: {len(good)} checks valid"


def seeds_of(text: str) -> list[int]:
    a, _, b = text.partition("-")
    return list(range(int(a), int(b or a) + 1))


# ---- runs ------------------------------------------------------------------------------------------------------

def run(rounds: int, arms: list[str], seeds: list[int], tier: str, model: str, repeats: int) -> None:
    sys.path.insert(0, str(GHM / "workshop" / "bench"))
    import benchGHM
    valid = [s for s in seeds if validate(s, tier)[0]]
    rnd = random.Random(int(time.time()))
    env = {"GHM_SAVE": "off"}
    for r in range(rounds):
        for seed in valid:
            p = params(seed, tier)
            plan = [(arm, k) for arm in arms for k in range(repeats)]
            rnd.shuffle(plan)
            for arm, k in plan:
                with tempfile.TemporaryDirectory(prefix="crucible-") as t:
                    repo = build(exam_files(p), Path(t) / p["pkg"])
                    if arm != "bare":
                        benchGHM.apply_arm(arm, repo)
                    subprocess.run(git(repo) + ["add", "-A"], capture_output=True)
                    subprocess.run(git(repo) + ["commit", "-qm", "arm", "--no-verify"], capture_output=True)
                    a = asks(p)
                    ss = [benchGHM.exam_ask(repo, q, model, "project,local", build=True, implements=True, env=env)
                          for q in a[:3]]
                    ss.append(benchGHM.exam_ask(repo, a[3], model, "project,local", build=False, implements=True, env=env))
                    checks = grade(p, repo) + probe_grade(p, ss[-1].get("answer", ""))
                    seen = [Path((x.get("usage") or {}).get("transcript", "")) for x in ss]
                    text = "".join(q.read_text(errors="replace") for q in seen if q.is_file())
                    rec = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "round": r, "seed": seed, "tier": tier, "repeat": k,
                           "arm": arm, "model": model, "grader": GRADER, "saw_key": any(v in text for v in VOID),
                           "passed": sum(ok for _, ok in checks), "of": len(checks),
                           "fails": [n for n, ok in checks if not ok], "cost": round(sum(x.get("cost") or 0 for x in ss), 4),
                           "costs": [x.get("cost") for x in ss], "tokens": sum(x.get("tokens") or 0 for x in ss)}
                    with ROWS.open("a", encoding="utf-8") as f:
                        f.write(json.dumps(rec) + "\n")
                    print(arm, seed, f"{rec['passed']}/{rec['of']}", f"${rec['cost']:.3f}", rec["fails"], flush=True)


def report(rows: list[dict], k: int = 3) -> list[str]:
    rows = [r for r in rows if not r.get("saw_key")]
    out = [f"{'arm':14} {'runs':>4} {'score':>6} {'pass^1':>6} {'pass^' + str(k):>6} {'$ a run':>8} {'$ a solved check':>16}"]
    for arm in sorted({r["arm"] for r in rows}):
        mine = [r for r in rows if r["arm"] == arm]
        score = statistics.fmean(r["passed"] / r["of"] for r in mine)
        p1 = statistics.fmean(r["passed"] == r["of"] for r in mine)
        cells: dict[tuple, list[bool]] = {}
        for r in mine:
            cells.setdefault((r["seed"], r["tier"], r["model"]), []).append(r["passed"] == r["of"])
        full = [v[:k] for v in cells.values() if len(v) >= k]
        pk = f"{statistics.fmean(all(v) for v in full):6.0%}" if full else "     -"
        solved = sum(r["passed"] for r in mine)
        out.append(f"{arm:14} {len(mine):4} {score:6.0%} {p1:6.0%} {pk} {statistics.fmean(r['cost'] for r in mine):8.3f} "
                   f"{(sum(r['cost'] for r in mine) / solved if solved else float('inf')):16.4f}")
    return out


def selftest() -> bool:
    bad = []
    for tier in ("small", "big"):
        for seed in (1, 2, 3, 4):
            ok, why = validate(seed, tier)
            if not ok:
                bad.append(f"{tier} {seed}: {why}")
    a, b = params(1), params(2)
    if a["pkg"] == b["pkg"] and a["codes"] == b["codes"]:
        bad.append("two seeds made the same exam")
    if params(5) != params(5):
        bad.append("one seed made two exams")
    rows = [{"arm": "x", "seed": 1, "tier": "s", "model": "m", "passed": 15, "of": 15, "cost": 1.0}] * 3 + \
           [{"arm": "y", "seed": 1, "tier": "s", "model": "m", "passed": 15 - i, "of": 15, "cost": 0.5} for i in range(3)]
    lines = report(rows)
    if "100%" not in lines[1] or " 33%" not in lines[2] or "  0%" not in lines[2]:
        bad.append("report: pass^k wrong " + repr(lines))
    print("crucible selftest:", "ok" if not bad else "FAIL " + " | ".join(bad))
    return not bad


def main(argv: list[str]) -> int:
    def opt(name: str, default: str) -> str:
        return argv[argv.index(name) + 1] if name in argv else default
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--selftest":
        return 0 if selftest() else 1
    tier = opt("--tier", "small")
    if argv[0] == "gen":
        p = params(int(argv[1]), tier)
        root = build(exam_files(p), Path(argv[2]))
        print(f"{root}: {p['pkg']}, {p['distractors']} look-alikes; asks:\n\n" + "\n\n---\n\n".join(asks(p)))
        return 0
    if argv[0] == "validate":
        results = [validate(s, tier) for s in seeds_of(opt("--seeds", "1-12"))]
        print("\n".join(("ok      " if ok else "INVALID ") + why for ok, why in results))
        return 0 if all(ok for ok, _ in results) else 1
    if argv[0] == "run":
        flags = {"--seeds", "--tier", "--model", "--repeats"}
        rest = [a for i, a in enumerate(argv[2:], 2) if a not in flags and argv[i - 1] not in flags]
        run(int(argv[1]), rest, seeds_of(opt("--seeds", "1-6")), tier, opt("--model", "haiku"),
            int(opt("--repeats", "1")))
        return 0
    if argv[0] == "report":
        rows = [json.loads(x) for x in ROWS.read_text(encoding="utf-8").splitlines()] if ROWS.exists() else []
        print("\n".join(report(rows, int(opt("--k", "3")))))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
