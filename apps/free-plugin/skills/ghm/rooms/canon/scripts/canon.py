"""The memory behind a design: CANON.md holds a project's taste, principles, exact details, and a tree of branches
(every version of every piece, with its parent, what changed and why). Stdlib only; runs in the claude.ai sandbox.

    python canon.py new "<project>"                       print an empty CANON.md
    python canon.py check CANON.md                        vague values, conflicts, repeats, shots, broken branches
    python canon.py merge CANON.md UPDATES.md [-o OUT]    new values win; old ones move to ## Superseded, dated
    python canon.py branch CANON.md <piece/branch> "<what changed>" --why "<reason>" [--from NODE] [--files a,b]
                                                          add a version node; prints its id (piece/branch#n)
    python canon.py mark CANON.md <node> chosen|alive|dropped [--why "<reason>"]
    python canon.py tree CANON.md [piece]                 every branch as a tree, oldest first, with status and why
    python canon.py graph CANON.md [piece]                the branches as a Mermaid diagram (render it as an artifact)
    python canon.py path CANON.md <node>                  the chain from the first version to <node>, each step's why
    python canon.py recall CANON.md <words...>            every line (any section, any date) that has all the words
    python canon.py packet CANON.md [--words 160]         CANON: and MADE: lines for the ghm continue packet
    python canon.py --selftest

CANON.md is Markdown: `## <section>` headings, then `- key: value` lines. Node lines (## Branches):
`- cover/type-led#2: 2026-12-19 | from cover/type-led#1 | logo 20% smaller | why: logo fought the title | chosen | files: c2.svg`
"""
from __future__ import annotations

import contextlib
import datetime as _dt
import io
import re
import sys
from pathlib import Path

SECTIONS = ("Taste", "Principles", "Work", "Look", "Sound", "Words", "People", "World", "Shots", "Branches",
            "Rejected", "Refs")
FREE_TEXT = ("Taste", "Principles", "Rejected", "Refs", "Superseded", "Branches", "Shots")
LOG = ("Branches", "Rejected")
STATUS = ("chosen", "alive", "dropped")
VAGUE = ("nice", "good", "cool", "clean", "modern", "pretty", "vibe", "vibes", "better", "pop", "fun", "sleek",
         "warm", "cold", "dark", "bright", "big", "small", "soft", "punchy", "epic", "classic", "simple", "minimal")
EXACT = re.compile(r"\d|#[0-9a-fA-F]{3,8}\b|\"|`|\b[A-Z][a-z]+ [A-Z][a-z]+")
LINE = re.compile(r"^\s*[-*]\s*([^:]{1,80}?):\s*(.*?)\s*$")
NODE = re.compile(r"^([\w .&'+-]+)/([\w .&'+-]+)#(\d+)$")
TIME = re.compile(r"^(\d+):(\d\d)(?:\.(\d))?$")


def today() -> str:
    return str(_dt.date.today())


RAW = "\x00"  # key prefix for a line with no "key:" (a principle, a note): kept verbatim, never dropped


def parse(text: str) -> dict[str, dict[str, str]]:
    out: dict[str, dict[str, str]] = {}
    sec = "Work"
    for ln in text.replace("\r\n", "\n").replace("\ufeff", "").splitlines():
        if ln.startswith("## "):
            sec = ln[3:].strip()
            out.setdefault(sec, {})
            continue
        if ln.startswith("# ") or not ln.strip():
            continue
        m = LINE.match(ln)
        items = out.setdefault(sec, {})
        if m and not m.group(1).strip().startswith(RAW):
            items[m.group(1).strip()] = m.group(2)
        elif ln.strip() not in {v for k, v in items.items() if k.startswith(RAW)}:
            items[f"{RAW}{len(items)}"] = ln.strip()
    return out


def render(title: str, canon: dict[str, dict[str, str]]) -> str:
    order = [s for s in SECTIONS if s in canon] + [s for s in canon if s not in SECTIONS and s != "Superseded"]
    order += ["Superseded"] * ("Superseded" in canon)
    lines = [title, ""]
    for sec in order:
        if canon[sec]:
            lines += [f"## {sec}"] + [v if k.startswith(RAW) else f"- {k}: {v}" for k, v in canon[sec].items()] + [""]
    return "\n".join(lines).rstrip() + "\n"


