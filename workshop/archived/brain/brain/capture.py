"""Synaptic tag and capture: which brain files were born in the glow of a praise line. Reads only (git history).

A weak memory survives when a strong event happens nearby in time: the strong event's plasticity proteins are captured by
the synapses the weak one tagged (Frey and Morris 1997). The brain's strong events are Max's praise lines in _lineage.md.
This reads when each lineage line was written (git blame), finds the praise lines, and lists every seed or handoff (.md or
.txt) born within two hours of one (captured), then counts the seeds born with no praise within a day (untagged). Nothing
here says a captured seed is good; it says which ones the reward reached. A lineage line's time is its commit time, so two
praise lines committed together share one moment. Usage: python -I -B brain/capture.py [--hours H] [--selftest]
"""
import argparse
import datetime
import re
import subprocess
import sys
from pathlib import Path

BRAIN = Path(__file__).resolve().parent
REWARD = re.compile(r"\b(brilliant|love|loved|wonderful|well done|great|greate|fascinat\w*|perfect|amazing|magnificent\w*)\b", re.I)
BORN_IN = ("ideas/", "handoffs/")


def git(args, cwd):
    return subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True, encoding="utf8", errors="replace").stdout


def parse_blame(text):
    """[(author_time, line_text)] from git blame --line-porcelain."""
    out, when = [], None
    for line in text.splitlines():
        if line.startswith("author-time "):
            when = int(line.split()[1])
        elif line.startswith("\t"):
            out.append((when, line[1:]))
    return out


def praise_lines(blame):
    return [(t, l) for t, l in blame if l.startswith("- ") and REWARD.search(l)]


def parse_added(text):
    """[(time, path)] from git log --diff-filter=A --format=@%at --name-only."""
    out, when = [], None
    for line in text.splitlines():
        if line.startswith("@"):
            when = int(line[1:])
        elif line and when is not None:
            out.append((when, line))
    return out


def births(added, prefix="brain/"):
    seen = {}
    for t, p in added:
        rel = p[len(prefix):] if p.startswith(prefix) else None
        if rel and rel.startswith(BORN_IN) and rel.endswith((".md", ".txt")) and not rel.endswith("INDEX.md") and "/archive/" not in rel:
            seen[rel] = min(seen.get(rel, t), t)
    return sorted((t, rel) for rel, t in seen.items())


def capture(praise, born, hours=2.0):
    win = hours * 3600
    captured = {}
    for pt, pl in praise:
        captured[(pt, pl)] = [(bt, rel) for bt, rel in born if abs(bt - pt) <= win]
    tagged = {rel for rows in captured.values() for _, rel in rows}
    untagged = [(bt, rel) for bt, rel in born if rel not in tagged and not any(abs(bt - pt) <= 86400 for pt, _ in praise)]
    return captured, untagged


def fmt(t):
    return datetime.datetime.fromtimestamp(t).strftime("%Y-%m-%d %H:%M")


def report(captured, untagged, born, hours):
    lines = [f"CAPTURE    {len(captured)} praise lines in _lineage.md, {len(born)} seeds and handoffs born, "
             f"{sum(len(v) for v in captured.values())} born within {hours:g} h of praise, {len(untagged)} with no praise within a day"]
    for (pt, pl), rows in sorted(captured.items()):
        lines.append(f"  {fmt(pt)}  {pl[2:90]}")
        for bt, rel in rows:
            lines.append(f"    captured {fmt(bt)}  {rel}")
        if not rows:
            lines.append("    captured nothing")
    if untagged:
        lines.append("UNTAGGED   (born with no praise within a day; the first candidates for compost, or for a line in _lineage.md)")
        lines += [f"  {fmt(bt)}  {rel}" for bt, rel in untagged[-12:]]
    return "\n".join(lines)


def selftest():
    blame = "\n".join(["author-time 1000", "\tWhat was born.", "author-time 7200", "\t- 2026-10-27: Max said \"brilliant work\"", "author-time 9000", "\t- 2026-10-28: nothing special", ""])
    b = parse_blame(blame)
    assert b == [(1000, "What was born."), (7200, '- 2026-10-27: Max said "brilliant work"'), (9000, "- 2026-10-28: nothing special")], b
    pr = praise_lines(b)
    assert [t for t, _ in pr] == [7200], pr
    added = parse_added("@7000\nbrain/ideas/a.md\nbrain/sleep.py\nbrain/ideas/soup/batches/0008.json\n\n@3000\nbrain/ideas/a.md\n@200000\nbrain/handoffs/h.md\nbrain/ideas/INDEX.md\n@8000\nbrain/handoffs/archive/old.md\n")
    born = births(added)
    assert born == [(3000, "ideas/a.md"), (200000, "handoffs/h.md")], born      # first birth wins; INDEX, archive, scripts and data files skipped
    cap, un = capture(pr, born)
    assert cap[(7200, pr[0][1])] == [(3000, "ideas/a.md")] and un == [(200000, "handoffs/h.md")], (cap, un)
    out = report(cap, un, born, 2)
    assert "captured" in out and "UNTAGGED" in out and "handoffs/h.md" in out, out
    print("selftest ok")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--hours", type=float, default=2.0)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    repo = BRAIN.parent
    pr = praise_lines(parse_blame(git(["blame", "--line-porcelain", "--", "brain/_lineage.md"], repo)))
    born = births(parse_added(git(["log", "--diff-filter=A", "--format=@%at", "--name-only", "--", "brain/ideas", "brain/handoffs"], repo)))
    cap, un = capture(pr, born, a.hours)
    sys.stdout.reconfigure(encoding="utf-8")
    print(report(cap, un, born, a.hours))


if __name__ == "__main__":
    sys.exit(main())
