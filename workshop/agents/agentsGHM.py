"""agentsGHM: GithubMaster's bounded agents. Measure GHM, launch one agent once, judge it from outside by code.

    python -B workshop/agents/agentsGHM.py list                       every agent by launch rank: goal, metrics, receipt
    python -B workshop/agents/agentsGHM.py board [--slow] [--json] [--only a,b] [--root DIR] [--fleet DIR ...]
                                                                      every metric now: the scoreboard all agents share
    python -B workshop/agents/agentsGHM.py check AGENT [--root DIR]   exit 0 when every target of AGENT holds, 1 not
    python -B workshop/agents/agentsGHM.py signals [--json] [--slow]  each meter's open findings as work items, each named
                                                                      with the consumer that should act on it (the glue bus)
    python -B workshop/agents/agentsGHM.py launch AGENT [--dry-run] [--max-usd N] [--resume] [--again "WHY"]
    python -B workshop/agents/agentsGHM.py brief AGENT [--resume] [--again "WHY"]
                                                                      the same agent for plain Claude Code (no SDK, no
                                                                      API key): its task is written into its worktree
    python -B workshop/agents/agentsGHM.py check AGENT --record       after a by-hand session: the judged receipt
    python -B workshop/agents/agentsGHM.py next [--dry-run] [--max-usd N]   the first agent in launch order with no DONE
                                                                      receipt: one bounded launch per call
    python -B workshop/agents/agentsGHM.py seed > workshop/agents/SEED.svg
                                                                      the constitution's centre and the six articles
                                                                      this work wrote, drawn as a Seed of Life
    python -B workshop/agents/agentsGHM.py --selftest                 policy, parsers, targets and a stand-in launch: no tokens

An agent is a folder beside this file: agent.json (model, tools, caps, metrics with targets, what it may push),
system.md (its role) and first.md (its first message). RULES.md is put in front of every system prompt.

Bounded by construction. Every agent has a goal (its targets), done-criteria judged here by code (never by the agent),
and four stops: turns, dollars (the SDK's max_budget_usd), wall minutes, and for paid bench runs a spend cap this
file enforces from the bench's own rows. A launch runs one session. A receipt saying DONE refuses a second launch;
CAPPED or STOPPED needs --resume (the same session) or --again "WHY". Nothing here schedules anything, and the
policy hook refuses a session that tries to (crontab, schtasks, nightshift schedule or loop, chain on, everywhere on).

Where the work lands. Each agent works in its own worktree, .claude/worktrees/agent-NAME, on the branch
agents/NAME-YYYYMMDD cut from origin/master (from this checkout's HEAD while master lacks this folder), and opens a
pull request. Nothing is merged by an agent and nothing is
pushed to master: the policy hook refuses both, GHM's own guards (the project settings are loaded) refuse them again.
The receipt (before, after, targets, cost, stop) and the agent's report are committed to its branch under
workshop/agents/receipts/ and workshop/agents/reports/, and a copy of the receipt is kept in $GHM_DATA/agents/.

Needs: Python 3.11+, git, and for a launch the claude-agent-sdk package (with uv installed it is fetched for the run,
as nightshift does) and a signed-in Claude Code or ANTHROPIC_API_KEY. board, check, signals and list need neither.
"""

from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import tokenize
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import paid  # noqa: E402          the `claude` an agent's session finds: one spend book for all it buys
ROOT = HERE.parents[1]
DATA = Path(os.environ.get("GHM_DATA") or Path.home() / ".githubmaster") / "agents"
CARD_MARK = "<!-- ghm-agent:pr-lander -->"      # a PR card's first line; a PR with one is decided
WAVES = "workshop/research/2026-12-26_wave-system"
SIBLINGS = ("skill-maestro", "maestro-companions", "science-personas")   # GHM workspaces beside GHM (frugal)
PROTECTED = ("CLAUDE.md", "CONSTITUTION.md", "config/checks.txt", "config/twins-allowed.txt", "config/renames.txt",
             ".claude/settings.json", ".githooks/", ".mcp.json", "workshop/agents/", "workshop/archived/")
# The meters that judge the agents. "Judged by code, never by the agent" means nothing if the agent may edit the code
# (found 2026-12-29: every meter below was writable, so forged.py could be taught to plant fewer faults, hear.txt to
# ask easier held-out questions, checkupGHM's DESC_CAP to grow, collect.py to count fewer waits). Writes are refused,
# and a branch that changed one anyway (sed -i, a script) ends VOID, never DONE.
JUDGES = (WAVES + "/forged.py", WAVES + "/manual.py", WAVES + "/vows.py", "workshop/bench/ladderGHM.py",
          "workshop/bench/crownGHM.py", "workshop/bench/stampGHM.py", "workshop/bench/checkupGHM.py",
          "workshop/build/lookGHM.py", "loadout/hear.txt", "workshop/vaults/sessions/collect.py")
PROTECTED = PROTECTED + JUDGES
WRITERS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
BENCH_RE = re.compile(r"benchGHM\.py[^|;&]*--exam|seriesGHM\.py(?![^|;&]*--grade)|swe_arms\.py[^|;&]*\brun\b|"
                      r"liveGHM\.py\s+(?!--selftest)\S|evolverGHM\.py[^|;&]*--cap|fleetGHM\.py[^|;&]*--go|jobGHM\.py[^|;&]*\brace\b")
DENY = (   # (pattern, why) for Bash and PowerShell commands, whatever the agent
    (r"\bgit\b[^|;&\n]*\bpush\b[^|;&\n]*(\bmaster\b|\bmain\b)", "a push to master or main is Max's"),
    (r"\bgit\b[^|;&\n]*\bpush\b[^|;&\n]*(\s--force(-with-lease)?\b|\s-f\b|\s\+[\w/])", "no force push"),
    (r"--no-verify\b|core\.hooksPath", "GHM's git hooks stay on"),
    (r"\bgh\s+pr\s+(merge|close|ready)\b|\bgh\s+api\b[^|;&\n]*/merge\b", "merging, closing or readying a PR is Max's"),
    (r"\bgh\s+(repo|release|secret|workflow\s+(enable|disable))\b", "repository settings are Max's"),
    (r"\b(crontab|schtasks|launchctl|systemctl\s+(enable|start)|at\s+now)\b", "agents never schedule anything"),
    (r"nightshift\S*\s+(setup|schedule|loop|run)\b|\bchain\s+on\b|everywhereGHM\.py\s+on\b|\bschedule\s+on\b",
     "agents never start recurring or other agents"),
    (r"\bawayGHM\.py\b|\bghm\s+away\b|\bclaude\s+(-p|--print)\b", "no nested paid sessions outside the bench cap"),
)


# ---------------------------------------------------------------- running GHM's own tools

