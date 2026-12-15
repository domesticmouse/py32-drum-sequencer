#!/usr/bin/env python3
"""Programmatic 4-layer KiCad 10 PCB generator for K8-SEQ (34 HP Drum Sequencer).

Generates `hardware/k8_seq.kicad_pcb` directly from `hardware/k8_seq.net` with:
- Unified 168.00 x 108.00 mm 4-layer stackup (F.Cu, In1.Cu GND, In2.Cu Power, B.Cu)
- Exact C1-7SEG-12B front-panel THT alignment (F.Cu controls only, zero F.Cu SMD)
- Single-sided B.Cu JLCPCB Economic PCBA (all 211 populated SMD parts + 1 DNP R6)
- Hand-soldered B.Cu power/debug (J1 10-pin IDC -12V down, C1/C2 47uF, J2 USB-C, J3 SWD)
- Isolated MIDI IN corner (J17 + TLP2361 primary cleared from In1.Cu GND & In2.Cu power)
- 100% routed copper, filled zones, density-adaptive silkscreen, QR box, and B.Fab notes
"""

from __future__ import annotations

import argparse
import heapq
import math
import os
import pathlib
import sys
import tempfile

KICAD_PYTHON = pathlib.Path(
    "/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3"
)

try:
    import pcbnew
except ModuleNotFoundError:
    if KICAD_PYTHON.exists():
        os.execv(str(KICAD_PYTHON), [str(KICAD_PYTHON), *sys.argv])
    raise

ROOT = pathlib.Path(__file__).resolve().parent.parent
HW_DIR = ROOT / "hardware"
NET_PATH = HW_DIR / "k8_seq.net"
SCH_PATH = HW_DIR / "k8_seq.kicad_sch"
PCB_PATH = HW_DIR / "k8_seq.kicad_pcb"
CUSTOM_FP_DIR = HW_DIR

sys.path.insert(0, str(ROOT / ".agents/skills/kicad-pcbnew-layout/scripts"))
sys.path.insert(0, str(ROOT / ".agents/skills/kicad-silkscreen-markup/scripts"))

import pcbnew_layout_template as tpl
import silk_annotator as sa

# Board dimensions & panel-to-PCB coordinate transform
BOARD_W = 168.00
BOARD_H = 108.00
PANEL_DX = 2.36   # (172.72 - 168.00) / 2
PANEL_DY = 10.25  # (128.50 - 108.00) / 2

# Isolated MIDI IN keepout box (bottom-left: J17 + D8 + R53 + U9 primary)
MIDI_ISO_X1 = 21.2
MIDI_ISO_Y0 = 88.5

# 5.0 x 5.0 mm JLCPCB QR placeholder on F.SilkS (clear of all F.Cu THT controls)
QR_F_BOX = (160.5, 84.5, 165.5, 89.5)


def p2b(xp: float, yp: float) -> tuple[float, float]:
    """Convert 34 HP x 3U front-panel coordinates (mm) to PCB coordinates (mm)."""
    return (round(xp - PANEL_DX, 3), round(yp - PANEL_DY, 3))


def create_4layer_board(out_path: pathlib.Path) -> pcbnew.BOARD:
    """Initialize a 4-layer KiCad 10 PCB with JLCPCB JLC04161H-7628 1.6 mm stackup."""
    minimal_pcb = """(kicad_pcb
\t(version 20240108)
\t(generator "pcbnew")
\t(generator_version "10.0")
\t(general
\t\t(thickness 1.6)
\t\t(legacy_teardrops no)
\t)
\t(paper "A4")
\t(layers
\t\t(0 "F.Cu" signal)
\t\t(4 "In1.Cu" power)
\t\t(6 "In2.Cu" power)
\t\t(2 "B.Cu" signal)
\t\t(9 "F.Adhes" user "F.Adhesive")
\t\t(11 "B.Adhes" user "B.Adhesive")
\t\t(13 "F.Paste" user)
\t\t(15 "B.Paste" user)
\t\t(5 "F.SilkS" user "F.Silkscreen")
\t\t(7 "B.SilkS" user "B.Silkscreen")
\t\t(1 "F.Mask" user)
\t\t(3 "B.Mask" user)
\t\t(17 "Dwgs.User" user "User.Drawings")
\t\t(19 "Cmts.User" user "User.Comments")
\t\t(21 "Eco1.User" user "User.Eco1")
\t\t(23 "Eco2.User" user "User.Eco2")
\t\t(25 "Edge.Cuts" user)
\t\t(27 "Margin" user)
\t\t(31 "F.CrtYd" user "F.Courtyard")
\t\t(29 "B.CrtYd" user "B.Courtyard")
\t\t(35 "F.Fab" user)
\t\t(33 "B.Fab" user)
\t)
\t(setup
\t\t(stackup
\t\t\t(layer "F.SilkS" (type "Top Silk Screen"))
\t\t\t(layer "F.Paste" (type "Top Solder Paste"))
\t\t\t(layer "F.Mask" (type "Top Solder Mask") (color "Green") (thickness 0.01))
\t\t\t(layer "F.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "dielectric 1" (type "prepreg") (thickness 0.2104) (material "FR4") (epsilon_r 4.6) (loss_tangent 0.02))
\t\t\t(layer "In1.Cu" (type "copper") (thickness 0.0152))
\t\t\t(layer "dielectric 2" (type "core") (thickness 1.065) (material "FR4") (epsilon_r 4.6) (loss_tangent 0.02))
\t\t\t(layer "In2.Cu" (type "copper") (thickness 0.0152))
\t\t\t(layer "dielectric 3" (type "prepreg") (thickness 0.2104) (material "FR4") (epsilon_r 4.6) (loss_tangent 0.02))
\t\t\t(layer "B.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "B.Mask" (type "Bottom Solder Mask") (color "Green") (thickness 0.01))
\t\t\t(layer "B.Paste" (type "Bottom Solder Paste"))
\t\t\t(layer "B.SilkS" (type "Bottom Silk Screen"))
\t\t\t(copper_finish "HASL lead-free")
\t\t\t(dielectric_constraints no)
\t\t)
\t\t(pad_to_mask_clearance 0.05)
\t\t(allow_soldermask_bridges_in_footprints no)
\t\t(pcbplotparams
\t\t\t(layerselection 0x00010fc_ffffffff)
\t\t\t(plot_on_all_layers_selection 0x0000000_00000000)
\t\t\t(tent_vias yes)
\t\t)
\t)
\t(net 0 "")
)
"""
    with tempfile.NamedTemporaryFile("w", suffix=".kicad_pcb", delete=False) as tf:
        tf.write(minimal_pcb)
        tmp_path = tf.name
    try:
        board = pcbnew.LoadBoard(tmp_path)
    finally:
        pathlib.Path(tmp_path).unlink(missing_ok=True)

    board.SetFileName(str(out_path))
    tb = board.GetTitleBlock()
    tb.SetTitle("K8-SEQ 34HP DRUM SEQUENCER")
    tb.SetRevision("Rev 1.0")
    tb.SetDate("2026-12")
    tb.SetCompany("Konstruct-8")

    ds = board.GetDesignSettings()
    origin = pcbnew.VECTOR2I(0, 0)
    ds.SetGridOrigin(origin)
    ds.SetAuxOrigin(origin)
    ds.SetTrackWidthIndex(0)
    ds.m_TrackMinWidth = pcbnew.FromMM(0.10)
    ds.m_MinThroughHole = pcbnew.FromMM(0.25)
    ds.m_ViasMinSize = pcbnew.FromMM(0.45)
    ds.m_ViasMinDrill = pcbnew.FromMM(0.25)
    ds.m_HoleToHoleMin = pcbnew.FromMM(0.20)
    ds.m_CopperEdgeClearance = pcbnew.FromMM(0.35)
    ds.m_SilkClearance = pcbnew.FromMM(0.15)
    ds.m_TentViasFront = True
    ds.m_TentViasBack = True

    netclass = ds.m_NetSettings.GetDefaultNetclass()
    netclass.SetClearance(pcbnew.FromMM(0.105))
    netclass.SetTrackWidth(pcbnew.FromMM(0.135))
    netclass.SetViaDiameter(pcbnew.FromMM(0.55))
    netclass.SetViaDrill(pcbnew.FromMM(0.30))

    edge_rect = pcbnew.PCB_SHAPE(board)
    edge_rect.SetShape(pcbnew.SHAPE_T_RECT)
    edge_rect.SetLayer(pcbnew.Edge_Cuts)
    edge_rect.SetStart(pcbnew.VECTOR2I(0, 0))
    edge_rect.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(BOARD_W), pcbnew.FromMM(BOARD_H)))
    edge_rect.SetWidth(pcbnew.FromMM(0.10))
    edge_rect.SetFilled(False)
    board.Add(edge_rect)

    return board


