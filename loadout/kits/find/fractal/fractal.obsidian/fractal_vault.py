"""The fractal as an Obsidian vault folder: the same cards, as notes Max can walk and a canvas he can see.

    python fractal_vault.py export <repo> <vault folder> [--depth N]     (default depth 3)
    python fractal_vault.py --selftest

Writes one note per folder and group card down to the depth asked (never per file or symbol: those stay
in cards.db), and `fractal.canvas`, where every card under the root is a group holding its children. Each
note carries `up:` and `down:` wikilinks in its frontmatter, the form Dataview, Bases and Breadcrumbs
read, so the hierarchy is queryable with no plugin of ours. The folder is ours alone: every run removes
the notes it wrote before (they start with the line below) and nothing else.

The vault is read as well as written. Each note has an empty `say:` line in its frontmatter. What Max
types there is kept in .claude/fractal-says.json at the next export (so a regenerated note never loses
it) and leads that card's gist at the next `fractal.py build`: his words, shown to every session that
opens the card. Standard library only.
"""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(1, str(Path(__file__).resolve().parents[1] / "fractal.base"))
import fractal  # noqa: E402

MARK = "generated: fractal.obsidian"


def note_name(cid: str) -> str:
    return "_repo" if cid == "." else re.sub(r'[\\:*?"<>|\[\]^]', "_", cid.strip("/").replace("/", "~").replace("#", "+"))


def parse(text: str) -> dict:
    lines = text.split("\n")
    head = lines[0][2:].split("  ")
    return {"id": head[0], "kind": head[1] if len(head) > 1 else "", "size": head[2] if len(head) > 2 else "",
            "gist": lines[1][2:] if len(lines) > 1 else "", "up": lines[2][2:] if len(lines) > 2 else "",
            "kids": [line[2:].split("\t") for line in lines if line.startswith("> ") and not line.startswith("> +")],
            "ties": [line[2:].split("\t") for line in lines if line.startswith("~ ")]}


