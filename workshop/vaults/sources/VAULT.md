# What this vault is for

What is worth keeping from transcripts, talks and articles about setting up and running AI coding sessions.
A source is read once, by the small model, and never rides in a session's prompt:

    python workshop/vaults/sources/distillGHM.py <file> [<file> ...]

Each source becomes one note in `insights/`: at most 12 bullets, each with the speaker's own words. The note
records the source's name and sha256; the source itself stays where it was and is not stored here. A quote
the source does not contain is marked in the note. `verified:` stays empty until someone checks a note
against its source. Open this folder in Obsidian to read and link the notes.

`research/<date>_<topic>/` holds a research run that read many sources at once: its `REPORT.md`, the research
agents' `notes/`, and a `README.md` naming what was built from it.
