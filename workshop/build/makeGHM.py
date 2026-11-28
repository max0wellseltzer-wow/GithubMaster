"""makeGHM.py: start a new piece, stack, preset, map or ticket from a template, then print the exact steps that finish it.
Writes only the one new file (or folder) it is asked for, refuses to overwrite anything, and needs no session or tokens.

    python -B workshop/build/makeGHM.py                                   what can be made, one command each
    python -B workshop/build/makeGHM.py steps <kind>                      the checklist: piece stack preset map ticket promote workflow
    python -B workshop/build/makeGHM.py piece kits/<group>/<thing>/<thing>.<variant> "<what it does, one sentence>"
    python -B workshop/build/makeGHM.py piece guards/<thing>/<thing>.<variant> "<...>"     (or checks/...)
    python -B workshop/build/makeGHM.py stack <name> "<pick it when ...>"
    python -B workshop/build/makeGHM.py preset <name> "<for ...>" [--family drafts] [--from <preset>]
    python -B workshop/build/makeGHM.py map <slug> "<where the map ends>"
    python -B workshop/build/makeGHM.py ticket <map> <slug> "<question>" [--type research] [--blocked-by 1,2]
    python -B workshop/build/makeGHM.py frontier <map>                    the open tickets whose blockers are all closed
    python -B workshop/build/makeGHM.py close <map> <NN> "<one-line decision>"
    python -B workshop/build/makeGHM.py check-preset <preset>             lint one preset before it is benched
    python -B workshop/build/makeGHM.py --selftest

Why it exists: before it, every new piece, stack, preset and map was copied by hand from an old one, the steps that
finish each (selftest, map, bench, README row) lived only in the heads of past sessions, and wayfinder frontiers were
worked out by reading every ticket. The recipes beside it (recipes/README.md) say when to make which.

A new piece is made so the gate REFUSES it until it is filled in: its install() raises "TODO", so its --selftest
fails, so config/checks.txt fails. Nothing half-made can be committed by accident.
Cost to a session: 0 bytes at start, no hooks. Not measured (it saves the copying, not tokens a bench sees).
"""

from __future__ import annotations

import datetime
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
GM = HERE.parents[1]                                  # the GithubMaster checkout
TEMPLATES = HERE / "templates"
sys.path.insert(0, str(GM / "loadout"))
import settings_merge  # noqa: E402   find_piece: one piece by its name, at any depth

KINDS = ("kits", "guards", "checks")
TICKET_TYPES = ("research", "prototype", "grilling", "task", "brief", "experiment", "spec")
PRESET_KEYS = ("name", "for", "pieces", "env", "settings", "judged", "workflow", "outside", "leaves_out", "measured")
PRESET_NEEDS = ("name", "for", "pieces", "env", "workflow", "leaves_out")     # presetGHM --selftest needs these too
WORKFLOW_MAX = 900                                    # bytes of steps fractal.base shows at start (presetGHM.py)
TODO = "TODO"


def today() -> str:
    return datetime.date.today().isoformat()


def fill(template: str, **values) -> str:
    text = (TEMPLATES / template).read_text(encoding="utf-8")
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    return text


def write_new(path: Path, text: str) -> None:
    if path.exists():
        raise SystemExit(f"REFUSED: {path} exists. makeGHM never overwrites; pick another name or edit that file.")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"made {path.relative_to(ROOT).as_posix()}")


# ------------------------------------------------------------------ steps (the checklists)

