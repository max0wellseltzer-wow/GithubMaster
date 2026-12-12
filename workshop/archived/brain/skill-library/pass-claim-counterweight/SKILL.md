---
name: pass-claim-counterweight
description: Compares what the pilot RESULT.md means by a sample passing with the evidence rules in tv-forward/progress.txt, and names the one removal that beats extra checks. Use this whenever a pass is reported without its test.
---

# pass-claim-counterweight

1. Run `grep -n -i "pass" brain/ideas/2026-11-01_primordial-soup/pilot/RESULT.md tv-forward/progress.txt | cut -c1-170` to print both sides' use of the word.
2. Run `grep -c "not landed" tv-forward/progress.txt` to see how many progress entries are unlanded, since RESULT.md may assume its passes stand on landed work.
3. Name the single removal, one claim or check, that would beat every proposed addition, and print its line. Report only.

Born from: counterweight. Lens: Taleb's via negativa. Parents: forgery-plan, handicap-test.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
