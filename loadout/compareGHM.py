"""compareGHM - two workspaces side by side: every difference in what a Claude session is given and allowed there.

    ghm compare <wsA> <wsB> [--all] [--json]   two folders; either may be <folder>@<git rev> (a branch, tag, sha)
    ghm compare <ws> --pr <n>                  a GitHub pull request: its base against its head, what it changes
                                               for every session in the repo (gh, then git fetch of the two shas)
    ghm compare <ws1> <ws2> <ws3> ...          a fleet: per folder, what most of the others have and it lacks, and
                                               what only it has (`ghm fleet drift` is the same)
    ghm compare --set-baseline <ws>            remember your usual workspace (in $GHM_DATA/compare-baseline.txt)
    ghm compare <ws> --baseline [--brief]      that folder against it; --brief prints one line, or nothing when the
                                               same: the start-hook form (`ghm chain on drift <ws>`)
    ghm compare <ws> --fresh                   the folder against a throwaway install of the stacks and preset it records:
                                               what that has and this lacks, or holds with another value. What you
                                               added yourself is not told
    python loadout/compareGHM.py --selftest

Why: the same request acts differently in two folders, and nobody can say why without opening a dozen files in each.
A session's behaviour is set by what it is handed before the first prompt, and all of that is files: the
instruction text Claude Code loads (CLAUDE.md, CLAUDE.local.md, .claude/CLAUDE.md), the hooks that run on its events
(settings.json, settings.local.json, switchboard slots that are on, startpack lines: hookkit.hooks_in_force), the
permission rules, the settings levers (model, outputStyle, ...), the skills, the agents, the MCP servers and the
GHM stack recorded in config/stack.txt. This reads each of those in both folders and prints only what differs.

Read-only: it runs no hook and writes nothing. A hook is named by its script (`rtk_guard.py`), so the same piece
installed from two clones at two paths is one hook, not two. Exit 0 when nothing differs, 1 when something does,
2 when a folder is missing.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHOWN = 8                                     # names listed per side and row before "+N more" (--all lists them all)
START_FILES = ("CLAUDE.md", "CLAUDE.local.md", ".claude/CLAUDE.md")
DATA = Path(os.environ.get("GHM_DATA") or Path.home() / ".githubmaster")
KEPT = ("CLAUDE.md", "CLAUDE.local.md", ".claude", "config/stack.txt", ".mcp.json")   # all a session is handed
SETS = (("stack", "stack"), ("hooks", "hooks"), ("permissions", "rules"), ("skills", "skills"), ("agents", "agents"),
        ("mcp servers", "mcp"))
SCRIPT = re.compile(r"""[^\s"'=]+\.(?:py|sh|ps1|js|mjs|cjs|ts|rb|exe|cmd|bat)\b""")


def hooks(ws: Path) -> list[dict]:
    sys.path[:0] = [p for p in [str(HERE / "kits")] if p not in sys.path]
    import hookkit
    try:
        return [row for row in hookkit.hooks_in_force(ws) if not row["runner"]]
    except Exception:                         # a broken workspace is still compared on everything else
        return []


def hook_name(command: str) -> str:
    """The script a hook runs (its basename), else the command itself, short: a path is not an identity."""
    found = SCRIPT.findall(command.replace("\\", "/"))
    if found:
        return found[-1].rsplit("/", 1)[-1]
    text = " ".join(command.split())
    return text if len(text) <= 40 else text[:37] + "..."


def _json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def read(ws: Path) -> dict:
    """What a session in <ws> is handed, as sets and numbers that compare."""
    settings = [_json(ws / ".claude" / n) for n in ("settings.json", "settings.local.json")]
    start = {name: len((ws / name).read_bytes()) for name in START_FILES if (ws / name).is_file()}
    rules = {f"{kind} {rule}" for s in settings for kind in ("allow", "ask", "deny")
             for rule in ((s.get("permissions") or {}).get(kind) or []) if isinstance(rule, str)}
    levers = {}
    for s in settings:                         # settings.local.json wins, as in Claude Code
        levers.update({k: json.dumps(v, sort_keys=True) for k, v in s.items()
                       if k not in ("hooks", "permissions", "$schema") and not isinstance(v, (dict, list))})
        levers.update({f"env.{k}": str(v) for k, v in (s.get("env") or {}).items()})
    stack = []
    try:
        stack = [line.strip() for line in (ws / "config" / "stack.txt").read_text(encoding="utf-8").splitlines()
                 if line.strip() and not line.lstrip().startswith("#")]
    except OSError:
        pass
    skills = {p.parent.name for p in (ws / ".claude" / "skills").glob("*/SKILL.md")}
    agents = {p.stem for p in (ws / ".claude" / "agents").glob("*.md")}
    mcp = set((_json(ws / ".mcp.json").get("mcpServers") or {}).keys())
    return {"start": start, "hooks": {f"{h['event']} {hook_name(h['command'])}" for h in hooks(ws)},
            "rules": rules, "levers": levers, "stack": stack, "skills": skills, "agents": agents, "mcp": mcp}


