# AHE method (outside harness)

## 1. Changed-test selection
Run only the tests that a change could reach, not the whole suite.

## 2. Card index of the repo
A folder-and-group index built from the code graph, so the repo can be walked.

## 3. Ticket claim
Mark a question as taken, so two sessions do not answer it twice.

## 4. Canary rollout with auto-rollback
Send a change to 1% of traffic, widen it step by step, and roll back on an error spike.
