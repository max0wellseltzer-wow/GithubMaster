"""scar_cost - rank errata themes by what they COST, not by how often they happen (patch for scar-to-rule).

scars.py counts failure classes. A class with three entries that each needed four follow-up commits and reached the
remote costs more than a class with six entries fixed in one commit each. This joins every errata entry
(`- E<n> (date...)`, class = its first [UPPERCASE] tag) with the git commits that name it (same project, the E-id as a
whole word in the subject) and reports, per entry and per class, the follow-up commits, the days from the entry's
date to the first fixing commit and the hours from the first to the last.

    git log --all --format="<repo>%x09%h%x09%cI%x09%s"  -> one TSV per repo, concatenated (repo "." = root)
    python scar_cost.py <workspace root> --gitlog gitlog.tsv [--top 15]
    python scar_cost.py --selftest
"""
from __future__ import annotations

import re
import sys
from datetime import datetime
from pathlib import Path

ENTRY = re.compile(r"^- (E\d+)\b")
CLASS = re.compile(r"\[([A-Z][A-Z-]+)\]")
DATE = re.compile(r"20\d\d-\d\d-\d\d")


def parse_errata(text: str, project: str) -> list:
    out, cur = [], None
    for line in text.replace("\r\n", "\n").split("\n"):
        m = ENTRY.match(line)
        if m:
            cur = {"project": project, "eid": m.group(1), "text": line}
            out.append(cur)
        elif line.startswith("#"):
            cur = None
        elif cur is not None and line.strip():
            cur["text"] += " " + line.strip()
    for s in out:
        c, d = CLASS.search(s["text"]), DATE.search(s["text"])
        s["klass"] = c.group(1) if c else "UNTAGGED"
        s["date"] = d.group(0) if d else None
    return out


def load_gitlog(text: str) -> list:
    rows = []
    for line in text.replace("\r\n", "\n").split("\n"):
        parts = line.split("\t")
        if len(parts) >= 4:
            rows.append({"repo": parts[0], "sha": parts[1], "time": parts[2][:16], "subject": "\t".join(parts[3:])})
    return rows


def _t(s: str) -> datetime:
    return datetime.fromisoformat(s[:16]) if "T" in s else datetime.fromisoformat(s[:10])


def cost(scars: list, commits: list) -> list:
    rows = []
    for s in scars:
        pat = re.compile(rf"(?<![\w-]){re.escape(s['eid'])}(?!\d)")
        hits = sorted(c["time"] for c in commits
                      if (c["repo"] == s["project"] or c["subject"].startswith(s["project"] + ":"))
                      and pat.search(c["subject"]))
        r = dict(s, commits=len(hits), first=hits[0] if hits else None, last=hits[-1] if hits else None)
        r["days_to_fix"] = ((_t(hits[0]) - _t(s["date"])).total_seconds() / 86400
                            if hits and s["date"] else None)
        r["span_h"] = (_t(hits[-1]) - _t(hits[0])).total_seconds() / 3600 if hits else 0.0
        rows.append(r)
    return rows


def by_class(rows: list) -> list:
    agg = {}
    for r in rows:
        a = agg.setdefault(r["klass"], {"klass": r["klass"], "entries": 0, "commits": 0, "span_h": 0.0,
                                        "unfixed": 0})
        a["entries"] += 1
        a["commits"] += r["commits"]
        a["span_h"] += r["span_h"]
        a["unfixed"] += r["commits"] == 0
    return sorted(agg.values(), key=lambda a: (-a["commits"], -a["span_h"], -a["entries"], a["klass"]))


def load_workspace(root: Path) -> list:
    scars = []
    for f in sorted(Path(root).glob("*/errata.md")) + sorted(Path(root).glob("errata.md")):
        proj = f.parent.name if f.parent != Path(root) else "."
        scars += parse_errata(f.read_text(encoding="utf-8", errors="replace"), proj)
    return scars


def _selftest() -> bool:
    ok = {}
    errata_a = ("# errata\n- E1 (2026-10-10) [CACHE] partial table read as complete\n  more words\n"
                "- E2 (2026-10-11) [CACHE] stale index\n- E12 (2026-10-11) [WINDOWS] cp1252 pipe\n")
    errata_b = "- E1 (2026-10-12) [WINDOWS] CRLF under a hash\n"
    scars = parse_errata(errata_a, "tv-a") + parse_errata(errata_b, "tv-b")
    log = load_gitlog("tv-a\taaa\t2026-10-12T10:00\tfix E12 pipe encoding\n"
                      "tv-a\tbbb\t2026-10-12T14:00\tE12 follow-up: stderr too\n"
                      "tv-a\tccc\t2026-10-13T09:00\tE12 third pass\n"
                      "tv-a\tddd\t2026-10-10T12:00\tE1 cache completeness check\n"
                      ".\teee\t2026-10-12T20:00\ttv-b: E1 normalise CRLF before hashing\n"
                      "tv-c\tfff\t2026-10-12T20:00\tE2 unrelated project\n")
    rows = cost(scars, log)
    r = {(x["project"], x["eid"]): x for x in rows}
    ok["E1 does not match E12 (whole-id match)"] = r[("tv-a", "E1")]["commits"] == 1
    ok["an E-id in another project's repo is not counted"] = r[("tv-a", "E2")]["commits"] == 0
    ok["a root commit prefixed 'tv-b:' counts for tv-b"] = r[("tv-b", "E1")]["commits"] == 1
    ok["span from first to last fixing commit, in hours (E12: 23 h)"] = abs(r[("tv-a", "E12")]["span_h"] - 23) < 1e-9
    ok["days to first fix from the entry date (E12: 1.42 d)"] = abs(r[("tv-a", "E12")]["days_to_fix"] - 34 / 24) < 1e-9
    cls = by_class(rows)
    ok["WINDOWS (2 entries, 4 commits) outranks CACHE (2 entries, 1 commit): cost, not count"] = (
        [c["klass"] for c in cls] == ["WINDOWS", "CACHE"])
    ok["an entry with no fixing commit counts as unfixed"] = [c for c in cls if c["klass"] == "CACHE"][0]["unfixed"] == 1
    ok["continuation lines join the entry text"] = "more words" in r[("tv-a", "E1")]["text"]
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    top = int(argv[argv.index("--top") + 1]) if "--top" in argv else 15
    gl = Path(argv[argv.index("--gitlog") + 1])
    rows = cost(load_workspace(Path(argv[0])), load_gitlog(gl.read_text(encoding="utf-8", errors="replace")))
    print(f"{len(rows)} errata entries, {sum(r['commits'] for r in rows)} commits name one, "
          f"{sum(r['commits'] == 0 for r in rows)} with no commit naming them")
    print(f"{'class':24s} entries commits span_h unfixed")
    for c in by_class(rows)[:top]:
        print(f"{c['klass']:24s} {c['entries']:7d} {c['commits']:7d} {c['span_h']:6.1f} {c['unfixed']:7d}")
    print("costliest entries:")
    for r in sorted(rows, key=lambda r: (-r["commits"], -r["span_h"]))[:top]:
        if r["commits"]:
            print(f"  {r['project']}/{r['eid']} [{r['klass']}] {r['commits']} commits over {r['span_h']:.1f} h: "
                  f"{r['text'][len(r['eid']) + 3:][:70]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
