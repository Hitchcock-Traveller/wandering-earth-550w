from __future__ import annotations

import math

import cadgen
from cadgen import build123d as bd
from cadgen import step

from lib import hardware as hw
from lib import pro_spec as spec


def _group(label: str, color: str, parts: list[bd.Shape]) -> bd.Compound:
    for index, part in enumerate(parts, 1):
        hw.tag(part, f"{label}_{index}", color)
    return hw.tag(bd.Compound(children=parts), label, color)


def _radial(cx: float, cz: float, y: float, radius: float, length: float,
            width: float, thickness: float, angle: float, pitch: float = 0) -> bd.Solid:
    local = bd.Box(length, thickness, width, align=(bd.Align.CENTER,) * 3)
    local = bd.Rot(pitch, 0, 0) * local
    a = math.radians(angle)
    return (
        bd.Location((cx + radius * math.cos(a), y, cz + radius * math.sin(a)))
        * bd.Rot(0, -angle, 0) * local
    ).solids()[0]


def _ring(r0: float, r1: float, y0: float, y1: float) -> bd.Solid:
    return hw.hollow_cyl_axis_y(spec.FAN_CX, spec.FAN_CZ, r1, r0, y0, y1)


def _stator() -> bd.Solid:
    outer = _ring(24, 26.8, 16.2, 25.5)
    motor = hw.cyl_axis_y(spec.FAN_CX, spec.FAN_CZ, 7.4, 16, 19)
    struts = [
        _radial(spec.FAN_CX, spec.FAN_CZ, 17.2, 16, 19, 2, 2, angle)
        for angle in (0, 90, 180, 270)
    ]
    return hw.single_solid(outer.fuse(motor, *struts))


def _rotor() -> bd.Solid:
    hub = hw.cyl_axis_y(spec.FAN_CX, spec.FAN_CZ, 8.4, 19.2, 24.8)
    rear = hub.edges().filter_by(lambda edge: edge.center().Y > 24.79)
    hub = hw.single_solid(bd.chamfer(rear, 0.55))
    blades = [
        _radial(spec.FAN_CX, spec.FAN_CZ, 22, 15.8, 15.2, 5.5, 1.1,
                angle=index * 40, pitch=32)
        for index in range(9)
    ]
    return hw.single_solid(hub.fuse(*blades))


def _grille() -> bd.Solid:
    # Inner spider rings sit cleanly inside the R=27.0 fan cavity (Y[26.0, 28.0]);
    # outer mounting bezel flange seats flush on the rear wall at Y[28.0, 28.8].
    inner_rings = [_ring(*radii, 26.0, 28.0) for radii in ((10.5, 12.0), (17.0, 18.5), (24.8, 26.9))]
    flange = _ring(24.8, 28.4, 28.0, 28.8)
    struts = [
        _radial(spec.FAN_CX, spec.FAN_CZ, 27.0, 17.7, 17.8, 2.0, 2.0, angle)
        for angle in (45, 135, 225, 315)
    ]
    return hw.single_solid(inner_rings[0].fuse(*inner_rings[1:], flange, *struts))


def _capsule(cx: float, cz: float, length: float, height: float,
             y0: float, y1: float) -> bd.Solid:
    radius = height / 2
    offset = (length - height) / 2
    middle = hw.box_extents(cx - offset, cx + offset, y0, y1, cz - radius, cz + radius)
    ends = [hw.cyl_axis_y(cx + dx, cz, radius, y0, y1) for dx in (-offset, offset)]
    return hw.single_solid(middle.fuse(*ends))


def _cartridge_body() -> bd.Solid:
    body = hw.box_extents(9.4, 64.6, 14.2, 28.4, 48.6, 95.4)
    body = hw.single_solid(bd.chamfer(body.edges(), 0.7))
    grooves = [
        hw.box_extents(12, 62, 26.5, 28.7, z, z + 0.7)
        for z in (50.0, 52.0, 92.0, 94.0)
    ]
    notch = hw.box_extents(14, 58, 13.5, 22.3, 86.5, 96)
    return hw.single_solid(body - bd.Compound([*grooves, notch]))


def _pull_handle() -> bd.Solid:
    left = hw.box_extents(24, 27, 28.4, 31.4, 66, 74)
    right = hw.box_extents(47, 50, 28.4, 31.4, 66, 74)
    bridge = hw.box_extents(24, 50, 29.5, 31.4, 71, 74)
    return hw.single_solid(left.fuse(right, bridge))


def _core_text() -> bd.Shape:
    letters = bd.extrude(bd.Text("CORE", font_size=7.0), amount=0.8)
    # Rear camera (+Y) has screen-right=-X and up=+Z; this frame reads CORE normally.
    placed = bd.Location((37, 28.4, 79.5)) * bd.Rot(0, 180, 0) * bd.Rot(-90, 0, 0) * letters
    bounds = placed.bounding_box()
    dx = 37 - (bounds.min.X + bounds.max.X) / 2
    dz = 79.5 - (bounds.min.Z + bounds.max.Z) / 2
    return bd.Location((dx, 0, dz)) * placed


def _ground_post() -> bd.Solid:
    base = bd.extrude(bd.RegularPolygon(radius=4.2, side_count=6), amount=1.4)
    barrel = bd.Pos(0, 0, 1.2) * bd.Cylinder(
        2.6, 3.8, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
    )
    flutes = []
    for index in range(16):
        angle = 2 * math.pi * index / 16
        flutes.append(bd.Pos(2.65 * math.cos(angle), 2.65 * math.sin(angle), 1.7)
                      * bd.Cylinder(0.24, 3.1,
                                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)))
    local = hw.single_solid(base.fuse(barrel) - bd.Compound(flutes))
    return hw.single_solid(bd.Location((spec.GND_X, 24.6, 27)) * bd.Rot(-90, 0, 0) * local)


