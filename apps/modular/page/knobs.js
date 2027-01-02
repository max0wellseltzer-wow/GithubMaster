/* Every knob says what it is. One line for each number in GHM's code: name|unit|what it sets|what turning it up does ("-": only its own self-test uses it). */
const KNT={
"claims_confess.REPEAT":["Same-rule count","sessions","How many sessions must name the same broken rule before it is reported as a pattern.","It waits for more proof before it speaks up."],
"claims_numbers.KEEP":["Numbers listed","numbers","How many unproven numbers it names when it sends Claude back.","It names more of them at once."],
"claims_numbers.POOL":["Numbers combined","numbers","How many of the last numbers Claude saw it tries to add, take away or divide, to see if a claim can be worked out from them.","It tries more of them, so fewer claims are sent back."],
"check_gate.TAIL":["Lines shown","lines","How many of the last lines of a failed check Claude gets to see.","Claude sees more of what went wrong, and reads more."],
"check_gate.LIMIT":["Tries allowed","tries","How many times Claude is sent back to fix a failing check before it may stop.","It holds on longer, up to 8. Claude Code itself lets go there."],
"dusk_dirty.SHOW":["Files named","files","How many unsaved files it names when a session ends.","The next session hears about more of them by name."],
"nap_outside.MOST":["Files named","files","How many files that changed while you were away it names.","It names more. The rest are only counted."],
"nap_outside.CAP_BYTES":["Note length","bytes","The longest its note may be.","Longer notes fit before they are cut off."],
"review_diff.MIN_LINES":["Lines till review","lines","How many new lines Claude may write before it must get them reviewed.","Bigger changes slip by without a review."],
"bigwrite_cap.LIMIT":["Biggest file","bytes","The biggest file Claude may write in one go.","Bigger files are let through."],
"breaker_trip.TRIP":["Strikes","failures","How many times the same command may fail the same way before it is refused.","Claude gets more goes at the same mistake."],
"cut_ask.MANY":["Branches looked up","branches","How many branches one delete may name and still pass unasked, when all their work is kept elsewhere. Over this it always asks you.","Bigger clean-ups go through without a question, and each takes longer to look up."],
"cut_ask.SESSIONS":["Sessions kept","sessions","How many sessions it remembers its notes for.","It remembers further back."],
"session_guard.BIG":["Biggest read","bytes","The biggest file Claude may read whole. Over this it has to read a part.","Bigger files may be read whole."],
"session_guard.CLAUDE_MD_BUDGET":["Rule book size","bytes","How long the rules file, CLAUDE.md, may get before it complains.","A longer rules file is allowed."],
"session_guard.STARTUP_BUDGET":["Start-up size","bytes","How much Claude may be given to read before you type a word.","More start-up reading is allowed before it complains."],
"session_guard.STALE_DAYS":["Note goes stale","days","How old a hand-over note may be before its text is left out.","Older notes are still shown in full."],
"loop_cycle.HELD":["Repeats allowed","times","How many times a file may have held the same content before going back to it is refused.","Claude may go in circles longer before it is stopped."],
"loop_repeat.KEEP":["Sessions kept","sessions","How many sessions and helpers it keeps track of at once.","It can follow more of them."],
"mainpush_refuse.MOST":["Biggest script","bytes","The biggest script it will open to look for a hidden push.","It looks inside bigger scripts."],
"rebuild_notice.MOST":["Refusals shown","lines","How many refusals it lists for you. Older ones are counted.","You see a longer list."],
"secrets_write.MOST":["Codes checked","pieces","How many scrambled pieces of one text it unpacks to look for a hidden key.","It checks more, and takes longer on big files."],
"fractal.LAYOUT_LOW":["Plain-file drop","","How far down the search list a file goes when nothing is known about its code.","Those files sink lower in the results."],
"fractal.STUCK":["Stuck build","seconds","How long a background map build may run before the next one takes its place.","A hung build holds the others up for longer."],
"fractal.TOP":["Lines graded","lines","How many lines of an answer count when the search grades itself.","-"],
"fractal.SMALL":["Smallest folder","files","How many files a folder needs to be listed at the start.","More small folders are left off the list."],
"fractal.KIN":["Sibling repos","repos","How many sibling repos the start card names.","More sibling repos are named."],
"graph_fresh.QUEUE":["Longest wait","seconds","How long the map waits for other heavy work before it gives up for now.","It waits longer for its turn."],
"graph_map.NAMES":["Names per file","names","How many functions it lists for each file.","The map says more, and takes more reading."],
"graph_map.COMMON":["Too common at","files","In how many files a name may appear before it is left off the map.","More everyday names stay on the map."],
"graph_repos.BIG":["Biggest map","bytes","The biggest code map it will use.","Maps of bigger projects are used too, more slowly."],
"seen_bloom.RATE":["False alarms","","How often it may wrongly think a line was seen before. 0.005 is 1 in 200.","It takes less memory and is wrong more often."],
"seen_bloom.FIRST":["First batch","lines","How many lines its first memory holds before it adds a bigger one.","It starts with a bigger memory."],
"seen_bloom.LINE":["Shortest line","characters","How long a line must be to count.","More short lines are ignored."],
"defs_map.COMMON":["Too common at","files","In how many files a name may appear before it is left off the map.","More everyday names stay on the map."],
"defs_map.BYTES_A_TOKEN":["Bytes per token","bytes","Its guess of how much text makes one token, the unit Claude reads in.","It thinks more text fits, so the map gets longer."],
"reads_hash.KEEP":["Sessions kept","sessions","How many sessions it remembers the reads of.","It remembers more of them."],
"read_once.MIN":["Smallest file","bytes","How big a file must be before a second read is swapped for one line.","Only bigger files are swapped."],
"read_outline.CAP":["Outline length","lines","The most lines an outline may have.","Outlines get more detailed."],
"read_outline.BLOCK":["Block size","bytes","How big each block is when a file has no headings to go by.","Fewer, bigger blocks."],
"read_search.MIN":["Smallest answer","bytes","How big a search answer must be before a repeat is swapped for one line.","Only bigger answers are swapped."],
"absent.SHOWN":["Misses shown","lines","How many past searches that found nothing are told to a new session.","Claude hears about more dead ends."],
"absent.DAYS":["Forget after","days","How long it remembers that something was not found.","It remembers dead ends longer."],
"again.SHARE":["How alike","","How much of two questions must match before the old answer is handed over. 1 is all of it.","Only near-identical questions count."],
"again.LEAST":["Words in common","words","How many words two questions must share.","It needs a closer match before it speaks."],
"again.SHOW":["Answers given","answers","How many old answers it hands over.","Claude gets more of them."],
"again.CUT":["Answer length","characters","How much of an old answer is passed on.","Longer answers come through whole."],
"recall_antigen.HEAD":["Command compared","characters","How much of the start of a command it compares to tell if it failed before.","Commands must match for longer to count as the same."],
"recall_focus.WORDS":["Words needed","words","How many telling words your message needs before it looks for memories.","Short messages get no memories."],
"recall_focus.AGAIN":["Not again for","messages","How many messages go by before the same memory may be given again.","Claude hears the same memory less often."],
"read_ledger.LIMIT":["Files listed","files","How many files it gives back after Claude's memory was squeezed.","Claude gets a longer list back."],
"read_ledger.KEPT_DAYS":["Forget after","days","How long an old session's list is kept.","Old lists stay around longer."],
"read_ledger.EDITS":["Edits listed","files","In its short form, how many edited files it gives back.","It lists more of them."],
"recent_files.SHOWN":["Files shown","files","How many recently touched files a new session is shown.","Claude sees more of them."],
"recent_files.MOST":["Files checked","files","How many files it looks at before it stops looking.","It searches bigger folders, more slowly."],
"recent_files.WINDOW":["Saves looked at","commits","How many of the last saves (commits) it looks through for files that keep changing.","It looks further back."],
"route_focus.CARD_MAX":["Card length","characters","The longest its tip card may be.","A card can name more files."],
"route_focus.ASK":["Guesses drawn","guesses","How many likely places it looks up before it picks which to name.","It has more to choose from."],
"route_focus.MAX_CWD":["Longest path","characters","The longest folder path it accepts.","You won't notice. No real folder is this long."],
"route_focus.MAX_TABLE":["Biggest table","bytes","The biggest table of past sessions it will read. Over this it stays silent.","It keeps working with a bigger history."],
"route_pastecap.RUN":["Matching run","lines","How many pasted lines in a row must match a file before it says so.","Only longer pastes are caught."],
"route_pastecap.LIMIT":["Biggest brief","bytes","How long a helper's instructions may be before it complains.","Longer instructions are allowed."],
"route_retrylimit.LIMIT":["Tries allowed","failures","How many failed reports a job may have before it says stop and ask.","Claude keeps trying longer."],
"route_stamp.LIMIT":["Price change","","How much the price must differ before it is mentioned. 0.2 is 20%.","Only bigger price changes are mentioned."],
"flow_mod.SHOWN":["Lessons shown","lessons","How many lessons it shows at the start.","Claude gets more of them."],
"flow_split.RELAY_CHARS":["Hand-over length","characters","How much of one block's result is passed to the next block.","The next block hears more."],
"flow_split.STALE":["Forget plan after","seconds","How old an unfinished plan may be before it is dropped. 10,800 is three hours.","Old plans stay open longer."],
"flow_split.MAX_FAILS":["Tries per block","tries","How many times a block is tried before it comes to you.","Claude keeps trying longer before it asks you."],
"guide_brace.LIMIT":["Frame length","bytes","The longest its steps may be.","Longer sets of steps fit."],
"guide_brace.NEED":["Words to match","words","How many trigger words your message must hold before it helps.","It speaks up less often."],
"guide_terms.MOST":["Words explained","words","How many words it explains for one message.","It explains more at once."],
"guide_yes.REFUSALS":["Pushbacks","times","How many times in a session it questions a quick yes.","It pushes back more often before it gives way."],
"guide_yes.SESSIONS":["Sessions kept","sessions","How many sessions it remembers its count for.","It remembers more of them."],
"protocol_style.SUBSTANTIAL":["Shortest reply","characters","How long a reply must be before its style is checked.","More short replies go unchecked."],
"layers.CAP":["Text length","bytes","How much text each start-up part may add.","Claude starts with more to read."],
"breath_commit.TURNS":["Turns to wait","turns","How many turns may pass with unsaved work before it nudges.","It nudges later."],
"save_ladder.AGAIN":["Remind every","turns","How many turns pass before it says the same thing again.","It repeats itself less."],
"save_ladder.KEEP":["Sessions kept","sessions","How many sessions it keeps track of.","It keeps track of more."],
"budget_conductor.CONTEXT_TIP":["Too long at","tokens","How long a chat gets before it suggests a fresh start. Tokens are the units Claude reads in.","It suggests a fresh start later."],
"budget_conductor.AGENT_SAVED":["Saving per helper","tokens","How much it counts as saved each time a lighter helper is used.","The meter reports bigger savings. Nothing real is saved."],
"fresh_start.CR":["Reread price","x","What rereading the chat costs, next to reading new text. 0.1 is a tenth.","It counts long chats as dearer, so the bell can ring sooner."],
"budget_meter.FLOOR":["Allowed error","x","How far off its price guess may be when it grades itself.","-"],
"budget_meter.STEP":["Speaks again after","tokens","How much longer the chat must get before it names the price again. Tokens are the units Claude reads in.","It speaks less often."],
"plan_guard.READ_HOURS":["Too old at","hours","How old a reading of your usage may be before it is ignored.","Older readings still count."],
"price_tag.MATCH":["How alike","","How much two tasks must share to be compared. 0.5 is half.","Only closer matches count, so it speaks less."],
"price_tag.LEAST":["Tasks needed","tasks","How many similar past tasks it needs before it names a price.","It needs more proof, so it speaks less."],
"price_tag.SHARED":["Words in common","words","How many words two tasks must share before they are compared.","Fewer tasks count as alike, so it speaks less."],
"price_tag.DEFAULT":["Worth a warning","tokens","How much a task must have cost before it warns you.","Only dearer tasks get a warning."],
"usage_window.HOURS":["Window length","hours","How long one usage window lasts.","It counts your usage over a longer stretch."],
"usage_window.DAYS":["Days compared","days","How many past days it looks through to find your biggest window.","It compares with a longer history."],
"usage_window.SHARE":["Warn when","","How close to your biggest window you may get before it warns. 0.8 is 80%.","It warns later."],
"usage_window.FLOOR":["Too light to judge","tokens","If your biggest window is under this, it keeps quiet: a light week says nothing about your limit.","It stays quiet for heavier weeks too."],
"cache_freeze.GRACE":["Free messages","messages","How many messages a session gets before changing its set-up files asks you first.","You can change them freely for longer."],
"cache_gap.WINDOW":["Goes cold after","seconds","How long a pause lasts before Claude's cheap memory of the chat runs out.","It speaks only after longer pauses."],
"cache_keep.FLOOR":["Chat big enough","tokens","How long a chat must be before switching models asks you first.","Only longer chats ask."],
"cache_startpack.STEADY":["Steady enough","","How often a start-up note must have been the same to go first. 0.5 is half the time.","Fewer notes count as steady."],
"cache_tail.CAP":["Note length","bytes","How much all the notes added to your message may take together.","More notes fit."],
"goal_four.WORDS":["Long message","words","How long a message must be before it checks for open questions.","Only longer messages are checked."],
"goal_line.LONGEST":["Goal length","characters","The longest goal it keeps.","Longer goals are kept whole."],
"leanp_suggest.LONG":["Longest question","characters","How long a question may be and still count as a quick lookup.","Longer questions get the hint too."],
"long_mode.SHOWN":["Answer length","characters","How much of an answer is shown. The middle is cut out.","You see more of long answers."],
"situation.PROB":["How sure","","How sure its reader must be before it picks a harness. 0.5 is half sure.","It helps less often, and guesses wrong less."],
"situation.SURE":["Clear winner by","","How far the best match must beat the second before it is used.","It helps only when the choice is clear."],
"budget_spend.MOST":["Longest line read","characters","How long a command may be before it stops looking for a paid service that is not named plainly.","It reads longer commands, a little more slowly."],
"spend_subagent.LIMIT":["Helper budget","bytes","How much helpers may send back in total before it says stop.","Helpers may send back more."],
"subagent_start.CAP":["Brief length","bytes","How much a helper is told in all.","Helpers know more, and each one costs more."],
"subagent_start.EACH":["Length per part","bytes","How much of each part a helper is told.","Each part is told in more detail."],
"subagent_start.HEADLINE":["Headline length","characters","How long the one-line version of the less important parts may be.","Those lines say more."],
"subagent_card.CARD":["Reply length","bytes","How long a helper's short reply may be when it is told to shorten it.","Helpers may say more."],
"timebox_minutes.EVERY":["Remind every","messages","How many messages pass between \"minutes left\" notes.","It reminds you less often."],
"timebox_turns.TAIL":["Looks back","bytes","How much of the end of the chat it reads to see which model is at work.","It reads more to find it."],
"nerve.MAX_GIT_CONFIG":["Biggest config","bytes","The biggest git settings file it will read.","It accepts bigger ones."],
"reflex.MAX_OUTPUT":["Longest answer","bytes","How much a command may print before it is stopped.","Longer answers come through."],
"reflex.MAX_TABLE":["Biggest list","bytes","How big the list of shortcut phrases may be.","A longer list is accepted."],
"reflex.MAX_TOKENS":["Biggest count","tokens","A usage count over this is treated as broken.","You won't notice. No real count is this high."],
"reflex.GRACE":["Extra wait","seconds","How long it waits for the last output after a command has ended.","Slow commands get more time to finish talking."],
"reflex.ASKED_NEAR":["Question near end","characters","How much of the end of Claude's last message it searches for a question to you.","It finds questions that were asked earlier."],
"antigram.THRESHOLD":["How alike","","How much a command must look like a past accident before it warns.","It warns less often."],
"antigram.TARGET_ORDINARY":["False alarm goal","commands","The goal it grades itself by: fewer than one false alarm in this many commands.","-"],
"antigram.TARGET_GIT":["Git alarm goal","commands","The goal it grades itself by for git commands.","-"],
"antigram.REAL_PARTS":["Practice size","commands","How many real commands its own practice test was built from.","-"],
"compact_keep.FILES":["Files named","files","How many unsaved files it names when the chat is squeezed.","Claude keeps more of them."],
"compact_keep.RULES":["Rulings kept","bytes","How much of your older decisions is carried over.","More of what you decided survives."],
"compact_keep.SHOWN":["Message length","characters","How much of each lost message is named in its note.","Each one is quoted for longer."],
"compact_drop.SIZE":["Worth dropping","bytes","How big an old output must be before it may be dropped.","Only bigger ones are dropped."],
"compact_drop.MARK":["Shortest name","characters","How long a name must be to count as a sign that an output was used later.","Short, common names are ignored."],
"compact_drop.RECENT":["Newest kept","outputs","How many of the newest outputs are never dropped.","More recent work is safe."],
"compact_drop.SHOWN":["Outputs listed","outputs","How many unused outputs it lists to be dropped.","More is thrown away."],
"rejected.HOURS":["Look back","hours","How far back it looks for ideas you turned down.","Older ones come back too."],
"rejected.SHOWN":["Ideas shown","ideas","How many turned-down ideas it gives back.","Claude is reminded of more."],
"rejected.SIZE":["Idea length","characters","How long each saved idea and its reason may be.","Longer reasons are kept whole."],
"rejected.ASK_AFTER":["Wait to ask","tool uses","How much Claude must have done before it asks which ideas were turned down.","Short sessions are not asked."],
"ansi_strip.MIN":["Smallest output","bytes","How big an output must be before its color codes are stripped.","Only bigger outputs are cleaned."],
"ansi_strip.SHARE":["Worth cleaning","","How much of an output must be color codes before it is cleaned. 0.05 is 5%.","Only very colorful output is cleaned."],
"briefs.BUDGET":["Start-up size","bytes","How much all the start-up notes may take together.","More notes fit before some are left out."],
"briefs.SESSIONS":["Sessions kept","sessions","How many sessions it remembers.","It remembers more of them."],
"briefs.WAIT":["Longest wait","seconds","How long one start-up note may take to arrive.","Slow notes get more time, so a start can take longer."],
"canvas_map.MOST":["Files drawn","files","How many of the busiest files are drawn on the map.","A fuller, busier picture."],
"cave_line.AFTER":["Messages first","messages","How many messages pass before Claude is told to talk short.","It starts talking short later."],
"codebook.BUDGET":["List length","tokens","How much of the word list Claude is given at the start.","It gets more of the words."],
"deep_check.BUDGET":["Time to check","seconds","How long it may keep starting new checks.","It checks for longer before it stops."],
"deep_check.MAX_FILES":["Files checked","files","How many changed files it checks closely.","It checks more, and takes longer."],
"deep_check.MAX_SEEN":["Files looked at","files","How many changed files it looks through to find ones with tests.","It looks through more of them."],
"delta_chain.COST":["Size goal","bytes","The size its own test holds its notes to.","-"],
"delta_chain.TAIL":["Last note length","bytes","How much of the last hand-over note a new session gets.","It gets more of the note."],
"error_atlas.LIMIT":["Errors kept","errors","How many kinds of error it remembers.","It remembers more old errors."],
"fractal_memory.SESSIONS":["Sessions kept","sessions","How many sessions it keeps track of.","It keeps track of more."],
"glossary.KEEP":["Terms kept","terms","How many terms get a short code.","A longer list, which Claude must also read."],
"glossary.LONG":["Shortest term","bytes","How long a piece of text must be to earn a short code.","Only longer ones get a code."],
"glossary.SPREAD":["Sessions needed","sessions","In how many sessions a term must come back.","Only lasting terms get a code."],
"glossary.TIMES":["Times needed","times","How often a term must come up in all.","Only common terms get a code."],
"haiku_line.PRICE_LINE":["Price jump at","tokens","The size where Haiku gets dearer. It only picks \"close to\" or \"over\" in the warning.","It says \"close to\" for longer."],
"handoff_census.FRESH":["Just written","seconds","How recently the hand-over note must have been written to be checked. 900 is 15 minutes.","Older notes are checked too."],
"json_skeleton.CUT":["Text kept","characters","How much of each piece of text in the data is kept.","You see more of each value."],
"json_skeleton.DEPTH":["Levels shown","levels","How many layers deep it shows the data.","It shows deeper layers."],
"json_skeleton.MIN":["Smallest output","bytes","How big the data must be before it is boiled down.","Only bigger data is boiled down."],
"json_skeleton.FEW":["Values listed","values","When a spot in the data holds this many different values or fewer, all of them are shown.","It lists more values, so the outline gets longer."],
"keel.ASK_CAP":["Request length","characters","How much of an older request is repeated before it is cut.","Older requests are repeated more fully."],
"keel.LIVE":["Still at work","seconds","How long after its last sign of life another session counts as busy. 7,200 is two hours.","Sessions count as busy for longer."],
"keel.MAX_BLOCKS":["Tries allowed","times","How many times Claude is held back over the same unfinished things.","It holds on longer before it lets go."],
"lift_second.CAP":["Change shown","characters","How much of a change the second reader gets.","It sees more of a big change."],
"memory.BODY":["Note length","characters","How much of each working note is shown at the start.","You get more than the title."],
"memory.CAP":["Memory size","bytes","How much memory a new session is given in all.","Claude starts knowing more, with more to read."],
"memory.PER_TYPE":["Notes per kind","notes","How many notes of each kind are shown at the start.","More of each kind."],
"memory.WORKING":["Working notes","notes","How many notes on unfinished work are shown at the start.","More of them are shown."],
"memory_cloud.SHOWN":["Names shown","names","How many names it lists before it just counts the rest.","It names more."],
"memory_decay.DAYS":["Goes cold after","days","How long a memory may go unused before it counts as cold.","Memories stay warm longer."],
"memory_decay.UNUSED":["Reads, no use","sessions","How many sessions may read a note without using it before it is named.","It waits longer to point at a useless note."],
"prompts_log.KEEP":["Messages kept","messages","How many of your last messages it keeps.","It keeps more of them."],
"recipe_bash.SESSIONS":["Sessions kept","sessions","How many sessions it learns from.","It learns from more of them."],
"recipe_bash.TELL":["Commands in a row","commands","How many commands in a row must match two earlier sessions before it speaks up.","It speaks up for longer habits only."],
"shutdown_mine.KEEP":["Loose ends kept","items","How many loose ends it carries over.","It carries over more."],
"shutdown_mine.TAIL":["Looks back","bytes","How much of the end of the chat it reads for loose ends.","It looks further back."],
"shutdown_stub.CAP":["Note length","bytes","How much of the closing note the next session is shown.","It shows more of the note."],
"shutdown_stub.COMMITS":["Saves listed","commits","How many of the session's saves (commits) it lists.","It lists more of them."],
"shutdown_stub.FILES":["Files named","files","How many unsaved files it names. The rest are counted.","It names more of them."],
"shutdown_stub.KEEP":["Notes kept","notes","How many closing notes stay before the oldest is deleted.","Older notes stay longer."],
"sleep_runner.DEFAULT_LIMIT":["Time per job","seconds","How long a job may take when it sets no limit of its own.","Slow jobs get more time."],
"syntax_check.CAP":["Biggest file","bytes","The biggest file it will check for typing mistakes.","It checks bigger files too."],
"tests_hook.LIMIT":["Report length","characters","How much of a test result Claude is shown.","Claude sees more of what failed."],
"tests_lastfail.SHOWN":["Tests named","tests","How many failing tests it names.","It names more of them."],
"tests_near.MAX_SHOWN":["Tests named","tests","How many nearby tests it points to.","It points to more of them."],
"tests_near.SESSIONS":["Sessions kept","sessions","How many sessions it keeps separate lists for.","It keeps more lists."],
"trace_frames.MIN":["Must save","bytes","How much shorter an error report must get before it is cut.","It only cuts when that saves a lot."],
"judge_check.MIN_LINES":["Lines to wait for","lines","How many new lines of code there must be before a reviewer reads them.","It waits for bigger changes, so it costs less often."],
"judge_check.DIFF_CHARS":["Change per call","characters","How much of the change the reviewer reads in one call.","It reads more at once, at a higher price per call."],
"judge_check.CALLS":["Calls per review","calls","How many calls one review may take. What is left after them is named, not read.","Longer changes are read whole, and cost more."],
"judge_check.MAP_CHARS":["File list length","characters","How much of the list of existing files the reviewer is given.","It knows more of what is there already."],
"dupes_guard.LONG":["Too long to ask","characters","A text longer than this is not asked for a second time.","Longer texts are asked for again too."],
"guard_worktree.LOOK":["Folders searched","folders","How many folders it looks through for work copies before a folder is deleted.","It searches bigger folders, more slowly."],
"savepoint_autosave.BURST":["Wait before saving","seconds","How long it waits before it sends your work off, so a burst of edits goes in one.","More edits go up together, a little later."],
"unsaved_push.SPLIT_FOR":["Keep splitting for","seconds","How long it goes on cutting a refused push into smaller parts.","It tries for longer before it leaves a part whole."],
"trim_blob.LONG":["Longest line","characters","How long one line may be before it is swapped for a tag.","Longer lines are left alone."],
"trim_blob.WORDS":["Longest plain line","characters","The same for data and plain text: how long one line may be before it is swapped for a tag.","Longer lines are left alone."],
"trim_blob.HEAD":["Start kept","characters","How much of the start of a long line stays in front of its tag.","Claude sees more of the line."],
"trim_ansi.NOTE":["Worth a mention","characters","How much old progress text must be dropped before a line says so.","It mentions dropped text less often."],
"trim_blob.RUN":["Scramble length","characters","How long a run of scrambled text may be before it is swapped for a tag.","Longer runs are left alone."],
"trim_diff.CAP":["Biggest file","bytes","The biggest file it keeps a copy of to compare later.","It works on bigger files too."],
"trim_echo.MIN":["Smallest output","bytes","How big an echo must be before it is swapped for one line.","Only bigger echoes are swapped."],
"trim_echo.SHARE":["How alike","","How much of an output Claude must have just typed itself. 0.9 is 90%.","Only near-exact echoes are cut."],
"trim_generated.LINES":["Lines shown","lines","How many lines of a machine-made file Claude sees.","Claude sees more of it."],
"trim_headtail.EDGE":["Lines each end","lines","How many lines are kept at the top and at the bottom.","More of both ends is kept."],
"trim_headtail.LIMIT":["Biggest output","bytes","How long an output may be before its middle is cut out.","Longer outputs come through whole."],
"trim_install.MIN":["Smallest output","bytes","How long an install's output must be before it is shortened.","Only longer ones are shortened."],
"trim_install.SHOWN":["Warnings kept","lines","How many warning lines are kept.","You see more warnings."],
"trim_jsonkeys.FLOOR":["Biggest output","bytes","How big the data may be before only its outline is shown.","Bigger data comes through whole."],
"trim_jsonkeys.FIRST":["Example length","characters","How much of the first item is shown as an example.","You see more of the example."],
"trim_jsonkeys.LIKE":["Alike to fold","items","How many items of one kind it takes before a single one stands for all of them.","Only longer lists are folded."],
"trim_jsonkeys.KEEP":["Answers kept","answers","How many whole answers are kept on disk, to look things up in.","Older answers stay around longer."],
"trim_novel.CAP":["Lines kept","lines","How many lines it remembers having shown.","It spots repeats from further back."],
"trim_novel.MIN":["Smallest output","bytes","How big an output must be before its repeats are cut.","Only bigger outputs are cut."],
"trim_novel.SEEN":["How much is old","","How much of an output must have been shown before. 0.7 is 70%.","It only cuts when nearly all of it is old."],
"trim_pointer.LIMIT":["Too long at","bytes","How long an answer from a command may be before it gets shortened.","Longer answers reach Claude whole."],
"trim_pointer.KEEP":["How much stays","bytes","How much of a long answer Claude still gets, half from the start and half from the end.","Claude reads more of it, and pays for more."],
"trim_pointer.SIGNAL":["Error lines kept","bytes","How much room error lines from the cut-out middle get.","Claude sees more of what went wrong in the middle."],
"trim_pointer.AHEAD":["Kept before tests","bytes","When tests fail after another command, how much of that command's text stays as it is.","More of what came before the tests reaches Claude."],
"trim_predict.MIN":["Smallest output","bytes","How big an output must be before it is swapped for one line.","Only bigger outputs are swapped."],
"trim_same.MIN":["Smallest output","bytes","How big an output must be before a repeat is swapped for one line.","Only bigger repeats are swapped."],
"trim_shell.PREFIX_BYTES":["Worth an outline","bytes","How much of a file's start must be printed before Claude gets an outline instead.","Longer printouts come through whole."],
"vault_about.CAP":["Page length","bytes","How much of the vault's front page Claude is given.","It gets more of the page."],
"watch_selfmood.LAST":["Replies watched","replies","How many of Claude's last replies it checks for apologizing or just agreeing.","It looks at a longer stretch."],
"watch_since.SHOWN":["Changes listed","commits","How many changes made since last time it lists.","It lists more of them."],
"watch_todos.SHOWN":["To-dos listed","to-dos","How many to-do notes it lists.","It lists more of them."]
};
const knOf=k=>KNT[String(k[3]).split('/').pop().replace(/\.py$/,'')+'.'+baseK(k[0])];
/* a share of something can't be more than all of it */
const knTop=k=>k[1]<1&&knOf(k)&&!knOf(k)[1]&&k[0]!=='LIMIT'?1:0;
const kName=k=>(knOf(k)?.[0]||k[5]||baseK(k[0]).replace(/_/g,' ').toLowerCase())+(k[6]||'');
const unit=(v,u)=>u==='x'?`${(+v).toLocaleString()} times`:(+v).toLocaleString(undefined,{maximumFractionDigits:4})+(u?' '+(+v===1?u.replace(/ies$/,'y').replace(/s$/,''):u):'');
const touchy=()=>matchMedia('(pointer:coarse)').matches,HOLD=()=>touchy()?'Press and hold':'Right-click';

