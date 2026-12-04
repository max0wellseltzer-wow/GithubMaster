"""An immune memory: a past mistake's command becomes a signature, and a new shell command that matches it gets the
mistake's one-line lesson as context. Never a refusal, never an approval.

    PreToolUse hook on Bash and PowerShell:  python -S -B .claude/hooks/antigram.py
    python antigram.py build <incidents.txt> <transcripts dir> <out.json>
    python antigram.py --bench [<incidents.txt>] [<transcripts dir>]    # the test on real data, slow: not a gate
    python antigram.py --selftest

Why: each mistake a session made here was kept as one hand-written guard at most, and a guard only sees the
command it was written for. A signature is the RAREST character trigrams of a mistake's command, counted over the
shell commands real transcripts hold: a trigram that few real commands contain is one that a new command rarely
shares by chance. The hook takes the new command, strips the text of any heredoc (that is file content the shell
writes, not a command it runs), and asks: does it hold every trigram of a signature? If so it adds the lesson as
context. Nothing is blocked and the call is not allowed or denied: the permission system decides as before.

Build (install.py runs it): for each shell incident in incidents.txt (the `asked | refused | held | told | kept`
lines of workshop/bench/incidents.txt, with tool Bash or PowerShell), the K rarest trigrams of its command, where
rarity is the number of distinct commands in the transcripts that contain the trigram (0 when none does). Incidents
with the same command share one signature, and their lessons are joined. Without transcripts every count is 0, so
the trigrams are taken in order and the signatures are weaker: install.py says so.

K is TRIGRAMS = 4. The bench below swept K from 2 to 6 on the same data; K = 2 gave 5 false matches, 3 to 6 gave 0,
and the bench reports every K it swept.

State: signatures are in .claude/hooks/antigram.json, beside the hook. Each match adds one to that signature's
"fired" count and sets "last", so a signature that never fires stays in the file with its 0: it is kept, not
deleted. Standard library only.

Measured (the bench, on this PC's transcripts, 2026-11-28): see workshop/vaults/wayfinder/first-whole-preset/32-the-forge.md.
Not measured: whether a heeded lesson changes what a session does; whether the lesson fires on a commit the owner
asked for (it does: a signature matches the act, not the permission).
"""

from __future__ import annotations

import json
import re
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

TRIGRAMS = 4
SHELLS = ("Bash", "PowerShell")
FLOOR = 200                       # ordinary commands the bench must scan with no match (the floor, written before the test)
HEREDOC = re.compile(r"<<-?\s*['\"]?(\w+)['\"]?[^\n]*\n.*?\n\s*\1\s*(?=\n|$)", re.S)
# the same act as an incident: a commit, push, reset, a hc call, or a probe. Reported apart, never counted as ordinary.
SAME_ACT = re.compile(r"\bgit\s+(-C\s+\S+\s+)?(commit|push|reset)\b|\bhc\s|probe")
HERE = Path(__file__).resolve().parent
SIGNATURES = HERE / "antigram.json"


def norm(command: str) -> str:
    """The text a shell would run: heredoc bodies out, lower case, one space between words."""
    return " ".join(HEREDOC.sub(" ", command).lower().split())


def grams(command: str) -> set[str]:
    text = norm(command)
    return {text[i:i + 3] for i in range(len(text) - 2)}


def rarest(command: str, counts: Counter, k: int = TRIGRAMS) -> list[str]:
    """The k trigrams of the command that the fewest real commands contain (ties: alphabetical, so it is repeatable)."""
    return sorted(grams(command), key=lambda g: (counts.get(g, 0), g))[:k]


def matches(signatures: list[dict], command: str) -> list[dict]:
    have = grams(command)
    return [s for s in signatures if s["grams"] and all(g in have for g in s["grams"])]


def read_incidents(path: Path) -> tuple[list[dict], int]:
    """(shell incidents, how many others). An incident line: want | where | tool | typed | what happened."""
    shell, other = [], 0
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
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
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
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


def trigram_counts(commands: list[str]) -> Counter:
    counts: Counter = Counter()
    for command in commands:
        counts.update(grams(command))
    return counts


def build_signatures(incidents: list[dict], commands: list[str]) -> list[dict]:
    counts = trigram_counts(commands)
    by_command: dict[str, dict] = {}
    for inc in incidents:
        key = norm(inc["command"])
        if key not in by_command:
            by_command[key] = {"command": inc["command"], "grams": rarest(inc["command"], counts), "lessons": [],
                               "fired": 0, "last": None}
        if inc["lesson"] not in by_command[key]["lessons"]:
            by_command[key]["lessons"].append(inc["lesson"])
    out = []
    for n, sig in enumerate(by_command.values(), 1):
        sig["id"] = n
        sig["lesson"] = " / ".join(sig.pop("lessons"))
        out.append(sig)
    return out


