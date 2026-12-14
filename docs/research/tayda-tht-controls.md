# Tayda Electronics THT Controls, LEDs, and Jacks for 34 HP Eurorack

**Issue**: [domesticmouse/py32-drum-sequencer#4](https://github.com/domesticmouse/py32-drum-sequencer/issues/4)
**Target form factor**: 3U × 34 HP Eurorack panel (`172.72 mm × 128.5 mm`, 1.6 mm FR4 or 2.0 mm aluminum panel)
**Design goal**: Identify stocked Tayda Electronics through-hole (THT) controls, jacks, switches, and LEDs with verified SKUs, mechanical footprints, PCB-to-panel heights, and panel drill requirements so the control PCB can use a consistent mechanical stack-up.

---

## Executive Summary & PCB-to-Panel Datum Alignment

A single-board front-panel control PCB (or the top board of a sandwich stack) works cleanly when every panel-mounted component shares the **10.0 mm PCB-to-panel-underside datum** established by QingPu vertical 3.5 mm jacks and Taiwan Alpha 9 mm vertical potentiometers:

| Component Category | Recommended Tayda SKU(s) | MPN / Manufacturer | PCB-to-Panel Datum | Panel Drill / Cutout | Single-PCB Alignment Notes |
| --- | --- | --- | --- | --- | --- |
| **Mono 3.5 mm Jack (TS)** | `A-7896` (+ nut `A-7899` or `A-7900`) | `WQP518MA` (QingPu) | **10.0 mm** | Ø 6.0–6.2 mm | Reference datum; anti-rotation square base; nuts sold separately |
| **Stereo 3.5 mm Jack (TRS MIDI)** | `A-7897` (+ nut `A-7899` or `A-7900`) | `WQP419GR` / `PJ366ST` (QingPu) | **10.0 mm** | Ø 6.0–6.2 mm | Identical 10.0 mm datum to `A-7896`; 10 mm body width (vs. 9 mm mono); nuts sold separately |
| **9 mm Vertical Potentiometer** | `A-5589` (Alpha) / `A-8962` (Tayda) | `RD901F-40-15F-B10K` (Alpha) | **10.0 mm** | Ø 7.2 mm (M7 × 0.75) | Matches 10.0 mm jack datum directly; 6 mm D-shaft (15 mm length) |
| **11 mm Rotary Encoder w/ Switch** | `A-6331` (w/ SW) / `A-6328` (no SW) | `RE111F-41B3-15F-20P` (Alpha) | **6.5 mm** (body) + 7.0 mm bushing | Ø 7.2 mm (M7 × 0.75) | **3.5 mm shorter than 10.0 mm datum** — requires standoff/leg-lift or panel-jig soldering (see §2) |
| **Sub-Mini Toggle Switch (SPDT)** | `A-6087` (ON-ON) / `A-5290` (ON-OFF-ON) | `2MS1T1B1M2QES` / `2MS3T1B1M2QES` (Dailywell) | **8.64 mm** (body) + 5.59 mm bushing | Ø 5.2 mm (10-48 thread) | Fits 10.0 mm datum via backing nut (~1.36 mm take-up); avoid taller 1M mini toggles (~12.7 mm body) |
| **6×6 mm Tall Tactile Switch** | `A-5156` (13 mm) or `A-5146` (9.5 mm) + cap `A-7596`/`A-7600` | `TC-A109-X-A00` (Wealth Metal) | **13.0 mm** (bare) or capped stack | Ø 4.0 mm (bare) / Ø 7.8–8.0 mm (cap) | Protrudes 1.4 mm past 1.6 mm panel at 10.0 mm datum (`A-5156`); **no illuminated tact switches at Tayda** |
| **3 mm Bi-Color / Standard LEDs** | `A-1076` (3 mm R/G bi-color) | `3ARG4HWC` (Kento) | **Flexible** (long THT leads) | Ø 3.2 mm | Solder using panel as alignment jig so lens sits flush/1 mm proud |
| **5 mm Bi-Color / RGB LEDs** | `A-1050` (R/G), `A-1103` (RGB CC), `A-1094` (RGB CA) | `5ARG4HWC` (Kento) | **Flexible** (optional `A-5691` spacer) | Ø 5.2 mm (bare) or bezel drill | Optional holder/bezel (`A-7893` clip, `A-8170` bezel) |

---

## 1. Tactile & Performance Step Buttons

### Key Finding: No Illuminated or Mechanical Keyswitches at Tayda
Tayda Electronics does **not** stock illuminated tactile switches (such as PB61303 or 12×12 mm LED-integrated tact switches) or Cherry/Kailh mechanical keyswitches. Their tactile switch catalog consists of standard non-illuminated 6×6 mm and 12×12 mm THT/SMD switches and basic plastic caps for 6×6 mm round stems.

### Stocked Tayda Options

1. **6×6 mm Through-Hole Tactile Switches (Recommended for 100% Tayda THT BOM)**
   - **Tall bare actuator — `A-5156`**: Tact Switch 6×6 mm, **13 mm** total height above PCB, SPST-NO, THT (Wealth Metal `TC-A109-X-A00`).
     - *Stack-up at 10.0 mm datum*: With a 1.6 mm FR4 panel (`10.0 + 1.6 = 11.6 mm` front face), the 13.0 mm stem protrudes **1.4 mm** cleanly through a Ø 3.8–4.0 mm panel hole without needing a separate cap. With a 2.0 mm aluminum panel (`12.0 mm` front face), protrusion is 1.0 mm (still pressable, though slightly low).
   - **Medium actuators for push-on caps**:
     - **`A-863`**: 6×6 mm, **7.0 mm** height, THT.
     - **`A-5146`**: 6×6 mm, **9.5 mm** height, THT.
   - **Compatible round caps for 6×6 mm stems**:
     - **`A-7596`** (Black) / **`A-7600`** (White): 4.5 mm × 7.4 mm round cap with 3.4 mm mounting hole (also colored variants such as `A-3681`, `A-5145`, `A-6495`).
     - *Panel cutout*: Ø 7.8–8.0 mm circular clearance hole for a 7.4 mm OD cap. Verify final seated cap-top height on sample parts before locking panel thickness, as push-on engagement depth varies by ~1 mm across lots.
   - **PCB footprint**: Standard 6×6 mm 4-pin THT tactile switch (`6.5 mm × 4.5 mm` lead pitch, `SW_PUSH_6mm_H*`).

2. **12×12 mm Through-Hole Tactile Switches**
   - **`A-4812`**: 12×12 mm, **7.3 mm** height, THT SPST-NO (`TS-1112F`).
   - **`A-5153`**: 12×12 mm, **4.3 mm** height, THT SPST-NO.
   - *Limitation*: Dedicated square caps for 12×12 mm switches are sparse/inconsistently stocked at Tayda, and at 4.3–7.3 mm bare height these switches cannot reach a 10.0 mm panel datum without either a 3rd-party tall cap (e.g., Omron B32-series / generic 12×12 square cap) or a closer sub-PCB.

3. **Design Implication for Live Techno Sequencing (16 Steps + Transport/Mode Keys)**
   - **Pure Tayda THT path**: Use **6×6 mm tact switches** (`A-5156` or `A-5146` + `A-7596`/`A-7600` caps) paired with an adjacent **3 mm LED** (`A-1076` bi-color Red/Green or single-color 3 mm LED) directly above each button. On a 34 HP (`172.72 mm`) panel, a 16-step row fits at ~9.5–10.0 mm horizontal pitch (or two 8-step rows at generous ~18–20 mm pitch for comfortable live finger-drumming).
   - **Hybrid sourcing alternative**: If integrated illuminated step keys (e.g., PB61303, 12×12 mm illuminated tact, or Kailh Choc) are desired for stage visibility, source the step switches from LCSC/DigiKey/Thonk while sourcing all jacks, pots, encoders, toggles, LEDs, and passives from Tayda.

---

## 2. Rotary Encoders, 9 mm Potentiometers, and Knobs

### Rotary Encoders (Taiwan Alpha 11 mm / EC11-Style)
Tayda stocks **detented** Taiwan Alpha `RE111F` 11 mm vertical encoders (20 detents / 20 pulses per revolution). Tayda does **not** stock non-detented EC11 encoders.

- **`A-6331`** — *Rotary Encoder 11 mm, 20 Detents, D-Shaft, With Push Switch, Vertical*
  - **MPN**: Taiwan Alpha `RE111F-41B3-15F-20P`
  - **Shaft**: 6.0 mm D-shaft (flatted), **15 mm** length from mounting face (`7 mm` threaded bushing + `8 mm` shaft).
  - **Bushing**: `B3` threaded metal bushing, Ø 7.0 mm (`M7 × 0.75`), **7.0 mm** length. Panel drill: **Ø 7.2 mm**.
  - **Switch**: Built-in momentary SPST push-on switch (`0.5 mm` stroke, `600 ± 300 gf·cm`, rated 16 V DC / 3 A; encoder contacts rated 5 V DC / 10 mA, 15,000 rotational cycles).
  - **Body dimensions**: ~11 mm × 11.7 mm square metal housing; **6.5 mm** body height from PCB to top of housing (base of bushing).
- **`A-6328`** — *Rotary Encoder 11 mm, 20 Detents, D-Shaft, Without Switch* (Alpha `RE111F` series, same mechanical envelope without the 2 rear switch pins).

#### Critical Mechanical Gotcha: Encoder Height vs. 10.0 mm Jack/Pot Datum
Because `RE111F` has a **6.5 mm** body height (vs. **10.0 mm** for `WQP518MA` jacks and `RD901F` pots):
- Mounted flat on the same 10.0 mm-datum PCB, the top of the encoder's 7.0 mm bushing reaches `6.5 + 7.0 = 13.5 mm` above the PCB.
- With a **1.6 mm FR4 panel** (`10.0 + 1.6 = 11.6 mm` front surface), **1.9 mm** of M7 thread protrudes past the front of the panel — tight, barely catching 1–2 threads of an M7 nut. With a **2.0 mm aluminum panel** (`12.0 mm`), only **1.5 mm** protrudes — often insufficient to thread the nut reliably.
- **Mitigations**:
  1. **Panel-jig leg-lift (simplest for hand-soldered THT)**: Seat the encoder bushing tight against the panel with its nut during assembly so the encoder sits ~3.0–3.5 mm proud of the PCB (verify pin length; standard EC11 pins are ~3.5–4.0 mm, so keep lift ≤ 2.0–2.5 mm or use a 2.54 mm female header/riser).
  2. **Dedicated encoder riser / daughterboard**, or **recessed washer/thin 1.6 mm FR4 panel** with a flat-mounted encoder tightened with a thin M7 nut.

### 9 mm Vertical Potentiometers (Taiwan Alpha `RD901F` & Tayda Equivalents)
- **`A-5589`** — *10K Ohm Linear Taper Potentiometer, D-Shaft, PCB 9 mm* (Taiwan Alpha `RD901F-40-15F-B10K`)
  - **PCB-to-panel body height**: **10.0 mm** (matches `WQP518MA` and `WQP419GR` jacks!).
  - **Shaft**: Metal **6.0 mm D-shaft**, **15 mm** shaft length (`5 mm` threaded bushing + `10 mm` shaft).
  - **Bushing / Drill**: M7 × 0.75 threaded bushing; **Ø 7.2 mm** panel drill.
  - *Other Alpha 9 mm values*: Same `RD901F` footprint across values (e.g., `A-8558` 1M linear D-shaft, `A-1850` 10K linear knurled plastic shaft, `A-1848` 100K linear round shaft).
- **`A-8962`** — *10K Ohm Linear Taper Potentiometer, D-Shaft, PCB 9 mm* (Tayda house brand `RV9312NO-FB15A7.0-B10K`)
  - Budget drop-in alternative with 9 mm vertical PCB footprint, 6 mm D-shaft, 15 mm shaft length (`10 mm + 5 mm`).

### Compatible 6 mm D-Shaft Knobs at Tayda
Standardizing both the 9 mm potentiometers (`A-5589`) and the rotary encoder (`A-6331`) on **6.0 mm (6 × 4.5 mm) D-shafts** simplifies knob sourcing:
- **Davies 1900H Clone Black D-Shaft**: 12.7 mm dia × 15.9 mm height (compact Eurorack classic for potentiometers).
- **`A-6021`**: Black Rubber Knob, 15 × 20 mm, 6 × 4.5 mm D-shaft.
- **`A-8485`**: Pure White Plastic Knob, 16 × 14 mm, 6 × 4.5 mm D-shaft.
- **`A-8104`**: DJ-style Black/White Knob, 16 × 20 mm, 6 × 4.5 mm D-shaft.
- *Note for endless encoder (`A-6331`)*: Use a **pointer-free** (symmetric aluminum or rubber) 6 mm D-shaft knob so there is no misleading index mark during 360° endless rotation.

---

## 3. 3.5 mm Eurorack Jacks (Mono TS & Stereo TRS for MIDI)

Both mono and stereo jacks are manufactured by **QingPu Electronics** and share the exact same **10.0 mm** PCB-to-panel height, **Ø 6.0–6.2 mm** panel drill, and **M6 × 0.5** bushing thread — enabling a clean uniform jack row for the 8× Trigger/Accent outputs, analog clock/reset sync, and TRS Type A MIDI In/Out.

### Mono TS Jack (Triggers, Accents, Clock/Reset Sync)
- **`A-7896`** — *3.5 mm Mono Phone Jack (without nut)*
  - **MPN**: QingPu `WQP518MA` (current anti-rotation square-base successor to `WQP-PJ398SM` / "Thonkiconn").
  - **Contacts**: 3-pin switched mono (Tip, Tip-Norm/Switch, Sleeve/GND).
  - **Body height (PCB to panel rest)**: **10.0 mm** (9.0 mm main body + 1.0 mm shoulder tab).
  - **Body width**: 9.0 mm (allows 10–12 mm center-to-center Eurorack jack spacing).
  - **Bushing**: M6 × 0.5 fine thread, 4.5 mm length; **Ø 6.0–6.2 mm** panel drill.
  - *Alternative*: `A-2563` (`PJ-3001F`, Tayda-branded vertical mono jack) is also stocked, though `A-7896` (`WQP518MA`) is preferred for guaranteed QingPu mechanical match with `A-7897`.

### Stereo TRS Jack (Required for TRS Type A MIDI In / Out)
- **`A-7897`** — *3.5 mm Stereo Phone Jack (without nut)*
  - **MPN**: QingPu `WQP419GR` (formerly `PJ366ST`, "Green Stereo Thonkiconn").
  - **Contacts**: 3-conductor **unswitched TRS** (Tip, Ring, Sleeve) + 2 mechanical mounting/anchor pins (5-pin PCB footprint). Unswitched TRS is ideal for MIDI TRS Type A (`Tip` = Pin 5 Current Sink, `Ring` = Pin 4 Current Source, `Sleeve` = Pin 2 Shield — note MIDI In sleeve must remain isolated from local GND per MMA TRS Type A spec to prevent ground loops!).
  - **Body height (PCB to panel rest)**: **10.0 mm** (exact match to `A-7896`).
  - **Body width**: **10.0 mm** (1.0 mm wider than mono `WQP518MA` — account for this in PCB clearance and jack spacing!).
  - **Bushing**: M6 × 0.5 fine thread, 4.5 mm length; **Ø 6.0–6.2 mm** panel drill.
  - **KiCad footprint**: Community `QingPu_WQP-PJ366ST` / `AudioJack3` (verify T/R/S pad order against QingPu `WQP419GR` drawing: Tip furthest from panel entry, Ring middle, Sleeve closest to panel entry).

### Mandatory Jack Nuts (Sold Separately!)
Both `A-7896` and `A-7897` are sold **without nuts**. Order one nut per jack:
- **`A-7899`** — Hex Nut for QingPu 3.5 mm jacks (M6 × 0.5; OD 7.8 mm, ID 5.5 mm, thickness 1.25 mm).
- **`A-7900`** — Knurled Nut for QingPu 3.5 mm jacks (M6 × 0.5; OD 7.8 mm, ID 5.5 mm, thickness 1.25 mm).

---

## 4. Toggle Switches, Slide Switches, and THT LEDs

### Sub-Miniature PCB Toggle Switches (Recommended over Miniature 1M Series)
Tayda stocks **Dailywell 2M Series** sub-miniature vertical PCB toggle switches, which fit under the 10.0 mm panel datum cleanly:
- **`A-6087`** — *Sub-Mini Toggle Switch 2M Series SPDT ON-ON, PCB Pins* (Dailywell `2MS1T1B1M2QES`)
- **`A-5290`** — *Sub-Mini Toggle Switch 2M Series SPDT ON-OFF-ON, PCB Pins* (Dailywell `2MS3T1B1M2QES`)
- **Mechanical dimensions**:
  - Body: `8.13 mm × 5.08 mm × 8.64 mm` (H)
  - Bushing (`B1`): **10-48 UNS** threaded barrel, **5.59 mm** length (`8.64 + 5.59 = 14.23 mm` total to top of bushing — leaves ~2.6 mm of exposed thread above a 1.6 mm panel at the 10.0 mm datum, easily secured with a backing nut under the panel and dress nut on top).
  - Lever (`T1`): 9.40 mm above bushing.
  - PCB pins (`M2`): 2.54 mm pitch, Ø 0.9–1.0 mm drill holes.
  - **Panel drill**: **Ø 5.2 mm** (10-48 sub-miniature).
- *Why not Dailywell 1M miniature toggles?* Standard 1M miniature switches (`1/4-40` thread, Ø 6.2 mm drill) have a taller body (~12.7 mm), which exceeds the 10.0 mm jack/pot datum and forces a taller standoff or separate board.

### PCB Slide Switches (Optional, e.g., Boot/Mode/TRS-A/B Internal Switches)
- **`A-8797`**: Dailywell `5FS1S102M2QE` Mini Slide Switch SPDT ON-ON, THT, 2.54 mm pitch.
- **`A-7011`** / **`A-3698`**: `SS-12D10` 1P2T THT slide switch (4.7 mm pitch, short/standard pins).
- *Note*: Slide switches require rectangular milled slots in the front panel and are generally shorter than 10.0 mm — best reserved for rear/internal configuration switches (e.g., BOOT0 or MIDI termination) rather than front-panel performance controls.

### THT LEDs (3 mm, 5 mm, Bi-Color, RGB) & Mounting Hardware
- **3 mm Bi-Color Red/Green LED — `A-1076`** (Kento `3ARG4HWC`, white diffused lens, 640/570 nm, 50/30 mcd, Vf 2.0–2.2 V, 50° viewing angle).
  - *Why ideal for a drum sequencer*: A single 3 mm diffused bi-color LED per step cleanly encodes 4 states (Off / Green = Normal Trigger / Red = Accent / Amber = Playhead or Roll) in a compact Ø 3.2 mm panel hole. *(Verify 2-pin anti-parallel vs. 3-pin common-cathode pinout on the Tayda product datasheet before finalizing the schematic/LED-driver matrix.)*
- **5 mm Bi-Color Red/Green LED — `A-1050`** (Kento `5ARG4HWC`, white diffused, bidirectional, 625/568 nm, Vf 2.0–2.2 V).
- **5 mm RGB LEDs (4-pin, water clear)**:
  - **`A-1103`**: Common Cathode (5 mm).
  - **`A-1094`**: Common Anode (5 mm).
- **LED Alignment & Mounting Hardware**:
  - **3 mm LEDs**: Standard long THT leads (~25 mm) easily span the 10.0 mm PCB-to-panel gap. Best practice for DIY Eurorack is to insert the LEDs unsoldered, bolt on the front panel as an alignment jig so the LED domes sit flush or 1 mm proud in **Ø 3.2 mm** panel holes, and then solder.
  - **5 mm LED spacers & bezels at Tayda**:
    - **`A-5691`**: VCC `SPC125` low-profile LED mounting spacer for 5 mm (T-1 3/4) LEDs.
    - **`A-7893`**: Clear plastic cylindrical 5 mm LED clip/protector.
    - **`A-8170`**: 5 mm chrome/gold-plated metal bezel LED holder.

---

## 5. Summary of Mechanical Surprises & Design Recommendations

1. **Unified 10.0 mm single-PCB datum works** for Mono Jacks (`A-7896`), Stereo TRS MIDI Jacks (`A-7897`), 9 mm Alpha Pots (`A-5589`), Sub-Mini 2M Toggles (`A-6087`/`A-5290`), 6×6 mm Tall Tact Switches (`A-5156`), and panel-jigged 3 mm THT LEDs (`A-1076`).
2. **Rotary Encoder (`A-6331`) is 3.5 mm shorter (6.5 mm body)** than the 10.0 mm datum — plan for a 1.6 mm FR4 panel + thin M7 nut, a slight leg-lift during assembly, or a small riser header so the M7 bushing engages reliably.
3. **No illuminated or mechanical switches at Tayda** — either commit to 6×6 mm tact switches (`A-5156` or capped `A-5146` + `A-7596`/`A-7600`) paired with adjacent 3 mm bi-color LEDs (`A-1076`), or plan a split BOM for illuminated step switches (e.g., PB61303 from LCSC/DigiKey).
4. **Always add separate M6 × 0.5 nuts (`A-7899` or `A-7900`)** to the BOM for every `A-7896` and `A-7897` jack, and give `A-7897` stereo TRS jacks 10.0 mm body clearance (1 mm wider than `A-7896`).

---

## Primary Sources

- **Tayda Electronics Product Catalog** (`taydaelectronics.com`):
  - QingPu 3.5 mm Mono Jack `WQP518MA` (`A-7896`), Stereo Jack `WQP419GR` (`A-7897`), `PJ-3001F` (`A-2563`), and M6 × 0.5 Hex/Knurled Nuts (`A-7899`, `A-7900`).
  - Taiwan Alpha 11 mm Rotary Encoders `RE111F-41B3-15F-20P` (`A-6331`) and no-switch variant (`A-6328`).
  - Taiwan Alpha 9 mm Vertical Potentiometers `RD901F-40-15F-B10K` (`A-5589`), `A-8558`, `A-1850`, `A-1848`; Tayda 9 mm `RV9312NO-FB15A7.0-B10K` (`A-8962`); 6 mm D-shaft Knobs (Davies 1900H Clone D-Shaft, `A-6021`, `A-8485`, `A-8104`).
  - Tactile Switches & Caps: 6×6 mm `A-5156` (13 mm, Wealth Metal `TC-A109-X-A00`), `A-5146` (9.5 mm), `A-863` (7 mm); 6×6 mm caps `A-7596` (Black), `A-7600` (White); 12×12 mm `A-4812` (`TS-1112F`, 7.3 mm), `A-5153` (4.3 mm).
  - Dailywell 2M Sub-Mini Toggle Switches `2MS1T1B1M2QES` (`A-6087`), `2MS3T1B1M2QES` (`A-5290`); Slide Switches `A-8797` (`5FS1S102M2QE`), `A-7011`, `A-3698`.
  - LEDs & Hardware: Kento 3 mm Bi-Color `3ARG4HWC` (`A-1076`), 5 mm Bi-Color `5ARG4HWC` (`A-1050`), 5 mm RGB CC (`A-1103`) / CA (`A-1094`), VCC Spacer `SPC125` (`A-5691`), 5 mm Clip (`A-7893`), 5 mm Bezel (`A-8170`).
- **Manufacturer Datasheets & Mechanical Specs**:
  - QingPu Electronics `WQP518MA` & `WQP419GR` (`PJ366ST`) mechanical drawings (`qingpu-electronics.com`, Eurorack distributor mechanical references `exploding-shed.com`, `clacktronics/AudioJacks`).
  - Taiwan Alpha `RE111F` 11 mm Encoder Series datasheet (`taiwanalpha.com/en/products/12`, Mouser datasheet mirror) & `RD901F-40` 9 mm Vertical Potentiometer datasheet (`taiwanalpha.com`).
  - Dailywell `2M` Series Sub-Miniature Toggle Switch datasheet (Mouser datasheet mirror).
