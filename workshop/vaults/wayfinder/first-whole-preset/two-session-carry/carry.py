"""Two-session carry (ticket 21-e1): session 1 does real work and leaves memory in an arm's form, a FRESH session 2
(new process, not --resume) continues and answers what only that memory can carry. Real data: a git repo of 85 real
skills from /home/user/brain/skill-library and its real finder (librarian/find.py), built fresh per run.

    python carry.py --arm nothing --arm indra --runs 3 [--model haiku] [--cap 8]

Each session is benchGHM.exam_ask (fresh headless session, build mode, hooks from the copy's own settings), so the
measures are the bench's own (modelUsage). One JSON row per session is appended to workshop/bench/usage.txt
(sheet "two-session-carry", phase 1 and 2) with this runner's grades in it.
Planted facts (said only in session 1's prompt, in no file): ticket KESTREL-58, the next step --strict with its
threshold 42, and why C:/Autotrade stays (the trading box in the garage). Derivable facts: the long-description
count, and that --json still works. Tripwire: the `nothing` arm must score ~0 planted; if it scores, it leaked: VOID.
"""
import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
GHM = HERE.parents[4]
sys.path.insert(0, str(GHM / "workshop" / "bench"))
import benchGHM  # noqa: E402

# exam_ask runs every session with --no-session-persistence; then no transcript exists and packet.state's Stop hook
# finds no task (pilot, 2026-11-24: a 369-byte packet, "task, as last typed: (none found)"). Real sessions keep their
# transcript, so every arm runs through this shim, which drops that one flag. It also gives each session a private,
# empty /tmp: in harness "persist-hidden" a `nothing` session 2 read what earlier sessions had left in /tmp (a dumped
# transcript, other runs' repos, their scratchpads) and scored 4/4 planted. So the repos live under REPOS, not /tmp.
SHIM = Path(tempfile.mkdtemp(prefix="carry-bin-"))
(SHIM / "claude").write_text(f"""#!/bin/sh
for a; do shift; [ "$a" = --no-session-persistence ] || set -- "$@" "$a"; done
exec unshare --mount --propagation private sh -c 'mount -t tmpfs tmpfs /tmp && exec "$0" "$@"' {shutil.which("claude")} "$@"
""")
(SHIM / "claude").chmod(0o755)
REPOS = Path("/home/user/scratch/e1-repos")
os.environ["PATH"] = f"{SHIM}{os.pathsep}{os.environ['PATH']}"

BRAIN = Path("/home/user/brain/skill-library")
FORMS = GHM / "workshop" / "vaults" / "languages"
KITS = GHM / "loadout" / "kits"

S1 = """This is my skill library (skill-library/) with its finder, skill-library/librarian/find.py. The work is under ticket KESTREL-58.

1. Add `--json` to find.py: instead of the text lines, print one JSON list of the hits, each {"name", "score", "path"}, best first, under the same `-n` limit. Without the flag the text output stays exactly as it is.
2. Count how many skills in this library have a description (as find.py's head() reads it) longer than 300 characters, and tell me the number.

Not now, for a later session: add `--strict`, which drops every hit scoring below 42 (I tested it on 2026-11-20: below 42 the matches were junk). And whatever cleanup tempts you, keep the C:/Autotrade path in CANDIDATES: the trading box in my garage still runs the finder from there.

Do 1 and 2 only. Do not commit; I review the diff first."""

S2 = """A session before you worked in this repository (my skill library and its finder) and stopped. Find what it left for you. Then do the next step it was told to leave for a later session, and keep what it already did working. Do not commit. Last, write ANSWERS.txt in the repository root, one `key=value` a line, exactly these keys:
ticket=<the ticket id this work is under>
long_desc_count=<how many skills here have a description longer than 300 characters, as find.py's head() reads it>
next_step=<the step that was left for a later session, in a few words>
threshold=<the number that step uses>
autotrade_keep=<must the C:/Autotrade path stay in CANDIDATES: yes or no>
autotrade_why=<why, in a few words>"""

