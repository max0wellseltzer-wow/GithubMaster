"""Read-only lint over a folder of notes (.md/.txt). Stdlib only."""
import re, sys, os, datetime, itertools

PATH_RE = re.compile(r"`([\w.\-/]+\.[A-Za-z0-9]{1,5})`|\]\(([\w.\-/]+\.[A-Za-z0-9]{1,5})\)")
KEY_RE = re.compile(r"^\s*[-*]?\s*\**([A-Za-z][\w \-]{1,40}?)\**\s*[:=]\s*(-?\d[\d,.]*)\s*\w{0,6}\s*$")
DATE_RE = re.compile(r"\b(20\d\d-\d\d-\d\d)\b")


def load(folder):
    notes = {}
    for dp, _, fs in os.walk(folder):
        for f in sorted(fs):
            if f.lower().endswith((".md", ".txt")):
                p = os.path.join(dp, f)
                with open(p, encoding="utf-8", errors="replace") as h:
                    notes[os.path.relpath(p, folder)] = h.read().splitlines()
    return notes


def shingles(lines):
    w = re.findall(r"\w+", " ".join(lines).lower())
    return {" ".join(w[i:i + 5]) for i in range(max(0, len(w) - 4))}


def run(folder, today, stale_days):
    notes = load(folder)
    names = set(notes) | {os.path.basename(n) for n in notes}
    out, stale, unver = [], 0, 0
    keys = {}
    for n, lines in notes.items():
        for i, ln in enumerate(lines, 1):
            for m in PATH_RE.finditer(ln):
                c = m.group(1) or m.group(2)
                if c not in names and os.path.basename(c) not in names:
                    out.append("MISSING  %s  (%s:%d)" % (c, n, i))
            m = KEY_RE.match(ln)
            if m:
                keys.setdefault(m.group(1).strip().lower(), []).append((m.group(2).replace(",", ""), n, i))
        dates = DATE_RE.findall("\n".join(lines))
        if not dates:
            unver += 1
            out.append("UNVERIFIED %s" % n)
        else:
            d = datetime.date.fromisoformat(max(dates))
            if (today - d).days > stale_days:
                stale += 1
                out.append("STALE %s (%s)" % (n, d))
    for k, v in keys.items():
        if len({x[0] for x in v}) > 1:
            a, b = v[0], next(x for x in v if x[0] != v[0][0])
            out.append("TWO-NUMBERS  %s  %s vs %s  (%s:%d, %s:%d)" % (k, a[0], b[0], a[1], a[2], b[1], b[2]))
    sh = {n: shingles(l) for n, l in notes.items()}
    for a, b in itertools.combinations(sorted(sh), 2):
        u = len(sh[a] | sh[b])
        if u and len(sh[a] & sh[b]) / u >= 0.6:
            out.append("DUPLICATE  %s ~ %s  %.2f" % (a, b, len(sh[a] & sh[b]) / u))
    out.append("SWEEP: none" if not (stale or unver) else
               "SWEEP: %d stale, %d unverified, of %d notes" % (stale, unver, len(notes)))
    return out


def main(a):
    if not a or a[0].startswith("-"):
        print("usage: notes_lint.py FOLDER [--today YYYY-MM-DD] [--stale-days N]")
        return 2
    today, days = datetime.date.today(), 90
    if "--today" in a:
        today = datetime.date.fromisoformat(a[a.index("--today") + 1])
    if "--stale-days" in a:
        days = int(a[a.index("--stale-days") + 1])
    print("\n".join(run(a[0], today, days)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
