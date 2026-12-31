"""moments.base: wakes a piece only at its moment or when the owner asks for what it does; 0 bytes at session start.

    python <GithubMaster>/loadout/kits/reflex/moments/moments.base/install.py <repo>
    python install.py build        reads rows.jsonl, runs each piece's own installer in a throwaway repo and writes moments.json
    python install.py --selftest   moments.json is what build would write; then moments.py's selftest

Why: Max, 2026-12-24: the code the smaller GithubMaster packed away "needs to be implemented into ghm so it can actually
be used ... semi automatically if not automatically at certain junctures and at certain requests". Of the 282 pieces it
packed away, the piece tests of that day found 160 worth having; nobody had turned them on, because each was one more
name in a stack to know about (workshop/research/2026-12-24_pieces-at-their-moment/README.md).
What it adds: moments.py, its table and the pieces' scripts in <repo>/.claude/moments/ (two tools in .claude/bin/), and one
hook an event that runs moments.py. rows.jsonl says when each piece wakes and is edited by hand (kind auto,
request, leave: looked at and left out, asleep: nothing wakes it yet, and only a piece older than 2026-12-26 may say so);
moments.json adds what the installers wire and copy, made by build. The selftest also runs workshop/bench/wakesGHM.py:
a new piece without a moment fails the commit gate there. A piece's own rules, settings and start text are not brought: only its script.
nearest: switchboard.base (switches for hooks a workspace already has); delta: hooks it does not have, asleep.
Cost every session: 0 bytes at start; one process an event, more only for the rows that match. Safe to run again.
Measured: workshop/research/2026-12-24_pieces-at-their-moment/README.md.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

DEST = Path(".claude") / "moments"
COMMAND = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/moments/wake.py" run '
PLANTED = (".claude/reflexes.json",)          # a table its owner edits: laid once, never over what is there
# What the pieces keep under scratch/ here, named one by one: a repo's own scratch/ stays in its git status.
KEPT = [".claude/moments/__pycache__/", "scratch/blob/", "scratch/cited.jsonl", "scratch/json/", "scratch/nap/", "scratch/seen_at.json"]
CASE = ("because", "holds", "need", "was", "loses", "proof")      # why a row is there: for people, not for the hook
PLANT = {"recall.situate": {"memory/notes.md": "# notes\n"}}      # an installer that refuses a repo without it


def rows() -> list:
    """The core's sleeping pieces first (loadout/core.jsonl: changed rarely, sealed), then everybody else's (rows.jsonl)."""
    read = lambda page: [json.loads(line) for line in page.read_text(encoding="utf-8").splitlines() if line.strip()]      # noqa: E731
    return [row for row in read(G / "core.jsonl") if row["holds"] == "moment"] + read(HERE / "rows.jsonl")


def lf(path: Path) -> bytes:
    """A file with Linux line ends: a copy that differs in those alone is the same file."""
    return path.read_bytes().replace(b"\r\n", b"\n")


def installed(piece: str) -> dict:
    """What a piece's installer puts in an empty repo: {"hooks": {event: [...]}, "files": {name: bytes}, "ignore": [...]}."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "repo"
        repo.mkdir()
        subprocess.run(["git", "init", "-q", str(repo)], check=True, capture_output=True)
        for rel, text in PLANT.get(piece, {}).items():
            (repo / rel).parent.mkdir(parents=True, exist_ok=True)
            (repo / rel).write_text(text, encoding="utf-8")
        bare = {**os.environ, "HOME": tmp, "USERPROFILE": tmp}     # an installer may learn from ~/.claude/projects (antigram)
        run = lambda name: subprocess.run([sys.executable, "-B", str(settings_merge.find_piece(name) / "install.py"), str(repo)], env=bare,  # noqa: E731
                                          capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=120)
        done = run(piece)
        for _ in range(3):
            needs = re.search(r"needs (\S+) installed first", done.stdout + done.stderr) if done.returncode else None
            if not needs:
                break
            run(needs[1].strip(".,`'"))
            done = run(piece)
        if done.returncode:
            raise SystemExit(f"REFUSED: {piece} does not install: {(done.stdout + done.stderr).strip()[-200:]}")
        page = repo / ".claude" / "settings.json"
        held = json.loads(page.read_text(encoding="utf-8")).get("hooks", {}) if page.is_file() else {}
        base = G.as_posix()
        hooks = {event: [{"matcher": group.get("matcher", ""), "command": hook["command"].replace(base, "$GHM/loadout")}
                         for group in groups for hook in group["hooks"]] for event, groups in held.items()}
        files = {path.relative_to(repo).as_posix(): lf(path) for folder in ("hooks", "bin")
                 for path in sorted((repo / ".claude" / folder).glob("*")) if path.is_file()}
        noted = repo / ".gitignore"
        lines = [x for x in noted.read_text(encoding="utf-8").splitlines() if x and x[0] != "#"] if noted.is_file() else []
        plant = {rel: (repo / rel).read_text(encoding="utf-8") for rel in PLANTED if (repo / rel).is_file()}
        return {"hooks": hooks, "files": files, "ignore": lines, "plant": plant}


