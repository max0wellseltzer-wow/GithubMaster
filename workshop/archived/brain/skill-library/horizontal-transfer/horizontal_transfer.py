"""horizontal_transfer - move one capability (a 'gene') into an unrelated host, with a compatibility check.

Reproduction here is horizontal gene transfer: bacteria pass a useful gene (a plasmid) to an unrelated cell,
which then expresses it - no parent/child lineage, just a capability jumping sideways. For code: lift one
pure capability (a function plus the context keys it requires) out of one module and express it in another,
but only if the host actually provides the gene's required interface. An incompatible transfer is refused,
not forced. Pure stdlib.

    from horizontal_transfer import transfer, make_gene
    python horizontal_transfer.py --selftest   # 6/6; an incompatible host is refused, naming what's missing
"""
from __future__ import annotations

import sys


def make_gene(name: str, requires: list[str], express) -> dict:
    """A gene = a name, the context keys it needs to function, and how it expresses given a host context."""
    return {"name": name, "requires": list(requires), "express": express}


def transfer(gene: dict, host: dict) -> dict:
    """Try to express `gene` in `host` (a context dict). Transfers only if the host provides every required
    key; otherwise refuses and names what's missing (an incompatible transfer must fail loudly, not silently
    half-work)."""
    missing = [k for k in gene["requires"] if k not in host]
    if missing:
        return {"transferred": False, "gene": gene["name"], "missing": missing}
    return {"transferred": True, "gene": gene["name"], "result": gene["express"](host)}


def _selftest() -> bool:
    ok = {}
    # a 'cost-charge' gene that needs a price and a spread in the host's context
    cost_gene = make_gene("charge_spread", ["price", "half_spread_bps"],
                          lambda h: h["price"] * (1 - h["half_spread_bps"] / 1e4))
    host_ok = {"price": 100.0, "half_spread_bps": 10.0, "symbol": "X"}
    host_bad = {"price": 100.0, "symbol": "X"}      # missing half_spread_bps
    r = transfer(cost_gene, host_ok)
    ok["expresses in a compatible host"] = (r["transferred"] and abs(r["result"] - 99.9) < 1e-9)
    r2 = transfer(cost_gene, host_bad)
    ok["refuses an incompatible host"] = (r2["transferred"] is False)
    ok["names exactly what's missing"] = (r2["missing"] == ["half_spread_bps"])
    # a gene needing nothing transfers anywhere
    free_gene = make_gene("stamp", [], lambda h: "ok")
    ok["a no-requirement gene transfers anywhere"] = (transfer(free_gene, {})["transferred"] is True)
    # the host is not mutated by a transfer (lateral, not destructive)
    before = dict(host_ok)
    transfer(cost_gene, host_ok)
    ok["transfer does not mutate the host"] = (host_ok == before)
    ok["reports the gene name"] = (r["gene"] == "charge_spread")
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print("horizontal_transfer is a library: from horizontal_transfer import make_gene, transfer")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
