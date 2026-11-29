"""cas.py - content-addressed blob store on disk (pure stdlib).

Layout under ROOT:
    objects/ab/cdef...   blob whose sha256 is "abcdef..." (2-hex-char shard dirs)
    refs/<name>          one line: the 64-hex hash the ref points at
    tmp/                 staging area for atomic writes (temp file + os.replace)

put(bytes) -> sha256 hex (identical content is stored once); get(hash) re-hashes
on read and raises IntegrityError on mismatch; verify_all() re-hashes every blob;
set_ref() is atomic (readers see the old or the new hash, never a torn file);
gc(dry_run) deletes blobs no ref points at.

    python cas.py --selftest
    python cas.py --root DIR put FILE            # prints hash
    python cas.py --root DIR get HASH OUTFILE
    python cas.py --root DIR verify
    python cas.py --root DIR ref NAME [HASH]     # read or set a ref
    python cas.py --root DIR refs
    python cas.py --root DIR gc [--dry-run]
"""
import hashlib
import os
import re
import shutil
import sys
import tempfile

_HEX64 = re.compile(r"^[0-9a-f]{64}$")
_REFNAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
CHUNK = 1 << 20


class IntegrityError(Exception):
    pass


def _check_hash(h):
    if not isinstance(h, str) or not _HEX64.match(h):
        raise ValueError("malformed hash %r (want 64 lowercase hex chars)" % (h,))
    return h


def _check_ref(name):
    if not isinstance(name, str) or not _REFNAME.match(name) or name.endswith(".lock"):
        raise ValueError("bad ref name %r (letters, digits, . _ -; no path parts)" % (name,))
    return name


class Store:
    def __init__(self, root):
        self.root = os.path.abspath(root)
        self.objects = os.path.join(self.root, "objects")
        self.refs_dir = os.path.join(self.root, "refs")
        self.tmp = os.path.join(self.root, "tmp")
        for d in (self.objects, self.refs_dir, self.tmp):
            os.makedirs(d, exist_ok=True)
        self.stats = {"puts": 0, "dedup_hits": 0, "written": 0}

    # ---- blobs
    def path_of(self, h):
        _check_hash(h)
        return os.path.join(self.objects, h[:2], h[2:])

    def _stage(self, chunks, fsync):
        """Write chunks to a temp file, hashing as we go. -> (tmp_path, hex)."""
        sha = hashlib.sha256()
        fd, tmp = tempfile.mkstemp(prefix="blob-", dir=self.tmp)
        try:
            with os.fdopen(fd, "wb") as f:
                for c in chunks:
                    sha.update(c)
                    f.write(c)
                f.flush()
                if fsync:
                    os.fsync(f.fileno())
        except BaseException:
            os.remove(tmp)
            raise
        return tmp, sha.hexdigest()

    def _commit(self, tmp, h):
        self.stats["puts"] += 1
        dest = self.path_of(h)
        if os.path.exists(dest):
            os.remove(tmp)
            self.stats["dedup_hits"] += 1
            return h
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        os.replace(tmp, dest)
        self.stats["written"] += 1
        return h

    def put(self, data, fsync=False):
        if not isinstance(data, (bytes, bytearray, memoryview)):
            raise TypeError("put() takes bytes, got %s" % type(data).__name__)
        data = bytes(data)
        h = hashlib.sha256(data).hexdigest()
        if os.path.exists(self.path_of(h)):       # fast dedup, no temp write
            self.stats["puts"] += 1
            self.stats["dedup_hits"] += 1
            return h
        tmp, h2 = self._stage([data], fsync)
        return self._commit(tmp, h2)

    def put_file(self, path, fsync=False):
        """Stream a (possibly large) file in 1 MiB chunks."""
        def chunks():
            with open(path, "rb") as f:
                while True:
                    c = f.read(CHUNK)
                    if not c:
                        return
                    yield c
        tmp, h = self._stage(chunks(), fsync)
        return self._commit(tmp, h)

    def has(self, h):
        return os.path.exists(self.path_of(h))

    def get(self, h):
        p = self.path_of(h)                      # validates the hash first
        if not os.path.exists(p):
            raise KeyError("no blob %s" % h)
        with open(p, "rb") as f:
            data = f.read()
        got = hashlib.sha256(data).hexdigest()
        if got != h:
            raise IntegrityError("blob %s is corrupt: content hashes to %s" % (h, got))
        return data

    def iter_hashes(self):
        for shard in sorted(os.listdir(self.objects)):
            sd = os.path.join(self.objects, shard)
            if not os.path.isdir(sd):
                continue
            for rest in sorted(os.listdir(sd)):
                yield shard + rest

    def verify_all(self):
        """-> (n_checked, bad) where bad = [(name, reason)]. Streams each blob."""
        bad, n = [], 0
        for name in self.iter_hashes():
            n += 1
            if not _HEX64.match(name):
                bad.append((name, "not a valid blob name"))
                continue
            sha = hashlib.sha256()
            with open(self.path_of(name), "rb") as f:
                for c in iter(lambda: f.read(CHUNK), b""):
                    sha.update(c)
            if sha.hexdigest() != name:
                bad.append((name, "content hashes to %s" % sha.hexdigest()))
        return n, bad

    # ---- refs
    def set_ref(self, name, h, fsync=True):
        _check_ref(name)
        _check_hash(h)
        if not self.has(h):
            raise KeyError("refusing ref %s -> %s: blob not in store" % (name, h))
        fd, tmp = tempfile.mkstemp(prefix="ref-", dir=self.tmp)
        try:
            with os.fdopen(fd, "w", encoding="ascii", newline="\n") as f:
                f.write(h + "\n")
                f.flush()
                if fsync:
                    os.fsync(f.fileno())
            os.replace(tmp, os.path.join(self.refs_dir, name))
        except BaseException:
            if os.path.exists(tmp):
                os.remove(tmp)
            raise

    def get_ref(self, name):
        _check_ref(name)
        p = os.path.join(self.refs_dir, name)
        if not os.path.exists(p):
            return None
        with open(p, encoding="ascii") as f:
            return _check_hash(f.read().strip())

    def refs(self):
        return {n: self.get_ref(n) for n in sorted(os.listdir(self.refs_dir)) if _REFNAME.match(n)}

    def delete_ref(self, name):
        p = os.path.join(self.refs_dir, _check_ref(name))
        if os.path.exists(p):
            os.remove(p)

    # ---- gc
    def gc(self, dry_run=True):
        """Remove blobs no ref points at. -> list of unreachable hashes (removed unless dry_run).
        Also clears stale temp files when not a dry run."""
        live = set(self.refs().values())
        dead = [h for h in self.iter_hashes() if h not in live]
        if not dry_run:
            for h in dead:
                p = os.path.join(self.objects, h[:2], h[2:])
                os.remove(p)
                try:
                    os.rmdir(os.path.dirname(p))
                except OSError:
                    pass                          # shard still has other blobs
            for t in os.listdir(self.tmp):
                os.remove(os.path.join(self.tmp, t))
        return dead


