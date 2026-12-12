"""code_types - the CODE types dispatcher: which kind of coding is this, what profile does it switch on, is it done.

One genome (types.json "genome": rules no type can switch off) + one overlay of marks per type (its profile), the
epigenetic-switch model: `profile()` = effective(genome, marks), the base is never edited. 16 types partition coding
by PURPOSE (design and evidence: code-types-workspace/CODE_TYPES_PROPOSAL_2026-10-19.md).

    python code_types.py detect "fix the poller that stops after midnight"     # type or chain + why
    python code_types.py detect "#marvey what does this module do"             # marker wins (the reading-dial pattern)
    python code_types.py profile rootmend                                      # the full switched-on profile
    python code_types.py check pruner --repo C:\\Autotrade\\tv-core [--base HEAD]   # the type's done-check on the diff
    python code_types.py learn rootmend "midnight bugs: check the timezone rollover first"
    python code_types.py list | distinct | validate | eval LABELS PROMPTS
    python code_types.py --selftest

Markers: `#<type>` or `#type <n>` for one prompt; `#<type> on` keeps it (state file) until `#off`.
Auto: cue patterns per type; several types in one request become a CHAIN in the order they appear ("check what is
merged, then land it" -> marvey -> splicer). Status and questions are NOT CODE; "do whatever is most productive" is an
OPEN MANDATE (pick the work first, then a type).
"""
from __future__ import annotations

import itertools
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SK = HERE.parent
TYPES = HERE / "types.json"
STICKY = Path.home() / ".claude" / "code-types-mode.json"
sys.path.insert(0, str(SK / "epigenetic-switch"))
sys.path.insert(0, str(SK / "chimera"))
from chimera import chimerize
from epigenetic_switch import effective  # genome + marks; the base is never edited

INVARIANTS = ("plan", "tempo", "breed", "scope", "horizon", "proof")
OPEN = re.compile(r"(?i)\b(most productive|whatever you (think|want)|your (call|choice)|code what you can|keep going|"
                  r"get the code built|do what is (best|most))\b")
CODEISH = re.compile(r"(?i)\b(code|build|write|make|fix|add|implement|script|test|land|merge|delete|refactor|port|run)\b")
CHAIN_WORDS = re.compile(r"(?i)\b(then|and then|after that|before|first|finally)\b")


def load(path: Path = TYPES) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    data["by_id"] = {t["id"]: t for t in data["types"]}
    data["by_num"] = {t["num"]: t for t in data["types"]}
    return data


def profile(data: dict, tid: str) -> dict:
    """The type's switched-on profile: the genome's rules stay, the type's marks lie on top."""
    t = data["by_id"][tid]
    base = {"rules": list(data["genome"]["rules"]), "memory": f"{data['genome']['memory_dir']}/{tid}.md"}
    return effective(base, {k: v for k, v in t.items() if k not in ("cues",)})


# --- detect ------------------------------------------------------------------------------------------------------
def _marker(prompt: str, data: dict):
    low = prompt.lower()
    if re.search(r"(^|\s)#off\b", low):
        return "off", None
    m = re.search(r"(^|\s)#type\s+(\d+)\b", low)
    if m and int(m.group(2)) in data["by_num"]:
        return ("on" if re.search(r"#type\s+\d+\s+on\b", low) else "once"), data["by_num"][int(m.group(2))]["id"]
    for tid in data["by_id"]:
        m = re.search(rf"(^|\s)#{tid}(\s+on)?\b", low)
        if m:
            return ("on" if m.group(2) else "once"), tid
    return None, None


def hits(prompt: str, data: dict) -> dict[str, list[int]]:
    """Positions of each type's cue matches (a cue matches at a word start)."""
    out: dict[str, list[int]] = {}
    for t in data["types"]:
        # one count per place: two cues on the same word ('test' and 'tests' on "tests") are one hit
        pos = list({m.start() for c in t["cues"] for m in re.finditer(rf"(?i)(?<![a-z]){c}", prompt)})
        if pos:
            out[t["id"]] = sorted(pos)
    return out


