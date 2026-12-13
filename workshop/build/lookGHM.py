"""lookGHM.py: answer "what is this, what uses it, how do these two differ, what is missing" about GithubMaster's
pieces, stacks, presets, maps and recipes, from the files themselves. Reads only; writes nothing; no session, no tokens.

    python -B workshop/build/lookGHM.py catalog                    everything there is, counted, on one screen
    python -B workshop/build/lookGHM.py what <name>                a piece, stack, preset, map, recipe or skill: what it is,
                                                                   where it lives, what uses it, what proves it
    python -B workshop/build/lookGHM.py diff <a> <b>               two presets or stacks (or one of each): pieces only
                                                                   in one, arguments, limits, settings, steps that differ
    python -B workshop/build/lookGHM.py unused                     pieces no stack and no preset names: nobody can get
                                                                   them with one command
    python -B workshop/build/lookGHM.py map-check [<map>]          every wayfinder map (or one): broken ticket heads,
                                                                   blockers that are no ticket, blocker loops, closed
                                                                   tickets with no Resolution or no Decisions line
    python -B workshop/build/lookGHM.py recipe "<words>"           which recipe page fits, best first
    python -B workshop/build/lookGHM.py near "<what it would do>"   the pieces that already do something like it, best
                                                                   first: the find-before-build question asked in words,
                                                                   not names (makeGHM.py plan asks it of every line)
    python -B workshop/build/lookGHM.py --selftest

Why it exists: before building something new, a session has to know what is there and how the parts relate.
`workshop/maps/PIECES.md` names the stacks a piece is in, but not the presets; nothing compared two presets; nothing
said which pieces no one can install with one command; and a map's tickets were checked only by reading them all.
Its partner, makeGHM.py (same folder), makes the files; this one only looks.
Cost to a session: 0 bytes at start, no hooks. Not measured.
"""

from __future__ import annotations

import functools
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
GM = HERE.parents[1]
LOADOUT = GM / "loadout"
for folder in (LOADOUT, LOADOUT / "presets", HERE):
    sys.path.insert(0, str(folder))
import applyGHM  # noqa: E402      stacks_here, read_stack, installable
import makeGHM  # noqa: E402       tickets, frontier: one reader of ticket heads, not two
import presetGHM  # noqa: E402     presets
import settings_merge  # noqa: E402  find_piece
import flowGHM  # noqa: E402       flows: the saved workflow scripts

PIECES_MD = GM / "workshop" / "maps" / "PIECES.md"
STACKS_MD = GM / "workshop" / "bench" / "STACKS.md"
ASKED_MD = GM / "workshop" / "maps" / "ASKED.md"
WAYFINDER = GM / "workshop" / "vaults" / "wayfinder"
RECIPES = HERE / "recipes"
SKILLS = GM / ".claude" / "skills"


# ------------------------------------------------------------------ the parts, read once


def short(path: str) -> str:
    return path.rstrip("/").rsplit("/", 1)[-1]


def piece_rows() -> dict[str, dict]:
    """PIECES.md's table, keyed by the piece's path under loadout/: what it is, what it refuses to go without."""
    rows = {}
    if PIECES_MD.is_file():
        for line in PIECES_MD.read_text(encoding="utf-8").splitlines():
            cells = [c.strip() for c in re.split(r"(?<!\\)\|", line)[1:-1]]
            if len(cells) >= 3 and cells[0].startswith("`") and "/" in cells[0]:
                rows[cells[0].strip("`")] = {"what": cells[1], "needs": cells[2]}
    return rows


def all_pieces() -> list[str]:
    return list(_installable())


def stacks() -> dict[str, list[tuple[str, list]]]:
    return {name: applyGHM.read_stack(name) for name in applyGHM.stacks_here()}


@functools.lru_cache(maxsize=None)
def where(name: str) -> str | None:
    """A piece name as presets write it (`plugins.lean --off x`) -> its path under loadout/, or None."""
    try:
        return settings_merge.find_piece(name.split()[0], LOADOUT).relative_to(LOADOUT).as_posix()
    except LookupError:
        return None


