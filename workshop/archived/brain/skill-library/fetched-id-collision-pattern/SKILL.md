---
name: fetched-id-collision-pattern
description: Checks whether fetched.tsv ids are unique, since 5880 data rows end at id L002057. Names the pull between re-fetching and deduplicating and gives one fixed arrangement. Use this whenever the fetched list is joined on id.
---

# fetched-id-collision-pattern

1. Run `awk -F'\t' 'NR>1{if(!($1 in n))u++;n[$1]++;r++} END{print r,"rows",u,"distinct ids"}' brain/library/fetched.tsv`.
2. If rows exceed distinct ids, list repeated ids with their file and url columns and check whether the repeats have the same bytes.
3. Check that files under texts/openalex/ with an arxiv url still map one id to one file.
4. Report the collision pattern. Do not rewrite the tsv.

Born from: birth-by-use. Lens: Alexander's pattern language. Parents: actions-fetch-age, lane-resurrection.

Status: Method judged by two blind Sonnet judges (useful 2, 2; fascinating 1, 1). Its commands ran, status PASS. Not yet shown to help on a real task.