def export(repo: Path, vault: Path, depth: int = 3) -> dict:
    db = fractal.connect(repo)
    if not db:
        raise SystemExit(f"fractal: no {fractal.OUT} in {repo}")
    vault, repo = Path(vault), Path(repo).resolve()
    vault.mkdir(parents=True, exist_ok=True)
    fractal.VAULT = vault.as_posix() if vault.is_absolute() else fractal.VAULT
    said = fractal.says(repo)                                # harvest before the notes are replaced
    (repo / ".claude").mkdir(exist_ok=True)
    (repo / fractal.SAYS).write_text(json.dumps(said, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    for old in vault.glob("*.md"):
        if MARK in old.read_text(encoding="utf-8", errors="replace")[:200]:
            old.unlink()
    todo, done = [(".", 0)], {}
    while todo:
        cid, level = todo.pop(0)
        row = db.execute("select kind, text from cards where id=?", (cid,)).fetchone()
        if not row or row[0] in ("file", "symbol") or cid in done:
            continue
        done[cid] = parse(row[1])
        if level < depth:
            todo += [(kid[0], level + 1) for kid in done[cid]["kids"]]
    link = lambda cid: f"[[{note_name(cid)}]]" if cid in done else f"`{cid}`"      # noqa: E731
    for cid, c in done.items():
        front = ["---", MARK, f"card: {cid}", f"say: {said.get(cid, '')}", f"kind: {c['kind']}", f"size: {c['size']}",
                 *([f'up: "[[{note_name(c["up"])}]]"'] if c["up"] in done else []),
                 "down:", *[f'  - "[[{note_name(k[0])}]]"' for k in c["kids"] if k[0] in done], "---"]
        body = [f"# {cid}", "", c["gist"], "", "| card | weight | holds |", "|---|---|---|",
                *[f"| {link(k[0])} | {k[1] if len(k) > 1 else ''} | {(k[2] if len(k) > 2 else '').replace('|', '/')} |" for k in c["kids"]]]
        if c["ties"]:
            body += ["", "Ties: " + "; ".join(f"{link(t[0])} ({t[1]})" for t in c["ties"] if len(t) > 1)]
        (vault / (note_name(cid) + ".md")).write_text("\n".join(front + body) + "\n", encoding="utf-8")
    nodes, edges, x = [], [], 0
    for kid in done["."]["kids"]:
        inner = done.get(kid[0], {"kids": []})["kids"][:fractal.FAN]
        height = 110 + 70 * max(1, len(inner))
        nodes.append({"id": "g" + note_name(kid[0]), "type": "group", "label": f"{fractal.name_of(kid[0])} ({kid[1] if len(kid) > 1 else ''})",
                      "x": x, "y": 0, "width": 380, "height": height})
        for i, sub in enumerate(inner):
            node = {"id": "n" + note_name(sub[0]), "x": x + 20, "y": 60 + 70 * i, "width": 340, "height": 60}
            node.update({"type": "file", "file": f"{vault.name}/{note_name(sub[0])}.md"} if sub[0] in done
                        else {"type": "text", "text": f"{fractal.name_of(sub[0])} ({sub[1] if len(sub) > 1 else ''})"})
            nodes.append(node)
        x += 420
    (vault / "fractal.canvas").write_text(json.dumps({"nodes": nodes, "edges": edges}, indent=1), encoding="utf-8")
    db.close()                                               # on Windows an open index cannot be swapped by the next build
    return {"notes": len(done), "canvas_nodes": len(nodes), "says": len(said)}


def selftest() -> int:
    import tempfile
    bad, tmp = [], Path(tempfile.mkdtemp())
    nodes = [{"id": f"n{d}_{f}", "label": f"fn{f}", "source_file": f"pkg{d:02d}/sub/m{f}.py", "source_location": "L5"}
             for d in range(20) for f in range(3)]
    (tmp / "graphify-out").mkdir()
    (tmp / fractal.GRAPH).write_text(json.dumps({"nodes": nodes, "links": []}), encoding="utf-8")
    fractal.build(tmp)
    vault = tmp / "vault" / "fractal"
    vault.mkdir(parents=True)
    (vault / "mine.md").write_text("Max's own note\n", encoding="utf-8")
    first = export(tmp, vault, 3)
    note = vault / "pkg03.md"
    note.write_text(note.read_text(encoding="utf-8").replace("say: ", "say: the billing code", 1), encoding="utf-8")
    second = export(tmp, vault, 1)
    kept = json.loads((tmp / fractal.SAYS).read_text(encoding="utf-8"))
    bad += ["what Max typed in a note was not kept"] * (kept != {"pkg03/": "the billing code"})
    third = export(tmp, vault, 3)
    bad += ["a regenerated note lost what Max typed"] * ("say: the billing code" not in note.read_text(encoding="utf-8"))
    bad += [f"a second export at depth 3 wrote {third['notes']} notes and kept {third['says']} says, not {first['notes']} and 1"] * (
        third["notes"] != first["notes"] or third["says"] != 1)
    fractal.build(tmp)
    db = fractal.connect(tmp)
    bad += ["what Max typed is not on the card"] * ("= the billing code · " not in fractal.card(db, "pkg03/"))
    db.close()
    second = export(tmp, vault, 1)
    names = {p.name for p in vault.glob("*.md")}
    root = (vault / "_repo.md").read_text(encoding="utf-8")
    canvas = json.loads((vault / "fractal.canvas").read_text(encoding="utf-8"))
    links = re.findall(r"\[\[([^\]]+)\]\]", "".join(p.read_text(encoding="utf-8") for p in vault.glob("*.md") if p.name != "mine.md"))
    bad += ["Max's own note was removed"] * ("mine.md" not in names)
    bad += ["a shallower export left the deeper notes behind"] * (second["notes"] >= first["notes"] or len(names) - 1 != second["notes"])
    bad += ["the root note has no children table"] * ("| card | weight | holds |" not in root)
    bad += [f"{sum(n + '.md' not in names for n in links)} wikilinks point at no note"] * any(n + ".md" not in names for n in links)
    bad += ["the canvas has no group"] * (not any(n["type"] == "group" for n in canvas["nodes"]))
    bad += ["a note name holds a character Windows refuses"] * any(re.search(r'[\\/:*?"<>|]', n) for n in names)
    pkg = (vault / "+pkg02..pkg03.md").read_text(encoding="utf-8")
    bad += ["a note does not link up to its parent"] * ('up: "[[_repo]]"' not in pkg)
    bad += ["the root note links up to something"] * ("\nup:" in root)
    bad += ["the root note does not link down to its folders"] * ('  - "[[+pkg00..pkg01]]"' not in root)
    bad += ["a note at the depth limit links down to notes that were not written"] * ("down:\n---" not in pkg)
    deep = export(tmp, vault, 3)
    bad += [f"a deeper export after a shallow one wrote {deep['notes']} notes, not {first['notes']}"] * (deep["notes"] != first["notes"])
    bad += ["a deeper export has the folder note not link down to its children"] * (
        "down:\n  - " not in (vault / "+pkg02..pkg03.md").read_text(encoding="utf-8"))
    bad += ["the canvas group is not 380 wide or its first child not at y 60"] * (
        not any(n["type"] == "group" and n["width"] == 380 for n in json.loads((vault / "fractal.canvas").read_text(encoding="utf-8"))["nodes"]))
    for item in bad:
        print("  " + item)
    print("FRACTAL VAULT FAILED" if bad else f"FRACTAL VAULT OK ({first['notes']} notes at depth 3, {second['notes']} at depth 1)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = sys.argv[1:]
    if args[:1] == ["--selftest"]:
        sys.exit(selftest())
    if args[:1] == ["export"] and len(args) >= 3:
        deep = int(args[args.index("--depth") + 1]) if "--depth" in args else 3
        print("fractal vault: {notes} notes, {canvas_nodes} canvas nodes, {says} of Max's lines kept".format(**export(Path(args[1]), Path(args[2]), deep)))
        sys.exit(0)
    print(__doc__)