@functools.lru_cache(maxsize=None)
def _installable() -> tuple:
    return tuple(applyGHM.installable())


def preset_pieces(preset: dict) -> list[tuple[str, list]]:
    out = []
    for entry in preset.get("pieces", []):
        words = str(entry).split()
        if words:
            out.append((where(words[0]) or words[0], words[1:]))
    return out


def preset_file(name: str) -> Path:
    return next((LOADOUT / "presets").rglob(f"{name}.json"))


def maps() -> list[str]:
    return sorted(p.parent.name for p in WAYFINDER.glob("*/MAP.md"))


def recipes() -> dict[str, dict]:
    out = {}
    for path in sorted(RECIPES.glob("*.md")):
        if path.name == "README.md":
            continue
        text = path.read_text(encoding="utf-8")
        title = text.splitlines()[0].lstrip("# ").strip()
        use = re.search(r"\*\*Use it:\*\*\s*(.+)", text)
        out[path.stem] = {"title": title, "use": use.group(1).strip() if use else "", "text": text, "path": path}
    return out


def asked(path: Path | None = None) -> list[dict]:
    """ASKED.md, the demand map: each of Max's asks (his exact words), where he said it, and what answers it."""
    path = path or ASKED_MD
    out = []
    if not path.is_file():
        return out
    for block in re.split(r"^## ", path.read_text(encoding="utf-8"), flags=re.M)[1:]:
        head, _, body = block.partition("\n")
        field = dict(re.findall(r"^- (\w+):[ \t]*(.*)$", body, re.M))
        out.append({"quote": head.strip().strip('"'), "kind": field.get("kind", ""), "answered": field.get("answered", ""),
                    "said": [x.strip() for x in field.get("said", "").split(";") if x.strip()],
                    "by": [x.strip() for x in field.get("by", "").split(";") if x.strip()],
                    "where": [x.strip() for x in field.get("where", "").split(";") if x.strip()],
                    "gap": field.get("gap", ""), "verified": field.get("verified", "")})
    return out


def answer_exists(name: str) -> bool:
    """One `by` entry of ASKED.md: a piece path, `preset x`, `recipe x`, `skill x`, `map <slug>/<NN>` or `file <path>`."""
    kind, _, rest = name.partition(" ")
    if kind == "preset":
        return rest in presetGHM.presets()
    if kind == "recipe":
        return rest in recipes()
    if kind == "skill":
        return rest in skills()
    if kind == "file":
        return (GM / rest).exists()
    if kind == "map":
        slug, _, nn = rest.partition("/")
        return any(p.name.startswith(f"{nn}-") for p in (WAYFINDER / slug).glob("*.md"))
    return name in all_pieces()


def where_exists(entry: str) -> bool:
    """One `where` entry of ASKED.md: `path.py::name`, where the file defines name."""
    m = re.fullmatch(r"`([^`:]+)::(\w+)`", entry)
    file = GM / m.group(1) if m else None
    return bool(file and file.is_file()) and re.search(
        rf"^\s*(def|class) {m.group(2)}\b", file.read_text(encoding="utf-8"), re.M) is not None


def asked_faults(path: Path | None = None) -> list[str]:
    """An ask whose words are not where `said` points, or whose answer does not exist, or a field out of its set."""
    bad = []
    for a in asked(path):
        for said in a["said"]:
            alt = re.search(r'\(as "(.+)"\)', said)
            file = GM / re.sub(r":\d+.*$", "", said).strip()
            words = " ".join((alt.group(1) if alt else a["quote"]).split())
            if not file.is_file() or words not in " ".join(file.read_text(encoding="utf-8", errors="replace").split()):
                bad.append(f'ASKED.md: "{a["quote"][:50]}" is not in {said[:90]}')
        bad += [f'ASKED.md: "{a["quote"][:50]}" names {b!r}, which does not exist' for b in a["by"] if not answer_exists(b)]
        bad += [f'ASKED.md: "{a["quote"][:50]}" points where to {w!r}, which does not exist'
                for w in a["where"] if not where_exists(w)]
        bad += [f'ASKED.md: "{a["quote"][:50]}" has kind {a["kind"]!r}'] * (a["kind"] not in ("wish", "ruling", "task", "question"))
        bad += [f'ASKED.md: "{a["quote"][:50]}" has answered {a["answered"]!r}'] * (a["answered"] not in ("yes", "partly", "no", "n/a"))
        bad += [f'ASKED.md: "{a["quote"][:50]}" is partly answered with no gap'] * (a["answered"] == "partly" and not a["gap"])
    return bad


