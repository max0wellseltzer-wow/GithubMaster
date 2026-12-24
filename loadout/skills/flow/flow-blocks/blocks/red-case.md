---
name: red-case
kind: do
does: Write the smallest check that shows the bug, and see it fail before anything is touched.
in: goal
out: CASE.json, LOCKED.json
skill: diagnosing-bugs, tdd, prove-then-fix
gate: works red_lock case
cost: 3
---
Goal: {goal}. Last step: {last}.

Follow `diagnosing-bugs` until you can say the cause in one sentence, then `tdd`: the check comes before the fix.
Write one check that fails today because of this bug, in a file of its own (a case in the tool's own `--selftest` can follow with
the fix). It calls the real code; it does not look at how the fix will be written. Ask it for two different inputs, so that an answer typed in by hand cannot pass.
Write {dir}/CASE.json: {"command": "<runs only this check>", "files": ["<the check's file>"], "shows": "<words of the
symptom it prints>", "suite": "<the command that runs the tests that must stay green>"}. Touch nothing else yet.
The gate runs it twice. It must fail both times, the same way, showing the symptom. Then the check is locked: from here on
an edit to it turns every gate red. If the check is wrong, say so and start the flow again; do not bend it.
