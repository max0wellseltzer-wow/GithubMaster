"""Tie each memory note to the files it names, so what was learned about a file reaches whoever touches it.

    python memory_links.py write [repo]       notes -> .claude/rules/memory/ and memory nodes in graph.json
    python memory_links.py about <path> [repo] the live notes tied to a file or folder, newest first
    python memory_links.py --start            SessionStart: write, then one line
    python memory_links.py --selftest

Installed by memory.graph as .claude/hooks/memory_links.py, beside memory.py (memory.base), whose notes it
reads and never changes. A note is tied to every repo path it names: in its sources, in its body, or as a
bare file name that only one tracked file has. A replaced note is tied to nothing; the note that replaced
it is.

Two outputs, both rebuilt whole and never committed:
  .claude/rules/memory/   one path-scoped rule per tied path. Claude Code loads it only when a session reads
                          or edits a matching file, so a ruling, failure or decision about a file costs nothing
                          at session start and is in front of the session the moment it works there.
  graphify-out/graph.json one node per live note (file_type "memory", community "memory"), linked
                          "remembers" to the node of each file it names, so `graphify explain <file>`,
                          `graphify query` and the graph's MCP tools find the notes beside the code. Skipped
                          while graphify.base rebuilds the graph (its lock is there) and when there is no
                          graph. The graph keeps its date, so graph_fresh never takes it for rebuilt.
Standard library only.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))                                   # in a workspace: memory.py is beside this file
sys.path.insert(1, str(HERE.parent / "memory.base"))            # in GithubMaster: the piece beside this one
import memory  # noqa: E402

OUT, GRAPH, LOCK = ".claude/rules/memory", "graphify-out/graph.json", "graphify-out/.fresh.lock"
CAP, LIMIT, KIND = 1_200, 300, "memory"
PATHISH = re.compile(r"(?<![\w/.$<-])((?:[\w.+-]+/)+[\w.+-]*|[\w.+-]+\.[A-Za-z]{1,5})(?![\w/])")


def tracked(root: Path) -> list[str]:
    """The repo's files, from git; every file under it when it is not a git repo."""
    try:
        out = subprocess.run(["git", "-C", str(root), "ls-files"], capture_output=True, text=True, timeout=60)
        if out.returncode == 0:
            return out.stdout.splitlines()
    except (OSError, subprocess.TimeoutExpired):
        pass
    return [p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and ".git" not in p.parts]


def links(root: Path) -> dict[str, list[dict]]:
    """Each tied path (a folder ends in /), and the live notes that name it, newest first."""
    memory.ROOT = root
    files = tracked(root)
    alone: dict[str, list[str]] = {}
    for name in files:
        alone.setdefault(name.rsplit("/", 1)[-1], []).append(name)
    tied: dict[str, list[dict]] = {}
    for note in memory.notes():
        if note["replaced"]:
            continue
        text = (root / note["path"]).read_text(encoding="utf-8", errors="replace")
        found = set()
        for word in PATHISH.findall(text):
            word = word.strip("./") if word.startswith("./") else word.rstrip(".")
            if not word or word == note["path"] or ".." in word:
                continue
            target = root / word
            if target.is_file():
                found.add(target.relative_to(root).as_posix())
            elif target.is_dir() and "/" in word.rstrip("/"):            # a top folder alone would tie to everything
                found.add(target.relative_to(root).as_posix() + "/")
            elif "/" not in word and len(alone.get(word, [])) == 1:
                found.add(alone[word][0])
        for path in found - {note["path"]}:
            tied.setdefault(path, []).append(note)
    return tied


def rule_text(path: str, found: list[dict]) -> str:
    glob = path + "**" if path.endswith("/") else path
    head = (f'---\npaths:\n  - "{glob}"\n---\n\nMemory about `{path}`: read a note before changing what it covers. '
            "A note is never edited; correct one with `python .claude/hooks/memory.py add <type> \"<title>\" "
            "--replaces <note>`.\n\n")
    lines, size = [], len(head)
    for note in found:
        line = f"- {note['date'][:10]} {note['type']}: {note['title']} ({note['path']})"
        line += "  STALE" if note["stale"] else ""
        if size + len(line) + 1 > CAP:
            lines.append(f"- (+{len(found) - len(lines)} more: python .claude/hooks/memory_links.py about {path})")
            break
        lines.append(line)
        size += len(line) + 1
    return head + "\n".join(lines) + "\n"