def asked_for(name: str) -> list[dict]:
    """The asks a piece, preset, recipe or map ticket answers: why it exists, in Max's words."""
    return [a for a in asked() if any(b == name or b.endswith(" " + name) for b in a["by"])]


def skills() -> dict[str, str]:
    """The skills every session of this repo has (.claude/skills/<name>/SKILL.md), each with its description."""
    out = {}
    for path in sorted(SKILLS.glob("*/SKILL.md")):
        found = re.search(r"^description:\s*(.+)$", path.read_text(encoding="utf-8", errors="replace")[:3000], re.M)
        out[path.parent.name] = found.group(1).strip().strip('"') if found else ""
    return out


def users(piece: str, all_stacks=None, all_presets=None) -> tuple[list[str], list[str]]:
    """The stacks and the presets that name a piece (by its path under loadout/)."""
    all_stacks = stacks() if all_stacks is None else all_stacks
    all_presets = presetGHM.presets() if all_presets is None else all_presets
    in_stacks = [name for name, items in all_stacks.items() if any(path == piece for path, _ in items)]
    in_presets = [name for name, preset in all_presets.items() if any(path == piece for path, _ in preset_pieces(preset))]
    return in_stacks, in_presets


# ------------------------------------------------------------------ commands


def catalog() -> int:
    pieces, rows = all_pieces(), piece_rows()
    groups: dict[str, int] = {}
    for path in pieces:
        parts = path.split("/")
        key = "/".join(parts[:2]) if parts[0] == "kits" else parts[0]
        groups[key] = groups.get(key, 0) + 1
    found = presetGHM.presets()
    use = sorted(n for n in found if "use" in preset_file(n).relative_to(LOADOUT).parts)
    print(f"PIECES: {len(pieces)}  ({', '.join(f'{k} {v}' for k, v in sorted(groups.items()))})")
    print(f"  each, with what it is: workshop/maps/PIECES.md ({len(rows)} rows)")
    print(f"STACKS: {len(applyGHM.stacks_here())}  ({', '.join(applyGHM.stacks_here())})")
    print(f"PRESETS: {len(found)}  in use/ {len(use)} ({', '.join(use)}); experiments {len(found) - len(use)}")
    print(f"MAPS: {len(maps())}")
    for slug in maps():
        known = makeGHM.tickets(slug)
        ready = makeGHM.frontier(slug, show=False)
        closed = sum(map(makeGHM.is_closed, known.values()))
        print(f"  {slug}: {len(known)} tickets, {closed} closed, ready now: {', '.join(ready) or 'none'}")
    print(f"RECIPES: {len(recipes())}  (workshop/build/recipes/README.md)")
    print(f"SKILLS: {len(skills())}  ({', '.join(skills())})")
    print(f"WORKFLOWS: {len(flowGHM.flows())}  ({', '.join(flowGHM.flows())}; check one: flowGHM.py check <name>)")
    print("Next: lookGHM.py what <name> | makeGHM.py (to make something)")
    return 0


