"""acupuncturistGHM, GithubMaster's acupuncturist (GHM marks a tool that lives in GithubMaster). Finds where a
workspace's flow is blocked and names one small needle for each point. It reads only: it changes nothing, ever.

    python <GithubMaster>/loadout/acupuncturistGHM.py <repo> [<repo> ...]   one line per blocked point, exit 1 if any
    python <GithubMaster>/loadout/acupuncturistGHM.py --start <repo>        the same for a SessionStart hook: silent
                                                                         when the flow is free, never exit 1, a
                                                                         point told to one session and not again
                                                                         for a day
    python <GithubMaster>/loadout/acupuncturistGHM.py --selftest

The doctor (doctorGHM.py) and the acupuncturist look at different bodies. The doctor asks whether each PIECE is
present, current and running: a structural question, answered against what GithubMaster ships. The acupuncturist
asks whether WORK and USAGE can flow: whether git is stuck halfway through something, whether work exists only on
this machine, whether what a session carries before anyone types has swollen, whether scratch and untracked bulk
are piling up. None of these is a broken piece, so the doctor never tells them; each one quietly costs a session
time or tokens. The doctor may repair at a start (refresh(), untwin()); the acupuncturist never does: a needle is
a command for the session or the owner to run, the smallest one that frees that point.

Points, by meridian (each line reads `<point>  <what is blocked>  needle: <command>`):
  git
    lock        .git/index.lock is older than LOCK_AGE: a git that died left it, and every git command now fails
    midway      a merge, rebase, cherry-pick, revert or bisect was started and not finished
    detached    HEAD is on no branch: a commit made now belongs to nothing and is easy to lose
    unpushed    commits that are on no remote. In a cloud session the container is reclaimed and they go with it
    stash       STASH_MAX or more stashes: work set aside and forgotten
    bulky       an untracked file git does not ignore is BULKY or more bytes: one `git add .` commits it, one
                Read of it fills a context
  usage
    claude.md   CLAUDE.md and .claude/CLAUDE.md together are over CLAUDE_MAX bytes: they ride in every request
    rules       the rules in .claude/rules/ with no `paths:` (those load at every start) are over RULES_MAX bytes
    swelled     the start load this counts (CLAUDE.md, those rules, each listed skill's name and whole description) grew
                by SWELL_PART and SWELL_BYTES or more since the last session start that was examined here
  disk
    scratch     scratch/ holds over SCRATCH_MAX bytes: trimmed outputs and leftovers no one reads again
  flow (pulseGHM.py: the last session's transcript against this workspace's own norm)
    cold, results, hooks, helpers, reread, back, breath: where the last session spent more than usual; at most
                three, strongest first. The meridians above read the workspace; this one reads how it was used

What it does not count: what start hooks print (running them costs a start; `benchGHM.py --startload <repo>` does),
tool definitions, the system prompt and plugins. Every threshold below is the owner's to change: none is measured,
each is a round number picked so a healthy workspace (GithubMaster itself on 2026-12-04) shows no point.
Cost to a session: 0 bytes while the flow is free; one line per blocked point, once a day.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

LOCK_AGE = 10 * 60          # seconds an index.lock may stand before it is called stale
STASH_MAX = 3
CLAUDE_MAX = 12_000         # bytes
RULES_MAX = 8_000           # bytes
SWELL_PART, SWELL_BYTES = 0.20, 2_000
SCRATCH_MAX = 50_000_000    # bytes
BULKY = 5_000_000           # bytes
TOLD = "acupuncturist-told.json"    # in the repository's shared git folder, so its worktrees share it
PULSE = "acupuncturist-pulse.json"  # the start load last examined at a session start, beside it
REMIND = 24 * 3600


def git(repo: Path, *args: str) -> tuple[str, int]:
    try:
        run = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, encoding="utf-8",
                             errors="replace", timeout=20)
        return run.stdout.strip(), run.returncode
    except (OSError, subprocess.SubprocessError):
        return "", 1


def gitdir(repo: Path) -> Path | None:
    """This checkout's own git folder (a worktree has its own; HEAD, the index and a rebase live there)."""
    out, code = git(repo, "rev-parse", "--absolute-git-dir")
    return Path(out) if code == 0 and out else None


