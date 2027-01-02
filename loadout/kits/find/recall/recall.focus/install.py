"""Each prompt gets the few memory passages that match it, verbatim, added after it: a small context built per
question, so the memory is never read whole and the answer is in front of the session before it searches.

    python <GithubMaster>/loadout/kits/find/recall/recall.focus/install.py <repo> [--path <file or folder> ...]
    python install.py --selftest

Writes .claude/hooks/focus.py from longrun's page (workshop/vaults/languages/longrun.md, the python block under
`## scripts/focus.py`; the page stays the only copy) and copies recall_focus.py beside it as a UserPromptSubmit
hook (its docstring is how it ranks and packs). What it searches is "paths" in .claude/recall.json: each --path,
or memory/ (memory.base's folder) when none is given. A path that is not in the repo is refused before anything
is written; a later run adds paths and keeps the ones there. recall.situate and recall.sugram add to the same
file and change only how sections are ranked. Why: longrun measured a ~1.1k-token context per question holding
the key 33 of 36 times against 33 of 36 for the whole 88.6k-token memory (its page, not measured here).

Cost every session: nothing at start. Each prompt of 3 or more searchable words runs one script and, only where a passage
shares two telling words with it (recall_focus.py's worth()), adds at most the budget, 1,350 tokens by focus.py's own count (2 characters a token, an overcount on this repo's text: 1.87
to 3.23 bytes a token by index.count) plus up to 150 for correction lines: at most 1,500 tokens, after the prompt.
Quality floor (the card, written before the test): on a blind set, at most 1 answer below the whole memory in 36.
Kill test: 2 or more below.

Seen on real data, 2026-11-24: memory = the 22 handoff notes at the top of Max's brain repo, brain/handoffs
(195,172 bytes, 79,367 real tokens by index.count); 36 questions written by haiku, each from one passage of one
note it read whole; haiku answered from this hook's context and, in other calls, from all 22 notes; one sonnet
judge graded both against the key. Whole memory 31 of 36 right, this context 28 of 36: 3 below, so the kill
test is met and the floor is NOT met (7 questions only the whole memory got, 4 only this context got). The
passage a question was written from was in the context 29 times in 36. Contexts were 1,086 to 1,206 real tokens,
median 1,116 (haiku's count, recounted; the label line included), 1.4% of the whole memory. Not measured: a bench row.
Safe to run again.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402
PORTS = {"gives": [".claude/recall.json"]}   # the paths it searches, written through a variable (blocksGHM)

PAGE = G.parent / "workshop" / "vaults" / "languages" / "longrun.md"
SAMPLE = Path(__file__).resolve().parent / "readme.sample"     # the selftest's memory: README frozen, see selftest()
CONF = Path(".claude") / "recall.json"
HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/recall_focus.py"'


def focus_source() -> str:
    """focus.py as longrun's page holds it."""
    return PAGE.read_text(encoding="utf-8").split("## scripts/focus.py", 1)[1].split("```python\n", 1)[1].split("\n```", 1)[0] + "\n"


def focus_module():
    """focus.py made from longrun's page into a temporary folder and imported: for a selftest of a piece that imports
    focus (situate.py, sugram.py) and runs where it lives, with no focus.py beside it."""
    import tempfile
    folder = Path(tempfile.mkdtemp(prefix="focus-"))
    (folder / "focus.py").write_text(focus_source(), encoding="utf-8")
    sys.path.insert(0, str(folder))
    import focus
    return focus


def configure(repo: Path, **values) -> dict:
    """Merge values into .claude/recall.json: a list grows by what it lacks, anything else is set."""
    target = Path(repo) / CONF
    conf = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
    for key, value in values.items():
        conf[key] = conf.get(key, []) + [v for v in value if v not in conf.get(key, [])] if isinstance(value, list) else value
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(conf, indent=2) + "\n", encoding="utf-8")
    return conf