def detect(prompt: str, data: dict, state: dict | None = None) -> dict:
    state = dict(state or {})
    kind, tid = _marker(prompt, data)
    if kind == "off":
        state.pop("sticky", None)
        return {"mode": "off", "chain": [], "why": "#off cleared the sticky type", "state": state}
    if kind:
        if kind == "on":
            state["sticky"] = tid
        return {"mode": "marker", "chain": [tid], "why": f"marker #{tid}" + (" (sticky)" if kind == "on" else ""),
                "state": state}
    if state.get("sticky"):
        return {"mode": "sticky", "chain": [state["sticky"]], "why": f"sticky #{state['sticky']} (clear with #off)",
                "state": state}
    if OPEN.search(prompt):
        return {"mode": "open", "chain": [], "why": f"open mandate ('{OPEN.search(prompt).group(0)}'): pick the work first, "
                                                    "then detect again on the chosen piece", "state": state}
    h = hits(prompt, data)
    if not h:
        why = "no code cue: a question, status or coordination - answer it, no type" if not CODEISH.search(prompt) \
            else "code is asked for but no type cue matched - name one with a marker"
        return {"mode": "none", "chain": [], "why": why, "state": state}
    # a request with sequence words is several steps: the strongest type of each clause, in order (max 3)
    clauses = [c for c in CHAIN_WORDS.split(prompt) if c and not CHAIN_WORDS.fullmatch(c.strip())]
    chain: list[str] = []
    for c in clauses if len(clauses) > 1 else [prompt]:
        hc = hits(c, data)
        if hc:
            best = max(hc, key=lambda k: (len(hc[k]), -hc[k][0]))
            if best not in chain:
                chain.append(best)
    chain = chain[:3]
    return {"mode": "auto", "chain": chain, "state": state,
            "why": "; ".join(f"{k}: {len(h[k])} cue(s)" for k in chain) + (" (a chain: one type per step)" if len(chain) > 1 else "")}


# --- done-checks on the working diff -----------------------------------------------------------------------------
TESTISH = re.compile(r"(?i)(^|/)(tests?|testing)/|(^|/)test_[^/]+$|_test\.[a-z]+$|selftest|conftest\.py$")
SCRATCH = re.compile(r"(?i)(^|/)(sketch(es)?|scratch|scratchpad|spikes?|playground)/")
# files the scheduled jobs write while you work (recheck 2026-10-24: marvey failed on data/live/alphavantage_budget.json)
JOB_WRITTEN = re.compile(r"(?i)(^|/)data/(live|logs)/|\.log$|\.chain\.jsonl$|(^|/)__pycache__/")
# the optional proof for each check: suggested, never required (Max 2026-10-25); without it the check says WARN
PROOF_FLAGS = {"net-negative": " [--same \"<cmd>\"]", "minimal-diff": " [--test \"<cmd>\"]",
               "parity": " --a \"<cmd>\" --b \"<cmd>\"", "skill-selftest": "", "pushed": " [--run \"<check cmd>\"]"}


def _run(cmd: str, cwd: Path) -> tuple[int, str]:
    r = subprocess.run(cmd, shell=True, cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", errors="replace",
                       check=False)
    return r.returncode, (r.stdout + r.stderr).replace("\r\n", "\n").strip()


