"""The fractal recall: one small card at every scale of a repo, so a question costs a few cards, not files.

    python fractal.py build  [repo]            graphify-out/graph.json -> graphify-out/fractal-cards.db
    python fractal.py root   [repo]            the repo's card (what a session is shown at start)
    python fractal.py open   <id> [repo]       one card: a folder, a group, a file or a symbol
    python fractal.py find   "<words>" [repo] [--budget BYTES]   the best cards at every scale at once
    python fractal.py rank   "<prompt>" [repo] [--budget TOKENS]   a start map: Aider's repo map (rank_map)
    python fractal.py exam   <file> [repo] [--part dev|held] [--by find|rank]   where-is questions: how many it answers
                                               <file> `commits`: this repo's own commit subjects, the files they touched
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
summarised by a model: the cards are rebuilt from graph.json and Max's notes (the `say:` lines and the kept words), in
seconds, whenever either changes. A find, open or root on a checkout that has graph.json but no usable cards, or cards
not built from the inputs on disk now, rebuilds them first, once. How each file opens is read from the disk at build
too, only to rank a find. Freshness is the size and sha256 of graph.json, of the
notes and of this builder's own source, never their mtimes: a copy or an unpack can keep an old mtime on new content.
Each card and the fingerprint come from one read of those inputs, and every open checks the cards file against the
sha256 sealed at its end when it was built, so a cut-short or torn cards file is rebuilt rather than answered from. With
graph.json gone but the cards still there, the answer is refused (exit 2) rather than given from a graph that is no
longer on disk. A broken build says why (exit 2) instead of guessing. An id escapes # and % inside a name (%23, %25), so
# only ever separates a path from a symbol. A node whose text is not valid UTF-8 is left out, and a kept-words key that
names no card is not dropped: build and the start hook both say which. A note or the kept words file is read as UTF-8 or
as UTF-16 with its byte order mark; any other encoding is named as not read, never dropped in silence. A backslash in a
graph's file name is a folder separator on Windows only: elsewhere pkg\\a.py is a file of its own.
Standard library only.
"""

import hashlib
import json
import os
import math
import re
import stat
import subprocess
import sys
import time
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

try:
    import sqlite3
except ImportError:          # a Python built without sqlite3 cannot read or write cards: main() says so, the hook costs nothing
    sqlite3 = None

CAP, FAN, TIES = 1200, 12, 5          # bytes per card, children per card, ties per card
# The cards live beside the graph they are built from: a repo that allows graphify-out/ at its root needs nothing
# new. A fractal-out/ folder failed Autotrade.3's filing check, and every session there spent turns on it (2026-11-23).
OUT, GRAPH = "graphify-out/fractal-cards.db", "graphify-out/graph.json"
WORD = re.compile(r"[A-Za-z][a-z]+|[A-Z]+(?![a-z])|\d{2,}")
DULL = {"the", "and", "for", "with", "from", "this", "that", "self", "none", "true", "false", "init", "main", "test",
        "py", "md", "txt", "json", "get", "set", "run", "def", "class", "import", "return", "str", "int", "path", "file"}

# Words of a question that name nothing. Left in, `on` found a workflow's `on:` key before any file (2026-12-25).
ASKING = set("a an and or of to in on at by for with from is are was were be been it its as that this these those what which who "
             "how when where why does do did not no nor i you we they he she if then than so but can will should would could may "
             "must own only every each all any there here has have had into out up over after before while more less also just "
             "very them their his her my your our still never now again".split())
# find also reads how each file opens (a module's docstring, a page's first lines): HEAD characters, HEAD_WEIGHT of a name's
# say, term counts tamed as BM25 does it. Tuned on half of 1,227 questions made from this repo's commit subjects, right when
# a file that commit touched is in the first TOP lines; the other half and where-exam's held lines were only reported.
HEAD, HEAD_WEIGHT, HEAD_FULL, HEAD_LONG = 1500, 0.3, 1.2, 0.6


def words(text: str) -> list[str]:
    return [w.lower() for w in WORD.findall(text or "") if len(w) > 2 and w.lower() not in DULL]


def stem(word: str) -> str:
    """The word without its commonest English endings, so `renamed`, `renames` and `rename` are one word in a file's opening."""
    for end in ("ing", "ies", "ed", "es", "s"):
        if word.endswith(end) and len(word) - len(end) >= 4 and not word.endswith("ss"):
            word = word[:-len(end)] + ("y" if end == "ies" else "")
            break
    return word[:-1] if word.endswith("e") and len(word) > 4 else word


def stems(text: str) -> list[str]:
    """The words of running text or of a question that name something, by their stems."""
    return [stem(w) for w in map(str.lower, WORD.findall(text or "")) if len(w) > 2 and w not in ASKING]


def opening(path: Path) -> str:
    """How a file opens: a Python module's docstring, else its first characters; "" when it cannot be read."""
    try:
        with path.open("rb") as handle:
            text = handle.read(HEAD * 3).decode("utf-8", "ignore")
    except (OSError, ValueError):
        return ""
    if path.suffix != ".py":
        return text[:HEAD]
    doc = re.search(r'"""(.*?)(?:"""|\Z)', text, re.S)
    return doc.group(1)[:HEAD] if doc and doc.start() < 400 else text[:300]


def opening_rows(repo: Path, number: dict, cards: dict) -> list[tuple]:
    """(stem, card number, weight) for the opening of every file card: rare words and short openings count most (BM25).
    Read from the disk when the cards are built, so an edit shows at the next build; it only ranks, it is never shown."""
    counts = {cid: Counter(stems(opening(repo / unident(cid)))) for cid, row in cards.items()
              if row[0] == "file" and ".." not in cid.split("/") and not cid.startswith("/")}
    held = Counter(w for words_ in counts.values() for w in words_)
    usual = sum(sum(c.values()) for c in counts.values()) / max(1, len(counts)) or 1
    rows = []
    for cid, words_ in counts.items():
        tame = HEAD_FULL * (1 - HEAD_LONG + HEAD_LONG * sum(words_.values()) / usual)
        rows += [(w, number[cid], round(HEAD_WEIGHT * math.log(1 + len(counts) / (held[w] + 0.5)) * n * (HEAD_FULL + 1) / (n + tame), 3))
                 for w, n in words_.items()]
    return rows


def nfc(text):
    """The text in Unicode NFC. macOS hands file names back decomposed (NFD: 'ï' is 'i' and a combining mark), and a
    query is typed composed. Every name is put in NFC on the way in (graph.json, notes, a query, an id), so one spelling
    is stored, found and printed. A combining mark is not a letter to \\w, so without this an NFD name split into pieces."""
    return unicodedata.normalize("NFC", text) if isinstance(text, str) else text


def scripted(text: str) -> list[str]:
    """The runs of letters, digits and combining marks written in a script WORD does not read (accents, CJK, Cyrillic,
    Devanagari), lower-cased and kept whole. `words` reads ASCII only, so without this a folder named 文档 or a file
    naïve_parser.py could never be found by the word the name is written in. A combining mark (category M) is part of
    its word: \\w does not match it, so हिन्दी would split into single letters and match unrelated names (round-5 break).
    Used the same way on the index side and on the query side."""
    text = nfc(text or "").lower()
    if text.isascii():
        return []
    runs, run = [], []
    for ch in text:
        if ch.isalnum() or ch == "_" or unicodedata.category(ch)[0] == "M":
            run.append(ch)
        elif run:
            runs.append("".join(run))
            run = []
    if run:
        runs.append("".join(run))
    return [w for w in runs if not w.isascii()]


def like_escaped(text: str) -> str:
    """The text as a LIKE pattern body that matches it literally: % and _ are wildcards in SQL LIKE, and a query that
    holds them must not match every row. Used with `escape '\\'` in every LIKE below."""
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


ESCAPE = {"%": "%25", "#": "%23", "\n": "%0A", "\r": "%0D", "\t": "%09"}
UNESCAPE = {"25": "%", "23": "#", "0A": "\n", "0D": "\r", "09": "\t"}


def ident(text: str) -> str:
    """The text as it reads inside a card id. `#` only ever separates a path from a symbol, so a # in a file or symbol
    name is written %23 (and % as %25). Without this the file a#b.py and the symbol b.py#c of the file a had one id, and
    the second card overwrote the first (round-6 break). Line breaks and tabs are escaped too: a card is read line by line."""
    return "".join(ESCAPE.get(ch, ch) for ch in text)


def unident(text: str) -> str:
    """The text an id was made from: the inverse of ident, for what a person reads (a path to Read, a label)."""
    return re.sub(r"%(25|23|0A|0D|09)", lambda m: UNESCAPE[m.group(1)], text)


def aliases(key: str) -> tuple:
    """The card ids a kept-words key can name. A file or folder is written by its raw name, which ident turns into its id
    (a raw # becomes %23 and a raw % becomes %25): so `src/a%23b.py` names the file with that literal name, never a#b.py
    (round-7 break). A symbol or a group has its raw # (its id as `open` prints it), so a key with a # is taken as written
    as well. ident is injective, so two keys never share an alias (build checks this)."""
    return (key, ident(key)) if "#" in key else (ident(key),)


def valid_text(value) -> bool:
    """True when every string in `value` can be stored and printed as UTF-8. A lone surrogate (a name from a file system
    that is not UTF-8, written as \\udc80 in graph.json) is neither, so the node that holds it is left out and named."""
    try:
        json.dumps(value, ensure_ascii=False).encode("utf-8")
        return True
    except UnicodeError:
        return False


def plain(text) -> str:
    """The text as UTF-8 can hold it: a lone surrogate (a name from a file system that is not UTF-8, \\udc80 in the str) is
    written as the four characters \\udc80. A message, a warning or a log line made from a file name is then always
    storable and printable, so one odd name cannot stop the build (round-8 break: a warning with the raw name failed
    sqlite and the log, and the whole index went with it)."""
    return str(text).encode("utf-8", "backslashreplace").decode("utf-8")


def posix_path(source: str) -> str:
    """A graph's source_file with / between its parts. On Windows a backslash is the separator. Elsewhere it is a character
    of the name: pkg\\a.py is one file, not pkg/a.py, so the two keep their own cards (round-8 break)."""
    return source.replace("\\", "/") if os.name == "nt" else source


def note_text(body: bytes):
    """The text of a note or the kept words file, or None when its bytes are neither UTF-8 (with or without a byte order
    mark) nor UTF-16 with its byte order mark, which is what Windows PowerShell 5 writes. The caller says so; nothing is
    read as garbage (round-8 break: a UTF-16 note was read as text with no frontmatter and dropped in silence)."""
    if body[:2] in (b"\xff\xfe", b"\xfe\xff"):
        try:
            return body.decode("utf-16")
        except UnicodeDecodeError:
            return None
    try:
        return body.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None


