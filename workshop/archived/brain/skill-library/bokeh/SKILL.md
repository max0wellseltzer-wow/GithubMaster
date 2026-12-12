---
name: bokeh
description: Blur the background by partialling every other numeric column out of a pair, then compare the raw and partial correlation and name the control that moved it most. Use this whenever Max sees two columns move together and asks whether the relation survives once the rest is held fixed. Pairs with regression-view, hac-regression and smell-test.
---

# bokeh

A FOCUS lens of the point-of-view family (engine: pov-core). Bokeh keeps one subject sharp and melts the background. Here the subject is a pair of columns (x, y) and the background is every other numeric column. x and y are each regressed by OLS on the background, and their residuals are correlated to give the partial correlation. Each control is also partialled out alone, which names the one that moved the relation most. The verdict is that the relation survives, sharpens, dissolves or flips sign.

## The tool (ships with this skill)

```
python bokeh.py --selftest
python bokeh.py <items.json|table.csv> [--opt x=sharpe --opt y=turnover] [--json]
```
```python
from bokeh import apply
v = apply(rows, x="a", y="b"); v["stats"]["raw"], v["stats"]["partial"], v["stats"]["verdict"], v["stats"]["top_control"]
```
Example: `[bokeh] (items) x vs y: r +0.71 -> partial +0.98 once 1 background column(s) blur (relation sharpens); z moved it most`

## Uses and limits

- The partial correlation is linear. It only removes the linear part of each control, so a non-linear confounder can still leak through.
- It only blurs the columns you give it. A confounder that is not in the table stays invisible.
- It needs rows >= background columns + 3. Collinear background columns are refused.
- Small samples give noisy partials and there is no significance test. Pair it with hac-regression for inference.
- Trading relations: paper-only.
