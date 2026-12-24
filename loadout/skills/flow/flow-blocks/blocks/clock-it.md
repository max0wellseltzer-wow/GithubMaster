---
name: clock-it
kind: check
does: Time the command, keep what it prints, and see where the time goes.
out: CLOCK.json, PROFILE.txt
skill: profile-first
run: works fast_proof clock
cost: 0
---
The runner does this one: {dir}/CLOCK.json has the times and the output every faster version must still print, {dir}/PROFILE.txt where the
time goes. A command that never prints the same twice is refused: a faster one could be a wrong one.
