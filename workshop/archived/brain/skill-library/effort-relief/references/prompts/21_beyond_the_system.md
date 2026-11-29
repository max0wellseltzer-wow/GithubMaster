# Prompt 21 - Beyond the system: what the previous frame could not see

> **Autotrade binding (read first).** In Autotrade this prompt is about Max and his workspace, honestly:
> - **Capability-preserving mode** = Max learning to judge results himself: reading a gate report, knowing why a
>   PASS can be luck (the 17/300 named false passes), recognising when a number has no source. The system should
>   explain and show evidence before it concludes, and it should notice when Max is only rubber-stamping.
> - **Work that should not be optimized away** = Max's own decisions: the real-money rule (D22 - "no result is
>   tradable until I say so in writing"), his answers in his task file (Q1-Q8, Q52), his monthly outside review
>   (D30), copying the daily anchor to his phone. These are the point, not overhead.
> - **What remains outside the system's authority**: money, his rules, his private folder
>   (`maxwellsPersonalnotes/`), the read-only SLOPOG research texts, and any decision about what the workspace is FOR.
> - **Time and future people**: the future Max and future sessions who inherit today's chains; append-only records
>   never forget, so what is written must deserve to be permanent.
> - **Material practice**: one 4 GB PC, an hourly tick that takes 15-25 minutes, a backup drive that currently fails
>   writes (Observed 2026-10-10). Compute here is scarce in a very literal way.
> Every number comes from a file or tool result in this session; never speak for Max's values - ask, or mark the
> statement *Assumed*. Read and update `../../design_state.md`.

## PURPOSE

Continue from the prior design, but do not merely enlarge, refine, or repackage it.

The previous prompt approached the problem mainly through the design of a computer system: users, tasks, networks, algorithms, data, policies, failures, and evaluation. Those dimensions remain useful, but they are not the whole problem.

Now investigate what the prior frame could not readily see:

- How does computation shape what people notice, value, remember, and consider possible?
- What changes when a system becomes part of the environment in which decisions are made?
- Can a system help people form better questions, institutions, and practices—not just complete existing tasks?
- How should a system behave when goals are plural, contested, evolving, or not yet articulated?
- What kinds of value cannot be reduced to efficiency, correctness, preference satisfaction, or measurable outcomes?
- How can a system remain open to revision without becoming directionless?
- What should computation leave untouched?

Do not assume the goal is a more capable network. The result may be a different conception of computing altogether.

---

## 1. CHANGE THE UNIT OF ANALYSIS

Do not begin with tasks, agents, users, or services. Examine other possible units:

- a practice;
- a relationship;
- a decision;
- a shared world;
- a community;
- a promise;
- a question;
- an institution;
- a capability;
- a habit;
- a boundary;
- a consequence;
- a future possibility.

Ask what becomes visible, and what disappears, when each unit is chosen.

For each candidate unit:
1. Define it without reducing it to a software object.
2. Explain how it changes the architecture and evaluation.
3. Identify what it makes easier to perceive.
4. Identify what it risks obscuring or distorting.
5. Describe how it could be represented computationally without claiming the representation is the thing itself.

---

## 2. QUESTION THE IDEA OF "WORK"

The earlier design treated work as something that can often be decomposed, coordinated, reused, and measured. Test that assumption.

Distinguish:
- work that produces an outcome;
- work that maintains a relationship;
- work that develops judgment;
- work that creates shared understanding;
- work that is valuable partly because a person does it;
- work whose purpose is unclear or contested;
- work that should not be optimized away.

Ask:
- When is effort waste, and when is it learning, care, deliberation, or accountability?
- Can a system save time while weakening the capability that time was developing?
- What forms of friction are protective or meaningful?
- How can the system recognize that the "inefficient" process may be the point?

Design mechanisms that prevent the system from treating every human action as overhead.

---

## 3. MOVE FROM TASK COMPLETION TO CAPABILITY

Explore systems that help people and communities become more capable rather than merely more productive.

Consider:
- learning by doing;
- gradual transfer of responsibility;
- preserving human skill;
- making reasoning inspectable;
- helping users notice patterns;
- supporting independent judgment;
- enabling people to challenge the system;
- reducing dependence on the system over time.

Design a **capability-preserving mode** that can choose to:
- explain rather than answer;
- coach rather than execute;
- expose intermediate reasoning or evidence;
- invite the user to make a meaningful choice;
- withhold automation when it would erode an important skill;
- gradually reduce assistance as competence grows.

Do not assume that less automation is always better. Specify when assistance, delegation, or direct execution is appropriate.

---

## 4. DESIGN FOR GOALS THAT ARE NOT FULLY KNOWN

Many systems assume that users already know what they want. Explore cases where people are:
- uncertain;
- conflicted;
- changing their minds;
- discovering their goals through action;
- unable to express a preference in advance;
- speaking for a group with no single shared preference.

Design a system that supports **goal formation**, not only goal execution.

