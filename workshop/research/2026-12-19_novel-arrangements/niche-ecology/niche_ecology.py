"""niche-ecology: GHM's pieces as species, the hook events they register as niches.

    python niche_ecology.py [repo]        # writes REPORT.md and ponds.html beside this script, prints the numbers

Species = one installer folder (loadout/{kits,checks,guards}/**/install.py). Niche = where it lives in a session:
a hook event plus one matcher token (PreToolUse:Bash, PreToolUse:* for no matcher, Stop, ...) or a git hook
(git:pre-commit). Niches are read from install.py text (selftest bodies cut out): settings_merge.kit dicts,
merge() hook dicts, start_hook() (SessionStart) and git_hook(). Read-only over the repo; also reads the
start-text ledger that cache.hookbytes writes (its ledger_path()), when it is there, for bytes per start.
Standard library only.
"""
from __future__ import annotations

import html
import json
import math
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict
from datetime import date, timedelta
from itertools import combinations
from pathlib import Path

T0 = time.time()
sys.dont_write_bytecode = True        # read-only over the repo: importing cache_hookbytes must not leave a .pyc there
HERE = Path(__file__).resolve().parent
REPO = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else next(p for p in HERE.parents if (p / "loadout").is_dir())
LOADOUT = REPO / "loadout"
sys.path.insert(0, str(LOADOUT / "kits" / "limit" / "cache" / "cache.hookbytes"))
from cache_hookbytes import ledger_path  # noqa: E402  (the start-text ledger's one home)

# Claude Code hook events. The first group is what GHM's own files name; the second is from the hook docs
# as remembered (not checked against a live Claude Code here), kept to show empty niches.
EVENTS_SEEN_IN_GHM = ["SessionStart", "UserPromptSubmit", "PreToolUse", "PostToolUse", "PostToolUseFailure",
                      "Stop", "SubagentStart", "SubagentStop", "PreCompact", "SessionEnd", "PreModelSwitch"]
EVENTS_FROM_DOCS = ["PermissionRequest", "Notification", "PostCompact", "StopFailure", "InstructionsLoaded",
                    "ConfigChange", "WorktreeCreate", "WorktreeRemove", "TeammateIdle", "TaskCompleted"]
EVENTS = EVENTS_SEEN_IN_GHM + EVENTS_FROM_DOCS
TOOL_EVENTS = {"PreToolUse", "PostToolUse", "PostToolUseFailure", "PermissionRequest"}
TOOLS = ["Bash", "Read", "Edit", "Write", "MultiEdit", "NotebookEdit", "Glob", "Grep", "WebFetch", "WebSearch",
         "Agent", "Task", "TodoWrite", "Skill", "PowerShell", "mcp__.*"]
EV_RE = "|".join(sorted(EVENTS, key=len, reverse=True))


def strip_selftest(text: str) -> str:
    """Cut `def selftest...` bodies: their fixture settings are not where the piece lives."""
    out, skip = [], False
    for line in text.splitlines():
        if re.match(r"def (selftest|_selftest|test_)\w*\(", line):
            skip = True
            continue
        if skip and re.match(r"(def |class |if __name__|[A-Za-z_]\w* *=)", line):
            skip = False
        if not skip:
            out.append(line)
    return "\n".join(out)


def matcher_tokens(m: str) -> list:
    m = (m or "").strip()
    if m in ("", "*", ".*"):
        return ["*"]
    return [t.strip() for t in m.split("|") if t.strip()]


def niches_of(text: str) -> tuple[set, set]:
    """(niches, events found only in a loose list). A quoted event followed by ':' and a string gives its
    matcher; followed by '[' the first "matcher" before "hooks" in the group; a variable counts as no matcher."""
    found, loose = set(), set()
    for m in re.finditer(r"[\"'](%s)[\"']\s*:\s*" % EV_RE, text):
        ev, rest = m.group(1), text[m.end():m.end() + 400]
        if rest[:1] in "\"'":
            mt = re.match(r"[\"']([^\"']*)[\"']", rest)
            toks = matcher_tokens(mt.group(1) if mt else "")
        elif rest[:1] == "[":
            head = rest.split("hooks", 1)[0]
            mt = re.search(r"[\"']matcher[\"']\s*:\s*f?[\"']([^\"']*)[\"']", head)
            toks = matcher_tokens(mt.group(1) if mt else "")
        else:
            toks = ["*"]
        for t in toks:
            found.add(f"{ev}:{t}" if ev in TOOL_EVENTS else ev)
    # events named in a tuple/list loop, e.g. for ev in ("SessionStart", "PreCompact")
    for m in re.finditer(r"[\"'](%s)[\"']\s*[,)\]]" % EV_RE, text):
        ev = m.group(1)
        if not any(n.split(":")[0] == ev for n in found):
            loose.add(ev)
            found.add(f"{ev}:*" if ev in TOOL_EVENTS else ev)
    if "start_hook(" in text:
        found.add("SessionStart")
    for m in re.finditer(r"git_hook\([^,]+,\s*[\"']([\w-]+)[\"']", text):
        found.add(f"git:{m.group(1)}")
    return found, loose


