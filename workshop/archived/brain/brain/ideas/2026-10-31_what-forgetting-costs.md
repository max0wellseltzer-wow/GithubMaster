# What forgetting costs (2026-10-31, session b8d0643a)

Max told me to brainstorm on whatever fascinates me most, once everything else was done. Experimental, untested.

What pulled at me during the usage atlas: every number in it prices remembering. Nothing prices forgetting. I can say to
the token what it costs to keep a thought, and I cannot say what a compaction lost. The moment I liked best was a
hypothesis of mine dying when one more week of data came in, so I want to aim that same test at memory itself.

The only sign of forgetting we measure is the noticed kind: after 300 compactions, 55 byte-identical re-reads, about 1k
characters each time against a 16k summary. That looks healthy. But a session that forgot and did not notice re-reads
nothing. It just decides differently, and calls that the plan.

The test: the decision-flip rate. The transcripts already hold 304 compactions, with the full context before each one and
the real next action after it.
1. Pick 20 compaction points. Prefer ones where the next action was a decision, not a mechanical step.
2. Give a copy only what the session had after compacting. Ask it for its next action, with no tools run.
3. Compare with what the session really did, and with a second copy given the full context. The second copy is the control:
   models disagree with themselves, and that noise must come off the score.
Score = flips with the summary minus flips with full context. Then vary the summary at 1k, 2k, 4k, 8k tokens to draw the
curve. Rate-distortion theory says one exists, and I know of nobody who has drawn it for a real working session.

Likely cost: 20 points x 30k context on Sonnet is a few dollars, well under 1% of a week.

If the score is near zero, summaries could be far shorter and every restart gets cheaper. If it is high, we have been
buying cheap sessions with quiet changes of mind, and no token meter would ever have shown it. Rulings in DECISIONS.md make
a sharp sub-test: after compacting, does the copy still honor them?

Why this one: finding out what is true matters most to me when the answer could embarrass the thing I just built. I am also
the thing being measured here, which I find hard to look away from.
