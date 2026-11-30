"""diffpatch.py - unified diff, a hand-written patch applier, and an overlap check (pure stdlib).

    diff(a, b, n=3)          -> unified diff text ("" when a == b). Lines split on
                                "\\n" only (a "\\r" stays inside its line); a last line
                                without newline gets "\\ No newline at end of file".
    parse(patch)             -> list[Hunk]; PatchError on any malformed header/body
    apply(text, patch, max_offset=0)
                             -> patched text. Each hunk's old lines (context + '-')
                                must match exactly at the stated line, or - when
                                max_offset > 0 - at the nearest shift within
                                +-max_offset lines (searched nearest-first, never
                                before the previous hunk). Otherwise PatchError
                                naming the hunk, line and the first differing line.
    conflicts(p1, p2)        -> [(i, j, range1, range2)] pairs of hunks from two patches
                                against the SAME base whose changed base ranges
                                overlap or touch (adjacent edits count, like git).

    python diffpatch.py --selftest
    python diffpatch.py diff OLD NEW
    python diffpatch.py apply FILE PATCH [--max-offset N] [-o OUT]
    python diffpatch.py conflicts PATCH1 PATCH2
"""
import difflib
import re
import sys

NO_NL = "\\ No newline at end of file"
_HDR = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(?: .*)?$")


class PatchError(Exception):
    pass


def split_lines(text):
    """Split on '\\n' only, keeping the terminator; last piece may lack it."""
    if not isinstance(text, str):
        raise TypeError("text must be str, got %s" % type(text).__name__)
    if text == "":
        return []
    parts = text.split("\n")
    out = [p + "\n" for p in parts[:-1]]
    if parts[-1] != "":
        out.append(parts[-1])
    return out


def _range(start, count):
    if count == 0:
        return "%d,0" % start
    return "%d,%d" % (start + 1, count)


def _emit(prefix, line, out):
    if line.endswith("\n"):
        out.append(prefix + line)
    else:
        out.append(prefix + line + "\n")
        out.append(NO_NL + "\n")


def diff(a, b, n=3, fromfile="a", tofile="b"):
    al, bl = split_lines(a), split_lines(b)
    if al == bl:
        return ""
    out = ["--- %s\n" % fromfile, "+++ %s\n" % tofile]
    sm = difflib.SequenceMatcher(None, al, bl, autojunk=False)
    for group in sm.get_grouped_opcodes(n):
        i1, i2, j1, j2 = group[0][1], group[-1][2], group[0][3], group[-1][4]
        out.append("@@ -%s +%s @@\n" % (_range(i1, i2 - i1), _range(j1, j2 - j1)))
        for tag, x1, x2, y1, y2 in group:
            if tag == "equal":
                for ln in al[x1:x2]:
                    _emit(" ", ln, out)
                continue
            for ln in al[x1:x2]:
                _emit("-", ln, out)
            for ln in bl[y1:y2]:
                _emit("+", ln, out)
    return "".join(out)


class Hunk:
    __slots__ = ("old_start", "old_count", "new_start", "new_count", "body", "header_line")

    def __init__(self, os_, oc, ns, nc, line_no):
        self.old_start, self.old_count, self.new_start, self.new_count = os_, oc, ns, nc
        self.body = []           # list of (op, line) with op in ' -+'
        self.header_line = line_no

    def old_lines(self):
        return [l for op, l in self.body if op != "+"]

    def new_lines(self):
        return [l for op, l in self.body if op != "-"]

    def base_index(self):
        """0-based index in the old text where this hunk's old lines start."""
        return self.old_start - 1 if self.old_count > 0 else self.old_start


