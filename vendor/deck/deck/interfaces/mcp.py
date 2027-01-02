"""Deck as an MCP server (stdio, JSON-RPC 2.0, one message per line). Standard library only.

Any MCP client (Claude Code, Claude Desktop, other LLM tools) gets Deck's control panel as tools: deck_board,
deck_next, deck_log, deck_handoff, ... Each tool runs the same command as the `deck` CLI, so rules (Max-only
commands, holds, confirm strings) are the same for a person and a model. `deck install FOLDER` registers it in
FOLDER/.mcp.json; by hand: {"mcpServers": {"deck": {"command": "python", "args": ["-B", "<deck>/deck/mcprun.py"]}}}
(or "-P", "-m", "deck", "mcp" when deck is pip-installed).
"""
import io
import json
import os
import sys
from contextlib import redirect_stdout

from deck import __version__
from deck.base import cli, core
from deck.base import args as deck_args

# name: (description, {param: (json type, description, required)}, argv builder)
S, I, B, A, O = "string", "integer", "boolean", "array", "object"


def _opt(flag, v):
    return [flag, str(v)] if v not in (None, "", []) else []


def _globs(text: str) -> list:
    g = text.split()
    if not g:
        raise ValueError("paths is empty; give at least one glob")
    return g


def _active(d):
    if d.get("task"):
        return d["task"]
    t = core.session_task(core.state(), d.get("session") or deck_args.sid())
    if not t:
        raise ValueError("no active task; give task")
    return t["id"]