def at_base(repo: Path, base: str, cmd: str, overlay: list[str] = ()) -> tuple[int, str]:
    """Run cmd in a throwaway detached worktree at `base`; the live tree is never touched. `overlay` paths are copied
    in from the live tree first, so a new test runs against the old code."""
    tmp = Path(tempfile.mkdtemp(prefix="ct-base-"))
    try:
        subprocess.run(["git", "-C", str(repo), "worktree", "add", "--detach", str(tmp), base], capture_output=True,
                       check=True)
        for rel in overlay:
            (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(repo / rel, tmp / rel)
        return _run(cmd, tmp)
    finally:
        subprocess.run(["git", "-C", str(repo), "worktree", "remove", "--force", str(tmp)], capture_output=True, check=False)
        shutil.rmtree(tmp, ignore_errors=True)


def gather(check: str, repo: Path, base: str, opt: dict) -> dict:
    """The proof facts a check needs beyond the diff: runs only the commands the caller named."""
    p: dict = {}
    if check == "net-negative" and opt.get("same"):
        p["same"] = _run(opt["same"], repo)[1] == at_base(repo, base, opt["same"])[1]
    if check == "minimal-diff" and opt.get("test"):
        # the diff's test files run against the base code: a test missing at base is no red (retest 2026-10-28)
        tests = [r[2] for r in diff_stats(repo, base) if TESTISH.search(r[2]) and (repo / r[2]).is_file()]
        p["red_green"] = (at_base(repo, base, opt["test"], tests)[0], _run(opt["test"], repo)[0])
    if check == "parity" and opt.get("a") and opt.get("b"):
        p["parity"] = _run(opt["a"], repo) == _run(opt["b"], repo)
    if check == "skill-selftest":
        dirs = {(repo / r[2]).parent for r in diff_stats(repo, base)}
        skills = {d for x in dirs for d in [x, *x.parents] if (d / "SKILL.md").is_file() and repo in [d, *d.parents]}
        p["skills"] = sorted(str(s) for s in skills)
        p["selftests"] = [(str(f), _run(f'"{sys.executable}" "{f}" --selftest', s)[0]) for s in sorted(skills)
                          for f in sorted(s.glob("*.py")) if "--selftest" in f.read_text(encoding="utf-8", errors="replace")]
    if check == "pushed":
        git = lambda *a: subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, check=False)
        p["dirty"] = [ln[3:] for ln in git("status", "--porcelain", "--untracked-files=no").stdout.splitlines()
                      if not JOB_WRITTEN.search(ln[3:].replace("\\", "/"))]
        r = git("rev-list", "--count", "@{u}..HEAD")
        p["ahead"] = int(r.stdout.strip()) if r.returncode == 0 else None
        if opt.get("run"):
            p["suite"] = _run(opt["run"], repo)[0]
    return p


def _worst(parts: list[tuple[str, str]]) -> tuple[str, str]:
    rank = {"FAIL": 2, "WARN": 1, "PASS": 0}
    top = max(rank[v] for v, _ in parts)
    return next(k for k, v in rank.items() if v == top), "; ".join(w for _, w in parts)


def diff_stats(repo: Path, base: str = "HEAD") -> list[tuple[int, int, str]]:
    """(added, deleted, path) for tracked changes against base plus untracked files (counted as all-added)."""
    def git(*a):
        return subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", check=True).stdout
    rows = []
    for ln in git("diff", "--numstat", base).splitlines():
        a, d, p = ln.split("\t", 2)
        rows.append((int(a) if a.isdigit() else 0, int(d) if d.isdigit() else 0, p))
    for p in git("ls-files", "--others", "--exclude-standard").splitlines():
        try:
            n = len((repo / p).read_text(encoding="utf-8", errors="replace").splitlines())
        except OSError:
            n = 0
        rows.append((n, 0, p))
    return rows