def git_births() -> tuple[dict, int]:
    """(path -> birth date, renames followed). Oldest commit first; a renamed install.py keeps its old path's
    birth, so a folder move does not make an old piece look young."""
    try:
        out = subprocess.run(["git", "-C", str(REPO), "log", "--reverse", "-M", "--format=@%ad", "--date=short",
                              "--name-status", "--", ":(glob)**/install.py"], capture_output=True, text=True,
                             timeout=90).stdout
    except Exception:
        return {}, 0
    born, date, moves = {}, None, 0
    for line in out.splitlines():
        if line.startswith("@"):
            date = line[1:]
            continue
        parts = line.split("\t")
        if len(parts) == 2 and parts[1] not in born:
            born[parts[1]] = date
        elif len(parts) == 3 and parts[0][:1] in "RC":
            born[parts[2]] = born.get(parts[1], date) if parts[0][0] == "R" else born.get(parts[2], date)
            moves += parts[0][0] == "R"
    return born, moves


def read_stacks() -> Counter:
    uses = Counter()
    for f in sorted((LOADOUT / "stacks").glob("*.txt")):
        seen = set()
        for line in f.read_text(errors="replace").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                seen.add(line.split()[0].rstrip("/"))
        for s in seen:
            uses[s] += 1
    return uses


def read_presets() -> Counter:
    uses = Counter()
    for f in (LOADOUT / "presets").rglob("*.json"):
        try:
            d = json.loads(f.read_text(errors="replace"))
        except Exception:
            continue
        if isinstance(d, dict) and isinstance(d.get("pieces"), list):
            for p in {str(x).split()[0] for x in d["pieces"] if str(x).strip()}:
                uses[p.split("/")[-1]] += 1
    return uses


def start_bytes_per_hook() -> dict:
    """From cache.hookbytes' start-text ledger: hook script -> the most bytes it added at one start."""
    best, path = {}, ledger_path()
    if path.is_file():
        for line in path.read_text(errors="replace").splitlines():
            parts = line.split("\t")
            if len(parts) >= 4 and parts[3].lstrip("-").isdigit():
                name = parts[2].split()[0]
                best[name] = max(best.get(name, 0), int(parts[3]))
    return best


def live_niches() -> dict:
    """Realized niches in this workspace: script name -> set of niches, from .claude/settings*.json
    (a cache.startpack line list stands in for its one SessionStart hook)."""
    live = defaultdict(set)
    for name in ("settings.json", "settings.local.json"):
        p = REPO / ".claude" / name
        try:
            hooks = json.loads(p.read_text()).get("hooks", {})
        except Exception:
            continue
        for ev, groups in hooks.items():
            for g in groups or []:
                for t in matcher_tokens(g.get("matcher", "")):
                    for h in g.get("hooks", []):
                        for s in re.findall(r"([\w.+-]+\.py)", h.get("command", "")):
                            live[s].add(f"{ev}:{t}" if ev in TOOL_EVENTS else ev)
    try:                                   # switchboard: one dispatcher per event; its slots are the real hooks
        slots = json.loads((REPO / ".claude" / "switchboard.json").read_text()).get("slots", [])
    except Exception:
        slots = []
    for s in slots:
        if s.get("mode", "on") == "off":
            continue
        ev = s.get("event", "")
        for t in matcher_tokens(s.get("matcher", "")):
            for sc in re.findall(r"([\w.+-]+\.py)", s.get("command", "")):
                live[sc].add(f"{ev}:{t}" if ev in TOOL_EVENTS else ev)
    pack = REPO / ".claude" / "startpack.txt"
    if pack.is_file():
        for line in pack.read_text(errors="replace").splitlines():
            if line.startswith("#"):
                continue
            for s in re.findall(r"([\w.+-]+\.py)", line):
                live[s].add("SessionStart")
    return live


