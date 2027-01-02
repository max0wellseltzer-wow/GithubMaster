"""loom bridge: what GHM knows, sent to Deck once each, so `deck brief`, `deck recall` and the board see it.

    python loom_deck.py findings [<repo>] [--from FILE] [--go]   clinic/doctor findings -> `deck task add ... --flow bugfix` (#15)
    python loom_deck.py memory   [<repo>] [--go]                 memory/**/*.md notes -> `deck note ghm.memory.<name> ...` (#17)
    python loom_deck.py pulse    [<repo>] [--go]                 `ghm pulse` points -> `deck note ghm.pulse.<repo>` + `deck log` (#22)
    python loom_deck.py rejected [<repo>] [--go]                 .claude/state/rejected.jsonl -> `deck note ghm.dead.<hash> "dead: ..."` (#23)
    python loom_deck.py handoff  [<repo>] [--go]                 newest GHM handoff note -> `deck handoff "Done: .. Left: .. Watch: .."` (#18)
    python loom_deck.py all      [<repo>] [--go]                 every one of the above
    Stop/SessionEnd hook: python -S -B .claude/hooks/loom_deck.py --hook   handoff + rejected, sent (--go), silent, never blocks
    python loom_deck.py --selftest

Dry-run by default: each Deck command it would run is printed, nothing is sent. `--go` runs them. Each item is sent
once: a hash of what was sent is kept in <repo>/.claude/state/loom-deck-sent.json (a revised memory note has a new
hash and is sent again, which Deck keeps as a revision of the same key). Deck absent (no `deck` on PATH): says so,
exits 0. Standard library only; no model.
`findings` reads lines of `ghm clinic` / `ghm doctor` output that carry `needle:` (the clinic's finding format),
from --from FILE, from stdin when it is not a terminal, else by running `ghmGHM.py clinic <repo>`.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent)]
if not (Path(__file__).resolve().parent / "handoff_dirs.py").is_file():      # in GithubMaster: the kits folder
    sys.path += [str(p / "kits") for p in Path(__file__).resolve().parents if p.name == "loadout"][:1]
try:
    from handoff_dirs import HANDOFF_DIRS       # the one list (loadout/kits/handoff_dirs.py), installed beside
except ImportError:
    HANDOFF_DIRS = ("docs/80-sessions/handoffs", "brain/handoffs", "handoffs")     # installed without it: the same list

HERE = Path(__file__).resolve().parent
TEXT_MAX = 600        # characters of one note's text sent to Deck
SENT = Path(".claude") / "state" / "loom-deck-sent.json"
JOBS = ("findings", "memory", "pulse", "rejected", "handoff")


def ghm_tool(name: str) -> Path | None:
    for base in [HERE, *HERE.parents]:
        if (base / name).is_file():
            return base / name
        if (base / "loadout" / name).is_file():
            return base / "loadout" / name
    return None


def deck_runner(args: list) -> tuple[int, str]:
    exe = shutil.which("deck")
    if not exe:
        return 127, "deck is not on PATH"
    done = subprocess.run([exe, *args], capture_output=True, text=True, encoding="utf-8", errors="replace",
                          stdin=subprocess.DEVNULL, timeout=60)
    return done.returncode, (done.stdout + done.stderr).strip()


def digest(*parts: str) -> str:
    return hashlib.sha256("\x00".join(parts).encode("utf-8")).hexdigest()[:16]


def short(text: str, n: int = TEXT_MAX) -> str:
    text = " ".join(text.split())
    return text if len(text) <= n else text[: n - 1] + "…"


# ------------------------------------------------------------------ what each job would send: [(hash, deck args)]

def findings(repo: Path, text: str) -> list:
    out = []
    for line in text.splitlines():
        if "needle:" not in line:
            continue
        what = short(line.strip(), 200)
        out.append((digest("finding", what), ["task", "add", f"GHM: {what}", "--flow", "bugfix"]))
    return out


def memory(repo: Path) -> list:
    out = []
    for path in sorted((repo / "memory").rglob("*.md")):
        try:
            body = path.read_text(encoding="utf-8")
        except OSError:
            continue
        kind = path.relative_to(repo / "memory").parts[0]
        head, _, rest = body.partition("\n---\n") if body.startswith("---") else ("", "", body)
        title = next((l[2:].strip() for l in rest.splitlines() if l.startswith("# ")), path.stem)
        text = short(title + ": " + " ".join(l for l in rest.splitlines() if l.strip() and not l.startswith("# ")))
        key = "ghm.memory." + re.sub(r"[^a-z0-9-]+", "-", path.stem.lower())[:60].strip("-")
        out.append((digest("memory", key, text), ["note", key, text, "--tag", "ghm", "--tag", kind,
                                                  "--because", f"mirrored from {path.relative_to(repo).as_posix()}"]))
    return out


def pulse(repo: Path, text: str) -> list:
    lines = [l.strip() for l in text.splitlines() if l.strip() and "no session transcript" not in l]
    if not lines:
        return []
    body, key = short(" | ".join(lines)), f"ghm.pulse.{re.sub(r'[^a-z0-9-]+', '-', repo.name.lower())}"
    h = digest("pulse", repo.name, body)
    return [(h, ["note", key, body, "--tag", "ghm", "--tag", "pulse"]), (h + "L", ["log", f"PULSE {repo.name}: {short(lines[0], 160)}"])]


def rejected(repo: Path) -> list:
    out = []
    path = repo / ".claude" / "state" / "rejected.jsonl"
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if not isinstance(row, dict) or not row.get("idea"):
            continue
        h = digest("rejected", str(row["idea"]), str(row.get("why", "")))
        out.append((h, ["note", f"ghm.dead.{h[:10]}", short(f"dead: {row['idea']} (why not: {row.get('why', '')})"),
                        "--tag", "ghm", "--tag", "dead"]))
    return out


def handoff(repo: Path) -> list:
    notes = sorted(p for folder in HANDOFF_DIRS
                   for p in (repo / folder).glob("*handoff*.md"))
    if not notes:
        return []
    newest = notes[-1]
    text = newest.read_text(encoding="utf-8", errors="replace")
    title = next((l[2:].strip() for l in text.splitlines() if l.startswith("# ")), newest.stem)
    nxt = next((l[5:].strip() for l in text.splitlines() if l.startswith("Next:")), "")
    said = short(f"Done: {title}. Left: {nxt or 'see the note'}. Watch: full note {newest.relative_to(repo).as_posix()}", 500)
    return [(digest("handoff", newest.name, said), ["handoff", said])]


# ------------------------------------------------------------------ sending

def send(repo: Path, job: str, items: list, go: bool, runner=deck_runner, say=print) -> int:
    ledger = repo / SENT
    try:
        sent = json.loads(ledger.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        sent = {}
    new = [(h, args) for h, args in items if h not in sent]
    if not new:
        say(f"loom {job}: nothing new for Deck")
        return 0
    failed = 0
    for h, args in new:
        if not go:
            say("would run: deck " + subprocess.list2cmdline(args))
            continue
        code, output = runner(args)
        if code == 127:
            say(f"loom {job}: {output}; nothing sent")
            return 0
        if code == 0:
            sent[h] = job
        else:
            failed += 1
        say(f"deck {' '.join(args[:2])}: {'ok' if code == 0 else 'FAILED: ' + short(output, 200)}")
    if go:
        ledger.parent.mkdir(parents=True, exist_ok=True)
        ledger.write_text(json.dumps(sent, indent=0), encoding="utf-8")
    else:
        say(f"loom {job}: {len(new)} new; dry run, nothing sent (add --go)")
    return 1 if failed else 0


def gather(repo: Path, job: str, given: str | None) -> list:
    if job == "findings":
        if given is None:
            tool = ghm_tool("ghmGHM.py")
            given = subprocess.run([sys.executable, "-B", str(tool), "clinic", str(repo)], capture_output=True, text=True,
                                   encoding="utf-8", errors="replace", timeout=900).stdout if tool else ""
        return findings(repo, given)
    if job == "pulse":
        if given is None:
            tool = ghm_tool("pulseGHM.py")
            given = subprocess.run([sys.executable, "-B", str(tool), str(repo)], capture_output=True, text=True,
                                   encoding="utf-8", errors="replace", timeout=300).stdout if tool else ""
        return pulse(repo, given)
    return {"memory": memory, "rejected": rejected, "handoff": handoff}[job](repo)


def hook(ev: dict, runner=deck_runner) -> int:
    """As a Stop or SessionEnd hook: a GHM handoff note written since the last send, and new rejected lines, go to
    Deck at once (#18: a handoff written by idle_handoff.py then reaches the next session's `deck brief`). Prints
    nothing; any fault is swallowed: a hook never stops a session."""
    try:
        repo = Path(str(ev.get("cwd") or ".")).resolve()
        for job in ("handoff", "rejected"):
            send(repo, job, gather(repo, job, None), True, runner=runner, say=lambda _: None)
    except Exception:
        pass
    return 0


def main(argv: list) -> int:
    if argv[:1] == ["--hook"]:
        try:
            ev = json.loads(sys.stdin.read() or "{}") if not sys.stdin.isatty() else {}
        except ValueError:
            ev = {}
        return hook(ev if isinstance(ev, dict) else {})
    go = "--go" in argv
    argv = [a for a in argv if a != "--go"]
    given = None
    if "--from" in argv:
        i = argv.index("--from")
        given = Path(argv[i + 1]).read_text(encoding="utf-8", errors="replace")
        argv = argv[:i] + argv[i + 2:]
    if not argv or argv[0] not in (*JOBS, "all"):
        print(__doc__.split("\n\n")[1])
        return 2
    repo = Path(argv[1] if len(argv) > 1 else ".").resolve()
    if not repo.is_dir():
        print(f"REFUSED: {repo} is not a folder")
        return 2
    if given is None and argv[0] == "findings" and not sys.stdin.isatty():
        given = sys.stdin.read() or None
    code = 0
    for job in (JOBS if argv[0] == "all" else (argv[0],)):
        code |= send(repo, job, gather(repo, job, given if job in ("findings",) else None), go)
    return code


def selftest() -> int:
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    (repo / "memory" / "facts" / "2026").mkdir(parents=True)
    (repo / "memory" / "facts" / "2026" / "a-fact.md").write_text("---\ntype: facts\n---\n# Tests live in X\n\nBody line.\n", encoding="utf-8")
    (repo / ".claude" / "state").mkdir(parents=True)
    (repo / ".claude" / "state" / "rejected.jsonl").write_text('{"t": 1, "idea": "use redis", "why": "stdlib only"}\nbad\n', encoding="utf-8")
    (repo / "handoffs").mkdir()
    (repo / "handoffs" / "2026-12-18_0000_x_handoff.md").write_text("---\n---\nNext: python -B run.py\n\n# Bus built\n", encoding="utf-8")
    clinic = "coroner\n  .claude  an edit left uncommitted  needle: git add -p\nall well line\n"
    calls, said = [], []
    runner = lambda args: (calls.append(args), (0, "ok"))[1]  # noqa: E731

    items = findings(repo, clinic)
    bad += ["finding not turned into one task"] * (len(items) != 1 or items[0][1][:2] != ["task", "add"] or "--flow" not in items[0][1])
    send(repo, "findings", items, go=False, runner=runner, say=said.append)
    bad += ["dry run sent something"] * bool(calls)
    bad += ["dry run wrote the ledger"] * (repo / SENT).exists()
    send(repo, "findings", items, go=True, runner=runner, say=said.append)
    send(repo, "findings", findings(repo, clinic), go=True, runner=runner, say=said.append)
    bad += [f"finding sent {len(calls)} times, not once"] * (len(calls) != 1)

    mem = memory(repo)
    bad += ["memory note wrong"] * (len(mem) != 1 or mem[0][1][:2] != ["note", "ghm.memory.a-fact"] or "Tests live in X" not in mem[0][1][2])
    rej = rejected(repo)
    bad += ["rejected line not a dead: note"] * (len(rej) != 1 or not rej[0][1][2].startswith("dead: use redis"))
    hand = handoff(repo)
    bad += ["handoff lacks Done/Left/Watch"] * (len(hand) != 1 or not all(w in hand[0][1][1] for w in ("Done: Bus built", "Left: python -B run.py", "Watch:")))
    bad += ["quiet pulse sent something"] * bool(pulse(repo, "pulseGHM: no session transcript for this workspace\n"))
    pl = pulse(repo, "reread  a.py read whole 4 times  needle: ...\n")
    bad += ["pulse not a note + a log"] * ([a[0] for _, a in pl] != ["note", "log"])
    calls.clear()
    send(repo, "memory", mem, go=True, runner=lambda a: (127, "deck is not on PATH"), say=said.append)
    bad += ["deck absent: ledger marked sent"] * any(h == mem[0][0] for h in json.loads((repo / SENT).read_text()))
    calls.clear()
    hook({"cwd": str(repo)}, runner=runner)
    hook({"cwd": str(repo)}, runner=runner)
    bad += [f"hook did not send handoff + rejected exactly once: {[c[0] for c in calls]}"] * (sorted(c[0] for c in calls) != ["handoff", "note"])
    bad += ["hook raised on a bad event"] * (hook({"cwd": 5}, runner=runner) != 0)
    with tempfile.TemporaryDirectory() as lone:            # copied without handoff_dirs.py beside it: still every folder
        shutil.copy(__file__, lone)
        alone = subprocess.run([sys.executable, "-I", "-S", "-B", "-c", "import sys; sys.path.insert(0, sys.argv[1]); import loom_deck as m; print(list(m.HANDOFF_DIRS))", lone],
                               cwd=lone, capture_output=True, text=True).stdout.strip()
    bad += [f"without handoff_dirs.py the folders were {alone}, not {list(HANDOFF_DIRS)}"] * (alone != str(list(HANDOFF_DIRS)))
    for item in bad:
        print("  " + item)
    print("LOOM DECK FAILED" if bad else "LOOM DECK OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv[1:]))
