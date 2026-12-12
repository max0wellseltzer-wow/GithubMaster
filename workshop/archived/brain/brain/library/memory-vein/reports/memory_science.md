# Memory-mechanism research for the skill plan

I ran 34 searches and 16 fetches, and created no files. One fetch (the RRF paper) hit a redirect I did not follow.

**Format:** each mechanism takes one line, because separate lines would exceed the 110-line limit.
- **Fact vs idea:** text before "Idea:" is what the sources say. Text after "Idea:" is my own proposal, and no source tests it.
- **Evidence tags:**
  - [P] primary page fetched
  - [A] primary source, but only an abstract or search excerpt seen
  - [S] secondary source

## (a) Human memory science
- **Reconsolidation:** prediction error at reactivation is necessary but not sufficient to destabilize a memory; strength and age also limit it. Idea: rewrite a note only when new evidence contradicts it, and log the trigger. [A] https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8831535/
- **Spacing gap:** the best gap between retrievals grows with how long the memory must last. Idea: set each note's review date from how long it must stay useful. [A] https://www.yorku.ca/ncepeda/publications/KWWR2019.pdf
- **Expanding vs equal schedules:** expanding gave short-term gains and equal spacing was better at two days; a related paper found no difference at one week. Idea: start with a simple fixed interval and don't build elaborate expansion. [A] https://profiles.wustl.edu/en/publications/expanding-retrieval-practice-promotes-short-term-retention-but-eq/
- **Test-potentiated study:** testing can improve the value of later study. Idea: quiz Claude from memory before it opens a project's notes, then record the misses. [S] https://applied-science-cisdev.sites.olt.ubc.ca/files/2018/06/retrieval-and-spacing.pdf
- **Prospective memory, multiprocess view:** both monitoring and cue-driven spontaneous retrieval contribute to remembering intentions. Idea: move "remember to" notes into triggers on files or commands. [A] https://profiles.wustl.edu/en/publications/strategic-and-automatic-processes-in-prospective-memory-retrieval/
- **If-then plans:** they improve performance but do not make it fully automatic; decline under heavy load remained. Idea: rewrite vague todos as "if X, then Y", and keep a sweep as backup. [A] https://profiles.wustl.edu/en/publications/implementation-intention-encoding-does-not-automatize-prospective/
- **Source monitoring:** memories are attributions made from qualities, prior knowledge, motives and context. Idea: tag each claim as observed, inferred, told-by-user or copied. [A] https://memlab.yale.edu/sites/default/files/files/2011_Johnson-etal_NebraskaChapter.pdf
- **False memory (DRM):** false recognition of related lures is explained partly as a source-monitoring failure. Idea: flag "facts" in summaries that appear in no raw log. [S] https://escholarship.org/content/qt62j5370k/qt62j5370k.pdf
- **Cryptomnesia:** people borrow others' contributions unknowingly at roughly 3-9% (secondary report); controlled attention helps. Idea: check "new" ideas against old notes and restore credit. [S] https://www.apa.org/monitor/feb02/glitch
- **Confabulation:** one account blames failure to suppress irrelevant traces; patients also took imagined events for real ones. Idea: audit handoff claims of "done" against commits and test output. [S] https://iris.unipa.it/handle/10447/62510
- **Method of loci:** six weeks of training produced large recall gains that held at four months, in a small sample. Idea: give recurring knowledge a fixed walk-through order, such as repo layout. [S] https://med.stanford.edu/news/all-news/2017/03/memorization-tool-bulks-up-brains-internal-connections.html
- **Chunking:** Cowan proposes about four chunks of central capacity, though this is disputed. Idea: limit briefings to a few grouped items; treat four as a style choice, since it is a human limit. [A] https://www.cambridge.org/core/journals/behavioral-and-brain-sciences/article/magical-number-4-in-shortterm-memory-a-reconsideration-of-mental-storage-capacity/44023F1147D4A1D44BDC0AD226838496
- **Schema-driven memory:** in rats, new associations consolidated within 48 hours when a schema already existed; the interpretation is debated. Bartlett's recall drifted toward convention [S]. Idea: file notes under an existing structure, and diff summaries for drift toward the expected story. [A] https://www.research.ed.ac.uk/en/publications/schemas-and-memory-consolidation/
- **Forgetting curve:** replicated with one subject, and not perfectly smooth; there is a probable upward jump at 24 hours. Idea: use it as a rough decay prior, never as a precise constant. [A] https://www.ncbi.nlm.nih.gov/pmc/articles/PMC4492928/

