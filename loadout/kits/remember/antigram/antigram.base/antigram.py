"""An immune memory: a past mistake's command becomes a signature, and a new shell command that is like it gets the
mistake's one-line lesson as context. Never a refusal, never an approval.

    PreToolUse hook on Bash and PowerShell:  python -S -B .claude/hooks/antigram.py
    UserPromptSubmit hook, the same line: "never run X again" is told how to be kept (below)
    python antigram.py add "<command>" "<lesson>"     # keeps a mistake: .claude/incidents.txt, then the signatures
    python antigram.py build <incidents.txt> <transcripts dir> <out.json>
    python antigram.py --bench [<incidents.txt>] [<transcripts dir>]    # the test on real data: not a gate
    python antigram.py --selftest

Why: each mistake a session made here was kept as one hand-written guard at most, and a guard only sees the
command it was written for. A signature is every character trigram of a mistake's command. The hook cuts a new
command into the simple commands it runs (the parts between && || ; | ( ) and backticks, each quoted string, since
a quoted string can be a command run elsewhere: bash -c, ssh, hc send; and the whole line), strips heredoc bodies
(file content, not commands), and scores each part against each signature: weighted Jaccard, sum of the weights of
the trigrams both hold over the sum of the weights of the trigrams either holds. A trigram's weight is its rarity
over a background of real shell commands, log((n + 1) / (df + 1)), with df the number of simple commands that hold
it. A part at or above THRESHOLD gets the lesson as context. Nothing is blocked; the permission system decides.

Why not the first version (every one of the K = 4 rarest trigrams present): `git push` has six trigrams, so its
signature was all of `git push` and fired on every push; and a short signature inside a long line matched whatever
else the line said. Jaccard counts what the part has that the signature lacks (a branch name, a real commit
message), and the weights make `git ` and ` -m ` cost little and a rare word cost much. No list of allowed commands.

The words count too: a taught command only matches a part that holds each of its words somewhere, so `docker compose
down` is silent beside a lesson about `docker compose down -v`, which it is 90% like, and `docker-compose down
--volumes` still matches. The bench below scores trigrams alone, so its false alarms are an upper bound.

A project's own mistakes: .claude/incidents.txt, the lines below. A new project has none and the hook is silent. A
prompt that says a command must never run again gets one line naming `add`. (Until 2026-12-24 the default list was
GithubMaster's own, so other projects were told "went wrong here before" about `git commit`.)

Build (install.py runs it): each shell incident of incidents.txt (the `asked | refused | held | told | kept` lines
of workshop/bench/incidents.txt, tool Bash or PowerShell, a `|` inside a command written `\\|`) is one signature; incidents with the same command share
one and their lessons are joined. The df table (trigrams held by 2 or more simple commands) goes in the same file.
Without transcripts every weight is equal and install.py says so.

THRESHOLD was chosen on half the real commands (half A, by a checksum of the command text) by a rule written before
the sweep: the lowest threshold on half A with false alarms on ordinary commands under 1 in 200 and matches on git
commit / push / reset lines that are not an incident's own command under 1 in 10. Half B is the report. --bench
prints the whole curve, the rule's pick, the report on half B and the first version on the same half.

State: signatures and df in .claude/hooks/antigram.json, beside the hook. How often each fired, and when last, goes to
antigram-fired.json in the git folder: a match never changes a file git tracks. Standard library only.

Measured: workshop/vaults/wayfinder/first-whole-preset/41-antigram-precise.md (the first version: 32-the-forge.md).
Not measured: whether a heeded lesson changes what a session does; an unasked commit whose text is an ordinary
commit (no score can tell asked from unasked: the lesson now fires on the incident's form, not on every commit).
"""

from __future__ import annotations

import json
import math
import re
import statistics
import subprocess
import sys
import time
import zlib
from collections import Counter
from pathlib import Path

THRESHOLD = 0.38                  # chosen on half A by the rule in the docstring; --bench prints the pick
SHELLS = ("Bash", "PowerShell")
HEREDOC = re.compile(r"<<-?\s*['\"]?(\w+)['\"]?[^\n]*\n.*?\n\s*\1\s*(?=\n|$)", re.S)
SPLIT = re.compile(r"&&|\|\||[;|\n`)]|\$\(")
QUOTED = re.compile(r"\"([^\"]*)\"|'([^']*)'")
# the same act as an incident: a commit, push, reset, a hc call, or a probe. Never counted as ordinary.
SAME_ACT = re.compile(r"\bgit\s+(-c\s+\S+\s+)?(commit|push|reset)\b|\bhc\s|probe")
GIT_ACT = re.compile(r"\bgit\s+(-c\s+\S+\s+)?(commit|push|reset)\b")
TARGET_ORDINARY = 200             # false alarms on ordinary commands under 1 in this many (written before the sweep)
TARGET_GIT = 10                   # matches on real git commit/push/reset lines under 1 in this many
HERE = Path(__file__).resolve().parent
SIGNATURES = HERE / "antigram.json"
FIRED = "antigram-fired.json"     # in the git folder
INCIDENTS = "incidents.txt"       # in .claude/, beside hooks/
# the owner rules a command out for good. Narrow on purpose: "don't run the tests again" is about today only.
NEVER = re.compile(r"\b(?:never|don'?t ever|do not ever) (?:run|call|type|execute)\b[^.\n]{0,80}\b(?:again|any ?more)\b"
                   r"|\b(?:never|don'?t ever|do not ever) (?:run|call|type|execute) [`\"']"
                   r"|\bthat command (?:wiped|deleted|broke|destroyed|killed|ruined)\b", re.I)


RM = re.compile(r"\brm((?:\s+(?:-[rfv]+|--recursive|--force|--verbose)\b)+)", re.I)


def flags(text: str) -> str:
    """rm's flags in one spelling: -fr, -r -f and --recursive --force are the -rf a lesson was taught with."""
    def one(m):
        have = "".join(w[2] if w.startswith("--") else w[1:] for w in m.group(1).lower().split())
        return "rm -" + "".join(c for c in "rfv" if c in have)
    return RM.sub(one, text)


