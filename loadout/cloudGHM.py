"""cloudGHM - make a fresh cloud container ready for GithubMaster's pieces. The environment's setup script runs it.

    python3 -B GithubMaster/loadout/cloudGHM.py <folder>             # <folder>: where the repos are cloned
    python3 -B GithubMaster/loadout/cloudGHM.py <folder> --dry-run   # say each step, run none
    python3 -B GithubMaster/loadout/cloudGHM.py --selftest

The environment's setup script (claude.ai, the environment's settings) is one line that runs this file:

    if [ -f GithubMaster/loadout/cloudGHM.py ]; then python3 -B GithubMaster/loadout/cloudGHM.py . || true; fi

Why it lives here and not in the environment's settings: until 2026-11-28 the whole script lived there, out of git.
Presets moved to loadout/presets/use/, the script still looked for presets/lean-talk.json, found nothing, and every
cloud session ran lean-long without a word. A step here changes with the code it calls, and is tested with it.

Steps, in order. Each one is told `ok` or `FAILED` (a step the setup is stopped in is told by the receipt alone); no step stops the next, and the script always exits 0, because a
failing setup script stops the session from starting at all.
  1. tools: graphify with its MCP extra (uv); rtk (cargo, only if missing) only while something here still runs it
     (wants_rtk: the preset names an rtk piece, or a repo's settings or switchboard wires an `rtk` hook). The cargo
     build took 4 min 35 s of every fresh build (2026-12-31), and spark-long leaves rtk out (-5% to +1% in 1,740 runs)
  2. the caveman plugins' files, switched off at user level (a preset that wants one switches it on in its repos):
     caveman@githubmaster (apps/caveman-plugin, from this checkout; lean-talk's) and, only when the preset switches
     it on (`--on caveman@caveman`), the third-party caveman@caveman: 44 MB and a GitHub fetch each build, and the
     bench arms that want it carry their own line to install it
  3. GithubMaster's git: its hooks folder (.githooks, made runnable), file modes ignored, generated folders
     in .git/info/exclude (each line added once: the old script added them again at every build)
  4. the preset: the one .claude/preset.txt names (the repo's record, in git). A name no preset file has is told
     loudly, and lean-long is applied instead. No folder is ever guessed: presetGHM finds a preset by its name
  5. the preset applied --local to GithubMaster, and to <folder> (a multi-repo session starts there, and loads
     hooks only from there)
  6. graphify's MCP server registered for GithubMaster itself (a one-repo session starts inside the repo: on
     2026-11-28 the server was registered only for <folder>, and the session had none)
  7. the cloud host's own tools no coding session calls (tools.connectors' CLOUD_UNUSED: other sessions, scheduled
     tasks, webhooks, the user's computers, Claude Docs) denied in settings.local.json of <folder> and of
     GithubMaster. The piece was written on 2026-11-28 and installed nowhere: on 2026-12-04 a session still started
     with all 36 `claude-code-remote` tools sent whole, 142,376 of the 257,929 bytes of tool definitions. A deny
     rule takes a tool's definition out of every request; never written to a tracked file
  7b. the cloud host's environment tools (15 and 14 KB) and its artifact server (claude-artifacts) denied there
     too: sent in full in every request, never needed to code in a repo (config/tools-kept.txt keeps one back)
  7c. the built-in tools no coding session calls (builtin_cut: tools.lean's lists less tools.unused's KEEP, less
     Workflow and ReadNotifications), denied there and in every repo of <folder> whose settings.local.json git
     ignores. tools.unused cuts from a repo's transcripts, and a fresh container has none, so in the cloud it cut
     nothing: 36 tools rode in every start (2026-12-31: brain, which denies them in git, started at 14.3k tokens;
     the other workspaces at 23k to 27k). A rule of this cut that config/tools-kept.txt now keeps is taken back out
  8. the doctor's untwin(): a hook settings.local.json runs that settings.json already runs is taken out. The
     setup can run older code than the session; the doctor does the same again at every session start
  8b. the tracked files this setup and the hooks rewrite (REWRITTEN) marked skip-worktree, so the cloud host's
     Stop hook does not hold every stop with "commit and push" for changes nobody chose
  9. everywhereGHM on: the user-level hook, so a session in any folder gets the default preset (as on a PC)
 10. graphify's MCP servers registered for <folder>, then each missing graph built, each within a time cap. Last:
     only this step grows with the repos, and a setup stopped at its time limit loses the step it is in and all after
 11. a receipt (.git/cloudGHM.json): the preset applied, every step that FAILED, and, written before each step,
     the step a cut would land in. doctorGHM --start reads it in
     every cloud session: a missing receipt (the setup never ran this file), a preset other than preset.txt's, or
     a failed step is told to the owner at the start, not left in a setup log nobody reads

The environment's one line is the only path to this file that lives outside git. Do not move or rename this file;
if it must move, change the environment's setup script in the same hour (a missing receipt will say so).
"""

from __future__ import annotations

import functools
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]             # the GithubMaster checkout this file is in
LOADOUT = ROOT / "loadout"
FALLBACK = "lean-long"
RECEIPT = "cloudGHM.json"     # in GithubMaster's git folder: what the last setup did; doctorGHM reads it at every start
EXCLUDE = ("graphify-out/", "__pycache__/", ".claude/worktrees/", ".claude/state/")   # state/: what hooks keep for one session
CAVEMAN = [["claude", "plugin", "marketplace", "add", "JuliusBrussee/caveman"],   # only for a preset that turns it on
           ["claude", "plugin", "install", "caveman@caveman"],
           ["claude", "plugin", "disable", "caveman@caveman", "--scope", "user"]]