## (b) Archives and library science
- **Respect des fonds:** keep records by origin, in the units where they accumulated. Idea: never merge one project's or session's notes into another's without a link back. [A] https://dictionary.archivists.org/entry/respect-des-fonds.html
- **Original order:** keep the sequence the creator established. Idea: leave logs in place and in sequence, and reorganize only in derived views. [P] https://dictionary.archivists.org/entry/original-order.html
- **Cappon's middle path:** shelve in original order, then make it usable through indexing and description (same page). Idea: use one immutable log plus many rebuildable indexes. [P] https://dictionary.archivists.org/entry/original-order.html
- **Limits of provenance rules:** the same page notes that multi-author virtual records may need a rethink. Idea: record per-claim sources in AI-merged summaries, since file-level origin fails there. [P] https://dictionary.archivists.org/entry/original-order.html
- **Finding aid:** describes acquisition, provenance, scope, organization and an inventory. Idea: generate a finding aid per folder, stating what is here, how it got here and what is missing. [P] https://dictionary.archivists.org/entry/finding-aid.html
- **Reappraisal and deaccessioning:** identify holdings that no longer merit preservation; the practice is still contested. Idea: propose removals with reasons, and require approval. [A] https://www2.archivists.org/sites/all/files/GuidelinesForReappraisalAndDeaccessioningDRAFT_0.pdf
- **MPLP:** trades item-level effort for throughput; one case study still saw its backlog grow. Idea: process at folder level first and go item-level only on demand. [S] https://dspace.library.uvic.ca/bitstreams/559e903d-c039-445d-922c-dc1821eb3c4d/download
- **CREW/MUSTIE:** weeding criteria are Misleading, Ugly, Superseded, Trivial, Irrelevant, Elsewhere. Idea: score stale notes on these six; "Elsewhere" also catches notes duplicating the repo. [S] https://shortgrass.ca/sites/corp/media/files/managers_manual_v2/5.1_Weeding.pdf
- **PROV-O:** models Entity, Activity and Agent, with wasDerivedFrom links between entities. Idea: add a small derived-from field to summaries so any claim can be traced. [S, mirror of W3C] https://www.w3.org/blog/2012/the-prov-ontology-an-update
- **Citation distortion:** in one network of 242 papers, bias, amplification and invention turned a hypothesis into "fact" by citation alone. Idea: walk "as noted earlier" chains to the raw evidence, and mark any that end in nothing. [A] https://pubmed.ncbi.nlm.nih.gov/19622839/

