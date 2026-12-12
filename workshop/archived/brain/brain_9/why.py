"""The hollow's organ: keep what was asked of the brain and which asks it could not answer; never the answers.

why.py ask <words>   runs brain/ask.py -n 3 <words>, prints its answer, appends one line to asked.tsv:
                     time_utc, actor, HAD|GAP, question
why.py gaps          re-asks every question ever logged as GAP; prints the ones still unanswered, most repeated first
why.py --selftest
"""
from __future__ import annotations

import datetime as dt
import os
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ASK = ROOT / "brain" / "ask.py"
LOG = HERE / "asked.tsv"


def _actor() -> str:
    return os.environ.get("CLAUDE_SESSION_ID") or os.environ.get("USERNAME") or os.environ.get("USER") or "agent"


def brain_answer(words: list[str], ask: Path = ASK) -> tuple[bool, str]:
    r = subprocess.run([sys.executable, "-I", "-B", str(ask), "-n", "3", *words], capture_output=True, text=True,
                       encoding="utf8", errors="replace", cwd=ROOT, timeout=60)
    text = r.stdout.strip()
    had = bool(text) and not text.startswith("NOT IN THE BRAIN")
    return had, text


def log(had: bool, question: str, log: Path = LOG) -> None:
    new = not log.exists()
    with log.open("a", encoding="utf8") as f:
        if new:
            f.write("time_utc\tactor\thad\tquestion\n")
        f.write(f"{dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')}\t{_actor()}\t{'HAD' if had else 'GAP'}\t{question}\n")


def rows(log: Path = LOG) -> list[tuple[str, str, str, str]]:
    if not log.exists():
        return []
    return [tuple(l.split("\t", 3)) for l in log.read_text(encoding="utf8").splitlines()[1:] if l.count("\t") == 3]


def gaps(log: Path = LOG, ask: Path = ASK) -> list[tuple[int, str]]:
    asked = Counter(q for _, _, had, q in rows(log) if had == "GAP")
    still = []
    for q, n in asked.most_common():
        had, _ = brain_answer(q.split(), ask)
        if not had:
            still.append((n, q))
    return still


def _selftest() -> bool:
    ok = {}
    with tempfile.TemporaryDirectory() as d:
        lg = Path(d) / "asked.tsv"
        fake = Path(d) / "ask.py"
        fake.write_text("import sys\nq=' '.join(sys.argv[3:])\nprint('NOT IN THE BRAIN' if 'unicorn' in q else ' 1.0  brain/x.md:1  answer')\n", encoding="utf8")
        for q in ["ripe seed days", "unicorn budget", "unicorn budget"]:
            had, _ = brain_answer(q.split(), fake)
            log(had, q, lg)
        ok["one line per ask, header once"] = len(lg.read_text(encoding="utf8").splitlines()) == 4
        ok["HAD and GAP are told apart"] = [r[2] for r in rows(lg)] == ["HAD", "GAP", "GAP"]
        g = gaps(lg, fake)
        ok["gaps lists the unanswered question with its count"] = g == [(2, "unicorn budget")]
        fake.write_text("print(' 1.0  brain/x.md:1  now answered')\n", encoding="utf8")
        ok["a gap the brain can now answer disappears by itself"] = gaps(lg, fake) == []
        ok["answers are never stored"] = "answer" not in lg.read_text(encoding="utf8")
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"{sum(ok.values())}/{len(ok)}")
    return all(ok.values())


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return 0 if _selftest() else 1
    if argv[:1] == ["ask"] and len(argv) > 1:
        had, text = brain_answer(argv[1:])
        log(had, " ".join(argv[1:]))
        print(text or "NOT IN THE BRAIN")
        print(f"[{'HAD' if had else 'GAP'} logged to brain_9/asked.tsv]")
        return 0
    if argv[:1] == ["gaps"]:
        g = gaps()
        print("\n".join(f"{n:3}x  {q}" for n, q in g) or "(no open gaps)")
        print(f"{len(g)} open gaps of {len(rows())} asks")
        return 0
    print(__doc__.strip().splitlines()[0]); return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
