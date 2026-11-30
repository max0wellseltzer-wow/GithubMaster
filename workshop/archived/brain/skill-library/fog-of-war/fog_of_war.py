"""fog-of-war - mark which parts of a map are freshly observed and which are stale, by last-seen time (backs fog-of-war).

    python fog_of_war.py --selftest
    python fog_of_war.py <folder|file|text|items.json> [--opt fresh=7 --opt today=2026-10-16] [--json]
Folder: each top-level entry is a region; last seen = newest file modification time inside (up to 5000 files).
Text: regions are markdown sections (or paragraphs); last seen = the latest ISO date (YYYY-MM-DD) written in it.
Items: last seen from a date field (last_seen, updated, date, seen, modified) or an age column (age, age_days, days).
Classes: FRESH (<= fresh days), AGING (<= 4 x fresh), FOG (older), NEVER SEEN (no date at all).
"""
from __future__ import annotations

import datetime as dt
import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import as_path, PROBES, label_of, load_subject, report, run_cli, view  # noqa: E402

NAME = "fog-of-war"
_ISO = re.compile(r"\b(20\d\d)-(\d\d)-(\d\d)\b")
DATE_KEYS = ("last_seen", "updated", "date", "seen", "modified", "last")
AGE_KEYS = ("age", "age_days", "days", "days_ago")


def _latest(text):
    ds = []
    for m in _ISO.finditer(text):
        try:
            ds.append(dt.date(*map(int, m.groups())))
        except ValueError:
            pass
    return max(ds) if ds else None


def _regions(subject, kind, today):
    p = as_path(subject)
    if p is not None and p.is_dir():
        out, n = {}, 0
        for f in p.rglob("*"):
            if f.is_file():
                n += 1
                if n > 5000:
                    break
                rel = f.relative_to(p).parts[0]
                d = dt.date.fromtimestamp(f.stat().st_mtime)
                out[rel] = max(out.get(rel, d), d)
        if not out:
            raise ValueError("fog-of-war found no files in that folder")
        return "folder", [(k, (today - d).days) for k, d in sorted(out.items())]
    k, v = load_subject(subject, kind)
    if k in ("items", "table"):
        dk = next((x for x in DATE_KEYS if x in v[0]), None)
        ak = next((x for x in AGE_KEYS if all(isinstance(it.get(x), (int, float)) for it in v)), None)
        if not dk and not ak:
            raise ValueError(f"fog-of-war items need a date field {DATE_KEYS} or an age column {AGE_KEYS}")
        rows = []
        for i, it in enumerate(v):
            d = _latest(str(it.get(dk, ""))) if dk else None
            rows.append((label_of(it, i), (today - d).days if d else (it[ak] if ak else None)))
        return k, rows
    if k in ("text", "plan"):
        text = v if k == "text" else "\n".join(v)
        parts = re.split(r"\n(?=#+ )", text) if re.search(r"^#+ ", text, re.M) else re.split(r"\n\s*\n", text)
        rows = []
        for part in parts:
            if part.strip():
                d = _latest(part)
                rows.append((part.strip().splitlines()[0][:70], (today - d).days if d else None))
        return k, rows
    raise ValueError(f"fog-of-war reads a folder, text or dated items, not {k}")


def apply(subject, kind=None, fresh=7, today=None, **opts) -> dict:
    today = dt.date.fromisoformat(str(today)) if today else dt.date.today()
    fresh = float(fresh)
    k, rows = _regions(subject, kind, today)
    cls = lambda a: "NEVER SEEN" if a is None else "FRESH" if a <= fresh else "AGING" if a <= 4 * fresh else "FOG"  # noqa: E731
    order = {"FOG": 0, "NEVER SEEN": 1, "AGING": 2, "FRESH": 3}
    rows = sorted(rows, key=lambda r: (order[cls(r[1])], -(r[1] or 0)))
    f = [{"what": f"{cls(a)}{f' ({a:g}d)' if a is not None else ''}: {lab}", "zone": cls(a), "age": a} for lab, a in rows]
    counts = {z: sum(r["zone"] == z for r in f) for z in order}
    seen = [a for _, a in rows if a is not None]
    summ = (f"{counts['FOG'] + counts['NEVER SEEN']} of {len(rows)} region(s) in fog (stale {counts['FOG']}, never seen "
            f"{counts['NEVER SEEN']}); fresh {counts['FRESH']}" + (f"; stalest {max(seen):g}d" if seen else ""))
    return view(NAME, k, f, summ, fog=counts["FOG"], never=counts["NEVER SEEN"], aging=counts["AGING"], fresh=counts["FRESH"])


def _selftest() -> bool:
    import os
    import tempfile
    ok, t0 = {}, "2026-10-16"
    p = apply(PROBES["text"], today=t0)
    ok["probe text carries no dates: one region, never seen"] = p["stats"]["never"] == 1 and p["stats"]["fresh"] == 0
    notes = "# cache\nrebuilt 2026-10-15\n# screener\nlast run 2026-09-01\n# alpaca\nkeys pending 2026-10-02\n# ideas\nno date here"
    n = apply(notes, today=t0)
    ok["planted notes: cache fresh, alpaca aging, screener fog, ideas never seen"] = (
        (n["stats"]["fresh"], n["stats"]["aging"], n["stats"]["fog"], n["stats"]["never"]) == (1, 1, 1, 1)
        and n["findings"][0]["what"].startswith("FOG"))
    its = [{"name": "feed", "last_seen": "2026-10-16"}, {"name": "job", "last_seen": "2026-07-01"}, {"name": "x", "last_seen": ""}]
    ok["planted items: feed fresh, job fog, x never seen"] = [r["zone"] for r in apply(its, today=t0)["findings"]] == ["FOG", "NEVER SEEN", "FRESH"]
    with tempfile.TemporaryDirectory() as td:
        for name, age in (("old", 100), ("new", 0)):
            (Path(td) / name).mkdir()
            fp = Path(td) / name / "a.txt"
            fp.write_text("x")
            ts = (dt.datetime.now() - dt.timedelta(days=age)).timestamp()
            os.utime(fp, (ts, ts))
        d = apply(td)
        ok["planted folder: the 100-day-old subfolder is fog, the new one fresh"] = d["stats"]["fog"] == 1 and d["stats"]["fresh"] == 1
    ok["probe items (no dates) are refused"] = _raises(lambda: apply(PROBES["items"]))
    ok["planted bad input (series) is refused"] = _raises(lambda: apply(PROBES["series"]))
    return report(ok)


def _raises(fn) -> bool:
    try:
        fn()
        return False
    except ValueError:
        return True


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