def overlap(a: set, b: set) -> tuple[float, float]:
    """(Pianka, Jaccard) for two niche sets. With equal use of each niche Pianka is |A&B|/sqrt(|A||B|)."""
    if not a or not b:
        return 0.0, 0.0
    return len(a & b) / math.sqrt(len(a) * len(b)), len(a & b) / len(a | b)


def main() -> None:
    births, moves = git_births()
    stacks, presets, ledger, live = read_stacks(), read_presets(), start_bytes_per_hook(), live_niches()
    species = {}
    for inst in sorted(LOADOUT.glob("*/**/install.py")):
        rel = inst.parent.relative_to(LOADOUT).as_posix()
        if rel.split("/")[0] not in ("kits", "checks", "guards"):
            continue
        text = strip_selftest(inst.read_text(errors="replace"))
        # a family helper the installer imports (caveman.core -> ../cave_install.py) holds the wiring for it
        for mod in re.findall(r"^\s*(?:import|from)\s+(\w+)", text, re.M):
            for where in (inst.parent, inst.parent.parent):
                if (where / f"{mod}.py").is_file() and "install" in mod:
                    text += "\n" + strip_selftest((where / f"{mod}.py").read_text(errors="replace"))
                    break
        niches, loose = niches_of(text)
        scripts = {p.name for p in inst.parent.glob("*.py") if p.name != "install.py"}
        scripts |= set(re.findall(r"([\w.+-]+GHM\.py)", text))   # a GHM tool it wires as a start hook
        preys = set(re.findall(r"find_piece\(\s*[\"']([^\"']+)[\"']", text))
        name = inst.parent.name
        bytes_ = sum(v for k, v in ledger.items() if k in scripts)
        realized = set().union(*[live[s] for s in scripts if s in live]) if scripts & set(live) else set()
        species[rel] = dict(name=name, niches=niches, loose=loose, born=births.get(f"loadout/{rel}/install.py"),
                            stacks=stacks.get(rel, 0), presets=presets.get(name, 0), bytes=bytes_,
                            scripts=scripts, preys=preys, realized=realized)

    hooked = {k: v for k, v in species.items() if v["niches"]}
    pond = defaultdict(set)
    for k, v in hooked.items():
        for n in v["niches"]:
            pond[n].add(k)
    dated = sorted(v["born"] for v in species.values() if v["born"])
    q75 = dated[int(len(dated) * 0.75)] if dated else None
    median = dated[len(dated) // 2] if dated else None

    L = []   # report lines
    P = []   # printed summary

    def both(s=""):
        L.append(s)
        P.append(s)

    both(f"# niche-ecology: {len(species)} species, {len(hooked)} live in a hook niche, {len(pond)} niches occupied")
    L.append("")
    L.append(f"Read from loadout/**/install.py on {time.strftime('%Y-%m-%d')}; "
             f"git births for {sum(1 for v in species.values() if v['born'])} species "
             f"(first {dated[0] if dated else '?'}, median {median}, newest quarter from {q75}; {moves} renames followed); "
             f"start-byte ledger rows mapped for {sum(1 for v in species.values() if v['bytes'])} species.")
    L.append("")
    unhooked = [k for k, v in species.items() if not v["niches"]]
    both(f"Species with no hook niche (script-only or settings-only pieces): {len(unhooked)}")
    both(f"Species whose niche came only from a loose event list (less sure): "
         f"{sum(1 for v in hooked.values() if v['loose'])}")

    # --- event level
    ev_pop = Counter()
    for k, v in hooked.items():
        for e in {n.split(":")[0] for n in v["niches"]}:
            ev_pop[e] += 1
    L += ["", "## Ponds by event (species per event)", "", "| event | species |", "|---|---|"]
    for e in EVENTS + sorted(x for x in ev_pop if x not in EVENTS):
        L.append(f"| {e} | {ev_pop.get(e, 0)} |")
    P.append("Species per event: " + ", ".join(f"{e} {ev_pop[e]}" for e in sorted(ev_pop, key=lambda x: -ev_pop[x])))
    empty_ev = [e for e in EVENTS if not ev_pop.get(e)]
    L.append("")
    both(f"Empty event niches: {', '.join(empty_ev) or 'none'}")

    # --- crowded niches
    L += ["", "## Crowded niches (fine grain: event + one matcher token)", "",
          "| niche | species | founder (oldest) | newest | +wildcard dwellers |", "|---|---|---|---|---|"]
    crowd = sorted(pond.items(), key=lambda kv: -len(kv[1]))
    for n, ks in crowd[:25]:
        ages = sorted((species[k]["born"] or "?", species[k]["name"]) for k in ks)
        ev = n.split(":")[0]
        wild = len(pond.get(f"{ev}:*", set()) - ks) if ":" in n and not n.endswith(":*") else ""
        L.append(f"| {n} | {len(ks)} | {ages[0][1]} {ages[0][0]} | {ages[-1][1]} {ages[-1][0]} | {wild} |")
    P.append("Top niches: " + "; ".join(f"{n} {len(ks)}" for n, ks in crowd[:8]))
    L.append("")
    for e in ("PreToolUse", "PostToolUse"):
        ts = [t for t in TOOLS if not pond.get(f"{e}:{t}")]
        both(f"Empty tool niches under {e} (no species names the tool; wildcard dwellers there anyway: "
             f"{len(pond.get(e + ':*', ()))}): " + ", ".join(ts))

    # --- SessionStart growth: the start-load pain
    def week(d):
        dt = date.fromisoformat(d)
        return (dt - timedelta(days=dt.weekday())).isoformat()

    L += ["", "## Ponds filling up (species born per week, cumulative; week starts Monday)", ""]
    for ev in ("SessionStart", "Stop", "UserPromptSubmit", "PostToolUse:Bash", "PreToolUse:Bash"):
        by_week = Counter(week(species[k]["born"]) for k in pond.get(ev, ()) if species[k]["born"])
        run, curve = 0, []
        for w in sorted(by_week):
            run += by_week[w]
            curve.append(f"{w[5:]} +{by_week[w]}={run}")
        L.append(f"- {ev}: " + " | ".join(curve))
        P.append(f"Growth {ev}: " + " | ".join(curve))
    first_day = sum(1 for v in species.values() if v["born"] == dated[0]) if dated else 0
    L.append("")
    both(f"Born on the first day any install.py is in history ({dated[0] if dated else '?'}): {first_day} of {len(species)} "
         f"(older pieces are dated by that day)")

    # --- overlap
    keys = list(hooked)
    pairs = []
    for a, b in combinations(keys, 2):
        A, B = hooked[a]["niches"], hooked[b]["niches"]
        if A & B:
            pairs.append((*overlap(A, B), a, b))
    multi = [p for p in pairs if len(hooked[p[2]]["niches"]) >= 2 and len(hooked[p[3]]["niches"]) >= 2]
    total_pairs = len(keys) * (len(keys) - 1) // 2
    full = sum(1 for p in pairs if p[1] == 1.0)
    L.append("")
    both(f"Overlap: {len(pairs)} of {total_pairs} species pairs share a niche; {full} pairs have identical niche sets "
         f"(Jaccard 1); mean Pianka over sharing pairs {sum(p[0] for p in pairs) / max(1, len(pairs)):.2f}")
    guilds = defaultdict(list)
    for k, v in hooked.items():
        guilds[tuple(sorted(v["niches"]))].append(k)
    big_guilds = sorted(guilds.items(), key=lambda kv: -len(kv[1]))
    L += ["", "## Guilds (species with the exact same niche set: competitive exclusion says few survive)", ""]
    for nset, ks in big_guilds[:12]:
        if len(ks) < 2:
            break
        L.append(f"- **{' + '.join(nset)}** ({len(ks)}): " + ", ".join(species[k]["name"] for k in sorted(ks)))
    P.append("Biggest guilds: " + "; ".join(f"{'+'.join(n)} x{len(k)}" for n, k in big_guilds[:5]))
    L += ["", "## Closest competitors among multi-niche species (Pianka, then shared niches)", "",
          "| A | B | Pianka | Jaccard | shared |", "|---|---|---|---|---|"]
    for pk, jc, a, b in sorted(multi, key=lambda p: (-p[0], -len(hooked[p[2]]["niches"] & hooked[p[3]]["niches"])))[:20]:
        L.append(f"| {species[a]['name']} | {species[b]['name']} | {pk:.2f} | {jc:.2f} | "
                 f"{', '.join(sorted(hooked[a]['niches'] & hooked[b]['niches']))} |")

    # --- keystones
    nstacks = len(list((LOADOUT / "stacks").glob("*.txt")))
    ks_rank = sorted(species, key=lambda k: (-species[k]["stacks"], -species[k]["presets"]))
    L += ["", f"## Keystone species (in most of the {nstacks} stacks)", "",
          "| species | stacks | presets | niches | start bytes |", "|---|---|---|---|---|"]
    for k in ks_rank[:15]:
        v = species[k]
        L.append(f"| {k} | {v['stacks']} | {v['presets']} | {', '.join(sorted(v['niches'])) or '-'} | {v['bytes'] or ''} |")
    P.append(f"Keystones (of {nstacks} stacks): " + ", ".join(f"{species[k]['name']}({species[k]['stacks']})" for k in ks_rank[:6]))
    never = [k for k in species if not species[k]["stacks"] and not species[k]["presets"]]
    L.append("")
    both(f"Species in no stack and no preset (seed bank): {len(never)} of {len(species)}")
    never_hooked = [k for k in never if species[k]["niches"]]
    both(f"  of which hooked (would crowd a niche if planted): {len(never_hooked)}")

    # --- invasives
    # resident count of a niche the day before a species arrived
    def residents(n, k):
        b = species[k]["born"]
        return sum(1 for o in pond[n] if o != k and species[o]["born"] and b and species[o]["born"] < b)

    inv, pioneers = {}, defaultdict(list)
    for k, v in hooked.items():
        if not v["born"]:
            continue
        res = {n: residents(n, k) for n in v["niches"]}
        for n, r in res.items():
            if r == 0 and v["born"] > dated[0]:
                pioneers[k].append(n)
        if q75 and v["born"] >= q75 and max(res.values()) >= 10 and min(res.values()) >= 3:
            inv[k] = res
    L += ["", f"## Invasive species (born {q75} or later; every niche already held 3+, one held 10+; it opened no new ground)", ""]
    for k in sorted(inv, key=lambda k: -max(inv[k].values())):
        L.append(f"- {species[k]['name']} ({species[k]['born']}; stacks {species[k]['stacks']}): "
                 + ", ".join(f"{n} had {r}" for n, r in sorted(inv[k].items(), key=lambda x: -x[1])))
    young = sum(1 for v in hooked.values() if v["born"] and q75 and v["born"] >= q75)
    L.append("")
    both(f"Invasives: {len(inv)} of {young} young hooked species opened no new niche; "
         f"in a stack: {sum(1 for k in inv if species[k]['stacks'])}")
    L += ["", f"## Pioneers (first species into a niche after {dated[0] if dated else '?'})", ""]
    for k in sorted(pioneers, key=lambda k: species[k]["born"]):
        L.append(f"- {species[k]['name']} ({species[k]['born']}): {', '.join(sorted(pioneers[k]))}")
    L.append("")
    both(f"Pioneers: {len(pioneers)} species founded a niche after the first day")

    # --- food web (who installs whom)
    names = {v["name"]: k for k, v in species.items()}
    edges = [(k, names.get(p.split("/")[-1], p)) for k, v in species.items() for p in v["preys"]]
    eaten = Counter(b for _, b in edges)
    L += ["", f"## Food web: who installs whom (find_piece edges: {len(edges)})", ""]
    for b, c in eaten.most_common(12):
        eaters = sorted(species[a]["name"] for a, x in edges if x == b)
        L.append(f"- {b.split('/')[-1]} is pulled in by {c}: {', '.join(eaters[:8])}{' ...' if len(eaters) > 8 else ''}")
    L.append("")
    both(f"Food web: {len(edges)} install edges; {len(eaten)} species are pulled in by another")

    # --- fundamental vs realized (this workspace)
    hooked_live = {k: v for k, v in hooked.items() if v["realized"]}
    shrunk = [(k, v["niches"] - v["realized"]) for k, v in hooked_live.items() if v["niches"] - v["realized"]]
    grown = [(k, v["realized"] - v["niches"]) for k, v in hooked_live.items() if v["realized"] - v["niches"]]
    L += ["", f"## Fundamental vs realized niche in this workspace ({len(hooked_live)} species live here)", "",
          "Fundamental = what install.py declares; realized = where this folder's settings actually run its scripts.", ""]
    for k, d in shrunk[:20]:
        L.append(f"- {species[k]['name']} declared but not running in: {', '.join(sorted(d))}")
    for k, d in grown[:20]:
        L.append(f"- {species[k]['name']} running where its install.py did not say: {', '.join(sorted(d))}")
    L.append("")
    both(f"This workspace: {len(hooked_live)} hooked species live; {len(shrunk)} run in fewer niches than declared, "
         f"{len(grown)} in more")

    # --- bytes
    bytes_ranked = sorted(((v["bytes"], k) for k, v in species.items() if v["bytes"]), reverse=True)
    if bytes_ranked:
        L += ["", "## Start bytes per species (largest one start in the ledger)", ""]
        L += [f"- {species[k]['name']}: {b}" for b, k in bytes_ranked]
        L.append("")
        both("Start bytes (ledger): " + ", ".join(f"{species[k]['name']} {b}" for b, k in bytes_ranked[:8]))

    L += ["", f"_Run time {time.time() - T0:.1f}s._"]
    (HERE / "REPORT.md").write_text("\n".join(L) + "\n")
    write_html(species, pond)
    print("\n".join(P))
    print(f"wrote REPORT.md and ponds.html in {time.time() - T0:.1f}s")


def write_html(species, pond) -> None:
    dated = sorted(v["born"] for v in species.values() if v["born"])
    lo, hi = (dated[0], dated[-1]) if dated else ("", "")
    rank = {d: i for i, d in enumerate(dated)}
    order = sorted(pond.items(), key=lambda kv: (EVENTS.index(kv[0].split(":")[0]) if kv[0].split(":")[0] in EVENTS
                                                 else 99, -len(kv[1])))

    def color(d):
        if not d or not dated:
            return "#999"
        i = rank[d] / max(1, len(dated) - 1)
        return f"hsl({int(220 - 220 * i)},70%,45%)"      # old blue -> new red

    ponds = []
    for n, ks in order:
        size = int(120 + 46 * math.sqrt(len(ks)))
        chips = "".join(
            f'<span class="sp" style="background:{color(species[k]["born"])};'
            f'font-size:{10 + 2 * min(species[k]["stacks"], 6)}px;'
            f'{"outline:2px solid #fc0;" if species[k]["stacks"] >= 3 else ""}" '
            f'title="{html.escape(k)} | born {species[k]["born"]} | stacks {species[k]["stacks"]} | '
            f'niches {len(species[k]["niches"])} | start bytes {species[k]["bytes"]}">{html.escape(species[k]["name"])}</span>'
            for k in sorted(ks, key=lambda k: species[k]["born"] or "9"))
        ponds.append(f'<div class="pond" style="width:{size}px;min-height:{size}px">'
                     f'<b>{html.escape(n)}</b> <i>{len(ks)}</i><div>{chips}</div></div>')
    empty = [e for e in EVENTS if not any(n.split(":")[0] == e for n in pond)]
    dry = "".join(f'<div class="pond dry"><b>{html.escape(e)}</b> <i>0</i></div>' for e in empty)
    page = f"""<!doctype html><meta charset="utf-8"><title>GHM niche ecology</title>
<style>body{{font:13px sans-serif;background:#0b1d2a;color:#dde;margin:20px}}
.wrap{{display:flex;flex-wrap:wrap;gap:14px;align-items:flex-start}}
.pond{{background:radial-gradient(#1d5f86,#123a55);border-radius:40px;padding:18px;box-sizing:border-box;text-align:center}}
.pond i{{color:#9cf}} .dry{{background:#3a3326;color:#a98;width:110px;min-height:110px}}
.sp{{display:inline-block;margin:2px;padding:1px 5px;border-radius:8px;color:#fff;cursor:default}}</style>
<h1>GHM as an ecosystem: hook niches as ponds</h1>
<p>Each pond is a niche (hook event + matcher token). Each chip is a species (an installer folder).
Colour = birth in git: blue oldest ({lo}) to red newest ({hi}). Bigger text = in more stacks; gold ring = keystone (3+ stacks).
Brown ponds are events nobody uses. Hover a chip for details.</p>
<div class="wrap">{''.join(ponds)}{dry}</div>"""
    (HERE / "ponds.html").write_text(page)


if __name__ == "__main__":
    main()
