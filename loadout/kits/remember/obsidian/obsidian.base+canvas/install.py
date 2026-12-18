"""Install the architecture canvas (canvas_map.py): the repo drawn for Obsidian, redrawn when a session starts.

    python <GithubMaster>/loadout/kits/remember/obsidian/obsidian.base+canvas/install.py <repo>
    python install.py --selftest

Needs graphify.base+map (its graph and its list of skipped folders) and obsidian.base (a vault to show it in).
The picture is architecture.canvas at the repo root. It is redrawn, never edited, so it is gitignored and
registered in config/allowed-new.txt. One line about it goes in VAULT.md. Safe to run again; it only adds.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

FILE, PICTURE = ".claude/hooks/canvas_map.py", "architecture.canvas"
HOOK = f'python -S -B "$CLAUDE_PROJECT_DIR/{FILE}"'
LINE = (f"- `{PICTURE}` is the code drawn from graphify's graph: a box per file, an arrow where one uses another. "
        "It is redrawn at every session start; nobody edits it.")


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    for needed, piece in ((".claude/hooks/graph_map.py", "graphify.base+map"), ("VAULT.md", "obsidian.base")):
        if not (repo / needed).is_file():
            raise SystemExit(f"REFUSED: obsidian.base+canvas needs {piece} installed first.")
    shutil.copyfile(HERE / "canvas_map.py", repo / FILE)
    settings_merge.merge(repo, {"SessionStart": [{"hooks": [{"type": "command", "command": HOOK}]}]},
                         [f"Edit({FILE})", f"Write({FILE})"])
    settings_merge.allow_new(repo, [PICTURE], "obsidian.base+canvas")
    settings_merge.ignore(repo, [PICTURE], "obsidian.base+canvas: the picture is redrawn, never committed")
    settings_merge.append_lines(repo / "VAULT.md", [LINE], repo=repo)


def selftest() -> int:
    """Installed into a throwaway git repo: refused with nothing written without graphify.base+map and obsidian.base;
    with them, canvas_map.py and its hook, the picture gitignored and registered, one line in VAULT.md, a second
    install changes nothing."""
    import json
    import subprocess
    import tempfile

    bad = []
    tree = lambda repo: {p.relative_to(repo).as_posix(): p.read_bytes() for p in repo.rglob("*")
                         if p.is_file() and ".git" not in p.relative_to(repo).parts}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "repo"
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        for missing in ("graph_map.py", "VAULT.md"):
            try:
                install(repo)
                bad.append(f"installed without {missing}")
            except SystemExit as refusal:
                bad += ["the refusal does not say REFUSED"] * ("REFUSED" not in str(refusal))
            bad += ["a refused install copied canvas_map.py"] * (repo / FILE).exists()
            if missing == "graph_map.py":
                (repo / ".claude" / "hooks").mkdir(parents=True)
                shutil.copyfile(settings_merge.find_piece("graphify.base+map") / "graph_map.py", repo / ".claude" / "hooks" / "graph_map.py")
        settings_merge.piece(settings_merge.find_piece("obsidian.base") / "install.py").install(repo, "tpl", "notes", [])
        install(repo)
        bad += ["canvas_map.py was not copied"] * (not (repo / FILE).is_file() or (repo / FILE).read_bytes() != (HERE / "canvas_map.py").read_bytes())
        bad += ["the SessionStart hook is missing"] * (HOOK not in [h["command"] for g in json.loads(
            (repo / ".claude/settings.json").read_text(encoding="utf-8"))["hooks"].get("SessionStart", []) for h in g["hooks"]])
        bad += ["the picture is not gitignored"] * (PICTURE not in (repo / ".gitignore").read_text(encoding="utf-8").splitlines())
        bad += ["the picture is not in config/allowed-new.txt"] * (PICTURE not in (repo / "config/allowed-new.txt").read_text(encoding="utf-8").splitlines())
        bad += ["VAULT.md does not have the canvas line once"] * ((repo / "VAULT.md").read_text(encoding="utf-8").count(LINE) != 1)
        before = tree(repo)
        install(repo)
        bad += ["a second install changed the workspace"] * (tree(repo) != before)
        (repo / "graphify-out").mkdir()
        (repo / "graphify-out" / "graph.json").write_text(json.dumps({
            "nodes": [{"id": "a", "source_file": "src/a.py", "file_type": "code"},
                      {"id": "b", "source_file": "src/b.py", "file_type": "code"}],
            "links": [{"source": "a", "target": "b"}]}), encoding="utf-8")
        said = subprocess.run([sys.executable, "-S", "-B", str(repo / FILE)], capture_output=True, text=True, encoding="utf-8")
        canvas = json.loads((repo / PICTURE).read_text(encoding="utf-8")) if (repo / PICTURE).is_file() else {}
        boxes = sorted(node["id"] for node in canvas.get("nodes", []) if node.get("type") == "text")
        bad += [f"the installed hook drew boxes {boxes}, not one per code file"] * (boxes != ["src/a.py", "src/b.py"])
        bad += ["the canvas has no arrow from a.py to b.py"] * ([(e["fromNode"], e["toNode"]) for e in canvas.get("edges", [])] != [("src/a.py", "src/b.py")])
        bad += ["the installed hook printed something"] * bool((said.stdout + said.stderr).strip())
    for item in bad:
        print("  " + item)
    print("OBSIDIAN.BASE+CANVAS FAILED" if bad else "OBSIDIAN.BASE+CANVAS OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("obsidian.base+canvas installed")
