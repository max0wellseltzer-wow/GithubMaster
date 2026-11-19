# NUM audit of CROSS_BENCH_MISSION_2_DRAFT.md

Sources are the files beside the draft. MS = MISSION_STATE.md, F = FACTS.md. Two source files outside the folder were read directly: C:/GithubMaster/loadout/kits/plugins/plugins.lean/install.py and the TokenEconomizer plugin/config.py.

| # | draft line | number | source path:line | verdict | note |
|---|---|---|---|---|---|
| 1 | 3 | date 2026-11-17 | MS:57-58 | MATCH | |
| 2 | 4-5 | 23 files deleted | MS:355; F:49 | MATCH | |
| 3 | 13 | D01=162 | MS:205 | MATCH | derived from the recount |
| 4 | 13 | A01, D14, I02, G09 | S14.md:88-89 (mission 1 line) | MATCH | not numbers of the mission |
| 5 | 13 | C17=2 | S14.md:89 shows C17=8, D01=45 for mission 1; nothing gives 2 | NOT FOUND | |
| 6 | 13 | hooklab L1-L8, six papers | MS:62-79; READINGS.md R1-R6 | MATCH | |
| 7 | 22 | 19 parts | X6.md:32 | MATCH | |
| 8 | 22 | 0 receipted | X6.md:32 | MATCH | tag [agent X6] right |
| 9 | 22 | 7 cannot fire | X6.md:32, def at X6.md:4 | MATCH | X6 says "by nature", draft says "as configured" |
| 10 | 22 | 9 dormant | X6.md:32 | MATCH | |
| 11 | 22 | 3 do harm | X6.md:32 | MATCH | |
| 12 | 23 | prune removed tools the app names | F:40-43; MS:281-283 | MATCH | [me] right |
| 13 | 26 | 1.4% | S09.md:20 | MATCH | tag right |
| 14 | 26 | 0.38% | H07.md:32 | MATCH | tag right |
| 15 | 27-28 | 37.0% | F:73-74; MS:370 | MATCH | |
| 16 | 28 | caveman 3 to 6% | F:71-73: own 3%, recomputed 6.6% | DIFFERS | draft 3 to 6, source 3 and 6.6 |
| 17 | 28-29 | ultracave 35 to 41% | F:71-73 (35 own, 40.6) | MATCH | |
| 18 | 29-30 | tool list 0.83% | X5.md:79 | MATCH | tag right |
| 19 | 30 | skill listing 7.0% | X5.md:24; S09.md:41 | MATCH | |
| 20 | 31 | four agents crossed 162 pairs independently | SHORTLIST.md:3 says six agents, same children came back "from several of them" | DIFFERS | four agents made the 162 rows (MS:205) |
| 21 | 31 | six children | SHORTLIST.md and draft section 4 list A-G, seven | DIFFERS | G is "not a saver" |
| 22 | 31 | 162 pairs | MS:205; script | MATCH | |
| 23 | 35 | 4.3 times | GATE1.txt:7; script 1.641/0.384 = 4.27 | MATCH | arithmetic right |
| 24 | 39 | install.py:10-12 | read on disk, lines 10-11 hold the rule, 12 continues | MATCH | [me] right |
| 25 | 47 | 1,263 messages | GATE1.txt:1 | MATCH | |
| 26 | 47 | predicted 0.22-0.30, CJK >= 0.8 | MS:243,245 | MATCH | |
| 27 | 47 | 0.363 | GATE1.txt:2 | MATCH | |
| 28 | 47 | CJK about 1.64, 3 messages | GATE1.txt:7; MS:244 | MATCH | |
| 29 | 48 | 4,199 hook records | MS:176 | MATCH | |
| 30 | 48 | 577 runs | MS:176 | MATCH | |
| 31 | 48 | 4,772 s | MS:176 (4,772.4) | MATCH | |
| 32 | 48 | mean 8.3 s | MS:177 (8,271 ms) | MATCH | |
| 33 | 48 | 2,750 bytes | MS:178 | MATCH | |
| 34 | 48 | caveman 30 runs, 1,063 s | MS:178 | MATCH | |
| 35 | 49 | 101 names | F:40; H09.md:77 | MATCH | |
| 36 | 49 | identical copy in worktree | H09.md:79 | MATCH | |
| 37 | 50 | 19 events | MS:258 | MATCH | |
| 38 | 50 | 693,512 tokens | MS:258 | MATCH | |
| 39 | 50 | $1.04 | MS:258 ($1.0419) | MATCH | |
| 40 | 50 | 1,158,074,579 | H08.md:86 | MATCH | |
| 41 | 50 | 0.06% | script 693,512/1,158,074,579 = 0.0599% | MATCH | arithmetic right |
| 42 | 51 | 162 rows, counts agree | MS:205 | MATCH | |
| 43 | 53 | 8.1 s | MS:180 (8,086 ms) | MATCH | |
| 44 | 54 | 383 ms | MS:71; F:113 | MATCH | |
| 45 | 56 | K1 8.7 s | K1.md:23 | MATCH | |
| 46 | 56 | 11,892 s | K1.md:70 | MATCH | |
| 47 | 56 | 1,304 tool calls | K1.md:23 | MATCH | |
| 48 | 59 | 0.362 per byte | GATE1.txt:2 | MATCH | |
| 49 | 59 | 2.76 bytes per token | script 1/0.362 = 2.76; MS:249 | MATCH | |
| 50 | 59-60 | about 4 bytes per token, STACKS.md | MS:249-250 (STACKS.md not in folder) | MATCH | only second-hand |
| 51 | 61 | 31% undercount | script 1 - 2.76/4 = 31.0% | MATCH | arithmetic right |
| 52 | 65-71 | section 3 table: all 4 row sums and all 8 column sums | script over X1-X4 rows: 35/49/46/32 = 162; PROPOSED 44, OBSERVED 11, EXECUTED 2, STERILE 34, DEPRESSION 19, DECLINED 4, no child 48 | MATCH | each row adds to its Rows cell; every cell equals the script |
| 53 | 67-70 | 28 per-agent cells | X1.md:61-62; MS:118-121; script | MATCH | |
| 54 | 81 | config.py:167 | read on disk | MATCH | [me] right |
| 55 | 81 | four worktrees | O02.md:89 | MATCH | tag right |
| 56 | 81 | 10-12 KB | K1.md:45-46 (11,884 B; 9,795 B) | MATCH | approximate |
| 57 | 82 | 19 unused | K2.md:49 | MATCH | |
| 58 | 82 | 3.3 KB | K2.md:49-50 (3,316 B) | MATCH | |
| 59 | 82 | 33,379 | K2.md:17 | MATCH | |
| 60 | 82 | 12.8% | K2.md:17 | MATCH | |
| 61 | 82 | 28.2% | H12.md:44 | MATCH | |
| 62 | 83 | about 60 imports | S02.md:135 | MATCH | |
| 63 | 84 | 1,385 bytes | K2.md:63 | MATCH | |
| 64 | 84 | 3 fit, 5 do not | K2.md:86 | MATCH | |
| 65 | 86 | 37 of 50 | K2.md:153 | MATCH | |
| 66 | 86 | 7,944 bytes | D3.md:88 | MATCH | |
| 67 | 86 | 0.04% | MS:173 only; D3.md lacks it; 7,944 / 20.35 MB = 0.039% | MATCH | number reproduces |
| 68 | 89 | 174 session records | H02.md:54 | MATCH | |
| 69 | 89 | cavecrew 3 invocations | F:80 | MATCH | |
| 70 | 89 | compress 0 invocations | F:86-87 | MATCH | |
| 71 | 99 | 2 sessions, 10 prompts, or 5 sessions | config.py:163-165 | MATCH | |
| 72 | 99 | config.py:162-166 | read on disk | MATCH | |
| 73 | 101-103 | 23 files; 12 to 13 secret-named | MS:338-344 | MATCH | [me] right |
| 74 | 107 | 90 characters | O01.md:89 | MATCH | tag right |
| 75 | 109 | 9.4k to 10.2k | S02.md:136; F:48 | MATCH | |
| 76 | 109 | 3 timed out at 180 s | S02.md:138 | MATCH | |
| 77 | 112 | 277 vs 229 | MS:318-320 | MATCH | |
| 78 | 113 | 23 MB, 1.02% | H04.md:7,20 | MATCH | tag right |
| 79 | 114 | 4 of 23 invoked, 1,479 transcripts | F:84-87; H06.md:7 | MATCH | |
| 80 | 123 | 101 applied in main checkout | MS:40 | MATCH | |
| 81 | 125 | 670 bytes, 7 commands; old 1,310 | H12.md:46; MS:44-46 | MATCH | |
| 82 | 127 | 385 bytes | F:69 | MATCH | |
| 83 | 129 | 28.2% vs 12.8% | H12.md:44; K2.md:17 | MATCH | |
| 84 | 130 | 0.22-0.30 vs 0.363 | MS:243 | MATCH | |
| 85 | 131 | 23 vs two | MS:338-340 | MATCH | |
| 86 | 139 | 10 prompts | F:70 | MATCH | |
| 87 | 142 | 44 agent runs (12 haiku, 19 sonnet, 13 opus) | no tally in any source; file counts are 12 H, 13 opus, 15 S files | NOT FOUND | 12+19+13 = 44 adds up; the 4 re-runs and 1 lookup are unsourced |
| 88 | 144 | interrupted twice | MS:234, 355 | MATCH | |
| 89 | 149 | 8 built-in names | D2.md:25 | MATCH | |
| 90 | 150 | four worktree copies | O02.md:89 | MATCH | |
| 91 | 154 | about 10k tokens, 2 nudges | S02.md:136; MS:226 | MATCH | |
| 92 | 158 | $2.70 | D3.md:114 | MATCH | |
| 93 | 161 | 3.3 KB | K2.md:49 | MATCH | |

Counts: MATCH 88, DIFFERS 3, NOT FOUND 2, WRONG TAG 0, ARITHMETIC WRONG 0. Total 93.

All stated arithmetic is right: 1.641/0.384 = 4.27; 693,512/1,158,074,579 = 0.0599%; 1 - 2.76/4 = 31%; section 3 sums.
No tag points to the wrong origin. Lines tagged [me] on disk (install.py, config.py) were read directly.