def short(n: int) -> str:
    return f"{n / 1000:.1f}k" if n >= 1000 else str(n)


def clip(text: str, size: int) -> str:
    text = " ".join(str(text).split())
    return text if len(text.encode()) <= size else text.encode()[:size - 1].decode("utf-8", "ignore") + "…"


def gist_of(counter: Counter, n: int = 6) -> str:
    return ", ".join(name for name, _ in counter.most_common(n))


def builder_print() -> str:
    """What built the cards: this file's own bytes. A change to how a card is written is a change to the cards, so an
    index from another builder is rebuilt, never served as current (the round-2 break: an older builder's cards were
    served with no rebuild, and every future builder fix would have stayed out of existing caches)."""
    try:
        return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    except OSError:
        return "builder-unreadable"                  # the same value at build and at check: never a rebuild loop
BUILDER = builder_print()


def graph_print(data: bytes) -> str:
    """What a graph.json holds: its size and the sha256 of its bytes. Never its mtime: an edit that keeps the old mtime
    (cp -p, tar x, rsync -t) is still an edit, and the cards must answer from it."""
    return f"{len(data)}:{hashlib.sha256(data).hexdigest()}"


def note_key(path: Path, repo: Path) -> str:
    """The name a note goes by: its path under the repo. A vault given as an absolute path that reaches the repo through a
    link (or lies outside it) is named by its resolved path, or by the path as given, instead of failing the build."""
    for candidate in (path, path.resolve()):
        try:
            return candidate.relative_to(repo).as_posix()
        except ValueError:
            continue
    return path.as_posix()


def read_inputs(repo: Path):
    """Every input a card is built from, read once: (graph.json bytes or None, {name: bytes | None | OSError}). A note
    maps to None when absent and to its OSError when unreadable. Each card and the fingerprint come from these same
    bytes, so an edit made while a build runs leaves the cards stale against the disk, never fresh by mistake."""
    repo = Path(repo).resolve()
    try:
        data = (repo / GRAPH).read_bytes()
    except OSError:
        data = None
    notes = {}
    for path in [repo / SAYS] + (sorted(p for p in (repo / VAULT).rglob("*") if p.suffix.lower() == ".md") if (repo / VAULT).is_dir() else []):
        key = note_key(path, repo)
        try:
            notes[key] = path.read_bytes() if path.is_file() else None
        except OSError as error:
            notes[key] = error
    return data, notes


def notes_print(notes: dict) -> str:
    """What Max wrote into the cards: the kept words file and every vault note, by name and bytes. Each one is an input
    to a card's gist, so an edit to any of them makes the cards stale exactly as an edit to graph.json does. Absent,
    empty and unreadable are three different inputs."""
    digest = hashlib.sha256()
    for name, body in notes.items():
        # surrogatepass: a note whose file name is not UTF-8 (\udc80 in the str) still has bytes to hash (round-7 break)
        if body is None:
            digest.update(f"{name}\0absent\0".encode("utf-8", "surrogatepass"))
        elif isinstance(body, OSError):
            digest.update(f"{name}\0unreadable\0".encode("utf-8", "surrogatepass"))
        else:
            digest.update(f"{name}\0{len(body)}\0".encode("utf-8", "surrogatepass"))
            digest.update(body)
    return digest.hexdigest()


def inputs_print(data: bytes, notes: dict) -> str:
    """Everything the cards are built from: this builder, graph.json (the bytes in `data`) and Max's notes. Never mtimes."""
    return f"{BUILDER}|{graph_print(data)}|{notes_print(notes)}"


def inputs_now(repo: Path):
    """The fingerprint of the inputs on disk right now, or None when there is no readable graph.json."""
    data, notes = read_inputs(repo)
    return None if data is None else inputs_print(data, notes)


NAME_KEYS = ("source_file", "label", "community_name", "source_location")   # the node fields a card or a query is matched on


def graph_nodes(graph):
    """(nodes, links, warnings): the graph's nodes and links, once each has the shape the cards are built from. A shape
    that is not a graphify graph is a one-line refusal (exit 2 from every verb), never a traceback and never a half-built
    index. Text that is not valid UTF-8 cannot be stored or printed: that node or link is left out, and the warnings name
    it, so one bad file name cannot disable the index for the whole repo (round-6 break)."""
    listed = graph.get("nodes") if isinstance(graph, dict) else None
    if not isinstance(listed, list):             # `{}` or `[]` once built an empty index and answered "nothing" with exit 0
        raise SystemExit(f"fractal: {GRAPH} has no node list, so it is not a graphify graph. "
                         "Run first: graphify update . --force")
    nodes, warnings = [], []
    for i, node in enumerate(listed):
        if not isinstance(node, dict):
            raise SystemExit(f"fractal: {GRAPH} node {i} is not an object, so it is not a graphify graph. "
                             "Run first: graphify update . --force")
        if node.get("source_file") and (not isinstance(node["source_file"], str)
                                        or not isinstance(node.get("id"), (str, int))):
            raise SystemExit(f"fractal: {GRAPH} node {i} needs a text source_file and an id. "
                             "Run first: graphify update . --force")
        if not valid_text(node):
            bad = next((k for k, v in node.items() if not valid_text([k, v])), "id")
            warnings.append(f"node {i} of {GRAPH} left out: its {bad} is not valid UTF-8 text "
                            f"({ascii(node.get(bad, bad))[:80]})")
            continue
        nodes.append(node)
    links = graph.get("links", graph.get("edges", []))
    if not isinstance(links, list) or not all(isinstance(link, dict) for link in links):
        raise SystemExit(f"fractal: {GRAPH} has no usable list of links. Run first: graphify update . --force")
    usable = [link for link in links if valid_text(link)]
    if len(usable) < len(links):
        warnings.append(f"{len(links) - len(usable)} link(s) of {GRAPH} left out: their text is not valid UTF-8")
    return nodes, usable, warnings


