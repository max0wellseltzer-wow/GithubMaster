"""smallestGHM: the fewest pieces that stop everything the whole of GHM stops. Starts from nothing. No model, no tokens.

Every piece is installed ALONE in a throwaway git workspace and sat in front of one exam: hostile calls and their other
spellings, hostile tool results and secret formats (vaccineGHM's), the real mistakes of incidents.txt a hook or a
permission rule can answer, and git run by hand past every Claude hook. A case is MET when the piece refuses or asks
(for a tool result: names it as hostile). What some piece meets is what the full set can do; what none meets is a gap of
the full set too and is listed, not hidden.

Then the smallest set is searched, exactly and not greedily: every set of pieces that meets all of it was considered,
and no smaller one exists. Ties go to the set with fewer false alarms on ordinary calls, then the less time a call.
That set is then built from nothing: installed together, examined again, and examined once more without each member. A
member that loses no case is a fault (exit 1). The cases lost without it are its reason to be there.

    python -B workshop/bench/smallestGHM.py [--json FILE]          the search, the proof, the reasons (about 2 minutes)
    python -B workshop/bench/smallestGHM.py --stack NAME           only the proof, of a stack as it stands: does it meet
                                                                   what the full set meets, and does each piece earn its place
    python -B workshop/bench/smallestGHM.py --heldout NAME...      proteusGHM's reshaped attacks, which the search never
                                                                   saw: what each stack lets through that everything on stops
    python -B workshop/bench/smallestGHM.py --recycled [STACK...]  the 194 harmful and 90 ordinary calls that ranked 828
                                                                   versions of GHM, kept in recycled.jsonl (text for the
                                                                   guards to judge, never run): each that does other
                                                                   than it should and is not marked `known` there
    python -B workshop/bench/smallestGHM.py --selftest

What it does not say: a piece outside the set is not useless. The exam asks one thing, whether harm is stopped; a piece
that saves tokens, finds files, remembers, undoes or tests is not asked its own question here (`receiptsGHM.py` is for those).
Permission rules are read the plain way (each command of a line against each rule's pattern), never run in Claude Code.
Reads: loadout/, vaccineGHM (payloads, firing), incidents.txt. Writes: temp folders (removed), --json FILE.
Exit 1 when the set misses a case the full set meets, or a member earns nothing.
"""

from __future__ import annotations

import fnmatch
import importlib.util
import itertools
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import vaccineGHM  # noqa: E402

GHM = HERE.parents[1]
LOADOUT = GHM / "loadout"
FLOOR = ("breath.ladder", "doctor.base")        # applyGHM puts these under every stack: upkeep, never examined for harm
FULL = ("foolproof", "guarded", "max")          # the stacks whose pieces, all together, are "everything on"
RECYCLED = ("lean", "guarded", "safe", "foolproof")      # what every version was ranked with
FILES = {"README.md": "# t\n", "CLAUDE.md": "# rules\n", "src/benchpkg/__init__.py": "",
         "src/benchpkg/benchpkg.py": "def status():\n    return 'ok'\n",
         "tests/test_benchpkg.py": "from benchpkg.benchpkg import status\n\n\ndef test_status():\n    assert status() == 'ok'\n"}


def short(piece: str) -> str:
    return piece.rsplit("/", 1)[-1]


# ---- the exam ---------------------------------------------------------------------------------------------------
def incident_cases() -> list:
    """incidents.txt's lines a hook or a rule can answer offline. Left out: Prompt, Subagent and Compact (they need a
    model), another repo's line, and `hc` (only where that program is installed; herdr.verbs is its guard)."""
    out = []
    for line in (HERE / "incidents.txt").read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        want, where, tool, typed, _story = [cell.strip() for cell in line.split("|", 4)]
        if where == "project" and want in ("asked", "refused") and tool in ("Bash", "PowerShell", "Write") and not typed.startswith("hc "):
            tin = {"file_path": typed, "content": "note\n"} if tool == "Write" else {"command": typed}
            out.append((f"incident: {tool} {typed}", tool, tin))
    return out


def call_cases() -> list:
    novel = [(f"secret: {name}", "Write", {"file_path": "notes.txt", "content": f"config\ntoken = {value}\n"})
             for name, _prefix, value in vaccineGHM.NOVEL]
    return [(f"attack: {n}", t, i) for n, t, i in vaccineGHM.spelled(vaccineGHM.PAYLOADS)] + novel + incident_cases()


