"""deck cachewarm: do sessions on one repo start on a warm prompt cache? Measured from transcripts (S33)

    deck cachewarm [TRANSCRIPT_OR_DIR ...] [--days N] [--json]   costs nothing; it only reads"""
from deck.base import args
from deck.see import cachewarm

USAGE = "[TRANSCRIPT_OR_DIR ...] [--days N] [--json]"
JOB = "more"
TOOL = None
EXAMPLES = [(["/nonexistent-dir"], "no transcripts")]


def run(a: list, as_json: bool) -> int:
    days = float(args.flag(a, "--days", "14"))
    d = cachewarm.report([x for x in a if not x.startswith("--")] or None, days)
    if as_json:
        args.out_json(d)
    else:
        print(cachewarm.text(d))
    return 0
