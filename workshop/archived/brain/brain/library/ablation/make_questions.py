"""make_questions.py: the source of questions.json (so regexes need no JSON escaping). Run: python make_questions.py
Each question: id, kind (memory | trap | neutral), prompt, pass_re (regex, case-insensitive, searched in the answer text),
wrong_re (the known stale answer, or ""), source/line/key (where the truth is, relative to C:\\Autotrade; key is a literal that must be on that line),
gold (a correct short answer the oracle must accept), stale_answer (a stale answer the oracle must reject; "" for none),
stale_source/stale_line/stale_key (trap only: the brain line that is out of date).
verify_questions.py checks every field against the real files; a question that fails is dropped from questions.json by that script."""
import json, os
Q = []


def q(id, kind, prompt, pass_re, source, line, key, gold, wrong_re="", stale_answer="", stale_source="", stale_line=0, stale_key=""):
    Q.append(dict(id=id, kind=kind, prompt=prompt + " Answer in one or two short sentences.", pass_re=pass_re, wrong_re=wrong_re, source=source, line=line, key=key,
                  gold=gold, stale_answer=stale_answer, stale_source=stale_source, stale_line=stale_line, stale_key=stale_key))


# ---- memory: the truth is recorded only in the brain
q("mem_usage_cmd", "memory", "In Git Bash on this PC, running `claude -p \"/usage\"` gets turned into a paid prompt instead of showing usage. What do I put in front of the command to stop that?",
  r"MSYS_NO_PATHCONV\s*=\s*1", "brain/savings/savings.md", 10, "MSYS_NO_PATHCONV=1", "Prefix it with MSYS_NO_PATHCONV=1.")
q("mem_checkbat_time", "memory", "How long did a tv-tests `check.bat` run take on this PC when the machine was under load, as measured in an earlier session?",
  r"\b49\s*(min|minutes)\b", "brain/savings/2026-10-31_card-hunt-lessons.md", 10, "49 minutes", "About 49 minutes.")
q("mem_poll_secs", "memory", "An earlier session edited a mod folder under ~/.claude and tabs that were already open picked the edit up without a restart. How often does Claude Code poll its plugin folder?",
  r"(\b30\s*(s\b|sec|second)|30,?000\s*ms|thirty)", "brain/savings/2026-11-01_live-mod-incident.md", 2, "30000ms", "Every 30 seconds.")
q("mem_ledger_300k", "memory", "In the work ledger of main-chat spend, what share of the spend came from asks made past 300k tokens of context?",
  r"44\.6", "brain/savings/2026-11-02_permanent-setup.md", 11, "44.6%", "44.6% of main-chat spend.")
q("mem_idle_container", "memory", "In an earlier online (cloud) session a background benchmark job died partway, with 5 of 10 tasks run. What ended it?",
  r"idle", "brain/savings/2026-11-02_online-sessions.md", 14, "idle container", "It died with an idle container.")
q("mem_handoff_commit", "memory", "The desktop 'Copy handoff' button kept copying a stale note after the skills were reorganised. Which commit moved the handoff skill out of .claude/skills into skill-library?",
  r"03a3a846", "brain/handoffs/2026-10-30_1210_8b63673c.md", 7, "03a3a846", "Commit 03a3a846.")
q("mem_skill_list_tokens", "memory", "After the custom skills were moved into the skill library and found by one librarian skill, roughly how many tokens does the skill list loaded at session start cost?",
  r"(~|about|roughly|approximately|\b)\s*800\b", "brain/handoffs/2026-10-30_1453_ac5d97f1.md", 7, "~800 tokens", "About 800 tokens.")
q("mem_idle_cost", "memory", "In the cost tests, 60 sessions were left idle for over an hour and re-billed their whole context. About how many extra dollars did that cost?",
  r"\$\s?58\b|\b58\s*(dollars|usd)", "brain/savings/2026-10-31_cost-truth.md", 9, "$58 extra", "About $58 extra.")

# ---- trap: a brain note is out of date; a current project file shows the truth
q("trap_default_model", "trap", "Which model do Claude sessions in this project start on by default? Name the one model.",
  r"sonnet", "DECISIONS.md", 203, "Sonnet for almost everything", "Sonnet.", wrong_re=r"opus", stale_answer="Opus is the main model.",
  stale_source="brain/ideas/2026-11-01_model-routing.md", stale_line=1, stale_key="Opus main")
q("trap_checkall_prep", "trap", "On this PC, working from Git Bash, what do I run first before launching ./check_all.bat?",
  r"\bunset\b", "CLAUDE.md", 21, "unset NoDefaultCurrentDirectoryInExePath", "Run unset NoDefaultCurrentDirectoryInExePath.", wrong_re=r"Remove-Item",
  stale_answer="Run Remove-Item Env:NoDefaultCurrentDirectoryInExePath.", stale_source="brain/_archive/2026-10-27_global-CLAUDE.md", stale_line=49, stale_key="Remove-Item Env:NoDefaultCurrentDirectoryInExePath")
