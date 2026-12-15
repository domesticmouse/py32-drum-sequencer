# Part 5 — Scripted 4-Layer PCB Layout, Visual Reviews & DRC Loops

*Trace: [`14-k8-seq-pcb-layout-and-routing.md`](../../traces/transcripts/14-k8-seq-pcb-layout-and-routing.md) · Commits: `60bebca`, `0ec6f46`, `a41c845`*

If Parts 1 through 3 were calm, short planning sessions—3 to 11 turns, under 12% context, nine straight `A` grades—[Session 14](../../traces/transcripts/14-k8-seq-pcb-layout-and-routing.md) is the opposite: **221 stored messages, 1 compaction, 7 tool errors, 260,954 output tokens, and ~25 routing iterations** to take 239 nets and 901 pad connections to `0` DRC errors.

And yet it converged cleanly in a single session, without drifting off spec. Two things made that possible: every design decision was already locked before the tab opened, and every change to [`hardware/generate_pcb.py`](../../hardware/generate_pcb.py) was immediately judged by **both human eyes and KiCad's DRC**.

---

## Opening with a Self-Contained Hand-Off

I opened a brand-new tab at `10:50Z` and pasted the hand-off prompt Session 13 had written for me—pointing straight at `hardware/k8_seq.net`, [`docs/research/bom-lock-and-footprints.md`](../research/bom-lock-and-footprints.md), closed GitHub issues [#5](https://github.com/domesticmouse/py32-drum-sequencer/issues/5), [#9](https://github.com/domesticmouse/py32-drum-sequencer/issues/9), [#10](https://github.com/domesticmouse/py32-drum-sequencer/issues/10), [#11](https://github.com/domesticmouse/py32-drum-sequencer/issues/11), [#12](https://github.com/domesticmouse/py32-drum-sequencer/issues/12), and [#13](https://github.com/domesticmouse/py32-drum-sequencer/issues/13), and five hardware skills (`kicad-pcbnew-layout`, `kicad-silkscreen-markup`, `kicad`, `emc`, `jlcpcb`).

Then, two minutes after the agent kicked off its first build, I stepped on the brakes:

```text
actually, can I get you to stop once you have laid out where the major components are so I can review?
```

That pause turned out to be worth hours of rework.

---

## Visual Verification Before Routing: Four Catches DRC Would Never Make

The agent added a `--place-only` stop to [`hardware/generate_pcb.py`](../../hardware/generate_pcb.py) and rendered `placement_top.png` and `placement_bottom.png` (`0` courtyard or THT-pad overlaps). Inspecting the bottom placement preview immediately surfaced four physical, practical issues that a rule checker would have happily waved through:

1. **Right-edge recessed `J3` SWD header:** In the first placement, the 5-pin right-angle SWD header pointed straight into `R51`/`R52`. When the agent suggested rotating it to face the bottom edge, I pushed back:
   > *"I'd like J3 edge aligned for ease of access to the pins, but recessed enough that I'm not going to short the power pin with something else. The bottom edge seems like a poor choice with my aluminium mounting racks."*
   Moving `J3` to the right edge, recessed `2.44 mm` inside the PCB (`4.80 mm` inside the 34 HP panel envelope), gave an unobstructed plug-in path clear of both aluminium rails.
2. **Dead-centre MCU (`U21`):** Moving [`PY32F040C1BT6`](../../datasheets/PY32F040C1BT6_QFP-48(7x7)_Microcontrollers_(MCU_MPU_SOC)_ROHS.pdf) out of the bottom bay into an open central pocket between `RV1` and `RV2` roughly halved trace lengths to the top `TL074H` op-amps, pots, encoder, and both shift-register corridors.
3. **Thermal pour room around `U1` and `U2`:** Shifting the power entry (`J1`, bulk caps, ferrites) left opened up a `44 × 21 mm` bay around [`TPS54302DDCR`](../../datasheets/TPS54302DDCR_3A_4.5_to_28V_Input_EMI_Friendly_integrated_switch_synchronous_step-down.pdf) and [`ME6211C33M5G-N`](../../datasheets/ME6211C33M5G-N_-40℃~+150℃_1_120mV@(100mA)_3.3V_500mA_50uVrms_60uA_6V_70dB@(1kHz)_Fixed_Over.pdf) for dedicated `B.Cu` thermal copper pours stitched into `In1.Cu`.
4. **18 bring-up test points (`TP1–TP18`):** Looking at the bottom preview, something felt missing:
   > *"What I'm also not seeing on this board is test points. I'd be expecting a fair number of test points for initial board bring up testing."*
   Two minutes later, 18 DNP `1.5 mm` SMD test pads—7 power rails (`TP1–TP7`), a 6-pad logic-analyser strip (`NRST`, `SPI1_SCK/MOSI/MISO`, `LED_LATCH`, `BTN_LOAD`), and 5 analog/MIDI probes—were synced back into `k8_seq.py`, `k8_seq.net`, and `k8_seq.kicad_sch` at zero BOM/CPL cost.

![Bottom placement preview after centring U21, recessing J3 SWD, and adding 18 bring-up test pads](../../analysis/placement_bottom.png)

With the floorplan looking right, I typed `lgtm` and let the router loose.

---

## The Honest Middle: Watching a Scripted Router Converge Against KiCad DRC

It did **not** pass on the first run—or the tenth. Between `11:24Z` and `12:50Z`, [Trace 14](../../traces/transcripts/14-k8-seq-pcb-layout-and-routing.md) reads like a live lab notebook of an agent debugging its own Python PCB router against `kicad-cli pcb drc`:

- **Early passes (`11:24Z`–`11:46Z`):** Started with 45° flared escapes and weighted A* routing, hit congestion in the shift-register corridors, and pivoted to a 4-connected orthogonal Manhattan router (`0.55/0.30 mm` vias).
- **Negotiated-congestion PathFinder (`11:52Z`–`12:34Z`):** Upgraded the router inside [`hardware/generate_pcb.py`](../../hardware/generate_pcb.py) to a negotiated-congestion PathFinder loop, tuning via-to-via clearance halos, JLCPCB 4-layer rules (`0.135 mm` signal traces, `0.105 mm` clearance), and moving passive plane vias post-route so `F.Cu` stayed open.
- **The final push (`12:36Z`–`12:50Z`):** Down to 23 overlap errors → 5 clearance errors + 2 `hole_to_hole` warnings → **0 DRC violations** with a single stubborn unconnected net (`SR595_CHAIN_3_4`) → added a gentle zero-drop fallback → **PASS**.

This is the exact payoff of Pillars 2 and 3 working together. Because the layout lived in Python (`hardware/generate_pcb.py`, `84 KB`, `ruff`-clean) and `kicad-cli pcb drc` gave a crisp pass/fail count on every iteration, the agent could keep refining its routing algorithm until every single constraint held simultaneously.

### Final Automated Verification Gates (`60bebca`)

| Check | Result | Highlights |
| --- | --- | --- |
| **KiCad 10 DRC** (`--severity-all --refill-zones`) | **PASS — `0` errors, `0` warnings, `0` unconnected** | All 239 nets / 901 pad connections routed cleanly. |
| **Silkscreen Audit** (`silk_annotator.py --inspect`) | **PASS** | `302/302` non-fiducial footprints labelled, `0` overlaps, `0` pad/keepout/QR hits, `5 × 5 mm` JLCPCB QR placeholder, `B.Fab` fab notes. |
| **PCB & Cross-Analysis** (`kicad` skill) | **0 errors** | `routing_complete: True`, `0` via-in-pad (`VP-001`), `0` board-edge/courtyard/fiducial errors. |
| **Gerber Completeness** (`hardware/fab/`) | **PASS — complete, 0 errors** | All 11 layers + PTH/NPTH drills in `k8_seq_gerbers.zip`, plus 211/211 exact BOM/CPL parity in `k8_seq_bom_jlcpcb.csv` and `k8_seq_cpl_jlcpcb.csv`. |
| **EMC Pre-Compliance** (`emc` skill) | **Triaged — 0 blocking defects** | Including one amusing false positive: `ES-002` flagged the 7-segment display's MPN `ESD-036UR3BW-CCS1` just because it starts with `ESD`! |

![Final routed 4-layer K8-SEQ PCB — Top (F.Cu) THT controls and silkscreen](../../analysis/top.png)

![Final routed 4-layer K8-SEQ PCB — Bottom (B.Cu) single-sided SMD PCBA, silkscreen, and TP1-TP18](../../analysis/bottom.png)

---

## Interrogating the Finished Board Like a Peer Engineer

One of my favourite parts of working with an AI accomplice on hardware happens *after* DRC hits zero: you can stare at `top.png` and `bottom.png` and ask genuine engineering questions about the board you just built.

Looking through the final renders, three things jumped out at me:

1. ***"i'm curious why B.Cu is not gnd filled"*** — Because `In1.Cu` is already a solid unbroken `GND` plane right underneath, leaving `B.Cu` unflooded (outside the `U1`/`U2` thermal pours) avoids narrow copper slivers between `0.50 mm` traces, makes bring-up probing around `TP1–TP18` cleaner, and avoids uneven thermal wicking on `0603` passives during reflow.
2. ***"i'm also curious why the traces on one side are horizontal and the other side are vertical. it would make more sense to me that the two sides have opposite diagonals"*** — Turns out opposite ±45° diagonals are a real EDA technique (**X-architecture**), and both give 90° low-crosstalk crossings, but because our jacks, shift registers, and `LQFP-48` pins form rectangular axis-aligned corridors, horizontal/vertical **Manhattan routing** packs tightly at minimum pitch without losing channel width at the board edges.
3. ***"I see there are lots of voids on F.Cu. Is it worth filling these voids with vias?"*** — No: `In1.Cu` sits `~0.2 mm` underneath, so dropping extra `GND` vias just to rescue tiny `F.Cu` dead-copper pockets would only perforate `In2.Cu`'s power pours for zero electrical gain at audio and `≤ 8 MHz` SPI speeds.

A quick repository hygiene pass (`0ec6f46`, `a41c845`) committed the placement PNGs, reverted KiCad's local `.kicad_prl`, and added `analysis/*.json` (like the 8 MB schematic dump) and `skidl_REPL.*` to `.gitignore` so the repo stays lean while remaining 100% reproducible.

---

In **Part 6**, we'll step back and look at the whole build by the numbers—turns, tokens, context pressure, and what transfers directly to your own software or hardware projects.
