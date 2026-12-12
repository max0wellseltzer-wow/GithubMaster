"""1. Files the harnesses the audit found. 2. Gives every filed harness a readable, unique name and a when line.
Only the two header lines of files under harnesses/ change; originals are only read. Prints what it did."""
import collections
import glob
import hashlib
import os
import re

H = "C:/Autotrade/harnesses"
W = "C:/SLOPprotocols/ProtocolsforclaudeWORK/"
SECRET = re.compile(r"sk-ant-[A-Za-z0-9_-]{10,}|ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|xox[baprs]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(?:api[_-]?key|secret|token|password)\b\s*[:=]\s*[\"'][A-Za-z0-9+/_=-]{20,}[\"']", re.I)
ACR = {"ai", "api", "ml", "mlops", "llm", "sql", "ui", "ux", "qa", "aws", "gcp", "seo", "cli", "css", "html", "pr", "adr", "ddd", "wasm", "daa", "v3", "ios", "iot", "ci", "cd", "devops", "nosql", "php", "sre", "rag", "nlp", "c4", "php", "gcp"}


def split(t):
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?(.*)$", t, re.S)
    return (m.group(1), m.group(2)) if m else ("", t)


def norm(t):
    return hashlib.sha256(re.sub(r"\s+", " ", t).strip().encode("utf-8", "replace")).hexdigest()


def one_line(s, n=120):
    s = re.sub(r"\s+", " ", re.sub(r"[#*_`>\[\]\"]", "", s)).strip()
    return s[:n].rsplit(" ", 1)[0] + "…" if len(s) > n else s


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:70].strip("-") or "harness"


def title(s):
    return " ".join(w.upper() if w.lower() in ACR else (w[:1].upper() + w[1:]) for w in s.split())


def files():
    for here, _, names in os.walk(H):
        for n in names:
            if n != "README.md":
                yield os.path.join(here, n).replace(os.sep, "/")


seen = {norm(split(split(open(p, encoding="utf-8", errors="replace").read())[1])[1]) for p in files()}
add = [
    ("C:/Autotrade/DECISIONS.md", "projects", "Decisions", "Max's rulings; they beat every CLAUDE.md"),
    ("C:/SLOPprotocols/CORPUS_STATE_FEED.txt", "revive", "Corpus State Feed", "Feed with the AI Protocol Feed to continue the order-plane-zeros mathematics"),
    (W + "DO_NOT_REOPEN_LIST.md", "harden", "Do Not Reopen List", "Sealed paths and the conditions for reopening them"),
    (W + "SYSTEM_UPDATES_ADDENDUM_v2.1.md", "harden", "System Updates Addendum v2.1", "Soft operational updates to the Multi-Protocol Stack"),
    ("C:/Autotrade/protocols/CRUCIBLE_PROTOCOL.md", "older-versions", "Crucible (Autotrade copy)", "The algo-lab kit's copy with its provenance note"),
]
for m in sorted(glob.glob("C:/Autotrade/claude_components/memory/*.md")):
    t = open(m, encoding="utf-8", errors="replace").read()
    meta, _ = split(t)
    if not re.search(r"^\s*type:\s*feedback", meta, re.M):
        continue
    d = re.search(r"^description:\s*(.+)$", meta, re.M)
    add.append((m.replace(os.sep, "/"), "max-rules", title(os.path.basename(m)[:-3].replace("-", " ")), one_line(d.group(1)) if d else "A rule from the old memory"))
filed = skipped = held = 0
for src, purpose, name, when in add:
    t = open(src, encoding="utf-8", errors="replace").read()
    if SECRET.search(t):
        held += 1
        print("HELD for a possible secret:", src)
        continue
    d = norm(split(t)[1])
    if d in seen:
        skipped += 1
        continue
    seen.add(d)
    dst = f"{H}/{purpose}/{slug(name)}.md"
    assert not os.path.exists(dst), dst
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, "w", encoding="utf-8", newline="") as o:
        o.write(f"---\nname: {name}\npurpose: {purpose}\nwhen: {when}\nsource: {src}\n---\n{t}")
    filed += 1
print("filed", filed, "same text already filed", skipped, "held", held)


def collection(src):
    parts = src.split("/")
    if "SLOPGITREPOS" in src:
        return parts[2].split("_")[0]
    if "/marketplaces/" in src:
        return parts[parts.index("marketplaces") + 1].replace("claude-plugins-official", "official")
    if "/.codex/" in src:
        return "codex"
    return parts[-2]


rows = []
for p in files():
    t = open(p, encoding="utf-8", errors="replace", newline="").read()
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?", t, re.S)
    meta = dict(x.split(":", 1) for x in m.group(1).splitlines() if ":" in x)
    rows.append({"p": p, "t": t, "name": meta.get("name", "").strip(), "when": meta.get("when", "").strip(), "src": meta.get("source", "").strip(), "dir": p[len(H) + 1:].split("/")[0]})
for r in rows:
    n = r["name"]
    if r["dir"] == "outside-projects":
        parts = r["src"].split("/")
        tail = [x for x in parts[-3:-1] if x.lower() not in {"references", "docs", ".claude", "src", "plugins", "skills", "components", "cli-tool"}]
        n = f"{collection(r['src'])}: {' '.join(re.sub('[_-]+', ' ', x) for x in tail) or 'root'}"
    if n == n.lower() or r["dir"] in {"roles", "roles-science", "code-rules", "outside-projects"}:
        n = title(n)
    r["new"] = n
    if not r["when"]:
        r["when"] = "An older version"
counts = collections.Counter(r["new"] for r in rows)
for r in rows:
    if counts[r["new"]] > 1:
        r["new"] = f"{r['new']} ({collection(r['src'])})"
counts = collections.Counter(r["new"] for r in rows)
for r in rows:
    if counts[r["new"]] > 1:
        r["new"] = f"{r['new'][:-1]}, {os.path.basename(os.path.dirname(os.path.dirname(r['src'])))})" if r["new"].endswith(")") else f"{r['new']} ({os.path.basename(os.path.dirname(r['src']))})"
seen_names = collections.Counter()
for r in rows:
    seen_names[r["new"]] += 1
    if seen_names[r["new"]] > 1:
        r["new"] = f"{r['new']} #{seen_names[r['new']]}"
changed = 0
for r in rows:
    head = r["t"]
    new = re.sub(r"^name:.*$", lambda _: f"name: {r['new']}", head, count=1, flags=re.M)
    new = re.sub(r"^when:.*$", lambda _: f"when: {r['when']}", new, count=1, flags=re.M)
    if new != r["t"]:
        with open(r["p"], "w", encoding="utf-8", newline="") as o:
            o.write(new)
        changed += 1
final = collections.Counter(r["new"] for r in rows)
print("headers changed", changed, "total", len(rows), "repeated names left", sum(1 for v in final.values() if v > 1))
for d, c in sorted(collections.Counter(r["dir"] for r in rows).items()):
    print(c, d)
for r in rows[::190]:
    print(" ", r["dir"], "|", r["new"][:70])
print(" ", [r["new"] for r in rows if r["dir"] == "outside-projects"][:12])