STEPS = {
    "piece": """A NEW PIECE, finished (run every command from the GithubMaster folder):
  1. Open the install.py just made. Fill every TODO: the docstring (what, why, cost per session, measured or
     "not measured"), install(repo), selftest(). Copy moves from a real piece:
       smallest:   loadout/kits/find/reads/reads.fence/install.py
       options:    loadout/kits/limit/skills/skills.lang/install.py
     Use loadout/settings_merge.py (merge, env, plugins, check, start_hook...), never write settings by hand.
     Hooks: standard library only. A program it needs (rtk, graphify) is NOT shipped: a row in loadout/README.md,
     and the piece refuses without it.
  2. python -B <piece folder>/install.py --selftest              must print OK and exit 0
  3. python -B workshop/bench/checkupGHM.py                        29 checks, ~2 s, must print no fault
  4. python -B workshop/bench/benchGHM.py --map                    rebuilds workshop/maps/PIECES.md from your docstring
  5. python -B workshop/bench/benchGHM.py --stack <piece> <a piece it will sit beside>     proves the pair
     If install.py needs arguments, add them to ARGS in workshop/bench/benchGHM.py.
  6. Put it in a stack (makeGHM.py steps stack) or a preset (makeGHM.py steps preset) so someone can get it.
  7. python -S -B loadout/checks/gate/gate.base/check_gate.py --run      the commit gate; then commit.""",
    "stack": """A NEW STACK, finished:
  1. Open loadout/stacks/<name>.txt. Keep the # lines: applyGHM.py shows them as what the stack is for.
     One piece a line, a name then its arguments. `stack <other>` pulls in another stack's pieces first.
     Names: python -B loadout/applyGHM.py   or   workshop/maps/PIECES.md
  2. python -B workshop/bench/benchGHM.py --stacks                 every stack file is proven; writes STACKS.md
     (checkup's `proof` check needs your **stack <name>** row there; the bench writes it, never by hand)
  3. python -B workshop/bench/checkupGHM.py                        no fault
  4. Add one row to the Stack table in README.md ("| `<name>` | <pick it when> |").
  5. python -B loadout/applyGHM.py <a throwaway repo> <name>       see it install for real
  6. The gate, then commit.""",
    "preset": """A NEW PRESET, finished. A preset is a whole way of working: pieces + limits (env) + steps, measured together.
  1. Open the .json just made. Fill `for` (the situation, in Max's words where he gave them), `pieces`, `env`,
     `workflow` (the steps a session follows; at most 900 bytes, shown at every start), `leaves_out` (what it
     does not do), `outside` (plugin:/hand: needs, each with a `how`).
  2. python -B workshop/build/makeGHM.py check-preset <name>        lint: names, pieces, sizes, TODOs
  3. python -B loadout/presets/presetGHM.py show <name>
  4. python -B loadout/presets/presetGHM.py --selftest
  5. Measure it against bare (recipes/bench-arms.md):
     python -B workshop/bench/benchGHM.py --exam <repo> --questions <FILE> --arm bare --arm <name>
     python -B workshop/bench/armsGHM.py <sheet>                    ranks the arms; a cheap WRONG run is a loss
  6. It stays in experiments/ until a bench row shows it pays. Then: makeGHM.py steps promote""",
    "promote": """MOVE A PRESET FROM experiments/ TO use/ (only with a bench row that shows it pays in its situation):
  1. git mv loadout/presets/experiments/<family>/<name>.json loadout/presets/use/<name>.json
  2. Write the bench numbers into its `measured` (which sheet, which arms, cost against bare, all runs RIGHT).
  3. Add its row to README.md's "Situation | Preset | Why" table: | <situation> | `<name>` | <its for + the number> |
  4. python -B workshop/build/makeGHM.py check-preset <name>         a use/ preset must have a README row
  5. python -B loadout/presets/presetGHM.py --selftest; the gate; commit.""",
    "map": """A NEW WAYFINDER MAP (a question too big for one session, charted as tickets toward a preset or a decision):
  1. Open workshop/vaults/wayfinder/<slug>/MAP.md. Write the Destination: what is true when the map is done.
  2. Cut the work into tickets, one question each:  makeGHM.py ticket <slug> <ticket-slug> "<question>" --type <t>
     Types: research (read and report), prototype (build to learn), grilling (ask Max, record his words),
     task (do it), brief (instructions for another session), experiment (bench arms), spec (cards to build).
  3. makeGHM.py frontier <slug>           what can be worked now. Claim one: set its status to `claimed by <you>`.
  4. Answer under `## Resolution`, then  makeGHM.py close <slug> <NN> "<one-line decision>"
  5. Finished: the map's preset goes into loadout/presets/, and the map moves beside it (Max, 2026-11-22).""",
    "ticket": """A NEW TICKET: open the file, write the Question sharply (one question; what would answer it).
  Keep the three top lines (type/status/blocked-by) exactly: frontier and close read them.
  Work it only when makeGHM.py frontier <map> lists it. Claim it first: status: claimed by <session>.
  Done: write ## Resolution (the answer, with where its proof is), then makeGHM.py close <map> <NN> "<decision>".""",
    "workflow": """A WHOLE NEW WORKFLOW, from idea to something anyone can apply (the way lean-long was built):
  1. Chart it:   makeGHM.py map <slug> "<the preset this ends at>"          recipes/wayfinder-map.md
  2. Ask Max what he wants in his words:  a grilling ticket                recipes/grill-and-quote.md
  3. Find what exists before building:   fractal.py find / graphify query  recipes/find-before-build.md
  4. Missing parts become pieces:        makeGHM.py piece ...               (makeGHM.py steps piece)
  5. Group them:                         makeGHM.py stack ... or preset ... (steps stack / steps preset)
  6. Measure against bare:               benchGHM.py --exam ... --arm       recipes/bench-arms.md
  7. Change a piece only after a bet:    evolveGHM.py bet, then settle      recipes/bet-then-settle.md
  8. Promote what pays:                  makeGHM.py steps promote
  9. Leave a handoff that outlives you:  recipes/handoff-note.md""",
}


