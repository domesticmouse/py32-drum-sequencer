# Select PY32F040 MCU and I/O Expansion

| Field | Value |
| --- | --- |
| **Session ID** | `antigravity:752d3df6-6d0c-4e03-acba-d2ff642ec04d` |
| **Agent / Model** | `antigravity` / `gemini-4-neon` |
| **Started (UTC)** | `2026-12-14T05:41:33.509204Z` |
| **Ended (UTC)** | `2026-12-14T06:00:09Z` |
| **Messages** | 6 visible (3 user, 28 total stored) |
| **Tokens** | 24,830 output / 100,165 peak context |
| **Health** | A (100) |
| **Raw Export** | [`../raw/07-select-py32f040-mcu-and-io-expansion.jsonl`](../raw/07-select-py32f040-mcu-and-io-expansion.jsonl) |

**Tool Calls:** Bash: 19, Read: 9, Tool: 13

---

## 1. User (ordinal 0 — 2026-12-14 05:41:33Z)

/wayfinder https://github.com/domesticmouse/py32-drum-sequencer/issues/1

## 2. Assistant (ordinal 33 — 2026-12-14 05:43:09Z)

I've loaded the map ([34 HP Eurorack Techno Drum Sequencer — Hardware & Firmware Design Spec](https://github.com/domesticmouse/py32-drum-sequencer/issues/1)) and claimed the first frontier ticket: **[Select exact Puya PY32 MCU, programming architecture, and I/O expansion](https://github.com/domesticmouse/py32-drum-sequencer/issues/8)**.

Before drafting Round 1, I verified the pin budget against the locked controls and electrical interfaces, and caught one key hardware detail: Tayda's 3 mm bi-color LED (`A-1076`, Kento `3ARG4HWC`) is a **2-pin bidirectional (anti-parallel)** LED rather than 3-pin common-cathode.

Here is **Round 1** of the design tree for the digital core:

---

❓ **Q1** - **MCU Selection & JLCPCB PCBA Tier**: Since USB-MIDI was ruled out of scope (USB-C is strictly for flashing, debug, and bench power), should we lock **`PY32F040C1BT6`** (`C42442610`, LQFP-48, 0.5 mm pitch, 72 MHz, 128 KB Flash / 16 KB RAM, 42 GPIOs, 4× USART, 13 timers incl. 32-bit `TIM2`) paired with **`CH340X`** (`C3035748`, MSOP-10, 0.5 mm pitch, zero-transistor one-click UART ISP)?
- **Why this over `PY32F071C1BU6TR` (`C7434410`)**: `PY32F071`'s 0.4 mm QFN-48 pitch forces JLCPCB Standard PCBA (higher assembly fee than Economic + `CH340X`), and its factory USB HID ISP is unverified on silicon vs. `CH340X`'s guaranteed one-click factory `USART1` bootloader.
- **Why this over `PY32F030K18T6` (`C3018719`)**: `PY32F030` (28 GPIOs, 48 MHz) leaves almost zero spare pins after our 25 dedicated I/Os and runs `ACC` PWM right at the `187.5 kHz` floor (vs. `281.25 kHz` on `PY32F040`).

➡️ Yes — lock `PY32F040C1BT6` (`C42442610`) + `CH340X` (`C3035748`) to stay on JLCPCB Economic PCBA with 72 MHz / 128 KB Flash headroom and one-click USB-C flashing.

---

❓ **Q2** - **External HSE Crystal for MIDI Baud Accuracy**: Inside a warm Eurorack case (`40–55 °C`), the PY32 internal HSI can drift up to `±2%`, exceeding the MIDI 1.0 `31,250 baud ±1%` tolerance. Should we populate an **external 8 MHz SMD crystal** (e.g., 3225 package + two 18–20 pF Basic 0603 load caps) on `PF0`/`PF1` for rock-solid MIDI baud and low-jitter internal clock timing?

➡️ Yes — include an external 8 MHz HSE crystal on `PF0`/`PF1` so TRS MIDI baud and internal BPM clock are rock-solid across case temperatures.

---