def install(repo: Path, paths: list[str] | None = None) -> dict:
    repo = Path(repo).resolve()
    paths = [Path(p).as_posix() for p in paths or ["memory"]]
    missing = [p for p in paths if not (repo / p).exists() or not (repo / p).resolve().is_relative_to(repo)]
    if missing:
        raise SystemExit(f"REFUSED: not in {repo}: {', '.join(missing)}. Nothing was written. Name the memory with --path.")
    hooks = repo / ".claude" / "hooks"
    hooks.mkdir(parents=True, exist_ok=True)
    (hooks / "focus.py").write_text(focus_source(), encoding="utf-8")
    shutil.copyfile(HERE / "recall_focus.py", hooks / "recall_focus.py")
    settings_merge.merge(repo, {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": HOOK}]}]})
    return configure(repo, paths=paths)


def selftest() -> int:
    """On GithubMaster's own words: README as it stood on 2026-11-30 (readme.sample, frozen beside this file), as
    memory; a question in other words than its row's. Frozen, because ranking the live README tied this test to its
    layout: one new row in its tools table moved the doctor's passage out of first place and failed every commit."""
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    try:
        install(repo)
        bad.append("a repo with no memory/ and no --path was accepted")
    except SystemExit:
        bad += ["a refused install wrote something"] * any(repo.iterdir())
    (repo / "notes").mkdir()
    shutil.copyfile(SAMPLE, repo / "notes" / "README.md")
    shutil.copyfile(PAGE, repo / "notes" / "longrun.md")
    install(repo, ["notes"])
    conf = install(repo, ["notes/README.md"])
    hooks = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["UserPromptSubmit"]
    bad += ["installed twice, the hook or a path is doubled"] * (len(hooks) != 1 or conf["paths"] != ["notes", "notes/README.md"])

    def ask(prompt: str, cwd: Path = repo, top: bool = True, raw: bytes | None = None) -> str:
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"} | {"PYTHONIOENCODING": "cp1252"} | ({"CLAUDE_PROJECT_DIR": str(repo)} if top else {})
        done = subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude" / "hooks" / "recall_focus.py")], cwd=cwd, env=env,
                              input=raw if raw is not None else json.dumps({"cwd": str(cwd), "prompt": prompt}).encode(), capture_output=True)
        bad.extend([f"the hook failed: {done.stderr[-300:]!r}"] * bool(done.returncode))
        out = done.stdout.decode("utf-8")
        return json.loads(out)["hookSpecificOutput"]["additionalContext"] if out.strip() else ""

    question = "which tool says whether the pieces installed in a workspace are present, current and running?"
    given = ask(question)
    bad += ["the passage that answers was not given"] * ("doctorGHM.py" not in given)
    bad += ["the passage that answers was not ranked first"] * ("doctorGHM.py" not in (given.split("\n[", 2) + [""])[1])
    bad += [f"{len(given)} characters given: over the budget"] * (len(given) > 2 * 1500)
    bad += ["the reader instruction of focus.py was passed to a working session"] * ("NOT IN CONTEXT." in given[-200:])
    git = subprocess.run(["git", "init", "-q", str(repo)], capture_output=True).returncode == 0
    bad += ["a session cd'd into a subfolder was given nothing"] * any(
        "doctorGHM.py" not in ask(question, repo / "notes", top) for top in [True] + [False] * git)
    for raw in (b"", b"not json", b"null", b"[1, 2]", b'"x"'):
        ask("", raw=raw)                        # each must exit 0; a failure is said by ask
    odd = "\ufeff" + json.dumps({"cwd": str(repo), "prompt": question + " \U0001F600 \u0141"}, ensure_ascii=False)
    bad += ["a prompt with a BOM, an emoji or a \u0141 (read as cp1252) gave nothing"] * ("doctorGHM.py" not in ask("", raw=odd.encode("utf-8")))
    conf_file = repo / CONF
    for text in ("{not json", '{"paths": ["notes"], "budget": "many"}', "\ufeff" + json.dumps(conf)):
        conf_file.write_text(text, encoding="utf-8")
        given_now = ask(question)                # each must exit 0; a failure is said by ask
    bad += ["a recall.json with a BOM gave nothing"] * ("doctorGHM.py" not in given_now)
    bad += ["installing over a recall.json with a BOM lost its paths"] * (install(repo, ["notes"])["paths"] != conf["paths"])
    try:
        os.symlink(repo / "gone.md", repo / "notes" / "gone.md")
        ask(question)                           # a broken link in the memory: exit 0
        os.remove(repo / "notes" / "gone.md")
    except OSError:                             # no symlinks here (Windows without the right)
        pass
    bad += ["a slash command or a two-word prompt was given passages"] * bool(ask("/clear the doctor") or ask("doctor GHM"))
    bad += quiet()
    bad += retired()
    bad += threaded(repo, ["which tool says whether the pieces installed in a workspace are present, current and running?",
                           "how is a preset applied to a workspace, and what if a piece is missing?",
                           "what does a guard refuse and when does a check give its verdict?",
                           "how many times can a failing check send a session back in one turn?"])
    for item in bad:
        print("  " + item)
    print("RECALL FOCUS FAILED" if bad else f"RECALL FOCUS OK (the answering passage given in {len(given)} characters)")
    return 1 if bad else 0


def quiet() -> list[str]:
    """On a memory the size of a real one (120 notes about work): an ordinary work prompt gets nothing, a question gets
    the passages that answer it and no others, and a passage given is not given again a prompt later."""
    import subprocess
    import tempfile
    repo, bad = Path(tempfile.mkdtemp()), []
    subprocess.run(["git", "init", "-q", str(repo)], capture_output=True)
    (repo / "memory").mkdir()
    for n in range(120):
        (repo / "memory" / f"n{n:03}.md").write_text(
            f"# Handoff {n}\n\nWe fix the failing test, commit, push and open a pull request; the build was slow, so review the change to module{n}.\n\n"
            f"## Next step\n\nRun the tests, update the readme and make the store field{n} pass the check.\n", encoding="utf-8")
    (repo / "memory" / "limits.md").write_text("# Payroll service\n\n## Limits\n\nThe payroll token lives 45 minutes.\n", encoding="utf-8")
    install(repo)

    def ask(prompt: str, sid: str = "s1") -> str:
        done = subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude/hooks/recall_focus.py")], cwd=repo, capture_output=True, encoding="utf-8",
                              input=json.dumps({"cwd": str(repo), "session_id": sid, "prompt": prompt}), env={**os.environ, "CLAUDE_PROJECT_DIR": str(repo)})
        return json.loads(done.stdout)["hookSpecificOutput"]["additionalContext"] if done.stdout.strip() else ""

    for prompt in ("fix the failing test", "thanks, open a pull request", "add a field to the store and test it", "why is the build so slow",
                   "review my change and update the readme", "run the tests and tell me what fails"):
        bad += [f"an ordinary work prompt was given passages: {prompt}"] * bool(ask(prompt))
    given = ask("how long does the payroll token live?")
    bad += [f"the answering passage was not given: {given!r}"] * ("45 minutes" not in given)
    bad += [f"passages that do not match were packed in beside it: {len(given)} characters"] * ("Handoff" in given)
    bad += ["the same passage was given twice in a row"] * bool(ask("how long does the payroll token live?"))
    bad += ["another session was not given it"] * ("45 minutes" not in ask("how long does the payroll token live?", "s2"))
    dirty = subprocess.run(["git", "-C", str(repo), "status", "--short", "-uall"], capture_output=True, text=True).stdout
    return bad + [f"what was given is kept in the work tree: {dirty!r}"] * ("recall-focus" in dirty)