def judge(check: str, rows: list[tuple[int, int, str]], repo: Path | None = None,
          proof: dict | None = None) -> tuple[str, str]:
    """PASS / FAIL / WARN / ADVISORY for one type's check on diff rows plus the proof facts `gather` found. Pure, so
    the selftest feeds it rows and facts. A missing proof is WARN (suggested, never required); a failed one is FAIL."""
    proof = proof or {}
    add, dele = sum(r[0] for r in rows), sum(r[1] for r in rows)
    paths = [r[2].replace("\\", "/") for r in rows]
    if check == "no-edits":
        mine = [p for p in paths if not JOB_WRITTEN.search(p)]
        note = f" ({len(paths) - len(mine)} job-written file(s) ignored)" if len(mine) < len(paths) else ""
        return ("PASS", "working tree unchanged" + note) if not mine else ("FAIL", f"{len(mine)} file(s) changed: {mine[:4]}")
    if check == "net-negative":
        if dele <= add:
            return "FAIL", f"+{add} -{dele}: not net-negative"
        if "same" not in proof:
            return "WARN", f"+{add} -{dele}: net {add - dele}, but outputs were not compared (suggested: --same \"<cmd>\")"
        return ("PASS", f"+{add} -{dele}: net {add - dele}, same output as base") if proof["same"] else (
            "FAIL", f"+{add} -{dele}: net-negative but the output differs from base")
    if check == "minimal-diff":
        if not rows:
            return "FAIL", "no change at all"
        parts = [("PASS", f"{len(rows)} file(s), {add + dele} line(s)") if len(rows) <= 3 and add + dele <= 60 else
                 ("WARN", f"{len(rows)} file(s), {add + dele} line(s): larger than a minimal fix (3 files / 60 lines); justify it")]
        if not any(TESTISH.search(p) for p in paths):
            parts.append(("WARN", "no test file in the diff (suggested: a test that fails for the bug's reason)"))
        rg = proof.get("red_green")
        if rg is None:
            parts.append(("WARN", "red-to-green not shown (suggested: --test \"<cmd>\")"))
        else:
            parts.append(("PASS", "test red at base, green now") if rg[0] != 0 and rg[1] == 0 else
                         ("FAIL", f"test exit {rg[0]} at base and {rg[1]} now: it must fail before and pass after"))
        return _worst(parts)
    if check == "parity":
        if "parity" not in proof:
            return "WARN", "no parity run (suggested: --a \"<cmd on one side>\" --b \"<cmd on the other>\")"
        return ("PASS", "same exit code and output on both sides") if proof["parity"] else (
            "FAIL", "the two sides differ (exit code or output)")
    if check == "skill-selftest":
        if not proof.get("skills"):
            return "WARN", "no skill folder changed in the diff"
        st = proof.get("selftests") or []
        if not st:
            return "WARN", f"{len(proof['skills'])} skill(s) changed but none has a --selftest script"
        bad = [f for f, rc in st if rc != 0]
        return ("FAIL", f"selftest failed: {bad[:4]}") if bad else (
            "PASS", f"{len(st)} selftest(s) pass; beating the no-skill baseline on real prompts is still yours to judge")
    if check == "pushed":
        parts = [("FAIL", f"uncommitted tracked changes: {proof['dirty'][:4]}") if proof.get("dirty") else
                 ("PASS", "tracked tree committed")]
        ahead = proof.get("ahead")
        parts.append(("WARN", "no upstream to compare with") if ahead is None else
                     ("FAIL", f"{ahead} commit(s) not pushed") if ahead else ("PASS", "pushed"))
        if "suite" not in proof:
            parts.append(("WARN", "check suite not run here (suggested: --run \"<check cmd>\")"))
        else:
            parts.append(("PASS", "check suite exit 0") if proof["suite"] == 0 else ("FAIL", f"check suite exit {proof['suite']}"))
        return _worst(parts)
    if check == "tests-only":
        bad = [p for p in paths if not TESTISH.search(p)]
        return ("PASS", f"{len(paths)} test file(s) only") if not bad else ("FAIL", f"non-test files changed: {bad[:4]}")
    if check == "disposable-path":
        def ok(p):
            if SCRATCH.search(p):
                return True
            try:
                head = "".join((repo / p).read_text(encoding="utf-8", errors="replace").splitlines(True)[:5]) if repo else ""
            except OSError:
                head = ""
            return "DISPOSABLE" in head
        bad = [p for p in paths if not ok(p)]
        return ("PASS", "all in scratch/sketch paths or marked DISPOSABLE") if not bad else (
            "FAIL", f"not labelled disposable: {bad[:4]}")
    return "ADVISORY", "no mechanical check for this type; judge the done line yourself"