def keyed(items: dict[str, str]) -> dict[str, str]:
    return {k: v for k, v in items.items() if not k.startswith(RAW)}


def title_of(text: str) -> str:
    return next((ln for ln in text.splitlines() if ln.startswith("# ")), f"# CANON   updated {today()}")


def stamp(title: str, day: str) -> str:
    return re.sub(r"updated \S+", f"updated {day}", title) if "updated " in title else f"{title}   updated {day}"


def new(project: str) -> str:
    return (f"# CANON: {project}   updated {today()}\n\n"
            "## Taste\n- likes: \n- dislikes: \n\n## Principles\n\n## Work\n- what: \n- for: \n- medium: \n- size: \n\n"
            "## Look\n- palette: \n- type: \n- grid: \n- style: \n\n## Words\n- voice: \n\n## Branches\n\n"
            "## Rejected\n\n## Refs\n")


# ---------- branches ----------

def node_fields(value: str) -> dict[str, str]:
    parts = [p.strip() for p in value.split(" | ")]
    f = {"date": parts[0] if parts else "", "from": "", "change": "", "why": "", "status": "alive", "files": ""}
    rest = []
    for p in parts[1:]:
        if p.startswith("from: "):
            f["from"] = p[6:].strip()
        elif p.startswith("why:"):
            f["why"] = p[4:].strip()
        elif p.startswith("files:"):
            f["files"] = p[6:].strip()
        elif p in STATUS:
            f["status"] = p
        else:
            rest.append(p)
    f["change"] = " | ".join(rest)
    return f


def node_value(f: dict[str, str]) -> str:
    bits = [f["date"]] + [f"from: {f['from']}"] * bool(f["from"]) + [f["change"].replace(" | ", " / ")]
    bits += [f"why: {f['why']}"] * bool(f["why"]) + [f["status"]] + [f"files: {f['files']}"] * bool(f["files"])
    return " | ".join(bits)


def nodes(canon: dict[str, dict[str, str]]) -> dict[str, dict[str, str]]:
    return {k: node_fields(v) for k, v in canon.get("Branches", {}).items() if NODE.match(k)}


def branch(text: str, name: str, change: str, why: str, parent: str | None = None, files: str = "",
           day: str | None = None) -> tuple[str, str]:
    day = day or today()
    name = re.sub(r"\s+", " ", name.strip())
    if not NODE.match(f"{name}#1"):
        raise ValueError("name a branch as piece/branch with one slash, letters, digits, spaces or - . & ' + "
                         "(e.g. cover/type-led)")
    canon = parse(text)
    all_nodes = nodes(canon)
    n = 1 + max((int(NODE.match(k).group(3)) for k in all_nodes if k.rsplit("#", 1)[0] == name), default=0)
    if parent is None:
        same = [k for k in all_nodes if k.rsplit("#", 1)[0] == name]
        parent = max(same, key=lambda k: int(k.rsplit("#", 1)[1])) if same else ""
    if parent and parent not in all_nodes:
        raise ValueError(f"no node {parent}; see: canon.py tree")
    node = f"{name}#{n}"
    canon.setdefault("Branches", {})[node] = node_value(
        {"date": day, "from": parent, "change": change, "why": why, "status": "alive", "files": files})
    return render(stamp(title_of(text), day), canon), node


def mark(text: str, node: str, status: str, why: str = "", day: str | None = None) -> str:
    if status not in STATUS:
        raise ValueError(f"status is one of {', '.join(STATUS)}")
    canon = parse(text)
    br = canon.get("Branches", {})
    if node not in br:
        raise ValueError(f"no node {node}; see: canon.py tree")
    f = node_fields(br[node])
    if status == "chosen":  # one chosen version per piece: the earlier chosen one goes back to alive
        piece = node.split("/", 1)[0]
        for k, v in br.items():
            g = node_fields(v)
            if k != node and k.split("/", 1)[0] == piece and g["status"] == "chosen":
                g["status"] = "alive"
                br[k] = node_value(g)
    f["status"] = status
    if why:
        f["why"] = f"{f['why']}; {status}: {why}" if f["why"] else f"{status}: {why}"
    br[node] = node_value(f)
    return render(stamp(title_of(text), day or today()), canon)