TOOLS = {
    "deck_guide": ("How to work with Deck. Read once at the start.", {}, lambda d: ["guide"]),
    "deck_brief": ("The short page: focus project, active task, its next step, the last handoff, your status. "
                   "Read this first instead of opening files.", {}, lambda d: ["brief"]),
    "deck_board": ("The whole control panel on one page: projects, open tasks with progress, sessions, queue, recent "
                   "log. json=true returns data.", {"json": (B, "return JSON", False)},
                   lambda d: ["board"] + (["--json"] if d.get("json") else [])),
    "deck_next": ("The next step of your task. go=true runs the step's string (if it has one) and ticks the step "
                  "when it passes.", {"go": (B, "run the step's string", False), "task": (S, "task id, default yours", False)},
                  lambda d: ["next"] + (["--go"] if d.get("go") else []) + _opt("--task", d.get("task"))),
    "deck_step_done": ("Tick step N of a task (default: your task).",
                       {"n": (I, "step number", True), "task": (S, "task id", False)},
                       lambda d: ["step-done", _active(d), str(d["n"])]),
    "deck_step_add": ("Add a step to a task (default: your task). run names a string that does it.",
                      {"text": (S, "the step", True), "run": (S, "string name", False), "task": (S, "task id", False),
                       "expect": (S, "a file that must exist before the step can be ticked", False),
                       "verify": (B, "a second session or the user must tick it too", False)},
                      lambda d: ["step", _active(d), d["text"]] + _opt("--run", d.get("run")) + _opt("--expect", d.get("expect"))
                      + (["--verify"] if d.get("verify") else [])),
    "deck_log": ("One line in the log every session and the user read: what you did or found.",
                 {"text": (S, "one short line", True)}, lambda d: ["log", d["text"]]),
    "deck_decide": ("Record a closed decision (do not reopen): it reaches the card of every session on matching work.",
                    {"text": (S, "what was decided", True), "why": (S, "the reason, one line", False)},
                    lambda d: ["decide", d["text"]] + _opt("--why", d.get("why"))),
    "deck_decisions": ("The decisions already made: read them instead of re-deciding.", {},
                       lambda d: ["decisions"]),
    "deck_handoff": ("Before you stop: what changed and what is left (Done: ... Left: ... Watch: ...). The next "
                     "session's brief starts with it. Read the last handoff before writing yours.",
                     {"text": (S, "where the work stands", True), "task": (S, "task id", False),
                      "force": (B, "replace another session's handoff on purpose", False)},
                     lambda d: ["handoff", d["text"]] + _opt("--task", d.get("task"))
                     + (["--force"] if d.get("force") else [])),
    "deck_tasks": ("Open tasks of the focus project (all=true: every task).", {"all": (B, "every task", False)},
                   lambda d: ["tasks"] + (["--all"] if d.get("all") else [])),
    "deck_task_add": ("Add a task to the focus project (the user starts it). flow copies a workflow's steps.",
                      {"title": (S, "task title", True), "flow": (S, "flow name (deck_flows)", False),
                       "paths": (S, "space separated globs the task may edit", False),
                       "steps": (A, "extra steps", False), "project": (S, "project, default focus", False)},
                      lambda d: ["task", "add", d["title"]] + _opt("--flow", d.get("flow")) + _opt("--paths", d.get("paths"))
                      + _opt("--project", d.get("project")) + sum((["--step", x] for x in d.get("steps") or []), [])),
    "deck_task_paths": ("The user only (unless agent_may): set the globs a task may edit.",
                        {"task": (S, "task id", True), "paths": (S, "space separated globs", True)},
                        lambda d: ["task", "paths", d["task"]] + _globs(d["paths"])),
    "deck_done": ("Mark a task done, with a note. Sessions on it are held.",
                  {"task": (S, "task id", True), "note": (S, "what was done", False)},
                  lambda d: ["done", d["task"]] + ([d["note"]] if d.get("note") else [])),
    "deck_claim": ("Move this session to task ID (it is held unless that task is active).",
                   {"task": (S, "task id", True), "session": (S, "session id if not in env", False)},
                   lambda d: ["claim", d["task"]] + _opt("--session", d.get("session"))),
    "deck_flows": ("Reusable workflows (named step lists) for deck_task_add flow=.", {}, lambda d: ["flows"]),
    "deck_strings": ("Named command lists you can run with deck_run.", {}, lambda d: ["strings"]),
    "deck_run": ("Run a string. Confirm strings and desktop-only strings are queued for the user (exit 3); that is fine.",
                 {"name": (S, "string name", True), "args": (O, "NAME=VALUE fill-ins", False),
                  "wait": (I, "seconds to wait for a busy lock", False)},
                 lambda d: ["run", d["name"]] + [f"{k}={v}" for k, v in (d.get("args") or {}).items()]
                 + _opt("--wait", d.get("wait"))),
    "deck_note": ("Save a note in shared memory. On a key that exists it is a revision: the old text is kept.",
                  {"key": (S, "short key", True), "text": (S, "the note", True), "tags": (A, "tags", False),
                   "because": (S, "on a revision: why the old text no longer holds", False),
                   "files": (A, "files the note is about: it is marked maybe stale when they change", False)},
                  lambda d: ["note", d["key"], d["text"]] + sum((["--tag", x] for x in d.get("tags") or []), [])
                  + _opt("--because", d.get("because")) + sum((["--file", x] for x in d.get("files") or []), [])),
    "deck_find": ("Search notes, tasks and the log. Prints NOT IN DECK when nothing matches.",
                  {"words": (S, "words, all must match", True)}, lambda d: ["find"] + d["words"].split()),
    "deck_get": ("Read one note (counts as a use: notes you open rank higher next time). history=true: its "
                 "earlier versions.", {"key": (S, "note key", True), "history": (B, "earlier versions too", False)},
                 lambda d: ["get", d["key"]] + (["--history"] if d.get("history") else [])),
    "deck_recall": ("Memory ranked by how well it matches, how often sessions used it, and how recent it is: notes, "
                    "episodes (how earlier tasks went), decisions. Prints NOTHING IN MEMORY MATCHES when none do.",
                    {"words": (S, "a few words for what you need", True), "n": (I, "how many, default 5", False),
                     "tag": (S, "only notes with this tag (episode, decision, ...)", False)},
                    lambda d: ["recall", *d["words"].split()] + _opt("--n", d.get("n")) + _opt("--tag", d.get("tag"))),
    "deck_memory": ("How memory is doing: most used, cold (shown, never opened), stale, near duplicates.",
                    {"json": (B, "return JSON", False)}, lambda d: ["memory"] + (["--json"] if d.get("json") else [])),
    "deck_memory_eval": ("What memory saves: reads and tokens before the first edit, sessions Deck primed with memory "
                         "vs not, and how often a shown note is opened.", {}, lambda d: ["memory", "eval"]),
    "deck_ask": ("Record an open question: something nobody knows yet. It rides on the card of matching work until "
                 "answered. A handoff's 'Watch:' becomes one by itself.",
                 {"text": (S, "the question", True), "task": (S, "task id, default yours", False)},
                 lambda d: ["ask", d["text"]] + _opt("--task", d.get("task"))),
    "deck_answer": ("Answer an open question (key from deck_questions or the card): it becomes a fact.",
                    {"key": (S, "question key, e.g. q-T5-1", True), "text": (S, "the answer", True)},
                    lambda d: ["answer", d["key"], d["text"]]),
    "deck_questions": ("Open questions, newest last.", {}, lambda d: ["questions"]),
    "deck_coedit": ("Files that usually change together with FILE, from every session's edits: check them before you "
                    "commit.", {"file": (S, "a file path as the task names it", True)},
                    lambda d: ["coedit", d["file"]]),
    "deck_workset": ("The files a task (T5) or session read and edited, most edited first: start there instead of "
                     "searching.", {"of": (S, "task id or session id, default this session", False)},
                     lambda d: ["workset"] + ([d["of"]] if d.get("of") else [])),
    "deck_history": ("The last N log lines.", {"n": (I, "how many, default 15", False)},
                     lambda d: ["history"] + ([str(d["n"])] if d.get("n") else [])),
    "deck_sessions": ("Every session: label, desktop/cloud, working/held, task, resume link.", {},
                      lambda d: ["sessions"]),
    "deck_name": ("Give a session a short label (shown on the board and in the log).",
                  {"session": (S, "session id or prefix", True), "label": (S, "label", True)},
                  lambda d: ["name", d["session"], d["label"]]),
    "deck_queue": ("Strings waiting for the user or a desktop worker.", {}, lambda d: ["queue"]),
    "deck_lib_find": ("Find in Deck's library (skills, hooks, MCPs, agents, strings, flows, docs, tools...): one line "
                      "each, only real matches. Load one with deck_lib_get.",
                      {"words": (S, "a few words for what you need", True), "kind": (S, "optional kind (deck lib kinds)", False)},
                      lambda d: ["lib", "find", *d["words"].split()] + (["--kind", d["kind"]] if d.get("kind") else [])),
    "deck_lib_get": ("Load one library entry, a page (4000 characters) at a time.",
                     {"name": (S, "entry name from deck_lib_find", True), "page": (S, "page number, 1 first", False)},
                     lambda d: ["lib", "get", d["name"]] + ([str(d["page"])] if d.get("page") else [])),
    "deck_graph_find": ("Find code by name in the code graph (graphify) of every repo: symbol, file:line, link count. "
                        "Use before grep. FILE.NAME works (core.brief).",
                        {"words": (S, "a symbol name or a few words", True), "repo": (S, "one repo only", False)},
                        lambda d: ["graph", "find", *d["words"].split()] + _opt("--repo", d.get("repo"))),
    "deck_graph_near": ("What a symbol calls, imports and contains, and what calls it, from the code graph.",
                        {"name": (S, "symbol (FILE.NAME works)", True), "repo": (S, "one repo only", False)},
                        lambda d: ["graph", "near", d["name"]] + _opt("--repo", d.get("repo"))),
    "deck_graph_fresh": ("Each repo's code graph: fresh, stale (code changed since built) or none.", {},
                         lambda d: ["graph", "fresh"]),
    "deck_vault_links": ("An Obsidian note's links out and backlinks, in any vault of any repo.",
                         {"note": (S, "note name or path", True)}, lambda d: ["vault", "links", d["note"]]),
    "deck_mods": ("Every plugin, marketplace plugin and mod in the repos, whether it is on here, and how to turn it on.",
                  {}, lambda d: ["mods"]),
    "deck_packs": ("Find in brain's fractal-memory packs (core, handoffs, skills): pack, key, first line. "
                    "Load a node with key and pack.",
                    {"words": (S, "a few words", False), "pack": (S, "pack name, to load a key", False),
                     "key": (S, "the key to load", False)},
                    lambda d: ["packs", "get", d["pack"], d["key"]] if d.get("key") and d.get("pack")
                    else ["packs", *str(d.get("words") or "").split()]),
    "deck_slot": ("Who holds the slot (deep work: edits, shell writes, git moves) and each session's context size.", {},
                  lambda d: ["slot"]),
    "deck_wait": ("Wait for the slot without spending turns: returns when this session holds it (or after max "
                  "seconds). Use it when an edit was refused because another session holds the slot.",
                  {"max": (I, "seconds to wait, default 600", False), "session": (S, "session id if not in env", False)},
                  lambda d: ["wait"] + _opt("--max", d.get("max")) + _opt("--session", d.get("session"))),
    "deck_saved": ("Tokens Deck kept out of contexts by code: long outputs cut, rebirths.", {},
                   lambda d: ["saved"]),
    "deck_tell": ("Give a session an instruction; it gets it mid-response once it holds the slot.",
                  {"session": (S, "session id or prefix", True), "text": (S, "the instruction", True)},
                  lambda d: ["tell", d["session"], d["text"]]),
    "deck_route": ("Which model and effort a task should go to (its kind's cheapest proven model, else the cheapest "
                   "still being tried), or with no task which scheduling algorithm Deck uses now and why.",
                   {"task": (S, "the task in a few words; empty for the scheduling algorithm", False)},
                   lambda d: ["route", "pick", d["task"]] if d.get("task") else ["route", "policy"]),
    "deck_start": ("Make a task its project's one active task (other projects' tasks go on); task=next: the first "
                   "open task of the focus project.", {"task": (S, "task id, or next", True)},
                   lambda d: ["start", d["task"]]),
    "deck_bt": ("Run a behavior tree: strings with fallbacks, retries and conditions, no model. args='NAME [--dry] [K=V]'; no args lists them.",
               {"args": (S, "words after `deck bt`", False)},
               lambda d: ["bt"] + str(d.get("args") or "").split()),
    "deck_cascade": ("Ask haiku first; a check in code (any|json[:K]|re:P|py|agree|string:NAME) decides; sonnet, then opus only on failure. args='QUESTION --check C' or 'stats'.",
               {"args": (S, "words after `deck cascade`", False)},
               lambda d: ["cascade"] + str(d.get("args") or "").split()),
    "deck_knot": ("Several looks in ONE call (saves a turn per look): stages joined by | or 'then', e.g. "
                  "'find slot give | files | top 3 | outline', 'find admit then files then show admit'. Verbs: find, "
                  "map, where, outline, show, files, top N, grep W, drop W, defs, count.",
                  {"line": (S, "the knot line", True)},
                  lambda d: ["knot"] + str(d.get("line") or "").split()),
    "deck_router": ("Semantic router: no args = what every routing build decided (subagent models, misroutes, meaning "
                    "cache, injection screen, egress catches, effort); 'try TEXT' = every decision for one ask; "
                    "'redact TEXT'; 'cache find Q'; 'local'; 'screen'.",
                    {"args": (S, "words after `deck router`", False)},
                    lambda d: ["router"] + __import__("deck.brace.router").router.mcp_args(str(d.get("args") or ""))),
    "deck_q": ("Ask Deck's records one question instead of reading JSON or logs: args='SOURCE [FIELD OP VALUE]... "
               "[by FIELD] [count] [last N] [fields A,B]', e.g. 'runs ok = false last 5', 'fired by brace'.",
               {"args": (S, "words after `deck q`", True)},
               lambda d: ["q"] + str(d.get("args") or "").split()),
    "deck_lace": ("The braces that take work off you (deck/lace/): which are on, what each did, and each one's commands "
                  "(e.g. args='laws', 'census', 'cells show', 'transpose apply E3', 'polltrap wait -- CMD').",
                  {"args": (S, "words after `deck lace`", False)},
                  lambda d: ["lace"] + str(d.get("args") or "").split()),
    "deck_standup": ("What happened since N hours (default 24): done, now, decided, handoffs, failed runs, blockers.",
                     {"hours": (I, "hours back, default 24", False)}, lambda d: ["standup"] + _opt("--hours", d.get("hours"))),
    "deck_pulse": ("Flow metrics: lead time, throughput, work in progress, Little's law, aging tasks, run health.", {},
                   lambda d: ["pulse"]),
    "deck_premortem": ("Before starting a task: imagine it failed and list the likely whys Deck already knows "
                       "(similar episodes, log failures, broken strings, binding decisions, missing guards).",
                       {"task": (S, "task id, default yours", False)},
                       lambda d: ["premortem"] + ([d["task"]] if d.get("task") else [])),
    "deck_ready": ("Which tasks can start now (their prerequisites are done), most unblocking first.", {},
                   lambda d: ["ready"]),
    "deck_after": ("Task waits for other tasks: deck start refuses it until they are done.",
                   {"task": (S, "task id", True), "before": (A, "task ids it waits for", True),
                    "remove": (B, "remove these instead", False)},
                   lambda d: ["after", d["task"], *d["before"]] + (["--remove"] if d.get("remove") else [])),
    "deck_scope": ("Before editing: may these files be edited on your task? Which glob lets each in; protected or not.",
                   {"files": (A, "file paths", True), "task": (S, "task id, default yours", False)},
                   lambda d: ["scope", *d["files"]] + _opt("--task", d.get("task"))),
    "deck_andon": ("Pull the andon cord: something is wrong enough that all work must stop (every working session is "
                   "held until the user clears it). Use only for real trouble: broken main, data at risk, wrong direction.",
                   {"text": (S, "what is wrong, one line", True)}, lambda d: ["andon", d["text"]]),
    "deck_flaky": ("Strings whose runs flip between pass and fail, or are broken: their result says little.", {},
                   lambda d: ["flaky"]),
    "deck_review": ("Notes due for a truth check (spaced re-checking). With key and verdict ok|stale|gone, record "
                    "the check; stale with text revises the note.",
                    {"key": (S, "note key", False), "verdict": (S, "ok, stale or gone", False),
                     "text": (S, "new text for a stale note", False)},
                    lambda d: ["review"] + ([d["key"], d.get("verdict") or ""] if d.get("key") else [])
                    + ([d["text"]] if d.get("text") else [])),
    "deck_doctor": ("Health check of this Deck: files, strings, flows, task gates and dependencies, live link, hooks.",
                    {}, lambda d: ["doctor"]),
    "deck_bisect": ("Find the commit that broke something: git bisect in a temporary worktree (your checkout never "
                    "moves). cmd exits 0 on a good commit.",
                    {"good": (S, "a known good revision", True), "bad": (S, "a bad revision, default HEAD", False),
                     "cmd": (S, "shell command that tests a commit", False), "string": (S, "or a string's steps", False)},
                    lambda d: ["bisect", "--good", d["good"]] + _opt("--bad", d.get("bad")) + _opt("--string", d.get("string"))
                    + (["--", d["cmd"]] if d.get("cmd") else [])),
    "deck_notam": ("Post a notice every session's brief shows until it expires (CI down, freeze, a gotcha). No text: "
                   "list the live ones.", {"text": (S, "the notice", False), "hours": (I, "hours it lasts, default 24", False)},
                   lambda d: ["notam"] + ([d["text"]] if d.get("text") else []) + _opt("--hours", d.get("hours"))),
    "deck_aar": ("After-action review of a task: planned vs happened, the gap, slowest step, what to keep.",
                 {"task": (S, "task id, default yours", False)}, lambda d: ["aar"] + ([d["task"]] if d.get("task") else [])),
    "deck_reopen": ("A done task turned out not done: back to todo, with why (its episode keeps the note).",
                    {"task": (S, "task id", True), "why": (S, "why it is reopened", True)},
                    lambda d: ["reopen", d["task"], d["why"]]),
    "deck_intent": ("Set why a task exists (commander's intent); the brief shows it.",
                    {"task": (S, "task id", True), "text": (S, "the intent, one line", True)},
                    lambda d: ["intent", d["task"], d["text"]]),
    "deck_entropy": ("Loose ends as one number: stale queue, long holds, step-less or old tasks, duplicates, broken strings.",
                     {}, lambda d: ["entropy"]),
    "deck_nearmiss": ("Refusals so far, by kind and by file: where sessions almost went wrong.", {}, lambda d: ["nearmiss"]),
    "deck_blindspots": ("Files inside the task's paths that no session on it ever opened: check them before calling it done.",
                        {"task": (S, "task id, default yours", False), "dir": (S, "root folder, default cwd", False)},
                        lambda d: ["blindspots"] + ([d["task"]] if d.get("task") else []) + _opt("--dir", d.get("dir"))),
    "deck_splits": ("Minutes per step across a flow's tasks (median and best), like speedrun splits.",
                    {"flow": (S, "flow name", True)}, lambda d: ["splits", d["flow"]]),
    "deck_checklist": ("Before work begins on a task: everything that must be true, checked in one breath.",
                       {"task": (S, "task id, default yours", False)},
                       lambda d: ["checklist"] + ([d["task"]] if d.get("task") else [])),
    "deck_discharge": ("A drafted handoff (Done / Left / Watch) from what Deck saw; check it, then deck_handoff.",
                       {"task": (S, "task id, default yours", False)},
                       lambda d: ["discharge"] + ([d["task"]] if d.get("task") else [])),
    "deck_understand": ("Reverse brief: say in one line what you think you are doing; Deck checks it against the "
                        "task, its next step, paths, holds and anti-goals.", {"text": (S, "your understanding", True)},
                        lambda d: ["understand", d["text"]]),
    "deck_duck": ("Rubber duck: say what is stuck. Deck logs it and shows the notes, decisions, log lines and "
                  "library entries that match, before you ask the user.", {"text": (S, "the stuck point", True)},
                  lambda d: ["duck", d["text"]]),
    "deck_appeal": ("A held session's one line to the user (why it should be woken); shown on the board.",
                    {"text": (S, "the appeal", True)}, lambda d: ["appeal", d["text"]]),
    "deck_setlist": ("The ready tasks in order with timeboxes and a running total.", {}, lambda d: ["setlist"]),
    "deck_playbook": ("Flows ranked by how their tasks went: done, reopened, lead time, gate pass rate.", {},
                      lambda d: ["playbook"]),
    "deck_corrections": ("Notes revised lately, old and new text: relearn what changed.",
                         {"days": (I, "days back, default 7", False)},
                         lambda d: ["corrections"] + _opt("--days", d.get("days"))),
    "deck_links": ("A note's [[links]] and the notes linking to it.", {"key": (S, "note key", True)},
                   lambda d: ["links", d["key"]]),
    "deck_kaizen": ("Log a process fix you noticed (how Deck or the workflow could be better). No text: list them.",
                    {"text": (S, "the fix, one line", False)}, lambda d: ["kaizen"] + ([d["text"]] if d.get("text") else [])),
    "deck_mm": ("What went wrong in the last N days: reopened tasks, andon pulls, holds, failed runs, revoked decisions.",
                {"days": (I, "days back, default 7", False)}, lambda d: ["mm"] + _opt("--days", d.get("days"))),
    "deck_lint": ("Smells in strings: curl|sh, sudo, a lone cd, unfilled {vars}, publish without confirm.",
                  {"name": (S, "one string, default all", False)}, lambda d: ["lint"] + ([d["name"]] if d.get("name") else [])),
    "deck_cue": ("Leave a cue that the brief shows when the task reaches step N (a cue sheet).",
                 {"task": (S, "task id", True), "n": (I, "step number", True), "text": (S, "the cue", True)},
                 lambda d: ["cue", d["task"], str(d["n"]), d["text"]]),
    "deck_charged": ("Tasks ready to go, steps written, none done: the cheapest starts.", {}, lambda d: ["charged"]),
    "deck_scout": ("Scouting report: shaky strings, hot files, where sessions drift, recent trouble.", {},
                   lambda d: ["scout"]),
    "deck_warmup": ("Run the task's gate before changing anything, so you know the baseline (passes or fails).",
                    {"task": (S, "task id, default yours", False)}, lambda d: ["warmup"] + ([d["task"]] if d.get("task") else [])),
    "deck_shipped": ("Last mile: is the work committed, pushed and tracked?", {"dir": (S, "repo folder, default cwd", False)},
                     lambda d: ["shipped"] + _opt("--dir", d.get("dir"))),
    "deck_tree": ("The task dependency tree (deck after), roots first.", {}, lambda d: ["tree"]),
    "deck_prep": ("Open tasks and what they lack before they start: steps, paths, gate, intent, timebox.", {},
                  lambda d: ["prep"]),
    "deck_scoreboard": ("The last N days in numbers: tasks done, steps, runs passed, decisions, notes, refusals.",
                        {"days": (I, "days back, default 7", False)}, lambda d: ["scoreboard"] + _opt("--days", d.get("days"))),
    "deck_pick": ("Copy step N of another task (or a flow) onto a task.",
                  {"task": (S, "task id to add to", True), "source": (S, "task id or flow name", True), "n": (I, "step number", True)},
                  lambda d: ["pick", d["task"], d["source"], str(d["n"])]),
    "deck_spike": ("Make a task a spike: a fixed time budget that is never extended; past it, report what was learned "
                   "and drop it.", {"task": (S, "task id", True), "minutes": (I, "the budget", True)},
                   lambda d: ["spike", d["task"], str(d["minutes"])]),
    "deck_seed": ("Bank an idea that is not a task yet (the seed bank); the user grows it into a task later.",
                  {"text": (S, "the idea", True)}, lambda d: ["seed", d["text"]]),
    "deck_debt": ("Record technical debt you noticed (with a weight 1-5); it gains interest with age.",
                  {"text": (S, "what is owed", True), "weight": (I, "1 light .. 5 heavy", False)},
                  lambda d: ["debt", d["text"]] + _opt("--weight", d.get("weight"))),
    "deck_predict": ("Pre-register what a task will show before it starts; the AAR sets it against the result.",
                     {"task": (S, "task id", True), "text": (S, "the prediction", True),
                      "p": (S, "how sure, 0 to 1 (scored later by deck calibration)", False)},
                     lambda d: ["predict", d["task"], d["text"]] + (["--p", str(d["p"])] if d.get("p") else [])),
    "deck_eta": ("Minutes left on a task and a finish time, from its open steps and pace.",
                 {"task": (S, "task id, default yours", False)}, lambda d: ["eta"] + ([d["task"]] if d.get("task") else [])),
    "deck_exit": ("A done task's exit status: 0 proven (gate passed, still passes), 1 regressed, 2 unproven, "
                  "3 on paper; with the evidence.",
                  {"task": (S, "task id, default yours", False)}, lambda d: ["exit"] + ([d["task"]] if d.get("task") else [])),
    "deck_init": ("The loader's pick: the next task to load and why, or why nothing should load now (shows only).",
                  {}, lambda d: ["init"]),
    "deck_fork": ("Split off a child session on your task for ONE side job (research, a check). It waits until the user "
                  "opens it; its result comes back to you with deck_join.",
                  {"text": (S, "the child's one job", True)}, lambda d: ["fork", d["text"]]),
    "deck_join": ("A fork's last act: hand its result back to the parent session.",
                  {"fork": (S, "fork id, e.g. F1", True), "result": (S, "what was found or done, files, next", True)},
                  lambda d: ["join", d["fork"], d["result"]]),
    "deck_forks": ("Forks and their results (one fork: its status; wait() until it is joined).",
                   {"fork": (S, "fork id, default all", False)}, lambda d: ["forks"] + ([d["fork"]] if d.get("fork") else [])),
    "deck_pipe": ("Pipe one task's output into another: TO waits for FROM and starts with its exit status and handoff. "
                  "and=true: TO loads only if FROM exits 0.",
                  {"from": (S, "source task id", True), "to": (S, "target task id", True),
                   "and": (B, "only on exit 0 (&&)", False)},
                  lambda d: ["pipe", d["from"], d["to"]] + (["--and"] if d.get("and") else [])),
    "deck_input": ("What is piped into a task: each source's exit status and output.",
                   {"task": (S, "task id", True)}, lambda d: ["input", d["task"]]),
    "deck_os": ("Deck as an operating system: each OS part, the Deck piece that plays it, built or missing.", {},
                lambda d: ["os"]),
    "deck_audit": ("Each ticked step of a task and the evidence Deck saw for it (runs, edits, log lines).",
                   {"task": (S, "task id, default yours", False)}, lambda d: ["audit"] + ([d["task"]] if d.get("task") else [])),
    "deck_trace": ("A string broke: which sessions edited which files between its last pass and the break.",
                   {"string": (S, "string name", True)}, lambda d: ["trace", d["string"]]),
    "deck_oblique": ("Stuck: one lateral-thinking prompt (oblique strategies), logged.", {}, lambda d: ["oblique"]),
    "deck_subtract": ("What could go: strings never run, flows never used, cold notes, stale tasks, old seeds.", {},
                      lambda d: ["subtract"]),
    "deck_erratum": ("Pin a correction to a note without rewriting it (deck get shows it).",
                     {"key": (S, "note key", True), "text": (S, "the correction", True)},
                     lambda d: ["erratum", d["key"], d["text"]]),
    "deck_picklist": ("The task's files, one per line, most edited first.", {"task": (S, "task id (default: yours)", False)},
                      lambda d: ["picklist"] + ([d["task"]] if d.get("task") else [])),
    "deck_cost": ("The tasks waiting on this one, all the way down the chain.",
                  {"task": (S, "task id (default: yours)", False)}, lambda d: ["cost"] + ([d["task"]] if d.get("task") else [])),
    "deck_watershed": ("The tests that change in the same commits as a file: what to run after editing it.",
                       {"file": (S, "repo-relative path", True)}, lambda d: ["watershed", d["file"]]),
    "deck_mycelium": ("Unlinked notes that share rare words: candidates for [[links]].", {}, lambda d: ["mycelium"]),
    "deck_rail": ("Started tasks with their time on the rail, oldest first.", {}, lambda d: ["rail"]),
    "deck_sham": ("Sham gate: break the task's code on purpose in a temp worktree and run its gate; a gate that still "
                  "passes checks nothing there.", {"task": (S, "task id (default: yours)", False)},
                  lambda d: ["sham"] + ([d["task"]] if d.get("task") else [])),
    "deck_hindsight": ("What a failed or parked attempt did achieve, saved as a note recall offers (no text: a draft).",
                       {"task": (S, "task id", True), "text": (S, "what it achieved", False)},
                       lambda d: ["hindsight", d["task"]] + ([d["text"]] if d.get("text") else [])),
    "deck_calibration": ("Forecast calibration: Brier score and hit rate by session, model and stated probability.", {},
                         lambda d: ["calibration"]),
    "deck_momentum": ("Momentum: what got done today and this week, the streak, progress of each project and the "
                   "active task, the nearest win. json=true returns data.", {"json": (B, "return JSON", False)},
                   lambda d: ["momentum"] + (["--json"] if d.get("json") else [])),
    "deck_triggers": ("The automations: what Deck does by itself when something happens (task_done, step_done, "
                      "session_start, run_failed, ...).", {}, lambda d: ["triggers"]),
    "deck_trigger_new": ("Write an automation. It starts OFF until the user turns it on. Give run (a string) and/or do "
                         "(deck commands such as 'start next', 'log ...'). Fields fill {tid}, {title}, {sid}, ...",
                         {"name": (S, "short name", True), "on": (A, "events (deck_trigger_events)", True),
                          "run": (S, "string to run", False), "do": (A, "deck commands, as typed after deck", False),
                          "when": (O, "field=glob filters, e.g. {\"project\": \"deck\"}", False),
                          "about": (S, "one line: what it is for", False)},
                         lambda d: ["trigger", "new", d["name"]] + sum((["--on", x] for x in d.get("on") or []), [])
                         + _opt("--run", d.get("run")) + sum((["--do", x] for x in d.get("do") or []), [])
                         + sum((["--when", f"{k}={v}"] for k, v in (d.get("when") or {}).items()), [])
                         + _opt("--about", d.get("about"))),
    "deck_trigger_events": ("Every event a trigger can listen for.", {}, lambda d: ["trigger", "events"]),
    "deck_trigger_fire": ("Fire an event by name (a custom one too, e.g. ship): every trigger listening acts.",
                          {"event": (S, "event name", True), "fields": (O, "NAME=VALUE fields", False)},
                          lambda d: ["trigger", "fire", d["event"]] + [f"{k}={v}" for k, v in (d.get("fields") or {}).items()]),
    "deck_trigger_off": ("Turn an automation off (only the user turns one on).", {"name": (S, "trigger name", True)},
                         lambda d: ["trigger", "off", d["name"]]),
    "deck_config": ("Every Deck setting: what it does, its default, its value now (read only for a session).",
                    {"key": (S, "one setting", False)}, lambda d: ["config"] + ([d["key"]] if d.get("key") else [])),
    "deck_connect": ("Which LLM apps on this machine have Deck (Claude Desktop, Cursor, Windsurf, VS Code, Gemini "
                     "CLI, Codex).", {}, lambda d: ["connect"]),
    "deck_boot": ("Make a repo start every session with Deck by itself, on any machine, cloud included: writes "
                  ".claude/deck_boot.py, .claude/settings.json hooks, .mcp.json and an AGENTS.md section.",
                  {"folder": (S, "the repo folder, default .", False)},
                  lambda d: ["boot", d.get("folder") or "."]),
    "deck_diff": ("What moved in Deck since a tag (deck tag NAME): tasks, steps, notes, decisions.",
                  {"tag": (S, "tag name", True)}, lambda d: ["diff", d["tag"]]),
}