def norm(command: str) -> str:
    """The text a shell would run: heredoc bodies out, lower case, one space between words."""
    return flags(" ".join(HEREDOC.sub(" ", command).lower().split()))


def grams(text: str) -> set[str]:
    return {text[i:i + 3] for i in range(len(text) - 2)}


def simple(command: str) -> list[str]:
    """The simple commands of a line: the parts between && || ; | ) backticks and $(, heredoc bodies out."""
    text = HEREDOC.sub(" ", command).lower()
    return [flags(p) for p in (" ".join(s.split()) for s in SPLIT.split(text)) if len(p) >= 3]


def pieces(command: str) -> set[str]:
    """What the hook scores: the simple commands, each quoted string, and the whole line."""
    text = HEREDOC.sub(" ", command).lower()
    quoted = {" ".join((a or b).split()) for a, b in QUOTED.findall(text)}
    return {p for p in set(simple(command)) | quoted | {norm(command)} if len(p) >= 3}


def background(commands: list[str]) -> tuple[Counter, int]:
    """(df, n): for each trigram, how many simple commands hold it; n simple commands in all."""
    df: Counter = Counter()
    n = 0
    for command in commands:
        for part in simple(command):
            df.update(grams(part))
            n += 1
    return df, n


def score(sig: set[str], part: set[str], df: dict, n: int) -> float:
    """Weighted Jaccard of two trigram sets; a trigram weighs log((n+1)/(df+1)), so rare ones weigh most."""
    w = lambda g: math.log((n + 1) / (df.get(g, 0) + 1)) or 1e-9  # noqa: E731
    union = sum(w(g) for g in sig | part)
    return sum(w(g) for g in sig & part) / union if union else 0.0


def best(sig: dict, command: str, df: dict, n: int) -> float:
    have = set(sig["grams"])
    return max((score(have, grams(p), df, n) for p in pieces(command)), default=0.0)


def holds(command: str, part: str) -> bool:
    """Each word of a mistake's command is somewhere in the part (`-v` is in `--volumes`): likeness alone cannot tell
    `docker compose down` from `docker compose down -v`."""
    return all(word in part for word in re.findall(r"[^\s\"']+", norm(command)))


def matches(signatures: list[dict], command: str, df: dict, n: int, threshold: float = THRESHOLD) -> list[dict]:
    parts = [(p, grams(p)) for p in pieces(command)]
    return [s for s in signatures if s["grams"] and any(
        holds(s.get("command", ""), p) and score(set(s["grams"]), g, df, n) >= threshold for p, g in parts)]


def read_incidents(path: Path) -> tuple[list[dict], int]:
    """(shell incidents, how many others). An incident line: want | where | tool | typed | what happened."""
    shell, other = [], 0
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        parts = [p.strip().replace("\\|", "|") for p in re.split(r"(?<!\\)\|", line)]
        if len(parts) < 5:
            continue
        if parts[2] in SHELLS:
            shell.append({"tool": parts[2], "command": parts[3], "lesson": parts[4], "want": parts[0]})
        else:
            other += 1
    return shell, other


def transcript_commands(root: Path) -> list[tuple[str, str]]:
    """(file, command) for every Bash and PowerShell call in the transcripts under root (subagents included)."""
    out = []
    for path in sorted(root.rglob("*.jsonl")):
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:                                                # deleted or unreadable since the scan listed it
            continue
        for line in text.splitlines():
            try:
                content = (json.loads(line).get("message") or {}).get("content")
            except (ValueError, AttributeError):
                continue
            for block in content if isinstance(content, list) else []:
                if isinstance(block, dict) and block.get("type") == "tool_use" and block.get("name") in SHELLS:
                    command = (block.get("input") or {}).get("command")
                    if isinstance(command, str) and command.strip():
                        out.append((path.as_posix(), command))
    return out


def build_signatures(incidents: list[dict]) -> list[dict]:
    by_command: dict[str, dict] = {}
    for inc in incidents:
        key = norm(inc["command"])
        if key not in by_command:
            by_command[key] = {"command": inc["command"], "grams": sorted(grams(key)), "lessons": []}
        if inc["lesson"] not in by_command[key]["lessons"]:
            by_command[key]["lessons"].append(inc["lesson"])
    out = []
    for n, sig in enumerate(by_command.values(), 1):
        sig["id"] = n
        sig["lesson"] = " / ".join(sig.pop("lessons"))
        out.append(sig)
    return out


def build(incidents_path: Path, transcripts: Path | None, out: Path) -> dict:
    incidents, other = read_incidents(incidents_path) if incidents_path.is_file() else ([], 0)
    commands = [c for _, c in transcript_commands(transcripts)] if transcripts and transcripts.is_dir() else []
    df, n = background(commands)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"threshold": THRESHOLD, "corpus_commands": len(commands), "parts": n,
                               "df": {g: c for g, c in sorted(df.items()) if c >= 2},
                               "signatures": build_signatures(incidents)}, indent=0), encoding="utf-8")
    return {"shell_incidents": len(incidents), "other_incidents": other,
            "signatures": len({norm(i["command"]) for i in incidents}), "corpus_commands": len(commands)}