def build(repo: Path) -> dict:
    """Read graph.json once, write every card and the word index. Returns the counts."""
    started, repo = time.time(), Path(repo).resolve()
    data, notes = read_inputs(repo)              # one read of every input: the fingerprint, the parse and the notes are of the same bytes
    if data is None:                             # a fresh clone: graphify-out/ is not committed
        raise SystemExit(f"fractal: no {GRAPH} here, and the cards are built from it. "
                         "Run first: graphify update . --force   then: python fractal.py build")
    fingerprint = inputs_print(data, notes)
    # a BOM (Windows tools write one) is not a reason to fail; a non-UTF-8 byte is kept as a surrogate and drops one node
    graph = json.loads(data.decode("utf-8-sig", "surrogateescape"))
    listed, links, warnings = graph_nodes(graph)
    for n in listed:                                  # the names the cards hold are NFC, as a query is
        for key in NAME_KEYS:
            if isinstance(n.get(key), str):
                n[key] = nfc(n[key])
    nodes = [n for n in listed if n.get("source_file")]
    if not nodes:
        raise SystemExit(f"fractal: {GRAPH} has {len(listed)} nodes and none with a source_file: nothing to index")
    # graphify names a community after its hub; when the hub is a docstring (a `rationale` node) the name is that
    # docstring again, not a topic, and it rode on every start card (2026-12-19: hookkit's 95 B docstring put the
    # spark-savers presets over their start budget). Notes' headings stay topics.
    docstrings = {n.get("label") for n in nodes if n.get("file_type") == "rationale"}
    for n in nodes:
        if n.get("community_name") in docstrings:
            n["community_name"] = ""
    file_of = {n["id"]: ident(posix_path(n["source_file"])) for n in nodes}           # a card id: # and % escaped
    degree, between = Counter(), defaultdict(Counter)       # between[file][(other file, relation)]
    near = defaultdict(Counter)                             # near[symbol id][(relation, other label)]
    label = {n["id"]: n.get("label") or n["id"] for n in nodes}
    refs = Counter()                                        # (referencing file, defining file, identifier): rank's edges
    for link in links:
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
    said_kept, note_warnings = says_in(notes)                  # Max's words, by the key they were written under
    warnings.extend(note_warnings)
    said_by_max = {}
    for key, kept_words in said_kept.items():
        for alias in aliases(key):
            if said_by_max.get(alias, kept_words) != kept_words:      # cannot happen (aliases are injective): said, not silent
                raise SystemExit(f"fractal: kept words under {key!r} collide with other words for the card {alias!r}. "
                                 f"Fix {SAYS}, then: python fractal.py build")
            said_by_max[alias] = kept_words
    kids, stats, topics = defaultdict(set), {}, {}          # per folder: children, (files, syms), Counter of topics

    doubled = defaultdict(list)                             # file -> its symbols that share a name and a line
    for path, members in files.items():                     # path: its card id, so # and % are escaped already
        raw = unident(path)
        base = raw.rsplit("/", 1)[-1]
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
        names = " ".join([raw, gist] + [str(n.get("label", "")) for n in syms])
        # the file's name as written, whole and without its extension: a basename made of DULL words (main.py, init.py)
        # has no other term, so `find main.py` found nothing (round-8 break)
        stem = base.rsplit(".", 1)[0] if "." in base else ""
        names_of_file = {base.lower(), stem.lower()} - {""}
        terms += [(w, path) for w in set(words(raw) + words(gist) + [w for n in syms for w in words(n.get("label", ""))]
                                         + scripted(names) + list(names_of_file))]
        for n in syms:
            sid = sym_id(path, n)
            if sid in cards:                                  # two symbols with one name and line: the first keeps the id, said
                doubled[raw].append(unident(sid))
                continue
            what = "class" if n.get("_callable_class") else "callable" if n.get("_callable") else n.get("file_type", "node")
            line = (n.get("source_location") or "L1").lstrip("L")
            body = [f"@ {sid}  symbol  {what}",
                    f"= {told(said_by_max, sid, clip(n.get('community_name') or n.get('label', ''), 120))}", f"^ {path}",
                    f"src {raw}:{line}  (Read with offset={line}, limit=60)" if n.get("file_type") != "document" else
                    f"src {raw}:{line}  (graphify section \"{clip(n.get('label', ''), 60)}\" --max-chars 3000, or Read offset={line} limit=60)"]
            body += [f"~ {clip(other, 60)}\t{rel}x{count}" for (rel, other), count in near[n["id"]].most_common(8)]
            cards[sid] = ["symbol", path, cut(body)]
            said_here = said_by_max.get(sid, "")               # Max's words for this symbol are findable like any card's
            terms += [(w, sid) for w in {*words(n.get("label", "")), *scripted(str(n.get("label", ""))),
                                         str(n.get("label", "")).lower()[:80], *words(said_here), *scripted(said_here)}]
        folder = parent_of(path)
        kids[folder].add(path)
        while folder != ".":
            kids[parent_of(folder)].add(folder)
            folder = parent_of(folder)

    # One line per file: a minified lame.js printed 25 of these at every rebuild a session waited for (2026-12-25).
    warnings += [f"{names_[0]} is in {GRAPH} twice; its card shows the first one"
                 + (f" (and {len(names_) - 1} more names in that file)" if len(names_) > 1 else "") for names_ in doubled.values()]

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
        gist = clip(", ".join(unident(name_of(c)) for c in big) + (" [" + gist_of(topics[cid], 3) + "]" if topics[cid] else ""), 220)
        gist = told(said_by_max, cid, gist)
        lines = [f"@ {cid}  {shown}  {short(count)} files {short(syms)} syms", f"= {gist}", f"^ {parent}"]
        room = max(30, (CAP - 420) // max(1, len(children)) - 28)
        for child in children:
            weight = stats[child][0] if child.endswith("/") or "#" in child else stats[child][1]
            lines.append(f"> {child}\t{short(weight)}\t{clip(first_line_gist(cards, topics, child), room)}")
        if shown != "group":
            lines += ties_of(cid)
        cards[cid] = [shown, parent, cut(lines)]
        terms.extend((w, cid) for w in set(words(unident(cid)) + words(gist) + scripted(unident(cid) + " " + gist)))

    roll(".")
    for folder in sorted(kids, key=lambda f: -f.count("/")):          # deepest first, so a child's gist exists
        order = sorted(kids[folder], key=lambda c: (not c.endswith("/"), c.lower()))
        emit(folder, parent_of(folder) if folder != "." else "", order, "repo" if folder == "." else "dir")
    for key in sorted(said_kept):                                      # a key that names no card is said, never dropped silently
        hits = sorted({alias for alias in aliases(key) if alias in cards})
        if len(hits) > 1:                                              # one spelling must not reach two cards (round-7 break)
            raise SystemExit(f"fractal: kept words for {key!r} name two cards ({' and '.join(map(repr, hits))}). "
                             f"Write the key as the one meant, then: python fractal.py build")
        if not hits:
            hint = ""
            if key in cards:                                           # a card id, written as open prints it: not a name
                hint = f" ({key!r} is the card id of the name {unident(key)!r}: write the name)"
            elif ident(key + "/") in cards:
                hint = f" (a folder's card id ends with /: did you mean {key + '/'!r}?)"
            warnings.append(f"kept words for {key!r} match no card, so no card shows them{hint}")

    kin = beside(repo)                                                 # this workspace's own name, never a fixed one
    gist = (f"cross repo map: {repo.name} (this repo) and the repos beside it: {', '.join(kin)}" if kin
            else f"cross repo map: {repo.name} (this repo); no repo beside it")
    cards[CROSS] = ["repo", ".", cut([f"@ {CROSS}  repo  the repos side by side", f"= {gist}",
                                      f"~ {repo.name}: this checkout" + ("; start at CLAUDE.md" if (repo / "CLAUDE.md").is_file() else "")]
                                     + [f"~ {name}: ../{name}" + ("; start at its CLAUDE.md" if (repo.parent / name / "CLAUDE.md").is_file() else "")
                                        for name in kin])]
    terms.extend((w, CROSS) for w in set(words(CROSS) + words(gist)))

    out = repo / OUT
    out.parent.mkdir(parents=True, exist_ok=True)
    # A build that was stopped, or whose swap below was refused, leaves its file for ever: 42 MB and a journal in brain's
    # graphify-out on the PC, 2026-12-31. One older than STUCK is no running build's (the rule BUSY goes by), so it goes.
    for left in out.parent.glob(f"{out.name}.*.new*"):
        try:
            if abs(time.time() - left.stat().st_mtime) > STUCK:
                left.unlink()
        except OSError:
            pass
    fresh = out.with_name(f"{out.name}.{os.getpid()}-{time.time_ns()}.new")   # one file per build: two builds never unlink each other's
    db = sqlite3.connect(fresh)
    db.executescript("create table cards(n integer primary key, id text unique, kind text, parent text, text text);"
                     "create table terms(term text, n integer, primary key(term, n)) without rowid;"
                     "create table meta(k text primary key, v text);"
                     "create table openings(term text, n integer, w real, primary key(term, n)) without rowid;"
                     "create table refs(src text, dst text, ident text, n integer);")
    number = {cid: i for i, cid in enumerate(cards)}
    db.executemany("insert into cards values(?,?,?,?,?)", [(number[cid], cid, *row) for cid, row in cards.items()])
    db.executemany("insert or ignore into terms values(?,?)", [(w, number[cid]) for w, cid in terms])
    db.executemany("insert into openings values(?,?,?)", opening_rows(repo, number, cards))
    info = {"inputs_fingerprint": fingerprint, "commit": graph.get("built_at_commit", ""), "cards": str(len(cards)),
            "files": str(len(files)), "built": time.strftime("%Y-%m-%d %H:%M"), "seconds": f"{time.time() - started:.1f}",
            "warnings": "\n".join(plain(w) for w in warnings)}     # what was left out or matched nothing: said by build and by the hook
    db.executemany("insert into refs values(?,?,?,?)", [(*key, n) for key, n in refs.items()])
    db.executemany("insert into meta values(?,?)", info.items())
    db.commit()
    checked = db.execute("pragma quick_check").fetchone()[0]     # the build checks its own output before it is published
    db.close()
    if checked != "ok":
        fresh.unlink(missing_ok=True)
        raise SystemExit(f"fractal: the cards built from {GRAPH} failed their own check ({checked}); nothing was written")
    with fresh.open("ab") as handle:                         # the seal goes last, inside the one file, so one swap publishes both
        handle.write(seal(fresh.read_bytes()))
    for attempt in range(20):                                # a reader never sees a half-written index;
        try:                                                 # on Windows the swap waits for a reader to close
            os.replace(fresh, out)
            break
        except PermissionError:
            time.sleep(0.25)
    else:
        raise SystemExit(f"fractal: {out} is held open by another program; the new cards are in {fresh.name}")
    return info


SEAL = b"FRACTAL-SHA256 "
SEAL_SIZE = len(SEAL) + 64 + 1                           # the seal: a line of this many bytes at the very end of the file


def seal(body: bytes) -> bytes:
    """The last line of a cards file: the sha256 of every byte before it. SQLite ignores bytes after its last page."""
    return SEAL + hashlib.sha256(body).hexdigest().encode("ascii") + b"\n"


def sealed(data: bytes) -> bool:
    """True when `data` is a cards file as build wrote it: its seal matches every byte before the seal."""
    if len(data) <= SEAL_SIZE:
        return False
    body, tail = data[:-SEAL_SIZE], data[-SEAL_SIZE:]
    return tail == seal(body)


CROSS = "cross-repo-sibling"      # one card naming this workspace and the repos beside it (built, never fixed)
KIN = 12                          # most sibling repos the card names


def beside(repo: Path) -> list:
    """The git checkouts in the folder above this one, by name. Read at build time, so in brain the card says brain is
    this repo (2026-12-31: a fixed card told brain sessions they were in GithubMaster)."""
    def checkout(one: Path) -> bool:          # one folder that cannot be read (C:/System Volume Information on the PC,
        try:                                  # where GithubMaster sits at the drive root) skips only itself
            return one.is_dir() and one.resolve() != repo.resolve() and (one / ".git").exists()
        except OSError:
            return False
    try:
        return sorted(one.name for one in repo.resolve().parent.iterdir() if checkout(one))[:KIN]
    except OSError:
        return []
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
    """A symbol's id: its file's card id, `#`, the name, `@`, the line. The name is escaped, so its # cannot be taken for
    the separator, and the line has no @, so the last @ ends the name whatever the name holds."""
    name = ident(" ".join(str(n.get("label") or n["id"]).split())[:80])
    loc = ident(str(n.get("source_location", ""))).replace("@", "%40")
    return f"{path}#{name}@{loc}"


def symbol_tail(cid: str, kind: str) -> str:
    """The name a card is known by, lower-cased, for matching a query word: a symbol's name sits between its # and its
    last @, so a name with @ or / in it is still whole."""
    if kind == "symbol":
        return cid.split("#", 1)[1].rsplit("@", 1)[0].lower()
    return name_of(cid).lower()


SAYS, VAULT = ".claude/fractal-says.json", "fractal-vault"


def no_repeats(pairs) -> dict:
    """json object_pairs_hook: a key written twice is refused, not the first or last one kept without a word."""
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"the key {key!r} is written twice")
        out[key] = value
    return out