def retired() -> list[str]:
    """A note another note replaces, and a note whose proof failed in this clone, are not given; the note that replaces
    it is. A `replaces:` line quoted in a note's body retires nothing, and a same-named note in another folder stays."""
    import subprocess
    import tempfile
    repo = Path(tempfile.mkdtemp())
    subprocess.run(["git", "init", "-q", str(repo)], capture_output=True)
    (repo / "memory" / "other").mkdir(parents=True)

    def note(name: str, head: str, body: str) -> None:
        (repo / "memory" / name).write_text(f"---\n{head}\n---\n# {name}\n\n{body}\n", encoding="utf-8")

    note("deploy.md", "type: facts", "The nightly deploy goes to the Hetzner staging server.")
    note("deploy2.md", "type: facts\nreplaces: memory/deploy.md", "The nightly deploy of staging goes to the Fly server now.")
    note("other/deploy.md", "type: facts", "The nightly deploy of staging is watched by the Grafana server board.")
    note("quote.md", "type: facts", "The nightly deploy of staging was explained on the server wiki.\nreplaces: memory/other/deploy.md")
    note("cache.md", "type: facts\nproof: exit 1", "The payroll cache timeout is 45 minutes in the billing service.")
    install(repo)

    def ask(prompt: str) -> str:
        done = subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude/hooks/recall_focus.py")], cwd=repo, capture_output=True,
                              encoding="utf-8", input=json.dumps({"cwd": str(repo), "prompt": prompt}),
                              env={**os.environ, "CLAUDE_PROJECT_DIR": str(repo)})
        return json.loads(done.stdout)["hookSpecificOutput"]["additionalContext"] if done.stdout.strip() else ""

    deploy, cache = "where does the nightly deploy of the staging server go?", "what is the payroll cache timeout in the billing service?"
    given = ask(deploy)
    bad = [f"a replaced note was given: {given!r}"] * ("Hetzner" in given)
    bad += ["the note that replaces it was not given"] * ("Fly server" not in given)
    bad += ["a same-named note, or one quoted as replaced in a body, was dropped"] * ("Grafana" not in given)
    bad += ["a proof no run here has failed hid its note"] * ("45 minutes" not in ask(cache))
    (repo / ".git" / "ghm-memory-proofs.json").write_text(json.dumps({"memory/cache.md": {"cmd": "exit 1", "ok": False}}), encoding="utf-8")
    bad += ["a note whose proof failed here was given"] * ("45 minutes" in ask(cache))
    return bad


