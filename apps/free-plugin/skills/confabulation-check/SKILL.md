---
name: confabulation-check
description: "Finds because/so/due-to explanations in a text and flags each one that has no linked evidence such as a number, file name, link, test name or witnessing phrase. Use when the user pastes an explanation of why something failed or a result moved and says 'is this explanation backed up', 'check this reasoning', 'is this just a story', or 'find the unsupported claims'."
---

# Confabulation check

People and models produce fluent reasons after the fact. This skill finds every explanation marker (because, due to, caused by, thanks to, so, therefore, hence, that's why, as a result, the reason is) and grades each:

- **SUPPORTED**: the cause clause carries evidence (a number, a path or file name, a URL, a named test, a commit, a line reference, a quote, or a witness such as "the log shows", "measured", "reproduced").
- **EFFECT-ONLY**: evidence describes what happened, but nothing backs why.
- **UNSUPPORTED**: no evidence anywhere near it. These are the confabulation risk.

## Run it (text in the chat, or an uploaded file)

Script in `scripts/confabulation_check.py`, stdlib only. In the code sandbox:

```
python3 scripts/confabulation_check.py notes.txt        # a file path
python3 scripts/confabulation_check.py - < notes.txt    # stdin
python3 scripts/confabulation_check.py --selftest
```

Example output line: `UNSUPPORTED: 'The job failed' <- 'because' <- 'the VPN dropped' (no number, path, test, link or witness anywhere near it)`

With no sandbox, apply the same grading by hand to the pasted text.

## Limits

- Evidence is detected by form, not checked. An invented number still counts as SUPPORTED, so spot-check the cited evidence afterwards.
- One marker per sentence (the first found). A non-number witness in the next sentence also supports a "because".

After the run, list the UNSUPPORTED and EFFECT-ONLY items and say what evidence would back each.