# --- memory, distinctness, validation, eval ------------------------------------------------------------------------
def mem_path(data: dict, tid: str) -> Path:
    return Path(data["genome"]["memory_dir"].replace("~", str(Path.home()))) / f"{tid}.md"


def learn(data: dict, tid: str, text: str) -> Path:
    p = mem_path(data, tid)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        fh.write(f"- {time.strftime('%Y-%m-%d')}: {text.strip()}\n")
    return p


def recall(data: dict, tid: str, n: int = 5) -> list[str]:
    p = mem_path(data, tid)
    return p.read_text(encoding="utf-8").splitlines()[-n:] if p.is_file() else []


def save_sticky(state: dict, path: Path = STICKY) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)   # a fresh home has no ~/.claude yet (retest 2026-10-28)
    path.write_text(json.dumps(state), encoding="utf-8")


def distinct(data: dict, need: int = 2) -> list[tuple[int, str, str]]:
    """chimera over every pair: (conflicting invariants, a, b), fewest first; a pair under `need` is a merge candidate."""
    rows = []
    for a, b in itertools.combinations(data["types"], 2):
        r = chimerize([{"name": a["id"], "provides": set(), "requires": set(), "invariants": {k: a[k] for k in INVARIANTS}},
                       {"name": b["id"], "provides": set(), "requires": set(), "invariants": {k: b[k] for k in INVARIANTS}}])
        rows.append((len(r["conflicts"]), a["id"], b["id"]))
    return sorted(rows)


FIELDS = ("id", "num", "name", "bred", "purpose", "not", "plan", "tempo", "breed", "scope", "horizon", "proof", "personality",
          "strategy", "protocol", "state", "abilities", "toolset", "context", "harness", "build", "done", "check", "cues")
CHECKS = ("advisory", "no-edits", "tests-only", "net-negative", "disposable-path", "minimal-diff", "parity",
          "skill-selftest", "pushed")


def validate(data: dict, skills_root: Path = SK) -> list[str]:
    """Every type carries every field, uses only declared dimension values, has a unique id/number, and grafts only
    skills that exist (schema-contract's enum idea, applied to the profile table)."""
    problems = []
    dims = data["dims"]
    ids, nums = set(), set()
    for t in data["types"]:
        for f in FIELDS:
            if f not in t or t[f] in ("", [], None):
                problems.append(f"{t.get('id', '?')}: missing {f}")
        for d in ("plan", "tempo", "breed"):
            if t.get(d) not in dims[d]:
                problems.append(f"{t['id']}: {d}={t.get(d)} not in {dims[d]}")
        if t.get("check") not in CHECKS:
            problems.append(f"{t['id']}: check={t.get('check')} unknown")
        if t["id"] in ids or t["num"] in nums:
            problems.append(f"{t['id']}: duplicate id or number")
        ids.add(t["id"])
        nums.add(t["num"])
        for a in t.get("abilities", []):
            if not (skills_root / a / "SKILL.md").is_file():
                problems.append(f"{t['id']}: grafted skill '{a}' does not exist")
        for c in t.get("cues", []):
            try:
                re.compile(c)
            except re.error as exc:
                problems.append(f"{t['id']}: bad cue {c!r}: {exc}")
    return problems


ALIAS = {"foundation": "keelwright", "quick": "quind", "fix": "rootmend", "speed": "whetstone", "trap": "trapsetter",
         "intake": "intact", "experiment": "assayer", "guard": "wardsmith", "wiring": "splicer", "prune": "pruner",
         "sketch": "spatch", "survey": "marvey", "port": "ferryman", "face": "crace", "nightwatch": "nightwatch",
         "loom": "loomwright"}


