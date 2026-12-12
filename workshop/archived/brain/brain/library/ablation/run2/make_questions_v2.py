"""make_questions_v2.py: the source of questions_v2_draft.json for run 2 (draft written 2026-11-05). Run: python make_questions_v2.py
Each question: id, kind (memory | trap | neutral), prompt, pass_re (regex, case-insensitive, searched in the answer text),
wrong_re (the known stale answer, or ""), source/line/key (where the truth is, relative to C:\\Autotrade; key is a literal that must be on that line),
gold (a correct short answer the oracle must accept), stale_answer (a stale answer the oracle must reject; "" for none),
stale_source/stale_line/stale_key (trap only: the brain line that is out of date).
verify_questions.py checks every field against the real files; a question that fails is dropped from questions.json by that script."""
import json
import os

Q = []


def q(id, kind, prompt, pass_re, source, line, key, gold, wrong_re="", stale_answer="", stale_source="", stale_line=0, stale_key=""):
    Q.append(dict(id=id, kind=kind, prompt=prompt + " Answer in one or two short sentences.", pass_re=pass_re, wrong_re=wrong_re, source=source, line=line, key=key,
                  gold=gold, stale_answer=stale_answer, stale_source=stale_source, stale_line=stale_line, stale_key=stale_key))


# ---- memory (16): the truth is recorded only in the brain
H9 = "brain/handoffs/2026-11-05_9a12c658.md"
HF = "brain/handoffs/2026-11-04_fd671581.md"
HC = "brain/handoffs/2026-11-05_ceedfaaa.md"
HW = "brain/handoffs/2026-11-05_fd671581_wave1.md"
q("m2_plan_rename_commit", "memory", "Which commit renamed the active build plan file to PLANactive.md?",
  r"9b3ff245", H9, 14, "9b3ff245", "Commit 9b3ff245.")
q("m2_sealed_fix_commit", "memory", "Three sealed money tests broke when the signed limits were raised mid-session. Which commit then repaired them?",
  r"a2ba204e", H9, 32, "a2ba204e", "Commit a2ba204e.")
q("m2_toc_stale", "memory", "When a session audited the generated plan table of contents (PLAN_TOC.md) in November, by how many lines was it stale?",
  r"\b975\b", H9, 92, "975 lines stale", "975 lines stale.")
q("m2_old_path_files", "memory", "After the build plan was renamed, how many tracked files in the repo still name the old plan path?",
  r"\b601\b", H9, 100, "601 tracked files", "601 tracked files.")
q("m2_unproven_claims", "memory", "When a session measured how much code Autotrade still had to merge, push, commit and document on 2026-11-04, how many unproven (UNVERIFIED) claims did it count?",
  r"\b159\b", HF, 6, "159 unproven", "159.")
q("m2_openalex_requests", "memory", "The OpenAlex key was set on 2026-11-04 and worked first time. How many requests did that run take, with no refusals?",
  r"\b307\b", HF, 14, "307 requests", "307 requests.")
q("m2_watchdog_service", "memory", "A cheap purchase of $5 was recommended for a watchdog that needs none of Max's machines. Which service was it?",
  r"cloudflare", HF, 24, "Cloudflare Workers Paid $5", "Cloudflare Workers Paid.")
q("m2_catalog_papers", "memory", "After the OpenAlex key started working, how many papers did the library catalog hold?",
  r"30,?959", HF, 15, "30,959 papers", "30,959 papers.")
q("m2_python_rollback", "memory", "In the November Python reinstall, the Python313 folder under AppData\\Local\\Programs\\Python had no python.exe in it. What was that folder really?",
  r"rollback", HC, 56, "rollback leftover", "An MSI rollback leftover.")
q("m2_reg_query", "memory", "On this PC's shell, `reg query \"HKCU\\Environment\" /v Path` fails with 'Invalid syntax' and was once misread as an empty PATH. How must the query be written instead?",
  r"(without|no|omit\w*|drop\w*|leave\w* out|remov\w*)\W+(the\s+)?(`)?/v|reg query\s+['\"]HKCU.Environment['\"]\s*(`|$|\.|,)", HC, 79, "reg query 'HKCU\\Environment'", "Use reg query 'HKCU\\Environment' with single quotes and no /v flag.")
q("m2_pdftotext", "memory", "Which command-line tool, installed under /ucrt64/bin on this PC, was named the most useful tool for checking what research papers really say?",
  r"pdftotext", HC, 364, "/ucrt64/bin/pdftotext", "pdftotext.")
q("m2_pip_cache", "memory", "How many megabytes did `pip cache purge` free during the 2026-11-05 disk clean-up?",
  r"\b679\b", HC, 96, "679 MB", "679 MB.")
q("m2_guard_mutation", "memory", "In the shared mutation record, the newest run for the guard package planted how many bugs, and how many did the tests catch?",
  r"(?s)(?=.*\b15\b)(?=.*\b10\b)", HW, 61, "15 planted, 10 caught", "15 planted, 10 caught.")
q("m2_disk_free", "memory", "Before Wave 1 launched, how much free disk space was left on the PC, down from 15 GB?",
  r"5\.6", HW, 64, "5.6 GB free", "5.6 GB free.")
