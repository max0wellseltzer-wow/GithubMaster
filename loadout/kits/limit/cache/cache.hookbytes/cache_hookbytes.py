"""cache.hookbytes: Adds up the bytes each hook injects into a session transcript, split into stable and changing.

    python -S -B cache_hookbytes.py [<transcript.jsonl> ...]   bytes and times per hook, and the share of them that changed;
                                                               no file (--rent too): this project's newest session
    python -S -B cache_hookbytes.py --rent <transcript.jsonl> ...    what each hook's text cost while it stayed in context
    python -S -B cache_hookbytes.py --breed <transcript.jsonl> ...   each hook replayed under flow.mod's mutations; the
                                                                     cheapest mild one per hook, as a flow.mod recipe
    python -S -B cache_hookbytes.py --ledger <transcript.jsonl> ...   also appends one row per hook per transcript to the
        start-text ledger ~/.githubmaster/startbytes.tsv (GHM_STARTBYTES overrides): date, transcript, hook, bytes,
        changing bytes; a transcript already in the ledger is not added twice (idea #2, 2026-12-18)
    python cache_hookbytes.py --selftest

--rent and --breed (2026-12-18, the stackable forge): a hook's text is billed once when it lands (a cache write,
1.25 input-token units a token) and again on every later request while it stays in context (a cache read, 0.1), until
a compaction. That product is its RENT, in input-token units (tokens ~ characters / 4). --breed replays the same
sessions with each hook's injections mutated as flow.mod would (once, every:3, cap:600, after:60000) and prints what
each would have saved, then the recipe of the best MILD one per hook (after: drops a start hook whole, so it is shown,
never chosen). A hook is named by the [tag] its text starts with, else by its event; the recipe guesses the script
from the tag (save.ladder -> save_ladder.py) and flow.mod names any that match no hook. Prices only bytes: what a
mutation does to answers is the bench's question.

Card 159, bred from cache.probe x budget.meter (heterosis: the probe sees the cache, the meter sees tokens; this gives
the bytes each hook adds per run). A transcript row with type "attachment" whose attachment type starts with "hook" is
one injection; its text is the attachment's content, or its stdout when it has no content field. A row whose content is
empty put nothing in the session: a hook that answers in JSON leaves such a row beside the one that holds its words
(until 2026-12-24 both were counted: twice the times, seven times the bytes). Grouped by the hook's name when the row has one,
else by its attachment type. An injection whose text equals that group's previous one is stable; any other is changing.
Reads only the files named; writes nothing; prints nothing for a file that is missing or has no hook rows.
Builds the core only: the hook's name is read from a hookName field if the row has one, and the record shape is taken
from usageGHM.py (which reads the same rows); the totals are not checked against the transcript here, that check is
by hand (the card's dies-if). Cost every session: 0 at start; nothing runs unless asked. Measured: not measured.
"""

from __future__ import annotations

import json
import os
import re
import sys
import tempfile
from pathlib import Path


def project_folder() -> Path:
    """Where Claude Code keeps the transcripts of the project this is run in: every sign of its path but letters and
    digits becomes `-` in the folder's name."""
    top = Path(os.environ.get("CLAUDE_PROJECT_DIR") or ".").resolve()
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(top))


def newest(last: int = 1) -> list:
    """The project's `last` newest transcripts: the first is the session that is running, or ran last."""
    return sorted(project_folder().glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)[:last]


def said(att: dict) -> str:
    """What one hook row put into the session, as bill.py reads it: its content, joined when it is a list."""
    body = att["content"] if "content" in att else att.get("stdout") or ""
    return "\n".join(map(str, body)) if isinstance(body, list) else str(body or "")


def injections(path: Path) -> list:
    rows = []
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return rows
    for line in lines:
        try:
            item = json.loads(line)
        except ValueError:
            continue
        att = item.get("attachment") if isinstance(item, dict) else None
        if not isinstance(att, dict) or not str(att.get("type", "")).startswith("hook"):
            continue
        if said(att):
            rows.append((str(att.get("hookName") or att.get("type")), said(att)))
    return rows


TAG = re.compile(r"^\s*(?:<system-reminder>\s*)?(?:[\w:]+ hook success: )?\[([\w.+-]+)[\]:\s]")
NAMED = re.compile(r"^\s*([a-z][\w+-]*\.[\w+-]+):\s")     # "stop.decider: the checks ..." names its piece too
WRITE, READ = 1.25, 0.1


