---
name: cursor-width-census
description: Use this whenever a bus cursor such as data/bus/cursors/reactions.json is trusted. It holds only n and a head hash, so this lists each cursor's n and head length to show what the small container cannot say.
---

# cursor-width-census

1. Run `python -c "import json,glob;[print(f,j.get('n'),len(str(j.get('head')))) for f in sorted(glob.glob('data/bus/cursors/*.json')) for j in [json.load(open(f))]]"`.
2. Check reactions.json shows n 161 and a 64 character head.
3. Note what the 86 byte file omits, such as a time or the log it points at, and list those as gaps to gather.
4. Report only, change no cursor.

Born from: free-play. Lens: Shevirah and tikkun. Parents: landing-inbox, chain-query.

Status: Method judged by two blind Sonnet judges (useful 1, 1; fascinating 1, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
