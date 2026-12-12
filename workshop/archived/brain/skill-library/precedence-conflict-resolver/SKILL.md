---
name: precedence-conflict-resolver
description: Resolve a conflict between two instructions by precedence of commitments, behaviour then method. Use this whenever two protocol lines disagree.
---

# precedence-conflict-resolver

1. Quote the two conflicting lines with file and line number.
2. Classify each as commitment, behaviour or method.
3. Apply precedence: commitments, then behaviour, then method; gates beat steering.
4. Report the winner and tell Max rather than editing either file.

Parents: negotiation-table (positions and fallback) x ratchet (one-way acceptance) x LOADOUT precedence

Status: Method only: not yet tested on this project.