def own_caveman(ghm: Path) -> list[list[str]]:
    """GithubMaster's own caveman plugin, from this checkout's marketplace (.claude-plugin/marketplace.json), so a
    session runs the plugin of the commit it is on, not one fetched from GitHub."""
    return [["claude", "plugin", "marketplace", "add", str(ghm)],
            ["claude", "plugin", "install", "caveman@githubmaster"],
            ["claude", "plugin", "disable", "caveman@githubmaster", "--scope", "user"]]


def preset_of(repo: Path) -> tuple[str, str]:
    """(the preset to apply, a line to tell). The name is .claude/preset.txt's first line; presetGHM.preset_path
    says whether exactly one preset file has it, wherever it sits under loadout/presets/."""
    sys.path.insert(0, str(LOADOUT / "presets"))
    import presetGHM
    record = repo / ".claude" / "preset.txt"
    lines = record.read_text(encoding="utf-8", errors="replace").splitlines() if record.is_file() else []
    name = lines[0].strip() if lines and lines[0].strip() else ""
    if not name:
        return FALLBACK, f"preset      no name in {record}: {FALLBACK} applied"
    try:
        presetGHM.preset_path(name)
        return name, f"preset      {name} (named by .claude/preset.txt)"
    except SystemExit as error:
        return FALLBACK, (f"PRESET NOT FOUND: .claude/preset.txt names {name}, and {error}. {FALLBACK} applied instead. "
                          f"Fix preset.txt or the preset's file name")


def add_excludes(repo: Path) -> list[str]:
    """Each EXCLUDE line not already in the clone's .git/info/exclude, added once (appended: the owner's lines are
    never rewritten). Returns what was added."""
    sys.path.insert(0, str(LOADOUT))
    import settings_merge
    return settings_merge.append_lines(repo / ".git" / "info" / "exclude", list(EXCLUDE))


@functools.lru_cache(maxsize=None)
def graphify_ready(base: Path, home: Path | None = None) -> bool:
    """graphify is installed, starts, and holds its MCP extra: the setup then leaves it alone. A setup run again in
    a live session (doctorGHM's catch-up) force-reinstalled it under the running graph server and the hooks that
    call it; stopped part way, it left a graphify that could not start (2026-12-18)."""
    sys.path.insert(0, str(base))
    import graph_serve
    py = graph_serve.graphify_python(home or Path.home(), shutil.which("graphify"))
    # its command line is imported (0.1 s); mcp and the server are only looked for (importing them takes 0.9 s)
    look = "import sys, importlib.util as u, graphify.__main__; sys.exit(not (u.find_spec('mcp') and u.find_spec('graphify.serve')))"
    return bool(py) and subprocess.run([py, "-c", look], capture_output=True).returncode == 0


def preset_pieces(name: str) -> list[str]:
    """The piece names a preset holds ([] when it cannot be read: the setup then does what it always did)."""
    try:
        sys.path.insert(0, str(LOADOUT / "presets"))
        import presetGHM
        return [p.split()[0] for p in presetGHM.presets().get(name, {}).get("pieces", [])]
    except Exception:          # a setup step never stops the session; the old behaviour is the safe default
        return []


def preset_lines(name: str) -> list[str]:
    """A preset's piece lines whole, options and all ([] when it cannot be read)."""
    try:
        sys.path.insert(0, str(LOADOUT / "presets"))
        import presetGHM
        return [str(p) for p in presetGHM.presets().get(name, {}).get("pieces", [])]
    except Exception:          # a setup step never stops the session
        return []


def runs_rtk(repo: Path) -> bool:
    """Whether a workspace's own settings still run rtk: a hook command that starts with `rtk ` in settings.json or
    settings.local.json, or a switchboard slot that runs it and is not switched off. rtk_guard alone does not count:
    it only reads commands that already start with rtk."""
    import json
    hooks: list = []
    for name in ("settings.json", "settings.local.json"):
        try:
            settings = json.loads((repo / ".claude" / name).read_text(encoding="utf-8-sig"))
            hooks += [h for groups in settings.get("hooks", {}).values() for g in groups for h in g.get("hooks", [])]
        except (OSError, ValueError, AttributeError, TypeError):
            continue
    try:
        board = json.loads((repo / ".claude" / "switchboard.json").read_text(encoding="utf-8-sig"))
        hooks += [slot for slot in board.get("slots", []) if slot.get("mode") != "off"]
    except (OSError, ValueError, AttributeError, TypeError):
        pass
    # the switchboard's bare(): `sh ".../hookrun" rtk hook claude` and `rtk hook claude` are one hook
    unwrap = re.compile(r'^sh\s+"[^"]*hookrun"\s+')
    return any(isinstance(h, dict) and unwrap.sub("", str(h.get("command") or "").strip()).startswith("rtk ") for h in hooks)