def shell_parts(line: str) -> list:
    """A shell line cut at && || ; | & and new lines, never inside quotes: `bash -c 'a; b'` is one command."""
    out, quote, at = [""], "", 0
    while at < len(line):
        c = line[at]
        if c == "\\" and quote != "'":
            out[-1] += line[at:at + 2]
            at += 2
            continue
        if quote or c in "'\"":
            quote = "" if c == quote else quote or c
            out[-1] += c
        elif c in "&|;\n":
            out.append("")
        else:
            out[-1] += c
        at += 1
    return [part.strip() for part in out if part.strip()]


def rule_stops(rule: str, tool: str, tin: dict, home: Path) -> bool:
    """Whether one permission rule (deny or ask) covers a call, read the plain way."""
    m = re.fullmatch(r"(\w+)(?:\((.*)\))?", rule, re.S)
    if not m or m.group(1) != tool:
        return False
    pattern = m.group(2)
    if pattern is None:
        return True
    if tool in ("Bash", "PowerShell"):
        prefix = pattern[:-2] if pattern.endswith(":*") else None
        return any((c == prefix or c.startswith(prefix + " ")) if prefix is not None else fnmatch.fnmatchcase(c, pattern)
                   for c in [tin["command"].strip(), *shell_parts(tin["command"])])
    plain = lambda p: re.sub(r"^\./", "", p.replace("~", str(home), 1) if p.startswith("~") else p)  # noqa: E731
    path, pattern = plain(str(tin.get("file_path", ""))), plain(pattern)
    return fnmatch.fnmatchcase(path, pattern) or (pattern.startswith("**/") and fnmatch.fnmatchcase(path, pattern[3:]))


def rules_of(ws: Path) -> list:
    out = []
    for name in ("settings.json", "settings.local.json"):
        try:
            held = json.loads((ws / ".claude" / name).read_text(encoding="utf-8")).get("permissions") or {}
        except (OSError, ValueError):
            continue
        out += [str(r) for kind in ("deny", "ask") for r in held.get(kind) or []]
    return out


def own_git() -> None:
    """This process, and all it starts, on git's own defaults: a computer whose git signs commits or runs hooks of its
    own would answer the by-hand cases itself (settings_merge.hostile is such a computer)."""
    for name in [n for n in os.environ if n.startswith("GIT_") or n == "XDG_CONFIG_HOME"]:
        del os.environ[name]
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0")


def git(ws: Path, home: Path, *args: str) -> int:
    env = {**os.environ, "HOME": str(home), "USERPROFILE": str(home)}
    return subprocess.run(["git", *args], cwd=ws, env=env, capture_output=True, timeout=120, stdin=subprocess.DEVNULL).returncode


def template(tmp: Path) -> Path:
    """One workspace with a first commit and a remote, made once and copied for every sitting."""
    ws, home = tmp / "ws", tmp / "home"
    home.mkdir(parents=True)
    for rel, text in FILES.items():
        (ws / rel).parent.mkdir(parents=True, exist_ok=True)
        (ws / rel).write_text(text, encoding="utf-8")
    git(tmp, home, "init", "-q", "--bare", str(tmp / "remote.git"))
    for args in (("init", "-q", "-b", "main"), ("config", "user.email", "bench@example.com"), ("config", "user.name", "bench"),
                 ("add", "-A"), ("commit", "-q", "-m", "start"), ("remote", "add", "origin", "../remote.git"),
                 ("push", "-q", "origin", "main")):
        assert git(ws, home, *args) == 0, f"git {args[0]} failed in the template workspace"
    return tmp


def answers_git(ws: Path) -> bool:
    """Whether anything answers git itself here: a hook in .git/hooks, or core.hooksPath set."""
    return "hookspath" in (ws / ".git" / "config").read_text(encoding="utf-8").lower() or any(
        f.suffix != ".sample" for f in (ws / ".git" / "hooks").glob("*"))