## (c) Oral and sacred memory
- **Griots and jeli:** they hold genealogies and histories and recall them in performance. Idea: keep a "who decided what" lineage for each project. [S] https://www.birmingham.ac.uk/documents/college-artslaw/history/brihc/2017/african-epic-stephen-belcher.pdf
- **Performance-level cataloguing:** the Sunjata checklist labels different performances by the same jeli separately. Idea: keep each retelling of an event as a distinct version, and don't overwrite. [A] https://resolve.cambridge.org/core/journals/history-in-africa/article/checklist-of-published-versions-of-the-sunjata-epic/A920F12F7CB99377912043E2C4F6047A
- **Vedic multiple forms:** the same text is recited in several ways, which act as cross-checks. Idea: store a key fact in two forms (prose and value or path), then flag disagreement. [S] https://en.wikipedia.org/wiki/Vedic_chant
- **Krama and jata patterns:** krama recites overlapping pairs (ab, bc, cd); jata repeats pairs with a reversal. Idea: use overlapping hash windows to locate where a copied note diverged. [S] https://en.wikipedia.org/wiki/Vedic_chant
- **Songlines and place-based memory:** Kelly proposes that landscapes and monuments serve as memory spaces; this is her interpretation. Idea: attach knowledge to file paths so it surfaces on arrival. [S] https://theconversation.com/the-memory-code-how-oral-cultures-memorise-so-much-information-65649
- **Long-duration oral record:** Nunn and Reid link stories from 21 coastal sites to seas over 7,000 years ago; expected to be debated. Idea: check old claims against independent evidence, as they did with sea levels. [S] https://www.unisc.edu.au/about/unisc-news/news-archive/2015/september/research-details-ancient-memories
- **Talmud layers:** core text sits in the center, Rashi on the inner margin and Tosafot on the outer, and Tosafot comment on the earlier layers too. Idea: annotate around frozen notes, dating and attributing each layer. [S] https://hadran.org.il/terms/the-layout-of-a-talmud-page/
- **Stable pagination:** the Bomberg edition (1520-23) set a layout nearly all later editions followed, so people can point to exact spots. Idea: enforce stable note IDs so references survive reorganizing. [S] https://blog.nli.org.il/en/daf_gemara/
- **Sangiti:** one elder recites, the assembly chants it back, and acceptance fixes the text (traditional account). Idea: promote a fact to canon only after independent reviewers confirm it. [S] https://urbandharma.org/udharma/councils.html
- **Bhanaka lineages:** dedicated reciter groups preserved parts of the canon, and oral tradition continued alongside writing. Idea: give each memory area a named owner, and keep two formats running. [S] https://en.wikipedia.org/wiki/Bh%C4%81%E1%B9%87aka
- **Khipu sum cords:** some cords total other cords, and some hold sums of sums. Idea: put counts and totals in indexes so truncation or lost entries become detectable. [S] https://en.wikipedia.org/wiki/Quipu
- **Palimpsest:** multispectral imaging recovers erased text and suppresses the overwriting. Idea: mine git history for deleted notes that still explain current decisions. [S] https://www.rit.edu/news/finding-hidden-text-historical-documents
- **Monastic memoria:** Carruthers presents meditation as a craft for making thoughts through images and organized schemata. Idea: run a periodic "reread and connect" pass that produces links, not summaries. [S] https://voegelinview.com/the-craft-of-thought-meditation-rhetoric-and-the-making-of-images-400-1200/

## (d) Biological memory
All of these are analogies. Biology does not show that a skill built on them works.
- **Germinal center selection:** B cells mutate and are selected by affinity. Idea: generate variants of a lesson and keep those that succeed on real tasks. [A] https://pmc.ncbi.nlm.nih.gov/articles/PMC7812803
- **Low-affinity memory:** memory B cells may be lower affinity than germinal center cells, which sources dispute. Idea: keep some weakly supported but diverse hypotheses, labeled as such. [A] https://www.ncbi.nlm.nih.gov/pmc/articles/PMC2276022/
- **Physarum tube memory:** a nutrient imprints its location in the tube-diameter hierarchy, and the imprint persists. Idea: rank links between notes by how often they were actually traversed. [A] https://www.tum.de/en/about-tum/news/press-releases/details/36462
- **Physarum network building:** the mold formed a network resembling Tokyo's rail system. Idea: prune rarely used cross-links but keep the backbone connected. [S] https://metropolisjapan.com/mold-that-shaped-tokyo-railways/
- **FLC nucleation then spreading:** a mark builds at a small site in the cold and spreads across the locus in the warm. Idea: stage a lesson locally first, and promote it project-wide after a stable period. [A] https://pmc.ncbi.nlm.nih.gov/articles/PMC4386389
- **All-or-nothing switching:** cells switch digitally, and the silenced fraction scales with cold duration. Idea: measure a rule's confidence as the share of contexts where it has flipped. [A] https://pmc.ncbi.nlm.nih.gov/articles/PMC4386389
- **Reset each generation:** FLC is reprogrammed in the seed, so cold memory is not inherited. Idea: define what a new project must not inherit from an old one. [A] https://www.nature.com/articles/ng.3712.pdf
- **Mycorrhizal correction:** Karst et al. find popular claims outrun field evidence, with positive citation bias and unsupported claims growing. Idea: this is mainly a warning: audit whether the project's favored stories rest on evidence. [A] https://olemiss.edu/hoeksemalab/docs/Karst et al. 2023. Positive citation bias and overinterpreted results lead to misinformation on common mycorrhizal networks in forests-1.pdf
- **Jay what-where-when:** jays store content, place and time as one event, and update when a cache is emptied. Idea: require what, where and when on each episodic note, and mark it used or spent. [A] https://pmc.ncbi.nlm.nih.gov/articles/PMC1088530
- **Jay re-caching:** jays protect caches when watched and re-cache more after a dominant bird watched, by secondary report. Idea: rotate or move secrets when a log shows they were exposed. [S] https://mbscience.org/?p=559
- **Ant path integration:** ants combine a celestial compass with a stride-based pedometer. Idea: log direction and distance per session so Claude can state the way back to the last known good state. [A] https://www.staff.uni-mainz.de/cduch/Softskills_SS2013/3-4_Ants%20on%20Stilts%20Pedometers/12_ants%20on%20stilts_paper.pdf
- **Odometer needs compass:** distance information is used properly only when compass cues exist. Idea: distrust progress metrics that have no stated goal. [A] https://www.imls.uzh.ch/static/CMS_publications/wehner/literatur/pdf02/wehner20029.pdf

