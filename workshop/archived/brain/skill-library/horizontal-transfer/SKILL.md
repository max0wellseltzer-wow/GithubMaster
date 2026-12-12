---
name: horizontal-transfer
description: Lift one self-contained capability (a 'gene' - a pure function plus the context keys it needs) out of one module and express it in an unrelated one, but only after a compatibility check confirms the host provides what the gene requires; an incompatible transfer is refused and names what's missing. Use this whenever Max wants to reuse a function/rule across unrelated modules or projects, port a capability sideways without a shared base class, share a guard/calc/validator between codebases, or asks "can we use the X logic from A over in B?" - and to copy specific whitelisted capabilities/config/credential fields from a donor to a recipient without clobbering, duplicating or leaking the rest ("give B the X capability from A"; bacterial conjugation). A reproduction-family skill (horizontal gene transfer); pairs with cross-breed and clone-check.
---

# horizontal-transfer

Bacteria don't only inherit genes from a parent - they pick useful ones up sideways, from unrelated cells, and express them if they can. That is the cleanest model for reuse across modules that share no lineage: package a capability as a self-describing "gene" (a pure function plus the context keys it needs), and transplant it into any host that provides those keys. The discipline is the compatibility check - a gene that needs an interface the host doesn't have is refused, loudly, rather than forced into a half-working state.

## The tool (ships with this skill)

`horizontal_transfer.py` - pure stdlib, deterministic, selftest 6/6:

```
from horizontal_transfer import make_gene, transfer
gene = make_gene("charge_spread", requires=["price", "half_spread_bps"],
                 express=lambda h: h["price"] * (1 - h["half_spread_bps"]/1e4))
transfer(gene, host_context)   # {transferred: True, result: ...} OR {transferred: False, missing: [...]}
python horizontal_transfer.py --selftest
```

- **make_gene(name, requires, express)** - a capability that declares the host keys it needs.
- **transfer(gene, host)** - expresses the gene only if the host provides every required key; otherwise refuses and names the missing ones. It never mutates the host (transfer is lateral, not destructive).

## Why the compatibility check is the whole point

Copy-pasting a function across modules is horizontal transfer with no compatibility check - and it half-works until a missing dependency bites at runtime. Making the gene *declare its requirements* turns that silent failure into an explicit, pre-flight refusal. Use it to share a cost model, a validation rule, or a calc between unrelated codebases; use clone-check afterward to prove the transplanted copy behaves identically to the source.

## Whitelisted key copy (merged from conjugation)

Host-knows-best (`transfer`: express only if the host provides what the gene REQUIRES) vs donor-knows-best (`conjugate`: copy THESE keys from A into B, safely). Four guarantees separate it from a reckless `dict.update`:

```
from conjugate import conjugate
r = conjugate(donor, recipient, plasmid_keys={"antibiotic_resistance"})
# r = {recipient (new), transferred, refused_absent, already_had}
python conjugate.py --selftest   # 6/6
```

- Only `plasmid_keys` move; the donor's other (chromosomal/core) keys never do.
- **Idempotent**: a key the recipient already has is left untouched (`already_had`).
- **Non-destructive**: donor never mutated; a key the donor lacks is named in `refused_absent`.