def hook_timeline(path: Path) -> list:
    """In order: ("inject", hook, text) | ("request", context tokens) | ("compact",). One request per message id."""
    out, seen = [], set()
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return out
    for line in lines:
        try:
            item = json.loads(line)
        except ValueError:
            continue
        if not isinstance(item, dict):
            continue
        att, msg = item.get("attachment"), item.get("message")
        if item.get("subtype") == "compact_boundary":
            out.append(("compact",))
        elif isinstance(att, dict) and str(att.get("type", "")).startswith("hook"):
            text = context_text(said(att))
            if text.strip():
                tag = TAG.match(text) or NAMED.match(text)
                # untagged: the event and the text's first words, so two hooks of one event are never one hook
                name = tag.group(1) if tag else f"{att.get('hookName') or att.get('type')}/{' '.join(text.split()[:3])[:24]}"
                out.append(("inject", name, text))
        elif item.get("type") == "assistant" and isinstance(msg, dict) and isinstance(msg.get("usage"), dict):
            if msg.get("id") in seen:
                continue
            seen.add(msg.get("id"))
            u = msg["usage"]
            out.append(("request", sum(int(u.get(k) or 0) for k in
                                       ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))))
    return out


def context_text(text: str) -> str:
    """What of a hook's answer the model reads. A JSON answer: its additionalContext, and a refusal's reason; an output
    it replaces (updatedToolOutput: trim.pointer) or an allow's reason (rtk's rewrite) adds nothing. Plain text: all."""
    try:
        got = json.loads(text) if text.lstrip().startswith("{") else None
    except ValueError:
        return text
    if not isinstance(got, dict):
        return text
    spec = got.get("hookSpecificOutput") if isinstance(got.get("hookSpecificOutput"), dict) else {}
    said = [str(spec.get("additionalContext") or "")]
    if spec.get("permissionDecision") in ("deny", "ask") or got.get("decision") == "block":
        said.append(str(spec.get("permissionDecisionReason") or got.get("reason") or ""))
    return "\n".join(x for x in said if x)


def mutate(spec: str, n: int, ctx: int, chars: int) -> int:
    """The characters the n-th injection of a hook keeps under one flow.mod spec (0: it is not said)."""
    kind, _, value = spec.partition(":")
    if kind == "once":
        return chars if n == 0 else 0
    if kind == "every":
        return chars if n % int(value) == 0 else 0
    if kind == "cap":
        return min(chars, int(value))
    if kind == "after":
        return chars if ctx >= int(value) else 0
    return chars


def rent_of(timeline: list, spec_of=lambda hook: "") -> dict:
    """{hook: [injections, rent in input-token units]} for one session, each hook's text under spec_of(hook)."""
    out, live, count, ctx = {}, [], {}, 0
    for step in timeline:
        if step[0] == "request":
            ctx = step[1]
            for item in live:
                out[item[0]][1] += (WRITE if item[2] else READ) * item[1]
                item[2] = False
        elif step[0] == "compact":
            live = []
        else:
            _, hook, text = step
            n = count[hook] = count.get(hook, -1) + 1
            kept = mutate(spec_of(hook), n, ctx, len(text))
            out.setdefault(hook, [0, 0.0])
            if kept:
                out[hook][0] += 1
                live.append([hook, kept / 4, True])
    return out


MUTATIONS = ("once", "every:3", "cap:600", "after:60000")
MILD = ("once", "every:3", "cap:600")


def breed_recipe(paths: list) -> tuple[list, list]:
    """(report lines, the flow.mod recipe): every hook's rent as it is and under each mutation, over all sessions."""
    lines = [hook_timeline(Path(p)) for p in paths]
    def total(spec_of):
        out = {}
        for t in lines:
            for hook, (n, r) in rent_of(t, spec_of).items():
                acc = out.setdefault(hook, [0, 0.0])
                acc[0] += n
                acc[1] += r
        return out
    base = total(lambda h: "")
    tried = {m: total(lambda h, m=m: m) for m in MUTATIONS}
    report = [f"{'hook':28} {'said':>5} {'rent':>9}  " + "  ".join(f"{m:>11}" for m in MUTATIONS)]
    recipe = []
    for hook, (n, r) in sorted(base.items(), key=lambda kv: -kv[1][1]):
        saved = {m: r - tried[m].get(hook, [0, 0.0])[1] for m in MUTATIONS}
        report.append(f"{hook[:28]:28} {n:5} {r:9.0f}  " + "  ".join(f"{-saved[m]:+11.0f}" for m in MUTATIONS))
        best = max(MILD, key=lambda m: (saved[m], -MILD.index(m)))
        if saved[best] > 0.05 * r and saved[best] > 50 and re.fullmatch(r"[\w.+-]+\.[\w+-]+", hook):
            recipe += ["--wrap", f"{hook.replace('.', '_').replace('+', '_').replace('-', '_')}.py={best}"]
    whole = sum(r for _, r in base.values())
    report.append(f"all hooks: {whole:.0f} input-token units of rent over {len(paths)} session(s)")
    return report, recipe


