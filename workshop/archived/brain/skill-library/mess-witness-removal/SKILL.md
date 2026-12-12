---
name: mess-witness-removal
description: Finds the one claim in the mess note that no log survives to check, then asks which single removal beats each proposed addition. Use this whenever a fix is proposed before the cause is witnessed.
---

# mess-witness-removal

1. Run `grep -o -i -E 'reboot|PID [0-9]+|owed|stop line|cleanup|cannot tell' brain/ideas/2026-11-01_what-caused-the-mess.md | sort | uniq -c | sort -rn`.
2. Note the surprise, that a reboot and a reused PID leave no way to tell if the stop line ran.
3. For each proposed addition, write what evidence would survive a reboot.
4. Name the one thing to remove that makes the owed test unnecessary.

Born from: birth-by-use. Lens: Taleb's via negativa. Parents: purpose-log-removal-gate, backup-witness.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
