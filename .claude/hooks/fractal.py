"""The fractal recall: one small card at every scale of a repo, so a question costs a few cards, not files.

    python fractal.py build  [repo]            graphify-out/graph.json -> graphify-out/fractal-cards.db
    python fractal.py root   [repo]            the repo's card (what a session is shown at start)
    python fractal.py open   <id> [repo]       one card: a folder, a group, a file or a symbol
    python fractal.py find   "<words>" [repo] [--budget BYTES]   the best cards at every scale at once
    python fractal.py rank   "<prompt>" [repo] [--budget TOKENS]   a start map: Aider's repo map (rank_map)
    python fractal.py exam   <file> [repo] [--part dev|held] [--by find|rank]   where-is questions: how many it answers
    python fractal.py hook                     SessionStart hook: prints the root card, rebuilds when stale
    python fractal.py --selftest

Every card has the same shape and the same hard size (CAP bytes), whatever it stands for:

    @ <id>  <kind>  <files> files <symbols> syms
    = <gist: what is in here, from names and graphify's communities; no model wrote it>
    ^ <parent id>
    > <child id> <TAB> <weight> <TAB> <child gist>        at most FAN children
    ~ <other card> <TAB> <relation>x<count>               at most TIES ties, from graphify's edges

A folder with more than FAN children gets groups between it and them (named first..last), so a card never
grows and the depth grows with the logarithm of the repo. Descending costs one card per step. Nothing is
summarised by a model: the cards are rebuilt from graph.json alone, in seconds, whenever it is newer.
A find, open or root on a checkout that has graph.json but no usable cards, or cards older than graph.json, rebuilds
them first, once: the answer never comes from an older graph, and a broken build says why (exit 2) instead of guessing.
Standard library only.
"""

import json
import os
import math
import re
import sqlite3
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

CAP, FAN, TIES = 1200, 12, 5          # bytes per card, children per card, ties per card
# The cards live beside the graph they are built from: a repo that allows graphify-out/ at its root needs nothing
# new. A fractal-out/ folder failed Autotrade.3's filing check, and every session there spent turns on it (2026-11-23).
OUT, GRAPH = "graphify-out/fractal-cards.db", "graphify-out/graph.json"
WORD = re.compile(r"[A-Za-z][a-z]+|[A-Z]+(?![a-z])|\d{2,}")
DULL = {"the", "and", "for", "with", "from", "this", "that", "self", "none", "true", "false", "init", "main", "test",
        "py", "md", "txt", "json", "get", "set", "run", "def", "class", "import", "return", "str", "int", "path", "file"}


def words(text: str) -> list[str]:
    return [w.lower() for w in WORD.findall(text or "") if len(w) > 2 and w.lower() not in DULL]


def short(n: int) -> str:
    return f"{n / 1000:.1f}k" if n >= 1000 else str(n)


def clip(text: str, size: int) -> str:
    text = " ".join(str(text).split())
    return text if len(text.encode()) <= size else text.encode()[:size - 1].decode("utf-8", "ignore") + "…"


def gist_of(counter: Counter, n: int = 6) -> str:
    return ", ".join(name for name, _ in counter.most_common(n))