def tree(text: str, piece: str = "") -> str:
    ns = {k: v for k, v in nodes(parse(text)).items() if not piece or k.split("/", 1)[0] == piece}
    kids: dict[str, list[str]] = {}
    for k, f in ns.items():
        kids.setdefault(f["from"] if f["from"] in ns else "", []).append(k)
    for v in kids.values():
        v.sort(key=lambda k: (ns[k]["date"], k))
    out: list[str] = []

    def walk(k: str, depth: int, trail: frozenset = frozenset()) -> None:
        if k in trail:
            return
        f = ns[k]
        mark_ = {"chosen": "*", "dropped": "x", "alive": "-"}[f["status"]]
        why = f"  (why: {f['why']})" if f["why"] else ""
        out.append(f"{'  ' * depth}{mark_} {k}  {f['date']}  {f['change']}{why}" + (f"  [{f['files']}]" if f["files"] else ""))
        for c in kids.get(k, []):
            walk(c, depth + 1, trail | {k})

    for root in kids.get("", []):
        walk(root, 0)
    shown = {ln.split()[1] for ln in out}
    lost = sorted(set(ns) - shown)
    if lost:
        out.append("! in a loop (each comes from another in the loop; fix with check): " + ", ".join(lost))
    return "\n".join(out) or "no branches yet: canon.py branch CANON.md <piece/branch> \"<what>\" --why \"<reason>\""


def path(text: str, node: str) -> str:
    ns = nodes(parse(text))
    if node not in ns:
        raise ValueError(f"no node {node}; see: canon.py tree")
    chain, k, seen = [], node, set()
    while k and k in ns and k not in seen:
        seen.add(k)
        chain.append(k)
        k = ns[k]["from"]
    return "\n".join(f"{i + 1}. {k} {ns[k]['date']} [{ns[k]['status']}]: {ns[k]['change']}"
                     + (f" - why: {ns[k]['why']}" if ns[k]["why"] else "") for i, k in enumerate(reversed(chain)))


def graph(text: str, piece: str = "") -> str:
    """The branches as a Mermaid flowchart (a claude.ai artifact renders it): one box per version, arrows from the
    version it came from, chosen green, dropped grey and struck, the why on hover-free short labels."""
    ns = {k: v for k, v in nodes(parse(text)).items() if not piece or k.split("/", 1)[0] == piece}
    if not ns:
        return "flowchart LR\n  empty[\"no branches yet\"]"
    ids = {k: f"n{i}" for i, k in enumerate(sorted(ns, key=lambda k: (ns[k]["date"], k)))}

    def label(s: str, n: int = 38) -> str:
        s = re.sub(r"[\"<>{}\[\]|]", "'", s)
        return s if len(s) <= n else s[: n - 1] + "…"

    lines = ["flowchart LR"]
    for k, i in ids.items():
        f = ns[k]
        why = f"<br/><i>why: {label(f['why'], 70)}</i>" if f["why"] else ""
        lines.append(f'  {i}["<b>{label(k)}</b><br/>{f["date"]} · {f["status"]}<br/>{label(f["change"])}{why}"]')
    for k, i in ids.items():
        if ns[k]["from"] in ids:
            lines.append(f"  {ids[ns[k]['from']]} --> {i}")
    lines += ["  classDef chosen fill:#d9f7be,stroke:#389e0d,stroke-width:3px",
              "  classDef dropped fill:#f0f0f0,stroke:#999,color:#888,stroke-dasharray:4 3"]
    for status in ("chosen", "dropped"):
        hit = [i for k, i in ids.items() if ns[k]["status"] == status]
        if hit:
            lines.append(f"  class {','.join(hit)} {status}")
    return "\n".join(lines)


def recall(text: str, words: list[str]) -> str:
    want = [w.lower() for w in words]
    hits, sec = [], "Work"
    for ln in text.replace("\r\n", "\n").splitlines():
        if ln.startswith("## "):
            sec = ln[3:].strip()
        elif ln.strip() and all(w in ln.lower() for w in want):
            hits.append(f"[{sec}] {ln.strip().lstrip('-* ')}")
    return "\n".join(hits) or f"nothing has all of: {' '.join(words)}"


# ---------- checks ----------

def vague(value: str) -> list[str]:
    if EXACT.search(value):
        return []
    return sorted(set(re.findall(r"[a-z]+", value.lower())) & set(VAGUE))


def seconds(t: str) -> float | None:
    m = TIME.match(t.strip())
    return int(m.group(1)) * 60 + int(m.group(2)) + int(m.group(3) or 0) / 10 if m else None


