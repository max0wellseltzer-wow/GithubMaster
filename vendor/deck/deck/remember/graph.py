"""Code graphs: graphify's graph of every repo, read by Deck so a session finds code by name, not by grep.

    deck graph find WORDS [--repo R]     symbols that match, strongest first: label  repo/file:Lline  (in, out)
    deck graph near NAME [--repo R]      what NAME calls, imports, contains, and what points at it
    deck graph path A B [--repo R]       the shortest chain of links between two symbols
    deck graph fresh                     each repo's graph: fresh, stale (code changed since it was built) or none
    deck graph build [REPO] [--stale]    rebuild with `graphify update REPO --force` (no model call)
    deck graph pull [REPO]               download the graph Vercel built (brain's site/graphs.py), no graphify needed

graphify (pip/uv package graphifyy) writes REPO/graphify-out/graph.json. A repo without one uses the graph pulled
from GRAPH_URL (DECK_HOME/graph/pulled/REPO/graph.json); find, near and path pull it once on their own when the
environment has VERCEL_BYPASS (the assets project's Protection Bypass for Automation key, sent only to *.vercel.app).
A miss is remembered for MISS_HOURS so a repo with no graph on the server is not asked every call.

Deck never parses it twice: a compact
index (labels, file:line, links) is kept in DECK_HOME/graph/ keyed by the graph's size and mtime.
The rebuild keeps GithubMaster's graph_fresh.py guard: a rebuild that loses more than half the nodes is thrown
away and the old graph is put back.
"""
import gzip
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import deque

from deck.remember import repos
from deck.base import store

SOURCE = {".py", ".js", ".jsx", ".ts", ".tsx", ".go", ".rs", ".java", ".kt", ".c", ".h", ".cpp", ".cs", ".rb",
          ".php", ".swift", ".sh", ".ps1", ".sql"}  # graph_fresh.py's list: a change to anything else leaves the graph
UV_HOMES = ["AppData/Roaming/uv/tools/graphifyy/Scripts/graphify.exe", ".local/share/uv/tools/graphifyy/bin/graphify",
            "Library/Application Support/uv/tools/graphifyy/bin/graphify", ".local/bin/graphify"]
CODE_ENDS = tuple(x[1:] for x in SOURCE)  # a normalized file name ends in its suffix without the dot
_MEM: dict = {}
GRAPH_URL = "https://assets-slop19.vercel.app/graphs"
MISS_HOURS = 6


def local_graph(repo: str) -> str:
    return os.path.join(repo, "graphify-out", "graph.json")


def pulled_graph(repo: str) -> str:
    return store.path(os.path.join("graph", "pulled", os.path.basename(os.path.abspath(repo)), "graph.json"))


def graph_file(repo: str) -> str:
    """The repo's own graph when it has one, else the one pulled from Vercel, else where its own would be."""
    own = local_graph(repo)
    if os.path.isfile(own):
        return own
    got = pulled_graph(repo)
    return got if os.path.isfile(got) else own


def graph_url() -> str:
    return (os.environ.get("DECK_GRAPH_URL") or store.config().get("graph_url") or GRAPH_URL).rstrip("/")


def bypass_key() -> str:
    """VERCEL_BYPASS, tolerating a pasted <...> around it."""
    return os.environ.get("VERCEL_BYPASS", "").strip().strip("<>").strip()


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):  # a redirect is Vercel's login page: never follow it with the key
        return None