def what(name: str) -> int:
    hits = 0
    rows, all_stacks, all_presets = piece_rows(), stacks(), presetGHM.presets()
    path = where(name)                                   # a bare name or a path: find_piece reads its last part
    if path and path in all_pieces():
        hits += 1
        row = rows.get(path, {})
        in_stacks, in_presets = users(path, all_stacks, all_presets)
        files = sorted(p.name for p in (LOADOUT / path).iterdir() if p.is_file() and p.suffix == ".py")
        proven = [line for line in STACKS_MD.read_text(encoding="utf-8").splitlines()
                  if line.startswith(f"| **{short(path)}** |")] if STACKS_MD.is_file() else []
        print(f"PIECE {short(path)}  loadout/{path}/  ({', '.join(files)})")
        print(f"  what: {row.get('what') or '(no PIECES.md row: run benchGHM.py --map)'}")
        if row.get("needs"):
            print(f"  refuses to go without: {row['needs']}")
        print(f"  in stacks: {', '.join(in_stacks) or 'none'}")
        print(f"  in presets: {', '.join(in_presets) or 'none'}")
        if proven:
            cells = [c.strip() for c in proven[0].split("|")[2:-1]]
            print(f"  bench pairs (STACKS.md): {cells.count('✓')} pass, {len(cells) - cells.count('✓')} refuse or fail")
        for a in asked_for(path):
            print(f'  asked for (Max, ASKED.md): "{a["quote"][:110]}"' + (f"  gap: {a['gap'][:90]}" if a["gap"] else ""))
        print(f"  install: python -B loadout/{path}/install.py <repo>")
    if name in all_stacks:
        hits += 1
        head = [line[1:].strip() for line in (applyGHM.STACKS / f"{name}.txt").read_text(encoding="utf-8").splitlines()
                if line.startswith("#")]
        print(f"STACK {name}  loadout/stacks/{name}.txt  ({len(all_stacks[name])} pieces)")
        print("  for: " + " ".join(head)[:400])
        for path, args in all_stacks[name]:
            print(f"    {short(path)} {' '.join(args)}".rstrip())
        print(f"  apply: python -B loadout/applyGHM.py <repo> {name}")
    if name in all_presets:
        hits += 1
        preset, file = all_presets[name], preset_file(name)
        print(f"PRESET {name}  {file.relative_to(GM).as_posix()}")
        print(f"  for: {str(preset.get('for', ''))[:400]}")
        print(f"  pieces ({len(preset.get('pieces', []))}): " + ", ".join(short(p) for p, _ in preset_pieces(preset)))
        print(f"  limits (env): {', '.join(preset.get('env', {})) or 'none'}")
        print(f"  measured: {str(preset.get('measured', '')).strip()[:300] or 'empty'}")
        for a in asked_for(f"preset {name}"):
            print(f'  asked for (Max, ASKED.md): "{a["quote"][:110]}"' + (f"  gap: {a['gap'][:90]}" if a["gap"] else ""))
        print(f"  apply: python -B loadout/presets/presetGHM.py apply {name} <repo>   (see it first: show {name})")
    if name in maps():
        hits += 1
        known = makeGHM.tickets(name)
        print(f"MAP {name}  workshop/vaults/wayfinder/{name}/MAP.md  ({len(known)} tickets)")
        print(f"  ready now: {', '.join(makeGHM.frontier(name, show=False)) or 'none'}")
        print(f"  all tickets: python -B workshop/build/makeGHM.py frontier {name}")
    saved = flowGHM.flows()
    if name in saved:
        hits += 1
        flow = saved[name]
        print(f"WORKFLOW {name}  {flow['path'].relative_to(GM).as_posix()}  ({' > '.join(flow['phases'])})")
        print(f"  {flow['description']}\n  use it: {flow['when']}")
        print(f"  check: python -B workshop/build/flowGHM.py check {name} --args '<json>'   run: the Workflow tool, name {name}")
    found = recipes()
    if name in found:
        hits += 1
        print(f"RECIPE {name}  workshop/build/recipes/{name}.md\n  {found[name]['title']}\n  use it: {found[name]['use']}")
    known_skills = skills()
    if name in known_skills:
        hits += 1
        print(f"SKILL {name}  .claude/skills/{name}/SKILL.md\n  {known_skills[name][:400]}")
    if not hits:
        near = sorted({short(p) for p in all_pieces()} | set(all_stacks) | set(all_presets) | set(maps()) | set(found)
                      | set(known_skills))
        close = [n for n in near if name.lower() in n.lower()][:12]
        print(f"nothing named {name!r}." + (f" Names holding it: {', '.join(close)}" if close else
              " Search by words: fractal.py find \"<words>\", or lookGHM.py recipe \"<words>\""))
        return 1
    return 0


