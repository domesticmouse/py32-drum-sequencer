# Part 2 — Charting the Design Space with `/wayfinder` & Parallel Research

*Traces: [`03-eurorack-drum-sequencer-design.md`](../../traces/transcripts/03-eurorack-drum-sequencer-design.md) + subagents [`03a`](../../traces/transcripts/03a-subagent-konstruct-8-drum-voice-researcher.md), [`03b`](../../traces/transcripts/03b-subagent-py32-mcu-usb-c-researcher.md), [`03c`](../../traces/transcripts/03c-subagent-tayda-tht-parts-researcher.md) · Commits: `2d313cd`, `c96768b`*

The fastest way to burn a weekend on a hardware project is to start drawing a schematic before you actually know what you're building. You pick a microcontroller that turns out to be out of stock at JLCPCB, wire up `3.3 V` triggers for drum voices that expect `+10 V`, or discover halfway through layout that your switches and jacks sit at two different heights behind the front panel.

This is where Pillar 1 of the thesis—**define what you're building with the help of AI**—earns its keep. While this series follows a very specific, non-mass-market build—a 34 HP Eurorack drum sequencer—the process itself is widely applicable. The fact that a single person can go from a two-sentence sketch to prototype PCBs ready for JLCPCB manufacturing changes what's possible in interesting ways.

Instead of diving straight into Python or KiCad, [Session 03](../../traces/transcripts/03-eurorack-drum-sequencer-design.md) spent 35 minutes doing two things: turning a rough idea into a dependency graph of GitHub Issues, and fanning out three parallel research subagents to collect ground-truth hardware facts before a single architecture decision was made.

---

## Starting with Two Rough Sentences

A big shift when working this way is realising that the engineer's main job is now **context management**. Because most of the domain knowledge lives in skills—loaded into context only when needed—you no longer have to finely polish a giant upfront prompt. With Matt Pocock's `/wayfinder` in hand, you only need to sketch the initial direction and let the human-in-the-loop Q&A and automated research refine it.

I opened a fresh tab and gave `/wayfinder` everything I had in my head:

```text
/wayfinder I'd like to design a 34 hp Eurorack drum sequencer for four drum voices
(kick drum, snare, fm, hi hat) that take both trigger and accented inputs. I'm also
thinking about adding TSR A Midi input and output. I want to use JLCPCB PCBA and
Tayda parts for THT.
```

What happened next is why I like `/wayfinder` so much for exploratory work. Rather than immediately generating a 2,000-word spec full of unverified assumptions, the agent asked **five sharp scoping questions** over eight minutes (`03:33Z`–`03:41Z`), separating *standing constraints* from *open decisions*:

1. **Destination (`Q1`):** Should this map end at a build-ready hardware + firmware design spec, keeping schematic capture, PCB layout, and firmware coding outside the map? → **Yes.** (Keeping specification separate from execution stops the scope from ballooning.)
2. **MCU family & programming (`Q2`):** Lock the JLCPCB-stocked Puya PY32 family? → **Yes**, and this prompt shook loose three constraints I hadn't mentioned yet: *edge-mounted horizontal SWD pins, USB-C for programming, and a shrouded 10-pin Eurorack IDC power header*.
3. **Sequencer paradigm (`Q3`):** The agent proposed a classic 16-step TR-style sequencer. Here I pushed back:
   > *"I'd like to leave this as a HITL discussion topic. I'd like to explore options for a playable drum synth UI with SVG mockups and suggested play styles. Fwiw, the design goal is for being able to play various techno styles on this sequencer. So not so much a program a sequence and forget, more a live instrument."*
   That single correction became one of the defining design principles of K8-SEQ—and it's a great example of **back-burnering** with Wayfinder. Instead of forcing a UI decision on the spot before I had the time and spoons to think it through, we spun it off into a dedicated interactive prototype ticket ([#5](https://github.com/domesticmouse/py32-drum-sequencer/issues/5)) so it would wait for me with visual mockups when I was ready.
