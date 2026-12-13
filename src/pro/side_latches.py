from __future__ import annotations

import cadgen
from cadgen import build123d as bd
from cadgen import step

from lib import hardware as hw
from lib import pro_spec as spec


def _box(side: int, inner: float, outer: float, y0: float, y1: float,
         z0: float, z1: float) -> bd.Solid:
    x0, x1 = sorted((side * inner, side * outer))
    return hw.box_extents(x0, x1, y0, y1, z0, z1)


def _pin(side: int, radius: float, z0: float, z1: float) -> bd.Solid:
    return (
        bd.Location((side * spec.LATCH_HINGE_X_OFFSET, spec.LATCH_HINGE_Y, (z0 + z1) / 2))
        * bd.Cylinder(radius, z1 - z0, align=(bd.Align.CENTER,) * 3)
    ).solids()[0]


def _group(label: str, color: str, parts: list[bd.Shape]) -> bd.Compound:
    for index, part in enumerate(parts, 1):
        hw.tag(part, f"{label}_{index}", color)
    return hw.tag(bd.Compound(children=parts), label, color)


def _paddle(side: int, name: str) -> bd.Compound:
    body = _box(side, 87, 90.5, -16.5, -5, 55.5, 72.5)
    for z in (59.0, 62.5, 66.0, 69.5):
        body -= _box(side, 89.95, 90.8, -16.0, -5.5, z, z + 0.55)
    body = hw.single_solid(body)
    hw.tag(body, f"{name}_paddle", spec.PALETTE["titanium"])
    tip = hw.tag(
        _box(side, 87, 90.5, -19.5, -16.5, 55.5, 72.5),
        f"{name}_tip", spec.PALETTE["amber"],
    )
    return bd.Compound(children=[body, tip], label=name)


def _stripes(side: int, name: str) -> bd.Compound:
    bars = []
    for y in (-9.0, 0.0, 9.0):
        bar = (
            bd.Location((side * 82.6, y, 86.0))
            * bd.Rot(25, 0, 0)
            * bd.Box(1.2, 7.0, 2.0, align=(bd.Align.CENTER,) * 3)
        ).solids()[0]
        bars.append(bar)
    return _group(name, spec.PALETTE["amber"], bars)


def _strap_loop(side: int, name: str) -> bd.Compound:
    bracket = _box(side, 82, 84, -10, 10, 34, 38)
    loop = _box(side, 84, 86.5, -10, 10, 36, 44)
    loop = hw.single_solid(loop - _box(side, 83.9, 86.6, -6, 6, 38, 42))
    return _group(name, spec.PALETTE["titanium"], [bracket, loop])


MATERIAL_GROUPS: dict[str, list[str]] = {
    "armor_black": [
        "#latch_catch_left", "#latch_catch_right", "#latch_base_left", "#latch_base_right",
    ],
    "steel": ["#latch_pin_left", "#latch_pin_right"],
    "titanium": [
        "#latch_left_paddle", "#latch_right_paddle", "#strap_loop_left", "#strap_loop_right",
    ],
    "amber": [
        "#latch_left_tip", "#latch_right_tip", "#side_stripes_left", "#side_stripes_right",
    ],
}
MATERIALS = spec.build_materials(MATERIAL_GROUPS)
KINEMATICS = {
    "mates": [
        cadgen.revolute(
            "latch_left_swing", parent="#latch_base_left", child="#latch_left",
            origin=(-86, -6, 64), direction=(0, 0, 1), limits=(-70, 0),
        ),
        cadgen.revolute(
            "latch_right_swing", parent="#latch_base_right", child="#latch_right",
            origin=(86, -6, 64), direction=(0, 0, 1), limits=(0, 70),
        ),
    ]
}


@step(out="../../STEP/pro/side_latches.step", materials=MATERIALS, kinematics=KINEMATICS)
def side_latches():
    parts: list[bd.Shape] = []
    for side, name in ((-1, "left"), (1, "right")):
        parts.append(hw.tag(
            _box(side, 82, 85.5, -20.5, -14, 54, 74),
            f"latch_catch_{name}", spec.PALETTE["armor_black"],
        ))
        base = _box(side, 82, 86.8, -10, -2.5, 53, 75)
        base = hw.single_solid(base - _pin(side, 1.12, 51, 77))
        parts.append(hw.tag(base, f"latch_base_{name}", spec.PALETTE["armor_black"]))
        parts.append(hw.tag(
            _pin(side, 1.0, 52, 76), f"latch_pin_{name}", spec.PALETTE["steel"]
        ))
        parts.append(_paddle(side, f"latch_{name}"))
        parts.append(_stripes(side, f"side_stripes_{name}"))
        parts.append(_strap_loop(side, f"strap_loop_{name}"))
    return bd.Compound(children=parts, label="side_latches")


if __name__ == "__main__":
    side_latches()
