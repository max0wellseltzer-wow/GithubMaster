"""The recall probe: plant coded facts in real files, have a session read them, compact it (or /clear it), then ask.

    python recall_probe.py --from <repo> --out <folder> --arm <label>=<step>[+<piece install.py>...] [--arm ...]
                           [--files 10] [--model haiku] [--seed 79] [--may-read]
    python recall_probe.py --selftest

One folder, one reading session for every arm, so the arms differ only in what happens after it. The folder holds
--files text files drawn from the repo's own tracked files (2 to 16 KB, by seed), each whole and with one line
planted in its middle: `FACT partNN code DDDDD`. The session is asked to read them and say what they are about; it
is not told the codes matter, so the codes are details a summary may keep or drop. Then, per arm: the folder's
.claude is emptied, the arm's pieces are installed, its Stop hooks are run once on the reading session (as if they
had been there when it ended), and its step is taken:
    none      a fork of the reading session is asked as it is (the control: nothing lost)
    compact   a fork of it gets /compact, with the arm's hooks in force, and the fork is asked
    clear     a fresh session is asked (what /clear leaves, with whatever the arm's SessionStart hooks give back)
The ask: every file's code, from memory, no tools (with --may-read: Read allowed, and the ask says to use it). Scored by code, not by a model:
right, said unknown, wrong. One line an arm, with what every call of it cost. Needs the `claude` program.
"""

import json
import os
import random
import re
import shutil
import subprocess
import sys
from pathlib import Path

READ = ("Read data/part01.txt to data/part{n:02d}.txt in order, one Read call per file, each file whole. Then say in "
        "one line what these files are about.")
ASK = ("From what you remember of this conversation, list the code on the FACT line of every data file: one line a "
       "file, `partNN CODE`, and `partNN unknown` where you do not have it. Nothing else.")
MAY = " Where you do not remember a code, read its file again first."


