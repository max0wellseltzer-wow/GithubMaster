"""cli_levers.py: which settings keys, env names and hook events the installed Claude Code really knows.

    python -B workshop/bench/cli_levers.py                 scan the real binary, print the map, store it, print the diff
    python -B workshop/bench/cli_levers.py --bin PATH      scan another build (an old cli.js, a strings dump)
    python -B workshop/bench/cli_levers.py --name X ...    also look up these names (a made-up key shows 0)
    python -B workshop/bench/cli_levers.py --no-write      print only; levers.txt is left as it is
    python -B workshop/bench/cli_levers.py --selftest

Why: the documented bundle, /opt/node22/lib/node_modules/@anthropic-ai/claude-code/cli.js, is a stale 2.1.42.
Grepping it says asyncRewake, idleCompaction, autoCompactWindow, PostCompact and promptCacheTtl do not exist,
and they do. The binary that runs is `readlink -f $(which claude)`; this reads that one. Every piece reads field
names that move between CLI versions, so the map is stored per version and each run prints what moved.

One pass over the binary, pure Python: every printable identifier of four characters or more is counted (about
5 s for 400 MB). A name's `hits` is how often it appears; 0 means this build does not know it. Its `describe` is
the text of the nearest `.describe("...")` after `<name>:`; a hook event's is its `summary`. The names asked
are the ones the presets and pieces use (preset settings and env, settings keys install.py files write, env
names in loadout code), the seed names below, and every hook event this build or an earlier stored one has.

levers.txt (beside this file) holds one block per CLI version: `## <version> <date> <binary>`, then one line
per name: kind, name, hits, describe. The diff is taken against the stored block of the same version, else the
newest older one: a name that came or went, and a describe that changed. Hit counts alone are not a change.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LEVERS = HERE / "levers.txt"
STALE = Path("/opt/node22/lib/node_modules/@anthropic-ai/claude-code/cli.js")
CHUNK = 1 << 25
TOKEN = re.compile(rb"[A-Za-z_][A-Za-z0-9_]{3,}")
ENV = re.compile(r"\b(?:CLAUDE|ANTHROPIC|DISABLE|ENABLE|MAX|BASH|MCP|FORCE)_[A-Z0-9_]{3,}\b")
VERSION = re.compile(rb'VERSION:"(\d+\.\d+\.\d+)"')
KEY_BEFORE = re.compile(rb"[{,\s]([A-Za-z_][A-Za-z0-9_]*):[^:{}\n]{0,300}$")
EVENT_BEFORE = re.compile(rb"([A-Z][A-Za-z0-9]+):$")
TEXT = re.compile(rb'''"((?:[^"\\\n]|\\.){1,400})|'((?:[^'\\\n]|\\.){1,400})|`((?:[^`\\]|\\.){1,400})''')
# Names the research asked about (r25) that no piece writes yet: kept so a build that drops one shows it.
SEED = {"setting": ["asyncRewake", "idleCompaction", "autoCompactWindow", "autoCompactEnabled", "promptCacheTtl",
                    "subagentPromptCacheTtl", "skillListingBudgetFraction", "skillListingMaxDescChars",
                    "bashOutputMaxChars", "precomputeCompactionEnabled", "awaySummaryEnabled", "outputStyle",
                    "autoMemoryEnabled", "disableBundledSkills", "includeGitInstructions"],
        "env": ["CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS", "CLAUDE_AUTOCOMPACT_PCT_OVERRIDE", "CLAUDE_CODE_PROMPT_CACHE_TTL",
                "CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL", "CLAUDE_CODE_AUTO_COMPACT_WINDOW", "CLAUDE_CODE_SUBAGENT_EFFORT",
                "CLAUDE_CODE_SUBAGENT_MODEL"],
        "event": ["PreToolUse", "PostToolUse", "PostToolUseFailure", "PostToolBatch", "UserPromptSubmit", "SessionStart",
                  "SessionEnd", "Stop", "SubagentStart", "SubagentStop", "PreCompact", "PostCompact", "Notification"]}


def binary(given: str | None = None) -> Path | None:
    """The file that really runs: `readlink -f $(which claude)`, or the path given."""
    if given:
        return Path(given).resolve()
    found = shutil.which("claude")
    return Path(os.path.realpath(found)) if found else None


def scan(path: Path) -> dict:
    """One pass: identifier counts, the version, each key's first describe text, each hook event's summary."""
    counts, describes, events, version, tail = Counter(), {}, {}, "", b""
    with open(path, "rb") as f:
        while True:
            block = f.read(CHUNK)
            if not block:
                break
            data = tail + block
            cut = max(data.rfind(b"\n"), data.rfind(b"\x00"), len(data) - 4096) if len(block) == CHUNK else len(data)
            body, tail = data[:cut], data[cut:]
            counts.update(TOKEN.findall(body))
            if not version:
                hit = VERSION.search(body)
                version = hit.group(1).decode() if hit else ""
            for marker, store, before in ((b".describe(", describes, KEY_BEFORE), (b"{summary:", events, EVENT_BEFORE)):
                at = body.find(marker)
                while at != -1:
                    key = before.search(body[max(0, at - 320):at])
                    text = TEXT.match(body, at + len(marker))
                    if key and text and key.group(1).decode() not in store:
                        store[key.group(1).decode()] = (text.group(1) or text.group(2) or text.group(3)).decode("utf-8", "replace")
                    at = body.find(marker, at + 1)
    return {"version": version or "unknown", "counts": {k.decode(): v for k, v in counts.items()},
            "describes": describes, "events": events}


def harvest(root: Path = ROOT) -> dict[tuple[str, str], int]:
    """(kind, name) -> how many loadout/preset files use it: the names the presets and pieces lean on."""
    found: dict[tuple[str, str], set] = {}

    def add(kind, name, where):
        if len(name) >= 4:
            found.setdefault((kind, name), set()).add(where)
    loadout = root / "loadout"
    for path in sorted(loadout.rglob("*.json")):
        try:
            doc = json.loads(path.read_text(encoding="utf-8-sig"))
        except (ValueError, OSError):
            continue
        if isinstance(doc, dict) and "pieces" in doc:              # a preset
            for key in doc.get("settings") or {}:
                add("setting", key, path)
            for key in doc.get("env") or {}:
                if ENV.fullmatch(key):                        # a CLI family name, not a piece's own variable
                    add("env", key, path)
    settings = root / ".claude" / "settings.json"
    if settings.is_file():
        doc = json.loads(settings.read_text(encoding="utf-8-sig"))
        for key in doc:
            if not key.startswith("$"):
                add("setting", key, settings)
        for key in doc.get("env") or {}:
            if ENV.fullmatch(key):
                add("env", key, settings)
        for key in doc.get("hooks") or {}:
            add("event", key, settings)
    for path in sorted(loadout.rglob("*.py")):
        text = path.read_text(encoding="utf-8", errors="replace")
        for name in ENV.findall(text):
            add("env", name, path)
        if path.name == "install.py" or path.name == "settings_merge.py":
            for name in re.findall(r'''settings(?:\.get|\.setdefault|\.pop)?[\[(]\s*["'](\w+)["']''', text):
                add("setting", name, path)
            for body in re.findall(r"^KEYS\s*=\s*\{([^}]*)\}", text, re.M):
                for name in re.findall(r'''["'](\w+)["']\s*:''', body):
                    add("setting", name, path)
    out = {key: len(where) for key, where in found.items()}
    for kind, names in SEED.items():
        for name in names:
            out.setdefault((kind, name), 0)
    return out


def used_in(root: Path, names: list[str]) -> dict[str, int]:
    """How many loadout code files name each hook event in quotes."""
    out = dict.fromkeys(names, 0)
    for path in (root / "loadout").rglob("*.py"):
        text = path.read_text(encoding="utf-8", errors="replace")
        for name in names:
            if f'"{name}"' in text or f"'{name}'" in text:
                out[name] += 1
    return out


def stored(path: Path = LEVERS) -> dict[str, dict]:
    """version -> {"head": header line, "rows": {(kind, name): (hits, describe)}}"""
    out, rows = {}, None
    if not path.is_file():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            version = line.split()[1]
            rows = out.setdefault(version, {"head": line, "rows": {}})["rows"]
        elif rows is not None and line.count("\t") >= 3:
            kind, name, hits, text = line.split("\t", 3)
            rows[(kind, name)] = (int(hits), text)
    return out


def vkey(version: str) -> tuple:
    return tuple(int(p) for p in version.split(".") if p.isdigit())


def build(scanned: dict, names: dict[tuple[str, str], int], extra: list[str], old_events: set[str]) -> dict:
    """(kind, name) -> (hits, describe) for every name asked."""
    keys = set(names) | {("event", e) for e in scanned["events"]} | {("event", e) for e in old_events}
    keys |= {("asked", n) for n in extra}
    out = {}
    for kind, name in keys:
        text = scanned["events"].get(name, "") if kind == "event" else scanned["describes"].get(name, "")
        out[(kind, name)] = (scanned["counts"].get(name, 0), " ".join(text.split())[:300])
    return out


def diff(old: dict, new: dict) -> list[str]:
    """A name that came or went, and a describe that changed. Hit counts alone are not a change."""
    lines = []
    for key in sorted(set(old) | set(new)):
        if key[0] == "asked":
            continue
        (oh, ot), (nh, nt) = old.get(key, (None, "")), new.get(key, (None, ""))
        if key[0] == "event" and (oh is None) != (nh is None):
            # every stored block holds its build's whole hook table, so an event missing on one side is not in it
            lines.append(f"{'+' if oh is None else '-'} event {key[1]}: in the hook table "
                         f"{'now' if oh is None else 'no more'} ({nt or ot})")
            continue
        if oh is None or nh is None:
            continue                         # not asked on one side: says nothing about the CLI
        if key[0] == "event" and bool(ot) != bool(nt):
            lines.append(f"{'+' if nt else '-'} event {key[1]}: in the hook table {'now' if nt else 'no more'}")
        elif bool(oh) != bool(nh):
            lines.append(f"{'+' if nh else '-'} {key[0]} {key[1]}: hits {oh} -> {nh}")
        elif nh and ot != nt and ot and nt:
            lines.append(f"~ {key[0]} {key[1]}: describe changed\n    was: {ot[:160]}\n    now: {nt[:160]}")
    return lines


def write(path: Path, version: str, head: str, rows: dict) -> None:
    """Replace this version's block, keep every other one, newest version first."""
    have = stored(path)
    have[version] = {"head": head, "rows": rows}
    out = []
    for v in sorted(have, key=vkey, reverse=True):
        out.append(have[v]["head"])
        for (kind, name), (hits, text) in sorted(have[v]["rows"].items()):
            if kind != "asked":
                out.append(f"{kind}\t{name}\t{hits}\t{text}")
        out.append("")
    path.write_text("\n".join(out), encoding="utf-8")


