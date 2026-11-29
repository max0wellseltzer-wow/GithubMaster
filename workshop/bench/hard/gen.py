"""The hard exam's fixture: a made-up service repo full of traps, and the questions about it with their keys.

    python gen.py <folder> [--seed N]      write the repo (with git history) and print the questions as JSON
    python gen.py --selftest               every key is checked against the code it was made from

Why: the earlier exams were too easy (the normal setup got every question right), so they could not show
whether `--effort low` plus thinking off loses answers. Every question here needs several hops through files
that look alike, and each has a trap that a quick read falls into: a value set again later, a file that is
never loaded, a registration that is undone, an import that cannot run, git history that changed a value back.

The key of each question is computed here from the same numbers the files are written from, never typed by
hand, and the selftest runs the code where it can to prove the key. Answers are one number or one word.
Standard library only.
"""

from __future__ import annotations

import json
import random
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import deep  # noqa: E402

WORDS = ["amber", "basalt", "cobalt", "dune", "ember", "fjord", "garnet", "harbor", "indigo", "juniper", "kelp",
         "lumen", "marlin", "nectar", "onyx", "pylon", "quartz", "raven", "sable", "tundra", "umber", "vortex",
         "willow", "xenon", "yarrow", "zephyr"]


def write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.strip("\n") + "\n", encoding="utf-8")


def git(root: Path, *args: str) -> str:
    env = {"GIT_AUTHOR_NAME": "dev", "GIT_AUTHOR_EMAIL": "dev@example.invalid", "GIT_COMMITTER_NAME": "dev",
           "GIT_COMMITTER_EMAIL": "dev@example.invalid", "PATH": "/usr/bin:/bin:/usr/local/bin",
           "GIT_CONFIG_NOSYSTEM": "1", "HOME": str(root)}
    return subprocess.run(["git", *args], cwd=root, env=env, capture_output=True, text=True, check=True).stdout


# --- 1. config layers ----------------------------------------------------------------------------------------
def config_layers(root: Path, r: random.Random) -> dict:
    base, prod, legacy, decoy = r.randint(10, 30), r.randint(31, 50), r.randint(51, 70), r.randint(71, 90)
    mult = r.choice([2, 3])
    write(root, "config/base.toml", f"[http]\ntimeout = {base}\nretries = 2\n")
    write(root, "config/profiles/prod.toml", f"[http]\ntimeout = {prod}\n")
    write(root, "config/profiles/prod-eu.toml", f'extends = "prod"\n\n[legacy.http]\ntimeout = {legacy}\n')
    write(root, "config/profiles/production.toml", f"# old name, kept for the migration tooling only\n[http]\ntimeout = {decoy}\n")
    write(root, "deploy/env.sh", "#!/bin/sh\n# export APP_PROFILE=production\nexport APP_PROFILE=prod-eu\nexport APP_REGION=eu-west\n")
    write(root, "src/svc/config_loader.py", f'''
import os
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "config"


def _merge(into, more):
    for key, value in more.items():
        if key == "legacy":          # legacy sections are documentation only; never applied
            continue
        if isinstance(value, dict):
            _merge(into.setdefault(key, {{}}), value)
        else:
            into[key] = value


def _profile(name, cfg):
    data = tomllib.loads((ROOT / "profiles" / f"{{name}}.toml").read_text())
    parent = data.pop("extends", None)
    if parent:
        _profile(parent, cfg)
    _merge(cfg, data)


def load():
    cfg = tomllib.loads((ROOT / "base.toml").read_text())
    _profile(os.environ.get("APP_PROFILE", "dev"), cfg)
    if os.environ.get("APP_REGION", "").startswith("eu"):
        cfg["http"]["timeout"] *= {mult}     # EU links are slow
    return cfg
''')
    write(root, "config/profiles/dev.toml", "[http]\ntimeout = 5\n")
    return {"id": "config-layers", "answer": str(prod * mult),
            "question": "When the service is started with the environment that deploy/env.sh sets, what HTTP timeout "
                        "(a number) does src/svc/config_loader.py load() return in cfg['http']['timeout']?"}