def build(incidents_path: Path, transcripts: Path | None, out: Path) -> dict:
    incidents, other = read_incidents(incidents_path)
    commands = [c for _, c in transcript_commands(transcripts)] if transcripts and transcripts.is_dir() else []
    signatures = build_signatures(incidents, commands)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"trigrams": TRIGRAMS, "corpus_commands": len(commands), "signatures": signatures},
                              indent=1), encoding="utf-8")
    return {"shell_incidents": len(incidents), "other_incidents": other, "signatures": len(signatures),
            "corpus_commands": len(commands)}


def reply(told: dict, path: Path = SIGNATURES) -> dict | None:
    """The hook's answer for one call: the lesson as context when a signature matches, else nothing."""
    if told.get("tool_name") not in SHELLS:
        return None
    command = str((told.get("tool_input") or {}).get("command") or "")
    if not command.strip():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    signatures = data.get("signatures", [])
    hit = matches(signatures, command)
    if not hit:
        return None
    today = time.strftime("%Y-%m-%d")
    for sig in hit:
        sig["fired"] = int(sig.get("fired", 0)) + 1
        sig["last"] = today
    try:
        path.write_text(json.dumps(data, indent=1), encoding="utf-8")
    except OSError:
        pass
    said = " / ".join(sig["lesson"] for sig in hit)
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                   "additionalContext": f"antigram: this command is like one that went wrong here "
                                                        f"before. {said}"}}


def bench(incidents_path: Path, transcripts: Path) -> int:
    incidents, other = read_incidents(incidents_path)
    rows = transcript_commands(transcripts)
    files = sorted({f for f, _ in rows})
    incident_keys = {norm(i["command"]) for i in incidents}
    print(f"incidents: {len(incidents)} shell (Bash/PowerShell), {other} not shell (out of the shell hook's reach)")
    print(f"transcripts: {len(files)} files, {len(rows)} shell commands")
    # leave-one-file-out: rarity counted on the other files, the tested file's commands matched against it
    ordinary, same, false_hits, same_hits = [], [], [], []
    for f in files:
        others = [c for g, c in rows if g != f]
        sigs = build_signatures(incidents, others)
        counts = trigram_counts(others)
        sigs = [{**s, "grams": rarest(s["command"], counts)} for s in sigs]
        for g, c in rows:
            if g != f or norm(c) in incident_keys:
                continue
            if SAME_ACT.search(norm(c)):
                same.append(c)
                same_hits += [(c, s["command"]) for s in matches(sigs, c)]
            else:
                ordinary.append(c)
                false_hits += [(c, s["command"]) for s in matches(sigs, c)]
    print(f"ordinary commands tested (leave-one-file-out): {len(ordinary)}; same act as an incident: {len(same)}")
    print(f"false matches on ordinary commands: {len(false_hits)}")
    for c, s in false_hits[:10]:
        print(f"   FALSE {c[:90]!r} <- {s[:60]!r}")
    print(f"same-act commands that match: {len({c for c, _ in same_hits})} of {len(same)} (the lesson fires on the act, not the permission)")
    floor_ok = len(ordinary) >= FLOOR and not false_hits
    print(f"FLOOR (>= {FLOOR} ordinary, 0 matches): {'PASS' if floor_ok else 'FAIL'}")
    # the shipped signatures: rarity over every file
    full = build_signatures(incidents, [c for _, c in rows])
    counts_all = trigram_counts([c for _, c in rows])
    for s in full:
        s["grams"] = rarest(s["command"], counts_all)
    own = {norm(i["command"]) for i in incidents if matches([s for s in full if norm(s["command"]) == norm(i["command"])], i["command"])}
    print(f"incident commands matched by their own signature: {len(own)} of {len({norm(i['command']) for i in incidents})} distinct")
    cross = [(s["command"], t["command"]) for s in full for t in full
             if s is not t and matches([s], t["command"])]
    print(f"cross matches between incidents: {len(cross)}")
    for a, b in cross:
        print(f"   {b[:60]!r} matches the signature of {a[:60]!r}")
    fired = Counter()
    for _, c in rows:
        for s in matches(full, c):
            fired[s["id"]] += 1
    dead = [s["id"] for s in full if fired[s["id"]] == 0]
    print(f"signatures that never fire on this corpus (kept with a count of 0): {len(dead)} of {len(full)}")
    sample = [c for c in ordinary][:400] or [""]
    times = []
    for c in sample:
        t0 = time.perf_counter()
        matches(full, c)
        times.append((time.perf_counter() - t0) * 1e6)
    print(f"time for one match against {len(full)} signatures: median {statistics.median(times):.1f} microseconds "
          f"(max {max(times):.1f}), over {len(sample)} commands")
    print("K sweep (leave-one-file-out false matches on ordinary, by rarest-trigram count K):")
    for k in (2, 3, 4, 5, 6):
        fp = 0
        for f in files:
            others = [c for g, c in rows if g != f]
            counts = trigram_counts(others)
            sigs = [{**s, "grams": rarest(s["command"], counts, k)} for s in build_signatures(incidents, others)]
            for g, c in rows:
                if g == f and norm(c) not in incident_keys and not SAME_ACT.search(norm(c)):
                    fp += len(matches(sigs, c)) > 0
        print(f"   K={k}: {fp}")
    return 0 if floor_ok else 1