MATERIAL_GROUPS: dict[str, list[str]] = {
    "armor_black": ["#fan_stator", "#cart_rails", "#cart_pull_handle", "#gx16_insulators", "#usbc_tongues"],
    "titanium": ["#cooling_fan_rotor", "#fan_grille", "#cart_body", "#io_faceplate"],
    "gunmetal": ["#cart_backplane"],
    "steel": ["#fan_bolts", "#cart_text_core", "#io_bolts", "#gx16_shells", "#usbc_bezels"],
    "crimson": ["#cart_charge_bar"],
    "gold": ["#cart_gold_pins", "#gx16_pins"],
    "copper": ["#gnd_post"],
}
MATERIALS = spec.build_materials(MATERIAL_GROUPS)
KINEMATICS = {
    "mates": [
        cadgen.revolute("cooling_fan_spin", parent="#fan_stator", child="#cooling_fan_rotor",
                        origin=(-32, 22, 72), direction=(0, 1, 0), limits=(-180, 180)),
        cadgen.slider("quantum_cartridge_slide", parent="#cart_rails", child="#quantum_cartridge",
                      origin=(37, 14.2, 72), direction=(0, 1, 0), limits=(0, 24)),
    ],
    "poses": {"service_open": {"quantum_cartridge_slide": 22}},
}


@step(out="../../STEP/pro/rear_cooling_io.step", materials=MATERIALS, kinematics=KINEMATICS)
def rear_cooling_io():
    fan = [
        hw.tag(_stator(), "fan_stator", spec.PALETTE["armor_black"]),
        hw.tag(_rotor(), "cooling_fan_rotor", spec.PALETTE["titanium"]),
        hw.tag(_grille(), "fan_grille", spec.PALETTE["titanium"]),
        _group("fan_bolts", spec.PALETTE["steel"], [
            hw.place_bolt_on_y_face(spec.FAN_CX + 26.6 * math.cos(math.radians(a)), 28.8,
                                    spec.FAN_CZ + 26.6 * math.sin(math.radians(a)), 1,
                                    head_d=3.6, head_h=1.4, hex_af=1.8)
            for a in (45, 135, 225, 315)
        ]),
    ]
    rails = _group("cart_rails", spec.PALETTE["armor_black"], [
        hw.box_extents(8.2, 65.8, 12.5, 27.6, z0, z1)
        for z0, z1 in ((46.1, 48), (96, 97.9))
    ])
    backplane = hw.tag(hw.box_extents(10, 64, 12, 13.4, 49, 95),
                       "cart_backplane", spec.PALETTE["gunmetal"])
    body = hw.tag(_cartridge_body(), "cart_body", spec.PALETTE["titanium"])
    pull = hw.tag(_pull_handle(), "cart_pull_handle", spec.PALETTE["armor_black"])
    charge = hw.tag(hw.box_extents(14, 60, 28.4, 29.3, 87.5, 90.5),
                    "cart_charge_bar", spec.PALETTE["crimson"])
    text = hw.tag(_core_text(), "cart_text_core", spec.PALETTE["steel"])
    pins = _group("cart_gold_pins", spec.PALETTE["gold"], [
        hw.box_extents(x - 1.1, x + 1.1, 14.2, 22, 88.8, 94.4)
        for x in (16, 23, 30, 37, 44, 51)
    ])
    cartridge = bd.Compound(children=[body, pull, charge, text, pins], label="quantum_cartridge")
    plate = hw.single_solid(bd.chamfer(hw.box_extents(-61.5, 61.5, 23, 24.6, 16.5, 37.5).edges(), 0.5))
    io = [hw.tag(plate, "io_faceplate", spec.PALETTE["titanium"])]
    io.append(_group("io_bolts", spec.PALETTE["steel"], [
        hw.place_bolt_on_y_face(x, 24.6, z, 1, head_d=4, head_h=1.5, hex_af=2)
        for x in (-57.5, 57.5) for z in (19.5, 34.5)
    ]))
    connectors = [hw.gx16_connector_parts_y(x, 24.6, 27) for x in spec.GX16_XS]
    io.extend([
        _group("gx16_shells", spec.PALETTE["steel"], [item[0] for item in connectors]),
        _group("gx16_insulators", spec.PALETTE["armor_black"], [item[1] for item in connectors]),
        _group("gx16_pins", spec.PALETTE["gold"], [pin for item in connectors for pin in item[2]]),
    ])
    bezels, tongues = [], []
    for x in spec.USBC_XS:
        bezel = _capsule(x, 27, 12, 6, 24.6, 26) - _capsule(x, 27, 10, 3.8, 24.4, 26.2)
        bezels.append(hw.single_solid(bezel))
        tongues.append(_capsule(x, 27, 6.5, 1.2, 25, 27.2))
    io.extend([
        _group("usbc_bezels", spec.PALETTE["steel"], bezels),
        _group("usbc_tongues", spec.PALETTE["armor_black"], tongues),
        hw.tag(_ground_post(), "gnd_post", spec.PALETTE["copper"]),
    ])
    return bd.Compound(children=[*fan, rails, backplane, cartridge, *io], label="rear_cooling_io")


if __name__ == "__main__":
    rear_cooling_io()
