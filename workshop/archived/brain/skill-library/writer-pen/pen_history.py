"""Read the pen's own record (shared/writer.chain.jsonl) and say who holds it, for how long, how long holds and free
gaps usually last, and which past releases were FORCED. Read-only: opens the chain for reading and writes nothing
(never call tv_core.writer from here; claiming and releasing stay with their owners).

    python pen_history.py [--repo <repo>] [--last 10] [--now 2026-10-13T20:00:00+00:00]
    python pen_history.py --selftest      (hermetic: a synthetic chain in a temp dir)

--repo defaults to $AUTOTRADE_ROOT if set, else the Autotrade folder at the root of the home drive (resolved at run
time; on Max's PC that is the same folder the old hardcoded default named).

Use it to plan a landing into a gap instead of camping on `writer status`, and as evidence when asking a holder on #41
("held 3 h 10 min; the median hold today is 6 min") - never as a reason to force (writer-pen: liveness is not
staleness).
"""
from __future__ import annotations

import argparse
import itertools
import json
import os
import statistics
import sys
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path


@dataclass(frozen=True)
class Hold:
    label: str
    start: datetime
    end: datetime | None        # None = still held
    forced_end: bool = False

    def length(self, now: datetime) -> timedelta:
        return (self.end or now) - self.start


def read_entries(path: Path) -> list[dict]:
    out = []
    for ln in path.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(ln))
        except json.JSONDecodeError:
            continue                # a torn tail is tv_core's to set aside, not ours to judge
    return out


def holds(entries: list[dict]) -> list[Hold]:
    """Pair each claim with what ended it: a RELEASE, a forced release (OVERRIDE action=release), or the next claim
    (an OVERRIDE that is a forced claim ends the previous hold by force and starts its own)."""
    out: list[Hold] = []
    cur: tuple[str, datetime] | None = None
    for e in entries:
        t = datetime.fromisoformat(e["time_utc"])
        kind, body = e["kind"], e.get("body", {})
        if kind == "CLAIM" or (kind == "OVERRIDE" and body.get("action") != "release"):
            if cur:
                out.append(Hold(cur[0], cur[1], t, forced_end=kind == "OVERRIDE"))
            cur = (body.get("label", "?"), t)
        elif kind in ("RELEASE", "OVERRIDE") and cur:
            out.append(Hold(cur[0], cur[1], t, forced_end=kind == "OVERRIDE"))
            cur = None
    if cur:
        out.append(Hold(cur[0], cur[1], None))
    return out


