---
name: decision-relation-skeletons
description: Strips names and numbers from entries in tv-core/progress.txt and compares what remains, to find which relations between decisions repeat. Use this whenever a new D entry resembles an old one.
---

# decision-relation-skeletons

1. Run `grep -o -i -E 'supersede[sd]?|replaces?|re-pointed|renamed|reverted|killed|hint only' tv-core/progress.txt | sort | uniq -c | sort -rn` to count relation words.
2. Pick three entries, such as D191, that share a relation word. Replace every tier name, file and number with a blank.
3. Compare the skeletons. Keep a relation only if it survives the deletion in all three.
4. Report surviving relations as short rules in the reply, not in the file.

Born from: free-play. Lens: Gentner structure mapping. Parents: decision-id-session-reconcile, progress-forces-column.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
