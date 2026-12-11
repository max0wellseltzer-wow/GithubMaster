"""makeGHM.py: start a new piece, stack, preset, map or ticket from a template, then print the exact steps that finish it.
Refuses to overwrite anything and needs no session or tokens. piece, stack, preset and ticket write only new files;
map also adds a row to wayfinder/VAULT.md; close edits the ticket and its MAP.md; promote moves a preset and adds
its README.md row.

    python -B workshop/build/makeGHM.py                                   what can be made, one command each
    python -B workshop/build/makeGHM.py steps <kind>                      the checklist: piece stack preset map ticket promote move workflow
    python -B workshop/build/makeGHM.py piece kits/<group>/<thing>/<thing>.<variant> "<what it does, one sentence>"
    python -B workshop/build/makeGHM.py piece guards/<thing>/<thing>.<variant> "<...>"     (or checks/...)
    python -B workshop/build/makeGHM.py piece <...> "<...>" --hook UserPromptSubmit,SessionStart:startup   a hook on hookkit
    python -B workshop/build/makeGHM.py stack <name> "<pick it when ...>"
    python -B workshop/build/makeGHM.py plan <plan.txt> [--make] [--new-family]   many pieces and their stack from one
                                                                          file: each line judged and its near pieces named
                                                                          first; --make writes them all, or nothing
    python -B workshop/build/makeGHM.py preset <name> "<for ...>" [--family drafts] [--from <preset>]
    python -B workshop/build/makeGHM.py map <slug> "<where the map ends>"
    python -B workshop/build/makeGHM.py ticket <map> <slug> "<question>" [--type research] [--blocked-by 1,2]
    python -B workshop/build/makeGHM.py frontier <map>                    the open tickets whose blockers are all closed
    python -B workshop/build/makeGHM.py close <map> <NN> "<one-line decision>"
    python -B workshop/build/makeGHM.py check-preset <preset>             lint one preset before it is benched
    python -B workshop/build/makeGHM.py promote <preset> "<situation>"    experiments/ -> use/ + README row (needs `measured`)
    python -B workshop/build/makeGHM.py move <piece> <new place> "<Max's words>" [--make] [--new-family]
                                                                          renames.txt lines + every reference; --make moves
    python -B workshop/build/makeGHM.py prompt <map> <NN>                 the message that starts a new session on a ticket
    python -B workshop/build/makeGHM.py flow <name> "<what it does>"      a workflow script (.claude/workflows/<name>.js)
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
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
GM = HERE.parents[1]                                  # the GithubMaster checkout
TEMPLATES = HERE / "templates"
sys.path.insert(0, str(GM / "loadout"))
import settings_merge  # noqa: E402   find_piece: one piece by its name, at any depth
sys.path.insert(0, str(HERE))
import flowGHM  # noqa: E402   lint: a made workflow fails it until its TODOs are filled
import opsGHM  # noqa: E402   the operator compiler: every composition must pass flowGHM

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
  1. Open the file(s) just made. Fill every TODO: the docstring (what, why, cost per session, measured or
     "not measured"), the work, selftest(). Two shapes: plain (install.py does it all) or --hook (a hook script on
     loadout/kits/hookkit.py does the work; install.py is two lines). Copy moves from a real piece:
       smallest:   loadout/kits/find/reads/reads.fence/install.py
       options:    loadout/kits/limit/skills/skills.lang/install.py
       a hook:     loadout/kits/remember/decide/decide.log/ (decide_log.py + a two-line install.py)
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
  2. python -B workshop/bench/benchGHM.py --stacks --only <name>   proves just your stack, swaps only its row in STACKS.md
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
    "move": """MOVE OR RENAME A PIECE (only with Max's yes: the names freeze at commit, config/renames.txt):
  1. python -B workshop/build/makeGHM.py move <piece> <new place> "<Max's words>"   prints the renames.txt lines
     and every file a reference changes in; nothing moves. Show Max; a new family still needs his --new-family.
  2. The same command with --make: the lines, the folder, its scripts and every reference, in one go.
  3. git add the old and new folders, config/renames.txt and the files it named.
  4. benchGHM.py --map; benchGHM.py --stacks changed; checkupGHM.py; the gate; commit.""",
    "promote": """MOVE A PRESET FROM experiments/ TO use/ (only with a bench row that shows it pays in its situation):
  1. Write the bench numbers into its `measured` (which sheet, which arms, cost against bare, all runs RIGHT).
  2. python -B workshop/build/makeGHM.py promote <name> "<situation>"   moves it to use/ and adds its README row
     (by hand only if promote cannot: move the file, add | <situation> | `<name>` | <why> | to README.md's table)
  3. python -B workshop/build/makeGHM.py check-preset <name>         a use/ preset must have a README row
  4. python -B loadout/presets/presetGHM.py --selftest; the gate; commit.""",
    "map": """A NEW WAYFINDER MAP (a question too big for one session, charted as tickets toward a preset or a decision):
  1. Open workshop/vaults/wayfinder/<slug>/MAP.md. Write the Destination: what is true when the map is done.
  2. Cut the work into tickets, one question each:  makeGHM.py ticket <slug> <ticket-slug> "<question>" --type <t>
     Types: research (read and report), prototype (build to learn), grilling (ask Max, record his words),
     task (do it), brief (instructions for another session), experiment (bench arms), spec (cards to build).
  3. makeGHM.py frontier <slug>           what can be worked now. Claim one: set its status to `claimed by <you>`.
     Hand one to a new session:         makeGHM.py prompt <slug> <NN>   (paste what it prints)
  4. Answer under `## Resolution`, then  makeGHM.py close <slug> <NN> "<one-line decision>"
     Give each ticket its own number (makeGHM does): a number two tickets share must be typed as the file's stem.
  5. Now and then: lookGHM.py map-check <slug>  (faults break frontier; notes make the map harder to read)
  6. Finished: the map's preset goes into loadout/presets/, and the map moves beside it (Max, 2026-11-22).""",
    "ticket": """A NEW TICKET: open the file, write the Question sharply (one question; what would answer it).
  Keep the three top lines (type/status/blocked-by) exactly: frontier and close read them.
  Work it only when makeGHM.py frontier <map> lists it. Claim it first: status: claimed by <session>.
  Done: write ## Resolution (the answer, with where its proof is), then makeGHM.py close <map> <NN> "<decision>".""",
    "plan": """A PLAN (many pieces and the stack that holds them, from one file; recipes/source-to-stack.md):
  1. Write <plan.txt> in scratch/: `# lines` say what the stack is for (they head the stack file);
     `stack: <name> | <pick it when>`; then one piece a line: `kits/<group>/<thing>/<thing>.<variant> | <one
     sentence> | <hook events, optional, as --hook takes them>`. A line that is only a piece that exists, or
     `stack <other>`, is reused in the stack as it is: the plan says what is new and what is already there.
  2. makeGHM.py plan <plan.txt>             each line: ok or why it is refused, and the 3 pieces nearest in meaning.
     A near piece that does the job: drop the line and name that piece in the stack. One that half does it:
     extend it, or join yours to it (import it), and say so in the docstring. Rerun until every line is ok.
  3. makeGHM.py plan <plan.txt> --make      writes every piece and the stack file, or nothing if one line is refused.
  4. Each piece: makeGHM.py steps piece, from step 1 (fill the TODOs, its selftest). Then, once for all of them:
     benchGHM.py --map; benchGHM.py --stacks <name> (writes the stack's STACKS.md row); checkupGHM.py; a README row for
     the stack; the gate; commit.""",
    "workflow": """A WHOLE NEW WORKFLOW, from idea to something anyone can apply (the way lean-long was built):
  1. Chart it:   makeGHM.py map <slug> "<the preset this ends at>"          recipes/wayfinder-map.md
  2. Ask Max what he wants in his words:  a grilling ticket                recipes/grill-and-quote.md
  3. Find what exists before building:   lookGHM.py what / catalog / diff   recipes/find-before-build.md
  4. Missing parts become pieces:        makeGHM.py piece ...               (makeGHM.py steps piece)
     Many at once, from a source:        makeGHM.py plan <plan.txt>         recipes/source-to-stack.md
  5. Group them:                         makeGHM.py stack ... or preset ... (steps stack / steps preset)
     A variant of a preset that exists:  preset <new> --from <old>, then lookGHM.py diff <old> <new>
  6. Measure against bare:               benchGHM.py --exam ... --arm       recipes/bench-arms.md
  7. Change a piece only after a bet:    evolveGHM.py bet, then settle      recipes/bet-then-settle.md
  8. Promote what pays:                  makeGHM.py steps promote
  9. Leave a handoff that outlives you:  recipes/handoff-note.md
  SAVE POINTS, every step: when a step ends, commit and push it before the next begins. After step 5 and step 8,
  get the PR merged and cut the next step's branch from the default. A step that will not fit one PR is two steps.
  The breath.ladder piece (on every stack) tells, then holds, a session that piles up unsaved or unmerged work.
  (A multi-agent Workflow-tool script is a different thing: makeGHM.py steps flow)""",
    "flow": """A NEW WORKFLOW SCRIPT (.claude/workflows/<name>.js, run by the Workflow tool: many agents in a fixed shape):
  Fastest: let the designer do it. Workflow {name: "githubmaster", args: {ramble: "<the idea>"}}; read its plan;
  re-run with go:true (and resumeFromRunId) to write, check and stranger-test the script.
  By hand:
  1. Ramble, then answer: the outcome; what the output looks like; what counts as done (a check you can run);
     what is good enough; the ONE thing it must do well.        recipes/design-a-workflow.md
  2. Look first: python -B workshop/build/flowGHM.py list      (a saved workflow may do it, or be composed)
  3. Fastest: write a spec of operators (python -B workshop/build/opsGHM.py ops; example
     templates/ops-spec.example.json), `opsGHM.py search <spec>` for the 0-token cost table, then
     `opsGHM.py compile <spec>`: script + fixture, already chaos-clean. Or by hand:
     makeGHM.py flow <name> "<what it does>" [--pattern <shape>]   then fill every TODO in the file
     Shapes: fan-verify (default), judge-panel, loop-until-dry, self-repair, canary, tournament, map-reduce; each with a fixture
     Walk the 21-point checklist in recipes/design-a-workflow.md; pick shapes from its pattern catalog.
  4. python -B workshop/build/flowGHM.py check <name> --args '<json>'   lint + 0-token dry run; until FLOW OK
     Dry-run each path: args that stop at the gate, args with go, an empty list.
     Save the args (and --stubs where schema stubs stop it early) as .claude/workflows/<name>.fixture.json
     ({"args": ..., "stubs": ...}): check then uses it, and --selftest makes it reach every phase.
  5. Run it once small (a canary: one item, or plan mode), read what came back, then at full size.
  6. python -B workshop/build/flowGHM.py --selftest   (every saved workflow must lint clean), the gate, commit.
  SAVE POINTS: a script that edits returns `savepoint` (checklist item 21); the main session commits on it at once,
  before running anything else. Commit after each step above, and merge before starting a second workflow.""",
}


# The proven shapes a new workflow can start from (recipes/design-a-workflow.md, "Pattern catalog"), each with the
# fixture (args, canned stubs) that drives its dry run through every phase. fan-verify is templates/workflow.js.tmpl.
PATTERNS = {
    "fan-verify": ("workflow.js.tmpl", {"task": "x"}, {}, "scout then fan: find a list, then try to refute each item"),
    "judge-panel": ("workflow.judge-panel.js.tmpl", {"task": "x", "go": True}, {}, "3 designers from 3 angles, 1 judge, a plan gate"),
    "loop-until-dry": ("workflow.loop-until-dry.js.tmpl", {"task": "x"}, {}, "finders until rounds bring nothing new, each find refuted"),
    "self-repair": ("workflow.self-repair.js.tmpl", {"task": "x", "check": "pytest -q"}, {}, "write, run the check, fix, at most 3 times"),
    "tournament": ("workflow.tournament.js.tmpl", {"task": "x"}, {}, "entrants from different angles, pairs judged blind until one wins"),
    "map-reduce": ("workflow.map-reduce.js.tmpl", {"task": "x", "paths": ["a.py", "b.py"]}, {}, "one reader per path, one writer who cites them"),
    "canary": ("workflow.canary.js.tmpl", {"task": "x", "go": True}, {"scout": {"items": ["first", "second"]}}, "one item through every stage first; the rest only with go"),
}


def make_flow(name: str, says: str, pattern: str = "fan-verify") -> int:
    """A workflow script from a pattern template, and its fixture. It fails flowGHM's lint (TODOs) until filled in."""
    if pattern not in PATTERNS:
        raise SystemExit("REFUSED: no pattern {!r}. There are:\n".format(pattern) +
                         "\n".join(f"  {k:15} {v[3]}" for k, v in PATTERNS.items()))
    if not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", name):
        raise SystemExit(f"REFUSED: {name!r} is not a kebab-case name (like doubt-sieve).")
    if "'" in says or "\\" in says:
        raise SystemExit("REFUSED: the description may not hold ' or a backslash (it goes in a JS string).")
    path = ROOT / ".claude" / "workflows" / f"{name}.js"
    template, example, stubs, _ = PATTERNS[pattern]
    write_new(path, fill(template, name=name, says=says, date=today()))
    write_new(path.with_name(f"{name}.fixture.json"), json.dumps({"args": example, "stubs": stubs, "returns": []}) + "\n")
    print(STEPS["flow"])
    return 0


def steps(kind: str) -> int:
    if kind not in STEPS:
        raise SystemExit(f"REFUSED: no steps for {kind!r}. Kinds: {', '.join(STEPS)}.")
    print(STEPS[kind])
    return 0


# ------------------------------------------------------------------ makers


def piece_parts(where: str) -> list[str]:
    return where.replace("\\", "/").strip("/").removeprefix("loadout/").split("/")


def piece_refusal(where: str, new_family: bool = False) -> str:
    """Why a piece cannot be made at `where`, or "": the one set of rules make_piece and plan both apply."""
    try:
        check_piece(where, new_family)
    except SystemExit as stop:
        return str(stop)
    return ""


def check_piece(where: str, new_family: bool = False) -> None:
    parts = piece_parts(where)
    kits = parts[:1] == ["kits"]
    if parts[0] not in KINDS or len(parts) != (4 if kits else 3):
        raise SystemExit("REFUSED: a piece is kits/<group>/<thing>/<thing>.<variant>, guards/<thing>/<thing>.<variant>"
                         " or checks/<thing>/<thing>.<variant>.")
    thing, piece = parts[-2], parts[-1]
    if not re.fullmatch(re.escape(thing) + r"\.[a-z0-9][a-z0-9+-]*", piece):
        raise SystemExit(f"REFUSED: the folder must be named {thing}.<variant> (lowercase), not {piece}.")
    loadout = ROOT / "loadout"
    for part in parts[1:-1]:
        check_name(part)
    if kits and not (loadout / "kits" / parts[1]).is_dir():
        groups = sorted(p.name for p in (loadout / "kits").iterdir() if p.is_dir())
        raise SystemExit(f"REFUSED: no kit group {parts[1]!r}. The groups: {', '.join(groups)}. A new group is Max's call.")
    family = loadout.joinpath(*parts[:-1])
    if not family.is_dir() and not new_family:
        raise SystemExit(f"REFUSED: {family.relative_to(ROOT).as_posix()} does not exist yet. A new family is Max's "
                         "decision (eight he agreed to in wayfinder ticket 19: index, recall, route, budget, lab, ledger, sleep, lift). "
                         "Ask him; with his yes, run again with --new-family.")
    try:
        found = settings_merge.find_piece(piece, loadout)
        raise SystemExit(f"REFUSED: a piece named {piece} exists: {found.relative_to(ROOT).as_posix()}. Names are unique.")
    except LookupError:
        pass


def make_piece(where: str, says: str, new_family: bool = False, hook: str | None = None) -> int:
    """Two shapes. Plain: install.py does the work and holds the selftest (reads.fence). With --hook: a hook script
    on loadout/kits/hookkit.py holds the work and the selftest, and install.py is two lines (decide.log)."""
    check_piece(where, new_family)
    parts, loadout = piece_parts(where), ROOT / "loadout"
    piece = parts[-1]
    folder, says = loadout.joinpath(*parts), docstring_safe(says.rstrip("."))
    if hook is None:
        write_new(folder / "install.py", fill("install.py.tmpl", PIECE=piece, SAYS=says, DATE=today()))
        test = folder / "install.py"
    else:
        hooks = hook_events(hook)
        script = re.sub(r"[.+-]", "_", piece) + ".py"
        events = ", ".join(e + (f" ({m})" if m else "") for e, m in hooks.items())
        values = dict(PIECE=piece, SAYS=says, DATE=today(), SCRIPT=script, EVENTS=events, HOOKS=repr(hooks))
        write_new(folder / script, fill("hook.py.tmpl", **values))
        write_new(folder / "install.py", fill("install_kit.py.tmpl", **values))
        test = folder / script
    print("\n" + STEPS["piece"].replace("<piece folder>/install.py", test.relative_to(ROOT).as_posix())
          .replace("<piece>", piece))
    return 0


HOOK_EVENTS = ("SessionStart", "SessionEnd", "UserPromptSubmit", "PreToolUse", "PostToolUse", "Stop", "SubagentStart",
               "SubagentStop", "PreCompact", "Notification", "PreModelSwitch")


def hook_events(spec: str) -> dict[str, str]:
    """`UserPromptSubmit,SessionStart:startup|clear` -> {"UserPromptSubmit": "", "SessionStart": "startup|clear"}:
    the shape settings_merge.kit() takes (event: matcher, "" for every one)."""
    out = {}
    for part in filter(None, (p.strip() for p in spec.split(","))):
        event, _, matcher = part.partition(":")
        if event not in HOOK_EVENTS:
            raise SystemExit(f"REFUSED: {event!r} is no hook event. The events: {', '.join(HOOK_EVENTS)}.")
        out[event] = matcher
    if not out:
        raise SystemExit("REFUSED: --hook needs at least one event, e.g. --hook UserPromptSubmit,SessionStart:startup")
    return out


def read_plan(path: Path) -> tuple[list[str], tuple[str, str] | None, list[tuple[str, str, str | None]]]:
    """A plan file -> (its # lines, (stack name, pick it when) or None, [(piece path, sentence, hook spec or None)])."""
    notes, stack, pieces = [], None, []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        text = line.strip()
        if not text:
            continue
        if text.startswith("#"):
            notes.append(text)
            continue
        cells = [c.strip() for c in text.split("|")]
        if cells[0].lower().startswith("stack:"):
            stack = (cells[0][6:].strip(), cells[1] if len(cells) > 1 else "")
        elif len(cells) == 1 and (cells[0].startswith("stack ") or "/" in cells[0] or "." in cells[0]):
            pieces.append((cells[0].removeprefix("loadout/"), "", None))       # reused as it is, not made
        elif len(cells) in (2, 3) and cells[1]:
            pieces.append((cells[0].removeprefix("loadout/"), cells[1], cells[2] if len(cells) == 3 and cells[2] else None))
        else:
            raise SystemExit(f"REFUSED: {path.name} line {n} is not `<piece path> | <one sentence> [| <hook events>]`, "
                             "a piece that exists, or `stack <other>`.")
    return notes, stack, pieces


def plan(source: str, make: bool = False, new_family: bool = False) -> int:
    """Judge every line of a plan, name what is near each one, and with make write them all, or nothing."""
    import lookGHM   # lazily: lookGHM imports this file
    path = Path(source)
    if not path.is_file():
        raise SystemExit(f"REFUSED: no plan file {source}. makeGHM.py steps plan says what one holds.")
    notes, stack, pieces = read_plan(path)
    if not pieces:
        raise SystemExit(f"REFUSED: {path.name} names no piece.")
    refused, names = [], [piece_parts(p)[-1] for p, says, _ in pieces if says]
    for where, says, hook in pieces:
        name = piece_parts(where)[-1]
        if not says:
            found = (ROOT / "loadout" / "stacks" / f"{where[6:].strip()}.txt").is_file() if where.startswith("stack ") \
                else lookGHM.where(name) is not None
            refused += [where] * (not found)
            print(f"{'use ' if found else 'NO  '} {where}" + ("" if found else ": nothing of that name to reuse"))
            continue
        why = piece_refusal(where, new_family) or ("REFUSED: named twice in this plan." if names.count(name) > 1 else "")
        if not why and hook:
            try:
                hook_events(hook)
            except SystemExit as stop:
                why = str(stop)
        refused += [why] * bool(why)
        print(f"{'ok  ' if not why else 'NO  '} {where}  ({hook or 'no hook'})\n      {says}")
        if why:
            print(f"      {why}")
        for score, near, what in lookGHM.near_rows(says, 3, skip=name):
            print(f"      near {score:>2} {near}: {what[:110]}")
    if stack:
        check_name(stack[0])
        taken = (ROOT / "loadout" / "stacks" / f"{stack[0]}.txt").is_file()
        refused += ["stack taken"] * taken
        print(f"{'NO  ' if taken else 'ok  '} stack {stack[0]}" + (": a stack of that name exists" if taken else ""))
    print(f"\n{len(pieces)} piece(s), {len(refused)} refused.")
    if not make or refused:
        print("Fix the refused lines, weigh each near piece (makeGHM.py steps plan), then run again with --make."
              if refused else "Weigh each near piece (makeGHM.py steps plan); then run again with --make.")
        return 1 if refused else 0
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        for where, says, hook in pieces:
            if says:
                make_piece(where, says, new_family, hook)
    lines = [*(notes or [f"# {stack[1] if stack else path.stem}"]),
             f"# Made {today()} by workshop/build/makeGHM.py plan {path.name}.", *(p for p, _, _ in pieces)]
    if stack:
        write_new(ROOT / "loadout" / "stacks" / f"{stack[0]}.txt", "\n".join(lines) + "\n")
    print(f"made {sum(bool(says) for _, says, _ in pieces)} piece(s), reused {sum(not says for _, says, _ in pieces)}" + (f" and loadout/stacks/{stack[0]}.txt" if stack else "") + ".\n")
    print("Now, step 4 of makeGHM.py steps plan:\n  4. " + STEPS["plan"].split("\n  4. ", 1)[1])
    return 0


def make_stack(name: str, says: str) -> int:
    check_name(name)
    write_new(ROOT / "loadout" / "stacks" / f"{name}.txt", fill("stack.txt.tmpl", SAYS=says, DATE=today()))
    print("\n" + STEPS["stack"].replace("<name>", name).replace("<pick it when>", says))
    return 0


def docstring_safe(says: str) -> str:
    """A sentence goes into a generated file's docstring: a backslash or triple quote there breaks the file."""
    if "\\" in says or '"""' in says:
        raise SystemExit("REFUSED: the sentence may not hold a backslash or triple quotes (it goes into a docstring).")
    return says


def make_preset(name: str, says: str, family: str = "drafts", start_from: str | None = None,
                new_family: bool = False) -> int:
    check_name(name)
    check_name(family)
    root = ROOT / "loadout" / "presets"
    if family != "drafts" and not (root / "experiments" / family).is_dir() and not new_family:   # drafts/: any new one
        families = sorted(p.name for p in (root / "experiments").iterdir() if p.is_dir())
        raise SystemExit(f"REFUSED: no preset family {family!r}. The families: {', '.join(families)}. "
                         "A new one: run again with --new-family.")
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
        text = fill("preset.json.tmpl", NAME=name, SAYS=json.dumps(says)[1:-1], DATE=today())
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


CLOSED_WORDS = ("closed", "done")        # status words that mean finished; past sessions wrote both


def tickets(slug: str) -> dict[str, dict]:
    """Every ticket of a map by its file's stem (`10-where-the-cost-goes`), with its number and its three head lines.
    Keyed by stem, not number: past sessions gave several tickets one number (21-e0 ... 21-syn), and keying by number
    hid all but the first. A file with no head lines (a `# title` first) is listed with no status, so nothing reads
    it as open. `.findings.md` files are a ticket's companions, not tickets."""
    folder = ROOT / "workshop" / "vaults" / "wayfinder" / slug
    if not (folder / "MAP.md").is_file():
        raise SystemExit(f"REFUSED: no map {slug!r} (no {folder.relative_to(ROOT).as_posix()}/MAP.md).")
    out = {}
    for path in sorted(folder.glob("[0-9][0-9]*-*.md")):
        if path.name.endswith(".findings.md"):
            continue
        top = path.read_text(encoding="utf-8").split("\n## ", 1)[0]       # head lines sit above the first section
        head = dict(re.findall(r"^(type|status|blocked-by):[ \t]*(.*)$", top, re.M))
        out[path.stem] = {**head, "path": path, "number": int(re.match(r"\d+", path.name).group())}
    return out


def is_closed(ticket: dict) -> bool:
    return ticket.get("status", "").lower().startswith(CLOSED_WORDS)


def blockers(ticket: dict) -> list[int]:
    """`4, 7` -> [4, 7]. Only numbers before any other words count: `4 (see 2024 pricing)` is [4], not [4, 2024]."""
    lead = re.match(r"\s*\d+(?:\s*,\s*\d+)*", ticket.get("blocked-by", ""))
    return [int(b) for b in re.findall(r"\d+", lead.group())] if lead else []


def find_ticket(slug: str, ref: str) -> dict:
    """A ticket by its number (`07`) or its stem (`07-the-preset-draft`). A number several tickets share is refused,
    with their names, so the stem is typed instead."""
    known = tickets(slug)
    if ref in known:
        return known[ref]
    hits = [t for t in known.values() if ref.isdigit() and t["number"] == int(ref)]
    if len(hits) == 1:
        return hits[0]
    if not hits:
        raise SystemExit(f"REFUSED: map {slug} has no ticket {ref}.")
    raise SystemExit(f"REFUSED: {len(hits)} tickets carry number {ref}: {', '.join(t['path'].stem for t in hits)}. "
                     "Name one by its stem.")


def make_ticket(slug: str, name: str, question: str, kind: str = "research", blocked: str = "none") -> int:
    check_name(name)
    if kind not in TICKET_TYPES:
        raise SystemExit(f"REFUSED: type {kind!r}. Types: {', '.join(TICKET_TYPES)}.")
    numbers = {t["number"] for t in tickets(slug).values()}
    for number in re.findall(r"\d+", blocked):
        if int(number) not in numbers:
            raise SystemExit(f"REFUSED: blocked-by {number}, but map {slug} has no ticket {number}.")
    number = max(numbers, default=0) + 1
    template = "brief.md.tmpl" if kind == "brief" else "ticket.md.tmpl"
    path = ROOT / "workshop" / "vaults" / "wayfinder" / slug / f"{number:02d}-{name}.md"
    write_new(path, fill(template, TYPE=kind, BLOCKED=blocked if blocked.strip() else "none", QUESTION=question,
                         DATE=today(), MAP=slug))
    print("\n" + STEPS["ticket"].replace("<map>", slug).replace("<NN>", f"{number:02d}"))
    return 0


def frontier(slug: str, show: bool = True) -> list[str]:
    """The tickets that can be worked now: status open (not claimed) and every blocker number closed. A number
    several tickets share counts as closed only when all of them are."""
    known = tickets(slug)
    by_number: dict[int, list] = {}
    for t in known.values():
        by_number.setdefault(t["number"], []).append(t)
    done = {n for n, group in by_number.items() if all(is_closed(t) for t in group)}
    ready = [stem for stem, t in known.items()
             if t.get("status", "").lower().startswith("open") and all(b in done for b in blockers(t))]
    if show:
        closed = sum(map(is_closed, known.values()))
        print(f"map {slug}: {len(known)} tickets, {closed} closed.")
        for stem, t in known.items():
            mark = "READY " if stem in ready else "      "
            print(f"  {mark}{t.get('type', '(no head)')[:12]:<12} {t.get('status', '-')[:38]:<38} {stem}")
        print("frontier: " + (", ".join(ready) or "none (every open ticket waits on another)"))
    return ready


def close(slug: str, ref: str, decision: str) -> int:
    path = find_ticket(slug, ref)["path"]
    text = path.read_text(encoding="utf-8")
    if "## Resolution" not in text:
        raise SystemExit(f"REFUSED: {path.name} has no ## Resolution. Write the answer (and where its proof is) first.")
    if not re.search(r"^status:", text, re.M):
        raise SystemExit(f"REFUSED: {path.name} has no `status:` line to close. Give it the three head lines first.")
    text = re.sub(r"^status:.*$", f"status: closed {today()}", text, count=1, flags=re.M)
    map_md = path.parent / "MAP.md"
    lines = map_md.read_text(encoding="utf-8").splitlines()       # read both before writing either
    at = next((i for i, line in enumerate(lines) if line.strip() == "## Decisions so far"), None)
    entry = f"- [{path.stem}]({path.name}): {decision}"
    if at is None:
        lines += ["", "## Decisions so far", "", entry]
    else:
        end = next((i for i in range(at + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
        while end > at + 1 and not lines[end - 1].strip():
            end -= 1
        lines.insert(max(end, at + 2), entry)
    path.write_text(text, encoding="utf-8", newline="\n")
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
    presets = ROOT / "loadout" / "presets"
    if path.resolve().is_relative_to(presets.resolve()) and path.resolve().relative_to(presets.resolve()).parts[:1] == ("use",):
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


# ------------------------------------------------------------------ promote, prompt

PRESET_TABLE = "### Which preset for which situation"


def promote(name: str, situation: str) -> int:
    """experiments/<family>/<name>.json -> use/<name>.json, with its README row; refused before anything moves
    when it has no measured result, a use/ file of that name exists, or README.md has no preset table."""
    root = ROOT / "loadout" / "presets"
    hits = list((root / "experiments").rglob(f"{name}.json"))
    if len(hits) != 1:
        raise SystemExit(f"REFUSED: no single preset {name} under loadout/presets/experiments/.")
    source, target = hits[0], root / "use" / f"{name}.json"
    preset = json.loads(source.read_text(encoding="utf-8"))
    measured = str(preset.get("measured", "")).strip()
    if not measured or measured.lower().startswith("not measured"):
        raise SystemExit(f"REFUSED: {name}'s `measured` is {measured or 'empty'!r}. A preset moves to use/ only with "
                         "a bench row that shows it pays: write the sheet, arms and numbers there first "
                         "(recipes/bench-arms.md).")
    if target.exists():
        raise SystemExit(f"REFUSED: {target.relative_to(ROOT).as_posix()} exists.")
    readme = ROOT / "README.md"
    lines = readme.read_text(encoding="utf-8").splitlines()
    at = next((i for i, line in enumerate(lines) if line.strip() == PRESET_TABLE), None)
    if at is None:
        raise SystemExit(f"REFUSED: README.md has no {PRESET_TABLE!r} section to add the row to.")
    rows = [i for i in range(at + 1, len(lines)) if lines[i].startswith("|")]
    last = rows[0] if rows else at
    while last + 1 < len(lines) and lines[last + 1].startswith("|"):
        last += 1
    why = re.split(r"(?<=[.!?])\s", str(preset.get("for", "")).strip(), maxsplit=1)[0].replace("|", "/")
    target.parent.mkdir(parents=True, exist_ok=True)
    before = readme.read_text(encoding="utf-8")
    lines.insert(last + 1, f"| {situation.replace('|', '/')} | `{name}` | {why} |")
    readme.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")   # the row first, then the move
    try:
        source.rename(target)
    except OSError:
        readme.write_text(before, encoding="utf-8", newline="\n")
        raise
    print(f"moved to {target.relative_to(ROOT).as_posix()}; its row is in README.md under {PRESET_TABLE[4:]}")
    print(f"git sees a delete and a new file: git add {source.relative_to(ROOT).as_posix()} {target.relative_to(ROOT).as_posix()} README.md")
    return lint(str(target))


def move_plan(old: str, new: str) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    """What moving piece `old` to `new` renames, as (old, new) paths under loadout/ (the folder, then each script
    named after it), and the text swaps that carry every reference along: its path, its path as quoted segments
    ("page" / "page.stranger"), its name, its module name. Longest first, so a path is swapped before its name."""
    a, b = piece_parts(old), piece_parts(new)
    folder = ROOT / "loadout" / Path(*a)
    mod_a, mod_b = re.sub(r"[.+-]", "_", a[-1]), re.sub(r"[.+-]", "_", b[-1])
    moves = [("/".join(["loadout", *a]), "/".join(["loadout", *b]))]
    moves += [(f"{moves[0][0]}/{f.name}", f"{moves[0][1]}/{mod_b}{f.name[len(mod_a):]}")
              for f in sorted(folder.glob(mod_a + "*")) if f.is_file() and mod_a != mod_b]
    swaps = [(join.join(q + x + q for x in a[-n:]), join.join(q + x + q for x in b[-n:]))
             for n in range(len(a), 1, -1) for join, q in (("/", ""), (" / ", '"'))]
    swaps += [(a[-1], b[-1]), (mod_a, mod_b)]
    return moves, [(x, y) for x, y in swaps if x != y]


def move(old: str, new: str, words: str, make: bool = False, new_family: bool = False) -> int:
    """A piece to a new place or name, its old names kept in config/renames.txt (the layout guard refuses a move
    without them). Without --make: prints the renames.txt lines and every file a reference would change in, so Max
    can agree first. With --make: appends the lines, moves the folder and its scripts, rewrites the references."""
    a, b = piece_parts(old), piece_parts(new)
    folder = ROOT / "loadout" / Path(*a)
    if not (folder / "install.py").is_file():
        raise SystemExit(f"REFUSED: no piece at loadout/{'/'.join(a)} (no install.py there).")
    refusal = piece_refusal(new, new_family)
    if refusal and not (a[-1] == b[-1] and "Names are unique" in refusal):        # the same name in a new place
        raise SystemExit(refusal)
    if (ROOT / "loadout" / Path(*b)).exists():
        raise SystemExit(f"REFUSED: loadout/{'/'.join(b)} exists.")
    if len(words.strip()) < 3:
        raise SystemExit("REFUSED: the renames.txt line quotes Max's own words agreeing to the move; give them.")
    moves, swaps = move_plan(old, new)
    lines = [f'# {today()}, Max: "{words.strip()}"'] + [f"{x} -> {y}" for x, y in moves]
    listed = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True).stdout.split("\0")
    touched = {}
    for name in filter(None, listed):
        path = ROOT / name
        if name == "config/renames.txt" or not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        changed = text
        for x, y in swaps:
            changed = re.sub(r"(?<![\w.])" + re.escape(x) + r"(?![\w])", y, changed)
        if changed != text:
            touched[name] = changed
    print("config/renames.txt gets:\n  " + "\n  ".join(lines))
    print(f"references change in {len(touched)} file(s):\n  " + "\n  ".join(sorted(touched)))
    if not make:
        print("\nNothing moved. With Max's yes: the same command with --make.")
        return 0
    renames = ROOT / "config" / "renames.txt"
    renames.write_text(renames.read_text(encoding="utf-8").rstrip("\n") + "\n" + "\n".join(lines) + "\n",
                       encoding="utf-8", newline="\n")
    target = ROOT / moves[0][1]
    target.parent.mkdir(parents=True, exist_ok=True)
    folder.rename(target)
    for x, y in moves[1:]:
        (target / Path(x).name).rename(ROOT / y)
    for name, text in touched.items():                                                # a file inside moved with it
        at = dict(moves[1:]).get(name) or (moves[0][1] + name[len(moves[0][0]):] if name.startswith(moves[0][0] + "/") else name)
        (ROOT / at).write_text(text, encoding="utf-8", newline="\n")
    print(f"\nmoved. Then: git add -A {moves[0][0]} {moves[0][1]} config/renames.txt and the files above; "
          f"benchGHM.py --map; benchGHM.py --stacks changed; checkupGHM.py; the gate.")
    return 0


def prompt(slug: str, ref: str) -> int:
    """The message that starts a new session on one ticket, to paste into a new session (or send_message)."""
    ticket = find_ticket(slug, ref)
    nn, stem = f"{ticket['number']:02d}", ticket["path"].stem
    if stem not in frontier(slug, show=False):
        print(f"NOTE: {stem} is not on the frontier now (status {ticket.get('status', 'none')!r} or a blocker is "
              "open). The session will stop at step 2 unless that changes.\n")
    rel = lambda path: path.relative_to(ROOT).as_posix()
    print(fill("prompt.txt.tmpl", TICKET=rel(ticket["path"]), MAPMD=rel(ticket["path"].parent / "MAP.md"),
               MAP=slug, NN=stem))
    return 0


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
    new_family, make = "--new-family" in args, "--make" in args
    args = [a for a in args if a not in ("--new-family", "--make")]
    family, start_from = option(args, "--family", "drafts"), option(args, "--from")
    kind, blocked = option(args, "--type", "research"), option(args, "--blocked-by", "none")
    hook = option(args, "--hook")
    pattern = option(args, "--pattern", "fan-verify")
    verb, rest = args[0], args[1:]
    commands = {
        "steps": (1, steps),
        "piece": (2, lambda *a: make_piece(*a, new_family=new_family, hook=hook)),
        "stack": (2, make_stack),
        "plan": (1, lambda *a: plan(*a, make=make, new_family=new_family)),
        "preset": (2, lambda *a: make_preset(*a, family=family, start_from=start_from, new_family=new_family)),
        "map": (2, make_map),
        "ticket": (3, lambda *a: make_ticket(*a, kind=kind, blocked=blocked)),
        "frontier": (1, lambda *a: frontier(*a) and 0),
        "close": (3, close),
        "check-preset": (1, lint),
        "promote": (2, promote),
        "move": (3, lambda *a: move(*a, make=make, new_family=new_family)),
        "prompt": (2, prompt),
        "flow": (2, lambda *a: make_flow(*a, pattern=pattern)),
    }
    if verb not in commands:
        raise SystemExit(f"REFUSED: no command {verb!r}. Run makeGHM.py alone for the list.")
    count, run = commands[verb]
    if len(rest) != count:
        raise SystemExit(f"REFUSED: {verb} takes {count} argument(s); run makeGHM.py alone to see them.")
    return run(*rest) or 0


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
        (ROOT / "README.md").write_text(PRESET_TABLE + "\n\n| Situation | Preset | Why |\n|---|---|---|\n| a | `b` | c |\n"
                                        "\nafter\n", encoding="utf-8")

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
        sheet = ROOT / "plan.txt"
        sheet.write_text("# For a test.\nstack: planned | a test\nreads.fence\nkits/find/reads/reads.one | Reads one."
                         "\nkits/find/reads/reads.two | Reads two. | UserPromptSubmit\nkits/find/zap/zap.x | x\n", encoding="utf-8")
        bad += ["a plan with a refused line was made"] * runs("plan", str(sheet), "--make")
        bad += ["a refused plan wrote something"] * (ROOT / "loadout/kits/find/reads/reads.one").exists()
        sheet.write_text("\n".join(sheet.read_text(encoding="utf-8").splitlines()[:-1]) + "\n", encoding="utf-8")
        bad += ["a good plan was refused"] * (not runs("plan", str(sheet)))
        bad += ["a plan without --make wrote something"] * (ROOT / "loadout/kits/find/reads/reads.one").exists()
        bad += ["a plan was not made"] * (not runs("plan", str(sheet), "--make"))
        planned = ROOT / "loadout/stacks/planned.txt"
        lines = planned.read_text(encoding="utf-8").splitlines() if planned.is_file() else []
        bad += ["the plan's stack is wrong"] * (lines[:1] != ["# For a test."] or lines[-3:] != [
            "reads.fence", "kits/find/reads/reads.one", "kits/find/reads/reads.two"])
        bad += ["the plan's hook piece was not made"] * (not (ROOT / "loadout/kits/find/reads/reads.two/reads_two.py").is_file())
        bad += ["a plan was made twice"] * runs("plan", str(sheet), "--make")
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
        want = ["01-first", "03-hand-off"]
        bad += [f"frontier is {frontier('trial', False)}, not {want}"] * (frontier("trial", False) != want)
        bad += ["a ticket with no Resolution was closed"] * runs("close", "trial", "1", "done")
        first = vault / "trial" / "01-first.md"
        first.write_text(first.read_text() + "\n## Resolution\n\nYes.\n")
        bad += ["close failed"] * (not runs("close", "trial", "1", "Max said yes"))
        want = ["02-second", "03-hand-off"]
        bad += [f"after close, frontier is {frontier('trial', False)}, not {want}"] * (frontier("trial", False) != want)
        (vault / "trial" / "03-twin.md").write_text("type: task\nstatus: open\nblocked-by: none\n")
        (vault / "trial" / "04-late.md").write_text("type: task\nstatus: open\nblocked-by: 3\n")
        ready = frontier("trial", False)
        bad += ["a second ticket on a shared number was hidden"] * ("03-twin" not in ready)
        bad += ["a shared number counted as closed while one of its tickets is open"] * ("04-late" in ready)
        bad += ["close took a number two tickets share"] * runs("close", "trial", "3", "x")
        (vault / "trial" / "05-nohead.md").write_text("# 05 a page with no head lines\n")
        bad += ["a ticket with no head lines was read as open"] * ("05-nohead" in frontier("trial", False))
        bad += ["the decision is not in MAP.md"] * ("Max said yes" not in (vault / "trial" / "MAP.md").read_text())
        bad += ["hook piece was not made"] * (not runs("piece", "kits/find/reads/reads.hooked", "Says hi.",
                                                        "--hook", "UserPromptSubmit,SessionStart:startup|clear"))
        hooked = ROOT / "loadout/kits/find/reads/reads.hooked"
        both = [hooked / "install.py", hooked / "reads_hooked.py"]
        bad += ["a hook piece's two files are not both made and compiling"] * (not all(f.is_file() and _compiles(f) for f in both))
        bad += ["the hook piece's install does not wire its events"] * (
            both[0].is_file() and "{'UserPromptSubmit': '', 'SessionStart': 'startup|clear'}" not in both[0].read_text())
        bad += ["the hook piece's selftest does not fail on TODO"] * (both[1].is_file() and "TODO" not in both[1].read_text())
        bad += ["a made-up hook event was allowed"] * runs("piece", "kits/find/reads/reads.odd", "x", "--hook", "OnLunch")
        bad += ["an unmeasured preset was promoted"] * runs("promote", "draft-one", "when testing")
        moved = json.loads(draft.read_text())
        moved.update(pieces=["reads.fence"], workflow=["ok"], measured="sheet s, arm draft-one: -20% against bare, 6/6 RIGHT",
                     **{"for": "Testing it. More words."})
        draft.write_text(json.dumps(moved))
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                promote("draft-one", "when testing")
            except SystemExit as stop:
                bad.append(f"promote refused a measured preset: {stop}")
        readme = (ROOT / "README.md").read_text()
        bad += ["promote did not move the file"] * (draft.exists() or not (ROOT / "loadout/presets/use/draft-one.json").is_file())
        bad += ["promote's README row is not inside the table"] * (
            "| a | `b` | c |\n| when testing | `draft-one` | Testing it. |\n" not in readme)
        bad += ["a promoted preset was promoted again"] * runs("promote", "draft-one", "x")
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            prompt("trial", "2")
        bad += ["the session prompt does not name its ticket"] * ("workshop/vaults/wayfinder/trial/02-second.md" not in said.getvalue())
        bad += ["the session prompt does not say how to close"] * ("makeGHM.py close trial 02-second" not in said.getvalue())
        fence = ROOT / "loadout/kits/find/reads/reads.fence"
        (fence / "reads_fence.py").write_text('"""reads.fence"""\n', encoding="utf-8")
        (ROOT / "loadout/stacks/moving.txt").write_text("kits/find/reads/reads.fence\n", encoding="utf-8")
        (ROOT / "user.py").write_text('p = K / "reads" / "reads.fence"\nimport reads_fence\nfind_piece("reads.fence")\n'
                                      'not reads.fences\n', encoding="utf-8")
        (ROOT / "config").mkdir(exist_ok=True)
        (ROOT / "config/renames.txt").write_text("# old\n", encoding="utf-8")
        subprocess.run(["git", "init", "-q"], cwd=ROOT)
        subprocess.run(["git", "add", "-A"], cwd=ROOT)
        bad += ["move moved without --make"] * (not runs("move", "kits/find/reads/reads.fence", "kits/find/reads/reads.gate", "yes")
                                                or not fence.is_dir())
        bad += ["move went without Max's words"] * runs("move", "kits/find/reads/reads.fence", "kits/find/reads/reads.gate", "", "--make")
        bad += ["move made a new family without --new-family"] * runs("move", "kits/find/reads/reads.fence", "kits/find/other/other.x", "yes", "--make")
        bad += ["move failed"] * (not runs("move", "kits/find/reads/reads.fence", "kits/find/reads/reads.gate", "yes move it", "--make"))
        gate = ROOT / "loadout/kits/find/reads/reads.gate"
        user = (ROOT / "user.py").read_text(encoding="utf-8")
        bad += ["move left the folder or script behind"] * (fence.exists() or not (gate / "reads_gate.py").is_file())
        bad += ["move missed a reference"] * (user != 'p = K / "reads" / "reads.gate"\nimport reads_gate\nfind_piece("reads.gate")\n'
                                              'not reads.fences\n' or (gate / "reads_gate.py").read_text() != '"""reads.gate"""\n'
                                              or (ROOT / "loadout/stacks/moving.txt").read_text() != "kits/find/reads/reads.gate\n")
        bad += ["move's renames.txt lines are wrong"] * ((ROOT / "config/renames.txt").read_text().splitlines()[1:] != [
            f'# {today()}, Max: "yes move it"', "loadout/kits/find/reads/reads.fence -> loadout/kits/find/reads/reads.gate",
            "loadout/kits/find/reads/reads.fence/reads_fence.py -> loadout/kits/find/reads/reads.gate/reads_gate.py"])
        bad += ["flow was not made"] * (not runs("flow", "doubt-sieve", "Checks every claim twice."))
        flow = ROOT / ".claude/workflows/doubt-sieve.js"
        lint_flow = flowGHM.lint(flow.read_text(encoding="utf-8")) if flow.is_file() else []
        bad += ["a made workflow does not fail its lint on TODO"] * (not any("TODO" in m for _, m in lint_flow))
        filled = flow.read_text(encoding="utf-8").replace("TODO", "filled") if flow.is_file() else ""
        bad += ["a filled-in workflow template does not lint clean: " + str(flowGHM.lint(filled))] * bool(
            [m for level, m in flowGHM.lint(filled) if level != "NOTE"])
        bad += ["a workflow was made twice"] * runs("flow", "doubt-sieve", "again")
        for shape in PATTERNS:
            made = f"shape-{shape}"
            bad += [f"flow --pattern {shape} was not made"] * (not runs("flow", made, "A shape.", "--pattern", shape))
            js = ROOT / f".claude/workflows/{made}.js"
            if not js.is_file():
                continue
            text = js.read_text(encoding="utf-8")
            bad += [f"pattern {shape} does not fail its lint on TODO"] * (not any("TODO" in m for _, m in flowGHM.lint(text)))
            filled = text.replace("TODO", "filled")
            fixed = json.loads(js.with_name(f"{made}.fixture.json").read_text(encoding="utf-8"))
            found, got = flowGHM.dry_run(filled, fixed["args"], fixed["stubs"]) if shutil.which("node") else ([], None)
            bad += [f"pattern {shape}'s fixture leaves a phase with no agent"] * bool(got and {
                c["phase"] for c in got["calls"]} != set(re.findall(r"title: '([^']+)'", flowGHM.meta_block(filled) or "")))
            bad += [f"pattern {shape}, filled in, with its fixture: {m}" for level, m in
                    flowGHM.lint(filled) + found + flowGHM.prompt_holes(got) + flowGHM.coverage(filled, got)
                    + flowGHM.chaos(filled, fixed["args"], fixed["stubs"], got) if level != "NOTE"]
        bad += ["an unknown pattern was allowed"] * runs("flow", "shape-x", "x", "--pattern", "nope")
        bad += ["a bad workflow name was allowed"] * runs("flow", "Doubt Sieve", "x")
        with contextlib.redirect_stdout(io.StringIO()):
            bad += ["flowGHM.py --selftest fails (a saved workflow no longer lints clean?)"] * (flowGHM.selftest() != 0)
            bad += ["opsGHM.py --selftest fails (an operator no longer composes clean)"] * (opsGHM.selftest() != 0)
        bad += ["a step list is missing"] * (not all(runs("steps", k) for k in STEPS))
        bad += ["a bad name was allowed"] * runs("stack", "Bad Name", "x")
        bad += ["`..` in a piece path was allowed"] * runs("piece", "kits/../x/x.y", "x", "--new-family")
        bad += ["`..` in a preset family was allowed"] * runs("preset", "fam-out", "x", "--family", "../../out")
        bad += ["an unknown preset family was made without --new-family"] * runs("preset", "fam-new", "x", "--family", "zz")
        bad += ["a backslash went into a docstring"] * runs("piece", "kits/find/reads/reads.esc", "Says \\N")
        edge = vault / "edge"
        edge.mkdir()
        (edge / "MAP.md").write_text("# edge\n", encoding="utf-8")
        (edge / "01-blank.md").write_text("type: task\nstatus:\nblocked-by: 2\n", encoding="utf-8")
        (edge / "02-late.md").write_text("# Late\n\nSome words.\n\nmore\n\ntype: task\nstatus: open\nblocked-by: none\n"
                                         "\n## Question\nstatus: not this\n", encoding="utf-8")
        (edge / "03-year.md").write_text("type: task\nstatus: open\nblocked-by: 2 (see 2024 pricing)\n", encoding="utf-8")
        known = tickets("edge")
        bad += ["a blank status: swallowed the next line"] * (known["01-blank"].get("blocked-by") != "2")
        bad += ["head lines after a title were not read"] * (known["02-late"].get("status") != "open")
        bad += ["a year in blocked-by was read as a blocker"] * (blockers(known["03-year"]) != [2])
        bad += ["frontier is wrong on the edge map"] * (frontier("edge", show=False) != ["02-late"])
        (edge / "02-late.md").write_text((edge / "02-late.md").read_text() + "\n## Resolution\nx\n", encoding="utf-8")
        (edge / "MAP.md").unlink()
        (edge / "MAP.md").mkdir()                         # MAP.md unreadable: close must change nothing
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            try:
                close("edge", "02", "x")
            except (SystemExit, OSError):
                pass
        bad += ["close wrote the ticket when MAP.md could not be read"] * ("closed" in (edge / "02-late.md").read_text())
        nested = ROOT / "use" / "loadout" / "presets" / "experiments" / "x" / "n.json"
        nested.parent.mkdir(parents=True)
        nested.write_text(json.dumps({"name": "n"}))
        bad += ["an experiments/ preset under a folder named use was judged as use/"] * any(
            "in use/" in f for f in check_preset(nested))
    finally:
        shutil.rmtree(ROOT, ignore_errors=True)
        ROOT = real
    for item in bad:
        print("  " + item)
    print("MAKEGHM FAILED" if bad else f"MAKEGHM OK (piece, hook piece, stack, plan, preset, promote, move, map, ticket, frontier, close, prompt, flow, lint; {len(STEPS)} checklists)")
    return 1 if bad else 0


def _compiles(path: Path) -> bool:
    try:
        compile(path.read_text(encoding="utf-8"), str(path), "exec")
        return True
    except SyntaxError:
        return False


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
