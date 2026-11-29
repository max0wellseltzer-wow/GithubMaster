---
name: Save and unblock tests
purpose: keep
when: When results need saving to the project's memory files and a guard or gate is blocking tests that are meant to run freely.
source: saved_prompts/originals/2026-11-07_cloud-012R3CnZ_max.md#P24
blanks: MEMORY_PLACE, GUARD, SKIP_MARKER, TEST_FILE, TESTED_PART, REFERENCE_IMPL, SKILL_FINDER, SKILL_COUNT
---
# Save and unblock tests

Asks for the session's results to be saved to the project's memory files, and for a guard that blocks free-running tests to be worked around, even by turning it off if needed. Fill each {{BLANK}} before sending.

~~~~text
save our results in our {{MEMORY_PLACE}} file(s) you choose where. {{GUARD}}’s diff gate rejected my {{SKIP_MARKER}} in {{TEST_FILE}} as a skip, so I’m replacing it with a test that compares {{TESTED_PART}} against an always-present {{REFERENCE_IMPL}} and never skips. I’ll look up the skills with the {{SKILL_FINDER}} next, and only read all {{SKILL_COUNT}} if that would change how I execute.                  We need to fix the fact that my tests in {{TESTED_PART}} that are supposed to be WILD and FREE are being blocked, we may have to deactivate/delete "{{GUARD}}" at any time to accomplish this ASAP.
~~~~

## Blanks
| blank | what goes here | on 2026-11-07 it was |
|---|---|---|
| MEMORY_PLACE | the project's memory or notes folder where results are saved | brain |
| GUARD | the guard or gate that blocked the change | The guard |
| SKIP_MARKER | the test marker the guard rejected as a skip | pytest.xfail |
| TEST_FILE | the test file holding that marker | wild/tests/test_wild.py |
| TESTED_PART | the module or folder whose tests are being blocked | wild |
| REFERENCE_IMPL | the always-present reference the tests compare against | plain-Python port |
| SKILL_FINDER | the tool used to look up skills | librarian |
| SKILL_COUNT | how many skills were asked for | 50 |