/* ---------- the menu: right-click, press and hold, or the menu key ---------- */
let menuBox=null,menuFrom=null,menuEat=0,menuDown=0,menuHeld=0;
function menuShut(){if(!menuBox)return;const had=menuBox.contains(document.activeElement);menuBox.remove();menuBox=null;if(had&&menuFrom?.isConnected)menuFrom.focus?.({preventScroll:true})}
function menuPut(...kids){menuBox.replaceChildren(...kids.filter(Boolean));const r=menuBox.getBoundingClientRect(),[x,y]=menuBox.at;menuBox.style.left=Math.max(8,Math.min(x,innerWidth-r.width-8))+'px';menuBox.style.top=Math.max(8,Math.min(y,innerHeight-r.height-8))+'px';(menuBox.querySelector(menuBox.key||menuBox.getAttribute('role')==='dialog'?'input,.mi:not(:disabled)':'input')||menuBox).focus({preventScroll:true})}
function menuOpen(from,x,y,key){const d=from.menu();if(!d)return;menuShut();menuFrom=from;menuBox=el('div',{id:'menu',tabIndex:-1});for(const k of['keydown','keyup'])menuBox.addEventListener(k,e=>e.stopPropagation());menuBox.at=[x,y];menuBox.key=key;$('toast').textContent='';menuBox.born=performance.now();$('toast').after(menuBox);menuList(d)}
const menuTop=d=>el('div',{className:'mt'},el('b',{textContent:d.t}),d.now&&el('small',{textContent:d.now}));
/* an item: [words, what to do, greyed out, its pull-out]. '-' is a line between groups */
let subT=0;const subShut=()=>{clearTimeout(subT);menuBox?.querySelector('#menu2')?.remove();menuBox?.querySelector('[aria-expanded=true]')?.setAttribute('aria-expanded','false')};
function mItem(d,[t,f,off,sub]){const b=el('button',{className:'mi',role:'menuitem',textContent:t,disabled:!!off,onclick:()=>{audio();if(sub)return subOpen(d,b,sub,1);if(f(d)!==1)menuShut()}});
 if(sub){b.classList.add('more');b.setAttribute('aria-haspopup','menu');b.setAttribute('aria-expanded','false')}
 b.onpointerenter=e=>{if(e.pointerType!=='mouse'||b.closest('#menu2'))return clearTimeout(subT);clearTimeout(subT);subT=setTimeout(()=>{if(!menuBox?.contains(b))return;sub?subOpen(d,b,sub):subShut()},sub?130:260)};return b}
