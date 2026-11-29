"""Replay: re-run the measurement behind a claim the brain holds, and say whether the claim survives.

Mechanism 1 of brain/ideas/2026-11-05_breeding-the-brain.md, tried once on its first subject: the "measured, not
inferred" chain claims in plans/research/BRIEF_section7_2026-11-05.md section 7.5-7.6 (copied into BRIEF_FINDINGS
section 5 and AGENT_WAVES.md). Each claim names the file and the exact text it lives in, the value it states, and a
function that measures the same thing again from the repo. Verdicts:

  SAME     the measurement gives the stated value
  DRIFTED  the value grew since it was written (a count of a growing file): the claim was true when made
  SHRANK   the value is SMALLER than stated, on a file that is append-only: this copy is behind the one measured,
           or lines were removed. Either is worth knowing; neither is the claim being false when made
  WRONG    the measurement contradicts what the claim means, not only its number
  MOVED    the quoted text is no longer in the source file, so the claim cannot be located

Reads only. Standard library only. Streams the chains one line at a time (the largest line is 1.7 MB).
Run:  python replay.py [--root PATH]      python replay.py --selftest
"""
import argparse
import json
import statistics
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SEC7 = "plans/research/BRIEF_section7_2026-11-05.md"
FIND = "plans/research/BRIEF_FINDINGS_2026-11-05.md"
WAVES = "AGENT_WAVES.md"
HEX = 64  # characters in one sha256 hex digest


def chain(root, name):
    return root / "shared" / (name + ".chain.jsonl")


def lines_of(path):
    with open(path, "rb") as f:
        return sum(1 for _ in f)


def registry_stats(root):
    """One pass over the registry: line lengths, and the decomposition of its largest line."""
    lens, big, big_len = [], None, -1
    with open(chain(root, "registry"), encoding="utf8") as f:
        for raw in f:
            s = raw.rstrip("\n")
            lens.append(len(s))
            if len(s) > big_len:
                big, big_len = s, len(s)
    lens.sort()
    b = json.loads(big)["body"]
    sha = b.get("output_sha256", {})
    outs = b.get("outputs", [])
    key_chars = sum(len(json.dumps(k)) for k in sha)
    return {
        "lines": len(lens),
        "mb": round(chain(root, "registry").stat().st_size / 2 ** 20, 1),  # MiB: wc/du style
        "median": int(statistics.median(lens)),
        "p90": lens[int(0.9 * (len(lens) - 1))],
        "max": big_len,
        "field_output_sha256": len(json.dumps(sha)),
        "field_outputs": len(json.dumps(outs)),
        "n_outputs": len(outs),
        "outputs_all_paths": all(isinstance(o, str) and ("\\" in o or "/" in o) and len(o) < 400 for o in outs),
        "hex_chars": HEX * len(sha),
        "key_chars": key_chars,
        "path_copies": sum(1 for f in ("outputs", "output_sha256", "output_lines") if f in b),
        "path_chars_all_copies": sum(len(json.dumps(p)) for p in outs) * sum(
            1 for f in ("outputs", "output_sha256", "output_lines") if f in b),
    }


def claims(root):
    """(source, quoted text, what it says, stated value, measured value, verdict rule)."""
    r = registry_stats(root)
    out = []
    table = {"registry": 3519, "writer": 805, "bus": 301, "fascination": 139, "packets": 88, "anchors": 19,
             "cadence": 18, "readbacks": 16, "mutation": 11, "layout_seals": 4, "certificates": 3,
             "env_baseline": 1, "organism": 1, "signing_keys": 1, "agent_actions": 0, "capability": 0, "drift": 0}
    for name, n in table.items():
        quote = "`%s` | %s |" % (name, format(n, ","))
        if n == 0:
            quote = "**`%s`** | **0** |" % name
        out.append((SEC7, quote, "%s chain lines" % name, n, lines_of(chain(root, name)), "count"))
    out += [
        (SEC7, "3,519 lines, 7.8 MB", "registry size in MB", 7.8, r["mb"], "count"),
        (SEC7, "| median line | **1,842** |", "registry median line, chars", 1842, r["median"], "count"),
        (SEC7, "| p90 line | 2,948 |", "registry p90 line, chars", 2948, r["p90"], "count"),
        (SEC7, "| **max line** | **1,701,111** |", "registry max line, chars", 1701111, r["max"], "exact"),
        (SEC7, "| `output_sha256` | **652,668** |", "largest line: output_sha256 field, chars", 652668,
         r["field_output_sha256"], "exact"),
        (SEC7, "| `outputs` | **358,500** |", "largest line: outputs field, chars", 358500, r["field_outputs"], "exact"),
        # Meaning, not number. CONTRACTS.md: outputs = "absolute paths of the files the run produced".
        (SEC7, "It stores `outputs` (358 KB of content)", "outputs is content held in the leaf", "content",
         "%d file paths, no content" % r["n_outputs"] if r["outputs_all_paths"] else "not all paths",
         "wrong_if_paths" if r["outputs_all_paths"] else "same"),
        (SEC7, "The hashes are larger than the content they commit to", "output_sha256 is mostly hash bytes",
         "hashes", "%d hex chars (%d%%), %d chars of repeated path keys" % (
             r["hex_chars"], round(100 * r["hex_chars"] / r["field_output_sha256"]), r["key_chars"]),
         "wrong_if_mostly_keys" if r["key_chars"] > r["hex_chars"] else "same"),
        (FIND, "653 KB of `output_sha256`**: the hashes are larger than the content", "same claim, copied", "hashes",
         "see the line above", "wrong_if_mostly_keys" if r["key_chars"] > r["hex_chars"] else "same"),
        (WAVES, "some `output_sha256` values are **larger than the thing they commit to**",
         "a single hash value is larger than its file", "a value > its file",
         "each value is %d hex chars; file byte sizes are not in the checkout" % HEX, "uncheckable"),
        (SEC7, "move `outputs` and\n`output_lines` to\ncontent-addressed files", "the fix moves content out of the leaf",
         "move content",
         "no content to move; the same %d paths are written %d times (%d of %d chars of the line)" % (
             r["n_outputs"], r["path_copies"], r["path_chars_all_copies"], r["max"]),
         "wrong_if_paths" if r["outputs_all_paths"] else "same"),
    ]
    return out