def steps(kind: str) -> int:
    if kind not in STEPS:
        raise SystemExit(f"REFUSED: no steps for {kind!r}. Kinds: {', '.join(STEPS)}.")
    print(STEPS[kind])
    return 0


# ------------------------------------------------------------------ makers


def make_piece(where: str, says: str, new_family: bool = False) -> int:
    parts = where.replace("\\", "/").strip("/").removeprefix("loadout/").split("/")
    kits = parts[:1] == ["kits"]
    if parts[0] not in KINDS or len(parts) != (4 if kits else 3):
        raise SystemExit("REFUSED: a piece is kits/<group>/<thing>/<thing>.<variant>, guards/<thing>/<thing>.<variant>"
                         " or checks/<thing>/<thing>.<variant>.")
    thing, piece = parts[-2], parts[-1]
    if not re.fullmatch(re.escape(thing) + r"\.[a-z0-9][a-z0-9+-]*", piece):
        raise SystemExit(f"REFUSED: the folder must be named {thing}.<variant> (lowercase), not {piece}.")
    loadout = ROOT / "loadout"
    if kits and not (loadout / "kits" / parts[1]).is_dir():
        groups = sorted(p.name for p in (loadout / "kits").iterdir() if p.is_dir())
        raise SystemExit(f"REFUSED: no kit group {parts[1]!r}. The groups: {', '.join(groups)}. A new group is Max's call.")
    family = loadout.joinpath(*parts[:-1])
    if not family.is_dir() and not new_family:
        raise SystemExit(f"REFUSED: {family.relative_to(ROOT).as_posix()} does not exist yet. A new family is Max's "
                         "decision (eight are pre-agreed: index, recall, route, budget, lab, ledger, sleep, lift). "
                         "Ask him; with his yes, run again with --new-family.")
    try:
        found = settings_merge.find_piece(piece, loadout)
        raise SystemExit(f"REFUSED: a piece named {piece} exists: {found.relative_to(ROOT).as_posix()}. Names are unique.")
    except LookupError:
        pass
    write_new(loadout.joinpath(*parts) / "install.py",
              fill("install.py.tmpl", PIECE=piece, SAYS=says.rstrip("."), DATE=today()))
    print("\n" + STEPS["piece"].replace("<piece folder>", "loadout/" + "/".join(parts)).replace("<piece>", piece))
    return 0


def make_stack(name: str, says: str) -> int:
    check_name(name)
    write_new(ROOT / "loadout" / "stacks" / f"{name}.txt", fill("stack.txt.tmpl", SAYS=says, DATE=today()))
    print("\n" + STEPS["stack"].replace("<name>", name).replace("<pick it when>", says))
    return 0