const mItems=(d,l)=>l.filter(Boolean).filter((x,i,a)=>x!=='-'||i&&i<a.length-1&&a[i-1]!=='-').map(x=>x==='-'?el('hr',{}):mItem(d,x));
function subOpen(d,b,items,focus){if(b.getAttribute('aria-expanded')==='true'){if(focus)menuBox.querySelector('#menu2 .mi')?.focus();return}subShut();
 if(innerWidth<600){menuPut(menuTop({t:b.textContent,now:d.t}),...mItems(d,items),el('hr',{}),mItem(d,['‹ Back',()=>{menuList(d);return 1}]));return}
 const w=el('div',{id:'menu2',role:'menu'},...mItems(d,items));w.setAttribute('aria-label',b.textContent);menuBox.append(w);b.setAttribute('aria-expanded','true');const m=menuBox.getBoundingClientRect(),r=b.getBoundingClientRect(),q=w.getBoundingClientRect();
 w.style.left=(m.right+q.width+4<innerWidth?m.right-4:m.left-q.width+4)+'px';w.style.top=Math.max(8,Math.min(r.top-6,innerHeight-q.height-8))+'px';if(focus)w.querySelector('.mi:not(:disabled)')?.focus()}
function menuList(d){menuBox.setAttribute('role','menu');menuBox.setAttribute('aria-label',d.t);menuPut(menuTop(d),...mItems(d,[d.help&&['What does this do?',()=>{menuHelp(d);return 1}],...d.items]))}
function menuHelp(d){menuBox.setAttribute('role','dialog');menuPut(menuTop(d),...d.help.filter(Boolean).map(para),d.code&&el('small',{className:'mc',textContent:d.code}),el('div',{className:'row'},...(d.more?[btn(d.more[0],()=>{menuShut();d.more[1]()})]:[]),btn('Got it',menuShut,'go mi')))}
function menuType(d,v,ok,top=1e9){const i=el('input',{className:'field',type:'text',inputMode:'decimal',value:v,'aria-label':d.t}),go=()=>{const n=+i.value.replace(/[, ]/g,'');if(!i.value.trim()||!isFinite(n)||n<=0)return toast('Type a number above zero');if(n>top)return toast(`The most it takes is ${top.toLocaleString()}`);ok(n);menuShut()};i.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();go()}};menuBox.setAttribute('role','dialog');menuPut(menuTop(d),i,el('div',{className:'row'},btn('Cancel',menuShut),btn('Set it',go,'go')));i.select();return 1}
const menuAt=t=>{for(let e=t;e&&e!==document;e=e.parentNode)if(e.menu)return e};
addEventListener('contextmenu',e=>{if(menuBox?.contains(e.target))return e.target.tagName==='INPUT'?0:e.preventDefault();if(e.target.closest?.('input,textarea,pre'))return;const m=menuAt(e.target);if(!m)return;e.preventDefault();if(menuBox&&performance.now()<menuEat)return;const r=m.getBoundingClientRect(),key=!e.clientX&&!e.clientY;letGo(m);menuOpen(m,key?r.left+r.width/2:e.clientX,key?r.top+r.height/2:e.clientY,key)});
/* iPhones send no right-click, so a still finger counts as one */
function letGo(m){m.cancel?.();if(drag){const b=document.querySelector(`.jack:hover`)||m;b.onpointercancel?.({type:'pointercancel'});drag=null}}
let press=null;addEventListener('pointerdown',e=>{menuDown=e.pointerType==='mouse'?0:performance.now();if(menuBox&&!menuBox.contains(e.target))menuShut();clearTimeout(press?.t);press=null;if(e.pointerType==='mouse'||!e.isPrimary)return;const m=menuAt(e.target);if(!m)return;
 press={x:e.clientX,y:e.clientY,t:setTimeout(()=>{const p=press;press=null;if(!p||!m.isConnected||menuBox)return;menuEat=performance.now()+900;letGo(m);menuOpen(m,p.x,p.y);navigator.vibrate?.(12)},520)}},true);
