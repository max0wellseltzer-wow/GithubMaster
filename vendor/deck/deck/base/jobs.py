"""The map of Deck by job: what a person or a model wants to do, and the commands and tools that do it.

One table drives four things, so they cannot drift apart: the screen `deck` shows alone, `deck help JOB`, the MCP
tools a session sees by default (each job's `tools`), and how `deck_tool` groups every other tool.
"""
import difflib
import re

# Listed by default (5 + deck_tool): the ones a session uses without a task. Max's PC, 14 days to 2026-12-06: 2 calls
# of the 15 then listed, the rest never; every other tool stays one deck_tool call away (Max, 2026-12-07).
# key, the job in plain words, the commands shown on the start screen, the MCP tools listed by default,
# and every command (first word) that belongs to the job, for `deck help JOB` and deck_tool's groups.
JOBS = (
    ("see", "See where things stand",
     (("board", "everything on one page"), ("brief", "the short page a session reads first")),
     ("deck_brief",),
     "board brief standup pulse history runs journal saved rent card tree scoreboard shipped os exit exits inbox sitrep cards"),
    ("work", "Start or switch work",
     (("task add TITLE", "a new task"), ("start ID", "make it its project's active task")),
     (),
     "project focus task tasks start done park flows flow claim plan after gate timebox scope reopen premortem pipe pipes input"),
    ("step", "Do the next step",
     (("next --go", "runs the step and ticks it when it passes"), ("step-done N", "a step done by hand")),
     (),
     "next step step-done checklist ready now selfcheck when"),
    ("pass", "Stop and pass it on",
     (("handoff TEXT", "the next session starts from this"), ("log TEXT", "one line every session sees")),
     ("deck_handoff", "deck_log"),
     "handoff log retire archive packet packets aar ask-max asks reply showmax mail"),
    ("remember", "Remember and find things",
     (("note KEY TEXT", "save it"), ("recall WORDS", "find it again, best first")),
     ("deck_note", "deck_recall"),
     "note find get notes unnote recall memory lessons ask answer questions decide decisions workset lib graph "
     "vault packs coedit links review"),
    ("run", "Run a saved command list",
     (("strings", "the lists"), ("run NAME", "run one")),
     (),
     "strings show run queue approve drop worker sys autorun trim bank"),
    ("sessions", "Sessions and the edit slot",
     (("sessions", "who is working"), ("slot", "who may edit now (one at a time)")),
     (),
     "sessions name hold wake forget tidy slot tell yield give wait lock freeze route live speed init clock fork forks join"),
    ("fix", "Something wrong?",
     (("doctor", "every check, each with its fix"), ("trust", "can Deck be leaned on now, measured")),
     (),
     "doctor trust errors chaos andon flaky bisect lint undo unblock"),
    ("brace", "Spare the model work",
     (("lace", "braces: on/off, what each did"), ("lace census", "where turns go")),
     (),
     "lace router cascade"),
)

SETUP = (("install --everywhere", "every new Claude session gets Deck"), ("app", "the window"))
FOR_AI = (("guide", "how to work with Deck"), ("mcp", "Deck as tools"))


def core_tools() -> tuple:
    return tuple(t for j in JOBS for t in j[3])


def job(key: str):
    return next((j for j in JOBS if j[0] == key), None)


def start_screen() -> str:
    lines = ["deck: one control panel for the user and every Claude session. What do you want to do?", ""]
    for _, title, cmds, _, _ in JOBS:
        for i, (c, what) in enumerate(cmds):
            lines.append(f" {title if i == 0 else '':<28} deck {c:<16} {what}")
    lines.append("")
    lines.append(" Set up:     " + "   ".join(f"deck {c} ({w})" for c, w in SETUP))
    lines.append(" For an AI:  " + "   ".join(f"deck {c} ({w})" for c, w in FOR_AI))
    lines.append(" More:       deck help JOB (" + ", ".join(j[0] for j in JOBS) + ")  deck help: all")
    return "\n".join(lines)


def _first_word(seg: str) -> str:
    seg = seg.strip()
    return seg.split()[0] if seg else ""


def help_for(key: str, full_help: str) -> str:
    """The lines of the full help whose command belongs to the job (with their continuation lines)."""
    j = job(key)
    if not j:
        return search(key, full_help)
    words = set(j[4].split()) | set(_plugin_jobs().get(key, ()))
    out, keep = [f"{j[1]}  (deck help {key})", ""], False
    for line in full_help.splitlines()[1:]:
        if not line.strip():
            keep = False
            continue
        if line.startswith(" ") and not line.startswith("  "):
            keep = any(_first_word(seg) in words for seg in line.split("|"))
        elif not line.startswith(" "):
            keep = False
        if keep:
            out.append(line)
    return "\n".join(out)


def _plugin_jobs() -> dict:
    """{job: [plug-in names]}: a plug-in (deck/commands/) says its own job, so this table needs no edit for it."""
    from deck.base import plugins
    return plugins.by_job()


def group_of(tool: str) -> str:
    word = tool[len("deck_"):].split("_")[0].replace("_", "-")
    for key, _, _, _, words in JOBS:
        if word in words.split():
            return key
    whole = tool[len("deck_"):].replace("_", "-")
    return next((k for k, names in _plugin_jobs().items() if whole in names), "more")


def commands(full_help: str) -> set:
    """Every command word the full help names at the start of a line or after a |."""
    words = set()
    for line in full_help.splitlines():
        if line.startswith(" ") and not line.startswith("  "):
            words |= {w for w in (_first_word(seg) for seg in line.split("|")) if re.fullmatch(r"[a-z0-9][a-z0-9-]*", w)}
    return words


def search(word: str, full_help: str) -> str:
    """`deck help WORD` for a word that is not a job: the help lines of that command, or of commands whose text
    names it, or the nearest command names. Every command is one `deck help` away, whichever job it is in."""
    lines, blocks, cur = full_help.splitlines()[1:], [], []
    for line in lines:
        if line.startswith(" ") and not line.startswith("  "):
            if cur:
                blocks.append(cur)
            cur = [line]
        elif line.startswith("  ") and cur:
            cur.append(line)
        else:
            if cur:
                blocks.append(cur)
            cur = []
    if cur:
        blocks.append(cur)
    w = word.lower()
    own = [b for b in blocks if any(_first_word(seg) == w for seg in b[0].split("|"))]
    hits = own or [b for b in blocks if w in " ".join(b).lower()][:12]
    if hits:
        return "\n".join(x for b in hits for x in b)
    near = difflib.get_close_matches(w, sorted(commands(full_help)), n=4, cutoff=0.6)
    return (f"deck help: nothing named {word}." + (f" Did you mean: {', '.join(near)}?" if near else "") +
            " Jobs: " + ", ".join(x[0] for x in JOBS) + ". Every command: deck help")


def nearest(cmd: str, full_help: str, more=()) -> str:
    near = difflib.get_close_matches(cmd, sorted(commands(full_help) | set(more)), n=3, cutoff=0.6)
    return f" Did you mean: {', '.join(near)}?" if near else ""