def run(cmd: list, root: Path, timeout: int = 900) -> tuple[int, str]:
    """A GHM script under this Python, from the repo root; (exit, stdout+stderr). A missing script or a timeout is
    (127 or 124, why), never an exception: one meter that cannot run must not stop the board."""
    script = root / cmd[0]
    if not script.is_file():
        return 127, f"{cmd[0]} is not in {root}"
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
    try:
        p = subprocess.run([sys.executable, "-B", str(script), *cmd[1:]], cwd=root, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout, env=env, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return 124, f"{cmd[0]} passed {timeout} s"
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def git(root: Path, *args: str) -> str:
    p = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", stdin=subprocess.DEVNULL)
    return p.stdout.strip() if p.returncode == 0 else ""


def cached(ctx: dict, key: str, make):
    if key not in ctx["cache"]:
        ctx["cache"][key] = make()
    return ctx["cache"][key]


# ---------------------------------------------------------------- parsers (pure: the selftest feeds them text)

def parse_ladder(text: str) -> dict:
    line = next((l for l in text.splitlines() if l.startswith("LADDER")), "")
    return {int(a): int(b) for a, b in re.findall(r"P(-?\d+): (\d+)", line)}


def parse_count(pattern: str, text: str, group: int = 1):
    m = re.search(pattern, text, re.M)
    return int(m.group(group)) if m else None


def parse_undone(text: str) -> dict:
    out = {}
    for title, n in re.findall(r"^## (.+?) \((\d+)\)\s*$", text, re.M):
        key = ("waits" if title.startswith("Waits on Max") else "session" if title.startswith("A session could") else
               "unsorted" if title.startswith("Not sorted") else "probably" if title.startswith("Probably done") else title)
        out[key] = int(n)
    return out


def parse_doctor(text: str):
    first = text.strip().splitlines()[0] if text.strip() else ""
    m = re.search(r":\s*(\d+) faults?", first)
    if m:
        return int(m.group(1))
    return 0 if re.search(r"\balive\b", first) else None


def code_text(path: Path) -> str:
    """A .py file without its comments and docstrings: a wire is code that reads, not a sentence that mentions."""
    src = path.read_text(encoding="utf-8", errors="replace")
    try:
        import ast
        tree = ast.parse(src)
        drop = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.body:
                first = node.body[0]
                if isinstance(first, ast.Expr) and isinstance(getattr(first, "value", None), ast.Constant) \
                        and isinstance(first.value.value, str):
                    drop.update(range(first.lineno, (first.end_lineno or first.lineno) + 1))
        lines = [l for i, l in enumerate(src.splitlines(), 1) if i not in drop]
        kept = []
        for tok in tokenize.generate_tokens(io.StringIO("\n".join(lines) + "\n").readline):
            if tok.type != tokenize.COMMENT:
                kept.append(tok.string)
        return " ".join(kept)
    except (SyntaxError, tokenize.TokenError, ValueError):
        return src


# The glue: one meter's findings, read by the tool that turns them into work. A pair is linked when the consumer reads
# the producer in code (a .py, comments and docstrings left out) or names it in an agent's instructions (a .md task).
# Fixed here, so the agent that builds the glue cannot move its own goalposts (it may not edit workshop/agents/).
PAIRS = (
    ("verifyGHM", "cloud-environment/nightshift/task.md"), ("mutantsGHM", "cloud-environment/nightshift/task.md"),
    ("incidents.txt", "cloud-environment/nightshift/task.md"), ("clinic", "workshop/bench/evolveGHM.py"),
    ("fulluseGHM", "workshop/lab/evolverGHM.py"), ("ladderGHM", "loadout/ghmGHM.py"), ("hearGHM", "loadout/ghmGHM.py"),
    ("LIVE.md", "workshop/bench/ladderGHM.py"), ("vows", "workshop/bench/nextGHM.py"),
    ("crownGHM", "workshop/bench/nextGHM.py"), ("ladderGHM", "cloud-environment/nightshift/task.md"),
    ("forged", "cloud-environment/nightshift/task.md"), ("ASKED", "cloud-environment/nightshift/task.md"),
    ("agentsGHM", "cloud-environment/nightshift/task.md"), ("UNDONE", "loadout/kits/loom/factory/factory.line"),
    ("agentsGHM", "loadout/kits/loom/factory/factory.line"), ("receipts", "loadout/weeklyGHM.py"),
    ("agentsGHM", "loadout/weeklyGHM.py"), ("UNDONE", "loadout/weeklyGHM.py"), ("vows", "loadout/weeklyGHM.py"),
    ("ASKED", "loadout/weeklyGHM.py"), ("fleetGHM", "loadout/weeklyGHM.py"), ("doctorGHM", "loadout/weeklyGHM.py"),
    ("stampGHM", "workshop/bench/checkupGHM.py"), ("metabolismGHM", "cloud-environment/nightshift/task.md"),
    ("manual.py", "workshop/bench/verifyGHM.py"), ("agentsGHM", "loadout/ghmGHM.py"),
)


def linked(root: Path, producer: str, consumer: str) -> bool:
    path = root / consumer
    files = [f for f in path.rglob("*") if f.is_file()] if path.is_dir() else [path] if path.is_file() else []
    for f in files:
        if f.suffix == ".py" and producer in code_text(f):
            return True
        if f.suffix in (".md", ".txt", ".json", ".yml") and producer in f.read_text(encoding="utf-8", errors="replace"):
            return True
    return False


# ---------------------------------------------------------------- the metrics (value, note); None when unmeasurable

def m_ladder(ctx, which):
    counts = cached(ctx, "ladder", lambda: parse_ladder(run(["workshop/bench/ladderGHM.py"], ctx["root"])[1]))
    if not counts:
        return None, "ladderGHM gave no LADDER line"
    if which == "p3":
        return sum(n for lvl, n in counts.items() if lvl >= 3), f"pieces that ran in a paid session (P3+); rungs {counts}"
    return counts.get(-1, 0), "pieces with no selftest (P-1)"


def m_unreachable(ctx):
    code, out = run(["workshop/build/lookGHM.py", "unused"], ctx["root"])
    n = parse_count(r"^(\d+) pieces no stack", out)
    return (n if n is not None else (0 if code == 0 else None)), "pieces in no stack and no preset"


def m_vows(ctx):
    code, out = run([WAVES + "/vows.py"], ctx["root"])
    return (len(re.findall(r"^owed\s", out, re.M)) if code != 127 else None), "promises written and still owed"


def default_preset(root: Path) -> str:
    path = root / "loadout/presets/everywhereGHM.py"
    text = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
    m = re.search(r'^DEFAULT = "([^"]+)"', text, re.M)
    return m.group(1) if m else "keel"


def m_bench_missing(ctx):
    preset = default_preset(ctx["root"])
    code, out = run(["workshop/bench/crownGHM.py", "missing", preset], ctx["root"])
    return (len(re.findall(r"^\d+ more:", out, re.M)) if code != 127 else None), f"runs the crown bar still lacks for {preset}"


def m_unstamped(ctx):
    _, out = run(["workshop/bench/stampGHM.py", "check"], ctx["root"])
    m = re.search(r"(\d+) print a verdict table; (\d+) of those are stamped", out)
    return (int(m.group(1)) - int(m.group(2)) if m else None), "verdict pages with no pieces_sha stamp"


def m_forged(ctx):
    _, out = run([WAVES + "/forged.py"], ctx["root"], timeout=1800)
    m = re.search(r"(\d+) of (\d+) faults noticed", out)
    return (int(m.group(2)) - int(m.group(1)) if m else None), "planted guard/check faults their own selftest misses"


def m_unpinned(ctx):
    _, out = run(["loadout/ghmGHM.py", "api", "commands"], ctx["root"])
    try:
        rows = json.loads(out)
    except ValueError:
        return None, "ghm api commands gave no JSON"
    return sum(not r.get("pinned") for r in rows), f"CONTRACT rows no surface case pins, of {len(rows)}"


def m_dead_refs(ctx):
    code, out = run([WAVES + "/manual.py", "gone"], ctx["root"])
    return (len(re.findall(r"^[^\s:]+:\d+: ", out, re.M)) if code != 127 else None), "commands and paths the docs name that are gone"


def m_finder(ctx):
    _, out = run(["loadout/hearGHM.py", "--exam"], ctx["root"])
    m = re.search(r"held: right answer first (\d+) of (\d+)", out)
    return (int(m.group(2)) - int(m.group(1)) if m else None), "held-out questions whose right answer is not first"


def m_skills(ctx, which):
    def load():
        spec = importlib.util.spec_from_file_location("agents_checkup", ctx["root"] / "workshop/bench/checkupGHM.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.descriptions(ctx["root"]), mod.DESC_CAP
    try:
        rows, cap = cached(ctx, "skills", load)
    except Exception as error:      # a checkup that cannot load is a None here, and a fault in the checkup itself
        return None, f"checkupGHM did not load: {error}"
    if which == "cap":
        return sum(size > cap for _, size, _ in rows), f"descriptions over the {cap}-byte listing cap, of {len(rows)}"
    return sum(1 for _, size, ex in rows if size and not ex), "descriptions with no trigger or example call"


def github(ctx):
    def fetch():
        url = git(ctx["root"], "remote", "get-url", "origin")
        m = re.search(r"github\.com[:/]([^/]+/[^/.]+)", url)
        if not m:
            return None, "no GitHub origin"
        slug = m.group(1)
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
        if not token and shutil.which("gh"):
            p = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
            token = p.stdout.strip() if p.returncode == 0 else ""

        def get(path):
            try:
                req = urllib.request.Request("https://api.github.com/repos/" + slug + path,
                                             headers={"Accept": "application/vnd.github+json", "User-Agent": "agentsGHM",
                                                      **({"Authorization": "Bearer " + token} if token else {})})
                with urllib.request.urlopen(req, timeout=30) as r:
                    return json.loads(r.read().decode())
            except (OSError, ValueError) as error:
                # Python's own TLS can fail where gh's works: on Max's PC urlopen said "certificate has expired"
                # while gh pr create went through (2026-12-29). gh brings its own certificates and its login.
                if not shutil.which("gh"):
                    raise
                p = subprocess.run(["gh", "api", "repos/" + slug + path], capture_output=True, text=True,
                                   encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=60)
                if p.returncode != 0:
                    raise RuntimeError(f"{error}; gh api: {(p.stderr or p.stdout).strip()[:200]}") from error
                return json.loads(p.stdout)
        try:
            prs = get("/pulls?state=open&per_page=100")
            out = []
            for pr in prs:
                comments = get(f"/issues/{pr['number']}/comments?per_page=100")
                full = get(f"/pulls/{pr['number']}")
                out.append({"number": pr["number"], "draft": pr.get("draft"), "state": full.get("mergeable_state"),
                            "conflict": conflict_of(full), "card": any(CARD_MARK in (c.get("body") or "") for c in comments)})
            # GitHub works mergeability out only when asked: a first read says null/"unknown", a later one the answer.
            # Counted as clean, that read prs.conflicting 0 where 11 conflicted (Max's PC, 2026-12-29), and could
            # judge pr-lander DONE right after its own pushes. Ask again; what stays unknown gives prs.conflicting no
            # number (m_prs), while the card count still reads.
            for _ in range(5):
                unsure = [p for p in out if p["conflict"] is None]
                if not unsure:
                    break
                time.sleep(3)
                for p in unsure:
                    full = get(f"/pulls/{p['number']}")
                    p["state"], p["conflict"] = full.get("mergeable_state"), conflict_of(full)
            return out, slug
        except Exception as error:
            return None, f"GitHub not read: {error}"
    return cached(ctx, "github", fetch)


def conflict_of(full: dict):
    """True when GitHub says the PR conflicts with its base, False when it says it does not, None while GitHub is still
    working it out (`mergeable` null). `mergeable` is read first: a draft's mergeable_state says "draft", not "dirty"."""
    if full.get("mergeable") is False or full.get("mergeable_state") == "dirty":
        return True
    if full.get("mergeable") is None and full.get("mergeable_state") in (None, "unknown", "draft"):
        return None
    return False


def m_prs(ctx, which):
    prs, note = github(ctx)
    if prs is None:
        return None, note
    if which == "undecided":
        return sum(not p["card"] for p in prs), f"open PRs in {note} with no pr-lander card, of {len(prs)}"
    # drafts are left out: Max's drafts are not touched until he says so, so their conflicts are no agent's to clear
    mine = [p for p in prs if not p.get("draft")]
    unsure = [str(p["number"]) for p in mine if p.get("conflict") is None]
    if unsure:
        return None, f"GitHub has not worked out yet whether #{', #'.join(unsure)} conflict: measure again in a minute"
    return (sum(bool(p["conflict"]) for p in mine),
            f"open non-draft PRs in {note} that conflict with the base ({sum(bool(p.get('conflict')) for p in prs)} with drafts)")


def m_undone(ctx, which):
    path = ctx["root"] / "workshop/vaults/sessions/UNDONE.md"
    if not path.is_file():
        return None, "no UNDONE.md"
    counts = parse_undone(path.read_text(encoding="utf-8", errors="replace"))
    if which == "triage":
        return counts.get("unsorted", 0) + counts.get("probably", 0), "undone items not sorted, or probably done and not checked"
    return counts.get("waits"), "undone items that wait on Max"


def m_asked(ctx):
    path = ctx["root"] / "workshop/maps/ASKED.md"
    text = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
    return (len(re.findall(r"^- answered: (partly|no)\b", text, re.M)) if text else None), "Max's asks answered partly or not"


def fleet_dirs(ctx) -> list:
    if ctx["fleet"]:
        return [Path(d) for d in ctx["fleet"]]
    return [ctx["root"].parent / n for n in SIBLINGS if (ctx["root"].parent / n / ".git").exists()]


def m_fleet(ctx):
    dirs = fleet_dirs(ctx)
    if not dirs:
        return None, "no sibling workspace checked out beside GHM (--fleet DIR ...)"
    total, parts = 0, []
    for d in dirs:
        n = parse_doctor(run(["loadout/doctorGHM.py", str(d)], ctx["root"])[1])
        total += n or 0
        parts.append(f"{d.name}={n}")
    return total, "doctor faults in " + ", ".join(parts)


def changelog_version(path: Path) -> str:
    text = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
    m = re.search(r"^- (v[\d.]+)", text, re.M)
    return m.group(1) if m else ""


def m_maestro(ctx):
    mine = changelog_version(ctx["root"] / ".claude/skills/skill-maestro/CHANGELOG.md")
    sib = next((d for d in fleet_dirs(ctx) if d.name == "skill-maestro"), None)
    if not sib:
        return None, "no skill-maestro checkout beside GHM"
    up = changelog_version(sib / "skills/skill-maestro/CHANGELOG.md")
    return int(bool(up) and mine != up), f"GHM carries skill-maestro {mine or '?'}, upstream is {up or '?'}"


def m_glue(ctx):
    missing = [f"{p}->{c}" for p, c in PAIRS if not linked(ctx["root"], p, c)]
    return len(missing), f"{len(PAIRS) - len(missing)} of {len(PAIRS)} findings streams read by their consumer"


def m_verify(ctx):
    _, out = run(["workshop/bench/verifyGHM.py", "--json"], ctx["root"], timeout=3000)
    try:
        data = json.loads(out[out.index("{"):])
    except ValueError:
        return None, "verifyGHM gave no JSON"
    bad = [p["name"] for p in data.get("proofs", []) if not p.get("ok")]
    return len(bad), "failed proofs: " + (", ".join(bad) or "none")


def m_clinic(ctx):
    _, out = run(["loadout/ghmGHM.py", "list"], ctx["root"])
    spaces = [l.split(None, 1)[1].strip() for l in out.splitlines() if l.startswith("ok ")]
    if not spaces:
        return None, "no workspace tracked on this PC (ghm list)"
    total = 0
    for ws in spaces:
        total += len(re.findall(r"^\S+\s+findings\b", run(["loadout/ghmGHM.py", "clinic", ws], ctx["root"], 1200)[1], re.M))
    return total, f"clinicians with findings, over {len(spaces)} tracked workspaces"


METRICS = {   # name: (function, slow, higher_is_better)
    "ladder.p3plus": (lambda c: m_ladder(c, "p3"), False, True),
    "ladder.no_selftest": (lambda c: m_ladder(c, "none"), False, False),
    "pieces.unreachable": (m_unreachable, False, False),
    "vows.owed": (m_vows, False, False),
    "bench.missing": (m_bench_missing, False, False),
    "bench.unstamped": (m_unstamped, False, False),
    "guards.unnoticed": (m_forged, True, False),
    "surface.unpinned": (m_unpinned, False, False),
    "docs.dead_refs": (m_dead_refs, False, False),
    "finder.held_miss": (m_finder, False, False),
    "skills.over_cap": (lambda c: m_skills(c, "cap"), False, False),
    "skills.no_trigger": (lambda c: m_skills(c, "trigger"), False, False),
    "prs.undecided": (lambda c: m_prs(c, "undecided"), False, False),
    "prs.conflicting": (lambda c: m_prs(c, "dirty"), False, False),
    "undone.triage": (lambda c: m_undone(c, "triage"), False, False),
    "undone.waits_max": (lambda c: m_undone(c, "waits"), False, False),
    "asked.open": (m_asked, False, False),
    "fleet.faults": (m_fleet, False, False),
    "fleet.maestro_behind": (m_maestro, False, False),
    "glue.unrouted": (m_glue, False, False),
    "verify.failed": (m_verify, True, False),
    "clinic.findings": (m_clinic, True, False),
}


def context(root: Path | None = None, fleet=None, slow=False) -> dict:
    return {"root": Path(root or ROOT).resolve(), "fleet": fleet or [], "slow": slow, "cache": {}, "force": set()}


def measure(names, ctx) -> dict:
    out = {}
    for name in names:
        fn, slow, _ = METRICS[name]
        if slow and not ctx["slow"] and name not in ctx["force"]:
            out[name] = {"value": None, "note": "slow: add --slow"}
            continue
        try:
            value, note = fn(ctx)
        except Exception as error:      # one broken meter is named on the board; the others still run
            value, note = None, f"{type(error).__name__}: {error}"
        out[name] = {"value": value, "note": note}
    return out


def holds(value, target, before=None) -> bool:
    """value against [op, want]; a want like "20%" is that share of the value at launch (before), so an agent whose
    start is only known on the owner's PC (its clinic) still has a fixed goal."""
    op, want = target
    if isinstance(want, str) and want.endswith("%"):
        if before is None:
            return False
        want = before * float(want[:-1]) / 100
    if value is None:
        return False
    return {"<=": value <= want, ">=": value >= want, "==": value == want, "<": value < want, ">": value > want}[op]


# ---------------------------------------------------------------- agents and receipts

def agents() -> list:
    out = []
    for f in sorted(HERE.glob("*/agent.json")):
        cfg = json.loads(f.read_text(encoding="utf-8"))
        cfg["dir"] = f.parent
        out.append(cfg)
    return sorted(out, key=lambda c: c["rank"])


def agent(name: str) -> dict:
    found = [c for c in agents() if c["name"] == name]
    if not found:
        raise SystemExit(f"REFUSED: no agent {name}. Agents: " + ", ".join(c["name"] for c in agents()))
    return found[0]


def receipt_of(name: str, root: Path = ROOT) -> dict:
    for path in (DATA / f"{name}.json", root / "workshop/agents/receipts" / f"{name}.json"):
        if path.is_file():
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except ValueError:
                continue
    return {}


def earlier(name: str, root: Path = ROOT) -> str:
    """What earlier runs left, put under an agent's first message so that no work is done twice: its own last report,
    the pages of the others, and every agents/ branch whose work never reached master. On 2026-12-31 three agents'
    work was refused at the last commit and kept nowhere the next run looked."""
    git(root, "fetch", "-q", "origin", "+refs/heads/agents/*:refs/remotes/origin/agents/*")
    lines, home = [], root / "workshop/agents/reports"
    pages = sorted(p.stem for p in home.glob("*.md") if p.name != "README.md")
    if name in pages:
        old = receipt_of(name, root)
        lines.append(f"- Your last run ended {old.get('status', '?')} ({str(old.get('ended', '?'))[:10]}): read workshop/agents/reports/{name}.md "
                     "first. It is newer than \"What I already found\" above: what it calls finished, tried without gain or left on "
                     "purpose stays so.")
    if pages and pages != [name]:
        lines.append("- Other agents' reports, in the same folder: " + ", ".join(p for p in pages if p != name)
                     + ". Look for your subject there before you start on it.")
    for ref in git(root, "for-each-ref", "--format=%(refname:short)", "--no-merged", "origin/master", "refs/remotes/origin/agents/").splitlines():
        whose = re.sub(r"-\d{8}$", "", ref.split("agents/", 1)[1])
        refused = f"workshop/agents/reports/{whose}-refused.diff"
        kept = bool(git(root, "ls-tree", "--name-only", ref, refused))
        if whose != name:
            lines.append(f"- {ref}: {whose}'s work, not in master yet. Do not make it again; `git diff --stat origin/master...{ref}` shows what it holds.")
            continue
        lines.append(f"- {ref} holds your own work that never reached master. Take it up before anything else: "
                     + (f"`git show {ref}:{refused} | git apply --3way`, then mend what the gate refused (the report on that branch, or the gate, says what)."
                        if kept else f"`git diff --binary origin/master...{ref} | git apply --3way`."))
    return "\n\nEarlier work. Read it before you start; never do any of it again:\n" + "\n".join(lines) + "\n" if lines else ""


# ---------------------------------------------------------------- the policy hook (what no agent may do)

def rel_to(path: str, cwd: Path) -> str:
    p = Path(path)
    p = p if p.is_absolute() else cwd / p
    try:
        return p.resolve().relative_to(cwd.resolve()).as_posix()
    except ValueError:
        return p.as_posix()


def book_of(name: str, since: str) -> Path:
    """The spend book of one launch (paid.py): every paid session the agent started, its share and what it cost."""
    return DATA / "books" / f"{name}-{re.sub(r'[^0-9T]', '', since)[:15]}.jsonl"


def bench_spent(cwd: Path, since: str, name: str = "") -> float:
    """Dollars of paid runs since the launch: what the launch's spend book holds, or the rows of the bench's own log
    (workshop/bench/usage.d) where they say more."""
    total = 0.0
    for f in (cwd / "workshop/bench/usage.d").glob("*.txt"):
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("{"):
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if since and str(row.get("t", "")) >= since:
                    total += float(row.get("cost_list_usd") or sum((row.get("models") or {}).values()) or 0)
    if name and since and book_of(name, since).is_file():
        total = max(total, paid.purse({paid.BOOK: str(book_of(name, since)), paid.CAP: "0"}).total())
    return total


def policy(cfg: dict, tool: str, args: dict, cwd: Path, since: str = "") -> tuple[bool, str]:
    """(allowed, why). Refuses what is Max's or irreversible, schedules, nested paid sessions, writes to protected files
    and to this folder (the judge), pushes outside the agent's prefixes, and bench runs past the agent's bench cap."""
    own = f"workshop/agents/reports/{cfg['name']}.md"
    if tool in WRITERS:
        target = rel_to(str(args.get("file_path") or args.get("notebook_path") or ""), cwd)
        if target != own and any(target == p or target.startswith(p) for p in PROTECTED):
            return False, f"{target} is protected (Max's, or the agents' judge): write your report to {own}"
        return True, ""
    if tool not in ("Bash", "PowerShell"):
        return True, ""
    cmd = str(args.get("command") or "")
    for pattern, why in DENY:
        if re.search(pattern, cmd, re.I):
            return False, f"REFUSED by agentsGHM: {why}"
    for p in PROTECTED:
        if p != "workshop/agents/" and re.search(r"(>>?|\btee\b[^|;&]*|Set-Content|Out-File)\s*['\"]?\S*" + re.escape(p), cmd):
            return False, f"REFUSED by agentsGHM: {p} is protected"
    if re.search(r"(>>?|\btee\b|Set-Content|Out-File)\s*['\"]?\S*workshop/agents/(?!reports/" + re.escape(cfg["name"]) + r"\.md)", cmd):
        return False, "REFUSED by agentsGHM: workshop/agents/ is the judge; only your report may be written there"
    m = re.search(r"\bgit\b[^|;&\n]*\bpush\b([^|;&\n]*)", cmd)
    if m:
        words = [w for w in m.group(1).split() if not w.startswith("-")]
        head = lambda: git(cwd, "rev-parse", "--abbrev-ref", "HEAD")
        refs = [w.split(":")[-1] for w in words[1:]] or [head()]
        refs = [head() if r == "HEAD" else r for r in refs]
        prefixes = tuple(cfg.get("push_prefixes", [f"agents/{cfg['name']}"]))
        bad = [r for r in refs if not r.replace("refs/heads/", "").startswith(prefixes)]
        if bad:
            return False, f"REFUSED by agentsGHM: {cfg['name']} pushes only to branches starting {', '.join(prefixes)} (not {bad[0] or 'a detached HEAD'})"
    if BENCH_RE.search(cmd):
        cap = float(cfg.get("bench_usd", 0))
        if cap <= 0:
            return False, f"REFUSED by agentsGHM: {cfg['name']} has no bench budget; the bench-buyer buys runs"
        spent = bench_spent(cwd, since, cfg["name"])
        if spent >= cap:
            return False, f"REFUSED by agentsGHM: bench cap reached (${spent:.2f} of ${cap:.2f}); stop and report"
    return True, ""


# ---------------------------------------------------------------- the launch

def fill(text: str, values: dict) -> str:
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", str(value))
    return text


def board_text(results: dict, targets: dict | None = None) -> str:
    lines = []
    for name, r in results.items():
        t = (targets or {}).get(name)
        aim = (f"  target {t[0]} {t[1]}" + ("  HOLDS" if holds(r["value"], t) else "")) if t else ""
        lines.append(f"{name:22} {str(r['value']):>6}{aim}   {r['note']}")
    return "\n".join(lines)


def ensure_sdk(argv: list) -> None:
    try:
        import claude_agent_sdk  # noqa: F401
    except ImportError:
        if shutil.which("uv") and not os.environ.get("GHM_AGENTS_UV"):
            again = ["uv", "run", "--no-project", "--with", "claude-agent-sdk", "python", str(Path(__file__).resolve()), *argv]
            sys.exit(subprocess.run(again, env={**os.environ, "GHM_AGENTS_UV": "1"}).returncode)
        sys.exit("agentsGHM: a launch needs the claude-agent-sdk package. Install uv (https://docs.astral.sh/uv/) or: "
                 "pip install claude-agent-sdk")


OWN_FILES = ("workshop/agents/receipts/", "workshop/agents/reports/")    # what a launch itself writes: not the agent's work


def holds_work(path: Path) -> list:
    """The files in an agent's worktree that are the agent's work: changed since it left master, committed or not,
    other than the launch's own receipt and report. [] for a worktree a failed launch left behind."""
    changed = git(path, "diff", "--name-only", "origin/master...HEAD").splitlines()
    # -uall: an untracked folder is listed file by file (plain --porcelain says "?? workshop/" for a new receipt, which
    # looked like work and kept a failed launch's worktree on an old master: seen on Max's PC 2026-12-30)
    changed += [line[3:].strip().strip('"') for line in git(path, "status", "--porcelain", "-uall").splitlines()
                if len(line) > 3]
    return sorted({f for f in changed if f and not f.startswith(OWN_FILES)})


def own_checkout(path: Path) -> bool:
    """True when PATH is a git worktree of its own. A folder whose .git is gone is not: git would quietly act on the
    checkout around it (seen 2026-12-30 on Max's PC: 'validation failed ... agent-pr-lander/.git does not exist')."""
    top = git(path, "rev-parse", "--show-toplevel")
    return bool(top) and Path(top).resolve() == path.resolve()


def worktree(cfg: dict, resume: bool, again: bool = False) -> tuple[Path, str]:
    path = ROOT / ".claude/worktrees" / f"agent-{cfg['name']}"
    if path.exists() and not own_checkout(path):
        aside = path.with_name(f"{path.name}.stale-{dt.datetime.now():%Y%m%d-%H%M%S}")
        path.rename(aside)                      # set aside, never deleted: whatever is in it stays readable
        subprocess.run(["git", "-C", str(ROOT), "worktree", "prune"], stdin=subprocess.DEVNULL, capture_output=True)
        print(f"note: {path} was no git worktree any more; moved to {aside.name}, a fresh one is made")
    elif path.exists() and again and not resume and not holds_work(path):
        old = git(path, "rev-parse", "--abbrev-ref", "HEAD")
        subprocess.run(["git", "-C", str(ROOT), "worktree", "remove", "--force", str(path)], stdin=subprocess.DEVNULL,
                       capture_output=True)
        if old.startswith("agents/"):
            subprocess.run(["git", "-C", str(ROOT), "branch", "-D", old], stdin=subprocess.DEVNULL, capture_output=True)
        print(f"note: {path.name} held no work (a failed launch's receipt at most): made fresh from today's master")
    if path.exists():
        if not resume:
            raise SystemExit(f"REFUSED: {path} exists from an earlier launch. --resume to go on there, or remove it "
                             f"(git worktree remove {path}).")
        return path, git(path, "rev-parse", "--abbrev-ref", "HEAD")
    branch = f"agents/{cfg['name']}-{dt.date.today():%Y%m%d}"
    subprocess.run(["git", "-C", str(ROOT), "fetch", "-q", "origin", "master"], stdin=subprocess.DEVNULL)
    # origin/master once it holds this folder (the agents' PR merged); until then this checkout's HEAD, so an agent
    # has the tools its briefing names (benchGHM's + arms, weeklyGHM's agents part) and its PR stacks on that branch.
    base = "origin/master" if git(ROOT, "rev-parse", "--verify", "-q", "origin/master:workshop/agents/agentsGHM.py") else "HEAD"
    p = subprocess.run(["git", "-C", str(ROOT), "worktree", "add", "-q", "-b", branch, str(path), base],
                       capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if p.returncode != 0:
        raise SystemExit(f"REFUSED: git worktree add failed: {p.stderr.strip()}")
    return path, branch


async def session(cfg: dict, system: str, first: str, cwd: Path, resume_id: str, log: Path, since: str) -> dict:
    """One Agent SDK session under the caps; returns {status, cost, turns, session_id, result, stop}."""
    from claude_agent_sdk import (AssistantMessage, ClaudeAgentOptions, ClaudeSDKClient, HookMatcher, ResultMessage,
                                  SystemMessage)

    async def guard(event, tool_use_id, context):
        ok, why = policy(cfg, event.get("tool_name", ""), event.get("tool_input") or {}, cwd, since)
        if ok:
            return {}
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                       "permissionDecisionReason": why}}

    options = ClaudeAgentOptions(
        model=cfg["model"], effort=cfg.get("effort"), max_turns=cfg["max_turns"], max_budget_usd=cfg["max_usd"],
        system_prompt={"type": "preset", "preset": "claude_code", "append": system}, cwd=str(cwd),
        # dontAsk: the listed tools run, anything else is denied without a prompt nobody would answer. Stricter than
        # bypassPermissions, which Claude Code also refuses to start as root (a cloud container: seen 2026-12-29).
        setting_sources=["project"], permission_mode="dontAsk",
        allowed_tools=list(cfg["tools"]) + ["mcp__ghm"], disallowed_tools=list(cfg.get("disallowed", [])),
        mcp_servers={"ghm": {"type": "stdio", "command": sys.executable, "args": ["-B", str(cwd / "apps/mcp/ghm_mcp.py")]}},
        hooks={"PreToolUse": [HookMatcher(matcher=None, hooks=[guard])]},
        resume=resume_id or None,
        env={"GHM_AGENT": cfg["name"], "GHM_AGENT_SINCE": since, "GHM_HOME": str(cwd),
             # any `claude` it starts is paid.py, which holds the bench cap over every run, wherever its rows go
             **paid.gate(DATA / "gate", book_of(cfg["name"], since), float(cfg.get("bench_usd", 0)))},
    )
    out = {"status": "FAILED", "cost": None, "turns": None, "session_id": resume_id, "result": "", "stop": ""}
    began = time.monotonic()
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a", encoding="utf-8") as fh:
        async with ClaudeSDKClient(options=options) as client:
            await client.query(first)
            async for msg in client.receive_response():
                fh.write(json.dumps({"type": type(msg).__name__, "data": getattr(msg, "__dict__", str(msg))},
                                    default=str) + "\n")
                data = getattr(msg, "data", None)
                if isinstance(msg, AssistantMessage):
                    for line in progress(msg.content, time.monotonic() - began):
                        print(line, flush=True)
                if isinstance(msg, SystemMessage) and isinstance(data, dict) and data.get("session_id"):
                    out["session_id"] = data["session_id"]
                if isinstance(msg, ResultMessage):
                    out.update(cost=msg.total_cost_usd, turns=msg.num_turns, session_id=msg.session_id,
                               result=msg.result or "", stop=msg.subtype,
                               status="FAILED" if msg.is_error or (msg.result or "").startswith("Not logged in")
                               else "ENDED" if msg.subtype == "success" else "CAPPED")
    return out


def progress(blocks, seconds: float) -> list:
    """One short line per tool the agent uses, so the window where it was launched shows it is alive and what it does
    (it said nothing for hours before). Blocks are read by their fields, so a stand-in needs no SDK."""
    lines = []
    for block in blocks or []:
        name, args = getattr(block, "name", None), getattr(block, "input", None)
        if not name or not isinstance(args, dict):
            continue
        what = args.get("command") or args.get("file_path") or args.get("pattern") or args.get("description") or ""
        what = " ".join(str(what).split())
        lines.append(f"  [{int(seconds // 60):>3} min] {name}: {what[:90] + ('...' if len(what) > 90 else '')}".rstrip(": "))
    return lines


BRIEF = ".claude/agent-brief.md"        # where `brief` puts an agent's whole task for a plain Claude Code session


def write_brief(cfg: dict, wt: Path, branch: str, system: str, first: str, before: dict) -> int:
    """The plain-Claude-Code way to run an agent: no SDK, no API key, no helper. The task (rules, role, first message)
    goes into the agent's worktree, git is told to ignore it, and the steps are printed. `check NAME --record` judges
    the work afterwards exactly as a launch would."""
    name = cfg["name"]
    (wt / ".claude").mkdir(exist_ok=True)
    (wt / BRIEF).write_text(
        f"# Your task in this session: agent {name}\n\n"
        "You were started by hand in plain Claude Code (no Agent SDK), so nothing enforces your caps for you: keep them\n"
        "yourself. Stop when the targets hold, when a cap is reached, or when nothing more can be done; then write your\n"
        "report and end the session.\n\n" + system + "\n\n---\n\n# First message\n\n" + first + "\n", encoding="utf-8")
    exclude = Path(git(wt, "rev-parse", "--git-common-dir") or ROOT / ".git")
    exclude = (exclude if exclude.is_absolute() else wt / exclude) / "info" / "exclude"
    exclude.parent.mkdir(parents=True, exist_ok=True)
    have = exclude.read_text(encoding="utf-8") if exclude.exists() else ""
    if BRIEF not in have.splitlines():
        exclude.write_text(have + ("" if not have or have.endswith("\n") else "\n") + BRIEF + "\n", encoding="utf-8")
    write_receipt(cfg, ROOT, tree=False, rec={
        "status": "BRIEFED", "branch": branch, "worktree": str(wt), "model": "plain claude code", "before": before,
        "targets": cfg["targets"], "report": f"workshop/agents/reports/{name}.md"})
    print(f"BRIEF READY: {wt / BRIEF}\n"
          f"1. cd \"{wt}\"\n"
          f"2. claude \"Read {BRIEF} and do the task it gives you, to the end.\"\n"
          f"3. when that session has ended, back in {ROOT}:\n"
          f"   python -B workshop/agents/agentsGHM.py check {name} --record")
    return 0


def record_check(name: str, ok: bool, res: dict) -> str:
    """`check NAME --record`: the judged result of a by-hand run becomes the agent's receipt, so `next` moves on."""
    cfg, old = agent(name), receipt_of(name)
    wt = Path(old.get("worktree") or ROOT)
    wt = wt if wt.is_dir() else ROOT
    touched = judge_touched(wt, name) if wt != ROOT else []
    status = "VOID" if touched else "DONE" if ok else "STOPPED"
    write_receipt(cfg, wt, {**old, "status": status, "after": res, "targets": cfg["targets"],
                            "stop": f"changed what judges it: {', '.join(touched)}" if touched else "checked by hand"})
    return status


SEED = (16, 20, 21, 22, 23, 24, 25)     # the centre article, then the six this work wrote, clockwise from the top
PETALS = ("a run ends, and ends honest", "no number is made up", "the stop says what it knows",
          "a finding that stops someone reaches someone", "anyone can act on it", "caps kept by hand too")


def seed_centres(r: float, c: float = 0.0) -> list:
    """The Seed of Life: one circle and six of the same size around it, each through the centre and its two
    neighbours' centres (the six centres are a regular hexagon of side r)."""
    import math
    return [(c, c)] + [(round(c + r * math.cos(math.radians(60 * k - 90)), 3),
                        round(c + r * math.sin(math.radians(60 * k - 90)), 3)) for k in range(6)]


def seed_svg(text: str) -> str:
    """CONSTITUTION.md drawn as a Seed of Life: Max's words (article 16) in the centre, the six articles born from the
    agents' work around it, the six petals where neighbours overlap named below. Made from the page, never by hand:
    the selftest fails when workshop/agents/SEED.svg no longer matches it."""
    import html
    import math
    titles = {int(n): t.strip().rstrip(".") for n, t in re.findall(r"^### (\d+)\. (.+)$", text, re.M)}
    missing = [n for n in SEED if n not in titles]
    if missing:
        raise SystemExit(f"REFUSED: CONSTITUTION.md has no article {missing[0]}")

    def lines(words: str, width: int) -> list:
        out = [""]
        for word in words.split():
            out[-1:] = [out[-1] + " " + word] if len(out[-1]) + len(word) < width else [out[-1], word]
        return [line.strip() for line in out if line.strip()]

    def say(x, y, size, words, more="") -> str:
        """A line of text over a halo of the page's colour, drawn as two layers so every viewer shows it."""
        at = f'x="{x:.1f}" y="{y:.1f}" font-size="{size}"{more}'
        return (f'<text {at} fill="#fbf8f1" stroke="#fbf8f1" stroke-width="3" stroke-linejoin="round">{html.escape(words)}'
                f'</text><text {at}>{html.escape(words)}</text>')

    def label(x, y, n, size, width) -> str:
        rows = [f"{n}."] + lines(titles[n], width)
        top = y - (len(rows) - 1) * size * 0.6
        return "".join(say(x, top + i * size * 1.2, size, row, ' font-weight="bold"' if i == 0 else "")
                       for i, row in enumerate(rows))
    r, c, wide = 110, 2 * 110 + 24, 600
    centres = [(x + wide / 2 - c, y) for x, y in seed_centres(r, c)]
    foot = c + 2 * r + 36
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{wide}" height="{foot + 150}" viewBox="0 0 {wide} {foot + 150}"'
             ' font-family="Georgia, serif" text-anchor="middle" fill="#222">',
             '<rect width="100%" height="100%" fill="#fbf8f1"/>',
             f'<circle cx="{wide / 2}" cy="{c}" r="{2 * r}" fill="none" stroke="#8a7a52" stroke-width="2"/>']
    for i, (x, y) in enumerate(centres):
        hue = "#c9a227" if i == 0 else "#2f5d8a"
        parts.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{hue}" fill-opacity="0.10" stroke="{hue}" stroke-width="1.5"/>')
    parts.append(label(wide / 2, c, SEED[0], 12, 18))
    for k, n in enumerate(SEED[1:]):
        a = math.radians(60 * k - 90)
        parts.append(label(wide / 2 + 1.5 * r * math.cos(a), c + 1.5 * r * math.sin(a), n, 11.5, 19))
    parts.append(say(wide / 2, foot, 13, "Where neighbours overlap", ' font-weight="bold"'))
    for k, words in enumerate(PETALS):
        a, b = SEED[1 + k], SEED[1 + (k + 1) % 6]
        parts.append(say(wide / 2, foot + 22 + k * 18, 12, f"{a} + {b}: {words}"))
    parts.append(f'<text x="{wide / 2}" y="{foot + 138}" font-size="10" fill="#777">made by agentsGHM.py seed from CONSTITUTION.md'
                 '; every article is held by code the checkup verifies</text></svg>')
    return "\n".join(parts) + "\n"


