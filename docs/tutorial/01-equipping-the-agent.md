# Part 1 — Equipping the Agent: Skills & External Memory

*Traces: [`01-install-project-hardware-and-workflow-skills.md`](../../traces/transcripts/01-install-project-hardware-and-workflow-skills.md), [`02-setup-matt-pocock-skills.md`](../../traces/transcripts/02-setup-matt-pocock-skills.md) · Commits: `7485acd`, `824c3e1`*

The joy of building a Eurorack module from scratch is ending up with a real piece of hardware you can patch into a rack and jam on. The pain is everything standing between "I want a 34 HP techno drum sequencer" and a 4-layer PCB you can actually upload to JLCPCB without letting out the magic smoke.

When I started `py32-drum-sequencer`, I didn't open KiCad and start dragging footprints around. In fact, I didn't even describe the sequencer in the first two sessions. I spent the first fifteen minutes setting up the repository so my AI accomplice had two things it doesn't come with out of the box: **domain skills** and **external memory**.

If you buy the thesis of this series—that building something ambitious with AI comes down to:

1. **Define what you're building with AI**
2. **Figure out how to build it *in code***
3. **Find tools that verify that code's output**

then Part 1 is the quiet prerequisite that makes all three work. Without skills, an AI coding agent is happy to hallucinate KiCad 7 APIs onto a KiCad 10 install, skip Electrical Rules Checks, or lose track of your design decisions three sessions in. With the right skills and a place to store state outside the chat window, the whole workflow clicks into place.

> **A quick aside on verification:** This framing applies across the whole spectrum—from vibe coders at one end to teams breaking mathematics with gigabytes of Lean code at the other. For the vibe coder, verification is purely the human operator eyeballing the result, which invites its own set of failure modes. At the opposite extreme, agentic runs proving theorems in Lean can produce machine-verified yet inscrutable code—a completely different failure mode. You get the best of both worlds by pairing automated quality gates with human review.

---

## Three Skill Packs, One for Each Pillar

In [Session 01](../../traces/transcripts/01-install-project-hardware-and-workflow-skills.md), I opened a fresh conversation in an empty repo (`ac365bd`, just a `README.md` and `LICENSE`) and used `/find-skills` to discover and install three skill packs—project-scoped into `.agents/skills/` rather than globally, so anyone cloning the repo gets the exact same setup pinned in [`skills-lock.json`](../../skills-lock.json).

