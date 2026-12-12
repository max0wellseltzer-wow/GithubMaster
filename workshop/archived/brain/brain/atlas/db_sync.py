"""Brings what people did on the published Atlas back into git: python -B db_sync.py <file.json> [--dry-run].

<file.json> holds the db lists Claude saved from ArtifactData `list` on the collections fixes, classes and notes, as
{"fixes": [...], "classes": [...], "notes": [...]}. Each list may hold docs as {"id", "data": {...}}, as {"id", ...fields}
or be a dict {id: fields}. A lone list whose docs carry a "path" like "fixes/<id>" works too.

- fixes/{skill} {add, remove}     -> overrides.json "fixes" (only class ids the taxonomy knows)
- classes/{id} {label, family, kw, members} -> a new class in taxonomy.json, its members added through overrides fixes
- notes/{id} {skill, text, at}    -> notes.jsonl, one line each, by "max"; user ids are never written

Prints one line per change and a summary. Empty lists change nothing; it never deletes anything, here or in the db.
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import json  # noqa: E402
import re  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
COLLS = ("fixes", "classes", "notes")


def docs(raw) -> dict:
    """{collection: {id: fields}} from any of the accepted shapes."""
    out = {c: {} for c in COLLS}

    def put(coll, did, val):
        if coll in out and did and isinstance(val, dict):
            out[coll][str(did)] = val.get("data") if isinstance(val.get("data"), dict) else val

    if isinstance(raw, list):
        for d in raw:
            if isinstance(d, dict) and "/" in str(d.get("path", "")):
                coll, did = str(d["path"]).strip("/").split("/", 1)
                put(coll, did, d)
        return out
    for coll in COLLS:
        v = raw.get(coll) if isinstance(raw, dict) else None
        if isinstance(v, dict) and isinstance(v.get("docs"), list):
            v = v["docs"]
        if isinstance(v, list):
            for d in v:
                if isinstance(d, dict):
                    put(coll, d.get("id") or str(d.get("path", "")).rsplit("/", 1)[-1], d)
        elif isinstance(v, dict):
            for did, d in v.items():
                put(coll, did, d)
    return out


def _strs(v) -> list:
    return [str(x) for x in v] if isinstance(v, list) else []


def sync(raw, here: Path = HERE, dry: bool = False) -> list:
    """Applies the lists to here/{overrides.json, taxonomy.json, notes.jsonl}. Returns the change lines."""
    D = docs(raw)
    taxp, ovp, notep = here / "taxonomy.json", here / "overrides.json", here / "notes.jsonl"
    tax = json.loads(taxp.read_text(encoding="utf-8"))
    ov = json.loads(ovp.read_text(encoding="utf-8")) if ovp.is_file() else {}
    fixes = ov.setdefault("fixes", {})
    known = {c["id"] for f in tax["families"] for c in f["classes"]} | {"other", "sci-other"}
    fam = {f["id"]: f for f in tax["families"]}
    log, tax_changed, ov_changed = [], False, False

    for cid, v in sorted(D["classes"].items()):
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,40}", cid) or v.get("family") not in fam:
            log.append(f"skip class {cid}: bad id or unknown family")
            continue
        if cid not in known:
            fam[v["family"]]["classes"].append({"id": cid, "label": str(v.get("label") or cid)[:60], "from_index": [],
                                                "name_kw": "", "kw": str(v.get("kw") or "")[:200]})
            known.add(cid)
            tax_changed = True
            log.append(f"class {cid} added to {v['family']}")
        for m in _strs(v.get("members")):
            fx = fixes.setdefault(m, {"add": [], "remove": []})
            if cid not in fx["add"]:
                fx["add"].append(cid)
                ov_changed = True

    for name, v in sorted(D["fixes"].items()):
        add = [c for c in _strs(v.get("add")) if c in known]
        rem = [c for c in _strs(v.get("remove")) if c in known]
        cur = fixes.get(name, {"add": [], "remove": []})
        new = {"add": sorted(set(cur.get("add", [])) | set(add)), "remove": sorted(set(rem))}
        new["add"] = [c for c in new["add"] if c not in new["remove"]]
        if new != cur:
            fixes[name] = new
            ov_changed = True
            log.append(f"fix {name}: +{','.join(new['add']) or '-'} -{','.join(new['remove']) or '-'}")

    have = set()
    if notep.is_file():
        for ln in notep.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                have.add(json.loads(ln).get("id"))
            except (ValueError, AttributeError):
                pass
    lines = []
    for nid, v in sorted(D["notes"].items(), key=lambda x: str(x[1].get("at", ""))):
        text = str(v.get("text") or "").strip()[:2000]
        if nid in have or not text or not v.get("skill"):
            continue
        lines.append(json.dumps({"id": nid, "skill": str(v["skill"]), "text": text, "by": "max",
                                 "at": str(v.get("at") or "")[:25]}, ensure_ascii=False))
        log.append(f"note on {v['skill']}")

    if not dry:
        if tax_changed:
            taxp.write_text(json.dumps(tax, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        if ov_changed:
            ovp.write_text(json.dumps(ov, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
        if lines:
            with notep.open("a", encoding="utf-8", newline="\n") as fh:
                fh.write("".join(ln + "\n" for ln in lines))
    return log


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    dry = "--dry-run" in args
    files = [a for a in args if a != "--dry-run"]
    if len(files) != 1:
        print(__doc__.strip().splitlines()[0])
        return 2
    log = sync(json.loads(Path(files[0]).read_text(encoding="utf-8")), dry=dry)
    for ln in log:
        print(ln)
    print(f"{'DRY RUN, ' if dry else ''}{len(log)} change(s)" if log else "NO CHANGES")
    return 0


if __name__ == "__main__":
    sys.exit(main())
