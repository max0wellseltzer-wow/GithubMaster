"""Obsidian vaults: the notes and links in every vault of every repo, and Deck's own state as a vault.

    deck vault list                      each vault: where, notes, links, broken links
    deck vault links NOTE                a note's links out and its backlinks
    deck vault broken [VAULT]            links that point at no note (what Obsidian draws as an empty node)
    deck vault export [DIR]              Deck's projects, tasks, notes, decisions, log as linked notes and a
                                         canvas; DIR defaults to DECK_HOME/vault (never inside a repo)

A vault is a folder holding .obsidian/ or VAULT.md. Both link styles are read: [[wikilinks]] (found by note
name, as Obsidian does) and [text](relative/path.md) (brain's vault uses those). The vault's own
userIgnoreFilters (.obsidian/app.json) are kept. `deck lib scan` indexes vault notes and canvases too, so
`deck lib find` reaches them (deck/handoff/library.py).
"""
import json
import os
import re
import urllib.parse

from deck.remember import repos
from deck.base import store

WIKI = re.compile(r"!?\[\[([^\]|#^]+)(?:[#^][^\]|]*)?(?:\|[^\]]*)?\]\]")
MDLINK = re.compile(r"\[[^\]]*\]\(([^)\s]+?\.md)(?:#[^)]*)?\)")
SKIP = {".git", "node_modules", "graphify-out", "__pycache__", ".venv", "venv", ".trash", ".obsidian"}


def is_vault(folder: str) -> bool:
    return os.path.isdir(os.path.join(folder, ".obsidian")) or os.path.isfile(os.path.join(folder, "VAULT.md"))


def ignored(root: str) -> list:
    """The vault's userIgnoreFilters, as relative path prefixes."""
    try:
        with open(os.path.join(root, ".obsidian", "app.json"), encoding="utf-8") as fh:
            got = json.load(fh).get("userIgnoreFilters") or []
    except (OSError, ValueError, AttributeError):
        return []
    return [str(x).strip("/") + "/" for x in got if str(x).strip("/")]


def find_vaults(roots: dict | None = None, depth: int = 4) -> list:
    """[(name, folder)] of every vault in the repos: a repo that is one, and folders up to `depth` below."""
    out = []
    for name, top in (roots or repos.all_repos()).items():
        for folder, dirs, files in os.walk(top):
            rel = os.path.relpath(folder, top)
            lvl = 0 if rel == "." else rel.count(os.sep) + 1
            if ".obsidian" in dirs or "VAULT.md" in files:
                out.append((name if rel == "." else f"{name}/{rel.replace(os.sep, '/')}", folder))
            dirs[:] = [d for d in dirs if lvl < depth and d not in SKIP and not d.startswith(".")
                       and d not in ("archived", "archive")]
    # a vault inside a vault is its own vault: the outer one's notes stop at it (Obsidian opens one folder)
    return sorted(out)


CODE = re.compile(r"```.*?```|~~~.*?~~~|`[^`\n]*`", re.S)


def links_in(text: str) -> tuple:
    """([wikilink targets], [relative .md paths]) in one note. Code blocks and `code` are not links (Obsidian
    draws none there either)."""
    text = CODE.sub("", text)
    md = [urllib.parse.unquote(m) for m in MDLINK.findall(text) if "://" not in m]
    return [w.strip() for w in WIKI.findall(text) if w.strip()], md