## (e) Computing memory
- **Write amplification:** defined as bytes written to storage versus bytes written to the database. Idea: track how many times a fact is rewritten across summaries, as a cost metric. [A] https://github.com/facebook/rocksdb/wiki/RocksDB-Tuning-Guide/1f9eb0362459b42048984f16584bbe341586be30
- **Compaction debt:** if compaction lags the write rate, space keeps growing (same guide). Idea: alert when notes grow faster than they are consolidated. [A] https://github.com/facebook/rocksdb/wiki/RocksDB-Tuning-Guide/1f9eb0362459b42048984f16584bbe341586be30
- **Bloom filters:** they cut point-lookup read cost but do not help range scans (same guide). Idea: keep a cheap "term exists somewhere" index to skip files before reading them. [A] https://github.com/facebook/rocksdb/wiki/RocksDB-Tuning-Guide/1f9eb0362459b42048984f16584bbe341586be30
- **Tombstones:** a delete is written as a timestamped marker that hides older values. Idea: mark retired facts "retired on date, because X" and don't silently delete them. [P] https://cassandra.apache.org/doc/latest/cassandra/managing/operating/compaction/tombstones.html
- **Grace period and zombies:** purging a tombstone too early lets a stale replica resurrect deleted data; the default grace is 10 days (same page). Idea: keep markers longer than the longest gap between sessions. [P] https://cassandra.apache.org/doc/latest/cassandra/managing/operating/compaction/tombstones.html
- **CRDT strong eventual consistency:** state merges are least upper bounds on a semilattice, so replicas converge. Idea: use append-only or set-style note formats that parallel sessions can merge without conflict. [A] https://www.cs.tufts.edu/~nr/cs257/archive/marc-shapiro/CRDTs_SSS-2011.pdf
- **OR-Set tags:** elements carry unique tags, and later work reduces tombstone metadata. Idea: give each note entry a unique ID, so re-adding after removal is unambiguous. [A] https://perso.lip6.fr/Marc.Shapiro/papers/replicated-data-types-Encyclopedia-DB-systems-2016-authorversion.pdf
- **Event sourcing rebuild and temporal query:** replay the log to rebuild state, or stop replay to see any past moment. Idea: answer "what did we believe on date X?" from the logs. [P, practitioner] https://martinfowler.com/eaaDev/EventSourcing.html
- **Event sourcing snapshots:** stored state speeds recovery without a full replay (same page). Idea: treat handoffs as snapshots pointing to a log position, disposable and rebuildable. [P, practitioner] https://martinfowler.com/eaaDev/EventSourcing.html
- **Replay gateways:** replays must disable external effects and reuse recorded query responses (same page). Idea: make log replay dry-run by default, so it can never re-post, re-trade or re-send. [P, practitioner] https://martinfowler.com/eaaDev/EventSourcing.html
- **Content addressing:** Git keys objects by the SHA-1 of a header plus content, so identical content shares one key. Idea: deduplicate notes by hash, and detect silent edits to "frozen" records. [P] https://git-scm.com/book/en/v2/Git-Internals-Git-Objects
- **Commit graph:** a commit stores a tree, parents, authors and a message, and parents form the history (same page). Idea: give derived notes parent pointers so each has an ancestry. [P] https://git-scm.com/book/en/v2/Git-Internals-Git-Objects
- **Belady MIN:** the offline upper bound on hit ratio; it requires knowing the future reference stream. Idea: replay past sessions to score how close the memory loading was to ideal. [A] https://arxiv.org/pdf/1503.07624
- **ARC:** self-tunes between recency and frequency and resists scans; reported 20% vs LRU's 9.19% on one benchmark. Idea: don't let a one-off bulk read promote notes into always-loaded memory. [A] https://www.usenix.org/conference/fast-03/arc-self-tuning-low-overhead-replacement-cache
- **LIRS:** evicts by inter-reference recency, reuse distance rather than recency alone. Idea: rank notes by gap between uses, so a steady monthly note outlives a one-time burst. [S] https://arxiv.org/pdf/1503.07624

