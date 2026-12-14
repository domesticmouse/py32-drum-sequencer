# Tutorial Outline: From Blank Repo to Routed 4-Layer Eurorack PCB with Agent Skills & Wayfinder

**Core story:** How **K8-SEQ** (a 34 HP Eurorack techno drum sequencer built around a Puya PY32F040 MCU, JLCPCB PCBA, and Tayda THT controls) went from an empty repository to a wired KiCad 10 schematic, routed 4-layer PCB, and JLCPCB fab package in **14 focused sessions** (83 human turns, 4 subagents, 781k output tokens)—without losing context or letting specs drift.

---

## Part 1 — Setting Up an Agent-Ready Hardware Repo

*Traces: [`01`](../../traces/transcripts/01-install-project-hardware-and-workflow-skills.md), [`02`](../../traces/transcripts/02-setup-matt-pocock-skills.md) · Commits: `7485acd`, `824c3e1`*

1. **Installing Domain & Workflow Skills**
   - Installing the hardware pack (`skidl`, `kicad`, `kicad-schematic-layout`, `kicad-pcbnew-layout`, `kicad-silkscreen-markup`, `lcsc`, `jlcpcb`, `emc`, `eurorack-panel`) alongside planning/workflow skills (`wayfinder`, `research`, `prototype`, `domain-modeling`).
   - Pinning installed skills in [`skills-lock.json`](../../skills-lock.json).
2. **Wiring the Repo's Agent Operating System**
   - Running `/setup-matt-pocock-skills` to generate [`AGENTS.md`](../../AGENTS.md) and `docs/agents/` (GitHub Issues via `gh`, five-role triage labels, and single-context domain docs).
   - **Key takeaway:** Give the agent a durable external memory (GitHub Issues + `GLOSSARY.md` + `docs/research/`) *before* starting design work so every session starts fresh at low context pressure.

---

## Part 2 — Charting the Design Space with `/wayfinder` & Parallel Research

*Traces: [`03`](../../traces/transcripts/03-eurorack-drum-sequencer-design.md) + subagents [`03a`](../../traces/transcripts/03a-subagent-konstruct-8-drum-voice-researcher.md), [`03b`](../../traces/transcripts/03b-subagent-py32-mcu-usb-c-researcher.md), [`03c`](../../traces/transcripts/03c-subagent-tayda-tht-parts-researcher.md) · Commits: `2d313cd`, `c96768b`*

1. **Locking the Destination & Standing Constraints**
   - Starting with a single `/wayfinder` prompt: 34 HP Eurorack drum sequencer, 4 voices (kick, snare, FM, hi-hat) with trigger + accent, TRS Type A MIDI I/O, JLCPCB PCBA + Tayda THT.
   - Separating standing constraints (PY32 family, Eurorack 3U/34 HP, fab split) from open design questions on GitHub Issue `#1`.
2. **Fanning Out Parallel Research Subagents**
   - Launching 3 isolated subagents to gather primary-source facts before making architecture calls:
     - [`docs/research/konstruct-8-drum-voices.md`](../research/konstruct-8-drum-voices.md) — target drum voice trigger/accent thresholds.
     - [`docs/research/py32-mcus-usbc.md`](../research/py32-mcus-usbc.md) — PY32 variants, JLCPCB stock, and USB-C considerations.
     - [`docs/research/tayda-tht-controls.md`](../research/tayda-tht-controls.md) — Thonkiconn jacks, switches, encoders, LEDs, and footprints.
   - **Key takeaway:** Research first into checked-in Markdown reports; cite those reports in every downstream decision instead of re-searching.

---

## Part 3 — One Ticket per Session: Iterative Hardware & UX Architecture

*Traces: [`04`](../../traces/transcripts/04-34-hp-panel-ux-prototype.md)–[`12`](../../traces/transcripts/12-py32f040-firmware-and-timing-architecture.md) · Commit: `50e2714`*

Show the repeatable **Wayfinder loop** (start a fresh conversation with `/wayfinder <issue-url>`, resolve one frontier ticket, update `## Decisions so far` on `#1`, close the ticket):

1. **Interactive Panel Ergonomics via Throwaway Prototypes (`04`, `08`, `09`)**
   - Building a live browser HTML/SVG prototype (`prototype/panel-ux-34hp`) to feel out 34 HP live-techno ergonomics before touching CAD.
   - Defining front-panel aesthetic/finish (`08`) and verifying the 12-jack top-row spacing with CV IN (`09`).
