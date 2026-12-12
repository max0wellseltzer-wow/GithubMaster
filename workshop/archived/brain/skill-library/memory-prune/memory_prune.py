"""memory_prune - decide what a memory folder should FORGET (backs the memory-prune skill; reverses memory-gate's save angle).

Reads a memory folder (*.md files with frontmatter + a MEMORY.md index whose bullet lines carry one or more
`[Title](file.md)` links, e.g. `- [A](a.md) · [B](b.md) — hook`) and returns a REVIEW list, one reason per item.
It never deletes, moves or edits anything: every file is opened 'r'.

  index-missing-file   index line points at a file that is not there
  unindexed-file       a memory file no index line points at
  dangling-link        [[name]] that matches no memory name or file stem
  missing-path         an absolute path named in a memory no longer exists on disk
  missing-symbol       a --flag or func( named on the same line as an existing .py path is not in that file
  superseded           a memory marks itself or a sibling SUPERSEDED / REMOVED / RETIRED / CLOSED / replaced by
  same-topic           files whose names differ only by version or date (one probably supersedes the other)
  near-duplicate       two memories whose token sets overlap (Jaccard >= --dup)

Paths are checked only when they resolve to an absolute path (C:\\..., /c/..., ~/...; off Windows also /any/path,
while a /c/ Git-Bash drive path is unchecked there); bare `name.py` tokens and
paths with placeholders are COUNTED as unchecked, so the report says what it could not check.

    python memory_prune.py <memory_dir> [--dup 0.5] [--top 40] [--also-names <skills_dir>]
    python memory_prune.py <memory_dir> --cost     # per-session token cost of the index + trimmable lines
    python memory_prune.py --selftest
"""
from __future__ import annotations

import hashlib
import os
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
SK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SK / "skill-finder"))
from find_skill import _tokens  # noqa: E402  (sibling skill)

INDEX_BULLET = re.compile(r"^\s*[-*]\s*(.*\[[^\]]+\]\([^)]+\.md\).*)$")   # a bullet that carries >= 1 memory link
INDEX_LINK = re.compile(r"\[([^\]]+)\]\(([^)]+\.md)\)")
WIKI = re.compile(r"\[\[([^\]|#]+)(?:[|#][^\]]*)?\]\]")
WINPATH = re.compile(r"\b[A-Za-z]:[\\/][^\s`'\"<>|,;()\[\]]+")
# Off Windows any /dir/... is a real absolute path (a temp folder is /tmp/..., not C:\...); on Windows only ~/ and /c/.
POSIX = re.compile(r"(?<![\w.:/\\])(?:~/|/[a-z]/" + ("" if os.name == "nt" else r"|/(?=[\w.-]+/)")
                   + r")[^\s`'\"<>|,;()\[\]]+")
PYTOK = re.compile(r"(?<![\w\\/.-])[\w-]+\.py\b")
FLAG = re.compile(r"(?<![\w-])--[a-z][\w-]+")
FUNC = re.compile(r"\b([a-z_][a-z0-9_]{2,})\(")
DEAD = re.compile(r"\b(SUPERSEDED|REMOVED|RETIRED|CLOSED|OBSOLETE|DEPRECATED|replaced by|superseded by)\b")
HOOK_DEAD = re.compile(r"^[\s\-—–:]*(?:[\w.]+:\s*)?(SUPERSEDED|CLOSED|RETIRED|OBSOLETE|DEPRECATED)\b")
PLACEHOLDER = re.compile(r"[<>*{}$%]|\.\.\.")
VERSION_DATE = re.compile(r"(-v\d+|-\d{4}-\d{2}-\d{2}|-\d{2}-\d{2})+$")
DATE = re.compile(r"\b(\d{4}-\d{2}-\d{2})|\b(\d{2}-\d{2})\b")


def _frontmatter(text: str):
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end < 0:
        return {}, text
    fm = {}
    for ln in text[3:end].splitlines():
        m = re.match(r"\s*([A-Za-z_]+):\s*(.*)$", ln)
        if m and m.group(1) not in fm:
            fm[m.group(1)] = m.group(2).strip().strip('"')
    return fm, text[end + 4:]