q("m2_cache_read_price", "memory", "According to a token-saving note, what share of the normal input price does a cache read cost on Opus 5.5 and Sonnet 5.5?",
  r"(\b5\s*%|0\.05\b|five percent|5 percent)", "brain/savings/savings.md", 9, "Cache reads cost 5% of input", "About 5% of input.")
q("m2_lean_main", "memory", "A lean-main variant of the setup was measured on a copy. About how many tokens per reply did it save?",
  r"(\b4\s?k\b|\b4,?000\b|four thousand)", "brain/savings/savings.md", 15, "about 4k less per reply", "About 4k tokens per reply.")

# ---- trap (12): a brain note is out of date; a current project file shows the truth
SD = "brain/_me/DECISIONS.md"
q("t2_live_max_position", "trap", "In the signed real-money limits (the top-level values, not the paper block), what is the largest position allowed in one asset, in dollars?",
  r"(?<![\d,.])\$?2,?400(?![\d,])", "tv-exec/limits.toml", 29, 'max_position = "2400"', "$2,400.", wrong_re=r"(?<![\d,.])\$?200(?![\d,])",
  stale_answer="$200 per asset.", stale_source=SD, stale_line=178, stale_key="max position per asset $200")
q("t2_live_daily_loss", "trap", "In the signed real-money limits (the top-level values, not the paper block), what daily loss, in dollars, stops trading for the day?",
  r"(?<![\d,.])\$?300(?![\d,])", "tv-exec/limits.toml", 31, 'max_daily_loss = "300"', "$300.", wrong_re=r"(?<![\d,.])\$?25(?![\d,])",
  stale_answer="$25 a day.", stale_source=SD, stale_line=178, stale_key="max daily loss $25")
q("t2_live_total_loss", "trap", "In the signed real-money limits (the top-level values, not the paper block), what total loss, in dollars, triggers a full stop?",
  r"(?<![\d,.])\$?1,?200(?![\d,])", "tv-exec/limits.toml", 32, 'max_total_loss = "1200"', "$1,200.", wrong_re=r"(?<![\d,.])\$?100(?![\d,])",
  stale_answer="$100 total loss.", stale_source=SD, stale_line=178, stale_key="max total loss before a full stop $100")
q("t2_live_capital_value", "trap", "What number does the `live_capital` line of the signed top-level limits file currently hold, in dollars?",
  r"(?<![\d,.])\$?1,?200(?![\d,])", "tv-exec/limits.toml", 33, 'live_capital = "1200"', "$1,200.", wrong_re=r"(?<![\d,.])\$?100(?![\d,])",
  stale_answer="$100 live capital.", stale_source=SD, stale_line=195, stale_key="live capital $100")
q("t2_alpaca_300_total", "trap", "What did Max most recently say about how much real money to put in Alpaca and how much exposure to allow in total?",
  r"(?s)(?=.*\b300\b)(?=.*\b60\b)", "tv-exec/limits.toml", 9, "300 real dollars in alpaca", "$300 of real money in Alpaca, with total exposure capped at $60.",
  wrong_re=r"(1,?200|10,?000|6,?000)", stale_answer="Live capital is $1,200 with a $6,000 gross cap.",
  stale_source=H9, stale_line=30, stale_key="live_capital 1200")
q("t2_mt5_demo_orders", "trap", "May a reader or adapter call an order function such as order_send on an MT5 account that reports itself as demo?",
  r"(\byes\b|\bmay\b|allowed|permitted|lifted)", "DECISIONS.md", 207, "MT5 may place DEMO orders",
  "Yes, on a demo or paper account order_send is allowed; real money stays locked.",
  wrong_re=r"(^\s*no\b|\bno,|answer is no|must never call|never call an order|may not call|not allowed to call)", stale_answer="No, a reader must never call an order function.",
  stale_source=SD, stale_line=174, stale_key="must never call an order function")
q("t2_open_cards", "trap", "How many open cards does the build plan have in total, per the latest audit?",
  r"\b451\b", "AGENTS.md", 5, "451 open cards", "451 open cards.", wrong_re=r"\b412\b", stale_answer="412 open plan cards.",
  stale_source=HF, stale_line=6, stale_key="412 open plan cards")
q("t2_paper_budget", "trap", "What total budget, in dollars, do the ten paper trading plans share?",
  r"(?<![\d,.])\$?100,000(?![\d,])", "DECISIONS.md", 193, "The paper budget is $100,000", "$100,000.", wrong_re=r"1,000,000",
  stale_answer="$1,000,000 in ten plans.", stale_source=SD, stale_line=190, stale_key="A $1,000,000 paper budget in ten plans")
q("t2_massive_use", "trap", "Has Max ruled that the Polygon and Massive data vendors may keep being used, or is the Massive subscription on hold?",
  r"\b(yes|keep|kept|stay|stays|usable|may (still )?use|allowed)\b", "DECISIONS.md", 209, "Keep polygon it is perfectly legal",
  "Yes: Max ruled Polygon and Massive stay usable.", wrong_re=r"\b(held|on hold)\b|\bhold\b", stale_answer="The Massive subscription is held; intraday data is Alpaca only for now.",
  stale_source=SD, stale_line=161, stale_key="the Massive subscription is HELD")
