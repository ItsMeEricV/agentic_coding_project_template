---
name: improve-codebase-architecture
description: Scan a codebase for deepening opportunities (shallow modules that could become deep ones), present them as a visual HTML report, then run deep-discuss on whichever one you pick. Never changes code.
disable-model-invocation: true
---

# Improve Codebase Architecture

Surface architectural friction and propose **deepening opportunities**: refactors that turn shallow modules into deep ones. The aim is testability and AI-navigability. The output is a report and a conversation; the refactor itself is separate work.

> Adapted from [Matt Pocock's `improve-codebase-architecture` and `codebase-design` skills](https://github.com/mattpocock/skills/tree/main/skills/engineering) ([MIT](LICENSE)), rewired onto this repo's primitives: `deep-discuss` for the grilling, `KNOWLEDGE.md` for the domain vocabulary, and `docs/rfc/` for recorded decisions.

Two vocabularies, both used exactly:

- **Architecture:** read [references/design-vocabulary.md](references/design-vocabulary.md) before you explore. It defines **module**, **interface**, **depth**, **seam**, **adapter**, **leverage**, and **locality**, and the principles behind them. Don't drift into "component," "service," "API," or "boundary."
- **Domain:** `KNOWLEDGE.md` (find the area through `KNOWLEDGE-MAP.md` if there is one) names good seams. If it defines "Order," write "the Order intake module," not "the FooBarHandler."

RFCs in `docs/rfc/` and the rules in `AGENTS.md` are settled decisions. Don't re-litigate them.

## 1. Explore

**Scope before you scan.** Deepening a module pays off when that module changes again, so favor code that changed recently:

- If the user named a module, subsystem, or pain point, look there, at all of it, whether or not it changed recently.
- If they named work they are about to build, look at the code it will touch and ask what would make that change easy.
- Otherwise, walk back through a good stretch of `git log --name-only` for the files and areas that keep coming up. If changes are scattered with no clear hot spot, widen the net.

Read the domain glossary and any RFCs for that area first. If `KNOWLEDGE.md` is missing or still the unfilled template, take domain names from the RFCs and the code. Then walk the codebase in a subagent with a fresh context, if your harness has them, and give it both vocabularies. Follow no rigid checklist; note where you feel friction:

- Where does understanding one concept mean bouncing between many small modules?
- Where are modules **shallow**, with an interface nearly as complex as the implementation?
- Where were pure functions extracted just for testability, while the real bugs hide in how they're called (no **locality**)?
- Where do tightly coupled modules leak across their seams?
- What is untested, or hard to test through its current interface?

Apply the **deletion test** to anything you suspect is shallow: would deleting it concentrate complexity, or just move it? "Concentrates" is the signal you want.

Open the files behind each candidate yourself before it goes in the report. A subagent's summary is a lead, not evidence.

## 2. Present candidates as an HTML report

Write one HTML file to `<tmpdir>/architecture-review-<timestamp>.html`, taking the temp dir from `$TMPDIR` and falling back to `/tmp`, so nothing lands in the repo. Follow [references/html-report.md](references/html-report.md) for the scaffold, card contents, and diagram patterns. Show it with your harness's HTML preview or open it in the browser, and give the absolute path.

Each candidate card carries its files, problem, solution, wins, a **before/after diagram**, and a strength badge: `Strong`, `Worth exploring`, or `Speculative`. End with a **Top recommendation**: which one you'd tackle first and why.

If a candidate contradicts an RFC, include it only when the friction justifies reopening the decision, and say so on the card (_"contradicts RFC-0007, but worth reopening because…"_). Don't list every refactor an RFC rules out.

If nothing earns a card, say that instead of padding the report with speculative ones.

Do NOT propose interfaces yet: an After diagram shows which responsibilities move behind the seam, not method names or signatures. Ask: "Which of these would you like to explore?" Then stop.

## 3. Discuss the chosen candidate

Invoke the `deep-discuss` skill on the candidate the user picks. The branches to put in its tree: constraints, dependencies and their [category](references/design-vocabulary.md#dependency-categories), the shape of the deepened module, what sits behind the seam, and which tests survive.

`deep-discuss` already records terms in `KNOWLEDGE.md`, offers RFCs, and closes by naming how to run the work. This skill adds:

- **A deepened module named after a new concept** is a new term, so it goes in `KNOWLEDGE.md`.
- **A candidate rejected for a lasting reason** may earn an RFC, so future reviews don't suggest it again. Skip passing reasons ("not worth it right now") and self-evident ones.
- **To compare alternative interfaces**, use [references/design-it-twice.md](references/design-it-twice.md).

If the refactor is too big for one session, suggest the `wayfinder` skill. It runs only when the user invokes it.