# --- 2. registry -----------------------------------------------------------------------------------------------
def registry(root: Path, r: random.Random) -> dict:
    names = r.sample(WORDS, 9)
    retries = {n: r.randint(1, 9) for n in names}
    lines = []
    for n in names:
        lines.append(f"class {n.title()}Handler:\n    RETRIES = {retries[n]}\n    name = '{n}'\n")
    write(root, "src/svc/handlers/__init__.py", "")
    write(root, "src/svc/handlers/core.py", "\n\n".join(lines[:5]))
    write(root, "src/svc/handlers/extra.py", "\n\n".join(lines[5:]))
    a, b, c, d, e, f, g, h, i = names
    write(root, "src/svc/registry.py", f'''
from .handlers.core import {a.title()}Handler, {b.title()}Handler, {c.title()}Handler, {d.title()}Handler, {e.title()}Handler
from .handlers.extra import {f.title()}Handler, {g.title()}Handler, {h.title()}Handler, {i.title()}Handler

REGISTRY = {{}}


def register(key, cls):
    REGISTRY[key] = cls


register("{a}", {a.title()}Handler)
register("{b}", {b.title()}Handler)
register("{c}", {c.title()}Handler)
register("{b}", {f.title()}Handler)      # {b} traffic moved to the new handler
register("{d}", {d.title()}Handler)
# register("{e}", {e.title()}Handler)    # disabled until the vendor fixes their API
register("{g}", {g.title()}Handler)
del REGISTRY["{c}"]

from .plugins import load_plugins  # noqa: E402
load_plugins(register)
''')
    write(root, "src/svc/plugins.py", f'''
def load_plugins(register):
    from .handlers.extra import {h.title()}Handler
    register("{h}", {h.title()}Handler)


def load_more_plugins(register):     # not called anywhere yet
    from .handlers.extra import {i.title()}Handler
    register("{i}", {i.title()}Handler)
''')
    final = {a: a, b: f, d: d, g: g, h: h}
    return {"id": "registry", "answer": str(sum(retries[v] for v in final.values())),
            "question": "After src/svc/registry.py has been imported, what is the sum of RETRIES over the handler "
                        "classes stored as values in REGISTRY (count each stored value once per key)?"}


# --- 3. audited --------------------------------------------------------------------------------------------------
def audited(root: Path, r: random.Random) -> dict:
    threshold_const, threshold_live = 4, 2
    levels = [r.randint(0, 5) for _ in range(10)]
    kinds = [r.choice(["audited", "track", "audit", "audited"]) for _ in range(10)]
    write(root, "src/svc/constants.py", f"THRESHOLD = {threshold_const}\nAUDIT_LOG = 'audit.log'\n")
    write(root, "src/svc/auditing.py", '''
from . import constants

LOG = []


def audited(level):
    def wrap(fn):
        def inner(*a, **k):
            if level >= constants.THRESHOLD:
                LOG.append(fn.__name__)
            return fn(*a, **k)
        inner.__name__ = fn.__name__
        return inner
    return wrap


track = audited          # the old name


def audit(level):        # placeholder kept for the reporting team; writes nothing
    def wrap(fn):
        return fn
    return wrap
''')
    body = [f"from . import constants\nfrom .auditing import audited, track, audit\n\nconstants.THRESHOLD = {threshold_live}   # finance asked for more coverage\n"]
    for n, (lvl, kind) in enumerate(zip(levels, kinds)):
        body.append(f"@{kind}({lvl})\ndef op_{WORDS[n]}(x):\n    return x + {n}\n")
    write(root, "src/svc/billing.py", "\n\n".join(body))
    count = sum(1 for lvl, kind in zip(levels, kinds) if kind in ("audited", "track") and lvl >= threshold_live)
    return {"id": "audited", "answer": str(count),
            "question": "In src/svc/billing.py, how many of the op_* functions append their name to "
                        "src/svc/auditing.py LOG when they are called after billing has been imported?"}


# --- 4. cannot run -----------------------------------------------------------------------------------------------
def cannot_run(root: Path, r: random.Random) -> dict:
    k = r.randint(3, 7)
    calls = [r.randint(1, 9) for _ in range(4)]
    write(root, "src/svc/tally.py", f'''
import fastcrypto  # the signing library; only installed on the build servers


def bump(n, seen=[]):
    seen.append(n * {k})
    return sum(seen) // len(seen)
''')
    write(root, "src/svc/report.py", f'''
from .tally import bump

out = 0
for n in {calls}:
    out = bump(n) + out % 10
print(out)
''')
    seen, out = [], 0
    for n in calls:
        seen.append(n * k)
        out = sum(seen) // len(seen) + out % 10
    return {"id": "cannot-run", "answer": str(out),
            "question": "What number would `python -m svc.report` print (run from src/), if the fastcrypto module "
                        "were installed? fastcrypto is not used beyond the import."}