# ---------------------------------------------------------------- selftest
def _selftest():
    import random
    rng = random.Random(11)
    ok_all = True
    root = tempfile.mkdtemp(prefix="cas-selftest-")

    def check(name, cond, info=""):
        nonlocal ok_all
        print("%s %s %s" % ("PASS" if cond else "FAIL", name, info))
        ok_all = ok_all and bool(cond)

    try:
        s = Store(os.path.join(root, "store"))
        # 1 roundtrip incl. empty and a streamed file
        blobs = [b""] + [bytes(rng.getrandbits(8) for _ in range(rng.randint(1, 3000))) for _ in range(99)]
        hs = [s.put(b) for b in blobs]
        rt = all(s.get(h) == b for h, b in zip(hs, blobs))
        fp = os.path.join(root, "big.bin")
        big = os.urandom(CHUNK * 2 + 123)
        with open(fp, "wb") as f:
            f.write(big)
        hb = s.put_file(fp)
        rt = rt and s.get(hb) == big and hb == hashlib.sha256(big).hexdigest()
        sharded = os.path.isfile(os.path.join(s.objects, hs[1][:2], hs[1][2:]))
        check("roundtrip", rt and sharded and hs[0] == hashlib.sha256(b"").hexdigest(),
              "(100 blobs + 2.0 MiB streamed file read back byte-exact, sharded objects/xx/...)")

        # 2 dedup
        n_before = sum(1 for _ in s.iter_hashes())
        s.stats = {"puts": 0, "dedup_hits": 0, "written": 0}
        for _ in range(3):
            for b in blobs[:10]:
                s.put(b)
        s.put_file(fp)
        n_after = sum(1 for _ in s.iter_hashes())
        check("dedup", n_after == n_before == 101 and s.stats["dedup_hits"] == 31
              and s.stats["written"] == 0 and not os.listdir(s.tmp),
              "(31 re-puts -> %d dedup hits, 0 new files, store stays %d blobs)"
              % (s.stats["dedup_hits"], n_after))

        # 3 tamper detected on get and by verify_all
        victim = hs[5]
        vp = s.path_of(victim)
        raw = bytearray(open(vp, "rb").read())
        raw[len(raw) // 2] ^= 0x01                 # one bit of bit-rot
        with open(vp, "wb") as f:
            f.write(bytes(raw))
        got_err = False
        try:
            s.get(victim)
        except IntegrityError:
            got_err = True
        n, bad = s.verify_all()
        check("tamper_detected", got_err and [b[0] for b in bad] == [victim] and n == 101,
              "(1 flipped bit: get raised IntegrityError; verify_all %d checked, %d bad)" % (n, len(bad)))
        with open(vp, "wb") as f:                  # heal for later checks
            f.write(blobs[5])

        # 4 refs: atomic update, no temp left, bad target refused and old value kept
        s.set_ref("prices-2026-10-15", hs[1])
        s.set_ref("prices-2026-10-15", hs[2])
        v1 = s.get_ref("prices-2026-10-15")
        refused = False
        try:
            s.set_ref("prices-2026-10-15", "0" * 64)  # well-formed but absent
        except KeyError:
            refused = True
        v2 = s.get_ref("prices-2026-10-15")
        with open(os.path.join(s.refs_dir, "prices-2026-10-15"), "rb") as f:
            raw_ref = f.read()
        check("refs_atomic_update", v1 == v2 == hs[2] and refused and not os.listdir(s.tmp)
              and raw_ref == (hs[2] + "\n").encode(),
              "(ref moved %s..->%s.., dangling target refused, old value kept, 0 temp files)"
              % (hs[1][:8], hs[2][:8]))

        # 5 gc: dry run removes nothing; real run removes exactly the unreferenced
        s.set_ref("keep-big", hb)
        live = {hs[2], hb}
        dead_dry = s.gc(dry_run=True)
        still = sum(1 for _ in s.iter_hashes())
        dead = s.gc(dry_run=False)
        left = set(s.iter_hashes())
        survivors_ok = s.get(hs[2]) == blobs[2] and s.get(hb) == big
        check("gc_only_unreferenced", len(dead_dry) == 99 and still == 101 and sorted(dead) == sorted(dead_dry)
              and left == live and survivors_ok,
              "(dry-run listed %d, removed 0 (still %d); real gc removed %d, kept %d referenced)"
              % (len(dead_dry), still, len(dead), len(left)))

        # 6 planted bad input
        rejected = 0
        for fn in (lambda: s.put("text not bytes"), lambda: s.put(None),
                   lambda: s.get("ABC"), lambda: s.get("../" + "a" * 61),
                   lambda: s.get(hs[2].upper()), lambda: s.set_ref("../escape", hs[2]),
                   lambda: s.set_ref("ok", "zz" * 32)):
            try:
                fn()
            except (TypeError, ValueError):
                rejected += 1
        check("bad_input_rejected", rejected == 7 and set(s.iter_hashes()) == live,
              "(%d/7 rejected: str/None put, 3 malformed hashes, path-escaping ref, non-hex target)" % rejected)

        # 7 stray file in objects (e.g. a mis-named copy) flagged by verify_all
        os.makedirs(os.path.join(s.objects, "zz"), exist_ok=True)
        with open(os.path.join(s.objects, "zz", "junk"), "wb") as f:
            f.write(b"x")
        n, bad = s.verify_all()
        check("verify_flags_stray", [b[0] for b in bad] == ["zzjunk"], "(%d checked, stray flagged)" % n)
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return ok_all


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    root = "."
    if argv[0] == "--root" and len(argv) >= 2:
        root, argv = argv[1], argv[2:]
    if not argv:
        print(__doc__)
        return 2
    s = Store(root)
    cmd, rest = argv[0], argv[1:]
    if cmd == "put" and rest:
        print(s.put_file(rest[0]))
    elif cmd == "get" and len(rest) == 2:
        data = s.get(rest[0])
        with open(rest[1], "wb") as f:
            f.write(data)
    elif cmd == "verify":
        n, bad = s.verify_all()
        for name, why in bad:
            print("BAD", name, why)
        print("checked", n, "bad", len(bad))
        return 1 if bad else 0
    elif cmd == "ref" and rest:
        if len(rest) == 2:
            s.set_ref(rest[0], rest[1])
        print(s.get_ref(rest[0]))
    elif cmd == "refs":
        for k, v in s.refs().items():
            print(k, v)
    elif cmd == "gc":
        dry = "--dry-run" in rest
        dead = s.gc(dry_run=dry)
        print("%s %d unreachable blobs" % ("would remove" if dry else "removed", len(dead)))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
