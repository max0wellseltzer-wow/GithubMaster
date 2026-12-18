---
name: page-check
description: "Checks an uploaded landing page or HTML/Markdown draft before launch: placeholders, localhost links, missing title, description, og:image, favicon, then reads it as a stranger. Use when the user says 'ready to ship', 'check my page', 'landing page review', 'before I publish', or uploads an .html or .md page."
---

# Page check

Last step before a link goes to people; people skip it or do it by eye.

## 1. Run the script (uploaded .html or .md)
`python3 scripts/page_check.py PAGE.html`
- FAIL: placeholder text (lorem ipsum, TODO, TBD, "your headline here"), links to localhost or 127.0.0.1, no title.
- WARN: no meta description, viewport, og:title, og:image (link preview), favicon, lang; images without alt; not exactly one h1.
- Prints the first 80 words a stranger sees and whether an action word (buy, start, join, book...) is among them.
Exit 1 means fix before shipping. For Markdown it checks placeholders, localhost links and a top heading; meta tags need the final HTML. Pasted inline with no sandbox: check the same list by eye.

## 2. Read it as a stranger
The builder knows the product; a visitor knows nothing. From the page text alone answer:
- What is it? One short headline (about 12 words or fewer).
- What do I do? One clear action within the first screen.
- Why believe it? A number, a quote, a review or a name they can check.
- Can everyone use it? Alt text on images, a title, a description.
Quote the text you rely on. If an answer is not on the page, that is a finding.

## 3. Trace each section to the main action
For every section ask: does it lead the visitor to the one main action? Name the sections that do not. Before adding anything, answer the four questions for people: who is it for, what do they get, why now, what do they do next. Hold the one thing the page is for; name scope creep when a section serves a different goal.

## Report
Fails first, then warnings, then the stranger answers, then sections to cut or merge. End with a verdict line: ready, or not ready and the first three fixes.