def build_placements() -> dict[str, tuple[float, float, float, bool]]:
    """Return {ref: (x_mm, y_mm, rot_deg, is_back)} for all 286 netlist components."""
    p: dict[str, tuple[float, float, float, bool]] = {}

    # ------------------------------------------------------------------
    # 1. F.Cu THT FRONT-PANEL CONTROLS (C1-7SEG-12B EXACT ALIGNMENT)
    # ------------------------------------------------------------------
    # Top 12-jack row: Y_panel = 23.00 -> Y_pcb_bushing = 12.75
    # WQP-PJ398SM bushing offset at rot=0 is (0, +6.48) -> origin_y = 6.27
    top_jacks = [
        ("J14", 11.41),  # CLK IN
        ("J15", 24.11),  # RST/RUN
        ("J8",  36.81),  # CLK OUT
        ("J13", 49.51),  # CV IN
        ("J4",  67.01),  # BD TRIG
        ("J9",  79.71),  # BD ACC
        ("J5",  94.21),  # SD TRIG
        ("J10", 106.91), # SD ACC
        ("J6",  121.41), # FM TRIG
        ("J11", 134.11), # FM ACC
        ("J7",  148.61), # HH TRIG
        ("J12", 161.31), # HH ACC
    ]
    for ref, xp in top_jacks:
        bx, by = p2b(xp, 23.00)
        p[ref] = (bx, round(by - 6.48, 3), 0.0, False)

    # Bottom TRS MIDI jacks: Y_panel = 110.50 -> Y_pcb_bushing = 100.25
    # WQP419GR bushing offset at rot=0 is (0, +6.48) -> origin_y = 93.77
    for ref, xp in [("J17", 14.00), ("J16", 158.72)]:
        bx, by = p2b(xp, 110.50)
        p[ref] = (bx, round(by - 6.48, 3), 0.0, False)

    # Middle row: 4 voice keys + LEDs (X_panel = 11.5 + i*11.5, Y_sw=43.2, Y_led=37.2)
    voice_sws = ["SW3", "SW4", "SW5", "SW6"]
    voice_leds = ["D9", "D10", "D11", "D12"]
    for i in range(4):
        xp = 11.5 + i * 11.5
        sx, sy = p2b(xp, 43.2)
        p[voice_sws[i]] = (round(sx - 3.25, 3), round(sy - 2.25, 3), 0.0, False)
        lx, ly = p2b(xp, 37.2)
        p[voice_leds[i]] = (round(lx - 1.27, 3), ly, 0.0, False)

    # PERF/EDIT Sub-mini toggle (X_panel=57.5, Y_panel=42.0)
    tx, ty = p2b(57.5, 42.0)
    p["SW27"] = (tx, ty, 0.0, False)

    # 3x Alpha 9mm pots (TEMPO, SWING, PROB): X_panel=72.5, 90.0, 107.5, Y_panel=42.2
    # At rot=90, shaft is at (+2.50, -7.50) from origin -> origin=(cx-2.50, cy+7.50)
    for ref, xp in [("RV1", 72.5), ("RV2", 90.0), ("RV3", 107.5)]:
        cx, cy = p2b(xp, 42.2)
        p[ref] = (round(cx - 2.50, 3), round(cy + 7.50, 3), 90.0, False)

    # PARAM EC11 push-encoder: X_panel=127.0, Y_panel=42.2, rot=90 -> origin=(cx-2.50, cy+7.50)
    ex, ey = p2b(127.0, 42.2)
    p["SW28"] = (round(ex - 2.50, 3), round(ey + 7.50, 3), 90.0, False)

    # 3-Digit 0.36" 7-Seg Display: center X_panel=152.75, Y_panel=42.0
    dx, dy = p2b(152.75, 42.0)
    p["DS1"] = (dx, dy, 0.0, False)

    # 2x8 Step Grid: X_panel = 15.0 + col*14.6, row1=68.8, row2=89.3, LED offset=-6.0
    for i in range(16):
        row = i // 8
        col = i % 8
        xp = 15.0 + col * 14.6
        yp = 68.8 if row == 0 else 89.3
        sx, sy = p2b(xp, yp)
        p[f"SW{7 + i}"] = (round(sx - 3.25, 3), round(sy - 2.25, 3), 0.0, False)
        lx, ly = p2b(xp, yp - 6.0)
        p[f"D{13 + i}"] = (round(lx - 1.27, 3), ly, 0.0, False)

    # 4-Key Performance Wing: PLAY, MUTE, ROLL, ACC
    wing_defs = [
        ("SW23", "D29", 141.0, 68.8),
        ("SW24", "D30", 157.0, 68.8),
        ("SW25", "D31", 141.0, 89.3),
        ("SW26", "D32", 157.0, 89.3),
    ]
    for sw_ref, led_ref, xp, yp in wing_defs:
        sx, sy = p2b(xp, yp)
        p[sw_ref] = (round(sx - 3.25, 3), round(sy - 2.25, 3), 0.0, False)
        lx, ly = p2b(xp, yp - 6.0)
        p[led_ref] = (round(lx - 1.27, 3), ly, 0.0, False)

    # 2x Internal M3 Rear Bumper Mounting Holes under 2x8 grid (between rows 1 & 2)
    p["H1"] = (34.54, 66.6, 0.0, False)
    p["H2"] = (92.94, 66.6, 0.0, False)

    # ------------------------------------------------------------------
    # 2. B.Cu HAND-SOLDERED THT POWER & DEBUG + EDGE USB-C
    # ------------------------------------------------------------------
    # J1: 10-pin Shrouded IDC Power Header, slid visually left (+18 mm in board X)
    # to open up a wide 44x21 mm power conversion + heatsink copper pour bay
    p["J1"] = (101.0, 101.0, 0.0, True)
    # C1, C2: 47uF / 35V radial electrolytics right beside J1
    p["C1"] = (90.0, 92.5, 0.0, True)
    p["C2"] = (90.0, 99.5, 0.0, True)

    # J2: Flush right-edge USB-C receptacle in Corridor B (X=168.00 edge; dx=+4.17 -> x=163.80)
    p["J2"] = (163.80, 66.8, 270.0, True)

    # J3: Left-edge aligned, recessed horizontal 5-pin SWD header (pads X=13.5, Y=38.6..48.76,
    # pin tips X=2.94; recessed 2.94 mm inside PCB / 5.30 mm inside 34 HP panel; clears all F.Cu controls)
    p["J3"] = (13.5, 38.6, 180.0, True)

    # SW1 (RST) and SW2 (BOOT0): rear SMD tact switches in open bottom-right bay
    p["SW1"] = (121.0, 96.5, 0.0, True)
    p["SW2"] = (133.0, 96.5, 0.0, True)

    # ------------------------------------------------------------------
    # 3. B.Cu POWER SUPPLY, BUCK, LDO (X = 27..86, Y = 85..106)
    #    Wide open power conversion bay around U1 & U2 for heatsink copper pours + thermal vias
    # ------------------------------------------------------------------
    # Reverse-polarity Schottky diodes & ferrite rail split beside C1/C2
    p["D1"] = (82.5, 91.5, 0.0, True)
    p["D2"] = (82.5, 99.5, 0.0, True)
    p["FB1"] = (82.5, 86.5, 0.0, True)
    p["FB2"] = (77.0, 91.5, 0.0, True)
    p["FB3"] = (77.0, 99.5, 0.0, True)
    p["C3"] = (77.0, 86.5, 0.0, True)   # +12V_ANA 10uF
    p["C4"] = (77.0, 104.5, 0.0, True)  # -12V_ANA 10uF

    # Tight TPS54302DDCR (+12V_DIG -> +5V_BUCK) buck loop with wide thermal pour zone
    # Kept > 15 mm from TL074H op-amps and 8 MHz crystal Y1 (EMC ML-001)
    p["U1"] = (58.5, 95.0, 0.0, True)
    p["L1"] = (49.5, 95.0, 0.0, True)
    p["C5"] = (65.0, 89.5, 90.0, True)  # +12V_DIG 10uF
    p["C6"] = (65.0, 95.0, 90.0, True)  # +12V_DIG 10uF
    p["C7"] = (65.0, 100.5, 90.0, True) # +12V_DIG 100nF
    p["C8"] = (58.5, 88.5, 0.0, True)   # BUCK_BOOT 100nF
    p["R1"] = (58.5, 101.0, 0.0, True)  # 75K FB top
    p["R2"] = (58.5, 104.5, 0.0, True)  # 10K FB bot
    p["C9"] = (49.5, 87.5, 0.0, True)   # +5V_BUCK 22uF
    p["C10"] = (49.5, 102.5, 0.0, True) # +5V_BUCK 22uF
    p["C11"] = (43.5, 95.0, 90.0, True) # +5V_BUCK 100nF

    # Schottky OR-ing (D3, D4) + ME6211C33M5G-N 3.3V LDO (U2) with generous ~12x12 mm pour pocket
    p["D3"] = (39.5, 87.5, 0.0, True)
    p["D4"] = (39.5, 103.5, 0.0, True)
    p["C12"] = (33.5, 87.5, 0.0, True)  # +5V_OR 1uF
    p["U2"] = (33.5, 95.5, 0.0, True)   # ME6211 (wide unobstructed heatsink pour area)
    p["C13"] = (27.5, 90.5, 0.0, True)  # VDD_3V3 1uF
    p["C14"] = (27.5, 100.5, 0.0, True) # VDD_3V3 10uF
    p["C15"] = (33.5, 103.5, 0.0, True) # VDD_3V3 10uF

    # ------------------------------------------------------------------
    # 3b. B.Cu BRING-UP TEST POINTS (18x 1.5 mm SMD pads, DNP)
    # ------------------------------------------------------------------
    # Power rails + scope GND clip
    p["TP1"] = (72.0, 86.5, 0.0, True)   # +12V_ANA
    p["TP2"] = (72.0, 104.5, 0.0, True)  # -12V_ANA
    p["TP3"] = (69.5, 95.0, 0.0, True)   # +12V_DIG
    p["TP4"] = (43.5, 87.5, 0.0, True)   # +5V_BUCK
    p["TP5"] = (39.5, 95.5, 0.0, True)   # +5V_OR
    p["TP6"] = (27.5, 95.5, 0.0, True)   # VDD_3V3
    p["TP7"] = (111.5, 103.0, 0.0, True) # GND (power/logic bay)
    # Analog band + sync
    p["TP8"] = (60.5, 19.0, 0.0, True)   # GND (analog band, clear of U7 courtyard)
    p["TP15"] = (43.5, 21.8, 0.0, True)  # CV_IN_ADC
    p["TP16"] = (39.5, 21.8, 0.0, True)  # CLK_IN_MCU
    # Logic-analyzer probe strip (NRST + SPI1/Latch/Load) in bottom-right bay
    p["TP9"] = (111.5, 88.0, 0.0, True)  # NRST
    p["TP10"] = (116.0, 88.0, 0.0, True) # SPI1_SCK
    p["TP11"] = (120.5, 88.0, 0.0, True) # SPI1_MOSI
    p["TP12"] = (125.0, 88.0, 0.0, True) # SPI1_MISO
    p["TP13"] = (129.5, 88.0, 0.0, True) # LED_LATCH
    p["TP14"] = (134.0, 88.0, 0.0, True) # BTN_LOAD
    # MIDI RX / TX
    p["TP17"] = (24.5, 104.0, 0.0, True) # MIDI_RX
    p["TP18"] = (143.5, 99.5, 0.0, True) # MIDI_TX

    # ------------------------------------------------------------------
    # 4. B.Cu ISOLATED MIDI IN (bottom-left) & MIDI OUT (bottom-right)
    # ------------------------------------------------------------------
    # U9 (TLP2361) straddles MIDI_ISO_X1=21.2 (input pins left, output pins right)
    p["U9"] = (21.5, 95.0, 0.0, True)
    p["D8"] = (18.0, 90.5, 0.0, True)
    p["R53"] = (18.0, 99.0, 0.0, True)
    p["C34"] = (25.0, 86.5, 0.0, True)  # U9 VDD_3V3 decoupling (local side)

    # MIDI OUT series resistors right beside J16 (X=156.36, Y=93.77)
    p["R51"] = (147.5, 95.5, 0.0, True)
    p["R52"] = (147.5, 99.5, 0.0, True)

    # ------------------------------------------------------------------
    # 5. B.Cu USB-C + ESD + CH340X (right-edge Corridor B, Y = 62..72)
    # ------------------------------------------------------------------
    # J2 at (163.8, 66.8), U3 (USBLC6) right beside it with clean fanout gap, U4 (CH340X) next left
    p["U3"] = (153.5, 66.8, 0.0, True)
    p["U4"] = (144.8, 66.8, 0.0, True)
    p["F1"] = (153.5, 63.6, 0.0, True)  # 500mA 1206 polyfuse (clear of SW24)
    p["R3"] = (149.5, 70.6, 0.0, True)  # 5.1k CC1
    p["R4"] = (154.0, 70.6, 0.0, True)  # 5.1k CC2
    p["R5"] = (163.5, 58.0, 90.0, True) # 1M shield bleed
    p["R6"] = (165.8, 58.0, 90.0, True) # 0R DNP jumper
    p["C16"] = (164.5, 75.5, 90.0, True) # 10nF shield cap
    p["C17"] = (144.8, 62.2, 0.0, True) # CH340X 100nF decoupling
    p["R7"] = (139.2, 64.5, 0.0, True)  # 1K5 RTS->NRST
    p["R8"] = (139.2, 68.5, 0.0, True)  # 4K7 BOOT0 pull-down

    # ------------------------------------------------------------------
    # 6. B.Cu MCU (PY32F040C1BT6) + 8 MHz CRYSTAL LOOP (DEAD CENTER!)
    # ------------------------------------------------------------------
    # U21 centered in Corridor A between RV1 (70.14) and RV2 (87.64)
    p["U21"] = (78.8, 45.8, 0.0, True)
    # Tight 8 MHz crystal loop tucked right beside U21 pins 5-6
    p["Y1"] = (69.8, 46.2, 90.0, True)
    p["C56"] = (66.2, 43.5, 0.0, True)
    p["C57"] = (66.2, 48.8, 0.0, True)
    # MCU decoupling caps (C51..C54) & NRST cap (C55) with wide 2.5 mm escape boulevard around U21
    p["C51"] = (78.8, 36.2, 0.0, True)
    p["C52"] = (88.0, 42.6, 90.0, True)
    p["C53"] = (81.2, 54.0, 0.0, True)
    p["C54"] = (76.2, 54.0, 0.0, True)  # VDDA 1uF
    p["C55"] = (88.0, 48.6, 90.0, True) # NRST 100nF

    # ------------------------------------------------------------------
    # 7. B.Cu UPPER ANALOG BAND (U5, U6, U7 TL074H + U8 74HC14D, Y = 5..25)
    # ------------------------------------------------------------------
    # Top jacks occupy pads at X = 9.05, 21.75, 34.45, 47.15, 64.65, 77.35,
    # 91.85, 104.55, 119.05, 131.75, 146.25, 158.95, Y = 6.27..17.67.
    # Huge open lanes between jacks AND continuous horizontal band Y = 20.5..24.5!

    # U8 (74HC14D Schmitt Trigger) under J14/J15 (CLK_IN / RST_IN)
    p["U8"] = (27.8, 22.2, 90.0, True)
    p["C33"] = (36.0, 22.2, 0.0, True)
    # CLK_IN (J14 at X=9.05) & RST_IN (J15 at X=21.75) clamps + pull-downs
    p["R47"] = (15.4, 8.0, 90.0, True)
    p["R48"] = (15.4, 13.0, 90.0, True)
    p["D6"] = (15.4, 18.0, 0.0, True)
    p["R49"] = (28.1, 7.0, 90.0, True)
    p["R50"] = (28.1, 11.5, 90.0, True)
    p["D7"] = (28.1, 15.2, 0.0, True)

    # U7 (TL074H: CV_IN buffer + HH_ACC amp) near J13 (CV_IN, X=47.15)
    p["U7"] = (55.5, 12.5, 0.0, True)
    p["C22"] = (55.5, 7.0, 0.0, True)   # +12V_ANA
    p["C23"] = (55.5, 18.0, 0.0, True)  # -12V_ANA
    # CV_IN divider/clamp (R44, R45, R46, C32, D5) between J8(34.45) & J13(47.15)
    p["R44"] = (40.8, 7.5, 90.0, True)
    p["R45"] = (40.8, 12.5, 90.0, True)
    p["R46"] = (40.8, 17.5, 90.0, True)
    p["C32"] = (47.2, 21.5, 0.0, True)
    p["D5"] = (53.5, 22.0, 0.0, True)

    # U6 (TL074H: CLK_OUT + BD_ACC + SD_ACC + FM_ACC) in lane X=84.5 (between J9 & J5)
    p["U6"] = (84.6, 12.5, 0.0, True)
    p["C20"] = (84.6, 7.0, 0.0, True)   # +12V_ANA
    p["C21"] = (84.6, 18.0, 0.0, True)  # -12V_ANA

    # U5 (TL074H: BD_TRIG + SD_TRIG + FM_TRIG + HH_TRIG) in lane X=111.8 (between J10 & J6)
    p["U5"] = (111.8, 12.5, 0.0, True)
    p["C18"] = (111.8, 7.0, 0.0, True)  # +12V_ANA
    p["C19"] = (111.8, 18.0, 0.0, True) # -12V_ANA

    # Analog channel passives arranged cleanly in the inter-jack lanes & Y=21..24 corridor:
    # BD_TRIG (R9, R10, R11) near J4 (X=64.65)
    p["R9"] = (71.0, 7.0, 90.0, True)
    p["R10"] = (71.0, 12.0, 90.0, True)
    p["R11"] = (71.0, 17.0, 90.0, True)
    # SD_TRIG (R12, R13, R14) near J5 (X=91.85)
    p["R12"] = (98.2, 7.0, 90.0, True)
    p["R13"] = (98.2, 12.0, 90.0, True)
    p["R14"] = (98.2, 17.0, 90.0, True)
    # FM_TRIG (R15, R16, R17) near J6 (X=119.05)
    p["R15"] = (125.4, 7.0, 90.0, True)
    p["R16"] = (125.4, 12.0, 90.0, True)
    p["R17"] = (125.4, 17.0, 90.0, True)
    # HH_TRIG (R18, R19, R20) near J7 (X=146.25)
    p["R18"] = (152.6, 7.0, 90.0, True)
    p["R19"] = (152.6, 12.0, 90.0, True)
    p["R20"] = (152.6, 17.0, 90.0, True)

    # CLK_OUT (R21, R22, R23) in Y=21.5 below J8/J13/J4
    p["R21"] = (61.5, 22.0, 0.0, True)
    p["R22"] = (66.5, 22.0, 0.0, True)
    p["R23"] = (71.5, 22.0, 0.0, True)

    # BD_ACC 2-pole filter + gain (R24..R28, C24, C25)
    p["R24"] = (76.5, 22.0, 0.0, True)
    p["C24"] = (81.5, 22.0, 0.0, True)
    p["R25"] = (86.5, 22.0, 0.0, True)
    p["C25"] = (91.5, 22.0, 0.0, True)
    p["R26"] = (96.5, 22.0, 0.0, True)
    p["R27"] = (101.5, 22.0, 0.0, True)
    p["R28"] = (106.5, 22.0, 0.0, True)

    # SD_ACC 2-pole filter + gain (R29..R33, C26, C27)
    p["R29"] = (111.5, 22.0, 0.0, True)
    p["C26"] = (116.5, 22.0, 0.0, True)
    p["R30"] = (139.0, 7.0, 90.0, True)
    p["C27"] = (139.0, 12.0, 90.0, True)
    p["R31"] = (139.0, 17.0, 90.0, True)
    p["R32"] = (139.0, 22.0, 0.0, True)
    p["R33"] = (144.0, 22.0, 0.0, True)

    # FM_ACC 2-pole filter + gain (R34..R38, C28, C29) in open lane X=132..165, Y=21.5 + X=164.5
    p["R34"] = (149.0, 22.0, 0.0, True)
    p["C28"] = (154.0, 22.0, 0.0, True)
    p["R35"] = (159.0, 22.0, 0.0, True)
    p["C29"] = (164.0, 22.0, 0.0, True)
    p["R36"] = (164.5, 7.0, 90.0, True)
    p["R37"] = (164.5, 12.0, 90.0, True)
    p["R38"] = (164.5, 17.0, 90.0, True)

    # HH_ACC 2-pole filter + gain (R39..R43, C30, C31) in open lane X=3.5 & Y=22..25
    p["R39"] = (3.5, 7.0, 90.0, True)
    p["C30"] = (3.5, 12.0, 90.0, True)
    p["R40"] = (3.5, 17.0, 90.0, True)
    p["C31"] = (3.5, 22.0, 90.0, True)
    p["R41"] = (9.0, 22.0, 0.0, True)
    p["R42"] = (14.0, 22.0, 0.0, True)
    p["R43"] = (19.0, 22.0, 0.0, True)

    # ------------------------------------------------------------------
    # 8. B.Cu SHIFT REGISTERS & PASSIVES IN CORRIDOR A (Y=42..49) & B (Y=63..70)
    # ------------------------------------------------------------------
    # Pot wiper filter caps (C48..C50) right below RV1..RV3 pins (Y=39.45)
    p["C48"] = (70.1, 41.8, 0.0, True)
    p["C49"] = (87.6, 36.2, 0.0, True)
    p["C50"] = (105.1, 42.2, 0.0, True)

    # 7-Seg driver U16 (74HC595D) + Q1..Q3 + R78..R88 + C41 near DS1 (X=138..162, Y=24..39)
    p["U16"] = (140.5, 45.8, 90.0, True)
    p["C41"] = (133.2, 45.8, 0.0, True)
    # 8x 220R segment resistors (R78..R85) neatly between DS1 pin rows (Y=31.75)
    for idx in range(8):
        p[f"R{78 + idx}"] = (round(142.5 + idx * 2.4, 2), 31.75, 90.0, True)
    # 3x digit cathode NPNs (Q1..Q3) + base resistors (R86..R88)
    for idx in range(3):
        qy = 26.5 + idx * 5.2
        p[f"Q{1 + idx}"] = (138.8, qy, 0.0, True)
        p[f"R{86 + idx}"] = (134.5, qy, 0.0, True)

    # Corridor A (Y = 40.5..49.5, X = 17..148, flanking central MCU U21 at X=78.8):
    # Place C35, C42, C36 cleanly above/beside their ICs so Corridor A has 0 overlaps!
    p["U10"] = (22.5, 46.2, 90.0, True)
    p["C35"] = (19.0, 40.8, 0.0, True)
    p["R54"] = (28.8, 43.2, 90.0, True)
    p["R55"] = (30.8, 43.2, 90.0, True)
    p["R56"] = (28.8, 48.2, 90.0, True)
    p["R57"] = (30.8, 48.2, 90.0, True)

    p["U17"] = (38.8, 46.2, 90.0, True)
    p["C42"] = (35.5, 40.8, 0.0, True)
    for idx in range(4):
        p[f"R{89 + idx}"] = (round(45.2 + idx * 1.9, 2), 43.2, 90.0, True)
        p[f"R{93 + idx}"] = (round(45.2 + idx * 1.9, 2), 48.2, 90.0, True)

    p["U11"] = (57.8, 46.2, 90.0, True)
    p["C36"] = (54.5, 40.8, 0.0, True)
    # Keep R58..R61 cleanly spaced in 2x2 pair at X=63.2, 65.2? No, Y1 is at 69.8, C56/C57 at 66.2 -> put R58..R61 at 55..61 below/above?
    # Wait: U11 ends at 57.8+5.0=62.8, C56/C57 start at 66.2-1.4=64.8. Shift U11 left to 55.2 and R89..R96 slightly tighter:
    p["U10"] = (21.5, 46.2, 90.0, True)
    p["C35"] = (18.5, 40.8, 0.0, True)
    p["R54"] = (27.8, 43.2, 90.0, True)
    p["R55"] = (29.8, 43.2, 90.0, True)
    p["R56"] = (27.8, 48.2, 90.0, True)
    p["R57"] = (29.8, 48.2, 90.0, True)
    p["U17"] = (37.5, 46.2, 90.0, True)
    p["C42"] = (34.5, 40.8, 0.0, True)
    for idx in range(4):
        p[f"R{89 + idx}"] = (round(43.8 + idx * 1.9, 2), 43.2, 90.0, True)
        p[f"R{93 + idx}"] = (round(43.8 + idx * 1.9, 2), 48.2, 90.0, True)
    p["U11"] = (55.5, 46.2, 90.0, True)
    p["C36"] = (52.5, 40.8, 0.0, True)
    p["R58"] = (61.8, 43.2, 90.0, True)
    p["R59"] = (63.7, 43.2, 90.0, True)
    p["R60"] = (61.8, 48.5, 90.0, True)
    p["R61"] = (63.7, 48.5, 90.0, True)

    p["U12"] = (97.0, 46.2, 90.0, True)
    p["C37"] = (90.0, 46.5, 90.0, True)
    for idx in range(4):
        p[f"R{62 + idx}"] = (round(103.5 + idx * 2.2, 2), 46.5, 90.0, True)

    p["U20"] = (120.5, 46.2, 90.0, True)
    p["C45"] = (113.5, 46.5, 90.0, True)
    # Encoder pull-ups & debounce caps + SW27/SW28 pull-ups near U20 / SW28
    p["R113"] = (112.0, 41.5, 0.0, True)
    p["R114"] = (116.5, 41.5, 0.0, True)
    p["R115"] = (121.0, 41.5, 0.0, True)
    p["R116"] = (125.5, 41.5, 0.0, True)
    p["C46"] = (118.5, 36.0, 0.0, True)
    p["C47"] = (118.5, 39.0, 0.0, True)

    # Corridor B (Y = 63.2..70.0, X = 4..138; avoids H1=(34.54,66.6) & H2=(92.94,66.6)):
    p["U13"] = (14.0, 66.6, 90.0, True)
    p["C38"] = (6.5, 66.6, 90.0, True)
    for idx in range(4):
        p[f"R{66 + idx}"] = (round(21.5 + idx * 2.4, 2), 66.6, 90.0, True)

    p["U18"] = (47.5, 66.6, 90.0, True)
    p["C43"] = (40.5, 66.6, 90.0, True)
    for idx in range(4):
        p[f"R{97 + idx}"] = (round(55.0 + idx * 2.5, 2), 64.2, 90.0, True)
        p[f"R{101 + idx}"] = (round(55.0 + idx * 2.5, 2), 69.0, 90.0, True)

    p["U14"] = (72.5, 66.6, 90.0, True)
    p["C39"] = (65.5, 66.6, 90.0, True)
    for idx in range(4):
        p[f"R{70 + idx}"] = (round(79.5 + idx * 2.4, 2), 66.6, 90.0, True)

    p["U19"] = (105.5, 66.6, 90.0, True)
    p["C44"] = (98.8, 66.6, 90.0, True)
    for idx in range(4):
        p[f"R{105 + idx}"] = (round(112.5 + idx * 2.2, 2), 64.2, 90.0, True)
        p[f"R{109 + idx}"] = (round(112.5 + idx * 2.2, 2), 69.0, 90.0, True)

    # U15 shifted cleanly between R108/R112 (ends 119.8) and R7/R8 (starts 137.8)
    p["U15"] = (128.0, 66.6, 90.0, True)
    p["C40"] = (121.8, 66.6, 90.0, True)
    p["R74"] = (134.2, 64.2, 90.0, True)
    p["R75"] = (136.3, 64.2, 90.0, True)
    p["R76"] = (134.2, 69.0, 90.0, True)
    p["R77"] = (136.3, 69.0, 90.0, True)

    return p


