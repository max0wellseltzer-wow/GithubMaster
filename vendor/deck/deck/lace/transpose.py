"""transpose: one edit, told once, applied everywhere the same text sits (output tokens are the dearest kind).

After an Edit (or each edit of a MultiEdit), the old text is looked up in the rest of the repo. If the exact same
text sits elsewhere, the edit is remembered as E<n> and the model is told once where, and that one command
`deck lace transpose apply E<n>` makes the same change at every place. That removes the N more Edit calls (N turns,
N copies of old and new written as output) the model would spend repeating a change it already wrote.

Source: Coccinelle semantic patches (https://coccinelle.lip6.fr/): write a change once, apply it across a code base;
Refazer (Rolim et al., ICSE 2017, "Learning syntactic program transformations from examples"): learn the edit from one
example. This brace is the plain, exact-text case of both: no pattern, no learning, only identical text.

Escape: the note is advice; ignore it and nothing happens. `apply --only FILE...` limits the change. `show` is a dry
run (a unified diff). Apply refuses when a chosen file no longer holds the text.
Risk: identical text can mean different things in different places; the note lists the places so the model can
choose, and nothing is changed until the model runs apply.
Cost in the hook: one `git grep -F -l` (2 s cap, 200 files cap) per edit with old text of 25+ characters.
"""
import difflib
import os
import subprocess
import time

from . import common, setting

NAME = "transpose"
ABOUT = "an edit whose old text sits elsewhere too: told once, and `deck lace transpose apply E<n>` does the rest"
STORE = "transpose.json"
KEEP = 60
MAX_BYTES = 2_000_000


def spots(text: str, old: str, new: str) -> list:
    """Start offsets of `old` in `text`, skipping any that lie inside an occurrence of `new` (an edit whose new
    text contains the old one must not be counted, or applied, twice)."""
    masks = []
    if new and old in new:
        i = text.find(new)
        while i >= 0:
            masks.append((i, i + len(new)))
            i = text.find(new, i + max(1, len(new)))
    out, i = [], text.find(old)
    while i >= 0:
        if not any(a <= i and i + len(old) <= b for a, b in masks):
            out.append(i)
        i = text.find(old, i + len(old))
    return out


def _read(fp: str):
    try:
        if os.path.getsize(fp) > MAX_BYTES:
            return None
        with open(fp, encoding="utf-8", newline="") as f:
            return f.read()
    except (OSError, UnicodeDecodeError):
        return None


def _write(fp: str, text: str) -> None:
    tmp = fp + f".{os.getpid()}.transpose.tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    try:
        os.chmod(tmp, os.stat(fp).st_mode & 0o7777)
    except OSError:
        pass
    os.replace(tmp, fp)


def _replaced(text: str, old: str, new: str) -> tuple:
    at = spots(text, old, new)
    if not at:
        return text, 0
    parts, prev = [], 0
    for i in at:
        parts += [text[prev:i], new]
        prev = i + len(old)
    parts.append(text[prev:])
    return "".join(parts), len(at)


def find_sites(top: str, old: str, new: str) -> list:
    """[{"file": rel, "lines": [n, ...]}] for every file under `top` holding `old` (not inside `new`)."""
    first = next((ln.strip() for ln in old.splitlines() if ln.strip()), "")
    if not first:
        return []
    try:
        p = subprocess.run(["git", "-C", top, "grep", "-F", "-l", "-I", "--untracked", "-e", first],
                           capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=float(setting(NAME, "timeout", 2.0)))
    except (OSError, subprocess.SubprocessError):
        return []
    if p.returncode not in (0, 1):
        return []
    out = []
    for rel in p.stdout.splitlines()[:int(setting(NAME, "max_files", 200))]:
        text = _read(os.path.join(top, rel))
        if text is None or old not in text:
            continue
        at = spots(text, old, new)
        if at:
            out.append({"file": rel.replace("\\", "/"), "lines": [text.count("\n", 0, i) + 1 for i in at]})
    return out


def _edits(ev) -> list:
    if ev.tool == "Edit":
        return [ev.inp]
    if ev.tool == "MultiEdit":
        return [e for e in ev.inp.get("edits") or [] if isinstance(e, dict)]
    return []


def _where(sites: list, cap: int = 6) -> str:
    flat = [f"{s['file']}:{n}" for s in sites for n in s["lines"]]
    return ", ".join(flat[:cap]) + (" …" if len(flat) > cap else "")


