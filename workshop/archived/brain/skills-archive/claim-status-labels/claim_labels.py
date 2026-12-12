"""claim_labels - every research output row must carry an access label and a status, and the status must not
outrun the evidence (backs the claim-status-labels skill).

Rows come from a JSONL or CSV file. Fields (names configurable with --map access=col,status=col,...):
  claim    the sentence or metric being claimed
  access   RAN | READ | ABSTRACT | RECALLED | NOT-ACCESSED   (how we touched the evidence)
  status   proved | computer-assisted | numerical | cited | conjectured   (what kind of claim it is)
  receipt  file holding the run output (needed by numerical / computer-assisted)
  source   what is cited (needed by cited)
  proof    where the proof is (needed by proved)
Problems per row:
  UNLABELED        access or status missing
  BAD-LABEL        a value outside the vocabularies above
  NO-RECEIPT       numerical/computer-assisted without receipt, or receipt file not found under --base
  NOT-RUN          numerical/computer-assisted but access is not RAN
  CITED-UNREAD     cited but access is RECALLED or NOT-ACCESSED
  NO-SOURCE        cited without source
  NO-PROOF         proved without proof
  OVERSTATED       the claim text says proves/proven/confirms/established/shows that while status is conjectured,
                   or says "proved" while status is numerical
Exit 0 when every row is clean, 1 otherwise.

    python claim_labels.py results/spine_claims.jsonl --base REPO_ROOT
    python claim_labels.py table.csv --map status=grade,access=how
    python claim_labels.py --selftest
"""
from __future__ import annotations

import csv
import json
import re
import sys
import tempfile
from pathlib import Path

ACCESS = {"RAN", "READ", "ABSTRACT", "RECALLED", "NOT-ACCESSED"}
STATUS = {"proved", "computer-assisted", "numerical", "cited", "conjectured"}
STRONG = re.compile(r"\b(proves?|proven|confirm(?:s|ed)?|establish(?:es|ed)|shows? that|demonstrates?)\b", re.I)
PROVED_WORD = re.compile(r"\b(proves?|proven|proved)\b", re.I)


def load(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".csv":
        return list(csv.DictReader(text.splitlines()))
    return [json.loads(ln) for ln in text.splitlines() if ln.strip()]


def lint_row(row: dict, base: Path, m: dict) -> list[str]:
    g = lambda k: str(row.get(m.get(k, k)) or "").strip()  # noqa: E731
    access, status, claim = g("access").upper(), g("status").lower(), g("claim")
    probs = []
    if not access or not status:
        return ["UNLABELED"]
    if access not in ACCESS or status not in STATUS:
        return [f"BAD-LABEL({access}/{status})"]
    if status in ("numerical", "computer-assisted"):
        rec = g("receipt")
        if not rec or not (base / rec).is_file():
            probs.append("NO-RECEIPT")
        if access != "RAN":
            probs.append("NOT-RUN")
    if status == "cited":
        if access in ("RECALLED", "NOT-ACCESSED"):
            probs.append("CITED-UNREAD")
        if not g("source"):
            probs.append("NO-SOURCE")
    if status == "proved" and not g("proof"):
        probs.append("NO-PROOF")
    if (status == "conjectured" and STRONG.search(claim)) or (status == "numerical" and PROVED_WORD.search(claim)):
        probs.append("OVERSTATED")
    return probs


def lint(rows: list[dict], base: Path, m: dict | None = None) -> list[tuple[int, list[str]]]:
    return [(i, p) for i, r in enumerate(rows, 1) if (p := lint_row(r, base, m or {}))]


def _selftest() -> bool:
    ok = True

    def t(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        (base / "r.txt").write_text("sharpe = 0.8", encoding="utf-8")
        L = lambda **kw: lint_row(kw, base, {})  # noqa: E731
        t("clean numerical row", L(claim="sharpe 0.8", access="RAN", status="numerical", receipt="r.txt") == [])
        t("missing status -> UNLABELED", L(claim="x", access="RAN") == ["UNLABELED"])
        t("unknown status -> BAD-LABEL", L(claim="x", access="RAN", status="likely")[0].startswith("BAD-LABEL"))
        t("numerical without receipt file -> NO-RECEIPT",
          L(claim="x", access="RAN", status="numerical", receipt="gone.txt") == ["NO-RECEIPT"])
        t("numerical but only recalled -> NOT-RUN",
          "NOT-RUN" in L(claim="x", access="RECALLED", status="numerical", receipt="r.txt"))
        t("cited from memory -> CITED-UNREAD",
          L(claim="x", access="RECALLED", status="cited", source="Hansen 2011") == ["CITED-UNREAD"])
        t("cited without source -> NO-SOURCE", L(claim="x", access="READ", status="cited") == ["NO-SOURCE"])
        t("proved without proof -> NO-PROOF", L(claim="x", access="READ", status="proved") == ["NO-PROOF"])
        t("conjecture worded as proof -> OVERSTATED",
          L(claim="this confirms the edge", access="READ", status="conjectured") == ["OVERSTATED"])
        t("plain conjecture is fine", L(claim="the edge may persist", access="RECALLED", status="conjectured") == [])
        t("numerical claim saying proven -> OVERSTATED",
          "OVERSTATED" in L(claim="proven edge", access="RAN", status="numerical", receipt="r.txt"))
        p = base / "c.csv"
        p.write_text("text,how,grade,receipt\nedge 0.1,ran,numerical,r.txt\nedge 0.2,ran,numerical,\n", encoding="utf-8")
        res = lint(load(p), base, {"claim": "text", "access": "how", "status": "grade"})
        t("CSV with --map, lowercase access accepted, row 2 flagged", res == [(2, ["NO-RECEIPT"])])
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    path = Path(argv[0])
    base = Path(argv[argv.index("--base") + 1]) if "--base" in argv else path.parent
    m = {}
    if "--map" in argv:
        m = dict(kv.split("=", 1) for kv in argv[argv.index("--map") + 1].split(","))
    rows = load(path)
    res = lint(rows, base, m)
    for i, probs in res:
        claim = str(rows[i - 1].get(m.get("claim", "claim"), ""))[:70]
        print(f"row {i:<5} {','.join(probs):<30} {claim}")
    print(f"{len(rows) - len(res)}/{len(rows)} rows clean")
    return 1 if res else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    sys.exit(main(sys.argv[1:]))
