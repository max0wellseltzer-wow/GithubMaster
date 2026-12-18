---
name: readme-writer
description: "Writes or fixes a README by asking who reads it first, then using the template and section list for the project type. Use when the user says 'write a README', 'improve my README', 'document this project', 'my README is stale', or pastes a project and wants docs."
---

# README writer

A README answers the questions its reader will have. Always ask first: who will read this, and what do they need to know?

## 1. Task
Ask which: creating (no README yet), adding a section, updating stale content, or reviewing for accuracy.

## 2. Questions (ask only what is missing, in one message)
- Creating: project type, the problem in one sentence, the quickest path to "it works", anything to highlight.
- Adding: what to document, where it goes in the existing structure, who needs it most.
- Updating or reviewing: read the current README, compare with the real files the user pasted (package file, main script), list stale sections, propose specific edits. Refresh the "Last reviewed" date if there is one.

## 3. Pick the type; do not default to open source
| Type | Reader | Key sections |
|---|---|---|
| Open source | contributors, users | install, usage, contributing, license |
| Personal | future you, portfolio viewers | what it does, tech stack, what you learned |
| Internal | teammates, new hires | setup, architecture, runbooks |
| Config folder | future you, confused | what is here, why, how to extend, gotchas |

## 4. Sections by type (Yes / optional / no)
| Section | OSS | Personal | Internal | Config |
|---|---|---|---|---|
| Name + description (what and why, 1-2 sentences) | yes | yes | yes | yes |
| Badges | yes | opt | no | no |
| Installation | yes | yes | yes | no |
| Usage with an example | yes | yes | yes | brief |
| What is here | no | no | no | yes |
| How to extend | no | no | opt | yes |
| Contributing | yes | opt | yes | no |
| License | yes | opt | no | no |
| Architecture | opt | no | yes | no |
| Gotchas | opt | opt | yes | yes |
| Last reviewed | no | no | opt | yes |

Every README needs at least a self-explanatory name, a what-and-why description, and usage.

## 5. Five common mistakes
1. No install steps: never assume setup is obvious.
2. No examples: show, do not only tell.
3. Wall of text: use headers, tables, lists.
4. Stale content: add a "last reviewed" date.
5. Generic tone: write for this audience.

## 6. Finish
Give the README as one block the user can copy. Then ask once: "Anything else to highlight or include that I might have missed?" Do not invent commands, versions or badges the user did not give you; mark gaps as TODO for them to fill.

Adapted from GithubMaster crafting-effective-readmes.
