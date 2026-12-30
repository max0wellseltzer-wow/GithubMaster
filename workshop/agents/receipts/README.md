# Receipts

One JSON file per agent, written by `agentsGHM.py launch` when the session ends: status (DONE, CAPPED, STOPPED, FAILED,
NOTHING TO DO), each target's value before and after, model and bench cost, turns, stop reason and the session id.
A copy is kept in the GHM data folder (agents/). weeklyGHM reads this folder for the owner's page. Never edit by hand.
