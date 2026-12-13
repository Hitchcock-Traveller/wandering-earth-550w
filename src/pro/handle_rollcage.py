from __future__ import annotations

import cadgen
from cadgen import build123d as bd
from cadgen import step

from lib import hardware as hw
from lib import pro_spec as spec


def _cyl_x(x0: float, x1: float, y: float, z: float, radius: float) -> bd.Solid:
    return (
        bd.Location(((x0 + x1) / 2, y, z))
        * bd.Rot(0, 90, 0)
        * bd.Cylinder(radius, x1 - x0, align=(bd.Align.CENTER,) * 3)
    ).solids()[0]


def _cyl_z(x: float, y: float, z0: float, z1: float, radius: float) -> bd.Solid:
    return (
        bd.Location((x, y, (z0 + z1) / 2))
        * bd.Cylinder(radius, z1 - z0, align=(bd.Align.CENTER,) * 3)
    ).solids()[0]


def _tube_x(x0: float, x1: float, ro: float, ri: float) -> bd.Solid:
    return hw.single_solid(
        _cyl_x(x0, x1, 0, spec.HANDLE_GRIP_Z, ro)
        - _cyl_x(x0 - 1, x1 + 1, 0, spec.HANDLE_GRIP_Z, ri)
    )


def _group(label: str, color: str, parts: list[bd.Shape]) -> bd.Compound:
    for index, part in enumerate(parts, 1):
        hw.tag(part, f"{label}_{index}", color)
    return hw.tag(bd.Compound(children=parts), label, color)


def _bracket(x0: float, x1: float) -> bd.Solid:
    body = hw.box_extents(x0, x1, *spec.TRUNNION_Y, 116.0, 130.0)
    top = body.edges().filter_by(lambda edge: edge.center().Z > 129.99)
    body = hw.single_solid(bd.chamfer(top, 1.2))
    bore = _cyl_x(x0 - 1, x1 + 1, 0, spec.HANDLE_PIVOT_Z, 2.15)
    return hw.single_solid(body - bore)


def _arm(x0: float, x1: float) -> bd.Solid:
    body = hw.box_extents(x0, x1, -5.5, 5.5, 120.5, 143.5)
    return hw.single_solid(bd.chamfer(body.edges(), 0.9))


def _collar(x0: float, x1: float) -> bd.Solid:
    outer = _cyl_x(x0, x1, 0, spec.HANDLE_GRIP_Z, 7.2)
    outer = hw.single_solid(bd.chamfer(outer.edges(), 0.22))
    bore = _cyl_x(x0 - 1, x1 + 1, 0, spec.HANDLE_GRIP_Z, 4.25)
    return hw.single_solid(outer - bore)


def _rollbar(x0: float, x1: float) -> bd.Solid:
    rail = hw.box_extents(x0, x1, -16, 16, 124.5, 129.0)
    rail = hw.single_solid(bd.chamfer(rail.edges(), 0.8))
    pieces = [rail]
    for y0, y1 in ((-16, -11), (11, 16)):
        pieces.append(hw.box_extents(x0, x1, y0, y1, 116.0, 120.0))
        pieces.append(hw.box_extents(x0, x1, y0, y1, 119.0, 125.5))
    return hw.single_solid(rail.fuse(*pieces[1:]))


MATERIAL_GROUPS: dict[str, list[str]] = {
    "armor_black": ["#trunnion_brackets", "#top_antenna_radome", "#top_beacon_frame"],
    "steel": ["#trunnion_bolts", "#handle_pivot_pins"],
    "titanium": [
        "#handle_arm_left", "#handle_arm_right", "#handle_core_bar",
        "#handle_collars", "#rollbar_left", "#rollbar_right", "#top_antenna_base",
    ],
    "rubber": ["#handle_rubber_grip"],
    "crimson": ["#top_beacon_lens"],
}
MATERIALS = spec.build_materials(MATERIAL_GROUPS)
KINEMATICS = {
    "mates": [
        cadgen.revolute(
            "carry_handle_fold", parent="#trunnion_brackets", child="#carry_handle",
            origin=(0, 0, spec.HANDLE_PIVOT_Z), direction=(1, 0, 0), limits=(-85, 0),
        )
    ],
    "poses": {"folded": {"carry_handle_fold": -85}},
}


