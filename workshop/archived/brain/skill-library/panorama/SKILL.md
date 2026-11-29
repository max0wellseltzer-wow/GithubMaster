---
name: panorama
description: Stitch adjacent windows of a series or paragraphs of a text into one wide view and score the seams where neighbours fail to join. Use this whenever Max pastes several chunks, logs or windows and asks whether they read as one piece. Pairs with changepoint, gestalt and riffle-check.
---

# panorama

A SCALE lens of the point-of-view family (engine: pov-core). A panorama is stitched from frames, and the stitching only shows at the seams. For a series, the lens cuts the data into windows of `w` bars and scores each join. The step across the join is measured against the steps inside the windows as a robust z (median / MAD), alongside the shift in window means; a join at or above `z` is a seam, such as a splice of two data sources or a missing day. For a text, it uses paragraphs (or pairs of sentences) as the frames, scores each join as 1 - Jaccard overlap of content words, and flags joins that carry no content word across.

## The tool (ships with this skill)

```
python panorama.py --selftest
python panorama.py <series.csv|notes.md> [--opt w=6 --opt z=3] [--json]
```
```python
from panorama import apply
v = apply(closes, w=20); v["stats"]["seams"]       # bar indexes of the bad joins
v = apply(open("notes.md").read()); v["stats"]["seams"]
```
Example: `[panorama] (series) 4 windows of 6 stitched: 0 of 3 joins are seams (worst at bar 6, z 0.7)`

## Uses and limits

- Series mode only tests the window boundaries you choose. A jump in the middle of a window is not a seam here; use changepoint for that.
- Text mode works on vocabulary, so a paragraph that changes topic on purpose also scores as a seam. Short paragraphs score high by chance.
- Heuristic text splitting (blank lines, `---`, sentence regex).
- Data splices in price series: paper-only.
