# Part 3 — One Ticket per Session: Iterative Architecture & Visual Ergonomics

*Traces: [`04`](../../traces/transcripts/04-34-hp-panel-ux-prototype.md)–[`12`](../../traces/transcripts/12-py32f040-firmware-and-timing-architecture.md) · Commit: `50e2714`*

Once the research reports were sitting on `main`, the next four hours looked almost boringly rhythmic—and that turned out to be the secret to the whole build.

Between `04:08Z` and `08:08Z`, I opened **nine fresh tabs**, one after another. Every single one started with the exact same prompt:

```text
/wayfinder https://github.com/domesticmouse/py32-drum-sequencer/issues/1
```

A good chunk of these sessions weren't even run from my desk—I ran them from my phone using Antigravity's remote control feature. Because each ticket is a short, focused back-and-forth with clear choices, agentic hardware development can, and does, happen while walking my dog Rocky.

Each session read the current state from GitHub Issue [#1](https://github.com/domesticmouse/py32-drum-sequencer/issues/1), picked up the next unblocked frontier ticket, worked through *one* slice of the design with me, recorded the locked spec on that ticket, updated `## Decisions so far` on [#1](https://github.com/domesticmouse/py32-drum-sequencer/issues/1), closed the issue, and stopped.

If you've ever watched a long AI chat degrade into amnesia around turn 40, look at what the one-ticket-per-session loop produced in [`traces/manifest.json`](../../traces/manifest.json) (every issue link below holds the full requirement and decision record captured by the Antigravity harness):

| Trace | Issue | Focus | User Turns | Peak Context | Health |
| --- | :---: | --- | ---: | ---: | :---: |
| [`04`](../../traces/transcripts/04-34-hp-panel-ux-prototype.md) | [#5](https://github.com/domesticmouse/py32-drum-sequencer/issues/5) | 34 HP Panel UX Prototype | 8 | 10.3% | A (100) |
| [`05`](../../traces/transcripts/05-wayfinder-midi-and-analog-sync-io.md) | [#6](https://github.com/domesticmouse/py32-drum-sequencer/issues/6) | MIDI & Analog Sync I/O | 4 | 6.8% | A (100) |
| [`06`](../../traces/transcripts/06-trigger-accent-and-midi-electrical-interfaces.md) | [#7](https://github.com/domesticmouse/py32-drum-sequencer/issues/7) | Trigger, Accent & MIDI Electrical | 11 | 10.5% | A (94) |
| [`07`](../../traces/transcripts/07-select-py32f040-mcu-and-io-expansion.md) | [#8](https://github.com/domesticmouse/py32-drum-sequencer/issues/8) | PY32F040 MCU & I/O Expansion | 3 | 10.0% | A (100) |
| [`08`](../../traces/transcripts/08-wayfinder-front-panel-aesthetic-and-finish.md) | [#9](https://github.com/domesticmouse/py32-drum-sequencer/issues/9) | Front Panel Aesthetic & Finish | 4 | 7.4% | A (100) |
| [`09`](../../traces/transcripts/09-wayfinder-12-jack-34hp-panel-prototype.md) | [#10](https://github.com/domesticmouse/py32-drum-sequencer/issues/10) | 12-Jack 34 HP Spacing Verification | 4 | 11.7% | A (100) |
| [`10`](../../traces/transcripts/10-34-hp-pcb-mechanical-architecture.md) | [#11](https://github.com/domesticmouse/py32-drum-sequencer/issues/11) | 34 HP PCB Mechanical Stack-Up | 4 | 8.3% | A (100) |
| [`11`](../../traces/transcripts/11-eurorack-power-supply-and-rail-budget.md) | [#12](https://github.com/domesticmouse/py32-drum-sequencer/issues/12) | Eurorack Power & Rail Budget | 3 | 9.2% | A (100) |
| [`12`](../../traces/transcripts/12-py32f040-firmware-and-timing-architecture.md) | [#13](https://github.com/domesticmouse/py32-drum-sequencer/issues/13) | PY32F040 Firmware & Timing | 4 | 9.1% | A (100) |

Nine architectural domains resolved in **45 user turns total**, never once crossing **12% context pressure**, with nine straight **A** health grades.

---

## Human-in-the-Loop Visual Verification Before Touching CAD (`04`, `08`, `09`)

Automated verifiers like KiCad's DRC are brilliant at catching shorted nets and clearance violations, but they have no idea whether a 34 HP Eurorack front panel feels cramped when you're jamming live techno in a dimly lit room.

That's why [Session 04](../../traces/transcripts/04-34-hp-panel-ux-prototype.md) ([#5](https://github.com/domesticmouse/py32-drum-sequencer/issues/5), tagged `wayfinder:prototype`) didn't start in KiCad—it started in the browser. The agent built a throwaway interactive HTML/SVG mockup ([`docs/prototypes/prototype-panel-ux.html`](../prototypes/prototype-panel-ux.html), originally parked on `prototype/panel-ux-34hp` and brought onto `main` for this tutorial) and opened it in my browser.

Seeing the panel at real scale immediately shook loose physical constraints no amount of Markdown tables would have caught:

> *"I like C, but a few required changes. Eurorack jacks across the top or grouped top right. This module goes in the left end of the bottom row of the DIY EDU Drum synth. The MIDI jacks should be bottom left or split bottom left in, bottom right..."*

For context, K8-SEQ is sized to sit at the left end of the bottom row alongside the drum voices from the [Erica Synths mki x es.EDU DIY Drum Synth](https://www.ericasynths.lv/shop/diy-kits-1/)—specifically my SMD/Eurorack rebuild in [`domesticmouse/konstruct-8-modules`](https://github.com/domesticmouse/konstruct-8-modules). That rack geometry explains both the 34 HP width and why the Eurorack jacks belong along the top edge, where patch cables rise cleanly up to the drum voices instead of draping across the live step buttons.

<!-- TODO: add image of the all-in-one drum synth module from domesticmouse/konstruct-8-modules -->

A couple of turns later I asked: *"show me what a 3 digit 7 segment display would look like"*. Five minutes later we had locked **`C1-7SEG`**: three dedicated knobs (`TEMPO`, `SWING`, `PROB`), a `PARAM` push-encoder paired with a 3-digit 0.36" 7-segment display, a `2×8` step grid, and a right-hand Performance Wing (`PLAY`, `MUTE`, `ROLL`, `ACC`).

Better still, when [Session 05](../../traces/transcripts/05-wayfinder-midi-and-analog-sync-io.md) ([#6](https://github.com/domesticmouse/py32-drum-sequencer/issues/6)) raised the idea of adding an analog `CV IN` jack (bumping the top row from 11 jacks to 12), I didn't guess whether it would fit—I back-burnered the call until I could see it:

> *"An analog CV input sounds useful as well. Requires a prototype to confirm if I have space."*

That spawned a dedicated verification ticket ([#10](https://github.com/domesticmouse/py32-drum-sequencer/issues/10)) so the question wouldn't get lost while we handled electrical interfaces and MCU selection. After [Session 08](../../traces/transcripts/08-wayfinder-front-panel-aesthetic-and-finish.md) ([#9](https://github.com/domesticmouse/py32-drum-sequencer/issues/9)) locked the front-panel finish in a single slash command (`/eurorack-brutalist-panel` → 1.6 mm JLCPCB FR-4, Matte Black solder mask + ENIG Gold + White Silkscreen), [Session 09](../../traces/transcripts/09-wayfinder-12-jack-34hp-panel-prototype.md) reopened [`prototype-panel-ux.html`](../prototypes/prototype-panel-ux.html) in the browser with three layout variants (`12A`, `12B`, `11+1`) navigable via arrow keys. I clicked through them and locked **`C1-7SEG-12B`**: a grouped 12-jack top row at `Y = 23.00 mm` with `12.70 mm` Doepfer intra-group pitch.

![Interactive 34 HP panel mockup showing Variant C1-7SEG-12B](assets/panel-ux-c1-7seg-12b.png)

That throwaway browser file saved us from discovering a jack-spacing collision *after* laying out a 4-layer board.

---

## Steering the AI When Your Own Craft Knows Better (`06`)

It's tempting to tell a tidy story where the AI proposes perfection and the human just types `yes`. [Session 06](../../traces/transcripts/06-trigger-accent-and-midi-electrical-interfaces.md) ([#7](https://github.com/domesticmouse/py32-drum-sequencer/issues/7) — Trigger, Accent, and MIDI electrical interfaces) is a good reminder that the human still drives the bus.

Two small moments in that trace stand out:

1. **Pacing the conversation:** Early in Session 06, the agent bundled too many electrical questions together. I pushed back in six words: *"q1: B. Ask one question at a time"*. From there, the back-and-forth settled into a crisp, focused cadence.
2. **Bringing house-part intuition:** When the agent started speccing output buffers, I interrupted with a simple question:
   > *"Do we not have TL074H's on this board already? I almost always have TL07Hs in my designs."*
   And a few turns later: *"would using the TL074H in this design help?"*

That single nudge unified the analog output stage around **`3× TL074H`** (`C4370424`, TSSOP-14—already a Konstruct-8 house part; see the [TL074HIPWR datasheet](../../datasheets/TL074HIPWR_Quad_Low-Noise_JFET-Input_Operational_Amplifiers_DIP-14_SOIC-14.pdf), synced alongside the rest of the board's component datasheets in [`datasheets/`](../../datasheets/manifest.json)) running on `±12 V` to drive all four triggers, accents, and `CLK OUT` cleanly without introducing extra BOM line items.

---

## Locking the Rest of the Stack (`07`, `10`, `11`, `12`)

With the ergonomics, I/O, and analog interfaces settled, the remaining four Wayfinder tickets snapped together fast—3 to 4 user turns each:

- **Digital core ([Session 07](../../traces/transcripts/07-select-py32f040-mcu-and-io-expansion.md), [#8](https://github.com/domesticmouse/py32-drum-sequencer/issues/8)):** Locked the **`PY32F040C1BT6`** (`C42442610`, LQFP-48 0.5 mm, 72 MHz, 128 KB Flash / 16 KB RAM) on JLCPCB Economic PCBA with `CH340X` USB-C UART ISP and external HSE crystal.
- **Mechanical stack-up ([Session 10](../../traces/transcripts/10-34-hp-pcb-mechanical-architecture.md), [#11](https://github.com/domesticmouse/py32-drum-sequencer/issues/11)):** Locked a single unified `168.0 × 108.0 mm` **4-layer** PCB (`F.Cu` THT-only, `B.Cu` all SMDs), `≤ 28 mm` skiff depth, `10.0 mm` PCB-to-panel datum, and zero extra front-panel screws (relying on the 19 panel bushings plus internal compression standoffs).
- **Power budget ([Session 11](../../traces/transcripts/11-eurorack-power-supply-and-rail-budget.md), [#12](https://github.com/domesticmouse/py32-drum-sequencer/issues/12)):** Locked the shrouded 10-pin Eurorack IDC input protection, regulation, and rail current budget.
- **Firmware timing & shared language ([Session 12](../../traces/transcripts/12-py32f040-firmware-and-timing-architecture.md), [#13](https://github.com/domesticmouse/py32-drum-sequencer/issues/13)):** Locked the `TIM2` timing engine—including pre-settling `ACC` PWM `500 µs` early on internal clock (zero latency) versus latching reactively on external clock/MIDI—and committed [`GLOSSARY.md`](../../GLOSSARY.md) (`50e2714`) so every downstream script and doc uses the exact same names (`Voice`, `Pattern`, `Step`, `Trigger`, `Accent`, `Roll`, `EDIT Mode`, `PERF Mode`, `Performance Wing`, `PARAM Menu`).

---

## Ready to Build in Code

At `08:08Z`, Pillar 1 was finished. Every open question on GitHub Issue [#1](https://github.com/domesticmouse/py32-drum-sequencer/issues/1) was resolved and indexed, the panel ergonomics had been visually checked in a browser, and we hadn't touched a single KiCad file yet.

In **Part 4**, we cross over into Pillars 2 and 3—locking every real LCSC and Tayda part number, expressing the entire K8-SEQ circuit in Python with SKiDL, and generating a wired A3 KiCad 10 schematic gated by automated ERC and 100% netlist parity.