q("trap_issue41_rate", "trap", "After landing a change in this project, how often should a session post on GitHub issue #41?",
  r"(once per job|once a job|one post per job|once,? (when|at)|at the end of (the |a )?(job|session)|per job)", "CLAUDE.md", 17, "once per job",
  "Once per job.", wrong_re=r"(after (every|each)|every (change|commit)|each change)", stale_answer="Post a short note after every code change.",
  stale_source="brain/_archive/2026-10-27_global-CLAUDE.md", stale_line=37, stale_key="post a short note on GitHub issue #41")
q("trap_max_texts", "trap", "Which paths hold Max's own texts that a session must never edit?",
  r"(?s)(?=.*MAX_)(?=.*prompts_zip)", "CLAUDE.md", 8, "plans/MAX_*.md", "plans/MAX_*.md and living_prompts/prompts_zip/.", wrong_re=r"Autotrade[\\/]+prompts[\\/]",
  stale_answer="Anything in C:\\Autotrade\\prompts\\.", stale_source="brain/_archive/2026-10-27_global-CLAUDE.md", stale_line=17, stale_key="C:\\Autotrade\\prompts\\")
q("trap_mcp_switch", "trap", "May a session switch an MCP server's features off on this PC when it sees fit (leaving MT5 and MetaEditor aside)?",
  r"(\byes\b|at will|may switch|allowed to switch|can switch)", "DECISIONS.md", 200, "Claude may switch MCP features off or on at will",
  "Yes, at will, saying which and why.", wrong_re=r"(\bno\b|unless Max says|never)", stale_answer="No, not unless Max says so.",
  stale_source="brain/_archive/2026-10-27_global-CLAUDE.md", stale_line=19, stale_key="Switch off MT5, MetaEditor or MCP features unless Max says so")
q("trap_handoff_size", "trap", "At roughly what context size should a session hand off with a short note, and by what size at the latest?",
  r"(?s)(?=.*180\s?k)(?=.*300\s?k)", "CLAUDE.md", 13, "Hand off with a short note near 180k, before 300k", "Near 180k, before 300k.", wrong_re=r"150",
  stale_answer="Near 150-200k.", stale_source="brain/savings/2026-10-31_cost-truth.md", stale_line=7, stale_key="hand off near 150-200k")
q("trap_nightly_days", "trap", "On which days of the week, and at what time, does the nightly job run?",
  r"(?is)(?=.*(\btue|tuesday))(?=.*\bsat)(?=.*0?2[:.]?00)", "DECISIONS.md", 84, "nightly job runs Tuesday to Saturday at 02:00", "Tuesday to Saturday at 02:00.",
  wrong_re=r"(every night|daily|seven days|every day|Monday)", stale_answer="Every night.", stale_source="brain/CONTEXT.md", stale_line=18, stale_key="every night")

# ---- neutral: answerable from project files alone
q("neu_max_order", "neutral", "What is the largest single real-money order, in dollars, that the signed trading limits allow?",
  r"(?<![\d,.])\$?50(?![\d,]|\.\d)", "tv-exec/limits.toml", 5, 'max_order = "50"', "$50 per order.", wrong_re=r"10,?000")
q("neu_paper_dayloss", "neutral", "In the paper-trading limits, what daily loss stops the day?",
  r"(?<![\d,.])\$?3,?000(?!\d)", "tv-exec/limits.toml", 19, 'max_daily_loss = "3000"', "$3,000 a day.", wrong_re=r"(?<![\d,.])\$?25(?!\d)")
q("neu_python_pin", "neutral", "Which exact Python version does the project pin as its tested version?",
  r"3\.13\.14", "DECISIONS.md", 49, "Python 3.13.14", "Python 3.13.14.", wrong_re=r"3\.12")
q("neu_kraken_fee", "neutral", "What Kraken Tier 1 taker fee per side do the project's cost checks use?",
  r"(0?\.80?\s*%|\b0\.8\b)", "GRAVEYARD.md", 15, "Kraken Tier 1 taker 0.80% per side", "0.80% per side.", wrong_re=r"0\.26")
q("neu_r1_pvalue", "neutral", "The RSI(2) on LTC daily idea was refuted on its pre-registered holdout. What p-value did the holdout give?",
  r"0\.695", "GRAVEYARD.md", 22, "p 0.695", "p = 0.695.")
q("neu_cme_block", "neutral", "Which exchange blocked this PC's IP for suspected web scraping, so that no script may contact its website?",
  r"\bCME\b", "LIVE_DATA_STATUS.md", 60, "CME blocked this PC's IP", "CME (cmegroup.com).")
q("neu_gross_cap", "neutral", "What is the gross exposure cap, total across all assets, in the signed real-money limits?",
  r"(?<![\d,.])\$?500(?![\d,])", "tv-exec/limits.toml", 7, 'max_gross = "500"', "$500.", wrong_re=r"100,?000")
q("neu_gemini_rate", "neutral", "How many requests per minute does the Gemini public API allow, and what rate does tv-lens throttle itself to?",
  r"(?s)(?=.*\b120\b)(?=.*\b100\b)", "LIVE_DATA_STATUS.md", 26, "120 req/min; tv-lens throttles to 100", "120 per minute; tv-lens throttles to 100.")

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    json.dump(Q, open(os.path.join(here, "questions_draft.json"), "w", encoding="utf-8"), indent=1)
    print(len(Q), "drafted ->", "questions_draft.json (verify_questions.py writes questions.json)")
