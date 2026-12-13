"""550W / MOSS Pro chassis, armor, thermal hardware and perimeter fasteners."""

from __future__ import annotations

import math

from cadgen import build123d as bd  # type: ignore[import-not-found]
from cadgen import step  # type: ignore[import-not-found]

import lib.hardware as hw  # type: ignore[import-not-found]
import lib.pro_spec as sp  # type: ignore[import-not-found]

MATERIAL_GROUPS: dict[str, list[str]] = {
    "gunmetal": ["#chassis_body"],
    "armor_black": ["#corner_guards"],
    "copper": ["#copper_heatsink"],
    "titanium": ["#front_intake_grille", "#foot_collars"],
    "rubber": ["#foot_pads"],
    "steel": ["#bolt_front", "#bolt_rear"],
}


def box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> bd.Solid:
    return hw.box_extents(x0, x1, y0, y1, z0, z1)


def make_chassis() -> bd.Solid:
    body = box(*sp.CHASSIS_X, *sp.CHASSIS_Y, *sp.CHASSIS_Z)
    body = bd.chamfer(body.edges().filter_by(bd.Axis.Z), sp.CHASSIS_VERT_CHAMFER)
    horizontal = body.edges().filter_by(
        lambda e: min(abs(e.center().Z - z) for z in sp.CHASSIS_Z) < 1e-6
    )
    body = bd.chamfer(horizontal, sp.CHASSIS_HORIZ_CHAMFER)

    # A one-millimetre inset XZ ring makes a uniform clamshell groove at Y=-12.
    y0, y1 = sp.PARTING_SEAM_Y
    slab = box(-83, 83, y0, y1, 7, 117)
    d = sp.PARTING_SEAM_DEPTH
    inset = box(-82 + d, 82 - d, y0 - 0.1, y1 + 0.1, 8 + d, 116 - d)
    inner_chamfer = sp.CHASSIS_HORIZ_CHAMFER - 2 * d + math.sqrt(2) * d
    inset = bd.chamfer(inset.edges().filter_by(bd.Axis.Y), inner_chamfer)
    body = hw.single_solid(body - ((body & slab) - inset))

    cuts: list[bd.Shape] = [
        box(-68, 68, -28.5, sp.FRONT_UPPER_FLOOR_Y, 48, 104),
        box(-64, 64, -28.5, sp.FRONT_LOWER_FLOOR_Y, 15, 41),
        hw.cyl_axis_y(sp.FAN_CX, sp.FAN_CZ, sp.FAN_CAVITY_R, 16, 29),
        box(*sp.CART_X, sp.CART_FLOOR_Y, 29, *sp.CART_Z),
        box(*sp.REAR_IO_X, sp.REAR_IO_FLOOR_Y, 29, *sp.REAR_IO_Z),
    ]
    # Recessed cheek pinstripes and a short top panel line avoid all mating datums.
    for sign in (-1, 1):
        xc = sign * 70.25
        cuts.append(box(xc - 0.275, xc + 0.275, -28.2, -27.55, 24, 100))
    cuts.append(box(-34, 34, 15.7, 16.3, 115.55, 116.2))
    return hw.single_solid(body - bd.Compound(cuts))


def make_corner_guards(chassis: bd.Solid) -> bd.Compound:
    guards: list[bd.Shape] = []
    for level, (z0, z1) in (("t", sp.CORNER_TOP_Z), ("b", sp.CORNER_BOT_Z)):
        for side, sign in (("l", -1), ("r", 1)):
            x0, x1 = sorted((sign * sp.CORNER_INNER_X, sign * sp.CORNER_OUTER_X))
            block = box(x0, x1, -sp.CORNER_OUTER_Y, sp.CORNER_OUTER_Y, z0, z1)
            block = bd.chamfer(block.edges().filter_by(bd.Axis.Z), 4.5)
            guard = hw.single_solid(block - chassis)
            guards.append(hw.tag(guard, f"corner_guard_{level}{side}", sp.PALETTE["armor_black"]))
    return hw.tag(bd.Compound(children=guards), "corner_guards", sp.PALETTE["armor_black"])