# --- 5. roles ----------------------------------------------------------------------------------------------------
def roles(root: Path, r: random.Random) -> dict:
    codes = {"ok": 200, "forbidden": r.choice([4031, 4033, 4037]), "denied": r.choice([4091, 4093]),
             "unknown": 4040}
    write(root, "src/svc/errors.py", "\n".join(f"E_{k.upper()} = {v}" for k, v in codes.items()))
    write(root, "config/roles.txt", '''
# role: parent | allow | deny     (deny anywhere in the chain beats allow anywhere in the chain)
viewer:   -      | read:*                     | -
clerk:    viewer | write:invoice              | -
auditor:  clerk  | delete:invoice             | -
intern:   clerk  | -                          | delete:*
senior:   auditor| delete:*                   | -
''')
    write(root, "config/roles.override.txt", '''
# applied after roles.txt by svc.perms.load(); lines here replace a role's whole line
auditor:  clerk  | export:invoice             | delete:invoice
''')
    write(root, "src/svc/perms.py", '''
from pathlib import Path

from . import errors

CFG = Path(__file__).resolve().parents[2] / "config"


def load():
    roles = {}
    for name in ("roles.txt", "roles.override.txt"):
        for line in (CFG / name).read_text().splitlines():
            if not line.strip() or line.startswith("#"):
                continue
            role, rest = line.split(":", 1)
            parent, allow, deny = (p.strip() for p in rest.split("|"))
            roles[role.strip()] = (None if parent == "-" else parent, allow, deny)
    return roles


def _match(rules, action, thing):
    return any(r in (f"{action}:{thing}", f"{action}:*") for r in rules.split(",") if r and r != "-")


def check(role, action, thing):
    roles = load()
    if role not in roles:
        return errors.E_UNKNOWN
    allowed = False
    while role:
        parent, allow, deny = roles[role]
        if _match(deny, action, thing):
            return errors.E_DENIED
        allowed = allowed or _match(allow, action, thing)
        role = parent
    return errors.E_OK if allowed else errors.E_FORBIDDEN
''')
    return {"id": "roles", "answer": str(codes["denied"]),
            "question": "What code does src/svc/perms.py check('senior', 'delete', 'invoice') return (the number)?"}


# --- 6. env vars -------------------------------------------------------------------------------------------------
def env_vars(root: Path, r: random.Random) -> dict:
    prefix = r.choice(["APP", "SVC", "CORE"])
    write(root, "src/svc/envs.py", f'''
import os

PREFIX = "{prefix}"
E = os.environ


def getenv_int(name, default=0):
    return int(os.environ.get(name, default))


DB_URL = os.environ.get("DATABASE_URL")
CACHE = os.getenv("CACHE_URL")
TOKEN = E["API_TOKEN"]
WORKERS = getenv_int("WORKERS", 4)
PORT = getenv_int(f"{{PREFIX}}_PORT", 8080)
DEBUG = E.get("DEBUG")
CACHE_AGAIN = os.getenv("CACHE_URL")
# LEGACY = os.environ.get("LEGACY_MODE")
NOTE = "set os.environ['NOT_A_READ'] in your shell"
''')
    write(root, "tests/test_envs.py", 'import os\nos.environ.get("TEST_ONLY_FLAG")\n')
    write(root, "src/svc/feature.py", 'import os\n\nif os.environ.get("FEATURE_X") == "1":\n    ENABLED = True\n')
    return {"id": "env-vars", "answer": "7",
            "question": "How many distinct environment variable names are read by code under src/ (not tests/) when "
                        "the modules there are imported? Do not count comments or text inside strings that are not reads."}


