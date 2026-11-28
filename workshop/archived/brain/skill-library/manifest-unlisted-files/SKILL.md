---
name: manifest-unlisted-files
description: Compare files that exist under brain/ with the paths the sleep manifest lists, in both directions. Use this whenever the brain has grown and someone claims the manifest covers it.
---

# manifest-unlisted-files

1. Build the manifest path list from column 1 of brain/_sleep/manifest.tsv, skipping the header line.
2. Build the disk list with `find brain -type f | sort`, since git ls-files is not on the allowed list.
3. Print files only on disk with `awk -F'\t' 'NR==FNR{if($0!~/^#/)m[$1]=1;next} !($0 in m)' brain/_sleep/manifest.tsv <(find brain -type f | sort)`. Print rows only in the manifest with `awk -F'\t' 'NR==FNR{d[$0]=1;next} !/^#/&&!($1 in d){print $1}' <(find brain -type f) brain/_sleep/manifest.tsv`.
4. Report both counts and five examples each. Unlisted may be intended.

Born from: round-one. Lens: pilot. Parents: brain-context-claim-check, permission-rot.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 0, 1). Not yet run on real work.

Tested: its commands were run after repair, status PASS. Job not re-judged since.
