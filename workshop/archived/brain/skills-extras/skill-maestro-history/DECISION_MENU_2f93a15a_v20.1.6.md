## 1. Run the paid behaviour test (warning 4), or skip it
- Meaning: Claude Code can test the Maestro by running two short test chats, once with the plugin and once without, but every chat is billed to your Claude account.
- You do: reply "eval skip", or reply "eval pilot" and then do it yourself: Start menu > PowerShell, type `cd C:\Autotrade\plugins\skill-maestro`, press Enter, then paste `claude plugin eval . --runs 1 --max-cost-usd 2 --no-publish -j 1 --allow-tools Bash` and press Enter. The first time, it asks whether you trust this folder; answer yes only if you do (it is your own package). `--allow-tools Bash` lets the test chats run the Maestro's Python commands as you, which means any command at all; the test stops at $2 at the latest.
- When: NOW (it is the only warning left that needs you; everything else in the list is fixed)
- Default: skip. The 136 selftest checks and the stranger install already cover what the code does; this test only checks whether Claude picks the skill on its own, and it costs money each time.

## 2. Rate the 9 runs nobody rated (unchanged from the last menu)
- Meaning: 9 past runs have no rating, and only you may rate them; the learning dials need these labels to grow.
- You do: in PowerShell (Start menu > type PowerShell > Enter), run `python C:\Users\Max\.claude\skills\skill-maestro\maestro.py rate <run> <skill> useful` (or fascinating, favourite, unused, wrong) for any pick you remember. The runs are 8822ced229, 9f9fea71e5, 8a6998e36b, d8db0b937d, ab96a4ae32, 605a4622ff, 57535bcfb5, 738ec468ea and 25ee1b06ef.
- When: LATER (whenever you have ten minutes; it needs your memory of those runs)
- Default: rate the ones you remember and skip the rest.

Reply now: "eval skip"
