# Autotrade (autotrade3 package): what GithubMaster holds of it, and its clinic finding, 2026-12-13
GithubMaster keeps a hidden grade for the long task, which runs against a copy of Autotrade:
workshop/vaults/wayfinder/first-whole-preset/long-task/hidden_test_momentum.py imports autotrade3 and tests.conftest.

## pharmacist (run on GithubMaster): imports no manifest declares
autotrade3 and tests: they exist only in Autotrade's checkout, never in GithubMaster. Not a defect of Autotrade; a
fixture GithubMaster carries. Settled 2026-12-13: the pharmacist keeps hidden graders aside (hidden_test_*.py, hidden/), so this is no longer a finding.
When Autotrade is worked on again: the test runs from Autotrade's root (tests/conftest.py's make_bars must still exist).
