# Eurorack Power Supply & Rail Budget

| Field | Value |
| --- | --- |
| **Session ID** | `antigravity:a74f4054-bf5e-469e-ba94-01250741e40b` |
| **Agent / Model** | `antigravity` / `gemini-4-neon` |
| **Started (UTC)** | `2026-12-14T07:12:06.072592Z` |
| **Ended (UTC)** | `2026-12-14T07:48:58Z` |
| **Messages** | 6 visible (3 user, 28 total stored) |
| **Tokens** | 22,776 output / 91,704 peak context |
| **Health** | A (100) |
| **Raw Export** | [`../raw/11-eurorack-power-supply-and-rail-budget.jsonl`](../raw/11-eurorack-power-supply-and-rail-budget.jsonl) |

**Tool Calls:** Bash: 34, Read: 8

---

## 1. User (ordinal 0 — 2026-12-14 07:12:06Z)

/wayfinder  https://github.com/domesticmouse/py32-drum-sequencer/issues/1

## 2. Assistant (ordinal 45 — 2026-12-14 07:21:34Z)

I've claimed **[Specify Eurorack power supply, regulation, and rail current budget](https://github.com/domesticmouse/py32-drum-sequencer/issues/12)** (the first open frontier ticket on [34 HP Eurorack Techno Drum Sequencer — Hardware & Firmware Design Spec](https://github.com/domesticmouse/py32-drum-sequencer/issues/1)) and pulled the live JLCPCB/LCSC stock and load specs from the locked electrical ([Specify Trigger, Accent, and MIDI electrical interfaces](https://github.com/domesticmouse/py32-drum-sequencer/issues/7)), digital ([Select exact Puya PY32 MCU, programming architecture, and I/O expansion](https://github.com/domesticmouse/py32-drum-sequencer/issues/8)), and mechanical ([Design PCB mechanical architecture and 34 HP stack-up](https://github.com/domesticmouse/py32-drum-sequencer/issues/11)) decisions.

### Baseline Rail Current Budget (from locked loads)
- **`VDD_3V3` load:** `PY32F040` (~15–20 mA) + `CH340X` (~5–20 mA) + `12×` 74HC logic ICs (~5 mA) + `24× A-1076` LEDs via `330 Ω` (~48 mA typ / ~94 mA all-on) + `3-digit 7-seg` 1/3 mux via `220 Ω` (~28 mA typ / ~46 mA `"8.8.8."`) + `TLP2361` & `MIDI OUT` (~5–8 mA) → **~106 mA typical / ~193 mA worst-case peak** (200 mA design budget).
- **`+12 V` analog load:** `3× TL074H` quiescent (~11.3 mA) + 9 patched outputs into 10–100 kΩ (< 10 mA) → **~15–25 mA normal** (~110 mA if all 9 outputs simultaneously shorted to GND via `1 kΩ`).
- **`-12 V` analog load:** `3× TL074H` quiescent only (outputs swing `0–10.56 V`, never negative) → **~11–15 mA max**.
- **USB `VBUS` (bench-only):** Draws only `VDD_3V3` → **~106 mA typical / ~193 mA peak** (safely within standard `500 mA` USB 2.0).

---

### Round 1 — Frontier Decisions

