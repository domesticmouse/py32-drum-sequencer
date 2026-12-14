# PY32F040 Firmware & Timing Architecture

| Field | Value |
| --- | --- |
| **Session ID** | `antigravity:c5c52ba7-eaf5-4d72-a7e7-907164706988` |
| **Agent / Model** | `antigravity` / `gemini-4-neon` |
| **Started (UTC)** | `2026-12-14T07:49:09.747073Z` |
| **Ended (UTC)** | `2026-12-14T08:08:16Z` |
| **Messages** | 8 visible (4 user, 29 total stored) |
| **Tokens** | 22,512 output / 91,249 peak context |
| **Health** | A (100) |
| **Raw Export** | [`../raw/12-py32f040-firmware-and-timing-architecture.jsonl`](../raw/12-py32f040-firmware-and-timing-architecture.jsonl) |

**Tool Calls:** Bash: 21, Read: 7, Tool: 2, Write: 3

---

## 1. User (ordinal 0 — 2026-12-14 07:49:09Z)

/wayfinder  https://github.com/domesticmouse/py32-drum-sequencer/issues/1

## 2. Assistant (ordinal 27 — 2026-12-14 07:50:51Z)

I have claimed [Specify PY32F040 firmware architecture, timing engine, and Flash persistence](https://github.com/domesticmouse/py32-drum-sequencer/issues/13) (the first open frontier ticket on [34 HP Eurorack Techno Drum Sequencer — Hardware & Firmware Design Spec](https://github.com/domesticmouse/py32-drum-sequencer/issues/1)).

Here is **Round 1** of the design frontier — reply with `yes` to any question to accept the recommendation, or tell me what you'd like to change:

---

❓ **Q1** - **Language, SDK, & Build/Flash Workflow**: Should we build the firmware in **C11** using `IOsetting/py32f0-template` (LL drivers for timing-critical paths, HAL for clock/Flash init) + `arm-none-eabi-gcc` + CMake/Make, flashing via **`probe-rs`** over horizontal SWD during development and **`puyaisp`** over USB-C (`CH340X`) for field updates — with the pure-C sequencer engine separated so it compiles and unit-tests natively on macOS/Linux? *(Alternative: Rust via `py32-rs`, which has thinner `PY32F040` peripheral/Flash coverage than `py32f0-template`.)*

➡️ Yes — **C11 on `IOsetting/py32f0-template` (LL + minimal HAL)** + `arm-none-eabi-gcc` + `probe-rs` (SWD) + `puyaisp` (USB-C), with a host-native C unit test target for the sequencer engine.

---

❓ **Q2** - **Real-Time Timer, ISR, & Scheduling Architecture**: Should we use a **bare-metal interrupt-driven scheduler** (no RTOS) with these hardware peripheral roles?
- **`TIM3` (4× 8-bit PWM @ `281.25 kHz`)**: hardware PWM for `ACC 1–4` (`0–255` → `0.00–10.56 V`).
- **`TIM2` (32-bit free-running @ `1 MHz` / `1 µs` resolution, NVIC Priority 0)**: hardware Output Compare ISR driving a microsecond event queue (`ACC` pre-settle at `t − 500 µs`, `TRIG` rising edge at `t`, `TRIG` falling edge + `ACC → 0 V` at `t + 5 ms`, `CLK OUT` `5 ms`, swing & ratchet sub-events) for `< 10 µs` trigger jitter.
- **EXTI on `CLK IN` & `RST/RUN IN` (Priority 0)**: timestamps edges directly against `TIM2->CNT` for sub-10 µs sync and period tracking (for `1/2/4 PPQN` → `24 PPQN` `MIDI OUT` clock multiplication).
- **`USART2` MIDI RX/TX (Priority 1)**: lock-free ring buffers (`64 B` RX / `128 B` TX) with immediate dispatch of Real-Time bytes (`0xF8`/`0xFA`/`0xFB`/`0xFC`).
- **`TIM6` (`1 kHz` fixed tick, Priority 2)**: clocks `SPI1` (Mode 2) to refresh `7× 74HC595D` (`333 Hz`/digit 7-seg mux + `250 Hz` Amber LED alternation) and read `4× 74HC165D` (26 switches, `10 ms` debounce), polls the `PARAM` encoder quadrature pins, and reads DMA-fed `ADC` channels (`TEMPO`, `SWING`, `PROB`, `CV IN`) with EMA smoothing + deadband hysteresis.
- **Main loop**: `PARAM` menu state, LED framebuffer updates, pattern editing, and explicit Flash saves.

➡️ Yes — lock this bare-metal `TIM2` (`1 MHz`) + `TIM3` (`281.25 kHz` PWM) + `TIM6` (`1 kHz` `SPI1` scan) architecture.

---

❓ **Q3** - **Sequencer Data Model (Per-Step vs. Per-Voice vs. Per-Pattern)**: Should each pattern store:
- **Per-step (2 bytes/step = 128 B per 4×16 pattern)**: `flags` (`trig`, `accent`, `prob_en` so `PROB` can affect either all steps or flagged steps, and per-step `ratchet` `0–3` for `1×–4×` rolls) + `accent_level` (`uint8_t`, defaulting to `255` when accented / `0` when normal on the panel, while leaving the struct ready for velocity/ghost notes without a Flash schema break).
- **Per-voice**: polymetric `length` (`1–16`) and default `mute` state.
- **Per-pattern**: `bpm` (optional recall or global?), `swing`, `prob`, and a **16-slot Pattern Chain** stored alongside patterns.

➡️ Yes — **2 bytes/step** (`flags` + `uint8_t accent_level`) + per-voice polymetric length (`1–16`) + per-pattern settings and a **16-slot Pattern Chain**, with **global BPM** (not overwritten on pattern switch during a live set).

---

❓ **Q4** - **Pattern Capacity, Upper-Flash Layout, Save Guard, & Factory Reset**: `PY32F040` has **128 KB Flash** with **256-byte page erase/program** (`~4.5 ms` per page, which briefly stalls single-bank Flash execution). Should we:
- Reserve the lower **64 KB** (`0x0800 0000–0x0800 FFFF`) for firmware and upper **64 KB** (`0x0801 0000–0x0801 FFFF`, 256 pages) for non-volatile storage.
- Support **16 patterns (`P01–P16`)** in v1 (1:1 with the 16 step keys in `PERF` mode), using **A/B ping-pong 256-byte pages** per slot (plus dedicated A/B pages for Global Settings and Pattern Chain) with `magic + schema_version + seq_counter + CRC-32` for power-loss-safe writes and simple wear-leveling — leaving headroom to expand to 64 patterns later.
- Allow **Save anytime** via `PARAM` Save, with a **safe-erase guard** when playing: finish any active `5 ms` `TRIG` pulse and force `TRIG/ACC` LOW before executing the `~4.5 ms` page erase from RAM so no drum voice ever gets stuck HIGH.
- Trigger **Factory Reset** by holding `MUTE` + `ACC` on power-up with a 3-second countdown (`rS3 → rS2 → rS1`) on the 7-segment display.

➡️ Yes — 64 KB firmware / 64 KB storage, **16 patterns (`P01–P16`)** in A/B ping-pong 256-byte pages with `CRC-32`, RAM-resident Flash erase with active-trigger finish guard, and `MUTE + ACC` power-up countdown for Factory Reset.

---

❓ **Q5** - **`USART1` (USB-C) Runtime Role & Debug Output**: During normal operation (outside `puyaisp` ROM bootloader), should `USART1` (`CH340X`) remain **quiet by default** in release builds (using SWD + `probe-rs` RTT for non-intrusive real-time debugging), with a compile-time `DEBUG_UART` option for serial logging rather than adding a runtime USB-C CLI in v1?

➡️ Yes — keep `USART1` quiet by default in v1 release builds (SWD RTT for live debugging, optional `DEBUG_UART` build flag), reserving USB-C in v1 for `puyaisp` firmware updates and bench power.

## 3. User (ordinal 28 — 2026-12-14 07:52:23Z)

/rename-tab

## 4. Assistant (ordinal 39 — 2026-12-14 07:53:02Z)

Renamed this tab to **PY32F040 Firmware & Timing Architecture**.

Whenever you're ready, let me know your answers to Round 1 (**Q1–Q5**) above!

## 5. User (ordinal 40 — 2026-12-14 07:55:46Z)

yes

## 6. Assistant (ordinal 41 — 2026-12-14 07:55:46Z)

Great — Round 1 is locked. Here is **Round 2** (the remaining edge cases and handoff contracts):

---

❓ **Q6** - **External Clock `ACC` Pre-Settle & `CLK IN → 24 PPQN MIDI OUT` Interpolation**:
- **Reactive `ACC` pre-settle**: On Internal clock, `TIM2` knows step time `t` ahead of time and updates `ACC` PWM at `t − 500 µs` (zero latency). On external triggers (`CLK IN`, `MIDI IN` Clock, or direct `MIDI IN` Notes), should we latch `ACC` PWM immediately on the incoming edge (`t = 0`) and fire `TRIG` at **`t + 500 µs`** (`0.5 ms` fixed pipeline delay — imperceptible to human ears and guarantees Konstruct-8's `≥ 100 µs` setup + `< 150 µs` RC settling even on step 1 or sudden tempo jumps)?
- **Clock multiplication (`1/2/4 PPQN` → `24 PPQN` `MIDI OUT` + Swing/Ratchet)**: Should we track `CLK IN` period with a **4-pulse moving average** to schedule interpolated `24 PPQN` `MIDI OUT` ticks (strictly capped at `24 / PPQN_in − 1` sub-ticks per real input edge so clock stops never run away)?

➡️ Yes — `0.5 ms` reactive `ACC`-before-`TRIG` pipeline on external clocks/notes (zero-latency lookahead on Internal clock), plus bounded 4-pulse-averaged interpolation for `CLK IN → 24 PPQN MIDI OUT` and swing/ratchet.

---

❓ **Q7** - **`PARAM` Menu Tree, 3-Digit 7-Segment Codes, & Live Knob Behavior**:
- **Short-press `PARAM`** cycles live performance/edit items:
  1. **Home / BPM** (`134`, or `---` if externally clocked with no signal; encoder fine-tunes `±1 BPM` in `INT` mode)
  2. **Pattern** (`P01`–`P16`)
  3. **Voice Polymetric Length** (`L01`–`L16` for active voice)
  4. **Roll / Ratchet Division** (`r01`–`r04` → `1/16`, `1/32`, `1/48` triplet, `1/64`)
  5. **Pattern Chain** (`C01`–`C16` / `CoF` off; tap `1–16` to edit chain sequence)
  6. **Storage Actions** (`SAV` hold `1 s` to save, turn for `CPY` copy / `CLr` clear)
- **Long-press `PARAM` (`≥ 0.8 s`)** enters **System Config** (saved in Global Settings; long-press or `5 s` idle exits):
  - `cLk` (`AUt`/`Int`/`AnA`/`MId`), `cIn` (`01`/`02`/`04`/`24` PPQN), `cOt` (`01`/`02`/`04`/`24` PPQN), `rSt` (`rSt`/`rUn`), `cV ` (`Prb`/`Swg`/`roL`/`PAt`), `MIn` (`01`–`16`/`oFF` MIDI IN note ch), `MoU` (`01`–`16` MIDI OUT ch).
- **Physical knob takeover**: Should `TEMPO`, `SWING`, and `PROB` always read **live-panel (WYSIWYG)** (+ `CV IN` offset, with `±2` LSB deadband) rather than soft-takeover pickup, so physical knob positions always match what you hear during a live set?

➡️ Yes — lock this 2-tier `PARAM` menu, 3-character display codes, and **WYSIWYG live-panel** knob reading.

---

❓ **Q8** - **`PY32F040C1BT6` Peripheral Allocation Contract (Schematic Handoff)**: Should we lock this conflict-free peripheral-to-signal mapping for schematic capture (exact LQFP-48 pin numbers verified against the `PY32F040` datasheet during schematic capture)?
- `PF0`/`PF1`: `8 MHz` HSE crystal; `PF2`: `NRST`; `PF8`: `BOOT0`; `PA13`/`PA14`: SWD
- `USART1` (`PA9`/`PA10`): `CH340X` USB-C ISP / optional debug
- `USART2` (`PA2`/`PA3`): TRS Type A `MIDI OUT` TX / `MIDI IN` RX (`31,250 baud`)
- `SPI1` (`SCK`/`MISO`/`MOSI` + `LED_LATCH`, `BTN_LOAD`): `7× 74HC595D` + `4× 74HC165D` (Mode 2)
- `TIM3` CH1–CH4: `4×` `281.25 kHz` 8-bit PWM (`BD/SD/FM/HH ACC`)
- `ADC1` (DMA circular scan): `TEMPO`, `SWING`, `PROB`, `CV IN`
- GPIOs: `5×` push-pull outputs (`BD/SD/FM/HH TRIG`, `CLK OUT`), `3×` 7-seg digit NPN drivers (`DIG1–DIG3`), `2×` EXTI inputs (`CLK IN`, `RST/RUN IN`), `2×` encoder quadrature inputs (`ENC_A`, `ENC_B`) — **~8–9 spare GPIOs** remaining.

➡️ Yes — lock this peripheral allocation contract for schematic capture.

---

❓ **Q9** - **Domain Glossary (`GLOSSARY.md`)**: Now that all sequencer UX, I/O, and firmware concepts are locked, should we create a concise [`GLOSSARY.md`](file:…SARY.md) at the repo root capturing the canonical domain vocabulary (`Voice`, `Pattern`, `Step`, `Trigger`, `Accent`, `Roll / Ratchet`, `Polymetric Length`, `Pattern Chain`, `EDIT / PERF Mode`, `Clock Priority`, etc.) so schematic, PCB, and firmware sessions stay aligned — while skipping ADRs since the wayfinder map already captures all trade-offs?

➡️ Yes — create a concise `GLOSSARY.md` at the repo root and skip ADRs.

## 7. User (ordinal 42 — 2026-12-14 08:01:45Z)

yes

## 8. Assistant (ordinal 61 — 2026-12-14 08:03:47Z)

Resolved and closed [Specify PY32F040 firmware architecture, timing engine, and Flash persistence](https://github.com/domesticmouse/py32-drum-sequencer/issues/13), updated [34 HP Eurorack Techno Drum Sequencer — Hardware & Firmware Design Spec](https://github.com/domesticmouse/py32-drum-sequencer/issues/1) under **Decisions so far**, and committed [GLOSSARY.md](file:…SARY.md) locally on `main` (`50e2714`).

### Summary of Locked Decisions
- **Toolchain & Debug**: C11 on `IOsetting/py32f0-template` (LL + minimal HAL, `arm-none-eabi-gcc`, host-testable sequencer engine), `probe-rs` over horizontal SWD (flashing + RTT), `puyaisp` over USB-C (`CH340X`), and `USART1` quiet in release builds.
- **Timing & Peripherals**: Bare-metal `TIM2` (`1 MHz` µs scheduler, zero-latency lookahead on internal clock, `0.5 ms` reactive `ACC`-before-`TRIG` pipeline on external clocks/notes, bounded 4-pulse-averaged `CLK IN → 24 PPQN MIDI OUT` PLL), `TIM3` (`281.25 kHz` 8-bit `ACC` PWM), `TIM6` (`1 kHz` `SPI1` Mode 2 LED/7-seg/switch scan + DMA `ADC1`), and locked `PY32F040C1BT6` peripheral allocation contract (~8–9 spare GPIOs).
- **Data Model, UX, & Flash**: `2 B/step` (`flags` + `uint8_t accent_level`), `P01–P16` in `64 KB` upper Flash using A/B ping-pong `256 B` pages with `CRC-32`, RAM-resident safe-erase guard, `MUTE + ACC` 3-second power-up factory reset, 2-tier `PARAM` menu, and WYSIWYG live-panel knob reads.

### Remaining Frontier
Only one ticket remains open on the map:
- [Verify and lock complete JLCPCB PCBA + Tayda THT BOM, footprints, and panel drills](https://github.com/domesticmouse/py32-drum-sequencer/issues/14) (`wayfinder:research`)

Invoke `/wayfinder https://github.com/domesticmouse/py32-drum-sequencer/issues/1` in a fresh session to run that final research ticket and complete the design spec map.
