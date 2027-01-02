#!/usr/bin/env python3
"""native.py: the laws each file has always obeyed, read from every commit, and what happened when one broke.

No shell, no probes, no configuration. For every text file at HEAD it reads every version git remembers (first-parent,
one `git log`, blobs through one `git cat-file`), and after each version asks plain questions with one right answer:

  any file     did it lose half its lines at once? are there merge-conflict markers? is it still UTF-8?
  .jsonl       did a line vanish? were earlier bytes changed? does every line parse? did the keys change?
               is this key still unique? did this key ever go backwards?  duplicate rows?
  .csv .tsv    same, by column, plus: is every row as wide as the header? did the header change?
  .json .toml  does it parse? did the top-level keys change?
  .py          does it parse?
  .md          did a heading disappear?

A question answered yes at every version so far is a LAW of that file, and `held` is how many versions it survived.
A law that then fails is a BREAK, pinned to its commit because every commit was read. Then the part nobody has to
judge: if a later commit puts things back (the lost lines return, the file parses again, the key is unique again), the
break was a mistake and someone spent that long finding it. REPAIRED breaks are the engine's track record, measured in
hours a guard would have saved. OPEN breaks, not repaired at HEAD, are the list to read today.

Used by assay.py (run, laws, check, diff) and hook.py. Standard library. `python -I -B native.py selftest`.
"""
import ast
import collections as C
import csv
import hashlib
import io
import json
import pathlib
import re
import subprocess
import sys
import time

KIND = {".jsonl": "rows", ".ndjson": "rows", ".csv": "table", ".tsv": "table", ".json": "json", ".toml": "toml", ".py": "py", ".md": "md",
        ".txt": "text", ".log": "log", ".yml": "text", ".yaml": "text", ".cfg": "text", ".ini": "text", ".sh": "text", ".bat": "shell", ".ps1": "shell"}
MAXBYTES = 2_000_000        # a version larger than this is not read; the file is then skipped whole
MIN_VERSIONS = 4            # a file needs this many versions before anything about it is called a law
MAXKEYS = 40
UNIQUE_MIN = 20             # a column is asked to be unique only at this many values. At 5, a column of 11 sector counts was 'unique' until two sectors tied
VOCAB_MAX = 12              # a column with at most this many distinct values has a vocabulary
FAMILY_MIN = 5              # siblings needed before their shared laws are expected of a newborn file
TRIVIAL = ("utf8", "no_conflict_markers")
EMPTY_BLOB = "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"      # git's name for a file with nothing in it
SAME = "same_as:"           # the one law about two files: `same_as:OTHER` on a path says the two have been the same bytes at every version
SWELL = 1.9                 # a file that reaches this many times its lines in one step has doubled (a header is not repeated, so 2.0 would miss it)
COLLAPSE = 0.5              # a file that keeps less than this share of its lines in one commit has collapsed: 24 breaks, 5 later undone
NOTICE = {"keeps_its_headings"}      # recorded in the history, but not raised by check, ci or the hook: 28 breaks on 15 repos, none undone
LAW_AT = 3                  # a law is guarded once it has held this many versions. Share of breaks later undone: 19% at 1, 25% at 3, 25% at 10.
#                             So 3 buys fewer alarms (421 to 275), not better ones; a higher bar buys nothing until 20 (43%, on 23 breaks)
# Tried on the same evidence and discarded. Kept by name so nobody rebuilds them without new evidence.
REJECTED = {
    "keeps_its_core": "a line that had stood 10 versions is deleted: 117 breaks, 3 ever undone. Old lines are edited all the time.",
    "the commit message names the file": "as the mark of a decision rather than a slip: 26% of named breaks were later undone, 25% of unnamed ones.",
}
# How each law can be wrong: the commonest honest reason it breaks. Printed beside the breaks, never left for a reader to guess.
CAVEAT = {
    "unique": "two things can rightly share a value (two share classes of one company share its name)",
    "keeps_its_lines": "a file cut on purpose looks the same as a file emptied by accident",
    "never_doubles": "a large import on purpose looks the same as a query that returned every row twice",
    "vocabulary": "a new category is often a real new category",
    "never_empty": "a value not yet known is honestly empty",
    "always_a_number": "a missing number written as text, such as n/a, is common and deliberate",
    "header_stable": "a column renamed on purpose",
    "append_only": "a merge that interleaves two branches' rows changes earlier bytes without losing any",
    "never_loses_a_line": "a row corrected in place is one line lost and one gained",
    "ordered": "a merge can put older rows after newer ones",
    "no_duplicate_rows": "the same event can rightly be recorded twice",
    "keeps_its_keys": "a field retired on purpose",
    "keeps_its_headings": "a document reorganised on purpose",
    "no_byte_order_mark": "some Windows tools need the mark",
    "exists": "a file deleted or renamed on purpose",
    "same_as": "a copy that was meant to go its own way from here",
}
COPY_GROUP = 60             # when more files than this take one content in one commit, each is paired with the first only, not with every other
REGROW_HOURS = 720          # a collapsed file as long again within 30 days is 'regrown'; later than that is just a file growing
CONFLICT = re.compile(rb"^(<<<<<<< |>>>>>>> )", re.M)
DATELIKE = re.compile(r"\d{4}-\d\d-\d\d")
HEADING = re.compile(r"^(#{1,3}) +(.+?)\s*$", re.M)
try:
    import tomllib
except ImportError:          # Python before 3.11: the TOML question is not asked
    tomllib = None


def git(repo, *a):
    r = subprocess.run(["git", "-c", "core.quotepath=off", *a], cwd=repo, capture_output=True)
    return r.returncode, r.stdout.decode("utf8", "replace")


class Facts:
    """Everything the questions need to know about one version of one file."""

    def __init__(self, kind, data):
        self.kind, self.data, self.state, self.note = kind, data, {}, {}
        if kind != "shell":                      # Windows PowerShell 5 needs the mark to read a script as UTF-8
            self.state["no_byte_order_mark"] = not data.startswith(b"\xef\xbb\xbf")
        try:
            text = data.decode("utf-8-sig")
            self.state["utf8"] = True
        except UnicodeDecodeError:
            text = data.decode("utf8", "replace")
            self.state["utf8"] = False
        self.lines = [x.rstrip("\r") for x in text.split("\n")]
        if self.lines and self.lines[-1] == "":
            self.lines.pop()
        self.n = len(self.lines)
        self.state["no_conflict_markers"] = not CONFLICT.search(data)
        self.keys, self.vocab = None, {}
        getattr(self, "_" + kind, lambda t: None)(text)

    def _columns(self, rows, names):
        """unique:K and ordered:K for each named field. rows: one dict per record, values already comparable."""
        for k in names[:MAXKEYS]:
            vals = [r[k] for r in rows if k in r and r[k] is not None and r[k] != ""]
            if len(rows) >= 5 and all(k in r for r in rows):
                self.state[f"never_empty:{k}"] = len(vals) == len(rows)
                if len(vals) != len(rows):
                    self.note[f"never_empty:{k}"] = f"{len(rows) - len(vals)} row(s) have no `{k}`"
            if len(vals) < 5:
                continue
            count = C.Counter(v if isinstance(v, (str, int, float)) else json.dumps(v, sort_keys=True) for v in vals)
            words_ = [v for v in vals if not is_number(v)]
            self.state[f"always_a_number:{k}"] = not words_
            if words_:
                self.note[f"always_a_number:{k}"] = f"{str(words_[0])[:40]!r} is not a number"
            if len(vals) >= UNIQUE_MIN:
                self.vocab[k] = frozenset(count) if len(count) <= 4 * VOCAB_MAX else None
            dups = [v for v, n in count.items() if n > 1]
            if len(vals) >= UNIQUE_MIN:
                self.state[f"unique:{k}"] = not dups
            if dups and len(vals) >= UNIQUE_MIN:
                self.note[f"unique:{k}"] = (f"{str(dups[0])[:60]!r} appears twice" if len(dups) == 1 else f"{len(dups)} values repeat, first {str(dups[0])[:40]!r}")
            kinds = {type(v) for v in vals}
            if kinds <= {int, float} and bool not in kinds:
                self.state[f"never_negative:{k}"] = min(vals) >= 0
                if min(vals) < 0:
                    self.note[f"never_negative:{k}"] = f"{min(vals)} appears"
            if kinds <= {int, float} or (kinds == {str} and all(DATELIKE.match(v) for v in vals)):
                bad = next(((a, b) for a, b in zip(vals, vals[1:]) if b < a), None)
                self.state[f"ordered:{k}"] = bad is None
                if bad:
                    self.note[f"ordered:{k}"] = f"{str(bad[1])[:40]!r} comes after {str(bad[0])[:40]!r}"

    def _rows(self, text):
        rows, bad, keys = [], 0, set()
        for ln in self.lines:
            if not ln.strip():
                continue
            try:
                o = json.loads(ln)
            except ValueError:
                bad += 1
                continue
            if isinstance(o, dict):
                rows.append(o)
                keys |= set(o)
        self.state["every_line_parses"] = bad == 0
        if bad:
            self.note["every_line_parses"] = f"{bad} line(s) are not JSON"
        self.keys = frozenset(keys)
        body = [ln for ln in self.lines if ln.strip()]
        self.state["no_duplicate_rows"] = len(set(body)) == len(body)
        common = [k for k, n in C.Counter(k for r in rows for k in r).most_common() if n >= 0.9 * len(rows)]
        self._columns(rows, sorted(common))

    def _table(self, text):
        delim = "\t" if "\t" in (self.lines[0] if self.lines else "") else ","
        try:
            rows = list(csv.reader(io.StringIO("\n".join(self.lines)), delimiter=delim))
        except csv.Error:
            self.state["every_line_parses"] = False
            return
        rows = [r for r in rows if r]
        if not rows:
            return
        head, body = rows[0], rows[1:]
        ragged = sum(1 for r in body if len(r) != len(head))
        self.state["rows_match_header"] = ragged == 0
        if ragged:
            self.note["rows_match_header"] = f"{ragged} row(s) are not {len(head)} fields wide"
        self.keys = tuple(head)
        self.state["no_duplicate_rows"] = len({tuple(r) for r in body}) == len(body)
        if len(set(head)) == len(head):
            def num(v):
                try:
                    return int(v) if v.strip().lstrip("+-").isdigit() else float(v)
                except ValueError:
                    return None
            recs = []
            for r in body:
                if len(r) == len(head):
                    recs.append(dict(zip(head, r)))
            for k in head[:MAXKEYS]:              # a column that is all numbers is compared as numbers
                vals = [num(r[k]) for r in recs if r[k] != ""]
                if vals and all(v is not None for v in vals):
                    for r in recs:
                        if r[k] != "":
                            r[k] = num(r[k])
            self._columns(recs, list(head))

    def _json(self, text):
        try:
            o = json.loads(text)
            self.state["parses"] = True
            self.keys = frozenset(o) if isinstance(o, dict) else None
        except ValueError as e:
            self.state["parses"] = False
            self.note["parses"] = str(e)[:80]

    def _toml(self, text):
        if tomllib is None:
            return
        try:
            self.keys = frozenset(tomllib.loads(text))
            self.state["parses"] = True
        except (tomllib.TOMLDecodeError, ValueError) as e:
            self.state["parses"] = False
            self.note["parses"] = str(e)[:80]

    def _py(self, text):
        try:
            ast.parse(text)
            self.state["parses"] = True
        except (SyntaxError, ValueError, RecursionError) as e:
            self.state["parses"] = False
            self.note["parses"] = f"line {getattr(e, 'lineno', '?')}: {getattr(e, 'msg', e)}"[:80]

    def _md(self, text):
        self.keys = frozenset(m.group(2) for m in HEADING.finditer(text))