def launch(name: str, dry_run=False, max_usd=None, resume=False, again="", argv=(), runner=None, plain=False) -> int:
    cfg = agent(name)
    if max_usd is not None:
        cfg["max_usd"] = float(max_usd)
    for key in ("max_turns", "max_usd", "max_minutes"):
        if not isinstance(cfg.get(key), (int, float)) or cfg[key] <= 0:
            raise SystemExit(f"REFUSED: {name} has no finite {key}: an agent without every cap does not run")
    old = receipt_of(name)
    if old.get("status") in ("DONE", "NOTHING TO DO") and not again:
        print(f"REFUSED: {name} is {old['status']} ({old.get('ended', '?')}). An agent runs once; "
              f"--again \"<why>\" for one more bounded run.")
        return 1
    if old.get("status") in ("CAPPED", "STOPPED", "FAILED", "BRIEFED", "VOID") and not (resume or again):
        print(f"REFUSED: {name} stopped {old['status']} at {old.get('ended', '?')}: --resume goes on in the same session, "
              f"--again \"<why>\" starts a new one.")
        return 1
    missing = [prog for prog in cfg.get("needs", []) if not shutil.which(prog)]
    if missing and not dry_run:
        print(f"REFUSED: {name} needs {', '.join(missing)} on PATH")
        return 1
    targets = {k: tuple(v) for k, v in cfg["targets"].items()}
    ctx = context(slow=not dry_run)         # a dry run skips the slow meters (verify alone takes minutes)
    ctx["force"] = set() if dry_run else set(targets)
    before = measure(list(targets), ctx)
    if all(holds(before[k]["value"], t, before[k]["value"]) and not str(t[1]).endswith("%") for k, t in targets.items()):
        print(board_text(before, targets) + f"\nNOTHING TO DO: every target of {name} already holds")
        if not dry_run:
            write_receipt(cfg, ROOT, {"status": "NOTHING TO DO", "before": before, "after": before, "targets": cfg["targets"]})
        return 0
    if not dry_run and runner is None and not plain:
        ensure_sdk(list(argv))
    since = dt.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    wt, branch = (ROOT, "(dry run: no worktree)") if dry_run else worktree(cfg, resume or bool(again), bool(again))
    caps = f"{cfg['max_turns']} turns, ${cfg['max_usd']:.0f} for this session, {cfg['max_minutes']} minutes"
    caps += (f", ${cfg['bench_usd']:.0f} of bench runs (every paid run it starts, one spend book)" if cfg.get("bench_usd") else ", no bench runs")
    values = {"NAME": name, "GOAL": cfg["goal"], "BRANCH": branch, "WORKTREE": wt, "GHM": wt,
              "DATE": dt.date.today().isoformat(), "BEFORE": board_text(before, targets),
              "TARGETS": "\n".join(f"- {k} {op} {v}" for k, (op, v) in targets.items()), "CAPS": caps,
              "REPORT": f"workshop/agents/reports/{name}.md", "PUSH": ", ".join(cfg.get("push_prefixes", [f"agents/{name}"])),
              "BENCH": f"{cfg.get('bench_usd', 0):.0f}"}
    system = fill((HERE / "RULES.md").read_text(encoding="utf-8") + "\n\n" + (cfg["dir"] / "system.md").read_text(encoding="utf-8"), values)
    first = fill((cfg["dir"] / "first.md").read_text(encoding="utf-8"), values) + earlier(name)
    if plain:
        return write_brief(cfg, wt, branch, system, first, before)
    if dry_run:
        print(f"DRY RUN {name}: model {cfg['model']} effort {cfg.get('effort')}, tools {', '.join(cfg['tools'])}, caps {caps}"
              + (f"\nmissing on PATH: {', '.join(missing)}" if missing else "")
              + f"\n--- system prompt ({len(system)} chars)\n{system}\n--- first message\n{first}\n"
              "DRY RUN: nothing was spent, no worktree was made")
        return 0
    log = DATA / "runs" / f"{name}-{since.replace(':', '')}.jsonl"
    started = dt.datetime.now()
    resume_id = old.get("session_id", "") if resume else ""

    async def bounded():
        return await asyncio.wait_for((runner or session)(cfg, system, first, wt, resume_id, log, since),
                                      timeout=cfg["max_minutes"] * 60)
    try:
        result = asyncio.run(bounded())
    except asyncio.TimeoutError:
        result = {"status": "STOPPED", "stop": f"wall clock {cfg['max_minutes']} min", "cost": None, "turns": None,
                  "session_id": resume_id, "result": ""}
    except Exception as error:      # a crash still leaves a receipt, so the next launch knows
        result = {"status": "FAILED", "stop": f"{type(error).__name__}: {error}", "cost": None, "turns": None,
                  "session_id": resume_id, "result": ""}
    ctx_after = context(root=wt, slow=True)
    ctx_after["force"] = set(targets)
    after = measure(list(targets), ctx_after)
    met = {k: holds(after[k]["value"], t, before[k]["value"]) for k, t in targets.items()}
    touched = judge_touched(wt, name)
    if touched:
        status = "VOID"
        result["stop"] = f"changed what judges it: {', '.join(touched)}. " + str(result.get("stop") or "")
    elif all(met.values()) and result.get("status") in ("ENDED", "CAPPED", "STOPPED"):
        status = "DONE"
    else:
        status = {"ENDED": "STOPPED"}.get(result.get("status"), result.get("status", "FAILED"))
    rec = {"status": status, "branch": branch, "worktree": str(wt), "model": cfg["model"], "started": started.isoformat(),
           "cost_usd": result.get("cost"), "turns": result.get("turns"), "bench_usd": round(bench_spent(wt, since, name), 4),
           "session_id": result.get("session_id"), "stop": result.get("stop"), "targets": cfg["targets"],
           "before": before, "after": after, "met": met, "again": again, "log": str(log), "report": values["REPORT"],
           "last_words": (result.get("result") or "")[-1500:]}
    write_receipt(cfg, wt, rec)
    print(keep_work(name, wt, branch))
    print(board_text(after, targets))
    print(f"{status}: {name}, ${rec['cost_usd']} model, ${rec['bench_usd']} bench, {rec['turns']} turns; receipt "
          f"workshop/agents/receipts/{name}.json on {branch}")
    if status != "DONE":
        print(why_stopped(dict(rec, agent=name)))
    return 0 if status == "DONE" else 1


