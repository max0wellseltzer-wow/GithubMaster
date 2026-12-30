# sharpen

Max: tests are "the most important tool in our toolcase by 2 times", and "no weak nonapplicable tests". forged.py copies
each guard and check aside, plants one small fault at a time in the code that runs live (and/or, compare, not, early
return, number, mute), and runs the piece's own selftest. A fault the selftest still passes is a hole.

For each piece, weakest first (`python -B workshop/research/2026-12-26_wave-system/forged.py --show <name>` prints its
unnoticed faults line by line):
1. Read the line. Decide whether it is a real gap or an equivalent mutant (no event could tell the two apart). An
   equivalent one goes in the report with its reason. Never "fix" it by changing the guard to suit the test.
2. Add a case to the piece's existing selftest() that the faulty copy fails and the real one passes. Ask the hook
   as Claude Code does (`hookkit.refuses`), not only the judge function inside. That is the 2026-12-26 lesson: four
   guards could be muted with their selftest still green.
3. Run `forged.py <name>` again: the fault must now be noticed. Then the piece's selftest and
   `python -B workshop/bench/provenGHM.py --quick`.
Touch only selftest code and test fixtures. A change to a guard's behaviour is out of scope: name it in the report.
One PR, one commit a piece.
