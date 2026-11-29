---
name: cant-tell-budget
description: Track the share of CANT-TELL verdicts as a measure of how checkable a rule is. Use this whenever many graders answer CANT-TELL on the same rule.
---

# cant-tell-budget

1. Count CANT-TELL per rule from RESULTS.csv with a short Python script.
2. List rules where it exceeds half of the verdicts.
3. For each, write what evidence would make the rule gradeable, such as a log line or file path.
4. Send that list to Max as a finding about the rule, not about the subject.

Parents: johari-sort (known versus unverifiable) x pinhole (small peeks at a share) x BLIND CALIBRATION

Status: Method only: not yet tested on this project.
