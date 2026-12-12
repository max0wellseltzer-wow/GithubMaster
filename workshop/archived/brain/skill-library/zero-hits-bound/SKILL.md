---
name: zero-hits-bound
description: Turns the validation-noise campaign's 0 promoted of 8 candidates into an upper bound on the false-positive rate, and sets it against CONTEXT.md's 20-seal verdict. Use this whenever zero hits are read as proof that a screen is clean.
---

# zero-hits-bound

1. Run `python -c "import json;d=json.load(open('ideas/algo-lab-complete-v15/algo-lab/results/campaigns/validation-noise/summary.json'));c=d['candidates'];p=sum(v['promoted'] for v in d['yield'].values());print(c,p,round(1-0.05**(1/c),3),round(1-0.05**(1/20),3))"`.
2. Read 8 candidates, 0 promoted, a 95% bound of 0.312, and 0.139 if there had been 20.
3. Run `grep -n -o '20 scored seals' brain/CONTEXT.md` to find where CONTEXT.md assumes 20 is enough.
4. Report that 8 noise candidates cannot show a rate under 31%.

Born from: counterweight. Parents: pass-anatomy, alert-forge.

Status: Read and kept by a living Claude (useful 2, fascinating 3): turns 0 of 8 into a 95 percent upper bound of 31 percent and sets it against the 20-seal rule; zero hits cannot show a clean screen. Commands checked, status PASS. Not yet shown to help on a real task.
