---
name: prove
kind: play
does: Prove one item works by a real run: a want only that item could make appear.
in: goal, last
out: proofs.md
cost: 3
---
Goal: {goal}. Round {round}. The item: {last}.

Find a want only this item can make appear: an output, a refusal, a file, a line in a log that nothing else
would produce. Run it for real (a real session, a real repo, real input), not its selftest alone. Watch for that
want. Append to {dir}/proofs.md: the item, the command, the want, and seen or not seen (the output that shows it).
A worked case: 145 pieces that had never run each got a real-session case whose want only the piece could make.