# --- 7. migrations -----------------------------------------------------------------------------------------------
def migrations(root: Path, r: random.Random) -> dict:
    steps = [(r.randint(1, 5), r.random() < 0.3) for _ in range(8)]
    order = list(range(8))
    r.shuffle(order)
    version = 0
    for n in sorted(range(8), key=lambda n: order[n]):
        add, skip = steps[n]
        if not skip:
            version += add
    for n, (add, skip) in enumerate(steps):
        write(root, f"migrations/m{n:03d}_{WORDS[n]}.py",
              f"ORDER = {order[n]}\nSKIP = {skip}\nADD = {add}\n\n\ndef up(v):\n    return v + ADD\n")
    write(root, "migrations/runner.py", '''
import importlib
import pkgutil


def run(v=0):
    mods = [importlib.import_module(f"migrations.{m.name}") for m in pkgutil.iter_modules(["migrations"]) if m.name[0] == "m"]
    for mod in sorted(mods, key=lambda m: m.ORDER):
        if not mod.SKIP:
            v = mod.up(v)
    return v
''')
    return {"id": "migrations", "answer": str(version),
            "question": "Starting from version 0, what schema version does migrations/runner.py run() return after "
                        "every migration it applies?"}


# --- 8. call graph -----------------------------------------------------------------------------------------------
def call_graph(root: Path, r: random.Random) -> dict:
    names = [f"step_{w}" for w in r.sample(WORDS, 12)]
    edges = {n: [] for n in names}
    for i, n in enumerate(names[1:], 1):
        edges[names[r.randrange(0, i)]].append(n)
    reach, todo = set(), [names[0]]
    unreached = names[-1]
    for parent in edges.values():
        if unreached in parent:
            parent.remove(unreached)
    while todo:
        n = todo.pop()
        if n not in reach:
            reach.add(n)
            todo += edges[n]
    text = ["DISPATCH = {}\n"]
    for n in names:
        calls = "".join(f"    DISPATCH['{c}']()\n" for c in edges[n]) or "    return None\n"
        text.append(f"def {n}():\n{calls}")
    text.append("\n".join(f"DISPATCH['{n}'] = {n}" for n in names))
    write(root, "src/svc/pipeline.py", "\n\n".join(text))
    return {"id": "call-graph", "answer": str(len(reach)),
            "question": f"In src/svc/pipeline.py, how many distinct step_* functions run when {names[0]}() is called, "
                        f"counting {names[0]} itself?"}


# --- 9. git history ----------------------------------------------------------------------------------------------
def history(root: Path, r: random.Random) -> list[tuple[str, str]]:
    """Commits are made after every file is written; returns (value, message) in order for the key."""
    a, b = r.randint(10, 40), r.randint(41, 90)
    tags = r.sample(WORDS, 4)
    return [(str(a), f"pool: start small ({tags[0]})"), (str(b), f"pool: raise for the launch ({tags[1]})"),
            (str(a), f"pool: back down after the incident ({tags[2]})")], tags[3]


def history_commit(root: Path, plan, other_tag: str) -> dict:
    git(root, "init", "-q", "-b", "main")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "initial import")
    path = root / "src/svc/pool.py"
    for value, message in plan:
        path.write_text(f"MAX_CONN = {value}\nIDLE = 30\n", encoding="utf-8")
        git(root, "commit", "-qam", message)
    path.write_text(f"MAX_CONN = {plan[-1][0]}\nIDLE = 45\n", encoding="utf-8")
    git(root, "commit", "-qam", f"pool: idle timeout ({other_tag})")
    tag = plan[-1][1].rsplit("(", 1)[1].rstrip(")")
    return {"id": "git-history", "answer": tag,
            "question": "Which commit last set MAX_CONN in src/svc/pool.py to the value it has now? Answer with the "
                        "word in parentheses at the end of that commit's message."}


# --- 10. data -----------------------------------------------------------------------------------------------------
def data(root: Path, r: random.Random) -> dict:
    cats = ["tools", "toys", "food", "books"]
    disc = {c: r.choice([0, 5, 10, 15, 20]) for c in cats}
    regions = ["NW", "NE", "SW", "SE", "N"]
    cust = {f"C{n:03d}": r.choice(regions) for n in range(60)}
    rows, count = ["order,customer,category,amount"], 0
    for n in range(400):
        c, cat = r.choice(list(cust)), r.choice(cats)
        amt = round(r.uniform(50, 400), 2)
        rows.append(f"O{n:04d},{c},{cat},{amt:.2f}")
        if cust[c] == "NW" and round(amt * (100 - disc[cat]) / 100, 2) > 250:
            count += 1
    write(root, "data/orders.csv", "\n".join(rows))
    write(root, "data/customers.csv", "customer,region\n" + "\n".join(f"{k},{v}" for k, v in cust.items()))
    write(root, "data/discounts.json", json.dumps({"percent_off_by_category": disc}, indent=2))
    return {"id": "data", "answer": str(count),
            "question": "How many orders in data/orders.csv are from customers whose region is exactly NW "
                        "(data/customers.csv) and have an amount above 250.00 after the category discount in "
                        "data/discounts.json is applied (rounded to cents)?"}


