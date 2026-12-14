# Research: JLCPCB-Stocked Puya PY32 MCUs & USB-C Programming Architectures

**Ticket:** [#3 — Research JLCPCB-stocked Puya PY32 MCUs and USB-C programming options](https://github.com/domesticmouse/py32-drum-sequencer/issues/3)  
**Date:** 2026-12-14  
**Primary Sources:** Live `jlcsearch` API (`jlcsearch.tscircuit.com`), LCSC Direct Product Detail API (`wmsc.lcsc.com`), Puya Semiconductor official datasheets (PY32F071 V1.4, PY32F040, PY32F030, PY32F003, PY32F002A), WCH official `CH340` Datasheet v3D, and upstream open-source PY32 toolchain repositories.

---

## Executive Summary & Recommendations

1. **Key Stock Surprise — `PY32F072` is NOT stocked at JLCPCB; `PY32F071` IS:**  
   `PY32F072` (`C48735633`, QFP-48) has **0 stock** at JLCPCB/LCSC (pre-order only). However, **`PY32F071C1BU6TR` (`C7434410`, QFN-48 6×6 mm, 6,732 in stock, ~$0.54–$0.67)** is heavily stocked and has the **exact same USB 2.0 Full-Speed controller** (plus 128 KB Flash, 16 KB RAM, 72 MHz, 42 GPIOs, 2× 12-bit DAC, 4× USART, 13 timers) as `PY32F072`—it only omits CAN.
2. **Key Datasheet Surprise — `PY32F071` Supports Crystalless USB via Hardware `CTC`:**  
   Per `PY32F071` Datasheet V1.4 Section 2.20 (p. 23), the chip includes a **Clock Trimming Controller (`CTC`)** that automatically calibrates the 16 MHz internal HSI (×3 PLL = 48 MHz) against `USBD_SOF`, eliminating the mandatory USB crystal.
3. **Key PCBA Cost/Pitch Trade-off — Economic vs. Standard Assembly:**  
   - **All** Puya PY32 MCUs, WCH CH340/CH343 bridges, CP2102N bridges, and USB-C receptacles are **Extended parts** at JLCPCB ($3 feeder fee per unique part).
   - **`PY32F071C1BU6TR` (`C7434410`)** is **0.4 mm pitch** (QFN-48 6×6 mm, datasheet Section 6.6 p. 83), which exceeds JLCPCB's **0.5 mm minimum pitch for Economic PCBA** and requires **Standard PCBA** (higher assembly setup fee, though Standard also permits double-sided SMD + THT).
   - **`PY32F040C1BT6` (`C42442610`, LQFP-48 7×7 mm, 0.5 mm pitch, 2,365 in stock, ~$0.59)** and **`PY32F030K18T6` (`C3018719`, LQFP-32 7×7 mm, 0.8 mm pitch, 3,789 in stock, ~$0.55)** are both **≥ 0.5 mm pitch** and qualify for **JLCPCB Economic PCBA**.
4. **Recommended Architectures (Pick Based on PCBA Tier & USB-MIDI Need):**
   - **Path A (Best if using Standard PCBA or wanting native USB-MIDI / no bridge IC):** **`PY32F071C1BU6TR` (`C7434410`)** with native USB-C (`PA11`/`PA12`), crystalless USB via `CTC`, `BOOT0` (`PF8`) tactile button + `NRST` (`PF2`), and horizontal edge SWD (`PA13`/`PA14`) as guaranteed recovery + debugging. *Bonus:* dual 12-bit DACs (`PA4`/`PA5`) and 42 GPIOs for zero-expander trigger/LED/encoder I/O.
   - **Path B (Best for JLCPCB Economic PCBA & easiest rework):** **`PY32F040C1BT6` (`C42442610`, LQFP-48, 0.5 mm pitch, 42 GPIOs, 128 KB Flash)** — or **`PY32F030K18T6` (`C3018719`, LQFP-32, 0.8 mm pitch, 64 KB Flash)** if 26–30 GPIOs suffice — paired with **`CH340X` (`C3035748`, MSOP-10, 0.5 mm pitch, 80,276 in stock, ~$0.66)** using WCH's **zero-transistor one-click download circuit** (Datasheet v3D Section 7.9: single 4.7 kΩ pull-down on pin 6 `TNOW/DTR#` → `BOOT0`, `RTS#` → `NRST`, built-in anti-backpowering).

---

## 1. JLCPCB / LCSC Stocked PY32 MCU Matrix

Queried live from `https://jlcsearch.tscircuit.com/api/search?q=PY32F` and enriched via `https://wmsc.lcsc.com/ftps/wm/product/detail?productCode=<Cxxxxx>`. **All listed parts are JLCPCB Extended (`is_basic: false`, `is_preferred: false`)**, operating voltage **1.7–5.5 V**, ARM Cortex-M0+.

| Family | MPN | LCSC # | Package (Pitch) | JLCPCB Economic? | Stock (JLCPCB / LCSC) | Unit Price (1 / 10+) | Max Freq | Flash / RAM | GPIOs | Timers | Peripherals (USART / SPI / I2C / USB / DAC) |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **PY32F072** | `PY32F072C1BT6TR` | `C48735633` | LQFP-48 (0.5 mm) | N/A (OOS) | **0** (pre-order only) | N/A | 72 MHz | 128 KB / 16 KB | 42 | 13 (incl. 32-bit TIM2) | 4 / 2 (I2S) / 2 / **USB 2.0 FS** + CAN / 2× 12-bit DAC |
| **PY32F071** | **`PY32F071C1BU6TR`** | **`C7434410`** | **QFN-48 6×6 (0.4 mm)** | **No (Standard)** | **6,732 / 6,732** | **$0.67 / $0.54** | **72 MHz** | **128 KB / 16 KB** | **42** | **13 (incl. 32-bit TIM2)** | **4 / 2 (I2S) / 2 / USB 2.0 FS (CTC) / 2× 12-bit DAC** |
| **PY32F071** | `PY32F071R1BU6TR` | `C7434411` | QFN-64 8×8 (0.4 mm) | No (Standard) | 240 / 240 | $1.02 / $0.82 | 72 MHz | 128 KB / 16 KB | 58 | 13 (incl. 32-bit TIM2) | 4 / 2 (I2S) / 2 / **USB 2.0 FS (CTC)** / 2× 12-bit DAC |
| **PY32F040** | **`PY32F040C1BT6`** | **`C42442610`** | **LQFP-48 7×7 (0.5 mm)** | **Yes** | **2,365 / 2,365** | **$0.60 / $0.48** | **72 MHz** | **128 KB / 16 KB** | **42** | **13 (incl. 32-bit TIM2)** | **4 / 2 (I2S) / 2 / No USB / No DAC** |
| **PY32F040** | `PY32F040K2BU6TR` | `C52711762` | QFN-32 4×4 (0.4 mm) | No (Standard)* | 2,963 / 2,963 | $0.45 / $0.40 | 72 MHz | 128 KB / 16 KB | 28 | 13 | 4 / 2 (I2S) / 2 / No USB |
| **PY32F040** | `PY32F040R1BT6` | `C20416702` | LQFP-64 10×10 (0.5 mm) | Yes | 188 / 82 | $0.67 / $0.55 | 72 MHz | 128 KB / 16 KB | 58 | 13 | 4 / 2 (I2S) / 2 / No USB |
| **PY32F030** | **`PY32F030K18T6`** | **`C3018719`** | **LQFP-32 7×7 (0.8 mm)** | **Yes** | **3,789 / 3,784** | **$0.55 / $0.45** | **48 MHz** | **64 KB / 8 KB** | **28** | **5 GP/Adv + LPTIM + 2 WDG** | **2 / 2 / 1 / No USB** |
| **PY32F030** | `PY32F030K28T6` | `C3018720` | LQFP-32 7×7 (0.8 mm) | Yes | 3,618 / 3,613 | $0.61 / $0.48 | 48 MHz | 64 KB / 8 KB | 28 | 5 GP/Adv + LPTIM + 2 WDG | 2 / 2 / 1 / No USB (Pinout2 variant) |
| **PY32F030** | `PY32F030F28P6TU` | `C3018716` | TSSOP-20 (0.65 mm) | Yes | 7,807 / 7,807 | $0.41 / $0.32 | 48 MHz | 64 KB / 8 KB | 18 | 5 GP/Adv + LPTIM + 2 WDG | 2 / 2 / 1 / No USB |
| **PY32F003** | `PY32F003F18P6TU` | `C5379864` | TSSOP-20 (0.65 mm) | Yes | 17,311 / 16,818 | $0.31 / $0.24 | 32 MHz | 64 KB / 8 KB | 18 | 5 GP/Adv + LPTIM + 2 WDG | 2 / 2 / 1 / No USB |
| **PY32F003** | `PY32F003F16U6TR` | `C3018714` | QFN-20 3×3 (0.4 mm) | No (Standard) | 3,601 / 3,580 | $0.33 / $0.26 | 32 MHz | 32 KB / 4 KB | 18 | 5 GP/Adv + LPTIM + 2 WDG | 2 / 2 / 1 / No USB |
| **PY32F002A** | `PY32F002AF15P6TU` | `C5292059` | TSSOP-20 (0.65 mm) | Yes | 32,351 / 32,340 | $0.22 / $0.17 | 24 MHz | 20 KB / 3 KB | 18 | TIM1, TIM16, LPTIM | 1 / 1 / 1 / No USB (shares die w/ F030) |
| **PY32F002B** | `PY32F002BF15U6TR` | `C7469099` | QFN-20 3×3 (0.4 mm) | No (Standard) | 117,604 / 108,080 | $0.17 / $0.13 | 24 MHz | 24 KB / 3 KB | 18 | TIM1, TIM14, LPTIM | 1 / 1 / 1 / No USB |

*\*Note: 4×4 mm QFN-32 packages have 0.4 mm lead pitch; JLCPCB Economic PCBA caps fine-pitch QFN/QFP at ≥ 0.5 mm (Standard supports down to 0.4 mm).*

**Datasheet Links (LCSC CDN):**
- `PY32F071`: [Puya PY32F071 Datasheet V1.4 (`C7434410`)](https://datasheet.lcsc.com/datasheet/pdf/a16889b873f50f50e39106ccb22ec5d5.pdf?productCode=C7434410)
- `PY32F040`: [Puya PY32F040 Datasheet (`C42442610`)](https://datasheet.lcsc.com/datasheet/pdf/25b5d543357e76af6dc309948c7d9155.pdf?productCode=C42442610)
- `PY32F030`: [Puya PY32F030 Datasheet (`C3018719`)](https://datasheet.lcsc.com/datasheet/pdf/b50f46ebe50d9b5ffc8bba3570f14d78.pdf?productCode=C3018719)
- `PY32F003`: [Puya PY32F003 Datasheet (`C5379864`)](https://datasheet.lcsc.com/datasheet/pdf/e2bb5dffcc07cf04bf575f79a7373129.pdf?productCode=C5379864)
- `PY32F002A`: [Puya PY32F002A Datasheet (`C5292059`)](https://datasheet.lcsc.com/datasheet/pdf/646f0fe3e3fe4f6c28abfb697254cfda.pdf?productCode=C5292059)

**Drum Sequencer Sizing Note:**  
For an 8-voice Eurorack drum sequencer (e.g., 8 trigger outputs, accent/clock/reset I/O, step LEDs/buttons or shift-register bus, encoder, MIDI UART), **PY32F002A/003 (18 GPIOs)** is pin-starved and forces heavy external I/O expansion. **`PY32F030K18T6` (28 GPIOs, 64 KB Flash)** is viable with shift registers, while **`PY32F040C1BT6` (42 GPIOs, 128 KB Flash)** and **`PY32F071C1BU6TR` (42 GPIOs, 128 KB Flash, USB 2.0 FS, 2× DAC)** provide ample headroom for direct I/O, pattern storage in Flash, and rich sequencing firmware.

---

## 2. Viable USB-C Programming Architectures

### Option A: Native USB 2.0 Full-Speed (`PY32F071C1BU6TR`)

- **USB Hardware (`PY32F071` Datasheet V1.4, Section 2.26 p. 26 & Table 3-2 p. 45):**
  - Integrated USB 2.0 FS device (12 Mbps), 1–6 endpoints, 1024-byte dedicated packet SRAM (`0x4000 6000`), dual-buffering for bulk/isochronous endpoints.
  - Pins: `PA11` = `USB_DM` (pin 32 on QFN-48), `PA12` = `USB_DP` (pin 33 on QFN-48), both `COM_U` (5 V-tolerant USB PHY I/O). Internal pull-up is integrated in the PHY (no external 1.5 kΩ `D+` pull-up required).
  - **Crystalless USB (`CTC`, Section 2.20 p. 23):** Hardware Clock Trimming Controller automatically trims the 16 MHz HSI (fed into PLL ×3 → 48 MHz) using `USBD_SOF` packets as reference. No external crystal is strictly required for USB.
- **Bootloader & Flashing Caveat:**
  - `PY32F071` has a 12 KB System Memory ROM (`0x1FFF 0000–0x1FFF 2FFF`, Table 4-1 p. 57) entered when `PF8-BOOT0 = 1` (pin 44, internal pull-down enabled by default, p. 52 note 3) and `nBOOT1 = 1` (factory default) across reset (`PF2-NRST`, pin 7).
  - **Important verification note:** `PY32F071` Datasheet Section 2.3 (p. 11) explicitly states the System Memory bootloader downloads Flash via **USART**, while the open-source **`puyaisp`** tool (`wagiminator/MCU-Flash-Tools`) documents **USB HID ISP (`PID 0x0448`)** on PY32F07x devices. Before committing to a USB-only flashing workflow without a UART bridge, **verify USB HID ISP enumeration on a physical `PY32F071C1BU6TR` sample**. Even if factory ROM USB ISP works, keeping the edge-mounted SWD header guarantees brick-proof recovery and allows flashing a custom **USB DFU / USB-MIDI / CDC** application or second-stage bootloader.
- **Pros:** Eliminates USB-UART bridge IC (-$0.65 BOM, -$3 JLCPCB Extended fee); unlocks **native USB-MIDI** and **USB-CDC** firmware features on the sequencer; adds 2× 12-bit DACs.
- **Cons:** 0.4 mm QFN-48 pitch forces JLCPCB Standard PCBA; manual `BOOT0`+`NRST` (or software jump-to-bootloader) unless custom bootloader handles auto-DFU.

---

### Option B: USB-UART Bridge + Factory USART ROM Bootloader (`PY32F040` / `PY32F030`)

Every PY32 family includes a factory STM32-compatible USART ISP bootloader in System Memory:
- **Boot pins:** `BOOT0` HIGH during `NRST` rising edge (`PF4` on PY32F030, `PF8` on PY32F040/071; `nBOOT1 = 1` factory default).
- **USART1 ISP pins:** `PA9` (MCU TX → bridge RXD) and `PA10` (MCU RX ← bridge TXD). Note that `PA9`/`PA10` are completely separate from SWD (`PA13`/`PA14`), so UART programming and SWD debugging never conflict.

#### JLCPCB-Stocked USB-UART Bridge Comparison

Verified from `jlcsearch`, `wmsc.lcsc.com`, and **WCH `CH340` Datasheet v3D** ([LCSC PDF](https://datasheet.lcsc.com/datasheet/pdf/a3b2ca2c7638da2635df3f5b1d90bcc0.pdf?productCode=C968586)):

| IC | LCSC # | Package (Pitch) | JLCPCB Basic? | Stock | Price (1 / 10+) | Crystal Needed? | `DTR#` + `RTS#`? | Anti-Backpowering (Dual Supply)? | Auto-Reset / One-Click ISP Notes |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`CH340X`** | **`C3035748`** | **MSOP-10 (0.5 mm)** | Extended | **80,276** | **$0.66** | **No** | **Yes (`RTS#` + pin 6 `TNOW/DTR#`)** | **Yes (5V-tolerant IO, blocks inward backpower)** | **Best choice:** Per WCH Datasheet v3D §5.3 & §7.9, a single **4.7 kΩ pull-down** on pin 6 puts it in **open-source enhanced `DTR#` mode** (defaults LOW for `BOOT0`, drives HIGH on download). `RTS#` drives `NRST` via 1–2 kΩ series resistor. **Zero external transistors!** |
| **`CH340K`** | **`C968586`** | **ESSOP-10 (1.0 mm)** | Extended | **50,914** | **$0.64 / $0.55** | **No** | **Yes (`DTR#` pin 4, `RTS#` pin 6)** | **Yes (3 built-in diodes on TXD/RXD/RTS#, §7.8)** | Full `DTR#`/`RTS#`, easy 1.0 mm pitch. `DTR#` is standard push-pull (not open-source), so active-HIGH `BOOT0` requires standard 2-transistor auto-reset circuit. |
| **`CH340C`** | **`C84681`** | **SOP-16 (1.27 mm)** | Extended | **47,603** | **$0.55 / $0.46** | **No** | **Yes (full modem pins)** | Batch 4xxx+ blocks inward backpower (§5.1) | Easiest to hand-solder (1.27 mm), cheapest. Uses standard 2-transistor auto-reset circuit (or open-source `DTR#` on pin 8 `OUT#` for batch 4xxxB40+, §5.3). |
| **`CH340N`** | `C2977777` | SOP-8 (1.27 mm) | Extended | 47,464 | $0.60 / $0.50 | No | **No (`RTS#` only, no `DTR#`)** | Batch 4xxx+ blocks inward backpower | **Not recommended for one-click ISP** — lacks `DTR#`, requires manual `BOOT0` button press. |
| **`CH340E`** | `C99652` | MSOP-10 (0.5 mm) | Extended | 96,439 | $0.68 / $0.57 | No | **No (`RTS#` + `TNOW`, no `DTR#`)** | No | Superseded by `CH340X` (pin-compatible upgrade with enhanced `DTR#` and 5V-tolerant IO). |
| **`CP2102N`** | `C969913` | QFN-20 3×3 (0.5 mm) | Extended | 5,221 | $2.04 / $1.73 | No | Yes (`DTR`/`RTS`) | Needs VBUS divider / self-powered config | Built-in 100 mA 3.3 V LDO, native macOS/Linux/Win drivers, ~3× cost of `CH340X`/`CH340C`. |

**Recommendation for Bridge Path:** Use **`CH340X` (`C3035748`)** if minimizing BOM/space (0.5 mm pitch, Economic PCBA, zero transistors for one-click ISP), or **`CH340C` (`C84681`)** + classic dual-NPN (`MMBT3904` / `S8050` Basic) if preferring 1.27 mm pitch for easy hand rework.

---

## 3. External Components & Clock Accuracy (MIDI & USB)

### Internal HSI Accuracy vs. 31,250 Baud MIDI & USB
- **Puya HSI Datasheet Specs (`PY32F071` Table 5-15 p. 67; `PY32F030` datasheet):**
  - At $T_A = 25\,^\circ\text{C}$: **$\pm 1\%$** (typical factory trim $\pm 0.75\%$).
  - Across $T_A = 0\,^\circ\text{C}\text{ to }85\,^\circ\text{C}$: **$\pm 2\%$** (and $-4\%\text{ to }+2\%$ down to $-40\,^\circ\text{C}$).
- **MIDI 1.0 Specification:** Requires $31,250\text{ baud} \pm 1\%$. Inside a warm Eurorack case ($40\text{–}55\,^\circ\text{C}$), untrimmed HSI can drift past $\pm 1\%$ and cause occasional framing errors on strict hardware MIDI receivers.
- **Design Guidance:**
  - **UART ISP Bootloader:** Tolerates $> \pm 2\%$ (auto-baud detection); HSI works reliably with no crystal.
  - **Native USB on `PY32F071`:** Hardware `CTC` trims HSI to $< \pm 0.25\%$ from `USBD_SOF` — **crystalless USB works out of the box**.
  - **Hardware DIN/TRS MIDI (31,250 baud):** Include an **8 MHz or 16 MHz external HSE crystal** (e.g., SMD 3225 8 MHz `C5310727` or `C49158085`, ~$0.14, Extended, plus two 18–20 pF Basic 0603 load caps) on `PF0-OSC_IN` / `PF1-OSC_OUT` — or populate footprints as optional DNP if MIDI is secondary.

### USB-C Support Components (JLCPCB-Stocked)
| Function | Recommended Part | LCSC # | Package | Basic / Extended | Stock | Unit Price | Notes |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| USB-C 2.0 Receptacle (16-pin) | `TYPE-C-31-M-12` (Hroparts) | `C165948` | SMD 16P | Extended | 188,637 | $0.19 | Industry-standard 16-pin USB 2.0 receptacle, well-verified KiCad footprints |
| USB-C 2.0 Receptacle (Budget) | `TYPE-C 16PIN 2MD(073)` | `C2765186` | SMD 16P | Extended | 1,004,606 | $0.075 | Ultra-high stock, lower cost |
| CC1 & CC2 Pull-downs (×2) | `0603WAF5101T5E` (5.1 kΩ 1%) | **`C23186`** | 0603 | **Basic** | 14,006,533 | $0.0015 | **Mandatory:** One 5.1 kΩ resistor each on `CC1` and `CC2` to GND for 5V USB-C sink detection |
| USB ESD Protection | `USBLC6-2SC6` (ST or clone) | `C2827654` / `C7519` | SOT-23-6 | Extended | 176,153 / 1,890 | $0.045 / $0.16 | Protects `D+`, `D-`, and `VBUS`; low capacitance (< 3 pF) |
| Power OR-ing Schottky (×2) | `1N5819WS` (40 V 1 A) | **`C191023`** | SOD-323 | **Basic** | 4,640,532 | $0.014 | Low $V_f$ (~0.35 V @ 100 mA) for VBUS / Eurorack OR-ing |
| Boot / Reset RC & Pull-down | 10 kΩ / 4.7 kΩ + 100 nF 0603 | Basic | 0603 | **Basic** | Millions | $0.002 | 100 nF on `NRST` to GND (internal ~50 kΩ pull-up present); 4.7 kΩ–10 kΩ pull-down on `BOOT0` |

*USB D+/D- Series Resistors:* Per WCH `CH340` Datasheet v3D §4 (p. 2), **do not** place series resistors on `UD+`/`UD-` for CH340. For native USB on `PY32F071`, route `PA11`/`PA12` directly through `USBLC6-2SC6` as a tight 90 Ω differential pair (optional 0 Ω / 22 Ω footprints if desired, though Puya's integrated PHY does not require external 22 Ω termination).

---

## 4. Open-Source Flashing & SDK Toolchains

| Tool / SDK | Type | PY32F002A/003/030 | PY32F040 | PY32F071 / F072 | Notes & Primary Source |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **`IOsetting/py32f0-template`** | C (HAL + LL, Make/CMake, ARM GCC) | Full | Full | Headers + Startup + HAL/LL | Primary community C template ([github.com/IOsetting/py32f0-template](https://github.com/IOsetting/py32f0-template)); supports J-Link, CMSIS-DAP/DAPLink, ST-Link, PyOCD, OpenOCD. |
| **`OpenPuya/PY32F072_Firmware`** | Vendor HAL/LL/USB SDK | N/A | N/A | Full (incl. USB examples) | Official Puya firmware library mirror for F071/F072 USB stack & CTC setup. |
| **`puyaisp`** (`wagiminator/MCU-Flash-Tools`) | Python CLI Flasher (UART & USB HID) | Full (UART) | Full (UART) | Full (UART + USB HID `0x0448`) | `pip install puyaisp`; cross-platform (macOS/Linux/Win), ideal for end-user USB-C firmware updates ([github.com/wagiminator/MCU-Flash-Tools](https://github.com/wagiminator/MCU-Flash-Tools)). |
| **`probe-rs`** | Rust/SWD Flasher + RTT Debugger | Full | Full | Supported | Native Cortex-M0+ SWD flashing, GDB server, and RTT logging with DAPLink/ST-Link/J-Link ([probe.rs](https://probe.rs)). |
| **`pyOCD`** | Python SWD Debugger/Flasher | Needs Puya `.pack` | Needs Puya `.pack` | Needs Puya `.pack` | Requires loading Puya CMSIS-Pack (`.pack`) for `.FLM` flash algorithms; some community reports of breakpoint quirks vs. `probe-rs`. |
| **`OpenOCD`** | C SWD Debugger/Flasher | Fork / Puya build | Fork / Puya build | Fork / Puya build | Mainline OpenOCD lacks PY32 flash driver; requires Puya's vendor-patched OpenOCD or community fork. |
| **`py32-rs` (`py32-hal`)** | Rust Embedded HAL / Embassy | Mature | Supported | Supported | Active Rust ecosystem paired with `probe-rs` and `puyaisp`. |
| **`Arduino_Core_PY32`** | Arduino / PlatformIO | Supported | Partial | Partial | Best for F002A/F003/F030; C (`py32f0-template`) or Rust (`py32-rs`) is stronger for F040/F071. |

**Toolchain Takeaway:** Combining **`IOsetting/py32f0-template`** (or `py32-rs`) + **`probe-rs`** (over the horizontal SWD header for development/debugging) + **`puyaisp`** (over USB-C for field firmware updates) provides a 100% open-source, macOS/Linux/Windows workflow with no proprietary IDE lock-in.

---

## 5. Safe Coexistence: USB-C VBUS + Eurorack 10-Pin IDC Power + Horizontal SWD

In a Eurorack module, three external connections can be plugged in simultaneously or independently:
1. **Eurorack 10-pin IDC power** (`+12V`, `-12V`, `GND`)
2. **USB-C port** (`VBUS = +5V`, `GND`, `D+`, `D-`)
3. **Edge-mounted horizontal SWD header** (`3V3/VTREF`, `SWDIO`, `SWCLK`, `NRST`, `GND`)

### Recommended Power-Domain Architecture

```
Eurorack 10-pin IDC:
  +12V ──[1N5819WS]──┬──> Analog/Voice +12V rail (op-amps, trigger drivers)
                     └──> +5V Buck/LDO (or direct to 3.3V LDO if low current) ──[D1: 1N5819WS]──┐
  -12V ──[1N5819WS]─────> Analog/Voice -12V rail                                               ├──> 3.3V LDO (e.g. AMS1117-3.3 / XC6206 / ME6211) ──> VDD_3V3 (MCU + Logic)
                                                                                               │
USB-C Receptacle:                                                                              │
  VBUS (+5V) ───────────[500mA Polyfuse]────────────────────────────────────────[D2: 1N5819WS]─┘
```

1. **Dual-Schottky OR-ing Ahead of the 3.3 V LDO (Never OR Directly on `VDD_3V3`):**
   - Place two **JLCPCB Basic `1N5819WS` (`C191023`)** Schottky diodes (`D1` from Eurorack-derived `+5V`, `D2` from USB `VBUS`) feeding the input of a **single 3.3 V LDO** (e.g., `ME6211C33M5G-N` or `AMS1117-3.3` with low dropout so $5\text{ V} - 0.35\text{ V} = 4.65\text{ V} \gg 3.3\text{ V} + V_{\text{do}}$).
   - **Why this is safe:**
     - **USB-only (bench flashing):** `D2` powers `VDD_3V3` (MCU + LEDs/digital logic) cleanly from the computer without ever back-feeding the Eurorack `+12V`/`-12V` rails (blocked by `D1` and the upstream Eurorack regulator).
     - **Eurorack-only (in rack):** `D1` powers `VDD_3V3`; `D2` blocks any current from flowing out the USB-C `VBUS` pin into an unpowered host.
     - **Both plugged in simultaneously:** Whichever rail is slightly higher supplies the 3.3 V LDO; neither power supply fights or back-feeds the other.
   - **Bridge IC Power (if using Option B `CH340X`/`CH340K`):** Power `CH340X` from `VDD_3V3` (`VCC` tied to `V3` = 3.3 V, WCH Datasheet §7.6) so MCU and CH340X always share the exact same 3.3 V logic domain with zero I/O back-powering. (Alternatively, if powered from `VBUS`, `CH340X`/`CH340K` have built-in anti-inward-backpower protection per WCH §7.8, and `CH340X` is 5 V-tolerant.)
2. **Ground-Loop & Audio Noise Consideration:**
   - USB `GND` must connect to digital/system `GND` for signaling. When a Eurorack case and a grounded desktop/laptop are connected simultaneously via USB-C, a USB ground loop can inject audible whine into the analog drum voices.
   - Mitigate by: (a) star-grounding / partitioning digital MCU+USB return currents away from analog drum-voice ground, (b) recommending USB-C be unplugged during audio performance (or used with a cheap ADuM3160 USB isolator when live-debugging in a powered rack), and (c) tying the USB-C metal shell to GND via a 1 MΩ ∥ 4.7 nF RC network (or directly to chassis/GND with a 0 Ω option).
3. **Edge-Mounted Horizontal SWD Header Coexistence:**
   - **Pinout (5-pin 2.54 mm right-angle header on board edge):** `1: 3V3 (VTREF)` | `2: SWDIO (PA13)` | `3: SWCLK (PA14)` | `4: NRST (PF2)` | `5: GND`.
   - **No pin conflicts:** `PA13`/`PA14` are dedicated SWD pins on reset (internal pull-up on `PA13`, internal pull-down on `PA14`, `PY32F071` p. 52 note 2) and do not overlap with USB (`PA11`/`PA12`) or `USART1` ISP (`PA9`/`PA10`).
   - **Power safety:** Standard SWD probes (ST-Link, J-Link, CMSIS-DAP) use pin 1 (`VTREF`) as a voltage-sense input, not a power source. Do **not** tie probe 3.3 V output directly to `VDD_3V3` if USB or Eurorack power is connected; power the target via USB-C or Eurorack while debugging over SWD.
   - **Reset coexistence:** If using `CH340X` `RTS#` → `NRST`, place a **1 kΩ–2 kΩ series resistor** (per WCH Datasheet v3D §7.9 p. 10) between `CH340X` `RTS#` and the MCU `NRST` net so that the SWD probe's `NRST` driver (or a manual reset button) can cleanly pull `NRST` low without fighting `CH340X`'s push-pull `RTS#` output.