❓ **Q1** - **Eurorack 10-pin IDC entry protection, filtering, and THT bulk caps**:
For the shrouded 2×5 power header on `B.Cu` (`-12 V` stripe down), should we use:
- **Reverse-polarity protection**: **`B5819W`** (`C8598`, SOD-123, 1 A / 40 V, JLCPCB Basic — Konstruct-8 house part) — or **`1N5819WS`** (`C191023`, SOD-323, Basic, reusing the exact USB OR-ing diode) — rather than MOSFETs (`~0.35 V` drop still leaves `> 1.0 V` headroom for `TL074H` to hit `+10.56 V`).
- **Series filtering**: Replace the classic `10 Ω` resistor on `+12 V` (which would drop `> 1 V` and run hot under digital load/faults) with **`BLM18PG121SN1D`** (`C14709`, `0603`, `120 Ω @ 100 MHz`, `2 A`, `50 mΩ`, **JLCPCB Basic**) ferrite beads splitting `+12 V` into isolated **`+12V_ANA`** (`3× TL074H`) and **`+12V_DIG`** (regulator input), plus a third bead (or `10 Ω`) on `-12V_ANA`.
- **Bulk electrolytics**: **Tayda THT `47 µF / 25–35 V` radial electrolytics** mounted on **`B.Cu`** right beside the 10-pin power header (since standard `5 × 11 mm` radial caps clear the `≤ 28 mm` skiff depth on `B.Cu`, whereas on `F.Cu` they would exceed the `10.0 mm` panel datum).

➡️ **Yes — `1N5819WS` (`C191023`, Basic, unifying the diode BOM with USB OR-ing) + `BLM18PG121SN1D` (`C14709`, Basic) splitting `+12V_ANA` / `+12V_DIG` / `-12V_ANA` + Tayda THT `47 µF / 35 V` radial caps on `B.Cu` next to the 10-pin header.**

---

❓ **Q2** - **`+12 V → +5 V` regulation topology (Buck vs. Linear)**:
At `~193 mA` peak (`~106 mA` typical), a linear `+12 V → +5 V` drop burns **`1.32 W` peak** (`0.73 W` typ) and draws the full `~220 mA` peak from `+12 V`. A synchronous buck converter cuts `+12 V` total module draw to **`~68 mA` typical / `~120 mA` peak** and dissipates only `~0.14 W`.
Should we use **`TPS54302DDCR`** (`C311983`, TSOT-23-6, 4.5–28 V in, 3 A synchronous buck, 400 kHz, 70k in stock, `$0.26`, Extended) + **`FXL0530-100-M`** (`C177248`, `10 µH` shielded molded inductor, 253k in stock, `$0.11`, Extended) to step `+12V_DIG → +5.0 V` ahead of the dual-`1N5819WS` OR-ing diodes?

➡️ **Yes — `TPS54302DDCR` (`C311983`) + `FXL0530-100-M` (`C177248`, `10 µH`) bucking `+12V_DIG → +5.0 V`.**

---

❓ **Q3** - **`3.3 V` LDO behind the dual-`1N5819WS` OR-ing diodes**:
After the `1N5819WS` OR-ing diode (`~0.35 V` drop), the LDO input is `~4.65 V` from the `+5 V` buck, or as low as **`~4.40 V`** if a laptop/hub USB `VBUS` sags to `4.75 V`.
- **Option A (`ME6211C33M5G-N`, `C82942`, SOT-23-5, 500 mA, `$0.06`, 148k stock, Extended)**: Ultra-low `~0.25 V` dropout at `200 mA` (rock-solid even on saggy `4.75 V` USB `VBUS`), `0.27 W` peak dissipation (`~0.15 W` typical), `1` Extended feeder fee.
- **Option B (`AMS1117-3.3`, `C6186`, SOT-223, 1 A, `$0.21`, 771k stock, JLCPCB Basic)**: Zero feeder fee and cooler SOT-223 package, but `1.1 V` dropout sits right on the edge (`4.40 − 3.30 = 1.10 V`) on a sagging USB port.

➡️ **Yes — Option A: `ME6211C33M5G-N` (`C82942`) for guaranteed stability on both Eurorack `+5 V` and saggy USB-C `VBUS`.**

---

