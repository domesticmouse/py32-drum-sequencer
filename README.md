# K8-SEQ — PY32 Drum Sequencer

A 34 HP Eurorack live techno drum sequencer built around a Puya **PY32F040** MCU, **JLCPCB PCBA**, and **Tayda THT** controls—designed, scripted, and verified in code with AI across 14 sessions.

> **Hosted documentation:** [https://domesticmouse.github.io/py32-drum-sequencer/](https://domesticmouse.github.io/py32-drum-sequencer/)

## Tutorial: Building a 4-Layer Eurorack Drum Sequencer in Code with AI

Start with the [Tutorial Outline](docs/tutorial/outline.md), or read the six parts in order:

1. [Part 1 — Equipping the Agent: Skills & External Memory](docs/tutorial/01-equipping-the-agent.md)
2. [Part 2 — Charting the Design Space with `/wayfinder` & Parallel Research](docs/tutorial/02-charting-and-research.md)
3. [Part 3 — One Ticket per Session: Iterative Architecture & Visual Ergonomics](docs/tutorial/03-iterative-architecture.md)
4. [Part 4 — Locking the BOM, Circuit-as-Code with SKiDL & Automated ERC](docs/tutorial/04-bom-skidl-and-schematic.md)
5. [Part 5 — Scripted 4-Layer PCB Layout, Visual Reviews & DRC Loops](docs/tutorial/05-pcb-layout-and-verification.md)
6. [Part 6 — Retrospectives, Numbers & Reusing the Playbook](docs/tutorial/06-retrospective-and-playbook.md)

## Interactive Prototype

- [34 HP Panel UX Prototype](docs/prototypes/prototype-panel-ux.html) — interactive browser layout prototype used to validate live-techno ergonomics and jack spacing before committing to drill coordinates.

## Research Reports

Primary-source hardware research checked into the repository before locking the schematic and PCB:

- [Konstruct-8 Drum Voice Trigger, Accent & Eurorack Interface Specs](docs/research/konstruct-8-drum-voices.md)
- [JLCPCB-Stocked Puya PY32 MCUs & USB-C Programming Architectures](docs/research/py32-mcus-usbc.md)
- [Tayda Electronics THT Controls, LEDs, and Jacks for 34 HP Eurorack](docs/research/tayda-tht-controls.md)
- [K8-SEQ Locked BOM, KiCad 10 Footprints & Front Panel Drill Schedule](docs/research/bom-lock-and-footprints.md)

## Reference, Traces & Agent Setup

- [Glossary (`GLOSSARY.md`)](GLOSSARY.md) — shared domain vocabulary for K8-SEQ hardware, firmware, and UI.
- [Captured Session Traces (`traces/`)](traces/README.md) — all 14 redacted AgentsView session transcripts and manifest used as primary evidence for the tutorial.
- [Agent Setup (`AGENTS.md`)](AGENTS.md) — issue tracker ([`docs/agents/issue-tracker.md`](docs/agents/issue-tracker.md)), triage labels ([`docs/agents/triage-labels.md`](docs/agents/triage-labels.md)), and domain docs ([`docs/agents/domain.md`](docs/agents/domain.md)).