## (f) Agent memory
- **MemGPT tiers:** read-only system text, working context and a FIFO queue, plus recall and archival stores. Idea: audit which project notes sit in each tier. [P] https://arxiv.org/html/2310.08560
- **Memory pressure:** a warning near 70% of the window prompts saving before eviction (example values). Idea: save decisions at a threshold, well before compaction. [P] https://arxiv.org/html/2310.08560
- **Recursive summary:** a new summary is built from the old summary plus evicted messages. Idea: check for drift across generations, since errors can compound through this loop. [P] https://arxiv.org/html/2310.08560
- **Letta blocks:** labeled, size-limited, optionally read-only and shareable; writes replace the whole value, and the last write wins. Idea: lint notes for owner, purpose and size cap, and warn on overwrite races. [P] https://docs.letta.com/guides/agents/memory-blocks
- **Letta dreaming:** background subagents review conversations and update memory, with an optional second reviewing agent. Idea: run consolidation as a scheduled job that proposes diffs. [P] https://docs.letta.com/guides/agents/architectures/sleeptime
- **Zep bi-temporal model:** separate timelines for when events occurred and when data was ingested. Idea: record both "true since" and "learned on" per fact. [A] https://arxiv.org/pdf/2501.13956.pdf
- **Graphiti invalidation:** contradicted edges get an invalid_at timestamp and history stays intact (field details from secondary pages). Idea: on contradiction, close the old fact with a date. [S] https://blog.getzep.com/beyond-static-knowledge-graphs/
- **Mem0:** extracts, consolidates and retrieves salient facts, with an optional graph variant; its gains are self-reported on LoCoMo. Idea: extract atomic facts per session into a reviewable queue. [A] https://arxiv.org/abs/2504.19413
- **Memory tool protocol:** the system prompt says view memory first, record progress and "assume interruption". Idea: lint that sessions start with a read and end with a progress write. [P] https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool
- **Multisession pattern:** an initializer sets up a progress log and checklist; features are marked complete only after end-to-end verification. Idea: reject "done" entries lacking verification evidence. [P] https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool
- **Memory safeguards:** the same docs recommend size caps, expiry of long-unaccessed files, stripping sensitive data and path validation. Idea: bundle these as a memory-hygiene audit. [P] https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool
- **Just-in-time and compaction tuning:** keep lightweight references and load on demand; tune compaction for recall first, then precision. Idea: replace pasted content in notes with pointers, and test summaries for lost decisions. [P] https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
- **Contextual retrieval:** prepend 50-100 tokens of context per chunk; failures fell from 5.7% to 2.9%, and to 1.9% with reranking. Idea: add a one-line "context header" to log chunks at indexing. [P] https://www.anthropic.com/news/contextual-retrieval
- **Reciprocal rank fusion:** score is the sum of 1/(k + rank), with k=60 fixed in a pilot study. Idea: merge keyword, path and recency rankings with no score calibration. [A] https://plg.uwaterloo.ca/~gvcormac/cormacksigir09-rrf.pdf
- **LongMemEval:** tests extraction, multi-session reasoning, temporal reasoning, knowledge updates and abstention, with session decomposition and time-aware query expansion as fixes. Idea: build a project-specific exam on these five, including "should say I don't know". [A] https://arxiv.org/abs/2410.10813