from deck.run.operate import MCP_TOOLS as _SYS_TOOLS  # noqa: E402  the operated systems (deck sys)
TOOLS.update(_SYS_TOOLS)
from deck.interfaces.controlcli import MCP_TOOLS as _CONTROL_TOOLS  # noqa: E402  action cards, asks, inbox (deck/interfaces/control.py)
TOOLS.update(_CONTROL_TOOLS)
from deck.base import plugins as _plugins  # noqa: E402  one file in deck/commands/ is one command and one tool
TOOLS.update({k: v for k, v in _plugins.tools().items() if k not in TOOLS})


# What a session sees by default: the everyday loop. Every other tool stays one call away through deck_tool, so
# each session carries ~14 tool descriptions instead of 100+. All of them listed: deck mcp --full, or
# "mcp_tools": "full" in DECK_HOME/config.json.
from deck.base import jobs  # noqa: E402
CORE = jobs.core_tools()  # each job's everyday tools (deck/base/jobs.py)
GATEWAY = ("Every other Deck tool. No name: lists them, one line each. With name (and args): runs that tool, e.g. "
           "name=deck_decide args={\"text\": \"...\"}.",
           {"name": (S, "tool name from the list, e.g. deck_standup", False),
            "args": (O, "that tool's arguments, as an object", False)}, None)