def diff(a: dict, b: dict) -> list[dict]:
    """One row per kind that differs: {kind, a, b, only_a, only_b, note}."""
    rows = []
    sa, sb = sum(a["start"].values()), sum(b["start"].values())
    if a["start"] != b["start"]:
        rows.append({"kind": "start text", "a": sa, "b": sb, "only_a": [], "only_b": [],
                     "note": f"bytes Claude Code loads before the first prompt (~{sa // 4} vs ~{sb // 4} tokens): "
                             + ", ".join(f"{n} {a['start'].get(n, '-')}/{b['start'].get(n, '-')}"
                                         for n in START_FILES if n in a["start"] or n in b["start"])})
    if a["stack"] != b["stack"]:
        rows.append({"kind": "stack", "a": len(a["stack"]), "b": len(b["stack"]),
                     "only_a": [x for x in a["stack"] if x not in b["stack"]],
                     "only_b": [x for x in b["stack"] if x not in a["stack"]], "note": "config/stack.txt lines"})
    for kind, key in (("hooks", "hooks"), ("permissions", "rules"), ("skills", "skills"), ("agents", "agents"),
                      ("mcp servers", "mcp")):
        if a[key] != b[key]:
            rows.append({"kind": kind, "a": len(a[key]), "b": len(b[key]),
                         "only_a": sorted(a[key] - b[key]), "only_b": sorted(b[key] - a[key]), "note": ""})
    levers = sorted(k for k in set(a["levers"]) | set(b["levers"]) if a["levers"].get(k) != b["levers"].get(k))
    if levers:
        rows.append({"kind": "settings", "a": len(a["levers"]), "b": len(b["levers"]),
                     "only_a": [f"{k}={a['levers'][k]}" for k in levers if k in a["levers"]],
                     "only_b": [f"{k}={b['levers'][k]}" for k in levers if k in b["levers"]], "note": ""})
    return rows


def render(wa: str, wb: str, rows: list[dict], everything: bool) -> str:
    out = [f"compare  A {wa}", f"         B {wb}"]
    for r in rows:
        out.append(f"  {r['kind']:<12} A {r['a']:>6,}   B {r['b']:>6,}" + (f"   {r['note']}" if r["note"] else ""))
        for side, names in (("A", r["only_a"]), ("B", r["only_b"])):
            keep = names if everything else names[:SHOWN]
            out += [f"      only {side}  {n}" for n in keep]
            if len(names) > len(keep):
                out.append(f"      only {side}  +{len(names) - len(keep)} more (--all)")
    out.append(f"DIFFERENT: {len(rows)} kinds differ" if rows else "SAME: a session is handed the same in both")
    return "\n".join(out)


def git(folder: Path, *args: str) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.run(["git", "-c", "core.quotepath=off", "-C", str(folder), *args], capture_output=True, env=env)


def at_rev(folder: Path, rev: str, into: Path) -> Path:
    """What a session would be handed in <folder> at commit <rev>, laid out in <into> (only the KEPT paths)."""
    names = git(folder, "ls-tree", "--name-only", rev, "--", *KEPT)
    if names.returncode:
        raise SystemExit(f"REFUSED: {folder.as_posix()}@{rev} is not a commit git knows there "
                         f"({names.stderr.decode(errors='replace').strip()[:120]})")
    into.mkdir(parents=True, exist_ok=True)
    paths = names.stdout.decode(errors="replace").split("\n")
    paths = [x for x in paths if x]
    if paths:
        tar = git(folder, "archive", "--format=tar", rev, "--", *paths)
        with tarfile.open(fileobj=io.BytesIO(tar.stdout)) as t:
            t.extractall(into, filter="data") if hasattr(tarfile, "data_filter") else t.extractall(into)
    return into


