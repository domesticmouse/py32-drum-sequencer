# 34 HP PCB Mechanical Architecture

| Field | Value |
| --- | --- |
| **Session ID** | `antigravity:47f87031-45a8-4501-8daf-e92cb4716910` |
| **Agent / Model** | `antigravity` / `gemini-4-neon` |
| **Started (UTC)** | `2026-12-14T06:51:08.2304Z` |
| **Ended (UTC)** | `2026-12-14T07:11:50Z` |
| **Messages** | 8 visible (4 user, 27 total stored) |
| **Tokens** | 19,731 output / 83,278 peak context |
| **Health** | A (100) |
| **Raw Export** | [`../raw/10-34-hp-pcb-mechanical-architecture.jsonl`](../raw/10-34-hp-pcb-mechanical-architecture.jsonl) |

**Tool Calls:** Bash: 17, Read: 8, Write: 2

---

## 1. User (ordinal 0 — 2026-12-14 06:51:08Z)

/wayfinder  https://github.com/domesticmouse/py32-drum-sequencer/issues/1

## 2. Assistant (ordinal 30 — 2026-12-14 06:52:43Z)

Claimed [Design PCB mechanical architecture and 34 HP stack-up](https://github.com/domesticmouse/py32-drum-sequencer/issues/11) from [34 HP Eurorack Techno Drum Sequencer — Hardware & Firmware Design Spec](https://github.com/domesticmouse/py32-drum-sequencer/issues/1).

From the locked `C1-7SEG-12B` panel geometry (`172.72 × 128.50 mm`, top jack row at `Y = 23.0 mm`, bottom MIDI jacks at `Y = 110.5 mm`), all panel controls fit comfortably inside a centered **`168.0 × 108.0 mm`** board envelope (`10.25 mm` top/bottom Eurorack rail-lip clearance, `2.36 mm` side clearance).

Here is **Round 1** of the mechanical architecture frontier (layer stack and exact edge-connector layout will follow in Round 2 once topology is locked):

❓ **Q1** - **Board topology (Single unified PCB vs. Dual-board sandwich)**: Because the `24×` bi-color LEDs, `24×` tact switches, and 3-digit 7-segment display require the `7× 74HC595D` and `4× 74HC165D` shift registers on the control board anyway (avoiding 80+ board-to-board header pins), the control PCB needs SMD assembly regardless. A **single unified `168 × 108 mm` PCB** (THT controls on `F.Cu`, all 18 SMD ICs + power + passives on `B.Cu`) eliminates a second JLCPCB PCBA setup fee, removes board-to-board headers/alignment risk, and keeps module depth ultra-shallow. Should we lock a **single unified 34 HP PCB**?

➡️ **Yes — single unified `168.0 × 108.0 mm` PCB** (all THT controls on `F.Cu`, all SMD parts on `B.Cu`).

---

❓ **Q2** - **Target skiff depth & programming port access**: Should we target a shallow **skiff-friendly depth (`≤ 28 mm` behind the panel)** with the **USB-C receptacle**, **horizontal 5-pin SWD header**, and fallback `RST`/`BOOT0` buttons accessible from the **rear PCB edge** (out-of-rack bench flashing, keeping the front panel 100% clean), rather than adding a front-panel USB-C cutout?

➡️ **Yes — `≤ 28 mm` skiff depth**, with USB-C, horizontal 5-pin SWD, and fallback `RST`/`BOOT0` on the rear PCB edge (no front-panel USB cutout).

---

❓ **Q3** - **`A-6331` encoder (`6.5 mm` body) and 3-digit `0.36"` 7-segment display (`~7.0 mm` body) alignment to the `10.0 mm` datum**: All jacks (`A-7896`/`A-7897`), pots (`A-5589`), toggle (`A-6087`), and capped tact switches (`A-5146` + `A-7596`/`A-7600`) natively match the `10.0 mm` PCB-to-panel-underside datum. For the two shorter parts:
- **7-segment display**: Mount on a **`~3.0–4.5 mm` low-profile female pin header / machined socket riser** so its face sits flush inside the `22.5 × 14.0 mm` gold-framed panel cutout (and stays replaceable).
- **`A-6331` encoder**: At `6.5 mm` body + `7.0 mm` bushing (`13.5 mm`), flat-mounting leaves only `1.9 mm` of M7 thread above a `1.6 mm` panel. Lifting it **`~1.5–2.0 mm`** during assembly (via a `1.6 mm` FR-4 / 3D-printed spacer or panel-jig solder) gives `~3.5 mm` of solid M7 nut engagement and prevents PCB flex when clicking the encoder switch.

Should we lock this riser + encoder-lift mounting strategy?

➡️ **Yes — socket riser for the 7-segment display (`~3.0–4.5 mm` lift to sit flush in the cutout) and a `1.6–2.0 mm` spacer/panel-jig lift for the `A-6331` encoder.**

---

❓ **Q4** - **Mechanical support under the `2×8` tactile switch grid**: The panel is already anchored by 14 threaded jacks (12 top, 2 bottom), 3 middle-row pots, 1 toggle, and 1 encoder — all right around the `2×8` step grid. To keep the Matte Black + ENIG Gold brutalist faceplate completely free of extra screw heads, should we rely on those 19 panel-mounted bushings (plus `2×` non-visible internal `10.0 mm` silicone/nylon compression bumpers or blind press-fit spacers resting against the rear of the panel if needed) rather than adding visible front-panel M3 standoff screws in the middle of the module?

➡️ **Yes — zero extra visible front-panel screws**; rely on the 19 panel-mounted bushings plus `2×` internal `10.0 mm` rear-side support pads/bumpers (no panel through-holes) under the `2×8` step grid to prevent PCB flex during live finger-drumming.

## 3. User (ordinal 31 — 2026-12-14 06:54:01Z)

/rename-tab

## 4. Assistant (ordinal 42 — 2026-12-14 06:54:41Z)

Renamed tab to **34 HP PCB Mechanical Architecture**.

Ready for your Round 1 answers (Q1–Q4 above) whenever you are!

## 5. User (ordinal 43 — 2026-12-14 06:57:06Z)

yes

## 6. Assistant (ordinal 44 — 2026-12-14 06:57:06Z)

Locked from Round 1:
- **Single unified `168.0 × 108.0 mm` PCB** (`F.Cu` THT-only, `B.Cu` all SMDs)
- **`≤ 28 mm` skiff depth** with rear-edge USB-C, horizontal 5-pin SWD, and fallback `RST`/`BOOT0`
- **`10.0 mm` PCB-to-panel datum** with `~3.0–4.5 mm` socket riser for the 3-digit 7-segment display and `1.6–2.0 mm` spacer/panel-jig lift for the `A-6331` encoder
- **Zero extra front-panel screws** (19 panel bushings + `2×` internal `10.0 mm` compression bumpers under the `2×8` step grid)

Here is **Round 2** (final frontier for this ticket):

❓ **Q1** - **PCB layer stack & JLCPCB Economic PCBA finish**: On a single `168.0 × 108.0 mm` board mixing a `72 MHz` MCU, `SPI` shift-register chains (`7× 74HC595D` + `4× 74HC165D`), `4× 187.5 kHz` PWM DACs, and `±12 V` `TL074H` outputs + `CV IN` ADC through a dense THT pad array, a **4-layer stack-up** (`1.6 mm` FR-4, standard Green soldermask, Lead-Free HASL, single-sided `B.Cu` JLCPCB Economic PCBA) gives us:
- `F.Cu`: THT control pads + signal routing
- `In1.Cu`: Solid unbroken `GND` plane (clean return paths, shields analog from digital switching noise)
- `In2.Cu`: Power pours (`+3.3 V`, `+12 V`, `-12 V`)
- `B.Cu`: All SMD components + local routing

Should we lock **4-layer (`1.6 mm` Green FR-4, Lead-Free HASL, single-sided `B.Cu` Economic PCBA)** instead of 2-layer?

➡️ **Yes — 4-layer (`F.Cu` signal/THT, `In1.Cu` solid `GND`, `In2.Cu` power pours, `B.Cu` single-sided SMD Economic PCBA), `1.6 mm` Green FR-4, Lead-Free HASL.**

---

❓ **Q2** - **Exact rear-edge placement of Power, USB-C, SWD, and `RST`/`BOOT0` on `B.Cu`**:
- **Shrouded 10-pin Eurorack power header**: Centered-low on `B.Cu` (`Y ≈ 96–102 mm`, vertical shrouded box header, `-12 V` red stripe facing **down**, clear of bottom `MIDI IN`/`MIDI OUT` jacks and bottom rail lip).
- **USB-C receptacle + recessed horizontal 5-pin right-angle SWD header (`3V3 / SWDIO / GND / SWCLK / NRST`) + SMD `RST`/`BOOT0` buttons**: Grouped along the **right PCB edge** (`X = 170.36 mm`, mid-height `Y ≈ 50–85 mm`, clear of all jacks and rails), with the right-angle SWD header body set inward ~6 mm so its pin tips stay **flush with or inside the PCB edge** (never overhanging the `172.72 mm` 34 HP width into an adjacent module).

Should we lock this rear-connector placement?

➡️ **Yes — centered-low vertical shrouded 10-pin power header (`-12 V` down) + right-edge USB-C (flush), recessed horizontal 5-pin SWD header (no 34 HP overhang), and adjacent SMD `RST`/`BOOT0` buttons on `B.Cu`.**

---

❓ **Q3** - **`B.Cu` analog/digital floorplan & 7-segment cutout fit**: Should we partition `B.Cu` cleanly with the **analog `±12 V` stage** (`3× TL074H`, 2-pole PWM RC filters, `1 kΩ` output resistors, `CV IN` buffer) in the **upper band directly behind the 12 top-row jacks (`Y ≈ 30–50 mm`)**, the **digital core** (`PY32F040C1BT6`, `8 MHz` crystal, `CH340X`, `7× 74HC595D`, `4× 74HC165D`, `3.3 V` LDO) in the **mid/lower zone (`Y ≈ 50–105 mm`)**, and an **isolated `MIDI IN` sleeve/opto keepout** around the bottom-left `MIDI IN` jack — with the matte-black-faced 3-digit `0.36"` Red 7-segment display sitting bare and flush inside the open gold-framed `22.5 × 14.0 mm` panel cutout?

➡️ **Yes — top-band analog / mid-lower digital `B.Cu` floorplan, isolated bottom-left `MIDI IN` shield keepout, and bare flush-mounted 7-segment display in the open gold-framed cutout.**

## 7. User (ordinal 45 — 2026-12-14 07:09:19Z)

yes

## 8. Assistant (ordinal 53 — 2026-12-14 07:10:12Z)

Resolved and closed [Design PCB mechanical architecture and 34 HP stack-up](https://github.com/domesticmouse/py32-drum-sequencer/issues/11) and indexed the decision on [34 HP Eurorack Techno Drum Sequencer — Hardware & Firmware Design Spec](https://github.com/domesticmouse/py32-drum-sequencer/issues/1).

### Locked Summary
- **Board**: Single unified `168.0 × 108.0 mm` **4-layer** PCB (`1.6 mm` Green FR-4, Lead-Free HASL; `F.Cu` THT-only / `In1.Cu` solid `GND` / `In2.Cu` power pours / `B.Cu` single-sided JLCPCB Economic PCBA).
- **Front Datum & Support**: Unified `10.0 mm` PCB-to-panel datum; `~3.0–4.5 mm` socket riser for the bare flush-mounted 3-digit `0.36"` Red 7-segment display; `1.6–2.0 mm` lift/spacer for the `A-6331` encoder; zero extra front screws (`19` bushings + `2×` internal `10.0 mm` rear compression bumpers under the `2×8` step grid).
- **Skiff Depth & Rear Layout (`≤ 28 mm`)**: Centered-low vertical shrouded 10-pin power header (`-12 V` down); right-edge flush USB-C + recessed horizontal 5-pin SWD header (no 34 HP overhang) + SMD `RST`/`BOOT0` buttons on `B.Cu`; top-band analog (`±12 V` behind top jacks), mid-lower digital core, and isolated bottom-left `MIDI IN` shield keepout.

### Remaining Frontier on the Map
Run `/wayfinder https://github.com/domesticmouse/py32-drum-sequencer/issues/1` in a fresh session to tackle the next open ticket:
1. [Specify Eurorack power supply, regulation, and rail current budget](https://github.com/domesticmouse/py32-drum-sequencer/issues/12) *(will also clear the last prerequisite for graduating the BOM lock & footprint verification fog)*
2. [Specify PY32F040 firmware architecture, timing engine, and Flash persistence](https://github.com/domesticmouse/py32-drum-sequencer/issues/13)
