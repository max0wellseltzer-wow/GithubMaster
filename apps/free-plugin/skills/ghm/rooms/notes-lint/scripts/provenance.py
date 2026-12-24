"""provenance.py - check that a note says where it came from, what it rests on, and when it goes stale.

    python3 -I provenance.py note.md [more.md ...] [--today YYYY-MM-DD]    exit 1 on any FAULT; WARN does not fail
    python3 -I provenance.py --selftest

The note starts with a --- header holding: date, by (who or what wrote it), sources (one [^key] per line or a list),
verified (who checked it, or empty), stale_after (YYYY-MM-DD). FAULT: a key missing; by empty; a source key the text
never cites as [^key]; a note of type finding with no "What would kill it" line. WARN: verified empty; stale_after past.
Ported from GithubMaster's provenance-note lint for the claude.ai sandbox. Standard library only. Reads only.
"""
import datetime
import re
import sys

NEED = ("date", "by", "sources", "verified", "stale_after")
CITE_KEY = re.compile(r"\[\^([\w-]+)\]")
KILL_LINE = re.compile(r"(?im)^\W*What would kill it")


def split_header(text):
    if not text.startswith("---"):
        return {}, text
    head, _, body = text[3:].partition("\n---")
    fields, last = {}, None
    for line in head.splitlines():
        if not line.strip():
            continue
        if line[:1] in " \t-" and last:
            fields[last] += " " + line.strip(" \t-")
            continue
        key, sep, value = line.partition(":")
        if sep:
            last = key.strip().lower()
            fields[last] = value.strip()
    return fields, body


def lint(name, text, today):
    fields, body = split_header(text)
    out = ["FAULT %s: no %s" % (name, k) for k in NEED if k not in fields]
    if "by" in fields and not fields["by"]:
        out.append("FAULT %s: by is empty" % name)
    cited = set(CITE_KEY.findall(body))
    for key in CITE_KEY.findall(fields.get("sources", "")):
        if key not in cited:
            out.append("FAULT %s: source [^%s] is never cited in the text" % (name, key))
    if fields.get("type", "").lower() == "finding" and not KILL_LINE.search(body):
        out.append("FAULT %s: a finding with no 'What would kill it' line" % name)
    if "verified" in fields and not fields["verified"]:
        out.append("WARN %s: UNVERIFIED" % name)
    stale = fields.get("stale_after", "")
    if re.fullmatch(r"\d{4}-\d\d-\d\d", stale) and stale < today:
        out.append("WARN %s: stale since %s" % (name, stale))
    return out


def selftest():
    good = ("---\ntype: finding\ndate: 2026-01-02\nby: Ana\nsources: [^a]\nverified: Ben\nstale_after: 2027-01-01\n---\n"
            "Rent rose 4% [^a].\n**What would kill it:** a lease showing otherwise.\n\n[^a]: lease.pdf p2\n")
    bad = "---\ntype: finding\ndate: 2026-01-02\nby:\nsources: [^a] [^b]\nverified:\nstale_after: 2026-02-01\n---\nRent rose [^a].\n"
    errors = []
    if lint("good", good, "2026-06-01"):
        errors.append("good note flagged: %r" % lint("good", good, "2026-06-01"))
    got = lint("bad", bad, "2026-06-01")
    if sum(x.startswith("FAULT") for x in got) != 3 or sum(x.startswith("WARN") for x in got) != 2:
        errors.append("bad note: %r" % got)
    print("\n".join(errors) if errors else "selftest: ok")
    return 1 if errors else 0


def main(args):
    if args == ["--selftest"]:
        return selftest()
    today = datetime.date.today().isoformat()
    if "--today" in args:
        k = args.index("--today")
        today = args[k + 1]
        args = args[:k] + args[k + 2:]
    if not args:
        print(__doc__)
        return 2
    found = []
    for path in args:
        found += lint(path, open(path, encoding="utf-8").read(), today)
    print("\n".join(found) if found else "no faults")
    return 1 if any(x.startswith("FAULT") for x in found) else 0


if __name__ == "__main__":
    if {"-h", "--help"} & set(sys.argv[1:]):
        sys.exit(print(__doc__))
    try:
        sys.exit(main(sys.argv[1:]))
    except OSError as e:
        sys.exit(f"provenance: {e.strerror}: {e.filename}\nusage: python3 -I provenance.py note.md [more.md ...] [--today YYYY-MM-DD]")
