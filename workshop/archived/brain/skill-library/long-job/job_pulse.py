"""Label a long job MOVING / IDLE / STUCK from what it writes, not from silence.

Each check records the size and mtime of the files a job writes (a progress file, a cache, a log) into a
small JSON state file. A job is MOVING when any watched file grew or was rewritten since the previous
check, or was written within the last `fresh_s` seconds; IDLE when nothing changed; STUCK when it was
IDLE on two checks in a row (the skill's rule: idle twice is stuck). A watched file that does not exist
yet is reported as such, not as stuck. This is the portable, file-only version; the Autotrade repo's
`tools/jobs.py` (CPU movement + free memory + newest cache write) remains the in-repo option.

Usage:
    from job_pulse import pulse
    label, details = pulse(["out/progress.json", "cache.sqlite"], state_path="job.pulse.json")
    python job_pulse.py --state job.pulse.json <file> [<file> ...]     # prints MOVING / IDLE / STUCK
    python job_pulse.py --selftest
"""
import json
import os
import sys
import time


def _snap(paths):
    snap = {}
    for p in paths:
        if os.path.exists(p):
            st = os.stat(p)
            snap[p] = [st.st_size, st.st_mtime]
        else:
            snap[p] = None
    return snap


def pulse(paths, state_path, fresh_s=60.0, now=None):
    """Return (label, details). Updates state_path with this observation."""
    now = time.time() if now is None else now
    prev = {}
    if os.path.exists(state_path):
        with open(state_path, encoding="utf-8") as f:
            prev = json.load(f)
    old = prev.get("snap", {})
    snap = _snap(paths)
    details, moving = [], False
    for p, s in snap.items():
        if s is None:
            details.append("%s: not written yet" % p)
            continue
        o = old.get(p)
        age = now - s[1]
        if o is None:
            details.append("%s: first sight (size %d, written %.0fs ago)" % (p, s[0], age))
            moving = moving or age <= fresh_s
        elif s != o:
            details.append("%s: changed (size %d -> %d)" % (p, o[0], s[0]))
            moving = True
        else:
            details.append("%s: unchanged (written %.0fs ago)" % (p, age))
            moving = moving or age <= fresh_s
    if all(s is None for s in snap.values()):
        label = "NOTHING YET"
        idle_streak = prev.get("idle_streak", 0)
    elif moving:
        label, idle_streak = "MOVING", 0
    else:
        idle_streak = prev.get("idle_streak", 0) + 1
        label = "STUCK" if idle_streak >= 2 else "IDLE"
    with open(state_path, "w", encoding="utf-8") as f:
        json.dump({"snap": snap, "idle_streak": idle_streak, "checked": now}, f)
    return label, details


def _selftest():
    import tempfile
    results = []

    def check(desc, ok):
        results.append(ok)
        print(("PASS " if ok else "FAIL ") + desc)

    with tempfile.TemporaryDirectory() as d:
        prog = os.path.join(d, "progress.json")
        state = os.path.join(d, "pulse.json")
        label, _ = pulse([prog], state)
        check("no output file yet reads NOTHING YET (not stuck)", label == "NOTHING YET")

        with open(prog, "w") as f:
            f.write("1")
        label, _ = pulse([prog], state)
        check("freshly written file reads MOVING", label == "MOVING")

        with open(prog, "a") as f:
            f.write("22")
        label, det = pulse([prog], state)
        check("grown file reads MOVING with the size change", label == "MOVING" and "1 -> 3" in det[0])

        old = time.time() - 3600
        os.utime(prog, (old, old))
        pulse([prog], state)  # registers the new mtime: counts as a change
        later = time.time()
        label1, _ = pulse([prog], state, now=later)
        check("unchanged, old file reads IDLE on the first quiet check", label1 == "IDLE")
        label2, _ = pulse([prog], state, now=later + 60)
        check("IDLE twice in a row reads STUCK", label2 == "STUCK")

        with open(prog, "a") as f:
            f.write("3")
        label, _ = pulse([prog], state)
        check("a write after STUCK resets to MOVING", label == "MOVING")
    return all(results)


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv[0] == "--state" and len(argv) >= 3:
        label, details = pulse(argv[2:], argv[1])
        for line in details:
            print("  " + line)
        print(label)
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