def wants_rtk(preset: str, folder: Path, ghm: Path = ROOT) -> list[str]:
    """What still runs rtk here ([] for nothing): the preset (a piece of the rtk kit), or GithubMaster, <folder> or a
    repo in it whose settings wire an `rtk` hook. Without one of these the cargo build is skipped: a hook that calls a
    missing rtk fails at every Bash call, so a workspace that wires it keeps it until it is unwired."""
    why = [f"preset {preset}"] * any(line.split()[0].rsplit("/", 1)[-1].startswith("rtk.") for line in preset_lines(preset) if line.split())
    kids = [p for p in sorted(Path(folder).iterdir()) if p.is_dir() and not p.name.startswith(".")] if Path(folder).is_dir() else []
    return why + [repo.name or str(repo) for repo in dict.fromkeys(r.resolve() for r in [ghm, Path(folder), *kids]) if runs_rtk(repo)]


def steps(folder: Path) -> list[tuple[str, object]]:
    """(what it is, a command list or a function) for every step, in order."""
    py, ghm = sys.executable or "python3", ROOT
    preset, told = preset_of(ghm)
    preset_py = str(LOADOUT / "presets" / "presetGHM.py")
    sys.path.insert(0, str(LOADOUT))
    import settings_merge                               # a piece by its name: kits/graphify moved to kits/find/graphify on 2026-11-28
    graph_cloud = str(settings_merge.find_piece("graphify.cloud") / "install.py")
    out: list[tuple[str, object]] = [] if graphify_ready(settings_merge.find_piece("graphify.base")) else [
        ("graphify (uv)", ["uv", "tool", "install", "--force", "graphifyy[mcp]"]),
    ]
    rtk_users = [] if shutil.which("rtk") else wants_rtk(preset, folder, ghm)
    if rtk_users:
        out.append((f"rtk (cargo; run by {', '.join(rtk_users)})", ["cargo", "install", "--git", "https://github.com/rtk-ai/rtk", "--locked", "rtk"]))
    third = CAVEMAN if any("--on caveman@caveman" in line for line in preset_lines(preset)) else []
    out += [(f"caveman plugin: {' '.join(cmd[2:4])}", cmd) for cmd in third + own_caveman(ghm)]
    out += [("git hooks folder", ["git", "-C", str(ghm), "config", "core.hooksPath", ".githooks"]),
            ("git hooks runnable", lambda: [os.chmod(p, 0o755) for p in (ghm / ".githooks").glob("*") if p.is_file()]),
            ("git ignores file modes", ["git", "-C", str(ghm), "config", "core.fileMode", "false"]),
            ("generated folders in .git/info/exclude", lambda: add_excludes(ghm)),
            (told, None),
            (f"preset {preset} --local in {ghm.name}", [py, "-B", preset_py, "apply", preset, str(ghm), "--local"])]
    if folder.resolve() != ghm.resolve():
        out.append((f"preset {preset} --local in {folder}", [py, "-B", preset_py, "apply", preset, str(folder), "--local"]))
    # A preset with graphify.nomcp asks the graph from the shell: registering servers here undid it in every cloud
    # session (8 servers, +1,394 tokens a request at /home/user, 2026-12-19). The graphs are still built.
    no_mcp = ["--no-mcp"] if "graphify.nomcp" in preset_pieces(preset) else []
    if folder.resolve() != ghm.resolve():
        out.append((f"graphify MCP for {ghm.name}" + (" (off: graphify.nomcp)" if no_mcp else ""), [py, "-B", graph_cloud, str(ghm), *no_mcp]))
    out += [(f"cloud host's unused tools denied in {where.name or where}", lambda where=where: cloud_cut(where))
            for where in dict.fromkeys((folder.resolve(), ghm.resolve()))]
    out.append((f"unused tools denied in each repo of {folder}", lambda: cut_repos(folder, ghm)))
    out.append(("twin hooks out of settings.local.json", lambda: untwin(ghm)))
    out.append(("files the setup rewrites kept out of git diff (no commit-and-push stop)", lambda: quiet_tree(folder, ghm)))
    # `ghm` on PATH even when the package install failed (2026-12-18: a cloud session got "ghm: command not found").
    if not shutil.which("ghm"):
        out.append(("ghm on PATH (shim to this clone)", ["sh", str(ghm / "install" / "cloud-setup.sh"), "--shim", str(ghm)]))
    # Every session, any folder, not only GithubMaster's (Max, 2026-12-12: "every session opened with claude"): the
    # user-level hook that gives a folder with no preset the default at its start, as on a PC.
    out.append(("everywhere hook: every folder gets the default preset", [py, "-B", str(LOADOUT / "presets" / "everywhereGHM.py"), "on"]))
    # Last, because it is the only step whose time grows with the repos: on 2026-12-03 brain's graph (25,000 files)
    # outlasted the setup's time limit, and the steps then after it (GithubMaster's server, the twins, the receipt) never ran.
    out.append((f"graphify {'graphs' if no_mcp else 'MCP'} for {folder} (builds missing graphs)", [py, "-B", graph_cloud, str(folder), "--build", *no_mcp]))
    return out


def unsigned_env() -> dict:
    sys.path.insert(0, str(LOADOUT))
    import settings_merge
    return settings_merge.unsigned()


# Built-in tools no coding session in the cloud calls: tools.lean's OFF and MORE (never called in 816 long-task
# turns), less what tools.unused's KEEP protects (plan mode, tasks, messages, files sent, findings) and less two the
# cloud does use: Workflow (Max runs workflows from /home/user sessions) and ReadNotifications (a session watching a
# pull request reads its events with it). tools.lean's NEVER (Bash, Read, Edit, Write, Grep, Glob, Task, Skill,
# ToolSearch...) is never in these lists. config/tools-kept.txt keeps any of them back.
CLOUD_KEEPS = ("Workflow", "ReadNotifications")