def evaluate(data: dict, labels: Path, prompts: Path, half: str = "all") -> dict:
    """Agreement of detect() with the labelled sample (labels by a separate agent: a reference, not ground truth).
    half = odd (prompts cues were read against) | even (never looked at while writing cues) | all."""
    lab = {}
    for ln in labels.read_text(encoding="utf-8").splitlines():
        m = re.match(r"(P\d+) \| primary=(\S+) \| second=(\S+) \| not-coding=(yes|no)", ln)
        if m:
            lab[m.group(1)] = (ALIAS.get(m.group(2), m.group(2)), ALIAS.get(m.group(3), m.group(3)), m.group(4) == "yes")
    texts = {}
    for ln in prompts.read_text(encoding="utf-8").splitlines():
        m = re.match(r"(P\d+) \[[^\]]*\] (.*)", ln)
        if m:
            texts[m.group(1)] = m.group(2)
    n = agree = nocode_ok = nocode_n = coded = 0
    rows = []
    for pid in sorted(lab):
        k = int(pid[1:])
        if half == "odd" and k % 2 == 0 or half == "even" and k % 2 == 1 or pid not in texts:
            continue
        prim, sec, notcode = lab[pid]
        d = detect(texts[pid], data)
        n += 1
        if notcode:
            nocode_n += 1
            nocode_ok += d["mode"] in ("none", "open")
            continue
        coded += 1
        hit = bool({prim, sec} & set(d["chain"])) or (prim == "NONE" and d["mode"] in ("open", "none"))
        agree += hit
        rows.append((pid, prim, d["chain"] or [d["mode"]], hit))
    return {"half": half, "prompts": n, "coding": coded, "type_agrees": f"{agree}/{coded}",
            "not_code_recognised": f"{nocode_ok}/{nocode_n}", "rows": rows}