It should help users:
- distinguish a goal from a proposed means;
- surface competing values;
- explore consequences and alternatives;
- state what they do not yet know;
- revise goals without being treated as inconsistent;
- preserve earlier versions of a goal when they matter;
- defer commitment when premature certainty would be harmful.

Do not silently infer a person's "real" goal. Distinguish user-stated intent, system interpretation, and jointly explored possibilities.

---

## 5. TREAT VALUES AS PLURAL AND POLITICAL

Do not compress values into a universal score or assume that a single user owns every relevant decision.

Explore:
- incompatible but legitimate goals;
- unequal power among participants;
- differences between individual and collective benefit;
- conflicts across generations;
- minority interests;
- cultural variation;
- decisions where the affected parties are not present.

Design ways for a system to:
- represent disagreement without erasing it;
- identify who is affected but not represented;
- distinguish consensus, compromise, majority choice, and imposed outcome;
- show whose priorities a recommendation serves;
- make trade-offs visible;
- support legitimate contest and appeal;
- avoid presenting a political choice as a technical necessity.

State which decisions should remain outside automated optimization.

---

## 6. EXAMINE HOW COMPUTATION CHANGES THE WORLD IT MEASURES

A system does not merely observe a process. Its presence can change that process.

Analyze feedback effects:
- users adapt to metrics;
- organizations reorganize around recommendations;
- people change what they report;
- agents influence the data later used to evaluate them;
- automation changes the meaning of "normal" performance;
- recommendations shape future preferences and opportunities.

For every important metric or prediction, ask:
1. What behavior will people change because this is measured?
2. Who can benefit from gaming it?
3. How could the metric become self-fulfilling?
4. What valuable unmeasured behavior might decline?
5. How can the system detect that its own presence changed the environment?

Design evaluations that distinguish system performance from system-induced changes in the surrounding practice. (In Autotrade: test counts and PASS rates are diagnostics, never targets - and a session that writes the tests it is graded by is exactly this loop.)

---

## 7. DESIGN FOR TIME, HISTORY, AND FUTURE PEOPLE

Go beyond the present task and present user.

Consider:
- obligations that persist after a task ends;
- decisions whose consequences emerge slowly;
- people affected later who cannot participate now;
- institutional memory across staff changes;
- future users inheriting today's data and defaults;
- long-lived dependencies and abandoned systems;
- irreversible environmental or social effects.

Design a **temporal responsibility model** that represents:
- who may be affected later;
- when a decision should be revisited;
- what events should trigger reconsideration;
- what commitments remain open;
- what knowledge must survive;
- what information should expire;
- how future stewards can understand past decisions.

Do not claim to speak for future people. Make the limits of representation explicit.

---

## 8. EXPLORE THE BOUNDARIES OF MEMORY AND IDENTITY

The earlier design treated memory largely as retained information with permissions and expiry. Go further.

Ask:
- When does remembering become surveillance?
- When does forgetting become abandonment?
- Can a system remember a person without fixing them into a profile?
- How should it handle changed identities, roles, beliefs, and preferences?
- Who owns a shared memory?
- Can a person withdraw from a collective history?
- What is the difference between remembering an event and remembering an interpretation of it?

Design memory that can preserve context without turning a person's past into an immutable prediction of their future.

---

## 9. EXPLORE COMPUTATION AS A MATERIAL PRACTICE

Treat computation as physical, economic, and ecological—not immaterial.

Account for:
- energy;
- water and cooling;
- hardware production and disposal;
- supply chains;
- geographic concentration;
- labor conditions;
- data-center communities;
- opportunity costs of scarce compute;
- dependency on extractive or fragile infrastructure.

Design a **resource-aware operating policy** that can:
- choose a smaller model or local computation;
- defer nonurgent work;
- batch tasks responsibly;
- estimate marginal resource use;
- make resource trade-offs visible;
- prioritize work under scarcity;
- refuse wasteful computation when its expected value is negligible.

Do not use vague sustainability claims. Specify what can be measured and what remains uncertain.

---

## 10. EXPLORE ALTERNATIVES TO CENTRALIZED INTELLIGENCE

The earlier design may still assume that intelligence is located in models, agents, or services. Challenge that assumption.

Investigate:
- intelligence distributed across people, tools, institutions, and environments;
- collective memory without a single master database;
- coordination without a central planner;
- useful behavior emerging from simple local rules;
- systems that enable cooperation but do not decide for participants;
- computation embedded in physical tools or practices;
- networks where participants retain the ability to leave.

For each approach, explain:
- where knowledge resides;
- how coordination happens;
- what fails without central control;
- what centralization would make easier;
- what power centralization would create;
- how participants can inspect, contest, and exit.

---

## 11. DESIGN FOR MULTIPLE FORMS OF KNOWING

Do not assume that all relevant knowledge is explicit, textual, or machine-readable.

Consider:
- tacit expertise;
- embodied skill;
- local knowledge;
- oral tradition;
- professional judgment;
- lived experience;
- uncertainty that cannot yet be articulated;
- knowledge carried by relationships and practices.