def parts_of(name: str) -> tuple[str, dict[str, list], dict]:
    """A preset or a stack as {piece path: arguments} and its other levers ({"env X": v, "settings Y": v, "step": [...]}).
    A name that is both is read as the preset."""
    found = presetGHM.presets()
    if name in found:
        preset = found[name]
        levers = {f"env {k}": v for k, v in preset.get("env", {}).items()}
        levers |= {f"settings {k}": v for k, v in preset.get("settings", {}).items()}
        levers["steps"] = preset.get("workflow", [])
        return "preset", dict(preset_pieces(preset)), levers
    if name in applyGHM.stacks_here():
        return "stack", dict(applyGHM.read_stack(name)), {}
    raise SystemExit(f"REFUSED: {name!r} is no preset and no stack. The list: lookGHM.py catalog")


def diff(a: str, b: str) -> int:
    kind_a, pieces_a, env_a = parts_of(a)
    kind_b, pieces_b, env_b = parts_of(b)
    only_a = [p for p in pieces_a if p not in pieces_b]
    only_b = [p for p in pieces_b if p not in pieces_a]
    args = [p for p in pieces_a if p in pieces_b and pieces_a[p] != pieces_b[p]]
    env = sorted(k for k in set(env_a) | set(env_b) if env_a.get(k) != env_b.get(k))
    print(f"{kind_a} {a} ({len(pieces_a)} pieces) against {kind_b} {b} ({len(pieces_b)} pieces); "
          f"{len(set(pieces_a) & set(pieces_b))} shared")
    print(f"  only in {a}: " + (", ".join(short(p) for p in only_a) or "none"))
    print(f"  only in {b}: " + (", ".join(short(p) for p in only_b) or "none"))
    for p in args:
        print(f"  {short(p)}: {a} gives {' '.join(pieces_a[p]) or '(nothing)'}; {b} gives {' '.join(pieces_b[p]) or '(nothing)'}")
    for k in env:
        if k == "steps":
            one, two = env_a.get(k, []), env_b.get(k, [])
            print(f"  steps: {sum(x != y for x, y in zip(one, two)) + abs(len(one) - len(two))} of "
                  f"{max(len(one), len(two))} lines differ (presetGHM.py show <name> prints them)")
        else:
            print(f"  {k}: {a} {env_a.get(k, '(unset)')}; {b} {env_b.get(k, '(unset)')}")
    if not (only_a or only_b or args or env):
        print("  the same pieces, arguments and limits")
    return 0


def unused() -> list[str]:
    all_stacks, all_presets = stacks(), presetGHM.presets()
    named = {p for items in all_stacks.values() for p, _ in items}
    named |= {p for preset in all_presets.values() for p, _ in preset_pieces(preset)}
    return [p for p in all_pieces() if p not in named and not p.startswith("starts/")]


def show_unused() -> int:
    lone, rows = unused(), piece_rows()
    print(f"{len(lone)} pieces no stack and no preset names (each still installs alone with its install.py):")
    for p in lone:
        print(f"  {p:<52} {rows.get(p, {}).get('what', '')[:90]}")
    print("To make one reachable: add its name to a stack (loadout/stacks/<name>.txt) or a preset's `pieces`.")
    return 0