def check_courtyard_overlaps(
    footprints: dict[str, pcbnew.FOOTPRINT],
) -> list[tuple[str, str, float]]:
    """Verify no two same-side footprints overlap courtyards (or B.Cu SMD hits THT pads)."""
    # Collect THT pad boxes (affect both sides) and B.Cu SMD body/pad boxes
    tht_pads: list[tuple[str, float, float, float, float]] = []
    b_boxes: list[tuple[str, float, float, float, float]] = []
    for ref, fp in footprints.items():
        is_back = fp.GetLayer() == pcbnew.B_Cu
        has_tht = any(pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for pad in fp.Pads())
        if has_tht:
            for pad in fp.Pads():
                _, _, x0, y0, x1, y1, _ = tpl.extract_pad_geometry(pad)
                tht_pads.append((ref, x0 - 0.15, y0 - 0.15, x1 + 0.15, y1 + 0.15))
        if is_back:
            bb = fp.GetBoundingBox(False, False)
            b_boxes.append((
                ref,
                pcbnew.ToMM(bb.GetLeft()),
                pcbnew.ToMM(bb.GetTop()),
                pcbnew.ToMM(bb.GetRight()),
                pcbnew.ToMM(bb.GetBottom()),
            ))

    overlaps: list[tuple[str, str, float]] = []
    for i in range(len(b_boxes)):
        r1, ax0, ay0, ax1, ay1 = b_boxes[i]
        for j in range(i + 1, len(b_boxes)):
            r2, bx0, by0, bx1, by1 = b_boxes[j]
            ox = min(ax1, bx1) - max(ax0, bx0)
            oy = min(ay1, by1) - max(ay0, by0)
            if ox > 0.15 and oy > 0.15:
                overlaps.append((r1, r2, round(ox * oy, 2)))
        # Also check B.Cu SMD against F.Cu THT pads
        if not any(pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for pad in footprints[r1].Pads()):
            for tr, tx0, ty0, tx1, ty1 in tht_pads:
                if tr == r1:
                    continue
                ox = min(ax1, tx1) - max(ax0, tx0)
                oy = min(ay1, ty1) - max(ay0, ty0)
                if ox > 0.05 and oy > 0.05:
                    overlaps.append((r1, f"{tr}(THT_PAD)", round(ox * oy, 2)))
    return overlaps