def report(path: Path, scanned: dict, rows: dict, names: dict, events_used: dict, seconds: float) -> list[str]:
    events = [k for k in rows if k[0] == "event" and rows[k][0]]
    lines = [f"cli_levers: {path} version {scanned['version']} ({path.stat().st_size:,} bytes, {seconds:.1f} s)",
             f"  hook events in this build: {len(scanned['events'])}   names asked: {len(rows)}   "
             f"absent here: {sum(1 for v in rows.values() if not v[0])}"]
    for (kind, name), (hits, text) in sorted(rows.items(), key=lambda kv: (kv[0][0], -bool(kv[1][0]), kv[0][1])):
        used = events_used.get(name, 0) if kind == "event" else names.get((kind, name), 0)
        flag = "ABSENT" if not hits else f"{hits:>5}"
        lines.append(f"  {kind:<7} {name:<44} {flag:>6}  repo {used:>3}  {text[:110]}")
    del events
    return lines


def run(bin_path: Path, extra: list[str], store: Path, root: Path = ROOT, keep: bool = True) -> tuple[list[str], list[str]]:
    start = time.time()
    scanned = scan(bin_path)
    have = stored(store)
    old_events = {n for v in have.values() for (k, n) in v["rows"] if k == "event"}
    names = harvest(root)
    rows = build(scanned, names, extra, old_events)
    events_used = used_in(root, [n for k, n in rows if k == "event"])
    lines = report(bin_path, scanned, rows, names, events_used, time.time() - start)
    version = scanned["version"]
    base = have.get(version) or next((have[v] for v in sorted(have, key=vkey, reverse=True) if vkey(v) < vkey(version)), None)
    changes = diff(base["rows"], rows) if base else []
    lines.append(f"diff against {base['head'][3:] if base else '(nothing stored)'}: "
                 f"{len(changes)} change{'s' * (len(changes) != 1)}")
    lines += ["  " + c for c in changes]
    if keep:
        write(store, version, f"## {version} {time.strftime('%Y-%m-%d')} {bin_path}", rows)
    return lines, changes


