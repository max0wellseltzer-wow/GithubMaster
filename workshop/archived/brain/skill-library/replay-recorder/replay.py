"""replay.py - record-and-replay cassettes for deterministic offline tests.

Wrap any function that touches the outside world (HTTP fetcher, clock, random
source, API client). In "record" mode the real function runs and each call is
written to a JSON-lines cassette as (function name, canonical args, result).
In "replay" mode the recorded result is returned and the real function is
never called. Pure stdlib.

    from replay import Cassette
    with Cassette("tests/cassettes/harvest.jsonl", mode="record") as cas:   # or "replay" / "auto"
        fetch = cas.wrap(my_http_get)            # or @cas.wrap on a def
        now = cas.clock                          # FrozenClock from the header
        rng = cas.rng                            # random.Random seeded from the header
        run_harvester(fetch=fetch, now=now, rng=rng)
        cas.assert_exhausted()                   # replay: every recording was used

Cassette format (one JSON object per line):
    {"type":"header","version":1,"clock":{"start":..,"step":..},"seed":"..","h":..}
    {"type":"call","seq":0,"fn":"mod.fetch","args":{..},"result":..,"h":..}
    {"type":"call","seq":1,"fn":"mod.fetch","args":{..},"error":{"type":..,"msg":..},"h":..}
"h" chains sha256 over every line, so an edited, deleted, reordered or
truncated line is rejected on load.

Matching (replay):
    ordered=True   the call must match the NEXT unused recording (fn + args)
    ordered=False  the call may match ANY unused recording
    strict=True    a non-matching call raises CassetteDrift/UnrecordedCall
                   with a field-level diff
    strict=False   a non-matching call falls through to the real function
                   (counted in cas.passthrough, not recorded)

Rules:
  * Args are bound to parameter names (inspect.signature) and canonicalized
    (tuples -> lists, sorted keys). Non-JSON args raise CassetteError.
  * Results must survive a JSON round trip unchanged (no tuples, sets, NaN,
    int dict keys, objects); otherwise RecordError at record time and nothing
    is written.
  * Args/kwargs (and nested dict keys) whose names look like secrets
    (api_key, token, secret, password, authorization, cookie, ...) are stored
    as "<redacted>" and matched as such, so replay works with any secret.
    Those secret values are also scrubbed from recorded results and error
    messages (APIs that echo a key back), so a replayed result can differ
    from the live one exactly where a secret appeared.
  * Exceptions raised by the real function are recorded and replayed as
    ReplayedError(type, msg).

    python replay.py --selftest
    python replay.py --show cassette.jsonl      verify chain + summarize
"""
import hashlib
import inspect
import json
import math
import os
import random
import re
import secrets
import shutil
import sys
import tempfile
import time

VERSION = 1
REDACTED = "<redacted>"
SECRET_RE = re.compile(
    r"(api[_-]?key|apikey|token|secret|passw(or)?d|passwd|authori[sz]ation|^auth$|credential|"
    r"private[_-]?key|session[_-]?id|cookie|signature)", re.I)


class CassetteError(Exception):
    pass


class RecordError(CassetteError):
    pass


class TamperedCassette(CassetteError):
    pass


class CassetteDrift(CassetteError):
    pass


class UnrecordedCall(CassetteDrift):
    pass


class ReplayedError(Exception):
    def __init__(self, etype, msg):
        super().__init__("%s: %s" % (etype, msg))
        self.etype = etype
        self.msg = msg


# ---------------------------------------------------------------- helpers
def _dumps(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False, ensure_ascii=True)


def _canon(obj, path="args"):
    if obj is None or isinstance(obj, (bool, str)):
        return obj
    if isinstance(obj, int):
        return obj
    if isinstance(obj, float):
        if not math.isfinite(obj):
            raise CassetteError("%s: non-finite float %r is not canonical" % (path, obj))
        return obj
    if isinstance(obj, (list, tuple)):
        return [_canon(x, "%s[%d]" % (path, i)) for i, x in enumerate(obj)]
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if not isinstance(k, str):
                raise CassetteError("%s: dict key %r is not a string" % (path, k))
            out[k] = _canon(v, "%s.%s" % (path, k))
        return out
    raise CassetteError("%s: %s is not JSON-canonicalizable" % (path, type(obj).__name__))