4. **Target drum voices (`Q4`):** Generic Eurorack triggers, or specific modules? → Specific modules: my own companion repo, [`domesticmouse/konstruct-8-modules`](https://github.com/domesticmouse/konstruct-8-modules) (derived from the Konstruct-8 DIY EDU Analog Drum Synth Voices).
5. **Out of scope (`Q5`):** No onboard audio generation, no pressure-sensitive pads, and keep PCB stack-up/panel aesthetics as open tickets on the map. → **Yes.**

Six user messages total. No rambling, no premature part numbers, and already the big unknowns were staring right back at us.

---

## Turning Unknowns into a GitHub Issue Graph

With those five answers locked, the agent created **Map Issue [#1](https://github.com/domesticmouse/py32-drum-sequencer/issues/1)** (*34 HP Eurorack Techno Drum Sequencer — Hardware & Firmware Design Spec*) and wired up the initial dependency graph using native GitHub issue dependencies (click through any of these issues to see the colour in how the Antigravity harness captures requirements and records decisions):

- **AFK Research (unblocked — dispatched immediately to subagents):**
  - [#2](https://github.com/domesticmouse/py32-drum-sequencer/issues/2) — Research Konstruct-8 drum voice trigger and accent input specs
  - [#3](https://github.com/domesticmouse/py32-drum-sequencer/issues/3) — Research JLCPCB-stocked Puya PY32 MCUs and USB-C programming options
  - [#4](https://github.com/domesticmouse/py32-drum-sequencer/issues/4) — Research Tayda Electronics THT controls, LEDs, and jacks for 34 HP Eurorack
- **Human-in-the-Loop Frontier (ready for the next sessions):**
  - [#5](https://github.com/domesticmouse/py32-drum-sequencer/issues/5) — Explore playable live techno drum sequencer UX and 34 HP SVG panel mockups (`wayfinder:prototype`)
  - [#6](https://github.com/domesticmouse/py32-drum-sequencer/issues/6) — Define MIDI (TRS Type A) and analog sync I/O scope and behaviour (`wayfinder:grilling`)
- **Blocked Downstream Tickets:**
  - [#7](https://github.com/domesticmouse/py32-drum-sequencer/issues/7) — Specify Trigger, Accent, and MIDI electrical interfaces *(waits on [#2](https://github.com/domesticmouse/py32-drum-sequencer/issues/2) and [#6](https://github.com/domesticmouse/py32-drum-sequencer/issues/6))*
  - [#8](https://github.com/domesticmouse/py32-drum-sequencer/issues/8) — Select exact Puya PY32 MCU, programming architecture, and I/O expansion *(waits on [#3](https://github.com/domesticmouse/py32-drum-sequencer/issues/3), [#4](https://github.com/domesticmouse/py32-drum-sequencer/issues/4), [#5](https://github.com/domesticmouse/py32-drum-sequencer/issues/5), and [#6](https://github.com/domesticmouse/py32-drum-sequencer/issues/6))*

Notice how clean that separation is. The agent didn't ask me to sit there guessing MCU pinouts or trigger voltages while it chatted. Anything that could be answered by reading primary sources (datasheets, schematics, JLCPCB stock, Tayda SKUs) became an **AFK research ticket**. Anything requiring taste, ergonomics, or musical judgement became a **HITL ticket**.

---

## Three Parallel Subagents, Three Bugs Avoided Before Drawing a Single Wire

At `03:44:20Z`, the parent session launched all three research subagents in parallel in isolated git worktrees. Twenty minutes later, all three had checked in detailed Markdown reports on `main` (`2d313cd`, `c96768b`), closed their issues, and updated `## Decisions so far` on Map [#1](https://github.com/domesticmouse/py32-drum-sequencer/issues/1).

Each subagent caught something that would have bitten us badly if we had winged it:

### 1. Konstruct-8 Drum Voice Specs ([`03a`](../../traces/transcripts/03a-subagent-konstruct-8-drum-voice-researcher.md) · [#2](https://github.com/domesticmouse/py32-drum-sequencer/issues/2) → [`docs/research/konstruct-8-drum-voices.md`](../research/konstruct-8-drum-voices.md))
The subagent cloned `domesticmouse/konstruct-8-modules` and inspected the actual voice circuits.
- **What it caught:** Raw `3.3 V` MCU outputs are unusable here. All four voices need **`+8–10 V`** (`≥ 1 ms`) rising-edge triggers, and active push-pull `ACC` CV reaching **`+10–11 V`** for 100% FM Drum accent (Kick, Snare, and Hi-Hat saturate around `~5.6 V`).
- **Bonus save:** Pulsing `ACC` back to `0 V` at idle avoids reverse-$V_{EBO}$ false triggering on unfixed Snare boards. That's the sort of circuit-level gotcha you only catch by reading the actual schematics.

### 2. JLCPCB-Stocked PY32 MCUs & USB-C ([`03b`](../../traces/transcripts/03b-subagent-py32-mcu-usb-c-researcher.md) · [#3](https://github.com/domesticmouse/py32-drum-sequencer/issues/3) → [`docs/research/py32-mcus-usbc.md`](../research/py32-mcus-usbc.md))
The subagent checked live JLCPCB stock and assembly tier rules.
- **What it caught:** `PY32F072` was out of stock. `PY32F071C1BU6TR` (`C7434410`, `0.4 mm` pitch QFN-48) was in stock with native USB, *but* a `0.4 mm` QFN bumps you out of JLCPCB Economic PCBA into Standard PCBA.
- **The Economic PCBA path:** `PY32F040C1BT6` (`C42442610`, `0.5 mm` LQFP-48) paired with a `CH340X` (`C3035748`, zero-transistor one-click UART ISP) keeps the whole board on Economic PCBA—with an external HSE crystal recommended to stay within ±1% MIDI baud accuracy.

### 3. Tayda THT Controls & Mechanical Stack-Up ([`03c`](../../traces/transcripts/03c-subagent-tayda-tht-parts-researcher.md) · [#4](https://github.com/domesticmouse/py32-drum-sequencer/issues/4) → [`docs/research/tayda-tht-controls.md`](../research/tayda-tht-controls.md))
This one is a genuine eye-opener for what an agentic harness can do: the subagent didn't rely on stale training data—it fired up the **inbuilt web browser** to browse Tayda Electronics' live catalogue, inspect product pages, and audit real stocked SKUs, mechanical dimensions, and heights for a 34 HP panel.
- **What it caught:** A unified **`10.0 mm` PCB-to-panel datum** aligns QingPu mono (`A-7896`) and stereo TRS MIDI (`A-7897`) jacks, Alpha 9 mm pots (`A-5589`), Dailywell 2M sub-mini toggles (`A-6087`/`A-5290`), and 6×6 mm tact switches + 3 mm bi-colour LEDs (`A-1076`).
- **Two practical warnings:** Tayda sells jack nuts separately (`A-7899`/`A-7900`), carries no illuminated tact switches or mechanical keyswitches, and the Alpha EC11 encoder (`A-6331`) has a `6.5 mm` body height.

<!-- TODO: add screenshot of the inbuilt browser auditing Tayda Electronics parts -->

---

## Why Subagent Isolation Matters (Look at the Token Numbers)

There is a subtle engineering lesson buried in [`traces/manifest.json`](../../traces/manifest.json) for this session:

| Session | Role | Output Tokens | Peak Context | Health |
| --- | --- | ---: | ---: | :---: |
| `03` | Parent Wayfinder coordinator | 21,879 | 67,146 | A (100) |
| `03a` | Konstruct-8 researcher | 27,929 | 225,310 | A (100) |
| `03b` | PY32 & USB-C researcher | 27,898 | 241,831 | A (97) |
| `03c` | Tayda THT researcher | 17,808 | 87,468 | A (100) |

The three subagents chewed through **73,635 output tokens** and peaked at over **240k context** cloning repositories, reading schematics, and verifying parts—while the parent session stayed crisp at **67k peak context**, receiving only the distilled findings and three permanent Markdown files in `docs/research/`.

None of that research noise ever polluted a later conversation. Every session from `04` through `14` could simply read the concise reports on disk instead of burning tokens re-discovering whether `PY32F072` was in stock.

---

## Where We Stand

After one 35-minute Wayfinder session (6 human prompts):

- We have a shared design map on GitHub Issue [#1](https://github.com/domesticmouse/py32-drum-sequencer/issues/1) with real blocking dependencies.
- We have three primary-source research reports committed to `main` (`2d313cd`, `c96768b`).
- And the frontier is wide open for the fun part: **Part 3**, where we work through one ticket per fresh session—starting with a live, clickable 34 HP browser prototype to figure out how this techno drum sequencer should actually *feel* to play.