def build(repo: Path) -> dict:
    """Read graph.json once, write every card and the word index. Returns the counts."""
    started, repo = time.time(), Path(repo).resolve()
    source = repo / GRAPH
    if not source.is_file():                     # a fresh clone: graphify-out/ is not committed
        raise SystemExit(f"fractal: no {GRAPH} here, and the cards are built from it. "
                         "Run first: graphify update . --force   then: python fractal.py build")
    stamp = str(source.stat().st_mtime_ns)       # taken before the read: an edit during the build leaves the index stale, not wrong
    graph = json.loads(source.read_text(encoding="utf-8"))
    listed = graph.get("nodes") if isinstance(graph, dict) else None
    if not isinstance(listed, list):             # `{}` or `[]` once built an empty index and answered "nothing" with exit 0
        raise SystemExit(f"fractal: {GRAPH} has no node list, so it is not a graphify graph. "
                         "Run first: graphify update . --force")
    nodes = [n for n in listed if n.get("source_file")]
    if not nodes:
        raise SystemExit(f"fractal: {GRAPH} has {len(listed)} nodes and none with a source_file: nothing to index")
    file_of = {n["id"]: n["source_file"].replace("\\", "/") for n in nodes}
    degree, between = Counter(), defaultdict(Counter)       # between[file][(other file, relation)]
    near = defaultdict(Counter)                             # near[symbol id][(relation, other label)]
    label = {n["id"]: n.get("label") or n["id"] for n in nodes}
    refs = Counter()                                        # (referencing file, defining file, identifier): rank's edges
    for link in graph.get("links", graph.get("edges", [])):
        a, b, rel = link.get("source"), link.get("target"), link.get("relation", "ties")
        degree[a] += 1
        degree[b] += 1
        fa, fb = file_of.get(a), file_of.get(b)
        if fa and fb and fa != fb:
            between[fa][(fb, rel)] += 1
            between[fb][(fa, rel)] += 1
            if rel in REF_RELATIONS:
                refs[(fa, fb, " ".join(str(label.get(b, b)).split())[:80])] += 1
        if rel != "contains" and a in label and b in label:
            near[a][(rel, label[b])] += 1
            near[b][(rel + "<", label[a])] += 1

    files = defaultdict(list)
    for n in nodes:
        files[file_of[n["id"]]].append(n)

    cards, terms = {}, []                                   # id -> [kind, parent, text]; (word, id)
    said_by_max = says(repo)
    kids, stats, topics = defaultdict(set), {}, {}          # per folder: children, (files, syms), Counter of topics

    for path, members in files.items():
        base = path.rsplit("/", 1)[-1]
        page = next((n for n in members if n.get("label") == base or n.get("node_kind") == "page"), None)
        syms = sorted((n for n in members if n is not page), key=lambda n: (-degree[n["id"]], n.get("label", "")))
        topic = Counter(n["community_name"] for n in members if named(n.get("community_name")))
        front = (page or {}).get("frontmatter") or {}
        said = front.get("description") or front.get("when") or front.get("name") or ""
        doc = next((n.get("label", "") for n in members if n.get("label", "").count(" ") > 3
                    and n.get("source_location") in ("L1", "L2", "L3")), "")       # a module's docstring, when graphify kept it
        gist = clip(said or doc, 110)
        gist = clip((gist + "; " if gist else "") + gist_of(Counter(n.get("label", "") for n in syms[:6]
                                                                   if n.get("label", "").count(" ") < 4), 6), 180) or base
        if topic:
            gist = clip(gist + " [" + gist_of(topic, 2) + "]", 200)
        gist = told(said_by_max, path, gist)
        stats[path], topics[path] = (1, len(syms)), topic
        lines = [f"@ {path}  file  {len(syms)} syms", f"= {gist}", f"^ {parent_of(path)}"]
        for n in syms[:FAN]:
            sid = sym_id(path, n)
            lines.append(f"> {sid}\t{degree[n['id']]}\t{clip(n.get('community_name') or '', 40) if named(n.get('community_name')) else ''}")
        if len(syms) > FAN:
            lines.append(f"> +{len(syms) - FAN} more symbols: find \"<name>\"")
        lines += [f"~ {other}\t{rel}x{count}" for (other, rel), count in between[path].most_common(TIES)]
        cards[path] = ["file", parent_of(path), cut(lines)]
        terms += [(w, path) for w in set(words(path) + words(gist) + [w for n in syms for w in words(n.get("label", ""))])]
        for n in syms:
            sid = sym_id(path, n)
            what = "class" if n.get("_callable_class") else "callable" if n.get("_callable") else n.get("file_type", "node")
            line = (n.get("source_location") or "L1").lstrip("L")
            body = [f"@ {sid}  symbol  {what}", f"= {clip(n.get('community_name') or n.get('label', ''), 120)}", f"^ {path}",
                    f"src {path}:{line}  (Read with offset={line}, limit=60)" if n.get("file_type") != "document" else
                    f"src {path}:{line}  (graphify section \"{clip(n.get('label', ''), 60)}\" --max-chars 3000, or Read offset={line} limit=60)"]
            body += [f"~ {clip(other, 60)}\t{rel}x{count}" for (rel, other), count in near[n["id"]].most_common(8)]
            cards[sid] = ["symbol", path, cut(body)]
            terms += [(w, sid) for w in {*words(n.get("label", "")), str(n.get("label", "")).lower()[:80]}]
        folder = parent_of(path)
        kids[folder].add(path)
        while folder != ".":
            kids[parent_of(folder)].add(folder)
            folder = parent_of(folder)

    # The third side of the triangle: files graphify does not read (presets, config lists, data, templates) get a
    # card from the layout alone, so a find reaches config/renames.txt as it reaches a module (2026-12-13: 1,798 of
    # GithubMaster's 9,418 live files had no card, every preset's `for` line among them).
    for path, gist in layout_files(repo, set(files)):
        cards[path] = ["file", parent_of(path), cut([f"@ {path}  file  0 syms", f"= {told(said_by_max, path, gist)}",
                                                     f"^ {parent_of(path)}", f"src {path}:1  (Read with offset=1, limit=60)"])]
        terms += [(w, path) for w in set(words(path) + words(gist))]
        stats[path], topics[path] = (1, 0), Counter()
        folder = parent_of(path)
        kids[folder].add(path)
        while folder != ".":
            kids[parent_of(folder)].add(folder)
            folder = parent_of(folder)

    def roll(folder: str) -> tuple:
        """A folder's card, after its children's: counts and topics are sums of what is under it (ties: ties_of)."""
        count, syms, topic = 0, 0, Counter()
        for child in sorted(kids[folder]):           # sorted: set order varies with PYTHONHASHSEED and changed tie-breaks in gists
            if child.endswith("/"):
                roll(child)
            c, s = stats[child]
            count, syms = count + c, syms + s
            topic.update(topics[child])
        stats[folder], topics[folder] = (count, syms), topic
        return count, syms

    def ties_of(folder: str) -> list[str]:
        inside = folder if folder != "." else ""
        tie = Counter()
        for path in files:
            if path.startswith(inside):
                for (other, rel), count in between[path].items():
                    if not other.startswith(inside):
                        tie[(sibling(other, folder), rel)] += count
        return [f"~ {other}\t{rel}x{count}" for (other, rel), count in tie.most_common(TIES)]

    def emit(cid: str, parent: str, children: list[str], shown: str) -> None:
        """Write one folder or group card; more than FAN children become groups first (the same shape again)."""
        if len(children) > FAN:
            # A child that holds a FAN-th of the files or more keeps its own line: it is where most finds go, and
            # hiding it in a range named first..last ("#install..memory" held loadout/) cost every descent a step.
            whole = sum(stats[c][0] for c in children) or 1
            heavy = set(sorted((c for c in children if stats[c][0] * FAN >= whole), key=lambda c: -stats[c][0])[:FAN // 2])
            rest, slots = [c for c in children if c not in heavy], FAN - len(heavy)
            size = -(-len(rest) // slots) if rest else 1
            while size > slots and -(-len(rest) // size) > slots:
                size *= FAN
            size = max(size, -(-len(rest) // slots) if rest else 1)
            groups = []
            parts = [[c] for c in children if c in heavy] + [rest[i:i + size] for i in range(0, len(rest), size)]
            for part in sorted(parts, key=lambda p: children.index(p[0])):
                if len(part) == 1:
                    groups.append(part[0])
                    continue
                gid = f"{cid.rstrip('/') if cid != '.' else ''}/#{name_of(part[0])}..{name_of(part[-1])}".lstrip("/")
                stats[gid] = (sum(stats[c][0] for c in part), sum(stats[c][1] for c in part))
                topics[gid] = sum((topics[c] for c in part), Counter())
                for child in part:                          # the child now hangs under its group
                    cards[child][1] = gid
                    head = cards[child][2].split("\n")
                    head[2] = f"^ {gid}"
                    cards[child][2] = cut(head)
                emit(gid, cid, part, "group")
                groups.append(gid)
            children = groups
        count, syms = stats[cid]
        big = sorted(children, key=lambda c: -stats[c][0] * 1000 - stats[c][1])[:5]
        gist = clip(", ".join(name_of(c) for c in big) + (" [" + gist_of(topics[cid], 3) + "]" if topics[cid] else ""), 220)
        gist = told(said_by_max, cid, gist)
        lines = [f"@ {cid}  {shown}  {short(count)} files {short(syms)} syms", f"= {gist}", f"^ {parent}"]
        room = max(30, (CAP - 420) // max(1, len(children)) - 28)
        for child in children:
            weight = stats[child][0] if child.endswith("/") or "#" in child else stats[child][1]
            lines.append(f"> {child}\t{short(weight)}\t{clip(first_line_gist(cards, topics, child), room)}")
        if shown != "group":
            lines += ties_of(cid)
        cards[cid] = [shown, parent, cut(lines)]
        terms.extend((w, cid) for w in set(words(cid) + words(gist)))

    roll(".")
    for folder in sorted(kids, key=lambda f: -f.count("/")):          # deepest first, so a child's gist exists
        order = sorted(kids[folder], key=lambda c: (not c.endswith("/"), c.lower()))
        emit(folder, parent_of(folder) if folder != "." else "", order, "repo" if folder == "." else "dir")

    out = repo / OUT
    out.parent.mkdir(parents=True, exist_ok=True)
    fresh = out.with_name(f"{out.name}.{os.getpid()}-{time.time_ns()}.new")   # one file per build: two builds never unlink each other's
    db = sqlite3.connect(fresh)
    db.executescript("create table cards(n integer primary key, id text unique, kind text, parent text, text text);"
                     "create table terms(term text, n integer, primary key(term, n)) without rowid;"
                     "create table meta(k text primary key, v text);"
                     "create table refs(src text, dst text, ident text, n integer);")
    number = {cid: i for i, cid in enumerate(cards)}
    db.executemany("insert into cards values(?,?,?,?,?)", [(number[cid], cid, *row) for cid, row in cards.items()])
    db.executemany("insert or ignore into terms values(?,?)", [(w, number[cid]) for w, cid in terms])
    info = {"graph_mtime": stamp, "commit": graph.get("built_at_commit", ""), "cards": str(len(cards)),
            "files": str(len(files)), "built": time.strftime("%Y-%m-%d %H:%M"), "seconds": f"{time.time() - started:.1f}"}
    db.executemany("insert into refs values(?,?,?,?)", [(*key, n) for key, n in refs.items()])
    db.executemany("insert into meta values(?,?)", info.items())
    db.commit()
    db.close()
    for attempt in range(20):                                # a reader never sees a half-written index;
        try:                                                 # on Windows the swap waits for a reader to close
            os.replace(fresh, out)
            break
        except PermissionError:
            time.sleep(0.25)
    else:
        raise SystemExit(f"fractal: {out} is held open by another program; the new cards are in {fresh.name}")
    return info


LAYOUT_SKIP = ("archived/", "archive/", "90-archive/", "graphify-out/")
REF_RELATIONS = {"calls", "references", "imports", "imports_from", "indirect_call", "inherits", "uses"}   # a def-ref edge


def layout_files(repo: Path, known: set) -> list[tuple[str, str]]:
    """Tracked text files the graph has no node for, each with a gist from its own first words: a JSON file's
    name/for/description, else its first line that is not blank or a bare comment mark. Read only the first 4 KB."""
    alone = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}   # a git hook's GIT_DIR names another repo
    listed = subprocess.run(["git", "-C", str(repo), "ls-files", "-z"], capture_output=True, text=True,
                            encoding="utf-8", errors="replace", env=alone)
    out = []
    for path in sorted(p for p in listed.stdout.split("\0") if p and p not in known):
        if any(f"/{skip}" in "/" + path for skip in LAYOUT_SKIP):
            continue
        try:
            with open(repo / path, "rb") as f:
                head = f.read(4096)
        except OSError:
            continue
        if b"\0" in head:
            continue                                            # binary
        text = head.decode("utf-8", "replace")
        gist = ""
        if path.endswith(".json"):
            gist = " ".join(str(v) for k, v in re.findall(r'"(name|for|description)"\s*:\s*"([^"]{1,300})"', text)[:2]
                            for v in [v])
        if not gist:
            gist = next((line.strip(" #/;-*>\t") for line in text.splitlines() if line.strip(" #/;-*>\t{}[]")), "")
        out.append((path, clip(gist, 180) or path.rsplit("/", 1)[-1]))
    return out


def sym_id(path: str, n: dict) -> str:
    name = " ".join(str(n.get("label") or n["id"]).split())[:80]
    return f"{path}#{name}@{n.get('source_location', '')}"


SAYS, VAULT = ".claude/fractal-says.json", "fractal-vault"


def says(repo: Path) -> dict:
    """What Max wrote about a card: `say:` in a vault note's frontmatter wins, then the kept file. The one
    place a person's words enter the cards; everything else is rebuilt from the graph."""
    repo, kept = Path(repo), {}
    file = repo / SAYS
    if file.is_file():
        try:
            kept = {str(k): str(v) for k, v in json.loads(file.read_text(encoding="utf-8")).items()}
        except ValueError:
            kept = {}
    for note in sorted((repo / VAULT).glob("*.md")) if (repo / VAULT).is_dir() else []:
        head = note.read_text(encoding="utf-8", errors="replace").split("\n---", 1)[0]
        card_id = re.search(r"^card: (.+)$", head, re.M)
        say = re.search(r"^say: (.*)$", head, re.M)
        if card_id and say is not None:
            text = say.group(1).strip().strip('"')
            kept[card_id.group(1).strip().strip('"')] = text
    return {k: v for k, v in kept.items() if v}


def told(said: dict, cid: str, gist: str) -> str:
    return clip(said[cid] + " · " + gist, 240) if cid in said else gist


def named(topic) -> bool:
    """A community name worth showing: graphify names an unlabelled one after its hub, often `sys` or a file."""
    return bool(topic) and " " in topic and "/" not in topic and not topic.startswith("Community ")


def parent_of(path: str) -> str:
    head = path.rstrip("/").rsplit("/", 1)
    return head[0] + "/" if len(head) == 2 else "."


def name_of(cid: str) -> str:
    return cid.rstrip("/").rsplit("/", 1)[-1].lstrip("#")


def sibling(other: str, folder: str) -> str:
    """The card beside `folder` that holds `other`: the tie points one step out, not at a far leaf."""
    up = parent_of(folder) if folder != "." else "."
    inside = "" if up == "." else up
    rest = other[len(inside):] if other.startswith(inside) else other
    head = rest.split("/", 1)
    return inside + head[0] + ("/" if len(head) == 2 else "")


def first_line_gist(cards: dict, topics: dict, cid: str) -> str:
    if cid in cards:
        return cards[cid][2].split("\n", 2)[1][2:]
    return gist_of(topics.get(cid, Counter()), 3)


def cut(lines: list[str]) -> str:
    """Hold the card to CAP bytes: ties go first, then the last children, never the three head lines."""
    lines = [line if len(line.encode()) <= 380 else line.encode()[:377].decode("utf-8", "ignore") + "…" for line in lines]
    while len("\n".join(lines).encode()) > CAP and len(lines) > 3:
        lines.pop()
    return "\n".join(lines)


def connect(repo: Path):
    """The open index, or None when there is none or it is not an index (an empty or damaged file)."""
    path = Path(repo).resolve() / OUT
    if not path.is_file():
        return None
    db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    try:
        tables = db.execute("select count(*) from sqlite_master where type='table' and name in ('cards','terms','meta')").fetchone()
        if tables[0] == 3:
            return db
    except sqlite3.DatabaseError:
        pass
    db.close()
    return None


def indexed_mtime(db) -> str:
    """The graph.json mtime the index was built from, or '' when it does not say."""
    row = db.execute("select v from meta where k='graph_mtime'").fetchone()
    return row[0] if row else ""


def current_index(repo: Path):
    """The open index, only if it was built from the graph.json on disk now. Anything else is None."""
    db = connect(repo)
    if db and indexed_mtime(db) == str((Path(repo).resolve() / GRAPH).stat().st_mtime_ns):
        return db
    if db:
        db.close()
    return None


def autobuild(repo: Path, why: str = "no cards yet"):
    """Build the cards now, once: a fresh checkout, a damaged index, or cards older than graph.json. Returns the open
    index, or None when the build failed; the reason is printed either way, so no caller answers from an old index."""
    try:
        info = build(repo)
    except (Exception, SystemExit) as error:               # a broken graph costs the message, not a traceback
        reason = str(error) if isinstance(error, SystemExit) else f"fractal: could not build the cards from {GRAPH}: {error}"
        print(reason, file=sys.stderr)
        return None
    print(f"fractal: built {info['cards']} cards from {GRAPH} in {info['seconds']} s ({why})", file=sys.stderr)
    return connect(repo)


def card(db, cid: str) -> str:
    row = db.execute("select text from cards where id=?", (cid,)).fetchone()
    if not row and cid not in (".", ""):
        like = db.execute("select id, text from cards where id like ? order by length(id) limit 2",
                          ("%" + cid.strip("/") + "%",)).fetchall()
        row = (like[0][1],) if like else None
    return row[0] if row else f"no card `{cid}`. Try: find \"{name_of(cid)}\""


def find(db, query: str, budget: int = 1500) -> str:
    """Every scale at once: folders, groups, files and symbols compete, the rarest words count most.
    A file outranks its own symbols when both match, so the answer starts at the highest card that fits."""
    total = db.execute("select v from meta where k='cards'").fetchone()
    total = int(total[0]) if total else 1
    score, asked = Counter(), {*words(query), *query.lower().split()}
    for term in sorted(asked):                   # sorted: which 300 candidates survive the cut must not depend on the hash seed
        hits =[r[0] for r in db.execute("select n from terms where term=?", (term,))]
        if not hits:
            hits = [r[0] for r in db.execute("select n from terms where term like ? limit 400", (term + "%",))]
        for cid in hits:
            score[cid] += 1.0 + (total / (1 + len(hits))) ** 0.5 / 10
    rank = {"repo": 0.3, "dir": 0.25, "group": 0.0, "file": 0.2, "symbol": 0.0}
    named_ = {}                                  # the name bonus counts before the cut to 300: a common word
    pool = list(score)                           # ("doctor") must not drop the file named for it (doctorGHM.py)
    for at in range(0, len(pool), 900):
        chunk = pool[at:at + 900]
        for n, cid in db.execute(f"select n, id from cards where n in ({','.join('?' * len(chunk))})", chunk):
            stem = re.split(r"[.(]", name_of(cid).split("#")[-1].split("@")[0])[0]
            parts = set(words(stem)) - {"ghm"} if " " not in stem.strip() else set()   # a name, not a heading; GHM names no topic
            named_[n] = 0.6 if stem.lower() in asked else 2.0 * len(parts & asked) / len(parts) if parts else 0
    for n in score:
        score[n] += named_.get(n, 0)
    rows = []
    for cid, value in score.most_common(300):
        cid, kind, text = db.execute("select id, kind, text from cards where n=?", (cid,)).fetchone()
        rows.append((-(value + rank.get(kind, 0)), len(cid), cid, kind, text.split("\n", 2)[1][2:]))
    exact = [r for r in rows if r[3] == "symbol" and re.split(r"[.(]", name_of(r[2]).split("#")[-1].split("@")[0].lower())[0] in asked]
    if len(exact) == 1:                                      # the one symbol asked for: its card, and two more lines
        rest = [f"{k[:3]}  {c}\t{clip(g, 70)}" for _, _, c, k, g in sorted(rows) if c != exact[0][2]][:2]
        return "\n".join([db.execute("select text from cards where id=?", (exact[0][2],)).fetchone()[0], *rest])
    out, used, seen, twins = [f"find: {query}"], 0, set(), {}
    for _, _, cid, kind, gist in sorted(rows):
        if kind == "symbol" and cid.split("#")[0] in seen and len(seen) > 3:
            continue
        twin = (kind, name_of(cid).split("/")[-1], gist.split(";")[0])        # a byte copy (.claude/hooks/x.py of loadout's x.py)
        if kind in ("file", "symbol") and twin in twins:         # has the same name and gist: one line, both paths
            at = twins[twin]
            if "\t= " not in out[at] and used + len(cid) + 3 <= budget:
                out[at] += f"\t= {cid}"
                used += len(cid) + 3
            seen.add(cid)
            continue
        line = f"{kind[:3]}  {cid}\t{clip(gist, 90)}"
        if used + len(line) + 1 > budget:
            out.append(f"(+{len(rows) - len(out) + 1} more; narrow the words or `open` a card above)")
            break
        twins.setdefault(twin, len(out))
        out.append(line)
        seen.add(cid)
        used += len(line) + 1
    return "\n".join(out) if len(out) > 1 else f"find: {query}\nnothing. The index holds names, not file text: try a symbol or folder name, or grep."


TOP = 8      # a where-is answer counts when its file is in the first TOP lines find prints (a session reads that far)


def exam(db, questions: Path, part: str = "", by: str = "find") -> tuple[int, int, list[str]]:
    """Ask each `words<TAB>file` line of `questions`; right when the file's card, or one of its symbols, is in the
    first TOP lines. part "dev" keeps the 1st, 3rd, ... question, "held" the 2nd, 4th, ...: tune on dev, report held.
    by "rank" asks rank_map (budget 4096 tokens, so the cut is TOP lines, as for find) instead of find."""
    ask = (lambda q: rank_map(db, q, 4096)) if by == "rank" else (lambda q: find(db, q))
    asked = [line.split("\t") for line in questions.read_text(encoding="utf-8").splitlines() if "\t" in line and not line.startswith("#")]
    asked = asked[{"dev": 0, "held": 1}.get(part, 0)::2 if part in ("dev", "held") else 1]
    right, missed = 0, []
    for words_, path in asked:
        shown = {part.removeprefix("= ").split("  ", 1)[-1].split("#")[0].strip()
                 for line in ask(words_).splitlines()[1:TOP + 1] for part in line.split("\t")[:1] + line.split("\t")[2:]}
        if path.strip() in shown:
            right += 1
        else:
            missed.append(f"{words_} -> {path.strip()}")
    return right, len(asked), missed


RANK_ALPHA, RANK_SHARP, RANK_NAMED = 0.5, 2.0, 10.0      # tuned on the where-exam dev half only (Aider: 0.85)


def personal_pagerank(edges: dict, seeds: dict, alpha: float = 0.85, rounds: int = 50) -> dict:
    """PageRank by power iteration, restarting at `seeds` (the personalization) instead of at every node. edges:
    src -> {dst: weight}. A node with no out-edge gives its rank back to the seeds, as networkx's pagerank does when
    given a personalization (and no dangling vector). No seeds: the plain, uniform PageRank."""
    nodes = sorted(set(seeds) | set(edges) | {d for out in edges.values() for d in out})
    if not nodes:
        return {}
    total = sum(seeds.values())
    restart = {n: seeds.get(n, 0) / total for n in nodes} if total > 0 else {n: 1 / len(nodes) for n in nodes}
    out_weight = {n: sum(out.values()) for n, out in edges.items()}
    rank = dict(restart)
    for _ in range(rounds):
        nxt = {n: (1 - alpha) * restart[n] for n in nodes}
        lost = 0.0
        for n, value in rank.items():
            if out_weight.get(n):
                share = alpha * value / out_weight[n]
                for dst, weight in edges[n].items():
                    nxt[dst] += share * weight
            else:
                lost += alpha * value
        for n, value in restart.items():
            if value:
                nxt[n] += lost * value
        moved = sum(abs(nxt[n] - rank[n]) for n in nodes)
        rank = nxt
        if moved < 1e-10:
            break
    return rank


def fit_budget(render, count: int, budget: int) -> tuple[int, str]:
    """The largest n <= count whose render(n) fits `budget` tokens (bytes / 4), found by binary search, as Aider fits
    its repo map. Returns n and the text."""
    lo, hi, best = 0, count, (0, render(0))
    while lo <= hi:
        mid = (lo + hi) // 2
        text = render(mid)
        if -(-len(text.encode()) // 4) <= budget:
            best, lo = (mid, text), mid + 1
        else:
            hi = mid - 1
    return best


def rank_map(db, prompt: str, budget: int = 1024) -> str:
    """Aider's repo map on the cards: files are nodes, each def-ref edge (graphify's calls, references, imports ...)
    runs from the file that refers to the file that defines, weighted as Aider weighs it (x10 an identifier the prompt
    names, x10 a long snake/camel one, x0.1 a _private one or one defined in more than 5 files; sqrt of the count).
    Personalized PageRank restarts at the SEEDS: files the prompt names, files defining an identifier it names (Aider's
    two), and, so plain words count too, files whose cards hold the prompt's words (weighted by rarity; not Aider's).
    Each file's rank flows to the identifiers it refers to; files print by rank with their top identifiers, as many as
    fit `budget` tokens (binary search on the count of files). Aider: aider/repomap.py and aider.chat/2023/10/22/repomap.html
    (from memory, unchecked). Measured on where-exam.txt (2026-12-14): held 8/14 against find's 9/14, so find does not use it."""
    raw = {t.lower().strip(".-") for t in re.findall(r"[A-Za-z_][\w.-]*", prompt)}
    asked = set(words(prompt)) | {t for t in raw if len(t) > 2 and t not in DULL}
    rows = db.execute("select src, dst, ident, n from refs").fetchall()
    defined: dict[str, set] = defaultdict(set)
    for _, dst, ident, _ in rows:
        defined[ident].add(dst)
    gist = {cid: text.split("\n", 2)[1][2:] for cid, text in db.execute("select id, text from cards where kind='file'")}
    seeds: Counter = Counter()
    for path in gist:                                            # 1. a file the prompt names (doctorGHM.py for "doctor")
        base = path.rsplit("/", 1)[-1].lower()
        parts = set(words(base.split(".")[0])) - {"ghm"}
        if base in raw or base.split(".")[0] in raw:
            seeds[path] += RANK_NAMED
        elif parts & asked:
            seeds[path] += RANK_NAMED * len(parts & asked) / len(parts)
    for ident, where in defined.items():                         # 2. a file that defines an identifier the prompt names
        if ident.lower() in raw and len(ident) > 3:
            for path in where:
                seeds[path] += 3.0 / len(where)
    for term in sorted(asked):                                   # 3. a file whose cards hold a word (rare words count most)
        hit = {cid.split("#")[0] for (cid,) in db.execute(
            "select c.id from terms t join cards c on c.n = t.n where t.term = ? and c.kind in ('file', 'symbol')", (term,))}
        for path in hit & gist.keys():
            seeds[path] += math.log(len(gist) / len(hit))
    seeds = Counter({path: value ** RANK_SHARP for path, value in seeds.items()})   # the files that match most lead
    edges: dict[str, Counter] = defaultdict(Counter)
    for src, dst, ident, n in rows:
        mul = 1.0
        if ident.lower() in raw:
            mul *= 10
        if len(ident) >= 8 and ("_" in ident or re.search(r"[a-z][A-Z]", ident)):
            mul *= 10
        if ident.startswith("_"):
            mul *= 0.1
        if len(defined[ident]) > 5:
            mul *= 0.1
        edges[src][(dst, ident)] += mul * math.sqrt(n)
    file_edges = {src: Counter() for src in edges}
    for src, out in edges.items():
        for (dst, _), weight in out.items():
            file_edges[src][dst] += weight
    rank = personal_pagerank(file_edges, dict(seeds), RANK_ALPHA)
    told: dict[str, Counter] = defaultdict(Counter)              # each file's rank flows to what it refers to
    for src, out in edges.items():
        total = sum(out.values())
        for (dst, ident), weight in out.items():
            told[dst][ident] += rank.get(src, 0) * weight / total
    order = sorted((p for p in rank if p in gist and rank[p] > 0), key=lambda p: (-rank[p], p))

    def render(n: int) -> str:
        lines = [f"rank: {prompt}"]
        for path in order[:n]:
            top = ", ".join(ident for ident, _ in told[path].most_common(3))
            lines.append(f"fil  {path}\t{clip(gist[path], 70)}" + (f"\t: {clip(top, 80)}" if top else ""))
        return "\n".join(lines)
    n, text = fit_budget(render, len(order), budget)
    if not order:
        return f"rank: {prompt}\nnothing: the graph has no file to rank. Try find, or grep."
    plain = "" if seeds else "no file is named, defined or worded like it: the plain PageRank (most referred-to files); "
    return text + f"\n({plain}{n} of {len(order)} ranked files in ~{budget} tokens; `open` a card, or raise --budget)"


# The first find tool is the preset's to name, and this hook prints the preset right under HELP. frugal's step 2 says
# graphify first; sure-quality's step 1 says fractal first. One fixed line contradicted one of them: so when the preset
# sends code lookups to graphify (GRAPH_FIRST), the card is offered for folders, files and notes (lace-2, 2026-12-04:
# the card bought no saving on lookups, 11/12 right vs bare 12/12); otherwise it is the first tool, as before.
GRAPH_FIRST = "Card index for folders, files and notes. Before ls, find or Glob, run:\n"
HELP = "This repo has a card index. BEFORE any grep, ls, find or Glob, run:\n" \
       "  python {me} find \"<names or words>\"   (folders, files and symbols in one call)\n" \
       "  python {me} open \"<id from a line above>\"   (one card: children `>`, ties to other files `~`)\n" \
       "The `~` ties are who imports or calls a file: use them instead of grepping for callers. Read a file only after its card."


SMALL = 10   # at start, a root child of fewer files is left off (GHM: 4 of 9 held 2-3 top-level files, 300 B a start)


def at_start(root: str) -> str:
    """The root card as the start hook prints it: no `=` gist (it names the `>` children again), no empty `^` line, no
    child under SMALL files (`open .` shows all)."""
    def files(line: str) -> float:
        n = (line.split("\t") + ["", ""])[1].strip()
        try:
            return float(n[:-1]) * 1000 if n.endswith("k") else float(n)
        except ValueError:
            return SMALL
    lines = [line for line in root.splitlines() if line.strip() != "^" and not line.startswith("= ")]   # `=` names the children again
    kept = [line for line in lines if not (line.startswith("> ") and files(line) < SMALL)]
    return "\n".join(kept) + ("\n(smaller groups: `open .`)" if len(kept) < len(lines) else "")


TOLD = "graphify-out/.fractal-told"   # the sessions already shown the root card (last 50 ids)


def helped(repo: Path) -> str:
    """HELP as the workspace's preset has it: the graph-first opening when the preset's steps send code to graphify."""
    preset = repo / ".claude" / "preset.md"
    steps = preset.read_text(encoding="utf-8", errors="replace")[:1200] if preset.is_file() else ""
    fractal_first = re.search(r"fractal[^\n]*find", steps, re.I)
    # a workspace whose start runs graph_map.py is graph first: that hook says "Find code through the graph ... before
    # grep" itself. The bone cut (2026-12-18) took that step out of preset.md, and this hook then told every session
    # "BEFORE any grep" use fractal, the opposite of graph_map's line, 120 B more each start.
    wired = any("graph_map.py" in (repo / ".claude" / f).read_text(encoding="utf-8", errors="replace")
                for f in ("startpack.txt", "switchboard.json", "settings.json") if (repo / ".claude" / f).is_file())
    graph_first = (re.search(r"graphify[^\n]*before grep", steps, re.I) or wired) and not fractal_first
    # graph first: the `~` ties sentence goes, graphify's own start line already says `graphify callers <name>` (GHM, 2026-12-16)
    if graph_first and os.environ.get("GHM_START") == "full":     # the bench's other arm: the sentence kept
        return GRAPH_FIRST + HELP.split("\n", 1)[1]
    return GRAPH_FIRST + HELP.split("\n", 1)[1].rsplit("\n", 1)[0] + "\nRead a file only after its card." if graph_first else HELP


def hook() -> int:
    """SessionStart: the root card and nothing else. A stale index is rebuilt behind the session's back.
    On resume a session that was shown the card still holds it (hook text is replayed with the conversation), so
    it gets one line instead: bench 2026-11-25, 6-step lean-long sessions, the card came again at every resume,
    2.6k of the 6k bytes all start hooks said per session. With one line instead, lean-long, 4 runs each:
    haiku -6% tokens -8% $, sonnet -9% tokens -12% $ (workshop/research/2026-11-25_harness-stacking). That the
    first card is still there was checked live: a code only a startup hook printed was quoted after --resume, 3/3.
    /clear and a compaction drop it, so those (and a resume of a session never shown it) get it whole.
    A subagent's start (GHM_SUBAGENT=1, set by subagent_start.py) is told the card but starts no rebuild: the
    session's own start does that."""
    try:
        told = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        told = {}
    told = told if isinstance(told, dict) else {}
    under = os.environ.get("GHM_SUBAGENT") == "1"
    repo = Path(told.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or ".").resolve()
    here = Path(__file__).resolve()                          # the copy that runs: .claude/hooks/ or GithubMaster's own
    if told.get("source") not in ("resume", "fork"):         # they print one line, so they have no graph to wait for
        try:                                                 # wait for graph_fresh.py as graph_map.py does: start hooks
            sys.path[:0] = [str(here.parent), str(here.parents[2] / "graphify" / "graphify.base")]   # run at once, and
            import graph_fresh                               # a fresh clone has no graph.json until it has built one
            if graph_fresh.aim({"cwd": str(repo)}).resolve() == repo:
                graph_fresh.keep()                           # its own hook prints what happened; here it only has to end
        except Exception:
            pass
    source, db = repo / GRAPH, connect(repo)
    if not source.is_file():
        return 0                                             # no graph, nothing to say, no tokens spent
    if not db:                                               # the first build took 0.3 s over 753 files (GithubMaster,
        try:                                                 # 2026-11-28): built now, the first session gets its card,
            build(repo)                                      # where "in a minute" left it with none
            db = connect(repo)
        except Exception:
            db = None
    seen = indexed_mtime(db) if db else ""
    stale = seen != str(source.stat().st_mtime_ns)
    if stale and not under:
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "DETACHED_PROCESS", 0)
        subprocess.Popen([sys.executable, "-S", "-B", str(here), "build", str(repo)], creationflags=flags,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True)
    me = here.relative_to(repo).as_posix() if here.is_relative_to(repo) else here.as_posix()
    told_file, sid = repo / TOLD, str(told.get("session_id") or "")
    shown = told_file.read_text(encoding="utf-8").split() if told_file.is_file() else []
    if db and sid and told.get("source") == "resume" and sid in shown:
        print(f"(card index: the root card above still holds; `python {me} find \"<words>\"` for folders and files)")
        return 0
    if db and sid and sid not in shown:
        told_file.write_text("\n".join((shown + [sid])[-50:]) + "\n", encoding="utf-8")
    if db:
        full = os.environ.get("GHM_START") == "full"            # the bench's other arm: the start as it was before
        print((card(db, ".") if full else at_start(card(db, "."))) + ("\n(cards are being rebuilt from a newer graph)" if stale and not under else "") + "\n" + helped(repo).format(me=me))
    else:                                                    # only when the sync build above failed (the kit's background build is the fallback)
        print(f"fractal: first build started; `python {me} root` in a minute.")
    preset = repo / ".claude" / "preset.md"
    if preset.is_file():                                     # kept 1,200 (brain's 2026-11-30 choice); the kit's 900 (2026-11-27 path move, no reason given) dropped
        print(preset.read_text(encoding="utf-8", errors="replace").strip()[:1200])   # the steps: 1,200 bytes
    return 0


def named_selftest(tmp: Path) -> list:
    """A file named for a word asked (doctorGHM.py for "doctor") is shown though ten files hold the words in their
    symbols; two byte copies with one name and gist take one line that names both, and exam counts either path."""
    nodes, links = [{"id": "doc", "label": "doctorGHM.py", "source_file": "tools/doctorGHM.py"},
                     {"id": "doc_s", "label": "heal", "source_file": "tools/doctorGHM.py", "_callable": True}], []
    links.append({"source": "doc", "target": "doc_s", "relation": "contains"})
    for i in range(10):
        path = f"notes/n{i}.py"
        nodes += [{"id": f"n{i}", "label": f"n{i}.py", "source_file": path},
                  {"id": f"n{i}s", "label": f"the doctor examines case {i}", "source_file": path}]
        links.append({"source": f"n{i}", "target": f"n{i}s", "relation": "contains"})
    for at in (".claude/hooks/kit.py", "loadout/kits/kit.py"):
        nodes += [{"id": at, "label": "kit.py", "source_file": at}, {"id": at + "s", "label": "read_event", "source_file": at, "_callable": True}]
        links.append({"source": at, "target": at + "s", "relation": "contains"})
    (tmp / "graphify-out").mkdir()
    (tmp / GRAPH).write_text(json.dumps({"nodes": nodes, "links": links}), encoding="utf-8")
    build(tmp)
    db = connect(tmp)
    top = "\n".join(find(db, "doctor examines").splitlines()[1:TOP + 1])
    kit = [line for line in find(db, "kit").splitlines() if line.startswith("fil")]
    (tmp / "q.txt").write_text("kit\tloadout/kits/kit.py\nkit\t.claude/hooks/kit.py\ndoctor examines\ttools/doctorGHM.py\n", encoding="utf-8")
    right = exam(db, tmp / "q.txt")[0]
    db.close()
    return (["a file named for the word asked was not in the first lines"] * ("tools/doctorGHM.py" not in top)
            + [f"two byte copies did not share one line: {kit}"] * (len(kit) != 1 or "\t= " not in kit[0])
            + [f"exam did not count a twin's path or the named file: {right}/3"] * (right != 3))


def rank_selftest(tmp: Path) -> list:
    """rank: PageRank restarts at its seeds and flows along def-ref edges; the map fits its token budget; exam --by rank."""
    bad = []
    pr = personal_pagerank({"a": {"b": 1.0}, "c": {"a": 1.0}}, {"a": 1.0})
    bad += [f"personalized PageRank did not favour the seed's neighbour over a stranger: {pr}"] * (
        not pr["a"] > pr["b"] > pr["c"] or abs(sum(pr.values()) - 1) > 1e-6)
    flat = personal_pagerank({"a": {"b": 1.0}, "b": {"a": 1.0}}, {})
    bad += [f"PageRank with no seeds was not uniform on a symmetric pair: {flat}"] * (abs(flat["a"] - flat["b"]) > 1e-9)
    n, text = fit_budget(lambda k: "x" * (40 * k), 10, 50)                     # 40 bytes = 10 tokens a line
    bad += [f"fit_budget did not find the largest count that fits: {n}"] * (n != 5 or len(text) != 200)
    nodes = [{"id": "app", "label": "app.py", "source_file": "src/app.py"},
             {"id": "app_main", "label": "start_app", "source_file": "src/app.py", "_callable": True},
             {"id": "led", "label": "ledger.py", "source_file": "src/ledger.py"},
             {"id": "led_p", "label": "parse_ledger", "source_file": "src/ledger.py", "_callable": True},
             {"id": "deep", "label": "deep.py", "source_file": "src/deep.py"},
             {"id": "deep_f", "label": "read_bytes_fast", "source_file": "src/deep.py", "_callable": True}]
    links = [{"source": "app", "target": "app_main", "relation": "contains"},
             {"source": "led", "target": "led_p", "relation": "contains"},
             {"source": "deep", "target": "deep_f", "relation": "contains"},
             {"source": "app_main", "target": "led_p", "relation": "calls"},
             {"source": "led_p", "target": "deep_f", "relation": "calls"}]
    for i in range(12):                                                         # strangers: files nobody asked for
        nodes += [{"id": f"o{i}", "label": f"other{i}.py", "source_file": f"misc/other{i}.py"},
                  {"id": f"o{i}s", "label": f"helper_number{i}", "source_file": f"misc/other{i}.py", "_callable": True}]
        links.append({"source": f"o{i}", "target": f"o{i}s", "relation": "contains"})
        links.append({"source": f"o{i}s", "target": f"o{(i + 1) % 12}s", "relation": "calls"})
    (tmp / "graphify-out").mkdir()
    (tmp / GRAPH).write_text(json.dumps({"nodes": nodes, "links": links}), encoding="utf-8")
    build(tmp)
    db = connect(tmp)
    shown = [line.split("\t")[0][5:] for line in rank_map(db, "fix start_app in app.py", 4096).splitlines()[1:-1]]
    bad += [f"rank did not put the named file, then what it refers to, then what that refers to, first: {shown[:3]}"] * (
        shown[:3] != ["src/app.py", "src/ledger.py", "src/deep.py"])
    small = rank_map(db, "fix start_app in app.py", 20)
    body = small.rsplit("\n", 1)[0]
    bad += [f"rank went over its token budget: {len(body.encode())} bytes for 20 tokens"] * (len(body.encode()) > 80)
    bad += ["rank under a small budget printed no file, or all of them"] * (body.count("\nfil  ") not in range(1, len(shown)))
    bad += ["rank of a word no card holds did not say it fell back to the plain PageRank"] * (
        "plain PageRank" not in rank_map(db, "zzqqxx", 400))
    (tmp / "q.txt").write_text("start_app app.py\tsrc/ledger.py\nzzqqxx\tsrc/nowhere.py\n", encoding="utf-8")
    right = exam(db, tmp / "q.txt", by="rank")
    bad += [f"exam --by rank did not count the file rank shows, and only it: {right[:2]}"] * (right[:2] != (1, 2))
    db.close()
    return bad


def selftest() -> int:
    import tempfile
    bad, tmp = [], Path(tempfile.mkdtemp())
    nodes, links = [], []
    for d in range(30):                                      # 30 folders x 20 files x 3 symbols: forces groups
        for f in range(20):
            path = f"pkg{d:02d}/mod{f:02d}.py"
            nodes.append({"id": f"f{d}_{f}", "label": f"mod{f:02d}.py", "source_file": path, "community_name": f"topic{d % 4}"})
            for s in range(3):
                nodes.append({"id": f"s{d}_{f}_{s}", "label": f"Thing{d}x{f}x{s}" if s else "parse_ledger", "_callable": True,
                              "source_file": path, "source_location": f"L{10 * s + 1}", "community_name": f"topic{d % 4}"})
                links.append({"source": f"f{d}_{f}", "target": f"s{d}_{f}_{s}", "relation": "contains"})
            links.append({"source": f"s{d}_{f}_1", "target": f"s{(d + 1) % 30}_{f}_2", "relation": "calls"})
    for f in range(400):                                     # one folder with 40% of the files: its own line at the root
        nodes.append({"id": f"big{f}", "label": f"b{f:03d}.py", "source_file": f"big/b{f:03d}.py", "community_name": "topic9"})
    (tmp / "graphify-out").mkdir()
    (tmp / GRAPH).write_text(json.dumps({"nodes": nodes, "links": links, "built_at_commit": "abc"}), encoding="utf-8")
    info = build(tmp)
    db = connect(tmp)
    rows = db.execute("select id, kind, parent, text from cards").fetchall()
    ids = {r[0] for r in rows}
    over = [r[0] for r in rows if len(r[3].encode()) > CAP]
    fat = [r[0] for r in rows if sum(line.startswith("> ") for line in r[3].split("\n")) > FAN + 1]
    orphan = [r[0] for r in rows if r[0] != "." and r[2] not in ids]
    lost = [line[2:].split("\t")[0] for r in rows for line in r[3].split("\n")
            if line.startswith("> ") and not line.startswith("> +") and line[2:].split("\t")[0] not in ids]
    root = card(db, ".")
    bad += [f"{len(over)} cards over {CAP} bytes: {over[:2]}"] * bool(over)
    bad += [f"{len(fat)} cards with more than {FAN} children"] * bool(fat)
    bad += [f"{len(orphan)} cards whose parent is not a card: {orphan[:2]}"] * bool(orphan)
    bad += [f"{len(lost)} children named on a card that are not cards: {lost[:2]}"] * bool(lost)
    bad += ["the root does not use groups for 30 folders"] * ("#pkg" not in root)
    bad += ["the root does not count 1000 files"] * ("1000 files" not in root and "1.0k files" not in root)
    bad += ["a folder with 40% of the files is hidden in a group, not a line of the root"] * ("\n> big/\t" not in root)
    depth, cid = 0, "pkg07/mod03.py#Thing7x3x1@L11"                    # every symbol is reachable from the root
    while cid != "." and depth < 9:
        cid, depth = db.execute("select parent from cards where id=?", (cid,)).fetchone()[0], depth + 1
    bad += [f"a symbol is {depth} steps from the root, wanted 5"] * (depth != 5)
    hit = find(db, "Thing7x3x1")
    bad += ["find does not return the symbol asked for"] * ("pkg07/mod03.py#Thing7x3x1" not in hit)
    bad += ["find of one exact symbol does not carry its card"] * (not hit.startswith("@ pkg07/mod03.py#Thing7x3x1@L11  symbol"))
    bad += ["find of a name 600 symbols share returned one card"] * find(db, "parse_ledger").startswith("@ ")
    (tmp / ".claude").mkdir()
    (tmp / SAYS).write_text(json.dumps({"pkg07/": "ledger readers, old"}), encoding="utf-8")
    (tmp / VAULT).mkdir()
    (tmp / VAULT / "pkg08.md").write_text("---\ncard: pkg08/\nsay: the new parser\n---\n# pkg08/\n", encoding="utf-8")
    db.close()
    build(tmp)
    db = connect(tmp)
    bad += ["Max's kept words are not on the card"] * ("= ledger readers, old · " not in card(db, "pkg07/"))
    bad += ["Max's words in a vault note are not on the card"] * ("= the new parser · " not in card(db, "pkg08/"))
    bad += ["Max's words made a card too big"] * (len(card(db, "pkg07/").encode()) > CAP)
    bad += ["find went over its budget"] * (len(find(db, "parse ledger", 400).encode()) > 520)
    bad += ["find on nonsense claims a hit"] * ("nothing" not in find(db, "zzzqqq"))
    bad += named_selftest(Path(tempfile.mkdtemp()))
    bad += rank_selftest(Path(tempfile.mkdtemp()))
    bad += ["a tie to the next folder is missing"] * ("~ pkg08/\tcallsx" not in card(db, "pkg07/"))
    bad += ["open by a partial name fails"] * ("@ pkg07/mod03.py  file" not in card(db, "pkg07/mod03"))
    db.close()

    def start(source: str, sid: str) -> str:
        run = subprocess.run([sys.executable, "-S", "-B", str(Path(__file__).resolve()), "hook"], capture_output=True,
                             text=True, encoding="utf-8", errors="replace", input=json.dumps({"cwd": str(tmp), "source": source, "session_id": sid}))
        return run.stdout
    first, again, other = start("startup", "s1"), start("resume", "s1"), start("resume", "s2")
    bad += ["the start hook did not show the root card"] * ("@ .  " not in first)
    bad += ["a resumed session was shown the root card twice"] * ("@ .  " in again or "find" not in again)
    bad += ["a resume of a session never shown the card got only the short line"] * ("@ .  " not in other)
    bad += ["after a compaction the root card was not shown again"] * ("@ .  " not in start("compact", "s1"))
    trimmed = at_start("@ .  repo\n= gist\n^ \n> #big\t2.3k\tbig\n> #mid\t12\tmid\n> #tiny\t3\ttiny")
    bad += [f"the start root card kept a tiny child or the empty parent line, or lost a big one: {trimmed!r}"] * (
        "#tiny" in trimmed or "\n^" in trimmed or "gist" in trimmed or "#big" not in trimmed or "#mid" not in trimmed or "open ." not in trimmed)

    def cli(*args: str):
        return subprocess.run([sys.executable, "-S", "-B", str(Path(__file__).resolve()), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    cold = Path(tempfile.mkdtemp())                          # a fresh checkout: graph.json, no cards yet
    (cold / "graphify-out").mkdir()
    (cold / GRAPH).write_text((tmp / GRAPH).read_text(encoding="utf-8"), encoding="utf-8")
    fresh = cli("find", "Thing7x3x1", str(cold))
    bad += ["a find on a fresh checkout did not build the cards and answer"] * (
        fresh.returncode != 0 or "pkg07/mod03.py#Thing7x3x1" not in fresh.stdout)
    bad += ["a find on a fresh checkout still printed the no-db message"] * ("no graphify-out/fractal-cards.db here" in fresh.stdout)
    bad += ["the cards were not written beside the graph"] * (not (cold / OUT).is_file())
    cold_root = Path(tempfile.mkdtemp())
    (cold_root / "graphify-out").mkdir()
    (cold_root / GRAPH).write_text((tmp / GRAPH).read_text(encoding="utf-8"), encoding="utf-8")
    root_run = cli("root", str(cold_root))
    bad += ["a root on a fresh checkout did not build the cards and print the root"] * (
        root_run.returncode != 0 or "@ ." not in root_run.stdout)
    bare = Path(tempfile.mkdtemp())
    (bare / "graphify-out").mkdir()
    no_graph = cli("find", "hook", str(bare))
    bad += ["a find with no graph.json did not keep the message and exit 2"] * (
        no_graph.returncode != 2 or "no graphify-out/fractal-cards.db here" not in no_graph.stdout)
    bad += ["a find with no graph.json built cards anyway"] * (bare / OUT).exists()
    broken = Path(tempfile.mkdtemp())
    (broken / "graphify-out").mkdir()
    (broken / GRAPH).write_text("{not json", encoding="utf-8")
    bad_run = cli("find", "hook", str(broken))
    bad += ["a broken graph.json printed a traceback instead of the message"] * (
        "Traceback" in bad_run.stderr or bad_run.returncode != 2)

    def fresh_dir(graph_text: str) -> Path:
        folder = Path(tempfile.mkdtemp())
        (folder / "graphify-out").mkdir()
        (folder / GRAPH).write_text(graph_text, encoding="utf-8")
        return folder
    graph_text = (tmp / GRAPH).read_text(encoding="utf-8")
    shared = fresh_dir(graph_text)                           # four finds at once on one fresh checkout: the race
    racers = [subprocess.Popen([sys.executable, "-S", "-B", str(Path(__file__).resolve()), "find", "Thing7x3x1", str(shared)],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace") for _ in range(4)]
    raced = []
    for p in racers:
        out, _ = p.communicate()                             # wait first: returncode is None until then
        raced.append((p.returncode, out))
    bad += ["concurrent finds on one fresh checkout did not all answer"] * any(
        code != 0 or "pkg07/mod03.py#Thing7x3x1" not in out or "no graphify-out/fractal-cards.db here" in out
        for code, out in raced)
    stale_dir = fresh_dir(graph_text)
    cli("build", str(stale_dir))
    graph = json.loads(graph_text)
    graph["nodes"].append({"id": "late", "label": "BrandNewQzx", "source_file": "pkg07/mod03.py", "source_location": "L40",
                           "_callable": True})
    (stale_dir / GRAPH).write_text(json.dumps(graph), encoding="utf-8")       # graph.json now newer than the cards
    late = cli("find", "BrandNewQzx", str(stale_dir))
    bad += ["an index older than graph.json answered without the symbol added since"] * (
        late.returncode != 0 or "pkg07/mod03.py#BrandNewQzx@L40" not in late.stdout)
    for name, content in (("empty", b""), ("junk", b"not a database at all " * 50)):
        damaged = fresh_dir(graph_text)
        (damaged / OUT).write_bytes(content)                 # present but not an index: rebuild, do not traceback
        again = cli("find", "Thing7x3x1", str(damaged))
        bad += [f"a {name} cards file was not rebuilt"] * (
            again.returncode != 0 or "pkg07/mod03.py#Thing7x3x1" not in again.stdout or "Traceback" in again.stderr)
    for name, text in (("an empty object", "{}"), ("no source files",
                                                   json.dumps({"nodes": [{"id": "a", "label": "x"}], "links": []}))):
        degenerate = fresh_dir(text)
        empty = cli("find", "hook", str(degenerate))
        bad += [f"a graph with {name} answered instead of failing loudly"] * (
            empty.returncode == 0 or "Traceback" in empty.stderr or (degenerate / OUT).exists())
    tied = json.loads(graph_text)                            # topics with a space count, so equal topics tie: the tie-break must be fixed
    for n in tied["nodes"]:
        if n.get("community_name"):
            n["community_name"] = "Group " + "abcd"[int(n["community_name"][-1]) % 4]
    seeded = []
    for seed in ("1", "2"):                                  # the same graph must give the same cards under any hash seed
        folder = fresh_dir(json.dumps(tied))
        subprocess.run([sys.executable, "-S", "-B", str(Path(__file__).resolve()), "build", str(folder)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONHASHSEED": seed})
        seeded.append(sqlite3.connect(folder / OUT).execute("select id, text from cards order by id").fetchall())
    bad += ["the same graph gave different cards under two hash seeds"] * (seeded[0] != seeded[1])
    first = Path(tempfile.mkdtemp())                         # a first clone: the graph, no cards yet
    (first / GRAPH).parent.mkdir(parents=True)
    (first / GRAPH).write_bytes((tmp / GRAPH).read_bytes())
    run = subprocess.run([sys.executable, "-S", "-B", str(Path(__file__).resolve()), "hook"], capture_output=True,
                         text=True, encoding="utf-8", errors="replace", input=json.dumps({"cwd": str(first), "source": "startup", "session_id": "s9"}))
    bad += ["the first start, with no cards yet, did not show the root card"] * ("@ .  " not in run.stdout)
    os.utime(tmp / GRAPH, ns=(time.time_ns(), time.time_ns() + 10 ** 9))           # the graph is newer than the cards
    under = subprocess.run([sys.executable, "-S", "-B", str(Path(__file__).resolve()), "hook"], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           input=json.dumps({"cwd": str(tmp), "source": "startup", "session_id": "s3"}),
                           env=dict(os.environ, GHM_SUBAGENT="1")).stdout
    bad += ["a subagent's start started a rebuild"] * ("being rebuilt" in under or "@ .  " not in under)
    lay = tmp / "layout"                       # files graphify does not read get a card from their own first words
    (lay / "config").mkdir(parents=True)
    (lay / "config" / "renames.txt").write_text("\n# Names freeze: the renames Max agreed to\n", encoding="utf-8")
    (lay / "p.json").write_text('{"name": "helix", "for": "the condensers"}', encoding="utf-8")
    (lay / "a.py").write_text("x = 1\n", encoding="utf-8")
    (lay / "archived").mkdir()
    (lay / "archived" / "old.txt").write_text("old\n", encoding="utf-8")
    alone = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}   # run from a git hook: not its index
    subprocess.run(["git", "init", "-q", str(lay)], capture_output=True, env=alone)
    subprocess.run(["git", "-C", str(lay), "add", "."], capture_output=True, env=alone)
    got = dict(layout_files(lay, {"a.py"}))
    bad += ["a data file got no layout card, or the wrong gist"] * (got.get("config/renames.txt") != "Names freeze: the renames Max agreed to")
    bad += ["a json file's gist is not its name and for"] * (got.get("p.json") != "helix the condensers")
    bad += ["a file the graph has, or an archived one, got a layout card"] * ("a.py" in got or "archived/old.txt" in got)
    for line in bad:
        print("  " + line)
    (tmp / ".claude").mkdir(exist_ok=True)
    (tmp / ".claude" / "preset.md").write_text("PRESET frugal\n2. Find code with one graphify call before grep or opening files.\n", encoding="utf-8")
    frugal = helped(tmp)
    (tmp / ".claude" / "preset.md").write_text("PRESET sure-quality\n1. Locate: `fractal.py find`, then `open`.\n", encoding="utf-8")
    sure = helped(tmp)
    (tmp / ".claude" / "preset.md").write_text("PRESET spark-long\nREAD: line ranges.\n", encoding="utf-8")
    (tmp / ".claude" / "startpack.txt").write_text('python -S -B "$CLAUDE_PROJECT_DIR/x/graph_map.py"\n', encoding="utf-8")
    mapped = helped(tmp)
    (tmp / ".claude" / "startpack.txt").unlink()
    bad += ["a workspace whose start runs graph_map was told fractal comes before any grep"] * ("BEFORE any grep" in mapped)
    bad += ["a workspace with no graph step lost fractal first"] * ("BEFORE any grep" not in helped(tmp))
    bad += ["a graph-first preset was told fractal comes before any grep"] * ("Card index for folders, files and notes." not in frugal or "BEFORE any grep" in frugal)
    bad += ["a fractal-first preset was not told fractal comes first"] * ("BEFORE any grep" not in sure)
    bad += ["the two openings lost the commands"] * (not all("{me} find" in t and "{me} open" in t for t in (frugal, sure)))
    print("FRACTAL FAILED" if bad else f"FRACTAL OK ({info['cards']} cards, root {len(root.encode())} bytes)")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--selftest":
        return selftest()
    if argv[0] == "hook":
        try:
            return hook()
        except Exception:                                    # a start hook that fails must cost nothing
            return 0
    budget = 1500
    if "--budget" in argv:
        at = argv.index("--budget")
        budget, argv = int(argv[at + 1]), argv[:at] + argv[at + 2:]
    verb, rest = argv[0], argv[1:]
    part, by = "", "find"
    if "--part" in rest:
        at = rest.index("--part")
        part, rest = rest[at + 1], rest[:at] + rest[at + 2:]
    if "--by" in rest:
        at = rest.index("--by")
        by, rest = rest[at + 1], rest[:at] + rest[at + 2:]
    needs = 1 if verb in ("open", "find", "exam", "rank") else 0
    repo = Path(rest[needs] if len(rest) > needs else ".")
    if verb == "build":
        info = build(repo)
        print(f"fractal: {info['cards']} cards over {info['files']} files in {info['seconds']} s -> {OUT}")
        return 0
    if verb in ("find", "open", "root", "exam", "rank") and (repo / GRAPH).is_file():
        db = current_index(repo)
        if db and verb in ("rank", "exam") and not db.execute("select 1 from sqlite_master where name='refs'").fetchone():
            db.close()                                       # cards built before rank stored its edges
            db = None
        if db is None:                                       # missing, damaged or older than graph.json: build, do not answer from it
            why = "no cards yet" if not (repo / OUT).exists() else "cards were damaged or older than graph.json"
            db = autobuild(repo, why)
            if db is None:
                return 2                                     # autobuild printed the reason
    else:
        db = connect(repo)
    if not db:
        first = "" if (repo / GRAPH).is_file() else "graphify update . --force   then: "
        print(f"fractal: no {OUT} here. Run: {first}python fractal.py build")
        return 2
    if verb == "exam":
        right, count, missed = exam(db, Path(rest[0]), part, by)
        print("".join(f"  missed: {m}\n" for m in missed) + f"fractal exam: {right}/{count} right{f' ({part})' if part else ''}"
              + (" by rank" if by == "rank" else ""))
        return 0
    if verb == "rank":
        print(rank_map(db, rest[0], budget if "--budget" in sys.argv else 1024))
        return 0
    print(card(db, ".") if verb == "root" else card(db, rest[0]) if verb == "open" else find(db, rest[0], budget))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
