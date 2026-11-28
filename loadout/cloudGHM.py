"""cloudGHM - make a fresh cloud container ready for GithubMaster's pieces. The environment's setup script runs it.

    python3 -B GithubMaster/loadout/cloudGHM.py <folder>             # <folder>: where the repos are cloned
    python3 -B GithubMaster/loadout/cloudGHM.py <folder> --dry-run   # say each step, run none
    python3 -B GithubMaster/loadout/cloudGHM.py --selftest

The environment's setup script (claude.ai, the environment's settings) is one line that runs this file:

    if [ -f GithubMaster/loadout/cloudGHM.py ]; then python3 -B GithubMaster/loadout/cloudGHM.py . || true; fi

Why it lives here and not in the environment's settings: until 2026-11-28 the whole script lived there, out of git.
Presets moved to loadout/presets/use/, the script still looked for presets/lean-talk.json, found nothing, and every
cloud session ran lean-long without a word. A step here changes with the code it calls, and is tested with it.

Steps, in order. Each one is told `ok` or `FAILED`; no step stops the next, and the script always exits 0, because a
failing setup script stops the session from starting at all.
  1. tools: graphify with its MCP extra (uv), rtk (cargo, only if missing)
  2. the caveman plugin's files, switched off at user level (a preset that wants it switches it on in its repos)
  3. GithubMaster's git: its hooks folder (.githooks, made runnable), file modes ignored, generated folders
     in .git/info/exclude (each line added once: the old script added them again at every build)
  4. the preset: the one .claude/preset.txt names (the repo's record, in git). A name no preset file has is told
     loudly, and lean-long is applied instead. No folder is ever guessed: presetGHM finds a preset by its name
  5. the preset applied --local to GithubMaster, and to <folder> (a multi-repo session starts there, and loads
     hooks only from there)
  6. graphify's MCP server registered for <folder> and for GithubMaster itself (a one-repo session starts inside
     the repo: on 2026-11-28 the server was registered only for <folder>, and the session had none)
  7. the doctor's untwin(): a hook settings.local.json runs that settings.json already runs is taken out. The
     setup can run older code than the session; the doctor does the same again at every session start
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]             # the GithubMaster checkout this file is in
LOADOUT = ROOT / "loadout"
FALLBACK = "lean-long"
EXCLUDE = ("graphify-out/", "__pycache__/", ".claude/worktrees/")
CAVEMAN = [["claude", "plugin", "marketplace", "add", "JuliusBrussee/caveman"],
           ["claude", "plugin", "install", "caveman@caveman"],
           ["claude", "plugin", "disable", "caveman@caveman", "--scope", "user"]]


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
    """Each EXCLUDE line not already in the clone's .git/info/exclude, added once. Returns what was added."""
    exclude = repo / ".git" / "info" / "exclude"
    have = exclude.read_text(encoding="utf-8").splitlines() if exclude.is_file() else []
    new = [line for line in EXCLUDE if line not in have]
    if new:
        exclude.parent.mkdir(parents=True, exist_ok=True)
        exclude.write_text("\n".join(have + new) + "\n", encoding="utf-8")
    return new


def steps(folder: Path) -> list[tuple[str, object]]:
    """(what it is, a command list or a function) for every step, in order."""
    py, ghm = sys.executable or "python3", ROOT
    preset, told = preset_of(ghm)
    preset_py = str(LOADOUT / "presets" / "presetGHM.py")
    graph_cloud = str(LOADOUT / "kits" / "graphify" / "graphify.cloud" / "install.py")
    out: list[tuple[str, object]] = [
        ("graphify (uv)", ["uv", "tool", "install", "--force", "graphifyy[mcp]"]),
    ]
    if not shutil.which("rtk"):
        out.append(("rtk (cargo)", ["cargo", "install", "--git", "https://github.com/rtk-ai/rtk", "--locked", "rtk"]))
    out += [(f"caveman plugin: {' '.join(cmd[2:4])}", cmd) for cmd in CAVEMAN]
    out += [("git hooks folder", ["git", "-C", str(ghm), "config", "core.hooksPath", ".githooks"]),
            ("git hooks runnable", lambda: [os.chmod(p, 0o755) for p in (ghm / ".githooks").glob("*") if p.is_file()]),
            ("git ignores file modes", ["git", "-C", str(ghm), "config", "core.fileMode", "false"]),
            ("generated folders in .git/info/exclude", lambda: add_excludes(ghm)),
            (told, None),
            (f"preset {preset} --local in {ghm.name}", [py, "-B", preset_py, "apply", preset, str(ghm), "--local"])]
    if folder.resolve() != ghm.resolve():
        out.append((f"preset {preset} --local in {folder}", [py, "-B", preset_py, "apply", preset, str(folder), "--local"]))
    out += [(f"graphify MCP for {folder} (builds missing graphs)", [py, "-B", graph_cloud, str(folder), "--build"])]
    if folder.resolve() != ghm.resolve():
        out.append((f"graphify MCP for {ghm.name}", [py, "-B", graph_cloud, str(ghm)]))
    out.append(("twin hooks out of settings.local.json", lambda: untwin(ghm)))
    return out


def untwin(repo: Path) -> list[str]:
    sys.path.insert(0, str(LOADOUT))
    import doctorGHM
    return doctorGHM.untwin(repo)


def run(folder: Path, dry: bool = False) -> int:
    os.environ["PATH"] = os.pathsep.join(["/root/.local/bin", "/root/.cargo/bin", os.environ.get("PATH", "")])
    for what, do in steps(folder):
        if do is None:
            print(what, flush=True)
            continue
        if dry:
            print(f"would       {what}: {' '.join(do) if isinstance(do, list) else 'python'}")
            continue
        try:
            if isinstance(do, list):
                done = subprocess.run(do, capture_output=True, text=True)
                ok, said = done.returncode == 0, (done.stderr or done.stdout).strip().splitlines()[-1:] if done.returncode else []
            else:
                result, ok, said = do(), True, []
                said = [f"{result}"] if result else []
        except (OSError, Exception) as error:          # a missing program, a file it cannot write: told, never fatal
            ok, said = False, [f"{type(error).__name__}: {error}"]
        print(f"{'ok' if ok else 'FAILED':11} {what}" + (f"  ({said[0][:160]})" if said else ""), flush=True)
    return 0


def selftest() -> int:
    import json
    import tempfile
    bad = []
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
        bad += ["the preset is not applied to the folder and to GithubMaster"] * (sum(w.startswith("preset ") and "--local" in w for w in listed) != 2)
        bad += ["graphify is not registered for GithubMaster itself"] * (not any(w == f"graphify MCP for {ROOT.name}" for w in listed))
        bad += ["the twins are not taken out last"] * (listed[-1] != "twin hooks out of settings.local.json")
        json.dumps(listed)
    for line in bad:
        print("  " + line, file=sys.stderr)
    print("CLOUD SETUP " + ("FAILED" if bad else "OK"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    args = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
    sys.exit(run(Path(args[0] if args else ".").resolve(), dry="--dry-run" in sys.argv))