def redact(obj, name=None, found=None):
    """Replace values whose key/param name looks secret. Works on canonical data.
    String leaves of redacted values are appended to `found` (for scrubbing)."""
    if name is not None and SECRET_RE.search(name):
        if found is not None:
            _leaves(obj, found)
        return REDACTED
    if isinstance(obj, dict):
        return {k: redact(v, k, found) for k, v in obj.items()}
    if isinstance(obj, list):
        return [redact(v, None, found) for v in obj]
    return obj


def _leaves(obj, found):
    if isinstance(obj, str):
        found.append(obj)
    elif isinstance(obj, (int, float)) and not isinstance(obj, bool):
        found.append(str(obj))
    elif isinstance(obj, dict):
        for v in obj.values():
            _leaves(v, found)
    elif isinstance(obj, list):
        for v in obj:
            _leaves(v, found)


def scrub(obj, values):
    """Replace every occurrence of the given secret strings (len >= 4) in string
    leaves and dict keys with <redacted> - catches APIs that echo a secret back."""
    vals = sorted({v for v in values if len(v) >= 4}, key=len, reverse=True)
    if not vals:
        return obj

    def s(x):
        for v in vals:
            x = x.replace(v, REDACTED)
        return x

    def walk(o):
        if isinstance(o, str):
            return s(o)
        if isinstance(o, dict):
            return {s(k): walk(v) for k, v in o.items()}
        if isinstance(o, list):
            return [walk(v) for v in o]
        return o
    return walk(obj)


def _check_result(result):
    try:
        text = _dumps(result)
    except (TypeError, ValueError) as e:
        raise RecordError("result not JSON-serializable: %s" % e)
    back = json.loads(text)
    if not _strict_equal(back, result):
        raise RecordError("result does not survive a JSON round trip unchanged "
                          "(tuple/set/int keys/subclass?): %.120r" % (result,))
    return back