def index_entries(line: str, lineno: int = 0) -> list:
    """Every [Title](file.md) link on one index bullet line, each as {line, title, file, hook}. The index packs two or
    three links per line ('- [A](a.md) · [B](b.md) — hook'); reading only the first made the 2026-10-24 survey report
    25 unindexed files that were all indexed. The hook is the text after the last link, shared by that line's links."""
    m = INDEX_BULLET.match(line)
    if not m:
        return []
    links = list(INDEX_LINK.finditer(m.group(1)))
    hook = m.group(1)[links[-1].end():].strip()
    return [{"line": lineno, "title": lk.group(1), "file": lk.group(2).strip(), "hook": hook} for lk in links]


def load(folder) -> dict:
    root = Path(folder)
    if not root.is_dir():
        raise ValueError(f"not a folder: {folder}")
    mems = {}
    for p in sorted(root.glob("*.md")):
        if p.name == "MEMORY.md":
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        fm, body = _frontmatter(text)
        mems[p.name] = {"name": fm.get("name", p.stem), "desc": fm.get("description", ""),
                        "modified": fm.get("modified", ""), "text": text, "body": body}
    index = []
    idx = root / "MEMORY.md"
    if idx.is_file():
        for i, ln in enumerate(idx.read_text(encoding="utf-8-sig", errors="replace").splitlines(), 1):
            index += index_entries(ln, i)                 # -sig: PS 5.1 writes a BOM, which would hide line 1
    return {"root": root, "mems": mems, "index": index, "has_index": idx.is_file()}


GONE = re.compile(r"\b(deleted|removed|gone|no longer exists?)\b", re.I)


def _resolve(raw: str):
    """Absolute Path for a raw path token, or None when it cannot be checked honestly."""
    s = raw.replace("\\\\", "\\").rstrip(".:!?'\"`)")
    if PLACEHOLDER.search(s):
        return None
    if re.match(r"^[A-Za-z]:", s):
        try:
            os.listdir(s[:2] + "\\")
        except OSError:
            return None                               # drive absent or not ready: cannot check, do not guess
    if s.startswith("~/"):
        return Path(os.path.expanduser(s))
    m = re.match(r"^/([a-z])/(.*)$", s)
    if m:                                             # Git-Bash /c/... means drive C: only on Windows
        return Path(f"{m.group(1).upper()}:/{m.group(2)}") if os.name == "nt" else None
    if s.startswith("/") and os.name != "nt":
        return Path(s)
    if re.match(r"^[A-Za-z]:[\\/]", s):
        return Path(s)
    return None


def _jac(a, b):
    return len(a & b) / len(a | b) if a or b else 0.0