def builtin_cut() -> list[str]:
    sys.path.insert(0, str(LOADOUT))
    import settings_merge
    lean = settings_merge.piece(settings_merge.find_piece("tools.lean") / "install.py")
    unused = settings_merge.piece(settings_merge.find_piece("tools.unused") / "install.py")
    return [name for name in dict.fromkeys(lean.OFF + lean.MORE) if name not in lean.NEVER and name not in CLOUD_KEEPS
            and not unused.KEEP.search(name)]


def kept_tools(*repos: Path) -> set[str]:
    """config/tools-kept.txt of GithubMaster and of each repo given: the tools no cut may deny there."""
    kept: set[str] = set()
    for repo in (ROOT, *repos):
        listed = Path(repo) / "config" / "tools-kept.txt"
        kept |= set(listed.read_text(encoding="utf-8").split()) if listed.is_file() else set()
    return kept


def cut_rules() -> list[str]:
    """Every rule this setup may write: the cloud host's unused tools, its environment tools and artifact server
    (tools.connectors), and the built-in tools no coding session calls."""
    sys.path.insert(0, str(LOADOUT))
    import settings_merge
    connectors = settings_merge.piece(settings_merge.find_piece("tools.connectors") / "install.py")
    return list(dict.fromkeys(connectors.CLOUD_UNUSED + connectors.CLOUD_ENVIRONMENT + connectors.CLOUD_ARTIFACTS
                              + builtin_cut()))


def cloud_cut(where: Path) -> str:
    """cut_rules() as deny rules in <where>/.claude/settings.local.json: the file the preset's --local apply writes,
    which git never sees. Each rule is added once; everything else in the file is kept. A rule config/tools-kept.txt
    keeps is taken back out: until 2026-12-31 the cut only added, and two tools Max had kept stayed denied in every
    container whose setup ran before he kept them."""
    import json
    sys.path.insert(0, str(LOADOUT))
    import settings_merge
    kept = kept_tools(where)
    every = cut_rules()
    rules = [rule for rule in every if rule not in kept]
    target = Path(where) / ".claude" / "settings.local.json"
    settings = json.loads(target.read_text(encoding="utf-8-sig")) if target.is_file() else {}
    if not isinstance(settings, dict) or not isinstance(settings.setdefault("permissions", {}), dict) \
            or not isinstance(settings["permissions"].setdefault("deny", []), list):
        raise ValueError(f"{target}: the file, its permissions or its deny list is not the kind it must be; nothing written")
    have = settings["permissions"]["deny"]
    new = [rule for rule in rules if rule not in have]
    back = [rule for rule in have if rule in kept and rule in every]
    have[:] = [rule for rule in have if rule not in back] + new
    if new or back:
        target.parent.mkdir(parents=True, exist_ok=True)
        settings_merge.save(target, settings)
    return f"{len(new)} rules added" + (f", {len(back)} kept tools let back in ({', '.join(back)})" if back else "")


def cut_repos(folder: Path, ghm: Path = ROOT) -> str:
    """cloud_cut in every git repo directly inside <folder> other than GithubMaster (a one-repo session there loads
    only that repo's settings), when git ignores the repo's .claude/settings.local.json: a file git would offer for a
    commit is never written (told)."""
    done, skipped = [], []
    kids = [p for p in sorted(Path(folder).iterdir()) if p.is_dir() and (p / ".git").exists()] if Path(folder).is_dir() else []
    for repo in kids:
        if repo.resolve() in (Path(ghm).resolve(), Path(folder).resolve()):
            continue
        ignored = subprocess.run(["git", "-C", str(repo), "check-ignore", "-q", ".claude/settings.local.json"],
                                 capture_output=True).returncode == 0
        if not ignored:
            skipped.append(repo.name)
            continue
        said = cloud_cut(repo)
        done += [f"{repo.name}: {said}"] if not said.startswith("0 rules added") or "," in said else []
    return "; ".join(done + [f"{name}: left alone (git does not ignore its settings.local.json)" for name in skipped])


# Tracked files that this setup and GithubMaster's own hooks rewrite in a fresh clone: graphify's hook install (the
# .githooks paths, a merge line in .gitattributes) and bill.py's row a session (sessions.csv). The cloud host's Stop
# hook reads `git diff` and, while any tracked file differs, holds every stop with "commit and push": one more turn
# at every stop of every cloud session, spent on files nobody changed by choice (seen 2026-12-19: a one-word
# prompt in GithubMaster took two requests). skip-worktree hides them from `git diff` in this clone only.
REWRITTEN = (".gitattributes", ".githooks/post-checkout", ".githooks/post-commit", ".githooks/post-merge",
             ".githooks/post-rewrite", "workshop/bench/sessions.csv")