def build() -> dict:
    """The table the hook reads: each row with its piece's hooks, and where each script comes from in GithubMaster."""
    awake = [row for row in rows() if row["kind"] in ("auto", "request")]
    with ThreadPoolExecutor(4) as pool:
        made = list(pool.map(installed, [row["piece"] for row in awake]))
    sources: dict = {}
    for path in G.rglob("*"):
        if path.is_file() and "__pycache__" not in path.parts:
            sources.setdefault(path.name, []).append(path)
    files, ignore, out, bad, plant = {}, [], [], [], {}
    for row, got in zip(awake, made):
        events = {on["event"] for on in row["on"]}
        for rel, data in got["files"].items():
            home = next((p for p in sources.get(Path(rel).name, []) if lf(p) == data), None)
            if rel.endswith(".sha256"):
                continue
            files[rel] = home.relative_to(G).as_posix() if home else {"made by": row["piece"], "text": data.decode("utf-8")}
        plant.update(got["plant"])
        ignore += [line for line in got["ignore"] if line not in ignore]
        line = {k: v for k, v in row.items() if k not in CASE}
        if row["kind"] == "auto":
            line["hooks"] = {event: got["hooks"][event] for event in sorted(events) if event in got["hooks"]}
            if row.get("wide"):                    # it hears more tools here than where it is installed alone: `on` says which
                line["hooks"] = {event: [{**hook, "matcher": ""} for hook in held] for event, held in line["hooks"].items()}
            bad += [f"{row['piece']}: its installer wires nothing on {event}" for event in sorted(events - set(got["hooks"]))]
        line.pop("example", None)                          # played by workshop/bench/wakesGHM.py prove, not carried about
        out.append(line)
    if bad:
        raise SystemExit("REFUSED: " + "\n".join(bad))
    files.pop(".claude/hooks/hookkit.py", None)
    ignore = sorted({*(x for x in ignore if x not in ("scratch/", "graphify-out/")), *KEPT})
    return {"version": 1, "rows": out, "files": dict(sorted(files.items())), "ignore": ignore, "plant": plant}


def matchers(board: dict) -> dict:
    """{event: matcher} for settings.json: the tools any row of the event waits for."""
    out: dict = {}
    for row in board["rows"]:
        for on in row["on"]:
            matcher = on.get("matcher") or "*"             # a pattern with brackets is kept whole: a cut at | would break it
            out.setdefault(on["event"], set()).update([matcher] if "(" in matcher else matcher.split("|"))
    tools = ("PreToolUse", "PostToolUse", "PostToolUseFailure")
    return {event: "" if event not in tools or "*" in have else "|".join(sorted(have)) for event, have in out.items()}


