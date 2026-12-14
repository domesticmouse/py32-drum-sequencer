# Tutorial Outline: Building a 4-Layer Eurorack Drum Sequencer in Code with AI

## The Thesis

Building something real with AI—even in an unfamiliar domain like a 4-layer Eurorack PCB—comes down to three steps:

1. **Define what you're building with the help of AI** (`/wayfinder`, parallel research, and throwaway prototypes).
2. **Figure out how to build the thing *in code*** (Python scripts emitting netlists, wired schematics, and routed PCBs instead of hand-clicking through a GUI).
3. **Find tools that verify that code's output** (SKiDL ERC, KiCad's `kicad-cli` ERC/DRC, EMC and JLCPCB DFM analysers)—paired with **rendered visual previews** so a human can check what automated rules can't (ergonomics, connector access, and feel).

Running underneath all three steps is a practical enabler: **agent skills**. Installing domain and workflow skills up front is what teaches the AI *how* to express a hardware design in code and *which* verifiers to run against it, rather than guessing APIs or skipping checks.

## The Concrete Build

This tutorial walks through how **K8-SEQ** (a 34 HP Eurorack techno drum sequencer built around a Puya PY32F040 MCU, JLCPCB PCBA, and Tayda THT controls) went from a blank repository to a wired KiCad 10 schematic, a routed 4-layer PCB, and a JLCPCB fabrication package across **14 focused sessions** (83 human turns, 4 subagents, 781k output tokens)—using the captured [AgentsView traces](../../traces/README.md) and git history as primary evidence.

---

## Part 1 — Equipping the Agent: Skills & External Memory

*Thesis link: **The enabler** — giving the AI domain craft and durable state before designing anything.*  
*Traces: [`01`](../../traces/transcripts/01-install-project-hardware-and-workflow-skills.md), [`02`](../../traces/transcripts/02-setup-matt-pocock-skills.md) · Commits: `7485acd`, `824c3e1`*

1. **Installing Domain & Workflow Skills**
   - Installing the hardware pack (`skidl`, `kicad`, `kicad-schematic-layout`, `kicad-pcbnew-layout`, `kicad-silkscreen-markup`, `lcsc`, `jlcpcb`, `emc`, `eurorack-panel`) alongside Matt Pocock's workflow skills (`wayfinder`, `research`, `prototype`, `domain-modeling`).
   - Pinning installed skills in [`skills-lock.json`](../../skills-lock.json).
2. **Wiring Up External Memory**
   - Running `/setup-matt-pocock-skills` to generate [`AGENTS.md`](../../AGENTS.md) and `docs/agents/` (GitHub Issues via `gh`, five-role triage labels, and single-context domain docs).
   - **Why it matters:** Treating GitHub Issues, `GLOSSARY.md`, and `docs/research/` as the repo's working memory lets every subsequent session start fresh at low context pressure.

---

## Part 2 — Pillar 1 (Part A): Charting the Design Space with `/wayfinder` & Parallel Research

*Thesis link: **Define what you're building** — lock constraints and gather ground-truth facts before making architecture calls.*  
*Traces: [`03`](../../traces/transcripts/03-eurorack-drum-sequencer-design.md) + subagents [`03a`](../../traces/transcripts/03a-subagent-konstruct-8-drum-voice-researcher.md), [`03b`](../../traces/transcripts/03b-subagent-py32-mcu-usb-c-researcher.md), [`03c`](../../traces/transcripts/03c-subagent-tayda-tht-parts-researcher.md) · Commits: `2d313cd`, `c96768b`*

1. **Locking the Destination & Standing Constraints**
   - Opening with a single `/wayfinder` prompt: 34 HP Eurorack drum sequencer, 4 voices (kick, snare, FM, hi-hat) with trigger + accent, TRS Type A MIDI I/O, JLCPCB PCBA + Tayda THT.
   - Separating standing constraints (PY32 family, Eurorack 3U/34 HP, fab split) from open design questions on GitHub Issue `#1`.
2. **Fanning Out Parallel Research Subagents**
   - Launching 3 isolated subagents to produce checked-in research reports before picking a single part:
     - [`docs/research/konstruct-8-drum-voices.md`](../research/konstruct-8-drum-voices.md) — target drum voice trigger/accent thresholds.
     - [`docs/research/py32-mcus-usbc.md`](../research/py32-mcus-usbc.md) — PY32 variants, JLCPCB stock, and USB-C considerations.
     - [`docs/research/tayda-tht-controls.md`](../research/tayda-tht-controls.md) — Thonkiconn jacks, switches, encoders, LEDs, and footprints.
   - **Why it matters:** Research lands in Markdown once and gets cited by every downstream session, avoiding repeated web searches and conflicting assumptions.

---

## Part 3 — Pillar 1 (Part B): One Ticket per Session & Visual Ergonomics

*Thesis link: **Define what you're building** + **human-in-the-loop visual verification** before touching CAD.*  
*Traces: [`04`](../../traces/transcripts/04-34-hp-panel-ux-prototype.md)–[`12`](../../traces/transcripts/12-py32f040-firmware-and-timing-architecture.md) · Commit: `50e2714`*

Walk through the repeatable **Wayfinder loop** (fresh conversation → `/wayfinder <issue-url>` → resolve one frontier ticket → update `## Decisions so far` on `#1` → close ticket):