def check_shots(shots: dict[str, str], length: str = "") -> list[str]:
    bad, last_end = [], 0.0
    for k, v in shots.items():
        m = re.match(r"^\s*(\d+:\d\d(?:\.\d)?)\s*-\s*(\d+:\d\d(?:\.\d)?)\b", v)
        if not m:
            bad.append(f"SHOT  {k}: start with the timecode, e.g. '0:00-0:03 | wide, taxi enters'")
            continue
        a, b = seconds(m.group(1)), seconds(m.group(2))
        if a is None or b is None or b <= a:
            bad.append(f"SHOT  {k}: ends before it starts ({m.group(1)}-{m.group(2)})")
            continue
        if abs(a - last_end) > 0.05:
            bad.append(f"SHOT  {k}: starts at {m.group(1)}, the shot before ends at {last_end:g}s ({'gap' if a > last_end else 'overlap'})")
        last_end = b
    target = re.search(r"(\d+(?:\.\d+)?)\s*(s|sec|seconds|min)\b", length or "")
    if shots and target and not bad:
        want = float(target.group(1)) * (60 if target.group(2) == "min" else 1)
        if abs(want - last_end) > 0.5:
            bad.append(f"SHOT  shots run {last_end:g}s but the work's length says {want:g}s")
    return bad


def check(text: str) -> list[str]:
    canon = parse(text)
    if not any(keyed(items) or items for items in canon.values()):
        return ["EMPTY  the file has no lines: start it with  canon.py new \"<project>\""]
    bad = []
    seen: dict[str, tuple[str, str]] = {}
    for sec, items in canon.items():
        if sec == "Superseded":
            continue
        for k, v in keyed(items).items():
            hits = vague(v)
            if hits and sec not in FREE_TEXT:
                bad.append(f"VAGUE  {sec} / {k}: '{v}' ({', '.join(hits)}): give the exact value (hex, size, name, number, a quote)")
            if not v.strip():
                bad.append(f"EMPTY  {sec} / {k}")
            key = k.lower()
            if sec not in FREE_TEXT and key in seen and seen[key][1] != v:
                bad.append(f"CONFLICT  {k}: '{seen[key][1]}' in {seen[key][0]} vs '{v}' in {sec}")
            if sec not in FREE_TEXT:
                seen.setdefault(key, (sec, v))
    sec, keys = "Work", []
    for ln in text.split("## Superseded")[0].splitlines():
        if ln.startswith("## "):
            sec = ln[3:].strip()
        elif (m := LINE.match(ln)):
            keys.append((sec, m.group(1).strip().lower()))
    for s, k in sorted({x for x in keys if keys.count(x) > 1}):
        bad.append(f"TWICE  {s} / {k} is set more than once: keep the final value only")
    ns = nodes(canon)
    for k in keyed(canon.get("Branches", {})):
        if k not in ns:
            bad.append(f"BRANCH  '{k}' is not a node id (piece/branch#n)")
    for k, f in ns.items():
        if f["from"] and f["from"] not in ns:
            bad.append(f"BRANCH  {k} comes from {f['from']}, which is not in Branches")
        if not f["why"]:
            bad.append(f"WHY  {k} has no why: the reason is the memory")
        seen_k, cur = set(), k
        while cur in ns and cur not in seen_k:
            seen_k.add(cur)
            cur = ns[cur]["from"]
        if cur in seen_k and cur == k:
            bad.append(f"LOOP  {k} is its own ancestor: point its 'from:' at an older node")
    chosen: dict[str, list[str]] = {}
    for k, f in ns.items():
        if f["status"] == "chosen":
            chosen.setdefault(k.split("/", 1)[0], []).append(k)
    for piece, ks in chosen.items():
        if len(ks) > 1:
            bad.append(f"CHOSEN  {piece} has {len(ks)} chosen versions ({', '.join(ks)}): keep one")
    bad += check_shots(keyed(canon.get("Shots", {})), canon.get("Work", {}).get("length", ""))
    tokens = len(text) // 4
    if tokens > 2500:
        bad.append(f"BIG  about {tokens} tokens: move dropped branches and old Superseded lines to an archive file")
    return bad


# ---------- merge and packet ----------