def pull(repo: str, timeout: int = 120) -> str:
    """Download REPO's graph.json.gz from graph_url() into pulled_graph(REPO). One line saying what happened."""
    name = os.path.basename(os.path.abspath(repo))
    url = f"{graph_url()}/{urllib.parse.quote(name)}/graph.json.gz"
    host = urllib.parse.urlsplit(url).hostname or ""
    key = bypass_key()
    headers = {"x-vercel-protection-bypass": key} if key and host.endswith(".vercel.app") else {}
    miss = pulled_graph(repo) + ".miss"
    try:
        opener = urllib.request.build_opener(_NoRedirect)
        with opener.open(urllib.request.Request(url, headers=headers), timeout=timeout) as r:  # winlint: ok, a URL, not a file
            blob = r.read()
    except urllib.error.HTTPError as e:
        _write(miss, str(e.code))
        if e.code in (301, 302, 303, 307, 308, 401, 403):
            return f"{host} refused ({e.code}): VERCEL_BYPASS is {'wrong' if key else 'not set'}"
        return f"no graph for {name} on {host} ({e.code})"
    except (urllib.error.URLError, OSError) as e:
        _write(miss, "unreachable")
        return f"could not reach {host}: {getattr(e, 'reason', e)}"
    try:
        data = gzip.decompress(blob)
    except (OSError, EOFError):
        _write(miss, "not gzip")
        return f"{host} sent something that is not a graph ({len(blob)} bytes)"
    if not data.lstrip()[:1] == b"{":
        _write(miss, "not json")
        return f"{host} sent something that is not a graph"
    dest = pulled_graph(repo)
    try:
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        tmp = f"{dest}.{os.getpid()}.tmp"
        with open(tmp, "wb") as fh:
            fh.write(data)
        os.replace(tmp, dest)
    except OSError as e:
        return f"could not save the graph: {e}"
    if os.path.exists(miss):
        os.remove(miss)
    if os.path.isfile(local_graph(repo)):
        return f"pulled, but {name} has its own graphify-out/graph.json, which wins"
    got = names(repo)
    return f"pulled {len(got) if got else 0} symbols ({len(blob) // 1000} KB)"


def autopull(repo: str) -> None:
    """Pull the graph of each repo that has none, when a key is set and no miss in the last MISS_HOURS."""
    if not bypass_key():
        return
    for name, folder in repos.pick(repo).items():
        if os.path.isfile(graph_file(folder)):
            continue
        try:
            if time.time() - os.path.getmtime(pulled_graph(folder) + ".miss") < MISS_HOURS * 3600:
                continue
        except OSError:
            pass
        print(f"{name}: {pull(folder)}", file=sys.stderr)


def _compact(g: dict) -> tuple:
    """graph.json -> (names, links). names: one row per symbol [label, file, line, id, degree];
    links: {n, out: {i: [[j, rel], ...]}, in: {...}, commit}."""
    ids, rows = {}, []
    for nd in g.get("nodes", []):
        ids[nd.get("id")] = len(rows)
        loc = str(nd.get("source_location") or "")
        rows.append([str(nd.get("label") or nd.get("id")), str(nd.get("source_file") or ""),
                     int(loc[1:]) if loc[:1] == "L" and loc[1:].isdigit() else 0, str(nd.get("id") or ""), 0])
    out, inn = {}, {}
    for e in g.get("links") or g.get("edges") or []:
        a, b = ids.get(e.get("source")), ids.get(e.get("target"))
        if a is None or b is None or a == b:
            continue
        rel = str(e.get("relation") or "links")
        out.setdefault(a, []).append([b, rel])
        inn.setdefault(b, []).append([a, rel])
        rows[a][4] += 1
        rows[b][4] += 1
    return rows, {"out": out, "in": inn, "commit": g.get("built_at_commit") or ""}


def _cache(repo: str, part: str) -> str:
    return store.path(os.path.join("graph", re.sub(r"[^A-Za-z0-9]+", "_", os.path.abspath(repo)).strip("_") + part))


def _sig(repo: str) -> list | None:
    try:
        st = os.stat(graph_file(repo))
    except OSError:
        return None
    return [st.st_size, st.st_mtime_ns]


def _write(path: str, text: str) -> None:
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = f"{path}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.replace(tmp, path)
    except OSError:
        pass


