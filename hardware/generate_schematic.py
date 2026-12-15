#!/usr/bin/env python3
"""Deterministic single-sheet A3 KiCad 10 schematic generator for K8-SEQ.

Reads authoritative component metadata and connectivity directly from
`hardware/k8_seq.net` and builds a clean, wired, ERC-verified A3 `.kicad_sch`
using `SchematicBuilder` (`.agents/skills/kicad-schematic-layout/scripts/sch_builder.py`).
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
SCH_SKILL_SCRIPTS = REPO_ROOT / ".agents/skills/kicad-schematic-layout/scripts"
sys.path.insert(0, str(SCH_SKILL_SCRIPTS))

from sch_builder import (
    PartMetadata,
    SchematicBuilder,
    _find_child,
    _find_children,
    _parse_sexp,
    load_kicad10_symbol,
    load_netlist_parts_metadata,
)

NET_PATH = SCRIPT_DIR / "k8_seq.net"
SCH_PATH = SCRIPT_DIR / "k8_seq.kicad_sch"
PDF_PATH = SCRIPT_DIR / "k8_seq.pdf"
KICAD_CLI_FALLBACK = Path("/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")


# ---------------------------------------------------------------------------
# Netlist Connectivity Index
# ---------------------------------------------------------------------------


def parse_netlist_connectivity(
    net_path: Path,
) -> tuple[dict[tuple[str, str], str], dict[str, list[tuple[str, str]]]]:
    """Return `(pin_to_net, net_to_pins)` directly from a KiCad `.net` file."""
    tree = _parse_sexp(net_path.read_text(encoding="utf-8"))[0]
    nets_node = _find_child(tree, "nets")
    pin_to_net: dict[tuple[str, str], str] = {}
    net_to_pins: dict[str, list[tuple[str, str]]] = {}
    if not nets_node:
        return pin_to_net, net_to_pins
    for net in _find_children(nets_node, "net"):
        name_n = _find_child(net, "name")
        if not name_n or len(name_n) < 2:
            continue
        net_name = str(name_n[1])
        pins: list[tuple[str, str]] = []
        for node in _find_children(net, "node"):
            ref_n = _find_child(node, "ref")
            pin_n = _find_child(node, "pin")
            if ref_n and pin_n:
                key = (str(ref_n[1]), str(pin_n[1]))
                pin_to_net[key] = net_name
                pins.append(key)
        net_to_pins[net_name] = pins
    return pin_to_net, net_to_pins


def _grid(val: float) -> float:
    """Snap a coordinate to the 1.27 mm schematic grid."""
    return round(round(val / 1.27) * 1.27, 4)


def _stub_label(
    b: SchematicBuilder,
    pt: tuple[float, float],
    net_name: str,
    direction: str,
    *,
    length: float = 2.54,
    size: float = 0.9,
) -> None:
    """Draw a short orthogonal wire stub from `pt` and anchor a local net label on its open end."""
    x, y = pt
    if net_name == "GND":
        if direction == "down":
            end = (_grid(x), _grid(y + length))
            b.wire(pt, end)
            b.power("GND", end[0], end[1], angle=0, val_offset=(0.0, 2.54))
        elif direction == "up":
            end = (_grid(x), _grid(y - length))
            b.wire(pt, end)
            b.power("GND", end[0], end[1], angle=180, val_offset=(0.0, -2.54))
        elif direction == "left":
            end = (_grid(x - length), _grid(y))
            b.wire(pt, end)
            b.power("GND", end[0], end[1], angle=0, val_offset=(0.0, 2.54))
        else:
            end = (_grid(x + length), _grid(y))
            b.wire(pt, end)
            b.power("GND", end[0], end[1], angle=0, val_offset=(0.0, 2.54))
        return

    if direction == "left":
        end = (_grid(x - length), _grid(y))
        b.wire(pt, end)
        b.label(net_name, end[0], end[1], size=size, justify="right bottom")
    elif direction == "right":
        end = (_grid(x + length), _grid(y))
        b.wire(pt, end)
        b.label(net_name, end[0], end[1], size=size, justify="left bottom")
    elif direction == "up":
        end = (_grid(x), _grid(y - length))
        b.wire(pt, end)
        b.label(net_name, end[0], end[1], size=size, justify="left bottom")
    else:  # down
        end = (_grid(x), _grid(y + length))
        b.wire(pt, end)
        b.label(net_name, end[0], end[1], size=size, justify="left bottom")


def _wire_pin_auto(
    b: SchematicBuilder,
    ref: str,
    pin_id: str,
    pin_to_net: dict[tuple[str, str], str],
    direction: str,
    *,
    length: float = 2.54,
    size: float = 0.85,
) -> None:
    """Wire a placed pin to its net from `.net`, or place a `no_connect` if unconnected."""
    pt = b.pin(ref, pin_id)
    net_name = pin_to_net.get((ref, pin_id))
    if not net_name:
        b.no_connect(pt)
        return
    _stub_label(b, pt, net_name, direction, length=length, size=size)


def _find_by_lib(
    meta: dict[str, PartMetadata],
    lib_id: str,
    *,
    value: str | None = None,
) -> list[str]:
    out = [
        ref
        for ref, m in meta.items()
        if m.lib_id == lib_id and (value is None or m.value == value)
    ]
    return sorted(
        out,
        key=lambda r: (
            r.rstrip("0123456789"),
            int(r.lstrip("ABCDEFGHIJKLMNOPQRSTUVWXYZ") or 0),
        ),
    )


def _find_connected(
    net_to_pins: dict[str, list[tuple[str, str]]],
    meta: dict[str, PartMetadata],
    net_name: str,
    *,
    lib_id: str | None = None,
    value: str | None = None,
    exclude: set[str] | None = None,
) -> list[str]:
    excl = exclude or set()
    refs: list[str] = []
    for ref, _ in net_to_pins.get(net_name, []):
        if ref in excl or ref in refs:
            continue
        m = meta[ref]
        if lib_id and m.lib_id != lib_id:
            continue
        if value and m.value != value:
            continue
        refs.append(ref)
    return refs


def _place_2pin_vertical(
    b: SchematicBuilder,
    ref: str,
    x: float,
    y: float,
    pin_to_net: dict[tuple[str, str], str],
    *,
    top_net: str | None = None,
    ref_size: float = 0.85,
    val_size: float = 0.8,
    stub_len: float = 1.27,
) -> None:
    """Place a vertical 2-pin passive (`R`/`C`/`C_Polarized`) oriented so `top_net` is at top."""
    n1 = pin_to_net.get((ref, "1"), "")
    n2 = pin_to_net.get((ref, "2"), "")
    angle = 180 if (top_net is not None and n2 == top_net and n1 != top_net) else 0
    b.place(
        ref,
        x,
        y,
        angle=angle,
        ref_offset=(1.27, -1.27),
        val_offset=(1.27, 1.27),
        ref_size=ref_size,
        val_size=val_size,
    )
    top_pin = "2" if angle == 180 else "1"
    bot_pin = "1" if angle == 180 else "2"
    _wire_pin_auto(b, ref, top_pin, pin_to_net, "up", length=stub_len, size=0.8)
    _wire_pin_auto(b, ref, bot_pin, pin_to_net, "down", length=stub_len, size=0.8)


def _place_decoupling_strip(
    b: SchematicBuilder,
    refs: list[str],
    x0: float,
    y: float,
    dx: float,
    pin_to_net: dict[tuple[str, str], str],
    rail_net: str,
) -> None:
    """Place a neat horizontal row of decoupling capacitors tied between `rail_net` and `GND`."""
    if not refs:
        return
    xs: list[float] = []
    for i, ref in enumerate(refs):
        cx = _grid(x0 + i * dx)
        n1 = pin_to_net.get((ref, "1"), "")
        angle = 180 if n1 == "GND" else 0
        b.place(
            ref,
            cx,
            y,
            angle=angle,
            ref_offset=(1.27, -1.27),
            val_offset=(1.27, 1.27),
            ref_size=0.8,
            val_size=0.75,
        )
        xs.append(cx)
    top_y = _grid(y - 5.08)
    bot_y = _grid(y + 5.08)
    for cx, ref in zip(xs, refs):
        n1 = pin_to_net.get((ref, "1"), "")
        top_p = "2" if n1 == "GND" else "1"
        bot_p = "1" if n1 == "GND" else "2"
        b.wire(b.pin(ref, top_p), (cx, top_y))
        b.wire(b.pin(ref, bot_p), (cx, bot_y))
    if len(xs) > 1:
        b.wire((xs[0], top_y), (xs[-1], top_y))
        b.wire((xs[0], bot_y), (xs[-1], bot_y))
    b.label(rail_net, xs[0], top_y, size=0.85, justify="left bottom")
    b.power("GND", xs[0], bot_y, angle=0, val_offset=(0.0, 2.54))


def build_schematic() -> None:
    """Generate the complete single-sheet A3 KiCad 10 schematic for K8-SEQ."""
    meta = load_netlist_parts_metadata(NET_PATH)
    pin_to_net, net_to_pins = parse_netlist_connectivity(NET_PATH)

    b = SchematicBuilder(
        project_name="",
        parts_meta=meta,
        paper="A3",
        title="K8-SEQ — 34 HP Eurorack Techno Drum Sequencer",
        date="2026-12-14",
        rev="R1.0",
        company="domesticmouse",
        comments={
            1: "MCU: PY32F040C1BT6 (72 MHz) + CH340X USB-C ISP + 5-pin SWD",
            2: "Outputs: 4x TRIG, 4x PWM ACC (0-10.56V), CLK OUT via 3x TL074H",
            3: "I/O: TRS-A MIDI (TLP2361/74HC14D), 7x 74HC595D, 4x 74HC165D",
        },
    )

    # Pre-load custom project symbols from hardware/K8_SEQ.kicad_sym.
    for sym_name in ("PY32F040C1BT6", "ESD-036UR3BW-CCS1", "CH340X_3V3"):
        b._lib_symbols[f"K8_SEQ:{sym_name}"] = load_kicad10_symbol(
            "K8_SEQ", sym_name, SCRIPT_DIR
        )

    placed_refs: set[str] = set()

    def mark(ref: str) -> str:
        placed_refs.add(ref)
        return ref

    # =======================================================================
    # ZONE 1: POWER SUPPLY & REGULATION (X: 15..155, Y: 15..94)
    # =======================================================================
    b.section_box(
        "1. EURORACK POWER, POLARITY PROTECTION, BUCK (+5V) & LDO (+3.3V)",
        15.24,
        15.24,
        154.94,
        93.98,
        title_size=1.4,
    )

    # 10-pin Eurorack IDC header (J1)
    j_pwr = mark(_find_by_lib(meta, "Connector_Generic:Conn_02x05_Odd_Even")[0])
    b.place(
        j_pwr,
        25.4,
        34.29,
        mirror="x",
        ref_offset=(0.0, -7.62),
        val_offset=(0.0, 8.89),
        ref_justify="center",
        val_justify="center",
        ref_size=0.9,
        val_size=0.8,
    )
    for pnum in ("9", "10"):
        _wire_pin_auto(
            b, j_pwr, pnum, pin_to_net, "right" if pnum == "10" else "left", length=2.54
        )
    for pnum in ("1", "2"):
        _wire_pin_auto(
            b, j_pwr, pnum, pin_to_net, "right" if pnum == "2" else "left", length=2.54
        )
    for pnum in ("3", "5", "7"):
        b.wire(
            b.pin(j_pwr, pnum),
            (_grid(b.pin(j_pwr, pnum)[0] - 2.54), b.pin(j_pwr, pnum)[1]),
        )
    b.wire(
        (_grid(b.pin(j_pwr, "3")[0] - 2.54), b.pin(j_pwr, "3")[1]),
        (_grid(b.pin(j_pwr, "7")[0] - 2.54), b.pin(j_pwr, "7")[1]),
    )
    b.power(
        "GND",
        _grid(b.pin(j_pwr, "7")[0] - 2.54),
        _grid(b.pin(j_pwr, "7")[1] + 2.54),
        angle=0,
        val_offset=(0.0, 2.54),
        pwr_flag=True,
        pwr_flag_offset=(-3.81, 0.0),
    )
    b.wire(
        (_grid(b.pin(j_pwr, "7")[0] - 2.54), b.pin(j_pwr, "7")[1]),
        (_grid(b.pin(j_pwr, "7")[0] - 2.54), _grid(b.pin(j_pwr, "7")[1] + 2.54)),
    )
    for pnum in ("4", "6", "8"):
        b.wire(
            b.pin(j_pwr, pnum),
            (_grid(b.pin(j_pwr, pnum)[0] + 2.54), b.pin(j_pwr, pnum)[1]),
        )
    b.wire(
        (_grid(b.pin(j_pwr, "4")[0] + 2.54), b.pin(j_pwr, "4")[1]),
        (_grid(b.pin(j_pwr, "8")[0] + 2.54), b.pin(j_pwr, "8")[1]),
    )
    b.power(
        "GND",
        _grid(b.pin(j_pwr, "8")[0] + 2.54),
        _grid(b.pin(j_pwr, "8")[1] + 2.54),
        angle=0,
        val_offset=(0.0, 2.54),
    )
    b.wire(
        (_grid(b.pin(j_pwr, "8")[0] + 2.54), b.pin(j_pwr, "8")[1]),
        (_grid(b.pin(j_pwr, "8")[0] + 2.54), _grid(b.pin(j_pwr, "8")[1] + 2.54)),
    )

    # Reverse-polarity Schottkys (D1 +12V, D2 -12V) & bulk 47uF caps (C1, C2)
    d_rev_p = mark(
        _find_connected(net_to_pins, meta, "+12V_RAW", lib_id="Device:D_Schottky")[0]
    )
    d_rev_n = mark(
        _find_connected(net_to_pins, meta, "-12V_RAW", lib_id="Device:D_Schottky")[0]
    )
    b.place(
        d_rev_p,
        45.72,
        26.67,
        angle=180,
        ref_offset=(0.0, -2.54),
        val_offset=(0.0, 2.54),
        ref_justify="center",
        val_justify="center",
        ref_size=0.85,
        val_size=0.8,
    )
    _wire_pin_auto(b, d_rev_p, "2", pin_to_net, "left", length=2.54)
    _wire_pin_auto(b, d_rev_p, "1", pin_to_net, "right", length=2.54)

    b.place(
        d_rev_n,
        45.72,
        41.91,
        angle=0,
        ref_offset=(0.0, -2.54),
        val_offset=(0.0, 2.54),
        ref_justify="center",
        val_justify="center",
        ref_size=0.85,
        val_size=0.8,
    )
    _wire_pin_auto(b, d_rev_n, "1", pin_to_net, "left", length=2.54)
    _wire_pin_auto(b, d_rev_n, "2", pin_to_net, "right", length=2.54)

    c_bulk_p = mark(
        _find_connected(net_to_pins, meta, "+12V_PROT", lib_id="Device:C_Polarized")[0]
    )
    c_bulk_n = mark(
        _find_connected(net_to_pins, meta, "-12V_PROT", lib_id="Device:C_Polarized")[0]
    )
    _place_2pin_vertical(b, c_bulk_p, 58.42, 29.21, pin_to_net, top_net="+12V_PROT")
    _place_2pin_vertical(b, c_bulk_n, 58.42, 46.99, pin_to_net, top_net="GND")

    # 3x Ferrite beads (+12V_ANA, +12V_DIG, -12V_ANA)
    fb_p_ana = mark(
        _find_connected(net_to_pins, meta, "+12V_ANA", lib_id="Device:FerriteBead")[0]
    )
    fb_p_dig = mark(
        _find_connected(net_to_pins, meta, "+12V_DIG", lib_id="Device:FerriteBead")[0]
    )
    fb_m_ana = mark(
        _find_connected(net_to_pins, meta, "-12V_ANA", lib_id="Device:FerriteBead")[0]
    )
    for fy, fb_ref, left_net, right_net in [
        (24.13, fb_p_ana, "+12V_PROT", "+12V_ANA"),
        (33.02, fb_p_dig, "+12V_PROT", "+12V_DIG"),
        (41.91, fb_m_ana, "-12V_PROT", "-12V_ANA"),
    ]:
        n1 = pin_to_net.get((fb_ref, "1"), "")
        ang = 90 if n1 == left_net else 270
        b.place(
            fb_ref,
            73.66,
            fy,
            angle=ang,
            ref_offset=(0.0, -2.54),
            val_offset=(0.0, 2.54),
            ref_justify="center",
            val_justify="center",
            ref_size=0.85,
            val_size=0.75,
        )
        lp = "1" if ang == 90 else "2"
        rp = "2" if ang == 90 else "1"
        _wire_pin_auto(b, fb_ref, lp, pin_to_net, "left", length=2.54)
        _wire_pin_auto(b, fb_ref, rp, pin_to_net, "right", length=2.54)
        # Attach PWR_FLAG to each post-bead power rail (drives TL074 / TPS54302 power_in pins)
        px, py = b.pin(fb_ref, rp)
        b.pwr_flag(_grid(px + 2.54), _grid(py - 2.54), angle=0)
        b.wire((_grid(px + 2.54), py), (_grid(px + 2.54), _grid(py - 2.54)))

    # Local 10uF analog rail bulk caps
    c_ana_p = mark(
        _find_connected(net_to_pins, meta, "+12V_ANA", lib_id="Device:C", value="10uF")[
            0
        ]
    )
    c_ana_n = mark(
        _find_connected(net_to_pins, meta, "-12V_ANA", lib_id="Device:C", value="10uF")[
            0
        ]
    )
    _place_2pin_vertical(b, c_ana_p, 87.63, 27.94, pin_to_net, top_net="+12V_ANA")
    _place_2pin_vertical(b, c_ana_n, 87.63, 45.72, pin_to_net, top_net="GND")

    # TPS54302DDCR Buck (+12V_DIG -> +5V_BUCK)
    u_buck = mark(_find_by_lib(meta, "Regulator_Switching:TPS54302")[0])
    b.place(
        u_buck,
        40.64,
        71.12,
        ref_offset=(0.0, -7.62),
        val_offset=(0.0, -5.08),
        ref_justify="center",
        val_justify="center",
        ref_size=0.9,
        val_size=0.8,
    )
    _wire_pin_auto(b, u_buck, "3", pin_to_net, "left", length=2.54)  # VIN
    _wire_pin_auto(b, u_buck, "5", pin_to_net, "left", length=2.54)  # EN
    _wire_pin_auto(b, u_buck, "1", pin_to_net, "down", length=2.54)  # GND
    _wire_pin_auto(b, u_buck, "6", pin_to_net, "right", length=2.54)  # BOOT
    _wire_pin_auto(b, u_buck, "2", pin_to_net, "right", length=2.54)  # SW
    _wire_pin_auto(b, u_buck, "4", pin_to_net, "right", length=2.54)  # FB

    # Buck input caps (2x 10uF + 100nF)
    buck_in_caps = [
        mark(r)
        for r in _find_connected(net_to_pins, meta, "+12V_DIG", lib_id="Device:C")
    ]
    _place_decoupling_strip(b, buck_in_caps, 20.32, 71.12, 5.08, pin_to_net, "+12V_DIG")

    # Buck BOOT cap, 10uH inductor, FB divider (75k / 10k), output caps (2x 22uF + 100nF)
    c_boot = mark(_find_connected(net_to_pins, meta, "BUCK_BOOT", lib_id="Device:C")[0])
    _place_2pin_vertical(b, c_boot, 59.69, 64.77, pin_to_net, top_net="BUCK_BOOT")

    l_buck = mark(_find_by_lib(meta, "Device:L")[0])
    n1 = pin_to_net.get((l_buck, "1"), "")
    l_ang = 90 if n1 == "BUCK_SW" else 270
    b.place(
        l_buck,
        71.12,
        66.04,
        angle=l_ang,
        ref_offset=(0.0, -2.54),
        val_offset=(0.0, 2.54),
        ref_justify="center",
        val_justify="center",
        ref_size=0.85,
        val_size=0.8,
    )
    _wire_pin_auto(
        b, l_buck, "1" if l_ang == 90 else "2", pin_to_net, "left", length=2.54
    )
    _wire_pin_auto(
        b, l_buck, "2" if l_ang == 90 else "1", pin_to_net, "right", length=2.54
    )

    r_fb_top = mark(
        _find_connected(net_to_pins, meta, "BUCK_FB", lib_id="Device:R", value="75K")[0]
    )
    r_fb_bot = mark(
        _find_connected(net_to_pins, meta, "BUCK_FB", lib_id="Device:R", value="10K")[0]
    )
    _place_2pin_vertical(b, r_fb_top, 67.31, 78.74, pin_to_net, top_net="+5V_BUCK")
    _place_2pin_vertical(b, r_fb_bot, 76.2, 78.74, pin_to_net, top_net="BUCK_FB")

    buck_out_caps = [
        mark(r)
        for r in _find_connected(net_to_pins, meta, "+5V_BUCK", lib_id="Device:C")
    ]
    _place_decoupling_strip(
        b, buck_out_caps, 86.36, 71.12, 5.08, pin_to_net, "+5V_BUCK"
    )

    # USB VBUS polyfuse (F1) + Dual-Schottky OR-ing (D3, D4) + ME6211C33M5 LDO
    f_vbus = mark(_find_by_lib(meta, "Device:Polyfuse")[0])
    fn1 = pin_to_net.get((f_vbus, "1"), "")
    f_ang = 90 if fn1 == "VBUS_RAW" else 270
    b.place(
        f_vbus,
        106.68,
        25.4,
        angle=f_ang,
        ref_offset=(0.0, -2.54),
        val_offset=(0.0, 2.54),
        ref_justify="center",
        val_justify="center",
        ref_size=0.85,
        val_size=0.8,
    )
    _wire_pin_auto(
        b, f_vbus, "1" if f_ang == 90 else "2", pin_to_net, "left", length=2.54
    )
    _wire_pin_auto(
        b, f_vbus, "2" if f_ang == 90 else "1", pin_to_net, "right", length=2.54
    )

    d_or_usb = mark(
        _find_connected(net_to_pins, meta, "VBUS_FUSED", lib_id="Device:D_Schottky")[0]
    )
    d_or_buck = mark(
        _find_connected(net_to_pins, meta, "+5V_BUCK", lib_id="Device:D_Schottky")[0]
    )
    b.place(
        d_or_usb,
        127.0,
        25.4,
        angle=180,
        ref_offset=(0.0, -2.54),
        val_offset=(0.0, 2.54),
        ref_justify="center",
        val_justify="center",
        ref_size=0.85,
        val_size=0.8,
    )
    _wire_pin_auto(b, d_or_usb, "2", pin_to_net, "left", length=2.54)
    _wire_pin_auto(b, d_or_usb, "1", pin_to_net, "right", length=2.54)

    b.place(
        d_or_buck,
        127.0,
        35.56,
        angle=180,
        ref_offset=(0.0, -2.54),
        val_offset=(0.0, 2.54),
        ref_justify="center",
        val_justify="center",
        ref_size=0.85,
        val_size=0.8,
    )
    _wire_pin_auto(b, d_or_buck, "2", pin_to_net, "left", length=2.54)
    _wire_pin_auto(b, d_or_buck, "1", pin_to_net, "right", length=2.54)
    px, py = b.pin(d_or_buck, "1")
    b.pwr_flag(_grid(px + 2.54), _grid(py + 2.54), angle=180)
    b.wire((_grid(px + 2.54), py), (_grid(px + 2.54), _grid(py + 2.54)))

    u_ldo = mark(_find_by_lib(meta, "Regulator_Linear:ME6211C33M5")[0])
    b.place(
        u_ldo,
        121.92,
        66.04,
        ref_offset=(0.0, -7.62),
        val_offset=(0.0, -5.08),
        ref_justify="center",
        val_justify="center",
        ref_size=0.9,
        val_size=0.8,
    )
    _wire_pin_auto(b, u_ldo, "1", pin_to_net, "left", length=2.54)
    _wire_pin_auto(b, u_ldo, "3", pin_to_net, "left", length=2.54)
    _wire_pin_auto(b, u_ldo, "2", pin_to_net, "down", length=2.54)
    b.no_connect(b.pin(u_ldo, "4"))
    _wire_pin_auto(b, u_ldo, "5", pin_to_net, "right", length=2.54)

    c_ldo_in = mark(_find_connected(net_to_pins, meta, "+5V_OR", lib_id="Device:C")[0])
    _place_2pin_vertical(b, c_ldo_in, 107.95, 67.31, pin_to_net, top_net="+5V_OR")

    ldo_out_caps = [
        mark(r)
        for r in _find_connected(
            net_to_pins, meta, "VDD_3V3", lib_id="Device:C", value="10uF"
        )
    ]
    vdd_1u_caps = _find_connected(
        net_to_pins, meta, "VDD_3V3", lib_id="Device:C", value="1uF"
    )
    # Put 1x 1uF + 2x 10uF at LDO output; reserve 1x 1uF for MCU VCCA
    if vdd_1u_caps:
        ldo_out_caps.insert(0, mark(vdd_1u_caps[0]))
    _place_decoupling_strip(b, ldo_out_caps, 138.43, 68.58, 5.08, pin_to_net, "VDD_3V3")

    # =======================================================================
    # ZONE 2: USB-C ISP, CH340X & SWD (X: 158.75..261.62, Y: 15.24..93.98)
    # =======================================================================
    b.section_box(
        "2. USB-C ONE-CLICK UART ISP (CH340X), ESD & 5-PIN SWD",
        158.75,
        15.24,
        261.62,
        93.98,
        title_size=1.4,
    )

    j_usb = mark(_find_by_lib(meta, "Connector:USB_C_Receptacle_USB2.0_16P")[0])
    b.place(
        j_usb,
        172.72,
        43.18,
        ref_offset=(0.0, -21.59),
        val_offset=(0.0, -19.05),
        ref_justify="center",
        val_justify="center",
        ref_size=0.9,
        val_size=0.8,
    )
    _wire_pin_auto(
        b, j_usb, "A4", pin_to_net, "right", length=2.54
    )  # VBUS (stacked A4/B4/A9/B9)
    _wire_pin_auto(b, j_usb, "A5", pin_to_net, "right", length=2.54)  # CC1
    _wire_pin_auto(b, j_usb, "B5", pin_to_net, "right", length=2.54)  # CC2
    _wire_pin_auto(b, j_usb, "A7", pin_to_net, "right", length=2.54)  # D-
    _wire_pin_auto(b, j_usb, "B7", pin_to_net, "right", length=2.54)  # D-
    _wire_pin_auto(b, j_usb, "A6", pin_to_net, "right", length=2.54)  # D+
    _wire_pin_auto(b, j_usb, "B6", pin_to_net, "right", length=2.54)  # D+
    b.no_connect(b.pin(j_usb, "A8"))
    b.no_connect(b.pin(j_usb, "B8"))
    _wire_pin_auto(
        b, j_usb, "A1", pin_to_net, "down", length=2.54
    )  # GND (stacked A1/B1/A12/B12)
    _wire_pin_auto(b, j_usb, "SH", pin_to_net, "down", length=2.54)  # SHIELD

    # USB CC1/CC2 5.1k pull-downs & shield RC (1M || 10nF || 0R_DNP)
    cc_res = [mark(r) for r in _find_by_lib(meta, "Device:R", value="5K1")]
    for idx, r_cc in enumerate(cc_res):
        n_sig = (
            pin_to_net[(r_cc, "1")]
            if pin_to_net[(r_cc, "2")] == "GND"
            else pin_to_net[(r_cc, "2")]
        )
        _place_2pin_vertical(
            b, r_cc, 195.58 + idx * 6.35, 31.75, pin_to_net, top_net=n_sig
        )

    sh_parts = [
        mark(r)
        for r in _find_connected(net_to_pins, meta, "USB_SHIELD", exclude={j_usb})
    ]
    for idx, sp in enumerate(sh_parts):
        _place_2pin_vertical(
            b, sp, 165.1 + idx * 6.35, 81.28, pin_to_net, top_net="USB_SHIELD"
        )

    # USBLC6-2SC6 ESD
    u_esd = mark(_find_by_lib(meta, "Power_Protection:USBLC6-2SC6")[0])
    b.place(
        u_esd,
        200.66,
        54.61,
        ref_offset=(0.0, -7.62),
        val_offset=(0.0, 10.16),
        ref_justify="center",
        val_justify="center",
        ref_size=0.85,
        val_size=0.75,
    )
    _wire_pin_auto(b, u_esd, "1", pin_to_net, "left", length=2.54)
    _wire_pin_auto(b, u_esd, "3", pin_to_net, "left", length=2.54)
    _wire_pin_auto(b, u_esd, "6", pin_to_net, "right", length=2.54)
    _wire_pin_auto(b, u_esd, "4", pin_to_net, "right", length=2.54)
    _wire_pin_auto(b, u_esd, "5", pin_to_net, "up", length=2.54)
    _wire_pin_auto(b, u_esd, "2", pin_to_net, "down", length=2.54)

    # CH340X USB-UART bridge (3.3V mode)
    u_ch340 = mark(_find_by_lib(meta, "K8_SEQ:CH340X_3V3")[0])
    b.place(
        u_ch340,
        224.79,
        43.18,
        ref_offset=(0.0, -19.05),
        val_offset=(0.0, -16.51),
        ref_justify="center",
        val_justify="center",
        ref_size=0.9,
        val_size=0.8,
    )
    _wire_pin_auto(b, u_ch340, "1", pin_to_net, "left", length=2.54)  # UD+
    _wire_pin_auto(b, u_ch340, "2", pin_to_net, "left", length=2.54)  # UD-
    _wire_pin_auto(b, u_ch340, "3", pin_to_net, "down", length=2.54)  # GND
    _wire_pin_auto(b, u_ch340, "7", pin_to_net, "up", length=2.54)  # VCC
    b.wire(
        b.pin(u_ch340, "10"),
        (_grid(b.pin(u_ch340, "10")[0]), _grid(b.pin(u_ch340, "7")[1] - 2.54)),
    )
    b.wire(
        (_grid(b.pin(u_ch340, "7")[0]), _grid(b.pin(u_ch340, "7")[1] - 2.54)),
        (_grid(b.pin(u_ch340, "10")[0]), _grid(b.pin(u_ch340, "7")[1] - 2.54)),
    )
    _wire_pin_auto(
        b, u_ch340, "8", pin_to_net, "right", length=2.54
    )  # TXD -> USART1_RX
    _wire_pin_auto(
        b, u_ch340, "9", pin_to_net, "right", length=2.54
    )  # RXD <- USART1_TX
    _wire_pin_auto(b, u_ch340, "5", pin_to_net, "right", length=2.54)  # ~CTS -> GND
    _wire_pin_auto(
        b, u_ch340, "6", pin_to_net, "right", length=2.54
    )  # TNOW/DTR# -> BOOT0
    _wire_pin_auto(b, u_ch340, "4", pin_to_net, "right", length=2.54)  # ~RTS -> 1.5k

    # 1.5k RTS isolation & 4.7k BOOT0 pull-down
    r_rts = mark(_find_by_lib(meta, "Device:R", value="1K5")[0])
    r_boot_pd = mark(_find_by_lib(meta, "Device:R", value="4K7")[0])
    _place_2pin_vertical(b, r_rts, 245.11, 63.5, pin_to_net, top_net="NRST")
    _place_2pin_vertical(b, r_boot_pd, 254.0, 63.5, pin_to_net, top_net="BOOT0")

    # 5-pin SWD header (J3)
    j_swd = mark(_find_by_lib(meta, "Connector_Generic:Conn_01x05")[0])
    b.place(
        j_swd,
        255.27,
        34.29,
        ref_offset=(0.0, -7.62),
        val_offset=(0.0, 8.89),
        ref_justify="center",
        val_justify="center",
        ref_size=0.9,
        val_size=0.8,
    )
    for pnum in ("1", "2", "3", "4", "5"):
        _wire_pin_auto(b, j_swd, pnum, pin_to_net, "left", length=2.54)

    # Rear SMD RST & BOOT0 buttons
    sw_smd = [
        mark(r) for r in _find_by_lib(meta, "Switch:SW_Push", value="TS-1187A-B-A-B")
    ]
    for idx, sw_r in enumerate(sw_smd):
        sx = _grid(208.28 + idx * 25.4)
        b.place(
            sw_r,
            sx,
            81.28,
            ref_offset=(0.0, -3.81),
            val_offset=(0.0, 3.81),
            ref_justify="center",
            val_justify="center",
            ref_size=0.85,
            val_size=0.75,
        )
        _wire_pin_auto(b, sw_r, "1", pin_to_net, "left", length=2.54)
        _wire_pin_auto(b, sw_r, "2", pin_to_net, "right", length=2.54)

    # =======================================================================
    # ZONE 3: TRS-A MIDI I/O & ANALOG SYNC INPUTS (X: 265.43..403.86, Y: 15.24..93.98)
    # =======================================================================
    b.section_box(
        "3. TRS TYPE A MIDI I/O (TLP2361 / 74HC14D) & ANALOG SYNC INPUTS",
        265.43,
        15.24,
        403.86,
        93.98,
        title_size=1.4,
    )

    # MIDI IN (A-7897 + 220R + 1N4148WS + TLP2361)
    j_midi_in = mark(
        next(
            r
            for r in _find_by_lib(meta, "Connector_Audio:AudioJack3_SwitchTR")
            if meta[r].fields.get("Silkscreen") == "MIDI_IN"
        )
    )
    b.place(
        j_midi_in,
        274.32,
        31.75,
        ref_offset=(0.0, -7.62),
        val_offset=(0.0, 10.16),
        ref_justify="center",
        val_justify="center",
        ref_size=0.85,
        val_size=0.75,
    )
    for pn in ("S", "R", "RN", "T", "TN"):
        _wire_pin_auto(b, j_midi_in, pn, pin_to_net, "right", length=2.54)

    r_mi = mark(
        _find_connected(net_to_pins, meta, "MIDI_IN_OPTO_A", lib_id="Device:R")[0]
    )
    d_mi = mark(_find_by_lib(meta, "Device:D", value="1N4148WS")[0])
    u_opto = mark(_find_by_lib(meta, "Isolator:TLP2310")[0])

    rn1 = pin_to_net.get((r_mi, "1"), "")
    r_ang = 270 if rn1 == "MIDI_IN_OPTO_A" else 90
    b.place(
        r_mi,
        293.37,
        29.21,
        angle=r_ang,
        ref_offset=(0.0, -2.54),
        val_offset=(0.0, 2.54),
        ref_justify="center",
        val_justify="center",
        ref_size=0.85,
        val_size=0.75,
    )
    _wire_pin_auto(
        b, r_mi, "1" if r_ang == 90 else "2", pin_to_net, "left", length=1.27
    )
    _wire_pin_auto(
        b, r_mi, "2" if r_ang == 90 else "1", pin_to_net, "right", length=1.27
    )

    b.place(
        d_mi,
        303.53,
        33.02,
        angle=270,
        ref_offset=(1.27, -1.27),
        val_offset=(1.27, 1.27),
        ref_size=0.8,
        val_size=0.75,
    )
    _wire_pin_auto(b, d_mi, "1", pin_to_net, "up", length=1.27)
    _wire_pin_auto(b, d_mi, "2", pin_to_net, "down", length=1.27)

    b.place(
        u_opto,
        321.31,
        33.02,
        ref_offset=(0.0, -12.7),
        val_offset=(0.0, 12.7),
        ref_justify="center",
        val_justify="center",
        ref_size=0.9,
        val_size=0.8,
    )
    _wire_pin_auto(b, u_opto, "1", pin_to_net, "left", length=2.54)
    _wire_pin_auto(b, u_opto, "3", pin_to_net, "left", length=2.54)
    _wire_pin_auto(b, u_opto, "6", pin_to_net, "up", length=2.54)
    _wire_pin_auto(b, u_opto, "4", pin_to_net, "down", length=2.54)
    _wire_pin_auto(b, u_opto, "5", pin_to_net, "right", length=2.54)

    # MIDI OUT (74HC14 units 5 & 6 + 10R/33R + A-7897)
    u_sch = mark(_find_by_lib(meta, "74xx:74HC14")[0])
    b.place(
        u_sch,
        276.86,
        66.04,
        unit=5,
        ref_offset=(0.0, -5.08),
        val_offset=(0.0, 5.08),
        ref_justify="center",
        val_justify="center",
        ref_size=0.85,
        val_size=0.75,
    )
    b.place(
        u_sch,
        297.18,
        66.04,
        unit=6,
        ref_offset=(0.0, -5.08),
        val_offset=(0.0, 5.08),
        ref_justify="center",
        val_justify="center",
        ref_size=0.85,
        val_size=0.75,
    )
    _wire_pin_auto(b, u_sch, "11", pin_to_net, "left", length=2.54)
    b.wire(b.pin(u_sch, "10"), b.pin(u_sch, "13"))
    _wire_pin_auto(b, u_sch, "12", pin_to_net, "right", length=2.54)

    r_mo_tip = mark(_find_by_lib(meta, "Device:R", value="33R")[0])
    r_mo_ring = mark(_find_by_lib(meta, "Device:R", value="10R")[0])
    for ry, r_m in [(63.5, r_mo_ring), (71.12, r_mo_tip)]:
        n1 = pin_to_net.get((r_m, "1"), "")
        ang = 90 if n1 in ("VDD_3V3", "MIDI_TX_BUF") else 270
        b.place(
            r_m,
            314.96,
            ry,
            angle=ang,
            ref_offset=(0.0, -2.54),
            val_offset=(0.0, 2.54),
            ref_justify="center",
            val_justify="center",
            ref_size=0.85,
            val_size=0.75,
        )
        _wire_pin_auto(
            b, r_m, "1" if ang == 90 else "2", pin_to_net, "left", length=1.27
        )
        _wire_pin_auto(
            b, r_m, "2" if ang == 90 else "1", pin_to_net, "right", length=1.27
        )

    j_midi_out = mark(
        next(
            r
            for r in _find_by_lib(meta, "Connector_Audio:AudioJack3_SwitchTR")
            if meta[r].fields.get("Silkscreen") == "MIDI_OUT"
        )
    )
    b.place(
        j_midi_out,
        332.74,
        67.31,
        mirror="y",
        ref_offset=(0.0, -7.62),
        val_offset=(0.0, 10.16),
        ref_justify="center",
        val_justify="center",
        ref_size=0.85,
        val_size=0.75,
    )
    for pn in ("S", "R", "RN", "T", "TN"):
        _wire_pin_auto(b, j_midi_out, pn, pin_to_net, "left", length=2.54)

    # CLK IN (units 1,2) & RST/RUN IN (units 3,4) + 74HC14 Power unit (unit 7)
    for row_idx, (sig, u_a, u_b, p_in1, p_out1, p_in2, p_out2) in enumerate(
        [
            ("CLK_IN", 1, 2, "1", "2", "3", "4"),
            ("RST_IN", 3, 4, "5", "6", "9", "8"),
        ]
    ):
        ry = _grid(27.94 + row_idx * 27.94)
        j_s = mark(
            next(
                r
                for r in _find_by_lib(meta, "Connector_Audio:AudioJack2_SwitchT")
                if meta[r].fields.get("Silkscreen") == sig
            )
        )
        b.place(
            j_s,
            345.44,
            ry,
            ref_offset=(0.0, -5.08),
            val_offset=(0.0, 5.08),
            ref_justify="center",
            val_justify="center",
            ref_size=0.85,
            val_size=0.75,
        )
        for pn in ("S", "T", "TN"):
            _wire_pin_auto(b, j_s, pn, pin_to_net, "right", length=1.27)

        r_pd = mark(
            _find_connected(
                net_to_pins, meta, f"{sig}_RAW", lib_id="Device:R", value="100K"
            )[0]
        )
        r_ser = mark(
            _find_connected(
                net_to_pins, meta, f"{sig}_RAW", lib_id="Device:R", value="10K"
            )[0]
        )
        d_cl = mark(
            _find_connected(net_to_pins, meta, f"{sig}_CLAMP", lib_id="Diode:BAT54S")[0]
        )

        _place_2pin_vertical(
            b, r_pd, 355.6, _grid(ry + 5.08), pin_to_net, top_net=f"{sig}_RAW"
        )
        n1 = pin_to_net.get((r_ser, "1"), "")
        ang = 90 if n1 == f"{sig}_RAW" else 270
        b.place(
            r_ser,
            361.95,
            ry,
            angle=ang,
            ref_offset=(0.0, -2.54),
            val_offset=(0.0, 2.54),
            ref_justify="center",
            val_justify="center",
            ref_size=0.8,
            val_size=0.75,
        )
        _wire_pin_auto(
            b, r_ser, "1" if ang == 90 else "2", pin_to_net, "left", length=1.27
        )
        _wire_pin_auto(
            b, r_ser, "2" if ang == 90 else "1", pin_to_net, "right", length=1.27
        )

        b.place(
            d_cl,
            369.57,
            _grid(ry + 3.81),
            angle=90,
            ref_offset=(2.54, -2.54),
            val_offset=(2.54, 2.54),
            ref_size=0.8,
            val_size=0.75,
        )
        _wire_pin_auto(b, d_cl, "2", pin_to_net, "up", length=1.27)
        _wire_pin_auto(b, d_cl, "1", pin_to_net, "down", length=1.27)
        _wire_pin_auto(b, d_cl, "3", pin_to_net, "right", length=1.27)

        b.place(
            u_sch,
            381.0,
            ry,
            unit=u_a,
            ref_offset=(0.0, -5.08),
            val_offset=(0.0, 5.08),
            ref_justify="center",
            val_justify="center",
            ref_size=0.8,
            val_size=0.75,
        )
        b.place(
            u_sch,
            396.24,
            ry,
            unit=u_b,
            ref_offset=(0.0, -5.08),
            val_offset=(0.0, 5.08),
            ref_justify="center",
            val_justify="center",
            ref_size=0.8,
            val_size=0.75,
        )
        _wire_pin_auto(b, u_sch, p_in1, pin_to_net, "left", length=1.27)
        b.wire(b.pin(u_sch, p_out1), b.pin(u_sch, p_in2))
        _wire_pin_auto(b, u_sch, p_out2, pin_to_net, "right", length=1.27)

    # 74HC14 power unit (unit 7) + Mounting Holes H1, H2
    b.place(
        u_sch,
        363.22,
        80.01,
        unit=7,
        ref_offset=(2.54, -2.54),
        val_offset=(2.54, 2.54),
        ref_size=0.85,
        val_size=0.75,
    )
    _wire_pin_auto(b, u_sch, "14", pin_to_net, "up", length=1.27)
    _wire_pin_auto(b, u_sch, "7", pin_to_net, "down", length=1.27)

    mholes = [mark(r) for r in _find_by_lib(meta, "Mechanical:MountingHole")]
    for idx, mh in enumerate(mholes):
        b.place(
            mh,
            _grid(375.92 + idx * 15.24),
            81.28,
            ref_offset=(0.0, -2.54),
            val_offset=(0.0, 2.54),
            ref_justify="center",
            val_justify="center",
            ref_size=0.8,
            val_size=0.75,
        )

    # =======================================================================
    # ZONE 4: MCU CORE (PY32F040C1BT6), HSE, POTS & ENCODER (X: 15.24..128.27, Y: 97.79..187.96)
    # =======================================================================
    b.section_box(
        "4. PY32F040C1BT6 MCU CORE, 8 MHz HSE, 3x POTS & PARAM ENCODER",
        15.24,
        97.79,
        128.27,
        187.96,
        title_size=1.4,
    )

    u_mcu = mark(_find_by_lib(meta, "K8_SEQ:PY32F040C1BT6")[0])
    b.place(
        u_mcu,
        46.99,
        138.43,
        ref_offset=(0.0, -35.56),
        val_offset=(0.0, 35.56),
        ref_justify="center",
        val_justify="center",
        ref_size=1.0,
        val_size=0.9,
    )
    left_mcu_pins = [
        "9",
        "24",
        "48",
        "5",
        "6",
        "7",
        "44",
        "34",
        "37",
        "30",
        "31",
        "12",
        "13",
        "10",
        "11",
        "14",
        "15",
        "20",
        "21",
        "32",
        "33",
        "8",
        "23",
        "47",
    ]
    right_mcu_pins = [
        "16",
        "17",
        "18",
        "19",
        "25",
        "26",
        "27",
        "28",
        "29",
        "39",
        "40",
        "41",
        "42",
        "43",
        "45",
        "46",
        "38",
        "1",
        "2",
        "3",
        "4",
        "22",
        "35",
        "36",
    ]
    for pnum in left_mcu_pins:
        _wire_pin_auto(b, u_mcu, pnum, pin_to_net, "left", length=3.81, size=0.8)
    for pnum in right_mcu_pins:
        _wire_pin_auto(b, u_mcu, pnum, pin_to_net, "right", length=3.81, size=0.8)

    # 8 MHz HSE crystal + 2x 33pF load caps + NRST 100nF cap + VCCA 1uF
    y_hse = mark(_find_by_lib(meta, "Device:Crystal")[0])
    b.place(
        y_hse,
        92.71,
        109.22,
        ref_offset=(0.0, -2.54),
        val_offset=(0.0, 2.54),
        ref_justify="center",
        val_justify="center",
        ref_size=0.85,
        val_size=0.8,
    )
    _wire_pin_auto(b, y_hse, "1", pin_to_net, "left", length=2.54)
    _wire_pin_auto(b, y_hse, "2", pin_to_net, "right", length=2.54)

    c_xtals = [mark(r) for r in _find_by_lib(meta, "Device:C", value="33pF")]
    for idx, cx_ref in enumerate(c_xtals):
        sig = (
            "HSE_IN"
            if pin_to_net[(cx_ref, "1")] == "HSE_IN"
            or pin_to_net[(cx_ref, "2")] == "HSE_IN"
            else "HSE_OUT"
        )
        _place_2pin_vertical(
            b, cx_ref, _grid(87.63 + idx * 10.16), 120.65, pin_to_net, top_net=sig
        )

    c_nrst = mark(_find_connected(net_to_pins, meta, "NRST", lib_id="Device:C")[0])
    _place_2pin_vertical(b, c_nrst, 111.76, 119.38, pin_to_net, top_net="NRST")

    c_vdda_1u = [mark(r) for r in vdd_1u_caps if r not in placed_refs]
    if c_vdda_1u:
        _place_2pin_vertical(
            b, c_vdda_1u[0], 120.65, 119.38, pin_to_net, top_net="VDD_3V3"
        )

    # 3x 10K Pots (TEMPO, SWING, PROB) + 3x 100nF wiper caps
    pots = [mark(r) for r in _find_by_lib(meta, "Device:R_Potentiometer")]
    for idx, p_ref in enumerate(pots):
        px = _grid(85.09 + idx * 15.24)
        b.place(
            p_ref,
            px,
            142.24,
            mirror="x",
            ref_offset=(-2.54, -2.54),
            val_offset=(-2.54, 2.54),
            ref_justify="right",
            val_justify="right",
            ref_size=0.85,
            val_size=0.75,
        )
        _wire_pin_auto(b, p_ref, "3", pin_to_net, "up", length=1.27)
        _wire_pin_auto(b, p_ref, "1", pin_to_net, "down", length=1.27)
        _wire_pin_auto(b, p_ref, "2", pin_to_net, "right", length=1.27)
        wiper_net = pin_to_net[(p_ref, "2")]
        c_pot = mark(
            _find_connected(net_to_pins, meta, wiper_net, lib_id="Device:C")[0]
        )
        _place_2pin_vertical(
            b, c_pot, _grid(px + 6.35), 146.05, pin_to_net, top_net=wiper_net
        )

    # Alpha EC11 push-encoder + 2x 10k pull-ups + 2x 10nF debounce caps
    enc = mark(_find_by_lib(meta, "Device:RotaryEncoder_Switch")[0])
    b.place(
        enc,
        95.25,
        168.91,
        ref_offset=(0.0, -6.35),
        val_offset=(0.0, 6.35),
        ref_justify="center",
        val_justify="center",
        ref_size=0.85,
        val_size=0.75,
    )
    for pn, d in [
        ("A", "left"),
        ("C", "left"),
        ("B", "left"),
        ("S1", "right"),
        ("S2", "right"),
    ]:
        _wire_pin_auto(b, enc, pn, pin_to_net, d, length=2.54)

    for idx, enet in enumerate(("ENC_A", "ENC_B")):
        r_e = mark(_find_connected(net_to_pins, meta, enet, lib_id="Device:R")[0])
        c_e = mark(_find_connected(net_to_pins, meta, enet, lib_id="Device:C")[0])
        _place_2pin_vertical(
            b, r_e, _grid(111.76 + idx * 10.16), 163.83, pin_to_net, top_net="VDD_3V3"
        )
        _place_2pin_vertical(
            b, c_e, _grid(111.76 + idx * 10.16), 177.8, pin_to_net, top_net=enet
        )

    # =======================================================================
    # ZONE 5: ANALOG OUTPUTS (4x TRIG, CLK OUT, 4x ACC) & CV IN (X: 132.08..403.86, Y: 97.79..187.96)
    # =======================================================================
    b.section_box(
        "5. ANALOG OUTPUTS (3x TL074H: 4x TRIG, CLK OUT, 4x PWM ACC) & CV IN",
        132.08,
        97.79,
        403.86,
        187.96,
        title_size=1.4,
    )

    tl074s = [mark(r) for r in _find_by_lib(meta, "Amplifier_Operational:TL074")]
    # Place TL074 power units (unit 5) + 6x 100nF decoupling along top strip (Y=109.22)
    op_p_caps = [
        mark(r)
        for r in _find_connected(
            net_to_pins, meta, "+12V_ANA", lib_id="Device:C", value="100nF"
        )
    ]
    op_n_caps = [
        mark(r)
        for r in _find_connected(
            net_to_pins, meta, "-12V_ANA", lib_id="Device:C", value="100nF"
        )
    ]
    for idx, op_ref in enumerate(tl074s):
        ox = _grid(142.24 + idx * 35.56)
        b.place(
            op_ref,
            ox,
            109.22,
            unit=5,
            ref_offset=(2.54, -2.54),
            val_offset=(2.54, 2.54),
            ref_size=0.85,
            val_size=0.75,
        )
        _wire_pin_auto(b, op_ref, "4", pin_to_net, "up", length=1.27)
        _wire_pin_auto(b, op_ref, "11", pin_to_net, "down", length=1.27)
        if idx < len(op_p_caps):
            _place_2pin_vertical(
                b,
                op_p_caps[idx],
                _grid(ox + 12.7),
                109.22,
                pin_to_net,
                top_net="+12V_ANA",
            )
        if idx < len(op_n_caps):
            _place_2pin_vertical(
                b, op_n_caps[idx], _grid(ox + 20.32), 109.22, pin_to_net, top_net="GND"
            )

    # Map each TL074 unit (ref, unit) -> (out_pin, inv_pin, non_pin)
    unit_pin_map = {
        1: ("1", "2", "3"),
        2: ("7", "6", "5"),
        3: ("8", "9", "10"),
        4: ("14", "13", "12"),
    }
    placed_op_units: set[tuple[str, int]] = set()

    def _find_op_unit_by_out_net(out_net: str) -> tuple[str, int, str, str, str]:
        for ref, pin in net_to_pins.get(out_net, []):
            if ref in tl074s:
                for u, (po, pi, pn) in unit_pin_map.items():
                    if pin == po:
                        placed_op_units.add((ref, u))
                        return ref, u, po, pi, pn
        raise KeyError(f"No TL074 unit drives {out_net}")

    # Row 1 (Y=132.08): 5x Binary 3.2x outputs (BD/SD/FM/HH TRIG, CLK_OUT) + CV IN
    for idx, label in enumerate(
        ("BD_TRIG", "SD_TRIG", "FM_TRIG", "HH_TRIG", "CLK_OUT")
    ):
        cx = _grid(152.4 + idx * 43.18)
        cy = 132.08
        op_ref, unit, po, pi, pn = _find_op_unit_by_out_net(f"{label}_OP")
        b.place(
            op_ref,
            cx,
            cy,
            unit=unit,
            ref_offset=(0.0, -6.35),
            val_offset=(0.0, 6.35),
            ref_justify="center",
            val_justify="center",
            ref_size=0.8,
            val_size=0.7,
        )
        _wire_pin_auto(b, op_ref, pn, pin_to_net, "left", length=1.27)
        _wire_pin_auto(b, op_ref, pi, pin_to_net, "left", length=1.27)
        _wire_pin_auto(b, op_ref, po, pin_to_net, "right", length=1.27)

        r_g = mark(
            _find_connected(
                net_to_pins, meta, f"{label}_FB", lib_id="Device:R", value="10K"
            )[0]
        )
        r_f = mark(
            _find_connected(
                net_to_pins, meta, f"{label}_FB", lib_id="Device:R", value="22K"
            )[0]
        )
        r_out = mark(
            _find_connected(net_to_pins, meta, label, lib_id="Device:R", value="1K")[0]
        )
        j_out = mark(
            _find_connected(
                net_to_pins, meta, label, lib_id="Connector_Audio:AudioJack2_SwitchT"
            )[0]
        )

        _place_2pin_vertical(
            b,
            r_g,
            _grid(cx - 11.43),
            _grid(cy + 10.16),
            pin_to_net,
            top_net=f"{label}_FB",
        )
        _place_2pin_vertical(
            b,
            r_f,
            _grid(cx - 3.81),
            _grid(cy + 10.16),
            pin_to_net,
            top_net=f"{label}_OP",
        )
        _place_2pin_vertical(
            b,
            r_out,
            _grid(cx + 12.7),
            _grid(cy + 8.89),
            pin_to_net,
            top_net=f"{label}_OP",
        )
        b.place(
            j_out,
            _grid(cx + 20.32),
            cy,
            mirror="y",
            ref_offset=(0.0, -5.08),
            val_offset=(0.0, 5.08),
            ref_justify="center",
            val_justify="center",
            ref_size=0.8,
            val_size=0.7,
        )
        for jpn in ("S", "T", "TN"):
            _wire_pin_auto(b, j_out, jpn, pin_to_net, "left", length=1.27)

    # CV IN stage (right side of Row 1, X: 358..401, Y: 109..148)
    op_cv, u_cv, po_cv, pi_cv, pn_cv = _find_op_unit_by_out_net("CV_IN_BUF")
    j_cv = mark(
        _find_connected(
            net_to_pins, meta, "CV_IN_RAW", lib_id="Connector_Audio:AudioJack2_SwitchT"
        )[0]
    )
    r_cv_top = mark(_find_by_lib(meta, "Device:R", value="39K")[0])
    r_cv_bot = mark(_find_by_lib(meta, "Device:R", value="68K")[0])
    r_cv_ser = mark(
        _find_connected(net_to_pins, meta, "CV_IN_ADC", lib_id="Device:R", value="2K2")[
            0
        ]
    )
    d_cv_cl = mark(
        _find_connected(net_to_pins, meta, "CV_IN_ADC", lib_id="Diode:BAT54S")[0]
    )
    c_cv_aa = mark(
        _find_connected(
            net_to_pins, meta, "CV_IN_ADC", lib_id="Device:C", value="100nF"
        )[0]
    )

    b.place(
        j_cv,
        361.95,
        111.76,
        ref_offset=(0.0, -5.08),
        val_offset=(0.0, 5.08),
        ref_justify="center",
        val_justify="center",
        ref_size=0.8,
        val_size=0.7,
    )
    for jpn in ("S", "T", "TN"):
        _wire_pin_auto(b, j_cv, jpn, pin_to_net, "right", length=1.27)
    _place_2pin_vertical(b, r_cv_top, 377.19, 110.49, pin_to_net, top_net="CV_IN_RAW")
    _place_2pin_vertical(b, r_cv_bot, 386.08, 110.49, pin_to_net, top_net="CV_IN_DIV")
    b.place(
        op_cv,
        372.11,
        130.81,
        unit=u_cv,
        ref_offset=(0.0, -6.35),
        val_offset=(0.0, 6.35),
        ref_justify="center",
        val_justify="center",
        ref_size=0.8,
        val_size=0.7,
    )
    _wire_pin_auto(b, op_cv, pn_cv, pin_to_net, "left", length=1.27)
    b.wire_hv(
        b.pin(op_cv, pi_cv),
        (_grid(b.pin(op_cv, pi_cv)[0] - 1.27), _grid(b.pin(op_cv, po_cv)[1] + 5.08)),
    )
    b.wire(
        (_grid(b.pin(op_cv, pi_cv)[0] - 1.27), _grid(b.pin(op_cv, po_cv)[1] + 5.08)),
        (_grid(b.pin(op_cv, po_cv)[0] + 1.27), _grid(b.pin(op_cv, po_cv)[1] + 5.08)),
    )
    b.wire(
        (_grid(b.pin(op_cv, po_cv)[0] + 1.27), _grid(b.pin(op_cv, po_cv)[1] + 5.08)),
        (_grid(b.pin(op_cv, po_cv)[0] + 1.27), b.pin(op_cv, po_cv)[1]),
    )
    b.wire(
        b.pin(op_cv, po_cv),
        (_grid(b.pin(op_cv, po_cv)[0] + 2.54), b.pin(op_cv, po_cv)[1]),
    )
    b.label(
        "CV_IN_BUF",
        _grid(b.pin(op_cv, po_cv)[0] + 2.54),
        b.pin(op_cv, po_cv)[1],
        size=0.8,
        justify="left bottom",
    )

    _place_2pin_vertical(b, r_cv_ser, 388.62, 130.81, pin_to_net, top_net="CV_IN_BUF")
    _place_2pin_vertical(b, c_cv_aa, 396.24, 130.81, pin_to_net, top_net="CV_IN_ADC")
    b.place(
        d_cv_cl,
        396.24,
        111.76,
        angle=90,
        ref_offset=(2.54, -2.54),
        val_offset=(2.54, 2.54),
        ref_size=0.8,
        val_size=0.7,
    )
    _wire_pin_auto(b, d_cv_cl, "2", pin_to_net, "up", length=1.27)
    _wire_pin_auto(b, d_cv_cl, "1", pin_to_net, "down", length=1.27)
    _wire_pin_auto(b, d_cv_cl, "3", pin_to_net, "right", length=1.27)

    # Row 2 (Y=163.83): 4x Continuous ACC outputs (2-pole RC + 3.2x TL074H + jack)
    for idx, voice in enumerate(("BD", "SD", "FM", "HH")):
        label = f"{voice}_ACC"
        cx = _grid(161.29 + idx * 55.88)
        cy = 163.83

        # 2-pole RC filter left of op-amp
        r_rc1 = mark(
            _find_connected(net_to_pins, meta, f"{voice}_ACC_PWM", lib_id="Device:R")[0]
        )
        c_rc1 = mark(
            _find_connected(net_to_pins, meta, f"{voice}_ACC_RC1", lib_id="Device:C")[0]
        )
        r_rc2 = mark(
            _find_connected(net_to_pins, meta, f"{voice}_ACC_FILT", lib_id="Device:R")[
                0
            ]
        )
        c_rc2 = mark(
            _find_connected(net_to_pins, meta, f"{voice}_ACC_FILT", lib_id="Device:C")[
                0
            ]
        )

        _place_2pin_vertical(
            b,
            r_rc1,
            _grid(cx - 24.13),
            _grid(cy - 2.54),
            pin_to_net,
            top_net=f"{voice}_ACC_PWM",
        )
        _place_2pin_vertical(
            b,
            c_rc1,
            _grid(cx - 17.78),
            _grid(cy - 2.54),
            pin_to_net,
            top_net=f"{voice}_ACC_RC1",
        )
        _place_2pin_vertical(
            b,
            r_rc2,
            _grid(cx - 24.13),
            _grid(cy + 12.7),
            pin_to_net,
            top_net=f"{voice}_ACC_RC1",
        )
        _place_2pin_vertical(
            b,
            c_rc2,
            _grid(cx - 17.78),
            _grid(cy + 12.7),
            pin_to_net,
            top_net=f"{voice}_ACC_FILT",
        )

        op_ref, unit, po, pi, pn = _find_op_unit_by_out_net(f"{label}_OP")
        b.place(
            op_ref,
            cx,
            cy,
            unit=unit,
            ref_offset=(0.0, -6.35),
            val_offset=(0.0, 6.35),
            ref_justify="center",
            val_justify="center",
            ref_size=0.8,
            val_size=0.7,
        )
        _wire_pin_auto(b, op_ref, pn, pin_to_net, "left", length=1.27)
        _wire_pin_auto(b, op_ref, pi, pin_to_net, "left", length=1.27)
        _wire_pin_auto(b, op_ref, po, pin_to_net, "right", length=1.27)

        r_g = mark(
            _find_connected(
                net_to_pins, meta, f"{label}_FB", lib_id="Device:R", value="10K"
            )[0]
        )
        r_f = mark(
            _find_connected(
                net_to_pins, meta, f"{label}_FB", lib_id="Device:R", value="22K"
            )[0]
        )
        r_out = mark(
            _find_connected(net_to_pins, meta, label, lib_id="Device:R", value="1K")[0]
        )
        j_out = mark(
            _find_connected(
                net_to_pins, meta, label, lib_id="Connector_Audio:AudioJack2_SwitchT"
            )[0]
        )

        _place_2pin_vertical(
            b,
            r_g,
            _grid(cx - 5.08),
            _grid(cy + 12.7),
            pin_to_net,
            top_net=f"{label}_FB",
        )
        _place_2pin_vertical(
            b,
            r_f,
            _grid(cx + 2.54),
            _grid(cy + 12.7),
            pin_to_net,
            top_net=f"{label}_OP",
        )
        _place_2pin_vertical(
            b,
            r_out,
            _grid(cx + 12.7),
            _grid(cy + 11.43),
            pin_to_net,
            top_net=f"{label}_OP",
        )
        b.place(
            j_out,
            _grid(cx + 20.32),
            cy,
            mirror="y",
            ref_offset=(0.0, -5.08),
            val_offset=(0.0, 5.08),
            ref_justify="center",
            val_justify="center",
            ref_size=0.8,
            val_size=0.7,
        )
        for jpn in ("S", "T", "TN"):
            _wire_pin_auto(b, j_out, jpn, pin_to_net, "left", length=1.27)

    # 2x Spare TL074H GND followers (far right of Row 2)
    spare_idx = 0
    for op_ref in tl074s:
        for u in (1, 2, 3, 4):
            if (op_ref, u) not in placed_op_units:
                po, pi, pn = unit_pin_map[u]
                sy = _grid(157.48 + spare_idx * 17.78)
                b.place(
                    op_ref,
                    381.0,
                    sy,
                    unit=u,
                    ref_offset=(0.0, -6.35),
                    val_offset=(0.0, 6.35),
                    ref_justify="center",
                    val_justify="center",
                    ref_size=0.8,
                    val_size=0.7,
                )
                _wire_pin_auto(b, op_ref, pn, pin_to_net, "left", length=1.27)
                b.wire_hv(
                    b.pin(op_ref, pi),
                    (_grid(b.pin(op_ref, pi)[0] - 1.27), _grid(sy + 5.08)),
                )
                b.wire(
                    (_grid(b.pin(op_ref, pi)[0] - 1.27), _grid(sy + 5.08)),
                    (_grid(b.pin(op_ref, po)[0] + 1.27), _grid(sy + 5.08)),
                )
                b.wire_vh(
                    (_grid(b.pin(op_ref, po)[0] + 1.27), _grid(sy + 5.08)),
                    b.pin(op_ref, po),
                )
                spare_idx += 1

    # =======================================================================
    # ZONE 6: 7x 74HC595D LED & 7-SEGMENT OUTPUT CHAIN (X: 15.24..218.44, Y: 191.77..280.67)
    # =======================================================================
    b.section_box(
        "6. LED & 7-SEG OUTPUT CHAIN (7x 74HC595D, 24x A-1076 BI-COLOR LEDs, 3-DIGIT 7-SEG)",
        15.24,
        191.77,
        218.44,
        280.67,
        title_size=1.4,
    )

    sr595s = [mark(r) for r in _find_by_lib(meta, "74xx:74HC595")]
    # Place 7x 74HC595D in a clean horizontal row (Y=214.63)
    for idx, sr in enumerate(sr595s):
        sx = _grid(27.94 + idx * 27.94)
        b.place(
            sr,
            sx,
            214.63,
            ref_offset=(0.0, -17.78),
            val_offset=(0.0, 20.32),
            ref_justify="center",
            val_justify="center",
            ref_size=0.85,
            val_size=0.75,
        )
        for pnum in ("14", "11", "10", "12", "13"):
            _wire_pin_auto(b, sr, pnum, pin_to_net, "left", length=1.27, size=0.75)
        for pnum in ("15", "1", "2", "3", "4", "5", "6", "7", "9"):
            _wire_pin_auto(b, sr, pnum, pin_to_net, "right", length=1.27, size=0.75)
        _wire_pin_auto(b, sr, "16", pin_to_net, "up", length=1.27, size=0.75)
        _wire_pin_auto(b, sr, "8", pin_to_net, "down", length=1.27, size=0.75)

    # 24x (300R + A-1076 bi-color LED) in a clean 4-row x 6-col matrix (X: 22..154, Y: 242..276)
    leds = [mark(r) for r in _find_by_lib(meta, "Device:LED")]
    for idx, d_ref in enumerate(leds):
        col = idx % 6
        row = idx // 6
        lx = _grid(34.29 + col * 21.59)
        ly = _grid(243.84 + row * 10.16)
        # Find its series 300R resistor connected to pin 1 of the LED
        led_p1_net = pin_to_net[(d_ref, "1")]
        r_led = mark(
            _find_connected(
                net_to_pins, meta, led_p1_net, lib_id="Device:R", value="300R"
            )[0]
        )
        rn1 = pin_to_net[(r_led, "1")]
        r_ang = 270 if rn1 == led_p1_net else 90
        b.place(
            r_led,
            _grid(lx - 8.89),
            ly,
            angle=r_ang,
            ref_offset=(0.0, -2.54),
            val_offset=(0.0, 2.54),
            ref_justify="center",
            val_justify="center",
            ref_size=0.75,
            val_size=0.7,
        )
        b.place(
            d_ref,
            lx,
            ly,
            angle=0,
            ref_offset=(0.0, -2.54),
            val_offset=(0.0, 2.54),
            ref_justify="center",
            val_justify="center",
            ref_size=0.75,
            val_size=0.7,
        )
        # Wire resistor right pin directly to LED pin 1
        r_left_p = "1" if r_ang == 90 else "2"
        r_right_p = "2" if r_ang == 90 else "1"
        _wire_pin_auto(b, r_led, r_left_p, pin_to_net, "left", length=1.27, size=0.7)
        b.wire(b.pin(r_led, r_right_p), b.pin(d_ref, "1"))
        _wire_pin_auto(b, d_ref, "2", pin_to_net, "right", length=1.27, size=0.7)

    # 3-Digit 7-Segment Display (DS1) + 8x 220R + 3x MMBT3904 + 3x 2.2k (X: 158..216, Y: 240..278)
    ds_ref = mark(_find_by_lib(meta, "K8_SEQ:ESD-036UR3BW-CCS1")[0])
    b.place(
        ds_ref,
        185.42,
        256.54,
        ref_offset=(0.0, -13.97),
        val_offset=(0.0, 13.97),
        ref_justify="center",
        val_justify="center",
        ref_size=0.85,
        val_size=0.75,
    )
    for pn in ("11", "7", "4", "2", "1", "10", "5", "3"):
        seg_net = pin_to_net[(ds_ref, pn)]
        r_seg = mark(
            _find_connected(
                net_to_pins, meta, seg_net, lib_id="Device:R", value="220R"
            )[0]
        )
        px, py = b.pin(ds_ref, pn)
        rn1 = pin_to_net[(r_seg, "1")]
        r_ang = 270 if rn1 == seg_net else 90
        b.place(
            r_seg,
            _grid(px - 6.35),
            py,
            angle=r_ang,
            ref_offset=(0.0, -1.27),
            val_offset=(0.0, 1.27),
            ref_size=0.7,
            val_size=0.65,
            hide_val=True,
        )
        b.wire(b.pin(r_seg, "2" if r_ang == 90 else "1"), (px, py))
        _wire_pin_auto(
            b,
            r_seg,
            "1" if r_ang == 90 else "2",
            pin_to_net,
            "left",
            length=1.27,
            size=0.7,
        )
    b.no_connect(b.pin(ds_ref, "6"))

    for idx, cc_pin in enumerate(("12", "9", "8")):
        cc_net = pin_to_net[(ds_ref, cc_pin)]
        q_dig = mark(
            _find_connected(
                net_to_pins, meta, cc_net, lib_id="Transistor_BJT:MMBT3904"
            )[0]
        )
        base_net = pin_to_net[(q_dig, "1")]
        r_b = mark(
            _find_connected(
                net_to_pins, meta, base_net, lib_id="Device:R", value="2K2"
            )[0]
        )
        qx = _grid(205.74)
        qy = _grid(243.84 + idx * 15.24)
        b.place(
            q_dig,
            qx,
            qy,
            ref_offset=(3.81, -1.27),
            val_offset=(3.81, 1.27),
            ref_size=0.75,
            val_size=0.7,
        )
        _wire_pin_auto(b, ds_ref, cc_pin, pin_to_net, "right", length=1.27, size=0.7)
        _wire_pin_auto(b, q_dig, "3", pin_to_net, "up", length=1.27, size=0.7)
        _wire_pin_auto(b, q_dig, "2", pin_to_net, "down", length=1.27, size=0.7)
        _wire_pin_auto(b, q_dig, "1", pin_to_net, "left", length=1.27, size=0.7)
        _place_2pin_vertical(
            b, r_b, _grid(214.63), qy, pin_to_net, top_net=f"DIG{idx + 1}_EN"
        )

    # =======================================================================
    # ZONE 7: 4x 74HC165D BUTTON CHAIN + VDD_3V3 DECOUPLING BANK (X: 222.25..403.86, Y: 191.77..245.11 + X: 222.25..292.10, Y: 245.11..280.67)
    # =======================================================================
    b.section_box(
        "7. SWITCH INPUT CHAIN (4x 74HC165D, 24x TACT, EDIT/PERF TOGGLE) & 3.3V DECOUPLING",
        222.25,
        191.77,
        403.86,
        245.11,
        title_size=1.4,
    )

    sr165s = [mark(r) for r in _find_by_lib(meta, "74xx:74HC165")]
    # Place 4x 74HC165D side-by-side in X: 237..328, Y=218.44
    for idx, sr in enumerate(sr165s):
        sx = _grid(238.76 + idx * 30.48)
        b.place(
            sr,
            sx,
            218.44,
            ref_offset=(0.0, -24.13),
            val_offset=(0.0, 26.67),
            ref_justify="center",
            val_justify="center",
            ref_size=0.85,
            val_size=0.75,
        )
        for pnum in ("10", "11", "12", "13", "14", "3", "4", "5", "6", "1", "2", "15"):
            _wire_pin_auto(b, sr, pnum, pin_to_net, "left", length=1.27, size=0.7)
        _wire_pin_auto(b, sr, "9", pin_to_net, "right", length=1.27, size=0.75)
        b.no_connect(b.pin(sr, "7"))
        _wire_pin_auto(b, sr, "16", pin_to_net, "up", length=1.27, size=0.75)
        _wire_pin_auto(b, sr, "8", pin_to_net, "down", length=1.27, size=0.75)

    # 24x A-5146 tact switches + 24x 10K pull-ups:
    # 12 switches right of 74HC165s (X: 348..400, Y: 198..242) + 12 switches below (X: 226..290, Y: 250..278)
    tacts = [
        mark(r) for r in _find_by_lib(meta, "Switch:SW_Push", value="TACT_6x6_9.5mm")
    ]
    for idx, sw in enumerate(tacts):
        sw_net = (
            pin_to_net[(sw, "1")]
            if pin_to_net[(sw, "2")] == "GND"
            else pin_to_net[(sw, "2")]
        )
        r_pu = mark(
            _find_connected(net_to_pins, meta, sw_net, lib_id="Device:R", value="10K")[
                0
            ]
        )
        if idx < 12:
            col = idx % 3
            row = idx // 3
            sx = _grid(355.6 + col * 19.05)
            sy = _grid(200.66 + row * 12.7)
        else:
            k = idx - 12
            col = k % 4
            row = k // 4
            sx = _grid(232.41 + col * 17.78)
            sy = _grid(252.73 + row * 11.43)
        b.place(
            sw,
            sx,
            sy,
            ref_offset=(0.0, -2.54),
            val_offset=(0.0, 2.54),
            ref_justify="center",
            val_justify="center",
            ref_size=0.7,
            val_size=0.65,
            hide_val=True,
        )
        p_sig = "1" if pin_to_net[(sw, "1")] == sw_net else "2"
        p_gnd = "2" if p_sig == "1" else "1"
        _wire_pin_auto(b, sw, p_sig, pin_to_net, "left", length=1.27, size=0.7)
        _wire_pin_auto(b, sw, p_gnd, pin_to_net, "right", length=1.27, size=0.7)
        # Pull-up resistor cleanly offset 8.89 mm left of switch center (zero stub overlap)
        _place_2pin_vertical(
            b,
            r_pu,
            _grid(sx - 8.89),
            sy,
            pin_to_net,
            top_net="VDD_3V3",
            ref_size=0.7,
            val_size=0.65,
            stub_len=1.27,
        )

    # EDIT/PERF toggle (A-6087) + pull-up + ENC_SW pull-up (left of title block, Y=279)
    sw_mode = mark(_find_by_lib(meta, "Switch:SW_SPDT")[0])
    r_mode_pu = mark(
        _find_connected(
            net_to_pins, meta, "SW_EDIT_PERF", lib_id="Device:R", value="10K"
        )[0]
    )
    r_enc_sw_pu = mark(
        _find_connected(net_to_pins, meta, "SW_ENC", lib_id="Device:R", value="10K")[0]
    )
    b.place(
        sw_mode,
        281.94,
        241.3,
        ref_offset=(0.0, -5.08),
        val_offset=(0.0, 5.08),
        ref_justify="center",
        val_justify="center",
        ref_size=0.8,
        val_size=0.7,
    )
    _wire_pin_auto(b, sw_mode, "1", pin_to_net, "right", length=1.27)
    _wire_pin_auto(b, sw_mode, "2", pin_to_net, "left", length=1.27)
    b.no_connect(b.pin(sw_mode, "3"))
    _place_2pin_vertical(
        b,
        r_mode_pu,
        270.51,
        241.3,
        pin_to_net,
        top_net="VDD_3V3",
        ref_size=0.75,
        val_size=0.7,
    )
    _place_2pin_vertical(
        b,
        r_enc_sw_pu,
        261.62,
        241.3,
        pin_to_net,
        top_net="VDD_3V3",
        ref_size=0.75,
        val_size=0.7,
    )

    # Remaining VDD_3V3 100nF digital decoupling bank (MCU + CH340X + 7x 74HC595 + 4x 74HC165 + 74HC14 + TLP2361)
    # Split cleanly into two non-overlapping strips: Zone 1 bottom-right (8 caps) + Zone 4 bottom-left (9 caps)
    rem_3v3_caps = [
        mark(r)
        for r in _find_connected(
            net_to_pins, meta, "VDD_3V3", lib_id="Device:C", value="100nF"
        )
        if r not in placed_refs
    ]
    _place_decoupling_strip(
        b, rem_3v3_caps[:8], 106.68, 86.36, 5.08, pin_to_net, "VDD_3V3"
    )
    _place_decoupling_strip(
        b, rem_3v3_caps[8:], 22.86, 179.07, 5.08, pin_to_net, "VDD_3V3"
    )

    # 18x DNP Bring-Up Test Points (TP1..TP18) arranged neatly in 2 rows of 9
    tp_refs = sorted(
        (r for r in meta if r.startswith("TP")),
        key=lambda r: int(r[2:]) if r[2:].isdigit() else 999,
    )
    for idx, tp_ref in enumerate(tp_refs):
        mark(tp_ref)
        col = idx % 9
        row = idx // 9
        tx = 22.86 + col * 10.16
        ty = 266.70 + row * 10.16
        b.place(
            tp_ref,
            tx,
            ty,
            ref_offset=(0.0, -3.175),
            val_offset=(0.0, 2.54),
            ref_justify="center",
            val_justify="center",
            ref_size=0.75,
            val_size=0.65,
        )
        _wire_pin_auto(b, tp_ref, "1", pin_to_net, "down", length=1.27)

    # Sanity check: every single component from k8_seq.net must be placed!
    missing = sorted(set(meta.keys()) - placed_refs)
    if missing:
        raise RuntimeError(f"Unplaced components ({len(missing)}): {missing}")

    SCH_PATH.write_text(b.to_sexp_str(), encoding="utf-8")
    print(f"Wrote {SCH_PATH} ({len(placed_refs)} components placed).")


def _find_kicad_cli() -> str:
    """Return the path to `kicad-cli`, checking PATH then the macOS KiCad app bundle."""
    found = shutil.which("kicad-cli")
    if found:
        return found
    if KICAD_CLI_FALLBACK.exists():
        return str(KICAD_CLI_FALLBACK)
    raise FileNotFoundError(
        f"kicad-cli not found on PATH or at {KICAD_CLI_FALLBACK}"
    )


def export_schematic_pdf(
    sch_path: Path = SCH_PATH,
    pdf_path: Path = PDF_PATH,
) -> None:
    """Export the KiCad schematic to PDF via `kicad-cli`."""
    kicad_cli = _find_kicad_cli()
    subprocess.run(
        [kicad_cli, "sch", "export", "pdf", "--output", str(pdf_path), str(sch_path)],
        check=True,
    )
    print(f"Exported {pdf_path}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate K8-SEQ single-sheet A3 KiCad 10 schematic and PDF."
    )
    parser.add_argument(
        "--no-pdf",
        action="store_true",
        help="Skip exporting hardware/k8_seq.pdf via kicad-cli.",
    )
    args = parser.parse_args()

    build_schematic()
    if not args.no_pdf:
        export_schematic_pdf()


if __name__ == "__main__":
    main()