def merge_canon(old: str, upd: str, day: str | None = None) -> tuple[str, list[str]]:
    day = day or today()
    a, b = parse(old), parse(upd)
    notes = []
    for sec, items in b.items():
        tgt = a.setdefault(sec, {})
        for k, v in items.items():
            if k.startswith(RAW):  # an unkeyed line: add it unless the section has it already
                if v not in tgt.values():
                    tgt[f"{RAW}{len(tgt)}"] = v
                    notes.append(f"+ {sec}: {v}")
                continue
            if k not in tgt:
                notes.append(f"+ {sec} / {k}: {v}")
            elif tgt[k] != v:
                if sec not in LOG and sec != "Superseded" and tgt[k].strip():
                    old_key, n = f"{sec} / {k} (until {day})", 2
                    sup = a.setdefault("Superseded", {})
                    while old_key in sup:  # a second change the same day keeps both old values
                        old_key, n = f"{sec} / {k} (until {day}, {n})", n + 1
                    sup[old_key] = tgt[k]
                notes.append(f"~ {sec} / {k}: {tgt[k]} -> {v}")
            tgt[k] = v
    return render(stamp(title_of(old), day), a), notes


def packet(text: str, words: int = 160) -> str:
    canon = parse(text)
    parts = []
    for sec in [s for s in SECTIONS if s in canon] + [s for s in canon if s not in SECTIONS]:
        if sec in ("Superseded", "Refs", "Branches", "Shots"):
            continue
        items = "; ".join(v.lstrip("-* ") if k.startswith(RAW) else f"{k}={v}" for k, v in canon[sec].items() if v.strip())
        if items:
            parts.append(f"{sec}: {items}")
    if keyed(canon.get("Shots", {})):
        parts.append(f"Shots: {len(keyed(canon['Shots']))} in CANON.md")
    if not parts and not nodes(canon):
        return "CANON: (empty: nothing to carry yet)"
    line = "CANON: " + " | ".join(parts)
    w = line.split()
    line = " ".join(w[:words]) + " ... (rest in CANON.md)" if len(w) > words else line
    ns = nodes(canon)
    heads: dict[str, str] = {}  # per branch: its chosen node, else its newest live node
    for k, f in sorted(ns.items(), key=lambda kv: int(kv[0].rsplit("#", 1)[1])):
        name = k.rsplit("#", 1)[0]
        if f["status"] != "dropped" and not (name in heads and ns[heads[name]]["status"] == "chosen"):
            heads[name] = k
    made = "; ".join(f"{k} {ns[k]['status']}" + (f" ({ns[k]['files']})" if ns[k]["files"] else "")
                     for k in sorted(heads.values()))
    dropped = [k for k, f in ns.items() if f["status"] == "dropped"]
    if dropped:
        made += f"; dropped: {', '.join(sorted(dropped))} (why in CANON.md)"
    return line + ("\nMADE: " + made if made else "")


# ---------- selftest ----------

