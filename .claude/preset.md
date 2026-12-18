PRESET spark-long
START: rules and parts word for word to $TMPDIR/RULES.md.
READ: line ranges, not whole files.
EACH PART: write its proving command first (red), edit, same command green.
RULE CHANGE: fix the rule in RULES.md, grep every earlier part for the old form, fix, then go on.
AFTER COMPACTION: re-read RULES.md and the goal before any edit.
CLAIMS: Claim only what a line you read or a command you ran shows. Newest correction wins.