def fmt(d: timedelta) -> str:
    m = int(d.total_seconds() // 60)
    return f"{m // 60} h {m % 60:02d} min" if m >= 60 else f"{m} min"


def report(hs: list[Hold], now: datetime, last: int) -> list[str]:
    if not hs:
        return ["no claims recorded"]
    done = [h for h in hs if h.end]
    lines = []
    cur = hs[-1] if hs[-1].end is None else None
    if cur:
        lines.append(f"HELD   by {cur.label!r} for {fmt(cur.length(now))} (since {cur.start:%Y-%m-%d %H:%M}Z)")
    else:
        lines.append(f"FREE   for {fmt(now - hs[-1].end)} (last holder {hs[-1].label!r})")
    if done:
        med = statistics.median(h.length(now).total_seconds() for h in done)
        gaps = [(b.start - a.end).total_seconds() for a, b in itertools.pairwise(hs) if a.end]
        lines.append(f"TYPICAL hold {fmt(timedelta(seconds=med))} (median of {len(done)}), free gap "
                     f"{fmt(timedelta(seconds=statistics.median(gaps))) if gaps else 'n/a'} (median)")
        if cur and cur.length(now).total_seconds() > 10 * med:
            lines.append("LONG   this hold is over 10x the median: ASK the holder on #41 or SendMessage; do not force")
    forced = [h for h in hs if h.forced_end]
    lines.append(f"FORCED {len(forced)} release(s) by override" + (": " + "; ".join(
        f"{h.label!r} at {h.end:%m-%d %H:%M}Z" for h in forced[-3:]) if forced else ""))
    lines.append(f"LAST {min(last, len(hs))}:")
    lines += [f"  {h.start:%m-%d %H:%M}Z  {fmt(h.length(now)):>12}  {'FORCED ' if h.forced_end else ''}"
              f"{'(held) ' if h.end is None else ''}{h.label[:80]}" for h in hs[-last:]]
    return lines


def default_repo() -> Path:
    """$AUTOTRADE_ROOT, else <home drive root>/Autotrade - the old hardcoded default, resolved at run time."""
    env = os.environ.get("AUTOTRADE_ROOT", "").strip()
    return Path(env) if env else Path(Path.home().anchor) / "Autotrade"


def _selftest() -> bool:
    """Hermetic: synthetic chain entries and a temp-dir chain file; never opens the live pen record. PASS/FAIL lines."""
    import io
    import shutil
    import tempfile
    from contextlib import redirect_stdout

    def e(t: str, kind: str, **body) -> dict:
        return {"time_utc": f"2026-10-13T{t}:00+00:00", "kind": kind, "body": body}
    entries = [e("10:00", "CLAIM", label="a"), e("10:10", "RELEASE"),
               e("10:20", "CLAIM", label="b"), e("10:26", "RELEASE"),
               e("10:30", "CLAIM", label="c"), e("10:40", "OVERRIDE", action="release"),
               e("11:00", "CLAIM", label="d"), e("11:05", "OVERRIDE", action="claim", label="e")]
    hs = holds(entries)
    ok: dict[str, bool] = {}
    ok["claims pair with releases"] = [h.label for h in hs] == ["a", "b", "c", "d", "e"] and hs[0].end is not None
    ok["planted: a forced release is flagged FORCED"] = hs[2].forced_end and not hs[0].forced_end
    ok["planted: a forced claim ends the previous hold by force"] = hs[3].forced_end and hs[4].end is None
    now = datetime.fromisoformat("2026-10-13T23:00:00+00:00")
    rep = report(hs, now, 3)
    ok["current hold reported HELD and LONG past 10x the median"] = (
        rep[0].startswith("HELD   by 'e'") and any(ln.startswith("LONG") for ln in rep))
    ok["a released pen reports FREE"] = report(holds(entries[:2]), now, 5)[0].startswith("FREE")
    ok["fmt hours and minutes"] = fmt(timedelta(minutes=190)) == "3 h 10 min" and fmt(timedelta(minutes=6)) == "6 min"
    ok["an empty chain says so"] = report([], now, 5) == ["no claims recorded"]
    tmp = Path(tempfile.mkdtemp(prefix="pen_history_selftest_"))
    try:
        (tmp / "shared").mkdir()
        lines = [json.dumps(x) for x in entries[:2]] + ['{"torn tail']
        (tmp / "shared" / "writer.chain.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
        ok["planted: a torn tail line is skipped, not fatal"] = len(read_entries(tmp / "shared" / "writer.chain.jsonl")) == 2
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["--repo", str(tmp), "--now", "2026-10-13T12:00:00+00:00"])
        ok["main on a temp chain exits 0 and prints FREE"] = code == 0 and buf.getvalue().startswith("FREE")
        with redirect_stdout(io.StringIO()):
            ok["a missing chain exits 2"] = main(["--repo", str(tmp / "nowhere")]) == 2
        old = os.environ.get("AUTOTRADE_ROOT")
        os.environ["AUTOTRADE_ROOT"] = str(tmp)
        try:
            ok["$AUTOTRADE_ROOT overrides the default repo"] = default_repo() == tmp
        finally:
            if old is None:
                os.environ.pop("AUTOTRADE_ROOT", None)
            else:
                os.environ["AUTOTRADE_ROOT"] = old
    except Exception as ex:  # a crash is a FAIL line, not a traceback
        ok[f"temp-dir checks ran ({type(ex).__name__}: {ex})"] = False
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for name, passed in ok.items():
        print(f"{'PASS' if passed else 'FAIL'} {name}")
    return all(ok.values())


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default=None, help="default: $AUTOTRADE_ROOT, else <home drive>/Autotrade")
    ap.add_argument("--last", type=int, default=10)
    ap.add_argument("--now", help="ISO time with zone (tests); default: the clock")
    a = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        reconf = getattr(stream, "reconfigure", None)
        if reconf is not None:
            reconf(errors="backslashreplace")
    chain = (Path(a.repo) if a.repo else default_repo()) / "shared" / "writer.chain.jsonl"
    if not chain.is_file():
        print(f"NO_CHAIN: {chain.as_posix()} not found")
        return 2
    now = datetime.fromisoformat(a.now) if a.now else datetime.now(timezone.utc)
    print("\n".join(report(holds(read_entries(chain)), now, a.last)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