def is_number(v):
    if isinstance(v, bool):
        return False
    if isinstance(v, (int, float)):
        return True
    try:
        float(v)
        return True
    except (TypeError, ValueError):
        return False


def transitions(prev, cur):
    """Questions about one edit: {law: (ok, note, lost)}; lost is what a repair would have to bring back."""
    out = {}
    before = C.Counter(x for x in prev.lines if x.strip())
    gone = before - C.Counter(x for x in cur.lines if x.strip())
    lost = {ln: before[ln] for ln in gone}        # what a repair must bring back: each lost line, as many times as it stood
    if prev.n >= 20:
        ok = cur.n >= COLLAPSE * prev.n
        out["keeps_its_lines"] = (ok, "" if ok else f"cut from {prev.n} lines to {cur.n}", lost)
    if cur.kind in ("rows", "table", "log"):
        if prev.n >= 20:          # asked of records and tables only: documents and code double as they grow (11 breaks, 1 undone, when asked of all)
            swell = cur.n >= SWELL * prev.n
            out["never_doubles"] = (not swell, "" if not swell else f"grew from {prev.n} lines to {cur.n}", prev.n)
        n = sum(gone.values())
        out["never_loses_a_line"] = (n == 0, "" if n == 0 else f"{n} earlier line(s) are gone", lost)
        ok = cur.data.startswith(prev.data)
        out["append_only"] = (ok, "" if ok else ("earlier bytes changed" if n == 0 else f"earlier bytes changed and {n} line(s) are gone"), prev.data)
    if cur.kind in ("rows", "table", "json", "toml") and prev.keys is not None and cur.keys is not None:
        if cur.kind == "table":
            ok = prev.keys == cur.keys
            out["header_stable"] = (ok, "" if ok else f"header was {list(prev.keys)[:6]}, is {list(cur.keys)[:6]}", prev.keys)
        else:
            miss = sorted(prev.keys - cur.keys)
            out["keeps_its_keys"] = (not miss, "" if not miss else f"removed {miss[:5]}", prev.keys)
    for k, old in prev.vocab.items():              # a small set of values that a column has always drawn from
        if old is not None and len(old) <= VOCAB_MAX and k in cur.vocab:
            new = None if cur.vocab[k] is None else cur.vocab[k] - old
            ok = new is not None and not new
            first = "many" if new is None else (sorted(map(str, new))[0][:40] if new else "")
            out[f"vocabulary:{k}"] = (ok, "" if ok else (f"more than {4 * VOCAB_MAX} values now" if new is None else f"{len(new)} value(s) never seen before, first {first!r}"), (k, new or frozenset()))
    if cur.kind == "md" and prev.keys is not None:
        miss = sorted(prev.keys - cur.keys)
        ok = not (len(miss) >= 2 and len(miss) >= 0.3 * len(prev.keys))
        out["keeps_its_headings"] = (ok, "" if ok else f"{len(miss)} of {len(prev.keys)} headings gone, first: {miss[0][:60]!r}", miss)
    return out


def repaired(law, lost, cur):
    """Has a later version undone a break? The lost lines or headings are back, the old bytes lead again, the keys match."""
    if law.startswith("vocabulary:"):
        return cur.vocab.get(lost[0]) is not None and not (cur.vocab[lost[0]] & lost[1])
    if law in ("keeps_its_lines", "never_loses_a_line"):
        have = C.Counter(cur.lines)       # one closing brace of nine is not back because eight others remain
        return bool(lost) and sum(1 for ln, n in lost.items() if have[ln] >= n) >= 0.8 * len(lost)
    if law == "never_doubles":
        return cur.n <= 1.2 * lost           # back near the size it had before it doubled
    if law == "append_only":
        return cur.data.startswith(lost)
    if law == "header_stable":
        return cur.keys == lost
    if law == "keeps_its_keys":
        return cur.keys is not None and lost <= cur.keys
    if law == "keeps_its_headings":
        return bool(lost) and len(set(lost) & (cur.keys or set())) >= 0.8 * len(lost)
    return False


WORDS = {
    "keeps_its_lines": "had never lost half its lines at once",
    "never_doubles": "had never doubled in one step",
    "never_loses_a_line": "had never lost a line",
    "append_only": "had only ever been appended to",
    "keeps_its_keys": "had never dropped a key",
    "no_byte_order_mark": "had never started with a byte-order mark",
    "header_stable": "had kept the same header",
    "keeps_its_headings": "had never lost a heading",
    "every_line_parses": "had parsed on every line",
    "no_duplicate_rows": "had never held a duplicate row",
    "rows_match_header": "had every row as wide as its header",
    "parses": "had always parsed",
    "utf8": "had always been UTF-8",
    "exists": "had existed",
    "no_conflict_markers": "had never held a merge-conflict marker",
}


def stands(law):
    """A standing law in the present: 'has never lost a line'. words() is the same law at the moment it broke."""
    return words(law).replace("had ", "has ", 1)


def words(law):
    if law.startswith("unique:"):
        return f"had kept `{law[7:]}` unique"
    if law.startswith("ordered:"):
        return f"had never let `{law[8:]}` go backwards"
    if law.startswith("never_negative:"):
        return f"had never held a negative `{law[15:]}`"
    if law.startswith("never_empty:"):
        return f"had never left `{law[12:]}` empty"
    if law.startswith("always_a_number:"):
        return f"had only ever held numbers in `{law[16:]}`"
    if law.startswith("vocabulary:"):
        return f"had only ever drawn `{law[11:]}` from the same few values"
    if law.startswith(SAME):
        return f"had been byte for byte the same as `{law[len(SAME):]}`"
    return WORDS.get(law, law)


Commit = C.namedtuple("Commit", "sha parents at subject main changes")      # changes: {path: (blob before, blob after, is it a symlink)}; None: not there


def commits_of(repo, rev="HEAD", merges=False):
    """Every commit Assay reads, oldest first, from one git log, each with what it changed against its first parent.
    First-parent only, unless merges: then the commits a merge brought in stand just before that merge, `main` False."""
    rc, out = git(repo, "log", rev, *(["--topo-order"] if merges else ["--first-parent"]), "--reverse", "--diff-merges=first-parent", "--no-renames", "--raw", "--no-abbrev", "-z",
                  "--format=%x01%H%x02%P%x02%ct%x02%s%x02")
    log = {}
    for block in out.split("\x01"):
        if "\x02" not in block:
            continue
        sha, parents, ct, subj, tail = block.split("\x02", 4)
        toks, changes, i = tail.split("\0"), {}, 0
        while i < len(toks) - 1:
            t = toks[i].strip()
            if t.startswith(":"):
                old_mode, mode, old, new, what = t.split()[:5]
                changes[toks[i + 1]] = (None if old_mode in (":000000", ":160000") else old, None if what.startswith("D") or mode == "160000" else new, mode == "120000")
                i += 2
            else:
                i += 1
        log[sha] = Commit(sha, parents.split(), int(ct), subj, True, changes)
    return unfold(log, next(reversed(log))) if merges and log else list(log.values())