def post_tool(ev):
    edits = _edits(ev)
    fp = str(ev.inp.get("file_path") or "")
    if not edits or not fp:
        return None
    fp = fp if os.path.isabs(fp) else os.path.join(ev.cwd or ".", fp)
    top = common.root(os.path.dirname(fp))
    if not top:
        return None
    seen = common.sess_load(ev.sid, NAME)
    notes = []
    for e in edits:
        old, new = str(e.get("old_string") or ""), str(e.get("new_string") or "")
        if len(old) < int(setting(NAME, "min_chars", 25)) or not old.strip() or old == new:
            continue
        key = common.digest(top, old, new)
        if key in seen:
            continue
        sites = find_sites(top, old, new)
        if not sites:
            continue
        db = common.load(STORE, {})
        n = int(db.get("next", 1))
        eid = f"E{n}"
        rows = db.get("edits") or {}
        rows[eid] = {"old": old, "new": new, "root": top, "sites": sites, "t": round(time.time()),
                     "sid": ev.sid[:12], "from": os.path.relpath(fp, top).replace("\\", "/")}
        for k in sorted(rows, key=lambda k: rows[k].get("t", 0))[:max(0, len(rows) - KEEP)]:
            rows.pop(k, None)
        common.save(STORE, {"next": n + 1, "edits": rows})
        seen[key] = eid
        count = sum(len(s["lines"]) for s in sites)
        notes.append(f"DECK transpose: the same text is at {count} more place{'s' * (count != 1)} "
                     f"({_where(sites)}). To change them all in one call: deck lace transpose apply {eid} "
                     f"(dry run: deck lace transpose show {eid}; some files only: --only FILE...)")
    if not notes:
        return None
    common.sess_save(ev.sid, NAME, seen)
    return {"context": "\n".join(notes)}


# ---- cli ----

def _get(eid: str):
    row = (common.load(STORE, {}).get("edits") or {}).get(eid)
    if not row:
        print(f"transpose: no edit {eid} (see: deck lace transpose list)")
    return row


def _chosen(row: dict, only: list) -> list:
    if not only:
        return [s["file"] for s in row["sites"]]
    want = set()
    for f in only:
        a = os.path.abspath(f) if not os.path.isabs(f) else f
        want.add(os.path.relpath(a, row["root"]).replace("\\", "/") if os.path.exists(a) else f.replace("\\", "/"))
    return [s["file"] for s in row["sites"] if s["file"] in want]


def show(eid: str, only=None) -> int:
    row = _get(eid)
    if not row:
        return 1
    total = 0
    for rel in _chosen(row, only or []):
        text = _read(os.path.join(row["root"], rel))
        if text is None:
            print(f"# {rel}: cannot read")
            continue
        after, n = _replaced(text, row["old"], row["new"])
        if not n:
            print(f"# {rel}: no longer holds the text")
            continue
        total += n
        print("".join(difflib.unified_diff(text.splitlines(True), after.splitlines(True), f"a/{rel}", f"b/{rel}")),
              end="")
    print(f"# {eid}: {total} site{'s' * (total != 1)} would change")
    return 0


def apply(eid: str, only=None) -> int:
    row = _get(eid)
    if not row:
        return 1
    files = _chosen(row, only or [])
    if not files:
        print(f"transpose: {eid} has no site in the files named")
        return 1
    plan, missing = [], []
    for rel in files:
        fp = os.path.join(row["root"], rel)
        text = _read(fp)
        after, n = _replaced(text, row["old"], row["new"]) if text is not None else ("", 0)
        if not n:
            missing.append(rel)
        else:
            plan.append((fp, after, n))
    if missing:
        print(f"transpose: refused, no longer holds the text: {', '.join(missing)} "
              f"(skip them: --only the other files)")
        return 1
    for fp, after, _ in plan:
        _write(fp, after)
    sites = sum(n for _, _, n in plan)
    db = common.load(STORE, {})
    if eid in (db.get("edits") or {}):
        db["edits"][eid]["applied"] = round(time.time())
        common.save(STORE, db)
    print(f"applied {eid}: {sites} site{'s' * (sites != 1)} in {len(plan)} file{'s' * (len(plan) != 1)}")
    return 0


def cli(args: list) -> int:
    cmd = args[0] if args else "list"
    if cmd == "list":
        rows = (common.load(STORE, {}).get("edits") or {})
        if not rows:
            print("transpose: no edits remembered")
        for eid, r in sorted(rows.items(), key=lambda kv: kv[1].get("t", 0)):
            n = sum(len(s["lines"]) for s in r.get("sites", []))
            first = next((ln.strip() for ln in r["old"].splitlines() if ln.strip()), "")[:60]
            state = "applied" if r.get("applied") else "open"
            print(f"{eid} {state}: {n} sites in {len(r.get('sites', []))} files, from {r.get('from')}: {first}")
        return 0
    if cmd in ("show", "apply") and len(args) >= 2:
        only = args[args.index("--only") + 1:] if "--only" in args else []
        return (show if cmd == "show" else apply)(args[1], only)
    print("usage: deck lace transpose list | show ID [--only FILE...] | apply ID [--only FILE...]")
    return 2
