---
name: outside-in
description: View a Python module from its public functions only and list behaviour a caller cannot observe or control (side effects, hardcoded inputs, swallowed errors, unreachable privates). Use this whenever Max wants to know what a test suite of a module can never check from the outside. Pairs with hostile-caller-pass, brittle-test-audit and maintainer-eye.
---

# outside-in

A **vantage** lens that stands outside the module with only its public interface: top-level functions and public methods without a leading underscore. For each public function it lists what a caller can neither see in the return value nor steer through the arguments:

- side effects (stdout, files, network, deletes, rebinding module state, mutating an argument);
- hidden inputs (clock, unseeded randomness, env vars, hardwired paths, file reads);
- swallowed exceptions;
- returning nothing at all.

It also lists private functions that no public function reaches, which no outside test can touch.

## The tool (ships with this skill)

```
python outside_in.py <module.py> [--json]
python outside_in.py --selftest
```

```python
from outside_in import apply
v = apply(open("module.py").read(), kind="code")
```

Example finding: `main(): 3 thing(s) a caller cannot see or steer: writes to stdout; hardwired path 'x.csv'; returns nothing - only side effects show`

## Uses and limits

- It is static AST matching on call names, so `rng = random.Random(seed); rng.random()` still reads as randomness.
- Calls through imports and other modules are not followed.
- "Fully testable from outside" means nothing hidden was found, not that the tests exist.