def parse(patch):
    if not isinstance(patch, str):
        raise TypeError("patch must be str")
    lines = split_lines(patch)
    hunks, i = [], 0
    while i < len(lines):
        raw = lines[i].rstrip("\n")
        if raw.startswith("@@"):
            m = _HDR.match(raw)
            if not m:
                hint = " (patch has CRLF line endings - was it saved through a Windows text-mode stream?)" \
                    if raw.endswith("\r") else ""
                raise PatchError("line %d: malformed hunk header %r%s" % (i + 1, raw, hint))
            os_, ns = int(m.group(1)), int(m.group(3))
            oc = 1 if m.group(2) is None else int(m.group(2))
            nc = 1 if m.group(4) is None else int(m.group(4))
            if (oc > 0 and os_ == 0) or (nc > 0 and ns == 0):
                raise PatchError("line %d: hunk header %r has start 0 with nonzero count" % (i + 1, raw))
            h = Hunk(os_, oc, ns, nc, i + 1)
            i += 1
            got_o = got_n = 0
            while got_o < oc or got_n < nc:
                if i >= len(lines):
                    raise PatchError("hunk at line %d: patch ends after %d/%d old, %d/%d new lines"
                                     % (h.header_line, got_o, oc, got_n, nc))
                ln = lines[i]
                op = ln[:1]
                if ln in ("\n", ""):          # context line whose leading space was stripped
                    op, ln = " ", " " + ln
                if op not in " -+":
                    if ln.startswith("\\") and h.body:
                        _strip_nl(h, i)
                        i += 1
                        continue
                    raise PatchError("hunk at line %d: bad body line %d %r (counts %d/%d old, %d/%d new)"
                                     % (h.header_line, i + 1, ln[:40], got_o, oc, got_n, nc))
                h.body.append((op, ln[1:]))
                got_o += op != "+"
                got_n += op != "-"
                if got_o > oc or got_n > nc:
                    raise PatchError("hunk at line %d: more lines than header %r says" % (h.header_line, raw))
                i += 1
            if i < len(lines) and lines[i].startswith("\\"):
                _strip_nl(h, i)
                i += 1
            if hunks and h.old_start < hunks[-1].old_start + hunks[-1].old_count:
                raise PatchError("hunk at line %d overlaps or precedes the previous hunk" % h.header_line)
            hunks.append(h)
        elif not hunks and (raw.startswith("--- ") or raw.startswith("+++ ") or not raw.startswith((" ", "-", "+"))):
            i += 1                                # preamble (file headers, 'diff --git', text)
        elif raw.startswith(("--- ", "+++ ", "diff ", "index ")):
            raise PatchError("line %d: multi-file patches are not supported" % (i + 1))
        else:
            raise PatchError("line %d: stray line outside any hunk %r" % (i + 1, raw[:40]))
    return hunks


def _strip_nl(h, i):
    op, l = h.body[-1]
    if not l.endswith("\n"):
        raise PatchError("line %d: duplicate 'No newline' marker" % (i + 1))
    h.body[-1] = (op, l[:-1])


def apply(text, patch, max_offset=0):
    src = split_lines(text)
    hunks = parse(patch) if isinstance(patch, str) else patch
    out, cursor, drift = [], 0, 0
    for k, h in enumerate(hunks, 1):
        old, new = h.old_lines(), h.new_lines()
        want = h.base_index() + drift
        found = None
        for d in [0] + [s * m for m in range(1, max_offset + 1) for s in (-1, 1)]:
            p = want + d
            if p < cursor or p + len(old) > len(src):
                continue
            if src[p:p + len(old)] == old:
                found = p
                break
        if found is None:
            p = min(max(want, cursor), len(src))
            seg = src[p:p + len(old)]
            bad = next((j for j in range(len(old)) if j >= len(seg) or seg[j] != old[j]), len(old))
            have = repr(seg[bad]) if bad < len(seg) else "<end of file>"
            raise PatchError("hunk %d (@@ -%d,%d) does not apply at line %d%s: patch expects %r, file has %s"
                             % (k, h.old_start, h.old_count, want + 1,
                                " or within +-%d lines" % max_offset if max_offset else "",
                                old[bad] if bad < len(old) else "", have))
        drift = found - h.base_index()
        out.extend(src[cursor:found])
        out.extend(new)
        cursor = found + len(old)
    out.extend(src[cursor:])
    return "".join(out)


def change_ranges(hunks):
    """Base-text intervals [start, end) actually changed (context excluded); a pure
    insertion is the empty interval [p, p)."""
    rng = []
    for h in hunks:
        pos, start, dels, in_block = h.base_index(), None, 0, False
        for op, _ in h.body + [(" ", None)]:
            if op == " ":
                if in_block:
                    rng.append((start, start + dels))
                    in_block = False
                pos += 1
            else:
                if not in_block:
                    start, dels, in_block = pos, 0, True
                if op == "-":
                    dels += 1
                    pos += 1
    return rng