def listed(full: bool | None = None) -> dict:
    """The tools a server lists: CORE plus deck_tool, or every tool when full."""
    if full is None:
        from deck.base import store
        full = os.environ.get("DECK_MCP_FULL") == "1" or store.config().get("mcp_tools") == "full"
    if full:
        return TOOLS
    return {**{k: TOOLS[k] for k in CORE}, "deck_tool": GATEWAY}


def _gateway(args: dict, tools: dict) -> tuple[str, bool]:
    name = args.get("name")
    if not name:
        groups = {}
        for k in tools:
            if k not in CORE:
                groups.setdefault(jobs.group_of(k), []).append(f"  {k}: {tools[k][0].split('. ')[0].rstrip('.')}")
        order = [j[0] for j in jobs.JOBS] + ["more"]
        titles = {j[0]: j[1] for j in jobs.JOBS} | {"more": "More"}
        return "\n".join(f"{titles[g]}:\n" + "\n".join(groups[g]) for g in order if g in groups), False
    args, bad = _coerce(GATEWAY[1], {k: v for k, v in args.items() if v})  # some models send args as JSON text
    if bad or args["name"] == "deck_tool":
        return f"deck_tool: {bad or 'name must be another tool'}", True
    return call(args["name"], args.get("args") or {}, tools)


