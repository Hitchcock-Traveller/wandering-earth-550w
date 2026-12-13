"""Reusable precision industrial mechanical hardware primitives for 550W / MOSS Pro.

All primitives are built in local coordinates with exact, valid, clean B-rep solids
using `from cadgen import build123d as bd` (lazy kernel import).
"""

from __future__ import annotations

import math

from cadgen import build123d as bd  # type: ignore[import-not-found]
from cadgen import srgb  # type: ignore[import-not-found]


def single_solid(shape: bd.Shape) -> bd.Solid:
    cleaned = shape.clean()
    solids = cleaned.solids()
    if len(solids) != 1:
        raise ValueError(f"Expected 1 solid, got {len(solids)}")
    return solids[0]


def tag(shape: bd.Shape, label: str, hex_color: str, alpha: float = 1.0) -> bd.Shape:
    shape.label = label
    shape.color = srgb(hex_color) if alpha >= 0.999 else srgb(hex_color, alpha)
    return shape


def box_extents(
    x0: float, x1: float, y0: float, y1: float, z0: float, z1: float
) -> bd.Solid:
    """Axis-aligned solid box spanning exact global coordinates."""
    b = bd.Box(
        x1 - x0,
        y1 - y0,
        z1 - z0,
        align=(bd.Align.MIN, bd.Align.MIN, bd.Align.MIN),
    )
    return (bd.Pos(x0, y0, z0) * b).solids()[0]


def cyl_axis_y(
    cx: float, cz: float, radius: float, y0: float, y1: float
) -> bd.Solid:
    """Solid cylinder with axis parallel to Y spanning [y0, y1]."""
    return (
        bd.Location((cx, (y0 + y1) / 2.0, cz))
        * bd.Rot(90.0, 0.0, 0.0)
        * bd.Cylinder(
            radius,
            y1 - y0,
            align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.CENTER),
        )
    ).solids()[0]


def hollow_cyl_axis_y(
    cx: float, cz: float, r_out: float, r_in: float, y0: float, y1: float
) -> bd.Solid:
    outer = cyl_axis_y(cx, cz, r_out, y0, y1)
    inner = cyl_axis_y(cx, cz, r_in, y0 - 1.0, y1 + 1.0)
    return single_solid(outer - inner)


def hex_socket_bolt(
    head_d: float = 5.5,
    head_h: float = 2.2,
    hex_af: float = 2.5,
    socket_depth: float = 1.2,
    chamfer: float = 0.35,
) -> bd.Solid:
    """ISO-style socket head cap screw (base on Z=0, head extends to +Z)."""
    r = head_d / 2.0
    head = bd.Cylinder(
        r, head_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
    )
    top_edges = head.edges().filter_by(lambda e: e.center().Z > head_h - 1e-3)
    if chamfer > 0.0 and len(top_edges) > 0:
        head = bd.chamfer(top_edges, chamfer)
    # Regular hexagonal Allen socket cut from top face
    hex_r = hex_af / math.sqrt(3.0)
    hex_poly = bd.RegularPolygon(radius=hex_r, side_count=6)
    socket = bd.Pos(0.0, 0.0, head_h - socket_depth) * bd.extrude(
        hex_poly, amount=socket_depth + 0.5
    )
    return single_solid(head - socket)


def place_bolt_on_y_face(
    cx: float,
    face_y: float,
    cz: float,
    outward_sign: float,
    head_d: float = 5.0,
    head_h: float = 1.8,
    hex_af: float = 2.4,
) -> bd.Solid:
    """Place a hex socket bolt seated flush on a Y=face_y plane pointing along +/-Y."""
    bolt = hex_socket_bolt(
        head_d=head_d, head_h=head_h, hex_af=hex_af, socket_depth=head_h * 0.55
    )
    rot_x = 90.0 if outward_sign < 0 else -90.0
    return single_solid(bd.Location((cx, face_y, cz)) * bd.Rot(rot_x, 0.0, 0.0) * bolt)


def place_bolt_on_z_face(
    cx: float,
    cy: float,
    face_z: float,
    outward_sign: float = 1.0,
    head_d: float = 5.5,
    head_h: float = 2.0,
    hex_af: float = 2.5,
) -> bd.Solid:
    """Place a hex socket bolt seated flush on a Z=face_z plane pointing along +/-Z."""
    bolt = hex_socket_bolt(
        head_d=head_d, head_h=head_h, hex_af=hex_af, socket_depth=head_h * 0.55
    )
    if outward_sign < 0:
        bolt = bd.Rot(180.0, 0.0, 0.0) * bolt
    return single_solid(bd.Location((cx, cy, face_z)) * bolt)