def map_faults(slug: str) -> tuple[list[str], list[str]]:
    """(faults, notes) of one map. A fault breaks frontier: a blocker that is no ticket, a blocker loop. A note makes
    the map harder to read but breaks nothing: a closed ticket whose answer is under no Resolution or Results heading,
    or that MAP.md's Decisions does not link; tickets sharing a number; a status word frontier does not read; a page
    with no head lines."""
    known = makeGHM.tickets(slug)
    map_text = (makeGHM.ROOT / "workshop" / "vaults" / "wayfinder" / slug / "MAP.md").read_text(encoding="utf-8")
    by_number: dict[int, list] = {}
    for stem, t in known.items():
        by_number.setdefault(t["number"], []).append(stem)
    faults, notes = [], []
    for stem, t in known.items():
        if "status" not in t:
            notes.append(f"{stem}: no type/status/blocked-by head lines, so frontier never lists it")
            continue
        status = t["status"].lower()
        if not status.startswith(("open", "claimed", *makeGHM.CLOSED_WORDS)):
            notes.append(f"{stem}: status {t['status'][:28]!r}: frontier reads only open / claimed by <who> / closed / done")
        faults += [f"{stem}: blocked by {b:02d}, which is no ticket" for b in makeGHM.blockers(t) if b not in by_number]
        if makeGHM.is_closed(t):
            text = t["path"].read_text(encoding="utf-8")
            notes += [f"{stem}: closed, but no ## Resolution (or ## Results) holds its answer"] * (
                not re.search(r"^## (Resolution|Results?)\b", text, re.M))
            notes += [f"{stem}: closed, but MAP.md's Decisions has no line linking {t['path'].name}"] * (
                f"({t['path'].name})" not in map_text)
    notes += [f"number {n:02d} is shared by {len(group)} tickets ({', '.join(group)}): `blocked-by: {n:02d}` waits "
              "for all of them" for n, group in sorted(by_number.items()) if len(group) > 1]
    graph = {n: {b for stem in group for b in makeGHM.blockers(known[stem]) if b in by_number}
             for n, group in by_number.items()}
    seen: set[int] = set()

    def loop(n: int, trail: tuple) -> tuple | None:
        if n in trail:
            return trail[trail.index(n):] + (n,)
        if n in seen:
            return None
        seen.add(n)
        for b in sorted(graph[n]):
            found = loop(b, trail + (n,))
            if found:
                return found
        return None

    for n in sorted(graph):
        found = loop(n, ())
        if found:
            faults.append("blocker loop: " + " waits on ".join(f"{x:02d}" for x in found))
            break
    return faults, notes


def map_check(slug: str | None = None) -> int:
    total = 0
    for name in [slug] if slug else maps():
        faults, notes = map_faults(name)
        total += len(faults)
        print(f"MAP {name}: " + (f"{len(faults)} faults" if faults else "no faults") + f", {len(notes)} notes")
        for item in faults:
            print("  FAULT " + item)
        for item in notes:
            print("  note  " + item)
    return 1 if total else 0


def recipe(words: str) -> int:
    filler = {"the", "that", "and", "for", "with", "this", "from", "are", "was", "what", "how", "who", "which", "into",
              "its", "you", "your", "not", "but", "one", "all", "can", "will", "has", "have", "when", "then", "than"}
    want = [w for w in re.findall(r"[a-z0-9]+", words.lower()) if len(w) > 2 and w not in filler]   # "the" made long pages win
    scored = []
    for stem, r in recipes().items():
        head, body = (r["title"] + " " + r["use"] + " " + stem).lower(), r["text"].lower()
        score = sum(3 * head.count(w) + body.count(w) for w in want)
        if score:
            scored.append((score, stem, r))
    for score, stem, r in sorted(scored, reverse=True)[:4]:
        print(f"{stem:<24} {r['title']}\n{'':<24} use it: {r['use'][:150]}")
    if not scored:
        print("no recipe mentions those words. The index: workshop/build/recipes/README.md")
        return 1
    return 0


QUIET = set("that this with have from they them their what when your just than then into been were will would could "
            "should about over more most very also even only once each every some does done made make makes said says "
            "session sessions piece pieces file files tool tools hook hooks owner told".split())


def stems(text: str) -> set[str]:
    """The words of a text that carry meaning, cut to five letters, so skill and skills, draft and drafted meet."""
    return {w[:5] for w in re.findall(r"[a-z]{4,}", text.lower()) if w not in QUIET}


