"""Two guards fetch_texts.py did not have, both of which already bit.

2026-11-05: two copies of `fetch_texts.py --cap-gb 12 --max-mb 5` were found running at once (PIDs 7544 and
5216, started 2026-11-04 18:11 and 19:00) against 5.1 GB of free disk. The only stop condition was
`used >= cap_bytes`, so the effective promise was 24 GB of downloads into 5 GB of space, and the disk fell
from 6.3 GB to 5.1 GB free while a session watched. Nothing refused.

The second copy is not hypothetical either: `main()` already carries a comment about "a torn append (two runs
writing at once)" leaving fragments in fetched.tsv, so concurrent runs have already corrupted the log once.

No network, no real disk writes: both guards take their inputs by argument so they can be tested exactly.
"""
import os
import pathlib
import sys
import tempfile

sys.path.insert(0, r"C:\Autotrade\brain\library")
import fetch_texts as F

fails = []


def check(label, got, want):
    ok = got == want
    print(("PASS  " if ok else "FAIL  ") + label + "  got=" + repr(got) + " want=" + repr(want))
    if not ok:
        fails.append(label)


GB = 1024 ** 3

# ---------------------------------------------------------------- 1. the free-space floor
# Plenty of room: no complaint.
check("floor: 20 GB free is fine", F.space_problem(free=20 * GB) is None, True)

# Below the floor: refused, and the reason names both numbers so the operator can act on it.
why = F.space_problem(free=2 * GB)
check("floor: 2 GB free is refused", why is not None and "DISK_FLOOR" in why, True)
check("floor: the reason names the free space", "2.00" in (why or ""), True)
check("floor: the reason names the floor", f"{F.FLOOR_BYTES / GB:.2f}" in (why or ""), True)

# Exactly at the floor is allowed; one byte under is not. The boundary is where a guard is usually wrong.
check("floor: exactly at the floor passes", F.space_problem(free=F.FLOOR_BYTES) is None, True)
check("floor: one byte under the floor fails", F.space_problem(free=F.FLOOR_BYTES - 1) is not None, True)

# `need` is the next file: enough room now but not after this download is still a refusal, which is the
# mid-run check. Without it a run stops only after it has already written the file that crossed the line.
check("floor: a download that would cross the floor is refused",
      F.space_problem(need=2 * GB, free=F.FLOOR_BYTES + GB) is not None, True)
check("floor: a download that stays above the floor is fine",
      F.space_problem(need=10, free=F.FLOOR_BYTES + GB) is None, True)

# The floor must be a real number, not zero, or the guard is decoration.
check("floor: FLOOR_BYTES is at least 1 GB", F.FLOOR_BYTES >= GB, True)

# ---------------------------------------------------------------- 2. one copy at a time
tmp = pathlib.Path(tempfile.mkdtemp(prefix="locktest_"))
lock = tmp / "fetch.lock"

# No lock file: the first copy takes it and writes its own pid.
check("lock: a free lock is taken", F.take_lock(lock) is None, True)
check("lock: the lock holds this pid", lock.read_text(encoding="utf-8").strip(), str(os.getpid()))

# A lock held by a LIVE and DIFFERENT process refuses the second copy and names the pid. The holder must be a
# foreign pid: a real second copy is another process, and an earlier draft of this test wrote its OWN pid, which
# is a scenario that cannot happen and made the guard look broken when it was not.
OTHER = os.getpid() + 1
lock.write_text(str(OTHER), encoding="utf-8")
why = F.take_lock(lock, alive=lambda pid: True)
check("lock: a live holder refuses a second copy", why is not None and "ALREADY_RUNNING" in why, True)
check("lock: the refusal names the holder's pid", str(OTHER) in (why or ""), True)
check("lock: a refused copy does not steal the lock", lock.read_text(encoding="utf-8").strip(), str(OTHER))

# Deliberately re-entrant for the SAME pid: a run that re-checks its own lock must not refuse itself.
lock.write_text(str(os.getpid()), encoding="utf-8")
check("lock: our own lock is re-entrant", F.take_lock(lock, alive=lambda pid: True) is None, True)

# A lock left behind by a DEAD process must not block forever: a crashed run would otherwise need a human.
check("lock: a stale lock from a dead pid is taken over", F.take_lock(lock, alive=lambda pid: False) is None, True)

# A corrupt lock file is a stale lock, not a crash.
lock.write_text("not-a-pid", encoding="utf-8")
check("lock: a corrupt lock file is taken over", F.take_lock(lock, alive=lambda pid: True) is None, True)

# Releasing removes the file, and releasing twice is not an error.
F.release_lock(lock)
check("lock: release removes the file", lock.exists(), False)
F.release_lock(lock)
check("lock: releasing an absent lock is harmless", lock.exists(), False)

print()
if fails:
    print(f"{len(fails)} FAILED: {fails}")
    raise SystemExit(1)
print("all fetch guard checks passed")