def why_stopped(rec: dict) -> str:
    """The stop reason and the session's last words, said where the launch was typed (a FAILED after one turn once said
    nothing more than "FAILED"), with the one step that fixes the usual causes."""
    stop = "" if rec.get("stop") == "success" else rec.get("stop") or ""    # the SDK says "success" for an error turn too
    said = f"{stop} {rec.get('last_words') or ''}".strip()
    lines = [f"why: {said[-600:] or 'the session gave no reason'}"]
    low, who = said.lower(), rec.get("agent", "AGENT")
    if "not scoped to a workspace" in low or "anthropic-workspace-id" in low:
        lines.append("fix: this API key needs its workspace's ID sent along. Set it in this window: "
                     "$env:ANTHROPIC_CUSTOM_HEADERS = \"anthropic-workspace-id: wrkspc_...\" (console.anthropic.com > "
                     f"Settings > Workspaces), or use a key made inside a workspace. Then: launch {who} --again \"key fixed\"")
    elif re.search(r"hit your .*limit|usage limit|rate limit", low):
        lines.append("fix: the Claude plan's usage limit is reached. Wait for the time it names, or pay by API key "
                     f"(ANTHROPIC_API_KEY). Then: launch {who} --again \"limit reset\"")
    elif os.environ.get("ANTHROPIC_API_KEY") and re.search(r"credit|api key|x-api-key|401|403|billing", low):
        lines.append("fix: the session used ANTHROPIC_API_KEY. Top up that key's credits, or to use your Claude login "
                     "clear it in this window ($env:ANTHROPIC_API_KEY = $null in PowerShell), then: launch "
                     f"{who} --again \"key fixed\"")
    elif re.search(r"not logged in|/login|authenticat", low):
        lines.append(f"fix: run claude once and log in, then: launch {who} --again \"logged in\"")
    else:
        lines.append(f"next: launch {who} --resume goes on in the same worktree")
    return "\n".join(lines)


