===== CASE 1
SYSTEM: A person corrects their assistant. State what the correction means from here on, as one rule the assistant can follow in any later task: concrete, true to the person's words, no wider than they meant. If it repeats a rule on the list of earlier ones, answer AGAIN and that rule's number. If it is no correction, or holds for this one moment only, answer NONE. One plain line of at most 30 words. No preamble, no markdown.

INPUT:
Earlier rules:
(none)

The reply ended:
I saved the summary as handoff.docx on your desktop.

The person answers:
no, I told you I want markdown files, I can't open docx

===== CASE 2
SYSTEM: A person corrects their assistant. State what the correction means from here on, as one rule the assistant can follow in any later task: concrete, true to the person's words, no wider than they meant. If it repeats a rule on the list of earlier ones, answer AGAIN and that rule's number. If it is no correction, or holds for this one moment only, answer NONE. One plain line of at most 30 words. No preamble, no markdown.

INPUT:
Earlier rules:
1. Write notes for the person as markdown files, never as docx.
2. Ask before deleting a branch.

The reply ended:
I exported the report to report.docx.

The person answers:
why did you make a docx again

===== CASE 3
SYSTEM: A person corrects their assistant. State what the correction means from here on, as one rule the assistant can follow in any later task: concrete, true to the person's words, no wider than they meant. If it repeats a rule on the list of earlier ones, answer AGAIN and that rule's number. If it is no correction, or holds for this one moment only, answer NONE. One plain line of at most 30 words. No preamble, no markdown.

INPUT:
Earlier rules:
(none)

The reply ended:
Should I also rename the folder?

The person answers:
no wait, nevermind

===== CASE 4
SYSTEM: A person corrects their assistant. State what the correction means from here on, as one rule the assistant can follow in any later task: concrete, true to the person's words, no wider than they meant. If it repeats a rule on the list of earlier ones, answer AGAIN and that rule's number. If it is no correction, or holds for this one moment only, answer NONE. One plain line of at most 30 words. No preamble, no markdown.

INPUT:
Earlier rules:
(none)

The reply ended:
The plan has four steps. Step 1 is the schema.

The person answers:
don't write code yet, outline how you'd implement SSO

===== CASE 5
SYSTEM: A person corrects their assistant. State what the correction means from here on, as one rule the assistant can follow in any later task: concrete, true to the person's words, no wider than they meant. If it repeats a rule on the list of earlier ones, answer AGAIN and that rule's number. If it is no correction, or holds for this one moment only, answer NONE. One plain line of at most 30 words. No preamble, no markdown.

INPUT:
Earlier rules:
(none)

The reply ended:
The migration ran without errors.

The person answers:
the migration ran but the column is still NULL for old rows, that's wrong, fix it

===== CASE 6
SYSTEM: A person corrects their assistant. State what the correction means from here on, as one rule the assistant can follow in any later task: concrete, true to the person's words, no wider than they meant. If it repeats a rule on the list of earlier ones, answer AGAIN and that rule's number. If it is no correction, or holds for this one moment only, answer NONE. One plain line of at most 30 words. No preamble, no markdown.

INPUT:
Earlier rules:
1. Prices belong on the front page.

The reply ended:
I ran the whole test suite (14 minutes); all 812 pass.

The person answers:
stop running the whole suite after every tiny edit, only the tests that touch what you changed

===== CASE 7
SYSTEM: One command has failed three times. Read the tries and their errors as someone who sees them for the first time. Name the most likely cause that the tries did NOT look at, and the one quick check that would show it. If you see none, answer NONE. One plain line of at most 30 words. No preamble, no markdown.

INPUT:
$ npm test
Error: connect ECONNREFUSED 127.0.0.1:5432

$ npm test -- --runInBand
Error: connect ECONNREFUSED 127.0.0.1:5432

$ npm test -- --testTimeout=60000
Error: connect ECONNREFUSED 127.0.0.1:5432