def _index(repo: str, sig: list) -> bool:
    """Read graph.json once and write the two caches. A search reads only the names file (tab-separated text:
    a 247k-symbol graph is a few MB there against 234 MB of JSON); near and path read the links."""
    try:
        with open(graph_file(repo), encoding="utf-8") as fh:
            rows, links = _compact(json.load(fh))
    except (OSError, ValueError):
        return False
    clean = lambda x: str(x).replace("\t", " ").replace("\n", " ").replace("\r", " ")[:120]
    head = json.dumps({"sig": sig, "commit": links["commit"], "count": len(rows)}) + "\n"
    # each row starts with its normalized name, id and file, so a search tests one plain substring per row first
    _write(_cache(repo, ".names"), head + "".join(
        "\t".join([_norm(r[0].removesuffix("()")), _norm(r[3]), _norm(r[1])] + [clean(x) for x in r]) + "\n"
        for r in rows))
    links["sig"] = sig
    _write(_cache(repo, ".links.json"), json.dumps(links))
    _MEM.pop(("names", repo), None)
    _MEM.pop(("links", repo), None)
    return True


class Names:
    """The names file of one graph, kept as bytes: a search looks for its keys with bytes.find over the whole
    file (C speed), and only rows that hold a key are decoded. rows splits all of it, for near and path."""
    def __init__(self, blob: bytes, count: int):
        self.blob, self.count, self._rows = blob, count, None

    def __len__(self):
        return self.count

    @property
    def rows(self) -> list:
        if self._rows is None:
            self._rows = self.blob.decode("utf-8", "replace").split("\n")[:-1]
        return self._rows

    def matching(self, keys: set):
        """(row index, row) of each row holding any key, each row once; the index is counted only for rows
        that are asked for, by index_of."""
        starts = set()
        for k in keys:
            kb, at = k.encode(), 0
            while True:
                at = self.blob.find(kb, at)
                if at < 0:
                    break
                st = self.blob.rfind(b"\n", 0, at) + 1
                end = self.blob.find(b"\n", at)
                starts.add(st)
                at = end + 1 if end >= 0 else len(self.blob)
        for st in sorted(starts):
            end = self.blob.find(b"\n", st)
            yield st, self.blob[st:end].decode("utf-8", "replace")

    def index_of(self, start: int) -> int:
        return self.blob.count(b"\n", 0, start)


def names(repo: str) -> "Names | None":
    """Repo's graph as one names row per symbol ("nlabel nid nfile label file line id degree", tab-separated),
    or None when it has none. fields(row) splits a row."""
    sig = _sig(repo)
    if not sig:
        return None
    got = _MEM.get(("names", repo))
    if got and got[0] == sig:
        return got[1]
    for attempt in (0, 1):
        try:
            with open(_cache(repo, ".names"), "rb") as fh:
                head = json.loads(fh.readline())
                if head.get("sig") == sig:
                    got = Names(fh.read(), int(head.get("count", 0)))
                    _MEM[("names", repo)] = (sig, got)
                    _MEM[("commit", repo)] = head.get("commit", "")
                    return got
        except (OSError, ValueError):
            pass
        if attempt == 0 and not _index(repo, sig):
            return None
    return None


def fields(row: str) -> list:
    """[label, file, line, id, degree] of one names row."""
    return row.split("\t")[3:]


def load(repo: str) -> dict | None:
    """{n: names, out, in, commit, repo} for near, path and fresh; None when repo has no graph."""
    rows = names(repo)
    if rows is None:
        return None
    sig = _sig(repo)
    got = _MEM.get(("links", repo))
    if not (got and got.get("sig") == sig):
        got = None
        try:
            with open(_cache(repo, ".links.json"), encoding="utf-8") as fh:
                got = json.load(fh)
            got = got if got.get("sig") == sig else None
        except (OSError, ValueError):
            pass
        if not got and _index(repo, sig):
            names(repo)
            with open(_cache(repo, ".links.json"), encoding="utf-8") as fh:
                got = json.load(fh)
        if not got:
            return None
        got["out"] = {int(k): v for k, v in got["out"].items()}  # JSON keys come back as text
        got["in"] = {int(k): v for k, v in got["in"].items()}
        _MEM[("links", repo)] = got
    return dict(got, n=_Rows(rows.rows), repo=repo)