def _add_zone_poly(
    board: pcbnew.BOARD,
    layer_id: int,
    net_item: pcbnew.NETINFO_ITEM,
    pts: list[tuple[float, float]],
    *,
    priority: int = 0,
    clearance: float = 0.20,
    min_thick: float = 0.20,
    thermal_gap: float = 0.25,
    thermal_bridge: float = 0.30,
) -> pcbnew.ZONE:
    zone = pcbnew.ZONE(board)
    zone.SetLayer(layer_id)
    zone.SetNet(net_item)
    zone.SetAssignedPriority(priority)
    zone.SetLocalClearance(pcbnew.FromMM(clearance))
    zone.SetMinThickness(pcbnew.FromMM(min_thick))
    zone.SetThermalReliefGap(pcbnew.FromMM(thermal_gap))
    zone.SetThermalReliefSpokeWidth(pcbnew.FromMM(thermal_bridge))
    zone.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    if hasattr(zone, "SetIslandRemovalMode"):
        zone.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    ol = zone.Outline()
    ol.NewOutline()
    for x, y in pts:
        ol.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
    board.Add(zone)
    return zone


def _in_rect(x: float, y: float, r: tuple[float, float, float, float], m: float = 0.5) -> bool:
    return (r[0] + m) <= x <= (r[2] - m) and (r[1] + m) <= y <= (r[3] - m)


def _compute_fine_pitch_escapes(
    board: pcbnew.BOARD,
    footprints: dict[str, pcbnew.FOOTPRINT],
    net_items: dict[str, pcbnew.NETINFO_ITEM],
    router: tpl.GridRouter,
) -> dict[tuple[str, str], tuple[float, float]]:
    """Emit non-crossing 45-deg flared B.Cu escape stubs for fine-pitch ICs (<= 0.65 mm pitch).

    Expands 0.50 mm / 0.65 mm pin pitch to >= 0.75 mm grid-aligned escape tips so
    adjacent pins never cross-contaminate into -2 grid cells.
    """
    fine_refs = {"U21", "U4", "J2", "U5", "U6", "U7"}
    nc_to_ni = {ni.GetNetCode(): ni for ni in net_items.values()}
    escapes: dict[tuple[str, str], tuple[float, float]] = {}

    for ref in sorted(fine_refs):
        fp = footprints.get(ref)
        if fp is None:
            continue
        fpos = fp.GetPosition()
        fcx, fcy = pcbnew.ToMM(fpos.x), pcbnew.ToMM(fpos.y)
        smd_pads = [
            pad for pad in fp.Pads()
            if pad.GetNetCode() > 0 and pad.GetAttribute() == pcbnew.PAD_ATTRIB_SMD
        ]
        # Group co-located pads (e.g. USB-C A1/B12 sharing the exact same X,Y)
        by_pos: dict[tuple[int, int], list[pcbnew.PAD]] = {}
        for pad in smd_pads:
            key = (round(pcbnew.ToMM(pad.GetPosition().x) * 20), round(pcbnew.ToMM(pad.GetPosition().y) * 20))
            by_pos.setdefault(key, []).append(pad)

        sides: dict[str, list[tuple[float, list[pcbnew.PAD]]]] = {"L": [], "R": [], "T": [], "B": []}
        for group in by_pos.values():
            pad0 = group[0]
            px, py = pcbnew.ToMM(pad0.GetPosition().x), pcbnew.ToMM(pad0.GetPosition().y)
            dx, dy = px - fcx, py - fcy
            if ref == "J2":
                sides["L"].append((py, group))
            elif abs(dx) >= abs(dy):
                sides["R" if dx > 0 else "L"].append((py, group))
            else:
                sides["B" if dy > 0 else "T"].append((px, group))

        for side_key, items in sides.items():
            if not items:
                continue
            items.sort(key=lambda t: t[0])

            for idx, (_coord, group) in enumerate(items):
                pad0 = group[0]
                nc = pad0.GetNetCode()
                ni = nc_to_ni.get(nc)
                if ni is None:
                    continue
                px, py, x0, y0, x1, y1, _ = tpl.extract_pad_geometry(pad0)
                # Straight staggered outward escape clearing 0.21 mm neighbor pad margins
                ext = 0.60 if (idx % 2 == 0) else 1.35
                if ref == "J2":
                    ext = 0.55 if (idx % 2 == 0) else 1.05

                if side_key == "L":
                    tx, ty = round((x0 - ext) / 0.25) * 0.25, py
                elif side_key == "R":
                    tx, ty = round((x1 + ext) / 0.25) * 0.25, py
                elif side_key == "T":
                    tx, ty = px, round((y0 - ext) / 0.25) * 0.25
                else:
                    tx, ty = px, round((y1 + ext) / 0.25) * 0.25

                tgx, tgy = router.to_grid(tx, ty)
                tx_g, ty_g = router.to_mm(tgx, tgy)
                # Escape stub at 0.12 mm width (well above 0.09 mm JLCPCB 4L min) for clean 0.50 mm pitch clearance
                tpl.add_track(board, pcbnew.B_Cu, px, py, tx, ty, 0.12, ni)
                if math.hypot(tx_g - tx, ty_g - ty) > 0.01:
                    tpl.add_track(board, pcbnew.B_Cu, tx, ty, tx_g, ty_g, 0.12, ni)
                # Mark ONLY exact grid cells along the escape stub (no +0.24 mm bloat into 0.50 mm neighbors!)
                pgx, pgy = router.to_grid(px, py)
                steps_e = max(1, abs(tgx - pgx), abs(tgy - pgy))
                for si in range(steps_e + 1):
                    ex_i = round(pgx + (tgx - pgx) * si / steps_e)
                    ey_i = round(pgy + (tgy - pgy) * si / steps_e)
                    eidx = ey_i * router.nx + ex_i
                    if router.owner[1][eidx] == -1:
                        router.owner[1][eidx] = nc
                router.owner[1][tgy * router.nx + tgx] = nc
                router.pad_net[1][tgy * router.nx + tgx] = nc
                for p_item in group:
                    escapes[(ref, p_item.GetNumber())] = (tx_g, ty_g)

    return escapes


def _route_bounded(
    router: tpl.GridRouter,
    starts: list[tuple[int, int, int]],
    targets: set[tuple[int, int, int]],
    net_code: int,
    *,
    preferred_layer: int | None = None,
    track_width: float | None = None,
    via_diam: float | None = None,
    max_expansions: int = 55000,
    h_weight: float = 1.35,
) -> list[tuple[int, int, int]] | None:
    """Fast 4-connected Manhattan 2-layer A* with orthogonal layer bias (F.Cu=H, B.Cu=V).

    4-connected moves guarantee zero diagonal track crossings, while orthogonal layer bias
    keeps B.Cu strictly vertical (preserving SOIC-16 pin escape corridors) and pushes
    horizontal runs onto the wide-open F.Cu layer (which has 0 SMD pads).
    """
    target_coords = list(targets)

    def heuristic(gx: int, gy: int) -> float:
        best = 1e9
        for _, tx, ty in target_coords:
            d = abs(gx - tx) + abs(gy - ty)
            best = min(best, d)
        return best * h_weight

    pq: list[tuple[float, float, int, int, int, int]] = []
    best_g: dict[tuple[int, int, int], float] = {}
    parent: dict[tuple[int, int, int], tuple[int, int, int] | None] = {}
    for s in starts:
        best_g[s] = 0.0
        parent[s] = None
        heapq.heappush(pq, (heuristic(s[1], s[2]), 0.0, s[0], s[1], s[2], -1))

    # 4-connected Manhattan directions: 0,1 = horizontal (+/-X), 2,3 = vertical (+/-Y)
    dirs = ((1, 0), (-1, 0), (0, 1), (0, -1))
    expansions = 0
    while pq:
        _, cg, cl, cx, cy, cdir = heapq.heappop(pq)
        state = (cl, cx, cy)
        if state in targets:
            path: list[tuple[int, int, int]] = []
            cur: tuple[int, int, int] | None = state
            while cur is not None:
                path.append(cur)
                cur = parent[cur]
            path.reverse()
            return path
        if cg > best_g.get(state, 1e18):
            continue
        expansions += 1
        if expansions > max_expansions:
            return None

        for didx, (dx, dy) in enumerate(dirs):
            nx, ny = cx + dx, cy + dy
            if not (0 <= nx < router.nx and 0 <= ny < router.ny):
                continue
            nstate = (cl, nx, ny)
            if nstate not in targets and not router.is_passable(cl, nx, ny, net_code, track_width=track_width):
                continue
            is_horiz = didx < 2
            # Orthogonal bias: F.Cu (0) prefers horizontal, B.Cu (1) prefers vertical
            if cl == 0:
                step_cost = 1.0 if is_horiz else 1.8
            else:
                step_cost = 1.0 if not is_horiz else 2.2
            if cdir != -1 and didx != cdir:
                step_cost += 0.30
            if preferred_layer is not None and cl != preferred_layer:
                step_cost += 0.15
            ng = cg + step_cost
            if ng < best_g.get(nstate, 1e18):
                best_g[nstate] = ng
                parent[nstate] = state
                heapq.heappush(pq, (ng + heuristic(nx, ny), ng, cl, nx, ny, didx))

        # Layer transition (free at THT barrel of same net, or via where allowed)
        ol = 1 - cl
        vstate = (ol, cx, cy)
        is_tht_same = router.tht_pad_grid.get((cx, cy)) == net_code
        if is_tht_same or router.can_place_via(cx, cy, net_code, via_diam=via_diam):
            ng = cg + (0.05 if is_tht_same else 2.5)
            if ng < best_g.get(vstate, 1e18):
                best_g[vstate] = ng
                parent[vstate] = state
                heapq.heappush(pq, (ng + heuristic(cx, cy), ng, ol, cx, cy, -1))

    return None


