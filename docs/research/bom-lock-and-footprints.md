# K8-SEQ Locked BOM, KiCad 10 Footprints & Front Panel Drill Schedule

**Resolves:** [Issue #14 — Verify and lock complete JLCPCB PCBA + Tayda THT BOM, footprints, and panel drills](https://github.com/domesticmouse/py32-drum-sequencer/issues/14)  
**Target Hardware:** `K8-SEQ` 34 HP (`172.72 mm × 128.50 mm`) Eurorack Techno Drum Sequencer (`168.0 × 108.0 mm` 4-layer unified PCB, single-sided `B.Cu` JLCPCB Economic PCBA + `F.Cu` Tayda THT controls)  
**Date Verified:** 2026-12-14  
**Upstream Locked Decisions:** Issues [#5](https://github.com/domesticmouse/py32-drum-sequencer/issues/5), [#6](https://github.com/domesticmouse/py32-drum-sequencer/issues/6), [#7](https://github.com/domesticmouse/py32-drum-sequencer/issues/7), [#8](https://github.com/domesticmouse/py32-drum-sequencer/issues/8), [#9](https://github.com/domesticmouse/py32-drum-sequencer/issues/9), [#10](https://github.com/domesticmouse/py32-drum-sequencer/issues/10), [#11](https://github.com/domesticmouse/py32-drum-sequencer/issues/11), [#12](https://github.com/domesticmouse/py32-drum-sequencer/issues/12), and [#13](https://github.com/domesticmouse/py32-drum-sequencer/issues/13)

---

## 1. Executive Summary & Cost Rollup (Qty 5 Boards)

Every SMD component was queried live against the `jlcsearch` API (`jlcsearch.tscircuit.com`) and LCSC Product Detail API (`wmsc.lcsc.com`). Every THT component was verified against Tayda Electronics' catalog (`taydaelectronics.com`), and every standard KiCad footprint string was verified directly against the local KiCad 10 footprint library (`/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/`).

| Cost Category | Unique Lines | Placements / Qty per Board | Unit / Per-Board Cost (@ Qty 5) | 5-Board Batch Total | Notes |
| --- | :---: | :---: | :---: | :---: | --- |
| **JLCPCB SMD BOM (`B.Cu`, Parts Only)** | **43** (`31` Basic + `12` Extended) | **212** SMD parts | **\$6.83** | **\$34.15** | 100% of resistors & capacitors are high-stock Basic parts |
| **JLCPCB Extended Feeder Setup Fees** | `12` Extended (`1` Preferred) | — | **\$7.20** (`\$6.60` if Preferred waived) | **\$36.00** (`\$33.00` w/ Preferred) | \$3.00/feeder amortized across 5 boards |
| **Tayda Electronics THT BOM (`F.Cu` + `B.Cu`)** | **18** SKUs | **117** THT/mech parts | **\$17.52** | **\$87.60** | Includes jacks, nuts, pots, knobs, encoder, switches, caps, LEDs, 7-seg + SIP socket, power/SWD headers, bumpers |
| **Total Component + Feeder BOM** *(excl. bare PCB fab, PCBA base fee & shipping)* | **61** | **329** | **\$31.55 / board** | **\$157.75** | Bare 4-layer `168 × 108 mm` mainboard + 2-layer `172.72 × 128.50 mm` ENIG Matte Black panel + PCBA base fee quoted at checkout |

### Top Pre-Handoff Flags (Actionable Before Schematic / PCB Capture)
1. **LOW-STOCK CATCH — `330 Ω` 0603 Basic (`C23138`)**: Live LCSC stock is only **`100 pcs`** (insufficient for 5 boards × 24 = 120 pcs). **Locked replacement:** **`300 Ω` 0603 1% Basic (`C23025`, `0603WAF3000T5E`, 2,159,531 in stock, \$0.0019)** — delivers `4.0 mA` per LED (`96 mA` all-on worst case, safely inside the `200 mA` 3.3 V budget and `16 mA` per `74HC595D` chip).
2. **CRITICAL MECHANICAL CATCH — `A-5146` (9.5 mm) + `A-7596`/`A-7600` (4.5 mm) Cap Z-Height**: With a `10.0 mm` PCB-to-panel datum + `1.6 mm` FR-4 panel (`11.6 mm` front face), pushing a `4.5 mm` tall cap (bore depth `~3.0–3.5 mm`, adding `~1.0–1.5 mm` above the stem tip) onto `A-5146` (`9.5 mm`) places the cap top at **`~10.7–11.0 mm`** — **`0.6–0.9 mm` RECESSED BELOW the front panel face!** Order sample `A-5156` (`13.0 mm`) and `A-5146` (`9.5 mm`) switches with `A-7596`/`A-7600` caps before final assembly (footprint `SW_PUSH_6mm` is identical across all heights).
3. **7-SEGMENT SOCKET HEIGHT CATCH — Use `A-1605` (Machined SIP), NOT `A-196` (Standard Female Header)**: `A-376` (`ESD-036UR3BW-CCS1`) is `7.2 mm` thick. A standard `A-196` female header (`8.5 mm` tall) would push the display to `15.7 mm` (`+4.1 mm` proud of panel). Two 6-pin strips snapped from **`A-1605`** (40-pin machined SIP socket, `~4.2 mm` seated height) place `A-376` at **`11.4 mm`** (`0.2 mm` flush/recessed inside the `11.6 mm` panel cutout).
4. **PASSIVE CONSOLIDATION FOR ZERO EXTRA EXTENDED FEES**:
   - `TPS54302DDCR` feedback divider uses **`75 kΩ` (`C23242`, Basic) / `10 kΩ` (`C25804`, Basic)** → $V_{\text{out}} = 0.596 \times (1 + 75/10) = 5.066\text{ V}$ (`+1.3%`, ideal ahead of Schottky OR-ing + 3.3 V LDO), avoiding Extended `13.3 kΩ` (`C25952`).
   - USB-C shield RC uses **`1 MΩ` (`C22935`, Basic) ∥ `10 nF` (`C57112`, Basic)** (shared with PWM RC filters), avoiding Extended `4.7 nF` (`C1618` is 3.9 nF Extended).

---

## 2. JLCPCB Economic PCBA (`B.Cu` SMD) BOM

All SMD components mount strictly on **`B.Cu`** (single-sided JLCPCB Economic PCBA, Lead-Free HASL, 4-layer `1.6 mm` FR-4). Every IC and discrete meets JLCPCB's Economic PCBA minimum pitch (`≥ 0.50 mm` for QFP/MSOP/TSSOP; smallest passive is `0603`).

### 2.1 Active ICs, Semiconductors, Magnetics, Connectors & Rear Switches (20 Lines, 41 Placements)

| Role / Ref | MPN | LCSC # | Package (Pitch) | JLCPCB Class | Live Stock | Unit Price (1 / 5 / 10+ pcs) | Qty / Board | 5-Board Ext. Cost | KiCad 10 Footprint |
| --- | --- | --- | --- | :---: | ---: | :---: | :---: | :---: | --- |
| **MCU (`U1`)** | `PY32F040C1BT6` | `C42442610` | LQFP-48 7×7 (0.5 mm) | **Extended** | 2,365 | \$0.60 / \$0.60 / \$0.48 | 1 | \$2.99 | `Package_QFP:LQFP-48_7x7mm_P0.5mm` |
| **8 MHz HSE Crystal (`Y1`)** | `X50328MSB2GI` | `C115962` | SMD5032-2P (20 pF, ±10 ppm) | **Basic** | 378,960 | \$0.25 / \$0.25 / \$0.25 | 1 | \$1.25 | `Crystal:Crystal_SMD_5032-2Pin_5.0x3.2mm` |
| **USB-UART Bridge (`U2`)** | `CH340X` | `C3035748` | MSOP-10 (0.5 mm) | **Extended** | 80,276 | \$0.66 / \$0.66 / \$0.55 | 1 | \$3.31 | `Package_SO:MSOP-10_3x3mm_P0.5mm` |
| **Quad Op-Amp (`U3–U5`)** | `TL074HIPWR` | `C4370424` | TSSOP-14 (0.65 mm) | **Extended** | 15,712 | \$0.30 / \$0.30 / \$0.25 | 3 | \$3.71 | `Package_SO:TSSOP-14_4.4x5mm_P0.65mm` |
| **LED/7-Seg Shift Reg (`U6–U12`)** | `74HC595D,118` | `C5947` | SOIC-16 (1.27 mm) | **Basic** | 221,816 | \$0.11 / \$0.10 / \$0.10 | 7 | \$3.37 | `Package_SO:SOIC-16_3.9x9.9mm_P1.27mm` |
| **Button Shift Reg (`U13–U16`)** | `74HC165D,653` | `C5613` | SOIC-16 (1.27 mm) | **Extended (Pref)** | 162,224 | \$0.11 / \$0.10 / \$0.10 | 4 | \$1.95 | `Package_SO:SOIC-16_3.9x9.9mm_P1.27mm` |
| **Hex Schmitt Inv (`U17`)** | `74HC14D,653` | `C5605` | SOIC-14 (1.27 mm) | **Basic** | 314,506 | \$0.08 / \$0.08 / \$0.08 | 1 | \$0.38 | `Package_SO:SOIC-14_3.9x8.7mm_P1.27mm` |
| **MIDI Optoisolator (`U18`)** | `TLP2361(TPL,E` | `C107626` | SO-5 (1.27 mm) | **Extended** | 28,862 | \$0.54 / \$0.54 / \$0.42 | 1 | \$2.72 | `Package_SO:SO-5-6_4.55x3.7mm_P1.27mm` |
| **+12V→+5V Buck (`U19`)** | `TPS54302DDCR` | `C311983` | TSOT-23-6 (0.95 mm) | **Extended** | 70,179 | \$0.25 / \$0.25 / \$0.25 | 1 | \$1.26 | `Package_TO_SOT_SMD:TSOT-23-6` |
| **10 µH Buck Inductor (`L1`)** | `FXL0530-100-M` | `C177248` | SMD 5.4×5.2×3.0 mm | **Extended** | 249,920 | \$0.25 / \$0.25 / \$0.25 | 1 | \$1.23 | `Inductor_SMD:L_Bourns_SRP5030T` *(verify pads)* |
| **+5V→3.3V LDO (`U20`)** | `ME6211C33M5G-N` | `C82942` | SOT-23-5 (0.95 mm) | **Extended** | 148,445 | \$0.06 / \$0.06 / \$0.055 | 1 | \$0.27 | `Package_TO_SOT_SMD:SOT-23-5` |
| **Schottky 40V 1A (`D1–D4`)** | `1N5819WS` | `C191023` | SOD-323 | **Basic** | 4,640,532 | \$0.011 / \$0.011 / \$0.011 | 4 | \$0.22 | `Diode_SMD:D_SOD-323` |
| **Dual Schottky Clamp (`D5–D7`)** | `BAT54S` | `C408389` | SOT-23 | **Extended**\* | 571,597 | \$0.020 / \$0.019 / \$0.019 | 3 | \$0.28 | `Package_TO_SOT_SMD:SOT-23` |
| **MIDI Clamp Diode (`D8`)** | `1N4148WS` | `C2128` | SOD-323 | **Basic** | 5,270,098 | \$0.010 / \$0.010 / \$0.010 | 1 | \$0.05 | `Diode_SMD:D_SOD-323` |
| **7-Seg Digit NPN (`Q1–Q3`)** | `MMBT3904` | `C20526` | SOT-23 | **Basic** | 3,491,157 | \$0.012 / \$0.010 / \$0.010 | 3 | \$0.16 | `Package_TO_SOT_SMD:SOT-23` |
| **Ferrite Bead (`FB1–FB3`)** | `BLM18PG121SN1D` | `C14709` | 0603 (120 Ω @ 100 MHz, 2 A) | **Basic** | 3,409,404 | \$0.015 / \$0.015 / \$0.015 | 3 | \$0.23 | `Inductor_SMD:L_0603_1608Metric` |
| **USB VBUS Polyfuse (`F1`)** | `JK-nSMD050-30` | `C720075` | 1206 (500 mA hold / 30 V) | **Extended** | 558,415 | \$0.034 / \$0.033 / \$0.033 | 1 | \$0.16 | `Fuse:Fuse_1206_3216Metric` |
| **USB ESD Array (`D9`)** | `USBLC6-2SC6` | `C2827654` | SOT-23-6 (0.95 mm) | **Extended** | 171,300 | \$0.045 / \$0.045 / \$0.045 | 1 | \$0.23 | `Package_TO_SOT_SMD:SOT-23-6` |
| **USB-C Receptacle (`J1`)** | `TYPE-C-31-M-12` | `C165948` | SMD 16-pin (0.5 mm) | **Extended** | 162,350 | \$0.19 / \$0.19 / \$0.19 | 1 | \$0.94 | `Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12` |
| **Rear `RST`/`BOOT0` Tact (`SW25–SW26`)** | `TS-1187A-B-A-B` | `C318884` | SMD-4P 5.1×5.1 mm | **Basic** | 375,651 | \$0.020 / \$0.020 / \$0.020 | 2 | \$0.20 | **Custom** (`K8_SW_Tact_SMD_TS1187A_5.1x5.1mm`) |

*\*Note on `BAT54S`: `C408389` (571k stock) matches the Konstruct-8 house BOM. If JLCPCB's Preferred Extended fee waiver applies at order time, `C7420333` (`BAT54S`, Preferred Extended, 31,968 stock, \$0.014) is a drop-in SOT-23 substitute saving \$3.00.*

### 2.2 Passive Resistors & MLCC Capacitors (23 Lines, 171 Placements — 100% JLCPCB Basic)

| Value & Spec | Circuit Function Breakdown | MPN | LCSC # | Package | Live Stock | Unit Price | Qty / Board | 5-Board Ext. Cost | KiCad 10 Footprint |
| --- | --- | --- | --- | :---: | ---: | :---: | :---: | :---: | --- |
| **`10 Ω` 1% 100 mW** | `MIDI OUT` Ring (+3.3 V) | `0603WAF100JT5E` | `C22859` | 0603 | 723,640 | \$0.0014 | 1 | \$0.01 | `Resistor_SMD:R_0603_1608Metric` |
| **`33 Ω` 1% 100 mW** | `MIDI OUT` Tip (buffered TX) | `0603WAF330JT5E` | `C23140` | 0603 | 3,851,734 | \$0.0025 | 1 | \$0.01 | `Resistor_SMD:R_0603_1608Metric` |
| **`220 Ω` 1% 100 mW** | `MIDI IN` (×1) + 7-seg anodes `a–g, dp` (×8) | `0603WAF2200T5E` | `C22962` | 0603 | 1,312,100 | \$0.0016 | 9 | \$0.07 | `Resistor_SMD:R_0603_1608Metric` |
| **`300 Ω` 1% 100 mW** | 24× `A-1076` bi-color LED series (`4.0 mA/LED`; replaces low-stock `330 Ω` `C23138`) | `0603WAF3000T5E` | `C23025` | 0603 | 2,159,531 | \$0.0019 | 24 | \$0.23 | `Resistor_SMD:R_0603_1608Metric` |
| **`1 kΩ` 1% 100 mW** | `9×` `TRIG`/`ACC`/`CLK OUT` output protection + `4×` PWM RC stage 1 | `0603WAF1001T5E` | `C21190` | 0603 | 34,909,632 | \$0.0020 | 13 | \$0.13 | `Resistor_SMD:R_0603_1608Metric` |
| **`1.5 kΩ` 1% 100 mW** | `CH340X RTS# → PF2-NRST` series isolation | `0603WAF1501T5E` | `C22843` | 0603 | 1,394,400 | \$0.0016 | 1 | \$0.01 | `Resistor_SMD:R_0603_1608Metric` |
| **`2.2 kΩ` 1% 100 mW** | `CV IN` ADC clamp series (×1) + `3× MMBT3904` base resistors | `0603WAF2201T5E` | `C4190` | 0603 | 2,828,800 | \$0.0015 | 4 | \$0.03 | `Resistor_SMD:R_0603_1608Metric` |
| **`4.7 kΩ` 1% 100 mW** | `CH340X` pin 6 `TNOW/DTR#` / `PF8-BOOT0` pull-down | `0603WAF4701T5E` | `C23162` | 0603 | 18,531,034 | \$0.0028 | 1 | \$0.01 | `Resistor_SMD:R_0603_1608Metric` |
| **`5.1 kΩ` 1% 100 mW** | USB-C `CC1` & `CC2` sink pull-downs | `0603WAF5101T5E` | `C23186` | 0603 | 8,638,300 | \$0.0015 | 2 | \$0.02 | `Resistor_SMD:R_0603_1608Metric` |
| **`10 kΩ` 1% 100 mW** | `9×` op-amp `R_g` + `4×` PWM RC stage 2 + `2×` sync series + `26×` `74HC165D` pull-ups + `2×` `ENC_A/B` pull-ups + `1×` `TPS54302` `R_bot` | `0603WAF1002T5E` | `C25804` | 0603 | 45,517,703 | \$0.0052 | 44 | \$1.14 | `Resistor_SMD:R_0603_1608Metric` |
| **`22 kΩ` 1% 100 mW** | `9×` `TL074H` `3.2×` non-inverting feedback `R_f` | `0603WAF2202T5E` | `C31850` | 0603 | 1,031,100 | \$0.0021 | 9 | \$0.09 | `Resistor_SMD:R_0603_1608Metric` |
| **`39 kΩ` 1% 100 mW** | `CV IN` divider top (`5.0 V → 3.18 V`) | `0603WAF3902T5E` | `C23153` | 0603 | 675,889 | \$0.0023 | 1 | \$0.01 | `Resistor_SMD:R_0603_1608Metric` |
| **`68 kΩ` 1% 100 mW** | `CV IN` divider bottom | `0603WAF6802T5E` | `C23231` | 0603 | 727,128 | \$0.0016 | 1 | \$0.01 | `Resistor_SMD:R_0603_1608Metric` |
| **`75 kΩ` 1% 100 mW** | `TPS54302` feedback `R_top` (w/ `10 kΩ` → `+5.066 V`) | `0603WAF7502T5E` | `C23242` | 0603 | 553,057 | \$0.0021 | 1 | \$0.01 | `Resistor_SMD:R_0603_1608Metric` |
| **`100 kΩ` 1% 100 mW** | `CLK IN` + `RST/RUN IN` input pull-downs | `0603WAF1003T5E` | `C25803` | 0603 | 18,208,001 | \$0.0031 | 2 | \$0.03 | `Resistor_SMD:R_0603_1608Metric` |
| **`1 MΩ` 1% 100 mW** | USB-C shield-to-GND RC bleed *(pair w/ DNP `0 Ω` jumper footprint)* | `0603WAF1004T5E` | `C22935` | 0603 | 2,732,400 | \$0.0016 | 1 | \$0.01 | `Resistor_SMD:R_0603_1608Metric` |
| **`33 pF` 50 V C0G ±5%** | `X50328MSB2GI` (20 pF $C_L$) HSE crystal load caps | `CL10C330JB8NNNC` | `C1663` | 0603 | 288,600 | \$0.0090 | 2 | \$0.09 | `Capacitor_SMD:C_0603_1608Metric` |
| **`1 nF` 50 V X7R ±10%** | `4×` `ACC` 2-pole PWM RC filter stage 2 | `CL10B102KB8NNNC` | `C1588` | 0603 | 875,300 | \$0.0054 | 4 | \$0.11 | `Capacitor_SMD:C_0603_1608Metric` |
| **`10 nF` 50 V X7R ±10%** | `4×` PWM RC stage 1 + `2×` `ENC_A/B` debounce + `1×` USB shield RC | `0603B103K500NT` | `C57112` | 0603 | 4,258,090 | \$0.0102 | 7 | \$0.36 | `Capacitor_SMD:C_0603_1608Metric` |
| **`100 nF` 50 V X7R ±10%** | Universal decoupling (`4×` MCU, `1×` NRST, `1×` CH340X, `7×` 74HC595, `4×` 74HC165, `1×` 74HC14, `1×` TLP2361, `6×` TL074H ±12V, `1×` CV IN, `3×` pot wipers, `3×` TPS54302 BOOT/Vin/Vout) | `CC0603KRX7R9BB104` | `C14663` | 0603 | 37,386,843 | \$0.0141 | 32 | \$2.26 | `Capacitor_SMD:C_0603_1608Metric` |
| **`1 µF` 50 V X5R ±10%** | `ME6211` `C_in`/`C_out` (×2) + MCU `VDDA` bulk (×1) | `CL10A105KB8NNNC` | `C15849` | 0603 | 2,592,550 | \$0.0088 | 3 | \$0.13 | `Capacitor_SMD:C_0603_1608Metric` |
| **`10 µF` 25 V X5R ±10%** | `TPS54302` `C_in` (×2), `±12V_ANA` local bulk (×2), `ME6211` `C_out` (×1), `VDD_3V3` bulk (×1) | `CL21A106KAYNNNE` | `C15850` | 0805 | 9,347,730 | \$0.0692 | 6 | \$2.08 | `Capacitor_SMD:C_0805_2012Metric` |
| **`22 µF` 25 V X5R ±20%** | `TPS54302` `+5.0 V` output filter (`2×` parallel for low ESR ripple) | `CL21A226MAQNNNE` | `C45783` | 0805 | 4,143,356 | \$0.2384 | 2 | \$2.38 | `Capacitor_SMD:C_0805_2012Metric` |

*(Unused `74HC165D` parallel inputs `D2–D7` on the 4th chip tie directly to `GND`, eliminating 6 unnecessary pull-up resistors. Optional DNP `0 Ω` 0603 jumper footprint placed in parallel with USB shield RC.)*

### 2.3 JLCPCB Feeder Count Summary
- **Total unique SMD BOM lines:** **43**
- **JLCPCB Basic feeders (\$0 fee):** **31** (all 23 passives + `X50328MSB2GI`, `74HC595D`, `74HC14D`, `1N5819WS`, `1N4148WS`, `MMBT3904`, `BLM18PG121SN1D`, `TS-1187A-B-A-B`)
- **JLCPCB Extended feeders (\$3/feeder):** **12** (`PY32F040C1BT6`, `CH340X`, `TL074HIPWR`, `74HC165D` [Preferred], `TLP2361`, `TPS54302DDCR`, `FXL0530-100-M`, `ME6211C33M5G-N`, `BAT54S`, `JK-nSMD050-30`, `USBLC6-2SC6`, `TYPE-C-31-M-12`)
- **Extended feeder fees:** **\$36.00** total (**\$7.20/board** @ qty 5), or **\$33.00** (**\$6.60/board**) if `74HC165D`'s Preferred status waives its feeder fee.

---

## 3. Tayda Electronics THT (`F.Cu` + `B.Cu` Power/SWD) BOM

All user-facing THT controls mount on **`F.Cu`** at the unified **`10.0 mm` PCB-to-panel-underside datum**. Power entry (`A-2939`, `2× A-6764`) and right-angle SWD (`A-199`) mount on **`B.Cu`**.

| Component | Tayda SKU | MPN / Spec | PCB Side | Qty / Board | Unit Price | Per-Board Cost | KiCad 10 Footprint |
| --- | :---: | --- | :---: | :---: | :---: | :---: | --- |
| **3.5 mm Mono TS Jack (no nut)** | `A-7896` | QingPu `WQP518MA` (`WQP-PJ398SM`), 10.0 mm datum | `F.Cu` | 12 | \$0.39 | \$4.68 | `Connector_Audio:Jack_3.5mm_QingPu_WQP-PJ398SM_Vertical_CircularHoles` |
| **3.5 mm Stereo TRS Jack (no nut)** | `A-7897` | QingPu `WQP419GR` (`PJ366ST`), 10.0 mm datum, 10 mm wide | `F.Cu` | 2 | \$0.42 | \$0.84 | **Custom** (`K8_Jack_3.5mm_QingPu_WQP419GR_Vertical`) |
| **M6 × 0.5 Jack Nuts** | `A-7899` *(or `A-7900`)* | QingPu Hex (`A-7899`) or Knurled (`A-7900`) nut | Panel | 14 | \$0.04 | \$0.56 | — *(mechanical hardware)* |
| **9 mm Vertical Potentiometer (10K B)** | `A-5589` | Alpha `RD901F-40-15F-B10K`, 6 mm D-shaft, 10.0 mm datum | `F.Cu` | 3 | \$1.21 | \$3.63 | `Potentiometer_THT:Potentiometer_Alpha_RD901F-40-00D_Single_Vertical_CircularHoles` |
| **Potentiometer Knobs (6 mm D-Shaft)** | `A-8463` | Davies 1900H Clone Black **D-Shaft** (Ø 12.7 × 15.9 mm) | Panel | 3 | \$0.32 | \$0.96 | — *(clears 14.0 mm dial scale skirt)* |
| **Sub-Mini Toggle Switch (SPDT ON-ON)** | `A-6087` | Dailywell `2MS1T1B1M2QES` (10-48 thread, 8.64 mm body) | `F.Cu` | 1 | \$0.87 | \$0.87 | **Custom** (`K8_SW_Toggle_SPDT_Dailywell_2M_SubMini`) |
| **11 mm Rotary Push-Encoder** | `A-6331` | Alpha `RE111F-41B3-15F-20P`, 20 detents, 6 mm D-shaft, 6.5 mm body | `F.Cu` | 1 | \$1.59 | \$1.59 | `Rotary_Encoder:RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm_CircularMountingHoles` |
| **Encoder Knob (6 mm D-Shaft)** | `A-6021`\* | Black Rubber 15×20 mm D-Shaft *(see §6.3 pointer check!)* | Panel | 1 | \$0.34 | \$0.34 | — *(mechanical hardware)* |
| **6×6 mm THT Tactile Switch** | `A-5146`\*\* | Wealth Metal 9.5 mm THT SPST-NO *(see §6.3 Z-height flag!)* | `F.Cu` | 24 | \$0.04 | \$0.96 | `Button_Switch_THT:SW_PUSH_6mm` |
| **Tactile Switch Cap — Black** | `A-7596` | Ø 7.4 × 4.5 mm round cap (16× steps + 4× voices) | Panel | 20 | \$0.02 | \$0.40 | — *(mechanical hardware)* |
| **Tactile Switch Cap — White** | `A-7600` | Ø 7.4 × 4.5 mm round cap (4× perf wing) | Panel | 4 | \$0.02 | \$0.08 | — *(mechanical hardware)* |
| **3 mm Bi-Color Red/Green LED** | `A-1076` | Kento `3ARG4HWC`, 2-pin anti-parallel, white diffused | `F.Cu` | 24 | \$0.04 | \$0.96 | `LED_THT:LED_D3.0mm` |
| **3-Digit 0.36" CC 7-Segment LED** | `A-376` | Oasis `ESD-036UR3BW-CCS1`, Hi-Red, 22.5×14.0×7.2 mm, 12-pin (pin 6 omitted) | `F.Cu` | 1 | \$0.42 | \$0.42 | **Custom** (`K8_Display_7Seg_3Digit_0.36in_A376`) |
| **7-Seg Low-Profile Socket Riser** | `A-1605` | 40-Pin 2.54 mm **Machined SIP IC Socket** (cut 2× 6-pin, `~4.2 mm` height) | `F.Cu` | 1 | \$0.60 | \$0.60 | *(shares `A-376` footprint; Ø 0.9–1.0 mm drills)* |
| **Bulk Electrolytic `47 µF / 35 V`** | `A-6764` | AISHI 105 °C Radial, **Ø 5.0 × 11.0 mm**, 2.0 mm lead pitch | `B.Cu` | 2 | \$0.06 | \$0.12 | `Capacitor_THT:CP_Radial_D5.0mm_P2.00mm` |
| **10-Pin Shrouded IDC Box Header** | `A-2939` | `BHD10PHZT`, 2×5 2.54 mm vertical shrouded keyed | `B.Cu` | 1 | \$0.14 | \$0.14 | `Connector_IDC:IDC-Header_2x05_P2.54mm_Vertical` |
| **5-Pin Right-Angle SWD Header** | `A-199` | 40-Pin 2.54 mm Right-Angle Single Row Header (snap 1× 5-pin) | `B.Cu` | 1 | \$0.17 | \$0.17 | `Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Horizontal` |
| **Internal Compression Bumpers** | `A-6594` | M3 × **10.0 mm** White Nylon Hex Female Standoff (rear PCB support under `2×8` grid) | `F.Cu` | 2 | \$0.10 | \$0.20 | *(pair w/ `MountingHole:MountingHole_3.2mm_M3` on PCB only — no panel hole!)* |
| **TOTAL TAYDA THT BOM** | **18 SKUs** | — | — | **117** | — | **\$17.52** | *(add 4× M3×6 mm rack screws + nylon washers from standard Eurorack kit)* |

*\*`A-6021` is 15 mm OD (slightly wider than the 14 mm dial skirt) and may carry an index line — see §6.3.*  
*\*\*`A-5146` (9.5 mm) + `A-7596` (4.5 mm) requires physical sample verification against the `11.6 mm` front face — see §6.3.*

---

## 4. KiCad 10 Footprint Audit & JLCPCB CPL Rotation Notes

### 4.1 Custom Footprints Required (Create in Project `K8_SEQ.pretty` Library)
All other 25 footprints in §§2–3 exist verbatim in KiCad 10's installed standard libraries. Only **4 custom footprints** (plus 1 pad-verification check) must be authored during schematic/PCB capture:

1. **`K8_Jack_3.5mm_QingPu_WQP419GR_Vertical`** (`A-7897`, 2×): 3 signal pins (`T`, `R`, `S`) + 2 mechanical mounting pins; `10.0 mm` body width (1.0 mm wider than `A-7896`); verify Tip/Ring/Sleeve pin positions and bushing offset against QingPu `WQP419GR` drawing before routing.
2. **`K8_SW_Toggle_SPDT_Dailywell_2M_SubMini`** (`A-6087`, 1×): 3 inline pins at `2.54 mm` pitch, Ø 1.0 mm drills, `8.13 × 5.08 mm` body courtyard, centered on the 10-48 bushing axis.
3. **`K8_Display_7Seg_3Digit_0.36in_A376`** (`A-376` + `A-1605`, 1×): 12-pin DIP (pin 6 omitted/NC), `2.54 mm` pin pitch, **`10.16 mm` (0.400") row spacing** (confirm against Tayda `A-376` PDF datasheet — some 0.36" variants use `7.62 mm`!), `22.50 × 14.00 mm` body courtyard, Ø 0.95–1.0 mm PTH drills to accept `A-1605` machined SIP pins.
4. **`K8_SW_Tact_SMD_TS1187A_5.1x5.1mm`** (`C318884`, 2×): 4-pin `5.1 × 5.1 mm` SMD tactile switch (`TS-1187A-B-A-B`) per LCSC datasheet land pattern.
5. **Pad-Check Item (`L1`, `FXL0530-100-M`, `C177248`)**: Confirm `Inductor_SMD:L_Bourns_SRP5030T` pad spacing matches `FXL0530-100-M` (`5.4 × 5.2 mm` body); create `K8_Inductor_FXL0530` if pad inner gap differs by `> 0.2 mm`.

### 4.2 JLCPCB CPL Rotation Offset Checklist (`B.Cu` Economic PCBA)
When exporting the KiCad CPL (`--units mm`, filtered via `translate_bom_pnp.py --bom`), verify orientation in JLCPCB's 3D/2D assembly viewer for:
- `LQFP-48` (`PY32F040C1BT6`), `MSOP-10` (`CH340X`), `TSSOP-14` (`TL074HIPWR`), `SOIC-14/16` (`74HC*`), `SO-5` (`TLP2361`): typically `+90°` or `+270°` relative to KiCad.
- `SOT-23` / `SOT-23-5` / `TSOT-23-6` / `SOT-23-6` (`TPS54302`, `ME6211`, `BAT54S`, `MMBT3904`, `USBLC6-2SC6`): typically `+180°`.
- `SOD-323` (`1N5819WS`, `1N4148WS`): verify cathode band orientation (`+180°` common).
- `USB_C_Receptacle_HRO_TYPE-C-31-M-12` (`C165948`): verify in JLCPCB viewer before checkout.

---

## 5. Front Panel Drill, Cutout & Mechanical Stack-Up Schedule

- **Panel Dimensions:** `172.72 mm` (34 HP) × `128.50 mm` (3U), **`1.6 mm` Matte Black FR-4**, ENIG Gold (`F.Mask`), White Silkscreen (`F.SilkS`/`B.SilkS`), grounded `F.Cu`/`B.Cu` shield planes.
- **Datum Reference:** PCB `F.Cu` to Panel Underside = **`10.00 mm`**; Panel Front Face = **`11.60 mm`** above PCB `F.Cu`.
- **Main PCB Placement:** `168.00 × 108.00 mm` centered behind panel (`X_pcb = X_panel - 2.36 mm`, `Y_pcb = Y_panel - 10.25 mm`).

| Panel Feature | Qty | Panel Drill / Cutout | Hole Type | Footprint-to-Bushing Offset | Seated Z-Height Above PCB (`11.6 mm` = Panel Face) | Panel Coordinates / Layout Notes (Issues #5, #9, #10) |
| --- | :---: | --- | :---: | --- | --- | --- |
| **Doepfer M3 Rack Slots** | 4 | `5.50 × 3.20 mm` oval slot | NPTH | — | — | `Y = 3.00 mm` (top) & `Y = 125.50 mm` (bottom); `X = 7.50 mm` (left) & `X = 165.22 mm` (right, 34 HP standard) |
| **Top Mono Jacks (`A-7896`)** | 12 | **Ø 6.20 mm** | PTH (`GND` ring on `B.Mask`, tented `F.Mask`) | `(0.00, +6.48 mm)` from Pad `S` | **10.0 mm** shoulder (+4.5 mm M6 thread → `+2.9 mm` past panel) | `Y = 23.00 mm`; Grouped `C1-7SEG-12B`: `X = 11.41, 24.11, 36.81, 49.51` (SYNC/CV) \| `67.01, 79.71` (BD) \| `94.21, 106.91` (SD) \| `121.41, 134.11` (FM) \| `148.61, 161.31` (HH) |
| **Bottom TRS MIDI Jacks (`A-7897`)** | 2 | **Ø 6.20 mm** | **NPTH on `MIDI IN`** (isolated sleeve!); PTH on `MIDI OUT` | Verify vs. `WQP419GR` drawing | **10.0 mm** shoulder (+4.5 mm M6 thread → `+2.9 mm` past panel) | `Y = 110.50 mm`; `X = 14.00 mm` (`MIDI IN`, sleeve isolated from panel GND!) & `X = 158.72 mm` (`MIDI OUT`) |
| **9 mm Pots (`A-5589`)** | 3 | **Ø 7.20 mm** (M7 × 0.75) | PTH (`GND` ring on `B.Mask`) | Centered on bushing | **10.0 mm** shoulder (+5.0 mm bushing → `+3.4 mm` past panel) | `Y ≈ 42.5 mm`; `X = 72.5, 90.0, 107.5 mm` (`TEMPO`, `SWING`, `PROB`) |
| **11 mm Encoder (`A-6331`)** | 1 | **Ø 7.20 mm** (M7 × 0.75) | PTH (`GND` ring on `B.Mask`) | Centered on bushing | **6.5 mm** body + **`1.8 mm` lift spacer** = `8.3 mm` (+7.0 mm bushing → **`+3.7 mm` past panel**) | `Y ≈ 42.5 mm`, `X = 127.0 mm` (`PARAM`); requires `1.6–2.0 mm` lift spacer during hand-soldering |
| **Sub-Mini Toggle (`A-6087`)** | 1 | **Ø 5.20 mm** (10-48 UNS) | PTH (`GND` ring on `B.Mask`) | Centered on bushing | **8.64 mm** body + `1.36 mm` backing nut (+5.59 mm bushing → **`+2.63 mm` past panel**) | `Y ≈ 42.5 mm`, `X = 57.5 mm` (`PERF` up / `EDIT` down) |
| **Capped Tact Switches (`A-5146` + `A-7596`/`A-7600`)** | 24 | **Ø 8.00 mm** (clears 7.4 mm cap OD; or Ø 4.00 mm if bare `A-5156`) | NPTH | Centered on 6×6 mm body | **FLAGGED — see §6.3!** (`A-5146`+cap ≈ `10.7–11.0 mm` < `11.6 mm`; `A-5156`+cap ≈ `14.2 mm`) | 4× voice (`Y ≈ 42.5 mm`, `X = 11.5..46.0 mm`), 16× `2×8` step grid (`14.6 × 20.5 mm` pitch), 4× perf wing (`16.0 × 20.5 mm` pitch) |
| **3 mm Bi-Color LEDs (`A-1076`)** | 24 | **Ø 3.20 mm** | NPTH (`F.Mask` pullback `≥ 2.10 mm` radius) | Centered on LED dome | **Flexible** (panel-jigged flush / `+1.0 mm` proud before soldering) | Directly above each of the 24 tact switches |
| **3-Digit 0.36" 7-Seg Display (`A-376`)** | 1 | **`22.50 × 14.00 mm` rect cutout** (0.5 mm corner radius) | NPTH routed window | Centered on 12-pin DIP | `4.2 mm` (`A-1605` SIP socket) + `7.2 mm` (`A-376`) = **`11.4 mm`** (`0.2 mm` recessed behind `11.6 mm` face) | Upper-right (`X = 141.5..164.0 mm`, `Y ≈ 35.5..49.5 mm`) framed by chamfered ENIG Gold bezel |

> **Important Grounding Detail (`MIDI IN` Jack):** On the front panel, `MIDI IN`'s Ø 6.20 mm hole **must be NPTH with `F.Cu`/`B.Cu` copper cleared ≥ 1.0 mm around the bushing and nut** (or use a plastic shoulder washer / isolated bushing) if the `A-7897` jack's metal bushing connects to its Sleeve contact — otherwise the panel's grounded copper plane will short the isolated `MIDI IN` sleeve to local Eurorack `GND`, defeating MIDI 1.0 ground-loop isolation! Verify `A-7897` bushing-to-sleeve continuity on a physical sample (QingPu `WQP419GR` has a plastic threaded bushing/nut interface or isolated barrel, but clearing panel copper around `MIDI IN` is free insurance).

---

## 6. Pre-Handoff Sanity Check

### 6.1 Stock & Supply-Chain Audit
- **Low-stock caught & resolved:** `C23138` (`330 Ω` 0603 Basic) had only **100 pcs** live stock → replaced with **`C23025` (`300 Ω` 0603 Basic, 2,159,531 in stock)**.
- **All 43 SMD lines verified in stock:** Lowest active stock is `PY32F040C1BT6` (`C42442610`) at **2,365 pcs** (plenty for prototype & small-batch runs; all other actives are `15k–5.2M` pcs).
- **Backup MCU / ESD notes:** `USBLC6-2SC6` clone `C2827654` (171k stock, \$0.045) is primary; genuine ST `C7519` (5,829 stock, \$0.16) is a pin-compatible drop-in fallback.

### 6.2 JLCPCB 4-Layer Economic PCBA Rules Verification
| Rule | JLCPCB 4-Layer Economic Limit | K8-SEQ Design | Status |
| --- | --- | --- | :---: |
| **Assembly Sides** | Single-sided SMD only | `B.Cu` only (all THT hand-soldered later) | **PASS** |
| **Minimum IC Pitch** | `≥ 0.50 mm` (QFP/MSOP) | `0.50 mm` (`PY32F040C1BT6` LQFP-48, `CH340X` MSOP-10, `TYPE-C-31-M-12`) | **PASS** |
| **BGA / 0.4 mm QFN** | Not permitted on Economic | None (0 QFN, 0 BGA) | **PASS** |
| **Smallest Passive** | `0201` min | `0603` (100% of resistors & small caps; `0805` for 10/22 µF) | **PASS** |
| **Surface Finish** | Lead-Free HASL or ENIG | Lead-Free HASL on mainboard (ENIG on separate front panel only) | **PASS** |
| **Board Size / Thickness** | `168 × 108 mm`, `1.6 mm` FR-4 | Within standard 4-layer Economic envelope | **PASS** |

### 6.3 Mechanical, Footprint & Drill Mismatch Flags
1. **FLAG 1 — Tact Switch Cap Height (`A-5146` + `A-7596`/`A-7600`) vs. `11.6 mm` Panel Front Face (HIGH PRIORITY):**
   - `A-5146` total height = `9.5 mm`. `A-7596`/`A-7600` cap height = `4.5 mm` with `~3.0–3.5 mm` stem bore (Tayda specifies it for 5–8 mm switches). Seated on `A-5146`, the cap top reaches only **`~10.7–11.0 mm`** — **recessed `0.6–0.9 mm` below** the `11.6 mm` front face!
   - **Mitigation:** Order 5 sample switches of **`A-5156` (13.0 mm)** and **`A-5146` (9.5 mm)** + `A-7596`/`A-7600` caps on the first Tayda order to measure exact seated height. If `A-5146` sits recessed, swap the BOM to **`A-5156` (13.0 mm) + `A-7596`/`A-7600`** (`~14.2 mm` → `+2.6 mm` protrusion, crisp live finger-drumming feel) or bare `A-5156` through Ø 4.0 mm holes (`+1.4 mm` protrusion). **Zero PCB impact** (`SW_PUSH_6mm` footprint is identical).
2. **FLAG 2 — `PARAM` Encoder Knob (`A-6021`) Pointer & Skirt Diameter:**
   - `A-5589` pots (`3×`) match **`A-8463`** (Davies 1900H Clone Black **6 mm D-Shaft**, Ø 12.7 mm — clears the `14.0 mm` dial scale ring cleanly).
   - `A-6331` encoder (`1×`) is an **endless 360°** 6 mm D-shaft encoder. `A-6021` (15 mm OD rubber D-shaft) is `1.0 mm` wider than the `14.0 mm` ring and may have an index line. Confirm `A-6021` on sample or substitute a **pointerless Ø 12–13 mm 6 mm D-shaft / set-screw aluminum knob** so the 360° segmented ring remains fully visible.
3. **FLAG 3 — `A-376` 7-Segment Row Spacing & Socket:**
   - Lock **`A-1605`** (machined SIP socket, `~4.2 mm` height → `11.4 mm` flush fit) instead of `A-196` (`8.5 mm` → `15.7 mm` too tall).
   - Verify `A-376` (`ESD-036UR3BW-CCS1`) pin-row spacing (`10.16 mm` vs. `7.62 mm`) directly on Tayda's linked PDF datasheet before locking the custom `K8_Display_7Seg_3Digit_0.36in_A376` footprint.
4. **FLAG 4 — `B.Cu` Electrolytic & Skiff Depth Clearance (VERIFIED PASS):**
   - `A-6764` (`47 µF / 35 V`, Ø 5.0 × 11.0 mm) on `B.Cu` → `10.0 + 1.6 + 11.0 = 22.6 mm` total depth (`5.4 mm` margin inside `≤ 28 mm` skiff depth).
   - `A-2939` 10-pin shrouded IDC box header (`~8.8 mm`) + mated ribbon connector (`~15 mm` behind `B.Cu`) → `10.0 + 1.6 + 15.0 = 26.6 mm` (`1.4 mm` margin inside `≤ 28 mm` skiff depth).

---

## 7. Primary Sources

- **LCSC / JLCPCB Live APIs** (queried 2026-12-14 via `.agents/skills/lcsc/scripts/search_lcsc.py`):
  - `https://jlcsearch.tscircuit.com/api/search` (JLCPCB Basic/Preferred/Extended status & assembly stock)
  - `https://wmsc.lcsc.com/ftps/wm/product/detail?productCode=<Cxxxxx>` (LCSC price ladders, MPNs, packages, live stock)
- **Tayda Electronics Product Catalog** (`https://www.taydaelectronics.com`):
  - SKUs `A-7896`, `A-7897`, `A-7899`, `A-7900`, `A-5589`, `A-8463`, `A-6087`, `A-6331`, `A-6021`, `A-5146`, `A-5156`, `A-7596`, `A-7600`, `A-1076`, `A-376`, `A-1605`, `A-196`, `A-6764`, `A-2939`, `A-199`, `A-6594`.
- **KiCad 10 Standard Footprint Library** (verified locally at `/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/`).
- **Project Upstream Specifications:**
  - [`docs/research/konstruct-8-drum-voices.md`](konstruct-8-drum-voices.md)
  - [`docs/research/py32-mcus-usbc.md`](py32-mcus-usbc.md)
  - [`docs/research/tayda-tht-controls.md`](tayda-tht-controls.md)
  - GitHub Issues [#5](https://github.com/domesticmouse/py32-drum-sequencer/issues/5)–[#13](https://github.com/domesticmouse/py32-drum-sequencer/issues/13) and `prototype/panel-ux-34hp:prototype-panel-ux.html`.