def common(repo: Path) -> Path | None:
    """The git folder every worktree of the repository shares: where what was told is kept."""
    out, code = git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir")
    return Path(out) if code == 0 and out else gitdir(repo)


def size(path: Path) -> int:
    total = 0
    for root, _, files in os.walk(path):
        for name in files:
            try:
                total += os.lstat(os.path.join(root, name)).st_size
            except OSError:
                pass
    return total


def kb(n: float) -> str:
    return f"{n / 1_000_000:.1f} MB" if n >= 1_000_000 else f"{n / 1000:.1f} KB"


def front(text: str) -> dict:
    """A SKILL.md's front matter as {key: value}, with a value that runs over several lines joined the way YAML
    reads it: `description: >-` (folded) or `|` (literal) and its indented lines, or a plain value whose indented
    lines go on. Before 2026-12-14 only the `description:` line itself was counted, so semgrep's folded
    description counted 28 bytes while the model was shown 714."""
    head = re.match(r"\A\ufeff?---\n(.*?)\n---", text.replace("\r\n", "\n"), re.S)
    out, key = {}, ""
    for line in (head.group(1).splitlines() if head else []):
        m = re.match(r"([A-Za-z][\w-]*):[ \t]*(.*)$", line)
        if m and not line[:1].isspace():
            key, value = m.group(1), m.group(2).strip()
            out[key] = "" if re.fullmatch(r"[>|][+-]?", value) else value
        elif key and line.strip():
            out[key] = (out[key] + " " + line.strip()).strip()
    for key, value in out.items():
        if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
            out[key] = value[1:-1].replace('\\"', '"')
    return out


def listed_skills(repo: Path) -> dict:
    """{skill folder: (name, description)} for each .claude/skills/*/SKILL.md the model is shown at start. Left out:
    one whose front matter says `disable-model-invocation: true`, and one marked `user-invocable-only` (or "off")
    in skillOverrides of .claude/settings.json or settings.local.json (the local file wins): those stay in the /
    menu but cost nothing at start. benchGHM.model_skills reads this, so the bench and this count the same."""
    overrides = {}
    for name in ("settings.json", "settings.local.json"):
        try:
            got = json.loads((repo / ".claude" / name).read_text(encoding="utf-8")).get("skillOverrides")
        except (OSError, ValueError, AttributeError):
            got = None
        overrides.update(got if isinstance(got, dict) else {})
    seen = {}
    for page in sorted((repo / ".claude" / "skills").glob("*/SKILL.md")):
        head = front(page.read_text(encoding="utf-8", errors="replace"))
        name = head.get("name") or page.parent.name
        if str(head.get("disable-model-invocation", "")).lower() == "true":
            continue
        if {overrides.get(name), overrides.get(page.parent.name)} & {"user-invocable-only", "off"}:
            continue
        seen[page.parent.name] = (name, head.get("description", ""))
    return seen


def load(repo: Path) -> dict:
    """The start load this can count without starting a session, in bytes, by part (benchGHM.start_bytes counts
    the same parts and runs the start hooks too, which costs a start; this must stay cheap)."""
    claude = sum(p.stat().st_size for p in (repo / "CLAUDE.md", repo / ".claude" / "CLAUDE.md") if p.is_file())
    rules = 0
    for page in sorted((repo / ".claude" / "rules").glob("**/*.md")):
        if not re.match(rb"\A(\xef\xbb\xbf)?---\r?\n(.*?\n)?paths:", page.read_bytes()[:4000], re.S):
            rules += page.stat().st_size
    skills = sum(len(f"{name}: {text}".encode()) for name, text in listed_skills(repo).values())
    return {"claude.md": claude, "rules": rules, "skills": skills}