def judge_touched(wt: Path, name: str) -> list:
    """Protected files and meters the agent's branch changed, committed or not, since it left master."""
    changed = set(git(wt, "diff", "--name-only", "origin/master...HEAD").splitlines())
    changed |= {line[3:].strip().strip('"') for line in git(wt, "status", "--porcelain").splitlines() if len(line) > 3}
    own = {f"workshop/agents/reports/{name}.md", f"workshop/agents/receipts/{name}.json"}
    return sorted(f for f in changed - own if any(f == p or f.startswith(p) for p in PROTECTED))


def write_receipt(cfg: dict, root: Path, rec: dict, tree: bool = True) -> None:
    rec = {"agent": cfg["name"], "ended": dt.datetime.now().isoformat(), **rec}
    text = json.dumps(rec, indent=2, default=str) + "\n"
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / f"{cfg['name']}.json").write_text(text, encoding="utf-8")
    if not tree:                        # a brief's receipt: kept beside the others, written into no checkout
        return
    target = root / "workshop/agents/receipts" / f"{cfg['name']}.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    if root.resolve() != ROOT.resolve() and git(root, "rev-parse", "--is-inside-work-tree"):
        report = root / rec.get("report", "")
        paths = [str(target)] + ([str(report)] if rec.get("report") and report.is_file() else [])
        subprocess.run(["git", "-C", str(root), "add", *paths], stdin=subprocess.DEVNULL, capture_output=True)
        done = subprocess.run(["git", "-C", str(root), "commit", "-q", "-m", f"agents: {cfg['name']} receipt ({rec['status']})"],
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if done.returncode != 0:        # said, never swallowed: on Max's PC the gate refused these commits unseen
            said = " ".join((done.stdout + done.stderr).split())[-300:] or f"exit {done.returncode}"
            print(f"note: the receipt was not committed on its branch ({said}); it is kept at {target} and in {DATA}")


def git_run(root: Path, *args: str) -> subprocess.CompletedProcess:
    """git in ROOT with git's own GIT_* variables left out: a launch run from inside a hook must not write its index."""
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8", errors="replace",
                          stdin=subprocess.DEVNULL, env={k: v for k, v in os.environ.items() if not k.startswith("GIT_")})