def make_preset(name: str, says: str, family: str = "drafts", start_from: str | None = None) -> int:
    check_name(name)
    root = ROOT / "loadout" / "presets"
    if list(root.rglob(f"{name}.json")):
        raise SystemExit(f"REFUSED: a preset named {name} exists. A preset's name is its file's stem, unique across "
                         "use/ and experiments/.")
    if start_from:
        hits = list(root.rglob(f"{start_from}.json"))
        if len(hits) != 1:
            raise SystemExit(f"REFUSED: no single preset named {start_from} to start from.")
        preset = json.loads(hits[0].read_text(encoding="utf-8"))
        preset.update(name=name, measured="not measured", **{"for": f"{says} (started from {start_from}, {today()})"})
        if preset.get("workflow"):
            preset["workflow"][0] = re.sub(r"PRESET \S+", f"PRESET {name}", preset["workflow"][0], count=1)
        text = json.dumps(preset, indent=2, ensure_ascii=False) + "\n"
    else:
        text = fill("preset.json.tmpl", NAME=name, SAYS=says.replace('"', "'"), DATE=today())
    write_new(root / "experiments" / family / f"{name}.json", text)
    print("\n" + STEPS["preset"].replace("<name>", name))
    return 0


def make_map(slug: str, ends: str) -> int:
    check_name(slug)
    vault = ROOT / "workshop" / "vaults" / "wayfinder"
    write_new(vault / slug / "MAP.md", fill("MAP.md.tmpl", SLUG=slug, ENDS=ends, DATE=today()))
    index = vault / "VAULT.md"
    if index.is_file():
        lines = index.read_text(encoding="utf-8").splitlines()
        rows = [i for i, line in enumerate(lines) if line.startswith("| `") and "/` |" in line]
        if rows:
            lines.insert(rows[-1] + 1, f"| `{slug}/` | {ends} |")
            index.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
            print(f"added its row to {index.relative_to(ROOT).as_posix()}")
    print("\n" + STEPS["map"].replace("<slug>", slug))
    return 0


def tickets(slug: str) -> dict[int, dict]:
    folder = ROOT / "workshop" / "vaults" / "wayfinder" / slug
    if not (folder / "MAP.md").is_file():
        raise SystemExit(f"REFUSED: no map {slug!r} (no {folder.relative_to(ROOT).as_posix()}/MAP.md).")
    out = {}
    for path in sorted(folder.glob("[0-9][0-9]*-*.md")):
        if path.name.endswith(".findings.md"):
            continue
        head = dict(re.findall(r"^(type|status|blocked-by):\s*(.*)$", path.read_text(encoding="utf-8")[:600], re.M))
        number = int(re.match(r"\d+", path.name).group())
        out.setdefault(number, {**head, "path": path})            # two files on one number: the first is the ticket
    return out


def make_ticket(slug: str, name: str, question: str, kind: str = "research", blocked: str = "none") -> int:
    check_name(name)
    if kind not in TICKET_TYPES:
        raise SystemExit(f"REFUSED: type {kind!r}. Types: {', '.join(TICKET_TYPES)}.")
    known = tickets(slug)
    for number in re.findall(r"\d+", blocked):
        if int(number) not in known:
            raise SystemExit(f"REFUSED: blocked-by {number}, but map {slug} has no ticket {number}.")
    number = max(known, default=0) + 1
    template = "brief.md.tmpl" if kind == "brief" else "ticket.md.tmpl"
    path = ROOT / "workshop" / "vaults" / "wayfinder" / slug / f"{number:02d}-{name}.md"
    write_new(path, fill(template, TYPE=kind, BLOCKED=blocked if blocked.strip() else "none", QUESTION=question,
                         DATE=today(), MAP=slug))
    print("\n" + STEPS["ticket"].replace("<map>", slug).replace("<NN>", f"{number:02d}"))
    return 0


def frontier(slug: str, show: bool = True) -> list[int]:
    known = tickets(slug)
    closed = {n for n, t in known.items() if t.get("status", "").startswith("closed")}
    ready = [n for n, t in sorted(known.items())
             if t.get("status", "").startswith("open")
             and all(int(b) in closed for b in re.findall(r"\d+", t.get("blocked-by", "")))]
    if show:
        print(f"map {slug}: {len(known)} tickets, {len(closed)} closed.")
        for n, t in sorted(known.items()):
            mark = "READY " if n in ready else "      "
            print(f"  {mark}{n:02d}  {t.get('type', '?'):<10} {t.get('status', '?')[:40]:<40} {t['path'].name}")
        print("frontier: " + (", ".join(f"{n:02d}" for n in ready) or "none (every open ticket waits on another)"))
    return ready


