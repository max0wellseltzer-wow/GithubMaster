"""route.focus: At prompt time, names the files that sessions which began like this prompt went to, as a short facts-only card, and stays silent when the table has nothing.

    python <GithubMaster>/loadout/kits/find/route/route.focus/install.py <repo>
    python install.py --selftest      the installer's own checks; the hook's are in route_focus.py --selftest

Copies route_focus.py, hookkit.py (kits/) and synapse.py (from index.synapse, the way index.sessions reaches index.trigram)
to <repo>/.claude/hooks/ and wires one hook entry of its own on UserPromptSubmit (the card) and one on SessionStart (startup: the table is learned
again in the background when it is missing or 12 hours old). SubagentStart is NOT wired: the hooks
reference lists what that event carries (the common fields, `agent_id`, `agent_type`) and a prompt is not among them, so a
hook there could never build a card and would cost a process at every helper's start for nothing (route_focus.py says more).
It is its own entry: it does not go through route.nerve or route.reflex and does not touch their lines; it stacks with either. Nothing else is
written: the table (synapse.json) and the ledger (lace-cards.jsonl, not route.reflex's lace-ledger.jsonl: one file, one writer) live in the git folder, made by `synapse.py learn` and by
the hook, never tracked. Without a table the hook says nothing; the start hook learns one from this checkout's transcripts.
Before the first write it asks about every place it will write (settings_merge.ready: no folder on the way is a link or a file,
no place holds a folder or a pipe, the settings parse and have the shape they are edited as), and it copies synapse.py before it
wires the hook, so a hook is never wired whose import is missing. Safe to run twice; a link at a copy's name is replaced, never
written through.
Why: no code runs at prompt time today (grounding note hooks-plumbing, gap G2), so a session that is not told where past
sessions like this one went searches for it first. route_focus.py says what the card is and when it is silent.
Cost every session: 0 bytes at start; one hook process per start and per prompt (route_focus.py has the cost and the worst case).
Measured: not measured on the bench; no token saving and no hit rate is claimed here.
"""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402   kit, place, ready: the one way a piece's file reaches a workspace

HOOKS = {"UserPromptSubmit": "", "SessionStart": "startup"}             # not SubagentStart: that event carries no prompt (the docstring says where that is read)
LINE = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/route_focus.py" --hook'


def install(repo: Path) -> None:
    settings_merge.ready(Path(repo).resolve(), ".claude/hooks/route_focus.py", ".claude/hooks/hookkit.py", ".claude/hooks/synapse.py")   # all, before the first write
    settings_merge.place(settings_merge.find_piece("index.synapse"), repo, "synapse.py")     # before the hook that imports it is wired
    settings_merge.kit(HERE, repo, "route_focus.py", HOOKS, "--hook")


