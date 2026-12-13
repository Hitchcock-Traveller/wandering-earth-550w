"""Master dimensional & spatial datum contract for 550W / MOSS Industrial Pro Edition.

All dimensions in millimetres (mm).
Coordinate convention:
  X: Left (-) / Right (+), symmetric around X = 0
  Y: Front (-) / Rear (+), symmetric around Y = 0
  Z: Bottom (Z = 0 ground plane) / Top (+Z)

Every sub-assembly occupies strictly disjoint spatial envelopes so cross-part
interference is mathematically 0.0 mm^3 across the full assembly.
"""

from __future__ import annotations

# --- Main Chassis Unibody ---
CHASSIS_X = (-82.0, 82.0)   # W = 164 mm
CHASSIS_Y = (-28.0, 28.0)   # D = 56 mm
CHASSIS_Z = (8.0, 116.0)    # H = 108 mm (rests on 8 mm feet)
CHASSIS_VERT_CHAMFER = 5.0  # 45-deg bevel on 4 vertical outer corners
CHASSIS_HORIZ_CHAMFER = 2.5 # 45-deg bevel on top/bottom perimeter edges
PARTING_SEAM_Y = (-12.6, -11.4)
PARTING_SEAM_DEPTH = 1.0

# --- 4 Corner Armor Guards (strictly |X| in [71.5, 84], Z in [7.5,22] or [102,116.5]) ---
CORNER_INNER_X = 71.5
CORNER_OUTER_X = 84.0
CORNER_OUTER_Y = 29.5
CORNER_BOT_Z = (7.5, 22.0)
CORNER_TOP_Z = (102.0, 116.5)

# --- Front Upper Recessed Optics & Control Deck (floor at Y = -23.0) ---
FRONT_UPPER_X = (-68.0, 68.0)
FRONT_UPPER_Z = (48.0, 104.0)
FRONT_UPPER_FLOOR_Y = -23.0

# --- Front Lower Cooling Intake & Copper Heatsink Bay (floor at Y = -20.0) ---
FRONT_LOWER_X = (-64.0, 64.0)
FRONT_LOWER_Z = (15.0, 41.0)
FRONT_LOWER_FLOOR_Y = -20.0

# --- 4 Shock-Absorbing Feet (Z in [0, 8], completely clear of corner guards) ---
FOOT_CENTERS_X = (-55.0, 55.0)
FOOT_CENTERS_Y = (-15.0, 15.0)
FOOT_W = 20.0
FOOT_D = 14.0
FOOT_Z = (0.0, 8.0)

# --- Front Optics & Controls Zones (mounted on Y = -23.0) ---
LENS_CX = -28.0
LENS_CZ = 76.0
LENS_FLANGE_R = 23.5
LENS_BARREL_R = 18.0

OLED_X = (8.0, 64.0)
OLED_Z = (77.0, 101.0)
BADGE_X = (8.0, 64.0)
BADGE_Z = (63.0, 74.0)
CTRL_Z = 55.5
DIAL_XS = (16.0, 30.0)
TOGGLE_XS = (42.5, 51.5)
IGNITION_X = 60.5

# --- Top Roll-Cage & Articulated Carry Handle (mounted on Z = 116.0) ---
TRUNNION_X = ((-55.0, -43.0), (43.0, 55.0))
TRUNNION_Y = (-11.0, 11.0)
HANDLE_PIVOT_Z = 124.0
HANDLE_GRIP_Z = 140.0
ROLLBAR_CENTERS_X = (-66.0, 66.0)
ANTENNA_POS = (66.0, 8.0, 116.0)

# --- Side Cam Latches & Armor Stripes (mounted on X = +-82.0, Z in [30, 96]) ---
LATCH_CZ = 64.0
LATCH_HINGE_Y = -6.0
LATCH_HINGE_X_OFFSET = 86.0

# --- Rear Bays (cut into Y = +28.0) ---
FAN_CX = -32.0
FAN_CZ = 72.0
FAN_CAVITY_R = 27.0
FAN_CAVITY_FLOOR_Y = 16.0

CART_X = (8.0, 66.0)
CART_Z = (46.0, 98.0)
CART_FLOOR_Y = 12.0

