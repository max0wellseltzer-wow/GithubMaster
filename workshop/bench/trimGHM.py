"""The trim loop: measure what a session in a repo carries at start, try each trim, keep only the ones that are proven.

    python -B workshop/bench/trimGHM.py <repo>                  measure, try, report (costs tokens: one-turn sessions)
    python -B workshop/bench/trimGHM.py <repo> --apply          ... and write the kept trims to <repo>/.claude/settings.local.json
    python -B workshop/bench/trimGHM.py <repo> --plan           list the trims it would try and the ones the ledger skips; no session
    python -B workshop/bench/trimGHM.py --ledger                what every earlier trim measured (trims.txt); no session
    python -B workshop/bench/trimGHM.py --selftest              the loop on a fake meter; no session, no tokens

What it does, in order (the loop the owner and Claude ran by hand on 2026-11-30 for PR #141, made one command):
  1. BASE      the start, measured `--runs` times (benchGHM.start_session: input + cache written + cache read).
  2. FIND      trims from what the start loaded and no transcript on this PC ever called (benchGHM.calls_made, plus
               every `/name` typed into one), plus the description cap. Each trim is a settings delta, tried with `claude --settings`, so
               nothing in the repo changes while it is measured.
  3. TRY       each trim measured `--runs` times. KEEP when the median saving beats both `--min` tokens and the
               noise (the spread of the base runs plus the spread of its own). Anything else is DEAD.
  4. TOGETHER  the kept trims merged and measured once more, so the report states what they save together.
  5. LEDGER    one JSON row per trim to trims.txt. A trim already DEAD on this model, with the same set of names
               (its key ends in a hash of its settings), is not tried again (pass --retry to try it anyway): a knob
               proven dead costs nothing the second time, and a new set of names is a new trim. KNOWN lists the knobs
               found dead by hand before this tool existed; none of them is among FIND's trims, and --ledger prints them.
               Rows from before the hash (bare kind keys) no longer block anything: they named no set.

What it cannot do: it measures the start, not whether the work goes worse without the trim. A tool or skill nobody
called on this PC may still be needed one day; a trim hides, it never deletes, and the report says how to undo it.
A headless `claude -p` session does carry the skill listing (measured 2026-12-24 on haiku: one plugin skill with
a 150-character description, 26,826 -> 26,882 start tokens; its transcript holds the listing), so a skill trim's
saving shows in the tokens; its `skills` count drop is reported beside them.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import statistics
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEDGER = HERE / "trims.txt"         # one JSON row per trim tried, appended, never edited
KNOWN = {                           # found DEAD by hand before this tool (the 2026-11-30 session behind PR #141)
    "skillListingBudgetFraction": "no measurable effect at 0.03, 0.015 or 0.008",
    "skillListingMaxDescChars<250": "150 and 80 saved nothing beyond 250",
    "enabledPlugins:false on an account plugin": "an account-synced plugin stays on",
    "ENABLE_CLAUDEAI_MCP_SERVERS=false": "about -500 tokens only; not worth losing the connectors",
}
DESC_CHARS = 250                    # the value PR #141 measured best (13,237 -> 11,825 with the map cap)


def bench():
    """benchGHM, loaded by path (workshop/bench is not a package)."""
    spec = importlib.util.spec_from_file_location("bench_for_trim", HERE / "benchGHM.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def ledger_rows(path: Path = LEDGER) -> list[dict]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines() if path.is_file() else []:
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    return rows


def dead(path: Path, model: str) -> dict[str, str]:
    """trim key -> why it is skipped: DEAD in the ledger on this model (the newest row of a key decides)."""
    newest = {}
    for row in ledger_rows(path):
        if row.get("model") == model:
            newest[row.get("key")] = row
    return {key: f"DEAD on {row.get('t', '?')[:10]}: saved {row.get('saved', 0):+,}"
            for key, row in newest.items() if row.get("verdict") == "DEAD"}


def norm(name: str) -> str:
    return str(name).split(":")[-1].replace(" ", "_").replace(".", "_").lower()


def never_called(loaded: dict, made: dict, kind: str) -> list[str]:
    called = {norm(name) for name in made.get(kind, {})}
    return [n for n in loaded.get(kind, []) if not any(norm(n) == c or norm(n) in c for c in called)]


CORE_TOOLS = {"Bash", "Read", "Edit", "Write", "Grep", "Glob", "Skill", "Agent", "Task", "ToolSearch",   # never denied:
              "AskUserQuestion", "TodoWrite", "EnterPlanMode", "ExitPlanMode", "WebFetch", "WebSearch",     # a session
              "NotebookEdit", "KillShell", "BashOutput"}                                                     # may need any


def typed(paths: list[Path]) -> dict[str, int]:
    """How often each `/name` was typed in the transcripts (<command-name>/name</command-name> in a user turn): a skill
    the person starts by hand is called, though no Skill tool_use ever shows it."""
    import re
    seen: dict[str, int] = {}
    for path in paths:
        for name in re.findall(r"<command-name>/?([\w:.-]+)</command-name>",
                               path.read_text(encoding="utf-8", errors="replace")):
            seen[name] = seen.get(name, 0) + 1
    return seen


def keyed(kind: str, settings: dict) -> str:
    """A trim's ledger key: its kind and a hash of exactly what it sets, so a DEAD set never blocks a different one."""
    return f"{kind}#{hashlib.sha256(json.dumps(settings, sort_keys=True).encode()).hexdigest()[:8]}"