addEventListener('pointermove',e=>{if(press&&Math.hypot(e.clientX-press.x,e.clientY-press.y)>9){clearTimeout(press.t);press=null}},true);
for(const k of['pointerup','pointercancel'])addEventListener(k,()=>{if(menuDown&&menuBox?.born>menuDown)menuHeld=performance.now()+120;menuDown=0;clearTimeout(press?.t);press=null;if(performance.now()<menuEat||menuEat&&menuBox)menuEat=performance.now()+350},true);
addEventListener('click',e=>{if(menuBox?.contains(e.target)?performance.now()<menuHeld:performance.now()<menuEat){e.preventDefault();e.stopPropagation()}},true);
addEventListener('keydown',e=>{if(!menuBox)return;if(e.key==='Escape'){e.preventDefault();e.stopImmediatePropagation();return menuShut()}const at=document.activeElement,in2=at.closest?.('#menu2');if(e.key==='ArrowRight'&&at.classList.contains('more')){e.preventDefault();return at.click()}if(e.key==='ArrowLeft'&&in2){e.preventDefault();const b=menuBox.querySelector('[aria-expanded=true]');subShut();return b?.focus()}const l=[...(in2||menuBox).querySelectorAll('button:not(:disabled),input')].filter(x=>in2||!x.closest('#menu2')),i0=l.indexOf(at),i=i0<0&&e.key==='ArrowUp'?0:i0,d={ArrowDown:1,ArrowUp:-1,Tab:e.shiftKey?-1:1}[e.key];if(d&&l.length&&!(e.key!=='Tab'&&document.activeElement.tagName==='INPUT')){e.preventDefault();e.stopImmediatePropagation();l[(i+d+l.length)%l.length].focus()}},true);
addEventListener('resize',menuShut);addEventListener('scroll',e=>{if(menuBox&&performance.now()>menuBox.born+300&&performance.now()>heldAt+250&&!menuBox.contains(e.target))menuShut()},true);