def close(slug: str, number: str, decision: str) -> int:
    ticket = tickets(slug).get(int(number))
    if not ticket:
        raise SystemExit(f"REFUSED: map {slug} has no ticket {number}.")
    path = ticket["path"]
    text = path.read_text(encoding="utf-8")
    if "## Resolution" not in text:
        raise SystemExit(f"REFUSED: {path.name} has no ## Resolution. Write the answer (and where its proof is) first.")
    text = re.sub(r"^status:.*$", f"status: closed {today()}", text, count=1, flags=re.M)
    path.write_text(text, encoding="utf-8", newline="\n")
    map_md = path.parent / "MAP.md"
    lines = map_md.read_text(encoding="utf-8").splitlines()
    at = next((i for i, line in enumerate(lines) if line.strip() == "## Decisions so far"), None)
    entry = f"- [{path.stem}]({path.name}): {decision}"
    if at is None:
        lines += ["", "## Decisions so far", "", entry]
    else:
        end = next((i for i in range(at + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
        while end > at + 1 and not lines[end - 1].strip():
            end -= 1
        lines.insert(max(end, at + 2), entry)
    map_md.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"closed {path.name}; its decision is in MAP.md. Now: makeGHM.py frontier {slug}")
    return 0


def check_name(name: str) -> None:
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name):
        raise SystemExit(f"REFUSED: {name!r}: use lowercase letters, digits and hyphens.")


# ------------------------------------------------------------------ the preset lint


def check_preset(path: Path, readme: Path | None = None) -> list[str]:
    """Faults in one preset file, before it is applied or benched. presetGHM --selftest checks every preset at once;
    this one says, for a single draft, what is still unfinished and why."""
    try:
        preset = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        return [f"not valid JSON: {error}"]
    bad = [f"`{key}` is missing" for key in PRESET_NEEDS if key not in preset]
    bad += [f"`{key}` is not a key any preset uses (known: {', '.join(PRESET_KEYS)})" for key in preset if key not in PRESET_KEYS]
    bad += [f"`name` is {preset.get('name')!r} but the file is {path.stem}.json"] * (preset.get("name") != path.stem)
    pieces = preset.get("pieces", [])
    names = [str(p).split()[0] for p in pieces if str(p).strip()]
    bad += ["`pieces` is empty"] * (not names)
    bad += [f"piece {n} is named twice" for n in sorted({n for n in names if names.count(n) > 1})]
    for name in dict.fromkeys(names):
        try:
            settings_merge.find_piece(name, ROOT / "loadout")
        except LookupError as error:
            bad.append(str(error))
    size = len("\n".join(preset.get("workflow", [])).encode())
    bad += [f"`workflow` is {size} bytes, over the {WORKFLOW_MAX} shown at start"] * (size > WORKFLOW_MAX)
    bad += ["an `outside` entry is not {needs: plugin:/hand:..., how: ...}" for need in preset.get("outside", [])
            if not str(need.get("needs", "")).startswith(("plugin:", "hand:")) or not need.get("how")]
    bad += [f"`{key}` still says TODO" for key, value in preset.items() if TODO in json.dumps(value)]
    if "use" in path.parts:
        bad += ["it is in use/ but `measured` is empty: a preset is moved to use/ only with a bench row"] * (not preset.get("measured"))
        readme = readme or ROOT / "README.md"
        bad += [f"it is in use/ but README.md's preset table has no `{path.stem}` row"] * (
            f"`{path.stem}`" not in readme.read_text(encoding="utf-8"))
    return bad


def lint(name: str) -> int:
    path = Path(name)
    if not path.is_file():
        hits = list((ROOT / "loadout" / "presets").rglob(f"{name}.json"))
        if len(hits) != 1:
            raise SystemExit(f"REFUSED: {'no' if not hits else 'more than one'} preset named {name}.")
        path = hits[0]
    bad = check_preset(path)
    for item in bad:
        print("  " + item)
    print(f"PRESET {path.stem}: " + (f"{len(bad)} to fix" if bad else "OK"))
    return 1 if bad else 0


# ------------------------------------------------------------------ the menu


def menu() -> int:
    print(__doc__.split("\n\n")[1])
    print("Recipes (when to make which, and how past sessions did it): workshop/build/recipes/README.md")
    print("Checklists: makeGHM.py steps <" + "|".join(STEPS) + ">")
    return 0


def option(args: list[str], flag: str, default=None):
    if flag in args:
        at = args.index(flag)
        if at + 1 >= len(args):
            raise SystemExit(f"REFUSED: {flag} needs a value.")
        value = args[at + 1]
        del args[at:at + 2]
        return value
    return default


def main(args: list[str]) -> int:
    args = list(args)
    if not args or args[0] in ("-h", "--help", "help"):
        return menu()
    if args[0] == "--selftest":
        return selftest()
    new_family = "--new-family" in args
    args = [a for a in args if a != "--new-family"]
    family, start_from = option(args, "--family", "drafts"), option(args, "--from")
    kind, blocked = option(args, "--type", "research"), option(args, "--blocked-by", "none")
    verb, rest = args[0], args[1:]
    need = {"steps": 1, "piece": 2, "stack": 2, "preset": 2, "map": 2, "ticket": 3, "frontier": 1, "close": 3,
            "check-preset": 1}
    if verb not in need:
        raise SystemExit(f"REFUSED: no command {verb!r}. Run makeGHM.py alone for the list.")
    if len(rest) != need[verb]:
        raise SystemExit(f"REFUSED: {verb} takes {need[verb]} argument(s); run makeGHM.py alone to see them.")
    if verb == "steps":
        return steps(*rest)
    if verb == "piece":
        return make_piece(*rest, new_family=new_family)
    if verb == "stack":
        return make_stack(*rest)
    if verb == "preset":
        return make_preset(*rest, family=family, start_from=start_from)
    if verb == "map":
        return make_map(*rest)
    if verb == "ticket":
        return make_ticket(*rest, kind=kind, blocked=blocked)
    if verb == "frontier":
        frontier(*rest)
        return 0
    if verb == "close":
        return close(*rest)
    return lint(*rest)


ROOT = GM


def selftest() -> int:
    """Every maker on a temp copy of the bits of GithubMaster they touch: each makes its file, refuses a second time,
    and the frontier, close and the preset lint judge rightly."""
    global ROOT
    import contextlib
    import io
    bad, real = [], ROOT
    ROOT = Path(tempfile.mkdtemp())
    try:
        (ROOT / "loadout" / "kits" / "find" / "reads" / "reads.fence").mkdir(parents=True)
        (ROOT / "loadout" / "kits" / "find" / "reads" / "reads.fence" / "install.py").write_text('"""x"""\n')
        (ROOT / "loadout" / "stacks").mkdir()
        (ROOT / "loadout" / "presets" / "use").mkdir(parents=True)
        vault = ROOT / "workshop" / "vaults" / "wayfinder"
        vault.mkdir(parents=True)
        (vault / "VAULT.md").write_text("| Map | Ends at |\n|---|---|\n| `old/` | x |\n\nafter\n", encoding="utf-8")
        (ROOT / "README.md").write_text("| Situation | Preset |\n|---|---|\n", encoding="utf-8")

        def runs(*argv) -> bool:
            with contextlib.redirect_stdout(io.StringIO()):
                try:
                    return main(list(argv)) == 0
                except SystemExit:
                    return False

        bad += ["piece was not made"] * (not runs("piece", "kits/find/reads/reads.slim", "Trims reads."))
        made = ROOT / "loadout/kits/find/reads/reads.slim/install.py"
        bad += ["the new piece does not compile"] * (not made.is_file() or not _compiles(made))
        bad += ["the new piece's install() does not refuse with TODO"] * (made.is_file() and TODO not in made.read_text())
        bad += ["a piece was made twice"] * runs("piece", "kits/find/reads/reads.slim", "again")
        bad += ["a taken piece name was allowed"] * runs("piece", "kits/find/reads/reads.fence", "x")
        bad += ["a new family was made without --new-family"] * runs("piece", "kits/find/zap/zap.base", "x")
        bad += ["a bad piece folder name was allowed"] * runs("piece", "kits/find/reads/slim", "x")
        bad += ["a missing kit group was allowed"] * runs("piece", "kits/nope/reads/reads.y", "x")
        bad += ["stack was not made"] * (not runs("stack", "tiny", "a test"))
        bad += ["a stack was made twice"] * runs("stack", "tiny", "a test")
        bad += ["preset was not made"] * (not runs("preset", "draft-one", "testing"))
        draft = ROOT / "loadout/presets/experiments/drafts/draft-one.json"
        lint_draft = check_preset(draft) if draft.is_file() else []
        bad += ["the lint passed a TODO preset"] * (not any("TODO" in item for item in lint_draft))
        bad += ["the lint passed an empty pieces list"] * (not any("empty" in item for item in lint_draft))
        good = json.loads(draft.read_text()) if draft.is_file() else {}
        good.update(pieces=["reads.fence"], workflow=["PRESET draft-one", "1. go"], leaves_out=[], env={},
                    measured="", **{"for": "testing"})
        good.pop("judged", None)
        draft.write_text(json.dumps(good))
        bad += ["the lint failed a good preset: " + "; ".join(check_preset(draft))] * bool(check_preset(draft))
        good["pieces"] = ["reads.fence", "reads.fence", "nope.base"]
        good["workflow"] = ["x" * (WORKFLOW_MAX + 1)]
        draft.write_text(json.dumps(good))
        said = " ".join(check_preset(draft))
        bad += ["the lint missed a twice-named piece"] * ("twice" not in said)
        bad += ["the lint missed an unknown piece"] * ("nope.base" not in said)
        bad += ["the lint missed long steps"] * ("bytes" not in said)
        used = ROOT / "loadout/presets/use/draft-two.json"
        good.update(name="draft-two", pieces=["reads.fence"], workflow=["ok"], measured="")
        used.write_text(json.dumps(good))
        said = " ".join(check_preset(used))
        bad += ["the lint let an unmeasured preset sit in use/"] * ("measured" not in said)
        bad += ["the lint missed a use/ preset with no README row"] * ("README" not in said)
        bad += ["a preset was made over an existing name"] * runs("preset", "draft-two", "x")
        bad += ["map was not made"] * (not runs("map", "trial", "a preset"))
        index = (vault / "VAULT.md").read_text()
        bad += ["the map's row is not in VAULT.md's table"] * ("| `trial/` | a preset |" not in index.split("after")[0])
        bad += ["ticket 1 was not made"] * (not runs("ticket", "trial", "first", "What?", "--type", "grilling"))
        bad += ["ticket 2 was not made"] * (not runs("ticket", "trial", "second", "Then?", "--blocked-by", "1"))
        bad += ["brief ticket was not made"] * (not runs("ticket", "trial", "hand-off", "Do it", "--type", "brief"))
        bad += ["a blocker that is no ticket was allowed"] * runs("ticket", "trial", "x", "?", "--blocked-by", "9")
        bad += ["a bad ticket type was allowed"] * runs("ticket", "trial", "x", "?", "--type", "wish")
        bad += [f"frontier is {frontier('trial', False)}, not [1, 3]"] * (frontier("trial", False) != [1, 3])
        bad += ["a ticket with no Resolution was closed"] * runs("close", "trial", "1", "done")
        first = vault / "trial" / "01-first.md"
        first.write_text(first.read_text() + "\n## Resolution\n\nYes.\n")
        bad += ["close failed"] * (not runs("close", "trial", "1", "Max said yes"))
        bad += [f"after close, frontier is {frontier('trial', False)}, not [2, 3]"] * (frontier("trial", False) != [2, 3])
        bad += ["the decision is not in MAP.md"] * ("Max said yes" not in (vault / "trial" / "MAP.md").read_text())
        bad += ["a step list is missing"] * (not all(runs("steps", k) for k in STEPS))
        bad += ["a bad name was allowed"] * runs("stack", "Bad Name", "x")
    finally:
        shutil.rmtree(ROOT, ignore_errors=True)
        ROOT = real
    for item in bad:
        print("  " + item)
    print("MAKEGHM FAILED" if bad else f"MAKEGHM OK (piece, stack, preset, map, ticket, frontier, close, lint; {len(STEPS)} checklists)")
    return 1 if bad else 0


def _compiles(path: Path) -> bool:
    try:
        compile(path.read_text(encoding="utf-8"), str(path), "exec")
        return True
    except SyntaxError:
        return False


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
