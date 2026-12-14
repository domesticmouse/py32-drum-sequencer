# Konstruct-8 Drum Voice Trigger, Accent & Eurorack Interface Specs

> **Primary Source**: [`domesticmouse/konstruct-8-modules`](https://github.com/domesticmouse/konstruct-8-modules/tree/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7) @ commit `9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7` (SKiDL circuit sources in `shared/circuits/`, `modules/*/circuit.py`, `modules/*/placement.json`, `docs/standards/shared-module-standards.md`, `docs/research/cross-voice-schematic-audit.md`, `docs/research/standalone-modules-vs-reference-schematics.md`, and `docs/research/combined-unit-vs-reference-schematics.md`).  
> **Resolves**: [Issue #2 — Research Konstruct-8 drum voice trigger and accent input specs](https://github.com/domesticmouse/py32-drum-sequencer/issues/2)  
> **Feeds**: [Issue #7 — Specify Trigger, Accent, and MIDI electrical interfaces](https://github.com/domesticmouse/py32-drum-sequencer/issues/7)

---

## Executive Summary for Sequencer Design

1. **Trigger Inputs (Identical Across All 4 Voices)**: Rising-edge AC-coupled differentiator (`10 nF` / `39 kΩ`, $\tau = 390\text{ }\mu\text{s}$) into a `TL074H` comparator with threshold **$V_{\text{th}} \approx 2.84\text{ V}$** (at realistic $+11.45\text{ V}$ internal post-Schottky rail; $2.98\text{ V}$ at nominal $+12.0\text{ V}$). Because input amplitude directly governs the internal comparator pulse width $t_{\text{pw}} = \tau \ln(V_{\text{in}} / V_{\text{th}})$, **raw `3.3 V` MCU outputs are unusable** ($40\text{–}58\text{ }\mu\text{s}$, starving envelope caps and leaving zero noise margin). **`+8 V` to `+10 V` (min `+5 V`)** with **`≥ 1 ms` pulse width** (e.g., `2–10 ms`) is required for full envelope charge.
2. **Accent Inputs (Continuous Analog CV, NOT Binary — Two Different Saturation Voltages!)**: All four voices use an active-low **PNP emitter-follower shunt** (`BC858B`) that clamps `TRIG_LEVEL` when `ACC` is LOW (`0 V` = soft/unaccented) and cuts off when `ACC` is HIGH (unpatched = full accent via `100 kΩ` pull-up to `+12 V` on `TN`).
   - **Kick, Snare, Hi-Hat**: Variable linear accent from `0 V` to **`~5.6 V`** (`~5.0 V` on Standalone Kick with `VD14` `V_EBO` diode; `~5.9 V` at nominal `+12 V`). **`+5 V` achieves ~92% accent; `≥ +6 V` achieves 100% full accent.**
   - **FM Drum (Critical Surprise)**: Uses `R20 = 10 kΩ` / `R22 = 3.3 kΩ` with **no pull-down resistor to `GND`**, so `TRIG_LEVEL` swings to `+11.35 V` open-circuit. Variable accent spans `0 V` to **`~10.7 V`**! A `+5 V` Accent output only reaches **~60% accent** on FM Drum; **`+10 V` (`~95%`) to `+11 V` (`100%`)** is required for full FM Drum accent.
3. **Active Push-Pull `0 V` LOW & Timing**: Because `ACC` has **no pull-down to `GND`** when a cable is plugged in, the sequencer's `ACC` outputs **must actively sink to `0 V`** (push-pull / active pull-down, never open-drain floating). `ACC` is sampled combinatorially during the entire internal trigger pulse (`t_pw ≈ 200–560 µs`), so `ACC` **must be valid before or at `TRIG` rising edge** (recommended setup `≥ 100 µs`) and **held for `≥ 1 ms`** (or matched to the trigger pulse width, returning to `0 V` at idle).
4. **Shared Eurorack Mechanical & Aesthetic Conventions**: `128.50 mm` (3U) `1.6 mm` **Matte Black FR4 + ENIG Gold + White Silkscreen** panel; `108.00 mm` centered PCB (`10.5 mm` standoff); **QingPu `WQP-PJ398SM`** (`WQP-WQP518MA`, Tayda `A-7896`) jacks at `≥ 12.7 mm` pitch (bottom row `Y = 92.52–92.77 mm` on PCB); shrouded keyed `2×5` `J_PWR` header on `B.Cu` with `B.SilkS` `-12V / RED STRIPE` callout; `10 Ω` + `B5819W`/`SS34` Schottky + `47 µF/35 V` THT bulk caps; `F.SilkS` mainboard / `B.SilkS` panel metadata (`Module Name v1.0`, `5×5 mm` white JLCPCB QR square, GitHub URL).

---

## 1. Trigger Input Specifications (All 4 Voices)

All four drum voices share the **exact same Trigger input topology**—Kick, Snare, and Hi-Hat instantiate `trigger_accent()` in [`shared/circuits/blocks.py#L131-L203`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/shared/circuits/blocks.py#L131-L203), and FM Drum implements the identical front-end in [`shared/circuits/fm_drum.py#L42-L111`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/shared/circuits/fm_drum.py#L42-L111).

### 1.1 Circuit Topology & Per-Voice Reference Designators

```text
XS* (TRIG, TN=GND) ──┬── R_pd (100k) ── GND
                     └── C_diff (10nF C0G) ──┬── R_diff (39k) ── GND
                                             ├── VD_clamp (1N4148WS, A=GND, K=TRIG_DIFF)
                                             └── U* (+) [TL074H comparator]
                                                 U* (-) ← +12V ── 100k ──┬── 33k ── GND
                                                                         └── TRIG_THRESH
```

*(Each voice also diode-ORs a manual `TRIG` pushbutton via `1N4148WS` into `TRIG_DIFF`; the diode blocks any loading of external `TRIG` inputs.)*

| Parameter | Kick Drum | Snare Drum | Hi-Hat | FM Drum | Source |
| --- | --- | --- | --- | --- | --- |
| **Jack (`WQP-PJ398SM`, `TN=GND`)** | `XS1` (`TRIG`) | `XS4` (`TRIG`) | `XS4` (`TRIG`) | `XS1` (`TRIG`) | [`blocks.py#L160-L163`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/shared/circuits/blocks.py#L160-L163), [`snare_drum.py#L39`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/shared/circuits/snare_drum.py#L39), [`hi_hat.py#L38`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/shared/circuits/hi_hat.py#L38), [`fm_drum.py#L70-L73`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/shared/circuits/fm_drum.py#L70-L73) |
| **Pull-down Resistor (`100 kΩ`)** | `R8` | `R6` | `R25` | `R7` | Same |
| **Differentiator Cap (`10 nF` C0G)** | `C5` | `C1` | `C10` | `C1` | Same |
| **Differentiator Resistor (`39 kΩ`)** | `R10` | `R7` | `R30` | `R10` | Same |
| **Negative Clamp (`1N4148WS`)** | `VD9` | `VD3` | `VD4` | `VD1` | Same |
| **Threshold Divider (`100k`/`33k`)** | `R11` / `R9` | `R11` / `R8` | `R32` / `R31` | `R8` / `R9` | [`blocks.py#L199-L202`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/shared/circuits/blocks.py#L199-L202), [`fm_drum.py#L107-L110`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/shared/circuits/fm_drum.py#L107-L110) |
| **Comparator (`TL074H`)** | `U1D` (`12+,13-,14`) | `U2A` (`3+,2-,1`) | `U1D` (`12+,13-,14`) | `U2A` (`3+,2-,1`) | [`kick_drum.py#L308-L310`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/shared/circuits/kick_drum.py#L308-L310), [`snare_drum.py#L497-L499`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/shared/circuits/snare_drum.py#L497-L499), [`hi_hat.py#L439-L441`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/shared/circuits/hi_hat.py#L439-L441), [`fm_drum.py#L795-L797`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/shared/circuits/fm_drum.py#L795-L797) |

### 1.2 Electrical Characteristics & Pulse-Width Sensitivity

- **Polarity**: **Positive-going rising edge only** (`TRIG_DIFF` is clamped at $\approx -0.65\text{ V}$ on falling edges by `1N4148WS`).
- **Threshold Voltage ($V_{\text{th}}$)**:
  - At realistic internal rail ($V_+ \approx +11.45\text{ V}$ after series `B5819W`/`SS34` Schottky + `10 Ω` rail resistor): **$V_{\text{th}} = 11.45 \times \frac{33}{133} = 2.84\text{ V}$** ([`standalone-modules-vs-reference-schematics.md#L94`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/docs/research/standalone-modules-vs-reference-schematics.md#L94)).
  - At nominal $+12.0\text{ V}$ rail: **$V_{\text{th}} = 12.0 \times \frac{33}{133} = 2.98\text{ V}$** ([`shared-module-standards.md#L121`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/docs/standards/shared-module-standards.md#L121)).
- **Input Impedance**:
  - **DC / steady-state**: **`100 kΩ`** (`R_pd`, since `10 nF` `C_diff` blocks DC).
  - **Rising-edge instantaneous**: **`28.1 kΩ`** (`100 kΩ || 39 kΩ`). A `1 kΩ` sequencer output protection resistor attenuates the edge by only `2.5%` ($39 / 40$).
- **Input Protection**: AC-coupled (`10 nF` `50 V` C0G) + `1N4148WS` negative clamp to `GND` on `TRIG_DIFF`. No dedicated positive clamp diode on `TRIG_DIFF` (relies on `C_diff` AC coupling and `TL074H` input protection; keep external trigger swings $\le +12\text{ V}$).
- **Internal Comparator Pulse Width vs. Input Voltage**:
  Because `C_diff` (`10 nF`) and `R_diff` (`39 kΩ`) have $\tau = 390\text{ }\mu\text{s}$, the comparator output stays HIGH for $t_{\text{pw}} = \tau \ln(V_{\text{in}} / V_{\text{th}})$ (assuming input pulse width $T_{\text{in}} \ge t_{\text{pw}}$):

| Input Step $V_{\text{in}}$ | Internal $t_{\text{pw}}$ ($V_{\text{th}} = 2.84\text{ V}$) | Internal $t_{\text{pw}}$ ($V_{\text{th}} = 2.98\text{ V}$) | Behavior on Konstruct-8 Voices |
| :---: | :---: | :---: | --- |
| **`+3.3 V`** | `58 µs` | `40 µs` | **UNUSABLE / MARGINAL**: Fails noise margin if $R_{\text{out}} = 1\text{ k}\Omega$ or rail is $+12.3\text{ V}$; starves envelope caps (`-43%..-55%` on Kick, `~0.75 V` peak on Snare) and leaves `D_TRIG` LEDs completely dark ([`standalone-modules-vs-reference-schematics.md#L98,L155,L238`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/docs/research/standalone-modules-vs-reference-schematics.md#L98)). |
| **`+5.0 V`** | `220 µs` | `202 µs` | **Minimum viable**: Reliable triggering, but `1 µF` caps (`FM C19`) and currently unbuffered `C_LED` stretchers still see partial droop (`-10%` to `-51%` before `C_LED` audit fix). |
| **`+8.0 V`** | `404 µs` | `386 µs` | **Good**: Strong envelope charge across all 4 voices. |
| **`+10.0 V`** | `491 µs` | `473 µs` | **Ideal Eurorack standard**: Authoritative full envelope charge across all 4 voices. |
| **`+12.0 V`** | `562 µs` | `544 µs` | Matches original Erica Synths EDU DIY Drum Sequencer (`EDUDRSQ3.sch` outputs `0 V / +12 V` via `470 Ω`, [`schematics/drum-sequencer.md#L142`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/schematics/drum-sequencer.md#L142)). |

- **Input Pulse Width Sensitivity**:
  - **Minimum width**: Must exceed $t_{\text{pw}}$ (**`≥ 0.6 ms`**, recommended **`2–10 ms`**). Any input pulse shorter than $t_{\text{pw}}$ is prematurely terminated on its falling edge.
  - **Maximum width**: **Insensitive** (accepts both short triggers and long 50% duty-cycle gates). Allow `≥ 2 ms` low time between consecutive retriggers for `C_diff` recovery.

---

## 2. Accent Input Specifications (All 4 Voices)

**Key Finding**: Accent is **NOT a binary logic gate** — it is a **continuous unipolar analog CV** that linearly scales `TRIG_PULSE` amplitude between a soft floor (`0 V` patched) and a hard full-accent ceiling (where the PNP shunt transistor cuts off completely).

### 2.1 Circuit Topology (Two Variants: Kick/Snare/Hi-Hat vs. FM Drum)

```text
Variant A — Kick / Snare / Hi-Hat (blocks.py):
  XS_ACC (TN = +12V via 100k, or upstream ACC_T in Combined Unit)
     └── R_ser (1k) ──┬── BAT54S (A=GND, K=+12V)
                      └── VT_pnp.B (BC858B, C=GND)
                             VT_pnp.E ── [opt VD14] ── R_shunt (22k) ──┐
  TRIG_COMP_OUT ── R_top (100k) ───────────────────────────────────────┼── TRIG_LEVEL ── VT_npn.B (BC848B) ──► TRIG_PULSE
                                                        R_bot (120k) ──┴── GND

Variant B — FM Drum (fm_drum.py):
  XS2 (TN = +12V via 100k, or HHAT_ACC_T in Combined Unit)
     └── R15 (1k) ────┬── VD_ACC (BAT54S, A=GND, K=+12V)
                      └── VT4.B (BC858B, C=GND)
                             VT4.E ──────────────────── R22 (3.3k) ────┐
  TRIG_RAW ─────── R20 (10k) ──────────────────────────────────────────┴── TRIG_LEVEL ── VT6.B (BC848B) ──► TRIG_ACC_PULSE
                                                     (NO R_bot to GND!)                  (R27=100k on VT6.E)
```

| Parameter | Kick / Snare / Hi-Hat (`blocks.py`) | FM Drum (`fm_drum.py`) | Source |
| --- | --- | --- | --- |
| **Jack (`WQP-PJ398SM`)** | `XS2` (Kick), `XS1` (Snare, Hi-Hat) | `XS2` (`ACC`) | [`blocks.py#L209-L224`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/shared/circuits/blocks.py#L209-L224), [`fm_drum.py#L119-L133`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/shared/circuits/fm_drum.py#L119-L133) |
| **Normalling (`TN`)** | Standalone: `+12 V` via `100 kΩ` (`R34`/`R45`/`R50`). Combined: passive cascade `Kick → Snare → Hi-Hat → FM`. | Standalone: `+12 V` via `100 kΩ` (`R64`). Combined: `HHAT_ACC_T`. | [`shared-module-standards.md#L122`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/docs/standards/shared-module-standards.md#L122), [`combined-unit/circuit.py#L166-L246`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/modules/combined-unit/circuit.py#L166-L246) |
| **Input Protection** | `1 kΩ` series (`R12`/`R34`) + `BAT54S` dual-rail clamp (`GND` / `+12 V`) | `1 kΩ` series (`R15`) + `BAT54S` dual-rail clamp (`GND` / `+12 V`) | [`blocks.py#L210-L228`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/shared/circuits/blocks.py#L210-L228), [`fm_drum.py#L120-L138`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/shared/circuits/fm_drum.py#L120-L138) |
| **Shunt Divider** | `100 kΩ` (`R_top`), `120 kΩ` (`R_bot`), `22 kΩ` (`R_shunt`) + `BC858B` | `10 kΩ` (`R20`), **no `R_bot`**, `3.3 kΩ` (`R22`) + `BC858B` | [`blocks.py#L212-L246`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/shared/circuits/blocks.py#L212-L246), [`fm_drum.py#L122-L152`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/shared/circuits/fm_drum.py#L122-L152) |
| **Unaccented (`0 V` ACC)** | `TRIG_PULSE ≈ 1.61 V` (`~29%`; `~1.85 V` on Standalone Kick w/ `VD14`) | `TRIG_ACC_PULSE ≈ 2.65 V` (`~25%`) | Calculated at $V_{\text{comp}} = 11.45 / 11.35\text{ V}$; cf. [`cross-voice-schematic-audit.md#L46,L50`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/docs/research/cross-voice-schematic-audit.md#L46) |
| **Full-Accent Cutoff Voltage** | **`≥ +5.6 V`** (`≥ +5.0 V` Standalone Kick w/ `VD14`; `+5.9 V` @ `12.0 V` rail) | **`≥ +10.7 V`** (`+11.35 V` open-circuit `TRIG_LEVEL` minus $V_{EB} \approx 0.65\text{ V}$) | Same |
| **Effect of `+5.0 V` Accent** | `TRIG_PULSE ≈ 5.17 V` (**`92.4%`** of full accent; `100%` on Standalone Kick) | `TRIG_ACC_PULSE ≈ 6.41 V` (**only `59.9%`** of full accent!) | Calculated from [`fm_drum.py#L122-L152`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/shared/circuits/fm_drum.py#L122-L152) |
| **Effect of `+10.0 V` Accent** | `TRIG_PULSE ≈ 5.60 V` (**`100%`** full accent) | `TRIG_ACC_PULSE ≈ 10.17 V` (**`95.1%`** of full accent) | Same |
| **Active Input Impedance** | **`~15.4 MΩ`** ($I_E \le 73\text{ }\mu\text{A}$, $I_B \le 0.37\text{ }\mu\text{A}$ at $h_{FE} \ge 200$) | **`~2.67 MΩ`** ($I_E \le 805\text{ }\mu\text{A}$, $I_B \le 4.0\text{ }\mu\text{A}$ at $h_{FE} \ge 200$) | Same; see also [`combined-unit.md#L78`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/docs/specs/combined-unit.md#L78) (`< 6 µA` combined) |
| **Idle / High-ACC Impedance** | **`> 10 MΩ`** (PNP cut off, assuming `V_EBO` protection applied) | **`> 10 MΩ`** (PNP cut off, assuming `V_EBO` protection applied) | Note open `V_EBO` audit issue below |
| **What Accent Modulates** | **Kick**: Resonator excitation + pitch-sweep depth.<br>**Snare**: Body excitation + Snappy noise VCA + Attack pitch env (`VD8` taps `TRIG_PULSE`).<br>**Hi-Hat**: Decay envelope peak → VCA amplitude. | **FM Drum**: Main Decay VCA (`C19`) + Timbre burst (`C17`). **Invariant to Accent**: VCO1/VCO2 hard-sync (`VT3`/`VT8`), Pitch Env (`C3`), and Sine Click (`VD16`) tap raw `TRIG_RAW` (`U2A.1`). | [`cross-voice-schematic-audit.md#L51`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/docs/research/cross-voice-schematic-audit.md#L51), [`fm_drum.py#L299,L383,L436,L503`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/shared/circuits/fm_drum.py#L299) |

### 2.2 Accent Transfer Curve Summary ($V_{\text{rail}} = +11.45\text{ V}$)

| $V_{\text{ACC}}$ | Kick / Snare / Hi-Hat `TRIG_PULSE` (% Full) | FM Drum `TRIG_ACC_PULSE` (% Full) |
| :---: | :---: | :---: |
| **`0.0 V`** | `1.61 V` (`28.7%` — unaccented) | `2.65 V` (`24.8%` — unaccented) |
| **`2.0 V`** | `3.03 V` (`54.2%`) | `4.16 V` (`38.9%`) |
| **`3.3 V`** | `3.96 V` (`70.8%`) | `5.14 V` (`48.0%`) |
| **`5.0 V`** | `5.17 V` (`92.4%`) | `6.41 V` (`59.9%`) |
| **`5.6 V`** | **`5.60 V` (`100.0%` — saturated)** | `6.86 V` (`64.1%`) |
| **`8.0 V`** | `5.60 V` (`100.0%`) | `8.67 V` (`81.0%`) |
| **`10.0 V`** | `5.60 V` (`100.0%`) | **`10.17 V` (`95.1%`)** |
| **`≥ 10.7 V`** | `5.60 V` (`100.0%`) | **`10.70 V` (`100.0%` — saturated)** |

### 2.3 Required Timing Relative to Trigger & Open Hardware Errata

- **Combinatorial Sampling**: `ACC` is not edge-latched; it dynamically sets `TRIG_LEVEL` throughout the comparator's HIGH window $t_{\text{pw}}$ (`200–560 µs` starting immediately on `TRIG` rising edge).
- **Setup Time ($t_{\text{su}}$)**: `ACC` **must settle to its target voltage before or simultaneously with `TRIG` rising edge** (recommended **`t_su ≥ 100 µs`**, e.g. assert `ACC` `100–500 µs` before `TRIG`). If `ACC` rises late, the voice's envelope capacitor initially charges at the unaccented level or misses the peak.
- **Hold Time ($t_{\text{hold}}$)**: `ACC` **must remain held for at least `t_pw` (`≥ 0.6 ms`; recommended `≥ 1–2 ms` or matching the full `2–10 ms` trigger pulse)**.
- **Active Pull-Down Required**: Because `XS_ACC.TN` disconnects the internal `100 kΩ` pull-up on plug insertion and there is **no pull-down resistor on `ACC_IN`**, the sequencer's `ACC` driver **must actively drive `0 V` LOW** (push-pull or active pull-down, never open-drain floating).
- **Important Interaction with Open `konstruct-8-modules` Audit Findings**:
  - As of commit `9f6e4c22`, only Standalone Kick passes `protect_bjt_vebo=True` ([`modules/kick-drum/circuit.py#L33`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/modules/kick-drum/circuit.py#L33)); Snare, Hi-Hat, FM Drum, and Combined Unit have an open P0 issue for missing `V_EBO` protection diodes ([`standalone-modules-vs-reference-schematics.md#L43-L48`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/docs/research/standalone-modules-vs-reference-schematics.md#L43-L48), [`combined-unit-vs-reference-schematics.md#L44`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/docs/research/combined-unit-vs-reference-schematics.md#L44)).
  - Specifically, on an unfixed Snare Drum, holding `+10 V` to `+12 V` **DC** at idle on `ACC` causes `VT1` reverse-avalanche to pull `TRIG_LEVEL` positive (`+0.74..+1.81 V`), turning `VT3` ON continuously at idle ([`standalone-modules-vs-reference-schematics.md#L151`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/docs/research/standalone-modules-vs-reference-schematics.md#L151)).
  - **Design Recommendation**: Even after `konstruct-8-modules` fixes `V_EBO`, **pulsing `ACC` high only during accented hits** (e.g., rising `100–500 µs` before `TRIG`, holding for `2–10 ms`, and returning to `0 V` at idle) is clean, works identically on both fixed and unfixed boards, and drives the Combined Unit's passive `ACC` cascade cleanly.

---

## 3. Shared Eurorack Conventions in `konstruct-8-modules`

From [`docs/standards/shared-module-standards.md`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/docs/standards/shared-module-standards.md) and `modules/*/placement.json`:

| Convention | Standard Value / Part | Source |
| --- | --- | --- |
| **Front Panel Height & Mounting** | **`128.50 mm`** (3U Eurorack), Doepfer A-100 width, `5.50 × 3.20 mm` NPTH oval M3 slots at `Y = 3.00 mm` and `Y = 125.50 mm`. | [`shared-module-standards.md#L143`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/docs/standards/shared-module-standards.md#L143) |
| **Panel Material & Aesthetic** | **`1.6 mm` Matte Black FR4**, **White Silkscreen** (`F.SilkS`), **ENIG Gold** exposed copper accents (`F.Mask`, `≥ 0.60 mm` edge pullback, `≥ 0.20 mm` silk clearance), grounded `F.Cu`/`B.Cu` `GND` shield planes with tented front & exposed `B.Mask` annular grounding rings. | [`shared-module-standards.md#L228-L232`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/docs/standards/shared-module-standards.md#L228-L232) |
| **Main PCB Geometry** | Centered **`108.00 mm`** height (`10.25 mm` top/bottom rail clearance), **`10.5 mm`** board-to-panel standoff (`F.Cu` panel hardware, `B.Cu` single-sided JLCPCB SMD PCBA). | [`shared-module-standards.md#L144`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/docs/standards/shared-module-standards.md#L144) |
| **3.5 mm Mono Jacks** | **QingPu `WQP-WQP518MA` (`WQP-PJ398SM`)**, Tayda `A-7896` (+ nut `A-7899` hex / `A-7900` knurled). Footprint: `Connector_Audio:Jack_3.5mm_QingPu_WQP-PJ398SM_Vertical_CircularHoles`. Bushing offset `(0.00, +6.48 mm)` from Pad `S`; `6.2 mm` PTH GND drill; `9.5 mm` keepout OD. | [`shared-module-standards.md#L157,L166`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/docs/standards/shared-module-standards.md#L157) |
| **Jack Spacing & Bottom Band** | Bottom-band jack grouping, **`≥ 12.7 mm`** horizontal pitch (`12.7 mm` on Kick 10 HP, `15.0 mm` on FM 16 HP, `14.5–15.5 mm` on Combined 54 HP; bottom row PCB `Y = 92.52–92.77 mm` → bushing at panel `Y ≈ 109.25–109.50 mm`). | [`shared-module-standards.md#L145`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/docs/standards/shared-module-standards.md#L145), `modules/*/placement.json` |
| **Power Header & Rail Entry** | Shrouded, keyed **`2×5` (`2.54 mm`) IDC box header** (`J_PWR`, Tayda `A-2939` / LCSC `C53207560`) on `B.Cu`: pins `1–2 = -12V`, `3–8 = GND`, `9–10 = +12V`. Series Schottky (`B5819W` / `SS34`) + `10 Ω` `1206` + `47 µF / 35 V` THT radial electrolytics (`Tayda A-6764`) + `100 nF` `0603` X7R. | [`shared-module-standards.md#L101-L111`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/docs/standards/shared-module-standards.md#L101-L111) |
| **Mandatory Silkscreen Markings** | • **`B.SilkS` at `J_PWR`**: Prominent `0.8 mm` `-12V` bar + **`-12V / RED STRIPE`** callout.<br>• **Mainboard `F.SilkS` & Panel `B.SilkS`** (never on panel front): Module name + revision, **`5.0 × 5.0 mm` solid white JLCPCB QR square**, and GitHub repo URL.<br>• **Panel `F.SilkS`**: Standardized I/O labels `TRIG`, `ACC`, `OUT` (not `TRIGG`). | [`shared-module-standards.md#L105,L121-L124,L212-L233`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/docs/standards/shared-module-standards.md#L212-L233) |
| **Panel LEDs & Test Points** | Direct PCB-mounted `3 mm` THT diffused LEDs (`3.2 mm` NPTH hole, no bezel, restrained by rear flange). Optional DNP `B.Cu` `RH-5001` (`C5199801`) test-point loops on power rails and key signals. | [`shared-module-standards.md#L135,L182-L191`](https://github.com/domesticmouse/konstruct-8-modules/blob/9f6e4c22de79ced1afc4b6580cef4ad2de0f73d7/docs/standards/shared-module-standards.md#L135) |

---

## 4. Recommended Sequencer Output Targets (Input to Issue #7)

To drive all four Konstruct-8 voices (both Standalone and 54 HP Combined Unit) with full dynamic range and zero margin issues:

- **Trigger Outputs (`TRIG 1–4`)**: **`0 V` / `+8 V` to `+10 V`** (push-pull or active pull-down, `1 kΩ` or `470 Ω` series output protection), **`2–10 ms` pulse width** (e.g., `5 ms`). Avoid raw `3.3 V` MCU outputs.
- **Accent Outputs (`ACC 1–4` or global `ACC`)**: **`0 V` / `+10 V` to `+11 V`** (or `+10 V` nominal — hits `100%` on Kick/Snare/Hi-Hat and `95%` on FM Drum; `+11 V` hits `100%` on all four!). Must actively drive `0 V` LOW when unaccented, assert **`≥ 100 µs` before `TRIG` rising edge**, and hold **`≥ 1 ms`** (or match `TRIG` pulse width and return to `0 V` at idle).
- **Optional Future/Analog Bonus**: Because all four `ACC` inputs are continuous analog CV (`0–5.6 V` on Kick/Snare/Hi-Hat, `0–10.7 V` on FM Drum), a `0–10 V` DAC/PWM-filtered output would even support multi-level velocity/ghost notes, while a simple level-shifted `0 V / +10 V` binary output provides crisp unaccented vs. full-accent punch.