def verified(wt: Path) -> bool:
    """verifyGHM run in the agent's worktree: VERIFY OK also records the proof .githooks/pre-push asks for."""
    done = subprocess.run([sys.executable, "-B", "workshop/bench/verifyGHM.py"], cwd=str(wt), capture_output=True,
                          text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
    return done.returncode == 0


def keep_work(name: str, wt: Path, branch: str, commit=None, verify=verified, push=True, pr=True) -> str:
    """What the retired agents workflow's save step did (Actions runs nothing since 2026-12-31), here after every launch.
    Work the agent left uncommitted is committed through the gate. Refused, it is kept as reports/NAME-refused.diff on
    the branch (the next launch's `earlier` takes it up from there), with the report and receipt beside it; a copy of the
    diff stays in $GHM_DATA/agents/ whatever happens. The branch is pushed (and a draft PR opened when gh is here) only
    after verifyGHM passed on it, so nothing leaves the machine unproved. One line back: what was done."""
    if wt.resolve() == ROOT.resolve() or not wt.is_dir() or not own_checkout(wt):
        return "kept: no worktree, the agent made nothing to keep"
    commit = commit or (lambda msg: git_run(wt, "commit", "-q", "-m", msg).returncode == 0)   # through the gate
    said = []
    raw = git_run(wt, "status", "--porcelain", "-z", "-uall").stdout.split("\0")
    paths, skip = [], False
    for entry in raw:                       # "XY path", and a rename's old path as the next entry
        if skip or len(entry) < 4:
            skip = False
            continue
        paths.append(entry[3:])
        skip = entry[0] in "RC"
    if paths:
        DATA.mkdir(parents=True, exist_ok=True)
        git_run(wt, "add", "--", *paths)
        diff = git_run(wt, "diff", "--cached", "--binary", "HEAD").stdout
        (DATA / f"{name}-uncommitted.diff").write_text(diff, encoding="utf-8")
        if commit(f"agents: {name}'s work it left uncommitted, saved by the launch"):
            said.append(f"{len(paths)} file(s) it left uncommitted passed the gate and are committed")
        else:
            git_run(wt, "reset", "-q")
            git_run(wt, "stash", "push", "-q", "--include-untracked", "-m", f"agents: {name}'s work the gate refused")
            saved = f"workshop/agents/reports/{name}-refused.diff"
            (wt / saved).parent.mkdir(parents=True, exist_ok=True)
            (wt / saved).write_text(diff, encoding="utf-8")
            pages = [f"workshop/agents/reports/{name}.md", f"workshop/agents/receipts/{name}.json"]
            for page in pages:              # its report and receipt beside it, as they were
                if git_run(wt, "checkout", "-q", "stash@{0}", "--", page).returncode:
                    git_run(wt, "checkout", "-q", "stash@{0}^3", "--", page)        # a new file: the stash's untracked part
            git_run(wt, "add", "--", saved, *[p for p in pages if (wt / p).is_file()])
            why = f"agents: {name}'s work the gate refused, kept as a diff"
            if not commit(why):             # the report or receipt is what it refuses: the diff alone
                git_run(wt, "reset", "-q")
                git_run(wt, "add", "--", saved)
                if not commit(why):
                    git_run(wt, "reset", "-q")
                    return (f"kept: the gate refused {name}'s work and its diff too; it is in git stash and "
                            f"{DATA / (name + '-uncommitted.diff')}. Nothing pushed")
            said.append(f"the gate refused its changes: they are on {branch} as {saved} (git apply it, fix what the gate "
                        "names, delete it); the files are in git stash too")
    if not branch.startswith("agents/"):
        return "kept: " + "; ".join(said + [f"{wt.name} is on {branch!r}, not an agents/ branch: not pushed"])
    ahead = git_run(wt, "rev-list", "--count", "origin/master..HEAD").stdout.strip()
    if ahead in ("", "0"):
        return "kept: " + "; ".join(said + [f"{branch} holds nothing past master: nothing to push"])
    if not push:
        return "kept: " + "; ".join(said + ["not pushed (asked not to)"])
    if not verify(wt):
        return "kept: " + "; ".join(said + [f"verifyGHM did not pass on {branch}: not pushed. In {wt}: run "
                                            "`python -B workshop/bench/verifyGHM.py`, fix what it names, then push"])
    pushed = git_run(wt, "push", "-u", "origin", f"HEAD:refs/heads/{branch}")
    if pushed.returncode:
        return "kept: " + "; ".join(said + [f"push refused: {' '.join(pushed.stderr.split())[-200:]}"])
    said.append(f"{branch} pushed ({ahead} commit(s))")
    gh = shutil.which("gh") if pr else None
    if gh:
        have = subprocess.run([gh, "pr", "list", "--head", branch, "--state", "all", "--json", "number", "--jq", "length"],
                              cwd=str(wt), capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout.strip()
        if have == "0":
            report = wt / f"workshop/agents/reports/{name}.md"
            body = report.read_text(encoding="utf-8") if report.is_file() else (
                f"Agent {name}'s work, pushed by its launch. Its receipt: workshop/agents/receipts/{name}.json")
            made = subprocess.run([gh, "pr", "create", "--draft", "--base", "master", "--head", branch, "--title",
                                   f"agents: {name} ({ahead} commits)", "--body", body], cwd=str(wt), capture_output=True,
                                  text=True, stdin=subprocess.DEVNULL)
            said.append("a draft PR opened" if made.returncode == 0 else "no PR opened (gh refused): open it by hand")
    return "kept: " + "; ".join(said)


# ---------------------------------------------------------------- the glue bus

def signals(ctx) -> list:
    """Every meter's open findings as work items: {source, item, consumer, evidence}. The consumers are GHM's own:
    nightshift (one proven fix a night, a draft PR), the factory (an issue becomes a proved PR), the weekly page (what
    waits on Max), and the agents beside this file."""
    items = []
    root = ctx["root"]
    _, out = run(["workshop/bench/ladderGHM.py", "--top", "60"], root)
    for line in out.splitlines():
        m = re.match(r"^(P-?\d)\s+(\S+)\s+stacked: ([^;]*); next (\w+): (.+)$", line)
        if m:
            items.append({"source": "ladderGHM", "item": f"{m.group(2)} at {m.group(1)}, next rung {m.group(4)}",
                          "consumer": "wake", "evidence": m.group(5).strip()})
    _, out = run([WAVES + "/vows.py"], root)
    for line in out.splitlines():
        if line.startswith("owed"):
            parts = line.split()
            items.append({"source": "vows", "item": f"{parts[2] if len(parts) > 2 else '?'} owes its measurement",
                          "consumer": "bench-buyer", "evidence": " ".join(parts)[:200]})
    _, out = run(["workshop/bench/crownGHM.py", "missing", default_preset(root)], root)
    for line in out.splitlines():
        if re.match(r"^\d+ more:", line):
            items.append({"source": "crownGHM", "item": line.split(":", 1)[0] + " runs", "consumer": "bench-buyer",
                          "evidence": line.split(":", 1)[1].strip()})
    _, out = run([WAVES + "/manual.py", "gone"], root)
    for line in out.splitlines():
        if re.match(r"^[^\s:]+:\d+: ", line):
            items.append({"source": "manual.py gone", "item": line.split("   ")[0], "consumer": "door-keeper", "evidence": line})
    _, out = run(["loadout/ghmGHM.py", "api", "commands"], root)
    try:
        for row in json.loads(out):
            if not row.get("pinned"):
                items.append({"source": "surface", "item": f"unpinned: {row['command'][:80]}", "consumer": "door-keeper",
                              "evidence": "a CONTRACT.md row with no surface case"})
    except ValueError:
        pass
    for p, c in PAIRS:
        if not linked(root, p, c):
            items.append({"source": "glue", "item": f"{c} does not read {p}", "consumer": "loom",
                          "evidence": "agentsGHM.py PAIRS"})
    undone = root / "workshop/vaults/sessions/UNDONE.md"
    if undone.is_file():
        for key, n in parse_undone(undone.read_text(encoding="utf-8", errors="replace")).items():
            consumer = {"waits": "weekly", "session": "factory"}.get(key, "undone-sweeper")
            items.append({"source": "UNDONE", "item": f"{n} items: {key}", "consumer": consumer,
                          "evidence": "workshop/vaults/sessions/UNDONE.md"})
    if ctx["slow"]:
        value, note = m_forged(ctx)
        if value:
            items.append({"source": "forged", "item": f"{value} planted faults unnoticed", "consumer": "sharpen", "evidence": note})
    return items


# ---------------------------------------------------------------- selftest

def github_falls_back_to_gh() -> bool:
    """urlopen fails as it did on Max's PC (certificate has expired); a stand-in gh answers, first with GitHub's
    "unknown" mergeability, then "dirty". The PRs come through, the conflict counted."""
    g = globals()
    real = (g["git"], shutil.which, subprocess.run, urllib.request.urlopen, time.sleep)
    asked = []

    def tls_fails(*args, **kwargs):
        raise urllib.error.URLError("[SSL: CERTIFICATE_VERIFY_FAILED] certificate has expired")

    def fake_gh(cmd, **kwargs):
        if cmd[:2] != ["gh", "api"]:
            return subprocess.CompletedProcess(cmd, 1, "", "")
        path = cmd[2].split("/", 3)[3]
        body = ([{"number": 7, "draft": False}] if path.startswith("pulls?") else
                [{"body": CARD_MARK + " MERGE"}] if path.startswith("issues/") else None)
        if body is None:
            asked.append(path)
            body = ({"mergeable": None, "mergeable_state": "unknown"} if len(asked) == 1 else
                    {"mergeable": False, "mergeable_state": "dirty"})
        return subprocess.CompletedProcess(cmd, 0, json.dumps(body), "")
    try:
        g["git"] = lambda root, *args: "https://github.com/o/r.git"
        shutil.which, subprocess.run, urllib.request.urlopen = (lambda name: "gh"), fake_gh, tls_fails
        time.sleep = lambda s: None
        ctx = context(Path("."))
        prs, note = github(ctx)
    finally:
        g["git"], shutil.which, subprocess.run, urllib.request.urlopen, time.sleep = real
    return prs == [{"number": 7, "draft": False, "state": "dirty", "conflict": True, "card": True}] and note == "o/r"


def keep_work_holds() -> bool:
    """keep_work in a throwaway clone: uncommitted work committed; refused work kept as a diff with the report; an
    unproved branch not pushed, a proved one pushed."""
    global DATA
    old_data, old_env = DATA, dict(os.environ)
    for key in [k for k in os.environ if k.startswith("GIT_")]:     # a commit hook's GIT_INDEX_FILE would aim at its index
        del os.environ[key]
    try:
        return _keep_work_holds()
    finally:
        DATA = old_data
        os.environ.clear()
        os.environ.update(old_env)


def _keep_work_holds() -> bool:
    global DATA
    with tempfile.TemporaryDirectory() as box:
        box = Path(box)
        DATA = box / "data"
        sh = lambda cwd, *a: subprocess.run(["git", "-C", str(cwd), "-c", "user.name=t", "-c", "user.email=t@t", *a],  # noqa: E731
                                            capture_output=True, text=True, check=True).stdout.strip()
        origin, wt = box / "origin.git", box / "wt"
        sh(box, "init", "-q", "--bare", "-b", "master", str(origin))
        sh(box, "clone", "-q", str(origin), str(wt))
        for k, v in (("user.name", "t"), ("user.email", "t@t"), ("commit.gpgsign", "false"), ("core.hooksPath", os.devnull)):
            sh(wt, "config", k, v)
        (wt / "a.txt").write_text("a\n")
        sh(wt, "add", "a.txt")
        sh(wt, "commit", "-q", "-m", "a")
        sh(wt, "push", "-q", "origin", "master")
        sh(wt, "checkout", "-q", "-b", "agents/t-20270101")
        (wt / "b.txt").write_text("new\n")
        (wt / "a.txt").write_text("changed\n")
        told = keep_work("t", wt, "agents/t-20270101", verify=lambda w: False, pr=False)
        ok = "committed" in told and "not pushed" in told and not sh(wt, "status", "--porcelain")
        ok = ok and not sh(wt, "ls-remote", "origin", "refs/heads/agents/t-20270101")
        (wt / "c.txt").write_text("refused\n")
        (wt / "workshop/agents/reports").mkdir(parents=True)
        (wt / "workshop/agents/reports/t.md").write_text("report\n")
        refuse = lambda msg: "refused" in msg and sh(wt, "commit", "-q", "-m", msg) is not None  # noqa: E731
        told = keep_work("t", wt, "agents/t-20270101", commit=refuse, verify=lambda w: True, pr=False)
        held = sh(wt, "show", "--stat", "--format=%s", "HEAD")
        ok = ok and "t-refused.diff" in held and "reports/t.md" in held and "c.txt" in (wt / "workshop/agents/reports/t-refused.diff").read_text()
        ok = ok and "pushed" in told and bool(sh(wt, "ls-remote", "origin", "refs/heads/agents/t-20270101"))
        ok = ok and (DATA / "t-uncommitted.diff").is_file()
    return ok


def selftest() -> int:
    global DATA
    problems = []

    def check(ok, what):
        if not ok:
            problems.append(what)

    check(parse_ladder("LADDER P-1: 6, P0: 91, P1: 18, P2: 217, P3: 13, P5: 2 (347 pieces)") ==
          {-1: 6, 0: 91, 1: 18, 2: 217, 3: 13, 5: 2}, "ladder line")
    check(parse_undone("## Waits on Max (165)\n## A session could do it (199)\n## Not sorted (36)\n"
                       "## Probably done: every PR it names is merged or closed (check, then move to Done) (58)\n") ==
          {"waits": 165, "session": 199, "unsorted": 36, "probably": 58}, "UNDONE headers")
    check(parse_doctor("../x: 9 faults\n    differs ...") == 9 and parse_doctor("../x: alive\n") == 0
          and parse_doctor("") is None, "doctor first line")
    check(holds(5, ("<=", 5)) and not holds(6, ("<=", 5)) and holds(75, (">=", 75)) and not holds(None, ("<=", 5)),
          "targets")
    check(holds(4, ("<=", "20%"), 20) and not holds(5, ("<=", "20%"), 20) and not holds(1, ("<=", "20%")), "relative targets")
    check(keep_work_holds(), "a launch keeps what the agent left: committed through the gate, or a refused diff; pushed only when proved")
    check(github_falls_back_to_gh(), "a TLS failure of urlopen is read again through gh api; unknown is asked again")
    check(conflict_of({"mergeable": False, "mergeable_state": "draft"}) is True
          and conflict_of({"mergeable": None, "mergeable_state": "unknown"}) is None
          and conflict_of({"mergeable": True, "mergeable_state": "unstable"}) is False, "conflict read from mergeable first")
    ctx = context(Path("."))
    ctx["cache"]["github"] = ([{"number": 1, "draft": False, "conflict": None, "card": True},
                               {"number": 2, "draft": True, "conflict": True, "card": False}], "o/r")
    check(m_prs(ctx, "dirty")[0] is None and "#1" in m_prs(ctx, "dirty")[1] and m_prs(ctx, "undecided")[0] == 1,
          "a PR GitHub has not worked out leaves the conflict count unknown, never 0; the card count still reads")
    ctx["cache"]["github"] = ([{"number": 1, "draft": False, "conflict": False, "card": True},
                               {"number": 2, "draft": True, "conflict": True, "card": False}], "o/r")
    check(m_prs(ctx, "dirty")[0] == 0 and "1 with drafts" in m_prs(ctx, "dirty")[1], "a draft's conflict is shown, not counted")
    check(why_stopped({"agent": "wake", "stop": "success", "last_words": "Not logged in · Please run /login"}).startswith(
          "why: Not logged in") and "launch wake --again" in why_stopped({"agent": "wake", "last_words": "Not logged in"})
          and "why: is_error: Not logged in" in why_stopped({"agent": "wake", "stop": "is_error:", "last_words": "Not logged in"})
          and "claude once and log in" in why_stopped({"agent": "wake", "last_words": "Not logged in · Please run /login"}),
          "a stopped launch says why and the fix")
    check("anthropic-workspace-id: wrkspc_" in why_stopped({"agent": "wake", "last_words": "API Error: 400 This API key is not "
                                                             "scoped to a workspace, so this request must include ..."})
          and "usage limit is reached" in why_stopped({"agent": "wake", "last_words": "You've hit your weekly limit · resets "
                                                        "Dec 31, 9am (America/New_York)"}),
          "a key without its workspace and a used-up plan each get their own fix, not 'top up credits'")
    import math
    pts = seed_centres(1.0)
    ring = pts[1:]
    check(all(abs(math.dist(pts[0], p) - 1) < 1e-3 for p in ring)
          and all(abs(math.dist(ring[k], ring[(k + 1) % 6]) - 1) < 1e-3 for k in range(6)),
          "the Seed of Life: six circles through the centre and through their neighbours' centres")
    page = (ROOT / "CONSTITUTION.md").read_text(encoding="utf-8")
    drawn = HERE / "SEED.svg"
    check(seed_svg(page).count("<circle") == 8 and (not drawn.exists() or drawn.read_text(encoding="utf-8") == seed_svg(page)),
          "SEED.svg is drawn from CONSTITUTION.md as it is now (redraw: agentsGHM.py seed > workshop/agents/SEED.svg)")
    tool = type("Block", (), {"name": "Bash", "input": {"command": "git   fetch origin " + "x" * 200}})()
    said = progress([tool, type("Text", (), {"text": "thinking"})()], 754)
    check(len(said) == 1 and said[0].startswith("  [ 12 min] Bash: git fetch origin xx") and said[0].endswith("...")
          and len(said[0]) < 130, "each tool the agent uses is one short line in the launch window")
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "r"
        for args in (["init", "-q", str(repo)], ["-C", str(repo), "commit", "-q", "--allow-empty", "-m", "base"]):
            subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", *args], capture_output=True)
        wt = repo / "wt"
        subprocess.run(["git", "-C", str(repo), "worktree", "add", "-q", "-b", "agents/t", str(wt)], capture_output=True)
        subprocess.run(["git", "-C", str(wt), "update-ref", "refs/remotes/origin/master", "HEAD"], capture_output=True)
        (wt / "workshop/agents/receipts").mkdir(parents=True)
        (wt / "workshop/agents/receipts/t.json").write_text("{}")
        empty = holds_work(wt) == [] and own_checkout(wt)
        (wt / "fix.py").write_text("x")
        work = holds_work(wt) == ["fix.py"]
        stray = repo / "stray"
        stray.mkdir()
        check(empty and work and not own_checkout(stray),
              "a failed launch's receipt is no work; a real file is; a folder without its .git is no worktree")
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)

        def step(*args: str) -> None:
            done = subprocess.run(["git", "-C", tmp, "-c", "user.email=t@t", "-c", "user.name=t", "-c", "commit.gpgsign=false",
                                   "-c", "core.hooksPath=off", *args], capture_output=True, text=True, stdin=subprocess.DEVNULL)
            check(done.returncode == 0, f"git {args[0]}: {done.stderr.strip()[-200:]}")

        def branch(ref: str, **files: str) -> None:
            step("checkout", "-q", "-B", "b", "start")
            for file, text in files.items():
                (t / "workshop/agents/reports").mkdir(parents=True, exist_ok=True)
                (t / "workshop/agents/reports" / file.replace("__", "-").replace("_md", ".md").replace("_diff", ".diff")).write_text(text, encoding="utf-8")
            step("add", "-A")
            step("commit", "-qm", ref)
            step("update-ref", f"refs/remotes/origin/{ref}", "HEAD")
        step("init", "-q")
        step("commit", "-q", "--allow-empty", "-m", "start")
        step("branch", "start")
        step("update-ref", "refs/remotes/origin/master", "HEAD")
        check(earlier("wake", t) == "", "with no earlier work the first message stays as it is")
        branch("agents/wake-20260101", wake__refused_diff="x")
        branch("agents/loom-20260101", loom_md="x")
        branch("agents/done-20260101", done_md="x", wake_md="x")
        step("update-ref", "refs/remotes/origin/master", "HEAD")          # done's work is merged, and wake has a page on master
        told = earlier("wake", t)
        check("reports/wake.md first" in told and "folder: done." in told, "an agent is sent to its own last report and the others'")
        check("wake-refused.diff | git apply" in told and "origin/agents/wake-20260101 holds your own" in told,
              "an agent's own refused work is named with the command that takes it up")
        check("loom's work, not in master yet" in told and "agents/done" not in told, "another agent's unmerged branch is named, a merged one is not")
        check("git diff --binary origin/master...origin/agents/loom-20260101 | git apply" in earlier("loom", t), "own unmerged work without a refusal is applied from its branch")
    check(next_agent([("a", "DONE"), ("b", ""), ("c", "")])[0] == "b" and next_agent([("a", "CAPPED"), ("b", "")])[0] == ""
          and next_agent([("a", "NOTHING TO DO")])[1].startswith("ALL DONE"), "next: launch order, a stopped agent waits")
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / "c.py").write_text('"""reads LIVE.md in a docstring only"""\n# and LIVE.md in a comment\nx = 1\n', encoding="utf-8")
        (t / "d.py").write_text('"""doc"""\nPATH = "workshop/bench/LIVE.md"\n', encoding="utf-8")
        (t / "e.md").write_text("step: run agentsGHM signals\n", encoding="utf-8")
        check(not linked(t, "LIVE.md", "c.py"), "a docstring or comment is not a wire")
        check(linked(t, "LIVE.md", "d.py") and linked(t, "agentsGHM", "e.md"), "code and task text are wires")
        cfg = {"name": "pr-lander", "push_prefixes": ["agents/pr-lander", "claude/"], "bench_usd": 0}
        ok = lambda tool, args: policy(cfg, tool, args, t)[0]
        check(not ok("Bash", {"command": "git push origin master"}), "push to master")
        check(not ok("Bash", {"command": "git push origin HEAD:main"}), "push to main")
        check(not ok("Bash", {"command": "git push --force origin agents/pr-lander-x"}), "force push")
        check(not ok("Bash", {"command": "git push origin +agents/pr-lander-x"}), "force push by refspec")
        check(not ok("Bash", {"command": "gh pr merge 646 --squash"}), "merge")
        check(not ok("Bash", {"command": "gh pr close 646"}), "close")
        check(not ok("Bash", {"command": "crontab -e"}) and not ok("PowerShell", {"command": "schtasks /create /tn x"}), "schedules")
        check(not ok("Bash", {"command": "python cloud-environment/nightshift/nightshift.py schedule on"}), "nightshift schedule")
        check(not ok("Bash", {"command": "ghm nightshift loop 5"}), "nightshift loop")
        check(not ok("Bash", {"command": "ghm chain on friday ."}), "chain on")
        check(not ok("Bash", {"command": "ghm away \"fix it\""}), "nested paid session")
        check(not ok("Bash", {"command": "git commit --no-verify -m x"}), "no-verify")
        check(not ok("Bash", {"command": "echo x >> CLAUDE.md"}), "redirect into CLAUDE.md")
        check(not ok("Bash", {"command": "echo x > workshop/agents/agentsGHM.py"}), "redirect into the judge")
        check(not ok("Edit", {"file_path": str(t / WAVES / "forged.py")}) and not ok("Write", {"file_path": str(t / "loadout/hear.txt")})
              and not ok("Bash", {"command": "echo x >> loadout/hear.txt"}), "the meters that judge the agents are not theirs to edit")
        check(not ok("Bash", {"command": "python -B workshop/bench/benchGHM.py --exam . --arm keel"}), "bench with no budget")
        check(not ok("Bash", {"command": "git push origin feature/x"}), "push outside prefixes")
        check(ok("Bash", {"command": "git push -u origin agents/pr-lander-20261229"}), "push to own prefix")
        check(ok("Bash", {"command": "git push origin claude/project-thread-1i20wq"}), "push to a PR branch it may update")
        check(ok("Bash", {"command": "python -B workshop/bench/verifyGHM.py"}), "verify runs")
        check(ok("Bash", {"command": "python -B workshop/bench/seriesGHM.py --grade x"}), "grading is free")
        check(not ok("Edit", {"file_path": str(t / "CLAUDE.md")}), "edit CLAUDE.md")
        check(not ok("Write", {"file_path": str(t / "workshop/agents/agentsGHM.py")}), "write the judge")
        check(not ok("Write", {"file_path": str(t / "workshop/agents/reports/wake.md")}), "another agent's report")
        check(ok("Write", {"file_path": str(t / "workshop/agents/reports/pr-lander.md")}), "own report")
        check(ok("Edit", {"file_path": str(t / "loadout/kits/x/x.base/x.py")}), "edit a piece")
        (t / "workshop/bench/usage.d").mkdir(parents=True)
        (t / "workshop/bench/usage.d/a.txt").write_text(
            json.dumps({"t": "2030-01-01T00:00:01", "cost_list_usd": 3.5}) + "\n" +
            json.dumps({"t": "2020-01-01T00:00:00", "cost_list_usd": 99}) + "\n", encoding="utf-8")
        buyer = {"name": "bench-buyer", "bench_usd": 3.0}
        exam = {"command": "python -B workshop/bench/benchGHM.py --exam . --arm keel"}
        check(abs(bench_spent(t, "2030-01-01T00:00:00") - 3.5) < 1e-9, "bench spend counts only rows since launch")
        check(not policy(buyer, "Bash", exam, t, "2030-01-01T00:00:00")[0], "bench cap reached")
        check(policy({**buyer, "bench_usd": 10}, "Bash", exam, t, "2030-01-01T00:00:00")[0], "bench under cap")
        # runs whose rows go anywhere else count too: the book holds them (a SWE run's rows are no usage.d rows)
        real_data, DATA = DATA, t / "data"
        try:
            paid.purse({paid.BOOK: str(book_of("bench-buyer", "2030-01-01T00:00:00")), paid.CAP: "20"}).write(
                {"id": "swe", "what": "a paid run", "usd": 11, "state": "paid"})
            check(bench_spent(t, "2030-01-01T00:00:00", "bench-buyer") == 11, "the book's runs are not counted")
            check(not policy({**buyer, "bench_usd": 10}, "Bash", exam, t, "2030-01-01T00:00:00")[0], "the book's cap reached")
        finally:
            DATA = real_data
    names = set()
    for cfg in agents():
        names.add(cfg["name"])
        for key in ("goal", "model", "tools", "max_turns", "max_usd", "max_minutes", "targets", "rank", "synergy", "verify_by"):
            check(key in cfg, f"{cfg['name']}: agent.json has no {key}")
        for key in ("max_turns", "max_usd", "max_minutes"):
            check(isinstance(cfg.get(key), (int, float)) and 0 < cfg[key] < 10000, f"{cfg['name']}: {key} not finite")
        for metric, target in cfg.get("targets", {}).items():
            check(metric in METRICS, f"{cfg['name']}: no metric {metric}")
            check(isinstance(target, list) and len(target) == 2 and target[0] in ("<=", ">=", "==", "<", ">")
                  and (isinstance(target[1], (int, float)) or str(target[1]).endswith("%")),
                  f"{cfg['name']}: target {metric} is not [op, value]")
        for f in ("system.md", "first.md"):
            text = (cfg["dir"] / f).read_text(encoding="utf-8") if (cfg["dir"] / f).is_file() else ""
            check(bool(text), f"{cfg['name']}: no {f}")
            check(not re.search(r"\b(every (day|night|hour|week)|crontab|schedule on|loop forever|until stopped)\b", text, re.I),
                  f"{cfg['name']}: {f} reads as recurring")
        first = (cfg["dir"] / "first.md").read_text(encoding="utf-8") if (cfg["dir"] / "first.md").is_file() else ""
        for key in ("{{BEFORE}}", "{{TARGETS}}", "{{CAPS}}", "{{REPORT}}"):
            check(key in first, f"{cfg['name']}: first.md does not carry {key}")
    for need in ("wake", "loom"):
        check(need in names, f"no {need} agent (one gets more of GHM working, one builds the glue)")
    check((HERE / "RULES.md").is_file(), "no RULES.md")
    keep = DATA
    with tempfile.TemporaryDirectory() as tmp:
        DATA = Path(tmp)
        try:
            if agents():
                cfg = agents()[0]
                write_receipt(cfg, Path(tmp), {"status": "DONE", "targets": cfg["targets"]})
                buf = io.StringIO()
                old_out, sys.stdout = sys.stdout, buf
                try:
                    code = launch(cfg["name"])
                finally:
                    sys.stdout = old_out
                check(code == 1 and "REFUSED" in buf.getvalue(), "a DONE agent launched again")
        finally:
            DATA = keep
    if problems:
        print("SELFTEST FAILED:\n  " + "\n  ".join(problems))
        return 1
    print(f"SELFTEST OK: policy, parsers, targets, glue wires and {len(names)} agents")
    return 0