❓ **Q4** - **Ground partitioning, USB-C shield grounding, and `VBUS` polyfuse**:
Building on the solid unbroken `In1.Cu` `GND` plane locked in [Design PCB mechanical architecture and 34 HP stack-up](https://github.com/domesticmouse/py32-drum-sequencer/issues/11):
- **Ground strategy**: Keep `In1.Cu` completely unbroken (no ground splits) and enforce **spatial partitioning** — upper analog band (`Y = 30–50 mm`) for `±12 V` / `TL074H`, mid/lower digital zone (`Y = 50–105 mm`) with a tight local buck `GND` loop stitched to `In1.Cu`, and `MIDI IN` sleeve kept floating/isolated.
- **USB-C metal shield**: Tie to `GND` via a **`1 MΩ ∥ 4.7 nF` RC network** (`0603` Basic) with a DNP `0 Ω` jumper footprint so DC ground loops are blocked while ESD/RF bleeds safely.
- **`VBUS` polyfuse**: **`JK-nSMD050-30`** (`C720075`, `1206`, `500 mA` hold / `1 A` trip, `30 V`, 558k in stock, `$0.03`, Extended) ahead of the `VBUS` `1N5819WS` OR-ing diode.

➡️ **Yes — solid `In1.Cu` `GND` with spatial partitioning, `1 MΩ ∥ 4.7 nF` (+ DNP `0 Ω`) USB-C shield tie, and `JK-nSMD050-30` (`C720075`) `VBUS` polyfuse.**

## 3. User (ordinal 46 — 2026-12-14 07:30:33Z)

yes

## 4. Assistant (ordinal 57 — 2026-12-14 07:47:45Z)

Resolved and closed **[Specify Eurorack power supply, regulation, and rail current budget](https://github.com/domesticmouse/py32-drum-sequencer/issues/12)** and updated **[34 HP Eurorack Techno Drum Sequencer — Hardware & Firmware Design Spec](https://github.com/domesticmouse/py32-drum-sequencer/issues/1)**:

- **Recorded resolution** on [Specify Eurorack power supply, regulation, and rail current budget](https://github.com/domesticmouse/py32-drum-sequencer/issues/12):
  - `1N5819WS` (`C191023`, Basic) `±12 V` reverse-polarity protection + `3× BLM18PG121SN1D` (`C14709`, Basic) splitting `+12V_ANA` / `+12V_DIG` / `-12V_ANA` + `2×` Tayda THT `47 µF / 35 V` bulk caps on `B.Cu`.
  - `TPS54302DDCR` (`C311983`) + `FXL0530-100-M` (`C177248`, `10 µH`) `+12V_DIG → +5.0 V` synchronous buck OR'd with `JK-nSMD050-30` (`C720075` `500 mA` PPTC)-fused USB `VBUS` via dual `1N5819WS` into `ME6211C33M5G-N` (`C82942`) `3.3 V` LDO.
  - Rail budget: `~68 mA` typ / `~120 mA` peak `+12 V`, `~11–15 mA` `-12 V`, `~106 mA` typ / `~193 mA` peak `VDD_3V3` (`< 0.41 W` total regulator heat), solid `In1.Cu` `GND` with spatial partitioning + `1 MΩ ∥ 4.7 nF` (+ DNP `0 Ω`) USB-C shield tie.
- **Graduated the final fog item** out of `## Not yet specified` into a new child ticket: **[Verify and lock complete JLCPCB PCBA + Tayda THT BOM, footprints, and panel drills](https://github.com/domesticmouse/py32-drum-sequencer/issues/14)** (`wayfinder:research`).

### Remaining Frontier (11 / 13 complete, zero fog remaining)
1. [Specify PY32F040 firmware architecture, timing engine, and Flash persistence](https://github.com/domesticmouse/py32-drum-sequencer/issues/13) (`wayfinder:grilling`)
2. [Verify and lock complete JLCPCB PCBA + Tayda THT BOM, footprints, and panel drills](https://github.com/domesticmouse/py32-drum-sequencer/issues/14) (`wayfinder:research`)

Run `/wayfinder https://github.com/domesticmouse/py32-drum-sequencer/issues/1` in a fresh session when you're ready for the next ticket.

## 5. User (ordinal 58 — 2026-12-14 07:47:56Z)

/rename-tab

## 6. Assistant (ordinal 69 — 2026-12-14 07:48:33Z)

Renamed this tab to **Eurorack Power Supply & Rail Budget**.