def schema(params: dict) -> dict:
    props = {}
    for k, (typ, desc, _) in params.items():
        props[k] = {"type": typ, "description": desc}
        if typ == A:
            props[k]["items"] = {"type": S}
    return {"type": "object", "properties": props, "required": [k for k, v in params.items() if v[2]]}


_TRUE, _FALSE = ("true", "1", "yes", "on"), ("false", "0", "no", "off", "")


def _coerce(params: dict, args: dict) -> tuple[dict, str]:
    """Models send "task": 3 for a string, "n": "2" for an integer, "go": "true" for a boolean, one string for a list.
    Each argument is brought to its declared type here, once, so no command crashes on a near-miss type.
    Returns (args, '') or (args, why) when a value cannot be made that type."""
    out = dict(args)
    for k, v in args.items():
        if k not in params or v is None:
            continue
        typ = params[k][0]
        if typ == S and not isinstance(v, str):
            if isinstance(v, bool):
                out[k] = "true" if v else "false"
            elif isinstance(v, (int, float)):
                out[k] = str(int(v)) if isinstance(v, float) and v.is_integer() else str(v)
            elif isinstance(v, list) and all(isinstance(x, (str, int, float)) for x in v):
                out[k] = " ".join(str(x) for x in v)
            else:
                return out, f"{k} must be a string"
        elif typ == I and not (isinstance(v, int) and not isinstance(v, bool)):
            if isinstance(v, float) and v.is_integer():
                out[k] = int(v)
            elif isinstance(v, str) and v.strip().lstrip("-").isdigit():
                out[k] = int(v.strip())
            else:
                return out, f"{k} must be a whole number"
        elif typ == B and not isinstance(v, bool):
            low = str(v).strip().lower()
            if low not in _TRUE + _FALSE:
                return out, f"{k} must be true or false"
            out[k] = low in _TRUE
        elif typ == A:
            if isinstance(v, (str, int, float)) and not isinstance(v, bool):
                out[k] = [str(v)]
            elif isinstance(v, list):
                out[k] = [x if isinstance(x, str) else str(x) for x in v]
            else:
                return out, f"{k} must be a list"
        elif typ == O and not isinstance(v, dict):
            try:
                got = json.loads(v) if isinstance(v, str) else None
            except ValueError:
                got = None
            if not isinstance(got, dict):
                return out, f"{k} must be an object"
            out[k] = got
    return out, ""