def says_in(notes: dict) -> tuple:
    """(kept, warnings): what Max wrote about a card, from the notes read for this build (never a second read of the disk).
    The kept file is one JSON object; a vault note counts only through its frontmatter (the --- block at the top), and its
    `say:` wins over the kept file. Two spellings of one key, or two notes for one card, fail the build with the reason:
    one of Max's words is never dropped without a word (round-7 breaks). The keys are the text as written, not yet matched
    to a card: build matches them (see aliases)."""
    kept, from_note, warnings = {}, {}, []
    for name, body in notes.items():
        if isinstance(body, OSError):
            raise body                           # an unreadable note fails the build, loudly, through autobuild
        if not body:
            continue
        if name == SAYS:                         # a typo here fails the build with the reason: never a card without Max's words, silently
            fix = f"Fix {SAYS}, then: python fractal.py build"
            text = note_text(body)
            if text is None:
                raise SystemExit(f"fractal: {SAYS} is neither UTF-8 nor UTF-16 text (with its byte order mark). "
                                 f"Save it as UTF-8, then: python fractal.py build")
            try:
                words_by_card = json.loads(text, object_pairs_hook=no_repeats)
            except ValueError as error:
                raise SystemExit(f"fractal: {SAYS} is not valid JSON ({error}). {fix}")
            if not isinstance(words_by_card, dict):
                raise SystemExit(f"fractal: {SAYS} must be one JSON object of card id to words. {fix}")
            for k, v in words_by_card.items():
                if not isinstance(v, str):
                    raise SystemExit(f"fractal: {SAYS} gives {k!r} a value that is not text (null, a number or a list). {fix}")
                if not valid_text([k, v]):
                    raise SystemExit(f"fractal: {SAYS} has text that is not valid UTF-8 ({ascii(k)}). {fix}")
            spelled = {}
            for k, v in words_by_card.items():           # a key with a stray space still names its card; two spellings of one key do not
                key = nfc(k).strip()
                if key in spelled:
                    raise SystemExit(f"fractal: {SAYS} gives {spelled[key]!r} and {k!r} words for the same card ({key!r}); "
                                     f"keep one. {fix}")
                spelled[key] = k
                kept[key] = nfc(v)
            continue
        # the frontmatter is the lines between the --- at the top and the next --- line; prose after it, or a note with
        # no frontmatter at all, is never read for card: or say: (round-7 break: prose lines began "card:" and "say:")
        text = note_text(body)
        if text is None or "\x00" in text:           # not UTF-8 or UTF-16 text (UTF-16 without its byte order mark has NULs)
            warnings.append(f"{name} is not UTF-8 or UTF-16 (with its byte order mark) text, so its card: and say: are not read")
            continue
        text = text.replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff")
        lines = text.split("\n")
        if lines[0].strip() != "---":
            continue
        close = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
        if close is None:
            warnings.append(f"{name} opens a frontmatter block (---) that never closes, so its card: and say: are not read")
            continue
        head = "\n".join(lines[1:close])
        card_id = re.search(r"^card: (.+)$", head, re.M)
        say = re.search(r"^say: (.*)$", head, re.M)
        if (card_id is None or say is None) and re.search(r"^[ \t]*(card|cards|say)[ \t]*:", head, re.M | re.I):
            warnings.append(f"{name} has a card: or say: line that is not spelled exactly 'card: ID' and 'say: WORDS' "
                            "(lower case, one space after the colon, both lines), so its words are not read")
        if card_id and say is not None:
            key = nfc(card_id.group(1).strip().strip('"'))
            words = nfc(say.group(1).strip().strip('"'))
            if not words:
                continue
            if key in from_note:                 # two notes for one card: which words? Said, not dropped
                raise SystemExit(f"fractal: {from_note[key]} and {name} both say what card {key!r} holds; keep one of them, "
                                 "then: python fractal.py build")
            from_note[key] = name
            kept[key] = words
    return {k: v for k, v in kept.items() if v}, warnings


def says(repo: Path) -> dict:
    """What Max wrote about a card, by the key it was written under: `say:` in a vault note's frontmatter, then the kept
    file. The public form other pieces call with a repo folder (fractal.obsidian, route.card); build uses says_in on the
    bytes it already read. A note problem is raised as SystemExit, as before."""
    return says_in(read_inputs(repo)[1])[0]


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
    """The card beside `folder`, or beside the nearest folder above it, that holds `other`: the tie points one step
    out, not at a far leaf."""
    up = parent_of(folder) if folder != "." else "."
    while up != "." and not other.startswith(up):
        up = parent_of(up)
    inside = "" if up == "." else up
    head = other[len(inside):].split("/", 1)
    return inside + head[0] + ("/" if len(head) == 2 else "")


def first_line_gist(cards: dict, topics: dict, cid: str) -> str:
    if cid in cards:
        return cards[cid][2].split("\n", 2)[1][2:]
    return gist_of(topics.get(cid, Counter()), 3)


def cut(lines: list[str]) -> str:
    """Hold the card to CAP bytes: ties go first, then the last children, never the three head lines. No line is clipped:
    an id clipped on a card is an id `open` cannot find, so a long path costs bytes on its card, never a wrong answer.
    Free text is already clipped where it is written (gists, child gists)."""
    while len("\n".join(lines).encode()) > CAP and len(lines) > 3:
        lines.pop()
    return "\n".join(lines)


def discover(start) -> "Path | None":
    """The folder whose cards answer for `start`, or None. That is `start` itself when it holds graph.json or the cards;
    otherwise the nearest folder above it that holds them AND owns `start` (see `owns`). A session that has cd'ed into
    src/ of its repo asks for the repo's cards without naming the root, and they are at the root (round-4 break). But a
    new project with no graph of its own, inside a folder that has one, is not part of that repo: its session must not
    be answered from the enclosing repo's cards, and no build may start there (round-5 break)."""
    here = Path(start).resolve()
    if (here / GRAPH).is_file() or (here / OUT).is_file():
        return here
    for folder in here.parents:
        if ((folder / GRAPH).is_file() or (folder / OUT).is_file()) and owns(folder, here):
            return folder
    return None


def indexed_paths(folder: Path) -> set:
    """The files the cards of `folder` list: the source files in its graph.json, else the file cards of its cards file."""
    graph_file = folder / GRAPH
    if graph_file.is_file():
        try:
            graph = json.loads(graph_file.read_bytes().decode("utf-8-sig", "surrogateescape"))
        except (OSError, ValueError):
            return set()
        listed = graph.get("nodes") if isinstance(graph, dict) else None
        return {ident(posix_path(nfc(n["source_file"]))) for n in (listed if isinstance(listed, list) else [])
                if isinstance(n, dict) and isinstance(n.get("source_file"), str)}
    db = connect(folder)
    if db is None:
        return set()
    try:
        return {row[0] for row in db.execute("select id from cards where kind='file'")}
    finally:
        db.close()


def owns(folder: Path, here: Path, limit: int = 5000) -> bool:
    """True when the cards of `folder` describe `here`: a file under `here` is one they list, or `here` holds no file at
    all yet (an empty src/ inside the repo). A folder with files of its own that the cards do not list is a project of
    its own, and the enclosing repo's cards must not answer for it. Reads at most `limit` entries of the tree."""
    listed, own, seen = indexed_paths(folder), 0, 0
    for root, dirs, files in os.walk(here):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        for name in files:
            if ident(nfc(Path(root, name).relative_to(folder).as_posix())) in listed:
                return True
            own += 1
        seen += len(dirs) + len(files)
        if seen >= limit:
            break
    return own == 0


def connect(repo: Path):
    """The open index, or None when there is none or it is not the file build wrote. Every open checks the cards file
    against the sha256 sealed at its end when it was built: a file cut short or torn mid-write keeps its meta row, and a
    zero-filled tail passes sqlite's own structure check, so neither can be trusted by content alone."""
    path = Path(repo).resolve() / OUT
    if not path.is_file():
        return None
    try:
        if not sealed(path.read_bytes()):
            return None
        db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    except (OSError, sqlite3.Error):
        return None
    try:
        tables = db.execute("select count(*) from sqlite_master where type='table' and name in ('cards','terms','meta')").fetchone()
        if tables[0] == 3:
            return db
    except sqlite3.DatabaseError:
        pass
    db.close()
    return None


class Damaged(Exception):
    """The cards open and pass their structure check, but a row a query needs is not there."""


def indexed_fingerprint(db) -> str:
    """The inputs fingerprint the index was built from, or '' when it does not say (an index from an older build)."""
    row = db.execute("select v from meta where k='inputs_fingerprint'").fetchone()
    return row[0] if row else ""


def current_index(repo: Path):
    """The open index, only if it was built from the graph.json and notes on disk now, byte for byte. Anything else is None."""
    db = connect(repo)
    if db and indexed_fingerprint(db) == inputs_now(repo):
        return db
    if db:
        db.close()
    return None


def explain(error: BaseException) -> str:
    """The one line a failed build prints: the reason as written, or the error named in one line."""
    return plain(error) if isinstance(error, SystemExit) else plain(f"fractal: could not build the cards from {GRAPH}: {error}")


def record(repo: Path, text: str) -> None:
    """Write the outcome of the last build to LOG: its reason, or nothing when it built. Never raises: a log that cannot
    be written is said by the hook at the next start, and a build must not fail because of its log."""
    path = repo / LOG
    if path.parent.is_dir():
        try:
            path.write_text(plain(text), encoding="utf-8")
        except OSError:
            pass


def built(repo: Path) -> dict:
    """build(), with its outcome recorded in LOG: a success clears the last failure (round-5 break: a fixed graph and a
    manual find left the old error for the next session to report), a failure keeps its reason for the next session."""
    try:
        info = build(repo)
    except (Exception, SystemExit) as error:
        record(repo, explain(error) + "\n")
        raise
    record(repo, "")
    return info


def autobuild(repo: Path, why: str = "no cards yet"):
    """Build the cards now, once: a fresh checkout, a damaged index, or cards not built from the graph on disk. Returns
    the open index, or None when the build failed; the reason is printed either way, so no caller answers from an old index."""
    try:
        info = built(repo)
    except (Exception, SystemExit) as error:               # a broken graph costs the message, not a traceback
        print(explain(error), file=sys.stderr)
        return None
    print(f"fractal: built {info['cards']} cards from {GRAPH} in {info['seconds']} s ({why})", file=sys.stderr)
    for line in info["warnings"].splitlines():
        print(f"fractal: {line}", file=sys.stderr)
    return connect(repo)


def lookup(db, cid: str):
    """The text of one card: the exact id, else the shortest id that holds the text (a partial name). None when no card
    matches, so a caller can fail loudly instead of printing some other card."""
    row = db.execute("select text from cards where id=?", (cid,)).fetchone()
    if row:
        return row[0]
    if cid in (".", "") or not cid.strip("/"):     # the root is never a partial name: a miss on "." is a miss
        return None
    like = db.execute("select text from cards where id like ? escape '\\' order by length(id) limit 2",
                      ("%" + like_escaped(cid.strip("/")) + "%",)).fetchall()
    return like[0][0] if like else None


def card(db, cid: str) -> str:
    text = lookup(db, cid)
    return text if text is not None else f"no card `{cid}`. Try: find \"{unident(name_of(cid))}\""


def find(db, query: str, budget: int = 1500) -> str:
    """Every scale at once: folders, groups, files and symbols compete, the rarest words count most.
    A file outranks its own symbols when both match, so the answer starts at the highest card that fits.
    A file also scores by how it opens, so a question in plain words reaches a tool whose name says nothing."""
    total = db.execute("select v from meta where k='cards'").fetchone()
    total = int(total[0]) if total else 1
    score, asked = Counter(), {*words(query), *query.lower().split(), *scripted(query)}
    asked = asked - ASKING or asked
    for term in sorted(asked):                   # sorted: which 300 candidates survive the cut must not depend on the hash seed
        hits = [r[0] for r in db.execute("select n from terms where term=?", (term,))]
        if not hits:
            hits = [r[0] for r in db.execute("select n from terms where term like ? escape '\\' limit 400",
                                             (like_escaped(term) + "%",))]
        for cid in hits:
            score[cid] += 1.0 + (total / (1 + len(hits))) ** 0.5 / 10
    for term in sorted(set(stems(query))):
        for n, w in db.execute("select n, w from openings where term=?", (term,)):
            score[n] += w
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
        row = db.execute("select id, kind, text from cards where n=?", (cid,)).fetchone()
        if row is None:
            raise Damaged(f"a term names card {cid}, which is not in the index")
        cid, kind, text = row
        low = LAYOUT_LOW * (kind == "file" and "  file  0 syms" in text.split("\n", 2)[0])   # a layout card (no graph node)
        full = value + rank.get(kind, 0) - low + (0.6 if re.split(r"[.(]", symbol_tail(cid, kind))[0] in asked else 0)
        rows.append((-full, len(cid), cid, kind, text.split("\n", 2)[1][2:]))
    exact = [r for r in rows if r[3] == "symbol" and re.split(r"[.(]", symbol_tail(r[2], r[3]))[0] in asked]
    if len(exact) == 1 and len(set(stems(query))) < 3:       # the one symbol asked for: its card, and two more lines. In a
        # longer question (`guard times out on a long command`) the one symbol named times() is luck: every scale answers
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
    if len(out) > 1:
        return "\n".join(out)
    said = warnings_of(db).splitlines()[:3]              # a note the index could not read is named here, not only at a build
    return "\n".join([f"find: {query}", "nothing. The index holds names and how files open, not all their text: try a symbol or folder name, or grep.",
                      *(f"(fractal: {line})" for line in said)])