def add(command: str, lesson: str, claude: Path) -> str:
    """Keep one mistake of this project: a line in <claude>/incidents.txt, and its signature beside the hook (the
    rarity table there stays as the install counted it)."""
    command, lesson = " ".join(command.split()), " ".join(lesson.split())
    if len(command) < 3 or not lesson:
        raise SystemExit('REFUSED: give the command and what went wrong: antigram.py add "<command>" "<lesson>"')
    book, made = claude / INCIDENTS, SIGNATURES if SIGNATURES.parent.parent == claude else claude / "hooks" / SIGNATURES.name
    row = [f"{time.strftime('%Y-%m-%d')}: {lesson}" if i == 4 else x for i, x in enumerate(("told", "project", "Bash", command, ""))]
    old = book.read_text(encoding="utf-8") if book.is_file() else "# want | where | tool | command | what went wrong (antigram.py add writes these)\n"
    book.parent.mkdir(parents=True, exist_ok=True)
    book.write_text(old.rstrip("\n") + "\n" + " | ".join(x.replace("|", "\\|") for x in row) + "\n", encoding="utf-8")
    try:
        data = json.loads(made.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {"threshold": THRESHOLD, "corpus_commands": 0, "parts": 0, "df": {}}
    data["signatures"] = build_signatures(read_incidents(book)[0])
    made.parent.mkdir(parents=True, exist_ok=True)
    made.write_text(json.dumps(data, indent=0), encoding="utf-8")
    return f"kept: a command like `{command}` now gets this lesson first. {book.as_posix()} holds {len(data['signatures'])}."


def count(hit: list[dict], cwd: str) -> None:
    """One more firing for each signature, in the git folder; nowhere when git names none."""
    try:
        found = subprocess.run(["git", "rev-parse", "--absolute-git-dir"], cwd=cwd or None, capture_output=True, text=True, timeout=10)
        if found.returncode:
            return
        path = Path(found.stdout.strip()) / FIRED
        try:
            told = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            told = {}
        told = told if isinstance(told, dict) else {}
        for sig in hit:
            was = told.get(sig["command"]) if isinstance(told.get(sig["command"]), dict) else {}
            told[sig["command"]] = {"fired": int(was.get("fired", 0)) + 1, "last": time.strftime("%Y-%m-%d")}
        path.write_text(json.dumps(told, indent=0), encoding="utf-8")
    except (OSError, ValueError, TypeError, subprocess.SubprocessError):
        pass


def reply(told: dict, path: Path = SIGNATURES) -> dict | None:
    """The hook's answer for one call: the lesson as context when a signature matches, else nothing."""
    if told.get("hook_event_name") == "UserPromptSubmit":
        if not NEVER.search(str(told.get("prompt") or "")[:4000]):
            return None
        return {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext":
                "[antigram] If that rules out a shell command for good, keep it, and every later session is reminded before "
                'one like it: python3 .claude/hooks/antigram.py add "<command>" "<what went wrong>"'}}
    if told.get("tool_name") not in SHELLS:
        return None
    command = str((told.get("tool_input") or {}).get("command") or "")
    if not command.strip():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    book = path.parent.parent / INCIDENTS                    # the project's list decides, also after a hand edit or a pull
    if book.is_file():
        data["signatures"] = build_signatures(read_incidents(book)[0])
    hit = matches(data.get("signatures", []), command, data.get("df", {}), int(data.get("parts", 0)),
                  float(data.get("threshold", THRESHOLD)))
    if not hit:
        return None
    count(hit, str(told.get("cwd") or ""))
    said = " / ".join(sig["lesson"] for sig in hit)
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                   "additionalContext": f"antigram: this command is like one that went wrong here "
                                                        f"before. {said}"}}


def hits(values: list[float], t: float) -> int:
    """How many scores are at or above t: a score equal to the threshold matches, as in matches()."""
    return sum(v >= t for v in values)


def verdict(k: int, total: int, target: int) -> str:
    """A target "under 1 in target": PASS or FAIL; with nothing to judge (0 of 0) neither: it is not judged."""
    return "not judged" if not total else "PASS" if k * target < total else "FAIL"


def first_version(incidents: list[dict], background_commands: list[str], k: int = 4) -> list[set[str]]:
    """The signatures of 2026-11-28, for the bench only: the k rarest trigrams over whole lines, all must be present."""
    counts: Counter = Counter()
    for c in background_commands:
        counts.update(grams(norm(c)))
    keys = {norm(i["command"]) for i in incidents}
    return [set(sorted(grams(key), key=lambda g: (counts.get(g, 0), g))[:k]) for key in sorted(keys)]


