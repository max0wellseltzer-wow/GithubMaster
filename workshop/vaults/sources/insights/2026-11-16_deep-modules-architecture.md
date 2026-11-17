---
type: finding
source: deep-modules-architecture.txt
sha256: 5e0c059c5e6acd540ea158a8d5d8ad999ff244950694de54bd1ef58be13b30f1
characters: 15802
generated: { by: claude/haiku, at: 2026-11-17T04:18Z }
verified:
---

- Keep a shared vocabulary with the AI (such as the skill's glossary) so you can be precise about what you're asking for. "Having a shared vocabulary with the AI is super important because it means that you can talk using the same language."

- Turn off auto mode when a flow needs human-in-the-loop decisions. "Auto mode does some funny things with these human in the loop style flows and so I don't want it on here."

- Run the architecture-deepening review regularly, especially in fast-moving codebases. "I recommend that you run this skill, you know, every couple of days really, especially in a codebase that's fastmoving, you're going to come up with tons of opportunities for deepening the codebase."

- Treat the agent as the tactical programmer and keep the strategic judgment with yourself. "This requires a judgment call from you, the programmer, sitting above the LLM."

- Design modules as deep, with a small interface hiding much implementation. "A deep module hides lots of implementation behind a relatively simple interface."

- Find where the seams are, since they are the natural places for unit and integration tests. "These seams are usually where you're going to do your unit testing or your integration testing."

- Put a concrete adapter behind each seam, such as a fake clock in tests. "When you find out where a seam is in your application, you need some concrete thing, a module that satisfies that interface."

- Group code that matters and changes together to get high locality. "You want high locality, grouping and colloccating the things that matter and that often change together."

- Before changing a legacy codebase, build a test harness around it first. "what you really need before you start making changes in a legacy codebase is a harness around the codebase to make sure that your changes don't mess anything up."

- Invest in tests around deep modules, because better tests produce better agent output. "And the better your tests are, the better the output from the agent is going to be."

- Changes that ignore the wider codebase add small inconsistencies that make later changes harder. "every time that you make a change that doesn't take into account the entire codebase, you are likely to introduce little things, weird things that make the codebase harder to change."
