<!-- rank 26; operator symbiogenesis (L4); generation 1; parents: piece:mainpush.refuse x deck:work/flowtune.py; roots: deck:work/flowtune.py, piece:mainpush.refuse; fitness 0.2772 = novelty 0.554 x heredity 0.409 x (0.6 + density 0.462) x (1 + outcross 0.15) -->
# rene
Install the main-push guard (mainpush_refuse.py): `git push` to main or master is refused.
python <GithubMaster>/loadout/guards/mainpush/mainpush.refuse/install.py <repo>
python install.py --selftest
Copies mainpush_refuse.py and kits/hookkit.py to .claude/hooks/ and adds it as a PreToolUse hook on Bash. One
process per shell command; no tokens unless it refuses. Stacks on anything. Safe to run again.

## organelle: deck:work/flowtune.py
  """Flows that learn from the tasks made from them: which steps sessions skip, and which they add again and again.
  A flow is a fixed TOML list. Sessions working a task made from it tick some steps, leave others open at `deck done`,
  and add their own (`deck step ID TEXT`). Read over every done task of one flow, that is the flow's real shape:
  skipped  a flow step left open when the task was done, in at least `skip_share` of the tasks that had it
  added    a step not in the flow, added (same words) in at least `add_share` of the tasks and at least 2 of them
  `deck flow tune NAME` shows both with their counts; nothing is proposed below `min_tasks` done tasks.
  `deck flow tune NAME --apply` writes the proposal to DECK_HOME/flows/NAME.toml (this machine's flows win over the
  shared ones of the same name) and keeps what that file held before in DECK_HOME/flows-history/. All by code.
  def _key(text: str) -> str:
  return " ".join(re.findall(r"\w+", str(text).lower()))
  return step.get("text", "") if isinstance(step, dict) else str(step)
  def study(s: dict, name: str) -> dict:
