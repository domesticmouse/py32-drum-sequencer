#!/usr/bin/env python3
"""K8-SEQ 34 HP Eurorack Techno Drum Sequencer — SKiDL Circuit Definition.

Generates the KiCad 10 netlist (`k8_seq.net`), XML BOM (`k8_seq_bom.xml`),
grouped JLCPCB Economic PCBA BOM (`jlcpcb_bom.csv`, B.Cu SMD only), and
grouped Tayda Electronics THT hand-assembly BOM (`tayda_tht_bom.csv`).

Locked specifications:
- docs/research/bom-lock-and-footprints.md
- GitHub issues #5–#14 (domesticmouse/py32-drum-sequencer)
"""

from __future__ import annotations

import builtins
import csv
import os
import re
from pathlib import Path

# Pin CWD and configure KiCad 10 paths BEFORE importing skidl.
SCRIPT_DIR = Path(__file__).resolve().parent
os.chdir(SCRIPT_DIR)
os.environ.setdefault("XDG_DATA_HOME", "/tmp/xdg_data")
os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl_config")

_KICAD_SYM = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols"
_KICAD_FP = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
if os.path.isdir(_KICAD_SYM):
    os.environ.setdefault("KICAD_SYMBOL_DIR", _KICAD_SYM)
    for _ver in (6, 7, 8, 9, 10):
        os.environ.setdefault(f"KICAD{_ver}_SYMBOL_DIR", _KICAD_SYM)
if os.path.isdir(_KICAD_FP):
    os.environ.setdefault("KICAD10_FOOTPRINT_DIR", _KICAD_FP)

from skidl import (
    ERC,
    KICAD,
    NETLIST,
    POWER,
    TEMPLATE,
    Net,
    Part,
    Pin,
    SkidlPart,
    erc_assert,
    footprint_search_paths,
    generate_netlist,
    generate_xml,
    subcircuit,
)

footprint_search_paths[KICAD].append(str(SCRIPT_DIR / "K8_SEQ.pretty"))

# ---------------------------------------------------------------------------
# Component Templates (JLCPCB Basic / Extended SMD & Tayda THT)
# ---------------------------------------------------------------------------

FP_R0603 = "Resistor_SMD:R_0603_1608Metric"
FP_C0603 = "Capacitor_SMD:C_0603_1608Metric"
FP_C0805 = "Capacitor_SMD:C_0805_2012Metric"


def _smd_res_tpl(value: str, lcsc: str, mpn: str, jlc_class: str = "Basic") -> Part:
    p = Part("Device", "R", value=value, dest=TEMPLATE, footprint=FP_R0603)
    p.fields["LCSC"] = lcsc
    p.fields["MPN"] = mpn
    p.fields["JLCPCB_Class"] = jlc_class
    return p


def _smd_cap_tpl(
    value: str,
    lcsc: str,
    mpn: str,
    footprint: str = FP_C0603,
    jlc_class: str = "Basic",
) -> Part:
    p = Part("Device", "C", value=value, dest=TEMPLATE, footprint=footprint)
    p.fields["LCSC"] = lcsc
    p.fields["MPN"] = mpn
    p.fields["JLCPCB_Class"] = jlc_class
    return p


# Verified JLCPCB Basic 0603 Resistors (100% Basic, high live stock)
R_10R = _smd_res_tpl("10R", "C22859", "0603WAF100JT5E")
R_33R = _smd_res_tpl("33R", "C23140", "0603WAF330JT5E")
R_220R = _smd_res_tpl("220R", "C22962", "0603WAF2200T5E")
R_300R = _smd_res_tpl("300R", "C23025", "0603WAF3000T5E")
R_1K = _smd_res_tpl("1K", "C21190", "0603WAF1001T5E")
R_1K5 = _smd_res_tpl("1K5", "C22843", "0603WAF1501T5E")
R_2K2 = _smd_res_tpl("2K2", "C4190", "0603WAF2201T5E")
R_4K7 = _smd_res_tpl("4K7", "C23162", "0603WAF4701T5E")
R_5K1 = _smd_res_tpl("5K1", "C23186", "0603WAF5101T5E")
R_10K = _smd_res_tpl("10K", "C25804", "0603WAF1002T5E")
R_22K = _smd_res_tpl("22K", "C31850", "0603WAF2202T5E")
R_39K = _smd_res_tpl("39K", "C23153", "0603WAF3902T5E")
R_68K = _smd_res_tpl("68K", "C23231", "0603WAF6802T5E")
R_75K = _smd_res_tpl("75K", "C23242", "0603WAF7502T5E")
R_100K = _smd_res_tpl("100K", "C25803", "0603WAF1003T5E")
R_1M = _smd_res_tpl("1M", "C22935", "0603WAF1004T5E")

# Verified JLCPCB Basic MLCC Capacitors
C_33P = _smd_cap_tpl("33pF", "C1663", "CL10C330JB8NNNC", FP_C0603)
C_1N = _smd_cap_tpl("1nF", "C1588", "CL10B102KB8NNNC", FP_C0603)
C_10N = _smd_cap_tpl("10nF", "C57112", "0603B103K500NT", FP_C0603)
C_100N = _smd_cap_tpl("100nF", "C14663", "CC0603KRX7R9BB104", FP_C0603)
C_1U = _smd_cap_tpl("1uF", "C15849", "CL10A105KB8NNNC", FP_C0603)
C_10U = _smd_cap_tpl("10uF", "C15850", "CL21A106KAYNNNE", FP_C0805)
C_22U = _smd_cap_tpl("22uF", "C45783", "CL21A226MAQNNNE", FP_C0805)

# Reusable SMD Discretes & Magnetics
D_1N5819 = Part(
    "Device",
    "D_Schottky",
    value="1N5819WS",
    dest=TEMPLATE,
    footprint="Diode_SMD:D_SOD-323",
)
D_1N5819.fields["LCSC"] = "C191023"
D_1N5819.fields["MPN"] = "1N5819WS"
D_1N5819.fields["JLCPCB_Class"] = "Basic"

D_BAT54S = Part(
    "Diode",
    "BAT54S",
    value="BAT54S",
    dest=TEMPLATE,
    footprint="Package_TO_SOT_SMD:SOT-23",
)
D_BAT54S.fields["LCSC"] = "C408389"
D_BAT54S.fields["MPN"] = "BAT54S"
D_BAT54S.fields["JLCPCB_Class"] = "Extended"

FB_120R = Part(
    "Device",
    "FerriteBead",
    value="BLM18PG121SN1D",
    dest=TEMPLATE,
    footprint="Inductor_SMD:L_0603_1608Metric",
)
FB_120R.fields["LCSC"] = "C14709"
FB_120R.fields["MPN"] = "BLM18PG121SN1D"
FB_120R.fields["JLCPCB_Class"] = "Basic"

Q_3904 = Part(
    "Transistor_BJT",
    "MMBT3904",
    value="MMBT3904",
    dest=TEMPLATE,
    footprint="Package_TO_SOT_SMD:SOT-23",
)
Q_3904.fields["LCSC"] = "C20526"
Q_3904.fields["MPN"] = "MMBT3904"
Q_3904.fields["JLCPCB_Class"] = "Basic"

# Reusable Tayda THT Controls & Connectors
JACK_MONO = Part(
    "Connector_Audio",
    "AudioJack2_SwitchT",
    value="WQP-PJ398SM",
    dest=TEMPLATE,
    footprint="Connector_Audio:Jack_3.5mm_QingPu_WQP-PJ398SM_Vertical_CircularHoles",
)
JACK_MONO.fields["Tayda_SKU"] = "A-7896"
JACK_MONO.fields["MPN"] = "WQP518MA"
JACK_MONO.fields["JLCPCB_Class"] = "Manual THT"

JACK_TRS = Part(
    "Connector_Audio",
    "AudioJack3_SwitchTR",
    value="WQP419GR",
    dest=TEMPLATE,
    footprint="K8_SEQ:K8_Jack_3.5mm_QingPu_WQP419GR_Vertical",
)
JACK_TRS.fields["Tayda_SKU"] = "A-7897"
JACK_TRS.fields["MPN"] = "WQP419GR"
JACK_TRS.fields["JLCPCB_Class"] = "Manual THT"

TACT_THT = Part(
    "Switch",
    "SW_Push",
    value="TACT_6x6_9.5mm",
    dest=TEMPLATE,
    footprint="Button_Switch_THT:SW_PUSH_6mm",
)
TACT_THT.fields["Tayda_SKU"] = "A-5146"
TACT_THT.fields["MPN"] = "A-5146"
TACT_THT.fields["JLCPCB_Class"] = "Manual THT"

LED_BICOLOR = Part(
    "Device",
    "LED",
    value="A-1076_RG",
    dest=TEMPLATE,
    footprint="LED_THT:LED_D3.0mm",
)
LED_BICOLOR.fields["Tayda_SKU"] = "A-1076"
LED_BICOLOR.fields["MPN"] = "3ARG4HWC"
LED_BICOLOR.fields["JLCPCB_Class"] = "Manual THT"
LED_BICOLOR.fields["Notes"] = "2-pin anti-parallel Red/Green bi-color LED"

POT_10K = Part(
    "Device",
    "R_Potentiometer",
    value="10K_B",
    dest=TEMPLATE,
    footprint="Potentiometer_THT:Potentiometer_Alpha_RD901F-40-00D_Single_Vertical_CircularHoles",
)
POT_10K.fields["Tayda_SKU"] = "A-5589"
POT_10K.fields["MPN"] = "RD901F-40-15F-B10K"
POT_10K.fields["JLCPCB_Class"] = "Manual THT"


def make_py32f040(tag: str = "u_mcu") -> Part:
    """Create the PY32F040C1BT6 (LQFP-48) MCU using datasheet-verified pin numbers."""
    pin_defs: list[tuple[int, str, object]] = [
        (1, "PF9", Pin.types.BIDIR),
        (2, "PC13", Pin.types.BIDIR),
        (3, "PC14", Pin.types.BIDIR),
        (4, "PC15", Pin.types.BIDIR),
        (5, "PF0_OSC_IN", Pin.types.BIDIR),
        (6, "PF1_OSC_OUT", Pin.types.BIDIR),
        (7, "PF2_NRST", Pin.types.BIDIR),
        (8, "VSSA", Pin.types.PWRIN),
        (9, "VCCA", Pin.types.PWRIN),
        (10, "PA0", Pin.types.BIDIR),
        (11, "PA1", Pin.types.BIDIR),
        (12, "PA2", Pin.types.BIDIR),
        (13, "PA3", Pin.types.BIDIR),
        (14, "PA4", Pin.types.BIDIR),
        (15, "PA5", Pin.types.BIDIR),
        (16, "PA6", Pin.types.BIDIR),
        (17, "PA7", Pin.types.BIDIR),
        (18, "PB0", Pin.types.BIDIR),
        (19, "PB1", Pin.types.BIDIR),
        (20, "PB2", Pin.types.BIDIR),
        (21, "PB10", Pin.types.BIDIR),
        (22, "PB11", Pin.types.BIDIR),
        (23, "VSS_1", Pin.types.PWRIN),
        (24, "VCC_1", Pin.types.PWRIN),
        (25, "PB12", Pin.types.BIDIR),
        (26, "PB13", Pin.types.BIDIR),
        (27, "PB14", Pin.types.BIDIR),
        (28, "PB15", Pin.types.BIDIR),
        (29, "PA8", Pin.types.BIDIR),
        (30, "PA9", Pin.types.BIDIR),
        (31, "PA10", Pin.types.BIDIR),
        (32, "PA11", Pin.types.BIDIR),
        (33, "PA12", Pin.types.BIDIR),
        (34, "PA13_SWDIO", Pin.types.BIDIR),
        (35, "PF5", Pin.types.BIDIR),
        (36, "PF6", Pin.types.BIDIR),
        (37, "PA14_SWCLK", Pin.types.BIDIR),
        (38, "PA15", Pin.types.BIDIR),
        (39, "PB3", Pin.types.BIDIR),
        (40, "PB4", Pin.types.BIDIR),
        (41, "PB5", Pin.types.BIDIR),
        (42, "PB6", Pin.types.BIDIR),
        (43, "PB7", Pin.types.BIDIR),
        (44, "PF8_BOOT0", Pin.types.INPUT),
        (45, "PB8", Pin.types.BIDIR),
        (46, "PB9", Pin.types.BIDIR),
        (47, "VSS_2", Pin.types.PWRIN),
        (48, "VCC_2", Pin.types.PWRIN),
    ]
    mcu = SkidlPart(
        name="PY32F040C1BT6",
        ref_prefix="U",
        value="PY32F040C1BT6",
        dest=NETLIST,
        footprint="Package_QFP:LQFP-48_7x7mm_P0.5mm",
        tag=tag,
    )
    for num, name, ptype in pin_defs:
        mcu += Pin(num=str(num), name=name, func=ptype)
    mcu.fields["LCSC"] = "C42442610"
    mcu.fields["MPN"] = "PY32F040C1BT6"
    mcu.fields["JLCPCB_Class"] = "Extended"
    return mcu


def make_7seg_3digit(tag: str = "ds_7seg") -> Part:
    """Create the Oasis ESD-036UR3BW-CCS1 (Tayda A-376) 3-digit CC 7-seg LED."""
    pin_defs = [
        (1, "E"),
        (2, "D"),
        (3, "DP"),
        (4, "C"),
        (5, "G"),
        (6, "NC"),
        (7, "B"),
        (8, "CC3"),
        (9, "CC2"),
        (10, "F"),
        (11, "A"),
        (12, "CC1"),
    ]
    disp = SkidlPart(
        name="ESD-036UR3BW-CCS1",
        ref_prefix="DS",
        value="ESD-036UR3BW-CCS1",
        dest=NETLIST,
        footprint="K8_SEQ:K8_Display_7Seg_3Digit_0.36in_A376",
        tag=tag,
    )
    for num, name in pin_defs:
        disp += Pin(num=str(num), name=name, func=Pin.types.PASSIVE)
    disp.fields["Tayda_SKU"] = "A-376"
    disp.fields["MPN"] = "ESD-036UR3BW-CCS1"
    disp.fields["JLCPCB_Class"] = "Manual THT"
    disp.fields["Notes"] = "Mount in 2x6-pin A-1605 machined SIP socket (~4.2mm)"
    return disp


# ---------------------------------------------------------------------------
# Hierarchical Subcircuits
# ---------------------------------------------------------------------------


@subcircuit
def power_supply(
    v12p_ana: Net,
    v12m_ana: Net,
    vdd_3v3: Net,
    vbus_raw: Net,
    gnd: Net,
) -> None:
    """Eurorack 10-pin IDC entry, polarity protection, ferrite split, buck & LDO."""
    j_pwr = Part(
        "Connector_Generic",
        "Conn_02x05_Odd_Even",
        value="EURORACK_10P",
        footprint="Connector_IDC:IDC-Header_2x05_P2.54mm_Vertical",
        tag="j_pwr",
    )
    j_pwr.fields["Tayda_SKU"] = "A-2939"
    j_pwr.fields["MPN"] = "BHD10PHZT"
    j_pwr.fields["JLCPCB_Class"] = "Manual THT"
    j_pwr.fields["Silkscreen"] = "PWR -12V"

    v12p_raw = Net("+12V_RAW")
    v12m_raw = Net("-12V_RAW")
    v12p_prot = Net("+12V_PROT")
    v12m_prot = Net("-12V_PROT")
    v12p_dig = Net("+12V_DIG")
    v5_buck = Net("+5V_BUCK")
    vbus_fused = Net("VBUS_FUSED")
    v5_or = Net("+5V_OR")

    v12p_raw += j_pwr[9, 10]
    v12m_raw += j_pwr[1, 2]
    gnd += j_pwr[3, 4, 5, 6, 7, 8]

    # Mark external power nets as driven for SKiDL ERC.
    v12p_raw.drive = POWER
    v12m_raw.drive = POWER
    gnd.drive = POWER

    # Reverse-polarity Schottky protection (1N5819WS, Pin 1=K, Pin 2=A).
    d_rev_p = D_1N5819(tag="d_rev_p")
    d_rev_n = D_1N5819(tag="d_rev_n")
    d_rev_p[2] += v12p_raw
    d_rev_p[1] += v12p_prot
    d_rev_n[2] += v12m_prot
    d_rev_n[1] += v12m_raw

    # Bulk THT radial electrolytics on B.Cu beside IDC header (47uF / 35V, A-6764).
    c_bulk_p = Part(
        "Device",
        "C_Polarized",
        value="47uF_35V",
        footprint="Capacitor_THT:CP_Radial_D5.0mm_P2.00mm",
        tag="c_bulk_p",
    )
    c_bulk_p.fields["Tayda_SKU"] = "A-6764"
    c_bulk_p.fields["MPN"] = "A-6764"
    c_bulk_p.fields["JLCPCB_Class"] = "Manual THT"

    c_bulk_n = Part(
        "Device",
        "C_Polarized",
        value="47uF_35V",
        footprint="Capacitor_THT:CP_Radial_D5.0mm_P2.00mm",
        tag="c_bulk_n",
    )
    c_bulk_n.fields["Tayda_SKU"] = "A-6764"
    c_bulk_n.fields["MPN"] = "A-6764"
    c_bulk_n.fields["JLCPCB_Class"] = "Manual THT"

    c_bulk_p[1] += v12p_prot
    c_bulk_p[2] += gnd
    c_bulk_n[1] += gnd
    c_bulk_n[2] += v12m_prot

    # Ferrite bead rail split: +12V_ANA, +12V_DIG, -12V_ANA.
    fb_p_ana, fb_p_dig, fb_m_ana = FB_120R(3, tag="fb_pwr")
    v12p_prot & fb_p_ana & v12p_ana
    v12p_prot & fb_p_dig & v12p_dig
    v12m_prot & fb_m_ana & v12m_ana

    # Local 10uF analog rail ceramic bulk caps.
    c_ana_p, c_ana_n = C_10U(2, tag="c_ana_bulk")
    v12p_ana & c_ana_p & gnd
    v12m_ana & c_ana_n & gnd

    # +12V_DIG -> +5V_BUCK synchronous buck (TPS54302DDCR + FXL0530-100-M).
    u_buck = Part(
        "Regulator_Switching",
        "TPS54302",
        value="TPS54302DDCR",
        footprint="Package_TO_SOT_SMD:TSOT-23-6",
        tag="u_buck",
    )
    u_buck.fields["LCSC"] = "C311983"
    u_buck.fields["MPN"] = "TPS54302DDCR"
    u_buck.fields["JLCPCB_Class"] = "Extended"

    l_buck = Part(
        "Device",
        "L",
        value="10uH",
        footprint="K8_SEQ:K8_Inductor_FXL0530",
        tag="l_buck",
    )
    l_buck.fields["LCSC"] = "C177248"
    l_buck.fields["MPN"] = "FXL0530-100-M"
    l_buck.fields["JLCPCB_Class"] = "Extended"

    sw_node = Net("BUCK_SW")
    boot_node = Net("BUCK_BOOT")
    fb_node = Net("BUCK_FB")

    u_buck["GND"] += gnd
    u_buck["VIN"] += v12p_dig
    u_buck["EN"] += v12p_dig
    u_buck["SW"] += sw_node
    u_buck["BOOT"] += boot_node
    u_buck["FB"] += fb_node

    c_buck_in1, c_buck_in2 = C_10U(2, tag="c_buck_in")
    c_buck_in_hf = C_100N(tag="c_buck_in_hf")
    c_buck_boot = C_100N(tag="c_buck_boot")
    c_buck_out1, c_buck_out2 = C_22U(2, tag="c_buck_out")
    c_buck_out_hf = C_100N(tag="c_buck_out_hf")

    v12p_dig & (c_buck_in1 | c_buck_in2 | c_buck_in_hf) & gnd
    sw_node & c_buck_boot & boot_node
    sw_node & l_buck & v5_buck
    v5_buck & (c_buck_out1 | c_buck_out2 | c_buck_out_hf) & gnd

    # Feedback divider: 75k / 10k (both Basic) -> 0.596 * (1 + 7.5) = 5.066V.
    r_fb_top = R_75K(tag="r_buck_fb_top")
    r_fb_bot = R_10K(tag="r_buck_fb_bot")
    v5_buck & r_fb_top & fb_node & r_fb_bot & gnd

    # USB VBUS polyfuse (500mA hold / 30V) + dual-Schottky OR-ing.
    f_vbus = Part(
        "Device",
        "Polyfuse",
        value="500mA",
        footprint="Fuse:Fuse_1206_3216Metric",
        tag="f_vbus",
    )
    f_vbus.fields["LCSC"] = "C720075"
    f_vbus.fields["MPN"] = "JK-nSMD050-30"
    f_vbus.fields["JLCPCB_Class"] = "Extended"

    vbus_raw & f_vbus & vbus_fused

    d_or_buck = D_1N5819(tag="d_or_buck")
    d_or_usb = D_1N5819(tag="d_or_usb")
    d_or_buck[2] += v5_buck
    d_or_buck[1] += v5_or
    d_or_usb[2] += vbus_fused
    d_or_usb[1] += v5_or

    # +5V_OR -> VDD_3V3 LDO (ME6211C33M5G-N).
    u_ldo = Part(
        "Regulator_Linear",
        "ME6211C33M5",
        value="ME6211C33M5G-N",
        footprint="Package_TO_SOT_SMD:SOT-23-5",
        tag="u_ldo",
    )
    u_ldo.fields["LCSC"] = "C82942"
    u_ldo.fields["MPN"] = "ME6211C33M5G-N"
    u_ldo.fields["JLCPCB_Class"] = "Extended"

    u_ldo[1] += v5_or  # VIN
    u_ldo[2] += gnd  # VSS
    u_ldo[3] += v5_or  # CE
    u_ldo[4] += builtins.NC
    u_ldo[5] += vdd_3v3  # VOUT

    c_ldo_in = C_1U(tag="c_ldo_in")
    c_ldo_out_1u = C_1U(tag="c_ldo_out_1u")
    c_ldo_out_10u = C_10U(tag="c_ldo_out_10u")
    c_3v3_bulk = C_10U(tag="c_3v3_bulk")
    v5_or & c_ldo_in & gnd
    vdd_3v3 & (c_ldo_out_1u | c_ldo_out_10u | c_3v3_bulk) & gnd

    # Rails after passive diodes/beads need POWER drive for SKiDL ERC.
    v12p_ana.drive = POWER
    v12m_ana.drive = POWER
    v12p_dig.drive = POWER
    v5_or.drive = POWER


@subcircuit
def usb_isp_and_swd(
    vbus_raw: Net,
    vdd_3v3: Net,
    gnd: Net,
    usart1_tx: Net,
    usart1_rx: Net,
    nrst: Net,
    boot0: Net,
    swdio: Net,
    swclk: Net,
) -> None:
    """USB-C receptacle, ESD protection, CH340X one-click ISP, SWD, rear buttons."""
    j_usb = Part(
        "Connector",
        "USB_C_Receptacle_USB2.0_16P",
        value="TYPE-C-31-M-12",
        footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
        tag="j_usb",
    )
    j_usb.fields["LCSC"] = "C165948"
    j_usb.fields["MPN"] = "TYPE-C-31-M-12"
    j_usb.fields["JLCPCB_Class"] = "Extended"
    j_usb.fields["Silkscreen"] = "USB-C"

    usb_dp = Net("USB_DP")
    usb_dn = Net("USB_DN")
    usb_shield = Net("USB_SHIELD")

    vbus_raw += j_usb["A4,B4,A9,B9"]
    gnd += j_usb["A1,B1,A12,B12"]
    usb_dp += j_usb["A6,B6"]
    usb_dn += j_usb["A7,B7"]
    usb_shield += j_usb["SH"]
    j_usb["A8"] += builtins.NC
    j_usb["B8"] += builtins.NC

    # USB-C 5.1k CC1/CC2 sink pull-downs.
    r_cc1, r_cc2 = R_5K1(2, tag="r_usb_cc")
    j_usb["A5"] & r_cc1 & gnd
    j_usb["B5"] & r_cc2 & gnd

    # USB-C shield RC bleed (1M || 10nF Basic) + DNP 0R jumper option.
    r_sh_1m = R_1M(tag="r_usb_sh_1m")
    c_sh_10n = C_10N(tag="c_usb_sh_10n")
    r_sh_0r = Part("Device", "R", value="0R_DNP", footprint=FP_R0603, tag="r_usb_sh_0r")
    r_sh_0r.dnp = True
    r_sh_0r.exclude_from_bom = True
    r_sh_0r.exclude_from_pos_files = True
    r_sh_0r.fields["JLCPCB_Class"] = "DNP"
    usb_shield & (r_sh_1m | c_sh_10n | r_sh_0r) & gnd

    # ESD protection (USBLC6-2SC6).
    u_esd = Part(
        "Power_Protection",
        "USBLC6-2SC6",
        value="USBLC6-2SC6",
        footprint="Package_TO_SOT_SMD:SOT-23-6",
        tag="u_esd",
    )
    u_esd.fields["LCSC"] = "C2827654"
    u_esd.fields["MPN"] = "USBLC6-2SC6"
    u_esd.fields["JLCPCB_Class"] = "Extended"
    u_esd[1] += usb_dp
    u_esd[6] += usb_dp
    u_esd[3] += usb_dn
    u_esd[4] += usb_dn
    u_esd[2] += gnd
    u_esd[5] += vbus_raw

    # CH340X USB-to-UART bridge (zero-transistor one-click ISP).
    u_ch340 = Part(
        "Interface_USB",
        "CH340X",
        value="CH340X",
        footprint="Package_SO:MSOP-10_3x3mm_P0.5mm",
        tag="u_ch340",
    )
    u_ch340.fields["LCSC"] = "C3035748"
    u_ch340.fields["MPN"] = "CH340X"
    u_ch340.fields["JLCPCB_Class"] = "Extended"

    u_ch340[1] += usb_dp  # UD+
    u_ch340[2] += usb_dn  # UD-
    u_ch340[3] += gnd  # GND
    u_ch340[5] += gnd  # ~CTS tied low
    u_ch340[7] += vdd_3v3  # VCC (3.3V operation)
    # In 3.3V mode, CH340X datasheet requires tying V3 to VCC (acts as power input).
    u_ch340[10].func = Pin.types.PWRIN
    u_ch340[10] += vdd_3v3  # V3 tied to VCC at 3.3V
    u_ch340[8] += usart1_rx  # CH340 TXD -> MCU PA10 RX
    u_ch340[9] += usart1_tx  # CH340 RXD <- MCU PA9 TX

    c_ch340 = C_100N(tag="c_ch340_dec")
    vdd_3v3 & c_ch340 & gnd

    # One-click ISP: RTS# -> 1.5k -> NRST; TNOW/DTR# -> BOOT0 + 4.7k pull-down.
    r_rts = R_1K5(tag="r_ch340_rts")
    r_boot_pd = R_4K7(tag="r_boot0_pd")
    u_ch340[4] & r_rts & nrst
    u_ch340[6] += boot0
    boot0 & r_boot_pd & gnd

    # 5-pin right-angle SWD header on B.Cu (1:3V3, 2:SWDIO, 3:SWCLK, 4:NRST, 5:GND).
    j_swd = Part(
        "Connector_Generic",
        "Conn_01x05",
        value="SWD_5P_RA",
        footprint="Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Horizontal",
        tag="j_swd",
    )
    j_swd.fields["Tayda_SKU"] = "A-199"
    j_swd.fields["MPN"] = "A-199"
    j_swd.fields["JLCPCB_Class"] = "Manual THT"
    j_swd.fields["Silkscreen"] = "SWD"
    j_swd[1] += vdd_3v3
    j_swd[2] += swdio
    j_swd[3] += swclk
    j_swd[4] += nrst
    j_swd[5] += gnd

    # Rear SMD recovery switches (TS-1187A-B-A-B, C318884, Basic).
    sw_rst = Part(
        "Switch",
        "SW_Push",
        value="TS-1187A-B-A-B",
        footprint="K8_SEQ:K8_SW_Tact_SMD_TS1187A_5.1x5.1mm",
        tag="sw_rst",
    )
    sw_rst.fields["LCSC"] = "C318884"
    sw_rst.fields["MPN"] = "TS-1187A-B-A-B"
    sw_rst.fields["JLCPCB_Class"] = "Basic"
    sw_rst.fields["Silkscreen"] = "RST"
    nrst & sw_rst & gnd

    sw_boot = Part(
        "Switch",
        "SW_Push",
        value="TS-1187A-B-A-B",
        footprint="K8_SEQ:K8_SW_Tact_SMD_TS1187A_5.1x5.1mm",
        tag="sw_boot",
    )
    sw_boot.fields["LCSC"] = "C318884"
    sw_boot.fields["MPN"] = "TS-1187A-B-A-B"
    sw_boot.fields["JLCPCB_Class"] = "Basic"
    sw_boot.fields["Silkscreen"] = "BOOT0"
    vdd_3v3 & sw_boot & boot0


@subcircuit
def analog_outputs_and_cv_in(
    v12p_ana: Net,
    v12m_ana: Net,
    vdd_3v3: Net,
    gnd: Net,
    trig_mcu_nets: list[Net],
    clk_out_mcu: Net,
    acc_pwm_nets: list[Net],
    cv_in_adc: Net,
) -> None:
    """3x TL074H driving 5x TRIG/CLK_OUT, 4x PWM-filtered ACC, and 1x CV IN buffer."""
    opamps: list[Part] = []
    for idx in range(3):
        u_op = Part(
            "Amplifier_Operational",
            "TL074",
            value="TL074HIPWR",
            footprint="Package_SO:TSSOP-14_4.4x5mm_P0.65mm",
            tag=f"u_op{idx + 1}",
        )
        u_op.fields["LCSC"] = "C4370424"
        u_op.fields["MPN"] = "TL074HIPWR"
        u_op.fields["JLCPCB_Class"] = "Extended"
        u_op[4] += v12p_ana  # V+
        u_op[11] += v12m_ana  # V-
        c_p, c_n = C_100N(2, tag=f"c_op{idx + 1}_dec")
        v12p_ana & c_p & gnd
        v12m_ana & c_n & gnd
        opamps.append(u_op)

    # TL074H 4 units per chip: (out, inv, non_inv).
    unit_pins = [(1, 2, 3), (7, 6, 5), (8, 9, 10), (14, 13, 12)]
    channels = [(op, pins) for op in opamps for pins in unit_pins]

    def _wire_3v2_amp(
        ch_idx: int,
        in_net: Net,
        out_label: str,
        tag_prefix: str,
    ) -> None:
        op, (p_out, p_inv, p_non) = channels[ch_idx]
        op_out = Net(f"{out_label}_OP")
        op_fb = Net(f"{out_label}_FB")
        jack_tip = Net(out_label)

        op[p_non] += in_net
        op[p_inv] += op_fb
        op[p_out] += op_out

        r_g = R_10K(tag=f"{tag_prefix}_rg")
        r_f = R_22K(tag=f"{tag_prefix}_rf")
        r_out = R_1K(tag=f"{tag_prefix}_rout")
        op_out & r_f & op_fb & r_g & gnd
        op_out & r_out & jack_tip

        j = JACK_MONO(tag=f"j_{tag_prefix}")
        j.fields["Silkscreen"] = out_label
        j["T"] += jack_tip
        j["TN"] += gnd
        j["S"] += gnd

    # Channels 0..3: BD/SD/FM/HH TRIG outputs.
    voices = ["BD", "SD", "FM", "HH"]
    for i, voice in enumerate(voices):
        _wire_3v2_amp(i, trig_mcu_nets[i], f"{voice}_TRIG", f"{voice.lower()}_trig")

    # Channel 4: CLK OUT.
    _wire_3v2_amp(4, clk_out_mcu, "CLK_OUT", "clk_out")

    # Channels 5..8: 4x continuous ACC outputs (2-pole RC: 1k/10n -> 10k/1n -> 3.2x).
    for i, voice in enumerate(voices):
        rc_mid = Net(f"{voice}_ACC_RC1")
        rc_out = Net(f"{voice}_ACC_FILT")
        r1 = R_1K(tag=f"{voice.lower()}_acc_r1")
        c1 = C_10N(tag=f"{voice.lower()}_acc_c1")
        r2 = R_10K(tag=f"{voice.lower()}_acc_r2")
        c2 = C_1N(tag=f"{voice.lower()}_acc_c2")
        acc_pwm_nets[i] & r1 & rc_mid & r2 & rc_out
        rc_mid & c1 & gnd
        rc_out & c2 & gnd
        _wire_3v2_amp(5 + i, rc_out, f"{voice}_ACC", f"{voice.lower()}_acc")

    # Channel 9: CV IN (0-5V -> 39k/68k -> unity TL074H -> 2.2k + BAT54S + 100nF).
    j_cv = JACK_MONO(tag="j_cv_in")
    j_cv.fields["Silkscreen"] = "CV_IN"
    cv_raw = Net("CV_IN_RAW")
    cv_div = Net("CV_IN_DIV")
    cv_buf = Net("CV_IN_BUF")

    j_cv["T"] += cv_raw
    j_cv["TN"] += gnd
    j_cv["S"] += gnd

    r_cv_top = R_39K(tag="r_cv_top")
    r_cv_bot = R_68K(tag="r_cv_bot")
    cv_raw & r_cv_top & cv_div & r_cv_bot & gnd

    op_cv, (p_out, p_inv, p_non) = channels[9]
    op_cv[p_non] += cv_div
    op_cv[p_inv] += cv_buf
    op_cv[p_out] += cv_buf

    r_cv_ser = R_2K2(tag="r_cv_ser")
    d_cv_clamp = D_BAT54S(tag="d_cv_clamp")
    c_cv_aa = C_100N(tag="c_cv_aa")
    cv_buf & r_cv_ser & cv_in_adc
    d_cv_clamp[1] += gnd  # Anode -> GND
    d_cv_clamp[2] += vdd_3v3  # Cathode -> VDD_3V3
    d_cv_clamp[3] += cv_in_adc  # Common -> ADC node
    cv_in_adc & c_cv_aa & gnd

    # Channels 10..11: 2x unused TL074H channels tied cleanly as GND followers.
    for spare_idx in (10, 11):
        op_sp, (p_out, p_inv, p_non) = channels[spare_idx]
        spare_out = Net(f"TL074_SPARE_{spare_idx}")
        op_sp[p_non] += gnd
        op_sp[p_inv] += spare_out
        op_sp[p_out] += spare_out


@subcircuit
def midi_and_sync_in(
    vdd_3v3: Net,
    gnd: Net,
    midi_tx_mcu: Net,
    midi_rx_mcu: Net,
    clk_in_mcu: Net,
    rst_in_mcu: Net,
) -> None:
    """TRS Type A MIDI I/O (TLP2361 + 74HC14D) and CLK/RST analog sync inputs."""
    u_sch = Part(
        "74xx",
        "74HC14",
        value="74HC14D",
        footprint="Package_SO:SOIC-14_3.9x8.7mm_P1.27mm",
        tag="u_74hc14",
    )
    u_sch.fields["LCSC"] = "C5605"
    u_sch.fields["MPN"] = "74HC14D,653"
    u_sch.fields["JLCPCB_Class"] = "Basic"
    u_sch["VCC"] += vdd_3v3
    u_sch["GND"] += gnd
    c_sch = C_100N(tag="c_74hc14_dec")
    vdd_3v3 & c_sch & gnd

    def _wire_sync_in(
        label: str,
        tag_p: str,
        g1_in: int,
        g1_out: int,
        g2_in: int,
        g2_out: int,
        mcu_net: Net,
    ) -> None:
        j = JACK_MONO(tag=f"j_{tag_p}")
        j.fields["Silkscreen"] = label
        raw = Net(f"{label}_RAW")
        clamped = Net(f"{label}_CLAMP")
        inv1 = Net(f"{label}_INV")

        j["T"] += raw
        j["TN"] += gnd
        j["S"] += gnd

        r_pd = R_100K(tag=f"r_{tag_p}_pd")
        r_ser = R_10K(tag=f"r_{tag_p}_ser")
        d_cl = D_BAT54S(tag=f"d_{tag_p}_clamp")

        raw & r_pd & gnd
        raw & r_ser & clamped
        d_cl[1] += gnd
        d_cl[2] += vdd_3v3
        d_cl[3] += clamped

        u_sch[g1_in] += clamped
        u_sch[g1_out] += inv1
        u_sch[g2_in] += inv1
        u_sch[g2_out] += mcu_net

    # Gates 1-2: CLK IN; Gates 3-4: RST/RUN IN (non-inverting double Schmitt).
    _wire_sync_in("CLK_IN", "clk_in", 1, 2, 3, 4, clk_in_mcu)
    _wire_sync_in("RST_IN", "rst_in", 5, 6, 9, 8, rst_in_mcu)

    # Gates 5-6: MIDI OUT buffer (TRS Type A: Ring=+3.3V via 10R, Tip=TX via 33R).
    midi_tx_inv = Net("MIDI_TX_INV")
    midi_tx_buf = Net("MIDI_TX_BUF")
    u_sch[11] += midi_tx_mcu
    u_sch[10] += midi_tx_inv
    u_sch[13] += midi_tx_inv
    u_sch[12] += midi_tx_buf

    j_midi_out = JACK_TRS(tag="j_midi_out")
    j_midi_out.fields["Silkscreen"] = "MIDI_OUT"
    r_mo_ring = R_10R(tag="r_midi_out_ring")
    r_mo_tip = R_33R(tag="r_midi_out_tip")
    vdd_3v3 & r_mo_ring & j_midi_out["R"]
    midi_tx_buf & r_mo_tip & j_midi_out["T"]
    j_midi_out["S"] += gnd
    j_midi_out["RN"] += builtins.NC
    j_midi_out["TN"] += builtins.NC

    # MIDI IN (TRS Type A: Ring=Pin4 anode via 220R, Tip=Pin5 cathode, Sleeve isolated).
    j_midi_in = JACK_TRS(tag="j_midi_in")
    j_midi_in.fields["Silkscreen"] = "MIDI_IN"
    j_midi_in.fields["Notes"] = (
        "Sleeve isolated/floating per MIDI 1.0 (NPTH panel hole)"
    )

    u_opto = Part(
        "Isolator",
        "TLP2310",
        value="TLP2361",
        footprint="Package_SO:SO-5-6_4.55x3.7mm_P1.27mm",
        tag="u_midi_opto",
    )
    u_opto.fields["LCSC"] = "C107626"
    u_opto.fields["MPN"] = "TLP2361(TPL,E"
    u_opto.fields["JLCPCB_Class"] = "Extended"

    d_midi_rev = Part(
        "Device",
        "D",
        value="1N4148WS",
        footprint="Diode_SMD:D_SOD-323",
        tag="d_midi_rev",
    )
    d_midi_rev.fields["LCSC"] = "C2128"
    d_midi_rev.fields["MPN"] = "1N4148WS"
    d_midi_rev.fields["JLCPCB_Class"] = "Basic"

    r_mi_220 = R_220R(tag="r_midi_in_220")
    opto_a = Net("MIDI_IN_OPTO_A")
    opto_k = Net("MIDI_IN_OPTO_K")

    j_midi_in["R"] & r_mi_220 & opto_a
    j_midi_in["T"] += opto_k
    j_midi_in["S"] += builtins.NC
    j_midi_in["RN"] += builtins.NC
    j_midi_in["TN"] += builtins.NC

    u_opto[1] += opto_a  # LED Anode
    u_opto[3] += opto_k  # LED Cathode
    d_midi_rev[1] += opto_a  # Anti-parallel clamp: 1N4148 Cathode -> opto Anode
    d_midi_rev[2] += opto_k  # Anti-parallel clamp: 1N4148 Anode -> opto Cathode

    u_opto[4] += gnd
    u_opto[6] += vdd_3v3
    u_opto[5] += midi_rx_mcu
    c_opto = C_100N(tag="c_opto_dec")
    vdd_3v3 & c_opto & gnd