Design interfaces that can acknowledge these forms without pretending to encode them completely.

Explore:
- when a system should defer to situated knowledge;
- how to record a human judgment without stripping away its context;
- how to prevent formal data from automatically outranking lived experience;
- how to let people say "I know this, but cannot adequately explain it";
- how to distinguish a machine-readable record from the full knowledge it points toward.

---

## 12. GO BEYOND INDIVIDUAL USER EXPERIENCE

Analyze effects at several scales:
- individual;
- household or team;
- organization;
- profession;
- community;
- public institution;
- society;
- environment.

For each scale, identify:
- benefits;
- costs;
- power shifts;
- externalities;
- groups likely to be overlooked;
- feedback effects;
- possible forms of resistance or adaptation.

Do not assume an individually helpful system is socially beneficial. Do not assume a system that benefits an organization benefits its workers or community.

---

## 13. DEVELOP NEW DESIGN HYPOTHESES

Generate at least **25 hypotheses** that move beyond task automation, network architecture, memory management, and verification.

Include ideas about:
- capability and learning;
- deliberation;
- representation and voice;
- institutional memory;
- ecological limits;
- temporal responsibility;
- changing goals;
- meaningful human effort;
- exit and refusal;
- plural ways of knowing;
- systems that deliberately reduce their own influence.

For each hypothesis, provide:
1. Name.
2. The assumption it challenges.
3. The underlying mechanism.
4. A concrete example.
5. Who could benefit.
6. Who could be harmed or excluded.
7. What it makes easier to see.
8. What it risks making invisible.
9. A test that could disprove its value.
10. Whether it belongs in software, governance, practice, or some combination.

Include ideas that may be uncomfortable or that imply not building the system.

---

## 14. DEVELOP A DIFFERENT EVALUATION FRAME

Do not evaluate only whether the system is faster, cheaper, more accurate, or more popular.

Explore measures for:
- human capability preserved or developed;
- quality of deliberation;
- diversity of represented perspectives;
- ability to revise goals;
- reversibility of decisions;
- distribution of benefits and burdens;
- trust calibration;
- institutional learning;
- meaningful opportunities to refuse;
- ecological cost;
- ability to exit;
- resilience when the system disappears.

For each proposed measure:
- define what it means;
- explain how it could be gamed;
- identify who decides whether it improved;
- state what cannot responsibly be quantified;
- propose qualitative and quantitative evidence.

Do not turn every value into a metric. Explain when evaluation should remain interpretive, participatory, or contested.

---

## 15. RED-TEAM THE FRAME ITSELF

Challenge not just the proposed system, but the assumptions of this prompt.

Ask:
- Does "help" imply an external authority deciding what is good?
- Does "less effort" privilege productivity over care, learning, or justice?
- Does "customizable" shift responsibility from institutions to individuals?
- Does "network" imply sharing where separation would be safer?
- Does "intelligence" hide ordinary labor?
- Does "accepted outcome" privilege those with power to accept?
- Does "human oversight" disguise a system that humans cannot meaningfully oversee?
- Does documenting uncertainty create real humility or merely a more convincing interface?
- Can accountability be encoded, or does the system only support accountable institutions?
- Is the system trying to solve a problem that should instead be addressed politically, culturally, or materially?

For each challenge, state how it could change the design.

---

## 16. SYNTHESIZE WITHOUT FORCING UNIFICATION

Identify:
- which ideas extend the earlier system;
- which require a different architecture;
- which are incompatible;
- which belong in governance or practice rather than software;
- which should remain questions rather than features;
- which imply that some capabilities should not be built.

Propose no more than three coherent directions. For each, state:
- the human and social vision;
- the computational mechanism;
- the institutional conditions it requires;
- the risks it creates;
- the smallest way to explore it;
- what evidence would make you abandon it.

---

## 17. REQUIRED RESPONSE STRUCTURE

Present the work in this order:

1. **What the previous frame could not see**
2. **Alternative units of analysis**
3. **A broader account of effort and value**
4. **At least 25 beyond-the-system hypotheses**
5. **Effects across people, institutions, time, and ecology**
6. **A new evaluation framework**
7. **Three possible design directions**
8. **The strongest case against building any of them**
9. **A small, nonbinding experiment**
10. **What should remain outside the system's authority**

Do not repeat the earlier architecture unless needed to show a contrast. Do not answer every concern by adding another feature. Some problems require a different institution, a human practice, a public decision, or no software at all.

## STANDARD OF SUCCESS

A strong result does not merely make the earlier system larger or more sophisticated.

It reveals dimensions that the earlier frame could not represent, shows where computation changes human and institutional life, and makes room for values that resist optimization.

The result should help us decide not only how to build a system, but also:
- what kind of world the system would help create;
- who would shape that world;
- what people might gain or lose;
- what must remain contestable;
- and when the most responsible design is to stop.