def git_points(repo: Path, now: float) -> list[str]:
    own = gitdir(repo)
    if not own:
        return []
    found = []
    lock = own / "index.lock"
    try:
        age = now - lock.stat().st_mtime
    except OSError:
        age = -1
    if age >= LOCK_AGE:
        found.append(f"lock        .git/index.lock is {int(age // 60)} min old and every git command fails on it  "
                     f"needle: if no git is running, `rm {lock.as_posix()}`")
    rebasing = (own / "rebase-merge").exists() or (own / "rebase-apply").exists()
    for mark, what, verb in (("rebase-merge", "a rebase", "rebase"), ("rebase-apply", "a rebase or am", "rebase"),
                             ("MERGE_HEAD", "a merge", "merge"), ("CHERRY_PICK_HEAD", "a cherry-pick", "cherry-pick"),
                             ("REVERT_HEAD", "a revert", "revert"), ("BISECT_LOG", "a bisect", "bisect")):
        if (own / mark).exists():
            end = "`git bisect reset`" if verb == "bisect" else f"`git {verb} --continue` or `git {verb} --abort`"
            found.append(f"midway      {what} was started and not finished  needle: `git status`, then {end}")
            break
    branch, code = git(repo, "symbolic-ref", "-q", "--short", "HEAD")
    has_commit = git(repo, "rev-parse", "-q", "--verify", "HEAD")[1] == 0
    if code != 0 and has_commit and not rebasing:
        found.append("detached    HEAD is on no branch: what is committed now belongs to nothing  "
                     "needle: `git switch -c <name>`")
    if code == 0 and has_commit and git(repo, "remote")[0]:
        ahead, ok = git(repo, "rev-list", "--count", "@{upstream}..HEAD")
        if ok != 0:                                         # no upstream: what no remote branch holds
            ahead = git(repo, "rev-list", "--count", "HEAD", "--not", "--remotes")[0]
        if ahead.isdigit() and int(ahead) > 0:
            n = int(ahead)
            found.append(f"unpushed    {n} commit{'s' if n > 1 else ''} on {branch} {'are' if n > 1 else 'is'} on no remote "
                         f"and would be lost with this machine  needle: `git push -u origin {branch}`")
    stashes = git(repo, "stash", "list")[0].splitlines()
    if len(stashes) >= STASH_MAX:
        found.append(f"stash       {len(stashes)} stashes are set aside  needle: `git stash list`, then "
                     "`git stash drop <entry>` for each one no longer wanted")
    for line in git(repo, "ls-files", "-z", "--others", "--exclude-standard")[0].split("\0"):
        try:
            big = (repo / line).stat().st_size if line else 0
        except OSError:
            big = 0
        if big >= BULKY:
            found.append(f"bulky       {line} ({kb(big)}) is untracked and not ignored  "
                         f"needle: add `{line}` to .gitignore, or delete it")
    return found


def points(repo: Path, now: float | None = None, remember: bool = False, session: str = "") -> list[str]:
    """Every blocked point in one checkout, one line each. remember=True keeps this start load as the pulse the
    next examination compares with (a session start does; a look by hand does not move it). session: the one now
    starting, whose own transcript is not the last session's."""
    now = time.time() if now is None else now
    repo = Path(repo).resolve()
    found = git_points(repo, now)
    is_load = load(repo)
    if is_load["claude.md"] > CLAUDE_MAX:
        found.append(f"claude.md   CLAUDE.md is {kb(is_load['claude.md'])}, carried in every request  "
                     "needle: the claude-md-diet skill (sort, then cut)")
    if is_load["rules"] > RULES_MAX:
        found.append(f"rules       .claude/rules/ load {kb(is_load['rules'])} at every start  "
                     "needle: give each rule that is not for every file a `paths:` line")
    keep = common(repo)
    try:
        before = json.loads((keep / PULSE).read_text(encoding="utf-8")) if keep else {}
    except (OSError, ValueError):
        before = {}
    if isinstance(before, dict) and all(isinstance(before.get(k), int) for k in is_load):
        was, now_total = sum(before[k] for k in is_load), sum(is_load.values())
        if now_total - was >= SWELL_BYTES and now_total >= was * (1 + SWELL_PART):
            grew = max(is_load, key=lambda k: is_load[k] - before[k])
            found.append(f"swelled     the start load grew from {kb(was)} to {kb(now_total)}, most in {grew}  "
                         "needle: `git log --stat -5 -- CLAUDE.md .claude/rules .claude/skills` to see what came in")
    if remember and keep:
        try:
            (keep / (PULSE + ".tmp")).write_text(json.dumps(is_load), encoding="utf-8")
            os.replace(keep / (PULSE + ".tmp"), keep / PULSE)
        except OSError:
            pass
    scratch = repo / "scratch"
    heap = size(scratch) if scratch.is_dir() else 0
    if heap > SCRATCH_MAX:
        found.append(f"scratch     scratch/ holds {kb(heap)}  needle: `find scratch -type f -mtime +2 -delete`")
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import pulseGHM
        found += pulseGHM.points(repo, skip=session)[1]
    except Exception:                  # transcripts are Claude Code's format and can change: the flow goes unread
        pass
    return found