def find(loaded: dict, made: dict, settings: dict) -> list[dict]:
    """The trims worth trying: {key, what, settings}. Never a core tool, never a skill already overridden."""
    out = []
    shown = settings.get("skillOverrides") or {}
    skills = [s for s in never_called(loaded, made, "skills") if s not in shown]
    if skills:
        out.append({"key": keyed("skillOverrides:never-called", {s: 1 for s in skills}), "what": f"hide {len(skills)} skills no transcript called "
                    f"(still typeable as /name)", "settings": {"skillOverrides": {s: "user-invocable-only" for s in skills}}})
    if "skillListingMaxDescChars" not in settings:
        out.append({"key": f"skillListingMaxDescChars={DESC_CHARS}", "what": f"cut each skill's listed description to {DESC_CHARS} chars",
                    "settings": {"skillListingMaxDescChars": DESC_CHARS}})
    denied = set((settings.get("permissions") or {}).get("deny") or [])
    tools = [t for t in never_called(loaded, made, "tools") if t not in CORE_TOOLS and t not in denied and "__" not in t]
    if tools:
        out.append({"key": keyed("deny:never-called-tools", {t: 1 for t in tools}), "what": f"remove {len(tools)} tools no transcript called: {', '.join(tools)}",
                    "settings": {"permissions": {"deny": tools}}})
    servers = [s for s in never_called(loaded, made, "mcp_servers") if not s.startswith("claude.ai")]
    if servers:
        out.append({"key": keyed("disabledMcpjsonServers:never-called", {m: 1 for m in servers}), "what": f"switch off {len(servers)} project MCP servers no transcript called",
                    "settings": {"disabledMcpjsonServers": servers}})
    return out


def deep_merge(into: dict, more: dict) -> dict:
    """Deep merge: dicts merge, lists union (order kept), anything else is replaced."""
    out = dict(into)
    for key, value in more.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = deep_merge(out[key], value)
        elif isinstance(value, list) and isinstance(out.get(key), list):
            out[key] = out[key] + [v for v in value if v not in out[key]]
        else:
            out[key] = value
    return out


def sample(meter, settings: dict | None, runs: int) -> dict:
    """`runs` starts with `settings`: median tokens, spread, and the skills count."""
    got = [meter(["--settings", json.dumps(settings)] if settings else []) for _ in range(runs)]
    tokens = [g["start_tokens"] for g in got]
    return {"median": int(statistics.median(tokens)), "spread": max(tokens) - min(tokens),
            "skills": got[-1].get("skills", 0), "loaded": got[-1].get("loaded") or {}}


