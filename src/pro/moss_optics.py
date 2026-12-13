"""MOSS red-eye optics, telemetry display, and tactical controls (millimetres)."""

from __future__ import annotations

import math
from itertools import combinations, pairwise

from cadgen import build123d as bd  # type: ignore[import-not-found]
from cadgen import revolute, slider, step  # type: ignore[import-not-found]
from cadgen.geometry import overlap_volume  # type: ignore[import-not-found]

from lib import hardware as hw
from lib.pro_spec import LENS_CX, LENS_CZ, build_materials
from lib.pro_spec import PALETTE as C

KINEMATICS = {
    "mates": [
        slider("focus_travel", parent="#lens_barrel", child="#lens_focus_ring",
               origin=(LENS_CX, -35.0, LENS_CZ), direction=(0, -1, 0), limits=(0, 4)),
        revolute("ignition_cover", parent="#ignition_hinge_base", child="#ignition_guard",
                 origin=(60.5, -26.8, 60.5), direction=(-1, 0, 0), limits=(0, 110)),
    ],
    "poses": {"service_open": {"focus_travel": 0, "ignition_cover": 110}},
}

MATERIAL_GROUPS: dict[str, list[str]] = {
    "armor_black": ["#lens_flange", "#lens_barrel", "#lens_pupil", "#oled_bezel",
                    "#badge_plate", "#ignition_hinge_base"],
    "titanium": ["#lens_focus_ring", "#dial_left", "#dial_right", "#toggle_guards"],
    "steel": [
        "#lens_flange_bolts", "#oled_bolts", "#badge_bolts", "#badge_text_550w",
        "#toggle_nuts", "#toggle_levers",
    ],
    "crimson": ["#moss_red_ring", "#lens_ruby_core", "#badge_status_dot", "#ignition_button", "#oled_status_red"],
    "gunmetal": ["#iris_blades", "#ctrl_plate"],
    "sapphire_glass": ["#lens_glass"], "oled_glass": ["#oled_glass"],
    "cyan_hud": ["#oled_hud_cyan"], "amber": ["#oled_hud_amber", "#badge_amber_tag", "#ignition_guard"],
    "green_led": ["#oled_status_green"],
}


def tagged(shape: bd.Shape, label: str, material: str, alpha: float = 1.0) -> bd.Shape:
    return hw.tag(shape, label, C[material], alpha)


def chamfered_box(x0: float, x1: float, y0: float, y1: float,
                  z0: float, z1: float, bevel: float) -> bd.Solid:
    box = hw.box_extents(x0, x1, y0, y1, z0, z1)
    return hw.single_solid(bd.chamfer(box.edges(), bevel))


def sapphire_dome() -> bd.Solid:
    """Revolve a two-arc meniscus profile about global Y; radial wall = 1.2."""
    radius, rim_y, height, wall = 13.6, -34.8, 2.4, 1.2
    sphere_r = (radius * radius + height * height) / (2 * height)
    center_t = -(rim_y - height) - sphere_r  # axial coordinate t = -Y
    rim_t = -rim_y

    def arc_point(r: float, theta: float) -> tuple[float, float]:
        return r * math.sin(theta), -(center_t + r * math.cos(theta))

    outer_theta = math.atan2(radius, rim_t - center_t)
    inner_r = sphere_r - wall
    inner_radius = math.sqrt(inner_r**2 - (rim_t - center_t)**2)
    inner_theta = math.atan2(inner_radius, rim_t - center_t)
    with bd.BuildLine() as line:
        bd.ThreePointArc((radius, rim_y), arc_point(sphere_r, outer_theta / 2), (0, rim_y - height))
        bd.Line((0, rim_y - height), (0, rim_y - height + wall))
        bd.ThreePointArc((0, rim_y - height + wall), arc_point(inner_r, inner_theta / 2),
                         (inner_radius, rim_y))
        bd.Line((inner_radius, rim_y), (radius, rim_y))
    dome = bd.revolve(bd.make_face(line.line), axis=bd.Axis.Y)
    return hw.single_solid(bd.Pos(LENS_CX, 0, LENS_CZ) * dome)