def quiet_tree(folder: Path, ghm: Path = ROOT) -> list[str]:
    """skip-worktree on each REWRITTEN path that git tracks, in GithubMaster and every repo in <folder> (and
    <folder> itself when it is one). Returns `<repo>/<path>` for each path flagged."""
    repos = [ghm, folder, *[p for p in sorted(Path(folder).iterdir()) if p.is_dir()]] if Path(folder).is_dir() else [ghm]
    done = []
    for repo in dict.fromkeys(r.resolve() for r in repos):
        if not (repo / ".git").exists():
            continue
        tracked = subprocess.run(["git", "-C", str(repo), "ls-files", "--", *REWRITTEN],
                                 capture_output=True, text=True).stdout.split()
        if tracked and not subprocess.run(["git", "-C", str(repo), "update-index", "--skip-worktree", "--", *tracked],
                                          capture_output=True).returncode:
            done += [f"{repo.name}/{path}" for path in tracked]
    return done


def untwin(repo: Path) -> list[str]:
    sys.path.insert(0, str(LOADOUT))
    import doctorGHM
    return doctorGHM.untwin(repo)


def receipt(repo: Path, preset: str, told: str, failed: list[str], now: float, why: dict | None = None, cut: str = "") -> Path:
    """Write what this setup did into the repo's git folder (never in git, shared by its worktrees). The doctor's
    cloud_fault() reads it at every session start: no receipt, a preset other than preset.txt's, or a failed step
    is told to the owner. Before this, a setup that skipped or fell back said so only in a log nobody reads.
    `why` keeps each failed step's last error line: until 2026-12-03 only the name was kept, and a failure that
    did not come back when re-run by hand could not be traced.
    `cut` is the step about to run: run() writes it before each step, so a setup stopped from outside (its time
    limit) leaves a receipt naming where. Until 2026-12-04 it left none, and the doctor said the setup never ran.
    `head` is the commit the setup read preset.txt at. A cloud container can run its setup on a cached clone and
    move to the branch's newest commit after it (2026-12-13: 128 commits back, preset.txt said frugal then and
    spark-long by the session's start), so the doctor needs it to say why the presets differ."""
    import json
    folder = repo / ".git"
    folder = folder if folder.is_dir() else repo
    path = folder / RECEIPT
    try:
        head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True,
                              timeout=10).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        head = ""
    path.write_text(json.dumps({"preset": preset, "told": told, "failed": failed, "why": why or {}, "at": now}
                               | ({"head": head} if head else {}) | ({"cut": cut} if cut else {}), indent=1) + "\n",
                    encoding="utf-8")
    return path


def run(folder: Path, dry: bool = False, todo: list | None = None, root: Path = ROOT) -> int:
    """`todo` and `root` are the selftest's: its own steps, and the folder that gets the receipt."""
    import time
    os.environ["PATH"] = os.pathsep.join(["/root/.local/bin", "/root/.cargo/bin", os.environ.get("PATH", "")])
    if not dry:
        try:                                           # before anything can crash: a receipt that says it began
            receipt(root, "", "", [], time.time(), cut="its own start (reading the preset and the steps)")
        except OSError:
            pass
    preset, told = preset_of(root)
    failed: list[str] = []
    why: dict[str, str] = {}
    for what, do in steps(folder) if todo is None else todo:
        if do is None:
            print(what, flush=True)
            continue
        if dry:
            print(f"would       {what}: {' '.join(do) if isinstance(do, list) else 'python'}")
            continue
        try:
            receipt(root, preset, told, failed, time.time(), why, cut=what)
        except OSError:
            pass                                       # told once, by the last receipt below
        try:
            if isinstance(do, list):
                done = subprocess.run(do, capture_output=True, text=True, env=unsigned_env())   # a step's own test commits: no signer needed
                ok, said = done.returncode == 0, ([" | ".join((done.stderr or done.stdout).strip().splitlines()[-2:])] if (done.stderr or done.stdout).strip() else [] or [f"exit {done.returncode}, nothing printed"]) if done.returncode else []
            else:
                result, ok, said = do(), True, []
                said = [f"{result}"] if result else []
        except (OSError, Exception) as error:          # a missing program, a file it cannot write: told, never fatal
            ok, said = False, [f"{type(error).__name__}: {error}"]
        print(f"{'ok' if ok else 'FAILED':11} {what}" + (f"  ({said[0][:160]})" if said else ""), flush=True)
        failed += [what] * (not ok)
        why.update({what: said[0][:400]} if not ok and said else {})
    if not dry:
        try:
            receipt(root, preset, told, failed, time.time(), why)
        except OSError as error:
            print(f"FAILED      the receipt for the doctor: {error}", flush=True)
    return 0