def install(repo: Path) -> Path:
    repo = settings_merge.repo_folder(repo).resolve()
    board = json.loads((HERE / "moments.json").read_text(encoding="utf-8"))
    dest = repo / DEST
    settings_merge.ready(repo, ".claude/moments/moments.py")
    dest.mkdir(parents=True, exist_ok=True)
    moved = re.compile(r"\.claude/hooks/(" + "|".join(re.escape(Path(rel).name) for rel in board["files"] if "/hooks/" in rel) + r")\b")
    here = lambda text: moved.sub(r".claude/moments/\1", text)      # noqa: E731  the script lies here, so its own words say so
    for rel, source in {**board["files"], ".claude/hooks/hookkit.py": "kits/hookkit.py", ".claude/hooks/ears.py": "kits/ears.py"}.items():
        target = dest / Path(rel).name if "/hooks/" in rel else repo / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(source, dict) and target.suffix == ".json" and target.is_file():
            continue                                       # what a piece has learned here since
        settings_merge.swap_in(target, here(source["text"] if isinstance(source, dict) else (G / source).read_text(encoding="utf-8")))
        if "/bin/" in rel and (G / source).with_name(Path(source).name + ".sha256").is_file():
            settings_merge.swap_in(target.with_name(target.name + ".sha256"), (G / source).with_name(Path(source).name + ".sha256").read_bytes())
    for name in ("moments.py", "wake.py"):
        settings_merge.swap_in(dest / name, (HERE / name).read_bytes())
    settings_merge.swap_in(dest / ".gitignore", "__pycache__/\n")       # else the first session is told that its folder holds unsaved work
    for rel, text in board["plant"].items():
        if not (repo / rel).exists():
            settings_merge.swap_in(repo / rel, text)
    laid = here(json.dumps({k: v for k, v in board.items() if k not in ("files", "plant")}, ensure_ascii=False)).replace("$GHM/loadout", G.as_posix())
    settings_merge.swap_in(dest / "moments.json", laid + "\n")
    keep = {Path(rel).name for rel in board["files"]} | {"moments.py", "wake.py", "hookkit.py", "ears.py"}
    for old in dest.glob("*.py"):                          # a script of an older table; what the pieces keep beside them stays
        if old.name not in keep:
            old.unlink()
    settings_merge.merge(repo, {event: [{**({"matcher": matcher} if matcher else {}),
                                         "hooks": [{"type": "command", "command": COMMAND + event}]}]
                                for event, matcher in matchers(board).items()})
    return dest


