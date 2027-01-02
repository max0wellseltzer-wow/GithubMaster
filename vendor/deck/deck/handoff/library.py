"""The library: everything Claude can reach for, found by a few words and loaded a page at a time (pseudo-RAM).

    deck lib scan FOLDER            index what Claude can use there; entries under FOLDER that are gone are dropped
    deck lib add KIND NAME WHERE WHAT    anything else: a path or a URL
    deck lib find WORDS [--kind K]  one line per entry, strongest first (8 at most)
    deck lib get NAME [PAGE]        one page (DECK_LIB_PAGE characters, 4000) of the entry's file
    deck lib kinds

Kept in DECK_HOME/library.json, apart from state.json: it is big, it is this machine's paths, and the shared state
synced to GitHub stays small. A cloud session asks the desktop's library over the live link (deck/sessions/live.py).

The rule this module keeps for every session (it is also used for notes): show only what matches. A match needs
strength 2: one rare topic word, or two common ones; generic verbs are never words here. An unrelated line costs
tokens and muddies a session; it is worse than showing nothing.
"""
import hashlib
import json
import os
import re
import threading

from deck.base import store

KINDS = {
    "implement": "Claude implements: skills, plugins, MCPs, connectors, hooks, settings, CLAUDE.md, plans, docs, "
                 "saved prompts, harnesses, installs",
    "code": "code Claude uses for anything", "command": "commands", "chain": "command chains",
    "system": "systems", "protocol": "protocols", "algorithm": "algorithms",
    "docmap": "doc maps: where the docs on a topic are", "workflow": "workflows", "technique": "techniques",
    "tool": "tools of every kind", "procedure": "computer-science procedures", "idea": "ideas",
    "bot": "bots, bot swarms, bot systems, bot instructions",
}
ALIAS = {"skill": "implement", "plugin": "implement", "mcp": "implement", "connector": "implement",
         "hook": "implement", "setting": "implement", "settings": "implement", "claude-md": "implement",
         "plan": "implement", "doc": "implement", "prompt": "implement", "harness": "implement", "mod": "implement",
         "install": "implement", "command-chain": "chain", "string": "chain", "map": "docmap", "doc-map": "docmap",
         "agent": "bot", "swarm": "bot", "miracle": "procedure", "cs": "procedure", "script": "code"}
STOP = set("the and for with that this from into are was were not but you your have has its our they them then "
           "than what when where which who how all any can will just also more most some such only own same "
           "fix add make write update change run use get set new now later need want please should could would "
           "into onto over about after before there here one two lot lots thing things work use used using".split())
PRUNE = {".git", "node_modules", "archived", "archive", ".trash", "graphify-out", "__pycache__", ".venv", "venv",
         "dist", "build", "out", "fleet-out", ".cache", "evals", "fixtures", "testdata", "site-packages", "vendor"}
_WORDS: dict = {}
with open(__file__, "rb") as _f:
    _VERSION = hashlib.sha1(_f.read()).hexdigest()[:12]  # the index is only as good as the code that named it


def jaccard(a: set, b: set) -> float:
    """Shared words over all words of two word sets: 1.0 the same, 0.0 nothing shared (or one empty)."""
    return len(a & b) / len(a | b) if a and b else 0.0


def words(text: str) -> set:
    got = _WORDS.get(text)
    if got is None:
        got = {w for w in re.findall(r"[a-z0-9]{3,}", text.lower()) if w not in STOP}
        if len(_WORDS) > 50000:
            _WORDS.clear()
        _WORDS[text] = got
    return got


ID_LIKE = re.compile(r"[0-9]+|(?=[a-f]*[0-9])[0-9a-f]{7,}")  # 2026, 8765, 6282ac04: dates, ports, commit ids