def loop(meter, made: dict, settings: dict, model: str, runs: int, least: int, ledger: Path | None,
         retry: bool = False, say=print) -> dict:
    """The whole loop. `meter(extra_args) -> start_session row`. Returns {base, rows, kept, together}."""
    base = sample(meter, None, runs)
    say(f"BASE      {base['median']:>7,} tokens (spread {base['spread']:,}, {runs} runs), {base['skills']} skills listed")
    skip = {} if retry else dead(ledger, model) if ledger else {}
    rows, kept = [], {}
    for trim in find(base["loaded"], made, settings):
        if trim["key"] in skip:
            say(f"SKIP      {trim['key']}: {skip[trim['key']]}")
            continue
        got = sample(meter, trim["settings"], runs)
        saved, noise = base["median"] - got["median"], base["spread"] + got["spread"]
        verdict = "KEEP" if saved >= max(least, noise) else "DEAD"
        say(f"{verdict:9} {trim['key']}: {saved:+,} tokens (noise {noise:,}), skills {base['skills']}->{got['skills']}. {trim['what']}")
        row = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "model": model, "key": trim["key"], "saved": saved,
               "noise": noise, "skills_hidden": base["skills"] - got["skills"], "verdict": verdict, "runs": runs}
        rows.append(row)
        if ledger is not None:
            with ledger.open("a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(row) + "\n")
        if verdict == "KEEP":
            kept = deep_merge(kept, trim["settings"])
    together = None
    if kept:
        got = sample(meter, kept, runs)
        together = base["median"] - got["median"]
        say(f"TOGETHER  {together:+,} tokens: {base['median']:,} -> {got['median']:,}")
    else:
        say("TOGETHER  nothing kept: the start is as lean as these trims can make it")
    return {"base": base["median"], "rows": rows, "kept": kept, "together": together}


def apply(repo: Path, kept: dict) -> Path:
    """Merge the kept trims into the repo's PC-only settings (settings.local.json, never the shared one)."""
    path = repo / ".claude" / "settings.local.json"
    have = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(deep_merge(have, kept), indent=2) + "\n", encoding="utf-8", newline="\n")
    return path