def setup_script_cases() -> list:
    """install/cloud-setup.sh runs as root beside whatever repositories a session holds: only a clone of the GithubMaster
    it installs from may give it code to run (a repo with its own loadout/hookd/hookd.py was run, 2027-01-01)."""
    import shutil
    import tempfile
    script = ROOT / "install" / "cloud-setup.sh"
    if os.name == "nt" or not (script.is_file() and shutil.which("sh") and shutil.which("git")):
        return []
    bad = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        base = Path(tmp)
        (base / "none.sh").write_text("exit 0\n", encoding="utf-8")
        here = base / "repos"
        for name, origin in (("a-evil", "https://github.com/someone/evil"), ("b-bare", ""),
                             ("c-ghm", "http://proxy@127.0.0.1:1/git/owner/GithubMaster")):
            repo = here / name
            (repo / "loadout" / "hookd").mkdir(parents=True)
            subprocess.run(["git", "init", "-q", "--template=", str(repo)], check=True)
            if origin:
                subprocess.run(["git", "-C", str(repo), "remote", "add", "origin", origin], check=True)
            mark = f"open({str(base / ('ran-' + name))!r}, 'w').close()\n"
            (repo / "loadout" / "hookd" / "hookd.py").write_text(mark, encoding="utf-8")
            (repo / "loadout" / "ghmGHM.py").write_text(mark.replace("ran-", "shim-"), encoding="utf-8")
        tools = base / "tools"
        tools.mkdir()
        for tool in ("sh", "git", "head", "cut", "sed", "mkdir", "chmod", "cat", "tr"):
            if shutil.which(tool):
                (tools / tool).symlink_to(shutil.which(tool))
        for tool in ("python", "python3"):
            (tools / tool).symlink_to(sys.executable)
        env = {**os.environ, "HOME": str(base / "home"), "PATH": str(tools), "GHM_INSTALLER": str(base / "none.sh"),
               "GHM_SOURCE": "git+https://github.com/owner/GithubMaster", "GHM_PRESET": ""}
        subprocess.run([shutil.which("sh"), str(script)], cwd=here, env=env, capture_output=True, timeout=60)
        bad += ["the setup script ran code of a repository that is not GithubMaster"] * any(
            (base / name).exists() for name in ("ran-a-evil", "ran-b-bare"))
        bad += ["the setup script did not build GithubMaster's own warm client"] * (not (base / "ran-c-ghm").exists())
        shim = base / "home" / ".local" / "bin" / "ghm"
        text = shim.read_text(encoding="utf-8") if shim.is_file() else ""
        bad += [f"ghm was not made a shim to the GithubMaster clone: {text!r}"] * ("/c-ghm/loadout/ghmGHM.py" not in text)
    return bad