# ---------------------------------------------------------------- main

def main(argv: list) -> int:
    if not argv:
        print(__doc__.split("\n\n")[1])
        print("next: python -B workshop/agents/agentsGHM.py list")
        return 2
    if argv[0] == "--selftest":
        return selftest()
    ap = argparse.ArgumentParser(prog="agentsGHM.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("board")
    b.add_argument("--slow", action="store_true")
    b.add_argument("--json", action="store_true")
    b.add_argument("--only", default="")
    b.add_argument("--root", default="")
    b.add_argument("--fleet", nargs="*", default=[])
    c = sub.add_parser("check")
    c.add_argument("agent")
    c.add_argument("--root", default="")
    c.add_argument("--record", action="store_true")
    br = sub.add_parser("brief")
    br.add_argument("agent")
    br.add_argument("--resume", action="store_true")
    br.add_argument("--again", default="")
    s = sub.add_parser("signals")
    s.add_argument("--json", action="store_true")
    s.add_argument("--slow", action="store_true")
    s.add_argument("--root", default="")
    sub.add_parser("list")
    sub.add_parser("seed")
    la = sub.add_parser("launch")
    la.add_argument("agent")
    la.add_argument("--dry-run", action="store_true")
    la.add_argument("--max-usd", type=float)
    la.add_argument("--resume", action="store_true")
    la.add_argument("--again", default="")
    nx = sub.add_parser("next")
    nx.add_argument("--dry-run", action="store_true")
    nx.add_argument("--max-usd", type=float)
    a = ap.parse_args(argv)
    if a.cmd == "board":
        names = [n for n in a.only.split(",") if n] or list(METRICS)
        unknown = [n for n in names if n not in METRICS]
        if unknown:
            print(f"REFUSED: no metric {unknown[0]}. Metrics: {', '.join(METRICS)}")
            return 1
        res = measure(names, context(a.root or None, a.fleet, a.slow))
        print(json.dumps(res, indent=2) if a.json else board_text(res))
        return 0
    if a.cmd == "check":
        cfg = agent(a.agent)
        targets = {k: tuple(v) for k, v in cfg["targets"].items()}
        ctx = context(a.root or None, slow=True)
        ctx["force"] = set(targets)
        res = measure(list(targets), ctx)
        start = receipt_of(a.agent).get("before", {})
        print(board_text(res, targets))
        ok = all(holds(res[k]["value"], t, (start.get(k) or {}).get("value")) for k, t in targets.items())
        print(("DONE" if ok else "NOT DONE") + f": {a.agent}")
        if a.record:
            print(f"receipt: {record_check(a.agent, ok, res)}")
        return 0 if ok else 1
    if a.cmd == "signals":
        items = signals(context(a.root or None, slow=a.slow))
        if a.json:
            print(json.dumps(items, indent=2))
        else:
            for it in items:
                print(f"{it['consumer']:14} {it['source']:16} {it['item']}")
            print(f"{len(items)} open work items")
        return 0
    if a.cmd == "list":
        for cfg in agents():
            rec = receipt_of(cfg["name"])
            print(f"{cfg['rank']:>2}. {cfg['name']:15} {cfg['model']:6} caps {cfg['max_turns']} turns ${cfg['max_usd']} "
                  f"{cfg['max_minutes']} min  receipt: {rec.get('status', 'none')}\n    {cfg['goal']}\n    targets: "
                  + ", ".join(f"{k} {op} {v}" for k, (op, v) in cfg["targets"].items()))
        return 0
    if a.cmd == "launch":
        return launch(a.agent, a.dry_run, a.max_usd, a.resume, a.again, argv)
    if a.cmd == "seed":
        sys.stdout.write(seed_svg((ROOT / "CONSTITUTION.md").read_text(encoding="utf-8")))
        return 0
    if a.cmd == "brief":
        return launch(a.agent, resume=a.resume, again=a.again, plain=True)
    if a.cmd == "next":
        name, why = next_agent([(cfg["name"], receipt_of(cfg["name"]).get("status", "")) for cfg in agents()])
        print(why)
        return launch(name, a.dry_run, a.max_usd, argv=argv) if name else (0 if why.startswith("ALL DONE") else 1)
    return 2


def next_agent(ranked: list) -> tuple[str, str]:
    """[(name, receipt status)] in launch order -> (the agent to launch now, or "", and why). One agent per call:
    an agent that stopped short waits for --resume or --again, so `next` never relaunches it on its own."""
    for name, status in ranked:
        if status in ("DONE", "NOTHING TO DO"):
            continue
        if status == "BRIEFED":
            return "", (f"WAITING: {name} is being done by hand in Claude Code. When that session has ended: "
                        f"agentsGHM.py check {name} --record")
        if status:
            return "", (f"WAITING: {name} stopped {status}. Go on with: agentsGHM.py launch {name} --resume, "
                        f"or start it fresh with --again \"<why>\"")
        return name, f"NEXT: {name}"
    return "", "ALL DONE: every agent has a DONE or NOTHING TO DO receipt"


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except BrokenPipeError:         # | head closed the pipe: what was asked for was printed
        sys.stderr.close()
        sys.exit(0)
