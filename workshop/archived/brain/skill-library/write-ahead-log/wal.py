"""wal.py - crash-safe append-only write-ahead log (pure stdlib).

Record format, one per line (UTF-8):
    <seq>\t<crc32 as 8 hex>\t<compact JSON payload>\n
The CRC32 covers the bytes "<seq>\t<payload>", so a flipped byte in either the
sequence number or the payload is caught. Payloads are canonical JSON
(sort_keys, no NaN/Infinity); anything json cannot encode is rejected BEFORE a
byte is written.

Replay rules:
  * a bad / torn record with NO good record after it  -> clean stop: the good
    prefix is returned and the result says where the bad tail starts;
  * a bad record FOLLOWED by good records (mid-log corruption) -> CorruptionError
    unless skip_corrupt=True (then the bad lines are skipped and reported);
  * sequence numbers must run base+1, base+2, ... -> SequenceGapError unless
    allow_gaps=True (gaps are always listed in the result).

Compaction writes <log>.snap (state + last_seq, checksummed, temp + os.replace)
and then atomically replaces the log with an empty one. Recovery applies only
records with seq > snapshot.last_seq, so a crash between the two steps (or a
second replay) never double-applies anything.

    python wal.py --selftest
    python wal.py replay  LOG [--skip-corrupt] [--allow-gaps]
    python wal.py append  LOG JSON [--fsync]
    python wal.py repair  LOG          # truncate a torn/corrupt tail
"""
import json
import os
import shutil
import sys
import tempfile
import zlib


class CorruptionError(Exception):
    pass


class SequenceGapError(Exception):
    pass


def _encode_payload(data):
    # raises TypeError / ValueError for non-serializable or NaN/Inf input
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False,
                      ensure_ascii=False)


def _crc(seq, payload):
    return "%08x" % (zlib.crc32(("%d\t%s" % (seq, payload)).encode("utf-8")) & 0xFFFFFFFF)


def encode_record(seq, data):
    if not isinstance(seq, int) or isinstance(seq, bool) or seq < 1:
        raise ValueError("seq must be a positive int, got %r" % (seq,))
    payload = _encode_payload(data)
    return ("%d\t%s\t%s\n" % (seq, _crc(seq, payload), payload)).encode("utf-8")


def _decode_line(raw):
    """raw: bytes of one line WITHOUT the newline. Returns (seq, data) or None."""
    try:
        text = raw.decode("utf-8")
        seq_s, crc_s, payload = text.split("\t", 2)
        seq = int(seq_s)
        if seq < 1 or str(seq) != seq_s or crc_s != _crc(seq, payload):
            return None
        return seq, json.loads(payload)
    except (UnicodeDecodeError, ValueError):
        return None


class ReplayResult:
    def __init__(self):
        self.records = []        # list of (seq, data), good records in order
        self.good = 0
        self.good_bytes = 0      # byte length of the clean prefix (before first bad record)
        self.corrupt_at = None   # byte offset where the first bad record starts
        self.corrupt_line = None  # 1-based line number of the first bad record
        self.tail_bad = False    # True when the bad region is a tail (clean stop)
        self.torn = False        # True when the last line had no newline (crash mid-write)
        self.skipped = []        # (line_no, byte_offset) of skipped mid-log bad lines
        self.gaps = []           # (expected_seq, got_seq)
        self.last_seq = 0

    def summary(self):
        s = "good=%d last_seq=%d" % (self.good, self.last_seq)
        if self.corrupt_at is not None:
            s += " bad_from_byte=%d line=%d tail=%s torn=%s" % (
                self.corrupt_at, self.corrupt_line, self.tail_bad, self.torn)
        if self.skipped:
            s += " skipped=%d" % len(self.skipped)
        if self.gaps:
            s += " gaps=%s" % self.gaps
        return s


