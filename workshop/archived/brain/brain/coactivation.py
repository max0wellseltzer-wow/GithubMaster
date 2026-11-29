"""The brain's functional connectome: which notes fire together. Reads the session transcripts; writes one TSV with --write.

connectome.py draws the structural wiring (which note names which). A real brain is also mapped the other way, by
co-activation: regions that light up in the same task are functionally connected whether or not an axon joins them,
and the mismatch between the two maps is where the interesting biology is. Here, a note "fires" when a session's tool
call opens or edits it (Read, Edit, Write, NotebookEdit), and two notes are co-active when the same session fires both.
The count of sessions is the Hebbian weight: neurons that fire together, wire together. Nothing under ~/Private is read.
Output: _sleep/coactivation.tsv (a, b, sessions) and _sleep/activation.tsv (note, sessions, last), which connectome.py
reads to report pairs that fire together but are not wired, and wires that never fire.
Usage: python -I -B brain/coactivation.py [--days N] [--transcripts DIR] [--write] [--top N] [--selftest]
"""
import argparse
import json
import os
import sys
import tempfile
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

BRAIN = Path(__file__).resolve().parent
FIRE = {"Read", "Edit", "Write", "NotebookEdit", "MultiEdit"}
MARK = tuple(f'"name":"{n}"'.encode() for n in FIRE)


def _norm(p):
    return os.path.normcase(os.path.abspath(str(p)))


def brain_rel(fp, brain):
    """The path under brain/ for a transcript's file_path, or None when it is not a brain file."""
    n, b = _norm(fp), _norm(brain)
    if n == b or not n.startswith(b + os.sep):
        return None
    tail = os.path.abspath(str(fp))[len(b) + 1:]        # the original spelling, not the case-folded one
    return tail.replace("\\", "/")


def walk(transcripts, home):
    private = _norm(home / "Private")
    for dp, dns, fns in os.walk(transcripts):
        if _norm(dp).startswith(private):
            dns[:] = []
            continue
        for f in fns:
            if f.endswith(".jsonl"):
                yield Path(dp) / f


def scan(transcripts, brain, home, days=None, now=None):
    """Per session: the set of brain notes it fired. Returns (fired_by_session, last_seen)."""
    import time
    now = now or time.time()
    fired, last = {}, {}
    for f in walk(transcripts, home):
        try:
            st = f.stat()
        except OSError:
            continue
        if days is not None and now - st.st_mtime > days * 86400:
            continue
        session = f.stem
        with open(f, "rb") as fh:
            for line in fh:
                if not any(m in line for m in MARK):
                    continue
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                content = (d.get("message") or {}).get("content")
                for it in content if isinstance(content, list) else []:
                    if isinstance(it, dict) and it.get("type") == "tool_use" and it.get("name") in FIRE:
                        fp = (it.get("input") or {}).get("file_path") or (it.get("input") or {}).get("notebook_path")
                        rel = brain_rel(fp, brain) if isinstance(fp, str) else None
                        if rel:
                            fired.setdefault(session, set()).add(rel)
                            last[rel] = max(last.get(rel, ""), (d.get("timestamp") or "")[:10])
    return fired, last


def weights(fired):
    act = Counter(rel for s in fired.values() for rel in s)
    pair = Counter(tuple(sorted(p)) for s in fired.values() for p in combinations(sorted(s), 2))
    return act, pair


def report(act, pair, nsess, top=10):
    lines = [f"FIRING     {nsess} sessions fired {len(act)} brain notes; {len(pair)} co-active pairs"]
    lines.append("MOST FIRED (notes the most sessions opened or edited)")
    for rel, n in act.most_common(top):
        lines.append(f"  {n:3}  {rel}")
    lines.append("FIRE TOGETHER (pairs the most sessions opened in the same sitting: the Hebbian weight)")
    for (a, b), n in pair.most_common(top):
        lines.append(f"  {n:3}  {a}  +  {b}")
    return "\n".join(lines)