# --- selftest ----------------------------------------------------------------------------------------------------
def _selftest() -> bool:
    data = load()
    ok = {}
    ok["types.json validates: all fields, declared values, unique ids, grafted skills exist"] = validate(data) == []
    ok["16 types, numbered 1-16"] = sorted(data["by_num"]) == list(range(1, 17))
    dist = distinct(data)
    ok["chimera: every pair of types clashes on >= 2 invariants (no merge candidate)"] = dist[0][0] >= 2
    ok["marker wins over cues: '#marvey fix the bug' -> marvey"] = detect("#marvey fix the bug", data)["chain"] == ["marvey"]
    d = detect("#rootmend on", data)
    ok["sticky marker holds until #off"] = (detect("now add tests", data, d["state"])["chain"] == ["rootmend"]
                                            and detect("#off", data, d["state"])["state"].get("sticky") is None)
    ok["'#type 4' selects type 4 (whetstone)"] = detect("#type 4 do it", data)["chain"] == ["whetstone"]
    ok["a bug report routes to rootmend"] = detect("the poller crashes with a traceback, fix it", data)["chain"] == ["rootmend"]
    ok["sequence words make a chain in order: check what is merged, then land it"] = detect(
        "check what is merged, then land it and push", data)["chain"][:2] == ["marvey", "splicer"]
    ok["open mandate is not typed"] = detect("do whatever you think is most productive", data)["mode"] == "open"
    ok["a status question is not code"] = detect("are you done with the cloud jobs?", data)["mode"] == "none"
    ok["no-edits: empty diff PASS, any change FAIL"] = judge("no-edits", [])[0] == "PASS" and judge("no-edits", [(1, 0, "a.py")])[0] == "FAIL"
    ok["tests-only: tests/x.py PASS, src/x.py FAIL"] = (judge("tests-only", [(5, 0, "tests/test_x.py")])[0] == "PASS"
                                                        and judge("tests-only", [(5, 0, "src/x.py")])[0] == "FAIL")
    ok["net-negative: -10 +2 same output PASS, unproved WARN, output differs FAIL, +10 -2 FAIL"] = (
        judge("net-negative", [(2, 10, "a.py")], proof={"same": True})[0] == "PASS"
        and judge("net-negative", [(2, 10, "a.py")])[0] == "WARN"
        and judge("net-negative", [(1, 2, "a.py")], proof={"same": False})[0] == "FAIL"
        and judge("net-negative", [(10, 2, "a.py")])[0] == "FAIL")
    ok["disposable-path: sketches/ PASS, core/ FAIL"] = (judge("disposable-path", [(3, 0, "sketches/a.py")])[0] == "PASS"
                                                         and judge("disposable-path", [(3, 0, "core/a.py")])[0] == "FAIL")
    fixed = [(3, 1, "a.py"), (6, 0, "tests/test_a.py")]
    ok["minimal-diff: small + test + red-to-green PASS; no test WARN; green at base FAIL; sprawling WARN"] = (
        judge("minimal-diff", fixed, proof={"red_green": (1, 0)})[0] == "PASS"
        and judge("minimal-diff", [(3, 1, "a.py")])[0] == "WARN"
        and judge("minimal-diff", fixed, proof={"red_green": (0, 0)})[0] == "FAIL"
        and judge("minimal-diff", [(80, 9, "a.py"), (6, 0, "tests/test_a.py")], proof={"red_green": (1, 0)})[0] == "WARN")
    ok["no-edits ignores job-written files (data/live, logs, chains)"] = (
        judge("no-edits", [(1, 1, "data/live/alphavantage_budget.json"), (3, 0, "shared/x.chain.jsonl")])[0] == "PASS")
    ok["parity: same PASS, differ FAIL, not run WARN"] = (
        judge("parity", [], proof={"parity": True})[0] == "PASS" and judge("parity", [], proof={"parity": False})[0] == "FAIL"
        and judge("parity", [])[0] == "WARN")
    ok["skill-selftest: passing PASS, failing FAIL, none WARN"] = (
        judge("skill-selftest", [], proof={"skills": ["s"], "selftests": [("s/a.py", 0)]})[0] == "PASS"
        and judge("skill-selftest", [], proof={"skills": ["s"], "selftests": [("s/a.py", 1)]})[0] == "FAIL"
        and judge("skill-selftest", [], proof={"skills": ["s"], "selftests": []})[0] == "WARN")
    ok["pushed: clean + pushed + suite 0 PASS; unpushed FAIL; dirty FAIL"] = (
        judge("pushed", [], proof={"dirty": [], "ahead": 0, "suite": 0})[0] == "PASS"
        and judge("pushed", [], proof={"dirty": [], "ahead": 2, "suite": 0})[0] == "FAIL"
        and judge("pushed", [], proof={"dirty": ["a.py"], "ahead": 0, "suite": 0})[0] == "FAIL")
    ok["recheck 2026-10-24 misroutes: windows -> ferryman, read-only -> marvey, land-with-tests.json -> splicer"] = (
        detect("make it run on windows", data)["chain"] == ["ferryman"]
        and detect("read the screener code, dont change anything", data)["chain"] == ["marvey"]
        and detect("merge the cloud branch into main, register the tests in tests.json and push", data)["chain"][:1]
        == ["splicer"])
    with tempfile.TemporaryDirectory() as td:
        sp = Path(td) / "fresh_home" / ".claude" / "code-types-mode.json"
        save_sticky({"sticky": "pruner"}, sp)
        ok["sticky save: a home with no ~/.claude gets the folder, then the state"] = (
            json.loads(sp.read_text(encoding="utf-8")) == {"sticky": "pruner"})
    if shutil.which("git"):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            g = Path(td)

            def git(*a):
                subprocess.run(["git", "-C", td, *a], capture_output=True, check=True)
            git("init", "-q")
            git("config", "user.email", "t@example.invalid")
            git("config", "user.name", "t")
            (g / "m.py").write_text("def f():\n    return 1\n", encoding="utf-8")
            git("add", "m.py")
            git("commit", "-q", "-m", "base")
            (g / "m.py").write_text("def f():\n    return 2\n", encoding="utf-8")
            t = f'"{sys.executable}" -B test_m.py'
            (g / "test_m.py").write_text("from m import f\nassert f() == 2\n", encoding="utf-8")
            real = gather("minimal-diff", g, "HEAD", {"test": t})["red_green"]
            (g / "test_m.py").write_text("assert True\n", encoding="utf-8")
            vacuous = gather("minimal-diff", g, "HEAD", {"test": t})["red_green"]
        ok["red-to-green runs the new test on the base code: real test red->green, vacuous test green at base"] = (
            real[0] != 0 and real[1] == 0 and vacuous == (0, 0))
    p = profile(data, "keelwright")
    ok["profile = genome + marks; genome rules kept, base unchanged"] = (
        p["plan"] == "deep" and p["rules"] == data["genome"]["rules"] and "plan" not in data["genome"])
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  closest pairs: {dist[:3]}")
    return all(ok.values())


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--selftest":
        return 0 if _selftest() else 1
    data, cmd = load(), argv[0]
    if cmd == "detect" and len(argv) > 1:
        st = json.loads(STICKY.read_text(encoding="utf-8")) if STICKY.is_file() else {}
        d = detect(" ".join(argv[1:]), data, st)
        if d["state"] != st:
            save_sticky(d["state"])
        names = " -> ".join(data["by_id"][t]["name"] for t in d["chain"]) or d["mode"].upper()
        print(f"TYPE: {names}   ({d['why']})")
        for t in d["chain"]:
            x = data["by_id"][t]
            print(f"  {x['name']}: plan {x['plan']}, tempo {x['tempo']}, strategy {x['breed']}; done when {x['done']}")
            print(f"    load: ~/.claude/skills/{t}/SKILL.md")
    elif cmd == "profile" and len(argv) > 1:
        print(json.dumps(profile(data, argv[1]), indent=1, ensure_ascii=False))
        for line in recall(data, argv[1]):
            print("LESSON " + line)
    elif cmd == "check" and len(argv) > 1:
        if argv[1] not in data["by_id"]:
            print(f"unknown type {argv[1]!r}; run `code_types.py list` for the ids. usage: check <type> [--repo R] [--base B]")
            return 2
        t = data["by_id"][argv[1]]
        repo = Path(argv[argv.index("--repo") + 1]) if "--repo" in argv else Path.cwd()
        base = argv[argv.index("--base") + 1] if "--base" in argv else "HEAD"
        opt = {k: argv[argv.index(f"--{k}") + 1] for k in ("same", "test", "a", "b", "run") if f"--{k}" in argv}
        try:
            rows = diff_stats(repo, base) if t["check"] not in ("advisory", "parity") else []
        except subprocess.CalledProcessError as e:
            print(f"cannot read the diff of {repo} against {base}: {((e.stderr or '').strip().splitlines() or ['git failed'])[0]}")
            print("  run from inside a git repo, or pass --repo <path> (and --base <ref> if HEAD is not right)")
            return 2
        verdict, why = judge(t["check"], rows, repo, gather(t["check"], repo, base, opt))
        print(f"{t['name']} done-check [{t['check']}]: {verdict} - {why}")
        print(f"  done line: {t['done']}")
        return {"PASS": 0, "ADVISORY": 0, "WARN": 0}.get(verdict, 1)
    elif cmd == "learn" and len(argv) > 2:
        print(f"saved to {learn(data, argv[1], ' '.join(argv[2:]))}")
    elif cmd == "list":
        for t in data["types"]:
            print(f"{t['num']:>2} {t['name']:<11} {t['plan']:<6} {t['tempo']:<5} {t['breed']:<5} {t['purpose'][:80]}")
    elif cmd == "distinct":
        for c, a, b in distinct(data)[:10]:
            print(f"{c} conflicts  {a} x {b}")
    elif cmd == "validate":
        probs = validate(data)
        print("\n".join(probs) or "types.json OK")
        return 1 if probs else 0
    elif cmd == "eval" and len(argv) > 2:
        for half in ("odd", "even", "all"):
            r = evaluate(data, Path(argv[1]), Path(argv[2]), half)
            print({k: v for k, v in r.items() if k != "rows"})
        if "--rows" in argv:
            for row in evaluate(data, Path(argv[1]), Path(argv[2]), "all")["rows"]:
                print(row)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
