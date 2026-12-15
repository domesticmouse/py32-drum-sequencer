# Part 4 — Locking the BOM, Circuit-as-Code with SKiDL & Automated ERC

*Traces: [`13-lock-k8-seq-bom-footprints-and-panel-drills.md`](../../traces/transcripts/13-lock-k8-seq-bom-footprints-and-panel-drills.md) + subagent [`13a`](../../traces/transcripts/13a-subagent-bom-footprints-helper.md) · Commits: `dad31e4`, `522ab06`, `23c8e8f`*

Up until this point, we hadn't written a single line of hardware code. Twelve sessions in, everything lived in GitHub Issues, research reports, a glossary, and a throwaway browser mockup.

[Session 13](../../traces/transcripts/13-lock-k8-seq-bom-footprints-and-panel-drills.md) is where the project crosses the threshold from **Pillar 1 (define)** into **Pillars 2 and 3 (build in code, verify with tools)**. In one morning, we locked every real part number and footprint, expressed the entire 286-component K8-SEQ circuit in Python using SKiDL, generated a wired single-sheet A3 KiCad 10 schematic, and proved both clean with automated Electrical Rules Checks and 100% netlist parity.

---

## One Last Research Gate: Locking Real Parts Before Drawing Wires

Session 13 started the same way as the nine sessions before it: `/wayfinder https://github.com/domesticmouse/py32-drum-sequencer/issues/1`. Only one frontier ticket remained on Map [#1](https://github.com/domesticmouse/py32-drum-sequencer/issues/1): [#14 — Verify and lock complete JLCPCB PCBA + Tayda THT BOM, footprints, and panel drills](https://github.com/domesticmouse/py32-drum-sequencer/issues/14).

Rather than clogging the main session with stock queries and footprint audits, the agent spun up background subagent [`13a`](../../traces/transcripts/13a-subagent-bom-footprints-helper.md) (47k output tokens, 188k peak context, grade `A`). Fifty minutes later, [`docs/research/bom-lock-and-footprints.md`](../research/bom-lock-and-footprints.md) landed on `main` (`dad31e4`) with every part verified against live stock and KiCad 10's local libraries:

- **JLCPCB Economic PCBA (`B.Cu` SMD):** 43 unique lines (`31` Basic + `12` Extended), 211–212 placements per board, **\$6.83/board** in parts + **\$7.20/board** in Extended feeder fees at qty 5. Every single passive (171 placements) landed on high-stock Basic parts, with zero QFN/BGA packages and `≥ 0.5 mm` pitch throughout.
- **Tayda Electronics THT (`F.Cu` + `B.Cu`):** 18 SKUs, **\$17.52/board**, bringing the combined component + feeder BOM to **\$31.55/board** (before bare PCB fab, PCBA base fee, and shipping).

Even better were the four practical catches flagged *before* writing any circuit code:

1. **Dodging a low-stock resistor:** The initially planned `330 Ω` resistor (`C23138`) only had 100 pcs in stock, so it was swapped to a `300 Ω` 0603 Basic (`C23025`, 2.16M stock).
2. **Consolidating passives onto Basic feeders:** Buck feedback (`75 kΩ` / `10 kΩ`) and the USB-C shield RC (`1 MΩ ∥ 10 nF`) were aligned to Basic parts to avoid paying unnecessary Extended feeder fees.
3. **Catching a 7-segment Z-height trap:** Locked the `A-1605` machined SIP socket (`~4.2 mm` height → `11.4 mm` flush inside the `11.6 mm` front-panel cutout) instead of `A-196` (`8.5 mm`), and flagged `A-5156` (`13.0 mm`) to sample alongside `A-5146` (`9.5 mm`) for tact switch cap protrusion.
4. **Protecting isolated MIDI:** Flagged the `MIDI IN` front-panel hole as NPTH with `≥ 1.0 mm` copper pullback so the grounded front panel can't short the isolated MIDI sleeve.

With [#14](https://github.com/domesticmouse/py32-drum-sequencer/issues/14) closed, `Not yet specified` on [#1](https://github.com/domesticmouse/py32-drum-sequencer/issues/1) was finally empty. I asked `whats next?`, read the options, and typed two words:

```text
close & skidl
```

---

## Pillar 2: Expressing the Circuit *in Code* with SKiDL

Why write a Eurorack circuit in Python instead of clicking wires together in a schematic editor? Because an AI coding agent is far better at writing, refactoring, linting, and diffing structured Python than it is at manipulating a GUI—and Python lets you treat hardware sub-blocks like software modules.

Using the `skidl` skill, the agent closed [#1](https://github.com/domesticmouse/py32-drum-sequencer/issues/1) and built [`hardware/k8_seq.py`](../../hardware/k8_seq.py) (`41 KB`, `ruff`-clean), structured as composable `@subcircuit` functions:

- **Power & regulation:** Shrouded 10-pin Eurorack IDC input protection, [`TPS54302DDCR`](../../datasheets/TPS54302DDCR_3A_4.5_to_28V_Input_EMI_Friendly_integrated_switch_synchronous_step-down.pdf) `+5 V` buck, and [`ME6211C33M5G-N`](../../datasheets/ME6211C33M5G-N_-40℃~+150℃_1_120mV@(100mA)_3.3V_500mA_50uVrms_60uA_6V_70dB@(1kHz)_Fixed_Over.pdf) `3.3 V` LDO.
- **USB-C & debug:** `TYPE-C-31-M-12`, [`USBLC6-2SC6`](../../datasheets/USBLC6-2SC6_Very_low_capacitance_ESD_protection_diode_2_data-line_SOT-23-6.pdf) ESD protection, [`CH340X`](../../datasheets/CH340X_-20℃~+70℃_2Mbps_3.3V、5V_USB_2.0_USB_to_serial、USB_to_Parallel_MSOP-10_USB.pdf) one-click UART ISP, and horizontal 5-pin SWD.
- **Analog outputs & CV IN:** `3×` [`TL074HIPWR`](../../datasheets/TL074HIPWR_Quad_Low-Noise_JFET-Input_Operational_Amplifiers_DIP-14_SOIC-14.pdf) on `±12 V` driving the four triggers, four active push-pull accents, `CLK OUT`, and buffered `CV IN`.
- **MIDI & sync inputs:** Isolated TRS Type A `MIDI IN` via [`TLP2361`](../../datasheets/TLP2361(TPL_E_-40℃~+125℃_1_1.5V_1.6mA_10mA_10mA_15Mbps_2.7V~5.5V_20kV_us_20mW_3.75kV_5V_6V.pdf), `MIDI OUT`, and [`74HC14D`](../../datasheets/74HC14D_653_Hex_inverter_schmitt_trigger.pdf) Schmitt-trigger clock/reset inputs.
- **Front-panel UI chains:** `7×` [`74HC595D`](../../datasheets/74HC595D_118_8-bit_serial_in_out_Shift_Register_3-State_Outputs.pdf) driving the 24 bi-colour LEDs + 3-digit 7-segment display, and `4×` [`74HC165D`](../../datasheets/74HC165D_653_-40℃~+125℃_1_28ns@6V_50pF_2V~6V_35MHz_500mW_74HC_8_Parallel_or_Serial_to.pdf) scanning the 24 tact switches + `EDIT/PERF` toggle.
- **MCU core:** [`PY32F040C1BT6`](../../datasheets/PY32F040C1BT6_QFP-48(7x7)_Microcontrollers_(MCU_MPU_SOC)_ROHS.pdf) with its `8 MHz` [`X50328MSB2GI`](../../datasheets/X50328MSB2GI_Crystal_8MHz_±10ppm_20pF_SMD5032-2P.pdf) HSE crystal.

Alongside the Python netlist, it authored **5 custom KiCad 10 footprints** in `hardware/K8_SEQ.pretty/`—matching the exact datasheet pad dimensions for the `FXL0530` buck inductor, `TS-1187A` SMD tact switch, Dailywell `2M` sub-mini toggle, `A-376` 3-digit 7-segment display, and `WQP419GR` stereo TRS MIDI jack.

### The Datasheet Catch That Saved the First Prototype

If you ever wonder whether verifying against actual component datasheets matters, look at what happened during SKiDL capture:

1. **Not STM32 pin-compatible!** Many hobbyists assume Puya's `PY32` LQFP-48 parts mirror STM32F0/F1 power pins. Checking page 26 of Puya's official [`PY32F040C1BT6` datasheet](../../datasheets/PY32F040C1BT6_QFP-48(7x7)_Microcontrollers_(MCU_MPU_SOC)_ROHS.pdf) revealed that pins `1`, `35`, and `36` are **`PF9`**, **`PF5`**, and **`PF6`**—*not* `VDD`/`VSS`/`VDD`. Wiring them STM32-style would have dead-shorted the power rails on power-up.
2. **Zero-collision peripheral mapping:** Checking alternate functions in [#13](https://github.com/domesticmouse/py32-drum-sequencer/issues/13) placed `SPI1` on `PB3/PB4/PB5` so it didn't collide with `TIM3_CH1–CH4` (`PA6`, `PA7`, `PB0`, `PB1`) driving the four `281.25 kHz` `ACC` PWM outputs.

Running SKiDL's Electrical Rules Check (`hardware/k8_seq.erc`) gave us our first machine verification gate: **`0 errors, 0 warnings`**, emitting `hardware/k8_seq.net`, [`hardware/jlcpcb_bom.csv`](../../hardware/jlcpcb_bom.csv) (43 unique lines, 211 SMD placements), and [`hardware/tayda_tht_bom.csv`](../../hardware/tayda_tht_bom.csv) (74 PCB-mounted THT parts). Everything landed on `main` in `522ab06`.

---

## Pillar 3: Generating a Wired A3 Schematic & Proving 100% Netlist Parity

A raw `.net` file is enough for a PCB router, but it's terrible for a human trying to review or debug a circuit. My next prompt was four words:

```text
commit and generate A3 schematic
```

Using the `kicad-schematic-layout` skill, the agent wrote a second deterministic Python generator—[`hardware/generate_schematic.py`](../../hardware/generate_schematic.py) (`64 KB`, `ruff check` and `ruff format --check` clean)—plus a project symbol library ([`hardware/K8_SEQ.kicad_sym`](../../hardware/K8_SEQ.kicad_sym), including a `CH340X_3V3` symbol with pin 10 `V3` configured as `power_in` for 3.3 V operation) to emit [`hardware/k8_seq.kicad_sch`](../../hardware/k8_seq.kicad_sch) across **7 labelled functional zones**:

![Wired A3 KiCad 10 schematic for K8-SEQ across 7 functional zones](assets/k8_seq.svg)

Then came the automated verification gates before committing (`23c8e8f`):

- **KiCad 10 ERC (`kicad-cli sch erc`):** **`0` errors, `0` warnings.**
- **Netlist parity:** **286 / 286 components** and **239 / 239 nets** matched `hardware/k8_seq.net` **100%**, with `0` missing library symbols.
- **`PWR_FLAG` isolation:** **`0` leaks** across `k8_seq.net`, `k8_seq_bom.xml`, `jlcpcb_bom.csv`, and `tayda_tht_bom.csv` (so no phantom `PWR_FLAG` parts sneak into the JLCPCB order).
- **Visual inspection:** Exported the full A3 sheet to PDF/PNG and inspected all seven zones for legibility and overlap.

---

## Knowing When to Close the Tab: The Hand-Off Prompt

Look at the session health metrics for Session 13 in [`traces/manifest.json`](../../traces/manifest.json): **126,564 output tokens**, **291k peak context** (29%), **3 tool errors**, and a health grade drop from `A` to **`B (87)`**.

That was the cue. Session 13 had done heavy lifting—locking the BOM, authoring 5 footprints, writing 105 KB of Python across `k8_seq.py` and `generate_schematic.py`, and verifying ERC—and trying to cram a 4-layer PCB layout into the same context window would have invited drift.

Instead of pushing on, I asked one last question before committing `23c8e8f`:

```text
Please give me the prompt for laying out the PCB so I can run it in a new conversation
```

The agent distilled every authoritative file path, coordinate, stack-up rule, and required verification gate into a single self-contained hand-off prompt (you can read it verbatim at the end of [Trace 13](../../traces/transcripts/13-lock-k8-seq-bom-footprints-and-panel-drills.md)). That one habit—ending a heavy execution session by asking the agent to write the opening brief for the *next* fresh session—is what set up **Part 5**, where we script, visually review, route, and DRC-verify the 4-layer PCB.