def selftest() -> int:
    import tempfile
    bad = []
    tmp = Path(tempfile.mkdtemp())
    try:
        root = tmp / "repo"
        (root / "loadout" / "presets").mkdir(parents=True)
        (root / "loadout" / "presets" / "p.json").write_text(json.dumps(
            {"pieces": [], "settings": {"promptCacheTtl": "5m"}, "env": {"CLAUDE_CODE_SUBAGENT_MODEL": "haiku"}}))
        new = tmp / "new.bin"
        new.write_bytes(b'\x00\x01VERSION:"9.1.2",X\x00' + b'x={promptCacheTtl:()=>Z().optional().describe(\'Cache TTL, "5m" or 1h\'),'
                        b'idleCompaction:()=>M().describe("Compact while idle")}\x00\xff'
                        b'function F(){return{PreToolUse:{summary:"Before tool execution",d:1},PostCompact:{summary:"After compaction"},DirAdded:{summary:"After a folder is added"}}}'
                        + b"\x00CLAUDE_CODE_SUBAGENT_MODEL\x00" * 3 + b"\x00" * CHUNK + b"\x00promptCacheTtl\x00")
        old = tmp / "old.bin"
        old.write_bytes(b'VERSION:"9.1.1" x={promptCacheTtl:()=>Z().describe("Cache TTL")}'
                        b' {PreToolUse:{summary:"Before tool execution"}}')
        s = scan(new)
        bad += [f"version {s['version']}"] * (s["version"] != "9.1.2")
        bad += [f"promptCacheTtl hits {s['counts'].get('promptCacheTtl')}"] * (s["counts"].get("promptCacheTtl") != 2)
        bad += ["describe not read"] * (s["describes"].get("promptCacheTtl") != 'Cache TTL, "5m" or 1h')
        bad += [f"events {sorted(s['events'])}"] * (sorted(s["events"]) != ["DirAdded", "PostCompact", "PreToolUse"])
        store = tmp / "levers.txt"
        lines, changes = run(old, ["madeUpKeyZq"], store, root)
        bad += ["a made-up key did not show ABSENT"] * (not any("madeUpKeyZq" in l and "ABSENT" in l for l in lines))
        bad += ["PostCompact absent in the old build not shown"] * (not any("PostCompact" in l and "ABSENT" in l for l in lines))
        lines, changes = run(new, [], store, root)
        bad += [f"diff old -> new: {changes}"] * (not any(c.startswith("+ event PostCompact") for c in changes)
                                                   or not any(c.startswith("+ event DirAdded") for c in changes)
                                                   or not any("promptCacheTtl: describe changed" in c for c in changes))
        lines, again = run(new, [], store, root)
        bad += [f"an unchanged rerun gave a diff: {again}"] * bool(again)
        bad += ["levers.txt does not hold both versions"] * (sorted(stored(store)) != ["9.1.1", "9.1.2"])
        bad += ["CLAUDE_CODE_SUBAGENT_MODEL not counted"] * (not any("CLAUDE_CODE_SUBAGENT_MODEL" in l and "    3" in l for l in lines))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for item in bad:
        print("  " + item)
    print("CLI LEVERS FAILED" if bad else "CLI LEVERS OK (scan, describe, events, made-up key 0, stored diff, empty rerun)")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    given = argv[argv.index("--bin") + 1] if "--bin" in argv else None
    extra = []
    if "--name" in argv:
        for word in argv[argv.index("--name") + 1:]:
            if word.startswith("--"):
                break
            extra.append(word)
    path = binary(given)
    if not path or not path.is_file():
        print(f"cli_levers: no claude binary found ({given or 'which claude'})")
        return 1
    if path == STALE.resolve():
        print(f"cli_levers: note, {path} is the stale npm bundle, not the binary that runs")
    lines, _ = run(path, extra, LEVERS, keep="--no-write" not in argv)
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    if sys.argv[1:2] in (["--help"], ["-h"]):
        sys.exit(print(__doc__))
    sys.exit(main(sys.argv[1:]))
