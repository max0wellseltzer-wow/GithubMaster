# docs map

Numbered by kind (Diátaxis types + decisions/plans/research/sessions). Lower number = read earlier.

| folder | kind | ask yourself |
|---|---|---|
| `10-tutorials/` | learning | "I'm new — walk me through it" |
| `20-how-to/` | doing | "how do I do X?" |
| `30-reference/` | looking up | "what is the exact fact?" |
| `40-explanation/` | understanding | "why is it this way?" |
| `50-decisions/` | PROJOWNER's rulings | "what did PROJOWNER decide?" |
| `60-plans/` | the plan | "what are we building next?" |
| `70-research/` | ideas, preregs, findings | "what have we tested?" |
| `80-sessions/` | handoffs, logs | "what happened last?" |
| `90-archive/` | superseded | "what did it used to say?" |

Every folder's README says what belongs there. No loose files in `docs/` except this one.

## Dashboard (live in Obsidian with the Dataview plugin; on GitHub these show as code)

### Open findings and untested ideas
```dataview
TABLE type, status, date FROM "docs/70-research"
WHERE status = "open" OR status = "untested"
SORT date DESC
```

### Decisions
```dataview
TABLE status, date, supersedes FROM "docs/50-decisions"
WHERE type = "decision"
SORT file.name ASC
```

### Last five handoffs
```dataview
LIST FROM "docs/80-sessions/handoffs"
SORT file.name DESC
LIMIT 5
```
