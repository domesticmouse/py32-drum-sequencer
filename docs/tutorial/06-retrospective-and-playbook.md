# Part 6 — Retrospectives, Numbers & Reusing the Playbook

*Source: [`traces/manifest.json`](../../traces/manifest.json) · [`traces/README.md`](../../traces/README.md)*

When you finish a build like this, it's easy to walk away with a fuzzy impression of how the time was spent. Having every session captured in [`traces/manifest.json`](../../traces/manifest.json) lets us skip the guesswork and look straight at the ledger.

---

## By the Numbers

Across **18 captured sessions** (14 top-level conversations + 4 isolated subagents), taking **K8-SEQ** from a blank repository to a DRC-clean 4-layer PCB and JLCPCB fabrication package took **83 human turns**, **988 tool calls** (with 14 errors recovered), and **781,239 output tokens**:

| Phase | Sessions | User Turns | Share of Turns | Output Tokens | Share of Tokens | Max Peak Context | Tool Calls (Err) | Grades |
| --- | :---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| **Setup** (`01`–`02`) | 2 | 13 | 15.7% | 19,445 | 2.5% | 70k | 66 (0) | A |
| **Charting & Parallel Research** (`03`, `03a`–`03c`) | 4 | 6 | 7.2% | 95,514 | 12.2% | 242k | 173 (1) | A |
| **Iterative Wayfinder Architecture** (`04`–`12`) | 9 | 45 | 54.2% | 231,412 | 29.6% | 117k | 306 (2) | A |
| **BOM Lock, SKiDL & Schematic** (`13`, `13a`) | 2 | 7 | 8.4% | 173,914 | 22.3% | 291k | 190 (4) | A, B |
| **4-Layer PCB Layout & Verification** (`14`) | 1 | 12 | 14.5% | 260,954 | 33.4% | 509k | 253 (7) | B |
| **Total** | **18** | **83** | **100%** | **781,239** | **100%** | **509k** | **988 (14)** | **16 A, 2 B** |

One number jumps off the page:

- **77.1% of my human input (64 of 83 turns)** went into **setup and defining the product** (`01`–`12`)—where every single session stayed calm, crisp, and grade `A`.
- **55.7% of the AI's output tokens (434,868)** and **11 of the 14 tool errors** happened in the **final two sessions** (`13`–`14`), where just **19 human turns** steered the agent through writing Python circuit/PCB generators and looping against ERC and DRC until every constraint passed.

That inversion is the whole point of the three-step workflow. Spend your human attention up front—deciding what you want, checking physical ergonomics, and locking real parts—so that when you hand off to code generation, the machine can burn tokens converging against unambiguous verifiers instead of guessing what you meant.

---

## Five Habits That Transfer Beyond Hardware

You don't need to be building a Eurorack drum sequencer to reuse this playbook. Whether you're shipping a compiler pass, an infrastructure migration, or a mobile app, five habits did almost all the heavy lifting:

1. **Treat context management as the engineer's main job.**
   Move domain knowledge into project-scoped skills (`.agents/skills/`), move long-lived state into an issue tracker and `docs/research/`, and keep planning sessions short and single-ticket. You stop writing 500-word mega-prompts and start guiding crisp 4-turn conversations—even from your phone while walking the dog.
2. **Back-burner decisions freely.**
   When you don't have the time, spoons, or visual information to make a call (like 34 HP panel ergonomics in [#5](https://github.com/domesticmouse/py32-drum-sequencer/issues/5), or squeezing a 12th `CV IN` jack onto the top row in [#10](https://github.com/domesticmouse/py32-drum-sequencer/issues/10)), spin up a ticket and park it. Nothing gets forgotten, and you can come back to it with a throwaway prototype in hand.
3. **Express the build *in code* wherever you can.**
   Dragging traces in a GUI doesn't compose with an AI coding agent. Writing [`k8_seq.py`](../../hardware/k8_seq.py), [`generate_schematic.py`](../../hardware/generate_schematic.py), and [`generate_pcb.py`](../../hardware/generate_pcb.py) turned a physical 4-layer board into deterministic, lintable, diffable Python—which meant the agent could iterate on its own PathFinder router 25 times in 90 minutes without fat-fingering a single footprint coordinate.
4. **Pair automated verifiers with human visual checks.**
   Machine verification alone gives you inscrutable, rule-passing artefacts; human eyeballing alone gives you vibe-coded surprises. Combining `kicad-cli` ERC/DRC, netlist parity, silkscreen audits, and EMC analysers with browser SVG prototypes and rendered placement PNGs caught both the `PY32F040` power-pin trap *and* the `J3` SWD aluminium-rail collision.
5. **End heavy execution sessions with a hand-off prompt.**
   The moment a session's context starts climbing (`291k` at the end of Session 13), stop, commit, and ask the agent to distil the authoritative inputs and constraints into a clean prompt for a brand-new tab.

---

## What's Still Ahead for K8-SEQ

In the spirit of not pretending a project is "done" the second DRC hits zero: we have a verified, JLCPCB-ready 4-layer mainboard in [`hardware/fab/`](../../hardware/fab/), and a few real milestones still ahead:

- **Mated 34 HP Brutalist faceplate:** Tracked in [#15](https://github.com/domesticmouse/py32-drum-sequencer/issues/15)—generating the Matte Black + ENIG Gold + White Silkscreen front panel from `hardware/k8_seq.kicad_pcb` for JLCPCB fabrication (and closing this tutorial with the finished faceplate!).
- **Physical prototype bring-up:** Ordering the first batch of 5 boards from JLCPCB and THT parts from Tayda, verifying `B.Cu` CPL rotations in JLCPCB's 3D viewer, and probing those 18 DNP test points (`TP1–TP18`) on the bench.
- **PY32F040 C11 firmware:** Building the host-testable sequencer engine, `TIM2` timing/swing/roll scheduler, and Flash persistence specified in [#13](https://github.com/domesticmouse/py32-drum-sequencer/issues/13).

---

## Appendix: Capturing Your Own Build Traces with `agentsview`

Every quote, turn count, token total, and failure recovery in this series came straight from exported local session traces—not memory.

If you want to turn your own agentic builds into honest technical write-ups, [`agentsview`](https://github.com/wesm/agentsview) indexes local agent sessions into SQLite and exports snapshot-verified, secret-redacted JSONL transcripts:

```bash
# List sessions for a project chronologically
agentsview session list --project py32_drum_sequencer --include-children --sort started:asc --json

# Export one session with visible prose, display names, and tool summaries (secrets masked by default)
agentsview export conversations session <session-id> \
  --text-mode visible --display-names --tool-summaries
```

In this repo, all 18 captured sessions (both raw JSONL exports and rendered Markdown transcripts) live under [`traces/`](../../traces/README.md), with [`traces/manifest.json`](../../traces/manifest.json) tying the whole build timeline together.