def knurled_dial_y(
    cx: float,
    base_y: float,
    cz: float,
    radius: float = 5.0,
    length: float = 5.2,
    flute_count: int = 18,
    flute_r: float = 0.45,
) -> bd.Solid:
    """Machined rotary encoder knob protruding along -Y from base_y with radial grip flutes."""
    # Build in local Z=[0, length], then rotate to -Y
    body = bd.Cylinder(
        radius, length, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
    )
    top_edges = body.edges().filter_by(lambda e: e.center().Z > length - 1e-3)
    body = bd.chamfer(top_edges, 0.55)
    # Cut radial flutes around barrel (stop 0.8 mm short of chamfered top)
    flute_len = length - 1.1
    flutes: list[bd.Shape] = []
    for i in range(flute_count):
        ang = 2.0 * math.pi * i / flute_count
        fx = (radius + flute_r * 0.35) * math.cos(ang)
        fy = (radius + flute_r * 0.35) * math.sin(ang)
        flutes.append(
            bd.Pos(fx, fy, 0.4)
            * bd.Cylinder(
                flute_r,
                flute_len,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        )
    knob = body - bd.Compound(flutes)
    # Indicator notch on top rim
    notch = bd.Pos(0.0, radius * 0.45, length - 0.55) * bd.Box(
        0.9, radius * 0.7, 0.8, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
    )
    knob = single_solid(knob - notch)
    return single_solid(
        bd.Location((cx, base_y, cz)) * bd.Rot(90.0, 0.0, 0.0) * knob
    )


def toggle_switch_parts_y(
    cx: float,
    base_y: float,
    cz: float,
    lever_tilt_deg: float = 16.0,
) -> tuple[bd.Solid, bd.Solid, bd.Solid]:
    """Return (hex_nut_base, angled_metal_lever, u_guard) protruding along -Y from base_y."""
    # 1. Hex mounting nut & threaded collar (Y from base_y to base_y - 2.4)
    hex_face = bd.RegularPolygon(radius=3.2, side_count=6)
    nut = bd.extrude(hex_face, amount=1.6)
    collar = bd.Pos(0.0, 0.0, 1.6) * bd.Cylinder(
        2.1, 1.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
    )
    nut_local = single_solid(nut.fuse(collar))
    nut_world = single_solid(
        bd.Location((cx, base_y, cz)) * bd.Rot(90.0, 0.0, 0.0) * nut_local
    )

    # 2. Tapered toggle bat lever tilted cleanly upward/downward, clear of nut collar at base_y - 2.6
    shaft = bd.Cone(
        bottom_radius=0.85,
        top_radius=1.35,
        height=5.2,
        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
    )
    tip = bd.Pos(0.0, 0.0, 5.2) * bd.Sphere(1.35)
    lever_local = single_solid(shaft.fuse(tip))
    lever_world = single_solid(
        bd.Location((cx, base_y - 2.95, cz))
        * bd.Rot(90.0 - lever_tilt_deg, 0.0, 0.0)
        * lever_local
    )

    # 3. Side protective U-guard brackets (left and right of nut, strictly outside R=3.2)
    left_ear = box_extents(cx - 4.0, cx - 3.3, base_y - 6.8, base_y, cz - 3.6, cz + 3.6)
    right_ear = box_extents(cx + 3.3, cx + 4.0, base_y - 6.8, base_y, cz - 3.6, cz + 3.6)
    top_bridge = box_extents(cx - 4.0, cx + 4.0, base_y - 6.8, base_y - 5.2, cz + 2.8, cz + 3.6)
    guard_world = single_solid(left_ear.fuse(right_ear, top_bridge))
    return nut_world, lever_world, guard_world


def gx16_connector_parts_y(
    cx: float,
    face_y: float,
    cz: float,
) -> tuple[bd.Solid, bd.Solid, list[bd.Solid]]:
    """GX16 aviation connector seated on rear face Y=face_y protruding along +Y.

    Returns (metal_shell, dark_insulator, 4_gold_pins) with zero overlap.
    """
    # Outer flanged threaded barrel (Y in [face_y, face_y + 5.2])
    flange = cyl_axis_y(cx, cz, 8.6, face_y, face_y + 1.4)
    barrel = cyl_axis_y(cx, cz, 7.2, face_y + 1.4, face_y + 5.2)
    outer = single_solid(flange.fuse(barrel))
    # Subtract inner cavity (R=5.4, Y in [face_y + 1.4, face_y + 6.0])
    cavity = cyl_axis_y(cx, cz, 5.4, face_y + 1.4, face_y + 6.0)
    # Knurling flutes around outer barrel
    flutes: list[bd.Shape] = []
    for i in range(16):
        ang = 2.0 * math.pi * i / 16
        fx = cx + 7.35 * math.cos(ang)
        fz = cz + 7.35 * math.sin(ang)
        flutes.append(cyl_axis_y(fx, fz, 0.42, face_y + 1.7, face_y + 4.8))
    shell = single_solid(outer - cavity - bd.Compound(flutes))

    # Recessed dark insulator puck (R=5.35, Y in [face_y + 1.45, face_y + 3.0])
    insulator = cyl_axis_y(cx, cz, 5.35, face_y + 1.45, face_y + 3.0)

    # 4 gold contact pins protruding from insulator (Y in [face_y + 3.05, face_y + 4.9])
    pins: list[bd.Solid] = []
    for dx, dz in ((-2.2, -2.2), (2.2, -2.2), (-2.2, 2.2), (2.2, 2.2)):
        pins.append(cyl_axis_y(cx + dx, cz + dz, 0.65, face_y + 3.05, face_y + 4.9))
    return shell, insulator, pins