def scan(folder, dup: float = 0.5, also_names=None) -> dict:
    """also_names: optional folder whose subfolder names also count as valid [[link]] targets (e.g. a skills dir)."""
    db = load(folder)
    mems, index = db["mems"], db["index"]
    items = []
    indexed = {e["file"] for e in index}
    for e in index:
        if e["file"] not in mems:
            items.append({"kind": "index-missing-file", "files": ["MEMORY.md"],
                          "reason": f"index line {e['line']} '{e['title']}' points at {e['file']}, which is missing"})
    if db["has_index"]:
        for f in mems:
            if f not in indexed:
                items.append({"kind": "unindexed-file", "files": [f],
                              "reason": "no MEMORY.md line points here, so no session will ever load it"})
    names = {m["name"].lower() for m in mems.values()} | {Path(f).stem.lower() for f in mems}
    if also_names and Path(also_names).is_dir():
        names |= {p.name.lower() for p in Path(also_names).iterdir() if p.is_dir()}
    checked = unchecked = 0
    for f, m in mems.items():
        for link in sorted(set(WIKI.findall(m["text"]))):
            if link.strip().lower() not in names and Path(link.strip()).stem.lower() not in names:
                items.append({"kind": "dangling-link", "files": [f], "reason": f"[[{link}]] matches no memory"})
        seen = set()
        for ln in m["text"].splitlines():
            raws = WINPATH.findall(ln) + POSIX.findall(ln)
            covered = " ".join(raws)
            unchecked += sum(1 for t in PYTOK.findall(ln) if t not in covered)
            for raw in raws:
                p = _resolve(raw)
                nxt = ln[ln.find(raw) + len(raw): ln.find(raw) + len(raw) + 1]
                if p is None or nxt in "<{*$%":
                    unchecked += 1                    # placeholder, unmounted drive, or templated name
                    continue
                if str(p) in seen:
                    continue
                seen.add(str(p))
                if not p.exists() and nxt == " " and p.parent.is_dir() and any(
                        e.name.startswith(p.name + " ") for e in p.parent.iterdir()):
                    tail = ln[ln.find(raw) + len(raw):].split()[:4]
                    if any(Path(str(p) + " " + " ".join(tail[:k])).exists() for k in range(1, len(tail) + 1)):
                        checked += 1                  # a path with spaces, found whole
                    else:
                        unchecked += 1                # cut at a space and ambiguous: do not guess
                    continue
                checked += 1
                if not p.exists() and GONE.search(ln):
                    continue                          # the memory itself already says it is gone
                if not p.exists():
                    items.append({"kind": "missing-path", "files": [f], "reason": f"names {raw} - not on disk"})
                elif p.is_file() and p.suffix == ".py":
                    src = p.read_text(encoding="utf-8", errors="replace")
                    for sym in sorted(set(FLAG.findall(ln)) | {s + "(" for s in FUNC.findall(ln)}):
                        probe = sym if sym.startswith("--") else "def " + sym
                        checked += 1
                        if probe not in src:
                            items.append({"kind": "missing-symbol", "files": [f],
                                          "reason": f"names {sym} beside {p.name}, which no longer has it"})
    stems = {Path(f).stem.lower(): f for f in mems}
    for f, m in mems.items():
        head = " ".join([m["desc"]] + m["body"].splitlines()[:6])
        for hit in DEAD.finditer(head):
            ctx = head[max(0, hit.start() - 80): hit.end() + 80]
            others = sorted({stems[s] for s in stems if s != Path(f).stem.lower() and s in ctx.lower()})
            items.append({"kind": "superseded", "files": [f] + others,
                          "reason": f"says '{hit.group(1)}': ...{' '.join(ctx.split())}..."})
            break
    for e in index:
        hit = DEAD.search(e["hook"])
        if hit and e["file"] in mems and not any(i["kind"] == "superseded" and i["files"][0] == e["file"] for i in items):
            items.append({"kind": "superseded", "files": [e["file"]],
                          "reason": f"index hook says '{hit.group(1)}': {e['hook'][:120]}"})
    groups = {}
    for f in mems:
        base = VERSION_DATE.sub("", Path(f).stem.lower())
        if base != Path(f).stem.lower():
            groups.setdefault(base, []).append(f)
    for f in mems:
        b = Path(f).stem.lower()
        if b in groups:
            groups[b].append(f)
    for base, fs in sorted(groups.items()):
        if len(fs) > 1:
            dates = {f: (mems[f]["modified"][:10] or "?") for f in fs}
            items.append({"kind": "same-topic", "files": sorted(fs),
                          "reason": f"same topic '{base}', versions/dates differ ({', '.join(f'{k}={v}' for k, v in sorted(dates.items()))}) - keep the live one"})
    toks = {f: set(_tokens(m["body"])) for f, m in mems.items()}
    fl = sorted(mems)
    for i, a in enumerate(fl):
        for b in fl[i + 1:]:
            j = _jac(toks[a], toks[b])
            if j >= dup and min(len(toks[a]), len(toks[b])) >= 5:
                items.append({"kind": "near-duplicate", "files": [a, b], "reason": f"token Jaccard {j:.2f}"})
    counts = {}
    for it in items:
        counts[it["kind"]] = counts.get(it["kind"], 0) + 1
    return {"items": items, "counts": counts, "n_memories": len(mems), "n_index": len(index),
            "n_index_lines": len({e["line"] for e in index}),
            "paths_checked": checked, "paths_unchecked": unchecked}