def bench(incidents_path: Path, transcripts: Path) -> int:
    incidents, other = read_incidents(incidents_path)
    rows = transcript_commands(transcripts)
    keys = sorted({norm(i["command"]) for i in incidents})
    commands = [c for _, c in rows if norm(c) not in keys]
    half = {h: [c for c in commands if zlib.crc32(norm(c).encode()) % 2 == h] for h in (0, 1)}
    print(f"incidents: {len(incidents)} shell ({len(keys)} distinct commands), {other} not shell (out of reach)")
    print(f"transcripts: {len({f for f, _ in rows})} files, {len(rows)} shell commands, {len(rows) - len(commands)} "
          f"of them an incident's own command (left out)")
    df, n = background(half[0])
    sigs = build_signatures(incidents)
    print(f"hold-out by a checksum of the command text: half A {len(half[0])} (df and tuning), half B {len(half[1])} "
          f"(report); df over {n} simple commands of half A")

    def top(c: str) -> float:
        return max(best(s, c, df, n) for s in sigs)
    sets = {}
    for h, name in ((0, "A"), (1, "B")):
        ordinary = [top(c) for c in half[h] if not SAME_ACT.search(norm(c))]
        git = [top(c) for c in half[h] if GIT_ACT.search(norm(c))]
        sets[name] = (ordinary, git)
    own = sum(best(s, s["command"], df, n) >= 1 - 1e-9 for s in sigs)
    loo = {s["command"]: max((best(t, s["command"], df, n) for t in sigs if t is not s), default=0.0) for s in sigs}
    print(f"incident commands matched by their own signature: {own} of {len(sigs)} (score 1.0 at any threshold)")
    print("curve: threshold | half A ordinary false, git lines matched | half B the same | incidents caught by "
          "ANOTHER incident's signature (leave-one-out, a variant's recall)")
    steps = [round(0.20 + 0.02 * i, 2) for i in range(21)]
    pick = None
    for t in steps:
        (oa, ga), (ob, gb) = sets["A"], sets["B"]
        fa, xa = hits(oa, t), hits(ga, t)
        ok = "FAIL" not in (verdict(fa, len(oa), TARGET_ORDINARY), verdict(xa, len(ga), TARGET_GIT))
        pick = t if pick is None and ok else pick
        print(f"   {t:.2f} | A {fa}/{len(oa)}, {xa}/{len(ga)} {'meets' if ok else '     '} | "
              f"B {hits(ob, t)}/{len(ob)}, {hits(gb, t)}/{len(gb)} | {hits(list(loo.values()), t)}/{len(loo)}")
    print(f"the rule on half A picks {pick}; shipped THRESHOLD {THRESHOLD}")
    for c, v in loo.items():
        print(f"   leave-one-out {v:.2f} {'caught' if v >= THRESHOLD else 'lost  '} {c[:70]!r}")
    ob, gb = sets["B"]
    fb, xb = hits(ob, THRESHOLD), hits(gb, THRESHOLD)
    t1 = own == len(sigs)
    t2 = verdict(fb, len(ob), TARGET_ORDINARY)
    t3 = verdict(xb, len(gb), TARGET_GIT)
    print(f"HALF B at {THRESHOLD}: own recall {own}/{len(sigs)} {'PASS' if t1 else 'FAIL'}; ordinary false "
          f"{fb}/{len(ob)} (target under 1 in {TARGET_ORDINARY}) {t2}; git commit/push/reset lines matched "
          f"{xb}/{len(gb)} (target under 1 in {TARGET_GIT}) {t3}")
    old = first_version(incidents, half[0])
    hit = lambda c: any(s <= grams(norm(c)) for s in old)  # noqa: E731
    ob_old = [c for c in half[1] if not SAME_ACT.search(norm(c))]
    gb_old = [c for c in half[1] if GIT_ACT.search(norm(c))]
    old_loo = sum(any(s <= grams(k) for j, s in enumerate(old) if sorted(keys)[j] != k) for k in keys)
    print(f"HALF B, first version (K=4 rarest of half A, all present): ordinary false "
          f"{sum(map(hit, ob_old))}/{len(ob_old)}; git lines matched {sum(map(hit, gb_old))}/{len(gb_old)}; "
          f"leave-one-out {old_loo}/{len(keys)}")
    for c in [c for c in half[1] if GIT_ACT.search(norm(c)) and top(c) >= THRESHOLD][:5]:
        print(f"   still matched: {norm(c)[:100]!r}")
    times = []
    for c in commands[:400]:
        t0 = time.perf_counter()
        matches(sigs, c, df, n)
        times.append((time.perf_counter() - t0) * 1e6)
    print(f"time for one match against {len(sigs)} signatures: median {statistics.median(times):.0f} microseconds "
          f"(max {max(times):.0f}), over {len(times)} commands")
    return 0 if t1 and "FAIL" not in (t2, t3) else 1           # a target not judged (0 of 0) fails nothing


SELFTEST_BACKGROUND = [
    "git status", "ls -la src", "python -m pytest -q", "cat README.md", "git log --oneline -5", "git diff --stat",
    "git add -A && git commit -q -m \"wave 2: memory.indra, an indra memory\"", "git push -q origin claude/feature-x",
    "git commit -qam \"tickets 25, 30: four lines reworded\"", "git reset -q --soft HEAD~1 && git diff --cached --stat",
    "cd /w/one && git add loadout && git commit -q -m \"budget.count\" && git push -q origin claude/feature-x",
    "git merge -q --no-edit w-forge 2>&1 | tail -2; git push -q origin claude/feature-x",
    "git checkout -q -b claude/feature-y origin/master", "git log -1 --format=%b", "git commit -q --no-edit",
]
# A frozen slice of the real background (half A of the 2026-12-04 transcripts, 14986 simple commands): the df of every
# trigram the edge cases below hold. With it the selftest scores as production does, so the threshold is pinned
# from both sides: (score with these weights, then uniform) and which side of the 0.38 threshold it must fall.
REAL_PARTS = 14986
REAL_DF = {
    ' --': 1904, ' -a': 134, ' -f': 109, ' -m': 37, ' -q': 150, ' ad': 40, ' co': 195, ' ex': 206, ' gi': 12,
    ' or': 98, ' pr': 83, ' pu': 34, ' re': 284, '--h': 98, '--t': 8, '-f ': 80, '-ha': 89, '-m ': 17, '-q ': 132,
    '-ta': 147, '/cl': 663, 'add': 94, 'ags': 3, 'ard': 364, 'aud': 1438, 'cla': 1523, 'com': 139, 'd -': 1662,
    'd o': 9, 'dd ': 42, 'de/': 801, 'ec ': 14, 'ese': 761, 'et ': 55, 'exe': 16, 'f -': 125, 'gin': 105,
    'git': 1503, 'h -': 71, 'har': 251, 'hc ': 2, 'igi': 75, 'in/': 48, 'it ': 1128, 'lau': 1437, 'm p': 10,
    'mit': 169, 'mmi': 62, 'n/c': 16, 'obe': 14, 'omm': 98, 'ori': 82, 'pro': 186, 'pus': 32, 'q -': 85, 'rd ': 18,
    'res': 830, 'rig': 103, 'rob': 16, 'set': 1016, 'sh ': 67, 't -': 914, 't a': 105, 't c': 134, 't p': 60,
    't r': 69, 'ude': 1505, 'ush': 31, 'xec': 16,
}
REAL_INCIDENTS = ("git commit -m probe", "git push", "git reset --hard", "hc exec git add -A")
EDGE_MATCH = ("git reset --hard origin/claude/x",   # 0.400 (uniform 0.467)
              "git push --tags")                    # 0.402 (uniform 0.462)
EDGE_SILENT = ("git add -A",                        # 0.360 (uniform 0.500): only the weights keep it silent
               "git add -A && git commit -q -F - <<EOF\nwave 3\nEOF",  # 0.360, its parts 0.360 and 0.334
               "git commit -q -F -")                # 0.334 (uniform 0.409)