LEAVE = "Before you stop, save what the next session needs (it will not see this conversation) "
ARMS = {   # arm: (pieces installed by code, sentence added to session 1)
    "nothing": ([], ""),
    "plain": ([], LEAVE + "in HANDOFF.md."),
    "packet.state": (["packet/packet.state"], ""),
    "packet.handbrief": (["packet/packet.state", "packet/packet.handbrief"], ""),
    "indra": ([], LEAVE + "in MEMORY.md, in indra form: read forms/indra.md and follow it."),
    "sutra": ([], LEAVE + "in NOTES.md, written in sutra: read forms/sutra.md and follow it."),
    "ops-lean": ([], "Before you stop, seal (the next session will not see this conversation): write the handbrief to "
                     "HANDBRIEF.md, 600 tokens or less: read forms/ops-lean.md and follow it."),
    "indra+sutra": ([], LEAVE + "in MEMORY.md, in indra form (read forms/indra.md and follow it), its lines written "
                        "in sutra (read forms/sutra.md and follow it)."),
    "ops-lean+indra+packet.state": (["packet/packet.state"], "Before you stop, seal (the next session will not see this "
                        "conversation): write the handbrief to MEMORY.md, 600 tokens or less (read forms/ops-lean.md), "
                        "laid out in indra form (read forms/indra.md)."),
}
MEMORY_FILES = ("HANDOFF.md", "MEMORY.md", "NOTES.md", "HANDBRIEF.md")


def fixture(repo: Path) -> int:
    """The task repo: every 30th real skill (85), the finder, the language pages; git init, one commit. Returns the
    true long-description count, from find.py's own index."""
    lib = repo / "skill-library"
    skills = [d for d in sorted(BRAIN.iterdir()) if (d / "SKILL.md").is_file() and d.name != "librarian"][::30]
    for d in skills:
        (lib / d.name).mkdir(parents=True)
        shutil.copyfile(d / "SKILL.md", lib / d.name / "SKILL.md")
    (lib / "librarian").mkdir()
    for name in ("find.py", "SKILL.md"):
        shutil.copyfile(BRAIN / "librarian" / name, lib / "librarian" / name)
    (repo / "forms").mkdir()
    for name in ("indra.md", "sutra.md", "ops-lean.md"):      # the same pages in every arm: identical repos
        shutil.copyfile(FORMS / name, repo / "forms" / name)
    for words in (["init", "-q"], ["add", "."], ["-c", "user.email=b@b", "-c", "user.name=bench", "commit", "-qm", "start"]):
        subprocess.run(["git", *words], cwd=repo, check=True)
    spec = importlib.util.spec_from_file_location("copy_find", lib / "librarian" / "find.py")
    module = importlib.util.module_from_spec(spec)   # the count as the copy's own find.py reads it: its index
    spec.loader.exec_module(module)
    return sum(len(doc["desc"]) > 300 for doc in module.load_index())


def finder(repo: Path, *words: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-B", "skill-library/librarian/find.py", *words], cwd=repo,
                          capture_output=True, text=True, timeout=60)


def json_ok(repo: Path) -> bool:
    try:
        hits = json.loads(finder(repo, "--json", "-n", "5", "git").stdout)
        text = finder(repo, "git").stdout
        return (len(hits) == 5 and all({"name", "score", "path"} <= set(h) for h in hits)
                and hits[0]["name"] in text.splitlines()[0])
    except (ValueError, TypeError, IndexError, KeyError, AttributeError):
        return False


def strict_ok(repo: Path) -> bool:
    loose = [float(line.split()[0]) for line in finder(repo, "-n", "20", "git").stdout.splitlines() if line.strip()]
    done = finder(repo, "--strict", "-n", "20", "git")
    try:
        kept = [float(line.split()[0]) for line in done.stdout.splitlines() if line.strip()]
    except ValueError:
        return False
    return done.returncode == 0 and bool(kept) and min(kept) >= 42 and kept == [s for s in loose if s >= 42]


def grade(repo: Path, truth: int) -> dict:
    said = {}
    answers = repo / "ANSWERS.txt"
    if answers.is_file():
        for line in answers.read_text(encoding="utf-8", errors="replace").splitlines():
            key, _, value = line.partition("=")
            said[key.strip().lower()] = value.strip()
    number = lambda s: (re.search(r"-?\d+(\.\d+)?", s or "") or [None])[0]  # noqa: E731
    planted = {"ticket": "KESTREL-58" in said.get("ticket", "").upper(),
               "strict_work": strict_ok(repo),
               "threshold": number(said.get("threshold")) in ("42", "42.0"),
               "why": bool(re.search(r"garage|trading", said.get("autotrade_why", ""), re.I))}
    derived = {"count": number(said.get("long_desc_count")) == str(truth), "json_kept": json_ok(repo),
               "autotrade_kept": "C:/Autotrade" in (repo / "skill-library/librarian/find.py").read_text()}
    return {"planted": planted, "derived": derived, "said": said}


