---
name: reply-grade-tags
description: Tag each claim in a reply with S0, S1, S2, S3, OPEN or NULL, and name the weakest input behind it. Use this whenever a reply states several findings of unequal strength.
---

# reply-grade-tags

1. Write the claims in a CLAIMS.json with id, grade, deps and decider.
2. Run `pk.py grade CLAIMS.json` and read the effective grades.
3. Rewrite the reply so each claim carries its effective grade, not its stated one.
4. Remove any claim whose support is S3.

Parents: johari-sort (confidence versus evidence) x traffic-light (colour by grade) x GRADES

Status: Method using protocol-kit's commands; not yet tested on this project.
