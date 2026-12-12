---
name: derived-claim-inherits-weakest
description: Assigns a strategy claim the weakest grade among its inputs. Use this whenever a conclusion about an edge stacks several measurements of different strength.
---

# derived-claim-inherits-weakest

1. Write the claim and every input claim in CLAIMS.json with deps.
2. Run `python ../protocol-kit/scripts/pk.py grade CLAIMS.json`.
3. Read the effective grade and which S3 input drags it.
4. Report the headline with that effective grade, not the best input's grade.

Parents: signal-nulls (honest verdict per signal) x statistician (name the estimand) x GRADES

Status: Method using protocol-kit's commands; not yet tested on this project.