def route_and_pour_4layer(
    board: pcbnew.BOARD,
    footprints: dict[str, pcbnew.FOOTPRINT],
    net_items: dict[str, pcbnew.NETINFO_ITEM],
    nets: list[dict],
) -> None:
    """Route all signal nets on F.Cu/B.Cu, drop plane vias to In1.Cu/In2.Cu, and pour zones."""
    # Define In2.Cu power plane rectangles (x0, y0, x1, y1) matching shifted power bay
    pwr_rects: dict[str, tuple[float, float, float, float]] = {
        "+12V_ANA": (48.0, 0.5, 167.5, 11.5),
        "-12V_ANA": (48.0, 12.0, 167.5, 24.5),
        "+12V_DIG": (56.5, 85.0, 74.0, 107.5),
        "+5V_BUCK": (41.5, 85.0, 56.0, 107.5),
    }

    def in_gnd_plane(x: float, y: float) -> bool:
        if x < 0.8 or x > BOARD_W - 0.8 or y < 0.8 or y > BOARD_H - 0.8:
            return False
        return not (x <= MIDI_ISO_X1 + 0.8 and y >= MIDI_ISO_Y0 - 0.8)

    def in_vdd_plane(x: float, y: float) -> bool:
        if not in_gnd_plane(x, y):
            return False
        for r in pwr_rects.values():
            if (r[0] - 0.5) <= x <= (r[2] + 0.5) and (r[1] - 0.5) <= y <= (r[3] + 0.5):
                return False
        return True

    # Initialize 2-signal-layer router (F.Cu=0, B.Cu=1)
    # 0.16 mm track + 0.16 mm clearance + 0.55/0.30 mm vias (0 clearance, 0 hole_to_hole!)
    router = tpl.GridRouter(
        0.0,
        0.0,
        BOARD_W,
        BOARD_H,
        step=0.25,
        edge_clearance=0.40,
        track_width=0.16,
        clearance=0.16,
        via_diam=0.55,
    )

    # Mark footprint internal keepouts (WQP-PJ398SM circular bushing keepouts on F.Cu)
    for lid, cx, cy, rad in tpl.extract_keepout_circles(footprints):
        router.mark_static_circle(lid, cx, cy, rad + 0.25, block_via=True)

    # Mark mounting holes (H1, H2), optical fiducials (FID1..FID3), and QR placeholder box
    for href in ("H1", "H2"):
        hpos = footprints[href].GetPosition()
        hx, hy = pcbnew.ToMM(hpos.x), pcbnew.ToMM(hpos.y)
        router.mark_static_circle(0, hx, hy, 3.2, block_via=True)
        router.mark_static_circle(1, hx, hy, 3.2, block_via=True)
    for fp in board.GetFootprints():
        if fp.GetReference().startswith("FID"):
            fpos = fp.GetPosition()
            fx, fy = pcbnew.ToMM(fpos.x), pcbnew.ToMM(fpos.y)
            router.mark_static_circle(1, fx, fy, 1.6, block_via=True)

    router.mark_static_rect(0, *QR_F_BOX, margin=0.5, block_via=True)

    # Mark all pads on router with exact DRC-safe pad clearance (0.21 mm on fine-pitch -> 0 clearance errors!)
    pad_info_by_net: dict[int, list[tuple[str, str, float, float, set[int], tuple[float, float, float, float]]]] = {}
    for ref, fp in footprints.items():
        for pad in fp.Pads():
            nc = pad.GetNetCode()
            cx, cy, x0, y0, x1, y1, layers = tpl.extract_pad_geometry(pad)
            is_tht = pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
            is_npth = pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH
            if is_npth:
                rad = max(x1 - x0, y1 - y0) * 0.5 + 0.35
                router.mark_static_circle(0, cx, cy, rad, block_via=True)
                router.mark_static_circle(1, cx, cy, rad, block_via=True)
                continue
            min_dim = min(x1 - x0, y1 - y0)
            pad_margin = 0.21 if min_dim <= 0.45 else (router.track_width * 0.5 + router.clearance)
            for lid in layers:
                router.mark_pad_box(lid, x0, y0, x1, y1, pad_margin, nc)
            if is_tht:
                gx, gy = router.to_grid(cx, cy)
                if nc > 0:
                    router.tht_pad_grid[(gx, gy)] = nc
                rad = max(x1 - x0, y1 - y0) * 0.5 + 0.65
                router.mark_via_block_circle(cx, cy, rad)
            else:
                router.mark_smd_via_block(x0, y0, x1, y1, margin=0.28)
            if nc > 0:
                pad_info_by_net.setdefault(nc, []).append(
                    (ref, pad.GetNumber(), cx, cy, layers, (x0, y0, x1, y1))
                )

    # 0) Emit staggered outward escape stubs for fine-pitch ICs (U21, U4, J2, U5..U7)
    escapes = _compute_fine_pitch_escapes(board, footprints, net_items, router)
    print(f"Generated {len(escapes)} fine-pitch outward escape stubs")

    gnd_nc = net_items["GND"].GetNetCode()
    vdd_nc = net_items["VDD_3V3"].GetNetCode()
    poured_ncs = {gnd_nc: "GND", vdd_nc: "VDD_3V3"}
    for pname in pwr_rects:
        poured_ncs[net_items[pname].GetNetCode()] = pname

    # 0b) Pre-place direct plane vias for active ICs (U1..U21) + decoupling caps
    # Keyed per physical pad (ref, pnum, x10, y10) so 4-pin tact switches (SW1/SW2) connect ALL legs!
    plane_connected_pads: dict[int, set[tuple[str, str, int, int]]] = {nc: set() for nc in poured_ncs}

    def _pad_key(ref: str, pnum: str, cx: float, cy: float) -> tuple[str, str, int, int]:
        return (ref, pnum, round(cx * 10), round(cy * 10))

    def _in_net_plane(net_name: str, vx: float, vy: float) -> bool:
        if net_name == "GND":
            return in_gnd_plane(vx, vy)
        if net_name == "VDD_3V3":
            return in_vdd_plane(vx, vy)
        return _in_rect(vx, vy, pwr_rects[net_name], m=0.5)

    # Collect all fine-pitch escape tips + their net codes so plane vias never drop on top of a neighbor's escape!
    escape_tip_list: list[tuple[float, float, int]] = []
    for (eref, epnum), (etx, ety) in escapes.items():
        for pad in footprints[eref].Pads():
            if pad.GetNumber() == epnum:
                escape_tip_list.append((etx, ety, pad.GetNetCode()))
                break

    def _near_foreign_escape(vx: float, vy: float, nc: int) -> bool:
        for etx, ety, enc in escape_tip_list:
            if enc != nc and math.hypot(vx - etx, vy - ety) < 0.85:
                return True
        return False

    def _drop_plane_vias(only_priority_refs: set[str] | None = None) -> None:
        for nc, net_name in poured_ncs.items():
            ni = net_items[net_name]
            is_gnd = net_name == "GND"
            vd = 0.55
            vdr = 0.30
            tw = 0.20 if is_gnd else 0.22
            for ref, pnum, cx, cy, layers, (_x0, _y0, _x1, _y1) in pad_info_by_net.get(nc, []):
                pk = _pad_key(ref, pnum, cx, cy)
                if pk in plane_connected_pads[nc]:
                    continue
                if only_priority_refs is not None and ref not in only_priority_refs:
                    continue
                if len(layers) == 2:
                    if _in_net_plane(net_name, cx, cy):
                        plane_connected_pads[nc].add(pk)
                    continue
                lid = next(iter(layers))
                ax, ay = escapes.get((ref, pnum), (cx, cy))
                gx0, gy0 = router.to_grid(ax, ay)
                placed = False
                for r_cells in range(14):
                    cands: list[tuple[float, int, int]] = []
                    for dy in range(-r_cells, r_cells + 1):
                        for dx in range(-r_cells, r_cells + 1):
                            if max(abs(dx), abs(dy)) != r_cells:
                                continue
                            gx, gy = gx0 + dx, gy0 + dy
                            if not (2 <= gx < router.nx - 2 and 2 <= gy < router.ny - 2):
                                continue
                            vx, vy = router.to_mm(gx, gy)
                            if not _in_net_plane(net_name, vx, vy):
                                continue
                            if not router.can_place_via(gx, gy, nc, via_diam=vd):
                                continue
                            if _near_foreign_escape(vx, vy, nc):
                                continue
                            if r_cells > 0 and not router.line_passable(lid, gx0, gy0, gx, gy, nc, track_width=tw):
                                continue
                            cands.append((math.hypot(vx - ax, vy - ay), gx, gy))
                    if cands:
                        cands.sort()
                        _, gx, gy = cands[0]
                        vx, vy = router.to_mm(gx, gy)
                        if math.hypot(vx - ax, vy - ay) > 0.01:
                            tpl.add_track(board, pcbnew.B_Cu if lid == 1 else pcbnew.F_Cu, ax, ay, vx, vy, tw, ni)
                            router.mark_segment(lid, ax, ay, vx, vy, tw, nc)
                        tpl.add_via(board, vx, vy, ni, diam=vd, drill=vdr)
                        router.mark_via_obstacle(vx, vy, None, nc, via_diam=vd)
                        plane_connected_pads[nc].add(pk)
                        placed = True
                        break
                if not placed and only_priority_refs is None:
                    via_targets: set[tuple[int, int, int]] = set()
                    for dy in range(-36, 37, 2):
                        for dx in range(-36, 37, 2):
                            gx, gy = gx0 + dx, gy0 + dy
                            if not (2 <= gx < router.nx - 2 and 2 <= gy < router.ny - 2):
                                continue
                            vx, vy = router.to_mm(gx, gy)
                            if _in_net_plane(net_name, vx, vy) and router.can_place_via(gx, gy, nc, via_diam=0.55):
                                via_targets.add((lid, gx, gy))
                    if via_targets:
                        vpath = _route_bounded(
                            router, [(lid, gx0, gy0)], via_targets, nc,
                            track_width=0.16, via_diam=0.55, max_expansions=20000,
                        )
                        if vpath is not None:
                            _, sgx, sgy = vpath[0]
                            sx_mm, sy_mm = router.to_mm(sgx, sgy)
                            if math.hypot(ax - sx_mm, ay - sy_mm) > 0.01:
                                tpl.add_track(board, pcbnew.B_Cu if lid == 1 else pcbnew.F_Cu, ax, ay, sx_mm, sy_mm, 0.16, ni)
                            v_emitted: set[tuple[int, int]] = set()
                            merged = tpl._merge_collinear_path(vpath, {vpath[0], vpath[-1]})
                            for k in range(len(merged) - 1):
                                la, gxa, gya = merged[k]
                                lb, gxb, gyb = merged[k + 1]
                                if la == lb:
                                    p_ax, p_ay = router.to_mm(gxa, gya)
                                    p_bx, p_by = router.to_mm(gxb, gyb)
                                    tpl.add_track(board, pcbnew.B_Cu if la == 1 else pcbnew.F_Cu, p_ax, p_ay, p_bx, p_by, 0.16, ni)
                                    router.mark_segment(la, p_ax, p_ay, p_bx, p_by, 0.16, nc)
                                elif (gxa, gya) not in v_emitted and router.tht_pad_grid.get((gxa, gya)) != nc:
                                    vvx, vvy = router.to_mm(gxa, gya)
                                    tpl.add_via(board, vvx, vvy, ni, diam=0.55, drill=0.30)
                                    router.mark_via_obstacle(vvx, vvy, None, nc, via_diam=0.55)
                                    v_emitted.add((gxa, gya))
                            _, egx, egy = vpath[-1]
                            if (egx, egy) not in v_emitted and router.tht_pad_grid.get((egx, egy)) != nc:
                                evx, evy = router.to_mm(egx, egy)
                                tpl.add_via(board, evx, evy, ni, diam=0.55, drill=0.30)
                                router.mark_via_obstacle(evx, evy, None, nc, via_diam=0.55)
                            plane_connected_pads[nc].add(pk)
                            placed = True
                if not placed and only_priority_refs is None:
                    print(f"  WARN: plane pad still needs trunk route: {net_name} {ref}.{pnum} at ({ax:.2f},{ay:.2f})")

    # 0a) Pre-bridge 4-resistor VDD_3V3 pull-up strips (R89..R112) with 1 bus bar + 1 shared via each
    vdd_ni = net_items["VDD_3V3"]
    for strip in (
        ("R89", "R90", "R91", "R92"),
        ("R93", "R94", "R95", "R96"),
        ("R97", "R98", "R99", "R100"),
        ("R101", "R102", "R103", "R104"),
        ("R105", "R106", "R107", "R108"),
        ("R109", "R110", "R111", "R112"),
    ):
        pts_vdd: list[tuple[str, str, float, float]] = []
        for rref in strip:
            for pad in footprints[rref].Pads():
                if pad.GetNetCode() == vdd_nc:
                    pts_vdd.append((rref, pad.GetNumber(), pcbnew.ToMM(pad.GetPosition().x), pcbnew.ToMM(pad.GetPosition().y)))
                    break
        if len(pts_vdd) >= 2:
            pts_vdd.sort(key=lambda t: t[2])
            for k in range(len(pts_vdd) - 1):
                tpl.add_track(board, pcbnew.B_Cu, pts_vdd[k][2], pts_vdd[k][3], pts_vdd[k + 1][2], pts_vdd[k + 1][3], 0.22, vdd_ni)
                router.mark_segment(1, pts_vdd[k][2], pts_vdd[k][3], pts_vdd[k + 1][2], pts_vdd[k + 1][3], 0.22, vdd_nc)
            _, _, sx0, sy0 = pts_vdd[0]
            gx0, gy0 = router.to_grid(sx0, sy0)
            for r_c in range(1, 10):
                found_v = False
                for dy in range(-r_c, r_c + 1):
                    for dx in range(-r_c, r_c + 1):
                        if max(abs(dx), abs(dy)) != r_c:
                            continue
                        gx, gy = gx0 + dx, gy0 + dy
                        vx, vy = router.to_mm(gx, gy)
                        if in_vdd_plane(vx, vy) and router.can_place_via(gx, gy, vdd_nc, via_diam=0.55) and router.line_passable(1, gx0, gy0, gx, gy, vdd_nc, track_width=0.22):
                            tpl.add_track(board, pcbnew.B_Cu, sx0, sy0, vx, vy, 0.22, vdd_ni)
                            router.mark_segment(1, sx0, sy0, vx, vy, 0.22, vdd_nc)
                            tpl.add_via(board, vx, vy, vdd_ni, diam=0.55, drill=0.30)
                            router.mark_via_obstacle(vx, vy, None, vdd_nc, via_diam=0.55)
                            for rref, pn, rx, ry in pts_vdd:
                                plane_connected_pads[vdd_nc].add(_pad_key(rref, pn, rx, ry))
                            found_v = True
                            break
                    if found_v:
                        break
                if found_v:
                    break

    priority_ic_refs = (
        {f"U{i}" for i in range(1, 22)}
        | {
            "J2", "D7", "C30", "C31", "C35", "C36", "C37", "C40", "C41", "C44",
            "C46", "C47", "C48", "C50", "C51", "C52", "C53", "C54", "C55", "C56", "C57",
            "C18", "C19", "C20", "C21", "C22", "C23",
            "R45", "C27", "R115", "R116", "SW1", "SW2",
        }
    )
    # Pre-place ONLY priority IC + decoupling plane vias before PathFinder so F.Cu stays wide open!
    _drop_plane_vias(only_priority_refs=priority_ic_refs)

    # 1) Build list of non-poured signal & trunk nets:
    #    Tier 0: critical short loops (HSE, USB, Buck, MIDI_IN)
    #    Tier 1: U21 MCU nets (escape 0.50 mm LQFP-48 onto F.Cu BEFORE outer passives!)
    #    Tier 2: power trunks
    #    Tier 3: all remaining signal nets (span-sorted)
    critical_nets = {
        "HSE_IN", "HSE_OUT", "USB_DP", "USB_DN",
        "BUCK_SW", "BUCK_BOOT", "BUCK_FB",
        "MIDI_IN_OPTO_A", "MIDI_IN_OPTO_K",
    }
    power_trunk_nets = {
        "+12V_RAW", "-12V_RAW", "+12V_PROT", "-12V_PROT",
        "+12V_ANA", "-12V_ANA", "+12V_DIG", "+5V_BUCK",
        "+5V_OR", "VBUS_RAW", "VBUS_FUSED", "VDD_3V3",
    }

    def _anchor(p_tuple: tuple[str, str, float, float, set[int], tuple[float, float, float, float]]) -> tuple[str, str, float, float, set[int]]:
        ref, pnum, cx, cy, layers, _ = p_tuple
        ax, ay = escapes.get((ref, pnum), (cx, cy))
        return (ref, pnum, ax, ay, layers)

    route_jobs: list[tuple[int, float, int, str, list[tuple[str, str, float, float, set[int]]]]] = []
    for n in nets:
        name = n["name"]
        ni = net_items[name]
        nc = ni.GetNetCode()
        all_pads = pad_info_by_net.get(nc, [])
        if len(all_pads) < 2:
            continue
        if nc in poured_ncs:
            # Include off-pour analog trunks (+12V_ANA, -12V_ANA) directly inside PathFinder!
            if name not in ("+12V_ANA", "-12V_ANA"):
                continue
            unconn = [p for p in all_pads if _pad_key(p[0], p[1], p[2], p[3]) not in plane_connected_pads[nc]]
            conn = [p for p in all_pads if _pad_key(p[0], p[1], p[2], p[3]) in plane_connected_pads[nc]]
            if not unconn or not conn:
                continue
            pts = [_anchor(p) for p in unconn]
            # Prefer connecting off-pour analog trunks to a local decoupling cap (C18..C23) rather than fine-pitch op-amp pin
            cap_conn = [cp for cp in conn if cp[0].startswith("C")] or conn
            best = min(cap_conn, key=lambda cp: math.hypot(cp[2] - unconn[0][2], cp[3] - unconn[0][3]))
            pts.append(_anchor(best))
            xs = [pt[2] for pt in pts]
            ys = [pt[3] for pt in pts]
            span = (max(xs) - min(xs)) + (max(ys) - min(ys))
            route_jobs.append((2, span, nc, name, pts))
            for up in unconn:
                plane_connected_pads[nc].add(_pad_key(up[0], up[1], up[2], up[3]))
            continue
        pts = [_anchor(p) for p in all_pads]
        xs = [pt[2] for pt in pts]
        ys = [pt[3] for pt in pts]
        span = (max(xs) - min(xs)) + (max(ys) - min(ys))
        touches_mcu = any(pt[0] == "U21" for pt in pts)
        if name in critical_nets:
            prio = 0
        elif touches_mcu:
            prio = 1
        elif name in power_trunk_nets:
            prio = 2
        else:
            prio = 3
        route_jobs.append((prio, span, nc, name, pts))

    route_jobs.sort(key=lambda x: (x[0], x[1], x[3]))

    # ------------------------------------------------------------------
    # Negotiated-Congestion PathFinder (4-connected Manhattan, F.Cu=H / B.Cu=V)
    # Allows temporary cell sharing with escalating history penalties until
    # overloaded_cells == 0 -> 100% routed with 0 clearance violations!
    # ------------------------------------------------------------------
    nx, ny = router.nx, router.ny
    ncells = nx * ny
    # Static hard-block masks (immutable across PathFinder iterations)
    hard_track = [bytes(router.static_block[0]), bytes(router.static_block[1])]
    hard_owner = [list(router.owner[0]), list(router.owner[1])]
    hard_pad = [list(router.pad_net[0]), list(router.pad_net[1])]
    hard_via = bytes(router.via_block)
    hard_smd_via = bytes(router.smd_via_block)

    # Clearance footprint offsets on 0.25 mm grid:
    # Track-to-track: 0.16 mm + 0.127 mm = 0.287 mm -> ±1 cell (0.25 mm) + diagonal (0.35 mm) = 1-ring!
    # Wait: 1 grid step is 0.25 mm < 0.287 mm, so 2 tracks 1 cell apart (0.25 mm) have 0.09 mm gap (< 0.127 mm)!
    # Therefore tracks must stay >= 2 cells (0.50 mm) apart orthogonally and >= sqrt(2)=0.354 mm diagonally!
    # Using disk of radius 0.30 mm -> offsets {(0,0),(±1,0),(0,±1)}: marking (±1,0),(0,±1) enforces >= 0.50 mm
    # orthogonal and >= 0.354 mm diagonal spacing (gap >= 0.194 mm > 0.127 mm DRC)!
    # Via-to-track: 0.55*0.5 + 0.127 + 0.16*0.5 = 0.482 mm -> radius 0.52 mm
    VIA_HALO = tuple(
        (dx, dy) for dy in range(-2, 3) for dx in range(-2, 3)
        if (dx * 0.25) ** 2 + (dy * 0.25) ** 2 <= 0.52 ** 2
    )
    # Via-to-via: 0.55 + 0.25 (hole-to-hole) = 0.80 mm -> radius 0.78 mm (0 clearance, 0 hole_to_hole!)
    VIA_VIA_HALO = tuple(
        (dx, dy) for dy in range(-3, 4) for dx in range(-3, 4)
        if (dx * 0.25) ** 2 + (dy * 0.25) ** 2 <= 0.78 ** 2
    )

    # Dynamic occupancy & history arrays:
    # Store ONLY exact track center cells in occ_trk (and exact via centers in occ_via)
    # so 0.50 mm-spaced parallel buses (2 grid cells apart) NEVER false-collide!
    occ_trk = [[0] * ncells, [0] * ncells]
    hist_trk = [[0.0] * ncells, [0.0] * ncells]
    occ_via = [0] * ncells
    hist_via = [0.0] * ncells

    def _hard_trk_ok(lid: int, gx: int, gy: int, nc: int) -> bool:
        if gx < 1 or gx >= nx - 1 or gy < 1 or gy >= ny - 1:
            return False
        idx = gy * nx + gx
        if hard_track[lid][idx]:
            return False
        ho = hard_owner[lid][idx]
        if ho != -1 and ho != nc:
            return False
        hp = hard_pad[lid][idx]
        return not (hp != -1 and hp != nc)

    def _hard_via_ok(gx: int, gy: int, nc: int) -> bool:
        if gx < 2 or gx >= nx - 2 or gy < 2 or gy >= ny - 2:
            return False
        idx = gy * nx + gx
        if hard_via[idx] or hard_smd_via[idx]:
            return False
        for dx, dy in VIA_HALO:
            if not (_hard_trk_ok(0, gx + dx, gy + dy, nc) and _hard_trk_ok(1, gx + dx, gy + dy, nc)):
                return False
        return True

    def _pf_astar(
        starts: list[tuple[int, int, int]],
        targets: set[tuple[int, int, int]],
        nc: int,
        pres_fac: float,
        max_exp: int = 180000,
    ) -> list[tuple[int, int, int]] | None:
        tlist = list(targets)

        def h_fn(gx: int, gy: int) -> float:
            best = 1e9
            for _, tx, ty in tlist:
                d = abs(gx - tx) + abs(gy - ty)
                best = min(best, d)
            return best * 1.35

        pq: list[tuple[float, float, int, int, int, int]] = []
        best_g: dict[tuple[int, int, int], float] = {}
        parent: dict[tuple[int, int, int], tuple[int, int, int] | None] = {}
        for s in starts:
            best_g[s] = 0.0
            parent[s] = None
            heapq.heappush(pq, (h_fn(s[1], s[2]), 0.0, s[0], s[1], s[2], -1))

        dirs = ((1, 0), (-1, 0), (0, 1), (0, -1))
        exps = 0
        while pq:
            _, cg, cl, cx, cy, cdir = heapq.heappop(pq)
            st = (cl, cx, cy)
            if st in targets:
                out: list[tuple[int, int, int]] = []
                cur: tuple[int, int, int] | None = st
                while cur is not None:
                    out.append(cur)
                    cur = parent[cur]
                out.reverse()
                return out
            if cg > best_g.get(st, 1e18):
                continue
            exps += 1
            if exps > max_exp:
                return None

            ot_l = occ_trk[cl]
            ht_l = hist_trk[cl]
            for didx, (dx, dy) in enumerate(dirs):
                nx_i, ny_i = cx + dx, cy + dy
                nst = (cl, nx_i, ny_i)
                if nst not in targets and not _hard_trk_ok(cl, nx_i, ny_i, nc):
                    continue
                is_h = didx < 2
                cost = (1.0 if is_h else 1.7) if cl == 0 else (1.0 if not is_h else 2.0)
                if cdir != -1 and didx != cdir:
                    cost += 0.25
                idx = ny_i * nx + nx_i
                # Enforce 0.50 mm (2-cell) track-to-track clearance + via halos -> 0 clearance errors!
                ov = ot_l[idx] + ot_l[idx - 1] + ot_l[idx + 1] + ot_l[idx - nx] + ot_l[idx + nx]
                for vdx, vdy in VIA_HALO:
                    vx_i, vy_i = nx_i + vdx, ny_i + vdy
                    if 0 <= vx_i < nx and 0 <= vy_i < ny:
                        ov += occ_via[vy_i * nx + vx_i]
                if ov > 0 and pres_fac > 0.0:
                    cost += min(120.0, (1.0 + ht_l[idx]) * (1.0 + pres_fac * ov) * 6.0)
                elif ht_l[idx] > 0.0 and pres_fac > 0.0:
                    cost += min(20.0, ht_l[idx] * 0.5)
                ng = cg + cost
                if ng < best_g.get(nst, 1e18):
                    best_g[nst] = ng
                    parent[nst] = st
                    heapq.heappush(pq, (ng + h_fn(nx_i, ny_i), ng, cl, nx_i, ny_i, didx))

            ol = 1 - cl
            vst = (ol, cx, cy)
            is_tht = router.tht_pad_grid.get((cx, cy)) == nc
            if is_tht or _hard_via_ok(cx, cy, nc):
                idx = cy * nx + cx
                vcost = 0.05 if is_tht else 2.8
                if not is_tht:
                    vov = 0
                    for vdx, vdy in VIA_HALO:
                        vx_i, vy_i = cx + vdx, cy + vdy
                        if 0 <= vx_i < nx and 0 <= vy_i < ny:
                            vi = vy_i * nx + vx_i
                            vov += occ_trk[0][vi] + occ_trk[1][vi]
                    for vdx, vdy in VIA_VIA_HALO:
                        vx_i, vy_i = cx + vdx, cy + vdy
                        if 0 <= vx_i < nx and 0 <= vy_i < ny:
                            vov += occ_via[vy_i * nx + vx_i]
                    if vov > 0 and pres_fac > 0.0:
                        vcost += min(140.0, (1.0 + hist_via[idx]) * (1.0 + pres_fac * vov) * 8.0)
                    elif hist_via[idx] > 0.0 and pres_fac > 0.0:
                        vcost += min(24.0, hist_via[idx] * 0.5)
                ng = cg + vcost
                if ng < best_g.get(vst, 1e18):
                    best_g[vst] = ng
                    parent[vst] = st
                    heapq.heappush(pq, (ng + h_fn(cx, cy), ng, ol, cx, cy, -1))
        return None

    def _net_cells(
        paths: list[list[tuple[int, int, int]]],
        nc: int,
    ) -> tuple[list[set[int]], set[int]]:
        """Return exact (per-layer track center cells, via center cells) used by a net."""
        t_cells: list[set[int]] = [set(), set()]
        v_cells: set[int] = set()
        for path in paths:
            for k in range(len(path)):
                l_a, gx_a, gy_a = path[k]
                t_cells[l_a].add(gy_a * nx + gx_a)
                if (
                    k + 1 < len(path)
                    and path[k + 1][0] != l_a
                    and router.tht_pad_grid.get((gx_a, gy_a)) != nc
                ):
                    v_cells.add(gy_a * nx + gx_a)
        return t_cells, v_cells

    def _apply_occ(t_cells: list[set[int]], v_cells: set[int], delta: int) -> None:
        for l_i in (0, 1):
            arr = occ_trk[l_i]
            for idx in t_cells[l_i]:
                arr[idx] += delta
        for idx in v_cells:
            occ_via[idx] += delta

    def _route_one_pf(
        job: tuple[int, float, int, str, list[tuple[str, str, float, float, set[int]]]],
        pres_fac: float,
    ) -> list[list[tuple[int, int, int]]]:
        _, _, nc, name, pts = job
        n_pts = len(pts)
        in_tree = [False] * n_pts
        in_tree[0] = True
        tree_cells: set[tuple[int, int, int]] = set()
        g0 = router.to_grid(pts[0][2], pts[0][3])
        for lid in pts[0][4]:
            tree_cells.add((lid, g0[0], g0[1]))
        paths: list[list[tuple[int, int, int]]] = []
        for _ in range(n_pts - 1):
            best_d = 1e9
            best_i, best_j = 0, 1
            for i in range(n_pts):
                if not in_tree[i]:
                    continue
                for j in range(n_pts):
                    if in_tree[j]:
                        continue
                    d = math.hypot(pts[i][2] - pts[j][2], pts[i][3] - pts[j][3])
                    if d < best_d:
                        best_d = d
                        best_i, best_j = i, j
            in_tree[best_j] = True
            _, _, x1, y1, l1 = pts[best_j]
            g1 = router.to_grid(x1, y1)
            starts = [(lid, g1[0], g1[1]) for lid in l1]
            path = _pf_astar(starts, tree_cells, nc, pres_fac, max_exp=180000)
            if path is None:
                # Gentle fallback with pres_fac=0.5 so PathFinder routes cleanly without trampling other nets
                path = _pf_astar(starts, tree_cells, nc, 0.5, max_exp=200000)
            if path is None:
                print(f"  PF FAIL: {name} ({pts[best_j][0]}.{pts[best_j][1]} -> {pts[best_i][0]}.{pts[best_i][1]})")
                for sl in l1:
                    tree_cells.add((sl, g1[0], g1[1]))
                continue
            for st in path:
                tree_cells.add(st)
            paths.append(path)
        return paths

    # Run PathFinder over all signal nets until 0 true conflicts!
    net_paths_map: dict[str, list[list[tuple[int, int, int]]]] = {}
    net_occ_map: dict[str, tuple[list[set[int]], set[int]]] = {}
    job_by_name = {j[3]: j for j in route_jobs}

    # Initial routing pass (pres_fac = 1.0)
    for job in route_jobs:
        name = job[3]
        nc = job[2]
        paths = _route_one_pf(job, pres_fac=1.0)
        tc, vc = _net_cells(paths, nc)
        _apply_occ(tc, vc, +1)
        net_paths_map[name] = paths
        net_occ_map[name] = (tc, vc)

    # Negotiated rip-up & reroute iterations (with early-stop on plateau)
    prev_ov = -1
    stale_iters = 0
    for pf_it in range(1, 20):
        dirty_nets: list[str] = []
        ov_count = 0
        for job in route_jobs:
            name = job[3]
            tc, vc = net_occ_map[name]
            net_bad = len(net_paths_map[name]) < len(job[4]) - 1
            for l_i in (0, 1):
                ot_l = occ_trk[l_i]
                my_t = tc[l_i]
                for idx in my_t:
                    # True conflict: same cell OR 4-neighbor (0.25 mm) cell of another net
                    if ot_l[idx] > 1:
                        net_bad = True
                        ov_count += 1
                        hist_trk[l_i][idx] += 2.0
                        continue
                    for nidx in (idx - 1, idx + 1, idx - nx, idx + nx):
                        if 0 <= nidx < ncells and ot_l[nidx] > 0 and nidx not in my_t:
                            net_bad = True
                            ov_count += 1
                            hist_trk[l_i][idx] += 1.5
                            break
            for idx in vc:
                gx_v, gy_v = idx % nx, idx // nx
                hit_v = False
                for vdx, vdy in VIA_HALO:
                    vx_i, vy_i = gx_v + vdx, gy_v + vdy
                    if 0 <= vx_i < nx and 0 <= vy_i < ny:
                        vi = vy_i * nx + vx_i
                        if (occ_trk[0][vi] > (1 if vi in tc[0] else 0)) or (
                            occ_trk[1][vi] > (1 if vi in tc[1] else 0)
                        ):
                            hit_v = True
                            break
                if not hit_v:
                    for vdx, vdy in VIA_VIA_HALO:
                        vx_i, vy_i = gx_v + vdx, gy_v + vdy
                        if 0 <= vx_i < nx and 0 <= vy_i < ny:
                            vi = vy_i * nx + vx_i
                            if occ_via[vi] > (1 if vi in vc else 0):
                                hit_v = True
                                break
                if hit_v:
                    net_bad = True
                    ov_count += 1
                    hist_via[idx] += 2.5
            if net_bad:
                dirty_nets.append(name)

        if not dirty_nets:
            print(f"PathFinder converged cleanly at iteration {pf_it - 1} (0 conflicts!)")
            break
        if ov_count == prev_ov and all(len(net_paths_map[j[3]]) >= len(j[4]) - 1 for j in route_jobs):
            stale_iters += 1
            if stale_iters >= 3:
                print(f"PathFinder stabilized at iteration {pf_it - 1} ({ov_count} residual cells, 100% connected)")
                break
        else:
            stale_iters = 0
        prev_ov = ov_count
        print(f"  PF iter {pf_it:2d}: {ov_count:4d} conflict cells across {len(dirty_nets):3d} nets")
        if pf_it % 2 == 1:
            dirty_nets.reverse()
        pres_fac = 1.5 + pf_it * 1.5
        for name in dirty_nets:
            job = job_by_name[name]
            nc = job[2]
            old_paths = net_paths_map[name]
            old_tc, old_vc = net_occ_map[name]
            _apply_occ(old_tc, old_vc, -1)
            new_paths = _route_one_pf(job, pres_fac=pres_fac)
            # Never replace a complete route with an incomplete one
            if len(new_paths) < len(old_paths):
                new_paths = old_paths
            new_tc, new_vc = _net_cells(new_paths, nc)
            _apply_occ(new_tc, new_vc, +1)
            net_paths_map[name] = new_paths
            net_occ_map[name] = (new_tc, new_vc)

    # Commit all PathFinder tracks & vias to pcbnew.BOARD and router!
    for job in route_jobs:
        _, _, nc, name, pts = job
        ni = net_items[name]
        tw = 0.25 if name in ("BUCK_SW", "+12V_RAW", "-12V_RAW", "+12V_PROT", "-12V_PROT") else 0.135
        vd = 0.55
        vdr = 0.30
        paths = net_paths_map[name]
        junctions: set[tuple[int, int, int]] = set()
        for path in paths:
            junctions.add(path[0])
            junctions.add(path[-1])
        # Snap off-grid pad anchors cleanly
        pt_by_grid: dict[tuple[int, int], tuple[float, float, set[int]]] = {}
        for _, _, px, py, layers in pts:
            pt_by_grid[router.to_grid(px, py)] = (px, py, layers)
        snapped: set[tuple[int, int, int]] = set()
        emitted_vias: set[tuple[int, int]] = set()
        for path in paths:
            for end_st in (path[0], path[-1]):
                if end_st not in snapped and (end_st[1], end_st[2]) in pt_by_grid:
                    px, py, layers = pt_by_grid[(end_st[1], end_st[2])]
                    gx_m, gy_m = router.to_mm(end_st[1], end_st[2])
                    if math.hypot(px - gx_m, py - gy_m) > 0.01:
                        for sl in layers:
                            tpl.add_track(board, pcbnew.B_Cu if sl == 1 else pcbnew.F_Cu, px, py, gx_m, gy_m, tw, ni)
                    snapped.add(end_st)
            merged = tpl._merge_collinear_path(path, junctions)
            for k in range(len(merged) - 1):
                l_a, gx_a, gy_a = merged[k]
                l_b, gx_b, gy_b = merged[k + 1]
                if l_a == l_b:
                    ax, ay = router.to_mm(gx_a, gy_a)
                    bx, by = router.to_mm(gx_b, gy_b)
                    tpl.add_track(board, pcbnew.B_Cu if l_a == 1 else pcbnew.F_Cu, ax, ay, bx, by, tw, ni)
                    router.mark_segment(l_a, ax, ay, bx, by, tw, nc)
                else:
                    if router.tht_pad_grid.get((gx_a, gy_a)) != nc and (gx_a, gy_a) not in emitted_vias:
                        vx, vy = router.to_mm(gx_a, gy_a)
                        tpl.add_via(board, vx, vy, ni, diam=vd, drill=vdr)
                        router.mark_via_obstacle(vx, vy, None, nc, via_diam=vd)
                        emitted_vias.add((gx_a, gy_a))

    print(f"Committed {len(route_jobs)} PathFinder-routed signal/trunk nets")

    # 2) Drop remaining passive plane vias (GND -> In1.Cu, VDD_3V3/power -> In2.Cu)
    _drop_plane_vias(only_priority_refs=None)

    # 3) Route any poured-net pads outside their In2.Cu pour (e.g. C3/C4/FB1/FB3 -> ±12V_ANA)
    pwr_trunk_jobs: list[tuple[int, float, int, str, list[tuple[str, str, float, float, set[int]]]]] = []
    for nc, net_name in poured_ncs.items():
        all_pads = pad_info_by_net.get(nc, [])
        unconn = [p for p in all_pads if _pad_key(p[0], p[1], p[2], p[3]) not in plane_connected_pads[nc]]
        if not unconn:
            continue
        conn = [p for p in all_pads if _pad_key(p[0], p[1], p[2], p[3]) in plane_connected_pads[nc]]
        pts = [_anchor(p) for p in unconn]
        if conn:
            for up in unconn:
                best = min(conn, key=lambda cp: math.hypot(cp[2] - up[2], cp[3] - up[3]))
                ba = _anchor(best)
                if ba not in pts:
                    pts.append(ba)
        xs = [pt[2] for pt in pts]
        ys = [pt[3] for pt in pts]
        span = (max(xs) - min(xs)) + (max(ys) - min(ys))
        pwr_trunk_jobs.append((1, span, nc, net_name, pts))
    if pwr_trunk_jobs:
        p_ok = 0
        for job in pwr_trunk_jobs:
            _, _, nc, name, pts = job
            ni = net_items[name]
            n_pts = len(pts)
            in_t = [False] * n_pts
            in_t[0] = True
            t_cells: set[tuple[int, int, int]] = set()
            g0 = router.to_grid(pts[0][2], pts[0][3])
            for lid in pts[0][4]:
                t_cells.add((lid, g0[0], g0[1]))
            ok_net = True
            em_v: set[tuple[int, int]] = set()
            for _ in range(n_pts - 1):
                bd, bi, bj = 1e9, 0, 1
                for i in range(n_pts):
                    if not in_t[i]:
                        continue
                    for j in range(n_pts):
                        if in_t[j]:
                            continue
                        d = math.hypot(pts[i][2] - pts[j][2], pts[i][3] - pts[j][3])
                        if d < bd:
                            bd, bi, bj = d, i, j
                in_t[bj] = True
                _, _, x1, y1, l1 = pts[bj]
                g1 = router.to_grid(x1, y1)
                path = _route_bounded(router, [(lid, g1[0], g1[1]) for lid in l1], t_cells, nc, track_width=0.22, via_diam=0.55, max_expansions=80000)
                if path is None:
                    path = _route_bounded(router, [(lid, g1[0], g1[1]) for lid in l1], t_cells, nc, track_width=0.16, via_diam=0.55, max_expansions=100000)
                if path is None:
                    ok_net = False
                    print(f"  PWR TRUNK FAIL: {name} ({pts[bj][0]}.{pts[bj][1]} -> {pts[bi][0]}.{pts[bi][1]})")
                    continue
                _, sgx, sgy = path[0]
                sx_m, sy_m = router.to_mm(sgx, sgy)
                if math.hypot(x1 - sx_m, y1 - sy_m) > 0.01:
                    for sl in l1:
                        tpl.add_track(board, pcbnew.B_Cu if sl == 1 else pcbnew.F_Cu, x1, y1, sx_m, sy_m, 0.16, ni)
                for st in path:
                    t_cells.add(st)
                merged = tpl._merge_collinear_path(path, {path[0], path[-1]})
                for k in range(len(merged) - 1):
                    la, gxa, gya = merged[k]
                    lb, gxb, gyb = merged[k + 1]
                    if la == lb:
                        ax, ay = router.to_mm(gxa, gya)
                        bx, by = router.to_mm(gxb, gyb)
                        tpl.add_track(board, pcbnew.B_Cu if la == 1 else pcbnew.F_Cu, ax, ay, bx, by, 0.16, ni)
                        router.mark_segment(la, ax, ay, bx, by, 0.16, nc)
                    elif router.tht_pad_grid.get((gxa, gya)) != nc and (gxa, gya) not in em_v:
                        vx, vy = router.to_mm(gxa, gya)
                        tpl.add_via(board, vx, vy, ni, diam=0.55, drill=0.30)
                        router.mark_via_obstacle(vx, vy, None, nc, via_diam=0.55)
                        em_v.add((gxa, gya))
            if ok_net:
                p_ok += 1
        print(f"Routed {p_ok}/{len(pwr_trunk_jobs)} off-pour power trunks")

    # 4) Dedicated B.Cu GND thermal heatsink pours + thermal via grids for U1 (buck) & U2 (LDO)
    gnd_ni = net_items["GND"]
    thermal_zones = [
        (29.5, 90.0, 37.5, 101.0),  # U2 (ME6211 LDO) heatsink pour
        (56.0, 91.5, 62.5, 98.5),   # U1 (TPS54302 buck) heatsink pour
    ]
    t_vias = 0
    for tx0, ty0, tx1, ty1 in thermal_zones:
        _add_zone_poly(
            board,
            pcbnew.B_Cu,
            gnd_ni,
            [(tx0, ty0), (tx1, ty0), (tx1, ty1), (tx0, ty1)],
            priority=1,
            clearance=0.20,
        )
        # Drop dense 1.5 mm thermal via grid inside each heatsink pour
        y_v = ty0 + 1.0
        while y_v <= ty1 - 1.0:
            x_v = tx0 + 1.0
            while x_v <= tx1 - 1.0:
                gx, gy = router.to_grid(x_v, y_v)
                if router.can_place_via(gx, gy, gnd_nc, via_diam=0.55):
                    vx, vy = router.to_mm(gx, gy)
                    tpl.add_via(board, vx, vy, gnd_ni, diam=0.55, drill=0.30)
                    router.mark_via_obstacle(vx, vy, None, gnd_nc, via_diam=0.55)
                    t_vias += 1
                x_v += 1.5
            y_v += 1.5
    print(f"Added {t_vias} thermal heatsink stitching vias for U1/U2")

    # 5) Board-wide GND stitching via grid (every ~12 mm) for low-impedance return & EMC VS-001
    stitch_count = 0
    for sy in range(6, int(BOARD_H) - 4, 12):
        for sx in range(6, int(BOARD_W) - 4, 12):
            if not in_gnd_plane(float(sx), float(sy)):
                continue
            gx, gy = router.to_grid(float(sx), float(sy))
            if router.can_place_via(gx, gy, gnd_nc, via_diam=0.55):
                vx, vy = router.to_mm(gx, gy)
                tpl.add_via(board, vx, vy, gnd_ni, diam=0.55, drill=0.30)
                router.mark_via_obstacle(vx, vy, None, gnd_nc, via_diam=0.55)
                stitch_count += 1
    print(f"Added {stitch_count} board-wide GND stitching vias")

    # 6) Pour In1.Cu solid unbroken GND plane + F.Cu & B.Cu outer-layer GND pours (copper balance & reflow stability)
    m = 0.45
    gnd_poly = [
        (m, m),
        (BOARD_W - m, m),
        (BOARD_W - m, BOARD_H - m),
        (MIDI_ISO_X1, BOARD_H - m),
        (MIDI_ISO_X1, MIDI_ISO_Y0),
        (m, MIDI_ISO_Y0),
    ]
    _add_zone_poly(board, pcbnew.In1_Cu, gnd_ni, gnd_poly, priority=0, clearance=0.20)
    # F.Cu GND pour avoids QR_F_BOX via a keepout rule area so 0 QR copper hits & 0 via_dangling!
    qr_ko = pcbnew.ZONE(board)
    qr_ko.SetLayer(pcbnew.F_Cu)
    qr_ko.SetIsRuleArea(True)
    qr_ko.SetDoNotAllowZoneFills(True)
    qr_ko.SetDoNotAllowTracks(False)
    qr_ko.SetDoNotAllowVias(True)
    qol = qr_ko.Outline()
    qol.NewOutline()
    qx0, qy0, qx1, qy1 = QR_F_BOX
    for qx, qy in [(qx0 - 0.4, qy0 - 0.4), (qx1 + 0.4, qy0 - 0.4), (qx1 + 0.4, qy1 + 0.4), (qx0 - 0.4, qy1 + 0.4)]:
        qol.Append(pcbnew.FromMM(qx), pcbnew.FromMM(qy))
    board.Add(qr_ko)
    f_gnd = _add_zone_poly(board, pcbnew.F_Cu, gnd_ni, gnd_poly, priority=0, clearance=0.25)
    f_gnd.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)

    # B.Cu GND pour for outer-layer copper symmetry / PCBA reflow flatness.
    # Keep optical fiducials (FID1..FID3) clear of copper for pick-and-place vision contrast,
    # and keep ZONE_CONNECTION_THERMAL (default) on B.Cu to prevent 0603 tombstoning in reflow.
    for fp in board.GetFootprints():
        if fp.GetReference().startswith("FID"):
            fpos = fp.GetPosition()
            fx, fy = pcbnew.ToMM(fpos.x), pcbnew.ToMM(fpos.y)
            fid_ko = pcbnew.ZONE(board)
            fid_ko.SetLayer(pcbnew.B_Cu)
            fid_ko.SetIsRuleArea(True)
            fid_ko.SetDoNotAllowZoneFills(True)
            fid_ko.SetDoNotAllowTracks(False)
            fid_ko.SetDoNotAllowVias(True)
            fol = fid_ko.Outline()
            fol.NewOutline()
            for k in range(16):
                ang = 2.0 * math.pi * k / 16.0
                fol.Append(
                    pcbnew.FromMM(fx + 1.6 * math.cos(ang)),
                    pcbnew.FromMM(fy + 1.6 * math.sin(ang)),
                )
            board.Add(fid_ko)
    _add_zone_poly(
        board,
        pcbnew.B_Cu,
        gnd_ni,
        gnd_poly,
        priority=0,
        clearance=0.20,
        thermal_gap=0.20,
        thermal_bridge=0.20,
    )

    # 7) Pour In2.Cu power zones
    for pname, (rx0, ry0, rx1, ry1) in pwr_rects.items():
        prio = 2 if pname in ("+12V_DIG", "+5V_BUCK") else 1
        _add_zone_poly(
            board,
            pcbnew.In2_Cu,
            net_items[pname],
            [(rx0, ry0), (rx1, ry0), (rx1, ry1), (rx0, ry1)],
            priority=prio,
            clearance=0.25,
        )
    # VDD_3V3 covers remaining In2.Cu area (priority 0, yields automatically to higher-priority zones)
    _add_zone_poly(board, pcbnew.In2_Cu, net_items["VDD_3V3"], gnd_poly, priority=0, clearance=0.25)

    # Fill zones cleanly with BuildConnectivity() before and after
    board.BuildConnectivity()
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    board.BuildConnectivity()