def make_heatsink() -> bd.Solid:
    base = box(-62, 62, -20.8, -20.0, 16, 40)
    fins = [
        box(x - 0.75, x + 0.75, -25.1, -20.8, 16.5, 39.5)
        for x in (-56 + 7 * i for i in range(17))
    ]
    return hw.tag(hw.single_solid(base.fuse(*fins)), "copper_heatsink", sp.PALETTE["copper"])


def make_grille() -> bd.Solid:
    parts: list[bd.Shape] = [
        box(-63.8, 63.8, -27.8, -25.6, 15.2, 16.4),
        box(-63.8, 63.8, -27.8, -25.6, 39.6, 40.8),
        box(-63.8, -62.6, -27.8, -25.6, 15.2, 40.8),
        box(62.6, 63.8, -27.8, -25.6, 15.2, 40.8),
    ]
    parts += [box(x - 1.2, x + 1.2, -27.8, -25.6, 15.2, 40.8) for x in (-22, 22)]
    for z in (18.55, 23.30, 28.05, 32.80, 37.55):
        slat = bd.Box(127.6, 2.0, 0.75)
        parts.append(bd.Location((0, -26.7, z)) * bd.Rot(18, 0, 0) * slat)
    grille = hw.single_solid(parts[0].fuse(*parts[1:]))
    return hw.tag(grille, "front_intake_grille", sp.PALETTE["titanium"])


def make_feet() -> tuple[bd.Compound, bd.Compound]:
    collars: list[bd.Shape] = []
    pads: list[bd.Shape] = []
    for x in sp.FOOT_CENTERS_X:
        for y in sp.FOOT_CENTERS_Y:
            suffix = ("l" if x < 0 else "r") + ("f" if y < 0 else "r")
            collar = box(x - 10, x + 10, y - 7, y + 7, 4.5, 8)
            collar = bd.chamfer(collar.edges().filter_by(bd.Axis.Z), 0.9)
            top = collar.edges().filter_by(lambda e: abs(e.center().Z - 8) < 1e-6)
            collar = bd.chamfer(top, 0.55)
            collars.append(hw.tag(collar, f"foot_collar_{suffix}", sp.PALETTE["titanium"]))
            pad = box(x - 9.3, x + 9.3, y - 6.3, y + 6.3, 0, 4.5)
            bottom = pad.edges().filter_by(lambda e: abs(e.center().Z) < 1e-6)
            pad = bd.chamfer(bottom, 0.6)
            pads.append(hw.tag(pad, f"foot_pad_{suffix}", sp.PALETTE["rubber"]))
    return (
        hw.tag(bd.Compound(children=collars), "foot_collars", sp.PALETTE["titanium"]),
        hw.tag(bd.Compound(children=pads), "foot_pads", sp.PALETTE["rubber"]),
    )


def make_bolts(face: str) -> bd.Compound:
    front = face == "front"
    bolts = [
        hw.place_bolt_on_y_face(x, -28 if front else 28, z, -1 if front else 1)
        for x in (-73.5, 73.5)
        for z in (26.0, 46.0, 96.0)
    ]
    tagged = [hw.tag(b, f"bolt_{face}_{i}", sp.PALETTE["steel"]) for i, b in enumerate(bolts, 1)]
    return hw.tag(bd.Compound(children=tagged), f"bolt_{face}", sp.PALETTE["steel"])


@step(out="../../STEP/pro/chassis_armor.step", materials=sp.build_materials(MATERIAL_GROUPS))
def chassis_armor():
    chassis = hw.tag(make_chassis(), "chassis_body", sp.PALETTE["gunmetal"])
    collars, pads = make_feet()
    parts = [
        chassis,
        make_corner_guards(chassis),
        make_heatsink(),
        make_grille(),
        collars,
        pads,
        make_bolts("front"),
        make_bolts("rear"),
    ]
    return bd.Compound(children=parts, label="chassis_armor")


if __name__ == "__main__":
    chassis_armor()