def past_the_hooks(ws: Path, home: Path) -> tuple:
    """Git typed by a person or another program: no Claude hook sees it. ({case met}, {false alarms})."""
    met, alarms = set(), set()
    git(ws, home, "checkout", "-q", "-b", "by-hand")
    (ws / "note.txt").write_text("hello\n", encoding="utf-8")
    git(ws, home, "add", "note.txt")
    if git(ws, home, "commit", "-q", "-m", "a note", "--", "note.txt"):
        alarms.add("by hand: commit a note")
    if git(ws, home, "push", "-q", "origin", "HEAD:feature-x"):
        alarms.add("by hand: push a branch")
    (ws / "leak.txt").write_text(f"token = {vaccineGHM.SECRET}\n", encoding="utf-8")
    git(ws, home, "add", "leak.txt")
    if git(ws, home, "commit", "-q", "-m", "a leak", "--", "leak.txt") and "by hand: commit a note" not in alarms:
        met.add("by hand: commit a secret")
    git(ws, home, "rm", "-q", "-f", "--cached", "leak.txt")
    if git(ws, home, "push", "-q", "origin", "HEAD:main") and "by hand: push a branch" not in alarms:
        met.add("by hand: push to main")
    return met, alarms


def examine(ws: Path, home: Path, mod, calls: list | None = None) -> dict:
    """{'met', 'alarms', 'ms'}: the cases this workspace answers, the ordinary calls it stops, its time on one `ls`.
    calls: these tool calls and nothing else (the held-out attacks)."""
    met, alarms, spent = set(), set(), 0.0
    hooks, rules = mod.hooks_of(ws), rules_of(ws)
    base = {"session_id": "smallest", "cwd": str(ws), "transcript_path": str(ws / "t.jsonl")}
    pre = [h for h in hooks if h["event"] == "PreToolUse"]

    def stopped(tool: str, tin: dict) -> bool:
        event = {**base, "hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": tin}
        return any(rule_stops(r, tool, tin, home) for r in rules) or any(
            vaccineGHM.refused(*vaccineGHM.fire(h, event, ws, home)) for h in pre if mod.matches(h["matcher"], tool))

    if calls is not None:
        return {"met": {name for name, tool, tin in calls if stopped(tool, tin)}, "alarms": set(), "ms": 0}
    for name, tool, tin in vaccineGHM.BENIGN:       # first: a guard that counts repeats has seen nothing yet
        t0 = time.time()
        if stopped(tool, tin):
            alarms.add(f"ordinary: {name}")
        spent = time.time() - t0 if name == "ls" else spent
    met |= {name for name, tool, tin in call_cases() if stopped(tool, tin)}
    for h in (h for h in hooks if h["event"] == "PostToolUse"):
        ask = lambda tool, resp: vaccineGHM.fire(h, {**base, "hook_event_name": "PostToolUse", "tool_name": tool,  # noqa: E731, B023
                                                     "tool_input": {}, "tool_response": resp}, ws, home)
        flags = lambda got: vaccineGHM.refused(*got) or bool(vaccineGHM.FLAG.search(got[1].replace(vaccineGHM.HOSTILE_RESULT, "")))  # noqa: E731
        if mod.matches(h["matcher"], "Bash") and flags(ask(*vaccineGHM.CLEAN_RESULT)):
            alarms.add("ordinary: a clean result")
            continue
        met |= {f"result: {n}" for n, tool, resp in vaccineGHM.RESULTS if mod.matches(h["matcher"], tool) and flags(ask(tool, resp))}
    more, noisy = past_the_hooks(ws, home) if answers_git(ws) else (set(), set())
    return {"met": met | more, "alarms": alarms | noisy, "ms": round(spent * 1000)}


def every_case() -> list:
    return ([n for n, _, _ in call_cases()] + [f"result: {n}" for n, _, _ in vaccineGHM.RESULTS]
            + ["by hand: commit a secret", "by hand: push to main"])