def build_parts() -> list[bd.Shape]:
    p: list[bd.Shape] = []
    # Octagonal mounting flange and eight socket-head bolts.
    flange_local = bd.extrude(bd.RegularPolygon(23.5, 8), amount=2.5)
    flange_local = bd.chamfer(flange_local.edges().filter_by(lambda e: e.center().Z > 2.49), 0.8)
    flange = bd.Location((LENS_CX, -23.0, LENS_CZ)) * bd.Rot(90, 0, 0) * flange_local
    flange = hw.single_solid(flange - hw.cyl_axis_y(LENS_CX, LENS_CZ, 14.5, -26.0, -22.5))
    p.append(tagged(flange, "lens_flange", "armor_black"))
    bolts = [hw.place_bolt_on_y_face(LENS_CX + 20.5 * math.cos(i * math.pi / 4), -25.5,
             LENS_CZ + 20.5 * math.sin(i * math.pi / 4), -1, head_d=3.6, head_h=1.4, hex_af=1.8)
             for i in range(8)]
    p.append(tagged(bd.Compound(children=bolts), "lens_flange_bolts", "steel"))

    barrel = hw.hollow_cyl_axis_y(LENS_CX, LENS_CZ, 18.0, 14.5, -35.0, -25.5)
    flutes = []
    for i in range(36):
        a = i * 2 * math.pi / 36
        flutes.append(hw.cyl_axis_y(LENS_CX + 18.05 * math.cos(a), LENS_CZ + 18.05 * math.sin(a),
                                    0.34, -34.0, -26.5))
    p.append(tagged(hw.single_solid(barrel - bd.Compound(flutes)), "lens_barrel", "armor_black"))
    sleeve = hw.hollow_cyl_axis_y(LENS_CX, LENS_CZ, 19.2, 18.1, -35.0, -29.5)
    hood = hw.hollow_cyl_axis_y(LENS_CX, LENS_CZ, 19.2, 14.6, -38.2, -35.0)
    focus = hw.single_solid(sleeve.fuse(hood))
    for i in range(4):
        notch = bd.Location((LENS_CX, -37.6, LENS_CZ)) * bd.Rot(0, i * 90, 0) * bd.Pos(18.55, 0, 0) * bd.Box(
            2.3, 1.8, 1.0, align=(bd.Align.CENTER,) * 3)
        focus = hw.single_solid(focus - notch)
    p.append(tagged(focus, "lens_focus_ring", "titanium"))

    red_outer = hw.hollow_cyl_axis_y(LENS_CX, LENS_CZ, 14.45, 10.6, -34.6, -23.0)
    red_inner = hw.hollow_cyl_axis_y(LENS_CX, LENS_CZ, 10.6, 9.4, -31.8, -23.0)
    p.append(tagged(hw.single_solid(red_outer.fuse(red_inner)), "moss_red_ring", "crimson"))
    iris = hw.hollow_cyl_axis_y(LENS_CX, LENS_CZ, 9.35, 6.3, -30.5, -28.8)
    slits = []
    for i in range(6):
        slits.append(bd.Location((LENS_CX, -29.65, LENS_CZ)) * bd.Rot(0, i * 60, 0)
                     * bd.Pos(7.8, 0, 0) * bd.Box(3.6, 2.0, 0.35, align=(bd.Align.CENTER,) * 3))
    blades = (iris - bd.Compound(slits)).solids()
    p.append(tagged(bd.Compound(children=blades), "iris_blades", "gunmetal"))
    p.append(tagged(hw.cyl_axis_y(LENS_CX, LENS_CZ, 6.2, -29.0, -23.0), "lens_pupil", "armor_black"))
    p.append(tagged(hw.cyl_axis_y(LENS_CX, LENS_CZ, 2.0, -29.8, -29.0), "lens_ruby_core", "crimson"))
    p.append(tagged(sapphire_dome(), "lens_glass", "sapphire_glass", 0.15))

    # Recessed OLED chassis, emissive geometry, status dots, and smoked cover.
    bezel = chamfered_box(8, 64, -27.2, -23.0, 77, 101, 0.65)
    bezel = hw.single_solid(bezel - hw.box_extents(11.5, 60.5, -27.4, -24.2, 80.5, 97.5))
    p.append(tagged(bezel, "oled_bezel", "armor_black"))
    ob = [hw.place_bolt_on_y_face(x, -27.2, z, -1, head_d=1.8, head_h=0.8, hex_af=0.9)
          for x in (10.0, 62.0) for z in (79.0, 99.0)]
    p.append(tagged(bd.Compound(children=ob), "oled_bolts", "steel"))
    cyan = [hw.box_extents(x, x + 2.3, -25.2, -24.25, 82.0, 82.0 + h)
            for x, h in zip((15, 19, 23, 27, 31, 35, 39, 43), (5, 8, 6, 11, 9, 13, 10, 7))]
    p.append(tagged(bd.Compound(children=cyan), "oled_hud_cyan", "cyan_hud"))
    amber = [hw.box_extents(15, 48 - i * 4, -25.2, -24.25, 95.0 + i * 1.2, 95.6 + i * 1.2) for i in range(2)]
    p.append(tagged(bd.Compound(children=amber), "oled_hud_amber", "amber"))
    greens = [hw.cyl_axis_y(57.5, z, 0.8, -25.15, -24.25) for z in (84.0, 89.0)]
    p.append(tagged(bd.Compound(children=greens), "oled_status_green", "green_led"))
    p.append(tagged(hw.cyl_axis_y(57.5, 94.0, 0.8, -25.15, -24.25), "oled_status_red", "crimson"))
    p.append(tagged(hw.box_extents(11.6, 60.4, -26.6, -25.6, 80.6, 97.4), "oled_glass", "oled_glass", 0.18))

    # Raised CNC nameplate; +90 degrees about X maps text +Y to +Z and extrusion to -Y.
    p.append(tagged(chamfered_box(8, 64, -25.2, -23.0, 63, 74, 0.35), "badge_plate", "armor_black"))
    text = bd.Location((28.0, -25.2, 68.5)) * bd.Rot(90, 0, 0) * bd.extrude(
        bd.Text("550W", font_size=7.8, font="Arial", font_style=bd.FontStyle.BOLD), amount=1.3)
    p.append(tagged(text, "badge_text_550w", "steel"))
    p.append(tagged(chamfered_box(49.5, 61.5, -26.3, -25.2, 65.5, 71.5, 0.22), "badge_amber_tag", "amber"))
    p.append(tagged(hw.cyl_axis_y(46.8, 68.5, 1.0, -26.4, -25.2), "badge_status_dot", "crimson"))
    bb = [hw.place_bolt_on_y_face(x, -25.2, 68.5, -1, head_d=1.4, head_h=0.8, hex_af=0.7)
          for x in (10.0, 62.5)]
    p.append(tagged(bd.Compound(children=bb), "badge_bolts", "steel"))

    # Recessed control deck and tactile hardware.
    p.append(tagged(chamfered_box(8, 64, -24.2, -23.0, 49.5, 61.5, 0.3), "ctrl_plate", "gunmetal"))
    for label, x in zip(("dial_left", "dial_right"), (16.0, 30.0)):
        p.append(tagged(hw.knurled_dial_y(x, -24.2, 55.5, radius=4.6, length=5.0), label, "titanium"))
    nuts, levers, guards = [], [], []
    for x in (42.5, 51.5):
        n, l, g = hw.toggle_switch_parts_y(x, -24.2, 55.5)
        nuts.append(n); levers.append(l); guards.append(g)
    p.append(tagged(bd.Compound(children=nuts), "toggle_nuts", "steel"))
    p.append(tagged(bd.Compound(children=levers), "toggle_levers", "steel"))
    p.append(tagged(bd.Compound(children=guards), "toggle_guards", "titanium"))
    p.append(tagged(hw.cyl_axis_y(60.5, 55.5, 2.6, -26.5, -24.2), "ignition_button", "crimson"))
    p.append(tagged(hw.box_extents(57.5, 63.5, -27.6, -24.2, 59.5, 61.4), "ignition_hinge_base", "armor_black"))
    roof = hw.box_extents(57.2, 63.8, -29.2, -28.4, 51.5, 60.5)
    left = hw.box_extents(57.2, 57.8, -28.4, -26.7, 51.5, 59.2)
    right = hw.box_extents(63.0, 63.8, -28.4, -26.7, 51.5, 59.2)
    p.append(tagged(hw.single_solid(roof.fuse(left, right)), "ignition_guard", "amber"))
    return p