LAYOUT_LOW = 0.15      # a layout card (a file graphify has no node for) ranks below a graph card of the same score
TOP = 8      # a where-is answer counts when its file is in the first TOP lines find prints (a session reads that far)


def commits(repo: Path) -> str:
    """The repo's commits as commit_questions reads them: \\x01, the subject, then the files it touched, one to a line."""
    return subprocess.run(["git", "-C", str(repo), "-c", "core.quotePath=false", "log", "--no-merges", "--name-only", "--format=%x01%s"],
                          capture_output=True, text=True, encoding="utf-8", errors="replace").stdout


def commit_questions(log: str, db) -> str:
    """An exam nobody had to write: each small commit's subject is the question, a file it touched and that has a card is the
    answer (`words<TAB>file|file`). Pages every commit touches (a README, a handoff) are no answer. Newest first."""
    cards = {row[0] for row in db.execute("select id from cards where kind='file'")}
    asked = {}
    for commit in log.split("\x01")[1:]:
        subject, *paths = [line for line in commit.split("\n") if line]
        subject = re.sub(r"\(#\d+\)|^[\w ()-]{1,25}: ", "", subject).replace("\t", " ").strip()     # `fix(kit): ` names the answer
        paths = [ident(p) for p in paths if not re.search(r"readme|handoff|session", p, re.I)]
        known = [p for p in paths if p in cards]
        if known and len(paths) < 5 and len(subject.split()) > 3:
            asked.setdefault(subject, "|".join(known))
    return "".join(f"{subject}\t{paths}\n" for subject, paths in asked.items())


def exam(db, questions: "Path | str", part: str = "", by: str = "find") -> tuple[int, int, list[str]]:
    """Ask each `words<TAB>file` line of `questions` (a file, or its text); right when the file's card (any, of a|b), or one of its symbols, is in the
    first TOP lines. part "dev" keeps the 1st, 3rd, ... question, "held" the 2nd, 4th, ...: tune on dev, report held.
    by "rank" asks rank_map (budget 4096 tokens, so the cut is TOP lines, as for find) instead of find."""
    text = questions if isinstance(questions, str) else questions.read_text(encoding="utf-8")
    ask = (lambda q: rank_map(db, q, 4096)) if by == "rank" else (lambda q: find(db, q))
    asked = [line.split("\t") for line in text.splitlines() if "\t" in line and not line.startswith("#")]
    asked = asked[{"dev": 0, "held": 1}.get(part, 0)::2 if part in ("dev", "held") else 1]
    right, missed = 0, []
    for words_, path in asked:
        shown = {part.removeprefix("= ").split("  ", 1)[-1].split("#")[0].strip()
                 for line in ask(words_).splitlines()[1:TOP + 1] for part in line.split("\t")[:1] + line.split("\t")[2:]}
        if shown & set(path.strip().split("|")):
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
LOG = "graphify-out/fractal-build.log"   # what the last background build wrote to stderr: empty when it built
BUSY = "graphify-out/.fractal-building"  # the mark of the background build under way: `<process id> <word>`, the word its build's alone
STUCK = 1800                             # seconds after which a mark is taken over even if its process still runs (a build
                                         # that hangs; or one that was killed, its id since given to another process)
MARK = "FRACTAL_BUILD_MARK"              # the variable start_rebuild gives the build it starts: the word in its mark


def warnings_of(db) -> str:
    """What the last build left out or could not match, one line each (see build): '' when nothing was."""
    row = db.execute("select v from meta where k='warnings'").fetchone()
    return row[0] if row else ""


def last_build_error(repo: Path) -> str:
    """The last line the last background build wrote to LOG, or '' when it built (or has not run). The hook reads it so a
    build that fails every session says so every session, instead of 'in a minute' for ever (the round-4 break)."""
    try:
        lines = (repo / LOG).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return ""
    return next((line.strip() for line in reversed(lines) if line.strip()), "")


def running(pid: int) -> bool:
    """Whether a process with this id runs; unsure counts as running. Never signals it: os.kill on Windows would end it."""
    if not 0 < pid < 2 ** 31:                                    # an id no process has (and one the calls below refuse)
        return False
    if os.name == "nt":
        import ctypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.restype = ctypes.c_void_p
        handle = kernel.OpenProcess(0x1000, False, pid)         # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return ctypes.get_last_error() == 5                  # access denied: it is there, another user's
        code = ctypes.c_ulong()
        answered = kernel.GetExitCodeProcess(ctypes.c_void_p(handle), ctypes.byref(code))
        kernel.CloseHandle(ctypes.c_void_p(handle))
        return not answered or code.value == 259                 # 259: still active
    try:
        if Path(f"/proc/{pid}/stat").read_text(encoding="utf-8", errors="replace").rsplit(")", 1)[-1].split()[0] == "Z":
            return False                                         # Linux: ended, and nobody has asked how
    except (OSError, IndexError):
        pass
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        return True
    return True


def patient(act, *args, **more):
    """`act(...)`, tried three times 0.05 s apart while it is refused: on Windows a file another process has open this
    instant (a second start reading the mark, a scanner) cannot be removed or opened for writing."""
    for last in (False, False, True):
        try:
            return act(*args, **more)
        except PermissionError:
            if last:
                raise
            time.sleep(0.05)


def marked(busy: Path) -> tuple:
    """(process id, word) as the mark holds them; (0, '') when it cannot be read or holds neither yet."""
    try:
        pid, word = busy.read_text(encoding="utf-8", errors="replace").split()[:2]
        return int(pid), word
    except (OSError, ValueError):
        return 0, ""


def release(repo: Path, word: str) -> None:
    """The background build takes its mark away when it ends: its own (the word says so), never another build's."""
    busy = Path(repo) / BUSY
    for _ in range(20):
        try:
            if busy.is_symlink() or marked(busy)[1] != word:
                return
            busy.unlink()
            return
        except FileNotFoundError:
            return
        except PermissionError:                             # Windows: the start that began this build still holds it open
            time.sleep(0.05)
        except OSError:
            return