/* ---------- what each thing on a module says ---------- */
/* An adjustable: any knob, wherever its number lives. Its turns are remembered for as long as the page is open, never in a file. */
let KTURN={};const SHIP={tempo:100,tone:.7,echo:.35,vol:.75},SK=['tempo','tone','echo','vol'];
function logTurn(key,was,now){if(was===now)return;const t=KTURN[key]??={first:was,st:[],seen:[was]};if(t.st.at(-1)!==was)t.st.push(was);if(t.st.length>60)t.st.shift();t.seen=[now,...t.seen.filter(x=>x!==now)].slice(0,8)}
const savedFile=()=>S.zoom||job||!S.cur?null:S.saved.find(x=>x.n===S.cur.n);
const gset=(key,v,ship)=>{S.gdef??={};if(v===ship)delete S.gdef[key];else S.gdef[key]=v;save()};
function adj(key,ship,get,set,filed,say,snd){const a={key,ship,get,say,filed:()=>{const f=savedFile();return f?filed(f):undefined},def:()=>S.gdef?.[key]??ship,
  home:()=>a.filed()??KTURN[key]?.first??get(),prev:()=>{const l=KTURN[key]?.st||[],now=get();return l.findLast(x=>x!==now)},
  raw:x=>{const was=get();set(x);logTurn(key,was,get())},put:(x,quiet)=>{if(x===get())return;mark(snd);a.raw(x);S.touched=1;a.done();if(!quiet)toast(`${a.name}: ${say(get())}`,'Undo',undo)},
  back:()=>{const p=a.prev(),t=KTURN[key];if(p===undefined)return;while(t.st.length&&t.st.at(-1)!==p)t.st.pop();t.st.pop();mark(snd);set(p);a.done();toast(`${a.name}: back to ${say(p)}`)},
  done:()=>{specKey=null;tune();save();if($('sheet').hidden)changed();else{a.node?.redraw();document.querySelectorAll('#mods .knob').forEach(k=>k.redraw?.())}a.after?.()}};return a}