def _strict_equal(a, b):
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(_strict_equal(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(_strict_equal(x, y) for x, y in zip(a, b))
    return a == b


def diff(recorded, actual, path=""):
    """Field-level differences between two canonical values, as text lines."""
    out = []
    if isinstance(recorded, dict) and isinstance(actual, dict):
        for k in sorted(set(recorded) | set(actual)):
            p = "%s.%s" % (path, k) if path else k
            if k not in actual:
                out.append("  %s: only in recording (=%s)" % (p, _dumps(recorded[k])))
            elif k not in recorded:
                out.append("  %s: only in call (=%s)" % (p, _dumps(actual[k])))
            else:
                out.extend(diff(recorded[k], actual[k], p))
    elif isinstance(recorded, list) and isinstance(actual, list) and len(recorded) == len(actual):
        for i, (x, y) in enumerate(zip(recorded, actual)):
            out.extend(diff(x, y, "%s[%d]" % (path, i)))
    elif recorded != actual or type(recorded) is not type(actual):
        out.append("  %s: recorded=%s call=%s" % (path or "<value>", _dumps(recorded), _dumps(actual)))
    return out


def _chain(prev, body):
    return hashlib.sha256((prev + _dumps(body)).encode("utf-8")).hexdigest()


class FrozenClock:
    """Returns start, start+step, start+2*step, ... (step=0 -> truly frozen)."""

    def __init__(self, start, step=0.0):
        self.start = float(start)
        self.step = float(step)
        self.n = 0

    def __call__(self):
        t = self.start + self.n * self.step
        self.n += 1
        return t


# ---------------------------------------------------------------- cassette
class Cassette:
    def __init__(self, path, mode="replay", strict=True, ordered=True,
                 clock_start=None, clock_step=0.0, seed=None, ignore=("self", "cls")):
        if mode == "auto":
            mode = "replay" if os.path.exists(path) else "record"
        if mode not in ("record", "replay"):
            raise CassetteError("mode must be record, replay or auto")
        self.path = path
        self.mode = mode
        self.strict = strict
        self.ordered = ordered
        self.ignore = set(ignore)
        self.passthrough = 0
        self._fh = None
        if mode == "record":
            header = {"type": "header", "version": VERSION,
                      "clock": {"start": float(time.time() if clock_start is None else clock_start),
                                "step": float(clock_step)},
                      "seed": str(secrets.token_hex(8) if seed is None else seed)}
            self._prev = ""
            self._seq = 0
            d = os.path.dirname(os.path.abspath(path))
            os.makedirs(d, exist_ok=True)
            self._fh = open(path, "w", encoding="utf-8", newline="\n")
            self._write(header)
            self.header = header
            self._entries = []
        else:
            self.header, self._entries = load(path)
        self._used = [False] * len(self._entries)
        self.clock = FrozenClock(self.header["clock"]["start"], self.header["clock"]["step"])
        self.rng = random.Random("replay/%s" % self.header["seed"])

    # -- io
    def _write(self, body):
        body = dict(body)
        body.pop("h", None)
        h = _chain(self._prev, body)
        body["h"] = h
        self._fh.write(_dumps(body) + "\n")
        self._fh.flush()
        self._prev = h

    def close(self):
        if self._fh:
            self._fh.close()
            self._fh = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False

    # -- args
    def _canon_args(self, fn, args, kwargs):
        try:
            sig = inspect.signature(fn)
        except (TypeError, ValueError):
            sig = None
        if sig is not None:
            bound = sig.bind(*args, **kwargs)  # TypeError here = the real call would fail too
            named = {k: v for k, v in bound.arguments.items() if k not in self.ignore}
        else:
            named = dict(kwargs)
            if args:
                named["*args"] = list(args)
        found = []
        return redact(_canon(named), None, found), found

    # -- the wrapper
    def wrap(self, fn=None, name=None):
        if fn is None:
            return lambda f: self.wrap(f, name)
        fname = name or "%s.%s" % (getattr(fn, "__module__", "?"), getattr(fn, "__qualname__", repr(fn)))

        def wrapper(*args, **kwargs):
            cargs, secret_vals = self._canon_args(fn, args, kwargs)
            if self.mode == "record":
                return self._record(fn, fname, cargs, args, kwargs, secret_vals)
            return self._replay(fn, fname, cargs, args, kwargs)

        wrapper.__name__ = getattr(fn, "__name__", "wrapped")
        wrapper.__doc__ = getattr(fn, "__doc__", None)
        wrapper.__wrapped__ = fn
        return wrapper

    def _record(self, fn, fname, cargs, args, kwargs, secret_vals=()):
        entry = {"type": "call", "seq": self._seq, "fn": fname, "args": cargs}
        try:
            result = fn(*args, **kwargs)
        except Exception as e:
            entry["error"] = {"type": type(e).__name__, "msg": scrub(str(e), secret_vals)}
            self._write(entry)
            self._seq += 1
            raise
        _check_result(result)
        entry["result"] = scrub(result, secret_vals)  # live caller still gets the unscrubbed result
        self._write(entry)
        self._seq += 1
        return result

    def _replay(self, fn, fname, cargs, args, kwargs):
        want = {"fn": fname, "args": cargs}
        idx = None
        problem = None
        if self.ordered:
            nxt = next((i for i, u in enumerate(self._used) if not u), None)
            if nxt is None:
                problem = (UnrecordedCall, "call #%d past end of cassette (%d recordings, all used)" % (
                    sum(self._used), len(self._entries)), None)
            else:
                e = self._entries[nxt]
                if e["fn"] == fname and e["args"] == cargs:
                    idx = nxt
                else:
                    problem = (CassetteDrift, "call does not match next recording seq %d" % e["seq"],
                               {"fn": e["fn"], "args": e["args"]})
        else:
            for i, e in enumerate(self._entries):
                if not self._used[i] and e["fn"] == fname and e["args"] == cargs:
                    idx = i
                    break
            if idx is None:
                cands = [e for i, e in enumerate(self._entries) if not self._used[i] and e["fn"] == fname]
                near = None
                if cands:
                    near = min(cands, key=lambda e: len(diff(e["args"], cargs)))
                    near = {"fn": near["fn"], "args": near["args"]}
                problem = (UnrecordedCall, "no unused recording of %s with these args (%d unused of this fn)" % (
                    fname, len(cands)), near)
        if idx is None:
            if not self.strict:
                self.passthrough += 1
                return fn(*args, **kwargs)
            exc, msg, near = problem
            lines = ["cassette %s: %s" % (os.path.basename(self.path), msg)]
            if near is not None:
                lines.append(" diff (recording vs call):")
                lines.extend(diff(near, want) or ["  <no field differences>"])
            else:
                lines.append(" call: %s" % _dumps(want))
            raise exc("\n".join(lines))
        self._used[idx] = True
        e = self._entries[idx]
        if "error" in e:
            raise ReplayedError(e["error"]["type"], e["error"]["msg"])
        return json.loads(_dumps(e["result"]))  # fresh copy each time

    def assert_exhausted(self):
        left = [self._entries[i]["seq"] for i, u in enumerate(self._used) if not u]
        if self.mode == "replay" and left:
            raise CassetteDrift("%d recordings never replayed: seq %s" % (len(left), left[:10]))


def load(path):
    """Read and verify a cassette -> (header, call entries). Raises TamperedCassette."""
    prev = ""
    header = None
    entries = []
    with open(path, encoding="utf-8") as fh:
        lines = fh.read().split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    for k, line in enumerate(lines, 1):
        try:
            body = json.loads(line)
        except ValueError as e:
            raise TamperedCassette("%s line %d malformed JSON: %s" % (path, k, e))
        if not isinstance(body, dict) or "h" not in body:
            raise TamperedCassette("%s line %d: not a cassette record" % (path, k))
        h = body.pop("h")
        if _chain(prev, body) != h:
            raise TamperedCassette("%s line %d: hash chain broken (edited, deleted or reordered line)" % (path, k))
        prev = h
        if k == 1:
            if body.get("type") != "header" or body.get("version") != VERSION:
                raise TamperedCassette("%s: first line is not a v%d header" % (path, VERSION))
            header = body
        else:
            if body.get("type") != "call" or body.get("seq") != k - 2 or ("result" in body) == ("error" in body):
                raise TamperedCassette("%s line %d: bad call record" % (path, k))
            entries.append(body)
    if header is None:
        raise TamperedCassette("%s: empty cassette" % path)
    return header, entries


# ---------------------------------------------------------------- selftest
def _selftest():
    results = []

    def check(name, ok, detail):
        results.append(bool(ok))
        print("%s %s  %s" % ("PASS" if ok else "FAIL", name, detail))

    tmp = tempfile.mkdtemp(prefix="replay_selftest_")
    try:
        class Net:
            calls = 0

        def fetch(url, params=None, api_key=None, headers=None):
            Net.calls += 1
            return {"url": url, "len": len(url), "params": params or {}, "served": Net.calls}

        def cpath(n):
            return os.path.join(tmp, n + ".jsonl")

        urls = ["https://example.invalid/a", "https://example.invalid/b", "https://example.invalid/c",
                "https://example.invalid/d", "https://example.invalid/e"]

        # 1 record then replay: identical results, zero real calls
        with Cassette(cpath("basic"), mode="record") as cas:
            f = cas.wrap(fetch, name="net.fetch")
            rec = [f(u, params={"page": i}) for i, u in enumerate(urls)]
        Net.calls = 0
        with Cassette(cpath("basic"), mode="replay") as cas:
            f = cas.wrap(fetch, name="net.fetch")
            rep = [f(u, params={"page": i}) for i, u in enumerate(urls)]
            cas.assert_exhausted()
        check("record_then_replay", rep == rec and Net.calls == 0,
              "%d calls replayed identical, real calls during replay = %d" % (len(rep), Net.calls))

        # 2 strict raises on unrecorded; lenient falls through
        cas = Cassette(cpath("basic"), mode="replay", ordered=False)
        f = cas.wrap(fetch, name="net.fetch")
        try:
            f("https://example.invalid/zzz", params={"page": 9})
            strict_ok, msg = False, "no raise"
        except UnrecordedCall as e:
            strict_ok, msg = True, str(e).splitlines()[0]
        lcas = Cassette(cpath("basic"), mode="replay", strict=False)
        lf = lcas.wrap(fetch, name="net.fetch")
        Net.calls = 0
        out = lf("https://example.invalid/zzz")
        check("strict_raises_lenient_falls_through", strict_ok and Net.calls == 1 and lcas.passthrough == 1 and out["served"] == 1,
              "strict: %s | lenient: 1 real call, passthrough=%d" % (msg[:70], lcas.passthrough))

        # 3 ordered vs unordered
        order = [2, 0, 4, 1, 3]
        cas = Cassette(cpath("basic"), mode="replay", ordered=True)
        f = cas.wrap(fetch, name="net.fetch")
        try:
            f(urls[2], params={"page": 2})
            ord_raised, drift_msg = False, ""
        except CassetteDrift as e:
            ord_raised, drift_msg = True, str(e)
        Net.calls = 0
        cas = Cassette(cpath("basic"), mode="replay", ordered=False)
        f = cas.wrap(fetch, name="net.fetch")
        unord = [f(urls[i], params={"page": i}) for i in order]
        cas.assert_exhausted()
        check("ordered_vs_unordered", ord_raised and unord == [rec[i] for i in order] and Net.calls == 0,
              "ordered raised on out-of-order call; unordered replayed order %s with 0 real calls" % order)

        # 4 drift diff is clear (names field, both values)
        clear = ("args.url" in drift_msg and "/a" in drift_msg and "/c" in drift_msg and "args.params.page" in drift_msg)
        check("drift_diff_clear", clear, "diff: " + " | ".join(l.strip() for l in drift_msg.splitlines()[2:4]))

        # 5 planted non-JSON results rejected at record time, nothing written
        bad_results = [object(), (1, 2), float("nan"), {1: "int key"}, {"s": {1, 2}}]
        rejected = 0
        with Cassette(cpath("bad"), mode="record") as cas:
            g = cas.wrap(lambda i: bad_results[i], name="bad")
            for i in range(len(bad_results)):
                try:
                    g(i)
                except RecordError:
                    rejected += 1
            ok_good = cas.wrap(lambda: {"fine": [1, 2.5, None]}, name="good")()
        with open(cpath("bad"), encoding="utf-8") as fh:
            n_lines = len(fh.read().splitlines())
        check("bad_result_rejected", rejected == len(bad_results) and n_lines == 2 and ok_good,
              "%d/%d planted bad results rejected (object,tuple,NaN,int-key,set); cassette has header+1 good line" % (rejected, len(bad_results)))

        # 6 tampered / malformed / deleted lines rejected
        with open(cpath("basic"), encoding="utf-8") as fh:
            good_lines = fh.read().splitlines()
        variants = {}
        t = list(good_lines)
        t[2] = t[2].replace('"len":25', '"len":26')
        variants["edited_value"] = t
        variants["truncated_line"] = good_lines[:3] + [good_lines[3][:-9]] + good_lines[4:]
        variants["deleted_line"] = good_lines[:2] + good_lines[3:]
        variants["swapped_lines"] = good_lines[:1] + [good_lines[2], good_lines[1]] + good_lines[3:]
        caught = []
        for name, lines in variants.items():
            p = cpath("t_" + name)
            with open(p, "w", encoding="utf-8", newline="\n") as fh:
                fh.write("\n".join(lines) + "\n")
            try:
                Cassette(p, mode="replay")
            except TamperedCassette:
                caught.append(name)
        edited_differs = variants["edited_value"][2] != good_lines[2]
        check("tampered_cassette_rejected", len(caught) == len(variants) and edited_differs,
              "%d/%d rejected: %s" % (len(caught), len(variants), ",".join(caught)))

        # 7 frozen clock + wrapped real clock replay recorded times
        class Clk:
            calls = 0

        def real_now():
            Clk.calls += 1
            return time.time()

        with Cassette(cpath("clock"), mode="record", clock_step=0.5) as cas:
            fz = [cas.clock() for _ in range(4)]
            now = cas.wrap(real_now, name="clock.now")
            rec_t = [now() for _ in range(3)]
        Clk.calls = 0
        with Cassette(cpath("clock"), mode="replay") as cas:
            fz2 = [cas.clock() for _ in range(4)]
            now = cas.wrap(real_now, name="clock.now")
            rep_t = [now() for _ in range(3)]
        check("frozen_clock_replays", fz == fz2 and rep_t == rec_t and Clk.calls == 0 and fz[1] - fz[0] == 0.5,
              "header clock %s.. step 0.5 identical; 3 wrapped clock reads identical, 0 real clock calls" % ("%.1f" % fz[0]))

        # 8 seeded rng from header
        with Cassette(cpath("rng"), mode="record") as cas:
            r1 = [cas.rng.random() for _ in range(5)]
            seed1 = cas.header["seed"]
        with Cassette(cpath("rng"), mode="replay") as cas:
            r2 = [cas.rng.random() for _ in range(5)]
        check("seeded_rng_replays", r1 == r2, "seed %s -> 5 draws identical (first %.6f)" % (seed1, r1[0]))

        # 9 secrets redacted (generated at runtime), replay matches with a different secret
        key = secrets.token_hex(16)
        tok = secrets.token_urlsafe(18)
        pw = secrets.token_hex(12)
        with Cassette(cpath("secret"), mode="record") as cas:
            f = cas.wrap(fetch, name="net.fetch")
            f(urls[0], {"q": "x", "access_token": tok}, key, headers={"Authorization": "Bearer " + pw, "Accept": "json"})
        with open(cpath("secret"), encoding="utf-8") as fh:
            raw = fh.read()
        Net.calls = 0
        with Cassette(cpath("secret"), mode="replay") as cas:
            f = cas.wrap(fetch, name="net.fetch")
            echoed = f(urls[0], {"q": "x", "access_token": secrets.token_urlsafe(18)}, api_key=secrets.token_hex(16),
                       headers={"Authorization": "Bearer other", "Accept": "json"})
        leaked = [n for n, s in (("api_key", key), ("token", tok), ("password", pw)) if s in raw]
        # fetch echoes params back, so the token also appears in the RESULT and must be scrubbed there too
        check("secrets_redacted", not leaked and Net.calls == 0 and '"Accept":"json"' in raw
              and echoed["params"]["access_token"] == REDACTED,
              "leaked=%s; %d redactions (3 args + 1 echoed in result), non-secret header kept, replay matched new secrets" % (
                  leaked or "none", raw.count(REDACTED)))

        # 10 exception recorded and replayed
        def flaky(url):
            Net.calls += 1
            raise ConnectionError("simulated reset for " + url)

        with Cassette(cpath("err"), mode="record") as cas:
            fl = cas.wrap(flaky, name="net.flaky")
            try:
                fl("u1")
            except ConnectionError:
                pass
        Net.calls = 0
        with Cassette(cpath("err"), mode="replay") as cas:
            fl = cas.wrap(flaky, name="net.flaky")
            try:
                fl("u1")
                got = None
            except ReplayedError as e:
                got = e
        check("exception_replayed", got is not None and got.etype == "ConnectionError" and Net.calls == 0,
              "replayed %s with 0 real calls" % (got,))

        # 11 unused recordings detected
        with Cassette(cpath("basic"), mode="replay") as cas:
            f = cas.wrap(fetch, name="net.fetch")
            f(urls[0], params={"page": 0})
            try:
                cas.assert_exhausted()
                ex_ok = False
            except CassetteDrift as e:
                ex_ok = "4 recordings never replayed" in str(e)
        check("unused_recordings_detected", ex_ok, "assert_exhausted flagged 4 of 5 unused")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    n_ok = sum(results)
    print("selftest %d/%d" % (n_ok, len(results)))
    return n_ok == len(results)


def main(argv):
    if not argv or "--selftest" in argv:
        return 0 if _selftest() else 1
    if argv[0] == "--show" and len(argv) == 2:
        try:
            header, entries = load(argv[1])
        except (CassetteError, OSError) as e:
            print("error: %s" % e)
            return 2
        print("cassette OK (hash chain verified): v%d seed=%s clock=%s" % (header["version"], header["seed"], header["clock"]))
        counts = {}
        for e in entries:
            counts[e["fn"]] = counts.get(e["fn"], 0) + 1
        for fn, n in sorted(counts.items()):
            print("  %5d  %s" % (n, fn))
        print("  %5d  errors recorded" % sum("error" in e for e in entries))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