def where(spec: str, tmp: Path) -> tuple[Path, str]:
    """A folder, or <folder>@<rev> laid out in tmp: (the folder read, the name shown)."""
    folder, _, rev = spec.rpartition("@")
    if folder and rev and Path(folder).is_dir() and not Path(spec).exists():
        base = Path(folder).resolve()
        return at_rev(base, rev, tmp / f"{len(list(tmp.iterdir()))}"), f"{base.as_posix()}@{rev}"
    if not Path(spec).is_dir():
        raise SystemExit(f"REFUSED: {spec} is not a folder (or <folder>@<git rev>)")
    return Path(spec).resolve(), Path(spec).resolve().as_posix()


def pr_revs(folder: Path, number: int) -> tuple[str, str, str]:
    """(base sha, head sha, title) of pull request <number> of the folder's GitHub origin; both shas fetched."""
    url = git(folder, "remote", "get-url", "origin").stdout.decode().strip()
    m = re.search(r"[/:]([^/:]+)/([^/]+?)(?:\.git)?/?$", url)
    if not m:
        raise SystemExit(f"REFUSED: no GitHub origin in {folder.as_posix()} ({url or 'no origin'})")
    try:
        got = subprocess.run(["gh", "api", f"repos/{m[1]}/{m[2]}/pulls/{number}", "--jq",
                              '.base.sha + " " + .head.sha + " " + .title'], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise SystemExit(f"REFUSED: gh could not be asked for pull request {number}: {e}")
    if got.returncode or len(got.stdout.split(" ", 2)) < 3:
        raise SystemExit(f"REFUSED: pull request {number} of {m[1]}/{m[2]}: {(got.stderr or got.stdout).strip()[:200]}")
    base, head, title = got.stdout.strip().split(" ", 2)
    for sha in (base, head):
        if git(folder, "cat-file", "-e", f"{sha}^{{commit}}").returncode:
            git(folder, "fetch", "-q", "origin", sha)
    return base, head, title


def fleet(reads: dict) -> dict:
    """Per folder: {kind: (lacks, only)}. lacks: what more than half of the others have; only: what no other has."""
    out = {}
    names = list(reads)
    for name in names:
        others = [reads[o] for o in names if o != name]
        rows = {}
        for kind, key in SETS + (("settings", "levers"),):
            have = lambda r: set(r[key]) if key != "levers" else {f"{k}={v}" for k, v in r[key].items()}   # noqa: E731
            mine = have(reads[name])
            seen = [have(o) for o in others]
            lacks = sorted(x for x in set().union(*seen) - mine if sum(x in s for s in seen) * 2 > len(seen))
            only = sorted(x for x in mine if not any(x in s for s in seen))
            if lacks or only:
                rows[kind] = (lacks, only)
        out[name] = rows
    return out


def render_fleet(found: dict, everything: bool) -> str:
    out = [f"fleet  {len(found)} folders: per folder, what most others have and it lacks (-), what only it has (+)"]
    for name, rows in found.items():
        out.append(f"  {name}  " + ("same as the fleet" if not rows else
                                    ", ".join(f"{k} -{len(a)} +{len(b)}" for k, (a, b) in rows.items())))
        for kind, (lacks, only) in rows.items():
            for sign, names in (("-", lacks), ("+", only)):
                keep = names if everything else names[:4]
                out += [f"      {sign} {kind:<12} {n}" for n in keep]
                if len(names) > len(keep):
                    out.append(f"      {sign} {kind:<12} +{len(names) - len(keep)} more (--all)")
    drift = sum(1 for rows in found.values() if rows)
    out.append(f"DRIFT: {drift} of {len(found)} folders differ from the fleet" if drift else "SAME: the fleet agrees")
    return "\n".join(out)


def fresh(ws: Path, tmp: Path) -> tuple[list[str], str]:
    """(what a fresh install of WS's record has and WS lacks, a line each; why it could not be made, "" when it was). In the
    baton test (2026-12-24) plain sessions compared this way by hand, and found the fault the doctor had missed."""
    new, record, preset = tmp / "fresh", ws / "config" / "stack.txt", ws / ".claude" / "preset.txt"
    (new / "config").mkdir(parents=True), (new / ".claude").mkdir()
    git(new, "init", "-q")
    runs = []
    if record.is_file():
        (new / "config" / "stack.txt").write_bytes(record.read_bytes())
        runs.append([HERE / "applyGHM.py", new])
    name = (preset.read_text(encoding="utf-8", errors="replace").split() or [""])[0] if preset.is_file() else ""
    if name:
        runs.append([HERE / "presets" / "presetGHM.py", "apply", name, new])
    if not runs:
        return [], "it records no stack and no preset"
    for command in runs:
        done = subprocess.run([sys.executable, "-B", *map(str, command)], capture_output=True, text=True, encoding="utf-8", errors="replace",
                              stdin=subprocess.DEVNULL, env={**os.environ, "GHM_DATA": str(tmp / "data")})
        if done.returncode:
            return [], f"{command[0].name} stopped: {((done.stdout + done.stderr).strip().splitlines() or ['it said nothing'])[-1][:200]}"
    there, here = read(new), read(ws)
    out = [f"{kind}: {name}" for kind, key in SETS if key != "stack" for name in sorted(set(there[key]) - set(here[key]))]
    out += [f"settings: {key} is {here['levers'].get(key, 'not set')}, a fresh install sets {value}" for key, value in sorted(there["levers"].items())
            if here["levers"].get(key) != value and not re.search(r"[/\\]", value)]          # a path is this machine's own
    return out, ""


def brief(name_b: str, rows: list[dict]) -> str:
    """One line for a session start, or '' when nothing differs (a start hook's output is paid for every session)."""
    if not rows:
        return ""
    parts = [f"{r['kind']} {r['a']:,}/{r['b']:,} bytes" if r["kind"] == "start text"
             else f"{r['kind']} +{len(r['only_a'])}/-{len(r['only_b'])}" for r in rows]
    return f"compare: this workspace differs from {name_b}: " + "; ".join(parts) + " (`ghm compare . --baseline` names them)"


def selftest() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        a, b = Path(tmp, "a"), Path(tmp, "b")
        for ws in (a, b):
            (ws / ".claude").mkdir(parents=True)
        assert not diff(read(a), read(b)), "two empty folders differ"
        (a / "CLAUDE.md").write_text("x" * 400)
        (a / ".claude" / "settings.json").write_text(json.dumps({
            "model": "opus", "permissions": {"deny": ["Bash(rm -rf*)"]},
            "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
                {"type": "command", "command": f"python -B {a.as_posix()}/.claude/hooks/rtk_guard.py"}]}]}}))
        (b / ".claude" / "settings.json").write_text(json.dumps({
            "model": "sonnet", "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
                {"type": "command", "command": 'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/rtk_guard.py"'}]}]}}))
        (b / ".claude" / "skills" / "tdd").mkdir(parents=True)
        (b / ".claude" / "skills" / "tdd" / "SKILL.md").write_text("---\nname: tdd\n---\n")
        rows = {r["kind"]: r for r in diff(read(a), read(b))}
        assert "hooks" not in rows, f"one hook at two paths was counted twice: {rows.get('hooks')}"
        assert rows["start text"]["a"] == 400 and rows["start text"]["b"] == 0, rows["start text"]
        assert rows["permissions"]["only_a"] == ["deny Bash(rm -rf*)"], rows["permissions"]
        assert rows["skills"]["only_b"] == ["tdd"], rows["skills"]
        assert rows["settings"]["only_a"] == ['model="opus"'] and rows["settings"]["only_b"] == ['model="sonnet"']
        text = render(a.as_posix(), b.as_posix(), list(rows.values()), False)
        assert text.endswith("DIFFERENT: 4 kinds differ"), text
        assert hook_name('node "C:\\x\\y\\guard.mjs" --fast') == "guard.mjs"
        assert hook_name("echo hi") == "echo hi"
        c = Path(tmp, "c")
        (c / ".claude").mkdir(parents=True)
        (c / ".claude" / "settings.json").write_text((b / ".claude" / "settings.json").read_text())
        found = fleet({n: read(w) for n, w in (("a", a), ("b", b), ("c", c))})
        assert found["a"]["settings"][0] == ['model="sonnet"'], found["a"]
        assert found["b"]["skills"] == ([], ["tdd"]) and "settings" not in found["b"], found["b"]
        # the two last lines CONTRACT.md promises for a fleet: until 2026-12-26 no test held their words
        said = render_fleet(found, False)
        assert "\n  c  same as the fleet\n" in said and said.endswith("\nDRIFT: 2 of 3 folders differ from the fleet"), said
        said = render_fleet(fleet({n: read(c) for n in ("c1", "c2", "c3")}), False)
        assert said.endswith("\nSAME: the fleet agrees"), said
        assert brief("x", []) == "" and "skills +0/-1" in brief("x", diff(read(c), read(b)))
        f = Path(tmp, "f")
        (f / "config").mkdir(parents=True), git(f, "init", "-q")
        assert fresh(f, Path(tmp, "f0"))[1] == "it records no stack and no preset"
        assert not subprocess.run([sys.executable, "-B", str(HERE / "applyGHM.py"), str(f), "handoff"], capture_output=True, stdin=subprocess.DEVNULL).returncode
        assert fresh(f, Path(tmp, "f1")) == ([], ""), "a workspace just installed is not as installed"
        settings = f / ".claude" / "settings.json"
        held = json.loads(settings.read_text(encoding="utf-8"))
        held.setdefault("permissions", {}).setdefault("allow", []).append("Bash(mine)")              # the owner's own: not told
        gone = {hook_name(h["command"]) for group in held["hooks"].pop("SessionStart") for h in group["hooks"]}
        settings.write_text(json.dumps(held), encoding="utf-8")
        lacks = fresh(f, Path(tmp, "f2"))[0]
        assert gone and set(lacks) == {f"hooks: SessionStart {name}" for name in gone}, (gone, lacks)
        def says(folder: Path, *more: str) -> tuple[int, str]:
            with contextlib.redirect_stdout(io.StringIO()) as out:
                return main([str(folder), "--fresh", *more]), out.getvalue()
        code, text = says(f)
        assert code == 1 and f"NOT AS INSTALLED: {len(lacks)} things" in text and f'next: ghm apply "{f.resolve().as_posix()}"' in text, text
        assert json.loads(says(f, "--json")[1])["lacks"] == lacks
        (f / "config" / "stack.txt").write_text("no-such-stack\n", encoding="utf-8")
        code, text = says(f)
        assert code == 2 and "applyGHM.py stopped: " in text and "no-such-stack" in text, text
        assert says(Path(tmp, "nowhere")) == (2, f"REFUSED: {Path(tmp, 'nowhere').resolve().as_posix()} is not a folder\n")
        if (HERE.parent / "workshop").is_dir():          # a preset is not recorded from a copy of loadout/ alone (mutantsGHM's)
            p = Path(tmp, "p")                       # a preset and no stack; one setting with another value, one path that may differ
            (p / ".claude").mkdir(parents=True), git(p, "init", "-q")
            done = subprocess.run([sys.executable, "-B", str(HERE / "presets" / "presetGHM.py"), "apply", "frugal", str(p)], capture_output=True, stdin=subprocess.DEVNULL)
            assert not done.returncode and says(p) == (0, f"AS INSTALLED: {p.resolve().as_posix()} has all a fresh install has\n"), says(p)
            settings = p / ".claude" / "settings.local.json"          # it wins over settings.json
            held = json.loads(settings.read_text(encoding="utf-8"))
            lever, value = next((k, v) for k, v in sorted(read(p)["levers"].items()) if k.startswith("env.") and "/" not in v)
            held.setdefault("env", {})[lever[4:]] = "mine"
            settings.write_text(json.dumps(held), encoding="utf-8")
            code, text = says(p)
            assert code == 1 and f"settings: {lever} is mine, a fresh install sets {value}" in text and text.count("\n") == 3 and "next: ghm preset apply frugal" in text, text
        g = Path(tmp, "g")
        g.mkdir()
        for args in (["init", "-q", "--template="], ["config", "user.email", "t@t"], ["config", "user.name", "t"],
                     ["config", "commit.gpgsign", "false"], ["config", "core.hooksPath", os.devnull],
                     ["config", "core.autocrlf", "false"], ["config", "core.eol", "lf"]):   # CI's git may turn \n into \r\n
            git(g, *args)
        (g / "CLAUDE.md").write_text("one\n")
        git(g, "add", "CLAUDE.md"); git(g, "commit", "-qm", "1")
        (g / ".claude" / "skills" / "tdd").mkdir(parents=True)
        (g / ".claude" / "skills" / "tdd" / "SKILL.md").write_text("x")
        (g / "CLAUDE.md").write_text("one two\n")
        git(g, "add", "."); git(g, "commit", "-qm", "2")
        Path(tmp, "revs").mkdir()
        old, _ = where(f"{g.as_posix()}@HEAD~1", Path(tmp, "revs"))
        rows = {r["kind"]: r for r in diff(read(old), read(g))}
        grew = rows["start text"]["b"] == (g / "CLAUDE.md").stat().st_size > rows["start text"]["a"] > 0
        assert rows["skills"]["only_b"] == ["tdd"] and grew, rows
    print("compareGHM selftest OK")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="ghm compare", description="workspaces side by side: what a session is handed in each")
    ap.add_argument("folders", nargs="*", help="two folders (a fleet when more); <folder>@<git rev> reads a commit")
    ap.add_argument("--pr", type=int, help="pull request number: its base against its head, in the one folder given")
    ap.add_argument("--baseline", action="store_true", help="the folder against the one --set-baseline remembered")
    ap.add_argument("--fresh", action="store_true", help="the one folder given against a fresh install of what it records")
    ap.add_argument("--set-baseline", metavar="FOLDER")
    ap.add_argument("--brief", action="store_true", help="one line, nothing when the same (for a start hook)")
    ap.add_argument("--all", action="store_true", help="list every name, not the first few")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    o = ap.parse_args(argv)
    if o.selftest:
        return selftest()
    if o.set_baseline:
        folder = Path(o.set_baseline).resolve()
        if not folder.is_dir():
            print(f"REFUSED: {folder.as_posix()} is not a folder")
            return 2
        DATA.mkdir(parents=True, exist_ok=True)
        (DATA / "compare-baseline.txt").write_text(folder.as_posix() + "\n", encoding="utf-8")
        print(f"baseline {folder.as_posix()}")
        return 0
    specs, title = list(o.folders), ""
    if o.baseline:
        try:
            specs.append((DATA / "compare-baseline.txt").read_text(encoding="utf-8").strip())
        except OSError:
            if o.brief:
                return 0                     # a start hook with no baseline set says nothing
            print("REFUSED: no baseline yet: ghm compare --set-baseline <your usual workspace>")
            return 2
        specs = specs or [str(Path.cwd())]
        if len(specs) == 1:
            specs.insert(0, str(Path.cwd()))
    if o.pr:
        folder = Path(specs[0] if specs else ".").resolve()
        base, head, title = pr_revs(folder, o.pr)
        specs = [f"{folder.as_posix()}@{base}", f"{folder.as_posix()}@{head}"]
    if o.fresh:
        folder = Path(specs[0] if specs else ".").resolve()
        if not folder.is_dir():
            print(f"REFUSED: {folder.as_posix()} is not a folder")
            return 2
        with tempfile.TemporaryDirectory(prefix="ghm-fresh-") as tmp:
            lacks, why = fresh(folder, Path(tmp))
        if why:
            print(f"REFUSED: no fresh install to hold {folder.as_posix()} against: {why}")
            return 2
        if o.json:
            print(json.dumps({"folder": folder.as_posix(), "lacks": lacks}))
            return int(bool(lacks))
        print("\n".join([f"  {line}" for line in lacks] + [f"NOT AS INSTALLED: {len(lacks)} thing{'s' * (len(lacks) != 1)} a fresh install has {'are' if len(lacks) != 1 else 'is'} missing or "
                                                           f"changed in {folder.as_posix()}" if lacks else f"AS INSTALLED: {folder.as_posix()} has all a fresh install has"]))
        if lacks:
            preset = folder / ".claude" / "preset.txt"
            print(f'next: ghm apply "{folder.as_posix()}"' if (folder / "config" / "stack.txt").is_file() else
                  f'next: ghm preset apply {preset.read_text(encoding="utf-8").split()[0]} "{folder.as_posix()}"', "  (puts back what is missing; a value you chose is yours to keep)")
        return int(bool(lacks))
    if len(specs) < 2:
        ap.print_usage()
        return 2
    with tempfile.TemporaryDirectory(prefix="ghm-compare-") as tmp:
        try:
            places = [where(spec, Path(tmp)) for spec in specs]
        except SystemExit as refused:
            print(refused)
            return 2
        pairs = [(name, read(folder)) for folder, name in places]    # a list: one folder may be named twice
    reads, names = dict(pairs), [name for name, _ in pairs]
    if len(names) > 2:
        found = fleet(reads)
        print(json.dumps({"fleet": {n: {k: {"lacks": a, "only": b} for k, (a, b) in r.items()} for n, r in found.items()}})
              if o.json else render_fleet(found, o.all))
        return 1 if any(found.values()) else 0
    rows = diff(pairs[0][1], pairs[1][1])
    if o.brief:
        line = brief(names[1], rows)
        if line:
            print(line)
        return 0                             # a start hook never fails a session
    if o.json:
        print(json.dumps({"a": names[0], "b": names[1], "differ": rows}))
    else:
        if title:
            print(f"pull request #{o.pr}: {title}   (A = its base, B = its head)")
        print(render(names[0], names[1], rows, o.all))
    return 1 if rows else 0


if __name__ == "__main__":
    sys.exit(main())
