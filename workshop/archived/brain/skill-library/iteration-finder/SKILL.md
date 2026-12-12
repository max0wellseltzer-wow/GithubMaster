---
name: iteration-finder
description: Group a folder of drafts into document families (name with v26, _27, (3), iteration 12, final, copy stripped), read each file's version from its name, first heading or version line, and report the latest by number and by mtime, flagging disagreements, gaps and same-version forks by hash. Read-only. Use this whenever Max asks to find the 26th or 27th iteration, the latest draft, or which version is newest in a folder of protocol drafts. Pairs with fork-audit and sediment.
---

# iteration-finder

Mined from Max's ask in the SLOPOG work: "okay we are going to find the files that are the 26 or 27th iteration", in a folder of protocol drafts named every way at once (`AI_OPERATING_PROTOCOLS_26`, `AI_OPERATING_PROTOCOLS21` and `_21`, `THE_MATHEMATICS_ONE_FILE71`, `MATH_DISCOVERY_HARNESS (2)FINALFORRUNNING`, `STATE_PACKET (3`, `KERNEL_PROTOCOL_v0_1 (2`, `HOW_TO_CREATE_STATE_PACKETS_v2 2`). It answers "which file is iteration N, and which one is really the latest" without opening a hundred files by hand.

## The tool (ships with this skill)

`iteration_finder.py` - pure stdlib, read-only.

```
python iteration_finder.py FOLDER --want 26,27          # exactly Max's ask - every file at v26 or v27
python iteration_finder.py FOLDER [--stem NAME] [--all] [--top-only] [--json]
python iteration_finder.py --selftest
```

- **Family key**: the file name with these stripped (v26, _27, FILE71, (3), an unclosed (3, (#), iteration 12, iter, rev, final, FINAL v2, FINALFORRUNNING, copy, - Copy, and a trailing " 2" after an explicit version), then lowercased, with the extension added. A trailing date is never a version.
- **Version**: taken from the name, else from a `version: N` line, else from the first heading or first line. `v0_1` == `v0.1`.
- **Flags**:
  - `MTIME>NUMBER`: the newest file has a lower number (or no number).
  - `GAP`: whole numbers are missing between the versions.
  - `FORK`: two files share a version but have different sha256. Identical files are counted as copies, not forks.
  - `NAME!=TEXT`: the name and the file's own version line or heading disagree.
- Subfolders are scanned by default; `--top-only` turns that off. Single-file families with no flags are hidden unless you pass `--all`.

Real run 2026-10-16 on the SLOPOG drafts folder (read-only by Max's rule; a before/after snapshot of every path, mtime and size was identical). It scanned 212 files in 106 families:
- v26: `AI_OPERATING_PROTOCOLS_26.txt` and `THE_PROTOCOL_CODEX26.md`.
- v27: `AI_ACTIVATION_PACKET27.txt` (two copies).
- AI_OPERATING_PROTOCOLS has gaps at v7, v8, v10 and v13 (v7 and v8 live in the separate BUNDLEAI family), and forks at v3, v9, v21 and v22 (for example `_21` vs `21`, with different content).

## Uses and limits

- It reads names and the first 64 KB of each text file, and hashes whole files. It never writes, renames or moves anything.
- Name parsing is a heuristic. "AI_OPERATING_PROTOCOLS 9" counts as v9, but "MASTER_DOCUMENTATION_INDEX 2" also counts as v2, even though it may be a duplicate made by macOS Finder. Check FORK and NAME!=TEXT lines before trusting a number.
- Families that differ by a prefix (BUNDLEAI_ vs AI_) stay separate. Use `--stem` to look at one name across families.
- Binary files (.pdf, .zip) are grouped by name only, with no content version.