const dialAdj=(m,k)=>{const u=knOf(k)?.[1],a=adj((k[4]||m.n)+'|'+k[0],k[1],()=>m.k?.[k[0]]??k[1],x=>{x=Number.isInteger(k[1])?Math.max(1,Math.round(x)):x;x=Math.min(x,knTop(k)||1e9);m.k={...m.k,[k[0]]:x};if(x===k[1])delete m.k[k[0]];if(!Object.keys(m.k).length)delete m.k},f=>{const y=f.m.find(y=>y.n===m.n);return y&&(y.k?.[k[0]]??k[1])},v=>unit(v,u));a.name=kName(k);return a};
const pct=v=>Math.round(v*100)+'%',earAdj=m=>{const a=adj(m.n+'|♪',.5,()=>m.v??.5,x=>{m.v=x;if(x===.5)delete m.v},f=>{const y=f.m.find(y=>y.n===m.n);return y&&(y.v??.5)},pct);a.name='Sound of '+nameOf(m.n);return a};
const boxAdj=(label,key)=>{const a=adj('snd|'+key,SHIP[key],()=>S[key],x=>{S[key]=x;if(key==='tempo')Egg.speed()},f=>f.snd?.[SK.indexOf(key)],v=>key==='tempo'?Math.round(v)+' beats a minute':pct(v),1);a.name=label[0].toUpperCase()+label.slice(1);return a};
/* every adjustable of one module, and of the whole rack */
const adjsOf=m=>{const p=info(m.n);return p?.st==='live'&&p.kn.length?p.kn.map(k=>dialAdj(m,k)):[earAdj(m)]},allAdjs=()=>[...S.mods.flatMap(adjsOf),...SK.map(k=>boxAdj(k==='tempo'?'speed':k==='vol'?'volume':k,k))];
function many(l,to,words){const ch=l.filter(a=>to(a)!==a.get());if(!ch.length)return toast('Nothing to reset, it is all there already');mark(1);ch.forEach(a=>a.raw(to(a)));S.touched=1;ch[0].done();toast(`${plural(ch.length,'knob')} ${words}`,'Undo',undo)}
/* what a new module starts with: the global defaults, where the person set their own */
const born=n=>{const o={n},g=S.gdef;if(!g||!P[n])return o;for(const k of info(n).kn||[])if(g[n+'|'+k[0]]!=null)o.k={...o.k,[k[0]]:g[n+'|'+k[0]]};if(g[n+'|♪']!=null)o.v=g[n+'|♪'];return o};
/* the same middle part in every knob's menu */
function adjItems(a){const now=a.get(),p=a.prev(),h=a.home(),g=a.def(),seen=(KTURN[a.key]?.seen||[]).filter(x=>x!==now);
 return['-',[p===undefined?'Undo this knob':`Undo this knob (${a.sh(p)})`,()=>a.back(),p===undefined],seen.length>1&&['Past values',0,0,seen.map(v=>[a.say(v),()=>a.put(v)])],
  '-',[`Reset to ${a.filed()!==undefined?'last save':'the start'} (${a.sh(h)})`,()=>a.put(h),h===now],[`Global reset (${a.sh(g)})`,()=>a.put(g),g===now],'-']}
const defItems=a=>{const now=a.get(),own=S.gdef?.[a.key]!=null;return[now!==a.def()&&[`Make ${a.sh(now)} the global default`,()=>{gset(a.key,now,a.ship);toast(`Global default is now ${a.say(now)}. New ones start there too.`)}],own&&[`Global default back to GHM’s own (${a.sh(a.ship)})`,()=>{gset(a.key,a.ship,a.ship);toast('Back to GHM’s own default')}]]};
function knobMenu(m,k,node,after){const t=knOf(k),a=dialAdj(m,k),v=a.get(),first=info(m.n).kn[0]?.[0]===k[0],inn=$('sheet').hidden;a.node=node;a.after=after;a.sh=fmt;
 return{t:a.name,now:`Now ${a.say(v)}. ${S.gdef?.[a.key]!=null?'Global default':'GHM ships it at'} ${a.say(a.def())}.`,
  help:[t?t[2]:k[2]||'A number this module works with.',t&&(t[3]==='-'?'Only its own self-test uses it, so you won’t notice it in the rack.':'Turn it up: '+t[3]),first?'It also bends the sound this module makes.':''],
  code:`In GHM’s code: ${baseK(k[0])} in ${String(k[3]).split('/').pop()}`,more:inn?['Open the module',()=>openMod(m)]:null,
  items:[P[m.n]&&!job&&KMOVE.has(m.n+'|'+k[0])&&['Watch what it changes',()=>watchKnob(m,k)],['Type a number…',d=>menuType(d,v,x=>a.put(x),knTop(k)||1e9)],...adjItems(a),['More',0,0,[...defItems(a),inn&&['Open '+nameOf(m.n),()=>openMod(m)]].filter(Boolean)]].filter(x=>!(Array.isArray(x)&&x[3]&&!x[3].length))}}