class _Rows:
    """names rows, split into fields on first use: near and path touch a few dozen of 247k."""
    def __init__(self, rows):
        self.rows, self.done = rows, {}

    def __getitem__(self, i):
        got = self.done.get(i)
        if got is None:
            got = self.done[i] = fields(self.rows[i])
        return got

    def __len__(self):
        return len(self.rows)


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def score(query: str, label: str, file: str, nid: str = "", normed: bool = False) -> int:
    """How well a symbol answers the words: the whole name exact 100, FILE.NAME (core.brief) 90, the name's start
    60, inside it 40; else every word in the name or file 10 each. Code outranks a doc heading of the same
    strength by 5. 0 = no match (nothing weaker is shown)."""
    q = _norm(query)
    if not q:
        return 0
    lab, nfile, nid = (label, file, nid) if normed else (_norm(label.removesuffix("()")), _norm(file), _norm(nid))
    code = 5 if nfile.endswith(CODE_ENDS) else 0
    if lab == q:
        return 100 + code
    parts = [_norm(x) for x in re.split(r"[./:#\\]+", query) if _norm(x)]
    if len(parts) > 1 and lab == parts[-1] and all(x in nfile or x in nid for x in parts[:-1]):
        return 90 + code
    if len(q) >= 3 and lab.startswith(q):
        return 60 + code
    if len(q) >= 4 and q in lab:
        return 40 + code
    ws = [_norm(w) for w in query.split() if len(_norm(w)) >= 3]
    hay = lab + " " + nfile
    return 10 * len(ws) + code if len(ws) > 1 and all(w in hay for w in ws) else 0


def find(query: str, repo: str = "", top: int = 8) -> list:
    # one key of these is in every row score() can match (the same splits as score)
    parts = [_norm(x) for x in re.split(r"[./:#\\]+", query) if _norm(x)]
    ws = [_norm(w) for w in query.split() if len(_norm(w)) >= 3]
    keys = {_norm(query)} | ({parts[-1]} if len(parts) > 1 else set()) | ({min(ws, key=len)} if len(ws) > 1 else set())
    keys.discard("")
    hits = []
    for name, folder in repos.pick(repo).items():
        nm = names(folder)
        for start, row in (nm.matching(keys) if nm else ()):
            nlab, nid, nfile, *_rest, deg = row.split("\t")
            s = score(query, nlab, nfile, nid, normed=True)
            if s:
                hits.append((s, int(deg), name, start, row, nm))
    hits.sort(key=lambda h: (-h[0], -h[1], h[2], h[3]))
    return [_row(name, nm.index_of(start), row) for _s, _d, name, start, row, nm in hits[:top]]


def _row(name: str, i: int, row: str) -> dict:
    label, file, ln, nid, deg = fields(row)
    return {"repo": name, "id": i, "label": label, "file": file, "line": int(ln), "links": int(deg)}


def line(r: dict) -> str:
    at = f"{r['repo']}/{r['file']}" + (f":L{r['line']}" if r["line"] else "")
    return f"{r['label']}  {at}  ({r['links']} links)"


def _one(name: str, repo: str) -> tuple:
    hits = find(name, repo, top=1)
    if not hits:
        raise KeyError(f"no symbol matches {name!r} in any graph (deck graph fresh shows which repos have one)")
    h = hits[0]
    return h, load(repos.pick(h["repo"])[h["repo"]])


def near(name: str, repo: str = "", per: int = 12) -> list:
    h, g = _one(name, repo)
    lines = [line(h)]
    for way, arrow in (("out", "->"), ("in", "<-")):
        groups: dict = {}
        for j, rel in g[way].get(h["id"], []):
            groups.setdefault(rel, []).append(j)
        for rel in sorted(groups):
            js = groups[rel]
            shown = ", ".join(f"{g['n'][j][0]} ({g['n'][j][1]}" + (f":L{g['n'][j][2]})" if g['n'][j][2] != "0" else ")")
                              for j in js[:per])
            lines.append(f"  {arrow} {rel} [{len(js)}]: {shown}" + (" ..." if len(js) > per else ""))
    return lines


