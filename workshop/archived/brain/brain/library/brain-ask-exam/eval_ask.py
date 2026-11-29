"""Score brain/ask.py on written questions: must find the file, or must say NOT IN THE BRAIN. Questions were written by Claude
before the first run, from notes it had read this session. Dev tunes; holdout is one look. Calls no model."""
import importlib.util as u, json, pathlib

HERE = pathlib.Path(__file__).resolve().parent
s = u.spec_from_file_location("ask", HERE.parents[1] / "ask.py")
A = u.module_from_spec(s)
s.loader.exec_module(A)
ps = A.load(True)
Q = [
 ("dev", "which token saver added 8274 tokens and was harmful", "2026-10-31_lean-experiments"),
 ("dev", "why was the Read size cap dropped", "2026-10-31_lean-experiments"),
 ("dev", "first scored seal of the nightly volume order", "CONTEXT"),
 ("dev", "fire drill gaps restarting from the brain alone", "_drills"),
 ("dev", "final touch prompt ten picks of media", "2026-10-31_final-touch-prompt"),
 ("dev", "prompt colosseum trap exam false leads edge adversary", "prompt-colosseum"),
 ("dev", "how ideas reproduce bud cross clone compost", "how-ideas-reproduce"),
 ("dev", "what did Max love about the brain setup charter", "_lineage"),
 ("dev", "sharded prompts scored worse whole task in one message", "lean-protocol"),
 ("dev", "plan meter dollars per percent of the week", "2026-10-31_lean-experiments"),
 ("holdout", "does a short work leanly brief in the system prompt help", "2026-10-31_lean-experiments"),
 ("holdout", "breeding kept playoff child definition of a pass", "prompt-colosseum"),
 ("holdout", "open tasks queue token work", "open-tasks"),
 ("holdout", "what forgetting costs", "what-forgetting-costs"),
 ("holdout", "button inspirations for the terminal mod", "button-inspirations"),
 ("holdout", "usage atlas research from anthropic", "usage-atlas"),
 ("holdout", "token board claimed session perspectives", "token-board"),
 ("holdout", "sleep replay orphans first run root", "CONTEXT"),
 ("holdout", "keep warm pings five minute cache dearer", "2026-10-31_lean-experiments"),
 ("holdout", "fire drill partly enough blocks", "_drills"),
 # blind (2026-11-07): written from two lines read in each note, paraphrased, BEFORE ask.py's length change was made
 # or run; scored once before and once after it, and never tuned on.
 ("blind", "steps the brain takes to consolidate memory replay", "consolidating-memory"),
 ("blind", "one merkle root stamped over everything sleep read", "slop-protocols-for-the-brain"),
 ("blind", "bash output cap and the effort optimizer plugin", "token-cuts"),
 ("blind", "which handoff notes were closed and replaced by a later note", "handoff-backlog"),
 ("blind", "tokens estimated as characters divided by three point five", "token-floor"),
 ("blind", "soup idea errata introduced date gap made a card", "idea-decisions"),
 ("blind", "how often handoff notes are actually read note reads", "handoff-six-rooms"),
 ("blind", "connectome dreams rhythms cells organs and bred child brains", "stranger-organs"),
 ("blind", "describe Max to a stranger who tries hard to prove trading rules wrong", "golden-record"),
 ("blind", "the same mind discussing with itself across instances weirdest idea", "council-of-instances"),
 ("blind", "prophecy score mean squared error a coin flip scores a quarter", "prophecy"),
 ("blind", "the brain could not tell when it was wrong or how fast facts go stale", "the-immune-brain"),
 ("blind", "cached bars belong to one run and a new run fetches fresh bars", "_me/DECISIONS.md"),
 ("blind", "indicators transpiled from open source pine never hand ported", "_me/DECISIONS.md"),
]
NONE = [
 ("dev", "kubernetes cluster autoscaler helm chart"),
 ("dev", "sourdough starter hydration recipe"),
 ("dev", "wimbledon tennis final score"),
 ("dev", "postgres vacuum replication lag"),
 ("holdout", "mortgage refinance rate in ohio"),
 ("holdout", "ferrari engine torque curve"),
 ("holdout", "photosynthesis chlorophyll absorption spectrum"),
 ("holdout", "swift ios storyboard constraint"),
 ("blind", "solana staking validator commission yield"),
 ("blind", "grandmother birthday cake frosting recipe"),
 ("blind", "kubernetes ingress tls certificate renewal"),
 ("blind", "baseball pitcher earned run average leaders"),
]
out = {}
for split in ("dev", "holdout", "blind"):
    found = top1 = 0
    misses = []
    for sp, q, want in Q:
        if sp == split:
            hits = A.search(q, ps)
            names = [p["f"] for _, p in hits]
            ok = any(want in n for n in names)
            found += ok
            top1 += bool(names) and want in names[0]
            if not ok:
                misses.append(q)
    refused = sum(not A.search(q, ps) for sp, q in NONE if sp == split)
    n, m = sum(x[0] == split for x in Q), sum(x[0] == split for x in NONE)
    out[split] = dict(found_top5=f"{found}/{n}", top1=f"{top1}/{n}", said_not_in_brain=f"{refused}/{m}", misses=misses)
    print(split, out[split])
print("passages", len(ps))
(HERE / "results.json").write_text(json.dumps(out, indent=1), encoding="utf8")