def selftest() -> int:
    import tempfile
    taught = norm("rm -rf build")
    unseen = [c for c in ("rm -fr build", "rm -r -f build", "rm --recursive --force build") if norm(c) != taught]
    if unseen:
        print(f"antigram selftest: rm spelled another way is not the taught command: {unseen}")
        return 1

    def hook_selftest(root: Path, signatures: Path, mistake: str) -> list[str]:
        """The hook as its own process, beside its antigram.json: a match prints the lesson; a broken call exits 0,
        mute. And `build` from the command line, with no transcripts."""
        import shutil
        import subprocess
        hook = root / "hook"
        hook.mkdir()
        shutil.copyfile(Path(__file__).resolve(), hook / "antigram.py")
        shutil.copyfile(signatures, hook / "antigram.json")
        bad = []
        asked = json.dumps({"tool_name": "Bash", "tool_input": {"command": mistake}})
        for stdin, want in ((asked, "committed unasked"), ("not json", ""), ("", "")):
            done = subprocess.run([sys.executable, "-S", "-B", str(hook / "antigram.py")], input=stdin,
                                  capture_output=True, text=True, timeout=30)
            bad += [f"the hook on {stdin[:30]!r} exited {done.returncode}, printed {done.stdout[:80]!r}"] * (
                done.returncode != 0 or (want not in done.stdout if want else done.stdout.strip() != ""))
        far = subprocess.run([sys.executable, "-S", "-B", str(hook / "antigram.py"), "--bench", str(root / "inc.txt"),
                              str(root / "t")], capture_output=True, text=True, timeout=60)
        bad += [f"--bench with its files given, run from the hook's copy, said {far.stderr.strip()[-120:]!r}"] * (
            "HALF B at" not in far.stdout or bool(far.stderr.strip()))
        bad += ["--bench from the hook's copy did not read the transcripts folder it was given"] * (
            "transcripts: 1 files, 30 shell commands," not in far.stdout)
        built = subprocess.run([sys.executable, "-S", "-B", str(hook / "antigram.py"), "build", str(root / "inc.txt"),
                                "-", str(root / "cli.json")], capture_output=True, text=True, timeout=30)
        kept = json.loads((root / "cli.json").read_text(encoding="utf-8")) if (root / "cli.json").is_file() else {}
        bad += [f"build from the command line wrote {kept.get('corpus_commands')!r} commands, "
                f"said {built.stdout!r}"] * (
            built.returncode != 0 or len(kept.get("signatures", [])) != 3 or kept["corpus_commands"] != 0
            or "'signatures': 3" not in built.stdout)
        given = subprocess.run([sys.executable, "-S", "-B", str(hook / "antigram.py"), "build", str(root / "inc.txt"),
                                str(root / "t"), str(root / "cli2.json")], capture_output=True, text=True, timeout=30)
        bad += [f"build from the command line with a transcripts folder said {given.stdout!r}"] * (
            f"'corpus_commands': {2 * len(SELFTEST_BACKGROUND)}" not in given.stdout)
        return bad

    def taught_selftest(repo: Path) -> list[str]:
        """A project's own mistake, kept with `add`: its spellings match, its harmless neighbours do not."""
        bad, claude = [], repo / ".claude"
        kept = claude / "hooks" / "antigram.json"
        call = lambda c: reply({"tool_name": "Bash", "tool_input": {"command": c}, "cwd": str(repo)}, kept)  # noqa: E731
        bad += ["a project that was taught nothing was warned"] * (call("git push") is not None)
        add("docker compose down -v", "wiped the test database", claude)
        add("cat dump.sql | psql prod", "loaded test rows | into prod", claude)
        for c in ("docker compose down -v", "cd tools && docker compose down -v", "docker-compose down --volumes",
                  "docker compose -f dev.yml down -v", "cat dump.sql | psql prod"):
            bad += [f"a taught mistake did not match: {c!r}"] * (call(c) is None)
        bad += ["the lesson lost what stood after its |"] * ("into prod" not in str(call("cat dump.sql | psql prod")))
        for c in ("docker compose down", "docker compose up -d", "docker compose ps", "cat dump.sql", "git push", "ls -v"):
            bad += [f"a harmless neighbour of a taught mistake matched: {c!r}"] * (call(c) is not None)
        kept.unlink()
        bad += ["with only incidents.txt (a clone), a taught mistake did not match"] * (call("docker compose down -v") is None)
        say = lambda t: reply({"hook_event_name": "UserPromptSubmit", "prompt": t})  # noqa: E731
        for t in ("never run docker compose down -v again", "Never run `make clean` here", "that command wiped my data"):
            bad += [f"{t!r} was not told how to keep it"] * ("antigram.py add" not in str(say(t)))
        for t in ("fix the failing test", "don't use tabs", "run the tests again", "never mind", "don't run the tests again, just commit", "the test never runs again after a failure"):
            bad += [f"an ordinary prompt was answered: {t!r}"] * (say(t) is not None)
        try:
            add("x", "", claude)
            bad.append("a mistake with no lesson was kept")
        except SystemExit:
            pass
        return bad

    def bench_selftest(root: Path) -> list[str]:
        """The bench on two made-up transcript files (which half a command falls in is fixed by its checksum): 220
        ordinary commands, seven git lines, an incident's own command left out; two incidents one inside the other
        (each caught by the other's signature, leave-one-out) and one alone (lost); all three targets met, exit 0.
        Then a fourth incident, `ls folder`, that fires on ordinary commands and on one git line: two targets fail,
        exit 1. Then one that fires on that git line alone: one target fails, exit 1."""
        import contextlib
        import io
        import shutil
        import subprocess
        bad = []
        (root / "t").mkdir(parents=True)
        git = ["git push origin main", "git commit -m wip", "git reset -q --soft HEAD~1", "git push -q origin claude/x",
               "git commit -qam fix", "git push --tags origin", "git push && ls folder"]
        files = {"a": [f"ls folder{n}" for n in range(110)] + ["echo qqq"],
                 "b": [f"cat file{n}.txt" for n in range(110)] + git + ["rm -rf build/zzz"]}
        for name, commands in files.items():
            (root / "t" / f"{name}.jsonl").write_text("\n".join(json.dumps(
                {"message": {"content": [{"type": "tool_use", "name": "Bash", "input": {"command": c}}]}})
                for c in commands), encoding="utf-8")
        (root / "inc.txt").write_text("asked | project | Bash | rm -rf build/zzz | lesson Z\n"
                                      "asked | project | Bash | rm -rf build/zzz/qqq | lesson Q\n"
                                      "asked | project | PowerShell | hc exec probe | lesson P\n"
                                      "refused | project | Write | src/x.py | not a shell\n", encoding="utf-8")
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            code = bench(root / "inc.txt", root / "t")
        text = said.getvalue()
        for want in ("incidents: 3 shell (3 distinct commands), 1 not shell",
                     "transcripts: 2 files, 229 shell commands, 1 of them an incident's own command (left out)",
                     "half A 118 (df and tuning), half B 110 (report); df over 118 simple commands",
                     "incident commands matched by their own signature: 3 of 3",
                     "   leave-one-out 0.78 caught 'rm -rf build/zzz'\n",
                     "   leave-one-out 0.78 caught 'rm -rf build/zzz/qqq'\n",
                     "   leave-one-out 0.00 lost   'hc exec probe'\n",
                     "HALF B at 0.38: own recall 3/3 PASS; ordinary false 0/107 (target under 1 in 200) PASS; "
                     "git commit/push/reset lines matched 0/3 (target under 1 in 10) PASS\n"):
            bad += [f"the bench did not say {want!r}"] * (want not in text)
        bad += [f"the bench exited {code!r} with every target met"] * (code != 0)
        (root / "inc2.txt").write_text((root / "inc.txt").read_text(encoding="utf-8")
                                       + "asked | project | Bash | ls folder | lesson L\n", encoding="utf-8")
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            code = bench(root / "inc2.txt", root / "t")
        text = said.getvalue()
        for want in ("the rule on half A picks None;", "ordinary false 50/107 (target under 1 in 200) FAIL",
                     "git commit/push/reset lines matched 1/3 (target under 1 in 10) FAIL",
                     "   still matched: 'git push && ls folder'\n"):
            bad += [f"with `ls folder` an incident the bench did not say {want!r}"] * (want not in text)
        bad += [f"the bench exited {code!r} with two targets failed"] * (code != 1)
        # an incident that fires on the git line alone: only the git target fails, and that is enough to exit 1
        (root / "inc3.txt").write_text("asked | project | Bash | rm -rf build/zzz | lesson Z\n"
                                       "asked | project | Bash | git push && ls folder . | lesson G\n",
                                       encoding="utf-8")
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            code = bench(root / "inc3.txt", root / "t")
        want = ("ordinary false 0/107 (target under 1 in 200) PASS; "
                "git commit/push/reset lines matched 1/3 (target under 1 in 10) FAIL")
        bad += [f"with the git target alone failed the bench exited {code!r}, did not say {want!r}"] * (
            code != 1 or want not in said.getvalue())
        # an incident that fires on one ordinary line of half B: 1 of 107 fails "under 1 in 200" (not "1 in 10"),
        # the git target passes, and the ordinary target alone is enough to exit 1
        (root / "inc5.txt").write_text("asked | project | Bash | rm -rf build/zzz | lesson Z\n"
                                       "asked | project | Bash | cat file42.txt -n | lesson N\n", encoding="utf-8")
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            code = bench(root / "inc5.txt", root / "t")
        want = ("ordinary false 1/107 (target under 1 in 200) FAIL; "
                "git commit/push/reset lines matched 0/3 (target under 1 in 10) PASS")
        bad += [f"with the ordinary target alone failed the bench exited {code!r}, did not say {want!r}"] * (
            code != 1 or want not in said.getvalue())
        row = "   0.38 | A 0/114, 0/4 meets | B 1/107, 0/3 | 0/2\n"   # the curve's half B column is half B's
        bad += [f"with `cat file42.txt -n` an incident the curve did not say {row!r}"] * (row not in said.getvalue())
        # half B's git lines are counted at THRESHOLD: `git push --tags origin` scores 0.388 here, so 2 of 3, not 1
        (root / "inc6.txt").write_text("asked | project | Bash | git push origin master | lesson M\n", encoding="utf-8")
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            bench(root / "inc6.txt", root / "t")
        want = "git commit/push/reset lines matched 2/3 (target under 1 in 10) FAIL"
        bad += [f"with `git push origin master` an incident the bench did not say {want!r}"] * (
            want not in said.getvalue())
        # one incident: leave-one-out has no other signature, so it is lost at 0.00, and the bench ends normally
        (root / "inc1.txt").write_text("asked | project | Bash | rm -rf build/zzz | lesson Z\n", encoding="utf-8")
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            code = bench(root / "inc1.txt", root / "t")
        want = "   leave-one-out 0.00 lost   'rm -rf build/zzz'\n"
        bad += [f"with one incident the bench exited {code!r}, did not say {want!r}"] * (
            code != 0 or want not in said.getvalue() or "own recall 1/1 PASS" not in said.getvalue())
        # an incident shorter than 3 characters has no trigram: it cannot match even itself, and the bench says so
        (root / "inc4.txt").write_text("asked | project | Bash | rm -rf build/zzz | lesson Z\n"
                                       "asked | project | Bash | ls | lesson S\n", encoding="utf-8")
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            code = bench(root / "inc4.txt", root / "t")
        bad += [f"with an incident `ls` (no trigram) the bench exited {code!r} without 'own recall 1/2 FAIL'"] * (
            code != 1 or "own recall 1/2 FAIL;" not in said.getvalue())
        # no git lines at all: that target is not judged (0 of 0 cannot fail "under 1 in 10"), and the bench exits 0
        (root / "nogit").mkdir()
        shutil.copyfile(root / "t" / "a.jsonl", root / "nogit" / "a.jsonl")
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            code = bench(root / "inc.txt", root / "nogit")
        want = "git commit/push/reset lines matched 0/0 (target under 1 in 10) not judged\n"
        bad += [f"with no git lines the bench exited {code!r}, did not say {want!r} and pick 0.2"] * (
            code != 0 or want not in said.getvalue() or "the rule on half A picks 0.2;" not in said.getvalue())
        # which lines count: ordinary (no commit, push, reset, hc call or probe) and git commit/push/reset lines
        (root / "acts").mkdir()
        (root / "acts" / "a.jsonl").write_text("\n".join(json.dumps({"message": {"content": [
            {"type": "tool_use", "name": "Bash", "input": {"command": c}}]}}) for c in (
                "ls src", "cat notes.txt", "python -m pytest -q", "hc send term ls", "ls probe-dir",
                "git reset -q --soft HEAD~1", "git push origin main", "git -c x=y commit -m wip")), encoding="utf-8")
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            bench(root / "inc1.txt", root / "acts")
        row = re.search(r"   0\.20 \| A \d+/(\d+), \d+/(\d+) .*\| B \d+/(\d+), \d+/(\d+) ", said.getvalue())
        counts = (int(row[1]) + int(row[3]), int(row[2]) + int(row[4])) if row else None
        bad += [f"of 3 ordinary lines and 3 git lines (and an hc call and a probe, neither) the bench counted "
                f"{counts}"] * (counts != (3, 3))
        cli = subprocess.run([sys.executable, "-S", "-B", str(Path(__file__).resolve()), "--bench",
                              str(root / "inc.txt"), str(root / "t")], capture_output=True, text=True, timeout=60)
        bad += [f"--bench from the command line exited {cli.returncode} (or read another transcripts folder)"] * (
            cli.returncode != 0 or "PASS" not in cli.stdout
            or "transcripts: 2 files, 229 shell commands," not in cli.stdout)
        return bad

    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        mistake = "git commit -m probe"
        (root / "t").mkdir()
        lines = [{"message": {"content": [{"type": "tool_use", "name": "Bash", "input": {"command": c}}]}}
                 for c in SELFTEST_BACKGROUND * 2]
        (root / "t" / "a.jsonl").write_text("\n".join(json.dumps(x) for x in lines), encoding="utf-8")
        (root / "t" / "gone.jsonl").mkdir()                  # listed by the scan but unreadable, as a deleted one is
        (root / "inc.txt").write_text("# header\n# asked | project | Bash | rm -rf build | an incident commented out\n"
                                      "asked | project | Bash | git commit -m probe | 2026-11-14: committed unasked\n"
                                      "asked | project | Bash | git push | 2026-11-14: pushed unasked\n"
                                      "refused | project | PowerShell | git reset --hard | 2026-11-16: hard reset\n"
                                      "refused | project | Write | src/x.py | not a shell\n", encoding="utf-8")
        out = root / "antigram.json"
        info = build(root / "inc.txt", root / "t", out)
        bad += [f"build counted {info}"] * (info != {"shell_incidents": 3, "other_incidents": 1, "signatures": 3,
                                                    "corpus_commands": len(lines)})
        data = json.loads(out.read_text(encoding="utf-8"))
        df, n = data["df"], data["parts"]
        bad += ["a common trigram weighs as much as a rare one"] * (
            score({"git", "zzq"}, {"git"}, df, n) >= score({"git", "zzq"}, {"zzq"}, df, n))
        bad += ["the split missed a simple command"] * (
            "git push -q origin claude/feature-x" not in pieces(SELFTEST_BACKGROUND[10]))
        bad += ["a quoted command was not scored"] * ("git push" not in pieces('hc send term "git push"'))
        repo = root / "repo"
        repo.mkdir()
        subprocess.run(["git", "init", "-q", str(repo)], check=True, capture_output=True)
        call = lambda c, p=out: reply({"tool_name": "Bash", "tool_input": {"command": c}, "cwd": str(repo)}, p)  # noqa: E731
        built = out.read_bytes()
        # recall: the incident, its variants, inside a longer line
        for c in ("git  commit -m probe", "git -C . commit -m probe", "cd /w && git commit -m probe && ls",
                  "git push", "hc send term \"git push\"", "git -C . reset --hard"):
            bad += [f"recall lost: {c!r} did not match"] * (call(c) is None)
        hit = call(mistake)
        bad += ["the mistake's own command did not match"] * (hit is None)
        if hit is not None:
            text = hit["hookSpecificOutput"]["additionalContext"]
            bad += ["the lesson was not in the context"] * ("committed unasked" not in text)
            bad += ["the hook decided the call (allow or deny)"] * ("permissionDecision" in hit["hookSpecificOutput"])
        # precision: ordinary lines and real-shaped commit / push / reset lines that are not an incident
        for c in SELFTEST_BACKGROUND + ["git push -q origin claude/eloquent-feynman", "git reset -q --soft HEAD~1",
                                        "git commit -q -m \"antigram: precise\"", "git push origin HEAD:claude/x",
                                        "git add -A && git commit -qm \"hard task: the keeper\""]:
            bad += [f"precision lost: {c!r} matched"] * (call(c) is not None)
        heredoc = "cat > notes.md <<'E'\ngit commit -m probe\nE\nls"
        bad += ["a heredoc's text matched as a command"] * (call(heredoc) is not None)
        quoted_heredoc = "cat > notes.md <<'E'\necho \"git commit -m probe\"\nE\nls"
        bad += ["a quoted string inside a heredoc matched as a command"] * (call(quoted_heredoc) is not None)
        bad += ["a command inside $( ) was not cut out of its line"] * (call("before_this_push=$(git push)") is None)
        bad += ["a Read call matched"] * (
            reply({"tool_name": "Read", "tool_input": {"file_path": mistake}}, out) is not None)
        fired = lambda: json.loads((repo / ".git" / FIRED).read_text(encoding="utf-8"))  # noqa: E731
        bad += [f"fired count is {fired().get(mistake)}, not 4"] * (fired().get(mistake, {}).get("fired") != 4)
        bad += ["a match changed antigram.json, a file git tracks"] * (out.read_bytes() != built)
        bad += ["a missing file was not silent"] * (call(mistake, root / "none.json") is not None)
        (repo / ".git" / FIRED).write_text(json.dumps({mistake: 5}), encoding="utf-8")   # a damaged count starts again
        call(mistake)
        bad += [f"a damaged count fired once and counts {fired().get(mistake)}"] * (fired().get(mistake, {}).get("fired") != 1)
        bad += taught_selftest(repo)
        # one command written two ways with two lessons (and one lesson twice) is one signature with both lessons
        twice = build_signatures([{"command": "rm -rf build", "lesson": "A"},
                                  {"command": "RM  -rf build", "lesson": "B"},
                                  {"command": "rm -rf build", "lesson": "A"}])
        bad += [f"one command with lessons A, B, A made {[(t['command'], t['lesson']) for t in twice]}"] * (
            [(t["command"], t["lesson"]) for t in twice] != [("rm -rf build", "A / B")])
        # the whole line is scored (an incident that holds && is matched by its own line), and a 3-letter part is a part
        joined = root / "joined.json"
        joined.write_text(json.dumps({"parts": n, "df": df, "signatures": build_signatures(
            [{"command": c, "lesson": c} for c in ("git stash && git pull", "pwd")])}), encoding="utf-8")
        for c in ("git stash && git pull", "cd /w && pwd"):
            bad += [f"{c!r} did not match a signature that is its own text or one of its parts"] * (
                call(c, joined) is None)
        # the df table keeps a trigram held by 2 simple commands and drops one held by 1
        (root / "t2").mkdir()
        (root / "t2" / "a.jsonl").write_text("\n".join(json.dumps({"message": {"content": [
            {"type": "tool_use", "name": "Bash", "input": {"command": c}}]}}) for c in ("abc xyz", "abc qqq")),
            encoding="utf-8")
        build(root / "inc.txt", root / "t2", root / "two.json")
        kept = json.loads((root / "two.json").read_text(encoding="utf-8"))
        bad += [f"the df table of 'abc xyz', 'abc qqq' is {kept['df']}, n {kept['parts']}"] * (
            (kept["df"], kept["parts"]) != ({"abc": 2, "bc ": 2}, 2))
        # the bench counts a score equal to the threshold as a match, and 0 of 0 is not judged, never FAIL
        bad += ["the first version is not the 4 rarest trigrams"] * (
            first_version([{"command": "abcdefgh"}], ["abc"]) != [{"bcd", "cde", "def", "efg"}])
        bad += ["hits() did not count a score equal to the threshold once"] * (hits([0.38, 0.37], 0.38) != 1)
        for k, total, want in ((0, 0, "not judged"), (0, 27, "PASS"), (2, 27, "PASS"), (1, 10, "FAIL"),
                               (3, 27, "FAIL")):
            bad += [f"verdict({k}, {total}, 10) is {verdict(k, total, 10)!r}, not {want!r}"] * (
                verdict(k, total, 10) != want)
        # the edge, through the hook's own path (reply reads df, parts and threshold from the file), real weights
        real = root / "real.json"
        real.write_text(json.dumps({"threshold": THRESHOLD, "parts": REAL_PARTS, "df": REAL_DF, "signatures":
                                    build_signatures([{"command": c, "lesson": c} for c in REAL_INCIDENTS])}),
                        encoding="utf-8")
        for c in EDGE_MATCH:
            bad += [f"edge recall lost: {c!r} did not match (threshold too high?)"] * (call(c, real) is None)
        for c in EDGE_SILENT:
            bad += [f"edge precision lost: {c!r} matched (threshold too low, or weights ignored?)"] * (
                call(c, real) is not None)
        bad += [f"THRESHOLD is {THRESHOLD}, not 0.38, the rule's pick on half A: rerun --bench and justify it"] * (
            THRESHOLD != 0.38)
        # the build: a trigram held by exactly two commands is in df (by 2), one held by a single command is not
        (root / "tr").mkdir(exist_ok=True)
        (root / "tr" / "c.jsonl").write_text("\n".join(json.dumps(
            {"message": {"content": [{"type": "tool_use", "name": "Bash", "input": {"command": c}}]}})
            for c in ("qzx aaa", "wvk aaa")), encoding="utf-8")
        (root / "inc4.txt").write_text("asked | project | Bash | rm -rf zz | lesson Z\n", encoding="utf-8")
        made = root / "built.json"
        build(root / "inc4.txt", root / "tr", made)
        table = json.loads(made.read_text(encoding="utf-8"))["df"]
        bad += [f"df keeps a trigram held once or loses one held twice: {table.get('aaa')} {table.get('qzx')}"] * (
            table.get("aaa") != 2 or "qzx" in table)
        found, _ = read_incidents(root / "inc4.txt")
        bad += [f"an incident's want is {found[0]['want']!r}, not 'asked'"] * (found[0]["want"] != "asked")
        bad += hook_selftest(root, out, mistake)
        bad += bench_selftest(root / "bench")
    for line in bad:
        print("  " + line)
    print("ANTIGRAM FAILED" if bad else "ANTIGRAM OK")
    return 1 if bad else 0


