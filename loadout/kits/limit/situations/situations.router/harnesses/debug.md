HARNESS debug (something is broken):
1. Get the exact error first: run the one failing command or test, read its last lines. Do not read whole files; read the lines the traceback names.
2. One cause at a time: say the guess in one line, check it with one command. Wrong guess: next one, not a wider search.
3. Fix the cause, not the symptom. Smallest diff. No refactor, no cleanup, no new features.
4. Prove it: rerun only the failing test, then the suite once. Never skip, delete or loosen a test to get green.
5. Report: cause (one line), fix (file:line), proof (command + pass).