def selftest() -> int:
    """The name the gate looks for: until 2026-12-27 this stood under __main__ alone, so no gate ever ran it."""
    import shutil
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp).resolve() / "repo"
        repo.mkdir()
        who = {k: v for k, v in settings_merge.unsigned().items() if k != "CLAUDE_PROJECT_DIR"} | {
            f"GIT_{role}_{part}": "t@t.invalid" for role in ("AUTHOR", "COMMITTER") for part in ("NAME", "EMAIL")}
        git = lambda *a: subprocess.run(["git", *a], cwd=repo, env=who, capture_output=True, text=True, check=True)  # noqa: E731
        git("init", "-q")
        for key, value in (("core.autocrlf", "false"), ("core.safecrlf", "false"), ("core.hooksPath", ".git/none")):    # whatever this machine's git is told
            git("config", key, value)
        for n in range(5):
            (repo / "a.py").write_text(f"x = {n}\n", encoding="utf-8")
            (repo / "test_a.py").write_text(f"assert {n} == {n}\n", encoding="utf-8")
            git("add", "-A")
            git("commit", "-qm", f"change {n}")
        install(repo)
        install(repo)
        made = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
        bad = [f"{event}: {sum(len(g['hooks']) for g in groups)} hooks, not one" for event, groups in made.items()
               if sum(len(g["hooks"]) for g in groups) != 1]

        def tell(event: str, **ev) -> str:
            done = subprocess.run([sys.executable, "-S", "-B", str(repo / DEST / "wake.py"), "run", event], cwd=repo,
                                  input=json.dumps({"hook_event_name": event, "session_id": "s", "cwd": str(repo), **ev}),
                                  capture_output=True, text=True, encoding="utf-8", env={**who, "CLAUDE_PROJECT_DIR": str(repo), "GHM_DATA": str(Path(tmp) / "data")})
            return done.stdout + done.stderr
        edit = {"tool_name": "Edit", "tool_input": {"file_path": str(repo / "a.py"), "old_string": "x = 4", "new_string": "x = 5"},
                "tool_response": {"filePath": str(repo / "a.py")}}
        for what, got, want in (("the owner asks which files keep changing", tell("UserPromptSubmit", prompt="which files keep changing here?"), "a.py"),
                                ("an edit to a file that changes with another", tell("PostToolUse", **edit), "test_a.py")):
            bad += [f"{what}: {got[:200]!r}"] * (want not in got)
        for what, got in (("a session's start", tell("SessionStart", source="startup")), ("an ordinary prompt", tell("UserPromptSubmit", prompt="fix the failing test")),
                          ("a harmless command", tell("PreToolUse", tool_name="Bash", tool_input={"command": "ls"}))):
            bad += [f"{what} is not silent: {got[:200]!r}"] * bool(got)
        page = Path(tmp) / "data" / "wakes.tsv"                # what came of a wake is kept with nobody asking: ears.py
        time.sleep(1.1)                                        # a call sent before Claude could have read the line is no answer to it
        tell("PreToolUse", tool_name="Edit", tool_use_id="t2", tool_input={"file_path": str(repo / "test_a.py"), "old_string": "4", "new_string": "5"})
        tell("SessionEnd", reason="exit")
        kept = page.read_text(encoding="utf-8") if page.is_file() else ""
        bad += [f"the ears: {kept!r}"] * ("coupling.git\tPostToolUse\ttold\tchanged" not in kept or "watch.churn\tUserPromptSubmit\tasked\tasked" not in kept)
        left = git("status", "--porcelain", "-uall").stdout.splitlines()
        bad += [f"it left {line}" for line in left if "/.claude/" not in "/" + line[3:]]
        for item in bad:
            print("  " + item)
        shutil.rmtree(repo, ignore_errors=True)
    wakes = G.parent / "workshop" / "bench" / "wakesGHM.py"    # not in an unpacked package: only GithubMaster itself makes pieces
    for step in ("check", "prove") if wakes.is_file() and (G.parent / ".git").exists() else ():
        asked = subprocess.run([sys.executable, "-B", str(wakes), step], capture_output=True, text=True, encoding="utf-8")
        said = (asked.stdout + asked.stderr).splitlines() if asked.returncode else []
        bad += said
        print("".join(f"  {line}\n" for line in said), end="")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:     # the table is the same on every PC: a transcript
        said = Path(tmp) / ".claude" / "projects" / "p" / "s.jsonl"          # on this one is not read into it
        said.parent.mkdir(parents=True)
        said.write_text(json.dumps({"message": {"content": [{"type": "tool_use", "name": "Bash", "input": {"command": "git commit -m x"}}]}}) + "\n",
                        encoding="utf-8")
        had = {key: os.environ.get(key) for key in ("HOME", "USERPROFILE")}
        os.environ.update(HOME=tmp, USERPROFILE=tmp)
        try:
            table = installed("antigram.base")["files"][".claude/hooks/antigram.json"]
        finally:
            for key, value in had.items():
                os.environ.pop(key) if value is None else os.environ.__setitem__(key, value)
        if b'"corpus_commands": 0' not in table:
            bad.append("the build read this PC's transcripts into antigram.json, a file git tracks")
            print("MOMENTS FAILED: " + bad[-1])
    built = build()
    for row in built["rows"]:                      # a row must wake its piece for every shell the piece reads (guard.running
        for event, hooks in row.get("hooks", {}).items():                       # slept through PowerShell, 2026-12-26)
            tools = lambda items: {tool for item in items for tool in (item.get("matcher") or "").split("|")}  # noqa: E731
            waits = tools(on for on in row.get("on", []) if on["event"] == event)
            deaf = sorted({"Bash", "PowerShell", "Monitor"} & tools(hooks) - waits)
            if deaf and not waits & {"", "*"}:
                bad.append(f"{row['piece']} reads {', '.join(deaf)} and its row in rows.jsonl does not wake it there")
                print("MOMENTS FAILED: " + bad[-1])
    shipped = json.loads((HERE / "moments.json").read_text(encoding="utf-8"))
    stale = sys.platform.startswith("linux") and shipped != built   # built there only
    if stale:
        parts = lambda table: {**{f"row {r['piece']}": r for r in table["rows"]}, **table["files"], "ignore": table["ignore"], "plant": table["plant"]}  # noqa: E731
        was, now = parts(shipped), parts(built)
        print("  differs: " + (", ".join(sorted(n for n in {**was, **now} if was.get(n) != now.get(n))[:8]) or "the order"))
        print("MOMENTS FAILED: moments.json is not what the rows and the pieces say: python install.py build")
    return subprocess.run([sys.executable, "-B", str(HERE / "moments.py"), "--selftest"]).returncode or int(stale or bool(bad))


if __name__ == "__main__":
    if sys.argv[1:2] == ["build"]:
        text = json.dumps(build(), indent=1, ensure_ascii=False) + "\n"
        (HERE / "moments.json").write_text(text, encoding="utf-8")
        print(f"moments.json: {len(json.loads(text)['rows'])} rows")
        sys.exit(0)
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("moments.base installed")