def selftest() -> int:
    f = []
    old = ("# CANON: Fox book   updated 2026-01-01\n\n## Look\n- palette: #1B4D3E, #E8A33D\n- style: nice\n\n"
           "## People\n- Rue: red fox, one torn ear, speaks in questions\n")
    upd = "## Look\n- palette: #1B4D3E, #F2C14E\n## Rejected\n- orange #E8A33D: too Halloween\n"
    merged, notes = merge_canon(old, upd, "2026-02-02")
    f += ["merge: new palette missing"] * ("- palette: #1B4D3E, #F2C14E" not in merged)
    f += ["merge: old palette not superseded"] * ("Look / palette (until 2026-02-02): #1B4D3E, #E8A33D" not in merged)
    f += ["merge: date not updated"] * ("updated 2026-02-02" not in merged)
    f += ["merge: wrong change notes"] * (len(notes) != 2)
    f += ["merge: not idempotent"] * (merge_canon(merged, upd, "2026-02-02")[0] != merged)
    f += ["merge: CRLF input"] * ("#F2C14E" not in merge_canon(old.replace("\n", "\r\n"), upd, "2026-02-02")[0])
    c = check(merged)
    f += ["check: vague 'nice' not flagged"] * (not any("VAGUE" in x and "style" in x for x in c))
    f += ["check: exact palette flagged"] * any("palette" in x for x in c)
    f += ["check: conflict missed"] * (not any("CONFLICT" in x for x in check("## Look\n- font: Inter 16px\n## Words\n- font: Lora\n")))
    f += ["check: repeat missed"] * (not any("TWICE" in x for x in check("## Look\n- font: Inter\n- font: Lora\n")))
    # branches
    t, n1 = branch(merged, "cover/type-led", "big serif title, no image", "user wants type first", day="2026-02-03")
    t, n2 = branch(t, "cover/type-led", "title 20% smaller, logo bottom right", "logo fought the title", files="c2.svg", day="2026-02-04")
    t, p1 = branch(t, "cover/photo", "full-bleed fox photo", "try an image-led option", parent=n1, day="2026-02-05")
    f += ["branch: ids"] * ([n1, n2, p1] != ["cover/type-led#1", "cover/type-led#2", "cover/photo#1"])
    t = mark(t, p1, "dropped", "photo hides the title", day="2026-02-06")
    t = mark(t, n2, "chosen", day="2026-02-06")
    tr = tree(t)
    f += ["tree: shape"] * (not re.search(r"^- cover/type-led#1.*\n  \* cover/type-led#2.*\n  x cover/photo#1", tr, re.M))
    pa = path(t, n2)
    f += ["path: chain"] * (not (pa.startswith("1. cover/type-led#1") and "2. cover/type-led#2" in pa and "logo fought" in pa))
    f += ["recall: why photo dropped"] * ("photo hides the title" not in recall(t, ["photo", "dropped"]))
    f += ["recall: superseded orange"] * ("E8A33D" not in recall(t, ["e8a33d"]))
    t2 = mark(t, "cover/type-led#1", "chosen", day="2026-02-07")
    f += ["mark: two chosen in one piece"] * any("CHOSEN" in x for x in check(t2))
    f += ["check: branches clean"] * any(x.startswith(("BRANCH", "WHY", "CHOSEN")) for x in check(t))
    f += ["check: broken parent missed"] * (not any("BRANCH" in x for x in check("## Branches\n- a/b#2: 2026-01-01 | from: a/b#1 | x | why: y | alive\n")))
    # review fixes: same-day double change, unkeyed lines, bad names, 'from' in a change, loops, empty file
    one = merge_canon("# C\n## Look\n- palette: #111111\n", "## Look\n- palette: #222222\n", "2026-03-01")[0]
    two = merge_canon(one, "## Look\n- palette: #333333\n", "2026-03-01")[0]
    f += ["merge: a same-day second change lost the first old value"] * ("#111111" not in two or "#222222" not in two)
    pr = "# C\n## Principles\n- type leads, image supports - the name must read at 5 m\n"
    f += ["merge: an unkeyed line was dropped"] * ("type leads" not in merge_canon(pr, "## Look\n- grid: 12 col\n")[0])
    f += ["merge: an unkeyed line doubled"] * (merge_canon(pr, pr)[0].count("type leads") != 1)
    f += ["packet: an unkeyed line missing"] * ("type leads" not in packet(pr))
    try:
        branch(t, "cover/type/led", "x", "y")
        f.append("branch: two slashes accepted")
    except ValueError:
        pass
    tf, nf = branch(t, "cover/photo", "from the photo, cropped", "y", parent=p1)
    f += ["branch: a change starting 'from' read as the parent"] * any("BRANCH" in x for x in check(tf))
    loop = "## Branches\n- a/b#1: 2026-01-01 | from: a/b#2 | x | why: y | alive\n- a/b#2: 2026-01-01 | from: a/b#1 | x | why: y | alive\n"
    f += ["check: loop missed"] * (not any("LOOP" in x for x in check(loop)))
    f += ["tree: loop nodes hidden"] * ("a/b#1" not in tree(loop))
    f += ["check: empty file passed"] * (not check(""))
    g = graph(t)
    f += ["graph: shape"] * (not (g.startswith("flowchart LR") and g.count("-->") == 2 and "class " in g and "chosen" in g))
    f += ["graph: quotes not escaped"] * ('"x"y' in graph(branch(t, "a/b", 'say "hi"', "y")[0]))
    with contextlib.redirect_stdout(io.StringIO()):
        rc = main(["branch", "x.md", "a/b", "c", "--why"])
    f += ["args: flag without value accepted"] * (rc != 2)
    f += ["check: missing why missed"] * (not any("WHY" in x for x in check("## Branches\n- a/b#1: 2026-01-01 | x | alive\n")))
    try:
        branch(t, "cover/type-led", "x", "y", parent="cover/nope#9")
        f.append("branch: unknown parent accepted")
    except ValueError:
        pass
    p = packet(t)
    f += ["packet: superseded value leaked"] * ("E8A33D, " in p.split("\nMADE")[0] and "Rejected" not in p)
    f += ["packet: people missing"] * ("Rue=" not in p)
    f += ["packet: MADE heads"] * ("MADE: cover/type-led#2 chosen (c2.svg)" not in p or "dropped: cover/photo#1" not in p)
    f += ["packet: word cap ignored"] * (len(packet(merged, words=5).split("\n")[0].split()) > 10)
    # shots
    good = "## Work\n- length: 9s\n## Shots\n- 01: 0:00-0:03 | wide\n- 02: 0:03-0:06.5 | close\n- 03: 0:06.5-0:09 | logo\n"
    f += ["shots: good flagged"] * bool(check(good))
    f += ["shots: gap missed"] * (not any("gap" in x for x in check(good.replace("0:03-0:06.5", "0:04-0:06.5"))))
    f += ["shots: length missed"] * (not any("length" in x for x in check(good.replace("9s", "12s"))))
    f += ["new: sections missing"] * (not all(f"## {s}" in new("x") for s in ("Taste", "Principles", "Look", "Branches")))
    print("\n".join(f) or "CANON SELFTEST OK")
    return 1 if f else 0