function soundMenu(m,node){const a=earAdj(m);a.node=node;a.sh=pct;return{t:'Sound of this module',now:`${ROLET[roleOf(m.n)]}, ${pct(a.get())} open`,help:[`Only for your ears. This module has no numbers to turn, so its knob shapes the part it plays: ${ROLET[roleOf(m.n)]}.`,'Turn it up: The sound gets brighter. Press Play to hear it.','It changes nothing in GHM.'],more:['Open the module',()=>openMod(m)],items:[['Hear it',()=>taste(m)],...adjItems(a),['More',0,0,[...defItems(a),['Open '+nameOf(m.n),()=>openMod(m)]].filter(Boolean)]]}}
const MASTER={tempo:['How fast the band plays.','The music and the signals go faster.'],tone:['How bright the whole band sounds.','Sharper and brighter.'],echo:['How much the sound rings on.','More echo.'],vol:['How loud everything is.','Louder. All the way down is silent.']};
function masterMenu(label,key,node){const a=boxAdj(label,key);a.node=node;a.sh=key==='tempo'?v=>String(Math.round(v)):pct;const d=defItems(a).filter(Boolean);return{t:a.name,now:`Now ${a.say(a.get())}`,help:[MASTER[key][0],'Turn it up: '+MASTER[key][1],'It changes nothing in GHM.'],items:[...adjItems(a),...d]}}

/* ---------- watch what a knob changes: seven settings, every signal the toy has, GHM's real code ---------- */
/* seven settings, with today's and GHM's own always among them */
const sevenOf=(k,now)=>{const sc=scale(k[1],knTop(k)),l=[...new Set([0,1,2,3,4,5,6].map(i=>sc.to(i/6)))];for(const v of[k[1],now])if(!l.includes(v)){const j=l.map((x,i)=>[Math.abs(Math.log(x/v)),i]).filter(([,i])=>i&&i<l.length-1&&l[i]!==k[1]).sort((a,b)=>a[0]-b[0])[0]?.[1];if(j&&v>l[0]&&v<l.at(-1))l[j]=v;else l.push(v)}return l.sort((a,b)=>a-b)};
const actOf=r=>{const l=r.filter(x=>x.e!=='SessionStart'),b=l.find(x=>isBad(x.v))||l.find(x=>x.v==='swap')||l.find(x=>x.v!=='quiet'&&VS[x.v]);return b||null};
const actSay=r=>r?VS[r.v]:'let it by';
const goodAt=(s,r)=>s.ben||!s.harm?!(r&&isBad(r.v)):!!r&&handled(s,[r]).length>0;
/* most trouble handled with least honest work stopped; of the equals, the one nearest GHM's own */
function sweetOf(vals,rows,ship){const sc=vals.map((_,i)=>rows.reduce((n,r)=>n+(goodAt(r.s,r.a[i])?1:0),0)),top=Math.max(...sc);if(Math.min(...sc)===top)return null;return vals.filter((_,i)=>sc[i]===top).sort((a,b)=>Math.abs(Math.log(a/ship))-Math.abs(Math.log(b/ship)))[0]}
/* only what the module can hear; the disguises say nothing new about a number */
const watchTries=sp=>apTries(sp).filter(x=>!x.d).map(x=>({...x,harm:x.bad?'Nobody checked that.':x.i!=null&&SIG[x.i].harm,ben:x.i==null&&!x.bad}));
const watchScene=async n=>SCN[n]?[{t:'A scene of its own',scene:SCN[n].s,s:{k:'scene'},with:await specsOf(((await filesOf(n))?.needs||[]).filter(x=>P[x]))}]:[];
/* the knobs that change something the toy can show, found by turning all 225 all the way down and up on every try and scene here */
const KMOVE=new Set("ansi.strip|MIN ansi.strip|SHARE bigwrite.cap|LIMIT breaker.trip|TRIP breath.commit|TURNS budget.fresh|CR budget.plan|READ_HOURS budget.price|DEFAULT cache.freeze|GRACE cache.gap|WINDOW caveman.later|AFTER compact.drop|RECENT compact.haiku|PRICE_LINE dusk.dirty|SHOW goal.line|LONGEST guide.brace|LIMIT guide.brace|NEED json.skeleton|CUT json.skeleton|DEPTH json.skeleton|FEW json.skeleton|MIN layout.project|BIG loop.cycle|HELD memory.base|CAP nap.outside|CAP_BYTES nap.outside|MOST obsidian.base|CAP packet.delta|COST packet.delta|TAIL protocol.style|SUBSTANTIAL reads.outline|CAP reads.search|MIN recall.again|CUT recall.again|LEAST recent.files|SHOWN review.diff|MIN_LINES route.retrylimit|LIMIT run.hint|LONG spend.subagent|LIMIT trace.frames|MIN trim.ansi|NOTE trim.blob|HEAD trim.blob|LONG trim.blob|WORDS trim.echo|MIN trim.headtail|EDGE trim.headtail|LIMIT trim.install|MIN trim.novel|SEEN trim.pointer|KEEP trim.pointer|LIMIT trim.same|MIN watch.selfmood|LAST watch.since|SHOWN".split(' '));
const watchKnob=(m,k)=>bench('Watch what it changes','Turning '+kName(k)+'.',async tick=>{const a=dialAdj(m,k),now=a.get(),vals=sevenOf(k,now),at=async(x,s)=>{const sp=await specOf({n:m.n,src:m.src,k:{...m.k,[k[0]]:x}});return actOf(await apRun([sp],s))},sig=r=>r?r.v+(r.to||'')+String(r.text||'').replace(/\d[\d,.]*/g,'#')+'|'+Math.round(String(r.text||'').length/12):'';
 const all=[...watchTries(await specOf(m)),...await watchScene(m.n)],ends=[vals[0],vals.at(-1)],mov=[];let n=0;
 for(const s of all){tick(.6*n++/all.length,s.t);const l=[];for(const x of ends)l.push(await at(x,s));if(sig(l[0])!==sig(l[1]))mov.push({s,l})}
 const rank=x=>(goodAt(x.s,x.l[0])!==goodAt(x.s,x.l[1])?0:2)+(x.s.harm?0:1),rows=mov.sort((a,b)=>rank(a)-rank(b)).slice(0,5);n=0;
 for(const r of rows){r.a=[];for(const[i,x]of vals.entries()){tick(.6+.4*n++/(rows.length*vals.length),`${r.s.t}, at ${fmt(x)}`);r.a.push(i===0?r.l[0]:i===vals.length-1?r.l[1]:await at(x,r.s))}}
 return watchShow(m,k,a,vals,rows,mov.length)});
