"""Full cross-assembly geometry, interference, and volume-conservation audit for 550W Pro."""

from __future__ import annotations

import json
from itertools import combinations
from pathlib import Path
from typing import Any

from cadgen import read_scene  # type: ignore[import-not-found]
from cadgen.geometry import overlap_volume  # type: ignore[import-not-found]

ROOT = Path(__file__).resolve().parents[1]
PRO_STEP = ROOT / "STEP" / "moss_550w_pro.step"
PRO_SIDECAR = ROOT / "STEP" / "moss_550w_pro.step.json"
PRO_GLB = ROOT / "GLB" / "moss_550w_pro.glb"
CHILDREN = [
    ROOT / "STEP" / "pro" / "chassis_armor.step",
    ROOT / "STEP" / "pro" / "moss_optics.step",
    ROOT / "STEP" / "pro" / "handle_rollcage.step",
    ROOT / "STEP" / "pro" / "side_latches.step",
    ROOT / "STEP" / "pro" / "rear_cooling_io.step",
]
OVERLAP_TOL_MM3 = 1e-3


def collect_solids(scene: Any) -> list[tuple[str, Any]]:
    solids: list[tuple[str, Any]] = []
    for leaf in scene.leaves():
        for idx, solid in enumerate(leaf.shape().solids()):
            tag = f"{leaf.ref}({leaf.label})[{idx}]"
            solids.append((tag, solid))
    return solids


def bbox_overlap(a: Any, b: Any) -> bool:
    ba, bb = a.bounding_box(), b.bounding_box()
    return (
        min(ba.max.X, bb.max.X) - max(ba.min.X, bb.min.X) > 1e-6
        and min(ba.max.Y, bb.max.Y) - max(ba.min.Y, bb.min.Y) > 1e-6
        and min(ba.max.Z, bb.max.Z) - max(ba.min.Z, bb.min.Z) > 1e-6
    )


def main() -> None:
    for path in (PRO_STEP, PRO_SIDECAR, PRO_GLB, *CHILDREN):
        assert path.is_file() and path.stat().st_size > 0, f"Missing/empty: {path}"

    child_volumes: dict[str, float] = {}
    child_counts: dict[str, int] = {}
    for cpath in CHILDREN:
        cscene = read_scene(str(cpath))
        csolids = collect_solids(cscene)
        child_counts[cpath.stem] = len(csolids)
        child_volumes[cpath.stem] = sum(s.volume for _, s in csolids)

    scene = read_scene(str(PRO_STEP))
    solids = collect_solids(scene)
    invalid = [tag for tag, s in solids if not (s.is_valid and len(s.shells()) == 1 and s.volume > 0)]
    assert not invalid, f"Invalid solids: {invalid}"

    root_vol = sum(s.volume for _, s in solids)
    child_sum_vol = sum(child_volumes.values())
    vol_delta = abs(root_vol - child_sum_vol)
    assert vol_delta < 1e-4, f"Root vs child-sum volume mismatch: {vol_delta}"
    assert len(solids) == sum(child_counts.values()), (len(solids), child_counts)

    # Full cross-assembly interference check on all bbox-overlapping solid pairs
    overlaps: list[tuple[float, str, str]] = []
    tested = 0
    for (ta, sa), (tb, sb) in combinations(solids, 2):
        if bbox_overlap(sa, sb):
            tested += 1
            ov = overlap_volume(sa, sb)
            if ov > OVERLAP_TOL_MM3:
                overlaps.append((ov, ta, tb))

    sidecar = json.loads(PRO_SIDECAR.read_text(encoding="utf-8"))
    poses = sorted(sidecar.get("kinematics", {}).get("poses", {}).keys())
    mates = [m["name"] for m in sidecar.get("kinematics", {}).get("mates", [])]
    mats = sorted(sidecar.get("appearance", {}).get("materials", {}).keys())
    assigned = len(sidecar.get("appearance", {}).get("assignments", {}))

    root_shape = scene.roots[0].shape()
    bb = root_shape.bounding_box()
    print(f"PRO_STEP: {PRO_STEP} ({PRO_STEP.stat().st_size} bytes)")
    print(f"PRO_GLB:  {PRO_GLB} ({PRO_GLB.stat().st_size} bytes)")
    print(f"Total leaf solids: {len(solids)} = {child_counts}")
    print(f"Root volume: {root_vol:.6f} mm^3; child-sum: {child_sum_vol:.6f} mm^3; delta={vol_delta:.3e}")
    print(
        f"Overall bbox: X[{bb.min.X:.3f}, {bb.max.X:.3f}], "
        f"Y[{bb.min.Y:.3f}, {bb.max.Y:.3f}], Z[{bb.min.Z:.3f}, {bb.max.Z:.3f}] mm"
    )
    print(f"Materials ({len(mats)}, {assigned} occurrences assigned): {mats}")
    print(f"Kinematics mates ({len(mates)}): {mates}")
    print(f"Kinematics poses ({len(poses)}): {poses}")
    print(f"BBox-overlapping solid pairs checked: {tested}; violations (>{OVERLAP_TOL_MM3} mm^3): {len(overlaps)}")
    for ov, ta, tb in sorted(overlaps, reverse=True)[:15]:
        print(f"  OVERLAP {ov:.6f} mm^3: {ta} <-> {tb}")
    assert not overlaps, f"Found {len(overlaps)} overlapping solid pairs!"
    print("PASS: ALL 550W PRO ASSEMBLY CHECKS PASSED")


if __name__ == "__main__":
    main()