# ---------- command line ----------

VALUED = ("--why", "--from", "--files", "--words", "-o")


def split_args(argv: list[str]) -> tuple[list[str], dict[str, str]]:
    """Positional words, and the value after each flag in VALUED; a flag with no value is an error."""
    pos, flags, i = [], {}, 0
    while i < len(argv):
        if argv[i] in VALUED:
            if i + 1 >= len(argv) or argv[i + 1] in VALUED:
                raise ValueError(f"{argv[i]} needs a value")
            flags[argv[i]] = argv[i + 1]
            i += 2
        else:
            pos.append(argv[i])
            i += 1
    return pos, flags


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--selftest":
        return selftest()
    try:
        args, fl = split_args(argv)
        cmd = args[0] if args else ""
        if cmd == "new" and len(args) > 1:
            print(new(args[1]), end="")
            return 0
        if len(args) < 2:
            print(__doc__)
            return 2
        file = Path(args[1])
        if not file.is_file():
            print(f"no file {file}: make one with  python canon.py new \"<project>\" > {file}")
            return 2
        text = file.read_text(encoding="utf-8", errors="replace")
        if cmd == "check":
            bad = check(text)
            print("\n".join(bad) or "CANON OK")
            return 1 if bad else 0
        if cmd == "merge" and len(args) > 2:
            if not Path(args[2]).is_file():
                print(f"no file {args[2]}: write the changed lines there first")
                return 2
            out_text, notes = merge_canon(text, Path(args[2]).read_text(encoding="utf-8", errors="replace"))
            out = Path(fl.get("-o") or file)
            out.write_text(out_text, encoding="utf-8")
            print("\n".join(notes) or "no changes")
            print(f"wrote {out}")
            return 0
        if cmd == "branch" and len(args) > 3:
            if not fl.get("--why"):
                print("give --why \"<reason>\": the reason is what the next chat needs")
                return 2
            out_text, node = branch(text, args[2], args[3], fl["--why"], fl.get("--from"), fl.get("--files", ""))
            file.write_text(out_text, encoding="utf-8")
            print(node)
            return 0
        if cmd == "mark" and len(args) > 3:
            file.write_text(mark(text, args[2], args[3], fl.get("--why", "")), encoding="utf-8")
            print(f"{args[2]}: {args[3]}")
            return 0
        if cmd == "tree":
            print(tree(text, args[2] if len(args) > 2 else ""))
            return 0
        if cmd == "graph":
            print(graph(text, args[2] if len(args) > 2 else ""))
            return 0
        if cmd == "path" and len(args) > 2:
            print(path(text, args[2]))
            return 0
        if cmd == "recall" and len(args) > 2:
            print(recall(text, args[2:]))
            return 0
        if cmd == "packet":
            print(packet(text, int(fl.get("--words", "160"))))
            return 0
    except ValueError as e:
        print(f"canon: {e}")
        return 2
    except OSError as e:
        print(f"canon: cannot write: {e}. Write to /mnt/user-data/outputs/ or the current folder instead.")
        return 2
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