def read_vault(root: str, inner: tuple = ()) -> dict:
    """{notes: {rel: {out: [rel...], broken: [target...]}}, back: {rel: [rel...]}}. Cached in DECK_HOME by each
    file's size and mtime, so a second look opens only notes that changed."""
    skip = ignored(root)
    cache_path = store.path(os.path.join("vault", re.sub(r"[^A-Za-z0-9]+", "_", os.path.abspath(root)).strip("_") + ".json"))
    try:
        with open(cache_path, encoding="utf-8") as fh:
            cache = json.load(fh)
    except (OSError, ValueError):
        cache = {}
    files, fresh = {}, {}
    for folder, dirs, names in os.walk(root):
        rel_dir = os.path.relpath(folder, root).replace(os.sep, "/")
        rel_dir = "" if rel_dir == "." else rel_dir + "/"
        dirs[:] = [d for d in dirs if d not in SKIP and not d.startswith(".") and (rel_dir + d + "/") not in skip
                   and not any((rel_dir + d + "/").startswith(s) for s in skip)
                   and os.path.join(folder, d) not in inner]
        for n in names:
            if n.endswith(".md"):
                files[rel_dir + n] = os.path.join(folder, n)
    for rel, p in files.items():
        try:
            st = os.stat(p)
        except OSError:
            continue
        sig = [st.st_size, st.st_mtime_ns]
        row = cache.get(rel)
        if not (row and row[0] == sig):
            try:
                with open(p, encoding="utf-8", errors="replace") as fh:
                    row = [sig, *links_in(fh.read())]
            except OSError:
                continue
        fresh[rel] = row
    if fresh != cache:
        os.makedirs(os.path.dirname(cache_path), exist_ok=True)
        tmp = f"{cache_path}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(fresh, fh)
        os.replace(tmp, cache_path)
    by_name: dict = {}
    for rel in fresh:
        by_name.setdefault(rel.rsplit("/", 1)[-1][:-3].lower(), []).append(rel)
        by_name.setdefault(rel[:-3].lower(), []).append(rel)
    notes, back = {}, {}
    for rel, (_sig, wiki, md) in fresh.items():
        out, broken = [], []
        for w in wiki:
            key = w.lower().removesuffix(".md")
            hit = by_name.get(key) or by_name.get(key.rsplit("/", 1)[-1])
            if hit:
                out.append(min(hit, key=len))  # Obsidian's rule: the shortest path wins a shared name
            elif not os.path.splitext(key)[1]:  # [[x.png]] and other attachments are not notes
                broken.append(w)
        base = rel.rsplit("/", 1)[0] + "/" if "/" in rel else ""
        for m in md:
            target = os.path.normpath(base + m).replace(os.sep, "/") if not m.startswith("/") else m.lstrip("/")
            (out if target in fresh else broken).append(target if target in fresh else m)
        notes[rel] = {"out": sorted(set(out)), "broken": broken}
        for t in set(out):
            back.setdefault(t, []).append(rel)
    return {"notes": notes, "back": back}


def _all(vault: str = "") -> list:
    found = find_vaults()
    roots = [f for _n, f in found]
    v = vault.lower()
    pick = [(n, f) for n, f in found if not v or n.lower() == v or n.lower().endswith("/" + v)]
    if vault and not pick:
        raise KeyError(f"no vault {vault}; deck vault list")
    return [(n, f, read_vault(f, tuple(r for r in roots if r != f and r.startswith(f + os.sep)))) for n, f in pick]


def note_links(name: str) -> list:
    """Lines: the best matching note in any vault, its links out, its backlinks."""
    want = name.lower().removesuffix(".md")
    best = None
    for vname, _f, v in _all():
        for rel in v["notes"]:
            stem = rel[:-3].lower()
            rank = 0 if stem == want or stem.rsplit("/", 1)[-1] == want else 1 if want in stem else 9
            if rank < 9 and (best is None or (rank, len(rel)) < best[0]):
                best = ((rank, len(rel)), vname, rel, v)
    if not best:
        raise KeyError(f"no note named like {name!r} in any vault (deck vault list)")
    _r, vname, rel, v = best
    n = v["notes"][rel]
    back = sorted(v["back"].get(rel, []))
    lines = [f"{vname}/{rel}", f"  -> {len(n['out'])}: " + ", ".join(n["out"][:20]) + (" ..." if len(n["out"]) > 20 else "")]
    lines.append(f"  <- {len(back)}: " + ", ".join(back[:20]) + (" ..." if len(back) > 20 else ""))
    if n["broken"]:
        lines.append(f"  broken {len(n['broken'])}: " + ", ".join(n["broken"][:10]))
    return lines


# ---------------- Deck's state as a vault ----------------