@step(out="../../STEP/pro/handle_rollcage.step", materials=MATERIALS, kinematics=KINEMATICS)
def handle_rollcage():
    brackets = _group(
        "trunnion_brackets", spec.PALETTE["armor_black"],
        [_bracket(*bounds) for bounds in spec.TRUNNION_X],
    )
    bolts = _group(
        "trunnion_bolts", spec.PALETTE["steel"],
        [
            hw.place_bolt_on_z_face(x, y, 130.0, head_d=5.5, head_h=2.0)
            for x in (-49.0, 49.0) for y in (-7.5, 7.5)
        ],
    )
    pins = _group(
        "handle_pivot_pins", spec.PALETTE["steel"],
        [_cyl_x(-56, -42.6, 0, 124, 2.0), _cyl_x(42.6, 56, 0, 124, 2.0)],
    )
    arms = [
        hw.tag(_arm(-42.2, -36.5), "handle_arm_left", spec.PALETTE["titanium"]),
        hw.tag(_arm(36.5, 42.2), "handle_arm_right", spec.PALETTE["titanium"]),
    ]
    bar = hw.tag(
        _cyl_x(-36.5, 36.5, 0, spec.HANDLE_GRIP_Z, 4.2),
        "handle_core_bar", spec.PALETTE["titanium"],
    )
    grip = _tube_x(-28, 28, 6.8, 4.25)
    grooves = [
        bd.Pos(x, 0, spec.HANDLE_GRIP_Z) * bd.Rot(0, 90, 0) * bd.Torus(6.55, 0.55)
        for x in (-20, -12, -4, 4, 12, 20)
    ]
    grip = hw.single_solid(grip - bd.Compound(grooves))
    hw.tag(grip, "handle_rubber_grip", spec.PALETTE["rubber"])
    collars = _group(
        "handle_collars", spec.PALETTE["titanium"],
        [_collar(-30.5, -28.05), _collar(28.05, 30.5)],
    )
    handle = bd.Compound(children=[*arms, bar, grip, collars], label="carry_handle")
    rollbars = [
        hw.tag(_rollbar(-69, -60), "rollbar_left", spec.PALETTE["titanium"]),
        hw.tag(_rollbar(60, 69), "rollbar_right", spec.PALETTE["titanium"]),
    ]
    # Rear-left pad: Y=18.5 with R<=2 clears both Y<=16 rollbars and the handle sweep.
    antenna_base = hw.tag(
        _cyl_z(-65, 18.5, 116, 120.5, 2.0), "top_antenna_base", spec.PALETTE["titanium"]
    )
    radome = bd.Pos(-65, 18.5, 120.5) * bd.Cone(
        bottom_radius=1.7, top_radius=0.9, height=12.5,
        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
    )
    hw.tag(radome, "top_antenna_radome", spec.PALETTE["armor_black"])
    frame = hw.box_extents(-18, 18, -18, -12, 116, 118.6)
    frame = hw.single_solid(frame - hw.box_extents(-16, 16, -17.4, -12.6, 117, 119))
    hw.tag(frame, "top_beacon_frame", spec.PALETTE["armor_black"])
    lens = hw.tag(
        hw.box_extents(-16, 16, -17.4, -12.6, 117, 118.2),
        "top_beacon_lens", spec.PALETTE["crimson"],
    )
    return bd.Compound(
        children=[brackets, bolts, pins, handle, *rollbars, antenna_base, radome, frame, lens],
        label="handle_rollcage",
    )


if __name__ == "__main__":
    handle_rollcage()