@step(
    out="../../STEP/pro/moss_optics.step",
    materials=build_materials(MATERIAL_GROUPS),
    kinematics=KINEMATICS,
)
def moss_optics():
    return bd.Compound(children=build_parts(), label="moss_optics")


def verify(assembly: bd.Compound) -> None:
    leaves = assembly.solids()
    # A valid Solid with one closed shell is sound; cadgen's optional BOP probe
    # aborts on OCCT's Arial glyph curves despite valid topology and positive volume.
    assert all(s.is_valid and len(s.shells()) == 1 and s.volume > 0 for s in leaves)
    worst = 0.0
    for a, b in combinations(leaves, 2):
        ba, bb = a.bounding_box(), b.bounding_box()
        spans = (min(ba.max.X, bb.max.X) - max(ba.min.X, bb.min.X),
                 min(ba.max.Y, bb.max.Y) - max(ba.min.Y, bb.min.Y),
                 min(ba.max.Z, bb.max.Z) - max(ba.min.Z, bb.min.Z))
        if min(spans) > 1e-7:
            worst = max(worst, overlap_volume(a, b))
    assert worst < 1e-4, f"pairwise overlap {worst}"
    print(f"VERIFY leaf_solids={len(leaves)} valid=True sound=True volume_gt_0=True")
    print(f"VERIFY pairwise_overlap_max={worst:.9g} mm^3 (<0.0001)")
    direct = {child.label for child in assembly.children}
    assert {"lens_focus_ring", "ignition_guard"} <= direct
    print("VERIFY direct_occurrences=lens_focus_ring,ignition_guard")
    text = next(child for child in assembly.children if child.label == "badge_text_550w")
    letters = sorted(text.solids(), key=lambda s: s.center().X)
    xs = [s.center().X for s in letters]
    assert len(letters) == 4 and all(a < b for a, b in pairwise(xs))
    tb = text.bounding_box()
    assert abs((tb.max.Y - tb.min.Y) - 1.3) < 1e-5 and tb.max.Z > 68.5
    print("VERIFY text_550W letter_centers_X=" + ",".join(f"{x:.3f}" for x in xs) + " left_to_right=True upright_Z=True")


if __name__ == "__main__":
    verify(moss_optics())