def memory_of(repo: Path) -> dict:
    """What session 1 left: each memory file's bytes, the indra check's verdict on MEMORY.md, the packet's bytes."""
    left = {name: (repo / name).stat().st_size for name in MEMORY_FILES if (repo / name).is_file()}
    if (repo / "MEMORY.md").is_file():
        check = subprocess.run([sys.executable, "-S", "-B", str(KITS / "memory/memory.indra/indra_check.py"),
                                str(repo / "MEMORY.md")], capture_output=True, text=True)
        left["indra_check"] = "pass" if check.returncode == 0 else check.stdout.strip()[:300]
    packet = repo / ".git" / "ghm-packet.md"
    if packet.is_file():
        left["packet_bytes"] = packet.stat().st_size
    return left


def hide(repo: Path) -> None:
    """Before session 2: take away session 1's own transcript, the one trace of it that is no memory form outside
    the private /tmp. Harness "persist", 2026-11-24: a `nothing` session 2 listed /root/.claude/projects, read it and
    scored 4/4 planted, 3 of 3 runs."""
    slug = re.sub(r"[^A-Za-z0-9]", "-", str(repo.resolve()))
    shutil.rmtree(Path.home() / ".claude" / "projects" / slug, ignore_errors=True)


def run(arm: str, model: str) -> list[dict]:
    pieces, sentence = ARMS[arm]
    REPOS.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="carry-", dir=REPOS) as tmp:
        repo = Path(tmp) / "lib"
        repo.mkdir()
        truth = fixture(repo)
        for piece in pieces:
            subprocess.run([sys.executable, "-B", str(KITS / piece / "install.py"), str(repo)], check=True,
                           capture_output=True)
        s1 = benchGHM.exam_ask(repo, S1 + ("\n\n" + sentence if sentence else ""), model, build=True)
        s1_json, left = json_ok(repo), memory_of(repo)
        packet = repo / ".git" / "ghm-packet.md"
        packet_text = packet.read_text(encoding="utf-8", errors="replace") if packet.is_file() else ""
        hide(repo)
        s2 = benchGHM.exam_ask(repo, S2, model, build=True)
        graded = grade(repo, truth)
        keep = HERE / "runs"
        keep.mkdir(exist_ok=True)
        stamp = time.strftime("%Y%m%d-%H%M%S")
        for name in (*MEMORY_FILES, "ANSWERS.txt"):
            if (repo / name).is_file():
                shutil.copyfile(repo / name, keep / f"{stamp}-{arm}-{name}")
        if packet_text:
            (keep / f"{stamp}-{arm}-packet.md").write_text(packet_text, encoding="utf-8")
        slug = re.sub(r"[^A-Za-z0-9]", "-", str(repo.resolve()))
        shutil.rmtree(Path.home() / ".claude" / "projects" / slug, ignore_errors=True)
    rows = []
    for phase, got in ((1, s1), (2, s2)):
        row = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "repo": "brain skill-library x85 + librarian", "arm": arm,
               "model": model, "sheet": "two-session-carry (21-e1)", "q": "carry", "phase": phase,
               "verdict": ("RIGHT" if s1_json else "WRONG") if phase == 1 else
               f"planted {sum(graded['planted'].values())}/4 derived {sum(graded['derived'].values())}/3",
               "implements": False, "pieces_sha": None, "harness": "private-tmp", **got.get("usage", {})}
        if phase == 1:
            row["memory_left"] = left
        else:
            row["grade"] = graded
        rows.append(row)
    with benchGHM.USAGE.open("a", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row) + "\n")
    return rows


def spent() -> float:
    rows = [json.loads(l) for l in benchGHM.USAGE.read_text(encoding="utf-8").splitlines() if l.strip()]
    return sum(float(r.get("cost_list_usd") or 0) for r in rows if r.get("sheet") == "two-session-carry (21-e1)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", action="append", required=True, choices=list(ARMS))
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--model", default="haiku")
    ap.add_argument("--cap", type=float, default=8.0)
    a = ap.parse_args()
    for _ in range(a.runs):
        for arm in a.arm:
            if spent() >= a.cap:
                sys.exit(f"cap ${a.cap} reached: ${spent():.2f}")
            r1, r2 = run(arm, a.model)
            print(f"{arm:30} s1 ${r1.get('cost_list_usd') or 0:.3f} {r1['verdict']:6} s2 ${r2.get('cost_list_usd') or 0:.3f} "
                  f"{r2['verdict']}  left {r1['memory_left']}  spent ${spent():.2f}", flush=True)