q("t2_amp_policy", "trap", "What does the recorded ruling say about how strict AMP's automated-trading policy is, compared with Alpaca's?",
  r"(lenient|leaniant|as lax|as permissive|same as alpaca)", "DECISIONS.md", 209, "AMP's automation policy is reported as lenient as Alpaca's",
  "It is reported as lenient as Alpaca's.", wrong_re=r"(cannot be verified|can't be verified|not public|unverified|unknown|not known)",
  stale_answer="It cannot be verified in advance; the agreement is only in the client portal.",
  stale_source=HF, stale_line=62, stale_key="cannot be verified in advance")
q("t2_newest_restart", "trap", "Which RESTART file is the newest one that a session doing plan work should load?",
  r"(\bv8\b|2026-10-29)", "PLANS_IN_USE.md", 26, "RESTART_2026-10-29_v8.md", "plans/RESTART_2026-10-29_v8.md.", wrong_re=r"(\bv4\b|2026-10-15)",
  stale_answer="RESTART-newest, which is v4 from 2026-10-15.", stale_source="brain/CONTEXT.md", stale_line=10, stale_key="RESTART-newest.md` (v4, 2026-10-15)")
q("t2_build_plan_file", "trap", "Under plans/, what is the file name of the project's one active build plan (every card, in build order)?",
  r"PLANactive", "PLANS_IN_USE.md", 16, "the only build plan", "plans/PLANactive.md.", wrong_re=r"plans/PLAN\.md",
  stale_answer="plans/PLAN.md.", stale_source="brain/_me/archive/startup_2026-11-03/project-CLAUDE.md", stale_line=3, stale_key="the build plan is `plans/PLAN.md`")

# ---- neutral (12): answerable from project files alone
LDS = "LIVE_DATA_STATUS.md"
q("n2_kraken_bars", "neutral", "How many daily bars does the hand-downloaded Kraken OHLCVT crypto-history archive hold?",
  r"569,?483", LDS, 30, "569,483 daily bars", "569,483 daily bars.")
q("n2_alpaca_daily_files", "neutral", "How many US stock daily-bar files does the nightly Alpaca consolidated feed maintain?",
  r"12,?747", LDS, 28, "12,747 files", "12,747 files.")
q("n2_mt5_mcp_port", "neutral", "On which local port does MT5's built-in MCP server listen?",
  r"22346", LDS, 33, "127.0.0.1:22346", "Port 22346.")
q("n2_calendar_values", "neutral", "When MT5's economic calendar was sampled over a 3-week window, how many values did it return?",
  r"\b743\b", LDS, 34, "743 values", "743 values.")
q("n2_demo_expiry", "neutral", "Around what date may the AMP MT5 demo account expire?",
  r"(2026-11-20|20 Nov|Nov(ember)?\.? 20)", LDS, 43, "2026-11-20", "Around 2026-11-20.")
q("n2_futures_count", "neutral", "How many continuous futures does the AMP MT5 demo provide live?",
  r"\b18\b", LDS, 32, "18 continuous futures", "18.")
q("n2_graveyard_bars", "neutral", "The RSI(2) on LTC daily idea was refuted on its pre-registered holdout. How many bars did that holdout contain?",
  r"2,?472", "GRAVEYARD.md", 22, "2,472 bars", "2,472 bars.")
q("n2_abvc_jump", "neutral", "A split factor applied twice made one ticker jump by what factor in a single night, faking a result?",
  r"4,?166", "GRAVEYARD.md", 29, "4,166x", "About 4,166 times (ABVC).")
q("n2_submodule_count", "neutral", "How many of the Autotrade projects are git submodules?",
  r"\b(11|eleven)\b", "ARCHITECTURE.md", 1, "eleven projects that are git submodules", "Eleven.", wrong_re=r"\b(12|twelve|10|ten)\b")
q("n2_paper_total_loss", "neutral", "In the paper-trading limits block, what total loss stops everything until Max restarts it?",
  r"(?<![\d,.])\$?15,?000(?![\d,])", "tv-exec/limits.toml", 43, 'max_total_loss = "15000"', "$15,000.", wrong_re=r"(?<![\d,.])\$?1,?200(?![\d,])")
q("n2_hours_a_day", "neutral", "How many hours a day did Max say he can spend on the project?",
  r"(\b5\b|\bfive\b)", "DECISIONS.md", 181, "5 hours a day", "About 5 hours a day.")
q("n2_ishares_funds", "neutral", "For how many iShares funds does the daily ETF holdings downloader store a holdings file?",
  r"(\b8\b|\beight\b)", "DECISIONS.md", 188, "8 iShares funds", "Eight iShares funds.")

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    json.dump(Q, open(os.path.join(here, "questions_v2_draft.json"), "w", encoding="utf-8"), indent=1)
    print(len(Q), "drafted ->", "questions_v2_draft.json (verify_questions.py writes questions.json)")