def path(a: str, b: str, repo: str = "", limit: int = 8) -> list:
    """Shortest chain from a to b, links read both ways, in the repo of a's best match."""
    ha, g = _one(a, repo)
    hb = find(b, ha["repo"], top=1)
    if not hb:
        raise KeyError(f"no symbol matches {b!r} in {ha['repo']}'s graph")
    src, dst = ha["id"], hb[0]["id"]
    prev = {src: None}
    todo = deque([src])
    while todo and dst not in prev:
        i = todo.popleft()
        for j, rel in g["out"].get(i, []) + [[k, "<-" + r] for k, r in g["in"].get(i, [])]:
            if j not in prev:
                prev[j] = (i, rel)
                todo.append(j)
    if dst not in prev:
        return [f"no chain links {ha['label']} and {hb[0]['label']}"]
    chain, at = [], dst
    while prev[at]:
        i, rel = prev[at]
        chain.append(f"  {rel} {g['n'][at][0]} ({g['n'][at][1]})")
        at = i
    chain.reverse()
    if len(chain) > limit:
        chain = chain[:limit // 2] + [f"  ... {len(chain) - limit} more ..."] + chain[-limit // 2:]
    return [f"{ha['label']} ({ha['file']})"] + chain


def _git(repo: str, *args) -> str:
    try:
        return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def freshness(repo: str) -> dict:
    """{state: fresh|stale|none|unknown, why}. Stale only when a code file changed after the graph was built:
    a commit of notes leaves the graph as it was (graph_fresh.py's rule)."""
    rows = names(repo)
    if rows is None:
        return {"state": "none", "why": "no graphify-out/graph.json (deck graph pull fetches Vercel's)"}
    head = _git(repo, "rev-parse", "HEAD").strip()
    built = _MEM.get(("commit", repo), "")
    changed = set()
    if built and head and not head.startswith(built) and not built.startswith(head):
        changed |= {f for f in _git(repo, "diff", "--name-only", built, head).splitlines() if f}
    elif not built:
        return {"state": "unknown", "why": "the graph names no commit it was built at"}
    built_at = _sig(repo)[1] / 1e9
    for ln in _git(repo, "status", "--porcelain").splitlines():  # uncommitted: only edits after the graph count
        f = ln[3:].strip().strip('"').split(" -> ")[-1]
        try:
            if len(ln) > 3 and os.path.getmtime(os.path.join(repo, f)) > built_at:
                changed.add(f)
        except OSError:
            changed.add(f)  # deleted since: the graph still holds it
    code = sorted(f for f in changed if os.path.splitext(f)[1] in SOURCE)
    if code:
        return {"state": "stale", "why": f"{len(code)} code file(s) changed since {built[:7]}: {', '.join(code[:3])}"
                + (" ..." if len(code) > 3 else ""), "files": code}
    return {"state": "fresh", "why": f"built at {built[:7]}, {len(rows)} symbols"}


def git_root(cwd: str) -> str:
    d = os.path.abspath(cwd or ".")
    while True:
        if os.path.exists(os.path.join(d, ".git")):
            return d
        up = os.path.dirname(d)
        if up == d:
            return ""
        d = up


def brief_line(cwd: str) -> str:
    """One line for the session's start when its repo has a code graph: that it can be asked, and whether commits
    landed after it was built. Three stat calls, no git process and no graph load, so a session start never waits."""
    repo = git_root(cwd)
    g = graph_file(repo) if repo else ""
    try:
        built = os.path.getmtime(g)
    except (OSError, TypeError):
        return ""
    try:
        moved = os.path.getmtime(os.path.join(repo, ".git", "logs", "HEAD")) > built + 1
    except OSError:
        moved = False
    age = (time.time() - built) / 3600
    when = f"{age:.0f} h" if age >= 1 else "under 1 h"
    return (f"code graph here (built {when} ago): deck graph find WORDS | near NAME | path A B beat grep" +
            ("; commits landed since, deck graph fresh says if code changed (deck graph build --stale)" if moved
             else ""))


def graphify_bin() -> str | None:
    """graphify on PATH, else where uv installs tools on Windows, Linux and macOS (graph_serve.py's places)."""
    on_path = store.config().get("graphify") or shutil.which("graphify")
    if on_path:
        return on_path
    home = os.path.expanduser("~")
    return next((os.path.join(home, p) for p in UV_HOMES if os.path.isfile(os.path.join(home, p))), None)


def build(repo: str, timeout: int = 1500) -> str:
    exe = graphify_bin()
    if not exe:
        return "graphify is not installed: `uv tool install graphifyy` (or pip install graphifyy), then again"
    gf = local_graph(repo)
    old = names(repo) if os.path.isfile(gf) else None
    keep = gf + ".deck-kept"
    if old is not None:
        shutil.copy2(gf, keep)
    t0 = time.perf_counter()
    try:
        r = subprocess.run([exe, "update", repo, "--force"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout, cwd=repo)
    except subprocess.TimeoutExpired:
        return f"graphify ran past {timeout} s; the old graph stays"
    secs = time.perf_counter() - t0
    new = names(repo)
    if r.returncode != 0 or not new:
        if old is not None:
            os.replace(keep, gf)
        tail = (r.stderr or r.stdout).strip().splitlines()[-1:] or [""]
        return f"graphify failed (exit {r.returncode}): {tail[0]}; the old graph stays"
    if old and len(new) < len(old) / 2:
        os.replace(keep, gf)
        names(repo)
        return (f"rebuild kept only {len(new)} of {len(old)} symbols: thrown away, the old graph stays "
                "(a moved or ignored folder?)")
    if os.path.exists(keep):
        os.remove(keep)
    return f"built in {secs:.1f} s: {len(new)} symbols"


def _flag(a: list, name: str) -> str:
    if name in a:
        i = a.index(name)
        val = a[i + 1] if i + 1 < len(a) else ""
        del a[i:i + 2]
        return val
    return ""


def cli(a: list) -> int:
    a = list(a)
    as_json = "--json" in a
    a = [x for x in a if x != "--json"]
    repo = _flag(a, "--repo")
    sub, a = (a[0] if a else "fresh"), a[1:]
    if sub in ("find", "near", "path") and a:
        autopull(repo)
    if sub == "find" and a:
        hits = find(" ".join(a), repo)
        print(json.dumps(hits) if as_json else ("\n".join(map(line, hits)) or "(no symbol in any graph matches)"))
        return 0 if hits else 1
    if sub == "near" and a:
        print("\n".join(near(" ".join(a), repo)))
    elif sub == "path" and len(a) >= 2:
        print("\n".join(path(a[0], a[1], repo)))
    elif sub == "fresh":
        got = {n: freshness(p) for n, p in repos.pick(repo).items()}
        if as_json:
            print(json.dumps(got))
        else:
            for n, f in got.items():
                print(f"{n:20} {f['state']:8} {f['why']}")
    elif sub == "build":
        stale = "--stale" in a
        names = [x for x in a if x != "--stale"]
        todo = repos.pick(names[0] if names else repo)
        for n, p in todo.items():
            f = freshness(p)
            if stale and f["state"] in ("fresh", "none"):
                continue  # --stale: only graphs that exist and are behind
            print(f"{n}: {build(p)}")
    elif sub == "pull":
        for n, p in repos.pick(a[0] if a else repo).items():
            print(f"{n}: {pull(p)}")
    else:
        print("deck graph find WORDS | near NAME | path A B | fresh | build [REPO] [--stale] | pull [REPO]"
              "   (--repo R, --json)")
        return 2
    return 0