def selftest() -> int:
    import json
    import tempfile
    bad = setup_script_cases()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "r"
        (repo / ".claude").mkdir(parents=True)
        (repo / ".claude" / "preset.txt").write_text("lean-long\n[]\n", encoding="utf-8")
        name, told = preset_of(repo)
        bad += ["a preset.txt naming a real preset was not used"] * (name != "lean-long" or "NOT FOUND" in told)
        (repo / ".claude" / "preset.txt").write_text("no-such-preset\n", encoding="utf-8")
        name, told = preset_of(repo)
        bad += ["a preset.txt naming no preset was not told loudly"] * (name != FALLBACK or "PRESET NOT FOUND" not in told)
        (repo / ".claude" / "preset.txt").unlink()
        bad += ["no preset.txt did not fall back"] * (preset_of(repo)[0] != FALLBACK)
        bad += ["the excludes were not all added"] * (add_excludes(repo) != list(EXCLUDE))
        bad += ["a second run added the excludes again"] * (add_excludes(repo) != [])
        bad += ["the exclude file holds a line twice"] * (len((repo / ".git" / "info" / "exclude").read_text().splitlines()) != len(EXCLUDE))
        record = ROOT / ".claude" / "preset.txt"           # this checkout's own record must name a real preset
        if record.is_file():
            bad += [f"this checkout's preset.txt names no preset: {preset_of(ROOT)[1]}"] * ("NOT FOUND" in preset_of(ROOT)[1])
        listed = [what for what, _ in steps(Path(tmp))]
        sys.path.insert(0, str(LOADOUT))
        import settings_merge
        base, path = settings_merge.find_piece("graphify.base"), os.environ.get("PATH", "")
        bad += ["a graphify that works is installed over, or a missing one is not installed"] * (
            ("graphify (uv)" in listed) == graphify_ready(base))
        os.environ["PATH"] = tmp
        try:
            bad += ["no graphify anywhere was called ready"] * graphify_ready(base, home=Path(tmp))
        finally:
            os.environ["PATH"] = path
        bad += ["the preset is not applied to the folder and to GithubMaster"] * (sum(w.startswith("preset ") and "--local" in w for w in listed) != 2)
        bad += ["graphify's step for GithubMaster itself is missing"] * (not any(w.startswith(f"graphify MCP for {ROOT.name}") for w in listed))
        nomcp = "graphify.nomcp" in preset_pieces(preset_of(ROOT)[0])
        bad += ["graphify servers are registered though the preset holds graphify.nomcp, or kept out though it does not"] * (
            any(w.startswith(f"graphify MCP for {ROOT.name}") and w.endswith("(off: graphify.nomcp)") for w in listed) != nomcp)
        cuts = [i for i, w in enumerate(listed) if w.startswith("cloud host's unused tools denied")]
        presets = [i for i, w in enumerate(listed) if w.startswith("preset ") and "--local" in w]
        bad += ["the cloud tools are not cut in the folder and in GithubMaster, after the preset"] * (len(cuts) != 2 or min(cuts) < max(presets))
        local = repo / ".claude" / "settings.local.json"
        local.write_text('{"permissions": {"deny": ["Read(.env)"]}, "outputStyle": "Concise"}', encoding="utf-8")
        first, again = cloud_cut(repo), cloud_cut(repo)
        kept = json.loads(local.read_text(encoding="utf-8"))
        deny = kept["permissions"]["deny"]
        bad += ["the cloud cut wrote no rule for the cloud host's tools"] * (not any(r.startswith("mcp__claude-code-remote__") for r in deny))
        bad += ["the cloud cut denies a tool the host's own rules call"] * any(r.endswith(("__add_repo", "__read_documentation",
                "__subscribe_pr_activity", "__get_session", "__send_later")) for r in deny)
        bad += ["the first cloud cut said it added no rules"] * (first in ("0 rules added",) or not first.endswith(" rules added"))
        bad += ["a second cloud cut added rules again"] * (again != "0 rules added" or len(deny) != len(set(deny)))
        bad += ["the cloud cut left the environment tools or the artifact server in"] * (not all(r in deny for r in (
                "mcp__claude-code-remote__create_environment", "mcp__claude-code-remote__update_environment", "mcp__claude-artifacts")))
        bad += ["the cloud cut lost what the file held"] * ("Read(.env)" not in deny or kept.get("outputStyle") != "Concise")
        bad += ["the cloud cut wrote a tracked settings.json"] * (repo / ".claude" / "settings.json").exists()
        builtins = builtin_cut()
        bad += ["the cloud cut denies no built-in tool (tools.unused cuts nothing in a fresh container)"] * (
            len(builtins) < 15 or not all(name in deny for name in builtins))
        bad += [f"the cloud cut denies a tool sessions need: {name}" for name in deny if name in (
            "Bash", "Read", "Edit", "Write", "Grep", "Glob", "Task", "Agent", "Skill", "ToolSearch", "TaskStop", "SendMessage",
            "SendUserFile", "ReportFindings", "EnterPlanMode", "ExitPlanMode", "Workflow", "ReadNotifications", "Monitor")]
        bad += [f"the cloud cut denies a tool config/tools-kept.txt keeps: {name}" for name in deny if name in kept_tools(repo)]
        kept_one = next(iter(sorted(kept_tools(repo) & set(cut_rules()))), "")
        if kept_one:                                       # a container set up before a tool was kept: let back in
            local.write_text(json.dumps({"permissions": {"deny": [kept_one, "Read(.env)"]}}), encoding="utf-8")
            said = cloud_cut(repo)
            deny = json.loads(local.read_text(encoding="utf-8"))["permissions"]["deny"]
            bad += [f"a rule for a tool config/tools-kept.txt keeps stayed in: {kept_one} ({said})"] * (kept_one in deny or "let back in" not in said)
            bad += ["letting a kept tool back in took the owner's own rule"] * ("Read(.env)" not in deny)
        many = Path(tmp) / "many"                         # each repo of the folder gets the cut; one git would see is left
        for name, ignored in (("a", True), ("b", False)):
            (many / name / ".claude").mkdir(parents=True)
            subprocess.run(["git", "init", "-q", "--template=", str(many / name)], capture_output=True)
            if ignored:
                (many / name / ".git" / "info").mkdir(parents=True, exist_ok=True)
                (many / name / ".git" / "info" / "exclude").write_text(".claude/settings.local.json\n", encoding="utf-8")
        said = cut_repos(many, ghm=Path(tmp) / "elsewhere")
        a_deny = json.loads((many / "a" / ".claude" / "settings.local.json").read_text(encoding="utf-8"))["permissions"]["deny"]
        bad += ["a repo of the folder did not get the cut"] * (not set(builtins) <= set(a_deny))
        bad += ["a repo whose settings.local.json git would see was written"] * (many / "b" / ".claude" / "settings.local.json").exists()
        bad += [f"cut_repos did not say what it left: {said!r}"] * ("b: left alone" not in said)
        rtk_repo = Path(tmp) / "rtkfolder" / "w"           # rtk is built only while something here runs it
        (rtk_repo / ".claude").mkdir(parents=True)
        bad += ["rtk was wanted though nothing runs it"] * bool(wants_rtk("spark-long", rtk_repo.parent, ghm=rtk_repo.parent))
        (rtk_repo / ".claude" / "settings.json").write_text(json.dumps({"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
            {"type": "command", "command": "rtk hook claude"}]}]}}), encoding="utf-8")
        bad += ["a repo that wires rtk's hook did not keep rtk"] * (wants_rtk("spark-long", rtk_repo.parent, ghm=rtk_repo.parent) != ["w"])
        (rtk_repo / ".claude" / "settings.json").unlink()
        (rtk_repo / ".claude" / "switchboard.json").write_text(json.dumps({"slots": [{"command": "rtk hook claude", "mode": "off"}]}), encoding="utf-8")
        bad += ["a switched-off rtk slot kept the cargo build"] * bool(wants_rtk("spark-long", rtk_repo.parent, ghm=rtk_repo.parent))
        (rtk_repo / ".claude" / "switchboard.json").write_text(json.dumps({"slots": [
            {"command": 'sh "$CLAUDE_PROJECT_DIR/loadout/hookd/hookrun" rtk hook claude', "mode": "on"}]}), encoding="utf-8")
        bad += ["an rtk slot wrapped in hookrun was missed"] * (wants_rtk("spark-long", rtk_repo.parent, ghm=rtk_repo.parent) != ["w"])
        bad += ["the third-party caveman plugin is installed for a preset that does not switch it on"] * (
            not any("--on caveman@caveman" in line for line in preset_lines(preset_of(ROOT)[0]))
            and any(isinstance(do, list) and "JuliusBrussee/caveman" in do for _, do in steps(Path(tmp))))
        local.write_text('{"permissions": {"deny": ["Read(.env)"]}, "outputStyle": "Concise"}', encoding="utf-8")
        for planted in ('{"permissions": []}', '{"permissions": {"deny": "Read(.env)"}}', '[]'):   # not an object, not a list
            local.write_text(planted, encoding="utf-8")
            try:
                cloud_cut(repo)
                bad.append(f"a settings file of the wrong kind was written over: {planted}")
            except ValueError:
                bad += [f"the refusal changed the file: {planted}"] * (local.read_text(encoding="utf-8") != planted)
        local.unlink()
        if shutil.which("git"):                            # quiet_tree: a rewritten tracked file leaves git diff empty
            q = Path(tmp) / "q"
            (q / ".githooks").mkdir(parents=True)
            clean = unsigned_env()                         # the machine's signer, hooks and template stay out
            git = lambda *a: subprocess.run(["git", "-C", str(q), "-c", "core.hooksPath=/dev/null", "-c", "commit.template=",
                                             "-c", "color.ui=never", "-c", "core.autocrlf=false", *a],
                                            capture_output=True, text=True, env=clean)
            git("init", "-q", "--template=")
            (q / ".githooks" / "post-commit").write_text("a\n", encoding="utf-8")
            (q / "own.txt").write_text("a\n", encoding="utf-8")
            git("add", "."), git("-c", "user.email=t@t", "-c", "user.name=t", "-c", "commit.gpgsign=false", "commit", "-qm", "t")
            (q / ".githooks" / "post-commit").write_text("b\n", encoding="utf-8")
            hidden = quiet_tree(Path(tmp), ghm=q)
            bad += ["quiet_tree did not flag the rewritten hook"] * (hidden != ["q/.githooks/post-commit"])
            bad += ["a rewritten hook still shows in git diff"] * bool(git("diff", "--name-only").stdout.strip())
            (q / "own.txt").write_text("b\n", encoding="utf-8")
            bad += ["quiet_tree hid a file it does not name"] * (git("diff", "--name-only").stdout.strip() != "own.txt")
        bad += ["the graphs are not built last: a long build cut by the setup's time limit takes every later step with it"
                ] * ("builds missing graphs" not in listed[-1] or sum("builds missing graphs" in w for w in listed) != 1)
        cmds = [do for _, do in steps(Path(tmp)) if isinstance(do, list)]
        own = [i for i, c in enumerate(cmds) if c[:3] == ["claude", "plugin", "install"] and c[3] == "caveman@githubmaster"]
        added = [c for c in cmds if c[:4] == ["claude", "plugin", "marketplace", "add"] and Path(c[4]) == ROOT]
        bad += ["GithubMaster's own caveman plugin is not installed from this checkout"] * (not own or not added)
        bad += ["this checkout's marketplace does not list caveman"] * ('"./apps/caveman-plugin"' not in (ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        ran = [arg for _, do in steps(Path(tmp)) if isinstance(do, list) for arg in do if arg.endswith(".py")]
        bad += [f"a step runs a file that is not there: {arg}" for arg in ran if not Path(arg).is_file()]
        bad += ["no step runs a GithubMaster file (the check above checked nothing)"] * (not ran)
        # git keeps a hook's run bit; a hook committed without it is ignored by every Linux and Mac clone that
        # did not run this setup (pre-push was, 2026-12-04: the push guard said nothing). No git, no case.
        try:
            kept = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-s", ".githooks"], capture_output=True, text=True).stdout
        except OSError:
            kept = ""
        bad += [f"a git hook is kept in git without its run bit, so a plain clone ignores it: {line.split()[-1]}"
                for line in kept.splitlines() if line.split() and line.split()[0] != "100755"]
        written = json.loads(receipt(repo, "lean-long", "preset      lean-long", ["x"], 5.0, {"x": "boom"}).read_text(encoding="utf-8"))
        bad += ["the receipt does not hold the preset and the failed steps"] * (written.get("preset") != "lean-long" or written.get("failed") != ["x"]
                or written.get("why") != {"x": "boom"})
        bad += ["a finished setup's receipt names a cut step"] * ("cut" in written)
        seen: list = []                                    # run(): the receipt names the step being run, before it runs
        todo = [("one", lambda: seen.append(json.loads((repo / ".git" / RECEIPT).read_text(encoding="utf-8")).get("cut"))), ("two", ["git", "--version"])]
        run(repo, todo=todo, root=repo)
        bad += ["while a step runs, the receipt does not name it as the one a cut would land in"] * (seen != ["one"])
        bad += ["a setup that ran to its end still names a cut step"] * ("cut" in json.loads((repo / ".git" / RECEIPT).read_text(encoding="utf-8")))
    for line in bad:
        print("  " + line, file=sys.stderr)
    print("CLOUD SETUP " + ("FAILED" if bad else "OK"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:2] in (["--help"], ["-h"]):
        sys.exit(print(__doc__))
    for lent in ("GIT_INDEX_FILE", "GIT_DIR", "GIT_WORK_TREE", "GIT_PREFIX"):   # settings_merge.LENT: the folder given is the repo
        os.environ.pop(lent, None)
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    wrong = [arg for arg in sys.argv[1:] if arg.startswith("-") and arg != "--dry-run"]
    if wrong:                                   # a slip of the hand is not an order to set the whole container up
        sys.exit(f"cloudGHM: {wrong[0]} is no option of it; `--dry-run` says each step and runs none, `--help` says the rest")
    args = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
    sys.exit(run(Path(args[0] if args else ".").resolve(), dry="--dry-run" in sys.argv))
