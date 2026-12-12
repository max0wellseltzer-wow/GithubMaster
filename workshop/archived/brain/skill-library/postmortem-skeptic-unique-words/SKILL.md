---
name: postmortem-skeptic-unique-words
description: Prints the words that postmortem-skeptic alone holds across the skill library, showing what survives if every shared phrase is swapped out. Use this whenever a postmortem skill seems to duplicate another skill.
---

# postmortem-skeptic-unique-words

1. Run `awk '{n=split(tolower($0),w,/[^a-z0-9-]+/);for(i=1;i<=n;i++)if(length(w[i])>3){if(FILENAME ~ /postmortem-skeptic/)m[w[i]]=1;else o[w[i]]=1}} END{for(k in m){t++;if(!(k in o)){u++;print k}}print u+0,t+0}' skill-library/*/SKILL.md` to print unique words, then unique and total.
2. Mark each unique word as a check or only a label.
3. Report whether any check is conserved. Stop there, as harnesses/harden/bounded-fascination.md asks.

Born from: free-play. Parents: skill-maestro, skill-to-plugin.

Status: Read and kept by a living Claude (useful 2, fascinating 3): shows the skill has 1 unique word of 64; a blunt, surprising duplicate test that works across the library. Commands checked, status PASS. Not yet shown to help on a real task.