def replay(path, base_seq=0, skip_corrupt=False, allow_gaps=False):
    """Read every good record of the log at `path`. base_seq = last seq already
    covered by a snapshot (the first record must be base_seq+1, or anything
    <= base_seq which is a leftover from an interrupted compaction)."""
    res = ReplayResult()
    res.last_seq = base_seq
    if not os.path.exists(path):
        return res
    with open(path, "rb") as f:
        blob = f.read()
    parts = blob.split(b"\n")
    if parts and parts[-1] == b"":
        parts.pop()                      # file ended with a newline: no partial line
    elif parts:
        res.torn = True                  # last line has no newline
    offset = 0
    bad = []                             # (line_no, offset) of bad lines not yet resolved
    decoded = []
    for i, raw in enumerate(parts):
        is_last_partial = res.torn and i == len(parts) - 1
        rec = None if is_last_partial else _decode_line(raw)
        decoded.append((i + 1, offset, rec))
        offset += len(raw) + 1
    # find the last good record: everything bad after it is the tail
    last_good_idx = max((k for k, (_, _, r) in enumerate(decoded) if r is not None), default=-1)
    expected = None
    for k, (line_no, off, rec) in enumerate(decoded):
        if rec is None:
            if res.corrupt_at is None:
                res.corrupt_at, res.corrupt_line = off, line_no
            if k > last_good_idx:
                res.tail_bad = True
                break
            if not skip_corrupt:
                raise CorruptionError(
                    "mid-log corruption at line %d (byte %d) followed by good records; "
                    "pass skip_corrupt=True to skip it" % (line_no, off))
            res.skipped.append((line_no, off))
            continue
        seq, data = rec
        if seq <= base_seq:
            continue                     # already folded into the snapshot
        if expected is None:
            expected = base_seq + 1
        if seq != expected:
            res.gaps.append((expected, seq))
            if not allow_gaps:
                raise SequenceGapError("sequence gap at line %d: expected %d got %d"
                                       % (line_no, expected, seq))
        res.records.append((seq, data))
        res.last_seq = seq
        expected = seq + 1
        if res.corrupt_at is None:
            res.good_bytes = off + len(parts[k]) + 1
    res.good = len(res.records)
    if res.corrupt_at is None:
        res.good_bytes = len(blob)
    return res


def _atomic_write(path, data_bytes):
    d = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", dir=d)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data_bytes)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def read_snapshot(snap_path):
    """-> (last_seq, state) or (0, None) when no snapshot. Raises CorruptionError on a bad one."""
    if not os.path.exists(snap_path):
        return 0, None
    with open(snap_path, "rb") as f:
        raw = f.read().decode("utf-8")
    try:
        crc_s, body = raw.split("\t", 1)
        if crc_s != "%08x" % (zlib.crc32(body.encode("utf-8")) & 0xFFFFFFFF):
            raise ValueError("crc")
        obj = json.loads(body)
        return int(obj["last_seq"]), obj["state"]
    except (ValueError, KeyError) as e:
        raise CorruptionError("snapshot %s is corrupt (%s)" % (snap_path, e))


class WAL:
    """Appender. Opening replays the log to find the next seq; with repair=True a
    bad tail (torn last write) is truncated so new records follow the good prefix."""

    def __init__(self, path, fsync=False, repair=True):
        self.path = path
        self.snap_path = path + ".snap"
        self.fsync = fsync
        self.base_seq, _ = read_snapshot(self.snap_path)
        res = replay(path, base_seq=self.base_seq)
        if res.corrupt_at is not None:
            if not repair:
                raise CorruptionError("log has a bad tail at byte %d; open with repair=True"
                                      % res.corrupt_at)
            with open(path, "r+b") as f:
                f.truncate(res.good_bytes)
        self.last_seq = res.last_seq

    def append(self, data):
        seq = self.last_seq + 1
        line = encode_record(seq, data)          # validation happens before any write
        with open(self.path, "ab") as f:
            f.write(line)
            f.flush()
            if self.fsync:
                os.fsync(f.fileno())
        self.last_seq = seq
        return seq

    def compact(self, state):
        """Fold everything up to last_seq into a snapshot, then start an empty log."""
        body = json.dumps({"last_seq": self.last_seq, "state": state}, sort_keys=True,
                          separators=(",", ":"), allow_nan=False, ensure_ascii=False)
        crc = "%08x" % (zlib.crc32(body.encode("utf-8")) & 0xFFFFFFFF)
        _atomic_write(self.snap_path, ("%s\t%s" % (crc, body)).encode("utf-8"))
        _atomic_write(self.path, b"")            # crash before this line is harmless
        self.base_seq = self.last_seq


