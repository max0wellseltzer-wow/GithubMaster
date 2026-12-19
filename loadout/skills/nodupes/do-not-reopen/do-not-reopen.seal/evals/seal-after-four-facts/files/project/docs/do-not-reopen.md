# Do not reopen (this repo)

Each sealed section gives its status, why it was closed, and the object that would make a reopening legal.

## 1. Regex parser for the config files

**Status:** Retired.

**Reason for sealing:** 2026-11-02 benchmark: 41 of 300 config files failed to parse; the YAML parser had 0 failures.

**Legal reopening requires:** a published grammar for the config format that a parser can be tested against.

## 2. Importer batch-size tuning

**Status:** Failed.

**Reason for sealing:** 2026-10-15 run: batch sizes 500 to 5000 moved p95 by under 40 ms on the old runner.

**Legal reopening requires:** a measured p95 above 2 s on the new runner, with that runner's trace attached.