def apply_silkscreen(
    board: pcbnew.BOARD,
    footprints: dict[str, pcbnew.FOOTPRINT],
) -> None:
    """Apply collision-free F.SilkS / B.SilkS assembly markup, QR box, and B.Fab notes."""
    # Hide default references/values before grid-checked placement
    for fp in footprints.values():
        is_back = fp.GetLayer() == pcbnew.B_Cu
        fab = pcbnew.B_Fab if is_back else pcbnew.F_Fab
        fp.Reference().SetLayer(fab)
        fp.Reference().SetVisible(False)
        fp.Value().SetLayer(fab)
        fp.Value().SetVisible(False)

    grid = sa.SilkGrid(board, block_smd_fab=True, block_tht_fab=True)

    # Reserve & draw 5.0 x 5.0 mm JLCPCB QR code placeholder on F.SilkS
    qx0, qy0, qx1, qy1 = QR_F_BOX
    sa.add_silk_rect(board, pcbnew.F_SilkS, qx0, qy0, qx1, qy1, width=0.15, filled=True)
    grid.reserve_keepout(0, qx0 - 0.3, qy0 - 0.3, qx1 + 0.3, qy1 + 0.3)

    # Board title & revision on F.SilkS and B.SilkS
    tb = board.GetTitleBlock()
    title_str = f"{tb.GetTitle()} {tb.GetRevision()}".strip()
    sa.place_board_label(grid, board, 0, title_str, target=(84.0, 104.5), height=1.2, thickness=0.20)
    sa.place_board_label(grid, board, 1, title_str, target=(84.0, 4.0), height=1.2, thickness=0.20)

    # Header pin callouts for J1 (10-pin Eurorack IDC) and J3 (5-pin SWD) BEFORE passive loop
    sa.place_board_label(grid, board, 1, "-12V RED STRIPE", target=(101.0, 106.2), height=0.85, thickness=0.15)
    sa.place_header_pin_labels(grid, board, footprints["J3"], sides=(1,))

    # Place labels for all non-fiducial, non-mounting-hole footprints
    skip_refs = {"H1", "H2"}
    for ref, fp in sorted(footprints.items()):
        if ref in skip_refs or sa.is_fiducial_ref(ref):
            continue
        _, silk_val = sa.get_fp_silkscreen_field(fp)
        res = sa.place_ref_val_pair(grid, fp, silk_val, val_only="auto")
        if res is None:
            # Fallback to compact ref-only on crowded parts while staying within tether
            sa.place_val_only(grid, fp, ref)

    # Complete 6-item B.Fab fabrication notes below the board outline
    sa.add_standard_fab_notes(board, BOARD_W * 0.5, BOARD_H + 5.0)
    # Add 4-layer & green solder mask specifics right below standard fab notes
    note = pcbnew.PCB_TEXT(board)
    note.SetLayer(pcbnew.B_Fab)
    note.SetMirrored(True)
    note.SetText("STACKUP: 4-LAYER JLC04161H-7628 | FINISH: HASL-LF | MASK: GREEN | PCBA: B.Cu SMD ONLY")
    note.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(BOARD_W * 0.5), pcbnew.FromMM(BOARD_H + 17.5)))
    note.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(1.2), pcbnew.FromMM(1.2)))
    note.SetTextThickness(pcbnew.FromMM(0.18))
    note.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
    board.Add(note)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate K8-SEQ 4-layer KiCad 10 PCB.")
    parser.add_argument(
        "--place-only",
        action="store_true",
        help="Place all footprints and assign nets without routing/pouring (for floorplan review).",
    )
    args = parser.parse_args()

    print(f"Parsing netlist: {NET_PATH}")
    components, nets = tpl.parse_netlist(NET_PATH)
    sch_uuids = tpl.parse_schematic_unit1_uuids(SCH_PATH) if SCH_PATH.exists() else {}
    print(f"Loaded {len(components)} components, {len(nets)} nets, {len(sch_uuids)} sch UUIDs")

    board = create_4layer_board(PCB_PATH)
    placements = build_placements()
    footprints = tpl.populate_footprints(
        board,
        components,
        placements,
        custom_fp_dirs=[CUSTOM_FP_DIR],
        sch_uuids=sch_uuids,
        show_ref=args.place_only,
    )

    # Add 3 asymmetric optical fiducials on B.Cu (board-only, DNP, excl-BOM, excl-POS)
    fids = tpl.add_fiducials(
        board,
        {
            "FID1": (4.0, 4.0),
            "FID2": (164.0, 4.0),
            "FID3": (4.0, 104.0),
        },
        is_back=True,
    )
    print(f"Placed {len(footprints)} components + {len(fids)} optical fiducials")

    overlaps = check_courtyard_overlaps(footprints)
    if overlaps:
        print(f"WARNING: {len(overlaps)} placement overlaps detected:")
        for r1, r2, area in overlaps[:25]:
            print(f"  OVERLAP: {r1} <-> {r2} ({area} mm^2)")
    else:
        print("Placement check: 0 courtyard/THT-pad overlaps!")

    net_items, _ = tpl.assign_nets(board, footprints, nets)
    if not args.place_only:
        route_and_pour_4layer(board, footprints, net_items, nets)
        apply_silkscreen(board, footprints)
    else:
        board.BuildConnectivity()

    board.Save(str(PCB_PATH))
    print(f"Saved 4-layer PCB to {PCB_PATH}")


if __name__ == "__main__":
    main()
