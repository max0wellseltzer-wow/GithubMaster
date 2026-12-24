# shelf: rooms taken out of ghm-free in 3.2

Not shipped (`pack.py` zips only `.claude-plugin/`, `skills/` and `README.md`). Taken out because no test showed
they changed Sonnet's answers on a free account, or another shipped room or the door already does the job. Fewer
rooms keep `index.md` small and routing right.

To bring one back: `git mv apps/free-plugin/shelf/<name> apps/free-plugin/skills/ghm/rooms/<name>`, add its line to
`skills/ghm/index.md` and `skills/ghm/routes.md`, then `python -B apps/free-plugin/pack.py --selftest` and rebuild.
Best with a measurement that shows it helps (room test-a-saving, here on the shelf, says how).
