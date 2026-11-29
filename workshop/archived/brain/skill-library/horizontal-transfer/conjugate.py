"""conjugate - copy whitelisted capabilities from a donor to a recipient, safely (part of the horizontal-transfer skill).

Reproduction here is bacterial conjugation: a donor passes a PLASMID - a specific, portable capability - to a
recipient through a pilus, and the recipient gains it while the donor keeps its own copy. The discipline: only
whitelisted plasmid keys ever move (the donor's chromosomal/core keys stay put), the transfer is idempotent
(a recipient that already has the capability is unchanged), and it is non-destructive (the donor is never
altered). Pure stdlib.

    from conjugate import conjugate
    python conjugate.py --selftest   # 6/6; a non-whitelisted key never moves; the donor is never mutated
"""
from __future__ import annotations

import sys


def conjugate(donor: dict, recipient: dict, plasmid_keys) -> dict:
    """Transfer ONLY the plasmid keys from donor to recipient. Keys absent from the donor are refused (named);
    keys the recipient already has are left untouched (idempotent). Donor is never mutated; non-plasmid donor
    keys never transfer. Returns the new recipient plus a transfer record."""
    plasmid = set(plasmid_keys)
    rec = dict(recipient)
    transferred, refused_absent, already_had = [], [], []
    for k in sorted(plasmid):
        if k not in donor:
            refused_absent.append(k)
        elif k in rec:
            already_had.append(k)
        else:
            rec[k] = donor[k]
            transferred.append(k)
    return {"recipient": rec, "transferred": transferred,
            "refused_absent": refused_absent, "already_had": already_had}


def _selftest() -> bool:
    ok = {}
    donor = {"load": 1, "antibiotic_resistance": 2, "core": 3}
    recipient = {"own": 9}
    r = conjugate(donor, recipient, plasmid_keys={"antibiotic_resistance"})
    ok["recipient gains the plasmid capability"] = (r["recipient"].get("antibiotic_resistance") == 2)
    ok["a non-whitelisted (chromosomal) donor key does NOT transfer"] = ("core" not in r["recipient"]
                                                                          and "load" not in r["recipient"])
    ok["recipient keeps its own capabilities"] = (r["recipient"].get("own") == 9)
    ok["the donor is never mutated"] = (donor == {"load": 1, "antibiotic_resistance": 2, "core": 3})
    # idempotent: conjugating again changes nothing
    r2 = conjugate(donor, r["recipient"], plasmid_keys={"antibiotic_resistance"})
    ok["idempotent (already-present capability is untouched)"] = (r2["already_had"] == ["antibiotic_resistance"]
                                                                  and r2["transferred"] == [])
    # a plasmid key the donor lacks is refused by name
    r3 = conjugate(donor, recipient, plasmid_keys={"flagellum"})
    ok["a capability the donor lacks is refused"] = (r3["refused_absent"] == ["flagellum"])
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("conjugate is a library: from conjugate import conjugate")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