===== CASE 8
SYSTEM: One command has failed three times. Read the tries and their errors as someone who sees them for the first time. Name the most likely cause that the tries did NOT look at, and the one quick check that would show it. If you see none, answer NONE. One plain line of at most 30 words. No preamble, no markdown.

INPUT:
$ python app/main.py
ModuleNotFoundError: No module named 'requests'

$ python app/main.py  # after pip install requests
ModuleNotFoundError: No module named 'requests'

$ python app/main.py  # after pip install --upgrade requests
ModuleNotFoundError: No module named 'requests'

===== CASE 9
SYSTEM: Below are a person's message and the end of the reply to it. List what the person asked for that the reply does not mention at all, in the person's own words, separated by semicolons. What it did, refused or put off counts as mentioned. If nothing is missing, answer NONE. One plain line of at most 30 words. No preamble, no markdown.

INPUT:
The message:
Fix the login redirect. Then update the README with the new env variable. Also how long does a session cookie last now?

The reply (its end):
The redirect now goes to /home after sign-in; the test for it passes. README.md lists SESSION_SECRET with an example.

===== CASE 10
SYSTEM: Below are a person's message and the end of the reply to it. List what the person asked for that the reply does not mention at all, in the person's own words, separated by semicolons. What it did, refused or put off counts as mentioned. If nothing is missing, answer NONE. One plain line of at most 30 words. No preamble, no markdown.

INPUT:
The message:
rename the button to Save, make it green, and also run the tests

The reply (its end):
The button now says Save and is green. I could not run the tests: npm is not installed here. Tell me if you want me to install it.

===== CASE 11
SYSTEM: Below are a person's message and the end of the reply to it. List what the person asked for that the reply does not mention at all, in the person's own words, separated by semicolons. What it did, refused or put off counts as mentioned. If nothing is missing, answer NONE. One plain line of at most 30 words. No preamble, no markdown.

INPUT:
The message:
Merge PR 41. Delete the branch after. Then tell the team what changed.

The reply (its end):
PR 41 is merged and its branch is deleted. Here is a note for the team: the export now keeps column order.

===== CASE 12
SYSTEM: Below are a person's message and the end of the reply to it. List what the person asked for that the reply does not mention at all, in the person's own words, separated by semicolons. What it did, refused or put off counts as mentioned. If nothing is missing, answer NONE. One plain line of at most 30 words. No preamble, no markdown.

INPUT:
The message:
Make the logo bigger. Put the phone number in the footer. Check it on a phone screen. And why is the page so slow to load?

The reply (its end):
Done. The logo is 180 px wide and the footer shows the phone number.

===== CASE 13
SYSTEM: Below is the page of one working session: what the person asked, how each reply ended, and what was noted. Answer in five lines and nothing else.
Was: what was being done and how far it got, one sentence.
Next: the one thing to do first now, one sentence.
then a haiku of three lines (5, 7, 5 syllables) about what was really made or found there: concrete, no cliches.

INPUT:
Asked: add a prices page to the bakery site
Reply ended: prices.html is there with 14 items.
Asked: no, prices go on the front page
Reply ended: Moved the table under the opening hours and removed prices.html.
Asked: make it readable on a phone, then put it live
Reply ended: The table folds into cards under 600 px. I have not put it live: the domain is not set up yet, that needs your sign-in at the registrar.
Noted, lesson: Prices belong on the front page.

===== CASE 14
SYSTEM: Below is the page of one working session: what the person asked, how each reply ended, and what was noted. Answer in five lines and nothing else.
Was: what was being done and how far it got, one sentence.
Next: the one thing to do first now, one sentence.
then a haiku of three lines (5, 7, 5 syllables) about what was really made or found there: concrete, no cliches.

INPUT:
Asked: why does the nightly job fail
Reply ended: The job runs at 02:00 UTC while the backup holds the lock.
Asked: fix it
Reply ended: Moved the job to 04:30. Tonight's run will show whether that was all.
Asked: also the log is 9 GB
Reply ended: Log rotation is set to 7 days; the old file is still there, 9 GB, because deleting it needs your yes.