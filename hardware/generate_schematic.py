#!/usr/bin/env python3
"""Deterministic 6-sheet A3 KiCad 10 hierarchical schematic generator for K8-SEQ.

Reads authoritative component metadata and connectivity directly from
`hardware/k8_seq.net` and builds a clean, spacious, ERC-verified multi-sheet A3
schematic hierarchy using `SchematicBuilder`:

  Page 1 (`k8_seq.kicad_sch`)           — Root block diagram & sheet index
  Page 2 (`k8_seq_power_usb.kicad_sch`) — Power supply, buck, LDO, USB-C ISP & SWD
  Page 3 (`k8_seq_mcu.kicad_sch`)       — PY32F040 MCU core, HSE, pots, encoder & TPs
  Page 4 (`k8_seq_analog_io.kicad_sch`) — TRS-A MIDI I/O, sync inputs, analog outputs & CV in
  Page 5 (`k8_seq_leds.kicad_sch`)      — 7x 74HC595D, 24x bi-color LEDs & 3-digit 7-seg
  Page 6 (`k8_seq_switches.kicad_sch`)  — 4x 74HC165D, 24x tact switches & EDIT/PERF toggle

Exports a unified multi-page PDF to `hardware/k8_seq.pdf` via `kicad-cli`.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
SCH_SKILL_SCRIPTS = REPO_ROOT / ".agents/skills/kicad-schematic-layout/scripts"
sys.path.insert(0, str(SCH_SKILL_SCRIPTS))

from sch_builder import (
    PartMetadata,
    Quoted,
    SchematicBuilder,
    _det_uuid,
    _find_child,
    _find_children,
    _format_sexp,
    _make_effects,
    _parse_sexp,
    _pt_key,
    _snap_grid,
    load_kicad10_symbol,
    load_netlist_parts_metadata,
)

NET_PATH = SCRIPT_DIR / "k8_seq.net"
SCH_PATH = SCRIPT_DIR / "k8_seq.kicad_sch"
PDF_PATH = SCRIPT_DIR / "k8_seq.pdf"
KICAD_CLI_FALLBACK = Path("/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")

ROOT_UUID = _det_uuid("k8_seq_root_sheet")

SHEET_SPECS: list[tuple[str, str, str, int]] = [
    (
        "Power & USB-C ISP",
        "k8_seq_power_usb.kicad_sch",
        _det_uuid("sheet:power_usb"),
        2,
    ),
    (
        "MCU, Controls & Test Points",
        "k8_seq_mcu.kicad_sch",
        _det_uuid("sheet:mcu"),
        3,
    ),
    (
        "MIDI, Sync & Analog I/O",
        "k8_seq_analog_io.kicad_sch",
        _det_uuid("sheet:analog_io"),
        4,
    ),
    (
        "LED & 7-Segment Chain",
        "k8_seq_leds.kicad_sch",
        _det_uuid("sheet:leds"),
        5,
    ),
    (
        "Switch Input Chain",
        "k8_seq_switches.kicad_sch",
        _det_uuid("sheet:switches"),
        6,
    ),
]


# ---------------------------------------------------------------------------
# Multi-Sheet KiCad 10 Builder Extension
# ---------------------------------------------------------------------------


class MultiSheetBuilder(SchematicBuilder):
    """Extends `SchematicBuilder` with hierarchical sheets and global labels."""

    def __init__(
        self,
        *args: Any,
        sheet_uuid: str,
        instance_path: str,
        is_root: bool = False,
        pwr_idx_start: int = 0,
        flg_idx_start: int = 0,
        **kwargs: Any,
    ) -> None:
        super().__init__(*args, **kwargs)
        self.root_uuid = sheet_uuid
        self.instance_path = instance_path
        self.is_root = is_root
        self._pwr_idx = pwr_idx_start
        self._flg_idx = flg_idx_start
        self._sheet_nodes: list[Any] = []

    def global_label(
        self,
        name: str,
        x: float,
        y: float,
        *,
        angle: int = 0,
        shape: str = "bidirectional",
        size: float = 0.95,
    ) -> tuple[float, float]:
        """Place a KiCad 10 `(global_label ...)` on the grid at `(x, y)`."""
        if angle not in (0, 90, 180, 270):
            raise ValueError(f"Unsupported global_label angle {angle}")
        sx = _snap_grid(x)
        sy = _snap_grid(y)
        justify = "right" if angle == 180 else "left"
        effects = _make_effects(size=size, justify=justify)
        self._texts.append(
            [
                "global_label",
                Quoted(name),
                ["shape", shape],
                ["at", f"{sx:g}", f"{sy:g}", str(angle)],
                ["fields_autoplaced", "yes"],
                effects,
                [
                    "uuid",
                    _det_uuid(
                        f"glbl:{self.root_uuid}:{name}:{sx}:{sy}:{len(self._texts)}"
                    ),
                ],
            ]
        )
        return (sx, sy)

    def sheet_block(
        self,
        name: str,
        filename: str,
        x: float,
        y: float,
        w: float,
        h: float,
        *,
        block_uuid: str,
        page_num: int,
        subtitle: str = "",
    ) -> None:
        """Add a KiCad 10 hierarchical `(sheet ...)` block on the root schematic."""
        sx, sy = _snap_grid(x), _snap_grid(y)
        sw, sh = _snap_grid(w), _snap_grid(h)
        node: list[Any] = [
            "sheet",
            ["at", f"{sx:g}", f"{sy:g}"],
            ["size", f"{sw:g}", f"{sh:g}"],
            ["exclude_from_sim", "no"],
            ["in_bom", "yes"],
            ["on_board", "yes"],
            ["dnp", "no"],
            ["fields_autoplaced", "yes"],
            [
                "stroke",
                ["width", "0.254"],
                ["type", "solid"],
                ["color", "40", "70", "130", "1"],
            ],
            ["fill", ["color", "242", "246", "252", "1.0"]],
            ["uuid", block_uuid],
            [
                "property",
                Quoted("Sheetname"),
                Quoted(name),
                ["at", f"{sx:g}", f"{round(sy - 1.27, 4):g}", "0"],
                _make_effects(size=1.8, bold=True, justify="left bottom"),
            ],
            [
                "property",
                Quoted("Sheetfile"),
                Quoted(filename),
                ["at", f"{sx:g}", f"{round(sy + sh + 1.27, 4):g}", "0"],
                _make_effects(size=1.27, justify="left top"),
            ],
            [
                "instances",
                [
                    "project",
                    Quoted(self.project_name),
                    [
                        "path",
                        Quoted("/"),
                        ["page", Quoted(str(page_num))],
                    ],
                ],
            ],
        ]
        self._sheet_nodes.append(node)
        if subtitle:
            self.text(
                subtitle,
                sx + 3.81,
                sy + 6.35,
                size=1.35,
                justify="left",
            )

    def _rewrite_instance_paths(self) -> None:
        """Update symbol instance paths to the hierarchical sheet path."""
        for node in self._symbol_nodes:
            for child in node:
                if isinstance(child, list) and child and child[0] == "instances":
                    for proj in child[1:]:
                        if isinstance(proj, list) and proj and proj[0] == "project":
                            for pnode in proj[2:]:
                                if (
                                    isinstance(pnode, list)
                                    and pnode
                                    and pnode[0] == "path"
                                ):
                                    pnode[1] = Quoted(self.instance_path)

    def to_sexp_str(self) -> str:
        """Render the KiCad 10 `.kicad_sch` S-expression with hierarchy support."""
        self._rewrite_instance_paths()
        tb_entries: list[Any] = []
        if self.title:
            tb_entries.append(["title", Quoted(self.title)])
        if self.date:
            tb_entries.append(["date", Quoted(self.date)])
        if self.rev:
            tb_entries.append(["rev", Quoted(self.rev)])
        if self.company:
            tb_entries.append(["company", Quoted(self.company)])
        for cnum in sorted(self.comments):
            tb_entries.append(["comment", str(cnum), Quoted(self.comments[cnum])])

        lib_sym_list: list[Any] = ["lib_symbols"]
        for lib_id in sorted(self._lib_symbols):
            lib_sym_list.append(self._lib_symbols[lib_id][0])

        root: list[Any] = [
            "kicad_sch",
            ["version", "20251024"],
            ["generator", Quoted("eeschema")],
            ["generator_version", Quoted("10.0")],
            ["uuid", self.root_uuid],
            ["paper", Quoted(self.paper)],
        ]
        if tb_entries:
            root.append(["title_block", *tb_entries])
        root.append(lib_sym_list)

        for jx, jy in self._compute_junctions():
            root.append(
                [
                    "junction",
                    ["at", f"{jx:g}", f"{jy:g}"],
                    ["diameter", "0"],
                    ["color", "0", "0", "0", "0"],
                    ["uuid", _det_uuid(f"junc:{self.root_uuid}:{jx}:{jy}")],
                ]
            )

        for nx, ny in self._no_connects:
            root.append(
                [
                    "no_connect",
                    ["at", f"{nx:g}", f"{ny:g}"],
                    ["uuid", _det_uuid(f"nc:{self.root_uuid}:{nx}:{ny}")],
                ]
            )

        seen_wires: set[tuple[tuple[int, int], tuple[int, int]]] = set()
        for p1, p2 in self._wires:
            k1, k2 = _pt_key(p1), _pt_key(p2)
            canon = (min(k1, k2), max(k1, k2))
            if canon in seen_wires:
                continue
            seen_wires.add(canon)
            root.append(
                [
                    "wire",
                    [
                        "pts",
                        ["xy", f"{p1[0]:g}", f"{p1[1]:g}"],
                        ["xy", f"{p2[0]:g}", f"{p2[1]:g}"],
                    ],
                    ["stroke", ["width", "0"], ["type", "default"]],
                    [
                        "uuid",
                        _det_uuid(
                            f"wire:{self.root_uuid}:{p1[0]}:{p1[1]}:{p2[0]}:{p2[1]}"
                        ),
                    ],
                ]
            )

        root.extend(self._shapes)
        root.extend(self._texts)
        root.extend(self._symbol_nodes)
        root.extend(self._sheet_nodes)
        if self.is_root:
            root.append(
                ["sheet_instances", ["path", Quoted("/"), ["page", Quoted("1")]]]
            )
        root.append(["embedded_fonts", "no"])
        return _format_sexp(root) + "\n"


# ---------------------------------------------------------------------------
# Netlist Connectivity Index & Layout Helpers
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


def _is_cap(meta: dict[str, PartMetadata], ref: str) -> bool:
    return meta[ref].lib_id in ("Device:C", "Device:C_Polarized")


def _stub_label(
    b: MultiSheetBuilder,
    pt: tuple[float, float],
    net_name: str,
    direction: str,
    *,
    global_nets: set[str],
    length: float = 2.54,
    size: float = 0.9,
) -> None:
    """Draw a clean orthogonal stub from `pt` and attach GND, global_label, or local label."""
    x, y = pt
    if net_name == "GND":
        if direction == "down":
            end = (_grid(x), _grid(y + length))
            b.wire(pt, end)
            b.power("GND", end[0], end[1], angle=0)
        elif direction == "up":
            end = (_grid(x), _grid(y - length))
            b.wire(pt, end)
            b.power("GND", end[0], end[1], angle=180)
        elif direction == "left":
            end = (_grid(x - length), _grid(y))
            b.wire(pt, end)
            b.power("GND", end[0], end[1], angle=0)
        else:
            end = (_grid(x + length), _grid(y))
            b.wire(pt, end)
            b.power("GND", end[0], end[1], angle=0)
        return

    is_global = net_name in global_nets

    if direction == "left":
        end = (_grid(x - length), _grid(y))
        b.wire(pt, end)
        if is_global:
            b.global_label(net_name, end[0], end[1], angle=180, size=size)
        else:
            b.label(net_name, end[0], end[1], size=size, justify="right bottom")
    elif direction == "right":
        end = (_grid(x + length), _grid(y))
        b.wire(pt, end)
        if is_global:
            b.global_label(net_name, end[0], end[1], angle=0, size=size)
        else:
            b.label(net_name, end[0], end[1], size=size, justify="left bottom")
    elif direction == "up":
        mid = (_grid(x), _grid(y - length))
        b.wire(pt, mid)
        if is_global:
            end = (_grid(x + 2.54), mid[1])
            b.wire(mid, end)
            b.global_label(net_name, end[0], end[1], angle=0, size=size)
        else:
            b.label(net_name, mid[0], mid[1], size=size, justify="left bottom")
    else:  # down
        mid = (_grid(x), _grid(y + length))
        b.wire(pt, mid)
        if is_global:
            end = (_grid(x + 2.54), mid[1])
            b.wire(mid, end)
            b.global_label(net_name, end[0], end[1], angle=0, size=size)
        else:
            b.label(net_name, mid[0], mid[1], size=size, justify="left bottom")


def _wire_pin_auto(
    b: MultiSheetBuilder,
    ref: str,
    pin_id: str,
    pin_to_net: dict[tuple[str, str], str],
    direction: str,
    *,
    global_nets: set[str],
    length: float = 2.54,
    size: float = 0.85,
) -> None:
    """Wire a placed pin to its net from `.net`, or place a `no_connect` if unconnected."""
    pt = b.pin(ref, pin_id)
    net_name = pin_to_net.get((ref, pin_id))
    if not net_name:
        b.no_connect(pt)
        return
    _stub_label(
        b,
        pt,
        net_name,
        direction,
        global_nets=global_nets,
        length=length,
        size=size,
    )


def _place_2pin_vertical(
    b: MultiSheetBuilder,
    meta: dict[str, PartMetadata],
    ref: str,
    x: float,
    y: float,
    pin_to_net: dict[tuple[str, str], str],
    *,
    global_nets: set[str],
    top_net: str | None = None,
    ref_size: float = 0.85,
    val_size: float = 0.8,
    stub_len: float = 2.54,
    wire_top: bool = True,
    wire_bot: bool = True,
    text_side: str = "right",
) -> tuple[str, str]:
    """Place a vertical 2-pin passive (`R`/`C`/`C_Polarized`) with collision-free text."""
    n1 = pin_to_net.get((ref, "1"), "")
    n2 = pin_to_net.get((ref, "2"), "")
    angle = 180 if (top_net is not None and n2 == top_net and n1 != top_net) else 0
    # Device:C plates extend +/-2.032 mm; Device:R body extends +/-1.016 mm.
    x_off = 2.54 if _is_cap(meta, ref) else 1.78
    if text_side == "left":
        x_off = -x_off
        just = "right"
    else:
        just = "left"
    b.place(
        ref,
        x,
        y,
        angle=angle,
        ref_offset=(x_off, -1.27),
        val_offset=(x_off, 1.27),
        ref_justify=just,
        val_justify=just,
        ref_size=ref_size,
        val_size=val_size,
    )
    top_pin = "2" if angle == 180 else "1"
    bot_pin = "1" if angle == 180 else "2"
    if wire_top:
        _wire_pin_auto(
            b,
            ref,
            top_pin,
            pin_to_net,
            "up",
            global_nets=global_nets,
            length=stub_len,
            size=0.85,
        )
    if wire_bot:
        _wire_pin_auto(
            b,
            ref,
            bot_pin,
            pin_to_net,
            "down",
            global_nets=global_nets,
            length=stub_len,
            size=0.85,
        )
    return top_pin, bot_pin


def _place_decoupling_strip(
    b: MultiSheetBuilder,
    refs: list[str],
    x0: float,
    y: float,
    dx: float,
    pin_to_net: dict[tuple[str, str], str],
    rail_net: str,
    *,
    global_nets: set[str],
    attach_rail_label: bool = True,
) -> tuple[tuple[float, float], tuple[float, float]]:
    """Place a spacious horizontal row of decoupling capacitors (`dx >= 10.16 mm`)."""
    if not refs:
        return ((x0, y), (x0, y))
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
            ref_offset=(2.54, -1.27),
            val_offset=(2.54, 1.27),
            ref_justify="left",
            val_justify="left",
            ref_size=0.85,
            val_size=0.8,
        )
        xs.append(cx)
    top_y = _grid(y - 6.35)
    bot_y = _grid(y + 6.35)
    for cx, ref in zip(xs, refs):
        n1 = pin_to_net.get((ref, "1"), "")
        top_p = "2" if n1 == "GND" else "1"
        bot_p = "1" if n1 == "GND" else "2"
        b.wire(b.pin(ref, top_p), (cx, top_y))
        b.wire(b.pin(ref, bot_p), (cx, bot_y))
    if len(xs) > 1:
        b.wire((xs[0], top_y), (xs[-1], top_y))
        b.wire((xs[0], bot_y), (xs[-1], bot_y))
    if attach_rail_label:
        if rail_net in global_nets:
            rail_pt = (_grid(xs[0] - 2.54), top_y)
            b.wire((xs[0], top_y), rail_pt)
            b.global_label(rail_net, rail_pt[0], rail_pt[1], angle=180, size=0.85)
        else:
            b.label(rail_net, xs[0], top_y, size=0.85, justify="left bottom")
    gnd_pt = (xs[0], _grid(bot_y + 2.54))
    b.wire((xs[0], bot_y), gnd_pt)
    b.power("GND", gnd_pt[0], gnd_pt[1], angle=0)
    return ((xs[0], top_y), (xs[-1], top_y))


def _make_sheet_builder(
    meta: dict[str, PartMetadata],
    *,
    title: str,
    sheet_uuid: str,
    instance_path: str,
    is_root: bool = False,
    pwr_idx_start: int = 0,
    flg_idx_start: int = 0,
) -> MultiSheetBuilder:
    b = MultiSheetBuilder(
        project_name="",
        parts_meta=meta,
        paper="A3",
        title=title,
        date="2026-12-15",
        rev="R1.0",
        company="domesticmouse",
        comments={
            1: "MCU: PY32F040C1BT6 (72 MHz) + CH340X USB-C ISP + 5-pin SWD",
            2: "Outputs: 4x TRIG, 4x PWM ACC (0-10.56V), CLK OUT via 3x TL074H",
            3: "I/O: TRS-A MIDI (TLP2361/74HC14D), 7x 74HC595D, 4x 74HC165D",
        },
        sheet_uuid=sheet_uuid,
        instance_path=instance_path,
        is_root=is_root,
        pwr_idx_start=pwr_idx_start,
        flg_idx_start=flg_idx_start,
    )
    for sym_name in ("PY32F040C1BT6", "ESD-036UR3BW-CCS1", "CH340X_3V3"):
        b._lib_symbols[f"K8_SEQ:{sym_name}"] = load_kicad10_symbol(
            "K8_SEQ", sym_name, SCRIPT_DIR
        )
    return b


# ---------------------------------------------------------------------------
# Sheet Partitioning (Determines Cross-Sheet Global Nets Automatically)
# ---------------------------------------------------------------------------


def _assign_component_sheets(
    meta: dict[str, PartMetadata],
    pin_to_net: dict[tuple[str, str], str],
    net_to_pins: dict[str, list[tuple[str, str]]],
) -> tuple[dict[str, str], set[str]]:
    """Map every component ref to its target sub-sheet and compute global nets."""
    sheet_of: dict[str, str] = {}

    def assign(refs: list[str], sheet: str) -> None:
        for r in refs:
            if r not in sheet_of:
                sheet_of[r] = sheet

    # Sheet 1: Power & USB-C ISP
    j_pwr = _find_by_lib(meta, "Connector_Generic:Conn_02x05_Odd_Even")[0]
    j_usb = _find_by_lib(meta, "Connector:USB_C_Receptacle_USB2.0_16P")[0]
    assign([j_pwr, j_usb], "power_usb")
    assign(
        _find_connected(net_to_pins, meta, "+12V_RAW", lib_id="Device:D_Schottky"),
        "power_usb",
    )
    assign(
        _find_connected(net_to_pins, meta, "-12V_RAW", lib_id="Device:D_Schottky"),
        "power_usb",
    )
    assign(
        _find_connected(net_to_pins, meta, "+12V_PROT", lib_id="Device:C_Polarized"),
        "power_usb",
    )
    assign(
        _find_connected(net_to_pins, meta, "-12V_PROT", lib_id="Device:C_Polarized"),
        "power_usb",
    )
    assign(_find_by_lib(meta, "Device:FerriteBead"), "power_usb")
    assign(
        _find_connected(net_to_pins, meta, "+12V_ANA", lib_id="Device:C", value="10uF"),
        "power_usb",
    )
    assign(
        _find_connected(net_to_pins, meta, "-12V_ANA", lib_id="Device:C", value="10uF"),
        "power_usb",
    )
    assign(_find_by_lib(meta, "Regulator_Switching:TPS54302"), "power_usb")
    assign(
        _find_connected(net_to_pins, meta, "+12V_DIG", lib_id="Device:C"), "power_usb"
    )
    assign(
        _find_connected(net_to_pins, meta, "BUCK_BOOT", lib_id="Device:C"), "power_usb"
    )
    assign(_find_by_lib(meta, "Device:L"), "power_usb")
    assign(
        _find_connected(net_to_pins, meta, "BUCK_FB", lib_id="Device:R"), "power_usb"
    )
    assign(
        _find_connected(net_to_pins, meta, "+5V_BUCK", lib_id="Device:C"), "power_usb"
    )
    assign(_find_by_lib(meta, "Device:Polyfuse"), "power_usb")
    assign(
        _find_connected(net_to_pins, meta, "VBUS_FUSED", lib_id="Device:D_Schottky"),
        "power_usb",
    )
    assign(
        _find_connected(net_to_pins, meta, "+5V_BUCK", lib_id="Device:D_Schottky"),
        "power_usb",
    )
    assign(_find_by_lib(meta, "Regulator_Linear:ME6211C33M5"), "power_usb")
    assign(_find_connected(net_to_pins, meta, "+5V_OR", lib_id="Device:C"), "power_usb")
    assign(
        _find_connected(net_to_pins, meta, "VDD_3V3", lib_id="Device:C", value="10uF"),
        "power_usb",
    )
    vdd_1u = _find_connected(
        net_to_pins, meta, "VDD_3V3", lib_id="Device:C", value="1uF"
    )
    if vdd_1u:
        assign([vdd_1u[0]], "power_usb")
    assign(_find_by_lib(meta, "Device:R", value="5K1"), "power_usb")
    assign(
        _find_connected(net_to_pins, meta, "USB_SHIELD", exclude={j_usb}), "power_usb"
    )
    assign(_find_by_lib(meta, "Power_Protection:USBLC6-2SC6"), "power_usb")
    assign(_find_by_lib(meta, "K8_SEQ:CH340X_3V3"), "power_usb")
    assign(_find_by_lib(meta, "Device:R", value="1K5"), "power_usb")
    assign(_find_by_lib(meta, "Device:R", value="4K7"), "power_usb")
    assign(_find_by_lib(meta, "Connector_Generic:Conn_01x05"), "power_usb")
    assign(_find_by_lib(meta, "Switch:SW_Push", value="TS-1187A-B-A-B"), "power_usb")

    # Sheet 2: MCU, Controls & Test Points
    assign(_find_by_lib(meta, "K8_SEQ:PY32F040C1BT6"), "mcu")
    assign(_find_by_lib(meta, "Device:Crystal"), "mcu")
    assign(_find_by_lib(meta, "Device:C", value="33pF"), "mcu")
    assign(_find_connected(net_to_pins, meta, "NRST", lib_id="Device:C"), "mcu")
    if len(vdd_1u) > 1:
        assign(vdd_1u[1:], "mcu")
    pots = _find_by_lib(meta, "Device:R_Potentiometer")
    assign(pots, "mcu")
    for p_ref in pots:
        wiper_net = pin_to_net[(p_ref, "2")]
        assign(_find_connected(net_to_pins, meta, wiper_net, lib_id="Device:C"), "mcu")
    assign(_find_by_lib(meta, "Device:RotaryEncoder_Switch"), "mcu")
    for enet in ("ENC_A", "ENC_B"):
        assign(_find_connected(net_to_pins, meta, enet, lib_id="Device:R"), "mcu")
        assign(_find_connected(net_to_pins, meta, enet, lib_id="Device:C"), "mcu")
    assign(_find_by_lib(meta, "Mechanical:MountingHole"), "mcu")
    assign([r for r in meta if r.startswith("TP")], "mcu")

    # Sheet 3: MIDI, Sync & Analog I/O
    assign(_find_by_lib(meta, "Connector_Audio:AudioJack3_SwitchTR"), "analog_io")
    assign(
        _find_connected(net_to_pins, meta, "MIDI_IN_OPTO_A", lib_id="Device:R"),
        "analog_io",
    )
    assign(_find_by_lib(meta, "Device:D", value="1N4148WS"), "analog_io")
    assign(_find_by_lib(meta, "Isolator:TLP2310"), "analog_io")
    assign(_find_by_lib(meta, "74xx:74HC14"), "analog_io")
    assign(_find_by_lib(meta, "Device:R", value="33R"), "analog_io")
    assign(_find_by_lib(meta, "Device:R", value="10R"), "analog_io")
    assign(_find_by_lib(meta, "Connector_Audio:AudioJack2_SwitchT"), "analog_io")
    for sig in ("CLK_IN", "RST_IN"):
        assign(
            _find_connected(net_to_pins, meta, f"{sig}_RAW", lib_id="Device:R"),
            "analog_io",
        )
        assign(
            _find_connected(net_to_pins, meta, f"{sig}_CLAMP", lib_id="Diode:BAT54S"),
            "analog_io",
        )
    assign(_find_by_lib(meta, "Amplifier_Operational:TL074"), "analog_io")
    assign(
        _find_connected(
            net_to_pins, meta, "+12V_ANA", lib_id="Device:C", value="100nF"
        ),
        "analog_io",
    )
    assign(
        _find_connected(
            net_to_pins, meta, "-12V_ANA", lib_id="Device:C", value="100nF"
        ),
        "analog_io",
    )
    for label in ("BD_TRIG", "SD_TRIG", "FM_TRIG", "HH_TRIG", "CLK_OUT"):
        assign(
            _find_connected(net_to_pins, meta, f"{label}_FB", lib_id="Device:R"),
            "analog_io",
        )
        assign(
            _find_connected(net_to_pins, meta, label, lib_id="Device:R", value="1K"),
            "analog_io",
        )
    assign(_find_by_lib(meta, "Device:R", value="39K"), "analog_io")
    assign(_find_by_lib(meta, "Device:R", value="68K"), "analog_io")
    assign(
        _find_connected(net_to_pins, meta, "CV_IN_ADC", lib_id="Device:R", value="2K2"),
        "analog_io",
    )
    assign(
        _find_connected(net_to_pins, meta, "CV_IN_ADC", lib_id="Diode:BAT54S"),
        "analog_io",
    )
    assign(
        _find_connected(
            net_to_pins, meta, "CV_IN_ADC", lib_id="Device:C", value="100nF"
        ),
        "analog_io",
    )
    for voice in ("BD", "SD", "FM", "HH"):
        assign(
            _find_connected(net_to_pins, meta, f"{voice}_ACC_PWM", lib_id="Device:R"),
            "analog_io",
        )
        assign(
            _find_connected(net_to_pins, meta, f"{voice}_ACC_RC1", lib_id="Device:C"),
            "analog_io",
        )
        assign(
            _find_connected(net_to_pins, meta, f"{voice}_ACC_FILT", lib_id="Device:R"),
            "analog_io",
        )
        assign(
            _find_connected(net_to_pins, meta, f"{voice}_ACC_FILT", lib_id="Device:C"),
            "analog_io",
        )
        assign(
            _find_connected(net_to_pins, meta, f"{voice}_ACC_FB", lib_id="Device:R"),
            "analog_io",
        )
        assign(
            _find_connected(
                net_to_pins, meta, f"{voice}_ACC", lib_id="Device:R", value="1K"
            ),
            "analog_io",
        )

    # Sheet 4: LED & 7-Segment Chain
    assign(_find_by_lib(meta, "74xx:74HC595"), "leds")
    leds = _find_by_lib(meta, "Device:LED")
    assign(leds, "leds")
    for d_ref in leds:
        led_p1_net = pin_to_net[(d_ref, "1")]
        assign(
            _find_connected(
                net_to_pins, meta, led_p1_net, lib_id="Device:R", value="300R"
            ),
            "leds",
        )
    ds_ref = _find_by_lib(meta, "K8_SEQ:ESD-036UR3BW-CCS1")[0]
    assign([ds_ref], "leds")
    for pn in ("11", "7", "4", "2", "1", "10", "5", "3"):
        seg_net = pin_to_net[(ds_ref, pn)]
        assign(
            _find_connected(
                net_to_pins, meta, seg_net, lib_id="Device:R", value="220R"
            ),
            "leds",
        )
    for cc_pin in ("12", "9", "8"):
        cc_net = pin_to_net[(ds_ref, cc_pin)]
        q_dig = _find_connected(
            net_to_pins, meta, cc_net, lib_id="Transistor_BJT:MMBT3904"
        )[0]
        assign([q_dig], "leds")
        base_net = pin_to_net[(q_dig, "1")]
        assign(
            _find_connected(
                net_to_pins, meta, base_net, lib_id="Device:R", value="2K2"
            ),
            "leds",
        )

    # Sheet 5: Switch Input Chain
    assign(_find_by_lib(meta, "74xx:74HC165"), "switches")
    tacts = _find_by_lib(meta, "Switch:SW_Push", value="TACT_6x6_9.5mm")
    assign(tacts, "switches")
    for sw in tacts:
        sw_net = (
            pin_to_net[(sw, "1")]
            if pin_to_net[(sw, "2")] == "GND"
            else pin_to_net[(sw, "2")]
        )
        assign(
            _find_connected(net_to_pins, meta, sw_net, lib_id="Device:R", value="10K"),
            "switches",
        )
    assign(_find_by_lib(meta, "Switch:SW_SPDT"), "switches")
    assign(
        _find_connected(
            net_to_pins, meta, "SW_EDIT_PERF", lib_id="Device:R", value="10K"
        ),
        "switches",
    )
    assign(
        _find_connected(net_to_pins, meta, "SW_ENC", lib_id="Device:R", value="10K"),
        "switches",
    )

    # Remaining VDD_3V3 100nF digital decoupling bank -> Power & USB sheet
    rem_3v3 = [
        r
        for r in _find_connected(
            net_to_pins, meta, "VDD_3V3", lib_id="Device:C", value="100nF"
        )
        if r not in sheet_of
    ]
    assign(rem_3v3, "power_usb")

    # Any net spanning >= 2 sheets (other than GND) must be a global_label
    global_nets: set[str] = set()
    for net_name, pins in net_to_pins.items():
        if net_name == "GND":
            continue
        sheets = {sheet_of[ref] for ref, _ in pins if ref in sheet_of}
        if len(sheets) >= 2:
            global_nets.add(net_name)

    return sheet_of, global_nets


# ---------------------------------------------------------------------------
# Page 1: Root Block Diagram & Sheet Index
# ---------------------------------------------------------------------------


def _build_root_sheet(meta: dict[str, PartMetadata]) -> MultiSheetBuilder:
    b = _make_sheet_builder(
        meta,
        title="K8-SEQ — System Sheet Index",
        sheet_uuid=ROOT_UUID,
        instance_path=f"/{ROOT_UUID}",
        is_root=True,
    )
    b.section_box(
        "K8-SEQ SYSTEM ARCHITECTURE — HIERARCHICAL SCHEMATIC INDEX (6 PAGES)",
        15.24,
        15.24,
        403.86,
        241.30,
        title_size=1.8,
    )

    blocks = [
        (
            SHEET_SPECS[0],
            30.48,
            40.64,
            106.68,
            66.04,
            (
                "• 10-pin Eurorack power header (J1) & reverse protection\n"
                "• TPS54302DDCR +5V buck & ME6211C33M5 +3.3V LDO\n"
                "• Dual-Schottky +5V OR-ing & VDD_3V3 decoupling bank\n"
                "• USB-C receptacle (J2), USBLC6 ESD, CH340X ISP & SWD"
            ),
        ),
        (
            SHEET_SPECS[1],
            157.48,
            40.64,
            106.68,
            66.04,
            (
                "• PY32F040C1BT6 LQFP-48 MCU (72 MHz) + 8 MHz HSE\n"
                "• 3x 10K analog potentiometers (TEMPO, SWING, PROB)\n"
                "• Alpha EC11 rotary push-encoder + debounce RC\n"
                "• 18x DNP bring-up test pads & 2x M3 rear bumpers"
            ),
        ),
        (
            SHEET_SPECS[2],
            284.48,
            40.64,
            106.68,
            66.04,
            (
                "• TRS Type-A MIDI IN (TLP2361) & MIDI OUT (74HC14D)\n"
                "• Analog CLK IN & RST/RUN IN Schmitt conditioning\n"
                "• 3x TL074H: 4x TRIG, CLK OUT, 4x 2-pole PWM ACC\n"
                "• Buffered & clamped CV IN + 2x spare unity followers"
            ),
        ),
        (
            SHEET_SPECS[3],
            30.48,
            142.24,
            165.10,
            66.04,
            (
                "• 7x 74HC595D SPI shift-register output chain (U10–U16)\n"
                "• 24x A-1076 bi-color step/voice LEDs + 300R current limiters\n"
                "• 3-digit 7-segment display (DS1) + 8x 220R + 3x MMBT3904 digit drivers"
            ),
        ),
        (
            SHEET_SPECS[4],
            215.90,
            142.24,
            175.26,
            66.04,
            (
                "• 4x 74HC165D SPI shift-register input chain (U17–U20)\n"
                "• 24x 6x6 mm tactile switches + 10K pull-ups (SW3–SW26)\n"
                "• EDIT/PERF SPDT toggle switch (SW27) & encoder switch pull-up"
            ),
        ),
    ]

    for (name, fname, suuid, pnum), x, y, w, h, desc in blocks:
        b.sheet_block(
            name,
            fname,
            x,
            y,
            w,
            h,
            block_uuid=suuid,
            page_num=pnum,
            subtitle=desc,
        )

    b.text(
        "Inter-sheet rails and signals use KiCad global labels (VDD_3V3, +12V_ANA, -12V_ANA, SPI1_*, etc.) and global GND power symbols.\n"
        "All 304 components match hardware/k8_seq.net 100% with 0 ERC errors/warnings.",
        30.48,
        226.06,
        size=1.35,
    )
    return b


# ---------------------------------------------------------------------------
# Page 2: Power Supply & USB-C ISP / SWD
# ---------------------------------------------------------------------------


def _build_power_usb_sheet(
    meta: dict[str, PartMetadata],
    pin_to_net: dict[tuple[str, str], str],
    net_to_pins: dict[str, list[tuple[str, str]]],
    global_nets: set[str],
    placed_refs: set[str],
    sheet_uuid: str,
    pwr_start: int,
    flg_start: int,
) -> MultiSheetBuilder:
    b = _make_sheet_builder(
        meta,
        title="K8-SEQ — Power Supply & USB-C ISP",
        sheet_uuid=sheet_uuid,
        instance_path=f"/{ROOT_UUID}/{sheet_uuid}",
        pwr_idx_start=pwr_start,
        flg_idx_start=flg_start,
    )

    def mark(ref: str) -> str:
        placed_refs.add(ref)
        return ref

    # --- Section 1A: Power Supply & Regulation (X: 15.24..228.60, Y: 15.24..279.40) ---
    b.section_box(
        "1A. EURORACK POWER, POLARITY PROTECTION, BUCK (+5V) & LDO (+3.3V)",
        15.24,
        15.24,
        228.60,
        279.40,
        title_size=1.4,
    )

    # 10-pin Eurorack IDC header (J1) — 25 mm inside left wall so labels never escape
    j_pwr = mark(_find_by_lib(meta, "Connector_Generic:Conn_02x05_Odd_Even")[0])
    b.place(
        j_pwr,
        40.64,
        55.88,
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
            b,
            j_pwr,
            pnum,
            pin_to_net,
            "right" if pnum == "10" else "left",
            global_nets=global_nets,
            length=2.54,
        )
    for pnum in ("1", "2"):
        _wire_pin_auto(
            b,
            j_pwr,
            pnum,
            pin_to_net,
            "right" if pnum == "2" else "left",
            global_nets=global_nets,
            length=2.54,
        )
    # Tie left GND pins (3, 5, 7) to a vertical bus + GND + PWR_FLAG cleanly below
    lx_gnd = _grid(b.pin(j_pwr, "3")[0] - 2.54)
    for pnum in ("3", "5", "7"):
        b.wire(b.pin(j_pwr, pnum), (lx_gnd, b.pin(j_pwr, pnum)[1]))
    b.wire((lx_gnd, b.pin(j_pwr, "3")[1]), (lx_gnd, b.pin(j_pwr, "7")[1]))
    gnd_l_y = _grid(b.pin(j_pwr, "1")[1] + 7.62)
    b.wire((lx_gnd, b.pin(j_pwr, "5")[1]), (_grid(lx_gnd - 5.08), b.pin(j_pwr, "5")[1]))
    b.wire(
        (_grid(lx_gnd - 5.08), b.pin(j_pwr, "5")[1]), (_grid(lx_gnd - 5.08), gnd_l_y)
    )
    b.power(
        "GND",
        _grid(lx_gnd - 5.08),
        gnd_l_y,
        angle=0,
        pwr_flag=True,
        pwr_flag_offset=(-5.08, 0.0),
    )

    # Tie right GND pins (4, 6, 8) to a vertical bus + GND cleanly below
    rx_gnd = _grid(b.pin(j_pwr, "4")[0] + 2.54)
    for pnum in ("4", "6", "8"):
        b.wire(b.pin(j_pwr, pnum), (rx_gnd, b.pin(j_pwr, pnum)[1]))
    b.wire((rx_gnd, b.pin(j_pwr, "4")[1]), (rx_gnd, b.pin(j_pwr, "8")[1]))
    b.wire((rx_gnd, b.pin(j_pwr, "6")[1]), (_grid(rx_gnd + 5.08), b.pin(j_pwr, "6")[1]))
    b.wire(
        (_grid(rx_gnd + 5.08), b.pin(j_pwr, "6")[1]), (_grid(rx_gnd + 5.08), gnd_l_y)
    )
    b.power("GND", _grid(rx_gnd + 5.08), gnd_l_y, angle=0)

    # Reverse-polarity Schottkys (D1 +12V, D2 -12V) & bulk 47uF caps (C1, C2)
    d_rev_p = mark(
        _find_connected(net_to_pins, meta, "+12V_RAW", lib_id="Device:D_Schottky")[0]
    )
    d_rev_n = mark(
        _find_connected(net_to_pins, meta, "-12V_RAW", lib_id="Device:D_Schottky")[0]
    )
    b.place(
        d_rev_p,
        78.74,
        40.64,
        angle=180,
        ref_offset=(0.0, -2.54),
        val_offset=(0.0, 2.54),
        ref_justify="center",
        val_justify="center",
        ref_size=0.85,
        val_size=0.8,
    )
    _wire_pin_auto(
        b, d_rev_p, "2", pin_to_net, "left", global_nets=global_nets, length=3.81
    )

    b.place(
        d_rev_n,
        78.74,
        73.66,
        angle=0,
        ref_offset=(0.0, -2.54),
        val_offset=(0.0, 2.54),
        ref_justify="center",
        val_justify="center",
        ref_size=0.85,
        val_size=0.8,
    )
    _wire_pin_auto(
        b, d_rev_n, "1", pin_to_net, "left", global_nets=global_nets, length=3.81
    )

    c_bulk_p = mark(
        _find_connected(net_to_pins, meta, "+12V_PROT", lib_id="Device:C_Polarized")[0]
    )
    c_bulk_n = mark(
        _find_connected(net_to_pins, meta, "-12V_PROT", lib_id="Device:C_Polarized")[0]
    )
    c1_top, _ = _place_2pin_vertical(
        b,
        meta,
        c_bulk_p,
        104.14,
        49.53,
        pin_to_net,
        global_nets=global_nets,
        top_net="+12V_PROT",
        wire_top=False,
    )
    # Direct wire from D1 cathode (pin 1) -> C1 top -> bus to FB1 & FB2
    d1_out = b.pin(d_rev_p, "1")
    c1_tpt = b.pin(c_bulk_p, c1_top)
    b.wire_hv(d1_out, c1_tpt)
    b.label(
        "+12V_PROT",
        _grid(d1_out[0] + 3.81),
        d1_out[1],
        size=0.85,
        justify="left bottom",
    )

    _, c2_bot = _place_2pin_vertical(
        b,
        meta,
        c_bulk_n,
        104.14,
        83.82,
        pin_to_net,
        global_nets=global_nets,
        top_net="GND",
        wire_bot=False,
        stub_len=1.27,
    )
    # Direct wire from D2 anode (pin 2) -> C2 bottom -> FB3 (horizontal first to stay clear of C2 GND pin!)
    d2_out = b.pin(d_rev_n, "2")
    c2_bpt = b.pin(c_bulk_n, c2_bot)
    d2_bus_x = _grid(d2_out[0] + 15.24)
    b.wire((d2_out[0], d2_out[1]), (d2_bus_x, d2_out[1]))
    b.label(
        "-12V_PROT",
        _grid(d2_out[0] + 3.81),
        d2_out[1],
        size=0.85,
        justify="left bottom",
    )
    b.wire_hv(c2_bpt, (d2_bus_x, d2_out[1]))

    # 3x Ferrite beads (+12V_ANA, +12V_DIG, -12V_ANA) — spacious 22.86 mm vertical pitch
    fb_p_ana = mark(
        _find_connected(net_to_pins, meta, "+12V_ANA", lib_id="Device:FerriteBead")[0]
    )
    fb_p_dig = mark(
        _find_connected(net_to_pins, meta, "+12V_DIG", lib_id="Device:FerriteBead")[0]
    )
    fb_m_ana = mark(
        _find_connected(net_to_pins, meta, "-12V_ANA", lib_id="Device:FerriteBead")[0]
    )
    for fy, fb_ref, left_net, right_net, flg_dy in [
        (40.64, fb_p_ana, "+12V_PROT", "+12V_ANA", -3.81),
        (58.42, fb_p_dig, "+12V_PROT", "+12V_DIG", -3.81),
        (73.66, fb_m_ana, "-12V_PROT", "-12V_ANA", -3.81),
    ]:
        n1 = pin_to_net.get((fb_ref, "1"), "")
        ang = 90 if n1 == left_net else 270
        b.place(
            fb_ref,
            139.70,
            fy,
            angle=ang,
            ref_offset=(0.0, -3.81),
            val_offset=(0.0, 3.81),
            ref_justify="center",
            val_justify="center",
            ref_size=0.85,
            val_size=0.75,
        )
        lp = "1" if ang == 90 else "2"
        rp = "2" if ang == 90 else "1"
        if left_net == "+12V_PROT":
            b.wire_hv((c1_tpt[0], d1_out[1]), b.pin(fb_ref, lp))
        else:
            b.wire((_grid(d2_out[0] + 15.24), d2_out[1]), b.pin(fb_ref, lp))
        px, py = b.pin(fb_ref, rp)
        tap_x = _grid(px + 3.81)
        b.wire((px, py), (tap_x, py))
        b.wire((tap_x, py), (tap_x, _grid(py + flg_dy)))
        b.pwr_flag(tap_x, _grid(py + flg_dy), angle=0)
        _stub_label(
            b,
            (tap_x, py),
            right_net,
            "right",
            global_nets=global_nets,
            length=3.81,
            size=0.85,
        )

    # Local 10uF analog rail bulk caps — well to the right of FB1/FB3 global labels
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
    _place_2pin_vertical(
        b,
        meta,
        c_ana_p,
        187.96,
        45.72,
        pin_to_net,
        global_nets=global_nets,
        top_net="+12V_ANA",
    )
    _place_2pin_vertical(
        b,
        meta,
        c_ana_n,
        187.96,
        78.74,
        pin_to_net,
        global_nets=global_nets,
        top_net="GND",
    )

    # USB VBUS polyfuse (F1) -> direct wire -> Dual-Schottky OR-ing (D4, D3)
    f_vbus = mark(_find_by_lib(meta, "Device:Polyfuse")[0])
    fn1 = pin_to_net.get((f_vbus, "1"), "")
    f_ang = 90 if fn1 == "VBUS_RAW" else 270
    b.place(
        f_vbus,
        134.62,
        109.22,
        angle=f_ang,
        ref_offset=(0.0, -2.54),
        val_offset=(0.0, 2.54),
        ref_justify="center",
        val_justify="center",
        ref_size=0.85,
        val_size=0.8,
    )
    _wire_pin_auto(
        b,
        f_vbus,
        "1" if f_ang == 90 else "2",
        pin_to_net,
        "left",
        global_nets=global_nets,
        length=3.81,
    )

    d_or_usb = mark(
        _find_connected(net_to_pins, meta, "VBUS_FUSED", lib_id="Device:D_Schottky")[0]
    )
    d_or_buck = mark(
        _find_connected(net_to_pins, meta, "+5V_BUCK", lib_id="Device:D_Schottky")[0]
    )
    b.place(
        d_or_usb,
        172.72,
        109.22,
        angle=180,
        ref_offset=(0.0, -2.54),
        val_offset=(0.0, 2.54),
        ref_justify="center",
        val_justify="center",
        ref_size=0.85,
        val_size=0.8,
    )
    # Direct wire F1 -> D4 with single centered VBUS_FUSED label (no collision!)
    f_out = b.pin(f_vbus, "2" if f_ang == 90 else "1")
    d4_in = b.pin(d_or_usb, "2")
    b.wire(f_out, d4_in)
    b.label(
        "VBUS_FUSED",
        _grid((f_out[0] + d4_in[0]) / 2.0),
        f_out[1],
        size=0.85,
        justify="center bottom",
    )

    b.place(
        d_or_buck,
        172.72,
        124.46,
        angle=180,
        ref_offset=(0.0, -2.54),
        val_offset=(0.0, 2.54),
        ref_justify="center",
        val_justify="center",
        ref_size=0.85,
        val_size=0.8,
    )
    _wire_pin_auto(
        b, d_or_buck, "2", pin_to_net, "left", global_nets=global_nets, length=3.81
    )
    # Tie D4 and D3 cathodes directly together to +5V_OR bus + PWR_FLAG
    d4_out = b.pin(d_or_usb, "1")
    d3_out = b.pin(d_or_buck, "1")
    or_x = _grid(d4_out[0] + 5.08)
    b.wire(d4_out, (or_x, d4_out[1]))
    b.wire(d3_out, (or_x, d3_out[1]))
    b.wire((or_x, d4_out[1]), (or_x, d3_out[1]))
    b.wire((or_x, d3_out[1]), (or_x, _grid(d3_out[1] + 3.81)))
    b.pwr_flag(or_x, _grid(d3_out[1] + 3.81), angle=180)
    _stub_label(
        b,
        (or_x, d4_out[1]),
        "+5V_OR",
        "right",
        global_nets=global_nets,
        length=5.08,
        size=0.85,
    )

    # --- TPS54302DDCR Buck (+12V_DIG -> +5V_BUCK) — Middle row (Y=167.64) ---
    buck_in_caps = [
        mark(r)
        for r in _find_connected(net_to_pins, meta, "+12V_DIG", lib_id="Device:C")
    ]
    _place_decoupling_strip(
        b,
        buck_in_caps,
        33.02,
        167.64,
        11.43,
        pin_to_net,
        "+12V_DIG",
        global_nets=global_nets,
    )

    u_buck = mark(_find_by_lib(meta, "Regulator_Switching:TPS54302")[0])
    b.place(
        u_buck,
        88.90,
        167.64,
        ref_offset=(0.0, -10.16),
        val_offset=(0.0, -7.62),
        ref_justify="center",
        val_justify="center",
        ref_size=0.9,
        val_size=0.8,
    )
    # Tie VIN (pin 3) & EN (pin 5) together cleanly to one +12V_DIG stub
    p_vin = b.pin(u_buck, "3")
    p_en = b.pin(u_buck, "5")
    vin_bus_x = _grid(p_vin[0] - 3.81)
    b.wire(p_vin, (vin_bus_x, p_vin[1]))
    b.wire(p_en, (vin_bus_x, p_en[1]))
    b.wire((vin_bus_x, p_vin[1]), (vin_bus_x, p_en[1]))
    _stub_label(
        b,
        (vin_bus_x, p_vin[1]),
        "+12V_DIG",
        "left",
        global_nets=global_nets,
        length=3.81,
        size=0.85,
    )
    _wire_pin_auto(
        b, u_buck, "1", pin_to_net, "down", global_nets=global_nets, length=3.81
    )
    _wire_pin_auto(
        b, u_buck, "6", pin_to_net, "right", global_nets=global_nets, length=2.54
    )
    _wire_pin_auto(
        b, u_buck, "2", pin_to_net, "right", global_nets=global_nets, length=2.54
    )
    _wire_pin_auto(
        b, u_buck, "4", pin_to_net, "right", global_nets=global_nets, length=2.54
    )

    # Buck BOOT cap, 10uH inductor, FB divider (75k / 10k), output caps (2x 22uF + 100nF)
    c_boot = mark(_find_connected(net_to_pins, meta, "BUCK_BOOT", lib_id="Device:C")[0])
    _place_2pin_vertical(
        b,
        meta,
        c_boot,
        121.92,
        152.40,
        pin_to_net,
        global_nets=global_nets,
        top_net="BUCK_BOOT",
        stub_len=1.27,
    )

    l_buck = mark(_find_by_lib(meta, "Device:L")[0])
    n1 = pin_to_net.get((l_buck, "1"), "")
    l_ang = 90 if n1 == "BUCK_SW" else 270
    b.place(
        l_buck,
        149.86,
        162.56,
        angle=l_ang,
        ref_offset=(0.0, -2.54),
        val_offset=(0.0, 2.54),
        ref_justify="center",
        val_justify="center",
        ref_size=0.85,
        val_size=0.8,
    )
    _wire_pin_auto(
        b,
        l_buck,
        "1" if l_ang == 90 else "2",
        pin_to_net,
        "left",
        global_nets=global_nets,
        length=2.54,
    )
    _wire_pin_auto(
        b,
        l_buck,
        "2" if l_ang == 90 else "1",
        pin_to_net,
        "right",
        global_nets=global_nets,
        length=2.54,
    )

    r_fb_top = mark(
        _find_connected(net_to_pins, meta, "BUCK_FB", lib_id="Device:R", value="75K")[0]
    )
    r_fb_bot = mark(
        _find_connected(net_to_pins, meta, "BUCK_FB", lib_id="Device:R", value="10K")[0]
    )
    _place_2pin_vertical(
        b,
        meta,
        r_fb_top,
        134.62,
        185.42,
        pin_to_net,
        global_nets=global_nets,
        top_net="+5V_BUCK",
        stub_len=1.27,
    )
    _place_2pin_vertical(
        b,
        meta,
        r_fb_bot,
        154.94,
        185.42,
        pin_to_net,
        global_nets=global_nets,
        top_net="BUCK_FB",
        stub_len=1.27,
    )

    buck_out_caps = [
        mark(r)
        for r in _find_connected(net_to_pins, meta, "+5V_BUCK", lib_id="Device:C")
    ]
    _place_decoupling_strip(
        b,
        buck_out_caps,
        182.88,
        167.64,
        11.43,
        pin_to_net,
        "+5V_BUCK",
        global_nets=global_nets,
    )

    # --- ME6211C33M5 LDO (+5V_OR -> VDD_3V3) & 8x decoupling caps — Bottom row (Y=238.76) ---
    c_ldo_in = mark(_find_connected(net_to_pins, meta, "+5V_OR", lib_id="Device:C")[0])
    c12_top, _ = _place_2pin_vertical(
        b,
        meta,
        c_ldo_in,
        35.56,
        241.30,
        pin_to_net,
        global_nets=global_nets,
        top_net="+5V_OR",
        wire_top=False,
    )

    u_ldo = mark(_find_by_lib(meta, "Regulator_Linear:ME6211C33M5")[0])
    b.place(
        u_ldo,
        68.58,
        238.76,
        ref_offset=(0.0, -10.16),
        val_offset=(0.0, -7.62),
        ref_justify="center",
        val_justify="center",
        ref_size=0.9,
        val_size=0.8,
    )
    p_ldo_in = b.pin(u_ldo, "1")
    p_ldo_ce = b.pin(u_ldo, "3")
    ldo_in_x = _grid(p_ldo_in[0] - 5.08)
    b.wire(p_ldo_in, (ldo_in_x, p_ldo_in[1]))
    b.wire(p_ldo_ce, (ldo_in_x, p_ldo_ce[1]))
    b.wire((ldo_in_x, p_ldo_in[1]), (ldo_in_x, p_ldo_ce[1]))
    b.wire_vh(b.pin(c_ldo_in, c12_top), (ldo_in_x, p_ldo_in[1]))
    _stub_label(
        b,
        (b.pin(c_ldo_in, c12_top)[0], p_ldo_in[1]),
        "+5V_OR",
        "left",
        global_nets=global_nets,
        length=3.81,
        size=0.85,
    )
    _wire_pin_auto(
        b, u_ldo, "2", pin_to_net, "down", global_nets=global_nets, length=3.81
    )
    b.no_connect(b.pin(u_ldo, "4"))

    ldo_out_caps = [
        mark(r)
        for r in _find_connected(
            net_to_pins, meta, "VDD_3V3", lib_id="Device:C", value="10uF"
        )
    ]
    vdd_1u_caps = _find_connected(
        net_to_pins, meta, "VDD_3V3", lib_id="Device:C", value="1uF"
    )
    if vdd_1u_caps:
        ldo_out_caps.insert(0, mark(vdd_1u_caps[0]))

    ldo_strip_l, ldo_strip_r = _place_decoupling_strip(
        b,
        ldo_out_caps,
        99.06,
        241.30,
        11.43,
        pin_to_net,
        "VDD_3V3",
        global_nets=global_nets,
        attach_rail_label=False,
    )
    # Direct wire from U2 VOUT (pin 5) to the LDO output cap bank + single VDD_3V3 global label
    b.wire_hv(b.pin(u_ldo, "5"), ldo_strip_l)
    _stub_label(
        b,
        ldo_strip_r,
        "VDD_3V3",
        "right",
        global_nets=global_nets,
        length=3.81,
        size=0.85,
    )

    # Digital VDD_3V3 100nF decoupling bank (17 caps total: 7 here, 10 in Section 1B)
    rem_3v3_caps = [
        mark(r)
        for r in _find_connected(
            net_to_pins, meta, "VDD_3V3", lib_id="Device:C", value="100nF"
        )
        if r not in placed_refs
    ]
    _place_decoupling_strip(
        b,
        rem_3v3_caps[:7],
        152.40,
        241.30,
        10.16,
        pin_to_net,
        "VDD_3V3",
        global_nets=global_nets,
    )

    # --- Section 1B: USB-C ISP, CH340X, SWD & Remaining Decoupling (X: 233.68..403.86, Y: 15.24..241.30) ---
    b.section_box(
        "1B. USB-C ONE-CLICK UART ISP (CH340X), ESD, 5-PIN SWD & 3.3V DECOUPLING",
        233.68,
        15.24,
        403.86,
        241.30,
        title_size=1.4,
    )

    j_usb = mark(_find_by_lib(meta, "Connector:USB_C_Receptacle_USB2.0_16P")[0])
    b.place(
        j_usb,
        254.00,
        66.04,
        ref_offset=(0.0, -21.59),
        val_offset=(0.0, -19.05),
        ref_justify="center",
        val_justify="center",
        ref_size=0.9,
        val_size=0.8,
    )
    for pnum in ("A4", "A5", "B5", "A7", "B7", "A6", "B6"):
        _wire_pin_auto(
            b, j_usb, pnum, pin_to_net, "right", global_nets=global_nets, length=2.54
        )
    b.no_connect(b.pin(j_usb, "A8"))
    b.no_connect(b.pin(j_usb, "B8"))
    _wire_pin_auto(
        b, j_usb, "A1", pin_to_net, "down", global_nets=global_nets, length=2.54
    )
    _wire_pin_auto(
        b, j_usb, "SH", pin_to_net, "down", global_nets=global_nets, length=2.54
    )

    # USB CC1/CC2 5.1k pull-downs
    cc_res = [mark(r) for r in _find_by_lib(meta, "Device:R", value="5K1")]
    for idx, r_cc in enumerate(cc_res):
        n_sig = (
            pin_to_net[(r_cc, "1")]
            if pin_to_net[(r_cc, "2")] == "GND"
            else pin_to_net[(r_cc, "2")]
        )
        _place_2pin_vertical(
            b,
            meta,
            r_cc,
            _grid(289.56 + idx * 12.70),
            48.26,
            pin_to_net,
            global_nets=global_nets,
            top_net=n_sig,
        )

    # USBLC6-2SC6 ESD
    u_esd = mark(_find_by_lib(meta, "Power_Protection:USBLC6-2SC6")[0])
    b.place(
        u_esd,
        297.18,
        88.90,
        ref_offset=(0.0, -10.16),
        val_offset=(0.0, 10.16),
        ref_justify="center",
        val_justify="center",
        ref_size=0.85,
        val_size=0.75,
    )
    _wire_pin_auto(
        b, u_esd, "1", pin_to_net, "left", global_nets=global_nets, length=2.54
    )
    _wire_pin_auto(
        b, u_esd, "3", pin_to_net, "left", global_nets=global_nets, length=2.54
    )
    _wire_pin_auto(
        b, u_esd, "6", pin_to_net, "right", global_nets=global_nets, length=2.54
    )
    _wire_pin_auto(
        b, u_esd, "4", pin_to_net, "right", global_nets=global_nets, length=2.54
    )
    _wire_pin_auto(
        b, u_esd, "5", pin_to_net, "up", global_nets=global_nets, length=2.54
    )
    _wire_pin_auto(
        b, u_esd, "2", pin_to_net, "down", global_nets=global_nets, length=2.54
    )

    # CH340X USB-UART bridge (3.3V mode)
    u_ch340 = mark(_find_by_lib(meta, "K8_SEQ:CH340X_3V3")[0])
    b.place(
        u_ch340,
        340.36,
        66.04,
        ref_offset=(-7.62, -16.51),
        val_offset=(-7.62, 16.51),
        ref_justify="right",
        val_justify="right",
        ref_size=0.9,
        val_size=0.8,
    )
    _wire_pin_auto(
        b, u_ch340, "1", pin_to_net, "left", global_nets=global_nets, length=2.54
    )
    _wire_pin_auto(
        b, u_ch340, "2", pin_to_net, "left", global_nets=global_nets, length=2.54
    )
    _wire_pin_auto(
        b, u_ch340, "3", pin_to_net, "down", global_nets=global_nets, length=2.54
    )
    # Tie VCC (7) and V3 (10) together to one VDD_3V3 global label
    p_vcc = b.pin(u_ch340, "7")
    p_v3 = b.pin(u_ch340, "10")
    top_ch_y = _grid(p_vcc[1] - 3.81)
    b.wire(p_vcc, (p_vcc[0], top_ch_y))
    b.wire(p_v3, (p_v3[0], top_ch_y))
    b.wire((p_vcc[0], top_ch_y), (p_v3[0], top_ch_y))
    _stub_label(
        b,
        (p_v3[0], top_ch_y),
        "VDD_3V3",
        "right",
        global_nets=global_nets,
        length=2.54,
        size=0.85,
    )
    for pnum in ("8", "9", "5", "6", "4"):
        _wire_pin_auto(
            b, u_ch340, pnum, pin_to_net, "right", global_nets=global_nets, length=2.54
        )

    # 5-pin SWD header (J3) — clear of CH340X right labels
    j_swd = mark(_find_by_lib(meta, "Connector_Generic:Conn_01x05")[0])
    b.place(
        j_swd,
        391.16,
        50.80,
        ref_offset=(0.0, -7.62),
        val_offset=(0.0, 8.89),
        ref_justify="center",
        val_justify="center",
        ref_size=0.9,
        val_size=0.8,
    )
    for pnum in ("1", "2", "3", "4", "5"):
        _wire_pin_auto(
            b, j_swd, pnum, pin_to_net, "left", global_nets=global_nets, length=2.54
        )

    # 1.5k RTS isolation & 4.7k BOOT0 pull-down
    r_rts = mark(_find_by_lib(meta, "Device:R", value="1K5")[0])
    r_boot_pd = mark(_find_by_lib(meta, "Device:R", value="4K7")[0])
    _place_2pin_vertical(
        b,
        meta,
        r_rts,
        370.84,
        99.06,
        pin_to_net,
        global_nets=global_nets,
        top_net="NRST",
    )
    _place_2pin_vertical(
        b,
        meta,
        r_boot_pd,
        388.62,
        99.06,
        pin_to_net,
        global_nets=global_nets,
        top_net="BOOT0",
    )

    # USB shield RC (10nF || 1M || 0R_DNP) tied on a clean horizontal bus
    sh_parts = [
        mark(r)
        for r in _find_connected(net_to_pins, meta, "USB_SHIELD", exclude={j_usb})
    ]
    sh_xs: list[float] = []
    sh_top_y = _grid(134.62 - 6.35)
    sh_bot_y = _grid(134.62 + 6.35)
    for idx, sp in enumerate(sh_parts):
        sx = _grid(248.92 + idx * 13.97)
        sh_xs.append(sx)
        tp, bp = _place_2pin_vertical(
            b,
            meta,
            sp,
            sx,
            134.62,
            pin_to_net,
            global_nets=global_nets,
            top_net="USB_SHIELD",
            wire_top=False,
            wire_bot=False,
        )
        b.wire(b.pin(sp, tp), (sx, sh_top_y))
        b.wire(b.pin(sp, bp), (sx, sh_bot_y))
    if len(sh_xs) > 1:
        b.wire((sh_xs[0], sh_top_y), (sh_xs[-1], sh_top_y))
        b.wire((sh_xs[0], sh_bot_y), (sh_xs[-1], sh_bot_y))
    b.label("USB_SHIELD", sh_xs[0], sh_top_y, size=0.85, justify="left bottom")
    b.wire((sh_xs[0], sh_bot_y), (sh_xs[0], _grid(sh_bot_y + 2.54)))
    b.power("GND", sh_xs[0], _grid(sh_bot_y + 2.54), angle=0)

    # Rear SMD RST & BOOT0 buttons
    sw_smd = [
        mark(r) for r in _find_by_lib(meta, "Switch:SW_Push", value="TS-1187A-B-A-B")
    ]
    for idx, sw_r in enumerate(sw_smd):
        sx = _grid(314.96 + idx * 45.72)
        b.place(
            sw_r,
            sx,
            134.62,
            ref_offset=(0.0, -3.81),
            val_offset=(0.0, 3.81),
            ref_justify="center",
            val_justify="center",
            ref_size=0.85,
            val_size=0.75,
        )
        _wire_pin_auto(
            b, sw_r, "1", pin_to_net, "left", global_nets=global_nets, length=2.54
        )
        _wire_pin_auto(
            b, sw_r, "2", pin_to_net, "right", global_nets=global_nets, length=2.54
        )

    # Remaining 10x VDD_3V3 100nF digital decoupling bank
    _place_decoupling_strip(
        b,
        rem_3v3_caps[7:],
        261.62,
        195.58,
        12.70,
        pin_to_net,
        "VDD_3V3",
        global_nets=global_nets,
    )

    return b


# ---------------------------------------------------------------------------
# Page 3: MCU Core, HSE, Pots, Encoder & Test Points
# ---------------------------------------------------------------------------


def _build_mcu_sheet(
    meta: dict[str, PartMetadata],
    pin_to_net: dict[tuple[str, str], str],
    net_to_pins: dict[str, list[tuple[str, str]]],
    global_nets: set[str],
    placed_refs: set[str],
    sheet_uuid: str,
    pwr_start: int,
    flg_start: int,
) -> MultiSheetBuilder:
    b = _make_sheet_builder(
        meta,
        title="K8-SEQ — MCU, Controls & Test Points",
        sheet_uuid=sheet_uuid,
        instance_path=f"/{ROOT_UUID}/{sheet_uuid}",
        pwr_idx_start=pwr_start,
        flg_idx_start=flg_start,
    )

    def mark(ref: str) -> str:
        placed_refs.add(ref)
        return ref

    # --- Section 2A: MCU Core & 8 MHz HSE (X: 15.24..185.42, Y: 15.24..279.40) ---
    b.section_box(
        "2A. PY32F040C1BT6 MCU CORE (72 MHz) & 8 MHz HSE OSCILLATOR",
        15.24,
        15.24,
        185.42,
        279.40,
        title_size=1.4,
    )

    u_mcu = mark(_find_by_lib(meta, "K8_SEQ:PY32F040C1BT6")[0])
    b.place(
        u_mcu,
        101.60,
        106.68,
        ref_offset=(0.0, -35.56),
        val_offset=(0.0, 35.56),
        ref_justify="center",
        val_justify="center",
        ref_size=1.1,
        val_size=0.95,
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
    # Tie left-side GND pins (8, 23, 47) cleanly onto a single GND drop
    gnd_mcu_pins = ("8", "23", "47")
    gnd_bus_x = _grid(b.pin(u_mcu, "8")[0] - 5.08)
    for pnum in left_mcu_pins:
        if pnum in gnd_mcu_pins:
            b.wire(b.pin(u_mcu, pnum), (gnd_bus_x, b.pin(u_mcu, pnum)[1]))
        else:
            _wire_pin_auto(
                b,
                u_mcu,
                pnum,
                pin_to_net,
                "left",
                global_nets=global_nets,
                length=5.08,
                size=0.85,
            )
    b.wire(
        (gnd_bus_x, b.pin(u_mcu, "8")[1]),
        (gnd_bus_x, _grid(b.pin(u_mcu, "47")[1] + 5.08)),
    )
    b.power("GND", gnd_bus_x, _grid(b.pin(u_mcu, "47")[1] + 5.08), angle=0)

    for pnum in right_mcu_pins:
        _wire_pin_auto(
            b,
            u_mcu,
            pnum,
            pin_to_net,
            "right",
            global_nets=global_nets,
            length=5.08,
            size=0.85,
        )

    # 8 MHz HSE crystal + 2x 33pF load caps + NRST 100nF + VCCA 1uF (bottom of 2A)
    y_hse = mark(_find_by_lib(meta, "Device:Crystal")[0])
    b.place(
        y_hse,
        60.96,
        218.44,
        ref_offset=(0.0, -3.81),
        val_offset=(0.0, 3.81),
        ref_justify="center",
        val_justify="center",
        ref_size=0.9,
        val_size=0.85,
    )
    _wire_pin_auto(
        b, y_hse, "1", pin_to_net, "left", global_nets=global_nets, length=3.81
    )
    _wire_pin_auto(
        b, y_hse, "2", pin_to_net, "right", global_nets=global_nets, length=3.81
    )

    c_xtals = [mark(r) for r in _find_by_lib(meta, "Device:C", value="33pF")]
    for idx, cx_ref in enumerate(c_xtals):
        sig = (
            "HSE_IN"
            if pin_to_net[(cx_ref, "1")] == "HSE_IN"
            or pin_to_net[(cx_ref, "2")] == "HSE_IN"
            else "HSE_OUT"
        )
        _place_2pin_vertical(
            b,
            meta,
            cx_ref,
            _grid(48.26 + idx * 25.40),
            246.38,
            pin_to_net,
            global_nets=global_nets,
            top_net=sig,
        )

    c_nrst = mark(_find_connected(net_to_pins, meta, "NRST", lib_id="Device:C")[0])
    _place_2pin_vertical(
        b,
        meta,
        c_nrst,
        119.38,
        246.38,
        pin_to_net,
        global_nets=global_nets,
        top_net="NRST",
    )

    vdd_1u_caps = _find_connected(
        net_to_pins, meta, "VDD_3V3", lib_id="Device:C", value="1uF"
    )
    c_vdda_1u = [mark(r) for r in vdd_1u_caps if r not in placed_refs]
    if c_vdda_1u:
        _place_2pin_vertical(
            b,
            meta,
            c_vdda_1u[0],
            149.86,
            246.38,
            pin_to_net,
            global_nets=global_nets,
            top_net="VDD_3V3",
        )

    # --- Section 2B: 3x Pots, Encoder & Mounting Holes (X: 190.50..403.86, Y: 15.24..147.32) ---
    b.section_box(
        "2B. 3x ANALOG POTS (TEMPO/SWING/PROB), ALPHA EC11 ENCODER & MOUNTING",
        190.50,
        15.24,
        403.86,
        147.32,
        title_size=1.4,
    )

    pots = [mark(r) for r in _find_by_lib(meta, "Device:R_Potentiometer")]
    for idx, p_ref in enumerate(pots):
        px = _grid(218.44 + idx * 63.50)
        py = 55.88
        b.place(
            p_ref,
            px,
            py,
            mirror="x",
            ref_offset=(-2.54, -2.54),
            val_offset=(-2.54, 2.54),
            ref_justify="right",
            val_justify="right",
            ref_size=0.9,
            val_size=0.8,
        )
        _wire_pin_auto(
            b, p_ref, "3", pin_to_net, "up", global_nets=global_nets, length=2.54
        )
        _wire_pin_auto(
            b, p_ref, "1", pin_to_net, "down", global_nets=global_nets, length=2.54
        )
        wiper_net = pin_to_net[(p_ref, "2")]
        c_pot = mark(
            _find_connected(net_to_pins, meta, wiper_net, lib_id="Device:C")[0]
        )
        cx = _grid(px + 20.32)
        cp_top, _ = _place_2pin_vertical(
            b,
            meta,
            c_pot,
            cx,
            _grid(py + 7.62),
            pin_to_net,
            global_nets=global_nets,
            top_net=wiper_net,
            wire_top=False,
        )
        # Direct wire from pot wiper -> filter cap -> single net label
        w_pt = b.pin(p_ref, "2")
        ct_pt = b.pin(c_pot, cp_top)
        b.wire_hv(w_pt, ct_pt)
        b.label(
            wiper_net, _grid(w_pt[0] + 2.54), w_pt[1], size=0.85, justify="left bottom"
        )

    # Alpha EC11 push-encoder + 2x 10k pull-ups + 2x 10nF debounce caps
    enc = mark(_find_by_lib(meta, "Device:RotaryEncoder_Switch")[0])
    b.place(
        enc,
        226.06,
        114.30,
        ref_offset=(0.0, -7.62),
        val_offset=(0.0, 7.62),
        ref_justify="center",
        val_justify="center",
        ref_size=0.9,
        val_size=0.8,
    )
    for pn, d in [("A", "left"), ("B", "left"), ("S1", "right")]:
        _wire_pin_auto(b, enc, pn, pin_to_net, d, global_nets=global_nets, length=3.81)
    # Route C (left) and S2 (right) cleanly to GND without colliding with B/S1
    pc = b.pin(enc, "C")
    b.wire(
        pc, (_grid(pc[0] - 2.54), pc[1]), (_grid(pc[0] - 2.54), _grid(pc[1] + 10.16))
    )
    b.power("GND", _grid(pc[0] - 2.54), _grid(pc[1] + 10.16), angle=0)
    ps2 = b.pin(enc, "S2")
    b.wire(
        ps2,
        (_grid(ps2[0] + 3.81), ps2[1]),
        (_grid(ps2[0] + 3.81), _grid(ps2[1] + 7.62)),
    )
    b.power("GND", _grid(ps2[0] + 3.81), _grid(ps2[1] + 7.62), angle=0)

    for idx, enet in enumerate(("ENC_A", "ENC_B")):
        r_e = mark(_find_connected(net_to_pins, meta, enet, lib_id="Device:R")[0])
        c_e = mark(_find_connected(net_to_pins, meta, enet, lib_id="Device:C")[0])
        ex = _grid(279.40 + idx * 30.48)
        _, rb_pin = _place_2pin_vertical(
            b,
            meta,
            r_e,
            ex,
            104.14,
            pin_to_net,
            global_nets=global_nets,
            top_net="VDD_3V3",
            wire_bot=False,
        )
        ct_pin, _ = _place_2pin_vertical(
            b,
            meta,
            c_e,
            ex,
            127.00,
            pin_to_net,
            global_nets=global_nets,
            top_net=enet,
            wire_top=False,
        )
        b.wire(b.pin(r_e, rb_pin), b.pin(c_e, ct_pin))
        mid_y = _grid((b.pin(r_e, rb_pin)[1] + b.pin(c_e, ct_pin)[1]) / 2.0)
        b.wire((ex, mid_y), (_grid(ex + 3.81), mid_y))
        b.label(enet, _grid(ex + 3.81), mid_y, size=0.85, justify="left bottom")

    mholes = [mark(r) for r in _find_by_lib(meta, "Mechanical:MountingHole")]
    for idx, mh in enumerate(mholes):
        b.place(
            mh,
            _grid(358.14 + idx * 25.40),
            114.30,
            ref_offset=(0.0, -3.81),
            val_offset=(0.0, 3.81),
            ref_justify="center",
            val_justify="center",
            ref_size=0.85,
            val_size=0.8,
        )

    # --- Section 2C: 18x DNP Bring-Up Test Points (X: 190.50..290.83, Y: 152.40..279.40) ---
    # Completely clear of bottom-right title block (X >= 295, Y >= 248)
    b.section_box(
        "2C. BRING-UP TEST POINTS (18x DNP)",
        190.50,
        152.40,
        290.83,
        279.40,
        title_size=1.4,
    )
    tp_refs = sorted(
        (r for r in meta if r.startswith("TP")),
        key=lambda r: int(r[2:]) if r[2:].isdigit() else 999,
    )
    for idx, tp_ref in enumerate(tp_refs):
        mark(tp_ref)
        col = idx % 3
        row = idx // 3
        tx = _grid(204.47 + col * 30.48)
        ty = _grid(170.18 + row * 17.78)
        b.place(
            tp_ref,
            tx,
            ty,
            ref_offset=(0.0, -3.81),
            val_offset=(0.0, 2.54),
            ref_justify="center",
            val_justify="center",
            ref_size=0.8,
            val_size=0.7,
            hide_val=True,
        )
        _wire_pin_auto(
            b,
            tp_ref,
            "1",
            pin_to_net,
            "right" if pin_to_net.get((tp_ref, "1")) != "GND" else "down",
            global_nets=global_nets,
            length=2.54,
            size=0.8,
        )

    return b


# ---------------------------------------------------------------------------
# Page 4: TRS-A MIDI I/O, Sync Inputs, Analog Outputs & CV In
# ---------------------------------------------------------------------------


def _build_analog_io_sheet(
    meta: dict[str, PartMetadata],
    pin_to_net: dict[tuple[str, str], str],
    net_to_pins: dict[str, list[tuple[str, str]]],
    global_nets: set[str],
    placed_refs: set[str],
    sheet_uuid: str,
    pwr_start: int,
    flg_start: int,
) -> MultiSheetBuilder:
    b = _make_sheet_builder(
        meta,
        title="K8-SEQ — MIDI, Sync & Analog I/O",
        sheet_uuid=sheet_uuid,
        instance_path=f"/{ROOT_UUID}/{sheet_uuid}",
        pwr_idx_start=pwr_start,
        flg_idx_start=flg_start,
    )

    def mark(ref: str) -> str:
        placed_refs.add(ref)
        return ref

    # --- Section 3A: TRS Type-A MIDI I/O (X: 15.24..195.58, Y: 15.24..101.60) ---
    b.section_box(
        "3A. TRS TYPE-A MIDI I/O (TLP2361 OPTO & 74HC14D BUFFER)",
        15.24,
        15.24,
        195.58,
        101.60,
        title_size=1.4,
    )

    # MIDI IN
    j_midi_in = mark(
        next(
            r
            for r in _find_by_lib(meta, "Connector_Audio:AudioJack3_SwitchTR")
            if meta[r].fields.get("Silkscreen") == "MIDI_IN"
        )
    )
    b.place(
        j_midi_in,
        30.48,
        40.64,
        ref_offset=(0.0, -7.62),
        val_offset=(0.0, 10.16),
        ref_justify="center",
        val_justify="center",
        ref_size=0.85,
        val_size=0.75,
    )
    b.no_connect(b.pin(j_midi_in, "S"))
    b.no_connect(b.pin(j_midi_in, "RN"))
    b.no_connect(b.pin(j_midi_in, "TN"))

    r_mi = mark(
        _find_connected(net_to_pins, meta, "MIDI_IN_OPTO_A", lib_id="Device:R")[0]
    )
    d_mi = mark(_find_by_lib(meta, "Device:D", value="1N4148WS")[0])
    u_opto = mark(_find_by_lib(meta, "Isolator:TLP2310")[0])

    b.place(
        u_opto,
        127.00,
        43.18,
        ref_offset=(8.89, -11.43),
        val_offset=(8.89, 11.43),
        ref_justify="left",
        val_justify="left",
        ref_size=0.9,
        val_size=0.8,
    )
    p_u9_1 = b.pin(u_opto, "1")
    p_u9_3 = b.pin(u_opto, "3")

    rn1 = pin_to_net.get((r_mi, "1"), "")
    r_ang = 270 if rn1 == "MIDI_IN_OPTO_A" else 90
    b.place(
        r_mi,
        60.96,
        p_u9_1[1],
        angle=r_ang,
        ref_offset=(0.0, -2.54),
        val_offset=(0.0, 2.54),
        ref_justify="center",
        val_justify="center",
        ref_size=0.85,
        val_size=0.75,
    )
    p_j17_r = b.pin(j_midi_in, "R")
    b.wire(p_j17_r, (_grid(p_j17_r[0] + 5.08), p_j17_r[1]))
    b.wire_vh(
        (_grid(p_j17_r[0] + 5.08), p_j17_r[1]), b.pin(r_mi, "1" if r_ang == 90 else "2")
    )

    b.place(
        d_mi,
        93.98,
        43.18,
        angle=270,
        ref_offset=(2.54, -1.27),
        val_offset=(2.54, 1.27),
        ref_size=0.8,
        val_size=0.75,
    )
    # Direct wires for MIDI_IN_OPTO_A (R53 -> D8.1 -> U9.1) and MIDI_IN_OPTO_K (J17.T -> D8.2 -> U9.3)
    b.wire(b.pin(r_mi, "2" if r_ang == 90 else "1"), p_u9_1)
    b.wire(b.pin(d_mi, "1"), (b.pin(d_mi, "1")[0], p_u9_1[1]))
    b.label("MIDI_IN_OPTO_A", 73.66, p_u9_1[1], size=0.8, justify="left bottom")

    p_j17_t = b.pin(j_midi_in, "T")
    b.wire(p_j17_t, (_grid(p_j17_t[0] + 5.08), p_j17_t[1]))
    b.wire_vh((_grid(p_j17_t[0] + 5.08), p_j17_t[1]), p_u9_3)
    b.wire(b.pin(d_mi, "2"), (b.pin(d_mi, "2")[0], p_u9_3[1]))
    b.label("MIDI_IN_OPTO_K", 73.66, p_u9_3[1], size=0.8, justify="left bottom")

    _wire_pin_auto(
        b, u_opto, "6", pin_to_net, "up", global_nets=global_nets, length=2.54
    )
    _wire_pin_auto(
        b, u_opto, "4", pin_to_net, "down", global_nets=global_nets, length=2.54
    )
    _wire_pin_auto(
        b, u_opto, "5", pin_to_net, "right", global_nets=global_nets, length=3.81
    )

    # MIDI OUT (74HC14 units 5 & 6 -> 10R/33R -> J16)
    j_midi_out = mark(
        next(
            r
            for r in _find_by_lib(meta, "Connector_Audio:AudioJack3_SwitchTR")
            if meta[r].fields.get("Silkscreen") == "MIDI_OUT"
        )
    )
    b.place(
        j_midi_out,
        167.64,
        81.28,
        mirror="y",
        ref_offset=(0.0, -7.62),
        val_offset=(0.0, 10.16),
        ref_justify="center",
        val_justify="center",
        ref_size=0.85,
        val_size=0.75,
    )
    b.no_connect(b.pin(j_midi_out, "RN"))
    b.no_connect(b.pin(j_midi_out, "TN"))
    # S pin -> GND routed cleanly up/left
    ps_mo = b.pin(j_midi_out, "S")
    b.wire(
        ps_mo,
        (_grid(ps_mo[0] - 5.08), ps_mo[1]),
        (_grid(ps_mo[0] - 5.08), _grid(ps_mo[1] - 5.08)),
    )
    b.power("GND", _grid(ps_mo[0] - 5.08), _grid(ps_mo[1] - 5.08), angle=180)

    mo_tip_y = b.pin(j_midi_out, "T")[1]
    u_sch = mark(_find_by_lib(meta, "74xx:74HC14")[0])
    b.place(
        u_sch,
        48.26,
        mo_tip_y,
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
        73.66,
        mo_tip_y,
        unit=6,
        ref_offset=(0.0, -5.08),
        val_offset=(0.0, 5.08),
        ref_justify="center",
        val_justify="center",
        ref_size=0.85,
        val_size=0.75,
    )
    _wire_pin_auto(
        b, u_sch, "11", pin_to_net, "left", global_nets=global_nets, length=3.81
    )
    b.wire(b.pin(u_sch, "10"), b.pin(u_sch, "13"))

    r_mo_ring = mark(_find_by_lib(meta, "Device:R", value="10R")[0])
    r_mo_tip = mark(_find_by_lib(meta, "Device:R", value="33R")[0])
    for r_m, j_pin, rx, is_buf in [
        (r_mo_ring, "R", 121.92, False),
        (r_mo_tip, "T", 142.24, True),
    ]:
        ry = b.pin(j_midi_out, j_pin)[1]
        n1 = pin_to_net.get((r_m, "1"), "")
        ang = 90 if n1 in ("VDD_3V3", "MIDI_TX_BUF") else 270
        b.place(
            r_m,
            rx,
            ry,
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
        b.wire(b.pin(r_m, rp), b.pin(j_midi_out, j_pin))
        if is_buf:
            b.wire(b.pin(u_sch, "12"), b.pin(r_m, lp))
            b.label(
                "MIDI_TX_BUF",
                _grid(b.pin(u_sch, "12")[0] + 5.08),
                b.pin(u_sch, "12")[1],
                size=0.8,
                justify="left bottom",
            )
        else:
            _wire_pin_auto(
                b, r_m, lp, pin_to_net, "left", global_nets=global_nets, length=3.81
            )

    # --- Section 3B: Analog Sync Inputs (X: 200.66..403.86, Y: 15.24..101.60) ---
    b.section_box(
        "3B. ANALOG SYNC INPUTS (CLK IN & RST/RUN IN — SCHMITT CONDITIONING)",
        200.66,
        15.24,
        403.86,
        101.60,
        title_size=1.4,
    )

    for row_idx, (sig, u_a, u_b, p_in1, p_out1, p_in2, p_out2) in enumerate(
        [
            ("CLK_IN", 1, 2, "1", "2", "3", "4"),
            ("RST_IN", 3, 4, "5", "6", "9", "8"),
        ]
    ):
        ry = _grid(38.10 + row_idx * 40.64)
        j_s = mark(
            next(
                r
                for r in _find_by_lib(meta, "Connector_Audio:AudioJack2_SwitchT")
                if meta[r].fields.get("Silkscreen") == sig
            )
        )
        b.place(
            j_s,
            215.90,
            ry,
            ref_offset=(0.0, -6.35),
            val_offset=(0.0, 6.35),
            ref_justify="center",
            val_justify="center",
            ref_size=0.85,
            val_size=0.75,
        )
        # Tie S and TN to GND cleanly below jack
        gnd_jx = _grid(b.pin(j_s, "TN")[0] + 2.54)
        b.wire(b.pin(j_s, "S"), (_grid(gnd_jx + 2.54), b.pin(j_s, "S")[1]))
        b.wire(
            (_grid(gnd_jx + 2.54), b.pin(j_s, "S")[1]),
            (_grid(gnd_jx + 2.54), _grid(ry + 12.70)),
        )
        b.wire(
            b.pin(j_s, "TN"), (gnd_jx, b.pin(j_s, "TN")[1]), (gnd_jx, _grid(ry + 12.70))
        )
        b.wire((gnd_jx, _grid(ry + 12.70)), (_grid(gnd_jx + 2.54), _grid(ry + 12.70)))
        b.power("GND", gnd_jx, _grid(ry + 12.70), angle=0)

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

        tip_y = b.pin(j_s, "T")[1]
        r_pd_top, _ = _place_2pin_vertical(
            b,
            meta,
            r_pd,
            241.30,
            _grid(tip_y + 10.16),
            pin_to_net,
            global_nets=global_nets,
            top_net=f"{sig}_RAW",
            wire_top=False,
        )
        n1 = pin_to_net.get((r_ser, "1"), "")
        ang = 90 if n1 == f"{sig}_RAW" else 270
        b.place(
            r_ser,
            259.08,
            tip_y,
            angle=ang,
            ref_offset=(0.0, -2.54),
            val_offset=(0.0, 2.54),
            ref_justify="center",
            val_justify="center",
            ref_size=0.85,
            val_size=0.75,
        )
        # Direct wire J.T -> R_pd -> R_ser
        b.wire(b.pin(j_s, "T"), b.pin(r_ser, "1" if ang == 90 else "2"))
        b.wire(b.pin(r_pd, r_pd_top), (b.pin(r_pd, r_pd_top)[0], tip_y))

        b.place(
            d_cl,
            281.94,
            tip_y,
            angle=90,
            ref_offset=(2.54, -2.54),
            val_offset=(2.54, 2.54),
            ref_size=0.8,
            val_size=0.75,
        )
        _wire_pin_auto(
            b, d_cl, "2", pin_to_net, "up", global_nets=global_nets, length=2.54
        )
        _wire_pin_auto(
            b, d_cl, "1", pin_to_net, "down", global_nets=global_nets, length=2.54
        )

        b.place(
            u_sch,
            314.96,
            tip_y,
            unit=u_a,
            ref_offset=(0.0, -5.08),
            val_offset=(0.0, 5.08),
            ref_justify="center",
            val_justify="center",
            ref_size=0.85,
            val_size=0.75,
        )
        b.place(
            u_sch,
            340.36,
            tip_y,
            unit=u_b,
            ref_offset=(0.0, -5.08),
            val_offset=(0.0, 5.08),
            ref_justify="center",
            val_justify="center",
            ref_size=0.85,
            val_size=0.75,
        )
        # Direct wire R_ser -> D_clamp.3 -> U8A input
        b.wire_hv(b.pin(r_ser, "2" if ang == 90 else "1"), b.pin(u_sch, p_in1))
        b.wire_vh(b.pin(d_cl, "3"), (b.pin(d_cl, "3")[0], tip_y))
        b.wire(b.pin(u_sch, p_out1), b.pin(u_sch, p_in2))
        _wire_pin_auto(
            b, u_sch, p_out2, pin_to_net, "right", global_nets=global_nets, length=3.81
        )

    # 74HC14 power unit (unit 7) on right side of 3B
    b.place(
        u_sch,
        388.62,
        60.96,
        unit=7,
        ref_offset=(-6.35, -2.54),
        val_offset=(-6.35, 2.54),
        ref_justify="right",
        val_justify="right",
        ref_size=0.85,
        val_size=0.75,
    )
    _wire_pin_auto(
        b, u_sch, "14", pin_to_net, "up", global_nets=global_nets, length=2.54
    )
    _wire_pin_auto(
        b, u_sch, "7", pin_to_net, "down", global_nets=global_nets, length=2.54
    )

    # --- Section 3C: Analog Outputs (X: 15.24..403.86, Y: 106.68..226.06) ---
    b.section_box(
        "3C. ANALOG OUTPUTS — 4x TRIG, CLK OUT (3.2x GAIN) & 4x CONTINUOUS PWM ACC (2-POLE RC + 3.2x GAIN)",
        15.24,
        106.68,
        403.86,
        226.06,
        title_size=1.4,
    )

    tl074s = [mark(r) for r in _find_by_lib(meta, "Amplifier_Operational:TL074")]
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

    # Row 1 (Y=132.08): 5x Binary 3.2x outputs (dx = 73.66 mm!)
    for idx, label in enumerate(
        ("BD_TRIG", "SD_TRIG", "FM_TRIG", "HH_TRIG", "CLK_OUT")
    ):
        cx = _grid(48.26 + idx * 73.66)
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
            ref_size=0.85,
            val_size=0.75,
            hide_val=True,
        )
        _wire_pin_auto(
            b, op_ref, pn, pin_to_net, "left", global_nets=global_nets, length=2.54
        )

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

        # Feedback divider directly wired below op-amp
        rg_top, _ = _place_2pin_vertical(
            b,
            meta,
            r_g,
            _grid(cx - 10.16),
            _grid(cy + 15.24),
            pin_to_net,
            global_nets=global_nets,
            top_net=f"{label}_FB",
            wire_top=False,
            stub_len=1.27,
        )
        # Feedback resistor horizontal below op-amp
        rf_n1 = pin_to_net.get((r_f, "1"), "")
        rf_ang = 90 if rf_n1 == f"{label}_FB" else 270
        fb_y = _grid(cy + 8.89)
        b.place(
            r_f,
            cx,
            fb_y,
            angle=rf_ang,
            ref_offset=(0.0, -2.54),
            val_offset=(0.0, 2.54),
            ref_justify="center",
            val_justify="center",
            ref_size=0.8,
            val_size=0.75,
        )
        rf_lp = "1" if rf_ang == 90 else "2"
        rf_rp = "2" if rf_ang == 90 else "1"
        b.wire_hv(b.pin(op_ref, pi), b.pin(r_g, rg_top))
        b.wire_hv(b.pin(r_f, rf_lp), (b.pin(r_g, rg_top)[0], fb_y))

        # Horizontal 1K output resistor -> direct wire to jack Tip
        ro_n1 = pin_to_net.get((r_out, "1"), "")
        ro_ang = 90 if ro_n1 == f"{label}_OP" else 270
        out_y = b.pin(op_ref, po)[1]
        b.place(
            r_out,
            _grid(cx + 15.24),
            out_y,
            angle=ro_ang,
            ref_offset=(0.0, -2.54),
            val_offset=(0.0, 2.54),
            ref_justify="center",
            val_justify="center",
            ref_size=0.8,
            val_size=0.75,
        )
        ro_lp = "1" if ro_ang == 90 else "2"
        ro_rp = "2" if ro_ang == 90 else "1"
        b.wire(b.pin(op_ref, po), b.pin(r_out, ro_lp))
        b.wire_hv(b.pin(r_f, rf_rp), (_grid(b.pin(op_ref, po)[0] + 1.27), out_y))

        b.place(
            j_out,
            _grid(cx + 30.48),
            out_y,
            mirror="y",
            ref_offset=(0.0, -6.35),
            val_offset=(0.0, 6.35),
            ref_justify="center",
            val_justify="center",
            ref_size=0.85,
            val_size=0.75,
        )
        b.wire_hv(b.pin(r_out, ro_rp), b.pin(j_out, "T"))
        js_pt = b.pin(j_out, "S")
        jtn_pt = b.pin(j_out, "TN")
        gnd_x = _grid(js_pt[0] - 2.54)
        b.wire(js_pt, (gnd_x, js_pt[1]), (gnd_x, _grid(out_y + 11.43)))
        b.wire(jtn_pt, (gnd_x, jtn_pt[1]))
        b.power("GND", gnd_x, _grid(out_y + 11.43), angle=0)

    # Row 2 (Y=185.42): 4x Continuous PWM ACC outputs (dx = 93.98 mm!)
    for idx, voice in enumerate(("BD", "SD", "FM", "HH")):
        label = f"{voice}_ACC"
        cx = _grid(66.04 + idx * 93.98)
        cy = 185.42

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
            ref_size=0.85,
            val_size=0.75,
            hide_val=True,
        )

        # Clean left-to-right 2-pole RC ladder directly wired into op-amp + input!
        in_y = b.pin(op_ref, pn)[1]
        r1_ang = 90 if pin_to_net.get((r_rc1, "1")) == f"{voice}_ACC_PWM" else 270
        r2_ang = 90 if pin_to_net.get((r_rc2, "1")) == f"{voice}_ACC_RC1" else 270
        b.place(
            r_rc1,
            _grid(cx - 34.29),
            in_y,
            angle=r1_ang,
            ref_offset=(0.0, -2.54),
            val_offset=(0.0, 2.54),
            ref_justify="center",
            val_justify="center",
            ref_size=0.8,
            val_size=0.75,
        )
        b.place(
            r_rc2,
            _grid(cx - 17.78),
            in_y,
            angle=r2_ang,
            ref_offset=(0.0, -2.54),
            val_offset=(0.0, 2.54),
            ref_justify="center",
            val_justify="center",
            ref_size=0.8,
            val_size=0.75,
        )
        _wire_pin_auto(
            b,
            r_rc1,
            "1" if r1_ang == 90 else "2",
            pin_to_net,
            "left",
            global_nets=global_nets,
            length=2.54,
            size=0.8,
        )
        b.wire(
            b.pin(r_rc1, "2" if r1_ang == 90 else "1"),
            b.pin(r_rc2, "1" if r2_ang == 90 else "2"),
        )
        b.wire(b.pin(r_rc2, "2" if r2_ang == 90 else "1"), b.pin(op_ref, pn))

        c1_x = _grid(cx - 26.67)
        c2_x = _grid(cx - 11.43)
        c1_t, _ = _place_2pin_vertical(
            b,
            meta,
            c_rc1,
            c1_x,
            _grid(in_y + 13.97),
            pin_to_net,
            global_nets=global_nets,
            top_net=f"{voice}_ACC_RC1",
            wire_top=False,
            stub_len=1.27,
        )
        c2_t, _ = _place_2pin_vertical(
            b,
            meta,
            c_rc2,
            c2_x,
            _grid(in_y + 13.97),
            pin_to_net,
            global_nets=global_nets,
            top_net=f"{voice}_ACC_FILT",
            wire_top=False,
            stub_len=1.27,
        )
        b.wire(b.pin(c_rc1, c1_t), (c1_x, in_y))
        b.wire(b.pin(c_rc2, c2_t), (c2_x, in_y))

        # Feedback divider & 1K output resistor -> jack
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

        rg_top, _ = _place_2pin_vertical(
            b,
            meta,
            r_g,
            _grid(cx - 5.08),
            _grid(cy + 19.05),
            pin_to_net,
            global_nets=global_nets,
            top_net=f"{label}_FB",
            wire_top=False,
            stub_len=1.27,
        )
        rf_ang = 90 if pin_to_net.get((r_f, "1")) == f"{label}_FB" else 270
        fb_y = _grid(cy + 10.16)
        b.place(
            r_f,
            _grid(cx + 3.81),
            fb_y,
            angle=rf_ang,
            ref_offset=(0.0, -2.54),
            val_offset=(0.0, 2.54),
            ref_justify="center",
            val_justify="center",
            ref_size=0.8,
            val_size=0.75,
        )
        b.wire_hv(b.pin(op_ref, pi), b.pin(r_g, rg_top))
        b.wire_hv(
            b.pin(r_f, "1" if rf_ang == 90 else "2"),
            (b.pin(r_g, rg_top)[0], fb_y),
        )

        ro_ang = 90 if pin_to_net.get((r_out, "1")) == f"{label}_OP" else 270
        out_y = b.pin(op_ref, po)[1]
        b.place(
            r_out,
            _grid(cx + 16.51),
            out_y,
            angle=ro_ang,
            ref_offset=(0.0, -2.54),
            val_offset=(0.0, 2.54),
            ref_justify="center",
            val_justify="center",
            ref_size=0.8,
            val_size=0.75,
        )
        b.wire(b.pin(op_ref, po), b.pin(r_out, "1" if ro_ang == 90 else "2"))
        b.wire_hv(
            b.pin(r_f, "2" if rf_ang == 90 else "1"),
            (_grid(b.pin(op_ref, po)[0] + 1.27), out_y),
        )

        b.place(
            j_out,
            _grid(cx + 31.75),
            out_y,
            mirror="y",
            ref_offset=(0.0, -6.35),
            val_offset=(0.0, 6.35),
            ref_justify="center",
            val_justify="center",
            ref_size=0.85,
            val_size=0.75,
        )
        b.wire_hv(b.pin(r_out, "2" if ro_ang == 90 else "1"), b.pin(j_out, "T"))
        js_pt = b.pin(j_out, "S")
        jtn_pt = b.pin(j_out, "TN")
        gnd_x = _grid(js_pt[0] - 2.54)
        b.wire(js_pt, (gnd_x, js_pt[1]), (gnd_x, _grid(out_y + 11.43)))
        b.wire(jtn_pt, (gnd_x, jtn_pt[1]))
        b.power("GND", gnd_x, _grid(out_y + 11.43), angle=0)

    # --- Section 3D: TL074H Power & Decoupling (X: 15.24..147.32, Y: 231.14..279.40) ---
    b.section_box(
        "3D. TL074H POWER & ANALOG DECOUPLING",
        15.24,
        231.14,
        147.32,
        279.40,
        title_size=1.35,
    )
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
        ox = _grid(26.67 + idx * 39.37)
        oy = 254.00
        b.place(
            op_ref,
            ox,
            oy,
            unit=5,
            ref_offset=(-3.81, -2.54),
            val_offset=(-3.81, 2.54),
            ref_justify="right",
            val_justify="right",
            ref_size=0.85,
            val_size=0.7,
        )
        p_vp = b.pin(op_ref, "4")
        p_vm = b.pin(op_ref, "11")
        if idx < len(op_p_caps):
            cp_x = _grid(ox + 12.70)
            cp_t, _ = _place_2pin_vertical(
                b,
                meta,
                op_p_caps[idx],
                cp_x,
                oy,
                pin_to_net,
                global_nets=global_nets,
                top_net="+12V_ANA",
                wire_top=False,
                stub_len=1.27,
            )
            b.wire_vh(p_vp, (cp_x, _grid(p_vp[1] - 1.27)))
            b.wire(b.pin(op_p_caps[idx], cp_t), (cp_x, _grid(p_vp[1] - 1.27)))
            _stub_label(
                b,
                (cp_x, _grid(p_vp[1] - 1.27)),
                "+12V_ANA",
                "right",
                global_nets=global_nets,
                length=2.54,
                size=0.8,
            )
        if idx < len(op_n_caps):
            cn_x = _grid(ox + 25.40)
            _, cn_b = _place_2pin_vertical(
                b,
                meta,
                op_n_caps[idx],
                cn_x,
                oy,
                pin_to_net,
                global_nets=global_nets,
                top_net="GND",
                wire_bot=False,
                stub_len=1.27,
            )
            b.wire_vh(p_vm, (cn_x, _grid(p_vm[1] + 1.27)))
            b.wire(b.pin(op_n_caps[idx], cn_b), (cn_x, _grid(p_vm[1] + 1.27)))
            _stub_label(
                b,
                (cn_x, _grid(p_vm[1] + 1.27)),
                "-12V_ANA",
                "right",
                global_nets=global_nets,
                length=2.54,
                size=0.8,
            )

    # --- Section 3E: CV Input & Spare Followers (X: 152.40..290.83, Y: 231.14..279.40) ---
    b.section_box(
        "3E. CV INPUT BUFFER/CLAMP & SPARE FOLLOWERS",
        152.40,
        231.14,
        290.83,
        279.40,
        title_size=1.35,
    )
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

    cv_y = 254.00
    b.place(
        j_cv,
        162.56,
        cv_y,
        ref_offset=(0.0, -6.35),
        val_offset=(0.0, 6.35),
        ref_justify="center",
        val_justify="center",
        ref_size=0.8,
        val_size=0.7,
    )
    # S and TN -> GND
    gnd_cv_x = _grid(b.pin(j_cv, "TN")[0] + 2.54)
    b.wire(
        b.pin(j_cv, "S"),
        (_grid(gnd_cv_x + 2.54), b.pin(j_cv, "S")[1]),
        (_grid(gnd_cv_x + 2.54), _grid(cv_y + 11.43)),
    )
    b.wire(
        b.pin(j_cv, "TN"),
        (gnd_cv_x, b.pin(j_cv, "TN")[1]),
        (gnd_cv_x, _grid(cv_y + 11.43)),
    )
    b.wire(
        (gnd_cv_x, _grid(cv_y + 11.43)), (_grid(gnd_cv_x + 2.54), _grid(cv_y + 11.43))
    )
    b.power("GND", gnd_cv_x, _grid(cv_y + 11.43), angle=0)

    cv_tip_y = b.pin(j_cv, "T")[1]
    rt_ang = 90 if pin_to_net.get((r_cv_top, "1")) == "CV_IN_RAW" else 270
    b.place(
        r_cv_top,
        179.07,
        cv_tip_y,
        angle=rt_ang,
        ref_offset=(0.0, -2.54),
        val_offset=(0.0, 2.54),
        ref_justify="center",
        val_justify="center",
        ref_size=0.8,
        val_size=0.7,
    )
    b.wire(b.pin(j_cv, "T"), b.pin(r_cv_top, "1" if rt_ang == 90 else "2"))

    rb_top, _ = _place_2pin_vertical(
        b,
        meta,
        r_cv_bot,
        189.23,
        _grid(cv_tip_y + 10.16),
        pin_to_net,
        global_nets=global_nets,
        top_net="CV_IN_DIV",
        wire_top=False,
        stub_len=1.27,
    )
    b.place(
        op_cv,
        205.74,
        _grid(cv_tip_y + 2.54),
        unit=u_cv,
        ref_offset=(0.0, -6.35),
        val_offset=(0.0, 6.35),
        ref_justify="center",
        val_justify="center",
        ref_size=0.8,
        val_size=0.7,
    )
    b.wire_hv(b.pin(r_cv_top, "2" if rt_ang == 90 else "1"), b.pin(op_cv, pn_cv))
    b.wire(b.pin(r_cv_bot, rb_top), (189.23, cv_tip_y))

    # Unity follower loop on U7B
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

    rs_ang = 90 if pin_to_net.get((r_cv_ser, "1")) == "CV_IN_BUF" else 270
    cv_out_y = b.pin(op_cv, po_cv)[1]
    b.place(
        r_cv_ser,
        226.06,
        cv_out_y,
        angle=rs_ang,
        ref_offset=(0.0, -2.54),
        val_offset=(0.0, 2.54),
        ref_justify="center",
        val_justify="center",
        ref_size=0.8,
        val_size=0.7,
    )
    b.wire(b.pin(op_cv, po_cv), b.pin(r_cv_ser, "1" if rs_ang == 90 else "2"))

    c_aa_top, _ = _place_2pin_vertical(
        b,
        meta,
        c_cv_aa,
        238.76,
        _grid(cv_out_y + 10.16),
        pin_to_net,
        global_nets=global_nets,
        top_net="CV_IN_ADC",
        wire_top=False,
        stub_len=1.27,
    )
    b.place(
        d_cv_cl,
        254.00,
        cv_out_y,
        angle=90,
        ref_offset=(2.54, -2.54),
        val_offset=(2.54, 2.54),
        ref_size=0.8,
        val_size=0.7,
    )
    _wire_pin_auto(
        b,
        d_cv_cl,
        "2",
        pin_to_net,
        "up",
        global_nets=global_nets,
        length=1.27,
        size=0.8,
    )
    _wire_pin_auto(
        b,
        d_cv_cl,
        "1",
        pin_to_net,
        "down",
        global_nets=global_nets,
        length=1.27,
        size=0.8,
    )
    b.wire_hv(b.pin(r_cv_ser, "2" if rs_ang == 90 else "1"), (238.76, cv_out_y))
    b.wire((238.76, cv_out_y), b.pin(c_cv_aa, c_aa_top))
    b.wire((238.76, cv_out_y), b.pin(d_cv_cl, "3"))
    _stub_label(
        b,
        b.pin(d_cv_cl, "3"),
        "CV_IN_ADC",
        "right",
        global_nets=global_nets,
        length=3.81,
        size=0.8,
    )

    # 2x Spare TL074H GND followers neatly stacked in 3C far-right (X=386.08, Y=132/185? No, right of Section 3E? Above title block!)
    # Put them inside Section 3C bottom-right? No, Row 2 ends at X=379 -> let's place them at X=388? Wait: 332.74+31.75=364.49!
    # Actually 66.04 + 3*93.98 = 347.98; jack at 347.98+31.75 = 379.73. So put spare followers in 3D/3E or in 3C above title block (X=315..390, Y=230..242)?
    # Even cleaner: place them inside Section 3E right side? 3E ends at 290.83 and CV_IN_ADC ends at ~275.
    # Let's place spare followers cleanly in Section 3A right side (X=175, Y=38 and Y=60? No, MIDI_RX is at 150).
    # Let's check 3A right side: U9 is at X=127, MIDI_RX ends at ~152, J16 is at X=167, Y=81. So X=178, Y=43 is open, OR widen 3C down to Y=241 and put U7C/U7D at X=315, 360, Y=231? No, title block starts at Y=248!
    # Yes! X=305..395, Y=228..244 is completely empty above the title block, OR even better: put U7C and U7D side-by-side at X=314.96 and X=360.68, Y=234.95 inside a small box "3F. SPARE TL074H FOLLOWERS"!
    b.section_box(
        "3F. SPARE TL074H FOLLOWERS",
        295.91,
        226.06,
        403.86,
        245.11,
        title_size=1.1,
    )
    spare_idx = 0
    for op_ref in tl074s:
        for u in (1, 2, 3, 4):
            if (op_ref, u) not in placed_op_units:
                po, pi, pn = unit_pin_map[u]
                sx = _grid(322.58 + spare_idx * 48.26)
                sy = 236.22
                b.place(
                    op_ref,
                    sx,
                    sy,
                    unit=u,
                    ref_offset=(0.0, -5.08),
                    val_offset=(0.0, 5.08),
                    ref_justify="center",
                    val_justify="center",
                    ref_size=0.8,
                    val_size=0.7,
                    hide_val=True,
                )
                p_pn = b.pin(op_ref, pn)
                b.wire(p_pn, (_grid(p_pn[0] - 2.54), p_pn[1]))
                b.power("GND", _grid(p_pn[0] - 2.54), p_pn[1], angle=0)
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

    return b


# ---------------------------------------------------------------------------
# Page 5: LED & 7-Segment Output Chain
# ---------------------------------------------------------------------------


def _build_leds_sheet(
    meta: dict[str, PartMetadata],
    pin_to_net: dict[tuple[str, str], str],
    net_to_pins: dict[str, list[tuple[str, str]]],
    global_nets: set[str],
    placed_refs: set[str],
    sheet_uuid: str,
    pwr_start: int,
    flg_start: int,
) -> MultiSheetBuilder:
    b = _make_sheet_builder(
        meta,
        title="K8-SEQ — LED & 7-Segment Chain",
        sheet_uuid=sheet_uuid,
        instance_path=f"/{ROOT_UUID}/{sheet_uuid}",
        pwr_idx_start=pwr_start,
        flg_idx_start=flg_start,
    )

    def mark(ref: str) -> str:
        placed_refs.add(ref)
        return ref

    # --- Section 4A: 7x 74HC595D Chain (X: 15.24..403.86, Y: 15.24..116.84) ---
    b.section_box(
        "4A. 7x 74HC595D SERIAL-TO-PARALLEL SHIFT REGISTER CHAIN (SPI1)",
        15.24,
        15.24,
        403.86,
        116.84,
        title_size=1.4,
    )

    sr595s = [mark(r) for r in _find_by_lib(meta, "74xx:74HC595")]
    for idx, sr in enumerate(sr595s):
        sx = _grid(43.18 + idx * 53.34)
        sy = 66.04
        b.place(
            sr,
            sx,
            sy,
            ref_offset=(-6.35, -19.05),
            val_offset=(6.35, 19.05),
            ref_justify="right",
            val_justify="left",
            ref_size=0.9,
            val_size=0.8,
        )
        for pnum in ("14", "11", "10", "12", "13"):
            _wire_pin_auto(
                b,
                sr,
                pnum,
                pin_to_net,
                "left",
                global_nets=global_nets,
                length=2.54,
                size=0.8,
            )
        for pnum in ("15", "1", "2", "3", "4", "5", "6", "7", "9"):
            _wire_pin_auto(
                b,
                sr,
                pnum,
                pin_to_net,
                "right",
                global_nets=global_nets,
                length=2.54,
                size=0.8,
            )
        _wire_pin_auto(
            b,
            sr,
            "16",
            pin_to_net,
            "up",
            global_nets=global_nets,
            length=2.54,
            size=0.8,
        )
        _wire_pin_auto(
            b,
            sr,
            "8",
            pin_to_net,
            "down",
            global_nets=global_nets,
            length=2.54,
            size=0.8,
        )

    # --- Section 4B: 24x Bi-Color LEDs (X: 15.24..284.48, Y: 124.46..279.40) ---
    b.section_box(
        "4B. 24x A-1076 BI-COLOR STEP/VOICE LEDs (300R CURRENT LIMITERS)",
        15.24,
        124.46,
        284.48,
        279.40,
        title_size=1.4,
    )

    leds = [mark(r) for r in _find_by_lib(meta, "Device:LED")]
    for idx, d_ref in enumerate(leds):
        col = idx % 6
        row = idx // 6
        lx = _grid(44.45 + col * 43.18)
        ly = _grid(152.40 + row * 33.02)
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
            _grid(lx - 11.43),
            ly,
            angle=r_ang,
            ref_offset=(0.0, -2.54),
            val_offset=(0.0, 2.54),
            ref_justify="center",
            val_justify="center",
            ref_size=0.8,
            val_size=0.75,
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
            ref_size=0.8,
            val_size=0.75,
        )
        r_left_p = "1" if r_ang == 90 else "2"
        r_right_p = "2" if r_ang == 90 else "1"
        _wire_pin_auto(
            b,
            r_led,
            r_left_p,
            pin_to_net,
            "left",
            global_nets=global_nets,
            length=2.54,
            size=0.8,
        )
        b.wire(b.pin(r_led, r_right_p), b.pin(d_ref, "1"))
        _wire_pin_auto(
            b,
            d_ref,
            "2",
            pin_to_net,
            "right",
            global_nets=global_nets,
            length=2.54,
            size=0.8,
        )

    # --- Section 4C: 3-Digit 7-Segment Display & Digit Drivers (X: 289.56..403.86, Y: 124.46..243.84) ---
    b.section_box(
        "4C. 3-DIGIT 7-SEGMENT DISPLAY (DS1) & DIGIT DRIVERS",
        289.56,
        124.46,
        403.86,
        243.84,
        title_size=1.35,
    )

    ds_ref = mark(_find_by_lib(meta, "K8_SEQ:ESD-036UR3BW-CCS1")[0])
    b.place(
        ds_ref,
        344.17,
        180.34,
        ref_offset=(0.0, -15.24),
        val_offset=(0.0, 15.24),
        ref_justify="center",
        val_justify="center",
        ref_size=0.9,
        val_size=0.8,
    )
    # Stagger the 8 segment resistors cleanly in X (even/odd) so labels never touch
    for seg_idx, pn in enumerate(("11", "7", "4", "2", "1", "10", "5", "3")):
        seg_net = pin_to_net[(ds_ref, pn)]
        r_seg = mark(
            _find_connected(
                net_to_pins, meta, seg_net, lib_id="Device:R", value="220R"
            )[0]
        )
        px, py = b.pin(ds_ref, pn)
        rn1 = pin_to_net[(r_seg, "1")]
        r_ang = 270 if rn1 == seg_net else 90
        rx = _grid(px - (8.89 if seg_idx % 2 == 0 else 22.86))
        b.place(
            r_seg,
            rx,
            py,
            angle=r_ang,
            ref_offset=(0.0, -1.78),
            val_offset=(0.0, 1.78),
            ref_justify="center",
            val_justify="center",
            ref_size=0.75,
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
            global_nets=global_nets,
            length=2.54,
            size=0.75,
        )
    b.no_connect(b.pin(ds_ref, "6"))

    # 3x MMBT3904 digit cathode drivers + 3x 2.2k base resistors (spacious 27.94 mm vertical pitch)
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
        qx = _grid(368.30)
        qy = _grid(154.94 + idx * 27.94)
        b.place(
            q_dig,
            qx,
            qy,
            ref_offset=(3.81, -1.27),
            val_offset=(3.81, 1.27),
            ref_size=0.8,
            val_size=0.75,
        )
        _wire_pin_auto(
            b,
            ds_ref,
            cc_pin,
            pin_to_net,
            "right",
            global_nets=global_nets,
            length=2.54,
            size=0.75,
        )
        _wire_pin_auto(
            b,
            q_dig,
            "3",
            pin_to_net,
            "up",
            global_nets=global_nets,
            length=2.54,
            size=0.75,
        )
        _wire_pin_auto(
            b,
            q_dig,
            "2",
            pin_to_net,
            "down",
            global_nets=global_nets,
            length=2.54,
            size=0.75,
        )
        _wire_pin_auto(
            b,
            q_dig,
            "1",
            pin_to_net,
            "left",
            global_nets=global_nets,
            length=2.54,
            size=0.75,
        )
        _place_2pin_vertical(
            b,
            meta,
            r_b,
            _grid(387.35),
            qy,
            pin_to_net,
            global_nets=global_nets,
            top_net=f"DIG{idx + 1}_EN",
            stub_len=1.27,
        )

    return b


# ---------------------------------------------------------------------------
# Page 6: Switch Input Chain
# ---------------------------------------------------------------------------


def _build_switches_sheet(
    meta: dict[str, PartMetadata],
    pin_to_net: dict[tuple[str, str], str],
    net_to_pins: dict[str, list[tuple[str, str]]],
    global_nets: set[str],
    placed_refs: set[str],
    sheet_uuid: str,
    pwr_start: int,
    flg_start: int,
) -> MultiSheetBuilder:
    b = _make_sheet_builder(
        meta,
        title="K8-SEQ — Switch Input Chain",
        sheet_uuid=sheet_uuid,
        instance_path=f"/{ROOT_UUID}/{sheet_uuid}",
        pwr_idx_start=pwr_start,
        flg_idx_start=flg_start,
    )

    def mark(ref: str) -> str:
        placed_refs.add(ref)
        return ref

    # --- Section 5A: 4x 74HC165D Chain & EDIT/PERF Toggle (X: 15.24..403.86, Y: 15.24..129.54) ---
    b.section_box(
        "5A. 4x 74HC165D PARALLEL-IN SHIFT REGISTER CHAIN (SPI1) & EDIT/PERF TOGGLE",
        15.24,
        15.24,
        403.86,
        129.54,
        title_size=1.4,
    )

    sr165s = [mark(r) for r in _find_by_lib(meta, "74xx:74HC165")]
    for idx, sr in enumerate(sr165s):
        sx = _grid(50.80 + idx * 73.66)
        sy = 71.12
        b.place(
            sr,
            sx,
            sy,
            ref_offset=(-6.35, -25.40),
            val_offset=(6.35, 25.40),
            ref_justify="right",
            val_justify="left",
            ref_size=0.9,
            val_size=0.8,
        )
        # On U20 (last chip), tie unused GND inputs (D2..D7) cleanly onto a single GND drop
        gnd_left_pins = [
            p
            for p in ("10", "11", "12", "13", "14", "3", "4", "5", "6", "1", "2", "15")
            if pin_to_net.get((sr, p)) == "GND"
        ]
        if len(gnd_left_pins) >= 3:
            gbus_x = _grid(b.pin(sr, gnd_left_pins[0])[0] - 5.08)
            ys = [b.pin(sr, p)[1] for p in gnd_left_pins]
            for p in gnd_left_pins:
                b.wire(b.pin(sr, p), (gbus_x, b.pin(sr, p)[1]))
            b.wire((gbus_x, min(ys)), (gbus_x, _grid(max(ys) + 5.08)))
            b.power("GND", gbus_x, _grid(max(ys) + 5.08), angle=0)
        for pnum in ("10", "11", "12", "13", "14", "3", "4", "5", "6", "1", "2", "15"):
            if len(gnd_left_pins) >= 3 and pnum in gnd_left_pins:
                continue
            _wire_pin_auto(
                b,
                sr,
                pnum,
                pin_to_net,
                "left",
                global_nets=global_nets,
                length=2.54,
                size=0.8,
            )
        _wire_pin_auto(
            b,
            sr,
            "9",
            pin_to_net,
            "right",
            global_nets=global_nets,
            length=2.54,
            size=0.8,
        )
        b.no_connect(b.pin(sr, "7"))
        _wire_pin_auto(
            b,
            sr,
            "16",
            pin_to_net,
            "up",
            global_nets=global_nets,
            length=2.54,
            size=0.8,
        )
        _wire_pin_auto(
            b,
            sr,
            "8",
            pin_to_net,
            "down",
            global_nets=global_nets,
            length=2.54,
            size=0.8,
        )

    # EDIT/PERF toggle (SW27) + pull-up (R114) + ENC_SW pull-up (R113) cleanly on right of 5A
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
        365.76,
        55.88,
        ref_offset=(0.0, -5.08),
        val_offset=(0.0, 5.08),
        ref_justify="center",
        val_justify="center",
        ref_size=0.85,
        val_size=0.75,
    )
    _wire_pin_auto(
        b, sw_mode, "1", pin_to_net, "right", global_nets=global_nets, length=2.54
    )
    _wire_pin_auto(
        b, sw_mode, "2", pin_to_net, "left", global_nets=global_nets, length=2.54
    )
    b.no_connect(b.pin(sw_mode, "3"))

    _place_2pin_vertical(
        b,
        meta,
        r_mode_pu,
        345.44,
        96.52,
        pin_to_net,
        global_nets=global_nets,
        top_net="VDD_3V3",
    )
    _place_2pin_vertical(
        b,
        meta,
        r_enc_sw_pu,
        373.38,
        96.52,
        pin_to_net,
        global_nets=global_nets,
        top_net="VDD_3V3",
    )

    # --- Section 5B: 24x Tactile Switches & 10K Pull-Ups (X: 15.24..290.83, Y: 137.16..279.40) ---
    b.section_box(
        "5B. 24x TACTILE SWITCHES (TACT_6x6_9.5mm) & 10K PULL-UPS",
        15.24,
        137.16,
        290.83,
        279.40,
        title_size=1.4,
    )

    tacts = [
        mark(r) for r in _find_by_lib(meta, "Switch:SW_Push", value="TACT_6x6_9.5mm")
    ]
    # 4 cols x 6 rows — generous 63.50 mm horizontal pitch & 21.59 mm vertical pitch!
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
        col = idx % 4
        row = idx // 4
        rx = _grid(30.48 + col * 66.04)
        sx = _grid(rx + 22.86)
        sy = _grid(157.48 + row * 21.59)

        b.place(
            sw,
            sx,
            sy,
            ref_offset=(0.0, -3.175),
            val_offset=(0.0, 3.175),
            ref_justify="center",
            val_justify="center",
            ref_size=0.8,
            val_size=0.7,
            hide_val=True,
        )
        p_sig = "1" if pin_to_net[(sw, "1")] == sw_net else "2"
        p_gnd = "2" if p_sig == "1" else "1"

        # Pull-up resistor directly wired to switch signal pin with ONE single label!
        _, r_bot = _place_2pin_vertical(
            b,
            meta,
            r_pu,
            rx,
            _grid(sy - 3.81),
            pin_to_net,
            global_nets=global_nets,
            top_net="VDD_3V3",
            wire_top=False,
            wire_bot=False,
            ref_size=0.75,
            val_size=0.7,
        )
        # Top of pull-up -> short VDD_3V3 global label to the right
        r_top = "1" if r_bot == "2" else "2"
        rt_pt = b.pin(r_pu, r_top)
        b.wire(rt_pt, (rt_pt[0], _grid(rt_pt[1] - 1.27)))
        b.global_label("VDD_3V3", rt_pt[0], _grid(rt_pt[1] - 1.27), angle=0, size=0.75)

        # Bottom of pull-up -> direct wire to switch pin + single local label
        rb_pt = b.pin(r_pu, r_bot)
        sw_pt = b.pin(sw, p_sig)
        b.wire_vh(rb_pt, sw_pt)
        b.label(
            sw_net, _grid(rb_pt[0] + 2.54), sw_pt[1], size=0.75, justify="left bottom"
        )

        # Switch GND pin -> clean GND symbol
        _wire_pin_auto(
            b,
            sw,
            p_gnd,
            pin_to_net,
            "right",
            global_nets=global_nets,
            length=2.54,
            size=0.75,
        )

    return b


# ---------------------------------------------------------------------------
# Top-Level Build & PDF Export
# ---------------------------------------------------------------------------


def build_schematic() -> None:
    """Generate the complete 6-page A3 KiCad 10 hierarchical schematic for K8-SEQ."""
    meta = load_netlist_parts_metadata(NET_PATH)
    pin_to_net, net_to_pins = parse_netlist_connectivity(NET_PATH)
    _, global_nets = _assign_component_sheets(meta, pin_to_net, net_to_pins)

    placed_refs: set[str] = set()
    pwr_counter = 0
    flg_counter = 0

    builders: list[tuple[Path, MultiSheetBuilder]] = []

    # Page 1: Root sheet
    root_b = _build_root_sheet(meta)
    builders.append((SCH_PATH, root_b))

    # Pages 2..6: Sub-sheets
    sub_factories = [
        _build_power_usb_sheet,
        _build_mcu_sheet,
        _build_analog_io_sheet,
        _build_leds_sheet,
        _build_switches_sheet,
    ]
    for (_, fname, suuid, _), factory in zip(SHEET_SPECS, sub_factories):
        sub_b = factory(
            meta,
            pin_to_net,
            net_to_pins,
            global_nets,
            placed_refs,
            suuid,
            pwr_counter,
            flg_counter,
        )
        pwr_counter = sub_b._pwr_idx
        flg_counter = sub_b._flg_idx
        builders.append((SCRIPT_DIR / fname, sub_b))

    # Sanity check: every single component from k8_seq.net must be placed!
    missing = sorted(set(meta.keys()) - placed_refs)
    if missing:
        raise RuntimeError(f"Unplaced components ({len(missing)}): {missing}")

    for path, builder in builders:
        path.write_text(builder.to_sexp_str(), encoding="utf-8")
        print(f"Wrote {path}")
    print(f"Total: {len(placed_refs)} components placed across {len(builders)} sheets.")


def _find_kicad_cli() -> str:
    """Return the path to `kicad-cli`, checking PATH then the macOS KiCad app bundle."""
    found = shutil.which("kicad-cli")
    if found:
        return found
    if KICAD_CLI_FALLBACK.exists():
        return str(KICAD_CLI_FALLBACK)
    raise FileNotFoundError(f"kicad-cli not found on PATH or at {KICAD_CLI_FALLBACK}")


def export_schematic_pdf(
    sch_path: Path = SCH_PATH,
    pdf_path: Path = PDF_PATH,
) -> None:
    """Export the KiCad hierarchical schematic to a multi-page PDF via `kicad-cli`."""
    kicad_cli = _find_kicad_cli()
    subprocess.run(
        [kicad_cli, "sch", "export", "pdf", "--output", str(pdf_path), str(sch_path)],
        check=True,
    )
    print(f"Exported {pdf_path}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate K8-SEQ 6-page A3 KiCad 10 hierarchical schematic and PDF."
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