def call(name: str, args: dict, tools: dict | None = None) -> tuple[str, bool]:
    tools = TOOLS if tools is None else tools
    if name == "deck_tool" and tools is TOOLS:
        return _gateway(args, tools)
    if not isinstance(name, str) or name not in tools:
        import difflib
        near = difflib.get_close_matches(str(name), sorted(TOOLS), n=3, cutoff=0.6)
        return f"no tool {name}" + (f"; did you mean {', '.join(near)}? (deck_tool reaches every tool)" if near
                                    else "; deck_tool with no name lists every tool"), True
    desc, params, build = tools[name]
    args, bad = _coerce(params, args)
    if bad:
        return f"{name}: {bad}", True
    missing =[k for k, v in params.items() if v[2] and args.get(k) in (None, "")]
    if missing:
        return f"{name}: missing {', '.join(missing)}", True
    buf = io.StringIO()
    try:
        with redirect_stdout(buf):
            code = cli.main(build(args))
    except (KeyError, ValueError, IndexError, RuntimeError) as e:
        return f"{name}: {e}", True
    except SystemExit as e:
        return f"{name}: {e}", True
    except Exception as e:  # any other failure is still a tool result, not a protocol error
        return f"{name}: {type(e).__name__}: {e}", True
    text = buf.getvalue().strip() or "ok"
    return text, code not in (0, 3)