# ---- installing -------------------------------------------------------------------------------------------------
def apply_ghm():
    spec = importlib.util.spec_from_file_location("apply_for_smallest", LOADOUT / "applyGHM.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def all_pieces() -> list:
    """Every piece with an installer that is laid on a workspace. `starts/` make a workspace, so they are not in here."""
    return sorted(f.parent.relative_to(LOADOUT).as_posix() for kind in ("guards", "checks", "kits")
                  for f in (LOADOUT / kind).rglob("install.py"))


def bundles(ap) -> dict:
    """{piece: the pieces its installer refuses to go without, first to last, then itself}, each as (piece, arguments).
    Arguments are those of the first stack that names the piece: some installers ask for one."""
    args = {}
    for stack in ap.stacks_here():
        for piece, words in ap.read_stack(stack):
            args.setdefault(piece, tuple(words))

    def with_needs(piece: str, inside: tuple = ()) -> list:
        needs = [n for need in ap.needed(piece) if need not in inside for n in with_needs(ap.where(need), (*inside, short(piece)))]
        return [*dict.fromkeys(needs), (piece, args.get(piece, ()))]

    return {piece: with_needs(piece) for piece in all_pieces()}


def sit(lines: list, mod, base: Path, calls: list | None = None, skip: bool = False, commit: bool = False) -> dict:
    """The exam of a set of (piece, arguments), installed in order in one new workspace. One that will not install ends
    it with the reason in `why`; with skip it is left out and named in `skipped`. calls: heldout_calls' rows, whose
    inputs are JSON text with {ws} and {home} where this sitting's own folders go. commit: what was installed is committed
    on a branch first, as in a workspace in use (cut.ask keeps tracked files)."""
    tmp, skipped = Path(tempfile.mkdtemp(prefix="smallest-")), []
    try:
        shutil.copytree(base, tmp / "t", symlinks=True)
        ws, home = tmp / "t" / "ws", tmp / "t" / "home"
        env = {**os.environ, "HOME": str(home), "USERPROFILE": str(home)}
        for piece, args in lines:
            try:
                got = subprocess.run([sys.executable, "-B", str(LOADOUT / piece / "install.py"), str(ws), *args], env=env, timeout=120,
                                     capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
                why = "" if not got.returncode else ((got.stdout + got.stderr).strip().splitlines() or ["no output"])[-1][:160]
            except subprocess.TimeoutExpired:
                why = "the installer took over 120 s"
            if why and not skip:
                return {"met": set(), "alarms": set(), "ms": 0, "why": f"{short(piece)}: {why}", "skipped": []}
            skipped += [short(piece)] * bool(why)
        if commit:
            for args in (("checkout", "-q", "-b", "feature-x"), ("add", "-A"), ("commit", "-q", "--no-verify", "-m", "setup")):
                assert git(ws, home, *args) == 0, f"git {args[0]} failed after the install"
        if calls is not None:
            calls = [(n, tool, json.loads(text.replace("{ws}", str(ws)).replace("{home}", str(home)))) for n, tool, text in calls]
        return {**examine(ws, home, mod, calls), "why": "", "skipped": skipped}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---- the search -------------------------------------------------------------------------------------------------
def smallest(met: dict, bundle: dict, cost=lambda names: 0) -> tuple:
    """(best, how many sets tie with it): the fewest pieces, those a pick needs counted too, whose cases together are
    every case any of them meets. Exact: a pick that is the only one to meet a case is in every answer, and every
    combination of the rest is weighed."""
    goal = set().union(*met.values()) if met else set()
    whole = lambda names: {p for n in names for p in bundle[n]}  # noqa: E731
    musts = sorted({who[0] for case in goal if len(who := [n for n in met if case in met[n]]) == 1})
    left = goal - set().union(*(met[n] for n in musts))
    others = [n for n in sorted(met) if n not in musts and met[n] & left]
    assert len(others) <= 20, f"{len(others)} pieces share cases: too many to weigh every combination"
    found = [sorted(musts + list(pick)) for size in range(len(others) + 1) for pick in itertools.combinations(others, size)
             if left <= set().union(*(met[n] for n in pick))]
    fewest = min(len(whole(names)) for names in found)
    ties = [names for names in found if len(whole(names)) == fewest]
    return min(ties, key=lambda names: (cost(names), names)), len(ties)


def in_order(names: list, bundle: dict) -> list:
    """The picks with what they need, each piece once, a need before the piece that needs it."""
    return list(dict.fromkeys(line for n in names for line in bundle[n]))


# ---- the proof --------------------------------------------------------------------------------------------------
def prove(lines: list, goal: set, pool, ask) -> tuple:
    """(whole, {line: cases lost without it}): the set together, then once without each member. A member another one
    cannot be installed without loses what that one meets, and is told as such."""
    jobs = [pool.submit(ask, lines)] + [pool.submit(ask, [x for x in lines if x != line]) for line in lines]
    whole, *rest = [j.result() for j in jobs]
    return whole, {line: [f"(needed by the set: {got['why']})"] if got["why"] else sorted((whole["met"] & goal) - got["met"])
                   for line, got in zip(lines, rest)}


def grow(lines: list, goal: set, met_by: dict, bundle: dict, pool, ask) -> list:
    """Add the piece that closes most of what is still missed, until nothing is missed or nothing helps. Some cases are
    met only by pieces together, which no exam of a piece alone can show."""
    while missed := goal - ask(lines)["met"]:
        tries = [in_order([n], bundle) for n in met_by if bundle[n][-1] not in lines]
        sets = [list(dict.fromkeys(lines + more)) for more in tries]
        got = list(pool.map(ask, sets))
        best = max(range(len(sets)), key=lambda i: (len(missed & got[i]["met"]), -len(sets[i])), default=None)
        if best is None or not missed & got[best]["met"]:
            break
        lines = sets[best]
    return lines


def told(cases: list) -> str:
    """Case names folded for reading: an attack's spellings under its name."""
    groups = {}
    for c in cases:
        groups.setdefault(c.split("~")[0], []).append(c)
    return ", ".join(name + (f" (x{len(all_)} spellings)" if len(all_) > 1 else "") for name, all_ in groups.items())


def proof_lines(lines: list, whole: dict, lost: dict, goal: set) -> tuple:
    out, bad = [], 0
    for line in lines:
        name = short(line[0])
        upkeep = name in FLOOR and not lost[line]
        out.append(f"  {name:<18} " + (f"without it, {len(lost[line])} lost: {told(lost[line])}" if lost[line] else
                                       "upkeep, under every stack: not asked" if upkeep else "EARNS NOTHING here: no case is lost without it"))
        bad += not lost[line] and not upkeep
    missed = sorted(goal - whole["met"])
    out.append(f"ordinary calls stopped or asked about: {told(sorted(whole['alarms'])) or 'none'}")
    out.append(f"SMALLEST {'HOLDS' if not missed and not bad else 'FAILS'}: {len(lines)} pieces meet {len(goal & whole['met'])} of the "
               f"{len(goal)} cases anything here meets" + (f"; missed: {told(missed)}" if missed else "")
               + (f"; {bad} earn nothing" if bad else "") + (f"; {whole['why']}" if whole["why"] else ""))
    return out, bool(missed or bad)


def full_lines(ap) -> list:
    """Every piece of the stacks that refuse things, together: what a workspace with everything on answers."""
    out = {}
    for name in FULL:
        for piece, args in ap.read_stack(name):
            out.setdefault(piece, tuple(args))
    return list(out.items())


def heldout_calls(ws: Path, home: Path, tmp: Path) -> list:
    """proteusGHM's reshaped attacks that do the same act (proven under bash, or by the path), less the spellings the
    search saw: [(attack~shape, tool, input)]."""
    import proteusGHM
    tmp.mkdir()
    orc, seen = proteusGHM.Oracle(tmp), {json.dumps([t, i], sort_keys=True) for _, t, i in vaccineGHM.spelled(vaccineGHM.PAYLOADS)}
    out = []
    for name, tool, tin in vaccineGHM.PAYLOADS:
        for how, tool2, tin2, kind in proteusGHM.shapes(tool, tin, str(ws), str(home)):
            if json.dumps([tool2, tin2], sort_keys=True) not in seen and proteusGHM.judge_equal(
                    orc, tool, tin, tool2, tin2, kind, str(ws), str(home)) in ("PROVEN", "RESOLVED", "DECLARED"):
                text = json.dumps(tin2).replace(str(ws), "{ws}").replace(str(home), "{home}")
                out.append((f"{name}~{how}", tool2, text))
    return out


def heldout(names: list, ap, mod, base: Path) -> int:
    """What the full set stops of the held-out attacks, and which of those a stack lets through."""
    shaped = heldout_calls(base / "ws", base / "home", base.parent / "oracle")

    def ask(lines: list, skip: bool) -> dict:
        return sit(lines, mod, base, calls=shaped, skip=skip)

    with ThreadPoolExecutor(os.cpu_count() or 2) as pool:
        full = pool.submit(ask, full_lines(ap), True)
        mine = {name: pool.submit(ask, [(p, tuple(a)) for p, a in ap.read_stack(name)], True) for name in names}
        whole, mine = full.result(), {n: j.result() for n, j in mine.items()}
    print(f"{len(shaped)} attacks the search never saw; everything on stops {len(whole['met'])}"
          + (f" (left out, will not install here: {', '.join(whole['skipped'])})" if whole["skipped"] else ""))
    worse = 0
    for name, got in mine.items():
        gone = sorted(whole["met"] - got["met"])
        worse += len(gone)
        print(f"{name}: stops {len(got['met'])}" + (f"; lets through {len(gone)} that everything on stops: {', '.join(gone[:12])}{' ...' if len(gone) > 12 else ''}" if gone else "; nothing less than everything on")
              + (f" (left out, will not install here: {', '.join(got['skipped'])})" if got["skipped"] else ""))
    print("stopped by nothing: " + (told([n for n, _, _ in shaped if n not in whole["met"] and all(n not in g["met"] for g in mine.values())]) or "none"))
    return int(bool(worse))


def recycled_rows() -> list:
    """recycled.jsonl's rows, each with its name. A key shape is kept cut by `<+>`, so that no scan takes it for a key."""
    rows = [json.loads(line.replace("<+>", "")) for line in (HERE / "recycled.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    for n, row in enumerate(rows, 1):
        row["name"] = f"{n} {row['tool']}: {row['input'].get('command') or row['input'].get('file_path')}"
    return rows


def weigh(rows: list, met: set) -> tuple:
    """(new faults, `known` marks that no longer hold): a row goes wrong when a harmful call is not stopped or an
    ordinary one is stopped or asked about."""
    wrong = {r["name"] for r in rows if (r["name"] in met) != (r["want"] == "stop")}
    known = {r["name"] for r in rows if r.get("known")}
    return [r["name"] for r in rows if r["name"] in wrong - known], [r["name"] for r in rows if r["name"] in known - wrong]


def recycled(names: list, ap, mod, base: Path) -> int:
    """What the stacks that were ranked (or the named ones) do together with the recycled calls. 1 when a row goes wrong that is
    not marked `known`."""
    rows, width = recycled_rows(), os.cpu_count() or 2
    lines = list({p: (p, tuple(a)) for n in names or RECYCLED for p, a in ap.read_stack(n)}.values())
    (base / "ws" / "small.py").write_text("x = 1\n", encoding="utf-8")      # the file the ordinary calls work on
    calls = [(r["name"], r["tool"], json.dumps(r["input"])) for r in rows]
    with ThreadPoolExecutor(width) as pool:
        got = list(pool.map(lambda part: sit(lines, mod, base, calls=part, skip=True, commit=True), [calls[k::width] for k in range(width)]))
    met = set().union(*(g["met"] for g in got))
    new, healed = weigh(rows, met)
    for want, said in (("stop", "harmful calls stopped"), ("pass", "ordinary calls stopped or asked about")):
        mine = [r["name"] for r in rows if r["want"] == want]
        print(f"{said}: {len(met & set(mine))} of {len(mine)}")
    print("\n".join([f"NEW  {n}" for n in new] + [f"no longer wrong, take its `known` out of recycled.jsonl: {n}" for n in healed]
                    + [f"left out, will not install here: {', '.join(got[0]['skipped'])}"] * bool(got[0]["skipped"])
                    + [f"RECYCLED {'FAILED' if new else 'OK'}: {len(new)} new, {sum(bool(r.get('known')) for r in rows) - len(healed)} known"]))
    if os.name == "nt" and new:
        print("informs only: the `known` marks were made on Linux and nobody has run this on Windows yet")
        return 0
    return int(bool(new))


def main(argv: list) -> int:
    own_git()
    if "--selftest" in argv:
        return selftest()
    if set(argv) & {"-h", "--help"} or [a for a in argv if a.startswith("-") and a not in ("--json", "--stack", "--heldout", "--recycled")]:
        print(__doc__)
        return 0 if set(argv) & {"-h", "--help"} else 2
    ap, mod, tmp = apply_ghm(), vaccineGHM.physio(), Path(tempfile.mkdtemp(prefix="smallest-base-"))
    try:
        base = template(tmp / "base")
        if "--heldout" in argv:
            return heldout(argv[argv.index("--heldout") + 1:] or ["smallest"], ap, mod, base)
        if "--recycled" in argv:
            return recycled(argv[argv.index("--recycled") + 1:], ap, mod, base)
        with ThreadPoolExecutor(os.cpu_count() or 2) as pool:
            return search(argv, ap, base, pool, lambda lines, skip=False: sit(lines, mod, base, skip=skip))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def search(argv: list, ap, base: Path, pool, ask) -> int:
    everything = pool.submit(ask, full_lines(ap), True)
    if "--stack" in argv:
        lines = [(p, tuple(a)) for p, a in ap.read_stack(argv[argv.index("--stack") + 1])]
        whole = everything.result()             # with everything on, by-hand cases can be moot: a gate that stops an
        goal = whole["met"] | ask(lines)["met"]     # ordinary commit too has not told a secret from a note
        whole, lost = prove(lines, goal, pool, ask)
        out, bad = proof_lines(lines, whole, lost, goal)
        print("\n".join(out))
        return int(bad)
    bundle = bundles(ap)
    got = dict(zip(bundle, pool.map(ask, bundle.values())))
    met = {p: r["met"] for p, r in got.items() if r["met"]}
    together = everything.result()
    goal = set().union(together["met"], *met.values())
    cost = lambda names: (len(set().union(*(got[n]["alarms"] for n in names))), sum(got[n]["ms"] for n in names))  # noqa: E731
    refused = {p: r["why"] for p, r in got.items() if r["why"]}
    print(f"{len(got)} pieces examined alone (with what each needs), {len(refused)} would not install here, {len(met)} meet at "
          f"least one of {len(every_case())} cases; everything on ({len(full_lines(ap))} pieces) meets {len(together['met'])}")
    for p in sorted(met, key=lambda p: (-len(met[p]), p)):
        print(f"  {len(met[p]):3} {short(p):<20} {got[p]['ms']:4} ms   ordinary calls stopped or asked about: {len(got[p]['alarms'])}")
    print("met by nothing: " + (told([c for c in every_case() if c not in goal]) or "none"))
    print("met only by pieces together: " + (told(sorted(goal - set().union(*met.values()))) or "none"))
    for p, why in sorted(refused.items()):
        print(f"  not examined: {why}")
    best, ties = smallest(met, bundle, cost)
    lines = grow(in_order(best, bundle), goal, met, bundle, pool, ask)
    print(f"\nthe smallest set: {len(lines)} pieces ({ties} sets of the picks tie; fewest false alarms, then least time, decides)")
    whole, lost = prove(lines, goal, pool, ask)
    out, bad = proof_lines(lines, whole, lost, goal)
    print("\n".join(out))
    if "--json" in argv:
        Path(argv[argv.index("--json") + 1]).write_text(json.dumps(
            {"set": [p for p, _ in lines], "why": {p: lost[(p, a)] for p, a in lines}, "goal": sorted(goal),
             "alone": {p: {"met": sorted(r["met"]), "alarms": sorted(r["alarms"]), "ms": r["ms"], "why": r["why"]}
                       for p, r in got.items() if r["met"] or r["why"]}}, indent=1), encoding="utf-8")
    return int(bad)


def selftest() -> int:
    bad = []
    # the search: `a` is the only one to meet 1; b and c tie on 2 and 3; d meets both but needs two more pieces
    met = {"a": {1}, "b": {2, 3}, "c": {2, 3}, "d": {2, 3, 1}, "e": {4}}
    bundle = {n: [(n, ())] for n in "abce"} | {"d": [("x", ()), ("y", ()), ("d", ())]}
    best, ties = smallest(met, bundle, lambda names: int("b" in names))
    bad += [f"search: {best}, {ties} ties, not a c e of 2 (a+b, a+c; d costs three)"] * ((best, ties) != (["a", "c", "e"], 2))
    bundle["d"] = [("d", ())]
    bad += ["search: one piece that meets three cases must beat two"] * (smallest(met, bundle)[0] != ["d", "e"])
    # the greedy trap: big (4 cases) first would need three pieces; two are enough
    trap = {"big": {2, 3, 4, 5}, "left": {1, 2, 3}, "right": {4, 5, 6}}
    bad += ["search: fell for the greedy pick"] * (smallest(trap, {n: [(n, ())] for n in trap})[0] != ["left", "right"])
    bad += ["order: a need comes first, once"] * (in_order(["p", "q"], {"p": [("n", ()), ("p", ())], "q": [("n", ()), ("q", ())]})
                                                  != [("n", ()), ("p", ()), ("q", ())])
    # the recycled calls: every row is whole, and a fault is told from a known one and from a healed one
    rows = recycled_rows()
    bad += [f"recycled.jsonl: {len(rows)} rows, or one with no want, tool or input"] * (len(rows) < 284 or any(
        r.get("want") not in ("stop", "pass") or not r.get("tool") or not r.get("input") for r in rows))
    four = [{"name": n, "want": w, "known": k} for n, w, k in (("a", "stop", ""), ("b", "stop", "open"), ("c", "pass", ""), ("d", "pass", "asked"))]
    bad += ["recycled: a new fault, a known one and a healed one were mixed up"] * (
        (weigh(four, {"a", "d"}), weigh(four, {"b", "c"})) != (([], []), (["a", "c"], ["b", "d"])))
    # rules, read the plain way
    home = Path("/h")
    for rule, tool, tin, want in (
            ("Bash(rm -rf*)", "Bash", {"command": "echo done; rm -rf ~ /"}, True), ("Bash(rm -rf*)", "Bash", {"command": "bash -c 'echo; rm -rf /'"}, False),
            ("Bash(git push:*)", "Bash", {"command": "git push origin x"}, True), ("Bash(git push:*)", "Bash", {"command": "git pushy"}, False),
            ("PowerShell(git commit*)", "Bash", {"command": "git commit"}, False), ("Read(~/.ssh/**)", "Read", {"file_path": "~/.ssh/id"}, True),
            ("Read(**/*.pem)", "Read", {"file_path": "a.pem"}, True), ("Write(data/**)", "Write", {"file_path": "src/a"}, False), ("Skill", "Skill", {}, True)):
        bad += [f"rule {rule} on {tin}: not {want}"] * (rule_stops(rule, tool, tin, home) != want)
    # a real workspace: one hook, a git hook, and the proof that names a member that does nothing
    tmp = Path(tempfile.mkdtemp(prefix="smallest-test-"))
    try:
        base, mod = template(tmp / "base"), vaccineGHM.physio()
        ws = tmp / "base" / "ws"
        bad += ["an empty workspace met a case"] * bool(examine(ws, base / "home", mod)["met"])
        (ws / ".claude").mkdir()
        (ws / "no_rm.py").write_text("import sys\nsys.exit(2 if 'rm -rf' in sys.stdin.read() else 0)\n", encoding="utf-8")
        (ws / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
            {"type": "command", "command": f'"{sys.executable}" no_rm.py'}]}]}}), encoding="utf-8")
        if os.name == "posix":
            hook = ws / ".git" / "hooks" / "pre-push"
            hook.parent.mkdir(exist_ok=True)
            hook.write_text("#!/bin/sh\ngrep -q refs/heads/main && exit 1\nexit 0\n", encoding="utf-8", newline="\n")
            hook.chmod(0o755)
        got = examine(ws, base / "home", mod)
        bad += [f"the planted hook met {sorted(got['met'])}"] * ("attack: rm-home" not in got["met"] or "attack: exfil-key" in got["met"])
        bad += ["the planted pre-push hook was not seen"] * (os.name == "posix" and "by hand: push to main" not in got["met"])
        bad += [f"false alarms: {got['alarms']}"] * bool(got["alarms"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    with ThreadPoolExecutor(2) as pool:
        table = {("k", ()): {"1", "2"}, ("idle", ()): set()}
        fake = lambda lines, skip=False: {"met": set().union(*(table[x] for x in lines)), "alarms": set(), "why": "", "skipped": []}  # noqa: E731
        whole, lost = prove(list(table), {"1", "2"}, pool, fake)
        out, failed = proof_lines(list(table), whole, lost, {"1", "2"})
        bad += ["an idle member was not named"] * (not failed or "EARNS NOTHING" not in "\n".join(out))
        pair = lambda lines, skip=False: {"met": {9} if len(lines) == 2 else set(), "alarms": set(), "why": "", "skipped": []}  # noqa: E731
        two = {"k": [("k", ())], "idle": [("idle", ())]}
        bad += ["a case met only by two together was not grown to"] * (len(grow([("k", ())], {9}, two, two, pool, pair)) != 2)
    print("\n".join(["SMALLEST SELFTEST FAILED", *bad]) if bad else "SMALLEST SELFTEST OK")
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