def write(sleep_dir, act, pair, last):
    sleep_dir.mkdir(parents=True, exist_ok=True)
    (sleep_dir / "coactivation.tsv").write_text("# a\tb\tsessions\n" + "".join(f"{a}\t{b}\t{n}\n" for (a, b), n in sorted(pair.items(), key=lambda x: (-x[1], x[0]))), encoding="utf8", newline="\n")
    (sleep_dir / "activation.tsv").write_text("# note\tsessions\tlast\n" + "".join(f"{r}\t{n}\t{last.get(r, '')}\n" for r, n in sorted(act.items(), key=lambda x: (-x[1], x[0]))), encoding="utf8", newline="\n")


def selftest():
    with tempfile.TemporaryDirectory() as d:
        home = Path(d) / "home"
        brain = Path(d) / "Autotrade" / "brain"
        tr = home / ".claude" / "projects" / "p"
        tr.mkdir(parents=True)
        (home / "Private").mkdir()
        def ev(name, fp, ts="2026-11-01T10:00:00Z"):
            return json.dumps({"type": "assistant", "timestamp": ts, "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": "x", "name": name, "input": {"file_path": fp}}]}}, separators=(",", ":"))
        b = str(brain)
        (tr / "s1.jsonl").write_text("\n".join([ev("Read", b + "/CONTEXT.md"), ev("Edit", b + "/ideas/a.md"), ev("Read", str(Path(d) / "Autotrade" / "DECISIONS.md")), ev("Read", b + "/CONTEXT.md")]) + "\n", encoding="utf8")
        (tr / "s2.jsonl").write_text("\n".join([ev("Read", b + "/CONTEXT.md", "2026-11-03T10:00:00Z"), ev("Write", b + "/ideas/a.md"), ev("Read", b + "/_lineage.md"), "not json"]) + "\n", encoding="utf8")
        (home / "Private" / "secret.jsonl").write_text(ev("Read", b + "/_me/charter.md") + "\n", encoding="utf8")
        fired, last = scan(home / ".claude" / "projects", brain, home)
        assert set(fired) == {"s1", "s2"}, fired
        assert fired["s1"] == {"CONTEXT.md", "ideas/a.md"}, fired["s1"]            # DECISIONS.md is outside the brain; a re-read counts once per session
        act, pair = weights(fired)
        assert act["CONTEXT.md"] == 2 and act["_lineage.md"] == 1 and "_me/charter.md" not in act, act
        assert pair[("CONTEXT.md", "ideas/a.md")] == 2 and pair[("CONTEXT.md", "_lineage.md")] == 1, pair
        assert last["CONTEXT.md"] == "2026-11-03", last
        write(brain / "_sleep", act, pair, last)
        assert "CONTEXT.md\tideas/a.md\t2" in (brain / "_sleep" / "coactivation.tsv").read_text(encoding="utf8")
        assert "FIRE TOGETHER" in report(act, pair, 2)
    print("selftest ok")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--days", type=float, help="only transcripts changed in the last N days")
    ap.add_argument("--transcripts", help="where the .jsonl transcripts are (default ~/.claude/projects)")
    ap.add_argument("--write", action="store_true", help="write _sleep/coactivation.tsv and _sleep/activation.tsv")
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    home = Path(os.environ.get("USERPROFILE") or Path.home())
    tr = Path(a.transcripts) if a.transcripts else home / ".claude" / "projects"
    if not tr.is_dir():
        print(f"NO TRANSCRIPTS at {tr}")
        return 1
    fired, last = scan(tr, BRAIN, home, a.days)
    act, pair = weights(fired)
    sys.stdout.reconfigure(encoding="utf-8")
    print(report(act, pair, len(fired), a.top))
    if a.write:
        write(BRAIN / "_sleep", act, pair, last)
        print("WROTE      brain/_sleep/coactivation.tsv, brain/_sleep/activation.tsv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