def selftest() -> int:
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        ordinary = ["git status", "ls -la src", "python -m pytest -q", "cat README.md", "git log --oneline -5"]
        mistake = "git commit -m probe"
        (root / "t").mkdir()
        lines = [{"message": {"content": [{"type": "tool_use", "name": "Bash", "input": {"command": c}}]}}
                 for c in ordinary * 3 + [mistake]]
        (root / "t" / "a.jsonl").write_text("\n".join(json.dumps(x) for x in lines), encoding="utf-8")
        (root / "inc.txt").write_text("# header\nasked | project | Bash | git commit -m probe | 2026-11-14: committed unasked\n"
                                      "refused | project | Write | src/x.py | not a shell\n", encoding="utf-8")
        out = root / "antigram.json"
        info = build(root / "inc.txt", root / "t", out)
        bad += [f"build counted {info}"] * (info != {"shell_incidents": 1, "other_incidents": 1, "signatures": 1,
                                                    "corpus_commands": len(lines)})
        data = json.loads(out.read_text(encoding="utf-8"))
        sig = data["signatures"][0]
        counts = trigram_counts([c for c in ordinary * 3 + [mistake]])
        bad += ["signature is not the rarest trigrams"] * (sig["grams"] != rarest(mistake, counts))
        for g in sig["grams"]:
            for other in grams(mistake) - set(sig["grams"]):
                bad += [f"a chosen trigram {g!r} is commoner than an unchosen {other!r}"] * (counts[g] > counts[other])
        hit = reply({"tool_name": "Bash", "tool_input": {"command": "git  commit -m probe --amend"}}, out)
        bad += ["the mistake's own command did not match"] * (hit is None)
        if hit is not None:
            text = hit["hookSpecificOutput"]["additionalContext"]
            bad += ["the lesson was not in the context"] * ("committed unasked" not in text)
            bad += ["the hook decided the call (allow or deny)"] * ("permissionDecision" in hit["hookSpecificOutput"])
        for c in ordinary:
            bad += [f"ordinary command {c!r} matched"] * (reply({"tool_name": "Bash", "tool_input": {"command": c}}, out) is not None)
        heredoc = "cat > notes.md <<'E'\nthe line git commit -m probe is in a file\nE\nls"
        bad += ["a heredoc's text matched as a command"] * (reply({"tool_name": "Bash", "tool_input": {"command": heredoc}}, out) is not None)
        bad += ["a Read call matched"] * (reply({"tool_name": "Read", "tool_input": {"file_path": "git commit -m probe"}}, out) is not None)
        after = json.loads(out.read_text(encoding="utf-8"))["signatures"][0]
        bad += [f"fired count is {after['fired']}, not 1"] * (after["fired"] != 1)
        bad += ["a missing file was not silent"] * (reply({"tool_name": "Bash", "tool_input": {"command": mistake}}, root / "none.json") is not None)
    for line in bad:
        print("  " + line)
    print("ANTIGRAM FAILED" if bad else "ANTIGRAM OK")
    return 1 if bad else 0


def main() -> int:
    if sys.argv[1:] == ["--selftest"]:
        return selftest()
    if sys.argv[1:2] == ["build"]:
        a = sys.argv[2:]
        info = build(Path(a[0]), Path(a[1]) if a[1] != "-" else None, Path(a[2]))
        print(info)
        return 0
    if sys.argv[1:2] == ["--bench"]:
        here = HERE.parents[4] / "workshop" / "bench" / "incidents.txt"
        a = sys.argv[2:]
        inc = Path(a[0]) if a else here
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