def strength(want: set, have: set, df: dict, n: int, common=frozenset()) -> int:
    """Each shared word counts 2 when rare among the texts (in at most a quarter of them), else 1. A number or a
    hex id counts 1 at most: a date or hash shared by chance must not match a note on its own. A word in `common`
    (one that many prompts use, like the project's own name) counts 0: it says nothing about which note helps."""
    return sum(0 if w in common else 2 if df.get(w, 0) <= max(1, n // 4) and not ID_LIKE.fullmatch(w) else 1
               for w in want & have)


def matching(texts: list, query: str, common=frozenset()) -> list:
    """(score, index) of the texts that match query (score >= 2), strongest first."""
    want = words(query)
    if not want:
        return []
    have = [words(t) for t in texts]
    df: dict = {}
    for ws in have:
        for w in ws & want:
            df[w] = df.get(w, 0) + 1
    hits = [(strength(want, ws, df, len(texts), common), i) for i, ws in enumerate(have)]
    return sorted([(sc, i) for sc, i in hits if sc >= 2], key=lambda x: -x[0])


def kind_of(word: str) -> tuple:
    """(kind, sub): `skills` is kind implement, sub skill; unknown -> ("", word)."""
    w = word.lower()
    w = w[:-1] if w not in KINDS and w not in ALIAS and w.endswith("s") else w
    if w in KINDS:
        return w, ""
    return (ALIAS[w], w) if w in ALIAS else ("", w)


def load() -> dict:
    try:
        with open(store.path("library.json"), encoding="utf-8") as f:
            got = json.load(f)
        return got if isinstance(got, dict) else {}
    except (OSError, ValueError):
        return {}


def save(lib: dict) -> None:
    p = store.path("library.json")
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(lib, f)
    os.replace(tmp, p)


def add(entries: list, root: str = "") -> str:
    """Add or refresh entries (keyed by where). With root, entries under root that are not in this batch go."""
    with store.lock("library.lock"):
        lib, fresh, new = load(), set(), 0
        for e in entries:
            if e.get("kind") in KINDS and e.get("name") and e.get("where"):
                new += e["where"] not in lib
                lib[e["where"]] = {k: e.get(k, "") for k in ("kind", "sub", "name", "where", "what")}
                fresh.add(e["where"])
        gone = [w for w in lib if root and w.startswith(root.rstrip("/\\") + os.sep) and w not in fresh]
        for w in gone:
            del lib[w]
        save(lib)
    return f"library: {new} new, {len(fresh) - new} refreshed, {len(gone)} gone, {len(lib)} in all"


def find(query: str, kind: str = "", top: int = 8, lib: dict | None = None) -> list:
    """Entries ranked: a query word in the name counts 3; the description must match (strength 2) otherwise.
    Copies with one description show once."""
    lib = load() if lib is None else lib
    want = words(query)
    entries = [e for e in lib.values() if not kind or e.get("kind") == kind]
    body = {i: sc for sc, i in matching([f"{e.get('what', '')} {e.get('sub', '')}" for e in entries], query)}
    ranked = []
    for i, e in enumerate(entries):
        name_hit = len(want & words(re.sub(r"[-_./]", " ", e["name"])))
        if name_hit or i in body:
            ranked.append((-(3 * name_hit + body.get(i, 0)), e["name"], e))
    shown, said = [], set()
    for _, _, e in sorted(ranked, key=lambda x: (x[0], x[1])):
        what = " ".join(e.get("what", "").split())[:80].lower()
        if what and what in said:
            continue
        said.add(what)
        shown.append(e)
        if len(shown) >= top:
            break
    return shown


def line(e: dict) -> str:
    sub = f"/{e['sub']}" if e.get("sub") else ""
    return f"{e['kind']}{sub} {e['name']}: {e.get('what', '')[:110]}  ({e['where']})"


def entry(name: str, lib: dict | None = None) -> dict | None:
    lib = load() if lib is None else lib
    exact = [e for e in lib.values() if name in (e["name"], e["where"])]
    hits = exact or find(name, top=1, lib=lib)
    return hits[0] if hits else None


def page(e: dict, n: int = 1) -> str:
    size = int(os.environ.get("DECK_LIB_PAGE") or 4000)
    if "::" in e["where"] and not os.path.isfile(e["where"]):  # one of several entries in a file (a marketplace)
        e = dict(e, where=e["where"].rsplit("::", 1)[0])
    if not os.path.isfile(e["where"]):
        return line(e) + "\n(not a file on this machine: open it where it lives)"
    pages = max(1, -(-os.path.getsize(e["where"]) // size))
    n = min(max(1, n), pages)
    with open(e["where"], "rb") as f:
        f.seek((n - 1) * size)
        text = f.read(size).decode("utf-8", errors="replace")
    more = f" (next: deck lib get {e['name']} {n + 1})" if n < pages else ""
    return f"{line(e)}  page {n}/{pages}{more}\n" + text


# ---------------- scan ----------------

def _prose(text: str) -> str:
    for ln in text.splitlines():
        ln = ln.strip()
        if ln and not ln.startswith(("#", "-", "|", "```", "---", "<", "!", "[", ">")):
            return ln[:160]
    return ""


def _front(text: str, key: str) -> str:
    if not text.startswith("---"):
        return ""
    for ln in text.split("---", 2)[1].splitlines():
        if ln.lower().startswith(key + ":"):
            return ln.split(":", 1)[1].strip().strip("'\"")[:160]
    return ""


def _doc(text: str) -> str:
    m = re.match(r'\s*(?:#![^\n]*\n)?\s*(?:"""|\'\'\')\s*([^\n]*)', text)
    return m.group(1).strip()[:160] if m else ""


def classify(rel: str, text: str, vault: str = "") -> dict | list | None:
    """One file -> one entry (a list for a marketplace's plugins), or None. Only what Claude can reach for.
    vault: the file's path inside an Obsidian vault, when it is in one; a note there is an entry too."""
    parts = rel.split("/")
    name = parts[-1]
    stem = name.rsplit(".", 1)[0]
    if name == "SKILL.md":
        return {"kind": "implement", "sub": "skill", "name": parts[-2] if len(parts) > 1 else stem,
                "what": _front(text, "description") or _prose(text)}
    if name in ("CLAUDE.md", "AGENTS.md"):
        return {"kind": "implement", "sub": "claude-md", "name": "/".join(parts[:-1]) or "(root)", "what": _prose(text)}
    if ".claude" in parts:
        i = parts.index(".claude")
        sub = parts[i + 1] if i + 1 < len(parts) - 1 else ""
        if sub == "agents" and name.endswith(".md"):
            return {"kind": "bot", "sub": "agent", "name": stem, "what": _front(text, "description") or _prose(text)}
        if sub == "commands" and name.endswith(".md"):
            return {"kind": "command", "sub": "slash", "name": "/" + stem,
                    "what": _front(text, "description") or _prose(text)}
        if sub == "hooks" and name.endswith(".py"):
            return {"kind": "implement", "sub": "hook", "name": stem, "what": _doc(text)}
        if name.startswith("settings") and name.endswith(".json"):
            return {"kind": "implement", "sub": "settings", "name": rel, "what": "Claude Code settings: permissions, hooks, env"}
    if name.endswith(".js") and ".fixture" not in name and (
            (".claude" in parts and parts[parts.index(".claude") + 1:-1] == ["workflows"])
            or (len(parts) > 1 and parts[-2] == "workflows" and "export const meta" in text)):
        # a Claude Code dynamic workflow (ultracode): saved to .claude/workflows/ or shipped in a plugin's workflows/,
        # it runs as /<meta.name> (code.claude.com/docs/en/workflows)
        nm = re.search(r"\bname:\s*['\"`]([^'\"`]+)", text)
        m = re.search(r"description:\s*['\"`]([^'\"`]+)", text) or re.search(r"^\s*//\s*(.+)$", text, re.M)
        run = nm.group(1) if nm else stem
        return {"kind": "workflow", "sub": "claude-workflow", "name": run,
                "what": ((m.group(1) if m else "")[:140] + f" (run: /{run})").strip()}
    if name == ".mcp.json":
        try:
            servers = ", ".join(sorted((json.loads(text).get("mcpServers") or {}).keys()))
        except ValueError:
            servers = ""
        return {"kind": "implement", "sub": "mcp", "name": rel, "what": "MCP servers: " + servers}
    if name == "plugin.json" and ".claude-plugin" in parts:
        try:
            got = json.loads(text)
        except ValueError:
            got = {}
        got = got if isinstance(got, dict) else {}
        mod = "types" in got or "mods" in parts  # a mod: Claude's own interface (types/index.d.ts), not a plugin
        return {"kind": "implement", "sub": "mod" if mod else "plugin", "name": str(got.get("name") or parts[-3]),
                "what": str(got.get("description") or "")[:160]}
    if name == "marketplace.json" and ".claude-plugin" in parts:
        try:
            got = json.loads(text)
        except ValueError:
            return None
        mkt = str(got.get("name") or "") if isinstance(got, dict) else ""
        plugins = got.get("plugins") if isinstance(got, dict) else None
        return [{"kind": "implement", "sub": "plugin", "name": str(p["name"]), "key": str(p["name"]),
                 "what": (str(p.get("description") or "")[:120] + f" (/plugin install {p['name']}@{mkt})")}
                for p in (plugins if isinstance(plugins, list) else []) if isinstance(p, dict) and p.get("name")]
    if name.endswith(".canvas"):
        try:
            nodes = json.loads(text).get("nodes") or []
        except (ValueError, AttributeError):
            return None
        labels = [str(x.get("label") or x.get("file") or (x.get("text") or "").strip().split("\n")[0]).strip("*# ")
                  for x in nodes if isinstance(x, dict)]
        return {"kind": "docmap", "sub": "canvas", "name": "/".join(parts)[:-7],
                "what": f"Obsidian canvas, {len(nodes)} cards: " + ", ".join(x for x in labels if x)[:130]}
    if name.endswith(".toml") and "strings" in parts:
        m = re.search(r'^about\s*=\s*"([^"]*)"', text, re.M)
        return {"kind": "chain", "sub": "string", "name": stem, "what": m.group(1) if m else ""}
    if name.endswith(".toml") and "flows" in parts:
        m = re.search(r'^about\s*=\s*"([^"]*)"', text, re.M)
        return {"kind": "workflow", "sub": "flow", "name": stem, "what": m.group(1) if m else ""}
    if "saved_prompts" in parts and name.endswith(".md"):
        return {"kind": "implement", "sub": "saved-prompt", "name": stem, "what": _prose(text)}
    if "recipes" in parts and name.endswith(".md") and name != "README.md":
        return {"kind": "technique", "sub": "recipe", "name": stem, "what": _prose(text)}
    if name == "install.py" and "loadout" in parts:
        return {"kind": "tool", "sub": "piece", "name": parts[-2], "what": _doc(text)}
    if name == "README.md":
        return {"kind": "docmap", "name": "/".join(parts[:-1]) or "(root)", "what": _prose(text)}
    if vault and name.endswith(".md"):
        title = next((ln[2:].strip() for ln in text.splitlines() if ln.startswith("# ")), "")
        what = _front(text, "description") or " ".join(x for x in (title, _prose(text)) if x)
        return {"kind": "docmap", "sub": "note", "name": vault[:-3], "what": what[:160]}
    return None


def scan(root: str, limit: int = 40000) -> list:
    """Every entry under root. Keyed by each file's size and mtime (DECK_HOME/library_index.json, skill-maestro's
    index.py): a file unchanged since the last scan is not opened again, so a rescan costs one walk of the folders."""
    root = os.path.abspath(os.path.expanduser(root))
    ipath = store.path("library_index.json")
    try:
        with open(ipath, encoding="utf-8") as fh:
            old = json.load(fh)
        old = old if isinstance(old, dict) and old.get("_v") == _VERSION else {}  # new classify code: read again
    except (OSError, ValueError):
        old = {}
    idx = {k: v for k, v in old.items() if not k.startswith(root + os.sep)}  # other roots keep their rows
    idx["_v"] = _VERSION
    found, seen, opened = [], 0, 0
    keep_dots = (".claude", ".claude-plugin")
    vaults: list = []  # (folder, its ignore filters): Obsidian vaults met on the way down, innermost last
    from deck.remember import vault as vault_mod
    for folder, dirs, files in os.walk(root):
        if ".obsidian" in dirs or "VAULT.md" in files:
            vaults.append((folder, vault_mod.ignored(folder)))
        dirs[:] = [d for d in dirs if d not in PRUNE and not (d.startswith(".") and d not in keep_dots)]
        in_vault = ""
        for vf, skip in reversed(vaults):
            if folder == vf or folder.startswith(vf + os.sep):
                rel_dir = os.path.relpath(folder, vf).replace("\\", "/")
                rel_dir = "" if rel_dir == "." else rel_dir + "/"
                if not any(rel_dir.startswith(x) for x in skip):
                    in_vault = os.path.basename(vf) + "/" + rel_dir
                break
        for f in files:
            seen += 1
            if seen > limit:
                break
            if not f.endswith((".md", ".py", ".js", ".json", ".toml", ".canvas")):
                continue
            p = os.path.join(folder, f)
            try:
                st = os.stat(p)
            except OSError:
                continue
            if st.st_size > 400_000:
                continue
            sig = [st.st_size, st.st_mtime_ns]
            row = old.get(p)
            if isinstance(row, list) and len(row) == 4 and row[0] == sig and row[1] == root and row[3] == in_vault:
                e = row[2]  # named from this root, in the same vault
            else:
                try:
                    with open(p, encoding="utf-8", errors="replace") as fh:
                        text = fh.read()
                except OSError:
                    continue
                opened += 1
                got = classify(os.path.relpath(p, root).replace("\\", "/"), text, in_vault + f if in_vault else "")
                got = got if isinstance(got, list) else [got] if got else []
                e = [dict(x, where=p + "::" + x.pop("key")) if x.get("key") else dict(x, where=p)
                     for x in got if x.get("name")]
            idx[p] = [sig, root, e, in_vault]
            found.extend(e or [])
        if seen > limit:
            break
    if idx != old:
        try:
            tmp = f"{ipath}.{os.getpid()}.{threading.get_ident()}.tmp"  # two scans at once never share a file
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(idx, fh)
            os.replace(tmp, ipath)
        except OSError:
            pass
    scan.opened = opened
    return found


scan.opened = 0