def report(repo: Path, found: list[str], now: float | None = None) -> str:
    """What a session start is told: each point once, to the first session that starts after it appears, and
    again after REMIND if it is still there. A count that moves (3 stashes, then 4) is the same point."""
    now = time.time() if now is None else now
    keep = common(repo)
    try:
        told = json.loads((keep / TOLD).read_text(encoding="utf-8")) if keep else {}
    except (OSError, ValueError):
        told = {}
    key = lambda line: re.sub(r"[\d.]+", "#", line)
    told = {k: at for k, at in told.items() if isinstance(at, (int, float)) and now - at < REMIND} if isinstance(told, dict) else {}
    new = [line for line in found if key(line) not in told]
    if new and keep:
        try:
            (keep / (TOLD + ".tmp")).write_text(json.dumps({**told, **{key(line): now for line in new}}, indent=1), encoding="utf-8")
            os.replace(keep / (TOLD + ".tmp"), keep / TOLD)
        except OSError:
            pass                       # what cannot be remembered is told again next time: the safe way round
    if not new:
        return ""
    return "\n".join([f"acupuncturistGHM: FLOW BLOCKED AT {len(new)} POINT{'S' if len(new) > 1 else ''}. Name them to the owner "
                      "in one line; run a needle only when the owner agrees or it is plainly safe:"]
                     + ["  " + line for line in new])


def start() -> int:
    """The SessionStart hook. The checkout examined is the one holding the session's folder (the event's cwd): in
    a git worktree Claude Code runs the main checkout's hooks."""
    try:
        event = {} if sys.stdin.isatty() else json.load(sys.stdin)
    except (ValueError, OSError):
        event = {}
    event = event if isinstance(event, dict) else {}
    args = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
    try:
        at = Path(event.get("cwd") or (args[0] if args else os.getcwd()))
        repo = Path(git(at, "rev-parse", "--show-toplevel")[0] or at).resolve()
        said = report(repo, points(repo, remember=True, session=str(event.get("session_id") or "")))
    except Exception as error:                   # never stops a session from starting
        said = f"acupuncturistGHM: could not examine this workspace: {type(error).__name__}: {error}"
    if said:
        print(said)
    return 0