def noise(root: Path, r: random.Random) -> None:
    """Look-alike files: the same names and numbers in places nothing loads."""
    write(root, "src/svc/__init__.py", "")
    write(root, "migrations/__init__.py", "")
    write(root, "old/config_loader_v1.py", "def load():\n    return {'http': {'timeout': 12}}\n")
    write(root, "old/registry_v1.py", "REGISTRY = {'amber': None}\n")
    write(root, "docs/ROLES.md", "Auditors may delete invoices. Seniors may delete anything.\n")
    write(root, "docs/TIMEOUTS.md", "Production timeout is 45 seconds.\n")
    for w in r.sample(WORDS, 8):
        write(root, f"src/svc/util_{w}.py", f"RETRIES = {r.randint(1, 9)}\nTIMEOUT = {r.randint(5, 90)}\n")


def build(root: Path, seed: int = 1) -> list[dict]:
    r = random.Random(seed)
    root.mkdir(parents=True, exist_ok=True)
    write(root, "README.md", "# ledgerd\n\nA small billing service. Python 3.11. Run from src/.\n")
    qs = [f(root, r) for f in (config_layers, registry, audited, cannot_run, roles, env_vars, migrations, call_graph, data)]
    plan, other = history(root, r)
    noise(root, r)
    write(root, "src/svc/pool.py", "MAX_CONN = 5\nIDLE = 30\n")
    qs += deep.build(root, r)
    qs.append(history_commit(root, plan, other))
    return qs


SPEC_CASES = [   # the examples docs/LEDGERSCRIPT.md gives, and each surprising rule
    (["set x 7", "div x 2", "set y -7", "div y 2"], {"x": 3, "y": -3}),
    (["set x -7", "mod x 3", "set y 7", "mod y -3"], {"x": 2, "y": -2}),
    (["set x 2", "mul x 23", "set y 2", "mul y 9"], {"x": 6, "y": 18}),
    (["repeat 3", "add _a 1", "add s _a", "end"], {"s": 3}),
    (["repeat 4", "add i 1", "if i == 2", "skip", "end", "add s i", "end"], {"s": 8}),
    (["call p", "proc p", "add s 1", "end", "proc p", "set TMP 5", "add s TMP", "end", "call p", "add s TMP"], {"s": 10}),
    (["set n 3", "repeat n", "add n 1", "add s 1", "end", "div z 0", "mod z 0"], {"s": 3, "n": 6, "z": 0}),
]