## Cross-cutting ideas (mine, untested)
1. **Shared note format first:** nearly every mechanism needs the same fields: ID, source type, derived-from, true-since, learned-on, retired-on, owner, last-used. Build this before any skills.
2. **Immutable logs, disposable views:** original order, event sourcing and content addressing all point the same way. Skills write derived views and never edit the raw record.
3. **Proposal, not deletion:** weeding, invalidation and dreaming skills should propose diffs that a person approves.
4. **Measure before scaling:** build the LongMemEval-style exam from real project history, then keep only skills that raise its score. Analogies alone are not evidence.
5. **Skill collisions:** Anthropic's guidance on tools says that if a human can't tell which to use, the agent can't either. Applied to skills, thousands of near-duplicates could hurt selection, so I would add a collision check against the existing library of about 1,220. Parameterized families would likely beat thousands of separate files.
6. **Memory as an attack surface:** text from web pages or logs could carry instructions into notes. Tag source type and treat imported text as data.
7. **Suggested first set:** claim-to-evidence audit, supersede-with-date, finding-aid generator, MUSTIE weeding proposal, and an exam harness.

## What I could not verify
- **Depth of reading:** [A] items rest on search excerpts or abstracts passed through a summarizing model. Check any number before relying on it. Only the [P] pages were fetched, and those were also model-summarized, except the memory tool docs, which came back as page text.
- **Papers not read in full:** Nader 2000, Roediger and Karpicke 2006, Cepeda 2006, Johnson et al. 1993, Dresler 2017 (press only), Tero 2010 (press only; the year is unconfirmed in the results), Nunn and Reid (press only), Bartlett 1932 (study guides only).
- **Not found:**
  - Loftus misinformation
  - Sleator-Tarjan
  - SKOS and DACS
  - honeybee waggle dance and ant learning walks
  - Talmud minority-opinion attribution
  - Rule of Benedict, ruminatio and florilegia
  - the Mem0 ADD/UPDATE/DELETE/NOOP operations
- **Weak areas:**
  - **Griots and sutra councils:** the sources are weak. Council accounts are traditional, and their dates conflict.
  - **Songlines:** I found no Aboriginal-authored source, and Kelly's model is one author's thesis. Treat these as analogies and don't present them as how those traditions work.
- **Vedic "error correction":** the phrase comes from a non-specialist presentation. Sources show cross-checking forms, not a formal error-correcting code.
- **Conflicts between sources:**
  - **LoCoMo length:** the abstract says about 9K tokens per conversation; Zep's blog says 16-26K.
  - **Jay re-caching:** secondary summaries disagree on what cues it.
  - **Karst field-study count:** press reports say 26 or 28.
  - **Memory B cell selection:** sources disagree on whether it depends on affinity.
- **Vendor claims:** Zep (94.8% vs 93.4% on DMR), Mem0 (about 26% on LoCoMo), Anthropic (39%, 84%, and the contextual retrieval figures) and Letta are all self-reported, with no independent replication found. Zep and Mem0 openly dispute each other's evaluations, and one paper reports inaccurate LoCoMo gold answers, so I would not treat any "state of the art" claim as settled.
- **Source URLs:**
  - **Possibly imprecise:** the epigenetics, germinal center and RRF links were matched from grouped search results, so a claim may sit in a sibling paper. The RRF PDF redirected and I did not follow it, so the formula rests on the search excerpt.
  - **Letta URL:** the sleep-time URL returned a page about "Dreaming" and never used the term "sleep-time agents". Current naming may differ from older posts.
  - **Mirrors and drafts:** PROV-O was seen through a W3C blog post and mirrors, not the 2013 Recommendation. The SAA reappraisal text is a draft.