def start_rebuild(repo: Path) -> str:
    """Start the background build of the cards, unless one is under way. Returns '' when it started or one is under way,
    else the one line of why it could not: the session is told that, with the cards it has, instead of no output at all
    (round-5 break: a log that could not be opened made the hook exit 0 with nothing). The build writes its own outcome
    to LOG, so the log is only tested here.
    One background build at a time (2026-12-31): every start, resume and compaction that found the cards stale started a
    build of its own, with nothing to say one was running. Five at once over brain's 27,000 files, 400 MB each, did not
    end on a 4 GB PC. graph_fresh.py learned the same of graphify's rebuilds on 2026-12-08 and holds a lock; BUSY is
    this one's. It names its build's process, so a build that was killed holds nobody off, and only that build takes it
    away, so a find that builds for itself and ends first leaves it. A start with no cards at all, and find, open and
    root, still build for themselves, mark or no mark: they answer from what they built."""
    try:
        with (repo / LOG).open("a", encoding="utf-8"):      # append: nothing is erased before the build has its say
            pass
    except OSError as error:
        return f"{LOG} cannot be written ({error.strerror or error})"
    busy = repo / BUSY
    try:
        seen = os.lstat(busy)                               # one look: a mark taken away between two looks is no problem
    except OSError:
        seen = None                                         # no mark: no background build is under way
    if seen is not None:
        if not stat.S_ISREG(seen.st_mode):
            return f"{BUSY} is not a file, so a build cannot say it is under way (remove it)"
        was, age = marked(busy), abs(time.time() - seen.st_mtime)      # abs: a mark dated ahead (a clock set back) ages too
        if age < STUCK and (running(was[0]) or (not was[0] and age < 5)):   # no id yet: the start that made it is writing it
            return ""                                       # one is under way: this start starts no second one
        if marked(busy) != was:                             # another start took the dead mark over while this one looked
            return ""
        try:
            patient(busy.unlink, missing_ok=True)           # its build was killed, or has run past STUCK: taken over
        except OSError as error:
            return f"{BUSY} cannot be removed ({error.strerror or error})"
    word = f"{os.getpid()}-{time.time_ns()}"
    for again in (True, True, False):
        try:
            handle = os.open(busy, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except FileExistsError:
            return ""                                       # another start took it this instant
        except PermissionError as error:                    # Windows says this while a build that just ended deletes
            if os.path.lexists(busy):                       # the mark that is there
                return ""
            if not again:
                return f"{BUSY} cannot be written ({error.strerror or error})"
            time.sleep(0.05)
        except OSError as error:
            return f"{BUSY} cannot be written ({error.strerror or error})"
    with os.fdopen(handle, "w", encoding="utf-8") as mark:
        mark.write(f"{os.getpid():>10} {word}\n")          # this start's own id, until the build has one
    # never with DETACHED_PROCESS, which voids it: each git the build runs then opens its own window (Windows)
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        build_ = subprocess.Popen([sys.executable, "-S", "-B", str(Path(__file__).resolve()), "build", str(repo)], creationflags=flags,
                                  stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True,
                                  env={**os.environ, MARK: word})
    except OSError as error:
        busy.unlink(missing_ok=True)
        return f"the build did not start ({error.strerror or error})"
    if marked(busy)[1] != word:                             # the build has ended and taken its mark away, or another
        return ""                                           # start took the mark over: it is not this start's to write
    try:                                                    # the mark names its build now: written over in place, the
        handle = patient(os.open, busy, os.O_WRONLY)        # same length, so no reader meets a mark with no word; and
        with os.fdopen(handle, "w", encoding="utf-8") as mark:   # never made anew
            mark.write(f"{build_.pid:>10} {word}\n")
    except OSError:
        pass
    return ""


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
    it gets one line instead, and if the cards have gone stale since, that line says the card is out of date and
    names the command for the current one: bench 2026-11-25, 6-step lean-long sessions, the card came again at every resume,
    2.6k of the 6k bytes all start hooks said per session. With one line instead, lean-long, 4 runs each:
    haiku -6% tokens -8% $, sonnet -9% tokens -12% $ (workshop/research/2026-11-25_harness-stacking). That the
    first card is still there was checked live: a code only a startup hook printed was quoted after --resume, 3/3.
    /clear and a compaction drop it, so those (and a resume of a session never shown it) get it whole.
    A subagent's start (GHM_SUBAGENT=1, set by subagent_start.py) is told the card but starts no rebuild: the
    session's own start does that."""
    raw = sys.stdin.buffer.read() if sys.stdin is not None else b""     # Claude Code writes UTF-8 whatever the locale is
    try:
        told = json.loads(raw.decode("utf-8-sig", "replace") or "{}")
    except ValueError:
        told = {}
    told = told if isinstance(told, dict) else {}
    under = os.environ.get("GHM_SUBAGENT") == "1"
    here = Path(__file__).resolve()                          # the copy that runs: .claude/hooks/ or GithubMaster's own
    guess = Path(told.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or ".").resolve()
    if told.get("source") not in ("resume", "fork"):         # they print one line, so they have no graph to wait for
        try:                                                 # wait for graph_fresh.py as graph_map.py does: start hooks
            sys.path[:0] = [str(here.parent), str(here.parents[2] / "graphify" / "graphify.base")]   # run at once, and
            import graph_fresh                               # a fresh clone has no graph.json until it has built one
            if graph_fresh.aim({"cwd": str(guess)}).resolve() == guess:
                graph_fresh.keep()                           # its own hook prints what happened; here it only has to end
        except Exception:
            pass
    found = [discover(Path(p)) for p in (os.environ.get("CLAUDE_PROJECT_DIR"), told.get("cwd")) if p]
    repo = next((f for f in found if f), None)               # the project's root, from its folder or any folder under it
    if repo is None or not (repo / GRAPH).is_file():
        return 0                                             # no graph, nothing to say, no tokens spent
    source, db = repo / GRAPH, connect(repo)
    if not db:                                               # the first build took 0.3 s over 753 files (GithubMaster,
        try:                                                 # 2026-11-28): built now, the first session gets its card,
            build(repo)                                      # where "in a minute" left it with none
            db = connect(repo)
        except Exception:
            db = None
    seen = indexed_fingerprint(db) if db else ""
    stale = seen != inputs_now(repo)
    failed = last_build_error(repo)                          # what the previous build said before it failed, if it failed
    problem = start_rebuild(repo) if stale and not under else ""   # "" when a background build started or one is under way, else why it could not
    # a session started at the repo's root gets the short relative path (the start text is counted in bytes); one
    # started in a subfolder, or a copy outside the repo, gets the whole path: the relative one was "can't open file" there
    at_root = Path(told.get("cwd") or repo).resolve() == repo
    me = here.relative_to(repo).as_posix() if at_root and here.is_relative_to(repo) else f'"{here.as_posix()}"'
    told_file, sid = repo / TOLD, str(told.get("session_id") or "")
    shown, told_problem = [], ""
    try:
        shown = told_file.read_text(encoding="utf-8").split() if told_file.is_file() else []
    except (OSError, ValueError) as error:                   # an unreadable record: the card is shown in full, and the session is told
        told_problem = f"{TOLD} cannot be read ({error.strerror or error})"
    if db and sid and told.get("source") == "resume" and sid in shown:
        if not stale:
            print(f"(card index: the root card above still holds; `python {me} find \"<words>\"` for folders and files)")
            return 0
        # the card in context was built before graph.json, a note or fractal.py changed (round-8 break: this line said it
        # still held, and the session kept the old tree). Say so, and point at the command that rebuilds and answers now.
        status = f"not being rebuilt: {problem}" if problem else "a rebuild is under way"
        print(f"(card index: the root card above is OUT OF DATE: graph.json, a note of Max's or fractal.py changed since it "
              f"was shown, so it lists what was there before; {status}. Run `python {me} root` for the current root card "
              f"before relying on it, and `python {me} find \"<words>\"` for anything new.)"
              + (f"\n(the last rebuild failed: {failed})" if failed else ""))
        return 0
    if db and sid and sid not in shown:
        try:
            told_file.write_text("\n".join((shown + [sid])[-50:]) + "\n", encoding="utf-8")
        except OSError as error:                             # failing to remember that it was told must not lose the card (round-6 break)
            told_problem = told_problem or f"{TOLD} cannot be written ({error.strerror or error})"
    if db:
        if not stale or under:
            note = ""
        elif problem:
            note = f"\n(cards are stale and not being rebuilt: {problem})"
        else:
            note = "\n(cards are being rebuilt from a newer graph or note)"
        if told_problem:
            note += f"\n(fractal: {told_problem}, so this card is shown in full at every start)"
        said = warnings_of(db).splitlines()
        notes_said = "".join(f"\n(fractal: {line})" for line in said[:3]) + (f"\n(fractal: and {len(said) - 3} more)" if len(said) > 3 else "")
        full = os.environ.get("GHM_START") == "full"            # the bench's other arm: the start as it was before
        print((card(db, ".") if full else at_start(card(db, "."))) + note
              + (f"\n(the last rebuild failed: {failed})" if failed and stale else "")
              + "\n" + helped(repo).format(me=me) + notes_said)
    elif problem:
        print(f"fractal: the cards could not be built: {problem}\n"
              f"(fix that, or run `python {me} build` to see the whole reason)")
    elif failed:
        print(f"fractal: the cards could not be built: {failed}\n"
              f"(a new build started; fix {GRAPH} or run `python {me} build` to see the whole reason)")
    else:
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
    kin = tmp.parent / f"{tmp.name}-kin"                               # a checkout beside this one
    (kin / ".git").mkdir(parents=True)
    locked = tmp.parent / f"{tmp.name}-locked"                         # and a folder that cannot be read (PermissionError)
    locked.mkdir()
    real_exists = Path.exists
    Path.exists = lambda self, *a, **k: (_ for _ in ()).throw(PermissionError(13, "denied")) if locked in self.parents else real_exists(self, *a, **k)
    try:
        build(tmp)
    finally:
        Path.exists = real_exists
        (kin / ".git").rmdir()
        kin.rmdir()
        locked.rmdir()
    db = connect(tmp)
    top = "\n".join(find(db, "doctor examines").splitlines()[1:TOP + 1])
    kit = [line for line in find(db, "kit").splitlines() if line.startswith("fil")]
    (tmp / "q.txt").write_text("kit\tloadout/kits/kit.py\nkit\t.claude/hooks/kit.py\ndoctor examines\ttools/doctorGHM.py\n", encoding="utf-8")
    right = exam(db, tmp / "q.txt")[0]
    cross_ok = find(db, "cross repo").splitlines()[1]
    card = (db.execute("select text from cards where id=?", (CROSS,)).fetchone() or [""])[0]
    db.close()
    return (["a file named for the word asked was not in the first lines"] * ("tools/doctorGHM.py" not in top)
            + ["a cross-repo question did not return the sibling-repos card first"] * (CROSS not in cross_ok)
            + [f"the sibling-repos card does not name this workspace as this repo: {card[:160]}"]
            * (f"{tmp.name} (this repo)" not in card or ("GithubMaster" in card and "GithubMaster" not in tmp.name))
            + [f"the sibling-repos card does not name the repo beside it: {card[:160]}"] * (f"~ {kin.name}: ../{kin.name}" not in card)
            + [f"two byte copies did not share one line: {kit}"] * (len(kit) != 1 or "\t= " not in kit[0])
            + [f"exam did not count a twin's path or the named file: {right}/3"] * (right != 3))


def docstring_topic_selftest(tmp: Path) -> list:
    """A community graphify named after a docstring is no topic on any card; one named after a note's heading is."""
    doc = "One command of a shell line as the shell reads it: its words"
    nodes = [{"id": "k", "label": "kit.py", "source_file": "hooks/kit.py"},
             {"id": "k_d", "label": doc, "file_type": "rationale", "source_file": "hooks/kit.py", "community_name": doc},
             {"id": "k_f", "label": "run_kit", "source_file": "hooks/kit.py", "_callable": True, "community_name": "Session hooks here"},
             {"id": "n", "label": "Session hooks here", "file_type": "document", "source_file": "notes/hooks.md", "community_name": "Session hooks here"}]
    links = [{"source": "k", "target": "k_d", "relation": "contains"}, {"source": "k", "target": "k_f", "relation": "contains"}]
    (tmp / "graphify-out").mkdir()
    (tmp / GRAPH).write_text(json.dumps({"nodes": nodes, "links": links}), encoding="utf-8")
    build(tmp)
    db = connect(tmp)
    cards = card(db, "hooks/") + card(db, ".") + card(db, "hooks/kit.py")
    db.close()
    return (["a docstring's community name rode on a card as a topic"] * ("[One command of a shell" in cards)
            + ["a note heading's community name was dropped as a topic"] * ("Session hooks here" not in cards))


def opening_selftest(tmp: Path) -> list:
    """A file is found by how it opens, in any ending of the word; asking words name nothing; the exam of commit subjects."""
    doc = {"odd.py": 'Which hooks fell silent when their tool was renamed.', "times.py": "Clock faces.", "slow.py": "A guard that is late on long commands."}
    for name, text in doc.items():
        (tmp / name).write_text(f'"""{text}"""\n', encoding="utf-8")
    nodes = [{"id": name, "label": name, "source_file": name} for name in doc]
    nodes += [{"id": f"t{i}", "label": label, "source_file": "times.py", "source_location": "L9", "_callable": True}
              for i, label in enumerate(["on", "times()", "twin()", "twin()", "dup()", "dup()"])]
    (tmp / "graphify-out").mkdir()
    (tmp / GRAPH).write_text(json.dumps({"nodes": nodes, "links": []}), encoding="utf-8")
    info = build(tmp)
    db = connect(tmp)
    first = lambda q: find(db, q).splitlines()[1]                          # noqa: E731
    bad = [f"`{q}` did not lead with {name}: {first(q)}" for q, name in (
        ("a tool renaming made it silent", "odd.py"), ("late when commands are long", "slow.py")) if name not in first(q)]
    bad += ["a long question was answered with the one symbol it names by luck"] * find(db, "guard times out on a long command").startswith("@")
    bad += ["the one symbol asked for by name lost its card"] * (not find(db, "times()").startswith("@ times.py#times()"))
    bad += ["names used twice in one file are not one warning"] * (info["warnings"].count("twice") != 1)
    log = "\x01wake: silent after a tool was renamed\n\nodd.py\nREADME.md\n\x01fix: too short\n\nodd.py\n\x01only a file with no card here\n\ngone.py\n"
    asked = commit_questions(log, db)
    bad += [f"a commit is not a question: {asked!r}"] * (asked != "silent after a tool was renamed\todd.py\n" or exam(db, asked)[:2] != (1, 1))
    db.close()
    return bad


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


def one_build_selftest(tmp: Path) -> list:
    """One background build at a time: a start that finds the cards stale while one runs starts no second one; the mark
    of a build that was killed, or has run past STUCK, is taken over at once; only the build a mark names takes it away,
    and it builds again when the graph changed under it; a mark that is not a file, or cannot be written or removed, is
    said and never taken for a build under way; a stopped build's half-written cards file is swept away when old."""
    import contextlib
    import io
    (tmp / "graphify-out").mkdir()
    busy, begun, bad = tmp / BUSY, [], []
    real_popen, real_open, real_unlink, real_built, real_running = subprocess.Popen, os.open, Path.unlink, built, running
    quiet = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    ended = real_popen([sys.executable, "-S", "-c", "pass"], stdin=subprocess.DEVNULL, **quiet)   # a process that has ended: a killed build's id
    ended.wait()
    # and one that runs, not this one. It waits on a pipe only this selftest holds, so it ends when the selftest does,
    # however that happens (a sync that stops the selftest at its limit must not be left a process holding its pipes)
    alive = real_popen([sys.executable, "-S", "-c", "import sys; sys.stdin.read()"], stdin=subprocess.PIPE, **quiet)

    class Build:                                             # stands for the build a start begins: counted, never run
        pid = alive.pid

        def __init__(self, *args, **more):
            begun.append((more.get("env") or {}).get(MARK, ""))

    def start(text=None, age=0.0):
        """(builds begun, what was said) by one start that meets this mark; None: the mark as the last start left it."""
        if text is not None:
            busy.write_text(text, encoding="utf-8")
        if age:
            os.utime(busy, (time.time() - age, time.time() - age))
        before, said = len(begun), start_rebuild(tmp)
        return len(begun) - before, said

    def refused(*args, **more):
        raise OSError(8, "Exec format error")

    def shut(path, flags, *more, **kw):                      # a graphify-out that takes no new file
        if Path(path) == busy and flags & os.O_CREAT:
            raise PermissionError(13, "Permission denied")
        return real_open(path, flags, *more, **kw)

    def raced(path, flags, *more, **kw):                     # another start made the mark, and Windows says "denied"
        if Path(path) == busy and flags & os.O_CREAT:
            busy.write_text(f"{os.getpid()} theirs\n", encoding="utf-8")
            raise PermissionError(13, "Permission denied")
        return real_open(path, flags, *more, **kw)

    def held(self, *args, **more):                           # a mark that cannot be removed
        if self == busy:
            raise PermissionError(13, "Permission denied")
        return real_unlink(self, *args, **more)

    refusals = []

    def held_twice(self, *args, **more):                     # Windows: another process has the mark open for a moment
        if self == busy and len(refusals) < 2:
            refusals.append(1)
            raise PermissionError(13, "Permission denied")
        return real_unlink(self, *args, **more)

    def shut_once(path, flags, *more, **kw):                 # Windows: a build that just ended is still deleting its mark
        if Path(path) == busy and flags & os.O_EXCL and not refusals:
            refusals.append(1)
            raise PermissionError(13, "Permission denied")
        return real_open(path, flags, *more, **kw)

    def gone(path, flags, *more, **kw):                      # the build ends, its mark with it, as its start opens the mark
        if Path(path) == busy and not flags & os.O_EXCL:
            real_unlink(busy)
        return real_open(path, flags, *more, **kw)

    class Ended(Build):                                      # a build that has ended, its mark gone, before its start goes on

        def __init__(self, *args, **more):
            Build.__init__(self, *args, **more)
            release(tmp, begun[-1])

    class Taken(Build):                                      # another start takes the mark over before this one goes on

        def __init__(self, *args, **more):
            Build.__init__(self, *args, **more)
            busy.write_text(f"{os.getpid():>10} theirs\n", encoding="utf-8")

    subprocess.Popen = Build
    try:
        three = [start() for _ in range(3)]
        bad += [f"three stale starts in a row began {sum(n for n, _ in three)} builds, wanted 1"] * (sum(n for n, _ in three) != 1)
        bad += [f"a start was told a problem where there was none: {three}"] * any(said for _, said in three)
        bad += [f"the mark does not name its build and the word given to it: {marked(busy)}, {begun}"] * (marked(busy) != (alive.pid, begun[0]) or not begun[0])
        bad += ["a build that was killed held the next one off: its mark names a process that is gone"] * (start(f"{ended.pid} w\n") != (1, ""))
        bad += ["a mark past STUCK whose process still runs was not taken over"] * (start(f"{os.getpid()} w\n", STUCK + 60) != (1, ""))
        bad += ["a mark dated ahead held every later build off"] * (start(f"{os.getpid()} w\n", -STUCK - 60) != (1, ""))
        bad += ["a mark being written this instant (no id yet) was taken over"] * (start("") != (0, ""))
        bad += ["a mark whose start died before it wrote an id held the next build off"] * (start("", 60) != (1, ""))
        bad += ["a mark that holds no id held the next build off"] * (start("not a mark\n", 60) != (1, ""))
        bad += ["a mark whose id no process can have stopped the start, or held the build off"] * (start("99999999999999999999 w\n") != (1, ""))
        busy.unlink()
        busy.mkdir()
        bad += ["a folder where the mark goes was taken for a build under way"] * (start()[0] != 0 or "not a file" not in start()[1])
        busy.rmdir()
        try:
            busy.symlink_to(tmp / "elsewhere")               # a link is never followed, and never written through
        except (OSError, NotImplementedError):               # Windows, without the right to make one
            pass
        else:
            n, said = start()
            bad += ["a link where the mark goes was taken for a build under way, or written through"] * (n != 0 or "not a file" not in said or (tmp / "elsewhere").exists())
            busy.unlink()
        os.open = shut
        n, said = start()
        bad += [f"a mark that cannot be written was not said, or a build began with no mark: {n}, {said!r}"] * (n != 0 or "cannot be written" not in said)
        os.open = raced
        bad += ["a start that lost the mark to another start began a build, or called it a problem"] * (start() != (0, ""))
        busy.unlink()
        os.open = shut_once
        took = start()
        bad += [f"a mark refused once, with none there, was not tried again: {took}"] * (took != (1, "") or len(refusals) != 1)
        refusals.clear()
        busy.unlink(missing_ok=True)
        os.open = gone
        took = start()
        bad += [f"a mark its build took away as the start opened it was made anew: {took}"] * (took != (1, "") or os.path.lexists(busy))
        os.open = real_open
        Path.unlink = held
        n, said = start(f"{ended.pid} w\n")
        bad += [f"a dead mark that cannot be removed was not said, or a build began beside it: {n}, {said!r}"] * (n != 0 or "cannot be removed" not in said)
        Path.unlink = held_twice
        took = start(f"{ended.pid} w\n")
        bad += [f"a dead mark another process held open for a moment was not taken over: {took}, {len(refusals)} refusals"] * (took != (1, "") or len(refusals) != 2)
        refusals.clear()
        busy.write_text(f"{os.getpid()} mine\n", encoding="utf-8")
        release(tmp, "mine")
        bad += [f"a build left its mark because its start still held it open for a moment: {len(refusals)} refusals"] * (busy.exists() or len(refusals) != 2)
        Path.unlink = real_unlink
        subprocess.Popen = Ended
        took = start()
        bad += [f"the mark of a build that had already ended was made anew: {took}"] * (took != (1, "") or os.path.lexists(busy))
        subprocess.Popen = Taken
        took = start()
        bad += [f"a start wrote its build's id into a mark another start had taken: {took}, {marked(busy)}"] * ((*took, marked(busy)) != (1, "", (os.getpid(), "theirs")))
        subprocess.Popen = Build
        globals()["running"] = lambda pid: bool(busy.write_text(f"{alive.pid} theirs\n", encoding="utf-8")) and False
        try:                                                 # while this start finds the build dead, another takes it over
            n, said = start(f"{ended.pid} w\n")
        finally:
            globals()["running"] = real_running
        bad += ["a start took away the mark another start had just made"] * ((n, said, marked(busy)) != (0, "", (alive.pid, "theirs")))
        busy.unlink()
        subprocess.Popen = refused
        said = start_rebuild(tmp)
        bad += ["a build that could not start was not said"] * ("did not start" not in said)
        bad += ["a build that could not start left its mark, so no later start could build"] * busy.exists()
    finally:
        subprocess.Popen, os.open, Path.unlink = real_popen, real_open, real_unlink
        alive.kill()
        alive.wait()
        alive.stdin.close()
    busy.write_text(f"{os.getpid()} mine\n", encoding="utf-8")
    release(tmp, "theirs")
    bad += ["a build took away a mark that names another build"] * (not busy.exists())
    release(tmp, "mine")
    bad += ["a build that ended left its own mark"] * busy.exists()

    def graph_of(*names):
        (tmp / GRAPH).write_text(json.dumps({"nodes": [{"id": n, "label": n, "source_file": n} for n in names], "links": []}), encoding="utf-8")

    def build_verb(word, change=0, mark="mine"):
        """(how often the build verb built, whether the cards are of the graph on disk), run as the background build of
        this word ('' = a build by hand) with this word in the mark; the graph changes under each of the first `change` builds."""
        fingerprints = []

        def counted(repo):
            info = real_built(repo)
            fingerprints.append(info["inputs_fingerprint"])
            if len(fingerprints) <= change:                  # a file lands in the graph while this build writes
                graph_of("a.py", f"b{len(fingerprints)}.py")
            return info
        busy.write_text(f"{os.getpid()} {mark}\n", encoding="utf-8")
        os.environ.pop(MARK, None)
        if word:
            os.environ[MARK] = word
        globals()["built"] = counted
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                main(["build", str(tmp)])
        finally:
            globals()["built"] = real_built
            os.environ.pop(MARK, None)
        return len(fingerprints), bool(fingerprints) and fingerprints[-1] == inputs_now(tmp)

    graph_of("a.py")
    bad += ["the background build built twice with nothing changed, or left its mark"] * (build_verb("mine") != (1, True) or busy.exists())
    bad += ["a graph that changed under the background build was left unbuilt, or its mark was left"] * (build_verb("mine", change=1) != (2, True) or busy.exists())
    graph_of("a.py")
    bad += ["a graph that changes under every build kept the background build building, or its mark was left"] * (build_verb("mine", change=9) != (3, False) or busy.exists())
    graph_of("a.py")
    bad += ["a build by hand took away the mark of the background build, or built twice"] * (build_verb("", change=1)[0] != 1 or not busy.exists())
    graph_of("a.py", "c.py")
    bad += ["a build whose mark another start had taken over built beside that start's build, or took its mark"] * (
        build_verb("mine", mark="theirs") != (0, False) or marked(busy)[1] != "theirs")
    (tmp / GRAPH).write_text("{not json", encoding="utf-8")
    bad += ["a background build that failed left its mark, so no later start could build until it was found dead"] * (build_verb("mine")[0] != 0 or busy.exists())
    graph_of("a.py")
    old, young = tmp / (OUT + ".1-2.new"), tmp / (OUT + ".3-4.new")
    for left in (old, old.with_name(old.name + "-journal"), young):
        left.write_bytes(b"half a cards file")
    for left in (old, old.with_name(old.name + "-journal")):
        os.utime(left, (time.time() - STUCK - 60, time.time() - STUCK - 60))
    build(tmp)
    bad += ["a stopped build's old half-written cards file was left for ever"] * (old.exists() or old.with_name(old.name + "-journal").exists())
    bad += ["a build swept away a cards file another build may still be writing"] * (not young.exists())
    return bad


def selftest() -> int:
    import tempfile
    # The selftest answers from its own throwaway folders, never from the project of the session that runs it: the
    # start hook asks CLAUDE_PROJECT_DIR before the folder its event names. upstreamGHM.selftest_of named the workspace
    # there, so every start below read the workspace's cards and wrote its told file; and when the copy under test was
    # not the one that built those cards, each began a rebuild of the whole workspace (brain on the PC, 2026-12-31:
    # 89 s without the name, stopped after 78 minutes with it). test_autobuild.py runs this selftest with a project named.
    os.environ.pop("CLAUDE_PROJECT_DIR", None)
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
    alone = Path(tempfile.mkdtemp()) / "work"                # a folder of its own, so the repos beside it are known
    alone.mkdir()
    bad += named_selftest(alone)
    bad += rank_selftest(Path(tempfile.mkdtemp()))
    bad += docstring_topic_selftest(Path(tempfile.mkdtemp()))
    bad += opening_selftest(Path(tempfile.mkdtemp()))
    bad += one_build_selftest(Path(tempfile.mkdtemp()))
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
    seeded, folder = [], fresh_dir(json.dumps(tied))        # one folder: the sibling-repos card names it and its neighbours
    for seed in ("1", "2"):                                  # the same graph must give the same cards under any hash seed
        (folder / OUT).unlink(missing_ok=True)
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
    got = [sibling(o, "a/b/") for o in ("a/c/x.py", "a/y.py", "c/x.py", "z.py")]
    bad += [f"a tie names a card that is not there: {got}"] * (got != ["a/c/", "a/y.py", "c/", "z.py"])
    bad += ["the two openings lost the commands"] * (not all("{me} find" in t and "{me} open" in t for t in (frugal, sure)))
    print("FRACTAL FAILED" if bad else f"FRACTAL OK ({info['cards']} cards, root {len(root.encode())} bytes)")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if sqlite3 is None:                                      # the one line says why; the start hook still costs nothing
        message = ("fractal: this Python has no sqlite3 module, so the cards cannot be read or built. "
                   "Run the same command with a Python that has it.")
        if argv[0] == "hook":
            print(message)
            return 0
        print(message, file=sys.stderr)
        return 2
    if argv[0] == "--selftest":
        return selftest()
    if argv[0] == "hook":
        try:
            return hook()
        except Exception as error:                           # a start hook must not block the session, but must not fail silently
            print(f"fractal: the card index could not start: {error}")
            return 0
    budget = 1500
    if "--budget" in argv:
        at = argv.index("--budget")
        try:
            budget, argv = int(argv[at + 1]), argv[:at] + argv[at + 2:]
        except (IndexError, ValueError):
            print("fractal: --budget needs a number of bytes, e.g. --budget 1500", file=sys.stderr)
            return 2
    if not argv:
        print("fractal: no verb. Run: python fractal.py find \"<names or words>\"   (or open, root, build, hook)", file=sys.stderr)
        return 2
    verb, rest = argv[0], argv[1:]
    part, by = "", "find"                                    # exam only: which half of the questions, and find or rank
    for flag in ("--part", "--by"):
        if flag in rest:
            at = rest.index(flag)
            if at + 1 >= len(rest):
                print(f"fractal: {flag} needs a value", file=sys.stderr)
                return 2
            value, rest = rest[at + 1], rest[:at] + rest[at + 2:]
            part, by = (value, by) if flag == "--part" else (part, value)
    if verb not in ("build", "find", "open", "root", "exam", "rank"):
        print(f"fractal: no verb `{verb}`. Run: python {Path(__file__).name} find \"<names or words>\"   (or open, root, build, hook, exam, rank)",
              file=sys.stderr)
        return 2
    needs = 1 if verb in ("open", "find", "exam", "rank") else 0
    if len(rest) > needs:
        repo = Path(rest[needs])
    else:                                                    # no folder named: the repo this command is run in, from any subfolder
        repo = discover(Path.cwd()) or Path(".")
    if verb not in ("build", "root") and not (rest[:1] and rest[0].strip()):   # a usage error before any rebuild or write
        print(f"fractal: {verb} needs {'an id from a card' if verb == 'open' else 'names or words'}. "
              f"Run: python {Path(__file__).name} {verb} \"{'<id>' if verb == 'open' else '<names or words>'}\"", file=sys.stderr)
        return 2
    if verb in ("find", "open") and not valid_text(rest[0]):   # bytes that are not UTF-8 name no card: one line, not a traceback
        print(f"fractal: the {'id' if verb == 'open' else 'query'} given to {verb} is not valid UTF-8 text ({ascii(rest[0])[:60]}), "
              "so no card can have that name. Give it as UTF-8.", file=sys.stderr)
        return 2
    if verb == "build":
        word = os.environ.pop(MARK, "")                      # set by start_rebuild: this is the build its mark names
        try:
            if word and marked(Path(repo) / BUSY)[1] not in ("", word):   # two starts found one dead mark, and the other
                return 0                                     # took it after this one: its build builds, this one ends
            info = built(repo)
            for _ in range(2 if word else 0):                # a graph or note changed while this build read the old one,
                if inputs_now(repo) == info["inputs_fingerprint"]:   # and the start that saw it was told a build is
                    break                                    # under way: this one. Twice at most, then the next start's
                info = built(repo)
        except (Exception, SystemExit) as error:             # the same one line and exit 2 as find, open and root
            print(explain(error), file=sys.stderr)
            return 2
        finally:
            if word:
                release(repo, word)
        print(f"fractal: {info['cards']} cards over {info['files']} files in {info['seconds']} s -> {OUT}")
        for line in info["warnings"].splitlines():
            print(f"fractal: {line}", file=sys.stderr)
        return 0
    return serve(repo, verb, rest, budget, part, by)


def answer(repo: Path, db, verb: str, rest: list[str], budget: int, part: str = "", by: str = "find") -> int:
    """Print the answer to one find, open or root from an index already known to be sound. Returns the exit code."""
    if verb in ("open", "root"):
        cid = "." if verb == "root" else nfc(rest[0])        # an id typed decomposed (macOS) is looked up composed
        text = lookup(db, cid)
        if text is None:                                     # a miss is a failure, never another card's text with exit 0
            print(f"no card `{cid}`. Try: find \"{unident(name_of(cid))}\"")
            return 2
        print(text)
        return 0
    if verb == "exam":
        right, count, missed = exam(db, commit_questions(commits(repo), db) if rest[0] == "commits" else Path(rest[0]), part, by)
        missed = missed if rest[0] != "commits" else missed[:5]
        print("".join(f"  missed: {m}\n" for m in missed) + f"fractal exam: {right}/{count} right{f' ({part})' if part else ''}"
              + (" by rank" if by == "rank" else ""))
        return 0
    if verb == "rank":
        print(rank_map(db, nfc(rest[0]), budget if "--budget" in sys.argv else 1024))
        return 0
    print(find(db, nfc(rest[0]), budget))
    return 0


def serve(repo: Path, verb: str, rest: list[str], budget: int, part: str = "", by: str = "find") -> int:
    """find, open or root: answer from cards built from the graph and notes on disk now. Missing, damaged or stale cards
    are rebuilt first; an index that fails while it is read is rebuilt once more; a failure says why and exits 2."""
    has_graph = (repo / GRAPH).is_file()
    if not has_graph and (repo / OUT).exists():          # the cards outlive their graph: say so, never answer from them
        print(f"fractal: {GRAPH} is gone, but {OUT} was built from it, so an answer would come from a graph that is "
              "no longer on disk. Restore graph.json, or run: graphify update . --force   then: python fractal.py build",
              file=sys.stderr)
        return 2
    db = current_index(repo) if has_graph else connect(repo)
    if db and verb in ("rank", "exam") and not db.execute("select 1 from sqlite_master where name='refs'").fetchone():
        db.close()                                       # cards built before rank stored its edges
        db = None
    if db is None and has_graph:                         # missing, damaged or not built from the graph and notes on disk
        why = "no cards yet" if not (repo / OUT).exists() else "cards were damaged or not built from the graph, notes or builder on disk"
        db = autobuild(repo, why)
        if db is None:
            return 2                                     # autobuild printed the reason
    if db is None:
        print(f"fractal: no {OUT} here. Run: {'' if has_graph else 'graphify update . --force   then: '}python fractal.py build")
        return 2
    try:
        return answer(repo, db, verb, rest, budget, part, by)
    except (sqlite3.DatabaseError, Damaged) as error:
        db.close()
        if not has_graph:
            print(f"fractal: {OUT} is damaged ({error}) and {GRAPH} is gone, so it cannot be rebuilt. "
                  "Restore graph.json, or run: graphify update . --force   then: python fractal.py build", file=sys.stderr)
            return 2
        db = autobuild(repo, "cards were damaged while being read")
        if db is None:
            return 2
        try:
            return answer(repo, db, verb, rest, budget, part, by)
        except (sqlite3.DatabaseError, Damaged) as again:
            print(f"fractal: the cards are still unreadable after a rebuild ({again}). Run: python fractal.py build",
                  file=sys.stderr)
            return 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