❓ **Q3** - **USB-C, Horizontal SWD, & Eurorack Power Coexistence**: Should we lock the following three-way coexistence design?
1. **Dual-Schottky OR-ing ahead of the 3.3 V LDO**: Two Basic `1N5819WS` (`C191023`) diodes — one from Eurorack-derived `+5 V`, one from USB-C `VBUS` (behind a `500 mA` polyfuse) — feeding the single `3.3 V` LDO, with `CH340X` powered from `VDD_3V3` so there is zero back-feeding or cross-domain leakage when plugged into USB-C, Eurorack, or both.
2. **Edge-mounted 5-pin horizontal SWD header** (`2.54 mm` right-angle): `1: 3V3 (VTREF)` | `2: SWDIO (PA13)` | `3: SWCLK (PA14)` | `4: NRST (PF2)` | `5: GND`.
3. **Reset coexistence & manual fallback**: A `1.5 kΩ` series resistor between `CH340X RTS#` and `NRST` (so an SWD probe can cleanly pull `NRST` low without fighting `CH340X`), plus small rear-side `RST` and `BOOT0` SMD tactile buttons (or test pads) as a brick-proof fallback.

➡️ Yes — lock the dual-Schottky OR-ing ahead of the 3.3 V LDO, 5-pin horizontal SWD header, `1.5 kΩ` `RTS#→NRST` isolation, and rear `RST`/`BOOT0` fallback buttons.

---