def write_rules(root: Path, tied: dict[str, list[dict]]) -> int:
    out = root / OUT
    shutil.rmtree(out, ignore_errors=True)
    if not tied:
        return 0
    out.mkdir(parents=True, exist_ok=True)       # another session's start may have made it since the line above
    ranked = sorted(tied.items(), key=lambda item: (-len(item[1]), item[0]))[:LIMIT]
    for path, found in ranked:
        name = re.sub(r"[^A-Za-z0-9._-]", "_", path.strip("/"))
        (out / f"{name}.md").write_text(rule_text(path, found), encoding="utf-8", newline="\n")
    return len(ranked)


def write_graph(root: Path, tied: dict[str, list[dict]]) -> int:
    """Put the live notes in graph.json as nodes tied to the files they name. Returns the links written."""
    graph_file = root / GRAPH
    if not graph_file.is_file() or (root / LOCK).is_file():
        return 0
    stamp = graph_file.stat().st_mtime
    try:
        graph = json.loads(graph_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return 0
    edges = "links" if "links" in graph else "edges"
    ours = {n["id"] for n in graph.get("nodes", []) if n.get("file_type") == KIND}
    nodes = [n for n in graph.get("nodes", []) if n["id"] not in ours]
    links_ = [e for e in graph.get(edges, []) if e.get("source") not in ours and e.get("target") not in ours]
    file_node, rank = {}, {}
    for n in nodes:                                    # a file's own node: labelled with its name, else at line 1, else any
        src = str(n.get("source_file", "")).replace("\\", "/")
        score = 2 if n.get("label") == src.rsplit("/", 1)[-1] else 1 if n.get("source_location") in ("L1", None) else 0
        if src and score > rank.get(src, -1):
            file_node[src], rank[src] = n["id"], score
    community = max([n.get("community", 0) for n in nodes if isinstance(n.get("community"), int)] or [0]) + 1
    added, wrote = {}, 0
    for path, found in tied.items():
        targets = [file_node[path]] if path in file_node else \
            [nid for src, nid in file_node.items() if path.endswith("/") and src.startswith(path)][:1]
        for note in found:
            nid = "memory:" + note["path"]
            if nid not in added:
                added[nid] = {"id": nid, "label": f"{note['type']}: {note['title']}", "norm_label": note["title"].lower(),
                              "file_type": KIND, "source_file": note["path"], "source_location": "L1",
                              "community": community, "community_name": KIND}
            for target in targets:
                links_.append({"source": nid, "target": target, "relation": "remembers",
                               "confidence": "EXTRACTED", "confidence_score": 1.0})
                wrote += 1
    graph["nodes"], graph[edges] = nodes + list(added.values()), links_
    temp = graph_file.with_suffix(".memory.tmp")
    temp.write_text(json.dumps(graph, ensure_ascii=False), encoding="utf-8")
    for attempt in range(100):         # Windows refuses the swap while graph_fresh (the same session start) or another
        try:                           # session's hook reads graph.json (ticket 49): wait it out, as graph_fresh does
            os.replace(temp, graph_file)
            break
        except PermissionError:
            if attempt == 99:
                raise                  # always refused: the start hook fails as before, the graph is left as it was
            time.sleep(0.05)
    os.utime(graph_file, (stamp, stamp))               # still as old as graphify left it: staleness is graph_fresh's call
    return wrote


def write(root: Path) -> tuple[int, int, int]:
    root = Path(root).resolve()
    tied = links(root)
    return len({n["path"] for found in tied.values() for n in found}), write_rules(root, tied), write_graph(root, tied)


def about(path: str, root: Path) -> int:
    tied, path = links(Path(root).resolve()), path.replace("\\", "/").strip("/")
    found = {n["path"]: n for key, notes in tied.items() if key.rstrip("/") == path or
             (key.endswith("/") and path.startswith(key)) or key.startswith(path + "/") for n in notes}
    for note in sorted(found.values(), key=lambda n: n["date"], reverse=True):
        print(f"{note['date'][:10]}  {note['type']:10}  {note['title']}  ({note['path']})")
    if not found:
        print(f"no live memory note names {path}")
    return 0


def start() -> int:
    try:
        event = {} if sys.stdin.isatty() else json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        event = {}
    at = Path(os.path.abspath(str((event if isinstance(event, dict) else {}).get("cwd") or memory.ROOT)))
    root = next((p for p in (at, *at.parents) if (p / ".git").exists()), memory.ROOT)   # a worktree has its own .git file
    notes, rules, linked = write(root)
    if notes:
        print(f"MEMORY LINKS: {notes} notes are tied to the files they name; a file's notes reach you when you first "
              f"touch it ({rules} files). `python .claude/hooks/memory_links.py about <path>` lists them"
              + (f"; the code graph holds them too ({linked} links)." if linked else "."))
    return 0


def selftest() -> int:
    import tempfile
    bad, tmp = [], Path(tempfile.mkdtemp())
    for name in ("src/app/core.py", "src/app/util.py", "docs/guide.md", "lone_name.py", "a/x/same.py", "b/x/same.py"):
        (tmp / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp / name).write_text("x = 1\n", encoding="utf-8")
    (tmp / ".git").mkdir()                                       # not a real repo: tracked() falls back to the folder
    (tmp / "config").mkdir()
    (tmp / "config" / "memory-types.txt").write_text("decisions = memory/decisions\nfailures = memory/failures\n", encoding="utf-8")

    def note(kind: str, name: str, body: str, replaces: str = "") -> str:
        path = tmp / "memory" / kind / "2026" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"---\ntype: {kind}\ndate: 2026-11-{name[:2]}T10:00:00Z\nsources:\n  - src/app/core.py\n"
                        + (f"replaces: {replaces}\n" if replaces else "") + f"---\n# {name[3:-3]}\n\n{body}\n", encoding="utf-8")
        return path.relative_to(tmp).as_posix()

    old = note("decisions", "01_old-ruling.md", "About `docs/guide.md`.")
    note("decisions", "02_new-ruling.md", "Replaces the old one. Also lone_name.py and same.py and src/app/.", replaces=old)
    note("failures", "03_broke-util.md", "The rebuild of src/app/util.py broke twice. Not loadout/ nor ../etc.")
    (tmp / "graphify-out").mkdir()
    graph = {"nodes": [{"id": "core", "label": "core.py", "source_file": "src/app/core.py", "source_location": "L1", "community": 0},
                       {"id": "core_f", "label": "f()", "source_file": "src/app/core.py", "source_location": "L9", "community": 0},
                       {"id": "util", "label": "util.py", "source_file": "src/app/util.py", "source_location": "L1", "community": 1},
                       {"id": "why", "label": "core: what it is for", "source_file": "src/app/core.py", "source_location": "L1", "community": 0}],
             "links": [{"source": "core_f", "target": "core", "relation": "contains"}]}
    (tmp / GRAPH).write_text(json.dumps(graph), encoding="utf-8")
    os.utime(tmp / GRAPH, (1_000_000, 1_000_000))
    (tmp / ".claude" / "rules").mkdir(parents=True)
    (tmp / ".claude" / "rules" / "mine.md").write_text("Max's rule", encoding="utf-8")

    tied = links(tmp)
    first = write(tmp)
    again = write(tmp)
    rules = {p.name: p.read_text(encoding="utf-8") for p in (tmp / OUT).glob("*.md")}
    saved = json.loads((tmp / GRAPH).read_text(encoding="utf-8"))
    ours = [n for n in saved["nodes"] if n.get("file_type") == KIND]
    bad += ["the replaced note is still tied"] * any(n["path"] == old for found in tied.values() for n in found)
    bad += ["a sources entry was not tied"] * (len(tied.get("src/app/core.py", [])) != 2)
    bad += ["a path in the body was not tied"] * ("src/app/util.py" not in tied)
    bad += ["a bare name only one file has was not tied"] * ("lone_name.py" not in tied)
    bad += ["a bare name two files have was tied"] * any(p.endswith("same.py") for p in tied)
    bad += ["a folder was not tied as a folder"] * ("src/app/" not in tied)
    bad += ["a missing or outside path was tied"] * any(p.startswith(("loadout", "..", "etc")) for p in tied)
    bad += ["a rule is not path-scoped to its file"] * (not rules.get("src_app_core.py.md", "").startswith('---\npaths:\n  - "src/app/core.py"\n---\n'))
    bad += ["a folder's rule does not cover the folder"] * ('"src/app/**"' not in rules.get("src_app.md", ""))
    bad += ["a rule does not name its note"] * ("broke-util" not in rules.get("src_app_util.py.md", ""))
    bad += ["Max's own rule was touched"] * ((tmp / ".claude" / "rules" / "mine.md").read_text(encoding="utf-8") != "Max's rule")
    bad += [f"{len(ours)} memory nodes, wanted 2"] * (len(ours) != 2)
    bad += ["a note is not linked to its file's node"] * (not any(e["source"].startswith("memory:") and e["target"] == "core"
                                                                  for e in saved["links"]))
    bad += ["a note was linked to a node that is not its file's own"] * any(e["target"] == "why" for e in saved["links"])
    bad += ["a second write changed the counts"] * (first != again)
    bad += ["the code's own nodes or links were lost"] * (len(saved["nodes"]) - len(ours) != 4 or
                                                         {"source": "core_f", "target": "core", "relation": "contains"} not in saved["links"])
    bad += ["the graph's date moved, so it would look rebuilt"] * ((tmp / GRAPH).stat().st_mtime != 1_000_000)
    # Windows refuses the swap while graph_fresh, at the same session start, reads graph.json (ticket 49)
    swap, doze, naps, calls, refuse = os.replace, time.sleep, [], [], [3]
    def busy(src, dst):
        calls.append(dst)
        if len(calls) <= refuse[0]:
            raise PermissionError(13, "Permission denied")
        swap(src, dst)
    os.replace, time.sleep = busy, naps.append
    try:
        (tmp / GRAPH).write_text(json.dumps(graph), encoding="utf-8")
        try:
            put = write_graph(tmp, tied)
        except PermissionError:
            put = -1
        kept = [n for n in json.loads((tmp / GRAPH).read_text(encoding="utf-8"))["nodes"] if n.get("file_type") == KIND]
        bad += ["a swap refused 3 times was not taken on the retry"] * (put != first[2] or len(kept) != 2)
        bad += ["the retry did not wait 0.05 s or more before each try"] * (len(naps) != 3 or min(naps, default=0) < 0.05)
        (tmp / GRAPH).write_text(json.dumps(graph), encoding="utf-8")
        calls[:], naps[:], refuse[0] = [], [], 10 ** 6
        try:
            write_graph(tmp, tied)
            bad += ["a swap always refused was swallowed: the start would say the graph holds the notes"]
        except PermissionError:
            bad += [f"a swap always refused gave up after {len(calls)} tries, not 100"] * (len(calls) != 100)
        bad += [f"a swap always refused held the session start {sum(naps):.1f} s, naps up to {max(naps, default=0)} s "
                "(at most 0.1 s each, 6 s in all)"] * (max(naps, default=0) > 0.1 or sum(naps) > 6)
        bad += ["a refused swap changed the graph"] * ("memory" in (tmp / GRAPH).read_text(encoding="utf-8"))
    finally:
        os.replace, time.sleep = swap, doze
    # two sessions start at once: the other start makes the rules folder again between this one's remove and its make
    # (ghm gauntlet, `parallel`, on the PC 2026-12-24: FileExistsError, WinError 183, and the start hook exits 1)
    clear, shutil.rmtree = shutil.rmtree, lambda *args, **more: None
    try:
        twice = write_rules(tmp, tied)
    except FileExistsError:
        twice = -1
    finally:
        shutil.rmtree = clear
    bad += ["a start beside another start crashed on the rules folder the other had just made"] * (twice != first[1])
    (tmp / LOCK).write_text("", encoding="utf-8")
    bad += ["the graph was written during a rebuild"] * (write_graph(tmp, tied) != 0)
    long = [{"date": "2026-11-20", "type": "facts", "title": "t" * 80, "path": "memory/x.md", "stale": False}] * 40
    bad += ["a rule outgrew its cap"] * (len(rule_text("a.py", long).encode()) > CAP + 120 or "more:" not in rule_text("a.py", long))
    for item in bad:
        print("  " + item)
    print("MEMORY LINKS FAILED" if bad else f"MEMORY LINKS OK ({first[0]} notes, {first[1]} rules, {first[2]} graph links)")
    shutil.rmtree(tmp, ignore_errors=True)
    return 1 if bad else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--selftest"]:
        sys.exit(selftest())
    if args[:1] == ["--start"]:
        sys.exit(start())
    if args[:1] == ["write"]:
        print("memory links: %d notes, %d rule files, %d graph links" % write(Path(args[1] if len(args) > 1 else ".")))
    elif args[:1] == ["about"] and len(args) > 1:
        sys.exit(about(args[1], Path(args[2] if len(args) > 2 else ".")))
    else:
        print(__doc__)