def _safe(name: str) -> str:
    return re.sub(r'[\\/:*?"<>|#^\[\]]+', " ", str(name)).strip()[:80] or "untitled"


def render(s: dict) -> dict:
    """Deck state -> {relative path: text}: the vault's whole content, built in memory."""
    files = {}
    tname = {t["id"]: f"tasks/{t['id']} {_safe(t['title'])}" for t in s.get("tasks", [])}
    link = lambda path, label=None: f"[[{path}|{label}]]" if label else f"[[{path}]]"
    focus = s.get("focus")
    active = next((t for t in s.get("tasks", []) if t.get("status") == "active"), None)
    home = ["# Deck", "", f"Focus: {link('projects/' + _safe(focus), focus) if focus else '-'}",
            f"Active: {link(tname[active['id']], active['id'] + ' ' + active['title']) if active else '-'}", "",
            "## Projects"]
    for name, p in sorted(s.get("projects", {}).items()):
        mine = [t for t in s.get("tasks", []) if t.get("project") == name]
        home.append(f"- {link('projects/' + _safe(name), name)} ({p.get('status', 'open')}, {len(mine)} tasks)")
        body = [f"# {name}", "", f"Goal: {p.get('goal', '')}"] + ([f"Done when: {p['done_when']}"] if p.get("done_when") else [])
        body += ["", "## Tasks"] + [f"- {link(tname[t['id']], t['id'] + ' ' + t['title'])} ({t['status']})" for t in mine]
        files[f"projects/{_safe(name)}.md"] = "\n".join(body) + "\n"
    for t in s.get("tasks", []):
        body = ["---", f"id: {t['id']}", f"status: {t['status']}", f"project: {t.get('project', '')}"]
        body += ([f"flow: {t['flow']}"] if t.get("flow") else []) + ["---", "", f"# {t['id']} {t['title']}", "",
                                                                     f"Project: {link('projects/' + _safe(t.get('project', '')), t.get('project'))}"]
        if t.get("paths"):
            body.append("Only: " + ", ".join(f"`{x}`" for x in t["paths"]))
        body += ["", "## Steps"] + [f"- [{'x' if st.get('done') else ' '}] {st.get('text', '')}"
                                    + (f" (string `{st['run']}`)" if st.get("run") else "") for st in t.get("steps", [])]
        if t.get("handoff"):
            h = t["handoff"]
            body += ["", "## Handoff", f"{h.get('t', '')} {h.get('who', '')}: {h.get('text', '')}"]
        if t.get("notes"):
            body += ["", "## Notes"] + [f"- {x}" for x in t["notes"]]
        files[tname[t["id"]] + ".md"] = "\n".join(body) + "\n"
    notes = s.get("notes", {})
    for key, n in sorted(notes.items()):
        tags = " ".join("#" + re.sub(r"\W+", "-", x) for x in n.get("tags", []))
        files[f"notes/{_safe(key)}.md"] = f"# {key}\n\n{n.get('text', '')}\n" + (f"\n{tags}\n" if tags else "")
    home += ["", "## Notes"] + [f"- {link('notes/' + _safe(k), k)}" for k in sorted(notes)]
    dec = [d for d in s.get("decisions", []) if not d.get("revoked")]
    files["Decisions.md"] = "# Decisions\n\n" + "".join(
        f"- **{d.get('id', '')}** {d.get('text', '')}" + (f" (why: {d['why']})" if d.get("why") else "") + "\n" for d in dec)
    files["Log.md"] = "# Log\n\n" + "".join(f"- {x.get('t', '')} {x.get('who', '')}: {x.get('text', '')}\n"
                                            for x in reversed(s.get("log", [])[-200:]))
    home += ["", f"{link('Decisions')} ({len(dec)}) · {link('Log')} · {link('Sessions')}"]
    files["Sessions.md"] = "# Sessions\n\n" + "".join(
        f"- `{sid}` {se.get('label', '')} {se.get('status', '')}" + (f" task {link(tname[se['task']], se['task'])}"
                                                                     if se.get("task") in tname else "") + "\n"
        for sid, se in sorted(s.get("sessions", {}).items()))
    files["Deck.md"] = "\n".join(home) + "\n"
    files["deck.canvas"] = _canvas(s, tname)
    return files


