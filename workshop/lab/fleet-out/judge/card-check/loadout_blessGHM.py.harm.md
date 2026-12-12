## Would anything break if the proposed changes were applied?

**No. Nothing I checked would break.** The report only proposes one change: adding a row for `loadout/blessGHM.py` to the README tool table (`fleet-out/.../loadout_blessGHM.py.md:46-50`). The one-line card at :54 isn't put in any file, so applying it changes nothing. The other findings (deny.unused vs `UNUSED`, the docstring wording) are reported problems, not edits.

### What reads README.md, and how the new row fares

The checkup reads README.md in several checks (`workshop/bench/checkupGHM.py:512-514`). I tested the proposed row against each one:

| Check | What it requires | The proposed row |
|---|---|---|
| `tables()` (`checkupGHM.py:414-433`) | Every row has the same number of unescaped `\|` as the header, with backtick spans removed first (:427) | Header `\| Tool \| What it does \|` has 3 pipes (`README.md:96`). The row has 3 pipes and none inside its text. **Passes** |
| `readme()` (`checkupGHM.py:283-292`) | Every backticked name with a `/` under `loadout/` exists | `loadout/blessGHM.py` exists (I read it). `--apply` and `--selftest` have no `/`. **Passes** |
| `paths()` / `named()` (`checkupGHM.py:361-388`) | Backticked words with `/` exist | Only `loadout/blessGHM.py`, which exists. The `.claude/...` paths in the row are not in backticks, and `.claude/` is in ELSEWHERE anyway (:342). **Passes** |
| `kinds()` (`checkupGHM.py:273-280`) | Matches `` ^\| `(\w+)/` \| `` (folders only) | The row ends in `.py`, not `/`, so this check ignores it. **No effect** |
| `retired()` (`checkupGHM.py:391-411`) | Backticked names must not be renamed or deleted | `blessGHM.py` is on disk, so it is "live" (:395-398). **Passes.** I did NOT CHECK the git history itself |

- `ghmGHM.py` packages `README.md` (`loadout/ghmGHM.py:64`). In the 80 lines I read, it doesn't parse the README table. Its later lines are NOT CHECKED.
- README says ghm is "a door into every tool below" (`README.md:98`). ghm has no `bless` command (`ghmGHM.py:7-26`). That claim is already false for tools already in the table, such as mergeGHM, renameGHM and distillGHM, so the new row doesn't make it any less true.

### Does the row match the code?
- "12 … ON, KEPT-ON, KEPT-OFF, HEALTH": correct (`loadout/blessGHM.py:85-124`).
- "`--apply` applies the 9 that have an apply step": correct. caps.kept, gate.envsafe and meter.right pass `None` (:112, :121, :123), and `apply` skips them (:134).
- "exit 1 if any missing": correct (:181).
- "writes .claude/settings.json, .claude/rules/lean.md, refreshes .claude/hooks copies": correct (:56, :99, :69-71).
- "removes twin hooks": the docstring (:14) supports it. What `dupes_hooks.fix` actually does is NOT CHECKED.

### Small risk
The report says only "Add one there" (:46). It doesn't say where in the table. The row has to go inside the table block, which runs through `README.md:110`. If it went after the blank line at :111, `tables()` would report "a table row stands outside a table" (`checkupGHM.py:428-429`). Putting it right after :110 is safe.

VERDICT: 4 keep