@subcircuit
def ui_controls_and_leds(
    vdd_3v3: Net,
    gnd: Net,
    spi_sck: Net,
    spi_mosi: Net,
    spi_miso: Net,
    led_latch: Net,
    btn_load: Net,
    dig_en_nets: list[Net],
    pot_adc_nets: list[Net],
    enc_a: Net,
    enc_b: Net,
) -> None:
    """7x 74HC595D (24 bi-color LEDs + 3-digit 7-seg), 4x 74HC165D, 3 pots, encoder."""
    # --- 7x 74HC595D output shift register chain ---
    sr_out: list[Part] = []
    for idx in range(7):
        u_sr = Part(
            "74xx",
            "74HC595",
            value="74HC595D",
            footprint="Package_SO:SOIC-16_3.9x9.9mm_P1.27mm",
            tag=f"u_595_{idx + 1}",
        )
        u_sr.fields["LCSC"] = "C5947"
        u_sr.fields["MPN"] = "74HC595D,118"
        u_sr.fields["JLCPCB_Class"] = "Basic"
        u_sr["VCC"] += vdd_3v3
        u_sr["GND"] += gnd
        u_sr["~{SRCLR}"] += vdd_3v3
        u_sr["~{OE}"] += gnd
        u_sr["SRCLK"] += spi_sck
        u_sr["RCLK"] += led_latch
        c_dec = C_100N(tag=f"c_595_{idx + 1}_dec")
        vdd_3v3 & c_dec & gnd
        sr_out.append(u_sr)

    sr_out[0]["SER"] += spi_mosi
    for idx in range(6):
        chain_net = Net(f"SR595_CHAIN_{idx + 1}_{idx + 2}")
        sr_out[idx][9] += chain_net
        sr_out[idx + 1]["SER"] += chain_net
    sr_out[6][9] += builtins.NC

    # 24x A-1076 2-pin bi-color LEDs across chips 0..5 (4 LEDs per 74HC595D).
    led_names = [
        "BD",
        "SD",
        "FM",
        "HH",
        *[f"S{i:02d}" for i in range(1, 17)],
        "PLAY",
        "MUTE",
        "ROLL",
        "ACC",
    ]
    q_pins = ["QA", "QB", "QC", "QD", "QE", "QF", "QG", "QH"]
    for i, name in enumerate(led_names):
        chip = sr_out[i // 4]
        qa = q_pins[(i % 4) * 2]
        qb = q_pins[(i % 4) * 2 + 1]
        r_led = R_300R(tag=f"r_led_{name.lower()}")
        d_led = LED_BICOLOR(tag=f"led_{name.lower()}")
        d_led.fields["Silkscreen"] = f"LED_{name}"
        chip[qa] & r_led & d_led[1]
        d_led[2] += chip[qb]

    # Chip 6 (7th 74HC595D) -> 8x 220R -> 3-digit 0.36" CC 7-segment display.
    disp = make_7seg_3digit(tag="ds_param")
    seg_map = [
        ("QA", 11, "A"),
        ("QB", 7, "B"),
        ("QC", 4, "C"),
        ("QD", 2, "D"),
        ("QE", 1, "E"),
        ("QF", 10, "F"),
        ("QG", 5, "G"),
        ("QH", 3, "DP"),
    ]
    for q_name, disp_pin, seg_label in seg_map:
        r_seg = R_220R(tag=f"r_seg_{seg_label.lower()}")
        sr_out[6][q_name] & r_seg & disp[disp_pin]
    disp[6] += builtins.NC

    # 3x MMBT3904 low-side digit cathode drivers (DIG1=pin 12, DIG2=9, DIG3=8).
    for idx, disp_cc_pin in enumerate((12, 9, 8)):
        q_dig = Q_3904(tag=f"q_dig{idx + 1}")
        r_base = R_2K2(tag=f"r_dig{idx + 1}_b")
        dig_en_nets[idx] & r_base & q_dig["B"]
        q_dig["E"] += gnd
        q_dig["C"] += disp[disp_cc_pin]

    # --- 4x 74HC165D input shift register chain (26 switches + 6 GND-tied spares) ---
    sr_in: list[Part] = []
    for idx in range(4):
        u_in = Part(
            "74xx",
            "74HC165",
            value="74HC165D",
            footprint="Package_SO:SOIC-16_3.9x9.9mm_P1.27mm",
            tag=f"u_165_{idx + 1}",
        )
        u_in.fields["LCSC"] = "C5613"
        u_in.fields["MPN"] = "74HC165D,653"
        u_in.fields["JLCPCB_Class"] = "Extended"
        u_in["VCC"] += vdd_3v3
        u_in["GND"] += gnd
        u_in["~{CE}"] += gnd
        u_in["CP"] += spi_sck
        u_in["~{PL}"] += btn_load
        u_in["~{Q7}"] += builtins.NC
        c_dec = C_100N(tag=f"c_165_{idx + 1}_dec")
        vdd_3v3 & c_dec & gnd
        sr_in.append(u_in)

    # Chain: sr_in[3].DS=GND -> sr_in[3].Q7 -> sr_in[2].DS -> ... -> sr_in[0].Q7 -> MISO.
    sr_in[3]["DS"] += gnd
    for idx in (3, 2, 1):
        chain_net = Net(f"SR165_CHAIN_{idx + 1}_{idx}")
        sr_in[idx]["Q7"] += chain_net
        sr_in[idx - 1]["DS"] += chain_net
    sr_in[0]["Q7"] += spi_miso

    # 24x A-5146 tact switches on chips 0..2 (D0..D7).
    d_pins = ["D0", "D1", "D2", "D3", "D4", "D5", "D6", "D7"]
    for i, name in enumerate(led_names):
        chip = sr_in[i // 8]
        d_pin = d_pins[i % 8]
        sw_net = Net(f"SW_{name}")
        r_pu = R_10K(tag=f"r_sw_{name.lower()}_pu")
        sw = TACT_THT(tag=f"sw_{name.lower()}")
        sw.fields["Silkscreen"] = name
        vdd_3v3 & r_pu & sw_net
        sw_net & sw & gnd
        chip[d_pin] += sw_net

    # Chip 3 D0: PARAM rotary encoder push switch; D1: EDIT/PERF toggle; D2..D7: GND.
    enc_sw_net = Net("SW_ENC")
    r_enc_sw_pu = R_10K(tag="r_sw_enc_pu")
    vdd_3v3 & r_enc_sw_pu & enc_sw_net
    sr_in[3]["D0"] += enc_sw_net

    mode_sw_net = Net("SW_EDIT_PERF")
    r_mode_pu = R_10K(tag="r_sw_mode_pu")
    sw_mode = Part(
        "Switch",
        "SW_SPDT",
        value="A-6087_SPDT",
        footprint="K8_SEQ:K8_SW_Toggle_SPDT_Dailywell_2M_SubMini",
        tag="sw_edit_perf",
    )
    sw_mode.fields["Tayda_SKU"] = "A-6087"
    sw_mode.fields["MPN"] = "2MS1T1B1M2QES"
    sw_mode.fields["JLCPCB_Class"] = "Manual THT"
    sw_mode.fields["Silkscreen"] = "PERF/EDIT"
    vdd_3v3 & r_mode_pu & mode_sw_net
    sw_mode[1] += mode_sw_net
    sw_mode[2] += gnd
    sw_mode[3] += builtins.NC
    sr_in[3]["D1"] += mode_sw_net

    for unused_d in ("D2", "D3", "D4", "D5", "D6", "D7"):
        sr_in[3][unused_d] += gnd

    # --- 1x Alpha EC11 push-encoder (A-6331) ---
    enc = Part(
        "Device",
        "RotaryEncoder_Switch",
        value="EC11_A6331",
        footprint="Rotary_Encoder:RotaryEncoder_Alps_EC11E-Switch_Vertical_H20mm_CircularMountingHoles",
        tag="enc_param",
    )
    enc.fields["Tayda_SKU"] = "A-6331"
    enc.fields["MPN"] = "RE111F-41B3-15F-20P"
    enc.fields["JLCPCB_Class"] = "Manual THT"
    enc.fields["Silkscreen"] = "PARAM"

    r_ea, r_eb = R_10K(2, tag="r_enc_pu")
    c_ea, c_eb = C_10N(2, tag="c_enc_deb")
    enc["C"] += gnd
    enc["A"] += enc_a
    enc["B"] += enc_b
    vdd_3v3 & r_ea & enc_a & c_ea & gnd
    vdd_3v3 & r_eb & enc_b & c_eb & gnd
    enc["S1"] += enc_sw_net
    enc["S2"] += gnd

    # --- 3x Alpha 9mm 10K linear pots (TEMPO, SWING, PROB) ---
    pot_names = ["TEMPO", "SWING", "PROB"]
    for idx, pname in enumerate(pot_names):
        pot = POT_10K(tag=f"pot_{pname.lower()}")
        pot.fields["Silkscreen"] = pname
        pot[1] += gnd
        pot[2] += pot_adc_nets[idx]
        pot[3] += vdd_3v3
        c_pot = C_100N(tag=f"c_pot_{pname.lower()}")
        pot_adc_nets[idx] & c_pot & gnd


# ---------------------------------------------------------------------------
# Top-Level Circuit Assembly
# ---------------------------------------------------------------------------


def build_circuit() -> None:
    """Assemble the complete K8-SEQ circuit."""
    gnd = Net("GND")
    v12p_ana = Net("+12V_ANA")
    v12m_ana = Net("-12V_ANA")
    vdd_3v3 = Net("VDD_3V3")
    vbus_raw = Net("VBUS_RAW")

    # MCU interface nets.
    usart1_tx = Net("USART1_TX")
    usart1_rx = Net("USART1_RX")
    midi_tx = Net("MIDI_TX")
    midi_rx = Net("MIDI_RX")
    nrst = Net("NRST")
    boot0 = Net("BOOT0")
    swdio = Net("SWDIO")
    swclk = Net("SWCLK")
    spi_sck = Net("SPI1_SCK")
    spi_miso = Net("SPI1_MISO")
    spi_mosi = Net("SPI1_MOSI")
    led_latch = Net("LED_LATCH")
    btn_load = Net("BTN_LOAD")
    clk_in = Net("CLK_IN_MCU")
    rst_in = Net("RST_IN_MCU")
    clk_out = Net("CLK_OUT_MCU")
    enc_a = Net("ENC_A")
    enc_b = Net("ENC_B")
    cv_adc = Net("CV_IN_ADC")

    trig_nets = [Net(f"{v}_TRIG_MCU") for v in ("BD", "SD", "FM", "HH")]
    acc_nets = [Net(f"{v}_ACC_PWM") for v in ("BD", "SD", "FM", "HH")]
    dig_nets = [Net(f"DIG{i}_EN") for i in (1, 2, 3)]
    pot_nets = [Net(f"POT_{p}_ADC") for p in ("TEMPO", "SWING", "PROB")]

    # Instantiate subcircuits.
    power_supply(v12p_ana, v12m_ana, vdd_3v3, vbus_raw, gnd, tag="pwr")
    usb_isp_and_swd(
        vbus_raw,
        vdd_3v3,
        gnd,
        usart1_tx,
        usart1_rx,
        nrst,
        boot0,
        swdio,
        swclk,
        tag="usb_swd",
    )
    analog_outputs_and_cv_in(
        v12p_ana,
        v12m_ana,
        vdd_3v3,
        gnd,
        trig_nets,
        clk_out,
        acc_nets,
        cv_adc,
        tag="analog",
    )
    midi_and_sync_in(vdd_3v3, gnd, midi_tx, midi_rx, clk_in, rst_in, tag="midi_sync")
    ui_controls_and_leds(
        vdd_3v3,
        gnd,
        spi_sck,
        spi_mosi,
        spi_miso,
        led_latch,
        btn_load,
        dig_nets,
        pot_nets,
        enc_a,
        enc_b,
        tag="ui",
    )

    # MCU core (PY32F040C1BT6 LQFP-48, datasheet-verified pinout).
    mcu = make_py32f040(tag="u_mcu")
    vdd_3v3 += mcu["VCCA", "VCC_1", "VCC_2"]
    gnd += mcu["VSSA", "VSS_1", "VSS_2"]

    c_mcu_dec = C_100N(3, tag="c_mcu_vdd")
    c_mcu_vdda = C_1U(tag="c_mcu_vdda")
    c_nrst = C_100N(tag="c_mcu_nrst")
    vdd_3v3 & (c_mcu_dec[0] | c_mcu_dec[1] | c_mcu_dec[2] | c_mcu_vdda) & gnd
    nrst & c_nrst & gnd

    # 8 MHz HSE crystal (X50328MSB2GI, 20 pF CL) + 2x 33 pF C0G load caps.
    y_hse = Part(
        "Device",
        "Crystal",
        value="8MHz",
        footprint="Crystal:Crystal_SMD_5032-2Pin_5.0x3.2mm",
        tag="y_hse",
    )
    y_hse.fields["LCSC"] = "C115962"
    y_hse.fields["MPN"] = "X50328MSB2GI"
    y_hse.fields["JLCPCB_Class"] = "Basic"

    hse_in = Net("HSE_IN")
    hse_out = Net("HSE_OUT")
    c_xtal1, c_xtal2 = C_33P(2, tag="c_hse_load")
    mcu["PF0_OSC_IN"] += hse_in
    mcu["PF1_OSC_OUT"] += hse_out
    hse_in += y_hse[1]
    hse_out += y_hse[2]
    hse_in & c_xtal1 & gnd
    hse_out & c_xtal2 & gnd

    # System / debug / UART / SPI / TIM3 / ADC1 / GPIO assignments.
    mcu["PF2_NRST"] += nrst
    mcu["PF8_BOOT0"] += boot0
    mcu["PA13_SWDIO"] += swdio
    mcu["PA14_SWCLK"] += swclk

    mcu["PA9"] += usart1_tx
    mcu["PA10"] += usart1_rx
    mcu["PA2"] += midi_tx
    mcu["PA3"] += midi_rx

    mcu["PA0"] += pot_nets[0]  # ADC_IN0: TEMPO
    mcu["PA1"] += pot_nets[1]  # ADC_IN1: SWING
    mcu["PA4"] += pot_nets[2]  # ADC_IN4: PROB
    mcu["PA5"] += cv_adc  # ADC_IN5: CV IN

    mcu["PA6"] += acc_nets[0]  # TIM3_CH1: BD ACC
    mcu["PA7"] += acc_nets[1]  # TIM3_CH2: SD ACC
    mcu["PB0"] += acc_nets[2]  # TIM3_CH3: FM ACC
    mcu["PB1"] += acc_nets[3]  # TIM3_CH4: HH ACC

    mcu["PB3"] += spi_sck  # SPI1_SCK
    mcu["PB4"] += spi_miso  # SPI1_MISO
    mcu["PB5"] += spi_mosi  # SPI1_MOSI
    mcu["PB6"] += led_latch  # LED_LATCH
    mcu["PB7"] += btn_load  # BTN_LOAD

    mcu["PB12"] += trig_nets[0]  # BD TRIG
    mcu["PB13"] += trig_nets[1]  # SD TRIG
    mcu["PB14"] += trig_nets[2]  # FM TRIG
    mcu["PB15"] += trig_nets[3]  # HH TRIG
    mcu["PA8"] += clk_out  # CLK OUT

    mcu["PB8"] += dig_nets[0]  # DIG1_EN
    mcu["PB9"] += dig_nets[1]  # DIG2_EN
    mcu["PA15"] += dig_nets[2]  # DIG3_EN

    mcu["PB2"] += clk_in  # EXTI2: CLK IN
    mcu["PB10"] += rst_in  # EXTI10: RST/RUN IN
    mcu["PA11"] += enc_a  # ENC_A
    mcu["PA12"] += enc_b  # ENC_B

    # 7 spare GPIOs explicitly marked NC.
    for spare in ("PF9", "PC13", "PC14", "PC15", "PB11", "PF5", "PF6"):
        mcu[spare] += builtins.NC

    # 2x internal M3 rear compression bumper mounting holes (PCB only, no panel hole).
    for idx in (1, 2):
        mh = Part(
            "Mechanical",
            "MountingHole",
            value="M3_BUMPER",
            footprint="MountingHole:MountingHole_3.2mm_M3",
            tag=f"mh_bumper_{idx}",
        )
        mh.fields["Tayda_SKU"] = "A-6594"
        mh.fields["MPN"] = "A-6594"
        mh.fields["JLCPCB_Class"] = "Manual THT"
        mh.fields["Notes"] = "10.0mm nylon standoff internal rear bumper under 2x8 grid"

    # Key ERC sanity assertions.
    erc_assert("len(vdd_3v3) >= 20", "VDD_3V3 rail unexpectedly unloaded!")
    erc_assert("len(gnd) >= 50", "GND rail unexpectedly disconnected!")


# ---------------------------------------------------------------------------
# BOM Exporters (JLCPCB SMD PCBA + Tayda THT Hand-Assembly)
# ---------------------------------------------------------------------------


def _natural_ref_key(ref: str) -> tuple[tuple[int, int | str], ...]:
    return tuple(
        (0, int(tok)) if tok.isdigit() else (1, tok)
        for tok in re.split(r"(\d+)", ref.strip())
        if tok
    )


def generate_jlcpcb_bom(file_: str = "jlcpcb_bom.csv") -> int:
    """Export grouped JLCPCB B.Cu SMD PCBA BOM (`Comment,Designator,Footprint,LCSC Part #`)."""
    groups: dict[tuple[str, str, str], list[str]] = {}
    total_placements = 0
    for part in builtins.default_circuit.parts:
        lcsc = part.fields.get("LCSC", "")
        jlc_class = part.fields.get("JLCPCB_Class", "")
        if (
            not lcsc
            or getattr(part, "dnp", False)
            or getattr(part, "exclude_from_bom", False)
            or "THT" in jlc_class
        ):
            continue
        comment = part.value_to_str()
        footprint = getattr(part, "footprint", "").split(":")[-1]
        groups.setdefault((comment, footprint, lcsc), []).append(part.ref)
        total_placements += 1

    with open(file_, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (comment, footprint, lcsc), refs in sorted(
            groups.items(), key=lambda kv: _natural_ref_key(kv[1][0])
        ):
            writer.writerow(
                [
                    comment,
                    ", ".join(sorted(refs, key=_natural_ref_key)),
                    footprint,
                    lcsc,
                ]
            )
    return total_placements


def generate_tayda_bom(file_: str = "tayda_tht_bom.csv") -> int:
    """Export grouped Tayda Electronics THT hand-assembly BOM."""
    groups: dict[tuple[str, str, str, str], list[str]] = {}
    total_parts = 0
    for part in builtins.default_circuit.parts:
        sku = part.fields.get("Tayda_SKU", "")
        if not sku or getattr(part, "dnp", False):
            continue
        comment = part.value_to_str()
        mpn = part.fields.get("MPN", "")
        footprint = getattr(part, "footprint", "").split(":")[-1]
        groups.setdefault((sku, comment, mpn, footprint), []).append(part.ref)
        total_parts += 1

    with open(file_, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            ["Tayda SKU", "Qty", "Comment", "MPN", "Designator", "Footprint"]
        )
        for (sku, comment, mpn, footprint), refs in sorted(
            groups.items(), key=lambda kv: _natural_ref_key(kv[1][0])
        ):
            sorted_refs = sorted(refs, key=_natural_ref_key)
            writer.writerow(
                [sku, len(sorted_refs), comment, mpn, ", ".join(sorted_refs), footprint]
            )
    return total_parts


if __name__ == "__main__":
    build_circuit()
    ERC()
    generate_netlist(file_="k8_seq.net")
    generate_xml(file_="k8_seq_bom.xml")
    smd_count = generate_jlcpcb_bom("jlcpcb_bom.csv")
    tht_count = generate_tayda_bom("tayda_tht_bom.csv")
    print(
        f"Exported K8-SEQ: {smd_count} SMD placements (JLCPCB), {tht_count} PCB THT parts (Tayda)"
    )