def near_rows(words: str, top: int = 6, skip: str = "") -> list[tuple[int, str, str]]:
    """(score, piece path, what it is) for the pieces whose name, map row and docstring share the most meaning with
    `words`. The name counts three times, the map row twice, the docstring's first paragraph once."""
    want, rows, out = stems(words), piece_rows(), []
    for path in all_pieces():
        if short(path) == skip:
            continue
        what = rows.get(path, {}).get("what", "")
        try:
            doc = (LOADOUT / path / "install.py").read_text(encoding="utf-8", errors="replace").split("\n\n")[0]
        except OSError:
            doc = ""
        score = (3 * len(want & stems(" ".join(re.split(r"[./_-]", "/".join(path.split("/")[-2:])))))
                 + 2 * len(want & stems(what)) + len(want & stems(doc)))
        if score >= 3:
            out.append((score, path, what or doc.strip('" \n').splitlines()[0][:160]))
    return sorted(out, key=lambda row: (-row[0], row[1]))[:top]


def near(words: str) -> int:
    found = near_rows(words)
    for score, path, what in found:
        print(f"{score:>3}  {path}\n     {what[:170]}")
    if not found:
        print("nothing near: no piece shares enough words with that. Still try lookGHM.py catalog before building.")
    return 0


# ------------------------------------------------------------------ main and selftest


def main(args: list[str]) -> int:
    commands = {"catalog": (0, catalog), "what": (1, what), "diff": (2, diff), "unused": (0, show_unused),
                "recipe": (1, recipe), "near": (1, near), "map-check": (None, map_check)}
    if not args or args[0] in ("-h", "--help", "help"):
        print(__doc__.split("\n\n")[1])
        return 0
    if args[0] == "--selftest":
        return selftest()
    if args[0] not in commands:
        raise SystemExit(f"REFUSED: no command {args[0]!r}. Run lookGHM.py alone for the list.")
    count, run = commands[args[0]]
    if count is not None and len(args) - 1 != count:
        raise SystemExit(f"REFUSED: {args[0]} takes {count} argument(s).")
    if count is None and len(args) > 2:
        raise SystemExit(f"REFUSED: {args[0]} takes at most one map.")
    return run(*args[1:])


