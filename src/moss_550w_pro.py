"""Wandering Earth 550W / MOSS Portable Quantum Computer -- Industrial Pro Root Assembly.

Composes 5 linked parametric sub-assemblies with 13 PBR materials (including
translucent sapphire optical glass and smoked OLED cover glass) and 7 articulated
kinematic DOFs + 4 curated one-click viewer poses.
"""

from __future__ import annotations

import cadgen  # type: ignore[import-not-found]
from cadgen import build123d as bd  # type: ignore[import-not-found]
from cadgen import glb, step  # type: ignore[import-not-found]

from lib.pro_spec import HANDLE_PIVOT_Z, LENS_CX, LENS_CZ
from pro.chassis_armor import chassis_armor
from pro.handle_rollcage import handle_rollcage
from pro.moss_optics import moss_optics
from pro.rear_cooling_io import rear_cooling_io
from pro.side_latches import side_latches

KINEMATICS = {
    "mates": [
        cadgen.revolute(
            "carry_handle_fold",
            parent="#trunnion_brackets",
            child="#carry_handle",
            origin=(0.0, 0.0, HANDLE_PIVOT_Z),
            direction=(1.0, 0.0, 0.0),
            limits=(-85.0, 0.0),
        ),
        cadgen.slider(
            "focus_travel",
            parent="#lens_barrel",
            child="#lens_focus_ring",
            origin=(LENS_CX, -35.0, LENS_CZ),
            direction=(0.0, -1.0, 0.0),
            limits=(0.0, 4.0),
        ),
        cadgen.revolute(
            "ignition_cover",
            parent="#ignition_hinge_base",
            child="#ignition_guard",
            origin=(60.5, -26.8, 60.5),
            direction=(-1.0, 0.0, 0.0),
            limits=(0.0, 110.0),
        ),
        cadgen.revolute(
            "latch_left_swing",
            parent="#latch_base_left",
            child="#latch_left",
            origin=(-86.0, -6.0, 64.0),
            direction=(0.0, 0.0, 1.0),
            limits=(-70.0, 0.0),
        ),
        cadgen.revolute(
            "latch_right_swing",
            parent="#latch_base_right",
            child="#latch_right",
            origin=(86.0, -6.0, 64.0),
            direction=(0.0, 0.0, 1.0),
            limits=(0.0, 70.0),
        ),
        cadgen.revolute(
            "cooling_fan_spin",
            parent="#fan_stator",
            child="#cooling_fan_rotor",
            origin=(-32.0, 22.0, 72.0),
            direction=(0.0, 1.0, 0.0),
            limits=(-180.0, 180.0),
        ),
        cadgen.slider(
            "quantum_cartridge_slide",
            parent="#cart_rails",
            child="#quantum_cartridge",
            origin=(37.0, 14.2, 72.0),
            direction=(0.0, 1.0, 0.0),
            limits=(0.0, 24.0),
        ),
    ],
    "couplings": [
        cadgen.couple(
            "side_latches",
            {"latch_left_swing": -1.0, "latch_right_swing": 1.0},
            limits=(0.0, 70.0),
        )
    ],
    "poses": {
        "rest": {
            "carry_handle_fold": 0.0,
            "focus_travel": 0.0,
            "ignition_cover": 0.0,
            "side_latches": 0.0,
            "cooling_fan_spin": 0.0,
            "quantum_cartridge_slide": 0.0,
        },
        "field_deploy": {
            "carry_handle_fold": 0.0,
            "focus_travel": 3.5,
            "ignition_cover": 105.0,
            "side_latches": 0.0,
            "cooling_fan_spin": 45.0,
            "quantum_cartridge_slide": 0.0,
        },
        "stowed_compact": {
            "carry_handle_fold": -85.0,
            "focus_travel": 0.0,
            "ignition_cover": 0.0,
            "side_latches": 0.0,
            "cooling_fan_spin": 0.0,
            "quantum_cartridge_slide": 0.0,
        },
        "service_open": {
            "carry_handle_fold": 0.0,
            "focus_travel": 4.0,
            "ignition_cover": 105.0,
            "side_latches": 65.0,
            "cooling_fan_spin": 90.0,
            "quantum_cartridge_slide": 22.0,
        },
    },
}


@step(out="../STEP/moss_550w_pro.step", kinematics=KINEMATICS)
@glb(out="../GLB/moss_550w_pro.glb")
def moss_550w_pro():
    return bd.Compound(
        children=[
            chassis_armor(),
            moss_optics(),
            handle_rollcage(),
            side_latches(),
            rear_cooling_io(),
        ],
        label="moss_550w_pro",
    )


if __name__ == "__main__":
    moss_550w_pro()