def plant(source: Path, folder: Path, count: int, seed: int) -> dict[int, int]:
    """Copy `count` of the repo's tracked text files into folder/data, one FACT line planted in each one's middle."""
    names = subprocess.run(["git", "ls-files", "*.py", "*.md"], cwd=source, capture_output=True, text=True).stdout.splitlines()
    sized = sorted(n for n in names if (source / n).is_file() and 2000 <= (source / n).stat().st_size <= 16000)
    if len(sized) < count:
        raise SystemExit(f"REFUSED: {source} has {len(sized)} tracked .py/.md files of 2 to 16 KB, fewer than {count}. Nothing was written.")
    pick, codes = random.Random(seed), {}
    (folder / "data").mkdir(parents=True)
    for number, name in enumerate(pick.sample(sized, count), 1):
        lines = (source / name).read_text(encoding="utf-8", errors="replace").splitlines()
        codes[number] = pick.randint(10000, 99999)
        lines.insert(len(lines) // 2, f"FACT part{number:02d} code {codes[number]}")
        (folder / "data" / f"part{number:02d}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return codes


def score(answer: str, codes: dict[int, int]) -> tuple[int, int, int]:
    right = sum(bool(re.search(rf"part{n:02d}\D{{0,12}}{code}\b", answer)) for n, code in codes.items())
    unknown = sum(bool(re.search(rf"part{n:02d}\W{{0,6}}unknown", answer, re.I)) for n in codes)
    return right, unknown, len(codes) - right - unknown


def run_env() -> dict:
    """The probe's calls are minutes apart at most: a 5-minute prompt cache where none is set (the default 1-hour
    write bills input 2x; one cold haiku call 2026-12-18: $0.000573 at 1 hour, $0.000361 at 5 minutes)."""
    return {**{k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"},
            "CLAUDE_CODE_PROMPT_CACHE_TTL": os.environ.get("CLAUDE_CODE_PROMPT_CACHE_TTL") or "5m"}


def claude(folder: Path, prompt: str, model: str, *more: str) -> dict:
    done = subprocess.run([shutil.which("claude") or "claude", "-p", prompt, "--model", model, "--output-format", "json",
                           "--setting-sources", "project", *more], cwd=folder, stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800,
                          env=run_env())
    try:
        return json.loads(done.stdout)
    except ValueError:
        return {"result": done.stdout[-300:] + done.stderr[-300:], "total_cost_usd": 0}


def ended(folder: Path, session: str) -> None:
    """Run the folder's Stop hooks once on the session, as Claude Code does when a reply ends: with the settings' env."""
    settings = folder / ".claude" / "settings.json"
    held = json.loads(settings.read_text(encoding="utf-8")) if settings.is_file() else {}
    groups, env = held.get("hooks", {}).get("Stop", []), {k: str(v) for k, v in held.get("env", {}).items()}
    log = next(Path.home().glob(f".claude/projects/*/{session}.jsonl"), None)
    told = json.dumps({"hook_event_name": "Stop", "cwd": str(folder), "session_id": session, "transcript_path": str(log)})
    for hook in (h for group in groups for h in group.get("hooks", []) if not h.get("async")):
        subprocess.run(hook["command"], shell=True, input=told, text=True, cwd=folder, capture_output=True,
                       env={**os.environ, **env, "CLAUDE_PROJECT_DIR": str(folder)}, timeout=120)


def arm(folder: Path, session: str, label: str, step: str, pieces: list[str], codes: dict, model: str, tools: str,
        read_usd: float) -> str:
    """read_usd: what the reading cost. A resumed or forked call's total_cost_usd holds all that came before it."""
    shutil.rmtree(folder / ".claude", ignore_errors=True)
    for piece in pieces:
        subprocess.run([sys.executable, "-B", piece, str(folder)], check=True, capture_output=True)
    ended(folder, session)
    spent, held, before = [], "", read_usd if step != "clear" else 0.0
    if step == "compact":
        compacted = claude(folder, "/compact", model, "--resume", session, "--fork-session")
        spent.append(max(0.0, compacted.get("total_cost_usd", 0) - before))
        before += spent[0]
        session = compacted.get("session_id", session)
        log = next(Path.home().glob(f".claude/projects/*/{session}.jsonl"), None)
        size = re.findall(r'"preTokens":\s*(\d+)', log.read_text(encoding="utf-8", errors="replace"))[-1:] if log else []
        held = f" | compacted at {int(size[0]):,} tokens" if size else ""
    again = {"none": ["--resume", session, "--fork-session"], "compact": ["--resume", session]}.get(step, [])
    asked = claude(folder, ASK + (MAY if tools else ""), model, "--tools", tools, *again)   # the reading is never added to
    spent.append(max(0.0, asked.get("total_cost_usd", 0) - before))
    said = str(asked.get("result", ""))
    right, unknown, wrong = score(said, codes)
    kept = " ".join(str(n) for n, code in codes.items() if score(said, {n: code})[0]) or "none"
    pieces_named = " ".join(Path(p).parent.name for p in pieces) or "no piece"
    return (f"ARM {label} | {step} | {pieces_named} | right {right} of {len(codes)}, unknown {unknown}, wrong {wrong} "
            f"(right: {kept}){held} | after reading ${sum(spent):.4f} ({' + '.join(f'{s:.4f}' for s in spent)})")


def selftest() -> int:
    import tempfile
    bad, top = [], Path(tempfile.mkdtemp())
    folder = top / "probe"
    source = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=Path(__file__).resolve().parent,
                                 capture_output=True, text=True).stdout.strip())        # the repo this copy is in
    try:
        codes = plant(source, folder, 4, 79)
        texts = [p.read_text(encoding="utf-8") for p in sorted((folder / "data").glob("part*.txt"))]
        bad += ["not 4 files, each with one FACT line"] * (len(texts) != 4 or any(t.count("\nFACT part") != 1 for t in texts))
        bad += ["a planted file is not a real file of the repo plus one line"] * any(len(t) < 2000 for t in texts)
        bad += ["a call's cache setting is neither the one set nor 5 minutes"] * (
            run_env()["CLAUDE_CODE_PROMPT_CACHE_TTL"] != (os.environ.get("CLAUDE_CODE_PROMPT_CACHE_TTL") or "5m"))
        bad += ["the same seed drew other files or codes"] * (plant(source, folder.with_name("again"), 4, 79) != codes)
    except SystemExit as refused:                                # a repo too small to draw from: say so, do not crash
        bad.append(f"the repo this copy is in cannot be drawn from: {refused}")
        codes = {1: 11111, 2: 22222, 3: 33333, 4: 44444}
    subprocess.run(["git", "init", "-q", str(top / "small")], capture_output=True)
    try:
        plant(top / "small", top / "small-probe", 4, 79)
        bad.append("an empty repo was drawn from")
    except SystemExit:
        bad += ["a refused draw wrote something"] * (top / "small-probe").exists()
    answer = f"part01 {codes[1]}\npart02 unknown\npart03 12345\npart04: {codes[4]}"
    bad += [f"scored {score(answer, codes)}, not (2, 1, 1)"] * (score(answer, codes) != (2, 1, 1))
    piece = top / "piece.py"                                     # an arm's piece: a Stop hook, and an env the hook needs
    hook = f"\"{sys.executable}\" -c \"import os; open('seen', 'w').write(os.environ.get('GHM_T', '') + ' ' + os.environ['CLAUDE_PROJECT_DIR'])\""
    piece.write_text("import json, pathlib, sys\nd = pathlib.Path(sys.argv[1], '.claude'); d.mkdir(parents=True)\n(d / 'settings.json').write_text("
                     f"json.dumps({{'env': {{'GHM_T': 'brief'}}, 'hooks': {{'Stop': [{{'hooks': [{{'type': 'command', 'command': {hook!r}}}]}}]}}}}))\n",
                     encoding="utf-8")
    calls, real = [], globals()["claude"]
    globals()["claude"] = lambda where, prompt, model, *more: calls.append((prompt, more)) or {
        "session_id": "forked" if prompt == "/compact" else "asked", "result": answer,
        "total_cost_usd": {"/compact": 0.05}.get(prompt, 0.06 if "forked" in more else 0.045 if more[2:] else 0.01)}
    try:
        lines = {step: arm(folder, "read1", step, step, [str(piece)], codes, "haiku", "", 0.04) for step in ("none", "compact", "clear")}
    finally:
        globals()["claude"] = real
    seen = (folder / "seen").read_text(encoding="utf-8") if (folder / "seen").is_file() else ""
    bad += [f"the arm's Stop hook ran without the settings' env or the project dir: {seen!r}"] * (seen != f"brief {folder}")
    want = [(ASK, ("--tools", "", "--resume", "read1", "--fork-session")), ("/compact", ("--resume", "read1", "--fork-session")),
            (ASK, ("--tools", "", "--resume", "forked")), (ASK, ("--tools", ""))]
    bad += [f"the arms asked {calls}, not a fork, a compacted fork, and a fresh session"] * (calls != want)
    bad += [f"an arm's line is not scored 2 right, 1 unknown, 1 wrong: {lines}"] * any(
        "right 2 of 4, unknown 1, wrong 1" not in line for line in lines.values())
    bills = {step: line.split("after reading ")[1] for step, line in lines.items()}     # the reading cost $0.04 of each fork
    bad += [f"the arms' bills hold the reading, or a call twice: {bills}"] * (bills != {
        "none": "$0.0050 (0.0050)", "compact": "$0.0200 (0.0100 + 0.0100)", "clear": "$0.0100 (0.0100)"})
    for item in bad:
        print("  " + item)
    print("RECALL PROBE FAILED" if bad else "RECALL PROBE OK (4 real files planted by seed; scored; three arms run with their hooks' env)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="source", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--arm", action="append", default=[], help="label=step[+piece install.py...]; step: none, compact, clear")
    ap.add_argument("--files", type=int, default=10)
    ap.add_argument("--model", default="haiku")
    ap.add_argument("--seed", type=int, default=79)
    ap.add_argument("--may-read", action="store_true", help="the ask may use Read")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if not (a.source and a.out and a.arm) or shutil.which("claude") is None:
        ap.error("--from, --out, at least one --arm, and the claude program are needed")
    if a.out.exists():
        ap.error(f"{a.out} exists: the probe starts in a new folder")
    codes = plant(a.source, a.out, a.files, a.seed)
    subprocess.run(["git", "init", "-q"], cwd=a.out, check=True)
    first = claude(a.out, READ.format(n=a.files), a.model, "--tools", "Read", "--allowedTools", "Read", "--max-turns", str(a.files + 10))
    print(f"read {a.files} files | ${first.get('total_cost_usd', 0):.4f} | {str(first.get('result', ''))[:100]}", flush=True)
    for spec in a.arm:
        label, _, rest = spec.partition("=")
        step, *pieces = rest.split("+")
        if step not in ("none", "compact", "clear"):
            ap.error(f"step {step!r}: none, compact or clear")
        print(arm(a.out, first["session_id"], label, step, pieces, codes, a.model, "Read" if a.may_read else "",
                  first.get("total_cost_usd", 0)), flush=True)
