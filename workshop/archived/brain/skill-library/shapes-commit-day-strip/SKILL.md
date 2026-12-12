---
name: shapes-commit-day-strip
description: Draws commits per day for the tv-shapes repo as a text strip, then names what the folder never records. Use this whenever you need to know when tv-shapes checks last ran.
---

# shapes-commit-day-strip

1. Run `git -C tv-shapes log --format=%ad --date=short | sort | uniq -c | awk '{printf "%s %s ", $2, $1; for(i=0;i<$1;i++) printf "*"; print ""}'`.
2. Look at the gaps and bursts nobody asked about and compare those days with dates in tv-shapes/progress.txt.
3. tests.json and check.bat define checks, yet no file holds a dated result of running them. Confirm with `ls tv-shapes`.
4. Report the missing record as a proposed line per run (date, pass count, fail count) for Max to decide. Write nothing.

Born from: negative-space. Lens: Tukey. Parents: submodule-since-last-look, recent-writes.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