REAR_IO_X = (-62.0, 62.0)
REAR_IO_Z = (16.0, 38.0)
REAR_IO_FLOOR_Y = 23.0
REAR_IO_CZ = 27.0
GX16_XS = (-44.0, -22.0)
USBC_XS = (4.0, 22.0)
GND_X = 46.0

# --- Display Palette (sRGB hex, synced with root PBR materials) ---
PALETTE = {
    "gunmetal": "#2B323C",
    "armor_black": "#16191E",
    "titanium": "#8A949E",
    "steel": "#CFD6DE",
    "crimson": "#E61428",
    "amber": "#E89B12",
    "copper": "#B86B38",
    "gold": "#D8AA3C",
    "rubber": "#1C1F24",
    "sapphire_glass": "#B8DCFF",
    "oled_glass": "#78C4DC",
    "cyan_hud": "#20D6E8",
    "green_led": "#1ED760",
}

PBR_DEFINITIONS: dict[str, dict[str, object]] = {
    "gunmetal": {
        "name": "Anodized gunmetal chassis",
        "baseColor": PALETTE["gunmetal"],
        "roughness": 0.38,
        "metalness": 0.82,
    },
    "armor_black": {
        "name": "Hard-anodized satin black armor",
        "baseColor": PALETTE["armor_black"],
        "roughness": 0.48,
        "metalness": 0.55,
    },
    "titanium": {
        "name": "Bead-blasted aerospace titanium",
        "baseColor": PALETTE["titanium"],
        "roughness": 0.28,
        "metalness": 0.92,
    },
    "steel": {
        "name": "Machined stainless steel",
        "baseColor": PALETTE["steel"],
        "roughness": 0.18,
        "metalness": 0.98,
    },
    "crimson": {
        "name": "MOSS luminous crimson",
        "baseColor": PALETTE["crimson"],
        "roughness": 0.12,
        "metalness": 0.30,
        "clearcoat": 1.0,
        "clearcoatRoughness": 0.06,
    },
    "amber": {
        "name": "Industrial caution amber",
        "baseColor": PALETTE["amber"],
        "roughness": 0.30,
        "metalness": 0.25,
        "clearcoat": 0.70,
        "clearcoatRoughness": 0.12,
    },
    "copper": {
        "name": "CNC copper heatsink",
        "baseColor": PALETTE["copper"],
        "roughness": 0.24,
        "metalness": 0.96,
    },
    "gold": {
        "name": "Gold-plated electrical contacts",
        "baseColor": PALETTE["gold"],
        "roughness": 0.18,
        "metalness": 0.98,
    },
    "rubber": {
        "name": "Matte elastomer rubber",
        "baseColor": PALETTE["rubber"],
        "roughness": 0.92,
        "metalness": 0.0,
    },
    "sapphire_glass": {
        "name": "Optical sapphire lens dome",
        "baseColor": PALETTE["sapphire_glass"],
        "roughness": 0.02,
        "metalness": 0.0,
        "clearcoat": 0.55,
        "clearcoatRoughness": 0.04,
        "opacity": 0.15,
    },
    "oled_glass": {
        "name": "Smoked OLED cover glass",
        "baseColor": PALETTE["oled_glass"],
        "roughness": 0.04,
        "metalness": 0.0,
        "clearcoat": 0.50,
        "clearcoatRoughness": 0.05,
        "opacity": 0.18,
    },
    "cyan_hud": {
        "name": "Telemetry cyan HUD",
        "baseColor": PALETTE["cyan_hud"],
        "roughness": 0.12,
        "metalness": 0.10,
        "clearcoat": 0.90,
        "clearcoatRoughness": 0.05,
    },
    "green_led": {
        "name": "Status green LED",
        "baseColor": PALETTE["green_led"],
        "roughness": 0.12,
        "metalness": 0.10,
        "clearcoat": 0.90,
        "clearcoatRoughness": 0.05,
    },
}


def build_materials(groups: dict[str, list[str]]) -> dict[str, object]:
    """Build a cadgen materials declaration from a sub-assembly's MATERIAL_GROUPS."""
    return {
        "definitions": {key: PBR_DEFINITIONS[key] for key in groups},
        "assignments": [
            {"targets": targets, "material": key} for key, targets in groups.items()
        ],
    }
