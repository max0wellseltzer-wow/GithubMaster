---
type: working
date: 2026-12-18T20:56:31Z
generated: { by: claude-code, at: 2026-12-18T20:56:31Z }
verified:
sources:
stale_after: 
---
# law.edge live; untwin, bench folds, native read_once fixed (PR 456 merged)

2026-12-18, PR 456 merged into master at 47d030e4: (1) loadout/checks/law/law.edge: PostToolUse slot in GHM's switchboard; an edit removing a CONSTITUTION.md holder name is sent back naming the article; first edit of a holder per session gets one line; --why <file>. checkupGHM loads articles/holds from it. (2) doctor untwin() reads through_board(): it had never removed settings.local.json twins of switchboard slots. (3) benchGHM.carried FOLDED_INTO: graph_fresh's start hook folded into graph_map is not 'drops'; full/max proven again; stack deck row kept (deck not installed in cloud). (4) native find.cpp read_once: realpath key, kept text, difflib SequenceMatcher port for the 3-line diff (a shortcut disagreed with difflib in fuzz). Merged on local proofs (verify, parity, fuzz) before PR CI ran: master kept moving. Windows native build is unchecked until master CI runs. Not benched: law.edge's saving.