def selftest() -> int:
    """On the real repo, held to what must be true of it, and on a temp map built with makeGHM for map-check."""
    import contextlib
    import io
    import shutil
    import tempfile
    bad = []
    quiet = contextlib.redirect_stdout(io.StringIO())
    all_stacks, all_presets = stacks(), presetGHM.presets()
    # every piece a stack names says it is in that stack; same for presets
    for name, items in all_stacks.items():
        for path, _ in items[:3]:
            bad += [f"what {short(path)} does not list stack {name}"] * (name not in users(path, all_stacks, all_presets)[0])
    for name, preset in list(all_presets.items())[:6]:
        for path, _ in preset_pieces(preset)[:3]:
            bad += [f"what {short(path)} does not list preset {name}"] * (name not in users(path, all_stacks, all_presets)[1])
    lone = unused()
    bad += [f"unused names {p}, which a stack or preset names" for p in lone if any(users(p, all_stacks, all_presets))]
    bad += ["unused lists a start"] * any(p.startswith("starts/") for p in lone)
    # diff of a thing with itself is empty; diff finds a planted difference
    some = sorted(all_presets)[0]
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        diff(some, some)
    bad += ["diff of a preset with itself found differences"] * ("the same pieces" not in said.getvalue())
    if "lean-long" in all_presets and "lean-short" in all_presets:
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            diff("lean-long", "lean-short")
        bad += ["diff lean-long lean-short did not find the cache difference"] * (
            "settings promptCacheTtl: lean-long 1h; lean-short 5m" not in said.getvalue())
    with quiet:
        bad += ["what found nothing for a real piece"] * (what(short(all_pieces()[-1])) != 0)
        bad += ["what found something for nonsense"] * (what("zz-no-such-thing-zz") == 0)
        bad += ["what found nothing for a real stack"] * (what(applyGHM.stacks_here()[0]) != 0)
        bad += ["catalog failed"] * (catalog() != 0)
        bad += ["what found nothing for a real skill"] * bool(skills() and what(sorted(skills())[0]) != 0)
    bad += asked_faults()
    bad += ["ASKED.md gave no asks"] * (not asked())
    bad += ["no ask names dupes.graph, the rebuild guard"] * (not asked_for("guards/dupes/dupes.graph"))
    fake = Path(tempfile.mkdtemp()) / "ASKED.md"
    fake.write_text('## "words Max never said anywhere"\n\n- said: loadout/practices/README.md:1\n- kind: wish\n'
                    '- answered: partly\n- by: guards/nothing/nothing.here; preset lean-lang\n'
                    '- where: `workshop/build/lookGHM.py::no_such_function`; `workshop/build/lookGHM.py::asked`\n', encoding="utf-8")
    caught = asked_faults(fake)
    bad += [f"asked_faults missed a false quote, a missing piece, a missing function or a gapless partly: {caught}"] * (
        len(caught) != 4)
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        recipe("handoff that survives the session")
    bad += ["recipe search did not put handoff-note first"] * (not said.getvalue().startswith("handoff-note"))
    # map-check on a temp map: clean, then broken four ways
    real, makeGHM.ROOT = makeGHM.ROOT, Path(tempfile.mkdtemp())
    try:
        vault = makeGHM.ROOT / "workshop" / "vaults" / "wayfinder"
        vault.mkdir(parents=True)
        with contextlib.redirect_stdout(io.StringIO()):
            makeGHM.main(["map", "t", "x"])
            makeGHM.main(["ticket", "t", "a", "?"])
            makeGHM.main(["ticket", "t", "b", "?", "--blocked-by", "1"])
        faults, notes = map_faults("t")
        bad += ["map-check faulted a clean map: " + "; ".join(faults + notes)] * bool(faults or notes)
        one, two = vault / "t" / "01-a.md", vault / "t" / "02-b.md"
        one.write_text(one.read_text().replace("blocked-by: none", "blocked-by: 2").replace("status: open", "status: closed"))
        (vault / "t" / "02-dup.md").write_text("type: task\nstatus: open\nblocked-by: 7\n")
        (vault / "t" / "03-page.md").write_text("# 03 a page\n")
        faults, notes = map(" ".join, map_faults("t"))
        bad += ["map-check missed a blocker loop"] * ("loop" not in faults)
        bad += ["map-check did not note a closed ticket with no Resolution"] * ("no ## Resolution" not in notes)
        bad += ["map-check did not note a closed ticket with no Decisions line"] * ("Decisions" not in notes)
        bad += ["map-check missed a blocker that is no ticket"] * ("blocked by 07" not in faults)
        bad += ["map-check did not note two tickets on one number"] * ("shared by 2" not in notes)
        bad += ["map-check did not note a page with no head"] * ("03-page" not in notes)
        two.write_text(two.read_text().replace("status: open", "status: someday"))
        bad += ["map-check did not note a status word frontier cannot read"] * ("someday" not in " ".join(map_faults("t")[1]))
    finally:
        shutil.rmtree(makeGHM.ROOT, ignore_errors=True)
        makeGHM.ROOT = real
    # near: the overlaps a session found only after building (2026-12-02) are found from words alone
    for words, want in (("keep one goal for the session through a compaction", "kits/limit/goal/goal.line"),
                        ("replay the shell commands that succeeded as a script", "kits/remember/recipe/recipe.bash")):
        found = [path for _, path, _ in near_rows(words, 3)]
        bad += [f"near did not find {short(want)} for {words!r}: {found}"] * (want not in found)
    bad += ["near skipped nothing"] * any(short(p) == "goal.line" for _, p, _ in near_rows("goal line", 6, skip="goal.line"))
    bad += ["near found something for nothing"] * bool(near_rows("zzzz qqqq"))
    for item in bad:
        print("  " + item)
    print("LOOKGHM FAILED" if bad else "LOOKGHM OK (catalog, what, diff, unused, map-check, recipe, near)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
