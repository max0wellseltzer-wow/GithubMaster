# Finding-to-piece table

| finding | source | became |
|---|---|---|
| Run only the tests a change could reach | Author A | `loadout/kits/test/lift/lift.changed/changed_tests.py` - the selector |
| Card index built from the code graph | Author B | `loadout/kits/find/fractal/fractal.base/fractal.py` - the card build |
| Mark a ticket as taken | Author D | `loadout/skills/vault/wayfinder-ticket/ticket_claim.py` - the claim |
| Gate that blocks a merge on failed checks | Author E | `loadout/kits/old/gate.py` - the merge gate |

## Left, and why

- Canary rollout: left, it needs the owner's yes.