2. **Electrical, MCU, Mechanical & Power Architecture (`05`, `06`, `07`, `10`, `11`)**
   - Locking MIDI & analog sync I/O (`05`) and trigger/accent/MIDI electrical interfaces (`06`).
   - Selecting the **PY32F040** MCU and I/O expansion (`07`).
   - Defining the 34 HP PCB mechanical stack-up (`10`) and Eurorack power supply / rail budget (`11`).
3. **Firmware Architecture & Domain Glossary (`12`)**
   - Specifying the PY32F040 timing engine and Flash persistence (`12`) and capturing shared vocabulary in [`GLOSSARY.md`](../../GLOSSARY.md).
   - **Key takeaway:** Notice the session health metrics in [`traces/manifest.json`](../../traces/manifest.json)—every single Wayfinder session (`04`–`12`) stayed under 12% context pressure with an **A** health grade (94–100) and 3–11 user turns.

---

## Part 4 — Locking the BOM & Generating Code-First Schematics

*Traces: [`13`](../../traces/transcripts/13-lock-k8-seq-bom-footprints-and-panel-drills.md) + subagent [`13a`](../../traces/transcripts/13a-subagent-bom-footprints-helper.md) · Commits: `dad31e4`, `522ab06`, `23c8e8f`*

1. **Verifying Real Parts Before Drawing Wires**
   - Locking LCSC/JLCPCB PCBA parts, Tayda THT parts, custom footprints, and panel drills in [`docs/research/bom-lock-and-footprints.md`](../research/bom-lock-and-footprints.md) (delegating datasheet/footprint verification to subagent `13a`).
2. **Circuit-as-Code with SKiDL → KiCad 10 Schematic**
   - Authoring [`hardware/k8_seq.py`](../../hardware/k8_seq.py) to emit `k8_seq.net`, [`hardware/jlcpcb_bom.csv`](../../hardware/jlcpcb_bom.csv), and [`hardware/tayda_tht_bom.csv`](../../hardware/tayda_tht_bom.csv).
   - Generating a clean, wired A3 KiCad 10 schematic ([`hardware/generate_schematic.py`](../../hardware/generate_schematic.py) → `hardware/k8_seq.kicad_sch`) with ERC verification and 100% netlist parity.

---

## Part 5 — Programmatic 4-Layer PCB Layout, Routing & Verification

*Traces: [`14`](../../traces/transcripts/14-k8-seq-pcb-layout-and-routing.md) · Commits: `60bebca`, `0ec6f46`, `a41c845`*

1. **Hand-Off Prompt Design**
   - How session `14` opened with a self-contained hand-off prompt pointing to the authoritative inputs (`k8_seq.net`, `bom-lock-and-footprints.md`) and five hardware skills (`kicad-pcbnew-layout`, `kicad-silkscreen-markup`, `kicad`, `emc`, `jlcpcb`).
2. **Scripted Placement, Routing, Silkscreen & Fab Outputs**
   - Driving KiCad 10's `pcbnew` API via [`hardware/generate_pcb.py`](../../hardware/generate_pcb.py) to produce `hardware/k8_seq.kicad_pcb`, test points, collision-free silkscreen, and `hardware/fab/` Gerbers/CPL/BOM.
3. **Managing a Heavy Execution Session**
   - Contrasting session `14` (221 stored messages, 1 compaction, 51% peak context, 261k output tokens, 7 tool failures recovered) with the lightweight planning sessions—and why locking every decision *before* entering PCB layout kept execution convergent.

---

## Part 6 — Retrospectives, Metrics & Reusing the Playbook

*Source: [`traces/manifest.json`](../../traces/manifest.json) + `agentsview`*

1. **By the Numbers**
   - Token & turn breakdown across Setup (`01`–`02`), Wayfinder Design (`03`–`12`), and Execution (`13`–`14`).
2. **Reusable Patterns for Hardware & Systems Projects**
   - Keep planning sessions short and ticket-scoped; use throwaway browser prototypes for physical ergonomics; verify parts/footprints before netlists; automate ERC/DRC/EMC gates.
3. **Appendix: Capturing Your Own Build Traces**
   - Brief pointer to `agentsview` for exporting redacted session traces as source material for technical write-ups.