❓ **Q4** - **LED & 7-Segment Display Driver Architecture**: Because Tayda `A-1076` is a **2-pin anti-parallel** bi-color LED, each LED lights Red (`1/0`), Green (`0/1`), Off (`0/0`), or Amber (alternating `1/0 ↔ 0/1` at ~250 Hz) between two push-pull outputs. `74HC595D` (`C5947`) is a **JLCPCB Basic part** (`$0` feeder fee, `~$0.05` each). Should we drive all indicators on a single SPI chain of **`7× 74HC595D`** (`6×` directly driving the 24× `A-1076` LEDs with 1× `330 Ω` Basic resistor per LED = `~3.6 mA/LED`, `< 90 mA` worst-case total, zero multiplexing ghosting; plus `1×` driving the 8 segments of the 3-digit 0.36" CC 7-segment display with 3× Basic `MMBT3904` low-side digit NPNs)?
- *Alternative*: Switch to Tayda's 3-pin Common Cathode bi-color LEDs or a dedicated Extended driver IC (`HT16K33` / `MAX7219`).

➡️ Yes — keep `A-1076` (2-pin) and use `7× 74HC595D` (`C5947`, JLCPCB Basic) + `3× MMBT3904` on one SPI bus for zero Extended IC fees, crisp static/250 Hz bi-color LEDs, and bright 3-digit 7-segment readout.

---

❓ **Q5** - **Button & Switch Input Scanning (24 Tact Switches + `ENC_SW` + `EDIT/PERF`)**: On `PY32F040C1BT6` (38 usable GPIOs after SWD + HSE), our dedicated I/Os + SPI + 3 digit-enables use **27 GPIOs**, leaving **11 GPIOs**.
- **Option A (Recommended)**: **4× `74HC165` PISO shift registers** sharing the SPI clock (`+2` GPIOs: `MISO` + `SH/LD`), reading all 26 inputs (24 buttons + `ENC_SW` + `EDIT/PERF` + 6 spares) with **100% N-key rollover**, zero diodes, simpler PCB routing, and **9 spare MCU GPIOs** (cost: 1 Extended IC feeder fee).
- **Option B**: **5×5 diode matrix** (`10` GPIOs + `25× 1N4148WS` Basic diodes) + `EDIT/PERF` on `1` GPIO — `$0` Extended fee, 100% N-key rollover, but consumes **38/38 GPIOs** (0 spares) and adds 25 diodes to route.

➡️ Yes — use **Option A (`4× 74HC165` on the SPI bus)** for clean routing, zero diodes, full N-key rollover for live combos, and 9 spare MCU GPIOs.

---

❓ **Q6** - **Non-Volatile Pattern & Kit Storage**: Should we store patterns, chains, and global settings (MIDI channel, clock mode, PPQN) in **`PY32F040`'s internal upper Flash** (e.g., 32–64 KB reserved with simple wear-leveling; `$0` BOM, 0 pins, saving explicitly via the `PARAM` Save action so a ~3 ms Flash erase never stalls a live beat), or add an **external I2C EEPROM** (e.g., `AT24C64` / `BL24C64A`, allows non-blocking background auto-save while playing)?

➡️ Yes — start with **internal `PY32F040` upper Flash** (explicit Save via `PARAM`, `$0` extra BOM/routing) unless you specifically want silent background auto-save mid-performance.

## 3. User (ordinal 34 — 2026-12-14 05:51:13Z)

yes

## 4. Assistant (ordinal 56 — 2026-12-14 05:57:09Z)

Resolved and closed **[Select exact Puya PY32 MCU, programming architecture, and I/O expansion](https://github.com/domesticmouse/py32-drum-sequencer/issues/8)**, and updated **[34 HP Eurorack Techno Drum Sequencer — Hardware & Firmware Design Spec](https://github.com/domesticmouse/py32-drum-sequencer/issues/1)**.

### Locked Digital Core Summary
- **MCU & Clock**: `PY32F040C1BT6` (`C42442610`, LQFP-48 0.5 mm, 72 MHz, 128 KB Flash / 16 KB RAM, JLCPCB Economic PCBA) + `8 MHz` Basic HSE crystal (`X50328MSB2GI`, `C115962`, SMD5032-2P) for `±1%` MIDI baud and `281.25 kHz` 8-bit `ACC` PWM.
- **USB-C, SWD, & Power Coexistence**: `CH340X` (`C3035748`) zero-transistor one-click `USART1` ISP (`4.7 kΩ` `BOOT0` pull-down, `1.5 kΩ` `RTS#→NRST` isolation) + dual `1N5819WS` Schottky OR-ing ahead of the 3.3 V LDO + 5-pin horizontal SWD header + rear `RST`/`BOOT0` fallback buttons.
- **I/O Expansion & Persistence**: Hardware `SPI1` (Mode 2) driving `7× 74HC595D` (`C5947` Basic: `6×` for 24× 2-pin `A-1076` bi-color LEDs + `1×` with `3× MMBT3904` for the 3-digit 7-segment LED) and `4× 74HC165D` (`C5613`: 26 switch inputs, 100% N-key rollover, 9 spare MCU GPIOs); internal upper Flash (`32–64 KB`) with explicit Save via `PARAM`.

### Graduated from Fog of War
With the digital core locked, three items graduated from **Not yet specified** into child tickets:
- [Design PCB mechanical architecture and 34 HP stack-up](https://github.com/domesticmouse/py32-drum-sequencer/issues/11) (`wayfinder:grilling`)
- [Specify Eurorack power supply, regulation, and rail current budget](https://github.com/domesticmouse/py32-drum-sequencer/issues/12) (`wayfinder:grilling`)
- [Specify PY32F040 firmware architecture, timing engine, and Flash persistence](https://github.com/domesticmouse/py32-drum-sequencer/issues/13) (`wayfinder:grilling`)

### Current Frontier (Next Session)
1. [Define front panel aesthetic, finish, and artwork direction](https://github.com/domesticmouse/py32-drum-sequencer/issues/9) (`wayfinder:grilling`)
2. [Verify 12-jack top-row spacing (with CV IN) on C1-7SEG 34 HP panel mockup](https://github.com/domesticmouse/py32-drum-sequencer/issues/10) (`wayfinder:prototype`)
3. [Design PCB mechanical architecture and 34 HP stack-up](https://github.com/domesticmouse/py32-drum-sequencer/issues/11) (`wayfinder:grilling`)
4. [Specify Eurorack power supply, regulation, and rail current budget](https://github.com/domesticmouse/py32-drum-sequencer/issues/12) (`wayfinder:grilling`)
5. [Specify PY32F040 firmware architecture, timing engine, and Flash persistence](https://github.com/domesticmouse/py32-drum-sequencer/issues/13) (`wayfinder:grilling`)

Start a fresh session with `/wayfinder https://github.com/domesticmouse/py32-drum-sequencer/issues/1` when you're ready to tackle the next ticket.

## 5. User (ordinal 57 — 2026-12-14 05:57:23Z)

/rename-tab

## 6. Assistant (ordinal 68 — 2026-12-14 05:58:03Z)

Renamed this conversation tab to **Select PY32F040 MCU and I/O Expansion**.
