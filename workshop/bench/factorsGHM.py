"""Every lever Claude Code has, against what GithubMaster does with it: the factor map, workshop/maps/FACTORS.md.

    python -B workshop/bench/factorsGHM.py --fetch       # the levers from Claude Code's docs -> workshop/maps/LEVERS.tsv
    python -B workshop/bench/factorsGHM.py               # LEVERS.tsv + lean-long + the pieces + the bench -> FACTORS.md
    python -B workshop/bench/factorsGHM.py --selftest

A fractal page: one line for the whole (depth 0), one row per factor group (depth 1), one row per lever a preset
or a piece touches, and the names of the levers nothing touches (depth 2). A lever is a settings key (the settings
reference's own categories are its groups), an environment variable (grouped by the words in its name) or a hook
event. For each: the value lean-long gives it (from a real apply to an empty folder), the pieces whose files name it,
and the bench standing of those pieces, as the atlas reads it (atlasGHM: receipt, costs or never run).
Why: Max, 2026-11-24: "every variable having to do with claude or that could possible effect claudes output in
anyway". The untouched levers are the experiments not yet run; the map names them, so a session can pick one.
Cost every session: nothing. It runs only when asked. Standard library only; --fetch reaches code.claude.com.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import textwrap
import urllib.request
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
import atlasGHM  # noqa: E402

LEVERS = Path("workshop/maps/LEVERS.tsv")
OUT = Path("workshop/maps/FACTORS.md")
DOCS = "https://code.claude.com/docs/en/"
SETTING_ROW = re.compile(r"^\| \[`([A-Za-z][A-Za-z0-9_.]*)`\]\(#[^)]*\) \| (.*?) \| ([^|]+?) \|")
ENV_ROW = re.compile(r"^\| `([A-Z][A-Z0-9_]+)` \| (.*?) \|\s*$")
HOOK_ROW = re.compile(r"^\| `([A-Z][A-Za-z]+)`\s*\| (.*?) \|")
ENV_GROUPS = [("model and effort", ("MODEL", "EFFORT", "THINKING", "FAST", "OPUS", "SONNET", "HAIKU", "FABLE")),
              ("cache and context", ("CACHE", "COMPACT", "CONTEXT", "AUTOCOMPACT", "MEMORY", "TOKENS")),
              ("tools and shell", ("BASH", "TOOL", "MCP", "SHELL", "SKILL", "AGENT", "TASK", "SEARCH", "FILE")),
              ("network and auth", ("PROXY", "API", "AUTH", "TOKEN", "TLS", "CERT", "BASE_URL", "BEDROCK", "VERTEX", "FOUNDRY")),
              ("telemetry and updates", ("TELEMETRY", "OTEL", "METRICS", "LOG", "UPDATE", "ERROR", "FEEDBACK", "NONESSENTIAL"))]


def plain(text: str) -> str:
    """A doc cell without links, code marks or tabs, cut to one short line."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text).replace("`", "").replace("\t", " ")
    return text[:140]


def env_group(name: str) -> str:
    return next((group for group, words in ENV_GROUPS if any(word in name for word in words)), "other variables")


def parse(settings: str, env: str, hooks: str) -> list[tuple[str, str, str, str]]:
    """(kind, group, name, what) for every lever in the three doc pages, each once."""
    out, seen = [], set()
    for kind, text, pattern in (("setting", settings, SETTING_ROW), ("env", env, ENV_ROW), ("hook", hooks, HOOK_ROW)):
        for line in text.splitlines():
            m = pattern.match(line)
            if not m or (kind, m.group(1)) in seen:
                continue
            seen.add((kind, m.group(1)))
            group = {"setting": lambda: "settings: " + plain(m.group(3)).strip().lower(),
                     "env": lambda: "env: " + env_group(m.group(1)), "hook": lambda: "hook events"}[kind]()
            out.append((kind, group, m.group(1), plain(m.group(2))))
    return out


def fetch(repo: Path) -> int:
    pages = {}
    for page in ("settings-reference", "env-vars", "hooks"):
        asked = urllib.request.Request(DOCS + page + ".md", headers={"User-Agent": "curl/8"})   # Python's own is refused (403)
        with urllib.request.urlopen(asked, timeout=60) as reply:
            pages[page] = reply.read().decode("utf-8", errors="replace")
    rows = parse(pages["settings-reference"], pages["env-vars"], pages["hooks"])
    (repo / LEVERS).write_text("kind\tgroup\tname\twhat\n" + "".join("\t".join(r) + "\n" for r in rows), encoding="utf-8")
    print(f"{len(rows)} levers -> {LEVERS} ({dict(Counter(r[0] for r in rows))})")
    return 0


def levers(repo: Path) -> list[dict]:
    lines = atlasGHM.read_text(repo / LEVERS).splitlines()[1:]
    return [dict(zip(("kind", "group", "name", "what"), line.split("\t"))) for line in lines if line.count("\t") == 3]


def preset_values(repo: Path, name: str = "lean-long") -> dict:
    """What a real apply of the preset to an empty git folder writes: setting and env name -> value, hook events."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        subprocess.run(["git", "init", "-q", tmp], check=True)
        subprocess.run([sys.executable, "-B", str(repo / "loadout/presets/presetGHM.py"), "apply", name, tmp],
                       capture_output=True, text=True, timeout=600)
        merged = {}
        for source in ("settings.json", "settings.local.json"):
            path = Path(tmp) / ".claude" / source
            if path.is_file():
                data = json.loads(path.read_text(encoding="utf-8-sig"))
                merged.update({k: v for k, v in data.items() if k not in ("env", "hooks", "permissions")})
                merged.update({k: v for k, v in data.get("env", {}).items()})
                merged.update({event: f"{len(groups)} hook group(s)" for event, groups in data.get("hooks", {}).items()})
                if data.get("permissions"):
                    merged["permissions"] = " ".join(f"{k} {len(v)}" for k, v in data["permissions"].items())
    return merged


def namers(repo: Path, names: list[str], keys: frozenset = frozenset()) -> dict:
    """Lever name -> the pieces (folders holding an install.py under loadout/) whose files name it. A settings key
    (in `keys`) counts only written as one, `"model":`: as a bare word, model and language are in half the pieces."""
    text_of: dict = {}
    for install in (repo / "loadout").rglob("install.py"):
        if "/evals/" in install.as_posix():
            continue
        folder = install.parent
        text_of[folder.name] = "\n".join(atlasGHM.read_text(f) for f in folder.iterdir() if f.suffix in (".py", ".json"))
    out = {}
    for name in names:
        word = re.compile(r'"' + re.escape(name) + r'"\s*:' if name in keys else
                          r"(?<![A-Za-z0-9_])" + re.escape(name) + r"(?![A-Za-z0-9_])")
        out[name] = sorted(piece for piece, text in text_of.items() if word.search(text))
    return out


def build(repo: Path, values: dict | None = None) -> str:
    rows = levers(repo)
    if not rows:
        raise SystemExit(f"no levers: run --fetch first ({LEVERS})")
    values = preset_values(repo) if values is None else values
    named = namers(repo, [r["name"] for r in rows], frozenset(r["name"] for r in rows if r["kind"] == "setting"))
    usage = atlasGHM.usage(repo)
    comps = atlasGHM.compare(usage, atlasGHM.void_labels(repo))
    proven, lead = atlasGHM.holding_stacks(repo), atlasGHM.lead_pieces(usage)
    stand = lambda piece: atlasGHM.standing({"name": piece}, comps, proven, lead)[0]  # noqa: E731
    groups: dict = {}
    for r in rows:
        r["value"], r["pieces"] = values.get(r["name"]), named[r["name"]]
        r["standing"] = sorted({stand(p) for p in r["pieces"]})
        groups.setdefault(r["group"], []).append(r)
    touched = [r for r in rows if r["value"] is not None or r["pieces"]]
    tested = [r for r in touched if set(r["standing"]) & {"receipt", "costs"}]
    lines = ["# The factor map: every Claude Code lever, and what GithubMaster does with it", "",
             f"Generated by `workshop/bench/factorsGHM.py` from `{LEVERS}` (Claude Code's docs), a real apply of lean-long,",
             "the pieces' own files and `workshop/bench/usage.txt`. Do not edit: run it again.", "",
             f"**Depth 0.** {len(rows)} levers. lean-long sets {sum(r['value'] is not None for r in rows)}; pieces name "
             f"{sum(bool(r['pieces']) for r in rows)}; {len(tested)} are touched by a piece with a bench result; "
             f"{len(rows) - len(touched)} are touched by nothing: the experiments not yet run.", "",
             "## Depth 1: the factor groups", "", "| group | levers | lean-long sets | a piece names | benched | untouched |",
             "|---|---|---|---|---|---|"]
    for group, mine in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        lines.append(f"| {group} | {len(mine)} | {sum(r['value'] is not None for r in mine)} | {sum(bool(r['pieces']) for r in mine)} | "
                     f"{sum(bool(set(r['standing']) & {'receipt', 'costs'}) for r in mine)} | "
                     f"{sum(r['value'] is None and not r['pieces'] for r in mine)} |")
    lines += ["", "## Depth 2: each lever", "",
              "Standing is the pieces' (atlas): receipt = a bench run below bare, costs = above, never = not run.", ""]
    for group, mine in sorted(groups.items()):
        lines += [f"### {group}", "", "| lever | lean-long | pieces that name it | standing | what |", "|---|---|---|---|---|"]
        for r in sorted((r for r in mine if r["value"] is not None or r["pieces"]), key=lambda r: r["name"]):
            value = "" if r["value"] is None else "`" + str(r["value"])[:40].replace("|", "/") + "`"
            lines.append(f"| `{r['name']}` | {value} | {', '.join(r['pieces'][:6])}{' ...' * (len(r['pieces']) > 6)} | "
                         f"{', '.join(r['standing'])} | {r['what'][:90].replace('|', '/')} |")
        rest = sorted(r["name"] for r in mine if r["value"] is None and not r["pieces"])
        untouched = f"Untouched ({len(rest)}): " + (", ".join(f"`{n}`" for n in rest) or "none")
        # under 1000 a line: Read cuts a line at 2000 (optometrist `wide`); Markdown joins them back into one paragraph
        lines += ["", *textwrap.wrap(untouched, 1000, break_long_words=False, break_on_hyphens=False), ""]
    return "\n".join(lines)


def selftest() -> int:
    """A made-up repo: a lever a piece names and the preset sets, one nothing touches; the doc rows parse."""
    bad, repo = [], Path(tempfile.mkdtemp())
    rows = parse("| [`effortLevel`](#effortlevel) | How hard Claude thinks | Model and output | Any file |\n",
                 "| `MAX_THINKING_TOKENS` | A [cap](x) on thinking |\n| `HTTPS_PROXY` | the proxy |\n",
                 "| `SessionStart` | When a session starts |\n")
    bad += ["the doc rows did not parse"] * ([r[2] for r in rows] != ["effortLevel", "MAX_THINKING_TOKENS", "HTTPS_PROXY", "SessionStart"])
    bad += ["a variable was put in the wrong group"] * (rows[1][1] != "env: model and effort" or rows[2][1] != "env: network and auth")
    bad += ["a link was left in a description"] * ("(x)" in rows[1][3])
    (repo / LEVERS).parent.mkdir(parents=True)
    (repo / LEVERS).write_text("kind\tgroup\tname\twhat\n" + "".join("\t".join(r) + "\n" for r in rows), encoding="utf-8")
    piece = repo / "loadout" / "kits" / "limit" / "think" / "think.cap"
    piece.mkdir(parents=True)
    (piece / "install.py").write_text('ENV = {"MAX_THINKING_TOKENS": "4000"}\nWORD = "effortLevel"\n', encoding="utf-8")
    page = build(repo, values={"MAX_THINKING_TOKENS": "4000", "SessionStart": "1 hook group(s)"})
    bad += ["a lever a piece names was not shown with it"] * ("| `MAX_THINKING_TOKENS` | `4000` | think.cap | never |" not in page)
    bad += ["a settings key named only as a word was counted"] * ("think.cap" in page.split("`effortLevel`")[1].split("\n")[0])
    bad += ["an untouched lever was not listed as untouched"] * ("Untouched (1): `HTTPS_PROXY`" not in page)
    bad += ["depth 0 miscounted"] * ("4 levers. lean-long sets 2; pieces name 1" not in page)
    for item in bad:
        print("  " + item)
    print("FACTORS FAILED" if bad else "FACTORS OK (doc rows parsed, a named lever, an untouched one, depth 0 counted)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] in (["--help"], ["-h"]):
        sys.exit(print(__doc__))
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    if "--fetch" in sys.argv:
        sys.exit(fetch(REPO))
    (REPO / OUT).write_text(build(REPO) + "\n", encoding="utf-8")
    print(f"wrote {OUT}")