PROTOCOLS = ("2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25")  # the initialize-handshake revisions Deck
# speaks; a client asking for any other gets the newest of these (the spec's rule) and decides whether to go on


def handle(msg: dict, tools: dict | None = None, instructions: str = "", server: str = "deck",
           shown: dict | None = None) -> dict | None:
    """tools: what may be called; shown: what tools/list returns (default: all of tools)."""
    tools = TOOLS if tools is None else tools
    shown = tools if shown is None else shown
    mid, method, params = msg.get("id"), msg.get("method", ""), msg.get("params") or {}
    if mid is None:
        return None  # a notification
    if method == "initialize":
        asked = params.get("protocolVersion")
        res = {"protocolVersion": asked if asked in PROTOCOLS else PROTOCOLS[-1], "capabilities": {"tools": {}},
               "serverInfo": {"name": server, "version": __version__}, "instructions": instructions or cli.MCP_GUIDE}
    elif method == "ping":
        res = {}
    elif method == "tools/list":
        res = {"tools": [{"name": k, "description": v[0], "inputSchema": schema(v[1])} for k, v in shown.items()]}
    elif method == "tools/call":
        args = params.get("arguments") or {}
        text, err = call(params.get("name", ""), args, tools) if isinstance(args, dict) else ("arguments must be an object", True)
        res = {"content": [{"type": "text", "text": text}], "isError": err}
    else:
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"no method {method}"}}
    return {"jsonrpc": "2.0", "id": mid, "result": res}


