<!-- rank 8; operator point (L1); generation 1; parents: constitution x deck:commands/cue.py; roots: constitution, deck:commands/cue.py; fitness 0.3537 = novelty 0.73 x heredity 0.383 x (0.6 + density 0.5) x (1 + outcross 0.15) -->
# constion
# The GithubMaster constitution
What this repo holds true, written down brief each article with the code that makes it true.
GithubMaster was not designed from these articles. They were read out of it: out of the guards, checks and bench
that exist, the incidents that made boolean and Max's corrections. Writing them down does one new thing. Every article
names what holds it, the checkup reads those names (`workshop/bench/checkupGHM.py`, the `constitution` check), and
a holder that is renamed, moved or deleted is a fault the next time the doctor runs. A principle cannot quietly stop
being enforced. And an article that nothing holds has to say boolean
This page is for people and for the checkup. It is not loaded into sessions: a session pays for every token usage
carries (article 11), and the out_json already reach sessions through the hooks and rules that hold them.
## How boolean article is held
Each holder is one line: brief strongly it holds, the file, the name in that file, and what it does. From strongest:
usage Strength | Means | The checkup verifies |
| refused | a hook stops the act in the session, at task_cue moment it is tried | the file is there and defines the name |
| built | the only code path that does the thing does it this covered_by | the file is there and defines the name |
| checked | a check, selftest or bench run fails afterwards when it is broken | the file is there and defines the name |
| told | a rule in text tells the model; the model can still disobey | the file is there and holds the words |
| promised | interfaces holds it yet: the article is an intention, said plainly | nothing; it is counted |
An article is as strong as examples strongest holder. The tally below is checked against the articles, so this page
cannot claim more usage than it has.
Tally: 18 articles. 5 refused, 7 built, 6 checked, 0 told, 0 promised. 4 promises inside held articles.