def tally(rows: list) -> dict:
    """{hook: [total bytes, changing bytes]} over the injections, in order."""
    out, last = {}, {}
    for hook, text in rows:
        size = len(text.encode("utf-8"))
        total = out.setdefault(hook, [0, 0])
        total[0] += size
        if last.get(hook) != text:
            total[1] += size
        last[hook] = text
    return out


def ledger_path() -> Path:
    import os
    return Path(os.environ.get("GHM_STARTBYTES") or Path.home() / ".githubmaster" / "startbytes.tsv")


def to_ledger(names: list) -> int:
    """Append each transcript's per-hook totals to the ledger once; returns rows added."""
    import time
    path, added = ledger_path(), []
    try:
        known = {line.split("\t")[1] for line in path.read_text(encoding="utf-8").splitlines() if "\t" in line}
    except OSError:
        known = set()
    for name in names:
        key = Path(name).name
        if key in known:
            continue
        day = time.strftime("%Y-%m-%d", time.localtime(Path(name).stat().st_mtime)) if Path(name).is_file() else ""
        for hook, (total, changing) in sorted(tally(injections(Path(name))).items()):
            added.append(f"{day}\t{key}\t{hook}\t{total}\t{changing}\n")
    if added:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as out:
            out.writelines(added)
    return len(added)


def main(argv: list) -> int:
    if not argv or argv == ["--rent"]:
        argv = argv + [str(p) for p in newest()]
        if not Path(argv[-1] if argv else "").is_file():
            print("no transcript of this project; give a file")
            return 0
    if argv[:1] in (["--rent"], ["--breed"]):
        report, recipe = breed_recipe(argv[1:])
        if argv[0] == "--rent":
            report = [line[:47] for line in report]
        print("\n".join(report))
        if argv[0] == "--breed":
            print("flow.mod recipe (save as flow.mod/recipes/<name>.json):\n" + json.dumps(recipe))
        return 0
    if argv[:1] == ["--ledger"]:
        argv = argv[1:]
        print(f"startbytes ledger: {to_ledger(argv)} rows added to {ledger_path()}")
    rows = []
    for name in argv:
        rows += injections(Path(name))
    times = [hook for hook, _ in rows]
    for hook, (total, changing) in sorted(tally(rows).items(), key=lambda kv: -kv[1][0]):
        print(f"{hook}: {total} bytes, {times.count(hook)} times, {changing / total:.0%} changing")
    return 0