def selftest() -> int:
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")   # throwaway repos here take no machine's git config (the bench runs every selftest under a hostile one)
    import json
    sys.path.insert(0, str(G / "kits"))
    import hookkit as kit
    kit.scratch()                                        # what this makes goes when it ends (one run left 59 folders, 11 MB)
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    install(repo)                                        # twice: nothing may be added twice
    names = sorted(p.relative_to(repo).as_posix() for p in repo.rglob("*") if p.is_file())
    bad += [f"install wrote {names}"] * (names != [".claude/hooks/hookkit.py", ".claude/hooks/route_focus.py", ".claude/hooks/synapse.py", ".claude/settings.json"])
    for name, source in (("route_focus.py", HERE), ("synapse.py", settings_merge.find_piece("index.synapse")), ("hookkit.py", G / "kits")):
        bad += [f"the installed {name} differs from its source"] * ((repo / ".claude" / "hooks" / name).read_bytes() != (source / name).read_bytes())
    hooks = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8")).get("hooks", {})
    for event in HOOKS:
        found = [h["command"] for group in hooks.get(event, []) for h in group.get("hooks", [])]
        bad += [f"{event} holds {found}, wanted its one line {LINE!r}"] * (found != [LINE])
    bad += [f"hooks for other events were wired: {sorted(hooks)}"] * (sorted(hooks) != sorted(HOOKS))
    bad += [f"hooks holds the keys {sorted(hooks)}, wanted exactly ['SessionStart', 'UserPromptSubmit'] (SubagentStart carries no prompt)"] * (sorted(hooks) != ["SessionStart", "UserPromptSubmit"])   # written out, not read from HOOKS

    other = Path(tempfile.mkdtemp())                     # beside another piece's hook: both stay, in order, and a tuned limit stays
    (other / ".claude").mkdir()
    tuned = 7
    mine = {"type": "command", "command": 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/lace-nerve"', "timeout": tuned}
    (other / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"UserPromptSubmit": [{"hooks": [mine]}]}}), encoding="utf-8")
    install(other)
    install(other)
    got = json.loads((other / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["UserPromptSubmit"]
    bad += [f"another piece's hook was changed or this one was not added once: {got}"] * (
        [h["command"] for g in got for h in g["hooks"]] != [mine["command"], LINE] or got[0]["hooks"][0].get("timeout") != tuned)

    dest = repo / ".claude" / "hooks" / "route_focus.py"
    victim = Path(tempfile.mkdtemp()) / "victim"
    victim.write_text("mine", encoding="utf-8")
    dest.unlink()
    try:
        os.symlink(victim, dest)                         # a clone can carry the tool's name as a link to any file
    except OSError:
        print("route.focus install: NOT TRIED here: a link at the hook's name", file=sys.stderr)
    install(repo)
    bad += ["install wrote through a link at the hook's name"] * (victim.read_text(encoding="utf-8") != "mine" or dest.is_symlink()
                                                                  or dest.read_bytes() != (HERE / "route_focus.py").read_bytes())

    # the installed hook, as Claude Code runs it: no loadout folder above it, synapse.py beside it
    work = kit.sandbox().resolve()
    install(work)
    sys.path.insert(0, str(settings_merge.find_piece("index.synapse")))
    import synapse
    (work / "billing.py").write_text("x = 1\n", encoding="utf-8")
    table = synapse.Table()
    for prompt in ("fix the invoice total", "the invoice total is wrong", "invoice rounding bug", "recalculate invoice tax"):
        table.learn({"terms": synapse.terms_of(prompt), "targets": {"billing.py": 3}})
    for prompt in ("login redirect loop", "login fails again", "login session expires"):
        table.learn({"terms": synapse.terms_of(prompt), "targets": {"auth.py": 3}})
    synapse.save(table, work / ".git" / synapse.STORE)
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
    run = lambda prompt, work=work: subprocess.run([sys.executable, "-S", "-B", str(work / ".claude" / "hooks" / "route_focus.py"), "--hook"], capture_output=True, cwd=work, env=env, timeout=60,  # noqa: E731
                                                   input=json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(work), "session_id": "S1", "prompt": prompt}).encode())
    # a checkout kept BELOW folders named loadout and kits (a person's ~/loadout/kits/proj): what is beside the hook decides
    below = Path(tempfile.mkdtemp()).resolve() / "loadout" / "kits" / "proj"
    below.mkdir(parents=True)
    kit.git(below, "init", "-q")
    install(below)
    (below / "billing.py").write_text("x = 1\n", encoding="utf-8")
    synapse.save(table, below / ".git" / synapse.STORE)
    under = run("fix the invoice total", below)
    bad += [f"installed below a folder named loadout, the hook gave rc {under.returncode}, {under.stdout[:80]!r} / {under.stderr[-160:]!r}"] * (
        under.returncode != 0 or bool(under.stderr) or b"billing.py" not in under.stdout)
    # ... and no file of a folder above it is loaded for a module of the standard library: the folder named kits went on the
    # path ahead of it, so a bisect.py there ended every prompt with a traceback, or was run (attack round 11). The same
    # for a checkout that is itself named kits and holds such a file.
    trap = "from pathlib import Path\nPath(__file__).with_name(Path(__file__).stem + '.ran').write_text('x')\nprint('trap')\n"
    named = Path(tempfile.mkdtemp()).resolve() / "kits"
    named.mkdir()
    kit.git(named, "init", "-q")
    install(named)
    (named / "billing.py").write_text("x = 1\n", encoding="utf-8")
    synapse.save(table, named / ".git" / synapse.STORE)
    for label, where, folders in (("below folders named loadout and kits that hold", below, (below.parent, below.parents[1])), ("in a checkout named kits that holds", named, (named,))):
        for folder in folders:
            for name in ("bisect", "tempfile", "random", "subprocess"):
                (folder / f"{name}.py").write_text(trap, encoding="utf-8")
        got = run("fix the invoice total", where)
        ran = sorted(f.name for folder in folders for f in folder.glob("*.ran"))
        bad += [f"{label} files named like the standard library's, the hook gave rc {got.returncode}, {got.stdout[:80]!r} / {got.stderr[-200:]!r}, ran {ran}"] * (
            got.returncode != 0 or bool(got.stderr) or b"billing.py" not in got.stdout or b"trap" in got.stdout or bool(ran))
    # half an install (synapse.py gone from beside the hook): silence, and a line where watch.swallowed finds it. It was a
    # traceback at every prompt (attack round 11).
    half = kit.sandbox().resolve()
    install(half)
    synapse.save(table, half / ".git" / synapse.STORE)
    (half / ".claude" / "hooks" / "synapse.py").unlink()
    got = run("fix the invoice total", half)
    logged = (half / ".git" / kit.ERRORS).read_text(encoding="utf-8") if (half / ".git" / kit.ERRORS).is_file() else ""
    bad += [f"with synapse.py gone the hook gave rc {got.returncode}, {got.stdout[:80]!r} / {got.stderr[-200:]!r}, logged {logged[-160:]!r}"] * (
        got.returncode != 0 or bool(got.stdout) or bool(got.stderr) or "synapse" not in logged)
    # ... and the same for a synapse.py that is there and DAMAGED: cut short by a full disk, bytes that are no text, code that
    # raises or ends the process as it loads. Each was a traceback at every prompt, and code 2 blocked the prompt (attack round 12).
    whole = (work / ".claude" / "hooks" / "synapse.py").read_text(encoding="utf-8")
    for label, body in (("cut short", whole[:whole.index("def asked_terms") + 20].encode()), ("no text", b"\xff\xfe"), ("one that raises", b"raise RuntimeError('x')\n"),
                        ("one that ends with code 2", b"raise SystemExit(2)\n"), ("one that ends with code 3", b"import sys\nsys.exit(3)\n")):
        (half / ".claude" / "hooks" / "synapse.py").write_bytes(body)
        (half / ".git" / kit.ERRORS).unlink(missing_ok=True)
        got = run("fix the invoice total", half)
        logged = (half / ".git" / kit.ERRORS).read_text(encoding="utf-8") if (half / ".git" / kit.ERRORS).is_file() else ""
        bad += [f"with a synapse.py that is {label} the hook gave rc {got.returncode}, {got.stdout[:80]!r} / {got.stderr[-200:]!r}, logged {logged[-160:]!r}"] * (
            got.returncode != 0 or bool(got.stdout) or bool(got.stderr) or "synapse.py" not in logged)
    # ... but only as a hook: run as its selftest, a part that does not load is an error a person must see
    (half / ".claude" / "hooks" / "synapse.py").write_bytes(b"raise RuntimeError('x')\n")
    seen = subprocess.run([sys.executable, "-S", "-B", str(half / ".claude" / "hooks" / "route_focus.py"), "--selftest"], capture_output=True, cwd=half, env=env, timeout=60)
    bad += [f"run as its selftest with a part that raises, the hook gave rc {seen.returncode} and said {seen.stderr[-80:]!r}"] * (seen.returncode == 0 or b"RuntimeError" not in seen.stderr)
    # ... and half an install asks no folder above it: with synapse.py gone, a folder named loadout above the checkout was
    # asked for settings_merge.py and that file was run at every prompt (attack round 12).
    (below / ".claude" / "hooks" / "synapse.py").unlink()
    for folder in (below.parent, below.parents[1]):
        for name in ("settings_merge", "synapse"):
            (folder / f"{name}.py").write_text(trap, encoding="utf-8")
    got = run("fix the invoice total", below)
    ran = sorted(f.name for folder in (below.parent, below.parents[1]) for f in folder.glob("*.ran"))
    bad += [f"half installed below folders named loadout and kits, the hook gave rc {got.returncode}, {got.stdout[:80]!r} / {got.stderr[-200:]!r}, ran {ran}"] * (
        got.returncode != 0 or bool(got.stdout) or bool(got.stderr) or bool(ran))
    # ... not even with the kit's own file gone: an installed copy (in .claude/hooks) asks no folder above it, so the
    # hookkit.py of the folder named kits above the checkout is never run. Python's own error names the missing file.
    (below / ".claude" / "hooks" / "hookkit.py").unlink()
    (below.parent / "hookkit.py").write_text(trap, encoding="utf-8")
    got = run("fix the invoice total", below)
    ran = sorted(f.name for folder in (below.parent, below.parents[1]) for f in folder.glob("*.ran"))
    bad += [f"installed below a folder named kits with its hookkit.py gone, the hook gave rc {got.returncode}, {got.stdout[:80]!r} / {got.stderr[-120:]!r}, ran {ran}"] * (
        bool(ran) or bool(got.stdout) or b"hookkit" not in got.stderr)
    # the order of install: synapse.py is copied BEFORE the hook is wired, so a source that lacks it leaves nothing behind
    # (wired first, the settings named a hook whose part was never copied; no case told the two orders apart: attack round 12)
    empty, fresh, found = Path(tempfile.mkdtemp()), kit.sandbox().resolve(), settings_merge.find_piece
    settings_merge.find_piece = lambda name: empty if name == "index.synapse" else found(name)
    try:
        install(fresh)
        bad += ["install from a source that lacks synapse.py did not stop"]
    except SystemExit as stop:
        bad += [f"install from a source that lacks synapse.py said {str(stop)[:60]!r} and left {sorted(q.name for q in (fresh / '.claude').rglob('*'))}"] * (
            not str(stop).startswith("REFUSED") or (fresh / ".claude").exists())
    finally:
        settings_merge.find_piece = found
    card, quiet = run("fix the invoice total"), run("quokka xylophone zeppelin")
    said = (json.loads(card.stdout)["hookSpecificOutput"]["additionalContext"] if card.stdout.strip().startswith(b"{") else "")
    bad += [f"the installed hook gave {card.stdout[:120]!r} / {card.stderr[-120:]!r}"] * (
        card.returncode != 0 or card.stderr or "billing.py" not in said or "auth.py" in said or len(said) > 600)
    bad += [f"the installed hook spoke for an unrelated prompt: {quiet.stdout[:80]!r} / {quiet.stderr[-80:]!r}"] * bool(quiet.returncode != 0 or quiet.stdout or quiet.stderr)
    bad += ["the installed hook wrote no ledger line"] * (len((work / ".git" / synapse.LEDGER).read_bytes().splitlines()) != 1)

    nowhere = Path(tempfile.mkdtemp()) / "no-such-folder"            # a repo that is no folder is not made
    try:
        install(nowhere)
        bad += ["install of a path that is no folder did not stop"]
    except SystemExit as stop:
        bad += [f"install of a path that is no folder said {str(stop)[:60]!r}"] * (not str(stop).startswith("REFUSED") or nowhere.exists())
    bad += settings_merge.unmade_repo(Path(__file__))    # no repo, an empty one, a flag, no folder: refused, nothing left behind
    found = settings_merge.wrong_kinds(install, lambda: Path(tempfile.mkdtemp()))     # a folder or a pipe where it writes: whole or nothing
    bad += [f"a wrong kind of thing where install writes: {line}" for line in found[:6]]
    bad += ["this selftest's folders are not swept when it ends (kit.scratch)"] * (not kit._ROOT or tempfile.gettempdir() != str(kit._ROOT[0]))
    for item in bad:
        print("  " + item)
    print("route.focus install FAILED" if bad else "route.focus install OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.focus installed")