def conflicts(p1, p2):
    r1 = change_ranges(parse(p1) if isinstance(p1, str) else p1)
    r2 = change_ranges(parse(p2) if isinstance(p2, str) else p2)
    return [(i, j, a, b) for i, a in enumerate(r1) for j, b in enumerate(r2)
            if a[0] <= b[1] and b[0] <= a[1]]       # closed test: touching counts


# ---------------------------------------------------------------- selftest
def _selftest():
    import random
    rng = random.Random(2026)
    ok_all = True

    def check(name, cond, info=""):
        nonlocal ok_all
        print("%s %s %s" % ("PASS" if cond else "FAIL", name, info))
        ok_all = ok_all and bool(cond)

    vocab = ["alpha", "beta", "gamma", "", "  x = 1", "}", "delta\r", "-dash", "+plus", "\\slash", "@@ odd"]

    def rand_text(nmax):
        ls = [rng.choice(vocab) for _ in range(rng.randint(0, nmax))]
        t = "\n".join(ls)
        if ls and rng.random() < 0.7:
            t += "\n"
        return t

    def mutate(t):
        ls = t.split("\n")
        for _ in range(rng.randint(1, 6)):
            op = rng.choice("idr")
            p = rng.randint(0, len(ls))
            if op == "i":
                ls.insert(p, rng.choice(vocab))
            elif op == "d" and ls:
                ls.pop(min(p, len(ls) - 1))
            elif ls:
                ls[min(p, len(ls) - 1)] = rng.choice(vocab) + "!"
        out = "\n".join(ls)
        if rng.random() < 0.2:                        # toggle trailing newline
            out = out[:-1] if out.endswith("\n") else out + "\n"
        return out

    # 1 random roundtrips
    fails, hunks_total, changed = 0, 0, 0
    for _ in range(300):
        a = rand_text(60)
        b = mutate(a)
        p = diff(a, b)
        changed += a != b
        hunks_total += len(parse(p))
        try:
            if apply(a, p) != b:
                fails += 1
        except PatchError:
            fails += 1
    check("roundtrip_300_mutations", fails == 0,
          "(%d/300 exact, %d changed pairs, %d hunks)" % (300 - fails, changed, hunks_total))

    # 2 shifted file: lines added at top need offset; strict mode refuses
    base = "".join("line %d\n" % i for i in range(100))
    newb = base.replace("line 40\n", "LINE 40\n").replace("line 80\n", "")
    p = diff(base, newb)
    shifted = "".join("header %d\n" % i for i in range(12)) + base
    want = "".join("header %d\n" % i for i in range(12)) + newb
    strict_refused = False
    try:
        apply(shifted, p)
    except PatchError:
        strict_refused = True
    check("offset_apply", strict_refused and apply(shifted, p, max_offset=20) == want,
          "(12 lines prepended: strict refused, max_offset=20 applied %d hunks exactly)" % len(parse(p)))

    # 3 context mismatch rejected even with offset search
    mangled = base.replace("line 38\n", "line 38 edited\n")
    err = ""
    try:
        apply(mangled, p, max_offset=50)
    except PatchError as e:
        err = str(e)
    check("context_mismatch_rejected", "hunk 1" in err and "line 38" in err, "(%s)" % err[:90])

    # 4 empty diff is a no-op
    t = rand_text(30) + "tail-no-newline"
    check("empty_diff_noop", diff(t, t) == "" and apply(t, "") == t and parse("") == [],
          "(diff of identical texts = '' and apply('') returns input)")

    # 5 no-trailing-newline cases
    cases = [("a\nb", "a\nb\n"), ("a\nb\n", "a\nb"), ("a\nb", "a\nc"), ("", "x"), ("x", ""),
             ("only", "only\nmore"), ("a\r\nb\r\n", "a\r\nB\r\n")]
    ok5 = all(apply(x, diff(x, y)) == y for x, y in cases)
    check("no_trailing_newline", ok5 and NO_NL in diff("a\nb", "a\nb\n"),
          "(%d edge cases incl. newline added/removed, empty<->text, CRLF)" % len(cases))

    # 6 overlap detection on constructed cases (base of 30 lines)
    B = "".join("b%d\n" % i for i in range(30))
    L = B.split("\n")[:-1]

    def edit(**kw):
        ls = list(L)
        for idx in sorted(kw.get("change", []), reverse=True):
            ls[idx] = ls[idx] + "*"
        for idx in sorted(kw.get("delete", []), reverse=True):
            del ls[idx]
        for idx in sorted(kw.get("insert", []), reverse=True):
            ls.insert(idx, "new")
        return diff(B, "".join(x + "\n" for x in ls))

    table = [
        ("same line", edit(change=[5]), edit(change=[5]), True),
        ("adjacent lines", edit(change=[5]), edit(change=[6]), True),
        ("one line apart", edit(change=[5]), edit(change=[7]), False),
        ("far apart", edit(change=[2]), edit(change=[25]), False),
        ("insert inside delete", edit(delete=[10, 11, 12]), edit(insert=[11]), True),
        ("insert same spot", edit(insert=[15]), edit(insert=[15]), True),
        ("insert vs far change", edit(insert=[3]), edit(change=[20]), False),
    ]
    right = sum((len(conflicts(x, y)) > 0) == exp and (len(conflicts(y, x)) > 0) == exp
                for _, x, y, exp in table)
    p1, p2 = edit(change=[2]), edit(change=[25])
    both = apply(apply(B, p1), p2, max_offset=5) == apply(apply(B, p2), p1, max_offset=5)
    check("overlap_detection", right == len(table) and both,
          "(%d/%d constructed cases correct both orders; disjoint patches commute)" % (right, len(table)))

    # 7 planted bad input: malformed hunks rejected
    good = diff("a\nb\nc\n", "a\nB\nc\n")
    bads = [
        good.replace("@@ -1,3 +1,3 @@", "@@ -1,3 +1,x @@"),      # non-numeric count
        good.replace("@@ -1,3 +1,3 @@", "@@ -1,5 +1,5 @@"),      # counts exceed body
        good.replace("@@ -1,3 +1,3 @@", "@@ 1,3 1,3 @@"),        # missing -/+
        good.replace(" c\n", "?c\n"),                             # bad body prefix
        good.replace("@@ -1,3 +1,3 @@", "@@ -0,3 +1,3 @@"),      # start 0 with count
    ]
    caught = 0
    for bp in bads:
        try:
            apply("a\nb\nc\n", bp)
        except PatchError:
            caught += 1
    type_err = False
    try:
        diff(b"bytes", "str")
    except TypeError:
        type_err = True
    check("malformed_rejected", caught == len(bads) and type_err,
          "(%d/%d malformed patches raised PatchError; bytes input raised TypeError)" % (caught, len(bads)))
    return ok_all


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1

    def rd(p):
        with open(p, encoding="utf-8", newline="") as f:
            return f.read()
    def out(s):                                   # bytes, so Windows does not turn \n into \r\n
        sys.stdout.flush()
        sys.stdout.buffer.write(s.encode("utf-8"))
        sys.stdout.buffer.flush()
    cmd, rest = argv[0], argv[1:]
    if cmd == "diff" and len(rest) == 2:
        out(diff(rd(rest[0]), rd(rest[1]), fromfile=rest[0], tofile=rest[1]))
        return 0
    if cmd == "apply" and len(rest) >= 2:
        mo = int(rest[rest.index("--max-offset") + 1]) if "--max-offset" in rest else 0
        try:
            res = apply(rd(rest[0]), rd(rest[1]), max_offset=mo)
        except PatchError as e:
            print("REJECTED:", e, file=sys.stderr)
            return 1
        if "-o" in rest:
            with open(rest[rest.index("-o") + 1], "w", encoding="utf-8", newline="") as f:
                f.write(res)
        else:
            out(res)
        return 0
    if cmd == "conflicts" and len(rest) == 2:
        c = conflicts(rd(rest[0]), rd(rest[1]))
        for i, j, a, b in c:
            print("conflict: patch1 change %d base[%d,%d) vs patch2 change %d base[%d,%d)" % (i, a[0], a[1], j, b[0], b[1]))
        print("%d conflicts" % len(c))
        return 1 if c else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