def _canvas(s: dict, tname: dict) -> str:
    """One group per project, one card per task (opens the task's note), left to right by status."""
    nodes, x = [], 0
    order = {"active": 0, "todo": 1, "parked": 2, "done": 3}
    for name in sorted(s.get("projects", {})):
        mine = sorted((t for t in s.get("tasks", []) if t.get("project") == name), key=lambda t: order.get(t["status"], 4))
        h = 80 + 90 * max(1, len(mine))
        nodes.append({"id": f"p:{name}", "type": "group", "label": name, "x": x, "y": 0, "width": 340, "height": h})
        for i, t in enumerate(mine):
            nodes.append({"id": t["id"], "type": "file", "file": tname[t["id"]] + ".md", "x": x + 20, "y": 50 + 90 * i,
                          "width": 300, "height": 70, **({"color": "4"} if t["status"] == "done" else
                                                         {"color": "5"} if t["status"] == "active" else {})})
        x += 380
    return json.dumps({"nodes": nodes, "edges": []}, indent=1)


def export(dest: str = "") -> str:
    """Write Deck's state into dest as a vault. Only changed files are written; files an earlier export wrote
    that the state no longer has (a dropped task) are removed. Nothing else in dest is touched."""
    from deck.base import core
    dest = os.path.abspath(os.path.expanduser(dest or store.path("vault")))
    for name, top in repos.all_repos().items():
        if dest == top or dest.startswith(top + os.sep):
            raise ValueError(f"{dest} is inside the {name} repo; Deck keeps its vault out of repos")
    files = render(core.state())
    man_path = os.path.join(dest, ".deck-export.json")
    try:
        with open(man_path, encoding="utf-8") as fh:
            before = set(json.load(fh))
    except (OSError, ValueError):
        before = set()
    wrote = gone = 0
    for rel, text in files.items():
        p = os.path.join(dest, rel)
        try:
            with open(p, encoding="utf-8") as fh:
                if fh.read() == text:
                    continue
        except OSError:
            pass
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(text)
        wrote += 1
    for rel in before - set(files):
        try:
            os.remove(os.path.join(dest, rel))
            gone += 1
        except OSError:
            pass
    os.makedirs(os.path.join(dest, ".obsidian"), exist_ok=True)  # Obsidian opens the folder as a vault
    with open(man_path, "w", encoding="utf-8") as fh:
        json.dump(sorted(files), fh)
    return f"vault at {dest}: {len(files)} files, {wrote} written, {gone} removed (open the folder in Obsidian; Deck.md first)"


def cli(a: list) -> int:
    a = list(a)
    as_json = "--json" in a
    a = [x for x in a if x != "--json"]
    sub, a = (a[0] if a else "list"), a[1:]
    if sub == "list":
        rows = []
        for name, folder, v in _all():
            nlinks = sum(len(n["out"]) for n in v["notes"].values())
            broken = sum(len(n["broken"]) for n in v["notes"].values())
            rows.append({"vault": name, "where": folder, "notes": len(v["notes"]), "links": nlinks, "broken": broken})
        if as_json:
            print(json.dumps(rows))
        else:
            for r in rows:
                print(f"{r['vault']:34} {r['notes']:6} notes {r['links']:6} links {r['broken']:5} broken")
            print(f"{len(rows)} vaults" if rows else "no vault in the repos (a folder with .obsidian/ or VAULT.md)")
    elif sub == "links" and a:
        print("\n".join(note_links(" ".join(a))))
    elif sub == "broken":
        for name, _f, v in _all(a[0] if a else ""):
            for rel, n in sorted(v["notes"].items()):
                for b in n["broken"]:
                    print(f"{name}/{rel} -> {b}")
    elif sub == "export":
        print(export(a[0] if a else ""))
    else:
        print("deck vault list | links NOTE | broken [VAULT] | export [DIR]   (--json)")
        return 2
    return 0