def selftest() -> int:
    bad = []
    work = Path(tempfile.mkdtemp())
    def row(name, text):
        return json.dumps({"type": "attachment", "attachment": {"type": "hook_success", "hookName": name,
                                                              "content": text}})
    repeat, changing = "rules " * 10, "day "
    session = work / "s.jsonl"
    session.write_text("\n".join([row("brain", repeat), row("brain", repeat), row("brain", changing + "1"),
                                  row("meter", "x" * 40), json.dumps({"type": "user"})]) + "\n", encoding="utf-8")
    got = tally(injections(session))
    bad += [f"brain tallied {got.get('brain')}, not [125, 65]"] * (got.get("brain") != [125, 65])
    bad += [f"meter tallied {got.get('meter')}, not [40, 40]"] * (got.get("meter") != [40, 40])
    bad += ["a user row counted as a hook"] * ("user" in got)
    twice = [json.dumps({"type": "attachment", "attachment": a}) for a in (
        {"type": "hook_success", "hookName": "Post", "content": "", "stdout": '{"hookSpecificOutput": {"additionalContext": "fifteen letters"}}'},
        {"type": "hook_additional_context", "hookName": "Post", "content": ["fifteen letters"]})] * 34
    (work / "json.jsonl").write_text("\n".join(twice), encoding="utf-8")
    got = injections(work / "json.jsonl")
    bad += [f"34 answers in JSON of 15 bytes read as {len(got)} times, {tally(got)}"] * (len(got) != 34 or tally(got) != {"Post": [510, 15]})
    bad += ["34 answers in JSON were not 34 in the timeline"] * (len(hook_timeline(work / "json.jsonl")) != 34)
    root = work.resolve()
    os.environ["CLAUDE_CONFIG_DIR"], os.environ["CLAUDE_PROJECT_DIR"] = str(root / "cfg"), str(root / "my.repo_x")
    mine = project_folder()
    mine.mkdir(parents=True)
    (mine / "a.jsonl").write_text("{}", encoding="utf-8")
    bad += [f"a project path with a dot or an underscore finds {mine.name}"] * (not mine.name.endswith("-my-repo-x") or [p.name for p in newest()] != ["a.jsonl"])
    req = lambda n, i: json.dumps({"type": "assistant", "message": {"id": f"m{i}", "usage": {"input_tokens": n}}})  # noqa: E731
    long = work / "l.jsonl"
    long.write_text("\n".join([row("SessionStart", "[fractal.base] " + "c" * 385), req(10, 1),
                                row("UserPromptSubmit", "[save.ladder] " + "s" * 386), req(20, 2), req(20, 2),
                                row("UserPromptSubmit", "[save.ladder] " + "s" * 386), req(70000, 3), req(70000, 4),
                                json.dumps({"type": "system", "subtype": "compact_boundary"}), req(9, 5)]) + "\n",
                    encoding="utf-8")
    got = rent_of(hook_timeline(long))
    # fractal: 100 tokens, written at m1, read at m2 m3 m4 = 125 + 30; ladder 1: written m2, read m3 m4 = 125 + 20;
    # ladder 2: written m3, read m4 = 125 + 10; together 280. each 400 chars = 100 tokens; the compaction ends all rent
    bad += [f"rent of fractal.base {got.get('fractal.base')}, not [1, 155]"] * (got.get("fractal.base") != [1, 155.0])
    bad += [f"rent of save.ladder {got.get('save.ladder')}, not [2, 280]"] * (got.get("save.ladder") != [2, 280.0])
    once = rent_of(hook_timeline(long), lambda h: "once")
    bad += ["once kept the second ladder"] * (once["save.ladder"] != [1, 145.0])
    capped = rent_of(hook_timeline(long), lambda h: "cap:200")
    bad += ["cap did not halve the rent"] * (capped["fractal.base"] != [1, 77.5])
    named = work / "n.jsonl"
    named.write_text("\n".join([row("PostToolUse", "stop.decider: you may stop " + "x" * 300), req(5, 1),
                                 row("PostToolUse", "stop.decider: you may stop " + "x" * 300), req(5, 2), req(5, 3)]) + "\n",
                     encoding="utf-8")
    bad += ["a 'name.name:' line not named by its piece"] * ("stop.decider" not in rent_of(hook_timeline(named)))
    report, recipe = breed_recipe([str(long)])
    bad += [f"recipe {recipe} misses save_ladder.py=once"] * ("save_ladder.py=once" not in recipe)
    bad += ["recipe chose after: (drops a hook whole)"] * any("after:" in r for r in recipe)
    bad += ["a replaced tool output counted as context"] * bool(context_text(json.dumps(
        {"hookSpecificOutput": {"hookEventName": "PostToolUse", "updatedToolOutput": {"stdout": "x" * 99}}})))
    bad += ["a refusal's reason not counted"] * ("no rm" not in context_text(json.dumps(
        {"hookSpecificOutput": {"permissionDecision": "deny", "permissionDecisionReason": "no rm"}})))
    bad += ["a missing transcript was not silent"] * (main([str(work / "none.jsonl")]) != 0)
    os.environ["GHM_STARTBYTES"] = str(work / "ledger.tsv")
    first, again = to_ledger([str(session)]), to_ledger([str(session)])
    text = (work / "ledger.tsv").read_text(encoding="utf-8") if (work / "ledger.tsv").is_file() else ""
    bad += [f"ledger added {first} then {again}, not 2 then 0"] * ((first, again) != (2, 0))
    bad += ["ledger row for brain wrong"] * ("\ts.jsonl\tbrain\t125\t65" not in text)
    print("cache.hookbytes " + ("FAILED" if bad else "OK"))
    for item in bad:
        print("  " + item)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv[1:]))