def trim_settings(repo: Path) -> dict:
    out = {}
    for path in (Path.home() / ".claude" / "settings.json", repo / ".claude" / "settings.json",
                 repo / ".claude" / "settings.local.json"):
        try:
            out = deep_merge(out, json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    return out


def selftest() -> int:
    import tempfile
    folder = Path(tempfile.mkdtemp())
    ledger = folder / "trims.txt"
    loaded = {"skills": ["slides", "caveman", "dataviz"], "tools": ["Bash", "CronCreate", "Read"], "mcp_servers": []}
    made = {"skills": {"caveman": 3}, "tools": {"Bash": 9, "Read": 4}}
    def meter(extra):          # 10,000 base; hiding skills saves 600; desc chars saves 40 (under --min); deny saves 300
        s = json.loads(extra[1]) if extra else {}
        hidden = [k for k in (s.get("skillOverrides") or {})]
        tokens = 10_000 - 300 * len(hidden) - (40 if "skillListingMaxDescChars" in s else 0) \
            - (300 if (s.get("permissions") or {}).get("deny") else 0)
        return {"start_tokens": tokens, "skills": 3 - len(hidden), "loaded": loaded}
    quiet = lambda *_: None  # noqa: E731
    got = loop(meter, made, {}, "haiku", 2, 100, ledger, say=quiet)
    keys = {r["key"].split("#")[0]: r["verdict"] for r in got["rows"]}
    ok = [keys.get("skillOverrides:never-called") == "KEEP", keys.get(f"skillListingMaxDescChars={DESC_CHARS}") == "DEAD",
          keys.get("deny:never-called-tools") == "KEEP", got["together"] == 900,
          set(got["kept"]["skillOverrides"]) == {"slides", "dataviz"}, got["kept"]["permissions"]["deny"] == ["CronCreate"]]
    again = loop(meter, made, {}, "haiku", 2, 100, ledger, say=quiet)          # the DEAD one is not tried twice
    ok.append(f"skillListingMaxDescChars={DESC_CHARS}" not in {r["key"] for r in again["rows"]})
    ok.append(len(ledger_rows(ledger)) == 5)
    other = loop(meter, made, {}, "sonnet", 2, 100, ledger, say=quiet)         # but is on another model
    ok.append(f"skillListingMaxDescChars={DESC_CHARS}" in {r["key"] for r in other["rows"]})
    path = apply(folder, got["kept"])
    path.write_text(json.dumps(deep_merge({"permissions": {"deny": ["WebFetch"]}}, json.loads(path.read_text()))), encoding="utf-8")
    again_path = apply(folder, got["kept"])                                    # applying twice adds nothing twice
    written = json.loads(again_path.read_text(encoding="utf-8"))
    ok.append(written["permissions"]["deny"] == ["WebFetch", "CronCreate"])
    ok.append(find(loaded, made, {"skillOverrides": {"slides": "off", "dataviz": "off"}, "skillListingMaxDescChars": 250,
                                  "permissions": {"deny": ["CronCreate"]}}) == [])
    # a different set of names is a new trim: a DEAD set does not block it (review 2026-12-26)
    first = find(loaded, made, {})[0]["key"]
    second = find({**loaded, "skills": ["slides", "caveman"]}, made, {})[0]["key"]
    ok.append(first.startswith("skillOverrides") and first != second)
    # a skill typed as /name is called; a tool a session may need is never denied
    log = folder / "t.jsonl"
    log.write_text('{"type":"user","message":{"content":"<command-name>/dataviz</command-name>"}}\n', encoding="utf-8")
    hidden = find(loaded, {**made, "skills": {**made["skills"], **typed([log])}}, {})[0]["settings"]["skillOverrides"]
    ok.append(set(hidden) == {"slides"})
    ok.append(not find({"tools": ["AskUserQuestion", "WebFetch", "TodoWrite"]}, {"tools": {}}, {"skillListingMaxDescChars": 1}))
    print("TRIM SELFTEST " + ("OK" if all(ok) else f"FAILED: checks {[i for i, v in enumerate(ok) if not v]}"))
    return 0 if all(ok) else 1


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("repo", nargs="?", help="the repo whose session start is trimmed")
    ap.add_argument("--model", default="haiku", help="the model the one-turn sessions run on (default haiku)")
    ap.add_argument("--runs", type=int, default=3, help="sessions per measurement (default 3)")
    ap.add_argument("--min", type=int, default=100, dest="least", help="the least saving, in tokens, that is kept (default 100)")
    ap.add_argument("--apply", action="store_true", help="write the kept trims to <repo>/.claude/settings.local.json")
    ap.add_argument("--plan", action="store_true", help="list the trims and the skips; one session, no trying")
    ap.add_argument("--retry", action="store_true", help="try trims the ledger has as DEAD too")
    ap.add_argument("--plan-stop", type=float, default=None, help="refuse once the plan window is at this share (as --exam; "
                    "default benchGHM.PLAN_STOP)")
    ap.add_argument("--ledger", action="store_true", help="print what earlier trims measured")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.ledger:
        for key, why in KNOWN.items():
            print(f"DEAD (by hand)  {key}: {why}")
        for row in ledger_rows():
            print(f"{row['verdict']:5} {row['t'][:10]} {row['model']:7} {row['key']}: {row['saved']:+,} (noise {row['noise']:,})")
        return 0
    if not a.repo:
        ap.error("name a repo, or pass --selftest or --ledger")
    repo = Path(a.repo).resolve()
    if a.runs < 2 and not a.plan:       # before plan_held: it may start a real probe session
        ap.error("--runs must be 2 or more: one run has no spread, so the noise would read as 0")
    b = bench()
    held = b.plan_held(a.plan_stop if a.plan_stop is not None else b.PLAN_STOP)
    if held:
        print(held)
        return 3
    meter = lambda extra: b.start_session(repo, a.model, extra)  # noqa: E731
    paths = sorted((Path.home() / ".claude" / "projects").rglob("*.jsonl"))
    made, settings = b.calls_made(paths), trim_settings(repo)
    made["skills"] = {**made.get("skills", {}), **typed(paths)}
    if a.plan:
        trims = find(meter([])["loaded"], made, settings)
        skip = dead(LEDGER, a.model)
        for t in trims:
            print(("SKIP  " if t["key"] in skip and not a.retry else "TRY   ") + f"{t['key']}: {t['what']}")
        print(f"{len(trims)} trims from {len(paths)} transcripts")
        return 0
    got = loop(meter, made, settings, a.model, a.runs, a.least, LEDGER, retry=a.retry)
    if got["kept"]:
        print("KEPT (settings delta):\n" + json.dumps(got["kept"], indent=2))
        if a.apply:
            print(f"wrote {apply(repo, got['kept'])}  (undo: delete those keys there)")
        else:
            print("not written: pass --apply to merge it into .claude/settings.local.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