def selftest() -> int:
    """Each point planted in a throwaway repo is found alone; a clean one shows none; a start tells a point once."""
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")   # fixtures answer to no machine's git config (2026-12-05)
    import tempfile
    cases = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo, remote = Path(tmp) / "repo", Path(tmp) / "remote.git"
        repo.mkdir()
        c = ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
        git(Path(tmp), "init", "-q", "--bare", str(remote))
        git(repo, "init", "-q", "-b", "main")
        git(repo, *c, "commit", "-q", "--allow-empty", "-m", "a")
        git(repo, "remote", "add", "origin", str(remote))
        git(repo, "push", "-q", "-u", "origin", "main")
        names = lambda: [line.split()[0] for line in points(repo)]
        cases.append(("a clean repo shows no point", names() == []))
        git(repo, *c, "commit", "-q", "--allow-empty", "-m", "b")
        cases.append(("an unpushed commit is found", names() == ["unpushed"]))
        git(repo, "push", "-q")
        lock = repo / ".git" / "index.lock"
        lock.write_text("")
        os.utime(lock, (time.time() - 3600, time.time() - 3600))
        cases.append(("a stale index.lock is found", names() == ["lock"]))
        lock.unlink()
        (repo / ".git" / "MERGE_HEAD").write_text("x")
        cases.append(("a merge left midway is found", names() == ["midway"]))
        (repo / ".git" / "MERGE_HEAD").unlink()
        git(repo, "checkout", "-q", "--detach")
        cases.append(("a detached HEAD is found", names() == ["detached"]))
        git(repo, "checkout", "-q", "main")
        for i in range(STASH_MAX):
            (repo / "s.txt").write_text(str(i))
            git(repo, *c, "stash", "push", "-q", "-u", "-m", f"t{i}")
        cases.append(("a pile of stashes is found", names() == ["stash"]))
        git(repo, "stash", "clear")
        (repo / "big.bin").write_bytes(b"\0" * BULKY)
        cases.append(("a bulky untracked file is found", names() == ["bulky"]))
        (repo / "big.bin").unlink()
        (repo / "CLAUDE.md").write_text("x" * (CLAUDE_MAX + 1))
        points(repo, remember=True)
        cases.append(("a big CLAUDE.md is found, and a first reading is no swell", names() == ["claude.md"]))
        (repo / "CLAUDE.md").write_text("x" * (CLAUDE_MAX * 2))
        cases.append(("a start load that grew is found", names() == ["claude.md", "swelled"]))
        (repo / "CLAUDE.md").unlink()
        (repo / ".claude" / "rules").mkdir(parents=True)
        (repo / ".claude" / "rules" / "a.md").write_text("x" * (RULES_MAX + 1))
        (repo / ".claude" / "rules" / "b.md").write_text("---\npaths: src/**\n---\n" + "x" * (RULES_MAX + 1))
        points(repo, remember=True)
        cases.append(("an unconditional rule counts, a `paths:` rule does not", names() == ["rules"]))
        (repo / "scratch").mkdir()
        (repo / "scratch" / "x").write_bytes(b"\0" * (SCRATCH_MAX + 1))
        cases.append(("a heavy scratch/ is found", "scratch" in names()))
        found = points(repo)
        first, second = report(repo, found), report(repo, found)
        later = report(repo, found, now=time.time() + REMIND + 1)
        cases.append(("a start tells a point once, and again a day later", bool(first) and second == "" and bool(later)))
        sk = Path(tmp) / "skills"
        for folder, head in (("fold", "name: fold\ndescription: >-\n  one two\n  three"), ("plain", 'name: plain\ndescription: "say \\"hi\\""'),
                             ("off", "name: off\ndescription: gone\ndisable-model-invocation: true"), ("shelved", "name: shelved\ndescription: gone")):
            (sk / ".claude" / "skills" / folder).mkdir(parents=True)
            (sk / ".claude" / "skills" / folder / "SKILL.md").write_text(f"---\n{head}\n---\nbody\n")
        (sk / ".claude" / "settings.json").write_text('{"skillOverrides": {"shelved": "user-invocable-only"}}')
        cases.append(("a folded description counts whole; a hidden skill counts nothing",
                      listed_skills(sk) == {"fold": ("fold", "one two three"), "plain": ("plain", 'say "hi"')}
                      and load(sk)["skills"] == len("fold: one two three") + len('plain: say "hi"')))
        plain = Path(tmp) / "plain"
        plain.mkdir()
        cases.append(("a folder that is no git checkout is examined without error", points(plain) == []))
    problems = [label for label, held in cases if not held]
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("ACUPUNCTURIST " + ("FAILED" if problems else f"OK ({len(cases)} cases)"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    if "--start" in sys.argv:
        sys.exit(start())
    args = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
    blocked = 0
    for folder in map(Path, args):
        found = points(folder)
        blocked += len(found)
        print(f"{folder}: " + ("flowing" if not found else f"{len(found)} blocked points"))
        print("".join(f"    {line}\n" for line in found), end="")
    print(__doc__ if not args else f"{'FLOWING' if not blocked else 'BLOCKED'}: {blocked} points")
    sys.exit(1 if blocked else 0)