def _own_input():
    """The client's requests, on a handle no child process gets: a step that reads its input (ssh, cat, a prompt) took
    the next requests, and the client waited for ever. What Deck runs from here finds an empty input instead."""
    inp = os.fdopen(os.dup(sys.stdin.fileno()), encoding="utf-8", errors="replace")
    null = os.open(os.devnull, os.O_RDONLY)
    os.dup2(null, sys.stdin.fileno())
    os.close(null)
    return inp


def serve(inp=None, out=None, tools: dict | None = None, instructions: str = "", server: str = "deck",
          full: bool | None = None) -> int:
    """Read requests line by line until EOF. A model talking through MCP counts as a Claude session. Deck's own
    server lists CORE + deck_tool (every tool when full) and answers a call to any tool."""
    shown = listed(full) if tools is None else None
    if os.environ.get("DECK_HUMAN") != "1":
        os.environ["CLAUDECODE"] = "1"
    if inp is None and hasattr(sys.stdin, "reconfigure"):
        inp = _own_input()
    if out is None and hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows consoles default to cp1252
    inp, out = inp or sys.stdin, out or sys.stdout

    def one(msg):
        if not isinstance(msg, dict):
            return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "a request must be an object"}}
        try:
            return handle(msg, tools, instructions, server, shown)
        except Exception as e:  # one bad call must not end the server
            return {"jsonrpc": "2.0", "id": msg.get("id"), "error": {"code": -32603, "message": str(e)}}
    for line in inp:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
            # half an emoji (JavaScript cuts a text in the middle of one) cannot be written to a file or a page: kept as ?
            msg = json.loads(json.dumps(msg, ensure_ascii=False).encode("utf-8", "replace"))
        except (ValueError, RecursionError):  # a line nested a hundred thousand deep is a bad line too
            replies = [{"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}]
        else:  # a batch (revision 2025-03-26): each answer as its own line when it is ready, found by its id
            replies = map(one, msg if isinstance(msg, list) and msg else [msg])
        for reply in replies:
            if reply is not None:
                out.write(json.dumps(reply, ensure_ascii=False) + "\n")
                out.flush()
    return 0