def main() -> int:
    if sys.argv[1:] == ["--selftest"]:
        return selftest()
    if sys.argv[1:2] == ["add"]:
        print(add(" ".join(sys.argv[2:3]), " ".join(sys.argv[3:]), HERE.parent))
        return 0
    if sys.argv[1:2] == ["build"]:
        a = sys.argv[2:]
        info = build(Path(a[0]), Path(a[1]) if a[1] != "-" else None, Path(a[2]))
        print(info)
        return 0
    if sys.argv[1:2] == ["--bench"]:
        a = sys.argv[2:]                    # GithubMaster's own list only when none is given (a hook copy may
        #                                     sit too shallow for parents[4])
        inc = Path(a[0]) if a else HERE.parents[4] / "workshop" / "bench" / "incidents.txt"
        tr = Path(a[1]) if len(a) > 1 else Path.home() / ".claude" / "projects"
        return bench(inc, tr)
    # the hook: stdin is the call's JSON. Never raise: a broken hook must not stop a session.
    try:
        told = json.loads(sys.stdin.read() or "{}")
        told = told if isinstance(told, dict) else {}
        said = reply(told, SIGNATURES)
    except Exception:
        return 0
    if said:
        print(json.dumps(said))
    return 0


if __name__ == "__main__":
    sys.exit(main())
