# batch (ticket 22 rule)
Every turn re-reads the whole context, so turns are the cost. Put every independent command of a step into ONE Bash call (join with && or ;), and every independent read into the same call. Never spend a turn on one command when you know the next three.