*(Meta note: `/find-skills` itself is installed via `npx skills`, and it's the one skill I keep installed **globally** because every new project starts by pulling in the skills it needs.)*

Looking back at the trace, each pack maps directly onto one pillar of the build:

| Pillar | Skill Pack | What It Brings |
| --- | --- | --- |
| **1. Define what you're building** | [`mattpocock/skills`](https://github.com/mattpocock/skills) (27 main skills) | Matt Pocock's workflow toolkit: `/wayfinder` for multi-session decision maps on GitHub Issues, `research` for primary-source Markdown reports, `prototype` for throwaway UI/ergonomics tests, and `domain-modeling` for `GLOSSARY.md`. |
| **2. Build the thing *in code*** | [`domesticmouse/skills/packs/hardware`](https://github.com/domesticmouse/skills/tree/main/packs/hardware) (8 skills) | My own hardware pack for writing circuits in Python (`skidl`), emitting wired A3 KiCad 10 schematics (`kicad-schematic-layout`), scripting 2/4-layer `pcbnew` layouts (`kicad-pcbnew-layout`), annotating silkscreen (`kicad-silkscreen-markup`), and generating mated 3U Eurorack panels (`eurorack-panel`). |
| **3. Verify the output** | [`aklofas/kicad-happy`](https://github.com/aklofas/kicad-happy) (11 skills) | A brilliant hardware review and sourcing suite: `kicad` (schematic/PCB/Gerber checks), `emc` (pre-compliance EMC analysis), `jlcpcb` (DFM and PCBA rules), `lcsc`/`digikey`/`mouser`/`element14` part sourcing, `bom`, `datasheets`, and `spice`. |

Plus one tiny quality-of-life addition: `domesticmouse/skills@rename-tab`, which lets me type `/rename-tab` at the end of a session so fourteen browser tabs don't blur into an unnavigable wall of generic titles.

### Why project-scoped instead of global?

Every time the agent asked whether to install globally (`-g`) or for the project, I answered `for the project`. Treating skills like project dependencies—just like `pyproject.toml` or `package.json`—keeps the hardware tooling isolated to this repository and version-controlled alongside the board itself. When I committed Session 01 (`824c3e1`), `.agents/` and `skills-lock.json` landed in git as a reproducible snapshot of the agent's playbook.

If you want to replicate this setup in your own repo, you don't need to memorise package flags or CLI incantations—`/find-skills` handles both discovery and installation. A single clean prompt gets the whole stack in place:

```text
/find-skills Please find and install the following into this project (not globally):
- domesticmouse/skills hardware pack
- aklofas/kicad-happy
- domesticmouse/skills rename-tab
- mattpocock/skills main skills
```

---

## Wiring Up External Memory (`AGENTS.md` + GitHub Issues)

Installing skills teaches the agent *how* to work. The second half of setup—[Session 02](../../traces/transcripts/02-setup-matt-pocock-skills.md)—teaches it *where to remember things*.

Anyone who has tried to design a non-trivial system in a single long chat thread knows how it ends: context fills up, early constraints get forgotten, and the model starts contradicting decisions you locked an hour ago. Matt Pocock's `setup-matt-pocock-skills` solves that by wiring the repository to an external state store before you write a single spec.

GitHub Issues is what I picked here, though Matt's skills adapt to other memory and tracking approaches too. The magic isn't GitHub specifically—it's having a shared system for creating, tracking, and closing tickets that is visible to *both* the human and the agentic harness. Things get scheduled, nothing gets forgotten, and tasks can be pushed back when you know they're required eventually, just not right now.

I opened a second tab right after the skills finished installing and ran one command:

```text
/setup-matt-pocock-skills
```

Four short turns later (`yes`, `yes`, `git commit`), the agent had:

1. Verified that `domesticmouse/py32-drum-sequencer` was reachable via the `gh` CLI.
2. Created the four missing triage labels on GitHub (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`; `wontfix` was already there).
3. Written four tiny configuration files and committed them as `7485acd`:
   - [`AGENTS.md`](../../AGENTS.md) — a 13-line entry point telling every future session where issues, triage labels, and domain docs live.
   - [`docs/agents/issue-tracker.md`](../agents/issue-tracker.md) — exact `gh` CLI conventions for creating, linking, and resolving Wayfinder tickets.
   - [`docs/agents/triage-labels.md`](../agents/triage-labels.md) — the five-role triage vocabulary.
   - [`docs/agents/domain.md`](../agents/domain.md) — rules to read `GLOSSARY.md` and `docs/adr/` before exploring the codebase.

Here is the entirety of [`AGENTS.md`](../../AGENTS.md):

```markdown
## Agent skills

### Issue tracker

Issues are tracked in GitHub Issues (`domesticmouse/py32-drum-sequencer`) via the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

Default five-role triage label vocabulary (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context layout (`GLOSSARY.md` and `docs/adr/` at the repo root). See `docs/agents/domain.md`.
```

Nothing fancy. Thirteen lines of Markdown, and yet it changes how every later session behaves. Because `AGENTS.md` is loaded automatically at the start of each new conversation, I could close a tab after resolving one hardware decision, open a completely fresh tab, type `/wayfinder <issue-url>`, and the agent would immediately pull the current state from GitHub Issues and `docs/research/` instead of starting blind.

---

## What We Have After 15 Minutes

Before writing a single line of Python or picking a microcontroller, we have:

- **47 project-scoped skills** pinned in [`skills-lock.json`](../../skills-lock.json) covering planning, Python hardware generation, and automated KiCad/EMC/JLCPCB verification.
- **GitHub Issues** configured as the durable state machine for multi-session design decisions (`7485acd`).
- **A clean baseline** on `main` (`824c3e1`), with both setup sessions costing just 13 user turns and ~19k output tokens combined.

Next up in **Part 2**, we actually start designing the K8-SEQ—opening `/wayfinder` with a single paragraph about a 34 HP drum sequencer and fanning out three parallel research subagents before making a single architectural decision.