1. **Testing Physical Ergonomics in a Browser (`04`, `08`, `09`)**
   - Building a throwaway HTML/SVG browser prototype (`prototype/panel-ux-34hp`) to test 34 HP live-techno ergonomics before committing to drill coordinates.
   - Locking front-panel finish/aesthetic (`08`) and verifying 12-jack top-row spacing with CV IN (`09`).
2. **Resolving Electrical, MCU, Mechanical & Power Decisions (`05`, `06`, `07`, `10`, `11`)**
   - Locking MIDI & analog sync I/O (`05`) and trigger/accent/MIDI electrical interfaces (`06`).
   - Selecting the **PY32F040** MCU and I/O expansion (`07`).
   - Defining the 34 HP PCB mechanical stack-up (`10`) and Eurorack power supply / rail budget (`11`).
3. **Firmware Architecture & Shared Vocabulary (`12`)**
   - Specifying the PY32F040 timing engine and Flash persistence (`12`) and recording shared domain terms in [`GLOSSARY.md`](../../GLOSSARY.md).
   - **Evidence from the traces:** Across all 9 Wayfinder sessions (`04`–`12`), peak context stayed under 12%, health grades stayed **A** (94–100), and each ticket wrapped in 3–11 user turns.

---

## Part 4 — Pillars 2 & 3 (Schematic): Parts Lock, Circuit-as-Code & ERC

*Thesis link: **Build it in code** + **verify the output** — real parts, SKiDL netlists, wired A3 schematics, and automated ERC.*  
*Traces: [`13`](../../traces/transcripts/13-lock-k8-seq-bom-footprints-and-panel-drills.md) + subagent [`13a`](../../traces/transcripts/13a-subagent-bom-footprints-helper.md) · Commits: `dad31e4`, `522ab06`, `23c8e8f`*

1. **Verifying Real Parts & Footprints Before Drawing Wires**
   - Locking LCSC/JLCPCB PCBA parts, Tayda THT parts, custom footprints, and panel drills in [`docs/research/bom-lock-and-footprints.md`](../research/bom-lock-and-footprints.md) (delegating datasheet and footprint checks to subagent `13a`).
2. **Expressing the Circuit in Code (SKiDL → KiCad 10 Schematic)**
   - Authoring [`hardware/k8_seq.py`](../../hardware/k8_seq.py) to generate `k8_seq.net`, [`hardware/jlcpcb_bom.csv`](../../hardware/jlcpcb_bom.csv), and [`hardware/tayda_tht_bom.csv`](../../hardware/tayda_tht_bom.csv).
   - Running [`hardware/generate_schematic.py`](../../hardware/generate_schematic.py) to emit a clean, wired A3 KiCad 10 schematic (`hardware/k8_seq.kicad_sch`).
3. **Machine Verification Gates**
   - Gating the schematic on SKiDL ERC, `kicad-cli sch erc`, and 100% netlist parity—turning electrical correctness into a fast, repeatable check.

---

## Part 5 — Pillars 2 & 3 (PCB): Scripted 4-Layer Layout, Visual Reviews & DRC Loops

*Thesis link: **Build it in code** + **verify with both machines and human eyes** until the board converges.*  
*Traces: [`14`](../../traces/transcripts/14-k8-seq-pcb-layout-and-routing.md) · Commits: `60bebca`, `0ec6f46`, `a41c845`*

1. **The Hand-Off Prompt**
   - Opening session `14` with a self-contained hand-off pointing to the authoritative inputs (`k8_seq.net`, `bom-lock-and-footprints.md`) and five hardware skills (`kicad-pcbnew-layout`, `kicad-silkscreen-markup`, `kicad`, `emc`, `jlcpcb`).
2. **Placement First, Visual Check Before Routing**
   - Generating placement-only renders (`placement_top.png`, `placement_bottom.png`) via [`hardware/generate_pcb.py`](../../hardware/generate_pcb.py) so a human could spot physical issues—like re-orienting the `J3` SWD header for unobstructed access—before burning time on routing.
3. **Iterating Against Automated Verifiers (The Honest Middle)**
   - Showing the real work of convergence: 221 stored messages, 1 compaction, 7 tool failures recovered, routing corridor tweaks, and repeated `kicad-cli pcb drc` runs until hitting **0 errors, 0 unconnected items**, followed by collision-free silkscreen, `kicad`/`emc` pre-fab checks, and `hardware/fab/` Gerbers/CPL/BOM.
   - **Why it converged:** Every design decision was already locked before session `14` began, and every code change was immediately tested against KiCad's DRC rather than eyeballed.

---

## Part 6 — Retrospectives, Numbers & Reusing the Playbook

*Source: [`traces/manifest.json`](../../traces/manifest.json) + `agentsview`*

1. **By the Numbers**
   - Contrasting Setup (`01`–`02`), Wayfinder Design (`03`–`12`), and Code/Verification Execution (`13`–`14`) across turns, tokens, context pressure, and tool failures.
2. **Applying the Three-Step Pattern Beyond Hardware**
   - How *Define with AI → Build in code → Verify with tools (+ visual checks)* transfers to any domain where you can replace manual GUI clicking with code and objective linters/verifiers.
3. **Appendix: Capturing Your Own Build Traces**
   - Using `agentsview` to export redacted session traces so your write-up stays grounded in what actually happened, bumps and all.