def threaded(repo: Path, prompts: list[str], rounds: int = 20) -> list[str]:
    """The hook's context() called on one thread per prompt at once, many rounds: each must give what it gives alone,
    and focus must be left as it was (a hook that swaps focus.rank for a call hands one thread another's order)."""
    import threading
    sys.path.insert(0, str(repo / ".claude" / "hooks"))
    import recall_focus as hook
    secs, keys = hook.sections(repo, json.loads((repo / CONF).read_text(encoding="utf-8")))
    alone = {p: hook.context(secs, keys, p, 1350) for p in prompts}
    plain, wrong, start = hook.focus.rank, [], threading.Barrier(len(prompts))

    def ask(prompt: str) -> None:
        for _ in range(rounds):
            start.wait()
            wrong.extend([prompt] * (hook.context(secs, keys, prompt, 1350) != alone[prompt]))
    workers, switch = [threading.Thread(target=ask, args=(p,)) for p in prompts], sys.getswitchinterval()
    sys.setswitchinterval(1e-6)                 # threads take turns every microsecond, so the calls overlap as on a busy PC
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join()
    sys.setswitchinterval(switch)
    return ([f"on {len(prompts)} threads, {len(wrong)} of {len(prompts) * rounds} contexts differ from the same call alone"] * bool(wrong)
            + ["focus.rank was left changed after calls on several threads"] * (hook.focus.rank is not plain)
            + ["the threaded prompts are not ranked apart"] * (len({text for text, _ in alone.values()}) < len(prompts)))


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--path", action="append", metavar="PATH", help="a memory file or folder in the repo; again for more")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    print("recall.focus installed; it searches " + ", ".join(install(a.repo, a.path)["paths"]))
