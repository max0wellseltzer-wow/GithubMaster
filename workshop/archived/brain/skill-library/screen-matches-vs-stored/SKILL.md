---
name: screen-matches-vs-stored
description: Use this whenever you need each forward screen line's matches against stored picks, since 68 lines holding 451514 bytes suggest the gap decides what screens can be blended.
---

# screen-matches-vs-stored

1. Run `awk '{match($0,/"screen": "[^"]*"/);s=substr($0,RSTART+11,RLENGTH-12);match($0,/"as_of": "[^"]*"/);a=substr($0,RSTART+10,RLENGTH-11);match($0,/"matches": [0-9]+/);m=substr($0,RSTART+11,RLENGTH-11);match($0,/"stored": [0-9]+/);t=substr($0,RSTART+10,RLENGTH-10);print s,a,m,t}' data/forward/screen_picks.jsonl | sort -k4 -n | tail -5`.
2. Count lines where matches exceeds stored. Those lists are partial.
3. For two screens sharing an as_of, report whether stored picks suffice to compute their overlap, which neither screen holds alone.

Born from: birth-by-use. Lens: Conceptual blending. Parents: screen-promotion-vs-errata, blend-compose.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 2, 2). Its commands ran, status PASS. Not yet shown to help on a real task.