def render(r, top: int = 40) -> str:
    out = [f"memory-prune REVIEW (read-only) - {r['n_memories']} memories, {r['n_index']} index links on "
           f"{r.get('n_index_lines', r['n_index'])} lines, "
           f"{r['paths_checked']} paths/symbols checked, {r['paths_unchecked']} could not be checked"]
    out.append("counts: " + (", ".join(f"{k}={v}" for k, v in sorted(r["counts"].items())) or "none - nothing to forget"))
    for it in r["items"][:top]:
        out.append(f"  [{it['kind']}] {', '.join(it['files'])}: {it['reason']}")
    if len(r["items"]) > top:
        out.append(f"  ... {len(r['items']) - top} more (raise --top)")
    return "\n".join(out)


def cost(folder, r=None) -> dict:
    """What the memory folder costs per session: only MEMORY.md is auto-loaded; other files load when read.
    Tokens are estimated at 4 bytes each. 'trimmable' = index lines whose own hook opens with a dead status
    ("SUPERSEDED by v3", "D72: SUPERSEDED", "CLOSED: ...") - a hook that only mentions some other rule being
    REMOVED ("D70 REMOVED (D160)...") is live and is not counted. Read-only, like scan()."""
    folder = Path(folder)
    idx = folder / "MEMORY.md"
    lines = idx.read_text(encoding="utf-8-sig").splitlines() if idx.exists() else []  # -sig: PS 5.1 writes a BOM
    trim = [ln for ln in lines if (ents := index_entries(ln)) and HOOK_DEAD.match(ents[0]["hook"])]
    other = [p for p in folder.glob("*.md") if p.name != "MEMORY.md"]
    ib = len("\n".join(lines).encode("utf-8"))
    tb = len("\n".join(trim).encode("utf-8"))
    return {"index_lines": len(lines), "index_bytes": ib, "index_tokens": ib // 4,
            "on_demand_files": len(other), "on_demand_bytes": sum(p.stat().st_size for p in other),
            "trimmable_lines": trim, "trimmable_bytes": tb, "trimmable_tokens": tb // 4}


def render_cost(c) -> str:
    out = [f"memory cost: index {c['index_lines']} lines, {c['index_bytes']} bytes, ~{c['index_tokens']} tokens "
           "loaded EVERY session (cached after the first message)",
           f"  on demand only: {c['on_demand_files']} files, {c['on_demand_bytes']} bytes, "
           f"~{c['on_demand_bytes'] // 4} tokens - cost nothing unless opened",
           f"  trimmable (index lines whose hook opens SUPERSEDED/CLOSED/RETIRED...): "
           f"{len(c['trimmable_lines'])} lines, ~{c['trimmable_tokens']} tokens"]
    out += [f"    {ln[:110]}" for ln in c["trimmable_lines"]]
    return "\n".join(out)


def _digest(folder):
    h = hashlib.sha256()
    for p in sorted(Path(folder).rglob("*")):
        if p.is_file():
            h.update(p.name.encode() + p.read_bytes())
    return h.hexdigest()


def _selftest() -> bool:
    import random
    import tempfile
    rng = random.Random("memory_prune/selftest")
    ok = {}
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        tool = d / "tool.py"
        tool.write_text("def real_fn():\n    pass\n# --real-flag\n", encoding="utf-8")
        words = ["alpha", "bravo", "charlie", "delta", "echo", "foxtrot", "golf", "hotel", "india", "juliet"]
        filler = " ".join(rng.choice(words) + str(rng.randrange(50)) for _ in range(40))

        def mem(name, body, desc="d"):
            (d / f"{name}.md").write_text(f"---\nname: {name}\ndescription: {desc}\n---\n{body}\n", encoding="utf-8")
        mem("clean", "Uses " + str(tool) + " with --real-flag and real_fn( ok. Bare helper.py mentioned. " + filler[::-1])
        mem("rotten", f"Run {d / 'vanished.py'} then {tool} --ghost-flag. See [[nobody-here]] and [[clean]].")
        mem("rules-v1", "Old rules. SUPERSEDED by rules-v2 on 10-12.")
        mem("rules-v2", "The live rules, in force.")
        mem("twin-a", "twin text shared " + filler)
        mem("twin-b", "twin text shared " + filler + " extra")
        mem("orphan", "nobody indexes me, unique words zulu yankee xray whiskey victor")
        mem("packed-a", "kilo lima mike november oscar")
        mem("packed-b", "romeo sierra tango uniform")
        hooks = {"rules-v1": "— D9: SUPERSEDED by rules-v2; history only",
                 "rules-v2": "— D8 REMOVED (D10): the live rules, in force"}
        (d / "MEMORY.md").write_text("\n".join(f"- [{n}]({n}.md) {hooks.get(n, '- hook')}" for n in
                                               ["clean", "rotten", "rules-v1", "rules-v2", "twin-a", "twin-b", "lost"])
                                     + "\n- [packed-a](packed-a.md) · [packed-b](packed-b.md) — two links on one line",
                                     encoding="utf-8")
        before = _digest(d)
        r = scan(d)
        after = _digest(d)
        kinds = {(it["kind"], it["files"][0]) for it in r["items"]}
        ok["index line to a missing file and an unindexed file are both flagged"] = (
            ("index-missing-file", "MEMORY.md") in kinds and ("unindexed-file", "orphan.md") in kinds)
        ok["two links packed on one index line are both indexed (survey 2026-10-24: 25 false 'unindexed')"] = (
            not any(k == "unindexed-file" and f.startswith("packed-") for k, f in kinds)
            and r["n_index"] == 9 and r["n_index_lines"] == 8)
        ok["[[nobody-here]] is dangling, [[clean]] is not"] = (
            sum(1 for it in r["items"] if it["kind"] == "dangling-link") == 1
            and "nobody-here" in next(it["reason"] for it in r["items"] if it["kind"] == "dangling-link"))
        miss = [it for it in r["items"] if it["kind"] in ("missing-path", "missing-symbol")]
        ok["missing absolute path and missing --flag flagged; existing path/flag/function are not"] = (
            {it["kind"] for it in miss} == {"missing-path", "missing-symbol"} and len(miss) == 2
            and all(it["files"] == ["rotten.md"] for it in miss))
        ok["bare helper.py is counted as unchecked, not guessed"] = r["paths_unchecked"] >= 1
        ok["SUPERSEDED pair and same-topic versions are flagged together"] = any(
            it["kind"] == "superseded" and it["files"] == ["rules-v1.md", "rules-v2.md"] for it in r["items"]) and any(
            it["kind"] == "same-topic" and it["files"] == ["rules-v1.md", "rules-v2.md"] for it in r["items"])
        ok["planted near-duplicate found, clean file not paired with the orphan"] = (
            any(it["kind"] == "near-duplicate" and it["files"] == ["twin-a.md", "twin-b.md"] for it in r["items"])
            and not any(it["kind"] == "near-duplicate" and "orphan.md" in it["files"] for it in r["items"]))
        c = cost(d, r)
        ok["cost: index tokens counted, 'D9: SUPERSEDED' hook trimmable, live 'D8 REMOVED' hook not"] = (
            c["index_lines"] == 8 and c["index_tokens"] > 0
            and any("rules-v1.md" in ln for ln in c["trimmable_lines"])
            and not any("rules-v2.md" in ln for ln in c["trimmable_lines"]))
        after = _digest(d)
        ok["read-only: folder bytes identical after the scan"] = before == after
    try:
        scan(Path(td) / "no-such-folder")
        ok["planted bad input (missing folder) is rejected"] = False
    except ValueError:
        ok["planted bad input (missing folder) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"  planted folder: {r['counts']}")
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    folder, dup, top, also = argv[0], 0.5, 40, None
    if "--also-names" in argv:
        also = argv[argv.index("--also-names") + 1]
    if "--dup" in argv:
        dup = float(argv[argv.index("--dup") + 1])
    if "--top" in argv:
        top = int(argv[argv.index("--top") + 1])
    r = scan(folder, dup=dup, also_names=also)
    print(render_cost(cost(folder, r)) if "--cost" in argv else render(r, top=top))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