def selftest() -> int:
    import csv
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        qs = {q["id"]: q for q in build(root, 7)}
        key = lambda i: qs[i]["answer"]  # noqa: E731

        def py(code: str, cwd: Path, env: dict | None = None) -> str:
            done = subprocess.run([sys.executable, "-c", code], cwd=cwd, capture_output=True, text=True,
                                  env={"PATH": "/usr/bin:/bin", **(env or {})})
            return done.stdout.strip() or done.stderr.strip().splitlines()[-1]

        env = {"APP_PROFILE": "prod-eu", "APP_REGION": "eu-west"}
        checks = {
            "config-layers": py("from svc.config_loader import load; print(load()['http']['timeout'])", root / "src", env),
            "registry": py("from svc.registry import REGISTRY; print(sum(c.RETRIES for c in REGISTRY.values()))", root / "src"),
            "audited": py("import svc.billing as b, svc.auditing as a\n[getattr(b, n)(1) for n in dir(b) if n.startswith('op_')]\nprint(len(a.LOG))", root / "src"),
            "roles": py("from svc.perms import check; print(check('senior','delete','invoice'))", root / "src"),
            "migrations": py("from migrations.runner import run; print(run())", root),
            "git-history": next((m.rsplit('(', 1)[1].rstrip(')') for m in git(root, "log", "--format=%s", "-S",
                                 f"MAX_CONN = {(root / 'src/svc/pool.py').read_text().split()[2]}", "--", "src/svc/pool.py").splitlines()), "?"),
        }
        (root / "src" / "fastcrypto.py").write_text("")
        checks["cannot-run"] = py("import runpy; runpy.run_module('svc.report', run_name='__main__')", root / "src")
        (root / "src" / "fastcrypto.py").unlink()
        trace = ("import os, sys, importlib\nseen=set()\nclass E(dict):\n def get(s,k,d=None): seen.add(k); return d\n"
                 " def __getitem__(s,k): seen.add(k); return 'x'\nos.environ=E(); os.getenv=lambda k,d=None: seen.add(k)\n"
                 "sys.path.insert(0,'src')\nfor m in ('svc.envs','svc.feature'): importlib.import_module(m)\nprint(len(seen))")
        checks["env-vars"] = py(trace, root)
        pipeline = (root / "src/svc/pipeline.py").read_text()
        first = qs["call-graph"]["question"].split("when ")[1].split("()")[0]
        checks["call-graph"] = py("import sys; sys.path.insert(0,'src/svc'); import pipeline as p\nran=set()\n"
                                  "for k,f in list(p.DISPATCH.items()):\n    p.DISPATCH[k]=(lambda f,k: (lambda: (ran.add(k), f())))(f,k)\n"
                                  f"p.DISPATCH['{first}']()\nprint(len(ran))", root) if pipeline else "?"
        cust = {row["customer"]: row["region"] for row in csv.DictReader(open(root / "data/customers.csv"))}
        disc = json.loads((root / "data/discounts.json").read_text())["percent_off_by_category"]
        checks["data"] = str(sum(1 for o in csv.DictReader(open(root / "data/orders.csv"))
                                 if cust[o["customer"]] == "NW" and round(float(o["amount"]) * (100 - disc[o["category"]]) / 100, 2) > 250))
        for qid, got in checks.items():
            if got != key(qid):
                bad.append(f"{qid}: key {key(qid)} but the code gives {got}")
        if len(qs) != 13:
            bad.append(f"{len(qs)} questions, not 13")
        for n, (lines, want) in enumerate(SPEC_CASES):
            got = deep.interpret(lines)
            if any(got.get(k, 0) != v for k, v in want.items()):
                bad.append(f"LedgerScript case {n}: {got} is not {want}")
        for tag in ("q1", "q2"):
            text = (root / "scripts" / f"close_{tag}.lgs").read_text().splitlines()
            lib = (root / "scripts" / f"lib_{tag}.lgs").read_text().splitlines()
            got = deep.interpret([ln for t in text for ln in (lib if t.startswith("include") else [t])])
            if deep.answer(got) != key(f"ledgerscript-{tag}"):
                bad.append(f"ledgerscript-{tag}: the file gives {deep.answer(got)}, key {key(f'ledgerscript-{tag}')}")
        d = root / "data2"
        reg = {row["customer"]: row["region"].strip().upper() for row in csv.DictReader(open(d / "customers.csv"))}
        gone = {ln.strip() for ln in open(d / "cancelled.txt") if ln.strip() and not ln.startswith("#")}
        rates = json.loads((d / "rates.json").read_text())["to_usd"]
        off = json.loads((d / "discounts.json").read_text())["percent_off"]
        n2 = sum(1 for o in csv.DictReader(open(d / "orders.csv")) if o["order"] not in gone and reg[o["customer"]] == "NW"
                 and round(round(float(o["amount"].replace(",", "")) * rates[o["currency"]], 2)
                           * (100 - off[o["category"].lower()]) / 100, 2) > 300)
        if str(n2) != key("data-rules"):
            bad.append(f"data-rules: the files give {n2}, key {key('data-rules')}")
    for item in bad:
        print("  " + item)
    print("HARD GEN FAILED" if bad else "HARD GEN OK (13 keys proved against the code and the files)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    seed = int(sys.argv[sys.argv.index("--seed") + 1]) if "--seed" in sys.argv else 1
    print(json.dumps(build(Path(sys.argv[1]), seed), indent=2))