def unfold(log, tip):
    """The main line oldest first, and before each merge the commits it brought in, themselves unfolded the same way."""
    seen, out = set(), []

    def line(sha):                                   # sha and its first parents, newest first, as far as nobody has read
        got = []
        while sha in log and sha not in seen:
            seen.add(sha)
            got.append(sha)
            sha = log[sha].parents[0] if log[sha].parents else None
        return got
    todo = [("open", sha, True) for sha in line(tip)]
    while todo:
        step, sha, main = todo.pop()
        if step == "branch":                         # not before its turn: the branch may start from one of an earlier parent
            todo += [("open", x, False) for x in line(sha)]
        elif step == "read" or len(log[sha].parents) < 2:
            out.append(log[sha]._replace(main=main))
        else:
            todo.append(("read", sha, main))
            todo += [("branch", p, False) for p in reversed(log[sha].parents[1:])]
    return out


def history(commits):
    """path -> [(commit, epoch, subject, blob sha or None)] oldest first, for every file.
    A version from inside a merge is read only where it follows from the version before it (the main line had not touched
    the file since that branch left): two branches' versions set side by side would lose lines nobody ever lost. The merge
    itself is then a version only if it holds something else than the branch's last."""
    hist = C.defaultdict(list)
    for c in commits:
        for path, (old, new, _) in c.changes.items():
            last = hist[path][-1][3] if hist[path] else None
            if (old == last and new != last) if not c.main else (len(c.parents) < 2 or new != last or not hist[path]):
                hist[path].append((c.sha, c.at, c.subject, new))
    return hist


def copies(commits, at_head, least=LAW_AT - 1, trace=None):
    """Files kept as copies of one another: ({path: {"same_as:OTHER": versions}}, breaks). Two files become a candidate
    pair when single commits gave both the same new bytes at least twice; `held` counts the versions of the pair since it
    was last unequal, so a copy that is brought level one commit late never becomes a law. Blob names only: no file is read.
    least and trace are for copies_proof.py: how often a candidate must have met, and a list for (held before, still equal)."""
    met = C.defaultdict(set)
    for c in commits:
        arrived = C.defaultdict(list)
        for path, (old, new, link) in c.changes.items():
            if new and new != EMPTY_BLOB and not link:
                arrived[new].append(path)
        for blob, paths in arrived.items():
            paths.sort()
            for i, a in enumerate(paths if len(paths) <= COPY_GROUP else paths[:1]):
                for b in paths[i + 1:]:
                    met[a, b].add(blob)
    pairs = C.defaultdict(list)                      # path -> the pairs it is in
    for pair, blobs in met.items():
        if len(blobs) >= least:
            pairs[pair[0]].append(pair)
            pairs[pair[1]].append(pair)
    tree, last, held, still, breaks = {}, {}, C.Counter(), {}, []
    for c in commits:
        before = tree.get(c.parents[0], {}) if c.parents else {}
        hit = {p: v[1] for p, v in c.changes.items() if p in pairs}
        after = tree[c.sha] = {**before, **hit} if hit else before
        for pair in sorted({pr for p in hit for pr in pairs[p]}):
            was, now = tuple(map(before.get, pair)), tuple(map(after.get, pair))
            if last.get(pair) == now or (not c.main and pair in last and last[pair] != was):
                continue                             # nothing new, or a branch that does not follow from what was read last
            last[pair] = now
            b = still.get(pair)
            if trace is not None and held[pair] and None not in now:
                trace.append((held[pair], now[0] == now[1]))
            if None in now:                          # one of the two is gone: there is nothing left to compare
                held[pair] = 0
                if b:
                    still.pop(pair)["unasked"] = c.sha[:10]
            elif now[0] == now[1]:
                held[pair] += 1
                if b:
                    still.pop(pair).update(repaired=c.sha[:10], repaired_at=c.at, hours=round(max(0, c.at - b["at"]) / 3600, 1))
            elif b:
                b["_apart"] += 1
                if b["_apart"] >= LAW_AT:            # as many versions apart as make a law: they went their own ways, and that is no longer wrong
                    still.pop(pair)["unasked"] = c.sha[:10]
            elif held[pair]:
                moved = [p for p in pair if p in hit]
                path = moved[0]
                other = pair[1] if path == pair[0] else pair[0]
                # a file that only caught up with a twin that had moved before it belongs to that twin's slip, not to a new one
                ahead = [still[q] for q in pairs[other] if q in still and len(moved) == 1 and before.get(q[0] if q[1] == other else q[1]) == after.get(path)]
                still[pair] = dict(path=path, law=SAME + other, held=held[pair], commit=c.sha[:10], at=c.at, subject=c.subject[:120], _apart=0, _pair=pair, _slip=ahead[0]["_slip"] if ahead else c.sha[:10],
                                   note=f"`{other}` was not changed with it" if len(moved) == 1 else "both were changed, differently",
                                   named=any(pathlib.PurePosixPath(p).stem.lower() in c.subject.lower() for p in pair))
                breaks.append(still[pair])
                held[pair] = 0
    laws = C.defaultdict(dict)
    root = {}
    for (a, b), n in sorted(held.items(), key=lambda x: (-x[1], x[0])):
        if n >= LAW_AT and a in at_head and b in at_head and joined(root, a, b):      # of many copies, just enough pairs to tie them all together
            laws[a][SAME + b] = laws[b][SAME + a] = n
    return dict(laws), one_per_slip(breaks)


def joined(root, a, b):
    """Tie a and b together in root (path -> the path that stands for its group). False when they already were."""
    def top(x):
        while root.get(x, x) != x:
            x = root[x]
        return x
    a, b = top(a), top(b)
    root[b] = a
    return a != b


def one_per_slip(breaks):
    """One commit that edits one of five copies breaks four pairs and is one slip: keep its longest-held pair. The slip is
    undone only when every pair of it is."""
    slips = {}
    for commit in dict.fromkeys(b["_slip"] for b in breaks):
        root, here = {}, [b for b in breaks if b["_slip"] == commit]
        for b in here:
            joined(root, *b["_pair"])
        for b in here:
            top = b["_pair"][0]
            while root.get(top, top) != top:
                top = root[top]
            slips.setdefault((commit, top), []).append(b)
    out = []
    for group in slips.values():
        b = dict(max((b for b in group if b["commit"] == b["_slip"]), key=lambda b: b["held"], default=group[0]))
        for k in ("repaired", "repaired_at", "hours", "unasked", "_apart", "_pair", "_slip"):
            b.pop(k, None)
        if len(group) > 1:
            b["note"] += f" ({len(group)} pairs of copies in all)"
        if all("repaired" in x for x in group):
            end = max(group, key=lambda x: x["repaired_at"])
            b.update({k: end[k] for k in ("repaired", "repaired_at", "hours")})
        elif all("repaired" in x or "unasked" in x for x in group):
            b["unasked"] = next(x["unasked"] for x in group if "unasked" in x)
        out.append(b)
    return out