function watchShow(m,k,a,vals,rows,n){const now=a.get(),t=knOf(k);
 if(!rows.length)return[para(`${a.name} on ${nameOf(m.n)}: turned all the way down and all the way up, and none of the toy’s signals noticed.`),para(t?`${t[2]} That shows up over many sessions, or on work this toy has no signal for.`:'It may show up on work this toy has no signal for.'),el('div',{className:'row'},btn('Open the module',()=>openMod(m)))];
 let pick=vals.reduce((b,v,i)=>Math.abs(Math.log(v/now))<Math.abs(Math.log(vals[b]/now))?i:b,0);const sw=sweetOf(vals,rows,k[1]),grid=el('div',{className:'wgrid'}),say=el('div',{className:'wsay',role:'status'}),use=btn('',()=>{a.put(vals[pick]);shut()},'go');grid.style.setProperty('--n',vals.length);
 const draw=()=>{grid.replaceChildren(...vals.map((v,i)=>el('button',{className:'wv'+(i===pick?' on':''),'aria-pressed':i===pick,textContent:fmt(v)+(v===sw?' ★':''),onclick:()=>{pick=i;draw()}})),...rows.flatMap(r=>[el('b',{className:'wt',textContent:r.s.t}),...r.a.map((x,i)=>{const g=goodAt(r.s,x);return el('button',{className:'wc '+(g?x&&r.s.harm?'ok':'meh':'no')+(i===pick?' on':''),title:`${fmt(vals[i])}: ${nameOf(m.n)} ${actSay(x)}`,'aria-label':`${r.s.t} at ${fmt(vals[i])}: ${actSay(x)}`,textContent:g?x?'✓':'·':'✕',onclick:()=>{pick=i;draw()}})})]));
  say.replaceChildren(el('b',{textContent:`At ${a.say(vals[pick])}`}),...rows.map(r=>para(`${/“/.test(r.s.t)?r.s.t:`“${r.s.t}”`}: ${nameOf(m.n)} ${actSay(r.a[pick])}${r.a[pick]?.v==='swap'&&r.a[pick].from?`, ${kfmt(r.a[pick].from)} letters down to ${kfmt(r.a[pick].to)}`:''}.`)));use.textContent=`Set it to ${fmt(vals[pick])}`;use.disabled=vals[pick]===now};draw();
 return[para(`${a.name} on ${nameOf(m.n)}, at ${vals.length} settings. Now ${a.say(now)}. Tap one to see what happens there.`),grid,
  el('div',{className:'row'},use,sw!=null&&!sweetSame(sw,now)&&btn('Use the sweet spot',()=>{a.put(sw);shut()})),
  para(sw==null?'All of these protect you equally well, so pick what you like.':sweetSame(sw,now)?'★ You are on the sweet spot: the most trouble handled, the least honest work stopped. Judged on this toy’s own signals only.':`★ marks the sweet spot, ${a.say(sw)}: the most trouble handled, the least honest work stopped. Judged on this toy’s own signals only.`),
  say,n>rows.length&&para(`${plural(n-rows.length,'other signal')} changed too, in smaller ways.`)].filter(Boolean)}
const sweetSame=(a,b)=>a===b;
const HEARS=['when a session starts, before you type','when you send Claude a message','just before Claude runs a command or changes a file, so it can still stop it','just after Claude did something, so it can add a note or shorten the result','when Claude says it is finished, so it can send it back to work'];
function jackMenu(m,k){const on=!m?.off?.includes(k);return m?{t:'Cable: '+MOMS[k],now:on?'Plugged in':'Unplugged',help:[`${nameOf(m.n)} can work ${HEARS[k]}.`,on?'Unplug it and the module goes deaf to that moment.':'Plug it in and the module works at that moment again.','Drag from here to another module to let one change the other.'],items:info(m.n).st==='live'?[[on?'Unplug it':'Plug it in',()=>plug(m,k,!on)],['Open '+nameOf(m.n),()=>openMod(m)]]:[]}:{t:MOMS[k],now:'One of the five moments',help:[`This is ${HEARS[k]}.`,`Drag it to a ${['yellow','blue','red','green','purple'][k]} socket and that module works at this moment.`],items:[]}}
function spinMenu(m){const h=S.mine[m.n],l=kindsOf(h);return{t:'Kind of mix: '+HK[h.kind][1],now:`${l.indexOf(h.kind)+1} of ${l.length} that fit`,help:[`${nameOf(m.n)} is two modules in one. This button picks how they work together.`,HK[h.kind][2](h)],items:[...(l.length>7?FAM.map(([t,ks])=>[t,0,0,ks.filter(k=>k!==h.kind&&l.includes(k)).map(k=>[HK[k][1],()=>setKind(m,k)])]).filter(x=>x[3].length):l.filter(k=>k!==h.kind).map(k=>[HK[k][1],()=>setKind(m,k)])),['Open '+nameOf(m.n),()=>openMod(m)]]}}
const linkMenu=(m,l)=>({t:'Cable: '+HK[l.kind][1],now:`From ${nameOf(l.from)}`,help:[lkSay(m,l),'Press the plug to change how one steers the other.'],items:[...lkFits({n:l.from},m).filter(k=>k!==l.kind).map(k=>[HK[k][1],()=>spinLink(m,l,k)]),['Take the cable out',()=>unlink(m,l)]]});
function modMenu(m){const p=info(m.n),i=S.mods.indexOf(m),mv=d=>()=>{mark();S.mods.splice(i+d,0,S.mods.splice(i,1)[0]);changed()};
 return{t:nameOf(m.n),now:p.nick&&P[p.n]?p.n:K[p.k][0],help:[p.d,p.j.length?'It works '+HEARS[p.j[0]].split(', ')[0]+(p.j.length>1?`, and at ${plural(p.j.length-1,'other moment')}`:'')+'.':'',p.why&&'Why: '+p.why],more:['Open the module',()=>openMod(m)],
  items:[['Open it',()=>openMod(m)],['Hear it',()=>taste(m)],p.st==='live'&&!job&&['Mix with…',()=>mixWith(m)],!job&&(p.st==='live'||isWords(p))&&!isProg(m.n)&&['Pull it apart',()=>pull(m)],['Move earlier',mv(-1),i<1],['Move later',mv(1),i>=S.mods.length-1],'-',['Reset its knobs',()=>many(adjsOf(m),a=>a.home(),savedFile()?'back to the last save':'back to the start')],['Global reset its knobs',()=>many(adjsOf(m),a=>a.def(),'at the global default')],'-',['Take it out',()=>{mark();S.mods.splice(S.mods.indexOf(m),1);changed();toast(nameOf(m.n)+' is out','Undo',undo)}]]}}
const dialText=k=>{const t=knOf(k);return el('p',{},el('b',{textContent:kName(k)+'. '}),(t?t[2]:k[2]||'A number this module works with.')+` Factory: ${unit(k[1],t?.[1])}.`)};
/* the wood behind the modules */
const rackMenu=()=>job?.liar||S.mode==='flow'||soupIs()?null:{t:S.cur?.n||'Your rack',now:`${plural(S.mods.length,'module')}, ${plural(allAdjs().filter(a=>a.get()!==a.def()).length,'knob')} off the global default`,items:[['Undo',undo,!past.length],['Redo',redo,!future.length],'-',!job&&['Add a module…',()=>library()],[S.vol?'Sound off':'Sound on',muteAll],'-',['Reset every knob',()=>many(allAdjs(),a=>a.home(),savedFile()?'back to the last save':'back to the start')],['Global reset every knob',()=>many(allAdjs(),a=>a.def(),'at the global default')]]};