def recover(path, apply_fn, init_state, skip_corrupt=False, allow_gaps=False):
    """Rebuild state = snapshot (or init_state) + every log record with seq > snapshot.
    apply_fn(state, data) -> new state. Returns (state, last_seq, ReplayResult)."""
    base, snap_state = read_snapshot(path + ".snap")
    state = init_state if snap_state is None else snap_state
    res = replay(path, base_seq=base, skip_corrupt=skip_corrupt, allow_gaps=allow_gaps)
    applied = base
    for seq, data in res.records:
        if seq <= applied:
            continue                              # idempotent: never apply a seq twice
        state = apply_fn(state, data)
        applied = seq
    return state, applied, res


# ---------------------------------------------------------------- selftest
def _selftest():
    import random
    rng = random.Random(7)
    ok_all = True
    root = tempfile.mkdtemp(prefix="wal-selftest-")

    def check(name, cond, info=""):
        nonlocal ok_all
        print("%s %s %s" % ("PASS" if cond else "FAIL", name, info))
        ok_all = ok_all and bool(cond)

    try:
        # 1 roundtrip
        p = os.path.join(root, "a.log")
        w = WAL(p, fsync=True)
        recs = [{"i": i, "px": round(rng.uniform(1, 100), 4), "tag": rng.choice(["b", "s", "x\ty\n"])}
                for i in range(200)]
        for r in recs:
            w.append(r)
        res = replay(p)
        check("roundtrip", [d for _, d in res.records] == recs and res.last_seq == 200
              and res.corrupt_at is None, "(200 appended, %d replayed, seqs 1..%d)" % (res.good, res.last_seq))

        # 2 torn tail: simulate a crash mid-write of record 201
        full = encode_record(201, {"i": 200})
        size_before = os.path.getsize(p)
        with open(p, "ab") as f:
            f.write(full[: len(full) // 2])
        res = replay(p)
        good_prefix = res.good == 200 and res.tail_bad and res.torn and res.corrupt_at == size_before
        w2 = WAL(p)                                   # repair truncates the torn tail
        s = w2.append({"i": 200})
        res2 = replay(p)
        check("torn_tail_recovered", good_prefix and s == 201 and res2.good == 201
              and res2.corrupt_at is None,
              "(good=%d, bad tail at byte %d of %d, after repair next seq=%d)"
              % (res.good, res.corrupt_at, size_before + len(full) // 2, s))

        # 3 flipped byte in a middle record
        with open(p, "rb") as f:
            blob = bytearray(f.read())
        lines = bytes(blob).split(b"\n")
        off = sum(len(l) + 1 for l in lines[:99])        # start of line 100
        pos = off + lines[99].index(b'"i":') + 4         # first digit of "i"
        blob[pos] = ord("7") if blob[pos] != ord("7") else ord("8")
        with open(p, "wb") as f:
            f.write(bytes(blob))
        raised = False
        try:
            replay(p)
        except CorruptionError as e:
            raised = "line 100" in str(e)
        res = replay(p, skip_corrupt=True, allow_gaps=True)
        check("midlog_flip_detected", raised and res.skipped == [(100, off)] and res.good == 200
              and res.gaps == [(100, 101)],
              "(refused at line 100 byte %d; skip mode: good=%d skipped=%d gap=%s)"
              % (off, res.good, len(res.skipped), res.gaps))

        # 4 sequence gap with valid checksums
        g = os.path.join(root, "gap.log")
        with open(g, "wb") as f:
            for sq in (1, 2, 3, 5, 6):
                f.write(encode_record(sq, {"v": sq}))
        raised = False
        try:
            replay(g)
        except SequenceGapError:
            raised = True
        res = replay(g, allow_gaps=True)
        check("sequence_gap_detected", raised and res.gaps == [(4, 5)] and res.good == 5,
              "(gap expected 4 got 5; allow_gaps keeps %d records)" % res.good)

        # 5 compaction preserves state
        def apply_fn(state, d):
            state = dict(state)
            state["n"] += 1
            state["sum"] += d["q"]
            return state
        c = os.path.join(root, "c.log")
        w = WAL(c)
        qs = [rng.randint(-50, 50) for _ in range(300)]
        for q in qs[:150]:
            w.append({"q": q})
        st, last, _ = recover(c, apply_fn, {"n": 0, "sum": 0})
        w.compact(st)
        size_after = os.path.getsize(c)
        for q in qs[150:]:
            w.append({"q": q})
        st2, last2, res = recover(c, apply_fn, {"n": 0, "sum": 0})
        check("compaction_preserves_state", st2 == {"n": 300, "sum": sum(qs)} and last2 == 300
              and size_after == 0 and res.good == 150,
              "(state n=%d sum=%d, log after compact %d bytes, 150 replayed on top of snapshot)"
              % (st2["n"], st2["sum"], size_after))

        # 6 idempotent apply: crash between snapshot write and log reset, and double recover
        d = os.path.join(root, "d.log")
        w = WAL(d)
        for q in qs[:100]:
            w.append({"q": q})
        st, _, _ = recover(d, apply_fn, {"n": 0, "sum": 0})
        old_log = open(d, "rb").read()
        w.compact(st)
        with open(d, "wb") as f:                    # simulate: log reset never happened
            f.write(old_log)
        w = WAL(d)
        for q in qs[100:120]:
            w.append({"q": q})
        r1 = recover(d, apply_fn, {"n": 0, "sum": 0})[0]
        r2 = recover(d, apply_fn, {"n": 0, "sum": 0})[0]
        check("idempotent_apply", r1 == r2 == {"n": 120, "sum": sum(qs[:120])} and w.last_seq == 120,
              "(stale log of 100 already-snapshotted records ignored; n=%d twice)" % r1["n"])

        # 7 planted bad input: non-serializable / NaN rejected, log untouched
        e = os.path.join(root, "e.log")
        w = WAL(e)
        w.append({"ok": 1})
        before = open(e, "rb").read()
        rejected = 0
        for bad in ({"x": object()}, {"x": float("nan")}, {1, 2}):
            try:
                w.append(bad)
            except (TypeError, ValueError):
                rejected += 1
        after = open(e, "rb").read()
        check("bad_input_rejected", rejected == 3 and before == after and w.last_seq == 1,
              "(%d/3 bad records rejected, log bytes unchanged, next seq still 2)" % rejected)

        # 8 corrupted (not torn) last record = tail -> clean stop
        f8 = os.path.join(root, "f.log")
        with open(f8, "wb") as f:
            for sq in range(1, 11):
                line = encode_record(sq, {"v": sq})
                if sq == 10:
                    line = line.replace(b'"v":10', b'"v":11')
                f.write(line)
        res = replay(f8)
        check("corrupt_last_record_is_tail", res.good == 9 and res.tail_bad and not res.torn
              and res.corrupt_line == 10, "(good=%d, bad tail line %d, no exception)"
              % (res.good, res.corrupt_line))
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return ok_all


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    cmd, rest = argv[0], argv[1:]
    if cmd == "replay" and rest:
        base, _ = read_snapshot(rest[0] + ".snap")
        res = replay(rest[0], base_seq=base, skip_corrupt="--skip-corrupt" in rest,
                     allow_gaps="--allow-gaps" in rest)
        for seq, data in res.records:
            print(seq, json.dumps(data, sort_keys=True))
        print("#", res.summary(), file=sys.stderr)
        return 0
    if cmd == "append" and len(rest) >= 2:
        print(WAL(rest[0], fsync="--fsync" in rest).append(json.loads(rest[1])))
        return 0
    if cmd == "repair" and rest:
        w = WAL(rest[0], repair=True)
        print("last_seq", w.last_seq)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
