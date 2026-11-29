"""chain_query - read hash-chained *.chain.jsonl ledgers through the chain verifier, then filter and print rows.

A chain entry is {"seq", "kind", "time_utc", "body", "prev", "hash"}; hash = sha256 of the canonical JSON of the
entry without "hash" (sort_keys, separators (",", ":"), ensure_ascii False); prev links to the previous hash, the
first prev is 64 zeros. Sealed segments <chain>.<first>-<last>.sealed beside the live file are read first.

    python chain_query.py PATH [PATH ...] [--kind K]... [--where FIELD=REGEX]... [--label REGEX]
                          [--since ISO] [--until ISO] [--last N] [--count] [--width 160] [--json] [--no-verify]
    python chain_query.py --selftest

PATH is a chain file or a folder (every *.chain.jsonl in it). FIELD is a dotted path into the entry, e.g.
body.label or kind; a bare name means body.<name>. --label matches body.label/by/project/run_id.
Exit: 0 every chain verified, 3 a chain is BROKEN or TORN (rows still printed, tagged UNVERIFIED), 2 bad args.
Read-only: opens files for reading only, never creates, locks or touches a chain.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

GENESIS = "0" * 64
SECRET = re.compile(r"(sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[A-Z0-9]{16}"
                    r"|xox[abposr]-[A-Za-z0-9-]{10,}|\b[PA]K[A-Z0-9]{16,}\b|[\w.+-]+@[\w-]+\.[\w.-]+)")


def mask(s: str) -> str:
    return SECRET.sub(lambda m: f"<masked {len(m.group(0))}>", s)


def canonical(obj: dict) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def entry_hash(e: dict) -> str:
    return hashlib.sha256(canonical({k: v for k, v in e.items() if k != "hash"}).encode("utf-8")).hexdigest()


def parse_time(s: str) -> datetime:
    t = datetime.fromisoformat(s.strip().replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def _lines(path: Path) -> tuple[list[str], bool]:
    text = path.read_bytes().decode("utf-8", errors="replace")
    torn = bool(text) and not text.endswith("\n")
    lines = [ln for ln in text.split("\n") if ln.strip()]
    return (lines[:-1] if torn else lines), torn


def load(path: Path, verify: bool = True) -> dict:
    """-> {"name", "entries", "status": VERIFIED|BROKEN|TORN|UNCHECKED, "why"}"""
    files = sorted(path.parent.glob(path.name + ".*-*.sealed")) + [path]
    entries, why, status, torn_any = [], "", "UNCHECKED", False
    for f in files:
        lines, torn = _lines(f)
        torn_any |= torn and f == path
        for i, ln in enumerate(lines):
            try:
                entries.append(json.loads(ln))
            except json.JSONDecodeError:
                why = why or f"{f.name}: line {i + 1} is not JSON"
    if verify:
        prev = GENESIS
        for i, e in enumerate(entries):
            if why:
                break
            if e.get("seq") != i:
                why = f"entry {i}: seq {e.get('seq')} out of order"
            elif e.get("prev") != prev:
                why = f"entry {i}: does not link to the previous entry"
            elif entry_hash(e) != e.get("hash"):
                why = f"entry {i}: content changed after it was written"
            prev = e.get("hash")
        status = "BROKEN" if why else ("TORN" if torn_any else "VERIFIED")
        if torn_any and not why:
            why = "last line incomplete (writer mid-append or crash); it was skipped"
    return {"name": path.name, "entries": entries, "status": status, "why": why}


def field(e: dict, dotted: str):
    cur = e if ("." in dotted or dotted in ("seq", "kind", "time_utc", "prev", "hash")) else e.get("body") or {}
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def who(e: dict) -> str:
    b = e.get("body") or {}
    return str(b.get("label") or b.get("by") or b.get("project") or b.get("run_id") or "") if isinstance(b, dict) else ""


def _hit(value, rx: str) -> bool:
    if value is None:
        return False
    return bool(re.search(rx, value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)))


def select(entries: list, kinds=(), where=(), label=None, since=None, until=None, last=None) -> list:
    out = []
    for e in entries:
        if kinds and e.get("kind") not in kinds:
            continue
        if not all(_hit(field(e, f), rx) for f, rx in where):
            continue
        if label and not re.search(label, who(e)):
            continue
        if since or until:
            try:
                t = parse_time(str(e.get("time_utc", "")))
            except ValueError:
                continue
            if (since and t < since) or (until and t > until):
                continue
        out.append(e)
    return out[-last:] if last else out


def render(name: str, e: dict, width: int, tag: str = "") -> str:
    body = mask(json.dumps(e.get("body"), ensure_ascii=False, sort_keys=True))
    body = body if len(body) <= width else body[:width - 3] + "..."
    return f"{tag}{name} {e.get('seq')} {e.get('kind')} {e.get('time_utc')}  {body}"


def expand(paths: list) -> list:
    out = []
    for p in map(Path, paths):
        out += sorted(p.glob("*.chain.jsonl")) if p.is_dir() else [p]
    return out


def main(argv: list) -> int:
    ap = argparse.ArgumentParser(description="filter rows of verified *.chain.jsonl files")
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--kind", action="append", default=[])
    ap.add_argument("--where", action="append", default=[])
    ap.add_argument("--label")
    ap.add_argument("--since")
    ap.add_argument("--until")
    ap.add_argument("--last", type=int)
    ap.add_argument("--count", action="store_true")
    ap.add_argument("--width", type=int, default=160)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--no-verify", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    try:
        where = [(w.split("=", 1)[0], w.split("=", 1)[1]) for w in a.where]
        since = parse_time(a.since) if a.since else None
        until = parse_time(a.until) if a.until else None
        files = expand(a.paths)
    except (IndexError, ValueError) as ex:
        print(f"bad args: {ex}", file=sys.stderr)
        return 2
    if not files or any(not f.is_file() for f in files):
        print("bad args: no chain file found at " + ", ".join(a.paths or ["(none)"]), file=sys.stderr)
        return 2
    bad = 0
    for f in files:
        ch = load(f, verify=not a.no_verify)
        bad += ch["status"] in ("BROKEN", "TORN")
        rows = select(ch["entries"], a.kind, where, a.label, since, until, a.last)
        print(f"# {ch['name']}: {ch['status']} {len(ch['entries'])} entries, {len(rows)} selected"
              + (f"  ({ch['why']})" if ch["why"] else ""))
        tag = "UNVERIFIED " if ch["status"] == "BROKEN" else ""
        if a.count:
            counts: dict = {}
            for e in rows:
                counts[e.get("kind")] = counts.get(e.get("kind"), 0) + 1
            for k, v in sorted(counts.items(), key=lambda kv: -kv[1]):
                print(f"  {v:6d}  {k}")
            continue
        for e in rows:
            print(mask(json.dumps({"chain": ch["name"], **e}, ensure_ascii=False)) if a.json
                  else render(ch["name"], e, a.width, tag))
    return 3 if bad else 0


def _mk(path: Path, kinds_bodies: list, start: int = 0, prev: str = GENESIS) -> str:
    with open(path, "a", encoding="utf-8", newline="\n") as fh:
        for i, (k, b, t) in enumerate(kinds_bodies, start=start):
            e = {"seq": i, "kind": k, "time_utc": t, "body": b, "prev": prev}
            e["hash"] = entry_hash(e)
            prev = e["hash"]
            fh.write(canonical(e) + "\n")
    return prev


def _selftest() -> int:
    ok = {}
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        rows = [("CLAIM", {"label": "pc-a", "pid": 1}, "2026-10-16T01:00:00Z"),
                ("RELEASE", {"label": "pc-a"}, "2026-10-16T02:00:00Z"),
                ("CLAIM", {"label": "cloud-b", "note": "key sk-ABCDEFGHIJKLMNOPQRSTUV"}, "2026-10-16T03:00:00Z"),
                ("RELEASE", {"by": "cloud-b"}, "2026-10-16T04:00:00Z")]
        good = d / "writer.chain.jsonl"
        _mk(good, rows)
        ch = load(good)
        ok["a well-formed chain VERIFIES"] = ch["status"] == "VERIFIED" and len(ch["entries"]) == 4
        ok["--kind filters"] = [e["seq"] for e in select(ch["entries"], kinds=("CLAIM",))] == [0, 2]
        ok["--label reads label or by"] = [e["seq"] for e in select(ch["entries"], label="cloud")] == [2, 3]
        ok["--where bare name means body.<name>"] = [e["seq"] for e in select(ch["entries"], where=[("pid", "1")])] == [0]
        ok["--since/--until window is inclusive"] = [e["seq"] for e in select(
            ch["entries"], since=parse_time("2026-10-16T02:00:00Z"), until=parse_time("2026-10-16T03:00:00Z"))] == [1, 2]
        ok["--last keeps the newest N"] = [e["seq"] for e in select(ch["entries"], last=1)] == [3]
        ok["key-shaped strings are masked in output"] = "sk-ABC" not in render("w", ch["entries"][2], 400)
        tam = d / "tamper.chain.jsonl"
        lines = good.read_text(encoding="utf-8").splitlines()
        e1 = json.loads(lines[1]); e1["body"]["label"] = "evil"
        lines[1] = canonical(e1)
        tam.write_text("\n".join(lines) + "\n", encoding="utf-8")
        t = load(tam)
        ok["an edited entry is BROKEN at entry 1"] = t["status"] == "BROKEN" and "entry 1" in t["why"]
        rl = d / "relink.chain.jsonl"                     # edit + rehash: only the prev link can catch it
        e1 = json.loads(lines[1]); e1["prev"] = "f" * 64; e1["hash"] = entry_hash(e1)
        rl.write_text("\n".join([lines[0], canonical(e1)]) + "\n", encoding="utf-8")
        r = load(rl)
        ok["a rehashed entry that does not link is BROKEN"] = r["status"] == "BROKEN" and "link" in r["why"]
        torn = d / "torn.chain.jsonl"
        torn.write_text(good.read_text(encoding="utf-8") + '{"seq": 4, "ki', encoding="utf-8")
        tr = load(torn)
        ok["a torn tail is TORN and skipped"] = tr["status"] == "TORN" and len(tr["entries"]) == 4
        seg_live = d / "seg.chain.jsonl"
        head = _mk(d / "seg.chain.jsonl.000000-000001.sealed", rows[:2])
        _mk(seg_live, rows[2:], start=2, prev=head)
        ok["sealed segments are read first and the link continues"] = load(seg_live)["status"] == "VERIFIED" \
            and len(load(seg_live)["entries"]) == 4
        ok["a folder expands to its *.chain.jsonl files"] = len(expand([str(d)])) == 5
        ok["exit 3 on a broken chain"] = main([str(tam), "--count"]) == 3
        ok["exit 2 on a missing path"] = main([str(d / "nope.chain.jsonl")]) == 2
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print("SELFTEST " + ("OK" if all(ok.values()) else "FAILED"))
    return 0 if all(ok.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
