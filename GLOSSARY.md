# K8-SEQ Drum Sequencer

Domain vocabulary for the 34 HP Eurorack live techno drum sequencer (`K8-SEQ`) driving four analog Konstruct-8 drum voices with trigger, accent, analog sync, and TRS Type A MIDI I/O.

## Language

### Sequencing & Musical Structure

**Voice**:
One of the four independent drum channels driven by the sequencer: Kick (`BD`), Snare (`SD`), FM Drum (`FM`), and Hi-Hat (`HH`).
_Avoid_: Track, instrument, channel (reserve channel for MIDI channel)

**Pattern**:
A saved rhythmic arrangement (`P01`–`P16`) containing four **Voice** lanes of up to 16 **Steps** each, along with each **Voice**'s **Polymetric Length**, default mute state, and pattern-level **Swing** and **Probability** settings.
_Avoid_: Sequence, bank, preset

**Step**:
A single rhythmic slot (`1`–`16`) within a **Voice** lane of a **Pattern**, holding a **Trigger** flag, **Accent** state and level, **Probability** flag, and **Ratchet** subdivision.
_Avoid_: Beat, note, slot

**Trigger**:
A rising-edge pulse sent to a **Voice**'s trigger output (and corresponding MIDI Note On) to fire the drum sound.
_Avoid_: Gate, hit, ping

**Accent**:
A dynamic emphasis control voltage paired with a **Trigger** (and high MIDI velocity) that drives a **Voice**'s accent input above normal hit level, returning to zero when idle.
_Avoid_: Velocity CV, boost

**Polymetric Length**:
The independent loop length (`L01`–`L16` **Steps**) assigned to a single **Voice** within a **Pattern**, allowing voices to cycle at different bar lengths simultaneously.
_Avoid_: Track length, step count

**Pattern Chain**:
An ordered list of up to 16 **Pattern** slots (`C01`–`C16`) that play sequentially as a song or arrangement structure.
_Avoid_: Song mode, playlist

**Swing**:
A shuffle timing offset (`50%`–`75%`) delaying even-numbered 16th-note **Steps** relative to straight clock time.
_Avoid_: Shuffle, groove

**Probability**:
The likelihood that an enabled **Step** fires on a given pass, controlled live by the panel `PROB` knob and optional `CV IN` modulation.
_Avoid_: Chance, randomness

**Roll**:
A live performance stutter or per-**Step** **Ratchet** (`r01`–`r04`: `1/16`, `1/32`, `1/48` triplet, or `1/64`) that repeats a **Voice**'s **Trigger** at a sub-step division.
_Avoid_: Flam, repeat, burst

### Performance Modes & Controls

**EDIT Mode**:
The front-panel operating mode (selected via the `EDIT/PERF` toggle) where the `2×8` step grid programs **Triggers** and **Accents** for the active **Voice**.
_Avoid_: Write mode, program mode

**PERF Mode**:
The front-panel performance-safe mode (selected via the `EDIT/PERF` toggle) where **Voice** keys act as one-tap mutes and the `2×8` grid selects or queues **Patterns** without risking accidental **Step** edits.
_Avoid_: Play mode, live mode

**Performance Wing**:
The right-hand 4-key cluster (`PLAY`, `MUTE`, `ROLL`, `ACC`) providing immediate transport, muting, live **Roll** stutters, and **Accent** painting.
_Avoid_: Function keys, transport block

**PARAM Menu**:
The two-tier parameter interface driven by the `PARAM` push-encoder and 3-digit 7-segment display: short-press cycles live performance/edit parameters (`BPM`, `PAT`, `LEN`, `ROL`, `CHN`, `SAV`), and long-press enters **System Config**.
_Avoid_: Settings menu, encoder mode

**System Config**:
The long-press tier of the **PARAM Menu** holding global hardware I/O preferences (**Clock Priority**, analog `CLK IN`/`CLK OUT` PPQN, `RST`/`RUN` mode, `CV IN` destination, and MIDI channels).
_Avoid_: Global menu, setup mode

### Clocking & Synchronization

**Clock Priority**:
The active tempo source selection (`AUT`, `INT`, `ANA`, `MID`), where `AUT` automatically follows analog `CLK IN` if active, else `MIDI IN` clock if active, else the internal `TEMPO` knob.
_Avoid_: Sync source, clock mode

**TRS Type A MIDI**:
Standard 3.5 mm stereo-jack MIDI 1.0 transport (Ring = current source, Tip = current sink, Sleeve = shield on `MIDI OUT` and isolated on `MIDI IN`), used exclusively for MIDI I/O on this module.
_Avoid_: Mini-MIDI, 3.5 mm MIDI
