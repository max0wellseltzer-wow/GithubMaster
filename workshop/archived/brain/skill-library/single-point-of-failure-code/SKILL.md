---
name: single-point-of-failure-code
description: Find the one assumption that all of a module's tests share and stress it numerically. Use this whenever many tests pass for a module whose inputs come from one fixture.
---

# single-point-of-failure-code

1. List the fixtures and helpers the module's tests import.
2. Find the one all of them use.
3. Change it by a small and a large amount and rerun the tests.
4. Report whether the tests still pass, and cite whether anyone has measured that assumption in the real world.

Parents: keystone-find (load-bearing node) x swiss-cheese (what escapes all gates) x P3

Status: Method only: not yet tested on this project.