class Blobs:
    def __init__(self, repo):
        self.p = subprocess.Popen(["git", "cat-file", "--batch"], cwd=repo, stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def get(self, name):
        """Bytes of a blob by sha or `rev:path`; None when missing, not a blob, or over MAXBYTES."""
        self.p.stdin.write((name + "\n").encode("utf8"))
        self.p.stdin.flush()
        head = self.p.stdout.readline().decode("utf8", "replace").split()
        if len(head) < 3 or not head[-1].isdigit():
            return None
        size = int(head[-1])
        data = self.p.stdout.read(size)
        self.p.stdout.read(1)
        return data if head[-2] == "blob" and size <= MAXBYTES else None

    def close(self):
        try:
            self.p.stdin.close()
            self.p.wait(timeout=10)
        except Exception:
            self.p.kill()


class Kept:
    """A ledger of versions for anything that is not in git: a file anywhere, or whatever a command printed.

    <store>/<name>/index.jsonl  one line per version kept (append-only): n, at, sha256, label, and whether it broke a law
    <store>/<name>/blobs/<sha>  the bytes of each distinct version
    The same walk and the same gate as for git history then apply. Nothing here runs a command: the caller pipes."""

    def __init__(self, store, name):
        self.dir = pathlib.Path(store) / re.sub(r"[^\w.-]+", "_", name)
        self.name = name

    def rows(self):
        f = self.dir / "index.jsonl"
        return [json.loads(x) for x in f.read_text(encoding="utf8").splitlines() if x.strip()] if f.exists() else []

    def get(self, sha):
        return (self.dir / "blobs" / sha).read_bytes()

    def versions(self):
        return [(f"v{r['n']}", r["at"], r.get("label", ""), r["sha"]) for r in self.rows() if not r.get("refused")]

    def add(self, data, label="", at=None, refused=False, broke=()):
        (self.dir / "blobs").mkdir(parents=True, exist_ok=True)
        sha = hashlib.sha256(data).hexdigest()
        if not refused:
            (self.dir / "blobs" / sha).write_bytes(data)
        row = dict(n=len(self.rows()) + 1, at=int(at if at is not None else time.time()), sha=sha, label=label, refused=refused, broke=list(broke))
        with (self.dir / "index.jsonl").open("a", encoding="utf8", newline="\n") as f:
            f.write(json.dumps(row) + "\n")
        return row


def keep(store, name, data, label="", gate=False, at=None):
    """Hand Assay the next version of a thing. Returns (status, breaks): status is FIRST, SAME, KEPT, WARNED or REFUSED;
    breaks are [(law, held, note)] judged against the laws of every version kept before. With gate, a version that
    breaks a law is refused: recorded as refused, not kept, and the caller should not ship it."""
    k = Kept(store, name)
    vs = k.versions()
    if not vs:
        k.add(data, label, at)
        return "FIRST", []
    prev = k.get(vs[-1][3])
    if prev == data:
        return "SAME", []
    laws, _ = walk(name, vs, k)
    broke = judge(name, prev, data, laws or {})
    refused = bool(broke) and gate
    k.add(data, label, at, refused=refused, broke=[b[0] for b in broke])
    return ("REFUSED" if refused else "WARNED" if broke else "KEPT"), broke


def kept_report(store, name):
    """The laws a kept thing has, and every break in its kept history: (versions, laws, breaks)."""
    k = Kept(store, name)
    vs = k.versions()
    laws, breaks = walk(name, vs, k) if vs else ({}, [])
    return len(vs), laws or {}, breaks or []


def kind_of(path):
    return KIND.get(pathlib.PurePosixPath(path).suffix.lower())


def walk(path, versions, blobs):
    """One file through all its versions. Returns (laws at the end: {law: held}, breaks: [dict])."""
    kind = kind_of(path)
    pp = pathlib.PurePosixPath(path)
    names = {x.lower() for x in (pp.name, pp.stem, pp.parent.name) if len(x) >= 4}
    streak, held_open, pending, breaks = C.Counter(), {}, [], []
    prev = None
    for sha, ct, subj, blob in versions:
        if blob is None:
            continue
        data = blobs.get(blob)
        if data is None:
            return None, None
        cur = Facts(kind, data)
        for b in pending:                                    # has this version undone an earlier break?
            if "repaired" not in b and repaired(b["law"], b["_lost"], cur):
                b.update(repaired=sha[:10], repaired_at=ct, hours=round((ct - b["at"]) / 3600, 1))
            elif "repaired" not in b and "regrown" not in b and b["law"] == "keeps_its_lines" and cur.n >= 0.8 * b["_was"] and ct - b["at"] <= REGROW_HOURS * 3600:
                b.update(regrown=sha[:10], regrown_hours=round((ct - b["at"]) / 3600, 1))      # as long again, in other words
        results = {k: (v, cur.note.get(k, ""), None) for k, v in cur.state.items()}
        if prev is not None:
            results.update(transitions(prev, cur))
        for law in [x for x in held_open if x not in results]:      # the column or key the law was about is gone
            held_open.pop(law)["unasked"] = sha[:10]
        for law, (ok, note, lost) in results.items():
            if ok:
                if law in held_open:                          # a state law true again: the break is repaired
                    b = held_open.pop(law)
                    b.update(repaired=sha[:10], repaired_at=ct, hours=round((ct - b["at"]) / 3600, 1))
                streak[law] += 1
            else:
                if streak[law] >= 1 and law not in held_open:
                    b = dict(path=path, law=law, held=streak[law], commit=sha[:10], at=ct, subject=subj[:120], note=note, _lost=lost, _was=prev.n if prev else 0,
                             named=any(x in subj.lower() for x in names))        # does the commit message name this file? a decision usually does
                    breaks.append(b)
                    if lost is None:
                        held_open[law] = b
                    else:
                        pending.append(b)
                streak[law] = 0
        for law in list(streak):                              # a column that is gone has no law
            if law not in results and ":" in law:
                del streak[law]
        prev = cur
    # a condition that is wrong now has a count of 0, so it is no law; a removal long ago does not stop the law standing
    # again once it has held anew
    laws = {law: n for law, n in streak.items() if n >= LAW_AT}
    for b in breaks:
        b.pop("_lost", None)
        b.pop("_was", None)
    return laws, breaks


def mine(repo, say=print, only=None, rev="HEAD", merges=False):
    """Every file at rev (default HEAD) with a known kind and MIN_VERSIONS versions, and, unless only some files are asked
    for, the files kept as copies of one another. merges: read the commits inside merges too. A dict ready for json."""
    repo = pathlib.Path(repo).resolve()
    log = commits_of(repo, rev, merges)
    hist, commits = history(log), len(log)
    rc, out = git(repo, "ls-tree", "-r", "-z", "--name-only", rev)
    at_head = {x for x in out.split("\0") if x}
    blobs = Blobs(repo)
    laws, breaks, files, skipped, nver, young = {}, [], 0, 0, {}, 0
    try:
        for path in sorted(hist):
            if path not in at_head or not kind_of(path) or (only and not only(path)):
                continue
            versions = [v for v in hist[path] if v[3] is not None]
            if len(versions) < MIN_VERSIONS:
                young += 1
                continue
            got, br = walk(path, hist[path], blobs)
            if got is None:
                skipped += 1
                continue
            files += 1
            nver[path] = len(versions)
            if got:
                laws[path] = got
            breaks += br
            if files % 250 == 0:
                say(f"  native: {files} files read")
    finally:
        blobs.close()
    if only is None:
        same, slips = copies(log, at_head)
        for path, twins in same.items():
            laws.setdefault(path, {}).update(twins)
        breaks += slips
    if merges:
        inner = {c.sha[:10] for c in log if not c.main}
        for b in breaks:
            b["inside"] = b["commit"] in inner           # it happened on a branch, before the merge
    rc, head = git(repo, "rev-parse", rev)
    rc, last = git(repo, "log", "-1", "--format=%ct", rev)
    return dict(merges=merges, head=head.strip(), head_at=int(last.strip() or 0), commits=commits, files=files, skipped_large=skipped, laws=laws, breaks=breaks, versions=nver, families=families(laws), score=score(breaks, commits),
                blind=dict(files_at_head=len(at_head), no_questions_for_this_kind=sum(1 for p in at_head if not kind_of(p)), fewer_than_min_versions=young, too_large=skipped))


EVENTS = {"never_doubles", "keeps_its_lines", "never_loses_a_line", "append_only", "keeps_its_keys", "header_stable", "keeps_its_headings"}


def has_own(laws):
    """Has this file laws read from its own versions? Being a copy of another says nothing about them."""
    return any(not law.startswith(SAME) for law in laws or ())


def families(laws):
    """What nearly every sibling keeps: {pattern: {"members": n, "laws": {law: siblings that keep it}}}. Siblings share a
    folder and an ending (shared/*.chain.jsonl) or a name (*/errata.md). A file too young to have laws of its own is
    expected to keep its family's: the one place a newborn file can be judged at all."""
    groups = C.defaultdict(list)
    for path in (p for p in laws if has_own(laws[p])):
        pp = pathlib.PurePosixPath(path)
        if "." in pp.name and pp.parent.as_posix() != ".":
            groups[f"{pp.parent.as_posix()}/*.{pp.name.split('.', 1)[1]}"].append(path)
        groups[f"*/{pp.name}"].append(path)
    out = {}
    for pat, members in groups.items():
        if len(members) >= FAMILY_MIN:
            count = C.Counter(law for m in members for law, n in laws[m].items() if n >= LAW_AT and law not in TRIVIAL and not law.startswith(SAME))
            shared = {law: c for law, c in count.items() if c >= 0.9 * len(members)}
            if shared:
                out[pat] = dict(members=len(members), laws=shared)
    return out


def family_laws(path, fams):
    """{law: siblings that keep it} for a path, from every family pattern it matches."""
    pp, out = pathlib.PurePosixPath(path), {}
    for pat, f in (fams or {}).items():
        folder, _, tail = pat.rpartition("/")       # `*/NAME`: that name anywhere. `**/*.ext`: that ending anywhere (the commons). Else: one folder
        if (pp.name == tail) if folder == "*" else (pp.name.endswith(tail[1:]) and folder in ("**", pp.parent.as_posix())):
            for law, c in f["laws"].items():
                out[law] = max(out.get(law, 0), c)
    return out


def say(path, law, held, note=""):
    """One broken law as a sentence. held < 0 means the law is the family's, not the file's own: -held siblings keep it."""
    if held < 0:
        return f"{path} is too young to have laws of its own, and {-held} files of its family each {stands(law)}; this file does not" + (f" ({note})" if note else "")
    return f"{path} {words(law)} through {held} versions" + (f"; now {note}" if note else "")


def ruled(b, acks):
    """The ruling that covers a break, or None. A ruling names a commit and a path ('*' for every path), optionally a law."""
    for a in acks or ():
        if b["commit"].startswith(str(a.get("commit", ""))[:7]) and a.get("path") in (b["path"], "*") and a.get("law") in (None, "", b["law"]):
            return a
    return None


def score(breaks, commits):
    """The record, with nobody judging. A break is of a law that had held LAW_AT versions. It is either an EVENT
    (something was removed at one commit) or a STATE (the file is in a condition it had never been in). An event is
    'put back' when the removed lines, keys or headings return, 'regrown' when a collapsed file is as long again in
    other words. A state is 'put right' when the condition ends."""
    g = [b for b in breaks if b["held"] >= LAW_AT]
    ev, stt = [b for b in g if b["law"] in EVENTS], [b for b in g if b["law"] not in EVENTS]
    back = sorted(b["hours"] for b in g if "repaired" in b)
    regrown = sorted(b["regrown_hours"] for b in ev if "repaired" not in b and "regrown" in b)
    undone = sorted(back + regrown)
    bands = []
    for name, lo, hi in (("1-2", 1, 2), ("3-9", 3, 9), ("10-29", 10, 29), ("30+", 30, 10 ** 9)):
        x = [b for b in breaks if lo <= b["held"] <= hi]
        u = sorted([b["hours"] for b in x if "repaired" in b] + [b["regrown_hours"] for b in x if "repaired" not in b and "regrown" in b])
        bands.append(dict(held=name, breaks=len(x), undone=len(u), share=round(len(u) / len(x), 3) if x else None, median_hours=u[len(u) // 2] if u else None))
    return dict(bands=bands, alarms=len(g), alarm_commits=len({b["commit"] for b in g}), commits=commits,
                commits_per_alarm=round(commits / len({b["commit"] for b in g}), 1) if g else None,
                events=len(ev), states=len(stt), put_back=len(back), regrown=len(regrown), undone=len(undone),
                undone_share=round(len(undone) / len(g), 3) if g else None, median_hours=undone[len(undone) // 2] if undone else None,
                hours_total=round(sum(undone), 1), slow=sum(1 for h in undone if h >= 24),
                wrong_now=sum(1 for b in stt if "repaired" not in b and "unasked" not in b), removed_for_good=sum(1 for b in ev if "repaired" not in b and "regrown" not in b))


def sentence(b):
    s = f"`{b['path']}` {words(b['law'])} through {b['held']} versions; commit `{b['commit']}` broke that"
    return s + (f" ({b['note']})" if b.get("note") else "") + "."


def judge_file(path, prev_bytes, cur_bytes, own, fams, least=LAW_AT, peer=None):
    """The one gate every guard goes through (check, diff, ci, the hook). own: the file's own laws {law: held}; fams: the
    repo's families. Returns [(law, held, note)], longest-held first; held < 0 marks a family's law kept by -held siblings.
    A file that had laws and is gone is one break, `exists`: the worst removal is the one that removes everything.
    peer: path -> the bytes another file has after the same change (or None); without it no copy is compared."""
    laws = {k: n for k, n in (own or {}).items() if n >= least}
    if cur_bytes is None:
        return [("exists", max(laws.values()), "the file is gone")] if laws and prev_bytes is not None else []
    apart = judge_copies(cur_bytes, laws, peer)
    if has_own(own):
        return sorted(judge(path, prev_bytes, cur_bytes, laws) + apart, key=lambda x: -x[1])
    return apart + [(law, -n, note) for law, n, note in judge(path, prev_bytes, cur_bytes, family_laws(path, fams))]      # too young for laws of its own


def judge_copies(cur_bytes, laws, peer):
    """The copies this file no longer matches, as one break: the longest-held, with the rest counted. Line endings are set
    aside, because a checkout may write one copy with CRLF and not the other."""
    def plain(data):
        return data.replace(b"\r\n", b"\n")
    if peer is None:
        return []
    off = []
    for law, held in laws.items():
        if law.startswith(SAME):
            twin = peer(law[len(SAME):])
            if twin is not None and plain(twin) != plain(cur_bytes):
                off.append((law, held))
    if not off:
        return []
    law, held = max(off, key=lambda x: x[1])
    return [(law, held, "the two differ" + (f", and so do {len(off) - 1} more of its copies" if len(off) > 1 else ""))]


def judge(path, prev_bytes, cur_bytes, laws, notice=False):
    """Which of these laws does going from prev to cur break? [(law, held, note)]. Laws in NOTICE are raised only on request."""
    kind = kind_of(path)
    if not kind or not laws or cur_bytes is None or len(cur_bytes) > MAXBYTES:
        return []
    cur = Facts(kind, cur_bytes)
    results = {k: (v, cur.note.get(k, "")) for k, v in cur.state.items()}
    if prev_bytes is not None and len(prev_bytes) <= MAXBYTES:
        results.update({k: v[:2] for k, v in transitions(Facts(kind, prev_bytes), cur).items()})
    return sorted(((law, held, results[law][1]) for law, held in laws.items() if law in results and not results[law][0] and (notice or law not in NOTICE)), key=lambda x: -x[1])


def render(n, top=25):
    """The plain-language section that leads ASSAY.md: wrong now, undone later, removed for good."""
    import time
    s = n["score"]
    day = lambda t: time.strftime("%Y-%m-%d", time.gmtime(t))        # noqa: E731
    g = [b for b in n["breaks"] if b["held"] >= LAW_AT]
    L = ["## What changed that had always been true", "",
         f"Every version of {n['files']} files was read from {n['commits']} commits. A law is something a file did at every version so far; a break is the commit where it stopped. Nobody judged anything below.", ""]
    bl = n.get("blind")
    if bl:
        L += [f"Not read: {bl['no_questions_for_this_kind']} of the {bl['files_at_head']} files at HEAD are of kinds Assay has no questions for, {bl['fewer_than_min_versions']} have fewer than {MIN_VERSIONS} versions, "
              f"{bl['too_large']} are over {MAXBYTES // 1_000_000} MB. History is {'every commit, those inside merges included' if n.get('merges') else 'first-parent'}, and a renamed file starts again as a new file.", ""]
    if not g:
        return L + [f"No law that had held {LAW_AT} or more versions has broken in this history."]
    L += [f"**{s['alarms']} breaks in {s['alarm_commits']} commits** (one such commit in every {s['commits_per_alarm']}): {s['events']} removals and {s['states']} files entering a condition they had never been in. "
          f"**{s['undone']} were undone later** ({s['put_back']} put back as they were, {s['regrown']} regrown in other words), after a median of {s['median_hours']} hours; {s['slow']} stood a day or longer. "
          f"{s['wrong_now']} conditions are still so at HEAD. {s['removed_for_good']} removals were never undone: decisions, or losses nobody has noticed. "
          "A guard that knows each file's laws says all of this at the commit, in these words.", ""]
    acks = n.get("acks") or []
    done = [b for b in g if ruled(b, acks)]
    g = [b for b in g if not ruled(b, acks)]
    wrong = sorted((b for b in g if b["law"] not in EVENTS and "repaired" not in b and "unasked" not in b), key=lambda b: -b["held"])
    L += [f"### Wrong right now ({len(wrong)})", "", "The file is, at HEAD, in a condition it had never been in before the commit named.", ""]
    L += [f"- {sentence(b)} {day(b['at'])}, *{b['subject'][:80]}*" for b in wrong[:top]] or ["- nothing."]
    undone = sorted((b for b in g if "repaired" in b or "regrown" in b), key=lambda b: -(b.get("hours") or b.get("regrown_hours") or 0))
    L += ["", f"### Undone later ({len(undone)}): what a guard would have caught, longest-standing first", ""]
    for b in undone[:top]:
        how = f"Put back {b['hours']} hours later by `{b['repaired']}`." if "repaired" in b else f"Regrown in other words {b['regrown_hours']} hours later by `{b['regrown']}`."
        L.append(f"- {day(b['at'])} {sentence(b)} {how} *{b['subject'][:70]}*")
    if not undone:
        L.append("- nothing.")
    gone = [b for b in g if b["law"] in EVENTS and "repaired" not in b and "regrown" not in b]
    by = {}
    for b in sorted(gone, key=lambda b: -b["at"]):
        by.setdefault(b["commit"], []).append(b)
    L += ["", f"### Removed and never put back ({len(gone)} removals in {len(by)} commits, newest first)", "",
          "One line per commit. A decision reads as one; so does a loss nobody noticed.", ""]
    for c, bs in list(by.items())[:top]:
        files = {}
        for b in bs:
            files.setdefault(b["path"], []).append(b)
        parts = [f"`{f}` ({'; '.join(x['note'] or words(x['law']) for x in v)}, after {max(x['held'] for x in v)} versions)" for f, v in list(files.items())[:4]]
        L.append(f"- {day(bs[0]['at'])} `{c}` *{bs[0]['subject'][:70]}*: " + "; ".join(parts) + (f"; and {len(files) - 4} more files" if len(files) > 4 else "") + ".")
    if len(by) > top:
        L.append(f"- ... {len(by) - top} more commits in `breaks.tsv`.")
    if done:
        why = C.Counter(f"{ruled(b, acks).get('by', '?')}: {ruled(b, acks).get('reason', '')}" for b in done)
        L += ["", f"### Ruled ({len(done)} breaks, not listed above)", "", "A ruling is remembered, so the same break is not asked about twice (`assay.py ack`).", ""] + [f"- {k} ({v} breaks)" for k, v in why.most_common()]
    fams_broken = sorted({b["law"].split(":")[0] for b in g} & set(CAVEAT))
    if fams_broken:
        L += ["", "### How each of these laws can be wrong", ""] + [f"- `{k}`: {CAVEAT[k]}." for k in fams_broken]
    nl = sum(len(v) for v in n["laws"].values())
    L += ["", f"### Standing: {nl} laws on {len(n['laws'])} files", "",
          "`assay.py laws PATH` lists a file's laws; `assay.py check` tests uncommitted work against them; `assay.py diff COMMIT` tests a commit.", "",
          "| the law had held | breaks | undone later | share | median hours until undone |", "|---|---|---|---|---|"]
    L += [f"| {b['held']} versions | {b['breaks']} | {b['undone']} | {'' if b['share'] is None else format(b['share'], '.0%')} | {'' if b['median_hours'] is None else b['median_hours']} |" for b in s["bands"]]
    return L


def selftest():
    fails = []

    def ok(name, cond, got=""):
        print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  got: {got!r}"))
        if not cond:
            fails.append(name)

    def F(kind, text):
        return Facts(kind, text.encode("utf8"))
    rows = "".join(json.dumps(dict(seq=i, t=f"2026-01-{i + 1:02d}", who="a")) + "\n" for i in range(24))
    a = F("rows", rows)
    ok("rows: valid lines, unique and ordered keys are seen", a.state["every_line_parses"] and a.state["unique:seq"] and a.state["ordered:t"] and not a.state["unique:who"], a.state)
    b = F("rows", rows + json.dumps(dict(seq=2, t="2026-01-03", who="a")) + "\n")
    ok("rows: six distinct numbers do not make a column unique: under 20 values the question is not asked", "unique:seq" not in F("rows", "".join(rows.splitlines(True)[:6])).state and "ordered:seq" in F("rows", "".join(rows.splitlines(True)[:6])).state)
    ok("rows: a repeated id and a timestamp that goes back are caught, with a note", not b.state["unique:seq"] and not b.state["ordered:t"] and "appears twice" in b.note["unique:seq"], (b.state, b.note))
    ok("rows: a line that is not JSON is caught", not F("rows", rows + "{oops\n").state["every_line_parses"])
    t = transitions(a, F("rows", rows + '{"seq": 24, "t": "2026-01-25", "who": "a"}\n'))
    ok("edit: an append keeps every transition law", all(v[0] for v in t.values()) and {"never_loses_a_line", "append_only", "keeps_its_keys"} <= set(t), t)
    cut = F("rows", "".join(rows.splitlines(True)[1:]))
    t = transitions(a, cut)
    ok("edit: dropping the first row breaks never_loses_a_line and append_only, and says how many", not t["never_loses_a_line"][0] and not t["append_only"][0] and "1 earlier line" in t["never_loses_a_line"][1], t)
    ok("repair: the lost line coming back is a repair; an unrelated file is not", repaired("never_loses_a_line", t["never_loses_a_line"][2], a) and not repaired("never_loses_a_line", t["never_loses_a_line"][2], cut))
    t = transitions(a, F("rows", rows + '{"seq": 5, "t": "2026-01-06", "who": "b", "extra": 1}\n'))
    ok("edit: a new key breaks nothing", t["keeps_its_keys"][0], t["keeps_its_keys"])
    t = transitions(a, F("rows", "".join(json.dumps(dict(seq=i, t=f"2026-01-{i + 1:02d}")) + "\n" for i in range(6))))
    ok("edit: a key that disappears breaks keeps_its_keys and is named", not t["keeps_its_keys"][0] and "who" in t["keeps_its_keys"][1], t["keeps_its_keys"])
    ok("rows: a column of plain words is not asked to be ordered; fewer than 5 values asks nothing", "ordered:who" not in a.state and "ordered:seq" not in F("rows", "".join(rows.splitlines(True)[:3])).state, a.state)
    ok("any: a byte-order mark is seen, and a Python file that has one still parses", not Facts("py", b"\xef\xbb\xbfx = 1\n").state["no_byte_order_mark"] and Facts("py", b"\xef\xbb\xbfx = 1\n").state["parses"])
    big = "\n".join(f"line {i}" for i in range(40)) + "\n"
    t = transitions(F("text", big), F("text", "line 0\n"))
    ok("edit: 40 lines cut to 1 breaks keeps_its_lines; 40 to 30 does not", not t["keeps_its_lines"][0] and transitions(F("text", big), F("text", "\n".join(f"line {i}" for i in range(30))))["keeps_its_lines"][0], t["keeps_its_lines"][:2])
    ok("edit: a file under 20 lines has no keeps_its_lines question", "keeps_its_lines" not in transitions(F("text", "a\nb\n"), F("text", "")))
    md = F("md", "# Title\n\n## Limits that hold\n\ntext\n\n## This machine\n\n## Where to look\n")
    t = transitions(md, F("md", "# Title\n\n## Where to look\n"))
    ok("md: two of four headings deleted is a break, and the first is named", not t["keeps_its_headings"][0] and "Limits that hold" in t["keeps_its_headings"][1], t)
    ok("md: one heading renamed is editing, not a break", transitions(md, F("md", "# Title\n\n## Limits\n\n## This machine\n\n## Where to look\n"))["keeps_its_headings"][0])
    ok("md: the heading coming back is a repair", repaired("keeps_its_headings", t["keeps_its_headings"][2], md))
    ok("py: valid code parses, broken code does not and says where", F("py", "x = 1\n").state["parses"] and not F("py", "def f(:\n").state["parses"] and "line 1" in F("py", "def f(:\n").note["parses"])
    ok("json: validity", F("json", '{"a": 1}').state["parses"] and not F("json", '{"a": 1,}').state["parses"])
    ok("toml: validity", tomllib is None or (F("toml", 'a = 1\n').state["parses"] and not F("toml", 'a = = 1\n').state["parses"]))
    tb = F("table", "id,when,amount\n" + "".join(f"{i},2026-01-{min(i, 28):02d},{5 + i % 3}\n" for i in [1, 2, 3, 4, 10] + list(range(11, 30))))
    ok("table: numeric ids are ordered as numbers (2 before 10), unique, and rows fit the header", tb.state["ordered:id"] and tb.state["unique:id"] and tb.state["rows_match_header"] and not tb.state["unique:amount"], tb.state)
    ok("table: a balance that has never been negative is a law; one negative value breaks it and is quoted", tb.state["never_negative:amount"] and not F("table", "id,amount\n1,5\n2,7\n3,-2\n4,1\n5,1\n").state["never_negative:amount"] and "-2" in F("table", "id,amount\n1,5\n2,7\n3,-2\n4,1\n5,1\n").note["never_negative:amount"])
    ok("table: a short row is caught", not F("table", "id,when\n1,a\n2\n").state["rows_match_header"])
    ok("any: a merge-conflict marker is caught; bytes that are not UTF-8 are caught", not F("text", "a\n<<<<<<< HEAD\nb\n").state["no_conflict_markers"] and not Facts("text", b"\xff\xfe\x00").state["utf8"])
    # walk: a file through seven versions with one break that is repaired and one that is not
    class Fake:
        def __init__(self, store):
            self.store = store

        def get(self, k):
            return self.store[k]
    base = [json.dumps(dict(seq=i)) for i in range(30)]
    vs = ["\n".join(base[:n]) + "\n" for n in (26, 27, 28, 29)]
    vs.append("\n".join([base[0]] + base[2:29]) + "\n")         # version 5: row 1 vanishes
    vs.append("\n".join(base[:30]) + "\n")                      # version 6: it is back
    vs.append("\n".join(base[:30] + [base[3]]) + "\n")          # version 7: a duplicate id, never fixed
    store = {f"b{i}": v.encode() for i, v in enumerate(vs)}
    versions = [(f"c{i}" + "0" * 9, 1_000_000 + i * 7200, f"commit {i}", f"b{i}") for i in range(len(vs))]
    laws, br = walk("x.jsonl", versions, Fake(store))
    lost = [b for b in br if b["law"] == "never_loses_a_line"]
    ok("walk: the vanished row is one break after holding 3 versions, repaired 2 hours later by the next commit", len(lost) == 1 and lost[0]["held"] == 3 and lost[0]["commit"].startswith("c4") and lost[0].get("repaired", "").startswith("c5") and lost[0]["hours"] == 2.0, lost)
    dup = [b for b in br if b["law"] == "unique:seq"]
    ok("walk: the duplicate id is a break after 6 versions and is still open", len(dup) == 1 and dup[0]["held"] == 6 and "repaired" not in dup[0], dup)
    ok("walk: a broken law is not a standing law; an unbroken one is, with its count", "unique:seq" not in laws and laws.get("every_line_parses") == 7 and laws.get("keeps_its_keys") == 6, laws)
    ok("walk: a law that broke stands again only after holding 3 more versions", "never_loses_a_line" not in laws, laws)
    grow = [("g%d" % i + "0" * 9, 2_000_000 + i * 3600 * 24, "c", "g%d" % i) for i in range(7)]
    gs = {"g0": big, "g1": big + "x\n", "g2": big + "x\ny\n", "g3": big + "x\ny\nz\n", "g4": "gone\n", "g5": "gone\nstill\n", "g6": "\n".join(f"new {i}" for i in range(45)) + "\n"}
    gl, gb = walk("notes.txt", grow, Fake({k: v.encode() for k, v in gs.items()}))
    cut2 = [b for b in gb if b["law"] == "keeps_its_lines"]
    ok("walk: a file emptied and rewritten two days later is regrown after 48 hours, not put back", len(cut2) == 1 and cut2[0]["held"] == 3 and cut2[0].get("regrown_hours") == 48.0 and "repaired" not in cut2[0], cut2)
    tv = ["id,name\n" + "".join(f"{i},n{i}\n" for i in range(n)) for n in (26, 27, 28, 29)]
    tv.append(tv[-1] + "3,n3\n")                                  # a duplicate id
    tv.append("name\n" + "".join(f"n{i}\n" for i in range(29)))    # then the id column is dropped: the question cannot be asked
    tl_, tb_ = walk("t.csv", [("t%d" % i + "0" * 9, 3_000_000 + i * 3600, "c", "t%d" % i) for i in range(6)], Fake({"t%d" % i: v.encode() for i, v in enumerate(tv)}))
    tdup = [b for b in tb_ if b["law"] == "unique:id"]
    ok("walk: a duplicate in a column that is later dropped is closed as unasked, never 'wrong now'", len(tdup) == 1 and tdup[0].get("unasked", "").startswith("t5") and score(tb_, 6)["wrong_now"] == 0, (tdup, score(tb_, 6)))
    ok("rows: several repeated values are counted, not only the first", "2 values repeat" in F("table", "id,x\n1,a\n1,a\n2,b\n2,b\n" + "".join(f"{i},c\n" for i in range(3, 24))).note.get("unique:id", ""))
    later = grow + [("h%d" % i + "0" * 9, 2_900_000 + i * 3600, "c", "h%d" % i) for i in range(3)]
    hs = dict(gs, **{"h%d" % i: gs["g6"] + "more\n" * (i + 1) for i in range(3)})
    ok("walk: a collapse that was never put back does not stop the law standing again after 3 clean versions", walk("notes.txt", later, Fake({k: v.encode() for k, v in hs.items()}))[0].get("keeps_its_lines") == 3,
       walk("notes.txt", later, Fake({k: v.encode() for k, v in hs.items()}))[0])
    slow = [(c, 2_000_000 + i * 3600 * 24 * (1 if i < 5 else 40), subj, b) for i, (c, _, subj, b) in enumerate(grow)]
    late = [b for b in walk("notes.txt", slow, Fake({k: v.encode() for k, v in gs.items()}))[1] if b["law"] == "keeps_its_lines"]
    ok("walk: a file that is long again only months later is not called regrown", len(late) == 1 and "regrown" not in late[0], late)
    # three templates from Deequ, asked of every version
    people = "".join(json.dumps(dict(id=i, kind="gate" if i % 2 else "note", n=i * 2)) + "\n" for i in range(24))
    pa = F("rows", people)
    ok("deequ: a column never empty, always a number, and a vocabulary are seen", pa.state["never_empty:kind"] and pa.state["always_a_number:n"] and not pa.state["always_a_number:kind"] and pa.vocab["kind"] == frozenset({"gate", "note"}), (pa.state, pa.vocab))
    pb = F("rows", people + json.dumps(dict(id=24, kind="gatee", n="n/a")) + "\n" + json.dumps(dict(id=25, kind="", n=3)) + "\n")
    tr = transitions(pa, pb)
    ok("deequ: a misspelt value breaks the vocabulary and is quoted", not tr["vocabulary:kind"][0] and "'gatee'" in tr["vocabulary:kind"][1], tr.get("vocabulary:kind"))
    ok("deequ: 'n/a' in a column of numbers and an empty kind are both caught", not pb.state["always_a_number:n"] and "'n/a'" in pb.note["always_a_number:n"] and not pb.state["never_empty:kind"], (pb.state, pb.note))
    ok("deequ: the misspelt value going away again is a repair", repaired("vocabulary:kind", tr["vocabulary:kind"][2], pa) and not repaired("vocabulary:kind", tr["vocabulary:kind"][2], pb))
    ok("deequ: an id column is no vocabulary", "vocabulary:id" not in tr)
    ok("named: whether the commit message names the file is recorded as a fact (it predicts nothing: CRUCIBLE.md)", dup[0]["named"] is False
       and walk("x.jsonl", [(c, t, "fix x.jsonl", b_) for c, t, _, b_ in versions], Fake(store))[1][-1]["named"] is True)
    two = transitions(md, F("md", "# Title\n\n## Where to look\n"))
    ok("notice: a lost heading is recorded but not raised unless asked", not two["keeps_its_headings"][0]
       and judge("a.md", b"# Title\n\n## Limits that hold\n\ntext\n\n## This machine\n\n## Where to look\n", b"# Title\n\n## Where to look\n", {"keeps_its_headings": 9}) == []
       and [x[0] for x in judge("a.md", b"# Title\n\n## Limits that hold\n\ntext\n\n## This machine\n\n## Where to look\n", b"# Title\n\n## Where to look\n", {"keeps_its_headings": 9}, notice=True)] == ["keeps_its_headings"])
    # families: what a newborn inherits
    fam = families({f"shared/c{i}.chain.jsonl": {"every_line_parses": 9, "never_loses_a_line": 8, "utf8": 9} for i in range(9)} | {"shared/odd.chain.jsonl": {"utf8": 4}, "notes/a.md": {"keeps_its_lines": 5}})
    ok("family: nine of ten chains share two laws; the trivial law and the family of one are left out", fam == {"shared/*.chain.jsonl": {"members": 10, "laws": {"every_line_parses": 9, "never_loses_a_line": 9}}}, fam)
    fl = family_laws("shared/new.chain.jsonl", {"shared/*.chain.jsonl": {"members": 7, "laws": {"every_line_parses": 7}}})
    ok("family: a newborn chain is judged by its siblings' law, and the sentence says so", fl == {"every_line_parses": 7} and family_laws("other/x.jsonl", {"shared/*.chain.jsonl": {"members": 7, "laws": {"every_line_parses": 7}}}) == {}
       and "too young" in say("shared/new.chain.jsonl", "every_line_parses", -7, "1 line(s) are not JSON") and "7 files of its family each has parsed on every line" in say("shared/new.chain.jsonl", "every_line_parses", -7))
    # rulings are remembered
    acked = dict(files=2, commits=13, breaks=br + gb, laws={"x.jsonl": laws}, score=score(br + gb, 13), acks=[dict(commit=dup[0]["commit"], path="x.jsonl", reason="test data, on purpose", by="Max")])
    text2 = "\n".join(render(acked))
    ok("ack: a ruled break leaves the lists and is counted under its reason", "### Wrong right now (0)" in text2 and "Max: test data, on purpose (3 breaks)" in text2, text2[:1200])
    ok("ack: a ruling on another commit or path covers nothing", ruled(dup[0], [dict(commit="zzzzzzz", path="x.jsonl")]) is None and ruled(dup[0], [dict(commit=dup[0]["commit"], path="y.jsonl")]) is None and ruled(dup[0], [dict(commit=dup[0]["commit"], path="*")]) is not None)
    import shutil
    import tempfile
    tmpk = pathlib.Path(tempfile.mkdtemp(prefix="assay_keep_"))
    try:
        feats = ["name,weight"] + [f"feature_{i},{i}" for i in range(60)]
        st = [keep(tmpk, "features.csv", ("\n".join(feats[:55 + i]) + "\n").encode(), at=5_000_000 + i * 300)[0] for i in range(5)]
        ok("keep: five versions of a file that was never in git are kept, and the same bytes twice are SAME", st == ["FIRST", "KEPT", "KEPT", "KEPT", "KEPT"]
           and keep(tmpk, "features.csv", ("\n".join(feats[:59]) + "\n").encode())[0] == "SAME", st)
        doubled = ("\n".join(feats[:59] + feats[1:59]) + "\n").encode()                     # the query returned every row twice
        status, broke = keep(tmpk, "features.csv", doubled, gate=True, at=5_010_000)
        ok("keep --gate: a generated file whose rows all appear twice is REFUSED, for doubling and for duplicate rows", status == "REFUSED"
           and {"never_doubles", "no_duplicate_rows", "unique:name"} <= {b[0] for b in broke}, (status, broke))
        n, klaws, kbreaks = kept_report(tmpk, "features.csv")
        ok("keep: the refused version is on the ledger but not among the versions; the next good one is KEPT", n == 5 and Kept(tmpk, "features.csv").rows()[-1]["refused"] is True and not (Kept(tmpk, "features.csv").dir / "blobs" / Kept(tmpk, "features.csv").rows()[-1]["sha"]).exists()
           and keep(tmpk, "features.csv", ("\n".join(feats[:60]) + "\n").encode(), gate=True)[0] == "KEPT", (n, klaws))
        ok("keep: without the gate the same bad version is kept and WARNED", keep(tmpk, "features.csv", doubled + b"x,1\n")[0] == "WARNED")
    finally:
        shutil.rmtree(tmpk, ignore_errors=True)
    sc = score(br, 7)
    ok("score: one row put back, one condition still wrong, and the two kinds add up", sc["alarms"] == sc["events"] + sc["states"] and sc["put_back"] == 2 and sc["wrong_now"] == 3 and sc["undone"] == sc["put_back"] + sc["regrown"], sc)
    g2 = score(gb, 7)
    ok("score: the emptied file counts as regrown, not as put back", g2["regrown"] == 1 and g2["put_back"] == 0 and g2["median_hours"] == 48.0, g2)
    text = "\n".join(render(dict(files=2, commits=13, breaks=br + gb, laws={"x.jsonl": laws}, score=score(br + gb, 13))))
    ok("render: three lists in words: wrong now, undone later, removed for good", all(k in text for k in ("### Wrong right now (3)", "### Undone later (3)", "had kept `seq` unique through 6 versions", "Regrown in other words 48.0 hours later", "Put back 2.0 hours later")), text[:900])
    j = judge("x.jsonl", vs[5].encode(), vs[6].encode(), {"unique:seq": 6, "never_loses_a_line": 9})
    ok("judge: an edit that adds a duplicate id breaks unique:seq and nothing else", [x[0] for x in j] == ["unique:seq"] and j[0][1] == 6, j)
    ok("judge: no laws, or an unknown kind, is silence", judge("x.jsonl", b"", b"{}", {}) == [] and judge("x.bin", b"", b"x", {"utf8": 5}) == [])
    # copies: two files kept the same. Commits are written out by hand: sha, parents, what changed
    def C_(sha, parents, main=True, **ch):
        return Commit(sha * 10, [p * 10 for p in parents], 4_000_000 + 3600 * ord(sha), f"commit {sha}", main, {k.replace("_", "."): (*v, False) for k, v in ch.items()})
    lock = [C_("a", "", a_py=(None, "1"), b_py=(None, "1"), z_py=(None, "1")), C_("b", "a", a_py=("1", "2"), b_py=("1", "2")), C_("c", "b", a_py=("2", "3"), b_py=("2", "3"))]
    both = {"a.py", "b.py", "z.py"}
    sl, sb = copies(lock, both)
    ok("copies: two files given the same bytes at 3 versions are a law on each side; one that was only born the same is not", sl == {"a.py": {"same_as:b.py": 3}, "b.py": {"same_as:a.py": 3}} and sb == [], (sl, sb))
    ok("copies: two versions are not enough, and a file that is not at HEAD has no law", copies(lock[:2], both)[0] == {} and copies(lock, {"a.py"})[0] == {})
    slip = [*lock, C_("d", "c", a_py=("3", "4"))]
    sl, sb = copies(slip, both)
    ok("copies: one of the two changed alone is one break, on the file that moved, and the law is gone", sl == {} and [(b["path"], b["law"], b["held"], b["commit"]) for b in sb] == [("a.py", "same_as:b.py", 3, "d" * 10)]
       and "`b.py` was not changed with it" in sb[0]["note"] and score(sb, 4)["wrong_now"] == 1, (sl, sb))
    sb = copies([*slip, C_("e", "d", b_py=("3", "4"))], both)[1]
    ok("copies: the other brought level an hour later is a repair", len(sb) == 1 and sb[0].get("repaired") == "e" * 10 and sb[0]["hours"] == 1.0, sb)
    sb = copies([*slip, *(C_(s, p, a_py=(str(i), str(i + 1))) for i, (s, p) in enumerate(("ed", "fe", "gf"), 4))], both)[1]
    ok("copies: after 3 more versions apart they went their own ways, and nothing is wrong now", len(sb) == 1 and "unasked" in sb[0] and score(sb, 7)["wrong_now"] == 0, sb)
    late = [lock[0], C_("b", "a", a_py=("1", "2")), C_("c", "b", b_py=("1", "2")), C_("d", "c", a_py=("2", "3")), C_("e", "d", b_py=("2", "3")), C_("f", "e", a_py=("3", "4")), C_("g", "f", b_py=("3", "4"))]
    ok("copies: a file always brought level one commit late is not a law, and raises nothing", copies(late, both)[0] == {} and [b for b in copies(late, both)[1] if b["held"] >= LAW_AT] == [], copies(late, both))
    three = [C_(s, p, a_py=(o, n), b_py=(o, n), z_py=(o, n)) for s, p, o, n in (("a", "", None, "1"), ("b", "a", "1", "2"), ("c", "b", "2", "3"))]
    sl, _ = copies(three, both)
    sb = copies([*three, C_("d", "c", b_py=("3", "4"))], both)[1]
    ok("copies: three copies are tied by two pairs, not three, and one of them edited alone is one slip", sum(map(len, sl.values())) == 4 and len(sb) == 1 and sb[0]["path"] == "b.py" and "2 pairs" in sb[0]["note"], (sl, sb))
    half = copies([*three, C_("d", "c", b_py=("3", "4")), C_("e", "d", a_py=("3", "4"))], both)[1]
    ok("copies: a slip is undone only when every copy is level again", len(half) == 1 and "repaired" not in half[0], half)
    empty = [C_(s, p, a_py=(o, EMPTY_BLOB), b_py=(o, EMPTY_BLOB)) for s, p, o in (("a", "", None), ("b", "a", "1"), ("c", "b", "2"))]
    ok("copies: files that are only empty together are not copies", copies(empty, both) == ({}, []))
    twin = {"b.py": b"x = 2\r\n", "z.py": b"x = 1\n"}.get
    own2 = {"same_as:b.py": 5, "same_as:z.py": 4, "parses": 6}
    ok("judge: a copy edited without its twin is one break, whatever the line endings of a checkout, and nothing without the other files",
       judge_file("a.py", b"x = 1\n", b"x = 3\n", own2, {}, peer=twin) == [("same_as:b.py", 5, "the two differ, and so do 1 more of its copies")] and judge_file("a.py", b"x = 1\n", b"x = 2\n", {"same_as:b.py": 5}, {}, peer=twin) == []
       and judge_file("a.py", b"x = 1\n", b"x = 3\n", own2, {}) == [], judge_file("a.py", b"x = 1\n", b"x = 3\n", own2, {}, peer=twin))
    young = {"*/a.py": {"members": 7, "laws": {"parses": 7}}}
    ok("family: a young file that is a copy is still judged by its family, and copies are not what a family shares", [x[:2] for x in judge_file("k/a.py", None, b"x = (\n", {"same_as:b.py": 3}, young, peer=lambda p: None)] == [("parses", -7)]
       and families({f"k/c{i}.py": {"same_as:b.py": 3} for i in range(9)}) == {})
    # inside merges: main a-b-g, a branch c-d-e from b merged at g; and a second branch f, from b too, merged at h
    tree = [C_("a", "", f_py=(None, "1")), C_("b", "a", f_py=("1", "2")), C_("c", "b", f_py=("2", "3")), C_("d", "c", f_py=("3", "4")), C_("f", "b", f_py=("2", "9")),
            C_("g", "bd", f_py=("2", "4")), C_("h", "gf", f_py=("4", "5"))]
    log_ = {c.sha: c for c in tree}
    un = unfold(log_, "h" * 10)
    ok("merges: a branch's commits stand before the merge that brought them in, and are marked as inside", ["".join(c.sha[0] for c in un), "".join(c.sha[0] for c in un if not c.main)] == ["abcdgfh", "cdf"], [c.sha[0] for c in un])
    ok("merges: the branch's versions are read, its merge is not a version again, and a second branch that started earlier is left out", [v[3] for v in history(un)["f.py"]] == ["1", "2", "3", "4", "5"], history(un)["f.py"])
    ok("merges: the main line alone sees two commits less", [v[3] for v in history([c for c in un if c.main])["f.py"]] == ["1", "2", "4", "5"])
    ok("stands: a standing law is said in the present", stands("append_only") == "has only ever been appended to" and stands("unique:id") == "has kept `id` unique")
    ok("words: every law reads as a sentence", "unique" in words("unique:id") and "backwards" in words("ordered:t") and words("same_as:b.py") == "had been byte for byte the same as `b.py`" and all(k in WORDS for k in ("append_only", "parses", "keeps_its_headings", "keeps_its_keys", "no_byte_order_mark")))
    print("SELFTEST " + ("PASS" if not fails else f"FAIL ({len(fails)})"))
    return 1 if fails else 0


def main(argv):
    """native.py selftest | native.py REPO | native.py keep NAME [FILE|-] [--store DIR] [--gate] [--label TEXT] | native.py kept NAME [--store DIR]"""
    if argv[:1] == ["selftest"]:
        return selftest()
    if argv[:1] in (["-h"], ["--help"]):
        print(main.__doc__)
        return 0
    opt = lambda flag, default=None: argv[argv.index(flag) + 1] if flag in argv else default       # noqa: E731
    if argv[:1] in (["keep"], ["kept"]):
        sys.stdout.reconfigure(encoding="utf8", errors="replace")
        rest = [x for i, x in enumerate(argv[1:], 1) if not x.startswith("--") and argv[i - 1] not in ("--store", "--label")]
        if not rest:
            print(main.__doc__)
            return 2
        name, store = rest[0], opt("--store", ".assay/keep")
        if not kind_of(name):
            print(f"NO QUESTIONS FOR THIS KIND: give {name} an ending Assay reads ({' '.join(sorted(KIND))})")
            return 2
        if argv[0] == "kept":
            n, laws, breaks = kept_report(store, name)
            print(f"{name}: {n} versions kept, {len(laws)} laws")
            for law, held in sorted(laws.items(), key=lambda x: -x[1]):
                print(f"  through {held:>3} versions it {stands(law)}")
            for b in breaks:
                print(f"  broke at {b['commit']}: {words(b['law'])} through {b['held']} versions" + (f"; {b['note']}" if b["note"] else ""))
            return 0
        src = rest[1] if len(rest) > 1 else "-"
        data = sys.stdin.buffer.read() if src == "-" else pathlib.Path(src).read_bytes()
        status, broke = keep(store, name, data, opt("--label", ""), gate="--gate" in argv)
        import remedy                      # the syndrome named in one sentence, when it is a known one
        what = remedy.diagnose([b[0] for b in broke])
        print(f"{status} {name}" + ("" if not broke else f": {what}" if what else ":"))
        for law, held, note in broke:
            print("  " + say(name, law, held, note))
        return 1 if status == "REFUSED" else 0
    res = mine(argv[0] if argv else ".")
    print("\n".join(render(res)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