def located(root, src, quote):
    p = root / src
    if not p.is_file():
        return False
    text = " ".join(p.read_text(encoding="utf8", errors="replace").split())
    return " ".join(quote.split()) in text


def verdict(rule, stated, measured):
    if rule == "uncheckable":
        return "UNCHECKABLE"
    if rule.startswith("wrong_if"):
        return "WRONG"
    if rule == "same":
        return "SAME"
    if stated == measured:
        return "SAME"
    if rule != "count":
        return "WRONG"
    return "SHRANK" if measured < stated else "DRIFTED"


def run(root):
    rows = []
    for src, quote, what, stated, measured, rule in claims(root):
        v = verdict(rule, stated, measured) if located(root, src, quote) else "MOVED"
        rows.append((v, src, what, stated, measured))
    return rows


def report(rows):
    tally = {}
    for v, src, what, stated, measured in rows:
        tally[v] = tally.get(v, 0) + 1
        print("%-11s %-46s stated %-14s measured %s   [%s]" % (v, what, stated, measured, src))
    print("replayed %d claims: %s" % (len(rows), ", ".join("%s %d" % kv for kv in sorted(tally.items()))))


def selftest():
    """A tiny planted repo: one chain grew, one big line holds paths, the quotes are present."""
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "shared").mkdir()
        (root / "plans" / "research").mkdir(parents=True)
        names = ["registry", "writer", "bus", "fascination", "packets", "anchors", "cadence", "readbacks", "mutation",
                 "layout_seals", "certificates", "env_baseline", "organism", "signing_keys", "agent_actions",
                 "capability", "drift"]
        for n in names:
            (root / "shared" / (n + ".chain.jsonl")).write_text("", encoding="utf8")
        paths = ["C:\\x\\f%d.csv" % i for i in range(50)]
        body = {"outputs": paths, "output_sha256": {p: "0" * 64 for p in paths}, "output_lines": {p: 3 for p in paths}}
        (root / "shared" / "registry.chain.jsonl").write_text(
            json.dumps({"body": {"a": 1}}) + "\n" + json.dumps({"body": body}) + "\n", encoding="utf8")
        (root / "shared" / "writer.chain.jsonl").write_text("{}\n" * 806, encoding="utf8")  # grew by one
        (root / SEC7).write_text("`writer` | 805 | and It stores `outputs` (358 KB of content) and "
                                 "**`drift`** | **0** |", encoding="utf8")
        rows = {(r[2]): r[0] for r in run(root)}
        checks = [
            rows["writer chain lines"] == "DRIFTED",
            rows["drift chain lines"] == "SAME",
            rows["registry chain lines"] == "MOVED",       # quote absent; with it present it would be SHRANK
            verdict("count", 3519, 3496) == "SHRANK",
            rows["outputs is content held in the leaf"] == "WRONG",
            rows["bus chain lines"] == "MOVED",           # its quote is not in the planted source
            rows["registry max line, chars"] == "MOVED",
        ]
        print("selftest %d/%d" % (sum(checks), len(checks)))
        return all(checks)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(0 if selftest() else 1)
    report(run(a.root))
